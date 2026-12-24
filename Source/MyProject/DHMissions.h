// The guild's work. What there is stands in Content/DragonsHeaven/Data/missions.json: a mission is a place, somebody in the way, and a few
// steps of plain kinds (go there, fell them, clear it, search it, watch it, take something, get away, hold it). The board at the guild
// shows some of them; one is taken on at a time, is written into the save, and pays when its last step is done.

#pragma once

#include "CoreMinimal.h"
#include "DHEncounters.h"
#include "DHProgress.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHMissions.generated.h"

class AHUD;
class UCanvas;

USTRUCT()
struct FDHStepDef
{
	GENERATED_BODY()

	/** Go, Fell, Clear, Search, Watch, Take, Leave, Hold. */
	UPROPERTY() FName Kind;
	/** {place} stands for the name of the place. */
	UPROPERTY() FText Text;
	/** Metres. For Go how near is there, for Leave how far is away, for Search how far things lie about, for Hold and Watch how far off is still there. */
	UPROPERTY() float Radius = 100.f;
	/** Watching from nearer than this counts for nothing. */
	UPROPERTY() float Near = 0.f;
	UPROPERTY() float Seconds = 0.f;
	UPROPERTY() int32 Number = 1;
	UPROPERTY() FName Group;
	/** They come for her; they walk a round. */
	UPROPERTY() bool bHunts = false;
	UPROPERTY() bool bPatrols = false;
	/** What is searched or taken, by its name in the city's kit, and what lies in the middle. */
	UPROPERTY() FString Piece;
	UPROPERTY() FString Centre;
	UPROPERTY() TArray<FName> Waves;
};

USTRUCT()
struct FDHMissionDef
{
	GENERATED_BODY()

	UPROPERTY() FName Id;
	UPROPERTY() FName Category;
	UPROPERTY() FText Name;
	UPROPERTY() FText Text;
	UPROPERTY() FName Faction;
	/** How hard, 1 to 5. */
	UPROPERTY() int32 Level = 1;
	/** Street, Hold (a gang's), Desert, or Camp. */
	UPROPERTY() FName Place;
	UPROPERTY() int32 Tier = 0;
	UPROPERTY() FName Camp;
	/** Metres from the middle of the city. */
	UPROPERTY() float Near = 900.f;
	UPROPERTY() float Far = 1800.f;
	UPROPERTY() TArray<FDHStepDef> Steps;
	/** What is read when each thing is searched. */
	UPROPERTY() TArray<FText> Finds;
	/** Which stage stands there. */
	UPROPERTY() FName Pieces;
	/** It is over when they have noticed her. */
	UPROPERTY() bool bQuiet = false;
	/** Seconds for all of it; 0: as long as it takes. */
	UPROPERTY() float Limit = 0.f;
	UPROPERTY() int32 Marks = 0;
	UPROPERTY() int32 Xp = 0;
	UPROPERTY() TMap<FName, int32> Items;
	UPROPERTY() int32 Standing = 1;
	/** A story of stories.json: then there are no steps here; it begins when the paper is taken, and the pay comes when it has ended well. Once only. */
	UPROPERTY() FName Story;
	/** Missions that must have been done before. */
	UPROPERTY() TArray<FName> Needs;
	/** What the guild wants to see before it hands the paper over; until then it hangs there, and says what is missing. Level: hers. Known: her standing with the guild. Raised: how often she has improved parts of her machines. */
	UPROPERTY() int32 AskLevel = 0;
	UPROPERTY() int32 AskKnown = 0;
	UPROPERTY() int32 AskRaised = 0;
};

USTRUCT()
struct FDHCategoryDef
{
	GENERATED_BODY()

	UPROPERTY() FName Id;
	UPROPERTY() FText Name;
};

USTRUCT()
struct MYPROJECT_API FDHMissionBook
{
	GENERATED_BODY()

	UPROPERTY() TArray<FDHCategoryDef> Categories;
	UPROPERTY() TArray<FDHMissionDef> Missions;
	/** How many papers hang on the board. */
	UPROPERTY() int32 Board = 6;
	TMap<FName, TArray<FDHPiece>> Sets;

	static const FDHMissionBook& Get();
	const FDHMissionDef* Mission(FName Id) const { return Missions.FindByPredicate([Id](const FDHMissionDef& D) { return D.Id == Id; }); }
	FText CategoryName(FName Id) const;
};

