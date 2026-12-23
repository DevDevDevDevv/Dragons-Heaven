#include "SDHControls.h"

#include "DHPaper.h"
#include "DHWatchSubsystem.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "DHControls"

namespace DHUi
{
using namespace DHSheet;		// kept in here, or it would spill into the files compiled together with this one

namespace DHControlsLook
{
	constexpr float WindowW = 1600.f, WindowH = 900.f, SheetX = 190.f, SheetY = 34.f, SheetW = 1220.f, SheetH = 832.f;
	constexpr float Wide = 146.f;
}

void SDHControls::Construct(const FArguments& Args)
{
	using namespace DHControlsLook;
	Owner = Args._Owner;
	TSharedRef<SVerticalBox> Heads = SNew(SVerticalBox);
	for (int32 I = 0; I < int32(EDHKeyGroup::Num); ++I)
	{
		Heads->AddSlot().AutoHeight().Padding(0, 0, 0, 18).HAlign(HAlign_Left)
		[
			Link(FDHKeys::GroupName(EDHKeyGroup(I)), [this, I] { return Group == I; }, [this, I] { Show(I); }, 17)
		];
	}
	const auto Head = [](FText T, float W) { return SNew(SBox).WidthOverride(W).HAlign(HAlign_Center)[Words(T, 13, false, FSlateColor(Soft()))]; };
	ChildSlot
	[
		SNew(SScaleBox).Stretch(EStretch::ScaleToFit)
		[
			SNew(SBox).WidthOverride(WindowW).HeightOverride(WindowH).Padding(FMargin(SheetX + 54, SheetY + 38, SheetX + 50, WindowH - SheetY - SheetH + 28))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 24)
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().FillWidth(1.f)
					[
						SNew(STextBlock).Font(Font("Black", 34)).ColorAndOpacity(Ink()).Text(LOCTEXT("Title", "Controls"))
					]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
					[
						Plate(LOCTEXT("All", "Restore all defaults"), [this] { FDHKeys::RestoreAll(); Waiting = EDHAct::Num; Line = LOCTEXT("AllBack", "Every key is back where it was."); })
					]
				]
				+ SVerticalBox::Slot().FillHeight(1.f)
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().AutoWidth()[SNew(SBox).WidthOverride(215)[Heads]]
					+ SHorizontalBox::Slot().FillWidth(1.f)
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 6)
						[
							SNew(SHorizontalBox)
							+ SHorizontalBox::Slot().FillWidth(1.f)[SNullWidget::NullWidget]
							+ SHorizontalBox::Slot().AutoWidth()[Head(LOCTEXT("Key", "Key"), Wide)]
							+ SHorizontalBox::Slot().AutoWidth()[Head(LOCTEXT("Second", "Second key"), Wide)]
							+ SHorizontalBox::Slot().AutoWidth()[Head(LOCTEXT("Pad", "Gamepad"), Wide)]
							+ SHorizontalBox::Slot().AutoWidth()[SNew(SBox).WidthOverride(74)]
						]
						+ SVerticalBox::Slot().FillHeight(1.f)[SAssignNew(Rows, SScrollBox).ScrollBarThickness(FVector2D(5, 5))]
					]
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 8, 0, 0)[Rule()]
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 10, 0, 0)
				[
					SNew(SBox).HeightOverride(44)
					[
						SNew(SHorizontalBox)
						+ SHorizontalBox::Slot().FillWidth(1.f)[Words(TAttribute<FText>::CreateLambda([this] { return Line; }), 15, true, FSlateColor(Red()), true)]
						+ SHorizontalBox::Slot().AutoWidth().Padding(20, 0, 0, 0)[Words(LOCTEXT("How", "Click a key to change it.  Delete empties it.  Q E headings.  Esc closes."), 13, false, FSlateColor(Soft()))]
					]
				]
			]
		]
	];
	Show(0);
}

void SDHControls::Show(int32 NewGroup)
{
	Group = (NewGroup + int32(EDHKeyGroup::Num)) % int32(EDHKeyGroup::Num);
	Cursor = 0;
	Waiting = EDHAct::Num;
	Line = FText::GetEmpty();
	Shown.Reset();
	Rows->ClearChildren();
	for (const FDHKeyAct& A : FDHKeys::All())
	{
		if (int32(A.Group) == Group)
		{
			const int32 N = Shown.Add(A.Act);
			Rows->AddSlot()[Row(A.Act, N)];
		}
	}
	if (EDHKeyGroup(Group) == EDHKeyGroup::Interact)
	{
		const FText Use = FDHKeys::Label(EDHAct::Use);
		for (const FText& T : {
			FText::Format(LOCTEXT("Talk", "{0} beside somebody: talk to them."), Use),
			FText::Format(LOCTEXT("Sit", "{0} beside a bench, a chair, a sofa or a low wall: sit down. {0} again, or walking on, stands up."), Use),
			FText::Format(LOCTEXT("Lean", "{0} at a railing or a wall: lean on it. Seated or leaning, left and right change the pose. With nothing near, she just stands at ease."), Use),
			FText::Format(LOCTEXT("Climb", "{0} beside a machine: climb in. {0} inside: climb out."), Use)})
		{
			Rows->AddSlot().Padding(12, 12, 20, 0)[Words(T, 14, false, FSlateColor(Soft()), true)];
		}
	}
}

