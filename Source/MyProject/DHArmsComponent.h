#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DHArmsComponent.generated.h"

class ACharacter;
class UDHWeaponData;
class UStaticMeshComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FDHArmsDrawn, int32, Slot, const UDHWeaponData*, Weapon);

/**
 * What a person carries: every weapon hangs on the body where it is kept, and the one that is drawn sits in the hand. Drawing
 * one tells the fight which moves to use. Whoever chooses, a key, the weapon wheel or an enemy's brain, only calls Draw.
 */
UCLASS(ClassGroup = (DragonsHeaven), meta = (BlueprintSpawnableComponent))
class MYPROJECT_API UDHArmsComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UDHArmsComponent();

	/** What is carried, in the order of its slots. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Arms") TArray<TObjectPtr<UDHWeaponData>> Carried;

	UPROPERTY(BlueprintAssignable, Category = "Arms") FDHArmsDrawn OnDrawn;

	/** Takes the weapon of a slot in hand and puts away the one that was there; -1 is bare hands. False while she cannot change. */
	UFUNCTION(BlueprintCallable, Category = "Arms") bool Draw(int32 Slot);
	/** The next slot round, bare hands among them. */
	UFUNCTION(BlueprintCallable, Category = "Arms") bool Cycle(int32 Step = 1);
	UFUNCTION(BlueprintPure, Category = "Arms") int32 GetDrawn() const { return Drawn; }
	UFUNCTION(BlueprintPure, Category = "Arms") const UDHWeaponData* GetWeapon() const;
	UFUNCTION(BlueprintPure, Category = "Arms") bool CanChange() const;

protected:
	virtual void BeginPlay() override;

private:
	void Place(int32 Slot, bool bInHand);

	UPROPERTY(Transient) TObjectPtr<ACharacter> Body;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Parts;
	int32 Drawn = INDEX_NONE;
};
