#include "DHMechBrain.h"

#include "DHBlast.h"
#include "DHDragonsFire.h"
#include "DHHealthComponent.h"
#include "DHMech.h"
#include "DHMechDuel.h"
#include "DHMechWeapon.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"

UDHMechBrain::UDHMechBrain()
{
	PrimaryComponentTick.bCanEverTick = false;
}

FString UDHMechBrain::Mood() const
{
	static const TCHAR* Names[] = {TEXT("watching"), TEXT("closing in"), TEXT("fighting"), TEXT("moving"), TEXT("falling back")};
	return Names[static_cast<int32>(State)];
}

void UDHMechBrain::Felt(float Damage, AActor* Causer)
{
	ADHMech* M = Cast<ADHMech>(GetOwner());
	if (!M || !M->bAIEnabled)
	{
		return;
	}
	OnStruck.ExecuteIfBound(M, Causer);
	if (Task.bGuard)
	{
		return;
	}
	Alarm += Damage / FMath::Max(M->Health->MaxHealth, 1.f) * 5.f;
	// whoever shot it has its attention
	if (Causer && Causer != M && ADHMech::TeamOf(Causer) != M->Team && ADHMech::IsStanding(Causer) && (!Enemy.IsValid() || FMath::FRand() < 0.35f))
	{
		Enemy = Causer;
		SinceChoice = 0.f;
	}
	if (FMath::FRand() < Tactics.Dodge * FMath::Clamp(Damage / 90.f, 0.2f, 1.f))
	{
		bWantDodge = true;
	}
}

void UDHMechBrain::Eye(FVector& At, FVector& Looks) const
{
	const ADHMech* M = CastChecked<ADHMech>(GetOwner());
	At = M->GetActorLocation() + FVector(0, 0, M->GetSimpleCollisionHalfHeight() * 0.7f);
	Looks = (M->AimPoint - At).GetSafeNormal(UE_SMALL_NUMBER, M->GetActorForwardVector());
}

bool UDHMechBrain::Sees(const ADHMech* M, const AActor* Who) const
{
	FHitResult H;
	const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHBrainSees), false, M);
	return !M->GetWorld()->LineTraceSingleByObjectType(H, M->GetActorLocation() + FVector(0, 0, M->GetSimpleCollisionHalfHeight() * 0.7f), ADHMech::MiddleOf(Who), FCollisionObjectQueryParams(ECC_WorldStatic), Q);
}

void UDHMechBrain::Choose(ADHMech* M)
{
	SinceChoice = 0.f;
	AActor* Best = nullptr;
	float Least = TNumericLimits<float>::Max();
	AActor* Told = Task.bSet ? Task.Focus.Get() : nullptr;
	if (Told && ADHMech::IsStanding(Told))
	{
		Best = Told;
	}
	for (AActor* A : Best ? TArray<AActor*>() : M->Foes(Awareness))
	{
		float D = FVector::Dist(A->GetActorLocation(), M->GetActorLocation());
		// another machine is worth going farther for than a man on foot, and what it already fights it does not leave lightly
		D *= A->IsA<ADHMech>() ? 0.6f : 1.f;
		D *= A == Enemy.Get() ? 0.7f : 1.f;
		D *= Sees(M, A) ? 1.f : 1.5f;
		if (D < Least)
		{
			Least = D;
			Best = A;
		}
	}
	if (Best != Enemy.Get())
	{
		Enemy = Best;
		OnTarget = 0.f;
	}
}

