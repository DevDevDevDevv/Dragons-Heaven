// The flagship: a man-shaped command machine with two cannons at its shoulders, a shield on the left arm, a pair of automatic guns on the
// right one, and a sword at its hip. The sword's movements are key poses made in ArtCollection/Tools/cf_moves.py and read from DHSwordMoves.inl.

#pragma once

#include "CoreMinimal.h"
#include "DHMech.h"
#include "DHMechWeapon.h"
#include "DHCastellan.generated.h"

class UMaterialInstanceDynamic;
class UProceduralMeshComponent;

enum class EDHSwordMove : uint8 { Rack, Draw, Ready, CutOne, CutTwo, CutThree, Raise, Slam, Thrust, Guard, Sheathe,
	/** The duel: a cut upwards, the blade run through somebody who cannot answer, and what becomes of a blow or a guard. */
	Rise, Finish, Parry, Missed, Deflected, Flinch, Broken, Bind, Won, Lost, Parted, Execute, Ended };

/** Where hands, blade, chest and hips are at one moment, in the machine's own axes and carried by its chest. */
struct FDHSwordPose
{
	/** The channels, in the order cf_moves.py writes them. */
	enum { P = 0, Q = 3, Two = 7, Rack = 8, Hand = 9, Swing = 10, Chest = 11, Hip = 14, Left = 18, L = 19, Pole = 22, Num = 25 };
	float V[Num] = {};
	FVector At(int32 i) const { return FVector(V[i], V[i + 1], V[i + 2]); }
	FQuat Turn() const { return FQuat(V[Q], V[Q + 1], V[Q + 2], V[Q + 3]).GetNormalized(); }
	static FDHSwordPose Mix(const FDHSwordPose& A, const FDHSwordPose& B, float K);
};

/** The sword. A press draws it and strikes, three cuts running into each other; held, it is raised in both hands and brought down; at speed it
 *  is a thrust. It goes back into its rack by itself. */
UCLASS(ClassGroup = (DragonsHeaven))
class MYPROJECT_API UDHMechSword : public UDHMechMelee
{
	GENERATED_BODY()

public:
	UDHMechSword();
	virtual void BeginPlay() override;
	virtual void Advance(float DeltaTime, bool bTrigger) override;
	virtual float Ready() const override { return 1.f; }

	/** Seconds in the hand without use before it is put away. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sword") float Patience = 8.f;
	/** Every blow is this many times as hard as it was drawn. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sword") float Edge = 1.f;
	/** What part of a blow from ahead gets past the shield, and the energy it costs to hold it up and to stop 100 points. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sword") float WardShare = 0.22f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sword") float WardCost = 7.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sword") float WardPrice = 2.6f;

	virtual bool Busy() const override { return IsStriking(); }
	virtual bool Now(FDHBlow& Out) const override;
	virtual bool HasStances() const override { return true; }
	virtual void Stance(EDHDuel State, float Seconds) override;
	virtual bool Covers() const override { return IsGuarding(); }
	virtual bool IsCharging() const override { return Do == EDHSwordMove::Raise; }
	virtual void Met(EDHMeet How) override;
	virtual int32 Bound() const override;
	virtual bool Ends(float InCharge, FDHEnding& Out) const override;
	virtual void Loose() override;
	virtual bool Steel(FVector& HeelAt, FVector& PointAt) const override;
	/** For looking at a movement: holds it at this point of it, 0 to 1; a number below zero lets go. */
	UFUNCTION(BlueprintCallable, Category = "Sword") void Show(int32 Move, float At01);

