// What the city sounds like from where one stands: voices where people are, pots and knives in the market, the foundry's press, water at
// the fountains, wind in empty streets, the tram overhead. A handful of loops whose loudness follows the place; looked at a few times a second.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHCityAmbience.generated.h"

class ADHTram;
class UAudioComponent;

UCLASS()
class MYPROJECT_API UDHCityAmbience : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Tick(float DeltaSeconds) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHCityAmbience, STATGROUP_Tickables); }
	/** For tests: how loud each loop is meant to be. */
	UFUNCTION(BlueprintCallable, Category = "DH|City") FString Report() const;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	enum ELoop { Crowd, Market, Works, Wind, Storm, Water, Tram, Num };
	void Listen();

	UPROPERTY(Transient) TArray<TObjectPtr<UAudioComponent>> Loops;
	TWeakObjectPtr<ADHTram> Line;
	TArray<FVector> Fountains;
	float Want[Num] = {}, Now[Num] = {};
	float Next = 1.f;
	bool bFound = false;
};
