#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DHArmsComponent.generated.h"

class ACharacter;
class UDHWeaponData;
class UStaticMeshComponent;
struct FDHMove;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FDHArmsDrawn, int32, Slot, const UDHWeaponData*, Weapon);

/** A clip played over the upper body while the legs go on with what they were doing. */
struct FDHUpperPose
{
	const FDHMove* Move = nullptr;
	float Time = 0.f, Weight = 0.f;
};

/**
 * What a person carries: every weapon hangs on the body where it is kept, and the one that is drawn sits in the hand. Drawing
 * one is done by the hand: the clip that reaches for it says when the hand has it, and only then does it leave its place. The
 * one in hand tells the fight which moves to use. Whoever chooses, a key, the weapon wheel or an enemy's brain, only calls Draw.
 */
UCLASS(ClassGroup = (DragonsHeaven), meta = (BlueprintSpawnableComponent))
class MYPROJECT_API UDHArmsComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UDHArmsComponent();
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** What is carried, in the order of its slots. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Arms") TArray<TObjectPtr<UDHWeaponData>> Carried;
	/** Seconds a weapon takes to settle from where it was into the hand or into its place. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Arms") float SettleTime = 0.12f;

	/** How fast the hands work: 1 as the clips were drawn. */
	float ActRate = 1.f;

	UPROPERTY(BlueprintAssignable, Category = "Arms") FDHArmsDrawn OnDrawn;

	/** Asks for the weapon of a slot: what is in hand is put away first, then the other is drawn; -1 is bare hands. False for a
	 *  slot that holds nothing. */
	UFUNCTION(BlueprintCallable, Category = "Arms") bool Draw(int32 Slot);
	/** Puts away what is in hand at once, without the gesture: both hands are needed. */
	void Stow();
	/** One more to carry, during play: the slot it got, or the one it already had. */
	int32 Take(UDHWeaponData* Weapon);
	/** Only the first so many stay with her: a new game. */
	void Leave(int32 Count);
	/** What is in hand is wrenched out of it: it is carried no longer, and the mesh is whoever's who asked. None when the hands are empty. */
	UStaticMeshComponent* Rob();
	/** The next slot round, bare hands among them. */
	UFUNCTION(BlueprintCallable, Category = "Arms") bool Cycle(int32 Step = 1);
	/** The slot in hand, and the one asked for. */
	UFUNCTION(BlueprintPure, Category = "Arms") int32 GetDrawn() const { return Drawn; }
	UFUNCTION(BlueprintPure, Category = "Arms") int32 GetWanted() const { return Want; }
	UFUNCTION(BlueprintPure, Category = "Arms") const UDHWeaponData* GetWeapon() const;
	UFUNCTION(BlueprintPure, Category = "Arms") bool CanChange() const;
	/** A weapon is on its way into the hand or out of it. */
	UFUNCTION(BlueprintPure, Category = "Arms") bool IsChanging() const { return Phase != EPhase::None; }

	/** Plays one of the moves of the weapon in hand over the upper body: a reload. The name is given without the weapon's letters. */
	bool Act(FName Name, float Blend = 0.1f);
	void StopAct(float Blend = 0.15f);
	/** Seconds into that move, or -1 when it is not the one being played. */
	float ActTime(FName Name) const;
	/** The clip being played and the one it took over from. */
	const FDHUpperPose& GetUpper(int32 Which) const { return Upper[Which]; }
	/** 0 to 1: she sits down, and what is long and hangs down her back is drawn up clear of the seat. */
	void SetSeated(float Share) { Seated = Share; }
	/** She climbs through a hatch: what is long and hangs aslant is turned upright, clear of the rails. It takes a moment either way. */
	void SetUpright(bool bNow) { bUpright = bNow; }
	UStaticMeshComponent* GetPart(int32 Slot) const { return Parts.IsValidIndex(Slot) ? Parts[Slot].Get() : nullptr; }

protected:
	virtual void BeginPlay() override;

private:
	enum class EPhase : uint8 { None, Away, Take };
	struct FSettle
	{
		FTransform From, To;
		/** How far it has to go up its own length to clear a seat, in the space of its bone. */
		FVector Lift = FVector::ZeroVector;
		/** Where it hangs upright, for what is long. */
		FTransform Stand;
		bool bLong = false;
		float Share = 1.f;
	};

	void Hang(int32 Slot);
	/** There is one place for a gun and one for a blade: of several kept there, only the one last used is seen. */
	void Show();
	void Place(int32 Slot, bool bInHand, bool bSettle);
	bool Play(const UDHWeaponData* Weapon, const TCHAR* Name, float Blend);
	void Hold(int32 Slot);
	void Reach();

	UPROPERTY(Transient) TObjectPtr<ACharacter> Body;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Parts;
	TArray<FSettle> Settling;
	TArray<int32> Used;
	int32 Uses = 0;
	int32 Drawn = INDEX_NONE, Want = INDEX_NONE, Moving = INDEX_NONE;
	EPhase Phase = EPhase::None;
	FDHUpperPose Upper[2];
	FName Acting;
	float InRate = 10.f, OutRate = 6.f, Seated = 0.f, WasSeated = 0.f;
	float Upright = 0.f;
	bool bOut = false, bTransit = false, bUpright = false;
};
