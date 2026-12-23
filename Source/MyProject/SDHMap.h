// The two maps on screen: a small one in the corner that follows the player, and the big sheet with the list of places beside it.
// Both draw the same two painted pictures and put marks on them.

#pragma once

#include "CoreMinimal.h"
#include "DHMapSubsystem.h"
#include "Widgets/DeclarativeSyntaxSupport.h"
#include "Widgets/SCompoundWidget.h"
#include "Widgets/SLeafWidget.h"

class SDHMapSheet;

/** The corner map. It covers the screen without being in the way, so that a click beside it gives the mouse back. */
class SDHMiniMap : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SDHMiniMap) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UDHMapSubsystem>, Owner)
	SLATE_END_ARGS()
	void Construct(const FArguments& InArgs);
	virtual FReply OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& Event) override;

private:
	TWeakObjectPtr<UDHMapSubsystem> Owner;
	TSharedPtr<SWidget> Round;
};

/** The big sheet. */
class SDHMapScreen : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SDHMapScreen) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UDHMapSubsystem>, Owner)
	SLATE_END_ARGS()
	void Construct(const FArguments& InArgs);
	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& Geo, const FKeyEvent& Event) override;
	bool PickByName(const FString& Name);

private:
	void Choose(int32 Place);
	void Step(int32 By);
	void Mark();
	TSharedRef<SWidget> Row(int32 Place);
	TSharedRef<SWidget> Press(const TAttribute<FText>& Label, TFunction<void()> Do, float Width);

	TWeakObjectPtr<UDHMapSubsystem> Owner;
	TSharedPtr<SDHMapSheet> Sheet;
	TSharedPtr<class SScrollBox> List;
	TMap<int32, TSharedPtr<SWidget>> Rows;
	TArray<int32> Order;
};
