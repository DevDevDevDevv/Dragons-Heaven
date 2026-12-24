// Bands on speeders that ride about the desert: from camp to camp, to and fro over the open sand, round and round, or over to see who that is.
// Far away a band is a row of places on its own track with a machine drawn at each, and above all its dust (DHDust). Near the player the same
// machines become real ones, one after another at the place and the speed they had, and can be fought like all others (DHFactions);
// when they are left behind they go on as before.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHConvoys.generated.h"

class ADHHoverVehicle;
class APawn;
class USkeletalMesh;
class USkeletalMeshComponent;

/** A machine with its rider, only to look at. */
UCLASS(NotBlueprintable, Transient)
class MYPROJECT_API ADHFarRider : public AActor
{
	GENERATED_BODY()

public:
	ADHFarRider();
	void Dress(UClass* Machine, USkeletalMesh* Who, const UWorld* W);
	/** From the ground to the middle of the machine when it rides, cm. */
	float High = 100.f;

private:
	UPROPERTY() TObjectPtr<USkeletalMeshComponent> Machine_;
	UPROPERTY() TObjectPtr<USkeletalMeshComponent> Rider;
};

enum class EDHConvoy : uint8 { Ride, Halt, Look, Fight };

struct FDHConvoyRider
{
	FName Machine, Crew;
	float Health = 1.f;
	/** Metres behind the first and to the right of the track. */
	FVector2D Slot = FVector2D::ZeroVector;
	FVector At = FVector::ZeroVector;
	FRotator Turn = FRotator::ZeroRotator;
	/** What the ground is higher here than the file says, cm. */
	float Lift = 0.f, SinceLift = 1.f, Phase = 0.f;
	bool bDead = false;
	TWeakObjectPtr<ADHFarRider> Far;
	TWeakObjectPtr<APawn> Live;
};

struct FDHConvoy
{
	int32 Id = 0;
	FName Faction;
	EDHConvoy State = EDHConvoy::Ride;
	/** Where the first is and which way he goes, m and degrees; the track he has left behind him, newest last, every four metres. */
	FVector2D At = FVector2D::ZeroVector, To = FVector2D::ZeroVector;
	float Yaw = 0.f, Speed = 0.f, Pace = 25.f, Left = 0.f, Bend = 0.f, SinceWay = 1.f, Calm = 0.f;
	TArray<FVector2D> Track;
	TArray<FDHConvoyRider> Riders;
	/** The places a patrol goes round. */
	TArray<FVector2D> Round;
	int32 Leg = 0, Force = 0;
	bool bAsked = false;
};

UCLASS()
class MYPROJECT_API UDHConvoySubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static UDHConvoySubsystem* Get(const UObject* Context);
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHConvoySubsystem, STATGROUP_Tickables); }

	/** For tests: a band that comes by, so many metres off and crossing the view; and where one is. */
	UFUNCTION(BlueprintCallable, Category = "DH|Convoys") int32 Call(FName Faction, float Away, int32 Machines);
	UFUNCTION(BlueprintCallable, Category = "DH|Convoys") FVector WhereIs(int32 Id) const;
	UFUNCTION(BlueprintCallable, Category = "DH|Convoys") FString Report() const;
	UFUNCTION(BlueprintCallable, Category = "DH|Convoys") void Clear();
	/** Nobody sets out by himself. */
	UPROPERTY(BlueprintReadWrite, Category = "DH|Convoys") bool bQuiet = false;
	/** Set by a mission whose ground is not to be crossed: nobody new sets out as long as it holds. */
	bool bHushed = false;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }

private:
	FDHConvoy& SetOut(FName Faction, const FVector2D& From, const FVector2D& To, int32 Machines);
	/** A place in the open desert at this distance from the player, m. */
	bool Somewhere(FVector2D& Out, float Near, float Far) const;
	void Onward(FDHConvoy& C);
	void Steer(FDHConvoy& C, float Dt);
	void Ride(FDHConvoy& C, float Dt);
	void Near(FDHConvoy& C, float Dt);
	void Drop(FDHConvoy& C);
	/** The place so many metres back along the track, and which way it goes there. */
	static FVector2D Behind(const FDHConvoy& C, float Metres, float& Yaw);

	TArray<FDHConvoy> All;
	FVector2D Me = FVector2D::ZeroVector;
	int32 Next = 1;
	float Wait = 20.f;
	FRandomStream Dice;
};
