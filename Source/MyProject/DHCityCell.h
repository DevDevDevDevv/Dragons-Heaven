// One block of the city: every house, lamp and jar in it as instances of a few meshes, so that a whole quarter costs a handful of draws.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DHCityCell.generated.h"

class UInstancedStaticMeshComponent;
class UStaticMesh;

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
