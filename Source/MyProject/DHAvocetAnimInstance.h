#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "DHCoverComponent.h"
#include "DHSneakComponent.h"
#include "DHPhysiqueComponent.h"
#include "DHRestComponent.h"
#include "DHTouch.h"
#include "DHCombatTypes.h"
#include "DHAvocetAnimInstance.generated.h"

class UAnimSequence;
class UDHMoveSet;

/** A run of bones that swings by itself: hair, a scarf, the tails of a coat. */
USTRUCT(BlueprintType)
struct FDHSpringChain
{
	GENERATED_BODY()

	/** From the root of the chain to its tip. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Spring") TArray<FName> Bones;
	/** Pull back to the animated pose, per second squared. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Spring") float Stiffness = 60.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Spring") float Damping = 3.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Spring") float Gravity = 1.f;
	/** How strongly passing air takes it along. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Spring") float Air = 2.f;
	/** Fast air holds cloth harder than slow air: the share by which Air grows for every 100 cm/s of air speed. 0 for hair. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Spring") float Catch = 0.f;
	/** Share of air coming from below (a fall) that acts on the chain. Under 1, landing from a jump does not stand cloth on end. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Spring") float Lift = 1.f;
	/** Distance kept from legs and body, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Spring") float Radius = 2.f;
	/** Farthest swing away from the animated pose, in degrees. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Spring") float Limit = 70.f;
	/** Cloth that she sits on stays where the seated pose puts it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Spring") bool bWhenSeated = true;
};

/** Everything the pose needs, copied from the game thread once a frame. */
struct FDHAvocetState
{
	const UAnimSequence* Idle = nullptr;
	const UAnimSequence* Look = nullptr;
	const UAnimSequence* Walk = nullptr;
	const UAnimSequence* Run = nullptr;
	const UAnimSequence* Sprint = nullptr;
	const UAnimSequence* Jump = nullptr;
	const UAnimSequence* Fall = nullptr;
	const UAnimSequence* Land = nullptr;
	const UAnimSequence* Sit = nullptr;
	const UAnimSequence* SitLeft = nullptr;
	const UAnimSequence* SitRight = nullptr;
	float IdleTime = 0, LookTime = 0, LookWeight = 0, Stride = 0, MoveWeight = 0, RunWeight = 0, SprintWeight = 0;
	/** The weight of the body: how far it leans into a start and back against a stop, how it turns ahead of its feet, how it sinks when it
	 *  is caught, and the breath left over from a run. Degrees, degrees, cm, radians, share. */
	float Surge = 0, Twist = 0, Sink = 0, Breath = 0, Panting = 0;
	float JumpTime = 0, FallTime = 0, FallWeight = 0, AirWeight = 0, LandTime = 0, LandWeight = 0;
	float SitTime = 0, Steer = 0, Lean = 0, FootWeight = 0;
	bool bSeated = false;
	FRotator Head = FRotator::ZeroRotator, Eyes = FRotator::ZeroRotator;
	float FootLift[2] = {0, 0};
	FVector FootNormal[2] = {FVector::UpVector, FVector::UpVector};
	FVector Wind = FVector::ZeroVector;
	/** How far the ship she is aboard of has carried her, all in all: hair and cloth go along without noticing. */
	FVector Ride = FVector::ZeroVector;

