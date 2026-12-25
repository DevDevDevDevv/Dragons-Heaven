// Taking hold of somebody: which of the drawn pairs (DHPair.h, pairs.json) fits here and now, whether he lets it happen, what it does to him,
// and what comes of it afterwards: a man thrown into others, a gun that changes hands and is dropped.
// One key asks for it. What happens is chosen by where they stand: a gun in his hands is taken from him, a wall behind him is used, somebody
// near by has him thrown at them, and otherwise it is a throw, a sweep or the knee, never the same twice running.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHGrapple.generated.h"

class ACharacter;
class UDHFightComponent;
class UStaticMeshComponent;
struct FDHMove;
struct FDHPairWish;

UENUM(BlueprintType)
enum class EDHGrab : uint8
{
	/** Nobody near enough, or no room. */
	None,
	/** It has begun. */
	Done,
	/** He would not be held. */
	Refused
};

UCLASS()
class MYPROJECT_API UDHGrappleSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool DoesSupportWorldType(const EWorldType::Type Type) const override { return Type == EWorldType::Game || Type == EWorldType::PIE; }
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHGrappleSubsystem, STATGROUP_Tickables); }

	/** She reaches for him. Only empty hands can. */
	UFUNCTION(BlueprintCallable, Category = "DH|Combat") static EDHGrab Grab(ACharacter* Lead, AActor* At);
	/** One of them by name, whether he would let it happen or not: for whoever has a reason of his own, and for tests. */
	UFUNCTION(BlueprintCallable, Category = "DH|Combat") static bool Do(ACharacter* Lead, ACharacter* Him, FName Name);
	/** What a full strip of momentum buys (DHMomentum.h): he is ended standing, against the wall behind him, with his own gun, or in the open. He has
	 *  to be off his balance, veterans and better broken. bAsk: only whether it would go. */
	static bool Finish(ACharacter* Lead, ACharacter* Him, bool bAsk);
	/** The part of that which has nothing to do with where they stand: her hands are free for it and he is off his balance. */
	static bool Endable(const ACharacter* Lead, const ACharacter* Him);
	/** His blow, turned aside just in time, is caught instead: the wrist held, an elbow for it. */
	static bool Catch(ACharacter* Lead, ACharacter* Him, const FDHMove& Blow);
	/** Both have hold of his gun: pulled round at the right moment it ends her way instead of his. True when the press was meant for that. */
	static bool Struggle(ACharacter* Lead);
	/** For the sign on the screen: both have his gun, and a press would win it NOW. Who it would be won from, or nobody. */
	static ACharacter* Winnable(const ACharacter* Lead);
	/** 0 lets everything happen, 1 nothing: by his rank, by what he is doing, and by how often it was tried on him of late. */
	UFUNCTION(BlueprintPure, Category = "DH|Combat") static float Resists(const ACharacter* Him);
	UFUNCTION(BlueprintPure, Category = "DH|Combat") static FString Report(const UObject* World);

	/** A wall behind him, and how far he has to be moved for it to be where it was drawn. */
	bool Wall(const ACharacter* Lead, const ACharacter* Him, FVector& Slide) const;

	/** Something came of it: the wall, a man struck by another, a gun taken. For the director and for tests. */
	UPROPERTY() TArray<FName> Told;

private:
	struct FThrown
	{
		TWeakObjectPtr<ACharacter> Who, By;
		TArray<TWeakObjectPtr<AActor>> Met;
		FVector Was = FVector::ZeroVector;
		float Left = 1.1f;
	};
	struct FTried
	{
		double At = -100.;
		int32 Times = 0;
	};

	bool Begin(ACharacter* Lead, ACharacter* Him, FName Name, FDHPairWish& Wish);
	void Mark(ACharacter* Lead, ACharacter* Him, FName Name, FName What);
	void Harm(ACharacter* Lead, ACharacter* Him, FName Name, FName What);
	void Take(ACharacter* Lead, ACharacter* Him);
	/** His weapon is struck out of his hand and falls where it is: with a staff she has no hand free to take it. */
	void Knock(ACharacter* Lead, ACharacter* Him, FName Name);
	void Drop();
	/** Somebody he could be thrown at, and how far the throw has to be turned for that. */
	bool Aim(const ACharacter* Lead, const ACharacter* Him, float& Turn) const;

	TArray<FThrown> Thrown;
	TMap<TWeakObjectPtr<const ACharacter>, FTried> Tried;
	FName Last, Before;
	double Caught = -100.;
	bool bCounter = false;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Taken;
	TWeakObjectPtr<ACharacter> Holder;
	float DropIn = 0.f;
	int32 Won = 0, Lost = 0;
	int32 Begun = 0, Refused = 0, Struck = 0, Guns = 0, Walls = 0;
};
