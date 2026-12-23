// Small drawing helpers for combat marks on the HUD canvas, in the paper and ink of the menus.

#pragma once

#include "CoreMinimal.h"
#include "CanvasItem.h"
#include "Engine/Font.h"
#include "Fonts/SlateFontInfo.h"
#include "Engine/Canvas.h"

namespace DHCombatDraw
{
	inline FLinearColor Hex(const TCHAR* H, float Alpha = 1.f)
	{
		FLinearColor C = FLinearColor::FromSRGBColor(FColor::FromHex(H));
		C.A = Alpha;
		return C;
	}
	inline FLinearColor Paper(float A = 1.f) { return Hex(TEXT("E4D6B4"), A); }
	inline FLinearColor Ink(float A = 1.f) { return Hex(TEXT("2B211B"), A); }
	inline FLinearColor Red(float A = 1.f) { return Hex(TEXT("9A3F2C"), A); }

	/** Letters for the canvas. The canvas only draws faces that come from a font asset, not the ones Slate carries in itself. */
	inline FSlateFontInfo Type(const ANSICHAR* Face, float Size)
	{
		static TWeakObjectPtr<UFont> Roboto;
		if (!Roboto.IsValid())
		{
			Roboto = LoadObject<UFont>(nullptr, TEXT("/Engine/EngineFonts/Roboto.Roboto"));
		}
		return FSlateFontInfo(Roboto.Get(), FMath::Max(FMath::RoundToInt(Size), 6), FName(Face));
	}

	/** The quiet line low on the screen: a key, what it does, and a word about it. */
	void Prompt(UCanvas* Canvas, const FText& Key, const FText& What, const FText& About);
	/** Writes and says how wide it was. Align: 0 from the left, 0.5 about the middle, 1 to the right. */
	float Write(UCanvas* Canvas, const FVector2D& At, const FText& Text, const FSlateFontInfo& Font, const FLinearColor& Colour, float Align = 0.f, float Shadow = 0.f);
	FVector2D Measure(const FText& Text, const FSlateFontInfo& Font);

	inline void Box(UCanvas* Canvas, const FVector2D& At, const FVector2D& Size, const FLinearColor& Colour)
	{
		FCanvasTileItem T(At, Size, Colour);
		T.BlendMode = SE_BLEND_Translucent;
		Canvas->DrawItem(T);
	}

	inline void Line(UCanvas* Canvas, const FVector2D& A, const FVector2D& B, const FLinearColor& Colour, float Thickness)
	{
		FCanvasLineItem L(A, B);
		L.SetColor(Colour);
		L.LineThickness = Thickness;
		L.BlendMode = SE_BLEND_Translucent;
		Canvas->DrawItem(L);
	}

	/** A health strip: an inked frame, paper inside, red for what is left. At is its top left corner. */
	inline void Bar(UCanvas* Canvas, const FVector2D& At, const FVector2D& Size, float Fraction, float Alpha = 1.f)
	{
		const float Edge = FMath::Max(FMath::RoundToFloat(Size.Y * 0.16f), 1.f);
		Box(Canvas, At - FVector2D(Edge), Size + FVector2D(Edge * 2.f), Ink(0.9f * Alpha));
		Box(Canvas, At, Size, Paper(0.85f * Alpha));
		Box(Canvas, At, FVector2D(Size.X * FMath::Clamp(Fraction, 0.f, 1.f), Size.Y), Red(Alpha));
	}
}
