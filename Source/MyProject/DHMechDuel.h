// Two machines within arm's length. The weapons only move; whether a blow lands, is caught, turned aside, breaks a guard or locks both
// machines together is decided here, in one place, by rules that stand in Data/mechduel.json.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DHMechDuel.generated.h"

class UMaterialInstanceDynamic;
class ADHMech;
class UCanvas;
class UDHMechMelee;
struct FDHClash;
struct FDHExecution;
struct FDHMechOrder;
struct FMinimalViewInfo;

/** What a machine is about while another one is close. */
UENUM(BlueprintType)
enum class EDHDuel : uint8
{
	Free,
	Guard,
	/** Has just turned a blow aside. */
	Parry,
	/** Tried to and there was nothing: open. */
	Missed,
	/** Its own blow was turned aside: open. */
	Deflected,
	/** Struck so hard that it has to catch itself. */
	Flinch,
	/** Its guard has been beaten open. */
	Broken,
	Clash,
	Won,
	Lost,
	Parted,
	/** Ends the other one: closes in, breaks its stance, drives the weapon in. */
	Kill,
	/** The other end of that: thrown off its feet, and it will not stand again. */
	Doomed
};

/** Where a blow comes from, seen by the one who strikes. */
enum class EDHBlowWay : uint8 { Right, Left, Over, Up, Thrust };

enum class EDHMeet : uint8 { Hit, Blocked, Broken, Parried, Clash };

/** A blow on its way. */
struct FDHBlow
{
	EDHBlowWay Way = EDHBlowWay::Right;
	bool bHeavy = false, bBlade = false;
	/** Of a heavy one: how long it was held back, 0 to 1. */
	float Charge = 0.f;
	float Damage = 0.f, Push = 0.f;
	/** Seconds until it can land, below zero once it can; seconds until it no longer can. */
	float Due = 0.f, Left = 0.f;
	int32 Serial = 0;
};

/** The rules, the same for everybody. */
USTRUCT(BlueprintType)
struct FDHDuelRules
{
	GENERATED_BODY()

	/** Room between two machines, in cm, within which they fight hand to hand. */
	UPROPERTY() float Near = 1500.f;

	// ---- parry
	UPROPERTY() float ParryWindow = 0.20f;
	/** Pressed again sooner than this, it is only a block. */
	UPROPERTY() float ParryAgain = 0.6f;
	/** Let go sooner than this, it was meant as a parry. */
	UPROPERTY() float TapTime = 0.22f;
	UPROPERTY() float ParryTime = 0.45f;
	UPROPERTY() float MissedTime = 0.45f;
	UPROPERTY() float DeflectTime = 1.1f;
	UPROPERTY() float DeflectHeavyTime = 1.6f;
	/** After a parry, a guard break or a clash won: how long the answer hurts more, and how much. */
	UPROPERTY() float AnswerTime = 1.4f;
	UPROPERTY() float AnswerTimes = 1.35f;
	/** What strikes a machine that is open hurts so many times as much. */
	UPROPERTY() float OpenTimes = 1.2f;

	// ---- guard
	UPROPERTY() float GuardArc = 65.f;
	UPROPERTY() float GuardPace = 0.5f;
	UPROPERTY() float GuardTurn = 0.6f;
	/** Of the store, by the second it is held up; by a plain blow caught; what comes back by the second, and after how long. */
	UPROPERTY() float GuardDrain = 0.06f;
	UPROPERTY() float GuardCost = 0.24f;
	UPROPERTY() float GuardBack = 0.22f;
	UPROPERTY() float GuardWait = 1.1f;

	// ---- guard break
	UPROPERTY() float BreakTime = 2.6f;
	UPROPERTY() float BreakHelpless = 0.9f;
	UPROPERTY() float BreakPace = 0.45f;
	/** After it, no guard and no parry for this long. */
	UPROPERTY() float NoGuard = 0.8f;

	// ---- the heavy blow
	UPROPERTY() float ChargeTime = 1.3f;
	/** Held longer than this it lets go by itself. */
	UPROPERTY() float ChargeMost = 2.6f;
	UPROPERTY() float ChargeLeast = 0.35f;
	/** Share of the charge from which a great blow on somebody who cannot answer becomes the finishing blow. */
	UPROPERTY() float FinishCharge = 0.5f;
	UPROPERTY() float ChargePace = 0.55f;
	UPROPERTY() float HeavyLeast = 1.6f;
	UPROPERTY() float HeavyMost = 2.6f;
	UPROPERTY() float FlinchTime = 0.85f;
	UPROPERTY() float FlinchAgain = 1.6f;
	/** Seconds two machines stand still in each other when a blow lands. */
	UPROPERTY() float HitStop = 0.07f;
	/** What of its old push a blow keeps between two machines: a plain one makes the other step back, a great one throws it. */
	UPROPERTY() float HitPush = 0.35f;
	UPROPERTY() float HeavyPush = 0.6f;

