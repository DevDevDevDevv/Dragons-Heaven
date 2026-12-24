// How the map of a place with several floors is drawn: a blueprint of one floor from above, or all floors over each other as a model that can be
// turned. Both are the same drawing seen by another eye, so one turns into the other. Rust red: something is left in there. Blue: done.
// Dashed: only its door has been seen. UDHMapSubsystem puts it on the screen, in the place of the desert's map.

#pragma once

#include "CoreMinimal.h"
#include "DHDeckMap.h"
#include "Widgets/DeclarativeSyntaxSupport.h"
#include "Widgets/SCompoundWidget.h"

class SDHDeckSheet;

/** The inside of the small map: the floor she is on, Side by Side, and below it a strip that says where she is. Returns the last layer used. */
MYPROJECT_API int32 DHPaintSmallDeck(const UDHDeckMap& Map, const FGeometry& Geo, FSlateWindowElementList& Out, int32 Layer, float Fade, float Side, float Foot, bool bLit);

/** The big sheet. */
class SDHDeckScreen : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SDHDeckScreen) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UDHDeckMap>, Map)
		/** Also called when she is no longer in there. */
		SLATE_EVENT(FSimpleDelegate, OnClose)
	SLATE_END_ARGS()
	void Construct(const FArguments& InArgs);
	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& Geo, const FKeyEvent& Event) override;
	virtual void Tick(const FGeometry& Geo, const double Time, const float Dt) override;

	/** For tests. View: 0 one floor, 1 the whole; Deck from 1, 0 for hers; Turn in degrees. */
	void Set(int32 View, int32 Deck, float Turn);

private:
	TWeakObjectPtr<UDHDeckMap> Map;
	FSimpleDelegate Close;
	TSharedPtr<SDHDeckSheet> Sheet;
	bool bClosing = false;
};
