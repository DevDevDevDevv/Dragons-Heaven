// What a machine in motion sounds like: engine, load, thrust, wind, feet, brakes, landings, and what goes by. Nobody has to call anything: this listens
// to every mech and every hover machine near the ear from outside, measures how it really moves (speed, how it gathers it and loses it, turning,
// falling) and makes its sound from that, never from a key. Every number stands in Content/DragonsHeaven/Data/drive_sound.json and is read again in
// play with dh.DriveSoundReload.
#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHDriveSound.generated.h"

class ADHHoverVehicle;
class ADHMech;
class APawn;
class UAudioComponent;

/** Something stands abreast of the player's machine at speed, this very moment. Closeness: 1 almost touched, 0 at the edge of what counts. Side: -1 left, 1 right. */
DECLARE_MULTICAST_DELEGATE_ThreeParams(FDHPassed, const FVector& /*At*/, float /*Closeness*/, float /*Side*/);

/** What was measured of a machine, most of it 0 at rest and 1 at its best. The names are those in drive_sound.json. */
enum class EDHMotion : uint8 { Speed, March, Push, Brake, Turn, Slip, Load, Climb, Thrust, Aloft, Manned, Num };

/** One machine that is heard. */
USTRUCT()
struct FDHDriveSong
{
	GENERATED_BODY()

	/** One for each voice of its kind in the book; made when first needed. */
	UPROPERTY(Transient) TArray<TObjectPtr<UAudioComponent>> Voices;
	TWeakObjectPtr<APawn> Who;
	TArray<float> Loud, Pitch, Still;
	float Is[int32(EDHMotion::Num)] = {};
	int32 Kind = 0;
	float Tone = 1.f, Heft = 1.f;
	/** How much of it is heard at all: it comes in and goes out of the nearest few without a step. */
	float Here = 0.f;
	bool bWanted = true, bMine = false, bNew = true;

	FVector LastAt = FVector::ZeroVector, V = FVector::ZeroVector;
	float LastYaw = 0.f, Power = 0.f;
	bool bLit = false, bAloft = false, bDown = false, bPending = false, bRush = false;
	float LitFor = 0.f, LitSpeed = 0.f, Fell = 0.f, Braking = 0.f, Fastest = 0.f, Tca = 0.f;
	double Braked = -9., Halted = -9., Landed = -9., Dipped = -9., Burst = -9., Past = -9.;
	FDelegateHandle Feet;
};

UCLASS()
class MYPROJECT_API UDHDriveSoundSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool DoesSupportWorldType(const EWorldType::Type Type) const override { return Type == EWorldType::Game || Type == EWorldType::PIE; }
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHDriveSoundSubsystem, STATGROUP_Tickables); }

	FDHPassed OnPassed;

	/** The player's machine (or the nearest) in words: what was measured and what is heard. For tests. */
	UFUNCTION(BlueprintPure, Category = "DH|Sound") FString Report() const;
	/** How many things went by since the world began. */
	UFUNCTION(BlueprintPure, Category = "DH|Sound") int32 CountPassed() const { return Passed; }

private:
	void Choose(const FVector& Head);
	void Begin(FDHDriveSong& S, APawn* Who);
	void End(FDHDriveSong& S);
	void Measure(FDHDriveSong& S, float DeltaTime);
	void MechOnce(FDHDriveSong& S, ADHMech& M, float DeltaTime);
	void HoverOnce(FDHDriveSong& S, ADHHoverVehicle& H, float DeltaTime);
	void Sing(FDHDriveSong& S, const FVector& Head, const FVector& EarV, float DeltaTime);
	void Air(float DeltaTime);
	void GoesBy(FDHDriveSong& S, const FVector& Head, const FVector& EarV);
	void Sides(const FDHDriveSong& S, float DeltaTime);
	void Step(TWeakObjectPtr<ADHMech> Who, const FVector& At, float Weight);
	FDHDriveSong* Find(const APawn* Who);

	UPROPERTY(Transient) TArray<FDHDriveSong> Songs;
	/** The wind in the pilot's ears: low and high. */
	UPROPERTY(Transient) TArray<TObjectPtr<UAudioComponent>> Winds;
	struct FComing { FVector At; float Closeness, Side; double When; };
	TArray<FComing> Coming;
	uint32 Beside[2] = {0, 0};
	double LastSide[2] = {-9., -9.};
	FVector Felt = FVector::ZeroVector;
	bool bFelt = false;
	float SinceChoice = 1.f, Clock = 0.f;
	int32 Passed = 0;
};
