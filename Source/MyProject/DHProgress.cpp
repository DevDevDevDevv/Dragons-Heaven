#include "DHProgress.h"

#include "DHArmsComponent.h"
#include "DHArsenal.h"
#include "DHAvocet.h"
#include "DHFactions.h"
#include "DHFighter.h"
#include "DHGunComponent.h"
#include "DHHealthComponent.h"
#include "DHHoverVehicle.h"
#include "DHFurnishings.h"
#include "DHFurniture.h"
#include "DHMech.h"
#include "DHTitleSubsystem.h"
#include "DHVitalsComponent.h"
#include "DHWeaponData.h"
#include "EngineUtils.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"

#define LOCTEXT_NAMESPACE "DHProgress"

DEFINE_LOG_CATEGORY_STATIC(LogDHProgress, Log, All);

static TAutoConsoleVariable<int32> CVarDHSave(TEXT("dh.Save"), 1, TEXT("0 begins with an empty record and writes nothing, for tests."));
static TAutoConsoleVariable<FString> CVarDHSaveSlot(TEXT("dh.SaveSlot"), TEXT("DragonsHeaven"), TEXT("The file the game is saved in. Tests of saving take another one, so that the player's own is not touched."));

// ---------------------------------------------------------------------------------------------- feats
FDHFeats::FFelled& FDHFeats::OnFelled()
{
	static FFelled D;
	return D;
}

bool FDHFeats::IsPlayers(const AActor* Causer, const AController* By)
{
	if (By)
	{
		return By->IsPlayerController();
	}
	for (const AActor* A = Causer; A; A = A->GetOwner())
	{
		const APawn* P = Cast<APawn>(A);
		P = P ? P : A->GetInstigator();
		if (P && P->IsPlayerControlled())
		{
			return true;
		}
	}
	return false;
}

// ---------------------------------------------------------------------------------------------- the file
void UDHSaveSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	bKeeps = CVarDHSave.GetValueOnGameThread() != 0;
	Slot = CVarDHSaveSlot.GetValueOnGameThread();
	Slot = Slot.IsEmpty() ? FString(TEXT("DragonsHeaven")) : Slot;
	if (bKeeps && UGameplayStatics::DoesSaveGameExist(Slot, 0))
	{
		Save = Cast<UDHSave>(UGameplayStatics::LoadGameFromSlot(Slot, 0));
		bStored = Save != nullptr;
		if (!bStored)
		{
			UE_LOG(LogDHProgress, Warning, TEXT("The saved game could not be read; a new one begins"));
		}
	}
	if (!Save)
	{
		Fresh();
	}
	// machines and parts that have come into the game since it was saved
	const FDHCatalogue& C = FDHCatalogue::Get();
	for (const FDHPartDef& P : C.Parts)
	{
		if (P.bStart && !Save->Mechs.Parts.Contains(P.Id))
		{
			Save->Mechs.Parts.Add(P.Id, 0);
		}
	}
	for (const FDHMachineDef& M : C.Machines)
	{
		if (M.bStart && !Save->Mechs.Machines.ContainsByPredicate([&M](const FDHMachineRecord& R) { return R.Id == M.Id; }))
		{
			Save->Mechs.Machines.AddDefaulted_GetRef().Id = M.Id;
		}
	}
	Ticker = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateUObject(this, &UDHSaveSubsystem::Tick));
}

void UDHSaveSubsystem::Deinitialize()
{
	FTSTicker::GetCoreTicker().RemoveTicker(Ticker);
	if (Dirty > 0.f || bLate)
	{
		Write();
	}
	Super::Deinitialize();
}

void UDHSaveSubsystem::Fresh()
{
	Save = NewObject<UDHSave>(this);
	const FDHCatalogue& C = FDHCatalogue::Get();
	Save->Player.Marks = C.StartMarks;
	for (const FDHItemDef& I : C.Items)
	{
		if (I.Start > 0)
		{
			Save->Player.Items.Add(I.Id, I.Start);
		}
	}
	for (const FDHPartDef& P : C.Parts)
	{
		if (P.bStart)
		{
			Save->Mechs.Parts.Add(P.Id, 0);
		}
	}
	for (const FDHMachineDef& M : C.Machines)
	{
		if (M.bStart)
		{
			Save->Mechs.Machines.AddDefaulted_GetRef().Id = M.Id;
		}
	}
}

void UDHSaveSubsystem::NewGame()
{
	Fresh();
	Dirty = 0.f;
	bStored = false;
	if (bKeeps)
	{
		UGameplayStatics::DeleteGameInSlot(Slot, 0);
	}
	OnNewGame.Broadcast();
}

