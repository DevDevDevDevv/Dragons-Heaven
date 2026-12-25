#include "DHMechClash.h"

#include "DHBlast.h"
#include "DHHealthComponent.h"
#include "DHCombatTypes.h"
#include "DHMech.h"
#include "DHMechDuel.h"
#include "DHMechFists.h"
#include "DHMechWeapon.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"

bool FDHClash::Begin(UDHMechDuel* One, UDHMechDuel* Two, const FVector& At, float InPower, float Head)
{
	if (!One || !Two || One == Two || One->Lock || Two->Lock || !One->Mech || !Two->Mech)
	{
		return false;
	}
	const FDHDuelRules& R = UDHMechDuel::Rules();
	const TSharedPtr<FDHClash> C = MakeShared<FDHClash>();
	C->A = One;
	C->B = Two;
	C->World = One->GetWorld();
	const FVector P = One->Mech->GetActorLocation(), Q = Two->Mech->GetActorLocation();
	C->Axis = (Q - P).GetSafeNormal2D(UE_SMALL_NUMBER, One->Mech->GetActorForwardVector());
	// each brings its own reach to it; never closer than the two bodies allow
	C->AheadA = One->Kind().Ahead;
	C->AheadB = Two->Kind().Ahead;
	const float Least = One->Mech->GetSimpleCollisionRadius() + Two->Mech->GetSimpleCollisionRadius() + FMath::Max(One->Kind().Room, Two->Kind().Room), Has = C->AheadA + C->AheadB;
	if (Has < Least)
	{
		C->AheadA *= Least / Has;
		C->AheadB *= Least / Has;
	}
	// between them, where their reaches meet, at a height both can come to
	const float FootA = P.Z - One->Mech->GetSimpleCollisionHalfHeight(), FootB = Q.Z - Two->Mech->GetSimpleCollisionHalfHeight();
	const float Share = C->AheadA / (C->AheadA + C->AheadB);
	C->Middle = FVector(FMath::Lerp(P.X, Q.X, Share), FMath::Lerp(P.Y, Q.Y, Share), 0.f);
	C->Middle.Z = FMath::Lerp(FootA + One->Kind().High, FootB + Two->Kind().High, 0.5f);
	C->Met = At;
	C->Point = At;
	C->Power = InPower;
	C->Balance = FMath::Clamp(Head, -0.35f, 0.35f);
	C->Seed = FMath::FRandRange(0.f, 100.f);
	C->bSeen = One->Mech->IsPlayerControlled() || Two->Mech->IsPlayerControlled();
	const auto Bladed = [](const UDHMechDuel* D) { return D->Hands && !D->Hands->IsA<UDHMechFists>(); };
	C->bBlades = Bladed(One) && Bladed(Two);
	One->Lock = Two->Lock = C;
	One->Pressed = Two->Pressed = 0.f;
	One->Enter(EDHDuel::Clash, 60.f);
	Two->Enter(EDHDuel::Clash, 60.f);
	One->Note(TEXT("clash"));
	Two->Note(TEXT("clash"));
	for (UDHMechDuel* D : {One, Two})
	{
		D->Mech->GetCharacterMovement()->StopMovementImmediately();
		D->Mech->Back.V -= 160.f;
		D->Mech->Knees.V -= 160.f;
	}
	One->Sound(TEXT("SW_DH_ClashHit"), TEXT("SW_DH_Clash"), At, 1.f, C->bBlades ? 0.9f : 0.7f);
	One->Sparks(At, FVector::UpVector, 2.2f);
	One->Sparks(At, C->WayOf(One), 1.6f);
	One->Sparks(At, C->WayOf(Two), 1.6f);
	FDHStock::Shake(One, At, FMath::Min(0.9f * InPower, 1.6f), 8000.f);
	if (C->bSeen && R.SlowFor > 0.f)
	{
		C->SlowLeft = R.SlowFor;
		C->Slow(true);
	}
	return true;
}

FDHClash::~FDHClash()
{
	Slow(false);
}

void FDHClash::Slow(bool bOn)
{
	UWorld* W = World.Get();
	if (bOn == bSlow || !W)
	{
		return;
	}
	// somebody else may have hold of the clock (sleeping): then it stays theirs
	const float Now = UGameplayStatics::GetGlobalTimeDilation(W), To = UDHMechDuel::Rules().SlowTo;
	if (bOn ? FMath::IsNearlyEqual(Now, 1.f, 0.01f) : FMath::IsNearlyEqual(Now, To, 0.01f))
	{
		UGameplayStatics::SetGlobalTimeDilation(W, bOn ? To : 1.f);
	}
	bSlow = bOn;
}

