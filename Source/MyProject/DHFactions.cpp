#include "DHFactions.h"

#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "DHArmsComponent.h"
#include "DHBlast.h"
#include "DHCatalogue.h"
#include "DHCityData.h"
#include "DHCombatComponent.h"
#include "DHFighter.h"
#include "DHGunComponent.h"
#include "DHHealthComponent.h"
#include "DHHoverBrain.h"
#include "DHHoverVehicle.h"
#include "DHMapSubsystem.h"
#include "DHMech.h"
#include "DHMechBrain.h"
#include "DHMechSubsystem.h"
#include "DHProgress.h"
#include "DHTitleSubsystem.h"
#include "DHVitalsComponent.h"
#include "DHWeaponData.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "JsonObjectConverter.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

DEFINE_LOG_CATEGORY_STATIC(LogDHFactions, Log, All);

#define LOCTEXT_NAMESPACE "DHFactions"

// ---------------------------------------------------------------------------------------------- the book
const FDHFactionBook& FDHFactionBook::Get()
{
	static FDHFactionBook B;
	static bool bRead = false;
	if (bRead)
	{
		return B;
	}
	bRead = true;
	const TCHAR* File = TEXT("factions.json");
	FDHCatalogue::Read(File, StaticStruct(), &B);
	// the rows of numbers
	FString Text;
	TSharedPtr<FJsonObject> Json;
	if (FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("DragonsHeaven/Data") / File)) && FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Json) && Json.IsValid())
	{
		using FRows = TArray<TSharedPtr<FJsonValue>>;
		const auto Number = [](const FRows& R, int32 I) { return R.IsValidIndex(I) ? R[I]->AsNumber() : 0.0; };
		const auto Pieces = [&Number](const FJsonObject& O, TArray<FDHPiece>& Out)
		{
			const FRows* Rows;
			if (O.TryGetArrayField(TEXT("pieces"), Rows))
			{
				for (const TSharedPtr<FJsonValue>& V : *Rows)
				{
					const FRows& R = V->AsArray();
					Out.Add({R[0]->AsString(), FVector2D(Number(R, 1), Number(R, 2)), float(Number(R, 3))});
				}
			}
		};
		const auto Posts = [&Number](const FJsonObject& O, const TCHAR* Name, TArray<FDHPost>& Out)
		{
			const FRows* Rows;
			if (O.TryGetArrayField(Name, Rows) && Rows->Num() > 0)
			{
				const bool bOne = (*Rows)[0]->Type == EJson::Number;		// a single place needs no second pair of brackets
				for (int32 I = 0; I < (bOne ? 1 : Rows->Num()); ++I)
				{
					const FRows& R = bOne ? *Rows : (*Rows)[I]->AsArray();
					Out.Add({FVector(Number(R, 0), Number(R, 1), Number(R, 2)), float(Number(R, 3)), float(Number(R, 4))});
				}
			}
		};
		const FRows* Camps;
		if (Json->TryGetArrayField(TEXT("camps"), Camps))
		{
			for (int32 I = 0; I < B.Camps.Num() && I < Camps->Num(); ++I)
			{
				const FJsonObject& O = *(*Camps)[I]->AsObject();
				Pieces(O, B.Camps[I].Pieces);
				Posts(O, TEXT("posts"), B.Camps[I].Posts);
				Posts(O, TEXT("high"), B.Camps[I].High);
				Posts(O, TEXT("parks"), B.Camps[I].Parks);
				Posts(O, TEXT("bossAt"), B.Camps[I].BossAt);
			}
		}
		const FRows* Holds;
		if (Json->TryGetArrayField(TEXT("holds"), Holds))
		{
			for (int32 I = 0; I < B.Holds.Num() && I < Holds->Num(); ++I)
			{
				const FJsonObject& O = *(*Holds)[I]->AsObject();
				Pieces(O, B.Holds[I].Pieces);
				const FRows* At;
				if (O.TryGetArrayField(TEXT("at"), At))
				{
					B.Holds[I].At = FVector2D(Number(*At, 0), Number(*At, 1));
				}
			}
		}
		const TSharedPtr<FJsonObject>* World;
		if (Json->TryGetObjectField(TEXT("world"), World))
		{
			const FRows* W;
			if ((*World)->TryGetArrayField(TEXT("streetWait"), W))
			{
				B.World.StreetWait = FVector2D(Number(*W, 0), Number(*W, 1));
			}
			if ((*World)->TryGetArrayField(TEXT("wildWait"), W))
			{
				B.World.WildWait = FVector2D(Number(*W, 0), Number(*W, 1));
			}
		}
	}
	// a name written wrongly would show up much later, as a camp with nobody in it
	for (const FDHUnitDef& U : B.Units)
	{
		UE_CLOG(!B.Faction(U.Faction), LogDHFactions, Error, TEXT("%s belongs to %s, which is no faction"), *U.Id.ToString(), *U.Faction.ToString());
	}
	for (const FDHGroupDef& G : B.Groups)
	{
		UE_CLOG(!B.Faction(G.Faction), LogDHFactions, Error, TEXT("The group %s belongs to %s, which is no faction"), *G.Id.ToString(), *G.Faction.ToString());
		for (const FDHGroupLine& L : G.Units)
		{
			UE_CLOG(!B.Unit(L.Id), LogDHFactions, Error, TEXT("The group %s has %s in it, which is nobody"), *G.Id.ToString(), *L.Id.ToString());
		}
	}
	const auto Known = [](FName Group, FName Where) { UE_CLOG(!Group.IsNone() && !B.Group(Group), LogDHFactions, Error, TEXT("%s wants the group %s, which is not there"), *Where.ToString(), *Group.ToString()); };
	for (const FDHCampDef& C : B.Camps)
	{
		for (const FName G : C.Groups)
		{
			Known(G, C.Id);
		}
		Known(C.Parked, C.Id);
		Known(C.Boss, C.Id);
	}
	for (const FDHHoldDef& H : B.Holds)
	{
		Known(H.Group, H.Id);
	}
	return B;
}

