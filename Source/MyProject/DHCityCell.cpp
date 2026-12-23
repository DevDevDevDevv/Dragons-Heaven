#include "DHCityCell.h"

#include "DHCityData.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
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

// ---------------------------------------------------------------------------------------------- the tram
ADHTram::ADHTram()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.f;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	for (int32 I = 0; I < 3; ++I)
	{
		UStaticMeshComponent* C = CreateDefaultSubobject<UStaticMeshComponent>(*FString::Printf(TEXT("Car%d"), I));
		C->SetupAttachment(RootComponent);
		C->SetMobility(EComponentMobility::Movable);
		C->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
		C->SetGenerateOverlapEvents(false);
		C->SetCanEverAffectNavigation(false);
		C->SetRenderCustomDepth(true);
		C->SetCustomDepthStencilValue(2);
		Cars.Add(C);
	}
}

void ADHTram::BeginPlay()
{
	Super::BeginPlay();
	for (UStaticMeshComponent* C : Cars)
	{
		C->SetStaticMesh(Car);
	}
	if (!City || City->Rail.Num() < 8 || City->Stops.Num() < 2 || !Car)
	{
		SetActorTickEnabled(false);
		return;
	}
	SetAlong(City->Stops[0].Along);
	Rest = Wait;
}

FVector ADHTram::RailAt(float D) const
{
	const float U = FMath::Clamp(D / 400.f, 0.f, float(City->Rail.Num()) - 1.001f);
	const int32 I = int32(U);
	return FMath::Lerp(City->Rail[I], City->Rail[I + 1], double(U - I));
}

void ADHTram::SetAlong(float To)
{
	Along = To;
	if (!City || City->Rail.Num() < 8)
	{
		return;
	}
	for (int32 I = 0; I < Cars.Num(); ++I)
	{
		const float Mid = Along + (I - 1) * 1235.f;
		const FVector A = RailAt(Mid - 380.f), B = RailAt(Mid + 380.f);
		Cars[I]->SetWorldLocationAndRotation((A + B) * 0.5, FRotator(0.f, float((B - A).Rotation().Yaw) - 90.f, float((B - A).Rotation().Pitch)));
	}
}

void ADHTram::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (Rest > 0.f)
	{
		Rest -= DeltaTime;
		return;
	}
	if (!City->Stops.IsValidIndex(Next))
	{
		Way = -Way;
		Next = FMath::Clamp(Next, 1, City->Stops.Num() - 2) ;
		if (City->Stops.Num() == 2)
		{
			Next = Way > 0 ? 1 : 0;
		}
	}
	const float Goal = City->Stops[Next].Along;
	const float Left = FMath::Abs(Goal - Along);
	// it gathers way and brakes softly: what is left decides how fast it may still be
	const float May = FMath::Sqrt(2.f * 90.f * FMath::Max(Left - 4.f, 0.f)) + 8.f;
	Pace = FMath::Min3(Pace + 80.f * DeltaTime, May, Speed);
	const float Step = FMath::Min(Pace * DeltaTime, Left);
	SetAlong(Along + Step * FMath::Sign(Goal - Along));
	if (Left - Step < 3.f)
	{
		Pace = 0.f;
		Rest = Wait;
		Next += Way;
	}
}

void ADHTram::Where(FVector& At, float& Yaw) const
{
	const UStaticMeshComponent* C = Cars.IsValidIndex(1) ? Cars[1].Get() : nullptr;
	At = C ? C->GetComponentLocation() : GetActorLocation();
	Yaw = C ? C->GetComponentRotation().Yaw + 90.f : 0.f;
}
