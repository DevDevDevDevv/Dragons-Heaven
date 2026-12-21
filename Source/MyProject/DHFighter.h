#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "DHFighter.generated.h"

class UDHCombatComponent;
class UDHVitalsComponent;
class UStaticMeshComponent;

/**
 * Anyone on foot who is not the player: built like the Avocet, on her skeleton, so every clip made for one serves the other.
 * Which body it wears, and how it fights, is set by whoever spawns it.
 */
UCLASS(Blueprintable)
class MYPROJECT_API ADHFighter : public ACharacter
{
	GENERATED_BODY()

public:
	ADHFighter();
	virtual void Tick(float DeltaTime) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Fighter") TObjectPtr<UDHVitalsComponent> Vitals;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Fighter") TObjectPtr<UDHCombatComponent> Combat;
	/** The dark patch on the sand under the feet, as under the Avocet. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Fighter") TObjectPtr<UStaticMeshComponent> GroundShadow;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fighter") FText DisplayName;
	/** Off, the fighter stands where it is and only takes what it is given. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fighter") bool bAIEnabled = true;

	/** Wears another figure's body, clips and ground patch: the training double wears the Avocet's. */
	void DressAs(const ACharacter* Model);
};
