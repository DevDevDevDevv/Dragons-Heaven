#include "DHShipFrame.h"

#include "DHAirship.h"
#include "DHAvocet.h"
#include "DHFighter.h"
#include "DHInteract.h"
#include "DHShipLight.h"
#include "DHSky.h"
#include "DHVents.h"
#include "DHVitalsComponent.h"
#include "Algo/Sort.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/AssetManager.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "Engine/StreamableManager.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "PhysicsEngine/BodySetup.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "TimerManager.h"

#define LOCTEXT_NAMESPACE "DHShipFrame"

namespace DHShipFrameLook
{
	/** Kinds of the plan, in their order: floor, wall, ceiling, stair, glass, shaft, thing, soft, machine, mark, rail. */
	static const FLinearColor Colour[DHShipSolid::Num] = {
		FLinearColor(0.23f, 0.21f, 0.18f), FLinearColor(0.20f, 0.28f, 0.27f), FLinearColor(0.15f, 0.19f, 0.18f), FLinearColor(0.34f, 0.27f, 0.16f), FLinearColor(0.45f, 0.62f, 0.70f),
		FLinearColor(0.12f, 0.13f, 0.14f), FLinearColor(0.36f, 0.31f, 0.24f), FLinearColor(0.42f, 0.30f, 0.17f), FLinearColor(0.17f, 0.33f, 0.36f), FLinearColor(0.50f, 0.16f, 0.10f),
		FLinearColor(0.55f, 0.42f, 0.16f)};
	/** From how far away one sees something inside, cm. */
	static constexpr double Near = 9000., Far = 10500.;
	static const FLinearColor Leaf(0.45f, 0.36f, 0.14f), Locked(0.42f, 0.12f, 0.08f), Plate(0.40f, 0.33f, 0.20f);
}

// ---------------------------------------------------------------------------------------------- many boxes, one body
UDHBoxesComponent::UDHBoxesComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	SetMobility(EComponentMobility::Movable);
	SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
	// the search for ground, cover and sight asks for this kind only
	SetCollisionObjectType(ECC_WorldStatic);
	SetGenerateOverlapEvents(false);
	SetCanEverAffectNavigation(false);
	CanCharacterStepUpOn = ECB_Yes;
	SetHiddenInGame(true);
	bCastDynamicShadow = false;
}

void UDHBoxesComponent::SetBoxes(const TArray<FDHShipBox>& Boxes, TFunctionRef<bool(const FDHShipBox&)> Take)
{
	Body = NewObject<UBodySetup>(this, NAME_None, RF_Transient);
	Body->CollisionTraceFlag = CTF_UseSimpleAsComplex;
	Body->bNeverNeedsCookedCollisionData = true;
	Extent = FBox(ForceInit);
	for (const FDHShipBox& B : Boxes)
	{
		if (B.bThin || !Take(B))
		{
			continue;
		}
		FKBoxElem& E = Body->AggGeom.BoxElems.AddDefaulted_GetRef();
		E.Center = B.At;
		E.Rotation = FRotator(B.Pitch, B.Yaw, 0.f);
		E.X = B.Size.X;
		E.Y = B.Size.Y;
		E.Z = B.Size.Z;
		Extent += FBox(-B.Size * 0.5, B.Size * 0.5).TransformBy(FTransform(E.Rotation, E.Center));
	}
	if (!Extent.IsValid)
	{
		Extent = FBox(FVector(-1.), FVector(1.));
	}
	UpdateBounds();
	RecreatePhysicsState();
}

namespace
{
	/** Whoever asks for the ground or fires a shot is told about every box of a body he comes near, one after the other. A whole deck
		in one body made one single question cost 0.15 ms, so a deck is halved until few enough neighbours are left in each part. */
	void Halve(TArrayView<FDHShipBox> All, int32 Most, TArray<TArrayView<FDHShipBox>>& Out)
	{
		if (All.Num() <= Most)
		{
			Out.Add(All);
			return;
		}
		FBox Room(ForceInit);
		for (const FDHShipBox& B : All)
		{
			Room += B.At;
		}
		const FVector Size = Room.GetSize();
		const int32 Axis = Size.X >= Size.Y && Size.X >= Size.Z ? 0 : Size.Y >= Size.Z ? 1 : 2;
		Algo::Sort(All, [Axis](const FDHShipBox& A, const FDHShipBox& B) { return A.At[Axis] < B.At[Axis]; });
		const int32 Half = All.Num() / 2;
		Halve(All.Left(Half), Most, Out);
		Halve(All.RightChop(Half), Most, Out);
	}
}

// ---------------------------------------------------------------------------------------------- the frame
UDHShipFrame::UDHShipFrame()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PrePhysics;
}

USceneComponent* UDHShipFrame::Base() const
{
	return GetOwner() ? GetOwner()->GetRootComponent() : nullptr;
}

UStaticMeshComponent* UDHShipFrame::Slab(const FVector& At, const FVector& Size, const FLinearColor& Colour)
{
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(GetOwner());
	C->SetMobility(EComponentMobility::Movable);
	C->SetupAttachment(Base());
	C->SetStaticMesh(Cube);
	C->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
	C->SetCollisionObjectType(ECC_WorldStatic);
	C->SetGenerateOverlapEvents(false);
	C->SetCanEverAffectNavigation(false);
	C->SetRelativeLocation(At);
	C->SetRelativeScale3D(Size / 100.);
	C->bReceivesDecals = false;
	C->SetRenderCustomDepth(true);
	C->SetCustomDepthStencilValue(2);
	if (Paint)
	{
		UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Paint, C);
		M->SetVectorParameterValue(TEXT("Color"), Colour);
		C->SetMaterial(0, M);
	}
	C->RegisterComponent();
	return C;
}

void UDHShipFrame::Grey(const TArray<FDHShipBox>& Boxes, FName Group)
{
	TMap<FName, TArray<TArray<FTransform>>> All;
	for (const FDHShipBox& B : Boxes)
	{
		const FName Of = B.Of.IsNone() ? Group : B.Of;
		FPiece& P = Pieces.FindOrAdd(Of);
		P.Group = Group;
		const FTransform T(FRotator(B.Pitch, B.Yaw, 0.f), B.At, B.Size / 100.);
		P.Extent += FBox(FVector(-50.), FVector(50.)).TransformBy(T);
		TArray<TArray<FTransform>>& Row = All.FindOrAdd(Of);
		Row.SetNum(DHShipSolid::Num);
		if (B.Kind != DHShipSolid::Glass)
		{
			Row[B.Kind].Add(T);
		}
	}
	for (const auto& [Of, Row] : All)
	{
		for (int32 Kind = 0; Kind < DHShipSolid::Num; ++Kind)
		{
			if (Row[Kind].IsEmpty())
			{
				continue;
			}
			UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(GetOwner());
			C->SetMobility(EComponentMobility::Movable);
			C->SetupAttachment(Base());
			C->SetStaticMesh(Cube);
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			C->SetCanEverAffectNavigation(false);
			C->bReceivesDecals = false;
			C->SetMaterial(0, Tints[Kind]);
			C->RegisterComponent();
			C->AddInstances(Row[Kind], false);
			Pieces[Of].Grey.Add(C);
		}
	}
}

