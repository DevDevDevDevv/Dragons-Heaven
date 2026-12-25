#include "DHArsenal.h"

#include "AssetRegistry/AssetRegistryModule.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "DHArmsComponent.h"
#include "DHAvocet.h"
#include "DHGunComponent.h"
#include "DHProgress.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "JsonObjectConverter.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

#define LOCTEXT_NAMESPACE "DHArsenal"

DEFINE_LOG_CATEGORY_STATIC(LogDHArsenal, Log, All);

UDHArsenal* UDHArsenal::Get(const UObject* Context)
{
	return UDHSaveSubsystem::Of<UDHArsenal>(Context);
}

void UDHArsenal::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	Collection.InitializeDependency<UDHPlayerProgress>();
	const IAssetRegistry& Registry = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry")).Get();
	TArray<FAssetData> Found;
	Registry.GetAssetsByClass(UDHWeaponData::StaticClass()->GetClassPathName(), Found, true);
	for (const FAssetData& A : Found)
	{
		if (UDHWeaponData* W = Cast<UDHWeaponData>(A.GetAsset()))
		{
			Weapons.AddUnique(W);
		}
	}
	Read();
}

void UDHArsenal::Read()
{
	FString Text;
	TSharedPtr<FJsonObject> Book;
	const FString Path = FPaths::ProjectContentDir() / TEXT("DragonsHeaven/Data/weapons.json");
	if (!FFileHelper::LoadFileToString(Text, *Path) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Book) || !Book.IsValid())
	{
		UE_LOG(LogDHArsenal, Error, TEXT("weapons.json cannot be read: every weapon keeps the numbers of its asset"));
	}
	else
	{
		for (const auto& Line : Book->Values)
		{
			const FString Id(*Line.Key);
			const TSharedPtr<FJsonObject>* Numbers = nullptr;
			if (!Line.Value.IsValid() || !Line.Value->TryGetObject(Numbers))
			{
				continue;		// a note to whoever reads the file
			}
			UDHWeaponData* W = Find(FName(*Id));
			if (!W)
			{
				UE_LOG(LogDHArsenal, Log, TEXT("weapons.json has numbers for %s, which has no asset yet"), *Id);
				continue;
			}
			for (const auto& N : (*Numbers)->Values)
			{
				if (!UDHWeaponData::StaticClass()->FindPropertyByName(FName(*FString(*N.Key))))
				{
					UE_LOG(LogDHArsenal, Error, TEXT("%s: a weapon has no property %s"), *Id, *FString(*N.Key));
				}
			}
			FText Why;
			if (!FJsonObjectConverter::JsonObjectToUStruct(Numbers->ToSharedRef(), UDHWeaponData::StaticClass(), W, 0, 0, false, &Why))
			{
				UE_LOG(LogDHArsenal, Error, TEXT("%s: %s"), *Id, *Why.ToString());
			}
		}
	}
	Weapons.StableSort([](const UDHWeaponData& A, const UDHWeaponData& B)
	{
		const int32 X = Rank(A.Kind), Y = Rank(B.Kind);
		return X != Y ? X < Y : A.Price != B.Price ? A.Price < B.Price : A.GetName() < B.GetName();
	});
}

FName UDHArsenal::IdOf(const UDHWeaponData* Weapon)
{
	return Weapon ? FName(*Weapon->GetName().RightChop(3)) : NAME_None;
}

UDHWeaponData* UDHArsenal::Find(FName Id) const
{
	const TObjectPtr<UDHWeaponData>* W = Weapons.FindByPredicate([Id](const UDHWeaponData* D) { return IdOf(D) == Id; });
	return W ? W->Get() : nullptr;
}

int32 UDHArsenal::Rank(EDHArmKind Kind)
{
	switch (Kind)
	{
	case EDHArmKind::Pistol: return 0;
	case EDHArmKind::Revolver: return 1;
	case EDHArmKind::Shotgun: return 2;
	case EDHArmKind::Rifle: return 3;
	case EDHArmKind::Firearm: return 4;
	case EDHArmKind::Grenade: return 5;
	case EDHArmKind::Melee: return 6;
	default: return 7;
	}
}

FText UDHArsenal::KindName(EDHArmKind Kind, bool bMany)
{
	switch (Kind)
	{
	case EDHArmKind::Pistol: return bMany ? LOCTEXT("Pistols", "Pistols") : LOCTEXT("Pistol", "Pistol");
	case EDHArmKind::Revolver: return bMany ? LOCTEXT("Revolvers", "Revolvers") : LOCTEXT("Revolver", "Revolver");
	case EDHArmKind::Shotgun: return bMany ? LOCTEXT("Shotguns", "Shotguns") : LOCTEXT("Shotgun", "Shotgun");
	case EDHArmKind::Rifle: return bMany ? LOCTEXT("Rifles", "Rifles") : LOCTEXT("Rifle", "Rifle");
	case EDHArmKind::Firearm: return bMany ? LOCTEXT("Firearms", "Firearms") : LOCTEXT("Firearm", "Firearm");
	case EDHArmKind::Grenade: return bMany ? LOCTEXT("Grenades", "Grenades") : LOCTEXT("Grenade", "Grenade");
	case EDHArmKind::Melee: return bMany ? LOCTEXT("Melee", "Close combat") : LOCTEXT("MeleeOne", "Close combat");
	default: return LOCTEXT("Special", "Special");
	}
}

