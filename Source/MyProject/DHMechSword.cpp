#include "DHCastellan.h"

#include "DHBlast.h"
#include "DHMechDuel.h"
#include "DHMechExecution.h"
#include "DHMechFists.h"
#include "DHVehicleAnimInstance.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ProceduralMeshComponent.h"

struct FDHSwordKey
{
	float T;
	float V[FDHSwordPose::Num];
};

#include "DHSwordMoves.inl"

/** A movement: its keys, how long it takes. */
struct FDHSwordMoveDef
{
	const FDHSwordKey* Keys;
	int32 Num;
	float Seconds;
};

/** A blow: when the edge is in it, from 0 to 1 of the movement, what it does, how far the machine throws itself, and from when the next may follow. */
struct FDHSwordBlow
{
	float From, To, Damage, Reach, Arc, Push, Lunge, LungeTime, Next, Heat;
};

static FDHSwordMoveDef DHMoveOf(EDHSwordMove M)
{
	if (M == EDHSwordMove::Execute || M == EDHSwordMove::Ended)
	{
		// the last blow is drawn together with whoever takes it: both stand in mechduel.json
		static_assert(sizeof(FDHSwordKey) == 26 * sizeof(float));
		const TSharedPtr<FDHDuelBook>* B = FDHDuelData::Get().Books.Find(TEXT("Castellan"));
		const FDHDuelMove* X = B ? (*B)->Find(M == EDHSwordMove::Execute ? TEXT("execute") : TEXT("ended")) : nullptr;
		if (X && X->Keys.Num() >= 52)
		{
			return {reinterpret_cast<const FDHSwordKey*>(X->Keys.GetData()), X->Keys.Num() / 26, X->Seconds};
		}
		M = M == EDHSwordMove::Ended ? EDHSwordMove::Broken : M;
	}
#define DH_MOVE(N, S) {N, UE_ARRAY_COUNT(N), S}
	static const FDHSwordMoveDef All[] = {DH_MOVE(DHSwordDraw, 0.85f), DH_MOVE(DHSwordDraw, 0.85f), DH_MOVE(DHSwordReady, 1.f), DH_MOVE(DHSwordCut1, 0.95f), DH_MOVE(DHSwordCut2, 0.9f),
		DH_MOVE(DHSwordCut3, 1.2f), DH_MOVE(DHSwordRaise, 0.9f), DH_MOVE(DHSwordSlam, 1.35f), DH_MOVE(DHSwordThrust, 0.85f), DH_MOVE(DHSwordGuard, 1.f), DH_MOVE(DHSwordSheathe, 1.1f),
		DH_MOVE(DHSwordRise, 0.95f), DH_MOVE(DHSwordFinish, 1.8f), DH_MOVE(DHSwordParry, 0.45f), DH_MOVE(DHSwordMissed, 0.45f), DH_MOVE(DHSwordDeflected, 1.1f), DH_MOVE(DHSwordFlinch, 0.85f), DH_MOVE(DHSwordBroken, 2.6f), DH_MOVE(DHSwordBind, 1.f),
		DH_MOVE(DHSwordWon, 0.8f), DH_MOVE(DHSwordLost, 1.7f), DH_MOVE(DHSwordParted, 0.7f), DH_MOVE(DHSwordExecute, 2.1f)};
#undef DH_MOVE
	return All[static_cast<int32>(M)];
}

/** From the fist to the place on the blade that is in the wound, in cm. */
static constexpr float DHBladeIn = 300.f;

static const FDHSwordBlow* DHBlowOf(EDHSwordMove M)
{
	static const FDHSwordBlow One{0.42f, 0.66f, 560.f, 760.f, 68.f, 1500.f, 2300.f, 0.30f, 0.72f, 2.f};
	static const FDHSwordBlow Two{0.36f, 0.64f, 560.f, 780.f, 78.f, 1500.f, 2300.f, 0.30f, 0.72f, 2.f};
	static const FDHSwordBlow Three{0.44f, 0.58f, 900.f, 800.f, 44.f, 2300.f, 2900.f, 0.34f, 0.84f, 4.f};
	static const FDHSwordBlow Slam{0.17f, 0.32f, 1500.f, 820.f, 40.f, 3200.f, 3000.f, 0.30f, 0.86f, 11.f};
	static const FDHSwordBlow Thrust{0.28f, 0.60f, 980.f, 980.f, 26.f, 2600.f, 6200.f, 0.38f, 0.74f, 4.f};
	static const FDHSwordBlow Rise{0.42f, 0.64f, 600.f, 760.f, 56.f, 1700.f, 1900.f, 0.30f, 0.74f, 3.f};
	static const FDHSwordBlow Finish{0.25f, 0.40f, 1850.f, 980.f, 28.f, 3600.f, 4600.f, 0.34f, 0.94f, 12.f};
	switch (M)
	{
	case EDHSwordMove::Finish: return &Finish;
	case EDHSwordMove::Rise: return &Rise;
	case EDHSwordMove::CutOne: return &One;
	case EDHSwordMove::CutTwo: return &Two;
	case EDHSwordMove::CutThree: return &Three;
	case EDHSwordMove::Slam: return &Slam;
	case EDHSwordMove::Thrust: return &Thrust;
	default: return nullptr;
	}
}

