// A battle between the player and several war machines that are led: they stand on guard until somebody says so, then they take turns,
// spread out round her, let off a volley together, and bring in those who were held back. What it consists of is in battles.json.
// It also sends her own machine to a place where she can climb aboard. It begins nothing by itself: whoever tells the story calls it.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHMechBattle.generated.h"

class ADHMech;
class UDHVitalsComponent;
struct FDHHit;

UENUM(BlueprintType)
enum class EDHBattle : uint8 { None, Guard, Fight, Won, Lost };

/** One machine of it. */
USTRUCT()
struct FDHBattleUnit
{
	GENERATED_BODY()

	UPROPERTY() FName Machine;
	/** Share of the armour such a machine usually has. */
	UPROPERTY() float Health = 1.f;
	/** Its post in metres from the middle: X ahead, Y to the right. */
	UPROPERTY() FVector At = FVector::ZeroVector;
	/** Which way it looks there, seen from the way the place faces. */
	UPROPERTY() float Yaw = 0.f;
	/** 0 fights from the beginning, 1 joins later, and so on. */
	UPROPERTY() int32 Wave = 0;
};

USTRUCT()
struct FDHBattleDef
{
	GENERATED_BODY()

	UPROPERTY() FName Id;
	/** What the machines are called in the line of the objective. */
	UPROPERTY() FText Name;
	UPROPERTY() uint8 Team = 1;
	UPROPERTY() TArray<FDHBattleUnit> Units;
	/** How many attack in earnest at the same time, and for how many seconds one of them may. */
	UPROPERTY() int32 Press = 2;
	UPROPERTY() float Turn = 9.f;
	/** The next wave comes when so few still stand, or after so many seconds. */
	UPROPERTY() int32 NextWave = 1;
	UPROPERTY() float NextAfter = 75.f;
	/** Seconds from one volley to the next. */
	UPROPERTY() float Volley = 28.f;
	/** Seconds she has at most to get aboard before they shoot in earnest. */
	UPROPERTY() float Grace = 12.f;
	/** Metres from the middle they follow her, and metres at which they become machines instead of numbers. */
	UPROPERTY() float Leash = 700.f;
	UPROPERTY() float Wake = 750.f;
	/** Share of their usual damage that they do: five against one would otherwise be over in half a minute. */
	UPROPERTY() float Force = 1.f;
	/** Seconds until another machine is sent when hers is lost. */
	UPROPERTY() float Spare = 20.f;
	/** What their commander calls out: Begin, Volley, Wave, Last, Won; and to her: Spare, Away. */
	UPROPERTY() TMap<FName, FText> Words;
};

USTRUCT()
struct FDHBattleBook
{
	GENERATED_BODY()

	UPROPERTY() TArray<FDHBattleDef> Battles;
	static const FDHBattleBook& Get();
	const FDHBattleDef* Battle(FName Id) const { return Battles.FindByPredicate([Id](const FDHBattleDef& B) { return B.Id == Id; }); }
};

// ---------------------------------------------------------------------------------------------- what is written down
USTRUCT()
struct FDHBattleMan
{
	GENERATED_BODY()

	/** On the ground, in the world. */
	UPROPERTY() FVector At = FVector::ZeroVector;
	UPROPERTY() float Yaw = 0.f;
	/** Of its armour; 0 has fallen. */
	UPROPERTY() float Share = 1.f;
};

USTRUCT()
struct FDHBattleRecord
{
	GENERATED_BODY()

	UPROPERTY() FName Id;
	UPROPERTY() EDHBattle State = EDHBattle::None;
	UPROPERTY() FVector At = FVector::ZeroVector;
	UPROPERTY() float Yaw = 0.f;
	/** In the order of the units. */
	UPROPERTY() TArray<FDHBattleMan> Men;
	/** The machine that was sent to fetch her, and where to. */
	UPROPERTY() FName Fetch;
	UPROPERTY() FVector FetchAt = FVector::ZeroVector;
	UPROPERTY() float FetchYaw = 0.f;
};

