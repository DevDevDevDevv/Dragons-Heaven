#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DHCombatComponent.h"
#include "DHCombatTypes.h"
#include "DHMoveSet.h"
#include "DHFightComponent.generated.h"

class ACharacter;
class UDHPhysiqueComponent;
class UDHVitalsComponent;

UENUM(BlueprintType)
enum class EDHFightInput : uint8
{
	None,
	Light,
	Heavy,
	Dodge,
	/** Takes hold of whoever stands before her. */
	Grab
};

/** What the animation has to show of the fight, read by it once a frame. */
struct FDHFightPose
{
	/** The move being played and the one it took over from. */
	const FDHMove* Move[2] = {nullptr, nullptr};
	float Time[2] = {0.f, 0.f};
	/** How much of the clip's travel the body really makes: its feet are redrawn to match. */
	float Step[2] = {1.f, 1.f};
	bool bFeet[2] = {false, false};
	/** 0 shows the earlier move, 1 the present one; Weight is how much of either shows over ordinary standing and walking. */
	float Cross = 1.f;
	float Weight = 0.f;
	/** In the fighting stance, and with the guard up. */
	float Guard = 0.f;
	float Block = 0.f;
	/** Faces one way while stepping another. */
	bool bStrafe = false;
	/** The limb that strikes (0 left hand, 1 right hand, 2 left foot, 3 right foot) may not pass Stop cm ahead of the body: that is where the other stands. */
	int32 Limb = INDEX_NONE;
	float Stop = 0.f;
	float StopWeight = 0.f;
};

DECLARE_MULTICAST_DELEGATE_OneParam(FDHMissed, FName /*Move*/);

/**
 * Fighting on foot, for the player and for enemies alike: plays the moves of a move set, carries the body by each clip's own
 * travel, lands blows on the frame the fist arrives, and answers blows with a flinch, a stagger, a fall. Whoever drives the
 * body, a player's keys or an enemy's brain, says only what it wants: Press, SetBlock, SetIntent, SetTarget.
 */