void UDHMechBrain::Decide(ADHMech* M, const FVector& To, float Away)
{
	const FVector Dir = To.GetSafeNormal2D(UE_SMALL_NUMBER, M->GetActorForwardVector()), Round = FVector(-Dir.Y, Dir.X, 0.f);
	NextDecision = Tactics.Patience * FMath::FRandRange(0.6f, 1.5f);
	if (FMath::FRand() < 0.4f)
	{
		Side = -Side;
	}
	const float Hurt = M->Health->Health / FMath::Max(M->Health->MaxHealth, 1.f);
	// a badly hurt one breaks away, and once out of reach it turns and goes on shooting from there
	if (Away > Tactics.Far * 1.25f)
	{
		FleeLeft = 0.f;
	}
	else if (FleeLeft <= 0.f && Hurt < Tactics.Retreat && FMath::FRand() < 0.35f)
	{
		FleeLeft = FMath::FRandRange(4.f, 8.f);
	}
	bBoost = FMath::FRand() < Tactics.Boost;
	if (FleeLeft > 0.f)
	{
		State = EMood::Flee;
		Way = -Dir + Round * Side * FMath::FRandRange(0.1f, 0.6f);
		bBoost = true;
	}
	else if (Away > Tactics.Far || !bSees)
	{
		State = EMood::Close;
		// comes on in slants, not down the barrel
		Way = Dir + Round * Side * FMath::FRandRange(0.f, 0.55f) * Tactics.Circle;
		if (bSees && Hurt < Tactics.Retreat && Away < Tactics.Far * 1.5f)
		{
			Way = Round * Side;
		}
		bBoost = Away > Tactics.Far * 1.4f ? FMath::FRand() < FMath::Max(Tactics.Boost, 0.6f) : bBoost;
	}
	else if (Away < Tactics.Near)
	{
		State = EMood::Fight;
		Way = -Dir * 0.8f + Round * Side * FMath::Max(Tactics.Circle, 0.4f);
		bBoost |= Away < Tactics.Near * 0.5f;
	}
	else if (Tactics.MoveAfter > 0 && ShotsHere >= Tactics.MoveAfter)
	{
		State = EMood::Shift;
		ShotsHere = 0;
		Way = Round * Side + Dir * FMath::FRandRange(-0.4f, 0.4f);
		bBoost = true;
		NextDecision = FMath::FRandRange(1.6f, 2.8f);
	}
	else
	{
		State = EMood::Fight;
		const float Mid = (Tactics.Near + Tactics.Far) * 0.5f;
		Way = FMath::FRand() < Tactics.Circle + 0.15f ? Round * Side + Dir * FMath::Clamp((Away - Mid) / Mid, -0.6f, 0.6f) : FVector::ZeroVector;
	}
	if (FMath::FRand() < Tactics.Leap && (State == EMood::Fight || State == EMood::Close || State == EMood::Shift))
	{
		bWantJump = true;
		HoverLeft = FMath::FRandRange(0.4f, 1.8f);
	}
}

FVector UDHMechBrain::Path(ADHMech* M, const FVector& Want)
{
	if (Want.IsNearlyZero())
	{
		return Want;
	}
	const FVector Dir = Want.GetSafeNormal2D();
	if (SincePath < 0.2f)
	{
		return FRotator(0, Bend, 0).RotateVector(Dir) * Want.Size();
	}
	SincePath = 0.f;
	const UWorld* W = M->GetWorld();
	const FVector Feet = M->GetActorLocation() - FVector(0, 0, M->GetSimpleCollisionHalfHeight());
	const float Ahead = 700.f + M->GetVelocity().Size2D() * 0.6f, R = M->GetSimpleCollisionRadius();
	const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHBrainPath), false, M);
	const auto Open = [&](float Turn, float& Cost)
	{
		const FVector D = FRotator(0, Turn, 0).RotateVector(Dir);
		FVector G, N;
		Cost = FMath::Abs(Turn);
		// nothing standing in the way at the height of its hips
		FHitResult H;
		if (W->SweepSingleByObjectType(H, M->GetActorLocation() + FVector(0, 0, R * 0.8f), M->GetActorLocation() + FVector(0, 0, R * 0.8f) + D * Ahead, FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(R * 0.7f), Q))
		{
			if (H.ImpactNormal.Z < 0.6f)
			{
				Cost += 200.f * (1.f - H.Time);
			}
		}
		if (!FDHStock::Ground(W, Feet + D * Ahead, G, N, 2500.f, 3500.f))
		{
			Cost += 400.f;		// the edge of the world
			return;
		}
		const float Rise = (G.Z - Feet.Z) / Ahead;
		Cost += Rise > 0.7f ? 160.f : FMath::Abs(Rise) * 40.f;
		// others of its own side
		for (TActorIterator<ADHMech> It(W); It; ++It)
		{
			if (*It != M && FVector::Dist2D(It->GetActorLocation(), M->GetActorLocation() + D * Ahead) < R + It->GetSimpleCollisionRadius() + 250.f)
			{
				Cost += 45.f;
			}
		}
	};
	float Best = TNumericLimits<float>::Max();
	const float Was = Bend;
	for (const float Turn : {0.f, 35.f, -35.f, 70.f, -70.f, 110.f, -110.f})
	{
		float Cost = 0.f;
		Open(Turn, Cost);
		Cost += FMath::Abs(Turn - Was) * 0.15f;
		if (Cost < Best)
		{
			Best = Cost;
			Bend = Turn;
		}
	}
	// a wall on every side is jumped
	if (Best > 150.f && M->GetEnergy() > 0.3f)
	{
		bWantJump = true;
		HoverLeft = 1.4f;
	}
	return FRotator(0, Bend, 0).RotateVector(Dir) * Want.Size();
}

