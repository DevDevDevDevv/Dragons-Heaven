#include "SDHWatch.h"

#include "DHArmsComponent.h"
#include "DHAvocet.h"
#include "DHDeliverySubsystem.h"
#include "DHGunComponent.h"
#include "DHKeys.h"
#include "DHPaper.h"
#include "DHProgress.h"
#include "DHVitalsComponent.h"
#include "DHWardrobe.h"
#include "DHWeaponData.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Rendering/DrawElements.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SSpacer.h"
#include "Widgets/Layout/SUniformGridPanel.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SCanvas.h"
#include "Widgets/SLeafWidget.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "DHWatch"

namespace DHUi
{
using namespace DHSheet;		// kept in here, or it would spill into the files compiled together with this one

namespace DHWatchLook
{
	// laid out for this window, then scaled to the real one
	constexpr float WindowW = 1600.f, WindowH = 900.f;
	constexpr float SheetX = 470.f, SheetY = 34.f, SheetW = 1096.f, SheetH = 832.f;
	constexpr float DialR = 76.f;
	const FVector2f Dial(SheetX + 66.f, SheetY + 74.f);
	// the shelf that was open last time
	EDHShelf LastShelf = EDHShelf::Clothing;
}

FText SDHWatch::PageName(EDHWatchPage P)
{
	switch (P)
	{
	case EDHWatchPage::Things: return LOCTEXT("Things", "Inventory");
	case EDHWatchPage::Mech: return LOCTEXT("Mech", "Mech");
	case EDHWatchPage::Works: return LOCTEXT("Works", "Upgrades");
	case EDHWatchPage::Stats: return LOCTEXT("Stats", "Stats");
	case EDHWatchPage::Skills: return LOCTEXT("Skills", "Skills");
	default: return LOCTEXT("Call", "Requests");
	}
}

void SDHWatch::Construct(const FArguments& Args)
{
	using namespace DHWatchLook;
	Owner = Args._Owner;
	Page = Args._Page;
	Wait = Args._Delay;
	Shelf = LastShelf;
	const auto Mark = [this] { bDirty = true; };
	if (UDHPlayerProgress* P = UDHPlayerProgress::Get(Owner.Get()))
	{
		Handles[0] = P->OnChanged.AddLambda(Mark);
		Handles[1] = UDHMechProgress::Get(Owner.Get())->OnChanged.AddLambda(Mark);
		Handles[2] = UDHWorldProgress::Get(Owner.Get())->OnChanged.AddLambda(Mark);
		Handles[3] = UDHWardrobe::Get(Owner.Get())->OnChanged.AddLambda(Mark);
	}
	TSharedRef<SHorizontalBox> Tabs = SNew(SHorizontalBox);
	for (int32 I = 0; I < int32(EDHWatchPage::Num); ++I)
	{
		Tabs->AddSlot().AutoWidth().Padding(0, 0, 30, 0)
		[
			Link(PageName(EDHWatchPage(I)), [this, I] { return int32(Page) == I; }, [this, I] { Turn(EDHWatchPage(I)); }, 18)
		];
	}
	const UDHPlayerProgress* Me = UDHPlayerProgress::Get(Owner.Get());
	ChildSlot
	[
		SNew(SScaleBox).Stretch(EStretch::ScaleToFit).HAlign(HAlign_Right).VAlign(VAlign_Center)
		[
			SAssignNew(Whole, SBox).WidthOverride(WindowW).HeightOverride(WindowH).Padding(FMargin(SheetX, SheetY, WindowW - SheetX - SheetW, WindowH - SheetY - SheetH))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().Padding(172, 34, 46, 0)
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)[Tabs]
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(172, 10, 46, 0)
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
					[
						Words(TAttribute<FText>::CreateLambda([Me] { return Me ? FText::Format(LOCTEXT("Level", "Level {0}"), Me->Now().Level) : FText::GetEmpty(); }), 14, true)
					]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(14, 0, 26, 0)
					[
						SNew(SBox).WidthOverride(170)
						[
							Gauge(TAttribute<float>::CreateLambda([Me] { return Me ? float(Me->Now().Xp) / UDHPlayerProgress::Step(Me->Now().Level) : 0.f; }))
						]
					]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
					[
						Words(TAttribute<FText>::CreateLambda([Me] { return Me ? FText::Format(LOCTEXT("MarksN", "{0} marks"), Me->Now().Marks) : FText::GetEmpty(); }), 14, true, FSlateColor(Red()))
					]
				]
				+ SVerticalBox::Slot().FillHeight(1.f).Padding(46, 58, 46, 0)[SAssignNew(Body, SBox)]
				+ SVerticalBox::Slot().AutoHeight().Padding(46, 8, 46, 0)[Rule()]
				+ SVerticalBox::Slot().AutoHeight().Padding(46, 10, 46, 24)
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)
					[
						Words(TAttribute<FText>::CreateLambda([this] { return Answer; }), 15, true, FSlateColor(Red()))
					]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
					[
						Words(TAttribute<FText>::CreateLambda([this] { return FText::Format(AtClothes() ? LOCTEXT("KeysClothes", "Q  E  pages      1 - 4  shelves      Arrows, Enter      C  colour      Z  X  turn      {0}  closes") : Page == EDHWatchPage::Things ? LOCTEXT("KeysThings", "Q  E  pages      1 - 4  shelves      Arrows, Enter      {0}  closes") : LOCTEXT("Keys", "Q  E  pages      Arrows, Enter      {0}  closes"), FDHKeys::Label(EDHAct::Watch)); }), 13, false, FSlateColor(Soft()))
					]
				]
			]
		]
	];
	Whole->SetRenderOpacity(0.f);
	Build();
}

SDHWatch::~SDHWatch()
{
	if (UDHPlayerProgress* P = UDHPlayerProgress::Get(Owner.Get()))
	{
		P->OnChanged.Remove(Handles[0]);
		UDHMechProgress::Get(Owner.Get())->OnChanged.Remove(Handles[1]);
		UDHWorldProgress::Get(Owner.Get())->OnChanged.Remove(Handles[2]);
		UDHWardrobe::Get(Owner.Get())->OnChanged.Remove(Handles[3]);
	}
}

void SDHWatch::Tick(const FGeometry& Geo, const double Now, const float Delta)
{
	SCompoundWidget::Tick(Geo, Now, Delta);
	Wait -= Delta;
	Shown = FMath::FInterpConstantTo(Shown, Wait <= 0.f ? 1.f : 0.f, Delta, 5.f);
	Whole->SetRenderOpacity(FMath::Clamp(Shown * 2.f - 1.f, 0.f, 1.f));
	Hand = FMath::FInterpTo(Hand, float(Page), Delta, 9.f);
	Mirror();
	if (bDirty)
	{
		Build();
	}
}

void SDHWatch::Turn(EDHWatchPage To)
{
	Page = EDHWatchPage((int32(To) + int32(EDHWatchPage::Num)) % int32(EDHWatchPage::Num));
	Cursor = Picked = 0;
	UDHWardrobe::Get(Owner.Get())->EndTry();
	Instead = NAME_None;
	Answer = FText::GetEmpty();
	if (Owner.IsValid())
	{
		Owner->Sound(TEXT("SW_DH_PenTick"), 0.5f);
	}
	Build();
}

void SDHWatch::Choose(int32 Index)
{
	if (Rows.IsValidIndex(Index) && Index != Cursor)
	{
		Cursor = Index;
		Instead = NAME_None;
		Answer = FText::GetEmpty();
		if (AtClothes())
		{
			// another place on her: she stands there in what she wears
			Picked = 0;
			UDHWardrobe::Get(Owner.Get())->EndTry();
			const FDHSeat* S = FDHBelongings::Seat(Chosen());
			const FName Seat = S ? S->Id : NAME_None;
			Turning.Near = Seat == TEXT("Head") || Seat == TEXT("Face") || Seat == TEXT("Neck") ? 0.8f : Seat == TEXT("Feet") ? -0.7f : 0.f;
			if (UDHBoutiqueSubsystem* B = UDHBoutiqueSubsystem::Get(Owner.Get()))
			{
				B->Nearer(Turning.Near);
			}
		}
		BuildDetail();
	}
}

void SDHWatch::Build()
{
	bDirty = false;
	if (!Owner.IsValid() || !UDHPlayerProgress::Get(Owner.Get()))
	{
		return;
	}
	Rows.Reset();
	Acts.Reset();
	Detail = SNew(SBox);
	TSharedPtr<SWidget> W;
	switch (Page)
	{
	case EDHWatchPage::Things: W = Things(); break;
	case EDHWatchPage::Mech: W = Mech(); break;
	case EDHWatchPage::Works: W = Works(); break;
	case EDHWatchPage::Stats: W = Stats(); break;
	case EDHWatchPage::Skills: W = Skills(); break;
	default: W = Call(); break;
	}
	Cursor = FMath::Clamp(Cursor, 0, FMath::Max(Rows.Num() - 1, 0));
	Body->SetContent(W.ToSharedRef());
	BuildDetail();
}

void SDHWatch::BuildDetail()
{
	if (Page == EDHWatchPage::Call)
	{
		return;		// its buttons stand on the cards
	}
	Acts.Reset();
	const FName Id = Chosen();
	TSharedRef<SWidget> W = SNullWidget::NullWidget;
	if (!Id.IsNone())
	{
		W = AtClothes() ? SeatDetail(Id) : Page == EDHWatchPage::Things ? ThingDetail(Id) : Page == EDHWatchPage::Mech ? SlotDetail(Id) : Page == EDHWatchPage::Works ? ProjectDetail(Id) : SNullWidget::NullWidget;
	}
	Detail->SetContent(W);
}

