#include "SDHTalkCard.h"

#include "DHCrowdSubsystem.h"
#include "Brushes/SlateColorBrush.h"
#include "Framework/Application/SlateApplication.h"
#include "Brushes/SlateNoResource.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "DHTalk"

namespace DHTalkInk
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
		static const FButtonStyle S = FButtonStyle().SetNormal(FSlateNoResource()).SetHovered(FSlateNoResource()).SetPressed(FSlateNoResource()).SetNormalPadding(FMargin(0)).SetPressedPadding(FMargin(0, 1, 0, 0));
		return &S;
	}
}

void SDHTalkCard::Construct(const FArguments& InArgs)
{
	using namespace DHTalkInk;
	Owner = InArgs._Owner;
	Person = InArgs._Person;
	UDHCrowdSubsystem* S = Owner.Get();
	if (!S || !S->GetPeople().IsValidIndex(Person))
	{
		return;
	}
	const FDHResident& P = S->GetPeople()[Person];
	Topics.Add({EDHTalkTopic::City, LOCTEXT("City", "Ask about this part of the city")});
	Topics.Add({EDHTalkTopic::Work, P.Job == EDHCivilJob::Merchant ? LOCTEXT("Wares", "Ask about the wares") : P.Job == EDHCivilJob::Guard ? LOCTEXT("Watch", "Ask about the watch") : LOCTEXT("Work", "Ask what they do")});
	Topics.Add({EDHTalkTopic::News, LOCTEXT("News", "Ask for news")});
	Topics.Add({EDHTalkTopic::Farewell, LOCTEXT("Bye", "Say goodbye")});

	const TSharedRef<SHorizontalBox> Row = SNew(SHorizontalBox);
	for (int32 I = 0; I < Topics.Num(); ++I)
	{
		Row->AddSlot().AutoWidth().Padding(I ? 6 : 0, 0, 0, 0)[Choice(I)];
	}
	ChildSlot.HAlign(HAlign_Fill).VAlign(VAlign_Fill)
	[
		SNew(SScaleBox).Stretch(EStretch::UserSpecified).UserSpecifiedScale_Lambda([this] { return FMath::Max(GetCachedGeometry().GetLocalSize().Y / 900.f, 0.5f); })
		.HAlign(HAlign_Center).VAlign(VAlign_Bottom)
		[
			SNew(SBox).Padding(FMargin(0, 0, 0, 44))
			[
				SNew(SBorder).BorderImage(Flat()).BorderBackgroundColor(Ink()).Padding(4)
				[
					SNew(SBorder).BorderImage(Flat()).BorderBackgroundColor(Paper()).Padding(FMargin(32, 20, 32, 18))
					[
						SNew(SBox).WidthOverride(860)
						[
							SNew(SVerticalBox)
							+ SVerticalBox::Slot().AutoHeight()
							[
								SNew(SHorizontalBox)
								+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom)
								[
									SNew(STextBlock).Font(Font("Black", 22)).ColorAndOpacity(Ink()).Text(FText::FromString(P.Look.Name))
								]
								+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom).Padding(14, 0, 0, 2)
								[
									SNew(STextBlock).Font(Font("Regular", 14)).ColorAndOpacity(Red()).Text(UDHCrowdSubsystem::Trade(P))
								]
							]
							+ SVerticalBox::Slot().AutoHeight().Padding(0, 10, 0, 16)
							[
								// room for three lines, so that the card does not jump
								SNew(SBox).HeightOverride(78)
								[
									SNew(STextBlock).Font(Font("Regular", 17)).ColorAndOpacity(Ink()).AutoWrapText(true).LineHeightPercentage(1.12f).Text_Lambda([this] { return Spoken(); })
								]
							]
							+ SVerticalBox::Slot().AutoHeight()[Row]
							+ SVerticalBox::Slot().AutoHeight().Padding(0, 10, 0, 0)
							[
								SNew(STextBlock).Font(Font("Regular", 11)).ColorAndOpacity(Soft()).Text(LOCTEXT("Keys", "A D or arrows to choose.  Enter to ask.  F or Esc to leave."))
							]
						]
					]
				]
			]
		]
	];
	Show(EDHTalkTopic::Greeting);
}

FText SDHTalkCard::Spoken() const
{
	const int32 N = FMath::Clamp(FMath::FloorToInt32((FSlateApplication::Get().GetCurrentTime() - Began) * 62.0), 0, Line.Len());
	return FText::FromString(Line.Left(N));
}

