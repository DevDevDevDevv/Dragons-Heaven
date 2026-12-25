#include "DHMomentum.h"

#include "CanvasItem.h"
#include "Components/CapsuleComponent.h"
#include "DHAvocet.h"
#include "DHCatalogue.h"
#include "DHCombatComponent.h"
#include "DHCombatDraw.h"
#include "DHFightComponent.h"
#include "DHGrapple.h"
#include "DHKeys.h"
#include "DHState.h"
#include "DHTitleSubsystem.h"
#include "DHVitalsComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/HUD.h"

namespace DHMomentumLocal
{
	/** Never the same for ever: what lies further back than this is forgotten. */
	constexpr int32 Back = 4;
	/** So near he has to be for a finisher, cm. */
	constexpr float Reach = 150.f;
	/** And from so far she steps up to him first. */
	constexpr float StepUp = 270.f;

	void Lozenge(UCanvas* Canvas, const FVector2D& Middle, float Side, const FLinearColor& Colour)
	{
		FCanvasTileItem T(Middle - FVector2D(Side * 0.5f), FVector2D(Side), Colour);
		T.BlendMode = SE_BLEND_Translucent;
		T.PivotPoint = FVector2D(0.5f, 0.5f);
		T.Rotation = FRotator(0.f, 45.f, 0.f);
		Canvas->DrawItem(T);
	}
	FLinearColor Amber(float A) { return DHCombatDraw::Hex(TEXT("D9A23A"), A); }
	FLinearColor Pale(float A) { return DHCombatDraw::Hex(TEXT("F7E3AE"), A); }
	/** The strip lies on sand as often as not: amber would be lost there. */
	FLinearColor Teal(float A) { return DHCombatDraw::Hex(TEXT("2E8C92"), A); }
	FLinearColor Foam(float A) { return DHCombatDraw::Hex(TEXT("8FD3CB"), A); }

	/** The key to press, as a thing one knows at a glance: a mouse with that button lit, or a cap with its letter. Middle of its lower edge at Foot.
	 *  U: a pixel of a picture 900 high. */
	void Press(UCanvas* Canvas, const FVector2D& Foot, EDHAct Act, float U)
	{
		using namespace DHCombatDraw;
		const FKey Key = FDHKeys::Of(Act).Now.Key[0];
		const bool bLeft = Key == EKeys::LeftMouseButton, bRight = Key == EKeys::RightMouseButton, bWheel = Key == EKeys::MiddleMouseButton;
		if (bLeft || bRight || bWheel)
		{
			const FVector2D Size(24.f * U, 33.f * U), At = Foot - FVector2D(Size.X * 0.5f, Size.Y);
			// round enough at this size: three boxes, each a little narrower and longer than the one before
			const auto Body = [&](float Grow, const FLinearColor& Colour)
			{
				Box(Canvas, At + FVector2D(-Grow, 5.f * U - Grow), FVector2D(Size.X + Grow * 2.f, Size.Y - 11.f * U + Grow * 2.f), Colour);
				Box(Canvas, At + FVector2D(2.f * U - Grow, 2.f * U - Grow), FVector2D(Size.X - 4.f * U + Grow * 2.f, Size.Y - 5.f * U + Grow * 2.f), Colour);
				Box(Canvas, At + FVector2D(5.f * U - Grow, -Grow), FVector2D(Size.X - 10.f * U + Grow * 2.f, Size.Y + Grow * 2.f), Colour);
			};
			Body(2.5f * U, Ink());
			Body(0.f, Paper());
			const float Half = Size.X * 0.5f, Deep = 14.f * U;
			if (!bWheel)
			{
				const float X = bLeft ? 0.f : Half;
				Box(Canvas, At + FVector2D(X + (bLeft ? 2.f * U : 0.f), 2.f * U), FVector2D(Half - 2.f * U, Deep - 2.f * U), Red());
				Box(Canvas, At + FVector2D(X + (bLeft ? 5.f * U : 0.f), 0.f), FVector2D(Half - 5.f * U, 2.f * U), Red());
			}
			Box(Canvas, At + FVector2D(0.f, Deep), FVector2D(Size.X, 2.f * U), Ink());
			Box(Canvas, At + FVector2D(Half - U, 0.f), FVector2D(2.f * U, Deep), Ink());
			Box(Canvas, At + FVector2D(Half - 2.5f * U, 4.f * U), FVector2D(5.f * U, 7.f * U), bWheel ? Red() : Ink());
			return;
		}
		const FText Word = FDHKeys::Label(Act);
		const FSlateFontInfo Font = Type("Bold", 13.f * U);
		const FVector2D Text = Measure(Word, Font), Size(FMath::Max(Text.X + 14.f * U, 28.f * U), 28.f * U), At = Foot - FVector2D(Size.X * 0.5f, Size.Y);
		Box(Canvas, At - FVector2D(2.5f * U), Size + FVector2D(5.f * U), Ink());
		Box(Canvas, At, Size, Paper());
		Box(Canvas, At + FVector2D(0.f, Size.Y - 4.f * U), FVector2D(Size.X, 4.f * U), Red());
		Write(Canvas, At + FVector2D(Size.X * 0.5f, (Size.Y - 4.f * U - Text.Y) * 0.5f), Word, Font, Ink(), 0.5f);
	}
}

