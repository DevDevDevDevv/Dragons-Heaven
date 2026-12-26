// A war machine on legs. What it wants to do comes in as one set of orders, from a player's keys or from a brain, and everything
// after that is the same for both: the drive (march, boost, dodge, jump, hover, land), energy and heat, the walking legs, the
// weapons, the camera. Each of the four machines is a child of this class with its own numbers, weapons and upper body.

#pragma once

#include "CoreMinimal.h"
#include "DHGaitComponent.h"
#include "DHSpeedSense.h"
#include "GameFramework/Character.h"
#include "DHMech.generated.h"

class ADHDragonsFire;
class AHUD;
class UCameraComponent;
class UCanvas;
class UDHHealthComponent;
class UDHMechBrain;
class UDHMechDuel;
class UDHMechMelee;
class UDHMechWeapon;
class UDHVehicleAnimInstance;
class UMaterialInstanceDynamic;
class UNiagaraComponent;
class UStaticMeshComponent;
class USpringArmComponent;

/** What the pilot or the brain asks of the machine this frame. */
USTRUCT(BlueprintType)
struct FDHMechOrder
{
	GENERATED_BODY()

	/** The way to go over the ground, in the world; length 1 is full stick. */
	UPROPERTY(BlueprintReadWrite, Category = "Mech") FVector Move = FVector::ZeroVector;
	UPROPERTY(BlueprintReadWrite, Category = "Mech") bool bBoost = false;
	/** Pressed this frame. */
	UPROPERTY(BlueprintReadWrite, Category = "Mech") bool bDodge = false;
	UPROPERTY(BlueprintReadWrite, Category = "Mech") bool bJump = false;
	UPROPERTY(BlueprintReadWrite, Category = "Mech") bool bHover = false;
	/** Triggers held: main gun, second weapon, missiles, melee or special. */
	UPROPERTY(BlueprintReadWrite, Category = "Mech") bool bMain = false;
	UPROPERTY(BlueprintReadWrite, Category = "Mech") bool bSecond = false;
	UPROPERTY(BlueprintReadWrite, Category = "Mech") bool bMissiles = false;
	UPROPERTY(BlueprintReadWrite, Category = "Mech") bool bMelee = false;
	/** Held: shield and blade before the body, for a machine that has them. */
	UPROPERTY(BlueprintReadWrite, Category = "Mech") bool bGuard = false;
	/** Pressed this frame: begins Dragon's Fire, or breaks it off while it charges. */
	UPROPERTY(BlueprintReadWrite, Category = "Mech") bool bDragon = false;
};