// ---------------------------------------------------------------------------------------------- pieces
TSharedRef<SWidget> SDHWatch::Row(int32 Index, TSharedRef<SWidget> What, float Height)
{
	TSharedRef<SButton> B = SNew(SButton).ButtonStyle(Bare()).ContentPadding(0).IsFocusable(false).Cursor(EMouseCursor::Hand)
		.OnClicked_Lambda([this, Index] { Choose(Index); return FReply::Handled(); });
	TWeakPtr<SButton> Weak = B;
	B->SetContent(
		SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().AutoWidth()
		[
			SNew(SBox).WidthOverride(5)[SNew(SImage).Image(Flat()).ColorAndOpacity_Lambda([this, Index] { return FSlateColor(Cursor == Index ? Red() : FLinearColor::Transparent); })]
		]
		+ SHorizontalBox::Slot().FillWidth(1.f)
		[
			SNew(SBorder).BorderImage(Flat()).Padding(FMargin(10, 0, 10, 0)).VAlign(VAlign_Center)
			.BorderBackgroundColor_Lambda([this, Index, Weak] { return FSlateColor(Cursor == Index ? Wash() : Weak.IsValid() && Weak.Pin()->IsHovered() ? Wash().CopyWithNewOpacity(0.5f) : FLinearColor::Transparent); })
			[
				SNew(SBox).HeightOverride(Height).VAlign(VAlign_Center)[What]
			]
		]);
	return B;
}

TSharedRef<SWidget> SDHWatch::Do(TAttribute<FText> Text, TFunction<void()> Click, TAttribute<bool> Enabled)
{
	const int32 N = Acts.Num();
	Acts.Add({Click, Enabled});
	return Plate(Text, Click, Enabled, N == 0 ? LOCTEXT("Enter", "Enter") : N == 1 ? INVTEXT("R") : FText::GetEmpty());
}

static TSharedRef<SWidget> DHPicture(const FSlateBrush* B, float W, float H, FLinearColor Tint = FLinearColor::White)
{
	return SNew(SBox).WidthOverride(W).HeightOverride(H)[SNew(SScaleBox).Stretch(EStretch::ScaleToFit)[SNew(SImage).Image(B).ColorAndOpacity(Tint)]];
}

/** What a part changes, in words: "Boost speed +16 %". */
static FText DHEffectWords(const FDHEffect& E, const FDHMachineDef* M, bool& bGood)
{
	const FDHStatDef* S = M ? M->Stats.FindByPredicate([&E](const FDHStatDef& D) { return D.Stat == E.Stat; }) : nullptr;
	const FText Name = S ? S->Name : FText::FromString(FName::NameToDisplayString(E.Stat.Contains(TEXT(".")) ? E.Stat.RightChop(E.Stat.Find(TEXT(".")) + 1) : E.Stat, false));
	const float V = E.Mul != 0.f ? E.Mul : E.Add;
	bGood = (V > 0.f) != (S && S->bLess);
	FNumberFormattingOptions O;
	O.AlwaysSign = true;
	O.MaximumFractionalDigits = 0;
	return E.Mul != 0.f ? FText::Format(LOCTEXT("EffMul", "{0}  {1} %"), Name, FText::AsNumber(FMath::RoundToInt(E.Mul * 100.f), &O)) : FText::Format(LOCTEXT("EffAdd", "{0}  {1}"), Name, FText::AsNumber(FMath::RoundToInt(E.Add), &O));
}

static FText DHNeeds(int32 Marks, const TMap<FName, int32>& Needs, const UDHPlayerProgress* Me)
{
	TArray<FText> L;
	if (Marks > 0)
	{
		L.Add(FText::Format(LOCTEXT("MarksN", "{0} marks"), Marks));
	}
	for (const TPair<FName, int32>& N : Needs)
	{
		if (const FDHItemDef* D = FDHCatalogue::Get().Item(N.Key))
		{
			L.Add(FText::Format(LOCTEXT("NeedOf", "{0} {1} (you have {2})"), N.Value, D->Name, Me->Count(N.Key)));
		}
	}
	return FText::Join(INVTEXT(",  "), L);
}

// ---------------------------------------------------------------------------------------------- inventory
void SDHWatch::Take(EDHShelf To)
{
	if (To == Shelf)
	{
		return;
	}
	Shelf = DHWatchLook::LastShelf = To;
	Cursor = Picked = 0;
	Instead = NAME_None;
	Answer = FText::GetEmpty();
	UDHWardrobe::Get(Owner.Get())->EndTry();
	Owner->Sound(TEXT("SW_DH_PenTick"), 0.5f);
	Build();
}

void SDHWatch::Mirror()
{
	UDHBoutiqueSubsystem* B = UDHBoutiqueSubsystem::Get(Owner.Get());
	if (!B || AtClothes() == B->IsLooking())
	{
		return;
	}
	ADHAvocet* A = Owner->GetWorld()->GetFirstPlayerController() ? Cast<ADHAvocet>(Owner->GetWorld()->GetFirstPlayerController()->GetPawn()) : nullptr;
	if (!AtClothes())
	{
		B->EndLook();
	}
	else if (B->BeginLook())
	{
		B->Nearer(Turning.Near);
	}
	if (A)
	{
		A->bReadsWatch = !B->IsLooking();
	}
}

TSharedRef<SWidget> SDHWatch::Things()
{
	TSharedRef<SHorizontalBox> Shelves = SNew(SHorizontalBox);
	for (int32 I = 0; I < int32(EDHShelf::Num); ++I)
	{
		Shelves->AddSlot().AutoWidth().Padding(0, 0, 28, 0)
		[
			Link(FDHBelongings::ShelfName(EDHShelf(I)), [this, I] { return int32(Shelf) == I; }, [this, I] { Take(EDHShelf(I)); }, 16)
		];
	}
	TSharedPtr<SWidget> Left;
	if (AtClothes())
	{
		Left = Clothes();
	}
	else
	{
		Lying = FDHBelongings::Read(Owner.Get(), Shelf);
		TSharedRef<SScrollBox> List = SNew(SScrollBox).ScrollBarThickness(FVector2D(5, 5));
		FName Under;
		for (const FDHBelonging& B : Lying)
		{
			if (B.Group != Under)
			{
				List->AddSlot().Padding(4, Under.IsNone() ? 0 : 12, 0, 4)[Words(B.GroupName, 13, true, FSlateColor(Soft()))];
				Under = B.Group;
			}
			const FDHPartDef* P = Shelf == EDHShelf::Equipment ? FDHCatalogue::Get().Part(B.Id) : nullptr;
			const bool bMachine = Shelf == EDHShelf::Equipment && FDHCatalogue::Get().Machine(B.Id);
			const FSlateBrush* Icon = P || bMachine ? Owner->Picture(TEXT("T_DH_Cut_") + (P ? P->Machine : B.Id).ToString(), FVector2D(512, 512)) : Shelf == EDHShelf::Items && !FDHCatalogue::Get().Item(B.Id) ? Owner->Icon(TEXT("Orders")) : Owner->Icon(B.Id);
			const FText Right = Shelf == EDHShelf::Weapons ? (B.bInUse ? LOCTEXT("InHand", "in hand") : FText::GetEmpty())
				: P ? (B.bInUse ? LOCTEXT("On", "fitted") : LOCTEXT("Have", "in store"))
				: Shelf == EDHShelf::Items && FDHCatalogue::Get().Item(B.Id) ? FText::AsNumber(B.Count) : FText::GetEmpty();
			const FDHSlotDef* Slot = P ? FDHCatalogue::Get().Slot(P->Slot) : nullptr;
			TSharedRef<SVerticalBox> Name = SNew(SVerticalBox);
			if (Slot)
			{
				Name->AddSlot().AutoHeight()[Words(Slot->Name, 11, false, FSlateColor(Soft()))];
			}
			Name->AddSlot().AutoHeight()[Words(B.Name, P ? 15 : 16, true)];
			List->AddSlot()[Row(Rows.Add(B.Id),
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 14, 0)[DHPicture(Icon, 42, 42)]
				+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)[Name]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Words(Right, 14, B.bInUse, FSlateColor(B.bInUse ? Green() : Soft()))], 48)];
		}
		if (!Lying.Num())
		{
			List->AddSlot().Padding(4, 8)[Words(LOCTEXT("Bare2", "There is nothing on this shelf."), 15, false, FSlateColor(Soft()))];
		}
		Left = List;
	}
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 14)[Shelves]
		+ SVerticalBox::Slot().FillHeight(1.f)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth()[SNew(SBox).WidthOverride(AtClothes() ? 330 : 450)[Left.ToSharedRef()]]
			+ SHorizontalBox::Slot().FillWidth(1.f).Padding(AtClothes() ? 30 : 40, 0, 0, 0)[Detail.ToSharedRef()]
		];
}

// ---- clothes: the places on her at the left, what she has for the one that is marked at the right
TSharedRef<SWidget> SDHWatch::Clothes()
{
	const UDHWardrobe* Hers = UDHWardrobe::Get(Owner.Get());
	TSharedRef<SVerticalBox> List = SNew(SVerticalBox);
	for (const FDHSeat& S : FDHBelongings::Seats())
	{
		const FDHGarmentDef* On = FDHClothingBook::Get().Find(Hers->Worn(S.Slot, S.Place));
		List->AddSlot().AutoHeight()
		[
			Row(Rows.Add(S.Id),
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 12, 0)
				[
					SNew(SBorder).BorderImage(Flat()).BorderBackgroundColor(FSlateColor(On ? Ink().CopyWithNewOpacity(0.45f) : Soft().CopyWithNewOpacity(0.3f))).Padding(1.5f)
					[
						SNew(SBorder).BorderImage(Flat()).BorderBackgroundColor(FSlateColor(Light())).Padding(1)
						[
							On ? GarmentPicture(Owner.Get(), *On, Hers->TintOf(On->Id), 34) : StaticCastSharedRef<SWidget>(SNew(SBox).WidthOverride(34).HeightOverride(34))
						]
					]
				]
				+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot().AutoHeight()[Words(S.Name, 11, false, FSlateColor(Soft()))]
					+ SVerticalBox::Slot().AutoHeight()[Words(On ? On->Name : LOCTEXT("Nothing", "Nothing"), 14, true, FSlateColor(On ? Ink() : Soft()))]
				], 45)
		];
	}
	List->AddSlot().FillHeight(1.f)[SNullWidget::NullWidget];
	List->AddSlot().AutoHeight()[Outfits()];
	return List;
}

