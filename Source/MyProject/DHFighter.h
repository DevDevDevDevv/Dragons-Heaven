#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "DHFighter.generated.h"

class UDHArmsComponent;
class UDHCombatComponent;
class UDHFightComponent;
class UDHFighterBrain;
class UDHGunComponent;
class UDHPhysiqueComponent;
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
	ADHFighter(const FObjectInitializer& Initializer);
	virtual void Tick(float DeltaTime) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Fighter") TObjectPtr<UDHVitalsComponent> Vitals;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Fighter") TObjectPtr<UDHCombatComponent> Combat;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Fighter") TObjectPtr<UDHFightComponent> Fight;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Fighter") TObjectPtr<UDHPhysiqueComponent> Physique;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Fighter") TObjectPtr<UDHFighterBrain> Brain;
	/** What it carries: fill in Arms->Carried before the fighter begins to play. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Fighter") TObjectPtr<UDHArmsComponent> Arms;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Fighter") TObjectPtr<UDHGunComponent> Gun;
	/** The dark patch on the sand under the feet, as under the Avocet. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Fighter") TObjectPtr<UStaticMeshComponent> GroundShadow;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fighter") FText DisplayName;
	/** Which kind of person this is in factions.json, and what felling them is worth. */
	UPROPERTY(BlueprintReadOnly, Category = "Fighter") FName Unit;
	int32 Marks = 0, Xp = 0;
	/** Off, the fighter stands where it is and only takes what it is given. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Fighter") bool bAIEnabled = true;

	/** Takes another figure's clips and ground patch, and its body too unless one is given: the training double wears the Avocet's, the trooper his own on her skeleton. */
	void DressAs(const ACharacter* Model, class USkeletalMesh* Body = nullptr);
};
