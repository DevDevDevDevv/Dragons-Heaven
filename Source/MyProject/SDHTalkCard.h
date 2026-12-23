// Somebody speaks: a balloon beside their head, as in a drawn story, with their name on a label. The words are written out letter by
// letter; once they stand there, the answers come up underneath, each with the number that picks it.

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
	/** What can be said or asked now: the kit's questions by number, and -1 for goodbye. */
	const TArray<TPair<int32, FText>>& GetChoices() const { return Topics; }
	/** Everything is written out and the answers are there to be picked. */
	bool IsWaiting() const { return !bLeaving && Since() > 0.f; }

	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual void Tick(const FGeometry& Geo, const double Now, const float Dt) override;
	virtual FReply OnKeyDown(const FGeometry& Geo, const FKeyEvent& Event) override;
	virtual FReply OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& Event) override;
	virtual FReply OnMouseButtonDoubleClick(const FGeometry& Geo, const FPointerEvent& Event) override { return OnMouseButtonDown(Geo, Event); }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Clip, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override;

private:
	TSharedRef<SWidget> Choice(int32 Index);
	void Pick(int32 Index);
	/** Writes the rest at once. True: there was something left to write. */
	bool Hurry();
	EActiveTimerReturnType Leave(double, float);
	FText Spoken() const;
	/** Seconds since the last letter was written; below 0 while it is still being written. */
	float Since() const;
	/** 0 to 1: how far an answer has come up. They follow each other. */
	float Up(int32 Index) const;

	TWeakObjectPtr<UDHCrowdSubsystem> Owner;
	int32 Person = -1, Cursor = -1;
	/** The balloon itself, where it hangs, and where its tail points, in units of a screen 900 high. */
	TSharedPtr<SWidget> Balloon;
	FVector2f Hang = FVector2f::ZeroVector, Mouth = FVector2f::ZeroVector;
	bool bPlaced = false;
	TArray<TPair<int32, FText>> Topics;
	TSharedPtr<class SVerticalBox> Answers;
	/** Puts up what can be said now. */
	void Offer();
	/** They say this: it is written out letter by letter. */
	void Write(const FText& Words, bool bLast);
	/** The mouth forms the letters as they appear. */
	void Lips();
	FString Line;
	/** When each letter appears, in seconds from the beginning of the line: a breath at a comma, a longer one at the end of a sentence. */
	TArray<float> When;
	double Began = 0, Opened = 0;
	float Wide = 170.f, High = 40.f;
	bool bLeaving = false;
};