/** A nozzle: the bone it sits on and the way it blows, in the mesh's axes at rest. */
USTRUCT(BlueprintType)
struct FDHJetDef
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Jet") FName Bone;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Jet") FVector Way = FVector(-1, 0, 0);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Jet") float Size = 60.f;
	/** Place beside the bone, in the mesh's axes at rest. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Jet") FVector Beside = FVector::ZeroVector;
	/** Smokes a little even when it does not burn. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Jet") bool bIdles = false;
};

enum class EDHMechWeaponSlot : uint8 { Main, Second, Missiles, Melee };

UCLASS(Abstract, Blueprintable)
class MYPROJECT_API ADHMech : public ACharacter
{
	GENERATED_BODY()

public:
	ADHMech();
	virtual void Tick(float DeltaTime) override;
	virtual float TakeDamage(float Damage, const FDamageEvent& Event, AController* By, AActor* Causer) override;
	virtual void Landed(const FHitResult& Hit) override;
	/** What it must not stand on: a speeder that slid under its feet, somebody it came down on. */
	virtual void BaseChange() override;
	virtual void PossessedBy(AController* NewController) override;
	virtual void UnPossessed() override;
	virtual void CalcCamera(float DeltaTime, FMinimalViewInfo& OutResult) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mech") TObjectPtr<UDHGaitComponent> Gait;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mech") TObjectPtr<UDHHealthComponent> Health;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mech") TObjectPtr<UDHMechBrain> Brain;
	/** What happens when another machine is within arm's length: guard, parry, clash. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mech") TObjectPtr<UDHMechDuel> Duel;
	/** What it strikes with at close quarters, if none of its four weapons does that. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mech") TObjectPtr<UDHMechMelee> Close;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mech") TObjectPtr<USpringArmComponent> Arm;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mech") TObjectPtr<UCameraComponent> Camera;
	/** By slot: main, second, missiles, melee. A slot may be empty. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mech") TArray<TObjectPtr<UDHMechWeapon>> Weapons;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech") FText DisplayName;
	/** 0 is the player's side, 1 the Empire's, as with people. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech") uint8 Team = 0;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech") bool bAIEnabled = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech") float BoardDistance = 750.f;

	// ---- the drive, in cm and seconds
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Drive") float MarchSpeed = 900.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Drive") float MarchAccel = 1400.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Drive") float Brake = 1700.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Drive") float BoostSpeed = 3200.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Drive") float BoostAccel = 5200.f;
	/** Speed given at once when the boosters light. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Drive") float BoostKick = 700.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Drive") float DodgeSpeed = 5200.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Drive") float DodgeTime = 0.26f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Drive") float DodgeRest = 0.45f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Drive") float JumpSpeed = 1900.f;
	/** Seconds the legs bend before it leaves the ground. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Drive") float JumpWind = 0.16f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Drive") float ClimbSpeed = 1500.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Drive") float HoverThrust = 4200.f;
	/** The burners push off the ground: above this height, in cm, they hold it but lift it no further. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Drive") float HoverCeiling = 3000.f;
	/** Share of its ground acceleration it keeps in the air. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Drive") float AirGrip = 0.45f;
	/** Fastest turn of the hips in degrees per second, and how quickly that turn builds up. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Drive") float TurnRate = 130.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Drive") float TurnAccel = 620.f;
	/** Degrees per second the upper body and the guns follow the aim. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Drive") float AimRate = 190.f;
	/** How far the upper body turns on the hips. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Drive") float TwistLimit = 75.f;
	// How that speed is come by. Thrust is there at once, builds up over a moment and runs out towards the top; what is there already is carried
	// on; sideways the feet hold as much as the machine's weight allows. All of it is set in Data/feel.json.
	/** Seconds until legs or burners give all they have. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Momentum") float Spool = 0.18f;
	/** Boosting: how much more than BoostAccel it gives from low speed, how late it runs out, and what is left of it at the very top. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Momentum") float BoostPunch = 1.3f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Momentum") float BoostTaper = 2.2f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Momentum") float BoostLast = 0.12f;
	/** Seconds over which the kick of the boosters is given. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Momentum") float KickTime = 0.09f;
	/** Faster than it is driven it runs on: what the air takes a second, as a share, and what the feet take, in cm/s2. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Momentum") float CoastDrag = 1.1f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Momentum") float CoastBrake = 700.f;
	/** Braking on its feet from full speed, in cm/s2 (Brake is the one for walking), and how long the feet take to bite. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Momentum") float BoostBrake = 4200.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Momentum") float BiteTime = 0.12f;
	/** Sideways: how quickly it is stopped, and the most the feet hold, walking and at speed, in cm/s2; what part of it turns into speed along the new way. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Momentum") float GripRate = 7.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Momentum") float Grip = 4500.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Momentum") float GripFast = 6500.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Momentum") float GripKeeps = 0.4f;
	/** What part of its weight pulls it down a slope or holds it back on the way up. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Momentum") float SlopeShare = 0.22f;
	/** How much faster the hips turn on burning boosters or in the air. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Momentum") float TurnFast = 1.35f;
	/** How the view answers to all this. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Camera") FDHSpeedLook SpeedLook;

	// What it does just now, from its real motion and never from a key: for whoever draws, lights or sounds it.
	/** Speed over the ground as a share of BoostSpeed: more than 1 in a dodge. */
	UPROPERTY(BlueprintReadOnly, Category = "Mech|Motion") float SpeedShare = 0.f;
	/** What the burners give: 0 to 1.7. Highest while they fling it forward, less once it only has to be kept fast, a glow while it runs on. */
	UPROPERTY(BlueprintReadOnly, Category = "Mech|Motion") float Thrust = 0.f;
	/** How hard it brakes on its feet, how much of its motion goes sideways, and whether it is driven against its motion: 0 to 1. */
	UPROPERTY(BlueprintReadOnly, Category = "Mech|Motion") float Braking = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Mech|Motion") float Skid = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Mech|Motion") float Turnabout = 0.f;

	/** 1 is a heavy machine: how hard it lands, and how long it stays down in its knees. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Drive") float Heft = 1.f;
	/** What it takes to shake it: 2 needs twice the blow. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Drive") float Footing = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Power") float MaxEnergy = 100.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Power") float EnergyRegen = 34.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Power") float BoostCost = 6.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Power") float HoverCost = 10.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Power") float DodgeCost = 9.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Power") float JumpCost = 2.5f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Power") float Cooling = 11.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Power") TArray<FDHJetDef> JetDefs;

	// ---- the camera
	/** The view stands over one shoulder: Y is how far to the side, and has to clear the machine's own width, so that it never
	 *  stands between the pilot and what they aim at. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Camera") float ArmLength = 1450.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Camera") FVector ArmOffset = FVector(0, 580.f, 320.f);
	/** Sighting closely (held): how much narrower the view becomes, and how much slower it turns. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Camera") float ZoomView = 0.56f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Camera") float ZoomLook = 0.45f;
	/** With an enemy under the sight the view turns this much slower. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Camera") float SteadyLook = 0.55f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Camera") float FieldOfView = 78.f;

	/** How far it can hold an enemy in its sights, in cm, and how far from the middle of the view, in degrees. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Sensors") float LockRange = 32000.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Sensors") float LockAngle = 11.f;
	/** Seconds in view until missiles will follow it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Sensors") float LockTime = 0.7f;

	/** Where Dragon's Fire sits when it is carried: the bone that bears it and the place of its saddle, in the mesh at rest. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Dragon") FName DragonBone;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Dragon") FVector DragonAt = FVector(0, 0, 700);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Mech|Dragon") float DragonScale = 1.f;

	/** Coming down from the sky on its own burners, to be handed over. It lands, and then waits like any other empty machine. */
	UPROPERTY(BlueprintReadWrite, Category = "Mech") bool bArriving = false;

	/** Set each frame by whoever drives. */
	UPROPERTY(BlueprintReadWrite, Category = "Mech") FDHMechOrder Order;
	UPROPERTY(BlueprintReadWrite, Category = "Mech") FVector AimPoint = FVector::ZeroVector;

	UFUNCTION(BlueprintCallable, Category = "Mech") void Board(APlayerController* Player);
	UFUNCTION(BlueprintCallable, Category = "Mech") void Leave();
	/** Hangs Dragon's Fire on the machine, or takes it off again. */
	UFUNCTION(BlueprintCallable, Category = "Mech") ADHDragonsFire* CarryDragon(bool bCarry);
	UFUNCTION(BlueprintPure, Category = "Mech") ADHDragonsFire* GetDragon() const { return Dragon; }
	UFUNCTION(BlueprintPure, Category = "Mech") bool IsWrecked() const { return bWrecked; }
	/** Whatever destroys it now does so slowly: it is run through along Way, sags to that side, loses plates, and only then blows up. No way takes it back. */
	void Fell(const FVector& Way, float Side);
	bool IsFelled() const { return bFelled; }
	/** Whether the player is near enough to see this thing go, and has it in the picture. */
	static bool IsWatched(const AActor* What);
	UFUNCTION(BlueprintPure, Category = "Mech") bool IsBoosting() const { return bBoosting; }
	UFUNCTION(BlueprintPure, Category = "Mech") float GetEnergy() const { return Energy / FMath::Max(MaxEnergy, 1.f); }
	/** How far the upper body is turned on the hips, in degrees. */
	float GetTwist() const { return Twist; }
	UFUNCTION(BlueprintPure, Category = "Mech") float GetHeat() const { return Heat; }
	UFUNCTION(BlueprintPure, Category = "Mech") bool IsOverheated() const { return bOverheated; }
	UFUNCTION(BlueprintPure, Category = "Mech") AActor* GetLock() const { return Lock.Get(); }
	UFUNCTION(BlueprintPure, Category = "Mech") bool IsLocked() const { return Lock.IsValid() && LockFor >= LockTime; }
	void SetLock(AActor* Who, bool bAtOnce);
	UFUNCTION(BlueprintCallable, Category = "Mech") void Refill();

	// ---- for the weapons
	UDHVehicleAnimInstance* Anim() const;
	/** Where a bone's own point is now, and the way something that pointed Way at rest points now. */
	FVector PlaceOf(FName Bone, const FVector& Beside = FVector::ZeroVector) const;
	FVector WayOf(FName Bone, const FVector& Way) const;
	void AddHeat(float Amount);
	/** Takes energy, and for a moment none comes back. */
	bool IsDodging() const { return DodgeLeft > 0.f; }
	/** A gun has gone off: a light one's kick can be boosted out of, a heavy one is stood through. */
	void Kicked(float Speed, float Heavy)
	{
		SinceKick = Speed >= 40.f && Heavy < 0.45f ? 0.f : SinceKick;
		Braced = Heavy >= 0.45f ? FMath::Max(Braced, 0.45f) : Braced;
	}
	void Drain(float Amount) { Energy = FMath::Max(Energy - Amount, 0.f); Drained = 0.35f; }
	/** Something has gone by close on that side at speed: the view gives way by a hair. */
	void Passed(float Side, float Strength) { Ride.Nudge(Side, Strength); }
	/** Awake, on its feet and with its hands free. */
	bool IsAble() const;
	/** The kick of a shot: back along Way with this speed, in cm/s, and a heavy one is felt by the camera. */
	void Recoil(const FVector& Way, float Speed, float Heavy);
	/** Stands still and holds on for this long. */
	void Plant(float Seconds) { Planted = FMath::Max(Planted, Seconds); }
	bool IsPlanted() const { return Planted > 0.f; }
	/** Thrown forward by a blow of its own. */
	void Lunge(const FVector& Way, float Speed, float Seconds);
	/** The camera steps back this many times its distance and comes back after so many seconds: for things too large to see from close by. */
	void Behold(float Times, float Seconds, const FVector& What);
	/** Turned by the sensors: enemies are shown through hills until this runs out. */
	UPROPERTY(BlueprintReadOnly, Category = "Mech|Sensors") float Seeing = 0.f;
	/** All enemies of this machine within reach. */
	TArray<AActor*> Foes(float Reach) const { return FoesOf(this, Team, Reach); }
	static TArray<AActor*> FoesOf(const AActor* Me, uint8 Team, float Reach);
	/** A shot of the player's from here to there that passes through the body of an enemy machine, or grazes it: a machine is mostly
	 *  struts and air, and a shell between two of them would be a miss nobody understands. */
	bool Strikes(const FVector& From, const FVector& To, float Near, struct FHitResult& Hit) const;
	/** True if this pawn is a war machine itself, or stands nearer to an empty one than to Other: then no other machine may take it aboard. */
	static bool Claims(const APawn* Who, const FVector& Other);
	static bool IsStanding(const AActor* Who);
	static uint8 TeamOf(const AActor* Who);
	static FVector MiddleOf(const AActor* Who);