/** The list of the meshes, written by ArtCollection/Tools/dh_ship/inside.py. */
void UDHShipFrame::Book()
{
	FString Text;
	TSharedPtr<FJsonObject> O;
	if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("DragonsHeaven/Data/ship_inside.json"))) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), O) || !O.IsValid())
	{
		return;
	}
	FString Folder;
	O->TryGetStringField(TEXT("folder"), Folder);
	const auto Put = [&](const FString& Of, const FString& Mesh, const FTransform& At)
	{
		FPiece* P = Pieces.Find(FName(*Of));
		if (P && !Mesh.IsEmpty() && FPackageName::DoesPackageExist(Folder + Mesh))
		{
			P->Mesh = Folder + Mesh + TEXT(".") + Mesh;
			P->At = At;
		}
	};
	const auto Rows = [&O](const TCHAR* Key, TFunctionRef<void(const FJsonObject&)> Do)
	{
		const TArray<TSharedPtr<FJsonValue>>* List = nullptr;
		if (O->TryGetArrayField(Key, List))
		{
			for (const TSharedPtr<FJsonValue>& V : *List)
			{
				if (const TSharedPtr<FJsonObject>* P = nullptr; V->TryGetObject(P))
				{
					Do(**P);
				}
			}
		}
	};
	const auto Str = [](const FJsonObject& P, const TCHAR* Key) { FString T; P.TryGetStringField(Key, T); return T; };
	Rows(TEXT("rooms"), [&](const FJsonObject& P) { Put(Str(P, TEXT("id")), Str(P, TEXT("mesh")), FTransform::Identity); });
	Rows(TEXT("stairs"), [&](const FJsonObject& P) { Put(TEXT("stair.") + Str(P, TEXT("id")), Str(P, TEXT("mesh")), FTransform::Identity); });
	Rows(TEXT("vents"), [&](const FJsonObject& P) { Put(TEXT("vent.") + Str(P, TEXT("id")).Replace(TEXT("."), TEXT("_")), Str(P, TEXT("mesh")), FTransform::Identity); });
	Rows(TEXT("doors"), [&](const FJsonObject& P)
	{
		const TSharedPtr<FJsonObject>* A = nullptr;
		double Yaw = 0.;
		if (!P.TryGetObjectField(TEXT("at"), A) || !P.TryGetNumberField(TEXT("yaw"), Yaw))
		{
			return;
		}
		const FTransform At(FRotator(0., Yaw, 0.), FVector((*A)->GetNumberField(TEXT("x")), (*A)->GetNumberField(TEXT("y")), (*A)->GetNumberField(TEXT("z"))));
		Put(TEXT("pass.") + Str(P, TEXT("id")), Str(P, TEXT("passage")), At);
		const FName Id(*Str(P, TEXT("id")));
		if (FLeaf* L = Leaves.FindByPredicate([Id](const FLeaf& Q) { return Q.Door.Id == Id; }))
		{
			Dress(*L, Folder + Str(P, TEXT("leaf")), At);
		}
	});
	FString Cover;
	O->TryGetStringField(TEXT("grille"), Cover);
	Rows(TEXT("grilles"), [&](const FJsonObject& P)
	{
		const TSharedPtr<FJsonObject>* A = nullptr;
		double Yaw = 0., Opening = 0.;
		UStaticMesh* M = !Cover.IsEmpty() && FPackageName::DoesPackageExist(Folder + Cover) ? LoadObject<UStaticMesh>(nullptr, *(Folder + Cover + TEXT(".") + Cover)) : nullptr;
		if (!M || !P.TryGetObjectField(TEXT("at"), A) || !P.TryGetNumberField(TEXT("yaw"), Yaw) || !P.TryGetNumberField(TEXT("opening"), Opening))
		{
			return;
		}
		FCover& C = Covers.AddDefaulted_GetRef();
		C.Net = FName(*Str(P, TEXT("net")));
		C.Opening = int32(Opening);
		C.Room = FName(*Str(P, TEXT("room")));
		C.At = FTransform(FRotator(0., Yaw, 0.), FVector((*A)->GetNumberField(TEXT("x")), (*A)->GetNumberField(TEXT("y")), (*A)->GetNumberField(TEXT("z"))));
		C.Body = Hang(M, C.At, Base());
	});
	if (UDHVentSubsystem* V = Covers.Num() ? UDHVentSubsystem::Get(this) : nullptr)
	{
		BarsHandle = V->OnBars.AddUObject(this, &UDHShipFrame::Bars);
	}
	const auto Extra = [&](const FString& Of, const FString& Mesh, const FBox& Extent)
	{
		if (!Mesh.IsEmpty() && FPackageName::DoesPackageExist(Folder + Mesh))
		{
			FPiece& P = Pieces.Add(FName(*Of));
			P.Extent = Extent;
			P.Mesh = Folder + Mesh + TEXT(".") + Mesh;
		}
	};
	Rows(TEXT("turning"), [&](const FJsonObject& P)
	{
		const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
		double Turns_ = 0.;
		const FString Mesh = Str(P, TEXT("mesh")), Axis = Str(P, TEXT("axis"));
		const FPiece* Room = Pieces.Find(FName(*Str(P, TEXT("room"))));
		if (!Room || !P.TryGetArrayField(TEXT("at"), A) || A->Num() < 3 || !P.TryGetNumberField(TEXT("per_minute"), Turns_))
		{
			return;
		}
		const FBox Extent = Room->Extent;
		const FString Of = TEXT("turn.") + Mesh;
		Extra(Of, Mesh, Extent);
		if (FPiece* Q = Pieces.Find(FName(*Of)))
		{
			const double Rate = Turns_ * 6.;
			Q->At = FTransform(FVector((*A)[0]->AsNumber(), (*A)[1]->AsNumber(), (*A)[2]->AsNumber()) * 100.);
			Q->Spin = Axis == TEXT("x") ? FRotator(0., 0., Rate) : Axis == TEXT("y") ? FRotator(Rate, 0., 0.) : FRotator(0., Rate, 0.);
		}
	});
	const FDHShipPlan& Plan = FDHShipPlan::Get();
	Rows(TEXT("ladders"), [&](const FJsonObject& P)
	{
		const FName Id(*Str(P, TEXT("id")));
		if (const FDHShipLadder* L = Plan.Ladders.FindByPredicate([Id](const FDHShipLadder& Q) { return Q.Id == Id; }))
		{
			Extra(TEXT("ladder.") + Id.ToString(), Str(P, TEXT("mesh")), FBox(L->Low - FVector(60.), L->High + FVector(60.)));
		}
	});
	Rows(TEXT("lifts"), [&](const FJsonObject& P)
	{
		const FName Id(*Str(P, TEXT("id")));
		FCage* C = Cages.FindByPredicate([Id](const FCage& Q) { return Q.Lift.Id == Id; });
		if (!C)
		{
			return;
		}
		Extra(TEXT("lift.") + Id.ToString(), Str(P, TEXT("cage")), FBox(FVector(C->Lift.At - C->Lift.Size * 0.5, C->Lift.Floors[0]), FVector(C->Lift.At + C->Lift.Size * 0.5, C->Lift.Floors.Last() + 400.)));
		const FString Car = Folder + Str(P, TEXT("car"));
		UStaticMeshComponent* Plate = C->Plate.Get();
		if (UStaticMesh* M = Plate && FPackageName::DoesPackageExist(Car) ? LoadObject<UStaticMesh>(nullptr, *(Car + TEXT(".") + FPackageName::GetShortName(Car))) : nullptr)
		{
			Plate->SetVisibility(false);
			UStaticMeshComponent* B = Hang(M, FTransform::Identity, Plate);
			B->SetAbsolute(false, false, true);
			B->SetWorldScale3D(FVector::OneVector);
			B->SetRelativeLocation(FVector(0, 0, 8.) / Plate->GetRelativeScale3D());
		}
		// the fences are drawn with the cage; the plain ones stay as what one bumps into, and so do the gates
		const FString Gate = Folder + Str(P, TEXT("gate"));
		if (UStaticMesh* M = Str(P, TEXT("gate")).IsEmpty() || !FPackageName::DoesPackageExist(Gate) ? nullptr : LoadObject<UStaticMesh>(nullptr, *(Gate + TEXT(".") + FPackageName::GetShortName(Gate))))
		{
			for (const TWeakObjectPtr<UStaticMeshComponent>& W : C->Fence)
			{
				if (UStaticMeshComponent* Plain = W.Get())
				{
					Plain->SetVisibility(false);
				}
			}
			for (const TWeakObjectPtr<UStaticMeshComponent>& W : C->Gates)
			{
				if (UStaticMeshComponent* Plain = W.Get())
				{
					Plain->SetVisibility(false);
					UStaticMeshComponent* Drawn = Hang(M, FTransform::Identity, Plain);
					Drawn->SetAbsolute(false, false, true);
					Drawn->SetWorldScale3D(FVector::OneVector);
				}
			}
		}
	});
}

