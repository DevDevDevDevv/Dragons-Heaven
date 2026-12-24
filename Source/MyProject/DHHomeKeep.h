// How the player's homes are furnished, as it is written down in the saved game: for every home of its own, what stands where and what of the
// furniture it came with has been carried out. It knows nothing of meshes; whoever builds the rooms (UDHHomes) reads it and tells it of
// every change. What she owns but has not put up is no business of this book: that is UDHFurnishings.

#pragma once

#include "CoreMinimal.h"
#include "DHFurniture.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "DHHomeKeep.generated.h"

class UDHSaveSubsystem;

USTRUCT()
struct FDHHomeRecord
{
	GENERATED_BODY()

	/** What she has put up, and what the home came with that she has moved: found here, it no longer stands where it stood. */
	UPROPERTY() TArray<FDHPlacedPiece> Placed;
	/** What the home came with and she has carried out. */
	UPROPERTY() TArray<FGuid> Removed;

	const FDHPlacedPiece* Find(const FGuid& Key) const { return Placed.FindByPredicate([&Key](const FDHPlacedPiece& P) { return P.Key == Key; }); }
};

UCLASS()
class MYPROJECT_API UDHHomeKeep : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	static UDHHomeKeep* Get(const UObject* Context);

	/** Empty for a home nothing has been changed in. */
	const FDHHomeRecord& Home(FName Id) const;
	/** Puts a piece down, or the one with this key somewhere else. Saved a moment later. */
	void Put(FName Home, const FDHPlacedPiece& Piece);
	/** Takes a piece away. bCameWith: the home had it from the start, so it is remembered that it is gone. */
	void Take(FName Home, const FGuid& Key, bool bCameWith);
	/** Everything back to how the home came. */
	void Clear(FName Home);
	/** How many of a piece stand in all her homes together. */
	int32 Count(FName Piece) const;
	/** A game was begun or loaded: every home that is built up now has to be furnished anew. */
	FSimpleMulticastDelegate OnReset;

	/** For tests: puts a piece down by numbers; what is written about a home. */
	UFUNCTION(BlueprintCallable, Category = "DH|Homes") FString TestPut(FName Home, FName Piece, FVector At, float Yaw);
	UFUNCTION(BlueprintCallable, Category = "DH|Homes") FString Report() const;

private:
	UPROPERTY() TObjectPtr<UDHSaveSubsystem> Book;
};
