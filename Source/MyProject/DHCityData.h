// What the city knows about itself: where one can walk, where people stay, what the places are called.
// Written by ArtCollection/Tools/dh_city/plan.py, read by the civilians, the tram and both maps, so all of them agree with the streets.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "DHCityData.generated.h"

/** What somebody does at a place. */
UENUM(BlueprintType)
enum class EDHSpot : uint8 { Stand, Talk, Sit, Stool, Sell, Buy, Work, Carry, Guard, Look, Board };

UENUM(BlueprintType)
enum class EDHQuarter : uint8 { Core, Terrace, Gate, Bazaar, South, Works, Garrison, Old };

UENUM(BlueprintType)
enum class EDHPlace : uint8 { Square, Civic, Shop, Inn, Work, Garrison, Tram, Home, Gate };

USTRUCT(BlueprintType)
struct FDHCitySpot
{
	GENERATED_BODY()

	/** Where the feet are, world cm. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "City") FVector At = FVector::ZeroVector;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "City") float Yaw = 0.f;
	/** Height of the seat above the feet, cm. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "City") float Seat = 0.f;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "City") EDHSpot Kind = EDHSpot::Stand;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "City") EDHQuarter Quarter = EDHQuarter::Core;
	/** People of one group belong together: talkers, a table, a merchant and the customers. -1: nobody. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "City") int32 Group = -1;
	/** The point of the walking net it is reached from; -1: cannot be walked to, as behind a counter. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "City") int32 Node = -1;
	/** What a merchant sells here: 0 jars and housewares, 1 cloth, 2 food, 3 machine parts, 4 fruit. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "City") uint8 Goods = 0;
	/** Somebody is always here: the clerk of the guild, an engineer at a bench, people on a gallery no one can be seen walking up to. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "City") bool bStay = false;
	/** Dressed for work. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "City") bool bWorker = false;
};

/** A place in the city that means something to the game: a desk to ask at, a board to read. */
USTRUCT(BlueprintType)
struct FDHCityMark
{
	GENERATED_BODY()

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "City") FName Name;
	/** Where one stands to use it, world cm, and the way one looks then. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "City") FVector At = FVector::ZeroVector;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "City") float Yaw = 0.f;
};

USTRUCT(BlueprintType)
struct FDHCityEdge
{
	GENERATED_BODY()

	UPROPERTY(VisibleAnywhere, Category = "City") int32 A = 0;
	UPROPERTY(VisibleAnywhere, Category = "City") int32 B = 0;
	/** People keep this far to the right of the middle, cm, from .. to. */
	UPROPERTY(VisibleAnywhere, Category = "City") float Near = 0.f;
	UPROPERTY(VisibleAnywhere, Category = "City") float Far = 0.f;
};

USTRUCT(BlueprintType)
struct FDHCityPlace
{
	GENERATED_BODY()

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "City") FText Name;
	/** World cm, in front of it. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "City") FVector2D At = FVector2D::ZeroVector;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "City") EDHPlace Kind = EDHPlace::Square;
};

USTRUCT()
struct FDHTramStop
{
	GENERATED_BODY()

	UPROPERTY(VisibleAnywhere, Category = "City") FString Name;
	UPROPERTY(VisibleAnywhere, Category = "City") float Along = 0.f;
	/** The station: its foot on the paving, its track along Y, its platform towards +X. */
	UPROPERTY(VisibleAnywhere, Category = "City") FTransform At;
};

UCLASS(BlueprintType)
class MYPROJECT_API UDHCityData : public UDataAsset
{
	GENERATED_BODY()

public:
	/** The middle of the city, world cm. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "City") FVector2D Center = FVector2D(140000.0, 3000.0);
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "City") TArray<FVector> Nodes;
	UPROPERTY(VisibleAnywhere, Category = "City") TArray<FDHCityEdge> Edges;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "City") TArray<FDHCitySpot> Spots;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "City") TArray<FDHCityPlace> Places;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "City") TArray<FDHCityMark> Marks;
	/** The rail of the tram: evenly spaced points all round a closed ring, world cm, and how long that ring is. */
	UPROPERTY(VisibleAnywhere, Category = "City") TArray<FVector> Rail;
	UPROPERTY(VisibleAnywhere, Category = "City") float RailLength = 0.f;
	UPROPERTY(VisibleAnywhere, Category = "City") TArray<FDHTramStop> Stops;
	/** Height of what one walks on, a value for every metre from Center - 560 m; metres = v / 256 - 64. */
	UPROPERTY() TArray<uint16> Walk;
	static constexpr int32 WalkSide = 1120;

	/** Height of the street under a point, world cm; false outside the city's square. */
	bool Ground(double X, double Y, double& Z) const;
	const FDHCityMark* Mark(FName Name) const { return Marks.FindByPredicate([Name](const FDHCityMark& M) { return M.Name == Name; }); }

	/** Editor only: reads city_plan.json and city_walk.r16. Returns a line that says what was read. */
	UFUNCTION(BlueprintCallable, Category = "City") FString ReadPlan(const FString& JsonFile, const FString& WalkFile);
};