void UDHMechBrain::Aim(ADHMech* M, float DeltaTime)
{
	const AActor* E = Enemy.Get();
	const FVector At = ADHMech::MiddleOf(E);
	const UDHMechWeapon* Gun = M->Weapons.IsValidIndex(0) ? M->Weapons[0] : nullptr;
	if (Gun && Gun->IsMelee())
	{
		Gun = M->Weapons[1];
	}
	const float Away = FVector::Dist(At, M->GetActorLocation());
	FVector Mark = At;
	if (Gun && Gun->FlightSpeed() > 0.f && !Gun->IsMelee())
	{
		const UDHMechCannon* C = Cast<UDHMechCannon>(Gun);
		const float T = FMath::Min(Away / Gun->FlightSpeed(), 2.5f) * (C && C->bLobs ? 1.5f : 1.f);
		Mark += E->GetVelocity() * T * 0.9f;
		if (!(C && C->bLobs))
		{
			Mark.Z += 0.5f * -M->GetWorld()->GetGravityZ() * Gun->FlightGravity() * T * T;
		}
	}
	OnTarget = bSees ? OnTarget + DeltaTime : FMath::Max(OnTarget - DeltaTime, 0.f);
	// the hand steadies the longer it follows the same enemy
	const float Loose = Task.Loose * Tactics.Wander * Away / 10000.f * FMath::Lerp(1.8f, 0.7f, FMath::Clamp(OnTarget / 5.f, 0.f, 1.f));
	Mark += FVector(FMath::PerlinNoise1D(Clock * 0.7f), FMath::PerlinNoise1D(Clock * 0.7f + 50.f), FMath::PerlinNoise1D(Clock * 0.8f + 90.f) * 0.5f) * Loose * 2.f;
	if (Held.IsZero())
	{
		Held = Mark;
	}
	Held = FMath::Lerp(Held, Mark, 1.f - FMath::Exp(-5.f * DeltaTime));
	M->AimPoint = Held;
}

