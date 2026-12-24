// What there is in the game to own, build, find out and carry: machines, the parts that fit them, research, things in a pocket.
// All of it stands in Content/DragonsHeaven/Data/catalogue.json. A new part or a new project is a new line there and no new code.

#pragma once

#include "CoreMinimal.h"
#include "DHCatalogue.generated.h"

UENUM()
enum class EDHMachineKind : uint8 { Mech, Vehicle };

UENUM()
enum class EDHItemKind : uint8 { Supplies, Parts, Papers };

/** A number of a machine and what becomes of it. "MarchSpeed" is the machine's own, "Guns.Direct" belongs to its component Guns. */
USTRUCT()
struct FDHEffect
{
	GENERATED_BODY()

	UPROPERTY() FString Stat;
	/** Share added: 0.1 is a tenth more, whatever else is fitted. */
	UPROPERTY() float Mul = 0.f;
	UPROPERTY() float Add = 0.f;
};

/** One of the numbers of a machine that is worth showing. */
USTRUCT()
struct FDHStatDef
{
	GENERATED_BODY()

	UPROPERTY() FText Name;
	UPROPERTY() FString Stat;
	UPROPERTY() FText Unit;
	/** From the number as it is kept to the number as it is shown, and the most the gauge can show. */
	UPROPERTY() float Scale = 1.f;
	UPROPERTY() float Most = 100.f;
	/** Less is better. */
	UPROPERTY() bool bLess = false;
};

USTRUCT()
struct FDHMachineDef
{
	GENERATED_BODY()

	UPROPERTY() FName Id;
	UPROPERTY() FText Name;
	UPROPERTY() FText Text;
	UPROPERTY() EDHMachineKind Kind = EDHMachineKind::Mech;
	UPROPERTY() FSoftClassPath Class;
	/** Owned from the beginning. */
	UPROPERTY() bool bStart = false;
	/** The open ground it needs to come down on: half its width, and its height, cm. */
	UPROPERTY() float Radius = 500.f;
	UPROPERTY() float Height = 1000.f;
	/** Seconds from the call until it is seen, and until a wrecked one is fit again. */
	UPROPERTY() float Wait = 4.f;
	UPROPERTY() float Repair = 120.f;
	/** What the works ask to take it into service. */
	UPROPERTY() int32 Marks = 0;
	UPROPERTY() TMap<FName, int32> Needs;
	/** A deed that has to come first, and how that is put to the player. */
	UPROPERTY() FName Deed;
	UPROPERTY() FText DeedText;
	UPROPERTY() TArray<FDHStatDef> Stats;
};

USTRUCT()
struct FDHSlotDef
{
	GENERATED_BODY()

	UPROPERTY() FName Id;
	UPROPERTY() FText Name;
	/** Closed until this is found out. */
	UPROPERTY() FName Research;
};

/** A piece of a part that can be seen: a mesh with its origin on the bone it hangs on, drawn for the machine at rest. */
USTRUCT()
struct FDHPieceDef
{
	GENERATED_BODY()

	UPROPERTY() FSoftObjectPath Mesh;
	UPROPERTY() FName Bone;
};

USTRUCT()
struct FDHPartDef
{
	GENERATED_BODY()

	UPROPERTY() FName Id;
	UPROPERTY() FName Slot;
	UPROPERTY() FName Machine = TEXT("Castellan");
	UPROPERTY() FText Name;
	UPROPERTY() FText Text;
	UPROPERTY() bool bStart = false;
	/** What has to be found out before it can be built; none: it can be built at once. */
	UPROPERTY() FName Research;
	UPROPERTY() int32 Marks = 0;
	UPROPERTY() TMap<FName, int32> Needs;
	/** Seconds the workshop takes. */
	UPROPERTY() float Build = 60.f;
	UPROPERTY() TArray<FDHEffect> Effects;
	/** Once more for every level it has been raised. */
	UPROPERTY() TArray<FDHEffect> Level;
	UPROPERTY() bool bDragon = false;
	/** Built parts it is put together from, all of which have to be there first. They stay in the list as what they are. */
	UPROPERTY() TArray<FName> Parts;
	/** Is only ever a piece of another part, and is not fitted by itself. */
	UPROPERTY() bool bAssembly = false;
	UPROPERTY() TArray<FDHPieceDef> Pieces;
};

USTRUCT()
struct FDHResearchDef
{
	GENERATED_BODY()

	UPROPERTY() FName Id;
	UPROPERTY() FName Branch;
	UPROPERTY() FText Name;
	UPROPERTY() FText Text;
	UPROPERTY() TArray<FName> Needs;
	/** An item she must have to show the engineers. It is not used up. */
	UPROPERTY() FName Paper;
	UPROPERTY() int32 Marks = 0;
	UPROPERTY() int32 Notes = 0;
	UPROPERTY() float Time = 60.f;
	/** Its place in the drawing of the tree. */
	UPROPERTY() int32 X = 0;
	UPROPERTY() int32 Y = 0;
};

USTRUCT()
struct FDHItemDef
{
	GENERATED_BODY()

	UPROPERTY() FName Id;
	UPROPERTY() EDHItemKind Kind = EDHItemKind::Supplies;
	UPROPERTY() FText Name;
	UPROPERTY() FText Text;
	UPROPERTY() float Heal = 0.f;
	UPROPERTY() bool bRefill = false;
	UPROPERTY() int32 Stack = 999;
	UPROPERTY() int32 Start = 0;
	UPROPERTY() int32 Value = 0;
};

/** What raising a part by one level costs; each level costs that much more again. */
USTRUCT()
struct FDHLevelCost
{
	GENERATED_BODY()

	UPROPERTY() int32 Marks = 80;
	UPROPERTY() int32 Plate = 2;
	UPROPERTY() int32 Gear = 1;
	UPROPERTY() int32 Most = 3;
};

USTRUCT()
struct MYPROJECT_API FDHCatalogue
{
	GENERATED_BODY()

	UPROPERTY() TArray<FDHMachineDef> Machines;
	UPROPERTY() TArray<FDHSlotDef> Slots;
	UPROPERTY() TArray<FDHPartDef> Parts;
	UPROPERTY() TArray<FDHResearchDef> Research;
	UPROPERTY() TArray<FDHItemDef> Items;
	UPROPERTY() FDHLevelCost LevelUp;
	UPROPERTY() int32 StartMarks = 0;

	static const FDHCatalogue& Get();
	const FDHMachineDef* Machine(FName Id) const { return Machines.FindByPredicate([Id](const FDHMachineDef& D) { return D.Id == Id; }); }
	const FDHSlotDef* Slot(FName Id) const { return Slots.FindByPredicate([Id](const FDHSlotDef& D) { return D.Id == Id; }); }
	const FDHPartDef* Part(FName Id) const { return Parts.FindByPredicate([Id](const FDHPartDef& D) { return D.Id == Id; }); }
	const FDHResearchDef* Project(FName Id) const { return Research.FindByPredicate([Id](const FDHResearchDef& D) { return D.Id == Id; }); }
	const FDHItemDef* Item(FName Id) const { return Items.FindByPredicate([Id](const FDHItemDef& D) { return D.Id == Id; }); }

	/** Reads one of the files in Content/DragonsHeaven/Data into a structure. */
	static bool Read(const TCHAR* File, const UScriptStruct* Kind, void* Into);
};
