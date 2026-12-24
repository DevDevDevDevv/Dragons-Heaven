// The map: what both the small one in the corner and the big sheet show. The pictures are painted once from the city's own plan
// (ArtCollection/Tools/dh_city/plan_map.py), so nothing is ever filmed from above; only the marks on top move.
// N opens the sheet. Tab lends the mouse for a moment, to click the small map.

#pragma once

#include "CoreMinimal.h"
#include "DHCityData.h"
#include "Styling/SlateBrush.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHMapSubsystem.generated.h"

class APlayerController;
class IInputProcessor;
class SDHDeckScreen;
class SDHMapScreen;
class SWidget;
class UTexture2D;

/** The marks in T_DH_MapIcons, in their order there; the first nine follow EDHPlace. */
enum class EDHMapIcon : uint8 { Square, Civic, Shop, Inn, Work, Garrison, Tram, Home, Gate, Player, Walker, Speeder, Chosen, Enemy, Car, Talk, Num };

struct FDHMapMark
{
	FVector2D At = FVector2D::ZeroVector;
	EDHMapIcon Icon = EDHMapIcon::Square;
	/** Degrees; only the player, the speeder and the tram turn. */
	float Yaw = 0.f;
	/** Its place in the city's list, if it is one. */
	int32 Place = -1;
	/** Kept at the small map's edge when it is further away. */
	bool bAlways = false;
	/** Somebody or something of its own: drawn larger, and with this name under it on the big sheet. */
	FText Name;
};

/** Water in the desert, out of Data/oases.json; the wide sheet has them painted, what the game adds is their names. */
USTRUCT()
struct FDHOasisDef
{
	GENERATED_BODY()

	UPROPERTY() FName Id;
	UPROPERTY() FText Name;
	/** The middle of the water, world cm. */
	UPROPERTY() FVector At = FVector::ZeroVector;
	/** As far as things grow round it, cm. */
	UPROPERTY() float Radius = 0.f;
};

USTRUCT()
struct FDHOasisFile
{
	GENERATED_BODY()

	UPROPERTY() TArray<FDHOasisDef> Oases;
};

/** Whatever has a name on the map and can be chosen: first the places of the city, in its order, then the waters of the desert. */
struct FDHMapSpot
{
	FText Name;
	FVector2D At = FVector2D::ZeroVector;
	EDHPlace Kind = EDHPlace::Square;
	/** Above 0 for water: how far from the middle one is still there, cm. */
	float Water = 0.f;
};

UCLASS()
class MYPROJECT_API UDHMapSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHMapSubsystem, STATGROUP_Tickables); }

	static UDHMapSubsystem* Get(const UWorld* World);
	/** The big sheet is up: the rest of the HUD makes room. */
	static bool IsOpen(const UWorld* World);

	UFUNCTION(BlueprintCallable, Category = "DH|Map") void OpenMap();
	UFUNCTION(BlueprintCallable, Category = "DH|Map") void CloseMap();
	/** Shows the mouse so that the small map can be clicked, or takes it away again. */
	UFUNCTION(BlueprintCallable, Category = "DH|Map") void LendMouse(bool bOn);
	UFUNCTION(BlueprintPure, Category = "DH|Map") bool HasMouse() const { return bMouse; }
	bool HandleKey(const FKey& Key);

	/** A place to go to, world cm; shown on both maps with the distance to it. */
	UFUNCTION(BlueprintCallable, Category = "DH|Map") void SetGoal(FVector2D At, FText Name);
	UFUNCTION(BlueprintCallable, Category = "DH|Map") void ClearGoal() { bGoal = false; }
	bool HasGoal() const { return bGoal; }
	FVector2D GetGoal() const { return Goal; }
	FText GetGoalName() const { return GoalName; }
	/** For tests: picks a place on the sheet by name. */
	UFUNCTION(BlueprintCallable, Category = "DH|Map") bool Pick(const FString& Name);
	/** For tests: how the open sheet of a place with several floors is looked at; see SDHDeckScreen::Set. */
	UFUNCTION(BlueprintCallable, Category = "DH|Map") bool ShowDeck(int32 View, int32 Deck, float Turn);

	const UDHCityData* GetCity() const { return City; }
	const TArray<FDHMapSpot>& GetSpots() const { return Spots; }
	/** Everything that moves, renewed a few times a second. */
	const TArray<FDHMapMark>& GetMovers() const { return Movers; }
	/** Where the player is, every frame. */
	FVector2D GetPlayer() const { return Me; }
	float GetPlayerYaw() const { return MyYaw; }
	/** Metres from the middle of the small map to its edge: more when riding. */
	float GetReach() const { return Reach; }
	/** The name of where the player is. */
	FText GetWhere() const { return Where; }
	bool InCity(const FVector2D& At) const;
	static FText QuarterName(EDHQuarter Q);
	static FText KindName(EDHPlace K);
	/** The middle of each quarter, world cm. */
	const TArray<TPair<EDHQuarter, FVector2D>>& GetQuarters() const { return Quarters; }

	const FSlateBrush* Icon(EDHMapIcon I) const { return &Icons[int32(I)]; }
	const FSlateBrush* CitySheet() const { return &CityBrush; }
	const FSlateBrush* WorldSheet() const { return &WorldBrush; }
	/** Half the side of what each picture shows, cm. */
	static constexpr double CityHalf = 56000.0;
	static constexpr double WorldHalf = 406400.0;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	APlayerController* Player() const;
	bool Free() const;
	void Look();

	UPROPERTY(Transient) TObjectPtr<UDHCityData> City;
	UPROPERTY(Transient) TObjectPtr<UTexture2D> CityPicture;
	UPROPERTY(Transient) TObjectPtr<UTexture2D> WorldPicture;
	UPROPERTY(Transient) TObjectPtr<UTexture2D> IconPicture;
	FSlateBrush CityBrush, WorldBrush, Icons[int32(EDHMapIcon::Num)];
	TArray<FDHMapMark> Movers;
	TArray<FDHMapSpot> Spots;
	TArray<TPair<EDHQuarter, FVector2D>> Quarters;
	FVector2D Me = FVector2D::ZeroVector, Goal = FVector2D::ZeroVector;
	float MyYaw = 0.f, Reach = 95.f, NextLook = 0.f, NextWhere = 0.f;
	FText Where, GoalName;
	bool bGoal = false, bMouse = false;
	double Closed = -1;
	TSharedPtr<SWidget> Small;
	/** Whichever sheet is up: the desert's, or that of a place with several floors (UDHDeckMap). */
	TSharedPtr<SWidget> Screen;
	TWeakPtr<SDHMapScreen> Wide;
	TWeakPtr<SDHDeckScreen> Floors;
	TSharedPtr<IInputProcessor> Input;
};
