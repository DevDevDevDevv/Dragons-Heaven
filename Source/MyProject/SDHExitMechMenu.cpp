#include "SDHExitMechMenu.h"

#include "DHKeys.h"

#include "DHMechSubsystem.h"
#include "Brushes/SlateColorBrush.h"
#include "Brushes/SlateNoResource.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "DHExitMech"

// the settings sheet's paper and ink; its own names stay in its file, as the unity build puts the two files together
namespace DHExitInk
{
	static FLinearColor Hex(const TCHAR* H) { return FLinearColor::FromSRGBColor(FColor::FromHex(H)); }
	static FLinearColor Paper() { return Hex(TEXT("E4D6B4")); }
	static FLinearColor Wash() { return Hex(TEXT("D3BF93")); }
	static FLinearColor Ink() { return Hex(TEXT("2B211B")); }
	static FLinearColor Soft() { return Hex(TEXT("6A5743")); }
	static FLinearColor Red() { return Hex(TEXT("9A3F2C")); }

	static const FSlateBrush* Flat()
	{
		static const FSlateColorBrush B(FLinearColor::White);
		return &B;
	}

	static FSlateFontInfo Font(const ANSICHAR* Face, int32 Size) { return FCoreStyle::GetDefaultFontStyle(FName(Face), Size); }

	static const FButtonStyle* Bare()
	{
		static const FButtonStyle S = FButtonStyle().SetNormal(FSlateNoResource()).SetHovered(FSlateNoResource()).SetPressed(FSlateNoResource())
			.SetNormalPadding(FMargin(0)).SetPressedPadding(FMargin(0, 1, 0, 0));
		return &S;
	}
}

void SDHExitMechMenu::Construct(const FArguments& InArgs)
{
	Owner = InArgs._Owner;
	using namespace DHExitInk;

	ChildSlot.HAlign(HAlign_Fill).VAlign(VAlign_Fill)
	[
		// laid out for a 900 pixel tall window and scaled to whatever the window is
		SNew(SScaleBox).Stretch(EStretch::UserSpecified).UserSpecifiedScale_Lambda([this]
		{
			return FMath::Max(GetCachedGeometry().GetLocalSize().Y / 900.f, 0.5f);
		})
		.HAlign(HAlign_Center).VAlign(VAlign_Center)
		[
			// a thick pen line round the card
			SNew(SBorder).BorderImage(Flat()).BorderBackgroundColor(Ink()).Padding(4)
			[
				SNew(SBorder).BorderImage(Flat()).BorderBackgroundColor(Paper()).Padding(FMargin(40, 30, 40, 26))
				[
					SNew(SBox).WidthOverride(460)
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().AutoHeight()
						[
							SNew(STextBlock).Font(Font("Black", 30)).ColorAndOpacity(Ink()).Text(InArgs._MechName)
						]
						+ SVerticalBox::Slot().AutoHeight().Padding(0, 4, 0, 22)
						[
							SNew(STextBlock).Font(Font("Regular", 14)).ColorAndOpacity(Soft()).Text(LOCTEXT("Ask", "Leave the walker?"))
						]
						+ SVerticalBox::Slot().AutoHeight()
						[
							Choice(0, LOCTEXT("Out", "Climb out"), LOCTEXT("OutHint", "Avocet climbs down, and a Whimbrel speeder waits on the walker's other side."))
						]
						+ SVerticalBox::Slot().AutoHeight().Padding(0, 6, 0, 0)
						[
							Choice(1, LOCTEXT("Stay", "Stay in"), LOCTEXT("StayHint", "Back to the controls."))
						]
						+ SVerticalBox::Slot().AutoHeight().Padding(0, 22, 0, 0)
						[
							SNew(STextBlock).Font(Font("Regular", 12)).ColorAndOpacity(Soft())
								.Text(LOCTEXT("Keys", "W S or arrows to choose.  Enter to confirm.  Esc stays in."))
						]
					]
				]
			]
		]
	];
}

TSharedRef<SWidget> SDHExitMechMenu::Choice(int32 Index, FText Name, FText Hint)
{
	using namespace DHExitInk;
	TSharedRef<SButton> B = SNew(SButton).ButtonStyle(Bare()).ContentPadding(0).IsFocusable(false).Cursor(EMouseCursor::Hand)
		.OnClicked_Lambda([this, Index] { Pick(Index); return FReply::Handled(); });
	B->SetContent(
		SNew(SBorder).BorderImage(Flat()).Padding(FMargin(14, 10))
			.BorderBackgroundColor_Lambda([this, Index] { return FSlateColor(Cursor == Index ? Wash() : FLinearColor::Transparent); })
			.OnMouseMove_Lambda([this, Index](const FGeometry&, const FPointerEvent&) { Cursor = Index; return FReply::Unhandled(); })
		[
			SNew(SHorizontalBox)
			// a red tick in the margin marks the chosen line
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Fill).Padding(0, 2, 14, 2)
			[
				SNew(SBox).WidthOverride(4)
				[
					SNew(SImage).Image(Flat()).ColorAndOpacity_Lambda([this, Index] { return FSlateColor(Cursor == Index ? Red() : FLinearColor::Transparent); })
				]
			]
			+ SHorizontalBox::Slot().FillWidth(1.f)
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()
				[
					SNew(STextBlock).Font(Font("Bold", 18)).Text(Name).ColorAndOpacity_Lambda([this, Index] { return FSlateColor(Cursor == Index ? Ink() : Soft()); })
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 3, 0, 0)
				[
					SNew(STextBlock).Font(Font("Regular", 13)).ColorAndOpacity(Soft()).AutoWrapText(true).Text(Hint)
				]
			]
		]);
	return B;
}

void SDHExitMechMenu::Pick(int32 Index)
{
	UDHMechSubsystem* S = Owner.Get();
	if (!S)
	{
		return;
	}
	const TSharedRef<SWidget> Keep = AsShared();		// closing lets go of the card while it is still handling the press
	// close first: climbing out hands the player a new pawn, which must start with the game's own keys and no cursor
	S->CloseExitMenu();
	if (Index == 0)
	{
		S->ClimbOut();
	}
}

FReply SDHExitMechMenu::OnKeyDown(const FGeometry& Geo, const FKeyEvent& Event)
{
	const FKey K = Event.GetKey();
	if (Event.IsRepeat())
	{
		return FReply::Handled();
	}
	if (K == EKeys::Up || K == EKeys::W || K == EKeys::Gamepad_DPad_Up || K == EKeys::Down || K == EKeys::S || K == EKeys::Gamepad_DPad_Down)
	{
		Cursor = 1 - Cursor;
	}
	else if (K == EKeys::Enter || K == EKeys::SpaceBar || K == EKeys::Gamepad_FaceButton_Bottom)
	{
		Pick(Cursor);
	}
	else if (K == EKeys::Escape || FDHKeys::Is(EDHAct::Use, K) || K == EKeys::Gamepad_FaceButton_Right || K == EKeys::Gamepad_FaceButton_Top)
	{
		Pick(1);
	}
	else
	{
		return SCompoundWidget::OnKeyDown(Geo, Event);
	}
	return FReply::Handled();
}

FReply SDHExitMechMenu::OnMouseButtonDown(const FGeometry&, const FPointerEvent&)
{
	return FReply::Handled().SetUserFocus(SharedThis(this));		// a click beside a button must not take the keys away
}

#undef LOCTEXT_NAMESPACE
