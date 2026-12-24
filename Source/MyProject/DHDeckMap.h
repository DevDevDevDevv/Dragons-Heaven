// The map of a place with several floors: which rooms she has seen the door of, entered and emptied, which locks still hold, and what leads
// from floor to floor. It knows a place from its plan (Content/DragonsHeaven/Data/airship.json is the first; any other in the same form will
// do), so nobody has to tell it anything but where the place is. While she is in there both the small map and the big sheet show this
// instead of the desert; the drawing is in SDHDeckMap.h. All measures in here are metres of the place itself.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHDeckMap.generated.h"

class USceneComponent;

/** Unknown: not on the map. Seen: there is a door to it. Entered: something is left in it. Done: nothing more to find. */
enum class EDHDeckRoom : uint8 { Unknown, Seen, Entered, Done };
enum class EDHDeckWay : uint8 { Stairs, Lift, Ladder };
/** What a room is for, as far as the map tells rooms apart. */
enum class EDHDeckUse : uint8 { Plain, Machines, Beds, Research, Command, Stores, Medical, Food, Guard, Archive, Arms, Radio, Papers, View, Garden, Roof, Wash, Num };

/** A shape with straight sides, not always four of them, cut into triangles once. */
struct FDHDeckShape
{
	TArray<FVector2D> P;
	TArray<FIntVector> Tris;

	void Set(TArray<FVector2D> Corners);
	void Set(const FBox2D& B) { Set({B.Min, FVector2D(B.Max.X, B.Min.Y), B.Max, FVector2D(B.Min.X, B.Max.Y)}); }
	bool Holds(const FVector2D& At) const;
	/** The same, so much smaller on every side. */
	FDHDeckShape Inside(double By) const;
};

struct FDHDeckRoom
{
	/** A gallery or a catwalk inside of it, on the floor it is nearest to. */
	struct FLevel { double Z = 0.; int32 Deck = 0; TArray<FDHDeckShape> Boxes; TArray<TPair<FVector2D, FVector2D>> Rails; };
	/** A part that goes on up through the floors above it. */
	struct FShaft { FDHDeckShape Shape; double Top = 0.; int32 TopDeck = 0; };

	FName Id;
	FText Name;
	FDHDeckShape Shape;
	FBox2D Box = FBox2D(ForceInit);
	double Z = 0., High = 5.;
	int32 Deck = 0;
	EDHDeckUse Use = EDHDeckUse::Plain;
	/** What one remembers it by. */
	FText Landmark;
	/** Guards look at whoever goes through. */
	bool bCheck = false, bHidden = false;
	TArray<FLevel> Levels;
	TArray<FShaft> Shafts;
	/** Openings in its own floor. */
	TArray<FDHDeckShape> Wells;
	/** Places in the plan's lists of chests and of things. */
	TArray<int32> Chests, Things;
};

struct FDHDeckLock
{
	FName Id;
	/** The room it can be opened from without tools; "above" for a hatch. */
	FName Bolt;
	/** The name of the key, if there is one, and whether it can be picked. */
	FText Key;
	bool bPins = false;
};

/** Something that stands in a room and takes up floor: what makes one room look unlike another. */
struct FDHDeckThing
{
	int32 Deck = 0;
	/** Above that floor: on a gallery. */
	double Up = 0.;
	/** What the room is remembered by. */
	bool bLandmark = false;
	FVector2D At = FVector2D::ZeroVector;
	/** Along its own X and Y, and how high. */
	FVector Size = FVector::OneVector;
	float Yaw = 0.f;
	/** Too thin for a shape: a partition, a railing. */
	bool bLine = false;
};

/** Between two rooms, or between a room and a stair house; then B is none. */
struct FDHDeckDoor
{
	FName A, B;
	FDHDeckLock Lock;
	FVector2D At = FVector2D::ZeroVector;
	/** From the wall of one room to that of the other. */
	FVector2D From = FVector2D::ZeroVector, To = FVector2D::ZeroVector;
	/** One goes through it along X. */
	bool bAlongX = true;
	/** Nothing to be seen of it until she has been on both sides. */
	bool bHidden = false;
	double Width = 1.8;
	int32 Deck = 0;
};

