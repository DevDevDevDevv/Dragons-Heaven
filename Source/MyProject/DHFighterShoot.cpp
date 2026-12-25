// A shootout, for anyone on foot who is not the player. He gets behind the nearest thing that stops a bullet: low, he ducks behind it and
// rises to shoot over it; high, he stands with his back to it at its end and steps out past the corner. One burst, and back again: he loads
// there, waits a moment, and looks out anew. Whoever is out of his sight he does not run after: he keeps his sights on the place where he
// saw them last, and only when that has gone on for long does one of them go and look. The poses are those of the player's own cover.

#include "DHFighterBrain.h"

#include "Animation/AnimSequence.h"
#include "CollisionShape.h"
#include "DHBlast.h"
#include "DHArmsComponent.h"
#include "DHCombatComponent.h"
#include "DHCombatDirector.h"
#include "DHFightComponent.h"
#include "DHFighter.h"
#include "DHGunComponent.h"
#include "DHImpact.h"
#include "DHMech.h"
#include "DHMomentum.h"
#include "DHVitalsComponent.h"
#include "DHWeaponData.h"
#include "DHSound.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/IConsoleManager.h"

namespace DHShootout
{
	/** Heights above the ground, cm: his eyes when he stands, his knees, and what is over the head of somebody who ducks. */
	constexpr float Eye = 149.f, Knee = 60.f, Over = 150.f;
	/** Lower than this hides nobody; up to Low he ducks behind it and shoots over it. */
	constexpr float Least = 80.f, Low = 126.f;
	/** How far from the wall he stands, how far along it he looks for an end, and how far off he looks for walls at all. */
	constexpr float Off = 43.f, Ends = 225.f, Far = 750.f;
	/** The heights the clips were drawn for: see av_cover.py. */
	constexpr float DrawnLow = 105.f;
	/** Places tried in one search, one a frame; a place this good is taken at once, one worse than the other not at all. */
	constexpr int32 Tries = 14;
	constexpr float Good = 45.f, Worst = 330.f;
	/** The careful shot: seconds from the first glint to the shot, and how long before it his aim stands still. */
	constexpr float Careful = 1.35f, Still = 0.3f;

	FVector Up(float Z) { return FVector(0, 0, Z); }

	/** What share of the shots at the player find her, against the ones below. 0: as it once was, by degrees alone. */
	TAutoConsoleVariable<float> Aimed(TEXT("dh.EnemyAim"), 1.f, TEXT("How often people hit the player with a gun: 1 as meant, 0.5 half as often, 0 by the old way."));

	/** How far round the middle of a body shots have to fall, cm, for this share of them to hit it. Worked out for a body as thin as a shot takes it. */
	float WideFor(float Share)
	{
		static const FVector2f T[] = {{0.10f, 340.f}, {0.14f, 260.f}, {0.18f, 200.f}, {0.22f, 160.f}, {0.28f, 130.f}, {0.36f, 100.f}, {0.44f, 80.f}, {0.53f, 60.f}, {0.60f, 50.f}, {0.80f, 30.f}, {1.f, 17.f}};
		for (int32 i = 1; i < UE_ARRAY_COUNT(T); ++i)
		{
			if (Share < T[i].X)
			{
				return FMath::GetMappedRangeValueClamped(FVector2f(T[i - 1].X, T[i].X), FVector2f(T[i - 1].Y, T[i].Y), Share);
			}
		}
		return 17.f;
	}
}