TSharedRef<SWidget> SDHWatch::Outfits()
{
	UDHWardrobe* Hers = UDHWardrobe::Get(Owner.Get());
	TSharedRef<SHorizontalBox> Line = SNew(SHorizontalBox);
	Line->AddSlot().FillWidth(1.f).VAlign(VAlign_Center)[Words(LOCTEXT("Outfits", "Outfits"), 13, true, FSlateColor(Soft()))];
	for (int32 I = 0; I < UDHWardrobe::OutfitCount; ++I)
	{
		const bool bHas = Hers->HasOutfit(I);
		Line->AddSlot().AutoWidth().Padding(5, 0, 0, 0)
		[
			SNew(SButton).ButtonStyle(Bare()).ContentPadding(0).IsFocusable(false).Cursor(EMouseCursor::Hand)
			.OnClicked_Lambda([this, I] { Outfit = I; bDirty = true; return FReply::Handled(); })
			[
				SNew(SBox).WidthOverride(36).HeightOverride(32)
				[
					SNew(SBorder).BorderImage(Flat()).Padding(2).BorderBackgroundColor(FSlateColor(Outfit == I ? Red() : Soft().CopyWithNewOpacity(0.35f)))
					[
						SNew(SBorder).BorderImage(Flat()).Padding(0).HAlign(HAlign_Center).VAlign(VAlign_Center).BorderBackgroundColor(FSlateColor(bHas ? Wash() : Light()))
						[
							Words(FText::AsNumber(I + 1), 14, bHas, FSlateColor(bHas ? Ink() : Soft()))
						]
					]
				]
			]
		];
	}
	const bool bHere = Hers->HasOutfit(Outfit);
	const auto Never = [] { return false; };
	TSharedRef<SHorizontalBox> Does = SNew(SHorizontalBox);
	if (bHere)
	{
		Does->AddSlot().AutoWidth().Padding(0, 0, 22, 0)[Link(LOCTEXT("OutfitOn", "Put it on"), Never, [this, Hers]
		{
			if (Hers->WearOutfit(Outfit))
			{
				Picked = 0;
				Owner->Sound(TEXT("SW_DH_PaperOpen"), 0.6f);
				Say(FText::Format(LOCTEXT("OutfitWorn", "Outfit {0} is on."), Outfit + 1));
			}
		}, 14)];
	}
	Does->AddSlot().AutoWidth()[Link(FText::Format(bHere ? LOCTEXT("OutfitOver", "Replace {0} with what you wear") : LOCTEXT("OutfitKeep", "Keep what you wear as {0}"), Outfit + 1), Never, [this, Hers]
	{
		Hers->EndTry();
		Hers->SaveOutfit(Outfit);
		Owner->Sound(TEXT("SW_DH_PenTick"), 0.6f);
		Say(FText::Format(LOCTEXT("OutfitKept", "Outfit {0} is written down."), Outfit + 1));
	}, 14)];
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight()[Rule()]
		+ SVerticalBox::Slot().AutoHeight().Padding(4, 10, 0, 6)[Line]
		+ SVerticalBox::Slot().AutoHeight().Padding(4, 0, 0, 0)[Does];
}

TSharedRef<SWidget> SDHWatch::SeatDetail(FName SeatId)
{
	UDHWardrobe* Hers = UDHWardrobe::Get(Owner.Get());
	const FDHSeat* S = FDHBelongings::Seat(SeatId);
	TSharedRef<SVerticalBox> V = SNew(SVerticalBox);
	if (!S)
	{
		return V;
	}
	const FName Was = Hanging.IsValidIndex(Picked) ? Hanging[Picked] : NAME_None;
	Hanging = FDHBelongings::For(Owner.Get(), SeatId);
	// putting something on brings it to the front of the rail: the mark goes with it
	if (Hanging.Contains(Was) && Picked > 0)
	{
		Picked = Hanging.IndexOfByKey(Was);
	}
	Picked = FMath::Clamp(Picked, 0, FMath::Max(Hanging.Num() - 1, 0));
	V->AddSlot().AutoHeight().Padding(0, 0, 0, 10)[Words(S->Name, 22, true)];
	if (!Hanging.Num())
	{
		V->AddSlot().AutoHeight()[Words(LOCTEXT("NoneOwned", "You have nothing for this. The House of Cloth stands on the south side of Lantern Bazaar."), 15, false, FSlateColor(Soft()), true)];
		return V;
	}
	constexpr int32 Across = 6;
	TSharedRef<SUniformGridPanel> Grid = SNew(SUniformGridPanel).SlotPadding(FMargin(0, 0, 8, 8));
	TSharedPtr<SWidget> Mark;
	for (int32 I = 0; I < Hanging.Num(); ++I)
	{
		const FDHGarmentDef* G = FDHClothingBook::Get().Find(Hanging[I]);
		TSharedRef<SWidget> Tile = SNew(SButton).ButtonStyle(Bare()).ContentPadding(0).IsFocusable(false).Cursor(EMouseCursor::Hand)
			.OnClicked_Lambda([this, I] { Pick(I); return FReply::Handled(); })
			[
				SNew(SBorder).BorderImage(Flat()).Padding(2.5f).BorderBackgroundColor(FSlateColor(I == Picked ? Red() : Ink().CopyWithNewOpacity(0.28f)))
				[
					SNew(SBorder).BorderImage(Flat()).Padding(FMargin(4, 4, 4, 2)).BorderBackgroundColor(FSlateColor(I == Picked ? Wash() : Light()))
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().AutoHeight()[GarmentPicture(Owner.Get(), *G, Hers->TintOf(G->Id), 82)]
						+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[Words(Hers->IsWorn(G->Id) ? LOCTEXT("Worn", "worn") : INVTEXT(" "), 11, true, FSlateColor(Green()))]
					]
				]
			];
		Mark = I == Picked ? Tile.ToSharedPtr() : Mark;
		Grid->AddSlot(I % Across, I / Across)[Tile];
	}
	SAssignNew(Rail, SScrollBox).ScrollBarThickness(FVector2D(5, 5)) + SScrollBox::Slot()[Grid];
	V->AddSlot().AutoHeight().MaxHeight(228.f)[Rail.ToSharedRef()];
	if (Picked >= Across * 2)
	{
		Rail->ScrollDescendantIntoView(Mark, false);
	}
	const FName Id = Hanging[Picked];
	const FDHGarmentDef* G = FDHClothingBook::Get().Find(Id);
	const FDHGarmentDef* On = FDHClothingBook::Get().Find(Hers->Worn(S->Slot, S->Place));
	const bool bOn = On == G;
	if (Hers->Tried() != Id)
	{
		Tint = Hers->TintOf(Id);
	}
	const FDHCollectionDef* C = FDHClothingBook::Get().Collection(G->Collection);
	TSharedRef<SVerticalBox> About = SNew(SVerticalBox);
	About->AddSlot().AutoHeight()[Words(C ? C->Name : FText::GetEmpty(), 13, false, FSlateColor(Soft()))];
	About->AddSlot().AutoHeight().Padding(0, 0, 0, 6)[Words(G->Name, 22, true, FSlateColor(Ink()), true)];
	About->AddSlot().AutoHeight()[Words(G->Text, 14, false, FSlateColor(Ink()), true)];
	if (G->Tints.Num() > 1)
	{
		About->AddSlot().AutoHeight().Padding(0, 14, 0, 0)[GarmentColours(*G, [this] { return Tint; }, [this](int32 I) { Colour(I); })];
	}
	TSharedRef<SHorizontalBox> Buttons = SNew(SHorizontalBox);
	FText Why;
	if (!bOn || Hers->TintOf(Id) != Tint)
	{
		Why = bOn ? FText::GetEmpty() : Hers->WhyNotWear(Id);
		Buttons->AddSlot().AutoWidth().Padding(0, 0, 10, 0)[Do(bOn ? LOCTEXT("Dye", "Wear it in this colour") : LOCTEXT("Wear", "Wear it"), [this, Hers, Id, Name = G->Name]
		{
			if (Hers->Wear(Id, Tint))
			{
				Owner->Sound(TEXT("SW_DH_PaperOpen"), 0.6f);
				Say(FText::Format(LOCTEXT("NowOn", "{0} is on."), Name));
			}
		}, Why.IsEmpty())];
	}
	else
	{
		Why = Hers->WhyNotTakeOff(Id);
		Buttons->AddSlot().AutoWidth()[Do(LOCTEXT("Off", "Take it off"), [this, Hers, Id]
		{
			if (Hers->TakeOff(Id))
			{
				Owner->Sound(TEXT("SW_DH_PaperClose"), 0.6f);
			}
		}, Why.IsEmpty())];
	}
	About->AddSlot().AutoHeight().Padding(0, 18, 0, 0)[Buttons];
	if (!Why.IsEmpty())
	{
		About->AddSlot().AutoHeight().Padding(0, 6, 0, 0)[Words(Why, 13, true, FSlateColor(Red()), true)];
	}
	if (On && !bOn)
	{
		// beside what she has on in the same place
		About->AddSlot().AutoHeight().Padding(0, 18, 0, 0)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth()[GarmentPicture(Owner.Get(), *On, Hers->TintOf(On->Id), 48)]
			+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center).Padding(10, 0, 0, 0)[Words(FText::Format(LOCTEXT("Instead", "You wear: {0}"), On->Name), 13, false, FSlateColor(Soft()), true)]
		];
	}
	V->AddSlot().AutoHeight().Padding(0, 6, 0, 14)[Rule()];
	V->AddSlot().FillHeight(1.f)
	[
		SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().AutoWidth().Padding(0, 0, 24, 0)[GarmentPicture(Owner.Get(), *G, Tint, 200)]
		+ SHorizontalBox::Slot().FillWidth(1.f)[About]
	];
	return V;
}

