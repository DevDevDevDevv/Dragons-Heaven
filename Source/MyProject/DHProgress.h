// How far everybody has come, kept in three books that know nothing of each other's pages: the player's own (belongings, level, deeds),
// the machines' (what is owned, fitted, being built) and the world's (what has been found out, who trusts whom, what hour it is).
// They speak to each other through a few plain calls and delegates. UDHSaveSubsystem writes all three to one file.

#pragma once

#include "CoreMinimal.h"
#include "Containers/Ticker.h"
#include "DHCatalogue.h"
#include "DHHomeKeep.h"
#include "DHStoryNotes.h"
#include "GameFramework/SaveGame.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "DHWardrobeData.h"
#include "DHProgress.generated.h"

/** Something was felled: a person, a mech, a vehicle. Whoever keeps count of such things listens here. */
struct MYPROJECT_API FDHFeats
{
	DECLARE_MULTICAST_DELEGATE_ThreeParams(FFelled, AActor* /*Victim*/, AActor* /*Causer*/, AController* /*By*/);
	static FFelled& OnFelled();
	/** The player's own doing, on foot or aboard anything. */
	static bool IsPlayers(const AActor* Causer, const AController* By);
};

// ---------------------------------------------------------------------------------------------- what is written down
USTRUCT()
struct FDHPlayerRecord
{
	GENERATED_BODY()

	UPROPERTY() int32 Level = 1;
	UPROPERTY() int32 Xp = 0;
	UPROPERTY() int32 Marks = 0;
	UPROPERTY() TMap<FName, int32> Items;
	/** Weapons that came to her after the ones she set out with, by the short names of their assets. */
	UPROPERTY() TArray<FName> Weapons;
	/** Rounds she has for a weapon, loaded and in the pouch together. One that is not here has as many as she sets out with. */
	UPROPERTY() TMap<FName, int32> Rounds;
	/** Houses she has bought, by their Id in homes.json. Those she had from the start are not written here. */
	UPROPERTY() TArray<FName> Homes;
	/** Deeds by name: People, Mechs, Vehicles, Missions, Failed, Camps, Parries ... A new one needs no new field. */
	UPROPERTY() TMap<FName, int32> Tally;
	/** Her clothes: see DHWardrobe.h. */
	UPROPERTY() FDHWardrobeRecord Wardrobe;
	/** Seconds in the game. */
	UPROPERTY() float Played = 0.f;
};

USTRUCT()
struct FDHMachineRecord
{
	GENERATED_BODY()

	UPROPERTY() FName Id;
	/** Seconds until a wrecked one is fit again. */
	UPROPERTY() float Repair = 0.f;
	/** Slot, and the part in it. */
	UPROPERTY() TMap<FName, FName> Fitted;
};

USTRUCT()
struct FDHMechRecord
{
	GENERATED_BODY()

	UPROPERTY() TArray<FDHMachineRecord> Machines;
	/** Parts owned, and how often each has been raised. */
	UPROPERTY() TMap<FName, int32> Parts;
	UPROPERTY() FName Building;
	UPROPERTY() float BuildLeft = 0.f;
};

/** The one piece of work she has taken on. */
USTRUCT()
struct FDHMissionRecord
{
	GENERATED_BODY()

	UPROPERTY() FName Id;
	/** The camp or the street it is about, when it is about one that has a name. */
	UPROPERTY() FName Site;
	UPROPERTY() FText Place;
	UPROPERTY() FVector2D At = FVector2D::ZeroVector;
	UPROPERTY() float Yaw = 0.f;
	UPROPERTY() int32 Seed = 0;
	UPROPERTY() int32 Step = 0;
};

USTRUCT()
struct FDHWorldRecord
{
	GENERATED_BODY()

