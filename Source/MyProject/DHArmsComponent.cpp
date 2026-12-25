#include "DHArmsComponent.h"

#include "AnimationRuntime.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DHCombatComponent.h"
#include "DHFightComponent.h"
#include "DHMoveSet.h"
#include "DHWeaponData.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Character.h"

UDHArmsComponent::UDHArmsComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PrePhysics;
}

void UDHArmsComponent::BeginPlay()
{
	Super::BeginPlay();
	Body = Cast<ACharacter>(GetOwner());
	if (!Body || !Body->GetMesh())
	{
		return;
	}
	for (int32 i = 0; i < Carried.Num(); ++i)
	{
		Hang(i);
	}
	Show();
}

void UDHArmsComponent::Hang(int32 Slot)
{
	Parts.SetNum(FMath::Max(Parts.Num(), Carried.Num()));
	Settling.SetNum(Parts.Num());
	while (Used.Num() < Parts.Num())
	{
		Used.Add(-Used.Num());
	}
	const UDHWeaponData* W = Carried[Slot];
	if (!W || !W->Mesh || Parts[Slot])
	{
		return;
	}
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Body, *FString::Printf(TEXT("Weapon%d"), Slot));
	C->SetStaticMesh(W->Mesh);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetGenerateOverlapEvents(false);
	C->SetCanEverAffectNavigation(false);
	// drawn with the figure's outline, like the figure
	C->SetRenderCustomDepth(true);
	C->SetCustomDepthStencilValue(2);
	C->SetupAttachment(Body->GetMesh());
	C->RegisterComponent();
	Parts[Slot] = C;
	Place(Slot, false, false);
}

int32 UDHArmsComponent::Take(UDHWeaponData* Weapon)
{
	const int32 Had = Carried.IndexOfByKey(Weapon);
	if (!Weapon || Had != INDEX_NONE)
	{
		return Had;
	}
	const int32 Slot = Carried.Add(Weapon);
	if (Body && HasBegunPlay())
	{
		Hang(Slot);
		Show();
	}
	return Slot;
}

void UDHArmsComponent::Leave(int32 Count)
{
	if (Count >= Carried.Num())
	{
		return;
	}
	if (Drawn >= Count || Moving >= Count || Want >= Count)
	{
		Phase = EPhase::None;
		bTransit = false;
		Want = Moving = INDEX_NONE;
		StopAct(0.1f);
		Hold(INDEX_NONE);
	}
	for (int32 i = Count; i < Parts.Num(); ++i)
	{
		if (Parts[i])
		{
			Parts[i]->DestroyComponent();
		}
	}
	Carried.SetNum(Count);
	Parts.SetNum(FMath::Min(Parts.Num(), Count));
	Settling.SetNum(Parts.Num());
	Used.SetNum(FMath::Min(Used.Num(), Count));
	Show();
}

void UDHArmsComponent::Show()
{
	for (int32 i = 0; i < Parts.Num(); ++i)
	{
		if (!Parts[i] || !Carried.IsValidIndex(i) || !Carried[i])
		{
			continue;
		}
		bool bSeen = true;
		for (int32 k = 0; k < Parts.Num() && i != Drawn; ++k)
		{
			bSeen &= k == i || k == Drawn || !Parts[k] || Carried[k]->bGun != Carried[i]->bGun || Carried[k]->BackBone != Carried[i]->BackBone || Used[k] < Used[i];
		}
		Parts[i]->SetHiddenInGame(!bSeen, true);
	}
}

