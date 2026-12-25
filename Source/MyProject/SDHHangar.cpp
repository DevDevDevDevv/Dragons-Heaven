#include "SDHHangar.h"

#include "DHHangar.h"
#include "DHIntroduction.h"
#include "DHKeys.h"
#include "DHPaper.h"
#include "DHProgress.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SDPIScaler.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SSpacer.h"
#include "Widgets/Layout/SUniformGridPanel.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SCanvas.h"
#include "Widgets/SLeafWidget.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "DHWatch"

namespace DHUi
{
using namespace DHSheet;

namespace DHBayLook
{
	// everything is laid out for a picture this high; its width is whatever the screen has
	constexpr float High = 900.f, Narrowest = 1500.f;
	constexpr float Bar = 78.f, FootH = 34.f, Edge = 26.f, Top = 98.f;
	constexpr float LeftW = 408.f, RightW = 408.f, TreeW = 668.f, StripH = 148.f;
}

// ---------------------------------------------------------------------------------------------- what the sheets are made of
/** A sheet of the same paper the watch is drawn on, as large as what lies on it. */
class SDHLeaf : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SDHLeaf) : _Seed(1.f), _Pad(FMargin(26, 22)) {}
		SLATE_ARGUMENT(float, Seed)
		SLATE_ARGUMENT(FMargin, Pad)
		SLATE_DEFAULT_SLOT(FArguments, Content)
	SLATE_END_ARGS()
	void Construct(const FArguments& Args)
	{
		Seed = Args._Seed;
		ChildSlot.Padding(Args._Pad)[Args._Content.Widget];
	}
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override
	{
		Sheet(Out, Layer, Geo, FVector2f::ZeroVector, Geo.GetLocalSize(), 1.f, Seed);
		return SCompoundWidget::OnPaint(Args, Geo, Cull, Out, Layer + 4, Style, bEnabled);
	}

private:
	float Seed = 1.f;
};

static const TCHAR* DHGrade(float Of) { return Of >= 0.84f ? TEXT("S") : Of >= 0.68f ? TEXT("A") : Of >= 0.5f ? TEXT("B") : Of >= 0.33f ? TEXT("C") : TEXT("D"); }

/** What a machine is good at: an ink wheel with a mark at every spoke. A dotted line shows it as it left the works. */
class SDHChart : public SLeafWidget
{
public:
	struct FSpoke { FText Name; float Now = 0.f, Bare = 0.f; };
	SLATE_BEGIN_ARGS(SDHChart) {}
		SLATE_ARGUMENT(TArray<FSpoke>, Spokes)
	SLATE_END_ARGS()
	void Construct(const FArguments& Args)
	{
		Spokes = Args._Spokes;
		Grown.Init(0.f, Spokes.Num());
		SetVisibility(EVisibility::HitTestInvisible);
		RegisterActiveTimer(0.f, FWidgetActiveTimerDelegate::CreateLambda([this](double, float Dt)
		{
			for (int32 I = 0; I < Grown.Num(); ++I)
			{
				Grown[I] = FMath::FInterpTo(Grown[I], FMath::Clamp(Spokes[I].Now, 0.04f, 1.f), Dt, 7.f);
			}
			Invalidate(EInvalidateWidgetReason::Paint);
			return EActiveTimerReturnType::Continue;
		}));
	}
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(356, 300); }
	virtual int32 OnPaint(const FPaintArgs&, const FGeometry& Geo, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const override
	{
		const FVector2f S = Geo.GetLocalSize(), M = S * 0.5f;
		const float R = FMath::Min(S.X * 0.5f - 86.f, S.Y * 0.5f - 34.f);
		const int32 N = Spokes.Num();
		if (N < 3 || R < 10.f || Grown.Num() < N)
		{
			return Layer;
		}
		const auto Way = [N](float I) { const float A = I * UE_TWO_PI / N; return FVector2f(FMath::Sin(A), -FMath::Cos(A)); };
		const auto Lines = [&](const TArray<FVector2f>& P, const FLinearColor& C, float Thick, int32 Up) { FSlateDrawElement::MakeLines(Out, Layer + Up, Geo.ToPaintGeometry(), P, ESlateDrawEffect::None, C, true, Thick); };
		Disc(Out, Layer, Geo, M, R, Wash(), Light());
		for (int32 K = 1; K <= 4; ++K)
		{
			TArray<FVector2f> P;
			for (int32 I = 0; I <= N; ++I)
			{
				P.Add(M + Way(I) * (R * K / 4.f));
			}
			Lines(P, Soft().CopyWithNewOpacity(K == 4 ? 0.9f : 0.35f), K == 4 ? 2.f : 1.f, 1);
		}
		Ring(Out, Layer + 1, Geo, M, R, Ink(), 2.6f);
		// what it is now, in red wash with an ink edge
		{
			const FSlateRenderTransform& RT = Geo.GetAccumulatedRenderTransform();
			const FColor Fill = Red().CopyWithNewOpacity(0.55f).ToFColor(true), Deep = Red().CopyWithNewOpacity(0.25f).ToFColor(true);
			TArray<FSlateVertex> V;
			TArray<SlateIndex> Idx;
			TArray<FVector2f> P;
			V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(RT, M, FVector2f(0.5f, 0.5f), Deep));
			for (int32 I = 0; I <= N; ++I)
			{
				P.Add(M + Way(I) * (R * Grown[I % N]));
				V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(RT, P.Last(), FVector2f(0, 0), Fill));
				if (I)
				{
					Idx.Append({SlateIndex(0), SlateIndex(I), SlateIndex(I + 1)});
				}
			}
			FSlateDrawElement::MakeCustomVerts(Out, Layer + 2, FSlateApplication::Get().GetRenderer()->GetResourceHandle(*FCoreStyle::Get().GetBrush("WhiteBrush")), V, Idx, nullptr, 0, 0);
			Lines(P, Red(), 3.f, 3);
		}
		const TSharedRef<FSlateFontMeasure> Rule = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
		const FSlateFontInfo Big = Font("Black", 17), Small = Font("Regular", 10);
		for (int32 I = 0; I < N; ++I)
		{
			const FVector2f W = Way(I);
			Lines({M, M + W * R}, Soft().CopyWithNewOpacity(0.35f), 1.f, 1);
			// as it left the works
			const FVector2f A = M + W * (R * FMath::Clamp(Spokes[I].Bare, 0.04f, 1.f)), B = M + Way(I + 1) * (R * FMath::Clamp(Spokes[(I + 1) % N].Bare, 0.04f, 1.f));
			for (int32 K = 0; K < 8; K += 2)
			{
				Lines({FMath::Lerp(A, B, K / 8.f), FMath::Lerp(A, B, (K + 1) / 8.f)}, Ink().CopyWithNewOpacity(0.75f), 1.4f, 4);
			}
			Disc(Out, Layer + 5, Geo, M + W * (R * Grown[I]), 4.f, Red(), Red());
			const FString G = DHGrade(Spokes[I].Now);
			const FVector2f GS(Rule->Measure(G, Big)), NS(Rule->Measure(Spokes[I].Name, Small));
			const FVector2f At = M + W * (R + 17.f) + FVector2f(W.X * NS.X * 0.5f, W.Y * 9.f);
			const auto Put = [&](const FText& T, const FSlateFontInfo& F, const FVector2f& Where, const FVector2f& Of, const FLinearColor& C) { FSlateDrawElement::MakeText(Out, Layer + 6, Geo.ToPaintGeometry(Of, FSlateLayoutTransform(Where)), T, F, ESlateDrawEffect::None, C); };
			Put(FText::FromString(G), Big, At - FVector2f(GS.X * 0.5f, GS.Y * 0.72f), GS, G[0] == TEXT('S') || G[0] == TEXT('A') ? Red() : Ink());
			Put(Spokes[I].Name, Small, FVector2f(FMath::Clamp(At.X - NS.X * 0.5f, 0.f, FMath::Max(S.X - NS.X, 0.f)), At.Y + GS.Y * 0.18f), NS, Soft());
		}
		return Layer + 6;
	}

private:
	TArray<FSpoke> Spokes;
	TArray<float> Grown;
};

/** The lines between the projects, and nothing else. */
class SDHTreeLines : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SDHTreeLines) {}
	SLATE_END_ARGS()
	void Construct(const FArguments&) { SetVisibility(EVisibility::HitTestInvisible); }
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(1, 1); }
	TArray<TTuple<FVector2f, FVector2f, bool>> Lines;
	virtual int32 OnPaint(const FPaintArgs&, const FGeometry& Geo, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool) const override
	{
		for (const TTuple<FVector2f, FVector2f, bool>& L : Lines)
		{
			const FVector2f A = L.Get<0>(), B = L.Get<1>();
			TArray<FVector2f> P;
			for (int32 I = 0; I <= 16; ++I)
			{
				const float T = I / 16.f;
				P.Add(FVector2f(FMath::Lerp(A.X, B.X, T), FMath::Lerp(A.Y, B.Y, FMath::SmoothStep(0.f, 1.f, T)) + 0.8f * FMath::Sin(T * 13.f + A.Y)));
			}
			FSlateDrawElement::MakeLines(Out, Layer, Geo.ToPaintGeometry(), P, ESlateDrawEffect::None, (L.Get<2>() ? Green() : Soft()) * Style.GetColorAndOpacityTint(), true, L.Get<2>() ? 4.f : 2.5f);
		}
		return Layer;
	}
};

