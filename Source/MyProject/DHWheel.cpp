#include "DHWheel.h"

#include "DHArmsComponent.h"
#include "DHAvocet.h"
#include "DHDragonsFire.h"
#include "DHGunComponent.h"
#include "DHKeys.h"
#include "DHPaper.h"
#include "DHTitleSubsystem.h"
#include "DHWatchSubsystem.h"
#include "DHWeaponData.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "Rendering/DrawElements.h"
#include "Widgets/SLeafWidget.h"

#define LOCTEXT_NAMESPACE "DHWheel"

// ---------------------------------------------------------------------------------------------- how it is drawn
namespace DHUi
{
class SDHWheel : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SDHWheel) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UDHWheelSubsystem>, Owner)
	SLATE_END_ARGS()

	void Construct(const FArguments& Args)
	{
		Owner = Args._Owner;
		SetVisibility(EVisibility::HitTestInvisible);
	}
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(100.0); }

	/** An open hand in ink and paper: it stands for carrying nothing. */
	static void Hand(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2f& Mid, float Side, const FLinearColor& Line, const FLinearColor& Skin)
	{
		// each finger from the palm to its tip and the thumb, in parts of the square; then the palm as three broad strokes
		static const FVector2f Bones[8][2] = {
			{FVector2f(-0.17f, 0.04f), FVector2f(-0.22f, -0.23f)}, {FVector2f(-0.06f, 0.f), FVector2f(-0.075f, -0.35f)}, {FVector2f(0.05f, 0.f), FVector2f(0.07f, -0.33f)},
			{FVector2f(0.15f, 0.04f), FVector2f(0.205f, -0.20f)}, {FVector2f(-0.12f, 0.26f), FVector2f(-0.34f, 0.08f)},
			{FVector2f(-0.12f, 0.08f), FVector2f(-0.08f, 0.32f)}, {FVector2f(0.f, 0.06f), FVector2f(0.f, 0.34f)}, {FVector2f(0.11f, 0.08f), FVector2f(0.07f, 0.32f)}};
		for (int32 Pass = 0; Pass < 2; ++Pass)
		{
			const FLinearColor& C = Pass ? Skin : Line;
			for (int32 I = 0; I < 8; ++I)
			{
				const float Thick = ((I < 5 ? 0.092f : 0.14f) + (Pass ? 0.f : 0.06f)) * Side;
				const FVector2f From = Mid + Bones[I][0] * Side, To = Mid + Bones[I][1] * Side;
				// round pieces close together: a line of the same width comes out thinner than its round ends
				for (int32 S = 0; S <= 9; ++S)
				{
					DHSheet::Disc(Out, Layer + Pass, Geo, FMath::Lerp(From, To, S / 9.f), Thick * 0.5f, C, C);
				}
			}
		}
	}

	virtual int32 OnPaint(const FPaintArgs&, const FGeometry& Geo, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const override
	{
		using namespace DHSheet;
		const UDHWheelSubsystem* W = Owner.Get();
		const float A = W ? W->GetShow() : 0.f;
		if (A <= 0.f || W->GetEntries().IsEmpty())
		{
			return Layer;
		}
		const TArray<FDHWheelEntry>& All = W->GetEntries();
		const FVector2f S = Geo.GetLocalSize();
		const float U = S.Y / 1080.f, K = U * (0.88f + 0.12f * A);
		const FVector2f Mid(S.X - 196.f * U, S.Y - 372.f * U);
		const float Rim = 132.f * K, Hub = 58.f * K, Half = (Rim + Hub) * 0.5f;
		const auto Fade = [A](FLinearColor C, float By = 1.f) { C.A *= A * By; return C; };
		const auto Way = [](float Deg) { return FVector2f(FMath::Cos(FMath::DegreesToRadians(Deg)), FMath::Sin(FMath::DegreesToRadians(Deg))); };

		// the paper, and its shadow
		Disc(Out, Layer, Geo, Mid + FVector2f(5.f, 7.f) * K, Rim + 5.f * K, Fade(FLinearColor(0.02f, 0.012f, 0.008f), 0.34f), Fade(FLinearColor(0.02f, 0.012f, 0.008f), 0.34f));
		Disc(Out, Layer + 1, Geo, Mid, Rim, Fade(Paper(), 0.96f), Fade(Light(), 0.96f));

		const int32 N = All.Num();
		const float Step = 360.f / N;
		// the mark slides along the dial; what it lies on is taken when the wheel is pressed
		const float On = -90.f + W->GetSlide() * Step, Wide = FMath::Min(Step, 74.f) * 0.5f;
		Wedge(Out, Layer + 2, Geo, Mid, Hub, Rim + 7.f * K, On - Wide, On + Wide, Fade(FMath::Lerp(Red(), Brass(), W->GetFlash())));

		for (int32 I = 0; I < N; ++I)
		{
			const FDHWheelEntry& E = All[I];
			const float At = -90.f + I * Step;
			if (N > 1)
			{
				const FVector2f D = Way(At + Step * 0.5f);
				// a heavier stroke where one kind of weapon ends and the next begins
				const bool bKind = All[(I + 1) % N].Kind != E.Kind;
				FSlateDrawElement::MakeLines(Out, Layer + 3, Geo.ToPaintGeometry(), TArray<FVector2f>{Mid + D * Hub, Mid + D * Rim}, ESlateDrawEffect::None, Fade(Ink(), bKind ? 0.75f : 0.28f), true, (bKind ? 2.f : 1.2f) * K);
			}
			const bool bMarked = I == W->GetMarked();
			const float Side = FMath::Min(62.f, 440.f / FMath::Max(N, 1)) * (bMarked ? 1.16f : 1.f) * K;
			const FVector2f P = Mid + Way(At) * Half;
			if (E.Slot == UDHWheelSubsystem::Hands)
			{
				Hand(Out, Layer + 4, Geo, P, Side * 0.92f, Fade(Ink(), bMarked ? 1.f : 0.86f), Fade(Light()));
			}
			else if (E.Icon)
			{
				FSlateDrawElement::MakeBox(Out, Layer + 4, Geo.ToPaintGeometry(FVector2f(Side, Side), FSlateLayoutTransform(P - FVector2f(Side * 0.5f, Side * 0.5f))), E.Icon, ESlateDrawEffect::None, Fade(FLinearColor::White, bMarked ? 1.f : 0.86f));
			}
			if (E.bInHand)
			{
				Disc(Out, Layer + 5, Geo, Mid + Way(At) * (Rim - 9.f * K), 4.5f * K, Fade(Ink()), Fade(Ink()));
			}
		}
		Ring(Out, Layer + 6, Geo, Mid, Rim, Fade(Ink()), 3.6f * K);
		Disc(Out, Layer + 6, Geo, Mid, Hub, Fade(Light()), Fade(Light()));
		Ring(Out, Layer + 7, Geo, Mid, Hub, Fade(Ink()), 2.6f * K);

		// the middle shows what is marked, larger
		const FDHWheelEntry& Now = All[FMath::Clamp(W->GetMarked(), 0, N - 1)];
		if (Now.Slot == UDHWheelSubsystem::Hands)
		{
			Hand(Out, Layer + 8, Geo, Mid, 88.f * K, Fade(Ink()), Fade(Paper()));
		}
		else if (Now.Icon)
		{
			const float Side = 100.f * K;
			FSlateDrawElement::MakeBox(Out, Layer + 8, Geo.ToPaintGeometry(FVector2f(Side, Side), FSlateLayoutTransform(Mid - FVector2f(Side * 0.5f, Side * 0.5f))), Now.Icon, ESlateDrawEffect::None, Fade(FLinearColor::White));
		}

		// and a strip under it says what it is
		const FVector2f Box(304.f * K, 84.f * K), Top(Mid.X - Box.X * 0.5f, Mid.Y + Rim + 14.f * K);
		const auto Slab = [&](const FVector2f& From, const FVector2f& Size, const FLinearColor& C, int32 Up)
		{
			FSlateDrawElement::MakeBox(Out, Layer + Up, Geo.ToPaintGeometry(Size, FSlateLayoutTransform(From)), Flat(), ESlateDrawEffect::None, C);
		};
		Slab(Top + FVector2f(4.f, 5.f) * K, Box, Fade(FLinearColor(0.02f, 0.012f, 0.008f), 0.3f), 8);
		Slab(Top, Box, Fade(Paper(), 0.96f), 9);
		const TArray<FVector2f> Edge = {Top, Top + FVector2f(Box.X, 0), Top + Box, Top + FVector2f(0, Box.Y), Top};
		FSlateDrawElement::MakeLines(Out, Layer + 10, Geo.ToPaintGeometry(), Edge, ESlateDrawEffect::None, Fade(Ink()), true, 2.6f * K);
		const TSharedRef<FSlateFontMeasure> Rule = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
		const auto Write = [&](const FText& T, const ANSICHAR* Face, float Size, float Y, const FLinearColor& C)
		{
			FSlateFontInfo F = Font(Face, FMath::RoundToInt(Size));
			FVector2f Long = FVector2f(Rule->Measure(T, F)) * K / U;
			const float Fit = FMath::Min(1.f, (Box.X - 20.f * K) / FMath::Max(Long.X, 1.f)) * K / U;
			Long = FVector2f(Rule->Measure(T, F)) * Fit;
			FSlateDrawElement::MakeText(Out, Layer + 11, Geo.ToPaintGeometry(FVector2f(Long / Fit), FSlateLayoutTransform(Fit, FVector2f(Mid.X - Long.X * 0.5f, Top.Y + Y * K))), T, F, ESlateDrawEffect::None, C);
		};
		Write(Now.Name, "Bold", 17.f * U, 7.f, Fade(Ink()));
		Write(Now.Line, "Regular", 12.5f * U, 35.f, Fade(Soft()));
		const bool bNone = Now.Slot == UDHWheelSubsystem::Hands;
		Write(Now.bInHand ? (bNone ? LOCTEXT("Bare", "Hands are free") : LOCTEXT("InHand", "In hand")) : FText::Format(bNone ? LOCTEXT("PutAway", "{0}: put everything away") : LOCTEXT("Press", "{0}: take it in hand"), FDHKeys::Label(EDHAct::TakeArm)), "Bold", 11.f * U, 58.f, Fade(Now.bInHand ? Green() : Red()));
		return Layer + 12;
	}

private:
	TWeakObjectPtr<UDHWheelSubsystem> Owner;
};
}

