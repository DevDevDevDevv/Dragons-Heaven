#include "DHLoot.h"

#include "DHAvocet.h"
#include "DHCatalogue.h"
#include "DHInteract.h"
#include "DHPaper.h"
#include "DHProgress.h"
#include "DHWardrobe.h"
#include "DHWardrobeData.h"
#include "DHWatchSubsystem.h"
#include "DHWeaponData.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Misc/Crc.h"
#include "Rendering/DrawElements.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SDPIScaler.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SCompoundWidget.h"

#define LOCTEXT_NAMESPACE "DHLoot"

namespace DHLootLocal
{
	const FName Money(TEXT("Marks"));
}

// ---------------------------------------------------------------------------------------------- the row of pictures
namespace DHUi
{
/** What she has just found, as pictures on a strip of paper. It comes, stays a moment and goes; nothing has to be pressed. */
class SDHFound : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SDHFound) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UDHWatchSubsystem>, Owner)
		SLATE_ARGUMENT(FText, Head)
		SLATE_ARGUMENT(TArray<FDHFound>, What)
	SLATE_END_ARGS()

	void Construct(const FArguments& Args)
	{
		using namespace DHSheet;
		Owner = Args._Owner;
		SetVisibility(EVisibility::HitTestInvisible);
		SetRenderOpacity(0.f);
		TSharedRef<SHorizontalBox> Row = SNew(SHorizontalBox);
		for (const FDHFound& F : Args._What)
		{
			TSharedRef<SWidget> Over = F.Icon.IsNone() || !Args._Owner.IsValid()
				? Words(FText::AsNumber(F.Number), 26, true)
				: StaticCastSharedRef<SWidget>(SNew(SScaleBox).Stretch(EStretch::ScaleToFit)[SNew(SImage).Image(Args._Owner->Icon(F.Icon))]);
			Row->AddSlot().AutoWidth().Padding(10, 0)
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[SNew(SBox).MinDesiredWidth(76).HeightOverride(66).HAlign(HAlign_Center).VAlign(VAlign_Center)[Over]]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[Words(F.Number > 1 && !F.Icon.IsNone() ? FText::Format(INVTEXT("{0} \x00d7 {1}"), F.Name, F.Number) : F.Name, 12, true)]
			];
		}
		ChildSlot.HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0, 0, 0, 150)
		[
			SNew(SDPIScaler).DPIScale_Lambda([this] { return FMath::Max(GetTickSpaceGeometry().GetLocalSize().Y / 900.f, 0.3f); })
			[
				SAssignNew(Strip, SBox).Padding(FMargin(26, 12, 26, 14))
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 0, 0, 4)[Words(Args._Head, 12, true, FSlateColor(Red()))]
					+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[Row]
				]
			]
		];
	}

	virtual void Tick(const FGeometry& Geo, const double Now, const float DeltaTime) override
	{
		if (Owner.IsValid() && UDHWatchSubsystem::IsOpen(Owner->GetWorld()))
		{
			SetRenderOpacity(0.f);		// not over the watch or the map: it goes on when that is shut
			return;
		}
		Age += DeltaTime;
		SetRenderOpacity(FMath::Clamp(FMath::Min(Age * 6.f, (4.2f - Age) * 2.5f), 0.f, 1.f));
	}

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override
	{
		if (Age > 0.02f && Age < 4.2f && Strip.IsValid())
		{
			const FGeometry G = Strip->GetTickSpaceGeometry();
			const FVector2f At(Geo.AbsoluteToLocal(G.GetAbsolutePosition())), To(Geo.AbsoluteToLocal(G.LocalToAbsolute(G.GetLocalSize())));
			// the paper itself does not fade, so it is there only while the pictures can be seen
			if (GetRenderOpacity() > 0.45f)
			{
				DHSheet::Sheet(Out, Layer, Geo, At, To - At, FMath::Max(Geo.GetLocalSize().Y / 900.f, 0.3f), 3.7f);
			}
		}
		return SCompoundWidget::OnPaint(Args, Geo, Cull, Out, Layer + 4, Style, bEnabled);
	}

private:
	TWeakObjectPtr<UDHWatchSubsystem> Owner;
	TSharedPtr<SWidget> Strip;
	float Age = 0.f;
};
}

// ---------------------------------------------------------------------------------------------- the book
const FDHLootBook& FDHLootBook::Get()
{
	static const FDHLootBook Book = []
	{
		FDHLootBook B;
		FDHCatalogue::Read(TEXT("loot.json"), StaticStruct(), &B);
		return B;
	}();
	return Book;
}

// ---------------------------------------------------------------------------------------------- the places
UDHLootSubsystem* UDHLootSubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHLootSubsystem>() : nullptr;
}

void UDHLootSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	UDHInteractSubsystem* Keys = UDHInteractSubsystem::Get(this);
	if (!Keys)
	{
		return;
	}
	Keys->Ask(this, [this](const ADHAvocet&, const FVector& Feet, TArray<FDHUse>& Out)
	{
		for (int32 I = Chests.Num() - 1; I >= 0; --I)
		{
			const FChest& C = Chests[I];
			if (C.bCarried && !C.Carrier.IsValid())
			{
				Chests.RemoveAtSwap(I);		// the ship is gone, and its lockers with it
				continue;
			}
			const FVector At = C.bCarried ? C.Carrier->GetComponentTransform().TransformPositionNoScale(C.At.GetLocation()) : C.At.GetLocation();
			if (FVector::DistSquared(At, Feet) > FMath::Square(300.0) || IsEmpty(C.Id))
			{
				continue;
			}
			const FDHLootTable* T = FDHLootBook::Get().Table(C.Table);
			FDHUse U;
			U.At = At;
			U.Reach = 150.f;
			U.Height = 110.f;
			U.What = T ? T->What : LOCTEXT("Search", "Search it");
			U.Do = [this, Id = C.Id] { return Open(Id); };
			Out.Add(U);
		}
	});
}

void UDHLootSubsystem::Deinitialize()
{
	if (UDHInteractSubsystem* Keys = UDHInteractSubsystem::Get(this))
	{
		Keys->Forget(this);
	}
	if (UGameViewportClient* V = GetWorld() ? GetWorld()->GetGameViewport() : nullptr; V && Card.IsValid())
	{
		V->RemoveViewportWidgetContent(Card.ToSharedRef());
	}
	Card.Reset();
	Super::Deinitialize();
}

void UDHLootSubsystem::AddChest(FName Id, FName Table, const FTransform& At, USceneComponent* Carrier, FName InPaper)
{
	if (!FDHLootBook::Get().Table(Table))
	{
		UE_LOG(LogTemp, Warning, TEXT("loot: there is no table %s for %s"), *Table.ToString(), *Id.ToString());
		return;
	}
	Chests.RemoveAll([Id](const FChest& C) { return C.Id == Id; });
	FChest& C = Chests.AddDefaulted_GetRef();
	C.Id = Id;
	C.Table = Table;
	C.Paper = InPaper;
	C.At = At;
	C.Carrier = Carrier;
	C.bCarried = Carrier != nullptr;
}

void UDHLootSubsystem::TestChest(FName Id, FName Table, FVector At, float Yaw, FName InPaper)
{
	AddChest(Id, Table, FTransform(FRotator(0.f, Yaw, 0.f), At), nullptr, InPaper);
}

void UDHLootSubsystem::Forget(const FString& Prefix)
{
	Chests.RemoveAll([&Prefix](const FChest& C) { return C.Id.ToString().StartsWith(Prefix); });
}

void UDHLootSubsystem::Refill(const FString& Prefix)
{
	if (UDHWorldProgress* World = UDHWorldProgress::Get(this); World && World->Edit().Emptied.RemoveAll([&Prefix](FName N) { return N.ToString().StartsWith(Prefix); }))
	{
		World->Changed();
	}
}

bool UDHLootSubsystem::IsEmpty(FName Id) const
{
	const UDHWorldProgress* World = UDHWorldProgress::Get(this);
	return World && World->Now().Emptied.Contains(Id);
}

bool UDHLootSubsystem::Paper(FName Id, TArray<FDHFound>& Into)
{
	const FDHPaperDef* P = FDHLootBook::Get().Paper(Id);
	UDHWorldProgress* World = UDHWorldProgress::Get(this);
	UDHPlayerProgress* Me = UDHPlayerProgress::Get(this);
	if (!P || !World || !Me || World->Now().Papers.Contains(Id))
	{
		return false;
	}
	World->Edit().Papers.Add(Id);
	World->Changed();
	Into.Add({TEXT("Orders"), P->Name, 1});
	if (P->Notes > 0 && Me->Give(TEXT("Notes"), P->Notes))
	{
		Into.Add({TEXT("Notes"), FDHCatalogue::Get().Item(TEXT("Notes"))->Name, P->Notes});
	}
	return true;
}

bool UDHLootSubsystem::GivePaper(FName Id)
{
	TArray<FDHFound> Found;
	if (!Paper(Id, Found))
	{
		return false;
	}
	Show(LOCTEXT("PaperHead", "A PAPER, KEPT IN YOUR WATCH"), Found);
	return true;
}