	// ---- the fight
	/** A move played over everything else: the one in hand, and the one it took over from. */
	struct FAct
	{
		const UAnimSequence* Clip = nullptr;
		float Time = 0, Step = 1;
		bool bLoop = false, bFeet = false;
	};
	FAct Act[2];
	float Cross = 1, ActWeight = 0;
	/** One movement gives way to another: a number that changes when it does, whether a move is to be seen at all afterwards, and the
	 *  seconds the body has to come over. */
	uint32 Cut = 0;
	bool bAct = false, bInertia = false, bFootLock = false;
	float Ease = 0.14f;
	/** Where her mesh stands on what she stands on: the world, or the deck that carries her. */
	FTransform Ground = FTransform::Identity;
	uint32 Base = 0;
	/** The fighting stance, the four ways of stepping in it (ahead, back, left, right), and the raised guard: with bare hands, and
	 *  with the weapon in hand. Armed says how much of the second shows. */
	const UAnimSequence* Guard[2] = {nullptr, nullptr};
	const UAnimSequence* Step[2][4] = {{nullptr, nullptr, nullptr, nullptr}, {nullptr, nullptr, nullptr, nullptr}};
	const UAnimSequence* Block[2] = {nullptr, nullptr};
	/** How the weapon is carried while she walks, runs and stands at ease: only the arm that holds it is taken from this. */
	const UAnimSequence* Carry = nullptr;
	float Armed = 0;
	/** A clip laid over part of the body while the rest goes on: a hand reaching for a weapon, a gun being loaded. The one being
	 *  played, and the one it took over from. */
	struct FOver
	{
		const UAnimSequence* Clip = nullptr;
		float Time = 0, Weight = 0;
		FName Bone;
	};
	FOver Over[2];
	/** Sighting along a gun: pointing down, level and up, mixed by how high she aims, and the kick of a shot added to it. */
	const UAnimSequence* Aim[3] = {nullptr, nullptr, nullptr};
	const UAnimSequence* Fire = nullptr;
	float AimWeight = 0, AimPitch = 0, AimTime = 0, FireTime = 100;
	float GuardTime = 0, GuardWeight = 0, StepPhase = 0, StepWeight[4] = {0, 0, 0, 0}, Strafe = 0, BlockTime = 0, BlockWeight = 0;
	/** The limb that strikes may not pass Stop cm ahead of her: 0 and 1 the hands, 2 and 3 the feet. */
	int32 StrikeLimb = -1;
	float Stop = 0, StopWeight = 0;
	/** What the striking hand is off by from the place on the other's body it comes to, and how much of that is made good now. */
	FVector Meet = FVector::ZeroVector;
	float MeetWeight = 0;
	/** Fallen: where the limbs really lie, in the mesh's space, how much of that shows, and the height of the ground in the world. Hair and
	 *  cloth hang from there, not from the clip the muscles are trying to follow. */
	TArray<FDHBodily> Limbs;
	/** Hands held to something she carries: where, in the mesh's space (left, right), and how much of it shows. */
	FVector GripAt[2] = {FVector::ZeroVector, FVector::ZeroVector};
	float GripWeight = 0;
	/** Shooting from the saddle: which way the gun points in the mesh's space, as pitch and yaw, how much of it shows, how the
	 *  bore lies in the bone that holds it, and which bone that is. The other hand stays where the seat has it. */
	FRotator RideAim = FRotator::ZeroRotator;
	FQuat RideBore = FQuat::Identity;
	float RideWeight = 0;
	/** Seated on a bench, leaning on a railing or a wall. */
	FDHRestPose Rest;
	/** Behind a wall. */
	FDHCoverPose Cover;
	/** Down low, at somebody's throat, in a shaft. */
	FDHSneakPose Sneak;
	/** In somebody's hands: goes over everything else he was doing. */
	const UAnimSequence* Led = nullptr;
	float LedTime = 0, LedWeight = 0;
	/** Hands held to somebody or something, fingers, and light pushes over all of it. */
	FDHTouchPose Touch;
	float LimbWeight = 0, Floor = 0;
};

struct FDHAvocetProxy : public FAnimInstanceProxy
{
	using FAnimInstanceProxy::FAnimInstanceProxy;
	virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
	virtual bool Evaluate(FPoseContext& Output) override;
	void Learn(const struct FBoneContainer& Bones);

