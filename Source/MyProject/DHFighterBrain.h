// Fights for anyone on foot who is not the player. It only wants things, as a player's keys do: a way to go, a blow, a raised guard, a
// dodge; the fight component does them. Several who fight the same person take turns: two at most go in, the others go round and wait.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DHFighterBrain.generated.h"

class ADHFighter;
class UDHFightComponent;

UCLASS(ClassGroup = (DragonsHeaven))
class MYPROJECT_API UDHFighterBrain : public UActorComponent
{
	GENERATED_BODY()

public:
	UDHFighterBrain();
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** How far it sees, how far it follows, and the distance it waits its turn at, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") float SightRange = 3500.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") float ChaseRange = 6000.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") float WaitRange = 330.f;
	/** From here it strikes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") float StrikeRange = 150.f;
	/** Seconds between its attacks, and how many people may go for one enemy at once. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") float Patience = 2.2f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") int32 Together = 2;
	/** Chances, from 0 to 1, that it guards or dodges a blow it sees coming, and that an attack of its own is a heavy one. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") float Guard = 0.45f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") float Dodge = 0.22f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") float Heavy = 0.28f;
	/** With this share of its health left it loses heart and gives ground for a while. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") float Courage = 0.28f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") float RunSpeed = 470.f;
	/** A machine this near is run from. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Brain") float MachineFear = 2600.f;

	AActor* GetEnemy() const { return Enemy.Get(); }
	FString Mood() const;

private:
	enum class EMood : uint8 { Idle, Close, Wait, Attack, Back, Flee };
	void Look(ADHFighter* Me);
	bool MayAttack(const ADHFighter* Me) const;
	/** Bends the way round people of its own side, walls and drops. */
	FVector Path(ADHFighter* Me, const FVector& Want);
	void Go(ADHFighter* Me, const FVector& Way, float Speed, float DeltaTime);

	TWeakObjectPtr<AActor> Enemy, Danger;
	EMood State = EMood::Idle;
	float InMood = 0.f, SinceLook = 10.f, NextAttack = 1.f, Side = 1.f, NextSide = 0.f, GuardLeft = 0.f, PressIn = 0.f, Clock = 0.f, SincePath = 1.f, Bend = 0.f, LostFor = 0.f;
	int32 Blows = 0;
	bool bSeenBlow = false, bBroke = false;
	float LastHealth = -1.f;
};
