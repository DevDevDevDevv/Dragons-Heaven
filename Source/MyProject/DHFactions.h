// Who else is out there, and how they appear. Factions, the kinds of people they have, the groups those go about in, and the camps they
// build all stand in Content/DragonsHeaven/Data/factions.json. A group that has been set down somewhere is a force: a few numbers while
// the player is far away, people and machines while the player is near, and it remembers who has fallen.

#pragma once

#include "CoreMinimal.h"
#include "DHCombatTypes.h"
#include "DHFighterBrain.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHFactions.generated.h"

class ACharacter;
class ADHFighter;
class APawn;
class USkeletalMesh;

USTRUCT()
struct FDHFactionDef
{
	GENERATED_BODY()

	UPROPERTY() FName Id;
	/** 0 is the player's side; whoever has another number is an enemy of all the rest. */
	UPROPERTY() uint8 Team = 1;
	UPROPERTY() FText Name;
	UPROPERTY() FText Text;
};

/** One kind of person. */
USTRUCT()
struct FDHUnitDef
{
	GENERATED_BODY()

	UPROPERTY() FName Id;
	UPROPERTY() FName Faction;
	UPROPERTY() FText Name;
	/** The folder and the mesh under Characters, and what is carried, by their folders under Weapons. */
	/** Name of the body, or several with commas between them: the faces of this kind. */
	UPROPERTY() FString Body;
	UPROPERTY() TArray<FString> Weapons;
	UPROPERTY() float Health = 80.f;
	UPROPERTY() float Poise = 1.f;
	UPROPERTY() float Sight = 3500.f;
	UPROPERTY() float Chase = 6000.f;
	UPROPERTY() float Run = 470.f;
	UPROPERTY() float Courage = 0.25f;
	UPROPERTY() float Patience = 2.2f;
	UPROPERTY() float Guard = 0.4f;
	UPROPERTY() float Dodge = 0.2f;
	UPROPERTY() float Heavy = 0.28f;
	UPROPERTY() int32 Together = 2;
	/** Its share of what its gun does in the player's hand. */
	UPROPERTY() float Damage = 1.f;
	UPROPERTY() FDHShooting Shooting;
	/** How it fights by hand and with a gun, how well it has learned to stand and how much that takes, and what a blow on it meets. */
	UPROPERTY() EDHManner Style = EDHManner::Plain;
	UPROPERTY() EDHRole Role = EDHRole::Rifle;
	UPROPERTY() EDHRank Rank = EDHRank::Infantry;
	UPROPERTY() float Balance = 0.f;
	UPROPERTY() EDHShell Wear = EDHShell::Cloth;
	UPROPERTY() int32 Marks = 5;
	UPROPERTY() int32 Xp = 15;
	/** Carries papers. */
	UPROPERTY() bool bOrders = false;
};

/** So many of these in a group. */
USTRUCT()
struct FDHGroupLine
{
	GENERATED_BODY()

	UPROPERTY() FName Id;
	UPROPERTY() int32 Least = 1;
	UPROPERTY() int32 Most = 1;
	/** For machines: who is seen in an open saddle, and the share of the usual armour. */
	UPROPERTY() FName Crew;
	UPROPERTY() float Health = 1.f;
};

USTRUCT()
struct FDHGroupDef
{
	GENERATED_BODY()

	UPROPERTY() FName Id;
	UPROPERTY() FName Faction;
	UPROPERTY() int32 Level = 1;
	/** How they go: Loose, or File in two rows. */
	UPROPERTY() FName Shape;
	UPROPERTY() TArray<FDHGroupLine> Units;
	UPROPERTY() TArray<FDHGroupLine> Machines;
};

/** A place in a camp, metres from its middle. */
struct FDHPost
{
	FVector At = FVector::ZeroVector;
	float Yaw = 0.f, Beat = 0.f;
};

struct FDHPiece
{
	FString Mesh;
	FVector2D At = FVector2D::ZeroVector;
	float Yaw = 0.f;
};

/** Something they have put up, and who is in it. The lists of places are read by hand: they are rows of numbers in the file. */
USTRUCT()
struct FDHCampDef
{
	GENERATED_BODY()

