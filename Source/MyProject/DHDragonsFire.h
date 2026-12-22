// Dragon's Fire: the great gun of Dragon's Heaven. It can be carried by a person or hung on a war machine. It opens, runs out its
// barrel and gathers for some seconds, in plain sight of everyone, and then throws a single bolt. Where that lands a ragged burst of
// light stands over the desert, red lightning runs in it, the sand goes out in rings to the horizon, and a tower of dust climbs out of
// the middle and rolls over at the top.

#pragma once

#include "CoreMinimal.h"
#include "DHGaitComponent.h"
#include "GameFramework/Actor.h"
#include "DHDragonsFire.generated.h"

class ADHBeam;
class AHUD;
class UCanvas;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UNiagaraComponent;
class USkeletalMeshComponent;
class UStaticMeshComponent;

/** What is left of the desert where the bolt came down. Runs by itself for the better part of a minute. */
UCLASS(NotPlaceable)
class MYPROJECT_API ADHDragonBlast : public AActor
{
	GENERATED_BODY()

public:
	ADHDragonBlast();
	virtual void Tick(float DeltaTime) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	static ADHDragonBlast* Set(UWorld* World, const FVector& At, AActor* Causer);
	/** Seconds since the last one anywhere in this world, and where it was. */
	static float SinceLast(const UWorld* World, FVector& Where);

private:
	void Cloud(float DeltaTime);
	void Lightning(float DeltaTime);
	void Haze(float Share);
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Dome;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Halo;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Shock;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Puffs[3];
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Paint[3];
	UPROPERTY() TObjectPtr<AActor> Causer;

	struct FBall
	{
		/** Where it belongs: 0 the cap, 1 the stem, 2 the skirt of dust along the ground, 3 the collar that hangs under the cap. */
		uint8 Part;
		uint8 Kind;
		int32 Slot;
		/** Round the tower, round the roll of the cap or up the stem, and its own size, speed and grain. */
		float Around, Along, Size, Pace, Grain;
		FQuat Turn;
	};
	struct FBolt
	{
		TArray<FVector> Points;
		float Left, Width;
	};
	TArray<FBall> Balls;
	TArray<FBolt> Bolts;
	float Age = 0.f, NextBolt = 0.1f, NextRain = 3.f, NormalHaze = -1.f, NormalMax = -1.f;
	int32 Stage = 0;
};

/** The bolt on its way. */
UCLASS(NotPlaceable)
class MYPROJECT_API ADHDragonBolt : public AActor
{
	GENERATED_BODY()

public:
	ADHDragonBolt();
	virtual void Tick(float DeltaTime) override;
	static ADHDragonBolt* Send(AActor* From, const FVector& At, const FVector& Way);

private:
	UPROPERTY() TObjectPtr<ADHBeam> Tail;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Head;
	UPROPERTY() TObjectPtr<UNiagaraComponent> Smoke;
	FVector V = FVector::ZeroVector, Start = FVector::ZeroVector;
	float Age = 0.f, Gone = 0.f, SinceWave = 0.f;
};

UCLASS(NotPlaceable)
class MYPROJECT_API ADHDragonsFire : public AActor
{
	GENERATED_BODY()

public:
	ADHDragonsFire();
	virtual void Tick(float DeltaTime) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Dragon's Fire") TObjectPtr<USkeletalMeshComponent> Mesh;
	/** Seconds from the trigger to the bolt, and from the bolt until it can be done again. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dragon's Fire") float ChargeTime = 4.2f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dragon's Fire") float CoolTime = 24.f;
	/** Size of the gun in a person's hands. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dragon's Fire") float HandScale = 0.375f;

	/** Gives one to a machine or a person. */
	static ADHDragonsFire* Make(AActor* Bearer, bool bOnMech);
	/** Begins the sequence; while it still gathers, breaks it off. */
	UFUNCTION(BlueprintCallable, Category = "Dragon's Fire") void Begin();
	/** Gathering, firing, or still ringing from the shot. */
	UFUNCTION(BlueprintPure, Category = "Dragon's Fire") bool IsBusy() const { return Charge > 0.f || (Cool > 0.f && SinceShot < 1.8f); }
	UFUNCTION(BlueprintPure, Category = "Dragon's Fire") float GetCharge() const { return Charge; }
	UFUNCTION(BlueprintPure, Category = "Dragon's Fire") float GetReady() const { return Cool > 0.f ? 1.f - Cool / CoolTime : 1.f; }
	UFUNCTION(BlueprintPure, Category = "Dragon's Fire") float GetSinceShot() const { return SinceShot; }
	UFUNCTION(BlueprintCallable, Category = "Dragon's Fire") void Refill() { Cool = 0.f; }
	AActor* GetBearer() const { return Bearer; }
	/** Called by the machine each frame: where the saddle is (its size is the gun's), and what to aim at. */
	void Place(const FTransform& Seat, const FVector& Aim, float DeltaTime);
	/** Where a hand belongs, in the world: 0 left, 1 right. */
	FVector Grip(int32 Hand) const;
	/** One that is about to fire, near and on the other side; or none. Someone this near one that just went off is also in danger. */
	static const ADHDragonsFire* Threat(const FVector& At, uint8 Team);

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	void Hold(float DeltaTime);
	void Pose(float DeltaTime);
	void Gather(float DeltaTime);
	void Fire();
	void OnHud(AHUD* Hud, UCanvas* Canvas);
	FVector At(FName Bone, const FVector& Beside = FVector::ZeroVector) const;
	FVector Bore() const;

	UPROPERTY() TObjectPtr<AActor> Bearer;
	UPROPERTY(Transient) TObjectPtr<UNiagaraComponent> Light;
	UPROPERTY(Transient) TArray<TObjectPtr<UNiagaraComponent>> Vents;
	bool bMech = false;
	/** 0 at rest, 1 the instant it fires. */
	float Charge = 0.f, Cool = 0.f, SinceShot = 100.f, Pulse = 0.f, Clock = 0.f;
	/** Shut to open, the barrel on its slide, the hood, and the turn of the gun on its mount. */
	FDHSpring Gate, Slide, Hood;
	float Yaw = 0.f, Pitch = 0.f;
	FDHSpring Heave, Droop;
	FVector Mark = FVector::ZeroVector;
	FDelegateHandle HudHandle;
};