FDHSwordPose FDHSwordPose::Mix(const FDHSwordPose& A, const FDHSwordPose& B, float K)
{
	FDHSwordPose R;
	for (int32 i = 0; i < Num; ++i)
	{
		R.V[i] = FMath::Lerp(A.V[i], B.V[i], K);
	}
	const FQuat S = FQuat::Slerp(A.Turn(), B.Turn(), K);
	R.V[Q] = S.X;
	R.V[Q + 1] = S.Y;
	R.V[Q + 2] = S.Z;
	R.V[Q + 3] = S.W;
	return R;
}

FDHSwordPose UDHMechSword::Sample(EDHSwordMove Move, float At01) const
{
	// curves through the keys that never swing past them, as cf_moves.py draws them
	const FDHSwordMoveDef M = DHMoveOf(Move);
	const float X = Move == EDHSwordMove::Rack ? 0.f : FMath::Clamp(At01, 0.f, 1.f);
	int32 i = 0;
	while (i < M.Num - 2 && X > M.Keys[i + 1].T)
	{
		++i;
	}
	const FDHSwordKey &A = M.Keys[i], &B = M.Keys[i + 1];
	const float H = B.T - A.T, S = FMath::Clamp((X - A.T) / H, 0.f, 1.f), R = 1.f - S;
	const auto Slope = [&M](int32 k, int32 c)
	{
		if (k <= 0 || k >= M.Num - 1)
		{
			return 0.f;
		}
		const float H0 = M.Keys[k].T - M.Keys[k - 1].T, H1 = M.Keys[k + 1].T - M.Keys[k].T;
		const float D0 = (M.Keys[k].V[c] - M.Keys[k - 1].V[c]) / H0, D1 = (M.Keys[k + 1].V[c] - M.Keys[k].V[c]) / H1;
		const float W0 = 2.f * H1 + H0, W1 = H1 + 2.f * H0;
		return D0 * D1 > 0.f ? (W0 + W1) / (W0 / D0 + W1 / D1) : 0.f;
	};
	FDHSwordPose Out;
	for (int32 c = 0; c < FDHSwordPose::Num; ++c)
	{
		Out.V[c] = A.V[c] * (1.f + 2.f * S) * R * R + Slope(i, c) * H * S * R * R + B.V[c] * S * S * (3.f - 2.f * S) + Slope(i + 1, c) * H * S * S * (S - 1.f);
	}
	return Out;
}

UDHMechSword::UDHMechSword()
{
	Damage = 560.f;
	Reach = 760.f;
	Interval = 0.f;
	HeatPerShot = 2.f;
	NearRange = 0.f;
	FarRange = 1300.f;
}

void UDHMechSword::BeginPlay()
{
	Super::BeginPlay();
	Shown = Before = Sample(EDHSwordMove::Rack, 0.f);
	if (UMaterialInterface* M = FDHStock::Material(TEXT("M_DH_BladeTrail")))
	{
		Trail = NewObject<UProceduralMeshComponent>(GetOwner());
		Trail->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Trail->SetCastShadow(false);
		Trail->SetVisibleInRayTracing(false);
		Trail->SetUsingAbsoluteLocation(true);
		Trail->SetUsingAbsoluteRotation(true);
		Trail->SetUsingAbsoluteScale(true);
		Trail->SetupAttachment(GetOwner()->GetRootComponent());
		Trail->RegisterComponent();
		TrailPaint = UMaterialInstanceDynamic::Create(M, this);
	}
}

bool UDHMechSword::IsStriking() const
{
	return Do == EDHSwordMove::Raise || Do == EDHSwordMove::Execute || DHBlowOf(Do) != nullptr;
}