UCLASS(ClassGroup = (DragonsHeaven), meta = (BlueprintSpawnableComponent))
class MYPROJECT_API UDHFightComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UDHFightComponent();
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** Left empty, the set named by the body's animation is used. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") TObjectPtr<UDHMoveSet> Moves;
	/** Ground speed while holding an enemy in view, and with the guard up, in cm per second. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float LockSpeed = 190.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float AimSpeed = 150.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float BlockSpeed = 105.f;
	/** Degrees per second the body turns onto its target while winding up. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float TurnRate = 900.f;
	/** Seconds the fighting stance is kept after the last blow. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float FightMemory = 4.f;
	/** Half the depth of a body, in cm: a fist stops this far short of the middle of whoever it hits. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float BodyRadius = 15.f;
	/** Without a lock, a blow goes for the nearest enemy within this many cm of where it is aimed. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float SoftRange = 300.f;
	/** Nobody held in view: somebody who is after her counts as meant from as far as this, and she runs in on him as if he were. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float MeantRange = 500.f;
	/** For a player with an enemy held in view: a blow that would fall short is run in from as far as RushRange, at RushSpeed; the step of a
	 *  blow may be AimStep cm longer than drawn, it is drawn in by up to AimPull cm/s after someone who gives ground, and it lands this
	 *  much further round the fist or the weapon, in cm. A gunman runs to his next cover at 470: slower than she sprints, or she never gets to him. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float RushRange = 520.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float RushSpeed = 680.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float AimStep = 52.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float AimPull = 220.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float AimRadius = 16.f;
	/** What a blow with a weapon in her hands does, against one drawn for everybody: for a player only. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float ArmedDamage = 2.5f;
	/** And what a player's bare hands do, against what is written for a blow: ordinary men fall to six or seven of them, not to ten. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float HandDamage = 1.35f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float ArmedStagger = 1.35f;
	/** Seconds a press is remembered when it comes too early. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float BufferTime = 0.32f;
	/** What a raised guard lets through of a blow's damage and of its stagger. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float BlockDamage = 0.15f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float BlockStagger = 0.35f;
	/** A guard raised no longer than this before a blow arrives does not stop it but beats it aside: no harm, and whoever struck stands
	 *  open for OpenTime, when a blow on them does OpenDamage times its harm. Raising it again and again only shortens the time. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float ParryWindow = 0.24f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float OpenTime = 1.25f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float OpenDamage = 1.6f;
	/** How often someone not driven by a player, whose guard is up, beats a blow aside instead of taking it on the guard. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float ParryChance = 0.07f;
	/** Seconds on the ground between falling and getting up. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float LieTime = 0.45f;
	/** Someone not driven by a player who goes down with this share of their health or less lies beaten for BeatenTime seconds, and
	 *  a heavy blow from where the weapon reaches them then finishes them, if the weapon in hand has a move for it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float FinishBelow = 0.45f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float BeatenTime = 3.2f;
	/** How much longer than drawn the step into a finishing blow may be, and how much of it may be taken backward instead. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float FinishStep = 2.2f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float FinishBack = 1.5f;

	/** Somebody not driven by a player whose blow met nobody stands there open for this long, and a blow then staggers him so much more. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float RecoverTime = 0.45f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float RecoverStagger = 1.35f;
	/** How often a blow that is only felt makes him give up the one he is winding up for; veterans half as often, elites and heavies never. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fight") float BalkChance = 0.6f;

	/** A blow of his has met nobody. */
	FDHMissed OnMissed;
	/** Has struck at nothing and has not caught himself yet. */
	UFUNCTION(BlueprintPure, Category = "Fight") bool IsRecovering() const { return Tired > 0.f; }
	/** A blow of his is on its way and has not come to where it can land. */
	UFUNCTION(BlueprintPure, Category = "Fight") bool IsWinding() const;
	/** Seconds until the blow he has begun can land; below 0 when there is none. */
	float LandsIn() const;
	/** Begins a blow and takes it back before it can land. */
	bool Feint();
	/** Gives up the blow he is winding up for. */
	bool Balk();

	UFUNCTION(BlueprintCallable, Category = "Fight") void Press(EDHFightInput Input);
	UFUNCTION(BlueprintCallable, Category = "Fight") void SetBlock(bool bHeld);
	/** Where the legs want to go, in the world; zero for nowhere. */
	UFUNCTION(BlueprintCallable, Category = "Fight") void SetIntent(const FVector& Direction, bool bHurry = false) { Intent = Direction.GetSafeNormal2D(); bSprint = bHurry; }
	/** The blow under way, by the name its move has, or none. */
	UFUNCTION(BlueprintPure, Category = "Fight") FName GetBlow() const;
	/** Whoever it is meant for: the picture brings her hand to him (Agent 6). */
	const AActor* GetAim() const { return Aim.Get(); }
	/** The enemy held in view, or none. */
	UFUNCTION(BlueprintCallable, Category = "Fight") void SetTarget(AActor* Enemy) { Target = Enemy; }
	/** Starts a blow by name at once, aimed at someone: for an enemy's brain and for the test bench. */
	UFUNCTION(BlueprintCallable, Category = "Fight") bool Attack(FName Move, AActor* At = nullptr);
	/** Which weapon's moves are used: the letters those moves carry before their name, or none for bare hands. */
	UFUNCTION(BlueprintCallable, Category = "Fight") void SetStyle(FName Prefix) { Style = Prefix; }
	UFUNCTION(BlueprintPure, Category = "Fight") FName GetStyle() const { return Style; }
	/** Sighting along a gun: she stands in the stance, steps without turning from where she aims, and turns to face that way. */
	void SetAim(bool bOn, const FVector& Way = FVector::ZeroVector) { bSight = bOn; SightWay = Way.GetSafeNormal2D(); }
	/** Someone lying beaten within reach, whom a heavy blow would finish; or none. */
	UFUNCTION(BlueprintPure, Category = "Fight") AActor* Beaten() const;

	/** The speed the legs may use now, given what the owner asked for. */
	float LimitSpeed(float Wanted) const;
	/** False while a move holds the feet where its clip puts them. */
	bool CanStep() const;
	bool IsStrafing() const { return Pose.bStrafe; }
	/** Running in on whoever is held in view, to strike as soon as they are within reach. */
	UFUNCTION(BlueprintPure, Category = "Fight") bool IsRushing() const { return RushFor != EDHFightInput::None; }
	bool IsSafe() const;
	/** A blow landing now would be beaten aside. */
	UFUNCTION(BlueprintPure, Category = "Fight") bool IsParrying() const;
	/** Thrown open by a parry: the next blow on them is the one to land. */
	UFUNCTION(BlueprintPure, Category = "Fight") bool IsOpen() const { return OpenLeft > 0.f; }
	/** Seconds since this one last beat a blow aside, and how many times so far. */
	UFUNCTION(BlueprintPure, Category = "Fight") float SinceParry() const { return ParriedAgo; }
	UFUNCTION(BlueprintPure, Category = "Fight") int32 GetParries() const { return Parries; }
	/** In a fight, or minded for one: the stance is up, the guard is raised, or a blow is being thrown. */
	bool IsFighting() const { return Heat > 0.f || bBlock; }
	/** On the ground after a fall, and not yet getting up. */
	bool IsLying() const;
	/** Keeps someone who lies on the ground, or is on the way there, down for this long from now. */
	void Pin(float Seconds);
	const FDHFightPose& GetPose() const { return Pose; }
	const UDHMoveSet* GetMoves() const { return Set; }

