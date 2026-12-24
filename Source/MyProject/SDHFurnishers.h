// The sheet of the Joiner's House: every piece in a picture with its name and its price, and of the one that is marked what counts when a
// room is furnished: how large it is beside a person, how many sit or sleep on it, what it lights, what it is good for. The piece itself
// stands on the step to the left (DHShowroom.h). Also the drawing to scale, which the watch uses too.

#pragma once

#include "CoreMinimal.h"
#include "DHFurniture.h"
#include "Widgets/SCompoundWidget.h"

class SBox;
class SScrollBox;
class UDHShowroomSubsystem;

namespace DHUi
{
/** The piece as a box in ink beside somebody of her height, with its measures. */
TSharedRef<SWidget> FurnitureMeasure(const FDHFurnitureDef& Piece, FVector2D Size);
/** What it is good for, as short numbers with a word under each. */
TSharedRef<SWidget> FurnitureMarks(const FDHFurnitureDef& Piece);

class SDHFurnishers : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SDHFurnishers) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UDHShowroomSubsystem>, Owner)
	SLATE_END_ARGS()

	void Construct(const FArguments& Args);
	virtual ~SDHFurnishers() override;
	virtual void Tick(const FGeometry& Geo, const double Now, const float Delta) override;
	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& Geo, const FKeyEvent& Event) override;
	virtual FReply OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& Event) override;
	virtual FReply OnMouseButtonUp(const FGeometry& Geo, const FPointerEvent& Event) override;
	virtual FReply OnMouseMove(const FGeometry& Geo, const FPointerEvent& Event) override;
	virtual FReply OnMouseWheel(const FGeometry& Geo, const FPointerEvent& Event) override;
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override;

private:
	static constexpr int32 Columns = 4;
	void Build();
	void BuildDetail();
	TSharedRef<SWidget> Tile(int32 Index);
	void Go(int32 ToShelf);
	void Choose(int32 Index);
	void Press(int32 Button);
	void Close();

	TWeakObjectPtr<UDHShowroomSubsystem> Owner;
	/** -1 everything, Num what is hers, otherwise an EDHFurnishKind. */
	TArray<int32> Shelves;
	int32 Shelf = 0, Cursor = 0;
	TArray<FName> Goods;
	TArray<TSharedPtr<SWidget>> Tiles;
	TSharedPtr<SBox> Whole, Board, Detail;
	TSharedPtr<SScrollBox> Scroll;
	FText Answer;
	TFunction<void()> Acts[2];
	float Shown = 0.f, Near = 0.f;
	bool bDirty = false, bHeld = false;
	FDelegateHandle Handles[2];
};
}