// ---------------------------------------------------------------------------------------------- finding something to get behind
bool UDHFighterBrain::Probe(const ADHFighter* Me, const AActor* E, const FVector& Foe, const FVector& P, FDHShelter& Out) const
{
	using namespace DHShootout;
	const UWorld* W = Me->GetWorld();
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHShelter), false, Me);
	Q.AddIgnoredActor(E);
	FHitResult H;
	const auto Line = [&](const FVector& A, const FVector& B) { return W->LineTraceSingleByChannel(H, A, B, ECC_Visibility, Q); };
	const FVector Dir = (Foe - P).GetSafeNormal2D();
	if (Dir.IsZero() || !Line(P + Up(Knee), P + Dir * 330.f + Up(Knee)) || H.bStartPenetrating || FMath::Abs(H.ImpactNormal.Z) > 0.4f || Cast<APawn>(H.GetActor()))
	{
		return false;
	}
	const FVector N = FVector(H.ImpactNormal.X, H.ImpactNormal.Y, 0.).GetSafeNormal(), R(N.Y, -N.X, 0.);
	if ((N | Dir) > -0.5)
	{
		return false;
	}
	const FVector Face(H.ImpactPoint.X, H.ImpactPoint.Y, P.Z);
	FVector G, GN;
	const auto Floor = [&](FVector& At) 
	{
		if (!FDHStock::Ground(W, At, G, GN, 90.f, 160.f) || GN.Z < 0.8f || FMath::Abs(G.Z - P.Z) > 45.f)
		{
			return false;
		}
		At.Z = G.Z;
		return true;
	};
	FVector Foot = Face + N * Off;
	if (!Floor(Foot))
	{
		return false;
	}
	float Top = 0.f;
	if (Line(Foot + Up(Over), Foot - N * (Off + 30.f) + Up(Over)))
	{
		Top = 200.f;
	}
	else
	{
		for (const float In : {5.f, 16.f})
		{
			if (Line(Face - N * In + Up(Over), Face - N * In + Up(30.f)) && !H.bStartPenetrating)
			{
				Top = FMath::Max(Top, static_cast<float>(H.ImpactPoint.Z - Foot.Z));
			}
		}
	}
	if (Top < Least)
	{
		return false;
	}
	Out.bLow = Top <= Low;
	Out.Top = Top;
	Out.Normal = N;
	if (Out.bLow)
	{
		if (Line(Foot + Up(Eye), Foe))
		{
			return false;
		}
		Out.At = Out.Out = Foot;
		Out.Side = FMath::FRand() < 0.5f ? 1.f : -1.f;
	}
	else
	{
		// its ends: felt in long steps, and the last one halved twice
		float Nearest = Ends + 1.f;
		for (const float S : {1.f, -1.f})
		{
			const FVector T = R * S;
			// the gun is in the right hand: to the left he has to come out further
			const float Beyond = S > 0.f ? 30.f : 46.f;
			const float Room = Line(Foot + Up(Knee), Foot + T * (Ends + 80.f) + Up(Knee)) ? H.Distance : Ends + 80.f;
			const auto Open = [&](float D) { return !Line(Foot + T * D + Up(Over), Foot + T * D - N * (Off + 45.f) + Up(Over)); };
			float End = 0.f;
			for (float D = 45.f; D <= FMath::Min(Ends, Room - Beyond - 34.f) && End <= 0.f; D += 45.f)
			{
				End = Open(D) ? D : 0.f;
			}
			if (End <= 0.f || End >= Nearest)
			{
				continue;
			}
			End = Open(End - 22.f) ? End - 22.f : End;
			End = Open(End - 11.f) ? End - 11.f : End;
			FVector Step = Foot + T * (End + Beyond), Home = Foot + T * (End - 32.f);
			if (!Floor(Step) || Line(Step + Up(Eye), Foe) || !Floor(Home))
			{
				continue;
			}
			Nearest = End;
			Out.At = Home;
			Out.Out = Step;
			Out.Side = S;
		}
		if (Nearest > Ends)
		{
			return false;
		}
	}
	// it must really hide him, and there must be room for him
	const float Half = Me->GetSimpleCollisionHalfHeight();
	if (!Line(Out.At + Up(Out.bLow ? 62.f : 120.f), Foe)
		|| W->OverlapAnyTestByObjectType(Out.At + Up(Half + 6.f), FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeCapsule(26.f, Half - 6.f), Q))
	{
		return false;
	}
	const FVector At = Me->GetActorLocation();
	const float Away = FVector::Dist2D(Out.At, Foe), Mid = (Shooting.Near + Shooting.Far) * 0.5f;
	Out.Cost = FMath::Abs(Away - Mid) * 0.03f + FMath::Max(Shooting.Near * 0.7f - Away, 0.f) * 0.6f + FMath::Max(Away - Shooting.Far, 0.f) * 0.25f + FVector::Dist2D(Out.At, At) * 0.13f;
	// nobody runs right at the enemy to get there
	Out.Cost += FMath::Max((Out.At - At).GetSafeNormal2D() | Dir, 0.) * FVector::Dist2D(Out.At, At) * 0.12f * (FVector::Dist2D(At, Foe) > Shooting.Far ? 0.f : 1.f);
	if (Line(At, Out.At + Up(Half)))
	{
		Out.Cost += Guide ? 60.f : 260.f;
	}
	if (Shelter.bIs && FVector::DistSquared2D(Shelter.At, Out.At) < FMath::Square(170.f))
	{
		Out.Cost += 260.f;		// he wants another one
	}
	for (TActorIterator<ADHFighter> It(W); It; ++It)
	{
		if (*It == Me || *It == E || !It->Vitals->IsAlive() || It->IsHidden())
		{
			continue;
		}
		const bool bTaken = FVector::DistSquared(It->GetActorLocation(), Out.At + Up(Half)) < FMath::Square(150.f)
			|| (It->Brain->Tactic != ETactic::Open && FVector::DistSquared(It->Brain->Shelter.At, Out.At) < FMath::Square(150.f));
		Out.Cost += bTaken ? 400.f : 0.f;
	}
	Out.bIs = true;
	return true;
}

/** One more place is looked at. True when the search has ended. */
bool UDHFighterBrain::Seek(const ADHFighter* Me, const AActor* E, const FVector& Foe)
{
	using namespace DHShootout;
	const FVector At = Me->GetActorLocation(), Dir = (Foe - At).GetSafeNormal2D();
	const float Feet = Me->GetSimpleCollisionHalfHeight(), Gap = FVector::Dist2D(At, Foe);
	FVector P = At;
	if (Tried > 0)
	{
		// round about; too far off, more often ahead, and too near, behind him
		const float Lean = Gap > Shooting.Far ? 1.1f : Gap < Shooting.Near ? -0.9f : 0.f;
		if (Flank != 0.f && Tried % 4 != 3)
		{
			// sent round her: as far off as he is now, but to her side
			P = Foe - (Dir * FMath::Clamp(Gap * FMath::FRandRange(0.8f, 1.05f), Shooting.Near, Shooting.Far)).RotateAngleAxis(Flank * FMath::FRandRange(30.f, 80.f), FVector::UpVector);
			P.Z = At.Z;
		}
		else
		{
			P += (FRotator(0, (Tried * 137.5f) + FMath::FRandRange(-30.f, 30.f), 0).Vector() + Dir * Lean).GetSafeNormal2D() * FMath::Lerp(120.f, Far, static_cast<float>(Tried) / Tries);
		}
	}
	FVector G, N;
	FDHShelter One;
	if (FDHStock::Ground(Me->GetWorld(), P, G, N, 60.f, 320.f) && N.Z > 0.8f && FMath::Abs(G.Z - (At.Z - Feet)) < 130.f && Probe(Me, E, Foe, G, One) && One.Cost < Found.Cost)
	{
		Found = One;
	}
	return ++Tried >= Tries || Found.Cost < Good;
}

void UDHFighterBrain::BeginSeek()
{
	bSeeking = true;
	Tried = 0;
	Found = FDHShelter();
	Found.Cost = DHShootout::Worst;
}

void UDHFighterBrain::Drop()
{
	Tactic = ETactic::Open;
	Shelter.bIs = false;
	bSeeking = false;
	bMoving = false;
	CeaseFire(0.4f);
	NextSeek = FMath::FRandRange(0.f, 0.3f);
}

int32 UDHFighterBrain::Mates(const ADHFighter* Me, TFunctionRef<bool(const UDHFighterBrain&)> Which) const
{
	int32 N = 0;
	for (TActorIterator<ADHFighter> It(Me->GetWorld()); It; ++It)
	{
		N += *It != Me && It->Brain && It->Vitals->IsAlive() && !It->IsHidden() && It->Vitals->Team == Me->Vitals->Team && It->Brain->Quarry == Quarry && Which(*It->Brain) ? 1 : 0;
	}
	return N;
}

/** Nothing to get behind: a place to shoot from in the open. */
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
		Cost += I == 0 && Me->Gun && Me->Gun->IsReloading() ? 90.f : 0.f;		// staying put is no answer while he loads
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

