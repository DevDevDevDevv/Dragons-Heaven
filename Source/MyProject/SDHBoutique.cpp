#include "SDHBoutique.h"

#include "DHKeys.h"
#include "DHPaper.h"
#include "DHProgress.h"
#include "DHWardrobe.h"
#include "DHWatchSubsystem.h"
#include "Rendering/DrawElements.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SUniformGridPanel.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "DHBoutique"

namespace DHUi
{
using namespace DHSheet;

namespace DHBoutiqueLook
{
	constexpr float WindowW = UDHBoutiqueSubsystem::WindowW, WindowH = UDHBoutiqueSubsystem::WindowH;
	constexpr float SheetX = UDHBoutiqueSubsystem::LookEdge, SheetY = 34.f, SheetW = 1096.f, SheetH = 832.f;
	const FName Own(TEXT("Own"));
}

// ---------------------------------------------------------------------------------------------- pieces shared with the watch
TSharedRef<SWidget> GarmentPicture(UDHWatchSubsystem* From, const FDHGarmentDef& G, int32 Tint, float Size)
{
	const FSlateBrush* B = From ? From->Icon(G.Id) : nullptr;
	const FDHTintDef T = G.Tints.IsValidIndex(Tint) ? G.Tints[Tint] : G.Tints.Num() ? G.Tints[0] : FDHTintDef();
	TSharedRef<SOverlay> O = SNew(SOverlay);
	if (B && B->GetDrawType() != ESlateBrushDrawType::NoDrawType)
	{
		O->AddSlot()[SNew(SScaleBox).Stretch(EStretch::ScaleToFit)[SNew(SImage).Image(B)]];
	}
	else
	{
		TSharedRef<SVerticalBox> Cloth = SNew(SVerticalBox);
		const FLinearColor Bands[] = {T.Colour, T.Trim, T.Colour, T.Second, T.Colour};
		const float High[] = {3.f, 0.35f, 1.2f, 0.7f, 1.6f};
		for (int32 I = 0; I < 5; ++I)
		{
			Cloth->AddSlot().FillHeight(High[I])[SNew(SImage).Image(Flat()).ColorAndOpacity(FSlateColor(Bands[I]))];
		}
		O->AddSlot().Padding(Size * 0.16f, Size * 0.12f)[Cloth];
	}
	if (G.Tints.Num() > 1 && Size > 60.f)		// on the small pictures the square would be a black dot
	{
		O->AddSlot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(0, 0, 4, 4)
		[
			SNew(SBox).WidthOverride(Size * 0.15f).HeightOverride(Size * 0.15f)
			[
				SNew(SBorder).BorderImage(Flat()).BorderBackgroundColor(FSlateColor(Ink())).Padding(1.5f)[SNew(SImage).Image(Flat()).ColorAndOpacity(FSlateColor(T.Colour))]
			]
		];
	}
	return SNew(SBox).WidthOverride(Size).HeightOverride(Size)[O];
}

TSharedRef<SWidget> GarmentColours(const FDHGarmentDef& G, TFunction<int32()> Now, TFunction<void(int32)> Pick)
{
	TSharedRef<SHorizontalBox> H = SNew(SHorizontalBox);
	for (int32 I = 0; I < G.Tints.Num(); ++I)
	{
		H->AddSlot().AutoWidth().Padding(0, 0, 8, 0)
		[
			SNew(SButton).ButtonStyle(Bare()).ContentPadding(0).IsFocusable(false).Cursor(EMouseCursor::Hand).ToolTipText(G.Tints[I].Name)
			.OnClicked_Lambda([Pick, I] { Pick(I); return FReply::Handled(); })
			[
				SNew(SBox).WidthOverride(34).HeightOverride(34)
				[
					SNew(SBorder).BorderImage(Flat()).Padding(3).BorderBackgroundColor_Lambda([Now, I] { return FSlateColor(Now() == I ? Red() : Ink().CopyWithNewOpacity(0.35f)); })
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().FillHeight(0.7f)[SNew(SImage).Image(Flat()).ColorAndOpacity(FSlateColor(G.Tints[I].Colour))]
						+ SVerticalBox::Slot().FillHeight(0.3f)[SNew(SImage).Image(Flat()).ColorAndOpacity(FSlateColor(G.Tints[I].Second))]
					]
				]
			]
		];
	}
	const TArray<FDHTintDef> Tints = G.Tints;
	H->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(4, 0, 0, 0)[Words(TAttribute<FText>::CreateLambda([Tints, Now] { return Tints.IsValidIndex(Now()) ? Tints[Now()].Name : FText::GetEmpty(); }), 14, true)];
	return H;
}

