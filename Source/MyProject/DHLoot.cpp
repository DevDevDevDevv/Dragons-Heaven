#include "DHLoot.h"

#include "DHAvocet.h"
#include "DHArmsComponent.h"
#include "DHCatalogue.h"
#include "DHChest.h"
#include "DHInteract.h"
#include "DHPaper.h"
#include "DHProgress.h"
#include "DHWardrobe.h"
#include "DHWardrobeData.h"
#include "DHWatchSubsystem.h"
#include "DHWeaponData.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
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

	UDHWeaponData* Weapon(FName Id)
	{
		return LoadObject<UDHWeaponData>(nullptr, *FString::Printf(TEXT("/Game/DragonsHeaven/Weapons/%s/DA_%s.DA_%s"), *Id.ToString(), *Id.ToString(), *Id.ToString()), nullptr, LOAD_NoWarn | LOAD_Quiet);
	}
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
		if (UDHChestSubsystem* Box = UDHChestSubsystem::Get(this); Box && Box->IsBusy())
		{
			// she kneels before one: the key is for that and for nothing else around her
			FDHUse U;
			U.At = Feet;
			U.Rank = 90;
			if (Box->IsShowing())
			{
				U.What = LOCTEXT("TakeAll", "Take it");
			}
			U.Do = [Box] { Box->Hurry(); return true; };
			Out.Add(U);
			return;
		}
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
			U.Do = [this, Id = C.Id] { return Search(Id); };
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

void UDHLootSubsystem::AddChest(FName Id, FName Table, const FTransform& At, USceneComponent* Carrier, FName InPaper, bool bBox)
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
	C.bBox = bBox;
	if (UDHChestSubsystem* Boxes = UDHChestSubsystem::Get(this); Boxes && bBox)
	{
		Boxes->Put(Id, At, Carrier);
	}
}

void UDHLootSubsystem::TestChest(FName Id, FName Table, FVector At, float Yaw, FName InPaper, bool bBox)
{
	AddChest(Id, Table, FTransform(FRotator(0.f, Yaw, 0.f), At), nullptr, InPaper, bBox);
}

