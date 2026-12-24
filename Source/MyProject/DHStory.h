// The order of a story. It knows nothing of ships, guards or machines: whoever sees something happen says so ("Landed"), and a state is
// left when everything it needs has been said, in whatever order, and in no other way. So nothing can begin before its time, nothing
// waits for a second hand, and there is only one place where a story can be written down and taken up again.
// The states stand in Content/DragonsHeaven/Data/stories.json.

#pragma once

#include "CoreMinimal.h"
#include "DHStoryNotes.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHStory.generated.h"

class ADHAvocet;
class AHUD;
class APlayerController;
class UCanvas;

USTRUCT()
struct FDHStoryState
{
	GENERATED_BODY()

	UPROPERTY() FName Id;
	/** Several states make one phase; only a name, for whoever wants to know it. */
	UPROPERTY() FName Phase;
	/** What is to be done, and a word more about it. Empty for a scene. */
	UPROPERTY() FText Text;
	UPROPERTY() FText Hint;
	UPROPERTY() TArray<FName> Needs;
	/** The state after this one; empty takes the next in the row. The last one ends the story. */
	UPROPERTY() FName Next;
	/** The story can be taken up again from here when she falls. */
	UPROPERTY() bool Keep = false;
	/** A long way on foot: wherever she stands unnoticed, far enough from the last place, becomes the place to begin again. Not for a state with a clock. */
	UPROPERTY() bool Trail = false;
	/** Written under the clock: "until landing". A clock is shown only in a state that has this. */
	UPROPERTY() FText Clock;
	/** A clock of the state's own, in seconds of play; 0 for one that somebody lends (SetClock). At its end the fact TimeUp is said. */
	UPROPERTY() float Seconds = 0.f;
	/** The name of the part that begins here, for whoever offers to begin in the middle (the missions page of the test bench); empty: it is not offered. */
	UPROPERTY() FText Part;
};

USTRUCT()
struct FDHStoryDef
{
	GENERATED_BODY()

	UPROPERTY() FName Id;
	UPROPERTY() FText Name;
	/** The order in which pages are given back: what stands on something else comes after it. Names that are not here come last. */
	UPROPERTY() TArray<FName> Restore;
	UPROPERTY() TArray<FDHStoryState> States;

	int32 Find(FName State) const { return States.IndexOfByPredicate([State](const FDHStoryState& S) { return S.Id == State; }); }
};

USTRUCT()
struct FDHStoryBook
{
	GENERATED_BODY()

	UPROPERTY() TArray<FDHStoryDef> Stories;

	static const FDHStoryBook& Get();
	const FDHStoryDef* Story(FName Id) const { return Stories.FindByPredicate([Id](const FDHStoryDef& S) { return S.Id == Id; }); }
};

