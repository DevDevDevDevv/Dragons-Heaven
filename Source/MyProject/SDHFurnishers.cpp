#include "SDHFurnishers.h"

#include "DHFurnishings.h"
#include "DHKeys.h"
#include "DHPaper.h"
#include "DHProgress.h"
#include "DHShowroom.h"
#include "DHWatchSubsystem.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/DrawElements.h"
#include "SDHBoutique.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SUniformGridPanel.h"
#include "Widgets/Layout/SWrapBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SLeafWidget.h"

#define LOCTEXT_NAMESPACE "DHFurnishers"

namespace DHUi
{
using namespace DHSheet;

namespace DHFurnishLook
{
	constexpr float WindowW = UDHBoutiqueSubsystem::WindowW, WindowH = UDHBoutiqueSubsystem::WindowH;
	constexpr float SheetX = UDHBoutiqueSubsystem::LookEdge, SheetY = 34.f, SheetW = 1096.f, SheetH = 832.f;
	constexpr int32 All = -1, Own = int32(EDHFurnishKind::Num);
}

// ---------------------------------------------------------------------------------------------- the drawing to scale
class SDHMeasure : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SDHMeasure) {}
		SLATE_ARGUMENT(FVector, Piece)
		SLATE_ARGUMENT(EDHSurface, Surface)
		SLATE_ARGUMENT(FVector2D, Size)
	SLATE_END_ARGS()
	void Construct(const FArguments& Args)
	{
		Piece = FVector3f(Args._Piece);
		Surface = Args._Surface;
		Want = Args._Size;
		SetVisibility(EVisibility::HitTestInvisible);
	}
	virtual FVector2D ComputeDesiredSize(float) const override { return Want; }
	virtual int32 OnPaint(const FPaintArgs&, const FGeometry& Geo, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const override
	{
		const FVector2f S = Geo.GetLocalSize();
		// from the floor up: a person of 172 cm, and beside her the box the piece fills, drawn a little from the side
		constexpr float Tall = 172.f, Broad = 62.f, Slant = 0.42f;
		const float Lift = Surface == EDHSurface::Ceiling ? FMath::Max(260.f - Piece.Z, 0.f) : Surface == EDHSurface::Wall ? FMath::Max(150.f - Piece.Z * 0.5f, 20.f) : 0.f;
		const float DX = Piece.Y * Slant * 0.86f, DY = Piece.Y * Slant * 0.5f;
		const float High = FMath::Max(Tall, Lift + Piece.Z + DY), Wide = Broad + 34.f + Piece.X + DX;
		const float K = FMath::Min((S.X - 74.f) / Wide, (S.Y - 40.f) / High);
		if (K <= 0.f)
		{
			return Layer;
		}
		const FVector2f Zero((S.X - 40.f - Wide * K) * 0.5f, S.Y - 24.f);
		const auto At = [&](float X, float Z) { return Zero + FVector2f(X, -Z) * K; };
		const auto Lines = [&](const TArray<FVector2f>& P, const FLinearColor& C, float Thick, int32 Up) { FSlateDrawElement::MakeLines(Out, Layer + Up, Geo.ToPaintGeometry(), P, ESlateDrawEffect::None, C, true, Thick); };
		const auto Fill = [&](const TArray<FVector2f>& P, const FLinearColor& C, int32 Up)
		{
			TArray<FSlateVertex> V;
			TArray<SlateIndex> I;
			for (int32 N = 0; N < P.Num(); ++N)
			{
				V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(Geo.GetAccumulatedRenderTransform(), P[N], FVector2f(0, 0), C.ToFColor(true)));
				if (N > 1)
				{
					I.Append({SlateIndex(0), SlateIndex(N - 1), SlateIndex(N)});
				}
			}
			FSlateDrawElement::MakeCustomVerts(Out, Layer + Up, FSlateApplication::Get().GetRenderer()->GetResourceHandle(*FCoreStyle::Get().GetBrush("WhiteBrush")), V, I, nullptr, 0, 0);
		};
		Lines({FVector2f(2.f, Zero.Y), FVector2f(S.X - 2.f, Zero.Y)}, Ink(), 2.f, 2);
		// her
		{
			const float M = Broad * 0.5f;
			const FLinearColor C = Soft().CopyWithNewOpacity(0.75f);
			Disc(Out, Layer + 1, Geo, At(M, 160.f), 11.5f * K, C, C);
			Fill({At(M - 19, 143), At(M + 19, 143), At(M + 15, 92), At(M - 15, 92)}, C, 1);
			for (const int32 Side : {-1, 1})
			{
				Fill({At(M + Side * 1.5f, 93), At(M + Side * 15, 93), At(M + Side * 12, 0), At(M + Side * 3, 0)}, C, 1);
				Fill({At(M + Side * 20, 142), At(M + Side * 27, 138), At(M + Side * 26, 82), At(M + Side * 21, 82)}, C, 1);
			}
		}
		// the piece
		const float X = Broad + 34.f, W = Piece.X, H = Piece.Z;
		Fill({At(X, Lift), At(X + W, Lift), At(X + W, Lift + H), At(X, Lift + H)}, Red().CopyWithNewOpacity(0.32f), 3);
		Fill({At(X, Lift + H), At(X + W, Lift + H), At(X + W + DX, Lift + H + DY), At(X + DX, Lift + H + DY)}, Red().CopyWithNewOpacity(0.18f), 3);
		Fill({At(X + W, Lift), At(X + W + DX, Lift + DY), At(X + W + DX, Lift + H + DY), At(X + W, Lift + H)}, Red().CopyWithNewOpacity(0.45f), 3);
		Lines({At(X, Lift), At(X + W, Lift), At(X + W, Lift + H), At(X, Lift + H), At(X, Lift)}, Ink(), 2.2f, 4);
		Lines({At(X, Lift + H), At(X + DX, Lift + H + DY), At(X + W + DX, Lift + H + DY), At(X + W + DX, Lift + DY), At(X + W, Lift)}, Ink(), 1.8f, 4);
		Lines({At(X + W, Lift + H), At(X + W + DX, Lift + H + DY)}, Ink(), 1.8f, 4);
		if (Surface == EDHSurface::Ceiling)
		{
			Lines({At(X - 12, 262), At(X + W + DX + 12, 262)}, Ink(), 2.f, 4);
		}
		// its measures, in metres
		const TSharedRef<FSlateFontMeasure> Rule = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
		const FSlateFontInfo F = Font("Bold", 12);
		const auto Put = [&](float Cm, const FVector2f& Where, float AlignX)
		{
			FNumberFormattingOptions O;
			O.MinimumFractionalDigits = O.MaximumFractionalDigits = Cm < 20.f ? 2 : 1;
			const FText T = FText::AsNumber(Cm * 0.01f, &O);
			const FVector2f Of(Rule->Measure(T, F));
			FSlateDrawElement::MakeText(Out, Layer + 6, Geo.ToPaintGeometry(Of, FSlateLayoutTransform(Where - FVector2f(Of.X * AlignX, 0.f))), T, F, ESlateDrawEffect::None, Ink());
		};
		Put(W, FVector2f(At(X + W * 0.5f, 0).X, Zero.Y + 4.f), 0.5f);
		Put(Piece.Y, FVector2f(At(X + W + DX * 0.5f, 0).X + 16.f, Zero.Y + 4.f), 0.f);
		Put(H, At(X + W + DX, Lift + DY + H * 0.5f) + FVector2f(7.f, -8.f), 0.f);
		return Layer + 6;
	}

