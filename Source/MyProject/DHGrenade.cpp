#include "DHGrenade.h"

#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DHAirship.h"
#include "DHBlast.h"
#include "DHCombatTypes.h"
#include "DHCrowdSubsystem.h"
#include "DHHoverVehicle.h"
#include "DHImpact.h"
#include "DHMech.h"
#include "DHVitalsComponent.h"
#include "DHWeaponData.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "Kismet/GameplayStatics.h"

namespace DHGrenadeLocal
{
	/** Half its thickness, cm. */
	static constexpr float Thick = 4.f;
	static constexpr float Gravity = 1.f;

	static FCollisionQueryParams Params(const AActor* Self, const APawn* By)
	{
		FCollisionQueryParams Q(SCENE_QUERY_STAT(DHGrenade), false, Self);
		Q.AddIgnoredActor(By);
		return Q;
	}
}

ADHGrenade::ADHGrenade()
{
	PrimaryActorTick.bCanEverTick = true;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	SetRootComponent(Mesh);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetCanEverAffectNavigation(false);
	Mesh->SetGenerateOverlapEvents(false);
	Mesh->SetRenderCustomDepth(true);
	Mesh->SetCustomDepthStencilValue(2);
}

ADHGrenade* ADHGrenade::Throw(APawn* By, const UDHWeaponData* Kind, const FTransform& From, const FVector& Speed)
{
	UWorld* W = By && Kind ? By->GetWorld() : nullptr;
	if (!W)
	{
		return nullptr;
	}
	FActorSpawnParameters P;
	P.Owner = By;
	P.Instigator = By;
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ADHGrenade* G = W->SpawnActor<ADHGrenade>(StaticClass(), From, P);
	if (G)
	{
		G->Kind = Kind;
		G->Mesh->SetStaticMesh(Kind->Mesh);
		G->Speed = Speed;
		G->Spin = FVector::CrossProduct(FVector::UpVector, Speed.GetSafeNormal()) * 620.f + FMath::VRand() * 160.f;
		G->Left = Kind->Fuse;
	}
	return G;
}

float ADHGrenade::GetRadius() const
{
	return Kind ? Kind->BlastRadius : 0.f;
}

FVector ADHGrenade::Toss(const UObject* Context, const UDHWeaponData& Kind, const FVector& From, const FVector& To)
{
	const float G = -Context->GetWorld()->GetGravityZ() * DHGrenadeLocal::Gravity, V = FMath::Max(Kind.ThrowSpeed, 100.f);
	const FVector Flat = (To - From).GetSafeNormal2D();
	const float X = FMath::Max((To - From).Size2D(), 1.f), Y = To.Z - From.Z;
	const float Disc = FMath::Pow(V, 4) - G * (G * X * X + 2.f * Y * V * V);
	const float Rise = Disc > 0.f ? FMath::Atan((V * V - FMath::Sqrt(Disc)) / (G * X)) : UE_PI * 0.25f;
	return (Flat * FMath::Cos(Rise) + FVector::UpVector * FMath::Sin(Rise)) * V;
}

bool ADHGrenade::Way(const APawn* By, const UDHWeaponData& Kind, const FVector& From, const FVector& Speed, TArray<FVector>& Points)
{
	const UWorld* W = By->GetWorld();
	const FCollisionQueryParams Q = DHGrenadeLocal::Params(nullptr, By);
	FVector At = From, V = Speed;
	Points.Reset();
	Points.Add(At);
	constexpr float Dt = 0.06f;
	for (float T = 0.f; T < 3.f; T += Dt)
	{
		V.Z += W->GetGravityZ() * DHGrenadeLocal::Gravity * Dt;
		const FVector To = At + V * Dt;
		FHitResult H;
		if (W->LineTraceSingleByChannel(H, At, To, ECC_Visibility, Q))
		{
			Points.Add(H.ImpactPoint);
			return true;
		}
		Points.Add(To);
		At = To;
	}
	return false;
}

const ADHGrenade* ADHGrenade::Near(const UObject* Context, const FVector& At, float Within)
{
	for (TActorIterator<ADHGrenade> It(Context->GetWorld()); It; ++It)
	{
		if (FVector::DistSquared(It->GetActorLocation(), At) < FMath::Square(Within))
		{
			return *It;
		}
	}
	return nullptr;
}

