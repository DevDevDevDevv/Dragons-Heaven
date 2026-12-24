// The eyes of the Imperial station that are not in anybody's head: light cones that wander over the ground from the towers, and cameras on the
// houses. A cone lights her up for everybody who looks that way (UDHStealthSubsystem::AddLamp), and the man behind it follows her once he has
// had her in it for a moment. A camera needs a while to be sure, longer when she is far off or low. Neither knows where she is: what they
// have seen is the place where they saw it. By day the cones are dark. Both can be switched off by whoever finds the switch.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DHShipPlan.h"
#include "DHStationWatch.generated.h"

class UPointLightComponent;
class USpotLightComponent;
class UStaticMeshComponent;

/** For the saved game. */
USTRUCT()
struct FDHWatchPage
{
	GENERATED_BODY()

	/** Switched off: "lamps", "cameras". */
	UPROPERTY() TArray<FName> Off;
};

UCLASS(ClassGroup = (DragonsHeaven))
class MYPROJECT_API UDHStationWatch : public UActorComponent
{
	GENERATED_BODY()

public:
	UDHStationWatch();
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	/** Puts up what the plan names, on the root of its owner. */
	void Build();
	/** False: nobody is at home; all dark and blind. */
	void SetOnDuty(bool bOn);
	bool IsOff(FName Switch) const { return Off.Contains(Switch); }
	void SetOff(FName Switch, bool bOff);
	/** The cones look round this place of the world for a while, before they go back to their rounds. */
	void LookOver(const FVector& World, float Seconds);

	/** One of them is sure that there is somebody at this place of the world. */
	DECLARE_MULTICAST_DELEGATE_ThreeParams(FOnSaw, FName /*Zone*/, const FVector& /*At*/, bool /*bCamera*/);
	FOnSaw OnSaw;

	FDHWatchPage Write() const { FDHWatchPage P; P.Off = Off.Array(); return P; }
	void Read(const FDHWatchPage& P);
	/** How sure the camera is that is nearest to being sure, 0 to 1: for the mark on the screen. */
	UFUNCTION(BlueprintPure, Category = "DH|Ship") float MostSure() const;
	UFUNCTION(BlueprintPure, Category = "DH|Ship") FString Report() const;

private:
	struct FCone
	{
		FDHSearchlight Def;
		TWeakObjectPtr<USpotLightComponent> Lamp;
		TWeakObjectPtr<UStaticMeshComponent> Beam, Head;
		/** On the ground, in the measures of the station; and how far along its round. */
		FVector Aim = FVector::ZeroVector, Spot = FVector::ZeroVector;
		float Clock = 0.f, Held = 0.f, Lost = 100.f, Busy = 0.f;
		bool bFollows = false;
	};
	struct FEye
	{
		FDHWatchCamera Def;
		TWeakObjectPtr<UStaticMeshComponent> Head;
		TWeakObjectPtr<UPointLightComponent> Lamp;
		float Clock = 0.f, Yaw = 0.f, Sure = 0.f, Rest = 0.f;
		bool bSees = false;
	};
	USceneComponent* Base() const;
	void Cones(float Dt);
	void Eyes(float Dt);
	/** Where of her body it can see anything from there, 0 to 1. */
	float Share(const FVector& From) const;
	static FVector2D Round(const TArray<FVector2D>& Path, float Turn);

	TArray<FCone> All;
	TArray<FEye> Watching;
	TSet<FName> Off;
	bool bActive = true, bBuilt = false;
};