void UDHMechBrain::Fire(ADHMech* M, float DeltaTime, float Away)
{
	FDHMechOrder& O = M->Order;
	BurstClock += DeltaTime;
	const bool bHot = M->GetHeat() > 78.f;
	const float Gap = Away - M->GetSimpleCollisionRadius() - Enemy->GetSimpleCollisionRadius();
	bool* Triggers[4] = {&O.bMain, &O.bSecond, &O.bMissiles, &O.bMelee};
	int32 Fired = 0, Swung = 0;
	const bool bAll = Task.bSet && Task.bVolley, bQuiet = Task.bSet && !Task.bPress && !bAll;
	Rest = FMath::Max(Rest - DeltaTime, 0.f);
	for (int32 i = 0; i < M->Weapons.Num(); ++i)
	{
		const UDHMechWeapon* W = M->Weapons[i];
		if (!W)
		{
			continue;
		}
		Fired += W->GetCount();
		Swung += W->IsMelee() ? W->GetCount() : 0;
		const float D = W->IsMelee() ? Gap : Away;
		if (D < W->NearRange || D > W->FarRange || (bHot && !bAll && !W->IsMelee()) || (Task.bSet && Task.bHold && !W->IsMelee()) || (!bSees && !(Cast<UDHMechCannon>(W) && Cast<UDHMechCannon>(W)->bLobs) && !W->IsA<UDHMechSensors>()))
		{
			continue;
		}
		if (W->IsMelee() || W->IsA<UDHMechSensors>())
		{
			*Triggers[i] = !W->IsMelee() || Rest <= 0.f;
			continue;
		}
		if (W->Muzzles.Num())
		{
			const FName Bone = W->Muzzles[0];
			const bool bOn = W->IsA<UDHMechMissiles>() || (Cast<UDHMechCannon>(W) && Cast<UDHMechCannon>(W)->bLobs)
				|| (M->WayOf(Bone, W->Facing.GetSafeNormal()) | (M->AimPoint - M->PlaceOf(Bone)).GetSafeNormal()) > 0.985f;
			if (!bOn)
			{
				continue;
			}
		}
		if (W->IsA<UDHMechMissiles>())
		{
			// waits for the sensors to have it, then does not always use them at once
			*Triggers[i] = M->IsLocked() && !bQuiet && FMath::Fmod(Clock + i * 3.f, 5.f) < 1.2f;
		}
		else if (W->bPlants)
		{
			// it will stand still for this: not with shells falling round it
			*Triggers[i] = bAll || (!bQuiet && Alarm < 0.35f && State == EMood::Fight && FMath::Fmod(Clock, 7.f) < 2.f);
		}
		else
		{
			*Triggers[i] = bAll || (bQuiet ? FMath::Fmod(BurstClock + i * 1.7f, 5.2f) < 1.f : W->Interval > 0.6f || FMath::Fmod(BurstClock, 2.4f) < 1.5f);
		}
	}
	if (Swung > Swings)
	{
		// it draws back from a blow before the next one, and that is the moment to hit it
		Rest = FMath::FRandRange(1.8f, 3.2f);
		GuardFor = FMath::FRand() < Tactics.Guard ? FMath::FRandRange(1.6f, 3.f) : 0.f;
	}
	Swings = Swung;
	GuardFor = FMath::Max(GuardFor - DeltaTime, 0.f);
	// hit hard on the way in, one with a shield comes on behind it for a moment
	CoverRest = FMath::Max(CoverRest - DeltaTime, 0.f);
	if (Tactics.Guard > 0.f && Alarm > 0.45f && CoverRest <= 0.f && Gap > 1600.f && Gap < 5200.f)
	{
		CoverRest = FMath::FRandRange(4.5f, 7.f);
		GuardFor = FMath::FRand() < Tactics.Guard ? FMath::FRandRange(1.f, 1.9f) : GuardFor;
	}
	O.bGuard = GuardFor > 0.f && Gap < 5600.f && M->GetEnergy() > 0.2f;
	ShotsHere += FMath::Max(Fired - LastCount, 0);
	LastCount = Fired;
}

