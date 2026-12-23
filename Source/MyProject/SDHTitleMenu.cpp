#include "SDHTitleMenu.h"

#include "DHProgress.h"

#include "DHTitleSubsystem.h"
#include "Brushes/SlateNoResource.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "DHTitle"

// the settings sheet's ink; its own names stay in its file, as the unity build puts the files together
namespace DHTitleInk
{
	static FLinearColor Hex(const TCHAR* H) { return FLinearColor::FromSRGBColor(FColor::FromHex(H)); }
	static FLinearColor Paper() { return Hex(TEXT("EADFC4")); }
	static FLinearColor Ink() { return Hex(TEXT("2B211B")); }
	static FLinearColor Soft() { return Hex(TEXT("6A5743")); }
	static FLinearColor Red() { return Hex(TEXT("A8462E")); }
	static FSlateFontInfo Font(const ANSICHAR* Face, int32 Size) { return FCoreStyle::GetDefaultFontStyle(FName(Face), Size); }
	static const FButtonStyle* Bare()
	{
		static const FButtonStyle S = FButtonStyle().SetNormal(FSlateNoResource()).SetHovered(FSlateNoResource()).SetPressed(FSlateNoResource())
			.SetNormalPadding(FMargin(0)).SetPressedPadding(FMargin(0, 1, 0, 0));
		return &S;
	}
	// everything is laid out for a sheet 1080 high; the writing stands in a column this wide at the right
	constexpr float Height = 1080.f, Column = 900.f, Sheet = 1200.f;
	// what the lines stand for, as the subsystem knows them
	enum { Play, Fresh, Settings, Keys, Quit };
}

void SDHTitleMenu::Construct(const FArguments& InArgs)
{
	Owner = InArgs._Owner;
	using namespace DHTitleInk;
	UDHTitleSubsystem* T = Owner.Get();
	const UDHSaveSubsystem* Book = UDHSaveSubsystem::Of<UDHSaveSubsystem>(T);
	const bool bGame = Book && Book->HasGame();
	First = Cursor = bGame ? Play : Fresh;
	ChildSlot.HAlign(HAlign_Right).VAlign(VAlign_Fill)
	[
		SNew(SScaleBox).Stretch(EStretch::ScaleToFitY).HAlign(HAlign_Right).VAlign(VAlign_Center)
		[
			SNew(SBox).WidthOverride(Column).HeightOverride(Height)
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 118, 0, 0)
				[
					SNew(SBox).WidthOverride(840).HeightOverride(472)
					[
						SNew(SImage).Image(T ? &T->NameBrush : nullptr).ColorAndOpacity_Lambda([this] { return FLinearColor(1, 1, 1, Words()); })
					]
				]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 74, 0, 0)
				[
					SNew(SOverlay)
					+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Top).Padding(0, 58, 0, 0)
					[
						SNew(STextBlock).Font(Font("Regular", 24)).Text(LOCTEXT("Press", "Press Enter"))
						.Visibility(EVisibility::HitTestInvisible)
						.ColorAndOpacity_Lambda([this]
						{
							return FSlateColor(Soft().CopyWithNewOpacity(Words() * (1.f - List) * (0.72f + 0.28f * FMath::Cos(Clock * 2.4f))));
						})
					]
					+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Top)
					[
						SNew(SVerticalBox)
						.Visibility_Lambda([this] { return bList ? EVisibility::SelfHitTestInvisible : EVisibility::Hidden; })
						+ SVerticalBox::Slot().AutoHeight()[bGame ? Line(Play, LOCTEXT("Continue", "Continue")) : SNullWidget::NullWidget]
						+ SVerticalBox::Slot().AutoHeight()[Line(Fresh, LOCTEXT("NewGame", "New game"))]
						+ SVerticalBox::Slot().AutoHeight()[Line(Settings, LOCTEXT("Settings", "Settings"))]
						+ SVerticalBox::Slot().AutoHeight()[Line(Keys, LOCTEXT("Controls", "Controls"))]
						+ SVerticalBox::Slot().AutoHeight()[Line(Quit, LOCTEXT("Quit", "Quit"))]
					]
				]
			]
		]
	];
}

