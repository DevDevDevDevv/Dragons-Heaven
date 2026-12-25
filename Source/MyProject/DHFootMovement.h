#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "DHFootMovement.generated.h"

/**
 * Walking for people who fight. While a blow, a dodge or a stagger is playing, its clip says how far the body travels at each
 * moment, and the legs in the clip are drawn for exactly that travel. Drive hands that speed over for one frame, and the body
 * then moves by it over the ground, up slopes and off ledges, like any other step, with no braking or friction taken off it.
 */
UCLASS()
class MYPROJECT_API UDHFootMovement : public UCharacterMovementComponent
{
	GENERATED_BODY()

public:
	void Drive(const FVector& GroundVelocity) { Driven = GroundVelocity; bDriven = true; }
	void Release() { bDriven = false; }
	bool IsDriven() const { return bDriven; }

	virtual void CalcVelocity(float DeltaTime, float Friction, bool bFluid, float BrakingDeceleration) override
	{
		if (bDriven && IsMovingOnGround())
		{
			Velocity = FVector(Driven.X, Driven.Y, 0.f);
			return;
		}
		Super::CalcVelocity(DeltaTime, Friction, bFluid, BrakingDeceleration);
	}

	/** A guard who stands still on something that itself flies stands on the same floor as a moment ago: he need not feel for it in every frame. */
	virtual void FindFloor(const FVector& CapsuleLocation, FFindFloorResult& OutFloorResult, bool bCanUseCachedLocation, const FHitResult* DownwardSweepResult = nullptr) const override
	{
		if (bCanUseCachedLocation && Trusted < 15 && !bForceNextFloorCheck && !bJustTeleported && CurrentFloor.IsWalkableFloor() && Velocity.IsNearlyZero()
			&& CharacterOwner && !CharacterOwner->IsPlayerControlled() && CurrentFloor.HitResult.GetComponent() && CurrentFloor.HitResult.GetComponent() == CharacterOwner->GetMovementBaseObject())
		{
			++Trusted;
			OutFloorResult = CurrentFloor;
			return;
		}
		Trusted = 0;
		Super::FindFloor(CapsuleLocation, OutFloorResult, bCanUseCachedLocation, DownwardSweepResult);
	}

	/** Nobody sees him: he feels for the floor with a stick instead of with both feet. */
	bool bLight = false;

	virtual bool FloorSweepTest(FHitResult& OutHit, const FVector& Start, const FVector& End, ECollisionChannel TraceChannel, const FCollisionShape& CollisionShape,
		const FCollisionQueryParams& Params, const FCollisionResponseParams& ResponseParam) const override
	{
		if (!bLight || !IsMovingOnGround() || !CollisionShape.IsCapsule())
		{
			return Super::FloorSweepTest(OutHit, Start, End, TraceChannel, CollisionShape, Params, ResponseParam);
		}
		// one line from his middle, told as if the whole capsule had come down there
		const FVector Way = End - Start;
		const double Long = FMath::Max(Way.Size(), 1.), Half = CollisionShape.GetCapsuleHalfHeight();
		if (!GetWorld()->LineTraceSingleByChannel(OutHit, Start, End + Way * (Half / Long), TraceChannel, Params, ResponseParam))
		{
			return false;
		}
		OutHit.bStartPenetrating = false;
		OutHit.Time = static_cast<float>(FMath::Clamp((OutHit.Distance - Half) / Long, 0., 1.));
		OutHit.Distance = static_cast<float>(OutHit.Time * Long);
		OutHit.Location = Start + Way * OutHit.Time;
		OutHit.TraceStart = Start;
		OutHit.TraceEnd = End;
		return true;
	}

private:
	FVector Driven = FVector::ZeroVector;
	bool bDriven = false;
	mutable int32 Trusted = 0;
};
