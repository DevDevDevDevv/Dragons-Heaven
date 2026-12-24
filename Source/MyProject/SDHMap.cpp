#include "SDHMap.h"

#include "DHKeys.h"
#include "SDHDeckMap.h"

#include "Brushes/SlateColorBrush.h"
#include "Brushes/SlateNoResource.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "DHMapScreen"

namespace DHMapInk
{
	static FLinearColor Hex(const TCHAR* H, float A = 1.f)
	{
		FLinearColor C = FLinearColor::FromSRGBColor(FColor::FromHex(H));
		C.A = A;
		return C;
	}
	static FLinearColor Paper(float A = 1.f) { return Hex(TEXT("E4D6B4"), A); }
	static FLinearColor Wash(float A = 1.f) { return Hex(TEXT("D3BF93"), A); }
	static FLinearColor Ink(float A = 1.f) { return Hex(TEXT("2B211B"), A); }
	static FLinearColor Soft(float A = 1.f) { return Hex(TEXT("6A5743"), A); }
	static FLinearColor Red(float A = 1.f) { return Hex(TEXT("9A3F2C"), A); }
	static const FSlateBrush* Flat()
	{
		static const FSlateColorBrush B(FLinearColor::White);
		return &B;
	}
	static FSlateFontInfo Font(const ANSICHAR* Face, int32 Size, int32 Outline = 0)
	{
		FSlateFontInfo F = FCoreStyle::GetDefaultFontStyle(FName(Face), Size);
		if (Outline)
		{
			F.OutlineSettings = FFontOutlineSettings(Outline, Hex(TEXT("F1E6C8"), .92f));
		}
		return F;
	}
	static const FButtonStyle* Bare()
	{
		static const FButtonStyle S = FButtonStyle().SetNormal(FSlateNoResource()).SetHovered(FSlateNoResource()).SetPressed(FSlateNoResource()).SetNormalPadding(FMargin(0)).SetPressedPadding(FMargin(0, 1, 0, 0));
		return &S;
	}
	/** Water has no mark among the painted ones: a drop of the river's blue, ringed with paper. */
	static const FSlateBrush* Drop()
	{
		static const FSlateRoundedBoxBrush B(Hex(TEXT("4F9FA8")), 32.f, Hex(TEXT("F1E6C8")), 2.f, FVector2f(20.f, 20.f));
		return &B;
	}
	static const FSlateBrush* Stamp(const UDHMapSubsystem& M, const FDHMapSpot& Q) { return Q.Water > 0.f ? Drop() : M.Icon(EDHMapIcon(Q.Kind)); }
	static FText Metres(double Cm)
	{
		const double M = Cm / 100.;
		return M < 995. ? FText::Format(LOCTEXT("M", "{0} m"), FText::AsNumber(FMath::RoundToInt(M / 5.) * 5))
			: FText::Format(LOCTEXT("Km", "{0} km"), FText::AsNumber(FMath::RoundToDouble(M / 100.) / 10.));
	}

	/** Draws the pictures and the marks for either map. World cm to local units: Mid + (At - Focus) * Scale. */
	struct FPen
	{
		const UDHMapSubsystem& Map;
		const FGeometry& Geo;
		FSlateWindowElementList& Out;
		int32& Layer;
		FVector2D Focus, Mid;
		double Scale;
		float Fade = 1.f;

		FVector2D To(const FVector2D& At) const { return Mid + (At - Focus) * Scale; }

		void Box(const FVector2D& At, const FVector2D& Size, const FLinearColor& C, const FSlateBrush* B = nullptr) const
		{
			FSlateDrawElement::MakeBox(Out, Layer, Geo.ToPaintGeometry(FVector2f(Size), FSlateLayoutTransform(FVector2f(At))), B ? B : Flat(), ESlateDrawEffect::None, C * FLinearColor(1, 1, 1, Fade));
		}
		void Sheets() const
		{
			const FVector2D W = To(FVector2D(-UDHMapSubsystem::WorldHalf));
			Box(W, FVector2D(UDHMapSubsystem::WorldHalf * 2. * Scale), FLinearColor::White, Map.WorldSheet());
			++Layer;
			const FVector2D C = To(Map.GetCity()->Center - FVector2D(UDHMapSubsystem::CityHalf));
			Box(C, FVector2D(UDHMapSubsystem::CityHalf * 2. * Scale), FLinearColor::White, Map.CitySheet());
			++Layer;
		}
		void Icon(EDHMapIcon I, const FVector2D& Local, float Size, float Yaw = 0.f, float A = 1.f) const
		{
			const FVector2f S(Size, Size);
			FSlateDrawElement::MakeRotatedBox(Out, Layer, Geo.ToPaintGeometry(S, FSlateLayoutTransform(FVector2f(Local) - S * .5f)), Map.Icon(I), ESlateDrawEffect::None, FMath::DegreesToRadians(Yaw), TOptional<FVector2f>(), FSlateDrawElement::RelativeToElement,
				FLinearColor(1, 1, 1, A * Fade));
		}
		void Text(const FText& T, const FVector2D& Local, const FSlateFontInfo& F, const FLinearColor& C) const
		{
			const FVector2D S(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(T, F));
			FSlateDrawElement::MakeText(Out, Layer, Geo.ToPaintGeometry(FVector2f(S), FSlateLayoutTransform(FVector2f(Local - FVector2D(S.X * .5, 0.)))), T, F, ESlateDrawEffect::None, C * FLinearColor(1, 1, 1, Fade));
		}
		void Line(const FVector2D& A, const FVector2D& B, const FLinearColor& C, float W) const
		{
			TArray<FVector2f> P = {FVector2f(A), FVector2f(B)};
			FSlateDrawElement::MakeLines(Out, Layer, Geo.ToPaintGeometry(), P, ESlateDrawEffect::None, C * FLinearColor(1, 1, 1, Fade), true, W);
		}
	};

