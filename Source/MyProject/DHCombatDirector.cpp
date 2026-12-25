#include "DHCombatDirector.h"

#include "Camera/PlayerCameraManager.h"
#include "DHCombatComponent.h"
#include "DHFightComponent.h"
#include "DHFighter.h"
#include "DHFighterBrain.h"
#include "DHMomentum.h"
#include "DHVitalsComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"

namespace DHDirector
{
	/** What each kind of attack costs, in the order of EDHClaim. */
	constexpr float Cost[] = {1.f, 1.f, 1.5f, 0.4f};
	/** Seconds: a wish counts for as long after it was made, a waiting place for as long. */
	constexpr double Fresh = 0.3, Kept = 0.7;
	/** Between two blows of different men, between a blow and a careful shot, and after she was struck, before anything new begins. */
	constexpr double Blows = 0.45, Apart = 0.5, Mercy = 0.35;
	/** After somebody has hit her, seconds until the blow of another may land. */
	constexpr double Breath = 1.4;
	/** From where she does not look, one begins at most this often. */
	constexpr double Behind = 1.2;
	/** The two rings of those who wait, cm. */
	constexpr float Inner = 300.f, Outer = 500.f;
	constexpr int32 InInner = 4;

	bool Near(double A0, double A1, double B0, double B1, double Gap) { return A0 < B1 + Gap && B0 < A1 + Gap; }
}

UDHCombatDirector* UDHCombatDirector::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHCombatDirector>() : nullptr;
}

const UDHCombatDirector::FTurn* UDHCombatDirector::FindTurn(const ADHFighter* Who) const
{
	return Turns.FindByPredicate([Who](const FTurn& T) { return T.Who == Who; });
}

bool UDHCombatDirector::IsSeen(const ADHFighter* Who, const AActor* On)
{
	const APawn* P = Cast<APawn>(On);
	const APlayerController* PC = P ? Cast<APlayerController>(P->GetController()) : nullptr;
	if (!PC || !PC->PlayerCameraManager)
	{
		return true;
	}
	const FVector To = Who->GetActorLocation() - PC->PlayerCameraManager->GetCameraLocation();
	const float Half = FMath::Min(PC->PlayerCameraManager->GetFOVAngle() * 0.5f + 2.f, 80.f);
	return (To.GetSafeNormal2D() | PC->PlayerCameraManager->GetCameraRotation().Vector().GetSafeNormal2D()) > FMath::Cos(FMath::DegreesToRadians(Half));
}

float UDHCombatDirector::Fair(const AActor* On)
{
	const UDHCombatComponent* C = On ? On->FindComponentByClass<UDHCombatComponent>() : nullptr;
	return C ? C->Exposure() : 1.f;
}

int32 UDHCombatDirector::Crowd(const AActor* On) const
{
	int32 N = 0;
	const double Now = GetWorld()->GetTimeSeconds();
	TSet<const ADHFighter*, DefaultKeyFuncs<const ADHFighter*>, TInlineSetAllocator<32>> Seen;
	for (const FTurn& T : Turns)
	{
		N += T.On == On && !Seen.Contains(T.Who.Get()) ? 1 : 0;
		Seen.Add(T.Who.Get());
	}
	for (const auto& [Who, W] : Wishes)
	{
		N += W.On == On && Now - W.At < 6. && !Seen.Contains(Who.Get()) ? 1 : 0;
		Seen.Add(Who.Get());
	}
	for (const auto& [Who, S] : Spots)
	{
		N += S.On == On && !Seen.Contains(Who.Get()) ? 1 : 0;
	}
	return N;
}

