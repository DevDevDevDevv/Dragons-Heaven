#include "DHVitalsComponent.h"
#include "DHProgress.h"

#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"

UDHVitalsComponent* UDHVitalsComponent::Of(const AActor* Actor)
{
	return Actor ? Actor->FindComponentByClass<UDHVitalsComponent>() : nullptr;
}

UDHVitalsComponent::UDHVitalsComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
	PrimaryComponentTick.TickInterval = 0.05f;
}

void UDHVitalsComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (IsResting())
	{
		Heal(RestRate * FMath::Min((SinceHit() - RestDelay) / 1.5f, 1.f) * DeltaTime);
	}
}

void UDHVitalsComponent::BeginPlay()
{
	Super::BeginPlay();
	Health = MaxHealth;
	SetComponentTickEnabled(RestRate > 0.f);
	AActor* A = GetOwner();
	A->OnTakePointDamage.AddDynamic(this, &UDHVitalsComponent::TookPoint);
	A->OnTakeRadialDamage.AddDynamic(this, &UDHVitalsComponent::TookRadial);
	A->OnTakeAnyDamage.AddDynamic(this, &UDHVitalsComponent::TookAny);
}

float UDHVitalsComponent::SinceHit() const
{
	return GetWorld() ? static_cast<float>(GetWorld()->GetTimeSeconds() - LastHit) : 100.f;
}

EDHBodyPart UDHVitalsComponent::PartAt(const FVector& Point, FName Bone) const
{
	if (!Bone.IsNone())
	{
		const FString B = Bone.ToString();
		if (B.Contains(TEXT("head")) || B.Contains(TEXT("neck")))
		{
			return EDHBodyPart::Head;
		}
		if (B.Contains(TEXT("arm")) || B.Contains(TEXT("hand")) || B.Contains(TEXT("clavicle")) || B.Contains(TEXT("thumb")) || B.Contains(TEXT("index"))
			|| B.Contains(TEXT("middle")) || B.Contains(TEXT("ring")) || B.Contains(TEXT("pinky")))
		{
			return EDHBodyPart::Arm;
		}
		if (B.Contains(TEXT("thigh")) || B.Contains(TEXT("calf")) || B.Contains(TEXT("foot")) || B.Contains(TEXT("ball")))
		{
			return EDHBodyPart::Leg;
		}
		return EDHBodyPart::Body;
	}
	// no bone: the shot found the capsule, so go by how high it struck
	const ACharacter* C = Cast<ACharacter>(GetOwner());
	if (!C || Point.IsZero())
	{
		return EDHBodyPart::Body;
	}
	const float Half = C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const float Up = (Point.Z - (C->GetActorLocation().Z - Half)) / FMath::Max(Half * 2.f, 1.f);
	return Up > 0.84f ? EDHBodyPart::Head : Up < 0.46f ? EDHBodyPart::Leg : EDHBodyPart::Body;
}

float UDHVitalsComponent::ApplyHit(FDHHit Hit)
{
	if (!IsAlive() || Hit.Damage < 0.f)
	{
		return 0.f;
	}
	if (Hit.Part == EDHBodyPart::Unknown)
	{
		Hit.Part = PartAt(Hit.Point, Hit.Bone);
	}
	if (Hit.Direction.IsNearlyZero() && Hit.Causer)
	{
		Hit.Direction = (GetOwner()->GetActorLocation() - Hit.Causer->GetActorLocation()).GetSafeNormal2D();
	}
	Filter.ExecuteIfBound(Hit);
	const float Scale = Hit.Part == EDHBodyPart::Head ? Hit.HeadScale : Hit.Part == EDHBodyPart::Arm || Hit.Part == EDHBodyPart::Leg ? Hit.LimbScale : 1.f;
	const float Most = GetWorld()->GetTimeSeconds() < SparedUntil ? MaxHealth * SpareMost : Health;
	const float Lost = bInvulnerable ? 0.f : FMath::Min3(Hit.Damage * Scale * (Hit.Causer && Hit.Causer != GetOwner() ? HurtShare : 1.f), Health, Most);
	Health -= Lost;
	const float Felt = Hit.Stagger / FMath::Max(Poise, 0.05f);
	EDHReaction Reaction = Felt >= 2.f ? EDHReaction::Knockdown : Felt >= 1.f ? EDHReaction::Stagger : Felt >= 0.3f ? EDHReaction::Flinch : EDHReaction::None;
	if (Health <= 0.f)
	{
		Reaction = EDHReaction::Knockdown;
	}
	if (Reaction != EDHReaction::None || Lost > 0.f)
	{
		LastHit = GetWorld()->GetTimeSeconds();
	}
	OnHit.Broadcast(Hit, Reaction);
	if (Lost > 0.f)
	{
		OnHealthChanged.Broadcast(Health, -Lost);
	}
	if (Health <= 0.f)
	{
		OnDied.Broadcast(Hit);
		FDHFeats::OnFelled().Broadcast(GetOwner(), Hit.Causer, Hit.By);
	}
	return Lost;
}

