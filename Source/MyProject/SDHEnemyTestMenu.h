// The combat test card: a developer's list on inked paper down the left of the screen. Not part of the game.

#pragma once

#include "CoreMinimal.h"
#include "Widgets/DeclarativeSyntaxSupport.h"
#include "Widgets/SCompoundWidget.h"

class UDHCombatTestSubsystem;

class SDHEnemyTestMenu : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SDHEnemyTestMenu) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UDHCombatTestSubsystem>, Owner)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& Geo, const FKeyEvent& Event) override;
	virtual FReply OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& Event) override;

private:
	/** One line: a value stepped left and right, or something done with Enter, or both. */
	struct FLine
	{
		FText Name;
		TFunction<FText()> Value;
		TFunction<void(int32)> Step;
		TFunction<void()> Do;
	};
	TSharedRef<SWidget> Row(int32 Index);
	void Step(int32 Index, int32 Direction);
	void Do(int32 Index);

	TWeakObjectPtr<UDHCombatTestSubsystem> Owner;
	TArray<FLine> Lines;
	int32 Cursor = 0;
	int32 Type = 0, Count = 1, BlowToEnemy = 0, BlowToPlayer = 0, Mech = 0;
};
