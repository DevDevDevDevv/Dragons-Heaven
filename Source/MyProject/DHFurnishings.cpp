#include "DHFurnishings.h"

#include "DHFurniture.h"
#include "DHHomeKeep.h"
#include "DHProgress.h"

#define LOCTEXT_NAMESPACE "DHFurnishings"

UDHFurnishings* UDHFurnishings::Get(const UObject* Context) { return UDHSaveSubsystem::Of<UDHFurnishings>(Context); }

void UDHFurnishings::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	Book = Collection.InitializeDependency<UDHSaveSubsystem>();
	Hers = Collection.InitializeDependency<UDHPlayerProgress>();
	NewGame = Book->OnNewGame.AddLambda([this] { OnChanged.Broadcast(); });
}

void UDHFurnishings::Deinitialize()
{
	if (Book)
	{
		Book->OnNewGame.Remove(NewGame);
	}
	Super::Deinitialize();
}

// ---------------------------------------------------------------------------------------------- in store
int32 UDHFurnishings::Free(FName Id) const { return FDHFurnitureList::Find(Id) ? Hers->Count(Id) : 0; }

bool UDHFurnishings::Placed(FName Id)
{
	if (Free(Id) < 1 || !Hers->Give(Id, -1))
	{
		return false;
	}
	OnChanged.Broadcast();
	return true;
}

void UDHFurnishings::TakenBack(FName Id)
{
	if (FDHFurnitureList::Find(Id) && Hers->Give(Id, 1))
	{
		OnChanged.Broadcast();
	}
}

int32 UDHFurnishings::Standing(FName Id) const
{
	const UDHHomeKeep* Keep = UDHHomeKeep::Get(this);
	return Keep ? Keep->Count(Id) : 0;
}

// ---------------------------------------------------------------------------------------------- the shop
FText UDHFurnishings::WhyNotBuy(FName Id, int32 Number) const
{
	const FDHFurnitureDef* D = FDHFurnitureList::Find(Id);
	if (!D || D->bStart || D->Price <= 0 || Number < 1)
	{
		return LOCTEXT("NotSold", "It is not for sale.");
	}
	if (int64(Free(Id)) + Number > Most)
	{
		return LOCTEXT("Full", "You have no room for more of these.");
	}
	const int64 Short = int64(D->Price) * Number - Hers->GetMarks();
	return Short > 0 ? FText::Format(LOCTEXT("Short", "You are {0} marks short."), Short) : FText::GetEmpty();
}

bool UDHFurnishings::Buy(FName Id, int32 Number)
{
	const FDHFurnitureDef* D = FDHFurnitureList::Find(Id);
	if (!WhyNotBuy(Id, Number).IsEmpty() || !Hers->Pay(D->Price * Number))
	{
		return false;
	}
	if (!Hers->Give(Id, Number))
	{
		Hers->Earn(D->Price * Number, 0);		// nothing was handed over: the money goes back
		return false;
	}
	OnChanged.Broadcast();
	return true;
}

int32 UDHFurnishings::Worth(FName Id) const
{
	const FDHFurnitureDef* D = FDHFurnitureList::Find(Id);
	return D ? D->Price / 2 : 0;
}

FText UDHFurnishings::WhyNotSell(FName Id) const
{
	if (!FDHFurnitureList::Find(Id) || Worth(Id) < 1)
	{
		return LOCTEXT("NotTaken", "The joiner does not take these.");
	}
	return Free(Id) > 0 ? FText::GetEmpty() : Standing(Id) > 0 ? LOCTEXT("InUse", "It stands in your home. Take it up there first.") : LOCTEXT("None", "You have none.");
}

bool UDHFurnishings::Sell(FName Id)
{
	if (!WhyNotSell(Id).IsEmpty() || !Hers->Give(Id, -1))
	{
		return false;
	}
	Hers->Earn(Worth(Id), 0);
	OnChanged.Broadcast();
	return true;
}

// ---------------------------------------------------------------------------------------------- homes
bool UDHFurnishings::OwnsHome(FName Home) const
{
	const FDHHomeDef* D = FDHHomeList::Find(Home);
	return D && (D->bStart || Hers->Now().Homes.Contains(Home));
}

FText UDHFurnishings::WhyNotBuyHome(FName Home) const
{
	const FDHHomeDef* D = FDHHomeList::Find(Home);
	if (!D || (!D->bStart && D->Price <= 0))
	{
		return LOCTEXT("HomeNotSold", "This house is not for sale.");
	}
	if (OwnsHome(Home))
	{
		return LOCTEXT("HomeHers", "It is yours already.");
	}
	return Hers->GetMarks() < D->Price ? FText::Format(LOCTEXT("Short", "You are {0} marks short."), D->Price - Hers->GetMarks()) : FText::GetEmpty();
}

bool UDHFurnishings::BuyHome(FName Home)
{
	const FDHHomeDef* D = FDHHomeList::Find(Home);
	if (!WhyNotBuyHome(Home).IsEmpty() || !Hers->Pay(D->Price))
	{
		return false;
	}
	Book->Data().Player.Homes.AddUnique(Home);
	Book->Touch();
	Hers->Note(TEXT("Homes"));
	UDHSaveSubsystem::Tell(this, FText::Format(LOCTEXT("HomeNow", "{0}: yours from today"), D->Name));
	OnChanged.Broadcast();
	return true;
}

FText UDHFurnishings::KindName(EDHFurnishKind Kind)
{
	switch (Kind)
	{
	case EDHFurnishKind::Beds: return LOCTEXT("Beds", "Bedroom");
	case EDHFurnishKind::Seating: return LOCTEXT("Seating", "Seats and tables");
	case EDHFurnishKind::Work: return LOCTEXT("Work", "Work");
	case EDHFurnishKind::Storage: return LOCTEXT("Storage", "Storage");
	case EDHFurnishKind::Kitchen: return LOCTEXT("Kitchen", "Kitchen and bath");
	case EDHFurnishKind::Lights: return LOCTEXT("Lights", "Light");
	case EDHFurnishKind::Plants: return LOCTEXT("Plants", "Plants");
	default: return LOCTEXT("Decor", "Decoration");
	}
}

FString UDHFurnishings::Report() const
{
	FString Out = FString::Printf(TEXT("marks %d; homes"), Hers->GetMarks());
	for (const FDHHomeDef& D : FDHHomeList::Get().Homes)
	{
		if (OwnsHome(D.Id))
		{
			Out += TEXT(" ") + D.Id.ToString();
		}
	}
	Out += TEXT("; in store");
	for (const FDHFurnitureDef& D : FDHFurnitureList::Get().Pieces)
	{
		if (const int32 N = Free(D.Id))
		{
			Out += FString::Printf(TEXT(" %s %d"), *D.Id.ToString(), N);
		}
	}
	return Out;
}

#undef LOCTEXT_NAMESPACE
