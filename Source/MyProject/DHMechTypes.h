// The four war machines: what each weighs, how it moves, what it carries and how its own upper body works.

#pragma once

#include "CoreMinimal.h"
#include "DHMech.h"
#include "DHMechTypes.generated.h"

class UDHMechBeam;
class UDHMechCannon;
class UDHMechMelee;
class UDHMechMissiles;
class UDHMechSensors;

/** Heavy artillery on two squat legs: slow to start, hard to shake, and it plants its spades for the great gun. */
UCLASS()
class MYPROJECT_API ADHCarillon : public ADHMech
{
	GENERATED_BODY()
public:
	ADHCarillon();
protected:
	virtual void Pose(UDHVehicleAnimInstance* A, float DeltaTime) override;
private:
	UPROPERTY() TObjectPtr<UDHMechCannon> Gun;
	UPROPERTY() TObjectPtr<UDHMechCannon> Siege;
	UPROPERTY() TObjectPtr<UDHMechMissiles> Rockets;
	UPROPERTY() TObjectPtr<UDHMechMelee> Claw;
	float Drum = 0.f, Spades = 0.f;
};

/** High-mobility assault: legs in three parts, thruster pods, a gun in the hand. */
UCLASS()
class MYPROJECT_API ADHCourser : public ADHMech
{
	GENERATED_BODY()
public:
	ADHCourser();
protected:
	virtual void Pose(UDHVehicleAnimInstance* A, float DeltaTime) override;
	virtual void Carry(FVector& Offset, FRotator& Turn, float DeltaTime) override;
private:
	UPROPERTY() TObjectPtr<UDHMechCannon> Gun;
	UPROPERTY() TObjectPtr<UDHMechCannon> Breaker;
	UPROPERTY() TObjectPtr<UDHMechMissiles> Rockets;
	UPROPERTY() TObjectPtr<UDHMechMelee> Slash;
	FDHSpring Tail, Wag;
	float Pods = 0.f;
};

/** Close combat on four legs: a sickle on a boom, jaws in front, a mortar for the way in. */
UCLASS()
class MYPROJECT_API ADHThresher : public ADHMech
{
	GENERATED_BODY()
public:
	ADHThresher();
protected:
	virtual void Pose(UDHVehicleAnimInstance* A, float DeltaTime) override;
	virtual void Carry(FVector& Offset, FRotator& Turn, float DeltaTime) override;
private:
	UPROPERTY() TObjectPtr<UDHMechMelee> Sickle;
	UPROPERTY() TObjectPtr<UDHMechCannon> Mortar;
	UPROPERTY() TObjectPtr<UDHMechMissiles> Rockets;
	UPROPERTY() TObjectPtr<UDHMechMelee> Jaws;
	float Wheel = 0.f, WheelSpeed = 60.f;
};

/** Reconnaissance on three legs: the longest gun, a dish that burns, and eyes that see over hills. */
UCLASS()
class MYPROJECT_API ADHTheodolite : public ADHMech
{
	GENERATED_BODY()
public:
	ADHTheodolite();
protected:
	virtual void Pose(UDHVehicleAnimInstance* A, float DeltaTime) override;
private:
	UPROPERTY() TObjectPtr<UDHMechCannon> Gun;
	UPROPERTY() TObjectPtr<UDHMechBeam> Dish;
	UPROPERTY() TObjectPtr<UDHMechMissiles> Rockets;
	UPROPERTY() TObjectPtr<UDHMechSensors> Sensors;
	float Spin = 0.f, DishYaw = 0.f, DishPitch = 0.f, Shut = 0.f, Cylinder = 0.f, Prop = 0.f;
};