FVector FDHClash::StandOf(const UDHMechDuel* D) const
{
	return IsFirst(D) ? Middle - Axis * AheadA : Middle + Axis * AheadB;
}

float FDHClash::PushOf(UDHMechDuel* D, float DeltaTime)
{
	const FDHDuelRules& R = UDHMechDuel::Rules();
	if (D->Bidden == TEXT("mash"))
	{
		D->Pressed += 7.f * DeltaTime;		// a test's thumb
	}
	const float Pressed = D->Pressed;
	D->Pressed = 0.f;
	if (D->Mech->IsPlayerControlled() || D->Bidden == TEXT("mash"))
	{
		return Pressed * R.PressGain * D->Kind().Clash;
	}
	// a machine's brain heaves in waves: now it gains, now it has to breathe
	const float Wave = 1.f + 0.55f * FMath::PerlinNoise1D(Seed + Seconds * 1.7f + (IsFirst(D) ? 0.f : 57.f));
	return R.MindGain * Wave * D->Kind().Clash * DeltaTime;
}

void FDHClash::Step(float DeltaTime)
{
	UDHMechDuel *One = A.Get(), *Two = B.Get();
	if (Phase == EPhase::Over)
	{
		return;
	}
	if (!One || !Two || One->Mech->IsWrecked() || Two->Mech->IsWrecked() || FVector::Dist2D(One->Mech->GetActorLocation(), Two->Mech->GetActorLocation()) > (AheadA + AheadB) * 1.8f + 300.f)
	{
		Break();
		return;
	}
	const FDHDuelRules& R = UDHMechDuel::Rules();
	Seconds += DeltaTime;
	if (bSlow)
	{
		SlowLeft -= DeltaTime / FMath::Max(UGameplayStatics::GetGlobalTimeDilation(One), 0.05f);
		if (SlowLeft <= 0.f)
		{
			Slow(false);
		}
	}
	Bound = FMath::SmoothStep(0.f, 1.f, Seconds / FMath::Max(R.BindTime, 0.05f));
	Pulse = FMath::Max(Pulse - DeltaTime * 3.5f, 0.f);
	const float Before = Balance;
	if (Phase == EPhase::Bind)
	{
		if (Seconds >= R.BindTime)
		{
			Phase = EPhase::Struggle;
			One->Pressed = Two->Pressed = 0.f;
		}
	}
	else
	{
		const float PA = PushOf(One, DeltaTime), PB = PushOf(Two, DeltaTime);
		if (PA > 0.05f || PB > 0.05f)
		{
			Pulse = FMath::Min(Pulse + 0.45f, 1.f);
		}
		Balance = FMath::Clamp(Balance + PA - PB, -1.f, 1.f);
	}
	// whoever gains ground takes it: the point where they are locked wanders, and both have to step after it
	Pushed += (Balance - Pushed) * (1.f - FMath::Exp(-3.f * DeltaTime));
	const FVector Rest = Middle + Axis * Pushed * 95.f - FVector(0, 0, 22.f * FMath::Abs(Pushed));
	const float N = Seconds * 13.f + Seed;
	const FVector Tremble = FVector(FMath::PerlinNoise1D(N), FMath::PerlinNoise1D(N + 31.f), FMath::PerlinNoise1D(N + 67.f)) * (3.f + 5.f * Pulse);
	Point = FMath::Lerp(Met, Rest, Bound) + Tremble * Bound;

	// ---- steel on steel
	NextSpark -= DeltaTime;
	if (NextSpark <= 0.f)
	{
		NextSpark = FMath::FRandRange(0.10f, 0.24f) / (1.f + Pulse);
		One->Sparks(Point, (FVector::UpVector + (FMath::RandBool() ? Axis : -Axis) * 0.8f).GetSafeNormal(), 0.45f + 0.55f * Pulse);
	}
	NextGroan -= DeltaTime;
	if (NextGroan <= 0.f)
	{
		NextGroan = FMath::FRandRange(0.55f, 0.85f);
		One->Sound(TEXT("SW_DH_ClashStrain"), TEXT("SW_DH_Brace"), Point, 0.75f + 0.25f * Pulse, 0.8f + 0.25f * FMath::Abs(Balance));
	}
	if (Phase == EPhase::Struggle && FMath::Abs(Balance - Before) > 0.05f)
	{
		FDHStock::Shake(One, Point, 0.22f, 5000.f);
	}
	if (Phase == EPhase::Struggle && (FMath::Abs(Balance) >= 1.f || Seconds > R.BindTime + R.StruggleTime))
	{
		if (FMath::Abs(Balance) < R.DrawBand)
		{
			End(nullptr, nullptr);
		}
		else
		{
			End(Balance > 0.f ? One : Two, Balance > 0.f ? Two : One);
		}
	}
}