/** A name as it would be painted on a hull. */
static TSharedRef<SWidget> DHTitle(const FText& T, int32 Size, FLinearColor C = Ink())
{
	// a long word is set smaller rather than cut off
	TArray<FString> Words_;
	T.ToString().ParseIntoArrayWS(Words_);
	int32 Longest = 0;
	for (const FString& W : Words_)
	{
		Longest = FMath::Max(Longest, W.Len());
	}
	Size = Longest > 9 ? Size * 9 / Longest : Size;
	return SNew(STextBlock).Font(Font("BoldCondensed", Size)).Text(T.ToUpper()).ColorAndOpacity(C).AutoWrapText(true).LineHeightPercentage(0.86f);
}

/** The picture of a part: see make_part_art.py. Until it can be had it is only an outline. */
static TSharedRef<SWidget> DHPartPicture(UDHWatchSubsystem* Owner, FName Part, float W, float H, bool bShadow = false)
{
	const FSlateBrush* B = Part.IsNone() ? nullptr : Owner->Picture(TEXT("T_DH_Part_") + Part.ToString(), FVector2D(512, 512));
	return SNew(SBox).WidthOverride(W).HeightOverride(H)
	[
		SNew(SScaleBox).Stretch(EStretch::ScaleToFit)[SNew(SImage).Image(B).ColorAndOpacity(bShadow ? FLinearColor(0.10f, 0.07f, 0.05f, 0.62f) : FLinearColor::White)]
	];
}

/** "+16 %", and whether that is for the better. */
static FText DHChange(const FDHEffect& E, const FDHMachineDef* M, FText& Name, bool& bGood)
{
	// numbers that count downwards when they get better, and that no gauge shows
	static const TSet<FString> Less = {TEXT("BoostCost"), TEXT("HoverCost"), TEXT("Guns.Interval"), TEXT("Twins.Interval"), TEXT("Twins.HeatPerShot"), TEXT("Rockets.ReloadTime"), TEXT("LockTime")};
	static const TMap<FString, FText> Names = {
		{TEXT("MarchAccel"), LOCTEXT("NmAccel", "Acceleration")}, {TEXT("JumpSpeed"), LOCTEXT("NmJump", "Jump")}, {TEXT("Footing"), LOCTEXT("NmFooting", "Footing")}, {TEXT("TurnRate"), LOCTEXT("NmTurn", "Turning")},
		{TEXT("BoostKick"), LOCTEXT("NmKick", "Boost kick")}, {TEXT("BoostAccel"), LOCTEXT("NmBoostAccel", "Boost acceleration")}, {TEXT("BoostCost"), LOCTEXT("NmBoostCost", "Energy to boost")}, {TEXT("HoverCost"), LOCTEXT("NmHoverCost", "Energy to hover")},
		{TEXT("EnergyRegen"), LOCTEXT("NmRegen", "Energy return")}, {TEXT("Cooling"), LOCTEXT("NmCooling", "Cooling")}, {TEXT("Guns.ShellSpeed"), LOCTEXT("NmShell", "Shell speed")}, {TEXT("Guns.Interval"), LOCTEXT("NmGunInterval", "Time between shells")},
		{TEXT("Guns.Magazine"), LOCTEXT("NmGunMag", "Shells a drum")}, {TEXT("Twins.Magazine"), LOCTEXT("NmTwinMag", "Rounds a drum")}, {TEXT("Twins.Interval"), LOCTEXT("NmTwinInterval", "Time between rounds")}, {TEXT("Twins.HeatPerShot"), LOCTEXT("NmHeat", "Heat a round")},
		{TEXT("Rockets.Turn"), LOCTEXT("NmRocketTurn", "Rocket turning")}, {TEXT("Rockets.TopSpeed"), LOCTEXT("NmRocketSpeed", "Rocket speed")}, {TEXT("Rockets.ReloadTime"), LOCTEXT("NmReload", "Reload time")},
		{TEXT("LockTime"), LOCTEXT("NmLockTime", "Time to lock")}, {TEXT("LockAngle"), LOCTEXT("NmLockAngle", "Lock angle")}, {TEXT("Sword.Edge"), LOCTEXT("NmEdge", "Sword damage")}};
	const FDHStatDef* S = M ? M->Stats.FindByPredicate([&E](const FDHStatDef& D) { return D.Stat == E.Stat; }) : nullptr;
	const FText* Own = Names.Find(E.Stat);
	Name = S ? S->Name : Own ? *Own : FText::FromString(FName::NameToDisplayString(E.Stat.Contains(TEXT(".")) ? E.Stat.RightChop(E.Stat.Find(TEXT(".")) + 1) : E.Stat, false));
	const float V = E.Mul != 0.f ? E.Mul : E.Add;
	bGood = (V > 0.f) != ((S && S->bLess) || Less.Contains(E.Stat));
	FNumberFormattingOptions O;
	O.AlwaysSign = true;
	O.MaximumFractionalDigits = 0;
	return E.Mul != 0.f ? FText::Format(LOCTEXT("ChMul", "{0} %"), FText::AsNumber(FMath::RoundToInt(E.Mul * 100.f), &O)) : FText::AsNumber(FMath::RoundToInt(E.Add), &O);
}

static FText DHNumber(float V)
{
	FNumberFormattingOptions O;
	O.MaximumFractionalDigits = V < 10.f ? 1 : 0;
	return FText::AsNumber(V, &O);
}

TSharedRef<SWidget> SDHHangar::Card(TFunction<bool()> Chosen, TFunction<void()> Click, TSharedRef<SWidget> What, FMargin Pad, TFunction<FLinearColor()> Edge)
{
	TSharedRef<SButton> B = SNew(SButton).ButtonStyle(Bare()).ContentPadding(0).IsFocusable(false).Cursor(EMouseCursor::Hand).HAlign(HAlign_Fill).VAlign(VAlign_Fill)
		.OnClicked_Lambda([Click] { Click(); return FReply::Handled(); });
	TWeakPtr<SButton> Weak = B;
	B->SetContent(
		SNew(SBorder).BorderImage(Flat()).Padding(FMargin(3))
		.BorderBackgroundColor_Lambda([Chosen, Edge, Weak] { return FSlateColor(Chosen() ? Red() : Weak.IsValid() && Weak.Pin()->IsHovered() ? Ink() : Edge ? Edge() : Soft().CopyWithNewOpacity(0.55f)); })
		[
			SNew(SBorder).BorderImage(Flat()).Padding(Pad).BorderBackgroundColor_Lambda([Chosen] { return FSlateColor(Chosen() ? Hex(TEXT("F8F0DA")) : Light()); })[What]
		]);
	return B;
}

TSharedRef<SWidget> SDHHangar::Do(const FText& Text, TFunction<void()> Click, bool bCan)
{
	const int32 N = Acts.Num();
	Acts.Add({Click, bCan});
	return Plate(Text, Click, bCan, N == 0 ? LOCTEXT("Enter", "Enter") : N == 1 ? INVTEXT("R") : FText::GetEmpty());
}

// ---------------------------------------------------------------------------------------------- the frame
void SDHHangar::Construct(const FArguments& Args)
{
	using namespace DHBayLook;
	Owner = Args._Owner;
	Leaf = Args._Leaf;
	ChildSlot
	[
		SNew(SDPIScaler).DPIScale_Lambda([this] { return Scale; })
		[
			SNew(SOverlay)
			+ SOverlay::Slot().HAlign(HAlign_Fill).VAlign(VAlign_Top)[SAssignNew(HeadBox, SBox).HeightOverride(Bar)[Head()]]
			+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Fill).Padding(Edge, Top, 0, FootH + 14.f)[SAssignNew(Left, SBox)]
			+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Fill).Padding(0, Top, Edge, FootH + 14.f)[SAssignNew(Right, SBox)]
			+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0, 0, 0, FootH + 14.f)[SAssignNew(this->Foot, SBox)]
			+ SOverlay::Slot().HAlign(HAlign_Fill).VAlign(VAlign_Bottom)
			[
				SAssignNew(KeyBox, SBox).HeightOverride(DHBayLook::FootH)
				[
					SNew(SBorder).BorderImage(Flat()).BorderBackgroundColor(Ink().CopyWithNewOpacity(0.88f)).Padding(FMargin(Edge, 0)).VAlign(VAlign_Center)
					[
						SNew(SHorizontalBox)
						+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)[Words(TAttribute<FText>::CreateLambda([this] { return Answer; }), 14, true, FSlateColor(Hex(TEXT("F0B26A"))))]
						+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
						[
							Words(TAttribute<FText>::CreateLambda([this]
							{
								return FText::Format(AtTree() ? LOCTEXT("KeysTree", "Q  E  pages      Arrows  projects      Enter  begin      Drag  turn      Wheel  nearer      {0}  closes")
									: AtBench() ? LOCTEXT("KeysBench", "Up  Down  parts      Left  Right  slots      Enter  fit, build      R  upgrade      Drag  turn      Wheel  nearer      Esc  whole machine      {0}  closes")
									: LOCTEXT("KeysMech", "Q  E  pages      Left  Right  machines      Enter  parts      Drag  turn      Wheel  nearer      {0}  closes"), FDHKeys::Label(EDHAct::Watch));
							}), 13, false, FSlateColor(Wash()))
						]
					]
				]
			]
		]
	];
}

