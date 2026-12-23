#include "DHCivilian.h"

#include "DHCrowdSubsystem.h"
#include "Animation/AnimSequence.h"
#include "Animation/AttributesRuntime.h"
#include "Animation/AnimationPoseData.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"

void FDHCivilProxy::PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);
	if (const UDHCivilAnimInstance* A = Cast<UDHCivilAnimInstance>(InAnimInstance))
	{
		S = A->Pose;
	}
}

bool FDHCivilProxy::Evaluate(FPoseContext& Output)
{
	const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
	Output.ResetToRefPose();
	const auto Sample = [&](int32 I, FCompactPose& P)
	{
		P.SetBoneContainer(&Bones);
		P.ResetToRefPose();
		if (S.Clip[I])
		{
			FBlendedCurve Curve;
			Curve.InitFrom(Bones);
			UE::Anim::FStackAttributeContainer Attributes;
			FAnimationPoseData Data(P, Curve, Attributes);
			S.Clip[I]->GetAnimationPose(Data, FAnimExtractContext(static_cast<double>(FMath::Clamp(S.Time[I], 0.f, S.Clip[I]->GetPlayLength())), false, FDeltaTimeRecord(), true));
		}
	};
	FCompactPose A;
	Sample(0, A);
	if (S.Blend < 0.999f && S.Clip[1])
	{
		FCompactPose B;
		Sample(1, B);
		for (const FCompactPoseBoneIndex I : A.ForEachBoneIndex())
		{
			FTransform T;
			T.Blend(B[I], A[I], S.Blend);
			A[I] = T;
		}
	}
	if (FMath::Abs(S.Yaw) + FMath::Abs(S.Pitch) > 0.5f)
	{
		// the neck takes a third of the turn, the head the rest; both about the upright axes of the whole figure
		const FReferenceSkeleton& Ref = Bones.GetReferenceSkeleton();
		const TPair<FName, float> Share[] = {{FName(TEXT("neck_01")), 0.35f}, {FName(TEXT("head")), 0.65f}};
		for (const TPair<FName, float>& K : Share)
		{
			const int32 Mesh = Ref.FindBoneIndex(K.Key);
			const FCompactPoseBoneIndex I = Mesh != INDEX_NONE ? Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Mesh)) : FCompactPoseBoneIndex(INDEX_NONE);
			if (!I.IsValid())
			{
				continue;
			}
			FQuat Above = FQuat::Identity;
			for (FCompactPoseBoneIndex Q = Bones.GetParentBoneIndex(I); Q.IsValid(); Q = Bones.GetParentBoneIndex(Q))
			{
				Above = A[Q].GetRotation() * Above;
			}
			// the figure looks along +X in its own space
			const FQuat Turn = FRotator(S.Pitch * K.Value, S.Yaw * K.Value, 0).Quaternion();
			A[I].SetRotation((Above.Inverse() * Turn * Above * A[I].GetRotation()).GetNormalized());
		}
	}
	Output.Pose = A;
	return true;
}

ADHCivilian::ADHCivilian()
{
	PrimaryActorTick.bCanEverTick = false;
	Body = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Body"));
	Body->InitCapsuleSize(26.f, 84.f);
	// shots and blows notice them; nobody is stopped by them, the crowd makes room by itself
	Body->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Body->SetCollisionObjectType(ECC_WorldDynamic);
	Body->SetCollisionResponseToAllChannels(ECR_Ignore);
	Body->SetCanEverAffectNavigation(false);
	RootComponent = Body;
	for (int32 I = 0; I < FDHCivilLook::MaxPieces; ++I)
	{
		USkeletalMeshComponent* M = CreateDefaultSubobject<USkeletalMeshComponent>(*FString::Printf(TEXT("Part%d"), I));
		M->SetupAttachment(I ? static_cast<USceneComponent*>(Parts[0].Get()) : static_cast<USceneComponent*>(Body.Get()));
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		M->SetGenerateOverlapEvents(false);
		M->SetCanEverAffectNavigation(false);
		M->bRenderCustomDepth = true;
		M->CustomDepthStencilValue = 2;
		M->bReceivesDecals = false;
		if (I)
		{
			M->SetLeaderPoseComponent(Parts[0]);
			M->bUseAttachParentBound = true;
			M->PrimaryComponentTick.bStartWithTickEnabled = false;
		}
		else
		{
			M->SetRelativeLocation(FVector(0, 0, -84.f));
			M->SetAnimationMode(EAnimationMode::AnimationBlueprint);
			M->SetAnimInstanceClass(UDHCivilAnimInstance::StaticClass());
			M->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
			M->bEnableUpdateRateOptimizations = true;
			// the face alone is small: what is drawn is a whole person
			M->SetBoundsScale(1.6f);
		}
		Parts.Add(M);
	}
	SetActorHiddenInGame(true);
}

