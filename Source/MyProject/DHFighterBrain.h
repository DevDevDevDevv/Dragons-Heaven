// Fights for anyone on foot who is not the player. It only wants things, as a player's keys do: a way to go, a blow, a raised guard, a
// dodge; the fight component does them. Several who fight the same person take turns, which UDHCombatDirector gives out: the others go round
// her, feint and wait for theirs.
// With a gun in its belt it keeps its distance and gets behind something, and comes out from there only to shoot: DHFighterShoot.cpp.
// Nobody about, it keeps its post, walks its round, or goes where whoever leads it goes.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DHCombatDirector.h"
#include "DHCoverComponent.h"
#include "DHFighterBrain.generated.h"

class ADHFighter;
class UAnimSequence;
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
	/** Gets behind something and shoots from there. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Shooting") bool bCover = true;
	/** Bursts from one place before it may look for another. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Shooting") int32 Stay = 3;
	/** Seconds it keeps its sights on the place where it saw the enemy last, before anybody goes there to look. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Shooting") float Hold = 9.f;
};

/** Something to get behind. Places are where the feet are, in the world. */
struct FDHShelter
{
	/** Where he hides, and where he steps out to shoot: the same behind something low. */
	FVector At = FVector::ZeroVector, Out = FVector::ZeroVector;
	/** The way the wall looks, towards him. */
	FVector Normal = FVector::ForwardVector;
	/** 1 when he comes out to the right as he looks at the wall, -1 to the left. */
	float Side = 1.f, Top = 0.f, Cost = 0.f;
	bool bLow = false, bIs = false;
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
	/** How it fights hand to hand, and what it does with a gun. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") EDHManner Manner = EDHManner::Plain;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") EDHRole Role = EDHRole::Rifle;
	/** Takes on a manner: what it already has of patience, guard, dodging and heavy blows is changed by it. */
	void SetManner(EDHManner To);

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

	/** For one without a weapon, asked for once a frame while the brain itself is off: he gets behind something, or ducks where he is, and stays there. */
	void Cower(AActor* From, const FVector& Foe, float DeltaTime);
	/** One without a weapon gets out of the way of whoever comes straight at him; true while he does. Where there is no room she can push past him. */
	bool Aside(APawn* From, float DeltaTime);
	/** Somebody has said where the enemy is. */
	void Rouse(AActor* Who);
	/** Knows of an enemy, or has just lost one. */
	bool IsAlert() const { return Enemy.IsValid() || Alert > 0.f; }
	AActor* GetEnemy() const { return Enemy.Get(); }
	FString Mood() const;
	/** What the figure shows while it hides: read by UDHAvocetAnimInstance once a frame. */
	const FDHCoverPose& GetPose() const { return Pose; }
	/** In a shootout, behind something, and out of it to shoot; for the tests and for whoever counts them. */
	bool IsHiding() const { return Tactic == ETactic::In; }
	bool IsOut() const { return Tactic == ETactic::Out; }
	/** For tests. */
	UFUNCTION(BlueprintPure, Category = "Brain") FString Report() const;

private:
	enum class EMood : uint8 { Idle, Close, Wait, Attack, Back, Flee, Shoot, Seek };
	void Look(ADHFighter* Me);
	/** Waiting for its turn: round the enemy to the place that is its own, with a feint now and then. */
	void Wait(ADHFighter* Me, AActor* E, const FVector& Dir, float Gap, float DeltaTime);
	/** Asks for a turn to shoot and begins: a burst, one careful shot, or fire beside her that keeps her down. */
	bool Open(ADHFighter* Me, AActor* E, bool bMayPin);
	/** Stops shooting and gives the turn back. */
	void CeaseFire(float Rest);
	/** The careful shot: he takes aim where she can see and hear it, holds still for the last moment, and fires. */
	void Careful(ADHFighter* Me, AActor* E, float DeltaTime);
	/** She is right before him: back, with the gun up, and a kick to make room. */
	void HoldOff(ADHFighter* Me, AActor* E, const FVector& Dir, float Gap, float DeltaTime);
	void Shout(ADHFighter* Me);
	/** What is done while nobody is about. */
	void Rest(ADHFighter* Me, float DeltaTime);
	/** With a gun: bKnown false while he only remembers where the enemy was. */
	void Shoot(ADHFighter* Me, AActor* E, bool bKnown, float DeltaTime);
	/** In the open; going to it; behind it; out of it, shooting; and on the way back. */
	enum class ETactic : uint8 { Open, Go, In, Out, Back };
	bool Probe(const ADHFighter* Me, const AActor* E, const FVector& Foe, const FVector& P, FDHShelter& Out) const;
	bool Seek(const ADHFighter* Me, const AActor* E, const FVector& Foe);
	void BeginSeek();
	void Drop();
	bool Burst(ADHFighter* Me, bool bFree);
	/** How many degrees his shots at this enemy may be off. */
	float Unsteady(const ADHFighter* Me, const AActor* E, bool bKnown, float By) const;
	bool StepTo(ADHFighter* Me, const FVector& Feet, float Speed, float Near, float DeltaTime);
	void Along(ADHFighter* Me, float DeltaTime) const;
	void Show(const TCHAR* Name, float DeltaTime);
	/** How many others of his side after the same enemy are like that. */
	int32 Mates(const ADHFighter* Me, TFunctionRef<bool(const UDHFighterBrain&)> Which) const;
	/** A place to shoot from, or with bHide one to load behind. */
	void PickSpot(ADHFighter* Me, const AActor* E, bool bHide);
	/** The slot to have in hand now. */
	int32 Hand(const ADHFighter* Me, const AActor* E, float Gap);
	/** Which way to go to get to a place, and how far off it is; with a guide a place on another floor is far. */
	FVector Toward(const ADHFighter* Me, const FVector& To) const;
	float Distance(const FVector& From, const FVector& To) const;
	/** Bends the way round people of its own side, walls and drops. */
	FVector Path(ADHFighter* Me, const FVector& Want);
	/** bStraight: the last steps, not bent round anything. */
	void Go(ADHFighter* Me, const FVector& Way, float Speed, float DeltaTime, bool bStraight = false);