	static bool Turns(EDHMapIcon I) { return I == EDHMapIcon::Speeder || I == EDHMapIcon::Car; }
}

// ---------------------------------------------------------------------------------------------- the small map
class SDHMapCorner : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SDHMapCorner) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UDHMapSubsystem>, Owner)
	SLATE_END_ARGS()
	static constexpr float Side = 196.f, Foot = 24.f;

	void Construct(const FArguments& InArgs)
	{
		Owner = InArgs._Owner;
		SetCanTick(false);
	}
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(Side, Side + Foot); }

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override
	{
		using namespace DHMapInk;
		const UDHMapSubsystem* M = Owner.Get();
		const float Fade = Style.GetColorAndOpacityTint().A;
		if (!M || !M->GetCity() || Fade < .02f)
		{
			return Layer;
		}
		// in a place with several floors the small map shows the one she is on
		if (const UDHDeckMap* Decks = UDHDeckMap::Get(M); Decks && Decks->IsOn())
		{
			return DHPaintSmallDeck(*Decks, Geo, Out, Layer, Fade, Side, Foot, M->HasMouse() && IsHovered());
		}
		const FVector2D Mid(Side * .5), Me = M->GetPlayer();
		const double Scale = (Side * .5 - 4.) / (M->GetReach() * 100.);
		FPen P{*M, Geo, Out, Layer, Me, Mid, Scale, Fade};
		P.Box(FVector2D::ZeroVector, FVector2D(Side, Side + Foot), M->HasMouse() && IsHovered() ? Red() : Ink());
		++Layer;
		const FVector2f In(4.f, 4.f), Size(Side - 8.f, Side - 8.f);
		Out.PushClip(FSlateClippingZone(Geo.ToPaintGeometry(Size, FSlateLayoutTransform(In))));
		P.Sheets();
		const double Edge = Side * .5 - 4., Seen = Edge + 12.;
		const auto Near = [&](const FVector2D& L) { return FMath::Abs(L.X - Mid.X) < Seen && FMath::Abs(L.Y - Mid.Y) < Seen; };
		const auto Hold = [&](FVector2D L, double Inset) { return Mid + FVector2D(FMath::Clamp(L.X - Mid.X, -Edge + Inset, Edge - Inset), FMath::Clamp(L.Y - Mid.Y, -Edge + Inset, Edge - Inset)); };
		for (const FDHCityPlace& Q : M->GetCity()->Places)
		{
			const FVector2D L = P.To(Q.At);
			if (Near(L) && M->GetReach() < 300.f)
			{
				P.Icon(EDHMapIcon(Q.Kind), L, 21.f, 0.f, .95f);
			}
		}
		++Layer;
		for (const FDHMapMark& Q : M->GetMovers())
		{
			const FVector2D L = P.To(Q.At);
			if (Near(L) || Q.bAlways)
			{
				P.Icon(Q.Icon, Q.bAlways ? Hold(L, 11.) : L, Q.Icon == EDHMapIcon::Enemy ? 16.f : !Q.Name.IsEmpty() ? 26.f : Q.Icon == EDHMapIcon::Talk ? 17.f : 21.f, Turns(Q.Icon) ? Q.Yaw + 90.f : 0.f);
			}
		}
		++Layer;
		if (M->HasGoal())
		{
			// the pin stands on its point
			P.Icon(EDHMapIcon::Chosen, Hold(P.To(M->GetGoal()) - FVector2D(0, 11), 12.), 26.f);
			++Layer;
		}
		P.Icon(EDHMapIcon::Player, Mid, 24.f, M->GetPlayerYaw() + 90.f);
		++Layer;
		Out.PopClip();
		// north is always up: a small tick says so
		P.Box(FVector2D(Side * .5 - 1.5, 0), FVector2D(3, 9), Paper());
		// the strip below: where one is, or how far there still is to go
		const FText Label = M->HasGoal() ? FText::Format(LOCTEXT("Goal", "{0}  {1}"), M->GetGoalName(), Metres(FVector2D::Distance(M->GetGoal(), Me))) : M->GetWhere();
		const FSlateFontInfo F = Font("Bold", 11);
		P.Text(Label, FVector2D(Side * .5, Side - .5), F, M->HasGoal() ? Hex(TEXT("E9A77F")) : Paper());
		return Layer + 1;
	}