void UDHShipFrame::Dress(FLeaf& L, const FString& Mesh, const FTransform& At)
{
	// the leaves hang on the wings, which keep on being what one bumps into
	for (int32 I = 0; I < L.Wings.Num(); ++I)
	{
		UStaticMeshComponent* Body = L.Wings[I].Body.Get();
		const FString Path = Mesh + (L.Wings.Num() == 1 ? TEXT("") : I == 0 ? TEXT("_L") : TEXT("_R"));
		UStaticMesh* M = Body && FPackageName::DoesPackageExist(Path) ? LoadObject<UStaticMesh>(nullptr, *(Path + TEXT(".") + FPackageName::GetShortName(Path))) : nullptr;
		if (!M)
		{
			continue;
		}
		Body->SetVisibility(false);
		UStaticMeshComponent* C = Hang(M, FTransform::Identity, Body);
		// the box it hangs on is stretched to its measure, the leaf is not
		C->SetAbsolute(false, false, true);
		C->SetWorldScale3D(FVector::OneVector);
		const FTransform Rel = At.GetRelativeTransform(FTransform(L.Wings[I].At));
		C->SetRelativeLocationAndRotation(Rel.GetLocation() / Body->GetRelativeScale3D(), Rel.GetRotation());
	}
}

void UDHShipFrame::BookStation()
{
	FString Text, Folder;
	TSharedPtr<FJsonObject> O;
	if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("DragonsHeaven/Data/ship_station.json"))) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), O) || !O.IsValid()
		|| !O->TryGetStringField(TEXT("folder"), Folder))
	{
		return;
	}
	const TArray<TSharedPtr<FJsonValue>>* List = nullptr;
	if (O->TryGetArrayField(TEXT("doors"), List))
	{
		for (const TSharedPtr<FJsonValue>& V : *List)
		{
			const TSharedPtr<FJsonObject>* P = nullptr;
			FString Id, Leaf;
			if (!V->TryGetObject(P) || !(*P)->TryGetStringField(TEXT("id"), Id) || !(*P)->TryGetStringField(TEXT("leaf"), Leaf))
			{
				continue;
			}
			FLeaf* L = Leaves.FindByPredicate([&Id](const FLeaf& Q) { return Q.Door.Id == FName(*Id); });
			if (L && L->Wings.Num())
			{
				const FVector Along = L->Wings.Num() > 1 ? (L->Wings[1].At - L->Wings[0].At).GetSafeNormal2D() : L->Door.bAlongX ? FVector(0, 1, 0) : FVector(1, 0, 0);
				Dress(*L, Folder + Leaf, FTransform(Along.Rotation(), (L->Door.From + L->Door.To) * 0.5));
			}
		}
	}
	if (!O->TryGetArrayField(TEXT("pieces"), List))
	{
		return;
	}
	TArray<FSoftObjectPath> Want;
	for (const TSharedPtr<FJsonValue>& V : *List)
	{
		const TSharedPtr<FJsonObject>* P = nullptr;
		const TArray<TSharedPtr<FJsonValue>>* At = nullptr;
		FString Mesh, Part;
		if (!V->TryGetObject(P) || !(*P)->TryGetStringField(TEXT("mesh"), Mesh) || !(*P)->TryGetStringField(TEXT("part"), Part) || !(*P)->TryGetArrayField(TEXT("at"), At) || !FPackageName::DoesPackageExist(Folder + Mesh))
		{
			continue;
		}
		FMany& M = Many.AddDefaulted_GetRef();
		M.Group = FName(*Part);
		M.Mesh = FSoftObjectPath(Folder + Mesh + TEXT(".") + Mesh);
		for (const TSharedPtr<FJsonValue>& Q : *At)
		{
			const TArray<TSharedPtr<FJsonValue>>* N = nullptr;
			if (Q->TryGetArray(N) && N->Num() >= 5)
			{
				const auto Num = [N](int32 I) { return (*N)[I]->AsNumber(); };
				M.At.Emplace(FRotator(0., Num(3), 0.), FVector(Num(0), Num(1), Num(2)), FVector(Num(4), 1., 1.));
			}
		}
		Want.Add(M.Mesh);
	}
	if (Want.IsEmpty())
	{
		return;
	}
	LoadingMany = UAssetManager::GetStreamableManager().RequestAsyncLoad(Want, FStreamableDelegate::CreateWeakLambda(this, [this]
	{
		for (FMany& M : Many)
		{
			UStaticMesh* Mesh = Cast<UStaticMesh>(M.Mesh.ResolveObject());
			if (!Mesh || M.Body.IsValid())
			{
				continue;
			}
			UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(GetOwner());
			C->SetMobility(EComponentMobility::Movable);
			C->SetupAttachment(Base());
			C->SetStaticMesh(Mesh);
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			C->SetGenerateOverlapEvents(false);
			C->SetCanEverAffectNavigation(false);
			C->bReceivesDecals = true;	// the marks of shots
			C->SetRenderCustomDepth(true);
			C->SetCustomDepthStencilValue(3);
			// small things are not drawn from where nobody could make them out
			const float Size = Mesh->GetBounds().SphereRadius;
			if (Size < 420.f)
			{
				C->SetCullDistances(int32(Size * 70.f), int32(Size * 85.f));
			}
			C->RegisterComponent();
			C->AddInstances(M.At, false);
			M.Body = C;
			// what has its meshes needs no boxes to look at
			for (auto& [Of, P] : Pieces)
			{
				if (P.Group == M.Group)
				{
					C->SetVisibility(!P.bGone);
					for (const TWeakObjectPtr<UPrimitiveComponent>& W : P.Grey)
					{
						if (UPrimitiveComponent* G = W.Get())
						{
							G->DestroyComponent();
						}
					}
					P.Grey.Reset();
				}
			}
		}
		LoadingMany.Reset();
	}));
}