FVector UDHMechSword::Front() const
{
	return Mech->Duel->Front();
}

bool UDHMechSword::Now(FDHBlow& Out) const
{
	const FDHDuelRules& R = UDHMechDuel::Rules();
	const bool bRaised = Do == EDHSwordMove::Raise;
	const FDHSwordBlow* B = DHBlowOf(bRaised ? EDHSwordMove::Slam : Do);
	if (!B || (bRaised && Seconds < 0.15f) || (!bRaised && T > B->To))
	{
		return false;
	}
	const float Long = DHMoveOf(bRaised ? EDHSwordMove::Slam : Do).Seconds / FMath::Max(Mech->Duel->Kind().Speed, 0.2f);
	Out.bBlade = true;
	Out.bHeavy = bRaised || Do == EDHSwordMove::Slam || Do == EDHSwordMove::Finish;
	Out.Charge = Out.bHeavy ? Charge : 0.f;
	Out.Way = Do == EDHSwordMove::Finish ? EDHBlowWay::Thrust : Out.bHeavy || Do == EDHSwordMove::CutThree ? EDHBlowWay::Over : Do == EDHSwordMove::CutTwo ? EDHBlowWay::Left : Do == EDHSwordMove::Thrust ? EDHBlowWay::Thrust : Do == EDHSwordMove::Rise ? EDHBlowWay::Up : EDHBlowWay::Right;
	Out.Damage = bRaised ? B->Damage : Damage;
	Out.Push = B->Push;
	Out.Due = bRaised ? B->From * Long + FMath::Max(R.ChargeLeast - Seconds, 0.05f) : (B->From - T) * Long;
	Out.Left = bRaised ? Out.Due + 0.2f : (B->To - T) * Long;
	Out.Serial = Count;
	return true;
}

bool UDHMechSword::Steel(FVector& HeelAt, FVector& PointAt) const
{
	HeelAt = Mech->PlaceOf(TEXT("edge_1"));
	PointAt = Mech->PlaceOf(TEXT("edge_2"));
	return IsDrawn();
}

void UDHMechSword::Met(EDHMeet How)
{
	const float Hold = UDHMechDuel::Rules().HitStop;
	Stop = How == EDHMeet::Hit || How == EDHMeet::Broken ? Hold * (Do == EDHSwordMove::Finish ? 2.4f : Do == EDHSwordMove::Slam ? 1.8f : 1.f) : How == EDHMeet::Blocked ? Hold * 1.4f : Stop;
}

void UDHMechSword::Show(int32 Move, float At01)
{
	if (Move < 0 && Shows >= 0)
	{
		Go(EDHSwordMove::Ready, 0.2f);
	}
	Shows = FMath::Min(Move, static_cast<int32>(EDHSwordMove::Ended));
	ShowsAt = At01;
}

void UDHMechSword::Stance(EDHDuel State, float InSeconds)
{
	EDHSwordMove M = EDHSwordMove::Ready;
	float Blend = 0.09f;
	switch (State)
	{
	case EDHDuel::Free:
		if (Do >= EDHSwordMove::Parry)
		{
			Go(EDHSwordMove::Ready, 0.25f);
		}
		return;
	case EDHDuel::Guard: return;							// taken up in Advance, as soon as the blade is out
	case EDHDuel::Parry: M = EDHSwordMove::Parry; Blend = 0.05f; break;
	case EDHDuel::Missed: M = EDHSwordMove::Missed; Blend = 0.16f; break;
	case EDHDuel::Deflected: M = EDHSwordMove::Deflected; Blend = 0.07f; break;
	case EDHDuel::Flinch: M = EDHSwordMove::Flinch; break;
	case EDHDuel::Broken: M = EDHSwordMove::Broken; Blend = 0.07f; break;
	case EDHDuel::Clash: M = EDHSwordMove::Bind; Blend = 0.07f; break;
	case EDHDuel::Won: M = EDHSwordMove::Won; Blend = 0.12f; break;
	case EDHDuel::Lost: M = EDHSwordMove::Lost; break;
	case EDHDuel::Parted: M = EDHSwordMove::Parted; Blend = 0.14f; break;
	case EDHDuel::Kill: M = EDHSwordMove::Execute; Blend = IsDrawn() ? 0.12f : 0.2f; break;
	case EDHDuel::Doomed: M = EDHSwordMove::Ended; Blend = 0.09f; break;
	}
	Go(M, Blend);
	Length = InSeconds;
	Planned = 0;
}