TSharedRef<SWidget> SDHControls::Cell(EDHAct Act, int32 Which, int32 Index)
{
	TSharedRef<SButton> B = SNew(SButton).ButtonStyle(Bare()).ContentPadding(0).IsFocusable(false).Cursor(EMouseCursor::Hand)
		.OnClicked_Lambda([this, Act, Which, Index] { Cursor = Index; Column = Which; Listen(Act, Which); return FReply::Handled(); });
	TWeakPtr<SButton> Weak = B;
	const auto Here = [this, Act, Which] { return Waiting == Act && WaitingFor == Which; };
	B->SetContent(
		SNew(SBox).WidthOverride(DHControlsLook::Wide - 12.f).HeightOverride(34)
		[
			SNew(SBorder).BorderImage(Flat()).Padding(1.5f)
			.BorderBackgroundColor_Lambda([this, Here, Index, Which, Act, Weak] { return FSlateColor(Here() || FDHKeys::HasClash(Act, Which) ? Red() : (Cursor == Index && Column == Which) || (Weak.IsValid() && Weak.Pin()->IsHovered()) ? Ink() : Soft().CopyWithNewOpacity(0.35f)); })
			[
				SNew(SBorder).BorderImage(Flat()).HAlign(HAlign_Center).VAlign(VAlign_Center).BorderBackgroundColor_Lambda([Here] { return FSlateColor(Here() ? Wash() : Light()); })
				[
					Words(TAttribute<FText>::CreateLambda([Here, Act, Which] { return Here() ? LOCTEXT("Press", "press a key") : FDHKeys::Written(FDHKeys::Of(Act).Now.Key[Which]); }), 14, true,
						TAttribute<FSlateColor>::CreateLambda([Here, Act, Which] { return FSlateColor(Here() || FDHKeys::HasClash(Act, Which) ? Red() : Ink()); }))
				]
			]
		]);
	return SNew(SBox).WidthOverride(DHControlsLook::Wide).HAlign(HAlign_Center)[B];
}

TSharedRef<SWidget> SDHControls::Row(EDHAct Act, int32 Index)
{
	const auto Restore = SNew(SButton).ButtonStyle(Bare()).ContentPadding(FMargin(8, 4)).IsFocusable(false).Cursor(EMouseCursor::Hand)
		.Visibility_Lambda([Act] { return FDHKeys::IsChanged(Act) ? EVisibility::Visible : EVisibility::Hidden; })
		.OnClicked_Lambda([this, Act] { FDHKeys::Restore(Act); Waiting = EDHAct::Num; Line = FText::GetEmpty(); return FReply::Handled(); })
		[Words(LOCTEXT("Undo", "restore"), 12, true, FSlateColor(Red()))];
	return SNew(SBorder).BorderImage(Flat()).Padding(FMargin(12, 0, 0, 0))
		.BorderBackgroundColor_Lambda([this, Index] { return FSlateColor(Cursor == Index ? Wash().CopyWithNewOpacity(0.55f) : FLinearColor::Transparent); })
		[
			SNew(SBox).HeightOverride(46).VAlign(VAlign_Center)
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)[Words(FDHKeys::Of(Act).Name, 16)]
				+ SHorizontalBox::Slot().AutoWidth()[Cell(Act, 0, Index)]
				+ SHorizontalBox::Slot().AutoWidth()[Cell(Act, 1, Index)]
				+ SHorizontalBox::Slot().AutoWidth()[Cell(Act, 2, Index)]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(SBox).WidthOverride(74)[Restore]]
			]
		];
}

void SDHControls::Listen(EDHAct Act, int32 Which)
{
	Waiting = Act;
	WaitingFor = Which;
	Line = FText::Format(Which == 2 ? LOCTEXT("PressPad", "{0}: press a gamepad button, or Esc to leave it.") : LOCTEXT("PressKey", "{0}: press a key or a mouse button, or Esc to leave it."), FDHKeys::Of(Act).Name);
}

