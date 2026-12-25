#include "DHPhysiqueComponent.h"

#include "DHAirship.h"

#include "AnimationRuntime.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "DHCombatComponent.h"
#include "DHVitalsComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "PhysicalMaterials/PhysicalMaterial.h"
#include "PhysicsEngine/BodyInstance.h"
#include "PhysicsEngine/ConstraintInstance.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "PhysicsEngine/PhysicsConstraintTemplate.h"
#include "PhysicsEngine/SkeletalBodySetup.h"

namespace
{
	enum class EJoint : uint8 { None, Spine, Neck, Shoulder, Elbow, Wrist, Hip, Knee, Ankle };

	struct FPart
	{
		const TCHAR* Bone;
		const TCHAR* Parent;
		/** The bone the capsule runs to; none, and A and B say where it lies on the figure at rest (ahead, right, up). */
		const TCHAR* To;
		FVector A, B;
		float Radius;
		/** What such a part of a person weighs, in kg, before the chain is evened out. */
		float Mass;
		EJoint Joint;
	};

	const FPart Parts[] = {
		{TEXT("pelvis"), nullptr, nullptr, FVector(-1, -7, 95), FVector(-1, 7, 95), 11.f, 11.f, EJoint::None},
		{TEXT("spine_02"), TEXT("pelvis"), nullptr, FVector(-1, -5, 116), FVector(-1, 5, 116), 10.5f, 10.f, EJoint::Spine},
		{TEXT("spine_03"), TEXT("spine_02"), nullptr, FVector(-1, -7.5, 132), FVector(-1, 7.5, 132), 11.5f, 14.f, EJoint::Spine},
		{TEXT("neck_01"), TEXT("spine_03"), nullptr, FVector(-1, 0, 154), FVector(0, 0, 161), 9.5f, 5.f, EJoint::Neck},
		{TEXT("upperarm_l"), TEXT("spine_03"), TEXT("lowerarm_l"), FVector::ZeroVector, FVector::ZeroVector, 5.2f, 2.f, EJoint::Shoulder},
		{TEXT("lowerarm_l"), TEXT("upperarm_l"), TEXT("hand_l"), FVector::ZeroVector, FVector::ZeroVector, 4.4f, 1.4f, EJoint::Elbow},
		{TEXT("hand_l"), TEXT("lowerarm_l"), nullptr, FVector::ZeroVector, FVector::ZeroVector, 3.6f, .6f, EJoint::Wrist},
		{TEXT("upperarm_r"), TEXT("spine_03"), TEXT("lowerarm_r"), FVector::ZeroVector, FVector::ZeroVector, 5.2f, 2.f, EJoint::Shoulder},
		{TEXT("lowerarm_r"), TEXT("upperarm_r"), TEXT("hand_r"), FVector::ZeroVector, FVector::ZeroVector, 4.4f, 1.4f, EJoint::Elbow},
		{TEXT("hand_r"), TEXT("lowerarm_r"), nullptr, FVector::ZeroVector, FVector::ZeroVector, 3.6f, .6f, EJoint::Wrist},
		{TEXT("thigh_l"), TEXT("pelvis"), TEXT("calf_l"), FVector::ZeroVector, FVector::ZeroVector, 7.5f, 8.f, EJoint::Hip},
		{TEXT("calf_l"), TEXT("thigh_l"), TEXT("foot_l"), FVector::ZeroVector, FVector::ZeroVector, 5.6f, 3.5f, EJoint::Knee},
		{TEXT("foot_l"), TEXT("calf_l"), TEXT("ball_l"), FVector::ZeroVector, FVector::ZeroVector, 4.f, 1.f, EJoint::Ankle},
		{TEXT("thigh_r"), TEXT("pelvis"), TEXT("calf_r"), FVector::ZeroVector, FVector::ZeroVector, 7.5f, 8.f, EJoint::Hip},
		{TEXT("calf_r"), TEXT("thigh_r"), TEXT("foot_r"), FVector::ZeroVector, FVector::ZeroVector, 5.6f, 3.5f, EJoint::Knee},
		{TEXT("foot_r"), TEXT("calf_r"), TEXT("ball_r"), FVector::ZeroVector, FVector::ZeroVector, 4.f, 1.f, EJoint::Ankle},
	};

	/** Two limbs whose skins come this close at rest are never tried against each other, in cm. */
	constexpr float RestGap = 2.f;

	/** Turns the way From points onto To, both taken at rest. */
	FQuat Onto(const FVector& From, const FVector& To)
	{
		return FQuat::FindBetweenNormals(From.GetSafeNormal(), To.GetSafeNormal());
	}
}

UDHPhysiqueComponent::UDHPhysiqueComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PrePhysics;
}

