#include "DHLegs.h"

#include "Components/CapsuleComponent.h"
#include "DHAirship.h"
#include "DHAvocet.h"
#include "DHAvocetAnimInstance.h"
#include "DHBlast.h"
#include "DHCombatComponent.h"
#include "DHCoverComponent.h"
#include "DHFightComponent.h"
#include "DHFootMovement.h"
#include "DHSneakComponent.h"
#include "Engine/World.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"

UDHLegsComponent::UDHLegsComponent()
{
	// she calls it herself, before anything else asks where she is
	PrimaryComponentTick.bCanEverTick = false;
}

ADHAvocet* UDHLegsComponent::Her() const
{
	return Cast<ADHAvocet>(GetOwner());
}

FString UDHLegsComponent::Report() const
{
	static const TCHAR* Phases[] = {TEXT("ground"), TEXT("crouch"), TEXT("rise"), TEXT("fall")};
	static const TCHAR* Lands[] = {TEXT("none"), TEXT("small"), TEXT("normal"), TEXT("run"), TEXT("high"), TEXT("heavy")};
	return FString::Printf(TEXT("%s %.2f drop %.0f until %.2f land %s %.2f hard %.2f turn %.0f left %.0f slip %.0f pivot %.2f stop %.2f slope %.2f jumps %d landings %d pivots %d stops %d sink %.1f"),
		Phases[static_cast<int32>(S.Phase)], S.Since, S.Drop, S.Until, Lands[static_cast<int32>(S.Land)], S.LandSince, S.LandHard, S.Turn, S.TurnLeft, S.Slip, S.bPivot ? S.Pivot : -1.f,
		S.bStopping ? S.StopIn : -1.f, S.Slope, S.Jumps, S.Landings, S.Pivots, S.Stops, GetSink());
}

void UDHLegsComponent::Enter(EDHStep To)
{
	if (S.Phase != To)
	{
		S.Phase = To;
		S.Since = 0.f;
	}
}

/** Seconds until there is ground under her, along the way she falls. */
float UDHLegsComponent::Reach(const UDHFootMovement* M) const
{
	const ADHAvocet* A = Her();
	const float G = -M->GetGravityZ(), Half = A->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHLegs), false, A);
	FVector At = A->GetActorLocation() - FVector(0, 0, Half - 20.f), V = M->Velocity;
	// a few straight pieces of the curve are near enough
	const float Bit = 0.09f;
	for (int32 i = 0; i < 9; ++i)
	{
		const FVector To = At + V * Bit - FVector(0, 0, 0.5f * G * Bit * Bit);
		FHitResult H;
		if (V.Z < 120.f && GetWorld()->LineTraceSingleByChannel(H, At, To - FVector(0, 0, 20.f), ECC_Pawn, Q) && H.ImpactNormal.Z > 0.5f)
		{
			const float Way = FMath::Max(float(At.Z - 20.f - H.ImpactPoint.Z), 0.f), Speed = FMath::Max(float(-V.Z), 0.f);
			return i * Bit + (G > 1.f ? (FMath::Sqrt(Speed * Speed + 2.f * G * Way) - Speed) / G : 0.f);
		}
		At = To;
		V.Z -= G * Bit;
	}
	return 100.f;
}

