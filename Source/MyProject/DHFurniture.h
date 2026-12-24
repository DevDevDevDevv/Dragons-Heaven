// What a home can be filled with, and the homes themselves. Both are lists in Content/DragonsHeaven/Data: furniture.json (every piece that
// can be put up) and homes.json (the houses that can be hers, and how each kind of house is laid out inside). A new piece or a new home is a
// new row there and no new code. Both files are written by ArtCollection/Tools/dh_city/furniture.py and cityhomes.py together with the meshes.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DHFurniture.generated.h"

class UPointLightComponent;
class UStaticMeshComponent;

/** The shelves of the furnishing menu, in their order there. */
UENUM()
enum class EDHFurnishKind : uint8 { Beds, Seating, Work, Storage, Kitchen, Lights, Decor, Plants, Num UMETA(Hidden) };

/** What it stands on or hangs from. */
UENUM()
enum class EDHSurface : uint8 { Floor, Wall, Ceiling, /** Flat on the floor: things may stand on it. */ Rug, /** On a table, a shelf or the floor. */ Top };

/** What it is good for besides being looked at. */
UENUM()
enum class EDHFurnitureUse : uint8 { None, Desk, Storage, Bed };

UENUM()
enum class EDHSeatKind : uint8 { Sit, Stool, Lie };

/** A place on a piece where somebody can sit or lie. All of it in the piece's own frame. */
USTRUCT()
struct FDHSeatDef
{
	GENERATED_BODY()

	/** The floor under the middle of the seat, cm. */
	UPROPERTY() FVector At = FVector::ZeroVector;
	/** Which way one looks, degrees. For lying: the way from the head to the feet. */
	UPROPERTY() float Yaw = 0.f;
	/** How high the seat is above the floor, cm. */
	UPROPERTY() float Height = 46.f;
	UPROPERTY() EDHSeatKind Kind = EDHSeatKind::Sit;
};

/** One lamp of a piece, in its own frame. */
USTRUCT()
struct FDHLampDef
{
	GENERATED_BODY()

	UPROPERTY() FVector At = FVector::ZeroVector;
	/** How far it reaches, cm; none: it is no lamp. */
	UPROPERTY() float Reach = 0.f;
	UPROPERTY() float Strength = 0.f;
};

/** A piece of furniture as it stands in the list. The front of a piece looks along its -Y. */
USTRUCT()
struct FDHFurnitureDef
{
	GENERATED_BODY()

	/** Begins with Fur, and is unique among everything that can be owned. */
	UPROPERTY() FName Id;
	UPROPERTY() FText Name;
	/** One line for the shop. */
	UPROPERTY() FText Text;
	UPROPERTY() EDHFurnishKind Category = EDHFurnishKind::Decor;
	UPROPERTY() FSoftObjectPath Mesh;
	/** Width, depth and height, cm, and where the middle of that box lies seen from the piece's origin. */
	UPROPERTY() FVector Size = FVector(50.0);
	UPROPERTY() FVector Middle = FVector::ZeroVector;
	UPROPERTY() EDHSurface Surface = EDHSurface::Floor;
	/** How much room has to stay free before its front, so that it can be used, cm. */
	UPROPERTY() float Front = 0.f;
	/** Other small things may stand on it, at this height, cm; none: they may not. */
	UPROPERTY() float Top = 0.f;
	UPROPERTY() int32 Price = 0;
	/** Never for sale: only comes with a home. */
	UPROPERTY() bool bStart = false;
	UPROPERTY() EDHFurnitureUse Use = EDHFurnitureUse::None;
	UPROPERTY() TArray<FDHSeatDef> Seats;
	UPROPERTY() FDHLampDef Lamp;
};

/** One piece in one place, in the frame of the home. This is what is written down. */
USTRUCT()
struct FDHPlacedPiece
{
	GENERATED_BODY()

	/** Its own for as long as it stands. */
	UPROPERTY() FGuid Key;
	UPROPERTY() FName Id;
	UPROPERTY() FVector At = FVector::ZeroVector;
	UPROPERTY() float Yaw = 0.f;
};

/** A stretch of floor, cm, in the frame of the home: a box, or a round when Round is given. */
USTRUCT()
struct FDHRoomDef
{
	GENERATED_BODY()

	UPROPERTY() FText Name;
	UPROPERTY() FVector2D At = FVector2D::ZeroVector;
	UPROPERTY() FVector2D Half = FVector2D::ZeroVector;
	UPROPERTY() float Round = 0.f;
	UPROPERTY() float Floor = 0.f;
	UPROPERTY() float High = 300.f;

