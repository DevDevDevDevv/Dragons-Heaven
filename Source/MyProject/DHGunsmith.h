// The Gunsmith's: the counter in the shop on the market street. It has no list and no money of its own. What stands in UDHArsenal and has a
// price is for sale, paid with the Marks of the player's record. At the counter the view goes over to the step behind it, where whatever is
// looked at lies as the thing it is, turned by hand, beside the sheet with its numbers.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHGunsmith.generated.h"

class ACameraActor;
class ADHAvocet;
class APlayerController;
class UDHWeaponData;
class USceneComponent;

UCLASS()
class MYPROJECT_API UDHGunsmithSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHGunsmithSubsystem, STATGROUP_Tickables); }
	static UDHGunsmithSubsystem* Get(const UObject* Context);

	/** The view goes to the step and the sheet comes out. */
	UFUNCTION(BlueprintCallable, Category = "DH|Gunsmith") bool OpenShop();
	UFUNCTION(BlueprintPure, Category = "DH|Gunsmith") bool IsOpen() const { return bUp; }
	/** Lays this one on the step. */
	UFUNCTION(BlueprintCallable, Category = "DH|Gunsmith") void Show(FName Weapon);
	/** Turns it, and comes nearer: 0 all of it, 1 close. */
	void Turn(float Degrees, float Tilt = 0.f);
	void Nearer(float By) { WantNear = FMath::Clamp(WantNear + By, 0.f, 1.f); }
	/** For tests. */
	UFUNCTION(BlueprintPure, Category = "DH|Gunsmith") FString Report() const;

	/** The sheet is drawn for this window and scaled to the real one; what is left of SheetEdge belongs to the weapon. */
	static constexpr float WindowW = 1600.f;
	static constexpr float WindowH = 900.f;
	static constexpr float SheetEdge = 936.f;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }

private:
	APlayerController* Player() const;
	ADHAvocet* Her() const;
	bool UseDesk();
	void Leave();
	void Place(float DeltaSeconds, bool bAtOnce);

	UPROPERTY(Transient) TObjectPtr<ACameraActor> View;
	/** The step, what turns on it, and the weapon in its pieces. */
	UPROPERTY(Transient) TObjectPtr<AActor> Stand;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> Spin;
	FName Shown;
	/** The middle of what lies there, and the way into the room from it. */
	FVector Middle = FVector::ZeroVector;
	float Out = 0.f, Long = 60.f, High = 30.f;
	float Yaw = 0.f, WantYaw = 0.f, Tilt = 0.f, WantTilt = 0.f, Near = 0.f, WantNear = 0.f, Far = 200.f, Swing = 0.f, Rested = 0.f;
	bool bUp = false;
};
