// The plan of the Imperial airship and of its station, as ArtCollection/Tools/dh_ship/plan.py has written it: rooms, doors, stairs, vents,
// places where people work, who works there, and the ground they can walk on. Everybody who wants to know where something is on board asks
// here. Points are in the measures of the ship (X ahead, Y to starboard, Z up, its keel at 0) or of the station (X east, Y south, the middle
// of its plate at 0), in cm; the file has metres.

#pragma once

#include "CoreMinimal.h"

struct FDHShipRoom
{
	FName Id, Zone, Use;
	FString Name;
	/** The clear space, from the floor to the ceiling. */
	FBox Box = FBox(ForceInit);
	/** Where it goes on above that: the nose of the ship, the hall of the engines. */
	TArray<FBox> Up;
	/** Its true shape seen from above, for some have a corner cut off or a piece left out. */
	TArray<FVector2D> Outline;
	/** Heights of its galleries. */
	TArray<double> Levels;
	float Light = 1.f;
	bool bOptional = false;

	bool Holds(const FVector& Local, double Slack = 0.) const;
};

struct FDHShipZone
{
	FName Id;
	FString Name;
	TArray<FName> Beside;
};

struct FDHShipLock
{
	/** None: it cannot be locked. */
	FName Id;
	/** 0: it cannot be picked. */
	int32 Pins = 0;
	/** The key that opens it at once, if there is one. */
	FName Key;
	/** It is bolted, and the bolt is on the side of this room; "above" on a ladder that is let down. */
	FName Bolt;
};

/** A key to be found on board. */
struct FDHShipKey
{
	FName Id, Room;
	FString Name;
	FVector At = FVector::ZeroVector;
	TArray<FName> Opens;
};

struct FDHShipCheck { FName Room; FString Name; };


/** A way through a wall; From and To are the middles of its threshold on both sides. */
struct FDHShipDoor
{
	FName Id, A, B, Kind;
	FVector From = FVector::ZeroVector, To = FVector::ZeroVector;
	/** One goes through it along X. */
	bool bAlongX = true;
	/** Of a stair house: open unless there is a lock in it. */
	bool bStair = false;
	float Width = 180.f, Height = 260.f;
	FDHShipLock Lock;
};

/** A stair house between the decks, or open steps from the floor of a room to its gallery. */
struct FDHShipStair
{
	struct FEnd { FName Room; FVector In = FVector::ZeroVector; double Along = 0.; };
	FName Id;
	FBox Box = FBox(ForceInit);
	TArray<FEnd> Ends;
	/** From the lowest door up all its flights, and how far it is to each point. */
	TArray<FVector> Line;
	TArray<double> Far;
	/** Steps in a room: there is floor under them and beside them. */
	bool bOpen = false;
};

struct FDHShipLift
{
	FName Id;
	FString Name;
	FVector2D At = FVector2D::ZeroVector, Size = FVector2D::ZeroVector;
	TArray<double> Floors;
	TArray<FName> Rooms;
	float Speed = 160.f;
};

struct FDHShipLadder
{
	FName Id, A, B;
	FVector Low = FVector::ZeroVector, High = FVector::ZeroVector;
	float Yaw = 0.f;
	/** Galleries on the way where one can step off, as heights in the ship. */
	TArray<double> Stops;
	FDHShipLock Lock;
};

struct FDHShipVent
{
	struct FOpening { int32 Point = 0; FName Room; FVector2D Out = FVector2D::ZeroVector; FVector Wall = FVector::ZeroVector, Floor = FVector::ZeroVector; bool bBolted = false; };
	FName Id;
	TArray<FVector> Points;
	TArray<FIntPoint> Lines;
	TArray<FOpening> Openings;
};

struct FDHShipChest
{
	FName Id, Table, Paper, Room;
	FVector At = FVector::ZeroVector;
	float Yaw = 0.f;
	/** In one of the station's houses, in its measures. */
	bool bStation = false;
};

