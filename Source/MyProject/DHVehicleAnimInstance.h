#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "DHVehicleAnimInstance.generated.h"

/** A hydraulic cylinder: the barrel bone and the rod bone always point at each other. */
USTRUCT(BlueprintType)
struct FDHCylinder
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle") FName Barrel;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle") FName Rod;
};

struct FDHBoneMove
{
	FQuat Rotation = FQuat::Identity;
	FVector Offset = FVector::ZeroVector;
};

struct FDHVehicleAnimProxy : public FAnimInstanceProxy
{
	using FAnimInstanceProxy::FAnimInstanceProxy;
	virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
	virtual bool Evaluate(FPoseContext& Output) override;

	TMap<FName, FDHBoneMove> Moves;
	TArray<FDHCylinder> Cylinders;
};

/**
 * Drives a machine's bones straight from code: turrets, guns, recoil, fans, suspension arms. The owner calls SetBone
 * each frame; hydraulic cylinders then follow their two ends by themselves. Needs no animation assets.
 */
UCLASS(Transient, Blueprintable)
class MYPROJECT_API UDHVehicleAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	/** Turns a bone about its own head. Axes are the mesh's at rest (X forward, Y right, Z up); parents then carry it along. */
	UFUNCTION(BlueprintCallable, Category = "Vehicle") void SetBone(FName Bone, FRotator Rotation, FVector Offset = FVector::ZeroVector);
	void SetBoneQuat(FName Bone, const FQuat& Rotation, const FVector& Offset = FVector::ZeroVector);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vehicle") TArray<FDHCylinder> Cylinders;

	TMap<FName, FDHBoneMove> Moves;

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FDHVehicleAnimProxy(this); }
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override { delete static_cast<FDHVehicleAnimProxy*>(InProxy); }
};
