// One block of the city: every house, lamp and jar in it as instances of a few meshes, so that a whole quarter costs a handful of draws.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DHCityCell.generated.h"

class UInstancedStaticMeshComponent;
class UStaticMesh;
class UDHCityData;
class UStaticMeshComponent;

UCLASS()
class MYPROJECT_API ADHCityCell : public AActor
{
	GENERATED_BODY()

public:
	ADHCityCell();

	/** For the layout script: one component with all the instances of a mesh. Data holds four numbers for each: the wall's tint and a seed.
	 *  Far: metres at which it is no longer drawn, 0 never. Stencil: how the paint pass draws it (3 city, 2 things). */
	UFUNCTION(BlueprintCallable, Category = "City") UInstancedStaticMeshComponent* AddBatch(UStaticMesh* Mesh, const TArray<FTransform>& At, const TArray<float>& Data, float Far, int32 Stencil, bool bCollide, bool bShadow);
	UFUNCTION(BlueprintCallable, Category = "City") void Clear();
};

/** The tram on its high rail. It runs from one end of the line to the other and waits at every stop. */
UCLASS()
class MYPROJECT_API ADHTram : public AActor
{
	GENERATED_BODY()

public:
	ADHTram();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

	UPROPERTY(EditAnywhere, Category = "City") TObjectPtr<UDHCityData> City;
	UPROPERTY(EditAnywhere, Category = "City") TObjectPtr<UStaticMesh> Car;
	/** Top speed, cm/s. */
	UPROPERTY(EditAnywhere, Category = "City") float Speed = 950.f;
	/** Seconds at a stop. */
	UPROPERTY(EditAnywhere, Category = "City") float Wait = 9.f;
	/** Puts the cars on the rail this far along it, cm. */
	UFUNCTION(BlueprintCallable, Category = "City") void SetAlong(float To);
	UFUNCTION(BlueprintPure, Category = "City") float GetAlong() const { return Along; }
	/** The middle car. */
	void Where(FVector& At, float& Yaw) const;
	float GetPace() const { return Pace; }

private:
	FVector RailAt(float D) const;

	UPROPERTY(VisibleAnywhere, Category = "City") TArray<TObjectPtr<UStaticMeshComponent>> Cars;
	float Along = 1400.f;
	float Pace = 0.f;
	float Rest = 0.f;
	int32 Next = 1;
	int32 Way = 1;
};