private:
	TWeakObjectPtr<UDHMapSubsystem> Owner;
};

void SDHMiniMap::Construct(const FArguments& InArgs)
{
	using namespace DHMapInk;
	Owner = InArgs._Owner;
	ChildSlot.HAlign(HAlign_Fill).VAlign(VAlign_Fill)
	[
		SNew(SScaleBox).Stretch(EStretch::UserSpecified).UserSpecifiedScale_Lambda([this] { return FMath::Max(GetCachedGeometry().GetLocalSize().Y / 900.f, .5f); })
		.HAlign(HAlign_Left).VAlign(VAlign_Top)
		[
			SNew(SBox).Padding(FMargin(26, 24, 0, 0))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()[SAssignNew(Round, SDHMapCorner).Owner(InArgs._Owner)]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Left).Padding(0, 5, 0, 0)
				[
					SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush")).BorderBackgroundColor(Ink(.62f)).Padding(FMargin(8, 2, 9, 3))
					[
						SNew(STextBlock).Font(Font("Regular", 11)).ColorAndOpacity(Paper(1.f))
						.Text_Lambda([this] { return Owner.IsValid() && Owner->HasMouse() ? FText::Format(LOCTEXT("Click", "Click the map to open it.  {0} to go back."), FDHKeys::Label(EDHAct::Mouse)) : FText::Format(LOCTEXT("Keys", "{0}  Map    {1}  Watch    {2}  Mouse"), FDHKeys::Label(EDHAct::Map), FDHKeys::Label(EDHAct::Watch), FDHKeys::Label(EDHAct::Mouse)); })
					]
				]
			]
		]
	];
}

FReply SDHMiniMap::OnMouseButtonDown(const FGeometry&, const FPointerEvent& Event)
{
	UDHMapSubsystem* M = Owner.Get();
	if (!M || !M->HasMouse())
	{
		return FReply::Unhandled();
	}
	const bool bOnMap = Round.IsValid() && Round->GetCachedGeometry().IsUnderLocation(Event.GetScreenSpacePosition());
	M->LendMouse(false);
	if (bOnMap)
	{
		M->OpenMap();
	}
	return FReply::Handled();
}

