#include "SDHFurnish.h"

#include "DHFurnish.h"
#include "DHFurnishings.h"
#include "DHFurniture.h"
#include "DHKeys.h"
#include "DHPaper.h"
#include "DHProgress.h"
#include "DHWatchSubsystem.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "SDHFurnishers.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SUniformGridPanel.h"
#include "Widgets/Layout/SWrapBox.h"
#include "Widgets/SBoxPanel.h"

#define LOCTEXT_NAMESPACE "DHFurnishSheet"

namespace DHUi
{
using namespace DHSheet;

namespace DHFurnishSheetLook
{
	constexpr float WindowW = 1600.f, WindowH = 900.f;
	constexpr float SheetX = 26.f, SheetY = 30.f, SheetW = 470.f, SheetH = 840.f;

	/** What is written into the picture stands on a strip of paper, so that it can be read before any wall. */
	static void Strip(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FText& Text, const FVector2f& Middle, float K, int32 Size, const FLinearColor& Colour)
	{
		if (Text.IsEmpty())
		{
			return;
		}
		const FSlateFontInfo F = Font("Bold", FMath::Max(FMath::RoundToInt(Size * K), 7));
		const FVector2f Of(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Text, F));
		const FVector2f Edge(12.f * K, 5.f * K), Zero = Middle - Of * 0.5f;
		FSlateDrawElement::MakeBox(Out, Layer, Geo.ToPaintGeometry(Of + Edge * 2.f, FSlateLayoutTransform(Zero - Edge)), Flat(), ESlateDrawEffect::None, Paper().CopyWithNewOpacity(0.92f));
		FSlateDrawElement::MakeText(Out, Layer + 1, Geo.ToPaintGeometry(Of, FSlateLayoutTransform(Zero)), Text, F, ESlateDrawEffect::None, Colour);
	}
}

void SDHFurnish::Construct(const FArguments& Args)
{
	using namespace DHFurnishSheetLook;
	Owner = Args._Owner;
	for (int32 I = 0; I < int32(EDHFurnishKind::Num); ++I)
	{
		Shelves.Add(I);
	}
	const auto Mark = [this] { bDirty = true; };
	if (UDHFurnishings* Store = UDHFurnishings::Get(Owner.Get()))
	{
		Handles[0] = Store->OnChanged.AddLambda(Mark);
		Handles[1] = UDHPlayerProgress::Get(Owner.Get())->OnChanged.AddLambda(Mark);
	}
	ChildSlot
	[
		SNew(SScaleBox).Stretch(EStretch::ScaleToFit).HAlign(HAlign_Left).VAlign(VAlign_Center)
		[
			SAssignNew(Whole, SBox).WidthOverride(WindowW).HeightOverride(WindowH).Padding(FMargin(SheetX, SheetY, WindowW - SheetX - SheetW, WindowH - SheetY - SheetH))
			[
				SAssignNew(Page, SBox).Padding(FMargin(34, 26, 30, 22))
			]
		]
	];
	Whole->SetRenderOpacity(0.f);
	Build();
}

SDHFurnish::~SDHFurnish()
{
	if (UDHFurnishings* Store = UDHFurnishings::Get(Owner.Get()))
	{
		Store->OnChanged.Remove(Handles[0]);
		UDHPlayerProgress::Get(Owner.Get())->OnChanged.Remove(Handles[1]);
	}
}

void SDHFurnish::Tick(const FGeometry& Geo, const double Now, const float Delta)
{
	SCompoundWidget::Tick(Geo, Now, Delta);
	Shown = FMath::FInterpConstantTo(Shown, 1.f, Delta, 5.f);
	Whole->SetRenderOpacity(FMath::Clamp(Shown * 2.f - 1.f, 0.f, 1.f));
	if (Asked >= 0 && FSlateApplication::Get().GetCurrentTime() - Told > 6.0)
	{
		Asked = -1;
	}
	if (bDirty)
	{
		Build();
	}
	if (Owner.IsValid() && !Look.IsNearlyZero())
	{
		Owner->Turn(float(Look.X) * 130.f * Delta, float(Look.Y) * 95.f * Delta);
	}
}

