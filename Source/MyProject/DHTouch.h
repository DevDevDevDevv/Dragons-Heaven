// Hands that are held to something, fingers that close, and light pushes that show over whatever a body is doing.
// Agent 6, for the combat redesign: SYSTEM_ARCHITECTURE.md, section 15.

#pragma once

#include "CoreMinimal.h"

class UAnimSequence;
class USkeletalMeshComponent;

/** A hand that is held to something: a wrist, a collar, a spear, a wall. */
struct FDHTouch
{
	/** The other figure or a weapon; empty for a place in the world. */
	TWeakObjectPtr<const USkeletalMeshComponent> On;
	/** Its bone or socket. */
	FName Bone;
	/** Where the middle of the palm lies: in that bone's space, or in the world, cm. */
	FVector At = FVector::ZeroVector;
	/** Which way the palm looks there, in the same space; zero leaves the hand turned as drawn. */
	FVector Palm = FVector::ZeroVector;
	/** How much of it shows at most. */
	float Weight = 1.f;
	/** Seconds to take hold and to let go. */
	float In = 0.10f, Out = 0.14f;
	/** Fingers: 0 open, 1 a fist, below 0 as drawn. */
	float Curl = -1.f;
	/** Once it holds: farther than this many cm from the drawn pose, and the hand lets go by itself instead of stretching the arm. */
	float Give = 14.f;
};

/** What the pose needs of it, in the mesh's space. */
struct FDHTouchPose
{
	struct FHand
	{
		FVector At = FVector::ZeroVector, Palm = FVector::ZeroVector;
		float Weight = 0.f, Curl = 0.f, CurlWeight = 0.f;
	};
	struct FPush
	{
		FName Bone;
		FVector Way = FVector::ZeroVector;
		float Cm = 0.f;
	};
	FHand Hand[2];
	TArray<FPush, TInlineAllocator<4>> Push;
};

/** The hands of one figure. Belongs to its animation, which calls Update once a frame. */
class MYPROJECT_API FDHTouches
{
public:
	/** 0 left, 1 right. Called again with something else the hand goes over to it, it does not jump. */
	void Touch(int32 Hand, const FDHTouch& What, USkeletalMeshComponent* Mine);
	void LetGo(int32 Hand);
	/** Without holding anything; below 0 as drawn. */
	void Fingers(int32 Hand, float Curl);
	/** False once it had to let go: a grapple breaks there. */
	bool Holds(int32 Hand) const { return Slot[Hand & 1].bOn; }
	/** The bone gives Cm that way (in the world) and is back within a third of a second; the bones above it share it. */
	void Nudge(FName Bone, const FVector& Way, float Cm);
	void Clear();

	/** Drawn: where the middle of each palm was in the last pose, before it was held to anything; mesh space. */
	void Update(float DeltaTime, const USkeletalMeshComponent* Mine, const FVector Drawn[2]);
	const FDHTouchPose& Get() const { return Pose; }

	/** How far the first pose of a clip is from the one the figure has now: 0 follows on, 1 is far away. */
	static float Fit(const USkeletalMeshComponent* Mine, const UAnimSequence* Clip);

private:
	struct FSlot
	{
		FDHTouch What;
		bool bOn = false;
		/** How much shows, how long it has held, and what is left of the way over from the last thing it held. */
		float Shown = 0.f, Held = 0.f, Off = 0.f;
		FVector Last = FVector::ZeroVector, Shift = FVector::ZeroVector, LastPalm = FVector::ZeroVector;
		float Curl = -1.f, CurlShown = 0.f, CurlNow = 0.f;
	};
	struct FNudge
	{
		FName Bone;
		FVector Way = FVector::ZeroVector;
		float Cm = 0.f, Age = 0.f;
	};
	FSlot Slot[2];
	TArray<FNudge, TInlineAllocator<4>> Nudges;
	FDHTouchPose Pose;
};