// ---------------------------------------------------------------------------------------------- the big sheet
class SDHMapSheet : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SDHMapSheet) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UDHMapSubsystem>, Owner)
	SLATE_END_ARGS()

	TFunction<void(int32)> OnChosen;
	int32 Chosen = -1;
	/** A point of the player's own, instead of a place. */
	TOptional<FVector2D> Own;

	void Construct(const FArguments& InArgs)
	{
		Owner = InArgs._Owner;
		if (const UDHMapSubsystem* M = Owner.Get())
		{
			ShowCity(M->InCity(M->GetPlayer()));
			Focus = Want;
			Reach = WantReach;
		}
		SetClipping(EWidgetClipping::ClipToBounds);
	}
	void ShowCity(bool bCity)
	{
		const UDHMapSubsystem* M = Owner.Get();
		Want = bCity && M ? M->GetCity()->Center : FVector2D::ZeroVector;
		WantReach = bCity ? 53500. : UDHMapSubsystem::WorldHalf * .97;
	}
	bool IsCity() const { return WantReach < 90000.; }
	void GoTo(const FVector2D& At, double R)
	{
		Want = At;
		WantReach = FMath::Min(WantReach, R);
	}
	/** To a place in the desert, with enough round it to see where it lies. */
	void GoFar(const FVector2D& At)
	{
		WantReach = FMath::Max(WantReach, 190000.);
		Want = At;
		Bound();
	}
	void Zoom(double By) { WantReach = FMath::Clamp(WantReach * By, 6000., UDHMapSubsystem::WorldHalf); }
	void Pan(const FVector2D& By) { Want += By * WantReach; Bound(); }

	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(700, 700); }
	virtual bool ComputeVolatility() const override { return true; }

	virtual void Tick(const FGeometry& Geo, const double, const float Dt) override
	{
		const double K = 1. - FMath::Exp(-14. * Dt);
		Focus = FMath::Lerp(Focus, Want, K);
		Reach *= FMath::Pow(WantReach / Reach, K);
	}

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override
	{
		using namespace DHMapInk;
		const UDHMapSubsystem* M = Owner.Get();
		if (!M)
		{
			return Layer;
		}
		const FVector2D Size = Geo.GetLocalSize();
		FPen P{*M, Geo, Out, Layer, Focus, Size * .5, Scale(Geo)};
		P.Box(FVector2D::ZeroVector, Size, Wash());
		++Layer;
		P.Sheets();
		const double MetrePx = P.Scale * 100.;
		const bool bClose = MetrePx > .45;
		const TArray<FDHMapSpot>& Places = M->GetSpots();
		if (bClose)
		{
			for (int32 I = 0; I < Places.Num(); ++I)
			{
				if (Places[I].Water > 0.f)
				{
					continue;
				}
				const FVector2D L = P.To(Places[I].At);
				const bool bMain = Places[I].Kind == EDHPlace::Square || Places[I].Kind == EDHPlace::Civic || Places[I].Kind == EDHPlace::Gate;
				const bool bPicked = I == Chosen || I == Over;
				P.Icon(EDHMapIcon(Places[I].Kind), L, bPicked ? 38.f : bMain ? 28.f : 22.f);
				if (MetrePx > (bMain ? 1.25 : 2.1) && !bPicked)
				{
					P.Text(Places[I].Name, L + FVector2D(0, bMain ? 14 : 11), Font("Bold", 10, 1), Ink());
				}
			}
			++Layer;
		}
		else
		{
			P.Icon(EDHMapIcon::Gate, P.To(M->GetCity()->Center - FVector2D(52000, 0)), 26.f);
			P.Text(LOCTEXT("TheCity", "The city"), P.To(M->GetCity()->Center) - FVector2D(0, 10), Font("Black", 15, 1), Ink());
		}
		// the waters of the desert are painted; near and far they have their names under them
		for (int32 I = 0; I < Places.Num(); ++I)
		{
			if (Places[I].Water > 0.f)
			{
				const bool bPicked = I == Chosen || I == Over;
				const FVector2D L = P.To(Places[I].At);
				if (bPicked && !bClose)
				{
					P.Box(L - FVector2D(8, 8), FVector2D(16, 16), Hex(TEXT("4F9FA8")), Drop());
				}
				P.Text(Places[I].Name, L + FVector2D(0, bClose ? FMath::Min(Places[I].Water * P.Scale * .7, 200.) : 13.), Font(bPicked ? "Black" : "Bold", bPicked ? 14 : 12, bPicked ? 2 : 1), I == Chosen ? Red() : bPicked ? Ink() : Hex(TEXT("2F6A73")));
			}
		}
		++Layer;
		if (bClose && MetrePx < 1.6)
		{
			for (const TPair<EDHQuarter, FVector2D>& Q : M->GetQuarters())
			{
				P.Text(FText::FromString(UDHMapSubsystem::QuarterName(Q.Key).ToString().ToUpper()), P.To(Q.Value) - FVector2D(0, 14), Font("Black", 14, 2), Soft());
			}
			++Layer;
		}
		for (const FDHMapMark& Q : M->GetMovers())
		{
			if (!Q.Name.IsEmpty())
			{
				const FVector2D L = P.To(Q.At);
				const FVector2D S(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Q.Name, Font("Bold", 13, 1)));
				P.Icon(Q.Icon, L, 44.f);
				P.Box(L + FVector2D(-S.X * .5 - 7., 24.), S + FVector2D(14., 4.), Red());
				P.Text(Q.Name, L + FVector2D(0, 26), Font("Bold", 13, 1), Paper());
			}
			else if (Q.Icon != EDHMapIcon::Talk && (bClose || Q.Icon != EDHMapIcon::Car))
			{
				P.Icon(Q.Icon, P.To(Q.At), Q.Icon == EDHMapIcon::Enemy ? 20.f : 28.f, Turns(Q.Icon) ? Q.Yaw + 90.f : 0.f);
			}
		}
		++Layer;
		if (M->HasGoal())
		{
			P.Icon(EDHMapIcon::Chosen, P.To(M->GetGoal()) - FVector2D(0, 20), 42.f);
			++Layer;
		}
		P.Icon(EDHMapIcon::Player, P.To(M->GetPlayer()), 34.f, M->GetPlayerYaw() + 90.f);
		++Layer;
		if (Own.IsSet())
		{
			const FVector2D L = P.To(Own.GetValue());
			P.Line(L - FVector2D(9, 9), L + FVector2D(9, 9), Red(), 4.f);
			P.Line(L - FVector2D(9, -9), L + FVector2D(9, -9), Red(), 4.f);
			++Layer;
		}
		for (int32 I : {Over, Chosen})
		{
			if (bClose && Places.IsValidIndex(I) && Places[I].Water <= 0.f)
			{
				P.Text(Places[I].Name, P.To(Places[I].At) + FVector2D(0, 19), Font("Black", 14, 2), I == Chosen ? Red() : Ink());
				if (Over == Chosen)
				{
					break;
				}
			}
		}
		return Layer + 1;
	}

	virtual FReply OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& E) override
	{
		Dragged = 0.f;
		return FReply::Handled().CaptureMouse(SharedThis(this));
	}
	virtual FReply OnMouseMove(const FGeometry& Geo, const FPointerEvent& E) override
	{
		if (HasMouseCapture())
		{
			const FVector2D D = E.GetCursorDelta() / Geo.Scale;
			Dragged += D.Size();
			if (Dragged > 5.f)
			{
				Want -= D / Scale(Geo);
				Bound();
				Focus = Want;
			}
			return FReply::Handled();
		}
		Over = At(Geo, E.GetScreenSpacePosition());
		return FReply::Unhandled();
	}
	virtual FReply OnMouseButtonUp(const FGeometry& Geo, const FPointerEvent& E) override
	{
		if (HasMouseCapture())
		{
			if (Dragged <= 5.f)
			{
				const int32 I = E.GetEffectingButton() == EKeys::LeftMouseButton ? At(Geo, E.GetScreenSpacePosition()) : -1;
				Own.Reset();
				if (I < 0)
				{
					Own = Focus + (FVector2D(Geo.AbsoluteToLocal(E.GetScreenSpacePosition())) - FVector2D(Geo.GetLocalSize()) * .5) / Scale(Geo);
				}
				if (OnChosen)
				{
					OnChosen(I);
				}
			}
			return FReply::Handled().ReleaseMouseCapture();
		}
		return FReply::Unhandled();
	}
	virtual FReply OnMouseWheel(const FGeometry& Geo, const FPointerEvent& E) override
	{
		// what is under the hand stays under it
		const FVector2D Off = (FVector2D(Geo.AbsoluteToLocal(E.GetScreenSpacePosition())) - FVector2D(Geo.GetLocalSize()) * .5) / (FMath::Min(Geo.GetLocalSize().X, Geo.GetLocalSize().Y) * .5);
		const FVector2D Under = Want + Off * WantReach;
		Zoom(FMath::Pow(.8, double(E.GetWheelDelta())));
		Want = Under - Off * WantReach;
		Bound();
		return FReply::Handled();
	}
	virtual void OnMouseLeave(const FPointerEvent&) override { Over = -1; }
	virtual FCursorReply OnCursorQuery(const FGeometry&, const FPointerEvent&) const override
	{
		return FCursorReply::Cursor(HasMouseCapture() && Dragged > 5.f ? EMouseCursor::GrabHandClosed : Over >= 0 ? EMouseCursor::Hand : EMouseCursor::Default);
	}

