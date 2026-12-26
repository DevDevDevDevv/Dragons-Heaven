// The Imperial airship: a fortress 300 metres long that people walk about in while it flies. There is one flight, a matter of a single clock:
// for every second of it the place of the ship is known. Over land the actor really is at that place. Inside a bank of cloud behind the first
// range of mountains it stops, and from then on the clouds and the sea move past it instead (UDHShipSky); on the way back it is the other way round.
// Nobody aboard can tell, since nothing but the view out of the windows depends on it. Measures and places: SYSTEM_ARCHITECTURE.md, section 10.

#pragma once

#include "CoreMinimal.h"
#include "Camera/CameraShakeBase.h"
#include "GameFramework/Actor.h"
#include "DHAirship.generated.h"

class ACharacter;
class UAudioComponent;
class UDHShipSky;
class UDHShipTanks;
class UPointLightComponent;
class UStaticMesh;
class UStaticMeshComponent;
struct FStreamableHandle;

UENUM(BlueprintType)
enum class EDHShipStage : uint8
{
	Docked,
	/** The ground lets go: straight up, slowly. */
	Lifting,
	/** Over the plain and the first range of mountains. */
	Crossing,
	/** Into the clouds, where it stops, and out of them over the sea. */
	CloudOut,
	Cruise,
	/** Turned round, still over the sea. */
	Returning,
	CloudBack,
	/** Over the mountains and down to where it came from. */
	Approach,
	Landed,
	/** For good, after the last fight. */
	Leaving,
	Gone
};

/** All there is to know about a flight, for the saved game. */
USTRUCT(BlueprintType)
struct FDHShipRecord
{
	GENERATED_BODY()

	UPROPERTY() uint8 Leg = 0;
	/** Seconds since this leg began, and how many it will take. */
	UPROPERTY() float Clock = 0.f;
	UPROPERTY() float Total = 0.f;
	/** Its nose points to where it came from. */
	UPROPERTY() bool bTurned = false;
};

DECLARE_MULTICAST_DELEGATE_OneParam(FOnShipStage, EDHShipStage);
DECLARE_MULTICAST_DELEGATE_OneParam(FOnShipMoved, const FTransform&);

UCLASS()
class MYPROJECT_API ADHAirship : public AActor
{
	GENERATED_BODY()

public:
	ADHAirship();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float DeltaTime) override;

	/** The ship of this world, or nobody. */
	static ADHAirship* Get(const UObject* Context);
	/** The same; if there is none it comes and stands at its dock. */
	static ADHAirship* Summon(const UObject* Context);

	/** Only from Docked. */
	UFUNCTION(BlueprintCallable, Category = "DH|Ship") bool TakeOff();
	/** The way home, so many seconds long. From Crossing, CloudOut or Cruise. The ship is turned round at once, and set down behind the clouds if it
	 *  is not there yet: to be called while the screen is black. */
	UFUNCTION(BlueprintCallable, Category = "DH|Ship") bool TurnBack(float SecondsToLanding = 120.f);
	/** Only from Landed. */
	UFUNCTION(BlueprintCallable, Category = "DH|Ship") bool Leave();
	/** Stops the clock of the flight while it is over the sea; over land it goes on whatever happens. */
	UFUNCTION(BlueprintCallable, Category = "DH|Ship") void Hold(bool bStop) { bHeld = bStop; }

	/** Until it stands on the ground; 0 when it does, -1 while nobody has given the order. */
	UFUNCTION(BlueprintPure, Category = "DH|Ship") float SecondsToLanding() const;
	UFUNCTION(BlueprintPure, Category = "DH|Ship") EDHShipStage GetStage() const { return Stage; }
	/** The sky moves, not the ship. */
	UFUNCTION(BlueprintPure, Category = "DH|Ship") bool IsParked() const { return bParked; }
	UFUNCTION(BlueprintPure, Category = "DH|Ship") bool IsFlying() const { return Stage != EDHShipStage::Docked && Stage != EDHShipStage::Landed && Stage != EDHShipStage::Gone; }
	/** How fast it seems to fly, cm/s, whichever way it is drawn. */
	UFUNCTION(BlueprintPure, Category = "DH|Ship") float GetPace() const { return Pace; }
	/** 0: clear air, 1: nothing but white in every window. */
	UFUNCTION(BlueprintPure, Category = "DH|Ship") float GetCover() const;

	/** Once for each change. */
	FOnShipStage OnStage;
	/** Every frame in which it moves: a point P that is to stay aboard is Step.TransformPosition(P) from now on. */
	FOnShipMoved OnMoved;

	FVector ToWorld(const FVector& Local) const { return GetActorTransform().TransformPosition(Local); }
	FVector ToShip(const FVector& World) const { return GetActorTransform().InverseTransformPosition(World); }
	/** Aboard: in it or on its back, cm. */
	UFUNCTION(BlueprintPure, Category = "DH|Ship") bool Holds(const FVector& World, float Slack = 0.f) const;
	/** Fixes something to the ship where it stands now. */
	UFUNCTION(BlueprintCallable, Category = "DH|Ship") void Bring(AActor* Who);

	/** What the ship has done in this frame to a place aboard, cm; nothing where there is no ship. For shots, shells, whatever flies by itself. */
	static FVector StepAt(const UObject* Context, const FVector& World);
	/** How fast a place aboard is carried along, cm/s: the air in the rooms, a body that falls. */
	static FVector SpeedAt(const UObject* Context, const FVector& World);
	/** The wind that blows there, if this one blows outside: none in the rooms, a gale on the roof. */
	static FVector WindAt(const UObject* Context, const FVector& World, const FVector& Outside);
	/** The ship this one is aboard of. */
	static ADHAirship* Under(const AActor* Who);

	FDHShipRecord GetRecord() const;
	void Restore(const FDHShipRecord& Record);

	/** Where the middle of its keel stands on the ground, cm. */
	UPROPERTY(EditAnywhere, Category = "Ship") FVector Dock = FVector(23200., -134000., 320.);
	/** Yaw at the dock before it leaves: north. */
	UPROPERTY(EditAnywhere, Category = "Ship") float Heading = -90.f;
	/** Seconds of fading in after TurnBack in the scene of the archive: the countdown is that much longer. */
	static constexpr float FadeIn = 2.f;

	UDHShipSky* GetSky() const { return Sky; }
	/** The hover tanks at the station; Fight() lets them loose. */
	UFUNCTION(BlueprintPure, Category = "Airship") UDHShipTanks* GetTanks() const { return Tanks; }
	FString Report() const;
	/** For tests: lets so many seconds of the flight go by at once. */
	void Skip(float Seconds);

