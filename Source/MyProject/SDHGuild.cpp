#include "SDHGuild.h"

#include "DHKeys.h"
#include "DHMapSubsystem.h"
#include "DHPaper.h"
#include "DHWatchSubsystem.h"
#include "Rendering/DrawElements.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/Layout/SUniformGridPanel.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SLeafWidget.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "DHGuild"

namespace DHUi
{
using namespace DHSheet;

namespace DHGuildLook
{
	constexpr float WindowW = 1600.f, WindowH = 900.f;
	constexpr float SheetX = 110.f, SheetY = 40.f, SheetW = 1380.f, SheetH = 820.f;
}

/** A piece of the world's map with the city and the place on it. */
class SDHWhere : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SDHWhere) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UDHMapSubsystem>, Map)
		SLATE_ARGUMENT(FVector2D, At)
	SLATE_END_ARGS()
	void Construct(const FArguments& Args)
	{
		Map = Args._Map;
		At = Args._At;
		SetCanTick(false);
	}
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(210.0, 210.0); }
	virtual int32 OnPaint(const FPaintArgs&, const FGeometry& Geo, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool) const override
	{
		const UDHMapSubsystem* M = Map.Get();
		if (!M || !M->GetCity())
		{
			return Layer;
		}
		const FVector2D Size(Geo.GetLocalSize()), City = M->GetCity()->Center;
		const bool bNear = M->InCity(At);
		// both the city and the place in one picture, or the city alone when it is there
		const double Span = bNear ? 118000.0 : FMath::Max(FVector2D::Distance(At, City) * 1.35, 170000.0);
		const FVector2D Focus = bNear ? City : (City + At) * 0.5;
		const double K = Size.X / Span;
		const auto To = [&](const FVector2D& P) { return FVector2f(Size * 0.5 + (P - Focus) * K); };
		const FLinearColor Tint(1, 1, 1, Style.GetColorAndOpacityTint().A);
		const auto Box = [&](const FVector2f& P, const FVector2f& S, const FSlateBrush* B, const FLinearColor& C) { FSlateDrawElement::MakeBox(Out, Layer, Geo.ToPaintGeometry(S, FSlateLayoutTransform(P)), B, ESlateDrawEffect::None, C * Tint); };
		Out.PushClip(FSlateClippingZone(Geo));
		Box(FVector2f::ZeroVector, FVector2f(Size), Flat(), Wash());
		++Layer;
		Box(To(FVector2D(-UDHMapSubsystem::WorldHalf)), FVector2f(UDHMapSubsystem::WorldHalf * 2.0 * K), M->WorldSheet(), FLinearColor::White);
		++Layer;
		Box(To(City - FVector2D(UDHMapSubsystem::CityHalf)), FVector2f(UDHMapSubsystem::CityHalf * 2.0 * K), M->CitySheet(), FLinearColor::White);
		++Layer;
		const FVector2f P = To(At);
		Ring(Out, Layer, Geo, P, 13.f, Red().CopyWithNewOpacity(Tint.A), 2.5f);
		Disc(Out, Layer, Geo, P, 5.f, Red().CopyWithNewOpacity(Tint.A), Red().CopyWithNewOpacity(Tint.A));
		++Layer;
		const TArray<FVector2f> Edge = {FVector2f(1, 1), FVector2f(Size.X - 1, 1), FVector2f(Size.X - 1, Size.Y - 1), FVector2f(1, Size.Y - 1), FVector2f(1, 1)};
		FSlateDrawElement::MakeLines(Out, Layer, Geo.ToPaintGeometry(), Edge, ESlateDrawEffect::None, Ink() * Tint, true, 2.f);
		Out.PopClip();
		return Layer;
	}

private:
	TWeakObjectPtr<UDHMapSubsystem> Map;
	FVector2D At = FVector2D::ZeroVector;
};

/** Five small plates, as many of them red as the work is hard. */
static TSharedRef<SWidget> DHHard(int32 Level, float Size)
{
	TSharedRef<SHorizontalBox> H = SNew(SHorizontalBox);
	for (int32 I = 1; I <= 5; ++I)
	{
		H->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, Size * 0.4f, 0)
		[
			SNew(SBox).WidthOverride(Size).HeightOverride(Size)
			[
				SNew(SBorder).BorderImage(Flat()).BorderBackgroundColor(FSlateColor(Ink())).Padding(1.5f)
				[
					SNew(SImage).Image(Flat()).ColorAndOpacity(FSlateColor(I <= Level ? Red() : Light()))
				]
			]
		];
	}
	return H;
}

