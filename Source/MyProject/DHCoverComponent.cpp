#include "DHCoverComponent.h"

#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/PrimitiveComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "DHAvocet.h"
#include "DHCombatComponent.h"
#include "DHGunComponent.h"
#include "DHKeys.h"
#include "DHLockOnComponent.h"
#include "DHTram.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"

namespace DHCover
{
	/** The numbers the clips were drawn for, cm: see ArtCollection/Tools/av_cover.py. */
	constexpr float Off = 37.f, DrawnLow = 105.f, DrawnHigh = 172.f, PaceLow = 130.f, PaceHigh = 125.f;
	/** She stops this far from the end of the wall. */
	constexpr float Margin = 26.f;
	/** Felt at the height of her knees. */
	constexpr float Knee = 60.f;
	/** Steps of feeling along the wall. */
	constexpr float Bit = 10.f;
}

UDHCoverComponent::UDHCoverComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostPhysics;
}

ADHAvocet* UDHCoverComponent::Her() const
{
	return Cast<ADHAvocet>(GetOwner());
}

FVector UDHCoverComponent::Feet() const
{
	const ADHAvocet* C = Her();
	return C->GetActorLocation() - FVector(0, 0, C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
}

FVector UDHCoverComponent::Middle() const
{
	const ADHAvocet* C = Her();
	return IsIn() && C->GetMesh()->DoesSocketExist(TEXT("spine_03")) ? C->GetMesh()->GetSocketLocation(TEXT("spine_03")) : C->GetActorLocation();
}

// ---------------------------------------------------------------------------------------------- feeling for a wall
bool UDHCoverComponent::Line(FHitResult& Hit, const FVector& From, const FVector& To) const
{
	const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHCover), false, GetOwner());
	if (!GetWorld()->LineTraceSingleByChannel(Hit, From, To, ECC_Visibility, Q) || Hit.bStartPenetrating)
	{
		return false;
	}
	// nobody hides behind a person, a machine that may drive off, or a carriage that is moving
	const UPrimitiveComponent* On = Hit.GetComponent();
	const UPrimitiveComponent* Floor = Cast<UPrimitiveComponent>(Her()->GetMovementBaseObject());
	const FVector Along = Floor ? Floor->GetComponentVelocity() : FVector::ZeroVector;
	return On && !On->IsSimulatingPhysics() && !Cast<APawn>(Hit.GetActor()) && (On->GetComponentVelocity() - Along).SizeSquared() < 100.;
}

bool UDHCoverComponent::Feel(const FVector& From, const FVector& Into, float Far, FWall& Out) const
{
	const auto Up = [](float Z) { return FVector(0, 0, Z); };
	FHitResult Hit, Other;
	if (!Line(Hit, From + Up(DHCover::Knee), From + Into * Far + Up(DHCover::Knee)) || FMath::Abs(Hit.ImpactNormal.Z) > 0.4f)
	{
		Why = TEXT("nothing upright there");
		return false;
	}
	const FVector N = FVector(Hit.ImpactNormal.X, Hit.ImpactNormal.Y, 0.).GetSafeNormal(), S(-N.Y, N.X, 0.);
	const FVector On(Hit.ImpactPoint.X, Hit.ImpactPoint.Y, From.Z);
	// a post is not enough: it goes on to one side at least
	int32 Wide = 0;
	for (const float Beside : {-20.f, 20.f})
	{
		Wide += Line(Other, On + N * 40.f + S * Beside + Up(DHCover::Knee), On - N * 20.f + S * Beside + Up(DHCover::Knee)) && FMath::Abs(Other.Distance - 40.f) < 16.f ? 1 : 0;
	}
	if (!Wide)
	{
		Why = TEXT("too narrow");
		return false;
	}
	const auto Height = [&](const FVector& Face)
	{
		float Top = 0.f;
		if (Line(Other, Face + N * 45.f + Up(172.f), Face - N * 45.f + Up(172.f)))
		{
			Top = 200.f;
		}
		for (const float In : {3.f, 9.f, 18.f})
		{
			if (Top < 172.f && Line(Other, Face - N * In + Up(171.f), Face - N * In + Up(30.f)))
			{
				Top = FMath::Max(Top, static_cast<float>(Other.ImpactPoint.Z - From.Z));
			}
		}
		return Top;
	};
	float Top = Height(On), Deep = 0.f;
	if (Top < LeastTop && Line(Other, On + N * 45.f + Up(120.f), On - N * 75.f + Up(120.f)) && (Other.ImpactNormal | N) > 0.75)
	{
		// the plinth of a house: the wall stands a step further back. Any deeper and she would stand in the open
		Deep = FMath::Max(static_cast<float>((On - Other.ImpactPoint) | N), 0.f);
		Top = Height(On - N * Deep);
	}
	if (Top < LeastTop)
	{
		Why = FString::Printf(TEXT("only %.0f cm high"), Top);
		return false;
	}
	Out.At = On - N * Deep;
	Out.Off = DHCover::Off + Deep;
	Out.Normal = N;
	Out.Top = Top;
	return true;
}

