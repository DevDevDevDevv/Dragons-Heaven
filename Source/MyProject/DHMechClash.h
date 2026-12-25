// Two blows that meet: both machines are locked at one point and push. One object for the two of them, led by the first.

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
	bool bBlades = false;
	/** From which side it is watched. */
	float SideOf = 1.f, Orbit = 0.f;

private:
	void End(UDHMechDuel* Winner, UDHMechDuel* Loser);
	float PushOf(UDHMechDuel* D, float DeltaTime);
	void Slow(bool bOn);

	TWeakObjectPtr<UDHMechDuel> A, B;
	TWeakObjectPtr<UWorld> World;
	FVector Axis = FVector::ForwardVector;
	float AheadA = 360.f, AheadB = 360.f, Power = 1.f, NextSpark = 0.f, NextGroan = 0.f, SlowLeft = 0.f, Seed = 0.f, Pushed = 0.f;
	bool bSlow = false, bSeen = false;
};
