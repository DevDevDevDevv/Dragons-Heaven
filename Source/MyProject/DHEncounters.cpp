#include "DHEncounters.h"

#include "Components/PointLightComponent.h"
#include "DHBlast.h"
#include "DHCityCell.h"
#include "DHCityData.h"
#include "DHCrowdSubsystem.h"
#include "DHDeliverySubsystem.h"
#include "DHMapSubsystem.h"
#include "DHProgress.h"
#include "DHShipPlan.h"
#include "DHTitleSubsystem.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"

DEFINE_LOG_CATEGORY_STATIC(LogDHEncounters, Log, All);

#define LOCTEXT_NAMESPACE "DHEncounters"

namespace DHWild
{
	/** Metres from which a camp is there to be seen, and from which it is not. */
	constexpr float See = 72000.f, Forget = 84000.f;
	/** A street is only as long as it is. */
	constexpr float SeeStreet = 20000.f, ForgetStreet = 26000.f;
}

UDHEncounterSubsystem* UDHEncounterSubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHEncounterSubsystem>() : nullptr;
}

void UDHEncounterSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	if (UDHForceSubsystem* F = UDHForceSubsystem::Get(this))
	{
		ClearedHandle = F->OnCleared.AddUObject(this, &UDHEncounterSubsystem::ForceCleared);
	}
}

void UDHEncounterSubsystem::Deinitialize()
{
	if (UDHForceSubsystem* F = UDHForceSubsystem::Get(this))
	{
		F->OnCleared.Remove(ClearedHandle);
	}
	Sites.Reset();
	Super::Deinitialize();
}

TSharedPtr<FDHSite> UDHEncounterSubsystem::Find(FName Id) const
{
	const TSharedPtr<FDHSite>* S = Sites.FindByPredicate([Id](const TSharedPtr<FDHSite>& X) { return X->Id == Id; });
	return S ? *S : nullptr;
}

// ---------------------------------------------------------------------------------------------- where
FVector2D UDHEncounterSubsystem::OpenDesert(FRandomStream& Dice, float Near, float Far) const
{
	const UDHMapSubsystem* Map = UDHMapSubsystem::Get(GetWorld());
	const FVector2D Middle = Map && Map->GetCity() ? Map->GetCity()->Center : FVector2D(140000.0, 3000.0);
	const double Edge = UDHMapSubsystem::WorldHalf - 32000.0, Apart = FDHFactionBook::Get().World.Apart * 100.0;
	FVector2D Best = Middle + FVector2D(-Near * 100.0, 0.0);
	double Room = -1.0;
	for (int32 I = 0; I < 40; ++I)
	{
		const double A = Dice.FRandRange(0.f, UE_TWO_PI), R = FMath::Sqrt(FMath::Lerp(double(Near) * Near, double(Far) * Far, double(Dice.FRand()))) * 100.0;
		const FVector2D P = Middle + FVector2D(FMath::Cos(A), FMath::Sin(A)) * R;
		if (FMath::Abs(P.X) > Edge || FMath::Abs(P.Y) > Edge)
		{
			continue;
		}
		// the Empire's airship station keeps its own ground
		if (FVector2D::Distance(FVector2D(FDHShipPlan::Get().StationAt), P) < 60000.0)
		{
			continue;
		}
		double Least = 1.0e9;
		for (const TSharedPtr<FDHSite>& S : Sites)
		{
			Least = FMath::Min(Least, FVector2D::Distance(S->At, P));
		}
		if (Least > Apart)
		{
			return P;
		}
		if (Least > Room)
		{
			Room = Least;
			Best = P;
		}
	}
	return Best;
}

bool UDHEncounterSubsystem::Level(const FVector2D& At, float Radius, FVector& Out) const
{
	const UDHDeliverySubsystem* Ground = UDHDeliverySubsystem::Get(this);
	FVector G, N;
	// the land comes in piece by piece as the player comes nearer
	if (!Ground || !FDHStock::Ground(GetWorld(), FVector(At, 20000.f), G, N, 60000.f, 60000.f))
	{
		return false;
	}
	for (const float Steep : {0.09f, 0.16f, 0.26f})
	{
		for (int32 I = 0; I < 26; ++I)
		{
			const double A = I * 2.39996, R = 1700.0 * FMath::Sqrt(double(I)) * 1.35;
			const FVector2D P = At + FVector2D(FMath::Cos(A), FMath::Sin(A)) * R;
			FVector M;
			if (!FDHStock::Ground(GetWorld(), FVector(P, 20000.f), M, N, 60000.f, 60000.f) || N.Z < 0.94f)
			{
				continue;
			}
			if (Ground->IsOpenGround(M, Radius, 700.f, Out, Steep))
			{
				return true;
			}
		}
	}
	return false;
}

