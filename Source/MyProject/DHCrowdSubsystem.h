// The people of the city. Every resident is one of a fixed number of persons with a face, a trade and a place of their own, who exist for
// the whole session wherever the player is. What they cost depends on how near they are:
//   nearest ones    a real figure (ADHCivilian) that blends, turns the head, makes room and can be spoken to
//   further away    an instance in a crowd that the graphics card animates, walking and talking just the same
//   out of sight    a few numbers, moved along a couple of times a second
// They walk on the net of paths in UDHCityData, so no navigation mesh and no traces are needed.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "InstanceDataTypes.h"
#include "DHCivilKit.h"
#include "DHCrowdSubsystem.generated.h"

class ADHCivilian;
class AHUD;
class APlayerController;
class SDHTalkCard;
class UAnimSequenceTransformProviderDataInstance;
class UCanvas;
class UInstancedSkinnedMeshComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(FDHTalkEvent, int32, Person, EDHTalkTopic, Topic, FText, Line);

/** One resident. */
struct FDHResident
{
	FDHCivilLook Look;
	EDHCivilJob Job = EDHCivilJob::Citizen;
	EDHQuarter Quarter = EDHQuarter::Core;
	int32 Goods = 0;

	/** World cm. */
	FVector At = FVector::ZeroVector;
	float Yaw = 0, WantYaw = 0;
	/** The spot they are at or going to; the one they always come back to, if any; where they are on the net. */
	int32 Spot = -1, Home = -1, Node = -1;
	/** Somebody they go about with: they share the way and the destination. */
	int32 Friend = -1;
	bool bLeads = true;
	/** How far to the right they like to walk, and how briskly. */
	float Lane = 0.5f, Pace = 1.f;

	enum class EState : uint8 { Stay, Walk, Flee, Speak };
	EState State = EState::Stay;
	/** Seconds until they think of something else. */
	float Left = 0, Seated = 0;
	/** The way ahead, relative to the middle of the city. */
	TArray<FVector2f> Way;
	int32 Next = 0;
	/** Steps to the side to let others pass, cm, and the speed at which they still move. */
	float Aside = 0, Going = 1;

	EDHCivilClip Clip = EDHCivilClip::IdleA, Was = EDHCivilClip::IdleA;
	double Began = 0, WasBegan = 0, Changed = -10;
	float Rate = 1, WasRate = 1;
	float HeadYaw = 0, HeadPitch = 0;
	double NextFidget = 0, LastGreeting = -1000, Behind = 0;

	/** How they are shown. */
	int32 Figure = -1;
	bool bDrawn = false;
	/** Too far off for a shadow of their own: such people are drawn by a second set of batches. */
	bool bFaint = false;
	int32 Batch(int32 K, int32 NumPieces) const { return Look.Piece[K] + (bFaint ? NumPieces : 0); }
	FPrimitiveInstanceId Shown[FDHCivilLook::MaxPieces];
	int32 Track[FDHCivilLook::MaxPieces] = {-1, -1, -1, -1, -1, -1, -1};
	/** What has been said to the player, one bit a line. */
	TSet<int32> Said;
};