void UDHLegsComponent::Begin(float Dt)
{
	ADHAvocet* A = Her();
	UDHFootMovement* M = A ? Cast<UDHFootMovement>(A->GetCharacterMovement()) : nullptr;
	if (!M || Dt <= 0.f)
	{
		return;
	}
	S.Since += Dt;
	S.LandSince += Dt;
	SinceGround += Dt;
	Asked = FMath::Max(Asked - Dt, 0.f);
	SlowLeft = FMath::Max(SlowLeft - Dt, 0.f);
	const FVector V = M->Velocity;
	// how far she has really come down since the last picture; more than her speed allows is a jump of the place and not a fall
	const double Z = A->GetActorLocation().Z;
	const float Sunk = FMath::Clamp(float(LastZ - Z), 0.f, (FMath::Max(float(-FMath::Min(V.Z, LastV.Z)), 0.f) - M->GetGravityZ() * Dt) * Dt);
	LastZ = Z;
	const bool bFalls = M->IsFalling(), bWalks = M->IsMovingOnGround();
	// a throw is not a jump: whoever is thrown flies as far as the blow was meant to carry
	const bool bOwn = A->Combat->CanMove();
	if (bFalls)
	{
		if (!bAir)
		{
			bAir = true;
			Rose = Fell = 0.f;
			bLeapt = bLeapt && V.Z > 0.f;
			CrouchLeft = -1.f;
		}
		Enter(V.Z > 0.f && bLeapt ? EDHStep::Rise : EDHStep::Fall);
		Rose += float(V.Z) * Dt;
		Fell = V.Z < 0.f ? Fell + Sunk : 0.f;
		S.Drop = Fell;
		M->GravityScale = !bOwn ? Thrown : V.Z > 0.f ? (bLeapt ? Up : Thrown) : Down;
		S.Until = Reach(M);
	}
	else
	{
		if (bAir && bWalks)
		{
			// the last bit of the way, down to the ground
			Fell += Sunk;
			Touch(M);
		}
		if (bAir || !bWalks)
		{
			bAir = bLeapt = false;
			Fell = Rose = 0.f;
		}
		if (bWalks)
		{
			SinceGround = 0.f;
		}
		S.Drop = 0.f;
		S.Until = 0.f;
		M->GravityScale = Down;
		Enter(CrouchLeft >= 0.f ? EDHStep::Crouch : EDHStep::Ground);
	}

	// ---- what the ground is like
	const FRotator Face(0.f, A->GetActorRotation().Yaw, 0.f);
	const FVector Flat(V.X, V.Y, 0.f);
	const float Speed = float(Flat.Size());
	const FVector N = bWalks && M->CurrentFloor.IsWalkableFloor() ? FVector(M->CurrentFloor.HitResult.ImpactNormal) : FVector::UpVector;
	const FVector Way = Speed > 20.f ? Flat / Speed : Face.Vector();
	const float Rise = N.Z > 0.2f ? -float(N.X * Way.X + N.Y * Way.Y) / float(N.Z) : 0.f;
	S.Slope = FMath::FInterpTo(S.Slope, FMath::Clamp(Rise, -1.f, 1.f), Dt, 9.f);
	S.Normal = Face.UnrotateVector(N);
	S.Slip = Speed > 60.f ? float(FRotator::NormalizeAxis(Way.Rotation().Yaw - Face.Yaw)) : 0.f;
	const FVector Gain = Face.UnrotateVector((V - LastV) / Dt);
	S.Accel = FMath::Vector2DInterpTo(S.Accel, FVector2D(Gain.X, Gain.Y).ClampAxes(-5000., 5000.), Dt, 18.f);
	LastV = V;

	// ---- the view: it sinks as she is caught, lags behind a jump and falls back in a sprint. None of it swings past its rest
	Sink.Step(0.f, 150.f, 24.5f, Dt);
	Trail.Step(bAir && bLeapt ? -Lazy * FMath::Clamp(Rose, 0.f, 130.f) : 0.f, 190.f, 27.6f, Dt);
	Further.Step(Back * FMath::Clamp((Speed - A->RunSpeed) / FMath::Max(A->SprintSpeed - A->RunSpeed, 1.f), 0.f, 1.f), 20.f, 9.f, Dt);

	if (!bDrove)
	{
		// nobody asks anything of her: the numbers she stands and is moved with
		S.Want = FVector2D::ZeroVector;
		S.bPivot = S.bStopping = bTurning = false;
		S.TurnLeft = S.TurnAll = 0.f;
		S.Turn = TurnNow = 0.f;
		CrouchLeft = -1.f;
		M->bUseSeparateBrakingFriction = false;
		M->BrakingDecelerationWalking = 1900.f;
		M->MaxAcceleration = Push;
		M->GroundFriction = Hold;
	}
	bDrove = false;
}

float UDHLegsComponent::Side(float Off, bool bMoves)
{
	ADHAvocet* A = Her();
	if (FMath::Abs(Off) < 172.f)
	{
		return Off >= 0.f ? 1.f : -1.f;
	}
	const UDHAvocetAnimInstance* Pose = Cast<UDHAvocetAnimInstance>(A->GetMesh()->GetAnimInstance());
	// the foot that comes down next is the outer one: after the left one the right, and over that she comes round to the left
	const float Way = bMoves && Pose ? (Pose->GetStride() < 0.5f ? -1.f : 1.f) : Off >= 0.f ? 1.f : -1.f;
	A->SetActorRotation(FRotator(0.f, A->GetActorRotation().Yaw + FRotator::NormalizeAxis(Off - Way * 176.f), 0.f));
	return Way;
}