bool FDHForce::IsAlert() const
{
	for (const FDHForceMember& M : Members)
	{
		const APawn* P = M.bDead ? nullptr : M.Live.Get();
		if (const ADHFighter* F = Cast<ADHFighter>(P))
		{
			if (F->Brain->IsAlert())
			{
				return true;
			}
		}
		else if (const ADHHoverVehicle* V = Cast<ADHHoverVehicle>(P))
		{
			if (V->Brain->IsAwake())
			{
				return true;
			}
		}
		else if (const ADHMech* W = Cast<ADHMech>(P))
		{
			if (W->Brain && W->Brain->GetEnemy())
			{
				return true;
			}
		}
	}
	return false;
}

// ---------------------------------------------------------------------------------------------- life cycle
UDHForceSubsystem* UDHForceSubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHForceSubsystem>() : nullptr;
}

void UDHForceSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	FelledHandle = FDHFeats::OnFelled().AddUObject(this, &UDHForceSubsystem::Felled);
}

void UDHForceSubsystem::Deinitialize()
{
	FDHFeats::OnFelled().Remove(FelledHandle);
	Forces.Reset();
	Super::Deinitialize();
}

int32 UDHForceSubsystem::Place(FName Group, const FDHForceOrder& Order)
{
	const FDHGroupDef* G = FDHFactionBook::Get().Group(Group);
	if (!G)
	{
		UE_LOG(LogDHFactions, Warning, TEXT("There is no group %s"), *Group.ToString());
		return 0;
	}
	FDHForce& F = Forces.AddDefaulted_GetRef();
	F.Id = Next++;
	F.Group = Group;
	F.Faction = G->Faction;
	F.Order = Order;
	FRandomStream& Dice = F.Order.Dice;
	const bool bFile = G->Shape == TEXT("File");
	// how many of each is drawn first, so that whoever hands out the posts can reckon with the same numbers
	TArray<int32> Count;
	for (const FDHGroupLine& L : G->Units)
	{
		Count.Add(Dice.RandRange(L.Least, L.Most));
	}
	for (const FDHGroupLine& L : G->Machines)
	{
		Count.Add(Dice.RandRange(L.Least, L.Most));
	}
	int32 Line = 0;
	const auto Add = [&](const FDHGroupLine& L, bool bMachine)
	{
		for (int32 N = Count[Line++]; N > 0; --N)
		{
			FDHForceMember& M = F.Members.AddDefaulted_GetRef();
			const int32 I = F.Members.Num() - 1;
			M.Id = L.Id;
			M.Crew = L.Crew;
			M.bMachine = bMachine;
			M.Health = bMachine ? L.Health : 1.f;
			// behind the first: two files, or one here and one there
			M.Station = I == 0 ? FVector2D::ZeroVector : bFile ? FVector2D(-230.f * ((I + 1) / 2), I % 2 ? -140.f : 140.f) : FVector2D(-Dice.FRandRange(120.f, 420.f), Dice.FRandRange(-330.f, 330.f));
			M.Station *= bMachine ? 5.f : 1.f;
			if (Order.Posts.IsValidIndex(I))
			{
				M.At = Order.Posts[I].At;
				M.Yaw = Order.Posts[I].Yaw;
				M.Beat = Order.Posts[I].Beat;
			}
			else
			{
				const FVector Off = Order.Route.Num() > 0 || I == 0 ? FRotator(0, Order.Yaw, 0).RotateVector(FVector(M.Station, 0)) : bMachine ? FRotator(0, Order.Yaw, 0).RotateVector(FVector(-700.f * ((I + 1) / 2), (I % 2 ? -1300.f : 1300.f) * ((I + 1) / 2), 0.)) : FRotator(0, Dice.FRandRange(0.f, 360.f), 0).Vector() * Dice.FRandRange(180.f, 420.f);
				M.At = Order.At + Off;
				M.Yaw = Order.Route.Num() > 0 ? Order.Yaw : Off.IsNearlyZero() ? Order.Yaw : (bMachine ? Order.Yaw : (-Off).Rotation().Yaw + Dice.FRandRange(-40.f, 40.f));
				M.Beat = Order.Beat;
			}
		}
	};
	for (const FDHGroupLine& L : G->Units)
	{
		Add(L, false);
	}
	for (const FDHGroupLine& L : G->Machines)
	{
		Add(L, true);
	}
	return F.Id;
}