FText SDHTalkCard::Show(EDHTalkTopic Topic)
{
	UDHCrowdSubsystem* S = Owner.Get();
	if (!S || bLeaving)
	{
		return FText::GetEmpty();
	}
	const FText T = S->Say(Person, Topic);
	Line = T.ToString();
	Began = FSlateApplication::Get().GetCurrentTime();
	if (Topic == EDHTalkTopic::Farewell)
	{
		bLeaving = true;
		RegisterActiveTimer(FMath::Clamp(Line.Len() / 62.f + 1.1f, 1.3f, 3.2f), FWidgetActiveTimerDelegate::CreateSP(this, &SDHTalkCard::Leave));
	}
	return T;
}

EActiveTimerReturnType SDHTalkCard::Leave(double, float)
{
	const TSharedRef<SWidget> Keep = AsShared();
	if (UDHCrowdSubsystem* S = Owner.Get())
	{
		S->CloseTalk();
	}
	return EActiveTimerReturnType::Stop;
}

TSharedRef<SWidget> SDHTalkCard::Choice(int32 Index)
{
	using namespace DHTalkInk;
	const TSharedRef<SButton> B = SNew(SButton).ButtonStyle(Bare()).ContentPadding(0).IsFocusable(false).Cursor(EMouseCursor::Hand).OnClicked_Lambda([this, Index] { Pick(Index); return FReply::Handled(); });
	B->SetContent(
		SNew(SBorder).BorderImage(Flat()).Padding(FMargin(10, 7, 12, 7))
			.BorderBackgroundColor_Lambda([this, Index] { return FSlateColor(Cursor == Index ? Wash() : FLinearColor::Transparent); })
			.OnMouseMove_Lambda([this, Index](const FGeometry&, const FPointerEvent&) { Cursor = Index; return FReply::Unhandled(); })
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Fill).Padding(0, 1, 9, 1)
			[
				SNew(SBox).WidthOverride(4)[SNew(SImage).Image(Flat()).ColorAndOpacity_Lambda([this, Index] { return FSlateColor(Cursor == Index ? Red() : FLinearColor::Transparent); })]
			]
			+ SHorizontalBox::Slot().AutoWidth()
			[
				SNew(STextBlock).Font(Font("Bold", 13)).Text(Topics[Index].Value).ColorAndOpacity_Lambda([this, Index] { return FSlateColor(Cursor == Index ? Ink() : Soft()); })
			]
		]);
	return B;
}

void SDHTalkCard::Pick(int32 Index)
{
	if (Topics.IsValidIndex(Index))
	{
		Cursor = Index;
		Show(Topics[Index].Key);
	}
}

FReply SDHTalkCard::OnKeyDown(const FGeometry& Geo, const FKeyEvent& Event)
{
	const FKey K = Event.GetKey();
	if (Event.IsRepeat())
	{
		return FReply::Handled();
	}
	if (K == EKeys::Left || K == EKeys::A || K == EKeys::Up || K == EKeys::W || K == EKeys::Gamepad_DPad_Left)
	{
		Cursor = (Cursor + Topics.Num() - 1) % Topics.Num();
	}
	else if (K == EKeys::Right || K == EKeys::D || K == EKeys::Down || K == EKeys::S || K == EKeys::Gamepad_DPad_Right)
	{
		Cursor = (Cursor + 1) % Topics.Num();
	}
	else if (K == EKeys::Enter || K == EKeys::SpaceBar || K == EKeys::Gamepad_FaceButton_Bottom)
	{
		Pick(Cursor);
	}
	else if (K == EKeys::Escape || K == EKeys::F || K == EKeys::Gamepad_FaceButton_Right || K == EKeys::Gamepad_FaceButton_Top)
	{
		if (bLeaving)
		{
			Leave(0, 0);
		}
		else
		{
			Pick(Topics.Num() - 1);
		}
	}
	else
	{
		return SCompoundWidget::OnKeyDown(Geo, Event);
	}
	return FReply::Handled();
}

FReply SDHTalkCard::OnMouseButtonDown(const FGeometry&, const FPointerEvent&)
{
	return FReply::Handled().SetUserFocus(SharedThis(this));
}

#undef LOCTEXT_NAMESPACE
