#include "DHWeaponComponent.h"
#include "DHAirship.h"
#include "DHBlast.h"
#include "DHCrowdSubsystem.h"
#include "DHFlashLight.h"
#include "DHMech.h"
#include "DHMechWeapon.h"
#include "DHImpact.h"
#include "DHSound.h"
#include "DHVitalsComponent.h"

#include "Camera/CameraShakeBase.h"
#include "Components/LineBatchComponent.h"
#include "Components/MeshComponent.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"

UDHWeaponComponent::UDHWeaponComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostPhysics;
}

FVector UDHWeaponComponent::GetMuzzle() const
{
	const UMeshComponent* M = Cast<UMeshComponent>(GetAttachParent());
	return M && Muzzles.Num() ? M->GetSocketLocation(Muzzles[Next % Muzzles.Num()]) : GetComponentLocation();
}

float UDHWeaponComponent::GetRecoil() const
{
	const float Out = 0.07f;
	if (SinceShot > Out + RecoilReturn)
	{
		return 0.f;
	}
	return RecoilStroke * (SinceShot < Out ? SinceShot / Out : FMath::Square(1.f - (SinceShot - Out) / RecoilReturn));
}

bool UDHWeaponComponent::Fire()
{
	if (Cooldown > 0.f || !GetWorld() || !GetOwner())
	{
		return false;
	}
	const FVector Muzzle = GetMuzzle();
	const FVector Dir = FMath::VRandCone(GetForwardVector(), FMath::DegreesToRadians(Spread));
	UPrimitiveComponent* Body = Cast<UPrimitiveComponent>(GetOwner()->GetRootComponent());
	const FVector Speed = Dir * ShellSpeed + (Body ? Body->GetComponentVelocity() : FVector::ZeroVector);
	if (bShell)
	{
		ADHShot::FPlan P;
		P.Tier = EDHBlastTier::Shell;
		P.Direct = Damage;
		P.Velocity = Speed;
		P.Gravity = ShellGravity;
		P.Mesh = TEXT("SM_DH_Shell");
		P.Scale = 1.2f;
		P.Trail = TEXT("NS_DH_TrailShell");
		P.TrailSize = 90.f;
		ADHShot::Send(GetOwner(), Muzzle, P);
		// the blast from the muzzle lifts the sand under it
		FVector G, N;
		if (UDHBlastSubsystem* B = UDHBlastSubsystem::Get(this); B && FDHStock::Ground(GetWorld(), Muzzle, G, N, 50.f, 700.f))
		{
			B->Wave(G, 850.f, 80.f, 0.8f);
		}
		bLoading = true;
	}
	else
	{
		FShell S;
		S.P = Muzzle;
		S.V = Speed;
		Shells.Add(S);
	}
	if (!ShotSound.IsEmpty() && Next % FMath::Max(SoundEvery, 1) == 0)
	{
		FDHStock::Play(this, *ShotSound, Muzzle, bShell ? 1.f : 0.7f, 1.f, bShell ? 30000.f : 16000.f);
	}
	UDHCrowdSubsystem::Noise(this, Muzzle, bShell ? 8000.f : 5000.f);
	Cooldown += Interval;
	SinceShot = 0.f;
	++Next;
	if (Body && Kick > 0.f && Body->IsSimulatingPhysics())
	{
		Body->AddImpulseAtLocation(-Dir * Kick * Body->GetMass(), FMath::Lerp(Body->GetCenterOfMass(), Muzzle, 0.12f));
	}
	Blast(this, Muzzle, BlastRadius * 0.5f, MuzzleEffect, FireShake, FlashLight, Dir.Rotation());
	OnFired.Broadcast();
	return true;
}

void UDHWeaponComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	SinceShot += DeltaTime;
	Cooldown = FMath::Max(Cooldown - DeltaTime, bTrigger ? -Interval : 0.f);
	if (bLoading && Cooldown < Interval * 0.35f)
	{
		bLoading = false;
		if (!LoadSound.IsEmpty())
		{
			FDHStock::Play(this, *LoadSound, GetComponentLocation(), 0.6f, 1.f, 5000.f);
		}
	}
	if (bTrigger)
	{
		for (int32 i = 0; i < 4 && Cooldown <= 0.f; ++i)	// small guns fire more often than frames come
		{
			Fire();
		}
	}
	const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHShell), true, GetOwner());
	// no trace finds people: whoever may be struck is looked up once, then every shell is tried against their bodies
	TArray<TPair<APawn*, FVector>, TInlineAllocator<24>> People;
	if (Shells.Num())
	{
		const uint8 Mine = ADHMech::TeamOf(GetOwner());
		for (TActorIterator<APawn> It(GetWorld()); It; ++It)
		{
			const UDHVitalsComponent* V = UDHVitalsComponent::Of(*It);
			if (V && V->IsAlive() && V->Team != Mine && !It->IsHidden())
			{
				People.Emplace(*It, FVector(0, 0, It->GetSimpleCollisionHalfHeight() - 12.f));
			}
		}
	}
	for (int32 i = Shells.Num() - 1; i >= 0; --i)
	{
		FShell& S = Shells[i];
		const FVector From = S.P;
		S.V.Z += GetWorld()->GetGravityZ() * ShellGravity * DeltaTime;
		S.P += S.V * DeltaTime;
		S.Age += DeltaTime;
		FHitResult H;
		bool bHit = GetWorld()->LineTraceSingleByChannel(H, From, S.P, ECC_Visibility, Q);
		double Best = FVector::DistSquared(From, bHit ? FVector(H.ImpactPoint) : S.P);
		APawn* Struck = nullptr;
		for (const TPair<APawn*, FVector>& B : People)
		{
			FVector OnShot, OnBody;
			const FVector At = B.Key->GetActorLocation();
			FMath::SegmentDistToSegment(From, bHit ? FVector(H.ImpactPoint) : S.P, At + B.Value, At - B.Value, OnShot, OnBody);
			if (FVector::DistSquared(OnShot, OnBody) < FMath::Square(24.f) && FVector::DistSquared(From, OnShot) < Best)
			{
				Best = FVector::DistSquared(From, OnShot);
				Struck = B.Key;
			}
		}
		if (Struck)
		{
			const FVector On = From + S.V.GetSafeNormal() * FMath::Sqrt(Best);
			H = FHitResult(Struck, Cast<UPrimitiveComponent>(Struck->GetRootComponent()), On, -S.V.GetSafeNormal());
			bHit = true;
		}
		FDHImpact::Streak(this, From, bHit ? FVector(H.ImpactPoint) : S.P, 900.f, TracerColour, TracerWidth, DeltaTime * 1.5f);
		UDHSuppression::Line(this, GetOwner(), From, bHit ? FVector(H.ImpactPoint) : S.P, BlastRadius > 60.f ? 3.5f : 1.6f);
		if (!(GetOwner()->GetInstigatorController() && GetOwner()->GetInstigatorController()->IsPlayerController()))
		{
			FDHSound::Flew(this, From, bHit ? FVector(H.ImpactPoint) : S.P);
		}
		if (bHit)
		{
			const FVector Dir = S.V.GetSafeNormal();
			Shells.RemoveAtSwap(i);
			Hit(H, Dir);
		}
		else if (S.Age > 8.f)
		{
			Shells.RemoveAtSwap(i);
		}
	}
}