void UDHPhysiqueComponent::BeginPlay()
{
	Super::BeginPlay();
	Body = Cast<ACharacter>(GetOwner());
	Mesh = Body ? Body->GetMesh() : nullptr;
	Vitals = UDHVitalsComponent::Of(GetOwner());
	if (Vitals)
	{
		Vitals->OnHit.AddDynamic(this, &UDHPhysiqueComponent::Struck);
	}
	if (Mesh)
	{
		// the walker is brought to where the body lies before the figure is posed: the pose is worked out from where the walker is
		Mesh->AddTickPrerequisiteComponent(this);
	}
}

// ---------------------------------------------------------------------------------------------- building the body
int32 UDHPhysiqueComponent::Find(FName Bone) const
{
	return Limbs.IndexOfByPredicate([Bone](const FLimb& L) { return L.Bone == Bone; });
}

bool UDHPhysiqueComponent::Under(int32 Limb, int32 Root) const
{
	for (; Limb != INDEX_NONE; Limb = Limbs[Limb].Parent)
	{
		if (Limb == Root)
		{
			return true;
		}
	}
	return false;
}

UPhysicsAsset* UDHPhysiqueComponent::Make(const USkeletalMesh* Skin)
{
	const FReferenceSkeleton& Ref = Skin->GetRefSkeleton();
	const auto RestOf = [&Ref](FName Bone, FTransform& Out)
	{
		const int32 I = Ref.FindBoneIndex(Bone);
		if (I != INDEX_NONE)
		{
			Out = FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref, I);
		}
		return I != INDEX_NONE;
	};
	Limbs.Reset();
	for (const FPart& P : Parts)
	{
		FLimb L;
		L.Bone = P.Bone;
		if (!RestOf(L.Bone, L.Rest))
		{
			Limbs.Reset();
			return nullptr;		// not on her skeleton
		}
		L.Parent = P.Parent ? Find(P.Parent) : INDEX_NONE;
		L.Radius = P.Radius;
		L.Mass = P.Mass;
		FVector A = P.A, B = P.B;
		if (P.To)
		{
			FTransform End;
			if (!RestOf(P.To, End))
			{
				Limbs.Reset();
				return nullptr;
			}
			A = L.Rest.GetLocation();
			B = End.GetLocation();
			if (P.Joint == EJoint::Ankle)
			{
				// from the heel to the toes, along the ground
				A = FVector(A.X - 2.f, A.Y, P.Radius + 0.3f);
				B = FVector(B.X + 4.f, B.Y, P.Radius + 0.3f);
			}
			else
			{
				const FVector Along = (B - A).GetSafeNormal() * P.Radius * 0.6f;
				A += Along;
				B -= Along;
			}
		}
		else if (P.Joint == EJoint::Wrist)
		{
			A = L.Rest.GetLocation();
			const FVector Along = (A - Limbs[L.Parent].Rest.GetLocation()).GetSafeNormal();
			B = A + Along * 11.f;
			A += Along * 3.f;
		}
		L.A = L.Rest.InverseTransformPosition(A);
		L.B = L.Rest.InverseTransformPosition(B);
		Limbs.Add(L);
	}

	// ---- Jolt's rule for a chain that holds (RagdollSettings::Stabilize): a child weighs between 0.8 and 1.2 times its parent, and the
	// whole weighs what it weighed. A light parent between heavy children is what makes joints stretch and shiver
	{
		TArray<float> Ratio;
		Ratio.Init(1.f, Limbs.Num());
		float Total = 0.f, Sum = 0.f;
		for (int32 i = 0; i < Limbs.Num(); ++i)
		{
			if (Limbs[i].Parent != INDEX_NONE)
			{
				Ratio[i] = Ratio[Limbs[i].Parent] * FMath::Clamp(Limbs[i].Mass / Limbs[Limbs[i].Parent].Mass, 0.8f, 1.2f);
			}
			Total += Limbs[i].Mass;
			Sum += Ratio[i];
		}
		for (int32 i = 0; i < Limbs.Num(); ++i)
		{
			Limbs[i].Mass = Ratio[i] * Total / Sum;
		}
	}

	UPhysicsAsset* PA = NewObject<UPhysicsAsset>(this, NAME_None, RF_Transient);
	UPhysicalMaterial* Cloth = NewObject<UPhysicalMaterial>(PA);
	Cloth->Friction = 0.85f;
	Cloth->Restitution = 0.02f;
	for (const FLimb& L : Limbs)
	{
		USkeletalBodySetup* S = NewObject<USkeletalBodySetup>(PA, NAME_None, RF_Transient);
		S->BoneName = L.Bone;
		S->PhysicsType = PhysType_Default;
		S->CollisionTraceFlag = CTF_UseSimpleAsComplex;
		S->PhysMaterial = Cloth;
		FKSphylElem Capsule(L.Radius, FVector::Dist(L.A, L.B));
		Capsule.Center = (L.A + L.B) * 0.5f;
		Capsule.Rotation = FRotationMatrix::MakeFromZ(L.B - L.A).Rotator();
		S->AggGeom.SphylElems.Add(Capsule);
		FBodyInstance& D = S->DefaultInstance;
		D.SetMassOverride(L.Mass, true);
		D.LinearDamping = 0.05f;
		D.AngularDamping = 0.25f;
		// a thin limb thrown fast would pass through the ground between two steps: its way is swept
		D.bUseCCD = true;
		D.SetCollisionProfileName(UCollisionProfile::CustomCollisionProfileName);
		D.SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics, false);
		S->CreatePhysicsMeshes();
		PA->SkeletalBodySetups.Add(S);
	}
	PA->UpdateBodySetupIndexMap();
	PA->UpdateBoundsBodiesArray();

	for (int32 i = 0; i < Limbs.Num(); ++i)
	{
		const FLimb& L = Limbs[i];
		for (int32 j = i + 1; j < Limbs.Num(); ++j)
		{
			// limbs that are joined, or that lie against each other at rest, do not push each other apart
			const FLimb& M = Limbs[j];
			FVector P, Q;
			FMath::SegmentDistToSegment(L.Rest.TransformPosition(L.A), L.Rest.TransformPosition(L.B), M.Rest.TransformPosition(M.A), M.Rest.TransformPosition(M.B), P, Q);
			if (M.Parent == i || FVector::Dist(P, Q) < L.Radius + M.Radius + RestGap)
			{
				PA->DisableCollision(i, j);
			}
		}
		if (L.Parent == INDEX_NONE)
		{
			continue;
		}
		// ---- the joint. Its X is the line of the limb, about which it twists; about Z it swings in Swing1 and about Y in Swing2. A joint that
		// opens further one way than the other is given its middle: that is where the two frames lie on one another
		const FLimb& Up = Limbs[L.Parent];
		const FVector Here = L.Rest.GetLocation();
		const float Side = Here.Y < 0.f ? -1.f : 1.f;
		const auto Next = [&]() { return L.Rest.TransformPosition(L.B) - Here; };
		FVector X = Next().GetSafeNormal(), Z = FVector::RightVector;
		FQuat Middle = FQuat::Identity;
		float Swing1 = 20.f, Swing2 = 20.f, Twist = 15.f;
		switch (Parts[i].Joint)
		{
		case EJoint::Spine:
			X = FVector::UpVector;
			Middle = FQuat(FVector::RightVector, FMath::DegreesToRadians(10.f));
			Swing1 = 18.f;
			Swing2 = 14.f;
			Twist = 20.f;
			break;
		case EJoint::Neck:
			X = FVector::UpVector;
			Middle = FQuat(FVector::RightVector, FMath::DegreesToRadians(-6.f));
			Swing1 = 38.f;
			Swing2 = 35.f;
			Twist = 60.f;
			break;
		case EJoint::Shoulder:
			// the arm's middle is out before her and a little down; from there it goes nearly everywhere but far behind the back
			Middle = Onto(X, FVector(0.75f, 0.6f * Side, -0.35f));
			Z = FVector::UpVector;
			Swing1 = 88.f;
			Swing2 = 88.f;
			Twist = 85.f;
			break;
		case EJoint::Elbow:
			{
				// it opens straight and closes to the shoulder; the forearm turns the hand over
				const FVector U = (Here - Up.Rest.GetLocation()).GetSafeNormal();
				Z = FVector::CrossProduct(U, X).GetSafeNormal();
				const float Bent = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(U | X, -1.f, 1.f)));
				Middle = FQuat(Z, FMath::DegreesToRadians(70.f - Bent));
				Swing1 = 74.f;
				Swing2 = 10.f;
				Twist = 85.f;
			}
			break;
		case EJoint::Wrist:
			Z = FVector::UpVector;
			Swing1 = 45.f;
			Swing2 = 55.f;
			Twist = 20.f;
			break;
		case EJoint::Hip:
			Middle = FQuat(FVector::RightVector, FMath::DegreesToRadians(-52.f)) * FQuat(FVector::ForwardVector, FMath::DegreesToRadians(-10.f * Side));
			Swing1 = 62.f;
			Swing2 = 38.f;
			Twist = 40.f;
			break;
		case EJoint::Knee:
			Middle = FQuat(FVector::RightVector, FMath::DegreesToRadians(62.f));
			Swing1 = 69.f;
			Swing2 = 6.f;
			Twist = 12.f;
			break;
		case EJoint::Ankle:
			Swing1 = 38.f;
			Swing2 = 18.f;
			Twist = 18.f;
			break;
		default:
			break;
		}
		const FQuat Frame = FRotationMatrix::MakeFromXZ(X, Z).ToQuat();
		UPhysicsConstraintTemplate* T = NewObject<UPhysicsConstraintTemplate>(PA, NAME_None, RF_Transient);
		FConstraintInstance& C = T->DefaultInstance;
		C.JointName = L.Bone;
		C.ConstraintBone1 = L.Bone;
		C.ConstraintBone2 = Up.Bone;
		C.SetRefFrame(EConstraintFrame::Frame1, FTransform(Frame, Here).GetRelativeTransform(L.Rest));
		C.SetRefFrame(EConstraintFrame::Frame2, FTransform(Middle * Frame, Here).GetRelativeTransform(Up.Rest));
		C.SetLinearLimits(LCM_Locked, LCM_Locked, LCM_Locked, 0.f);
		C.SetAngularSwing1Limit(ACM_Limited, Swing1);
		C.SetAngularSwing2Limit(ACM_Limited, Swing2);
		C.SetAngularTwistLimit(ACM_Limited, Twist);
		C.SetSoftSwingLimitParams(false, 0.f, 0.f, 0.f, 1.f);
		C.SetSoftTwistLimitParams(false, 0.f, 0.f, 0.f, 1.f);
		C.SetDisableCollision(true);
		C.SetAngularDriveMode(EAngularDriveMode::SLERP);
		C.SetOrientationDriveSLERP(true);
		C.SetAngularVelocityDriveSLERP(true);
		C.SetAngularDriveParams(1.f, 1.f, 0.f);