// ---------------------------------------------------------------------------------------------- what it does
UDHWheelSubsystem* UDHWheelSubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHWheelSubsystem>() : nullptr;
}

void UDHWheelSubsystem::Deinitialize()
{
	Away();
	Super::Deinitialize();
}

void UDHWheelSubsystem::Away()
{
	if (Face.IsValid() && GetWorld() && GetWorld()->GetGameViewport())
	{
		GetWorld()->GetGameViewport()->RemoveViewportWidgetContent(Face.ToSharedRef());
	}
	Face.Reset();
	bUp = false;
	Show = 0.f;
}

void UDHWheelSubsystem::Read()
{
	const int32 Was = Entries.IsValidIndex(Marked) ? Entries[Marked].Slot : Hands;
	Entries.Reset();
	ADHAvocet* A = Who.Get();
	UDHWatchSubsystem* Art = UDHWatchSubsystem::Get(this);
	if (!A || !Art)
	{
		return;
	}
	const bool bDragon = IsValid(A->GetDragon());
	static const FText Kinds[] = {LOCTEXT("Pistol", "Pistol"), LOCTEXT("Rifle", "Rifle"), LOCTEXT("Firearm", "Firearm"), LOCTEXT("Melee", "Close combat"), LOCTEXT("Special", "Special")};
	FDHWheelEntry Bare;
	Bare.Slot = Hands;
	Bare.Kind = -1;
	Bare.Name = LOCTEXT("Hands", "Empty hands");
	Bare.Line = bRiding ? LOCTEXT("HandsRide", "Both hands on the bars") : LOCTEXT("HandsLine", "Everything put away. Fists and feet");
	Bare.Icon = Art->Icon(TEXT("Hands"));
	Bare.bInHand = A->Arms->GetWanted() == INDEX_NONE && !bDragon;
	Entries.Add(Bare);
	for (int32 I = 0; I < A->Arms->Carried.Num(); ++I)
	{
		const UDHWeaponData* D = A->Arms->Carried[I];
		if (!D || (bRiding && !D->bGun))
		{
			continue;
		}
		FDHWheelEntry E;
		E.Slot = I;
		E.Kind = FMath::Clamp(static_cast<int32>(D->Kind), 0, 4);
		E.KindName = Kinds[E.Kind];
		E.Name = D->DisplayName;
		E.Icon = Art->Icon(D->GetFName());
		E.bInHand = A->Arms->GetWanted() == I && !bDragon;
		if (A->Gun->Count(I, E.Loaded, E.Spare))
		{
			const FText Harm = D->Pellets > 1 ? FText::Format(LOCTEXT("Many", "{0} \x00d7 {1}"), D->Pellets, FMath::RoundToInt(D->Damage)) : FText::AsNumber(FMath::RoundToInt(D->Damage));
			E.Line = FText::Format(LOCTEXT("GunLine", "{0}   \x2022   damage {1}   \x2022   {2} / {3}"), E.KindName, Harm, E.Loaded, E.Spare);
		}
		else
		{
			E.Line = FText::Format(LOCTEXT("BladeLine", "{0}   \x2022   strikes, sweeps and guards"), E.KindName);
		}
		Entries.Add(E);
	}
	if (A->bKeepsDragon && !bRiding)
	{
		FDHWheelEntry E;
		E.Slot = Dragon;
		E.Kind = 4;
		E.KindName = Kinds[4];
		E.Name = LOCTEXT("Dragon", "Dragon\u2019s Fire");
		E.Line = FText::Format(LOCTEXT("DragonLine", "{0}   \x2022   one great shot, then it has to cool"), E.KindName);
		E.Icon = Art->Icon(TEXT("DA_DragonsFire"));
		E.bInHand = bDragon;
		Entries.Add(E);
	}
	// kinds stand together, in the order pistols, rifles, other firearms, close combat, special
	Entries.StableSort([](const FDHWheelEntry& X, const FDHWheelEntry& Y) { return X.Kind < Y.Kind; });
	const int32 Same = Entries.IndexOfByPredicate([Was](const FDHWheelEntry& E) { return E.Slot == Was; });
	Marked = FMath::Max(Same, 0);
}

