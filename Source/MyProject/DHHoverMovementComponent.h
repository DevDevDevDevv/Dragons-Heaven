#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DHHoverMovementComponent.generated.h"

/** What one lift point found this frame. */
USTRUCT(BlueprintType)
struct FDHLiftState
{
	GENERATED_BODY()

	/** Distance from the lift point down to the ground, in cm. */
	UPROPERTY(BlueprintReadOnly, Category = "Hover") float Distance = 0.f;
	/** How far the craft sits below (+) or above (-) its ride height here, in cm. */
	UPROPERTY(BlueprintReadOnly, Category = "Hover") float Compression = 0.f;
	/** Lift here compared with what holds the craft still: 1 is hovering. */
	UPROPERTY(BlueprintReadOnly, Category = "Hover") float Load = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Hover") bool bGrounded = false;
	UPROPERTY(BlueprintReadOnly, Category = "Hover") FVector Ground = FVector::ZeroVector;
	UPROPERTY(BlueprintReadOnly, Category = "Hover") FVector Normal = FVector::UpVector;
};

/**
 * Hover drive for a simulating root body. Every lift point is a spring and damper held up by a ray to the ground;
 * thrust, braking, side grip, turning and banking are forces on the same body, so weight and momentum are real.
 * Works on any actor whose root component simulates physics.
 */
UCLASS(ClassGroup = (DragonsHeaven), meta = (BlueprintSpawnableComponent))
class MYPROJECT_API UDHHoverMovementComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UDHHoverMovementComponent();
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	// ---- suspension
	/** Lift points in the root's space, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hover|Suspension") TArray<FVector> LiftPoints;
	/** Ride height of the lift points above the ground, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hover|Suspension") float RideHeight = 140.f;
	/** Height at which the lift has died away, as a multiple of the ride height. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hover|Suspension") float Reach = 2.2f;
	/** Bounces per second of the sprung mass: low is heavy and soft, high is light and stiff. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hover|Suspension") float Frequency = 1.1f;
	/** 1 settles without a bounce, less lets it float. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hover|Suspension") float Damping = 0.7f;
	/** Seconds of travel to look ahead, so the craft climbs a dune before it meets it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hover|Suspension") float LookAhead = 0.28f;

	// ---- drive (cm and seconds)
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hover|Drive") float MaxSpeed = 2200.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hover|Drive") float MaxReverse = 900.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hover|Drive") float Acceleration = 750.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hover|Drive") float BoostFactor = 1.5f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hover|Drive") float Braking = 1100.f;
	/** Slowing down when nothing is pressed. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hover|Drive") float Coasting = 220.f;
	/** How hard sideways sliding is fought. Low values drift. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hover|Drive") float SideGrip = 900.f;

	// ---- attitude (degrees)
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hover|Attitude") float TurnRate = 48.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hover|Attitude") float TurnResponse = 2.2f;
	/** Share of the turn rate left at top speed. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hover|Attitude") float TurnAtSpeed = 0.55f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hover|Attitude") float MaxBank = 7.f;
	/** Nose up under thrust, nose down under braking. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hover|Attitude") float PitchWithThrust = 2.5f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hover|Attitude") float LevelFrequency = 1.0f;

	// ---- input, -1 to 1
	UPROPERTY(BlueprintReadWrite, Category = "Hover|Input") float Throttle = 0.f;
	UPROPERTY(BlueprintReadWrite, Category = "Hover|Input") float Steering = 0.f;
	UPROPERTY(BlueprintReadWrite, Category = "Hover|Input") bool bBrake = false;
	UPROPERTY(BlueprintReadWrite, Category = "Hover|Input") bool bBoost = false;
	/** Engines running. Off, the craft sinks to the ground. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hover|Input") bool bPowered = true;

	// ---- results
	UPROPERTY(BlueprintReadOnly, Category = "Hover|State") TArray<FDHLiftState> Lift;
	UFUNCTION(BlueprintPure, Category = "Hover|State") float GetForwardSpeed() const { return ForwardSpeed; }
	/** 0 in the air, 1 with every lift point near the ground. */
	UFUNCTION(BlueprintPure, Category = "Hover|State") float GetGroundContact() const { return Contact; }
	/** Smoothed thrust, -1 to 1 (above 1 with boost). */
	UFUNCTION(BlueprintPure, Category = "Hover|State") float GetThrust() const { return Thrust; }
	/** 0 with the engines off, 1 running. */
	UFUNCTION(BlueprintPure, Category = "Hover|State") float GetPower() const { return Power; }

private:
	float ForwardSpeed = 0.f;
	float Contact = 0.f;
	float Thrust = 0.f;
	float Power = 0.f;

	float HeldHeading = 0.f;
};
