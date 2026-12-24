// The mission of the Imperial airship: what the world does in each state of the story "Airship" (stories.json). The order of things, the clock
// and the saving belong to UDHStorySubsystem, the flight to ADHAirship, the machines to UDHMechBattle, the officers' scene to UDHShipScene; here
// they are called, and nobody else calls them. This puts up the station and the ship with everybody on them, registers every door, lock, shaft
// and chest with whoever looks after such things, says the facts that depend on where she is, and answers every alarm.
// Nothing here waits for a second of the clock: what has to have happened is a fact.

#pragma once

#include "CoreMinimal.h"
#include "DHStealth.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHAirshipMission.generated.h"

class ADHAirship;
class ADHAvocet;
class ADHFighter;
class ADHStation;
class AHUD;
class UCanvas;
class UDHShipCrew;
class UDHShipFrame;
class UDHStationWatch;
class UDHStorySubsystem;
enum class EDHShipStage : uint8;
struct FDHShipDoor;

/** What this file keeps for the saved game. */
USTRUCT()
struct FDHAirshipPage
{
	GENERATED_BODY()

	/** Keys she has found, and what has been called over the loudspeakers. */
	UPROPERTY() TArray<FName> Keys;
	UPROPERTY() TArray<FName> Called;
	/** How many were sent into each zone. */
	UPROPERTY() TMap<FName, int32> Sent;
	UPROPERTY() bool bStationAlarm = false;
	/** The officers have shut the archive. */
	UPROPERTY() bool bShut = false;
	UPROPERTY() bool bPlans = false;
	/** Seconds until the ship casts off. */
	UPROPERTY() float Cast = 0.f;
};

UCLASS()
class MYPROJECT_API UDHAirshipMission : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Tick(float DeltaSeconds) override;
	virtual bool IsTickable() const override { return bUp || Left.Num() > 0; }
	virtual void Deinitialize() override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHAirshipMission, STATGROUP_Tickables); }

	static UDHAirshipMission* Get(const UObject* Context);
	bool IsUp() const { return bUp; }
	UFUNCTION(BlueprintPure, Category = "DH|Ship") bool HasKey(FName Key) const { return Page.Keys.Contains(Key); }
	/** The second line under the objective: how far, how many, what is in the way. */
	UFUNCTION(BlueprintPure, Category = "DH|Ship") FText Second() const;
	/** Where to, for the map of the desert. */
	bool Aim(FVector2D& Out) const;
	UFUNCTION(BlueprintPure, Category = "DH|Ship") FString Report() const;
	/** For tests: takes the mission on if need be and makes everything as it is at the beginning of this state, with her in the right place. */
	UFUNCTION(BlueprintCallable, Category = "DH|Ship") bool TestAt(FName State);
	/** The same for a mission that has just been taken on. */
	bool StartAt(FName State);
	/** She has done all this before: the plans she has are hers, whatever happens this time. */
	bool HadBefore() const;
	/** For tests: sets her down there, metres in the ship or in the station. */
	UFUNCTION(BlueprintCallable, Category = "DH|Ship") void TestPut(FVector Metres, float Yaw, bool bStation);

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }

private:
	UDHStorySubsystem* Story() const;
	/** The story it is about is being played. */
	bool IsMine() const;
	FName State() const;
	bool Has(const TCHAR* Fact) const;
	void Say(const TCHAR* Fact);

	// ---- putting it up and taking it down
	void SetUp(bool bFresh);
	void Register();
	void Locks(const TArray<FDHShipDoor>& Doors, USceneComponent* Root);
	void TakeDown(bool bNow);
	void Read(const FDHAirshipPage& P);
	/** What doors, gangways and people are like in this state, however it was come by. */
	void Arrange();
	/** The open world keeps its distance. */
	void Hush(bool bOn);

	// ---- what happens
	void Entered(FName Old, FName New);
	void Ended(bool bWon);
	void Stage(EDHShipStage To);
	void Alarm(FName Zone, EDHAlarm New, EDHAlarm Old);
	void Saw(FName Zone, const FVector& At, bool bCamera);
	/** The last place anybody there has in mind, or the middle of what is known about it. */
	bool LastKnown(FName Zone, FVector& Out) const;
	int32 Send(bool bStation, FName Zone, int32 Number, int32 Cap, const FVector& World);
	void StationAlarm(FName Zone, const FVector& At);

	void Watching(float Dt);
	void Stowed(float Dt);
	void Discovery(float Dt);
	void Dark();
	void Escape(float Dt);
	void Roof(float Dt);
	void LastFight();
	void Away(float Dt);
	bool TakePlans(ADHAvocet& Her);
	ADHFighter* Officer(FName Unit, float Side);

	void Call(FName What, bool bOnce = true, const FText& Zone = FText());
	void OnHud(AHUD* Hud, UCanvas* Canvas);
	/** Her feet, in the world; false while she sits in something. */
	bool Feet(FVector& Out) const;
	/** The zone of the ship she is in, by its room. */
	FName HerZone() const;

	UPROPERTY(Transient) TObjectPtr<ADHAirship> Ship;
	UPROPERTY(Transient) TObjectPtr<ADHStation> Station;
	UPROPERTY(Transient) TObjectPtr<UDHShipFrame> ShipFrame;
	UPROPERTY(Transient) TObjectPtr<UDHShipFrame> StationFrame;
	UPROPERTY(Transient) TObjectPtr<UDHShipCrew> ShipCrew;
	UPROPERTY(Transient) TObjectPtr<UDHShipCrew> StationCrew;
	UPROPERTY(Transient) TObjectPtr<UDHStationWatch> Watch;
	/** Stands there still, and goes when she is far enough away not to see it. */
	TArray<TWeakObjectPtr<AActor>> Left;

	FDHAirshipPage Page;
	bool bUp = false;
	enum class EScene : uint8 { None, Hears, Hides, Plays, Over };
	EScene Scene = EScene::None;
	TWeakObjectPtr<ADHFighter> Colonel, Captain;
	float SinceLook = 0.f, InScene = 0.f, SinceSent = 0.f, SinceMech = 100.f, SinceSaw = 1000.f, InState = 0.f, Lost = -1.f;
	FName RoomNow;
	double SirenAt = -100.;
	/** The loudspeakers. */
	FText Voice, Mouth;
	float VoiceLeft = 0.f;
	TArray<TPair<FName, float>> Later;
	FDelegateHandle HudHandle;
};
