#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DHGaitComponent.h"
#include "DHLegs.generated.h"

class UDHFootMovement;

enum class EDHStep : uint8 { Ground, Crouch, Rise, Fall };
/** What sort of landing the last one was: a step down, an ordinary jump, a jump she runs on out of, a deep drop, one that brings her to the ground with a hand. */
enum class EDHLand : uint8 { None, Small, Normal, Run, High, Heavy };

/** What her legs are doing, for whoever draws them. Angles in degrees, + is to her right; ways in her own frame, X ahead and Y to the right. */
struct FDHLegsState
{
	EDHStep Phase = EDHStep::Ground;
	/** Seconds in this phase. */
	float Since = 10.f;
	/** Each one more when it happens, so that nothing is lost between two pictures. */
	int32 Jumps = 0, Landings = 0, Pivots = 0, Stops = 0, Turns = 0;

	// ---- jump and landing
	bool bRunJump = false;
	/** Seconds the crouch before the launch lasts: none out of a run, there the last step is the crouch. */
	float Crouch = 0.f;
	/** Cm fallen since the highest point, and seconds until there is ground under her feet (100: none in sight). */
	float Drop = 0.f, Until = 100.f;
	EDHLand Land = EDHLand::None;
	/** Seconds since it, how hard it was (0 to 1), and the speed over ground she brought along. */
	float LandSince = 10.f, LandHard = 0.f, LandSpeed = 0.f;

	// ---- turning
	/** A reversal at a run: 0 to 1 through it, the way she turns, the speed she had, seconds until the turning point. */
	bool bPivot = false;
	float Pivot = 0.f, PivotSide = 0.f, PivotFrom = 0.f, PivotIn = 0.f;
	/** How fast she turns now; what there is left to turn towards where the keys point, and how far it was when she began. */
	float Turn = 0.f, TurnLeft = 0.f, TurnAll = 0.f;
	/** From the way she faces to the way she really goes; 0 at rest. */
	float Slip = 0.f;

	// ---- stopping
	bool bStopping = false;
	/** The speed she had when the keys were let go, seconds until she stands, cm until there. */
	float StopFrom = 0.f, StopIn = 0.f, StopWay = 0.f;

	// ---- going
	/** What the keys ask for, 0 to 1 long, and what the body really does, cm/s2. */
	FVector2D Want = FVector2D::ZeroVector, Accel = FVector2D::ZeroVector;
	/** The ground: which way is up from it, in her own frame, and how it rises the way she goes: -1 steeply down to 1 steeply up. */
	FVector Normal = FVector::UpVector;
	float Slope = 0.f;
};

/**
 * Her legs. The walking itself stays with the engine's movement; this says how hard she may push, turn, brake and fall at each moment, so that
 * the body has weight and the keys still have her: a jump that goes up quickly and comes down quicker, a stop a foot can be planted for, a turn
 * that gathers speed and loses it, a reversal over one planted foot. All numbers can be changed in Data/feel.json, section "DHAvocet.Legs".
 */
