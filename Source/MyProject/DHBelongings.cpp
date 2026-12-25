#include "DHBelongings.h"

#include "DHArmsComponent.h"
#include "DHAvocet.h"
#include "DHFurnishings.h"
#include "DHGunComponent.h"
#include "DHLoot.h"
#include "DHMissions.h"
#include "DHProgress.h"
#include "DHWardrobe.h"
#include "DHWeaponData.h"
#include "Engine/World.h"
#include "EngineUtils.h"

#define LOCTEXT_NAMESPACE "DHBelongings"

const FName FDHBelongings::Watch(TEXT("Watch"));
const FName FDHBelongings::Dragon(TEXT("DA_DragonsFire"));

FText FDHBelongings::ShelfName(EDHShelf Shelf)
{
	switch (Shelf)
	{
	case EDHShelf::Clothing: return LOCTEXT("Clothing", "Clothing");
	case EDHShelf::Weapons: return LOCTEXT("Weapons", "Weapons");
	case EDHShelf::Items: return LOCTEXT("Items", "Items");
	case EDHShelf::Furniture: return LOCTEXT("Furniture", "Furniture");
	default: return LOCTEXT("Equipment", "Equipment");
	}
}

const TArray<FDHSeat>& FDHBelongings::Seats()
{
	static const TArray<FDHSeat> All = {
		{TEXT("Head"), EDHWearSlot::Head, NAME_None, LOCTEXT("Head", "Headwear")},
		{TEXT("Upper"), EDHWearSlot::Upper, NAME_None, LOCTEXT("Upper", "Upper body")},
		{TEXT("Outer"), EDHWearSlot::Outer, NAME_None, LOCTEXT("Outer", "Outerwear")},
		{TEXT("Lower"), EDHWearSlot::Lower, NAME_None, LOCTEXT("Lower", "Lower body")},
		{TEXT("Feet"), EDHWearSlot::Feet, NAME_None, LOCTEXT("Feet", "Footwear")},
		{TEXT("Hands"), EDHWearSlot::Hands, NAME_None, LOCTEXT("Hands", "Gloves")},
		{TEXT("Neck"), EDHWearSlot::Accessory, TEXT("Neck"), LOCTEXT("Neck", "Accessory, neck")},
		{TEXT("Waist"), EDHWearSlot::Accessory, TEXT("Waist"), LOCTEXT("Waist", "Accessory, waist")},
		{TEXT("Face"), EDHWearSlot::Accessory, TEXT("Face"), LOCTEXT("Face", "Accessory, face")},
		{TEXT("Back"), EDHWearSlot::Accessory, TEXT("Back"), LOCTEXT("Back", "Accessory, back")}};
	return All;
}

ADHAvocet* FDHBelongings::Her(const UObject* Context)
{
	UWorld* W = Context ? Context->GetWorld() : nullptr;
	if (!W)
	{
		return nullptr;
	}
	TActorIterator<ADHAvocet> It(W);
	return It ? *It : nullptr;
}

TArray<FName> FDHBelongings::For(const UObject* Context, FName SeatId)
{
	TArray<FName> Out;
	const UDHWardrobe* Hers = UDHWardrobe::Get(Context);
	const FDHSeat* S = Seat(SeatId);
	if (!Hers || !S)
	{
		return Out;
	}
	const FName On = Hers->Worn(S->Slot, S->Place);
	for (const FDHGarmentDef& G : FDHClothingBook::Get().Garments)
	{
		if (G.Slot == S->Slot && (S->Slot != EDHWearSlot::Accessory || G.Place == S->Place) && Hers->Owns(G.Id))
		{
			Out.Insert(G.Id, G.Id == On ? 0 : Out.Num());
		}
	}
	return Out;
}