UDHMomentumSubsystem* UDHMomentumSubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHMomentumSubsystem>() : nullptr;
}

UDHMomentumSubsystem* UDHMomentumSubsystem::Of(const AActor* Who)
{
	return Who && FDHState::OnFoot(Who) == Who ? Get(Who) : nullptr;
}

void UDHMomentumSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	FDHCatalogue::Read(TEXT("momentum.json"), FDHMomentumRules::StaticStruct(), &Rules);
	HudHandle = AHUD::OnHUDPostRender.AddUObject(this, &UDHMomentumSubsystem::OnHud);
}

void UDHMomentumSubsystem::Deinitialize()
{
	AHUD::OnHUDPostRender.Remove(HudHandle);
	Watch(nullptr);
	Super::Deinitialize();
}

// ---------------------------------------------------------------------------------------------- what is said to it
void UDHMomentumSubsystem::Feed(const AActor* Who, EDHFeat Feat, FName Move, AActor* On)
{
	if (UDHMomentumSubsystem* M = Of(Who))
	{
		M->Done(Feat, Move);
	}
}

float UDHMomentumSubsystem::Share(const AActor* Who)
{
	const UDHMomentumSubsystem* M = Of(Who);
	return M ? M->Amount : 0.f;
}

bool UDHMomentumSubsystem::IsFull(const AActor* Who)
{
	const UDHMomentumSubsystem* M = Of(Who);
	return M && M->Amount >= 1.f;
}

bool UDHMomentumSubsystem::Spend(const AActor* Who, AActor* On)
{
	UDHMomentumSubsystem* M = Of(Who);
	if (!M || M->Amount < 1.f)
	{
		return false;
	}
	M->Amount = 0.f;
	M->Links = 0;
	M->SinceSpent = 0.f;
	M->Marked = nullptr;
	M->OnSpent.Broadcast(const_cast<AActor*>(Who), On);
	return true;
}

ACharacter* UDHMomentumSubsystem::Choose(ACharacter* Her, const AActor* First, bool bBeyond)
{
	const FVector Here = Her->GetActorLocation(), Way = Her->GetActorForwardVector();
	ACharacter* Best = nullptr;
	float Least = TNumericLimits<float>::Max();
	for (TActorIterator<ACharacter> It(Her->GetWorld()); It; ++It)
	{
		const FVector To = It->GetActorLocation() - Here;
		if (*It == Her || To.SizeSquared2D() > FMath::Square(bBeyond ? DHMomentumLocal::StepUp : DHMomentumLocal::Reach))
		{
			continue;
		}
		// whoever she looks at, unless the one she has chosen is there
		const float Score = To.Size2D() * (1.6f - (To.GetSafeNormal2D() | Way)) - (*It == First ? 1000.f : 0.f);
		if (Score >= Least)
		{
			continue;
		}
		// for a step she has to be turned to him, on the same ground
		if (bBeyond ? (To.GetSafeNormal2D() | Way) > 0.5f && FMath::Abs(To.Z) < 60. && UDHGrappleSubsystem::Endable(Her, *It) : UDHGrappleSubsystem::Finish(Her, *It, true))
		{
			Least = Score;
			Best = *It;
		}
	}
	return Best;
}

