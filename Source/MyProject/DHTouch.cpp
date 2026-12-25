#include "DHTouch.h"

#include "Animation/AnimSequence.h"
#include "Animation/Skeleton.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"

void FDHTouches::Touch(int32 Hand, const FDHTouch& What, USkeletalMeshComponent* Mine)
{
	FSlot& H = Slot[Hand & 1];
	// whoever holds is posed after the one who is held, so that the hand is where the wrist is and not where it was. Two who hold each
	// other: the first to take hold leads, the other sees where that hand was a picture ago
	USkeletalMeshComponent* Theirs = const_cast<USkeletalMeshComponent*>(What.On.Get());
	const auto After = [](USkeletalMeshComponent* A, USkeletalMeshComponent* B)
	{
		return A && A->PrimaryComponentTick.GetPrerequisites().ContainsByPredicate([B](const FTickPrerequisite& P) { return P.PrerequisiteObject.Get() == B; });
	};
	if (USkeletalMeshComponent* Before = const_cast<USkeletalMeshComponent*>(H.What.On.Get()); Before && Mine && Before != Theirs && Slot[1 - (Hand & 1)].What.On != Before)
	{
		Mine->RemoveTickPrerequisiteComponent(Before);
	}
	if (Mine && Theirs && Theirs != Mine && !After(Mine, Theirs) && !After(Theirs, Mine))
	{
		Mine->AddTickPrerequisiteComponent(Theirs);
	}
	H.Off = H.Shown > 0.01f ? 1.f : 0.f;
	H.What = What;
	H.bOn = true;
	H.Held = 0.f;
}

void FDHTouches::LetGo(int32 Hand)
{
	Slot[Hand & 1].bOn = false;
}

void FDHTouches::Fingers(int32 Hand, float Curl)
{
	Slot[Hand & 1].Curl = Curl;
}

void FDHTouches::Nudge(FName Bone, const FVector& Way, float Cm)
{
	if (Nudges.Num() >= 4)
	{
		Nudges.RemoveAt(0);
	}
	FNudge& N = Nudges.AddDefaulted_GetRef();
	N.Bone = Bone;
	N.Way = Way.GetSafeNormal();
	N.Cm = FMath::Clamp(Cm, 0.f, 25.f);
}

void FDHTouches::Clear()
{
	Slot[0].bOn = Slot[1].bOn = false;
	Slot[0].Curl = Slot[1].Curl = -1.f;
	Nudges.Reset();
}

void FDHTouches::Update(float Dt, const USkeletalMeshComponent* Mine, const FVector Drawn[2])
{
	if (!Mine)
	{
		return;
	}
	const FTransform& Me = Mine->GetComponentTransform();
	for (int32 k = 0; k < 2; ++k)
	{
		FSlot& H = Slot[k];
		FDHTouchPose::FHand& P = Pose.Hand[k];
		if (H.bOn || H.Shown > 0.f)
		{
			const USkeletalMeshComponent* Theirs = H.What.On.Get();
			if (!Theirs && !H.What.On.IsExplicitlyNull())
			{
				H.bOn = false;								// what it held is gone
			}
			else
			{
				const FTransform T = Theirs ? Theirs->GetSocketTransform(H.What.Bone) : FTransform::Identity;
				const FVector To = Me.InverseTransformPosition(Theirs ? T.TransformPositionNoScale(H.What.At) : H.What.At);
				if (H.Off >= 1.f)
				{
					H.Shift = H.Last - To;
				}
				H.Off = FMath::Max(H.Off - Dt / FMath::Max(H.What.In, 0.01f), 0.f);
				H.Last = To + H.Shift * FMath::SmoothStep(0.f, 1.f, H.Off);
				H.LastPalm = H.What.Palm.IsNearlyZero() ? FVector::ZeroVector : Me.InverseTransformVectorNoScale(Theirs ? T.TransformVectorNoScale(H.What.Palm) : H.What.Palm).GetSafeNormal();
			}
			H.Shown = FMath::FInterpConstantTo(H.Shown, H.bOn ? 1.f : 0.f, Dt, 1.f / FMath::Max(H.bOn ? H.What.In : H.What.Out, 0.01f));
			// it has to have been there before it can be pulled off
			H.Held = H.bOn && H.Shown >= 1.f ? H.Held + Dt : 0.f;
			if (H.Held > 0.08f && FVector::DistSquared(H.Last, Drawn[k]) > FMath::Square(H.What.Give))
			{
				H.bOn = false;
			}
		}
		P.At = H.Last;
		P.Palm = H.LastPalm;
		P.Weight = FMath::SmoothStep(0.f, 1.f, H.Shown) * H.What.Weight;
		const float Curl = H.bOn && H.What.Curl >= 0.f ? H.What.Curl : H.Curl;
		if (Curl >= 0.f)
		{
			H.CurlNow = H.CurlShown > 0.f ? FMath::FInterpTo(H.CurlNow, Curl, Dt, 22.f) : Curl;
		}
		H.CurlShown = FMath::FInterpConstantTo(H.CurlShown, Curl >= 0.f ? 1.f : 0.f, Dt, 11.f);
		P.Curl = FMath::Clamp(H.CurlNow, 0.f, 1.f);
		P.CurlWeight = FMath::SmoothStep(0.f, 1.f, H.CurlShown);
	}
	Pose.Push.Reset();
	for (int32 i = Nudges.Num() - 1; i >= 0; --i)
	{
		FNudge& N = Nudges[i];
		N.Age += Dt;
		if (N.Age > 0.42f)
		{
			Nudges.RemoveAt(i);
			continue;
		}
		// gives at once, comes back without swinging past
		const float X = N.Age / 0.055f;
		Pose.Push.Add({N.Bone, Me.InverseTransformVectorNoScale(N.Way), N.Cm * X * FMath::Exp(1.f - X)});
	}
}

float FDHTouches::Fit(const USkeletalMeshComponent* Mine, const UAnimSequence* Clip)
{
	static const FName Points[5] = {TEXT("hand_l"), TEXT("hand_r"), TEXT("foot_l"), TEXT("foot_r"), TEXT("head")};
	static const float Counts[5] = {1.f, 1.f, 1.3f, 1.3f, 1.f};
	struct FStart
	{
		FVector At[5];
	};
	static TMap<TWeakObjectPtr<const UAnimSequence>, FStart> Known;
	const USkeleton* Bones = Clip ? Clip->GetSkeleton() : nullptr;
	if (!Mine || !Bones)
	{
		return 1.f;
	}
	const FReferenceSkeleton& Ref = Bones->GetReferenceSkeleton();
	const FStart* Start = Known.Find(Clip);
	if (!Start)
	{
		FStart S;
		for (int32 k = 0; k < 5; ++k)
		{
			FTransform T = FTransform::Identity;
			for (int32 i = Ref.FindBoneIndex(Points[k]); i != INDEX_NONE; i = Ref.GetParentIndex(i))
			{
				FTransform A = Ref.GetRefBonePose()[i];
				Clip->GetBoneTransform(A, FSkeletonPoseBoneIndex(i), FAnimExtractContext(0.0), false);
				T = T * A;
			}
			S.At[k] = T.GetLocation();
		}
		Start = &Known.Add(Clip, S);
	}
	float Sum = 0.f, Of = 0.f;
	for (int32 k = 0; k < 5; ++k)
	{
		Sum += Counts[k] * FVector::Dist(Mine->GetSocketTransform(Points[k], RTS_Component).GetLocation(), Start->At[k]);
		Of += Counts[k];
	}
	return FMath::Clamp(Sum / Of / 45.f, 0.f, 1.f);
}