struct FDHDeckLink
{
	EDHDeckWay Kind = EDHDeckWay::Stairs;
	/** Stairs: the whole house. */
	FBox2D Box = FBox2D(ForceInit);
	FVector2D At = FVector2D::ZeroVector;
	TArray<int32> Decks;
	TArray<FName> Rooms;
	/** Of its hatch, for a ladder. */
	FDHDeckLock Lock;
	/** Open stairs inside a room, from here to there. */
	bool bFlight = false;
	FVector2D To = FVector2D::ZeroVector;
	double Width = 1.8;
};

struct FDHDeckVent
{
	struct FMouth { FVector2D At = FVector2D::ZeroVector; int32 Deck = 0; };
	FName Id;
	TArray<FVector2D> Points;
	TArray<FIntPoint> Lines;
	TArray<FMouth> Mouths;
	int32 Deck = 0;
};

struct FDHDeckChest
{
	FName Id;
	FVector2D At = FVector2D::ZeroVector;
	int32 Room = INDEX_NONE, Deck = 0;
};

/** One floor as a whole: the plate all its rooms lie on. */
struct FDHDeck
{
	FText Name;
	double Z = 0.;
	/** A piece of the plate, or of the line round it from A to B, with the rooms it belongs to. */
	struct FPiece { FVector2D A = FVector2D::ZeroVector, B = FVector2D::ZeroVector; TArray<int32> Rooms, Links; };
	/** Boxes from A to B that cover the plate without lying over each other; the lines round it. */
	TArray<FPiece> Fill, Edge;
	TArray<int32> Rooms;
	/** Halls from further below that are open up to here: the room, and which of its shafts. */
	TArray<FIntPoint> Voids;
};

/** What the map says about a place besides its plan: Content/DragonsHeaven/Data/deckmaps.json. */
USTRUCT()
struct FDHDeckAim
{
	GENERATED_BODY()

	/** While the story is in this state the way leads to this room. */
	UPROPERTY() FName State;
	UPROPERTY() FName Room;
	/** She has been told where it is. Otherwise it is marked only once she has found it. */
	UPROPERTY() bool Told = false;
	/** The way there is drawn, as far as she knows it. */
	UPROPERTY() bool Way = false;
};

USTRUCT()
struct FDHDeckPlace
{
	GENERATED_BODY()

	UPROPERTY() FName Id;
	UPROPERTY() FText Name;
	/** The button for all floors at once. */
	UPROPERTY() FText Whole;
	/** The story that is played there. */
	UPROPERTY() FName Story;
	UPROPERTY() TArray<FDHDeckAim> Aims;
};

USTRUCT()
struct FDHDeckPlaces
{
	GENERATED_BODY()

	UPROPERTY() TArray<FDHDeckPlace> Places;
};

struct FDHDeckPlan
{
	TArray<FDHDeck> Decks;
	TArray<FDHDeckRoom> Rooms;
	TArray<FDHDeckDoor> Doors;
	TArray<FDHDeckLink> Links;
	TArray<FDHDeckVent> Vents;
	TArray<FDHDeckChest> Chests;
	TArray<FDHDeckThing> Things;
	FBox2D Bounds = FBox2D(ForceInit);

	static TSharedPtr<const FDHDeckPlan> Read(FName Id);
	int32 Find(FName Room) const { return Rooms.IndexOfByPredicate([Room](const FDHDeckRoom& R) { return R.Id == Room; }); }
	int32 DeckAt(double Z) const;
	int32 RoomAt(const FVector& At) const;
};

