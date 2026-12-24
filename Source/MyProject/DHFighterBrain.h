// Fights for anyone on foot who is not the player. It only wants things, as a player's keys do: a way to go, a blow, a raised guard, a
// dodge; the fight component does them. Several who fight the same person take turns: two at most go in, the others go round and wait.
// With a gun in its belt it keeps its distance: it looks for a place it can shoot from, if there is one behind something low, aims, lets
// off a burst, and goes elsewhere. Nobody about, it keeps its post, walks its round, or goes where whoever leads it goes.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DHFighterBrain.generated.h"

class ADHFighter;
class UDHFightComponent;

/** Somewhere to go, and what to do there. */
struct FDHErrand
{
	FVector To = FVector::ZeroVector;
	float Speed = 150.f, Yaw = 0.f;
	/** Turns to Yaw once it is there. */
	bool bFaces = false;
};

/** What somebody with real senses knows (Agent 5: UDHSensesComponent). Without it the brain sees for itself, as ever. */
class IDHSenses
{
public:
	virtual ~IDHSenses() = default;
	/** Whether he knows of this one just now: the brain fights nobody it is told no about. */
	virtual bool Knows(const APawn& Who) const = 0;
	/** Asked first when there is no enemy. False: he does what he always does. */
	virtual bool Errand(FDHErrand& Out) = 0;
	/** Somebody has told him where the enemy is, or he has been hit. */
	virtual void Told(AActor* Who, const FVector& LastSeen) = 0;
};

/** How somebody uses a gun. Distances in cm. */
USTRUCT(BlueprintType)
struct FDHShooting
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Shooting") float Near = 900.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Shooting") float Far = 2200.f;
	/** Seconds of taking aim before the first shot, shots in a burst, and seconds between bursts. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Shooting") float Aim = 0.8f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Shooting") int32 Burst = 1;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Shooting") float Rest = 1.8f;
	/** Degrees its aim is off once it has settled. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Shooting") float Wander = 1.8f;
	/** How many may be firing at one enemy at the same time. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Shooting") int32 Together = 2;
	/** Chance that it looks for another place after a burst. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Shooting") float Restless = 0.5f;
};

UCLASS(ClassGroup = (DragonsHeaven))
class MYPROJECT_API UDHFighterBrain : public UActorComponent
{
	GENERATED_BODY()

public:
	UDHFighterBrain();
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** How far it sees, how far it follows, and the distance it waits its turn at, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") float SightRange = 3500.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") float ChaseRange = 6000.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") float WaitRange = 330.f;
	/** From here it strikes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") float StrikeRange = 150.f;
	/** Seconds between its attacks, and how many people may go for one enemy at once. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") float Patience = 2.2f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") int32 Together = 2;
	/** Chances, from 0 to 1, that it guards or dodges a blow it sees coming, and that an attack of its own is a heavy one. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") float Guard = 0.45f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") float Dodge = 0.22f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") float Heavy = 0.28f;
	/** With this share of its health left it loses heart and gives ground for a while. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") float Courage = 0.28f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") float RunSpeed = 470.f;
	/** A machine this near is run from. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") float MachineFear = 2600.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") FDHShooting Shooting;

	/** Where it belongs: it comes back here, looks this way, and does not follow anybody further than Leash from it. */
	FVector Post = FVector::ZeroVector;
	float PostYaw = 0.f, Leash = 5000.f;
	bool bPosted = false;
	/** Strolls about its post this far, cm; 0 stands. */
	float Beat = 0.f;
	/** How near to his post is near enough, cm. Less than half a metre for whoever sits down there or works at something. */
	float Close = 110.f;
	/** Or walks round these, one after the other. Those with a leader keep beside him instead: ahead and to the right of him, cm. */
	TArray<FVector> Route;
	TWeakObjectPtr<ADHFighter> Leader;
	FVector2D Station = FVector2D::ZeroVector;
	/** Those with the same number, other than 0, tell each other what they see. */
	int32 Squad = 0;

	/** Set by whoever gives him senses, and taken back by the same. */
	IDHSenses* Senses = nullptr;
	/** Knows the way through rooms: from here to there, where to go next (world, cm). Where it says nothing he goes straight. */
	TFunction<bool(const FVector& /*From*/, const FVector& /*To*/, FVector& /*Next*/)> Guide;
	/** Has something to do where he is and is left to it: at rest the brain does not move him. Senses, alarm and fight go on. */
	bool bBusy = false;
	/** What he stands on has moved: everything he remembers a place of goes with it. */
	void Carry(const FTransform& Step);

	/** Somebody has said where the enemy is. */
	void Rouse(AActor* Who);
	/** Knows of an enemy, or has just lost one. */
	bool IsAlert() const { return Enemy.IsValid() || Alert > 0.f; }
	AActor* GetEnemy() const { return Enemy.Get(); }
	FString Mood() const;

private:
	enum class EMood : uint8 { Idle, Close, Wait, Attack, Back, Flee, Shoot, Seek };
	void Look(ADHFighter* Me);
	bool MayAttack(const ADHFighter* Me) const;
	bool MayShoot(const ADHFighter* Me) const;
	void Shout(ADHFighter* Me);
	/** What is done while nobody is about. */
	void Rest(ADHFighter* Me, float DeltaTime);
	void Shoot(ADHFighter* Me, AActor* E, float Gap, const FVector& Dir, float DeltaTime);
	/** A place to shoot from, or with bHide one to load behind. */
	void PickSpot(ADHFighter* Me, const AActor* E, bool bHide);
	/** The slot to have in hand now. */
	int32 Hand(const ADHFighter* Me, const AActor* E, float Gap);
	/** Which way to go to get to a place, and how far off it is; with a guide a place on another floor is far. */
	FVector Toward(const ADHFighter* Me, const FVector& To) const;
	float Distance(const FVector& From, const FVector& To) const;
	/** Bends the way round people of its own side, walls and drops. */
	FVector Path(ADHFighter* Me, const FVector& Want);
	void Go(ADHFighter* Me, const FVector& Way, float Speed, float DeltaTime);

	TWeakObjectPtr<AActor> Enemy, Danger;
	EMood State = EMood::Idle;
	float InMood = 0.f, SinceLook = 10.f, NextAttack = 1.f, Side = 1.f, NextSide = 0.f, GuardLeft = 0.f, PressIn = 0.f, Clock = 0.f, SincePath = 1.f, Bend = 0.f, LostFor = 0.f;
	int32 Blows = 0;
	bool bSeenBlow = false, bBroke = false;
	float LastHealth = -1.f;

	// with a gun
	int32 GunSlot = -1, BladeSlot = -1, ShotsLeft = 0, LastLoaded = 0;
	bool bKnowsArms = false, bNearby = false, bSees = false, bMoving = false, bFiring = false;
	float Blind = 0.f, SinceSee = 1.f, OnTarget = 0.f, Pause = 0.f, SpotAge = 100.f, Travel = 0.f;
	FVector Spot = FVector::ZeroVector, LastSeen = FVector::ZeroVector;
	// at rest
	float Alert = 0.f, Stand = 0.f, SinceShout = 10.f;
	int32 Leg = 0;
	/** Where he stands about his post, and which post that was. */
	FVector Stroll = FVector::ZeroVector, Here = FVector::ZeroVector, HereOf = FVector::ZeroVector;
	bool bStrolls = false, bHere = false, bThere = false;
};