#if WITH_EDITOR
		// in the editor a joint is made from its template's default profile, not from the template itself: without this it has no limits and no motors
		T->SetDefaultProfile(C);
#endif
		PA->ConstraintSetup.Add(T);
	}
	return PA;
}

/** The other half of Jolt's rule: what hangs on a limb is felt in how hard the limb is to turn, up to twice its own. */
void UDHPhysiqueComponent::Steady()
{
	TArray<float> Hung;
	Hung.Init(0.f, Limbs.Num());
	for (int32 i = Limbs.Num() - 1; i >= 0; --i)
	{
		FBodyInstance* B = Mesh->GetBodyInstance(Limbs[i].Bone);
		if (!B)
		{
			continue;
		}
		const FVector Own = B->GetBodyInertiaTensor();
		const float Largest = Own.GetMax();
		if (Hung[i] > 0.f && Own.GetMin() > UE_SMALL_NUMBER)
		{
			const float Least = FMath::Min(2.f * Largest, Hung[i]);
			B->InertiaTensorScale = FVector(FMath::Max(Own.X, Least) / Own.X, FMath::Max(Own.Y, Least) / Own.Y, FMath::Max(Own.Z, Least) / Own.Z);
			B->UpdateMassProperties();
		}
		if (Limbs[i].Parent != INDEX_NONE)
		{
			Hung[Limbs[i].Parent] += Largest + Hung[i];
		}
	}
}