/** The tabs of the watch, and on the right what there is to pay with. */
TSharedRef<SWidget> SDHHangar::Head()
{
	const UDHPlayerProgress* Me = UDHPlayerProgress::Get(Owner.Get());
	TSharedRef<SHorizontalBox> Row = SNew(SHorizontalBox);
	static const FText Names[] = {LOCTEXT("Things", "Inventory"), LOCTEXT("Mech", "Mech"), LOCTEXT("Works", "Upgrades"), LOCTEXT("Stats", "Stats"), LOCTEXT("Skills", "Skills"), LOCTEXT("Call", "Requests")};
	for (int32 I = 0; I < int32(EDHWatchPage::Num); ++I)
	{
		Row->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 30, 0)[Link(Names[I], [this, I] { return int32(Page) == I; }, [this, I] { Leaf(EDHWatchPage(I)); }, 18)];
	}
	Row->AddSlot().FillWidth(1.f)[SNew(SSpacer)];
	const auto Count = [&](const FSlateBrush* B, TAttribute<FText> T, const FText& Tip, FLinearColor C)
	{
		Row->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(18, 0, 0, 0)
		[
			SNew(SHorizontalBox).ToolTipText(Tip)
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(SBox).WidthOverride(B ? 38 : 0).HeightOverride(38)[SNew(SScaleBox).Stretch(EStretch::ScaleToFit)[SNew(SImage).Image(B)]]]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(5, 0, 0, 0)[Words(T, 17, true, FSlateColor(C))]
		];
	};
	if (Me && Owner.IsValid())
	{
		for (const FName Id : {FName("Plate"), FName("Alloy"), FName("Gear"), FName("Lens"), FName("Notes")})
		{
			const FDHItemDef* D = FDHCatalogue::Get().Item(Id);
			Count(Owner->Icon(Id), TAttribute<FText>::CreateLambda([Me, Id] { return FText::AsNumber(Me->Count(Id)); }), D ? D->Name : FText::GetEmpty(), Ink());
		}
		Count(nullptr, TAttribute<FText>::CreateLambda([Me] { return FText::Format(LOCTEXT("MarksN", "{0} marks"), Me->Now().Marks); }), FText::GetEmpty(), Red());
	}
	return SNew(SBox).Padding(FMargin(DHBayLook::Edge, 12, DHBayLook::Edge, 0))[SNew(SDHLeaf).Seed(4.1f).Pad(FMargin(142, 6, 26, 6))[Row]];
}

void SDHHangar::Tick(const FGeometry& Geo, const double Now, const float Delta)
{
	SCompoundWidget::Tick(Geo, Now, Delta);
	if (bDirty)
	{
		Build();
	}
	Fit(Geo.GetLocalSize());
}

void SDHHangar::Come(float Share)
{
	using namespace DHBayLook;
	const float Out = 1.f - FMath::InterpEaseOut(0.f, 1.f, FMath::Clamp(Share, 0.f, 1.f), 2.5f);
	const auto Shift = [Out](const TSharedPtr<SBox>& W, float X, float Y) { W->SetRenderTransform(Out > 0.f ? TOptional<FSlateRenderTransform>(FSlateRenderTransform(FVector2f(X, Y) * Out)) : TOptional<FSlateRenderTransform>()); };
	Shift(Left, -(TreeW + Edge + 30.f), 0.f);
	Shift(Right, RightW + Edge + 30.f, 0.f);
	Shift(HeadBox, 0.f, -(Bar + 30.f));
	Shift(Foot, 0.f, StripH + FootH + 40.f);
	Shift(KeyBox, 0.f, FootH + 6.f);
}

void SDHHangar::Fit(const FVector2f& S)
{
	using namespace DHBayLook;
	Scale = FMath::Max(FMath::Min(S.Y / High, S.X / Narrowest), 0.2f);
	if (UDHHangarSubsystem* H = UDHHangarSubsystem::Get(Owner.Get()))
	{
		// what lies free between the sheets, in the picture's own measure
		const float W = S.X / Scale, T = S.Y / Scale;
		const float A = Edge + (AtTree() ? TreeW : LeftW), B = W - Edge - RightW, Up = Bar + 12.f, Low = T - FootH - (Page == EDHWatchPage::Mech && !bBench ? StripH + 14.f : 0.f);
		H->Frame(FVector2D((A + B) / W - 1.f, 1.f - (Up + Low) / T), FVector2D((B - A) / W, (Low - Up) / T));
	}
}

// ---------------------------------------------------------------------------------------------- going about
void SDHHangar::Open(EDHWatchPage To)
{
	Page = To;
	Answer = FText::GetEmpty();
	Build();
}

void SDHHangar::Go(FName InMachine, FName InPart)
{
	Machine = InMachine;
	bBench = false;
	if (const FDHPartDef* P = FDHCatalogue::Get().Part(InPart))
	{
		Bench(P->Slot, P->Id);
	}
	bDirty = true;
}

TArray<FName> SDHHangar::PartsOf(FName InSlot) const
{
	const FName On = UDHMechProgress::Get(Owner.Get())->Fitted(Machine, InSlot);
	TArray<FName> L;
	for (const FDHPartDef& P : FDHCatalogue::Get().Parts)
	{
		if (P.Slot == InSlot && P.Machine == Machine)
		{
			L.Insert(P.Id, P.Id == On ? 0 : L.Num());
		}
	}
	return L;
}

TArray<FName> SDHHangar::Slots() const
{
	TArray<FName> L;
	for (const FDHSlotDef& S : FDHCatalogue::Get().Slots)
	{
		if (FDHCatalogue::Get().Parts.ContainsByPredicate([&](const FDHPartDef& P) { return P.Slot == S.Id && P.Machine == Machine; }))
		{
			L.Add(S.Id);
		}
	}
	return L;
}

void SDHHangar::Bench(FName InSlot, FName InPart)
{
	const TArray<FName> All = PartsOf(InSlot);
	if (!All.Num())
	{
		return;
	}
	bBench = true;
	Slot = InSlot;
	Part = All.Contains(InPart) ? InPart : All[0];
	Answer = FText::GetEmpty();
	Owner->Sound(TEXT("SW_DH_PenTick"), 0.5f);
	bDirty = true;
}

void SDHHangar::Whole()
{
	bBench = false;
	Answer = FText::GetEmpty();
	Owner->Sound(TEXT("SW_DH_PenTick"), 0.5f);
	bDirty = true;
}

void SDHHangar::Lift(FName InPart)
{
	if (InPart != Part)
	{
		Part = InPart;
		Answer = FText::GetEmpty();
		Owner->Sound(TEXT("SW_DH_PenTick"), 0.35f);
		bDirty = true;
	}
}

void SDHHangar::Study(FName Id)
{
	if (Id != Project)
	{
		Project = Id;
		Answer = FText::GetEmpty();
		Owner->Sound(TEXT("SW_DH_PenTick"), 0.35f);
		bDirty = true;
	}
}

void SDHHangar::Swap(int32 By)
{
	// the machines she does not have yet can be looked at too
	const TArray<FDHMachineDef>& All = FDHCatalogue::Get().Machines;
	const int32 At = All.IndexOfByPredicate([this](const FDHMachineDef& D) { return D.Id == Machine; });
	Machine = All[(At + By + All.Num()) % All.Num()].Id;
	Answer = FText::GetEmpty();
	Owner->Sound(TEXT("SW_DH_PenTick"), 0.5f);
	bDirty = true;
}

void SDHHangar::Step(int32 By)
{
	const TArray<FName> L = PartsOf(Slot);
	if (L.Num() > 1)
	{
		Lift(L[(L.IndexOfByKey(Part) + By + L.Num()) % L.Num()]);
	}
}

void SDHHangar::Walk(int32 X, int32 Y)
{
	const FDHCatalogue& C = FDHCatalogue::Get();
	const FDHResearchDef* From = C.Project(Project);
	const FDHResearchDef* Best = nullptr;
	float Least = 1e6f;
	for (const FDHResearchDef& R : C.Research)
	{
		const int32 Along = From ? (R.X - From->X) * X + (R.Y - From->Y) * Y : 0, Beside = From ? FMath::Abs((R.X - From->X) * Y) + FMath::Abs((R.Y - From->Y) * X) : 0;
		if (Along > 0 && Along + Beside * 1.6f < Least)
		{
			Least = Along + Beside * 1.6f;
			Best = &R;
		}
	}
	if (Best)
	{
		Study(Best->Id);
	}
}