void UDHMechSword::PutAway()
{
	if (Do == EDHSwordMove::Ready)
	{
		Go(EDHSwordMove::Sheathe, 0.12f);
	}
}

void UDHMechSword::Go(EDHSwordMove Move, float Blend)
{
	Before = Shown;
	BlendFor = Blend;
	Do = Move;
	T = Seconds = Idle = 0.f;
	bThrown = bLanded = bQueue = false;
	Cut.Reset();
	At = IsStriking() ? 0.f : -1.f;
	if (const FDHSwordBlow* B = DHBlowOf(Move))
	{
		Damage = B->Damage * (Edge) * (Move == EDHSwordMove::Slam || Move == EDHSwordMove::Finish ? 0.8f + 0.45f * Charge : 1.f);
		Reach = B->Reach;
		Arc = B->Arc;
		Push = B->Push;
		HitFrom = B->From;
		HitTo = B->To;
	}
	const FVector Hip = Mech->GetActorLocation();
	if (Move == EDHSwordMove::Draw || Move == EDHSwordMove::Sheathe)
	{
		FDHStock::Play(this, Move == EDHSwordMove::Draw ? TEXT("SW_DH_SwordDraw") : TEXT("SW_DH_SwordHome"), Hip, 1.f, 1.f, 12000.f);
	}
	else if (Move == EDHSwordMove::Raise)
	{
		Charge = 0.f;
		FDHStock::Play(this, TEXT("SW_DH_SwordHeat"), Hip, 1.f, 1.f, 14000.f);
	}
	else if (Move == EDHSwordMove::Guard)
	{
		FDHStock::Play(this, TEXT("SW_DH_Brace"), Hip, 0.7f, 1.25f, 9000.f);
	}
}

bool UDHMechSword::Ends(float InCharge, FDHEnding& Out) const
{
	const TSharedPtr<FDHDuelBook>* B = FDHDuelData::Get().Books.Find(TEXT("Castellan"));
	const FDHDuelMove* X = B ? (*B)->Find(TEXT("execute")) : nullptr;
	const UDHVehicleAnimInstance* A = Mech->Anim();
	if (!X || !A || X->Keys.Num() < 52 || X->Setup <= 0.f || X->Turned <= X->Setup || X->Kill <= X->Turned || X->Yank <= X->Kill)
	{
		return false;
	}
	Out.Seconds = X->Seconds;
	Out.One = X->Setup;
	Out.Turned = X->Turned;
	Out.Two = X->Kill;
	Out.Three = X->Yank;
	Out.Page = TEXT("Castellan");
	const FVector S = A->RestOf(TEXT("upperarm_L")).GetLocation(), E = A->RestOf(TEXT("forearm_L")).GetLocation(), W = A->RestOf(TEXT("hand_L")).GetLocation();
	Out.HandAt = S;
	Out.HandLong = ((E - S).Size() + (W - E).Size()) * X->Stretch[0] + 75.;
	const auto Leans = [&](const FVector& P, const FDHSwordPose& Q)
	{
		const float* V = Q.V;
		return FDHExecution::Posed(Mech, TEXT("chest"), P, FVector(V[FDHSwordPose::Hip], 0., V[FDHSwordPose::Hip + 1]), FVector(V[FDHSwordPose::Hip + 3], V[FDHSwordPose::Hip + 2], 0.), FVector(V[FDHSwordPose::Chest + 1], V[FDHSwordPose::Chest], V[FDHSwordPose::Chest + 2]));
	};
	const FDHSwordPose Home = Sample(EDHSwordMove::Execute, X->Kill);
	Out.HandAt = Leans(S, Sample(EDHSwordMove::Execute, X->Setup));
	Out.ToolAt = Leans(Home.At(FDHSwordPose::P), Home);
	Out.ToolLong = DHBladeIn;
	Out.View = 1.f;
	Out.Damage = DHBlowOf(EDHSwordMove::Finish)->Damage * Edge * (0.8f + 0.45f * InCharge);
	Out.Side = -1.f;
	return true;
}