	// ---- clash
	UPROPERTY() float ClashWindow = 0.24f;
	UPROPERTY() float ClashChance = 0.35f;
	UPROPERTY() float ClashRest = 14.f;
	UPROPERTY() float ClashGap = 480.f;
	UPROPERTY() float ClashHeavy = 1.6f;
	UPROPERTY() float ClashMixed = 0.8f;
	UPROPERTY() float ClashThrust = 0.5f;
	UPROPERTY() float ClashMeeting = 1.25f;
	UPROPERTY() float ClashUneven = 0.45f;
	/** Chance that a blow caught on a fresh guard locks. */
	UPROPERTY() float CaughtChance = 0.12f;

	// ---- the struggle
	UPROPERTY() float BindTime = 0.12f;
	/** After it whoever is ahead has won; and nobody has won sooner than this. */
	UPROPERTY() float StruggleTime = 0.90f;
	UPROPERTY() float ClashLeast = 0.60f;
	/** Seconds both stand quite still as steel meets steel, and at every push. */
	UPROPERTY() float ClashStop = 0.05f;
	UPROPERTY() float TickStop = 0.017f;
	/** Of the speed they brought with them, what the two slide on with together; how fast at most; how soon it runs out by the second. */
	UPROPERTY() float SlideShare = 0.7f;
	UPROPERTY() float SlideMost = 1600.f;
	UPROPERTY() float SlideFade = 1.0f;
	/** How fast the one who is losing is driven back. */
	UPROPERTY() float SlidePush = 700.f;
	/** What coming in faster is worth on the balance. */
	UPROPERTY() float SpeedHead = 0.20f;
	/** What one press gains, what a brain gains in a second, between two equal machines. The balance runs from -1 to 1. */
	UPROPERTY() float PressGain = 0.30f;
	UPROPERTY() float MindGain = 1.30f;
	/** Closer to the middle than this at the end, nobody has won. */
	UPROPERTY() float DrawBand = 0.15f;
	UPROPERTY() float WonTime = 0.5f;
	/** The winner may move again after this, and goes off at this speed. */
	UPROPERTY() float WonHeld = 0.12f;
	UPROPERTY() float WonPace = 1500.f;
	UPROPERTY() float LostTime = 1.3f;
	UPROPERTY() float PartedTime = 0.45f;
	UPROPERTY() float LostPush = 1500.f;
	UPROPERTY() float LostDamage = 260.f;
	/** What anybody else does to a machine locked in a clash. */
	UPROPERTY() float ClashShelter = 0.35f;

	// ---- the end of a machine that cannot answer: shoved off its feet, and the weapon driven in at once
	/** From how far it closes in, and how fast. */
	UPROPERTY() float ExecuteGap = 1400.f;
	UPROPERTY() float ExecuteSpeed = 3600.f;
	/** With no more than this share of its health left a plain press is enough; above it only a great blow that would have ended it anyway. */
	UPROPERTY() float ExecuteShare = 0.35f;
	/** Seconds both stand still at the shove and as the weapon goes in; how soon after it the pilot has the machine back. */
	UPROPERTY() float ShoveStop = 0.05f;
	UPROPERTY() float ExecuteStop = 0.10f;
	/** Seconds after the weapon is torn out */
	UPROPERTY() float ExecuteFree = 1.1f;
	/** What everybody else can do to the one who strikes while his hands are full. */
	UPROPERTY() float ExecuteShelter = 0.1f;
	/** The star where the weapon goes in. */
	UPROPERTY() float StarSize = 0.34f;
	/** The stagger of the one that is shoved, drawn out so that it is wide open when the weapon comes. */
	UPROPERTY() float DoomTime = 3.0f;
	/** Seconds it sags and breaks before it blows up. */
	UPROPERTY() float SlumpTime = 1.5f;

	// ---- a quick boost out of a light blow, or out of a clash: what it costs of the store on top of the boost itself
	UPROPERTY() float CancelCost = 18.f;
	/** The same out of the kick of a light gun. */
	UPROPERTY() float KickCost = 8.f;