private:
	double Scale(const FGeometry& Geo) const { return FMath::Min(Geo.GetLocalSize().X, Geo.GetLocalSize().Y) * .5 / Reach; }
	void Bound()
	{
		const double L = UDHMapSubsystem::WorldHalf;
		Want.X = FMath::Clamp(Want.X, -L, L);
		Want.Y = FMath::Clamp(Want.Y, -L, L);
	}
	int32 At(const FGeometry& Geo, const FVector2D& Screen) const
	{
		const UDHMapSubsystem* M = Owner.Get();
		const double S = Scale(Geo);
		if (!M)
		{
			return -1;
		}
		const FVector2D L(Geo.AbsoluteToLocal(Screen));
		double Best = FMath::Square(17.);
		int32 Found = -1;
		const TArray<FDHMapSpot>& Places = M->GetSpots();
		for (int32 I = 0; I < Places.Num(); ++I)
		{
			if (Places[I].Water <= 0.f && S * 100. <= .45)
			{
				continue;		// from far away the city is one thing
			}
			const double D = FVector2D::DistSquared(FVector2D(Geo.GetLocalSize()) * .5 + (Places[I].At - Focus) * S, L);
			if (D < Best)
			{
				Best = D;
				Found = I;
			}
		}
		return Found;
	}

	TWeakObjectPtr<UDHMapSubsystem> Owner;
	FVector2D Focus = FVector2D::ZeroVector, Want = FVector2D::ZeroVector;
	/** cm from the middle of the sheet to its nearer edge. */
	double Reach = 56000., WantReach = 56000.;
	float Dragged = 0.f;
	int32 Over = -1;
};