void UDHLegsComponent::Touch(UDHFootMovement* M)
{
	ADHAvocet* A = Her();
	const float Speed = M->Velocity.Size2D();
	++S.Landings;
	S.LandSince = 0.f;
	S.LandSpeed = Speed;
	S.LandHard = FMath::Clamp(Fell / FMath::Max(Hard, 1.f), 0.f, 1.f);
	S.Land = Fell < StepDown ? EDHLand::Small : Fell >= Hard ? EDHLand::Heavy : Fell >= Deep ? EDHLand::High : Speed > A->WalkSpeed * 1.6f ? EDHLand::Run : EDHLand::Normal;
	Enter(EDHStep::Ground);
	// in m/s: what the fall has brought her to
	const float Came = FMath::Sqrt(2.f * FMath::Max(-M->GetGravityZ(), 1.f) * FMath::Max(Fell, 0.f)) * 0.01f;
	// a push that takes a critically damped spring exactly that far down
	Sink.V -= FMath::Min(Give * Came, GiveMost) * UE_EULERS_NUMBER * 12.25f;
	const bool bOwn = A->Combat->CanMove();
	if (bOwn && S.Land >= EDHLand::High)
	{
		const bool bHard = S.Land == EDHLand::Heavy;
		SlowKeeps = bHard ? HardKeeps : DeepKeeps;
		SlowLeft = SlowTime = bHard ? HardTime : DeepTime;
		M->MaxWalkSpeed = FMath::Min(M->MaxWalkSpeed, A->RunSpeed * SlowKeeps);
		M->Velocity.X *= SlowKeeps;
		M->Velocity.Y *= SlowKeeps;
	}
	if (S.Land != EDHLand::Small && !A->IsHidden())
	{
		const FVector Feet = A->GetActorLocation() - FVector(0, 0, A->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
		FDHStock::Play(this, TEXT("SW_DH_Step"), Feet, 0.22f + 0.4f * S.LandHard, 1.08f - 0.3f * S.LandHard, 1500.f);
		if (M->CurrentFloor.IsWalkableFloor() && FDHStock::IsSand(M->CurrentFloor.HitResult))
		{
			if (UNiagaraSystem* Puff = FDHStock::Fx(S.Land >= EDHLand::High ? TEXT("NS_DH_TouchHard") : TEXT("NS_DH_Touch")))
			{
				UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, Puff, Feet, FRotator::ZeroRotator, FVector::OneVector, true, true, ENCPoolMethod::AutoRelease);
			}
		}
	}
}

void UDHLegsComponent::Footfall(int32 Foot, const FVector& At)
{
	const ADHAvocet* A = Her();
	const UCharacterMovementComponent* M = A ? A->GetCharacterMovement() : nullptr;
	if (!M || !M->IsMovingOnGround() || A->IsHidden() || S.LandSince < 0.12f)
	{
		return;
	}
	const float Speed = M->Velocity.Size2D(), Share = FMath::Clamp(Speed / FMath::Max(A->RunSpeed, 1.f), 0.f, 1.5f);
	if (Share < 0.1f || (A->Sneak && A->Sneak->IsLow()))
	{
		return;
	}
	FDHStock::Play(this, TEXT("SW_DH_Step"), At, StepLoud * Share, (Foot ? 1.02f : 0.98f) * FMath::FRandRange(1.14f, 1.26f), 1300.f);
	if (Share > 0.8f && M->CurrentFloor.IsWalkableFloor() && FDHStock::IsSand(M->CurrentFloor.HitResult))
	{
		if (UNiagaraSystem* Puff = FDHStock::Fx(TEXT("NS_DH_Step")))
		{
			UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, Puff, At, FRotator::ZeroRotator, FVector::OneVector, true, true, ENCPoolMethod::AutoRelease);
		}
	}
}

