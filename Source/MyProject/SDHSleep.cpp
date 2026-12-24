#include "SDHSleep.h"

#include "DHKeys.h"
#include "DHPaper.h"
#include "DHWatchSubsystem.h"
#include "Rendering/DrawElements.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SLeafWidget.h"

#define LOCTEXT_NAMESPACE "DHSleepSheet"

namespace DHUi
{
using namespace DHSheet;

namespace DHSleepLook
{
	constexpr float WindowW = 1600.f, WindowH = 900.f;
	constexpr float SheetX = 1010.f, SheetY = 90.f, SheetW = 500.f, SheetH = 720.f;
	constexpr float Dial = 300.f;
}

/** The day as a ring: noon at the top, midnight at the bottom, light and dark hours, and what will be slept away. */
class SDHDial : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SDHDial) {}
		SLATE_ATTRIBUTE(float, From)
		SLATE_ATTRIBUTE(float, Hours)
		SLATE_ARGUMENT(TFunction<void(int32)>, Pick)
	SLATE_END_ARGS()

	void Construct(const FArguments& Args)
	{
		From = Args._From;
		Hours = Args._Hours;
		Pick = Args._Pick;
		SetCursor(EMouseCursor::Hand);
	}
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(DHSleepLook::Dial, DHSleepLook::Dial); }
	virtual FReply OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& Event) override
	{
		Point(Geo, Event);
		return FReply::Handled().CaptureMouse(SharedThis(this));
	}
	virtual FReply OnMouseMove(const FGeometry& Geo, const FPointerEvent& Event) override
	{
		if (!HasMouseCapture())
		{
			return FReply::Unhandled();
		}
		Point(Geo, Event);
		return FReply::Handled();
	}
	virtual FReply OnMouseButtonUp(const FGeometry&, const FPointerEvent&) override { return FReply::Handled().ReleaseMouseCapture(); }
	virtual int32 OnPaint(const FPaintArgs&, const FGeometry& Geo, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool) const override
	{
		const FVector2f Size(Geo.GetLocalSize()), Middle = Size * 0.5f;
		const float R = FMath::Min(Size.X, Size.Y) * 0.5f - 6.f, Tint = Style.GetColorAndOpacityTint().A;
		const auto C = [Tint](const FLinearColor& L, float A = 1.f) { return L.CopyWithNewOpacity(A * Tint); };
		if (R < 20.f)
		{
			return Layer;
		}
		Wedge(Out, Layer, Geo, Middle, R * 0.80f, R * 0.96f, Angle(6.f), Angle(18.f), C(Brass(), 0.62f));
		Wedge(Out, Layer, Geo, Middle, R * 0.80f, R * 0.96f, Angle(18.f), Angle(30.f), C(Hex(TEXT("39404F")), 0.88f));
		const float A = From.Get(), H = Hours.Get();
		Wedge(Out, Layer + 1, Geo, Middle, R * 0.60f, R * 0.77f, Angle(A), Angle(A + H), C(Red()));
		Ring(Out, Layer + 2, Geo, Middle, R * 0.97f, C(Ink()), 2.f);
		Ring(Out, Layer + 2, Geo, Middle, R * 0.79f, C(Ink(), 0.7f), 1.5f);
		for (int32 I = 0; I < 24; ++I)
		{
			const FVector2f D = Way(float(I));
			Line(Out, Layer + 2, Geo, Middle + D * R * (I % 6 ? 0.92f : 0.84f), Middle + D * R * 0.97f, C(I >= 18 || I < 6 ? Light() : Ink()), I % 6 ? 1.2f : 2.4f);
		}
		// one hand for now, one for the waking
		Line(Out, Layer + 3, Geo, Middle, Middle + Way(A) * R * 0.77f, C(Ink()), 3.f);
		Line(Out, Layer + 3, Geo, Middle, Middle + Way(A + H) * R * 0.77f, C(Red()), 4.f);
		Disc(Out, Layer + 4, Geo, Middle, 7.f, C(Ink()), C(Brass()));
		return Layer + 5;
	}

