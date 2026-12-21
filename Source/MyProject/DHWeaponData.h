#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "DHWeaponData.generated.h"

class UStaticMesh;

/**
 * One thing a person carries to fight with: what it looks like, where it sits in the hand and where it hangs when it is put
 * away, and which moves go with it. The places are written for the figure standing at rest, in the space of its mesh, so one
 * weapon serves everyone built on the same skeleton. Content/Python/dh_weapon.py fills them from the numbers the tools write.
 */
UCLASS(BlueprintType)
class MYPROJECT_API UDHWeaponData : public UDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") FText DisplayName;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") TObjectPtr<UStaticMesh> Mesh;

	/** The bone that carries it when it is drawn, and where the mesh is when the figure stands at rest. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") FName HandBone = TEXT("hand_grip_r");
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") FTransform InHand;
	/** The same for when it is put away. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") FName BackBone = TEXT("spine_03");
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") FTransform OnBack;

	/** Moves drawn for this weapon carry this before their name: with "Hook_", a light blow is Hook_Light_1. A move the weapon
	 *  has none of its own for is done as with bare hands. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") FName Prefix;
};