float GarmentNear(const FDHGarmentDef& G)
{
	const FName Seat = G.Seat();
	return Seat == TEXT("Head") || Seat == TEXT("Face") || Seat == TEXT("Neck") ? 0.8f : Seat == TEXT("Feet") ? -0.7f : 0.f;
}

bool FDHTurnHer::Over(const FGeometry& Geo, const FPointerEvent& Event)
{
	const FVector2f Size(Geo.GetLocalSize());
	const float K = FMath::Min(Size.X / UDHBoutiqueSubsystem::WindowW, Size.Y / UDHBoutiqueSubsystem::WindowH);
	return Geo.AbsoluteToLocal(Event.GetScreenSpacePosition()).X < Size.X - (UDHBoutiqueSubsystem::WindowW - UDHBoutiqueSubsystem::LookEdge) * K;
}

bool FDHTurnHer::Down(const UObject* Context, const FGeometry& Geo, const FPointerEvent& Event)
{
	const UDHBoutiqueSubsystem* B = UDHBoutiqueSubsystem::Get(Context);
	bHeld = B && B->IsLooking() && Over(Geo, Event);
	return bHeld;
}

bool FDHTurnHer::Move(const UObject* Context, const FPointerEvent& Event) const
{
	UDHBoutiqueSubsystem* B = UDHBoutiqueSubsystem::Get(Context);
	if (!bHeld || !B)
	{
		return false;
	}
	B->TurnLook(-Event.GetCursorDelta().X * 0.45f);
	return true;
}

bool FDHTurnHer::Wheel(const UObject* Context, const FGeometry& Geo, const FPointerEvent& Event)
{
	UDHBoutiqueSubsystem* B = UDHBoutiqueSubsystem::Get(Context);
	if (!B || !B->IsLooking() || !Over(Geo, Event))
	{
		return false;
	}
	Near = FMath::Clamp(Near + Event.GetWheelDelta() * 0.25f, -1.f, 1.f);
	B->Nearer(Near);
	return true;
}

// ---------------------------------------------------------------------------------------------- the sheet
void SDHBoutique::Construct(const FArguments& Args)
{
	using namespace DHBoutiqueLook;
	Owner = Args._Owner;
	Racks.Add(NAME_None);
	const FDHClothingBook& Book = FDHClothingBook::Get();
	for (const FDHCollectionDef& C : Book.Collections)
	{
		if (Book.Garments.ContainsByPredicate([&C](const FDHGarmentDef& G) { return !G.bStart && G.Collection == C.Id; }))
		{
			Racks.Add(C.Id);
		}
	}
	Racks.Add(Own);
	Rack = Args._Own ? Racks.Num() - 1 : 0;
	const UDHPlayerProgress* Me = UDHPlayerProgress::Get(Owner.Get());
	const auto Mark = [this] { bDirty = true; };
	if (UDHWardrobe* Hers = UDHWardrobe::Get(Owner.Get()))
	{
		Handles[0] = Hers->OnChanged.AddLambda(Mark);
		Handles[1] = UDHPlayerProgress::Get(Owner.Get())->OnChanged.AddLambda(Mark);
	}
	TSharedRef<SHorizontalBox> Links = SNew(SHorizontalBox);
	for (int32 I = 0; I < Racks.Num(); ++I)
	{
		const FDHCollectionDef* C = Book.Collection(Racks[I]);
		Links->AddSlot().AutoWidth().Padding(0, 0, 26, 0)
		[
			Link(Racks[I].IsNone() ? LOCTEXT("All", "Everything") : Racks[I] == Own ? LOCTEXT("Own", "Your own") : C ? C->Name : FText::FromName(Racks[I]), [this, I] { return Rack == I; }, [this, I] { Go(I); }, 17)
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
					+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Bottom)[Words(LOCTEXT("House", "House of Cloth"), 28, true)]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom).Padding(0, 0, 0, 4)
					[
						Words(TAttribute<FText>::CreateLambda([Me] { return Me ? FText::Format(LOCTEXT("Marks", "You have {0} marks"), Me->GetMarks()) : FText::GetEmpty(); }), 16, true, FSlateColor(Red()))
					]
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(46, 12, 46, 10)[Rule()]
				+ SVerticalBox::Slot().AutoHeight().Padding(46, 0, 46, 4)[Links]
				+ SVerticalBox::Slot().AutoHeight().Padding(46, 0, 46, 12)[SAssignNew(Heads, SBox).HeightOverride(22)]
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
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Words(LOCTEXT("Keys", "Q  E  collections      Arrows, Enter      C  colour      Drag, or Z  X, to turn      Esc  leaves"), 13, false, FSlateColor(Soft()))]
				]
			]
		]
	];
	Whole->SetRenderOpacity(0.f);
	Build();
}