float UDHCoverComponent::Along(float Way, float Far) const
{
	const FVector From = Feet(), Step = Right() * Way;
	float Got = 0.f;
	for (float D = DHCover::Bit; D <= Far + 0.1f; D += DHCover::Bit)
	{
		FHitResult Hit, Above;
		const FVector At = From + Step * D;
		if (!Line(Hit, At + FVector(0, 0, DHCover::Knee), At - Wall.Normal * (Wall.Off + 28.f) + FVector(0, 0, DHCover::Knee)))
		{
			break;
		}
		// it must still be as high as she needs it where she is
		const float Need = bLow ? LeastTop : LowTop;
		const FVector Over = FVector(Hit.ImpactPoint.X, Hit.ImpactPoint.Y, From.Z) - Wall.Normal * 8.f;
		if (!Line(Above, At + FVector(0, 0, Need - 4.f), At - Wall.Normal * (Wall.Off + 40.f) + FVector(0, 0, Need - 4.f))
			&& !(Line(Above, Over + FVector(0, 0, 171.f), Over + FVector(0, 0, 30.f)) && Above.ImpactPoint.Z - From.Z >= Need - 6.f))
		{
			break;
		}
		Got = D;
	}
	return Got;
}

FVector UDHCoverComponent::StandAt(const FWall& W) const
{
	return W.At + W.Normal * W.Off;
}

bool UDHCoverComponent::Fits(FVector& Stand) const
{
	const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHCoverFits), false, GetOwner());
	FHitResult Hit;
	if (!GetWorld()->LineTraceSingleByChannel(Hit, Stand + FVector(0, 0, 60.f), Stand - FVector(0, 0, 70.f), ECC_Pawn, Q) || Hit.bStartPenetrating || Hit.ImpactNormal.Z < 0.7f)
	{
		Why = Hit.bStartPenetrating ? TEXT("no room") : TEXT("no floor");
		return false;
	}
	Stand = Hit.ImpactPoint;
	if (GetWorld()->OverlapBlockingTestByChannel(Stand + FVector(0, 0, 92.f), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(28.f, 48.f), Q))
	{
		Why = TEXT("something stands there");
		return false;
	}
	return true;
}

bool UDHCoverComponent::Room(FWall& W, FVector& Stand) const
{
	const float Off = W.Off;
	for (const float More : {0.f, 9.f, 18.f, 30.f, 44.f})
	{
		W.Off = Off + More;
		Stand = StandAt(W);
		if (Fits(Stand))
		{
			return true;
		}
	}
	return false;
}

