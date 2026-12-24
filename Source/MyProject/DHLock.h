// Locks that are picked. She kneels before one and feels for its pins, one after the other: the pick is turned to the side a pin hangs on
// and lifted; turned wrongly it binds, strains and slips, which can be heard and lets the last pin fall again. The world goes on meanwhile:
// she can look round, stops with a key at any moment, and a blow ends it. Pins that are up stay up for a while.
// A door asks IsOpen or listens to OnLock; it does not have to know how the lock was opened.

#pragma once

#include "CoreMinimal.h"
#include "DHStealth.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHLock.generated.h"

class ADHAvocet;
class AHUD;
class UCanvas;

struct FDHLockDef
{
	/** How many pins it has: 3 is a store room, 6 the archive of an airship. */
	int32 Pins = 4;
	/** How exactly the pick has to be turned, as a share of its whole swing, and seconds until the pins of a lock she has left fall again. */
	float Room = 0.1f, Falls = 45.f;
	/** What is written beside the key, and what the story is told once it is open. */
	FText Name;
	FName Fact;
	/** Whether she has the key to it, and what the key is called: then the lock is opened with it at once. */
	TFunction<bool()> HasKey;
	FText Key;
};

USTRUCT()
struct FDHLocksPage
{
	GENERATED_BODY()

	UPROPERTY() TArray<FName> Open;
};

UCLASS()
class MYPROJECT_API UDHLockSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static UDHLockSubsystem* Get(const UObject* Context);
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHLockSubsystem, STATGROUP_Tickables); }

	/** At: where she kneels, on the floor, and which way she faces there. Opened is called when she has done it, and at once when the lock is open
	 *  already in the saved game. A lock may stand on either side of a door: two calls with the same name. */
	void Add(FName Id, const FDHSpot& At, const FDHLockDef& Def, TFunction<void()> Opened = nullptr);
	/** Takes away all that belongs to this carrier. What is open stays open. */
	void Clear(USceneComponent* Carrier);
	UFUNCTION(BlueprintPure, Category = "DH|Lock") bool IsOpen(FName Id) const { return Open.Contains(Id); }
	/** From outside: a key, an alarm that bolts every door again. */
	UFUNCTION(BlueprintCallable, Category = "DH|Lock") void SetOpen(FName Id, bool bOpen);
	DECLARE_MULTICAST_DELEGATE_TwoParams(FOnLock, FName /*Id*/, bool /*bOpen*/);
	FOnLock OnLock;

	/** She is at one now. */
	UFUNCTION(BlueprintPure, Category = "DH|Lock") bool IsBusy() const { return Now != INDEX_NONE; }
	UFUNCTION(BlueprintCallable, Category = "DH|Lock") void Leave();

	/** For tests: begins at once, wherever she is; plays by itself with this much skill, 0 to 1; and what it looks like. */
	UFUNCTION(BlueprintCallable, Category = "DH|Lock") bool TestLock(FName Id, FVector Feet, float Yaw, int32 Pins);
	UFUNCTION(BlueprintCallable, Category = "DH|Lock") void TestHand(float Skill) { Robot = Skill; }
	UFUNCTION(BlueprintPure, Category = "DH|Lock") FString Report() const;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }

private:
	struct FPin { float Side = 0.f; bool bUp = false; };
	struct FLock { FName Id; FDHSpot At; bool bCarried = false; FDHLockDef Def; TFunction<void()> Opened; TArray<FPin> Pins; float Left = 0.f; };
	bool Begin(int32 I);
	void Work(FLock& L, float Turn, bool bLift, float DeltaSeconds);
	void Slip(FLock& L);
	void OnHud(AHUD* Hud, UCanvas* Canvas);
	void Sound(const TCHAR* Name, float Volume, float Pitch) const;
	ADHAvocet* Her() const;

	TArray<FLock> Locks;
	TSet<FName> Open;
	int32 Now = INDEX_NONE, Pin = 0;
	/** Where the pick is turned to, -1 to 1; how far the pin is up; how much it strains; and seconds since a pin came up, since it slipped, since she began. */
	float Pick = 0.f, Lift = 0.f, Strain = 0.f, SinceUp = 10.f, SinceSlip = 10.f, Clock = 0.f, Held = 0.f;
	bool bNear = false;
	float Robot = -1.f, RobotAt = 0.f;
	FDelegateHandle HudHandle;
};
