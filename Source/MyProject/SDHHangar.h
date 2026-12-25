// The pages Mech and Upgrades of the watch. The machine itself stands in the middle, large and alive (see DHHangar.h); the sheets round it say
// what it is called, what it can do and what can be hung on it, in pictures first, then in lines and numbers, and in words last.
// Mech has two views: the machine as a whole with a chart of its marks, and the bench, where one slot is opened and its parts are laid out.

#pragma once

#include "CoreMinimal.h"
#include "DHWatchSubsystem.h"
#include "Widgets/SCompoundWidget.h"

class SBox;
class SScrollBox;
struct FDHEffect;
struct FDHMachineDef;
struct FDHPartDef;

namespace DHUi
{
class SDHHangar : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SDHHangar) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UDHWatchSubsystem>, Owner)
		/** Asks the watch for another page. */
		SLATE_ARGUMENT(TFunction<void(EDHWatchPage)>, Leaf)
	SLATE_END_ARGS()

	void Construct(const FArguments& Args);
	virtual void Tick(const FGeometry& Geo, const double Now, const float Delta) override;
	/** Mech or Works: which of the two it shows from now on. */
	void Open(EDHWatchPage To);
	/** Something it shows has changed. */
	void Refresh() { bDirty = true; }
	/** A machine to begin with, and a part of it on the bench. */
	void Go(FName InMachine, FName InPart = NAME_None);
	EDHWatchPage GetPage() const { return Page; }
	float GetScale() const { return Scale; }
	/** Takes the measure of the picture, and tells the hangar what the sheets leave free of it; also before it is seen. */
	void Fit(const FVector2f& Size);
	/** How far its sheets have come in, from 0 to 1. */
	void Come(float Share);
	/** True when the key was one of its own. */
	bool Key(const FKey& K);

private:
	/** What stands on the sheets now. */
	bool AtTree() const { return Page == EDHWatchPage::Works; }
	bool AtBench() const { return Page == EDHWatchPage::Mech && bBench; }
	void Build();
	void Tell();
	void Say(const FText& Line) { Answer = Line; }
	void Bench(FName InSlot, FName InPart = NAME_None);
	void Whole();
	void Swap(int32 Step);
	void Step(int32 By);
	void Lift(FName InPart);
	void Study(FName Id);
	/** From one project to the next one in a direction. */
	void Walk(int32 X, int32 Y);

	TSharedRef<SWidget> Head();
	TSharedRef<SWidget> Portrait();
	TSharedRef<SWidget> Worn();
	TSharedRef<SWidget> Machines();
	TSharedRef<SWidget> Shelf();
	TSharedRef<SWidget> PartSheet();
	TSharedRef<SWidget> Tree();
	TSharedRef<SWidget> ProjectSheet();
	/** Everything the machine can do in lines, and beside each what it would be with the part that is looked at. */
	TSharedRef<SWidget> Numbers(FName With, bool bOnlyMoved = false);
	TSharedRef<SWidget> Effects(const FDHPartDef& P, bool bLevel = false);
	TSharedRef<SWidget> Pieces(const FDHPartDef& P);
	bool Lacks(const FDHPartDef& P) const;
	TSharedRef<SWidget> Price(int32 Marks, const TMap<FName, int32>& Needs, float Seconds);
	TSharedRef<SWidget> Pips(FName Part, float Size);
	TSharedRef<SWidget> Do(const FText& Text, TFunction<void()> Click, bool bCan);
	TSharedRef<SWidget> Card(TFunction<bool()> Chosen, TFunction<void()> Click, TSharedRef<SWidget> What, FMargin Pad = FMargin(8), TFunction<FLinearColor()> Edge = nullptr);
	TArray<FName> Slots() const;
	TArray<FName> PartsOf(FName InSlot) const;

	TWeakObjectPtr<UDHWatchSubsystem> Owner;
	TFunction<void(EDHWatchPage)> Leaf;
	EDHWatchPage Page = EDHWatchPage::Mech;
	TSharedPtr<SBox> Left, Right, Foot, HeadBox, KeyBox;
	struct FAct { TFunction<void()> Click; bool bCan = false; };
	TArray<FAct> Acts;
	FName Machine = TEXT("Castellan"), Slot, Part, Project;
	FText Answer;
	float Scale = 1.f;
	bool bBench = false, bDirty = false;
};
}