// ---------------------------------------------------------------------------------------------- getting in and out
bool UDHCoverComponent::Take()
{
	ADHAvocet* C = Her();
	const UDHTramLine* Trams = GetWorld()->GetSubsystem<UDHTramLine>();
	if (IsIn() || !C || !Clips.Num() || !C->GetCharacterMovement()->IsMovingOnGround() || !C->Combat->CanAct() || (Trams && Trams->GetRidden()))
	{
		return false;
	}
	const FVector From = Feet(), V = C->GetVelocity();
	const bool bRuns = V.Size2D() > 330.;
	// first where she is going, then where the player looks
	const float First = bRuns ? V.Rotation().Yaw : C->GetControlRotation().Yaw;
	float Best = TNumericLimits<float>::Max();
	FWall Found;
	FString Reason;
	for (const float Aside : {0.f, 18.f, -18.f, 38.f, -38.f, 62.f, -62.f, 90.f, -90.f, 130.f, -130.f, 180.f})
	{
		const float Far = FMath::Abs(Aside) < 45.f ? (bRuns ? RunReach : Reach) : FMath::Abs(Aside) < 100.f ? 130.f : 80.f;
		const FVector Into = FRotator(0, First + Aside, 0).Vector();
		FWall W;
		Why.Reset();
		if (!Feel(From, Into, Far, W))
		{
			Reason = Reason.IsEmpty() ? Why : Reason;
			continue;
		}
		// straight up to the wall from where the hand would touch it, or from where she stands, whichever is there
		const float Cost = FVector::Dist2D(W.At, From) + FMath::Abs(Aside) * 1.1f;
		FVector Stand;
		if (Cost < Best && Room(W, Stand) && FMath::Abs(Stand.Z - From.Z) < 45.)
		{
			Best = Cost;
			Found = W;
		}
		else if (!Why.IsEmpty())
		{
			Reason = Why;
		}
	}
	if (Best == TNumericLimits<float>::Max())
	{
		Why = Reason;
		return false;
	}
	Pose = FDHCoverPose();
	Settle(Found);
	const FVector Heading = V.SizeSquared2D() > 400. ? V : C->GetControlRotation().Vector();
	const float Sideways = Heading.GetSafeNormal2D() | Right();
	Side = Sideways < -0.12f ? -1.f : 1.f;
	Goal = StandAt(Wall);
	bVia = bRound = false;
	Phase = EPhase::Go;
	Clock = Lost = Away = Pressing = FireFor = Turn = 0.f;
	bReady = bPeeks = bPending = false;
	TurnRate = C->GetCharacterMovement()->RotationRate.Yaw;
	C->GetCharacterMovement()->RotationRate.Yaw = 0.f;
	return true;
}

void UDHCoverComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	UPrimitiveComponent* Floor = IsIn() ? Cast<UPrimitiveComponent>(Her()->GetMovementBaseObject()) : nullptr;
	Floor = Floor && Floor->Mobility == EComponentMobility::Movable ? Floor : nullptr;
	const FTransform Now = Floor ? Floor->GetComponentTransform() : FTransform::Identity;
	if (Floor && Under == Floor && !Now.Equals(UnderAt, 0.001))
	{
		const FTransform Step = UnderAt.Inverse() * Now;
		for (FVector* P : {&Wall.At, &Goal, &Via, &Home})
		{
			*P = Step.TransformPosition(*P);
		}
		Wall.Normal = Step.TransformVectorNoScale(Wall.Normal).GetSafeNormal2D();
	}
	Under = Floor;
	UnderAt = Now;
}

void UDHCoverComponent::Settle(const FWall& W)
{
	Wall = W;
	bLow = W.Top < LowTop;
}

void UDHCoverComponent::Leave()
{
	if (!IsIn())
	{
		return;
	}
	Phase = EPhase::None;
	bReady = bPeeks = bPending = false;
	Her()->GetCharacterMovement()->RotationRate.Yaw = TurnRate;
}

