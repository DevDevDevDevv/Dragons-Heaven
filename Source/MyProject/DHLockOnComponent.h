#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DHLockOnComponent.generated.h"

class AHUD;
class APlayerController;
class UCanvas;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FDHLockChanged, AActor*, Target);

/**
 * Holds the camera on one enemy at a time. Toggle picks the enemy nearest the middle of the view, a flick of the mouse or the
 * right stick moves to the next one on that side, and the lock lets go when the enemy dies, goes too far or stays out of sight.
 * With nobody to lock onto, Toggle swings the camera round behind the player instead.
 */
UCLASS(ClassGroup = (DragonsHeaven), meta = (BlueprintSpawnableComponent))
class MYPROJECT_API UDHLockOnComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UDHLockOnComponent();

	/** How far away an enemy can be picked, and how far it can get before the lock lets go, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lock On") float Range = 2400.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lock On") float BreakRange = 3200.f;
	/** Seconds an enemy may stay behind cover before the lock lets go. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lock On") float LostSightTime = 1.8f;
	/** How quickly the camera swings onto the enemy. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lock On") float TurnSpeed = 7.f;
	/** Sideways look, in mouse counts or stick degrees gathered within a moment, that moves to the next enemy. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lock On") float FlickThreshold = 18.f;
	/** The camera looks this many degrees below the line to the enemy, which lifts it over the player's shoulder. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lock On") float LookDown = 9.f;
	/** Set by the pawn every frame of a fight hand to hand: how many degrees the view stands round to the side of the line to the enemy, so
	 * that her own back does not hide them, and how much of the usual tilt gives way to a level view (0 to 1). */
	float Swing = 0.f, Level = 0.f;
	/** Camera arm when the enemy is at arm's length, and when it is at the edge of Range, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lock On") float ArmNear = 430.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lock On") float ArmFar = 520.f;

	UPROPERTY(BlueprintAssignable, Category = "Lock On") FDHLockChanged OnTargetChanged;

	UFUNCTION(BlueprintPure, Category = "Lock On") bool HasTarget() const { return Target.IsValid(); }
	UFUNCTION(BlueprintPure, Category = "Lock On") AActor* GetTarget() const { return Target.Get(); }
	UFUNCTION(BlueprintCallable, Category = "Lock On") void Toggle();
	/** +1 to the next enemy on the right of the present one, -1 on the left. Returns true when it moved. */
	UFUNCTION(BlueprintCallable, Category = "Lock On") bool Switch(int32 Direction);
	UFUNCTION(BlueprintCallable, Category = "Lock On") void Clear();

	/**
	 * Called by the pawn each frame with what the player did with the look controls. Returns true when the lock is steering the
	 * camera, and the pawn must then leave the view alone.
	 */
	bool Steer(APlayerController* Player, const FVector2D& Look, float DeltaTime);
	/** Camera arm length the pawn should use now, given its own free length. */
	float WantedArm(float FreeLength) const;
	/** The point on an enemy the camera and the mark hold: the chest. */
	static FVector FocusOf(const AActor* Actor);

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	struct FCandidate
	{
		AActor* Actor = nullptr;
		/** Degrees to the right of the middle of the view. */
		float Side = 0.f;
		float Distance = 0.f;
	};
	void Gather(TArray<FCandidate>& Out, float MaxDistance) const;
	bool Usable(const AActor* Actor, float MaxDistance) const;
	bool Sees(const AActor* Actor) const;
	FVector ViewFrom() const;
	void Set(AActor* NewTarget);
	void OnHud(AHUD* Hud, UCanvas* Canvas);

	TWeakObjectPtr<AActor> Target;
	float LockedFor = 0.f, HiddenFor = 0.f, SightCheck = 0.f;
	float Flick = 0.f, FlickRest = 0.f, Tilt = 0.f;
	/** Seconds left of swinging the camera round behind the player. */
	float Recenter = 0.f;
	float RecenterYaw = 0.f;
	FDelegateHandle HudHandle;
};