bool UDHPhysiqueComponent::Prepare()
{
	USkeletalMesh* Skin = Mesh ? Mesh->GetSkeletalMeshAsset() : nullptr;
	if (!Skin)
	{
		return bReady = false;
	}
	if (MadeFor != Skin)
	{
		// whoever spawned the body may dress it after it began
		MadeFor = Skin;
		Phase = EPhase::Standing;
		Weight = 0.f;
		Asset = Make(Skin);
		if (Asset)
		{
			Mesh->PhysicsTransformUpdateMode = EPhysicsTransformUpdateMode::ComponentTransformIsKinematic;
			Mesh->bUpdateJointsFromAnimation = true;
			Mesh->SetCollisionObjectType(ECC_PhysicsBody);
			Mesh->SetCollisionResponseToAllChannels(ECR_Ignore);
			Mesh->SetCollisionEnabled(ECollisionEnabled::PhysicsOnly);
			Mesh->SetPhysicsAsset(Asset, true);
			for (FLimb& L : Limbs)
			{
				L.Last = Where(&L - Limbs.GetData());
				L.Speed = L.Spin = FVector::ZeroVector;
			}
			Steady();
		}
	}
	return bReady = Asset != nullptr && Mesh->GetBodyInstance(Limbs[0].Bone) != nullptr;
}

FTransform UDHPhysiqueComponent::Where(int32 Limb) const
{
	const FBodyInstance* B = Limbs[Limb].bLoose ? Mesh->GetBodyInstance(Limbs[Limb].Bone) : nullptr;
	return B && B->IsValidBodyInstance() ? B->GetUnrealWorldTransform() : Mesh->GetSocketTransform(Limbs[Limb].Bone);
}

// ---------------------------------------------------------------------------------------------- where something lands
FName UDHPhysiqueComponent::Meet(const FVector& From, const FVector& To, float Radius, FVector& OutPoint) const
{
	FName Found;
	float Best = TNumericLimits<float>::Max();
	for (int32 i = 0; bReady && i < Limbs.Num(); ++i)
	{
		const FTransform T = Where(i);
		FVector P, Q;
		FMath::SegmentDistToSegment(From, To, T.TransformPosition(Limbs[i].A), T.TransformPosition(Limbs[i].B), P, Q);
		const float Gap = FVector::Dist(P, Q) - Limbs[i].Radius;
		// the first one met counts, not the one gone deepest into
		const float Order = FVector::Dist(From, P) + FMath::Max(Gap, 0.f);
		if (Gap <= Radius && Order < Best)
		{
			Best = Order;
			Found = Limbs[i].Bone;
			OutPoint = Q + (P - Q).GetSafeNormal(UE_SMALL_NUMBER, (From - To).GetSafeNormal()) * Limbs[i].Radius;
		}
	}
	return Found;
}