private:
	static float Angle(float Hour) { return (Hour - 12.f) * 15.f - 90.f; }
	static FVector2f Way(float Hour)
	{
		const float A = FMath::DegreesToRadians(Angle(Hour));
		return FVector2f(FMath::Cos(A), FMath::Sin(A));
	}
	static void Line(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2f& A, const FVector2f& B, const FLinearColor& Colour, float Thick)
	{
		FSlateDrawElement::MakeLines(Out, Layer, Geo.ToPaintGeometry(), TArray<FVector2f>{A, B}, ESlateDrawEffect::None, Colour, true, Thick);
	}
	void Point(const FGeometry& Geo, const FPointerEvent& Event) const
	{
		const FVector2f D = FVector2f(Geo.AbsoluteToLocal(Event.GetScreenSpacePosition())) - FVector2f(Geo.GetLocalSize()) * 0.5f;
		if (D.SizeSquared() > 100.f && Pick)
		{
			const float Hour = (FMath::RadiansToDegrees(FMath::Atan2(D.Y, D.X)) + 90.f) / 15.f + 12.f;
			const float Later = FMath::Fmod(Hour - From.Get() + 48.f, 24.f);
			Pick(Later > 18.f ? 1 : FMath::RoundToInt(Later));
		}
	}

	TAttribute<float> From, Hours;
	TFunction<void(int32)> Pick;
};

void SDHSleep::Construct(const FArguments& Args)
{
	using namespace DHSleepLook;
	Owner = Args._Owner;
	const auto Big = [](TAttribute<FText> Text, const FLinearColor& Colour) { return Words(Text, 30, true, FSlateColor(Colour)); };
	const auto Small = [](FText Text) { return Words(Text, 13, false, FSlateColor(Soft())); };
	ChildSlot
	[
		SNew(SScaleBox).Stretch(EStretch::ScaleToFit).HAlign(HAlign_Center).VAlign(VAlign_Center)
		[
			SAssignNew(Whole, SBox).WidthOverride(WindowW).HeightOverride(WindowH).Padding(FMargin(SheetX, SheetY, WindowW - SheetX - SheetW, WindowH - SheetY - SheetH))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().Padding(44, 30, 44, 0)[Words(LOCTEXT("Title", "Rest"), 26, true)]
				+ SVerticalBox::Slot().AutoHeight().Padding(44, 10, 44, 16)[Rule()]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
				[
					SNew(SBox).WidthOverride(Dial).HeightOverride(Dial)
					[
						SNew(SDHDial)
						.From_Lambda([this] { return Owner.IsValid() ? Owner->HourNow() : 0.f; })
						.Hours_Lambda([this] { return Hours; })
						.Pick([this](int32 H) { Hours = float(FMath::Clamp(H, 1, Most)); })
					]
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(44, 14, 44, 0)
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().FillWidth(1.f)
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().AutoHeight()[Small(LOCTEXT("Now", "now"))]
						+ SVerticalBox::Slot().AutoHeight()[Big(TAttribute<FText>::CreateLambda([this] { return UDHSleepSubsystem::Clock(Owner.IsValid() ? Owner->HourNow() : 0.f); }), Ink())]
					]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom).Padding(0, 0, 0, 6)
					[
						SNew(SHorizontalBox)
						+ SHorizontalBox::Slot().AutoWidth()[Link(LOCTEXT("Less", " - "), [] { return false; }, [this] { Step(-1); }, 20)]
						+ SHorizontalBox::Slot().AutoWidth().Padding(8, 3, 8, 0)
						[
							Words(TAttribute<FText>::CreateLambda([this]
							{
								const int32 H = int32(Hours + 0.01f), M = FMath::RoundToInt((Hours - H) * 60.f);
								return M > 0 && M < 60 ? FText::Format(LOCTEXT("HoursMin", "{0} h {1}"), H, M) : FText::Format(LOCTEXT("Hours", "{0} {0}|plural(one=hour,other=hours)"), FMath::RoundToInt(Hours));
							}), 17, true)
						]
						+ SHorizontalBox::Slot().AutoWidth()[Link(LOCTEXT("More", " + "), [] { return false; }, [this] { Step(1); }, 20)]
					]
					+ SHorizontalBox::Slot().FillWidth(1.f).HAlign(HAlign_Right)
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Right)[Small(LOCTEXT("Up", "up at"))]
						+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Right)[Big(TAttribute<FText>::CreateLambda([this] { return UDHSleepSubsystem::Clock((Owner.IsValid() ? Owner->HourNow() : 0.f) + Hours); }), Red())]
					]
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(44, 14, 44, 0)[Small(LOCTEXT("Health", "health"))]
				+ SVerticalBox::Slot().AutoHeight().Padding(44, 5, 44, 0)
				[
					Gauge(TAttribute<float>::CreateLambda([this] { return Owner.IsValid() ? Owner->HealthAfter(0.f) : 1.f; }), TAttribute<float>::CreateLambda([this] { return Owner.IsValid() ? Owner->HealthAfter(Hours) : 1.f; }), 9.f)
				]
				+ SVerticalBox::Slot().FillHeight(1.f)
				+ SVerticalBox::Slot().AutoHeight().Padding(44, 0, 44, 12)
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().AutoWidth()[Plate(LOCTEXT("Sleep", "Sleep"), [this] { Sleep(); }, true, LOCTEXT("Enter", "Enter"))]
					+ SHorizontalBox::Slot().FillWidth(1.f)
					+ SHorizontalBox::Slot().AutoWidth()[Plate(LOCTEXT("Morning", "Until morning"), [this] { Morning(); }, true, LOCTEXT("M", "M"))]
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(44, 0, 44, 24)[Small(LOCTEXT("Keys", "Left and right, wheel or dial      Esc  leaves"))]
			]
		]
	];
	Whole->SetRenderOpacity(0.f);
	// in the evening one thinks of the morning, by day of an hour or two
	if (Owner.IsValid())
	{
		const float H = Owner->HourNow();
		if (H >= 18.f || H < 5.f)
		{
			Morning();
		}
		else
		{
			Hours = 2.f;
		}
	}
}

