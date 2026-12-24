#include "DHPaper.h"

#include "Brushes/SlateColorBrush.h"
#include "Brushes/SlateNoResource.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SLeafWidget.h"
#include "Widgets/Text/STextBlock.h"

namespace DHSheet
{
	FLinearColor Hex(const TCHAR* H) { return FLinearColor::FromSRGBColor(FColor::FromHex(H)); }
	FLinearColor Paper() { return Hex(TEXT("E4D6B4")); }
	FLinearColor Light() { return Hex(TEXT("EFE4C8")); }
	FLinearColor Wash() { return Hex(TEXT("D3BF93")); }
	FLinearColor Ink() { return Hex(TEXT("2B211B")); }
	FLinearColor Soft() { return Hex(TEXT("6A5743")); }
	FLinearColor Red() { return Hex(TEXT("9A3F2C")); }
	FLinearColor Brass() { return Hex(TEXT("A97F3C")); }
	FLinearColor Green() { return Hex(TEXT("55703F")); }

	const FSlateBrush* Flat()
	{
		static const FSlateColorBrush B(FLinearColor::White);
		return &B;
	}

	FSlateFontInfo Font(const ANSICHAR* Face, int32 Size) { return FCoreStyle::GetDefaultFontStyle(FName(Face), Size); }

	const FButtonStyle* Bare()
	{
		static const FButtonStyle S = FButtonStyle().SetNormal(FSlateNoResource()).SetHovered(FSlateNoResource()).SetPressed(FSlateNoResource()).SetDisabled(FSlateNoResource())
			.SetNormalPadding(FMargin(0)).SetPressedPadding(FMargin(0, 1, 0, 0));
		return &S;
	}

	TSharedRef<SWidget> Words(TAttribute<FText> Text, int32 Size, bool bBold, TAttribute<FSlateColor> Colour, bool bWrap)
	{
		return SNew(STextBlock).Font(Font(bBold ? "Bold" : "Regular", Size)).Text(Text).ColorAndOpacity(Colour).AutoWrapText(bWrap);
	}

	TSharedRef<SWidget> Rule()
	{
		return SNew(SBox).HeightOverride(1.5f)[SNew(SImage).Image(Flat()).ColorAndOpacity(Soft().CopyWithNewOpacity(0.45f))];
	}