void UDHShipFrame::Bars(FName Net, int32 Opening, bool bOpen)
{
	for (FCover& C : Covers)
	{
		if (C.Net == Net && C.Opening == Opening)
		{
			C.Want = bOpen ? 1.f : 0.f;
		}
	}
}

/** The few things that move by themselves: the great wheel, the covers of the shafts. */
void UDHShipFrame::Turns(float DeltaTime)
{
	for (auto& [Of, P] : Pieces)
	{
		if (UStaticMeshComponent* C = P.Spin.IsZero() || !P.bShown ? nullptr : P.Body.Get())
		{
			if (C->WasRecentlyRendered(0.3f))
			{
				C->AddLocalRotation(P.Spin * DeltaTime);
			}
		}
	}
	for (FCover& C : Covers)
	{
		UStaticMeshComponent* B = C.Body.Get();
		if (!B || FMath::IsNearlyEqual(C.Open, C.Want, 0.001f))
		{
			continue;
		}
		C.Open = FMath::FInterpConstantTo(C.Open, C.Want, DeltaTime, 3.2f);
		// it hangs on its left edge, half a metre from its middle, and swings into the room
		const FVector Edge(-50., 0., 0.);
		const FRotator Turn(0., -105. * FMath::SmoothStep(0.f, 1.f, C.Open), 0.);
		B->SetRelativeTransform(FTransform(Turn, Edge - Turn.RotateVector(Edge)) * C.At);
	}
}

UStaticMeshComponent* UDHShipFrame::Hang(UStaticMesh* Mesh, const FTransform& At, USceneComponent* To)
{
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(GetOwner());
	C->SetMobility(EComponentMobility::Movable);
	C->SetupAttachment(To);
	C->SetStaticMesh(Mesh);
	C->SetRelativeTransform(At);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetGenerateOverlapEvents(false);
	C->SetCanEverAffectNavigation(false);
	C->bReceivesDecals = true;	// the marks of shots
	C->SetRenderCustomDepth(true);
	C->SetCustomDepthStencilValue(3);
	C->RegisterComponent();
	return C;
}

void UDHShipFrame::Look()
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!PC || !PC->PlayerCameraManager)
	{
		return;
	}
	const FVector Eye = Base()->GetComponentTransform().InverseTransformPosition(PC->PlayerCameraManager->GetCameraLocation());
	for (const FCover& C : Covers)
	{
		const FPiece* Room = Pieces.Find(C.Room);
		if (UStaticMeshComponent* B = Room ? C.Body.Get() : nullptr)
		{
			B->SetVisibility(Room->bShown && FVector::DistSquared(Eye, C.At.GetLocation()) < FMath::Square(6000.));
		}
	}
	for (auto& [Of, P] : Pieces)
	{
		const double Off = FMath::Sqrt(P.Extent.ComputeSquaredDistanceToPoint(Eye));
		const bool bShow = !P.bGone && (bIsStation || Off < (P.bShown ? DHShipFrameLook::Far : DHShipFrameLook::Near));
		if (bShow && !P.Mesh.IsEmpty() && !P.Body.IsValid() && !P.Loading.IsValid())
		{
			const FName Which = Of;
			P.Loading = UAssetManager::GetStreamableManager().RequestAsyncLoad(FSoftObjectPath(P.Mesh), FStreamableDelegate::CreateWeakLambda(this, [this, Which]
			{
				FPiece* Q = Pieces.Find(Which);
				UStaticMesh* M = Q ? Cast<UStaticMesh>(FSoftObjectPath(Q->Mesh).ResolveObject()) : nullptr;
				if (!M || Q->Body.IsValid())
				{
					return;
				}
				Q->Body = Hang(M, Q->At, Base());
				Q->Body->SetVisibility(Q->bShown);
				for (const TWeakObjectPtr<UPrimitiveComponent>& W : Q->Grey)
				{
					if (UPrimitiveComponent* C = W.Get())
					{
						C->DestroyComponent();
					}
				}
				Q->Grey.Reset();
			}));
		}
		if (bShow == P.bShown)
		{
			continue;
		}
		P.bShown = bShow;
		for (const TWeakObjectPtr<UPrimitiveComponent>& W : P.Grey)
		{
			if (UPrimitiveComponent* C = W.Get())
			{
				C->SetVisibility(bShow);
			}
		}
		if (UStaticMeshComponent* C = P.Body.Get())
		{
			C->SetVisibility(bShow);
		}
	}
}

