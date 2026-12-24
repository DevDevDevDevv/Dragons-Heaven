#include "DHFighterBrain.h"

#include "DHArmsComponent.h"
#include "DHBlast.h"
#include "DHCombatComponent.h"
#include "DHDragonsFire.h"
#include "DHFightComponent.h"
#include "DHFighter.h"
#include "DHGunComponent.h"
#include "DHHoverVehicle.h"
#include "DHMech.h"
#include "DHSky.h"
#include "DHSpeeder.h"
#include "DHVitalsComponent.h"
#include "DHWeaponData.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"

UDHFighterBrain::UDHFighterBrain()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PrePhysics;
}

FString UDHFighterBrain::Mood() const
{
	static const TCHAR* Names[] = {TEXT("idle"), TEXT("closing in"), TEXT("waiting"), TEXT("attacking"), TEXT("backing off"), TEXT("running"), TEXT("shooting"), TEXT("searching")};
	return Names[static_cast<int32>(State)];
}

void UDHFighterBrain::Look(ADHFighter* Me)
{
	SinceLook = 0.f;
	const FVector At = Me->GetActorLocation();
	const uint8 Side_ = Me->Vitals->Team;
	AActor* Best = nullptr;
	AActor* Fear = nullptr;
	const bool bKnows = IsAlert() || Me->Vitals->SinceHit() < 4.f, bGun = GunSlot >= 0;
	const FVector Ahead = Me->GetActorForwardVector();
	// flying sand hides whoever keeps his distance
	const UDHSkySubsystem* Sky = UDHSkySubsystem::Get(Me);
	const float Clear = Sky ? 1.f - .55f * Sky->GetStorm() : 1.f;
	float Least = FMath::Square((bKnows ? ChaseRange : SightRange) * Clear), Dread = FMath::Square(MachineFear);
	for (TActorIterator<APawn> It(Me->GetWorld()); It; ++It)
	{
		APawn* P = *It;
		if (P == Me || P->IsHidden())
		{
			continue;
		}
		const float D = FVector::DistSquared(P->GetActorLocation(), At);
		const UDHVitalsComponent* V = UDHVitalsComponent::Of(P);
		if (!V)
		{
			// a machine of the other side, with someone in it, is nothing to box with
			const ADHMech* M = Cast<ADHMech>(P);
			const ADHHoverVehicle* Car = Cast<ADHHoverVehicle>(P);
			if (ADHMech::TeamOf(P) == Side_ || !ADHMech::IsStanding(P) || !(P->GetController() || (M && M->bAIEnabled) || (Car && Car->bAIEnabled)))
			{
				continue;
			}
			// a speeder is only stepped aside for; with a gun one stands up to anything that is not right overhead
			const float Shy = FMath::Square(P->IsA<ADHSpeeder>() ? 650.f : MachineFear * (bGun ? 0.55f : 1.f));
			if (D < FMath::Min(Dread, Shy))
			{
				Dread = D;
				Fear = P;
			}
			if (!bGun)
			{
				continue;
			}
		}
		else if (V->Team == Side_ || !V->IsAlive())
		{
			continue;
		}
		if (D * (P == Enemy.Get() ? 0.6f : 1.f) > Least)
		{
			continue;
		}
		if (Senses)
		{
			// what he sees and hears has been weighed already
			if (Senses->Knows(*P))
			{
				Least = D * (P == Enemy.Get() ? 0.6f : 1.f);
				Best = P;
			}
			continue;
		}
		// who suspects nothing sees what is before them, and hears what is right behind
		if (!bKnows && D > FMath::Square(SightRange * Clear * 0.28f) && ((P->GetActorLocation() - At).GetSafeNormal2D() | Ahead) < 0.15f)
		{
			continue;
		}
		if (bPosted && !Leader.IsValid() && Route.IsEmpty() && Me->Vitals->SinceHit() > 6.f && FVector::DistSquared2D(P->GetActorLocation(), Post) > FMath::Square(Leash + SightRange))
		{
			continue;
		}
		FHitResult H;
		const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHFighterSees), false, Me);
		if (P == Enemy.Get() || !Me->GetWorld()->LineTraceSingleByObjectType(H, At + FVector(0, 0, 60), P->GetActorLocation() + FVector(0, 0, 60), FCollisionObjectQueryParams(ECC_WorldStatic), Q))
		{
			Least = D * (P == Enemy.Get() ? 0.6f : 1.f);
			Best = P;
		}
	}
	if (Best)
	{
		LastSeen = Best->GetActorLocation();
		Alert = 9.f;
	}
	Enemy = Best;
	Danger = Fear;
	if (Best && !Senses && SinceShout > 2.5f)
	{
		Shout(Me);
	}
}

