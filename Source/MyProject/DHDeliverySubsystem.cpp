#include "DHDeliverySubsystem.h"

#include "DHAirship.h"
#include "DHBlast.h"
#include "DHCityData.h"
#include "DHCrowdSubsystem.h"
#include "DHHealthComponent.h"
#include "DHHoverVehicle.h"
#include "DHMapSubsystem.h"
#include "DHStreets.h"
#include "DHMech.h"
#include "DHProgress.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"

#define LOCTEXT_NAMESPACE "DHDelivery"

DEFINE_LOG_CATEGORY_STATIC(LogDHDelivery, Log, All);

/** Nearer than this it is simply there; further off it is fetched. cm. */
static constexpr double DHHere = 12000.0;

UDHDeliverySubsystem* UDHDeliverySubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHDeliverySubsystem>() : nullptr;
}

void UDHDeliverySubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	FelledHandle = FDHFeats::OnFelled().AddUObject(this, &UDHDeliverySubsystem::Felled);
	if (UDHMechProgress* M = UDHMechProgress::Get(this))
	{
		RefitHandle = M->OnChanged.AddUObject(this, &UDHDeliverySubsystem::Refit);
	}
}

void UDHDeliverySubsystem::Deinitialize()
{
	FDHFeats::OnFelled().Remove(FelledHandle);
	if (UDHMechProgress* M = UDHMechProgress::Get(this))
	{
		M->OnChanged.Remove(RefitHandle);
	}
	Super::Deinitialize();
}

FName UDHDeliverySubsystem::IdOf(const AActor* Machine) const
{
	for (const TPair<FName, TWeakObjectPtr<APawn>>& P : Out)
	{
		if (Machine && P.Value.Get() == Machine)
		{
			return P.Key;
		}
	}
	return NAME_None;
}

EDHMachineState UDHDeliverySubsystem::StateOf(FName Id) const
{
	const UDHMechProgress* Mine = UDHMechProgress::Get(this);
	const FDHMachineRecord* R = Mine ? Mine->Machine(Id) : nullptr;
	if (!R)
	{
		return EDHMachineState::None;
	}
	// one that has been sent out all the same is not in the workshop
	if (R->Repair > 0.f && !Live(Id))
	{
		return EDHMachineState::Broken;
	}
	if (Coming.ContainsByPredicate([Id](const FComing& C) { return C.Id == Id; }))
	{
		return EDHMachineState::Coming;
	}
	if (const APawn* P = Live(Id))
	{
		const ADHMech* M = Cast<ADHMech>(P);
		const ADHHoverVehicle* V = Cast<ADHHoverVehicle>(P);
		return P->IsPlayerControlled() ? EDHMachineState::Aboard : (M && M->bArriving) || (V && V->IsArriving()) ? EDHMachineState::Coming : EDHMachineState::Out;
	}
	return EDHMachineState::Home;
}

FText UDHDeliverySubsystem::Describe(FName Id) const
{
	const EDHMachineState S = StateOf(Id);
	if (S == EDHMachineState::Home || S == EDHMachineState::Out)
	{
		if (const FText Why = WhyNotHere(); !Why.IsEmpty())
		{
			return Why;
		}
	}
	switch (S)
	{
	case EDHMachineState::Home: return LOCTEXT("Home", "In the hangar, ready");
	case EDHMachineState::Coming: return LOCTEXT("Coming", "On its way");
	case EDHMachineState::Aboard: return LOCTEXT("Aboard", "You are aboard");
	case EDHMachineState::Broken: return FText::Format(LOCTEXT("Broken", "Being repaired, {0} s"), FMath::CeilToInt(UDHMechProgress::Get(this)->Machine(Id)->Repair));
	case EDHMachineState::Out:
	{
		const APlayerController* P = GetWorld()->GetFirstPlayerController();
		const double D = P && P->GetPawn() ? FVector::Dist(P->GetPawn()->GetActorLocation(), Live(Id)->GetActorLocation()) : 0.0;
		return FText::Format(LOCTEXT("Out", "Standing {0} m away"), FMath::RoundToInt(D / 100.0));
	}
	default: return LOCTEXT("None", "Not yours");
	}
}