void UDHMechBrain::Evade(ADHMech* M, float DeltaTime)
{
	// shells and missiles on their way here
	const FVector Me = M->GetActorLocation();
	for (TActorIterator<ADHShot> It(M->GetWorld()); It; ++It)
	{
		if (It->GetOwner() == M)
		{
			continue;
		}
		const FVector To = Me - It->GetActorLocation(), V = It->GetActorForwardVector();
		const float Along = To | V;
		if (Along > 0.f && Along < 7000.f && (To - V * Along).Size() < M->GetSimpleCollisionRadius() * 2.f)
		{
			if (FMath::FRand() < Tactics.Dodge * DeltaTime * 6.f)
			{
				bWantDodge = true;
				DodgeTo = FVector(-V.Y, V.X, 0.f) * (FMath::RandBool() ? 1.f : -1.f);
			}
			break;
		}
	}
	if (bWantDodge)
	{
		bWantDodge = false;
		if (M->GetEnergy() > 0.25f)
		{
			M->Order.Move = DodgeTo.IsZero() ? M->GetActorRightVector() * (FMath::RandBool() ? 1.f : -1.f) : DodgeTo;
			M->Order.bDodge = true;
		}
		DodgeTo = FVector::ZeroVector;
	}
}

void UDHMechBrain::Guard(ADHMech* M)
{
	State = EMood::Watch;
	Enemy.Reset();
	bSees = false;
	Held = FVector::ZeroVector;
	Alarm = FleeLeft = 0.f;
	M->SetLock(nullptr, false);
	const FVector Me = M->GetActorLocation(), Off = Task.Post - Me;
	const float Away = Off.Size2D();
	bReturns = Away > (bReturns ? 250.f : 900.f);
	if (bReturns)
	{
		const FVector Go = Path(M, Off.GetSafeNormal2D() * FMath::Clamp(Away / 1500.f, 0.25f, 0.6f));
		M->Order.Move = Go;
		M->AimPoint = Me + Go.GetSafeNormal(UE_SMALL_NUMBER, M->GetActorForwardVector()) * 20000.f;
		return;
	}
	// it stands, and what it looks with goes slowly from one side to the other and rests at the ends
	const float Phase = FMath::Fmod(FMath::Abs(Task.Post.X + Task.Post.Y) * 0.01f, UE_TWO_PI);
	const float Swing = FMath::Clamp(1.5f * FMath::Sin(Clock * 0.23f + Phase), -1.f, 1.f) * 34.f;
	const FVector Looks = Task.Look.IsZero() ? FRotator(0, Task.PostYaw + Swing, 0).Vector() : (Task.Look - Me).GetSafeNormal2D(UE_SMALL_NUMBER, M->GetActorForwardVector());
	const FVector Want = Me + Looks * 20000.f - FVector(0, 0, 900.f);
	M->AimPoint = M->AimPoint.IsZero() ? Want : FMath::VInterpTo(M->AimPoint, Want, M->GetWorld()->GetDeltaSeconds(), 2.4f);
}

FVector UDHMechBrain::Wait(const ADHMech* M, const FVector& To, float Away)
{
	const FVector Dir = To.GetSafeNormal2D(UE_SMALL_NUMBER, M->GetActorForwardVector()), Round = FVector(-Dir.Y, Dir.X, 0.f);
	const FVector Off = Task.Place - M->GetActorLocation();
	const float Gap = Off.Size2D();
	State = EMood::Shift;
	bBoost = false;
	if (Away < Tactics.Near * 0.6f)
	{
		return -Dir + Round * Side * 0.5f;
	}
	bWalks = Gap > (bWalks ? 900.f : 2200.f);
	if (bWalks)
	{
		bBoost = Gap > 6000.f && Tactics.Boost > 0.3f;
		return Off.GetSafeNormal2D() * FMath::Clamp(Gap / 2500.f, 0.5f, 1.f);
	}
	// nobody stands like a post in a fight
	return Tactics.Circle > 0.4f ? Round * Side * 0.4f : FVector::ZeroVector;
}

