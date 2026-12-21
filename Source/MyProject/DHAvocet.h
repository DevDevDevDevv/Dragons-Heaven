#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "DHAvocet.generated.h"

class UCameraComponent;
class USpringArmComponent;
class UStaticMeshComponent;
class UDHArmsComponent;
class UDHCombatComponent;
class UDHFightComponent;
class UDHLockOnComponent;
class UDHVitalsComponent;

/**
 * The Avocet: a desert runner on foot. W A S D moves, the mouse looks, Space jumps, Shift sprints, Ctrl walks, F climbs into
 * a machine nearby. T, the middle mouse button or a click of the right stick locks the view onto an enemy; the mouse wheel, or a
 * quick sideways sweep of the mouse or the stick, moves to the next one. The left mouse button or the right bumper strikes, and
 * again for the next blow of a chain; E or the right trigger is the heavy blow, a push kick when she is moving forward; the right
 * mouse button or the left trigger holds the guard up; Left Alt or B dodges the way she is going.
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

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet") float WalkSpeed = 150.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet") float RunSpeed = 470.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet") float SprintSpeed = 680.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet") float FieldOfView = 74.f;
	/** Length of the camera arm when no enemy is locked, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet") float ArmLength = 400.f;

	/** Lays a ground patch under any figure on foot; it shrinks as they leave the ground. Enemies use it too. */
	static void ShadeUnder(const ACharacter* Body, UStaticMeshComponent* Patch, bool bShow);
};
