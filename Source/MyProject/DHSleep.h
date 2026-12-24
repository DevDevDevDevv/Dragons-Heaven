// Sleeping: the sheet that asks for how long, lying down, the city seen from above while the hours race by over it, and getting up. The race is
// only shown: sun, moon, clouds, lamps, windows, people and trams hurry, and the clock is set on once. Where the eye stands and how fast it all
// goes is in Content/DragonsHeaven/Data/sleep.json and is read anew each time. It has no time of its own:
// what goes by is told to UDHSaveSubsystem::PassTime, and the sky, the storm, the workshop, the engineers and the people of the city do the
// rest, as after any journey.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHSleep.generated.h"

class ACameraActor;
class ADHAvocet;
class AHUD;
class APlayerController;
class UCanvas;
class UWorldPartitionStreamingSourceComponent;

/** A place above the city to see the hours go by from, for whoever wakes between two hours of the clock. */
USTRUCT()
struct FDHNightView
{
	GENERATED_BODY()

	UPROPERTY() float WakesFrom = 0.f;
	UPROPERTY() float WakesUntil = 24.f;
	/** Metres. */
	UPROPERTY() FVector At = FVector::ZeroVector;
	UPROPERTY() float Yaw = 0.f;
	UPROPERTY() float Pitch = 0.f;
	UPROPERTY() float Lens = 72.f;
	/** What the eye does meanwhile: metres to the right, metres up, degrees to the right. */
	UPROPERTY() float Slide = 0.f;
	UPROPERTY() float Climb = 0.f;
	UPROPERTY() float Turn = 0.f;
};

USTRUCT()
struct FDHNightBook
{
	GENERATED_BODY()

	/** Seconds the picture lasts: at least, for every hour slept on top, and at most. */
	UPROPERTY() float Least = 5.f;
	UPROPERTY() float PerHour = 0.45f;
	UPROPERTY() float Most = 10.f;
	/** How many times faster everything moves, and how far the clouds are pushed on, in seconds of wind for every second. */
	UPROPERTY() float Fast = 9.f;
	UPROPERTY() float Clouds = 40.f;
	UPROPERTY() TArray<FDHNightView> Views;
};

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

	/** The city is on the screen and she is not. */
	static bool IsShowing(const UWorld* World);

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
	enum class EStage : uint8 { None, LyingDown, Darkens, Dark, Goes, City, Comes, Wakes };
	APlayerController* Player() const;
	void Begin(EStage Next);
	/** How much of the picture is covered, 0 to 1. By real time, for the world may be hurrying. */
	void Cover(float Share) const;
	/** The eye goes above the city, or does not when there is no city here. */
	bool GoToCity();
	void ShowCity(float Delta);
	/** Everything is as fast and stands where it was before. Can be called at any time. */
	void LeaveCity();
	bool LandIsThere() const;
	/** The hours go by, all at once, while nothing can be seen. */
	void Pass();
	void OnHud(AHUD* Hud, UCanvas* Canvas);

	EStage Stage = EStage::None;
	float Since = 0.f, Hours = 0.f, From = 0.f;
	float Lasts = 0.f, Until = 0.f;
	bool bPassed = false;
	FDHNightBook Plan;
	FDHNightView Seen;
	UPROPERTY(Transient) TObjectPtr<ACameraActor> Camera;
	/** Keeps the ground under her bed while the eye is away. */
	UPROPERTY(Transient) TObjectPtr<UWorldPartitionStreamingSourceComponent> Ground;
	FDelegateHandle HudHandle;
};