int32 UDHPhysiqueComponent::NearestLimb(const FVector& Point) const
{
	int32 Found = INDEX_NONE;
	float Best = TNumericLimits<float>::Max();
	for (int32 i = 0; i < Limbs.Num(); ++i)
	{
		const FTransform T = Where(i);
		const float Gap = FMath::PointDistToSegment(Point, T.TransformPosition(Limbs[i].A), T.TransformPosition(Limbs[i].B)) - Limbs[i].Radius;
		if (Gap < Best)
		{
			Best = Gap;
			Found = i;
		}
	}
	return Found;
}

FName UDHPhysiqueComponent::Nearest(const FVector& Point) const
{
	const int32 I = bReady ? NearestLimb(Point) : INDEX_NONE;
	return I != INDEX_NONE ? Limbs[I].Bone : NAME_None;
}

// ---------------------------------------------------------------------------------------------- letting go and taking back
void UDHPhysiqueComponent::Loose(int32 Limb, bool bLoose, float BlendWeight)
{
	FBodyInstance* B = Mesh->GetBodyInstance(Limbs[Limb].Bone);
	if (!B)
	{
		return;
	}
	if (Limbs[Limb].bLoose != bLoose)
	{
		Limbs[Limb].bLoose = bLoose;
		// the engine would cut the figure loose from its walker as soon as the hips fall: it is to stay with it
		B->SetInstanceSimulatePhysics(bLoose, true, true);
		if (bLoose)
		{
			B->SetLinearVelocity(Limbs[Limb].Speed, false);
			B->SetAngularVelocityInRadians(Limbs[Limb].Spin, false);
		}
	}
	B->PhysicsBlendWeight = BlendWeight;
}

/** Jolt gives a motor a frequency and a damping rather than a stiffness: then it pulls a hand and a thigh alike. */
void UDHPhysiqueComponent::Muscles(float Frequency, float Damping)
{
	const float W = UE_TWO_PI * Frequency;
	Mesh->SetAllMotorsAngularDriveParams(W * W, 2.f * Damping * W, 0.f);
}

void UDHPhysiqueComponent::Push(const FDHHit& Hit, float Share)
{
	const int32 I = !Hit.Limb.IsNone() && Find(Hit.Limb) != INDEX_NONE ? Find(Hit.Limb) : Hit.Point.IsZero() ? Find(TEXT("spine_03")) : NearestLimb(Hit.Point);
	FBodyInstance* B = I != INDEX_NONE ? Mesh->GetBodyInstance(Limbs[I].Bone) : nullptr;
	const FVector Way = Hit.Direction.GetSafeNormal();
	if (!B || !Limbs[I].bLoose || Way.IsNearlyZero())
	{
		return;
	}
	const float Given = Hit.Impulse > 0.f ? Hit.Impulse : Hit.Push * 7.f;
	const float Most = Limbs[I].Mass * LimbSpeed;
	const FTransform T = Where(I);
	// at the point of the skin where it landed, not at the middle of the limb: that is what turns a head or spins a shoulder
	const FVector At = Hit.Point.IsZero() ? T.TransformPosition((Limbs[I].A + Limbs[I].B) * 0.5f)
		: FMath::ClosestPointOnSegment(Hit.Point, T.TransformPosition(Limbs[I].A), T.TransformPosition(Limbs[I].B)) + (Hit.Point - T.TransformPosition((Limbs[I].A + Limbs[I].B) * 0.5f)).GetClampedToMaxSize(Limbs[I].Radius);
	B->AddImpulseAtPosition(Way * FMath::Min(Given * Share, Most), At);
	// what one limb cannot take without being torn off goes on into what it hangs from
	const int32 Up = Limbs[I].Parent;
	FBodyInstance* P = Up != INDEX_NONE && Limbs[Up].bLoose ? Mesh->GetBodyInstance(Limbs[Up].Bone) : nullptr;
	if (P && Given * Share > Most)
	{
		P->AddImpulseAtPosition(Way * FMath::Min(Given * Share - Most, Limbs[Up].Mass * LimbSpeed), Where(Up).TransformPosition((Limbs[Up].A + Limbs[Up].B) * 0.5f));
	}
}