TArray<FDHBelonging> FDHBelongings::Read(const UObject* Context, EDHShelf Shelf)
{
	TArray<FDHBelonging> Out;
	const UDHPlayerProgress* Me = UDHPlayerProgress::Get(Context);
	const UDHMechProgress* Mine = UDHMechProgress::Get(Context);
	if (!Me || !Mine)
	{
		return Out;
	}
	const FDHCatalogue& C = FDHCatalogue::Get();
	const auto Add = [&Out](FName Group, const FText& GroupName, FName Id, const FText& Name, const FText& Text) -> FDHBelonging&
	{
		FDHBelonging& B = Out.AddDefaulted_GetRef();
		B.Group = Group;
		B.GroupName = GroupName;
		B.Id = Id;
		B.Name = Name;
		B.Text = Text;
		return B;
	};
	if (Shelf == EDHShelf::Clothing)
	{
		const UDHWardrobe* Hers = UDHWardrobe::Get(Context);
		for (const FDHSeat& S : Seats())
		{
			for (const FName Id : For(Context, S.Id))
			{
				const FDHGarmentDef* G = FDHClothingBook::Get().Find(Id);
				Add(S.Id, S.Name, Id, G->Name, G->Text).bInUse = Hers->IsWorn(Id);
			}
		}
	}
	else if (Shelf == EDHShelf::Weapons)
	{
		const ADHAvocet* A = Her(Context);
		if (!A)
		{
			return Out;
		}
		for (int32 Pass = 0; Pass < 3; ++Pass)
		{
			static const FName Groups[] = {TEXT("Firearms"), TEXT("Melee"), TEXT("Other")};
			static const FText Names[] = {LOCTEXT("Firearms", "Firearms"), LOCTEXT("Melee", "Melee weapons"), LOCTEXT("OtherArms", "Other weapons")};
			for (int32 I = 0; I < A->Arms->Carried.Num(); ++I)
			{
				const UDHWeaponData* D = A->Arms->Carried[I];
				const int32 Of = !D ? -1 : D->Kind == EDHArmKind::Melee ? 1 : D->Kind == EDHArmKind::Special || D->bThrown ? 2 : 0;
				if (Of == Pass)
				{
					FDHBelonging& B = Add(Groups[Pass], Names[Pass], D->GetFName(), D->DisplayName, D->Text);
					B.Slot = I;
					int32 Loaded = 0, Spare = 0;
					B.Count = D->bThrown && A->Gun->Count(I, Loaded, Spare) ? Loaded + Spare : 1;
					B.bInUse = A->Arms->GetDrawn() == I;
				}
			}
			if (Pass == 2 && (A->bKeepsDragon || A->GetDragon()))
			{
				Add(Groups[Pass], Names[Pass], Dragon, LOCTEXT("Dragon", "Dragon's Fire"), LOCTEXT("DragonText", "Too heavy to run with, and it takes its time. Nothing that walks on two legs or six stays standing in front of it.")).bInUse = A->GetDragon() != nullptr;
			}
		}
	}
	else if (Shelf == EDHShelf::Items)
	{
		static const FName Groups[] = {TEXT("Consumables"), TEXT("Mission"), TEXT("Equipment"), TEXT("Other")};
		static const FText Names[] = {LOCTEXT("Consumables", "Consumables"), LOCTEXT("Mission", "Mission papers"), LOCTEXT("Parts", "Equipment and machine parts"), LOCTEXT("Curios", "Other finds")};
		for (int32 Pass = 0; Pass < 4; ++Pass)
		{
			const UDHMissionSubsystem* Work = Pass == 1 ? UDHMissionSubsystem::Get(Context) : nullptr;
			if (const FDHMissionDef* D = Work ? Work->Active() : nullptr)
			{
				Add(Groups[1], Names[1], D->Id, D->Name, Work->StepText(*D, Work->Record().Step, Work->Record().Place)).bInUse = true;
			}
			for (const FDHItemDef& D : C.Items)
			{
				const int32 Of = D.Kind == EDHItemKind::Papers ? 1 : D.Kind == EDHItemKind::Parts ? 2 : D.Heal > 0.f || D.bRefill ? 0 : 3;
				if (Of == Pass && Me->Count(D.Id) > 0)
				{
					Add(Groups[Pass], Names[Pass], D.Id, D.Name, D.Text).Count = Me->Count(D.Id);
				}
			}
			if (const UDHWorldProgress* World = Pass == 1 ? UDHWorldProgress::Get(Context) : nullptr)
			{
				for (const FName N : World->Now().Papers)
				{
					if (const FDHPaperDef* P = FDHLootBook::Get().Paper(N))
					{
						Add(TEXT("Papers"), LOCTEXT("Papers", "Papers to read"), N, P->Name, P->Text);
					}
				}
			}
		}
	}
	else if (Shelf == EDHShelf::Furniture)
	{
		const UDHFurnishings* Store = UDHFurnishings::Get(Context);
		const FText Homes = LOCTEXT("Homes", "Your homes");
		for (const FDHHomeDef& H : FDHHomeList::Get().Homes)
		{
			if (Store && Store->OwnsHome(H.Id))
			{
				Add(TEXT("Homes"), Homes, H.Id, H.Name, H.Text).bInUse = true;
			}
		}
		// what can still be put up first, and by the shelves of the shop
		for (int32 K = 0; Store && K < int32(EDHFurnishKind::Num); ++K)
		{
			for (const FDHFurnitureDef& D : FDHFurnitureList::Get().Pieces)
			{
				if (int32(D.Category) == K && Store->Free(D.Id) > 0)
				{
					Add(FName(TEXT("Furniture"), K + 1), UDHFurnishings::KindName(EDHFurnishKind(K)), D.Id, D.Name, D.Text).Count = Store->Free(D.Id);
				}
			}
		}
		for (const FDHHomeDef& H : FDHHomeList::Get().Homes)
		{
			if (Store && !Store->OwnsHome(H.Id) && H.Price > 0)
			{
				Add(TEXT("ForSale"), LOCTEXT("ForSale", "Houses for sale"), H.Id, H.Name, H.Text).Count = H.Price;
			}
		}
	}
	else
	{
		const FName Own(TEXT("Own")), Machines(TEXT("Machines"));
		const FText OwnName = LOCTEXT("Own", "On her"), MachinesName = LOCTEXT("Machines", "Machines");
		Add(Own, OwnName, Watch, LOCTEXT("Watch", "The watch"), LOCTEXT("WatchText", "It tells the hour, calls the crew, and keeps the pages of everything you own.")).bInUse = true;
		for (const FDHMachineRecord& R : Mine->Now().Machines)
		{
			if (const FDHMachineDef* D = C.Machine(R.Id))
			{
				Add(Machines, MachinesName, D->Id, D->Name, D->Text);
			}
		}
		for (const FDHMachineRecord& R : Mine->Now().Machines)
		{
			const FDHMachineDef* M = C.Machine(R.Id);
			for (const FDHSlotDef& S : C.Slots)
			{
				for (const FDHPartDef& P : C.Parts)
				{
					if (M && P.Machine == R.Id && P.Slot == S.Id && Mine->HasPart(P.Id))
					{
						Add(FName(*(R.Id.ToString() + TEXT("Parts"))), FText::Format(LOCTEXT("PartsOf", "{0}, components"), M->Name), P.Id, P.Name, P.Text).bInUse = Mine->Fitted(R.Id, S.Id) == P.Id;
					}
				}
			}
		}
	}
	return Out;
}

#undef LOCTEXT_NAMESPACE
