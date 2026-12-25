// The test card: a developer's lists on inked paper down the left of the screen, a page for combat, one for the main missions and one
// that hands out weapons and rounds. Not part of the game.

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
	enum { Combat, Missions, Arms, Pages };
	void Fill();
	void FillCombat();
	/** Every mission of missions.json that has a story, and the parts of it that have a name in stories.json. */
	void FillMissions();
	/** Whatever UDHArsenal knows: a weapon that comes into the game is here without a line being written. */
	void FillArms();
	/** The list again with the cursor where it is, for a page whose lines depend on one of them. */
	void Again();
	void Turn(int32 To);
	TSharedRef<SWidget> Head(int32 Which, const FText& Name);
	TSharedRef<SWidget> Row(int32 Index);
	void Step(int32 Index, int32 Direction);
	void Do(int32 Index);

	TWeakObjectPtr<UDHCombatTestSubsystem> Owner;
	TArray<FLine> Lines;
	/** The lines with a gap above them. */
	TSet<int32> Gaps;
	TSharedPtr<class SVerticalBox> List;
	FText Said;
	/** Kind: which sort of weapon is shown, -1 all of them. */
	int32 Page = Combat, Story = 0, Part = 0, Kind = -1;
	int32 Cursor = 0;
	int32 Type = 0, Count = 1, BlowToEnemy = 0, BlowToPlayer = 0, Mech = 0;
};
