#include "SDHSettingsMenu.h"

#include "DHGraphicsSubsystem.h"
#include "DHKeys.h"
#include "DHTitleSubsystem.h"
#include "DHWatchSubsystem.h"
#include "Engine/World.h"
#include "Brushes/SlateColorBrush.h"
#include "Brushes/SlateNoResource.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "DHSettings"

namespace DHInk
{
	// the colours of the world itself: armour cream, pen ink, replacement-plate red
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

	constexpr float Width = 690.f;
	constexpr float Height = 900.f;		// the sheet is laid out at this size, then scaled to the window
}

// ---------------------------------------------------------------------------------------------- counter
void SDHFrameCounter::Construct(const FArguments&)
{
	ChildSlot
	[
		SNew(SBorder).BorderImage(DHInk::Flat()).BorderBackgroundColor(DHInk::Wash()).Padding(FMargin(12, 5))
		[
			SNew(STextBlock).Font(DHInk::Font("Bold", 14)).ColorAndOpacity(DHInk::Ink()).Text_Lambda([this] { return Label; })
		]
	];
}

void SDHFrameCounter::Tick(const FGeometry& Geo, const double Now, const float Delta)
{
	SCompoundWidget::Tick(Geo, Now, Delta);
	Sum += Delta;
	++Frames;
	if (Sum >= 0.5f)
	{
		Label = FText::Format(LOCTEXT("Fps", "{0} fps"), FText::AsNumber(FMath::RoundToInt(Frames / Sum)));
		Sum = 0.f;
		Frames = 0;
	}
}

// ---------------------------------------------------------------------------------------------- sheet
void SDHSettingsMenu::Construct(const FArguments& InArgs)
{
	Owner = InArgs._Owner;
	using namespace DHInk;

	TSharedRef<SHorizontalBox> Pages = SNew(SHorizontalBox);
	for (int32 I = 0; I < UDHGraphicsSubsystem::PageNames().Num(); ++I)
	{
		Pages->AddSlot().AutoWidth().Padding(0, 0, 30, 0)
		[
			Link(UDHGraphicsSubsystem::PageNames()[I], [this, I] { return Page == I; }, [this, I] { ShowPage(I); })
		];
	}
	TSharedRef<SHorizontalBox> Presets = SNew(SHorizontalBox);
	for (int32 I = 0; I < UDHGraphicsSubsystem::PresetNames().Num(); ++I)
	{
		Presets->AddSlot().AutoWidth().Padding(0, 0, 30, 0)
		[
			Link(UDHGraphicsSubsystem::PresetNames()[I], [this, I] { return Owner.IsValid() && Owner->CurrentPreset() == I; },
				[this, I] { if (Owner.IsValid()) { Owner->ApplyPreset(I); } })
		];
	}

	ChildSlot.HAlign(HAlign_Left).VAlign(VAlign_Fill)
	[
		// laid out at a fixed size and scaled to whatever the window is
		SNew(SScaleBox).Stretch(EStretch::ScaleToFitY).HAlign(HAlign_Left).VAlign(VAlign_Top)
		[
			SNew(SBox).WidthOverride(Width).HeightOverride(Height).Padding(FMargin(54, 44, 60, 34))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().FillWidth(1.f)
					[
						SNew(STextBlock).Font(Font("Black", 34)).ColorAndOpacity(Ink()).Text(LOCTEXT("Title", "Graphics"))
					]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
					[
						SNew(SDHFrameCounter)
					]
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 24, 0, 10)
				[
					SNew(STextBlock).Font(Font("Regular", 13)).ColorAndOpacity(Soft()).Text(LOCTEXT("Presets", "Set everything at once"))
				]
				+ SVerticalBox::Slot().AutoHeight()[Presets]
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 38, 0, 16)[Pages]
				+ SVerticalBox::Slot().FillHeight(1.f)[SAssignNew(Rows, SVerticalBox)]
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 14, 0, 18)
				[
					SNew(SBox).HeightOverride(66)
					[
						SNew(STextBlock).Font(Font("Regular", 14)).ColorAndOpacity(Ink()).AutoWrapText(true).Text(this, &SDHSettingsMenu::Hint)
					]
				]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Left).Padding(0, 0, 0, 10)
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().AutoWidth().Padding(0, 0, 30, 0)
					[
						Link(LOCTEXT("Controls", "Controls"), [] { return false; }, [this] { if (UDHWatchSubsystem* W = UDHWatchSubsystem::Get(Owner.IsValid() ? Owner->GetWorld() : nullptr)) { W->OpenControls(); } })
					]
					+ SHorizontalBox::Slot().AutoWidth()
					[
					// from inside the game only: over the main menu it would lead nowhere
					SNew(SBox).Visibility(Owner.IsValid() && !UDHTitleSubsystem::IsUp(Owner->GetWorld()) ? EVisibility::Visible : EVisibility::Collapsed)
					[
						Link(LOCTEXT("ToTitle", "Main menu"), [] { return false; }, [this] { if (Owner.IsValid()) { Owner->BackToTitle(); } })
					]
					]
				]
				+ SVerticalBox::Slot().AutoHeight()
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)
					[
						SNew(STextBlock).Font(Font("Regular", 13)).ColorAndOpacity(Soft())
							.Text(FText::Format(LOCTEXT("Keys", "Arrows or mouse to change.  Q and E turn the page.  {0} closes."), FDHKeys::Label(EDHAct::Settings)))
					]
				]
			]
		]
	];
	ShowPage(0);
}

