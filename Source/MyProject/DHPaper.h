// What the watch and the controls sheet are made of: the paper, the pen, the brass, and the few pieces of furniture they share.

#pragma once

#include "CoreMinimal.h"
#include "Styling/SlateTypes.h"
#include "Widgets/SWidget.h"

class FSlateWindowElementList;
struct FGeometry;

namespace DHSheet
{
	FLinearColor Hex(const TCHAR* H);
	// armour cream, pen ink, replacement-plate red, and the watch's own brass
	FLinearColor Paper();
	FLinearColor Light();
	FLinearColor Wash();
	FLinearColor Ink();
	FLinearColor Soft();
	FLinearColor Red();
	FLinearColor Brass();
	FLinearColor Green();

	const FSlateBrush* Flat();
	FSlateFontInfo Font(const ANSICHAR* Face, int32 Size);
	const FButtonStyle* Bare();

	/** A word to click, underlined in red while it is the chosen one. */
	TSharedRef<SWidget> Link(FText Text, TFunction<bool()> Active, TFunction<void()> Click, int32 Size = 16);
	/** A pressed plate with a word on it. Why: empty while it can be pressed, otherwise it is greyed and the reason stands beside it. */
	TSharedRef<SWidget> Plate(TAttribute<FText> Text, TFunction<void()> Click, TAttribute<bool> Enabled = true, FText Key = FText::GetEmpty());
	TSharedRef<SWidget> Words(TAttribute<FText> Text, int32 Size = 14, bool bBold = false, TAttribute<FSlateColor> Colour = FSlateColor(Ink()), bool bWrap = false);
	/** A measured line: how far something has got, and in a second tone how far it would get. */
	TSharedRef<SWidget> Gauge(TAttribute<float> Now, TAttribute<float> Then = TAttribute<float>(), float Height = 7.f);
	TSharedRef<SWidget> Rule();

	/** Paper cut by hand: At and Size in the widget's own space, K the size of one design pixel. */
	void Sheet(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2f& At, const FVector2f& Size, float K, float Seed);
	void Disc(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2f& Middle, float Radius, const FLinearColor& Rim, const FLinearColor& Centre);
	void Ring(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2f& Middle, float Radius, const FLinearColor& Colour, float Thick);
	/** A piece of a ring between two radii and two angles, in degrees from the right, clockwise. */
	void Wedge(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2f& Middle, float Inner, float Outer, float From, float To, const FLinearColor& Colour);
}