void UDHSaveSubsystem::Write()
{
	Dirty = 0.f;
	bLate = false;
	if (!bKeeps)
	{
		return;
	}
	if (UGameplayStatics::SaveGameToSlot(Save, Slot, 0))
	{
		bStored = true;
	}
	else
	{
		UE_LOG(LogDHProgress, Warning, TEXT("The game could not be saved"));
	}
}

bool UDHSaveSubsystem::Tick(float DeltaTime)
{
	const UWorld* W = GetWorld();
	if (Dirty > 0.f && (Dirty += DeltaTime) > 2.f)
	{
		Write();
	}
	if (W && W->HasBegunPlay() && !W->IsPaused() && !UDHTitleSubsystem::IsUp(W) && (Second += DeltaTime) >= 1.f)
	{
		const float Gone = Second;
		Second = 0.f;
		Save->Player.Played += Gone;
		OnSecond.Broadcast(Gone);
	}
	return true;
}

void UDHSaveSubsystem::Tell(const UObject* Context, const FText& Line)
{
	if (UDHSaveSubsystem* S = Of<UDHSaveSubsystem>(Context); S && !Line.IsEmpty())
	{
		S->OnNotice.Broadcast(Line);
	}
}

// ---------------------------------------------------------------------------------------------- the player
void UDHPlayerProgress::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	Book = Collection.InitializeDependency<UDHSaveSubsystem>();
	Book->OnNewGame.AddWeakLambda(this, [this]
	{
		const APlayerController* P = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
		Dress(P ? P->GetPawn() : nullptr);
		if (const ADHAvocet* A = P ? Cast<ADHAvocet>(P->GetPawn()) : nullptr)
		{
			A->Gun->Forget();
		}
		Changed();
	});
	FelledHandle = FDHFeats::OnFelled().AddUObject(this, &UDHPlayerProgress::Felled);
}

void UDHPlayerProgress::Deinitialize()
{
	FDHFeats::OnFelled().Remove(FelledHandle);
	Super::Deinitialize();
}

void UDHPlayerProgress::Changed()
{
	Book->Touch();
	OnChanged.Broadcast();
}

bool UDHPlayerProgress::Give(FName Item, int32 Number)
{
	const FDHItemDef* D = FDHCatalogue::Get().Item(Item);
	const int32 Stack = D ? D->Stack : FDHFurnitureList::Find(Item) ? UDHFurnishings::Most : 0, Have = Count(Item);
	if (!Stack || Have + Number < 0)
	{
		return false;
	}
	TMap<FName, int32>& Items = Book->Data().Player.Items;
	if (const int32 Left = FMath::Min(Have + Number, Stack))
	{
		Items.Add(Item, Left);
	}
	else
	{
		Items.Remove(Item);
	}
	Changed();
	return true;
}

bool UDHPlayerProgress::Pay(int32 Marks)
{
	if (Now().Marks < Marks)
	{
		return false;
	}
	Book->Data().Player.Marks -= Marks;
	Changed();
	return true;
}

void UDHPlayerProgress::Earn(int32 Marks, int32 Xp)
{
	FDHPlayerRecord& R = Book->Data().Player;
	R.Marks += Marks;
	R.Xp += Xp;
	bool bUp = false;
	while (R.Xp >= Step(R.Level))
	{
		R.Xp -= Step(R.Level);
		++R.Level;
		bUp = true;
	}
	if (bUp)
	{
		UDHSaveSubsystem::Tell(this, FText::Format(LOCTEXT("LevelUp", "Level {0}"), R.Level));
		const APlayerController* P = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
		Dress(P ? P->GetPawn() : nullptr);
	}
	Changed();
}

void UDHPlayerProgress::Note(FName Deed, int32 Number)
{
	Book->Data().Player.Tally.FindOrAdd(Deed) += Number;
	Changed();
}

void UDHPlayerProgress::SetRounds(FName Weapon, int32 Number)
{
	// no broadcast: a page that is open is no page one fires from, and whoever buys tells of the marks
	Book->Data().Player.Rounds.Add(Weapon, FMath::Max(Number, 0));
	Book->Later();
}

bool UDHPlayerProgress::GiveWeapon(FName Weapon)
{
	const UDHArsenal* All = UDHArsenal::Get(this);
	UDHWeaponData* D = All ? All->Find(Weapon) : nullptr;
	if (!D || Now().Weapons.Contains(Weapon))
	{
		return false;
	}
	for (TActorIterator<ADHAvocet> It(GetWorld()); It; ++It)
	{
		if (It->Arms->Carried.Contains(D))
		{
			return false;
		}
		It->Arms->Take(D);
	}
	Book->Data().Player.Weapons.Add(Weapon);
	Changed();
	return true;
}