void UDHWheelSubsystem::Turn(int32 Step)
{
	UGameViewportClient* V = GetWorld()->GetGameViewport();
	if (!Who.IsValid() || !V)
	{
		return;
	}
	Read();
	if (!bUp)
	{
		// it comes out on what she holds, and the first notch already moves the mark on
		const int32 Held = Entries.IndexOfByPredicate([](const FDHWheelEntry& E) { return E.bInHand; });
		Marked = FMath::Max(Held, 0);
		Slide = Marked;
		bUp = true;
		if (!Face.IsValid())
		{
			Face = SNew(DHUi::SDHWheel).Owner(this);
			V->AddViewportWidgetContent(Face.ToSharedRef(), 6);
		}
	}
	const int32 N = Entries.Num();
	if (Step != 0 && N > 1)
	{
		Marked = ((Marked + Step) % N + N) % N;
		if (const UDHWatchSubsystem* Art = UDHWatchSubsystem::Get(this))
		{
			Art->Sound(TEXT("SW_DH_PenTick"), 0.35f);
		}
	}
	Left = 2.4f;
	Flash = 0.f;
}

void UDHWheelSubsystem::Take()
{
	if (!bUp)
	{
		Turn(0);
		return;
	}
	ADHAvocet* A = Who.Get();
	if (!A || !Entries.IsValidIndex(Marked))
	{
		return;
	}
	const int32 Slot = Entries[Marked].Slot;
	if (Slot == Dragon)
	{
		A->TakeDragon(true);
	}
	else
	{
		A->TakeDragon(false);
		A->Arms->Draw(Slot);
	}
	Flash = 1.f;
	Left = 0.45f;
	Read();
}