int32 UDHForceSubsystem::PlaceThese(FName Faction, const TArray<FDHForceMember>& Members, const FVector& At)
{
	FDHForce& F = Forces.AddDefaulted_GetRef();
	F.Id = Next++;
	F.Group = TEXT("Convoy");
	F.Faction = Faction;
	F.Members = Members;
	F.Order.At = At;
	F.Order.Range = 90000.f;
	return F.Id;
}

void UDHForceSubsystem::Dismiss(int32 Id, bool bNow)
{
	for (int32 I = 0; I < Forces.Num(); ++I)
	{
		if (Forces[I].Id == Id)
		{
			Forces[I].bDone = true;
			if (bNow)
			{
				for (FDHForceMember& M : Forces[I].Members)
				{
					Sleep(M);
				}
				Forces.RemoveAtSwap(I);
			}
			return;
		}
	}
}

FVector UDHForceSubsystem::Middle(int32 Id) const
{
	const FDHForce* F = Find(Id);
	if (!F)
	{
		return FVector::ZeroVector;
	}
	FVector Sum = FVector::ZeroVector;
	int32 N = 0;
	for (const FDHForceMember& M : F->Members)
	{
		if (!M.bDead)
		{
			Sum += M.Live.IsValid() ? M.Live->GetActorLocation() : M.At;
			++N;
		}
	}
	return N ? Sum / N : F->Order.At;
}

