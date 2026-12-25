// Two bodies in one movement, on one clock: a throw, a sweep, a gun wrenched away. Both are drawn in one frame, the one of whoever it is
// done to, and that frame is carried by whatever he stands on, so that hands stay where they were drawn even on a flying deck.
// Content/DragonsHeaven/Data/pairs.json says for each of them how the two stand, what happens when, and how he is let go.
// Agent 6, for the combat redesign: SYSTEM_ARCHITECTURE.md, section 15.

#pragma once

#include "CoreMinimal.h"
#include "Engine/EngineBaseTypes.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHPair.generated.h"

class ACharacter;
class UAnimSequence;

/** As it was drawn. Everything in the frame of whoever it is done to: X the way he faces, Y to his right, cm; Z is a turn in degrees. */
struct FDHPairDef
{
	FName Name;
	float Length = 0.f, Rate = 60.f;
	/** Where whoever does it stands, Rate times a second, and where he himself does if he walks; empty: he stays at the middle. */
	TArray<FVector> Track, His;
	/** Seconds: Grab, Blow, Slam ... */
	TMap<FName, float> Marks;
	/** The second he is let go at; 0 is the end of the clip. */
	float Let = 0.f;
	/** The way he has then, X ahead, Y right, Z up, cm/s: on top of what his limbs have from the movement itself. */
	FVector LetSpeed = FVector::ZeroVector;
	/** He keeps his feet, and goes over into this stagger. */
	bool bFeet = false;
	FName After;
	/** Ground they need, beside the way of whoever does it. */
	TArray<FVector2D> Room;

	FVector At(const TArray<FVector>& Way, float Seconds) const;
};

/** What the caller may bend. */
struct FDHPairWish
{
	/** Degrees the whole thing is turned on the spot between two seconds of the clip: towards the man he is to be thrown into. */
	float Turn = 0.f, TurnFrom = 0.f, TurnTo = 0.f;
	/** The place is moved by this while they come together, at most 40 cm: so that a wall is where it was drawn. */
	FVector Slide = FVector::ZeroVector;
	/** At each mark, and once at the end: Done, Let, Struck, Fell, Gone or what Break was given. He is still held when a mark comes. */
	TFunction<void(FName Mark)> OnMark;
	TFunction<void(FName Why)> OnOver;
};

DECLARE_MULTICAST_DELEGATE_FourParams(FDHPaired, ACharacter* /*Lead*/, ACharacter* /*Follow*/, FName /*Pair*/, FName /*Mark*/);

/** Its own place in the frame: after the feet of both, before their poses. */
struct FDHPairTick : public FTickFunction
{
	class UDHPairSubsystem* Pairs = nullptr;
	virtual void ExecuteTick(float DeltaTime, ELevelTick TickType, ENamedThreads::Type CurrentThread, const FGraphEventRef& MyCompletionGraphEvent) override;
	virtual FString DiagnosticMessage() override { return TEXT("DHPair"); }
	virtual FName DiagnosticContext(bool bDetailed) override { return TEXT("DHPair"); }
};

UCLASS()
class MYPROJECT_API UDHPairSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	static UDHPairSubsystem* Get(const UObject* World);
	/** The drawn pair, or none. Read again from the file with dh.PairsReload. */
	static const FDHPairDef* Find(FName Name);

	/** Whether it can begin now: both on their feet and free, near enough to where it was drawn (45 cm, 50 degrees), ground and room for both
	 *  all the way. Why says what is in the way, for the log and for tests. */
	bool Fits(const ACharacter* Lead, const ACharacter* Follow, FName Name, const FDHPairWish& Wish = FDHPairWish(), FString* Why = nullptr) const;
	/** Begins it. He stays alive: what happens to him is up to whoever listens to the marks. */
	bool Begin(ACharacter* Lead, ACharacter* Follow, FName Name, const FDHPairWish& Wish = FDHPairWish());
	/** Ends it where it is: someone off his feet falls from there, someone on them has them back. */
	void Break(const ACharacter* Either, FName Why);
	/** Both hold still for so long, as a blow lands. */
	void Hold(const ACharacter* Either, float Seconds);

	/** Goes over into another pair at the same second, while the two were drawn alike until here (Tussle and TussleLost, until 0.92):
	 *  so that what she does during it settles how it ends. The marks of the new one follow. */
	UFUNCTION(BlueprintCallable, Category = "Pair") bool Switch(const ACharacter* Either, FName Name);
	/** The pair the two are in now, or none. */
	FName Which(const ACharacter* Either) const;
	bool IsIn(const ACharacter* Either) const { return Of(Either) != INDEX_NONE; }
	/** The other one, or none. */
	ACharacter* Other(const ACharacter* Either) const;
	/** Seconds into the clip, below 0 while they come together. */
	float Clock(const ACharacter* Either) const;
	/** What the animation shows of it: the clip, where it is, and how much of it. */
	const UAnimSequence* Pose(const ACharacter* Who, float& Time, float& Weight) const;

	/** For tests: puts him where it was drawn and begins it; empty when it went, otherwise what is in the way. */
	UFUNCTION(BlueprintCallable, Category = "Pair") FString Play(ACharacter* Lead, ACharacter* Follow, FName Name, float Turn = 0.f, bool bPut = true);
	/** For tests: which pair, how far, the marks so far and how it ended. */
	UFUNCTION(BlueprintPure, Category = "Pair") FString Says() const { return Said; }

	/** Every mark of every pair, and Begin and End. */
	FDHPaired OnMark;

	virtual void OnWorldBeginPlay(UWorld& World) override;
	virtual void Deinitialize() override;
	void Run(float Dt);

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type Type) const override { return Type == EWorldType::Game || Type == EWorldType::PIE; }

private:
	struct FOne
	{
		TWeakObjectPtr<ACharacter> Who;
		const UAnimSequence* Clip = nullptr;
		/** From where he came into it, in the frame: cm and degrees. */
		FVector From = FVector::ZeroVector;
		float Weight = 0.f, Fade = 0.2f;
		/** His component's own ticking, to be given back. */
		bool bBrain = false, bGun = false;
	};
	struct FPair
	{
		const FDHPairDef* Def = nullptr;
		FDHPairWish Wish;
		FOne One[2];
		/** The frame, on what he stands on. */
		TWeakObjectPtr<UPrimitiveComponent> On;
		FVector At = FVector::ZeroVector;
		float Yaw = 0.f;
		float Time = 0.f, Into = 0.15f, Still = 0.f, Since = 0.f;
		/** He is let go while she still follows through; then she is done as well. */
		bool bLoose = false, bOver = false;
	};
	int32 Of(const ACharacter* Who) const;
	FTransform Frame(const FPair& P) const;
	void Place(FPair& P, int32 Which) const;
	void Tell(FPair& P, FName Mark);
	/** He has himself back. Drop: he falls from where he is; otherwise he is on his feet, in the stagger After if there is one. */
	void Release(FPair& P, FName Why, bool bDrop, FName After);
	/** She has herself back, and he if he was still held. */
	void End(int32 Which, FName Why, bool bDrop);
	void Wake(FOne& One, float Fade) const;
	void Order(FPair& P, bool bOn);
	static bool OffFeet(const ACharacter& Who);

	UPROPERTY(Transient) TMap<FName, TObjectPtr<UAnimSequence>> Clips;
	UAnimSequence* Clip(const TCHAR* Kind, FName Name) const;
	TArray<TUniquePtr<FPair>> Pairs;
	FDHPairTick Tick;
	FString Said;
};