TSharedRef<SWidget> SDHSettingsMenu::Link(FText Text, TFunction<bool()> Active, TFunction<void()> Click)
{
	using namespace DHInk;
	TSharedRef<SButton> B = SNew(SButton).ButtonStyle(Bare()).ContentPadding(0).IsFocusable(false).Cursor(EMouseCursor::Hand)
		.OnClicked_Lambda([Click] { Click(); return FReply::Handled(); });
	TWeakPtr<SButton> Weak = B;
	B->SetContent(
		SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight()
		[
			SNew(STextBlock).Font(Font("Bold", 16)).Text(Text)
				.ColorAndOpacity_Lambda([Active, Weak] { return FSlateColor(Active() ? Ink() : (Weak.IsValid() && Weak.Pin()->IsHovered()) ? Red() : Soft()); })
		]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 4, 0, 0)
		[
			SNew(SBox).HeightOverride(4)
			[
				SNew(SImage).Image(Flat()).ColorAndOpacity_Lambda([Active] { return FSlateColor(Active() ? Red() : FLinearColor::Transparent); })
			]
		]);
	return B;
}

TSharedRef<SWidget> SDHSettingsMenu::Row(int32 Index)
{
	using namespace DHInk;
	const int32 Line = Shown.Num();
	Shown.Add(Index);
	auto Opt = [this, Index]() -> const FDHOption* { return Owner.IsValid() ? &Owner->Options[Index] : nullptr; };
	// blocked as a whole: there is no second choice to move to
	auto Dead = [Opt] { const FDHOption* O = Opt(); return !O || !O->Blocked(1).IsEmpty(); };
	auto Arrow = [this, Index, Line, Dead](const TCHAR* Glyph, int32 Dir) -> TSharedRef<SWidget>
	{
		TSharedRef<SButton> B = SNew(SButton).ButtonStyle(Bare()).ContentPadding(FMargin(12, 2)).IsFocusable(false).Cursor(EMouseCursor::Hand)
			.Visibility_Lambda([Dead] { return Dead() ? EVisibility::Hidden : EVisibility::Visible; })
			.OnClicked_Lambda([this, Index, Line, Dir] { Cursor = Line; Step(Index, Dir); return FReply::Handled(); });
		TWeakPtr<SButton> Weak = B;
		B->SetContent(SNew(STextBlock).Font(Font("Bold", 20)).Text(FText::FromString(Glyph))
			.ColorAndOpacity_Lambda([Weak] { return FSlateColor(Weak.IsValid() && Weak.Pin()->IsHovered() ? Red() : Ink()); }));
		return B;
	};
	// one square per choice, filled at the current one
	TSharedRef<SHorizontalBox> Marks = SNew(SHorizontalBox).Visibility_Lambda([Dead] { return Dead() ? EVisibility::Hidden : EVisibility::HitTestInvisible; });
	for (int32 I = 0; I < Owner->Options[Index].Choices.Num(); ++I)
	{
		Marks->AddSlot().AutoWidth().Padding(3, 0)
		[
			SNew(SBox).WidthOverride(14).HeightOverride(4)
			[
				SNew(SImage).Image(Flat()).ColorAndOpacity_Lambda([Opt, I]
				{
					const FDHOption* O = Opt();
					return FSlateColor(O && O->Value == I ? Red() : Soft().CopyWithNewOpacity(0.35f));
				})
			]
		];
	}
	return SNew(SBorder).BorderImage(Flat()).Padding(FMargin(14, 0, 2, 0))
		.BorderBackgroundColor_Lambda([this, Line] { return FSlateColor(Cursor == Line ? Wash() : FLinearColor::Transparent); })
		.OnMouseMove_Lambda([this, Line](const FGeometry&, const FPointerEvent&) { Cursor = Line; return FReply::Unhandled(); })
		[
			// a full page moves closer together, so that the last line never runs into the words below
			SNew(SBox).HeightOverride_Lambda([this] { return FOptionalSize(FMath::Min(58.f, 440.f / FMath::Max(1, Shown.Num()))); }).VAlign(VAlign_Center)
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)
				[
					SNew(STextBlock).Font(Font("Regular", 17)).Text(Owner->Options[Index].Name)
						.ColorAndOpacity_Lambda([Dead] { return FSlateColor(Dead() ? Soft() : Ink()); })
				]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Arrow(TEXT("\x2039"), -1)]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
				[
					SNew(SBox).WidthOverride(172)
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
						[
							SNew(STextBlock).Font(Font("Bold", 16))
								.Text_Lambda([Opt, Dead]
								{
									const FDHOption* O = Opt();
									return !O ? FText::GetEmpty() : Dead() ? LOCTEXT("NA", "Not available") : O->Choices[O->Value];
								})
								.ColorAndOpacity_Lambda([Dead] { return FSlateColor(Dead() ? Soft() : Ink()); })
						]
						+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 4, 0, 0)[Marks]
					]
				]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Arrow(TEXT("\x203A"), 1)]
			]
		];
}