	UPROPERTY() TArray<FName> Known;
	UPROPERTY() FName Project;
	UPROPERTY() float ProjectLeft = 0.f;
	/** The engineers let her in: earned by her first visit to the research house. */
	UPROPERTY() bool bResearch = false;
	/** How the guild, the gangs and the armies think of her. */
	UPROPERTY() TMap<FName, int32> Standing;
	/** Missions done, by name and how often; places and camps found; who holds which part of the city. */
	UPROPERTY() TMap<FName, int32> Missions;
	UPROPERTY() FDHMissionRecord Mission;
	/** Which papers hang on the guild's board: goes up whenever they are changed. */
	UPROPERTY() int32 Board = 1;
	UPROPERTY() TArray<FName> Found;
	/** Chests she has emptied, and papers she can read again: see DHLoot.h. */
	UPROPERTY() TArray<FName> Emptied;
	UPROPERTY() TArray<FName> Papers;
	/** Rooms she has been in and shafts she has crawled through, "place.room": see DHDeckMap.h. */
	UPROPERTY() TArray<FName> Seen;
	UPROPERTY() TMap<FName, FName> Holds;
	UPROPERTY() float Hour = 9.f;
	UPROPERTY() int32 Day = 1;
};

UCLASS()
class MYPROJECT_API UDHSave : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY() int32 Version = 1;
	UPROPERTY() FDHPlayerRecord Player;
	UPROPERTY() FDHMechRecord Mechs;
	UPROPERTY() FDHWorldRecord World;
	/** How she has furnished each of her homes: written by UDHHomeKeep. */
	UPROPERTY() TMap<FName, FDHHomeRecord> Homes;
	/** The story she is in the middle of: written by UDHStorySubsystem. */
	UPROPERTY() FDHStoryRecord Story;
};

// ---------------------------------------------------------------------------------------------- the file
UCLASS()
class MYPROJECT_API UDHSaveSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	UDHSave& Data() { return *Save; }
	/** Written a moment later, however many things change at once. */
	void Touch() { Dirty = FMath::Max(Dirty, 0.01f); }
	/** Worth keeping, but not worth writing by itself: it goes with the next thing that is, or when the game ends. */
	void Later() { bLate = true; }
	void Write();
	/** There is something to go on with. */
	UFUNCTION(BlueprintPure, Category = "DH|Progress") bool HasGame() const { return bStored; }
	/** Everything from the beginning. */
	UFUNCTION(BlueprintCallable, Category = "DH|Progress") void NewGame();

	/** Seconds of play: once a second while the game runs and no title is up. */
	DECLARE_MULTICAST_DELEGATE_OneParam(FSecond, float);
	FSecond OnSecond;
	/** Lets time go by for the workshop, the engineers and the repairs: a journey, a night's rest. */
	UFUNCTION(BlueprintCallable, Category = "DH|Progress") void PassTime(float Seconds) { OnSecond.Broadcast(FMath::Max(Seconds, 0.f)); }
	FSimpleMulticastDelegate OnNewGame;
	/** A line for the screen: something won, finished, refused. */
	DECLARE_MULTICAST_DELEGATE_OneParam(FNotice, const FText&);
	FNotice OnNotice;
	static void Tell(const UObject* Context, const FText& Line);

	template <class T> static T* Of(const UObject* Context)
	{
		const UWorld* W = Context ? Context->GetWorld() : nullptr;
		const UGameInstance* G = W ? W->GetGameInstance() : nullptr;
		return G ? G->GetSubsystem<T>() : nullptr;
	}

private:
	bool Tick(float DeltaTime);
	void Fresh();

	UPROPERTY() TObjectPtr<UDHSave> Save;
	bool bStored = false, bLate = false;
	float Dirty = 0.f, Second = 0.f;
	/** Settled when the game begins: one that began without the saved game must never be written over it. */
	bool bKeeps = true;
	/** Which file it is; settled then too. */
	FString Slot;
	FTSTicker::FDelegateHandle Ticker;
};

