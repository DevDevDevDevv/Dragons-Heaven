// Graphics settings for the Dragon's Heaven levels: the option table, saving, applying, and the M key that opens the menu.

#pragma once

#include "CoreMinimal.h"
#include "Containers/Ticker.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "DHGraphicsSubsystem.generated.h"

class APostProcessVolume;
class UMaterialParameterCollection;
class FDHMenuInput;
class SDHSettingsMenu;
class SDHFrameCounter;
class UDHGraphicsSubsystem;

/** One line of the settings menu. */
struct FDHOption
{
	FName Key;
	FText Name;
	FText Hint;
	int32 Page = 0;
	TArray<FText> Choices;
	/** Choice used by each preset, in the order of UDHGraphicsSubsystem::PresetNames. INDEX_NONE means presets leave it alone. */
	TArray<int32> Presets;
	int32 Default = 0;
	TFunction<void(UDHGraphicsSubsystem&, int32)> Apply;
	/** Returns the reason a choice cannot be used on this computer, or empty text when it can. */
	TFunction<FText(int32)> Blocked;
	int32 Value = 0;
};

UCLASS()
class MYPROJECT_API UDHGraphicsSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	UFUNCTION(BlueprintCallable, Category = "DH|Settings")
	void ToggleMenu();

	UFUNCTION(BlueprintPure, Category = "DH|Settings")
	bool IsMenuOpen() const { return Menu.IsValid(); }
	/** The sheet gets the keys back from whatever lay over it. */
	void TakeKeys();

	/** Sets one option by key and applies it at once. Returns false for an unknown key or a choice this computer cannot use. */
	UFUNCTION(BlueprintCallable, Category = "DH|Settings")
	bool SetOption(FName Key, int32 Choice);

	UFUNCTION(BlueprintPure, Category = "DH|Settings")
	int32 GetOption(FName Key) const;

	/** Every option as "Key|choice count|current|reason it is blocked", for tools and tests. */
	UFUNCTION(BlueprintCallable, Category = "DH|Settings")
	TArray<FString> DescribeOptions() const;

	UFUNCTION(BlueprintCallable, Category = "DH|Settings")
	void ApplyPreset(int32 Preset);

	/** Preset that matches every option, or INDEX_NONE. */
	int32 CurrentPreset() const;

	void SetValue(int32 Index, int32 Choice);
	void ToggleFastResolution();
	bool GameHasFocus() const;
	/** Leaves the game for the main menu. */
	UFUNCTION(BlueprintCallable, Category = "DH|Graphics") void BackToTitle();

	/** Console variable at console priority, remembering the old value so the editor gets it back when play stops. Returns true if it changed. */
	bool Cvar(const TCHAR* Name, const TCHAR* Value);
	APostProcessVolume* Volume();
	/** Traced shadows need the country as finely as it is drawn, or dunes seem to stand in their own shade. */
	void SetFineLand(bool bFine);
	/** The sky says when the street lamps burn. Their traced shadows cost nothing by day. */
	void SetLampsBurn(bool bBurn);
	bool DoLampsBurn() const { return bLampsBurn; }

	TArray<FDHOption> Options;
	static const TArray<FText>& PageNames();
	static const TArray<FText>& PresetNames();

	void SetCounterVisible(bool bShow);

private:
	void BuildOptions();
	void Load();
	void Save() const;
	void ApplyAll();
	int32 PresetChoice(const FDHOption& Option, int32 Preset) const;
	bool Tick(float Delta);
	/** Tells the paint pass where the machine stands that matters most: the player's, or the one on the main menu. */
	void Anchor();
	void FineLand(class ULevel* Level) const;
	void OpenMenu();
	void CloseMenu();

	TSharedPtr<FDHMenuInput> Input;
	TSharedPtr<SDHSettingsMenu> Menu;
	TSharedPtr<SDHFrameCounter> Counter;
	TMap<FString, FString> OldValues;
	FTSTicker::FDelegateHandle TickHandle;
	TWeakObjectPtr<APostProcessVolume> OverrideVolume;
	TWeakObjectPtr<UWorld> AppliedWorld;
	FDelegateHandle LevelHandle;
	bool bFineLand = false, bLampsBurn = true;
	UPROPERTY(Transient) TObjectPtr<UMaterialParameterCollection> Paints;
};