void UDHFighterBrain::Shout(ADHFighter* Me)
{
	SinceShout = 0.f;
	for (TActorIterator<ADHFighter> It(Me->GetWorld()); It; ++It)
	{
		if (*It != Me && It->Vitals->Team == Me->Vitals->Team && It->Vitals->IsAlive() && FVector::DistSquared(It->GetActorLocation(), Me->GetActorLocation()) < FMath::Square(Squad != 0 && It->Brain->Squad == Squad ? 9000.f : 1800.f))
		{
			It->Brain->Rouse(Enemy.Get());
		}
	}
}

void UDHFighterBrain::Rouse(AActor* Who)
{
	if (!Who)
	{
		return;
	}
	if (Senses)
	{
		Senses->Told(Who, Who->GetActorLocation());
		return;
	}
	if (!Enemy.IsValid())
	{
		LastSeen = Who->GetActorLocation();
	}
	Alert = FMath::Max(Alert, 8.f);
}

void UDHFighterBrain::Carry(const FTransform& Step)
{
	const float Turn = Step.Rotator().Yaw;
	for (FVector* P : {&Post, &Spot, &LastSeen, &Stroll, &Here, &HereOf})
	{
		// one that has never been set stays unset
		*P = P->IsZero() ? *P : Step.TransformPosition(*P);
	}
	for (FVector& P : Route)
	{
		P = Step.TransformPosition(P);
	}
	PostYaw = FRotator::NormalizeAxis(PostYaw + Turn);
}

bool UDHFighterBrain::MayAttack(const ADHFighter* Me) const
{
	int32 Busy = 0;
	for (TActorIterator<ADHFighter> It(Me->GetWorld()); It; ++It)
	{
		if (*It != Me && It->Brain && It->Brain->State == EMood::Attack && It->Brain->Enemy == Enemy && It->Vitals->IsAlive())
		{
			++Busy;
		}
	}
	return Busy < Together;
}

bool UDHFighterBrain::MayShoot(const ADHFighter* Me) const
{
	int32 Busy = 0;
	for (TActorIterator<ADHFighter> It(Me->GetWorld()); It; ++It)
	{
		Busy += *It != Me && It->Brain && It->Brain->bFiring && It->Brain->Enemy == Enemy && It->Vitals->IsAlive() ? 1 : 0;
	}
	return Busy < Shooting.Together;
}

int32 UDHFighterBrain::Hand(const ADHFighter* Me, const AActor* E, float Gap)
{
	if (!E && Alert <= 0.f)
	{
		return INDEX_NONE;
	}
	if (GunSlot < 0 || BladeSlot < 0 || !E)
	{
		return GunSlot >= 0 ? GunSlot : BladeSlot;
	}
	return bNearby && UDHVitalsComponent::Of(E) ? BladeSlot : GunSlot;
}