void SDHWatch::Pick(int32 Index)
{
	if (Hanging.IsValidIndex(Index) && Index != Picked)
	{
		Picked = Index;
		Answer = FText::GetEmpty();
		Tint = UDHWardrobe::Get(Owner.Get())->TintOf(Hanging[Index]);
		Owner->Sound(TEXT("SW_DH_PenTick"), 0.5f);
		TryOn();
		BuildDetail();
	}
}

void SDHWatch::Colour(int32 To)
{
	const FDHGarmentDef* G = Hanging.IsValidIndex(Picked) ? FDHClothingBook::Get().Find(Hanging[Picked]) : nullptr;
	if (G && G->Tints.Num() > 1)
	{
		Tint = (To + G->Tints.Num()) % G->Tints.Num();
		Owner->Sound(TEXT("SW_DH_PenTick"), 0.4f);
		TryOn();
		BuildDetail();
	}
}

void SDHWatch::TryOn()
{
	UDHWardrobe* Hers = UDHWardrobe::Get(Owner.Get());
	const FName Id = Hanging.IsValidIndex(Picked) ? Hanging[Picked] : NAME_None;
	if (Id.IsNone() || (Hers->IsWorn(Id) && Hers->TintOf(Id) == Tint))
	{
		Hers->EndTry();
	}
	else
	{
		Hers->Try(Id, Tint);
	}
}

// ---- the other three shelves
TSharedRef<SWidget> SDHWatch::WeaponDetail(const FDHBelonging& Of)
{
	TSharedRef<SVerticalBox> V = SNew(SVerticalBox);
	ADHAvocet* A = FDHBelongings::Her(Owner.Get());
	if (!A)
	{
		return V;
	}
	const TWeakObjectPtr<ADHAvocet> Weak(A);
	const bool bDragon = Of.Slot == INDEX_NONE;
	const UDHWeaponData* D = A->Arms->Carried.IsValidIndex(Of.Slot) ? A->Arms->Carried[Of.Slot].Get() : nullptr;
	if (!D && !bDragon)
	{
		return V;
	}
	V->AddSlot().AutoHeight().HAlign(HAlign_Center)[DHPicture(Owner->Icon(Of.Id), 400, 190)];
	V->AddSlot().AutoHeight().Padding(0, 10, 0, 8)[Words(Of.Name, 26, true)];
	if (D && D->bGun)
	{
		// beside the gun in her hand; when this is that one, or none is, beside the next she carries
		const UDHWeaponData* Other = A->Arms->GetWeapon();
		if (!Other || !Other->bGun || Other == D)
		{
			Other = nullptr;
			for (const TObjectPtr<UDHWeaponData>& W : A->Arms->Carried)
			{
				if (W && W->bGun && W != D)
				{
					Other = W;
					break;
				}
			}
		}
		if (Other)
		{
			V->AddSlot().AutoHeight().Padding(0, 0, 0, 6)[Words(FText::Format(LOCTEXT("Beside", "Compared with: {0}"), Other->DisplayName), 13, false, FSlateColor(Soft()))];
		}
		const auto Line = [&](FText Name, TFunction<float(const UDHWeaponData&)> Value, FText Unit)
		{
			float Most = 0.f;
			for (const TObjectPtr<UDHWeaponData>& W : A->Arms->Carried)
			{
				Most = W && W->bGun ? FMath::Max(Most, Value(*W)) : Most;
			}
			const float Mine = Value(*D), Theirs = Other ? Value(*Other) : Mine;
			const int32 N = FMath::RoundToInt(Mine), M = FMath::RoundToInt(Theirs);
			FNumberFormattingOptions O;
			O.AlwaysSign = true;
			V->AddSlot().AutoHeight().Padding(0, 4)
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().FillWidth(1.f)[Words(Name, 14, false, FSlateColor(Soft()))]
					+ SHorizontalBox::Slot().AutoWidth().Padding(0, 0, 12, 0)[Words(N == M ? FText::GetEmpty() : FText::AsNumber(N - M, &O), 14, true, FSlateColor(N > M ? Green() : Red()))]
					+ SHorizontalBox::Slot().AutoWidth()[Words(Unit.IsEmpty() ? FText::AsNumber(N) : FText::Format(INVTEXT("{0} {1}"), N, Unit), 14, true)]
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 3, 0, 0)[Gauge(Mine / FMath::Max(Most, 1.f), {}, 6.f)]
			];
		};
		Line(LOCTEXT("GDamage", "Damage, each shot"), [](const UDHWeaponData& W) { return W.Damage * FMath::Max(W.Pellets, 1); }, FText::GetEmpty());
		Line(LOCTEXT("GHolds", "Shots it holds"), [](const UDHWeaponData& W) { return float(W.Capacity); }, FText::GetEmpty());
		Line(LOCTEXT("GReach", "Range"), [](const UDHWeaponData& W) { return W.Range / 100.f; }, INVTEXT("m"));
		Line(LOCTEXT("GSpeed", "Speed of the shot"), [](const UDHWeaponData& W) { return W.ShotSpeed / 100.f; }, INVTEXT("m/s"));
		int32 Loaded = 0, Spare = 0;
		if (A->Gun->Count(Of.Slot, Loaded, Spare))
		{
			V->AddSlot().AutoHeight().Padding(0, 10, 0, 0)[Words(FText::Format(LOCTEXT("Ammo", "Loaded with {0}, {1} more in the pouch."), Loaded, Spare), 15, true)];
		}
	}
	else
	{
		V->AddSlot().AutoHeight().Padding(0, 3)[Words(bDragon ? Of.Text : LOCTEXT("Blade", "For close work: light and heavy blows, and a guard that turns a blade aside."), 15, false, FSlateColor(Ink()), true)];
	}
	const bool bOut = Of.bInUse;
	V->AddSlot().AutoHeight().HAlign(HAlign_Left).Padding(0, 20, 0, 0)
	[
		Do(bOut ? LOCTEXT("PutAway", "Put it away") : LOCTEXT("Draw", "Take it in hand"), [this, Weak, Slot = Of.Slot, bOut, bDragon]
		{
			if (ADHAvocet* Her = Weak.Get())
			{
				const int32 To = bOut ? -1 : Slot;
				const bool bTake = !bOut, bFire = bDragon;		// closing takes the button away, and all it knows
				Owner->CloseWatch();
				if (bFire)
				{
					Her->TakeDragon(bTake);
					return;
				}
				if (Her->GetDragon())
				{
					Her->TakeDragon(false);
				}
				Her->Arms->Draw(To);
			}
		}, !A->IsHidden())
	];
	if (A->IsHidden())
	{
		V->AddSlot().AutoHeight().Padding(0, 6, 0, 0)[Words(LOCTEXT("Inside", "Not while you sit in a machine."), 13, true, FSlateColor(Red()))];
	}
	return V;
}

TSharedRef<SWidget> SDHWatch::EquipmentDetail(const FDHBelonging& Of)
{
	const FDHCatalogue& C = FDHCatalogue::Get();
	if (const FDHPartDef* P = C.Part(Of.Id))
	{
		const FName Id = Of.Id, On = Of.bInUse ? NAME_None : Id;
		TSharedRef<SScrollBox> List = SNew(SScrollBox).ScrollBarThickness(FVector2D(5, 5));
		List->AddSlot().Padding(0, 0, 8, 14)[PartCard(Id, true)];
		List->AddSlot().Padding(0, 0, 8, 4)[Words(On.IsNone() ? LOCTEXT("AsFitted", "The machine as it is") : LOCTEXT("IfFitted", "The machine with this fitted instead"), 13, true, FSlateColor(Soft()))];
		List->AddSlot().Padding(0, 0, 8, 0)[Numbers(P->Machine, [On] { return On; })];
		return List;
	}
	TSharedRef<SVerticalBox> V = SNew(SVerticalBox);
	const FDHMachineDef* M = C.Machine(Of.Id);
	V->AddSlot().AutoHeight().HAlign(HAlign_Center)[DHPicture(M ? Owner->Picture(TEXT("T_DH_Cut_") + Of.Id.ToString(), FVector2D(512, 512)) : Owner->Icon(Of.Id), 300, 230)];
	V->AddSlot().AutoHeight().Padding(0, 12, 0, 8)[Words(Of.Name, 26, true)];
	V->AddSlot().AutoHeight()[Words(Of.Text, 15, false, FSlateColor(Ink()), true)];
	if (M)
	{
		UDHDeliverySubsystem* Men = UDHDeliverySubsystem::Get(Owner.Get());
		const FName Id = Of.Id;
		V->AddSlot().AutoHeight().Padding(0, 10, 0, 0)[Words(TAttribute<FText>::CreateLambda([Men, Id] { return Men ? Men->Describe(Id) : FText::GetEmpty(); }), 14, true, FSlateColor(Green()), true)];
		V->AddSlot().AutoHeight().HAlign(HAlign_Left).Padding(0, 20, 0, 0)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().Padding(0, 0, 10, 0)[Do(LOCTEXT("Look", "Look at its parts"), [this, Id] { Machine = Id; Turn(EDHWatchPage::Mech); })]
			+ SHorizontalBox::Slot().AutoWidth()[Do(LOCTEXT("SendPage", "Send for it"), [this] { Turn(EDHWatchPage::Call); })]
		];
	}
	return V;
}