void ADHGrenade::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (!Kind)
	{
		Destroy();
		return;
	}
	Age += DeltaTime;
	Left -= DeltaTime;
	if (Left <= 0.f)
	{
		GoOff();
		return;
	}
	if (bStuck)
	{
		return;
	}
	const FCollisionQueryParams Q = DHGrenadeLocal::Params(this, GetInstigator());
	// aboard a ship under way everything that flies or lies inside goes along with it
	const FVector From = GetActorLocation() + ADHAirship::StepAt(this, GetActorLocation());
	if (bLies)
	{
		SetActorLocation(From);
		return;
	}
	Speed.Z += GetWorld()->GetGravityZ() * DHGrenadeLocal::Gravity * DeltaTime;
	FVector To = From + Speed * DeltaTime;
	FHitResult H;
	bool bHit = GetWorld()->SweepSingleByChannel(H, From, To, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(DHGrenadeLocal::Thick), Q);
	// people are found by nothing that is traced: it is stopped by them all the same
	APawn* Met = nullptr;
	const UDHVitalsComponent* Mine = UDHVitalsComponent::Of(GetInstigator());
	for (TActorIterator<ACharacter> It(GetWorld()); It && Age > 0.1f; ++It)
	{
		const UDHVitalsComponent* V = *It != GetInstigator() ? UDHVitalsComponent::Of(*It) : nullptr;
		if (V && V->IsAlive() && !(Mine && V->Team == Mine->Team) && FVector::DistSquared2D(It->GetActorLocation(), To) < FMath::Square(30.f) && FMath::Abs(It->GetActorLocation().Z - To.Z) < 90.f)
		{
			Met = *It;
			break;
		}
	}
	if (Kind->bSticks && (bHit || Met))
	{
		bStuck = true;
		const ACharacter* Who = Cast<ACharacter>(Met);
		USceneComponent* On = Who ? static_cast<USceneComponent*>(Who->GetMesh()) : H.GetComponent();
		SetActorLocationAndRotation(Who ? To : FVector(H.ImpactPoint + H.ImpactNormal * 2.f), Who ? GetActorQuat() : FRotationMatrix::MakeFromZ(H.ImpactNormal).ToQuat());
		if (On)
		{
			AttachToComponent(On, FAttachmentTransformRules::KeepWorldTransform, Who ? FName(TEXT("spine_02")) : H.BoneName);
		}
		FDHStock::Play(this, TEXT("SW_DH_BombStick"), GetActorLocation(), 0.8f, 1.f, 5000.f);
		return;
	}
	if (Met && !bHit)
	{
		const FVector Away = (To - Met->GetActorLocation()).GetSafeNormal2D();
		Speed = Away * Speed.Size2D() * 0.25f + FVector(0, 0, FMath::Min(Speed.Z, 0.f) * 0.5f);
		To = From;
	}
	if (bHit)
	{
		const float Into = -(Speed | H.ImpactNormal);
		To = H.Location + H.ImpactNormal * 0.5f;
		const FVector Along = Speed + H.ImpactNormal * Into;
		// sand swallows most of it, paving throws it back
		const bool bSand = FDHStock::IsSand(H);
		Speed = Along * (bSand ? 0.45f : 0.72f) + H.ImpactNormal * Into * (bSand ? 0.12f : 0.38f);
		Spin = FVector::CrossProduct(H.ImpactNormal, Speed) / DHGrenadeLocal::Thick * 14.f;
		if (Into > 90.f)
		{
			FDHStock::Play(this, TEXT("SW_DH_BombBounce"), To, FMath::Clamp(Into / 700.f, 0.2f, 0.9f), FMath::FRandRange(0.94f, 1.06f), 5000.f);
			UDHCrowdSubsystem::Noise(this, To, 700.f);
		}
		if (H.ImpactNormal.Z > 0.7f && Speed.SizeSquared() < FMath::Square(45.f))
		{
			bLies = true;
		}
	}
	const float Turn = Spin.Size() * DeltaTime;
	const FQuat R = Turn > 0.01f ? FQuat(Spin.GetSafeNormal(), FMath::DegreesToRadians(Turn)) * GetActorQuat() : GetActorQuat();
	SetActorLocationAndRotation(To, R);
}

void ADHGrenade::GoOff()
{
	const FVector At = GetActorLocation();
	APawn* By = GetInstigator();
	if (UDHBlastSubsystem* B = UDHBlastSubsystem::Get(this))
	{
		// what is seen and heard is a missile's; the harm is this one's own
		B->Burst(EDHBlastTier::Missile, At, bStuck ? GetActorUpVector() : FVector::UpVector, this, nullptr, 0.f);
		B->Harm(At + FVector(0, 0, 12.f), Kind->BlastRadius, Kind->Damage, Kind->Push, this);
	}
	if (Kind->MachineHarm > 1.f)
	{
		for (TActorIterator<APawn> It(GetWorld()); It; ++It)
		{
			if (!It->IsA<ADHMech>() && !It->IsA<ADHHoverVehicle>())
			{
				continue;
			}
			FVector Point;
			const UPrimitiveComponent* Root = Cast<UPrimitiveComponent>(It->GetRootComponent());
			const float Far = GetAttachParentActor() == *It ? 0.f : Root ? Root->GetClosestPointOnCollision(At, Point) : BIG_NUMBER;
			if (Far >= 0.f && Far < Kind->BlastRadius)
			{
				const float Share = 1.f - 0.8f * Far / Kind->BlastRadius;
				FHitResult H(*It, nullptr, At, FVector::UpVector);
				UGameplayStatics::ApplyPointDamage(*It, Kind->Damage * (Kind->MachineHarm - 1.f) * Share, FVector::DownVector, H, By ? By->GetController() : nullptr, this, UDHDamageBlast::StaticClass());
			}
		}
	}
	Destroy();
}