void UDHFighterBrain::PickSpot(ADHFighter* Me, const AActor* E, bool bHide)
{
	const UWorld* W = Me->GetWorld();
	const FVector At = Me->GetActorLocation(), Foe = ADHMech::MiddleOf(E);
	const float Feet = Me->GetSimpleCollisionHalfHeight(), Mid = (Shooting.Near + Shooting.Far) * 0.5f;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHFighterSpot), false, Me);
	Q.AddIgnoredActor(E);
	const float Gap = FVector::Dist2D(At, Foe);
	const FVector Dir = (Foe - At).GetSafeNormal2D();
	float Best = TNumericLimits<float>::Max();
	Spot = At;
	for (int32 I = 0; I < 11; ++I)
	{
		FVector To = At;
		if (I > 0)
		{
			// round about, and when it is too near or too far, that way
			const float Lean = Gap > Shooting.Far ? 1.f : Gap < Shooting.Near ? -1.f : 0.f;
			To += (FRotator(0, FMath::FRandRange(-180.f, 180.f), 0).Vector() + Dir * Lean).GetSafeNormal2D() * FMath::FRandRange(250.f, Lean != 0.f ? 1100.f : 650.f);
		}
		FVector G, N;
		if (!FDHStock::Ground(W, To, G, N, 150.f, 700.f) || N.Z < 0.7f || FMath::Abs(G.Z - (At.Z - Feet)) > 260.f)
		{
			continue;
		}
		const float Away = FVector::Dist2D(G, Foe);
		float Cost = FMath::Abs(Away - Mid) * 0.05f + FMath::Max(Shooting.Near - Away, 0.f) * 0.5f + FMath::Max(Away - Shooting.Far, 0.f) * 0.3f + FVector::Dist2D(G, At) * 0.06f + FMath::FRand() * 30.f;
		FHitResult H;
		if (I > 0 && W->LineTraceSingleByObjectType(H, At, G + FVector(0, 0, Feet), FCollisionObjectQueryParams(ECC_WorldStatic), Q))
		{
			Cost += 300.f;
		}
		const bool bOpen = !W->LineTraceTestByChannel(G + FVector(0, 0, 140.f), Foe, ECC_Visibility, Q);
		const FVector Low = G + FVector(0, 0, 55.f);
		const bool bLow = W->LineTraceTestByChannel(Low, Low + (Foe - G).GetSafeNormal2D() * 260.f, ECC_Visibility, Q);
		Cost += bHide ? (bOpen ? (bLow ? 120.f : 400.f) : 0.f) : (bOpen ? 0.f : 450.f);
		Cost -= bLow && bOpen && !bHide ? 170.f : 0.f;
		for (TActorIterator<ADHFighter> It(W); It; ++It)
		{
			if (*It != Me && It->Vitals->IsAlive() && !It->IsHidden())
			{
				Cost += FVector::DistSquared2D(It->GetActorLocation(), G) < FMath::Square(230.f) ? 150.f : 0.f;
				Cost += It->Brain->bMoving && FVector::DistSquared2D(It->Brain->Spot, G) < FMath::Square(200.f) ? 150.f : 0.f;
			}
		}
		if (Cost < Best)
		{
			Best = Cost;
			Spot = G + FVector(0, 0, Feet);
		}
	}
	SpotAge = Travel = 0.f;
	bMoving = FVector::DistSquared2D(Spot, At) > FMath::Square(90.f);
}