// ---------------------------------------------------------------------------------------------- the page
void SDHFurnish::Build()
{
	bDirty = false;
	const UDHFurnishings* Store = UDHFurnishings::Get(Owner.Get());
	const FDHHomeDef* Def = Owner.IsValid() ? FDHHomeList::Find(Owner->GetHome()) : nullptr;
	if (!Store || !Def)
	{
		return;
	}
	if (!Owner->IsHers())
	{
		Page->SetContent(Papers());
		return;
	}
	const int32 Of = Shelves[Shelf];
	// the list is sorted anew below: the piece under the hand and the one she has been asked about are kept by name, not by place
	const FName Under = Goods.IsValidIndex(Cursor) ? Goods[Cursor] : NAME_None;
	const FName Wanted = Goods.IsValidIndex(Asked) ? Goods[Asked] : NAME_None;
	Goods.Reset();
	for (const FDHFurnitureDef& D : FDHFurnitureList::Get().Pieces)
	{
		if (int32(D.Category) == Of && (!D.bStart || Store->Free(D.Id) > 0))
		{
			Goods.Add(D.Id);
		}
	}
	Goods.StableSort([Store](const FName& A, const FName& B) { return (Store->Free(A) > 0) > (Store->Free(B) > 0); });
	Asked = Wanted.IsNone() ? -1 : Goods.IndexOfByKey(Wanted);
	const int32 Again = Under.IsNone() ? INDEX_NONE : Goods.IndexOfByKey(Under);
	Cursor = FMath::Clamp(Again != INDEX_NONE ? Again : Cursor, 0, FMath::Max(Goods.Num() - 1, 0));
	const float Offset = Scroll.IsValid() ? Scroll->GetScrollOffset() : 0.f;
	TSharedRef<SUniformGridPanel> Grid = SNew(SUniformGridPanel).SlotPadding(FMargin(0, 0, 8, 8));
	Tiles.Reset();
	for (int32 I = 0; I < Goods.Num(); ++I)
	{
		Tiles.Add(Tile(I));
		Grid->AddSlot(I % Columns, I / Columns)[Tiles.Last().ToSharedRef()];
	}
	SAssignNew(Scroll, SScrollBox).ScrollBarThickness(FVector2D(5, 5)) + SScrollBox::Slot()[Grid];
	TSharedRef<SWrapBox> Links = SNew(SWrapBox).UseAllottedSize(true).InnerSlotPadding(FVector2D(17, 3));
	for (int32 I = 0; I < Shelves.Num(); ++I)
	{
		Links->AddSlot()[Link(UDHFurnishings::KindName(EDHFurnishKind(Shelves[I])), [this, I] { return Shelf == I; }, [this, I] { Go(I); }, 15)];
	}
	const auto Key = [](const FText& K, const FText& What)
	{
		return SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth()[SNew(SBox).WidthOverride(104)[Words(K, 12, true)]]
			+ SHorizontalBox::Slot().FillWidth(1.f)[Words(What, 12, false, FSlateColor(Soft()))];
	};
	const UDHPlayerProgress* Me = UDHPlayerProgress::Get(Owner.Get());
	Page->SetContent(
		SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight()[Words(Def->Name, 24, true, FSlateColor(Ink()), true)]
		+ SVerticalBox::Slot().AutoHeight()[Words(TAttribute<FText>::CreateLambda([Me] { return Me ? FText::Format(LOCTEXT("Marks", "You have {0} marks"), Me->GetMarks()) : FText::GetEmpty(); }), 13, true, FSlateColor(Red()))]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 9, 0, 9)[Rule()]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 12)[Links]
		+ SVerticalBox::Slot().FillHeight(1.f)[Scroll.ToSharedRef()]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 6, 0, 6)[SNew(SBox).MinDesiredHeight(38)[Words(TAttribute<FText>::CreateLambda([this] { return FSlateApplication::Get().GetCurrentTime() - Told < 6.0 ? Answer : FText::GetEmpty(); }), 13, true, FSlateColor(Red()), true)]]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 8)[Rule()]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 8)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth()[Plate(TAttribute<FText>::CreateLambda([this] { return Owner.IsValid() && Owner->HasGrid() ? LOCTEXT("GridOn", "Grid: on") : LOCTEXT("GridOff", "Grid: off"); }), [this] { Owner->SetGrid(!Owner->HasGrid()); }, true, INVTEXT("G"))]
			+ SHorizontalBox::Slot().AutoWidth().Padding(10, 0, 0, 0)[Plate(LOCTEXT("Done", "Done"), [this] { Leave(); }, true, INVTEXT("Esc"))]
		]
		+ SVerticalBox::Slot().AutoHeight()[Key(LOCTEXT("K1", "Left mouse"), LOCTEXT("W1", "take a piece, set it down"))]
		+ SVerticalBox::Slot().AutoHeight()[Key(LOCTEXT("K2", "Q  E, wheel"), LOCTEXT("W2", "turn it"))]
		+ SVerticalBox::Slot().AutoHeight()[Key(LOCTEXT("K3", "R"), LOCTEXT("W3", "put it by, with what stands on it"))]
		+ SVerticalBox::Slot().AutoHeight()[Key(LOCTEXT("K4", "W A S D"), LOCTEXT("W4", "walk.  Right mouse, held: look round"))]
	);
	Scroll->SetScrollOffset(Offset);
}