// ---------------------------------------------------------------------------------------------- open ground
bool UDHDeliverySubsystem::IsOpenGround(const FVector& At, float Radius, float Height, FVector& Spot, float Steep) const
{
	const UWorld* W = GetWorld();
	const UDHMapSubsystem* Map = UDHMapSubsystem::Get(W);
	const UDHCityData* City = Map ? Map->GetCity() : nullptr;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHOpenGround), false);
	// what falls from the sky here falls on the street or the sand, not on a roof
	const auto Under = [&](double X, double Y, double& Z)
	{
		FHitResult H;
		if (!W->LineTraceSingleByChannel(H, FVector(X, Y, At.Z + 20000.0), FVector(X, Y, At.Z - 8000.0), ECC_Visibility, Q) || H.ImpactNormal.Z < 0.8f)
		{
			return false;
		}
		if (H.GetActor() && H.GetActor()->IsA<APawn>())
		{
			return false;
		}
		Z = H.ImpactPoint.Z;
		double Street;
		return !City || !City->Ground(X, Y, Street) || !Map->InCity(FVector2D(X, Y)) || FMath::Abs(Street - Z) < 90.0;
	};
	double Mid;
	if (!Under(At.X, At.Y, Mid))
	{
		return false;
	}
	for (int32 I = 0; I < 12; ++I)
	{
		const double A = I * UE_DOUBLE_TWO_PI / 12.0, R = Radius * (I % 2 ? 1.0 : 0.55);
		double Z;
		if (!Under(At.X + R * FMath::Cos(A), At.Y + R * FMath::Sin(A), Z) || FMath::Abs(Z - Mid) > R * Steep)
		{
			return false;
		}
	}
	if (City)
	{
		for (int32 I = 0; I < City->Rail.Num(); I += 2)
		{
			if (FVector::DistSquared2D(City->Rail[I], At) < FMath::Square(Radius + 450.0))
			{
				return false;
			}
		}
	}
	Spot = FVector(At.X, At.Y, Mid);
	// lamps, stalls, railings, somebody else's machine
	const float Half = FMath::Max(Height * 0.5f, Radius);
	FCollisionObjectQueryParams All;
	All.AddObjectTypesToQuery(ECC_WorldStatic);
	All.AddObjectTypesToQuery(ECC_WorldDynamic);
	All.AddObjectTypesToQuery(ECC_PhysicsBody);
	const FVector Middle = Spot + FVector(0, 0, Radius * Steep + 60.f + Height * 0.5f);
	TArray<FOverlapResult> Hits;
	W->OverlapMultiByObjectType(Hits, Middle, FQuat::Identity, All, FCollisionShape::MakeBox(FVector(Radius * 0.8f, Radius * 0.8f, Height * 0.5f)), Q);
	for (const FOverlapResult& H : Hits)
	{
		if (H.Component.IsValid() && H.Component->GetCollisionResponseToChannel(ECC_Pawn) == ECR_Block)
		{
			return false;
		}
	}
	for (TActorIterator<APawn> It(const_cast<UWorld*>(W)); It; ++It)
	{
		if ((It->IsA<ADHMech>() || It->IsA<ADHHoverVehicle>() || It->IsPlayerControlled()) && FVector::DistSquared2D(It->GetActorLocation(), Spot) < FMath::Square(Half + It->GetSimpleCollisionRadius() + 500.f))
		{
			return false;
		}
	}
	return true;
}