UCLASS(ClassGroup = (DragonsHeaven))
class MYPROJECT_API UDHLegsComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UDHLegsComponent();

	/** Once a frame, first of all, whoever has her: ground, air, landings, weight. */
	void Begin(float DeltaTime);
	/** Once a frame while the keys have her. Move: where they point, bHers: whether her legs are hers to command now. */
	void Drive(const FVector& Move, bool bHers, float DeltaTime);
	/** The jump key was struck. It counts for a moment, so that one struck just before the ground is there is not lost. */
	void AskJump() { Asked = Buffer; }
	/** A foot has come down (0 left, 1 right): said by whoever draws her. It is heard, and at a run the sand shows it. */
	void Footfall(int32 Foot, const FVector& At);
	/** What a slope or a landing leaves of a pace. */
	float Limit(float Pace) const;
	/** The view gives with her: cm it stands lower or higher than her shoulders say, and cm further off. */
	float GetSink() const { return Sink.X + Trail.X; }
	float GetFurther() const { return Further.X; }
	const FDHLegsState& Get() const { return S; }
	UFUNCTION(BlueprintPure, Category = "Legs") FString Report() const;

	/** Cm she rises in a jump from standing, and in one out of a sprint. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Jump") float Height = 92.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Jump") float RunHeight = 98.f;
	/** How heavy she is on the way up and on the way down, as shares of the world's gravity; the third when something has thrown her. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Jump") float Up = 1.85f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Jump") float Down = 2.6f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Jump") float Thrown = 1.25f;
	/** Seconds of crouch before a jump from standing. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Jump") float CrouchTime = 0.06f;
	/** Seconds a key struck too early still counts, and seconds past an edge in which she can still jump. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Jump") float Buffer = 0.13f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Jump") float Late = 0.1f;
	/** How much of her push she has in the air. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Jump") float AirPush = 0.38f;

	/** Cm of fall up to which it is a mere step, from which it is deep, and from which it takes a hand on the ground. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Landing") float StepDown = 45.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Landing") float Deep = 240.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Landing") float Hard = 480.f;
	/** What is left of her pace after a deep and after a hard one, and the seconds until she has all of it again. Any lesser landing leaves her alone. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Landing") float DeepKeeps = 0.6f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Landing") float DeepTime = 0.28f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Landing") float HardKeeps = 0.18f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Landing") float HardTime = 0.6f;

	/** Cm/s2 of her push, and the share of it while she still faces the wrong way out of standing. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Going") float Push = 2600.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Going") float PushTurned = 0.3f;
	/** Above a run: a sprint is gathered over a few steps. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Going") float PushSprint = 1050.f;
	/** How strongly her way follows the keys: strolling to running, and in a sprint. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Going") float Hold = 8.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Going") float HoldFast = 5.f;
	/** Letting go of the keys: cm/s2 of her brakes and the friction beside them. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Going") float Brake = 1250.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Going") float BrakeHold = 1.6f;
	/** What a slope as steep as she can walk takes off her pace going up, and gives going down. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Going") float Uphill = 0.38f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Going") float Downhill = 0.06f;

	/** Degrees a second she turns at most: standing, running, sprinting. How quickly she gets there, and how early she slows down again. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Turning") float TurnStill = 760.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Turning") float TurnRun = 560.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Turning") float TurnSprint = 380.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Turning") float TurnGather = 6500.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Turning") float TurnEase = 12.f;
	/** From which speed and which angle a change of direction goes over a planted foot; cm/s2 it brakes with; degrees a second it turns. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Turning") float PivotSpeed = 330.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Turning") float PivotAngle = 125.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Turning") float PivotBrake = 3300.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Turning") float PivotTurn = 860.f;

	/** The view: cm it gives for every m/s she comes down with, at most so many; share of a jump it does not go up with; cm it falls back in a sprint. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "View") float Give = 0.9f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "View") float GiveMost = 18.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "View") float Lazy = 0.24f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "View") float Back = 26.f;

	/** How loud a step is at a run. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Steps") float StepLoud = 0.13f;

private:
	class ADHAvocet* Her() const;
	void Launch(UDHFootMovement* M);
	void Touch(UDHFootMovement* M);
	void Enter(EDHStep To);
	float Reach(const UDHFootMovement* M) const;

	FDHLegsState S;
	FDHSpring Sink, Trail, Further;
	/** A reversal straight back: which way round, and she is given the first degrees of it, or the engine takes whichever side is a hair nearer. */
	float Side(float Off, bool bMoves);
	FVector LastV = FVector::ZeroVector;
	double LastZ = 0.;
	float Asked = 0.f, CrouchLeft = -1.f, SinceGround = 10.f, Fell = 0.f, Rose = 0.f, SlowLeft = 0.f, SlowTime = 1.f, SlowKeeps = 1.f, PivotFor = 0.f, PivotAll = 1.f, TurnNow = 0.f;
	bool bAir = false, bLeapt = false, bTurning = false, bDrove = false;
};