private:
	enum class ELeg : uint8 { Dock, Out, Back, Down, Away, Gone };
	struct FPiece
	{
		FString Mesh;
		FTransform At;
		/** Glass is there for those outside: the view out of the windows is not to be painted over. */
		bool bShown = true, bSolid = false, bInside = false, bGlass = false;
		TWeakObjectPtr<UStaticMeshComponent> Body;
	};
	struct FLamp
	{
		FVector At;
		float Reach, Strength;
		FLinearColor Tint;
		/** The room or stair house it belongs to; it burns only while somebody can see into that. */
		FName Area;
		float Weight = 1.f, On = 0.f;
		/** How light the floor under it is to be. */
		float Level = 0.9f;
		int32 Light = INDEX_NONE;
		bool bCold = false;
	};
	/** An opening without a door leaf: from a stair house into a room. */
	struct FGap { FName A, B; FVector At; };

	/** Along the course after so many seconds: how far from the dock, how high over it, cm, and how fast, cm/s. */
	static void Course(float Seconds, double& Along, double& Up, float& Speed);
	void Place(const FVector& At, float Yaw);
	void Advance(float DeltaTime);
	void SetStage(EDHShipStage To);
	void SetParked(bool bTo);
	EDHShipStage Reckon() const;

	void ReadPieces(const TCHAR* File, bool bInside);
	void Dress(bool bInside);
	void Undress();
public:
	/** Reads ship_light.json: how bright, how soft. */
	void ReadLight();
