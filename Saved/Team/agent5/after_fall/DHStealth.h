// Not being noticed. Whoever is given senses no longer knows where the player is; they see, hear and are told. What they see fills up with
// the time she is in sight, by how far off, how much before their eyes, how light it is there, how low she keeps and how fast she goes.
// What they know is always a place, the last one somebody saw or heard something at, never her. One who is sure of it cries out to
// those near him, and only when he has lived to say so the zone hears of it, and later the zones beside it.
// None of this belongs to a mission: a zone is a name with boxes, on the ground or on anything that moves.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DHFighterBrain.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHStealth.generated.h"

class AController;
class ADHAvocet;
class ADHFighter;
class AHUD;
class UCanvas;
class UDHSensesComponent;

/** A place that goes along with whatever carries it. */
struct FDHSpot
{
	TWeakObjectPtr<USceneComponent> Carrier;
	FVector At = FVector::ZeroVector;
	float Yaw = 0.f;

	FDHSpot() = default;
	/** From a place in the world. */
	FDHSpot(USceneComponent* InCarrier, const FVector& World, float WorldYaw = 0.f);
	FVector World() const;
	float WorldYaw() const;
};

UENUM(BlueprintType)
enum class EDHAlarm : uint8
{
	Unaware,
	/** Has seen or heard something and looks that way. */
	Suspicious,
	/** Goes to see what it was. */
	Investigating,
	/** Knows that somebody is there and has lost them. */
	Searching,
	/** Sees them. */
	Alerted
};

struct MYPROJECT_API FDHNoise
{
	/** Something can be heard this far, in metres, in the open; walls and floors take from it. By: who made it; their own side takes no notice unless it is a fight. */
	static void Make(const UObject* Context, const FVector& At, float Metres, const AActor* By);
};

/** What a guard was doing when the game was saved, found again by the place he belongs to. */
USTRUCT()
struct FDHSensesPage
{
	GENERATED_BODY()

	UPROPERTY() FVector Post = FVector::ZeroVector;
	UPROPERTY() uint8 Mood = 0;
	UPROPERTY() FVector Known = FVector::ZeroVector;
	UPROPERTY() float Left = 0.f;
};

USTRUCT()
struct FDHStealthPage
{
	GENERATED_BODY()

	UPROPERTY() TArray<FDHSensesPage> Guards;
	UPROPERTY() TMap<FName, uint8> Zones;
};

/** One who can be deceived. */
UCLASS(ClassGroup = (DragonsHeaven))
class MYPROJECT_API UDHSensesComponent : public UActorComponent, public IDHSenses
{
	GENERATED_BODY()

public:
	UDHSensesComponent();
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	/** How far he sees somebody who stands in full light, cm; and how sharp he is, 1 for anybody. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Senses") float Far = 3000.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Senses") float Sharp = 1.f;

	// ---- what the brain asks
	virtual bool Knows(const APawn& Who) const override;
	virtual bool Errand(FDHErrand& Out) override;
	virtual void Told(AActor* Who, const FVector& LastSeen) override;

	/** Something was heard there. Share: 1 right beside him, 0 at the edge of hearing. */
	void Hear(const FVector& At, float Share, bool bFight);
	void Search(const FVector& At, float Seconds);
	void Investigate(const FVector& At, bool bGrave);

	UFUNCTION(BlueprintPure, Category = "Senses") EDHAlarm GetMood() const { return Mood; }
	/** How sure he is, 0 to 1. */
	UFUNCTION(BlueprintPure, Category = "Senses") float GetMeter() const { return Meter; }
	/** The place he has in mind. */
	FVector GetKnown() const { return Known.World(); }
	bool SeesNow() const { return bSees; }
	/** She could step up behind him: he is not looking, and does not know of her. */
	bool IsOpen(const FVector& From) const;
	ADHFighter* Me() const;
	UFUNCTION(BlueprintPure, Category = "Senses") FString Report() const;

	FName Zone;
	TWeakObjectPtr<USceneComponent> Carrier;
	FDHSpot Post;

private:
	friend class UDHStealthSubsystem;
	float Sight(float& OutShare) const;
	void Become(EDHAlarm To);
	void LookAbout(float DeltaTime);
	void NextGoal();
	/** Where to go next on the way to a place. */
	FVector Way(const FVector& To);

	EDHAlarm Mood = EDHAlarm::Unaware;
	float Meter = 0.f, SinceSeen = 100.f, InMood = 0.f, Left = 0.f, Nerves = 0.f, There = 0.f, SinceWay = 10.f, SinceBody = 0.f, Alone = 0.f;
	bool bSees = false, bGraveMatter = false, bCried = false, bReported = false;
	FDHSpot Known, Goal, Step, From;
	int32 Turns = 0;
};