void UDHEncounterSubsystem::Lay()
{
	const UDHWorldProgress* World = UDHWorldProgress::Get(this);
	const UDHMapSubsystem* Map = UDHMapSubsystem::Get(GetWorld());
	const FDHFactionBook& Book = FDHFactionBook::Get();
	if (!World || !Map || !Map->GetCity())
	{
		return;
	}
	const FDHWildDef& W = Book.World;
	const int32 Now = World->Now().Day / FMath::Max(W.Days, 1);
	if (Now == Laid)
	{
		return;
	}
	for (const TSharedPtr<FDHSite>& S : Sites)
	{
		if (S->Camp && S->bBuilt)
		{
			return;		// not while she stands before one of them
		}
	}
	Laid = Now;
	// everybody has moved on, except from where a mission wants them
	for (int32 I = Sites.Num() - 1; I >= 0; --I)
	{
		if (Sites[I]->Camp && !Sites[I]->bMission)
		{
			Unbuild(*Sites[I]);
			Sites.RemoveAt(I);
		}
	}
	FRandomStream Dice(7919 * (Now + 1));
	const auto Some = [&](const TCHAR* Kind, int32 Count, float Near)
	{
		for (int32 I = 0; I < Count; ++I)
		{
			TSharedPtr<FDHSite> S = MakeShared<FDHSite>();
			S->Id = FName(*FString::Printf(TEXT("%s_%d_%d"), Kind, Now, I));
			S->Camp = Book.Camp(Kind);
			S->At = OpenDesert(Dice, Near, W.Far);
			S->Yaw = Dice.FRandRange(-180.f, 180.f);
			S->bFound = World->Now().Found.Contains(S->Id);
			S->bCleared = World->Now().Holds.FindRef(S->Id) == TEXT("Cleared");
			if (S->Camp)
			{
				Sites.Add(S);
			}
		}
	};
	Some(TEXT("Hold"), W.Strongholds, FMath::Max(W.Near, 1400.f));
	Some(TEXT("Depot"), W.Depots, W.EmpireNear);
	Some(TEXT("Post"), W.Posts, W.EmpireNear);
	Some(TEXT("Camp"), W.Camps, W.Near);
	Some(TEXT("Nest"), W.Nests, W.Near * 0.85f);
	for (const FDHHoldDef& H : Book.Holds)
	{
		TSharedPtr<FDHSite> S = Find(H.Id);
		if (!S)
		{
			S = MakeShared<FDHSite>();
			S->Id = H.Id;
			S->Hold = &H;
			S->At = Map->GetCity()->Center + H.At * 100.0;
			S->bFound = World->Now().Found.Contains(H.Id);
			Sites.Add(S);
		}
		// who has been driven out comes back after a while, unless there is somebody to stop them
		const FString Kept = World->Now().Holds.FindRef(H.Id).ToString();
		S->bCleared = Kept.StartsWith(TEXT("Free")) && World->Now().Day - FCString::Atoi(*Kept.RightChop(4)) < W.Days;
	}
}

