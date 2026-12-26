// What a war machine fights with. Every weapon is a component with a trigger, a magazine, heat, a wind-up and a recoil that the body
// feels; the kinds differ in what leaves the barrel: shells and streams of rounds, salvoes of missiles, a beam, a blade.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DHBlast.h"
#include "GameFramework/Actor.h"
#include "DHMechWeapon.generated.h"

class ADHMech;
class UDHVehicleAnimInstance;
class UMaterialInstanceDynamic;
class UNiagaraComponent;
class UStaticMeshComponent;
enum class EDHDuel : uint8;
enum class EDHMeet : uint8;
struct FDHBlow;

/** The last blow of a machine, in two beats: how long the whole movement takes, when the shove and the weapon come home (0 to 1), what the weapon
 *  does, and which hand shoves: 1 right, -1 left. */
struct FDHEnding
{
	/** When the hand takes hold, wrenches it round, the weapon goes in and is torn out again, 0 to 1. */
	float Seconds = 5.f, One = 0.11f, Turned = 0.3f, Two = 0.46f, Three = 0.66f, Damage = 0.f, Side = 1.f;
	/** the side the weapon goes in from, which is the side it is seen from: 1 right, -1 left */
	float View = 1.f;
	/** Whose book in mechduel.json it is drawn in; where the hand's arm and that of the weapon begin, at rest, and how far they reach at ease. */
	FName Page;
	FVector HandAt = FVector::ZeroVector, ToolAt = FVector::ZeroVector;
	float HandLong = 400.f, ToolLong = 400.f;
};

/** A shell or a missile in flight. It carries its own trail and goes off as a blast of its tier. */
UCLASS(NotPlaceable)
class MYPROJECT_API ADHShot : public AActor
{
	GENERATED_BODY()

public:
	ADHShot();
	virtual void Tick(float DeltaTime) override;

	struct FPlan
	{
		EDHBlastTier Tier = EDHBlastTier::Shell;
		/** Dealt to what it strikes, before the blast. */
		float Direct = 200.f;
		FVector Velocity = FVector::ZeroVector;
		float Gravity = 1.f;
		/** Missiles: the push of the motor, the speed it stops at, and how sharply they turn in degrees per second. */
		float Thrust = 0.f, TopSpeed = 0.f, Turn = 0.f;
		/** Seconds before the motor lights and it begins to steer. */
		float Coast = 0.f;
		TWeakObjectPtr<AActor> Target;
		FVector Aim = FVector::ZeroVector;
		const TCHAR* Mesh = nullptr;
		float Scale = 1.f;
		const TCHAR* Trail = nullptr;
		float TrailSize = 60.f;
		float Life = 12.f;
	};
	/** Sends one on its way from the muzzle of a machine. */
	static ADHShot* Send(AActor* From, const FVector& At, const FPlan& Plan);
	/** A missile that is still following someone, and whom. */
	bool IsGuided() const { return Plan.Thrust > 0.f && Plan.Target.IsValid(); }
	const AActor* GetTarget() const { return Plan.Target.Get(); }
	/** Takes its target from it: it flies on to a place. */
	void Blind(const FVector& At) { Plan.Target = nullptr; Plan.Aim = At; }

private:
	void End(const FHitResult* Hit);
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Shape;
	UPROPERTY() TObjectPtr<UNiagaraComponent> Smoke;
	FPlan Plan;
	FVector V = FVector::ZeroVector;
	float Age = 0.f, Weave = 0.f;
	bool bLit = false;
};

/** A straight line of light that fades: the tracer of a beam weapon. */
UCLASS(NotPlaceable)
class MYPROJECT_API ADHBeam : public AActor
{
	GENERATED_BODY()

public:
	ADHBeam();
	virtual void Tick(float DeltaTime) override;
	static ADHBeam* Draw(UWorld* World, const FVector& From, const FVector& To, float Width, float Seconds, const FLinearColor& Core, const FLinearColor& Halo);
	/** Moves a beam that is held on, and keeps it alive. */
	void Hold(const FVector& From, const FVector& To, float NewWidth);

private:
	void Lay(const FVector& From, const FVector& To);
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Tube;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Glow;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> TubePaint;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> GlowPaint;
	float Age = 0.f, Life = 0.4f, Width = 40.f;
	FVector A = FVector::ZeroVector, B = FVector::ZeroVector;
};