private:
	/** Gives the walls and floors of the rooms the palette of ship_light.json, 'looks'. */
	void PaintRooms(bool bAgain);
	void Gear(float DeltaTime);
	void Lamps();
	/** How strong the lamps of each room are, so that its floor is as light as its plan says, however many hang there and however high. */
	void Level();
	/** The rooms and stair houses this place of the ship belongs to. */
	void Areas(const FVector& At, TArray<FName>& Out) const;
	void Crew();
	void Tell() const;
	void Noise(float DeltaTime);

	UPROPERTY(VisibleAnywhere, Category = "Ship") TObjectPtr<USceneComponent> Root;
	UPROPERTY(VisibleAnywhere, Category = "Ship") TObjectPtr<UDHShipSky> Sky;
	UPROPERTY(VisibleAnywhere, Category = "Ship") TObjectPtr<UDHShipTanks> Tanks;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Legs;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Ramp;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Door;
	UPROPERTY(Transient) TArray<TObjectPtr<UPointLightComponent>> Lights;
	UPROPERTY(Transient) TArray<TObjectPtr<UAudioComponent>> Loops;
	UPROPERTY(Transient) TObjectPtr<UCameraShakeBase> Tremble;
	/** Rain on the panes, for whoever looks out from inside. */
	UPROPERTY(Transient) TObjectPtr<class UMaterialInstanceDynamic> PanePaint;

	TArray<FPiece> Pieces;
	TArray<FLamp> Bulbs;
	TArray<FGap> Gaps;
	/** The stair houses, by the names of the plan. */
	TArray<TPair<FName, FBox>> Houses;
	TArray<int32> Idle;
	/** Where the eye is and what it sees into from there. */
	TArray<FName> InSight;
	FVector LastEye = FVector::ZeroVector;
	TWeakObjectPtr<class UDHShipFrame> Frame;
	struct FLight { float Dark = 0.12f, Bright = 0.6f, Day = 1.9f, Fade = 0.35f, Door = 3000.f, Stairs = 1.7f, Calm = 0.2f, Window = 0.5f, Shade = 0.5f, ShadeNight = 0.42f; int32 Most = 32; FLinearColor Tint = FLinearColor(1.06f, 0.78f, 0.46f), Cold = FLinearColor(1.f, 0.68f, 0.38f), Dusk = FLinearColor(0.35f, 0.18f, 0.40f), DuskNight = FLinearColor(0.159f, 0.323f, 0.352f); TArray<FName> Sky, Ways; } Light;
	/** The sun and the moon reach no room without a window, and their shadow is the dearest thing in a picture: they rest while only such rooms are in sight. */
	void RestSun(bool bRest);
	TWeakObjectPtr<class ULightComponent> Resting;
	/** The lights that throw shadows; those of Lamps() fill what they leave dark. */
	UPROPERTY(Transient) TObjectPtr<class UDHShipLight> Keys;
	float Closed = 0.f;
	/** The same paint as everywhere, with softer lamplight, for whoever stands in the ship. */
	UPROPERTY(Transient) TObjectPtr<class UPostProcessComponent> Soft;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> SoftPaint;
	TArray<FVector> LegAt;
	FVector RampAt = FVector::ZeroVector, DoorAt = FVector::ZeroVector;
	TSharedPtr<FStreamableHandle> Loading;
	bool bInside = false, bAsked = false, bEyeIn = false, bRuns = false;

	ELeg Leg = ELeg::Dock;
	float Clock = 0.f, Total = 0.f, Pace = 0.f;
	bool bTurned = false, bParked = false, bHeld = false;
	EDHShipStage Stage = EDHShipStage::Docked;
	FTransform Before;
	FVector Step = FVector::ZeroVector, Speed = FVector::ZeroVector;
	/** 1: legs out and mouth open. */
	float Open = 1.f;
	float SinceCrew = 0.f, SinceLook = 0.f, Rumble = 0.f;
	UPROPERTY(Transient) TObjectPtr<class UDHEngineComponent> Engines;
	/** Where she last stood safely, in the ship's space; w: whether she was aboard. */
	FVector Safe = FVector::ZeroVector;
	bool bSafe = false;
	TArray<TWeakObjectPtr<ACharacter>> Aboard;
	/** The mountains at the edge of the world and the unseen wall before them: nothing to run into while she flies over them. */
	void ClearWay(bool bClear);
	TArray<TWeakObjectPtr<AActor>> InTheWay;
	bool bClearWay = false;
	float SinceCalm = 1000.f;
};

/** The deck trembles as long as the engines run: a very small, endless shiver of the view. */
UCLASS()
class MYPROJECT_API UDHTremblePattern : public UCameraShakePattern
{
	GENERATED_BODY()

public:
	UDHTremblePattern(const FObjectInitializer& O) : Super(O) {}

private:
	virtual void GetShakePatternInfoImpl(FCameraShakeInfo& OutInfo) const override { OutInfo.Duration = FCameraShakeDuration::Infinite(); }
	virtual void UpdateShakePatternImpl(const FCameraShakePatternUpdateParams& Params, FCameraShakePatternUpdateResult& OutResult) override;
	virtual bool IsFinishedImpl() const override { return false; }
	float Age = 0.f;
};

UCLASS()
class MYPROJECT_API UDHTremble : public UCameraShakeBase
{
	GENERATED_BODY()
public:
	UDHTremble(const FObjectInitializer& O);
};