static FText DHFar(const UDHMissionSubsystem* Owner, const FVector2D& At)
{
	const UDHMapSubsystem* Map = UDHMapSubsystem::Get(Owner->GetWorld());
	const double M = Map ? FVector2D::Distance(At, Map->GetPlayer()) / 100.0 : 0.0;
	return M < 995.0 ? FText::Format(LOCTEXT("M", "{0} m"), FMath::RoundToInt(M / 10.0) * 10) : FText::Format(LOCTEXT("Km", "{0} km"), FText::AsNumber(FMath::RoundToDouble(M / 100.0) / 10.0));
}

void SDHGuild::Construct(const FArguments& Args)
{
	using namespace DHGuildLook;
	Owner = Args._Owner;
	const UDHWorldProgress* W = UDHWorldProgress::Get(Owner.Get());
	const UDHPlayerProgress* Me = UDHPlayerProgress::Get(Owner.Get());
	const int32 Standing = W ? W->Now().Standing.FindRef(TEXT("Guild")) : 0;
	int32 Next = 0;
	const FText Rank = UDHMissionSubsystem::Rank(Standing, Next);
	ChildSlot
	[
		SNew(SScaleBox).Stretch(EStretch::ScaleToFit).HAlign(HAlign_Center).VAlign(VAlign_Center)
		[
			SAssignNew(Whole, SBox).WidthOverride(WindowW).HeightOverride(WindowH).Padding(FMargin(SheetX, SheetY, WindowW - SheetX - SheetW, WindowH - SheetY - SheetH))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().Padding(48, 32, 48, 0)
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Bottom)[Words(LOCTEXT("Title", "Hunters' Guild"), 28, true)]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom).Padding(0, 0, 14, 5)[Words(Rank, 15, true)]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 10, 26, 0)
					[
						SNew(SBox).WidthOverride(130)[Gauge(Next > 0 ? float(Standing) / Next : 1.f)]
					]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom).Padding(0, 0, 0, 5)[Words(FText::Format(LOCTEXT("Marks", "{0} marks"), Me ? Me->Now().Marks : 0), 15, true, FSlateColor(Red()))]
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(48, 12, 48, 18)[Rule()]
				+ SVerticalBox::Slot().FillHeight(1.f).Padding(48, 0, 48, 0)
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().AutoWidth().Padding(0, 0, 40, 0)[SNew(SBox).WidthOverride(620)[SAssignNew(Board, SBox)]]
					+ SHorizontalBox::Slot().FillWidth(1.f)[SAssignNew(Detail, SBox)]
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(48, 10, 48, 0)[Rule()]
				+ SVerticalBox::Slot().AutoHeight().Padding(48, 10, 48, 24)
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().FillWidth(1.f)
					[
						Words(TAttribute<FText>::CreateLambda([this]
						{
							const int32 N = Owner.IsValid() ? Owner->Withheld() : 0;
							return N ? FText::Format(LOCTEXT("More", "{0} more {0}|plural(one=paper,other=papers) in the drawer, for people who have done these."), N) : FText::GetEmpty();
						}), 13, false, FSlateColor(Soft()))
					]
					+ SHorizontalBox::Slot().AutoWidth()[Words(LOCTEXT("Keys", "Arrows, Enter      Esc  leaves"), 13, false, FSlateColor(Soft()))]
				]
			]
		]
	];
	Whole->SetRenderOpacity(0.f);
	Build();
}

void SDHGuild::Tick(const FGeometry& Geo, const double Now, const float Delta)
{
	SCompoundWidget::Tick(Geo, Now, Delta);
	Shown = FMath::FInterpConstantTo(Shown, 1.f, Delta, 5.f);
	Whole->SetRenderOpacity(FMath::Clamp(Shown * 2.f - 1.f, 0.f, 1.f));
}

