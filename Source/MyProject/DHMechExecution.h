// The end of a machine that cannot answer any more, in two beats: the other one closes in and breaks its stance, and drives its weapon in
// from the same wind-up before it stands again. One object for the two of them, led by the one who strikes; its clock moves the arms, the
// view and what flies off. The numbers stand in Data/mechduel.json.

#pragma once

#include "CoreMinimal.h"

class ADHMech;
class UDHMechDuel;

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
	/** Where the movement is, 0 to 1. */
	float At01() const { return Clock01; }
	/** Which of the two beats the arms are in, 1 or 2, and how firmly they go for their mark. */
	int32 Beat(float& Much) const;
	/** The shoulder that is shoved, or the place where the weapon goes in. */
	FVector Mark() const;
	/** The way from the one to the other. */
	FVector Way() const { return Axis; }
	/** 1 or -1: the side it is seen from, that of the weapon */
	float From() const { return Seen; }
	/** How the one who strikes is carried over the ground. */
	FVector Drive() const;

	/** The pilot has the machine back; the view goes back with it. */
	bool IsFree() const { return bFree; }
	bool HasStruck() const { return bKilled; }
	/** Rushing in on its thrusters. */
	bool IsRushing() const { return !bShoved; }
	/** The view: 0 low behind the shoulder, 1 where the weapon goes in; the punch of the blow, 1 to 0; whether it still belongs to this. */
	float Arc() const;
	float Punch() const;
	bool Shows() const;

private:
	void Shove();
	void Kill();
	void End();
	void Freeze(float Seconds);
	void Thaw();
	float Room() const;

	TWeakObjectPtr<UDHMechDuel> A, B;
	/** The other machine is still there after its duel is over. */
	TWeakObjectPtr<ADHMech> Hull;
	TWeakObjectPtr<UWorld> World;
	FVector Axis = FVector::ForwardVector;
	float Clock01 = 0.f, Long = 2.f, One = 0.2f, Two = 0.42f, Harm = 0.f, Waited = 0.f, Side = 1.f, Seen = 1.f;
	/** By the clock of the world. */
	double Until = 0., Struck = 0., Last = 0.;
	bool bFrozen = false, bShoved = false, bKilled = false, bFree = false, bOver = false;
};
