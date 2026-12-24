// Pilots a war machine nobody else is piloting. It works the same controls a player has, so whatever a machine can do for one it can
// do for the other. What kind of fighter it is comes from its tactics: a gun platform keeps its distance, a duellist circles.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DHMechBrain.generated.h"

class ADHMech;

/** A way of fighting. Distances in cm, chances from 0 to 1. */
USTRUCT(BlueprintType)
struct FDHMechTactics
{
	GENERATED_BODY()

	/** The distance it likes to fight at: closer than the first it gives ground, farther than the second it comes on. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tactics") float Near = 4000.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tactics") float Far = 9000.f;
	/** How much it goes round its enemy rather than standing. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tactics") float Circle = 0.6f;
	/** How often it boosts when it moves, dodges what comes at it, and takes to the air. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tactics") float Boost = 0.4f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tactics") float Dodge = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tactics") float Leap = 0.2f;
	/** Breaks off with this share of its armour left. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tactics") float Retreat = 0.25f;
	/** Shots after which it looks for another place to shoot from; 0 for never. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tactics") int32 MoveAfter = 0;
	/** Seconds between one decision and the next. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tactics") float Patience = 1.1f;
	/** How often it covers itself after a blow, if it has something to do it with. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tactics") float Guard = 0.f;
	/** How far its aim wanders at 100 m, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tactics") float Wander = 260.f;
};

/** Orders from somebody who leads several machines (UDHMechBattle). Without them each fights for itself. */
struct FDHMechTask
{
	bool bSet = false;
	/** Stands at its post, looks about and fights nobody. */
	bool bGuard = false;
	FVector Post = FVector::ZeroVector;
	float PostYaw = 0.f;
	/** What it looks at from there; zero for nothing in particular. */
	FVector Look = FVector::ZeroVector;
	/** Whom to fight, however far away. */
	TWeakObjectPtr<AActor> Focus;
	/** Its turn to attack in earnest. Otherwise it keeps to its place and only sends a few shots over. */
	bool bPress = true;
	FVector Place = FVector::ZeroVector;
	/** No shot at all, and then everybody at once. */
	bool bHold = false, bVolley = false;
	/** How many times further than usual its aim wanders. */
	float Loose = 1.f;
	/** Share of its usual damage that it does. */
	float Force = 1.f;
};

UCLASS(ClassGroup = (DragonsHeaven))
class MYPROJECT_API UDHMechBrain : public UActorComponent
{
	GENERATED_BODY()

public:
	UDHMechBrain();
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") FDHMechTactics Tactics;
	/** How far away it notices an enemy. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") float Awareness = 60000.f;

	/** Fills in the machine's orders for this frame. */
	void Think(float DeltaTime);
	void Felt(float Damage, AActor* Causer);
	/** Set by whoever leads it. */
	FDHMechTask Task;
	/** It has been hit, on guard or not. */
	DECLARE_DELEGATE_TwoParams(FStruck, ADHMech*, AActor*);
	FStruck OnStruck;
	/** Where its eyes are and which way they look. */
	void Eye(FVector& At, FVector& Looks) const;
	bool SeesEnemy() const { return bSees && Enemy.IsValid(); }
	AActor* GetEnemy() const { return Enemy.Get(); }
	/** What it is about, for the test bench. */
	FString Mood() const;

private:
	enum class EMood : uint8 { Watch, Close, Fight, Shift, Flee };
	void Choose(ADHMech* M);
	void Decide(ADHMech* M, const FVector& To, float Away);
	void Aim(ADHMech* M, float DeltaTime);
	void Fire(ADHMech* M, float DeltaTime, float Away);
	void Evade(ADHMech* M, float DeltaTime);
	void Guard(ADHMech* M);
	/** The way to go while it is not its turn. */
	FVector Wait(const ADHMech* M, const FVector& To, float Away);
	/** The way to go, bent round whatever cannot be walked over. */
	FVector Path(ADHMech* M, const FVector& Want);
	bool Sees(const ADHMech* M, const AActor* Who) const;

	TWeakObjectPtr<AActor> Enemy;
	EMood State = EMood::Watch;
	float Rest = 0.f, GuardFor = 0.f, CoverRest = 0.f;
	int32 Swings = 0;
	float SinceChoice = 10.f, NextDecision = 0.f, FleeLeft = 0.f, Alarm = 0.f, Clock = 0.f, OnTarget = 0.f, Unseen = 0.f, HoverLeft = 0.f, BurstClock = 0.f, SincePath = 1.f;
	float Side = 1.f, Bend = 0.f;
	int32 ShotsHere = 0, LastCount = 0;
	bool bBoost = false, bSees = false, bWantJump = false, bWantDodge = false, bReturns = false, bWalks = false;
	FVector Way = FVector::ZeroVector, Held = FVector::ZeroVector, DodgeTo = FVector::ZeroVector;
};
