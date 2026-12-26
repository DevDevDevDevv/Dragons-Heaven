#pragma once

#include "CoreMinimal.h"
#include "DHSpeedSense.h"
#include "GameFramework/Pawn.h"
#include "DHHoverVehicle.generated.h"

class AHUD;
class UAudioComponent;
class UBoxComponent;
class UCameraComponent;
class UCanvas;
class UDHHealthComponent;
class UDHHoverBrain;
class UDHHoverMovementComponent;
class UDHVehicleAnimInstance;
class UDHWeaponComponent;
class UNiagaraComponent;
class UNiagaraSystem;
class USkeletalMeshComponent;
class USpringArmComponent;

/**
 * A hovering machine the player can climb into: F gets in and out, W A S D drives, Shift boosts, Space brakes, the mouse
 * aims. Body, drive, health and camera are shared; each machine adds its own guns and moving parts.
 */
UCLASS(Abstract, Blueprintable)
class MYPROJECT_API ADHHoverVehicle : public APawn
{
	GENERATED_BODY()

public:
	ADHHoverVehicle();
	virtual void Tick(float DeltaTime) override;
	/** Set down in full ride: takes this speed over as soon as it is awake, cm/s. */
	FVector Running = FVector::ZeroVector;
	virtual void PossessedBy(AController* NewController) override;
	virtual void UnPossessed() override;
	virtual void CalcCamera(float DeltaTime, struct FMinimalViewInfo& OutResult) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle") TObjectPtr<UBoxComponent> Body;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle") TObjectPtr<USkeletalMeshComponent> Mesh;
	/** The driver in the open seat: wears the mesh and the animation of whoever climbed in. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle") TObjectPtr<USkeletalMeshComponent> Rider;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle") TObjectPtr<USpringArmComponent> Arm;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle") TObjectPtr<UCameraComponent> Camera;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle") TObjectPtr<UDHHoverMovementComponent> Hover;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle") TObjectPtr<UDHHealthComponent> Health;

	/** Drives when nobody else does and bAIEnabled is set. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle") TObjectPtr<UDHHoverBrain> Brain;
	/** 0 is the player's side, as with people and machines on legs. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle") uint8 Team = 0;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle") bool bAIEnabled = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle") float MassKg = 30000.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle") FVector CentreOfMass = FVector::ZeroVector;
	/** How close the player must stand to get in, in cm from the middle of the machine. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle") float BoardDistance = 800.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle") FText DisplayName;
	/** How the view answers to its motion. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|View") FDHSpeedLook SpeedLook;
	/** Share of the machine's own turning the view goes along with, and how quickly it comes back behind it when the hand has left it alone. Neither while
	 *  a gun is being aimed. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|View") float Follow = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|View") float FollowHome = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|View") float FollowAfter = 1.1f;
	/** Bone the driver sits on, for machines with an open cockpit. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle") FName SeatBone;

	/** Blown sand under each lift point: expects User.Rate and User.GritRate. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Effects") TObjectPtr<UNiagaraSystem> DustEffect;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Effects") float DustRate = 12.f;
	/** Exhaust flame: expects User.Rate, User.Speed and User.Size. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Effects") TObjectPtr<UNiagaraSystem> JetEffect;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Effects") float JetSize = 55.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Effects") TObjectPtr<UNiagaraSystem> WreckEffect;
	/** What the engine sounds like: the name of a loop, and how high it sings. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Effects") FString EngineLoop;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Effects") float EnginePitch = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Effects") float EngineReach = 9000.f;
	/** The same engine under full load, heard instead of the other the harder it works; and the air, for whoever sits in the open. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Effects") FString EngineHigh;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Effects") FString WindLoop;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Effects") FString StartSound = TEXT("SW_DH_PowerUp");
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Effects") FString BoostSound = TEXT("SW_DH_BoostStart");

	UFUNCTION(BlueprintCallable, Category = "Vehicle") void Board(APlayerController* Player);
	UFUNCTION(BlueprintCallable, Category = "Vehicle") void Leave();
	/** Puts somebody in the open seat who only sits there: the brain does the driving. */
	void Man(const class ACharacter* Model, class USkeletalMesh* Who);
	UFUNCTION(BlueprintPure, Category = "Vehicle") bool IsWrecked() const { return bWrecked; }
	/** Comes in by itself, over the ground and down, and stops here. Called once, right after it was made; physics begins when it is there. */
	void Arrive(const FVector& At, float Yaw, float Seconds);
	bool IsArriving() const { return Arriving > 0.f; }
	/** Something has gone by close on that side at speed: the view gives way by a hair. */
	void Passed(float Side, float Strength) { Ride.Nudge(Side, Strength); }
	/** Whoever drives without keys pulls the triggers here: the first gun, and all the others. */
	virtual void Triggers(bool bMain, bool bSecond) {}
	/** The gun that is aimed with. */
	virtual const UDHWeaponComponent* MainArm() const { return nullptr; }
	/** Where the driver is looking. Scripts may set it while nobody drives. */
	UPROPERTY(BlueprintReadWrite, Category = "Vehicle") FVector AimPoint = FVector::ZeroVector;