void UDHFighterBrain::Shoot(ADHFighter* Me, AActor* E, float Gap, const FVector& Dir, float DeltaTime)
{
	UDHGunComponent* G = Me->Gun;
	const UDHWeaponData* W = G->GetGun();
	const FVector At = Me->GetActorLocation(), Eye = At + FVector(0, 0, 62.f);
	SinceSee += DeltaTime;
	SpotAge += DeltaTime;
	if (SinceSee > 0.22f)
	{
		SinceSee = 0.f;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(DHFighterAims), false, Me);
		Q.AddIgnoredActor(E);
		const FVector Foe = ADHMech::MiddleOf(E);
		bSees = !Me->GetWorld()->LineTraceTestByChannel(Eye, Foe, ECC_Visibility, Q);
		// one's own people are not shot through
		for (TActorIterator<ADHFighter> It(Me->GetWorld()); bSees && It; ++It)
		{
			bSees = *It == Me || *It == E || It->Vitals->Team != Me->Vitals->Team || !It->Vitals->IsAlive() || FMath::PointDistToSegmentSquared(It->GetActorLocation(), Eye + Dir * 60.f, Foe) > FMath::Square(45.f);
		}
	}
	Blind = bSees ? 0.f : Blind + DeltaTime;
	Pause -= DeltaTime;
	Me->Fight->SetBlock(false);
	G->SetView(Eye, (ADHMech::MiddleOf(E) - Eye).GetSafeNormal(), E);

	const bool bLoading = G->IsReloading() || G->GetLoaded() <= 0;
	if (Guide && Blind > 1.5f && !bMoving)
	{
		// walls between them: round through the doors, with the gun down, until he sees again
		G->SetAim(false);
		bFiring = false;
		ShotsLeft = 0;
		OnTarget = 0.f;
		Go(Me, Toward(Me, E->GetActorLocation()), RunSpeed, DeltaTime);
		return;
	}
	if (!bMoving && ((Blind > 1.1f && SpotAge > 1.4f) || (SpotAge > 1.5f && (Gap < Shooting.Near * 0.55f || Gap > Shooting.Far * 1.2f)) || SpotAge > 12.f))
	{
		PickSpot(Me, E, false);
	}
	if (bMoving)
	{
		// in the open one runs, close by one goes over with the gun up
		const FVector Way = Spot - At;
		Travel += DeltaTime;
		const bool bFar = Way.Size2D() > 330.f || !bSees;
		G->SetAim(!bFar && !bLoading);
		bFiring = false;
		ShotsLeft = 0;
		OnTarget = 0.f;
		Go(Me, Way.GetSafeNormal2D(), bFar ? RunSpeed : 210.f, DeltaTime);
		if (Way.SizeSquared2D() < FMath::Square(70.f) || Travel > 4.5f)
		{
			bMoving = false;
			SpotAge = 0.f;
		}
		return;
	}
	const bool bAims = bSees && !bLoading;
	G->SetAim(bAims);
	OnTarget = bAims ? OnTarget + DeltaTime : 0.f;
	G->Wander = Shooting.Wander * (1.f + 1.3f * FMath::Exp(-OnTarget * 0.9f)) + FMath::Min(E->GetVelocity().Size2D(), 1500.f) * 0.0011f;
	// a step or two to the side while there is nothing else to do
	Go(Me, bAims && ShotsLeft <= 0 && FMath::Fmod(Clock + Me->GetUniqueID() * 0.61f, 5.f) < 1.6f ? Dir.RotateAngleAxis(90.f * Side, FVector::UpVector) * 0.8f : FVector::ZeroVector, 150.f, DeltaTime);
	if (bLoading || !W)
	{
		bFiring = false;
		ShotsLeft = 0;
		if (SpotAge > 1.2f && G->GetSinceShot() < 0.6f && FMath::FRand() < 0.35f)
		{
			PickSpot(Me, E, true);
		}
		return;
	}
	if (ShotsLeft > 0)
	{
		if (G->GetLoaded() < LastLoaded)
		{
			--ShotsLeft;
		}
		LastLoaded = G->GetLoaded();
		if (ShotsLeft > 0 && bSees)
		{
			G->Trigger();
			return;
		}
		ShotsLeft = 0;
		bFiring = false;
		Pause = Shooting.Rest * FMath::FRandRange(0.7f, 1.5f);
		if (SpotAge > 2.f && FMath::FRand() < Shooting.Restless)
		{
			PickSpot(Me, E, false);
		}
		return;
	}
	if (Pause <= 0.f && OnTarget > Shooting.Aim && MayShoot(Me))
	{
		ShotsLeft = FMath::Max(1, FMath::RoundToInt(Shooting.Burst * FMath::FRandRange(0.7f, 1.3f)));
		LastLoaded = G->GetLoaded();
		bFiring = true;
	}
}

float UDHFighterBrain::Distance(const FVector& From, const FVector& To) const
{
	const float Up = FMath::Abs(To.Z - From.Z);
	return FVector::Dist2D(From, To) + (Guide && Up > 170.f ? Up * 3.f : 0.f);
}

FVector UDHFighterBrain::Toward(const ADHFighter* Me, const FVector& To) const
{
	const FVector At = Me->GetActorLocation();
	FVector Next;
	return ((Guide && Guide(At, To, Next) ? Next : To) - At).GetSafeNormal2D();
}

