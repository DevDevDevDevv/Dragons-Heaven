#include "DHFighterBrain.h"

#include "DHBlast.h"
#include "DHCombatComponent.h"
#include "DHDragonsFire.h"
#include "DHFightComponent.h"
#include "DHFighter.h"
#include "DHHoverVehicle.h"
#include "DHMech.h"
#include "DHVitalsComponent.h"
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
	static const TCHAR* Names[] = {TEXT("idle"), TEXT("closing in"), TEXT("waiting"), TEXT("attacking"), TEXT("backing off"), TEXT("running")};
	return Names[static_cast<int32>(State)];
}

void UDHFighterBrain::Look(ADHFighter* Me)
{
	SinceLook = 0.f;
	const FVector At = Me->GetActorLocation();
	const uint8 Side_ = Me->Vitals->Team;
	AActor* Best = nullptr;
	AActor* Fear = nullptr;
	float Least = FMath::Square(Enemy.IsValid() || Me->Vitals->SinceHit() < 4.f ? ChaseRange : SightRange), Dread = FMath::Square(MachineFear);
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
			if (D < Dread && ADHMech::TeamOf(P) != Side_ && ADHMech::IsStanding(P) && (P->GetController() || (M && M->bAIEnabled)))
			{
				Dread = D;
				Fear = P;
			}
			continue;
		}
		if (V->Team == Side_ || !V->IsAlive() || D * (P == Enemy.Get() ? 0.6f : 1.f) > Least)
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
	Enemy = Best;
	Danger = Fear;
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

FVector UDHFighterBrain::Path(ADHFighter* Me, const FVector& Want)
{
	if (Want.IsNearlyZero())
	{
		return Want;
	}
	const FVector Dir = Want.GetSafeNormal2D(), At = Me->GetActorLocation();
	if (SincePath > 0.18f)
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

	// ---- what cannot be fought is run from: war machines, and above all the light of Dragon's Fire
	const ADHDragonsFire* Dragon = ADHDragonsFire::Threat(At, Me->Vitals->Team);
	const AActor* From = Dragon ? static_cast<const AActor*>(Dragon) : Danger.Get();
	if (From)
	{
		Turn(EMood::Flee);
		F->SetBlock(false);
		F->SetTarget(nullptr);
		const FVector Away = (At - From->GetActorLocation()).GetSafeNormal2D(), Across(-Away.Y, Away.X, 0.f);
		Go(Me, (Away * 0.8f + Across * (Me->GetUniqueID() % 2 ? 0.6f : -0.6f)).GetSafeNormal(), RunSpeed * 1.35f, DeltaTime);
		return;
	}
	AActor* E = Enemy.Get();
	if (!E)
	{
		Turn(EMood::Idle);
		F->SetBlock(false);
		F->SetTarget(nullptr);
		Go(Me, FVector::ZeroVector, 150.f, DeltaTime);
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
		Turn(EMood::Close);
		break;
	case EMood::Close:
		F->SetBlock(GuardLeft > 0.f);
		// runs up, and slows to a walk where it could be struck
		Go(Me, Dir, Gap > 620.f ? RunSpeed : 210.f, DeltaTime);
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
