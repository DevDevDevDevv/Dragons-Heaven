#include "DHHoverBrain.h"

#include "Components/BoxComponent.h"
#include "DHBlast.h"
#include "DHHealthComponent.h"
#include "DHHoverMovementComponent.h"
#include "DHHoverVehicle.h"
#include "DHMech.h"
#include "DHVitalsComponent.h"
#include "DHWeaponComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"

UDHHoverBrain::UDHHoverBrain()
{
	PrimaryComponentTick.bCanEverTick = false;
}

void UDHHoverBrain::Felt(AActor* Causer)
{
	const ADHHoverVehicle* V = Cast<ADHHoverVehicle>(GetOwner());
	if (V && V->bAIEnabled && Causer && ADHMech::TeamOf(Causer) != V->Team && ADHMech::IsStanding(Causer) && (!Enemy.IsValid() || FMath::FRand() < 0.35f))
	{
		Enemy = Causer;
		SinceChoice = 0.f;
	}
}

bool UDHHoverBrain::Sees(const ADHHoverVehicle* V, const AActor* Who) const
{
	FHitResult H;
	const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHHoverSees), false, V);
	return !V->GetWorld()->LineTraceSingleByObjectType(H, V->GetActorLocation() + FVector(0, 0, 220), ADHMech::MiddleOf(Who), FCollisionObjectQueryParams(ECC_WorldStatic), Q);
}

void UDHHoverBrain::Choose(ADHHoverVehicle* V)
{
	SinceChoice = 0.f;
	Mates.Reset();
	for (TActorIterator<ADHHoverVehicle> It(V->GetWorld()); It; ++It)
	{
		if (*It != V && FVector::DistSquared2D(It->GetActorLocation(), V->GetActorLocation()) < FMath::Square(6000.f))
		{
			Mates.Add(*It);
		}
	}
	AActor* Best = nullptr;
	double Least = TNumericLimits<double>::Max();
	for (AActor* A : ADHMech::FoesOf(V, V->Team, Awareness))
	{
		const double D = FVector::Dist(A->GetActorLocation(), V->GetActorLocation()) * (A == Enemy.Get() ? 0.7 : 1.0) * (Sees(V, A) ? 1.0 : 1.6);
		if (D < Least)
		{
			Least = D;
			Best = A;
		}
	}
	if (Best != Enemy.Get())
	{
		Enemy = Best;
		Held = FVector::ZeroVector;
		Left = 0.f;
		bComing = true;
	}
	bSees = Best && Sees(V, Best);
}

/** Picks the next place to drive to. */
void UDHHoverBrain::Place(ADHHoverVehicle* V, float Away)
{
	const FVector Me = V->GetActorLocation(), It = Enemy->GetActorLocation(), Dir = (Me - It).GetSafeNormal2D(UE_SMALL_NUMBER, FVector::ForwardVector);
	if (FMath::FRand() < 0.35f)
	{
		Side = -Side;
	}
	if (Tactics.bRuns)
	{
		// in: close past one flank. Out: far beyond, bearing off to one side, and round
		const FVector Across(-Dir.Y, Dir.X, 0.);
		Goal = bComing ? It + Across * Side * FMath::FRandRange(700.f, 1300.f) - Dir * 1500.f : It - Dir * Tactics.Far * FMath::FRandRange(0.8f, 1.1f) + Across * Side * Tactics.Far * 0.5f;
		Left = 9.f;
		return;
	}
	const float Turn = Side * FMath::FRandRange(22.f, 60.f), Range = !bSees ? Tactics.Near * 0.7f : FMath::Clamp(Away + FMath::FRandRange(-1500.f, 1500.f), Tactics.Near, Tactics.Far);
	Goal = It + FRotator(0, Turn, 0).RotateVector(Dir) * Range;
	Left = Tactics.Patience * FMath::FRandRange(0.7f, 1.4f);
}