// ---------------------------------------------------------------------------------------------- one by one
UClass* UDHForceSubsystem::MachineClass(FName Id)
{
	if (const FDHMachineDef* D = FDHCatalogue::Get().Machine(Id))
	{
		return D->Class.TryLoadClass<APawn>();
	}
	const FString N = Id.ToString();
	return LoadClass<ADHMech>(nullptr, *FString::Printf(TEXT("/Game/DragonsHeaven/Mecha/%s/BP_DH_%s.BP_DH_%s_C"), *N, *N, *N));
}

USkeletalMesh* UDHForceSubsystem::BodyOf(const FDHUnitDef& U, int32 Who)
{
	TArray<FString> Bodies;
	U.Body.ParseIntoArray(Bodies, TEXT(","));
	if (Bodies.IsEmpty())
	{
		return nullptr;
	}
	const FString& N = Bodies[(Who & MAX_int32) % Bodies.Num()];
	return LoadObject<USkeletalMesh>(nullptr, *FString::Printf(TEXT("/Game/DragonsHeaven/Characters/%s/SK_%s.SK_%s"), *N, *N, *N));
}

const ACharacter* UDHForceSubsystem::ModelOf(const UWorld* W)
{
	const UDHMechSubsystem* Mech = W->GetSubsystem<UDHMechSubsystem>();
	const UClass* Pilot = Mech ? Mech->PilotClass.LoadSynchronous() : nullptr;
	return Pilot ? Cast<ACharacter>(Pilot->GetDefaultObject()) : nullptr;
}

ADHFighter* UDHForceSubsystem::Spawn(FName Unit, const FVector& Ground, float Yaw, int32 Who)
{
	UWorld* W = GetWorld();
	const FDHFactionBook& Book = FDHFactionBook::Get();
	const FDHUnitDef* U = Book.Unit(Unit);
	const FDHFactionDef* Side = U ? Book.Faction(U->Faction) : nullptr;
	if (!Side)
	{
		return nullptr;
	}
	const FTransform T(FRotator(0, Yaw, 0), Ground + FVector(0, 0, 90.f));
	ADHFighter* F = W->SpawnActorDeferred<ADHFighter>(ADHFighter::StaticClass(), T, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn);
	if (!F)
	{
		return nullptr;
	}
	// everybody is built on the Avocet's skeleton: they take her clips and wear a body of their own
	F->DressAs(ModelOf(W), BodyOf(*U, Who));
	F->DisplayName = U->Name;
	F->Unit = Unit;
	F->Marks = U->Marks;
	F->Xp = U->Xp;
	F->Combat->BodyTime = 16.f;
	F->Vitals->Team = Side->Team;
	F->Vitals->Poise = U->Poise;
	F->Vitals->MaxHealth = U->Health;
	for (const FString& N : U->Weapons)
	{
		if (UDHWeaponData* D = LoadObject<UDHWeaponData>(nullptr, *FString::Printf(TEXT("/Game/DragonsHeaven/Weapons/%s/DA_%s.DA_%s"), *N, *N, *N)))
		{
			F->Arms->Carried.Add(D);
		}
		else
		{
			UE_LOG(LogDHFactions, Error, TEXT("%s should carry %s, which is not there"), *Unit.ToString(), *N);
		}
	}
	F->Gun->Harm = U->Damage;
	UDHFighterBrain* B = F->Brain;
	B->SightRange = U->Sight;
	B->ChaseRange = U->Chase;
	B->RunSpeed = U->Run;
	B->Courage = U->Courage;
	B->Patience = U->Patience;
	B->Guard = U->Guard;
	B->Dodge = U->Dodge;
	B->Heavy = U->Heavy;
	B->Together = U->Together;
	B->Shooting = U->Shooting;
	B->Role = U->Role;
	B->SetManner(U->Style);
	F->Vitals->Rank = U->Rank;
	F->Vitals->BalanceMax = U->Balance;
	F->Vitals->Shell = U->Wear;
	F->FinishSpawning(T);
	F->Vitals->SetMaxHealth(U->Health, true);
	return F;
}