void SDHTitleMenu::Pick(int32 Index)
{
	Cursor = Index;
	if (!Owner.IsValid())
	{
		return;
	}
	if (Index == DHTitleInk::Fresh && First == DHTitleInk::Play && !bSure)
	{
		bSure = true;		// there is a game that would be lost: once more, to be certain
		return;
	}
	Owner->Choose(Index);
}

TSharedRef<SWidget> SDHTitleMenu::Line(int32 Index, FText Name)
{
	using namespace DHTitleInk;
	UDHTitleSubsystem* T = Owner.Get();
	return SNew(SButton).ButtonStyle(Bare()).ContentPadding(0).IsFocusable(false).Cursor(EMouseCursor::Hand)
		.OnClicked_Lambda([this, Index] { Pick(Index); return FReply::Handled(); })
		.OnHovered_Lambda([this, Index] { Cursor = Index; })
		[
			SNew(SBox).WidthOverride(420).HeightOverride(64)
			[
				SNew(SOverlay)
				+ SOverlay::Slot().Padding(FMargin(0, 1))
				[
					// one dry stroke of the brush behind the chosen line
					SNew(SImage).Image(T ? &T->SwashBrush : nullptr)
						.ColorAndOpacity_Lambda([this, Index] { return Red().CopyWithNewOpacity(Cursor == Index ? List * Words() : 0.f); })
				]
				+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)
				[
					SNew(STextBlock).Font(Font("Bold", 26)).Text_Lambda([this, Index, Name] { return Index == Fresh && bSure && Cursor == Index ? LOCTEXT("Sure", "Erase the old game?") : Name; })
						.ColorAndOpacity_Lambda([this, Index] { return FSlateColor((Cursor == Index ? Paper() : Ink()).CopyWithNewOpacity(List * Words())); })
				]
			]
		];
}

float SDHTitleMenu::Words() const
{
	return FMath::SmoothStep(0.f, 1.f, Shown) * Strength;
}

bool SDHTitleMenu::OpenList()
{
	const bool bNew = !bList;
	bList = true;
	return bNew;
}

void SDHTitleMenu::Tick(const FGeometry& Geo, const double Now, const float Delta)
{
	SCompoundWidget::Tick(Geo, Now, Delta);
	const float D = FMath::Min(Delta, 0.1f);
	const EDHTitleState S = Owner.IsValid() ? Owner->GetState() : EDHTitleState::Off;
	Clock += D;
	const bool bOpen = S == EDHTitleState::Open;
	Cover = FMath::FInterpConstantTo(Cover, bOpen ? 0.f : 1.f, D, bOpen ? 0.6f : 1.f);
	Shown = FMath::FInterpConstantTo(Shown, bOpen && Cover < 0.35f ? 1.f : 0.f, D, bOpen ? 0.9f : 2.6f);
	List = FMath::FInterpConstantTo(List, bList && bOpen ? 1.f : 0.f, D, 4.f);
	if (S == EDHTitleState::Revealing || S == EDHTitleState::Off)
	{
		Strength = FMath::FInterpConstantTo(Strength, 0.f, D, 0.85f);
	}
	SetVisibility(Owner.IsValid() && Owner->IsUp() ? EVisibility::Visible : EVisibility::HitTestInvisible);
}