UCLASS(Abstract, ClassGroup = (DragonsHeaven))
class MYPROJECT_API UDHMechWeapon : public UActorComponent
{
	GENERATED_BODY()

public:
	UDHMechWeapon();
	virtual void BeginPlay() override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") FText Title;
	/** Bones the shots leave from, by turns, and the way they point in the mesh at rest. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") TArray<FName> Muzzles;
	/** How far a longer barrel puts the muzzle in front of its bone, cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float Ahead = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") FVector Facing = FVector::ForwardVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float Interval = 1.f;
	/** Shots before it has to be loaded again, and the seconds that takes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") int32 Magazine = 1;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float ReloadTime = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float HeatPerShot = 8.f;
	/** Seconds from the trigger to the shot: spades going down, a beam gathering. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float WindUp = 0.f;
	/** Holds the machine still while it winds up and fires. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") bool bPlants = false;
	/** Speed the machine is thrown back with, in cm/s, and how the camera takes it: 0 not at all, 1 a heavy gun. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float Kick = 60.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float Heavy = 0.2f;
	/** Travel of the barrel in cm, and the seconds until it is out again. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float Stroke = 40.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float StrokeTime = 0.7f;
	/** Distances a brain uses it at, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float NearRange = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float FarRange = 14000.f;

	/** Called by the machine each frame, after it has taken its pose. */
	virtual void Advance(float DeltaTime, bool bTrigger);
	/** 0 empty, 1 ready to fire. */
	virtual float Ready() const;
	bool CanFire() const { return Cooldown <= 0.f && Loading <= 0.f && Rounds > 0; }
	int32 GetRounds() const { return Rounds; }
	bool IsLoading() const { return Loading > 0.f; }
	/** 0 at rest, 1 wound up. */
	float GetWind() const { return Wind; }
	/** How far the barrel is back, in cm. */
	float GetStroke() const;
	float SinceShot() const { return Since; }
	int32 GetCount() const { return Count; }
	/** Speed of what it fires, for leading a target; 0 arrives at once. */
	virtual float FlightSpeed() const { return 0.f; }
	virtual float FlightGravity() const { return 0.f; }
	virtual bool IsMelee() const { return false; }
	void Fill();

protected:
	/** One shot leaves. */
	virtual void Shoot() {}
	void Spend();
	FVector Muzzle() const;
	FVector Barrel() const;
	/** From the muzzle to what is aimed at, held to within a few degrees of the way the barrel really points. */
	FVector Line(float Give = 7.f) const;
	void Flash(const TCHAR* Effect, const TCHAR* Sound, float Light, float Radius, float Volume = 1.f);

	UPROPERTY(Transient) TObjectPtr<ADHMech> Mech;
	float Cooldown = 0.f, Loading = 0.f, Wind = 0.f, Since = 100.f;
	int32 Rounds = 1, Count = 0;
};

/** A gun: single shells, or a stream of them. */
UCLASS(ClassGroup = (DragonsHeaven))
class MYPROJECT_API UDHMechCannon : public UDHMechWeapon
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") EDHBlastTier Tier = EDHBlastTier::Shell;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float Direct = 260.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float ShellSpeed = 26000.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float ShellGravity = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float Spread = 0.1f;
	/** Rounds too small and too many to be things of their own: drawn as streaks. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") bool bStream = false;
	/** Thrown high to come down on the mark. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") bool bLobs = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float ShellScale = 1.f;

	virtual void Advance(float DeltaTime, bool bTrigger) override;
	virtual float FlightSpeed() const override { return ShellSpeed; }
	virtual float FlightGravity() const override { return ShellGravity; }
	/** The way a lobbed shell has to leave to land on the aim, in the world. */
	FVector Lob(const FVector& From) const;

protected:
	virtual void Shoot() override;

private:
	struct FRound
	{
		FVector P, V;
		float Age;
	};
	TArray<FRound> Stream;
};

/** A salvo that finds its own way to whatever the sensors hold. */
UCLASS(ClassGroup = (DragonsHeaven))
class MYPROJECT_API UDHMechMissiles : public UDHMechWeapon
{
	GENERATED_BODY()

public:
	UDHMechMissiles();
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") int32 Salvo = 6;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float Gap = 0.09f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float Direct = 90.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float LaunchSpeed = 2600.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float TopSpeed = 11000.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float Thrust = 9000.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float Turn = 95.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float MissileScale = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") EDHBlastTier Tier = EDHBlastTier::Missile;

	virtual void Advance(float DeltaTime, bool bTrigger) override;
	virtual float FlightSpeed() const override { return TopSpeed * 0.7f; }

