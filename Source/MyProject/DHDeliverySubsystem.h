// Bringing the player's own machines to them. One is asked for on the watch; a piece of open ground is looked for nearby, and the
// machine comes down on it from the sky or in over the sand. Never indoors, never under a roof, never on somebody's head.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHDeliverySubsystem.generated.h"

class APawn;
struct FDHMachineDef;

enum class EDHMachineState : uint8 { None, Home, Coming, Out, Aboard, Broken };

UCLASS()
class MYPROJECT_API UDHDeliverySubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual bool IsTickable() const override { return Coming.Num() > 0; }
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHDeliverySubsystem, STATGROUP_Tickables); }
	static UDHDeliverySubsystem* Get(const UObject* Context);

	/** Sends for a machine. The answer is a line for the player either way; bDone says whether it is on its way. */
	FText Request(FName Id, bool& bDone);
	/** Why nothing at all can be called for where she is now: aboard the airship nobody can bring her anything. Empty when it can. */
	FText WhyNotHere() const;
	UFUNCTION(BlueprintCallable, Category = "DH|Machines") bool Call(FName Id, FString& Answer);
	/** Brings one of her machines down exactly there, looking the way Yaw says, also when it is broken or standing elsewhere: for whoever
	 *  tells a story and has seen to the ground himself. False when she sits in it, does not own it, or it cannot be made. */
	bool Send(FName Id, const FVector& Ground, float Yaw);
	EDHMachineState StateOf(FName Id) const;
	/** One line on where it is and what it is doing. */
	FText Describe(FName Id) const;
	APawn* Live(FName Id) const { const TWeakObjectPtr<APawn>* P = Out.Find(Id); return P ? P->Get() : nullptr; }
	/** Which of the player's machines this is. */
	FName IdOf(const AActor* Machine) const;

	/** Level, open to the sky and empty for Radius cm round a point. Spot is the ground there. */
	bool IsOpenGround(const FVector& At, float Radius, float Height, FVector& Spot, float Steep = 0.32f) const;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }

private:
	struct FComing { FName Id; FVector Spot; float Left = 0.f; float Share = 1.f; bool bFacing = false; float Yaw = 0.f; };
	bool FindGround(const FDHMachineDef& Def, FVector& Spot, bool& bFar) const;
	void Bring(const FComing& What);
	/** Where a hover machine can come from without going through a wall. */
	FVector WayIn(const FVector& Spot, float Radius) const;
	void Felled(AActor* Victim, AActor* Causer, AController* By);
	void Refit();

	TMap<FName, TWeakObjectPtr<APawn>> Out;
	TArray<FComing> Coming;
	UPROPERTY() TMap<FName, TObjectPtr<UClass>> Classes;
	FDelegateHandle FelledHandle, RefitHandle;
};
