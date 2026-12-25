// Going unnoticed, for the player on foot: down low and up again with a key, and what can be done from there. Somebody who does not know of
// her is taken down from behind with an arm round his neck; whoever lies about is picked up, carried off and laid down where nobody looks.
// Kneeling at a lock and crawling in a shaft are shown here too, but UDHLockSubsystem and UDHVentSubsystem say when.
// Who sees and hears her is the business of UDHStealthSubsystem. The clips are drawn in ArtCollection/Tools/av_sneak.py.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DHStealth.h"
#include "DHSneakComponent.generated.h"

class ADHAvocet;
class ADHFighter;
struct FDHTaking;
class APlayerController;
class UAnimSequence;
struct FDHUse;

/** What the figure shows of it: read by UDHAvocetAnimInstance once a frame. */
struct FDHSneakPose
{
	struct FLayer
	{
		const UAnimSequence* Clip = nullptr;
		float Time = 0.f, Weight = 0.f;
		bool bLoop = true;
	};
	/** The clip that is wanted and those still fading out under it. */
	FLayer Layer[4];
	float Weight = 0.f;
	/** How much of it lies or crawls, and how much is something the hands and the eyes are busy with. */
	float Flat = 0.f, Busy = 0.f;
};

UENUM(BlueprintType)
enum class EDHSneak : uint8 { None, Take, Lift, Haul, Lay, Lock, Shaft, Climb, Work, Ledge };

UCLASS(ClassGroup = (DragonsHeaven), meta = (BlueprintSpawnableComponent))
class MYPROJECT_API UDHSneakComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UDHSneakComponent();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** A_Avocet_Sneak_<name>, by name: Idle, Go, Crawl, CrawlIdle, In, Lock, Climb, Take, Taken, Haul, HaulGo, Lift, Hauled, Lain, Open, Search, PullUp, Vault, Scurry;
	 *  and in pairs TakeHold and TakenHold, TakeKick and TakenKick, TakeThrow and TakenThrow, and so on for each name in the table of ways. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sneak") TMap<FName, TObjectPtr<UAnimSequence>> Clips;
	/** cm per second: down low, down low and slowly, and with somebody over her shoulder. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sneak") float LowSpeed = 165.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sneak") float SlowSpeed = 85.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sneak") float HaulSpeed = 135.f;
	/** How far behind him she stands to take him down, as the two clips were drawn, cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sneak") float Behind = 34.f;
	/** Where the feet of one who is carried would be if he stood: ahead of her, to her right and above the ground, cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sneak") FVector HaulAt = FVector(12.f, 16.f, 46.f);
	/** Where the view is while she crawls: ahead of the middle of her, to her right and above the floor of the shaft, cm. Over her back and under
	 * the ceiling: behind her there is no room for it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sneak") FVector ShaftEye = FVector(-40.f, 0.f, 92.f);

	/** Once a frame from the pawn that has the keys. True while her body is not the player's to move in the ordinary way. */
	bool Drive(APlayerController* Player, float Ahead, float Side, float DeltaTime);
	/** How fast she may go, given what she would do otherwise. */
	float LimitSpeed(float Want, bool bSlowly) const;
	/** Where the view stands, when this has a say in it. */
	void View(float& Length, FVector& Offset) const;

	/** Down on bent knees at this moment, not only meant to be. */
	UFUNCTION(BlueprintPure, Category = "Sneak") bool IsLow() const { return bLow && bShown; }
	UFUNCTION(BlueprintCallable, Category = "Sneak") void SetLow(bool bOn) { bLow = bOn; }
	/** In a shaft: nobody sees her there. */
	UFUNCTION(BlueprintPure, Category = "Sneak") bool IsAway() const { return Mode == EDHSneak::Shaft && bInside; }
	UFUNCTION(BlueprintPure, Category = "Sneak") EDHSneak GetMode() const { return Mode; }
	bool IsLaden() const { return Mode == EDHSneak::Haul || Mode == EDHSneak::Lift || Mode == EDHSneak::Lay; }

	UFUNCTION(BlueprintCallable, Category = "Sneak") bool Take(ADHFighter* Who);
	UFUNCTION(BlueprintCallable, Category = "Sneak") bool PickUp(ADHFighter* Who);
	/** At once: she lets go of him where she stands. */
	UFUNCTION(BlueprintCallable, Category = "Sneak") bool LayDown(bool bAtOnce = false);

	/** Goes there, kneels and works at something until told to stop, or until she is hit. */
	bool Kneel(const FDHSpot& At);
	/** The same for any other work with her hands: whoever asked for it says which clip shows, and how much of it is over. */
	bool Work(const FDHSpot& At);
	void Working(FName Clip, float Share) { WorkClip = Clip; WorkShare = Share; }
	/** For whoever moves her through a shaft himself. bNow: she is in it already and does not climb in first. */
	bool EnterShaft(bool bNow);
	/** How she is shown there: 0 to 1 on the way in from standing low, and how fast she crawls, cm per second, backwards below 0. */
	void InShaft(float In, float Speed) { ShaftIn = In; ShaftSpeed = Speed; }
	/** On a ladder, moved by whoever has it; and how fast she goes up, cm per second. */
	bool EnterClimb();
	void Climbing(float Speed) { ShaftSpeed = Speed; }
	/** Up onto something: UDHClimbComponent has found the edge and moves her. */
	bool EnterLedge();
	/** The eye leaves her and looks from a place of its own: out through the bars at the end of a shaft. Share: how far it has gone there. */
	void SetPeek(const FVector& Eye, float Share) { PeekAt = Share > 0.f ? Eye : PeekAt; Peek = Share; }
	/** What the keys want of her while she is not hers to move: ahead and to the right, -1 to 1. */
	FVector2D GetWish() const { return Wish; }
	/** Whatever she is at ends. She is on her feet again, and low if she was. */
	UFUNCTION(BlueprintCallable, Category = "Sneak") void Stop();

	/** The one behind whom she could step up now, or none. */
	ADHFighter* Open() const;
	const FDHSneakPose& GetPose() const { return Pose; }
	UFUNCTION(BlueprintPure, Category = "Sneak") FString Report() const;

