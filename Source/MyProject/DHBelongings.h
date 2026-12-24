// What is hers, sorted for whoever wants to show it: clothes, weapons, things in her pockets, equipment. It keeps nothing. Clothes are read
// from UDHWardrobe, weapons from what hangs on her (UDHArmsComponent), things from the player's record, machines from the machines' record,
// homes and furniture from UDHFurnishings.

#pragma once

#include "CoreMinimal.h"
#include "DHWardrobeData.h"

class ADHAvocet;

enum class EDHShelf : uint8 { Clothing, Weapons, Items, Equipment, Furniture, Num };

struct FDHBelonging
{
	/** Garment, weapon asset, item, part, machine or piece of furniture; for the paper of a mission the mission. */
	FName Id;
	/** The heading it stands under. */
	FName Group;
	FText GroupName;
	FText Name, Text;
	/** Weapons: the slot in Arms->Carried. */
	int32 Slot = INDEX_NONE;
	int32 Count = 1;
	/** Worn, in hand, fitted. */
	bool bInUse = false;
};

/** One of the places a garment can be on: the seven slots, with the accessories by where they are worn. */
struct FDHSeat
{
	FName Id;
	EDHWearSlot Slot = EDHWearSlot::Upper;
	FName Place;
	FText Name;
};

struct MYPROJECT_API FDHBelongings
{
	static FText ShelfName(EDHShelf Shelf);
	/** Everything of hers on one shelf, in the order it is shown. */
	static TArray<FDHBelonging> Read(const UObject* Context, EDHShelf Shelf);

	static const TArray<FDHSeat>& Seats();
	static const FDHSeat* Seat(FName Id) { return Seats().FindByPredicate([Id](const FDHSeat& S) { return S.Id == Id; }); }
	/** Every garment of hers that goes on a seat, the one she wears first. */
	static TArray<FName> For(const UObject* Context, FName Seat);
	/** She herself, wherever she is: on foot, or hidden in a machine. */
	static ADHAvocet* Her(const UObject* Context);

	static const FName Watch;
	static const FName Dragon;
};