void UDHMechSword::Strike()
{
	if (Mech->Duel->Execute(-1.f))
	{
		return;
	}
	const bool bFast = Mech->IsBoosting() || Mech->GetVelocity().Size2D() > Mech->MarchSpeed * 1.5f;
	// which way it steps decides where the blade comes from
	const FVector Way = Front(), Go2 = Mech->Order.Move;
	const float Fore = Go2 | Way, Aside = Go2 | FVector(-Way.Y, Way.X, 0.f);
	const EDHSwordMove M = bFast ? EDHSwordMove::Thrust : Fore < -0.5f ? EDHSwordMove::Rise : Aside > 0.5f && FMath::Abs(Fore) < 0.6f ? EDHSwordMove::CutTwo : EDHSwordMove::CutOne;
	Go(M, M == EDHSwordMove::CutTwo ? 0.20f : 0.12f);
	++Count;
}

void UDHMechSword::Choose(float Gap, float DeltaTime)
{
	UDHMechDuel::FWish& W = Mech->Duel->Wish;
	if (Mech->Duel->Execute(-1.f))
	{
		return;
	}
	if (W.bHeavy || W.Blows > 0)
	{
		// another machine: what to do has been thought about already
		if (W.bHeavy)
		{
			Go(EDHSwordMove::Raise, 0.16f);
		}
		else
		{
			const float R = FMath::FRand();
			Go(Gap > 560.f ? EDHSwordMove::Thrust : R < 0.5f ? EDHSwordMove::CutOne : R < 0.75f ? EDHSwordMove::CutTwo : EDHSwordMove::Rise, 0.16f);
			Planned = W.Blows - 1;
			W.Blows = 0;
		}
		++Count;
	}
	else if (Mech->Duel->IsNear())
	{
		return;
	}
	else if (Gap < 520.f)
	{
		Go(FMath::FRand() < 0.26f ? EDHSwordMove::Raise : EDHSwordMove::CutOne, 0.12f);
		Planned = FMath::RandRange(0, 2);
		++Count;
	}
	else if (Gap < 1300.f && FMath::FRand() < DeltaTime * 1.8f * (Mech->Duel->IsNear() ? 0.4f : 1.f))
	{
		Go(EDHSwordMove::Thrust, 0.12f);
		++Count;
	}
}

/** The heavy ones end in the sand. */
void UDHMechSword::Land()
{
	bLanded = true;
	UDHBlastSubsystem* B = UDHBlastSubsystem::Get(this);
	const FVector In = Mech->PlaceOf(TEXT("edge_1")), Tip = Mech->PlaceOf(TEXT("edge_2"));
	FVector G, N;
	if (!B || !FDHStock::Ground(GetWorld(), Tip, G, N, 700.f, 700.f) || Tip.Z - G.Z > 260.f)
	{
		return;
	}
	const FVector Out = (Tip - In).GetSafeNormal2D();
	if (Do == EDHSwordMove::Slam)
	{
		B->Burst(EDHBlastTier::Slam, G, N, Mech, nullptr, 0.9f + 0.5f * Charge);
		Mech->Recoil(Out, 90.f, 0.9f);
		// it opens a furrow ahead of itself, still glowing
		for (int32 i = 0; i < 6; ++i)
		{
			FVector P, Up;
			if (FDHStock::Ground(GetWorld(), G + Out * (i * 150.f - 200.f), P, Up, 500.f, 500.f))
			{
				B->Crater(P, 150.f - 14.f * i, 0.7f * Charge, 45.f);
				B->Clods(P, 5, 1100.f, 14.f, Out * 0.7f);
				B->Puff(P + Up * 60.f, (Out * 0.8f + Up) * FMath::FRandRange(500.f, 1100.f), 170.f, 1.7f, 0.35f * Charge, 160.f, 0.03f * i, 0.f);
			}
		}
	}
	else
	{
		B->Wave(G, 1100.f, 120.f, 0.8f);
		B->Clods(G, 10, 1000.f, 14.f, Out * 0.5f);
		B->Crater(G, 130.f, 0.f, 30.f);
		FDHStock::Play(this, TEXT("SW_DH_Step"), G, 1.f, 0.85f, 16000.f);
		FDHStock::Shake(this, G, 0.5f, 5000.f);
	}
}

int32 UDHMechSword::Bound() const
{
	const FDHSwordBlow* B = DHBlowOf(Do);
	return !B ? 0 : Do == EDHSwordMove::Slam || Do == EDHSwordMove::Finish ? 2 : T > B->To || (Cut.Num() > 0 && T > (B->From + B->To) * 0.5f) ? 1 : 3;
}

void UDHMechSword::Loose()
{
	bQueue = false;
	Planned = 0;
	Go(EDHSwordMove::Ready, 0.18f);
}