ACharacter* UDHMomentumSubsystem::Beyond(ACharacter* Who, const AActor* First)
{
	ACharacter* Him = IsFull(Who) && !Choose(Who, First) ? Choose(Who, First, true) : nullptr;
	if (UDHMomentumSubsystem* M = Him ? Of(Who) : nullptr)
	{
		M->Caught = Him;
		M->CaughtAgo = 0.f;
	}
	return Him;
}

bool UDHMomentumSubsystem::IsCaught(const AActor* Him)
{
	const UDHMomentumSubsystem* M = Get(Him);
	return M && Him && M->CaughtAgo < 0.8f && M->Caught.Get() == Him;
}

bool UDHMomentumSubsystem::Finisher(ACharacter* Who, AActor* At)
{
	ACharacter* Him = IsFull(Who) ? Choose(Who, At) : nullptr;
	return Him && UDHGrappleSubsystem::Finish(Who, Him, false) && Spend(Who, Him);
}

void UDHMomentumSubsystem::Mark(const AActor* Who, AActor* On)
{
	if (UDHMomentumSubsystem* M = On ? Of(Who) : nullptr)
	{
		M->Marked = On;
		M->SinceMark = 0.f;
	}
}

void UDHMomentumSubsystem::Done(EDHFeat Feat, FName Move)
{
	float Worth = 0.f;
	if (Feat == EDHFeat::Blow)
	{
		const bool bSame = Blows.Contains(Move);
		Links = bSame || SinceBlow > Rules.Chain ? 0 : Links + 1;
		Worth = bSame ? Rules.Blow * Rules.Same : FMath::Min(Rules.Blow + Rules.Vary * Links, Rules.Most);
		Blows.Add(Move);
		while (Blows.Num() > FMath::Max(Rules.Memory, 0))
		{
			Blows.RemoveAt(0);
		}
		SinceBlow = 0.f;
	}
	else
	{
		const float Full[] = {0.f, Rules.Dodge, Rules.Counter, Rules.Disarm, Rules.Grapple, Rules.Environment};
		// a dodge is a dodge whatever it was that missed her; of the others each kind counts for itself
		const FName Key = Feat == EDHFeat::Dodge ? FName(TEXT("Dodge")) : Move;
		int32 Times = 0;
		for (const FName& F : Feats)
		{
			Times += F == Key;
		}
		Worth = Full[static_cast<int32>(Feat)] * FMath::Pow(Rules.Again, static_cast<float>(Times));
		Feats.Add(Key);
		while (Feats.Num() > DHMomentumLocal::Back)
		{
			Feats.RemoveAt(0);
		}
	}
	++Counts[static_cast<int32>(Feat)];
	Idle = 0.f;
	const bool bWas = Amount >= 1.f;
	Amount = FMath::Min(Amount + Worth, 1.f);
	if (Amount > 0.999f)
	{
		Amount = 1.f;
		SinceFull = bWas ? SinceFull : 0.f;
	}
}

void UDHMomentumSubsystem::SetAmount(float To)
{
	SinceFull = To >= 1.f && Amount < 1.f ? 0.f : SinceFull;
	Amount = FMath::Clamp(To, 0.f, 1.f);
	Idle = 0.f;
}

