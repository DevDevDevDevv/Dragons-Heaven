#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DHCombatTypes.h"
#include "DHVitalsComponent.generated.h"

class UPrimitiveComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FDHVitalsHit, const FDHHit&, Hit, EDHReaction, Reaction);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FDHVitalsChanged, float, Health, float, Change);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FDHVitalsDied, const FDHHit&, Hit);
DECLARE_DYNAMIC_MULTICAST_DELEGATE(FDHVitalsRevived);
/** Lets whoever owns the body change a hit before it lands: a raised guard, a dodge. */
DECLARE_DELEGATE_OneParam(FDHHitFilter, FDHHit&);

/**
 * Health for a person. Takes hits from anything that deals engine damage or calls ApplyHit, works out which part of the body
 * was struck, and says how hard the blow throws them. Machines keep UDHHealthComponent.
 */
UCLASS(ClassGroup = (DragonsHeaven), meta = (BlueprintSpawnableComponent))
class MYPROJECT_API UDHVitalsComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UDHVitalsComponent();
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vitals") float MaxHealth = 100.f;
	/** Blows are divided by this before they stagger: 1 is ordinary, 2 takes twice the blow to move. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vitals") float Poise = 1.f;
	/** 0 is the player's side. Lock-on and enemies only go for another side. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vitals") uint8 Team = 0;
	/** Feels every hit and loses no health. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vitals") bool bInvulnerable = false;
	/** What a hit by somebody else takes, against what it would take from anybody: for the player less than 1. A fall counts in full. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vitals") float HurtShare = 1.f;
	/** Health won back by itself, in points a second, once nothing has struck for RestDelay seconds; 0 for nothing. It begins slowly. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vitals") float RestRate = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vitals") float RestDelay = 5.f;
	UPROPERTY(BlueprintReadOnly, Category = "Vitals") float Health = 0.f;

	UPROPERTY(BlueprintAssignable, Category = "Vitals") FDHVitalsHit OnHit;
	UPROPERTY(BlueprintAssignable, Category = "Vitals") FDHVitalsChanged OnHealthChanged;
	UPROPERTY(BlueprintAssignable, Category = "Vitals") FDHVitalsDied OnDied;
	UPROPERTY(BlueprintAssignable, Category = "Vitals") FDHVitalsRevived OnRevived;
	FDHHitFilter Filter;

	UFUNCTION(BlueprintPure, Category = "Vitals") bool IsAlive() const { return Health > 0.f; }
	UFUNCTION(BlueprintPure, Category = "Vitals") float GetFraction() const { return MaxHealth > 0.f ? FMath::Clamp(Health / MaxHealth, 0.f, 1.f) : 0.f; }
	/** Seconds since the last hit that was felt. */
	UFUNCTION(BlueprintPure, Category = "Vitals") float SinceHit() const;

	/** Getting better by itself just now. */
	UFUNCTION(BlueprintPure, Category = "Vitals") bool IsResting() const { return RestRate > 0.f && IsAlive() && Health < MaxHealth && SinceHit() > RestDelay; }

	/** The one way in. Returns the health lost. */
	UFUNCTION(BlueprintCallable, Category = "Vitals") float ApplyHit(FDHHit Hit);
	/** For so many seconds no single hit takes more than this share of her health; 0 takes nothing. The kinder one counts while two overlap. */
	UFUNCTION(BlueprintCallable, Category = "Vitals") void Spare(float Seconds, float Most = 0.f);
	UFUNCTION(BlueprintCallable, Category = "Vitals") void Heal(float Amount);
	UFUNCTION(BlueprintCallable, Category = "Vitals") void SetMaxHealth(float NewMax, bool bFill = true);
	UFUNCTION(BlueprintCallable, Category = "Vitals") void Revive();

	/** Vitals of an actor, or null. */
	static UDHVitalsComponent* Of(const AActor* Actor);
	/** Which part of the owner a point or a bone belongs to. */
	EDHBodyPart PartAt(const FVector& Point, FName Bone) const;

protected:
	virtual void BeginPlay() override;

	UFUNCTION() void TookPoint(AActor* Actor, float Damage, AController* By, FVector At, UPrimitiveComponent* Component, FName Bone, FVector From, const UDamageType* Type, AActor* Causer);
	UFUNCTION() void TookRadial(AActor* Actor, float Damage, const UDamageType* Type, FVector Origin, const FHitResult& Info, AController* By, AActor* Causer);
	UFUNCTION() void TookAny(AActor* Actor, float Damage, const UDamageType* Type, AController* By, AActor* Causer);

private:
	FDHHit FromEngine(float Damage, const UDamageType* Type, AController* By, AActor* Causer) const;

	/** The engine reports a point or a radial hit twice: once with its details and once as plain damage. */
	bool bTold = false;
	double LastHit = -100.0;
	double SparedUntil = -1.0;
	float SpareMost = 1.f;
};
