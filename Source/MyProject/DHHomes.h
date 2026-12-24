// The homes in the city as places one can walk into: the front door, the furniture that stands inside while she is near, and the rules for
// where a piece may stand. What stands where is written down by UDHHomeKeep, what she owns by UDHFurnishings; arranging it by hand is
// UDHFurnishSubsystem (DHFurnish.h). Nothing here runs every frame but a door while it swings and a home while it fills.

#pragma once

#include "CoreMinimal.h"
#include "DHFurniture.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHHomes.generated.h"

class ADHAvocet;
class AStaticMeshActor;
struct FStreamableHandle;

/** A home as it stands in the world now. */
USTRUCT()
struct FDHHomeNow
{
	GENERATED_BODY()

	FName Id;
	const FDHHomeDef* Def = nullptr;
	const FDHHomeShell* Shell = nullptr;
	FTransform Frame;
	UPROPERTY() TObjectPtr<AStaticMeshActor> Leaf;
	UPROPERTY() TArray<TObjectPtr<ADHFurniture>> Pieces;
	/** What is still to be put up, last first. */
	TArray<FDHPlacedPiece> Waiting;
	TSharedPtr<FStreamableHandle> Load;
	bool bNear = false, bOpen = false, bHers = false;
	/** How far the door has swung, 0 to 1. */
	float Swung = 0.f;
	bool bSolid = true;

	FVector DoorStep() const { return Frame.TransformPosition(Shell->Door + FVector(Shell->DoorSize.X * 0.5, 0.0, 0.0)); }
};

UCLASS()
class MYPROJECT_API UDHHomesSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual bool IsTickable() const override { return bBusy && Super::IsTickable(); }
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHHomesSubsystem, STATGROUP_Tickables); }
	static UDHHomesSubsystem* Get(const UObject* Context);

	/** The home she stands in, or none; whether or not it is hers. */
	UFUNCTION(BlueprintPure, Category = "DH|Homes") FName Inside() const { return Now; }
	const FDHHomeNow* Find(FName Home) const { return Homes.FindByPredicate([Home](const FDHHomeNow& H) { return H.Id == Home; }); }

	/** The front door. */
	UFUNCTION(BlueprintCallable, Category = "DH|Homes") bool SwingDoor(FName Home, bool bOpen);

	// ---- for whoever arranges the furniture. Places are in the frame of the home; the record is not touched here
	/** Puts a piece into the room, ready to be used. */
	ADHFurniture* PutUp(FName Home, const FDHPlacedPiece& Piece);
	void MoveTo(ADHFurniture* Piece, const FVector& At, float Yaw);
	void TakeDown(ADHFurniture* Piece);
	/** Whatever stands on this one. */
	TArray<ADHFurniture*> StandingOn(const ADHFurniture* Piece) const;
	/** Why a piece cannot stand there, or nothing when it can. But: pieces that do not count, because they are being carried. */
	FText WhyNot(FName Home, const FDHFurnitureDef& Def, const FVector& At, float Yaw, const TArray<ADHFurniture*>& But) const;
	/** The room over whose floor this point lies, in the frame of the home. More: so far beside it counts as well. */
	static const FDHRoomDef* RoomAt(const FDHHomeShell& Shell, const FVector2D& P, float More = 0.f);
	static bool Covers(const FDHFurnitureDef& Def, const FVector& At, float Yaw, const FVector2D& P);

	/** For tests: puts her before the door of a home (or in the middle of its first room), tells what stands there, and tries the rules on every piece. */
	UFUNCTION(BlueprintCallable, Category = "DH|Homes") bool TestGo(FName Home, bool bInside);
	UFUNCTION(BlueprintCallable, Category = "DH|Homes") FString Report() const;
	UFUNCTION(BlueprintCallable, Category = "DH|Homes") FString TestRules(FName Home) const;
	UFUNCTION(BlueprintCallable, Category = "DH|Homes") FString TestWhyNot(FName Home, FName Piece, FVector At, float Yaw) const;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }

private:
	ADHAvocet* Her() const;
	/** Five times a second: which homes are near, whether she is in one, doors that nobody needs open. */
	void Look();
	void Fill(FDHHomeNow& H);
	void Empty(FDHHomeNow& H);
	void Refill();
	void Owners();
	void Serve(const FDHHomeNow& H, ADHFurniture* Piece) const;
	void SetInside(FName Home);
	bool DoorFree(const FDHHomeNow& H) const;
	FDHHomeNow* Grab(FName Home) { return const_cast<FDHHomeNow*>(Find(Home)); }

	UPROPERTY() TArray<FDHHomeNow> Homes;
	FName Now;
	bool bBusy = false;
	FTimerHandle Timer;
	FDelegateHandle ResetHandle, OwnHandle;
};