FString UDHMomentumSubsystem::Report() const
{
	return FString::Printf(TEXT("%.3f, idle %.1f s, chain %d | blows %d, dodges %d, counters %d, disarms %d, holds %d, places %d%s"), Amount, Idle, Links,
		Counts[0], Counts[1], Counts[2], Counts[3], Counts[4], Counts[5], SinceMark < 0.2f && Marked.IsValid() ? TEXT(" | somebody is marked") : TEXT(""));
}

// ---------------------------------------------------------------------------------------------- what she loses
void UDHMomentumSubsystem::Watch(UDHVitalsComponent* Hers)
{
	if (Vitals.Get() == Hers)
	{
		return;
	}
	if (Vitals.IsValid())
	{
		Vitals->OnHit.RemoveDynamic(this, &UDHMomentumSubsystem::Struck);
	}
	Vitals = Hers;
	if (Hers)
	{
		Hers->OnHit.AddUniqueDynamic(this, &UDHMomentumSubsystem::Struck);
	}
}

void UDHMomentumSubsystem::Struck(const FDHHit& Hit, EDHReaction Reaction)
{
	if (Hit.bBlocked || Hit.bParried)
	{
		return;
	}
	const float Takes = Reaction == EDHReaction::Knockdown ? Rules.Fall : Reaction == EDHReaction::Stagger ? Rules.Stagger : Reaction == EDHReaction::Flinch ? Rules.Flinch : 0.f;
	Amount = FMath::Max(Amount - Takes * (Hit.Kind == EDHHitKind::Bullet ? Rules.Bullet : 1.f), 0.f);
	Links = Takes > 0.f ? 0 : Links;
}

void UDHMomentumSubsystem::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	// in a machine there is nothing to watch: what she had sinks as it would anyway
	ADHAvocet* Her = FDHState::OnFoot(this);
	if (Her || !Vitals.IsValid())
	{
		Watch(Her ? Her->Vitals.Get() : nullptr);
	}
	// with somebody in her hands nothing sinks
	const UDHCombatComponent* State = Her ? Her->Combat.Get() : nullptr;
	Idle += State && State->IsPaired() ? 0.f : DeltaSeconds;
	AskedAgo += DeltaSeconds;
	CaughtAgo += DeltaSeconds;
	if (Her && Amount >= 1.f)
	{
		// ten times a second is soon enough, and in between the mark stays on him
		if (AskedAgo > 0.1f)
		{
			AskedAgo = 0.f;
			const AActor* First = Her->Fight ? Her->Fight->GetAim() : nullptr;
			ACharacter* Near = Choose(Her, First);
			Marked = Near ? Near : Choose(Her, First, true);
		}
		SinceMark = Marked.IsValid() ? 0.f : SinceMark;
	}
	SinceBlow += DeltaSeconds;
	SinceMark += DeltaSeconds;
	SinceFull += DeltaSeconds;
	SinceSpent += DeltaSeconds;
	if (Vitals.IsValid() && !Vitals->IsAlive())
	{
		Amount = 0.f;
		Blows.Reset();
		Feats.Reset();
		Links = 0;
	}
	else if (Idle > (Amount >= 1.f ? Rules.RestFull : Rules.Rest))
	{
		Amount = FMath::Max(Amount - Rules.Sink * DeltaSeconds, 0.f);
	}
	if (Idle > Rules.RestFull)
	{
		Blows.Reset();
		Feats.Reset();
	}
}

