#include "DHVehicleAnimInstance.h"

void UDHVehicleAnimInstance::SetBone(FName Bone, FRotator Rotation, FVector Offset)
{
	SetBoneQuat(Bone, Rotation.Quaternion(), Offset);
}

void UDHVehicleAnimInstance::SetBoneQuat(FName Bone, const FQuat& Rotation, const FVector& Offset)
{
	FDHBoneMove& M = Moves.FindOrAdd(Bone);
	M.Rotation = Rotation;
	M.Offset = Offset;
}

void FDHVehicleAnimProxy::PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);
	if (const UDHVehicleAnimInstance* A = Cast<UDHVehicleAnimInstance>(InAnimInstance))
	{
		Moves = A->Moves;
		Cylinders = A->Cylinders;
	}
}

bool FDHVehicleAnimProxy::Evaluate(FPoseContext& Output)
{
	Output.ResetToRefPose();
	const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
	const FReferenceSkeleton& Ref = Bones.GetReferenceSkeleton();
	const int32 N = Output.Pose.GetNumBones();

	// Rest is where a bone stands in the mesh, Delta what has moved it since: the bone is now at Rest * Delta
	TArray<FTransform, TInlineAllocator<96>> Rest, Delta;
	Rest.SetNum(N);
	Delta.SetNum(N);
	TMap<FName, int32> Index;
	Index.Reserve(N);
	for (int32 i = 0; i < N; ++i)
	{
		const FCompactPoseBoneIndex B(i), P = Bones.GetParentBoneIndex(B);
		const FName Name = Ref.GetBoneName(Bones.MakeMeshPoseIndex(B).GetInt());
		Index.Add(Name, i);
		Rest[i] = P.IsValid() ? Output.Pose[B] * Rest[P.GetInt()] : Output.Pose[B];
		Delta[i] = P.IsValid() ? Delta[P.GetInt()] : FTransform::Identity;
		if (const FDHBoneMove* M = Moves.Find(Name))
		{
			const FVector H = Rest[i].GetLocation();
			const FTransform Mine(M->Rotation, H - M->Rotation.RotateVector(H) + M->Offset);
			Delta[i] = P.IsValid() ? Mine * Delta[P.GetInt()] : Mine;
		}
	}
	for (const FDHCylinder& C : Cylinders)
	{
		const int32* A = Index.Find(C.Barrel);
		const int32* B = Index.Find(C.Rod);
		if (!A || !B)
		{
			continue;
		}
		const FVector Ha = Rest[*A].GetLocation(), Hb = Rest[*B].GetLocation();
		const FVector Pa = Delta[*A].TransformPosition(Ha), Pb = Delta[*B].TransformPosition(Hb);
		const FVector Was = (Hb - Ha).GetSafeNormal(), Now = (Pb - Pa).GetSafeNormal();
		const int32 Both[2] = {*A, *B};
		for (int32 i = 0; i < 2; ++i)
		{
			FTransform& D = Delta[Both[i]];
			const FQuat Q0 = D.GetRotation();
			const FQuat Q = FQuat::FindBetweenNormals(Q0.RotateVector(Was), Now) * Q0;
			D = FTransform(Q, (i ? Pb : Pa) - Q.RotateVector(i ? Hb : Ha));
		}
	}
	for (int32 i = 0; i < N; ++i)
	{
		const FCompactPoseBoneIndex B(i), P = Bones.GetParentBoneIndex(B);
		const FTransform Now = Rest[i] * Delta[i];
		Output.Pose[B] = P.IsValid() ? Now.GetRelativeTransform(Rest[P.GetInt()] * Delta[P.GetInt()]) : Now;
		Output.Pose[B].NormalizeRotation();
	}
	return true;
}