bool UDHDeliverySubsystem::FindGround(const FDHMachineDef& Def, FVector& Spot, bool& bFar) const
{
	const APlayerController* P = GetWorld()->GetFirstPlayerController();
	const FVector Me = P->GetPawn()->GetActorLocation();
	const double Ahead = FMath::DegreesToRadians(P->GetControlRotation().Yaw);
	bFar = false;
	const UDHMapSubsystem* Map = UDHMapSubsystem::Get(GetWorld());
	const UDHCityData* City = Map ? Map->GetCity() : nullptr;
	// nobody parks in a gateway
	const auto InGate = [City](const FVector& At)
	{
		return City && City->Places.ContainsByPredicate([&At](const FDHCityPlace& Y) { return Y.Kind == EDHPlace::Gate && FVector2D::DistSquared(Y.At, FVector2D(At)) < FMath::Square(7500.0); });
	};
	// first in front of her, then to the sides, then behind; near before far
	for (const double Away : {2600.0, 3400.0, 4400.0, 5600.0, 7000.0, 8800.0})
	{
		for (int32 I = 0; I < 16; ++I)
		{
			const double Turn = Ahead + (I % 2 ? 1 : -1) * ((I + 1) / 2) * UE_DOUBLE_TWO_PI / 16.0 + 0.2;
			const FVector At = Me + FVector(FMath::Cos(Turn), FMath::Sin(Turn), 0.0) * (Away + Def.Radius);
			if (!InGate(At) && IsOpenGround(At, Def.Radius, Def.Height, Spot))
			{
				return true;
			}
		}
	}
	// in the narrow streets: the nearest square, yard or gate
	if (!City || !Map->InCity(FVector2D(Me)))
	{
		return false;
	}
	bFar = true;
	TArray<const FDHCityPlace*> Yards;
	for (const FDHCityPlace& Y : City->Places)
	{
		if (Y.Kind == EDHPlace::Square || Y.Kind == EDHPlace::Gate || Y.Kind == EDHPlace::Garrison)
		{
			Yards.Add(&Y);
		}
	}
	Yards.Sort([&Me](const FDHCityPlace& A, const FDHCityPlace& B) { return FVector2D::DistSquared(A.At, FVector2D(Me)) < FVector2D::DistSquared(B.At, FVector2D(Me)); });
	for (const FDHCityPlace* Y : Yards)
	{
		double Z;
		if (!City->Ground(Y->At.X, Y->At.Y, Z))
		{
			continue;
		}
		for (const double Away : {0.0, 1200.0, 2400.0, 3600.0})
		{
			for (int32 I = 0; I < (Away > 0.0 ? 12 : 1); ++I)
			{
				const double A = I * UE_DOUBLE_TWO_PI / 12.0;
				if (IsOpenGround(FVector(Y->At, Z) + FVector(FMath::Cos(A), FMath::Sin(A), 0.0) * Away, Def.Radius, Def.Height, Spot))
				{
					return true;
				}
			}
		}
	}
	return false;
}

// ---------------------------------------------------------------------------------------------- asking
bool UDHDeliverySubsystem::Call(FName Id, FString& Answer)
{
	bool bDone;
	Answer = Request(Id, bDone).ToString();
	return bDone;
}

FText UDHDeliverySubsystem::WhyNotHere() const
{
	const APlayerController* P = GetWorld()->GetFirstPlayerController();
	return P && P->GetPawn() && ADHAirship::Under(P->GetPawn()) ? LOCTEXT("OnShip", "Nothing can be sent to you aboard the airship.") : FText::GetEmpty();
}

