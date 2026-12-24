// The people of the ship and of its station. Everybody has a place in the plan and a round of his own: he stands guard, sits at table, turns a
// valve, sleeps, and goes on to the next thing. Far from the player that is a number that runs along his way; near her he is a person who
// walks the same way from where the number was. Whoever has fallen stays fallen. What disturbs them, and what they then know, is the matter of
// UDHStealthSubsystem; this only takes them off their work and brings them back to it.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DHShipPlan.h"
#include "DHShipCrew.generated.h"

class ADHFighter;
class AHUD;
class UAnimSequence;
class UCanvas;
class UDHRestComponent;
class UDHSensesComponent;
class UStaticMeshComponent;

USTRUCT()
struct FDHCrewManPage
{
	GENERATED_BODY()

	/** The stop he is at or on his way to. */
	UPROPERTY() uint8 Stop = 0;
	UPROPERTY() bool bWalks = false;
	/** Along his way, cm, and seconds he still stays. */
	UPROPERTY() float Walked = 0.f;
	UPROPERTY() float Left = 0.f;
	/** 0 well, 1 taken down, 2 dead; and where he lies, in the measures of his ground. */
	UPROPERTY() uint8 Out = 0;
	UPROPERTY() FVector At = FVector::ZeroVector;
	UPROPERTY() float Yaw = 0.f;
};

/** One who was called in: he has no round in the plan. */
USTRUCT()
struct FDHCrewExtraPage
{
	GENERATED_BODY()

	UPROPERTY() FName Unit;
	UPROPERTY() FName Zone;
	UPROPERTY() TArray<int32> Places;
};

USTRUCT()
struct FDHCrewPage
{
	GENERATED_BODY()

	UPROPERTY() TArray<FDHCrewManPage> Men;
	UPROPERTY() TArray<FDHCrewExtraPage> Extra;
	UPROPERTY() bool bRoused = false;
	UPROPERTY() TMap<FName, int32> Called;
};

UCLASS(ClassGroup = (DragonsHeaven))
class MYPROJECT_API UDHShipCrew : public UActorComponent
{
	GENERATED_BODY()

public:
	UDHShipCrew();
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	/** The people of the plan, on the root of its owner. */
	void Muster(bool bStation);
	/** All of them away, and forgotten. */
	void Dismiss();

	/** Who is nearer than this, cm, is a person; a floor counts as four times its height. And how many may be at once. */
	float Range = 6000.f;
	int32 Most = 24;
	/** False: nobody appears any more, and whoever is there goes. The numbers go on. */
	void SetOnDuty(bool bOn);

	/** What they stand on has moved. */
	void Carry(const FTransform& Step);
	/** Out of bed, away from the table: from now on everybody walks about and looks. */
	void Rouse();
	bool IsRoused() const { return bRoused; }
	/** Some more, out of the nearest stairs or house that she cannot see, for this place (in the measures of the ground). How many have come. */
	int32 Reinforce(FName Zone, int32 Number, const FVector& At);
	/** Nobody is or walks in there. None: free again. */
	void KeepOut(FName Room);

	FDHCrewPage Write() const;
	void Read(const FDHCrewPage& Page);

	/** Where to go next on the way to a point of the world. False: there is no way. */
	bool Guide(int32 Man, const FVector& From, const FVector& To, FVector& Next);

	UFUNCTION(BlueprintPure, Category = "DH|Ship") int32 CountLive() const;
	UFUNCTION(BlueprintPure, Category = "DH|Ship") int32 CountOut() const;
	ADHFighter* Find(FName Id) const;
	/** Somebody has been taken down or has died. */
	DECLARE_MULTICAST_DELEGATE_OneParam(FOnOut, FName /*Zone*/);
	FOnOut OnOut;
	UFUNCTION(BlueprintPure, Category = "DH|Ship") FString Report() const;

private:
	enum class EDoes : uint8 { Duty, Disturbed, Runs };
	struct FMan
	{
		FDHCrewMan Def;
		TArray<int32> ExtraPlaces;
		bool bExtra = false;
		int32 Index = 0, Leader = INDEX_NONE;
		// ---- the number
		int32 Stop = 0;
		bool bWalks = false;
		double Walked = 0., Long = 0.;
		float Left = 0.f;
		TArray<FVector> Way;
		uint8 Out = 0;
		FVector OutAt = FVector::ZeroVector;
		float OutYaw = 0.f;
		// ---- the person
		TWeakObjectPtr<ADHFighter> Live;
		TWeakObjectPtr<UDHSensesComponent> Senses;
		TWeakObjectPtr<UDHRestComponent> Pose;
		EDoes Does = EDoes::Duty;
		/** 0 on his feet, 1 in his seat or at his work; where it was he stood before. */
		float Settle = 0.f, Clock = 0.f, Stuck = 0.f, Ran = 0.f;
		bool bSeat = false, bIn = false;
		FVector StoodAt = FVector::ZeroVector, SeatAt = FVector::ZeroVector;
		float StoodYaw = 0.f, SeatYaw = 0.f;
		double LastWalked = 0.;
		/** The list on his arm. */
		TWeakObjectPtr<UStaticMeshComponent> Board;
		// ---- the way he has been told
		TArray<FVector> Path;
		int32 Leg = 0;
		FVector PathTo = FVector::ZeroVector;
		float PathAge = 100.f;
		bool bNoWay = false;
	};

