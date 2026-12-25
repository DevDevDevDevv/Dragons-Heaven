#include "DHCastellan.h"

#include "DHBlast.h"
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

static const FDHSwordMoveDef& DHMoveOf(EDHSwordMove M)
{
#define DH_MOVE(N, S) {N, UE_ARRAY_COUNT(N), S}
	static const FDHSwordMoveDef All[] = {DH_MOVE(DHSwordDraw, 0.85f), DH_MOVE(DHSwordDraw, 0.85f), DH_MOVE(DHSwordReady, 1.f), DH_MOVE(DHSwordCut1, 0.95f), DH_MOVE(DHSwordCut2, 0.9f),
		DH_MOVE(DHSwordCut3, 1.2f), DH_MOVE(DHSwordRaise, 0.9f), DH_MOVE(DHSwordSlam, 1.35f), DH_MOVE(DHSwordThrust, 0.85f), DH_MOVE(DHSwordGuard, 1.f), DH_MOVE(DHSwordSheathe, 1.1f)};
#undef DH_MOVE
	return All[static_cast<int32>(M)];
}

static const FDHSwordBlow* DHBlowOf(EDHSwordMove M)
{
	static const FDHSwordBlow One{0.42f, 0.66f, 560.f, 760.f, 68.f, 1500.f, 2300.f, 0.30f, 0.72f, 2.f};
	static const FDHSwordBlow Two{0.36f, 0.64f, 560.f, 780.f, 78.f, 1500.f, 2300.f, 0.30f, 0.72f, 2.f};
	static const FDHSwordBlow Three{0.44f, 0.58f, 900.f, 800.f, 44.f, 2300.f, 2900.f, 0.34f, 0.84f, 4.f};
	static const FDHSwordBlow Slam{0.17f, 0.32f, 1500.f, 820.f, 40.f, 3200.f, 3000.f, 0.30f, 0.86f, 11.f};
	static const FDHSwordBlow Thrust{0.28f, 0.60f, 980.f, 980.f, 26.f, 2600.f, 6200.f, 0.38f, 0.74f, 4.f};
	switch (M)
	{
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
	const FDHSwordMoveDef& M = DHMoveOf(Move);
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
	return Do == EDHSwordMove::Raise || DHBlowOf(Do) != nullptr;
}

FVector UDHMechSword::Front() const
{
	return (Mech->AimPoint - Mech->GetActorLocation()).GetSafeNormal2D(UE_SMALL_NUMBER, Mech->GetActorForwardVector());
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
		Damage = B->Damage * (Edge) * (Move == EDHSwordMove::Slam ? 0.8f + 0.45f * Charge : 1.f);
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

void UDHMechSword::Strike()
{
	const bool bFast = Mech->IsBoosting() || Mech->GetVelocity().Size2D() > Mech->MarchSpeed * 1.5f;
	Go(bFast ? EDHSwordMove::Thrust : EDHSwordMove::CutOne, 0.12f);
	++Count;
}

void UDHMechSword::Choose(float Gap, float DeltaTime)
{
	if (Gap < 520.f)
	{
		Go(FMath::FRand() < 0.26f ? EDHSwordMove::Raise : EDHSwordMove::CutOne, 0.12f);
		Planned = FMath::RandRange(0, 2);
		++Count;
	}
	else if (Gap < 1300.f && FMath::FRand() < DeltaTime * 1.8f)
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
	const bool bWard = Mech->Order.bGuard && bAble && GuardRest <= 0.f;
	const float Was = T;
	// steel in steel holds for a moment
	const float Step = DeltaTime * (Stop > 0.f ? 0.12f : 1.f);
	Seconds += Step;
	T = FMath::Min(T + Step / DHMoveOf(Do).Seconds, 1.f);

	if (const FDHSwordBlow* B = DHBlowOf(Do))
	{
		At = T;
		if (!bThrown && T > FMath::Max(B->From - 0.16f, 0.f))
		{
			bThrown = true;
			Mech->Lunge(Front(), B->Lunge, B->LungeTime);
			Mech->AddHeat(B->Heat);
			const float Pitch = Do == EDHSwordMove::Slam || Do == EDHSwordMove::CutThree ? 0.82f : Do == EDHSwordMove::CutTwo ? 1.08f : 1.f;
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
		const bool bCut = Do == EDHSwordMove::CutOne || Do == EDHSwordMove::CutTwo || Do == EDHSwordMove::CutThree;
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
			if (bAble && (bPress || bWard || (!bPlayer && bTrigger)))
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
			Idle += DeltaTime;
			if (!bAble)
			{
				break;
			}
			if (bPlayer && bPress)
			{
				Strike();
			}
			else if (!bPlayer && bTrigger)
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
			Charge = FMath::Clamp(Seconds / 1.2f, 0.f, 1.f);
			if (!bAble)
			{
				Go(EDHSwordMove::Ready, 0.3f);
			}
			else if (Seconds > (bPlayer && bTrigger ? 1.4f : bPlayer ? 0.42f : 0.8f))
			{
				Go(EDHSwordMove::Slam, 0.06f);
			}
			break;
		case EDHSwordMove::Guard:
			Mech->Drain(WardCost * DeltaTime);
			if (Mech->GetEnergy() < 0.02f)
			{
				// nothing left to hold it with
				GuardRest = 1.5f;
			}
			if (bPress && bPlayer && bAble)
			{
				Strike();
			}
			else if (!bWard || GuardRest > 0.f)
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
	const float Want = Do == EDHSwordMove::Raise ? 0.25f + 0.75f * Charge : Do == EDHSwordMove::Slam ? (T < 0.65f ? 1.f : 0.5f)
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
	const bool bLive = B && T > B->From - 0.10f && T < B->To + 0.06f;
	for (FTrace& X : Traces)
	{
		X.Age += DeltaTime;
	}
	Traces.RemoveAll([Life](const FTrace& X) { return X.Age > Life; });
	if (bLive)
	{
		Traces.Add({Mech->PlaceOf(TEXT("edge_1")), Mech->PlaceOf(TEXT("edge_2")), 0.f});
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