TSharedRef<SWidget> SDHFurnish::Tile(int32 Index)
{
	const FDHFurnitureDef& D = *FDHFurnitureList::Find(Goods[Index]);
	const UDHFurnishings* Store = UDHFurnishings::Get(Owner.Get());
	const int32 Free = Store->Free(D.Id);
	return SNew(SButton).ButtonStyle(Bare()).ContentPadding(0).IsFocusable(false).Cursor(EMouseCursor::Hand)
		.OnClicked_Lambda([this, Index] { Choose(Index); return FReply::Handled(); })
		[
			SNew(SBox).WidthOverride(124).HeightOverride(150)
			[
				SNew(SBorder).BorderImage(Flat()).Padding(2.f)
				.BorderBackgroundColor_Lambda([this, Index] { return FSlateColor(Asked == Index || (bPad && Cursor == Index) ? Red() : Ink().CopyWithNewOpacity(0.28f)); })
				[
					SNew(SBorder).BorderImage(Flat()).Padding(FMargin(6, 4, 6, 5)).BorderBackgroundColor(FSlateColor(Free ? Light() : Wash()))
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
						[
							SNew(SBox).WidthOverride(104).HeightOverride(84)[SNew(SScaleBox).Stretch(EStretch::ScaleToFit)[SNew(SImage).Image(UDHWatchSubsystem::Get(Owner.Get())->Icon(D.Id)).ColorAndOpacity(FLinearColor(1, 1, 1, Free ? 1.f : 0.5f))]]
						]
						+ SVerticalBox::Slot().FillHeight(1.f).VAlign(VAlign_Center)[Words(D.Name, 11, true, FSlateColor(Free ? Ink() : Soft()), true)]
						+ SVerticalBox::Slot().AutoHeight()[Words(Free ? FText::Format(LOCTEXT("PutBy", "{0} put by"), Free) : FText::Format(LOCTEXT("Order", "order, {0}"), D.Price), 12, true, FSlateColor(Free ? Green() : Soft()))]
					]
				]
			]
		];
}