	struct FLink
	{
		FVector At = FVector::ZeroVector, Was = FVector::ZeroVector;
	};
	struct FSwing
	{
		TArray<FLink> Links;
		FVector Root = FVector::ZeroVector;
		bool bLive = false;
	};
	FDHAvocetState S;
	TArray<FDHSpringChain> Chains;
	TArray<FSwing> Swings;
	FVector Rode = FVector::ZeroVector;
	float Elapsed = 0.f;
	/** Where the middle of each palm was before it was held to anything, in the mesh's space. */
	FVector Drawn[2] = {FVector::ZeroVector, FVector::ZeroVector};
	/** Which bone is which: looked up when the bones change, not for every picture. */
	TMap<FName, int32> Index;
	int32 IndexOf = -1;
	/** A hand at rest: the middle of its palm and the way it looks, seen from the bone of the hand, and the axis its fingers close about. */
	struct FPalm
	{
		FVector At = FVector::ZeroVector, Way = FVector::ZeroVector, Axis = FVector::ZeroVector;
		int32 Joint[5][3];
	};
	FPalm Palm[2];

	/** What the body still has of the movement before: how far each joint is off the new one, and how fast that goes. Dies away without
	 *  ever swinging past. */
	struct FCarried
	{
		FVector Turn = FVector::ZeroVector, Speed = FVector::ZeroVector;
	};
	TArray<FCarried> Swung;
	TArray<FQuat> Seen, Prior;
	FVector HipsLast = FVector::ZeroVector, HipsBefore = FVector::ZeroVector, HipsOff = FVector::ZeroVector, HipsSpeed = FVector::ZeroVector;
	float LastDt = 0.f, Since = 10.f;
	uint32 CutSeen = 0;
	double Clock = 0., Then = 0.;
	/** The ball of a foot that is on the ground: where, on what she stands on, and how far the foot is held off the clip's place for it. */
	struct FNail
	{
		FVector At = FVector::ZeroVector, Off = FVector::ZeroVector, Was = FVector::ZeroVector;
		bool bDown = false;
	};
	FNail Nail[2];
	uint32 NailBase = 0;
	float BallRest = 4.f;
};

/**
 * Moves the Avocet: blends standing, walking and running by speed, jumps and lands, sits at a machine's controls, sets her feet
 * on sloping sand, turns head and eyes to what she looks at, and swings hair, scarf and coat tails. The clips are set in the
 * Animation Blueprint made from this class.
 */
UCLASS(Transient, Blueprintable)
class MYPROJECT_API UDHAvocetAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	UDHAvocetAnimInstance();
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Clips") TObjectPtr<UAnimSequence> Idle;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Clips") TObjectPtr<UAnimSequence> IdleInstruments;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Clips") TObjectPtr<UAnimSequence> Walk;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Clips") TObjectPtr<UAnimSequence> Run;
	/** Flat out. Without it the run is played faster. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Clips") TObjectPtr<UAnimSequence> Sprint;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Clips") TObjectPtr<UAnimSequence> Jump;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Clips") TObjectPtr<UAnimSequence> Fall;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Clips") TObjectPtr<UAnimSequence> Land;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Clips") TObjectPtr<UAnimSequence> Sit;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Clips") TObjectPtr<UAnimSequence> SitLeft;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Clips") TObjectPtr<UAnimSequence> SitRight;
	/** Ground speed at which each clip's feet stand still, in cm per second. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Clips") float WalkSpeed = 146.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Clips") float RunSpeed = 470.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Clips") float SprintSpeed = 680.f;
	/** Seconds of standing still before she checks the instruments on her arm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Clips") float LookEvery = 14.f;
	/** Held in the middle of that look for as long as this is set: she reads the watch. */
	bool bHoldLook = false;
	/** The moment of the clip in which the dial faces her. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Clips") float LookHold = 1.9f;
	/** Everything she can do in a fight. Without it she only walks. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Clips") TObjectPtr<UDHMoveSet> Moves;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Springs") TArray<FDHSpringChain> Chains;
	/** The desert wind, in cm per second. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Springs") FVector Wind = FVector(45.f, 165.f, 0.f);

	/** Seated at a machine's controls, with the wheel turned from -1 to 1. Set by the machine. */
	UPROPERTY(BlueprintReadWrite, Category = "State") bool bSeated = false;
	UPROPERTY(BlueprintReadWrite, Category = "State") float Steer = 0.f;
	/** Speaking: how far the mouth is open, 0 to 1, and its form, -1 broad to 1 round. */
	float Speaks = 0.f, Mouth = 0.f;
	bool bSpoke = false;

	FDHAvocetState State;
	/** Set by whoever carries something too large for the clips: see FDHAvocetState::GripAt. */
	FVector GripAt[2] = {FVector::ZeroVector, FVector::ZeroVector};
	float GripWeight = 0.f;
	/** Set by the machine: whose hands these are, for one who rides, and where they point the gun, in this mesh's space. */
	TWeakObjectPtr<const class ACharacter> Hands;
	/** Holds a hand to somebody or something (0 left, 1 right), lets go, closes the fingers: see FDHTouch. */
	void Touch(int32 Hand, const FDHTouch& What) { Touches.Touch(Hand, What, GetSkelMeshComponent()); }
	void LetGo(int32 Hand) { Touches.LetGo(Hand); }
	void Fingers(int32 Hand, float Curl) { Touches.Fingers(Hand, Curl); }
	bool Holds(int32 Hand) const { return Touches.Holds(Hand); }
	/** A light push that shows over whatever is playing. */
	void Nudge(FName Bone, const FVector& Way, float Cm) { Touches.Nudge(Bone, Way, Cm); }
	/** How far the first pose of a clip is from the present one: 0 follows on, 1 is far away. */
	float Fit(const UAnimSequence* Clip) const { return FDHTouches::Fit(GetSkelMeshComponent(), Clip); }
	FRotator RideAim = FRotator::ZeroRotator;

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FDHAvocetProxy(this); }
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override { delete static_cast<FDHAvocetProxy*>(InProxy); }

