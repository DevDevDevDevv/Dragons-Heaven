// The gunsmith's sheet: what is for sale by kind, and what the marked one does and costs. It keeps to the right of the screen; on the left
// lies the weapon itself (UDHGunsmithSubsystem::Show), to be turned with the mouse.

#pragma once

#include "CoreMinimal.h"
#include "DHGunsmith.h"
#include "DHWeaponData.h"
#include "Widgets/SCompoundWidget.h"

class SBox;
class SScrollBox;

namespace DHUi
{
class SDHGunsmith : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SDHGunsmith) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UDHGunsmithSubsystem>, Owner)
	SLATE_END_ARGS()

	void Construct(const FArguments& Args);
	virtual ~SDHGunsmith() override;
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
	void Choose(int32 Index, bool bHeard = true);
	void Press(int32 Button);
	void Close();
	const UDHWeaponData* Marked() const;

	TWeakObjectPtr<UDHGunsmithSubsystem> Owner;
	/** The kinds that have something for sale; Shelf -1 is all of them. */
	TArray<EDHArmKind> Kinds;
	int32 Shelf = -1, Cursor = 0;
	TArray<FName> Goods;
	TArray<TSharedPtr<SWidget>> Tiles;
	TSharedPtr<SBox> Whole, Board, Detail;
	TSharedPtr<SScrollBox> Scroll;
	FText Answer;
	TFunction<void()> Acts[2];
	float Shown = 0.f;
	bool bDirty = false, bHeld = false;
	FDelegateHandle Handle;
};
}
