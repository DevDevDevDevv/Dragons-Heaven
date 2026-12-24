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

	/** Taken down from behind, or so: no cry, nobody is told, and he does not fade away, since the others are to find him. He counts as felled.
	 *  With a clip he plays it where he stands and keeps its last pose, which should be lying; without one he sinks down by himself.
	 *  False when it cannot be done now: he is down already, or in the middle of falling. */
	UFUNCTION(BlueprintCallable, Category = "Fighter") bool Subdue(AActor* By, bool bKill, class UAnimSequence* Clip = nullptr);
	UFUNCTION(BlueprintPure, Category = "Fighter") bool IsSubdued() const { return bSubdued; }
	/** Dead rather than out of his senses. */
	UFUNCTION(BlueprintPure, Category = "Fighter") bool IsKilled() const { return bKilled; }
	/** Lies there to be picked up: taken down, or killed in a fight and come to rest. */
	UFUNCTION(BlueprintPure, Category = "Fighter") bool CanBeCarried() const;
	/** Somebody takes hold of him: he will not fade away any more, and nothing in him stirs. */
	void Claim();
	/** Comes to himself where he lies. The dead do not. */
	UFUNCTION(BlueprintCallable, Category = "Fighter") bool Rise(float Share = 0.6f);
	/** Hangs on somebody who carries him, and is put down again. A clip is what he looks like meanwhile, and from then on. */
	void Hold(USceneComponent* At, FName Socket, class UAnimSequence* Clip = nullptr);
	void Lay(const FVector& Ground, float Yaw, class UAnimSequence* Clip = nullptr);
	bool IsHeld() const { return bHeld; }

private:
	/** Goes with the ground he lies on, if that is something that moves. */
	void Rest();
	bool bSubdued = false, bKilled = false, bHeld = false;
};
