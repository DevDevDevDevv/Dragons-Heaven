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
class UDHRestComponent;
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
	/** She holds her left wrist up and the view comes to the watch on it. */
	UPROPERTY(BlueprintReadWrite, Category = "Avocet") bool bReadsWatch = false;
	/** Where the eye stands for it, from the watch, in her own directions (ahead, right, up), how wide it sees, and how far left of the middle the watch lies (the page is on the right). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet|View") FVector WatchEye = FVector(-16.f, -39.f, 37.f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet|View") float WatchFov = 50.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet|View") float WatchAside = 0.5f;

	virtual void Tick(float DeltaTime) override;
	virtual void BeginPlay() override;
	virtual void CalcCamera(float DeltaTime, struct FMinimalViewInfo& OutResult) override;
	virtual void PossessedBy(AController* NewController) override;
	virtual void UnPossessed() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Avocet") TObjectPtr<USpringArmComponent> Arm;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Avocet") TObjectPtr<UCameraComponent> Camera;
	/** Her watch, on the left wrist. WatchSeat is where it lies on the figure at rest, in the space of her mesh; from there it goes wherever WatchBone goes. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Avocet") TObjectPtr<UStaticMeshComponent> Watch;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet") FTransform WatchSeat;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet") FName WatchBone = TEXT("lowerarm_l");
	/** Draws the watch in or out to whatever is on her wrist: 1 on the gauntlet it was made for, less on a sleeve or bare skin. */
	void SeatWatch(float Share);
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

	/** Behind walls, crates and parapets. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Avocet|Combat") TObjectPtr<class UDHCoverComponent> Cover;

	/** Sitting on benches, leaning on railings and walls. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Avocet") TObjectPtr<UDHRestComponent> Rest;

	/** Keeping low, taking somebody down from behind, carrying him off; kneeling at a lock, crawling in a shaft. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Avocet") TObjectPtr<class UDHSneakComponent> Sneak;

	/** How she pushes off, turns, brakes, jumps and lands. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Avocet") TObjectPtr<class UDHLegsComponent> Legs;

	/** Up onto what she has jumped at and not cleared. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Avocet") TObjectPtr<class UDHClimbComponent> Climb;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet") float WalkSpeed = 150.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet") float RunSpeed = 470.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet") float SprintSpeed = 680.f;
	/** How quickly she goes from one of these paces to another, in cm/s2. Her legs themselves are tuned in Data/feel.json. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet") float SpeedRise = 900.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet") float FieldOfView = 78.f;
	/** Length of the camera arm when no enemy is locked, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet") float ArmLength = 400.f;
	/** Sighting along a gun the view comes in over her right shoulder: the arm's length, how far the view stands off to the side
	 *  and up, how narrow it is, and how much slower it turns. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet|Aim") float AimArmLength = 175.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet|Aim") FVector AimOffset = FVector(0.f, 62.f, 6.f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet|Aim") float AimFieldOfView = 56.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet|Aim") float AimLook = 0.6f;

	/** Fighting hand to hand the view stands over her shoulder, far enough back for the feet of both, high enough to see past her.
	 *  It gives way as the other steps back, with the size of whoever she fights and with their number. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet|Fight") float CloseArmLength = 292.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet|Fight") FVector CloseOffset = FVector(0.f, 88.f, 40.f);
	/** The view is turned in by so many degrees, so that whoever she fights stands in the middle and she beside them. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet|Fight") float CloseTurnIn = 9.f;
	/** With somebody locked: how far round to the side of the line between the two the view stands, degrees. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet|Fight") float CloseSwing = 24.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet|Fight") float CloseFieldOfView = 73.f;
	/** Dodging or running towards the view she would run out of the picture below, because it follows her late: 1 makes up for just that, more draws it further back. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Avocet|Fight") float CloseYield = 1.7f;
	/** The shoulder the view stands over: 1 the right, -1 the left, and on the way between them. */
	float GetShoulder() const { return Shoulder; }
	/** For tests: what her legs are doing. */
	UFUNCTION(BlueprintPure, Category = "Avocet") FString ReportLegs() const;
	/** For tests: the numbers of the view as they stand. */
	UFUNCTION(BlueprintPure, Category = "Avocet|Fight") FString ReportView() const;

	/** Takes Dragon's Fire in both hands, or lets go of it. With it she cannot strike or sprint; the left mouse button begins the shot. */
	UFUNCTION(BlueprintCallable, Category = "Avocet") ADHDragonsFire* TakeDragon(bool bTake);
	UFUNCTION(BlueprintPure, Category = "Avocet") ADHDragonsFire* GetDragon() const { return Dragon; }
	/** It is hers for now, in her hands or not: the wheel offers it among her weapons. */
	UPROPERTY(BlueprintReadWrite, Category = "Avocet") bool bKeepsDragon = false;

	/** Lays a ground patch under any figure on foot; it shrinks as they leave the ground. Enemies use it too. */
	static void ShadeUnder(const ACharacter* Body, UStaticMeshComponent* Patch, bool bShow);

private:
	/** 0 with the ordinary view, 1 with the view on the watch, and the watch as the eye follows it: without the tremor of her hand. */
	float ReadShare = 0.f;
	/** The watch in the space of WatchBone, on the gauntlet. */
	FTransform WatchBase;
	FVector WatchHeld = FVector::ZeroVector;
	UPROPERTY(Transient) TObjectPtr<ADHDragonsFire> Dragon;
	float Behold = 1.f;
	/** By how much the view has drawn back before her, cm. */
	float Yielded = 0.f;
	FVector EaseOffset = FVector::ZeroVector;
	bool bEaseOffset = false;

	/** Finds whom the view of a brawl is about, and which shoulder shows it best. */
	void Watchful(float DeltaTime);
	TWeakObjectPtr<AActor> Foe;
	int32 Foes = 0;
	bool bBrawling = false;
	/** How much of the way from one place to another is free for the view, 0 to 1. bWalls: houses too, not only machines. */
	float Clear(const FVector& From, const FVector& To, bool bWalls) const;
	/** Pressed against a wall the view ends up in her jacket: then she is not drawn for it. */
	void Veil();
	bool bVeiled = false;
	float Shoulder = 1.f, WantShoulder = 1.f, Hidden = 0.f, SinceSwap = 10.f, FoeTall = 176.f, FoeAway = 200.f, Crowd = 0.f;
};