bool UDHCoverComponent::Corner(float Way, float Left)
{
	const FVector From = Feet(), On = Right() * Way;
	const auto Come = [&](const FWall& To)
	{
		// the view comes round with her, so that the same key still means the same way along the wall
		Turn = FMath::FindDeltaAngleDegrees(static_cast<float>(Wall.Normal.Rotation().Yaw), static_cast<float>(To.Normal.Rotation().Yaw));
		Onward = Way;
		Settle(To);
	};
	FWall W;
	// an inner corner: the next wall stands across her way
	if (Feel(From, On, DHCover::Off + 30.f, W) && (W.Normal | On) < -0.7)
	{
		FVector Stand = StandAt(W) + Wall.Normal * FMath::Max(Wall.Off - FVector::DotProduct(StandAt(W) - Wall.At, Wall.Normal), 0.);
		if (Fits(Stand))
		{
			Come(W);
			Goal = Stand;
			bVia = false;
			bRound = true;
			return true;
		}
	}
	// an outer one: round the end of this wall, and back towards it
	const FVector Past = From + On * (Left + DHCover::Bit * 0.5f + DHCover::Off + 4.f);
	if (Left <= DHCover::Margin + DHCover::Bit && Feel(Past - Wall.Normal * (Wall.Off + 34.f), -On, DHCover::Off + 40.f, W) && (W.Normal | On) > 0.7)
	{
		FVector Stand, Mid = Past;
		if (Room(W, Stand) && Fits(Mid))
		{
			Come(W);
			Goal = Stand;
			Via = Mid;
			bVia = bRound = true;
			return true;
		}
	}
	return false;
}

bool UDHCoverComponent::WalkTo(const FVector& To, float Pace)
{
	ADHAvocet* C = Her();
	const FVector Way = FVector(To.X - C->GetActorLocation().X, To.Y - C->GetActorLocation().Y, 0.);
	const float D = Way.Size();
	Speed = FMath::Clamp(D * 9.f, 60.f, Pace);
	C->GetCharacterMovement()->MaxWalkSpeed = Speed;
	if (D > 3.f)
	{
		C->AddMovementInput(Way / D);
	}
	return D < 9.f;
}

void UDHCoverComponent::Face(float Dt)
{
	// always round by the open side, never through the wall
	ADHAvocet* C = Her();
	const float Out = Wall.Normal.Rotation().Yaw, Want = FMath::FindDeltaAngleDegrees(Out, static_cast<float>((Right() * Side).Rotation().Yaw));
	const float Now = FMath::FindDeltaAngleDegrees(Out, static_cast<float>(C->GetActorRotation().Yaw));
	const float Rate = FMath::Clamp(FMath::Abs(Want - Now) * 9.f, 60.f, 620.f);
	C->SetActorRotation(FRotator(0, Out + FMath::FInterpConstantTo(Now, Want, Dt, Rate), 0));
}

void UDHCoverComponent::Show(const TCHAR* Name, float Dt, float Rate)
{
	const TObjectPtr<UAnimSequence>* Clip = Clips.Find(FName(*FString::Printf(TEXT("%s_%s"), Name, Side > 0.f ? TEXT("L") : TEXT("R"))));
	const UAnimSequence* Want = Clip ? Clip->Get() : nullptr;
	if (!Want)
	{
		return;
	}
	int32 Mine = INDEX_NONE, Least = 0;
	for (int32 i = 0; i < 4; ++i)
	{
		Mine = Pose.Layer[i].Clip == Want ? i : Mine;
		Least = Pose.Layer[i].Weight < Pose.Layer[Least].Weight ? i : Least;
	}
	if (Mine == INDEX_NONE)
	{
		Mine = Least;
		// the steps of one side go on in the clip of the other
		Pose.Layer[Mine] = {Want, 0.f, Pose.Weight < 0.02f ? 1.f : 0.f};
	}
	for (int32 i = 0; i < 4; ++i)
	{
		FDHCoverPose::FLayer& L = Pose.Layer[i];
		L.Weight = FMath::FInterpConstantTo(L.Weight, i == Mine ? 1.f : 0.f, Dt, 5.f);
		if (L.Clip)
		{
			L.Time = FMath::Fmod(L.Time + Dt * (i == Mine ? Rate : 1.f), L.Clip->GetPlayLength());
		}
	}
}