// ---------------------------------------------------------------------------------------------- the player
UCLASS()
class MYPROJECT_API UDHPlayerProgress : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;
	static UDHPlayerProgress* Get(const UObject* Context) { return UDHSaveSubsystem::Of<UDHPlayerProgress>(Context); }

	const FDHPlayerRecord& Now() const { return Book->Data().Player; }
	FSimpleMulticastDelegate OnChanged;

	UFUNCTION(BlueprintPure, Category = "DH|Player") int32 Count(FName Item) const { return Now().Items.FindRef(Item); }
	/** Adds or, below zero, takes away. False when there is not enough to take. */
	UFUNCTION(BlueprintCallable, Category = "DH|Player") bool Give(FName Item, int32 Number);
	UFUNCTION(BlueprintCallable, Category = "DH|Player") bool Pay(int32 Marks);
	UFUNCTION(BlueprintCallable, Category = "DH|Player") void Earn(int32 Marks, int32 Xp);
	UFUNCTION(BlueprintCallable, Category = "DH|Player") void Note(FName Deed, int32 Number = 1);
	UFUNCTION(BlueprintPure, Category = "DH|Player") int32 Deeds(FName Deed) const { return Now().Tally.FindRef(Deed); }
	/** Experience from this level to the next. */
	static int32 Step(int32 Level) { return 100 + 60 * (Level - 1); }
	static float HealthAt(int32 Level) { return 4.f * (Level - 1); }
	/** Uses one: a dressing heals, cartridges fill the pouch. Empty when it was used, otherwise why not. */
	UFUNCTION(BlueprintCallable, Category = "DH|Player") FText Use(FName Item);
	UFUNCTION(BlueprintPure, Category = "DH|Player") int32 GetLevel() const { return Now().Level; }
	UFUNCTION(BlueprintPure, Category = "DH|Player") int32 GetMarks() const { return Now().Marks; }
	/** A weapon of her own from now on. False when she had it. */
	UFUNCTION(BlueprintCallable, Category = "DH|Player") bool GiveWeapon(FName Weapon);
	/** UDHArsenal counts: it asks for this whenever something was fired, found or bought. */
	void SetRounds(FName Weapon, int32 Number);
	/** Gives a figure the health of its level, and what she owns to carry. */
	void Dress(APawn* Pawn);

private:
	void Felled(AActor* Victim, AActor* Causer, AController* By);
	void Changed();

	UPROPERTY() TObjectPtr<UDHSaveSubsystem> Book;
	FDelegateHandle FelledHandle, SecondHandle;
};