/** Steers for the goal, round whatever stands in the way. */
void UDHHoverBrain::Drive(ADHHoverVehicle* V, float Share, bool bRush)
{
	UDHHoverMovementComponent* H = V->Hover;
	const FVector Me = V->GetActorLocation(), To = Goal - Me, Dir = To.GetSafeNormal2D();
	const float Away = To.Size2D(), Speed = H->GetForwardSpeed(), Wide = V->Body->GetScaledBoxExtent().X * 0.6f;
	if (SincePath > 0.2f)
	{
		SincePath = 0.f;
		const UWorld* W = V->GetWorld();
		const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHHoverPath), false, V);
		const float Ahead = FMath::Min(700.f + FMath::Abs(Speed) * 1.1f, FMath::Max(Away, 600.f));
		float Best = TNumericLimits<float>::Max();
		const float Was = Bend;
		for (const float Turn : {0.f, 25.f, -25.f, 50.f, -50.f, 85.f, -85.f, 125.f, -125.f})
		{
			const FVector D = FRotator(0, Turn, 0).RotateVector(Dir), Foot = Me + FVector(0, 0, 60);
			float Cost = FMath::Abs(Turn) + FMath::Abs(Turn - Was) * 0.2f;
			FHitResult Hit;
			if (W->SweepSingleByObjectType(Hit, Foot, Foot + D * Ahead, FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(Wide), Q) && Hit.ImpactNormal.Z < 0.6f)
			{
				Cost += 220.f * (1.2f - Hit.Time);
			}
			FVector G, N;
			if (!FDHStock::Ground(W, Me + D * Ahead, G, N, 2500.f, 3500.f))
			{
				Cost += 400.f;
			}
			else
			{
				const float Rise = (G.Z - Me.Z) / Ahead;
				Cost += Rise > 0.55f || N.Z < 0.6f ? 170.f : FMath::Abs(Rise) * 60.f;
			}
			if (Cost < Best)
			{
				Best = Cost;
				Bend = Turn;
			}
		}
	}
	const FVector Way = FRotator(0, Bend, 0).RotateVector(Dir);
	const float Off = FMath::FindDeltaAngleDegrees(V->GetActorRotation().Yaw, Way.Rotation().Yaw);
	const float Dt = V->GetWorld()->GetDeltaSeconds();
	// pushed against something: back out of it
	Stuck = Share > 0.2f && FMath::Abs(Speed) < 60.f && Away > 500.f ? Stuck + Dt : FMath::Max(Stuck - Dt * 2.f, 0.f);
	if (Stuck > 2.2f)
	{
		Stuck = 0.f;
		Back = 1.6f;
		Side = -Side;
	}
	Back = FMath::Max(Back - Dt, 0.f);
	H->bBrake = false;
	if (Back > 0.f)
	{
		H->Throttle = -1.f;
		H->Steering = Side * 0.8f;
		H->bBoost = false;
		return;
	}
	H->Steering = FMath::Clamp(Off / 32.f, -1.f, 1.f);
	const float Close = FMath::Clamp((Away - 300.f) / FMath::Max(FMath::Square(FMath::Max(Speed, 0.f)) / FMath::Max(H->Braking, 1.f) * 0.6f, 400.f), 0.f, 1.f);
	const float Ahead = FMath::Cos(FMath::DegreesToRadians(FMath::Min(FMath::Abs(Off), 90.f)));
	H->Throttle = Share * FMath::Max(Ahead, 0.12f) * (Tactics.bRuns ? 1.f : Close);
	H->bBoost = bRush && Ahead > 0.85f && Away > 2500.f;
	H->bBrake = Share < 0.05f || (!bRush && !Tactics.bRuns && Close <= 0.f);
}

void UDHHoverBrain::Part(ADHHoverVehicle* V, float DeltaTime)
{
	const FVector Me = V->GetActorLocation();
	const float Long = V->Body->GetScaledBoxExtent().X;
	FVector Push = FVector::ZeroVector;
	for (const TWeakObjectPtr<AActor>& A : Mates)
	{
		const ADHHoverVehicle* O = Cast<ADHHoverVehicle>(A.Get());
		if (!O)
		{
			continue;
		}
		const FVector Off = Me - O->GetActorLocation();
		const float Room = Long + O->Body->GetScaledBoxExtent().X + 250.f, D = Off.Size2D();
		if (D < Room && FMath::Abs(Off.Z) < 600.f)
		{
			// straight on top of each other: each to its own side
			const FVector Way = D > 40.f ? Off.GetSafeNormal2D() : V->GetActorRightVector() * (V->GetUniqueID() > O->GetUniqueID() ? 1.f : -1.f);
			Push += Way * FMath::Square(1.f - D / Room) * 5200.f;
		}
	}
	if (!Push.IsNearlyZero() && V->Body->IsSimulatingPhysics())
	{
		V->Body->SetPhysicsLinearVelocity(Push.GetClampedToMaxSize(4000.f) * DeltaTime, true);
	}
}