TSharedRef<SWidget> SDHFurnish::Papers()
{
	const FDHHomeDef* Def = FDHHomeList::Find(Owner->GetHome());
	const FDHHomeShell* Shell = FDHHomeList::Shell(Def->Shell);
	UDHFurnishings* Store = UDHFurnishings::Get(Owner.Get());
	const UDHPlayerProgress* Me = UDHPlayerProgress::Get(Owner.Get());
	const FText Why = Store->WhyNotBuyHome(Def->Id);
	int32 Beds = 0;
	for (const FDHPlacedPiece& P : Shell->Pieces)
	{
		const FDHFurnitureDef* D = FDHFurnitureList::Find(P.Id);
		Beds += D && D->Use == EDHFurnitureUse::Bed ? 1 : 0;
	}
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight()[Words(LOCTEXT("House", "House for sale"), 13, false, FSlateColor(Soft()))]
		+ SVerticalBox::Slot().AutoHeight()[Words(Def->Name, 27, true, FSlateColor(Ink()), true)]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 10, 0, 12)[Rule()]
		+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 0, 0, 14)[SNew(SBox).WidthOverride(300).HeightOverride(270)[SNew(SScaleBox).Stretch(EStretch::ScaleToFit)[SNew(SImage).Image(UDHWatchSubsystem::Get(Owner.Get())->Icon(Def->Id))]]]
		+ SVerticalBox::Slot().AutoHeight()[Words(Def->Text, 15, false, FSlateColor(Ink()), true)]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 12, 0, 0)[Words(FText::Format(LOCTEXT("With", "{0} pieces of furniture come with it, {1} {1}|plural(one=bed,other=beds) among them."), Shell->Pieces.Num(), Beds), 14, false, FSlateColor(Soft()), true)]
		+ SVerticalBox::Slot().FillHeight(1.f)
		+ SVerticalBox::Slot().AutoHeight()[Words(FText::Format(LOCTEXT("Price", "{0} marks"), Def->Price), 28, true, FSlateColor(Red()))]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 12)[Words(Me ? FText::Format(LOCTEXT("Marks", "You have {0} marks"), Me->GetMarks()) : FText::GetEmpty(), 14, true, FSlateColor(Soft()))]
		+ SVerticalBox::Slot().AutoHeight()
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth()[Plate(LOCTEXT("Buy", "Buy this house"), [this, Store, Id = Def->Id]
			{
				if (Store->BuyHome(Id))
				{
					UDHWatchSubsystem::Get(Owner.Get())->Sound(TEXT("SW_DH_PaperOpen"), 0.6f);
					UDHSaveSubsystem::Tell(Owner.Get(), LOCTEXT("Yours", "It is yours. The key hangs behind the door."));
					Leave();
				}
			}, Why.IsEmpty(), LOCTEXT("Enter", "Enter"))]
			+ SHorizontalBox::Slot().AutoWidth().Padding(10, 0, 0, 0)[Plate(LOCTEXT("Not", "Not now"), [this] { Leave(); }, true, INVTEXT("Esc"))]
		]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 8, 0, 0)[SNew(SBox).MinDesiredHeight(40)[Words(Why, 13, true, FSlateColor(Red()), true)]];
}

FText SDHFurnish::Line() const
{
	if (!Owner.IsValid() || !Owner->IsHers())
	{
		return FText::GetEmpty();
	}
	if (const FDHFurnitureDef* D = Owner->InHand())
	{
		return !Owner->Why().IsEmpty() ? Owner->Why() : Owner->HeldCount() > 1 ? FText::Format(LOCTEXT("FitsMore", "{0}, and {1} on it"), D->Name, Owner->HeldCount() - 1) : D->Name;
	}
	const FDHFurnitureDef* D = Owner->Pointed();
	return D ? D->Name : FText::GetEmpty();
}

// ---------------------------------------------------------------------------------------------- what the player does
void SDHFurnish::Go(int32 To)
{
	Shelf = (To + Shelves.Num()) % Shelves.Num();
	Goods.Reset();                                                            // another shelf: nothing is held over from the last one
	Cursor = 0;
	Asked = -1;
	Scroll.Reset();
	Build();
}