FText UDHDeliverySubsystem::Request(FName Id, bool& bDone)
{
	bDone = false;
	if (const FText Why = WhyNotHere(); !Why.IsEmpty())
	{
		return Why;
	}
	const FDHMachineDef* D = FDHCatalogue::Get().Machine(Id);
	const APlayerController* P = GetWorld()->GetFirstPlayerController();
	UDHMapSubsystem* Map = UDHMapSubsystem::Get(GetWorld());
	if (!D || !P || !P->GetPawn())
	{
		return LOCTEXT("Nobody", "Nobody answers.");
	}
	float Share = 1.f;
	switch (StateOf(Id))
	{
	case EDHMachineState::None: return FText::Format(LOCTEXT("NotYours", "You do not own a {0}."), D->Name);
	case EDHMachineState::Coming: return FText::Format(LOCTEXT("Already", "The {0} is already on its way."), D->Name);
	case EDHMachineState::Aboard: return FText::Format(LOCTEXT("InIt", "You are aboard the {0}."), D->Name);
	case EDHMachineState::Broken: return FText::Format(LOCTEXT("Wrecked", "The {0} is being repaired: {1} seconds more."), D->Name, FMath::CeilToInt(UDHMechProgress::Get(this)->Machine(Id)->Repair));
	case EDHMachineState::Out:
		if (APawn* Old = Live(Id))
		{
			// one that stands in the city, where it cannot be ridden, is brought to her as soon as she calls from outside
			const bool bStuck = UDHStreetsSubsystem::Forbids(Old) && !UDHStreetsSubsystem::ForbidsAt(this, Old->GetClass(), P->GetPawn()->GetActorLocation());
			if (!bStuck && FVector::DistSquared(Old->GetActorLocation(), P->GetPawn()->GetActorLocation()) < DHHere * DHHere)
			{
				if (Map)
				{
					Map->SetGoal(FVector2D(Old->GetActorLocation()), D->Name);
				}
				return FText::Format(LOCTEXT("Near", "The {0} is standing close by. It is marked on your map."), D->Name);
			}
			const UDHHealthComponent* H = Old->FindComponentByClass<UDHHealthComponent>();
			Share = H ? FMath::Clamp(H->Health / FMath::Max(H->MaxHealth, 1.f), 0.4f, 1.f) : 1.f;
		}
		break;
	default: break;
	}
	UClass* Class = D->Class.TryLoadClass<APawn>();
	if (!Class)
	{
		UE_LOG(LogDHDelivery, Error, TEXT("%s has no class at %s"), *Id.ToString(), *D->Class.ToString());
		return LOCTEXT("Nobody", "Nobody answers.");
	}
	Classes.Add(Id, Class);
	FComing C;
	C.Id = Id;
	C.Left = D->Wait;
	C.Share = Share;
	bool bFar = false;
	if (!FindGround(*D, C.Spot, bFar))
	{
		return FText::Format(LOCTEXT("NoRoom", "There is no open ground here for the {0}. Try a square or the open sand."), D->Name);
	}
	if (APawn* Old = Live(Id))
	{
		Old->Destroy();
		Out.Remove(Id);
	}
	Coming.Add(C);
	bDone = true;
	if (Map)
	{
		Map->SetGoal(FVector2D(C.Spot), D->Name);
	}
	if (UDHStreetsSubsystem::ForbidsAt(this, Class, C.Spot))
	{
		return FText::Format(LOCTEXT("OnItsWayCity", "The {0} will stand {1} metres away, marked on your map. In the city it stays parked: call it again outside the gate to ride it."), D->Name, FMath::RoundToInt(FVector::Dist2D(C.Spot, P->GetPawn()->GetActorLocation()) / 100.0));
	}
	return bFar ? FText::Format(LOCTEXT("OnItsWayFar", "The streets are too narrow here. The {0} will land {1} metres away; it is marked on your map."), D->Name, FMath::RoundToInt(FVector::Dist2D(C.Spot, P->GetPawn()->GetActorLocation()) / 100.0))
		: FText::Format(LOCTEXT("OnItsWay", "The {0} is on its way."), D->Name);
}

bool UDHDeliverySubsystem::Send(FName Id, const FVector& Ground, float Yaw)
{
	const FDHMachineDef* D = FDHCatalogue::Get().Machine(Id);
	const UDHMechProgress* Mine = UDHMechProgress::Get(this);
	APawn* Old = Live(Id);
	UClass* Class = D ? D->Class.TryLoadClass<APawn>() : nullptr;
	if (!Class || !Mine || !Mine->Machine(Id) || (Old && Old->IsPlayerControlled()))
	{
		return false;
	}
	Classes.Add(Id, Class);
	Coming.RemoveAll([Id](const FComing& C) { return C.Id == Id; });
	Out.Remove(Id);
	if (Old)
	{
		Old->Destroy();
	}
	FComing C;
	C.Id = Id;
	C.Spot = Ground;
	C.bFacing = true;
	C.Yaw = Yaw;
	Bring(C);
	return Live(Id) != nullptr;
}

// ---------------------------------------------------------------------------------------------- coming
void UDHDeliverySubsystem::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	for (int32 I = Coming.Num() - 1; I >= 0; --I)
	{
		if ((Coming[I].Left -= DeltaSeconds) <= 0.f)
		{
			const FComing What = Coming[I];
			Coming.RemoveAt(I);
			Bring(What);
		}
	}
}