// ---------------------------------------------------------------------------------------------- what is seen of it
void UDHMomentumSubsystem::OnHud(AHUD* Hud, UCanvas* Canvas)
{
	using namespace DHCombatDraw;
	using namespace DHMomentumLocal;
	const ADHAvocet* Her = FDHState::OnFoot(this);
	if (!Hud || !Canvas || !Her || Hud->GetWorld() != GetWorld() || Hud->GetOwningPlayerController() != Her->GetController() || UDHTitleSubsystem::Covers(GetWorld()))
	{
		return;
	}
	const float Dt = FMath::Min(GetWorld()->GetDeltaSeconds(), 0.05f), K = Canvas->SizeY / 900.f, Now = GetWorld()->GetTimeSeconds();
	const bool bFull = Amount >= 1.f;
	Seen = FMath::FInterpConstantTo(Seen, Amount > 0.f || SinceSpent < 0.6f ? 1.f : 0.f, Dt, 3.f);
	Shown = Amount < Shown ? FMath::Max(Shown - Dt * 1.4f, Amount) : FMath::FInterpTo(Shown, Amount, Dt, 9.f);
	if (Seen > 0.01f)
	{
		// right under her health, a third as high
		const FVector2D At(48.f * K, Canvas->SizeY - 40.f * K), Size(250.f * K, 5.f * K);
		const float Edge = FMath::Max(FMath::RoundToFloat(1.3f * K), 1.f), Light = bFull ? 0.5f + 0.5f * FMath::Sin(Now * 5.f) : 0.f;
		Box(Canvas, At - FVector2D(Edge), Size + FVector2D(Edge * 2.f), Ink(0.85f * Seen));
		if (Amount > Shown)
		{
			// what has just been won, pale, before the strip has caught up with it
			Box(Canvas, At, FVector2D(Size.X * Amount, Size.Y), Pale(0.75f * Seen));
		}
		Box(Canvas, At, FVector2D(Size.X * Shown, Size.Y), FMath::Lerp(Teal(Seen), Foam(Seen), Light * 0.75f));
		// at its end the lozenge that will hang over whoever can be finished
		const FVector2D End = At + FVector2D(Size.X + 11.f * K, Size.Y * 0.5f);
		const float Side = (bFull ? 10.5f + 6.f * FMath::Square(FMath::Clamp(1.f - SinceFull / 0.35f, 0.f, 1.f)) : 6.5f) * K;
		Lozenge(Canvas, End, Side + Edge * 2.f, Ink(0.85f * Seen));
		Lozenge(Canvas, End, Side, bFull ? Amber(Seen) : Paper(0.25f * Seen));
		if (bFull)
		{
			Lozenge(Canvas, End, Side * (0.35f + 0.2f * Light), Pale(Seen));
		}
	}
	const AActor* Him = SinceMark < 0.12f && bFull ? Marked.Get() : nullptr;
	if (Him)
	{
		const ACharacter* C = Cast<ACharacter>(Him);
		const float High = C ? C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 24.f : 110.f;
		const FVector P = Canvas->Project(Him->GetActorLocation() + FVector(0., 0., High));
		if (P.Z > 0.)
		{
			const float Side = (13.f + 1.6f * FMath::Sin(Now * 7.f)) * K;
			Lozenge(Canvas, FVector2D(P), Side + 5.f * K, Ink(0.9f));
			Lozenge(Canvas, FVector2D(P), Side, Amber(1.f));
			Lozenge(Canvas, FVector2D(P), Side * 0.45f, Pale(1.f));
			Press(Canvas, FVector2D(P) - FVector2D(0., Side + 5.f * K), EDHAct::Heavy, K * 0.9f);
		}
	}
	// both have hold of his gun, and now is the moment: half a second, so it comes in large and stands where they pull
	const ACharacter* Holder = UDHGrappleSubsystem::Winnable(Her);
	WinFor = Holder ? WinFor + Dt : 0.f;
	if (Holder && Holder->GetMesh())
	{
		const FVector P = Canvas->Project(Holder->GetMesh()->GetSocketLocation(TEXT("hand_r")));
		if (P.Z > 0.)
		{
			const float Come = FMath::Clamp(1.f - WinFor / 0.12f, 0.f, 1.f), U = K * (1.5f + 0.9f * FMath::Square(Come));
			const FVector2D Foot = FVector2D(P) - FVector2D(0., 26.f * K);
			Lozenge(Canvas, FVector2D(P) - FVector2D(0., 12.f * K), 21.f * K, Ink(0.9f));
			Lozenge(Canvas, FVector2D(P) - FVector2D(0., 12.f * K), 15.f * K, Amber(1.f));
			Press(Canvas, Foot, EDHAct::Strike, U);
		}
	}
}