TSharedRef<SWidget> SDHGuild::Card(int32 Index)
{
	const FDHOffer& O = Offers[Index];
	const bool bMine = Owner->Active() == O.Def;
	const UDHWorldProgress* W = UDHWorldProgress::Get(Owner.Get());
	const int32 Done = W->Now().Missions.FindRef(O.Def->Id);
	const FText Foot = bMine ? LOCTEXT("Yours", "Taken on") : Done ? FText::Format(LOCTEXT("Done", "Done {0}|plural(one=once,other={0} times)"), Done) : !Owner->Lacks(*O.Def).IsEmpty() ? LOCTEXT("Later", "Not for you yet") : LOCTEXT("New", "Not done yet");
	return SNew(SButton).ButtonStyle(Bare()).ContentPadding(0).IsFocusable(false).Cursor(EMouseCursor::Hand)
		.RenderTransformPivot(FVector2D(0.5, 0.0)).RenderTransform(FSlateRenderTransform(FQuat2D(FMath::DegreesToRadians(float((Index * 7) % 5 - 2) * 0.45f))))
		.OnClicked_Lambda([this, Index] { Cursor == Index ? (void)0 : Choose(Index); return FReply::Handled(); })
		[
			SNew(SBox).WidthOverride(294).HeightOverride(178)
			[
				SNew(SBorder).BorderImage(Flat()).Padding(2)
				.BorderBackgroundColor_Lambda([this, Index] { return FSlateColor(Cursor == Index ? Red() : Ink().CopyWithNewOpacity(0.5f)); })
				[
					SNew(SBorder).BorderImage(Flat()).Padding(FMargin(18, 12, 16, 12))
					.BorderBackgroundColor_Lambda([this, Index] { return FSlateColor(Cursor == Index ? Light() : Paper()); })
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 0, 0, 5)
						[
							// the pin
							SNew(SBox).WidthOverride(12).HeightOverride(12)[SNew(SBorder).BorderImage(Flat()).BorderBackgroundColor(FSlateColor(Ink())).Padding(2)[SNew(SImage).Image(Flat()).ColorAndOpacity(FSlateColor(Brass()))]]
						]
						+ SVerticalBox::Slot().AutoHeight()[Words(FDHMissionBook::Get().CategoryName(O.Def->Category), 12, false, FSlateColor(Soft()))]
						+ SVerticalBox::Slot().FillHeight(1.f).Padding(0, 2, 0, 0)[Words(O.Def->Name, 19, true, FSlateColor(Ink()), true)]
						+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 7)[DHHard(O.Def->Level, 12.f)]
						+ SVerticalBox::Slot().AutoHeight()
						[
							SNew(SHorizontalBox)
							+ SHorizontalBox::Slot().FillWidth(1.f)[Words(Foot, 12, bMine, FSlateColor(bMine ? Red() : Soft()))]
							+ SHorizontalBox::Slot().AutoWidth()[Words(DHFar(Owner.Get(), O.As.At), 12, true)]
						]
					]
				]
			]
		];
}

void SDHGuild::Build()
{
	if (!Owner.IsValid())
	{
		return;
	}
	Offers = Owner->Offers();
	// what she has already taken on hangs first, wherever the rest of the board has got to
	if (const FDHMissionDef* D = Owner->Active())
	{
		Offers.RemoveAll([D](const FDHOffer& O) { return O.Def == D; });
		FDHOffer Mine;
		Mine.Def = D;
		Mine.As = Owner->Record();
		Offers.Insert(Mine, 0);
		if (Offers.Num() > FDHMissionBook::Get().Board)
		{
			Offers.Pop();
		}
	}
	Cursor = FMath::Clamp(Cursor, 0, FMath::Max(Offers.Num() - 1, 0));
	TSharedRef<SUniformGridPanel> Grid = SNew(SUniformGridPanel).SlotPadding(FMargin(0, 0, 16, 14));
	for (int32 I = 0; I < Offers.Num(); ++I)
	{
		Grid->AddSlot(I % 2, I / 2)[Card(I)];
	}
	Board->SetContent(SNew(SVerticalBox) + SVerticalBox::Slot().AutoHeight()[Grid]);
	BuildDetail();
}