bool SDHHangar::Key(const FKey& K)
{
	const bool bUp = K == EKeys::Up || K == EKeys::W || K == EKeys::Gamepad_DPad_Up, bDown = K == EKeys::Down || K == EKeys::S || K == EKeys::Gamepad_DPad_Down;
	const bool bLeft = K == EKeys::Left || K == EKeys::A || K == EKeys::Gamepad_DPad_Left, bRight = K == EKeys::Right || K == EKeys::D || K == EKeys::Gamepad_DPad_Right;
	const bool bGo = K == EKeys::Enter || K == EKeys::SpaceBar || K == EKeys::Gamepad_FaceButton_Bottom, bSecond = K == EKeys::R || K == EKeys::Gamepad_FaceButton_Left;
	const bool bBack = K == EKeys::Escape || K == EKeys::BackSpace || K == EKeys::Gamepad_FaceButton_Right;
	UDHHangarSubsystem* H = UDHHangarSubsystem::Get(Owner.Get());
	if (H && (K == EKeys::Z || K == EKeys::X || K == EKeys::Gamepad_LeftTrigger || K == EKeys::Gamepad_RightTrigger))
	{
		H->Turn(K == EKeys::Z || K == EKeys::Gamepad_LeftTrigger ? 30.f : -30.f);
		return true;
	}
	if (bGo || bSecond)
	{
		const int32 I = bSecond ? 1 : 0;
		if (Acts.IsValidIndex(I) && Acts[I].bCan)
		{
			const TFunction<void()> Click = Acts[I].Click;		// the sheets may be drawn anew under it
			Click();
		}
		return true;
	}
	if (AtTree())
	{
		if (bUp || bDown || bLeft || bRight)
		{
			Walk(bRight - bLeft, bDown - bUp);
			return true;
		}
		return false;
	}
	if (bBench)
	{
		if (bBack)
		{
			Whole();
			return true;
		}
		if (bUp || bDown)
		{
			Step(bUp ? -1 : 1);
			return true;
		}
		if (bLeft || bRight)
		{
			const TArray<FName> L = Slots();
			if (L.Num())
			{
				Bench(L[(L.IndexOfByKey(Slot) + (bRight ? 1 : -1) + L.Num()) % L.Num()]);
			}
			return true;
		}
		return false;
	}
	if (bLeft || bRight)
	{
		Swap(bRight ? 1 : -1);
		return true;
	}
	return bUp || bDown;
}

/** What stands in the hangar follows what lies on the sheets. */
void SDHHangar::Tell()
{
	UDHHangarSubsystem* H = UDHHangarSubsystem::Get(Owner.Get());
	if (!H)
	{
		return;
	}
	if (AtTree())
	{
		const FDHPartDef* P = FDHCatalogue::Get().Parts.FindByPredicate([this](const FDHPartDef& Q) { return Q.Research == Project; });
		const FDHPartDef* Q = P ? P : FDHCatalogue::Get().Parts.FindByPredicate([this](const FDHPartDef& O) { const FDHSlotDef* S = FDHCatalogue::Get().Slot(O.Slot); return S && S->Research == Project; });
		H->Show(Q ? Q->Machine : FName("Castellan"), Q ? Q->Id : NAME_None);
		H->Look(Q ? Q->Slot : NAME_None);
	}
	else
	{
		H->Show(Machine, bBench ? Part : NAME_None);
		H->Look(bBench ? Slot : NAME_None);
	}
}

void SDHHangar::Build()
{
	bDirty = false;
	const FDHCatalogue& C = FDHCatalogue::Get();
	if (!Owner.IsValid() || !UDHMechProgress::Get(Owner.Get()) || !C.Machine(Machine))
	{
		return;
	}
	if (!C.Project(Project))
	{
		// what is being worked on, else the first that could be begun
		const UDHWorldProgress* World = UDHWorldProgress::Get(Owner.Get());
		const FDHResearchDef* R = C.Project(World->Now().Project);
		R = R ? R : C.Research.FindByPredicate([World](const FDHResearchDef& Q) { return !World->Knows(Q.Id); });
		Project = R ? R->Id : C.Research.Num() ? C.Research[0].Id : NAME_None;
	}
	if (bBench && !PartsOf(Slot).Contains(Part))
	{
		bBench = false;
	}
	Acts.Reset();
	Foot->SetContent(Page == EDHWatchPage::Mech && !bBench ? Machines() : SNullWidget::NullWidget);
	Left->SetWidthOverride(AtTree() ? DHBayLook::TreeW : DHBayLook::LeftW);
	Right->SetWidthOverride(DHBayLook::RightW);
	Left->SetContent(SNew(SDHLeaf).Seed(2.3f)[AtTree() ? Tree() : bBench ? Shelf() : Portrait()]);
	const bool bShort = Page == EDHWatchPage::Mech && !bBench && (!Slots().Num() || !UDHMechProgress::Get(Owner.Get())->Owns(Machine));
	Right->SetVAlign(bShort ? VAlign_Top : VAlign_Fill);
	Right->SetContent(SNew(SDHLeaf).Seed(5.9f)[AtTree() ? ProjectSheet() : bBench ? PartSheet() : Worn()]);
	Tell();
}

// ---------------------------------------------------------------------------------------------- the machine as a whole
TSharedRef<SWidget> SDHHangar::Portrait()
{
	const UDHMechProgress* Mine = UDHMechProgress::Get(Owner.Get());
	const FDHMachineDef* D = FDHCatalogue::Get().Machine(Machine);
	TArray<SDHChart::FSpoke> Spokes;
	float Sum = 0.f;
	for (const FDHStatDef& S : D->Stats)
	{
		const auto Of = [&S](float V) { const float Q = V * S.Scale / FMath::Max(S.Most, 1.f); return S.bLess ? 1.f - Q : Q; };
		Spokes.Add({S.Name, Of(Mine->Stat(Machine, S.Stat)), Of(Mine->Stat(Machine, S.Stat, NAME_None, true))});
		Sum += FMath::Clamp(Spokes.Last().Now, 0.f, 1.f);
	}
	const FString Whole_ = DHGrade(Sum / FMath::Max(Spokes.Num(), 1));
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight()
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(1.f)
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()[Words(D->Kind == EDHMachineKind::Mech ? LOCTEXT("KindMech", "WAR MACHINE") : LOCTEXT("KindCraft", "HOVER VEHICLE"), 13, true, FSlateColor(Red()))]
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 2, 0, 0)[DHTitle(D->Name, 42)]
			]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Top).Padding(10, 2, 0, 0)
			[
				SNew(SBorder).BorderImage(Flat()).BorderBackgroundColor(Red()).Padding(FMargin(13, 1))[SNew(STextBlock).Font(Font("Black", 34)).Text(FText::FromString(Whole_)).ColorAndOpacity(Light())]
			]
		]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 6, 0, 8)[Rule()]
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[SNew(SDHChart).Spokes(Spokes)]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 6, 0, 8)[Rule()]
		+ SVerticalBox::Slot().FillHeight(1.f)
		[
			SNew(SScrollBox).ScrollBarThickness(FVector2D(5, 5))
			+ SScrollBox::Slot().Padding(0, 0, 8, 0)[Numbers(NAME_None)]
		]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 8, 0, 0)[Words(D->Text, 12, false, FSlateColor(Soft()), true)];
}

TSharedRef<SWidget> SDHHangar::Pips(FName Id, float Size)
{
	const FDHPartDef* P = FDHCatalogue::Get().Part(Id);
	const UDHMechProgress* Mine = UDHMechProgress::Get(Owner.Get());
	TSharedRef<SHorizontalBox> Marks = SNew(SHorizontalBox);
	const int32 Most = P && !P->Level.IsEmpty() && Mine->HasPart(Id) ? FDHCatalogue::Get().LevelUp.Most : 0;
	for (int32 I = 0; I < Most; ++I)
	{
		Marks->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, Size * 0.2f, 0)[SNew(SBox).WidthOverride(Size).HeightOverride(Size * 0.32f)[SNew(SImage).Image(Flat()).ColorAndOpacity(I < Mine->LevelOf(Id) ? Red() : Soft().CopyWithNewOpacity(0.3f))]];
	}
	return Marks;
}