private:
	ADHAvocet* Her() const;
	FVector Feet() const;
	void Begin(EDHSneak To);
	void Offers(const ADHAvocet& A, const FVector& At, TArray<FDHUse>& Out);
	void Show(FName Name, float DeltaTime, float Rate, bool bLoop = true, float Blend = 5.f);
	/** Sets the time of a clip instead of letting it run. */
	void ShowAt(FName Name, float Share, float DeltaTime);
	UAnimSequence* Clip(FName Name) const;
	/** Where he would be over her shoulder just now, as the place of his actor. */
	FTransform OnShoulder(const ADHFighter& Who) const;
	/** Free ground before her to lay somebody down on. */
	bool Ground(FVector& Out) const;
	void Loose(bool bOn);
	/** One of the ways there is room for around him, and not the last one again. */
	const FDHTaking* Choose(const ADHFighter& Who) const;
	/** Something solid and upright he faces, within reach of a push; Off: cm more than it was drawn. */
	bool WallAhead(const ADHFighter& Who, float& Off) const;
	/** The ground ends before him, deep enough, and nothing stands in the way: how much further off than it was drawn. */
	bool EdgeAhead(const ADHFighter& Who, float& Off) const;
	void Taking(ADHFighter& Who, float DeltaTime);
	/** What she stands on, when it is something that can move. */
	USceneComponent* Floor() const;

	FDHSneakPose Pose;
	EDHSneak Mode = EDHSneak::None;
	bool bLow = false, bShown = false, bInside = false, bHasHim = false;
	float Clock = 0.f, ShaftIn = 0.f, ShaftSpeed = 0.f, Shown = 0.f, WasHit = 100.f;
	TWeakObjectPtr<ADHFighter> Him;
	FTransform HimWas;
	FDHSpot From, Goal;
	const FDHTaking* How = nullptr;
	const FDHTaking* Last = nullptr;
	/** Seconds she needs to come up to him before the clips begin. */
	float Reaches = 0.f;
	/** How much further than drawn the wall is he is thrown at, cm, and when he goes that way, seconds. */
	float Further = 0.f;
	FVector PeekAt = FVector::ZeroVector;
	float Peek = 0.f, Over = 0.f;
	FVector2D Wish = FVector2D::ZeroVector;
	FName WorkClip;
	float WorkShare = 0.f;
	/** The way up over an edge is still fading out: the view takes no notice of it. */
	bool bLedged = false;
};
