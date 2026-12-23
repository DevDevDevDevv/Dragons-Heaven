// The sheet of the House of Cloth: what hangs in the shop by collection, what it costs, and her own things. Whatever is marked she has on
// at once, before the mirrors on the left of the screen; nothing is hers until it is paid for.

#pragma once

#include "CoreMinimal.h"
#include "DHBoutique.h"
#include "DHWardrobeData.h"
#include "Widgets/SCompoundWidget.h"

class SBox;
class SScrollBox;
class UDHWatchSubsystem;

namespace DHUi
{
/** The picture of a garment; until one has been drawn, a swatch of its cloth. A dot in the corner shows its colour. */
TSharedRef<SWidget> GarmentPicture(UDHWatchSubsystem* From, const FDHGarmentDef& Garment, int32 Tint, float Size);
/** The colours it is made in, to be picked. */
TSharedRef<SWidget> GarmentColours(const FDHGarmentDef& Garment, TFunction<int32()> Now, TFunction<void(int32)> Pick);
/** How near the view of herself comes for something worn there. */
float GarmentNear(const FDHGarmentDef& Garment);

/** Turning her with the mouse and coming nearer with its wheel, on the part of the screen the sheet leaves free. */
struct FDHTurnHer
{
	bool bHeld = false;
	static bool Over(const FGeometry& Geo, const FPointerEvent& Event);
	bool Down(const UObject* Context, const FGeometry& Geo, const FPointerEvent& Event);
	bool Move(const UObject* Context, const FPointerEvent& Event) const;
	bool Wheel(const UObject* Context, const FGeometry& Geo, const FPointerEvent& Event);
	float Near = 0.f;
};

class SDHBoutique : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SDHBoutique) : _Own(false) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UDHBoutiqueSubsystem>, Owner)
		/** Her own things first. */
		SLATE_ARGUMENT(bool, Own)
	SLATE_END_ARGS()

	void Construct(const FArguments& Args);
	virtual ~SDHBoutique() override;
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
	void Go(int32 ToRack);
	void Choose(int32 Index);
	void Colour(int32 To);
	/** Shows on her what is marked. */
	void Show();
	void Press(int32 Button);
	void Close();
	const FDHGarmentDef* Marked() const;

	TWeakObjectPtr<UDHBoutiqueSubsystem> Owner;
	/** None: everything for sale; Own: what she has; otherwise a collection. */
	TArray<FName> Racks;
	int32 Rack = 0;
	TArray<FName> Goods;
	TArray<TSharedPtr<SWidget>> Tiles;
	TSharedPtr<SBox> Whole, Heads, Board, Detail;
	TSharedPtr<SScrollBox> Scroll;
	int32 Cursor = 0, Tint = 0;
	FText Answer;
	TFunction<void()> Acts[2];
	FDHTurnHer Turning;
	float Shown = 0.f;
	bool bDirty = false;
	FDelegateHandle Handles[2];
};
}
