// Blows and stances of the machines that carry no sword, drawn as key poses in Data/mechduel.json: where a hand is, how the trunk turns, how
// the hips go with it. Hands are given in lengths of the machine's own arm and the arms are bent to them, so that every machine strikes in
// its own proportions. The file is read again with dh.DuelReload while the game runs.

#pragma once

#include "CoreMinimal.h"
#include "DHMechDuel.h"
#include "DHMechWeapon.h"
#include "DHMechFists.generated.h"

class UDHVehicleAnimInstance;

/** One movement, read from the file. */
struct FDHDuelMove
{
	struct FTrack
	{
		int32 Channel = 0;
		TArray<float> T;
		TArray<FVector> V;
		FVector At(float X) const;
	};
	FName Name;
	float Seconds = 1.f, From = -1.f, To = -1.f, Damage = 0.f, Push = 1500.f, Lunge = 0.f, LungeTime = 0.3f, Next = 0.75f, Heat = 2.f;
	EDHBlowWay Way = EDHBlowWay::Right;
	bool bHeavy = false, bGround = false;
	/** Of the last blow: when the shove and the weapon come home, and the limb that shoves. */
	float Setup = 0.f, Kill = 0.f;
	/** and when the other one is wrenched round, and the weapon torn out again */
	float Turned = 0.f, Yank = 0.f;
	FName SetupLimb;
	/** What the hand takes hold of on the other hull; how deep the weapon goes in, in cm, and which way: ahead, right, up. */
	FName Bite = TEXT("Shoulder");
	float Depth = 0.f;
	FVector Drive = FVector(1, 0, 0);
	/** Hand and weapon: how far that arm is stretched at ease, and how far above its own shoulder it goes for its mark, in cm. */
	float Stretch[2] = {0.84f, 0.92f}, High[2] = {0.f, -60.f};
	/** Key poses of a sword, 26 numbers each, for the one who carries it. */
	TArray<float> Keys;
	/** for the last blow: the side it is seen from, 1 right, -1 left; 0 the side of the limb that strikes */
	float View = 0.f;
	/** The limb that strikes, and the bones its edge runs between if it is no hand. */
	FName Limb, Heel, Point;
	TArray<FTrack> Tracks;
	bool IsBlow() const { return From >= 0.f; }
};

struct FDHDuelLimb
{
	FName Name, Upper, Lower, Hand, Grip;
	float Side = 1.f;
	/** What meets the enemy, in the mesh at rest. */
	FVector Knuckle = FVector::ZeroVector;
	bool bKnuckle = false;
	/** Channels: the wrist, the way the elbow looks, the turn of the hand. */
	int32 Wrist = INDEX_NONE, Pole = INDEX_NONE, Turn = INDEX_NONE;
	/** Which way the thing in the hand points, from the hand to its Knuckle, whatever the arm does. */
	int32 Point = INDEX_NONE;
};

/** A point on the skin of a machine, in the mesh at rest, and the bone that carries it. */
struct FDHHullPoint
{
	FName Bone;
	FVector At = FVector::ZeroVector;
};

/** All movements of one set of limbs. */
struct FDHDuelBook
{
	TArray<FName> Channels;
	TArray<FDHDuelLimb> Limbs;
	TArray<FName> Trunk;
	TMap<FName, FDHDuelMove> Moves;
	TArray<FName> Chain;
	const FDHDuelMove* Find(FName Name) const { return Moves.Find(Name); }
};

/** Everything in Data/mechduel.json. */
struct FDHDuelData
{
	static const FDHDuelData& Get();
	static void Read();
	/** Goes up with every reading. */
	static int32 Serial;

	FDHDuelRules Rules;
	TMap<FName, FDHDuelKind> Kinds;
	/** By "Machine" or "Machine.Set". */
	TMap<FName, TSharedPtr<FDHDuelBook>> Books;
	/** Of every machine: where it can be held and where a weapon goes in, each from the highest place to the lowest. */
	TMap<FName, TMap<FName, TArray<FDHHullPoint>>> Points;
};

UCLASS(ClassGroup = (DragonsHeaven))
class MYPROJECT_API UDHMechFists : public UDHMechMelee
{
	GENERATED_BODY()

public:
	UDHMechFists();
	virtual void Advance(float DeltaTime, bool bTrigger) override;
	virtual float Ready() const override { return 1.f; }
	virtual bool Now(FDHBlow& Out) const override;
	virtual void Stance(EDHDuel State, float Seconds) override;
	virtual bool Covers() const override;
	virtual bool HasStances() const override;
	virtual bool IsCharging() const override { return bCharging; }
	virtual bool Ends(float InCharge, FDHEnding& Out) const override;
	virtual void Carry(FVector& Offset, FRotator& Turn) const override;
	virtual void Apply(UDHVehicleAnimInstance* A, float DeltaTime) override;
	virtual bool Steel(FVector& HeelAt, FVector& PointAt) const override;
	virtual bool Busy() const override { return bCharging || IsStriking(); }
	virtual void Met(EDHMeet How) override;
	virtual int32 Bound() const override;
	virtual void Loose() override;

	/** Whose book it reads from. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") FName Book;
	/** What it is doing, for the test bench. */
	UFUNCTION(BlueprintPure, Category = "Weapon") FName Doing() const { return Do; }
	UFUNCTION(BlueprintPure, Category = "Weapon") float DoingAt() const { return T; }
	/** For looking at a movement: holds it at this point of it, 0 to 1; an empty name lets go. */
	UFUNCTION(BlueprintCallable, Category = "Weapon") void Show(FName Move, float At01);
	bool IsStriking() const;
	/** 0 to 1 while the blow is home: for rams that are thrown out of the fist; and how far the hand is a fist. */
	float Snap() const;
	float Fist() const { return Shown.W.Num() > 3 ? Shown.W[3] : 0.f; }

protected:
	virtual void Shoot() override {}
	virtual FVector Front() const override;

private:
	/** A pose: the value of every channel and how much of it counts. */
	struct FLine
	{
		TArray<FVector> V;
		TArray<float> W;
	};
	const FDHDuelBook* Pages() const;
	void Go(FName Move, float Blend, float Seconds = 0.f);
	void Strike(bool bChain);
	FLine Sample(const FDHDuelMove* M, float At01) const;
	static void Mix(FLine& Out, const FLine& A, const FLine& B, float K);
	const FDHDuelMove* Doing2() const;

	FName Do, Shows;
	FLine Shown, Before;
	float T = 0.f, Seconds = 0.f, Length = 1.f, BlendFor = 0.f, HeldFor = 0.f, Charge = 0.f, Stop = 0.f, ShowsAt = 0.f, Rest = 0.f;
	int32 Step = 0;
	bool bHeld = false, bQueue = false, bThrown = false, bLanded = false, bCharging = false, bStance = false;
};
