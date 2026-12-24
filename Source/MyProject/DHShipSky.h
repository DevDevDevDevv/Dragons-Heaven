// What is seen from the airship: clouds that stand over the northern mountains, the bank of white it flies into, and the sea behind it. As long as the
// ship really moves the clouds stand still. When it is parked they come towards it, and with them the sea; the land is not drawn meanwhile.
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

private:
	struct FCloud
	{
		FVector At;
		FVector Size;
		float Yaw;
		int32 Kind;
		/** The end of the lane, never reached: only while the ship really moves. */
		bool bEnd = false;
	};
	void Lay();
	void HideLand(bool bHide);

	UPROPERTY(Transient) TObjectPtr<AActor> Host;
	UPROPERTY(Transient) TArray<TObjectPtr<UInstancedStaticMeshComponent>> Heaps;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Isles;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Sea;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Shell;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> SeaPaint;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> ShellPaint;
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
	bool bParked = false;
	bool bLaid = false;
};