	const FDHSwordPose& Pose() const { return Shown; }
	EDHSwordMove Doing() const { return Do; }
	bool IsDrawn() const { return Do != EDHSwordMove::Rack; }
	bool IsStriking() const;
	/** In the last blow, with a beat of it on its way. */
	bool IsEnding() const { return Do == EDHSwordMove::Execute; }
	bool IsGuarding() const { return Do == EDHSwordMove::Guard && Seconds > 0.07f; }
	/** 0 cold, 1 white hot: the elements in the blade. */
	float GetGlow() const { return Glow; }
	void PutAway();
	/** The machine has fallen: nothing of a blow stays in the air. */
	void Drop();

protected:
	virtual void Shoot() override {}
	virtual FVector Front() const override;

private:
	void Go(EDHSwordMove Move, float Blend);
	void Strike();
	/** What a brain does with the trigger down: the blow that fits the room between the two machines. */
	void Choose(float Gap, float DeltaTime);
	void Land();
	void Ribbon(float DeltaTime);
	FDHSwordPose Sample(EDHSwordMove Move, float At01) const;

	struct FTrace
	{
		FVector In, Out;
		float Age;
	};
	UPROPERTY(Transient) TObjectPtr<UProceduralMeshComponent> Trail;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> TrailPaint;
	TArray<FTrace> Traces;
	EDHSwordMove Do = EDHSwordMove::Rack;
	FDHSwordPose Shown, Before;
	float T = 0.f, Seconds = 0.f, BlendFor = 0.f, HeldFor = 0.f, Idle = 0.f, Charge = 0.f, Glow = 0.f, Stop = 0.f, GuardRest = 0.f, Length = 0.f, ShowsAt = 0.f, SinceSecond = 10.f;
	int32 Planned = 0, Shows = -1;
	bool bHeld = false, bQueue = false, bThrown = false, bLanded = false;
};

UCLASS()
class MYPROJECT_API ADHCastellan : public ADHMech
{
	GENERATED_BODY()

public:
	ADHCastellan();

protected:
	virtual void BeginPlay() override;
	virtual void Pose(UDHVehicleAnimInstance* A, float DeltaTime) override;
	virtual void Carry(FVector& Offset, FRotator& Turn, float DeltaTime) override;
	virtual bool Allows(EDHMechWeaponSlot Slot) const override;
	virtual float Ward(float Damage, const FVector& Way) override;
	virtual float Pace() const override;
	virtual FText Hint() const override;

private:
	/** Bends one arm: wrist and elbow in the frame of the chest at rest; Grip closes the hand round something that runs along Along. */
	void Limb(UDHVehicleAnimInstance* A, int32 Side, const FVector& Wrist, const FVector& Pole, const FVector& Along, const FVector& Down, float Grip);
	/** Where the open hand goes, in the frame of the chest, and how firmly: the shove. */
	FVector ShoveAt = FVector::ZeroVector;
	float ShoveMuch = 0.f;
	void Arms2(UDHVehicleAnimInstance* A, const FTransform& Chest, const FVector& Fist, const FVector& Blade, const FVector& Edge, float DeltaTime);
	void Cannons(UDHVehicleAnimInstance* A, float DeltaTime);
	void Skirts(UDHVehicleAnimInstance* A, float DeltaTime);
	void Door(UDHVehicleAnimInstance* A, float DeltaTime);
	/** Smoke against missiles, thrown without being asked. */
	void Cover(float DeltaTime);

	UPROPERTY() TObjectPtr<UDHMechCannon> Guns;
	UPROPERTY() TObjectPtr<UDHMechCannon> Twins;
	UPROPERTY() TObjectPtr<UDHMechMissiles> Rockets;
	UPROPERTY() TObjectPtr<UDHMechSword> Sword;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Heater;
	/** The right forearm raised to shoot, how far the chest stands open, the hooks of the rack, the thrusters' tilt, each cannon's drum. */
	float Level = 0.f, Hatch = 0.f, Latch = 0.f, Tilt = 0.f, Drums[2] = {0.f, 0.f};
	/** 0 to 1 on the march, and the clock of the stride. */
	float March = 0.f, Step01 = 0.f;
	float SmokeRest = 0.f, SmokeLeft = 0.f, SinceLook = 0.f, SinceWard = 1.f;
	FRotator Aside[6];
};
