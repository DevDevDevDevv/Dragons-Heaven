#pragma once

#include "CoreMinimal.h"
#include "DHHoverVehicle.h"
#include "DHSpeeder.generated.h"

/** The Whimbrel: a one-seat desert runner on four sprung lift skates, pushed by two propellers in a ring, with one light gun. */
UCLASS(Blueprintable)
class MYPROJECT_API ADHSpeeder : public ADHHoverVehicle
{
	GENERATED_BODY()

public:
	ADHSpeeder();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle") TObjectPtr<UDHWeaponComponent> Gun;

	/** How far the skates swing on their legs, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Suspension") float SkateTravel = 20.f;
	/** Propeller speed at full thrust, in turns per second. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Propellers") float PropellerSpeed = 7.f;
	/** How far the gun swings to either side, in degrees. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Gun") float GunSwing = 16.f;

protected:
	virtual void BeginPlay() override;
	virtual void Drive(APlayerController* Player, float DeltaTime) override;
	virtual void Animate(UDHVehicleAnimInstance* Anim, float DeltaTime) override;
	virtual void DrawSight(AHUD* Hud, UCanvas* Canvas, float Scale) override;
	virtual void Wreck(AActor* Killer) override;

private:
	UPROPERTY() TObjectPtr<class UBoxComponent> Parts[5];
	float SkateLift[4] = {0, 0, 0, 0};
	float SkatePitch[4] = {0, 0, 0, 0};
	float Turns = 0.f;
	float Spin = 0.f;
	float Steer = 0.f;
	float Trim = 0.f;
	FRotator Swing = FRotator::ZeroRotator;
};
