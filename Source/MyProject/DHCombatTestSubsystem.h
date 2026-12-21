// A developer's bench for combat: F6 opens a card that spawns enemies, sets their health, switches their thinking and their
// hurt on and off, clears them away, and deals test blows. It is not part of the game: it is left out of shipping builds, and
// the console variable dh.CombatTest 0 turns it off in any other.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHCombatTestSubsystem.generated.h"

class ADHFighter;
class AHUD;
class APawn;
class APlayerController;
class FDHCombatTestInput;
class SDHEnemyTestMenu;
class UCanvas;

UCLASS()
class MYPROJECT_API UDHCombatTestSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;

	UFUNCTION(BlueprintCallable, Category = "DH|Combat Test") void ToggleMenu();
	UFUNCTION(BlueprintPure, Category = "DH|Combat Test") bool IsMenuOpen() const { return Menu.IsValid(); }

	/** Sets down this many enemies of a type in a row ahead of the player. Returns how many appeared. */
	UFUNCTION(BlueprintCallable, Category = "DH|Combat Test") int32 Spawn(int32 Type, int32 Count);
	UFUNCTION(BlueprintCallable, Category = "DH|Combat Test") void RemoveAll();
	/** Clears the field, sets the same enemies down again at full health and puts the player back on her feet. */
	UFUNCTION(BlueprintCallable, Category = "DH|Combat Test") void ResetEncounter();
	UFUNCTION(BlueprintCallable, Category = "DH|Combat Test") void SetAI(bool bOn);
	UFUNCTION(BlueprintCallable, Category = "DH|Combat Test") void SetInvulnerable(bool bOn);
	UFUNCTION(BlueprintCallable, Category = "DH|Combat Test") void SetEnemyHealth(float Health);
	/** A test blow: 0 light, 1 heavy, 2 lethal. To the player, or to the locked enemy, or else the nearest one. */
	UFUNCTION(BlueprintCallable, Category = "DH|Combat Test") bool Strike(bool bPlayer, int32 Strength);
	UFUNCTION(BlueprintPure, Category = "DH|Combat Test") int32 CountAlive() const;

	TArray<FText> TypeNames() const;
	bool GameHasFocus() const;
	static bool IsSwitchedOn();

	UPROPERTY(BlueprintReadOnly, Category = "DH|Combat Test") float EnemyHealth = 100.f;
	UPROPERTY(BlueprintReadOnly, Category = "DH|Combat Test") bool bAI = true;
	UPROPERTY(BlueprintReadOnly, Category = "DH|Combat Test") bool bInvulnerable = false;
	UPROPERTY(BlueprintReadWrite, Category = "DH|Combat Test") bool bShowHealth = true;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	APlayerController* Player() const;
	ADHFighter* SpawnOne(int32 Type, const FVector& At, const FRotator& Facing);
	void Apply(ADHFighter* Fighter) const;
	void CloseMenu();
	void OnHud(AHUD* Hud, UCanvas* Canvas);

	TArray<TWeakObjectPtr<ADHFighter>> Spawned;
	/** What was asked for since the field was last cleared: type and count, so a reset can set it down again. */
	TArray<TPair<int32, int32>> Asked;
	TSharedPtr<FDHCombatTestInput> Input;
	TSharedPtr<SDHEnemyTestMenu> Menu;
	FDelegateHandle HudHandle;
};