void UDHPlayerProgress::Dress(APawn* Pawn)
{
	const ADHAvocet* A = Cast<ADHAvocet>(Pawn);
	if (!A || !A->Vitals)
	{
		return;
	}
	const int32 First = CastChecked<ADHAvocet>(A->GetArchetype())->Arms->Carried.Num();
	if (A->Arms->Carried.Num() > First + Now().Weapons.Num())
	{
		A->Arms->Leave(First);
	}
	for (const FName& N : Now().Weapons)
	{
		if (UDHWeaponData* D = UDHArsenal::Get(this)->Find(N))
		{
			A->Arms->Take(D);
		}
	}
	const float Most = CastChecked<ADHAvocet>(A->GetArchetype())->Vitals->MaxHealth + HealthAt(Now().Level);
	if (!FMath::IsNearlyEqual(Most, A->Vitals->MaxHealth))
	{
		const float Share = A->Vitals->GetFraction();
		A->Vitals->SetMaxHealth(Most, false);
		A->Vitals->Heal(Most * Share - A->Vitals->Health);
	}
}

FText UDHPlayerProgress::Use(FName Item)
{
	const FDHItemDef* D = FDHCatalogue::Get().Item(Item);
	const APlayerController* P = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	const ADHAvocet* A = P ? Cast<ADHAvocet>(P->GetPawn()) : nullptr;
	if (!D || Count(Item) < 1)
	{
		return LOCTEXT("NoneLeft", "None left.");
	}
	if (!A)
	{
		return LOCTEXT("OnFoot", "Climb out first.");
	}
	if (D->Heal > 0.f)
	{
		if (!A->Vitals->IsAlive() || A->Vitals->GetFraction() > 0.995f)
		{
			return LOCTEXT("Whole", "You are not hurt.");
		}
		A->Vitals->Heal(D->Heal);
	}
	else if (D->bRefill)
	{
		A->Gun->Refill();
	}
	else
	{
		return LOCTEXT("NoUse", "This is for the workshop.");
	}
	Give(Item, -1);
	return FText::GetEmpty();
}

void UDHPlayerProgress::Felled(AActor* Victim, AActor* Causer, AController* By)
{
	if (!Victim || Victim->GetWorld() != GetWorld() || !FDHFeats::IsPlayers(Causer, By))
	{
		return;
	}
	const auto Loot = [this](FName Item, int32 Least, int32 Most, TArray<FText>& Lines)
	{
		const int32 N = FMath::RandRange(Least, Most);
		if (N > 0 && Give(Item, N))
		{
			Lines.Add(FText::Format(LOCTEXT("Got", "{0} {1}"), N, FDHCatalogue::Get().Item(Item)->Name));
		}
	};
	TArray<FText> Lines;
	int32 Marks = 0, Xp = 0;
	if (const ADHMech* M = Cast<ADHMech>(Victim))
	{
		if (M->Team == 0)
		{
			return;
		}
		Note(TEXT("Mechs"));
		for (const FDHMachineDef& D : FDHCatalogue::Get().Machines)
		{
			// what the works want to have seen lying in the sand before they build one
			if (!D.Deed.IsNone() && D.Class.ToString() == M->GetClass()->GetPathName())
			{
				Note(D.Deed);
			}
		}
		Xp = 90 + FMath::RoundToInt(M->Health->MaxHealth * 0.02f);
		Marks = FMath::RandRange(40, 70);
		Loot(TEXT("Plate"), 2, 4, Lines);
		Loot(TEXT("Gear"), 1, 2, Lines);
		Loot(TEXT("Alloy"), 0, 2, Lines);
		Loot(TEXT("Lens"), 0, 1, Lines);
	}
	else if (const ADHHoverVehicle* Car = Cast<ADHHoverVehicle>(Victim))
	{
		if (Car->Team == 0)
		{
			return;
		}
		Note(TEXT("Vehicles"));
		Xp = 60;
		Marks = FMath::RandRange(15, 35);
		Loot(TEXT("Plate"), 1, 3, Lines);
		Loot(TEXT("Gear"), 0, 2, Lines);
	}
	else if (const UDHVitalsComponent* V = UDHVitalsComponent::Of(Victim); V && V->Team != 0)
	{
		Note(TEXT("People"));
		const ADHFighter* Who = Cast<ADHFighter>(Victim);
		const FDHUnitDef* Kind = Who ? FDHFactionBook::Get().Unit(Who->Unit) : nullptr;
		Xp = Kind ? Kind->Xp : 18;
		Marks = Kind ? FMath::RandRange(Kind->Marks / 2, Kind->Marks * 3 / 2) : FMath::RandRange(2, 9);
		if (Kind)
		{
			Note(Kind->Faction);
			Loot(TEXT("Orders"), Kind->bOrders ? 1 : 0, Kind->bOrders ? 1 : 0, Lines);
		}
		Loot(TEXT("Notes"), 0, FMath::RandRange(0, 9) == 0 ? 1 : 0, Lines);
		// a weapon she has none of is worth bending down for
		for (int32 I = 0; Who && Kind && I < Who->Arms->Carried.Num(); ++I)
		{
			const UDHWeaponData* W = Who->Arms->Carried[I];
			if (W && GiveWeapon(FName(*W->GetName().RightChop(3))))
			{
				Lines.Insert(FText::Format(LOCTEXT("Took", "{0}, now yours"), W->DisplayName), 0);
				break;
			}
		}
	}
	else
	{
		return;
	}
	Earn(Marks, Xp);
	Lines.Add(FText::Format(LOCTEXT("Marks", "{0} marks"), Marks));
	UDHSaveSubsystem::Tell(this, FText::Join(INVTEXT(",  "), Lines));
}