UCLASS()
class MYPROJECT_API UDHDeckMap : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static UDHDeckMap* Get(const UObject* Context);
	virtual void Tick(float DeltaSeconds) override;
	virtual bool IsTickable() const override { return Plan.IsValid(); }
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHDeckMap, STATGROUP_Tickables); }

	/** There is such a place now. Id: its plan in Content/DragonsHeaven/Data, without ".json". Root: what it moves with; the plan's zero is there. */
	UFUNCTION(BlueprintCallable, Category = "DH|Map") void Begin(FName Id, USceneComponent* InRoot);
	/** It is gone. What she knows of it stays known. */
	UFUNCTION(BlueprintCallable, Category = "DH|Map") void End();
	/** She has a plan of this floor: its rooms are drawn with their names although she has not been there. */
	UFUNCTION(BlueprintCallable, Category = "DH|Map") void Reveal(int32 Deck);
	/** Everything unknown again. Only for a mission that starts from its very beginning; may be called before Begin. */
	UFUNCTION(BlueprintCallable, Category = "DH|Map") void Forget(FName Id = NAME_None);

	/** She is in there on her own feet: this map takes the place of the other. */
	UFUNCTION(BlueprintPure, Category = "DH|Map") bool IsOn() const { return bOn && Plan.IsValid(); }
	const FDHDeckPlan& Get() const { return *Plan; }
	FText GetName() const { return Place.Name; }
	FText GetWhole() const { return Place.Whole; }
	/** Where she is; Z is the floor under her. */
	const FVector& Me() const { return At; }
	float MyYaw() const { return Yaw; }
	int32 MyDeck() const { return Deck; }
	/** INDEX_NONE between two rooms, on stairs and in shafts. */
	int32 MyRoom() const { return Room; }
	FText Where() const;

	EDHDeckRoom State(int32 InRoom) const { return States.IsValidIndex(InRoom) ? States[InRoom] : EDHDeckRoom::Unknown; }
	/** Its name may be read: she was in there, or has a plan of the floor. */
	bool IsNamed(int32 InRoom) const { return State(InRoom) >= EDHDeckRoom::Entered || Named.Contains(InRoom); }
	bool Knows(const FDHDeckDoor& D) const;
	bool Knows(const FDHDeckLink& L) const;
	bool Knows(const FDHDeckVent& V) const { return Seen(V.Id); }
	bool IsShut(const FDHDeckLock& L) const;
	/** It is shut, but she has been where it can be opened from. */
	bool CanOpen(const FDHDeckLock& L) const;
	/** What there is to say about the locked doors of a room; empty without any. */
	FText LocksOf(int32 InRoom) const;
	/** Whether she knows this piece of a floor: one of its rooms or stairs is on the map. */
	bool Knows(const FDHDeck::FPiece& P) const;
	bool IsLeft(int32 Chest) const { return Left.IsValidIndex(Chest) && Left[Chest]; }
	int32 LeftIn(int32 InRoom) const;
	/** Something of this floor is on the map. */
	bool IsFound(int32 InDeck) const { return Found.IsValidIndex(InDeck) && Found[InDeck]; }
	/** 0 to 1: how many of its rooms she has been in. */
	float Share(int32 InDeck) const;
	/** Where the mission wants her: INDEX_NONE while there is nothing, or while she has not found it yet. */
	int32 GetGoal() const { return Goal; }
	FText GetGoalLine() const { return GoalLine; }
	/** The way there through rooms she knows: point after point, X and Y in metres, Z the number of the floor. Empty unless the mission wants it drawn. */
	const TArray<FVector>& GetWay() const { return Way; }

	/** For tests: as if she stood there in that place, metres. None ends it. */
	UFUNCTION(BlueprintCallable, Category = "DH|Map") void TestAt(FName Id, FVector Metres, float InYaw);
	/** For tests: as if she had been in this room, or crawled through this net. */
	UFUNCTION(BlueprintCallable, Category = "DH|Map") void TestSeen(FName What);
	/** For tests: as if the story were in this state. */
	UFUNCTION(BlueprintCallable, Category = "DH|Map") void TestStory(FName State) { TestState = State; NextRenew = 0.f; }
	UFUNCTION(BlueprintPure, Category = "DH|Map") FString Report() const;
	/** What painting the small map takes, milliseconds, smoothed. */
	mutable float Cost = 0.f;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }

private:
	bool Seen(FName What) const;
	void See(FName What);
	void Renew();
	void Aim();
	void FindWay();
	TSharedPtr<const FDHDeckPlan> Plan;
	FName PlanId;
	FDHDeckPlace Place;
	FText GoalLine;
	TArray<FVector> Way;
	TWeakObjectPtr<USceneComponent> Root;
	TArray<EDHDeckRoom> States;
	TArray<bool> Left, Found;
	TSet<int32> Named;
	FVector At = FVector::ZeroVector;
	float Yaw = 0.f, NextRenew = 0.f;
	int32 Deck = 0, Room = INDEX_NONE, Goal = INDEX_NONE;
	bool bOn = false, bTest = false;
	/** For tests: the state of a story that is not being played. */
	FName TestState;
};