void SDHFurnish::Choose(int32 Index)
{
	UDHFurnishings* Store = UDHFurnishings::Get(Owner.Get());
	const FDHFurnitureDef* D = Goods.IsValidIndex(Index) ? FDHFurnitureList::Find(Goods[Index]) : nullptr;
	if (!Store || !D)
	{
		return;
	}
	Cursor = Index;
	const auto Say = [this](const FText& T)
	{
		Answer = T;
		Told = FSlateApplication::Get().GetCurrentTime();
	};
	if (Store->Free(D->Id) < 1)
	{
		const FText Why = Store->WhyNotBuy(D->Id);
		if (!Why.IsEmpty())
		{
			Asked = -1;
			Say(Why);
			return;
		}
		if (Asked != Index)
		{
			Asked = Index;
			Say(FText::Format(LOCTEXT("Ask", "None put by. Press again to have the joiner send one for {0} marks."), D->Price));
			return;
		}
		Asked = -1;
		if (!Store->Buy(D->Id))
		{
			return;
		}
	}
	const FName Id = D->Id;
	if (Owner->TakeNew(Id))
	{
		Answer = FText::GetEmpty();
		UDHWatchSubsystem::Get(Owner.Get())->Sound(TEXT("SW_DH_PenTick"), 0.5f);
	}
}

void SDHFurnish::Leave()
{
	const TSharedRef<SWidget> Keep = AsShared();
	if (Owner.IsValid())
	{
		Owner->Close();
	}
}

void SDHFurnish::Walk()
{
	if (Owner.IsValid())
	{
		Owner->Walk(FVector2D((Held[0] ? 1.0 : 0.0) - (Held[1] ? 1.0 : 0.0) + Stick.Y, (Held[3] ? 1.0 : 0.0) - (Held[2] ? 1.0 : 0.0) + Stick.X));
	}
}

static int32 WayOf(const FKey& K)
{
	return K == EKeys::W || K == EKeys::Up ? 0 : K == EKeys::S || K == EKeys::Down ? 1 : K == EKeys::A || K == EKeys::Left ? 2 : K == EKeys::D || K == EKeys::Right ? 3 : -1;
}