/** What it wears, piece by piece; each opens its place on the bench. */
TSharedRef<SWidget> SDHHangar::Worn()
{
	UDHMechProgress* Mine = UDHMechProgress::Get(Owner.Get());
	const FDHCatalogue& C = FDHCatalogue::Get();
	const FDHMachineDef* D = C.Machine(Machine);
	const TArray<FName> All = Slots();
	const bool bMine = Mine->Owns(Machine);
	if (!bMine)
	{
		const FText Why = Mine->WhyNotAcquire(Machine);
		return SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()[Words(LOCTEXT("NotYours", "NOT IN YOUR HANGAR"), 13, true, FSlateColor(Red()))]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 2, 0, 12)[DHTitle(LOCTEXT("FromWorks", "From the works"), 30)]
			+ SVerticalBox::Slot().AutoHeight()[Price(D->Marks, D->Needs, 0.f)]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 16, 0, 0).HAlign(HAlign_Left)[Do(LOCTEXT("Take", "Take it into service"), [this, Mine]
			{
				if (Mine->Acquire(Machine))
				{
					Owner->Sound(TEXT("SW_DH_PowerUp"), 0.5f);
					Say(LOCTEXT("InService", "It is yours. The crew has it in the hangar."));
				}
			}, Why.IsEmpty())]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 12, 0, 0)[Words(Why, 14, true, FSlateColor(Red()), true)];
	}
	if (!All.Num())
	{
		return SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()[Words(LOCTEXT("Yours", "IN YOUR HANGAR"), 13, true, FSlateColor(Green()))]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 2, 0, 12)[DHTitle(LOCTEXT("AsItIs", "As the crew keeps it"), 30)]
			+ SVerticalBox::Slot().AutoHeight()[Words(LOCTEXT("NoSlots", "There are no parts for this one yet."), 14, false, FSlateColor(Soft()), true)];
	}
	TSharedRef<SUniformGridPanel> Grid = SNew(SUniformGridPanel).SlotPadding(FMargin(4));
	for (int32 I = 0; I < All.Num(); ++I)
	{
		const FName Id = All[I];
		const FDHSlotDef* S = C.Slot(Id);
		const bool bOpen = Mine->SlotOpen(*S);
		const FDHPartDef* P = bOpen ? C.Part(Mine->Fitted(Machine, Id)) : nullptr;
		const TArray<FName> Fits = PartsOf(Id);
		const bool bReady = Fits.ContainsByPredicate([&](FName Q) { return !(P && P->Id == Q) && Mine->HasPart(Q) && bOpen && !C.Part(Q)->bAssembly; });
		Grid->AddSlot(I % 2, I / 2)
		[
			SNew(SBox).WidthOverride(170).HeightOverride(122)
			[
				Card([] { return false; }, [this, Id] { Bench(Id); },
					SNew(SOverlay)
					+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Top)[DHPartPicture(Owner.Get(), P ? P->Id : Fits.Num() ? Fits[0] : NAME_None, 156, 78, !P)]
					+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Top)[bReady ? StaticCastSharedRef<SWidget>(SNew(SBorder).BorderImage(Flat()).BorderBackgroundColor(Green()).Padding(FMargin(5, 1))[Words(LOCTEXT("More", "in store"), 9, true, FSlateColor(Light()))]) : SNullWidget::NullWidget]
					+ SOverlay::Slot().VAlign(VAlign_Bottom)
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().AutoHeight()
						[
							SNew(SHorizontalBox)
							+ SHorizontalBox::Slot().FillWidth(1.f)[Words(S->Name, 10, false, FSlateColor(Soft()))]
							+ SHorizontalBox::Slot().AutoWidth()[P ? Pips(P->Id, 9) : SNullWidget::NullWidget]
						]
						+ SVerticalBox::Slot().AutoHeight()[Words(P ? P->Name : bOpen ? LOCTEXT("Empty", "Empty") : LOCTEXT("Shut", "Not mounted"), 12, true, FSlateColor(P ? Ink() : Soft()))]
					], FMargin(7, 4, 7, 5))
			]
		];
	}
	Acts.Add({[this, All] { Bench(All.Contains(Slot) ? Slot : All[0]); }, true});		// Enter goes to the bench
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight().Padding(4, 0, 4, 8)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(1.f)[DHTitle(LOCTEXT("Fitting", "Fitted"), 28)]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Words(LOCTEXT("PickOne", "choose one to change it"), 12, false, FSlateColor(Soft()))]
		]
		+ SVerticalBox::Slot().FillHeight(1.f)[SNew(SScrollBox).ScrollBarThickness(FVector2D(5, 5)) + SScrollBox::Slot()[Grid]];
}

TSharedRef<SWidget> SDHHangar::Machines()
{
	const UDHMechProgress* Mine = UDHMechProgress::Get(Owner.Get());
	TSharedRef<SHorizontalBox> Row = SNew(SHorizontalBox);
	for (const FDHMachineDef& D : FDHCatalogue::Get().Machines)
	{
		const FName Id = D.Id;
		const bool bMine = Mine->Owns(Id);
		Row->AddSlot().AutoWidth().Padding(4, 0)
		[
			SNew(SBox).WidthOverride(148).HeightOverride(DHBayLook::StripH - 32.f)
			[
				Card([this, Id] { return Machine == Id; }, [this, Id] { if (Machine != Id) { Machine = Id; Owner->Sound(TEXT("SW_DH_PenTick"), 0.5f); bDirty = true; } },
					SNew(SOverlay)
					+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Top)
					[
						SNew(SBox).WidthOverride(116).HeightOverride(82)[SNew(SScaleBox).Stretch(EStretch::ScaleToFit)[SNew(SImage).Image(Owner->Picture(TEXT("T_DH_Cut_") + Id.ToString(), FVector2D(512, 512))).ColorAndOpacity(bMine ? FLinearColor::White : FLinearColor(0.12f, 0.09f, 0.07f, 0.8f))]]
					]
					+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom)[Words(D.Name, D.Name.ToString().Len() > 18 ? 9 : 10, true, FSlateColor(bMine ? Ink() : Soft()))],
					FMargin(5, 3))
			]
		];
	}
	return SNew(SBox).HeightOverride(DHBayLook::StripH)[SNew(SDHLeaf).Seed(8.2f).Pad(FMargin(16, 16))[Row]];
}

// ---------------------------------------------------------------------------------------------- the bench
TSharedRef<SWidget> SDHHangar::Shelf()
{
	const FDHCatalogue& C = FDHCatalogue::Get();
	const UDHMechProgress* Mine = UDHMechProgress::Get(Owner.Get());
	const UDHWorldProgress* World = UDHWorldProgress::Get(Owner.Get());
	// every slot by the picture of what is in it
	TSharedRef<SUniformGridPanel> Strip = SNew(SUniformGridPanel).SlotPadding(FMargin(2.5f));
	const TArray<FName> All = Slots();
	for (int32 I = 0; I < All.Num(); ++I)
	{
		const FName Id = All[I];
		const FName On = Mine->SlotOpen(*C.Slot(Id)) ? Mine->Fitted(Machine, Id) : NAME_None;
		const TArray<FName> Fits = PartsOf(Id);
		Strip->AddSlot(I % 5, I / 5)
		[
			SNew(SBox).WidthOverride(66).HeightOverride(56).ToolTipText(C.Slot(Id)->Name)
			[
				Card([this, Id] { return Slot == Id; }, [this, Id] { Bench(Id); }, DHPartPicture(Owner.Get(), On.IsNone() && Fits.Num() ? Fits[0] : On, 56, 46, On.IsNone()), FMargin(2))
			]
		];
	}
	TSharedRef<SScrollBox> List = SNew(SScrollBox).ScrollBarThickness(FVector2D(5, 5));
	for (const FName Id : PartsOf(Slot))
	{
		const FDHPartDef* P = C.Part(Id);
		const FDHSlotDef* S = C.Slot(P->Slot);
		const bool bHave = Mine->HasPart(Id), bOn = bHave && Mine->SlotOpen(*S) && Mine->Fitted(Machine, Slot) == Id, bKnown = World->Knows(P->Research), bWork = Mine->Now().Building == Id;
		const FText Mark = bOn ? LOCTEXT("TagOn", "FITTED") : bHave ? (P->bAssembly ? LOCTEXT("TagMade", "BUILT") : LOCTEXT("TagHave", "IN STORE")) : bWork ? LOCTEXT("TagWork", "BEING BUILT") : bKnown && Lacks(*P) ? LOCTEXT("TagPieces", "PIECES MISSING") : bKnown ? LOCTEXT("TagBuild", "CAN BE BUILT") : LOCTEXT("TagStudy", "NEEDS RESEARCH");
		List->AddSlot().Padding(0, 0, 6, 12)
		[
			SNew(SBox).HeightOverride(214)
			[
				Card([this, Id] { return Part == Id; }, [this, Id] { Lift(Id); },
					SNew(SOverlay)
					+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Top)[DHPartPicture(Owner.Get(), Id, 300, 162, !bKnown && !bHave)]
					+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Top)[SNew(SBorder).BorderImage(Flat()).BorderBackgroundColor(bOn ? Red() : bHave ? Green() : Soft()).Padding(FMargin(8, 2))[Words(Mark, 11, true, FSlateColor(Light()))]]
					+ SOverlay::Slot().VAlign(VAlign_Bottom)
					[
						SNew(SHorizontalBox)
						+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)[SNew(STextBlock).Font(Font("BoldCondensed", 22)).Text(P->Name.ToUpper()).ColorAndOpacity(Ink())]
						+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Pips(Id, 20)]
					], FMargin(10, 8))
			]
		];
	}
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[Strip]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 14, 0, 8)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(1.f)[DHTitle(C.Slot(Slot)->Name, 30)]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Link(LOCTEXT("BackWhole", "whole machine"), [] { return false; }, [this] { Whole(); }, 12)]
		]
		+ SVerticalBox::Slot().FillHeight(1.f)[List];
}

