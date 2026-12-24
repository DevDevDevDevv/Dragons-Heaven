// The rule of the streets: inside the city people walk, take the tram or ride a speeder. Mechs and tanks may stand there, but nobody
// climbs into one within the walls, and whoever comes riding in one is stopped before the gate and climbs down.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHStreets.generated.h"

class AHUD;
class UCanvas;

UCLASS()
class MYPROJECT_API UDHStreetsSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHStreetsSubsystem, STATGROUP_Tickables); }

	/** Whether this machine cannot be ridden where it stands: anything but a speeder, inside the city. */
	UFUNCTION(BlueprintPure, Category = "DH|Streets") static bool Forbids(const AActor* Machine);
	/** The same for a place and a kind of machine. */
	static bool ForbidsAt(const UObject* Context, const UClass* Machine, const FVector& At);
	/** The player is being held before the gate. */
	UFUNCTION(BlueprintPure, Category = "DH|Streets") bool IsHeld() const { return Held > 0.f; }

	/** How far from the middle of the city the streets reach: 25 m before the gate, so that whatever is left there does not block it, cm. */
	static constexpr double Reach = 55500.0;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	void OnHud(AHUD* Hud, UCanvas* Canvas);
	/** The name of the machine she stands beside and cannot ride here; empty: none, or something else is offered. */
	FText Parked(const APawn* Me) const;
	float Held = 0.f;
	FDelegateHandle HudHandle;
};
