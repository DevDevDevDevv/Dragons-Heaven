#include "DHGaitComponent.h"

#include "DHBlast.h"
#include "DHVehicleAnimInstance.h"
#include "Engine/World.h"

UDHGaitComponent::UDHGaitComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}

FVector UDHGaitComponent::Ground(const FVector& At, FVector& Normal) const
{
	FVector P;
	if (!FDHStock::Ground(GetWorld(), At, P, Normal, 500.f, 900.f))
	{
		return At;
	}
	return P;
}

void UDHGaitComponent::Stand(const FTransform& Mesh, const UDHVehicleAnimInstance* Anim)
{
	State.SetNum(Legs.Num());
	for (int32 i = 0; i < Legs.Num(); ++i)
	{
		const FDHLegDef& D = Legs[i];
		FLegState& S = State[i];
		S.Hip = Anim->RestOf(D.Thigh).GetLocation();
		S.Knee = Anim->RestOf(D.Shin).GetLocation();
		S.Ankle = Anim->RestOf(D.Foot).GetLocation();
		S.Hock = D.Meta.IsNone() ? S.Ankle : Anim->RestOf(D.Meta).GetLocation();
		S.Home = FVector(S.Ankle.X, S.Ankle.Y, 0.f);
		S.Reach = (S.Knee - S.Hip).Size() + (S.Hock - S.Knee).Size();
		S.P = Ground(Mesh.TransformPosition(S.Home), S.N);
		S.Yaw = Mesh.Rotator().Yaw;
		S.bSwing = false;
		S.Toe = 0.f;
	}
	Shift = FVector::ZeroVector;
	Tilt = FVector::UpVector;
	Sink = Ride = 0.f;
}