	TWeakObjectPtr<AActor> Enemy, Danger;
	EMood State = EMood::Idle;
	float InMood = 0.f, SinceLook = 10.f, NextAttack = 1.f, Side = 1.f, NextSide = 0.f, GuardLeft = 0.f, PressIn = 0.f, Clock = 0.f, SincePath = 1.f, Bend = 0.f, LostFor = 0.f;
	int32 Blows = 0;
	float NextFeint = 2.f, FeintLeft = 0.f;
	bool bSeenBlow = false, bBroke = false;
	/** Clock from which he may jump aside again. */
	float DodgeFrom = 0.f;
	/** How near he goes for his first blow, by what he has in his hand: a staff strikes from further off than a fist. */
	float StrikeFrom = 150.f;
	/** The spear's answer to somebody who has come in too close has been given in this attack. */
	bool bThrust = false;
	/** Whom he lets push past just now. */
	TWeakObjectPtr<APawn> Past;
	/** Clock from which he may make off again because she has come near. Until then he stands to her: a gunman who runs each time is never caught. */
	float YieldFrom = 0.f;
	/** Whoever has learned to fight notices what she does again and again: her last blows and when they came, and whether this one is no news. */
	bool Reads(const ADHFighter* Me, const AActor* E);
	TArray<TPair<FName, float>> Studied;
	FName Watched;
	float LastHealth = -1.f;

	// with a gun
	/** Has a turn to shoot; fires beside her; takes his time over one shot, seconds left of it; and kicked just now. */
	bool bGunTurn = false, bBeside = false, bCareful = false, bKicked = false;
	/** Gives his gun up for a blade when she is right before him: only some do. */
	bool bSwaps = false;
	float AimLeft = 0.f, LostAim = 0.f;
	/** Seconds until it is told whether she got out of the way of his careful shot, and whether she tried. */
	float Verdict = 0.f;
	bool bRolled = false;
	/** Leads others: sends one round her side now and then, while the rest keep her down. */
	void Command(ADHFighter* Me, const AActor* E, float DeltaTime);
	float NextOrder = 6.f, KeepDown = 0.f;
	/** Sent round: he looks for his next place to her left (-1) or right (1). */
	float Flank = 0.f;
	int32 Fired = 0;
	FVector AimAt = FVector::ZeroVector, Miss = FVector::ZeroVector;
	int32 GunSlot = -1, BladeSlot = -1, ShotsLeft = 0, LastLoaded = 0;
	bool bKnowsArms = false, bNearby = false, bSees = false, bMoving = false, bFiring = false;
	float Blind = 0.f, SinceSee = 1.f, OnTarget = 0.f, Pause = 0.f, SpotAge = 100.f, Travel = 0.f;
	FVector Spot = FVector::ZeroVector, LastSeen = FVector::ZeroVector;
	// the shootout
	TWeakObjectPtr<AActor> Quarry;
	FDHShelter Shelter, Found;
	ETactic Tactic = ETactic::Open;
	FDHCoverPose Pose;
	UPROPERTY(Transient) TMap<FName, TObjectPtr<UAnimSequence>> Tucks;
	bool bSeeking = false, bClear = false, bHurt = false, bShot = false, bPins = false;
	int32 Tried = 0, Bursts = 0, Flanked = 0;
	float Tuck = 0.f, InTactic = 0.f, HideFor = 0.f, NextSeek = 0.f, SinceFlank = 0.f, Unseen = 100.f, HoldFor = 0.f;
	// at rest
	float Alert = 0.f, Stand = 0.f, SinceShout = 10.f;
	int32 Leg = 0;
	/** Where he stands about his post, and which post that was. */
	FVector Stroll = FVector::ZeroVector, Here = FVector::ZeroVector, HereOf = FVector::ZeroVector;
	bool bStrolls = false, bHere = false, bThere = false;
};