	// ---- how it is shown
	UPROPERTY() float ViewIn = 0.10f;
	UPROPERTY() float ViewOut = 0.25f;
	/** A clash is no cut: the eye stays behind the pilot's own shoulder. Its angle of view times this, within these limits. */
	UPROPERTY() float ViewPunch = 0.68f;
	UPROPERTY() float ViewLeast = 46.f;
	UPROPERTY() float ViewMost = 60.f;
	/** Of its distance to the point where they are locked, what is left. */
	UPROPERTY() float ViewNear = 0.90f;
	/** Degrees off the line between the two, on the side of the shoulder it looks over; and by how much it may step aside for that at most. */
	UPROPERTY() float ViewTurn = 36.f;
	UPROPERTY() float ViewStep = 18.f;
	/** Degrees it turns away from that line at most to look at the point, and how much of its height it gives up for it. */
	UPROPERTY() float ViewAside = 30.f;
	UPROPERTY() float ViewLow = 0.80f;
	/** How far towards the eye they are locked, in cm, so that the pilot's own shoulder does not hide it. */
	UPROPERTY() float PointAside = 280.f;
	/** Of the far desert behind a clash: how much of its colour goes, how much paper comes over it. */
	UPROPERTY() float WashDull = 0.28f;
	UPROPERTY() float WashVeil = 0.40f;
	/** For a guard that breaks and for a last blow: one arc without a cut, from low behind the pilot's own shoulder round to where the weapon goes in. Degrees off the line between the two. */
	UPROPERTY() float HoldFor = 1.6f;
	UPROPERTY() float HoldIn = 0.35f;
	UPROPERTY() float HoldFov = 50.f;
	UPROPERTY() float ArcFrom = 30.f;
	UPROPERTY() float ArcTo = 62.f;
	/** How near it is at its end, of what it would need to have both whole in the picture; how much the angle of view draws together with the blow. */
	UPROPERTY() float ArcNear = 0.84f;
	UPROPERTY() float ArcPunch = 0.12f;
	/** Seconds the view stays after the blow, and how long it takes to go back behind the machine. */
	UPROPERTY() float ExecuteShow = 1.0f;
	/** Its first height and its last, in cm over the middle of the two: low, and it comes up a little as it comes nearer. */
	UPROPERTY() float ArcLow = -190.f;
	UPROPERTY() float ArcHigh = -60.f;
	UPROPERTY() float ArcOut = 1.7f;
	/** The arc of a last blow ends nearly beside the two, and stands back far enough for both to be whole in the picture. */
	UPROPERTY() float EndTo = 80.f;
	UPROPERTY() float EndWide = 1.3f;
	UPROPERTY() float ViewShake = 0.35f;
};

/** What one kind of machine is like at close quarters. 1 is the middle of them all. */
USTRUCT(BlueprintType)
struct FDHDuelKind
{
	GENERATED_BODY()

	UPROPERTY() float Mass = 1.f;
	UPROPERTY() float Power = 1.f;
	/** How fast its blows run, and how fast it is itself again. */
	UPROPERTY() float Speed = 1.f;
	UPROPERTY() float Recovery = 1.f;
	/** Share of a plain blow that its guard keeps out. */
	UPROPERTY() float Block = 0.75f;
	UPROPERTY() float GuardStore = 1.f;
	UPROPERTY() float BreakResist = 1.f;
	/** Its parry window, times that of the rules. */
	UPROPERTY() float Parry = 1.f;
	UPROPERTY() float Clash = 1.f;
	/** From its middle to where its weapon meets another's, ahead and above the ground, in cm; and the room it leaves when it strikes. */
	UPROPERTY() float Ahead = 360.f;
	UPROPERTY() float High = 620.f;
	UPROPERTY() float Room = 60.f;
	/** Its longest plain blow, in cm of room between the two bodies. */
	UPROPERTY() float Reach = 260.f;

	// ---- its mind: chances from 0 to 1, seconds
	UPROPERTY() float Aggression = 0.6f;
	UPROPERTY() float Caution = 0.5f;
	UPROPERTY() float Skill = 0.25f;
	UPROPERTY() float Heavy = 0.25f;
	UPROPERTY() float Evade = 0.25f;
	UPROPERTY() float React = 0.24f;
	UPROPERTY() float RestLeast = 0.9f;
	UPROPERTY() float RestMost = 2.2f;
	/** Room within which it takes up a duel by itself, and how many bouts it stays before it wants its distance back; 0 for as long as it lasts. */
	UPROPERTY() float Seeks = 1500.f;
	UPROPERTY() int32 Stays = 0;
};

