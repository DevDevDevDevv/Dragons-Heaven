// The strong boxes and how she opens one. The box and its lid stand here as instances, one draw for each paint; the lid of the one she is at
// turns with her hands and stays open once it is empty. What lies in it is there to be seen: the things rise out of the box one after the
// other with their name and number, and go into her bag when she takes them.
// What lies in it, and what is hers afterwards, is the business of UDHLootSubsystem. Her clips and their marks: ArtCollection/Tools/av_open.py;
// the box: ArtCollection/Tools/dh_ship/chests.py.

#pragma once

#include "CoreMinimal.h"
#include "DHStealth.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHChest.generated.h"

class ADHAvocet;
class AHUD;
class UCanvas;
class UInstancedStaticMeshComponent;
class UStaticMesh;
class UStaticMeshComponent;

/** One thing as it is shown. */
struct FDHShownFind
{
	/** The model: "Bandage", "Marks", "Cloth", "Paper" and the like, or none when Mesh is given. */
	FName Model;
	TWeakObjectPtr<UStaticMesh> Mesh;
	FText Name;
	int32 Number = 1;
	/** She cannot carry it: it sinks back where it lay. */
	bool bStays = false;
};

UCLASS()
class MYPROJECT_API UDHChestSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static UDHChestSubsystem* Get(const UObject* Context);
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHChestSubsystem, STATGROUP_Tickables); }

	/** From where she looks at a box to its middle, and from the middle to where she kneels, cm. */
	static constexpr float Ahead = 95.f;
	static constexpr float Kneels = 82.f;

	/** A box for the place At, where somebody looks at it from; in the carrier's measures when there is one. */
	void Put(FName Id, const FTransform& At, USceneComponent* Carrier);
	void Forget(const FString& Prefix);

	/** She goes there and opens it. bBox: it is one of ours, and she kneels; otherwise a desk or a shelf, and she stands. Take: called once, when
	 *  the things leave the box; true when all of it had been seen by then. False when she cannot do it now. */
	bool Begin(FName Id, const FTransform& At, USceneComponent* Carrier, bool bBox, const TArray<FDHShownFind>& Finds, TFunction<void(bool bSeen)> Take);
	bool IsBusy() const { return Phase != EPhase::None; }
	/** The things are up and wait for her. */
	bool IsShowing() const { return Phase == EPhase::Look; }
	/** She takes them now. */
	void Hurry();
	/** For tests. */
	UFUNCTION(BlueprintCallable, Category = "DH|Loot") FString Report() const;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }

private:
	enum class EPhase : uint8 { None, Open, Look, Take, Up };
	struct FBox
	{
		FName Id;
		/** Its middle on the floor, looking at her; in the carrier's measures. */
		FTransform At;
		TWeakObjectPtr<USceneComponent> Carrier;
		TWeakObjectPtr<UInstancedStaticMeshComponent> Lid;
		int32 Index = INDEX_NONE;
		float Angle = -1.f;
	};
	struct FThing
	{
		FDHShownFind Find;
		TWeakObjectPtr<UStaticMeshComponent> Body;
		/** Where its middle lies in the box and where it hangs above it, in the measures of the box. */
		FVector Lies = FVector::ZeroVector, Hangs = FVector::ZeroVector, Middle = FVector::ZeroVector;
		float Size = 1.f, Yaw = 0.f, Tilt = 0.f, Up = 0.f, Gone = 0.f;
		int32 Row = 0;
		bool bFlat = false, bHome = false;
	};
	static FTransform BoxAt(const FTransform& At, bool bBox);
	void Build();
	void Turn(FBox& B, float Angle);
	void Lay(const TArray<FDHShownFind>& Finds);
	void Move(ADHAvocet* A, float DeltaSeconds);
	void Finish();
	void Sound(const TCHAR* Name, float Volume, float Pitch) const;
	void OnHud(AHUD* Hud, UCanvas* Canvas);
	FTransform World() const;
	UStaticMesh* Model(const FString& Name);

	TArray<FBox> Boxes;
	TArray<TWeakObjectPtr<UInstancedStaticMeshComponent>> Drawn;
	UPROPERTY() TMap<FName, TObjectPtr<UStaticMesh>> Models;
	/** Carries what stands on the ground. */
	UPROPERTY() TObjectPtr<AActor> Ground;
	bool bDirty = false;
	float Since = 0.f;

	EPhase Phase = EPhase::None;
	FName Now;
	FTransform Place;
	TWeakObjectPtr<USceneComponent> Carrier;
	bool bCarried = false, bBoxed = false, bTaken = false, bLetGo = false, bViews = false;
	/** The share of the clip she is at, seconds in this phase, and how long everything could be seen. */
	float Share = 0.f, Clock = 0.f, Seen = 0.f;
	TArray<FThing> Things;
	TFunction<void(bool)> Take;
	FRotator View = FRotator::ZeroRotator;
	FDelegateHandle HudHandle;
};
