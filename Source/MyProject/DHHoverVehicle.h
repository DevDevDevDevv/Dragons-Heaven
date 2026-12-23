#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "DHHoverVehicle.generated.h"

class AHUD;
class UBoxComponent;
class UCameraComponent;
class UCanvas;
class UDHHealthComponent;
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
	virtual void PossessedBy(AController* NewController) override;
	virtual void UnPossessed() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle") TObjectPtr<UBoxComponent> Body;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle") TObjectPtr<USkeletalMeshComponent> Mesh;
	/** The driver in the open seat: wears the mesh and the animation of whoever climbed in. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle") TObjectPtr<USkeletalMeshComponent> Rider;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle") TObjectPtr<USpringArmComponent> Arm;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle") TObjectPtr<UCameraComponent> Camera;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle") TObjectPtr<UDHHoverMovementComponent> Hover;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Vehicle") TObjectPtr<UDHHealthComponent> Health;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle") float MassKg = 30000.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle") FVector CentreOfMass = FVector::ZeroVector;
	/** How close the player must stand to get in, in cm from the middle of the machine. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle") float BoardDistance = 800.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle") FText DisplayName;
	/** Bone the driver sits on, for machines with an open cockpit. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle") FName SeatBone;

	/** Blown sand under each lift point: expects User.Rate and User.GritRate. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Effects") TObjectPtr<UNiagaraSystem> DustEffect;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Effects") float DustRate = 12.f;
	/** Exhaust flame: expects User.Rate, User.Speed and User.Size. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Effects") TObjectPtr<UNiagaraSystem> JetEffect;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Effects") float JetSize = 55.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle|Effects") TObjectPtr<UNiagaraSystem> WreckEffect;

	UFUNCTION(BlueprintCallable, Category = "Vehicle") void Board(APlayerController* Player);
	UFUNCTION(BlueprintCallable, Category = "Vehicle") void Leave();
	UFUNCTION(BlueprintPure, Category = "Vehicle") bool IsWrecked() const { return bWrecked; }
	/** Comes in by itself, over the ground and down, and stops here. Called once, right after it was made; physics begins when it is there. */
	void Arrive(const FVector& At, float Yaw, float Seconds);
	bool IsArriving() const { return Arriving > 0.f; }
	/** Where the driver is looking. Scripts may set it while nobody drives. */
	UPROPERTY(BlueprintReadWrite, Category = "Vehicle") FVector AimPoint = FVector::ZeroVector;

protected:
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

	/** A bone's place in the mesh before anything moves. */
	FTransform Rest(FName Bone) const;
	/** Turns a component attached to a bone so that it faces this way, in the mesh's axes, while the bone is at rest. */
	void FaceAtRest(USceneComponent* Component, FName Bone, const FQuat& Facing) const;
	/** Turret and gun angles, in the mesh's own axes, that point a bone's pivot at the aim point. */
	FRotator AimFrom(FName Pivot) const;
	void AddJet(FName Bone);
	static void Mark(UCanvas* Canvas, FVector2D At, float Size, const FLinearColor& Colour, float Width, bool bCross);

	UPROPERTY(Transient) TArray<TObjectPtr<UNiagaraComponent>> Dust;
	UPROPERTY(Transient) TArray<TObjectPtr<UNiagaraComponent>> Jets;
	UPROPERTY(Transient) TObjectPtr<APawn> Driver;
	bool bWrecked = false;
	float BaseFov = 80.f;
	/** How much narrower the view is and how much slower it turns than usual, and how far up it may look, in degrees. */
	float FovShare = 1.f, LookShare = 1.f, LookTop = 24.f;

private:
	void OnHud(AHUD* Hud, UCanvas* Canvas);
	bool bAwake = false;
	FVector ArriveFrom = FVector::ZeroVector, ArriveAt = FVector::ZeroVector;
	float Arriving = 0.f, ArriveTime = 1.f, ArriveYaw = 0.f;
	float SinceBoarding = 0.f;
	FDelegateHandle HudHandle;
};