UCLASS(Config = Game)
class MYPROJECT_API UDHCrowdSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	UDHCrowdSubsystem();
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHCrowdSubsystem, STATGROUP_Tickables); }

	/** The most people shown as real figures, and how near they must be, cm. */
	UPROPERTY(Config, EditAnywhere, Category = "DH|Crowd") int32 NearCount = 30;
	UPROPERTY(Config, EditAnywhere, Category = "DH|Crowd") float NearRange = 3200.f;
	/** The most people shown as crowd behind them, and how far they are drawn, cm. */
	UPROPERTY(Config, EditAnywhere, Category = "DH|Crowd") int32 FarCount = 460;
	UPROPERTY(Config, EditAnywhere, Category = "DH|Crowd") float FarRange = 26000.f;
	/** Strollers, on top of merchants, workers and guards. */
	UPROPERTY(Config, EditAnywhere, Category = "DH|Crowd") int32 Strollers = 2300;

	/** Something frightening happened: everybody within Radius runs. */
	UFUNCTION(BlueprintCallable, Category = "DH|Crowd") void Alarm(const FVector& At, float Radius);
	/** The same from anywhere: shots, blasts and blows say where they are, and civilians within Radius cm run from it. */
	static void Noise(const UObject* Context, const FVector& At, float Radius);
	/** F on foot, facing somebody. */
	bool HandleUseKey();
	void OpenTalk(int32 Person);
	void CloseTalk();
	/** Where somebody's face is. */
	FVector FaceOf(const FDHResident& P) const;
	bool IsTalking() const { return Speaker >= 0; }
	/** For tests: the answers are there to be picked. */
	UFUNCTION(BlueprintPure, Category = "DH|Crowd") bool IsWaitingForAnswer() const;
	/** What this person says about a topic; not the same thing twice until they run out. */
	FText Say(int32 Person, EDHTalkTopic Topic);
	/** Raised with every line, for quests and other stories to listen to. */
	UPROPERTY(BlueprintAssignable, Category = "DH|Crowd") FDHTalkEvent OnTalk;

	/** For tests: how many there are, are shown, and what the crowd's own thinking costs. */
	UFUNCTION(BlueprintCallable, Category = "DH|Crowd") FString Report() const;
	UFUNCTION(BlueprintCallable, Category = "DH|Crowd") void SetCounts(int32 Near, int32 Far);
	/** For tests: opens the talk with whoever is nearest. Returns who it is. */
	UFUNCTION(BlueprintCallable, Category = "DH|Crowd") FString TalkToNearest();
	UFUNCTION(BlueprintCallable, Category = "DH|Crowd") FString Ask(EDHTalkTopic Topic);

	const TArray<FDHResident>& GetPeople() const { return People; }
	const UDHCityData* GetCity() const { return City; }
	/** Who would answer if the player spoke now; -1: nobody. */
	int32 GetInReach() const { return bAwake && Speaker < 0 ? InReach() : -1; }
	const UDHCivilKit* GetKit() const { return Kit; }
	static FText Trade(const FDHResident& P);

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	double LastNoise = -10.;
	float LastRadius = 0.f;
	struct FLink { int32 To = 0, Edge = 0; float Length = 0; };

	void Populate();
	int32 AddPerson(EDHCivilJob Job, int32 Spot, int32 Seed);
	bool FindWay(int32 From, int32 To, TArray<int32>& Out);
	void Lay(FDHResident& P, const TArray<int32>& Nodes, const FDHCitySpot* End);
	void Decide(int32 I);
	void Settle(int32 I);
	void Flee(int32 I, const FVector& From);
	void Live(int32 I, float Dt, bool bNear);
	void Walk(FDHResident& P, float Distance);
	void Mind(int32 I, float Dt);
	EDHCivilClip Pose(int32 I) const;
	void Use(FDHResident& P, EDHCivilClip Clip, float Rate, bool bAnyMoment = true);
	void Choose();
	void Draw(int32 I);
	void Undraw(int32 I);
	void SendTracks(FDHResident& P);
	void Embody(int32 I);
	void Disembody(int32 I);
	int32 InReach() const;
	APlayerController* Player() const;
	void OnHud(AHUD* Hud, UCanvas* Canvas);
	/** Where the view stands while two people talk: right up to the other, as if the player leaned in. */
	bool TalkShot(FVector& At, FRotator& Way, float& Lens) const;
	bool Occupied(int32 Spot) const { return Owner.IsValidIndex(Spot) && Owner[Spot] >= 0; }

	UPROPERTY(Transient) TObjectPtr<UDHCityData> City;
	UPROPERTY(Transient) TObjectPtr<UDHCivilKit> Kit;
	UPROPERTY(Transient) TObjectPtr<AActor> Host;
	/** One for every piece that somebody in the crowd is wearing. */
	UPROPERTY(Transient) TArray<TObjectPtr<UInstancedSkinnedMeshComponent>> Crowds;
	UPROPERTY(Transient) TArray<TObjectPtr<UAnimSequenceTransformProviderDataInstance>> Players;
	UPROPERTY(Transient) TArray<TObjectPtr<ADHCivilian>> Figures;
	TArray<bool> Small;

	TArray<FDHResident> People;
	TArray<int32> Owner;
	TArray<TArray<int32>> Groups;
	TArray<TArray<FLink>> Net;
	TArray<int32> Public, Works, Loads, GuardNodes;
	/** Per spot: 1 on and around a square. */
	TArray<uint8> OnSquare;
	TArray<int32> Drawn, Close;

	TArray<float> Cost;
	TArray<int32> Came, Stamp;
	int32 Search = 0;

	double NextChoice = 0;
	int32 Turn = 0;
	FRandomStream Dice;
	FVector Eye = FVector::ZeroVector;
	bool bAwake = false;
	double SpentMs = 0;
	int32 Speaker = -1;
	double TalkClosed = -10;
	TSharedPtr<SDHTalkCard> Card;
	UPROPERTY(Transient) TObjectPtr<class ACameraActor> TalkView;
	/** Over which shoulder, and for how long already. */
	float TalkSide = 1.f, TalkFor = 0.f;
	bool bVeiled = false;
	/** The soft background of a talk is switched off elsewhere in the game; this is what it goes back to, or -1. */
	int32 SoftBefore = -1;
	void Soften(bool bSoft);
	FDelegateHandle HudHandle;
};
