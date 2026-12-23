// The dust that hangs behind whoever crosses the sand fast. Each machine leaves a row of clouds along its way; they rise, spread, thin out and
// drift with the wind for a minute, so that a band of riders is seen by its dust long before the riders themselves can be made out.
// All clouds of the world are one mesh with many instances: how each grows is worked out by the material (Content/Python/dh_convoy.py) from its age.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHDust.generated.h"

class UInstancedStaticMeshComponent;

UCLASS()
class MYPROJECT_API UDHDustSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static UDHDustSubsystem* Get(const UObject* Context);
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Tick(float DeltaSeconds) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHDustSubsystem, STATGROUP_Tickables); }

	/** Whoever this is has moved to a place on the sand, world cm, at a speed, cm/s: leaves clouds along the way since last time. Weight: 1 for a speeder, more for heavy machines. Hang: how much of their time the clouds last. */
	void Ride(uint32 Who, const FVector& Ground, float Speed, float Weight = 1.f, float Hang = 1.f);
	/** One cloud: how wide it will get and how many seconds it lasts, metres. */
	void Cloud(const FVector& Ground, float Wide, float Lasts, float Thick);
	/** Height of the open desert at a place, cm; from the file, so also where the land itself has not been brought in. */
	static double Height(double X, double Y);
	UFUNCTION(BlueprintCallable, Category = "DH|Dust") FString Report() const;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }

private:
	void Vehicles();
	/** Throws out what has blown away and puts the furthest first, so that near clouds are drawn over far ones. */
	void Lay();

	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Clouds;
	struct FWay { FVector Last = FVector::ZeroVector; float Since = 0.f; double Seen = 0.; };
	struct FPuff { FVector At; double Born; float Lasts, Size, Own, Thick, Far; };
	TMap<uint32, FWay> Ways;
	TArray<FPuff> Puffs;
	TArray<FTransform> Places;
	float SinceLook = 0.f, SinceLay = 0.f;
	FRandomStream Dice = FRandomStream(5);
};