void UDHPhysiqueComponent::Struck(const FDHHit& Hit, EDHReaction Reaction)
{
	if (!bReady || Reaction == EDHReaction::None || ThrownAt == GFrameCounter)
	{
		return;
	}
	if (Phase == EPhase::Fallen)
	{
		// lying there, the body still gives to what strikes it
		if (bThrowing)
		{
			return;
		}
		Push(Hit, 1.f);
		bSettled = false;
		Still = 0.f;
	}
	else if (Phase != EPhase::Rising && !bThrowing && Reaction != EDHReaction::Knockdown)
	{
		// a light one that comes while a hard one still shows does not cut it short
		if (Phase == EPhase::Shaken && bHard && Reaction == EDHReaction::Flinch && Time < HardTime * 0.5f)
		{
			Push(Hit, FeltShare * 0.7f);
			return;
		}
		Blow = Hit;
		bShaking = true;
		bHard = Reaction == EDHReaction::Stagger;
	}
}

void UDHPhysiqueComponent::Throw(const FDHHit& Hit)
{
	if (!bReady)
	{
		return;
	}
	Blow = Hit;
	bThrowing = true;
	bShaking = false;
	bDead = Vitals && !Vitals->IsAlive();
	ThrownAt = GFrameCounter;
}

void UDHPhysiqueComponent::Die()
{
	bDead = true;
	Time = FMath::Min(Time, GiveTime * 0.5f);
}

void UDHPhysiqueComponent::LetGo()
{
	bThrowing = false;
	RecoilHand = NAME_None;
	Phase = EPhase::Fallen;
	Weight = 1.f;
	Time = Still = 0.f;
	bSettled = false;
	Floor = Body->GetActorLocation().Z - Body->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	Body->GetCharacterMovement()->StopMovementImmediately();
	Body->GetCharacterMovement()->DisableMovement();
	Mesh->bComponentUseFixedSkelBounds = false;
	// the living step over whoever lies there, and are not shoved aside by them
	Body->GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	Mesh->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
	Mesh->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
	Mesh->SetCollisionResponseToChannel(ECC_Vehicle, ECR_Block);
	Mesh->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Block);
	for (int32 i = 0; i < Limbs.Num(); ++i)
	{
		Loose(i, true, 1.f);
		if (FBodyInstance* B = Mesh->GetBodyInstance(Limbs[i].Bone))
		{
			B->SetEnableGravity(true);
			B->LinearDamping = 0.05f;
			B->AngularDamping = 0.25f;
			B->UpdateDampingProperties();
		}
	}
	Muscles(FallFrequency, 0.8f);

	// The push of the blow carries the whole body, most where it landed: struck high the head goes first and the feet are left behind,
	// struck low the legs are swept from under it
	const bool bBlast = Blow.Kind == EDHHitKind::Blast;
	const FVector Flat = Blow.Direction.GetSafeNormal2D();
	const float Speed = Blow.Push * (bBlast ? 1.f : ThrowShare);
	const float High = Blow.Point.IsZero() || bBlast ? 0.7f : FMath::Clamp((Blow.Point.Z - Floor) / 170.f, 0.f, 1.f);
	for (int32 i = 0; i < Limbs.Num(); ++i)
	{
		const float Up = FMath::Clamp((Where(i).GetLocation().Z - Floor) / 150.f, 0.f, 1.f);
		const float K = bBlast ? 1.f : FMath::Clamp(1.3f - 1.4f * FMath::Abs(Up - High), 0.15f, 1.3f);
		if (FBodyInstance* B = Mesh->GetBodyInstance(Limbs[i].Bone))
		{
			B->SetLinearVelocity(Flat * Speed * K + FVector(0, 0, bBlast ? 240.f : Speed * ThrowLift), true);
		}
	}
	Push(Blow, 1.f);
}