// ---------------------------------------------------------------------------------------------- the machines
void UDHMechProgress::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	Book = Collection.InitializeDependency<UDHSaveSubsystem>();
	Book->OnNewGame.AddUObject(this, &UDHMechProgress::Changed);
	SecondHandle = Book->OnSecond.AddUObject(this, &UDHMechProgress::Pass);
}

void UDHMechProgress::Deinitialize()
{
	Super::Deinitialize();
}

void UDHMechProgress::Changed()
{
	Book->Touch();
	OnChanged.Broadcast();
}

void UDHMechProgress::Pass(float Seconds)
{
	const FDHCatalogue& C = FDHCatalogue::Get();
	FDHMechRecord& R = Book->Data().Mechs;
	for (FDHMachineRecord& M : R.Machines)
	{
		if (M.Repair > 0.f && (M.Repair -= Seconds) <= 0.f)
		{
			M.Repair = 0.f;
			if (const FDHMachineDef* D = C.Machine(M.Id))
			{
				UDHSaveSubsystem::Tell(this, FText::Format(LOCTEXT("Mended", "The {0} is repaired and can be called."), D->Name));
			}
			Changed();
		}
	}
	if (!R.Building.IsNone() && (R.BuildLeft -= Seconds) <= 0.f)
	{
		const FName Done = R.Building;
		R.Building = NAME_None;
		R.BuildLeft = 0.f;
		R.Parts.Add(Done, 0);
		if (const FDHPartDef* P = C.Part(Done))
		{
			UDHSaveSubsystem::Tell(this, FText::Format(LOCTEXT("Built", "{0}: built, and ready to be fitted."), P->Name));
		}
		Changed();
	}
}

void UDHMechProgress::Grant(FName Id)
{
	const FDHMachineDef* D = FDHCatalogue::Get().Machine(Id);
	if (D && !Owns(Id))
	{
		Book->Data().Mechs.Machines.AddDefaulted_GetRef().Id = Id;
		UDHSaveSubsystem::Tell(this, FText::Format(LOCTEXT("Granted", "The {0} is yours."), D->Name));
		Changed();
	}
}

FText UDHMechProgress::WhyNotAcquire(FName Id) const
{
	const FDHCatalogue& C = FDHCatalogue::Get();
	const FDHMachineDef* D = C.Machine(Id);
	const UDHPlayerProgress* Me = GetGameInstance()->GetSubsystem<UDHPlayerProgress>();
	if (!D || !Me || Owns(Id))
	{
		return LOCTEXT("Have", "You have it.");
	}
	if (!D->Deed.IsNone() && Me->Deeds(D->Deed) < 1)
	{
		return D->DeedText;
	}
	if (Me->Now().Marks < D->Marks)
	{
		return FText::Format(LOCTEXT("NeedMarks", "Needs {0} marks."), D->Marks);
	}
	for (const TPair<FName, int32>& N : D->Needs)
	{
		if (Me->Count(N.Key) < N.Value)
		{
			return FText::Format(LOCTEXT("NeedItem", "Needs {0} {1}, you have {2}."), N.Value, C.Item(N.Key) ? C.Item(N.Key)->Name : FText::GetEmpty(), Me->Count(N.Key));
		}
	}
	return FText::GetEmpty();
}

bool UDHMechProgress::Acquire(FName Id)
{
	if (!WhyNotAcquire(Id).IsEmpty())
	{
		return false;
	}
	const FDHMachineDef* D = FDHCatalogue::Get().Machine(Id);
	UDHPlayerProgress* Me = GetGameInstance()->GetSubsystem<UDHPlayerProgress>();
	Me->Pay(D->Marks);
	for (const TPair<FName, int32>& N : D->Needs)
	{
		Me->Give(N.Key, -N.Value);
	}
	Grant(Id);
	return true;
}

