// Taking cover, for the player on foot. The key asks for it: she goes to the wall, the crate or the parapet she is looking at and gets
// behind it, on one knee when it is low, with her back to it when it is high. She keeps to it while she moves along, goes round its
// corners, and comes out only to look or to shoot: over the top of something low, round the end of something high, and back again when
// the key is let go. The world needs no marks for it; everything is felt with traces. The clips are drawn in ArtCollection/Tools/av_cover.py.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DHCoverComponent.generated.h"

class ADHAvocet;
class APlayerController;
class UAnimSequence;

/** What the figure shows of it: read by UDHAvocetAnimInstance once a frame. */
struct FDHCoverPose
{
	/** The clip that is wanted and those still fading out under it. */
	struct FLayer
	{
		const UAnimSequence* Clip = nullptr;
		float Time = 0.f, Weight = 0.f;
	};
	FLayer Layer[4];
	/** How the right arm holds a gun meanwhile; none with anything else in hand. */
	const UAnimSequence* Gun = nullptr;
	/** How much of all this shows, and how much of it is her back against a wall, which holds her coat. */
	float Weight = 0.f, High = 0.f;
	/** How much higher this wall is than the one the clips were drawn for, cm. */
	float Hips = 0.f;
};

UCLASS(ClassGroup = (DragonsHeaven), meta = (BlueprintSpawnableComponent))
class MYPROJECT_API UDHCoverComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UDHCoverComponent();
	/** After she has been moved: a wall on something that moves, a ship, has gone along with her. */
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** A_Avocet_Cover_<name>, by name: Low_L, LowGo_L, LowPeek_L, High_L, HighGo_L, HighPeek_L, the same with _R, and Gun. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cover") TMap<FName, TObjectPtr<UAnimSequence>> Clips;
	/** How far off something may be, cm: standing or walking, and at a run. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cover") float Reach = 190.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cover") float RunReach = 340.f;
	/** Lower than this is no cover; up to LowTop she kneels behind it; up to OverTop she shoots over it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cover") float LeastTop = 72.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cover") float LowTop = 130.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cover") float OverTop = 122.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cover") float LowSpeed = 150.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cover") float HighSpeed = 135.f;
	/** How far she goes along a wall by herself to shoot or look round its end, cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cover") float EndReach = 170.f;

	/** Gets behind whatever is nearest to where she is going or looking. False when there is nothing. */
	UFUNCTION(BlueprintCallable, Category = "Cover") bool Take();
	UFUNCTION(BlueprintCallable, Category = "Cover") void Leave();
	/** Called every frame by her own Tick, before she is moved. Move is where the player wants her to go. True while the cover has her. */
	bool Drive(APlayerController* Player, const FVector& Move, float DeltaTime);

	UFUNCTION(BlueprintPure, Category = "Cover") bool IsIn() const { return Phase != EPhase::None; }
	/** Out of it far enough to raise the gun. */
	UFUNCTION(BlueprintPure, Category = "Cover") bool IsReady() const { return bReady; }
	UFUNCTION(BlueprintPure, Category = "Cover") bool IsLow() const { return bLow; }
	/** Looking over or round it, or shooting. */
	UFUNCTION(BlueprintPure, Category = "Cover") bool IsOut() const { return IsIn() && (bPeeks || bReady || Phase == EPhase::Out); }
	bool IsPeeking() const { return bPeeks; }
	/** The shoulder the view belongs over: 1 right, -1 left. */
	float GetSide() const { return Phase == EPhase::Out ? OutSide : Side; }
	/** How fast she may go now, cm per second. */
	float GetSpeed() const { return Speed; }
	/** The part of her that others see and shoot at. */
	FVector Middle() const;
	const FDHCoverPose& GetPose() const { return Pose; }
	/** For tests. */
	UFUNCTION(BlueprintPure, Category = "Cover") FString Report() const;

private:
	/** Going there or round a corner; behind it; stepped out past its end; on the way back. */
	enum class EPhase : uint8 { None, Go, In, Out, Back };
	struct FWall
	{
		/** Where the face meets the ground, which way it looks, and how high it is, cm. */
		FVector At = FVector::ZeroVector, Normal = FVector::ForwardVector;
		float Top = 0.f;
		/** How far from it she stands: further where it has a plinth or something leaning on it. */
		float Off = 37.f;
	};
	ADHAvocet* Her() const;
	FVector Feet() const;
	bool Line(FHitResult& Hit, const FVector& From, const FVector& To) const;
	/** Feels for a wall from somebody's feet in one direction. */
	bool Feel(const FVector& From, const FVector& Into, float Far, FWall& Out) const;
	/** How far the wall goes on beside her, up to Far; Way is 1 for her right as she looks at it. */
	float Along(float Way, float Far) const;
	bool Fits(FVector& Stand) const;
	/** Finds her a place to stand at a wall, a little further off when there is no room right at it. */
	bool Room(FWall& W, FVector& Stand) const;
	FVector Right() const { return FVector(Wall.Normal.Y, -Wall.Normal.X, 0.); }
	FVector StandAt(const FWall& W) const;
	void Settle(const FWall& W);
	bool Corner(float Way, float Left);
	/** Walks her to a place. True when she is there. */
	bool WalkTo(const FVector& Goal, float Pace);
	void Face(float DeltaTime);
	void Show(const TCHAR* Name, float DeltaTime, float Rate);

	/** What she stands on, and where that was a frame ago. */
	TWeakObjectPtr<class UPrimitiveComponent> Under;
	FTransform UnderAt;
	FDHCoverPose Pose;
	/** What stood in the way when the last thing she tried was no cover; for tests. */
	mutable FString Why;
	FWall Wall;
	EPhase Phase = EPhase::None;
	FVector Goal = FVector::ZeroVector, Via = FVector::ZeroVector, Home = FVector::ZeroVector;
	bool bVia = false, bLow = true, bReady = false, bPeeks = false, bPending = false, bRound = false;
	/** 1 when she faces to the right along it, -1 to the left; the wall is then at her left and at her right. */
	float Side = 1.f, OutSide = 1.f;
	/** Degrees the view still has to come round after her at a corner, and which way she was going there. */
	float Turn = 0.f, Onward = 0.f;
	float Clock = 0.f, Lost = 0.f, Away = 0.f, Pressing = 0.f, FireFor = 0.f, Speed = 0.f, Ends[2] = {0.f, 0.f}, TurnRate = 560.f;
};