void UDHPhysiqueComponent::Shake()
{
	bShaking = false;
	const bool bRecoil = !RecoilHand.IsNone();
	int32 Root = Find(TEXT("spine_02"));
	if (bRecoil)
	{
		const int32 Hand = Find(RecoilHand);
		Root = Hand != INDEX_NONE ? Limbs[Limbs[Hand].Parent].Parent : INDEX_NONE;
	}
	else
	{
		if (Blow.Limb.IsNone() || Find(Blow.Limb) == INDEX_NONE)
		{
			Blow.Limb = Nearest(Blow.Point);
		}
		const int32 At = Find(Blow.Limb);
		for (const TCHAR* Leg : {TEXT("thigh_l"), TEXT("thigh_r")})
		{
			if (Under(At, Find(Leg)))
			{
				Root = Find(Leg);
			}
		}
		const UDHCombatComponent* Fights = Body->FindComponentByClass<UDHCombatComponent>();
		if (Fights && Fights->IsPaired())
		{
			// two hold on to one another: their hands stay where they are, only a head gives
			Root = Under(At, Find(TEXT("neck_01"))) ? Find(TEXT("neck_01")) : INDEX_NONE;
		}
		else if (!bHard)
		{
			// a graze on an arm throws the arm and not the man
			for (const TCHAR* Arm : {TEXT("upperarm_l"), TEXT("upperarm_r")})
			{
				if (Under(At, Find(Arm)))
				{
					Root = Find(Arm);
				}
			}
		}
		if (At == Find(TEXT("pelvis")))
		{
			// the hips stay with the clip, which steps; the blow is felt just above them
			Blow.Limb = TEXT("spine_02");
		}
	}
	if (Root == INDEX_NONE)
	{
		RecoilHand = NAME_None;
		return;
	}
	Phase = EPhase::Shaken;
	ShakenRoot = Root;
	Time = 0.f;
	Weight = 1.f;
	for (int32 i = 0; i < Limbs.Num(); ++i)
	{
		const bool bGoes = Under(i, Root);
		Loose(i, bGoes, bGoes ? 1.f : 0.f);
		if (FBodyInstance* B = bGoes ? Mesh->GetBodyInstance(Limbs[i].Bone) : nullptr)
		{
			B->SetEnableGravity(false);
		}
	}
	bHard &= !bRecoil;
	Muscles(bHard ? HardFrequency : FeltFrequency, bHard ? 0.65f : 0.55f);
	if (bRecoil)
	{
		const int32 Hand = Find(RecoilHand);
		if (FBodyInstance* B = Mesh->GetBodyInstance(RecoilHand))
		{
			B->AddImpulseAtPosition(RecoilImpulse.GetClampedToMaxSize(Limbs[Hand].Mass * LimbSpeed * 0.6f), Where(Hand).TransformPosition(Limbs[Hand].B));
		}
		RecoilHand = NAME_None;
	}
	else
	{
		// braced on two feet, a body takes part of a blow into the ground
		Push(Blow, FeltShare * (Blow.bBlocked ? 0.6f : 1.f));
	}
}

void UDHPhysiqueComponent::Recoil(FName Hand, const FVector& Impulse)
{
	if (bReady && Phase == EPhase::Standing && !bThrowing && !bShaking && Find(Hand) != INDEX_NONE)
	{
		RecoilHand = Hand;
		RecoilImpulse = Impulse;
	}
}

bool UDHPhysiqueComponent::IsProne() const
{
	const int32 Chest = Find(TEXT("spine_03"));
	if (!bReady || Chest == INDEX_NONE)
	{
		return false;
	}
	// which way the breastbone looks: at rest it is straight ahead
	return (Where(Chest).GetRotation() * Limbs[Chest].Rest.GetRotation().Inverse()).RotateVector(FVector::ForwardVector).Z < 0.f;
}

bool UDHPhysiqueComponent::IsLow() const
{
	if (Phase != EPhase::Fallen || bDead || Time < 0.35f || !Mesh)
	{
		return false;
	}
	const FBodyInstance* Hips = Mesh->GetBodyInstance(Limbs[0].Bone);
	const FBodyInstance* Chest = Mesh->GetBodyInstance(TEXT("spine_03"));
	return Hips && Chest && Hips->GetUnrealWorldTransform().GetLocation().Z < Floor + 45.f && Chest->GetUnrealWorldTransform().GetLocation().Z < Floor + 55.f
		&& Hips->GetUnrealWorldVelocity().Size() < 160.f && Chest->GetUnrealWorldVelocity().Size() < 160.f;
}

void UDHPhysiqueComponent::Rise()
{
	if (Phase != EPhase::Fallen || bThrowing)
	{
		return;
	}
	Follow();
	// on their back they sit up towards their feet, on their face they push up towards their head: the walker is turned to match
	const FVector Hips = Where(Find(TEXT("pelvis"))).GetLocation(), Chest = Where(Find(TEXT("neck_01"))).GetLocation();
	const FVector Way = (IsProne() ? Chest - Hips : Hips - Chest).GetSafeNormal2D(UE_SMALL_NUMBER, Body->GetActorForwardVector());
	Body->SetActorRotation(Way.Rotation());
	Phase = EPhase::Rising;
	Time = 0.f;
	Muscles(3.f, 1.f);
	Body->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
}

void UDHPhysiqueComponent::Restore()
{
	bThrowing = bShaking = false;
	RecoilHand = NAME_None;
	const bool bWasDown = IsDown();
	for (int32 i = 0; bReady && i < Limbs.Num(); ++i)
	{
		Loose(i, false, 0.f);
	}
	if (Mesh)
	{
		Mesh->SetCollisionResponseToAllChannels(ECR_Ignore);
		Mesh->bComponentUseFixedSkelBounds = true;
	}
	if (bWasDown && Body && (!Vitals || Vitals->IsAlive()))
	{
		Body->GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
	}
	if (bWasDown && Body && Body->GetCharacterMovement()->MovementMode == MOVE_None)
	{
		Body->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	}
	Phase = EPhase::Standing;
	Weight = 0.f;
	bSettled = bDead = false;
	ShakenRoot = INDEX_NONE;
}