FReply SDHFurnish::OnKeyDown(const FGeometry& Geo, const FKeyEvent& Event)
{
	const FKey K = Event.GetKey();
	if (!Owner.IsValid())
	{
		return FReply::Handled();
	}
	if (!Owner->IsHers())
	{
		if (Event.IsRepeat())
		{
			return FReply::Handled();
		}
		if (K == EKeys::Enter || K == EKeys::Gamepad_FaceButton_Bottom)
		{
			UDHFurnishings* Store = UDHFurnishings::Get(Owner.Get());
			if (Store && Store->BuyHome(Owner->GetHome()))
			{
				UDHSaveSubsystem::Tell(Owner.Get(), LOCTEXT("Yours", "It is yours. The key hangs behind the door."));
				Leave();
			}
		}
		else if (K == EKeys::Escape || K == EKeys::Gamepad_FaceButton_Right || FDHKeys::Is(EDHAct::Furnish, K) || FDHKeys::Is(EDHAct::Use, K))
		{
			Leave();
		}
		return FReply::Handled();
	}
	const int32 Way = WayOf(K);
	if (Way >= 0)
	{
		Held[Way] = true;
		Walk();
		return FReply::Handled();
	}
	if (K == EKeys::Q || K == EKeys::Gamepad_LeftTrigger)
	{
		Owner->Rotate(-1);
	}
	else if (K == EKeys::E || K == EKeys::Gamepad_RightTrigger)
	{
		Owner->Rotate(1);
	}
	else if (Event.IsRepeat())
	{
		return FReply::Handled();
	}
	else if (K == EKeys::Escape || K == EKeys::Gamepad_FaceButton_Right)
	{
		if (Owner->InHand())
		{
			Owner->LetGo();
		}
		else
		{
			Leave();
		}
	}
	else if (FDHKeys::Is(EDHAct::Furnish, K))
	{
		Leave();
	}
	else if (K == EKeys::G || K == EKeys::Gamepad_RightThumbstick)
	{
		Owner->SetGrid(!Owner->HasGrid());
	}
	else if (K == EKeys::R || K == EKeys::Delete || K == EKeys::Gamepad_FaceButton_Left)
	{
		Owner->PutBy();
	}
	else if (K == EKeys::Tab || K == EKeys::Gamepad_RightShoulder)
	{
		Go(Shelf + (Event.IsShiftDown() ? -1 : 1));
	}
	else if (K == EKeys::Gamepad_LeftShoulder)
	{
		Go(Shelf - 1);
	}
	else if (K == EKeys::Gamepad_DPad_Left || K == EKeys::Gamepad_DPad_Right || K == EKeys::Gamepad_DPad_Up || K == EKeys::Gamepad_DPad_Down)
	{
		bPad = true;
		Cursor = FMath::Clamp(Cursor + (K == EKeys::Gamepad_DPad_Left ? -1 : K == EKeys::Gamepad_DPad_Right ? 1 : K == EKeys::Gamepad_DPad_Up ? -Columns : Columns), 0, FMath::Max(Goods.Num() - 1, 0));
		if (Scroll.IsValid() && Tiles.IsValidIndex(Cursor))
		{
			Scroll->ScrollDescendantIntoView(Tiles[Cursor], true);
		}
	}
	else if (K == EKeys::Gamepad_FaceButton_Top)
	{
		Choose(Cursor);
	}
	else if (K == EKeys::Gamepad_FaceButton_Bottom)
	{
		Owner->InHand() ? Owner->PutDown() : Owner->PickUp();
	}
	return FReply::Handled();
}

FReply SDHFurnish::OnKeyUp(const FGeometry&, const FKeyEvent& Event)
{
	if (const int32 Way = WayOf(Event.GetKey()); Way >= 0)
	{
		Held[Way] = false;
		Walk();
	}
	return FReply::Handled();
}

void SDHFurnish::OnFocusLost(const FFocusEvent& Event)
{
	SCompoundWidget::OnFocusLost(Event);
	FMemory::Memzero(Held);
	Stick = Look = FVector2D::ZeroVector;
	Walk();
}

FReply SDHFurnish::OnAnalogValueChanged(const FGeometry&, const FAnalogInputEvent& Event)
{
	const FKey K = Event.GetKey();
	const double V = FMath::Abs(Event.GetAnalogValue()) < 0.18f ? 0.0 : Event.GetAnalogValue();
	double* Axis = K == EKeys::Gamepad_LeftX ? &Stick.X : K == EKeys::Gamepad_LeftY ? &Stick.Y : K == EKeys::Gamepad_RightX ? &Look.X : K == EKeys::Gamepad_RightY ? &Look.Y : nullptr;
	if (!Axis || !Owner.IsValid())
	{
		return FReply::Unhandled();
	}
	*Axis = V;
	if (V != 0.0)
	{
		// with a gamepad the middle of the free picture points
		bPad = true;
		Spot = FVector2D(0.6, 0.5);
		Owner->Off(false);
		Owner->Point(Spot);
	}
	Walk();
	return FReply::Handled();
}

bool SDHFurnish::OverSheet(const FGeometry& Geo, const FVector2D& Screen) const
{
	using namespace DHFurnishSheetLook;
	const FVector2D Size = Geo.GetLocalSize(), P = Geo.AbsoluteToLocal(Screen);
	const double K = FMath::Min(Size.X / WindowW, Size.Y / WindowH);
	return P.X < (SheetX + SheetW + 6.0) * K;
}