UCLASS(ClassGroup = (DragonsHeaven))
class MYPROJECT_API UDHMechDuel : public UActorComponent
{
	GENERATED_BODY()

public:
	UDHMechDuel();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	static const FDHDuelRules& Rules();
	const FDHDuelKind& Kind() const;

	/** Once a frame, when the orders are given and before anything moves. */
	void Step(float DeltaTime);

	UFUNCTION(BlueprintPure, Category = "Duel") EDHDuel GetState() const { return State; }
	/** Seconds in it, and how long it lasts. */
	UFUNCTION(BlueprintPure, Category = "Duel") float GetSince() const { return T; }
	/** What is left to hold a guard up with, 1 to 0. */
	UFUNCTION(BlueprintPure, Category = "Duel") float GetGuard() const { return Store; }
	/** Above zero from this one's side while it is winning a clash. */
	UFUNCTION(BlueprintPure, Category = "Duel") float GetBalance() const;
	UFUNCTION(BlueprintPure, Category = "Duel") ADHMech* GetFoe() const { return Foe.Get(); }
	/** One line for the test bench. */
	UFUNCTION(BlueprintPure, Category = "Duel") FString Say() const;
	/** For tests: does this by itself for so many seconds: strike, heavy, guard, parry (at the next blow), mash; stop. */
	UFUNCTION(BlueprintCallable, Category = "Duel") void Bid(FName What, float Seconds);
	/** For tests: what has happened to this machine so far, by name. */
	UFUNCTION(BlueprintPure, Category = "Duel") int32 CountOf(FName What) const { return Tally.FindRef(What); }
	/** For tests: stands and faces its enemy, does nothing of its own accord. */
	UPROPERTY(BlueprintReadWrite, Category = "Duel") bool bPuppet = false;

	bool IsNear() const { return Foe.IsValid(); }
	/** Room between the two bodies. */
	float Gap() const;
	/** The speed of the step into a blow, so that it ends an arm before the other machine instead of short of it or inside it. */
	float Stride(float Speed, float Seconds) const;
	bool MayStrike() const { return State == EDHDuel::Free || State == EDHDuel::Guard; }
	/** Neither walks nor shoots. */
	bool IsHelpless() const;
	/** Cannot answer just now. */
	bool IsOpen() const;
	bool IsGuarding() const { return State == EDHDuel::Guard; }
	bool IsJudged() const { return bJudged; }
	bool MayBoost() const { return !(IsNear() && IsGuarding()) && State != EDHDuel::Broken && !IsHelpless(); }
	float Pace() const;
	float TurnShare() const;
	/** Where its weapon is held fast in a clash, and how firmly, 0 to 1. */
	bool LockedAt(FVector& At, float& Much) const;
	/** What part of a shot or a blast is felt. */
	float Shelter(const FVector& Way) const;
	/** Where the machine is taken by the duel itself, whatever its legs would like. */
	bool Drives(FVector& Velocity) const;
	/** The way a blow goes: at the enemy, if one is near enough to where it is aimed. */
	FVector Front() const;
	/** Added to the body: ahead, up, and the turn. */
	void Carry(FVector& Offset, FRotator& Turn) const;

	/** A blow of this machine reaches another one at this point. Does all that follows from it. */
	EDHMeet Land(UDHMechMelee* With, const FDHBlow& Blow, ADHMech* On, const FVector& At);

	/** For tests: by how many cm the last blow came past the other hull. */
	float Past = 0.f;

	/** What a brain has decided to do with its hands; read by the weapons. */
	struct FWish
	{
		int32 Blows = 0;
		bool bHeavy = false;
		float Hold = 0.6f;
	};
	FWish Wish;
	/** The brain at close quarters. True if it leads the machine this frame. */
	bool Think(AActor* Enemy, float DeltaTime, FDHMechOrder& O);