// ---------------------------------------------------------------------------------------------- the battle
UCLASS()
class MYPROJECT_API UDHMechBattle : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual bool IsTickable() const override { return State != EDHBattle::None || !Fetch.IsNone(); }
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHMechBattle, STATGROUP_Tickables); }
	static UDHMechBattle* Get(const UObject* Context);

	/** Its machines stand crewed at their posts and look about. At is the middle of the place on the ground, Yaw the way it faces. */
	UFUNCTION(BlueprintCallable, Category = "DH|Battle") bool Deploy(FName Id, FVector At, float Yaw);
	/** The fight. False unless they are on guard, so that it cannot begin twice, or without anybody. */
	UFUNCTION(BlueprintCallable, Category = "DH|Battle") bool Begin();
	/** Back to the moment before Begin, however it stands now. */
	UFUNCTION(BlueprintCallable, Category = "DH|Battle") bool Retry();
	/** Takes everything away. Her own machine stays. */
	UFUNCTION(BlueprintCallable, Category = "DH|Battle") void Clear();
	/** Those on guard look over there for a while: a noise, an alarm. */
	UFUNCTION(BlueprintCallable, Category = "DH|Battle") void Watch(FVector Where, float Seconds);

	UFUNCTION(BlueprintPure, Category = "DH|Battle") EDHBattle GetState() const { return State; }
	UFUNCTION(BlueprintPure, Category = "DH|Battle") int32 CountStanding() const;
	/** How many are left, for the line of the objective. Empty when there is no fight. */
	UFUNCTION(BlueprintPure, Category = "DH|Battle") FText Line() const;

	/** Her own machine comes down exactly there, also when it is broken or standing somewhere else. False when none could be made. */
	UFUNCTION(BlueprintCallable, Category = "DH|Battle") bool SendExtraction(FVector Ground, float Yaw);
	/** The machine sent for her; none while it is not in the world. */
	UFUNCTION(BlueprintPure, Category = "DH|Battle") APawn* GetExtraction() const;
	/** It stands there and can be climbed into. */
	UFUNCTION(BlueprintPure, Category = "DH|Battle") bool IsExtractionThere() const;
	/** She sits in a war machine. */
	UFUNCTION(BlueprintPure, Category = "DH|Battle") bool IsAboard() const;

	DECLARE_MULTICAST_DELEGATE_OneParam(FOnBattle, EDHBattle);
	FOnBattle OnState;
	/** Somebody has hit a machine on guard. */
	DECLARE_MULTICAST_DELEGATE_TwoParams(FOnStruck, ADHMech*, AActor* /*By*/);
	FOnStruck OnStruck;
	/** What is called out. With nobody listening it goes on the screen as a notice. */
	DECLARE_MULTICAST_DELEGATE_OneParam(FOnWord, const FText&);
	FOnWord OnWord;

	FDHBattleRecord Save() const;
	void Load(const FDHBattleRecord& Record);

	/** For the tests: everything about it in a few lines, and the machines that are in the world. */
	UFUNCTION(BlueprintPure, Category = "DH|Battle") FString Report() const;
	UFUNCTION(BlueprintPure, Category = "DH|Battle") TArray<ADHMech*> GetMachines() const;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }

private:
	struct FMan
	{
		TWeakObjectPtr<ADHMech> Live;
		/** Where it is or was last, on the ground. */
		FVector At = FVector::ZeroVector;
		float Yaw = 0.f, Share = 1.f;
		bool bFallen = false, bJoined = false, bPress = false;
		/** Seconds of its turn, seconds since its last, seconds it defends itself while on guard, seconds without a step. */
		float Turn = 0.f, Waited = 100.f, Angry = 0.f, Still = 0.f;
		FVector Was = FVector::ZeroVector, Place = FVector::ZeroVector;
		TWeakObjectPtr<AActor> By;
	};
	void Enter(EDHBattle To);
	void Say(FName Word);
	FVector PostOf(int32 I) const;
	float PostYawOf(int32 I) const;
	APawn* Player() const;
	/** Somebody far away is a number, somebody near is a machine. */
	void Embody(const FVector& Eye);
	bool Wake(int32 I);
	void Sleep(FMan& M);
	void Command(float Step);
	bool IsSpared() const;
	void Turns(APawn* Her, float Step);
	void Places(const APawn* Her);
	void Unstick(const APawn* Her, float Step);
	void Join(int32 Wave);
	void Hit(ADHMech* Who, AActor* By);
	void Fetching(float Step);
	UFUNCTION() void Fallen(const FDHHit& Hit);
	void Hear(bool bOn);

	const FDHBattleDef* Def = nullptr;
	EDHBattle State = EDHBattle::None;
	FVector Middle = FVector::ZeroVector;
	float Facing = 0.f;
	TArray<FMan> Men;
	/** The moment before Begin. */
	FDHBattleRecord Before;
	float SinceStep = 0.f, SinceBegin = 0.f, SinceWave = 0.f, ToVolley = 0.f, Volleying = 0.f, WatchLeft = 0.f, Asleep = 0.f;
	int32 Wave = 0;
	bool bBeenAboard = false, bAwayTold = false, bLastTold = false;
	FVector WatchAt = FVector::ZeroVector;

	FName Fetch;
	FVector FetchAt = FVector::ZeroVector;
	float FetchYaw = 0.f, FetchLeft = 0.f, Landed = 0.f;
	int32 Lost = 0;
	TWeakObjectPtr<UDHVitalsComponent> Heard;
};
