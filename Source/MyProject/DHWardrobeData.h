// What clothes there are and which of them she has: the definitions read from Content/DragonsHeaven/Data/clothing.json, and the page
// of the saved game that belongs to them. A new garment is a new entry there and a mesh; no new code. See Docs/Clothing.md.

#pragma once

#include "CoreMinimal.h"
#include "DHWardrobeData.generated.h"

UENUM(BlueprintType)
enum class EDHWearSlot : uint8 { Head, Upper, Lower, Feet, Hands, Accessory, Outer, Num UMETA(Hidden) };

/** One of the colours, or cloths, a garment is made in. The first is the one it is sold in. */
USTRUCT(BlueprintType)
struct FDHTintDef
{
	GENERATED_BODY()

	UPROPERTY() FText Name;
	/** The main dye, and the dot that stands for it in a menu. In the file: "#A5583F". */
	UPROPERTY() FLinearColor Colour = FLinearColor(0.35f, 0.3f, 0.22f);
	UPROPERTY() FLinearColor Second = FLinearColor(0.5f, 0.45f, 0.35f);
	UPROPERTY() FLinearColor Trim = FLinearColor(0.2f, 0.12f, 0.08f);
	/** Woven or printed into the main cloth: 0 plain, 1 stripes, 2 bands, 3 check, 4 lozenges, 5 zigzag. */
	UPROPERTY() int32 Weave = 0;
	/** 0 dry cloth, 1 waxed or oiled: takes a stroke of light. */
	UPROPERTY() float Shine = 0.f;
};

USTRUCT(BlueprintType)
struct FDHGarmentDef
{
	GENERATED_BODY()

	UPROPERTY() FName Id;
	UPROPERTY() EDHWearSlot Slot = EDHWearSlot::Upper;
	/** Accessories only: Neck, Waist, Face or Back. One of each at a time. */
	UPROPERTY() FName Place;
	UPROPERTY() FText Name;
	UPROPERTY() FText Text;
	UPROPERTY() FName Collection;
	UPROPERTY() int32 Marks = 0;
	/** Hers and worn from the beginning. */
	UPROPERTY() bool bStart = false;
	UPROPERTY() TArray<FDHTintDef> Tints;

	/** Its mesh, on her skeleton. What she sets out in is part of SK_Avocet and may have none. */
	UPROPERTY() FSoftObjectPath Mesh;
	/** The parts of SK_Avocet that are this garment, by the last word of their material slots. */
	UPROPERTY() TArray<FName> Own;
	/** Parts of anything else, her body included, that lie under this and are not drawn while it is worn. */
	UPROPERTY() TArray<FName> Covers;
	/** Half the thickness of her left wrist with this on, cm: how far out the watch lies. 0: it does not reach the wrist. */
	UPROPERTY() float Wrist = 0.f;
	/** Garments that are part of SK_Avocet: the dye their paint was mixed with, so that it can be told from stitches and dust. */
	UPROPERTY() FLinearColor Key = FLinearColor::White;

	/** Where it goes, as one name: the place of an accessory, otherwise the slot. */
	FName Seat() const { return Place.IsNone() ? SeatOf(Slot) : Place; }
	static FName SeatOf(EDHWearSlot Of);
};

/** Things that belong together in a shop window. */
USTRUCT(BlueprintType)
struct FDHCollectionDef
{
	GENERATED_BODY()

	UPROPERTY() FName Id;
	UPROPERTY() FText Name;
	UPROPERTY() FText Text;
};

USTRUCT()
struct MYPROJECT_API FDHClothingBook
{
	GENERATED_BODY()

	UPROPERTY() TArray<FDHCollectionDef> Collections;
	UPROPERTY() TArray<FDHGarmentDef> Garments;
	/** Her own skin where clothes leave it bare: arms, hands, shins, feet, neck. */
	UPROPERTY() FSoftObjectPath Skin;
	/** Half the thickness of her bare wrist, and of the glove she sets out with, which the watch was made for, cm. */
	UPROPERTY() float BareWrist = 3.f;
	UPROPERTY() float WatchWrist = 4.6f;

	static const FDHClothingBook& Get();
	const FDHGarmentDef* Find(FName Id) const { return Garments.FindByPredicate([Id](const FDHGarmentDef& G) { return G.Id == Id; }); }
	const FDHCollectionDef* Collection(FName Id) const { return Collections.FindByPredicate([Id](const FDHCollectionDef& C) { return C.Id == Id; }); }
};

// ---------------------------------------------------------------------------------------------- what is written down
USTRUCT()
struct FDHOutfitRecord
{
	GENERATED_BODY()

	/** Garment, and which of its colours. Empty: nothing was put here yet. */
	UPROPERTY() TMap<FName, int32> Worn;
};

USTRUCT()
struct FDHWardrobeRecord
{
	GENERATED_BODY()

	UPROPERTY() TArray<FName> Owned;
	/** Seat (Head, Upper, ... Neck, Waist, ...), and the garment on it. */
	UPROPERTY() TMap<FName, FName> Worn;
	/** The colour last chosen for each garment, when it is not the first. */
	UPROPERTY() TMap<FName, int32> Tints;
	UPROPERTY() TArray<FDHOutfitRecord> Outfits;
	/** She has been dressed once: from then on an empty seat is meant to be empty. */
	UPROPERTY() bool bDressed = false;
};