APawn* UDHForceSubsystem::SpawnMachine(FName Machine, FName Crew, uint8 Team, const FVector& Ground, float Yaw, float Health)
{
	UClass* Kind = MachineClass(Machine);
	if (!Kind)
	{
		UE_LOG(LogDHFactions, Warning, TEXT("There is no machine %s"), *Machine.ToString());
		return nullptr;
	}
	const bool bMech = Kind->IsChildOf(ADHMech::StaticClass());
	const float Up = bMech ? Kind->GetDefaultObject<ADHMech>()->GetSimpleCollisionHalfHeight() + 40.f : 250.f;
	const FTransform T(FRotator(0, Yaw, 0), Ground + FVector(0, 0, Up));
	APawn* P = GetWorld()->SpawnActorDeferred<APawn>(Kind, T, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn);
	UDHHealthComponent* Hp = nullptr;
	if (ADHMech* M = Cast<ADHMech>(P))
	{
		M->Team = Team;
		M->bAIEnabled = true;
		Hp = M->Health;
	}
	else if (ADHHoverVehicle* V = Cast<ADHHoverVehicle>(P))
	{
		V->Team = Team;
		V->bAIEnabled = true;
		Hp = V->Health;
	}
	if (Hp)
	{
		Hp->MaxHealth *= FMath::Max(Health, 0.05f);
	}
	if (P)
	{
		P->FinishSpawning(T);
	}
	if (ADHHoverVehicle* V = Cast<ADHHoverVehicle>(P))
	{
		if (const FDHUnitDef* U = FDHFactionBook::Get().Unit(Crew))
		{
			V->Man(ModelOf(GetWorld()), BodyOf(*U));
		}
	}
	return P;
}

bool UDHForceSubsystem::Feet(const FDHForce& F, const FVector& At, FVector& Out) const
{
	FVector N;
	if (F.Order.bCity)
	{
		const UDHMapSubsystem* Map = UDHMapSubsystem::Get(GetWorld());
		double Z;
		if (!Map || !Map->GetCity() || !Map->GetCity()->Ground(At.X, At.Y, Z))
		{
			return false;
		}
		return FDHStock::Ground(GetWorld(), FVector(At.X, At.Y, Z), Out, N, 110.f, 400.f);
	}
	// up on a tower the post says how high; everybody else stands on the sand, wherever that is
	return FDHStock::Ground(GetWorld(), At, Out, N, 120.f, 500.f) || FDHStock::Ground(GetWorld(), At, Out, N, 12000.f, 20000.f);
}

bool UDHForceSubsystem::Wake(FDHForce& F, FDHForceMember& M)
{
	FVector G;
	bool bFound = Feet(F, M.At, G);
	// the place drawn for them may lie in a wall or a fountain: then the nearest one where a body can stand, or beside the first of them.
	// Somebody who never appears could never be beaten, and the work would have no end.
	for (int32 K = 0; !bFound && K < 40; ++K)
	{
		const FVector Off = FRotator(0, K * 45.f + (K / 8) * 22.f, 0).Vector() * (120.f + 160.f * (K / 8)) * (M.bMachine ? 3.f : 1.f);
		bFound = Feet(F, M.At + Off, G);
	}
	if (!bFound && !Feet(F, F.Order.At, G))
	{
		return false;
	}
	M.At = G;
	M.bOut = true;
	const FDHFactionDef* Side = FDHFactionBook::Get().Faction(F.Faction);
	const FVector Home = F.Order.At;
	if (M.bMachine)
	{
		APawn* P = SpawnMachine(M.Id, M.Crew, Side ? Side->Team : 1, G, M.Yaw, M.Health);
		M.Live = P;
		if (ADHHoverVehicle* V = Cast<ADHHoverVehicle>(P))
		{
			V->Brain->Home = F.Order.Route.Num() ? F.Order.Route[0] : G;
			V->Brain->Roam = F.Order.Route.Num() ? 6000.f : F.Order.Beat;
			V->Brain->Awareness = F.Order.bHunts ? 40000.f : 13000.f;
		}
		else if (ADHMech* W = Cast<ADHMech>(P); W && W->Brain)
		{
			W->Brain->Awareness = F.Order.bHunts ? 60000.f : 22000.f;
		}
		return P != nullptr;
	}
	ADHFighter* Who = Spawn(M.Id, G, M.Yaw);
	M.Live = Who;
	if (!Who)
	{
		return false;
	}
	if (M.Health < 1.f)
	{
		Who->Vitals->Health = FMath::Max(Who->Vitals->MaxHealth * M.Health, 1.f);
	}
	UDHFighterBrain* B = Who->Brain;
	B->Squad = F.Id;
	B->Post = G + FVector(0, 0, 87.f);
	B->PostYaw = M.Yaw;
	B->bPosted = true;
	B->Beat = M.Beat;
	B->Leash = F.Order.bHunts ? 60000.f : F.Order.Leash;
	B->Station = M.Station;
	if (F.Order.bHunts)
	{
		B->SightRange = B->ChaseRange = FMath::Max(B->ChaseRange, 16000.f);
	}
	return true;
}