/** A way into the ship while it stands at its dock. */
struct FDHShipWayIn
{
	FName Id, Room, Kind;
	FString Name;
	FVector At = FVector::ZeroVector, Out = FVector::ZeroVector;
	float Width = 0.f, Height = 0.f;
};

/** Somewhere to be, and what is done there: Guard, Look, Talk, Work, Write, Order, Carry, Crank, Eat, Sit, Sleep, Drill, Spar, Hide. */
struct FDHShipPlace
{
	FName Id, Room, Duty;
	FVector At = FVector::ZeroVector;
	float Yaw = 0.f;
};

struct FDHCrewStop
{
	int32 Place = INDEX_NONE;
	FName Duty;
	FVector2D Seconds = FVector2D(10, 20);
	/** From here to the next stop, without the two ends. */
	TArray<FVector> Way;
};

/** One of the people who live there: where he goes, one place after the other and then from the beginning. */
struct FDHCrewMan
{
	FName Id, Unit, Zone;
	/** He walks beside this one instead, so far ahead of him and to his right. */
	FName With;
	FVector2D Side = FVector2D::ZeroVector;
	TArray<FDHCrewStop> Tour;
};

struct FDHSearchlight { FName Id, Zone; FVector At = FVector::ZeroVector; TArray<FVector2D> Path; float Seconds = 25.f, Radius = 600.f; };
struct FDHWatchCamera { FName Id, Zone; FVector At = FVector::ZeroVector; float Yaw = 0.f, Arc = 70.f, Seconds = 12.f, Range = 2500.f; };
/** A lever at the station that somebody can pull: what it does is the matter of UDHStationWatch. */
struct FDHStationSwitch { FName Id; FString Name; FVector At = FVector::ZeroVector; float Yaw = 0.f; };
struct FDHStationWay { FName Id, Way; FString Name; TArray<FVector2D> Walk; };
struct FDHShipLine { FName Who, Cue; FText Text; float Seconds = 3.f; };

/** One box of something solid. Kind: a name out of DHShipSolid. */
struct FDHShipBox
{
	FVector At = FVector::ZeroVector, Size = FVector::OneVector;
	float Pitch = 0.f, Yaw = 0.f;
	uint8 Kind = 0;
	/** One walks through it. */
	bool bThin = false;
	/** The room, passage (pass.*), stair house (stair.*) or vent (vent.*) it is a part of. */
	FName Of;
};

/** Ground to walk on, floor by floor, and the stairs that join the floors. */
class MYPROJECT_API FDHWalk
{
public:
	/** The way from one point to another round whatever stands about; the last point is To. False when there is none. */
	bool Way(const FVector& From, const FVector& To, TArray<FVector>& Out) const;
	bool CanStand(const FVector& At) const;
	/** Whether one can go straight there on one floor. */
	bool IsStraight(const FVector& From, const FVector& To) const;
	/** The nearest point of ground, not further off than Reach. */
	bool Nearest(const FVector& At, FVector& Out, float Reach = 250.f) const;
	static double Length(const FVector& From, const TArray<FVector>& Way);

private:
	friend struct FDHShipPlan;
	struct FFloor { double Z = 0.; TArray<uint8> Bits; TArray<uint16> Isle; };
	struct FNode { int32 Floor = INDEX_NONE; int32 Isle = 0; bool operator==(const FNode& O) const { return Floor == O.Floor && Isle == O.Isle; } };

	bool Open(int32 F, int32 I, int32 J) const { return I >= 0 && J >= 0 && I < NX && J < NY && (Floors[F].Bits[(J * NX + I) >> 3] >> ((J * NX + I) & 7) & 1); }
	bool Snap(int32 F, const FVector& At, FIntPoint& Out, int32 Reach) const;
	FVector Middle(int32 F, FIntPoint C) const { return FVector(X0 + (C.X + 0.5) * Cell, Y0 + (C.Y + 0.5) * Cell, Floors[F].Z); }
	int32 FloorAt(double Z) const;
	const FDHShipStair* StairAt(const FVector& At) const;
	bool NodeOf(const FVector& P, FNode& N) const;
	bool Free(int32 F, FIntPoint A, FIntPoint B) const;
	bool Search(int32 F, const FVector& From, const FVector& To, TArray<FVector>& Out) const;
	static double AlongAt(const FDHShipStair& S, const FVector& At);
	static void Climb(const FDHShipStair& S, double A, double B, TArray<FVector>& Out);
	void Label();