TSharedRef<SWidget> SDHHangar::Effects(const FDHPartDef& P, bool bLevel)
{
	TSharedRef<SVerticalBox> V = SNew(SVerticalBox);
	const FDHMachineDef* M = FDHCatalogue::Get().Machine(P.Machine);
	for (const FDHEffect& E : bLevel ? P.Level : P.Effects)
	{
		FText Name;
		bool bGood;
		const FText By = DHChange(E, M, Name, bGood);
		if (E.Stat == TEXT("Guns.Ahead"))
		{
			continue;		// how far the muzzle stands out: nothing to weigh up
		}
		const float Much = FMath::Clamp(E.Mul != 0.f ? FMath::Abs(E.Mul) / 0.5f : 0.4f, 0.06f, 1.f);
		V->AddSlot().AutoHeight().Padding(0, 2)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)[Words(Name, 13)]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 12, 0)
			[
				SNew(SBox).WidthOverride(96).HeightOverride(8).HAlign(HAlign_Left)[SNew(SBox).WidthOverride(96.f * Much)[SNew(SImage).Image(Flat()).ColorAndOpacity(bGood ? Green() : Red())]]
			]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(SBox).WidthOverride(74).HAlign(HAlign_Right)[SNew(STextBlock).Font(Font("Bold", 18)).Text(By).ColorAndOpacity(bGood ? Green() : Red())]]
		];
	}
	if (bLevel)
	{
		return V;
	}
	if (P.bDragon)
	{
		V->AddSlot().AutoHeight().Padding(0, 2)[Words(LOCTEXT("DragonDoes", "One beam that ends most arguments"), 14, true, FSlateColor(Green()), true)];
	}
	else if (P.Effects.IsEmpty())
	{
		V->AddSlot().AutoHeight().Padding(0, 2)[Words(LOCTEXT("AsBuilt", "What the machine left the works with"), 13, false, FSlateColor(Soft()), true)];
	}
	return V;
}

TSharedRef<SWidget> SDHHangar::Numbers(FName With, bool bOnlyMoved)
{
	const UDHMechProgress* Mine = UDHMechProgress::Get(Owner.Get());
	const FDHPartDef* P = FDHCatalogue::Get().Part(With);
	const FName Of = P ? P->Machine : Machine;
	const FDHMachineDef* D = FDHCatalogue::Get().Machine(Of);
	TSharedRef<SVerticalBox> List = SNew(SVerticalBox);
	for (const FDHStatDef& S : D->Stats)
	{
		const float Now = Mine->Stat(Of, S.Stat) * S.Scale, Then = P ? Mine->Stat(Of, S.Stat, With) * S.Scale : Now;
		const bool bMoves = !FMath::IsNearlyEqual(Now, Then, FMath::Max(Now, 1.f) * 0.002f);
		if (bOnlyMoved && !bMoves)
		{
			continue;
		}
		const bool bGood = (Then > Now) != S.bLess;
		const FLinearColor C = !bMoves ? Ink() : bGood ? Green() : Red();
		List->AddSlot().AutoHeight().Padding(0, 2.5f)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Bottom)[Words(S.Name, 12, false, FSlateColor(bMoves ? Ink() : Soft()))]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom).Padding(0, 0, 8, 0)[Words(bMoves ? FText::Format(INVTEXT("{0}  \x203A"), DHNumber(Now)) : FText::GetEmpty(), 12, false, FSlateColor(Soft()))]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom)[Words(DHNumber(Then), bMoves ? 16 : 14, true, FSlateColor(C))]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom).Padding(4, 0, 0, 1)[Words(S.Unit, 10, false, FSlateColor(Soft()))]
			]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 1, 0, 0)[Gauge(Now / FMath::Max(S.Most, 1.f), Then / FMath::Max(S.Most, 1.f), bMoves ? 8.f : 6.f)]
		];
	}
	return List;
}

/** What it costs, as things and not as a sentence: the picture, what is there and what is needed. */
TSharedRef<SWidget> SDHHangar::Price(int32 Marks, const TMap<FName, int32>& Needs, float Seconds)
{
	const UDHPlayerProgress* Me = UDHPlayerProgress::Get(Owner.Get());
	TSharedRef<SHorizontalBox> Row = SNew(SHorizontalBox);
	const auto One = [&Row](TSharedRef<SWidget> Over, const FText& Under, bool bEnough)
	{
		Row->AddSlot().AutoWidth().Padding(0, 0, 8, 0)
		[
			SNew(SBorder).BorderImage(Flat()).BorderBackgroundColor(bEnough ? Light() : Red().CopyWithNewOpacity(0.18f)).Padding(FMargin(6, 4)).HAlign(HAlign_Center)
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[SNew(SBox).MinDesiredWidth(46).HeightOverride(36).HAlign(HAlign_Center).VAlign(VAlign_Center)[Over]]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[Words(Under, 12, true, FSlateColor(bEnough ? Ink() : Red()))]
			]
		];
	};
	if (Marks > 0)
	{
		One(SNew(STextBlock).Font(Font("Black", 19)).Text(FText::AsNumber(Marks)).ColorAndOpacity(Me->Now().Marks >= Marks ? Ink() : Red()), LOCTEXT("MarksWord", "marks"), Me->Now().Marks >= Marks);
	}
	for (const TPair<FName, int32>& N : Needs)
	{
		if (N.Value > 0)
		{
			const FDHItemDef* D = FDHCatalogue::Get().Item(N.Key);
			One(SNew(SBox).WidthOverride(36).HeightOverride(36).ToolTipText(D ? D->Name : FText::GetEmpty())[SNew(SScaleBox).Stretch(EStretch::ScaleToFit)[SNew(SImage).Image(Owner->Icon(N.Key))]],
				FText::Format(INVTEXT("{0} / {1}"), Me->Count(N.Key), N.Value), Me->Count(N.Key) >= N.Value);
		}
	}
	if (Seconds > 0.f)
	{
		One(SNew(STextBlock).Font(Font("Black", 19)).Text(FText::AsNumber(FMath::RoundToInt(Seconds))).ColorAndOpacity(Ink()), LOCTEXT("SecondsWord", "seconds"), true);
	}
	return Row;
}

/** Not every piece of it is there yet. */
bool SDHHangar::Lacks(const FDHPartDef& P) const
{
	const UDHMechProgress* Mine = UDHMechProgress::Get(Owner.Get());
	return P.Parts.ContainsByPredicate([Mine](FName N) { return !Mine->HasPart(N); });
}

/** What a thing is put together from, as pictures; or, on one of the pieces, what it goes into. Each leads to the part. */
TSharedRef<SWidget> SDHHangar::Pieces(const FDHPartDef& P)
{
	const FDHCatalogue& C = FDHCatalogue::Get();
	const UDHMechProgress* Mine = UDHMechProgress::Get(Owner.Get());
	const FDHPartDef* Whole = P.bAssembly ? C.Parts.FindByPredicate([&P](const FDHPartDef& Q) { return Q.Parts.Contains(P.Id); }) : &P;
	TSharedRef<SVerticalBox> V = SNew(SVerticalBox);
	if (!Whole)
	{
		return V;
	}
	int32 Made = 0;
	TSharedRef<SHorizontalBox> Row = SNew(SHorizontalBox);
	for (const FName N : Whole->Parts)
	{
		const FDHPartDef* Q = C.Part(N);
		const bool bMade = Mine->HasPart(N);
		Made += bMade;
		Row->AddSlot().FillWidth(1.f).Padding(2, 0)
		[
			SNew(SBox).HeightOverride(104)
			[
				Card([Id = P.Id, N] { return Id == N; }, [this, N] { Lift(N); },
					SNew(SOverlay)
					+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Top)[DHPartPicture(Owner.Get(), N, 104, 56, !bMade)]
					+ SOverlay::Slot().VAlign(VAlign_Bottom).HAlign(HAlign_Center)
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[Words(Q ? Q->Name : FText::GetEmpty(), 9, true)]
						+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[Words(bMade ? LOCTEXT("Made", "built") : LOCTEXT("ToMake", "to be built"), 9, false, FSlateColor(bMade ? Green() : Red()))]
					], FMargin(3, 4))
			]
		];
	}
	V->AddSlot().AutoHeight().Padding(0, 0, 0, 5)[Words(FText::Format(LOCTEXT("MadeOf", "{0}: {1} OF {2} PIECES BUILT"), Whole->Name.ToUpper(), Made, Whole->Parts.Num()), 12, true, FSlateColor(Red()))];
	V->AddSlot().AutoHeight()[Row];
	return V;
}