void UDHGaitComponent::Advance(float DeltaTime, EDHGait NewMode, const FTransform& Mesh, const FVector& Velocity, float YawRate, UDHVehicleAnimInstance* Anim)
{
	if (!Anim || Legs.IsEmpty())
	{
		return;
	}
	if (!IsReady())
	{
		Stand(Mesh, Anim);
	}
	const EDHGait Before = Mode;
	Mode = NewMode;
	const FVector V(Velocity.X, Velocity.Y, 0.f);
	const float Speed = V.Size(), Pace = FMath::Clamp(Speed / FMath::Max(FullPace, 1.f), 0.f, 1.f);
	const FRotator Heading(0, Mesh.Rotator().Yaw, 0);
	const FVector Way = Speed > 20.f && !(bBraced && Mode == EDHGait::Skate) ? V / Speed : Heading.Vector();
	const auto Near = [DeltaTime](float Rate) { return 1.f - FMath::Exp(-Rate * DeltaTime); };

	if (Mode == EDHGait::Walk)
	{
		if (Before == EDHGait::Skate || Before == EDHGait::Air)
		{
			for (int32 i = 0; i < State.Num(); ++i)
			{
				FLegState& S = State[i];
				S.P = Ground(S.P, S.N);
				S.bSwing = false;
				S.Yaw = Heading.Yaw;
				if (Before == EDHGait::Air)
				{
					OnFootfall.Broadcast(S.P, 1.5f, i);
				}
			}
		}
		const float Duty = FMath::Lerp(WalkDuty, RunDuty, Pace), Travel = FMath::Lerp(Stride, RunStride, Pace);
		// turning on the spot is walking too: the feet go round
		float Out = 0.f;
		for (const FLegState& S : State)
		{
			Out = FMath::Max(Out, S.Home.Size2D());
		}
		const float Ground0 = FMath::Max(Speed, FMath::DegreesToRadians(FMath::Abs(YawRate)) * Out);
		const bool bGo = Ground0 > 35.f;
		const float Period = FMath::Clamp(Travel / (Duty * FMath::Max(Ground0, 1.f)), 0.34f, 1.5f);
		bool bLoose = false, bAny = false;
		for (const FLegState& S : State)
		{
			bLoose |= FVector::Dist2D(S.P, Mesh.TransformPosition(S.Home)) > Stride * 0.16f || FMath::Abs(FRotator::NormalizeAxis(S.Yaw - Heading.Yaw)) > 9.f;
			bAny |= S.bSwing;
		}
		if (bGo || bLoose || bAny)
		{
			Phase = FMath::Frac(Phase + DeltaTime / Period);
		}
		Going = FMath::Lerp(Going, bGo ? 1.f : 0.f, Near(6.f));
		int32 Up = 0;
		for (const FLegState& S : State)
		{
			Up += S.bSwing ? 1 : 0;
		}
		for (int32 i = 0; i < State.Num(); ++i)
		{
			FLegState& S = State[i];
			const float F = FMath::Frac(Phase + Legs[i].Phase), Air = (1.f - Duty) * Period;
			const FVector Home = Mesh.TransformPosition(S.Home);
			const float Off = FVector::Dist2D(S.P, Home);
			if (!S.bSwing)
			{
				const bool bTurn = F >= Duty && F < Duty + (1.f - Duty) * 0.5f && (bGo || (bLoose && (Off > Stride * 0.12f || FMath::Abs(FRotator::NormalizeAxis(S.Yaw - Heading.Yaw)) > 6.f)));
				// left too far behind, it does not wait for its turn as long as something else still stands
				if (bTurn || (Off > Travel * 0.95f && Up < State.Num() - 1))
				{
					S.bSwing = true;
					S.T = 0.f;
					S.From = S.P;
					S.FromYaw = S.Yaw;
					++Up;
				}
			}
			if (S.bSwing)
			{
				S.T = FMath::Min(S.T + DeltaTime / FMath::Max(Air, 0.12f), 1.f);
				const float Left = (1.f - S.T) * Air;
				// where the body will be when it lands, and half a stride on
				const FRotator Turned(0, YawRate * (Left + Duty * Period * 0.5f), 0);
				const FVector Reach = Turned.RotateVector(Home - Mesh.GetLocation()) + V * (Left + Duty * Period * 0.5f);
				FVector N;
				const FVector Land = Ground(Mesh.GetLocation() + Reach, N);
				// off the sand slowly, across quickly, then straight down hard
				const float Over = FMath::SmoothStep(0.05f, 0.86f, S.T);
				const float High = FMath::Sin(UE_PI * FMath::Pow(S.T, 0.8f)) * (S.T > 0.8f ? FMath::Lerp(1.f, 0.75f, (S.T - 0.8f) / 0.2f) : 1.f);
				S.P = FMath::Lerp(S.From, Land, Over);
				S.P.Z += StepHeight * FMath::Lerp(0.55f, 1.35f, Pace) * FMath::Clamp(Ground0 / 250.f, 0.35f, 1.f) * High;
				S.N = FMath::Lerp(S.N, N, Near(9.f)).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
				S.Yaw = S.FromYaw + FRotator::NormalizeAxis(Heading.Yaw + Turned.Yaw - S.FromYaw) * Over;
				// toes trail as it lifts and come up to meet the ground
				S.Toe = (S.T < 0.45f ? FMath::Sin(UE_PI * S.T / 0.45f) * -24.f : FMath::Sin(UE_PI * (S.T - 0.45f) / 0.55f) * 14.f) * FMath::Lerp(0.5f, 1.f, Pace);
				if (S.T >= 1.f)
				{
					S.bSwing = false;
					S.P = Land;
					S.N = N;
					S.Toe = 0.f;
					--Up;
					OnFootfall.Broadcast(S.P, FMath::Lerp(0.55f, 1.15f, Pace), i);
				}
			}
			else
			{
				S.Toe = FMath::Lerp(S.Toe, 0.f, Near(14.f));
			}
		}
	}
	else if (Mode == EDHGait::Skate || Mode == EDHGait::Air)
	{
		const bool bAir = Mode == EDHGait::Air;
		Going = FMath::Lerp(Going, 0.f, Near(6.f));
		const float Rise = FMath::Clamp(Velocity.Z / 900.f, -1.f, 1.f);
		for (int32 i = 0; i < State.Num(); ++i)
		{
			FLegState& S = State[i];
			// fore and hind by turns, so it never slides with its feet together
			const float Side = Legs[i].Phase < 0.25f || Legs[i].Phase > 0.8f ? 1.f : -1.f;
			FVector Want = Mesh.TransformPosition(FVector(S.Home.X, S.Home.Y * (bAir ? 0.9f : 1.12f), 0.f));
			FVector N = FVector::UpVector;
			if (bAir)
			{
				// drawn up as it climbs, reaching for the ground as it falls
				Want.Z += Tuck * (0.45f + 0.55f * Rise) * (Side > 0.f ? 1.f : 0.72f) - Tuck * 0.35f * FMath::Max(-Rise, 0.f);
				Want += -V * 0.045f + Way * Side * Lunge * 0.35f;
			}
			else
			{
				Want += Way * (Side * Lunge * (bBraced ? 1.15f : FMath::Lerp(0.6f, 1.f, Pace)) - 20.f);
				Want = Ground(Want, N) + FVector(0, 0, 7.f);
			}
			// the drawn-up foot keeps up with the body whatever its speed: only the difference is smoothed
			S.P += Velocity * DeltaTime;
			S.P = FMath::Lerp(S.P, Want, Near(bAir ? 7.f : 12.f));
			S.N = FMath::Lerp(S.N, N, Near(10.f)).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
			S.Yaw = S.Yaw + FRotator::NormalizeAxis(Heading.Yaw - S.Yaw) * Near(12.f);
			S.Toe = FMath::Lerp(S.Toe, bAir ? -26.f * FMath::Clamp(0.6f + Rise, 0.f, 1.f) : 5.f * Side, Near(8.f));
			S.bSwing = false;
		}
	}

	// ---- the body over its feet
	FVector Centre = FVector::ZeroVector, Middle = FVector::ZeroVector, Slope = FVector::ZeroVector;
	float High = 0.f;
	int32 Down = 0;
	for (const FLegState& S : State)
	{
		if (!S.bSwing)
		{
			const FVector L = Mesh.InverseTransformPosition(S.P);
			Centre += L;
			High += L.Z;
			Slope += S.N;
			++Down;
		}
		Middle += S.Home;
	}
	Middle /= FMath::Max(State.Num(), 1);
	const bool bFeet = Down > 0 && Mode != EDHGait::Air;
	if (bFeet)
	{
		Centre = Centre / Down;
		High = High / Down;
	}
	const FVector Over = bFeet && Mode == EDHGait::Walk ? FVector((Centre.X - Middle.X) * Sway * 0.35f, (Centre.Y - Middle.Y) * Sway, 0.f) : FVector::ZeroVector;
	Shift = FMath::Lerp(Shift, Over, Near(7.f));
	Ride = FMath::Lerp(Ride, bFeet ? FMath::Clamp(High, -MaxSink, MaxSink) : 0.f, Near(8.f));
	Tilt = FMath::Lerp(Tilt, bFeet ? FMath::Lerp(FVector::UpVector, Mesh.InverseTransformVectorNoScale(Slope.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector)), TiltShare) : FVector::UpVector, Near(3.5f)).GetSafeNormal();
	const float Beat = FMath::Max(State.Num(), 2);
	const float Rise = -Bob * Going * FMath::Lerp(0.5f, 1.2f, Pace) * FMath::Cos(Phase * UE_TWO_PI * Beat);
	const FQuat Turn = FQuat::FindBetweenNormals(FVector::UpVector, Tilt) * ExtraTurn;
	FVector Place = Shift + FVector(0, 0, Ride + Rise) + ExtraOffset;
	// the hips go down until every standing foot can be reached
	float Need = 0.f;
	if (bFeet)
	{
		const FVector Pivot = Anim->RestOf(BodyBone).GetLocation();
		for (const FLegState& S : State)
		{
			if (!S.bSwing)
			{
				const FVector Hip = Pivot + Turn.RotateVector(S.Hip - Pivot) + Place;
				const FVector End = Mesh.InverseTransformPosition(S.P) + (S.Hock - S.Home);
				const float L = S.Reach * 0.985f, Flat = FMath::Min<float>(FVector::Dist2D(Hip, End), L * 0.95f);
				Need = FMath::Max<float>(Need, Hip.Z - End.Z - FMath::Sqrt(L * L - Flat * Flat));
			}
		}
	}
	Sink = FMath::Lerp(Sink, FMath::Clamp(Need, 0.f, MaxSink), Near(Need > Sink ? 22.f : 6.f));
	Place.Z -= Sink;
	Anim->SetBoneQuat(BodyBone, Turn, Place);
	Solve(Mesh, Anim);
}