FReply SDHTitleMenu::OnKeyDown(const FGeometry& Geo, const FKeyEvent& Event)
{
	const FKey K = Event.GetKey();
	if (Event.IsRepeat() || !Owner.IsValid())
	{
		return FReply::Handled();
	}
	const bool bYes = K == EKeys::Enter || K == EKeys::SpaceBar || K == EKeys::Gamepad_FaceButton_Bottom;
	if (!bList)
	{
		if (bYes || K == EKeys::Gamepad_Special_Right)
		{
			Owner->ShowList();
			return FReply::Handled();
		}
		return K == EKeys::Escape ? SCompoundWidget::OnKeyDown(Geo, Event) : FReply::Handled();
	}
	if (K == EKeys::Up || K == EKeys::W || K == EKeys::Gamepad_DPad_Up || K == EKeys::Gamepad_LeftStick_Up)
	{
		Cursor = Cursor > First ? Cursor - 1 : DHTitleInk::Quit;
	}
	else if (K == EKeys::Down || K == EKeys::S || K == EKeys::Gamepad_DPad_Down || K == EKeys::Gamepad_LeftStick_Down)
	{
		Cursor = Cursor < DHTitleInk::Quit ? Cursor + 1 : First;
	}
	else if (bYes)
	{
		Pick(Cursor);
	}
	else if (K == EKeys::Gamepad_FaceButton_Right || K == EKeys::BackSpace)
	{
		bList = false;
	}
	else
	{
		return SCompoundWidget::OnKeyDown(Geo, Event);
	}
	return FReply::Handled();
}

FReply SDHTitleMenu::OnMouseButtonDown(const FGeometry&, const FPointerEvent&)
{
	if (!bList && Owner.IsValid())
	{
		Owner->ShowList();
	}
	return FReply::Handled().SetUserFocus(SharedThis(this));
}

int32 SDHTitleMenu::OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style,
	bool bEnabled) const
{
	using namespace DHTitleInk;
	const FVector2f Size = Geo.GetLocalSize();
	const float K = Size.Y / Height, Wide = Sheet * K;
	const float C = FMath::InterpEaseInOut(0.f, 1.f, Cover, 2.2f);
	const FLinearColor Tint(1, 1, 1, Strength);
	// the sheet slides in from the right; behind its soft edge it is drawn out as far as it has to reach
	const float Left = FMath::Lerp(Size.X - Wide, -Size.X * 0.66f, C);
	if (const UDHTitleSubsystem* T = Owner.Get())
	{
		FSlateDrawElement::MakeBox(Out, Layer, Geo.ToPaintGeometry(FVector2f(Size.X - Left, Size.Y), FSlateLayoutTransform(FVector2f(Left, 0.f))), &T->PaperBrush,
			ESlateDrawEffect::None, Tint);
	}
	// two level pen strokes hold the prompt, and a pen corner stands in each corner of the screen
	const float W = Words();
	if (W > 0.01f)
	{
		const float Mid = Size.X - Column * 0.5f * K, Half = 235.f * K;
		for (int32 I = 0; I < 2; ++I)
		{
			const float Y = (I ? 712.f + 66.f * (Quit - First) : 646.f) * K, A = W * 0.45f;
			const float YP = FMath::Lerp((I ? 784.f : 704.f) * K, Y, FMath::SmoothStep(0.f, 1.f, List));
			TArray<FVector2f> P;
			for (int32 J = 0; J <= 16; ++J)
			{
				const float X = J / 16.f;
				P.Add(FVector2f(Mid - Half + 2.f * Half * X, YP + 1.2f * K * FMath::Sin(X * 7.f + I * 2.f)));
			}
			FSlateDrawElement::MakeLines(Out, Layer + 1, Geo.ToPaintGeometry(), P, ESlateDrawEffect::None, Soft().CopyWithNewOpacity(A), true, 1.4f * K);
		}
		for (int32 I = 0; I < 4; ++I)
		{
			const float SX = I & 1 ? -1.f : 1.f, SY = I & 2 ? -1.f : 1.f, In = 26.f * K, Arm = 44.f * K;
			const FVector2f At(I & 1 ? Size.X - In : In, I & 2 ? Size.Y - In : In);
			FSlateDrawElement::MakeLines(Out, Layer + 1, Geo.ToPaintGeometry(), {At + FVector2f(SX * Arm, 0), At, At + FVector2f(0, SY * Arm)}, ESlateDrawEffect::None,
				Ink().CopyWithNewOpacity(W * 0.75f), true, 3.f * K);
		}
	}
	return SCompoundWidget::OnPaint(Args, Geo, Cull, Out, Layer + 2, Style, bEnabled);
}

#undef LOCTEXT_NAMESPACE