void SDHFurnish::PointAt(const FGeometry& Geo, const FVector2D& Screen)
{
	const FVector2D Size = Geo.GetLocalSize();
	bPad = false;
	Spot = FVector2D(Geo.AbsoluteToLocal(Screen)) / FVector2D(FMath::Max(Size.X, 1.0), FMath::Max(Size.Y, 1.0));
	Owner->Off(OverSheet(Geo, Screen));
	Owner->Point(Spot);
}

FReply SDHFurnish::OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& Event)
{
	const FReply R = FReply::Handled().SetUserFocus(SharedThis(this));
	if (!Owner.IsValid() || !Owner->IsHers() || OverSheet(Geo, Event.GetScreenSpacePosition()))
	{
		return R;
	}
	if (Event.GetEffectingButton() == EKeys::RightMouseButton)
	{
		bTurning = true;
		return FReply(R).CaptureMouse(SharedThis(this)).UseHighPrecisionMouseMovement(SharedThis(this));
	}
	if (Event.GetEffectingButton() == EKeys::LeftMouseButton)
	{
		PointAt(Geo, Event.GetScreenSpacePosition());
		Owner->InHand() ? Owner->PutDown() : Owner->PickUp();
	}
	return R;
}

FReply SDHFurnish::OnMouseButtonUp(const FGeometry&, const FPointerEvent& Event)
{
	if (bTurning && Event.GetEffectingButton() == EKeys::RightMouseButton)
	{
		bTurning = false;
		return FReply::Handled().ReleaseMouseCapture();
	}
	return FReply::Handled();
}

FReply SDHFurnish::OnMouseMove(const FGeometry& Geo, const FPointerEvent& Event)
{
	if (!Owner.IsValid())
	{
		return FReply::Unhandled();
	}
	if (bTurning)
	{
		Owner->Turn(float(Event.GetCursorDelta().X) * 0.16f, float(-Event.GetCursorDelta().Y) * 0.16f);
		return FReply::Handled();
	}
	if (!Event.GetCursorDelta().IsZero())
	{
		PointAt(Geo, Event.GetScreenSpacePosition());
	}
	return FReply::Handled();
}

FReply SDHFurnish::OnMouseWheel(const FGeometry& Geo, const FPointerEvent& Event)
{
	if (!Owner.IsValid() || OverSheet(Geo, Event.GetScreenSpacePosition()))
	{
		return FReply::Unhandled();
	}
	Owner->Rotate(Event.GetWheelDelta() > 0.f ? 1 : -1);
	return FReply::Handled();
}

int32 SDHFurnish::OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const
{
	using namespace DHFurnishSheetLook;
	const FVector2f Size(Geo.GetLocalSize());
	const float K = FMath::Min(Size.X / WindowW, Size.Y / WindowH), Grown = FMath::InterpEaseOut(0.f, 1.f, Shown, 2.5f);
	const FVector2f Zero(0.f, (Size.Y - WindowH * K) * 0.5f);
	if (Shown > 0.02f)
	{
		Sheet(Out, Layer, Geo, Zero + FVector2f(SheetX, SheetY) * K, FVector2f(SheetW * Grown, SheetH) * K, K, 2.7f);
	}
	const FText L = Line();
	if (!L.IsEmpty() && !bTurning)
	{
		const bool bBad = Owner->InHand() && !Owner->Why().IsEmpty();
		Strip(Out, Layer + 1, Geo, L, FVector2f(FMath::Clamp(float(Spot.X), 0.40f, 0.88f) * Size.X, FMath::Clamp(float(Spot.Y) * Size.Y + 46.f * K, 40.f * K, Size.Y - 30.f * K)), K, 15, bBad ? Red() : Owner->InHand() ? Green() : Ink());
	}
	if (bPad && Owner.IsValid() && Owner->IsHers())
	{
		Ring(Out, Layer + 2, Geo, FVector2f(Spot) * Size, 6.f * K, Light(), 2.f * K);
	}
	return SCompoundWidget::OnPaint(Args, Geo, Cull, Out, Layer + 6, Style, bEnabled);
}
}

#undef LOCTEXT_NAMESPACE
