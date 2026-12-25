// The player's own music: songs that lie as files in the folder Music beside the project. Nothing is imported, nothing is copied, and git
// leaves the folder out. Which folder plays follows from where she is and whether there is a fight; what is missing falls back quietly.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHMusic.generated.h"

class UMediaPlayer;
class UMediaSoundComponent;

UCLASS()
class MYPROJECT_API UDHMusicSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool DoesSupportWorldType(const EWorldType::Type Type) const override { return Type == EWorldType::Game || Type == EWorldType::PIE; }
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual bool IsTickableWhenPaused() const override { return true; }
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHMusicSubsystem, STATGROUP_Tickables); }
	/** What plays, in words, for tests. */
	UFUNCTION(BlueprintPure, Category = "DH|Music") FString Report() const;
	/** Where the songs lie. */
	static FString Folder();
	/** 0 to 1, from the settings. */
	static float Volume;

private:
	/** Two of them, so that one song can go out while the next comes in. */
	struct FDeck
	{
		FString Key, File;
		float Level = 0.f, Since = 0.f, Stuck = 0.f;
		double Clock = 0.;
		bool bOpen = false, bRuns = false;
		FTimespan At = FTimespan::Zero();
	};
	struct FPlace { FString File; FTimespan At; double When = 0.; };
	struct FList { TArray<FString> Files; double When = -100.; };

	/** The folders to try for this moment, the best first. */
	void Moment(TArray<FString, TInlineAllocator<4>>& Out);
	const TArray<FString>& Songs(const FString& Key);
	void Choose();
	void Start(const FString& Key, bool bGoOn);
	void Close(int32 Which);
	bool Ready();

	UPROPERTY(Transient) TArray<TObjectPtr<UMediaPlayer>> Players;
	UPROPERTY(Transient) TArray<TObjectPtr<UMediaSoundComponent>> Sounds;
	FDeck Decks[2];
	int32 Now = 0;
	bool bQuiet = true, bFight = false;
	float SinceLook = 1.f, FightFor = 0.f, CalmFor = 0.f, Fade = 3.f;
	TMap<FString, FList> Lists;
	TMap<FString, TArray<FString>> Bags;
	TMap<FString, FPlace> Left;
	TSet<FString> Broken;
};