void UDHFighterBrain::Rest(ADHFighter* Me, float DeltaTime)
{
	if (bBusy)
	{
		Go(Me, FVector::ZeroVector, 150.f, DeltaTime);
		return;
	}
	const FVector At = Me->GetActorLocation();
	Stand -= DeltaTime;
	FVector To = At;
	float Yaw = Me->GetActorRotation().Yaw, Speed = 150.f;
	bool bGoes = false;
	const ADHFighter* L = Leader.Get();
	if (L && L->Vitals->IsAlive())
	{
		const FRotator Facing(0, L->GetActorRotation().Yaw, 0);
		To = L->GetActorLocation() + Facing.RotateVector(FVector(Station, 0));
		const float Off = Distance(To, At);
		bGoes = Off > (L->GetVelocity().Size2D() > 40.f ? 40.f : 130.f);
		Speed = Off > 900.f ? RunSpeed : FMath::Clamp(L->GetVelocity().Size2D() + (Off - 60.f) * 0.7f, 90.f, 330.f);
		Yaw = Facing.Yaw + (Station.Y > 10.f ? 35.f : Station.Y < -10.f ? -35.f : 0.f);
	}
	else if (Route.Num() > 0)
	{
		Leg %= Route.Num();
		To = Route[Leg];
		if (Distance(To, At) < 160.f)
		{
			Leg = (Leg + 1) % Route.Num();
			Stand = FMath::FRand() < 0.35f ? FMath::FRandRange(2.f, 6.f) : 0.f;
		}
		bGoes = Stand <= 0.f;
	}
	else if (bPosted)
	{
		if (!bHere || FVector::DistSquared(HereOf, Post) > FMath::Square(25.f))
		{
			// a new post
			bHere = true;
			Here = HereOf = Post;
			bStrolls = bThere = false;
			Stand = 0.f;
		}
		if (Beat > 0.f && Stand <= 0.f && !bStrolls)
		{
			bStrolls = true;
			Stand = 12.f;
			Stroll = Post + FRotator(0, FMath::FRandRange(0.f, 360.f), 0).Vector() * Beat * FMath::Sqrt(FMath::FRand());
		}
		To = bStrolls ? Stroll : Here;
		const float Off = Distance(To, At);
		// once there he does not mind being pushed a little
		bGoes = Off > (bStrolls ? 60.f : bThere ? Close + 30.f : Close);
		bThere = !bGoes && !bStrolls;
		if (bStrolls && (!bGoes || Stand <= 0.f))
		{
			// there; it looks out from where it stands for a while
			bStrolls = false;
			bGoes = false;
			Here = Stand > 0.f ? At : Here;
			PostYaw += FMath::FRandRange(-60.f, 60.f);
			Stand = FMath::FRandRange(5.f, 16.f);
		}
		Speed = Off > 1500.f ? 330.f : Close < 50.f && !bStrolls ? FMath::Clamp(Off * 1.6f, 45.f, 150.f) : 150.f;
		Yaw = PostYaw;
	}
	Go(Me, bGoes ? Toward(Me, To) : FVector::ZeroVector, Speed, DeltaTime);
	if (!bGoes && Me->GetVelocity().SizeSquared2D() < 100.f && Me->Combat->CanMove())
	{
		Me->SetActorRotation(FMath::RInterpConstantTo(Me->GetActorRotation(), FRotator(0, Yaw, 0), DeltaTime, 85.f));
	}
}

