// The Joiner's House, where furniture is sold. The piece that is marked on the sheet stands on the round step in the shop, turning slowly,
// and the camera stands before it; the sheet lies on the right (SDHFurnishers). What is for sale is read from furniture.json, buying and
// selling is done by UDHFurnishings: this only shows.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHShowroom.generated.h"

class ACameraActor;
class ADHAvocet;
class ADHFurniture;
class APlayerController;
struct FDHCityMark;

UCLASS()
class MYPROJECT_API UDHShowroomSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHShowroomSubsystem, STATGROUP_Tickables); }
	virtual bool IsTickable() const override { return bUp && Super::IsTickable(); }
	static UDHShowroomSubsystem* Get(const UObject* Context);

	/** The sheet comes out and the camera goes to the step. */
	UFUNCTION(BlueprintCallable, Category = "DH|Showroom") bool OpenShop();
	UFUNCTION(BlueprintPure, Category = "DH|Showroom") bool IsUp() const { return bUp; }
	/** Puts this piece on the step, or nothing. */
	UFUNCTION(BlueprintCallable, Category = "DH|Showroom") void Show(FName Piece);
	UFUNCTION(BlueprintPure, Category = "DH|Showroom") FName Shown() const { return Now; }
	/** Turns it by hand; it goes on turning by itself after a while. */
	UFUNCTION(BlueprintCallable, Category = "DH|Showroom") void TurnPiece(float Degrees);
	/** 0 all of it, 1 close to it. */
	UFUNCTION(BlueprintCallable, Category = "DH|Showroom") void Nearer(float To) { WantNear = FMath::Clamp(To, 0.f, 1.f); }
	/** For tests. */
	UFUNCTION(BlueprintPure, Category = "DH|Showroom") FString Report() const;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }

private:
	APlayerController* Player() const;
	const FDHCityMark* Mark(FName Name) const;
	bool UseDesk();
	void End();
	void Place(float DeltaSeconds, bool bAtOnce);

	UPROPERTY(Transient) TObjectPtr<ACameraActor> View;
	UPROPERTY(Transient) TObjectPtr<ADHFurniture> Piece;
	/** The step, and the way out into the room from it. */
	FTransform Step;
	FName Now;
	bool bUp = false;
	float Turned = 0.f, WantTurned = 0.f, Rests = 0.f, Near = 0.f, WantNear = 0.f, Far = 400.f, Middle = 60.f, Grown = 1.f;
};