void SDHGuild::BuildDetail()
{
	bSure = false;
	if (!Offers.IsValidIndex(Cursor))
	{
		Detail->SetContent(Words(LOCTEXT("Empty", "Nothing hangs here today."), 16));
		return;
	}
	const FDHOffer& O = Offers[Cursor];
	const FDHMissionDef& D = *O.Def;
	const bool bMine = Owner->Active() == O.Def, bBusy = Owner->Active() && !bMine;
	const FText Lacks = bMine ? FText::GetEmpty() : Owner->Lacks(D);
	FFormatNamedArguments Args;
	Args.Add(TEXT("place"), FText::FromString(O.As.Place.ToString().Left(1).ToUpper() + O.As.Place.ToString().RightChop(1)));
	TSharedRef<SVerticalBox> Steps = SNew(SVerticalBox);
	for (int32 I = 0; I < D.Steps.Num(); ++I)
	{
		const bool bPast = bMine && I < O.As.Step, bNow = bMine && I == O.As.Step;
		// an ambush is not announced
		const bool bTold = !(D.Steps[I].Kind == TEXT("Fell") && D.Steps[I].bHunts && I > 0 && D.Steps[I - 1].Kind == TEXT("Search")) || bPast || bNow;
		if (bTold)
		{
			Steps->AddSlot().AutoHeight().Padding(0, 0, 0, 5)
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 11, 0)[SNew(SBox).WidthOverride(8).HeightOverride(8)[SNew(SImage).Image(Flat()).ColorAndOpacity(FSlateColor(bNow ? Red() : bPast ? Soft().CopyWithNewOpacity(0.4f) : Ink()))]]
				+ SHorizontalBox::Slot().FillWidth(1.f)[Words(Owner->StepText(D, I, O.As.Place), 15, bNow, FSlateColor(bPast ? Soft() : Ink()), true)]
			];
		}
	}
	TSharedRef<SHorizontalBox> Pay = SNew(SHorizontalBox);
	const auto Add = [&Pay](TSharedRef<SWidget> W) { Pay->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 24, 0)[W]; };
	Add(Words(FText::Format(LOCTEXT("PMarks", "{0} marks"), D.Marks), 17, true, FSlateColor(Red())));
	Add(Words(FText::Format(LOCTEXT("PXp", "{0} experience"), D.Xp), 15));
	UDHWatchSubsystem* Watch = UDHWatchSubsystem::Get(Owner.Get());
	for (const TPair<FName, int32>& I : D.Items)
	{
		if (const FDHItemDef* Item = FDHCatalogue::Get().Item(I.Key))
		{
			Add(SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(SBox).WidthOverride(40).HeightOverride(40)[SNew(SScaleBox).Stretch(EStretch::ScaleToFit)[SNew(SImage).Image(Watch->Icon(I.Key))]]]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(6, 0, 0, 0)[Words(FText::Format(INVTEXT("{0} {1}"), I.Value, Item->Name), 14)]);
		}
	}
	const FDHFactionDef* Foe = FDHFactionBook::Get().Faction(D.Faction);
	TSharedRef<SHorizontalBox> Do = SNew(SHorizontalBox);
	if (bMine)
	{
		Do->AddSlot().AutoWidth().VAlign(VAlign_Center)[Plate(TAttribute<FText>::CreateLambda([this] { return bSure ? LOCTEXT("Sure", "Yes, hand it back") : LOCTEXT("Back", "Hand it back"); }), [this] { GiveUp(); }, true, LOCTEXT("R", "R"))];
	}
	else
	{
		Do->AddSlot().AutoWidth().VAlign(VAlign_Center)[Plate(LOCTEXT("Take", "Take it on"), [this] { Take(); }, !bBusy && Lacks.IsEmpty(), LOCTEXT("Enter", "Enter"))];
		if (!Lacks.IsEmpty())
		{
			Do->AddSlot().FillWidth(1.f).VAlign(VAlign_Center).Padding(18, 0, 0, 0)[Words(FText::Format(LOCTEXT("Wants", "Too much for you yet. The guild wants to see: {0}."), Lacks), 14, false, FSlateColor(Red()), true)];
		}
		else if (bBusy)
		{
			Do->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(18, 0, 0, 0)[Words(LOCTEXT("Busy", "One paper at a time. Finish yours, or hand it back."), 14, false, FSlateColor(Soft()))];
		}
	}
	Detail->SetContent(
		SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight()
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(1.f)
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()[Words(FDHMissionBook::Get().CategoryName(D.Category), 14, false, FSlateColor(Soft()))]
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 8)[Words(D.Name, 27, true, FSlateColor(Ink()), true)]
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 14)[DHHard(D.Level, 15.f)]
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 3)[Words(O.As.Place.IsEmpty() ? LOCTEXT("Desert", "The open desert") : FText::Format(INVTEXT("{place}"), Args), 15, true)]
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 3)[Words(FText::Format(LOCTEXT("FarOff", "{0} from here"), DHFar(Owner.Get(), O.As.At)), 14)]
				+ SVerticalBox::Slot().AutoHeight()[Words(Foe ? FText::Format(LOCTEXT("Against", "Against: {0}"), Foe->Name) : LOCTEXT("Nobody", "Nobody is expected to object."), 14)]
			]
			+ SHorizontalBox::Slot().AutoWidth().Padding(18, 0, 0, 0)[SNew(SBox).WidthOverride(210).HeightOverride(210)[SNew(SDHWhere).Map(UDHMapSubsystem::Get(Owner->GetWorld())).At(O.As.At)]]
		]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 16, 0, 16)[Words(FText::Format(D.Text, Args), 16, false, FSlateColor(Ink()), true)]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 10)[Rule()]
		+ SVerticalBox::Slot().AutoHeight()[Steps]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 8, 0, 12)[Rule()]
		+ SVerticalBox::Slot().AutoHeight()[Pay]
		+ SVerticalBox::Slot().FillHeight(1.f)
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 6)[Do]);
}

