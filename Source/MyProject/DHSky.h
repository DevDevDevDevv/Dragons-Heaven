// The course of a day: 24 minutes of light and 24 of dark (Data/sky.json). It keeps the clock, leads the sun and then the moon over the sky with
// the same lamp, mixes the colours the painter works with for the hour, lights the street lamps round the player, and lets a sandstorm
// come once in a long while. Whoever wants to know what time it is, asks here.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHSky.generated.h"

class ADirectionalLight;
class UMaterialParameterCollection;
class UPointLightComponent;
class USpotLightComponent;

/** What the picture is painted with at one hour. Colours are written as six letters and digits. */
USTRUCT()
struct FDHSkyKey
{
	GENERATED_BODY()

	UPROPERTY() float Hour = 0.f;
	/** 0 by day, 1 at night: windows, lamps, stars. */
	UPROPERTY() float Night = 0.f;
	UPROPERTY() FString Lit;
	UPROPERTY() FString Shadow;
	UPROPERTY() FString Haze;
	UPROPERTY() FString HazeSun;
	UPROPERTY() FString Dust;
	UPROPERTY() FString Zenith;
	UPROPERTY() FString Mid;
	UPROPERTY() FString Horizon;
	UPROPERTY() FString Glow;
	UPROPERTY() FString Cloud;
	UPROPERTY() FString Band;
	UPROPERTY() FString Fx;
};

/** When a door stands open. */
USTRUCT()
struct FDHOpenHours
{
	GENERATED_BODY()

	UPROPERTY() FName Place;
	UPROPERTY() float Opens = 0.f;
	UPROPERTY() float Closes = 24.f;
};

USTRUCT()
struct FDHSkyBook
{
	GENERATED_BODY()

	/** Real minutes between sunrise and sunset, and between sunset and sunrise. */
	UPROPERTY() float DayMinutes = 24.f;
	UPROPERTY() float NightMinutes = 24.f;
	UPROPERTY() float Sunrise = 6.f;
	UPROPERTY() float Sunset = 18.f;
	/** How high it climbs, through how many degrees it goes, and where it stands at nine in the morning. */
	UPROPERTY() float SunHeight = 36.f;
	UPROPERTY() float SunTurn = 160.f;
	UPROPERTY() float SunAt9 = -112.4f;
	UPROPERTY() float MoonHeight = 44.f;
	UPROPERTY() float MoonTurn = 130.f;
	UPROPERTY() float MoonAtMidnight = -70.f;
	UPROPERTY() float LampsOn = 18.2f;
	UPROPERTY() float LampsOff = 6.1f;
	/** The most street lamps that really shine at a time, and how far off, m. */
	UPROPERTY() int32 LampLights = 26;
	UPROPERTY() float LampRange = 95.f;
	/** How strong one is, and a tall one of the avenues, candela. */
	UPROPERTY() float LampPower = 95.f;
	UPROPERTY() float TallPower = 230.f;
	/** Times as strong the lamps inside shops and halls burn while the sun is high, so that no wall is left in the shade. At night 1. */
	UPROPERTY() float RoomDay = 2.f;
	/** Minutes of play until the first storm, between two of them, how much that varies, how long one lasts; seconds until it is all there. */
	UPROPERTY() float StormFirst = 32.f;
	UPROPERTY() float StormEvery = 75.f;
	UPROPERTY() float StormSpread = 35.f;
	UPROPERTY() float StormLasts = 3.5f;
	UPROPERTY() float StormLastsSpread = 1.5f;
	UPROPERTY() float StormRise = 40.f;
	UPROPERTY() float StormHazeDensity = 0.0052f;
	/** The colours inside it by day: the air, the air toward the sun, shadows, light, and the two of the sky. */
	UPROPERTY() FString StormHaze;
	UPROPERTY() FString StormHazeSun;
	UPROPERTY() FString StormShadow;
	UPROPERTY() FString StormLit;
	UPROPERTY() FString StormSkyA;
	UPROPERTY() FString StormSkyB;
	/** It crosses the country as a wall: how fast, m/s, how far off it gathers, and after how many metres it falls apart at the latest. */
	UPROPERTY() float StormPace = 24.f;
	UPROPERTY() float StormStarts = 3200.f;
	UPROPERTY() float StormReach = 15000.f;
	/** Minutes until the sand it leaves on roofs and streets has blown away. */
	UPROPERTY() float SandStays = 20.f;
	UPROPERTY() TArray<FDHOpenHours> Hours;
	UPROPERTY() TArray<FDHSkyKey> Keys;
};

