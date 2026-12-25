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

FString UDHFighterBrain::Report() const
{
	static const TCHAR* Names[] = {TEXT("open"), TEXT("go"), TEXT("in"), TEXT("out"), TEXT("back")};
	return FString::Printf(TEXT("%s|%s|%s|%.0f|%.2f|%.1f|%d"), *Mood(), Names[static_cast<int32>(Tactic)], Shelter.bIs ? (Shelter.bLow ? TEXT("low") : TEXT("high")) : TEXT("-"), Shelter.Top, Pose.Weight, Unseen, bFiring ? 1 : 0);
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
	for (FVector* P : {&Post, &Spot, &LastSeen, &Stroll, &Here, &HereOf, &Shelter.At, &Shelter.Out, &Found.At, &Found.Out})
	{
		// one that has never been set stays unset
		*P = P->IsZero() ? *P : Step.TransformPosition(*P);
	}
	for (FVector& P : Route)
	{
		P = Step.TransformPosition(P);
	}
	PostYaw = FRotator::NormalizeAxis(PostYaw + Turn);
	Shelter.Normal = Step.TransformVectorNoScale(Shelter.Normal);
	Found.Normal = Step.TransformVectorNoScale(Found.Normal);
}

bool UDHFighterBrain::Reads(const ADHFighter* Me, const AActor* E)
{
	const UDHFightComponent* Hers = Me->Vitals->Rank >= EDHRank::Veteran ? E->FindComponentByClass<UDHFightComponent>() : nullptr;
	if (!Hers)
	{
		return false;
	}
	const FName Blow = Hers->GetBlow();
	if (Blow != Watched)
	{
		Watched = Blow;
		Studied.RemoveAll([this](const TPair<FName, float>& B) { return Clock - B.Value > 6.f; });
		if (!Blow.IsNone())
		{
			Studied.Emplace(Blow, Clock);
		}
	}
	int32 Times = 0;
	for (const TPair<FName, float>& B : Studied)
	{
		Times += !Blow.IsNone() && B.Key == Blow ? 1 : 0;
	}
	return Times >= (Me->Vitals->Rank == EDHRank::Veteran ? 4 : 3);
}

void UDHFighterBrain::SetManner(EDHManner To)
{
	Manner = To;
	struct FShare { float Often, Guard, Dodge, Heavy; };
	static const FShare Shares[] = {{1.f, 1.f, 1.f, 1.f}, {1.5f, 0.6f, 0.8f, 1.f}, {0.6f, 1.6f, 1.f, 0.8f}, {0.6f, 1.f, 0.2f, 2.4f}, {1.2f, 0.5f, 2.f, 0.15f}, {1.f, 1.2f, 0.7f, 1.f}, {1.1f, 0.7f, 1.3f, 0.8f}};
	const FShare& S = Shares[static_cast<int32>(To)];
	Patience /= S.Often;
	Guard = FMath::Min(Guard * S.Guard, 0.85f);
	Dodge = FMath::Min(Dodge * S.Dodge, 0.9f - Guard);
	Heavy = FMath::Min(Heavy * S.Heavy, 0.85f);
}

