// Walks a machine on any number of legs without a single animation clip: feet are planted on the sand and stay there while the body
// passes over them, each leg swings in its turn to where the body will be, and knees are solved from hip and foot. The body rides on
// springs, leans into its own speed and settles over the feet that carry it.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DHGaitComponent.generated.h"

class UDHVehicleAnimInstance;

USTRUCT(BlueprintType)
struct FDHLegDef
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Leg") FName Thigh;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Leg") FName Shin;
	/** The long foot bone of a leg in three parts, between shin and foot. Left empty for a leg in two. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Leg") FName Meta;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Leg") FName Foot;
	/** When in the stride this leg lifts, from 0 to 1. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Leg") float Phase = 0.f;
};

enum class EDHGait : uint8
{
	Walk,
	/** Boosting: the feet skim over the sand. */
	Skate,
	Air,
	/** Power gone: the feet stay where they are. */
	Dead
};

/** A value on a spring. */
struct FDHSpring
{
	float X = 0.f, V = 0.f;
	void Step(float Target, float Stiffness, float Damping, float DeltaTime)
	{
		// small steps keep a stiff spring steady at any frame rate
		const int32 N = FMath::Clamp(FMath::CeilToInt(DeltaTime / 0.008f), 1, 12);
		const float H = DeltaTime / N;
		for (int32 i = 0; i < N; ++i)
		{
			V += ((Target - X) * Stiffness - V * Damping) * H;
			X += V * H;
		}
	}
};

/** One foot come down: where, how heavily (1 is an ordinary step), which leg. */
DECLARE_MULTICAST_DELEGATE_ThreeParams(FDHFootfall, const FVector& /*At*/, float /*Weight*/, int32 /*Leg*/);

UCLASS(ClassGroup = (DragonsHeaven), meta = (BlueprintSpawnableComponent))
class MYPROJECT_API UDHGaitComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UDHGaitComponent();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gait") TArray<FDHLegDef> Legs;
	/** The bone everything hangs on. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gait") FName BodyBone = TEXT("pelvis");
	/** How far the body travels over a planted foot, in cm, walking and at full pace. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gait") float Stride = 260.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gait") float RunStride = 420.f;
	/** Share of a stride each foot spends on the ground, walking and at full pace. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gait") float WalkDuty = 0.62f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gait") float RunDuty = 0.50f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gait") float FullPace = 1200.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gait") float StepHeight = 90.f;
	/** Rise and fall of the body with each step, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gait") float Bob = 12.f;
	/** How much of the way the body moves over to the feet that carry it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gait") float Sway = 0.20f;
	/** Fraction of the ground's tilt the body takes on. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gait") float TiltShare = 0.45f;
	/** In the air: how far the feet are drawn up. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gait") float Tuck = 90.f;
	/** Boosting: how far the legs are spread along the way it goes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gait") float Lunge = 130.f;
	/** Clear of the feet, the hips may sink this far to keep every foot on the ground. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gait") float MaxSink = 130.f;

	/** Added to the body by whoever drives it, in the mesh's space. */
	FVector ExtraOffset = FVector::ZeroVector;
	FQuat ExtraTurn = FQuat::Identity;

	/** Pushing against something: it slides with one foot before it and one behind, whichever way it is driven. */
	bool bBraced = false;

	FDHFootfall OnFootfall;

	/** Sets the feet under the body where it stands now. */
	void Stand(const FTransform& Mesh, const UDHVehicleAnimInstance* Anim);
	/** Once a frame: moves the feet, carries the body and bends the knees. Fore is the walking speed over the ground, in the world. */
	void Advance(float DeltaTime, EDHGait Mode, const FTransform& Mesh, const FVector& Velocity, float YawRate, UDHVehicleAnimInstance* Anim);

	bool IsReady() const { return State.Num() == Legs.Num() && Legs.Num() > 0; }
	/** The place of a foot's sole on or over the ground, in the world. */
	FVector FootAt(int32 Leg) const { return State.IsValidIndex(Leg) ? State[Leg].P : FVector::ZeroVector; }
	bool IsDown(int32 Leg) const { return State.IsValidIndex(Leg) && !State[Leg].bSwing && Mode == EDHGait::Walk; }
	float GetPhase() const { return Phase; }

private:
	struct FLegState
	{
		/** The sole: on the ground when planted. */
		FVector P = FVector::ZeroVector, From = FVector::ZeroVector, N = FVector::UpVector;
		/** The sole at rest and what the leg measures, in the mesh's space. */
		FVector Home = FVector::ZeroVector, Hip = FVector::ZeroVector, Knee = FVector::ZeroVector, Hock = FVector::ZeroVector, Ankle = FVector::ZeroVector;
		float Yaw = 0.f, FromYaw = 0.f, T = 0.f, Toe = 0.f, Reach = 1.f;
		bool bSwing = false;
	};
	FVector Ground(const FVector& At, FVector& Normal) const;
	void Solve(const FTransform& Mesh, UDHVehicleAnimInstance* Anim);

	TArray<FLegState> State;
	EDHGait Mode = EDHGait::Walk;
	float Phase = 0.f, Going = 0.f, Sink = 0.f;
	FVector Shift = FVector::ZeroVector, Tilt = FVector::UpVector;
	float Ride = 0.f;
};