void UDHMechProgress::Broken(FName Id)
{
	const FDHMachineDef* D = FDHCatalogue::Get().Machine(Id);
	if (FDHMachineRecord* M = Edit(Id); M && D)
	{
		M->Repair = D->Repair;
		UDHSaveSubsystem::Tell(this, FText::Format(LOCTEXT("Broken", "The {0} is lost. The crew will have it running again in {1} seconds."), D->Name, FMath::RoundToInt(D->Repair)));
		Changed();
	}
}

bool UDHMechProgress::SlotOpen(const FDHSlotDef& Slot) const
{
	const UDHWorldProgress* W = GetGameInstance()->GetSubsystem<UDHWorldProgress>();
	return Slot.Research.IsNone() || (W && W->Knows(Slot.Research));
}

FName UDHMechProgress::Fitted(FName Id, FName Slot) const
{
	const FDHMachineRecord* M = Machine(Id);
	if (const FName* P = M ? M->Fitted.Find(Slot) : nullptr; P && HasPart(*P))
	{
		return *P;
	}
	const FDHPartDef* First = FDHCatalogue::Get().Parts.FindByPredicate([&](const FDHPartDef& P) { return P.bStart && P.Slot == Slot && P.Machine == Id; });
	return First ? First->Id : NAME_None;
}

FText UDHMechProgress::WhyNotFit(FName Id, FName Part) const
{
	const FDHPartDef* P = FDHCatalogue::Get().Part(Part);
	const FDHSlotDef* S = P ? FDHCatalogue::Get().Slot(P->Slot) : nullptr;
	if (!P || !S || P->Machine != Id || !Owns(Id))
	{
		return LOCTEXT("WrongMachine", "It does not fit this machine.");
	}
	if (P->bAssembly)
	{
		return LOCTEXT("Assembly", "It is a piece of something larger.");
	}
	if (!HasPart(Part))
	{
		return LOCTEXT("NotBuilt", "Not built yet.");
	}
	return SlotOpen(*S) ? FText::GetEmpty() : LOCTEXT("SlotShut", "The machine has no mount for it yet.");
}

bool UDHMechProgress::Fit(FName Id, FName Part)
{
	if (!WhyNotFit(Id, Part).IsEmpty())
	{
		return false;
	}
	Edit(Id)->Fitted.Add(FDHCatalogue::Get().Part(Part)->Slot, Part);
	Changed();
	return true;
}

FText UDHMechProgress::WhyNotBuild(FName Part) const
{
	const FDHCatalogue& C = FDHCatalogue::Get();
	const FDHPartDef* P = C.Part(Part);
	const UDHPlayerProgress* Me = GetGameInstance()->GetSubsystem<UDHPlayerProgress>();
	const UDHWorldProgress* W = GetGameInstance()->GetSubsystem<UDHWorldProgress>();
	if (!P || !Me || !W || HasPart(Part))
	{
		return LOCTEXT("Have", "You have it.");
	}
	if (!W->Knows(P->Research))
	{
		const FDHResearchDef* R = C.Project(P->Research);
		return FText::Format(LOCTEXT("NeedStudy", "Needs research: {0}."), R ? R->Name : FText::GetEmpty());
	}
	for (const FName N : P->Parts)
	{
		if (!HasPart(N))
		{
			return FText::Format(LOCTEXT("NeedPart", "First build: {0}."), C.Part(N) ? C.Part(N)->Name : FText::GetEmpty());
		}
	}
	if (!Now().Building.IsNone())
	{
		return LOCTEXT("Busy", "The workshop is busy.");
	}
	if (Me->Now().Marks < P->Marks)
	{
		return FText::Format(LOCTEXT("NeedMarks", "Needs {0} marks."), P->Marks);
	}
	for (const TPair<FName, int32>& N : P->Needs)
	{
		if (Me->Count(N.Key) < N.Value)
		{
			return FText::Format(LOCTEXT("NeedItem", "Needs {0} {1}, you have {2}."), N.Value, C.Item(N.Key) ? C.Item(N.Key)->Name : FText::GetEmpty(), Me->Count(N.Key));
		}
	}
	return FText::GetEmpty();
}

bool UDHMechProgress::Build(FName Part)
{
	if (!WhyNotBuild(Part).IsEmpty())
	{
		return false;
	}
	const FDHPartDef* P = FDHCatalogue::Get().Part(Part);
	UDHPlayerProgress* Me = GetGameInstance()->GetSubsystem<UDHPlayerProgress>();
	Me->Pay(P->Marks);
	for (const TPair<FName, int32>& N : P->Needs)
	{
		Me->Give(N.Key, -N.Value);
	}
	Book->Data().Mechs.Building = Part;
	Book->Data().Mechs.BuildLeft = P->Build;
	Changed();
	return true;
}