UCLASS()
class MYPROJECT_API UDHStorySubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHStorySubsystem, STATGROUP_Tickables); }
	static UDHStorySubsystem* Get(const UObject* Context);

	/** False when another one is being played or there is none of that name. */
	UFUNCTION(BlueprintCallable, Category = "DH|Story") bool Begin(FName Story);
	/** Given up, or lost for good. */
	UFUNCTION(BlueprintCallable, Category = "DH|Story") void Abandon();
	/** Something has happened. May be said early, late, or twice; it stays true. */
	UFUNCTION(BlueprintCallable, Category = "DH|Story") void Say(FName Fact);
	/** It is not so any more. */
	UFUNCTION(BlueprintCallable, Category = "DH|Story") void Unsay(FName Fact);
	UFUNCTION(BlueprintPure, Category = "DH|Story") bool Has(FName Fact) const;

	/** The story, its state and phase; none when nothing is being played. */
	UFUNCTION(BlueprintPure, Category = "DH|Story") FName Story() const;
	UFUNCTION(BlueprintPure, Category = "DH|Story") FName State() const;
	UFUNCTION(BlueprintPure, Category = "DH|Story") FName Phase() const;
	const FDHStoryState* Row() const;
	/** Set up in this world, not only written down. */
	bool IsLive() const { return bLive && !bRestoring; }
	/** Pages are being given back: nobody plays an entrance or says what has been said long ago. */
	bool IsRestoring() const { return bRestoring; }
	/** She has fallen, or gone back; false while a saved game is taken up. */
	bool IsFallingBack() const { return bRestoring && bFromBack; }

	DECLARE_MULTICAST_DELEGATE_TwoParams(FOnState, FName /*Old: none at the beginning and after loading*/, FName /*New*/);
	FOnState OnState;
	/** Her feet are on the ground again, still in the dark: for whoever has to put her into something. */
	FSimpleMulticastDelegate OnPlaced;
	DECLARE_MULTICAST_DELEGATE_OneParam(FOnFact, FName);
	FOnFact OnFact;
	DECLARE_MULTICAST_DELEGATE_OneParam(FOnEnd, bool /*bWon*/);
	FOnEnd OnEnd;

	/** The number of the clock, from whoever has it. */
	void SetClock(TFunction<float()> SecondsLeft) { Lent = MoveTemp(SecondsLeft); }
	/** Below 0 without a clock. */
	UFUNCTION(BlueprintPure, Category = "DH|Story") float SecondsLeft() const;

	/** Back to the last state that can be gone back to, in the dark for a moment. Falling does this by itself. */
	UFUNCTION(BlueprintCallable, Category = "DH|Story") void FallBack();
	/** A scene has the camera: nothing is written down meanwhile, and she cannot be sent back. */
	void SetScene(bool bOn);
	bool IsScene() const { return bScene; }

	/** Something that moves with people in it. Holds: is this point of the world in it? */
	void LendSpace(FName Name, TWeakObjectPtr<USceneComponent> Frame, TFunction<bool(const FVector&)> Holds);
	/** Puts her somewhere when the state is taken up from its beginning and not from where she stood: a place for a checkpoint. */
	void SetPlace(FName Space, const FVector& At, float Yaw);

	/** A page of the notes, any struct of ours: Write is asked whenever they are written, Read gets it back after loading or falling. */
	template <class T>
	void Keep(FName Key, TFunction<T()> Write, TFunction<void(const T&)> Read)
	{
		Register(Key, [Write](FInstancedStruct& P) { P = FInstancedStruct::Make<T>(Write()); },
			[Read](const FInstancedStruct& P) { if (const T* Page = P.GetPtr<T>()) { Read(*Page); } });
	}
	void Forget(FName Key) { Pages.Remove(Key); }
	/** Writes down the moment now, when it can be. */
	UFUNCTION(BlueprintCallable, Category = "DH|Story") bool Note();

	/** Whoever plays a story can put her into the middle of it: everything as it is at the beginning of this state, and her in the right place. */
	void LendParts(FName Story, TFunction<bool(FName)> Start) { Parts.Add(Story, MoveTemp(Start)); }
	/** The story that has just begun goes on from this state; without somebody who knows how, only what has been said is said. */
	bool StartAt(FName State);
	/** For tests: everything up to this state has happened. */
	UFUNCTION(BlueprintCallable, Category = "DH|Story") bool Jump(FName State);
	UFUNCTION(BlueprintPure, Category = "DH|Story") FString Report() const;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }

private:
	struct FPage { TFunction<void(FInstancedStruct&)> Write; TFunction<void(const FInstancedStruct&)> Read; };
	struct FSpace { TWeakObjectPtr<USceneComponent> Frame; TFunction<bool(const FVector&)> Holds; };
	void Register(FName Key, TFunction<void(FInstancedStruct&)> Write, TFunction<void(const FInstancedStruct&)> Read);
	FDHStoryRecord* Record() const;
	const FDHStoryDef* Def() const;
	APlayerController* Player() const;
	ADHAvocet* Her() const;
	bool MayNote() const;
	void Fill(FDHStoryNotes& N) const;
	/** On a long way: is this a good place to come back to? */
	bool IsGoodPlace() const;
	bool BetterBefore(const FDHStoryNotes& Before, const FDHStoryNotes& Now) const;
	/** Goes on as far as what has been said allows. */
	void Advance();
	void Enter(FName Old);
	/** Darkness first, then the pages, then her place, then light. */
	void TakeUp(bool bBack, float Over);
	void GiveBack();
	void Settle(float DeltaSeconds);
	void Fade(float A, float B, float Over) const;
	void Close(bool bWon);
	void OnHud(AHUD* Hud, UCanvas* Canvas);

	TMap<FName, FPage> Pages;
	TMap<FName, FSpace> Spaces;
	TMap<FName, TFunction<bool(FName)>> Parts;
	TFunction<float()> Lent;
	/** Pages nobody has asked for yet, and the place somebody has named for the state now beginning. */
	TSet<FName> Owed;
	TOptional<FDHStoryNotes> Named;
	enum class EDark : uint8 { None, Falls, Dark };
	EDark Dark = EDark::None;
	bool bLive = false, bRestoring = false, bScene = false, bAdvancing = false, bFromBack = false, bFell = false;
	float InDark = 0.f, SinceNote = 0.f, SinceTrail = 0.f, InScene = 0.f;
	FDelegateHandle HudHandle, NewHandle, EndHandle;
};
