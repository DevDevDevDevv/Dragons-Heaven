#include "DHCombatDraw.h"

#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"

FVector2D DHCombatDraw::Measure(const FText& Text, const FSlateFontInfo& Font)
{
	return FVector2D(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Text, Font));
}

float DHCombatDraw::Write(UCanvas* Canvas, const FVector2D& At, const FText& Text, const FSlateFontInfo& Font, const FLinearColor& Colour, float Align, float Shadow)
{
	const FVector2D Size = Measure(Text, Font);
	FCanvasTextItem T(FVector2D(FMath::RoundToFloat(At.X - Size.X * Align), FMath::RoundToFloat(At.Y)), Text, Font, Colour);
	T.BlendMode = SE_BLEND_Translucent;
	if (Shadow > 0.f)
	{
		T.EnableShadow(Ink(0.85f * Colour.A), FVector2D(FMath::Max(Shadow, 1.f)));
	}
	Canvas->DrawItem(T);
	return Size.X;
}

void DHCombatDraw::Prompt(UCanvas* Canvas, const FText& Key, const FText& What, const FText& About)
{
	const float Scale = FMath::Max(Canvas->SizeY / 900.f, .5f);
	const FText Texts[3] = {Key, What, About};
	const FSlateFontInfo Fonts[3] = {Type("Bold", 11 * Scale), Type("Bold", 12 * Scale), Type("Regular", 10 * Scale)};
	FVector2D Size[3];
	for (int32 K = 0; K < 3; ++K)
	{
		Size[K] = Measure(Texts[K], Fonts[K]);
	}
	const float Pad = 9.f * Scale, Cap = FMath::Max(22.f * Scale, float(Size[0].X) + 8.f * Scale), High = 22.f * Scale, Edge = FMath::Max(FMath::RoundToFloat(1.6f * Scale), 1.f);
	const float Width = Cap + Pad + Size[1].X + Pad + Size[2].X;
	const FVector2D At(FMath::RoundToFloat((Canvas->SizeX - Width) * .5f), FMath::RoundToFloat(Canvas->SizeY * .80f));
	// the key cap: paper with an inked edge
	Box(Canvas, At - FVector2D(Edge), FVector2D(Cap, High) + FVector2D(Edge * 2.f), Ink(.9f));
	Box(Canvas, At, FVector2D(Cap, High), Paper(.95f));
	const float X[3] = {float(At.X + (Cap - Size[0].X) * .5f), float(At.X + Cap + Pad), float(At.X + Cap + Pad * 2.f + Size[1].X)};
	const FLinearColor Colour[3] = {Ink(), Paper(), Paper(.72f)};
	for (int32 K = 0; K < 3; ++K)
	{
		Write(Canvas, FVector2D(X[K], At.Y + (High - Size[K].Y) * .5f), Texts[K], Fonts[K], Colour[K], 0.f, K ? 1.2f * Scale : 0.f);
	}
}