void UDHHoverBrain::Think(float DeltaTime)
{
	ADHHoverVehicle* V = Cast<ADHHoverVehicle>(GetOwner());
	if (!V)
	{
		return;
	}
	Clock += DeltaTime;
	SinceChoice += DeltaTime;
	SincePath += DeltaTime;
	Left -= DeltaTime;
	Part(V, DeltaTime);
	if (Home.IsZero())
	{
		Home = V->GetActorLocation();
		// riders of one band do not all pick the same flank
		Side = V->GetUniqueID() & 1 ? 1.f : -1.f;
	}
	if (SinceChoice > 0.9f || (Enemy.IsValid() && !ADHMech::IsStanding(Enemy.Get())))
	{
		Choose(V);
	}
	if (!Enemy.IsValid())
	{
		V->Triggers(false, false);
		SinceLed += DeltaTime;
		if (SinceLed < 1.f)
		{
			// its place in the band runs ahead of it; what it is behind by, it makes up
			const FVector Fore = V->GetActorForwardVector().GetSafeNormal2D(), Off = LedTo - V->GetActorLocation();
			Goal = LedTo + Fore * (900.f + LedSpeed * 0.8f);
			Drive(V, 1.f, false);
			if (Back <= 0.f)
			{
				const float Want = FMath::Max(LedSpeed + FMath::Clamp(float(Off | Fore) * 0.55f, -LedSpeed, 1100.f), 0.f), Speed = V->Hover->GetForwardSpeed();
				V->Hover->Throttle = FMath::Clamp((Want - Speed) / 350.f, -0.5f, 1.f);
				V->Hover->bBrake = Want < 80.f;
			}
			V->AimPoint = V->GetActorLocation() + V->GetActorForwardVector() * 15000.f + FVector(0, 0, 150);
			return;
		}
		if (Roam <= 0.f)
		{
			Goal = Home;
		}
		else if (Left <= 0.f || FVector::DistSquared2D(Goal, V->GetActorLocation()) < FMath::Square(600.f))
		{
			Goal = Home + FRotator(0, FMath::FRand() * 360.f, 0).Vector() * Roam * FMath::FRandRange(0.4f, 1.f);
			Left = FMath::FRandRange(8.f, 16.f);
		}
		Drive(V, FVector::DistSquared2D(Goal, V->GetActorLocation()) < FMath::Square(500.f) ? 0.f : 0.4f, false);
		V->AimPoint = V->GetActorLocation() + V->GetActorForwardVector() * 15000.f + FVector(0, 0, 150);
		return;
	}
	const FVector Me = V->GetActorLocation();
	const float Away = FVector::Dist(Enemy->GetActorLocation(), Me);
	if (Tactics.bRuns)
	{
		// past it, or far enough out: the other half of the loop
		const bool bPast = bComing ? FVector::DistSquared2D(Goal, Me) < FMath::Square(1100.f) || ((Goal - Me).GetSafeNormal2D() | (Goal - Enemy->GetActorLocation()).GetSafeNormal2D()) < -0.2f : Away > Tactics.Far * 0.85f;
		if (bPast || Left <= 0.f)
		{
			bComing = !bComing;
			Place(V, Away);
		}
		else if (bComing)
		{
			// keeps the flank it chose while the enemy moves
			const FVector Dir = (Me - Enemy->GetActorLocation()).GetSafeNormal2D(), Across(-Dir.Y, Dir.X, 0.);
			// nose on it while there is room to shoot, then aside
			Goal = Away > 2600.f ? Enemy->GetActorLocation() + Across * Side * 250.f : Away > 1500.f ? Enemy->GetActorLocation() + Across * Side * 900.f - Dir * 1500.f : Goal;
		}
		// full speed only over a distance: a run at full speed is over before a shot is aimed
		Drive(V, Away > Tactics.Far * 1.5f ? 1.f : 0.62f, Away > Tactics.Far * 1.5f);
		if (V->Hover->GetForwardSpeed() > 1800.f && FMath::Abs(FMath::FindDeltaAngleDegrees(V->GetActorRotation().Yaw, (Goal - Me).Rotation().Yaw)) > 65.f)
		{
			V->Hover->bBrake = true;
		}
	}
	else
	{
		if (Left <= 0.f)
		{
			Place(V, Away);
		}
		const bool bThere = FVector::DistSquared2D(Goal, Me) < FMath::Square(700.f);
		Drive(V, bThere ? 0.f : 1.f, Away > Tactics.Far * 1.4f);
	}

	// ---- where the shot has to go: the enemy moves and the shell falls
	const UDHWeaponComponent* Gun = V->MainArm();
	FVector Mark = ADHMech::MiddleOf(Enemy.Get());
	if (Gun)
	{
		const float T = FMath::Min(FVector::Dist(Gun->GetMuzzle(), Mark) / FMath::Max(Gun->ShellSpeed, 1.f), 2.f);
		Mark += (Enemy->GetVelocity() * 0.9f - V->GetVelocity()) * T;
		Mark.Z -= 0.5f * V->GetWorld()->GetGravityZ() * Gun->ShellGravity * T * T;
	}
	// a person is small: spread as wide as for a machine, nothing would ever come near
	const float Loose = Tactics.Wander * Away / 10000.f * (UDHVitalsComponent::Of(Enemy.Get()) ? 0.45f : 2.f);
	Mark += FVector(FMath::PerlinNoise1D(Clock * 0.6f), FMath::PerlinNoise1D(Clock * 0.6f + 50.f), FMath::PerlinNoise1D(Clock * 0.7f + 90.f) * 0.4f) * Loose;
	Held = Held.IsZero() ? Mark : FMath::Lerp(Held, Mark, 1.f - FMath::Exp(-5.f * DeltaTime));
	V->AimPoint = Held;
	const auto On = [&](const UDHWeaponComponent* W, float Degrees) { return W && (W->GetForwardVector() | (Held - W->GetMuzzle()).GetSafeNormal()) > FMath::Cos(FMath::DegreesToRadians(Degrees)); };
	const bool bMain = bSees && Away < Tactics.Far * 1.5f && On(Gun, Tactics.Slack) && (Gun->Interval > 0.6f || FMath::Fmod(Clock, 2.6f) < 1.4f);
	V->Triggers(bMain, bSees && Away < Tactics.SecondRange && FMath::Fmod(Clock, 3.4f) < 1.5f);
}
