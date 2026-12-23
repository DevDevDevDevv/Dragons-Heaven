// The board in the hunters' guild: the papers that hang on it, and the one that is being read.

#pragma once

#include "CoreMinimal.h"
#include "DHMissions.h"
#include "Widgets/SCompoundWidget.h"

class SBox;

namespace DHUi
{
class SDHGuild : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SDHGuild) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UDHMissionSubsystem>, Owner)
	SLATE_END_ARGS()

	void Construct(const FArguments& Args);
	virtual void Tick(const FGeometry& Geo, const double Now, const float Delta) override;
	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& Geo, const FKeyEvent& Event) override;
	virtual FReply OnMouseButtonDown(const FGeometry&, const FPointerEvent&) override { return FReply::Handled(); }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override;

private:
	void Build();
	void BuildDetail();
	TSharedRef<SWidget> Card(int32 Index);
	void Choose(int32 Index);
	void Take();
	void GiveUp();
	void Close();

	TWeakObjectPtr<UDHMissionSubsystem> Owner;
	TArray<FDHOffer> Offers;
	TSharedPtr<SBox> Whole, Board, Detail;
	int32 Cursor = 0;
	float Shown = 0.f;
	/** Asked once whether she really wants to hand it back. */
	bool bSure = false;
};
}