TSharedRef<SWidget> SDHWatch::ThingDetail(FName Id)
{
	UDHPlayerProgress* Me = UDHPlayerProgress::Get(Owner.Get());
	TSharedRef<SVerticalBox> V = SNew(SVerticalBox);
	if (!Lying.IsValidIndex(Cursor) || Lying[Cursor].Id != Id)
	{
		return V;
	}
	const FDHBelonging B = Lying[Cursor];
	if (Shelf != EDHShelf::Items)
	{
		return Shelf == EDHShelf::Weapons ? WeaponDetail(B) : EquipmentDetail(B);
	}
	const FDHItemDef* D = FDHCatalogue::Get().Item(Id);
	V->AddSlot().AutoHeight().HAlign(HAlign_Center)[DHPicture(Owner->Icon(D ? Id : FName(TEXT("Orders"))), 230, 230)];
	V->AddSlot().AutoHeight().Padding(0, 14, 0, 12)[Words(B.Name, 26, true, FSlateColor(Ink()), true)];
	V->AddSlot().AutoHeight()[Words(B.Text, 16, false, FSlateColor(Ink()), true)];
	if (!D)
	{
		V->AddSlot().AutoHeight().Padding(0, 14, 0, 0)[Words(LOCTEXT("PaperOf", "The guild's paper for the work you have taken on."), 14, false, FSlateColor(Soft()), true)];
		return V;
	}
	V->AddSlot().AutoHeight().Padding(0, 14, 0, 0)[Words(FText::Format(LOCTEXT("Carried", "You carry {0}. Worth {1} marks each."), Me->Count(Id), D->Value), 14, false, FSlateColor(Soft()))];
	if (D->Heal > 0.f || D->bRefill)
	{
		V->AddSlot().AutoHeight().HAlign(HAlign_Left).Padding(0, 24, 0, 0)
		[
			Do(LOCTEXT("Use", "Use one"), [this, Me, Id, D]
			{
				const FText Why = Me->Use(Id);
				Say(Why.IsEmpty() ? FText::Format(LOCTEXT("Used", "{0} used."), D->Name) : Why);
				if (Why.IsEmpty())
				{
					Owner->Sound(D->bRefill ? TEXT("SW_DH_PenTick") : TEXT("SW_DH_PaperOpen"), 0.6f);
				}
			})
		];
	}
	return V;
}

// ---------------------------------------------------------------------------------------------- the mech
void SDHWatch::Swap(int32 Step)
{
	const TArray<FDHMachineRecord>& All = UDHMechProgress::Get(Owner.Get())->Now().Machines;
	const int32 At = All.IndexOfByPredicate([this](const FDHMachineRecord& M) { return M.Id == Machine; });
	if (All.Num() > 1)
	{
		Machine = All[(At + Step + All.Num()) % All.Num()].Id;
		Cursor = 0;
		Instead = NAME_None;
		bDirty = true;
	}
}

TSharedRef<SWidget> SDHWatch::Numbers(FName Of, TFunction<FName()> With)
{
	const UDHMechProgress* Mine = UDHMechProgress::Get(Owner.Get());
	const FDHMachineDef* D = FDHCatalogue::Get().Machine(Of);
	TSharedRef<SVerticalBox> List = SNew(SVerticalBox);
	for (const FDHStatDef& S : D->Stats)
	{
		const float Now = Mine->Stat(Of, S.Stat) * S.Scale;
		const auto Then = [this, S, Now, Of, With] { const FName Part = With(); return Part.IsNone() ? Now : UDHMechProgress::Get(Owner.Get())->Stat(Of, S.Stat, Part) * S.Scale; };
		List->AddSlot().AutoHeight().Padding(0, 3)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().FillWidth(1.f)[Words(S.Name, 12, false, FSlateColor(Soft()))]
				+ SHorizontalBox::Slot().AutoWidth()[Words(TAttribute<FText>::CreateLambda([Then, S]
				{
					FNumberFormattingOptions O;
					const float V = Then();
					O.MaximumFractionalDigits = V < 10.f ? 1 : 0;
					return S.Unit.IsEmpty() ? FText::AsNumber(V, &O) : FText::Format(INVTEXT("{0} {1}"), FText::AsNumber(V, &O), S.Unit);
				}), 12, true)]
			]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 3, 0, 0)
			[
				Gauge(Now / FMath::Max(S.Most, 1.f), TAttribute<float>::CreateLambda([Then, S] { return Then() / FMath::Max(S.Most, 1.f); }), 6.f)
			]
		];
	}
	return List;
}

TSharedRef<SWidget> SDHWatch::Mech()
{
	const UDHMechProgress* Mine = UDHMechProgress::Get(Owner.Get());
	const FDHCatalogue& C = FDHCatalogue::Get();
	const FDHMachineDef* D = C.Machine(Machine);
	if (!D || !Mine->Owns(Machine))
	{
		return SNew(SSpacer);
	}
	const auto Arrow = [this](const TCHAR* Glyph, int32 Step)
	{
		return SNew(SButton).ButtonStyle(Bare()).ContentPadding(FMargin(8, 0)).IsFocusable(false).Cursor(EMouseCursor::Hand).OnClicked_Lambda([this, Step] { Swap(Step); return FReply::Handled(); })
			[Words(FText::FromString(Glyph), 24, true)];
	};
	TSharedRef<SVerticalBox> Slots = SNew(SVerticalBox);
	for (const FDHSlotDef& S : C.Slots)
	{
		if (!C.Parts.ContainsByPredicate([&](const FDHPartDef& P) { return P.Slot == S.Id && P.Machine == Machine; }))
		{
			continue;
		}
		const FDHPartDef* P = C.Part(Mine->Fitted(Machine, S.Id));
		const bool bOpen = Mine->SlotOpen(S);
		const int32 Level = P ? Mine->LevelOf(P->Id) : 0;
		Slots->AddSlot().AutoHeight()
		[
			Row(Rows.Add(S.Id), SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()[Words(S.Name, 12, false, FSlateColor(Soft()))]
				+ SVerticalBox::Slot().AutoHeight()
				[
					Words(!bOpen ? LOCTEXT("Shut", "Not mounted") : !P ? LOCTEXT("Empty", "Empty") : Level ? FText::Format(LOCTEXT("PartLevel", "{0}  +{1}"), P->Name, Level) : P->Name, 15, true, FSlateColor(bOpen && P ? Ink() : Soft()))
				], 50)
		];
	}
	if (!Rows.Num())
	{
		Slots->AddSlot().AutoHeight().Padding(4, 8)[Words(LOCTEXT("NoSlots", "The crew keeps this one as it is. There are no parts for it yet."), 15, false, FSlateColor(Soft()), true)];
	}
	const bool bMore = Mine->Now().Machines.Num() > 1;
	return SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().AutoWidth()
		[
			SNew(SBox).WidthOverride(330)
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().AutoWidth()[bMore ? StaticCastSharedRef<SWidget>(Arrow(TEXT("\x2039"), -1)) : SNullWidget::NullWidget]
					+ SHorizontalBox::Slot().FillWidth(1.f).HAlign(HAlign_Center).VAlign(VAlign_Center)[Words(D->Name, 20, true)]
					+ SHorizontalBox::Slot().AutoWidth()[bMore ? StaticCastSharedRef<SWidget>(Arrow(TEXT("\x203A"), 1)) : SNullWidget::NullWidget]
				]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[DHPicture(Owner->Picture(TEXT("T_DH_Cut_") + Machine.ToString(), FVector2D(512, 512)), 330, 236)]
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 6, 0, 0)[Numbers(Machine, [this] { return Instead; })]
			]
		]
		+ SHorizontalBox::Slot().AutoWidth().Padding(28, 0, 0, 0)[SNew(SBox).WidthOverride(270)[Slots]]
		+ SHorizontalBox::Slot().FillWidth(1.f).Padding(28, 0, 0, 0)[Detail.ToSharedRef()];
}