void UDHShipFrame::Build(bool bStation)
{
	if (bBuilt || !Base())
	{
		return;
	}
	bBuilt = true;
	bIsStation = bStation;
	Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	Paint = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	for (int32 Kind = 0; Kind < DHShipSolid::Num; ++Kind)
	{
		UMaterialInstanceDynamic* M = Paint ? UMaterialInstanceDynamic::Create(Paint, this) : nullptr;
		if (M)
		{
			M->SetVectorParameterValue(TEXT("Color"), DHShipFrameLook::Colour[Kind]);
		}
		Tints.Add(M);
	}
	const FDHShipPlan& Plan = FDHShipPlan::Get();
	const FDHShipPlan::FGround& G = bStation ? Plan.Station : Plan.Ship;
	for (const auto& [Name, Boxes] : G.Solid)
	{
		// panes stop people and shots but not the eyes of guards, who ask for what stands fast; a railing stops people only
		for (const int32 Pass : {-1, int32(DHShipSolid::Glass), int32(DHShipSolid::Rail)})
		{
			TArray<FDHShipBox> Mine = Boxes.FilterByPredicate([Pass](const FDHShipBox& B)
			{
				return !B.bThin && (Pass >= 0 ? B.Kind == Pass : B.Kind != DHShipSolid::Glass && B.Kind != DHShipSolid::Rail);
			});
			TArray<TArrayView<FDHShipBox>> Cells;
			if (!Mine.IsEmpty())
			{
				Halve(Mine, 64, Cells);
			}
			for (const TArrayView<FDHShipBox>& Cell : Cells)
			{
				UDHBoxesComponent* C = NewObject<UDHBoxesComponent>(GetOwner());
				C->SetupAttachment(Base());
				C->SetBoxes(TArray<FDHShipBox>(Cell), [](const FDHShipBox&) { return true; });
				if (Pass >= 0)
				{
					C->SetCollisionObjectType(ECC_WorldDynamic);
					C->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
				}
				if (Pass == DHShipSolid::Rail)
				{
					C->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
				}
				C->RegisterComponent();
				Parts.FindOrAdd(Name).Add(C);
			}
		}
		Grey(Boxes, Name);
	}
	// ---- doors. In the stair houses only those that can be locked
	for (const FDHShipDoor& D : G.Doors)
	{
		if (D.bStair && D.Lock.Id.IsNone())
		{
			continue;
		}
		FLeaf& L = Leaves.AddDefaulted_GetRef();
		L.Door = D;
		const FLinearColor Tint = D.Lock.Id.IsNone() ? DHShipFrameLook::Leaf : DHShipFrameLook::Locked;
		const FVector Mid = (D.From + D.To) * 0.5 + FVector(0, 0, D.Height * 0.5);
		const FVector Along = D.bAlongX ? FVector(0, 1, 0) : FVector(1, 0, 0);
		const float Thick = D.Lock.Id.IsNone() ? 12.f : 22.f;
		const auto Wing = [&](const FVector& At, float Width) -> FLeaf::FWing&
		{
			FLeaf::FWing& W = L.Wings.AddDefaulted_GetRef();
			W.At = At;
			W.Body = Slab(At, D.bAlongX ? FVector(Thick, Width, D.Height) : FVector(Width, Thick, D.Height), Tint);
			return W;
		};
		if (D.Kind == TEXT("vault") || D.Kind == TEXT("safe"))
		{
			// one heavy leaf on a hinge, opening away from whoever comes with a key
			const FVector Way = (D.To - D.From).GetSafeNormal2D();
			const FVector To = Way.IsNearlyZero() ? (D.bAlongX ? FVector(1, 0, 0) : FVector(0, 1, 0)) : Way;
			FLeaf::FWing& W = Wing(Mid, D.Width);
			W.Hinge = Mid - Along * D.Width * 0.5;
			W.Turn = FVector::CrossProduct(Along, To).Z > 0. ? 96.f : -96.f;
		}
		else if (D.Width > 350.f)
		{
			Wing(Mid, D.Width).Slide = FVector(0, 0, D.Height * 0.94);
		}
		else
		{
			// the first half is on the left of somebody going from A to B turned as the meshes are: x along the wall
			const FVector Go = (D.To - D.From).GetSafeNormal2D();
			const FVector Side = Go.IsNearlyZero() ? Along : FVector(Go.Y, -Go.X, 0);
			for (const int32 S : {-1, 1})
			{
				Wing(Mid + Side * (S * D.Width * 0.25), D.Width * 0.5).Slide = Side * (S * D.Width * 0.47);
			}
		}
	}
	if (!bStation)
	{
		// ---- what leads outside, open as long as the ship stands
		for (const FDHShipWayIn& W : Plan.WaysIn)
		{
			if (W.Kind == TEXT("ramp"))
			{
				continue;		// the mouth of the ship has a door of its own
			}
			FLeaf& L = Leaves.AddDefaulted_GetRef();
			L.bHatch = true;
			L.Open = L.Want = 1.f;
			L.Door.Id = W.Id;
			L.Door.From = L.Door.To = W.At;
			if (W.Kind == TEXT("ladder"))
			{
				FLeaf::FWing& Q = L.Wings.AddDefaulted_GetRef();
				Q.At = W.At - FVector(0, 0, 14);
				Q.Slide = FVector(150, 0, -8);
				Q.Body = Slab(Q.At + Q.Slide, FVector(145, 145, 24), DHShipFrameLook::Leaf);
			}
			else
			{
				const bool bX = FMath::Abs(W.Out.X - W.At.X) > FMath::Abs(W.Out.Y - W.At.Y);
				FLeaf::FWing& Q = L.Wings.AddDefaulted_GetRef();
				Q.At = W.At + FVector(0, 0, W.Height * 0.5) + (W.Out - W.At).GetSafeNormal2D() * 12.;
				Q.Slide = bX ? FVector(0, W.Width * 1.03, 0) : FVector(W.Width * 1.03, 0, 0);
				Q.Body = Slab(Q.At + Q.Slide, bX ? FVector(14, W.Width, W.Height) : FVector(W.Width, 14, W.Height), DHShipFrameLook::Leaf);
			}
		}
		// ---- lifts: a plate, a fence on three sides of every floor and a gate that is up unless the plate is there
		for (const FDHShipLift& F : Plan.Lifts)
		{
			const int32 I = Cages.Num();
			FCage& C = Cages.AddDefaulted_GetRef();
			C.Lift = F;
			C.Z = F.Floors[0];
			C.Plate = Slab(FVector(F.At, C.Z - 8.), FVector(F.Size.X - 6., F.Size.Y - 6., 18.), DHShipFrameLook::Plate);
			for (const double Z : F.Floors)
			{
				const FVector M(F.At, Z + 60.);
				const double X = F.Size.X * 0.5 + 8., Y = F.Size.Y * 0.5 + 8.;
				C.Fence.Add(Slab(M + FVector(0, Y, 0), FVector(F.Size.X + 24., 8, 120), DHShipFrameLook::Plate));
				C.Fence.Add(Slab(M + FVector(X, 0, 0), FVector(8, F.Size.Y + 8., 120), DHShipFrameLook::Plate));
				C.Fence.Add(Slab(M - FVector(X, 0, 0), FVector(8, F.Size.Y + 8., 120), DHShipFrameLook::Plate));
				C.Gates.Add(Slab(M - FVector(0, Y, 0), FVector(F.Size.X + 8., 8, 120), DHShipFrameLook::Locked));
			}
			if (UDHInteractSubsystem* Use = UDHInteractSubsystem::Get(this))
			{
				Use->Ask(this, [this, I](const ADHAvocet& Her, const FVector& Feet, TArray<FDHUse>& Out)
				{
					const FCage& Cage = Cages[I];
					const FTransform T = Base()->GetComponentTransform();
					const FVector At = T.InverseTransformPosition(Feet);
					const FVector2D Off = FVector2D(At) - Cage.Lift.At;
					int32 Floor = INDEX_NONE;
					for (int32 K = 0; K < Cage.Lift.Floors.Num(); ++K)
					{
						Floor = FMath::Abs(Cage.Lift.Floors[K] - At.Z) < 70. ? K : Floor;
					}
					const bool bOn = FMath::Abs(Off.X) < Cage.Lift.Size.X * 0.5 + 5. && FMath::Abs(Off.Y) < Cage.Lift.Size.Y * 0.5 + 5. && FMath::Abs(At.Z - Cage.Z) < 60.;
					const bool bMoves = FMath::Abs(Cage.Lift.Floors[Cage.Goal] - Cage.Z) > 2.;
					if (bMoves || Floor == INDEX_NONE)
					{
						return;
					}
					FDHUse U;
					U.What = LOCTEXT("Lift", "Lift");
					U.Height = 140.f;
					if (bOn)
					{
						// from every floor to the next, and from the last back to the first
						const int32 To = (Floor + 1) % Cage.Lift.Floors.Num();
						U.At = Feet;
						U.Reach = 60.f;
						U.Rank = 2;
						U.About = To > Floor ? LOCTEXT("LiftUp", "Up") : LOCTEXT("LiftDown", "Down");
						U.Do = [this, I, To] { CallLift(I, To); return true; };
						Out.Add(U);
					}
					else if (Cage.Goal != Floor && Off.Y < 0. && FMath::Abs(Off.Y) < Cage.Lift.Size.Y * 0.5 + 190. && FMath::Abs(Off.X) < Cage.Lift.Size.X * 0.5 + 40.)
					{
						U.At = Feet;
						U.Reach = 60.f;
						U.About = LOCTEXT("LiftCall", "Call it");
						U.Do = [this, I, Floor] { CallLift(I, Floor); return true; };
						Out.Add(U);
					}
				});
			}
		}
		Book();
	}
	else
	{
		BookStation();
	}
}

