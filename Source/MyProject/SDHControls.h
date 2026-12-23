// The sheet of keys: every control of the game as it is set right now, by heading. Click one and press the key it should be.

#pragma once

#include "CoreMinimal.h"
#include "DHKeys.h"
#include "Widgets/SCompoundWidget.h"

class SScrollBox;
class UDHWatchSubsystem;

namespace DHUi
{
class SDHControls : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SDHControls) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UDHWatchSubsystem>, Owner)
	SLATE_END_ARGS()

	void Construct(const FArguments& Args);
	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& Geo, const FKeyEvent& Event) override;
	virtual FReply OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& Event) override;
	virtual FReply OnPreviewMouseButtonDown(const FGeometry& Geo, const FPointerEvent& Event) override;
	virtual FReply OnMouseWheel(const FGeometry& Geo, const FPointerEvent& Event) override;
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override;

private:
	void Show(int32 NewGroup);
	TSharedRef<SWidget> Row(EDHAct Act, int32 Line);
	TSharedRef<SWidget> Cell(EDHAct Act, int32 Which, int32 Line);
	void Listen(EDHAct Act, int32 Which);
	/** The key pressed while listening. True when it was meant for that. */
	bool Heard(const FKey& Key);

	TWeakObjectPtr<UDHWatchSubsystem> Owner;
	TSharedPtr<SScrollBox> Rows;
	TArray<EDHAct> Shown;
	int32 Group = 0, Cursor = 0, Column = 0;
	EDHAct Waiting = EDHAct::Num;
	int32 WaitingFor = 0;
	FText Line;
};
}