SDHBoutique::~SDHBoutique()
{
	if (UDHWardrobe* Hers = UDHWardrobe::Get(Owner.Get()))
	{
		Hers->OnChanged.Remove(Handles[0]);
		UDHPlayerProgress::Get(Owner.Get())->OnChanged.Remove(Handles[1]);
	}
}

const FDHGarmentDef* SDHBoutique::Marked() const { return Goods.IsValidIndex(Cursor) ? FDHClothingBook::Get().Find(Goods[Cursor]) : nullptr; }

void SDHBoutique::Tick(const FGeometry& Geo, const double Now, const float Delta)
{
	SCompoundWidget::Tick(Geo, Now, Delta);
	Shown = FMath::FInterpConstantTo(Shown, 1.f, Delta, 4.f);
	Whole->SetRenderOpacity(FMath::Clamp(Shown * 2.f - 1.f, 0.f, 1.f));
	if (bDirty)
	{
		Build();
	}
}

void SDHBoutique::Build()
{
	bDirty = false;
	const UDHWardrobe* Hers = UDHWardrobe::Get(Owner.Get());
	if (!Hers)
	{
		return;
	}
	const FDHClothingBook& Book = FDHClothingBook::Get();
	const FName At = Racks[Rack], Was = Goods.IsValidIndex(Cursor) ? Goods[Cursor] : NAME_None;
	Goods.Reset();
	for (const FDHGarmentDef& G : Book.Garments)
	{
		if (At == DHBoutiqueLook::Own ? Hers->Owns(G.Id) : !G.bStart && (At.IsNone() || G.Collection == At))
		{
			Goods.Add(G.Id);
		}
	}
	// what is worn in the same place hangs together
	Goods.StableSort([&Book](const FName& A, const FName& B) { return Book.Find(A)->Slot < Book.Find(B)->Slot; });
	Cursor = FMath::Clamp(Was.IsNone() || !Goods.Contains(Was) ? Cursor : Goods.IndexOfByKey(Was), 0, FMath::Max(Goods.Num() - 1, 0));
	const FDHCollectionDef* C = Book.Collection(At);
	Heads->SetContent(Words(At == DHBoutiqueLook::Own ? LOCTEXT("OwnText", "What hangs in your own locker. Put on whatever you like; it costs nothing.") : C ? C->Text : LOCTEXT("AllText", "Try on anything. You pay when you take it with you, and every colour is yours then."), 14, false, FSlateColor(Soft())));
	const float Offset = Scroll.IsValid() ? Scroll->GetScrollOffset() : 0.f;
	TSharedRef<SUniformGridPanel> Grid = SNew(SUniformGridPanel).SlotPadding(FMargin(0, 0, 10, 10));
	Tiles.Reset();
	for (int32 I = 0; I < Goods.Num(); ++I)
	{
		Tiles.Add(Tile(I));
		Grid->AddSlot(I % Columns, I / Columns)[Tiles.Last().ToSharedRef()];
	}
	SAssignNew(Scroll, SScrollBox).ScrollBarThickness(FVector2D(5, 5)) + SScrollBox::Slot()[Goods.Num() ? StaticCastSharedRef<SWidget>(Grid) : Words(LOCTEXT("Empty", "The rails are empty today. The weaver is at it."), 16)];
	Board->SetContent(Scroll.ToSharedRef());
	Scroll->SetScrollOffset(Offset);
	BuildDetail();
}

