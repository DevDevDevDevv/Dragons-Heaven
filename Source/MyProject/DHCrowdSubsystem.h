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
class ADHTram;
class UDHTramLine;
class UInstancedSkinnedMeshComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(FDHTalkEvent, int32, Person, EDHTalkTopic, Topic, FText, Line);

/** One resident. */
struct FDHResident
{
	FDHCivilLook Look;
	EDHCivilJob Job = EDHCivilJob::Citizen;
	/** What they are called instead of their trade: somebody the player has to find. */
	FText Title;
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

	enum class EState : uint8 { Stay, Walk, Flee, Speak, Ride, Home };
	EState State = EState::Stay;
	/** From when until when they are out and about, on the clock; the same twice: always. Whoever is at home is nowhere to be seen. */
	float Comes = 0, Goes = 0;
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
	/** On the tram, or on the way in or out: what they are at; which train, which place there or on the platform, and which stop. */
	enum class ERide : uint8 { None, Climb, Wait, Board, Aboard, Alight };
	ERide Ride = ERide::None;
	int32 Train = -1, Place = -1, Stop = -1;
	/** The way ahead and where they are on it: in a carriage's own measures while bInCar, otherwise in the world. Leaves: the point at which it goes through the door. */
	TArray<FVector> Path;
	int32 Step = 0, Leaves = -1;
	FVector Where = FVector::ZeroVector;
	float Local = 0, WantLocal = 0, Delay = 0, Patience = 0;
	bool bInCar = false, bSits = false, bMoved = false;
	/** What has been said to the player, one bit a line. */
	TSet<int32> Said;
	/** What the player has asked them, in order; and how often they have spoken with each other. */
	TArray<FName> Asked;
	int32 Met = 0;
	/** The face: how far the mouth is open and its shape, the lids, the smile, the brows, each easing after what is wanted. */
	float Open = 0, Round = 0, Smile = 0, Frown = 0;
	double Blink = 0;
	/** 0, or until when they go on talking to whoever is beside them. */
	double Chat = 0;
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
	/** Seats are shared with the player: whether somebody has this one, and the one the player has now (-1: none). */
	UFUNCTION(BlueprintPure, Category = "Crowd") bool IsSpotTaken(int32 Spot) const { return Occupied(Spot); }
	void KeepSpot(int32 Spot) { Kept = Spot; }
	/** The same for the seats of the tram: Place counts through the carriages, as in ADHTram::Seats. Nobody: no train. */
	bool IsTramSeatTaken(const ADHTram* Train, int32 Place) const;
	void KeepTramSeat(const ADHTram* Train, int32 Place);
	/** For tests: the answers are there to be picked. */
	UFUNCTION(BlueprintPure, Category = "DH|Crowd") bool IsWaitingForAnswer() const;
	/** What this person says about a topic; not the same thing twice until they run out. */
	FText Say(int32 Person, EDHTalkTopic Topic, FName Ask = NAME_None);
	/** What the player can say to this person now, the best fitting first: indices into the kit's Asks. */
	void Choices(int32 Person, TArray<int32>& Out, int32 Most = 4) const;
	/** The player says it, and is answered. */
	FText Answer(int32 Person, int32 Ask);
	/** The one speaking to the player forms the words with their mouth: how wide it opens (0 to 1), and whether towards ee (-1) or oo (1). */
	void Mouth(float Open, float Round) { MouthOpen = Open; MouthRound = Round; }
	/** Raised with every line, for quests and other stories to listen to. */
	UPROPERTY(BlueprintAssignable, Category = "DH|Crowd") FDHTalkEvent OnTalk;

	/** For tests: how many there are, are shown, and what the crowd's own thinking costs. */
	UFUNCTION(BlueprintCallable, Category = "DH|Crowd") FString Report() const;
	UFUNCTION(BlueprintCallable, Category = "DH|Crowd") void SetCounts(int32 Near, int32 Far);
	/** For tests: opens the talk with whoever is nearest. Returns who it is. */
	UFUNCTION(BlueprintCallable, Category = "DH|Crowd") FString TalkToNearest();
	UFUNCTION(BlueprintCallable, Category = "DH|Crowd") FString Ask(EDHTalkTopic Topic);
	/** The questions on the card now; and picking one by its number, from 1. */
	UFUNCTION(BlueprintCallable, Category = "DH|Crowd") TArray<FString> Offers() const;
	/** For tests: who somebody is and what they could be asked now. */
	UFUNCTION(BlueprintCallable, Category = "DH|Crowd") TArray<FString> OffersOf(int32 Person) const;

	const TArray<FDHResident>& GetPeople() const { return People; }
	const UDHCityData* GetCity() const { return City; }
	/** Who would answer if the player spoke now; -1: nobody. */
	int32 GetInReach() const { return bAwake && Speaker < 0 ? InReach() : -1; }
	const UDHCivilKit* GetKit() const { return Kit; }
	/** The head engineer behind the desk of the House of Design, who opens research; -1: there is none in this city. */
	int32 GetEngineer() const { return Engineer; }
	static FText Trade(const FDHResident& P);
	/** For tests: the trains and who is on them. */
	UFUNCTION(BlueprintCallable, Category = "DH|Crowd") FString ReportRiders() const;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	double LastNoise = -10.;
	float LastRadius = 0.f;
	struct FLink { int32 To = 0, Edge = 0; float Length = 0; };

