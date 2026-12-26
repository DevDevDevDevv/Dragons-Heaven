#include "DHHoverMovementComponent.h"

#include "Components/PrimitiveComponent.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"

UDHHoverMovementComponent::UDHHoverMovementComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PrePhysics;
}

void UDHHoverMovementComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	UPrimitiveComponent* Body = GetOwner() ? Cast<UPrimitiveComponent>(GetOwner()->GetRootComponent()) : nullptr;
	const float Dt = FMath::Clamp(DeltaTime, 0.001f, 0.1f);
	if (!Body || !Body->IsSimulatingPhysics() || LiftPoints.IsEmpty())
	{
		return;
	}
	const FTransform X = Body->GetComponentTransform();
	const FVector Vel = Body->GetPhysicsLinearVelocity();
	const FVector Spin = Body->GetPhysicsAngularVelocityInRadians();
	const float G = FMath::Max(-GetWorld()->GetGravityZ(), 1.f);
	const float Mass = Body->GetMass();
	const int32 N = LiftPoints.Num();
	Power = FMath::FInterpConstantTo(Power, bPowered ? 1.f : 0.f, Dt, bPowered ? 0.7f : 0.45f);
	if (Power > 0.f)
	{
		Body->WakeAllRigidBodies();
	}

	// ---- lift: one implicit spring and damper per point, stable at any frame rate
	Lift.SetNum(N);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHHover), false, GetOwner());
	const float W = 2.f * UE_PI * Frequency;
	const float K = W * W;
	const float C = 2.f * Damping * W;
	const float Len = RideHeight * Reach;
	FVector GroundUp = FVector::ZeroVector;
	float Near = 0.f;
	const FVector Flat(Vel.X, Vel.Y, 0.f);
	Clock += Dt;
	Share = Flat.Size() / FMath::Max(MaxSpeed, 1.f);
	const float Ride = RideHeight + Breath * FMath::Sin(Clock * 1.9f) * (1.f - FMath::Min(Share * 3.f, 1.f));
	for (int32 i = 0; i < N; ++i)
	{
		FDHLiftState& S = Lift[i];
		const FVector P = X.TransformPosition(LiftPoints[i]);
		const FVector Top = P + FVector(0, 0, RideHeight * 0.6f);
		FHitResult Here, Ahead;
		const bool bHere = GetWorld()->LineTraceSingleByChannel(Here, Top, P - FVector(0, 0, Len), ECC_Visibility, Q);
		double Ground = bHere ? Here.ImpactPoint.Z : P.Z - Len;
		S.Normal = bHere ? Here.ImpactNormal : FVector::UpVector;
		if (LookAhead > 0.f && Flat.SizeSquared() > 1e4f)
		{
			// the rise between here and where this point will be shortly
			const FVector Step = Flat * LookAhead;
			const FVector A = Top + Step + FVector(0, 0, RideHeight);
			if (GetWorld()->LineTraceSingleByChannel(Ahead, A, P + Step - FVector(0, 0, Len), ECC_Visibility, Q) && Ahead.ImpactNormal.Z > 0.55f)
			{
				Ground = FMath::Max(Ground, FMath::Lerp(Ground, double(Ahead.ImpactPoint.Z), 0.45));
				S.Normal = (S.Normal + Ahead.ImpactNormal * 0.6f).GetSafeNormal();
			}
		}
		S.Distance = P.Z - Ground;
		S.Compression = Ride - S.Distance;
		S.Ground = bHere ? FVector(Here.ImpactPoint) : P - FVector(0, 0, Len);
		S.bGrounded = S.Distance < Len - 1.f;
		S.Load = 0.f;
		if (S.bGrounded && Power > 0.01f)
		{
			const float Fade = FMath::Clamp((Len - S.Distance) / FMath::Max(Len - RideHeight, 1.f), 0.f, 1.f);
			const FVector PointVel = Vel + FVector::CrossProduct(Spin, P - Body->GetCenterOfMass());
			// the damper works against the ground, not against height: climbing a dune is not a bounce
			const float Rise = FVector::DotProduct(PointVel, S.Normal) / FMath::Max(S.Normal.Z, 0.4f);
			const float Deep = FMath::Max(S.Compression / RideHeight - 0.3f, 0.f) * 4.f;	// stiffens before it touches
			float Acc = (K * S.Compression * (1.f + Deep) - C * (1.f + Deep * 0.5f) * Rise) / (1.f + C * Dt + K * (1.f + Deep) * Dt * Dt) + G;
			Acc = FMath::Clamp(Acc, 0.f, G * 4.5f) * Power * Fade;
			S.Load = Acc / G;
			// straight up in the main: leaning the lift with the slope would make it slide downhill
			const FVector Dir = (FVector::UpVector * 0.85f + S.Normal * 0.15f).GetSafeNormal();
			Body->AddForceAtLocation(Dir * (Acc * Mass / N), P);
			GroundUp += S.Normal;
			Near += Fade;
		}
	}
	Contact = Near / N;
	GroundUp = GroundUp.IsNearlyZero() ? FVector::UpVector : GroundUp.GetSafeNormal();
	const FVector Up = X.GetUnitAxis(EAxis::Z);

	// ---- thrust, brakes and side grip along the ground
	const FVector Fwd = FVector::VectorPlaneProject(X.GetUnitAxis(EAxis::X), GroundUp).GetSafeNormal();
	const FVector Side = FVector::CrossProduct(GroundUp, Fwd);
	ForwardSpeed = FVector::DotProduct(Vel, Fwd);
	const float SideSpeed = FVector::DotProduct(Vel, Side);
	Slip = FMath::Clamp(SideSpeed / FMath::Max(Vel.Size(), 300.), -1., 1.);
	Push = FMath::Lerp(Push, FMath::Clamp((ForwardSpeed - WasForward) / Dt, -9000.f, 9000.f), 1.f - FMath::Exp(-10.f * Dt));
	WasForward = ForwardSpeed;
	const float Air = bBrake ? AirBrake * FMath::Abs(FMath::Clamp(Steering, -1.f, 1.f)) * FMath::Clamp(FMath::Abs(ForwardSpeed) / FMath::Max(MaxSpeed * 0.35f, 1.f), 0.f, 1.f) : 0.f;
	const float Boost = bBoost && Throttle > 0.f ? BoostFactor : 1.f;
	Thrust = FMath::FInterpTo(Thrust, bPowered ? FMath::Clamp(Throttle, -1.f, 1.f) * Boost : 0.f, Dt, ThrustRate);
	const float Grip = FMath::Clamp(Contact * 1.25f, 0.f, 1.f) * Power;
	float Acc = 0.f;
	if (bBrake)
	{
		Acc = -FMath::Sign(ForwardSpeed) * FMath::Min(Braking * (1.f - 0.5f * FMath::Min(Air * 2.f, 1.f)), FMath::Abs(ForwardSpeed) / Dt);
	}
	else if (FMath::Abs(Throttle) > 0.05f)
	{
		const float Top = Thrust >= 0.f ? MaxSpeed * Boost : MaxReverse;
		const float Ratio = FMath::Clamp(ForwardSpeed * FMath::Sign(Thrust) / Top, -1.f, 1.6f);
		// thrust runs out at top speed, and is greatest off the mark
		Acc = Thrust * Acceleration * (1.f + Punch * FMath::Square(1.f - FMath::Clamp(Ratio * 2.f, 0.f, 1.f))) * (1.f - FMath::Sign(Ratio) * FMath::Pow(FMath::Abs(Ratio), Taper));
		if (Ratio < 0.f)
		{
			Acc += FMath::Sign(Thrust) * Braking * 0.5f;	// thrust against the motion also brakes
		}
	}
	else
	{
		Acc = -FMath::Sign(ForwardSpeed) * FMath::Min(Coasting, FMath::Abs(ForwardSpeed) / Dt);
	}
	const float SideAcc = -FMath::Clamp(SideSpeed * SideRate, -SideGrip, SideGrip) * (1.f - 0.35f * FMath::Min(Air * 2.f, 1.f));
	Body->AddForce((Fwd * Acc + Side * SideAcc) * Grip, NAME_None, true);

	// ---- turning, leaning into the turn, and staying level with the ground
	const float SpeedK = FMath::Clamp(FMath::Abs(ForwardSpeed) / MaxSpeed, 0.f, 1.f);
	const float Steer = FMath::Clamp(Steering, -1.f, 1.f) * (ForwardSpeed < -80.f && Throttle < 0.f ? -1.f : 1.f);
	float WantYaw = FMath::DegreesToRadians(TurnRate) * Steer * FMath::Lerp(1.f, TurnAtSpeed, SpeedK) * (1.f + Air);
	const float YawNow = FVector::DotProduct(Spin, Up);
	const float Heading = FMath::Atan2(Fwd.Y, Fwd.X);
	Turning = FMath::Clamp(YawNow / FMath::Max(FMath::DegreesToRadians(TurnRate), 0.01f), -1.f, 1.f);
	const float Off = FMath::FindDeltaAngleRadians(Heading, HeldHeading);
	if (FMath::Abs(Steer) > 0.02f || Grip < 0.2f || (FMath::Abs(ForwardSpeed) > 200.f && (FMath::Abs(YawNow) > 0.12f || FMath::Abs(Off) > 0.2f)))
	{
		HeldHeading = Heading;	// steered, in the air, still coming out of a bend, or knocked off its line
	}
	else
	{
		WantYaw = FMath::Clamp(Off * 1.6f, -0.4f, 0.4f);	// with the bar let go it neither turns round when parked nor creeps off its line when it runs
	}
	const FVector YawAcc = Up * FMath::Clamp((WantYaw - YawNow) * TurnResponse / (1.f + TurnResponse * Dt), -4.f, 4.f) * FMath::Lerp(0.25f, 1.f, Grip);
	const float Bank = MaxBank * (YawNow / FMath::Max(FMath::DegreesToRadians(TurnRate), 0.01f)) * (0.25f + 0.75f * SpeedK);
	const float Nose = PitchWithThrust * (bBrake ? -1.2f * SpeedK : Thrust);
	const FVector Base = FMath::Lerp(FVector::UpVector, GroundUp, 0.85f).GetSafeNormal();
	const FVector Want = (Base + Side * FMath::Tan(FMath::DegreesToRadians(Bank)) - Fwd * FMath::Tan(FMath::DegreesToRadians(Nose))).GetSafeNormal();
	const float Wl = 2.f * UE_PI * LevelFrequency;
	const FVector Tilt = Spin - Up * YawNow;
	const FVector LevelAcc = (FVector::CrossProduct(Up, Want) * Wl * Wl - Tilt * 1.7f * Wl) / (1.f + 1.7f * Wl * Dt + Wl * Wl * Dt * Dt);
	Body->AddTorqueInRadians((YawAcc + LevelAcc * FMath::Lerp(0.35f, 1.f, Contact)) * Power, NAME_None, true);
}