void SDHSettingsMenu::ShowPage(int32 NewPage)
{
	const int32 N = UDHGraphicsSubsystem::PageNames().Num();
	Page = (NewPage + N) % N;
	Cursor = 0;
	Shown.Reset();
	Rows->ClearChildren();
	for (int32 I = 0; Owner.IsValid() && I < Owner->Options.Num(); ++I)
	{
		if (Owner->Options[I].Page == Page)
		{
			Rows->AddSlot().AutoHeight()[Row(I)];
		}
	}
}

void SDHSettingsMenu::Step(int32 Index, int32 Direction)
{
	if (!Owner.IsValid())
	{
		return;
	}
	const FDHOption& O = Owner->Options[Index];
	const int32 N = O.Choices.Num();
	for (int32 K = 1; K < N; ++K)			// pass over choices this computer cannot use
	{
		const int32 V = ((O.Value + Direction * K) % N + N) % N;
		if (O.Blocked(V).IsEmpty())
		{
			Owner->SetValue(Index, V);
			return;
		}
	}
}

FText SDHSettingsMenu::Hint() const
{
	if (!Owner.IsValid() || !Shown.IsValidIndex(Cursor))
	{
		return FText::GetEmpty();
	}
	const FDHOption& O = Owner->Options[Shown[Cursor]];
	for (int32 V = 0; V < O.Choices.Num(); ++V)
	{
		const FText Why = O.Blocked(V);
		if (!Why.IsEmpty())
		{
			return FText::Format(INVTEXT("{0} {1}."), O.Hint, Why);
		}
	}
	return O.Hint;
}