TSharedRef<SWidget> SDHWatch::PartCard(FName Id, bool bWorks)
{
	const FDHCatalogue& C = FDHCatalogue::Get();
	const FDHPartDef* P = C.Part(Id);
	UDHMechProgress* Mine = UDHMechProgress::Get(Owner.Get());
	const UDHPlayerProgress* Me = UDHPlayerProgress::Get(Owner.Get());
	const FDHMachineDef* M = C.Machine(P->Machine);
	const bool bHave = Mine->HasPart(Id), bOn = bHave && Mine->Fitted(P->Machine, P->Slot) == Id;
	const int32 Level = Mine->LevelOf(Id), Most = P->Level.IsEmpty() ? 0 : C.LevelUp.Most;
	TSharedRef<SVerticalBox> V = SNew(SVerticalBox);
	V->AddSlot().AutoHeight()
	[
		SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().FillWidth(1.f)[Words(P->Name, 18, true, FSlateColor(Ink()), true)]
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Words(bOn ? LOCTEXT("On", "fitted") : bHave ? LOCTEXT("Have", "in store") : FText::GetEmpty(), 13, true, FSlateColor(bOn ? Green() : Soft()))]
	];
	V->AddSlot().AutoHeight().Padding(0, 4, 0, 4)[Words(P->Text, 13, false, FSlateColor(Ink()), true)];
	for (const FDHEffect& E : P->Effects)
	{
		bool bGood;
		const FText T = DHEffectWords(E, M, bGood);
		V->AddSlot().AutoHeight()[Words(T, 13, true, FSlateColor(bGood ? Green() : Red()))];
	}
	if (Most)
	{
		// one mark for every level
		TSharedRef<SHorizontalBox> Marks = SNew(SHorizontalBox);
		Marks->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 10, 0)[Words(LOCTEXT("Raised", "Upgrade level"), 12, false, FSlateColor(Soft()))];
		for (int32 I = 0; I < Most; ++I)
		{
			Marks->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 5, 0)
			[
				SNew(SBox).WidthOverride(26).HeightOverride(7)[SNew(SImage).Image(Flat()).ColorAndOpacity(I < Level ? Red() : Soft().CopyWithNewOpacity(0.3f))]
			];
		}
		V->AddSlot().AutoHeight().Padding(0, 6, 0, 0)[Marks];
	}
	TSharedRef<SHorizontalBox> Buttons = SNew(SHorizontalBox);
	FText Why;
	if (!bHave)
	{
		const bool bBuilding = Mine->Now().Building == Id;
		V->AddSlot().AutoHeight().Padding(0, 6, 0, 0)[Words(DHNeeds(P->Marks, P->Needs, Me), 12, false, FSlateColor(Soft()), true)];
		if (bBuilding)
		{
			V->AddSlot().AutoHeight().Padding(0, 8, 0, 0)[Words(TAttribute<FText>::CreateLambda([Mine] { return FText::Format(LOCTEXT("InWork", "In the workshop, {0} s"), FMath::CeilToInt(Mine->Now().BuildLeft)); }), 14, true, FSlateColor(Green()))];
			V->AddSlot().AutoHeight().Padding(0, 4, 0, 0)[Gauge(TAttribute<float>::CreateLambda([Mine, P] { return 1.f - Mine->Now().BuildLeft / FMath::Max(P->Build, 1.f); }))];
		}
		else
		{
			Why = Mine->WhyNotBuild(Id);
			Buttons->AddSlot().AutoWidth().Padding(0, 0, 10, 0)[Do(LOCTEXT("Build", "Build it"), [this, Mine, Id] { if (Mine->Build(Id)) { Owner->Sound(TEXT("SW_DH_PowerUp"), 0.4f); Say(LOCTEXT("Begun", "The workshop has begun.")); } }, Why.IsEmpty())];
		}
	}
	else
	{
		if (!bOn)
		{
			Why = Mine->WhyNotFit(P->Machine, Id);
			Buttons->AddSlot().AutoWidth().Padding(0, 0, 10, 0)[Do(LOCTEXT("Fit", "Fit it"), [this, Mine, Id, P] { if (Mine->Fit(P->Machine, Id)) { Owner->Sound(TEXT("SW_DH_PowerUp"), 0.4f); Say(FText::Format(LOCTEXT("Fitted", "{0} fitted."), P->Name)); } }, Why.IsEmpty())];
		}
		if (Most && Level < Most)
		{
			const FText No = Mine->WhyNotRaise(Id);
			int32 Cost, Plates, Gears;
			UDHMechProgress::PriceOfLevel(Level + 1, Cost, Plates, Gears);
			V->AddSlot().AutoHeight().Padding(0, 6, 0, 0)[Words(FText::Format(LOCTEXT("NextLevel", "Next level: {0}"), DHNeeds(Cost, {{TEXT("Plate"), Plates}, {TEXT("Gear"), Gears}}, Me)), 12, false, FSlateColor(Soft()), true)];
			Buttons->AddSlot().AutoWidth()[Do(LOCTEXT("Raise", "Upgrade"), [this, Mine, Id, P] { if (Mine->Raise(Id)) { Owner->Sound(TEXT("SW_DH_PowerUp"), 0.4f); Say(FText::Format(LOCTEXT("Raised2", "{0} upgraded."), P->Name)); } }, No.IsEmpty())];
		}
	}
	V->AddSlot().AutoHeight().Padding(0, 10, 0, 0)[Buttons];
	if (!Why.IsEmpty())
	{
		V->AddSlot().AutoHeight().Padding(0, 6, 0, 0)[Words(Why, 13, true, FSlateColor(Red()), true)];
	}
	// looking at another part shows what it would change in the numbers on the left
	const FName Mark = Id;
	const TSharedRef<SBorder> Card = SNew(SBorder).BorderImage(Flat()).BorderBackgroundColor(Light().CopyWithNewOpacity(bOn ? 0.75f : 0.45f)).Padding(FMargin(14, 11))[V];
	if (!bWorks && !bOn)
	{
		Card->SetOnMouseEnter(FNoReplyPointerEventHandler::CreateLambda([this, Mark](const FGeometry&, const FPointerEvent&) { Instead = Mark; }));
		Card->SetOnMouseLeave(FSimpleNoReplyPointerEventHandler::CreateLambda([this](const FPointerEvent&) { Instead = NAME_None; }));
	}
	return Card;
}

TSharedRef<SWidget> SDHWatch::SlotDetail(FName Slot)
{
	const FDHCatalogue& C = FDHCatalogue::Get();
	const FDHSlotDef* S = C.Slot(Slot);
	const UDHMechProgress* Mine = UDHMechProgress::Get(Owner.Get());
	TSharedRef<SScrollBox> List = SNew(SScrollBox).ScrollBarThickness(FVector2D(5, 5));
	List->AddSlot().Padding(0, 0, 0, 8)[Words(S->Name, 22, true)];
	if (!Mine->SlotOpen(*S))
	{
		const FDHResearchDef* R = C.Project(S->Research);
		List->AddSlot().Padding(0, 0, 0, 10)[Words(FText::Format(LOCTEXT("SlotNeeds", "Opened by research: {0}."), R ? R->Name : FText::GetEmpty()), 14, false, FSlateColor(Red()), true)];
	}
	const FName On = Mine->Fitted(Machine, Slot);
	TArray<const FDHPartDef*> Fits;
	for (const FDHPartDef& P : C.Parts)
	{
		if (P.Slot == Slot && P.Machine == Machine)
		{
			Fits.Insert(&P, P.Id == On ? 0 : Fits.Num());
		}
	}
	for (const FDHPartDef* P : Fits)
	{
		List->AddSlot().Padding(0, 0, 6, 10)[PartCard(P->Id, false)];
	}
	return List;
}

// ---------------------------------------------------------------------------------------------- the works
/** The lines between the projects, and nothing else. */
class SDHTreeLines : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SDHTreeLines) {}
	SLATE_END_ARGS()
	void Construct(const FArguments&) { SetVisibility(EVisibility::HitTestInvisible); }
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(1, 1); }
	TArray<TTuple<FVector2f, FVector2f, bool>> Lines;
	virtual int32 OnPaint(const FPaintArgs&, const FGeometry& Geo, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool) const override
	{
		for (const TTuple<FVector2f, FVector2f, bool>& L : Lines)
		{
			const FVector2f A = L.Get<0>(), B = L.Get<1>();
			TArray<FVector2f> P;
			for (int32 I = 0; I <= 16; ++I)
			{
				const float T = I / 16.f;
				P.Add(FVector2f(FMath::Lerp(A.X, B.X, T), FMath::Lerp(A.Y, B.Y, FMath::SmoothStep(0.f, 1.f, T)) + 0.8f * FMath::Sin(T * 13.f + A.Y)));
			}
			FSlateDrawElement::MakeLines(Out, Layer, Geo.ToPaintGeometry(), P, ESlateDrawEffect::None, (L.Get<2>() ? Green() : Soft().CopyWithNewOpacity(0.7f)) * Style.GetColorAndOpacityTint(), true, L.Get<2>() ? 3.f : 2.f);
		}
		return Layer;
	}
};

TSharedRef<SWidget> SDHWatch::Works()
{
	const FDHCatalogue& C = FDHCatalogue::Get();
	const UDHWorldProgress* World = UDHWorldProgress::Get(Owner.Get());
	const UDHMechProgress* Mine = UDHMechProgress::Get(Owner.Get());
	constexpr float W = 186.f, H = 80.f, DX = 214.f, DY = 96.f;
	TSharedRef<SDHTreeLines> Lines = SNew(SDHTreeLines);
	TSharedRef<SCanvas> Tree = SNew(SCanvas);
	for (const FDHResearchDef& R : C.Research)
	{
		const FVector2f At(R.X * DX, R.Y * DY);
		for (const FName N : R.Needs)
		{
			if (const FDHResearchDef* From = C.Project(N))
			{
				Lines->Lines.Add(MakeTuple(FVector2f(From->X * DX + W, From->Y * DY + H * 0.5f), At + FVector2f(0, H * 0.5f), World->Knows(N)));
			}
		}
		const int32 Index = Rows.Add(R.Id);
		const FName Id = R.Id;
		const auto Colour = [this, World, Id, Index]
		{
			return World->Knows(Id) ? Green() : World->Now().Project == Id ? Red() : World->WhyNotStudy(Id).IsEmpty() ? Ink() : Soft();
		};
		Tree->AddSlot().Position(FVector2D(At)).Size(FVector2D(W, H))
		[
			SNew(SButton).ButtonStyle(Bare()).ContentPadding(0).IsFocusable(false).Cursor(EMouseCursor::Hand).HAlign(HAlign_Fill).VAlign(VAlign_Fill)
			.OnClicked_Lambda([this, Index] { Choose(Index); return FReply::Handled(); })
			[
				SNew(SBorder).BorderImage(Flat()).Padding(FMargin(2.5f)).BorderBackgroundColor_Lambda([Colour] { return FSlateColor(Colour()); })
				[
					SNew(SBorder).BorderImage(Flat()).Padding(FMargin(10, 6)).BorderBackgroundColor_Lambda([this, Index] { return FSlateColor(Cursor == Index ? Wash() : Light()); })
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().AutoHeight()[Words(FText::FromName(R.Branch), 11, false, FSlateColor(Soft()))]
						+ SVerticalBox::Slot().FillHeight(1.f)[Words(R.Name, 13, true, FSlateColor(Ink()), true)]
						+ SVerticalBox::Slot().AutoHeight()
						[
							SNew(SBox).Visibility_Lambda([World, Id] { return World->Now().Project == Id ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
							[
								Gauge(TAttribute<float>::CreateLambda([World, T = R.Time] { return 1.f - World->Now().ProjectLeft / FMath::Max(T, 1.f); }), {}, 5.f)
							]
						]
					]
				]
			]
		];
	}
	const auto Status = [World, Mine]
	{
		const FDHResearchDef* R = FDHCatalogue::Get().Project(World->Now().Project);
		const FDHPartDef* P = FDHCatalogue::Get().Part(Mine->Now().Building);
		return FText::Format(LOCTEXT("Status", "Research: {0}      Workshop: {1}"),
			!World->Now().bResearch ? LOCTEXT("NoAccess", "no access yet") : R ? FText::Format(LOCTEXT("Timed", "{0}, {1} s"), R->Name, FMath::CeilToInt(World->Now().ProjectLeft)) : LOCTEXT("Idle", "idle"),
			P ? FText::Format(LOCTEXT("Timed", "{0}, {1} s"), P->Name, FMath::CeilToInt(Mine->Now().BuildLeft)) : LOCTEXT("Idle", "idle"));
	};
	return SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().AutoWidth()
		[
			SNew(SBox).WidthOverride(624)
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 18)[Words(TAttribute<FText>::CreateLambda(Status), 14, true, FSlateColor(Soft()))]
				+ SVerticalBox::Slot().FillHeight(1.f)
				[
					SNew(SOverlay)
					+ SOverlay::Slot()[Lines]
					+ SOverlay::Slot()[Tree]
				]
			]
		]
		+ SHorizontalBox::Slot().FillWidth(1.f).Padding(24, 0, 0, 0)[Detail.ToSharedRef()];
}