void UDHMechSword::Advance(float DeltaTime, bool bTrigger)
{
	if (!Mech)
	{
		return;
	}
	const bool bPlayer = Mech->IsPlayerControlled(), bAble = Mech->IsAble();
	const bool bPress = bTrigger && !bHeld;
	bHeld = bTrigger;
	HeldFor = bTrigger ? HeldFor + DeltaTime : 0.f;
	Since += DeltaTime;
	Stop = FMath::Max(Stop - DeltaTime, 0.f);
	GuardRest = FMath::Max(GuardRest - DeltaTime, 0.f);
	UDHMechDuel* Duel = Mech->Duel;
	SinceSecond = Mech->Order.bSecond ? 0.f : SinceSecond + DeltaTime;
	const bool bWard = Duel->IsGuarding() && bAble && GuardRest <= 0.f;
	const float Was = T;
	// steel in steel holds for a moment
	const float Step = DeltaTime * (Stop > 0.f ? 0.12f : 1.f);
	Seconds += Step;
	const bool bStance = Do >= EDHSwordMove::Parry;
	T = FMath::Min(T + Step / (bStance && Length > 0.f ? Length : DHMoveOf(Do).Seconds / (DHBlowOf(Do) ? FMath::Max(Duel->Kind().Speed, 0.2f) : 1.f)), 1.f);
	if (Do == EDHSwordMove::Bind)
	{
		T = 0.5f + 0.5f * Duel->GetBalance();
	}
	else if (const FDHExecution* Last = Duel->GetEnding(); Last && Last->IsBy(Duel) && Do == EDHSwordMove::Execute)
	{
		T = Last->At01();		// it waits for the machine to be near enough
	}
	else if (Last && Last->IsHeld() && Do == EDHSwordMove::Ended)
	{
		T = Last->You01();		// one clock for the two of them
	}
	if (Shows >= 0)
	{
		Do = static_cast<EDHSwordMove>(Shows);
		T = ShowsAt;
		Shown = Sample(Do, T);
		return;
	}

	if (const FDHSwordBlow* B = DHBlowOf(Do))
	{
		At = T;
		if (!bThrown && T > FMath::Max(B->From - 0.16f, 0.f))
		{
			bThrown = true;
			Mech->Lunge(Front(), Duel->Stride(B->Lunge, B->LungeTime), B->LungeTime);
			Mech->AddHeat(B->Heat);
			const float Pitch = Do == EDHSwordMove::Slam || Do == EDHSwordMove::Finish || Do == EDHSwordMove::CutThree ? 0.82f : Do == EDHSwordMove::CutTwo ? 1.08f : 1.f;
			FDHStock::Play(this, TEXT("SW_DH_SwordSwing"), Mech->GetActorLocation(), 1.f, Pitch, 14000.f);
		}
		if (T >= B->From && Was <= B->To)
		{
			const int32 N = Cut.Num();
			Sweep();
			Stop = Cut.Num() > N ? 0.07f : Stop;
		}
		if ((Do == EDHSwordMove::Slam || Do == EDHSwordMove::CutThree) && !bLanded && T >= B->To - 0.03f)
		{
			Land();
		}
		const bool bCut = Do == EDHSwordMove::Rise || Do == EDHSwordMove::CutOne || Do == EDHSwordMove::CutTwo || Do == EDHSwordMove::CutThree;
		bQueue |= bPlayer ? bPress && T > 0.2f : bCut && Planned > 0;
		if (bPlayer && bCut && HeldFor > 0.24f && T < B->From - 0.10f)
		{
			// the key is held: this was the beginning of the great blow
			Go(EDHSwordMove::Raise, 0.2f);
		}
		else if (!bAble && T < B->From)
		{
			Go(EDHSwordMove::Ready, 0.3f);
		}
		else if (bQueue && bAble && T > B->To && Duel->Execute(-1.f))
		{
			// pressed again while the blow that opened him still swings out: that is the end of him, not the next cut
			bQueue = false;
		}
		else if (bQueue && T >= B->Next)
		{
			--Planned;
			Go(Do == EDHSwordMove::CutOne ? EDHSwordMove::CutTwo : Do == EDHSwordMove::CutTwo ? EDHSwordMove::CutThree : EDHSwordMove::CutOne, 0.12f);
			++Count;
		}
		else if (T >= 1.f)
		{
			Go(EDHSwordMove::Ready, 0.4f);
		}
	}
	else
	{
		switch (Do)
		{
		case EDHSwordMove::Rack:
			// with an enemy machine this close it does not wait to be told
			if (bAble && (bPress || bWard || (!bPlayer && bTrigger) || (Duel->IsNear() && Duel->Gap() < 1000.f && SinceSecond > 3.f && Mech->Weapons[1]->SinceShot() > 3.f)))
			{
				Go(EDHSwordMove::Draw, 0.f);
				bQueue = bPlayer && bPress && !bWard;								// the first press already is a blow
			}
			break;
		case EDHSwordMove::Draw:
			bQueue |= bPress && Seconds > 0.1f;
			if (T >= 1.f)
			{
				const bool bGoOn = bPlayer && bAble && (bQueue || HeldFor > 0.4f);
				Go(EDHSwordMove::Ready, 0.1f);
				if (bGoOn)
				{
					Strike();
				}
			}
			break;
		case EDHSwordMove::Ready:
			Idle = Duel->IsNear() ? 0.f : Idle + DeltaTime;
			if (!bAble)
			{
				break;
			}
			if (bPlayer && bPress && !Duel->IsGuarding())
			{
				Strike();
			}
			else if (!bPlayer && bTrigger && !Duel->IsGuarding())
			{
				Idle = 0.f;
				const AActor* Foe = Mech->GetLock();
				Choose(Foe ? FVector::Dist2D(Foe->GetActorLocation(), Mech->GetActorLocation()) - Foe->GetSimpleCollisionRadius() - Mech->GetSimpleCollisionRadius() : 9999.f, DeltaTime);
			}
			else if (bWard)
			{
				Go(EDHSwordMove::Guard, 0.16f);
			}
			else if (Idle > Patience)
			{
				PutAway();
			}
			break;
		case EDHSwordMove::Raise:
			At = 0.f;
			// let go to strike: the longer it was held, the harder
			Charge = FMath::Clamp(Seconds / FMath::Max(UDHMechDuel::Rules().ChargeTime, 0.2f), 0.f, 1.f);
			if (!bAble)
			{
				Go(EDHSwordMove::Ready, 0.3f);
			}
			else if (Seconds > (bPlayer && bTrigger ? UDHMechDuel::Rules().ChargeMost : bPlayer ? UDHMechDuel::Rules().ChargeLeast : Duel->Wish.bHeavy ? Duel->Wish.Hold : 0.8f))
			{
				Duel->Wish.bHeavy = false;
				if (Duel->Execute(Charge))
				{
					break;
				}
				// somebody who cannot answer is run through
				const bool bLast = Charge > UDHMechDuel::Rules().FinishCharge && Duel->GetFoe() && Duel->GetFoe()->Duel->IsOpen();
				if (bLast)
				{
					Duel->Finishing();
				}
				Go(bLast ? EDHSwordMove::Finish : EDHSwordMove::Slam, 0.06f);
			}
			break;
		case EDHSwordMove::Guard:
			Mech->Drain(WardCost * DeltaTime);
			if (Mech->GetEnergy() < 0.02f)
			{
				// nothing left to hold it with
				GuardRest = 1.5f;
			}
			if (!bWard || GuardRest > 0.f)
			{
				Go(EDHSwordMove::Ready, 0.24f);
			}
			break;
		case EDHSwordMove::Sheathe:
			if (T < 0.5f && bAble && (bPress || bWard))
			{
				Go(EDHSwordMove::Ready, 0.25f);
			}
			else if (T >= 1.f)
			{
				Go(EDHSwordMove::Rack, 0.f);
			}
			break;
		default:
			break;
		}
	}

	const float K = BlendFor > 0.f ? FMath::SmoothStep(0.f, 1.f, FMath::Min(Seconds / BlendFor, 1.f)) : 1.f;
	Shown = Sample(Do, T);
	if (K < 1.f)
	{
		Shown = FDHSwordPose::Mix(Before, Shown, K);
	}
	const float Warm = FMath::Clamp((Mech->GetHeat() - 25.f) / 75.f, 0.f, 1.f) * 0.7f;
	const float Want = Do == EDHSwordMove::Raise ? 0.25f + 0.75f * Charge : Do == EDHSwordMove::Slam || Do == EDHSwordMove::Finish || Do == EDHSwordMove::Execute ? (T < 0.65f ? 1.f : 0.5f)
		: IsStriking() ? FMath::Max(Warm, 0.3f) : IsDrawn() ? FMath::Max(Warm, 0.12f) : Warm * 0.6f;
	Glow = FMath::FInterpTo(Glow, Want, DeltaTime, Want > Glow ? 7.f : 1.8f);
	Ribbon(DeltaTime);
}

