// What a machine's weapon does to the desert: explosions in tiers, from a burst of autocannon fire to Dragon's Fire. Each throws light,
// sound and shaking, hurts and pushes what is near, and moves the sand: a wall of it rolls outward over the dunes, clods fly, and a
// crater with a raised rim stays until the wind has filled it. People's guns and the vehicles keep UDHWeaponComponent::Blast.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHBlast.generated.h"

class UDecalComponent;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UNiagaraComponent;
class UNiagaraSystem;
class UProceduralMeshComponent;
class USoundBase;
class UStaticMesh;

UENUM(BlueprintType)
enum class EDHBlastTier : uint8
{
	/** Autocannon rounds. */
	Burst,
	Missile,
	/** A mech's ordinary cannon, a mortar bomb. */
	Shell,
	/** A blow or a fall that shakes the ground: sand and no fire. */
	Slam,
	/** The siege gun. */
	Siege,
	/** Has its own actor for what is seen; the sand and the harm go through here like the rest. */
	Dragon
};

/** One tier's numbers, in cm, seconds and points of damage. */
struct FDHBlastTier
{
	const TCHAR* Effect;
	const TCHAR* Sound;
	float Damage, Radius, Push;
	/** The rolling wall of sand: how far it goes, how high it stands, how long it takes. */
	float WaveRadius, WaveHeight, WaveTime;
	float Crater;
	int32 Clods;
	/** Solid painted smoke: how many balls, how large, how long they last. */
	int32 Puffs;
	float PuffSize, PuffTime;
	float Light, LightRadius, LightTime;
	float Shake, ShakeRadius;
	/** Seconds of dust hanging over the place. */
	float Linger;
};

/** Finds things by name in the game's folders, once. */
struct MYPROJECT_API FDHStock
{
	static UNiagaraSystem* Fx(const TCHAR* Name);
	static UStaticMesh* Mesh(const TCHAR* Name);
	static UMaterialInterface* Material(const TCHAR* Name);
	static USoundBase* Sound(const TCHAR* Name);
	/** Plays a sound in the world. Far away it comes late, as the light is faster. Nothing happens while the sound does not exist. */
	static void Play(const UObject* Context, const TCHAR* Name, const FVector& At, float Volume = 1.f, float Pitch = 1.f, float Reach = 60000.f);
	/** Shakes every local camera by how near it is. */
	static void Shake(const UObject* Context, const FVector& At, float Strength, float Radius, bool bLong = false);
	/** Ground under a point: the world's own still things, never a machine. */
	static bool Ground(const UWorld* World, const FVector& At, FVector& Point, FVector& Normal, float Up = 3000.f, float Down = 30000.f, bool* bSand = nullptr);
	/** The desert itself, rather than paving, a roof or a rock. */
	static bool IsSand(const FHitResult& Hit);
	/** How much of a shove something loose takes: all of it up to the weight of a few people, and less and less the heavier it is. */
	static float Give(const class UPrimitiveComponent* What);
};

/** Holds the meshes the sand needs. One stands in each world that has seen a blast. */
UCLASS(NotPlaceable, Transient)
class MYPROJECT_API ADHBlastStage : public AActor
{
	GENERATED_BODY()

public:
	ADHBlastStage();
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Clods;
	/** The same lumps in the colour of plaster and stone, off buildings and paving. */
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Chips;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Puffs[3];
	/** Pieces of armour, painted on the outside. */
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Plates[3];
	/** Footprints of machines: the wind fills them. */
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Prints;
};