// ---------------------------------------------------------------------------------------------- putting it up
ADHCityCell* UDHEncounterSubsystem::SetDown(const TArray<FDHPiece>& Pieces, const FVector& Middle, float Yaw, bool bCity, TArray<FVector>* Fires)
{
	ADHCityCell* Cell = GetWorld()->SpawnActor<ADHCityCell>(ADHCityCell::StaticClass(), FTransform(Middle));
	if (!Cell)
	{
		return nullptr;
	}
	TMap<FString, TArray<FTransform>> At;
	for (const FDHPiece& P : Pieces)
	{
		const FVector Flat = Middle + FRotator(0, Yaw, 0).RotateVector(FVector(P.At * 100.0, 0.0));
		FVector G, N;
		bool bGot = false;
		for (int32 Try = 0; Try < (bCity ? 25 : 1) && !bGot; ++Try)
		{
			// in the city a thing may meet a step or a kerb: then the nearest level place is taken
			const FVector Aside = Try == 0 ? FVector::ZeroVector : FRotator(0, Try * 45.f, 0).Vector() * 150.f * ((Try + 7) / 8);
			bGot = FDHStock::Ground(GetWorld(), Flat + Aside, G, N, bCity ? 120.f : 900.f, bCity ? 300.f : 2500.f);
			for (int32 K = 0; bCity && bGot && K < 4; ++K)
			{
				FVector Rim, RimN;
				bGot = N.Z > 0.98f && FDHStock::Ground(GetWorld(), Flat + Aside + FRotator(0, Yaw + P.Yaw + K * 90.f, 0).Vector() * 130.f, Rim, RimN, 120.f, 300.f) && FMath::Abs(Rim.Z - G.Z) < 9.f;
			}
		}
		if (!bGot)
		{
			continue;
		}
		// small things lie with the slope, what is high stands upright
		const bool bLies = P.Mesh.Contains(TEXT("supply")) || P.Mesh.Contains(TEXT("fire")) || P.Mesh.Contains(TEXT("den")) || P.Mesh.Contains(TEXT("spikes")) || P.Mesh.Contains(TEXT("wreck")) || P.Mesh.Contains(TEXT("crate"));
		const FQuat Up = bLies ? FQuat::FindBetweenNormals(FVector::UpVector, N) : FQuat::Identity;
		At.FindOrAdd(P.Mesh).Add(FTransform(Up * FRotator(0, Yaw + P.Yaw, 0).Quaternion(), G));
		if (P.Mesh == TEXT("camp_fire") || P.Mesh == TEXT("gang_den") || P.Mesh == TEXT("post_light"))
		{
			const bool bLamp = P.Mesh == TEXT("post_light");
			UPointLightComponent* L = NewObject<UPointLightComponent>(Cell);
			L->SetMobility(EComponentMobility::Movable);
			L->SetupAttachment(Cell->GetRootComponent());
			L->SetWorldLocation(G + FVector(0, 0, bLamp ? 330.f : 110.f));
			L->SetIntensityUnits(ELightUnits::Candelas);
			L->SetIntensity(bLamp ? 60.f : 34.f);
			L->SetLightColor(bLamp ? FLinearColor(1.f, 0.86f, 0.62f) : FLinearColor(1.f, 0.46f, 0.16f));
			L->SetAttenuationRadius(bLamp ? 1900.f : 1300.f);
			L->SetCastShadows(false);
			L->MaxDrawDistance = 16000.f;
			L->MaxDistanceFadeRange = 3000.f;
			L->RegisterComponent();
			if (Fires && !bLamp)
			{
				Fires->Add(G + FVector(0, 0, 95.f));
			}
		}
	}
	for (const TPair<FString, TArray<FTransform>>& P : At)
	{
		UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/DragonsHeaven/City/Meshes/SM_DH_C_%s.SM_DH_C_%s"), *P.Key, *P.Key));
		if (!M)
		{
			UE_LOG(LogDHEncounters, Error, TEXT("There is no piece %s"), *P.Key);
			continue;
		}
		TArray<float> Tint;
		for (int32 I = 0; I < P.Value.Num(); ++I)
		{
			Tint.Append({1.f, 1.f, 1.f, FMath::Frac(I * 0.37f + P.Key.Len() * 0.11f)});
		}
		Cell->AddBatch(M, P.Value, Tint, 0.f, 3, true, true);
	}
	return Cell;
}

void UDHEncounterSubsystem::Build(FDHSite& S)
{
	S.bBuilt = true;
	S.Fires.Reset();
	S.Things = SetDown(S.Camp ? S.Camp->Pieces : S.Hold->Pieces, S.Ground, S.Yaw, S.Hold != nullptr, &S.Fires);
	if (!S.bCleared && S.Forces.IsEmpty())
	{
		People(S);
	}
}