FVector UDHFighterBrain::Path(ADHFighter* Me, const FVector& Want)
{
	if (Want.IsNearlyZero())
	{
		return Want;
	}
	const FVector Dir = Want.GetSafeNormal2D(), At = Me->GetActorLocation();
	if (SincePath > (Enemy.IsValid() ? 0.18f : 0.4f))
	{
		SincePath = 0.f;
		const UWorld* W = Me->GetWorld();
		const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHFighterPath), false, Me);
		const float Feet = Me->GetSimpleCollisionHalfHeight();
		float Best = TNumericLimits<float>::Max(), Turned = 0.f;
		for (const float Turn : {0.f, 35.f, -35.f, 75.f, -75.f, 120.f, -120.f})
		{
			const FVector To = At + FRotator(0, Turn, 0).RotateVector(Dir) * 170.f;
			float Cost = FMath::Abs(Turn) + FMath::Abs(Turn - Bend) * 0.2f;
			FHitResult H;
			if (W->SweepSingleByObjectType(H, At + FVector(0, 0, 25), To + FVector(0, 0, 25), FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(28.f), Q) && H.ImpactNormal.Z < 0.65f)
			{
				Cost += 200.f;
			}
			FVector G, N;
			if (!FDHStock::Ground(W, To, G, N, 60.f, 900.f) || At.Z - Feet - G.Z > 260.f)
			{
				Cost += 260.f;		// a drop
			}
			for (TActorIterator<ACharacter> It(W); It; ++It)
			{
				if (*It != Me && *It != Enemy.Get() && !It->IsHidden() && FVector::DistSquared2D(It->GetActorLocation(), To) < FMath::Square(95.f + It->GetSimpleCollisionRadius()))
				{
					Cost += 60.f;
				}
			}
			if (Cost < Best)
			{
				Best = Cost;
				Turned = Turn;
			}
		}
		Bend = Turned;
	}
	return FRotator(0, Bend, 0).RotateVector(Dir) * Want.Size2D();
}

void UDHFighterBrain::Go(ADHFighter* Me, const FVector& Way, float Speed, float DeltaTime)
{
	UCharacterMovementComponent* M = Me->GetCharacterMovement();
	const FVector Real = Path(Me, Way);
	Me->Fight->SetIntent(Real, Speed > 400.f);
	M->MaxWalkSpeed = FMath::FInterpConstantTo(M->MaxWalkSpeed, Me->Fight->LimitSpeed(Speed), DeltaTime, 1100.f);
	if (!Real.IsNearlyZero() && Me->Combat->CanMove() && Me->Fight->CanStep())
	{
		Me->AddMovementInput(Real.GetClampedToMaxSize(1.f));
	}
}

