#pragma once

#include "CoreMinimal.h"
#include "DHHoverVehicle.h"
#include "DHHoverTank.generated.h"

/** The Breakwater: four lift pods on sprung arms, a turret with one heavy gun, a roof gun and twin guns in the nose. */
UCLASS(Blueprintable)
class MYPROJECT_API ADHHoverTank : public ADHHoverVehicle
{
	GENERATED_BODY()

public:
	ADHHoverTank();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle") TObjectPtr<UDHWeaponComponent> MainGun;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle") TObjectPtr<UDHWeaponComponent> RoofGun;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle") TObjectPtr<UDHWeaponComponent> NoseGuns;

	/** Degrees per second. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Turret") float TurretSpeed = 38.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Turret") float GunSpeed = 16.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Turret") float GunLowest = -6.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Turret") float GunHighest = 17.f;
	/** How far the pods swing on their arms, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Suspension") float PodTravel = 24.f;

protected:
	virtual void BeginPlay() override;
	virtual void Drive(APlayerController* Player, float DeltaTime) override;
	virtual void Animate(UDHVehicleAnimInstance* Anim, float DeltaTime) override;
	virtual void DrawSight(AHUD* Hud, UCanvas* Canvas, float Scale) override;
	virtual void Wreck(AActor* Killer) override;

private:
	UPROPERTY() TObjectPtr<class UBoxComponent> Parts[5];
	float PodLift[4] = {0, 0, 0, 0};
	float FanTurn[4] = {0, 0, 0, 0};
	float Tilt = 0.f;
	float Steer = 0.f;
	float TurretYaw = 0.f;
	float GunPitch = 0.f;
	float BorePitch = 0.f;
	FRotator Roof = FRotator::ZeroRotator;
	FRotator Nose = FRotator::ZeroRotator;
	FVector BoreBack = -FVector::ForwardVector;
};