void UDHShipFrame::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UDHInteractSubsystem* Use = UDHInteractSubsystem::Get(this))
	{
		Use->Forget(this);
	}
	if (UDHVentSubsystem* V = UDHVentSubsystem::Get(this))
	{
		V->OnBars.Remove(BarsHandle);
	}
	if (LoadingMany)
	{
		LoadingMany->CancelHandle();
	}
	Super::EndPlay(Reason);
}

void UDHShipFrame::Show(FName Group, bool bShown)
{
	if (const TArray<TWeakObjectPtr<USceneComponent>>* All = Parts.Find(Group))
	{
		for (const TWeakObjectPtr<USceneComponent>& W : *All)
		{
			if (UPrimitiveComponent* C = Cast<UPrimitiveComponent>(W.Get()))
			{
				C->SetCollisionEnabled(bShown ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
			}
		}
	}
	for (auto& [Of, P] : Pieces)
	{
		P.bGone = P.Group == Group ? !bShown : P.bGone;
	}
	for (const FMany& M : Many)
	{
		if (UInstancedStaticMeshComponent* C = M.Group == Group ? M.Body.Get() : nullptr; C && C->IsVisible() != bShown)
		{
			C->SetVisibility(bShown);
		}
	}
	SinceNear = 1.f;
}

void UDHShipFrame::SetSealed(bool bOn)
{
	bSealed = bOn;
	for (FLeaf& L : Leaves)
	{
		if (L.bHatch)
		{
			L.Want = bOn ? 0.f : 1.f;
		}
	}
}

void UDHShipFrame::BeforeLock(const FDHShipDoor& D, bool bFromB, FVector& At, float& Yaw)
{
	// the leaf hangs in the middle of the passage and is a hand thick; she kneels half a metre before it
	const FVector Way = (D.bAlongX ? FVector(D.To.X >= D.From.X ? 1 : -1, 0, 0) : FVector(0, D.To.Y >= D.From.Y ? 1 : -1, 0)) * (bFromB ? -1. : 1.);
	At = (D.From + D.To) * 0.5 - Way * 62.;
	Yaw = Way.Rotation().Yaw;
}

// ---------------------------------------------------------------------------------------------- what moves
void UDHShipFrame::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (bBuilt)
	{
		Doors(DeltaTime);
		Lifts(DeltaTime);
		Turns(DeltaTime);
		SinceNear += DeltaTime;
		if (SinceNear > 0.3f)
		{
			SinceNear = 0.f;
			Look();
		}
	}
}

void UDHShipFrame::Doors(float DeltaTime)
{
	SinceLook += DeltaTime;
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Her = PC ? PC->GetPawn() : nullptr;
	if (SinceLook > 0.1f && Her)
	{
		SinceLook = 0.f;
		const FTransform T = Base()->GetComponentTransform();
		const FVector At = T.InverseTransformPosition(Her->GetActorLocation());
		TArray<FVector, TInlineAllocator<48>> People;
		for (TActorIterator<ADHFighter> It(GetWorld()); It; ++It)
		{
			if (It->Vitals->IsAlive() && !It->IsHidden())
			{
				People.Add(T.InverseTransformPosition(It->GetActorLocation()));
			}
		}
		for (FLeaf& L : Leaves)
		{
			if (L.bHatch)
			{
				continue;
			}
			const FVector Mid = (L.Door.From + L.Door.To) * 0.5 + FVector(0, 0, 90);
			if (FVector::DistSquared(Mid, At) > FMath::Square(9000.))
			{
				L.Want = 0.f;
				continue;
			}
			// how far one is from it: along the passage it opens earlier than from the side
			const auto Near = [&L, &Mid](const FVector& P)
			{
				const FVector D = P - Mid;
				const double Along = FMath::Abs(L.Door.bAlongX ? D.X : D.Y), Side = FMath::Abs(L.Door.bAlongX ? D.Y : D.X);
				return FMath::Abs(D.Z) < 190. && Along < 260. && Side < L.Door.Width * 0.5 + 60.;
			};
			const bool bLocked = !L.Door.Lock.Id.IsNone() && !(IsOpen && IsOpen(L.Door.Lock.Id));
			bool bWanted = Near(At) && !bLocked;
			for (int32 I = 0; !bWanted && I < People.Num(); ++I)
			{
				// those who live here have keys; but nobody who only stands on guard beside it holds a locked door open
				bWanted = Near(People[I]) && (!bLocked || FVector::DistSquared(People[I], Mid) < FMath::Square(135.));
			}
			bWanted = bWanted && !L.bSealed;
			L.Stay = bWanted ? 1.6f : L.bSealed ? 0.f : L.Stay;
			L.Want = L.Stay > 0.f ? 1.f : 0.f;
		}
	}
	for (FLeaf& L : Leaves)
	{
		L.Stay = FMath::Max(L.Stay - DeltaTime, 0.f);
		if (FMath::IsNearlyEqual(L.Open, L.Want, 0.001f))
		{
			continue;
		}
		const bool bHeavy = L.Wings.Num() && (L.Wings[0].Slide.Z > 100. || L.Wings[0].Turn);
		L.Open = FMath::FInterpConstantTo(L.Open, L.Want, DeltaTime, bHeavy ? 0.7f : 2.6f);
		Swing(L);
	}
}

