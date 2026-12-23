#include "DHCityCell.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"

ADHCityCell::ADHCityCell()
{
	PrimaryActorTick.bCanEverTick = false;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Static);
}

UInstancedStaticMeshComponent* ADHCityCell::AddBatch(UStaticMesh* Mesh, const TArray<FTransform>& At, const TArray<float>& Data, float Far, int32 Stencil, bool bCollide, bool bShadow)
{
	if (!Mesh || At.IsEmpty())
	{
		return nullptr;
	}
	Modify();
	UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this, MakeUniqueObjectName(this, UInstancedStaticMeshComponent::StaticClass(), Mesh->GetFName()), RF_Transactional);
	C->CreationMethod = EComponentCreationMethod::Instance;
	C->SetMobility(EComponentMobility::Static);
	C->SetStaticMesh(Mesh);
	C->SetupAttachment(RootComponent);
	C->NumCustomDataFloats = 4;
	C->SetCollisionProfileName(bCollide ? UCollisionProfile::BlockAll_ProfileName : UCollisionProfile::NoCollision_ProfileName);
	C->SetGenerateOverlapEvents(false);
	C->SetCanEverAffectNavigation(false);
	C->SetCastShadow(bShadow);
	C->bAffectDistanceFieldLighting = false;
	C->bAffectDynamicIndirectLighting = false;
	C->SetRenderCustomDepth(true);
	C->SetCustomDepthStencilValue(Stencil);
	if (Far > 0.f)
	{
		C->SetCullDistances(int32(Far * 85.f), int32(Far * 100.f));
	}
	AddInstanceComponent(C);
	C->RegisterComponent();
	C->AddInstances(At, false, true);
	for (int32 I = 0; I < At.Num(); ++I)
	{
		for (int32 K = 0; K < 4; ++K)
		{
			C->SetCustomDataValue(I, K, Data.IsValidIndex(I * 4 + K) ? Data[I * 4 + K] : 1.f, false);
		}
	}
	C->MarkRenderStateDirty();
	MarkPackageDirty();
	return C;
}

void ADHCityCell::Clear()
{
	TArray<UInstancedStaticMeshComponent*> All;
	GetComponents(All);
	for (UInstancedStaticMeshComponent* C : All)
	{
		RemoveInstanceComponent(C);
		C->DestroyComponent();
	}
}