	double Cell = 50., X0 = 0., Y0 = 0.;
	int32 NX = 0, NY = 0;
	/** The decks and the galleries, in no order. */
	TArray<FFloor> Floors;
	TArray<FDHShipStair> Stairs;
	/** Which ground each end of each stair stands on. */
	TArray<TArray<FNode>> Joins;
};

struct MYPROJECT_API FDHShipPlan
{
	/** Read once, when somebody asks for the first time. */
	static const FDHShipPlan& Get();
	bool IsThere() const { return Rooms.Num() > 0; }

	/** One place with people in it: the ship or the station. */
	struct FGround
	{
		TArray<FDHShipZone> Zones;
		TArray<FDHShipPlace> Places;
		TArray<FDHCrewMan> Crew;
		TArray<FDHShipDoor> Doors;
		FDHWalk Walk;
		/** Names of what belongs together: Deck1 and so on, Stairs, Vents; Station, Gangways. */
		TMap<FName, TArray<FDHShipBox>> Solid;

		const FDHShipPlace* Place(FName Id) const { return Places.FindByPredicate([Id](const FDHShipPlace& P) { return P.Id == Id; }); }
	};
	FGround Ship, Station;

	TArray<FDHShipRoom> Rooms;
	TArray<FDHShipLift> Lifts;
	TArray<FDHShipLadder> Ladders;
	TArray<FDHShipVent> Vents;
	TArray<FDHShipChest> Chests;
	TArray<FDHShipWayIn> WaysIn;
	TArray<FDHShipKey> Keys;
	TArray<FDHShipCheck> Checkpoints;

	/** The middle of the station's plate in the world. */
	FVector StationAt = FVector::ZeroVector;
	FVector2D StationHalf = FVector2D::ZeroVector;
	/** Boxes of the station's zones, from the ground up. */
	TMap<FName, TArray<FBox>> Areas;
	TArray<FDHSearchlight> Searchlights;
	TArray<FDHWatchCamera> Cameras;
	TArray<FDHStationWay> Routes;
	TArray<FDHStationSwitch> Switches;
	/** The houses of the station from the ground to the roof, and how light it is in them. */
	TArray<TPair<FBox, float>> Houses;
	/** Corners of the station nobody looks into; W is how far they reach. */
	TArray<FVector4> Hides;

	/** What the officers say in the archive, what people say to each other by zone, and what is called over the loudspeakers. */
	TArray<FDHShipLine> Scene;
	TMap<FName, FText> Speakers;
	TMap<FName, TArray<TArray<FText>>> Chat;
	TMap<FName, FText> Calls;

	const FDHShipRoom* Room(FName Id) const { return Rooms.FindByPredicate([Id](const FDHShipRoom& R) { return R.Id == Id; }); }
	/** The room this point of the ship lies in, or none between two rooms. */
	const FDHShipRoom* RoomAt(const FVector& Local) const;
	const FDHShipVent* Vent(FName Id) const { return Vents.FindByPredicate([Id](const FDHShipVent& V) { return V.Id == Id; }); }
	const FDHShipWayIn* WayIn(FName Id) const { return WaysIn.FindByPredicate([Id](const FDHShipWayIn& W) { return W.Id == Id; }); }

private:
	bool Read();
};

namespace DHShipSolid
{
	enum EKind : uint8 { Floor, Wall, Ceiling, Stair, Glass, Shaft, Thing, Soft, Machine, Mark, Rail, Num };
}
