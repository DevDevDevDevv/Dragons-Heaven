// Whose turn it is in a fight on foot, with blows and with shots alike. Whoever wants to strike or to fire asks here first and gets a place,
// or goes on waiting. One budget covers everything that can hurt the same person at the same time, so that a fight against many presses
// without ever leaving no way out: two or three strike, one or two aim well, the rest pin, circle, feint, load or change their place.
// It owns nobody and moves nobody. The brains ask (DHFighterBrain, DHFighterShoot) and do as they please with the answer.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHCombatDirector.generated.h"

class ADHFighter;

/** What somebody wants to do to somebody: a blow or a few, a burst that is meant to hit, one careful shot, or fire that only keeps a head down. */
enum class EDHClaim : uint8 { Blow, Burst, Precise, Pin };

/** How somebody fights hand to hand. */
UENUM(BlueprintType)
enum class EDHManner : uint8 { Plain, Aggressive, Defensive, Heavy, Fast, Spear, Flanker };

/** What somebody does with a gun. */
UENUM(BlueprintType)
enum class EDHRole : uint8 { Rifle, Gunner, Marksman, Close, Support };

UCLASS()
class MYPROJECT_API UDHCombatDirector : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static UDHCombatDirector* Get(const UObject* Context);

	/** May he begin? Lands: seconds until it could hurt, Lasts: for how long after that. Asked again and again while he waits; whoever is best
	 *  placed gets it. True: he holds a place, until he lets go of it, is thrown off balance, misses, or has had it for long enough. */
	bool Ask(ADHFighter* Who, AActor* On, EDHClaim What, float Lands, float Lasts = 0.4f);
	/** He is done, and does not ask again for Rest seconds. */
	void Release(ADHFighter* Who, float Rest);
	bool Holds(const ADHFighter* Who) const { return FindTurn(Who) != nullptr; }
	/** Whether asking would make sense at all, without asking. */
	bool HasRoom(const ADHFighter* Who, const AActor* On, EDHClaim What) const;
	/** For a blow, in the moment it would begin: it lands In seconds from now. No two people's blows land together, and after one has found her
	 *  she has a moment in which only the same man goes on. Yes: the moment is his. */
	bool MayStrike(const ADHFighter* Who, const AActor* On, float In);
	/** Somebody's blow lands on this one about now: whoever is firing keeps his shots off her meanwhile. */
	bool IsBlowDue(const AActor* On) const;
	/** For a careful shot, in the moment it would be fired: nothing else arrives together with it, and she could still get away. */
	bool IsFair(const ADHFighter* Who, const AActor* On) const;
	/** Where he goes while he waits: a place round the enemy that is his alone and slowly moves on, on the ground his enemy stands on.
	 *  Asked for in every frame he waits; it is given up when he stops asking. */
	bool Place(ADHFighter* Who, AActor* On, FVector& At);
	/** Whether she has him before her eyes; true for whoever is not the player. */
	static bool IsSeen(const ADHFighter* Who, const AActor* On);
	/** How far somebody could do anything about being attacked just now, 0 to 1. */
	static float Fair(const AActor* On);
	/** How hard somebody is pressed, 0 to 1. */
	UFUNCTION(BlueprintPure, Category = "Combat Director") float Pressure(const AActor* On) const;
	/** How many hold a place on them now: 0 blows, 1 bursts, 2 careful shots, 3 pinning fire. For tests. */
	UFUNCTION(BlueprintPure, Category = "Combat Director") int32 CountTurns(const AActor* On, int32 What) const;
	UFUNCTION(BlueprintPure, Category = "Combat Director") FString Report(const AActor* On) const;
	/** What has found the player since this was asked last: blows, shots, blows and shots of different people within half a second, two people's
	 *  blows within a third of one, hits while she held somebody, and hits from where she did not look. For tests. */
	UFUNCTION(BlueprintCallable, Category = "Combat Director") FString Tally();

	/** Everybody about her thinks twice: nobody begins anything for a moment. Elites hardly mind. */
	void Daunt(const AActor* By, float Within, float Seconds);

	virtual void OnWorldBeginPlay(UWorld& World) override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHCombatDirector, STATGROUP_Tickables); }

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type Type) const override { return Type == EWorldType::Game || Type == EWorldType::PIE; }

private:
	/** Times are those of the world, seconds. */
	struct FTurn
	{
		TWeakObjectPtr<ADHFighter> Who;
		TWeakObjectPtr<AActor> On;
		EDHClaim What = EDHClaim::Blow;
		double Since = 0., Lands = 0., Ends = 0., Until = 0.;
		/** Lands is the moment his last blow arrives, not a guess. */
		bool bStruck = false;
	};
	struct FWish
	{
		TWeakObjectPtr<AActor> On;
		EDHClaim What = EDHClaim::Blow;
		double At = 0., Since = 0.;
		float Score = 0.f;
	};
	struct FSpot
	{
		TWeakObjectPtr<AActor> On;
		double At = 0., NextTurn = 0.;
		/** Degrees round the enemy, cm from him, and which way he drifts. */
		float Angle = 0.f, Out = 300.f, Way = 1.f;
		FVector Feet = FVector::ZeroVector;
	};
	const FTurn* FindTurn(const ADHFighter* Who) const;
	void End(int32 Index, float Rest);
	/** How many fight this one just now. */
	int32 Crowd(const AActor* On) const;
	/** Points that may be spent on this one, and how many blows and good shooters at once. */
	float Budget(const AActor* On, int32 Many, int32& Blows, int32& Aims) const;
	float Spent(const AActor* On) const;
	bool Allowed(const ADHFighter* Who, const AActor* On, EDHClaim What, float Lands, float Lasts) const;
	float Rate(const ADHFighter* Who, const AActor* On, EDHClaim What, double Since) const;
	void Arrange(AActor* On);

	TArray<FTurn> Turns;
	TMap<TWeakObjectPtr<ADHFighter>, FWish> Wishes;
	TMap<TWeakObjectPtr<ADHFighter>, FSpot> Spots;
	TMap<TWeakObjectPtr<ADHFighter>, double> Resting;
	struct FFound
	{
		double At = 0.;
		TWeakObjectPtr<AActor> By;
		bool bShot = false;
	};
	void Count();
	/** The last few things that hit the player, and the sums Tally gives out. */
	TArray<FFound> Found;
	int32 Sums[6] = {};
	/** When somebody last began from where she does not look. */
	double Unseen = -10., Sweep = 0.;
};
