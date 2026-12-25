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
#include "GameFramework/PlayerController.h"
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
	C->Began = C->World->GetTimeSeconds();
	// nobody thinks faster than a thumb: the brains begin a moment after the lock
	C->Heave[0] = R.BindTime + FMath::FRandRange(0.18f, 0.30f);
	C->Heave[1] = R.BindTime + FMath::FRandRange(0.18f, 0.30f);
	// they slide on with what both of them brought, the heavier one having more say; whoever came in faster stands better
	const FVector VA = One->Mech->GetVelocity() * FVector(1, 1, 0), VB = Two->Mech->GetVelocity() * FVector(1, 1, 0);
	const float MA = FMath::Max(One->Kind().Mass, 0.1f), MB = FMath::Max(Two->Kind().Mass, 0.1f);
	C->Drift = ((VA * MA + VB * MB) / (MA + MB) * R.SlideShare).GetClampedToMaxSize(R.SlideMost);
	C->Going = C->Drift;
	C->Balance = FMath::Clamp(C->Balance + R.SpeedHead * FMath::Clamp(static_cast<float>((VA + VB) | C->Axis) / 2400.f, -1.f, 1.f), -0.4f, 0.4f);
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
		UCharacterMovementComponent* M = D->Mech->GetCharacterMovement();
		M->Velocity = FVector(C->Drift.X, C->Drift.Y, M->Velocity.Z);
		if (APlayerController* Pilot = Cast<APlayerController>(D->Mech->GetController()))
		{
			// when the view comes back it stands behind the machine and looks at the other one
			FRotator Look = Pilot->GetControlRotation();
			Look.Yaw = C->WayOf(D).Rotation().Yaw;
			Pilot->SetControlRotation(Look);
		}
		D->Mech->Back.V -= 160.f;
		D->Mech->Knees.V -= 160.f;
	}
	One->Sound(TEXT("SW_DH_ClashHit"), TEXT("SW_DH_Clash"), At, 1.f, C->bBlades ? 0.9f : 0.7f);
	C->Flash(1.f, 1.f);
	FDHStock::Shake(One, At, FMath::Min(0.9f * InPower, 1.6f), 8000.f);
	C->Freeze(R.ClashStop);
	return true;
}

FDHClash::~FDHClash()
{
	Thaw();
}

void FDHClash::Freeze(float For)
{
	const UWorld* W = World.Get();
	if (!W || For <= 0.f)
	{
		return;
	}
	Until = FMath::Max(Until, W->GetTimeSeconds() + For);
	bFrozen = true;
	for (UDHMechDuel* D : {A.Get(), B.Get()})
	{
		if (D && D->Mech)
		{
			D->Mech->CustomTimeDilation = 0.02f;
		}
	}
}

void FDHClash::Thaw()
{
	if (!bFrozen)
	{
		return;
	}
	bFrozen = false;
	for (UDHMechDuel* D : {A.Get(), B.Get()})
	{
		if (D && D->Mech)
		{
			D->Mech->CustomTimeDilation = 1.f;
		}
	}
}

void FDHClash::Flash(float Size, float Grit) const
{
	const UDHMechDuel* One = A.Get();
	if (!One)
	{
		return;
	}
	// just where the two edges cross, if both of them have one
	FVector At = Point, H, P, H2, P2;
	const UDHMechDuel* Two = B.Get();
	if (Two && One->Hands && Two->Hands && One->Hands->Steel(H, P) && Two->Hands->Steel(H2, P2))
	{
		FVector X, Y;
		FMath::SegmentDistToSegmentSafe(H, P, H2, P2, X, Y);
		At = FVector::Dist((X + Y) * 0.5, Point) < 260. ? (X + Y) * 0.5 : Point;
	}
	if (Size > 0.f)
	{
		// a little towards whoever looks on, so that the star stands before the steel and not behind it
		const APlayerCameraManager* Eye = UGameplayStatics::GetPlayerCameraManager(One, 0);
		One->Effect(TEXT("NS_DH_ClashCore"), Eye ? At + (Eye->GetCameraLocation() - At).GetClampedToMaxSize(170.) : At, FVector::UpVector, Size);
	}
	if (Grit > 0.f)
	{
		// steel slides off steel up and down between the two, a little towards the one who gives way
		const FVector Out = (FVector::UpVector + Axis * (0.35f * Balance + 0.18f * FMath::Sin(Seed + Seconds * 9.f))).GetSafeNormal();
		One->Effect(TEXT("NS_DH_ClashGrind"), At, Out, Grit);
		One->Effect(TEXT("NS_DH_ClashGrind"), At, -Out, Grit * 0.8f);
	}
}