// ---------------------------------------------------------------------------------------------- what it looks like
void UDHFighterBrain::Show(const TCHAR* Name, float DeltaTime)
{
	const FName Key(*FString::Printf(TEXT("%s_%s"), Name, Shelter.Side > 0.f ? TEXT("L") : TEXT("R")));
	const auto Clip = [this](FName K) -> UAnimSequence*
	{
		TObjectPtr<UAnimSequence>* Known = Tucks.Find(K);
		if (!Known)
		{
			const FString File = FString::Printf(TEXT("A_Avocet_Cover_%s"), *K.ToString());
			Known = &Tucks.Add(K, LoadObject<UAnimSequence>(nullptr, *FString::Printf(TEXT("/Game/DragonsHeaven/Characters/Avocet/Animations/%s.%s"), *File, *File)));
		}
		return *Known;
	};
	const UAnimSequence* Want = Clip(Key);
	Pose.Gun = Clip(TEXT("Gun"));
	if (!Want)
	{
		return;
	}
	Tuck = 1.f;
	Pose.High = FMath::FInterpTo(Pose.High, Shelter.bLow ? 0.f : 1.f, DeltaTime, 8.f);
	Pose.Hips = FMath::FInterpTo(Pose.Hips, Shelter.bLow ? FMath::Clamp(Shelter.Top - DHShootout::DrawnLow, -14.f, 20.f) : 0.f, DeltaTime, 8.f);
	int32 Mine = INDEX_NONE, Least = 0;
	for (int32 i = 0; i < 4; ++i)
	{
		Mine = Pose.Layer[i].Clip == Want ? i : Mine;
		Least = Pose.Layer[i].Weight < Pose.Layer[Least].Weight ? i : Least;
	}
	if (Mine == INDEX_NONE)
	{
		Mine = Least;
		Pose.Layer[Mine] = {Want, 0.f, Pose.Weight < 0.02f ? 1.f : 0.f};
	}
	for (int32 i = 0; i < 4; ++i)
	{
		FDHCoverPose::FLayer& L = Pose.Layer[i];
		L.Weight = Pose.Weight < 0.02f ? (i == Mine ? 1.f : 0.f) : FMath::FInterpConstantTo(L.Weight, i == Mine ? 1.f : 0.f, DeltaTime, 5.f);
		if (L.Clip)
		{
			L.Time = FMath::Fmod(L.Time + DeltaTime, L.Clip->GetPlayLength());
		}
	}
}

/** Along the wall, towards the end he comes out at; always round by the open side. */
void UDHFighterBrain::Along(ADHFighter* Me, float DeltaTime) const
{
	const float Out = Shelter.Normal.Rotation().Yaw, Want = FMath::FindDeltaAngleDegrees(Out, static_cast<float>((FVector(Shelter.Normal.Y, -Shelter.Normal.X, 0.) * Shelter.Side).Rotation().Yaw));
	const float Now = FMath::FindDeltaAngleDegrees(Out, static_cast<float>(Me->GetActorRotation().Yaw));
	Me->SetActorRotation(FRotator(0, Out + FMath::FInterpConstantTo(Now, Want, DeltaTime, FMath::Clamp(FMath::Abs(Want - Now) * 9.f, 60.f, 560.f)), 0));
}

/** The last steps to a place right at a wall, which the way round things would lead him away from. True when he is there. */
bool UDHFighterBrain::StepTo(ADHFighter* Me, const FVector& Feet, float Speed, float Near, float DeltaTime)
{
	const FVector Way = Feet - Me->GetActorLocation();
	const float D = Way.Size2D();
	if (D < Near)
	{
		Go(Me, FVector::ZeroVector, Speed, DeltaTime);
		return true;
	}
	Go(Me, Way.GetSafeNormal2D() * FMath::Clamp(D / 40.f, 0.35f, 1.f), Speed, DeltaTime, true);
	return false;
}

// ---------------------------------------------------------------------------------------------- without a weapon
bool UDHFighterBrain::Aside(APawn* From, float DeltaTime)
{
	ADHFighter* Me = Cast<ADHFighter>(GetOwner());
	if (!Me || !From)
	{
		return false;
	}
	const FVector At = Me->GetActorLocation(), To = At - From->GetActorLocation(), Way = From->GetLastMovementInputVector().GetSafeNormal2D();
	const float Gap = To.Size2D();
	const bool bNear = Gap < 140.f && FMath::Abs(To.Z) < 120.f;
	if (Past.IsValid() && (Gap > 95.f || Past != From))
	{
		Me->MoveIgnoreActorRemove(Past.Get());
		Past->MoveIgnoreActorRemove(Me);
		Past = nullptr;
	}
	if (!bNear || !Me->Combat->CanMove() || (Way | To.GetSafeNormal2D()) < 0.5f)
	{
		return false;
	}
	// to the side he is on already, if there is room for him
	const FVector Right(-Way.Y, Way.X, 0.f);
	const float Lean = (To | Right) >= 0.f ? 1.f : -1.f;
	for (const float S : {Lean, -Lean})
	{
		if (!Me->GetWorld()->SweepTestByObjectType(At, At + Right * S * 75.f, FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(28.f), FCollisionQueryParams(SCENE_QUERY_STAT(DHAside), false, Me)))
		{
			Go(Me, Right * S, 330.f, DeltaTime);
			return true;
		}
	}
	// a wall on either hand: she pushes past him
	if (!Past.IsValid())
	{
		Past = From;
		Me->MoveIgnoreActorAdd(From);
		From->MoveIgnoreActorAdd(Me);
	}
	return true;
}