void UDHMechProgress::PriceOfLevel(int32 Level, int32& Marks, int32& Plate, int32& Gear)
{
	const FDHLevelCost& L = FDHCatalogue::Get().LevelUp;
	Marks = L.Marks * Level;
	Plate = L.Plate * Level;
	Gear = L.Gear * Level;
}

FText UDHMechProgress::WhyNotRaise(FName Part) const
{
	const UDHPlayerProgress* Me = GetGameInstance()->GetSubsystem<UDHPlayerProgress>();
	if (!Me || !HasPart(Part))
	{
		return LOCTEXT("NotBuilt", "Not built yet.");
	}
	const FDHPartDef* P = FDHCatalogue::Get().Part(Part);
	if (!P || P->Level.IsEmpty() || LevelOf(Part) >= FDHCatalogue::Get().LevelUp.Most)
	{
		return LOCTEXT("Best", "As good as it gets.");
	}
	int32 Marks, Plate, Gear;
	PriceOfLevel(LevelOf(Part) + 1, Marks, Plate, Gear);
	if (Me->Now().Marks < Marks || Me->Count(TEXT("Plate")) < Plate || Me->Count(TEXT("Gear")) < Gear)
	{
		return FText::Format(LOCTEXT("NeedLevel", "Needs {0} marks, {1} armour plate and {2} drive gear."), Marks, Plate, Gear);
	}
	return FText::GetEmpty();
}

bool UDHMechProgress::Raise(FName Part)
{
	if (!WhyNotRaise(Part).IsEmpty())
	{
		return false;
	}
	int32 Marks, Plate, Gear;
	PriceOfLevel(LevelOf(Part) + 1, Marks, Plate, Gear);
	UDHPlayerProgress* Me = GetGameInstance()->GetSubsystem<UDHPlayerProgress>();
	Me->Pay(Marks);
	Me->Give(TEXT("Plate"), -Plate);
	Me->Give(TEXT("Gear"), -Gear);
	++Book->Data().Mechs.Parts.FindOrAdd(Part);
	Changed();
	return true;
}

void UDHMechProgress::Sum(const FDHMachineRecord& M, const FString& Name, FName Instead, float& Add, float& Mul) const
{
	const FDHCatalogue& C = FDHCatalogue::Get();
	const FDHPartDef* Other = C.Part(Instead);
	Add = Mul = 0.f;
	for (const FDHSlotDef& S : C.Slots)
	{
		const FName Id = Other && Other->Slot == S.Id ? Instead : Fitted(M.Id, S.Id);
		const FDHPartDef* P = SlotOpen(S) ? C.Part(Id) : nullptr;
		if (!P)
		{
			continue;
		}
		for (const FDHEffect& E : P->Effects)
		{
			Add += E.Stat == Name ? E.Add : 0.f;
			Mul += E.Stat == Name ? E.Mul : 0.f;
		}
		const int32 Level = LevelOf(Id);
		for (const FDHEffect& E : P->Level)
		{
			Add += E.Stat == Name ? E.Add * Level : 0.f;
			Mul += E.Stat == Name ? E.Mul * Level : 0.f;
		}
	}
}

/** Finds "MarchSpeed" on a machine, or "Guns.Direct" on one of its components. */
static FNumericProperty* DHFindStat(UObject* Machine, const FString& Name, UObject*& Owner)
{
	FString Part, Field;
	Owner = Machine;
	if (Name.Split(TEXT("."), &Part, &Field))
	{
		Owner = Machine ? Machine->GetDefaultSubobjectByName(FName(*Part)) : nullptr;
	}
	else
	{
		Field = Name;
	}
	return Owner ? FindFProperty<FNumericProperty>(Owner->GetClass(), *Field) : nullptr;
}

static double DHReadStat(const FNumericProperty* P, const UObject* Owner)
{
	const void* At = P->ContainerPtrToValuePtr<void>(Owner);
	return P->IsInteger() ? static_cast<double>(P->GetSignedIntPropertyValue(At)) : P->GetFloatingPointPropertyValue(At);
}

float UDHMechProgress::Stat(FName Id, const FString& Name, FName Instead, bool bBare) const
{
	const FDHMachineDef* D = FDHCatalogue::Get().Machine(Id);
	UClass* K = D ? D->Class.TryLoadClass<AActor>() : nullptr;
	UObject* Owner = nullptr;
	const FNumericProperty* P = K ? DHFindStat(K->GetDefaultObject(), Name, Owner) : nullptr;
	if (!P)
	{
		return 0.f;
	}
	const float Base = DHReadStat(P, Owner);
	const FDHMachineRecord* M = Machine(Id);
	if (!M || bBare)
	{
		return Base;
	}
	float Add, Mul;
	Sum(*M, Name, Instead, Add, Mul);
	return (Base + Add) * (1.f + Mul);
}

