// What is met out there: raider camps and the Empire's posts, set up somewhere else every few days; the streets a gang calls its own;
// and those who happen to come along. A camp is a point on the map until the player is near enough to see it. It stands on ground that
// was looked at first, and it is finished with when the last of them has fallen.

#pragma once

#include "CoreMinimal.h"
#include "DHFactions.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHEncounters.generated.h"

class ADHCityCell;
class UPointLightComponent;
struct FDHMapMark;

/** A camp, a post, or a gang's street. */
struct FDHSite
{
	FName Id;
	const FDHCampDef* Camp = nullptr;
	const FDHHoldDef* Hold = nullptr;
	FVector2D At = FVector2D::ZeroVector;
	float Yaw = 0.f;
	/** The ground it stands on, once that is known. */
	FVector Ground = FVector::ZeroVector;
	bool bGrounded = false, bBuilt = false, bCleared = false, bFound = false, bHopeless = false;
	/** For a mission: where it is, is already known. */
	bool bMission = false;
	TArray<int32> Forces;
	TWeakObjectPtr<ADHCityCell> Things;
	TArray<FVector> Fires;
	float Radius() const { return (Camp ? Camp->Radius : Hold ? Hold->Radius : 15.f) * 100.f; }
	FText Name() const { return Camp ? Camp->Name : Hold ? Hold->Name : FText::GetEmpty(); }
};

UCLASS()
class MYPROJECT_API UDHEncounterSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHEncounterSubsystem, STATGROUP_Tickables); }
	static UDHEncounterSubsystem* Get(const UObject* Context);

	const TArray<TSharedPtr<FDHSite>>& GetSites() const { return Sites; }
	TSharedPtr<FDHSite> Find(FName Id) const;
	/** Puts one up that was not there: for a mission. */
	TSharedPtr<FDHSite> Raise(FName Id, FName Camp, const FVector2D& At, float Yaw);
	void Remove(FName Id);
	DECLARE_MULTICAST_DELEGATE_OneParam(FSite, const FDHSite&);
	FSite OnCleared;

	/** A piece of open desert this far from the middle of the city, metres; away from every camp. */
	FVector2D OpenDesert(FRandomStream& Dice, float Near, float Far) const;
	/** Level ground for something this wide near a point; false while that land is not there yet. */
	bool Level(const FVector2D& At, float Radius, FVector& Out) const;
	/** Pieces of the city's kit set down on the ground as one actor, with their lights. */
	ADHCityCell* SetDown(const TArray<FDHPiece>& Pieces, const FVector& Middle, float Yaw, bool bCity, TArray<FVector>* Fires = nullptr);
	/** For both maps. */
	void AddMarks(TArray<FDHMapMark>& Out) const;

	UFUNCTION(BlueprintCallable, Category = "DH|Encounters") FString Report() const;
	/** For tests: the place of a camp or a hold, world cm; and calls whoever would come along next. */
	UFUNCTION(BlueprintCallable, Category = "DH|Encounters") FVector WhereIs(FName Id) const;
	UFUNCTION(BlueprintCallable, Category = "DH|Encounters") void Hurry() { StreetIn = WildIn = 0.f; }
	/** Nobody comes along by himself. */
	UPROPERTY(BlueprintReadWrite, Category = "DH|Encounters") bool bQuiet = false;
	/** Set by a mission whose ground is not to be crossed: nobody new comes along as long as it holds. */
	bool bHushed = false;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }

private:
	void Lay();
	void Build(FDHSite& S);
	void People(FDHSite& S);
	void Unbuild(FDHSite& S);
	void ForceCleared(int32 Id);
	void Done(FDHSite& S);
	void Street(const APawn* Me);
	void Wild(const APawn* Me);

	TArray<TSharedPtr<FDHSite>> Sites;
	int32 StreetForce = 0, WildForce = 0, Laid = -1;
	float StreetIn = 300.f, WildIn = 360.f, SinceTurn = 0.f, SinceSmoke = 0.f, SinceTry = 0.f;
	bool bAsked = false;
	FDelegateHandle ClearedHandle;
};