void UDHFighterBrain::Cower(AActor* From, const FVector& Foe, float DeltaTime)
{
	using namespace DHShootout;
	ADHFighter* Me = Cast<ADHFighter>(GetOwner());
	if (!Me || !From || !Me->Combat->CanMove())
	{
		return;
	}
	Clock += DeltaTime;
	InTactic += DeltaTime;
	NextSeek -= DeltaTime;
	const auto Turn = [this](ETactic To)
	{
		Tactic = To;
		InTactic = 0.f;
	};
	if (bSeeking && Seek(Me, From, Foe))
	{
		bSeeking = false;
		NextSeek = FMath::FRandRange(3.f, 5.f);
		if (Found.bIs)
		{
			Shelter = Found;
			Travel = 0.f;
			Turn(ETactic::Go);
		}
	}
	if (Tactic == ETactic::Go)
	{
		const float D = FVector::Dist2D(Me->GetActorLocation(), Shelter.At);
		Travel += DeltaTime;
		const bool bArrived = D < 200.f ? StepTo(Me, Shelter.At, D < 90.f ? 260.f : 440.f, 24.f, DeltaTime) : (Go(Me, Toward(Me, Shelter.At + Up(Me->GetSimpleCollisionHalfHeight())), 440.f, DeltaTime), false);
		if (bArrived || (D < 45.f && InTactic > 1.f))
		{
			Turn(ETactic::In);
			Flanked = 0;
		}
		else if (Travel > 6.f)
		{
			Drop();
			InTactic = 0.f;
			NextSeek = 1.5f;
		}
	}
	else if (Tactic != ETactic::Open)
	{
		StepTo(Me, Shelter.At, 130.f, 16.f, DeltaTime);
		Along(Me, DeltaTime);
		Show(Shelter.bLow ? TEXT("Low") : TEXT("High"), DeltaTime);
		if ((SinceFlank += DeltaTime) > 0.5f)
		{
			SinceFlank = 0.f;
			FCollisionQueryParams Q(SCENE_QUERY_STAT(DHShelterHolds), false, Me);
			Q.AddIgnoredActor(From);
			Flanked = Me->GetWorld()->LineTraceTestByChannel(Shelter.At + Up(Shelter.bLow ? 62.f : 120.f), ADHMech::MiddleOf(From), ECC_Visibility, Q) ? 0 : Flanked + 1;
			if (Flanked > 1 && NextSeek <= 0.f)
			{
				Drop();
				InTactic = 0.f;
				NextSeek = 0.f;
			}
		}
	}
	else
	{
		if (!bSeeking && NextSeek <= 0.f)
		{
			BeginSeek();
		}
		Go(Me, FVector::ZeroVector, 200.f, DeltaTime);
		if (InTactic > 0.7f)
		{
			// nothing to get behind: he makes himself small where he is
			Shelter.bLow = true;
			Shelter.Top = DrawnLow;
			Shelter.Side = 1.f;
			Show(TEXT("Low"), DeltaTime);
		}
	}
}

// ---------------------------------------------------------------------------------------------- the shootout itself
/** A burst, shot after shot. False once it is over. */
bool UDHFighterBrain::Burst(ADHFighter* Me, bool bFree)
{
	UDHGunComponent* G = Me->Gun;
	if (G->GetLoaded() < LastLoaded)
	{
		--ShotsLeft;
		++Fired;
	}
	LastLoaded = G->GetLoaded();
	if (const UDHCombatDirector* D = UDHCombatDirector::Get(Me); D && ShotsLeft > 0 && bFree && Quarry.IsValid() && D->IsBlowDue(Quarry.Get()))
	{
		return true;		// one of his own is at her with a blow: he holds his fire for as long as that takes
	}
	if (ShotsLeft > 0 && bFree && LastLoaded > 0 && !G->IsReloading())
	{
		G->Trigger();
		return true;
	}
	Pause = Shooting.Rest * FMath::FRandRange(0.7f, 1.5f);
	CeaseFire(Pause * 0.6f);
	return false;
}

void UDHFighterBrain::CeaseFire(float Rest)
{
	ADHFighter* Me = Cast<ADHFighter>(GetOwner());
	if (bCareful)
	{
		FDHImpact::AimOff(Me);
	}
	bFiring = bCareful = false;
	ShotsLeft = 0;
	AimAt = FVector::ZeroVector;
	if (bGunTurn)
	{
		bGunTurn = false;
		if (UDHCombatDirector* D = UDHCombatDirector::Get(Me))
		{
			D->Release(Me, Rest);
		}
	}
}

bool UDHFighterBrain::Open(ADHFighter* Me, AActor* E, bool bMayPin)
{
	UDHCombatDirector* D = UDHCombatDirector::Get(Me);
	const UDHGunComponent* G = Me->Gun;
	const UDHWeaponData* W = G->GetGun();
	if (!D || !W)
	{
		return false;
	}
	const bool bPerson = UDHVitalsComponent::Of(E) != nullptr;
	Fired = 0;
	LastLoaded = G->GetLoaded();
	if (bSees && Role == EDHRole::Marksman && bPerson)
	{
		if (!D->Ask(Me, E, EDHClaim::Precise, DHShootout::Careful, 0.1f))
		{
			return false;
		}
		bGunTurn = bCareful = true;
		bBeside = bFiring = false;
		AimLeft = DHShootout::Careful;
		LostAim = 0.f;
		bRolled = false;
		return true;
	}
	if (bSees && bPerson && W->Pellets > 1 && !UDHCombatDirector::IsSeen(Me, E) && OnTarget < Shooting.Aim + 2.2f)
	{
		return false;		// a whole load of shot in the back leaves her no answer: he waits until she could see him, though not for ever
	}
	const bool bWants = bSees && !(Role == EDHRole::Gunner && FMath::FRand() < 0.5f) && !(KeepDown > 0.f && FMath::FRand() < 0.6f);
	const int32 Shots = FMath::Max(1, FMath::RoundToInt(Shooting.Burst * FMath::FRandRange(0.7f, 1.3f)));
	if (bWants && D->Ask(Me, E, EDHClaim::Burst, 0.1f, Shots * 0.12f))
	{
		bBeside = false;
		ShotsLeft = Shots;
	}
	else if (bMayPin && bClear && Shooting.Burst > 1 && D->Ask(Me, E, EDHClaim::Pin, 0.1f, 1.f))
	{
		// not his turn to aim at her: he fires past her, to one side and a little high, so that she stays where she is
		bBeside = true;
		ShotsLeft = FMath::RoundToInt(Shots * (Role == EDHRole::Gunner ? 2.2f : 1.f));
		Miss = FVector(0, (FMath::FRand() < 0.5f ? 1.f : -1.f) * FMath::FRandRange(95.f, 150.f), FMath::FRandRange(0.f, 55.f));
	}
	else
	{
		return false;
	}
	bGunTurn = bFiring = true;
	return true;
}