TSharedRef<SWidget> SDHMapScreen::Press(const TAttribute<FText>& Label, TFunction<void()> Do, float Width)
{
	using namespace DHMapInk;
	TSharedPtr<SButton> B;
	SAssignNew(B, SButton).ButtonStyle(Bare()).IsFocusable(false).OnClicked_Lambda([Do] { Do(); return FReply::Handled(); });
	TWeakPtr<SButton> Weak = B;
	B->SetContent(SNew(SBorder).BorderImage(Flat()).Padding(FMargin(14, 8)).HAlign(HAlign_Center).BorderBackgroundColor_Lambda([Weak] { return FSlateColor(Weak.IsValid() && Weak.Pin()->IsHovered() ? Red() : Ink()); })
		[SNew(STextBlock).Font(Font("Bold", 14)).ColorAndOpacity(Paper()).Text(Label)]);
	return SNew(SBox).MinDesiredWidth(Width)[B.ToSharedRef()];
}

TSharedRef<SWidget> SDHMapScreen::Row(int32 I)
{
	using namespace DHMapInk;
	const UDHMapSubsystem* M = Owner.Get();
	const FDHMapSpot& Q = M->GetSpots()[I];
	TSharedPtr<SButton> B;
	SAssignNew(B, SButton).ButtonStyle(Bare()).IsFocusable(false).HAlign(HAlign_Fill).OnClicked_Lambda([this, I] { Choose(I); return FReply::Handled(); });
	TWeakPtr<SButton> Weak = B;
	B->SetContent(SNew(SBorder).BorderImage(Flat()).Padding(FMargin(6, 3)).BorderBackgroundColor_Lambda([this, I, Weak] { return FSlateColor(Sheet->Chosen == I || (Weak.IsValid() && Weak.Pin()->IsHovered()) ? Wash() : FLinearColor(0, 0, 0, 0)); })
	[
		SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(SBox).WidthOverride(22).HeightOverride(22)[SNew(SImage).Image(Stamp(*M, Q))]]
		+ SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center).Padding(8, 0, 0, 0)[SNew(STextBlock).Font(Font("Regular", 13)).ColorAndOpacity(Ink()).Text(Q.Name)]
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(STextBlock).Font(Font("Regular", 11)).ColorAndOpacity(Soft()).Text(Metres(FVector2D::Distance(Q.At, M->GetPlayer())))]
	]);
	Rows.Add(I, B);
	return B.ToSharedRef();
}