	UPROPERTY() FName Id;
	UPROPERTY() FName Faction;
	UPROPERTY() FText Name;
	UPROPERTY() int32 Level = 1;
	/** Metres. */
	UPROPERTY() float Radius = 20.f;
	UPROPERTY() TArray<FName> Groups;
	/** Machines standing in the camp, and the one that keeps watch before it. */
	UPROPERTY() FName Parked;
	UPROPERTY() FName Boss;
	UPROPERTY() TMap<FName, int32> Loot;
	UPROPERTY() int32 Marks = 0;
	UPROPERTY() int32 Xp = 0;

	TArray<FDHPiece> Pieces;
	TArray<FDHPost> Posts, High, Parks, BossAt;
};

/** A piece of the city that belongs to a gang. */
USTRUCT()
struct FDHHoldDef
{
	GENERATED_BODY()

	UPROPERTY() FName Id;
	UPROPERTY() FText Name;
	UPROPERTY() FText Gang;
	/** 2 a street or a house, 3 a square and everything on it. */
	UPROPERTY() int32 Tier = 2;
	UPROPERTY() FName Group;
	UPROPERTY() float Radius = 16.f;
	UPROPERTY() TMap<FName, int32> Loot;
	UPROPERTY() int32 Marks = 0;
	UPROPERTY() int32 Xp = 0;

	/** Metres from the middle of the city. */
	FVector2D At = FVector2D::ZeroVector;
	TArray<FDHPiece> Pieces;
};

/** How much of it there is. Distances in metres from the middle of the city, times in seconds. */
USTRUCT()
struct FDHWildDef
{
	GENERATED_BODY()

	UPROPERTY() int32 Nests = 4;
	UPROPERTY() int32 Camps = 3;
	UPROPERTY() int32 Strongholds = 1;
	UPROPERTY() int32 Posts = 2;
	UPROPERTY() int32 Depots = 1;
	UPROPERTY() float Near = 950.f;
	UPROPERTY() float Far = 2500.f;
	UPROPERTY() float Apart = 400.f;
	UPROPERTY() float EmpireNear = 1600.f;
	/** Days after which everybody has moved on. */
	UPROPERTY() int32 Days = 3;
	/** Who hangs about in the streets, who rides in the desert near the city and further out, and how long until the next are met. */
	UPROPERTY() TArray<FName> Street;
	FVector2D StreetWait = FVector2D(70, 170);
	UPROPERTY() TArray<FName> Wild;
	UPROPERTY() TArray<FName> WildFar;
	FVector2D WildWait = FVector2D(110, 260);
	/** Bands that ride about the desert all the time, seen from far off by their dust: how many of the raiders and of the army, how many machines
	 * in one, and how fast they go, m/s. */
	UPROPERTY() int32 Convoys = 3;
	UPROPERTY() int32 ArmyConvoys = 1;
	UPROPERTY() int32 ConvoyLeast = 3;
	UPROPERTY() int32 ConvoyMost = 7;
	UPROPERTY() float ConvoySlow = 19.f;
	UPROPERTY() float ConvoyFast = 31.f;
	/** Seconds until another takes the place of one that has been beaten. */
	UPROPERTY() float ConvoyAgain = 420.f;
};

USTRUCT()
struct MYPROJECT_API FDHFactionBook
{
	GENERATED_BODY()

	UPROPERTY() TArray<FDHFactionDef> Factions;
	UPROPERTY() TArray<FDHUnitDef> Units;
	UPROPERTY() TArray<FDHGroupDef> Groups;
	UPROPERTY() TArray<FDHCampDef> Camps;
	UPROPERTY() TArray<FDHHoldDef> Holds;
	UPROPERTY() FDHWildDef World;

	static const FDHFactionBook& Get();
	const FDHFactionDef* Faction(FName Id) const { return Factions.FindByPredicate([Id](const FDHFactionDef& D) { return D.Id == Id; }); }
	const FDHUnitDef* Unit(FName Id) const { return Units.FindByPredicate([Id](const FDHUnitDef& D) { return D.Id == Id; }); }
	const FDHGroupDef* Group(FName Id) const { return Groups.FindByPredicate([Id](const FDHGroupDef& D) { return D.Id == Id; }); }
	const FDHCampDef* Camp(FName Id) const { return Camps.FindByPredicate([Id](const FDHCampDef& D) { return D.Id == Id; }); }
	const FDHHoldDef* Hold(FName Id) const { return Holds.FindByPredicate([Id](const FDHHoldDef& D) { return D.Id == Id; }); }
};