/** The turn that lays one pair of directions on another. */
static FQuat DHGaitTurn(const FVector& X0, const FVector& Z0, const FVector& X1, const FVector& Z1)
{
	return FRotationMatrix::MakeFromXZ(X1, Z1).ToQuat() * FRotationMatrix::MakeFromXZ(X0, Z0).ToQuat().Inverse();
}

void UDHGaitComponent::Solve(const FTransform& Mesh, UDHVehicleAnimInstance* Anim)
{
	const float Yaw = Mesh.Rotator().Yaw;
	for (int32 i = 0; i < State.Num(); ++i)
	{
		const FDHLegDef& D = Legs[i];
		const FLegState& S = State[i];
		const FTransform Carry = Anim->DeltaOf(Anim->ParentOf(D.Thigh));
		const FQuat Q0 = Carry.GetRotation();
		const FVector Hip = Carry.TransformPosition(S.Hip);
		const FVector N = Mesh.InverseTransformVectorNoScale(S.N);
		const FQuat Sole = FQuat::FindBetweenNormals(FVector::UpVector, N) * FRotator(0, FRotator::NormalizeAxis(S.Yaw - Yaw), 0).Quaternion();
		const FQuat Foot = Sole * FRotator(S.Toe, 0, 0).Quaternion();
		const FVector Ankle = Mesh.InverseTransformPosition(S.P) + Sole.RotateVector(S.Ankle - S.Home);
		FVector End = Ankle;
		FQuat Meta = Foot;
		if (!D.Meta.IsNone())
		{
			// the long foot bone leans as the leg passes over it, and folds when the foot is lifted
			const float Fore = FMath::Clamp((Ankle.X - Hip.X) - (S.Ankle.X - S.Hip.X), -400.f, 400.f) * 0.075f;
			const float Fold = S.bSwing ? FMath::Sin(UE_PI * S.T) * -26.f : 0.f;
			Meta = Sole * FRotator(FMath::Clamp(Fore + Fold + S.Toe * 0.5f, -42.f, 26.f), 0, 0).Quaternion();
			End = Ankle + Meta.RotateVector(S.Hock - S.Ankle);
		}
		// two bones to a point: the knee stays on the side it was built on
		const FVector U0 = S.Knee - S.Hip, L0 = S.Hock - S.Knee;
		const float A = U0.Size(), B = L0.Size();
		FVector To = End - Hip;
		const float Far = FMath::Clamp<float>(To.Size(), FMath::Abs(A - B) + 2.f, (A + B) * 0.998f);
		const FVector Dir = To.GetSafeNormal(UE_SMALL_NUMBER, FVector::DownVector);
		const FVector Line0 = (S.Hock - S.Hip).GetSafeNormal();
		FVector Pole = Q0.RotateVector((U0 - Line0 * (U0 | Line0)).GetSafeNormal());
		Pole = (Pole - Dir * (Pole | Dir)).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
		const float K = (A * A + Far * Far - B * B) / (2.f * Far);
		const FVector Knee = Hip + Dir * K + Pole * FMath::Sqrt(FMath::Max(A * A - K * K, 0.f));
		const FVector Tip = Hip + Dir * Far;
		const FVector Z0 = (U0 ^ L0).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);
		const FVector Z1 = ((Knee - Hip) ^ (Tip - Knee)).GetSafeNormal(UE_SMALL_NUMBER, Q0.RotateVector(Z0));
		const FQuat Upper = DHGaitTurn(U0, Z0, Knee - Hip, Z1), Lower = DHGaitTurn(L0, Z0, Tip - Knee, Z1);
		Anim->SetBoneQuat(D.Thigh, Q0.Inverse() * Upper);
		Anim->SetBoneQuat(D.Shin, Upper.Inverse() * Lower);
		if (D.Meta.IsNone())
		{
			Anim->SetBoneQuat(D.Foot, Lower.Inverse() * Foot);
		}
		else
		{
			Anim->SetBoneQuat(D.Meta, Lower.Inverse() * Meta);
			Anim->SetBoneQuat(D.Foot, Meta.Inverse() * Foot);
		}
	}
}