	void Populate();
	/** The engineers know the player already. */
	bool Researches() const;
	int32 AddPerson(EDHCivilJob Job, int32 Spot, int32 Seed);
	bool FindWay(int32 From, int32 To, TArray<int32>& Out);
	void Lay(FDHResident& P, const TArray<int32>& Nodes, const FDHCitySpot* End);
	void Decide(int32 I);
	void Settle(int32 I);
	/** The hours of the day: who should be about now, who goes home and who comes out again. Nobody does either before the player's eyes. */
	bool IsAbout(const FDHResident& P) const;
	bool Unseen(int32 I) const { return I != Speaker && People[I].Figure < 0 && !People[I].bDrawn; }
	bool Retire(int32 I);
	void Return(int32 I, bool bNow);
	void KeepHours();
	float Hour = 9.f, LastHour = -1.f;
	void Flee(int32 I, const FVector& From);
	void Live(int32 I, float Dt, bool bNear);
	void Walk(FDHResident& P, float Distance);
	void Mind(int32 I, float Dt);
	EDHCivilClip Pose(int32 I) const;
	void Use(FDHResident& P, EDHCivilClip Clip, float Rate, bool bAnyMoment = true);
	void Choose();
	void Draw(int32 I);
	/** bOverlap: whoever is shown in another way from now on stays as they were for a few frames, until the new picture is surely there. */
	void Undraw(int32 I, bool bOverlap = false);
	void SendTracks(FDHResident& P);
	/** False: no figure is free. */
	bool Embody(int32 I);
	void Disembody(int32 I, bool bOverlap = false);
	/** Puts a figure where its person is, in the pose they are in. */
	void Place(FDHResident& P, ADHCivilian& F);
	/** Ends the overlaps whose time is up, or all of them. */
	void ChangeOver(bool bAll);
	int32 InReach() const;
	APlayerController* Player() const;
	void OnHud(AHUD* Hud, UCanvas* Canvas);
	/** Where the view stands while two people talk: right up to the other, as if the player leaned in. */
	bool TalkShot(FVector& At, FRotator& Way, float& Lens) const;
	bool Occupied(int32 Spot) const { return (Spot >= 0 && Spot == Kept) || (Owner.IsValidIndex(Spot) && Owner[Spot] >= 0); }

	// the passengers of the tram: DHCrowdRide.cpp
	void RideAll(float Dt);
	void RideOn(int32 I, float Dt);
	void SeedRiders();
	void Release(int32 I);
	bool Climb(int32 I, int32 Stop);
	void TakePlace(int32 I);
	bool Enter(int32 I, int32 TrainIndex, float Delay);
	void Leave(int32 I, float Delay);
	int32 PlatformPlace(int32 Stop);
	ADHTram* TrainOf(const FDHResident& P) const;
	UPROPERTY(Transient) TObjectPtr<UDHTramLine> Line;
	TArray<int32> Riders, Boards, Served;
	/** Who has which place, for every platform and every train. */
	TArray<TArray<int32>> Waiting, Seated;
	double NextRider = 0;
	int32 CallRider = 0;

	UPROPERTY(Transient) TObjectPtr<UDHCityData> City;
	UPROPERTY(Transient) TObjectPtr<UDHCivilKit> Kit;
	UPROPERTY(Transient) TObjectPtr<AActor> Host;
	/** One for every piece that somebody in the crowd is wearing. */
	UPROPERTY(Transient) TArray<TObjectPtr<UInstancedSkinnedMeshComponent>> Crowds;
	UPROPERTY(Transient) TArray<TObjectPtr<UAnimSequenceTransformProviderDataInstance>> Players;
	UPROPERTY(Transient) TArray<TObjectPtr<ADHCivilian>> Figures;
	TArray<bool> Small;
	/** An instance and a figure that somebody is just changing from, and for how many frames more they are seen. */
	struct FLeaving { int32 Person = -1, Crowd = -1, Track = -1, Left = 0; FPrimitiveInstanceId Id; };
	struct FParting { int32 Person = -1, Figure = -1, Left = 0; };
	TArray<FLeaving> Leaving;
	TArray<FParting> Parting;

	TArray<FDHResident> People;
	TArray<int32> Owner;
	int32 Kept = -1, KeptTrain = -1, KeptPlace = -1;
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
	int32 Engineer = -1;
	int32 Speaker = -1;
	float MouthOpen = 0.f, MouthRound = 0.f;
	bool Suits(const FDHTalkWho& Who, const FDHResident& P, float& Fits) const;
	/** Lids, mouth and brows of someone near enough to be looked in the face. */
	void Face(int32 I, float Dt);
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
