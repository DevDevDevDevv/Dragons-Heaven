// Sleeping: the sheet that asks for how long, lying down, the dark in which the clock runs on, and getting up. It has no time of its own:
// what goes by is told to UDHSaveSubsystem::PassTime, and the sky, the storm, the workshop, the engineers and the people of the city do the
// rest, as after any journey.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHSleep.generated.h"

class ADHAvocet;
class AHUD;
class APlayerController;
class UCanvas;

UCLASS()
class MYPROJECT_API UDHSleepSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static UDHSleepSubsystem* Get(const UObject* Context);

	/** The sheet with the hours. When she cannot sleep now it says why at the side of the screen. True: the key was used. */
	bool Open(AActor* Bed);
	/** Why not, for the player to read; empty when nothing is against it. */
	UFUNCTION(BlueprintPure, Category = "DH|Sleep") FText WhyNot() const;
	/** Lies down, if she sits on a bed, and lets so many hours of the clock go by: a quarter of an hour to a whole day. */
	UFUNCTION(BlueprintCallable, Category = "DH|Sleep") bool Sleep(float Hours);
	UFUNCTION(BlueprintPure, Category = "DH|Sleep") bool IsAsleep() const { return Stage != EStage::None; }

	/** What the sheet writes: the hour it is, the hours until somebody would get up in the morning, and her health after so many hours. */
	float HourNow() const;
	float UntilMorning() const;
	float HealthAfter(float Hours) const;
	static FText Clock(float Hour);

	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHSleepSubsystem, STATGROUP_Tickables); }
	UFUNCTION(BlueprintCallable, Category = "DH|Sleep") FString Report() const;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }

private:
	enum class EStage : uint8 { None, LyingDown, Darkens, Dark, Wakes };
	APlayerController* Player() const;
	void Begin(EStage Next);
	void Fade(float From, float To, float Over) const;
	/** The hours go by, all at once, while nothing can be seen. */
	void Pass();
	void OnHud(AHUD* Hud, UCanvas* Canvas);

	EStage Stage = EStage::None;
	float Since = 0.f, Hours = 0.f, From = 0.f;
	bool bPassed = false;
	FDelegateHandle HudHandle;
};