void UDHPhysiqueComponent::Follow()
{
	const FVector Hips = Where(Find(TEXT("pelvis"))).GetLocation();
	const float Half = Body->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	FHitResult H;
	const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHPhysique), false, Body);
	float Z = Hips.Z;
	if (GetWorld()->LineTraceSingleByChannel(H, Hips + FVector(0, 0, 40.f), Hips - FVector(0, 0, 400.f), ECC_Visibility, Q))
	{
		Floor = H.ImpactPoint.Z;
		Z = FMath::Max(Z, Floor + Half + 1.f);
	}
	Body->SetActorLocation(FVector(Hips.X, Hips.Y, Z), false, nullptr, ETeleportType::None);
}

float UDHPhysiqueComponent::GetLimbs(TArray<FDHBodily>& Out) const
{
	Out.Reset();
	if (!bReady || !IsDown())
	{
		return 0.f;
	}
	const FTransform Space = Mesh->GetComponentTransform();
	for (int32 i = 0; i < Limbs.Num(); ++i)
	{
		Out.Add({Limbs[i].Bone, Where(i).GetRelativeTransform(Space)});
	}
	return Weight;
}

// ---------------------------------------------------------------------------------------------- every frame
void UDHPhysiqueComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (!Body || !Mesh || !Prepare())
	{
		return;
	}
	// The pause of a blow holds its owner's own clock still; physics keeps the world's. So a body is let go only when the pause is over
	const float Dt = GetWorld()->GetDeltaSeconds();
	const bool bHeld = Body->CustomTimeDilation < 0.5f;
	if (Dt <= UE_SMALL_NUMBER)
	{
		return;
	}
	const FVector Ride = ADHAirship::StepAt(Body, Body->GetActorLocation());
	for (int32 i = 0; i < Limbs.Num(); ++i)
	{
		FLimb& L = Limbs[i];
		if (L.bLoose || bHeld)
		{
			L.Last = Where(i);
			continue;
		}
		const FTransform Now = Where(i);
		L.Speed = ((Now.GetLocation() - L.Last.GetLocation() - Ride) / Dt).GetClampedToMaxSize(900.f);
		FQuat Turn = Now.GetRotation() * L.Last.GetRotation().Inverse();
		Turn.EnforceShortestArcWith(FQuat::Identity);
		L.Spin = (Turn.ToRotationVector() / Dt).GetClampedToMaxSize(15.f);
		L.Last = Now;
	}
	if (bThrowing && !bHeld)
	{
		LetGo();
	}
	else if ((bShaking || !RecoilHand.IsNone()) && !bHeld && !IsDown() && !bThrowing)
	{
		if (bShaking)
		{
			RecoilHand = NAME_None;
		}
		Shake();
	}
	Time += Dt;
	if (Phase == EPhase::Shaken)
	{
		// the whip of the blow first, then the clip takes the limb back
		const float Lasts = bHard ? HardTime : FeltTime;
		Weight = 1.f - FMath::SmoothStep(Lasts * 0.3f, Lasts, Time);
		if (Weight <= 0.01f)
		{
			Restore();
			return;
		}
		for (int32 i = 0; i < Limbs.Num(); ++i)
		{
			if (Limbs[i].bLoose)
			{
				Loose(i, true, Weight);
			}
		}
	}
	else if (Phase == EPhase::Fallen)
	{
		const float Left = 1.f - FMath::SmoothStep(0.f, FMath::Max(GiveTime, 0.01f), Time);
		Muscles(FMath::Lerp(bDead ? DeadFrequency : LimpFrequency, FallFrequency, Left), FMath::Lerp(bDead ? 2.5f : 1.4f, 0.8f, Left));
		Follow();
		const FBodyInstance* Hips = Mesh->GetBodyInstance(Limbs[0].Bone);
		const FBodyInstance* Chest = Mesh->GetBodyInstance(TEXT("spine_03"));
		const bool bCalm = Hips && Chest && Hips->GetUnrealWorldVelocity().Size() < 35.f && Chest->GetUnrealWorldVelocity().Size() < 45.f;
		Still = bCalm ? Still + Dt : 0.f;
		if (Hips && Hips->GetUnrealWorldTransform().GetLocation().Z < Floor + 45.f && Time > 0.5f && Hips->LinearDamping < 1.f)
		{
			// sand takes hold of whoever lies in it: nobody slides down a dune like a sledge
			for (const FLimb& L : Limbs)
			{
				if (FBodyInstance* B = Mesh->GetBodyInstance(L.Bone))
				{
					B->LinearDamping = 2.2f;
					B->AngularDamping = 2.5f;
					B->UpdateDampingProperties();
				}
			}
		}
		if (Still > 0.2f || Time > 4.f)
		{
			bSettled = true;
		}
	}
	else if (Phase == EPhase::Rising)
	{
		Weight = 1.f - FMath::SmoothStep(0.05f, FMath::Max(RiseBlend, 0.1f), Time);
		if (Weight <= 0.01f)
		{
			Restore();
			return;
		}
		for (int32 i = 0; i < Limbs.Num(); ++i)
		{
			Loose(i, true, Weight);
		}
	}
}