/** Where a group is wanted, and what for. */
struct FDHForceOrder
{
	FVector At = FVector::ZeroVector;
	float Yaw = 0.f;
	/** Places of their own, world cm; whoever is left over stands about near At. */
	TArray<FDHPost> Posts;
	/** They walk round these instead. */
	TArray<FVector> Route;
	/** How far off the player may be when they come to life, cm. */
	float Range = 21000.f;
	/** Everybody strolls this far, cm, unless their post says otherwise. */
	float Beat = 0.f;
	float Leash = 5000.f;
	/** Heights are the streets' and not the roofs'. */
	bool bCity = false;
	/** They know where the player is from the start and come. */
	bool bHunts = false;
	FRandomStream Dice = FRandomStream(1);
};

struct FDHForceMember
{
	FName Id, Crew;
	bool bMachine = false, bDead = false, bOut = false, bAngry = false;
	float Health = 1.f, Yaw = 0.f, Beat = 0.f;
	FVector At = FVector::ZeroVector;
	FVector2D Station = FVector2D::ZeroVector;
	TWeakObjectPtr<APawn> Live;
};

struct FDHForce
{
	int32 Id = 0;
	FName Group, Faction;
	FDHForceOrder Order;
	TArray<FDHForceMember> Members;
	bool bAwake = false, bCleared = false, bDone = false;
	int32 Left() const { int32 N = 0; for (const FDHForceMember& M : Members) { N += M.bDead ? 0 : 1; } return N; }
	/** Somebody of theirs has seen an enemy. */
	bool IsAlert() const;
};

UCLASS()
class MYPROJECT_API UDHForceSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHForceSubsystem, STATGROUP_Tickables); }
	static UDHForceSubsystem* Get(const UObject* Context);

	/** Sets a group down. 0 when there is no such group. */
	int32 Place(FName Group, const FDHForceOrder& Order);
	/** The same with a list of who it is, each at a place of its own; awake at once and as long as whoever called keeps them. */
	int32 PlaceThese(FName Faction, const TArray<FDHForceMember>& Members, const FVector& At);
	FDHForce* Edit(int32 Id) { return Forces.FindByPredicate([Id](const FDHForce& F) { return F.Id == Id; }); }
	/** Takes it away; those the player can see go when they are out of sight. */
	void Dismiss(int32 Id, bool bNow = false);
	const FDHForce* Find(int32 Id) const { return Forces.FindByPredicate([Id](const FDHForce& F) { return F.Id == Id; }); }
	int32 Left(int32 Id) const { const FDHForce* F = Find(Id); return F ? F->Left() : 0; }
	/** Where those who are left are, on average. */
	FVector Middle(int32 Id) const;
	const TArray<FDHForce>& All() const { return Forces; }
	/** The last of them has fallen. */
	DECLARE_MULTICAST_DELEGATE_OneParam(FForce, int32);
	FForce OnCleared;

	/** One person of a kind, at once. Who: a number of his own, by which he has always the same one of the faces of his kind. */
	UFUNCTION(BlueprintCallable, Category = "DH|Factions") ADHFighter* Spawn(FName Unit, const FVector& Feet, float Yaw, int32 Who = 0);
	/** One machine with somebody in it. */
	APawn* SpawnMachine(FName Machine, FName Crew, uint8 Team, const FVector& Ground, float Yaw, float Health);
	static UClass* MachineClass(FName Id);
	/** Whose skeleton and clips everybody has, and the body a kind of person wears. */
	static const ACharacter* ModelOf(const UWorld* W);
	static USkeletalMesh* BodyOf(const FDHUnitDef& U, int32 Who = 0);

	/** For tests: sets a group down before the player, this many metres off, and says what there is. */
	UFUNCTION(BlueprintCallable, Category = "DH|Factions") int32 Test(FName Group, float Away = 30.f, bool bHunts = false);
	UFUNCTION(BlueprintCallable, Category = "DH|Factions") FString Report() const;
	UFUNCTION(BlueprintCallable, Category = "DH|Factions") void Clear();
	/** The most people of all groups together that are awake at once. */
	int32 MostPeople = 30;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }

private:
	bool Wake(FDHForce& F, FDHForceMember& M);
	void Sleep(FDHForceMember& M);
	void Lead(FDHForce& F);
	void Felled(AActor* Victim, AActor* Causer, AController* By);
	bool Feet(const FDHForce& F, const FVector& At, FVector& Out) const;

	TArray<FDHForce> Forces;
	int32 Next = 1;
	float SinceTurn = 0.f;
	FDelegateHandle FelledHandle;
};
