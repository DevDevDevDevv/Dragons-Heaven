// Whoever sits in a hovering machine that is not the player: chooses an enemy, drives and shoots. A tank keeps its distance and circles; a
// speeder makes runs, past its enemy and round again. With nobody to fight it drives a slow beat round the place it belongs to.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DHHoverBrain.generated.h"

class ADHHoverVehicle;

USTRUCT(BlueprintType)
struct FDHHoverTactics
{
	GENERATED_BODY()

	/** The distance it likes to fight at, cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tactics") float Near = 3500.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tactics") float Far = 8000.f;
	/** Does not stand off but comes past at full speed, again and again. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tactics") bool bRuns = false;
	/** How far off the barrel may be when it shoots, in degrees. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tactics") float Slack = 1.6f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tactics") float SecondRange = 6500.f;
	/** Seconds between one choice of place and the next. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tactics") float Patience = 5.f;
	/** How far its aim wanders at 100 m, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tactics") float Wander = 300.f;
};

UCLASS(ClassGroup = (DragonsHeaven))
class MYPROJECT_API UDHHoverBrain : public UActorComponent
{
	GENERATED_BODY()

public:
	UDHHoverBrain();
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") FDHHoverTactics Tactics;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") float Awareness = 22000.f;
	/** Where it belongs, and how far from there it drives about while nothing happens; 0: it stands. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") FVector Home = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") float Roam = 2500.f;

	void Think(float DeltaTime);
	/** Rides in a band: as long as nobody is attacked, it keeps to the place it is told, at the speed it is told, cm/s. Told again and again. */
	void Follow(const FVector& Place, float Speed) { LedTo = Place; LedSpeed = Speed; SinceLed = 0.f; }
	void Felt(AActor* Causer);
	AActor* GetEnemy() const { return Enemy.Get(); }
	bool IsAwake() const { return Enemy.IsValid(); }

private:
	void Choose(ADHHoverVehicle* V);
	void Place(ADHHoverVehicle* V, float Away);
	void Drive(ADHHoverVehicle* V, float Share, bool bRush);
	bool Sees(const ADHHoverVehicle* V, const AActor* Who) const;
	/** Keeps room between itself and other machines: hulls that have run into each other never come free by steering. */
	void Part(ADHHoverVehicle* V, float DeltaTime);

	TWeakObjectPtr<AActor> Enemy;
	FVector Goal = FVector::ZeroVector, Held = FVector::ZeroVector;
	float Clock = 0.f, SinceChoice = 10.f, SincePath = 1.f, Left = 0.f, Bend = 0.f, Side = 1.f, Stuck = 0.f, Back = 0.f;
	bool bSees = false, bComing = true;
	FVector LedTo = FVector::ZeroVector;
	float LedSpeed = 0.f, SinceLed = 100.f;
	TArray<TWeakObjectPtr<AActor>> Mates;
};
