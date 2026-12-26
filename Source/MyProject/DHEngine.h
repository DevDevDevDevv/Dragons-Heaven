// The engines of every machine: what stands in their nozzles, what burns behind them, and the light they throw on whatever is near.
// Which machine has which nozzles, and every colour, size and strength, is in Content/DragonsHeaven/Data/engines.json; dh.Engines reads it again in play.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DHEngine.generated.h"

class UMaterialInstanceDynamic;
class UNiagaraComponent;
class UPointLightComponent;
class UStaticMeshComponent;

/** One kind of nozzle, as the table has it. */
struct FDHEngineKind
{
	FName Name;
	FString Mesh;
	TMap<FName, FLinearColor> Hues;
	TMap<FName, float> Numbers;
	/** Radius of the mouth, where the flame begins, and its length and width at rest and at full thrust: cm and shares of the radius. */
	float Mouth = 30.f, From = 0.f, LongIdle = 0.8f, LongFull = 9.f, WideIdle = 0.6f, WideFull = 1.f;
	/** Turns a second at full thrust, how fast the glow travels, and strokes a second of an engine that fires one pipe after the other. */
	float Spin = 1.5f, Flow = 1.f, Strokes = 0.f, Shiver = 0.14f;
	/** Paint hot air behind it. */
	float Shimmer = 0.f;
	/** Sparks and puffs of soot a second at full thrust, how fast they leave, and how big the puffs are. */
	float Sparks = 0.f, Soot = 0.f, Blow = 1500.f, Puff = 60.f;
};

struct FDHNozzle
{
	int32 Kind = INDEX_NONE;
	TWeakObjectPtr<UStaticMeshComponent> Body, Plume, Air;
	TWeakObjectPtr<UNiagaraComponent> Breath;
	float Scale = 1.f, Idle = 0.f, Phase = 0.f, Share = 1.f;
	/** What it does now: its thrust, and how hot the metal has become. */
	float Burn = 0.f, Heat = 0.f;
};

/** A light that stands for some nozzles: a real one, and the same light painted on what is near by. */
struct FDHEngineLight
{
	TWeakObjectPtr<UPointLightComponent> Lamp;
	TWeakObjectPtr<UStaticMeshComponent> Wash;
	TArray<int32> Of;
	int32 Kind = 0;
	float Strength = 5.f, Radius = 1400.f, Paint = 1.f, Long = 200.f;
	bool bShadow = false;
};

UCLASS()
class MYPROJECT_API UDHEngineComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	/** Fits the engines of this machine (a name in engines.json) to a skeletal mesh by its bones, or to anything else by plain places. Null if the table does not know it. */
	static UDHEngineComponent* Fit(AActor* Owner, FName Machine, USceneComponent* On, bool bLights = true);
	UDHEngineComponent();
	/** For a machine nobody drives and that is only looked at: it runs at this thrust by itself. */
	void Alone(float Burn);
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
	/** Every picture: how hard it pushes, 0 to about 1.7, and how much it is awake at all, 0 (nobody in it, or wrecked) to 1. */
	void Drive(float Burn, float Awake, float DeltaTime);
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	UFUNCTION(BlueprintPure, Category = "DH|Engine") int32 CountNozzles() const { return Nozzles.Num(); }
	UFUNCTION(BlueprintPure, Category = "DH|Engine") FString Report() const;
	/** For tests and the hangar: from 0 on it runs at this thrust whatever its machine does. */
	UPROPERTY(BlueprintReadWrite, Category = "DH|Engine") float Hold = -1.f;

private:
	bool Build();
	void Strip();
	UStaticMeshComponent* Put(const TCHAR* Mesh, UMaterialInterface* Paint, FName Bone, const FTransform& At, float Seen);

	UPROPERTY(Transient) TObjectPtr<USceneComponent> Root;
	UPROPERTY(Transient) TArray<TObjectPtr<USceneComponent>> Made;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> Paints;
	TArray<FDHNozzle> Nozzles;
	TArray<FDHEngineLight> Lights;
	FName Machine;
	int32 Read = 0;
	bool bLit = true;
	float Life = 0.f, Kick = 0.f, Was = 0.f, Clock = 0.f, Turned = 0.f, Flowed = 0.f;
};