private:
	FDHTouches Touches;
	void Feet(float DeltaSeconds, bool bGrounded);
	void Face(float DeltaSeconds);
	float StillFor = 0.f, AirFor = 0.f, Clock = 0.f, NextBlink = 2.f, Blink = 0.f, NextDart = 1.f;
	FRotator Dart = FRotator::ZeroRotator;
	float LastYaw = 0.f, SurgeSpeed = 0.f, SinkSpeed = 0.f, Pulled = 0.f;
	FVector LastV = FVector::ZeroVector;
	void Fight(float DeltaSeconds, const FVector& Velocity);
	void Ride(float DeltaSeconds);
	void Overlay();
	TWeakObjectPtr<const class UDHFightComponent> Fighting;
	TWeakObjectPtr<const class UDHArmsComponent> Armory;
	TWeakObjectPtr<const class UDHGunComponent> Gunnery;
	TWeakObjectPtr<const class UDHPhysiqueComponent> Physique;
	TWeakObjectPtr<const class UDHRestComponent> Resting;
	TWeakObjectPtr<const class UDHCoverComponent> Covering;
	/** Somebody else who hides has it from his brain. */
	TWeakObjectPtr<const class UDHFighterBrain> Minding;
	TWeakObjectPtr<const class UDHSneakComponent> Sneaking;
	float StepSpeed = 125.f;
	FName Styled;
	/** The move that was shown last, to notice the moment another takes over. */
	const UAnimSequence* Shown = nullptr;
	float ShownTime = 0.f, ShownWeight = 0.f, ShownCross = 1.f;
	/** Works out State.Meet for the blow under way. */
	void Lands(const struct FDHFightPose& P, const class UDHFightComponent& F);
	/** The blow that has arrived: where on which bone, seen from its middle, in the world; kept while the hand stays there. */
	const UAnimSequence* Landed = nullptr;
	FName LandBone;
	FVector LandSide = FVector::ZeroVector;
	float LandAt = -1.f, LandTime = 0.f;
	UFUNCTION() void Felt(const FDHHit& Hit, EDHReaction Reaction);
	bool bFeels = false;
};