void UDHWeaponComponent::Hit(const FHitResult& H, const FVector& Dir)
{
	AController* By = GetOwner()->GetInstigatorController();
	if (AActor* A = H.GetActor())
	{
		// a gun made for armour goes through a person and leaves most of its force behind them; her own machines ask nothing for it
		const bool bPerson = UDHVitalsComponent::Of(A) != nullptr, bSmall = BlastRadius <= 60.f;
		UGameplayStatics::ApplyPointDamage(A, Damage * (bPerson && bSmall && !(By && By->IsPlayerController()) ? 0.2f : 1.f), Dir, H, By, GetOwner(), bSmall ? TSubclassOf<UDamageType>(UDHDamageBullet::StaticClass()) : nullptr);
		if (bPerson && bSmall)
		{
			FDHSound::Struck(this, H.ImpactPoint, 1.2f);
			Blast(this, H.ImpactPoint - Dir * 6.f, 220.f, FDHStock::Fx(TEXT("NS_DH_HitBody")), nullptr, FlashLight, (-Dir).Rotation());
			return;
		}
	}
	if (BlastRadius > 60.f)
	{
		FDHStock::Play(this, BlastRadius > 400.f ? TEXT("SW_DH_BlastShell") : TEXT("SW_DH_BlastSmall"), H.ImpactPoint, 1.f, 1.f, FMath::Clamp(BlastRadius * 90.f, 14000.f, 90000.f));
	}
	else
	{
		FDHSound::Landed(this, H, 1.7f);
	}
	UDHSuppression::Near(this, GetOwner(), H.ImpactPoint, FMath::Max(BlastRadius * 2.4f, 320.f), BlastRadius > 60.f ? 0.45f : 0.1f);
	if (BlastRadius > 60.f)
	{
		UGameplayStatics::ApplyRadialDamageWithFalloff(this, Damage * 0.6f, Damage * 0.08f, H.ImpactPoint, BlastRadius * 0.25f, BlastRadius, 1.f, nullptr, {GetOwner(), H.GetActor()}, GetOwner(), By);
		TArray<FOverlapResult> Near;
		GetWorld()->OverlapMultiByObjectType(Near, H.ImpactPoint, FQuat::Identity, FCollisionObjectQueryParams(FCollisionObjectQueryParams::AllDynamicObjects), FCollisionShape::MakeSphere(BlastRadius));
		for (const FOverlapResult& O : Near)
		{
			UPrimitiveComponent* C = O.GetComponent();
			if (C && C->IsSimulatingPhysics() && O.GetActor() != GetOwner())
			{
				C->AddRadialImpulse(H.ImpactPoint, BlastRadius, BlastPush * FDHStock::Give(C), RIF_Linear, true);
			}
		}
	}
	Blast(this, H.ImpactPoint + H.ImpactNormal * 12.f, BlastRadius, HitEffect, HitShake, FlashLight * 1.4f, FRotationMatrix::MakeFromZ(H.ImpactNormal).Rotator());
}

void UDHWeaponComponent::Puff(const UObject* Context, UNiagaraSystem* Effect, const FVector& At, const FRotator& Facing)
{
	UWorld* W = Context ? Context->GetWorld() : nullptr;
	if (!W || !Effect)
	{
		return;
	}
	const ADHAirship* Ship = ADHAirship::SpeedAt(Context, At).IsNearlyZero(1.) ? nullptr : ADHAirship::Get(Context);
	if (Ship)
	{
		UNiagaraFunctionLibrary::SpawnSystemAttached(Effect, Ship->GetRootComponent(), NAME_None, At, Facing, EAttachLocation::KeepWorldPosition, true, true, ENCPoolMethod::AutoRelease);
		return;
	}
	UNiagaraFunctionLibrary::SpawnSystemAtLocation(W, Effect, At, Facing, FVector::OneVector, true, true, ENCPoolMethod::AutoRelease);
}

void UDHWeaponComponent::Blast(const UObject* Context, const FVector& At, float Size, UNiagaraSystem* Effect, TSubclassOf<UCameraShakeBase> Shake, float Light, const FRotator& Facing)
{
	UWorld* W = Context ? Context->GetWorld() : nullptr;
	if (!W)
	{
		return;
	}
	Puff(Context, Effect, At, Facing);
	if (Light > 0.f)
	{
		if (ADHFlashLight* F = W->SpawnActor<ADHFlashLight>(At, FRotator::ZeroRotator))
		{
			F->Begin(Light, FMath::Max(Size * 3.5f, 500.f), FMath::Clamp(Size / 2600.f, 0.06f, 0.5f));
			if (!ADHAirship::SpeedAt(Context, At).IsNearlyZero(1.))
			{
				F->AttachToActor(ADHAirship::Get(Context), FAttachmentTransformRules::KeepWorldTransform);
			}
		}
	}
	if (Shake)
	{
		UGameplayStatics::PlayWorldCameraShake(W, Shake, At, Size * 1.2f, Size * 12.f, 1.4f);
	}
}