TSharedRef<SWidget> SDHHangar::PartSheet()
{
	const FDHCatalogue& C = FDHCatalogue::Get();
	const FDHPartDef* P = C.Part(Part);
	UDHMechProgress* Mine = UDHMechProgress::Get(Owner.Get());
	const UDHWorldProgress* World = UDHWorldProgress::Get(Owner.Get());
	const FDHSlotDef* S = C.Slot(P->Slot);
	const FName Id = Part;
	const bool bHave = Mine->HasPart(Id), bOpen = Mine->SlotOpen(*S), bOn = bHave && bOpen && Mine->Fitted(P->Machine, P->Slot) == Id, bBuilding = Mine->Now().Building == Id;
	const int32 Level = Mine->LevelOf(Id), Most = P->Level.IsEmpty() ? 0 : C.LevelUp.Most;
	TSharedRef<SVerticalBox> V = SNew(SVerticalBox);
	V->AddSlot().AutoHeight()[Words(S->Name.ToUpper(), 13, true, FSlateColor(Red()))];
	V->AddSlot().AutoHeight().Padding(0, 2, 0, 0)[DHTitle(P->Name, 36)];
	V->AddSlot().AutoHeight().Padding(0, 4, 0, 8)[Words(P->Text, 12, false, FSlateColor(Soft()), true)];
	V->AddSlot().AutoHeight()[Rule()];
	if (P->bAssembly || (P->Parts.Num() && !bHave))
	{
		V->AddSlot().AutoHeight().Padding(0, 8, 0, 8)[Pieces(*P)];
		V->AddSlot().AutoHeight()[Rule()];
	}
	if (P->Effects.Num())
	{
		V->AddSlot().AutoHeight().Padding(0, 8, 0, 8)[Effects(*P)];
		V->AddSlot().AutoHeight()[Rule()];
	}
	V->AddSlot().FillHeight(1.f).Padding(0, 8, 0, 6)
	[
		SNew(SScrollBox).ScrollBarThickness(FVector2D(5, 5)) + SScrollBox::Slot().Padding(0, 0, 8, 0)[Numbers(bOn || P->bAssembly ? NAME_None : Id)]
	];
	TSharedRef<SHorizontalBox> Buttons = SNew(SHorizontalBox);
	FText Why;
	if (!bHave)
	{
		if (bBuilding)
		{
			V->AddSlot().AutoHeight().Padding(0, 4)[Words(TAttribute<FText>::CreateLambda([Mine] { return FText::Format(LOCTEXT("InWork", "In the workshop, {0} s"), FMath::CeilToInt(Mine->Now().BuildLeft)); }), 15, true, FSlateColor(Green()))];
			V->AddSlot().AutoHeight().Padding(0, 4)[Gauge(TAttribute<float>::CreateLambda([Mine, P] { return 1.f - Mine->Now().BuildLeft / FMath::Max(P->Build, 1.f); }), {}, 10.f)];
		}
		else if (!World->Knows(P->Research))
		{
			const FDHResearchDef* R = C.Project(P->Research);
			Why = FText::Format(LOCTEXT("StudyFirst", "Needs research: {0}"), R ? R->Name : FText::GetEmpty());
			Buttons->AddSlot().AutoWidth()[Do(LOCTEXT("ToTree", "Show the research"), [this, R] { if (R) { Project = R->Id; } Leaf(EDHWatchPage::Works); }, R != nullptr)];
		}
		else
		{
			Why = Mine->WhyNotBuild(Id);
			V->AddSlot().AutoHeight().Padding(0, 4)[Price(P->Marks, P->Needs, P->Build)];
			Buttons->AddSlot().AutoWidth()[Do(LOCTEXT("Build", "Build it"), [this, Mine, Id] { if (Mine->Build(Id)) { Owner->Sound(TEXT("SW_DH_PowerUp"), 0.4f); Say(LOCTEXT("Begun", "The workshop has begun.")); } }, Why.IsEmpty())];
		}
	}
	else if (P->bAssembly)
	{
		const FDHPartDef* Whole = C.Parts.FindByPredicate([Id](const FDHPartDef& Q) { return Q.Parts.Contains(Id); });
		V->AddSlot().AutoHeight().Padding(0, 4)[Words(LOCTEXT("PieceReady", "Built, and waiting for the rest"), 15, true, FSlateColor(Green()))];
		if (Whole)
		{
			Buttons->AddSlot().AutoWidth()[Do(LOCTEXT("ToWhole", "Go to the weapon"), [this, N = Whole->Id] { Lift(N); }, true)];
		}
	}
	else
	{
		if (!bOn)
		{
			Why = Mine->WhyNotFit(P->Machine, Id);
			Buttons->AddSlot().AutoWidth().Padding(0, 0, 10, 0)[Do(LOCTEXT("Fit", "Fit it"), [this, Mine, Id, P] { if (Mine->Fit(P->Machine, Id)) { Owner->Sound(TEXT("SW_DH_PowerUp"), 0.4f); Say(FText::Format(LOCTEXT("Fitted", "{0} fitted."), P->Name)); } }, Why.IsEmpty())];
		}
		else if (Most && Level < Most)
		{
			Acts.Add({[] {}, false});		// Enter fits, and there is nothing to fit: upgrading stays on R
		}
		if (Most && Level < Most)
		{
			const FText No = Mine->WhyNotRaise(Id);
			int32 Cost, Plates, Gears;
			UDHMechProgress::PriceOfLevel(Level + 1, Cost, Plates, Gears);
			V->AddSlot().AutoHeight().Padding(0, 4)
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)[Words(FText::Format(LOCTEXT("LevelOf", "Level {0} of {1}"), Level, Most), 14, true)]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Pips(Id, 30)]
			];
			V->AddSlot().AutoHeight().Padding(0, 2)[Effects(*P, true)];
			V->AddSlot().AutoHeight().Padding(0, 4)[Price(Cost, {{TEXT("Plate"), Plates}, {TEXT("Gear"), Gears}}, 0.f)];
			Buttons->AddSlot().AutoWidth()[Do(LOCTEXT("Raise", "Upgrade"), [this, Mine, Id, P] { if (Mine->Raise(Id)) { Owner->Sound(TEXT("SW_DH_PowerUp"), 0.4f); Say(FText::Format(LOCTEXT("Raised2", "{0} upgraded."), P->Name)); } }, No.IsEmpty())];
			Why = Why.IsEmpty() ? No : Why;
		}
		else if (Most)
		{
			V->AddSlot().AutoHeight().Padding(0, 4)[SNew(SHorizontalBox) + SHorizontalBox::Slot().FillWidth(1.f)[Words(LOCTEXT("Highest", "Upgraded as far as it goes"), 14, true, FSlateColor(Green()))] + SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Pips(Id, 30)]];
		}
	}
	if (!Why.IsEmpty())
	{
		V->AddSlot().AutoHeight().Padding(0, 4, 0, 0)[Words(Why, 13, true, FSlateColor(Red()), true)];
	}
	V->AddSlot().AutoHeight().Padding(0, 8, 0, 0)[Buttons];
	return V;
}

