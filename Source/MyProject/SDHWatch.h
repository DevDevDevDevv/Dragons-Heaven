// The pages of the watch: belongings, machines, the works, how far she has come, skills, and sending for a machine.
// Every page is a list on the left and what is chosen from it on the right, so keyboard, pad and mouse all work the same way.

#pragma once

#include "CoreMinimal.h"
#include "DHBelongings.h"
#include "DHWatchSubsystem.h"
#include "SDHBoutique.h"
#include "Widgets/SCompoundWidget.h"

class SBox;
class SScrollBox;
class SVerticalBox;

namespace DHUi
{
class SDHWatch : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SDHWatch) : _Page(EDHWatchPage::Mech), _Delay(0.f) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UDHWatchSubsystem>, Owner)
		SLATE_ARGUMENT(EDHWatchPage, Page)
		/** Seconds until the sheet comes out: her arm has to rise first. */
		SLATE_ARGUMENT(float, Delay)
	SLATE_END_ARGS()

	void Construct(const FArguments& Args);
	virtual ~SDHWatch() override;
	virtual void Tick(const FGeometry& Geo, const double Now, const float Delta) override;
	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& Geo, const FKeyEvent& Event) override;
	virtual FReply OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& Event) override;
	virtual FReply OnMouseButtonUp(const FGeometry& Geo, const FPointerEvent& Event) override;
	virtual FReply OnMouseMove(const FGeometry& Geo, const FPointerEvent& Event) override;
	virtual FReply OnMouseWheel(const FGeometry& Geo, const FPointerEvent& Event) override;
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override;
	EDHWatchPage GetPage() const { return Page; }
	static FText PageName(EDHWatchPage P);

private:
	void Turn(EDHWatchPage To);
	void Choose(int32 Index);
	/** Builds the whole page again: something has changed that it shows. */
	void Build();
	void BuildDetail();
	void Say(const FText& Line) { Answer = Line; }

	TSharedRef<SWidget> Things();
	TSharedRef<SWidget> Mech();
	TSharedRef<SWidget> Works();
	TSharedRef<SWidget> Stats();
	TSharedRef<SWidget> Skills();
	TSharedRef<SWidget> Call();
	/** The inventory: its four shelves, and what lies on each. */
	void Take(EDHShelf To);
	TSharedRef<SWidget> Clothes();
	TSharedRef<SWidget> Outfits();
	TSharedRef<SWidget> SeatDetail(FName Seat);
	TSharedRef<SWidget> WeaponDetail(const FDHBelonging& Of);
	TSharedRef<SWidget> EquipmentDetail(const FDHBelonging& Of);
	TSharedRef<SWidget> ThingDetail(FName Id);
	/** Another garment for the place that is marked, and another colour of it: she has it on at once. */
	void Pick(int32 Index);
	void Colour(int32 To);
	void TryOn();
	/** While clothes are looked at the view stands before her and not over the watch. */
	void Mirror();
	bool AtClothes() const { return Page == EDHWatchPage::Things && Shelf == EDHShelf::Clothing; }
	/** The numbers of a machine, and beside them what they would be with another part. */
	TSharedRef<SWidget> Numbers(FName Of, TFunction<FName()> With);
	TSharedRef<SWidget> SlotDetail(FName Slot);
	TSharedRef<SWidget> ProjectDetail(FName Id);
	/** A part of a machine: what it does, and what can be done with it. */
	TSharedRef<SWidget> PartCard(FName Part, bool bWorks);
	/** One line of a list that can be chosen. */
	TSharedRef<SWidget> Row(int32 Index, TSharedRef<SWidget> What, float Height = 52.f);
	/** A button that also answers to a key: the first to Enter, the second to R. */
	TSharedRef<SWidget> Do(TAttribute<FText> Text, TFunction<void()> Click, TAttribute<bool> Enabled = true);
	FName Chosen() const { return Rows.IsValidIndex(Cursor) ? Rows[Cursor] : NAME_None; }
	void Swap(int32 Step);

	TWeakObjectPtr<UDHWatchSubsystem> Owner;
	EDHWatchPage Page = EDHWatchPage::Mech;
	TSharedPtr<SBox> Whole, Body, Detail;
	TArray<FName> Rows;
	struct FAct { TFunction<void()> Click; TAttribute<bool> Enabled; };
	TArray<FAct> Acts;
	int32 Cursor = 0;
	FName Machine = TEXT("Castellan");
	/** The part whose numbers are shown beside those of the one fitted. */
	FName Instead;
	FText Answer;
	EDHShelf Shelf = EDHShelf::Clothing;
	TArray<FDHBelonging> Lying;
	TArray<FName> Hanging;
	TSharedPtr<SScrollBox> Rail;
	int32 Picked = 0, Tint = 0, Outfit = 0;
	FDHTurnHer Turning;
	bool bDirty = false;
	float Wait = 0.f, Shown = 0.f, Hand = 0.f;
	FDelegateHandle Handles[4];
};
}