void UDHFighterBrain::Careful(ADHFighter* Me, AActor* E, float DeltaTime)
{
	const UDHCombatDirector* D = UDHCombatDirector::Get(Me);
	LostAim = bSees ? 0.f : LostAim + DeltaTime;
	if (!D || !D->Holds(Me) || LostAim > 0.35f)
	{
		Pause = Shooting.Rest * 0.5f;
		CeaseFire(0.5f);
		return;
	}
	AimLeft -= DeltaTime;
	FDHImpact::Aimed(Me, E, FMath::Max(AimLeft, 0.f));
	const UDHCombatComponent* Hers = E->FindComponentByClass<UDHCombatComponent>();
	bRolled |= AimLeft < 0.45f && Hers && Hers->GetState() == EDHCombatState::Dodge;
	if (AimLeft > DHShootout::Still)
	{
		// where she will be if she goes on as she does
		const UDHWeaponData* W = Me->Gun->GetGun();
		const FVector Mid = ADHMech::MiddleOf(E);
		const float Flight = W ? FVector::Dist(Mid, Me->GetActorLocation()) / FMath::Max(W->ShotSpeed, 1000.f) : 0.f;
		AimAt = Mid + (E->GetVelocity() - Me->GetVelocity()) * (DHShootout::Still + Flight);
	}
	else
	{
		AimAt += Me->GetVelocity() * DeltaTime;
	}
	if (AimLeft <= 0.f && (D->IsFair(Me, E) || AimLeft < -0.5f))
	{
		if (!D->IsFair(Me, E))
		{
			// never the right moment: he takes the gun down
			Pause = Shooting.Rest * 0.4f;
			CeaseFire(0.4f);
			return;
		}
		FDHImpact::AimOff(Me);
		Verdict = 0.5f;
		bCareful = false;
		bFiring = true;
		bBeside = false;
		ShotsLeft = 1;
		LastLoaded = Me->Gun->GetLoaded();
	}
}

void UDHFighterBrain::HoldOff(ADHFighter* Me, AActor* E, const FVector& Dir, float Gap, float DeltaTime)
{
	UDHCombatDirector* D = UDHCombatDirector::Get(Me);
	UDHGunComponent* G = Me->Gun;
	const FVector At = Me->GetActorLocation();
	if (bKicked)
	{
		bKicked = false;
		if (D)
		{
			D->Release(Me, 1.f);
		}
	}
	if (Tactic != ETactic::Open)
	{
		Drop();
	}
	bMoving = bSeeking = false;
	const bool bLoading = G->IsReloading() || G->GetLoaded() <= 0;
	if (!bFiring && !bCareful && D && Gap < 170.f && NextAttack <= 0.f && Me->Combat->CanAct() && D->Ask(Me, E, EDHClaim::Blow, 0.35f, 0.2f) && D->MayStrike(Me, E, 0.35f))
	{
		G->SetAim(false);
		Me->Fight->SetTarget(E);
		NextAttack = Patience * FMath::FRandRange(1.1f, 1.9f);
		// with room behind him he shoves her off or kicks her away, and can shoot again; with his back to something he uses the gun itself.
		// The names are those of the moves with a gun in the hand (Pistol_...)
		const bool bRoom = !Me->GetWorld()->SweepTestByObjectType(At, At - Dir * 230.f, FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(28.f), FCollisionQueryParams(SCENE_QUERY_STAT(DHHoldOff), false, Me));
		const float Luck = FMath::FRand();
		const FName Move = bRoom ? (Luck < 0.6f ? TEXT("Shove") : Luck < 0.8f ? TEXT("Kick") : TEXT("Butt")) : (Luck < 0.55f ? TEXT("Butt") : TEXT("Muzzle"));
		bKicked = Me->Fight->Attack(Move, E) || Me->Fight->Attack(TEXT("Heavy_Fwd"), E);
		if (!bKicked)
		{
			D->Release(Me, 0.5f);
		}
		return;
	}
	G->SetAim(!bLoading);
	OnTarget = bSees && !bLoading ? OnTarget + DeltaTime : 0.f;
	// he gives ground, but not for ever and not faster than she can follow: a few steps back, then he stands to her. Her blow finds him where he is
	const FVector Round = Dir.RotateAngleAxis(90.f * Side, FVector::UpVector);
	const bool bBack = FMath::Fmod(Clock + Me->GetUniqueID() * 0.37f, 3.2f) < 1.3f;
	Go(Me, bSeenBlow ? FVector::ZeroVector : bBack ? (-Dir + Round * 0.45f).GetSafeNormal2D() : Round, bFiring ? 130.f : bBack ? 200.f : 110.f, DeltaTime);
	if (bCareful || bLoading)
	{
		CeaseFire(0.3f);
	}
	else if (bFiring)
	{
		Burst(Me, bSees);
	}
	else if (Pause <= 0.f && OnTarget > Shooting.Aim && D && D->Ask(Me, E, EDHClaim::Burst, 0.1f, 0.4f))
	{
		Fired = 0;
		LastLoaded = G->GetLoaded();
		bBeside = false;
		bGunTurn = bFiring = true;
		ShotsLeft = FMath::Max(1, Shooting.Burst / 2);
	}
}

/** How many degrees he is off. Against the player it follows from how often he may hit her: near and standing still about one shot in three, far off and
	running hardly any, his first shots seldom, and not again at once after somebody has hit her. By is what it would be against anybody else. */