float UDHCombatDirector::Budget(const AActor* On, int32 Many, int32& Blows, int32& Aims) const
{
	const UDHVitalsComponent* V = UDHVitalsComponent::Of(On);
	const float Health = V ? V->GetFraction() : 1.f;
	// left alone for a while among many she is pressed harder
	const bool bFresh = V && V->SinceHit() > 4.f && Health > 0.5f;
	Blows = Many >= 6 ? (Many >= 8 && bFresh ? 4 : 3) : 2;
	const int32 Striking = CountTurns(On, static_cast<int32>(EDHClaim::Blow));
	Aims = Striking >= 2 ? 1 : 2;
	return Health < 0.34f ? 3.f : Many >= 12 || Blows > 3 ? 4.f : 3.5f;
}

int32 UDHCombatDirector::CountTurns(const AActor* On, int32 What) const
{
	int32 N = 0;
	for (const FTurn& T : Turns)
	{
		N += T.On == On && static_cast<int32>(T.What) == What ? 1 : 0;
	}
	return N;
}

float UDHCombatDirector::Spent(const AActor* On) const
{
	float Sum = 0.f;
	for (const FTurn& T : Turns)
	{
		Sum += T.On == On ? DHDirector::Cost[static_cast<int32>(T.What)] : 0.f;
	}
	return Sum;
}

float UDHCombatDirector::Pressure(const AActor* On) const
{
	if (!On)
	{
		return 0.f;
	}
	const UDHVitalsComponent* V = UDHVitalsComponent::Of(On);
	const float Hurt = V ? FMath::GetMappedRangeValueClamped(FVector2f(0.f, 2.f), FVector2f(0.25f, 0.f), V->SinceHit()) : 0.f;
	return FMath::Clamp(Spent(On) / 4.f + Hurt, 0.f, 1.f);
}

bool UDHCombatDirector::HasRoom(const ADHFighter* Who, const AActor* On, EDHClaim What) const
{
	int32 Blows = 0, Aims = 0;
	const float Most = Budget(On, Crowd(On), Blows, Aims);
	const float Mine = FindTurn(Who) ? DHDirector::Cost[static_cast<int32>(FindTurn(Who)->What)] : 0.f;
	if (Spent(On) - Mine + DHDirector::Cost[static_cast<int32>(What)] > Most + 0.01f)
	{
		return false;
	}
	int32 Same = 0, Careful = 0;
	for (const FTurn& T : Turns)
	{
		if (T.On != On || T.Who == Who)
		{
			continue;
		}
		Same += T.What == What || (What != EDHClaim::Blow && What != EDHClaim::Pin && (T.What == EDHClaim::Burst || T.What == EDHClaim::Precise)) ? 1 : 0;
		Careful += T.What == EDHClaim::Precise ? 1 : 0;
	}
	switch (What)
	{
	case EDHClaim::Blow:
		return Same < FMath::Min(Blows, FMath::Max(Who->Brain->Together, 1) + Blows - 2);
	case EDHClaim::Precise:
		return Careful == 0 && Same < Aims;
	case EDHClaim::Burst:
		return Same < FMath::Min(Aims, FMath::Max(Who->Brain->Shooting.Together, 1));
	default:
		return Same < 2;
	}
}

bool UDHCombatDirector::Allowed(const ADHFighter* Who, const AActor* On, EDHClaim What, float Lands, float Lasts) const
{
	using namespace DHDirector;
	if (!HasRoom(Who, On, What))
	{
		return false;
	}
	if (What == EDHClaim::Pin)
	{
		return true;		// it is not meant to hit
	}
	const double Now = GetWorld()->GetTimeSeconds(), From = Now + Lands, To = From + Lasts;
	if (const UDHVitalsComponent* V = UDHVitalsComponent::Of(On); V && V->SinceHit() < Mercy)
	{
		return false;
	}
	if (const float F = Fair(On); F < (What == EDHClaim::Blow ? 0.5f : 0.29f))
	{
		return false;
	}
	for (const FTurn& T : Turns)
	{
		if (T.On != On || T.Who == Who || T.What == EDHClaim::Pin)
		{
			continue;
		}
		const bool bCareful = T.What == EDHClaim::Precise || What == EDHClaim::Precise;
		if (bCareful ? Near(From, To, T.Lands, T.Ends, Apart) : T.What == EDHClaim::Blow && What == EDHClaim::Blow && FMath::Abs(From - T.Lands) < Blows)
		{
			return false;
		}
	}
	return IsSeen(Who, On) || Now - Unseen > Behind;
}