void UDHMechBrain::Think(float DeltaTime)
{
	ADHMech* M = Cast<ADHMech>(GetOwner());
	if (!M)
	{
		return;
	}
	Clock += DeltaTime;
	SinceChoice += DeltaTime;
	SincePath += DeltaTime;
	NextDecision -= DeltaTime;
	FleeLeft = FMath::Max(FleeLeft - DeltaTime, 0.f);
	HoverLeft = FMath::Max(HoverLeft - DeltaTime, 0.f);
	Alarm = FMath::Max(Alarm - DeltaTime * 0.25f, 0.f);
	FDHMechOrder& O = M->Order;
	O = FDHMechOrder();
	if (!Task.bGuard && (SinceChoice > 0.8f || (Enemy.IsValid() && !ADHMech::IsStanding(Enemy.Get()))))
	{
		Choose(M);
		bSees = Enemy.IsValid() && Sees(M, Enemy.Get());
	}

	// Everyone who has heard of Dragon's Fire runs when it lights
	if (const ADHDragonsFire* D = ADHDragonsFire::Threat(M->GetActorLocation(), M->Team))
	{
		if (State != EMood::Flee)
		{
			NextDecision = 0.f;
		}
		FleeLeft = FMath::Max(FleeLeft, 6.f);
		const FVector From = (M->GetActorLocation() - D->GetActorLocation()).GetSafeNormal2D();
		const FVector Across(-From.Y, From.X, 0.f);
		State = EMood::Flee;
		O.Move = Path(M, (From * 0.55f + Across * Side).GetSafeNormal());
		O.bBoost = true;
		O.bHover = HoverLeft > 0.f;
		if (Enemy.IsValid())
		{
			Aim(M, DeltaTime);
		}
		Evade(M, DeltaTime);
		return;
	}
	if (Task.bGuard)
	{
		Guard(M);
		return;
	}
	if (!Enemy.IsValid())
	{
		State = EMood::Watch;
		Held = FVector::ZeroVector;
		// walks a slow beat until something comes
		if (NextDecision <= 0.f)
		{
			NextDecision = FMath::FRandRange(3.f, 7.f);
			Way = FMath::RandBool() ? FRotator(0, FMath::FRand() * 360.f, 0).Vector() * 0.6f : FVector::ZeroVector;
		}
		O.Move = Path(M, Way);
		if (!Way.IsZero())
		{
			M->AimPoint = M->GetActorLocation() + Way.GetSafeNormal() * 20000.f + FVector(0, 0, 300);
		}
		return;
	}
	const FVector To = Enemy->GetActorLocation() - M->GetActorLocation();
	const float Away = To.Size();
	if (NextDecision <= 0.f)
	{
		bSees = Sees(M, Enemy.Get());
		Decide(M, To, Away);
	}
	M->SetLock(bSees ? Enemy.Get() : nullptr, false);
	Aim(M, DeltaTime);
	const bool bWaits = Task.bSet && !Task.bPress && FleeLeft <= 0.f;
	O.Move = Path(M, (bWaits ? Wait(M, To, Away) : Way).GetClampedToMaxSize2D(1.f));
	O.bBoost = bBoost && M->GetEnergy() > 0.12f;
	if (bWantJump)
	{
		O.bJump = M->GetCharacterMovement()->IsMovingOnGround();
		bWantJump = !O.bJump;
	}
	// it catches itself before it hits the ground too hard
	const bool bDrops = M->GetVelocity().Z < -1500.f;
	O.bHover = HoverLeft > 0.f || bDrops;
	Fire(M, DeltaTime, Away);
	Evade(M, DeltaTime);
	// at arm's length another machine is fought by hand, and the hands lead the legs
	FDHMechOrder Hand;
	if (M->Duel->Think(Enemy.Get(), DeltaTime, Hand))
	{
		const bool bFree = !Hand.bGuard && !Hand.bMelee && !Hand.bMain && !M->Duel->bPuppet;
		Hand.bMain |= bFree && O.bMain && M->Weapons.IsValidIndex(0) && M->Weapons[0] && !M->Weapons[0]->IsMelee();
		Hand.bSecond = bFree && O.bSecond;
		Hand.Move = Path(M, Hand.Move);
		O = Hand;
		M->AimPoint = FMath::Lerp(M->AimPoint, ADHMech::MiddleOf(Enemy.Get()), 0.8f);
	}
}