void UDHArmsComponent::Place(int32 Slot, bool bInHand, bool bSettle)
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
	const FTransform Was = C->GetComponentTransform();
	C->AttachToComponent(Mesh, FAttachmentTransformRules::SnapToTargetNotIncludingScale, Index != INDEX_NONE ? Bone : NAME_None);
	FSettle& S = Settling[Slot];
	S.To = Rel;
	S.Share = 1.f;
	S.Lift = FVector::ZeroVector;
	S.bLong = false;
	if (!bInHand && C->GetStaticMesh())
	{
		const FBox Box = C->GetStaticMesh()->GetBoundingBox();
		const FVector Size = Box.GetSize();
		const int32 Long = Size.X > Size.Y && Size.X > Size.Z ? 0 : Size.Y > Size.Z ? 1 : 2;
		FVector Axis = FVector::ZeroVector;
		Axis[Long] = 1.;
		Axis = AtRest.TransformVectorNoScale(Axis);
		Axis *= Axis.Z < 0. ? -1. : 1.;
		const double Low = Box.TransformBy(AtRest).Min.Z;
		if (Size[Long] > 70. && Axis.Z > 0.4)
		{
			// upright it turns about where it passes her shoulder, so its upper end stays beside her head; it does not reach below her feet
			const FQuat Turn = FQuat::FindBetweenNormals(Axis, FVector::UpVector);
			const FVector Mid = AtRest.TransformPosition(Box.GetCenter()), Pivot = Mid + Axis * ((148. - Mid.Z) / Axis.Z);
			FTransform Up = AtRest;
			Up.SetRotation(Turn * AtRest.GetRotation());
			Up.SetLocation(Pivot + Turn.RotateVector(AtRest.GetLocation() - Pivot));
			Up.AddToTranslation(FVector(0, 0, FMath::Max(12. - Box.TransformBy(Up).Min.Z, 0.)));
			S.Stand = Index != INDEX_NONE ? Up.GetRelativeTransform(FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref, Index)) : Up;
			S.bLong = true;
		}
		if (Size[Long] > 70. && Axis.Z > 0.4 && Low < 96.)
		{
			S.Lift = FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref, FMath::Max(Index, 0)).InverseTransformVectorNoScale(Axis * FMath::Min((96. - Low) / Axis.Z, 75.));
		}
	}
	if (bSettle && SettleTime > 0.f)
	{
		// The hand closes on it where the clip was drawn to find it, and the body may be a little elsewhere: a leg in mid stride
		// carries the holster with it. It goes the rest of the way in a moment rather than at once
		S.From = Was.GetRelativeTransform(Mesh->GetSocketTransform(Index != INDEX_NONE ? Bone : NAME_None));
		S.From.SetScale3D(Rel.GetScale3D());
		S.Share = 0.f;
	}
	C->SetRelativeTransform(S.Share < 1.f ? S.From : Rel);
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
	Want = Slot;
	return true;
}

void UDHArmsComponent::Stow()
{
	Want = Moving = INDEX_NONE;
	Phase = EPhase::None;
	bTransit = false;
	StopAct(0.1f);
	if (Drawn != INDEX_NONE)
	{
		Place(Drawn, false, true);
		Hold(INDEX_NONE);
	}
}

UStaticMeshComponent* UDHArmsComponent::Rob()
{
	const int32 Slot = Drawn;
	if (!Parts.IsValidIndex(Slot) || !Parts[Slot] || !Carried.IsValidIndex(Slot))
	{
		return nullptr;
	}
	Want = Moving = INDEX_NONE;
	Phase = EPhase::None;
	bTransit = false;
	StopAct(0.1f);
	UStaticMeshComponent* C = Parts[Slot];
	Hold(INDEX_NONE);
	Parts[Slot] = nullptr;
	Carried[Slot] = nullptr;
	C->SetHiddenInGame(false, true);
	return C;
}

bool UDHArmsComponent::Cycle(int32 Step)
{
	const int32 Count = Carried.Num() + 1;
	return Draw(((Want + 1 + Step) % Count + Count) % Count - 1);
}

// ---------------------------------------------------------------------------------------------- clips over the upper body
bool UDHArmsComponent::Play(const UDHWeaponData* Weapon, const TCHAR* Name, float Blend)
{
	const UDHFightComponent* Fight = GetOwner() ? GetOwner()->FindComponentByClass<UDHFightComponent>() : nullptr;
	const UDHMoveSet* Set = Fight ? Fight->GetMoves() : nullptr;
	const FDHMove* M = Set && Weapon ? Set->Find(FName(*(Weapon->Prefix.ToString() + Name))) : nullptr;
	if (!M || !M->Clip)
	{
		return false;
	}
	Upper[1] = Upper[0];
	Upper[0] = FDHUpperPose();
	Upper[0].Move = M;
	InRate = 1.f / FMath::Max(Blend, 0.01f);
	bOut = false;
	Acting = FName(Name);
	return true;
}

bool UDHArmsComponent::Act(FName Name, float Blend)
{
	if (Phase != EPhase::None || !GetWeapon() || !Play(GetWeapon(), *Name.ToString(), Blend))
	{
		return false;
	}
	bTransit = false;
	return true;
}

void UDHArmsComponent::StopAct(float Blend)
{
	if (Upper[0].Move && !bOut)
	{
		bOut = true;
		OutRate = 1.f / FMath::Max(Blend, 0.01f);
	}
}

float UDHArmsComponent::ActTime(FName Name) const
{
	return Upper[0].Move && !bOut && Acting == Name ? Upper[0].Time : -1.f;
}

