// Her clothes: which she owns, which she wears, in what colour, the outfits she has put together, and the dressing itself. Every
// garment is a mesh of its own on her skeleton that follows her pose; what it covers is not drawn, so nothing can show through it.
// The clothes she sets out in are parts of SK_Avocet, shown and hidden the same way: dressed as she always was, she costs nothing more.

#pragma once

#include "CoreMinimal.h"
#include "DHWardrobeData.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "DHWardrobe.generated.h"

class ADHAvocet;
class UDHSaveSubsystem;
class USkeletalMeshComponent;

UCLASS()
class MYPROJECT_API UDHWardrobe : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	static constexpr int32 OutfitCount = 6;

	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	static UDHWardrobe* Get(const UObject* Context);
	/** Something is owned, worn, dyed or tried on that was not before. */
	FSimpleMulticastDelegate OnChanged;

	// ---- what she has
	UFUNCTION(BlueprintPure, Category = "DH|Wardrobe") bool Owns(FName Garment) const;
	UFUNCTION(BlueprintPure, Category = "DH|Wardrobe") TArray<FName> GetOwned() const;
	/** Hers from now on. False when she had it, or when there is no such thing. Paying is the shop's business. */
	UFUNCTION(BlueprintCallable, Category = "DH|Wardrobe") bool Give(FName Garment);

	// ---- what she wears
	/** What is on a slot, None when nothing is. Place is for accessories only: Neck, Waist, Face, Back. */
	UFUNCTION(BlueprintPure, Category = "DH|Wardrobe") FName Worn(EDHWearSlot Slot, FName Place = NAME_None) const;
	UFUNCTION(BlueprintPure, Category = "DH|Wardrobe") bool IsWorn(FName Garment) const;
	UFUNCTION(BlueprintPure, Category = "DH|Wardrobe") TArray<FName> WornAll() const;
	UFUNCTION(BlueprintPure, Category = "DH|Wardrobe") int32 TintOf(FName Garment) const;
	/** Each answers with why it cannot be done, or nothing when it can. */
	UFUNCTION(BlueprintPure, Category = "DH|Wardrobe") FText WhyNotWear(FName Garment) const;
	UFUNCTION(BlueprintPure, Category = "DH|Wardrobe") FText WhyNotTakeOff(FName Garment) const;
	/** Puts it on, in the place of whatever was there. A tint below zero keeps the colour it had last. */
	UFUNCTION(BlueprintCallable, Category = "DH|Wardrobe") bool Wear(FName Garment, int32 Tint = -1);
	UFUNCTION(BlueprintCallable, Category = "DH|Wardrobe") bool TakeOff(FName Garment);
	/** Another colour for something she owns, worn or not. */
	UFUNCTION(BlueprintCallable, Category = "DH|Wardrobe") bool Dye(FName Garment, int32 Tint);

	// ---- before the mirror
	/** Shows it on her, whoever owns it, until EndTry, Wear or another Try. Nothing is written down. */
	UFUNCTION(BlueprintCallable, Category = "DH|Wardrobe") bool Try(FName Garment, int32 Tint = 0);
	UFUNCTION(BlueprintCallable, Category = "DH|Wardrobe") void EndTry();
	UFUNCTION(BlueprintPure, Category = "DH|Wardrobe") FName Tried() const { return Trial; }

	// ---- outfits, 0 to OutfitCount - 1
	UFUNCTION(BlueprintPure, Category = "DH|Wardrobe") bool HasOutfit(int32 Number) const;
	UFUNCTION(BlueprintPure, Category = "DH|Wardrobe") TArray<FName> OutfitOf(int32 Number) const;
	/** Remembers what she wears now, colours too. */
	UFUNCTION(BlueprintCallable, Category = "DH|Wardrobe") void SaveOutfit(int32 Number);
	UFUNCTION(BlueprintCallable, Category = "DH|Wardrobe") bool WearOutfit(int32 Number);
	UFUNCTION(BlueprintCallable, Category = "DH|Wardrobe") void ClearOutfit(int32 Number);

	// ---- the dressing
	/** Dresses any figure that carries SK_Avocet in these garments (garment, colour) and nothing else: shop figures, pictures. */
	static void DressFigure(USkeletalMeshComponent* Body, const TMap<FName, int32>& Garments);
	/** Takes away the garments DressFigure hung on a figure, and shows the whole of its own mesh again. */
	static void Undress(USkeletalMeshComponent* Body);
	/** This is she, or she in a saddle: dressed now as she is dressed, and again whenever that changes. */
	void Follow(USkeletalMeshComponent* Body);
	void Unfollow(USkeletalMeshComponent* Body);
	/** What she has on this moment, what is tried on included. */
	TMap<FName, int32> Look() const;
	/** For tests: every part that is drawn, and where it comes from. */
	UFUNCTION(BlueprintPure, Category = "DH|Wardrobe") static FString Report(USkeletalMeshComponent* Body);

private:
	FDHWardrobeRecord& Page() const;
	/** What came into the game since it was saved, and what left it. */
	void Tidy();
	void Changed(bool bWrite);
	void Refresh();
	static void SetWatch(ADHAvocet* Her, const TMap<FName, int32>& Garments);

	UPROPERTY() TObjectPtr<UDHSaveSubsystem> Book;
	TArray<TWeakObjectPtr<USkeletalMeshComponent>> Bodies;
	FName Trial;
	int32 TrialTint = 0;
};