	const FDHShipPlan::FGround& Ground() const;
	USceneComponent* Base() const;
	FVector ToWorld(const FVector& Local) const;
	FVector ToLocal(const FVector& World) const;
	float BaseYaw() const;
	const FDHCrewStop& StopOf(const FMan& M) const { return M.Def.Tour[M.Stop % M.Def.Tour.Num()]; }
	const FDHShipPlace& PlaceOf(const FMan& M) const { return Ground().Places[StopOf(M).Place]; }
	FVector Stand(const FDHShipPlace& P) const;
	static bool IsSeat(FName Duty) { return Duty == TEXT("Eat") || Duty == TEXT("Sit") || Duty == TEXT("Write") || Duty == TEXT("Sleep"); }

	// ---- the numbers
	void Advance(FMan& M, float Dt);
	void Leave(FMan& M);
	void Arrive(FMan& M);
	void WayBack(FMan& M, const FVector& From);
	static FVector Along(const TArray<FVector>& Way, double Far, FVector* Dir = nullptr);
	void Where(const FMan& M, FVector& At, float& Yaw) const;
	void Lead(FMan& M);
	void Patrol(FMan& M, bool bAll);

	// ---- the people
	void Choose();
	bool Wake(FMan& M);
	void Sleep(FMan& M);
	void Drive(FMan& M, float Dt);
	void SitDown(FMan& M);
	bool GetUp(FMan& M, float Dt, bool bQuick);
	void Show(FMan& M, float Dt);
	void Run(FMan& M, float Dt);
	void Gone(FMan& M);
	bool Seen(const FVector& World, float Near) const;
	float Mind(const FMan& M) const;
	UAnimSequence* Clip(FName Duty, int32 Man);

	// ---- what they have in their hands
	/** Where somebody carries crates there are two stacks and one crate that goes from one to the other and back. */
	struct FPile
	{
		int32 Place = INDEX_NONE;
		FVector At = FVector::ZeroVector;
		float Yaw = 0.f;
		bool bRight = false, bHeld = false;
		TWeakObjectPtr<UStaticMeshComponent> Crate;
		FTransform Rest() const;
	};
	void Stack();
	FPile* PileOf(const FMan& M) { return Piles.FindByPredicate([&M, this](const FPile& P) { return P.Place == StopOf(M).Place; }); }
	void Hold(FMan& M);
	void Drop(FMan& M);
	TArray<FPile> Piles;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Goods;
	FTransform BoardAt = FTransform::Identity;
	bool bBoardKnown = false;
	void Chat(float Dt);
	void OnHud(AHUD* Hud, UCanvas* Canvas);

	TArray<FMan> Men;
	TMap<FName, int32> Called;
	UPROPERTY(Transient) TMap<FName, TObjectPtr<UAnimSequence>> Clips;
	bool bIsStation = false, bRoused = false, bActive = true;
	FName Closed;
	float SinceNumbers = 0.f, SinceChoice = 1.f;
	int32 Searches = 0;
	uint64 SearchFrame = 0;

	/** What two of them are saying to each other. */
	TArray<FText> Lines;
	TSet<uint32> Said;
	int32 Line = INDEX_NONE, Talkers[2] = {INDEX_NONE, INDEX_NONE};
	float LineLeft = 0.f, Quiet = 4.f;
	FDelegateHandle HudHandle;
};
