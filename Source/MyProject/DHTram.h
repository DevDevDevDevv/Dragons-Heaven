// The tram: trains of two carriages that go round the city on a high ring of track, one behind the other. They stop at every platform, open
// their doors on its side, wait until nobody stands in a doorway, and go on. One simply walks in; the floor carries whoever stands on it.
// The measures are those of ArtCollection/Tools/dh_city/citytram.py.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHTram.generated.h"

class AHUD;
class UCanvas;
class UDHCityData;
class UStaticMesh;
class UStaticMeshComponent;
class UTextRenderComponent;

/** A place for one passenger, in a carriage, cm. */
struct FDHTramSeat
{
	FVector At;
	float Yaw;
	bool bSit;
};

UCLASS()
class MYPROJECT_API ADHTram : public AActor
{
	GENERATED_BODY()

public:
	ADHTram();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float DeltaTime) override;

	UPROPERTY(EditAnywhere, Category = "City") TObjectPtr<UDHCityData> City;
	UPROPERTY(EditAnywhere, Category = "City") TObjectPtr<UStaticMesh> Car;
	UPROPERTY(EditAnywhere, Category = "City") TObjectPtr<UStaticMesh> Joint;
	UPROPERTY(EditAnywhere, Category = "City") TObjectPtr<UStaticMesh> Leaf;
	/** Top speed, cm/s. */
	UPROPERTY(EditAnywhere, Category = "City") float Speed = 1350.f;
	/** Seconds with the doors open. */
	UPROPERTY(EditAnywhere, Category = "City") float Wait = 15.f;
	/** At which stop it begins. */
	UPROPERTY(EditAnywhere, Category = "City") int32 First = 0;

	/** Puts the train's middle this far along the ring, cm. */
	UFUNCTION(BlueprintCallable, Category = "City") void SetAlong(float To);
	UFUNCTION(BlueprintPure, Category = "City") float GetAlong() const { return Along; }
	UFUNCTION(BlueprintPure, Category = "City") float GetPace() const { return Pace; }
	/** The stop it stands at with its doors open; -1 on the way. */
	UFUNCTION(BlueprintPure, Category = "City") int32 GetAtStop() const { return Phase == EPhase::Open ? Next : -1; }
	UFUNCTION(BlueprintPure, Category = "City") int32 GetNextStop() const { return Next; }
	/** Seconds until the doors close. */
	UFUNCTION(BlueprintPure, Category = "City") float GetStay() const { return Phase == EPhase::Open ? Rest : 0.f; }
	/** For tests: ends the wait at a stop. */
	UFUNCTION(BlueprintCallable, Category = "City") void Hurry() { Rest = FMath::Min(Rest, .1f); }
	/** The middle of the train and where it is heading. */
	void Where(FVector& At, float& Yaw) const;
	/** Somebody is still in a doorway. */
	void Hold(float Seconds) { Rest = FMath::Max(Rest, Seconds); }

	static constexpr int32 NumCars = 2;
	/** Where a carriage is; its nose is at +Y. */
	const FTransform& GetCar(int32 I) const { return Place[I]; }
	/** Whatever is to ride along can hold on to this. */
	USceneComponent* GetCarBody(int32 I) const;
	/** What the train did since the last frame. */
	FTransform GetStep() const { return Before.Inverse() * Place[0]; }
	/** In a carriage, or between the two. */
	bool Holds(const FVector& World, float Slack = 0.f) const;
	/** Which side of a carriage lies at the platform of a stop: +1 or -1 along its X. */
	float SideAt(int32 Stop, int32 I) const;
	static const TArray<FDHTramSeat>& Seats();
	/** Middles of the doorways along a carriage, cm. */
	static constexpr float Doorway[2] = {-310.f, 210.f};
	static constexpr float Floor = 50.f;

private:
	void Lay(double To);
	enum class EPhase : uint8 { Run, Opening, Open, Closing, Ready };

	FVector RailAt(double D) const;
	/** How far the way is free, cm. */
	double Free();
	void SetDoors(float To);
	void Write();
	float May(double D) const;

	UPROPERTY(VisibleAnywhere, Category = "City") TArray<TObjectPtr<UStaticMeshComponent>> Cars;
	UPROPERTY(VisibleAnywhere, Category = "City") TArray<TObjectPtr<UStaticMeshComponent>> Leaves;
	UPROPERTY(VisibleAnywhere, Category = "City") TObjectPtr<UStaticMeshComponent> Bellows;
	UPROPERTY(VisibleAnywhere, Category = "City") TArray<TObjectPtr<UTextRenderComponent>> Words;

	FTransform Place[NumCars], Before;
	/** How fast it may go at each point of the ring, every two metres: slower in bends. */
	TArray<float> Pacing;
	double Along = 0;
	float Pace = 0.f, Push = 0.f, Rest = 0.f, Doors = 0.f, Rang = -100.f;
	int32 Next = 0;
	EPhase Phase = EPhase::Open;
	bool bBlocked = false;
	friend class UDHTramLine;
};

/** All the trains, and what the player has to do with them. */
UCLASS()
class MYPROJECT_API UDHTramLine : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHTramLine, STATGROUP_Tickables); }

	const TArray<TObjectPtr<ADHTram>>& GetTrains() const { return Trains; }
	void Add(ADHTram* T);
	void Remove(ADHTram* T);
	/** The train the player is in. */
	UFUNCTION(BlueprintPure, Category = "City") ADHTram* GetRidden() const { return Ridden; }
	/** The stop on whose platform the player stands; -1: none. */
	UFUNCTION(BlueprintPure, Category = "City") int32 GetPlatform() const { return Platform; }
	/** The train with its doors open at a stop. */
	ADHTram* GetStanding(int32 Stop) const;
	/** About how many seconds until the next train opens its doors at a stop. */
	UFUNCTION(BlueprintPure, Category = "City") float GetDue(int32 Stop) const;
	ADHTram* GetNearest(const FVector& To) const;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	void OnHud(AHUD* Hud, UCanvas* Canvas);

	UPROPERTY(Transient) TArray<TObjectPtr<ADHTram>> Trains;
	UPROPERTY(Transient) TObjectPtr<ADHTram> Ridden;
	int32 Platform = -1;
	/** How much of the strip shows. */
	float Shown = 0.f;
	FDelegateHandle HudHandle;
};