protected:
	virtual void BeginPlay() override;

	UFUNCTION() void Changed(EDHCombatState State, EDHCombatState Before);
	UFUNCTION() void Felt(const FDHHit& Hit, EDHReaction Reaction);

private:
	enum class ERole : uint8 { None, Attack, Dodge, React, Fall, Rise };
	struct FSlot
	{
		const FDHMove* Move = nullptr;
		float Time = 0.f, Step = 1.f;
		ERole Role = ERole::None;
		bool bHold = false, bFeet = false;
	};

	bool Start(FName Name, ERole Role, float Blend, float Step = 1.f, bool bHold = false, bool bFeet = true);
	void Finish(float Blend);
	void Cut();
	const FDHMove* Find(FName Name) const { return Set ? Set->Find(Name, Style) : nullptr; }
	bool Blow(FName Name, AActor* At);
	/** Someone a player holds in view: blows go after them. */
	bool Homes(const AActor* At) const;
	/** Whom the next blow is for, chosen once for each press: the one held in view; else the one she is at, while he stands within reach and the
	 *  stick does not say another; else the best one the way the stick points, or the camera looks when it is at rest. Remembered as Soft. */
	AActor* Meant(AActor* Who);
	/** The one held in view, or else the one the last press was for. */
	AActor* Goal() const;
	/** Out of a blow already under way: he is out of its reach, so she leaves it and runs in on him. */
	bool RunOn(EDHFightInput Input);
	/** How far off someone may stand for this blow to arrive, middle to middle, cm. */
	float Covers(const FDHMove& Move, float Longer) const;
	/** Starts to run in when the blow asked for would fall short. */
	bool Rush(EDHFightInput Input, FName Name);
	/** A frame of it; Held is set to the blow when it is over. */
	void Rushing(float DeltaTime);
	bool Execute(AActor* Who);
	void Slay(const FDHMove& Move, AActor* Who);
	bool Dodge();
	bool Topple(const FDHHit& Hit);
	void Strike(const FDHMove& Move, float Old, float New);
	void Guarding(FDHHit& Hit);
	bool WouldBlock(const FDHHit& Hit) const;
	/** Beats a blow aside: the sparks and the sound of it, the sweep of the arms, and the other one thrown open. */
	void Parry(const FDHHit& Hit, UDHFightComponent* Theirs, bool bHeavy);
	void Freeze(float Seconds);
	AActor* Nearest(const FVector& Aim) const;
	FName Side(const TCHAR* Prefix, const FVector& Way) const;
	/** The way a body gives to a blow: the one drawn for that blow if it came from the front, or away from where it came. */
	FName Give(const TCHAR* Prefix, const FDHHit& Hit) const;
	/** Which light blow opens: straight ahead, or slipping to one side or giving ground while an enemy is held in view. */
	FName Opening() const;
	/** The blow that suits how far off they stand, and that was not among the last ones; Plain is the one the chain was drawn for. */
	FName Pick(bool bHeavy, FName Plain) const;
	/** Somebody near by is winding up for a blow at her. */
	bool IsThreatened() const;
	bool TakeHold(AActor* At);
	/** The heavy key with momentum to spend and somebody open for it: an end made of him (DHMomentum). */
	bool MakeEnd(AActor* At, bool bRan = false);
	/** Down on one knee over somebody who lies there and is not beaten yet: one blow for each time he falls, then he may get up. */
	bool FollowDown(bool bHeavy);
	/** This one has had his. */
	bool bFollowed = false;
	/** Until when he is kept on the ground, in the world's time. */
	double PinnedUntil = -1.0;
	/** Everyone a blow could land on, looked up once when it begins. */
	void Gather();
	/** What is heard, seen and felt when a blow lands. */
	void Land(const FDHMove& Move, const FDHHit& Hit, AActor* Other, bool bBlocked);
	bool Resolve();

	UPROPERTY(Transient) TObjectPtr<ACharacter> Body;
	UPROPERTY(Transient) TObjectPtr<UDHCombatComponent> Combat;
	UPROPERTY(Transient) TObjectPtr<UDHVitalsComponent> Vitals;
	UPROPERTY(Transient) TObjectPtr<UDHPhysiqueComponent> Physique;
	UPROPERTY(Transient) TObjectPtr<const UDHMoveSet> Set;
	UPROPERTY(Transient) TArray<TObjectPtr<AActor>> Touched;
	TArray<TWeakObjectPtr<APawn>> Around;

	/** The last blows, the newest first, and how many of them were one chain. */
	TArray<FName, TInlineAllocator<6>> Lately;
	int32 Chain = 0;
	FDHFightPose Pose;
	FSlot Now, Was;
	float CrossRate = 12.f, FadeRate = 6.f;
	bool bFading = false;

	TWeakObjectPtr<AActor> Target, Aim, Victim, Soft;
	FName Style;
	FVector Intent = FVector::ZeroVector, AimWay = FVector::ZeroVector;
	bool bSprint = false, bBlock = false, bSight = false;
	EDHFightInput RushFor = EDHFightInput::None;
	/** Seconds into it, how near she has to come, and where she was a moment ago against the one she runs at. */
	float RushTime = 0.f, RushGap = 0.f, RushWas = 0.f, RushStuck = 0.f;
	/** Whom this one is run at when it is not the one held in view: somebody a finisher waits for. */
	TWeakObjectPtr<AActor> RushAt;
	FVector SightWay = FVector::ZeroVector;
	EDHFightInput Held = EDHFightInput::None;
	float HeldFor = 0.f;
	/** Since the guard was raised, how long a parry lasts this time, and since the last one that worked. */
	float RaisedFor = 100.f, Window = 0.f, ParriedAgo = 100.f, OpenLeft = 0.f;
	int32 Parries = 0;
	float Heat = 0.f, RiseAt = 0.f;
	/** Left of standing open after a miss; and the second of the present clip at which a feint is taken back, or none. */
	float Tired = 0.f, TakeBack = 0.f;
	double ThawAt = 0.0;
	/** Has come to rest where the fall left them. */
	bool bLaid = false;
	FTimerHandle Thaw;
};