namespace
{
	/** Whether these two fight as a pair: both of the same side, and neither of them new to it. */
	bool Pairs(const ADHFighter* A, const ADHFighter* B)
	{
		return A && B && A->Vitals->Team == B->Vitals->Team && A->Vitals->Rank >= EDHRank::Veteran && B->Vitals->Rank >= EDHRank::Veteran;
	}
}

float UDHCombatDirector::Rate(const ADHFighter* Who, const AActor* On, EDHClaim What, double Since) const
{
	const FVector To = Who->GetActorLocation() - On->GetActorLocation();
	const float Gap = To.Size2D(), Far = What == EDHClaim::Blow ? 700.f : 4000.f;
	float S = 1.f - FMath::Min(Gap / Far, 1.f);
	S += IsSeen(Who, On) ? 0.45f : 0.f;
	// whoever comes from a side where nobody is attacking
	float Free = 0.35f;
	for (const FTurn& T : Turns)
	{
		if (T.On == On && T.Who != Who && T.Who.IsValid() && (To.GetSafeNormal2D() | (T.Who->GetActorLocation() - On->GetActorLocation()).GetSafeNormal2D()) > 0.8f)
		{
			Free = 0.f;
		}
		// two who know their trade work together: while one is at her, the other comes in from across
		if (What == EDHClaim::Blow && T.What == EDHClaim::Blow && T.On == On && T.Who != Who && Pairs(Who, T.Who.Get())
			&& (To.GetSafeNormal2D() | (T.Who->GetActorLocation() - On->GetActorLocation()).GetSafeNormal2D()) < -0.1f)
		{
			S += 0.6f;
		}
	}
	S += Free + 0.2f * FMath::Min(static_cast<float>(GetWorld()->GetTimeSeconds() - Since), 5.f);
	static const float Eager[] = {0.f, 0.35f, -0.25f, -0.1f, 0.2f, 0.05f, 0.1f};
	return S + (What == EDHClaim::Blow ? Eager[static_cast<int32>(Who->Brain->Manner)] : 0.f);
}