private:
	FVector3f Piece = FVector3f(50.f);
	EDHSurface Surface = EDHSurface::Floor;
	FVector2D Want;
};

TSharedRef<SWidget> FurnitureMeasure(const FDHFurnitureDef& D, FVector2D Size) { return SNew(SDHMeasure).Piece(D.Size).Surface(D.Surface).Size(Size); }

TSharedRef<SWidget> FurnitureMarks(const FDHFurnitureDef& D)
{
	TSharedRef<SWrapBox> Row = SNew(SWrapBox).UseAllottedSize(true).InnerSlotPadding(FVector2D(7, 7));
	const auto Add = [&Row](const FText& Big, const FText& Small, bool bRed = false)
	{
		Row->AddSlot()
		[
			SNew(SBorder).BorderImage(Flat()).BorderBackgroundColor(FSlateColor(Ink().CopyWithNewOpacity(0.55f))).Padding(1.5f)
			[
				SNew(SBorder).BorderImage(Flat()).BorderBackgroundColor(FSlateColor(Light())).Padding(FMargin(10, 4, 10, 5))
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[Words(Big, 17, true, FSlateColor(bRed ? Red() : Ink()))]
					+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[Words(Small, 11, false, FSlateColor(Soft()))]
				]
			]
		];
	};
	int32 Lie = 0, Sit = 0;
	for (const FDHSeatDef& S : D.Seats)
	{
		++(S.Kind == EDHSeatKind::Lie ? Lie : Sit);
	}
	if (Lie)
	{
		Add(FText::AsNumber(Lie), Lie > 1 ? LOCTEXT("Sleep2", "sleep in it") : LOCTEXT("Sleeps", "sleeps in it"), true);
	}
	if (Sit)
	{
		Add(FText::AsNumber(Sit), Sit > 1 ? LOCTEXT("Sit2", "sit on it") : LOCTEXT("Sits", "sits on it"), true);
	}
	if (D.Lamp.Reach > 0.f)
	{
		Add(FText::Format(LOCTEXT("Metres", "{0} m"), FMath::RoundToInt(D.Lamp.Reach * 0.01f)), LOCTEXT("Lights", "of light"), true);
	}
	switch (D.Use)
	{
	case EDHFurnitureUse::Desk: Add(LOCTEXT("Desk", "Research"), LOCTEXT("DeskUse", "to work at"), true); break;
	case EDHFurnitureUse::Storage: Add(LOCTEXT("Store", "Belongings"), LOCTEXT("StoreUse", "to look through"), true); break;
	case EDHFurnitureUse::Bed: Add(LOCTEXT("Rest", "Rest"), LOCTEXT("RestUse", "until an hour you choose"), true); break;
	default: break;
	}
	if (D.Top > 0.f)
	{
		Add(LOCTEXT("Top", "Top"), LOCTEXT("TopUse", "things stand on it"));
	}
	static const FText Where[] = {LOCTEXT("Floor", "Floor"), LOCTEXT("Wall", "Wall"), LOCTEXT("Ceiling", "Ceiling"), LOCTEXT("Rug", "Floor"), LOCTEXT("OnTop", "Table")};
	static const FText How[] = {LOCTEXT("FloorHow", "stands on it"), LOCTEXT("WallHow", "hangs there"), LOCTEXT("CeilingHow", "hangs there"), LOCTEXT("RugHow", "lies flat"), LOCTEXT("OnTopHow", "or shelf, or floor")};
	Add(Where[int32(D.Surface)], How[int32(D.Surface)]);
	return Row;
}

