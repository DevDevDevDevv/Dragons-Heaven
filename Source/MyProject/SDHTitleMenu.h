// The sheet of the main menu: paper on the right with the name in brush strokes, the city on the left where the colour runs out.

#pragma once

#include "CoreMinimal.h"
#include "Widgets/DeclarativeSyntaxSupport.h"
#include "Widgets/SCompoundWidget.h"

class UDHTitleSubsystem;

class SDHTitleMenu : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SDHTitleMenu) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UDHTitleSubsystem>, Owner)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	/** The prompt gives way to the list. False if it already had. */
	bool OpenList();

	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual void Tick(const FGeometry& Geo, const double Now, const float Delta) override;
	virtual FReply OnKeyDown(const FGeometry& Geo, const FKeyEvent& Event) override;
	virtual FReply OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& Event) override;
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style,
		bool bEnabled) const override;

private:
	TSharedRef<SWidget> Line(int32 Index, FText Name);
	void Pick(int32 Index);
	/** Strength of the writing on the paper. */
	float Words() const;

	TWeakObjectPtr<UDHTitleSubsystem> Owner;
	/** The first line there is: nothing can be continued before a game was begun. */
	int32 First = 0;
	int32 Cursor = 0;
	/** A new game over an old one was asked for once already. */
	bool bSure = false;
	/** 1: the paper covers the whole screen, 0: it rests on the right. */
	float Cover = 1.f;
	/** Of the whole sheet; it fades when the game begins. */
	float Strength = 1.f;
	/** 0 the prompt, 1 the list. */
	float List = 0.f;
	float Shown = 0.f;
	float Clock = 0.f;
	bool bList = false;
};
