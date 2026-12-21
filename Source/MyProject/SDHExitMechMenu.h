// The exit card: a small inked paper card in the middle of the screen asking whether to leave the walker.

#pragma once

#include "CoreMinimal.h"
#include "Widgets/DeclarativeSyntaxSupport.h"
#include "Widgets/SCompoundWidget.h"

class UDHMechSubsystem;

class SDHExitMechMenu : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SDHExitMechMenu) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UDHMechSubsystem>, Owner)
		SLATE_ARGUMENT(FText, MechName)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& Geo, const FKeyEvent& Event) override;
	virtual FReply OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& Event) override;

private:
	TSharedRef<SWidget> Choice(int32 Index, FText Name, FText Hint);
	void Pick(int32 Index);

	TWeakObjectPtr<UDHMechSubsystem> Owner;
	int32 Cursor = 0;
};
