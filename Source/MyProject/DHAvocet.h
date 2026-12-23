#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "DHAvocet.generated.h"

class UCameraComponent;
class USpringArmComponent;
class UStaticMeshComponent;
class ADHDragonsFire;
class UDHArmsComponent;
class UDHCombatComponent;
class UDHFightComponent;
class UDHGunComponent;
class UDHPhysiqueComponent;
class UDHLockOnComponent;
class UDHVitalsComponent;

/**
 * The Avocet: a desert runner on foot. W A S D moves, the mouse looks, Space jumps, Shift sprints, Ctrl walks, F climbs into
 * a machine nearby. T, the middle mouse button or a click of the right stick locks the view onto an enemy; the mouse wheel, or a
 * quick sideways sweep of the mouse or the stick, moves to the next one. The left mouse button or the right bumper strikes, and
 * again for the next blow of a chain; E or the right trigger is the heavy blow, a push kick when she is moving forward; the right
 * mouse button or the left trigger holds the guard up; Left Alt or B dodges the way she is going. With a gun in hand the right
 * mouse button or the left trigger sights along it and the left button or the right bumper fires; R or X loads it.
 */
UCLASS(Blueprintable)
class MYPROJECT_API ADHAvocet : public ACharacter
{
	GENERATED_BODY()

public:
	ADHAvocet(const FObjectInitializer& Initializer);
	virtual void Tick(float DeltaTime) override;
	virtual void UnPossessed() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Avocet") TObjectPtr<USpringArmComponent> Arm;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Avocet") TObjectPtr<UCameraComponent> Camera;
	/** A dark patch on the sand under her feet, as in drawn animation. The paint look shows no cast shadow of something her size, and without one she seems to float.
	 *  Give it a flat 1 m mesh and a see-through dark material in the Blueprint. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Avocet") TObjectPtr<UStaticMeshComponent> GroundShadow;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet") bool bShowGroundShadow = true;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Avocet|Combat") TObjectPtr<UDHVitalsComponent> Vitals;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Avocet|Combat") TObjectPtr<UDHCombatComponent> Combat;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Avocet|Combat") TObjectPtr<UDHLockOnComponent> LockOn;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Avocet|Combat") TObjectPtr<UDHFightComponent> Fight;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Avocet|Combat") TObjectPtr<UDHArmsComponent> Arms;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Avocet|Combat") TObjectPtr<UDHGunComponent> Gun;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Avocet|Combat") TObjectPtr<UDHPhysiqueComponent> Physique;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet") float WalkSpeed = 150.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet") float RunSpeed = 470.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet") float SprintSpeed = 680.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet") float FieldOfView = 78.f;
	/** Length of the camera arm when no enemy is locked, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet") float ArmLength = 400.f;
	/** Sighting along a gun the view comes in over her right shoulder: the arm's length, how far the view stands off to the side
	 *  and up, how narrow it is, and how much slower it turns. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet|Aim") float AimArmLength = 175.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet|Aim") FVector AimOffset = FVector(0.f, 62.f, 6.f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet|Aim") float AimFieldOfView = 56.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet|Aim") float AimLook = 0.6f;

	/** Fighting hand to hand the view comes in over the same shoulder, a little further back, so that whoever she fights is seen past her. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet|Fight") float FightArmLength = 240.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet|Fight") FVector FightOffset = FVector(0.f, 122.f, 26.f);
	/** In a fight the view is turned in by so many degrees, so that whoever she fights stands in the middle and she beside them. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet|Fight") float FightTurnIn = 15.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet|Fight") float FightFieldOfView = 70.f;

	/** Takes Dragon's Fire in both hands, or lets go of it. With it she cannot strike or sprint; the left mouse button begins the shot. */
	UFUNCTION(BlueprintCallable, Category = "Avocet") ADHDragonsFire* TakeDragon(bool bTake);
	UFUNCTION(BlueprintPure, Category = "Avocet") ADHDragonsFire* GetDragon() const { return Dragon; }

	/** Lays a ground patch under any figure on foot; it shrinks as they leave the ground. Enemies use it too. */
	static void ShadeUnder(const ACharacter* Body, UStaticMeshComponent* Patch, bool bShow);

private:
	UPROPERTY(Transient) TObjectPtr<ADHDragonsFire> Dragon;
	float Behold = 1.f;
	FVector EaseOffset = FVector::ZeroVector;
	bool bEaseOffset = false;
};