bool UDHLootSubsystem::Open(FName Id)
{
	const FChest* C = Chests.FindByPredicate([Id](const FChest& X) { return X.Id == Id; });
	const FDHLootTable* T = C ? FDHLootBook::Get().Table(C->Table) : nullptr;
	UDHWorldProgress* World = UDHWorldProgress::Get(this);
	UDHPlayerProgress* Me = UDHPlayerProgress::Get(this);
	if (!T || !World || !Me || IsEmpty(Id))
	{
		return false;
	}
	const FName Lying = C->Paper;
	TArray<FDHFound> Found;
	bool bLeft = false;
	// the same chest holds the same things, however often the game is loaded before it is opened
	FRandomStream Luck(static_cast<int32>(FCrc::StrCrc32(*Id.ToString())));
	for (const FDHLootRow& R : T->Rows)
	{
		const bool bThere = Luck.FRand() < R.Chance;
		int32 N = Luck.RandRange(R.Least, FMath::Max(R.Least, R.Most));
		if (!bThere || N < 1)
		{
			continue;
		}
		FName Item = R.Item;
		if (!R.Weapon.IsNone())
		{
			if (Me->GiveWeapon(R.Weapon))
			{
				const FName Asset(*(TEXT("DA_") + R.Weapon.ToString()));
				const UDHWeaponData* D = LoadObject<UDHWeaponData>(nullptr, *FString::Printf(TEXT("/Game/DragonsHeaven/Weapons/%s/%s.%s"), *R.Weapon.ToString(), *Asset.ToString(), *Asset.ToString()), nullptr, LOAD_NoWarn | LOAD_Quiet);
				Found.Insert({Asset, D ? D->DisplayName : FText::FromName(R.Weapon), 1}, 0);
				continue;
			}
			Item = TEXT("Rounds");		// she has one already: what is in its magazine is still good
			N = 1;
		}
		if (!R.Wear.IsNone())
		{
			const FDHGarmentDef* G = FDHClothingBook::Get().Find(R.Wear);
			UDHWardrobe* Hers = UDHWardrobe::Get(this);
			if (G && Hers && Hers->Give(R.Wear))
			{
				Found.Add({G->Id, G->Name, 1});
			}
			continue;
		}
		if (Item == DHLootLocal::Money)
		{
			Me->Earn(N, 0);
			Found.Add({NAME_None, LOCTEXT("Marks", "Marks"), N});
			continue;
		}
		// what no longer goes into her pockets stays where it is, and is not shown as found
		const int32 Had = Me->Count(Item);
		const FDHItemDef* D = FDHCatalogue::Get().Item(Item);
		if (D && Me->Give(Item, N) && Me->Count(Item) > Had)
		{
			Found.Add({Item, D->Name, Me->Count(Item) - Had});
		}
		else
		{
			bLeft = true;
		}
	}
	Paper(Lying, Found);
	if (!Found.Num() && bLeft)
	{
		// her pockets are full: it stays shut, and the map goes on saying that something is in it
		UDHSaveSubsystem::Tell(this, LOCTEXT("Full", "Nothing in here you could still carry."));
		return true;
	}
	World->Edit().Emptied.AddUnique(Id);
	World->Changed();
	if (UDHWatchSubsystem* Art = UDHWatchSubsystem::Get(this))
	{
		Art->Sound(TEXT("SW_DH_PaperOpen"), 0.5f);
	}
	if (Found.Num())
	{
		Show(LOCTEXT("FoundHead", "FOUND"), Found);
	}
	else
	{
		UDHSaveSubsystem::Tell(this, LOCTEXT("Nothing", "Empty."));
	}
	OnOpened.Broadcast(Id);
	return true;
}

void UDHLootSubsystem::Show(const FText& Head, const TArray<FDHFound>& What)
{
	UGameViewportClient* V = GetWorld()->GetGameViewport();
	if (!V || !What.Num())
	{
		return;
	}
	if (Card.IsValid())
	{
		V->RemoveViewportWidgetContent(Card.ToSharedRef());
	}
	Card = SNew(DHUi::SDHFound).Owner(UDHWatchSubsystem::Get(this)).Head(Head).What(What);
	V->AddViewportWidgetContent(Card.ToSharedRef(), 7);
}

FString UDHLootSubsystem::Report() const
{
	const UDHWorldProgress* World = UDHWorldProgress::Get(this);
	int32 Empty = 0;
	for (const FChest& C : Chests)
	{
		Empty += IsEmpty(C.Id);
	}
	return FString::Printf(TEXT("chests %d, emptied %d, papers %d, tables %d"), Chests.Num(), Empty, World ? World->Now().Papers.Num() : 0, FDHLootBook::Get().Tables.Num());
}

#undef LOCTEXT_NAMESPACE