void UDHLegsComponent::Launch(UDHFootMovement* M)
{
	ADHAvocet* A = Her();
	const float Speed = M->Velocity.Size2D();
	const float High = FMath::GetMappedRangeValueClamped(FVector2f(A->RunSpeed, A->SprintSpeed), FVector2f(Height, RunHeight), Speed);
	bLeapt = true;
	Asked = 0.f;
	CrouchLeft = -1.f;
	M->GravityScale = Up;
	// what carries her (a deck, a carriage) gives its own share when she leaves it
	M->Velocity.Z = FMath::Sqrt(2.f * FMath::Max(-M->GetGravityZ(), 1.f) * High);
	M->SetMovementMode(MOVE_Falling);
	A->JumpCurrentCount = 1;
	SinceGround = 10.f;
	S.bRunJump = Speed > A->WalkSpeed * 1.6f;
	S.bPivot = S.bStopping = false;
	S.Land = EDHLand::None;
	++S.Jumps;
}

float UDHLegsComponent::Limit(float Pace) const
{
	const float Hill = S.Slope > 0.f ? 1.f - Uphill * S.Slope : 1.f - Downhill * S.Slope;
	const float Slow = SlowLeft > 0.f ? FMath::Lerp(1.f, SlowKeeps, FMath::SmoothStep(0.f, 1.f, SlowLeft / FMath::Max(SlowTime, 0.01f))) : 1.f;
	return Pace * Hill * Slow;
}

