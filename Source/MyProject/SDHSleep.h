// The sheet beside the bed: a dial of day and night on which one picks when to get up.

#pragma once

#include "CoreMinimal.h"
#include "DHSleep.h"
#include "Widgets/SCompoundWidget.h"

class SBox;

namespace DHUi
{
class SDHSleep : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SDHSleep) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UDHSleepSubsystem>, Owner)
	SLATE_END_ARGS()

	void Construct(const FArguments& Args);
	virtual void Tick(const FGeometry& Geo, const double Now, const float Delta) override;
	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& Geo, const FKeyEvent& Event) override;
	virtual FReply OnMouseButtonDown(const FGeometry&, const FPointerEvent&) override { return FReply::Handled(); }
	virtual FReply OnMouseWheel(const FGeometry&, const FPointerEvent& Event) override;
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override;

private:
	static constexpr int32 Most = 12;
	void Step(int32 By);
	/** Until six forty-five, however many hours that is. */
	void Morning();
	void Sleep();
	void Close();

	TWeakObjectPtr<UDHSleepSubsystem> Owner;
	TSharedPtr<SBox> Whole;
	/** Hours to sleep, whole ones unless it is until the morning. */
	float Hours = 8.f;
	float Shown = 0.f;
};
}
