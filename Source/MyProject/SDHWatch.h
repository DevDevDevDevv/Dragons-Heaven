// The pages of the watch: belongings, machines, the works, how far she has come, skills, and sending for a machine.
// Every page is a list on the left and what is chosen from it on the right, so keyboard, pad and mouse all work the same way.

#pragma once

#include "CoreMinimal.h"
#include "DHWatchSubsystem.h"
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
	TSharedRef<SWidget> ThingDetail(FName Id);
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
	bool bDirty = false;
	float Wait = 0.f, Shown = 0.f, Hand = 0.f;
	FDelegateHandle Handles[3];
};
}
