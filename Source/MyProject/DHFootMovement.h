#pragma once

#include "CoreMinimal.h"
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

private:
	FVector Driven = FVector::ZeroVector;
	bool bDriven = false;
};