protected:
	UFUNCTION() void Hurt(AActor* Actor, float Damage, const UDamageType* Type, AController* By, AActor* Causer);
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	/** Reads the driver's keys. */
	virtual void Drive(APlayerController* Player, float DeltaTime);
	/** Moves the bones. */
	virtual void Animate(UDHVehicleAnimInstance* Anim, float DeltaTime) {}
	/** The driver's sight and gauges. */
	virtual void DrawSight(AHUD* Hud, UCanvas* Canvas, float Scale);
	UFUNCTION() virtual void Wreck(AActor* Killer);
	virtual void SeatRider(APawn* Who);

public:
	/** A bone's place in the mesh before anything moves. */
	FTransform Rest(FName Bone) const;
protected:
	/** Turns a component attached to a bone so that it faces this way, in the mesh's axes, while the bone is at rest. */
	void FaceAtRest(USceneComponent* Component, FName Bone, const FQuat& Facing) const;
	/** Turret and gun angles, in the mesh's own axes, that point a bone's pivot at the aim point. */
	FRotator AimFrom(FName Pivot) const;
	void AddJet(FName Bone);
	static void Mark(UCanvas* Canvas, FVector2D At, float Size, const FLinearColor& Colour, float Width, bool bCross);

	UPROPERTY(Transient) TArray<TObjectPtr<UNiagaraComponent>> Dust;
	/** The sand it draws along behind. A machine without an effect of its own gets the common one once somebody plays it. */
	void RaiseDust();
	bool bDustAsked = false;
	UPROPERTY(Transient) TArray<TObjectPtr<UNiagaraComponent>> Jets;
	/** What stands in its nozzles, the fire behind them and the light they throw (DHEngine.h); Jets only where the table does not know the machine. */
	UPROPERTY(Transient) TObjectPtr<class UDHEngineComponent> Engines;
	UPROPERTY(Transient) TObjectPtr<APawn> Driver;
	/** A wreck is cleared away, but not while somebody is looking at it. */
	virtual void LifeSpanExpired() override;
	bool bWrecked = false;
	double WreckedAt = 0.0;
	float BaseFov = 80.f;
	/** How much narrower the view is and how much slower it turns than usual, and how far up it may look, in degrees. */
	float FovShare = 1.f, LookShare = 1.f, LookTop = 24.f;
	/** The view on its springs. */
	FDHSpeedRide Ride;

private:
	void OnHud(AHUD* Hud, UCanvas* Canvas);
	bool bAwake = false;
	FVector ArriveFrom = FVector::ZeroVector, ArriveAt = FVector::ZeroVector;
	float Arriving = 0.f, ArriveTime = 1.f, ArriveYaw = 0.f;
	float SinceBoarding = 0.f, SinceLook = 9.f, WasYaw = 0.f;
	FDelegateHandle HudHandle;
};
