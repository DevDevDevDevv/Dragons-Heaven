#include "DHArmsComponent.h"

#include "AnimationRuntime.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DHCombatComponent.h"
#include "DHFightComponent.h"
#include "DHWeaponData.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Character.h"

UDHArmsComponent::UDHArmsComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}

void UDHArmsComponent::BeginPlay()
{
	Super::BeginPlay();
	Body = Cast<ACharacter>(GetOwner());
	if (!Body || !Body->GetMesh())
	{
		return;
	}
	Parts.SetNum(Carried.Num());
	for (int32 i = 0; i < Carried.Num(); ++i)
	{
		const UDHWeaponData* W = Carried[i];
		if (!W || !W->Mesh)
		{
			continue;
		}
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Body, *FString::Printf(TEXT("Weapon%d"), i));
		C->SetStaticMesh(W->Mesh);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetGenerateOverlapEvents(false);
		C->SetCanEverAffectNavigation(false);
		// drawn with the figure's outline, like the figure
		C->SetRenderCustomDepth(true);
		C->SetCustomDepthStencilValue(2);
		C->SetupAttachment(Body->GetMesh());
		C->RegisterComponent();
		Parts[i] = C;
		Place(i, false);
	}
}

void UDHArmsComponent::Place(int32 Slot, bool bInHand)
{
	UStaticMeshComponent* C = Parts.IsValidIndex(Slot) ? Parts[Slot].Get() : nullptr;
	const UDHWeaponData* W = Carried.IsValidIndex(Slot) ? Carried[Slot].Get() : nullptr;
	USkeletalMeshComponent* Mesh = Body ? Body->GetMesh() : nullptr;
	if (!C || !W || !Mesh || !Mesh->GetSkeletalMeshAsset())
	{
		return;
	}
	const FName Bone = bInHand ? W->HandBone : W->BackBone;
	const FReferenceSkeleton& Ref = Mesh->GetSkeletalMeshAsset()->GetRefSkeleton();
	const int32 Index = Ref.FindBoneIndex(Bone);
	// the place is written for the figure at rest: taken into the bone's own space, it goes wherever the bone goes
	const FTransform AtRest = bInHand ? W->InHand : W->OnBack;
	const FTransform Rel = Index != INDEX_NONE ? AtRest.GetRelativeTransform(FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref, Index)) : AtRest;
	C->AttachToComponent(Mesh, FAttachmentTransformRules::SnapToTargetNotIncludingScale, Index != INDEX_NONE ? Bone : NAME_None);
	C->SetRelativeTransform(Rel);
}

const UDHWeaponData* UDHArmsComponent::GetWeapon() const
{
	return Carried.IsValidIndex(Drawn) ? Carried[Drawn].Get() : nullptr;
}

bool UDHArmsComponent::CanChange() const
{
	const UDHCombatComponent* Combat = GetOwner() ? GetOwner()->FindComponentByClass<UDHCombatComponent>() : nullptr;
	const UDHFightComponent* Fight = GetOwner() ? GetOwner()->FindComponentByClass<UDHFightComponent>() : nullptr;
	return (!Combat || Combat->CanMove()) && (!Fight || Fight->CanStep());
}

bool UDHArmsComponent::Draw(int32 Slot)
{
	if (Slot != INDEX_NONE && (!Carried.IsValidIndex(Slot) || !Carried[Slot]))
	{
		return false;
	}
	if (Slot == Drawn)
	{
		return true;
	}
	if (!CanChange())
	{
		return false;
	}
	Place(Drawn, false);
	Drawn = Slot;
	Place(Drawn, true);
	const UDHWeaponData* W = GetWeapon();
	if (UDHFightComponent* Fight = GetOwner()->FindComponentByClass<UDHFightComponent>())
	{
		Fight->SetStyle(W ? W->Prefix : NAME_None);
	}
	OnDrawn.Broadcast(Drawn, W);
	return true;
}

bool UDHArmsComponent::Cycle(int32 Step)
{
	const int32 Count = Carried.Num() + 1;
	return Draw(((Drawn + 1 + Step) % Count + Count) % Count - 1);
}
