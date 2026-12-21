#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DHHealthComponent.generated.h"

class UNiagaraSystem;
class UCameraShakeBase;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FDHHealthChanged, float, Health, float, Change);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FDHDestroyed, AActor*, Killer);

/** Armour and destruction for anything: takes engine damage, reports changes, and sets off an explosion at zero. */
UCLASS(ClassGroup = (DragonsHeaven), meta = (BlueprintSpawnableComponent))
class MYPROJECT_API UDHHealthComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Health") float MaxHealth = 1000.f;
	/** Damage each hit loses to the armour. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Health") float Armour = 10.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Health") TObjectPtr<UNiagaraSystem> ExplosionEffect;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Health") TSubclassOf<UCameraShakeBase> ExplosionShake;
	UPROPERTY(BlueprintReadOnly, Category = "Health") float Health = 0.f;
	UPROPERTY(BlueprintAssignable, Category = "Health") FDHHealthChanged OnHealthChanged;
	UPROPERTY(BlueprintAssignable, Category = "Health") FDHDestroyed OnDestroyed;

	UFUNCTION(BlueprintPure, Category = "Health") bool IsAlive() const { return Health > 0.f; }
	UFUNCTION(BlueprintCallable, Category = "Health") void Repair(float Amount);

protected:
	virtual void BeginPlay() override;
	UFUNCTION() void Damaged(AActor* Actor, float Damage, const UDamageType* Type, AController* By, AActor* Causer);
};