void UDHEncounterSubsystem::People(FDHSite& S)
{
	UDHForceSubsystem* Force = UDHForceSubsystem::Get(this);
	const FRotator Turned(0, S.Yaw, 0);
	const auto Posts = [&](const TArray<FDHPost>& From, TArray<FDHPost>& Into)
	{
		for (const FDHPost& P : From)
		{
			Into.Add({S.Ground + Turned.RotateVector(P.At * 100.0), P.Yaw + S.Yaw, P.Beat * 100.f});
		}
	};
	const auto Place = [&](FName Group, const FDHForceOrder& O)
	{
		if (const int32 Id = Group.IsNone() ? 0 : Force->Place(Group, O))
		{
			S.Forces.Add(Id);
		}
	};
	FDHForceOrder O;
	O.At = S.Ground;
	O.Yaw = S.Yaw - 90.f;
	O.Dice.Initialize(GetTypeHash(S.Id));
	if (S.Hold)
	{
		O.bCity = true;
		O.Range = 10500.f;
		O.Beat = S.Hold->Radius * 45.f;
		O.Leash = S.Hold->Radius * 100.f + 2500.f;
		Place(S.Hold->Group, O);
		return;
	}
	O.Range = 26000.f;
	O.Beat = 350.f;
	O.Leash = S.Radius() + 4500.f;
	// marksmen and the like go up: whoever comes last in the group's list
	Posts(S.Camp->Posts, O.Posts);
	for (const FName G : S.Camp->Groups)
	{
		if (S.Camp->High.Num() > 0)
		{
			const FDHGroupDef* D = FDHFactionBook::Get().Group(G);
			FRandomStream Same = O.Dice;
			int32 N = 0;
			for (int32 I = 0; D && I < D->Units.Num(); ++I)
			{
				N += Same.RandRange(D->Units[I].Least, D->Units[I].Most);
			}
			TArray<FDHPost> High;
			Posts(S.Camp->High, High);
			for (int32 I = 0; I < High.Num() && N - 1 - I > 1; ++I)
			{
				O.Posts.SetNum(FMath::Max(O.Posts.Num(), N));
				O.Posts[N - 1 - I] = High[I];
			}
		}
		Place(G, O);
	}
	O.Posts.Reset();
	Posts(S.Camp->Parks, O.Posts);
	O.Beat = 5000.f;
	Place(S.Camp->Parked, O);
	O.Posts.Reset();
	Posts(S.Camp->BossAt, O.Posts);
	O.At = O.Posts.Num() ? O.Posts[0].At : S.Ground;
	O.Beat = 1500.f;
	Place(S.Camp->Boss, O);
}

void UDHEncounterSubsystem::Unbuild(FDHSite& S)
{
	if (S.Things.IsValid())
	{
		S.Things->Destroy();
	}
	S.bBuilt = false;
	S.Fires.Reset();
	if (UDHForceSubsystem* F = UDHForceSubsystem::Get(this))
	{
		for (const int32 Id : S.Forces)
		{
			F->Dismiss(Id, true);
		}
	}
	S.Forces.Reset();
}

TSharedPtr<FDHSite> UDHEncounterSubsystem::Raise(FName Id, FName Camp, const FVector2D& At, float Yaw)
{
	Remove(Id);
	const FDHCampDef* D = FDHFactionBook::Get().Camp(Camp);
	if (!D)
	{
		return nullptr;
	}
	TSharedPtr<FDHSite> S = MakeShared<FDHSite>();
	S->Id = Id;
	S->Camp = D;
	S->At = At;
	S->Yaw = Yaw;
	S->bMission = S->bFound = true;
	Sites.Add(S);
	return S;
}

void UDHEncounterSubsystem::Remove(FName Id)
{
	for (int32 I = Sites.Num() - 1; I >= 0; --I)
	{
		if (Sites[I]->Id == Id)
		{
			Unbuild(*Sites[I]);
			Sites.RemoveAt(I);
		}
	}
}

// ---------------------------------------------------------------------------------------------- finished with
void UDHEncounterSubsystem::ForceCleared(int32 Id)
{
	if (Id == StreetForce)
	{
		StreetForce = 0;
		if (UDHPlayerProgress* P = UDHPlayerProgress::Get(this))
		{
			P->Note(TEXT("Scuffles"));
		}
	}
	if (Id == WildForce)
	{
		WildForce = 0;
	}
	for (const TSharedPtr<FDHSite>& Each : Sites)
	{
		if (!Each->Forces.Contains(Id))
		{
			continue;
		}
		const TSharedPtr<FDHSite> S = Each;		// the list may change under it
		const UDHForceSubsystem* F = UDHForceSubsystem::Get(this);
		int32 Left = 0;
		for (const int32 One : S->Forces)
		{
			Left += F->Left(One);
		}
		if (Left == 0 && !S->bCleared)
		{
			Done(*S);
		}
		return;
	}
}

