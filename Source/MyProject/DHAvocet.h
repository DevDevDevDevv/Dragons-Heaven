#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "DHAvocet.generated.h"

class UCameraComponent;
class USpringArmComponent;
class UStaticMeshComponent;

/**
 * The Avocet: a desert runner on foot. W A S D moves, the mouse looks, Space jumps, Shift sprints, Ctrl walks, F climbs into
 * a machine nearby.
 */
UCLASS(Blueprintable)
class MYPROJECT_API ADHAvocet : public ACharacter
{
	GENERATED_BODY()

public:
	ADHAvocet();
	virtual void Tick(float DeltaTime) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Avocet") TObjectPtr<USpringArmComponent> Arm;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Avocet") TObjectPtr<UCameraComponent> Camera;
	/** A dark patch on the sand under her feet, as in drawn animation. The paint look shows no cast shadow of something her size, and without one she seems to float.
	 *  Give it a flat 1 m mesh and a see-through dark material in the Blueprint. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Avocet") TObjectPtr<UStaticMeshComponent> GroundShadow;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet") bool bShowGroundShadow = true;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet") float WalkSpeed = 150.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet") float RunSpeed = 470.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet") float SprintSpeed = 680.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet") float FieldOfView = 74.f;

private:
	/** Lays the patch on the ground below her; it shrinks as she leaves the ground. */
	void Shade();
};
