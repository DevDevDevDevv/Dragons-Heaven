// Two blows that meet: both machines are locked at one point and push, sliding on with the speed they brought. One object for the two
// of them, led by the first. It is over in about a second.

#pragma once

#include "CoreMinimal.h"

class ADHMech;
class UDHMechDuel;

struct FDHClash
{
	enum class EPhase : uint8 { Bind, Struggle, Over };

	/** Locks two machines. Power: how hard the blows were, 1 for two plain ones. */
	static bool Begin(UDHMechDuel* One, UDHMechDuel* Two, const FVector& At, float Power, float Head);
	~FDHClash();

	/** Called by the first of the two, once a frame. */
	void Step(float DeltaTime);
	/** Lets go of both without a winner. */
	void Break();
	/** One of them boosts out of it: nobody has won. */
	void Quit(UDHMechDuel* Who);
	/** May this one still boost out of it? */
	bool MayQuit(const UDHMechDuel* Who) const;

	bool IsFirst(const UDHMechDuel* D) const { return A.Get() == D; }
	UDHMechDuel* Other(const UDHMechDuel* D) const { return A.Get() == D ? B.Get() : A.Get(); }
	/** Above zero while this one is winning. */
	float For(const UDHMechDuel* D) const { return IsFirst(D) ? Balance : -Balance; }
	/** Where this one is to stand. */
	FVector StandOf(const UDHMechDuel* D) const;
	FVector WayOf(const UDHMechDuel* D) const { return IsFirst(D) ? Axis : -Axis; }

	EPhase Phase = EPhase::Bind;
	/** The point both weapons are at, and where it was when they met. */
	FVector Point = FVector::ZeroVector, Met = FVector::ZeroVector, Middle = FVector::ZeroVector;
	/** 0 to 1: how far both have come to it. */
	float Bound = 0.f;
	float Balance = 0.f, Seconds = 0.f, Pulse = 0.f;
	/** 1 at the moment of a push, gone a tenth of a second later: what shakes the meter. */
	float Tick = 0.f;
	/** How fast the two of them slide over the ground together, and how far that is in one frame. */
	FVector Going = FVector::ZeroVector, Ahead = FVector::ZeroVector;
	bool bBlades = false;
	/** Where the point goes so that the pilot who looks on can see it past his own shoulder. */
	FVector Aside = FVector::ZeroVector;

private:
	void End(UDHMechDuel* Winner, UDHMechDuel* Loser);
	float PushOf(UDHMechDuel* D);
	/** Both stand still for a moment, and nobody else. */
	void Freeze(float Seconds);
	void Thaw();
	/** The flash where steel meets steel, and what flies off along it. */
	void Flash(float Size, float Grit) const;

	TWeakObjectPtr<UDHMechDuel> A, B;
	TWeakObjectPtr<UWorld> World;
	FVector Axis = FVector::ForwardVector;
	float AheadA = 360.f, AheadB = 360.f, Power = 1.f, NextSpark = 0.f, NextGroan = 0.f, NextTick = 0.f, Seed = 0.f, Pushed = 0.f;
	float Heave[2] = {0.f, 0.f};
	FVector Drift = FVector::ZeroVector;
	double Began = 0., Until = 0.;
	bool bFrozen = false, bMet = false, bStruck = false;
};