void UDHEncounterSubsystem::Done(FDHSite& S)
{
	S.bCleared = true;
	UDHPlayerProgress* Me = UDHPlayerProgress::Get(this);
	UDHWorldProgress* World = UDHWorldProgress::Get(this);
	const TMap<FName, int32>& Loot = S.Camp ? S.Camp->Loot : S.Hold->Loot;
	TArray<FText> Lines;
	for (const TPair<FName, int32>& L : Loot)
	{
		const FDHItemDef* D = FDHCatalogue::Get().Item(L.Key);
		if (D && Me->Give(L.Key, L.Value))
		{
			Lines.Add(FText::Format(LOCTEXT("Got", "{0} {1}"), L.Value, D->Name));
		}
	}
	Me->Earn(S.Camp ? S.Camp->Marks : S.Hold->Marks, S.Camp ? S.Camp->Xp : S.Hold->Xp);
	Lines.Add(FText::Format(LOCTEXT("Marks", "{0} marks"), S.Camp ? S.Camp->Marks : S.Hold->Marks));
	Me->Note(S.Camp ? (S.Camp->Faction == TEXT("Empire") ? TEXT("Outposts") : TEXT("Camps")) : TEXT("Streets"));
	World->Edit().Holds.Add(S.Id, S.Camp ? FName(TEXT("Cleared")) : FName(*FString::Printf(TEXT("Free%d"), World->Now().Day)));
	World->Changed();
	UDHSaveSubsystem::Tell(this, S.Camp ? FText::Format(LOCTEXT("CampDone", "The {0} is empty. What they had is yours."), FText::FromString(S.Camp->Name.ToString().ToLower().Replace(TEXT("empire"), TEXT("Empire"))))
		: FText::Format(LOCTEXT("HoldDone", "{0} is free of {1}."), FText::FromString(S.Hold->Name.ToString().Left(1).ToUpper() + S.Hold->Name.ToString().RightChop(1)), S.Hold->Gang));
	UDHSaveSubsystem::Tell(this, FText::Join(INVTEXT(",  "), Lines));
	UE_LOG(LogDHEncounters, Log, TEXT("%s is cleared"), *S.Id.ToString());
	OnCleared.Broadcast(S);
}

// ---------------------------------------------------------------------------------------------- who comes along
void UDHEncounterSubsystem::Street(const APawn* Me)
{
	const FDHWildDef& W = FDHFactionBook::Get().World;
	StreetIn = FMath::FRandRange(W.StreetWait.X, W.StreetWait.Y);
	const UDHMapSubsystem* Map = UDHMapSubsystem::Get(GetWorld());
	UDHForceSubsystem* Force = UDHForceSubsystem::Get(this);
	if (StreetForce || W.Street.IsEmpty() || !Map->InCity(FVector2D(Me->GetActorLocation())))
	{
		return;
	}
	// a corner somebody could be leaning at: not in sight, not by the soldiers, not on somebody else's ground
	const UDHCityData* City = Map->GetCity();
	const FVector At = Me->GetActorLocation();
	const FVector Eye = Me->GetPawnViewLocation();
	for (int32 I = 0; I < 60; ++I)
	{
		const FDHCitySpot& S = City->Spots[FMath::RandHelper(City->Spots.Num())];
		const float D = FVector::Dist2D(S.At, At);
		if (D < 4500.f || D > 9000.f || S.bStay || S.Quarter == EDHQuarter::Garrison || FMath::Abs(S.At.Z - At.Z) > 900.f || (S.Kind != EDHSpot::Stand && S.Kind != EDHSpot::Talk))
		{
			continue;
		}
		bool bTheirs = false;
		for (const TSharedPtr<FDHSite>& X : Sites)
		{
			bTheirs |= FVector2D::Distance(X->At, FVector2D(S.At)) < X->Radius() + 2500.0;
		}
		FVector G, N;
		FHitResult H;
		if (bTheirs || !FDHStock::Ground(GetWorld(), S.At, G, N, 110.f, 200.f) || FMath::Abs(G.Z - S.At.Z) > 60.f || !GetWorld()->LineTraceTestByChannel(Eye, S.At + FVector(0, 0, 150.f), ECC_Visibility))
		{
			continue;
		}
		FDHForceOrder O;
		O.At = G;
		O.Yaw = S.Yaw;
		O.bCity = true;
		O.Beat = 260.f;
		O.Range = 14000.f;
		O.Leash = 2600.f;
		O.Dice.Initialize(FMath::Rand());
		StreetForce = Force->Place(W.Street[FMath::RandHelper(W.Street.Num())], O);
		return;
	}
}