TSharedRef<SWidget> SDHWatch::ProjectDetail(FName Id)
{
	const FDHCatalogue& C = FDHCatalogue::Get();
	const FDHResearchDef* R = C.Project(Id);
	UDHWorldProgress* World = UDHWorldProgress::Get(Owner.Get());
	const UDHPlayerProgress* Me = UDHPlayerProgress::Get(Owner.Get());
	TSharedRef<SScrollBox> V = SNew(SScrollBox).ScrollBarThickness(FVector2D(5, 5));
	V->AddSlot()[Words(R->Name, 22, true, FSlateColor(Ink()), true)];
	V->AddSlot().Padding(0, 4, 0, 10)[Words(R->Text, 14, false, FSlateColor(Ink()), true)];
	if (World->Knows(Id))
	{
		V->AddSlot().Padding(0, 0, 0, 12)[Words(LOCTEXT("Known", "Researched"), 14, true, FSlateColor(Green()))];
	}
	else if (World->Now().Project == Id)
	{
		V->AddSlot().Padding(0, 0, 0, 12)[Words(TAttribute<FText>::CreateLambda([World] { return FText::Format(LOCTEXT("AtIt", "The engineers are at it: {0} s"), FMath::CeilToInt(World->Now().ProjectLeft)); }), 14, true, FSlateColor(Red()))];
	}
	else
	{
		const FText Why = World->WhyNotStudy(Id);
		V->AddSlot().Padding(0, 0, 0, 8)[Words(FText::Format(LOCTEXT("StudyCost", "{0},  {1} seconds"), DHNeeds(R->Marks, {{TEXT("Notes"), R->Notes}}, Me), FMath::RoundToInt(R->Time)), 13, false, FSlateColor(Soft()), true)];
		V->AddSlot().HAlign(HAlign_Left)[Do(LOCTEXT("Study", "Begin research"), [this, World, Id] { if (World->Study(Id)) { Owner->Sound(TEXT("SW_DH_PaperOpen"), 0.6f); Say(LOCTEXT("StudyBegun", "The engineers have begun.")); } }, Why.IsEmpty())];
		if (!Why.IsEmpty())
		{
			V->AddSlot().Padding(0, 6, 0, 0)[Words(Why, 13, true, FSlateColor(Red()), true)];
		}
		V->AddSlot().Padding(0, 0, 0, 14)[SNew(SSpacer)];
	}
	V->AddSlot().Padding(0, 0, 0, 6)[Words(LOCTEXT("Opens", "What comes of it"), 13, true, FSlateColor(Soft()))];
	for (const FDHPartDef& P : C.Parts)
	{
		if (P.Research == Id)
		{
			V->AddSlot().Padding(0, 0, 6, 10)[PartCard(P.Id, true)];
		}
	}
	return V;
}

// ---------------------------------------------------------------------------------------------- how far she has come
TSharedRef<SWidget> SDHWatch::Stats()
{
	const UDHPlayerProgress* Me = UDHPlayerProgress::Get(Owner.Get());
	const UDHMechProgress* Mine = UDHMechProgress::Get(Owner.Get());
	const UDHWorldProgress* World = UDHWorldProgress::Get(Owner.Get());
	const auto Column = [](FText Head, const TArray<TPair<FText, FText>>& Lines)
	{
		TSharedRef<SVerticalBox> V = SNew(SVerticalBox);
		V->AddSlot().AutoHeight().Padding(0, 0, 0, 8)[Words(Head, 20, true)];
		for (const TPair<FText, FText>& L : Lines)
		{
			V->AddSlot().AutoHeight()
			[
				SNew(SBox).HeightOverride(36).VAlign(VAlign_Center)
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().FillWidth(1.f)[Words(L.Key, 15)]
					+ SHorizontalBox::Slot().AutoWidth()[Words(L.Value, 15, true)]
				]
			];
			V->AddSlot().AutoHeight()[Rule()];
		}
		return V;
	};
	const auto N = [](int32 V) { return FText::AsNumber(V); };
	const FDHPlayerRecord& R = Me->Now();
	float Health = 0.f, Most = 0.f;
	FText Weapon = LOCTEXT("Bare", "Bare hands");
	for (TActorIterator<ADHAvocet> It(Owner->GetWorld()); It; ++It)
	{
		Health = It->Vitals->Health;
		Most = It->Vitals->MaxHealth;
		if (const UDHWeaponData* W = It->Arms->GetWeapon())
		{
			Weapon = W->DisplayName;
		}
		break;
	}
	const int32 Mins = FMath::FloorToInt(R.Played / 60.f);
	TArray<TPair<FText, FText>> You = {
		{LOCTEXT("SLevel", "Level"), N(R.Level)},
		{LOCTEXT("SXp", "To the next level"), FText::Format(INVTEXT("{0} / {1}"), R.Xp, UDHPlayerProgress::Step(R.Level))},
		{LOCTEXT("SHealth", "Health"), FText::Format(INVTEXT("{0} / {1}"), FMath::RoundToInt(Health), FMath::RoundToInt(Most))},
		{LOCTEXT("SHand", "In hand"), Weapon},
		{LOCTEXT("SMarks", "Marks"), N(R.Marks)},
		{LOCTEXT("SPlayed", "Time in the desert"), FText::Format(LOCTEXT("Hours", "{0} h {1} min"), Mins / 60, Mins % 60)}};
	TArray<TPair<FText, FText>> Deeds = {
		{LOCTEXT("DPeople", "Fighters beaten"), N(Me->Deeds(TEXT("People")))},
		{LOCTEXT("DMechs", "Mechs destroyed"), N(Me->Deeds(TEXT("Mechs")))},
		{LOCTEXT("DVehicles", "Vehicles destroyed"), N(Me->Deeds(TEXT("Vehicles")))},
		{LOCTEXT("DMissions", "Missions completed"), N(Me->Deeds(TEXT("Missions")))},
		{LOCTEXT("DFailed", "Missions failed"), N(Me->Deeds(TEXT("Failed")))},
		{LOCTEXT("DCamps", "Camps cleared"), N(Me->Deeds(TEXT("Camps")))}};
	int32 Raised = 0;
	for (const TPair<FName, int32>& P : Mine->Now().Parts)
	{
		Raised += P.Value;
	}
	const FDHCatalogue& C = FDHCatalogue::Get();
	TArray<TPair<FText, FText>> Works = {
		{LOCTEXT("WMachines", "Machines owned"), N(Mine->Now().Machines.Num())},
		{LOCTEXT("WParts", "Parts owned"), FText::Format(INVTEXT("{0} / {1}"), Mine->Now().Parts.Num(), C.Parts.Num())},
		{LOCTEXT("WRaised", "Upgrades made"), N(Raised)},
		{LOCTEXT("WHull", "Castellan's hull"), N(FMath::RoundToInt(Mine->Stat(TEXT("Castellan"), TEXT("Health.MaxHealth"))))},
		{LOCTEXT("WResearch", "Research finished"), FText::Format(INVTEXT("{0} / {1}"), World->Now().Known.Num(), C.Research.Num())},
		{LOCTEXT("WFound", "Places discovered"), N(World->Now().Found.Num())}};
	return SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().FillWidth(1.f).Padding(0, 0, 36, 0)[Column(LOCTEXT("CYou", "Avocet"), You)]
		+ SHorizontalBox::Slot().FillWidth(1.f).Padding(0, 0, 36, 0)[Column(LOCTEXT("CDeeds", "Deeds"), Deeds)]
		+ SHorizontalBox::Slot().FillWidth(1.f)[Column(LOCTEXT("CWorks", "Machines and research"), Works)];
}

TSharedRef<SWidget> SDHWatch::Skills()
{
	return SNew(SBox).HAlign(HAlign_Center).VAlign(VAlign_Center)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[DHPicture(Owner->Icon(TEXT("Lock")), 150, 150)]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 20, 0, 8)[Words(LOCTEXT("Locked", "Locked"), 30, true)]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[Words(LOCTEXT("LockedWhy", "Skills are not available yet."), 16, false, FSlateColor(Soft()))]
		];
}

