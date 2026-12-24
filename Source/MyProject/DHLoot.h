// What lies in chests, lockers and drawers, and the papers one can read. Whoever builds a room says where something can be searched and which
// table it is filled from (Content/DragonsHeaven/Data/loot.json); what is taken goes to the player's own book like everything else she owns,
// and what has been emptied stays empty, in the saved game too. The box itself belongs to whoever built the room.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHLoot.generated.h"

class SWidget;

USTRUCT()
struct FDHLootRow
{
	GENERATED_BODY()

	/** An item of the catalogue, or "Marks". */
	UPROPERTY() FName Item;
	/** Or a weapon, by the short name of its asset. She takes it when she has none of it; otherwise its cartridges. */
	UPROPERTY() FName Weapon;
	/** Or a garment, by its Id in clothing.json; nothing when she owns it. */
	UPROPERTY() FName Wear;
	UPROPERTY() int32 Least = 1;
	UPROPERTY() int32 Most = 1;
	/** How often it is there at all, 0 to 1. */
	UPROPERTY() float Chance = 1.f;
};

USTRUCT()
struct FDHLootTable
{
	GENERATED_BODY()

	UPROPERTY() FName Id;
	/** The line on the screen: "Search the medicine chest". */
	UPROPERTY() FText What;
	UPROPERTY() TArray<FDHLootRow> Rows;
};

USTRUCT()
struct FDHPaperDef
{
	GENERATED_BODY()

	UPROPERTY() FName Id;
	UPROPERTY() FText Name;
	UPROPERTY() FText Text;
	/** Field notes the engineers get out of it. */
	UPROPERTY() int32 Notes = 0;
	/** There is a plan of these floors on it, the lowest is 1: they come on the map of that place (DHDeckMap.h). */
	UPROPERTY() FName Place;
	UPROPERTY() TArray<int32> Decks;
};

USTRUCT()
struct MYPROJECT_API FDHLootBook
{
	GENERATED_BODY()

	UPROPERTY() TArray<FDHLootTable> Tables;
	UPROPERTY() TArray<FDHPaperDef> Papers;

	static const FDHLootBook& Get();
	const FDHLootTable* Table(FName Id) const { return Tables.FindByPredicate([Id](const FDHLootTable& T) { return T.Id == Id; }); }
	const FDHPaperDef* Paper(FName Id) const { return Papers.FindByPredicate([Id](const FDHPaperDef& P) { return P.Id == Id; }); }
};

/** One thing found, for the row of pictures. */
struct FDHFound
{
	/** The picture: an item, a garment or a weapon asset. None for money. */
	FName Icon;
	FText Name;
	int32 Number = 1;
};

UCLASS()
class MYPROJECT_API UDHLootSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	static UDHLootSubsystem* Get(const UObject* Context);
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;

	/** A place that can be searched. Id is unique and lasting ("ship.med.1"): the saved game knows by it what has been emptied, and the same
	    chest always holds the same things. At: where she stands, on the floor, looking at it; with a carrier in the carrier's measures, so
	    that it goes along with a ship. Paper: something to read that lies in it for certain. bBox: a strong box stands
	    there, drawn by UDHChestSubsystem; otherwise it is a desk, a shelf or a locker that belongs to the room. */
	void AddChest(FName Id, FName Table, const FTransform& At, USceneComponent* Carrier = nullptr, FName Paper = NAME_None, bool bBox = false);
	/** Takes away every place whose Id begins with this. What was emptied is still known. */
	void Forget(const FString& Prefix);
	/** Fills them again. Only for a mission that starts from its very beginning. */
	void Refill(const FString& Prefix);
	UFUNCTION(BlueprintPure, Category = "DH|Loot") bool IsEmpty(FName Id) const;
	/** She goes there, opens it and looks; what she finds is hers when she takes it. False when she cannot now. */
	UFUNCTION(BlueprintCallable, Category = "DH|Loot") bool Search(FName Id);
	/** Empties it at once, as if she had. False when it was empty or there is none. */
	UFUNCTION(BlueprintCallable, Category = "DH|Loot") bool Open(FName Id);
	/** A paper or a piece of intelligence is hers and can be read again in the watch. False when she had it. */
	UFUNCTION(BlueprintCallable, Category = "DH|Loot") bool GivePaper(FName Id);
	/** Shows a row of pictures of what has been found. The mission may use it for its rewards. */
	void Show(const FText& Head, const TArray<FDHFound>& What);

	DECLARE_MULTICAST_DELEGATE_OneParam(FOpened, FName);
	FOpened OnOpened;
	/** For tests: places, emptied ones, papers. */
	UFUNCTION(BlueprintCallable, Category = "DH|Loot") FString Report() const;
	/** For tests: AddChest at a place in the world. */
	UFUNCTION(BlueprintCallable, Category = "DH|Loot") void TestChest(FName Id, FName Table, FVector At, float Yaw, FName Paper, bool bBox = false);

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }

private:
	struct FChest
	{
		FName Id, Table, Paper;
		FTransform At;
		TWeakObjectPtr<USceneComponent> Carrier;
		bool bCarried = false, bBox = false;
	};
	enum class EIn : uint8 { Item, Money, Weapon, Wear, Paper };
	/** One thing that lies in a chest. Fits: how many of them she can carry. */
	struct FIn
	{
		EIn Kind = EIn::Item;
		FName Id;
		FText Name;
		int32 Number = 1, Fits = 1;
	};
	/** What lies in it for her as she is now. Changes nothing. */
	TArray<FIn> Within(const FChest& C) const;
	bool Empty(FName Id, bool bShow);
	bool Paper(FName Id, TArray<FDHFound>& Into);

	TArray<FChest> Chests;
	TSharedPtr<SWidget> Card;
};