// ---------------------------------------------------------------------------------------------- the sheet
void SDHFurnishers::Construct(const FArguments& Args)
{
	using namespace DHFurnishLook;
	Owner = Args._Owner;
	Shelves.Add(All);
	for (int32 I = 0; I < int32(EDHFurnishKind::Num); ++I)
	{
		if (FDHFurnitureList::Get().Pieces.ContainsByPredicate([I](const FDHFurnitureDef& D) { return int32(D.Category) == I && !D.bStart; }))
		{
			Shelves.Add(I);
		}
	}
	Shelves.Add(Own);
	const UDHPlayerProgress* Me = UDHPlayerProgress::Get(Owner.Get());
	const auto Mark = [this] { bDirty = true; };
	if (UDHFurnishings* Store = UDHFurnishings::Get(Owner.Get()))
	{
		Handles[0] = Store->OnChanged.AddLambda(Mark);
		Handles[1] = UDHPlayerProgress::Get(Owner.Get())->OnChanged.AddLambda(Mark);
	}
	TSharedRef<SHorizontalBox> Links = SNew(SHorizontalBox);
	for (int32 I = 0; I < Shelves.Num(); ++I)
	{
		const int32 Of = Shelves[I];
		Links->AddSlot().AutoWidth().Padding(0, 0, 14, 0)
		[
			Link(Of == All ? LOCTEXT("All", "Everything") : Of == Own ? LOCTEXT("Own", "Your own") : UDHFurnishings::KindName(EDHFurnishKind(Of)), [this, I] { return Shelf == I; }, [this, I] { Go(I); }, 14)
		];
	}
	ChildSlot
	[
		SNew(SScaleBox).Stretch(EStretch::ScaleToFit).HAlign(HAlign_Right).VAlign(VAlign_Center)
		[
			SAssignNew(Whole, SBox).WidthOverride(WindowW).HeightOverride(WindowH).Padding(FMargin(SheetX, SheetY, WindowW - SheetX - SheetW, WindowH - SheetY - SheetH))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().Padding(46, 30, 46, 0)
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Bottom)[Words(LOCTEXT("House", "The Joiner's House"), 28, true)]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom).Padding(0, 0, 0, 4)
					[
						Words(TAttribute<FText>::CreateLambda([Me] { return Me ? FText::Format(LOCTEXT("Marks", "You have {0} marks"), Me->GetMarks()) : FText::GetEmpty(); }), 16, true, FSlateColor(Red()))
					]
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(46, 12, 46, 10)[Rule()]
				+ SVerticalBox::Slot().AutoHeight().Padding(46, 0, 46, 14)[Links]
				+ SVerticalBox::Slot().FillHeight(1.f).Padding(46, 0, 46, 0)
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().AutoWidth()[SAssignNew(Board, SBox).WidthOverride(626)]
					+ SHorizontalBox::Slot().FillWidth(1.f).Padding(30, 0, 0, 0)[SAssignNew(Detail, SBox)]
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(46, 8, 46, 0)[Rule()]
				+ SVerticalBox::Slot().AutoHeight().Padding(46, 10, 46, 24)
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)[Words(TAttribute<FText>::CreateLambda([this] { return Answer; }), 15, true, FSlateColor(Red()))]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Words(LOCTEXT("Keys", "Q  E  shelves      Arrows, Enter      Drag, or Z  X, to turn      Wheel  nearer      Esc  leaves"), 13, false, FSlateColor(Soft()))]
				]
			]
		]
	];
	Whole->SetRenderOpacity(0.f);
	Build();
	if (Owner.IsValid() && Goods.Num())
	{
		Owner->Show(Goods[Cursor]);
	}
}