TSharedRef<SWidget> SDHBoutique::Tile(int32 Index)
{
	const FDHGarmentDef& G = *FDHClothingBook::Get().Find(Goods[Index]);
	const UDHWardrobe* Hers = UDHWardrobe::Get(Owner.Get());
	const bool bHers = Hers->Owns(G.Id), bWorn = Hers->IsWorn(G.Id);
	const bool bCan = bHers || Owner->WhyNotBuy(G.Id).IsEmpty();
	const FText Foot = bWorn ? LOCTEXT("Worn", "worn") : bHers ? LOCTEXT("Hers", "yours") : FText::Format(LOCTEXT("Price", "{0} marks"), G.Marks);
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
						+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[GarmentPicture(UDHWatchSubsystem::Get(Owner.Get()), G, bHers ? Hers->TintOf(G.Id) : 0, 108)]
						+ SVerticalBox::Slot().FillHeight(1.f).VAlign(VAlign_Center)[Words(G.Name, 12, true, FSlateColor(Ink()), true)]
						+ SVerticalBox::Slot().AutoHeight()[Words(Foot, 13, true, FSlateColor(bHers ? Green() : bCan ? Red() : Soft()))]
					]
				]
			]
		];
}

void SDHBoutique::BuildDetail()
{
	Acts[0] = Acts[1] = nullptr;
	const FDHGarmentDef* G = Marked();
	UDHWardrobe* Hers = UDHWardrobe::Get(Owner.Get());
	if (!G)
	{
		Detail->SetContent(SNullWidget::NullWidget);
		return;
	}
	const FName Id = G->Id;
	if (Hers->Tried() != Id)
	{
		Tint = Hers->TintOf(Id);
	}
	UDHWatchSubsystem* Watch = UDHWatchSubsystem::Get(Owner.Get());
	const bool bHers = Hers->Owns(Id), bWorn = Hers->IsWorn(Id);
	const FDHCollectionDef* C = FDHClothingBook::Get().Collection(G->Collection);
	TSharedRef<SVerticalBox> V = SNew(SVerticalBox);
	V->AddSlot().AutoHeight().HAlign(HAlign_Center)[GarmentPicture(Watch, *G, Tint, 190)];
	V->AddSlot().AutoHeight().Padding(0, 8, 0, 0)[Words(C ? C->Name : FText::GetEmpty(), 13, false, FSlateColor(Soft()))];
	V->AddSlot().AutoHeight().Padding(0, 0, 0, 6)[Words(G->Name, 22, true, FSlateColor(Ink()), true)];
	V->AddSlot().AutoHeight()[Words(G->Text, 14, false, FSlateColor(Ink()), true)];
	if (G->Tints.Num() > 1)
	{
		V->AddSlot().AutoHeight().Padding(0, 14, 0, 0)[GarmentColours(*G, [this] { return Tint; }, [this](int32 I) { Colour(I); })];
	}
	// beside what she has on in the same place
	const FDHGarmentDef* On = FDHClothingBook::Get().Find(Hers->Worn(G->Slot, G->Place));
	if (On && On != G)
	{
		V->AddSlot().AutoHeight().Padding(0, 16, 0, 0)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth()[GarmentPicture(Watch, *On, Hers->TintOf(On->Id), 48)]
			+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center).Padding(10, 0, 0, 0)[Words(FText::Format(LOCTEXT("Instead", "In the place of: {0}"), On->Name), 13, false, FSlateColor(Soft()), true)]
		];
	}
	V->AddSlot().FillHeight(1.f)[SNullWidget::NullWidget];
	const auto Button = [this](int32 N, FText Text, TFunction<void()> Click, bool bCan)
	{
		Acts[N] = bCan ? Click : TFunction<void()>();
		return Plate(Text, Click, bCan, N ? INVTEXT("R") : LOCTEXT("Enter", "Enter"));
	};
	const auto Heard = [this] { UDHWatchSubsystem::Get(Owner.Get())->Sound(TEXT("SW_DH_PaperOpen"), 0.6f); };
	FText Why;
	if (!bHers)
	{
		Why = Owner->WhyNotBuy(Id);
		const auto Buy = [this, Id, Heard, Name = G->Name](bool bWear)
		{
			if (Owner->Buy(Id, Tint, bWear))
			{
				Heard();
				Answer = FText::Format(bWear ? LOCTEXT("BoughtOn", "{0}: yours, and already on.") : LOCTEXT("Bought", "{0}: yours. It is packed with your things."), Name);
			}
		};
		V->AddSlot().AutoHeight().Padding(0, 0, 0, 8)[Words(FText::Format(LOCTEXT("Price", "{0} marks"), G->Marks), 24, true, FSlateColor(Red()))];
		V->AddSlot().AutoHeight().HAlign(HAlign_Left).Padding(0, 0, 0, 8)[Button(0, LOCTEXT("BuyOn", "Buy it and wear it"), [Buy] { Buy(true); }, Why.IsEmpty())];
		V->AddSlot().AutoHeight().HAlign(HAlign_Left)[Button(1, LOCTEXT("Buy", "Buy it"), [Buy] { Buy(false); }, Why.IsEmpty())];
	}
	else if (!bWorn)
	{
		Why = Hers->WhyNotWear(Id);
		V->AddSlot().AutoHeight().HAlign(HAlign_Left)[Button(0, LOCTEXT("Wear", "Wear it"), [this, Hers, Id, Heard] { if (Hers->Wear(Id, Tint)) { Heard(); } }, Why.IsEmpty())];
	}
	else
	{
		const bool bOther = Hers->TintOf(Id) != Tint;
		Why = Hers->WhyNotTakeOff(Id);
		if (bOther)
		{
			Why = FText::GetEmpty();
			V->AddSlot().AutoHeight().HAlign(HAlign_Left)[Button(0, LOCTEXT("Dye", "Wear it in this colour"), [this, Hers, Id, Heard] { if (Hers->Wear(Id, Tint)) { Heard(); } }, true)];
		}
		else
		{
			V->AddSlot().AutoHeight().HAlign(HAlign_Left)[Button(0, LOCTEXT("Off", "Take it off"), [Hers, Id, Heard] { if (Hers->TakeOff(Id)) { Heard(); } }, Why.IsEmpty())];
		}
	}
	V->AddSlot().AutoHeight().Padding(0, 6, 0, 4)[SNew(SBox).MinDesiredHeight(36)[Words(Why, 13, true, FSlateColor(Red()), true)]];
	Detail->SetContent(V);
}

