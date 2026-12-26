// The end of a machine that cannot answer any more. Both are led as one pair from one place and by one clock: the hand takes hold of the
// other hull, wrenches it round, the weapon is drawn back and driven in, leant upon, and torn out again. Whatever holds something holds it
// at a real point of the other hull and goes along with it. The movements of both stand in Data/mechduel.json.

#pragma once

#include "CoreMinimal.h"

class ADHMech;
class UDHMechDuel;
class UProceduralMeshComponent;
struct FDHDuelMove;

struct FDHExecution
{
	/** Can this one end that one now? Charge: of a great blow, below zero for a plain press, which is enough once the other is nearly done for. */
	static bool May(const UDHMechDuel* By, const UDHMechDuel* On, float Charge);
	static bool Begin(UDHMechDuel* By, UDHMechDuel* On, float Charge);
	~FDHExecution();

	/** Called by the one who strikes, once a frame. */
	void Step(float DeltaTime);
	/** Lets go of both: one of them is gone. */
	void Break();

	bool IsBy(const UDHMechDuel* D) const { return A.Get() == D; }
	UDHMechDuel* Victim() const { return B.Get(); }
	/** Where the movement of the one who strikes is, 0 to 1. */
	float At01() const { return Clock01; }
	/** And that of the other one: the same moments for everybody, 0 seized, .2 wrenched round, .45 the weapon goes in, .65 it is torn out, 1 on the ground. */
	float You01() const;
	/** It is held: from here on it is moved by this and by nothing else. */
	bool IsHeld() const { return bShoved && !bLoose; }
	/** What the hand (or the weapon) holds on to, in the world, and how firmly, 0 to 1. */
	bool Holds(bool bWeapon, FVector& At, float& Much) const;
	/** The arm would have to be so many cm longer to reach it at ease: the machine stands that much nearer. */
	void Short(bool bWeapon, float By, float DeltaTime);
	/** Where a point of a machine is once its hips, its body and its trunk are carried like this; good enough to reckon with beforehand. */
	static FVector Posed(const ADHMech* M, FName Trunk, FVector P, const FVector& Hip, const FVector& Lean, const FVector& Chest);
	/** How far the arm is stretched at ease. */
	float Stretch(bool bWeapon) const;
	/** Where the weapon goes in. */
	FVector Mark() const;
	/** The way from the one to the other. */
	FVector Way() const { return Axis; }
	/** 1 or -1: the side it is seen from, that of the weapon */
	float From() const { return Seen; }
	/** How either of them is carried over the ground. */
	bool Drives(const UDHMechDuel* Who, FVector& V) const;
	/** How the body of the one who is ended is carried, and how its trunk is turned on top of its own movement. */
	void Bear(FVector& Offset, FRotator& Turn);
	FVector Trunk() const;
	/** The way the weapon goes in, in the world; whether that is straight from its shoulder. */
	FVector Into() const;
	bool IsThrust() const;

	/** The pilot has the machine back; the view goes back with it. */
	bool IsFree() const { return bFree; }
	bool HasStruck() const { return bStruck; }
	bool IsTorn() const { return bKilled; }
	/** Rushing in on its thrusters. */
	bool IsRushing() const { return !bShoved; }
	/** The view: 0 low behind the shoulder, 1 where the weapon goes in, a little more while it is leant upon; the punch of the blow, 1 to 0; whether it still belongs to this. */
	float Arc() const;
	float Punch() const;
	bool Shows() const;
	/** For tests: the greatest gap between what holds and what is held while it is held fast, in cm: hand, weapon. */
	float Gaps[2] = {0.f, 0.f}, GapsAt[2] = {0.f, 0.f};

private:
	const FDHDuelMove* Move() const;
	bool Track(const TCHAR* Channel, FVector& Out) const;
	/** The point of the other hull this one goes for, at rest and in the world. */
	bool Spot(bool bWeapon, FName& Bone, FVector& At) const;
	FVector Point(bool bWeapon) const;
	float Stand() const;
	void Face(ADHMech* M, const FVector& To, float DeltaTime) const;
	void Seize();
	void Wrench();
	void Strike();
	void Lean();
	void Kill();
	void Freeze(float Seconds);
	void Thaw();
	void Ribbon();

	TWeakObjectPtr<UDHMechDuel> A, B;
	/** The other machine is still there after its duel is over. */
	TWeakObjectPtr<ADHMech> Hull;
	TWeakObjectPtr<UWorld> World;
	/** Whose book it is in, whose hull it is, and where hand and weapon begin, at rest. */
	FName Page, Whose;
	FVector Begins[2] = {FVector::ZeroVector, FVector::ZeroVector};
	float Reach[2] = {400.f, 400.f};
	/** How far apart the two have to stand for hand and for weapon: first reckoned, then as the arms say; whether the hand still holds as the weapon goes in. */
	float Far[2] = {900.f, 900.f}, Need[2] = {900.f, 900.f};
	bool bBoth = false;
	/** Ahead and up: from the shoulder of the weapon to the wound. */
	FVector Straight = FVector::ForwardVector;
	FVector Axis = FVector::ForwardVector, Anchor = FVector::ZeroVector, Home = FVector::ZeroVector;
	float Clock01 = 0.f, Long = 5.f, One = 0.11f, Turned = 0.3f, Two = 0.46f, Three = 0.66f, Waited = 0.f, Side = 1.f, Seen = 1.f;
	/** How the body was carried when it was seized. */
	FVector WasOffset = FVector::ZeroVector;
	FRotator WasTurn = FRotator::ZeroRotator;
	/** By the clock of the world. */
	double Until = 0., Struck = 0., Torn = 0., Seized = 0., Last = 0.;
	bool bFrozen = false, bShoved = false, bGroans = false, bTurned = false, bDraws = false, bStruck = false, bLeant = false, bKilled = false, bFree = false, bOver = false, bLoose = false, bWas = false;
	/** The stroke of ink behind the weapon. */
	struct FTrace { FVector In, Out; double At; };
	TArray<FTrace> Traces;
	TWeakObjectPtr<UProceduralMeshComponent> Ink;
};