void UDHFighterBrain::Wait(ADHFighter* Me, AActor* E, const FVector& Dir, float Gap, float DeltaTime)
{
	const FVector At = Me->GetActorLocation(), Round(-Dir.Y, Dir.X, 0.f);
	NextFeint -= DeltaTime;
	if (FeintLeft > 0.f)
	{
		// quickly in, as if to strike, and the shoulder comes: the blow does not
		FeintLeft -= DeltaTime;
		Go(Me, Gap > 175.f ? Dir : FVector::ZeroVector, 350.f, DeltaTime);
		if (Gap < 235.f || FeintLeft <= 0.f)
		{
			FeintLeft = 0.f;
			Me->Fight->Feint();
		}
		return;
	}
	if (NextFeint <= 0.f)
	{
		const float Often = Manner == EDHManner::Fast ? 0.7f : Manner == EDHManner::Heavy ? 2.f : Manner == EDHManner::Aggressive ? 1.3f : 1.f;
		NextFeint = FMath::FRandRange(3.f, 7.f) * Often;
		if (Gap < 430.f && Me->Combat->CanAct() && UDHCombatDirector::Fair(E) > 0.5f)
		{
			FeintLeft = 0.55f;
		}
	}
	FVector To;
	UDHCombatDirector* D = UDHCombatDirector::Get(Me);
	if (!D || !D->Place(Me, E, To))
	{
		Go(Me, Round * Side * 0.8f + Dir * FMath::Clamp((Gap - WaitRange) / 120.f, -1.f, 1.f), 190.f, DeltaTime);
		return;
	}
	const FVector Way = To - At;
	const float Off = Way.Size2D();
	// the place moves on for ever, and so does he; not through her on the way to the other side
	FVector Go_ = Way.GetSafeNormal2D();
	if (const float In = Go_ | Dir; In > 0.f && Gap < 230.f)
	{
		Go_ = (Go_ - Dir * In).GetSafeNormal2D();
	}
	Go(Me, Go_ * FMath::Clamp(Off / 25.f, 0.45f, 1.f), Off > 320.f ? 360.f : FMath::Clamp(95.f + Off * 1.1f, 110.f, 250.f), DeltaTime);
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
	return bNearby && bSwaps && UDHVitalsComponent::Of(E) ? BladeSlot : GunSlot;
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

void UDHFighterBrain::Go(ADHFighter* Me, const FVector& Way, float Speed, float DeltaTime, bool bStraight)
{
	UCharacterMovementComponent* M = Me->GetCharacterMovement();
	const FVector Real = bStraight ? Way : Path(Me, Way);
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
	// what was asked for in the last frame; whoever hides asks for it again in this one
	Pose.Weight = FMath::FInterpConstantTo(Pose.Weight, Tuck, DeltaTime, 5.5f);
	Tuck = 0.f;
	if (!Me || !Me->bAIEnabled || !Me->Vitals->IsAlive() || Me->GetController())
	{
		if (Me && State != EMood::Idle)
		{
			State = EMood::Idle;
			Drop();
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
		// most keep hold of the gun when she stands before them; who has a blade as well may take that
		bSwaps = BladeSlot >= 0 && FMath::FRand() < 0.34f;
		NextFeint = FMath::FRandRange(1.f, 5.f);
	}
	const auto Gone = [Me](int32 Slot) { return Slot >= 0 && (!Me->Arms->Carried.IsValidIndex(Slot) || !Me->Arms->Carried[Slot]); };
	if (Gone(GunSlot))
	{
		// somebody has taken it out of his hands: he fights with what he has left, and that begins with a step back
		Me->Gun->SetAim(false);
		Drop();
		GunSlot = -1;
		NextAttack = FMath::FRandRange(1.f, 2.2f);
		State = EMood::Back;
		InMood = 0.f;
	}
	BladeSlot = Gone(BladeSlot) ? -1 : BladeSlot;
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
	// she stands right before him
	bNearby = Enemy.IsValid() && Reach < (bNearby ? 380.f : 220.f);
	if (Enemy.IsValid())
	{
		Quarry = Enemy;
		Unseen = 0.f;
	}
	else
	{
		Unseen += DeltaTime;
	}
	if (const int32 Slot = Hand(Me, Enemy.IsValid() || State != EMood::Shoot ? Enemy.Get() : Quarry.Get(), Reach); Slot != Me->Arms->GetWanted() && Me->Arms->CanChange())
	{
		Me->Arms->Draw(Slot);
	}
	const auto Lower = [this, Me]
	{
		Me->Gun->SetAim(false);
		Drop();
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
	const float Fit = Me->Vitals->GetFraction();
	bHurt = LastHealth >= 0.f && Fit < LastHealth - 0.001f;
	if (!E && State == EMood::Shoot && GunSlot >= 0)
	{
		// out of sight is not gone: he stays where he is and keeps his sights on the place, until it has been quiet for long. Then one goes to look
		AActor* Q = Quarry.Get();
		const UDHVitalsComponent* V = Q ? UDHVitalsComponent::Of(Q) : nullptr;
		if (Q && !Q->IsHidden() && (!V || V->IsAlive()) && (Unseen < HoldFor || (Unseen < HoldFor * 3.f && Mates(Me, [](const UDHFighterBrain& B) { return B.State == EMood::Seek; }) > 0)))
		{
			LastHealth = Fit;
			F->SetTarget(nullptr);
			if (Me->Combat->CanMove())
			{
				Shoot(Me, Q, false, DeltaTime);
			}
			return;
		}
	}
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
				const float Left = Distance(At, Task.To);
				const bool bGoes = Left > 70.f;
				Turn(bGoes ? EMood::Seek : EMood::Idle);
				// with a gun nobody runs round the corner where the enemy may be waiting
				Go(Me, bGoes ? Toward(Me, Task.To) : FVector::ZeroVector, GunSlot >= 0 && Left < 1400.f ? FMath::Min(Task.Speed, 215.f) : Task.Speed, DeltaTime);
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
			Go(Me, Toward(Me, LastSeen), GunSlot >= 0 && Distance(LastSeen, At) < 1400.f ? 215.f : RunSpeed * 0.8f, DeltaTime);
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
	// only he whom it is meant for minds it, not everybody who stands about
	const UDHFightComponent* Hers = E->FindComponentByClass<UDHFightComponent>();
	const AActor* Meant = Hers ? Hers->GetAim() : nullptr;
	const float Before = E->GetActorForwardVector() | -Dir;
	const bool bBlow = Theirs && Theirs->GetState() == EDHCombatState::Attack && Gap < 260.f && (Meant ? Meant == Me && Before > 0.2f : Before > 0.75f);
	const bool bRead = Reads(Me, E);
	if (bBlow && !bSeenBlow && Me->Combat->CanAct() && State != EMood::Attack)
	{
		// the same thing once more: he is ready for it, and has his answer ready too
		const float Luck = FMath::FRand() * (bRead ? 0.45f : 1.f);
		NextAttack = bRead ? FMath::Min(NextAttack, 0.5f) : NextAttack;
		if (Luck < Guard)
		{
			GuardLeft = FMath::FRandRange(0.5f, 1.1f);
			// some only wait for that
			NextAttack = Manner == EDHManner::Defensive ? FMath::Min(NextAttack, 0.7f) : NextAttack;
		}
		else if (Luck < Guard + Dodge && Clock > DodgeFrom)
		{
			DodgeFrom = Clock + (Manner == EDHManner::Fast ? 2.f : 3.5f);
			F->SetIntent((-Dir + Round * Side).GetSafeNormal());
			F->Press(EDHFightInput::Dodge);
		}
	}
	bSeenBlow = bBlow;
	const float Health = Fit;
	const bool bShoots = GunSlot >= 0 && !(bNearby && bSwaps && Theirs);
	if (bShoots && (Me->Combat->CanMove() || State == EMood::Shoot))
	{
		LastHealth = Health;
		if (State != EMood::Shoot)
		{
			Turn(EMood::Shoot);
			SpotAge = 100.f;
			Pause = NextSeek = 0.f;
			HoldFor = Shooting.Hold * FMath::FRandRange(0.7f, 1.4f);
		}
		F->SetTarget(nullptr);
		if (Me->Combat->CanMove())
		{
			Shoot(Me, E, true, DeltaTime);
		}
		else
		{
			// staggered: the burst is over, and he makes for his place again
			Me->Gun->SetAim(false);
			CeaseFire(0.6f);
			Tactic = Tactic == ETactic::Out ? ETactic::Back : Tactic;
		}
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

	UDHCombatDirector* Turns = UDHCombatDirector::Get(Me);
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
		if (Gap < WaitRange * 1.6f)
		{
			Turn(EMood::Wait);
		}
		break;
	case EMood::Wait:
	{
		F->SetBlock(GuardLeft > 0.f || (Gap < 230.f && FMath::Fmod(Clock + Me->GetUniqueID() * 0.37f, 4.f) < 1.1f));
		Wait(Me, E, Dir, Gap, DeltaTime);
		if (Gap > WaitRange * 2.3f)
		{
			Turn(EMood::Close);
		}
		else if (NextAttack <= 0.f && Theirs && Theirs->GetState() != EDHCombatState::Down && Theirs->GetState() != EDHCombatState::Dead && Me->Combat->CanAct() && FeintLeft <= 0.f && Turns && Turns->Ask(Me, E, EDHClaim::Blow, FMath::Max(Gap - StrikeRange, 0.f) / 330.f + 0.3f, 0.9f))
		{
			Turn(EMood::Attack);
			Blows = FMath::FRand() < Heavy ? 0 : Manner == EDHManner::Aggressive ? FMath::RandRange(2, 4) : Manner == EDHManner::Fast ? FMath::RandRange(2, 3)
				: Manner == EDHManner::Defensive || Manner == EDHManner::Spear ? FMath::RandRange(1, 2) : FMath::RandRange(1, 3);
			PressIn = 0.f;
			bThrust = false;
			const FDHMove* First = F->GetMoves() ? F->GetMoves()->Find(TEXT("Light_1"), F->GetStyle()) : nullptr;
			const float Far = First ? First->Reach + F->BodyRadius - 6.f + FMath::Max(First->TravelAt((First->HitStart + First->HitEnd) * 0.5f).X, 0.f) : 0.f;
			StrikeFrom = FMath::Clamp(Far * 0.9f, StrikeRange, 250.f);
		}
		break;
	}
	case EMood::Attack:
	{
		F->SetBlock(false);
		if (!Turns || !Turns->Holds(Me))
		{
			// lost it: struck, countered, or a blow at nothing. Somebody else comes in
			NextAttack = Patience * FMath::FRandRange(0.5f, 1.1f);
			Turn(EMood::Back);
			break;
		}
		if (Me->Combat->GetState() != EDHCombatState::Attack && UDHCombatDirector::Fair(E) < 0.25f)
		{
			// she is down, or held by somebody: nobody goes on at her there
			NextAttack = Patience * FMath::FRandRange(0.5f, 1.f);
			Turns->Release(Me, 0.5f);
			Turn(EMood::Back);
			break;
		}
		const bool bNear = Gap < (Me->Combat->GetState() == EDHCombatState::Attack ? StrikeRange : StrikeFrom);
		if (Manner == EDHManner::Spear && !bThrust && Gap < 125.f && StrikeFrom > StrikeRange + 20.f && Me->Combat->CanAct() && Turns->MayStrike(Me, E, 0.3f))
		{
			// too close for the staff: he pushes her off with the shaft and strikes when she is where it reaches
			bThrust = true;
			PressIn = F->Attack(TEXT("Shove"), E) ? 0.6f : PressIn;
			break;
		}
		if (Me->Combat->GetState() == EDHCombatState::Free)
		{
			Go(Me, bNear ? FVector::ZeroVector : Dir, Gap > 260.f ? 330.f : 230.f, DeltaTime);
		}
		PressIn -= DeltaTime;
		if ((bNear || Me->Combat->GetState() == EDHCombatState::Attack) && PressIn <= 0.f)
		{
			if (Blows <= 0)
			{
				if (Blows == 0 && Me->Combat->CanAct())
				{
					if (!Turns->MayStrike(Me, E, 0.42f))
					{
						break;		// somebody else's lands just then
					}
					F->Press(EDHFightInput::Heavy);
				}
				Blows = -1;
				PressIn = 0.6f;
			}
			else
			{
				// one after the other, each asked for while the last is still landing, as a player would
				if (!Turns->MayStrike(Me, E, Me->Combat->GetState() == EDHCombatState::Attack ? 0.35f : 0.22f))
				{
					break;
				}
				F->Press(EDHFightInput::Light);
				--Blows;
				Blows = Blows == 0 ? -1 : Blows;
				PressIn = FMath::FRandRange(0.30f, 0.42f);
			}
		}
		if ((Blows < 0 && PressIn <= 0.f && Me->Combat->GetState() != EDHCombatState::Attack) || InMood > 4.5f)
		{
			NextAttack = Patience * FMath::FRandRange(0.6f, 1.5f);
			Turns->Release(Me, NextAttack * 0.5f);
			Turn(FMath::FRand() < 0.6f ? EMood::Back : EMood::Wait);
		}
		break;
	}
	case EMood::Back:
		F->SetBlock(GuardLeft > 0.f || bBroke);
		Go(Me, -Dir + Round * Side * 0.5f, bBroke && InMood < 2.5f ? 330.f : 200.f, DeltaTime);
		if (InMood > (Health < Courage ? 3.2f : 0.8f) || Gap > WaitRange * 1.4f)
		{
			Turn(EMood::Wait);
		}
		break;
	}
}