void UDHVitalsComponent::Spare(float Seconds, float Most)
{
	const double Now = GetWorld()->GetTimeSeconds();
	if (Now < SparedUntil && Most > SpareMost)
	{
		return;
	}
	SparedUntil = Now + Seconds;
	SpareMost = FMath::Max(Most, 0.f);
}

void UDHVitalsComponent::Heal(float Amount)
{
	if (!IsAlive() || Amount <= 0.f)
	{
		return;
	}
	const float Before = Health;
	Health = FMath::Min(Health + Amount, MaxHealth);
	OnHealthChanged.Broadcast(Health, Health - Before);
}

void UDHVitalsComponent::SetMaxHealth(float NewMax, bool bFill)
{
	const float Before = Health;
	MaxHealth = FMath::Max(NewMax, 1.f);
	Health = bFill && IsAlive() ? MaxHealth : FMath::Min(Health, MaxHealth);
	OnHealthChanged.Broadcast(Health, Health - Before);
}

void UDHVitalsComponent::Revive()
{
	const float Before = Health;
	Health = MaxHealth;
	OnHealthChanged.Broadcast(Health, Health - Before);
	OnRevived.Broadcast();
}

FDHHit UDHVitalsComponent::FromEngine(float Damage, const UDamageType* Type, AController* By, AActor* Causer) const
{
	FDHHit H;
	H.Damage = Damage;
	H.By = By;
	H.Causer = Causer;
	if (const UDHDamageType* T = Cast<UDHDamageType>(Type))
	{
		H.Kind = T->Kind;
		H.Stagger = T->Stagger;
		H.Push = T->Push;
		H.bBlockable = T->bBlockable;
		H.HeadScale = T->HeadScale;
		H.LimbScale = T->LimbScale;
	}
	else
	{
		// a machine's gun, a fall, anything that was not made with people in mind: the heavier it is, the harder it throws
		H.Stagger = FMath::Clamp(Damage / 40.f, 0.3f, 3.f);
		H.Push = FMath::Clamp(Damage * 5.f, 0.f, 900.f);
		H.bBlockable = false;
	}
	return H;
}

void UDHVitalsComponent::TookPoint(AActor*, float Damage, AController* By, FVector At, UPrimitiveComponent*, FName Bone, FVector From, const UDamageType* Type, AActor* Causer)
{
	bTold = true;
	FDHHit H = FromEngine(Damage, Type, By, Causer);
	H.Point = At;
	H.Bone = Bone;
	H.Direction = From.GetSafeNormal();
	ApplyHit(H);
}

void UDHVitalsComponent::TookRadial(AActor*, float Damage, const UDamageType* Type, FVector Origin, const FHitResult& Info, AController* By, AActor* Causer)
{
	bTold = true;
	FDHHit H = FromEngine(Damage, Type, By, Causer);
	if (!Cast<UDHDamageType>(Type))
	{
		H.Kind = EDHHitKind::Blast;
	}
	H.Point = Info.ImpactPoint;
	H.Part = EDHBodyPart::Body;
	H.Direction = (GetOwner()->GetActorLocation() - Origin).GetSafeNormal();
	ApplyHit(H);
}

void UDHVitalsComponent::TookAny(AActor*, float Damage, const UDamageType* Type, AController* By, AActor* Causer)
{
	if (bTold)
	{
		bTold = false;
		return;
	}
	FDHHit H = FromEngine(Damage, Type, By, Causer);
	H.Part = EDHBodyPart::Body;
	ApplyHit(H);
}