protected:
	friend class UDHMechDuel;
	friend struct FDHClash;
	friend struct FDHExecution;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	/** Turns the upper body, the guns and whatever else moves on this machine. The legs are done. */
	virtual void Pose(UDHVehicleAnimInstance* A, float DeltaTime) {}
	/** Adds to how the body is carried: Lean and Drop have the shared part. */
	virtual void Carry(FVector& Offset, FRotator& Turn, float DeltaTime) {}
	/** Whether a weapon may be used just now. */
	virtual bool Allows(EDHMechWeaponSlot Slot) const { return true; }
	/** What part of a blow gets through to the armour. Way is the way it goes, in the world. */
	virtual float Ward(float Damage, const FVector& Way) { return 1.f; }
	/** How fast it may walk just now, 1 as always. */
	virtual float Pace() const { return 1.f; }
	/** Keys only this machine has. */
	virtual FText Hint() const { return FText::GetEmpty(); }
	template <class T> T* Arms(const TCHAR* Name, EDHMechWeaponSlot Slot)
	{
		T* W = CreateDefaultSubobject<T>(Name);
		Weapons.SetNum(4);
		Weapons[static_cast<int32>(Slot)] = W;
		return W;
	}
	void Leg(FName Thigh, FName Shin, FName Foot, float Phase, FName Meta = NAME_None);
	void Jet(FName Bone, const FVector& Way, float Size, bool bIdles = false, const FVector& Beside = FVector::ZeroVector);
	void Shape(float Radius, float HalfHeight);
	/** The way from a bone to the aim, seen by whatever carries that bone. */
	FRotator Aim(UDHVehicleAnimInstance* A, FName Bone, const FVector* Way = nullptr) const;
	/** Turns a bone so that what points along Facing at rest points at the aim (or along Way, in the mesh), as far and as fast as its bearings allow. */
	void Track(UDHVehicleAnimInstance* A, FName Bone, const FVector& Facing, float MostUp, float MostDown, float MostAside, float Rate, float DeltaTime, const FVector* Way = nullptr);
	/** Bends an arm of two bones so that its end, at End when at rest, is at Target. Both in the mesh. */
	void Reach(UDHVehicleAnimInstance* A, FName Upper, FName Lower, const FVector& End, const FVector& Target);
	UDHMechWeapon* Weapon(EDHMechWeaponSlot Slot) const { return Weapons.IsValidIndex(static_cast<int32>(Slot)) ? Weapons[static_cast<int32>(Slot)] : nullptr; }

	/** The upper body on the hips and the guns' height, following the aim with the weight they have. */
	float Twist = 0.f, Lift = 0.f;
	/** Legs bent (0 to 1) while nobody is aboard. */
	float Rest = 1.f;
	float Clock = 0.f;
	virtual void LifeSpanExpired() override;
	bool bWrecked = false;
	float SinceWreck = 0.f;
	bool bFelled = false, bBlown = false, bShed = false;
	FVector FellWay = FVector::ForwardVector;
	float FellSide = 1.f;
	TWeakObjectPtr<AActor> FellBy;
	/** Body springs: how far it is down in its knees, tipped forward, tipped sideways, thrown back by its own gun. */
	FDHSpring Knees, Nod, Roll, Back;
	/** Aside in cm and round in degrees: how the last blow held it. It runs out of that when it is let go. */
	FVector2D Swung = FVector2D::ZeroVector;
	/** Cm it goes along lower in its knees to stride out. */
	float Stoop = 0.f;
	float Burn = 0.f;
	/** What part of a blow a machine with the player in it feels: one person against several needs the time to answer. */
	UPROPERTY(EditAnywhere, Category = "Mech") float PlayerShare = 0.65f;
	bool bBoosting = false, bHovering = false;
	float HeightAbove = 0.f;