bool UDHCombatDirector::Ask(ADHFighter* Who, AActor* On, EDHClaim What, float Lands, float Lasts)
{
	if (!Who || !On || !Who->Brain)
	{
		return false;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	const int32 Mine = Turns.IndexOfByPredicate([Who](const FTurn& T) { return T.Who == Who; });
	if (Mine != INDEX_NONE)
	{
		if (Turns[Mine].On == On && Turns[Mine].What == What)
		{
			return true;
		}
		End(Mine, 0.f);
	}
	if (const double* R = Resting.Find(Who); R && *R > Now)
	{
		return false;
	}
	FWish& W = Wishes.FindOrAdd(Who);
	if (W.On != On || W.What != What || Now - W.At > 6.)
	{
		W.Since = Now;
	}
	W.On = On;
	W.What = What;
	W.At = Now;
	W.Score = Rate(Who, On, What, W.Since);
	if (!Allowed(Who, On, What, Lands, Lasts))
	{
		return false;
	}
	// somebody who is better placed and wants the same goes first
	if (What != EDHClaim::Pin)
	{
		for (const auto& [Other, O] : Wishes)
		{
			if (Other != Who && Other.IsValid() && O.On == On && O.What == What && Now - O.At < DHDirector::Fresh && O.Score > W.Score + 0.02f && !Holds(Other.Get()))
			{
				return false;
			}
		}
		if (!IsSeen(Who, On))
		{
			Unseen = Now;
		}
	}
	static constexpr double Longest[] = {4.6, 4., 3.2, 5.};
	FTurn& T = Turns.AddDefaulted_GetRef();
	T.Who = Who;
	T.On = On;
	T.What = What;
	T.Since = Now;
	T.Lands = Now + Lands;
	T.Ends = T.Lands + Lasts;
	T.Until = Now + Longest[static_cast<int32>(What)];
	Wishes.Remove(Who);
	return true;
}

void UDHCombatDirector::End(int32 Index, float Rest)
{
	if (Rest > 0.f && Turns[Index].Who.IsValid())
	{
		Resting.Add(Turns[Index].Who, GetWorld()->GetTimeSeconds() + Rest);
	}
	Turns.RemoveAtSwap(Index);
}

void UDHCombatDirector::Release(ADHFighter* Who, float Rest)
{
	const int32 Mine = Turns.IndexOfByPredicate([Who](const FTurn& T) { return T.Who == Who; });
	if (Mine != INDEX_NONE)
	{
		End(Mine, Rest);
	}
	Wishes.Remove(Who);
}

bool UDHCombatDirector::MayStrike(const ADHFighter* Who, const AActor* On, float In)
{
	const double Now = GetWorld()->GetTimeSeconds(), Then = Now + In;
	FTurn* Mine = nullptr;
	for (FTurn& T : Turns)
	{
		if (T.Who == Who)
		{
			Mine = &T;
		}
		else if (T.On == On && ((T.What == EDHClaim::Blow && T.bStruck && FMath::Abs(T.Lands - Then) < DHDirector::Blows)
			|| (T.What == EDHClaim::Precise && FMath::Abs(T.Lands - Then) < DHDirector::Apart)
			|| (T.What == EDHClaim::Burst && Now - T.Since < 0.9)))		// a burst at her is let out first: it is short
		{
			return false;
		}
	}
	const UDHVitalsComponent* V = UDHVitalsComponent::Of(On);
	if (!Mine || Fair(On) < 0.35f)
	{
		return false;
	}
	const UDHCombatComponent* C = On->FindComponentByClass<UDHCombatComponent>();
	if (V && V->SinceHit() + In < DHDirector::Breath * (V->GetFraction() < 0.4f ? 1.35 : 1.) && (!C || C->GetLastHit().Causer != Who))
	{
		return false;
	}
	Mine->bStruck = true;
	Mine->Lands = Then;
	Mine->Ends = Then + 0.2;
	return true;
}

bool UDHCombatDirector::IsBlowDue(const AActor* On) const
{
	const double Now = GetWorld()->GetTimeSeconds();
	const UDHVitalsComponent* V = UDHVitalsComponent::Of(On);
	const UDHCombatComponent* C = V && V->SinceHit() < 0.55f ? On->FindComponentByClass<UDHCombatComponent>() : nullptr;
	if (C && C->GetLastHit().Kind != EDHHitKind::Bullet && C->GetLastHit().Kind != EDHHitKind::Energy)
	{
		return true;		// it has just landed
	}
	return Turns.ContainsByPredicate([On, Now](const FTurn& T) { return T.On == On && T.What == EDHClaim::Blow && T.bStruck && FMath::Abs(T.Lands - Now) < 0.65; });
}

bool UDHCombatDirector::IsFair(const ADHFighter* Who, const AActor* On) const
{
	if (Fair(On) < 0.5f)
	{
		return false;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	for (const FTurn& T : Turns)
	{
		if (T.On != On || T.Who == Who || T.What == EDHClaim::Pin || !T.Who.IsValid())
		{
			continue;
		}
		// a blow that is on its way tells to the moment when it arrives
		const float In = T.What == EDHClaim::Blow ? T.Who->Fight->LandsIn() : -1.f;
		if (In >= 0.f ? In < 0.5f : T.What == EDHClaim::Precise && T.Lands < Now + 0.5)
		{
			return false;
		}
	}
	return true;
}

// ---------------------------------------------------------------------------------------------- those who wait
bool UDHCombatDirector::Place(ADHFighter* Who, AActor* On, FVector& At)
{
	if (!Who || !On)
	{
		return false;
	}
	FSpot& S = Spots.FindOrAdd(Who);
	const double Now = GetWorld()->GetTimeSeconds();
	if (S.On != On || S.Feet.IsZero())
	{
		const FVector From = Who->GetActorLocation() - On->GetActorLocation();
		S = FSpot();
		S.On = On;
		S.Angle = From.Rotation().Yaw;
		S.Way = FMath::FRand() < 0.5f ? 1.f : -1.f;
		S.NextTurn = Now + FMath::FRandRange(1.5f, 4.f);
		S.Feet = On->GetActorLocation() + FRotator(0, S.Angle, 0).Vector() * DHDirector::Inner;
	}
	S.At = Now;
	At = S.Feet;
	return true;
}

void UDHCombatDirector::Arrange(AActor* On)
{
	using namespace DHDirector;
	const FVector Mid = On->GetActorLocation();
	const double Now = GetWorld()->GetTimeSeconds();
	TArray<TPair<ADHFighter*, FSpot*>, TInlineAllocator<24>> All;
	for (auto& [Who, S] : Spots)
	{
		if (S.On == On && Who.IsValid())
		{
			All.Emplace(Who.Get(), &S);
		}
	}
	All.Sort([&Mid](const auto& A, const auto& B) { return FVector::DistSquared2D(A.Key->GetActorLocation(), Mid) < FVector::DistSquared2D(B.Key->GetActorLocation(), Mid); });
	// where those are who are striking just now: nobody waits in their backs
	TArray<float, TInlineAllocator<4>> Busy;
	const ADHFighter* Skilled = nullptr;
	for (const FTurn& T : Turns)
	{
		if (T.On == On && T.What == EDHClaim::Blow && T.Who.IsValid())
		{
			Busy.Add((T.Who->GetActorLocation() - Mid).Rotation().Yaw);
			Skilled = T.Who->Vitals->Rank >= EDHRank::Veteran ? T.Who.Get() : Skilled;
		}
	}
	const float Facing = On->GetActorRotation().Yaw;
	for (int32 i = 0; i < All.Num(); ++i)
	{
		FSpot& S = *All[i].Value;
		const EDHManner M = All[i].Key->Brain->Manner;
		const bool bIn = i < InInner;
		if (Now > S.NextTurn)
		{
			S.Way = FMath::FRand() < 0.55f ? -S.Way : S.Way;
			S.NextTurn = Now + FMath::FRandRange(1.8f, 5.f);
		}
		float Turn = S.Way * (M == EDHManner::Fast ? 20.f : M == EDHManner::Heavy ? 7.f : 13.f) * 0.2f;
		if (M == EDHManner::Flanker || (!bIn && i % 2 == 1))
		{
			// to her side, and from there on to her back
			const float Off = FMath::FindDeltaAngleDegrees(Facing, S.Angle);
			Turn += FMath::Abs(Off) < 110.f ? (Off >= 0.f ? 5.f : -5.f) : 0.f;
		}
		if (bIn && Skilled != All[i].Key && Pairs(All[i].Key, Skilled))
		{
			// his partner is at her: he makes for the side across from him
			const float Off = FMath::FindDeltaAngleDegrees(S.Angle, (Skilled->GetActorLocation() - Mid).Rotation().Yaw + 180.f);
			Turn += FMath::Clamp(Off * 0.25f, -9.f, 9.f);
		}
		const float Room = FMath::Min(bIn ? 58.f : 40.f, 300.f / FMath::Max(bIn ? FMath::Min(All.Num(), InInner) + Busy.Num() : All.Num() - InInner, 1));
		for (int32 k = 0; k < All.Num(); ++k)
		{
			if (k != i && (k < InInner) == bIn)
			{
				const float Off = FMath::FindDeltaAngleDegrees(All[k].Value->Angle, S.Angle);
				Turn += FMath::Abs(Off) < Room ? (Off > 0.f || (Off == 0.f && k < i) ? 1.f : -1.f) * (Room - FMath::Abs(Off)) * 0.35f : 0.f;
			}
		}
		for (const float B : Busy)
		{
			const float Off = FMath::FindDeltaAngleDegrees(B, S.Angle);
			Turn += bIn && FMath::Abs(Off) < 45.f ? (Off >= 0.f ? 1.f : -1.f) * (45.f - FMath::Abs(Off)) * 0.35f : 0.f;
		}
		// the place never runs away from him: he has to be able to follow it
		const float Him = (All[i].Key->GetActorLocation() - Mid).Rotation().Yaw;
		S.Angle = Him + FMath::Clamp(FMath::FindDeltaAngleDegrees(Him, S.Angle + FMath::Clamp(Turn, -12.f, 12.f)), -55.f, 55.f);
		const float Own = 1.f + 0.13f * FMath::Sin(static_cast<float>(Now) * 0.9f + All[i].Key->GetUniqueID());
		S.Out = FMath::FInterpTo(S.Out, (bIn ? Inner : Outer) * Own * (M == EDHManner::Spear ? 1.12f : 1.f), 0.2f, 3.f);
		const FVector Way = FRotator(0, S.Angle, 0).Vector();
		FHitResult H;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(DHDirectorPlace), false, On);
		float Out = S.Out;
		if (GetWorld()->LineTraceSingleByObjectType(H, Mid, Mid + Way * (S.Out + 40.f), FCollisionObjectQueryParams(ECC_WorldStatic), Q))
		{
			// a wall there: as far as it lets him, and round the other way
			Out = FMath::Max(H.Distance - 45.f, 160.f);
			S.Way = -S.Way;
			S.Angle += S.Way * 14.f;
		}
		S.Feet = Mid + Way * Out;
	}
}

void UDHCombatDirector::Daunt(const AActor* By, float Within, float Seconds)
{
	if (!By)
	{
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	const uint8 Hers = UDHVitalsComponent::Of(By) ? UDHVitalsComponent::Of(By)->Team : 0;
	for (TActorIterator<ADHFighter> It(GetWorld()); It; ++It)
	{
		if (It->Vitals->IsAlive() && It->Vitals->Team != Hers && !Holds(*It) && FVector::DistSquared(It->GetActorLocation(), By->GetActorLocation()) < FMath::Square(Within))
		{
			const float Share = It->Vitals->Rank >= EDHRank::Elite ? 0.35f : It->Vitals->Rank == EDHRank::Veteran ? 0.7f : 1.f;
			double& Until = Resting.FindOrAdd(*It);
			Until = FMath::Max(Until, Now + Seconds * Share * FMath::FRandRange(0.7f, 1.3f));
		}
	}
}

void UDHCombatDirector::OnWorldBeginPlay(UWorld& World)
{
	Super::OnWorldBeginPlay(World);
	if (UDHMomentumSubsystem* M = World.GetSubsystem<UDHMomentumSubsystem>())
	{
		// what she does to one of them the others have seen
		M->OnSpent.AddWeakLambda(this, [this](AActor* Who, AActor*) { Daunt(Who, 1200.f, 1.3f); });
	}
}

// ---------------------------------------------------------------------------------------------- every frame
void UDHCombatDirector::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const double Now = GetWorld()->GetTimeSeconds();
	for (int32 i = Turns.Num() - 1; i >= 0; --i)
	{
		const FTurn& T = Turns[i];
		const ADHFighter* Who = T.Who.Get();
		if (!Who || !T.On.IsValid() || !Who->Vitals->IsAlive() || Who->IsHidden() || !Who->bAIEnabled)
		{
			Turns.RemoveAtSwap(i);
			continue;
		}
		const EDHCombatState S = Who->Combat->GetState();
		const AActor* E = Who->Brain->GetEnemy();
		if (S == EDHCombatState::Hit || S == EDHCombatState::Down || S == EDHCombatState::Dead || Who->Combat->IsPaired())
		{
			End(i, FMath::FRandRange(0.8f, 1.6f));		// somebody else's turn
		}
		else if (T.What == EDHClaim::Blow && Who->Fight->IsRecovering())
		{
			End(i, FMath::FRandRange(0.9f, 1.7f));		// struck at nothing
		}
		else if (Now > T.Until || (E && E != T.On))
		{
			End(i, 0.5f);
		}
	}
	Count();
	if (Now < Sweep)
	{
		return;
	}
	Sweep = Now + 0.2;
	for (auto It = Spots.CreateIterator(); It; ++It)
	{
		if (!It->Key.IsValid() || !It->Value.On.IsValid() || Now - It->Value.At > DHDirector::Kept)
		{
			It.RemoveCurrent();
		}
	}
	for (auto It = Wishes.CreateIterator(); It; ++It)
	{
		if (!It->Key.IsValid() || Now - It->Value.At > 8.)
		{
			It.RemoveCurrent();
		}
	}
	for (auto It = Resting.CreateIterator(); It; ++It)
	{
		if (!It->Key.IsValid() || It->Value < Now)
		{
			It.RemoveCurrent();
		}
	}
	TArray<AActor*, TInlineAllocator<8>> Whom;
	for (const auto& [Who, S] : Spots)
	{
		Whom.AddUnique(S.On.Get());
	}
	for (AActor* On : Whom)
	{
		Arrange(On);
	}
}

void UDHCombatDirector::Count()
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* She = PC ? PC->GetPawn() : nullptr;
	const UDHVitalsComponent* V = UDHVitalsComponent::Of(She);
	const UDHCombatComponent* C = She ? She->FindComponentByClass<UDHCombatComponent>() : nullptr;
	const double Now = GetWorld()->GetTimeSeconds(), At = V ? Now - V->SinceHit() : -1.;
	if (!C || V->SinceHit() > 0.2f || (Found.Num() > 0 && At < Found.Last().At + 0.004))
	{
		return;
	}
	const FDHHit& Hit = C->GetLastHit();
	const bool bShot = Hit.Kind == EDHHitKind::Bullet || Hit.Kind == EDHHitKind::Energy;
	if (!Hit.Causer || Hit.bBlocked)
	{
		return;
	}
	if (bShot && Found.Num() > 0 && Found.Last().bShot && Found.Last().By == Hit.Causer && At - Found.Last().At < 0.05)
	{
		return;		// the pellets of one shot are one hit
	}
	++Sums[bShot ? 1 : 0];
	for (const FFound& F : Found)
	{
		if (F.By == Hit.Causer)
		{
			continue;
		}
		Sums[2] += F.bShot != bShot && At - F.At < 0.5 ? 1 : 0;
		Sums[3] += !F.bShot && !bShot && At - F.At < 0.33 ? 1 : 0;
	}
	Sums[4] += C->IsPaired() ? 1 : 0;
	const ADHFighter* Who = Cast<ADHFighter>(Hit.Causer);
	Sums[5] += Who && !IsSeen(Who, She) ? 1 : 0;
	if (Found.Num() > 5)
	{
		Found.RemoveAt(0);
	}
	Found.Add({At, Hit.Causer, bShot});
}

FString UDHCombatDirector::Tally()
{
	const FString Out = FString::JoinBy(Sums, TEXT("|"), [](int32 N) { return FString::FromInt(N); });
	FMemory::Memzero(Sums);
	return Out;
}

FString UDHCombatDirector::Report(const AActor* On) const
{
	int32 Blows = 0, Aims = 0;
	const int32 Many = Crowd(On);
	const float Most = Budget(On, Many, Blows, Aims);
	int32 Waiting = 0;
	for (const auto& [Who, S] : Spots)
	{
		Waiting += S.On == On ? 1 : 0;
	}
	return FString::Printf(TEXT("%d|%d|%d|%d|%.1f|%.1f|%d|%d"), CountTurns(On, 0), CountTurns(On, 1), CountTurns(On, 2), CountTurns(On, 3), Spent(On), Most, Many, Waiting);
}