void SDHMapScreen::Construct(const FArguments& InArgs)
{
	using namespace DHMapInk;
	Owner = InArgs._Owner;
	const UDHMapSubsystem* M = Owner.Get();
	if (!M || !M->GetCity())
	{
		return;
	}
	SAssignNew(Sheet, SDHMapSheet).Owner(Owner);
	Sheet->OnChosen = [this](int32 I)
	{
		Sheet->Chosen = I;
		if (I >= 0 && Rows.Contains(I))
		{
			List->ScrollDescendantIntoView(Rows[I], true);
		}
	};
	SAssignNew(List, SScrollBox).ScrollBarThickness(FVector2D(5, 5));
	const TArray<FDHMapSpot>& Places = M->GetSpots();
	for (EDHPlace K : {EDHPlace::Square, EDHPlace::Civic, EDHPlace::Shop, EDHPlace::Inn, EDHPlace::Tram, EDHPlace::Work, EDHPlace::Garrison, EDHPlace::Home, EDHPlace::Gate})
	{
		bool bHead = false;
		for (int32 I = 0; I < Places.Num(); ++I)
		{
			if (Places[I].Kind != K || Places[I].Water > 0.f)
			{
				continue;
			}
			if (!bHead)
			{
				bHead = true;
				List->AddSlot().Padding(6, List->GetChildren()->Num() ? 12 : 0, 0, 3)[SNew(STextBlock).Font(Font("Bold", 11)).ColorAndOpacity(Red()).Text(UDHMapSubsystem::KindName(K))];
			}
			Order.Add(I);
			List->AddSlot()[Row(I)];
		}
	}
	bool bWater = false;
	for (int32 I = 0; I < Places.Num(); ++I)
	{
		if (Places[I].Water > 0.f)
		{
			if (!bWater)
			{
				bWater = true;
				List->AddSlot().Padding(6, 12, 0, 3)[SNew(STextBlock).Font(Font("Bold", 11)).ColorAndOpacity(Red()).Text(LOCTEXT("KWater", "Water in the desert"))];
			}
			Order.Add(I);
			List->AddSlot()[Row(I)];
		}
	}
	const auto Told = [this]
	{
		const UDHMapSubsystem* S = Owner.Get();
		if (!S)
		{
			return FText::GetEmpty();
		}
		const TArray<FDHMapSpot>& All = S->GetSpots();
		return All.IsValidIndex(Sheet->Chosen) ? All[Sheet->Chosen].Name : Sheet->Own.IsSet() ? LOCTEXT("OwnPoint", "A point of your own") : S->GetWhere();
	};
	const auto Far = [this]
	{
		const UDHMapSubsystem* S = Owner.Get();
		if (!S)
		{
			return FText::GetEmpty();
		}
		const TArray<FDHMapSpot>& All = S->GetSpots();
		if (!All.IsValidIndex(Sheet->Chosen) && !Sheet->Own.IsSet())
		{
			return LOCTEXT("Here", "You are here");
		}
		const FVector2D D = (All.IsValidIndex(Sheet->Chosen) ? All[Sheet->Chosen].At : Sheet->Own.GetValue()) - S->GetPlayer();
		static const FText Ways[8] = {LOCTEXT("E", "east"), LOCTEXT("SE", "southeast"), LOCTEXT("S", "south"), LOCTEXT("SW", "southwest"), LOCTEXT("W", "west"), LOCTEXT("NW", "northwest"), LOCTEXT("N", "north"), LOCTEXT("NE", "northeast")};
		return FText::Format(LOCTEXT("Away", "{0} to the {1}"), Metres(D.Size()), Ways[(FMath::RoundToInt(FMath::RadiansToDegrees(FMath::Atan2(D.Y, D.X)) / 45.) + 8) % 8]);
	};
	ChildSlot
	[
		SNew(SOverlay)
		+ SOverlay::Slot()[SNew(SBorder).BorderImage(Flat()).BorderBackgroundColor(Ink(.62f))]
		+ SOverlay::Slot()
		[
			SNew(SScaleBox).Stretch(EStretch::UserSpecified).UserSpecifiedScale_Lambda([this] { return FMath::Max(GetCachedGeometry().GetLocalSize().Y / 900.f, .5f); })
			.HAlign(HAlign_Center).VAlign(VAlign_Center)
			[
				SNew(SBox).HeightOverride(836)
				.WidthOverride_Lambda([this] { const FVector2D S = GetCachedGeometry().GetLocalSize(); return FOptionalSize(FMath::Clamp(S.X / FMath::Max(S.Y, 1.) * 900. - 64., 900., 1640.)); })
				[
					SNew(SBorder).BorderImage(Flat()).BorderBackgroundColor(Ink()).Padding(4)
					[
						SNew(SHorizontalBox)
						+ SHorizontalBox::Slot().FillWidth(1)[Sheet.ToSharedRef()]
						+ SHorizontalBox::Slot().AutoWidth().Padding(4, 0, 0, 0)
						[
							SNew(SBorder).BorderImage(Flat()).BorderBackgroundColor(Paper()).Padding(FMargin(22, 18, 18, 16))
							[
								SNew(SBox).WidthOverride(292)
								[
									SNew(SVerticalBox)
									+ SVerticalBox::Slot().AutoHeight()[SNew(STextBlock).Font(Font("Black", 24)).ColorAndOpacity(Ink()).Text_Lambda([this] { return Sheet->IsCity() ? LOCTEXT("City", "The city") : LOCTEXT("Land", "The desert"); })]
									+ SVerticalBox::Slot().AutoHeight().Padding(0, 10, 0, 14)
									[
										SNew(SHorizontalBox)
										+ SHorizontalBox::Slot().FillWidth(1).Padding(0, 0, 6, 0)[Press(LOCTEXT("ToCity", "City"), [this] { Sheet->ShowCity(true); }, 0)]
										+ SHorizontalBox::Slot().FillWidth(1).Padding(0, 0, 6, 0)[Press(LOCTEXT("ToLand", "Desert"), [this] { Sheet->ShowCity(false); }, 0)]
										+ SHorizontalBox::Slot().FillWidth(1)[Press(LOCTEXT("ToMe", "Me"), [this] { if (Owner.IsValid()) { Sheet->GoTo(Owner->GetPlayer(), 18000.); } }, 0)]
									]
									+ SVerticalBox::Slot().FillHeight(1)[List.ToSharedRef()]
									+ SVerticalBox::Slot().AutoHeight().Padding(0, 12, 0, 0)[SNew(SBox).HeightOverride(3)[SNew(SBorder).BorderImage(Flat()).BorderBackgroundColor(Ink())]]
									+ SVerticalBox::Slot().AutoHeight().Padding(0, 12, 0, 0)[SNew(STextBlock).Font(Font("Black", 17)).ColorAndOpacity(Ink()).AutoWrapText(true).Text_Lambda(Told)]
									+ SVerticalBox::Slot().AutoHeight().Padding(0, 3, 0, 10)[SNew(STextBlock).Font(Font("Regular", 13)).ColorAndOpacity(Soft()).Text_Lambda(Far)]
									+ SVerticalBox::Slot().AutoHeight()
									[
										SNew(SHorizontalBox)
										+ SHorizontalBox::Slot().FillWidth(1.6f).Padding(0, 0, 6, 0)
										[Press(TAttribute<FText>::CreateLambda([this] { return Sheet->Chosen < 0 && !Sheet->Own.IsSet() && Owner.IsValid() && Owner->HasGoal() ? LOCTEXT("Unmark", "Remove the pin") : LOCTEXT("Mark", "Pin it"); }), [this] { Mark(); }, 0)]
										+ SHorizontalBox::Slot().FillWidth(1)[Press(LOCTEXT("Close", "Close"), [this] { if (Owner.IsValid()) { Owner->CloseMap(); } }, 0)]
									]
									+ SVerticalBox::Slot().AutoHeight().Padding(0, 12, 0, 0)
									[SNew(STextBlock).Font(Font("Regular", 11)).ColorAndOpacity(Soft()).AutoWrapText(true).Text(LOCTEXT("Help", "Drag to move, wheel to zoom, click a place. Up and Down to choose, Enter to pin it. Esc to close."))]
								]
							]
						]
					]
				]
			]
		]
	];
}