void UDHForceSubsystem::Sleep(FDHForceMember& M)
{
	APawn* P = M.Live.Get();
	M.bOut = false;
	M.Live.Reset();
	if (!P || M.bDead)
	{
		return;
	}
	if (P->IsPlayerControlled())
	{
		return;		// the player has taken it
	}
	M.Yaw = P->GetActorRotation().Yaw;
	if (const ADHFighter* F = Cast<ADHFighter>(P))
	{
		M.Health = F->Vitals->GetFraction();
	}
	P->Destroy();
}

void UDHForceSubsystem::Lead(FDHForce& F)
{
	if (F.Order.Route.IsEmpty())
	{
		return;
	}
	// the first still standing walks the round, the others go with him
	ADHFighter* First = nullptr;
	for (FDHForceMember& M : F.Members)
	{
		ADHFighter* Who = M.bDead ? nullptr : Cast<ADHFighter>(M.Live.Get());
		if (!Who)
		{
			continue;
		}
		if (!First)
		{
			First = Who;
			if (Who->Brain->Route.IsEmpty())
			{
				Who->Brain->Route = F.Order.Route;
				Who->Brain->Leader = nullptr;
			}
		}
		else if (Who->Brain->Leader != First)
		{
			Who->Brain->Route.Reset();
			Who->Brain->Leader = First;
		}
	}
}

// ---------------------------------------------------------------------------------------------- all together
void UDHForceSubsystem::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	SinceTurn += DeltaSeconds;
	if (SinceTurn < 0.12f || UDHTitleSubsystem::IsUp(GetWorld()))
	{
		return;
	}
	SinceTurn = 0.f;
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Me = PC ? PC->GetPawn() : nullptr;
	if (!Me)
	{
		return;
	}
	const FVector At = Me->GetActorLocation();
	int32 People = 0;
	for (const FDHForce& F : Forces)
	{
		for (const FDHForceMember& M : F.Members)
		{
			People += !M.bMachine && !M.bDead && M.Live.IsValid() ? 1 : 0;
		}
	}
	// nobody all at once: one comes to life at a time
	bool bWoken = false;
	for (int32 I = Forces.Num() - 1; I >= 0; --I)
	{
		FDHForce& F = Forces[I];
		const float Away = FVector::Dist2D(At, F.bAwake ? Middle(F.Id) : F.Order.At);
		if (F.bDone && (!F.bAwake || Away > 9000.f))
		{
			for (FDHForceMember& M : F.Members)
			{
				Sleep(M);
			}
			Forces.RemoveAtSwap(I);
			continue;
		}
		if (F.bAwake && Away > F.Order.Range * 1.35f)
		{
			F.bAwake = false;
			for (FDHForceMember& M : F.Members)
			{
				Sleep(M);
			}
			continue;
		}
		if (!F.bAwake && Away < F.Order.Range && !F.bCleared)
		{
			F.bAwake = true;
		}
		if (!F.bAwake)
		{
			continue;
		}
		for (FDHForceMember& M : F.Members)
		{
			if (M.bOut && !M.bDead && !M.Live.IsValid())
			{
				// fallen out of the world, or cleared away by a test
				M.bDead = true;
			}
			if (!bWoken && !M.bOut && !M.bDead && (M.bMachine || People < MostPeople))
			{
				bWoken = Wake(F, M);
			}
			// far away nobody needs to think sixty times a second
			if (ADHFighter* Who = M.bDead ? nullptr : Cast<ADHFighter>(M.Live.Get()))
			{
				const float D = FVector::Dist(At, Who->GetActorLocation());
				Who->Brain->SetComponentTickInterval(D > 12000.f && !Who->Brain->GetEnemy() ? 0.1f : 0.f);
				if ((F.Order.bHunts || M.bAngry) && !Who->Brain->IsAlert())
				{
					Who->Brain->Rouse(PC->GetPawn());
				}
			}
		}
		Lead(F);
		if (!F.bCleared && F.Left() == 0)
		{
			F.bCleared = true;
			const int32 Id = F.Id;
			OnCleared.Broadcast(Id);
			return;		// whoever listens may have changed the list
		}
	}
}

