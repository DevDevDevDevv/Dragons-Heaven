// What is seen from the airship: clouds that stand over the northern mountains, the bank of white it flies into, and the sea behind it. As long as the
// ship really moves the clouds stand still. When it is parked they come towards it, and with them the sea (DHSea); the land is not drawn meanwhile.
// Shapes: ArtCollection/Tools/dh_ship/skies.py, colours: Content/Python/dh_ship.py.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DHShipSky.generated.h"

class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UStaticMeshComponent;

UCLASS()
class MYPROJECT_API UDHShipSky : public UActorComponent
{
	GENERATED_BODY()

public:
	/** Lays out the clouds round the place where the ship will stop; the course goes along world Y. */
	void Raise(const FVector& Stop);
	void Strike();
	/** The ship stands and the sky moves, or the other way round. Only while Cover is 1, or while the screen is black. */
	void SetParked(bool bTo);
	/** Every frame: how much white, how far everything has moved since the last one (cm along world Y), and whether there is anybody aboard to see it. */
	void Show(float Cover, double Moved, bool bSeen);
	FString Report() const;
	/** How hard it rains round the ship, 0 to 1, and the clock of the falling drops, s. */
	float GetWet() const { return Wet; }
	float GetFalls() const { return Falls; }
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	struct FCloud
	{
		FVector At;
		FVector Size;
		float Yaw;
		int32 Kind;
		/** The end of the lane, never reached: only while the ship really moves. */
		bool bEnd = false;
		/** Under the ship; over the sea it lies close to the water. */
		bool bLow = false;
	};
	void Lay();
	void HideLand(bool bHide);
	/** The state of the sea after so many seconds, the dark of the storm and its lightning. */
	void Weather(float D);
	void Rain(float D, const FVector& At, bool bSeen);
	/** The lid of cloud over a rough sea and a storm, and the light of the hour on everything that hangs in this sky. */
	void Lid(const FVector& At, bool bSeen);

	UPROPERTY(Transient) TObjectPtr<AActor> Host;
	UPROPERTY(Transient) TArray<TObjectPtr<UInstancedStaticMeshComponent>> Heaps;
	UPROPERTY(Transient) TArray<TObjectPtr<UInstancedStaticMeshComponent>> Isles;
	/** What the clouds and the rocks are painted with: they have to know of the storm. */
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> Paints;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Ceiling;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> CeilingPaint;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Shell;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> ShellPaint;
	/** Rain round the ship, seen through every window, and rain round whoever stands in it. */
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Veil;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Drops;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> VeilPaint;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> DropsPaint;
	UPROPERTY(Transient) TObjectPtr<class UAudioComponent> Patter;
	TArray<TWeakObjectPtr<AActor>> Hidden;
	TArray<FCloud> Clouds, Rocks;
	TArray<TArray<FTransform>> Rows;
	FVector Middle = FVector::ZeroVector;
	/** How far the sky has come, cm along world Y. */
	double Come = 0.;
	/** The same for the streaks in the white, which move in real flight too. */
	double Rush = 0.;
	/** From where the wind comes, and how far the clouds have grown since the ship is there. */
	double Way = 1.;
	float Grown = 0.f, SinceLand = 0.f;
	/** Where the water lies while the sky moves, cm. */
	double Level = 0.;
	/** s over the sea on this leg, and which part of the weather has been told already. */
	float AtSea = 0.f, Leg = 0.f;
	int32 Told = -1;
	float Gloom = 0.f, Flash = 0.f, ToFlash = 12.f, ToRoll = -1.f, Wet = 0.f, SinceRoof = 1.f, Falls = 0.f;
	/** Where in the lid the lightning is, metres from the eye. */
	FVector2D FlashAt = FVector2D(3000., 0.);
	bool bOpen = false;
	bool bParked = false;
	bool bLaid = false;
};