float UDHFighterBrain::Unsteady(const ADHFighter* Me, const AActor* E, bool bKnown, float By) const
{
	const APawn* She = Cast<APawn>(E);
	const float Set = DHShootout::Aimed.GetValueOnGameThread();
	if (!She || !She->IsPlayerControlled() || Set <= 0.f)
	{
		return By;
	}
	const UDHVitalsComponent* V = UDHVitalsComponent::Of(E);
	if (bBeside && bFiring)
	{
		return FMath::RadiansToDegrees(FMath::Atan(45.f / FMath::Max(static_cast<float>(FVector::Dist(E->GetActorLocation(), Me->GetActorLocation())), 100.f)));
	}
	if (Role == EDHRole::Marksman && V && bKnown && !AimAt.IsZero() && (bCareful || bFiring))
	{
		return 0.12f;		// he has taken his time: only moving out of the way helps
	}
	if (!V || !bKnown)
	{
		return By * 1.7f;		// she sits in a machine, or he only fires at where she was
	}
	const FVector To = ADHMech::MiddleOf(E) - Me->GetActorLocation();
	const float Away = FMath::Max(static_cast<float>(To.Size()), 100.f);
	static const FVector2f Range[] = {{300.f, 0.62f}, {800.f, 0.46f}, {1500.f, 0.34f}, {2500.f, 0.24f}, {4000.f, 0.16f}, {7000.f, 0.09f}};
	float Share = Range[UE_ARRAY_COUNT(Range) - 1].Y;
	for (int32 i = 1; i < UE_ARRAY_COUNT(Range); ++i)
	{
		if (Away < Range[i].X)
		{
			Share = FMath::GetMappedRangeValueClamped(FVector2f(Range[i - 1].X, Range[i].X), FVector2f(Range[i - 1].Y, Range[i].Y), Away);
			break;
		}
	}
	// who is known for a steady hand keeps some of it
	Share *= FMath::Clamp(FMath::Sqrt(1.5f / FMath::Max(Shooting.Wander, 0.1f)), 0.75f, 1.35f);
	const float Across = FVector::VectorPlaneProject(E->GetVelocity() - Me->GetVelocity(), To.GetSafeNormal()).Size();
	Share *= FMath::GetMappedRangeValueClamped(FVector2f(110.f, 330.f), FVector2f(1.f, 0.4f), Across);
	// and so does walking himself: on foot his speed is his own, the ship that carries him is not in it
	Share *= FMath::GetMappedRangeValueClamped(FVector2f(60.f, 260.f), FVector2f(1.f, 0.6f), Me->GetCharacterMovement()->IsMovingOnGround() ? static_cast<float>(Me->GetVelocity().Size2D()) : 260.f);
	Share *= FMath::GetMappedRangeValueClamped(FVector2f(0.4f, 2.6f), FVector2f(0.5f, 1.f), OnTarget);
	Share *= FMath::GetMappedRangeValueClamped(FVector2f(0.1f, 1.1f), FVector2f(0.3f, 1.f), V->SinceHit());		// one hit does not bring the next along at once
	// the gun climbs in his hands, she rolls, or she cannot see him: that is told by how her combat stands and where she looks
	Share *= FMath::Max(1.f - 0.09f * Fired, 0.5f);
	const UDHCombatComponent* Hers = E->FindComponentByClass<UDHCombatComponent>();
	Share *= Hers && Hers->GetState() == EDHCombatState::Dodge ? 0.3f : 1.f;
	// from behind her back they hit less, and hardly at all for a while after somebody has: one hit tells her that she is shot at, the next must leave her time to turn
	Share *= UDHCombatDirector::IsSeen(Me, E) ? 1.f : 0.42f * FMath::GetMappedRangeValueClamped(FVector2f(0.8f, 3.5f), FVector2f(0.25f, 1.f), V->SinceHit());
	if (const UDHCombatDirector* Turns = UDHCombatDirector::Get(Me); Turns && Turns->IsBlowDue(E))
	{
		Share *= 0.1f;		// one of his own is at her just now
	}
	// badly hurt she is given a chance to get away: they shoot past her more often, they do not stop
	Share *= FMath::GetMappedRangeValueClamped(FVector2f(0.25f, 0.7f), FVector2f(0.45f, 1.f), V->Health / FMath::Max(V->MaxHealth, 1.f));
	// and bullets about his own ears
	Share *= 1.f - 0.5f * UDHSuppression::GetShare(Me);
	const float Wide = FMath::RadiansToDegrees(FMath::Atan(DHShootout::WideFor(Share * Set) / Away));
	// the gun itself scatters too; a handful of shot does that for itself
	const UDHWeaponData* W = Me->Gun->GetGun();
	const float Own = W && W->Pellets <= 1 ? W->Spread : 0.f;
	return FMath::Clamp(FMath::Sqrt(FMath::Max(Wide * Wide - Own * Own, 0.f)), 0.15f, 10.f);
}

void UDHFighterBrain::Command(ADHFighter* Me, const AActor* E, float DeltaTime)
{
	KeepDown = FMath::Max(KeepDown - DeltaTime, 0.f);
	NextOrder -= DeltaTime;
	if (Role != EDHRole::Support || NextOrder > 0.f)
	{
		return;
	}
	NextOrder = FMath::FRandRange(8.f, 13.f);
	// one who is near him and free to go, and somebody left to keep her busy meanwhile
	ADHFighter* Sent = nullptr;
	TArray<ADHFighter*, TInlineAllocator<16>> Others;
	for (TActorIterator<ADHFighter> It(Me->GetWorld()); It; ++It)
	{
		UDHFighterBrain* B = It->Brain;
		if (*It == Me || !B || !It->Vitals->IsAlive() || It->IsHidden() || It->Vitals->Team != Me->Vitals->Team || B->Quarry != Quarry || B->State != EMood::Shoot
			|| FVector::DistSquared(It->GetActorLocation(), Me->GetActorLocation()) > FMath::Square(3000.f))
		{
			continue;
		}
		Others.Add(*It);
		if (!Sent && !B->bFiring && !B->bCareful && B->Tactic != ETactic::Go && (B->Role == EDHRole::Rifle || B->Role == EDHRole::Close))
		{
			Sent = *It;
		}
	}
	if (!Sent || Others.Num() < 2)
	{
		return;
	}
	const FVector To = E->GetActorLocation() - Me->GetActorLocation(), His = Sent->GetActorLocation() - Me->GetActorLocation();
	Sent->Brain->Flank = (To.X * His.Y - To.Y * His.X) > 0.f ? -1.f : 1.f;		// round by the side he stands on already
	Sent->Brain->BeginSeek();
	for (ADHFighter* O : Others)
	{
		O->Brain->KeepDown = O == Sent ? 0.f : 4.f;
	}
	KeepDown = 4.f;
	// two short blasts: his men know what it means, and so will she before long
	FDHSound::Play(Me, TEXT("SW_DH_Whistle"), Me->GetActorLocation() + FVector(0.f, 0.f, 60.f), 0.7f, FMath::FRandRange(0.95f, 1.06f), 9000.f);
}

