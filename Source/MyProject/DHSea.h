// The sea. Waves of a wind spectrum in three bands (ArtCollection/Tools/dh_sea/waves.py) are drawn into small pictures every frame; a net that hangs under the eye
// is lifted by them, and the paint (sea.hlsl, Content/Python/dh_sea.py) reads their slopes and their foam. Data/sea.json knows the states from calm to storm,
// and one flows into the next. The water can be carried along under whoever flies over it, so a ship that stands still seems to move.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHSea.generated.h"

class UMaterialInstanceDynamic;
class UStaticMeshComponent;
class UTextureRenderTarget2D;

/** What the sea is like. */
USTRUCT()
struct FDHSeaState
{
	GENERATED_BODY()

	UPROPERTY() FName Id;
	/** m/s. It decides how long and how high the waves are, as over deep water. */
	UPROPERTY() float Wind = 11.f;
	/** Long waves from far away, m from trough to crest. */
	UPROPERTY() float Swell = 1.8f;
	/** All of it so many times higher than it would be, and how pointed the crests are. */
	UPROPERTY() float High = 1.35f;
	UPROPERTY() float Chop = 1.25f;
	/** A crest breaks where the water is pressed together to less than this; its foam stays for so many seconds. */
	UPROPERTY() float Breaks = 0.76f;
	UPROPERTY() float Stay = 4.f;
	/** How dark the clouds over it are, 0 to 1, and how far one sees, m. */
	UPROPERTY() float Gloom = 0.f;
	UPROPERTY() float Clear = 15000.f;
	/** How hard it rains, 0 to 1. */
	UPROPERTY() float Rain = 0.f;
};

/** One band of waves: a square of water that fits onto itself. */
USTRUCT()
struct FDHSeaBand
{
	GENERATED_BODY()

	UPROPERTY() float Side = 0.f;
	/** Of every wave of the wind: its number (2 pi / length, 1/m) and its height at full wind. The shader has the same list. */
	UPROPERTY() TArray<float> Number;
	UPROPERTY() TArray<float> Height;
};

/** What the airship meets on its way over the sea: from this second on, that state, reached in so many seconds. */
USTRUCT()
struct FDHSeaLeg
{
	GENERATED_BODY()

	UPROPERTY() float From = 0.f;
	UPROPERTY() FName State;
	UPROPERTY() float Takes = 45.f;
};

USTRUCT()
struct FDHSeaBook
{
	GENERATED_BODY()

	UPROPERTY() TArray<FDHSeaBand> Bands;
	UPROPERTY() TArray<FDHSeaState> States;
	/** Where the wind blows to, degrees, as yaw in the world. */
	UPROPERTY() float WindTo = 0.f;
	/** The airship: how far under it the water lies, m; the weather on the way out and on the way back. */
	UPROPERTY() float Under = 340.f;
	UPROPERTY() TArray<FDHSeaLeg> Out;
	UPROPERTY() TArray<FDHSeaLeg> Back;
};

UCLASS()
class MYPROJECT_API UDHSeaSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static UDHSeaSubsystem* Get(const UObject* Context);
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual bool IsTickable() const override { return Net != nullptr; }
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHSeaSubsystem, STATGROUP_Tickables); }

	/** Lays the sea out at this height of the world (cm), or takes it away. It reaches to the horizon on all sides; nothing swims on it and nobody can fall into it. */
	void Raise(double Level);
	void Lower();
	bool IsUp() const { return Net != nullptr; }
	/** Reads everything it is made of from the disk ahead of time, so that nothing stops when it is raised. */
	void Fetch();
	double GetLevel() const { return Level; }
	/** Calm, moderate, rough or storm (Data/sea.json), reached after so many seconds; 0: at once. */
	UFUNCTION(BlueprintCallable, Category = "DH|Sea") bool SetState(FName To, float Seconds = 45.f);
	UFUNCTION(BlueprintPure, Category = "DH|Sea") FName GetState() const { return Goal; }
	/** The water moves on under everybody by so much, cm. */
	void Carry(const FVector2D& By) { Come += By; }
	/** Whose shadow lies on the water. */
	void Under(const AActor* Ship) { Flies = Ship; }
	const FDHSeaState& Now() const { return State; }
	const FDHSeaBook& GetBook();
	UFUNCTION(BlueprintCallable, Category = "DH|Sea") FString Report() const;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	static constexpr int32 Bands = 3;
	bool Prepare();
	/** Draws the waves of this moment. */
	void Wave(float Dt);
	void Paint();
	int32 Choice() const;

	FDHSeaBook Book;
	bool bRead = false;
	FDHSeaState State, Was, Will;
	FName Goal;
	float Blend = 1.f, Takes = 1.f;
	/** s since it was laid out, and how far the water has come, cm. */
	double Clock = 0.;
	FVector2D Come = FVector2D::ZeroVector, Had = FVector2D::ZeroVector;
	double Level = 0.;
	int32 Size = 0, Turn = 0, Laid = 1;
	TWeakObjectPtr<const AActor> Flies;

	UPROPERTY(Transient) TObjectPtr<AActor> Host;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Net;
	UPROPERTY(Transient) TArray<TObjectPtr<UObject>> Kept;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Look;
	/** Where the water is moved to, one per band; its slope and foam, two per band: the new one reads the foam of the old one. */
	UPROPERTY(Transient) TArray<TObjectPtr<UTextureRenderTarget2D>> Moved;
	UPROPERTY(Transient) TArray<TObjectPtr<UTextureRenderTarget2D>> Slopes;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> MoveBrush;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> SlopeBrush;
};