// ---------------------------------------------------------------------------------------------- the machines
UCLASS()
class MYPROJECT_API UDHMechProgress : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;
	static UDHMechProgress* Get(const UObject* Context) { return UDHSaveSubsystem::Of<UDHMechProgress>(Context); }

	const FDHMechRecord& Now() const { return Book->Data().Mechs; }
	FSimpleMulticastDelegate OnChanged;

	const FDHMachineRecord* Machine(FName Id) const { return Now().Machines.FindByPredicate([Id](const FDHMachineRecord& M) { return M.Id == Id; }); }
	UFUNCTION(BlueprintPure, Category = "DH|Machines") bool Owns(FName Id) const { return Machine(Id) != nullptr; }
	UFUNCTION(BlueprintCallable, Category = "DH|Machines") void Grant(FName Id);
	void Broken(FName Id);
	/** A new machine from the works, for its price. */
	UFUNCTION(BlueprintPure, Category = "DH|Machines") FText WhyNotAcquire(FName Id) const;
	UFUNCTION(BlueprintCallable, Category = "DH|Machines") bool Acquire(FName Id);

	UFUNCTION(BlueprintPure, Category = "DH|Machines") bool HasPart(FName Part) const { return Now().Parts.Contains(Part); }
	UFUNCTION(BlueprintPure, Category = "DH|Machines") int32 LevelOf(FName Part) const { return Now().Parts.FindRef(Part); }
	UFUNCTION(BlueprintPure, Category = "DH|Machines") FName Fitted(FName Machine, FName Slot) const;
	bool SlotOpen(const FDHSlotDef& Slot) const;

	/** Each answers with why it cannot be done, or nothing when it can. The second does it. */
	UFUNCTION(BlueprintPure, Category = "DH|Machines") FText WhyNotFit(FName Machine, FName Part) const;
	UFUNCTION(BlueprintCallable, Category = "DH|Machines") bool Fit(FName Machine, FName Part);
	UFUNCTION(BlueprintPure, Category = "DH|Machines") FText WhyNotBuild(FName Part) const;
	UFUNCTION(BlueprintCallable, Category = "DH|Machines") bool Build(FName Part);
	UFUNCTION(BlueprintPure, Category = "DH|Machines") FText WhyNotRaise(FName Part) const;
	UFUNCTION(BlueprintCallable, Category = "DH|Machines") bool Raise(FName Part);
	static void PriceOfLevel(int32 Level, int32& Marks, int32& Plate, int32& Gear);

	/** A number of a machine as it is fitted; with another part put in the place of the one there, when Instead is given. */
	UFUNCTION(BlueprintPure, Category = "DH|Machines") float Stat(FName Machine, const FString& Name, FName Instead = NAME_None, bool bBare = false) const;
	/** Sets every number of a live machine to what is fitted. Health keeps its share. */
	void Outfit(AActor* Live, FName Machine) const;
	/** Hangs what can be seen of the fitted parts on a mesh of this machine, and takes down what no longer belongs. Instead: a part tried on in the place of the one
	    there, whether it is built yet or not. Hung: the pieces that were not there before. */
	void Hang(class USkeletalMeshComponent* Mesh, FName Machine, FName Instead = NAME_None, TArray<class UStaticMeshComponent*>* Hung = nullptr) const;

private:
	void Pass(float Seconds);
	void Changed();
	/** Hangs what can be seen of the fitted parts on a live machine, and takes down what is no longer fitted. */
	void Wear(AActor* Live, FName Machine) const;
	FDHMachineRecord* Edit(FName Id) { return Book->Data().Mechs.Machines.FindByPredicate([Id](const FDHMachineRecord& M) { return M.Id == Id; }); }
	/** What the parts of a machine add to one of its numbers: value = (base + Add) * (1 + Mul). */
	void Sum(const FDHMachineRecord& M, const FString& Name, FName Instead, float& Add, float& Mul) const;

	UPROPERTY() TObjectPtr<UDHSaveSubsystem> Book;
	FDelegateHandle SecondHandle;
};

// ---------------------------------------------------------------------------------------------- the world
UCLASS()
class MYPROJECT_API UDHWorldProgress : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;
	static UDHWorldProgress* Get(const UObject* Context) { return UDHSaveSubsystem::Of<UDHWorldProgress>(Context); }

	const FDHWorldRecord& Now() const { return Book->Data().World; }
	FDHWorldRecord& Edit() { return Book->Data().World; }
	void Changed();
	FSimpleMulticastDelegate OnChanged;
	/** Something has just been found out. */
	DECLARE_MULTICAST_DELEGATE_OneParam(FKnown, FName);
	FKnown OnKnown;

	UFUNCTION(BlueprintPure, Category = "DH|World") bool Knows(FName Project) const { return Project.IsNone() || Now().Known.Contains(Project); }
	UFUNCTION(BlueprintPure, Category = "DH|World") FText WhyNotStudy(FName Project) const;
	UFUNCTION(BlueprintCallable, Category = "DH|World") bool Study(FName Project);
	UFUNCTION(BlueprintCallable, Category = "DH|World") void GrantResearch();

private:
	void Pass(float Seconds);

	UPROPERTY() TObjectPtr<UDHSaveSubsystem> Book;
	FDelegateHandle SecondHandle;
};