void UDHLegsComponent::Drive(const FVector& Move, bool bHers, float Dt)
{
	ADHAvocet* A = Her();
	UDHFootMovement* M = A ? Cast<UDHFootMovement>(A->GetCharacterMovement()) : nullptr;
	if (!M || Dt <= 0.f)
	{
		return;
	}
	bDrove = true;
	const bool bWalks = M->IsMovingOnGround(), bAsks = bHers && !Move.IsNearlyZero(0.05);
	const FRotator Face(0.f, A->GetActorRotation().Yaw, 0.f);
	const FVector Flat(M->Velocity.X, M->Velocity.Y, 0.f);
	const float Speed = float(Flat.Size());
	const FVector Own = Face.UnrotateVector(bHers ? Move : FVector::ZeroVector);
	S.Want = FVector2D(Own.X, Own.Y);

	// ---- the jump
	if (CrouchLeft >= 0.f)
	{
		CrouchLeft -= Dt;
		if (!bHers || !bWalks)
		{
			CrouchLeft = -1.f;
		}
		else if (CrouchLeft < 0.f)
		{
			Launch(M);
		}
	}
	else if (Asked > 0.f && bHers && (bWalks || (M->IsFalling() && !bLeapt && SinceGround < Late)) && (SlowLeft <= 0.f || S.Land != EDHLand::Heavy))
	{
		S.Crouch = Speed < A->WalkSpeed * 1.2f && bWalks ? CrouchTime : 0.f;
		if (S.Crouch > 0.f)
		{
			Asked = 0.f;
			CrouchLeft = S.Crouch;
			Enter(EDHStep::Crouch);
		}
		else
		{
			Launch(M);
		}
	}

	// behind a wall, in the stance and along a gun somebody else says where she faces
	const bool bFree = M->bOrientRotationToMovement && !A->Cover->IsIn();
	const float Fast = FMath::Clamp((Speed - A->RunSpeed) / FMath::Max(A->SprintSpeed - A->RunSpeed, 1.f), 0.f, 1.f);

	// ---- a reversal at a run: the outer foot is planted, the body comes round over it and pushes off
	const float Against = bAsks && Speed > 1.f ? float(FRotator::NormalizeAxis(Move.Rotation().Yaw - Flat.Rotation().Yaw)) : 0.f;
	if (!S.bPivot && bFree && bWalks && bAsks && Speed > PivotSpeed && FMath::Abs(Against) > PivotAngle)
	{
		S.bPivot = true;
		++S.Pivots;
		PivotFor = 0.f;
		S.PivotFrom = Speed;
		const float Off = float(FRotator::NormalizeAxis(Move.Rotation().Yaw - Face.Yaw));
		S.PivotSide = Side(Off, true);
		// down to nothing under her brakes, and a little to come round and push off
		PivotAll = Speed / FMath::Max(PivotBrake, 1.f) + 0.14f;
	}
	if (S.bPivot)
	{
		PivotFor += Dt;
		S.Pivot = FMath::Clamp(PivotFor / PivotAll, 0.f, 1.f);
		S.PivotIn = FMath::Max(PivotAll - 0.14f - PivotFor, 0.f);
		if (PivotFor >= PivotAll || !bAsks || !bWalks || !bFree || (PivotFor > 0.05f && Speed > 60.f && FMath::Abs(Against) < 60.f))
		{
			S.bPivot = false;
		}
	}

	// ---- turning: it gathers speed and loses it again before she faces where she wants to
	if (bAsks && bFree && bWalks && !S.bPivot && !bTurning)
	{
		Side(float(FRotator::NormalizeAxis(Move.Rotation().Yaw - Face.Yaw)), false);
	}
	const float Left = bAsks ? float(FRotator::NormalizeAxis(Move.Rotation().Yaw - A->GetActorRotation().Yaw)) : 0.f;
	const float Most = S.bPivot ? (PivotFor < 0.05f ? PivotTurn * 0.35f : PivotTurn) : Speed < A->WalkSpeed ? TurnStill : FMath::Lerp(TurnRun, TurnSprint, Fast);
	const float WantTurn = bFree && bAsks ? FMath::Min(Most * (bWalks ? 1.f : 0.45f), FMath::Abs(Left) * TurnEase) : 0.f;
	TurnNow = FMath::FInterpConstantTo(TurnNow, WantTurn, Dt, TurnGather * (WantTurn < TurnNow ? 2.f : 1.f));
	if (!A->Cover->IsIn())
	{
		// never nothing: the engine takes no speed at all for one without end
		M->RotationRate.Yaw = FMath::Max(TurnNow, 15.f);
	}
	S.Turn = FMath::Abs(Left) > 0.5f ? TurnNow * FMath::Sign(Left) : 0.f;
	S.TurnLeft = Left;
	if (!bTurning && FMath::Abs(Left) > 40.f)
	{
		bTurning = true;
		S.TurnAll = Left;
		++S.Turns;
	}
	else if (bTurning && FMath::Abs(Left) < 6.f)
	{
		bTurning = false;
	}

	// ---- pushing, holding and braking
	// out of standing she comes round first and pushes off when she faces there, or she would slide away sideways
	const float Faced = bFree && bWalks ? FMath::GetMappedRangeValueClamped(FVector2f(50.f, 120.f), FVector2f(1.f, PushTurned), FMath::Abs(Left)) : 1.f;
	const float Slowly = 1.f - FMath::Clamp(Speed / FMath::Max(A->WalkSpeed, 1.f), 0.f, 1.f);
	M->MaxAcceleration = S.bPivot ? PivotBrake : FMath::Lerp(Push, PushSprint, FMath::Clamp((Speed - A->RunSpeed * 0.9f) / FMath::Max(A->RunSpeed * 0.1f, 1.f), 0.f, 1.f)) * FMath::Lerp(1.f, Faced, Slowly);
	M->GroundFriction = S.bPivot ? 1.f : FMath::Lerp(Hold, HoldFast, Fast);
	M->AirControl = AirPush;
	if (bAsks || !bWalks || !bHers)
	{
		S.bStopping = false;
	}
	else if (!S.bStopping && Speed > 40.f)
	{
		S.bStopping = true;
		S.StopFrom = Speed;
		++S.Stops;
	}
	if (S.bStopping)
	{
		// v' = -(b + f v): how long it still takes, and how far it still goes
		const float F = FMath::Max(BrakeHold, 0.01f), T = FMath::Loge(1.f + F * Speed / FMath::Max(Brake, 1.f)) / F;
		S.StopIn = T;
		S.StopWay = FMath::Max((Speed - Brake * T) / F, 0.f);
		if (Speed < 4.f)
		{
			S.bStopping = false;
			S.StopIn = S.StopWay = 0.f;
		}
	}
	// only out of a pace of her own: what a blow or a dodge leaves over is caught as hard as before
	const bool bOwnStop = S.bStopping && !A->Fight->IsFighting();
	M->bUseSeparateBrakingFriction = bOwnStop;
	M->BrakingFriction = BrakeHold;
	M->BrakingDecelerationWalking = bOwnStop ? Brake : 1900.f;
}
