// A civilian close enough to look in the eye: real skeletal meshes, blended clips, a head that turns to whoever is of interest.
// The crowd (DHCrowdSubsystem) owns a small pool of these and lends one to each of the nearest people.

#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "GameFramework/Actor.h"
#include "DHCivilKit.h"
#include "DHCivilian.generated.h"

class UCapsuleComponent;
class USkeletalMeshComponent;

/** What the pose needs, copied once a frame. */
struct FDHCivilPose
{
	const UAnimSequence* Clip[2] = {nullptr, nullptr};
	float Time[2] = {0, 0};
	/** 1: only the first clip shows. */
	float Blend = 1;
	/** Where the head turns, in degrees off the clip. */
	float Yaw = 0, Pitch = 0;
};

struct FDHCivilProxy : public FAnimInstanceProxy
{
	using FAnimInstanceProxy::FAnimInstanceProxy;
	virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
	virtual bool Evaluate(FPoseContext& Output) override;
	FDHCivilPose S;
};

UCLASS(Transient, NotBlueprintable)
class MYPROJECT_API UDHCivilAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	FDHCivilPose Pose;

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FDHCivilProxy(this); }
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* P) override { delete P; }
};

UCLASS(NotBlueprintable, NotPlaceable)
class MYPROJECT_API ADHCivilian : public AActor
{
	GENERATED_BODY()

public:
	ADHCivilian();

	/** Puts these clothes on. */
	void Wear(const UDHCivilKit& Kit, const FDHCivilLook& Look, int32 InPerson);
	void Release();
	/** Once a frame: whether the pose of whoever it is now has been worked out, so that it can be seen. Until then it works while hidden. */
	bool GetReady();
	bool IsReady() const { return Fresh >= 2; }
	/** Somebody on foot cannot walk through them; machines are never stopped by them. */
	void SetSolid(bool bSolid);
	/** How finely all of their pieces are drawn: 0 the finest, 3 the coarsest. */
	void SetDetail(int32 Level);
	/** The clip in hand, at which moment, and the share of the one before it that still shows. */
	void Play(const UDHCivilKit& Kit, EDHCivilClip Clip, float Time, EDHCivilClip Was, float WasTime, float Blend, float HeadYaw, float HeadPitch);

	/** What the face does. Open 0 to 1; Round -1 for ee, 1 for oo; Smile, Frown and Lid 0 to 1. */
	void Emote(float Open, float Round, float Smile, float Frown, float Lid);

	/** Which of the crowd's people this is right now; -1: nobody. */
	int32 Person = -1;
	bool bStops = false;
	int32 Detail = -1;

	virtual float TakeDamage(float Damage, const FDamageEvent& Event, AController* By, AActor* Causer) override;

private:
	UPROPERTY(VisibleAnywhere, Category = "Civilian") TObjectPtr<UCapsuleComponent> Body;
	UPROPERTY(VisibleAnywhere, Category = "Civilian") TArray<TObjectPtr<USkeletalMeshComponent>> Parts;
	/** Which parts have a face or a beard to move, one bit each; and what the face shows now, so that nothing is sent twice. */
	uint32 Faces = 0;
	float Shape[6] = {};
	/** Frames since it was given to somebody. */
	int32 Fresh = 0;
};