void UDHShipFrame::Swing(FLeaf& L)
{
	const float A = FMath::SmoothStep(0.f, 1.f, L.Open);
	for (const FLeaf::FWing& W : L.Wings)
	{
		if (UStaticMeshComponent* C = W.Body.Get())
		{
			const FRotator Turn(0.f, W.Turn * A, 0.f);
			C->SetRelativeLocationAndRotation(W.Turn ? W.Hinge + Turn.RotateVector(W.At - W.Hinge) : W.At + W.Slide * A, Turn);
		}
	}
}

void UDHShipFrame::Seal(FName Door, bool bOn)
{
	for (FLeaf& L : Leaves)
	{
		if ((L.Door.Id == Door || L.Door.Lock.Id == Door) && L.bSealed != bOn)
		{
			L.bSealed = bOn;
			L.Stay = 0.f;
			L.Want = 0.f;
		}
	}
}

void UDHShipFrame::CallLift(int32 Cage, int32 Floor)
{
	if (Cages.IsValidIndex(Cage) && Cages[Cage].Lift.Floors.IsValidIndex(Floor))
	{
		Cages[Cage].Goal = Floor;
		Cages[Cage].Wait = 0.7f;
	}
}

void UDHShipFrame::Lifts(float DeltaTime)
{
	for (FCage& C : Cages)
	{
		const double Goal = C.Lift.Floors[C.Goal];
		C.Wait = FMath::Max(C.Wait - DeltaTime, 0.f);
		for (int32 I = 0; I < C.Gates.Num(); ++I)
		{
			if (UStaticMeshComponent* G = C.Gates[I].Get())
			{
				const bool bHere = FMath::Abs(C.Lift.Floors[I] - C.Z) < 2. && FMath::Abs(Goal - C.Z) < 2.;
				FVector At = G->GetRelativeLocation();
				const double Want = C.Lift.Floors[I] + (bHere ? -61. : 60.);
				if (FMath::Abs(At.Z - Want) > 0.5)
				{
					At.Z = FMath::FInterpConstantTo(At.Z, Want, DeltaTime, 260.f);
					G->SetRelativeLocation(At);
				}
			}
		}
		if (C.Wait > 0.f || FMath::Abs(Goal - C.Z) < 0.1)
		{
			continue;
		}
		// slower at both ends
		const double Left = FMath::Abs(Goal - C.Z);
		const double Speed = FMath::Clamp(Left * 1.4, 25., double(C.Lift.Speed));
		C.Z = FMath::FInterpConstantTo(C.Z, Goal, DeltaTime, Speed);
		if (UStaticMeshComponent* P = C.Plate.Get())
		{
			FVector At = P->GetRelativeLocation();
			At.Z = C.Z - 8.;
			P->SetRelativeLocation(At);
		}
	}
}

FString UDHShipFrame::Report() const
{
	int32 Open = 0, Locked = 0, Bodies = 0, Shown = 0, Dressed = 0;
	for (const auto& [Name, All] : Parts)
	{
		Bodies += All.Num();
	}
	for (const auto& [Name, P] : Pieces)
	{
		Shown += P.bShown ? 1 : 0;
		Dressed += P.Body.IsValid() ? 1 : 0;
	}
	for (const FLeaf& L : Leaves)
	{
		Open += L.Open > 0.5f ? 1 : 0;
		Locked += !L.Door.Lock.Id.IsNone() && !(IsOpen && IsOpen(L.Door.Lock.Id)) ? 1 : 0;
	}
	FString S = FString::Printf(TEXT("%s: %d bodies, %d pieces (%d shown, %d dressed), %d doors, %d open, %d locked, sealed %d"), bIsStation ? *FString::Printf(TEXT("station (%d kinds of mesh)"), Many.Num()) : TEXT("ship"), Bodies, Pieces.Num(), Shown, Dressed, Leaves.Num(), Open, Locked, bSealed);
	for (const FCage& C : Cages)
	{
		S += FString::Printf(TEXT(", lift %s at %.1f m"), *C.Lift.Id.ToString(), C.Z / 100.);
	}
	return S;
}

// ---------------------------------------------------------------------------------------------- the station
ADHStation::ADHStation()
{
	PrimaryActorTick.bCanEverTick = false;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
	Frame = CreateDefaultSubobject<UDHShipFrame>(TEXT("Frame"));
}

ADHStation* ADHStation::Get(const UObject* Context, bool bCome)
{
	UWorld* W = Context ? Context->GetWorld() : nullptr;
	if (!W)
	{
		return nullptr;
	}
	for (TActorIterator<ADHStation> It(W); It; ++It)
	{
		return *It;
	}
	FActorSpawnParameters P;
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	return bCome ? W->SpawnActor<ADHStation>(FDHShipPlan::Get().StationAt, FRotator::ZeroRotator, P) : nullptr;
}

void ADHStation::BeginPlay()
{
	Super::BeginPlay();
	Frame->Build(true);
	ReadLamps();
	if (Lamps.Num())
	{
		GetWorldTimerManager().SetTimer(Watch, this, &ADHStation::Burn, 0.05f, true);
	}
}