// ---------------------------------------------------------------------------------------------- every frame
bool UDHCoverComponent::Drive(APlayerController* Player, const FVector& Move, float Dt)
{
	ADHAvocet* C = Her();
	if (!C || !Player)
	{
		return false;
	}
	const bool bKey = FDHKeys::Hit(Player, EDHAct::Cover);
	const bool bGun = C->Gun->GetGun() != nullptr;
	const auto Fade = [&](float To, float Rate) { Pose.Weight = FMath::FInterpConstantTo(Pose.Weight, To, Dt, Rate); };
	if (!IsIn() && !(bKey && Take()))
	{
		Fade(0.f, 5.f);
		return false;
	}
	UCharacterMovementComponent* Mv = C->GetCharacterMovement();
	Clock += Dt;

	// ---- what takes her out of it: the key again, a jump, a dodge, a blow of her own, one that throws her, or the ground giving way
	const bool bFights = FDHKeys::Hit(Player, EDHAct::Dodge) || FDHKeys::Hit(Player, EDHAct::Jump) || (!bGun && (FDHKeys::Hit(Player, EDHAct::Strike) || FDHKeys::Hit(Player, EDHAct::Heavy)));
	if ((bKey && Clock > 0.2f) || bFights || !C->Combat->CanMove() || !Mv->IsMovingOnGround())
	{
		Leave();
		return false;
	}
	const FVector Look = FRotator(0, Player->GetControlRotation().Yaw, 0).Vector();
	if (FMath::Abs(Turn) > 0.5f)
	{
		const float Step = FMath::Clamp(Turn, -210.f * Dt, 210.f * Dt);
		Turn -= Step;
		if (!C->LockOn->GetTarget())
		{
			Player->SetControlRotation(Player->GetControlRotation() + FRotator(0, Step, 0));
		}
	}
	const bool bTurns = FMath::Abs(Turn) > 0.5f;
	const float Sideways = bTurns ? Onward * Move.Size2D() : Move | Right(), Back = bTurns ? 0.f : Move | Wall.Normal;
	const float Into = Look | -Wall.Normal;

	// ---- she wants away from it
	Away = Back > 0.6f && Phase != EPhase::Go && !bReady ? Away + Dt : 0.f;
	if (Away > 0.24f)
	{
		Leave();
		return false;
	}

	// ---- what she is asked to do from behind it
	FireFor = FMath::Max(FireFor - Dt, 0.f);
	const bool bEmpty = bGun && (C->Gun->GetLoaded() <= 0 || C->Gun->IsReloading());
	if (bGun && FDHKeys::Hit(Player, EDHAct::Fire))
	{
		if (bEmpty)
		{
			C->Gun->Trigger();		// which loads it, down here
		}
		else
		{
			bPending = true;
			FireFor = 1.1f;
		}
	}
	const bool bShoots = bGun && !bEmpty && (FDHKeys::Down(Player, EDHAct::Aim) || FireFor > 0.f);
	const bool bLooks = !bGun && FDHKeys::Down(Player, EDHAct::Guard);
	bPeeks = false;
	Pose.High = FMath::FInterpTo(Pose.High, bLow ? 0.f : 1.f, Dt, 8.f);
	Pose.Hips = FMath::FInterpTo(Pose.Hips, bLow ? FMath::Clamp(Wall.Top - DHCover::DrawnLow, -14.f, 20.f) : FMath::Clamp(Wall.Top - DHCover::DrawnHigh, -36.f, 0.f), Dt, 8.f);
	const TObjectPtr<UAnimSequence>* Held = Clips.Find(TEXT("Gun"));
	Pose.Gun = bGun && Held ? Held->Get() : nullptr;

	switch (Phase)
	{
	case EPhase::Go:
	{
		const FVector At = C->GetActorLocation();
		if (bVia && WalkTo(Via, 230.f))
		{
			bVia = false;
			Clock = FMath::Min(Clock, 0.4f);
		}
		const bool bThere = !bVia && WalkTo(Goal, bRound ? 230.f : FMath::Max(380.f, static_cast<float>(C->GetVelocity().Size2D())));
		const float D = FVector::Dist2D(At, Goal);
		if (bRound || D < 80.f)
		{
			Face(Dt);
			Fade(1.f, 5.5f);
			Show(bRound ? (bLow ? TEXT("LowGo") : TEXT("HighGo")) : bLow ? TEXT("Low") : TEXT("High"), Dt, 1.f);
		}
		else
		{
			C->SetActorRotation(FMath::RInterpConstantTo(C->GetActorRotation(), (Goal - At).GetSafeNormal2D().Rotation(), Dt, 620.f));
		}
		if (bThere || (D < 24.f && Clock > 0.7f))
		{
			Phase = EPhase::In;
			Clock = Lost = 0.f;
		}
		else if (Clock > 1.8f)
		{
			Leave();
			return false;
		}
		return true;
	}
	case EPhase::Out:
	{
		// past the end of the wall, on her feet, until she is done
		Fade(0.f, 6.f);
		if (Pose.Weight > 0.02f)
		{
			Show(TEXT("HighGo"), Dt, 1.f);
		}
		const bool bThere = WalkTo(Goal, 400.f);
		bReady = bReady || bThere || Clock > 0.7f;
		if (bReady && bPending)
		{
			bPending = false;
			FireFor = 1.1f;
			C->Gun->Trigger();
		}
		if (!bShoots)
		{
			bReady = bPending = false;
			Phase = EPhase::Back;
			Clock = 0.f;
		}
		return true;
	}
	case EPhase::Back:
	{
		const bool bThere = WalkTo(Home, 360.f);
		Side = OutSide;
		Face(Dt);
		Fade(1.f, 5.f);
		Show(bLow ? TEXT("LowGo") : TEXT("HighGo"), Dt, 1.6f);
		if (bShoots && Clock > 0.15f)
		{
			Phase = EPhase::Out;
			Clock = 0.f;
		}
		else if (bThere || Clock > 0.9f)
		{
			Phase = EPhase::In;
			Clock = Lost = 0.f;
		}
		return true;
	}
	default:
		break;
	}

	// ---- behind it: she keeps to the wall wherever it goes
	FWall W;
	if (Feel(Feet(), -Wall.Normal, Wall.Off + 60.f, W) && (W.Normal | Wall.Normal) > 0.5)
	{
		Lost = 0.f;
		W.Off = FMath::Max(W.Off, Wall.Off);
		Settle(W);
		const float Err = FVector::DotProduct(Feet() - Wall.At, Wall.Normal) - Wall.Off;
		C->AddActorWorldOffset(-Wall.Normal * Err * FMath::Min(Dt * 9.f, 1.f), true);
	}
	else if ((Lost += Dt) > 0.25f)
	{
		Leave();
		return false;
	}
	Ends[0] = Along(-1.f, 60.f);
	Ends[1] = Along(1.f, 60.f);

	// ---- shooting: over it, or out past its end
	bool bOver = false;
	if (bShoots)
	{
		bOver = (bLow && Wall.Top <= OverTop) || Into < 0.15f;
		if (!bOver)
		{
			// the end that lies towards what she looks at, else the nearer one
			const float Far[2] = {Along(-1.f, EndReach), Along(1.f, EndReach)};
			const float Lean = (Look | Right()) + (Side > 0.f ? 0.12f : -0.12f);
			int32 Which = Lean > 0.f ? 1 : 0;
			if (Far[Which] >= EndReach - 1.f || (FMath::Abs(Lean) < 0.3f && Far[1 - Which] < Far[Which] - 25.f))
			{
				Which = 1 - Which;
			}
			if (Far[Which] < EndReach - 1.f)
			{
				OutSide = Which ? 1.f : -1.f;
				// the gun is in her right hand: to the left she has to come out further
				FVector Stand = Feet() + Right() * OutSide * (Far[Which] + DHCover::Bit * 0.5f + (Which ? 30.f : 46.f));
				Home = Feet() + Right() * OutSide * (Far[Which] - DHCover::Margin);
				if (Fits(Stand))
				{
					Goal = Stand;
					Side = OutSide;
					Phase = EPhase::Out;
					Clock = 0.f;
					return true;
				}
			}
			bPending = false;
			FireFor = 0.f;
		}
	}
	else
	{
		bPending = false;
	}

	// ---- moving along it
	const float Pace = (bLow ? LowSpeed : HighSpeed) * (FDHKeys::Down(Player, EDHAct::Sprint) ? 1.35f : 1.f);
	float Go = FMath::Abs(Sideways) > 0.3f ? FMath::Sign(Sideways) * FMath::Min(FMath::Abs(Sideways) * 1.2f, 1.f) : 0.f;
	if (bLooks && !bLow)
	{
		// to look round the end of it she goes to that end first
		const float Far[2] = {Along(-1.f, EndReach), Along(1.f, EndReach)};
		const int32 Mine = Side > 0.f ? 1 : 0, Which = Far[Mine] < EndReach - 1.f ? Mine : 1 - Mine;
		Go = Far[Which] < EndReach - 1.f ? (Which ? 1.f : -1.f) : 0.f;
		bPeeks = Go != 0.f && Far[Which] <= DHCover::Margin + DHCover::Bit;
	}
	else if (bLooks)
	{
		bPeeks = true;
	}
	if (Go != 0.f && !bOver)
	{
		Side = FMath::Sign(Go);
	}
	const float Left = Ends[Go > 0.f ? 1 : 0];
	FHitResult Block;
	const bool bWall = Go != 0.f && Line(Block, Feet() + FVector(0, 0, DHCover::Knee), Feet() + Right() * FMath::Sign(Go) * (DHCover::Off + 6.f) + FVector(0, 0, DHCover::Knee));
	const bool bEnd = Go != 0.f && (Left <= DHCover::Margin || bWall);
	Pressing = bEnd && !bLooks && !bShoots ? Pressing + Dt : 0.f;
	if (Pressing > 0.3f)
	{
		Pressing = 0.f;
		if (Corner(FMath::Sign(Go), Left))
		{
			Phase = EPhase::Go;
			Clock = 0.f;
			return true;
		}
		Pressing = -0.4f;
	}
	Speed = bOver ? 120.f : bPeeks ? 70.f : Pace;
	Mv->MaxWalkSpeed = Speed;
	const bool bMoves = Go != 0.f && !bEnd && !(bPeeks && !bLow);
	if (bMoves)
	{
		C->AddMovementInput(Right() * Go);
	}
	else if (bEnd)
	{
		// no sliding on past the end of it
		Mv->Velocity = FVector::ZeroVector;
	}

	// ---- what it looks like
	bReady = bOver && Pose.Weight < 0.45f;
	if (bReady && bPending)
	{
		bPending = false;
		FireFor = 1.1f;
		C->Gun->Trigger();
	}
	Fade(bOver ? 0.f : 1.f, bOver ? 5.5f : 4.6f);
	if (!bOver && C->Gun->GetRaise() < 0.6f)
	{
		Face(Dt);
	}
	const float V = C->GetVelocity().Size2D();
	const bool bSteps = V > 22.f && !bPeeks;
	Show(bPeeks ? (bLow ? TEXT("LowPeek") : TEXT("HighPeek")) : bSteps ? (bLow ? TEXT("LowGo") : TEXT("HighGo")) : bLow ? TEXT("Low") : TEXT("High"), Dt, bSteps ? V / (bLow ? DHCover::PaceLow : DHCover::PaceHigh) : 1.f);
	return true;
}

