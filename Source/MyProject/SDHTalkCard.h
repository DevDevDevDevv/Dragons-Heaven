// The talk card: somebody's name and trade, what they say, and what one can ask them. Paper and ink, at the foot of the screen.

#pragma once

#include "CoreMinimal.h"
#include "Widgets/DeclarativeSyntaxSupport.h"
#include "Widgets/SCompoundWidget.h"

class UDHCrowdSubsystem;
enum class EDHTalkTopic : uint8;

class SDHTalkCard : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SDHTalkCard) : _Person(-1) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UDHCrowdSubsystem>, Owner)
		SLATE_ARGUMENT(int32, Person)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	/** They speak about this; a farewell ends the talk after it has been read. */
	FText Show(EDHTalkTopic Topic);

	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& Geo, const FKeyEvent& Event) override;
	virtual FReply OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& Event) override;

private:
	TSharedRef<SWidget> Choice(int32 Index);
	void Pick(int32 Index);
	EActiveTimerReturnType Leave(double, float);
	/** The line appears as it is spoken. */
	FText Spoken() const;

	TWeakObjectPtr<UDHCrowdSubsystem> Owner;
	int32 Person = -1, Cursor = 0;
	TArray<TPair<EDHTalkTopic, FText>> Topics;
	FString Line;
	double Began = 0;
	bool bLeaving = false;
};
