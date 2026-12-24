// Furniture and homes as things that are owned. There is no second purse and no second bag: what she has bought and not put up lies with
// everything else in the player's record (FDHPlayerRecord::Items, by the Id in furniture.json), it is paid for in Marks, and the homes that
// are hers stand beside it (FDHPlayerRecord::Homes). Where a piece stands is UDHHomeKeep's business.

#pragma once

#include "CoreMinimal.h"
#include "DHFurniture.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "DHFurnishings.generated.h"

class UDHPlayerProgress;
class UDHSaveSubsystem;

UCLASS()
class MYPROJECT_API UDHFurnishings : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;
	static UDHFurnishings* Get(const UObject* Context);

	/** So many of a kind can be kept; more are not sold to her. */
	static constexpr int32 Most = 99;

	// ---- what lies in store, for whoever furnishes a home
	UFUNCTION(BlueprintPure, Category = "DH|Furnishings") int32 Free(FName Id) const;
	/** One of them is being put up. False when there is none: then nothing may be put up. */
	UFUNCTION(BlueprintCallable, Category = "DH|Furnishings") bool Placed(FName Id);
	/** One has been taken up again, or carried out of a home it came with. */
	UFUNCTION(BlueprintCallable, Category = "DH|Furnishings") void TakenBack(FName Id);
	/** How many stand in her homes, as far as she has put them there. */
	UFUNCTION(BlueprintPure, Category = "DH|Furnishings") int32 Standing(FName Id) const;

	// ---- the shop
	/** Why it cannot be bought, or nothing when it can. */
	UFUNCTION(BlueprintPure, Category = "DH|Furnishings") FText WhyNotBuy(FName Id, int32 Number = 1) const;
	UFUNCTION(BlueprintCallable, Category = "DH|Furnishings") bool Buy(FName Id, int32 Number = 1);
	UFUNCTION(BlueprintPure, Category = "DH|Furnishings") FText WhyNotSell(FName Id) const;
	UFUNCTION(BlueprintCallable, Category = "DH|Furnishings") bool Sell(FName Id);
	/** What the Joiner's House gives for one: half of what it asks. */
	UFUNCTION(BlueprintPure, Category = "DH|Furnishings") int32 Worth(FName Id) const;

	// ---- homes
	UFUNCTION(BlueprintPure, Category = "DH|Furnishings") bool OwnsHome(FName Home) const;
	UFUNCTION(BlueprintPure, Category = "DH|Furnishings") FText WhyNotBuyHome(FName Home) const;
	UFUNCTION(BlueprintCallable, Category = "DH|Furnishings") bool BuyHome(FName Home);

	/** Something was bought, sold, put up or taken back; or a home became hers; or another game was begun. */
	FSimpleMulticastDelegate OnChanged;

	/** What the shelves are called, in the shop and wherever else they are shown. */
	static FText KindName(EDHFurnishKind Kind);

	/** For tests. */
	UFUNCTION(BlueprintPure, Category = "DH|Furnishings") FString Report() const;

private:
	UPROPERTY() TObjectPtr<UDHSaveSubsystem> Book;
	UPROPERTY() TObjectPtr<UDHPlayerProgress> Hers;
	FDelegateHandle NewGame;
};