FString UDHCoverComponent::Report() const
{
	static const TCHAR* Phases[] = {TEXT("none"), TEXT("going"), TEXT("in"), TEXT("out"), TEXT("back")};
	const ADHAvocet* C = Her();
	if (!IsIn() && Pose.Weight <= 0.f)
	{
		return FString::Printf(TEXT("none, last try: %s"), *Why);
	}
	return FString::Printf(TEXT("%s %s side %.0f top %.0f ends %.0f %.0f off %.1f weight %.2f%s%s head %.0f chest %.0f yaw to wall %.0f"), Phases[int32(Phase)], bLow ? TEXT("low") : TEXT("high"), Side, Wall.Top, Ends[0], Ends[1],
		FVector::DotProduct(Feet() - Wall.At, Wall.Normal), Pose.Weight, bPeeks ? TEXT(" peeks") : TEXT(""), bReady ? TEXT(" ready") : TEXT(""), C->GetMesh()->GetSocketLocation(TEXT("head")).Z - Feet().Z,
		C->GetMesh()->GetSocketLocation(TEXT("spine_03")).Z - Feet().Z, FMath::FindDeltaAngleDegrees(static_cast<float>((-Wall.Normal).Rotation().Yaw), static_cast<float>(C->GetActorRotation().Yaw)));
}