UCLASS()
class MYPROJECT_API UDHBlastSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static UDHBlastSubsystem* Get(const UObject* Context);
	static const FDHBlastTier& Tier(EDHBlastTier Which);

	/** The whole of it. Direct is what was struck, if anything: it has had its harm already and is left out of the blast. */
	UFUNCTION(BlueprintCallable, Category = "Blast") void Burst(EDHBlastTier Which, FVector At, FVector Normal, AActor* Causer, AActor* Direct = nullptr, float Scale = 1.f);
	/** Only the wall of sand. With Damage it hurts whoever it reaches, when it reaches them. */
	void Wave(const FVector& At, float Radius, float Height, float Seconds, float Damage = 0.f, float Push = 0.f, AActor* Causer = nullptr, float Delay = 0.f);
	UFUNCTION(BlueprintCallable, Category = "Blast") void Crater(const FVector& At, float Radius, float Scorch, float Life);
	void Clods(const FVector& At, int32 Count, float Speed, float Size, const FVector& Lean = FVector::ZeroVector);
	/** Bits of masonry instead of sand. */
	void Chips(const FVector& At, int32 Count, float Speed, float Size, const FVector& Lean = FVector::ZeroVector);
	/** Armour torn off a machine: a few large pieces that turn over in the air and lie where they fall. */
	void Plates(const FVector& At, int32 Count, float Speed, float Size, const FVector& Lean);
	/** A burnt patch on something that is not sand. */
	void Scar(const FVector& At, const FVector& Normal, float Radius, float Life = 60.f);
	/** Dust that rolls out low over hard ground, where there is no sand to throw up. */
	void Dust(const FVector& At, float Radius, float Height, float Seconds);
	/** A ball of painted smoke that slows, rises and wears away. Heat makes it burn at first. */
	void Puff(const FVector& At, const FVector& Speed, float Size, float Life, float Heat, float Rise = 260.f, float Delay = 0.f, float Tone = 0.f);
	/** Hurts and pushes everything in a ball at once. */
	void Harm(const FVector& At, float Radius, float Damage, float Push, AActor* Causer, AActor* Skip = nullptr);
	/** For this frame nothing of the smoke may stand between the eye and this place: what is in the way shrinks to the ground in a tenth of a second. */
	void Clear(const FVector& Eye, const FVector& Place, float Floor, bool bEyeOnly = false);
	void Print(const FVector& At, float Yaw, float Size);
	void Linger(const FVector& At, float Radius, float Seconds, float Rate);

	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHBlastSubsystem, STATGROUP_Tickables); }
	virtual void Deinitialize() override;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	struct FWave
	{
		FVector At = FVector::ZeroVector;
		float Radius = 0, Height = 0, Time = 1, Age = 0, Damage = 0, Push = 0, Seed = 0, Front = 0, Dusted = 0;
		int32 Spokes = 0, Rings = 0;
		/** Height of the ground at each spoke and ring. */
		TArray<float> Floor;
		/** 1 where that ground is sand, 0 where there is none to throw up. */
		TArray<float> Loose;
		TWeakObjectPtr<UProceduralMeshComponent> Mesh;
		TWeakObjectPtr<UMaterialInstanceDynamic> Paint;
		TWeakObjectPtr<AActor> Causer;
		TSet<TWeakObjectPtr<AActor>> Reached;
	};
	struct FHole
	{
		TWeakObjectPtr<UProceduralMeshComponent> Mesh;
		TWeakObjectPtr<UMaterialInstanceDynamic> Paint;
		FVector At = FVector::ZeroVector;
		float Radius = 0, Age = 0, Life = 1;
	};
	struct FClod
	{
		FVector P, V, Spin;
		FQuat Q;
		float Size, Age, Life;
		bool bStone = false;
		/** Below zero: no plate. */
		int32 Plate = -1;
	};
	struct FPuff
	{
		FVector P, V;
		FQuat Q;
		float Size, Age, Life, Heat, Rise, Tone;
		int32 Kind;
	};
	struct FDust
	{
		TWeakObjectPtr<UNiagaraComponent> Effect;
		float Left;
	};

	ADHBlastStage* Stage();
	void Roll(FWave& W, float DeltaTime);
	void Build(FWave& W);

	UPROPERTY(Transient) TObjectPtr<ADHBlastStage> Set;
	TArray<FWave> Waves;
	TArray<FHole> Holes;
	TArray<FClod> Flying;
	TArray<FPuff> Smoke;
	TArray<FDust> Dusts;
	FVector ClearEye = FVector::ZeroVector, ClearAt = FVector::ZeroVector;
	float ClearFloor = 0.f, ClearLeft = 0.f, ClearNext = 0.f;
	bool bClearEye = false;
	float ClearLow = 0.f;
	TArray<TWeakObjectPtr<UDecalComponent>> Scars;
	int32 Shown = 0, NextPrint = 0;
};