FReply SDHSettingsMenu::OnKeyDown(const FGeometry& Geo, const FKeyEvent& Event)
{
	const FKey K = Event.GetKey();
	const int32 N = FMath::Max(1, Shown.Num());
	const bool bRow = Shown.IsValidIndex(Cursor);
	if (K == EKeys::Up || K == EKeys::W || K == EKeys::Gamepad_DPad_Up)
	{
		Cursor = (Cursor + N - 1) % N;
	}
	else if (K == EKeys::Down || K == EKeys::S || K == EKeys::Gamepad_DPad_Down)
	{
		Cursor = (Cursor + 1) % N;
	}
	else if (bRow && (K == EKeys::Left || K == EKeys::A || K == EKeys::Gamepad_DPad_Left))
	{
		Step(Shown[Cursor], -1);
	}
	else if (bRow && (K == EKeys::Right || K == EKeys::D || K == EKeys::Enter || K == EKeys::SpaceBar || K == EKeys::Gamepad_DPad_Right || K == EKeys::Gamepad_FaceButton_Bottom))
	{
		Step(Shown[Cursor], 1);
	}
	else if (K == EKeys::Q || K == EKeys::Gamepad_LeftShoulder)
	{
		ShowPage(Page - 1);
	}
	else if (K == EKeys::E || K == EKeys::Gamepad_RightShoulder)
	{
		ShowPage(Page + 1);
	}
	else if ((K == EKeys::Escape || K == EKeys::Gamepad_FaceButton_Right) && Owner.IsValid())
	{
		Owner->ToggleMenu();
	}
	else
	{
		return SCompoundWidget::OnKeyDown(Geo, Event);
	}
	return FReply::Handled();
}

FReply SDHSettingsMenu::OnMouseButtonDown(const FGeometry&, const FPointerEvent&)
{
	return FReply::Handled().SetUserFocus(SharedThis(this));		// a click beside a button must not take the keys away
}

int32 SDHSettingsMenu::OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style,
	bool bEnabled) const
{
	// the sheet itself: paper cut along a hand-drawn line, with a thick and a thin pen stroke down the edge
	const FVector2f Size = Geo.GetLocalSize();
	const float K = Size.Y / DHInk::Height;
	const float W = DHInk::Width * K;
	const int32 Steps = 48;
	TArray<FVector2f> Edge, Thin;
	for (int32 I = 0; I <= Steps; ++I)
	{
		const float T = float(I) / Steps;
		const float X = W + K * (9.f * FMath::Sin(T * 9.1f + 0.4f) + 5.f * FMath::Sin(T * 23.7f) + 2.f * FMath::Sin(T * 61.f));
		Edge.Add(FVector2f(X, T * Size.Y));
		Thin.Add(FVector2f(X - K * (11.f + 3.f * FMath::Sin(T * 17.f)), T * Size.Y));
	}
	const FSlateRenderTransform& RT = Geo.GetAccumulatedRenderTransform();
	const FColor Paper = DHInk::Paper().ToFColor(true);
	TArray<FSlateVertex> V;
	TArray<SlateIndex> Idx;
	for (int32 I = 0; I <= Steps; ++I)
	{
		V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(RT, FVector2f(0, Edge[I].Y), FVector2f(0, 0), Paper));
		V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(RT, Edge[I], FVector2f(1, 1), Paper));
		if (I)
		{
			const SlateIndex B = (I - 1) * 2;
			Idx.Append({B, SlateIndex(B + 1), SlateIndex(B + 2), SlateIndex(B + 2), SlateIndex(B + 1), SlateIndex(B + 3)});
		}
	}
	const FSlateResourceHandle H = FSlateApplication::Get().GetRenderer()->GetResourceHandle(*FCoreStyle::Get().GetBrush("WhiteBrush"));
	FSlateDrawElement::MakeCustomVerts(Out, Layer, H, V, Idx, nullptr, 0, 0);
	FSlateDrawElement::MakeLines(Out, Layer + 1, Geo.ToPaintGeometry(), Edge, ESlateDrawEffect::None, DHInk::Ink(), true, 5.f * K);
	FSlateDrawElement::MakeLines(Out, Layer + 1, Geo.ToPaintGeometry(), Thin, ESlateDrawEffect::None, DHInk::Ink().CopyWithNewOpacity(0.55f), true, 1.5f * K);
	return SCompoundWidget::OnPaint(Args, Geo, Cull, Out, Layer + 2, Style, bEnabled);
}

#undef LOCTEXT_NAMESPACE