// ---------------------------------------------------------------------------------------------- from its place into the hand, and back
void UDHArmsComponent::Hold(int32 Slot)
{
	Drawn = Slot;
	if (Used.IsValidIndex(Slot))
	{
		Used[Slot] = ++Uses;
	}
	Show();
	const UDHWeaponData* W = GetWeapon();
	if (UDHFightComponent* Fight = GetOwner()->FindComponentByClass<UDHFightComponent>())
	{
		Fight->SetStyle(W ? W->Prefix : NAME_None);
	}
	OnDrawn.Broadcast(Drawn, W);
}

void UDHArmsComponent::Reach()
{
	if (Drawn != INDEX_NONE)
	{
		Phase = EPhase::Away;
		bTransit = Play(Carried[Drawn], TEXT("Holster"), 0.1f);
	}
	else
	{
		Moving = Want;
		Phase = EPhase::Take;
		// straight after putting another away the hand does not stop on the way: one reach flows into the next
		bTransit = Play(Carried[Moving], TEXT("Draw"), Upper[0].Move ? 0.2f : 0.12f);
	}
}

void UDHArmsComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	const float WasUpright = Upright;
	Upright = FMath::FInterpConstantTo(Upright, bUpright ? 1.f : 0.f, DeltaTime, 1.f / 0.35f);
	for (int32 i = 0; i < Settling.Num(); ++i)
	{
		FSettle& S = Settling[i];
		const auto Stood = [&](FTransform& T)
		{
			if (S.bLong && Upright > 0.f)
			{
				const FTransform Hangs = T;
				T.Blend(Hangs, S.Stand, FMath::SmoothStep(0.f, 1.f, Upright));
			}
		};
		if (S.Share < 1.f && Parts[i])
		{
			S.Share = FMath::Min(S.Share + DeltaTime / FMath::Max(SettleTime, 0.01f), 1.f);
			FTransform T;
			T.Blend(S.From, S.To, FMath::SmoothStep(0.f, 1.f, S.Share));
			T.AddToTranslation(S.Lift * Seated);
			Stood(T);
			Parts[i]->SetRelativeTransform(T);
		}
		else if (Parts[i] && ((Seated != WasSeated && !S.Lift.IsNearlyZero()) || (Upright != WasUpright && S.bLong)))
		{
			FTransform T = S.To;
			T.AddToTranslation(S.Lift * Seated);
			Stood(T);
			Parts[i]->SetRelativeTransform(T);
		}
	}
	WasSeated = Seated;
	if (Upper[1].Move)
	{
		Upper[1].Time = FMath::Min(Upper[1].Time + DeltaTime, Upper[1].Move->Length);
		Upper[1].Weight -= DeltaTime * InRate;
		if (Upper[1].Weight <= 0.f)
		{
			Upper[1] = FDHUpperPose();
		}
	}
	if (Upper[0].Move)
	{
		Upper[0].Time = FMath::Min(Upper[0].Time + DeltaTime * ActRate, Upper[0].Move->Length);
		if (bOut)
		{
			Upper[0].Weight -= DeltaTime * OutRate;
			if (Upper[0].Weight <= 0.f)
			{
				Upper[0] = FDHUpperPose();
				Acting = NAME_None;
				bOut = false;
			}
		}
		else
		{
			Upper[0].Weight = FMath::Min(Upper[0].Weight + DeltaTime * InRate, 1.f);
			if (Upper[0].Time >= Upper[0].Move->Length - 0.14f)
			{
				// the clip ends as she carries the weapon: the last of it gives way to that
				StopAct(0.16f);
			}
		}
	}

	const bool bFree = CanChange();
	if (Phase == EPhase::None)
	{
		if (Want != Drawn && bFree)
		{
			Reach();
		}
		return;
	}
	// The weapon changes hands at the moment the clip says the hand has it. Thrown off her feet in the middle of it, or with no
	// clip drawn for it, it is where it was going at once
	const bool bWaiting = bTransit && Upper[0].Move && !bOut;
	if (bFree && bWaiting && Upper[0].Time < Upper[0].Move->Mark(TEXT("take")))
	{
		return;
	}
	if (Phase == EPhase::Away)
	{
		Place(Drawn, false, bFree);
		Hold(INDEX_NONE);
		if (!bFree)
		{
			Want = INDEX_NONE;
		}
	}
	else
	{
		Place(Moving, true, bFree);
		Hold(Moving);
		if (!bFree)
		{
			Want = Moving;
		}
	}
	Phase = EPhase::None;
	bTransit = false;
	if (!bFree)
	{
		StopAct(0.1f);
	}
}
