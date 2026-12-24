#pragma once

#include "Components/ActorComponent.h"
#include "CoreMinimal.h"
#include "DHShipTanks.generated.h"

class ADHAirship;
class ADHHoverTank;

/**
 * The hover tanks of the Imperial airship: while it stands at the station two of them come down the ramp, go once round the ship and park on
 * the apron, and the next two set out. Their way is in ship_tanks.json (made by dh_ship/tanks.py, clear of masts, crates and legs).
 * They stop for people, see nobody and cannot be boarded: scenery, until Fight() lets them loose.
 */
UCLASS()
class MYPROJECT_API UDHShipTanks : public UActorComponent
{
	GENERATED_BODY()

public:
	UDHShipTanks();
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	/** From now on they fight whoever of the other side they see. */
	UFUNCTION(BlueprintCallable, Category = "Airship") void Fight();
	/** How many there are at the moment. */
	UFUNCTION(BlueprintPure, Category = "Airship") int32 Num() const { return Tanks.Num(); }

private:
	struct FTank
	{
		TWeakObjectPtr<ADHHoverTank> Who;
		/** Its way, in the world; how far along it is, cm. */
		TArray<FVector> Way;
		double Along = 0.;
		/** Seconds until it sets out; and how long somebody has stood in its way. */
		float Wait = 0.f, Look = 0.f;
		int32 Park = 0;
		bool bRound = false, bHeld = false;
	};
	bool Read();
	void Come();
	void Go();
	void Drive(FTank& T, float DeltaTime);
	bool Blocked(const ADHHoverTank& V) const;
	static FVector On(const TArray<FVector>& Way, double Along);
	static double Length(const TArray<FVector>& Way);
	TArray<FVector> Round(int32 Park, bool bFromMouth) const;

	TArray<FTank> Tanks;
	TArray<FVector> Loop;
	TArray<TArray<FVector>> Parks;
	TSharedPtr<struct FStreamableHandle> Loading;
	float Since = 0.f;
	bool bRead = false;
};