void FDHClash::End(UDHMechDuel* Winner, UDHMechDuel* Loser)
{
	const FDHDuelRules& R = UDHMechDuel::Rules();
	UDHMechDuel *One = A.Get(), *Two = B.Get();
	const FVector WayA = Axis;
	Phase = EPhase::Over;
	Slow(false);
	One->SinceClash = Two->SinceClash = 0.f;
	const float Even = FMath::Pow(One->Kind().Mass / FMath::Max(Two->Kind().Mass, 0.1f), 0.7f);
	if (!Winner)
	{
		// neither: they tear themselves loose
		One->Shove = -WayA * 780.f / FMath::Clamp(Even, 0.6f, 1.6f);
		Two->Shove = WayA * 780.f * FMath::Clamp(Even, 0.6f, 1.6f);
		for (UDHMechDuel* D : {One, Two})
		{
			D->Note(TEXT("clashdraw"));
			D->Enter(EDHDuel::Parted, R.PartedTime / FMath::Max(D->Kind().Recovery, 0.2f));
		}
		One->Sparks(Point, FVector::UpVector, 1.6f);
		One->Sound(TEXT("SW_DH_MechParry"), TEXT("SW_DH_Clash"), Point, 0.9f, 1.1f);
		FDHStock::Shake(One, Point, 0.7f, 6000.f);
	}
	else
	{
		const FVector Way = WayOf(Winner);
		const float Weight = FMath::Clamp(FMath::Pow(Winner->Kind().Mass / FMath::Max(Loser->Kind().Mass, 0.1f), 0.7f), 0.55f, 1.6f);
		Winner->Note(TEXT("clashwon"));
		Loser->Note(TEXT("clashlost"));
		Winner->Shove = Way * 260.f;
		Winner->AnswerLeft = R.AnswerTime + R.LostTime * 0.5f;
		Winner->Enter(EDHDuel::Won, R.WonTime / FMath::Max(Winner->Kind().Recovery, 0.2f));
		Loser->Shove = Way * R.LostPush * Weight;
		Loser->Store *= 0.4f;
		Loser->Enter(EDHDuel::Lost, R.LostTime / FMath::Max(Loser->Kind().Recovery, 0.2f));
		Loser->Mech->Back.V -= 620.f;
		Loser->Mech->Knees.V -= 420.f;
		One->Sound(TEXT("SW_DH_ClashWon"), TEXT("SW_DH_Stagger"), Point, 1.f, 0.9f);
		One->Sound(TEXT("SW_DH_ClashHit"), TEXT("SW_DH_Clash"), Point, 1.f, 0.75f);
		One->Sparks(Point, Way, 2.4f);
		FDHStock::Shake(One, Point, 1.4f, 9000.f);
		if (UDHBlastSubsystem* S = UDHBlastSubsystem::Get(One))
		{
			S->Wave(Loser->Mech->GetActorLocation() - FVector(0, 0, Loser->Mech->GetSimpleCollisionHalfHeight()), 1500.f, 160.f, 1.1f);
		}
		FHitResult H;
		H.ImpactPoint = H.Location = Point;
		H.ImpactNormal = H.Normal = -Way;
		H.Component = Loser->Mech->GetMesh();
		H.HitObjectHandle = FActorInstanceHandle(Loser->Mech);
		ADHMech* By = Winner->Mech;
		Loser->bJudged = true;
		UGameplayStatics::ApplyPointDamage(Loser->Mech, R.LostDamage * Power * Winner->Kind().Power, Way, H, By->GetController(), By, UDHDamageHeavy::StaticClass());
		Loser->bJudged = false;
	}
	One->Lock.Reset();
	Two->Lock.Reset();
}

void FDHClash::Break()
{
	Phase = EPhase::Over;
	Slow(false);
	for (UDHMechDuel* D : {A.Get(), B.Get()})
	{
		if (D)
		{
			D->SinceClash = 0.f;
			D->Shove = FVector::ZeroVector;
			if (D->State == EDHDuel::Clash)
			{
				D->Enter(EDHDuel::Free, 0.f);
			}
			D->Lock.Reset();
		}
	}
}