SDHFurnishers::~SDHFurnishers()
{
	if (UDHFurnishings* Store = UDHFurnishings::Get(Owner.Get()))
	{
		Store->OnChanged.Remove(Handles[0]);
		UDHPlayerProgress::Get(Owner.Get())->OnChanged.Remove(Handles[1]);
	}
}

void SDHFurnishers::Tick(const FGeometry& Geo, const double Now, const float Delta)
{
	SCompoundWidget::Tick(Geo, Now, Delta);
	Shown = FMath::FInterpConstantTo(Shown, 1.f, Delta, 4.f);
	Whole->SetRenderOpacity(FMath::Clamp(Shown * 2.f - 1.f, 0.f, 1.f));
	if (bDirty)
	{
		Build();
	}
}

void SDHFurnishers::Build()
{
	bDirty = false;
	const UDHFurnishings* Store = UDHFurnishings::Get(Owner.Get());
	if (!Store)
	{
		return;
	}
	const int32 Of = Shelves[Shelf];
	const FName Was = Goods.IsValidIndex(Cursor) ? Goods[Cursor] : NAME_None;
	Goods.Reset();
	for (const FDHFurnitureDef& D : FDHFurnitureList::Get().Pieces)
	{
		if (Of == DHFurnishLook::Own ? Store->Free(D.Id) + Store->Standing(D.Id) > 0 : !D.bStart && (Of == DHFurnishLook::All || int32(D.Category) == Of))
		{
			Goods.Add(D.Id);
		}
	}
	Goods.StableSort([](const FName& A, const FName& B) { return FDHFurnitureList::Find(A)->Category < FDHFurnitureList::Find(B)->Category; });
	Cursor = FMath::Clamp(Was.IsNone() || !Goods.Contains(Was) ? Cursor : Goods.IndexOfByKey(Was), 0, FMath::Max(Goods.Num() - 1, 0));
	const float Offset = Scroll.IsValid() ? Scroll->GetScrollOffset() : 0.f;
	TSharedRef<SUniformGridPanel> Grid = SNew(SUniformGridPanel).SlotPadding(FMargin(0, 0, 10, 10));
	Tiles.Reset();
	for (int32 I = 0; I < Goods.Num(); ++I)
	{
		Tiles.Add(Tile(I));
		Grid->AddSlot(I % Columns, I / Columns)[Tiles.Last().ToSharedRef()];
	}
	SAssignNew(Scroll, SScrollBox).ScrollBarThickness(FVector2D(5, 5)) + SScrollBox::Slot().HAlign(Goods.Num() ? HAlign_Left : HAlign_Fill)[Goods.Num() ? StaticCastSharedRef<SWidget>(Grid) : Words(LOCTEXT("Empty", "You have no furniture put by. What you buy waits here until you put it up at home."), 16, false, FSlateColor(Soft()), true)];
	Board->SetContent(Scroll.ToSharedRef());
	Scroll->SetScrollOffset(Offset);
	BuildDetail();
	if (Owner.IsValid())
	{
		// the last of a kind sold from her own shelf: the step shows what the page now shows
		Owner->Show(Goods.IsValidIndex(Cursor) ? Goods[Cursor] : NAME_None);
	}
}