void UDHLootSubsystem::Forget(const FString& Prefix)
{
	Chests.RemoveAll([&Prefix](const FChest& C) { return C.Id.ToString().StartsWith(Prefix); });
	if (UDHChestSubsystem* Boxes = UDHChestSubsystem::Get(this))
	{
		Boxes->Forget(Prefix);
	}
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

TArray<UDHLootSubsystem::FIn> UDHLootSubsystem::Within(const FChest& C) const
{
	TArray<FIn> In;
	const FDHLootTable* T = FDHLootBook::Get().Table(C.Table);
	const UDHWorldProgress* World = UDHWorldProgress::Get(this);
	const UDHPlayerProgress* Me = UDHPlayerProgress::Get(this);
	const UDHWardrobe* Hers = UDHWardrobe::Get(this);
	if (!T || !World || !Me)
	{
		return In;
	}
	const auto Item = [&](FName Id, int32 N)
	{
		if (const FDHItemDef* D = FDHCatalogue::Get().Item(Id))
		{
			FIn* X = In.FindByPredicate([Id](const FIn& Y) { return Y.Kind == EIn::Item && Y.Id == Id; });
			X = X ? X : &In.Add_GetRef({EIn::Item, Id, D->Name, 0, 0});
			X->Number += N;
			X->Fits = FMath::Clamp(D->Stack - Me->Count(Id), 0, X->Number);
		}
	};
	// the same chest holds the same things, however often the game is loaded before it is opened
	FRandomStream Luck(static_cast<int32>(FCrc::StrCrc32(*C.Id.ToString())));
	for (const FDHLootRow& R : T->Rows)
	{
		const bool bThere = Luck.FRand() < R.Chance;
		const int32 N = Luck.RandRange(R.Least, FMath::Max(R.Least, R.Most));
		if (!bThere || N < 1)
		{
			continue;
		}
		if (!R.Weapon.IsNone())
		{
			const UDHWeaponData* D = DHLootLocal::Weapon(R.Weapon);
			bool bHas = !D || Me->Now().Weapons.Contains(R.Weapon);
			for (TActorIterator<ADHAvocet> It(GetWorld()); It && !bHas; ++It)
			{
				bHas = It->Arms->Carried.Contains(D);
			}
			if (bHas)
			{
				Item(TEXT("Rounds"), 1);		// she has one already: what is in its magazine is still good
			}
			else
			{
				In.Insert({EIn::Weapon, R.Weapon, D->DisplayName, 1, 1}, 0);
			}
		}
		else if (!R.Wear.IsNone())
		{
			if (const FDHGarmentDef* G = FDHClothingBook::Get().Find(R.Wear); G && Hers && !Hers->Owns(R.Wear))
			{
				In.Add({EIn::Wear, G->Id, G->Name, 1, 1});
			}
		}
		else if (R.Item == DHLootLocal::Money)
		{
			In.Add({EIn::Money, NAME_None, LOCTEXT("Marks", "Marks"), N, N});
		}
		else
		{
			Item(R.Item, N);
		}
	}
	if (const FDHPaperDef* P = FDHLootBook::Get().Paper(C.Paper); P && !World->Now().Papers.Contains(C.Paper))
	{
		In.Add({EIn::Paper, C.Paper, P->Name, 1, 1});
	}
	return In;
}

bool UDHLootSubsystem::Search(FName Id)
{
	const FChest* C = Chests.FindByPredicate([Id](const FChest& X) { return X.Id == Id; });
	UDHChestSubsystem* Boxes = UDHChestSubsystem::Get(this);
	if (!C || !Boxes || IsEmpty(Id))
	{
		return false;
	}
	TArray<FDHShownFind> Shown;
	for (const FIn& X : Within(*C))
	{
		FDHShownFind& S = Shown.AddDefaulted_GetRef();
		S.Name = X.Name;
		S.bStays = X.Fits < 1;
		S.Number = S.bStays ? X.Number : X.Fits;
		switch (X.Kind)
		{
		case EIn::Item: S.Model = X.Id; break;
		case EIn::Money: S.Model = DHLootLocal::Money; break;
		case EIn::Wear: S.Model = TEXT("Cloth"); break;
		case EIn::Paper: S.Model = TEXT("Paper"); break;
		case EIn::Weapon:
			if (const UDHWeaponData* D = DHLootLocal::Weapon(X.Id))
			{
				S.Mesh = D->Mesh;
			}
			break;
		}
	}
	return Boxes->Begin(Id, C->At, C->Carrier.Get(), C->bBox, Shown, [this, Id](bool bSeen) { Empty(Id, !bSeen); });
}

bool UDHLootSubsystem::Open(FName Id)
{
	return Empty(Id, true);
}

bool UDHLootSubsystem::Empty(FName Id, bool bShow)
{
	const FChest* C = Chests.FindByPredicate([Id](const FChest& X) { return X.Id == Id; });
	UDHWorldProgress* World = UDHWorldProgress::Get(this);
	UDHPlayerProgress* Me = UDHPlayerProgress::Get(this);
	if (!C || !World || !Me || IsEmpty(Id))
	{
		return false;
	}
	const TArray<FIn> In = Within(*C);
	TArray<FDHFound> Found;
	for (const FIn& X : In)
	{
		switch (X.Kind)
		{
		case EIn::Item:
			// what no longer goes into her pockets stays where it is, and is not shown as found
			if (X.Fits > 0 && Me->Give(X.Id, X.Fits))
			{
				Found.Add({X.Id, X.Name, X.Fits});
			}
			break;
		case EIn::Money:
			Me->Earn(X.Number, 0);
			Found.Add({NAME_None, X.Name, X.Number});
			break;
		case EIn::Weapon:
			if (Me->GiveWeapon(X.Id))
			{
				Found.Add({FName(*(TEXT("DA_") + X.Id.ToString())), X.Name, 1});
			}
			break;
		case EIn::Wear:
			if (UDHWardrobe* Hers = UDHWardrobe::Get(this); Hers && Hers->Give(X.Id))
			{
				Found.Add({X.Id, X.Name, 1});
			}
			break;
		case EIn::Paper:
			Paper(X.Id, Found);
			break;
		}
	}
	if (!Found.Num() && In.Num())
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
	if (!In.Num())
	{
		UDHSaveSubsystem::Tell(this, LOCTEXT("Nothing", "Empty."));
	}
	else if (bShow)
	{
		Show(LOCTEXT("FoundHead", "FOUND"), Found);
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