// ---------------------------------------------------------------------------------------------- what the player does
void SDHBoutique::Go(int32 To)
{
	Rack = (To + Racks.Num()) % Racks.Num();
	Cursor = 0;
	Goods.Reset();
	Scroll.Reset();
	Answer = FText::GetEmpty();
	UDHWatchSubsystem::Get(Owner.Get())->Sound(TEXT("SW_DH_PenTick"), 0.5f);
	UDHWardrobe::Get(Owner.Get())->EndTry();		// she stands there as she came until something is marked
	Owner->Nearer(Turning.Near = 0.f);
	Build();
}

void SDHBoutique::Choose(int32 Index)
{
	if (!Goods.IsValidIndex(Index))
	{
		return;
	}
	Cursor = Index;
	Answer = FText::GetEmpty();
	Tint = UDHWardrobe::Get(Owner.Get())->TintOf(Goods[Index]);
	UDHWatchSubsystem::Get(Owner.Get())->Sound(TEXT("SW_DH_PenTick"), 0.5f);
	Owner->Nearer(Turning.Near = GarmentNear(*Marked()));
	if (Scroll.IsValid() && Tiles.IsValidIndex(Index))
	{
		Scroll->ScrollDescendantIntoView(Tiles[Index], true);
	}
	Show();
	BuildDetail();
}