TSharedRef<SWidget> SDHFurnishers::Tile(int32 Index)
{
	const FDHFurnitureDef& D = *FDHFurnitureList::Find(Goods[Index]);
	const UDHFurnishings* Store = UDHFurnishings::Get(Owner.Get());
	const int32 Free = Store->Free(D.Id);
	const bool bCan = Store->WhyNotBuy(D.Id).IsEmpty();
	return SNew(SButton).ButtonStyle(Bare()).ContentPadding(0).IsFocusable(false).Cursor(EMouseCursor::Hand)
		.OnClicked_Lambda([this, Index] { Choose(Index); return FReply::Handled(); })
		[
			SNew(SBox).WidthOverride(144).HeightOverride(186)
			[
				SNew(SBorder).BorderImage(Flat()).Padding(2.5f)
				.BorderBackgroundColor_Lambda([this, Index] { return FSlateColor(Cursor == Index ? Red() : Ink().CopyWithNewOpacity(0.28f)); })
				[
					SNew(SBorder).BorderImage(Flat()).Padding(FMargin(8, 6, 8, 6))
					.BorderBackgroundColor_Lambda([this, Index] { return FSlateColor(Cursor == Index ? Wash() : Light()); })
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
						[
							SNew(SBox).WidthOverride(124).HeightOverride(112)[SNew(SScaleBox).Stretch(EStretch::ScaleToFit)[SNew(SImage).Image(UDHWatchSubsystem::Get(Owner.Get())->Icon(D.Id))]]
						]
						+ SVerticalBox::Slot().FillHeight(1.f).VAlign(VAlign_Center)[Words(D.Name, 12, true, FSlateColor(Ink()), true)]
						+ SVerticalBox::Slot().AutoHeight()
						[
							SNew(SHorizontalBox)
							+ SHorizontalBox::Slot().FillWidth(1.f)[Words(FText::Format(LOCTEXT("Price", "{0} marks"), D.Price), 13, true, FSlateColor(bCan ? Red() : Soft()))]
							+ SHorizontalBox::Slot().AutoWidth()[Words(Free ? FText::Format(LOCTEXT("Times", "x {0}"), Free) : FText::GetEmpty(), 13, true, FSlateColor(Green()))]
						]
					]
				]
			]
		];
}