FVector FDHClash::StandOf(const UDHMechDuel* D) const
{
	return IsFirst(D) ? Middle - Axis * AheadA : Middle + Axis * AheadB;
}

float FDHClash::PushOf(UDHMechDuel* D)
{
	const FDHDuelRules& R = UDHMechDuel::Rules();
	if (D->Mech->IsPlayerControlled() || D->Bidden == TEXT("mash"))
	{
		const float N = FMath::FloorToFloat(D->Pressed);
		D->Pressed -= N;
		return N * R.PressGain * D->Kind().Clash;
	}
	D->Pressed = 0.f;
	// a machine's brain heaves, breathes, and heaves again
	float& Next = Heave[IsFirst(D) ? 0 : 1];
	if (Seconds < Next)
	{
		return 0.f;
	}
	const float Pause = FMath::FRandRange(0.13f, 0.22f);
	Next = Seconds + Pause;
	const float Wave = 1.f + 0.55f * FMath::PerlinNoise1D(Seed + Seconds * 5.f + (IsFirst(D) ? 0.f : 57.f));
	return R.MindGain * Pause * Wave * D->Kind().Clash;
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
	// the clock of the world, not that of the two, which stands still now and then
	const double Now = One->GetWorld()->GetTimeSeconds();
	const float Real = FMath::Max(static_cast<float>(Now - Began) - Seconds, 0.f);
	Seconds = static_cast<float>(Now - Began);
	if (bFrozen && Now >= Until)
	{
		Thaw();
	}
	Bound = FMath::SmoothStep(0.f, 1.f, (Seconds - R.ClashStop * 0.5f) / FMath::Max(R.BindTime, 0.05f));
	Pulse = FMath::Max(Pulse - Real * 5.f, 0.f);
	Tick = FMath::Max(Tick - Real * 9.f, 0.f);
	for (UDHMechDuel* D : {One, Two})
	{
		D->Pressed += D->Bidden == TEXT("mash") ? 7.f * Real : 0.f;		// a test's thumb
	}
	if (Phase == EPhase::Bind)
	{
		if (Seconds >= R.BindTime)
		{
			Phase = EPhase::Struggle;
		}
	}
	else
	{
		const float PA = PushOf(One), PB = PushOf(Two);
		Balance = FMath::Clamp(Balance + PA - PB, -1.f, 1.f);
		if (PA > 0.f || PB > 0.f)
		{
			Pulse = FMath::Min(Pulse + 0.45f, 1.f);
			Tick = 1.f;
			if (Seconds >= NextTick)
			{
				// every push is felt: both stand still for one picture, and it flashes between them
				NextTick = Seconds + 0.11f;
				Freeze(R.TickStop);
				Flash(0.55f, 0.6f);
				FDHStock::Shake(One, Point, 0.22f, 5000.f);
				One->Sound(TEXT("SW_DH_MechBlock"), TEXT("SW_DH_Clash"), Point, 0.4f, 1.15f + 0.2f * FMath::Abs(Balance));
			}
		}
	}
	// ---- over the ground: what they brought runs out, and whoever is losing is driven back
	Drift *= FMath::Exp(-R.SlideFade * DeltaTime);
	Going = Drift + Axis * Pushed * R.SlidePush;
	for (const UDHMechDuel* D : {One, Two})
	{
		// at a wall, or where the ground ends, they stay where they are
		if (!D->Mech->GetCharacterMovement()->IsMovingOnGround() || (Seconds > 0.3f && FVector::Dist2D(StandOf(D), D->Mech->GetActorLocation()) > 240.f))
		{
			Drift = Going = FVector::ZeroVector;
		}
	}
	Ahead = Going * DeltaTime;
	Middle += Ahead;
	Met += Ahead;
	// whoever gains ground takes it: the point where they are locked wanders, and both have to step after it
	Pushed += (Balance - Pushed) * (1.f - FMath::Exp(-7.f * DeltaTime));
	const FVector Rest = Middle + Axis * Pushed * 95.f - FVector(0, 0, 22.f * FMath::Abs(Pushed));
	const float N = Seconds * 13.f + Seed;
	const FVector Tremble = FVector(FMath::PerlinNoise1D(N), FMath::PerlinNoise1D(N + 31.f), FMath::PerlinNoise1D(N + 67.f)) * (3.f + 5.f * Pulse);
	Point = FMath::Lerp(Met, Rest, Bound) + Tremble * Bound;

	// ---- steel on steel
	NextSpark -= Real;
	if (NextSpark <= 0.f)
	{
		NextSpark = FMath::FRandRange(0.07f, 0.13f);
		Flash(0.f, 0.35f + 0.3f * Pulse);
	}
	NextGroan -= Real;
	if (NextGroan <= 0.f)
	{
		NextGroan = FMath::FRandRange(0.55f, 0.85f);
		One->Sound(TEXT("SW_DH_ClashStrain"), TEXT("SW_DH_Brace"), Point, 0.75f + 0.25f * Pulse, 0.8f + 0.25f * FMath::Abs(Balance));
	}
	if (Phase == EPhase::Struggle && ((FMath::Abs(Balance) >= 1.f && Seconds >= R.ClashLeast) || Seconds > R.BindTime + R.StruggleTime))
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
	Thaw();
	One->SinceClash = Two->SinceClash = 0.f;
	const float Even = FMath::Pow(One->Kind().Mass / FMath::Max(Two->Kind().Mass, 0.1f), 0.7f);
	if (!Winner)
	{
		// neither: they tear themselves loose
		One->Shove = -WayA * 780.f / FMath::Clamp(Even, 0.6f, 1.6f) + Going * 0.6f;
		Two->Shove = WayA * 780.f * FMath::Clamp(Even, 0.6f, 1.6f) + Going * 0.6f;
		for (UDHMechDuel* D : {One, Two})
		{
			D->Note(TEXT("clashdraw"));
			D->Enter(EDHDuel::Parted, R.PartedTime / FMath::Max(D->Kind().Recovery, 0.2f));
		}
		Flash(0.8f, 0.9f);
		One->Sound(TEXT("SW_DH_MechParry"), TEXT("SW_DH_Clash"), Point, 0.9f, 1.1f);
		FDHStock::Shake(One, Point, 0.7f, 6000.f);
	}
	else
	{
		const FVector Way = WayOf(Winner);
		const float Weight = FMath::Clamp(FMath::Pow(Winner->Kind().Mass / FMath::Max(Loser->Kind().Mass, 0.1f), 0.7f), 0.55f, 1.6f);
		Winner->Note(TEXT("clashwon"));
		Loser->Note(TEXT("clashlost"));
		// out of it at once, the way the pilot is already steering
		Winner->Shove = Winner->Steer.SizeSquared() > 0.05f ? Winner->Steer.GetSafeNormal2D() * R.WonPace + Going * 0.4f : Way * 500.f + Going * 0.6f;
		Winner->AnswerLeft = R.AnswerTime + R.LostTime * 0.5f;
		Winner->Enter(EDHDuel::Won, R.WonTime / FMath::Max(Winner->Kind().Recovery, 0.2f));
		Loser->Shove = Way * R.LostPush * Weight + Going * 0.5f;
		Loser->Store *= 0.4f;
		Loser->Enter(EDHDuel::Lost, R.LostTime / FMath::Max(Loser->Kind().Recovery, 0.2f));
		Loser->Mech->Back.V -= 620.f;
			Loser->Mech->Knees.V -= 420.f;
		One->Sound(TEXT("SW_DH_ClashWon"), TEXT("SW_DH_Stagger"), Point, 1.f, 0.9f);
		One->Sound(TEXT("SW_DH_ClashHit"), TEXT("SW_DH_Clash"), Point, 1.f, 0.75f);
		Flash(1.15f, 1.f);
		One->Effect(TEXT("NS_DH_ClashGrind"), Point, Way, 1.2f);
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

bool FDHClash::MayQuit(const UDHMechDuel* Who) const
{
	// not in the first instant, and not any more when it is as good as lost
	return Phase != EPhase::Over && Seconds > 0.2f && For(Who) > -0.5f;
}

void FDHClash::Quit(UDHMechDuel* Who)
{
	UDHMechDuel* You = Other(Who);
	const TSharedPtr<FDHClash> Me = Who->Lock;
	End(nullptr, nullptr);
	Who->Shove = FVector::ZeroVector;
	Who->Enter(EDHDuel::Free, 0.f);
	Who->Note(TEXT("clashout"));
	if (You)
	{
		// the other one pushes into nothing
		You->Shove = -You->Shove * 0.6f;
	}
}

void FDHClash::Break()
{
	Phase = EPhase::Over;
	Thaw();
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
