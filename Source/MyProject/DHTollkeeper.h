// The Tollkeeper: an old customs machine that once stood at a gate, and now mostly walks with raiders. A hunched back like a bell, a lantern
// on a mast, a barrier painted red and white that is a cannon when it comes down, an automatic gun on the right arm, a ram in the left.

#pragma once

#include "CoreMinimal.h"
#include "DHMech.h"
#include "DHMechWeapon.h"
#include "DHTollkeeper.generated.h"

class UPointLightComponent;

UCLASS()
class MYPROJECT_API ADHTollkeeper : public ADHMech
{
	GENERATED_BODY()

public:
	ADHTollkeeper();
	/** 0 the cannon stands upright like a raised barrier, 1 it lies level and may fire. */
	UFUNCTION(BlueprintPure, Category = "Mech") float GetLowered() const { return Level; }

protected:
	virtual void Pose(UDHVehicleAnimInstance* A, float DeltaTime) override;
	virtual void Carry(FVector& Offset, FRotator& Turn, float DeltaTime) override;
	virtual bool Allows(EDHMechWeaponSlot Slot) const override;
	virtual float Pace() const override;
	virtual FText Hint() const override;

private:
	void Barrier(UDHVehicleAnimInstance* A, float DeltaTime);
	void GunArm(UDHVehicleAnimInstance* A, float DeltaTime);
	void RamArm(UDHVehicleAnimInstance* A);
	void Legs(UDHVehicleAnimInstance* A, float DeltaTime);
	void Loose(UDHVehicleAnimInstance* A, float DeltaTime);

	UPROPERTY() TObjectPtr<UDHMechCannon> Gun;
	UPROPERTY() TObjectPtr<UDHMechCannon> Cannon;
	UPROPERTY() TObjectPtr<UDHMechMelee> Ram;
	UPROPERTY(VisibleAnywhere, Category = "Mech") TObjectPtr<UPointLightComponent> Lamp;

	/** The barrier: how far it is down, how fast, how long it stays; where the bore points on its carriage. */
	float Level = 0.f, LevelSpeed = 0.f, Hold = 0.f, Bore = 0.f, Slew = 0.f;
	/** The arm with the gun: how far it is up, and where it points, in the chest. */
	float Raised = 0.f;
	FRotator Point = FRotator::ZeroRotator;
	/** The spade at the end of the tail: 0 off the ground, 1 dug in. */
	float Dug = 0.f;
	int32 Shots = 0;
	float March = 0.f, Step01 = 0.f, Aloft = 0.f, Toe[2] = {0.f, 0.f}, Skirt[2] = {0.f, 0.f};
	/** Thrown back by its own shot; the mast and the lantern on it; the tail; the look of the eye. */
	FDHSpring Jolt, Mast, MastSide, Swing, SwingSide, TailUp, TailSide, Eye;
	float EyeGoal = 0.f, NextLook = 0.f;
	FVector WasV = FVector::ZeroVector, Gain = FVector::ZeroVector;
};