void UDHFighterBrain::Shoot(ADHFighter* Me, AActor* E, bool bKnown, float DeltaTime)
{
	Command(Me, E, DeltaTime);
	using namespace DHShootout;
	UDHGunComponent* G = Me->Gun;
	const FVector At = Me->GetActorLocation(), Eyes = At + FVector(0, 0, 62.f);
	// where he believes the enemy to be: he is not told more than he has seen
	const FVector Foe = bKnown ? ADHMech::MiddleOf(E) : LastSeen + FVector(0, 0, 25.f);
	const FVector Dir = (Foe - At).GetSafeNormal2D(UE_SMALL_NUMBER, Me->GetActorForwardVector());
	const float Gap = FVector::Dist2D(Foe, At);
	const bool bHidden = Tactic == ETactic::In;
	SinceSee += DeltaTime;
	SpotAge += DeltaTime;
	InTactic += DeltaTime;
	NextSeek -= DeltaTime;
	if (SinceSee > 0.22f)
	{
		SinceSee = 0.f;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(DHFighterAims), false, Me);
		Q.AddIgnoredActor(E);
		bClear = !bHidden && !Me->GetWorld()->LineTraceTestByChannel(Eyes, Foe, ECC_Visibility, Q);
		// one's own people are not shot through
		for (TActorIterator<ADHFighter> It(Me->GetWorld()); bClear && It; ++It)
		{
			bClear = *It == Me || *It == E || It->Vitals->Team != Me->Vitals->Team || !It->Vitals->IsAlive() || FMath::PointDistToSegmentSquared(It->GetActorLocation(), Eyes + Dir * 60.f, Foe) > FMath::Square(45.f);
		}
		bSees = bClear && bKnown;
	}
	Blind = bSees ? 0.f : Blind + DeltaTime;
	Pause -= DeltaTime;
	Me->Fight->SetBlock(false);
	if (bCareful)
	{
		Careful(Me, E, DeltaTime);
	}
	else if (Verdict > 0.f && (Verdict -= DeltaTime) <= 0.f && bRolled)
	{
		// a shot she saw coming and rolled away from is a feat like any other
		const UDHVitalsComponent* V = UDHVitalsComponent::Of(E);
		if (V && V->SinceHit() > 0.5f)
		{
			UDHMomentumSubsystem::Feed(E, EDHFeat::Dodge, TEXT("Shot"), Me);
		}
	}
	const bool bHeld = Role == EDHRole::Marksman && (bCareful || bFiring) && !AimAt.IsZero();
	const FVector Sight = bBeside && bFiring ? Foe + Dir.Rotation().RotateVector(Miss) : bHeld ? AimAt : Foe;
	G->SetView(Eyes, (Sight - Eyes).GetSafeNormal(), bKnown && !bHeld && !(bBeside && bFiring) ? E : nullptr);
	G->Wander = Unsteady(Me, E, bKnown, Shooting.Wander * (1.f + 1.3f * FMath::Exp(-OnTarget * 0.9f)) + (bKnown ? FMath::Min(FVector::VectorPlaneProject(E->GetVelocity() - Me->GetVelocity(), FVector::UpVector).Size(), 700.f) * 0.0011f : 1.2f));

	const bool bLoading = G->IsReloading() || G->GetLoaded() <= 0;
	const auto Turn = [this](ETactic To)
	{
		Tactic = To;
		InTactic = 0.f;
		OnTarget = 0.f;
		if (To != ETactic::Out)
		{
			CeaseFire(0.4f);
		}
	};
	if (bKnown && Gap < (bKicked ? 330.f : 240.f) && FMath::Abs(Foe.Z - At.Z) < 130.f && UDHVitalsComponent::Of(E))
	{
		HoldOff(Me, E, Dir, Gap, DeltaTime);
		return;
	}
	bKicked = false;
	const bool bYields = Gap > 500.f || Clock > YieldFrom;
	const auto Yield = [this, Gap]() { YieldFrom = Gap < 500.f ? Clock + FMath::FRandRange(5.f, 8.f) : YieldFrom; };
	const UDHCombatDirector* Turns = UDHCombatDirector::Get(Me);
	const EDHClaim Wish = Role == EDHRole::Marksman ? EDHClaim::Precise : EDHClaim::Burst;

	// ---- a better place is looked for, one try a frame
	if (bSeeking && Seek(Me, E, Foe))
	{
		bSeeking = false;
		NextSeek = FMath::FRandRange(2.f, 3.5f);
		// one after the other, so that somebody always covers whoever runs
		if (Found.bIs && Mates(Me, [](const UDHFighterBrain& B) { return B.Tactic == ETactic::Go; }) < 2)
		{
			Shelter = Found;
			Flank = 0.f;
			Bursts = 0;
			Travel = 0.f;
			bMoving = false;
			Turn(ETactic::Go);
		}
	}

	switch (Tactic)
	{
	case ETactic::Go:
	{
		const FVector Feet = Shelter.At;
		const float D = FVector::Dist2D(At, Feet);
		G->SetAim(false);
		Travel += DeltaTime;
		const bool bArrived = D < 200.f ? StepTo(Me, Feet, D < 90.f ? 260.f : RunSpeed, 24.f, DeltaTime) : (Go(Me, Toward(Me, Feet + Up(Me->GetSimpleCollisionHalfHeight())), RunSpeed, DeltaTime), false);
		if (D < 75.f)
		{
			Show(Shelter.bLow ? TEXT("Low") : TEXT("High"), DeltaTime);
		}
		if (bArrived || (D < 45.f && InTactic > 1.f))
		{
			Turn(ETactic::In);
			HideFor = FMath::FRandRange(0.25f, 0.8f);
			Flanked = 0;
		}
		else if (Travel > 5.5f)
		{
			Drop();
			NextSeek = 1.2f;
		}
		return;
	}
	case ETactic::In:
	{
		StepTo(Me, Shelter.At, 130.f, 16.f, DeltaTime);
		G->SetAim(false);
		const UDHWeaponData* W = G->GetGun();
		if (W && !G->IsReloading() && G->GetLoaded() < FMath::Max(1, FMath::CeilToInt(Shooting.Burst * 0.7f)) && G->GetSpare() > 0)
		{
			G->Reload();
		}
		Along(Me, DeltaTime);
		const bool bSoon = InTactic > HideFor - 0.45f && !bLoading;
		Show(bSoon ? (Shelter.bLow ? TEXT("LowPeek") : TEXT("HighPeek")) : (Shelter.bLow ? TEXT("Low") : TEXT("High")), DeltaTime);
		// somebody who has come round to where he can be seen has made this a bad place, and so has being hit in it
		if ((SinceFlank += DeltaTime) > 0.3f)
		{
			SinceFlank = 0.f;
			FCollisionQueryParams Q(SCENE_QUERY_STAT(DHShelterHolds), false, Me);
			Q.AddIgnoredActor(E);
			const bool bBare = !Me->GetWorld()->LineTraceTestByChannel(Shelter.At + Up(Shelter.bLow ? 62.f : 120.f), ADHMech::MiddleOf(E), ECC_Visibility, Q);
			Flanked = bBare ? Flanked + 1 : 0;
		}
		if (Flanked > 1 || (bHurt && InTactic > 0.4f))
		{
			LastSeen = E->GetActorLocation();
			Drop();
			OnTarget = Shooting.Aim * 0.5f;
			Pause = 0.f;
			return;
		}
		if (!bSeeking && NextSeek <= 0.f && bKnown && ((bYields && Gap < Shooting.Near * 0.4f) || Gap > Shooting.Far * 1.3f || (Bursts >= Shooting.Stay && FMath::FRand() < Shooting.Restless)))
		{
			BeginSeek();
			Bursts = 0;
		}
		if (!Senses && !bSeeking && NextSeek <= 0.f && Blind > Shooting.Hold)
		{
			// out here he knows where the enemy is without seeing him: another place, or none, but not this one for ever
			Blind > Shooting.Hold * 2.f ? Drop() : BeginSeek();
			return;
		}
		if (InTactic > HideFor && !bLoading && ((Turns && Turns->HasRoom(Me, E, Wish)) || InTactic > HideFor + 1.6f))
		{
			Turn(ETactic::Out);
			bShot = false;
			// out of sight for long he sometimes only looks, and sometimes fires at the place to keep her down
			bPins = Unseen < 5.f && FMath::FRand() < 0.35f;
		}
		return;
	}
	case ETactic::Out:
	{
		const bool bArrived = StepTo(Me, Shelter.Out, 250.f, 20.f, DeltaTime), bReady = (bArrived || InTactic > 0.9f) && Pose.Weight < 0.3f;
		G->SetAim(!bLoading);
		OnTarget = bReady && (bSees || (bPins && bClear)) ? OnTarget + DeltaTime : bFiring || bCareful ? OnTarget : 0.f;
		if (bFiring)
		{
			bShot |= !Burst(Me, bClear && UDHCombatDirector::Fair(E) > 0.25f);
		}
		else if (!bShot && !bCareful && OnTarget > Shooting.Aim * (bSees ? 0.6f : 0.9f))
		{
			// not his turn, he keeps her down instead
			Open(Me, E, !bSees || Role == EDHRole::Gunner || InTactic > 1.6f || KeepDown > 0.f);
		}
		if (bHurt || bLoading || (bShot && !bFiring && G->GetSinceShot() > 0.3f) || (!bFiring && !bCareful && InTactic > (bSees ? 4.5f : 1.9f)))
		{
			// one burst, or a bullet that found him, and he is behind it again; hit, he takes his time
			HideFor = Shooting.Rest * FMath::FRandRange(0.7f, 1.4f) + (bHurt ? 0.8f : 0.f);
			Bursts += bShot ? 1 : 0;
			Turn(ETactic::Back);
		}
		return;
	}
	case ETactic::Back:
	{
		const bool bArrived = StepTo(Me, Shelter.At, 330.f, 22.f, DeltaTime);
		G->SetAim(false);
		Along(Me, DeltaTime);
		Show(Shelter.bLow ? TEXT("Low") : TEXT("HighGo"), DeltaTime);
		if (bArrived || InTactic > 1.f)
		{
			Turn(ETactic::In);
			Flanked = 0;
		}
		return;
	}
	default:
		break;
	}

	// ---- in the open: he looks for something to get behind, and meanwhile does what he can from where he is
	if (!bSeeking && NextSeek <= 0.f && Shooting.bCover && bYields)
	{
		Yield();
		BeginSeek();
	}
	if (!bMoving && !bSeeking && Guide && Blind > 2.5f && bKnown)
	{
		// walls between them: round through the doors at a walk, till he sees again
		G->SetAim(false);
		OnTarget = 0.f;
		Go(Me, Toward(Me, Foe), 230.f, DeltaTime);
		return;
	}
	if (!bMoving && bKnown && ((Blind > 1.6f && SpotAge > 1.8f && !Guide) || (SpotAge > 1.5f && ((bYields && Gap < Shooting.Near * 0.55f) || Gap > Shooting.Far * 1.2f)) || (SpotAge > 12.f && bYields)))
	{
		Yield();
		PickSpot(Me, E, false);
	}
	if (bMoving)
	{
		// in the open one runs, close by one goes over with the gun up
		const FVector Way = Spot - At;
		Travel += DeltaTime;
		const bool bFar = Way.Size2D() > 330.f || !bSees;
		G->SetAim(!bFar && !bLoading);
		CeaseFire(0.2f);
		OnTarget = 0.f;
		Go(Me, Way.GetSafeNormal2D(), bFar ? RunSpeed : 210.f, DeltaTime);
		if (Way.SizeSquared2D() < FMath::Square(70.f) || Travel > 4.5f)
		{
			bMoving = false;
			SpotAge = 0.f;
		}
		return;
	}
	G->SetAim(!bLoading);
	OnTarget = bSees && !bLoading ? OnTarget + DeltaTime : 0.f;
	// a step or two to the side while there is nothing else to do
	Go(Me, bSees && ShotsLeft <= 0 && FMath::Fmod(Clock + Me->GetUniqueID() * 0.61f, 5.f) < (Role == EDHRole::Gunner || Role == EDHRole::Marksman ? 1.2f : 2.8f) ? Dir.RotateAngleAxis(90.f * Side, FVector::UpVector) * 0.8f : FVector::ZeroVector, 150.f, DeltaTime);
	if (bLoading || !G->GetGun())
	{
		CeaseFire(0.3f);
		if (bLoading && Role != EDHRole::Gunner && SpotAge > 0.4f && !bSeeking && bYields)
		{
			Yield();
			PickSpot(Me, E, false);		// nobody stands in the open with an empty gun; only the heavy one has to
		}
		return;
	}
	if (bCareful)
	{
		return;
	}
	if (bFiring)
	{
		if (!Burst(Me, bSees && UDHCombatDirector::Fair(E) > 0.25f) && SpotAge > 2.f && !bSeeking && FMath::FRand() < Shooting.Restless)
		{
			PickSpot(Me, E, false);
		}
		return;
	}
	if (Pause <= 0.f && OnTarget > Shooting.Aim)
	{
		Open(Me, E, OnTarget > Shooting.Aim + 1.2f || Role == EDHRole::Gunner);
	}
}
