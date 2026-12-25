// Momentum: what fighting well and never the same way twice gives her. Slipping a blow, turning one aside, taking a weapon, a hold, a throw into
// a wall or into another man, and blows that vary all fill one strip; being thrown off balance empties it. Full, it is good for one finisher on
// somebody who still stands. Nothing more: no levels, no points to spend.
// Whoever knows that something happened says so with Feed, wherever it happens; for anybody but the player that does nothing. The numbers are in
// Content/DragonsHeaven/Data/momentum.json and are read when a world begins.

#pragma once

#include "CoreMinimal.h"
#include "DHCombatTypes.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHMomentum.generated.h"

class ACharacter;
class AHUD;
class UCanvas;
class UDHVitalsComponent;

UENUM(BlueprintType)
enum class EDHFeat : uint8
{
	/** A blow that landed on no guard. */
	Blow,
	/** A blow that would have landed went past her. */
	Dodge,
	/** Turned aside, caught or answered. */
	Counter,
	Disarm,
	/** A hold, a throw, a sweep, a shove. */
	Grapple,
	/** A wall, an edge, one man thrown into another. */
	Environment
};

/** momentum.json. The strip goes from 0 to 1. */
USTRUCT()
struct FDHMomentumRules
{
	GENERATED_BODY()

	/** A blow, and how much more each further one of a varied chain is worth, up to Most. */
	UPROPERTY() float Blow = 0.05f;
	UPROPERTY() float Vary = 0.015f;
	UPROPERTY() float Most = 0.10f;
	/** So many blows back, the same kind again is worth only this share, and the chain begins anew. */
	UPROPERTY() int32 Memory = 2;
	UPROPERTY() float Same = 0.25f;
	/** Seconds between two blows of one chain. */
	UPROPERTY() float Chain = 3.f;
	UPROPERTY() float Dodge = 0.18f;
	UPROPERTY() float Counter = 0.22f;
	UPROPERTY() float Disarm = 0.28f;
	UPROPERTY() float Grapple = 0.22f;
	UPROPERTY() float Environment = 0.30f;
	/** What is left of any of these for each time it was among the last four. */
	UPROPERTY() float Again = 0.55f;
	/** What a blow takes that makes her flinch, stagger, fall; and a bullet, against that. */
	UPROPERTY() float Flinch = 0.06f;
	UPROPERTY() float Stagger = 0.25f;
	UPROPERTY() float Fall = 0.50f;
	UPROPERTY() float Bullet = 0.5f;
	/** Seconds it stays without anything done, the same when it is full, and how fast it sinks afterwards, a second. */
	UPROPERTY() float Rest = 5.f;
	UPROPERTY() float RestFull = 12.f;
	UPROPERTY() float Sink = 0.08f;
};

/** She has spent it: on whom. Those who stand by may well think twice. */
DECLARE_MULTICAST_DELEGATE_TwoParams(FDHMomentumSpent, AActor* /*Who*/, AActor* /*On*/);

UCLASS()
class MYPROJECT_API UDHMomentumSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static UDHMomentumSubsystem* Get(const UObject* Context);
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHMomentumSubsystem, STATGROUP_Tickables); }

	/** Who did what, and to whom. Move: for a blow the KIND the player asked for (FDHMove::Kin: Light, Heavy, Shove ...), not the clip the game chose,
	 *  or one button held down would pass for variety; for the rest what it was. Safe at any time, also before a world has begun. */
	UFUNCTION(BlueprintCallable, Category = "DH|Momentum") static void Feed(const AActor* Who, EDHFeat Feat, FName Move, AActor* On = nullptr);
	/** How full it is, 0 to 1, for the camera and for sounds; 0 for anybody but the player. */
	UFUNCTION(BlueprintCallable, Category = "DH|Momentum") static float Share(const AActor* Who);
	/** Good for a finisher. Never for anybody but the player. */
	UFUNCTION(BlueprintCallable, Category = "DH|Momentum") static bool IsFull(const AActor* Who);
	/** Called when the finisher begins. False, and nothing happens, when there is not enough. */
	UFUNCTION(BlueprintCallable, Category = "DH|Momentum") static bool Spend(const AActor* Who, AActor* On);
	/** The heavy key, with a full strip: ends whoever is off his balance within reach, At before all others. Veterans and elites only once their
	 *  balance is broken. True when it has begun; then the strip is empty and the press used up. */
	UFUNCTION(BlueprintCallable, Category = "DH|Momentum") static bool Finisher(ACharacter* Who, AActor* At);
	/** Whom she would have to step up to first: off his balance, but thrown back too far to be taken hold of. Nobody while somebody stands near enough,
	 *  or the strip is not full. */
	static ACharacter* Beyond(ACharacter* Who, const AActor* First);
	/** She is on her way to him: he does not find his balance again before she is there. */
	static bool IsCaught(const AActor* Him);
	/** Said every frame while a finisher could begin on somebody: he is marked. Nothing shows unless it is full. */
	UFUNCTION(BlueprintCallable, Category = "DH|Momentum") static void Mark(const AActor* Who, AActor* On);

	FDHMomentumSpent OnSpent;

	UFUNCTION(BlueprintCallable, Category = "DH|Momentum") float GetAmount() const { return Amount; }
	/** For tests. */
	UFUNCTION(BlueprintCallable, Category = "DH|Momentum") void SetAmount(float To);
	UFUNCTION(BlueprintCallable, Category = "DH|Momentum") FString Report() const;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }

private:
	/** The subsystem when Who is the player on foot, or none. */
	static UDHMomentumSubsystem* Of(const AActor* Who);
	void Done(EDHFeat Feat, FName Move);
	void Watch(UDHVitalsComponent* Hers);
	UFUNCTION() void Struck(const FDHHit& Hit, EDHReaction Reaction);
	/** Whom it would be, with nothing begun. */
	static ACharacter* Choose(ACharacter* Her, const AActor* First, bool bBeyond = false);
	void OnHud(AHUD* Hud, UCanvas* Canvas);

	FDHMomentumRules Rules;
	TWeakObjectPtr<UDHVitalsComponent> Vitals;
	TWeakObjectPtr<AActor> Marked, Caught;
	float Amount = 0.f;
	/** Seconds since anything was done, since the last blow, since he was marked, since it became full, since it was spent. */
	float AskedAgo = 0.f, CaughtAgo = 100.f;
	float Idle = 100.f, SinceBlow = 100.f, SinceMark = 100.f, SinceFull = 100.f, SinceSpent = 100.f;
	/** The last blows and the last of the other feats, newest at the end; and how many blows the present chain has. */
	TArray<FName> Blows, Feats;
	int32 Links = 0;
	/** On the screen: how much shows, where the red part ends that follows, how clearly the strip is seen. */
	float Shown = 0.f, Seen = 0.f;
	/** So long the sign at his gun has been there. */
	float WinFor = 0.f;
	/** Counted for tests. */
	int32 Counts[6] = {};
	FDelegateHandle HudHandle;
};