private:
	UFUNCTION() void Wreck(AActor* Killer);
	/** The end of the slow end: what is left of it goes up, low and short. */
	void Blow();
	void Keys(APlayerController* P, float DeltaTime);
	void Drive(float DeltaTime);
	/** Speed over the ground: Want is where it is driven, Top how fast it may go. bOld: as it was before there was momentum, for all that a fight measures out. */
	void Move(float DeltaTime, const FVector& Want, float Top, float Walk, bool bHeld, bool bOld);
	void Body(float DeltaTime);
	void View(APlayerController* P, float DeltaTime);
	void Effects(float DeltaTime);
	void Seek(APlayerController* P, float DeltaTime);
	void Footfall(const FVector& At, float Weight, int32 Leg);
	void OnHud(AHUD* Hud, UCanvas* Canvas);
	void DrawPanel(UCanvas* Canvas, APlayerController* P, float Scale);
	bool NearestToPlayer(const APawn* Me) const;

	/** What stands in its nozzles, the fire behind them and the light they throw (DHEngine.h). */
	UPROPERTY(Transient) TObjectPtr<class UDHEngineComponent> Engines;
	UPROPERTY(Transient) TArray<TObjectPtr<UNiagaraComponent>> Skids;
	UPROPERTY(Transient) TObjectPtr<APawn> Driver;
	UPROPERTY(Transient) TObjectPtr<ADHDragonsFire> Dragon;
	TWeakObjectPtr<AActor> Lock;
	float LockFor = 0.f, SinceScan = 0.f;

	bool bAwake = false, bOverheated = false, bSpent = false;
	float SinceBoarding = 0.f, SinceBoost = 10.f, SinceDodge = 10.f, SinceLand = 10.f, SinceHit = 10.f, WindUp = -1.f;
	float Energy = 100.f, Heat = 0.f, Stiff = 0.f, Planted = 0.f, Stun = 0.f, Shaken = 0.f, Drained = 0.f;
	/** Counts down after a quick boost was asked for while a light blow was still on its way: it goes as soon as it may. */
	float DodgeAsked = 0.f;
	float SinceKick = 9.f, Braced = 0.f;
	float DodgeLeft = 0.f, LungeLeft = 0.f, LungeSpeed = 0.f, YawSpeed = 0.f, LastYaw = 0.f;
	FVector DodgeWay = FVector::ZeroVector, LungeWay = FVector::ZeroVector, LastV = FVector::ZeroVector, Pull = FVector::ZeroVector;
	FDHSpring Pullback, Wide;
	FDHSpeedRide Ride;
	FVector KickWay = FVector::ZeroVector, ViewV = FVector::ZeroVector;
	float KickLeft = 0.f, Spooled = 0.f, Bite = 0.f, ArmNow = 0.f;
	/** What the pilot looks at, before the shot is led; which shoulder the view is over, how closely it is sighted, how long since a shot. */
	FVector Sight = FVector::ZeroVector;
	float Shoulder = 1.f, ShoulderNow = 1.f, Zoom = 0.f, Focus = 0.f;
	bool bZoom = false, bTrack = false;
	TWeakObjectPtr<AActor> Under;
	float BeholdTimes = 1.f, BeholdLeft = 0.f, BeholdNow = 1.f;
	FVector BeholdWhat = FVector::ZeroVector;
	float HitMark = 0.f;
	TMap<FName, FRotator> Turned;
	FDelegateHandle HudHandle;
};