bool SDHControls::Heard(const FKey& Key)
{
	if (Waiting == EDHAct::Num)
	{
		return false;
	}
	const EDHAct Act = Waiting;
	const int32 Which = WaitingFor;
	if (Key == EKeys::Escape)
	{
		Waiting = EDHAct::Num;
		Line = FText::GetEmpty();
		return true;
	}
	if (Key == EKeys::Delete || Key == EKeys::BackSpace)
	{
		FDHKeys::Set(Act, Which, EKeys::Invalid);
		Waiting = EDHAct::Num;
		Line = FText::Format(LOCTEXT("Emptied", "{0}: emptied."), FDHKeys::Of(Act).Name);
		return true;
	}
	if (!FDHKeys::Allowed(Which, Key))
	{
		Line = FText::Format(LOCTEXT("NotThat", "{0} cannot be used here. Press another, or Esc."), FDHKeys::Written(Key));
		return true;
	}
	const TArray<EDHAct> Others = FDHKeys::Clashes(Act, Which, Key);
	FDHKeys::Set(Act, Which, Key);
	Waiting = EDHAct::Num;
	Line = FText::Format(LOCTEXT("SetTo", "{0} is now {1}."), FDHKeys::Of(Act).Name, FDHKeys::Written(Key));
	if (Others.Num())
	{
		TArray<FText> Names;
		for (const EDHAct O : Others)
		{
			Names.Add(FDHKeys::Of(O).Name);
		}
		Line = FText::Format(LOCTEXT("Clash", "{0} is also used for: {1}. Both are marked in red until one of them is changed."), FDHKeys::Written(Key), FText::Join(INVTEXT(", "), Names));
	}
	if (Owner.IsValid())
	{
		Owner->Sound(TEXT("SW_DH_PenTick"), 0.6f);
	}
	return true;
}

FReply SDHControls::OnKeyDown(const FGeometry& Geo, const FKeyEvent& Event)
{
	const FKey K = Event.GetKey();
	const int32 N = FMath::Max(1, Shown.Num());
	if (Heard(K))
	{
		return FReply::Handled();
	}
	const auto Scroll = [this] { Rows->ScrollDescendantIntoView(Rows->GetChildren()->GetChildAt(FMath::Clamp(Cursor, 0, Rows->GetChildren()->Num() - 1))); };
	if (K == EKeys::Escape || K == EKeys::Gamepad_FaceButton_Right || FDHKeys::Is(EDHAct::Controls, K))
	{
		if (Owner.IsValid())
		{
			Owner->CloseControls();
		}
	}
	else if (K == EKeys::Q || K == EKeys::Gamepad_LeftShoulder)
	{
		Show(Group - 1);
	}
	else if (K == EKeys::E || K == EKeys::Gamepad_RightShoulder)
	{
		Show(Group + 1);
	}
	else if (K == EKeys::Up || K == EKeys::W || K == EKeys::Gamepad_DPad_Up)
	{
		Cursor = (Cursor + N - 1) % N;
		Scroll();
	}
	else if (K == EKeys::Down || K == EKeys::S || K == EKeys::Gamepad_DPad_Down)
	{
		Cursor = (Cursor + 1) % N;
		Scroll();
	}
	else if (K == EKeys::Left || K == EKeys::A || K == EKeys::Gamepad_DPad_Left)
	{
		Column = (Column + 2) % 3;
	}
	else if (K == EKeys::Right || K == EKeys::D || K == EKeys::Gamepad_DPad_Right)
	{
		Column = (Column + 1) % 3;
	}
	else if (Shown.IsValidIndex(Cursor) && (K == EKeys::Enter || K == EKeys::Gamepad_FaceButton_Bottom))
	{
		Listen(Shown[Cursor], Column);
	}
	else if (Shown.IsValidIndex(Cursor) && (K == EKeys::Delete || K == EKeys::BackSpace))
	{
		Listen(Shown[Cursor], Column);
		Heard(EKeys::Delete);
	}
	return FReply::Handled();
}

FReply SDHControls::OnPreviewMouseButtonDown(const FGeometry&, const FPointerEvent& Event)
{
	// while it listens, a click is an answer and not a click
	return Heard(Event.GetEffectingButton()) ? FReply::Handled() : FReply::Unhandled();
}

FReply SDHControls::OnMouseButtonDown(const FGeometry&, const FPointerEvent&)
{
	return FReply::Handled().SetUserFocus(SharedThis(this));
}

FReply SDHControls::OnMouseWheel(const FGeometry&, const FPointerEvent& Event)
{
	return Heard(Event.GetWheelDelta() > 0.f ? EKeys::MouseScrollUp : EKeys::MouseScrollDown) ? FReply::Handled() : FReply::Unhandled();
}

int32 SDHControls::OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const
{
	using namespace DHControlsLook;
	const FVector2f Size = Geo.GetLocalSize();
	const float K = FMath::Min(Size.X / WindowW, Size.Y / WindowH);
	const FVector2f Zero = (Size - FVector2f(WindowW, WindowH) * K) * 0.5f;
	Sheet(Out, Layer, Geo, Zero + FVector2f(SheetX, SheetY) * K, FVector2f(SheetW, SheetH) * K, K, 4.2f);
	return SCompoundWidget::OnPaint(Args, Geo, Cull, Out, Layer + 4, Style, bEnabled);
}

}

#undef LOCTEXT_NAMESPACE