	TSharedRef<SWidget> Link(FText Text, TFunction<bool()> Active, TFunction<void()> Click, int32 Size)
	{
		TSharedRef<SButton> B = SNew(SButton).ButtonStyle(Bare()).ContentPadding(0).IsFocusable(false).Cursor(EMouseCursor::Hand)
			.OnClicked_Lambda([Click] { Click(); return FReply::Handled(); });
		TWeakPtr<SButton> Weak = B;
		B->SetContent(
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()
			[
				SNew(STextBlock).Font(Font("Bold", Size)).Text(Text)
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

	TSharedRef<SWidget> Plate(TAttribute<FText> Text, TFunction<void()> Click, TAttribute<bool> Enabled, FText Key)
	{
		TSharedRef<SButton> B = SNew(SButton).ButtonStyle(Bare()).ContentPadding(0).IsFocusable(false).Cursor(EMouseCursor::Hand)
			.OnClicked_Lambda([Click, Enabled] { if (Enabled.Get()) { Click(); } return FReply::Handled(); });
		TWeakPtr<SButton> Weak = B;
		B->SetContent(
			SNew(SBorder).BorderImage(Flat()).Padding(FMargin(18, 9))
			.BorderBackgroundColor_Lambda([Weak, Enabled] { return FSlateColor(!Enabled.Get() ? Wash() : Weak.IsValid() && Weak.Pin()->IsHovered() ? Red() : Ink()); })
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth()
				[
					SNew(STextBlock).Font(Font("Bold", 15)).Text(Text).ColorAndOpacity_Lambda([Enabled] { return FSlateColor(Enabled.Get() ? Light() : Soft()); })
				]
				+ SHorizontalBox::Slot().AutoWidth().Padding(Key.IsEmpty() ? 0 : 12, 0, 0, 0)
				[
					SNew(STextBlock).Font(Font("Regular", 13)).Text(Key).ColorAndOpacity_Lambda([Enabled] { return FSlateColor(Enabled.Get() ? Wash() : Soft()); })
				]
			]);
		return B;
	}

	class SGauge : public SLeafWidget
	{
	public:
		SLATE_BEGIN_ARGS(SGauge) {}
			SLATE_ATTRIBUTE(float, Now)
			SLATE_ATTRIBUTE(float, Then)
			SLATE_ARGUMENT(float, Height)
		SLATE_END_ARGS()

		void Construct(const FArguments& Args)
		{
			Now = Args._Now;
			Then = Args._Then;
			Height = Args._Height;
			SetVisibility(EVisibility::HitTestInvisible);
		}
		virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(80.f, Height); }
		virtual int32 OnPaint(const FPaintArgs&, const FGeometry& Geo, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool) const override
		{
			const FVector2f S = Geo.GetLocalSize();
			const FLinearColor Tint = Style.GetColorAndOpacityTint();
			const auto Bar = [&](float From, float To, const FLinearColor& C, int32 Up)
			{
				if (To > From)
				{
					FSlateDrawElement::MakeBox(Out, Layer + Up, Geo.ToPaintGeometry(FVector2f((To - From) * S.X, S.Y), FSlateLayoutTransform(FVector2f(From * S.X, 0))), Flat(), ESlateDrawEffect::None, C * Tint);
				}
			};
			const float A = FMath::Clamp(Now.Get(0.f), 0.f, 1.f), B = Then.IsSet() ? FMath::Clamp(Then.Get(), 0.f, 1.f) : A;
			Bar(0.f, 1.f, Soft().CopyWithNewOpacity(0.22f), 0);
			Bar(0.f, FMath::Min(A, B), Ink(), 1);
			Bar(A, B, Green(), 1);
			Bar(B, A, Red(), 1);
			return Layer + 1;
		}

	private:
		TAttribute<float> Now, Then;
		float Height = 7.f;
	};

	TSharedRef<SWidget> Gauge(TAttribute<float> Now, TAttribute<float> Then, float Height)
	{
		return SNew(SGauge).Now(Now).Then(Then).Height(Height);
	}

	static FSlateResourceHandle White() { return FSlateApplication::Get().GetRenderer()->GetResourceHandle(*FCoreStyle::Get().GetBrush("WhiteBrush")); }

	void Sheet(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2f& At, const FVector2f& Size, float K, float Seed)
	{
		// a widget has no size yet in its first frame, and a sheet still unrolling may be a sliver: nothing to cut an edge from
		if (K <= 0.f || FMath::Min(Size.X, Size.Y) < 24.f * K)
		{
			return;
		}
		// all the way round, a little unevenly, as a knife along a ruler that slipped
		const auto Waver = [Seed](float T) { return 3.2f * FMath::Sin(T * 0.011f + Seed) + 1.8f * FMath::Sin(T * 0.037f + Seed * 2.f) + 0.7f * FMath::Sin(T * 0.13f); };
		TArray<FVector2f> Edge, Thin;
		const FVector2f C[5] = {At, At + FVector2f(Size.X, 0), At + Size, At + FVector2f(0, Size.Y), At};
		const FVector2f Mid = At + Size * 0.5f;
		float Gone = 0.f;
		for (int32 S = 0; S < 4; ++S)
		{
			const FVector2f Way = (C[S + 1] - C[S]).GetSafeNormal(), In(-Way.Y, Way.X);
			const float Long = (C[S + 1] - C[S]).Size();
			const int32 N = FMath::CeilToInt(Long / (18.f * K));
			for (int32 I = 0; I < N; ++I)
			{
				const float D = Long * I / N, W = Waver((Gone + D) / K) * K;
				Edge.Add(C[S] + Way * D + In * W);
				Thin.Add(C[S] + Way * FMath::Clamp(D, 10.f * K, Long - 10.f * K) + In * (W * 0.6f + 11.f * K));
			}
			Gone += Long;
		}
		const FVector2f FirstEdge = Edge[0], FirstThin = Thin[0];
		Edge.Add(FirstEdge);
		Thin.Add(FirstThin);
		const FSlateRenderTransform& RT = Geo.GetAccumulatedRenderTransform();
		const auto Fan = [&](const FVector2f& Shift, const FLinearColor& Colour, int32 Up)
		{
			TArray<FSlateVertex> V;
			TArray<SlateIndex> Idx;
			const FColor Col = Colour.ToFColor(true);
			V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(RT, Mid + Shift, FVector2f(0.5f, 0.5f), Col));
			for (int32 I = 0; I < Edge.Num(); ++I)
			{
				V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(RT, Edge[I] + Shift, FVector2f(0, 0), Col));
				if (I)
				{
					Idx.Append({SlateIndex(0), SlateIndex(I), SlateIndex(I + 1)});
				}
			}
			FSlateDrawElement::MakeCustomVerts(Out, Layer + Up, White(), V, Idx, nullptr, 0, 0);
		};
		Fan(FVector2f(9.f * K, 11.f * K), FLinearColor(0.02f, 0.012f, 0.008f, 0.38f), 0);
		Fan(FVector2f::ZeroVector, Paper(), 1);
		FSlateDrawElement::MakeLines(Out, Layer + 2, Geo.ToPaintGeometry(), Edge, ESlateDrawEffect::None, Ink(), true, 4.5f * K);
		FSlateDrawElement::MakeLines(Out, Layer + 2, Geo.ToPaintGeometry(), Thin, ESlateDrawEffect::None, Ink().CopyWithNewOpacity(0.45f), true, 1.3f * K);
	}

	void Disc(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2f& Middle, float Radius, const FLinearColor& Rim, const FLinearColor& Centre)
	{
		constexpr int32 N = 56;
		const FSlateRenderTransform& RT = Geo.GetAccumulatedRenderTransform();
		TArray<FSlateVertex> V;
		TArray<SlateIndex> Idx;
		V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(RT, Middle, FVector2f(0.5f, 0.5f), Centre.ToFColor(true)));
		for (int32 I = 0; I <= N; ++I)
		{
			const float A = I * UE_TWO_PI / N;
			V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(RT, Middle + FVector2f(FMath::Cos(A), FMath::Sin(A)) * Radius, FVector2f(0, 0), Rim.ToFColor(true)));
			if (I)
			{
				Idx.Append({SlateIndex(0), SlateIndex(I), SlateIndex(I + 1)});
			}
		}
		FSlateDrawElement::MakeCustomVerts(Out, Layer, White(), V, Idx, nullptr, 0, 0);
	}

	void Wedge(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2f& Middle, float Inner, float Outer, float From, float To, const FLinearColor& Colour)
	{
		const int32 N = FMath::Max(FMath::CeilToInt((To - From) / 5.f), 1);
		const FSlateRenderTransform& RT = Geo.GetAccumulatedRenderTransform();
		const FColor Col = Colour.ToFColor(true);
		TArray<FSlateVertex> V;
		TArray<SlateIndex> Idx;
		for (int32 I = 0; I <= N; ++I)
		{
			const float A = FMath::DegreesToRadians(FMath::Lerp(From, To, static_cast<float>(I) / N));
			const FVector2f D(FMath::Cos(A), FMath::Sin(A));
			V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(RT, Middle + D * Inner, FVector2f(0, 0), Col));
			V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(RT, Middle + D * Outer, FVector2f(0, 0), Col));
			if (I)
			{
				const SlateIndex B = SlateIndex(I * 2);
				Idx.Append({SlateIndex(B - 2), SlateIndex(B - 1), B, SlateIndex(B - 1), SlateIndex(B + 1), B});
			}
		}
		FSlateDrawElement::MakeCustomVerts(Out, Layer, White(), V, Idx, nullptr, 0, 0);
	}

	void Ring(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2f& Middle, float Radius, const FLinearColor& Colour, float Thick)
	{
		TArray<FVector2f> P;
		for (int32 I = 0; I <= 72; ++I)
		{
			const float A = I * UE_TWO_PI / 72.f;
			P.Add(Middle + FVector2f(FMath::Cos(A), FMath::Sin(A)) * Radius);
		}
		FSlateDrawElement::MakeLines(Out, Layer, Geo.ToPaintGeometry(), P, ESlateDrawEffect::None, Colour, true, Thick);
	}
}