	bool Has(const FVector2D& P) const
	{
		return Round > 0.f ? FVector2D::DistSquared(P, At) <= FMath::Square(Round) : FMath::Abs(P.X - At.X) <= Half.X && FMath::Abs(P.Y - At.Y) <= Half.Y;
	}
};

/** A box, cm, in the frame of the home, turned by Yaw. */
USTRUCT()
struct FDHBoxDef
{
	GENERATED_BODY()

	UPROPERTY() FVector At = FVector::ZeroVector;
	UPROPERTY() FVector Half = FVector::ZeroVector;
	UPROPERTY() float Yaw = 0.f;
};

/** How one kind of house is laid out inside. */
USTRUCT()
struct FDHHomeShell
{
	GENERATED_BODY()

	/** The name of its mesh in the city: home_drum_a ... */
	UPROPERTY() FName Id;
	UPROPERTY() TArray<FDHRoomDef> Rooms;
	/** The ways from the door to every room: nothing may be put there. */
	UPROPERTY() TArray<FDHBoxDef> Ways;
	/** The hinge of the front door on the floor, how wide it is and how high. The street lies along -Y, and it opens into the house. */
	UPROPERTY() FVector Door = FVector::ZeroVector;
	UPROPERTY() FVector2D DoorSize = FVector2D(140.0, 240.0);
	/** The leaf of the door; its origin is the hinge. */
	UPROPERTY() FSoftObjectPath Leaf;
	/** What stands in it when it becomes hers. The keys are made from the order here. */
	UPROPERTY() TArray<FDHPlacedPiece> Pieces;
};

/** A house in the city that can be hers. */
USTRUCT()
struct FDHHomeDef
{
	GENERATED_BODY()

	UPROPERTY() FName Id;
	UPROPERTY() FText Name;
	UPROPERTY() FText Text;
	UPROPERTY() FName Shell;
	UPROPERTY() int32 Price = 0;
	/** Hers from the beginning. */
	UPROPERTY() bool bStart = false;
	/** Where it stands in the world, cm. */
	UPROPERTY() FVector At = FVector::ZeroVector;
	UPROPERTY() float Yaw = 0.f;

	FTransform Frame() const { return FTransform(FRotator(0.f, Yaw, 0.f), At); }
};

USTRUCT()
struct MYPROJECT_API FDHFurnitureList
{
	GENERATED_BODY()

	UPROPERTY() TArray<FDHFurnitureDef> Pieces;

	static const FDHFurnitureList& Get();
	static const FDHFurnitureDef* Find(FName Id) { return Get().Pieces.FindByPredicate([Id](const FDHFurnitureDef& D) { return D.Id == Id; }); }
};

USTRUCT()
struct MYPROJECT_API FDHHomeList
{
	GENERATED_BODY()

	UPROPERTY() TArray<FDHHomeDef> Homes;
	UPROPERTY() TArray<FDHHomeShell> Shells;

	static const FDHHomeList& Get();
	static const FDHHomeDef* Find(FName Id) { return Get().Homes.FindByPredicate([Id](const FDHHomeDef& D) { return D.Id == Id; }); }
	static const FDHHomeShell* Shell(FName Id) { return Get().Shells.FindByPredicate([Id](const FDHHomeShell& D) { return D.Id == Id; }); }
};

/** One piece standing in a home. It does nothing by itself and never ticks: whoever sits, sleeps or works at it asks it where. */
UCLASS(NotBlueprintable, Transient)
class MYPROJECT_API ADHFurniture : public AActor
{
	GENERATED_BODY()

public:
	ADHFurniture();

	/** Makes it the piece in that row, for that home. */
	void Become(const FDHFurnitureDef& Def, FName InHome, const FGuid& InKey);
	const FDHFurnitureDef& Row() const { return Def; }
	FName GetHome() const { return Home; }
	const FGuid& GetKey() const { return Key; }

	/** The seat as a place in the world: the floor under it, and the way one looks. */
	FTransform SeatAt(int32 Index) const;
	UStaticMeshComponent* GetBody() const { return Body; }
	/** A see-through shape of itself while it is being placed: green where it may stand, red where it may not. */
	void Ghost(bool bOn, bool bFits = true);
	/** Lays a thin coloured skin over it, or takes it off again: nullptr. */
	void Skin(const FLinearColor* Tone);

private:
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Body;
	UPROPERTY() TObjectPtr<UPointLightComponent> Lamp;
	FDHFurnitureDef Def;
	FName Home;
	FGuid Key;
};