void UDHMechSword::Drop()
{
	if (Trail && Trail->GetNumSections() > 0)
	{
		Trail->ClearAllMeshSections();
	}
	Traces.Reset();
}

/** What the eye keeps of a blade that is too fast for it. */
void UDHMechSword::Ribbon(float DeltaTime)
{
	const FDHSwordBlow* B = DHBlowOf(Do);
	const float Life = 0.17f;
	const bool bLive = B ? T > B->From - 0.10f && T < B->To + 0.06f : false;
	float Two = 0.f, Three = 0.f;
	if (const TSharedPtr<FDHDuelBook>* Book = Do == EDHSwordMove::Execute ? FDHDuelData::Get().Books.Find(TEXT("Castellan")) : nullptr)
	{
		const FDHDuelMove* X = (*Book)->Find(TEXT("execute"));
		Two = X ? X->Kill : 0.f;
		Three = X ? X->Yank : 0.f;
	}
	const float Long = DHMoveOf(EDHSwordMove::Execute).Seconds;
	const bool bIn = Two > 0.f && T > Two - 0.16f / Long && T < Two + 0.02f / Long, bOut = Two > 0.f && T > Three && T < Three + 0.34f / Long;
	for (FTrace& X : Traces)
	{
		X.Age += DeltaTime;
	}
	Traces.RemoveAll([Life](const FTrace& X) { return X.Age > Life; });
	if (bLive || bIn || bOut)
	{
		// a thrust leaves a thin line behind its point, not a sheet over the one it goes into
		const FVector Root = Mech->PlaceOf(TEXT("edge_1")), Point = Mech->PlaceOf(TEXT("edge_2"));
		Traces.Add({B ? Root : FMath::Lerp(Root, Point, bOut ? 0.62 : 0.86), Point, 0.f});
	}
	if (!Trail)
	{
		return;
	}
	if (Traces.Num() < 2)
	{
		if (Trail->GetNumSections() > 0)
		{
			Trail->ClearAllMeshSections();
		}
		return;
	}
	const FVector O = Traces.Last().In;
	Trail->SetWorldLocation(O);
	TArray<FVector> V, Normals;
	TArray<int32> I;
	TArray<FVector2D> Uv;
	TArray<FLinearColor> Colours;
	TArray<FProcMeshTangent> Tangents;
	const int32 Sub = 6, Last = Traces.Num() - 1;
	// a fast blow crosses a quarter circle between two pictures: the points between are held out on the arc round the shoulders
	const FVector Pivot = Mech->GetActorLocation() + FVector(0, 0, 250.f);
	const auto OnArc = [&Pivot](const FVector& Between, const FVector& From, const FVector& To, float X)
	{
		return Pivot + (Between - Pivot).GetSafeNormal() * FMath::Lerp((From - Pivot).Size(), (To - Pivot).Size(), X);
	};
	for (int32 i = 0; i < Last; ++i)
	{
		const FTrace &A = Traces[FMath::Max(i - 1, 0)], &P = Traces[i], &N = Traces[i + 1], &D = Traces[FMath::Min(i + 2, Last)];
		for (int32 k = 0; k < Sub + (i == Last - 1 ? 1 : 0); ++k)
		{
			const float X = static_cast<float>(k) / Sub, Age = FMath::Lerp(P.Age, N.Age, X) / Life;
			const FVector In = FMath::CubicInterp(P.In, (N.In - A.In) * 0.5, N.In, (D.In - P.In) * 0.5, X), Out = FMath::CubicInterp(P.Out, (N.Out - A.Out) * 0.5, N.Out, (D.Out - P.Out) * 0.5, X);
			V.Add(OnArc(In, P.In, N.In, X) - O);
			V.Add(OnArc(Out, P.Out, N.Out, X) - O);
			Uv.Add(FVector2D(Age, 0.));
			Uv.Add(FVector2D(Age, 1.));
		}
	}
	for (int32 i = 0; i + 3 < V.Num(); i += 2)
	{
		I.Append({i, i + 1, i + 2, i + 2, i + 1, i + 3});
	}
	Trail->CreateMeshSection_LinearColor(0, V, I, Normals, Uv, Colours, Tangents, false);
	Trail->SetMaterial(0, TrailPaint);
	TrailPaint->SetScalarParameterValue(TEXT("Glow"), Glow);
}
