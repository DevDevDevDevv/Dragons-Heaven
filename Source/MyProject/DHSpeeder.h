#pragma once

#include "CoreMinimal.h"
#include "DHHoverVehicle.h"
#include "DHSpeeder.generated.h"

/**
 * The Whimbrel: a one-seat desert runner on four sprung lift skates, pushed by two propellers in a ring, with one light gun.
 * The left mouse button fires that gun. Holding the right one, the rider takes a hand off the bar and sights with whatever
 * firearm they carry, to any side but over the left shoulder, and the left button fires that instead; steering goes on.
 */
UCLASS(Blueprintable)
class MYPROJECT_API ADHSpeeder : public ADHHoverVehicle
{
	GENERATED_BODY()

public:
	ADHSpeeder();
	virtual void Triggers(bool bMain, bool bSecond) override;
	virtual const UDHWeaponComponent* MainArm() const override { return Gun; }

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle") TObjectPtr<UDHWeaponComponent> Gun;

	/** How far the skates swing on their legs, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Suspension") float SkateTravel = 20.f;
	/** Propeller speed at full thrust, in turns per second. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Propellers") float PropellerSpeed = 7.f;
	/** How far the gun swings to either side, in degrees. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Gun") float GunSwing = 16.f;

	/** Sighting a hand gun from the saddle: how close the view comes, how far it stands off to the side and up, how narrow it is
	 *  and how much slower it turns; how far the arm reaches round to the left and to the right, in degrees; degrees it turns in a second. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Hand gun") float RideArmLength = 300.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Hand gun") FVector RideOffset = FVector(0.f, 95.f, 42.f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Hand gun") float RideView = 0.76f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Hand gun") float RideLook = 0.6f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Hand gun") FVector2D RideReach = FVector2D(-120.f, 160.f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Hand gun") float RideTurn = 620.f;

protected:
	virtual void BeginPlay() override;
	virtual void Drive(APlayerController* Player, float DeltaTime) override;
	virtual void Animate(UDHVehicleAnimInstance* Anim, float DeltaTime) override;
	virtual void DrawSight(AHUD* Hud, UCanvas* Canvas, float Scale) override;
	virtual void Wreck(AActor* Killer) override;
	virtual void SeatRider(APawn* Who) override;

private:
	/** The rider's own firearm: which one, where it points, and the view that goes with it. */
	void HandGun(APlayerController* Player, float DeltaTime);
	/** Where the view stands behind the machine. */
	void Trail(float DeltaTime);
	bool bSighting = false;
	float Sighting = 0.f;
	FRotator Pointed = FRotator::ZeroRotator;
	FVector FarOffset = FVector::ZeroVector;
	float FarLength = 0.f, FarLag = 0.f, FarTurn = 0.f;

	UPROPERTY() TObjectPtr<class UBoxComponent> Parts[5];
	float SkateLift[4] = {0, 0, 0, 0};
	float SkatePitch[4] = {0, 0, 0, 0};
	float Turns = 0.f;
	float Spin = 0.f;
	float Steer = 0.f;
	float Trim = 0.f;
	/** What it feels, eased: pushed ahead or held back (-1.3 to 1.3), how far its air brakes stand open, how hard it goes round. */
	float Haul = 0.f, Bite = 0.f, Round = 0.f;
	FRotator Swing = FRotator::ZeroRotator;
};