UCLASS()
class MYPROJECT_API UDHSkySubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static UDHSkySubsystem* Get(const UObject* Context);
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHSkySubsystem, STATGROUP_Tickables); }

	/** 0 to 24. */
	/** How hard the storm blows in the face of whoever goes this way, 0 to 1; 0 with the wind behind. */
	float Against(const FVector& Going) const;
	UFUNCTION(BlueprintPure, Category = "DH|Sky") float GetHour() const { return Hour; }
	/** 0 by day, 1 when it is dark. */
	UFUNCTION(BlueprintPure, Category = "DH|Sky") float GetNight() const { return Night; }
	UFUNCTION(BlueprintPure, Category = "DH|Sky") bool LampsBurn() const { return bRuns && Within(Hour, Book.LampsOn, Book.LampsOff); }
	/** How much of a storm there is where the player stands, 0 to 1. */
	UFUNCTION(BlueprintPure, Category = "DH|Sky") float GetStorm() const { return Storm; }
	/** How near its wall is while it still stands before the player, 0 to 1. */
	UFUNCTION(BlueprintPure, Category = "DH|Sky") float GetLoom() const { return Loom; }
	/** How far off its front is, m; behind it the number is below zero. */
	UFUNCTION(BlueprintPure, Category = "DH|Sky") float GetFront() const { return bFront ? Along() - FrontAt : 100000.f; }
	UFUNCTION(BlueprintPure, Category = "DH|Sky") bool IsOpen(FName Place) const;
	/** 6 for "six o'clock": when a place opens again. */
	float OpensAt(FName Place) const;
	/** 14:05 */
	UFUNCTION(BlueprintPure, Category = "DH|Sky") FText Clock() const;
	UFUNCTION(BlueprintCallable, Category = "DH|Sky") void SetHour(float To);
	/** Sky, lamps, windows and the people of the city show this hour while the clock itself stays as it is; below 0 they follow the clock again.
	 * To be told every frame while it runs. Clouds: how far they are pushed on with it, in seconds of an ordinary wind. No storm is shown meanwhile. */
	void ShowHour(float To, float Clouds = 0.f);
	/** How many seconds of play so many hours of the clock are, from now on: what UDHSaveSubsystem::PassTime wants to hear. */
	UFUNCTION(BlueprintPure, Category = "DH|Sky") float SecondsFor(float Hours) const;
	/** Lets a storm come now, from so many metres off (0: from the horizon, less: it has begun already), or ends it. */
	UFUNCTION(BlueprintCallable, Category = "DH|Sky") void CallStorm(bool bCome, float From = 0.f, float Deep = 0.f);
	/** How dark heavy clouds make the day, 0 to 1. Whoever calls it (DHShipSky, while the ship is over the sea) sets it back to 0. */
	void SetGloom(float To);
	UFUNCTION(BlueprintCallable, Category = "DH|Sky") FString Report() const;
	/** From .. to on the clock, also over midnight. */
	static bool Within(float H, float From, float To) { return From <= To ? H >= From && H < To : H >= From || H < To; }

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	/** The colours of a key as the painter needs them. */
	struct FPaint
	{
		float Hour = 0.f, Night = 0.f;
		FLinearColor C[12];
	};
	enum EColour { Lit, Shadow, Haze, HazeSun, Dust, Zenith, Mid, Horizon, Glow, Cloud, Band, Fx };

	void Read();
	void Paint();
	void Lamp();
	void Weather(float Dt);
	/** Moves the wall of sand on, and works out what the player has of it. */
	void March(float Dt);
	void TellPainter(bool bTitle);
	/** Where the player's eye is, along the way the storm goes and across it, m. */
	float Along() const;
	float Across() const;
	FVector Eye() const;
	void Lights(float Dt);
	void Rooms();
	/** Whether the eye is in a room: a ceiling over it and walls around. The shadows of clouds are painted over the whole picture and would lie on its walls. */
	void Under(float Dt);
	/** What the settings menu says about lamps: 0 few, 1 many, 2 whole streets, 3 with shadows. */
	int32 LampChoice() const;
	void Headlight(float Dt);
	void Pass(float Seconds);
	/** Hours that go by in so many seconds, and the other way round, also when the sun rises or sets meanwhile. */
	float Reckon(float Amount, bool bHours) const;
	/** The storm that would have come during a long rest. */
	void PassStorm(float Seconds);
	/** Hours that go by in a second of play, at an hour. */
	float Rate(float At) const;
	float Rate() const { return Rate(Hour); }
	bool Shown(const TCHAR* Name, const FLinearColor& Colour);
	bool Shown(const TCHAR* Name, double Number);

	FDHSkyBook Book;
	TArray<FPaint> Paints;
	FPaint Mix;
	bool bRuns = false, bBefore = false;
	float Hour = 9.f, Night = 0.f, Storm = 0.f;
	float SincePaint = 1.f, SinceLights = 1.f;
	/** The hour shown instead of the clock's, or below 0. */
	float Pretends = -1.f;
	float ToStorm = 0.f;
	/** The storm on its way: where its front and its back stand along Way, where it began, where its middle is, how much of it has gathered. */
	bool bFront = false, bFades = false;
	FVector2D Way = FVector2D(0.26, 0.9656);
	float FrontAt = 0.f, BackAt = 0.f, BeganAt = 0.f, Middle = 0.f, Wall = 0.f, Loom = 0.f, Settled = 0.f;
	/** 1 when it stands between the player and the sun. */
	float Covered = 0.f;
	FVector ToSun = FVector::UpVector;
	/** 1 under a roof. */
	float Roof = 0.f, SinceRoof = 1.f;
	bool bRoof = false;
	double Breeze = 0.38;
	float Gloom = 0.f, Gloomed = 0.f;
	TMap<FName, FLinearColor> StormColours;

	UPROPERTY(Transient) TObjectPtr<UMaterialParameterCollection> Weathers;
	UPROPERTY(Transient) TObjectPtr<UMaterialParameterCollection> Graphics;
	TWeakObjectPtr<ADirectionalLight> Sun;
	TWeakObjectPtr<AActor> Wind;
	UPROPERTY(Transient) TObjectPtr<AActor> Host;
	UPROPERTY(Transient) TArray<TObjectPtr<UPointLightComponent>> Pool;
	UPROPERTY(Transient) TObjectPtr<USpotLightComponent> Beam;
	struct FLampAt { FVector At; bool bTall = false; int32 Light = -1; };
	TArray<FLampAt> Lamps;
	/** The lamps inside houses, and what each has at night. */
	TArray<TPair<TWeakObjectPtr<UPointLightComponent>, float>> RoomLamps;
	float RoomsAt = 1.f;
	int32 RoomLooks = 0;
	/** 0 under the sky, 1 in a room, and how much of it is there already. */
	float Shelter = 0.f, Sheltered = 0.f, SinceUnder = 0.f;
	TArray<int32> Holds;
	TArray<float> Bright;
	FDelegateHandle SecondHandle;
	FRandomStream Dice;
};