void UDHForceSubsystem::Felled(AActor* Victim, AActor* Causer, AController* By)
{
	if (!Victim || Victim->GetWorld() != GetWorld())
	{
		return;
	}
	for (FDHForce& F : Forces)
	{
		for (int32 I = 0; I < F.Members.Num(); ++I)
		{
			FDHForceMember& M = F.Members[I];
			if (M.Live != Victim || M.bDead)
			{
				continue;
			}
			M.bDead = true;
			const FDHFactionBook& Book = FDHFactionBook::Get();
			if (M.bMachine && Book.Unit(M.Crew) && !F.bDone && FMath::FRand() < 0.6f)
			{
				// thrown off, and not pleased
				FDHForceMember Rider;
				Rider.Id = M.Crew;
				Rider.Health = 0.6f;
				Rider.At = Victim->GetActorLocation() + FVector(FMath::VRand().GetSafeNormal2D() * 340.f);
				Rider.Yaw = Victim->GetActorRotation().Yaw;
				Rider.bAngry = true;
				F.Members.Add(Rider);
			}
			return;
		}
	}
}

// ---------------------------------------------------------------------------------------------- tests
int32 UDHForceSubsystem::Test(FName Group, float Away, bool bHunts)
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Me = PC ? PC->GetPawn() : nullptr;
	if (!Me)
	{
		return 0;
	}
	FDHForceOrder O;
	const FRotator View(0, PC->GetControlRotation().Yaw, 0);
	O.At = Me->GetActorLocation() + View.Vector() * Away * 100.f;
	O.Yaw = View.Yaw + 180.f;
	O.bHunts = bHunts;
	O.Dice.Initialize(FMath::Rand());
	const UDHMapSubsystem* Map = UDHMapSubsystem::Get(GetWorld());
	O.bCity = Map && Map->InCity(FVector2D(O.At));
	return Place(Group, O);
}

FString UDHForceSubsystem::Report() const
{
	FString S;
	for (const FDHForce& F : Forces)
	{
		S += FString::Printf(TEXT("%d %s left %d of %d%s%s: "), F.Id, *F.Group.ToString(), F.Left(), F.Members.Num(), F.bAwake ? TEXT(" awake") : TEXT(""), F.IsAlert() ? TEXT(" alert") : TEXT(""));
		for (const FDHForceMember& M : F.Members)
		{
			const ADHFighter* Who = Cast<ADHFighter>(M.Live.Get());
			S += FString::Printf(TEXT("[%s %s %.0f] "), *M.Id.ToString(), M.bDead ? TEXT("dead") : Who ? *Who->Brain->Mood() : M.Live.IsValid() ? TEXT("out") : TEXT("asleep"), Who ? Who->Vitals->Health : M.Health * 100.f);
		}
		S += TEXT("| ");
	}
	return S;
}

void UDHForceSubsystem::Clear()
{
	for (FDHForce& F : Forces)
	{
		for (FDHForceMember& M : F.Members)
		{
			Sleep(M);
		}
	}
	Forces.Reset();
}

#undef LOCTEXT_NAMESPACE