void SDHFurnishers::BuildDetail()
{
	Acts[0] = Acts[1] = nullptr;
	UDHFurnishings* Store = UDHFurnishings::Get(Owner.Get());
	const FDHFurnitureDef* D = Goods.IsValidIndex(Cursor) ? FDHFurnitureList::Find(Goods[Cursor]) : nullptr;
	if (!D || !Store)
	{
		Detail->SetContent(SNullWidget::NullWidget);
		return;
	}
	const FName Id = D->Id;
	const int32 Free = Store->Free(Id), Standing = Store->Standing(Id);
	TSharedRef<SVerticalBox> V = SNew(SVerticalBox);
	V->AddSlot().AutoHeight()[Words(UDHFurnishings::KindName(D->Category), 13, false, FSlateColor(Soft()))];
	V->AddSlot().AutoHeight().Padding(0, 0, 0, 8)[Words(D->Name, 25, true, FSlateColor(Ink()), true)];
	V->AddSlot().AutoHeight().HAlign(HAlign_Center)[FurnitureMeasure(*D, FVector2D(336, 186))];
	V->AddSlot().AutoHeight().Padding(0, 10, 0, 12)[FurnitureMarks(*D)];
	V->AddSlot().AutoHeight()[Words(D->Text, 14, false, FSlateColor(Soft()), true)];
	V->AddSlot().FillHeight(1.f)[SNullWidget::NullWidget];
	if (Free || Standing)
	{
		V->AddSlot().AutoHeight().Padding(0, 0, 0, 6)[Words(FText::Format(LOCTEXT("Have", "Yours: {0} put by, {1} put up at home"), Free, Standing), 14, true, FSlateColor(Green()), true)];
	}
	const FText Why = Store->WhyNotBuy(Id);
	const auto Button = [this](int32 N, FText Text, TFunction<void()> Click, bool bCan)
	{
		Acts[N] = bCan ? Click : TFunction<void()>();
		return Plate(Text, Click, bCan, N ? INVTEXT("R") : LOCTEXT("Enter", "Enter"));
	};
	V->AddSlot().AutoHeight().Padding(0, 0, 0, 8)[Words(FText::Format(LOCTEXT("Price", "{0} marks"), D->Price), 24, true, FSlateColor(Red()))];
	TSharedRef<SHorizontalBox> Do = SNew(SHorizontalBox);
	Do->AddSlot().AutoWidth().Padding(0, 0, 10, 0)[Button(0, LOCTEXT("Buy", "Buy it"), [this, Store, Id, Name = D->Name]
	{
		if (Store->Buy(Id))
		{
			UDHWatchSubsystem::Get(Owner.Get())->Sound(TEXT("SW_DH_PaperOpen"), 0.6f);
			Answer = FText::Format(LOCTEXT("Bought", "{0}: yours."), Name);
		}
	}, Why.IsEmpty())];
	if (Free)
	{
		Do->AddSlot().AutoWidth()[Button(1, FText::Format(LOCTEXT("Sell", "Sell one, {0} marks"), Store->Worth(Id)), [this, Store, Id, Name = D->Name]
		{
			if (Store->Sell(Id))
			{
				UDHWatchSubsystem::Get(Owner.Get())->Sound(TEXT("SW_DH_PenTick"), 0.6f);
				Answer = FText::Format(LOCTEXT("Sold", "{0}: sold."), Name);
			}
		}, Store->WhyNotSell(Id).IsEmpty())];
	}
	V->AddSlot().AutoHeight()[Do];
	V->AddSlot().AutoHeight().Padding(0, 6, 0, 4)[SNew(SBox).MinDesiredHeight(20)[Words(Why, 13, true, FSlateColor(Red()), true)]];
	Detail->SetContent(V);
}

// ---------------------------------------------------------------------------------------------- what the player does
void SDHFurnishers::Go(int32 To)
{
	Shelf = (To + Shelves.Num()) % Shelves.Num();
	Cursor = 0;
	Goods.Reset();
	Scroll.Reset();
	Build();
	Choose(0);
	if (Owner.IsValid() && !Goods.Num())
	{
		Owner->Show(NAME_None);
	}
}

void SDHFurnishers::Choose(int32 Index)
{
	Answer = FText::GetEmpty();
	if (!Goods.IsValidIndex(Index) || !Owner.IsValid())
	{
		return;
	}
	Cursor = Index;
	UDHWatchSubsystem::Get(Owner.Get())->Sound(TEXT("SW_DH_PenTick"), 0.5f);
	Owner->Nearer(Near = 0.f);
	Owner->Show(Goods[Index]);
	if (Scroll.IsValid() && Tiles.IsValidIndex(Index))
	{
		Scroll->ScrollDescendantIntoView(Tiles[Index], true);
	}
	BuildDetail();
}

void SDHFurnishers::Press(int32 Button)
{
	if (Acts[Button])
	{
		const TFunction<void()> Click = Acts[Button];		// the page may be built anew under it
		Click();
	}
}

void SDHFurnishers::Close()
{
	// closing takes this widget away: it must last until the call is over
	const TSharedRef<SWidget> Keep = AsShared();
	if (UDHWatchSubsystem* W = UDHWatchSubsystem::Get(Owner.Get()))
	{
		W->CloseSheet();
	}
}

