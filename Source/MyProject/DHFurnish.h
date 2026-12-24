// Arranging the furniture of a home by hand. While it is open the view walks about the rooms by itself, a piece hangs on the mouse and shows
// at once whether it may stand there, and the sheet on the left offers whatever she has put by (SDHFurnish). Where a piece may stand is
// decided by UDHHomesSubsystem, what is owned by UDHFurnishings, and what stands where is written down by UDHHomeKeep.

#pragma once

#include "CoreMinimal.h"
#include "DHFurniture.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHFurnish.generated.h"

class ACameraActor;
class ADHAvocet;
class APlayerController;
class UDHHomesSubsystem;

/** A piece in hand: the one that was taken, or something that stands on it and comes along. */
USTRUCT()
struct FDHHeldPiece
{
	GENERATED_BODY()

	UPROPERTY() TObjectPtr<ADHFurniture> Piece;
	/** Where it stood before, in the frame of the home. */
	FDHPlacedPiece Was;
	/** Where it stands on the first one, in that one's frame. */
	FVector Rel = FVector::ZeroVector;
	float RelYaw = 0.f;
};

UCLASS()
class MYPROJECT_API UDHFurnishSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual bool IsTickable() const override { return (bUp || bAtHome) && Super::IsTickable(); }
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHFurnishSubsystem, STATGROUP_Tickables); }
	static UDHFurnishSubsystem* Get(const UObject* Context);

	/** Opens the sheet for the home she stands in: to arrange it when it is hers, or to buy it. */
	UFUNCTION(BlueprintCallable, Category = "DH|Furnish") bool Open();
	UFUNCTION(BlueprintCallable, Category = "DH|Furnish") void Close();
	UFUNCTION(BlueprintPure, Category = "DH|Furnish") bool IsUp() const { return bUp; }
	UFUNCTION(BlueprintPure, Category = "DH|Furnish") FName GetHome() const { return Home; }
	bool IsHers() const;

	// ---- what the sheet and the keys ask for
	/** Walks and turns the view: X ahead, Y to the right, each -1 to 1; the turn in degrees. */
	void Walk(const FVector2D& Way) { Going = Way; }
	void Turn(float Yaw, float Pitch);
	/** Where the mouse is in the picture, 0 to 1 each way. */
	void Point(const FVector2D& InPicture) { Mouse = InPicture; }
	/** The mouse is over the sheet: nothing in the room is pointed at. */
	void Off(bool bOff) { bOffRoom = bOff; }

	/** A new one of these from what is put by hangs on the mouse. False when there is none. */
	UFUNCTION(BlueprintCallable, Category = "DH|Furnish") bool TakeNew(FName Piece);
	/** The piece that is pointed at, with whatever stands on it. */
	UFUNCTION(BlueprintCallable, Category = "DH|Furnish") bool PickUp();
	/** Sets down what is in hand; false when it cannot stand there. */
	UFUNCTION(BlueprintCallable, Category = "DH|Furnish") bool PutDown();
	/** Back to where it stood, or back to what is put by. */
	UFUNCTION(BlueprintCallable, Category = "DH|Furnish") void LetGo();
	/** What is in hand, or pointed at, goes to what is put by. */
	UFUNCTION(BlueprintCallable, Category = "DH|Furnish") bool PutBy();
	/** Turns what is in hand by a step. */
	UFUNCTION(BlueprintCallable, Category = "DH|Furnish") void Rotate(int32 Steps);
	UFUNCTION(BlueprintCallable, Category = "DH|Furnish") void SetGrid(bool bOn) { bGrid = bOn; }
	UFUNCTION(BlueprintPure, Category = "DH|Furnish") bool HasGrid() const { return bGrid; }

	const FDHFurnitureDef* InHand() const { return Held.Num() && Held[0].Piece ? &Held[0].Piece->Row() : nullptr; }
	const FDHFurnitureDef* Pointed() const { return Under.IsValid() ? &Under->Row() : nullptr; }
	int32 HeldCount() const { return Held.Num(); }
	/** Why what is in hand cannot stand where it is; empty when it can. */
	const FText& Why() const { return Reason; }

	/** For tests: puts what is in hand to a place in the home instead of the mouse, until it is set down or let go; what is going on. */
	UFUNCTION(BlueprintCallable, Category = "DH|Furnish") FString TestAt(FVector At, float Yaw);
	UFUNCTION(BlueprintCallable, Category = "DH|Furnish") bool TestPick(FVector At);
	UFUNCTION(BlueprintCallable, Category = "DH|Furnish") void TestPoint(FVector2D InPicture) { Mouse = InPicture; }
	UFUNCTION(BlueprintCallable, Category = "DH|Furnish") void TestView(FVector At, float Yaw, float Pitch);
	UFUNCTION(BlueprintCallable, Category = "DH|Furnish") FString Report() const;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }

private:
	APlayerController* Player() const;
	UDHHomesSubsystem* Homes() const;
	void End();
	void MoveView(float DeltaSeconds);
	bool Ray(FVector& From, FVector& Way) const;
	/** Which piece the mouse is on. */
	void Seek();
	/** Where what is in hand comes to stand under the mouse. */
	void Follow();
	void Lay(const FVector& At, float Yaw);
	bool Grip(ADHFurniture* Piece);
	void Shine(ADHFurniture* Piece);
	FDHPlacedPiece Placed(const ADHFurniture* Piece) const;
	TArray<ADHFurniture*> Carried() const;

	UPROPERTY(Transient) TObjectPtr<ACameraActor> View;
	UPROPERTY() TArray<FDHHeldPiece> Held;
	TWeakObjectPtr<ADHFurniture> Under;
	FName Home;
	FVector2D Going = FVector2D::ZeroVector, Mouse = FVector2D(0.6, 0.55);
	FRotator Facing = FRotator::ZeroRotator, Seen = FRotator::ZeroRotator;
	FVector Eye = FVector::ZeroVector, Pace = FVector::ZeroVector;
	/** In the frame of the home. */
	FVector At = FVector::ZeroVector;
	float Yaw = 0.f;
	/** The turn she has given it, over the one the wall gives. */
	float Own = 0.f;
	FText Reason;
	bool bUp = false, bAtHome = false, bGrid = true, bNew = false, bOffRoom = false, bByNumbers = false;
	FDelegateHandle HomeHandle;
};