UCLASS()
class MYPROJECT_API UDHStealthSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static UDHStealthSubsystem* Get(const UObject* Context);
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHStealthSubsystem, STATGROUP_Tickables); }

	// ---- the place. Boxes and points are in the measures of the carrier, or of the world without one, cm
	/** An area whose guards hear of each other's alarms. Several boxes may make one zone. */
	void AddZone(FName Zone, const TArray<FBox>& Boxes, USceneComponent* Carrier, const TArray<FName>& Beside);
	/** How light it is in a room: 0 dark, 1 bright. Where rooms lie in each other the smaller counts. */
	void AddRoom(const FBox& Box, USceneComponent* Carrier, float Light);
	/** A lamp that lights her up wherever it shines: a searchlight, or one that can be shot out. A spot lights only its cone. */
	void AddLamp(USceneComponent* Lamp, float Reach);
	/** Points one can walk between, and which of them are joined: rooms and doors, stairs from end to end. */
	void AddWays(USceneComponent* Carrier, const TArray<FVector>& Points, const TArray<FIntPoint>& Links);
	/** Whatever lies here is not seen: a closet, a corner behind crates. */
	void AddHide(const FDHSpot& At, float Radius);
	/** Takes away all that belongs to this carrier (none: everything on the ground). */
	void Clear(USceneComponent* Carrier);

	/** Gives somebody senses. The zone may be left out: it is then the one he stands in. */
	UDHSensesComponent* Give(ADHFighter* Who, FName Zone = NAME_None, USceneComponent* Carrier = nullptr);

	UFUNCTION(BlueprintPure, Category = "DH|Stealth") EDHAlarm AlarmOf(FName Zone) const;
	DECLARE_MULTICAST_DELEGATE_ThreeParams(FOnAlarm, FName /*Zone*/, EDHAlarm /*New*/, EDHAlarm /*Old*/);
	FOnAlarm OnAlarm;
	/** The whole zone hears of it. */
	void Raise(FName Zone, EDHAlarm To, const FVector& At);
	UFUNCTION(BlueprintPure, Category = "DH|Stealth") FName ZoneAt(const FVector& World) const;
	/** 0 dark, 1 full light. */
	UFUNCTION(BlueprintPure, Category = "DH|Stealth") float LightAt(const FVector& World) const;
	bool IsHide(const FVector& World) const;
	/** Somebody is after her, or stands so near with nothing between that she could not begin here unnoticed. */
	bool IsWatched(const FVector& Feet) const;
	/** The most anybody near is sure of her, and how many are after her. */
	UFUNCTION(BlueprintPure, Category = "DH|Stealth") float MostSure() const;
	UFUNCTION(BlueprintPure, Category = "DH|Stealth") int32 After() const;

	/** How she can be seen just now. */
	struct FFigure
	{
		TWeakObjectPtr<APawn> Pawn;
		FVector Point[3];
		float Light = 1.f, Low = 1.f, Pace = 1.f;
		/** Nobody can see her: in a shaft, in a closet. */
		bool bGone = true;
	};
	const FFigure& Figure() const { return Seen; }
	void Noise(const FVector& At, float Metres, const AActor* By);
	const TArray<TWeakObjectPtr<UDHSensesComponent>>& All() const { return Guards; }

	/** For tests: some guards about her, and what everybody has in mind. */
	UFUNCTION(BlueprintCallable, Category = "DH|Stealth") ADHFighter* TestGuard(FVector Feet, float Yaw, FName Unit);
	UFUNCTION(BlueprintCallable, Category = "DH|Stealth") void TestNoise(FVector At, float Metres) { Noise(At, Metres, nullptr); }
	UFUNCTION(BlueprintPure, Category = "DH|Stealth") FString Report() const;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }

private:
	friend class UDHSensesComponent;
	struct FZone { TArray<FBox> Boxes; TWeakObjectPtr<USceneComponent> Carrier; bool bCarried = false; TArray<FName> Beside; EDHAlarm Alarm = EDHAlarm::Unaware; float Quiet = 0.f, Spread = -1.f; FDHSpot At; };
	struct FRoom { FBox Box; TWeakObjectPtr<USceneComponent> Carrier; bool bCarried = false; float Light = 1.f; };
	struct FLamp { TWeakObjectPtr<USceneComponent> Lamp; float Reach = 0.f; };
	struct FWays { TWeakObjectPtr<USceneComponent> Carrier; bool bCarried = false; TArray<FVector> Points; TArray<TArray<int32>> Next; };
	struct FHide { FDHSpot At; float Radius = 0.f; };
	/** One who has fallen: where he lies he can be found, where he stood he can be missed. */
	struct FGone { TWeakObjectPtr<ADHFighter> Who; FDHSpot Post; FName Zone; float Since = 0.f; bool bFound = false, bMissed = false; };

	/** The nearest point of the ways that can be walked to straight from here. */
	FVector StepTo(const FVector& From, const FVector& To) const;
	bool Free(const FVector& From, const FVector& To) const;
	/** Cries out: whoever is near enough and can hear him comes. */
	void Cry(const UDHSensesComponent& By, const FVector& At);
	void Look(float DeltaSeconds);
	void Steps(float DeltaSeconds);
	void Felled(AActor* Victim, AActor* Causer, AController* By);
	void OnHud(AHUD* Hud, UCanvas* Canvas);
	FDHStealthPage Write() const;
	void Read(const FDHStealthPage& Page);

	TMap<FName, FZone> Zones;
	TArray<FRoom> Rooms;
	TArray<FLamp> Lamps;
	TArray<FWays> Ways;
	TArray<FHide> Hides;
	TArray<FGone> Gone;
	TArray<TWeakObjectPtr<UDHSensesComponent>> Guards;
	/** From a saved game, until the guard they belong to is there. */
	TArray<FDHSensesPage> Owed;
	FFigure Seen;
	float SinceLook = 1.f, SinceStep = 0.f, WasFalling = 0.f;
	/** She has fallen and begins again: so many seconds nobody notices her, unless she makes herself known. */
	float Spared = 0.f;
	FDelegateHandle HudHandle, FelledHandle;
};