FVector UDHDeliverySubsystem::WayIn(const FVector& Spot, float Radius) const
{
	const UWorld* W = GetWorld();
	const APlayerController* P = W->GetFirstPlayerController();
	const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHWayIn), false);
	const FCollisionShape Ball = FCollisionShape::MakeSphere(FMath::Min(Radius * 0.6f, 300.f));
	const FVector View = P ? P->GetControlRotation().Vector().GetSafeNormal2D() : FVector::ForwardVector;
	const double First = FMath::Atan2(View.Y, View.X) + 0.7;
	// skimming in over the sand; failing that, down over the roofs; failing that, straight down
	for (const bool bLow : {true, false})
	{
		for (int32 I = 0; I < 14; ++I)
		{
			const double A = First + I * UE_DOUBLE_TWO_PI / 14.0;
			const FVector Way(FMath::Cos(A), FMath::Sin(A), 0.0);
			if (!bLow)
			{
				const FVector From = Spot + Way * 20000.0 + FVector(0, 0, 11000);
				if (!W->SweepTestByChannel(From, Spot + FVector(0, 0, 700), FQuat::Identity, ECC_WorldStatic, Ball, Q))
				{
					return From;
				}
				continue;
			}
			FVector Last = Spot + FVector(0, 0, 420), G, N;
			bool bClear = true;
			for (int32 S = 1; S <= 12 && bClear; ++S)
			{
				bClear = FDHStock::Ground(W, FVector(Spot.X, Spot.Y, Last.Z) + Way * (S * 1700.0), G, N, 1800.f, 6000.f) && N.Z > 0.75f;
				const FVector Next = G + FVector(0, 0, 420);
				bClear = bClear && !W->SweepTestByChannel(Last, Next, FQuat::Identity, ECC_WorldStatic, Ball, Q);
				Last = Next;
			}
			if (bClear)
			{
				return Last;
			}
		}
	}
	return Spot + FVector(0, 0, 14000);
}

void UDHDeliverySubsystem::Bring(const FComing& What)
{
	const FDHMachineDef* D = FDHCatalogue::Get().Machine(What.Id);
	UDHMechProgress* Mine = UDHMechProgress::Get(this);
	UClass* Class = Classes.FindRef(What.Id);
	const APlayerController* P = GetWorld()->GetFirstPlayerController();
	if (!D || !Mine || !Class || !P)
	{
		return;
	}
	const FVector Me = P->GetPawn() ? P->GetPawn()->GetActorLocation() : What.Spot;
	const bool bMech = Class->IsChildOf<ADHMech>();
	const FVector From = bMech ? What.Spot + FVector(0, 0, 17000) : WayIn(What.Spot, D->Radius);
	// a mech lands facing her; a vehicle ends up pointing the way it came
	const float Yaw = What.bFacing ? What.Yaw : bMech ? (Me - What.Spot).Rotation().Yaw + 25.f : FVector::DistSquared2D(From, What.Spot) > 1e4 ? (What.Spot - From).Rotation().Yaw : (What.Spot - Me).Rotation().Yaw;
	const FTransform At(FRotator(0, Yaw, 0), From);
	APawn* New = GetWorld()->SpawnActorDeferred<APawn>(Class, At, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	if (!New)
	{
		UE_LOG(LogDHDelivery, Error, TEXT("%s could not be made"), *What.Id.ToString());
		return;
	}
	if (ADHMech* M = Cast<ADHMech>(New))
	{
		M->bArriving = true;
		M->bAIEnabled = false;
		M->Team = 0;
	}
	Mine->Outfit(New, What.Id);
	New->FinishSpawning(At);
	Mine->Outfit(New, What.Id);
	if (UDHHealthComponent* H = New->FindComponentByClass<UDHHealthComponent>())
	{
		H->Health = H->MaxHealth * What.Share;
	}
	if (ADHHoverVehicle* V = Cast<ADHHoverVehicle>(New))
	{
		V->Arrive(What.Spot, Yaw, FMath::Clamp(FVector::Dist(From, What.Spot) / 3400.f, 3.f, 7.f));
	}
	Out.Add(What.Id, New);
	FDHStock::Play(this, TEXT("SW_DH_BoostStart"), What.Spot + FVector(0, 0, 2500), 1.f, bMech ? 0.8f : 1.1f, 40000.f);
	// people make room
	UDHCrowdSubsystem::Noise(this, What.Spot, D->Radius + 900.f);
}

void UDHDeliverySubsystem::Felled(AActor* Victim, AActor*, AController*)
{
	const FName Id = IdOf(Victim);
	if (!Id.IsNone())
	{
		Out.Remove(Id);
		if (UDHMechProgress* M = UDHMechProgress::Get(this))
		{
			M->Broken(Id);
		}
	}
}

void UDHDeliverySubsystem::Refit()
{
	const UDHMechProgress* Mine = UDHMechProgress::Get(this);
	for (const TPair<FName, TWeakObjectPtr<APawn>>& P : Out)
	{
		if (APawn* M = P.Value.Get())
		{
			Mine->Outfit(M, P.Key);
		}
	}
}

#undef LOCTEXT_NAMESPACE
