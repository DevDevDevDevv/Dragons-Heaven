#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DHCombatTypes.h"
#include "DHPhysiqueComponent.generated.h"

class ACharacter;
class UPhysicsAsset;
class USkeletalMesh;
class USkeletalMeshComponent;
class UDHVitalsComponent;

/** One limb of the physical body, as the animation is told of it: a bone and where it lies in the mesh's space. */
struct FDHBodily
{
	FName Bone;
	FTransform At;
};

/**
 * The weight and the joints of a person on the Avocet's skeleton: sixteen capsules, joined as people are joined, run by the engine's
 * own physics (Chaos) but built and driven the way Jolt Physics builds and drives its ragdolls (github.com/jrouwe/JoltPhysics):
 * masses and inertias are evened out along the chain so the joints hold, limbs that touch at rest never collide, muscles are motors on
 * the joints that pull towards the pose of the clip being played, and a blow is an impulse on one limb at the point it was struck.
 *
 * Three uses: a blow that is only felt shakes the struck part of a body that goes on standing; a blow that fells lets go of the whole
 * body, whose muscles give way as it drops; and someone who gets up is handed back from where they really lie to the clip.
 */
UCLASS(ClassGroup = (DragonsHeaven), meta = (BlueprintSpawnableComponent))
class MYPROJECT_API UDHPhysiqueComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UDHPhysiqueComponent();
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** Share of a blow's push that the whole body of someone knocked down is given at once, on top of what the struck limb takes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Physique") float ThrowShare = 0.6f;
	/** And how much of that again goes upward. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Physique") float ThrowLift = 0.25f;
	/** The fastest a single blow may set one limb going, in cm/s. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Physique") float LimbSpeed = 650.f;
	/** How stiffly the muscles hold a standing body to its clip while a blow shakes it, in swings per second, and for how long. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Physique") float FeltFrequency = 3.8f;
	/** Share of a blow that a body still on its feet gives to. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Physique") float FeltShare = 0.9f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Physique") float FeltTime = 0.5f;
	/** A blow that throws him off balance: his muscles give way to it further, and take the limb back later. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Physique") float HardFrequency = 2.7f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Physique") float HardTime = 0.8f;
	/** The same for a body that falls: at the moment it is struck, once it has given way, and dead. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Physique") float FallFrequency = 2.2f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Physique") float LimpFrequency = 0.55f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Physique") float DeadFrequency = 0.12f;
	/** Seconds in which the muscles give way. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Physique") float GiveTime = 0.45f;
	/** Seconds over which someone getting up passes from where they lie to the clip. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Physique") float RiseBlend = 0.45f;

	/** Off their feet: the whole body falls from here on. */
	void Throw(const FDHHit& Hit);
	/** Whatever strength was left goes out of a body already down. */
	void Die();
	/** Begins to get up: the body is turned to lie as the clip begins, and passes over to it. */
	void Rise();
	/** Back on their feet at once, as after being brought back to life. */
	void Restore();
	/** The striking arm feels its own blow. Bone is the hand that struck. */
	void Recoil(FName Hand, const FVector& Impulse);

	/** Falling or lying, or not yet all the way back in the clip. */
	UFUNCTION(BlueprintPure, Category = "Physique") bool IsDown() const { return Phase == EPhase::Fallen || Phase == EPhase::Rising; }
	/** Fallen, and come to rest. */
	UFUNCTION(BlueprintPure, Category = "Physique") bool IsSettled() const { return Phase == EPhase::Fallen && bSettled; }
	/** He lies on the ground for whoever looks at him, though his limbs may still be coming to rest: earlier than IsSettled by half a second and more. */
	bool IsLow() const;
	/** Lying on their face rather than on their back. */
	UFUNCTION(BlueprintPure, Category = "Physique") bool IsProne() const;
	UFUNCTION(BlueprintPure, Category = "Physique") bool IsReady() const { return bReady; }

	/** The first limb that something of this thickness meets on its way, and where on its surface; none if it passes them all. */
	FName Meet(const FVector& From, const FVector& To, float Radius, FVector& OutPoint) const;
	/** The limb nearest to a point. */
	FName Nearest(const FVector& Point) const;

	/** For the animation: where the limbs really are, and how much of that shows. Empty while the clips have the body. */
	float GetLimbs(TArray<FDHBodily>& Out) const;
	float GetFloor() const { return Floor; }

protected:
	virtual void BeginPlay() override;
	UFUNCTION() void Struck(const FDHHit& Hit, EDHReaction Reaction);

private:
	enum class EPhase : uint8 { Standing, Shaken, Fallen, Rising };
	struct FLimb
	{
		FName Bone;
		int32 Parent = INDEX_NONE;
		/** The capsule in the bone's own space. */
		FVector A = FVector::ZeroVector, B = FVector::ZeroVector;
		float Radius = 1.f, Mass = 1.f;
		/** The bone at rest, in the mesh's space. */
		FTransform Rest;
		// how it was moving under the clip, so that it goes on moving when the clip lets go
		FTransform Last;
		FVector Speed = FVector::ZeroVector, Spin = FVector::ZeroVector;
		bool bLoose = false;
	};

	bool Prepare();
	UPhysicsAsset* Make(const USkeletalMesh* Mesh);
	void Steady();
	void Follow();
	void LetGo();
	void Shake();
	void Loose(int32 Limb, bool bLoose, float Weight);
	void Muscles(float Frequency, float Damping);
	void Push(const FDHHit& Hit, float Share);
	int32 Find(FName Bone) const;
	int32 NearestLimb(const FVector& Point) const;
	bool Under(int32 Limb, int32 Root) const;
	FTransform Where(int32 Limb) const;

	UPROPERTY(Transient) TObjectPtr<ACharacter> Body;
	UPROPERTY(Transient) TObjectPtr<USkeletalMeshComponent> Mesh;
	UPROPERTY(Transient) TObjectPtr<UDHVitalsComponent> Vitals;
	UPROPERTY(Transient) TObjectPtr<UPhysicsAsset> Asset;
	UPROPERTY(Transient) TObjectPtr<USkeletalMesh> MadeFor;

	TArray<FLimb> Limbs;
	EPhase Phase = EPhase::Standing;
	bool bReady = false, bSettled = false, bDead = false;
	/** What was struck and waits for the pause of the blow to end. */
	bool bThrowing = false, bShaking = false;
	/** The one that is felt now threw him off balance. */
	bool bHard = false;
	FDHHit Blow;
	FName RecoilHand;
	FVector RecoilImpulse = FVector::ZeroVector;
	int32 ShakenRoot = INDEX_NONE;
	float Time = 0.f, Still = 0.f, Weight = 0.f, Floor = 0.f;
	uint64 ThrownAt = 0;
};