void SDHSleep::Tick(const FGeometry& Geo, const double Now, const float Delta)
{
	SCompoundWidget::Tick(Geo, Now, Delta);
	Shown = FMath::FInterpConstantTo(Shown, 1.f, Delta, 5.f);
	Whole->SetRenderOpacity(FMath::Clamp(Shown * 2.f - 1.f, 0.f, 1.f));
}

void SDHSleep::Step(int32 By)
{
	Hours = float(FMath::Clamp(By > 0 ? FMath::FloorToInt(Hours + 0.01f) + By : FMath::CeilToInt(Hours - 0.01f) + By, 1, Most));
}

void SDHSleep::Morning()
{
	Hours = Owner.IsValid() ? Owner->UntilMorning() : 8.f;
}

void SDHSleep::Close()
{
	if (UDHWatchSubsystem* Watch = UDHWatchSubsystem::Get(Owner.Get()))
	{
		Watch->CloseSheet();
	}
}

void SDHSleep::Sleep()
{
	const TWeakObjectPtr<UDHSleepSubsystem> Who = Owner;
	const float H = Hours;
	Close();		// this sheet may be gone after that
	if (Who.IsValid())
	{
		Who->Sleep(H);
	}
}

FReply SDHSleep::OnMouseWheel(const FGeometry&, const FPointerEvent& Event)
{
	Step(Event.GetWheelDelta() > 0.f ? 1 : -1);
	return FReply::Handled();
}

FReply SDHSleep::OnKeyDown(const FGeometry& Geo, const FKeyEvent& Event)
{
	const FKey K = Event.GetKey();
	if (K == EKeys::Escape || K == EKeys::Gamepad_FaceButton_Right || (FDHKeys::Is(EDHAct::Use, K) && !Event.IsRepeat()))
	{
		Close();
	}
	else if (K == EKeys::Left || K == EKeys::A || K == EKeys::Down || K == EKeys::S || K == EKeys::Gamepad_DPad_Left || K == EKeys::Gamepad_DPad_Down)
	{
		Step(-1);
	}
	else if (K == EKeys::Right || K == EKeys::D || K == EKeys::Up || K == EKeys::W || K == EKeys::Gamepad_DPad_Right || K == EKeys::Gamepad_DPad_Up)
	{
		Step(1);
	}
	else if (K == EKeys::M || K == EKeys::Gamepad_FaceButton_Top)
	{
		Morning();
	}
	else if (K == EKeys::Enter || K == EKeys::SpaceBar || K == EKeys::Gamepad_FaceButton_Bottom)
	{
		if (!Event.IsRepeat())
		{
			Sleep();
		}
	}
	return FReply::Handled();
}

int32 SDHSleep::OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const
{
	using namespace DHSleepLook;
	const FVector2f Size(Geo.GetLocalSize());
	const float K = FMath::Min(Size.X / WindowW, Size.Y / WindowH), Grown = FMath::InterpEaseOut(0.9f, 1.f, Shown, 2.5f);
	const FVector2f Zero((Size.X - WindowW * K) * 0.5f, (Size.Y - WindowH * K) * 0.5f);
	// she stays to be seen, sitting on the edge of the bed
	FSlateDrawElement::MakeBox(Out, Layer, Geo.ToPaintGeometry(), Flat(), ESlateDrawEffect::None, FLinearColor(0.02f, 0.012f, 0.006f, 0.22f * Shown));
	Sheet(Out, Layer + 1, Geo, Zero + FVector2f(SheetX + SheetW * (1.f - Grown) * 0.5f, SheetY + SheetH * (1.f - Grown) * 0.5f) * K, FVector2f(SheetW, SheetH) * Grown * K, K, 7.1f);
	return SCompoundWidget::OnPaint(Args, Geo, Cull, Out, Layer + 6, Style, bEnabled);
}
}

#undef LOCTEXT_NAMESPACE
