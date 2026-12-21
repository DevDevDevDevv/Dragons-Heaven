// The settings sheet: an inked paper panel on the left, the running world on the right.

#pragma once

#include "CoreMinimal.h"
#include "Widgets/DeclarativeSyntaxSupport.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SCompoundWidget.h"

class SVerticalBox;
class UDHGraphicsSubsystem;

/** Frames per second over the last half second. */
class SDHFrameCounter : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SDHFrameCounter) {}
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	virtual void Tick(const FGeometry& Geo, const double Now, const float Delta) override;

private:
	float Sum = 0.f;
	int32 Frames = 0;
	FText Label;
};

class SDHSettingsMenu : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SDHSettingsMenu) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UDHGraphicsSubsystem>, Owner)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& Geo, const FKeyEvent& Event) override;
	virtual FReply OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& Event) override;
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style,
		bool bEnabled) const override;

private:
	void ShowPage(int32 NewPage);
	void Step(int32 Index, int32 Direction);
	TSharedRef<SWidget> Row(int32 Index);
	TSharedRef<SWidget> Link(FText Text, TFunction<bool()> Active, TFunction<void()> Click);
	FText Hint() const;

	TWeakObjectPtr<UDHGraphicsSubsystem> Owner;
	TSharedPtr<SVerticalBox> Rows;
	TArray<int32> Shown;
	int32 Page = 0;
	int32 Cursor = 0;
};