void SDHBoutique::Colour(int32 To)
{
	const FDHGarmentDef* G = Marked();
	if (G && G->Tints.Num() > 1)
	{
		Tint = (To + G->Tints.Num()) % G->Tints.Num();
		UDHWatchSubsystem::Get(Owner.Get())->Sound(TEXT("SW_DH_PenTick"), 0.4f);
		Show();
		BuildDetail();
	}
}

void SDHBoutique::Show()
{
	UDHWardrobe* Hers = UDHWardrobe::Get(Owner.Get());
	const FDHGarmentDef* G = Marked();
	if (!G || (Hers->IsWorn(G->Id) && Hers->TintOf(G->Id) == Tint))
	{
		Hers->EndTry();
	}
	else
	{
		Hers->Try(G->Id, Tint);
	}
}

void SDHBoutique::Press(int32 Button)
{
	if (Acts[Button])
	{
		const TFunction<void()> Click = Acts[Button];		// the page may be built anew under it
		Click();
	}
}

void SDHBoutique::Close()
{
	// closing takes this widget away: it must last until the call is over
	const TSharedRef<SWidget> Keep = AsShared();
	if (UDHWatchSubsystem* W = UDHWatchSubsystem::Get(Owner.Get()))
	{
		W->CloseSheet();
	}
}

FReply SDHBoutique::OnKeyDown(const FGeometry& Geo, const FKeyEvent& Event)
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
		Go(Rack - 1);
	}
	else if (K == EKeys::E || K == EKeys::Tab || K == EKeys::Gamepad_RightShoulder)
	{
		Go(Rack + 1);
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
	else if (K == EKeys::C || K == EKeys::Gamepad_RightThumbstick)
	{
		Colour(Tint + 1);
	}
	else if (K == EKeys::Z || K == EKeys::Gamepad_LeftTrigger)
	{
		Owner->TurnLook(-22.5f);
	}
	else if (K == EKeys::X || K == EKeys::Gamepad_RightTrigger)
	{
		Owner->TurnLook(22.5f);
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

FReply SDHBoutique::OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& Event)
{
	const FReply R = FReply::Handled().SetUserFocus(SharedThis(this));
	return Turning.Down(Owner.Get(), Geo, Event) ? FReply(R).CaptureMouse(SharedThis(this)) : R;
}

FReply SDHBoutique::OnMouseButtonUp(const FGeometry&, const FPointerEvent&)
{
	Turning.bHeld = false;
	return FReply::Handled().ReleaseMouseCapture();
}

FReply SDHBoutique::OnMouseMove(const FGeometry&, const FPointerEvent& Event) { return Turning.Move(Owner.Get(), Event) ? FReply::Handled() : FReply::Unhandled(); }
FReply SDHBoutique::OnMouseWheel(const FGeometry& Geo, const FPointerEvent& Event) { return Turning.Wheel(Owner.Get(), Geo, Event) ? FReply::Handled() : FReply::Unhandled(); }

int32 SDHBoutique::OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const
{
	using namespace DHBoutiqueLook;
	const FVector2f Size(Geo.GetLocalSize());
	const float K = FMath::Min(Size.X / WindowW, Size.Y / WindowH), Grown = FMath::InterpEaseOut(0.f, 1.f, Shown, 2.5f);
	const FVector2f Zero(Size.X - WindowW * K, (Size.Y - WindowH * K) * 0.5f);
	if (Shown > 0.02f)
	{
		Sheet(Out, Layer, Geo, Zero + FVector2f(SheetX + SheetW * (1.f - Grown), SheetY) * K, FVector2f(SheetW * Grown, SheetH) * K, K, 2.9f);
	}
	return SCompoundWidget::OnPaint(Args, Geo, Cull, Out, Layer + 6, Style, bEnabled);
}
}

#undef LOCTEXT_NAMESPACE