/** One paper on the board: the mission, and where it would be this time. */
struct FDHOffer
{
	const FDHMissionDef* Def = nullptr;
	FDHMissionRecord As;
};

UCLASS()
class MYPROJECT_API UDHMissionSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHMissionSubsystem, STATGROUP_Tickables); }
	static UDHMissionSubsystem* Get(const UObject* Context);

	/** What hangs on the board now. */
	TArray<FDHOffer> Offers() const;
	/** How many more there are that nobody would give her yet. */
	int32 Withheld() const;
	const FDHMissionDef* Active() const;
	const FDHMissionRecord& Record() const;
	bool TakeOn(const FDHOffer& Offer);
	UFUNCTION(BlueprintCallable, Category = "DH|Missions") void GiveUp();
	/** The line that says what is to be done, and a second one with how far it has got. */
	FText Task(FText& Second) const;
	FText StepText(const FDHMissionDef& Def, int32 Step, const FText& Place) const;
	static FText Rank(int32 Standing, int32& Next);
	/** What she still lacks before the guild gives her this one, in words; empty if nothing. Only the desk asks: Take and TakeOn do not. */
	FText Lacks(const FDHMissionDef& D) const;

	bool HasPrompt() const { return !Prompt.IsEmpty(); }
	bool HandleUseKey();
	void AddMarks(TArray<struct FDHMapMark>& Out) const;

	/** Begins a main mission at once, whatever the guild thinks of it, and whether or not it has been done before; at this state of its story, or from the beginning. What she was on is ended first, and she is got out of seat and machine. */
	UFUNCTION(BlueprintCallable, Category = "DH|Missions") bool StartAt(FName Id, FName State);
	/** Why that cannot be done at this moment, for the player to read; empty when it can. */
	FText WhyNotStart() const;
	/** For tests: takes one on by its name; where it is; what is going on; opens the board. */
	UFUNCTION(BlueprintCallable, Category = "DH|Missions") bool Take(FName Id);
	UFUNCTION(BlueprintCallable, Category = "DH|Missions") FVector WhereNow() const { return bGrounded ? Ground : FVector(Record().At, 0.f); }
	UFUNCTION(BlueprintCallable, Category = "DH|Missions") FString Report() const;
	UFUNCTION(BlueprintCallable, Category = "DH|Missions") void OpenBoard();
	/** For tests: ends the step she is at as if it were done. */
	UFUNCTION(BlueprintCallable, Category = "DH|Missions") void Skip() { Advance(); }

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }

private:
	struct FThing { FVector At = FVector::ZeroVector; bool bDone = false; };

	const FDHStepDef* Step() const;
	bool Choose(const FDHMissionDef& D, int32 Seed, FDHMissionRecord& Out) const;
	bool MayHave(const FDHMissionDef& D) const;
	void Resume();
	void Clean();
	void SetUp();
	void Begin();
	void Advance();
	void Complete();
	void Fail(const FText& Why);
	int32 Place(FName Group, const FVector& At, bool bHunts, bool bPatrols);
	int32 LeftOf() const;
	bool IsAlarmed() const;
	void SiteCleared(const FDHSite& S);
	void Reach(const APawn* Me);
	void OnHud(AHUD* Hud, UCanvas* Canvas);
	void Died(AActor* Victim, AActor* Causer, AController* By);

	/** One mission makes room for another: nobody has failed. */
	bool bMakesRoom = false;
	bool bLive = false, bGrounded = false, bStaged = false, bCity = false;
	FVector Ground = FVector::ZeroVector;
	TArray<int32> Forces;
	TArray<FThing> Things;
	TArray<TWeakObjectPtr<ADHCityCell>> Stage, Old;
	int32 Wave = 0;
	float Clock = 0.f, Whole = 0.f, Alarm = 0.f, Away = 0.f, SinceTurn = 0.f, SinceLook = 0.f;
	/** What F would do here. */
	FText Prompt, About;
	FName Desk;
	int32 AtThing = -1;
	/** The large words when something has been finished or lost. */
	FText Banner, BannerTwo;
	double BannerAt = -100.0;
	double StepAt = 0.0;
	/** The story this paper is about has come to its end, or she has given it up. */
	void StoryOver(bool bWon);
	FDelegateHandle HudHandle, SiteHandle, FelledHandle, NewHandle;
};