void UDHEncounterSubsystem::Wild(const APawn* Me)
{
	const FDHWildDef& W = FDHFactionBook::Get().World;
	WildIn = FMath::FRandRange(W.WildWait.X, W.WildWait.Y);
	const UDHMapSubsystem* Map = UDHMapSubsystem::Get(GetWorld());
	const FVector At = Me->GetActorLocation();
	const double Out = FVector2D::Distance(FVector2D(At), Map->GetCity()->Center);
	if (WildForce || Out < 72000.0)
	{
		return;
	}
	const TArray<FName>& Who = Out > W.EmpireNear * 100.0 && FMath::FRand() < 0.65f ? W.WildFar : W.Wild;
	if (Who.IsEmpty())
	{
		return;
	}
	// over the next dune, crossing the way the player is going
	const FVector Ahead = Me->GetVelocity().SizeSquared2D() > 90000.f ? Me->GetVelocity().GetSafeNormal2D() : FVector(FMath::VRand().GetSafeNormal2D());
	for (int32 I = 0; I < 8; ++I)
	{
		const FVector P = At + Ahead.RotateAngleAxis(FMath::FRandRange(-60.f, 60.f), FVector::UpVector) * FMath::FRandRange(21000.f, 27000.f);
		FVector G;
		if (FVector2D::Distance(FVector2D(P), Map->GetCity()->Center) < 68000.0 || !Level(FVector2D(P), 700.f, G))
		{
			continue;
		}
		const FVector Way = (At + Ahead * 9000.f - G).GetSafeNormal2D(), Side(-Way.Y, Way.X, 0.f);
		FDHForceOrder O;
		O.At = G;
		O.Yaw = Way.Rotation().Yaw;
		O.Range = 34000.f;
		O.Route = {G + Way * 12000.f + Side * 3000.f, G + Way * 24000.f, G + Way * 12000.f - Side * 5000.f, G};
		for (FVector& R : O.Route)
		{
			FVector N, Foot;
			R = FDHStock::Ground(GetWorld(), R, Foot, N, 6000.f, 12000.f) ? Foot + FVector(0, 0, 90.f) : R;
		}
		O.Dice.Initialize(FMath::Rand());
		WildForce = UDHForceSubsystem::Get(this)->Place(Who[FMath::RandHelper(Who.Num())], O);
		return;
	}
}

