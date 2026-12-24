#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DHRestComponent.generated.h"

class ACharacter;
class APlayerController;
class UAnimSequence;
class USceneComponent;
struct FDHSeatFound;

/** What she leans or sits on. */
enum class EDHRest : uint8 { None, Seat, Wall, Rail, Stand };

/** What the figure shows of it: read by UDHAvocetAnimInstance once a frame. */
struct FDHRestPose
{
	/** The clip being played and the one it took over from. */
	const UAnimSequence* Clip[2] = {nullptr, nullptr};
	float Time[2] = {0.f, 0.f};
	bool bLoop[2] = {false, false};
	float Cross = 1.f, Weight = 0.f;
	/** How much further ahead (X) and higher (Z) this seat is than the one the clips were drawn for, and the same for what the arms lie on. */
	FVector Hips = FVector::ZeroVector;
	float Arms = 0.f;
	/** How much of Hips and Arms counts at this moment of sitting down: 0 to 1. */
	float Seated = 0.f;
	/** How far she has gone over from sitting to lying: her feet no longer keep to the floor but go where her hips go. */
	float Lying = 0.f;
	/** She steps on the spot while she turns round: 0 to 1. */
	float Shuffle = 0.f;
};

/**
 * Sitting down on what the city offers, leaning on railings and walls, and standing about. The use key asks for it; nothing is written on the
 * screen. The seats the city knows (UDHCityData) are tried first; then the ground around her is felt for a ledge of the right height, a
 * railing or a flat wall, so new furniture needs no marks of its own. She walks up to it, turns round and settles, and any wish to move
 * gets her up again. On what others have put up (UDHInteractSubsystem) and in the tram she sits the same way; there the seat may carry her
 * along. On a bed she sits down at its side first, and lies down from there.
 */
UCLASS(ClassGroup = (DragonsHeaven), meta = (BlueprintSpawnableComponent))
class MYPROJECT_API UDHRestComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UDHRestComponent();

	/** A_Avocet_Rest_<name>, by name: Sit_In, Sit_A .. Sit_D, Wall_In, Wall_A, Wall_B, Rail_In, Rail_A, Rail_B, Stand_A, Stand_B. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Rest") TMap<FName, TObjectPtr<UAnimSequence>> Clips;
	/** How far from her something may be, cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Rest") float Reach = 230.f;

	/** Once a frame from the pawn that has the keys. True while her body is not the player's to move. */
	bool Drive(APlayerController* Player, float Ahead, float Side, float DeltaTime);
	/** Looks for something and goes there; false when nothing suits. bStand: failing all else she folds her arms where she is. */
	UFUNCTION(BlueprintCallable, Category = "Rest") bool Settle(bool bStand = true);
	/** Goes to this seat and no other, and sits down; on a bed at its side. False when there is no way to it or no room. */
	bool SitOn(const FDHSeatFound& Seat);
	/** From sitting on a bed to lying in it, and back. */
	UFUNCTION(BlueprintCallable, Category = "Rest") bool LieDown();
	UFUNCTION(BlueprintCallable, Category = "Rest") void SitUp();
	UFUNCTION(BlueprintPure, Category = "Rest") bool IsLying() const { return Phase == EPhase::Lie; }
	UFUNCTION(BlueprintPure, Category = "Rest") bool IsOnBed() const { return Phase != EPhase::None && Place.bBed; }
	/** While she sleeps no key gets her up; a blow does. */
	void SetAsleep(bool bOn) { bAsleep = bOn; }
	/** Up again; at once when something hits her. */
	UFUNCTION(BlueprintCallable, Category = "Rest") void Rise(bool bAtOnce = false);
	UFUNCTION(BlueprintCallable, Category = "Rest") void ChangePose(int32 Way);
	UFUNCTION(BlueprintPure, Category = "Rest") bool IsResting() const { return Phase != EPhase::None; }
	/** Seated or leaning, with the way there behind her. */
	UFUNCTION(BlueprintPure, Category = "Rest") bool IsSettled() const { return Phase == EPhase::Hold; }
	/** For tests: what she is doing, on what, in which pose. */
	UFUNCTION(BlueprintPure, Category = "Rest") FString Report() const;
	const FDHRestPose& GetPose() const { return Pose; }
	/** For somebody who is not the player: whoever leads him sets the pose. */
	FDHRestPose& EditPose() { return Pose; }
	/** 0 standing, 1 settled: the view draws in by this. */
	float GetShare() const { return Share; }
	EDHRest GetKind() const { return Place.Kind; }

	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	enum class EPhase : uint8 { None, Go, Turn, In, Hold, Back, Out, Down, Lie, Up };
	struct FPlace
	{
		EDHRest Kind = EDHRest::None;
		/** Where she stands before it, on the ground, and which way she faces there. */
		FVector Stand = FVector::ZeroVector;
		float Yaw = 0.f;
		/** What the clip's own seat, wall or railing would have to be moved by. */
		FVector Hips = FVector::ZeroVector;
		float Arms = 0.f;
		/** The middle of the seat, and how far she turns on it once she sits: a stool at a table is mounted from the side. */
		FVector Seat = FVector::ZeroVector;
		float Swivel = 0.f;
		int32 Spot = -1;
		/** A point on the way, when the straight way is blocked. */
		bool bVia = false;
		FVector Via = FVector::ZeroVector;
		/** What carries the seat, when it can move, and where it was when the places above were true. */
		TWeakObjectPtr<USceneComponent> Base;
		FTransform Was = FTransform::Identity;
		int32 Tram = -1;
		/** A bed: how much further in she lies than she sits, cm, and whether the pillow is on her left while she sits at its side. */
		bool bBed = false, bHeadLeft = false;
		float Deeper = 0.f;
	};
	bool FindSeat(FPlace& Out) const;
	/** A place before this seat where she can stand and get to. */
	bool Before(const FVector& At, float Yaw, float Height, TArrayView<const float> Turns, bool bStool, FPlace& Out) const;
	bool Before(const FDHSeatFound& Seat, FPlace& Out) const;
	bool FindShape(FPlace& Out) const;
	void Take(const FPlace& P);
	/** Goes along with whatever carries the seat. */
	void Carry(APlayerController* Player);
	/** Ground under a point, and whether she could stand there. */
	bool Fits(FVector& Feet) const;
	bool Way(FPlace& P) const;
	bool Free(const FVector& From, const FVector& To) const;
	void Play(const TCHAR* Name, bool bLoop, float Over, float From = 0.f);
	void Begin(EPhase Next);
	void Finish();
	int32 Poses() const;
	const TCHAR* Family() const;
	void Swing(float Angle);
	ACharacter* Body() const;

	FPlace Place;
	FDHRestPose Pose;
	EPhase Phase = EPhase::None;
	float Clock = 0.f, CrossSpeed = 3.f, Share = 0.f, Turned = 0.f, FirstYaw = 0.f, NextPose = 30.f, LastHealth = 0.f, Speed[2] = {1.f, 1.f};
	int32 Which = 0;
	bool bPassed = false, bAsleep = false;
	/** The view is brought round to the open side while she leans back on a wall, unless the player turns it. */
	float ViewYaw = 0.f, ViewGoal = 0.f;
	bool bView = false;
};