protected:
	virtual void Shoot() override;

private:
	int32 Left = 0;
	float Next = 0.f;
};

/** Gathers, then burns a line across the desert for as long as it lasts. */
UCLASS(ClassGroup = (DragonsHeaven))
class MYPROJECT_API UDHMechBeam : public UDHMechWeapon
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float BeamTime = 1.1f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float DamagePerSecond = 620.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float Width = 46.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float Reach = 60000.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") FLinearColor Core = FLinearColor(1.f, 0.95f, 0.8f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") FLinearColor Halo = FLinearColor(0.22f, 0.25f, 1.f);

	virtual void Advance(float DeltaTime, bool bTrigger) override;
	bool IsBurning() const { return Burning > 0.f; }

protected:
	virtual void Shoot() override;

private:
	UPROPERTY(Transient) TObjectPtr<ADHBeam> Ray;
	UPROPERTY(Transient) TObjectPtr<UNiagaraComponent> Gather;
	float Burning = 0.f, SinceScorch = 0.f;
	FVector LastEnd = FVector::ZeroVector;
};

/** A blow with a limb: the machine throws itself into it, and whatever stands in the arc takes it. */
UCLASS(ClassGroup = (DragonsHeaven))
class MYPROJECT_API UDHMechMelee : public UDHMechWeapon
{
	GENERATED_BODY()

public:
	/** Seconds of the whole blow, and when in it the limb lands, from 0 to 1. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float SwingTime = 1.1f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float HitFrom = 0.42f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float HitTo = 0.58f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float Damage = 700.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float Reach = 900.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float Arc = 60.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float LungeSpeed = 2600.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float LungeTime = 0.35f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float Push = 1600.f;
	/** Brings the blade down on the sand as well. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") bool bStrikesGround = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") int32 Moves = 1;

	virtual void Advance(float DeltaTime, bool bTrigger) override;
	virtual bool IsMelee() const override { return true; }
	/** Where in the blow it is, 0 to 1, or below 0 when it is not striking. */
	float Swing() const { return At; }
	/** Which of its blows this is. */
	int32 Move() const { return Which; }

	// ---- for the duel
	/** In the middle of a blow, or drawing back for one. */
	virtual bool Busy() const { return At >= 0.f; }
	/** The blow that is on its way, if there is one. */
	virtual bool Now(FDHBlow& Out) const;
	/** Has its own ways to guard, stagger and be locked, and takes them up. */
	virtual bool HasStances() const { return false; }
	virtual void Stance(EDHDuel State, float Seconds) {}
	/** The guard is really up. */
	virtual bool Covers() const { return false; }
	virtual bool IsCharging() const { return false; }
	/** 1: a light blow has done its work and the arm is coming back, which a quick boost may cut short. 2: in the middle of a great blow, from which there is no way out.
	    3: a light blow is on its way and has to come home first. 0: neither. */
	virtual int32 Bound() const { return 0; }
	/** Breaks the blow off. */
	virtual void Loose() {}
	/** What a blow of its own has come to. */
	virtual void Met(EDHMeet How) {}
	/** How it ends somebody who cannot answer, if it knows how to. */
	virtual bool Ends(float InCharge, FDHEnding& Out) const { return false; }
	/** Adds to how the body is carried, and moves the arms after the machine has taken its pose. */
	virtual void Carry(FVector& Offset, FRotator& Turn) const {}
	virtual void Apply(UDHVehicleAnimInstance* A, float DeltaTime) {}
	/** Where the thing it strikes with begins and ends, in the world. */
	virtual bool Steel(FVector& HeelAt, FVector& PointAt) const { return false; }

protected:
	virtual void Shoot() override;
	/** Hurts everyone in the arc who has not had it yet in this blow. */
	void Sweep();
	/** The way the blow goes. */
	virtual FVector Front() const;
	float At = -1.f;
	int32 Which = 0;
	bool bGround = false;
	FVector WasPoint = FVector::ZeroVector;
	TSet<TWeakObjectPtr<AActor>> Cut;
};

/** Sensors: a sweep that shows every enemy through the hills for a while and hands the nearest to the missiles. */
UCLASS(ClassGroup = (DragonsHeaven))
class MYPROJECT_API UDHMechSensors : public UDHMechWeapon
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float Seconds = 12.f;

protected:
	virtual void Shoot() override;
};
