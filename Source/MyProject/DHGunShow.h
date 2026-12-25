// What hangs on the walls of the Gunsmith's: every weapon that is for sale, on the pegs of its kind. The pegs are marks of the city
// (arms_peg_<kind>_<n>, drawn in dh_city/cityarms.py), the weapons are those of UDHArsenal, so a new one hangs there by itself. They
// are there only while somebody is near enough to see them.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "TimerManager.h"
#include "DHGunShow.generated.h"

class UDHWeaponData;

UCLASS()
class MYPROJECT_API UDHGunShowSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	static UDHGunShowSubsystem* Get(const UObject* Context);

	/** Takes everything down and hangs it up again: after weapons.json was read anew. */
	UFUNCTION(BlueprintCallable, Category = "DH|Arsenal") void Again();
	/** For tests: how many hang, and which on which peg. */
	UFUNCTION(BlueprintPure, Category = "DH|Arsenal") FString Report() const;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }

private:
	void Look();
	void HangUp();
	void TakeDown();
	bool Hang(const UDHWeaponData& W, const FVector& At, float Yaw);

	UPROPERTY(Transient) TObjectPtr<AActor> Wall;
	TArray<FString> Hung;
	FTimerHandle Clock;
};
