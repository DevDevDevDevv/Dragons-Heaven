// The sheet for arranging a home: on the left what is put by, shelf by shelf, with a picture and a count; the room itself fills the rest of
// the screen, and the mouse works in it. A house that is still for sale shows its papers instead. All of it is done by UDHFurnishSubsystem.

#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"

class SBox;
class SScrollBox;
class UDHFurnishSubsystem;

namespace DHUi
{
class SDHFurnish : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SDHFurnish) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UDHFurnishSubsystem>, Owner)
	SLATE_END_ARGS()

	void Construct(const FArguments& Args);
	virtual ~SDHFurnish() override;
	virtual void Tick(const FGeometry& Geo, const double Now, const float Delta) override;
	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& Geo, const FKeyEvent& Event) override;
	virtual FReply OnKeyUp(const FGeometry& Geo, const FKeyEvent& Event) override;
	virtual void OnFocusLost(const FFocusEvent& Event) override;
	virtual FReply OnAnalogValueChanged(const FGeometry& Geo, const FAnalogInputEvent& Event) override;
	virtual FReply OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& Event) override;
	virtual FReply OnMouseButtonUp(const FGeometry& Geo, const FPointerEvent& Event) override;
	virtual FReply OnMouseMove(const FGeometry& Geo, const FPointerEvent& Event) override;
	virtual FReply OnMouseWheel(const FGeometry& Geo, const FPointerEvent& Event) override;
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override;

private:
	static constexpr int32 Columns = 3;
	void Build();
	TSharedRef<SWidget> Papers();
	TSharedRef<SWidget> Tile(int32 Index);
	void Go(int32 ToShelf);
	/** Takes one from what is put by; when there is none it asks once whether one shall be ordered, and orders it when pressed again. */
	void Choose(int32 Index);
	void Leave();
	void Walk();
	bool OverSheet(const FGeometry& Geo, const FVector2D& Screen) const;
	void PointAt(const FGeometry& Geo, const FVector2D& Screen);
	FText Line() const;

	TWeakObjectPtr<UDHFurnishSubsystem> Owner;
	TArray<int32> Shelves;
	int32 Shelf = 0, Cursor = 0, Asked = -1;
	TArray<FName> Goods;
	TArray<TSharedPtr<SWidget>> Tiles;
	TSharedPtr<SBox> Whole, Page;
	TSharedPtr<SScrollBox> Scroll;
	FText Answer;
	double Told = -10.0;
	/** Which of the four ways are held: ahead, back, left, right. */
	bool Held[4] = {};
	FVector2D Stick = FVector2D::ZeroVector, Look = FVector2D::ZeroVector, Spot = FVector2D(0.6, 0.5);
	float Shown = 0.f;
	bool bDirty = false, bTurning = false, bPad = false;
	FDelegateHandle Handles[2];
};
}