void UDHMechProgress::Outfit(AActor* Live, FName Id) const
{
	const FDHMachineRecord* M = Machine(Id);
	if (!Live || !M)
	{
		return;
	}
	// every number any part of this machine can touch, so that taking a part off puts its numbers back
	TSet<FString> Names;
	for (const FDHPartDef& P : FDHCatalogue::Get().Parts)
	{
		if (P.Machine == Id)
		{
			for (const FDHEffect& E : P.Effects) { Names.Add(E.Stat); }
			for (const FDHEffect& E : P.Level) { Names.Add(E.Stat); }
		}
	}
	UDHHealthComponent* Health = Live->FindComponentByClass<UDHHealthComponent>();
	const float Share = Health && Health->MaxHealth > 0.f ? Health->Health / Health->MaxHealth : 1.f;
	for (const FString& N : Names)
	{
		UObject* Owner = nullptr;
		FNumericProperty* P = DHFindStat(Live, N, Owner);
		if (!P)
		{
			UE_LOG(LogDHProgress, Error, TEXT("%s has no number called %s"), *Id.ToString(), *N);
			continue;
		}
		float Add, Mul;
		Sum(*M, N, NAME_None, Add, Mul);
		const double V = (DHReadStat(P, Owner->GetArchetype()) + Add) * (1.0 + Mul);
		void* At = P->ContainerPtrToValuePtr<void>(Owner);
		if (P->IsInteger())
		{
			P->SetIntPropertyValue(At, static_cast<int64>(FMath::Max(FMath::RoundToInt(V), 1)));
		}
		else
		{
			P->SetFloatingPointPropertyValue(At, V);
		}
	}
	if (Health && Health->IsAlive())
	{
		Health->Health = Share * Health->MaxHealth;
	}
	if (ADHMech* Mech = Cast<ADHMech>(Live); Mech && Mech->HasActorBegunPlay())
	{
		const FDHSlotDef* S = FDHCatalogue::Get().Slot(TEXT("Special"));
		const FDHPartDef* P = S && SlotOpen(*S) ? FDHCatalogue::Get().Part(Fitted(Id, S->Id)) : nullptr;
		if (P && P->bDragon)
		{
			Mech->CarryDragon(true);
		}
	}
	Wear(Live, Id);
}

void UDHMechProgress::Wear(AActor* Live, FName Id) const
{
	const ACharacter* Body = Cast<ACharacter>(Live);
	Hang(Body ? Body->GetMesh() : nullptr, Id);
}

void UDHMechProgress::Hang(USkeletalMeshComponent* Mesh, FName Id, FName Instead, TArray<UStaticMeshComponent*>* Hung) const
{
	static const FName Mark(TEXT("Fitted"));
	AActor* Live = Mesh ? Mesh->GetOwner() : nullptr;
	const USkeletalMesh* Asset = Mesh ? Mesh->GetSkeletalMeshAsset() : nullptr;
	if (!Asset)
	{
		return;
	}
	TMap<FName, const FDHPieceDef*> Want;
	for (const FDHSlotDef& S : FDHCatalogue::Get().Slots)
	{
		const FDHPartDef* Other = FDHCatalogue::Get().Part(Instead);
		if (const FDHPartDef* P = Other && Other->Slot == S.Id && Other->Machine == Id ? Other : SlotOpen(S) ? FDHCatalogue::Get().Part(Fitted(Id, S.Id)) : nullptr)
		{
			for (const FDHPieceDef& Q : P->Pieces)
			{
				Want.Add(FName(*Q.Mesh.GetAssetName()), &Q);
			}
		}
	}
	TInlineComponentArray<UStaticMeshComponent*> There(Live);
	for (UStaticMeshComponent* C : There)
	{
		if (C->ComponentHasTag(Mark) && Want.Remove(C->GetStaticMesh() ? C->GetStaticMesh()->GetFName() : NAME_None) == 0)
		{
			C->DestroyComponent();
		}
	}
	const FReferenceSkeleton& Bones = Asset->GetRefSkeleton();
	for (const TPair<FName, const FDHPieceDef*>& W : Want)
	{
		UStaticMesh* Piece = Cast<UStaticMesh>(W.Value->Mesh.TryLoad());
		const int32 Bone = Bones.FindBoneIndex(W.Value->Bone);
		if (!Piece || Bone == INDEX_NONE)
		{
			UE_LOG(LogDHProgress, Error, TEXT("%s cannot be hung on %s"), *W.Key.ToString(), *W.Value->Bone.ToString());
			continue;
		}
		FTransform Rest = FTransform::Identity;
		for (int32 b = Bone; b != INDEX_NONE; b = Bones.GetParentIndex(b))
		{
			Rest = Rest * Bones.GetRefBonePose()[b];
		}
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Live);
		C->ComponentTags.Add(Mark);
		C->SetStaticMesh(Piece);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCanEverAffectNavigation(false);
		C->SetRenderCustomDepth(true);
		C->SetCustomDepthStencilValue(2);
		C->SetupAttachment(Mesh, W.Value->Bone);
		// drawn upright round the bone's head, whichever way the bone itself lies
		C->SetRelativeTransform(FTransform(Rest.GetLocation()).GetRelativeTransform(Rest));
		C->RegisterComponent();
		Live->AddInstanceComponent(C);
		if (Hung)
		{
			Hung->Add(C);
		}
	}
}

