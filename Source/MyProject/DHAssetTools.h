#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "DHAssetTools.generated.h"

class USkeletalMesh;

/** Editor helpers for the import scripts, for settings the engine does not show to Python. */
UCLASS()
class MYPROJECT_API UDHAssetTools : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/** Share of the screen height at which each detail level takes over. */
	UFUNCTION(BlueprintCallable, Category = "Dragon's Heaven") static TArray<float> SetLodScreenSizes(USkeletalMesh* Mesh, const TArray<float>& Sizes);
	/** Places an actor in a running game, for tests and for handing the player a machine. */
	UFUNCTION(BlueprintCallable, Category = "Dragon's Heaven", meta = (WorldContext = "Context")) static AActor* SpawnInPlay(const UObject* Context, TSubclassOf<AActor> Class, const FTransform& At);
};