// ---------------------------------------------------------------------------------------------- twice a second
void UDHEncounterSubsystem::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	SinceTurn += DeltaSeconds;
	SinceSmoke += DeltaSeconds;
	if (SinceTurn < 0.4f || UDHTitleSubsystem::IsUp(GetWorld()))
	{
		return;
	}
	const float Dt = SinceTurn;
	SinceTurn = 0.f;
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Me = PC ? PC->GetPawn() : nullptr;
	const UDHMapSubsystem* Map = UDHMapSubsystem::Get(GetWorld());
	if (!Me || !Map || !Map->GetCity())
	{
		return;
	}
	Lay();
	const FVector At = Me->GetActorLocation();
	const FVector2D Flat(At);
	SinceTry += Dt;
	bool bTried = false;
	for (int32 I = 0; I < Sites.Num(); ++I)
	{
		FDHSite& S = *Sites[I];
		const double D = FVector2D::Distance(S.bGrounded ? FVector2D(S.Ground) : S.At, Flat);
		const bool bStreet = S.Hold != nullptr;
		if (S.bBuilt)
		{
			if (D > (bStreet ? DHWild::ForgetStreet : DHWild::Forget))
			{
				Unbuild(S);
				continue;
			}
			if (!S.bFound && D < S.Radius() + (bStreet ? 1800.0 : 9000.0))
			{
				S.bFound = true;
				if (UDHWorldProgress* World = UDHWorldProgress::Get(this))
				{
					World->Edit().Found.AddUnique(S.Id);
					World->Changed();
				}
				if (!S.bCleared)
				{
					UDHSaveSubsystem::Tell(this, bStreet ? FText::Format(LOCTEXT("SawStreet", "{0} belongs to {1}."), FText::FromString(S.Hold->Name.ToString().Left(1).ToUpper() + S.Hold->Name.ToString().RightChop(1)), S.Hold->Gang) : FText::Format(LOCTEXT("SawCamp", "{0} found. It is on your map now."), S.Camp->Name));
				}
			}
			if (SinceSmoke > 0.3f && D < 40000.0)
			{
				for (const FVector& F : S.Fires)
				{
					if (UDHBlastSubsystem* Smoke = bStreet ? nullptr : UDHBlastSubsystem::Get(this))
					{
						Smoke->Puff(F, FVector(FMath::FRandRange(-20.f, 60.f), FMath::FRandRange(-20.f, 40.f), 110.f), FMath::FRandRange(24.f, 40.f), 4.2f, 0.25f, 95.f, 0.f, 0.35f);
					}
				}
			}
			continue;
		}
		if (S.bHopeless || D > (bStreet ? DHWild::SeeStreet : DHWild::See))
		{
			continue;
		}
		if (!S.bGrounded)
		{
			if (bStreet)
			{
				double Z;
				S.bGrounded = Map->GetCity()->Ground(S.At.X, S.At.Y, Z);
				S.Ground = FVector(S.At, Z);
				S.bHopeless = !S.bGrounded;
			}
			else if (!bTried && SinceTry > 1.2f)
			{
				bTried = true;
				SinceTry = 0.f;
				S.bGrounded = Level(S.At, S.Radius(), S.Ground);
				if (!S.bGrounded && D < 30000.0)
				{
					S.bHopeless = true;
					UE_LOG(LogDHEncounters, Warning, TEXT("No level ground for %s"), *S.Id.ToString());
				}
			}
		}
		if (S.bGrounded)
		{
			Build(S);
			break;		// one at a time
		}
	}
	if (SinceSmoke > 0.3f)
	{
		SinceSmoke = 0.f;
	}

	UDHForceSubsystem* Force = UDHForceSubsystem::Get(this);
	if (StreetForce && FVector::Dist2D(Force->Middle(StreetForce), At) > 15000.f)
	{
		Force->Dismiss(StreetForce, true);
		StreetForce = 0;
	}
	if (WildForce && FVector::Dist2D(Force->Middle(WildForce), At) > 46000.f)
	{
		Force->Dismiss(WildForce, true);
		WildForce = 0;
	}
	if (bQuiet || bHushed)
	{
		return;
	}
	if ((StreetIn -= Dt) <= 0.f)
	{
		Street(Me);
	}
	if ((WildIn -= Dt) <= 0.f)
	{
		Wild(Me);
	}
}

// ---------------------------------------------------------------------------------------------- the map, tests
void UDHEncounterSubsystem::AddMarks(TArray<FDHMapMark>& Out) const
{
	for (const TSharedPtr<FDHSite>& S : Sites)
	{
		if (S->bFound && !S->bCleared)
		{
			FDHMapMark& M = Out.AddDefaulted_GetRef();
			M.At = S->bGrounded ? FVector2D(S->Ground) : S->At;
			M.Icon = EDHMapIcon::Enemy;
		}
	}
}

FVector UDHEncounterSubsystem::WhereIs(FName Id) const
{
	const TSharedPtr<FDHSite> S = Find(Id);
	return S ? S->bGrounded ? S->Ground : FVector(S->At, 0.f) : FVector::ZeroVector;
}

FString UDHEncounterSubsystem::Report() const
{
	const UDHForceSubsystem* F = UDHForceSubsystem::Get(this);
	FString Out;
	for (const TSharedPtr<FDHSite>& S : Sites)
	{
		int32 Left = 0;
		for (const int32 Id : S->Forces)
		{
			Left += F->Left(Id);
		}
		Out += FString::Printf(TEXT("%s (%.0f, %.0f)%s%s%s%s%s left %d | "), *S->Id.ToString(), S->At.X / 100.0, S->At.Y / 100.0, S->bGrounded ? TEXT(" ground") : TEXT(""), S->bBuilt ? TEXT(" built") : TEXT(""), S->bFound ? TEXT(" found") : TEXT(""),
			S->bCleared ? TEXT(" cleared") : TEXT(""), S->bHopeless ? TEXT(" HOPELESS") : TEXT(""), Left);
	}
	return Out + FString::Printf(TEXT("street %d in %.0f, wild %d in %.0f"), StreetForce, StreetIn, WildForce, WildIn);
}

#undef LOCTEXT_NAMESPACE