void SDHGuild::Choose(int32 Index)
{
	if (Offers.IsValidIndex(Index) && Index != Cursor)
	{
		Cursor = Index;
		if (UDHWatchSubsystem* W = UDHWatchSubsystem::Get(Owner.Get()))
		{
			W->Sound(TEXT("SW_DH_PenTick"), 0.5f);
		}
		BuildDetail();
	}
}

void SDHGuild::Take()
{
	if (Owner.IsValid() && Offers.IsValidIndex(Cursor) && !Owner->Active() && Owner->Lacks(*Offers[Cursor].Def).IsEmpty() && Owner->TakeOn(FDHOffer(Offers[Cursor])))
	{
		Close();
	}
}

void SDHGuild::GiveUp()
{
	if (!bSure)
	{
		bSure = true;
		return;
	}
	Owner->GiveUp();
	Cursor = 0;
	Build();
}

void SDHGuild::Close()
{
	// closing takes this widget away: it must last until the call is over
	const TSharedRef<SWidget> Keep = AsShared();
	if (UDHWatchSubsystem* W = UDHWatchSubsystem::Get(Owner.Get()))
	{
		W->CloseSheet();
	}
}

FReply SDHGuild::OnKeyDown(const FGeometry& Geo, const FKeyEvent& Event)
{
	const FKey K = Event.GetKey();
	const int32 N = FMath::Max(Offers.Num(), 1);
	if (!Owner.IsValid())
	{
		return FReply::Handled();
	}
	if (K == EKeys::Escape || K == EKeys::Gamepad_FaceButton_Right || (FDHKeys::Is(EDHAct::Use, K) && !Event.IsRepeat()))
	{
		Close();
	}
	else if (K == EKeys::Left || K == EKeys::A || K == EKeys::Gamepad_DPad_Left)
	{
		Choose((Cursor + N - 1) % N);
	}
	else if (K == EKeys::Right || K == EKeys::D || K == EKeys::Gamepad_DPad_Right)
	{
		Choose((Cursor + 1) % N);
	}
	else if (K == EKeys::Up || K == EKeys::W || K == EKeys::Gamepad_DPad_Up)
	{
		Choose(Cursor >= 2 ? Cursor - 2 : Cursor);
	}
	else if (K == EKeys::Down || K == EKeys::S || K == EKeys::Gamepad_DPad_Down)
	{
		Choose(FMath::Min(Cursor + 2, N - 1));
	}
	else if (K == EKeys::Enter || K == EKeys::SpaceBar || K == EKeys::Gamepad_FaceButton_Bottom)
	{
		Take();
	}
	else if ((K == EKeys::R || K == EKeys::Gamepad_FaceButton_Left) && Offers.IsValidIndex(Cursor) && Owner->Active() == Offers[Cursor].Def)
	{
		GiveUp();
	}
	return FReply::Handled();
}

int32 SDHGuild::OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const
{
	using namespace DHGuildLook;
	const FVector2f Size(Geo.GetLocalSize());
	const float K = FMath::Min(Size.X / WindowW, Size.Y / WindowH), Grown = FMath::InterpEaseOut(0.9f, 1.f, Shown, 2.5f);
	const FVector2f Zero((Size.X - WindowW * K) * 0.5f, (Size.Y - WindowH * K) * 0.5f);
	FSlateDrawElement::MakeBox(Out, Layer, Geo.ToPaintGeometry(), Flat(), ESlateDrawEffect::None, FLinearColor(0.02f, 0.012f, 0.006f, 0.45f * Shown));
	Sheet(Out, Layer + 1, Geo, Zero + FVector2f(SheetX + SheetW * (1.f - Grown) * 0.5f, SheetY + SheetH * (1.f - Grown) * 0.5f) * K, FVector2f(SheetW, SheetH) * Grown * K, K, 4.3f);
	return SCompoundWidget::OnPaint(Args, Geo, Cull, Out, Layer + 6, Style, bEnabled);
}
}

#undef LOCTEXT_NAMESPACE