float UDHArsenal::RateOf(const UDHWeaponData& W)
{
	// one that is loaded after every shot is as slow as its loading
	return W.Capacity > 1 ? 1.f / FMath::Max(W.Refire, 0.2f * !W.bAuto + 0.02f) : 1.f / FMath::Max(W.ReloadTime > 0.f ? W.ReloadTime : 2.1f, 0.1f);
}

// ---------------------------------------------------------------------------------------------- hers
ADHAvocet* UDHArsenal::Her() const
{
	TActorIterator<ADHAvocet> It(GetWorld());
	return It ? *It : nullptr;
}

bool UDHArsenal::Owns(FName Id) const
{
	const UDHPlayerProgress* Me = UDHPlayerProgress::Get(this);
	const ADHAvocet* A = GetWorld() ? Her() : nullptr;
	const UDHWeaponData* W = Find(Id);
	return W && ((Me && Me->Now().Weapons.Contains(Id)) || (A && A->Arms->Carried.Contains(W)));
}

int32 UDHArsenal::Kept(FName Id) const
{
	const UDHPlayerProgress* Me = UDHPlayerProgress::Get(this);
	const int32* N = Me ? Me->Now().Rounds.Find(Id) : nullptr;
	return N ? *N : -1;
}

void UDHArsenal::Keep(FName Id, int32 Number)
{
	if (UDHPlayerProgress* Me = UDHPlayerProgress::Get(this); Me && Kept(Id) != Number)
	{
		Me->SetRounds(Id, Number);
	}
}

int32 UDHArsenal::Rounds(FName Id) const
{
	const UDHWeaponData* W = Find(Id);
	if (!W || !W->HasRounds() || !Owns(Id))
	{
		return 0;
	}
	const int32 N = Kept(Id);
	return N >= 0 ? N : W->bThrown ? W->Spare : W->Capacity + W->Spare;
}

int32 UDHArsenal::Room(FName Id) const
{
	const UDHWeaponData* W = Find(Id);
	return W && W->HasRounds() ? FMath::Max(W->GetMost() + (W->bThrown ? 0 : W->Capacity) - Rounds(Id), 0) : 0;
}

int32 UDHArsenal::AddRounds(FName Id, int32 Number)
{
	const int32 N = Owns(Id) ? FMath::Min(Number, Room(Id)) : 0;
	if (N > 0)
	{
		Keep(Id, Rounds(Id) + N);
		if (const ADHAvocet* A = Her())
		{
			A->Gun->Recount(A->Arms->Carried.IndexOfByKey(Find(Id)));
		}
	}
	return FMath::Max(N, 0);
}

bool UDHArsenal::Grant(FName Id)
{
	const UDHWeaponData* W = Find(Id);
	UDHPlayerProgress* Me = UDHPlayerProgress::Get(this);
	return W && Me && !Owns(Id) && Me->GiveWeapon(Id);
}

FText UDHArsenal::WhyNotBuy(FName Id) const
{
	const UDHWeaponData* W = Find(Id);
	const UDHPlayerProgress* Me = UDHPlayerProgress::Get(this);
	if (!W || !Me || W->Price <= 0)
	{
		return LOCTEXT("NotSold", "This is not for sale.");
	}
	if (Owns(Id))
	{
		if (!W->bThrown)
		{
			return LOCTEXT("Hers", "You have one already.");
		}
		if (Room(Id) < FMath::Max(W->Pack, 1))
		{
			return LOCTEXT("Full", "Your pouch is full.");
		}
	}
	return Me->GetMarks() < W->Price ? FText::Format(LOCTEXT("Poor", "You are {0} marks short."), W->Price - Me->GetMarks()) : FText::GetEmpty();
}

bool UDHArsenal::Buy(FName Id)
{
	if (!WhyNotBuy(Id).IsEmpty())
	{
		return false;
	}
	const UDHWeaponData* W = Find(Id);
	const bool bMore = Owns(Id);
	if (!(bMore ? AddRounds(Id, FMath::Max(W->Pack, 1)) > 0 : Grant(Id)))
	{
		return false;
	}
	UDHPlayerProgress::Get(this)->Pay(W->Price);
	return true;
}

FText UDHArsenal::WhyNotLoad(FName Id) const
{
	const UDHWeaponData* W = Find(Id);
	const UDHPlayerProgress* Me = UDHPlayerProgress::Get(this);
	if (!W || !Me || !W->bGun || W->Pack <= 0 || W->PackPrice <= 0 || !Owns(Id))
	{
		return LOCTEXT("NoRounds", "There are no rounds to buy for this.");
	}
	if (Room(Id) <= 0)
	{
		return LOCTEXT("Full", "Your pouch is full.");
	}
	return Me->GetMarks() < W->PackPrice ? FText::Format(LOCTEXT("Poor", "You are {0} marks short."), W->PackPrice - Me->GetMarks()) : FText::GetEmpty();
}

bool UDHArsenal::BuyRounds(FName Id)
{
	if (!WhyNotLoad(Id).IsEmpty() || AddRounds(Id, Find(Id)->Pack) <= 0)
	{
		return false;
	}
	UDHPlayerProgress::Get(this)->Pay(Find(Id)->PackPrice);
	return true;
}

#undef LOCTEXT_NAMESPACE