void ADHCivilian::Wear(const UDHCivilKit& Kit, const FDHCivilLook& Look, int32 InPerson)
{
	Person = InPerson;
	Parts[0]->SetRelativeLocation(FVector(0, 0, -84.f));
	Parts[0]->SetRelativeScale3D(Look.Scale);
	for (int32 I = 0; I < Parts.Num(); ++I)
	{
		USkeletalMesh* M = I < Look.Num && Kit.Pieces.IsValidIndex(Look.Piece[I]) ? Kit.Pieces[Look.Piece[I]].Mesh.Get() : nullptr;
		Parts[I]->SetSkeletalMeshAsset(M);
		Parts[I]->SetVisibility(M != nullptr);
		if (M)
		{
			for (int32 D = 0; D < FDHCivilLook::NumData; ++D)
			{
				Parts[I]->SetCustomPrimitiveDataFloat(D, Look.Data[D]);
			}
			if (I)
			{
				Parts[I]->SetLeaderPoseComponent(Parts[0], true);
			}
		}
		Parts[I]->SetComponentTickEnabled(I == 0);          // the face leads; clothes and hair only follow, and need no tick of their own
	}
	SetActorHiddenInGame(false);
	Body->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
}

void ADHCivilian::Release()
{
	Person = -1;
	Parts[0]->SetComponentTickEnabled(false);
	SetActorHiddenInGame(true);
	Body->SetCollisionResponseToAllChannels(ECR_Ignore);
	bStops = false;
}

void ADHCivilian::Play(const UDHCivilKit& Kit, EDHCivilClip Clip, float Time, EDHCivilClip Was, float WasTime, float Blend, float HeadYaw, float HeadPitch)
{
	if (UDHCivilAnimInstance* A = Cast<UDHCivilAnimInstance>(Parts[0]->GetAnimInstance()))
	{
		A->Pose.Clip[0] = Kit.Clips[int32(Clip)];
		A->Pose.Clip[1] = Kit.Clips[int32(Was)];
		A->Pose.Time[0] = Time;
		A->Pose.Time[1] = WasTime;
		A->Pose.Blend = Blend;
		A->Pose.Yaw = HeadYaw;
		A->Pose.Pitch = HeadPitch;
	}
}

float ADHCivilian::TakeDamage(float, const FDamageEvent&, AController*, AActor*)
{
	// nobody here is hurt; they run
	if (UDHCrowdSubsystem* C = GetWorld()->GetSubsystem<UDHCrowdSubsystem>())
	{
		C->Alarm(GetActorLocation(), 2500.f);
	}
	return 0.f;
}

void ADHCivilian::SetDetail(int32 Level)
{
	if (Level != Detail)
	{
		Detail = Level;
		for (USkeletalMeshComponent* M : Parts)
		{
			M->SetForcedLOD(Level + 1);
		}
	}
}

void ADHCivilian::SetSolid(bool bSolid)
{
	if (bSolid != bStops)
	{
		bStops = bSolid;
		Body->SetCollisionResponseToChannel(ECC_Pawn, bSolid ? ECR_Block : ECR_Ignore);
	}
}