// ---------------------------------------------------------------------------------------------- the world
void UDHWorldProgress::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	Book = Collection.InitializeDependency<UDHSaveSubsystem>();
	Book->OnNewGame.AddUObject(this, &UDHWorldProgress::Changed);
	SecondHandle = Book->OnSecond.AddUObject(this, &UDHWorldProgress::Pass);
}

void UDHWorldProgress::Deinitialize()
{
	Super::Deinitialize();
}

void UDHWorldProgress::Changed()
{
	Book->Touch();
	OnChanged.Broadcast();
}

FText UDHWorldProgress::WhyNotStudy(FName Id) const
{
	const FDHCatalogue& C = FDHCatalogue::Get();
	const FDHResearchDef* D = C.Project(Id);
	const UDHPlayerProgress* Me = GetGameInstance()->GetSubsystem<UDHPlayerProgress>();
	if (!D || !Me || Knows(Id))
	{
		return LOCTEXT("Known", "Found out.");
	}
	if (!Now().bResearch)
	{
		return LOCTEXT("NoAccess", "Talk to the head engineer at the House of Design first.");
	}
	for (const FName N : D->Needs)
	{
		if (!Knows(N))
		{
			return FText::Format(LOCTEXT("First", "First: {0}."), C.Project(N) ? C.Project(N)->Name : FText::GetEmpty());
		}
	}
	if (!D->Paper.IsNone() && Me->Count(D->Paper) < 1)
	{
		return FText::Format(LOCTEXT("NeedPaper", "The engineers cannot begin without this: {0}."), C.Item(D->Paper) ? C.Item(D->Paper)->Name : FText::GetEmpty());
	}
	if (!Now().Project.IsNone())
	{
		return LOCTEXT("AtWork", "The engineers are at work on something else.");
	}
	if (Me->Now().Marks < D->Marks || Me->Count(TEXT("Notes")) < D->Notes)
	{
		return FText::Format(LOCTEXT("NeedStudyCost", "Needs {0} marks and {1} field notes."), D->Marks, D->Notes);
	}
	return FText::GetEmpty();
}

bool UDHWorldProgress::Study(FName Id)
{
	if (!WhyNotStudy(Id).IsEmpty())
	{
		return false;
	}
	const FDHResearchDef* D = FDHCatalogue::Get().Project(Id);
	UDHPlayerProgress* Me = GetGameInstance()->GetSubsystem<UDHPlayerProgress>();
	Me->Pay(D->Marks);
	Me->Give(TEXT("Notes"), -D->Notes);
	Edit().Project = Id;
	Edit().ProjectLeft = D->Time;
	Changed();
	return true;
}

void UDHWorldProgress::GrantResearch()
{
	if (!Now().bResearch)
	{
		Edit().bResearch = true;
		UDHSaveSubsystem::Tell(this, LOCTEXT("Access", "The engineers will work for you now."));
		Changed();
	}
}

void UDHWorldProgress::Pass(float Seconds)
{
	FDHWorldRecord& R = Edit();
	if (!R.Project.IsNone() && (R.ProjectLeft -= Seconds) <= 0.f)
	{
		const FName Done = R.Project;
		R.Project = NAME_None;
		R.ProjectLeft = 0.f;
		R.Known.AddUnique(Done);
		if (const FDHResearchDef* D = FDHCatalogue::Get().Project(Done))
		{
			UDHSaveSubsystem::Tell(this, FText::Format(LOCTEXT("Found", "Research finished: {0}."), D->Name));
		}
		OnKnown.Broadcast(Done);
		Changed();
	}
}

#undef LOCTEXT_NAMESPACE