// ---------------------------------------------------------------------------------------------- research
TSharedRef<SWidget> SDHHangar::Tree()
{
	const FDHCatalogue& C = FDHCatalogue::Get();
	const UDHWorldProgress* World = UDHWorldProgress::Get(Owner.Get());
	const UDHMechProgress* Mine = UDHMechProgress::Get(Owner.Get());
	constexpr float W = 196.f, H = 106.f, DX = 210.f, DY = 118.f;
	TSharedRef<SDHTreeLines> Lines = SNew(SDHTreeLines);
	TSharedRef<SCanvas> Nodes = SNew(SCanvas);
	int32 Known = 0;
	for (const FDHResearchDef& R : C.Research)
	{
		const FVector2f At(R.X * DX, R.Y * DY);
		for (const FName N : R.Needs)
		{
			if (const FDHResearchDef* From = C.Project(N))
			{
				Lines->Lines.Add(MakeTuple(FVector2f(From->X * DX + W, From->Y * DY + H * 0.5f), At + FVector2f(0, H * 0.5f), World->Knows(N)));
			}
		}
		const FName Id = R.Id;
		const bool bKnown = World->Knows(Id), bAt = World->Now().Project == Id, bCan = World->WhyNotStudy(Id).IsEmpty();
		const bool bReached = !R.Needs.ContainsByPredicate([World](FName N) { return !World->Knows(N); });
		const bool bPaper = R.Paper.IsNone() || UDHPlayerProgress::Get(Owner.Get())->Count(R.Paper) > 0;
		Known += bKnown;
		const FDHPartDef* P = C.Parts.FindByPredicate([Id](const FDHPartDef& Q) { return Q.Research == Id; });
		const FText Mark = bKnown ? LOCTEXT("TagKnown", "RESEARCHED") : bAt ? LOCTEXT("TagAt", "AT WORK") : bCan ? LOCTEXT("TagReady", "READY") : bReached && !bPaper ? LOCTEXT("TagPaper", "PLANS MISSING") : bReached ? FText::Format(LOCTEXT("TagCost", "{0} MARKS"), R.Marks) : LOCTEXT("TagLocked", "LOCKED");
		Nodes->AddSlot().Position(FVector2D(At)).Size(FVector2D(W, H))
		[
			Card([this, Id] { return Project == Id; }, [this, Id] { Study(Id); },
				SNew(SOverlay)
				+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Top)[DHPartPicture(Owner.Get(), P ? P->Id : NAME_None, 122, 66, !bKnown && !(bReached && bPaper))]
				+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Top)[SNew(SBorder).BorderImage(Flat()).BorderBackgroundColor(bKnown ? Green() : bAt ? Red() : bCan ? Ink() : Soft()).Padding(FMargin(5, 1))[Words(Mark, 8, true, FSlateColor(Light()))]]
				+ SOverlay::Slot().VAlign(VAlign_Bottom)
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot().AutoHeight()[SNew(STextBlock).Font(Font("BoldCondensed", R.Name.ToString().Len() > 17 ? 12 : 14)).Text(R.Name.ToUpper()).ColorAndOpacity(bKnown || (bReached && bPaper) ? Ink() : Soft())]
					+ SVerticalBox::Slot().AutoHeight().Padding(0, 2, 0, 0)
					[
						SNew(SBox).Visibility(bAt ? EVisibility::HitTestInvisible : EVisibility::Collapsed)[Gauge(TAttribute<float>::CreateLambda([World, T = R.Time] { return 1.f - World->Now().ProjectLeft / FMath::Max(T, 1.f); }), {}, 6.f)]
					]
				], FMargin(8, 6), [bKnown, bAt, bCan] { return bKnown ? Green() : bAt ? Red() : bCan ? Ink() : Soft().CopyWithNewOpacity(0.45f); })
		];
	}
	// the two benches at work: the engineers and the workshop
	const auto Desk = [](const FText& Name, TAttribute<FText> What, TAttribute<float> Far)
	{
		return SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()[SNew(SHorizontalBox) + SHorizontalBox::Slot().FillWidth(1.f)[Words(Name, 11, false, FSlateColor(Soft()))] + SHorizontalBox::Slot().AutoWidth()[Words(What, 12, true)]]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 3, 0, 0)[Gauge(Far, {}, 7.f)];
	};
	const auto At = [World] { return FDHCatalogue::Get().Project(World->Now().Project); };
	const auto Made = [Mine] { return FDHCatalogue::Get().Part(Mine->Now().Building); };
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight()
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()[Words(FText::Format(LOCTEXT("KnownOf", "{0} OF {1} FOUND OUT"), Known, C.Research.Num()), 12, true, FSlateColor(Red()))]
				+ SVerticalBox::Slot().AutoHeight()[SNew(STextBlock).Font(Font("BoldCondensed", 34)).Text(LOCTEXT("ResearchHead", "RESEARCH")).ColorAndOpacity(Ink())]
			]
			+ SHorizontalBox::Slot().FillWidth(1.f).Padding(34, 0, 0, 0).VAlign(VAlign_Center)
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()
				[
					Desk(LOCTEXT("Engineers", "Engineers"), TAttribute<FText>::CreateLambda([World, At] { const FDHResearchDef* R = At(); return !World->Now().bResearch ? LOCTEXT("NoAccess", "meet the head engineer") : R ? FText::Format(LOCTEXT("Timed", "{0}, {1} s"), R->Name, FMath::CeilToInt(World->Now().ProjectLeft)) : LOCTEXT("Idle", "idle"); }),
						TAttribute<float>::CreateLambda([World, At] { const FDHResearchDef* R = At(); return R ? 1.f - World->Now().ProjectLeft / FMath::Max(R->Time, 1.f) : 0.f; }))
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 7, 0, 0)
				[
					Desk(LOCTEXT("Workshop", "Workshop"), TAttribute<FText>::CreateLambda([Mine, Made] { const FDHPartDef* P = Made(); return P ? FText::Format(LOCTEXT("Timed", "{0}, {1} s"), P->Name, FMath::CeilToInt(Mine->Now().BuildLeft)) : LOCTEXT("Idle", "idle"); }),
						TAttribute<float>::CreateLambda([Mine, Made] { const FDHPartDef* P = Made(); return P ? 1.f - Mine->Now().BuildLeft / FMath::Max(P->Build, 1.f) : 0.f; }))
				]
			]
		]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 10, 0, 14)[Rule()]
		+ SVerticalBox::Slot().FillHeight(1.f)[SNew(SOverlay) + SOverlay::Slot()[Lines] + SOverlay::Slot()[Nodes]];
}

TSharedRef<SWidget> SDHHangar::ProjectSheet()
{
	const FDHCatalogue& C = FDHCatalogue::Get();
	const FDHResearchDef* R = C.Project(Project);
	UDHWorldProgress* World = UDHWorldProgress::Get(Owner.Get());
	if (!R)
	{
		return SNullWidget::NullWidget;
	}
	const FName Id = Project;
	const FDHPartDef* P = C.Parts.FindByPredicate([Id](const FDHPartDef& Q) { return Q.Research == Id; });
	TSharedRef<SVerticalBox> V = SNew(SVerticalBox);
	V->AddSlot().AutoHeight()[Words(FText::FromString(R->Branch.ToString().ToUpper()), 13, true, FSlateColor(Red()))];
	V->AddSlot().AutoHeight().Padding(0, 2, 0, 0)[DHTitle(R->Name, 36)];
	V->AddSlot().AutoHeight().Padding(0, 4, 0, 6)[Words(R->Text, 12, false, FSlateColor(Soft()), true)];
	V->AddSlot().AutoHeight()[Rule()];
	if (P)
	{
		V->AddSlot().AutoHeight().HAlign(HAlign_Center).Padding(0, 6, 0, 0)[DHPartPicture(Owner.Get(), P->Id, 340, 170)];
		V->AddSlot().AutoHeight().Padding(0, 2, 0, 6)[Effects(*P)];
		V->AddSlot().AutoHeight()[Rule()];
		V->AddSlot().FillHeight(1.f).Padding(0, 8, 0, 6)[SNew(SScrollBox).ScrollBarThickness(FVector2D(5, 5)) + SScrollBox::Slot().Padding(0, 0, 8, 0)[Numbers(P->Id, true)]];
	}
	else
	{
		V->AddSlot().FillHeight(1.f)[SNew(SSpacer)];
	}
	if (World->Knows(Id))
	{
		V->AddSlot().AutoHeight().Padding(0, 4)[Words(LOCTEXT("Known", "Researched"), 16, true, FSlateColor(Green()))];
		if (P)
		{
			V->AddSlot().AutoHeight().HAlign(HAlign_Left).Padding(0, 6, 0, 0)[Do(LOCTEXT("ToBench", "Go to the part"), [this, P] { Machine = P->Machine; Bench(P->Slot, P->Id); Leaf(EDHWatchPage::Mech); }, true)];
		}
	}
	else if (World->Now().Project == Id)
	{
		V->AddSlot().AutoHeight().Padding(0, 4)[Words(TAttribute<FText>::CreateLambda([World] { return FText::Format(LOCTEXT("AtIt", "The engineers are at it: {0} s"), FMath::CeilToInt(World->Now().ProjectLeft)); }), 15, true, FSlateColor(Red()))];
		V->AddSlot().AutoHeight().Padding(0, 4)[Gauge(TAttribute<float>::CreateLambda([World, T = R->Time] { return 1.f - World->Now().ProjectLeft / FMath::Max(T, 1.f); }), {}, 10.f)];
	}
	else
	{
		const FText Why = World->WhyNotStudy(Id);
		TMap<FName, int32> Cost;
		if (!R->Paper.IsNone())
		{
			Cost.Add(R->Paper, 1);
		}
		Cost.Add(TEXT("Notes"), R->Notes);
		V->AddSlot().AutoHeight().Padding(0, 4)[Price(R->Marks, Cost, R->Time)];
		if (!Why.IsEmpty())
		{
			V->AddSlot().AutoHeight().Padding(0, 4, 0, 0)[Words(Why, 13, true, FSlateColor(Red()), true)];
		}
		if (!World->Now().bResearch)
		{
			// nothing can be begun before she has met the head engineer: the way there instead of a dead button
			V->AddSlot().AutoHeight().HAlign(HAlign_Left).Padding(0, 8, 0, 0)[Do(LOCTEXT("ToHead", "Show me the way"), [this]
			{
				if (const UDHIntroductionSubsystem* Intro = UDHIntroductionSubsystem::Get(Owner.Get()))
				{
					Intro->Lead();
					Owner->Sound(TEXT("SW_DH_PenTick"), 0.6f);
					Say(LOCTEXT("HeadLed", "The head engineer is marked on your map."));
				}
			}, true)];
			return V;
		}
		V->AddSlot().AutoHeight().HAlign(HAlign_Left).Padding(0, 8, 0, 0)[Do(LOCTEXT("Study", "Begin research"), [this, World, Id] { if (World->Study(Id)) { Owner->Sound(TEXT("SW_DH_PaperOpen"), 0.6f); Say(LOCTEXT("StudyBegun", "The engineers have begun.")); } }, Why.IsEmpty())];
	}
	return V;
}
}

#undef LOCTEXT_NAMESPACE