void UDHFighterBrain::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	ADHFighter* Me = Cast<ADHFighter>(GetOwner());
	if (!Me || !Me->bAIEnabled || !Me->Vitals->IsAlive() || Me->GetController())
	{
		if (Me && State != EMood::Idle)
		{
			State = EMood::Idle;
			Me->Fight->SetBlock(false);
			Me->Fight->SetTarget(nullptr);
			Me->Fight->SetIntent(FVector::ZeroVector);
		}
		return;
	}
	Clock += DeltaTime;
	InMood += DeltaTime;
	SinceLook += DeltaTime;
	SincePath += DeltaTime;
	NextAttack -= DeltaTime;
	NextSide -= DeltaTime;
	GuardLeft = FMath::Max(GuardLeft - DeltaTime, 0.f);
	SinceShout += DeltaTime;
	Alert = FMath::Max(Alert - DeltaTime, 0.f);
	if (!bKnowsArms)
	{
		bKnowsArms = true;
		SinceLook = FMath::FRand() * 0.45f;
		for (int32 i = 0; i < Me->Arms->Carried.Num(); ++i)
		{
			if (const UDHWeaponData* W = Me->Arms->Carried[i])
			{
				(W->bGun ? GunSlot : BladeSlot) = i;
			}
		}
	}
	if (SinceLook > 0.45f)
	{
		Look(Me);
	}
	const auto Turn = [this](EMood To)
	{
		if (State != To)
		{
			State = To;
			InMood = 0.f;
		}
	};
	const FVector At = Me->GetActorLocation();
	UDHFightComponent* F = Me->Fight;
	const float Reach = Enemy.IsValid() ? FVector::Dist2D(Enemy->GetActorLocation(), At) : 0.f;
	bNearby = Enemy.IsValid() && Reach < (bNearby ? 560.f : 340.f);
	if (const int32 Slot = Hand(Me, Enemy.Get(), Reach); Slot != Me->Arms->GetWanted() && Me->Arms->CanChange())
	{
		Me->Arms->Draw(Slot);
	}
	const auto Lower = [this, Me]
	{
		Me->Gun->SetAim(false);
		bFiring = bMoving = false;
		ShotsLeft = 0;
	};

	// ---- what cannot be fought is run from: war machines, and above all the light of Dragon's Fire
	const ADHDragonsFire* Dragon = ADHDragonsFire::Threat(At, Me->Vitals->Team);
	const AActor* From = Dragon ? static_cast<const AActor*>(Dragon) : Danger.Get();
	if (From)
	{
		Turn(EMood::Flee);
		Lower();
		F->SetBlock(false);
		F->SetTarget(nullptr);
		const FVector Away = (At - From->GetActorLocation()).GetSafeNormal2D(), Across(-Away.Y, Away.X, 0.f);
		Go(Me, (Away * 0.8f + Across * (Me->GetUniqueID() % 2 ? 0.6f : -0.6f)).GetSafeNormal(), RunSpeed * 1.35f, DeltaTime);
		return;
	}
	AActor* E = Enemy.Get();
	if (!E)
	{
		Lower();
		F->SetBlock(false);
		F->SetTarget(nullptr);
		if (Senses)
		{
			FDHErrand Task;
			if (Senses->Errand(Task))
			{
				const bool bGoes = Distance(At, Task.To) > 70.f;
				Turn(bGoes ? EMood::Seek : EMood::Idle);
				Go(Me, bGoes ? Toward(Me, Task.To) : FVector::ZeroVector, Task.Speed, DeltaTime);
				if (!bGoes && Task.bFaces && Me->GetVelocity().SizeSquared2D() < 100.f && Me->Combat->CanMove())
				{
					Me->SetActorRotation(FMath::RInterpConstantTo(Me->GetActorRotation(), FRotator(0, Task.Yaw, 0), DeltaTime, 120.f));
				}
				return;
			}
			Turn(EMood::Idle);
			Rest(Me, DeltaTime);
			return;
		}
		if (Alert > 0.f && Distance(LastSeen, At) > 260.f && (!bPosted || FVector::DistSquared2D(LastSeen, Post) < FMath::Square(Leash)))
		{
			// to where the enemy was last, or is said to be
			Turn(EMood::Seek);
			Go(Me, Toward(Me, LastSeen), Me->Brain->RunSpeed * 0.8f, DeltaTime);
			return;
		}
		Turn(EMood::Idle);
		Rest(Me, DeltaTime);
		return;
	}
	const FVector To = E->GetActorLocation() - At;
	const float Gap = To.Size2D();
	const FVector Dir = To.GetSafeNormal2D(UE_SMALL_NUMBER, Me->GetActorForwardVector()), Round(-Dir.Y, Dir.X, 0.f);
	F->SetTarget(Gap < 900.f ? E : nullptr);
	if (NextSide <= 0.f)
	{
		NextSide = FMath::FRandRange(1.2f, 3.5f);
		Side = FMath::FRand() < 0.5f ? 1.f : -1.f;
	}

	// ---- a blow on its way is met: with the guard, with a step aside, or with the face
	const UDHCombatComponent* Theirs = E->FindComponentByClass<UDHCombatComponent>();
	const bool bBlow = Theirs && Theirs->GetState() == EDHCombatState::Attack && Gap < 260.f && (E->GetActorForwardVector() | -Dir) > 0.4f;
	if (bBlow && !bSeenBlow && Me->Combat->CanAct() && State != EMood::Attack)
	{
		const float Luck = FMath::FRand();
		if (Luck < Guard)
		{
			GuardLeft = FMath::FRandRange(0.5f, 1.1f);
		}
		else if (Luck < Guard + Dodge)
		{
			F->SetIntent((-Dir + Round * Side).GetSafeNormal());
			F->Press(EDHFightInput::Dodge);
		}
	}
	bSeenBlow = bBlow;
	const float Health = Me->Vitals->GetFraction();
	const bool bShoots = GunSlot >= 0 && !(bNearby && Theirs);
	if (bShoots && Me->Combat->CanMove())
	{
		LastHealth = Health;
		if (State != EMood::Shoot)
		{
			Turn(EMood::Shoot);
			SpotAge = 100.f;
			Pause = 0.f;
		}
		F->SetTarget(nullptr);
		Shoot(Me, E, Gap, Dir, DeltaTime);
		return;
	}
	Lower();
	if (LastHealth >= 0.f && Health < LastHealth - 0.001f && State == EMood::Attack)
	{
		// struck in the middle of it, it thinks again
		NextAttack = FMath::FRandRange(0.4f, 1.2f);
		Turn(EMood::Wait);
	}
	LastHealth = Health;
	if (!bBroke && Health < Courage)
	{
		bBroke = true;
		Turn(EMood::Back);
	}

	switch (State)
	{
	case EMood::Idle:
	case EMood::Flee:
	case EMood::Seek:
	case EMood::Shoot:
		Turn(EMood::Close);
		break;
	case EMood::Close:
		F->SetBlock(GuardLeft > 0.f);
		// runs up, and slows to a walk where it could be struck
		Go(Me, Guide ? Toward(Me, E->GetActorLocation()) : Dir, Gap > 620.f ? RunSpeed : 210.f, DeltaTime);
		if (Gap < WaitRange)
		{
			Turn(EMood::Wait);
		}
		break;
	case EMood::Wait:
	{
		F->SetBlock(GuardLeft > 0.f || (Gap < 230.f && FMath::Fmod(Clock + Me->GetUniqueID() * 0.37f, 4.f) < 1.1f));
		const float Off = (Gap - WaitRange) / 120.f;
		Go(Me, Round * Side * 0.8f + Dir * FMath::Clamp(Off, -1.f, 1.f), 190.f, DeltaTime);
		if (Gap > WaitRange * 1.9f)
		{
			Turn(EMood::Close);
		}
		else if (NextAttack <= 0.f && Theirs && Theirs->GetState() != EDHCombatState::Down && Theirs->GetState() != EDHCombatState::Dead && Me->Combat->CanAct() && MayAttack(Me))
		{
			Turn(EMood::Attack);
			Blows = FMath::FRand() < Heavy ? 0 : FMath::RandRange(1, 3);
			PressIn = 0.f;
		}
		break;
	}
	case EMood::Attack:
	{
		F->SetBlock(false);
		const bool bNear = Gap < StrikeRange;
		if (Me->Combat->GetState() == EDHCombatState::Free)
		{
			Go(Me, bNear ? FVector::ZeroVector : Dir, Gap > 260.f ? 330.f : 230.f, DeltaTime);
		}
		PressIn -= DeltaTime;
		if ((bNear || Me->Combat->GetState() == EDHCombatState::Attack) && PressIn <= 0.f)
		{
			if (Blows <= 0)
			{
				if (InMood < 20.f && Me->Combat->CanAct() && Blows == 0)
				{
					F->Press(EDHFightInput::Heavy);
				}
				Blows = -1;
				PressIn = 0.6f;
			}
			else
			{
				// one after the other, each asked for while the last is still landing, as a player would
				F->Press(EDHFightInput::Light);
				--Blows;
				Blows = Blows == 0 ? -1 : Blows;
				PressIn = FMath::FRandRange(0.30f, 0.42f);
			}
		}
		if ((Blows < 0 && PressIn <= 0.f && Me->Combat->GetState() != EDHCombatState::Attack) || InMood > 4.5f)
		{
			NextAttack = Patience * FMath::FRandRange(0.6f, 1.5f);
			Turn(FMath::FRand() < 0.6f ? EMood::Back : EMood::Wait);
		}
		break;
	}
	case EMood::Back:
		F->SetBlock(GuardLeft > 0.f || bBroke);
		Go(Me, -Dir + Round * Side * 0.5f, bBroke && InMood < 2.5f ? 330.f : 200.f, DeltaTime);
		if (InMood > (Health < Courage ? 3.2f : 0.8f) || Gap > WaitRange * 1.6f)
		{
			Turn(EMood::Wait);
		}
		break;
	}
}