void ADHStation::ReadLamps()
{
	FString Text;
	TSharedPtr<FJsonObject> O;
	const TArray<TSharedPtr<FJsonValue>>* List = nullptr;
	if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("DragonsHeaven/Data/ship_station.json"))) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), O) || !O.IsValid()
		|| !O->TryGetArrayField(TEXT("lamps"), List))
	{
		return;
	}
	for (const TSharedPtr<FJsonValue>& V : *List)
	{
		const TSharedPtr<FJsonObject>* P = nullptr;
		const TArray<TSharedPtr<FJsonValue>>* At = nullptr;
		if (!V->TryGetObject(P) || !(*P)->TryGetArrayField(TEXT("at"), At) || At->Num() < 3)
		{
			continue;
		}
		double Power = 1., Reach = 15.;
		FString Room, Colour;
		(*P)->TryGetNumberField(TEXT("power"), Power);
		(*P)->TryGetNumberField(TEXT("reach"), Reach);
		(*P)->TryGetStringField(TEXT("room"), Room);
		(*P)->TryGetStringField(TEXT("colour"), Colour);
		FLamp& L = Lamps.AddDefaulted_GetRef();
		L.At = FVector((*At)[0]->AsNumber(), (*At)[1]->AsNumber(), (*At)[2]->AsNumber()) * 100.;
		L.Reach = float(Reach) * 100.f;
		// as aboard: a lamp in a hall has further to shine than one in a small room
		L.Strength = float(Power * 2.2 * FMath::Pow(FMath::Max(Reach, 8.) / 15., 1.4)) * (Room == TEXT("yard") ? 1.f : 0.42f);		// in the houses several shine on one floor
		L.Tint = Colour == TEXT("cold") ? FLinearColor(0.62f, 0.84f, 1.f) : Colour == TEXT("red") ? FLinearColor(1.f, 0.24f, 0.14f) : FLinearColor(1.f, 0.552f, 0.188f);		// the lamps of the city, whose light the paint knows
		L.bYard = Room == TEXT("yard");
	}
	TSharedPtr<FJsonObject> Numbers;
	if (Lamps.Num() && FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("DragonsHeaven/Data/ship_light.json"))) && FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Numbers) && Numbers.IsValid())
	{
		TArray<UDHShipLight::FLamp> Leading;
		for (const FLamp& L : Lamps)
		{
			UDHShipLight::FLamp& To = Leading.Add_GetRef({L.At, TEXT("yard"), L.Tint, 0.9f, FBox::BuildAABB(FVector(L.At.X, L.At.Y, 1000.), FVector(2000., 2000., 1000.))});
			const TArray<TPair<FBox, float>>& Houses = FDHShipPlan::Get().Houses;
			for (int32 I = 0; I < Houses.Num() && !L.bYard; ++I)
			{
				if (Houses[I].Key.ExpandBy(40.).IsInside(L.At))
				{
					To.Area = FName(TEXT("house"), I + 1);
					To.Room = Houses[I].Key;
					To.Room.Min.Z = 0.;
				}
			}
		}
		Keys = NewObject<UDHShipLight>(this);
		Keys->RegisterComponent();
		Keys->Read(*Numbers, Leading, false);
	}
}

void ADHStation::Burn()
{
	static constexpr int32 Most = 14;
	static constexpr double Far = 6000.;
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const FVector World = PC && PC->PlayerCameraManager ? PC->PlayerCameraManager->GetCameraLocation() : FVector(0, 0, -1e7);
	TArray<TPair<double, int32>, TInlineAllocator<128>> Near;
	TArray<FName> InSight;
	const ADHAirship* Ship = ADHAirship::Get(this);                         // aboard, the ship has lamps of its own
	if (Holds(World) && !(Ship && Ship->Holds(World)))
	{
		const UDHSkySubsystem* Sky = UDHSkySubsystem::Get(this);
		const bool bEvening = !Sky || Sky->LampsBurn();
		const FVector Eye = ToStation(World);
		const FBox* House = nullptr;
		for (const TPair<FBox, float>& H : FDHShipPlan::Get().Houses)
		{
			House = H.Key.ExpandBy(40.).IsInside(Eye) ? &H.Key : House;
		}
		if (House)
		{
			InSight.Add(FName(TEXT("house"), FDHShipPlan::Get().Houses.IndexOfByPredicate([House](const TPair<FBox, float>& H) { return &H.Key == House; }) + 1));
		}
		if (bEvening)
		{
			InSight.Add(TEXT("yard"));
		}
		for (int32 I = 0; I < Lamps.Num(); ++I)
		{
			// a house is lit as a whole while one is in it
			const double D = FVector::Dist(Lamps[I].At, Eye) * (House && !Lamps[I].bYard && House->IsInside(Lamps[I].At) ? 0.35 : 1.);
			if (D < Far && (bEvening || !Lamps[I].bYard))
			{
				Near.Emplace(D, I);
			}
		}
		Near.Sort([](const TPair<double, int32>& A, const TPair<double, int32>& B) { return A.Key < B.Key; });
	}
	if (Keys)
	{
		Keys->Burn(InSight, ToStation(World), 0.05f, false, 0.f, 1.f, {}, 1.f);
	}
	while (Near.Num() && Lights.Num() < Most)
	{
		UPointLightComponent* L = NewObject<UPointLightComponent>(this);
		L->SetMobility(EComponentMobility::Movable);
		L->SetupAttachment(RootComponent);
		L->SetCastShadows(false);
		L->SetIntensityUnits(ELightUnits::Unitless);
		L->bUseInverseSquaredFalloff = false;
		L->LightFalloffExponent = 2.2f;
		L->SetIntensity(0.f);
		L->SetVisibility(false);
		L->RegisterComponent();
		Lights.Add(L);
	}
	const double Edge = Near.Num() > Lights.Num() ? Near[Lights.Num()].Key : Far;
	for (int32 I = 0; I < Lights.Num(); ++I)
	{
		UPointLightComponent* L = Lights[I];
		// it has gone out by the time another takes its place
		const float On = I < Near.Num() ? float(FMath::Clamp((Edge - Near[I].Key) / 350., 0., 1.)) : 0.f;
		if (On > 0.01f)
		{
			const FLamp& B = Lamps[Near[I].Value];
			L->SetRelativeLocation(B.At);
			L->SetAttenuationRadius(B.Reach);
			L->SetLightColor(B.Tint);
			L->SetIntensity(B.Strength * On * (Keys ? Keys->Fill(Near[I].Value) : 1.f));
		}
		L->SetVisibility(On > 0.01f);
	}
}

bool ADHStation::Holds(const FVector& World, float Slack) const
{
	const FVector P = ToStation(World);
	const FVector2D H = FDHShipPlan::Get().StationHalf;
	return FMath::Abs(P.X) < H.X + Slack && FMath::Abs(P.Y) < H.Y + Slack && P.Z > -500. && P.Z < 9000.;
}

#undef LOCTEXT_NAMESPACE