	/** What stands in the way of a quick boost: -1 nothing may cut this short, -2 not yet, else what it costs on top, which is taken at once if it goes. */
	float Cancel(bool bGo);
	/** It is the last blow: the view stays on it for a while. */
	void Finishing() { Note(TEXT("finish")); Behold(1.f); }
	/** Ends the enemy before it if that can be done now. Charge below zero: a plain press. */
	bool Execute(float Charge);
	bool MayExecute(float Charge = -1.f) const;
	const FDHExecution* GetEnding() const { return Ending.Get(); }
	/** Closing in for the last blow on its thrusters. */
	bool IsRushing() const;
	/** The view of a clash over the ordinary one. */
	void View(float DeltaTime, FMinimalViewInfo& Out);
	void Draw(UCanvas* Canvas, float Scale) const;
	/** 0 to 1: how much of the ordinary panel is hidden behind the clash. */
	float Hides() const { return ViewShare; }
	/** The pilot at the screen ends another machine: from the first picture on nothing else is drawn over it. */
	static bool IsCinema(const UWorld* World);

	/** Which of its weapons its stances belong to. */
	UPROPERTY(Transient) TObjectPtr<UDHMechMelee> Hands;

private:
	friend struct FDHClash;
	friend struct FDHExecution;
	friend class ADHMech;
	friend class ADHCastellan;
	friend class UDHMechFists;
	friend class UDHMechSword;
	void Enter(EDHDuel New, float Seconds);
	void Seek();
	void Guarding(float DeltaTime, bool bKey);
	void TryClash(float DeltaTime);
	bool LocksWith(UDHMechDuel* Other, const FDHBlow& Mine, const FDHBlow* Theirs, float Chance);
	bool NowOf(FDHBlow& Out, UDHMechMelee** By = nullptr) const;
	bool Faces(const FVector& Way) const;
	void Note(FName What) { ++Tally.FindOrAdd(What); }
	/** Sound of the first name, or the second while there is no such sound yet. */
	void Sound(const TCHAR* Name, const TCHAR* Else, const FVector& At, float Volume = 1.f, float Pitch = 1.f) const;
	void Sparks(const FVector& At, const FVector& Way, float Size) const;
	void Effect(const TCHAR* Name, const FVector& At, const FVector& Way, float Size) const;
	/** The view stays on the two of them for a while: a guard has broken, or this is the last blow. */
	void Behold(float Far);

	UPROPERTY(Transient) TObjectPtr<ADHMech> Mech;
	mutable int32 KindSerial = -1;
	mutable FDHDuelKind Mine;
	TWeakObjectPtr<ADHMech> Foe;
	EDHDuel State = EDHDuel::Free;
	float T = 0.f, Length = 0.f, Store = 1.f, SinceHeld = 10.f, SincePress = 10.f, SinceFlinch = 10.f, SinceClash = 100.f, SinceSeek = 1.f;
	float WindowLeft = 0.f, AnswerLeft = 0.f, NoGuardLeft = 0.f, Clock = 0.f;
	bool bKeyWas = false, bJudged = false;
	int32 Tried = -1;
	FVector Shove = FVector::ZeroVector;
	TMap<FName, int32> Tally;

	// ---- the clash it is in
	TSharedPtr<FDHClash> Lock;
	/** The last blow, given or taken; and to which side it is thrown. */
	TSharedPtr<FDHExecution> Ending;
	float Tilt = 0.f;
	void Wash(FMinimalViewInfo& Out, float Much);
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Washing;
	bool bNoWash = false;
	float ViewShare = 0.f;
	/** Both from the middle of the machine, so that the view goes with it. */
	FVector SeenAt = FVector::ZeroVector, SeenEye = FVector::ZeroVector;
	/** Who the longer look is at: he may fall while it lasts. */
	TWeakObjectPtr<ADHMech> HoldOn;
	float SeenFov = 50.f, HoldLeft = 0.f, HoldSide = 1.f, HoldShare = 0.f, HoldRound = 0.f, ArcNow = 0.f, ArcTurn = 30.f, ViewBack = 0.25f;
	/** Where the pilot would like to go while the machine is locked. */
	FVector Steer = FVector::ZeroVector;

	// ---- the mind
	enum class EReply : uint8 { None, Parry, Guard, Dodge, Take };
	EReply Reply = EReply::None;
	/** A mind that only means to block must not parry by accident as its arms come up. */
	bool bReads = false;
	int32 ReplyTo = -1, SameWay = 0, Bouts = 0;
	EDHBlowWay LastWay = EDHBlowWay::Right;
	float ReplyIn = 0.f, MindRest = 0.6f, HoldGuard = 0.f, Away = 0.f, Round = 1.f, RoundLeft = 0.f, Pressed = 0.f;
	bool bGoing = false;

	// ---- a test's wish
	FName Bidden;
	float BidLeft = 0.f;
};