void SDHMapScreen::Choose(int32 I)
{
	const UDHMapSubsystem* M = Owner.Get();
	if (!M || !M->GetSpots().IsValidIndex(I))
	{
		return;
	}
	Sheet->Chosen = I;
	Sheet->Own.Reset();
	if (const FDHMapSpot& Q = M->GetSpots()[I]; Q.Water > 0.f)
	{
		Sheet->GoFar(Q.At);
	}
	else
	{
		Sheet->GoTo(Q.At, 26000.);
	}
	if (Rows.Contains(I))
	{
		List->ScrollDescendantIntoView(Rows[I], true);
	}
}

bool SDHMapScreen::PickByName(const FString& Name)
{
	const UDHMapSubsystem* M = Owner.Get();
	for (int32 I = 0; M && I < M->GetSpots().Num(); ++I)
	{
		if (M->GetSpots()[I].Name.ToString() == Name)
		{
			Choose(I);
			Mark();
			return true;
		}
	}
	return false;
}

void SDHMapScreen::Step(int32 By)
{
	if (Order.Num())
	{
		const int32 Now = Order.IndexOfByKey(Sheet->Chosen);
		Choose(Order[Now < 0 ? 0 : (Now + By + Order.Num()) % Order.Num()]);
	}
}

void SDHMapScreen::Mark()
{
	UDHMapSubsystem* M = Owner.Get();
	if (!M)
	{
		return;
	}
	const TArray<FDHMapSpot>& Places = M->GetSpots();
	if (Places.IsValidIndex(Sheet->Chosen))
	{
		M->SetGoal(Places[Sheet->Chosen].At, Places[Sheet->Chosen].Name);
	}
	else if (Sheet->Own.IsSet())
	{
		M->SetGoal(Sheet->Own.GetValue(), LOCTEXT("Pin", "Your pin"));
		Sheet->Own.Reset();
	}
	else
	{
		M->ClearGoal();
	}
}

FReply SDHMapScreen::OnKeyDown(const FGeometry&, const FKeyEvent& Event)
{
	const FKey K = Event.GetKey();
	if (K == EKeys::Up || K == EKeys::Gamepad_DPad_Up)
	{
		Step(-1);
	}
	else if (K == EKeys::Down || K == EKeys::Gamepad_DPad_Down)
	{
		Step(1);
	}
	else if (K == EKeys::Enter || K == EKeys::Gamepad_FaceButton_Bottom)
	{
		Mark();
	}
	else if (K == EKeys::W || K == EKeys::A || K == EKeys::S || K == EKeys::D)
	{
		Sheet->Pan(FVector2D(K == EKeys::D ? .18 : K == EKeys::A ? -.18 : 0., K == EKeys::S ? .18 : K == EKeys::W ? -.18 : 0.));
	}
	else if (K == EKeys::Q || K == EKeys::Gamepad_LeftShoulder)
	{
		Sheet->Zoom(1.25);
	}
	else if (K == EKeys::E || K == EKeys::Gamepad_RightShoulder)
	{
		Sheet->Zoom(.8);
	}
	return FReply::Handled();
}

#undef LOCTEXT_NAMESPACE