// ---------------------------------------------------------------------------------------------- sending for a machine
TSharedRef<SWidget> SDHWatch::Call()
{
	const UDHMechProgress* Mine = UDHMechProgress::Get(Owner.Get());
	UDHDeliverySubsystem* Men = UDHDeliverySubsystem::Get(Owner.Get());
	TSharedRef<SHorizontalBox> Cards = SNew(SHorizontalBox);
	for (const FDHMachineDef& D : FDHCatalogue::Get().Machines)
	{
		const FName Id = D.Id;
		const bool bMine = Mine->Owns(Id);
		const int32 Index = Rows.Add(Id);
		const auto Ready = [Men, Mine, Id] { const EDHMachineState S = Men->StateOf(Id); return S == EDHMachineState::Home || S == EDHMachineState::Out || (S == EDHMachineState::None && Mine->WhyNotAcquire(Id).IsEmpty()); };
		const auto Ask = [this, Men, Mine, Id]
		{
			if (!Mine->Owns(Id))
			{
				// it stands in the hangar from now on; the page is drawn anew by itself
				if (UDHMechProgress::Get(Owner.Get())->Acquire(Id))
				{
					Owner->Sound(TEXT("SW_DH_PowerUp"), 0.5f);
					Say(LOCTEXT("InService", "It is yours. The crew has it in the hangar."));
				}
				return;
			}
			bool bDone;
			const FText Line = Men->Request(Id, bDone);
			Say(Line);
			Owner->Sound(bDone ? TEXT("SW_DH_PowerUp") : TEXT("SW_DH_PenTick"), 0.5f);
			if (bDone)
			{
				Owner->Notice(Line);
				Owner->CloseWatch();
			}
		};
		Acts.Add({Ask, TAttribute<bool>::CreateLambda(Ready)});
		Cards->AddSlot().FillWidth(1.f).MaxWidth(330.f).Padding(0, 0, 20, 0)
		[
			SNew(SBorder).BorderImage(Flat()).Padding(FMargin(3))
			.BorderBackgroundColor_Lambda([this, Index] { return FSlateColor(Cursor == Index ? Red() : Soft().CopyWithNewOpacity(0.35f)); })
			.OnMouseMove_Lambda([this, Index](const FGeometry&, const FPointerEvent&) { Cursor = Index; return FReply::Unhandled(); })
			[
				SNew(SBorder).BorderImage(Flat()).BorderBackgroundColor(Light()).Padding(FMargin(18, 16))
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[DHPicture(Owner->Picture(TEXT("T_DH_Cut_") + Id.ToString(), FVector2D(512, 512)), 200, 178, bMine ? FLinearColor::White : FLinearColor(0.12f, 0.09f, 0.07f, 0.8f))]
					+ SVerticalBox::Slot().AutoHeight().Padding(0, 10, 0, 6)[Words(D.Name, 19, true, FSlateColor(Ink()), true)]
					+ SVerticalBox::Slot().FillHeight(1.f)[Words(D.Text, 14, false, FSlateColor(Ink()), true)]
					+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 12)
					[
						Words(TAttribute<FText>::CreateLambda([Men, Mine, Id] { const FText Why = Mine->Owns(Id) ? Men->Describe(Id) : Mine->WhyNotAcquire(Id); return Why.IsEmpty() ? LOCTEXT("ForSale", "The works can deliver one") : Why; }), 14, true, TAttribute<FSlateColor>::CreateLambda([Ready] { return FSlateColor(Ready() ? Green() : Red()); }), true)
					]
					+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Left)
					[
						Plate(bMine ? LOCTEXT("Send", "Send for it") : FText::Format(LOCTEXT("Acquire", "Buy, {0} marks"), D.Marks), Ask, TAttribute<bool>::CreateLambda(Ready))
					]
				]
			]
		];
	}
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 16)
		[
			Words(LOCTEXT("CallHow", "The crew brings a machine to open ground near you. In narrow streets it waits on the nearest square; indoors there is no room for one."), 15, false, FSlateColor(Soft()), true)
		]
		+ SVerticalBox::Slot().FillHeight(1.f).MaxHeight(560.f)[Cards];
}

// ---------------------------------------------------------------------------------------------- keys and paint
FReply SDHWatch::OnKeyDown(const FGeometry& Geo, const FKeyEvent& Event)
{
	const FKey K = Event.GetKey();
	const int32 N = FMath::Max(1, Rows.Num());
	if (!Owner.IsValid())
	{
		return FReply::Handled();
	}
	const auto Press = [this](int32 I)
	{
		if (Acts.IsValidIndex(I) && Acts[I].Enabled.Get())
		{
			const TFunction<void()> Click = Acts[I].Click;		// the page may be built anew under it
			Click();
		}
	};
	const auto Move = [this, N](int32 Step) { Choose((Cursor + Step + N) % N); };
	if (K == EKeys::Escape || K == EKeys::Gamepad_FaceButton_Right || FDHKeys::Is(EDHAct::Watch, K))
	{
		Owner->CloseWatch();
	}
	else if (K == EKeys::Q || K == EKeys::Gamepad_LeftShoulder)
	{
		Turn(EDHWatchPage(int32(Page) - 1));
	}
	else if (K == EKeys::E || K == EKeys::Tab || K == EKeys::Gamepad_RightShoulder)
	{
		Turn(EDHWatchPage(int32(Page) + 1));
	}
	else if (Page == EDHWatchPage::Things && (K == EKeys::One || K == EKeys::Two || K == EKeys::Three || K == EKeys::Four))
	{
		Take(K == EKeys::One ? EDHShelf::Clothing : K == EKeys::Two ? EDHShelf::Weapons : K == EKeys::Three ? EDHShelf::Items : EDHShelf::Equipment);
	}
	else if (Page == EDHWatchPage::Things && (K == EKeys::Gamepad_LeftTrigger || K == EKeys::Gamepad_RightTrigger))
	{
		Take(EDHShelf((int32(Shelf) + (K == EKeys::Gamepad_LeftTrigger ? 3 : 1)) % int32(EDHShelf::Num)));
	}
	else if (AtClothes() && (K == EKeys::Z || K == EKeys::X))
	{
		UDHBoutiqueSubsystem::Get(Owner.Get())->TurnLook(K == EKeys::Z ? -22.5f : 22.5f);
	}
	else if (AtClothes() && (K == EKeys::C || K == EKeys::Gamepad_RightThumbstick))
	{
		Colour(Tint + 1);
	}
	else if (K == EKeys::Up || K == EKeys::W || K == EKeys::Gamepad_DPad_Up)
	{
		Move(-1);
	}
	else if (K == EKeys::Down || K == EKeys::S || K == EKeys::Gamepad_DPad_Down)
	{
		Move(1);
	}
	else if (K == EKeys::Left || K == EKeys::A || K == EKeys::Gamepad_DPad_Left)
	{
		Page == EDHWatchPage::Mech ? Swap(-1) : AtClothes() ? Pick(Picked - 1) : Move(-1);
	}
	else if (K == EKeys::Right || K == EKeys::D || K == EKeys::Gamepad_DPad_Right)
	{
		Page == EDHWatchPage::Mech ? Swap(1) : AtClothes() ? Pick(Picked + 1) : Move(1);
	}
	else if (K == EKeys::Enter || K == EKeys::SpaceBar || K == EKeys::Gamepad_FaceButton_Bottom)
	{
		Press(Page == EDHWatchPage::Call ? Cursor : 0);
	}
	else if (K == EKeys::R || K == EKeys::Gamepad_FaceButton_Left)
	{
		Press(1);
	}
	return FReply::Handled();
}

FReply SDHWatch::OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& Event)
{
	const FReply R = FReply::Handled().SetUserFocus(SharedThis(this));
	return AtClothes() && Turning.Down(Owner.Get(), Geo, Event) ? FReply(R).CaptureMouse(SharedThis(this)) : R;
}

FReply SDHWatch::OnMouseButtonUp(const FGeometry&, const FPointerEvent&)
{
	Turning.bHeld = false;
	return FReply::Handled().ReleaseMouseCapture();
}

FReply SDHWatch::OnMouseMove(const FGeometry&, const FPointerEvent& Event) { return AtClothes() && Turning.Move(Owner.Get(), Event) ? FReply::Handled() : FReply::Unhandled(); }
FReply SDHWatch::OnMouseWheel(const FGeometry& Geo, const FPointerEvent& Event) { return AtClothes() && Turning.Wheel(Owner.Get(), Geo, Event) ? FReply::Handled() : FReply::Unhandled(); }

int32 SDHWatch::OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const
{
	using namespace DHWatchLook;
	const FVector2f Size = Geo.GetLocalSize();
	const float K = FMath::Min(Size.X / WindowW, Size.Y / WindowH);
	const FVector2f Zero(Size.X - WindowW * K, (Size.Y - WindowH * K) * 0.5f);
	if (Shown > 0.02f)
	{
		const float Out1 = FMath::InterpEaseOut(0.f, 1.f, Shown, 2.5f);
		const FVector2f D = Zero + Dial * K;
		Sheet(Out, Layer, Geo, Zero + FVector2f(SheetX + SheetW * (1.f - Out1), SheetY) * K, FVector2f(SheetW * Out1, SheetH) * K, K, 1.7f);
		// the watch's own face: the hour of the world, and a red hand on the page
		const float R = DialR * K;
		Disc(Out, Layer + 4, Geo, D + FVector2f(4, 6) * K, R * 1.12f, FLinearColor(0.02f, 0.01f, 0.f, 0.f), FLinearColor(0.02f, 0.01f, 0.f, 0.7f));
		Disc(Out, Layer + 5, Geo, D, R, Hex(TEXT("6B4A1C")), Hex(TEXT("D8B066")));
		Ring(Out, Layer + 6, Geo, D, R, Ink(), 3.5f * K);
		Disc(Out, Layer + 6, Geo, D, R * 0.84f, Hex(TEXT("DCCB9F")), Light());
		Ring(Out, Layer + 7, Geo, D, R * 0.84f, Ink(), 2.f * K);
		const auto Way = [](float Turn) { return FVector2f(FMath::Sin(Turn * UE_TWO_PI), -FMath::Cos(Turn * UE_TWO_PI)); };
		const auto Line = [&](const FVector2f& A, const FVector2f& B, const FLinearColor& C, float Thick) { FSlateDrawElement::MakeLines(Out, Layer + 8, Geo.ToPaintGeometry(), TArray<FVector2f>{A, B}, ESlateDrawEffect::None, C, true, Thick * K); };
		for (int32 I = 0; I < 60; ++I)
		{
			const FVector2f W = Way(I / 60.f);
			Line(D + W * R * (I % 5 ? 0.78f : 0.68f), D + W * R * 0.82f, Ink(), I % 5 ? 1.f : 2.6f);
		}
		const UDHWorldProgress* World = UDHWorldProgress::Get(Owner.Get());
		const float Hour = World ? World->Now().Hour : 9.f;
		const FVector2f A = Way(Hour / 12.f), B = Way(FMath::Frac(Hour)), P = Way((Hand - 2.5f) * 0.055f + 0.25f);
		Line(D - A * R * 0.1f, D + A * R * 0.42f, Ink(), 5.f);
		Line(D - B * R * 0.12f, D + B * R * 0.64f, Ink(), 3.2f);
		Line(D - P * R * 0.2f, D + P * R * 0.76f, Red(), 2.2f);
		Disc(Out, Layer + 9, Geo, D, R * 0.075f, Ink(), Brass());
	}
	return SCompoundWidget::OnPaint(Args, Geo, Cull, Out, Layer + 10, Style, bEnabled);
}

}

#undef LOCTEXT_NAMESPACE
