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

private:
	FVector Driven = FVector::ZeroVector;
	bool bDriven = false;
	mutable int32 Trusted = 0;
};
