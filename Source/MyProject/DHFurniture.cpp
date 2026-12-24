#include "DHFurniture.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "DHCatalogue.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"

DEFINE_LOG_CATEGORY_STATIC(LogDHFurniture, Log, All);

const FDHFurnitureList& FDHFurnitureList::Get()
{
	static FDHFurnitureList L;
	static bool bRead = false;
	if (!bRead)
	{
		bRead = true;
		FDHCatalogue::Read(TEXT("furniture.json"), StaticStruct(), &L);
		TSet<FName> Seen;
		for (const FDHFurnitureDef& D : L.Pieces)
		{
			bool bTwice = false;
			Seen.Add(D.Id, &bTwice);
			if (bTwice || !D.Id.ToString().StartsWith(TEXT("Fur")))
			{
				UE_LOG(LogDHFurniture, Error, TEXT("furniture.json: %s is there twice, or does not begin with Fur"), *D.Id.ToString());
			}
		}
	}
	return L;
}

const FDHHomeList& FDHHomeList::Get()
{
	static FDHHomeList L;
	static bool bRead = false;
	if (!bRead)
	{
		bRead = true;
		FDHCatalogue::Read(TEXT("homes.json"), StaticStruct(), &L);
		for (const FDHHomeDef& H : L.Homes)
		{
			if (!L.Shells.ContainsByPredicate([&H](const FDHHomeShell& S) { return S.Id == H.Shell; }))
			{
				UE_LOG(LogDHFurniture, Error, TEXT("homes.json: %s is a house of the kind %s, which is not described"), *H.Id.ToString(), *H.Shell.ToString());
			}
		}
		// the keys of what a home came with follow from its place in the list, so that a saved home knows its own pieces again
		for (FDHHomeShell& S : L.Shells)
		{
			for (int32 I = 0; I < S.Pieces.Num(); ++I)
			{
				S.Pieces[I].Key = FGuid(0x44480000u, GetTypeHash(S.Id.ToString()), 0u, uint32(I + 1));
				if (!FDHFurnitureList::Find(S.Pieces[I].Id))
				{
					UE_LOG(LogDHFurniture, Error, TEXT("homes.json: %s has a %s, which is not in furniture.json"), *S.Id.ToString(), *S.Pieces[I].Id.ToString());
				}
			}
		}
	}
	return L;
}

ADHFurniture::ADHFurniture()
{
	PrimaryActorTick.bCanEverTick = false;
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	SetRootComponent(Body);
	Body->SetMobility(EComponentMobility::Movable);
	Body->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
	Body->SetGenerateOverlapEvents(false);
	Body->SetCanEverAffectNavigation(false);
	Body->bAffectDistanceFieldLighting = false;
	Body->SetRenderCustomDepth(true);
	Body->SetCustomDepthStencilValue(2);
}

void ADHFurniture::Become(const FDHFurnitureDef& InDef, FName InHome, const FGuid& InKey)
{
	Def = InDef;
	Home = InHome;
	Key = InKey;
	UStaticMesh* Mesh = Cast<UStaticMesh>(Def.Mesh.TryLoad());
	if (!Mesh)
	{
		UE_LOG(LogDHFurniture, Error, TEXT("%s has no mesh"), *Def.Id.ToString());
	}
	Body->SetStaticMesh(Mesh);
	// what lies flat or is small throws no shadow worth paying for
	Body->SetCastShadow(Def.Surface != EDHSurface::Rug && Def.Size.GetMax() > 40.0);
	Body->SetCullDistance(float(FMath::Clamp(Def.Size.GetMax() * 40.0, 2500.0, 6000.0)));
	if (Def.Surface == EDHSurface::Rug)
	{
		Body->SetCollisionProfileName(TEXT("NoCollision"));
	}
	if (Def.Lamp.Reach > 0.f)
	{
		if (!Lamp)
		{
			Lamp = NewObject<UPointLightComponent>(this, TEXT("Lamp"));
			Lamp->SetMobility(EComponentMobility::Movable);
			Lamp->SetupAttachment(Body);
			Lamp->RegisterComponent();
		}
		Lamp->SetRelativeLocation(Def.Lamp.At);
		Lamp->SetIntensityUnits(ELightUnits::Candelas);
		Lamp->SetIntensity(Def.Lamp.Strength);
		Lamp->SetAttenuationRadius(Def.Lamp.Reach);
		Lamp->SetSourceRadius(12.f);
		Lamp->SetCastShadows(false);
		Lamp->SetLightFColor(FColor(255, 206, 142));
		Lamp->MaxDrawDistance = 2600.f;
		Lamp->MaxDistanceFadeRange = 600.f;
		Lamp->MarkRenderStateDirty();
	}
	else if (Lamp)
	{
		Lamp->DestroyComponent();
		Lamp = nullptr;
	}
}

FTransform ADHFurniture::SeatAt(int32 Index) const
{
	if (!Def.Seats.IsValidIndex(Index))
	{
		return GetActorTransform();
	}
	const FDHSeatDef& S = Def.Seats[Index];
	return FTransform(FRotator(0.f, S.Yaw, 0.f), S.At) * GetActorTransform();
}

void ADHFurniture::Ghost(bool bOn, bool bFits)
{
	const bool bThrough = bOn || Def.Surface == EDHSurface::Rug;
	Body->SetCollisionProfileName(bThrough ? FName(TEXT("NoCollision")) : UCollisionProfile::BlockAll_ProfileName);
	const FLinearColor Tone = bFits ? FLinearColor(.10f, .55f, .42f) : FLinearColor(.80f, .10f, .05f);
	Skin(bOn ? &Tone : nullptr);
}

void ADHFurniture::Skin(const FLinearColor* Tone)
{
	if (!Tone)
	{
		Body->SetOverlayMaterial(nullptr);
		return;
	}
	UMaterialInstanceDynamic* M = Cast<UMaterialInstanceDynamic>(Body->GetOverlayMaterial());
	if (!M)
	{
		if (UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/DragonsHeaven/City/Homes/M_DH_Ghost.M_DH_Ghost")))
		{
			M = UMaterialInstanceDynamic::Create(Base, this);
			Body->SetOverlayMaterial(M);
		}
	}
	if (M)
	{
		M->SetVectorParameterValue(TEXT("Tone"), *Tone);
	}
}