void UDHWheelSubsystem::Listen(APlayerController* Player, ADHAvocet* Her, bool bSaddle)
{
	if (!Player || !Her)
	{
		return;
	}
	if (Who != Her || bRiding != bSaddle)
	{
		Away();
		Who = Her;
		bRiding = bSaddle;
	}
	Heard = 0.f;
	const int32 Step = (FDHKeys::Hit(Player, EDHAct::NextArm) ? 1 : 0) - (FDHKeys::Hit(Player, EDHAct::LastArm) ? 1 : 0);
	if (Step != 0)
	{
		Turn(Step);
	}
	if (FDHKeys::Hit(Player, EDHAct::TakeArm))
	{
		Take();
	}
}

void UDHWheelSubsystem::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Face.IsValid())
	{
		return;
	}
	// one slow frame is not the end of it
	Heard += FMath::Min(DeltaSeconds, 0.08f);
	Left -= FMath::Min(DeltaSeconds, 0.1f);
	if (Left <= 0.f || Heard > 0.25f || !Who.IsValid() || UDHTitleSubsystem::Covers(GetWorld()) || UDHWatchSubsystem::IsOpen(GetWorld()))
	{
		bUp = false;
	}
	else
	{
		Read();
	}
	Show = FMath::FInterpConstantTo(Show, bUp ? 1.f : 0.f, DeltaSeconds, bUp ? 11.f : 6.f);
	Flash = FMath::Max(Flash - DeltaSeconds * 2.6f, 0.f);
	// the short way round
	const float N = FMath::Max(Entries.Num(), 1);
	float Way = FMath::Fmod(Marked - Slide, N);
	Way += Way > N * 0.5f ? -N : Way < -N * 0.5f ? N : 0.f;
	Slide += Way * (1.f - FMath::Exp(-26.f * DeltaSeconds));
	if (!bUp && Show <= 0.f)
	{
		Away();
	}
}

FString UDHWheelSubsystem::Report() const
{
	FString S = bUp ? TEXT("up:") : TEXT("away:");
	for (int32 I = 0; I < Entries.Num(); ++I)
	{
		const FDHWheelEntry& E = Entries[I];
		S += FString::Printf(TEXT(" %s%s%s"), I == Marked ? TEXT(">") : TEXT(""), *E.Name.ToString(), E.bInHand ? TEXT("*") : TEXT(""));
	}
	return S;
}

#undef LOCTEXT_NAMESPACE
