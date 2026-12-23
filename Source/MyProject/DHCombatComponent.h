#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DHCombatTypes.h"
#include "DHCombatComponent.generated.h"

class ACharacter;
class AHUD;
class UCanvas;
class UDHVitalsComponent;

/** What a fighter is doing. Only one at a time, and each says what may interrupt it. */
UENUM(BlueprintType)
enum class EDHCombatState : uint8
{
	Free,
	Attack,
	Block,
	Dodge,
	/** Thrown off balance by a blow. */
	Hit,
	/** On the ground, getting up. */
	Down,
	Dead
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FDHCombatStateChanged, EDHCombatState, State, EDHCombatState, Before);

/**
 * The fighting state of a person on foot, player or enemy: takes what the vitals report and turns it into being thrown back,
 * going down, dying and, for the player, coming back. Attacks, guards and dodges are states of the same machine.
 */
UCLASS(ClassGroup = (DragonsHeaven), meta = (BlueprintSpawnableComponent))
class MYPROJECT_API UDHCombatComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UDHCombatComponent();
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** Seconds off balance after a staggering blow, and on the ground after a knockdown. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat") float StaggerTime = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat") float DownTime = 1.7f;
	/** The player comes back at the last safe ground; anyone else is cleared away. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat") bool bRespawns = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat") float RespawnDelay = 2.4f;
	/** Seconds a body stays before it is cleared away. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat") float BodyTime = 8.f;
	/** Draws the owner's health on the screen while a player drives them. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat") bool bShowHealth = true;

	UPROPERTY(BlueprintAssignable, Category = "Combat") FDHCombatStateChanged OnStateChanged;

	UFUNCTION(BlueprintPure, Category = "Combat") EDHCombatState GetState() const { return State; }
	/** Seconds in the present state. */
	UFUNCTION(BlueprintPure, Category = "Combat") float GetStateTime() const { return StateTime; }
	/** Free to start something new. */
	UFUNCTION(BlueprintPure, Category = "Combat") bool CanAct() const { return State == EDHCombatState::Free; }
	/** Legs answer to their owner. */
	UFUNCTION(BlueprintPure, Category = "Combat") bool CanMove() const { return State == EDHCombatState::Free || State == EDHCombatState::Block; }
	/** The last blow that threw the owner, for whoever poses the body. */
	const FDHHit& GetLastHit() const { return LastHit; }
	EDHReaction GetLastReaction() const { return LastReaction; }

	/** Enters a state for a time; 0 holds it until something else ends it. */
	void Enter(EDHCombatState NewState, float Seconds = 0.f);
	/** Changes how long the present state lasts, counted from when it began. */
	void SetStateLength(float Seconds) { StateLength = Seconds; }

protected:
	virtual void BeginPlay() override;
	/** What the last blows took, still shown pale on the strip for a moment. */
	float Shown = 1.f;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	UFUNCTION() void Struck(const FDHHit& Hit, EDHReaction Reaction);
	UFUNCTION() void Died(const FDHHit& Hit);
	UFUNCTION() void Revived();

private:
	void Respawn();
	void OnHud(AHUD* Hud, UCanvas* Canvas);

	UPROPERTY(Transient) TObjectPtr<UDHVitalsComponent> Vitals;
	EDHCombatState State = EDHCombatState::Free;
	float StateTime = 0.f, StateLength = 0.f;
	FDHHit LastHit;
	EDHReaction LastReaction = EDHReaction::None;
	FVector SafeSpot = FVector::ZeroVector;
	float SafeFor = 0.f;
	bool bFaded = false;
	FDelegateHandle HudHandle;
};