FReply SDHFurnishers::OnKeyDown(const FGeometry& Geo, const FKeyEvent& Event)
{
	const FKey K = Event.GetKey();
	if (!Owner.IsValid())
	{
		return FReply::Handled();
	}
	if (K == EKeys::Escape || K == EKeys::Gamepad_FaceButton_Right || (FDHKeys::Is(EDHAct::Use, K) && !Event.IsRepeat()))
	{
		Close();
	}
	else if (K == EKeys::Q || K == EKeys::Gamepad_LeftShoulder)
	{
		Go(Shelf - 1);
	}
	else if (K == EKeys::E || K == EKeys::Tab || K == EKeys::Gamepad_RightShoulder)
	{
		Go(Shelf + 1);
	}
	else if (K == EKeys::Left || K == EKeys::A || K == EKeys::Gamepad_DPad_Left)
	{
		Choose(FMath::Max(Cursor - 1, 0));
	}
	else if (K == EKeys::Right || K == EKeys::D || K == EKeys::Gamepad_DPad_Right)
	{
		Choose(FMath::Min(Cursor + 1, Goods.Num() - 1));
	}
	else if (K == EKeys::Up || K == EKeys::W || K == EKeys::Gamepad_DPad_Up)
	{
		Choose(Cursor >= Columns ? Cursor - Columns : Cursor);
	}
	else if (K == EKeys::Down || K == EKeys::S || K == EKeys::Gamepad_DPad_Down)
	{
		Choose(FMath::Min(Cursor + Columns, Goods.Num() - 1));
	}
	else if (K == EKeys::Z || K == EKeys::Gamepad_LeftTrigger)
	{
		Owner->TurnPiece(-22.5f);
	}
	else if (K == EKeys::X || K == EKeys::Gamepad_RightTrigger)
	{
		Owner->TurnPiece(22.5f);
	}
	else if ((K == EKeys::Enter || K == EKeys::SpaceBar || K == EKeys::Gamepad_FaceButton_Bottom) && !Event.IsRepeat())
	{
		Press(0);
	}
	else if ((K == EKeys::R || K == EKeys::Gamepad_FaceButton_Left) && !Event.IsRepeat())
	{
		Press(1);
	}
	return FReply::Handled();
}

FReply SDHFurnishers::OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& Event)
{
	bHeld = FDHTurnHer::Over(Geo, Event);
	const FReply R = FReply::Handled().SetUserFocus(SharedThis(this));
	return bHeld ? FReply(R).CaptureMouse(SharedThis(this)) : R;
}

FReply SDHFurnishers::OnMouseButtonUp(const FGeometry&, const FPointerEvent&)
{
	bHeld = false;
	return FReply::Handled().ReleaseMouseCapture();
}

FReply SDHFurnishers::OnMouseMove(const FGeometry&, const FPointerEvent& Event)
{
	if (!bHeld || !Owner.IsValid())
	{
		return FReply::Unhandled();
	}
	Owner->TurnPiece(-Event.GetCursorDelta().X * 0.45f);
	return FReply::Handled();
}

FReply SDHFurnishers::OnMouseWheel(const FGeometry& Geo, const FPointerEvent& Event)
{
	if (!Owner.IsValid() || !FDHTurnHer::Over(Geo, Event))
	{
		return FReply::Unhandled();
	}
	Owner->Nearer(Near = FMath::Clamp(Near + Event.GetWheelDelta() * 0.25f, 0.f, 1.f));
	return FReply::Handled();
}

int32 SDHFurnishers::OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const
{
	using namespace DHFurnishLook;
	const FVector2f Size(Geo.GetLocalSize());
	const float K = FMath::Min(Size.X / WindowW, Size.Y / WindowH), Grown = FMath::InterpEaseOut(0.f, 1.f, Shown, 2.5f);
	const FVector2f Zero(Size.X - WindowW * K, (Size.Y - WindowH * K) * 0.5f);
	if (Shown > 0.02f)
	{
		Sheet(Out, Layer, Geo, Zero + FVector2f(SheetX + SheetW * (1.f - Grown), SheetY) * K, FVector2f(SheetW * Grown, SheetH) * K, K, 4.3f);
	}
	return SCompoundWidget::OnPaint(Args, Geo, Cull, Out, Layer + 6, Style, bEnabled);
}
}

#undef LOCTEXT_NAMESPACE
