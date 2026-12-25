#include "DHAirshipMission.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "DHAirship.h"
#include "DHAvocet.h"
#include "DHBlast.h"
#include "DHCombatDraw.h"
#include "DHConvoys.h"
#include "DHDeckMap.h"
#include "DHDeliverySubsystem.h"
#include "DHEncounters.h"
#include "DHFactions.h"
#include "DHFighter.h"
#include "DHInteract.h"
#include "DHLock.h"
#include "DHLoot.h"
#include "DHMech.h"
#include "DHMechBattle.h"
#include "DHMissions.h"
#include "DHProgress.h"
#include "DHShipCrew.h"
#include "DHShipFrame.h"
#include "DHShipPlan.h"
#include "DHShipScene.h"
#include "DHShipSounds.h"
#include "DHState.h"
#include "DHStationWatch.h"
#include "DHStory.h"
#include "DHTitleSubsystem.h"
#include "DHVents.h"
#include "DHVitalsComponent.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"

#define LOCTEXT_NAMESPACE "DHAirshipMission"

DEFINE_LOG_CATEGORY_STATIC(LogDHAirshipMission, Log, All);

namespace DHAirshipLocal
{
	static const FName Tale(TEXT("Airship")), Battle(TEXT("AirshipStation"));
	static const FName Archive(TEXT("archive")), Anteroom(TEXT("anteroom")), RoofRoom(TEXT("roof"));
	static const FName ArchiveLock(TEXT("ship.archive")), HatchLock(TEXT("ship.hatch")), ArchiveVent(TEXT("v.archive"));
	/** Which opening of that shaft is the one in the archive, and what the plans are in the catalogue. */
	constexpr int32 VentHere = 1, VentOn = 2;		// the archive's own grille, and the cover in the pantry
	static const FName Plans(TEXT("DragonPlans"));
	/** Seconds until the ship casts off once she is aboard, seconds she has to reach the shaft by herself, and the way home. */
	constexpr float CastsOff = 10.f, ToHide = 13.f, Home = 120.f;

	static FVector FloorOf(const TCHAR* Place)
	{
		const FDHShipPlace* P = FDHShipPlan::Get().Ship.Place(Place);
		return P ? P->At : FVector::ZeroVector;
	}

	static FDHSpot Spot(USceneComponent* Root, const FVector& At, float Yaw = 0.f)
	{
		FDHSpot S;
		S.Carrier = Root;
		S.At = At;
		S.Yaw = Yaw;
		return S;
	}

	static FText RoomName(FName Id)
	{
		const FDHShipRoom* R = FDHShipPlan::Get().Room(Id);
		return R ? FText::FromString(R->Name) : LOCTEXT("Stairs", "Stairs");
	}

	static FText ZoneName(FName Id)
	{
		for (const FDHShipPlan::FGround* G : {&FDHShipPlan::Get().Ship, &FDHShipPlan::Get().Station})
		{
			if (const FDHShipZone* Z = G->Zones.FindByPredicate([Id](const FDHShipZone& X) { return X.Id == Id; }))
			{
				return FText::FromString(Z->Name.ToLower());
			}
		}
		return FText::GetEmpty();
	}

	static bool IsStation(FName Zone) { return FDHShipPlan::Get().Areas.Contains(Zone); }
}

UDHAirshipMission* UDHAirshipMission::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHAirshipMission>() : nullptr;
}

UDHStorySubsystem* UDHAirshipMission::Story() const { return UDHStorySubsystem::Get(this); }
bool UDHAirshipMission::IsMine() const { const UDHStorySubsystem* S = Story(); return S && S->Story() == DHAirshipLocal::Tale; }
FName UDHAirshipMission::State() const { return IsMine() ? Story()->State() : NAME_None; }
bool UDHAirshipMission::Has(const TCHAR* Fact) const { return IsMine() && Story()->Has(Fact); }

void UDHAirshipMission::Say(const TCHAR* Fact)
{
	if (IsMine() && !Story()->Has(Fact))
	{
		Story()->Say(Fact);
	}
}

void UDHAirshipMission::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	UDHStorySubsystem* S = Story();
	if (!S)
	{
		return;
	}
	S->LendParts(DHAirshipLocal::Tale, [this](FName State) { return StartAt(State); });
	S->OnState.AddUObject(this, &UDHAirshipMission::Entered);
	S->OnEnd.AddUObject(this, &UDHAirshipMission::Ended);
	// the first page of all: with it everything the others belong to is put up again
	S->Keep<FDHAirshipPage>(TEXT("Mission"), [this] { return Page; }, [this](const FDHAirshipPage& P) { Read(P); });
	if (UDHStealthSubsystem* X = UDHStealthSubsystem::Get(this))
	{
		X->OnAlarm.AddUObject(this, &UDHAirshipMission::Alarm);
	}
	if (UDHShipScene* X = UDHShipScene::Get(this))
	{
		X->OnBlack.AddUObject(this, &UDHAirshipMission::Dark);
		X->OnSceneOver.AddWeakLambda(this, [this]
		{
			if (Scene == EScene::Over)
			{
				Say(TEXT("SceneOver"));
				// the picture is hers again: she looks along the shaft, to where it goes on
				if (UDHVentSubsystem* V = UDHVentSubsystem::Get(this); V && V->IsInside() && V->Where() == DHAirshipLocal::ArchiveVent)
				{
					V->Face(DHAirshipLocal::VentOn);
				}
			}
		});
	}
	if (UDHMechBattle* X = UDHMechBattle::Get(this))
	{
		X->OnStruck.AddWeakLambda(this, [this](ADHMech* Who, AActor*)
		{
			if (bUp && Who && !Has(TEXT("Landed")))
			{
				const AActor* A = Who;
				StationAlarm(TEXT("Apron"), A->GetActorLocation());
			}
		});
	}
	HudHandle = AHUD::OnHUDPostRender.AddUObject(this, &UDHAirshipMission::OnHud);
}

void UDHAirshipMission::Deinitialize()
{
	AHUD::OnHUDPostRender.Remove(HudHandle);
	Super::Deinitialize();
}

// ---------------------------------------------------------------------------------------------- putting it up
void UDHAirshipMission::Read(const FDHAirshipPage& P)
{
	const FDHAirshipPage Copy = P;
	// back to before the theft: what she took goes back into the safe with it
	if (UDHPlayerProgress* Hers = bUp && Page.bPlans && !Copy.bPlans && !HadBefore() ? UDHPlayerProgress::Get(this) : nullptr)
	{
		Hers->Give(DHAirshipLocal::Plans, -1);
	}
	SetUp(false);
	Page = Copy;
	Scene = EScene::None;
	Later.Reset();
	VoiceLeft = 0.f;
	Lost = -1.f;
}

void UDHAirshipMission::SetUp(bool bFresh)
{
	using namespace DHAirshipLocal;
	if (bUp || !FDHShipPlan::Get().IsThere())
	{
		return;
	}
	bUp = true;
	Page = FDHAirshipPage();
	Page.Cast = CastsOff;
	Scene = EScene::None;
	Lost = -1.f;
	// one that is still standing about from the last time is not used again
	for (AActor* A : {static_cast<AActor*>(ADHAirship::Get(this)), static_cast<AActor*>(ADHStation::Get(this))})
	{
		if (IsValid(A))
		{
			A->Destroy();
		}
	}
	Left.Reset();
	Ship = ADHAirship::Summon(this);
	Station = ADHStation::Get(this, true);
	if (!Ship || !Station)
	{
		UE_LOG(LogDHAirshipMission, Error, TEXT("Neither ship nor station could be put up"));
		bUp = false;
		return;
	}

	const auto Part = [](AActor* On, auto* Null)
	{
		using T = std::remove_pointer_t<decltype(Null)>;
		T* C = On->FindComponentByClass<T>();
		if (!C)
		{
			C = NewObject<T>(On);
			C->RegisterComponent();
		}
		return C;
	};
	ShipFrame = Part(Ship, (UDHShipFrame*)nullptr);
	ShipFrame->Build(false);
	StationFrame = Station->Frame;
	const auto Opened = [Me = TWeakObjectPtr<UWorld>(GetWorld())](FName Lock)
	{
		const UDHLockSubsystem* L = Me.IsValid() ? Me->GetSubsystem<UDHLockSubsystem>() : nullptr;
		return L && L->IsOpen(Lock);
	};
	ShipFrame->IsOpen = StationFrame->IsOpen = Opened;
	ShipCrew = Part(Ship, (UDHShipCrew*)nullptr);
	StationCrew = Part(Station, (UDHShipCrew*)nullptr);
	ShipCrew->Muster(false);
	StationCrew->Muster(true);
	Watch = Part(Station, (UDHStationWatch*)nullptr);
	Watch->Build();
	Part(Ship, (UDHShipSounds*)nullptr)->Build(false);
	Part(Station, (UDHShipSounds*)nullptr)->Build(true);
	Watch->OnSaw.RemoveAll(this);
	Watch->OnSaw.AddUObject(this, &UDHAirshipMission::Saw);
	Ship->OnStage.RemoveAll(this);
	Ship->OnMoved.RemoveAll(this);
	Ship->OnStage.AddUObject(this, &UDHAirshipMission::Stage);
	Ship->OnMoved.AddWeakLambda(this, [this](const FTransform& Step)
	{
		if (ShipCrew)
		{
			ShipCrew->Carry(Step);
		}
	});

	UDHStorySubsystem* S = Story();
	const TWeakObjectPtr<ADHAirship> MyShip(Ship);
	S->LendSpace(TEXT("Ship"), Ship->GetRootComponent(), [MyShip](const FVector& P) { return MyShip.IsValid() && MyShip->Holds(P); });
	const TWeakObjectPtr<UDHShipCrew> A(ShipCrew), B(StationCrew);
	S->Keep<FDHCrewPage>(TEXT("ShipCrew"), [A] { return A.IsValid() ? A->Write() : FDHCrewPage(); }, [A](const FDHCrewPage& P) { if (A.IsValid()) { A->Read(P); } });
	S->Keep<FDHCrewPage>(TEXT("StationCrew"), [B] { return B.IsValid() ? B->Write() : FDHCrewPage(); }, [B](const FDHCrewPage& P) { if (B.IsValid()) { B->Read(P); } });
	const TWeakObjectPtr<UDHStationWatch> W(Watch);
	S->Keep<FDHWatchPage>(TEXT("Watch"), [W] { return W.IsValid() ? W->Write() : FDHWatchPage(); }, [W](const FDHWatchPage& P) { if (W.IsValid()) { W->Read(P); } });
	if (UDHMechBattle* M = UDHMechBattle::Get(this))
	{
		const TWeakObjectPtr<UDHMechBattle> C(M);
		S->Keep<FDHBattleRecord>(TEXT("Battle"), [C] { return C.IsValid() ? C->Save() : FDHBattleRecord(); }, [C](const FDHBattleRecord& R) { if (C.IsValid()) { C->Load(R); } });
		if (M->GetState() == EDHBattle::None)
		{
			M->Deploy(Battle, Station->GetActorLocation(), 0.f);
		}
	}
	if (bFresh)
	{
		// from the very beginning: every lock holds, every chest is full, and the map is empty
		if (UDHLockSubsystem* L = UDHLockSubsystem::Get(this))
		{
			for (const FDHShipDoor& D : FDHShipPlan::Get().Ship.Doors)
			{
				if (!D.Lock.Id.IsNone())
				{
					L->SetOpen(D.Lock.Id, false);
				}
			}
			for (const FDHShipLadder& D : FDHShipPlan::Get().Ladders)
			{
				if (!D.Lock.Id.IsNone())
				{
					L->SetOpen(D.Lock.Id, false);
				}
			}
			// the side doors of the station are open until somebody cries out
			for (const FDHShipDoor& D : FDHShipPlan::Get().Station.Doors)
			{
				if (!D.Lock.Id.IsNone())
				{
					L->SetOpen(D.Lock.Id, true);
				}
			}
		}
		if (UDHLootSubsystem* L = UDHLootSubsystem::Get(this))
		{
			L->Refill(TEXT("ship."));
		}
		if (UDHDeckMap* M = UDHDeckMap::Get(this))
		{
			M->Forget();
		}
	}
	Register();
	Arrange();
	UE_LOG(LogDHAirshipMission, Display, TEXT("put up%s: %s"), bFresh ? TEXT(" for the first time") : TEXT(" again"), *Report());
}

void UDHAirshipMission::Locks(const TArray<FDHShipDoor>& Doors, USceneComponent* Root)
{
	using namespace DHAirshipLocal;
	UDHLockSubsystem* L = UDHLockSubsystem::Get(this);
	UDHInteractSubsystem* Use = UDHInteractSubsystem::Get(this);
	for (const FDHShipDoor& D : Doors)
	{
		if (D.Lock.Id.IsNone())
		{
			continue;
		}
		for (const bool bFromB : {false, true})
		{
			const FName Here = bFromB ? D.B : D.A, There = bFromB ? D.A : D.B;
			FVector At;
			float Yaw;
			UDHShipFrame::BeforeLock(D, bFromB, At, Yaw);
			if (!D.Lock.Bolt.IsNone() && (D.Lock.Bolt == Here || D.Lock.Pins <= 0))
			{
				// a bolt: drawn from this side, or felt from the other
				const bool bMine = D.Lock.Bolt == Here;
				Use->Ask(this, [this, Id = D.Lock.Id, At, bMine, Root = TWeakObjectPtr<USceneComponent>(Root)](const ADHAvocet&, const FVector& HerFeet, TArray<FDHUse>& Out)
				{
					UDHLockSubsystem* Lock = UDHLockSubsystem::Get(this);
					if (!Root.IsValid() || !Lock || Lock->IsOpen(Id))
					{
						return;
					}
					FDHUse U;
					U.At = Root->GetComponentTransform().TransformPosition(At);
					if (FVector::DistSquared(U.At, HerFeet) > FMath::Square(260.))
					{
						return;
					}
					U.Reach = 150.f;
					U.Rank = bMine ? 50 : 5;
					U.What = bMine ? LOCTEXT("Bolt", "Draw the bolt") : LOCTEXT("Bolted", "Bolted from the other side");
					U.Do = [this, Id, bMine, Where = U.At]
					{
						FDHStock::Play(this, TEXT("SW_DH_Breech"), Where, bMine ? 0.6f : 0.3f, bMine ? 0.8f : 1.5f, 1500.f);
						if (bMine)
						{
							FDHNoise::Make(this, Where, 6.f, FDHState::OnFoot(this));
							UDHLockSubsystem::Get(this)->SetOpen(Id, true);
						}
						return true;
					};
					Out.Add(U);
				});
			}
			else if (D.Lock.Pins > 0 && L)
			{
				FDHLockDef Def;
				Def.Pins = D.Lock.Pins;
				Def.Room = D.Lock.Id == ArchiveLock ? 0.085f : 0.1f;
				Def.Name = Root == Station->GetRootComponent() ? LOCTEXT("SideDoor", "Side door") : RoomName(There);
				Def.Fact = D.Lock.Id == ArchiveLock ? FName(TEXT("ArchiveOpen")) : NAME_None;
				if (const FDHShipKey* K = FDHShipPlan::Get().Keys.FindByPredicate([&D](const FDHShipKey& X) { return X.Opens.Contains(D.Lock.Id); }))
				{
					Def.Key = FText::FromString(K->Name);
					Def.HasKey = [this, Key = K->Id] { return HasKey(Key); };
				}
				L->Add(D.Lock.Id, Spot(Root, At, Yaw), Def);
			}
		}
	}
}

void UDHAirshipMission::Register()
{
	using namespace DHAirshipLocal;
	const FDHShipPlan& Plan = FDHShipPlan::Get();
	USceneComponent *Aboard = Ship->GetRootComponent(), *Ground = Station->GetRootComponent();
	UDHStealthSubsystem* Stealth = UDHStealthSubsystem::Get(this);
	UDHInteractSubsystem* Use = UDHInteractSubsystem::Get(this);
	UDHLockSubsystem* Lock = UDHLockSubsystem::Get(this);
	UDHVentSubsystem* Vents = UDHVentSubsystem::Get(this);
	UDHLootSubsystem* Loot = UDHLootSubsystem::Get(this);
	if (!Stealth || !Use || !Lock || !Vents || !Loot)
	{
		return;
	}
	// ---- who hears whose alarm, and how light it is
	for (const FDHShipZone& Z : Plan.Ship.Zones)
	{
		TArray<FBox> Boxes;
		for (const FDHShipRoom& R : Plan.Rooms)
		{
			if (R.Zone == Z.Id)
			{
				Boxes.Add(R.Box.ExpandBy(FVector(110., 110., 25.)));
				for (const FBox& U : R.Up)
				{
					Boxes.Add(U.ExpandBy(FVector(20., 20., 5.)));
				}
			}
		}
		Stealth->AddZone(Z.Id, Boxes, Aboard, Z.Beside);
	}
	for (const FDHShipRoom& R : Plan.Rooms)
	{
		Stealth->AddRoom(R.Box.ExpandBy(FVector(60., 60., 25.)), Aboard, R.Light);
		for (const FBox& U : R.Up)
		{
			Stealth->AddRoom(U, Aboard, R.Light);
		}
	}
	for (const FDHShipZone& Z : Plan.Station.Zones)
	{
		if (const TArray<FBox>* Boxes = Plan.Areas.Find(Z.Id))
		{
			Stealth->AddZone(Z.Id, *Boxes, Ground, Z.Beside);
		}
	}
	for (const TPair<FBox, float>& H : Plan.Houses)
	{
		Stealth->AddRoom(H.Key, Ground, H.Value);
	}
	for (const FDHShipPlace& P : Plan.Ship.Places)
	{
		if (P.Duty == TEXT("Hide"))
		{
			Stealth->AddHide(Spot(Aboard, P.At), 130.f);
		}
	}
	for (const FVector4& H : Plan.Hides)
	{
		Stealth->AddHide(Spot(Ground, FVector(H)), float(H.W));
	}
	// ---- doors, shafts, ladders
	Locks(Plan.Ship.Doors, Aboard);
	Locks(Plan.Station.Doors, Ground);
	for (const FDHShipVent& V : Plan.Vents)
	{
		FDHVentNet N;
		N.Id = V.Id;
		N.Carrier = Aboard;
		N.Points = V.Points;
		N.Lines = V.Lines;
		N.Low = 50.f;
		for (const FDHShipVent::FOpening& O : V.Openings)
		{
			FDHVentOpening& Q = N.Openings.AddDefaulted_GetRef();
			Q.Point = O.Point;
			Q.Wall = FVector(O.Wall.X, O.Wall.Y, V.Points[O.Point].Z);
			Q.Floor = O.Floor;
			Q.Out = FVector(O.Out, 0.);
			Q.bBolted = O.bBolted;
		}
		Vents->AddNet(N);
	}
	for (const FDHShipLadder& D : Plan.Ladders)
	{
		const FVector Way = FRotator(0, D.Yaw, 0).Vector();
		FDHLadder L;
		L.Id = D.Id;
		L.Carrier = Aboard;
		L.Foot = D.Low - Way * 13.;
		L.High = float(D.High.Z - D.Low.Z);
		L.Yaw = D.Yaw;
		for (const double Z : D.Stops)
		{
			L.Stops.Add(float(Z - D.Low.Z));
		}
		L.Lock = D.Lock.Id;
		if (D.Lock.Pins > 0)
		{
			L.HatchAt = L.High - 25.f;
			// it is worked at from above, on whichever side of the hatch there is floor
			for (const float Turn : {180.f, 90.f, -90.f, 0.f})
			{
				const FVector Off = FRotator(0, D.Yaw + Turn, 0).Vector(), At = D.High + Off * 125.;
				if (!Plan.Ship.Walk.CanStand(At))
				{
					continue;
				}
				FDHLockDef Def;
				Def.Pins = D.Lock.Pins;
				Def.Name = LOCTEXT("Hatch", "Hatch in the floor");
				if (const FDHShipKey* K = Plan.Keys.FindByPredicate([&D](const FDHShipKey& X) { return X.Opens.Contains(D.Lock.Id); }))
				{
					Def.Key = FText::FromString(K->Name);
					Def.HasKey = [this, Key = K->Id] { return HasKey(Key); };
				}
				Lock->Add(D.Lock.Id, Spot(Aboard, At, FRotator::NormalizeAxis(D.Yaw + Turn + 180.f)), Def);
				break;
			}
		}
		else if (!D.Lock.Id.IsNone())
		{
			Use->Ask(this, [this, Id = D.Lock.Id, At = D.High](const ADHAvocet&, const FVector& HerFeet, TArray<FDHUse>& Out)
			{
				UDHLockSubsystem* K = UDHLockSubsystem::Get(this);
				FDHUse U;
				U.At = Ship->ToWorld(At);
				if (!K || K->IsOpen(Id) || FVector::DistSquared(U.At, HerFeet) > FMath::Square(300.))
				{
					return;
				}
				U.Reach = 230.f;
				U.Rank = 50;
				U.What = LOCTEXT("LetDown", "Let the ladder down");
				U.Do = [this, Id, Where = U.At]
				{
					FDHStock::Play(this, TEXT("SW_DH_Breech"), Where, 0.8f, 0.55f, 3000.f);
					FDHNoise::Make(this, Where, 9.f, FDHState::OnFoot(this));
					UDHLockSubsystem::Get(this)->SetOpen(Id, true);
					return true;
				};
				Out.Add(U);
			});
		}
		Vents->AddLadder(L);
	}
	// ---- what can be found
	for (const FDHShipChest& C : Plan.Chests)
	{
		Loot->AddChest(C.Id, C.Table, FTransform(FRotator(0, C.Yaw, 0), C.At), C.bStation ? Ground : Aboard, C.Paper, !C.bStation);
	}
	Use->Ask(this, [this](const ADHAvocet& Her, const FVector& HerFeet, TArray<FDHUse>& Out)
	{
		if (!Ship)
		{
			return;
		}
		for (const FDHShipKey& K : FDHShipPlan::Get().Keys)
		{
			const FVector At = Ship->ToWorld(K.At);
			if (Page.Keys.Contains(K.Id) || FVector::DistSquared(At, HerFeet) > FMath::Square(260.))
			{
				continue;
			}
			FDHUse U;
			U.At = At;
			U.Reach = 170.f;
			U.Rank = 40;
			U.What = FText::Format(LOCTEXT("TakeKey", "Take the {0}"), FText::FromString(K.Name.ToLower()));
			U.Do = [this, Id = K.Id, Name = K.Name, At]
			{
				Page.Keys.AddUnique(Id);
				FDHStock::Play(this, TEXT("SW_DH_PenTick"), At, 0.8f, 0.8f, 1200.f);
				UDHSaveSubsystem::Tell(this, FText::FromString(Name));
				return true;
			};
			Out.Add(U);
		}
		const FName Now = State();
		if (!Page.bPlans && (Now == TEXT("Climb") || Now == TEXT("Lock") || Now == TEXT("Plans")))
		{
			const FVector At = Ship->ToWorld(FloorOf(TEXT("archive.plans")));
			if (FVector::DistSquared(At, HerFeet) < FMath::Square(300.))
			{
				FDHUse U;
				U.At = At;
				U.Reach = 200.f;
				U.Rank = 60;
				U.What = LOCTEXT("TakePlans", "Take the Dragon Fire plans");
				U.About = LOCTEXT("UnderGlass", "Under glass, on red");
				U.Do = [this]
				{
					ADHAvocet* Me = FDHState::OnFoot(this);
					return Me && TakePlans(*Me);
				};
				Out.Add(U);
			}
		}
	});
	if (UDHDeckMap* M = UDHDeckMap::Get(this))
	{
		M->Begin(TEXT("airship"), Aboard);
	}
}

void UDHAirshipMission::TakeDown(bool bNow)
{
	if (!bUp)
	{
		return;
	}
	bUp = false;
	Hush(false);
	UDHStorySubsystem* S = Story();
	for (const TCHAR* K : {TEXT("ShipCrew"), TEXT("StationCrew"), TEXT("Watch"), TEXT("Battle"), TEXT("Ship")})
	{
		S->Forget(K);
	}
	if (UDHInteractSubsystem* X = UDHInteractSubsystem::Get(this)) { X->Forget(this); }
	if (UDHLootSubsystem* X = UDHLootSubsystem::Get(this)) { X->Forget(TEXT("ship.")); }
	if (UDHDeckMap* X = UDHDeckMap::Get(this)) { X->End(); }
	if (UDHMechBattle* X = UDHMechBattle::Get(this)) { X->Clear(); }
	for (AActor* A : {static_cast<AActor*>(Ship), static_cast<AActor*>(Station)})
	{
		if (!IsValid(A))
		{
			continue;
		}
		USceneComponent* Root = A->GetRootComponent();
		if (UDHStealthSubsystem* X = UDHStealthSubsystem::Get(this)) { X->Clear(Root); }
		if (UDHLockSubsystem* X = UDHLockSubsystem::Get(this)) { X->Clear(Root); }
		if (UDHVentSubsystem* X = UDHVentSubsystem::Get(this)) { X->Clear(Root); }
		if (UDHShipCrew* C = A->FindComponentByClass<UDHShipCrew>())
		{
			C->Dismiss();
		}
	}
	FVector HerFeet;
	ADHAvocet* Her = FDHState::OnFoot(this);
	if (Her && IsValid(Ship) && Feet(HerFeet) && Ship->Holds(HerFeet))
	{
		// nobody is left behind in a ship that goes away
		const FVector Gate = Station->GetActorLocation() + FVector(0, 23500., 0);
		FVector G, N;
		Her->SetActorLocation((FDHStock::Ground(GetWorld(), Gate, G, N) ? G : Gate) + FVector(0, 0, 100.), false, nullptr, ETeleportType::TeleportPhysics);
	}
	if (Watch)
	{
		Watch->SetOnDuty(false);
	}
	for (ADHFighter* F : {Colonel.Get(), Captain.Get()})
	{
		if (F)
		{
			F->Destroy();
		}
	}
	for (AActor* A : {static_cast<AActor*>(Ship), static_cast<AActor*>(Station)})
	{
		if (IsValid(A) && bNow)
		{
			A->Destroy();
		}
		else if (IsValid(A))
		{
			Left.Add(A);
		}
	}
	Ship = nullptr;
	Station = nullptr;
	ShipFrame = StationFrame = nullptr;
	ShipCrew = StationCrew = nullptr;
	Watch = nullptr;
	Later.Reset();
	VoiceLeft = 0.f;
}

void UDHAirshipMission::Hush(bool bOn)
{
	if (UDHConvoySubsystem* X = UDHConvoySubsystem::Get(this)) { X->bHushed = bOn; }
	if (UDHEncounterSubsystem* X = UDHEncounterSubsystem::Get(this)) { X->bHushed = bOn; }
}

void UDHAirshipMission::Arrange()
{
	using namespace DHAirshipLocal;
	if (!bUp || !Ship)
	{
		return;
	}
	const EDHShipStage At = Ship->GetStage();
	const bool bStands = At == EDHShipStage::Docked || At == EDHShipStage::Landed;
	const bool bCasts = State() == TEXT("Stowed") && Page.Cast < 1.8f;
	ShipFrame->SetSealed(!bStands || bCasts);
	// nobody of the open world comes along below a ship in the air, nor over the ground of the station while she is there
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Me = PC ? PC->GetPawn() : nullptr;
	Hush(!bStands || (Me && FVector::Dist2D(Me->GetActorLocation(), Station->GetActorLocation()) < 90000.));
	StationFrame->Show(TEXT("Gangways"), bStands);
	// the station is far below for most of the flight
	const float Left_ = Ship->SecondsToLanding();
	const bool bNear = bStands || At == EDHShipStage::Lifting || At == EDHShipStage::Leaving || At == EDHShipStage::Gone || (Left_ >= 0.f && Left_ < 40.f);
	StationCrew->SetOnDuty(bNear);
	Watch->SetOnDuty(bNear);
	ShipFrame->Seal(ArchiveLock, Page.bShut && Scene != EScene::Plays);
	// once the archive is shut its grille leads nowhere: whoever climbed out there would stand in a locked room while the clock runs
	if (UDHVentSubsystem* V = UDHVentSubsystem::Get(this))
	{
		if (Page.bShut)
		{
			V->Bar(ArchiveVent, VentHere, LOCTEXT("ArchiveShut", "The archive is locked"), LOCTEXT("CrawlOn", "Crawl on along the shaft, to the pantry"));
		}
		else
		{
			V->Unbar(ArchiveVent, VentHere);
		}
	}
	const bool bQuiet = Page.bShut || State() == TEXT("Discovery");
	ShipCrew->KeepOut(bQuiet ? Archive : NAME_None);
}

// ---------------------------------------------------------------------------------------------- the states
void UDHAirshipMission::Entered(FName Old, FName New)
{
	using namespace DHAirshipLocal;
	if (!IsMine())
	{
		return;
	}
	const bool bAgain = Story()->IsRestoring();
	SetUp(!bAgain && New == TEXT("Travel"));
	if (!bUp)
	{
		return;
	}
	InState = 0.f;
	SinceMech = 100.f;
	Lost = -1.f;
	Arrange();
	if (New == TEXT("Travel"))
	{
		Say(TEXT("StationReady"));
	}
	else if (New == TEXT("Stowed") && !bAgain)
	{
		Page.Cast = CastsOff;
		Call(TEXT("Boarding"));
	}
	else if (New == TEXT("Escape") && !bAgain)
	{
		Later.Reset();
		Later.Emplace(TEXT("Search"), 2.f);
		Later.Emplace(TEXT("Returning"), 9.f);
		SinceSent = 6.f;
		if (UDHStealthSubsystem* S = UDHStealthSubsystem::Get(this))
		{
			// they know that somebody is there, not where
			const FVector At = Ship->ToWorld(FloorOf(TEXT("anteroom.right")));
			S->Raise(TEXT("Research"), EDHAlarm::Searching, At);
			S->Raise(TEXT("Officers"), EDHAlarm::Searching, At);
		}
	}
	else if (New == TEXT("Away") && !bAgain)
	{
		Call(TEXT("Farewell"));
	}
}

void UDHAirshipMission::Ended(bool bWon)
{
	if (!bUp)
	{
		return;
	}
	if (!bWon && Page.bPlans && !HadBefore())
	{
		if (UDHPlayerProgress* P = UDHPlayerProgress::Get(this))
		{
			P->Give(DHAirshipLocal::Plans, -1);
		}
	}
	UE_LOG(LogDHAirshipMission, Display, TEXT("over, %s"), bWon ? TEXT("won") : TEXT("given up"));
	TakeDown(false);
}

void UDHAirshipMission::Stage(EDHShipStage To)
{
	Arrange();
	if (!bUp || !IsMine() || Story()->IsRestoring())
	{
		return;
	}
	if (To == EDHShipStage::Cruise && !Has(TEXT("Turned")))
	{
		Call(TEXT("Sea"));
	}
	else if (To == EDHShipStage::Landed)
	{
		// the men of the station come up the gangways
		FVector At;
		const FName Zone = HerZone();
		Send(false, Zone, 3, 12, LastKnown(Zone, At) ? At : Ship->ToWorld(DHAirshipLocal::FloorOf(TEXT("roof.middle"))));
	}
}

bool UDHAirshipMission::Feet(FVector& Out) const
{
	const ADHAvocet* A = FDHState::OnFoot(this);
	if (A)
	{
		Out = A->GetActorLocation() - FVector(0, 0, A->GetSimpleCollisionHalfHeight());
	}
	return A != nullptr;
}

FName UDHAirshipMission::HerZone() const
{
	FVector P;
	if (!Feet(P) || !Ship)
	{
		return NAME_None;
	}
	const FDHShipRoom* R = FDHShipPlan::Get().RoomAt(Ship->ToShip(P) + FVector(0, 0, 40.));
	const UDHStealthSubsystem* S = UDHStealthSubsystem::Get(this);
	return R ? R->Zone : S ? S->ZoneAt(P) : NAME_None;
}

void UDHAirshipMission::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	for (int32 I = Left.Num() - 1; I >= 0; --I)
	{
		const APlayerController* PC = GetWorld()->GetFirstPlayerController();
		const APawn* Me = PC ? PC->GetPawn() : nullptr;
		AActor* A = Left[I].Get();
		if (!A || (Me && FVector::Dist2D(A->GetActorLocation(), Me->GetActorLocation()) > 90000.))
		{
			if (A)
			{
				A->Destroy();
			}
			Left.RemoveAtSwap(I);
		}
	}
	UDHStorySubsystem* S = Story();
	if (!bUp || !IsMine() || !S->IsLive() || !IsValid(Ship))
	{
		return;
	}
	InState += DeltaSeconds;
	SinceSent += DeltaSeconds;
	SinceSaw += DeltaSeconds;
	VoiceLeft = FMath::Max(VoiceLeft - DeltaSeconds, 0.f);
	for (int32 I = 0; I < Later.Num(); ++I)
	{
		if ((Later[I].Value -= DeltaSeconds) <= 0.f)
		{
			const FName What = Later[I].Key;
			Later.RemoveAt(I--);
			Call(What);
		}
	}
	SinceLook += DeltaSeconds;
	if (SinceLook > 0.2f)
	{
		SinceLook = 0.f;
		Watching(0.2f);
	}
	const FName Now = State();
	if (Now == TEXT("Stowed")) { Stowed(DeltaSeconds); }
	else if (Now == TEXT("Discovery")) { Discovery(DeltaSeconds); }
	else if (Now == TEXT("Escape")) { Escape(DeltaSeconds); }
	else if (Now == TEXT("Roof") || Now == TEXT("Board")) { Roof(DeltaSeconds); }
	else if (Now == TEXT("LastFight")) { LastFight(); }
	else if (Now == TEXT("Away")) { Away(DeltaSeconds); }
}

/** The facts that are nothing but where she is. */
void UDHAirshipMission::Watching(float)
{
	using namespace DHAirshipLocal;
	Arrange();
	FVector P;
	if (!Feet(P))
	{
		RoomNow = NAME_None;
		const APlayerController* PC = GetWorld()->GetFirstPlayerController();
		if (PC && PC->GetPawn() && Station->Holds(PC->GetPawn()->GetActorLocation(), 6000.f))
		{
			Say(TEXT("AtStation"));
		}
		return;
	}
	const FVector L = Ship->ToShip(P);
	const FDHShipRoom* R = Ship->Holds(P) ? FDHShipPlan::Get().RoomAt(L + FVector(0, 0, 40.)) : nullptr;
	RoomNow = R ? R->Id : NAME_None;
	const bool bIn = R && R->Id != RoofRoom;
	if (bIn || Station->Holds(P, 6000.f))
	{
		Say(TEXT("AtStation"));
	}
	if (bIn)
	{
		Say(TEXT("Aboard"));
	}
	if (!Has(TEXT("Aboard")))
	{
		return;
	}
	if (RoomNow == Archive)
	{
		Say(TEXT("ArchiveFound"));
		Say(TEXT("ArchiveOpen"));		// through the hatch in its ceiling the safe door need not be touched
	}
	else if (RoomNow == Anteroom)
	{
		Say(TEXT("ArchiveFound"));
	}
	if (Has(TEXT("Turned")))
	{
		if (RoomNow == RoofRoom)
		{
			Say(TEXT("OnRoof"));
		}
		else if (State() == TEXT("Escape"))
		{
			Story()->Unsay(TEXT("OnRoof"));
		}
	}
}

void UDHAirshipMission::Stowed(float Dt)
{
	if (Ship->GetStage() != EDHShipStage::Docked)
	{
		return;
	}
	FVector P;
	const bool bIn = Feet(P) && Ship->Holds(P) && Ship->ToShip(P).Z > 420.;
	// whoever goes out again is not left behind
	Page.Cast = bIn ? Page.Cast - Dt : FMath::Max(Page.Cast, 4.f);
	if (Page.Cast <= 0.f && Ship->TakeOff())
	{
		Call(TEXT("TakeOff"));
	}
}

// ---------------------------------------------------------------------------------------------- the theft
bool UDHAirshipMission::TakePlans(ADHAvocet& Her)
{
	using namespace DHAirshipLocal;
	// only who is close enough to be a danger counts: somebody still searching the station, or three decks below, must never keep the plans from her
	bool bHunted = false;
	const UDHStealthSubsystem* S = UDHStealthSubsystem::Get(this);
	for (const TWeakObjectPtr<UDHSensesComponent>& G : S ? S->All() : TArray<TWeakObjectPtr<UDHSensesComponent>>())
	{
		const ADHFighter* F = G.IsValid() && G->GetMood() >= EDHAlarm::Searching ? G->Me() : nullptr;
		const FVector D = F ? F->GetActorLocation() - Her.GetActorLocation() : FVector::ZeroVector;
		bHunted |= F && F->Vitals->IsAlive() && !F->IsSubdued() && FMath::Abs(D.Z) < 450. && D.Size2D() < 2200.;
	}
	if (bHunted)
	{
		UDHSaveSubsystem::Tell(this, LOCTEXT("NotNow", "Not while they are after you."));
		return true;
	}
	UDHPlayerProgress* P = UDHPlayerProgress::Get(this);
	if (Page.bPlans || !P)
	{
		return false;
	}
	Page.bPlans = true;
	if (P->Count(Plans) < 1)		// a game that was left during the officers' scene may have them already
	{
		P->Give(Plans, 1);
	}
	FDHStock::Play(this, TEXT("SW_DH_PaperOpen"), Her.GetActorLocation(), 1.f, 1.f, 2000.f);
	Say(TEXT("ArchiveFound"));
	Say(TEXT("ArchiveOpen"));
	Say(TEXT("PlansTaken"));
	return true;
}

ADHFighter* UDHAirshipMission::Officer(FName Unit, float Side)
{
	UDHForceSubsystem* Forces = UDHForceSubsystem::Get(this);
	const FVector At = DHAirshipLocal::FloorOf(TEXT("anteroom.lock")) + FVector(90., Side, 2.);
	ADHFighter* F = Forces ? Forces->Spawn(Unit, Ship->ToWorld(At), Ship->GetActorRotation().Yaw + 180.f) : nullptr;
	if (F)
	{
		F->bAIEnabled = false;
	}
	return F;
}

void UDHAirshipMission::Discovery(float Dt)
{
	using namespace DHAirshipLocal;
	UDHVentSubsystem* Vents = UDHVentSubsystem::Get(this);
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (Has(TEXT("SceneOver")) || !Vents)
	{
		return;
	}
	InScene += Dt;
	const bool bHidden = Vents->IsInside() && Vents->Where() == ArchiveVent;
	if (Scene == EScene::None)
	{
		// the safe falls shut again behind her, the hatch too: there is only the shaft
		Scene = EScene::Hears;
		InScene = 0.f;
		Page.bShut = true;
		if (UDHLockSubsystem* L = UDHLockSubsystem::Get(this))
		{
			L->SetOpen(HatchLock, false);
		}
		Arrange();
		FDHStock::Play(this, TEXT("SW_DH_Breech"), Ship->ToWorld(FloorOf(TEXT("anteroom.lock"))), 0.7f, 0.7f, 4000.f);
		UDHSaveSubsystem::Tell(this, LOCTEXT("Hears", "Footsteps. Two voices at the door. The shaft in the wall is open."));
		return;
	}
	bool bPlay = false;
	if (Scene == EScene::Hears)
	{
		if (bHidden && InScene > 1.5f)
		{
			bPlay = true;
		}
		else if (InScene > ToHide && !Vents->IsInside())
		{
			Scene = EScene::Hides;
			InScene = 0.f;
			if (PC && PC->PlayerCameraManager)
			{
				PC->PlayerCameraManager->StartCameraFade(0.f, 1.f, 0.35f, FLinearColor::Black, false, true);
			}
		}
	}
	else if (Scene == EScene::Hides && InScene > 0.4f)
	{
		if (!bHidden)
		{
			Vents->PutIn(ArchiveVent, VentHere, true);
		}
		bPlay = (Vents->IsInside() && Vents->Where() == ArchiveVent) || InScene > 2.5f;
	}
	else if (Scene == EScene::Plays && InScene > 100.f)
	{
		UE_LOG(LogDHAirshipMission, Error, TEXT("The officers' scene did not end by itself"));
		Dark();
		Say(TEXT("SceneOver"));
	}
	if (bPlay)
	{
		Scene = EScene::Plays;
		InScene = 0.f;
		ShipCrew->SetOnDuty(false);
		Arrange();
		Colonel = Officer(TEXT("Colonel"), -45.f);
		Captain = Officer(TEXT("Captain"), 60.f);
		UDHShipScene* X = UDHShipScene::Get(this);
		if (!X || !X->Play(Colonel.Get(), Captain.Get()))
		{
			UE_LOG(LogDHAirshipMission, Error, TEXT("The officers' scene cannot be played"));
			Dark();
			if (PC && PC->PlayerCameraManager)
			{
				PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, ADHAirship::FadeIn, FLinearColor::Black);
			}
			Say(TEXT("SceneOver"));
		}
	}
}

/** The picture is black: the ship is turned round, and the two are gone. */
void UDHAirshipMission::Dark()
{
	using namespace DHAirshipLocal;
	if (Scene != EScene::Plays || !bUp)
	{
		return;
	}
	Scene = EScene::Over;
	if (Ship->GetStage() == EDHShipStage::Lifting)
	{
		Ship->Skip(25.f);
	}
	Ship->TurnBack(Home + ADHAirship::FadeIn);
	for (ADHFighter* F : {Colonel.Get(), Captain.Get()})
	{
		if (F)
		{
			F->Destroy();
		}
	}
	Page.bShut = true;
	ShipCrew->Rouse();
	ShipCrew->SetOnDuty(true);
	Arrange();
}

// ---------------------------------------------------------------------------------------------- the way out
void UDHAirshipMission::Escape(float)
{
	const float Secs = Ship->SecondsToLanding();
	if (Secs >= 0.f && Secs < 60.f)
	{
		Call(TEXT("Minute"));
	}
	if (Secs >= 0.f && Secs < 14.f)
	{
		Call(TEXT("Landing"));
	}
	if (SinceSent > 21.f)
	{
		SinceSent = 0.f;
		const FName Zone = HerZone();
		const UDHStealthSubsystem* S = UDHStealthSubsystem::Get(this);
		if (Zone.IsNone() || !S)
		{
			return;
		}
		// where they know something they go there in numbers; elsewhere two more walk about
		FVector At;
		const bool bKnown = S->AlarmOf(Zone) >= EDHAlarm::Searching && LastKnown(Zone, At);
		if (!bKnown)
		{
			TArray<const FDHShipPlace*> Some;
			for (const FDHShipPlace& P : FDHShipPlan::Get().Ship.Places)
			{
				const FDHShipRoom* R = FDHShipPlan::Get().Room(P.Room);
				if (R && R->Zone == Zone && (P.Duty == TEXT("Look") || P.Duty == TEXT("Guard")))
				{
					Some.Add(&P);
				}
			}
			if (Some.IsEmpty())
			{
				return;
			}
			At = Ship->ToWorld(Some[FMath::RandHelper(Some.Num())]->At);
		}
		Send(false, Zone, bKnown ? 3 : 2, bKnown ? 9 : 4, At);
	}
}

void UDHAirshipMission::Roof(float Dt)
{
	using namespace DHAirshipLocal;
	UDHMechBattle* B = UDHMechBattle::Get(this);
	if (!B)
	{
		return;
	}
	if (B->IsAboard())
	{
		Say(TEXT("OnRoof"));
		Say(TEXT("MechThere"));
		Say(TEXT("InMech"));
		return;
	}
	SinceMech += Dt;
	if (!Has(TEXT("OnRoof")))
	{
		return;
	}
	if (B->IsExtractionThere())
	{
		SinceMech = 0.f;
		Say(TEXT("MechThere"));
	}
	else if (const UDHDeliverySubsystem* Hands = UDHDeliverySubsystem::Get(this); SinceMech > 14.f && !(Hands && Hands->StateOf(B->Save().Fetch) == EDHMachineState::Coming))
	{
		SinceMech = 0.f;
		// in the ring, on the side of it where she is not
		FVector P;
		FVector At = FloorOf(TEXT("roof.middle"));
		if (Feet(P) && FVector::Dist2D(Ship->ToShip(P), At) < 700.)
		{
			At.X += Ship->ToShip(P).X > At.X ? -350. : 900.;
		}
		B->SendExtraction(Ship->ToWorld(At), Ship->GetActorRotation().Yaw);
	}
}

void UDHAirshipMission::LastFight()
{
	UDHMechBattle* B = UDHMechBattle::Get(this);
	if (!B)
	{
		return;
	}
	switch (B->GetState())
	{
	case EDHBattle::None:
		B->Deploy(DHAirshipLocal::Battle, Station->GetActorLocation(), 0.f);
		break;
	case EDHBattle::Guard:
		B->Begin();
		break;
	case EDHBattle::Won:
		Say(TEXT("BattleWon"));
		break;
	case EDHBattle::Lost:
		Lost = Lost < 0.f ? GetWorld()->GetTimeSeconds() : Lost;
		if (GetWorld()->GetTimeSeconds() - Lost > 3.f)
		{
			Lost = -1.f;
			Story()->FallBack();
		}
		break;
	default:
		break;
	}
}

void UDHAirshipMission::Away(float)
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Me = PC ? PC->GetPawn() : nullptr;
	if (Me && InState > 5.f && Ship->GetStage() == EDHShipStage::Landed && !Ship->Holds(Me->GetActorLocation(), 500.f))
	{
		Ship->Leave();
		Arrange();
	}
}

// ---------------------------------------------------------------------------------------------- alarm
bool UDHAirshipMission::LastKnown(FName Zone, FVector& Out) const
{
	const UDHStealthSubsystem* S = UDHStealthSubsystem::Get(this);
	EDHAlarm Best = EDHAlarm::Suspicious;
	bool bFound = false;
	if (S)
	{
		for (const TWeakObjectPtr<UDHSensesComponent>& G : S->All())
		{
			if (G.IsValid() && G->Zone == Zone && G->GetMood() > Best)
			{
				Best = G->GetMood();
				Out = G->GetKnown();
				bFound = true;
			}
		}
	}
	return bFound;
}

int32 UDHAirshipMission::Send(bool bStation, FName Zone, int32 Number, int32 Cap, const FVector& World)
{
	UDHShipCrew* C = bStation ? StationCrew : ShipCrew;
	int32& Sent = Page.Sent.FindOrAdd(Zone);
	Number = FMath::Min(Number, Cap - Sent);
	if (!C || Number <= 0 || Zone.IsNone())
	{
		return 0;
	}
	const FVector At = bStation ? Station->ToStation(World) : Ship->ToShip(World);
	const int32 Came = C->Reinforce(Zone, Number, At);
	Sent += Came;
	if (Came)
	{
		UE_LOG(LogDHAirshipMission, Display, TEXT("%d more for %s"), Came, *Zone.ToString());
	}
	return Came;
}

void UDHAirshipMission::Alarm(FName Zone, EDHAlarm New, EDHAlarm Old)
{
	if (!bUp || !IsMine() || !Story()->IsLive() || New <= Old || New < EDHAlarm::Searching)
	{
		return;
	}
	FVector At;
	if (!LastKnown(Zone, At))
	{
		return;
	}
	if (DHAirshipLocal::IsStation(Zone))
	{
		if (New >= EDHAlarm::Alerted)
		{
			StationAlarm(Zone, At);
		}
		else if (Watch)
		{
			Watch->LookOver(At, 14.f);
		}
		return;
	}
	if (New >= EDHAlarm::Alerted)
	{
		const bool bAfter = Has(TEXT("Turned"));
		Call(TEXT("ShipAlarm"), false, DHAirshipLocal::ZoneName(Zone));
		if (const double Now = GetWorld()->GetTimeSeconds(); Now - SirenAt > 40.)
		{
			SirenAt = Now;
			FDHStock::Play(this, TEXT("SW_DH_Siren"), At + FVector(0., 0., 300.), 0.5f, 1.22f, 7000.f);
		}
		Send(false, Zone, bAfter ? 3 : 2, bAfter ? 9 : 4, At);
	}
}

/** Somebody has cried out. From now on it is harder to get aboard: more men at every way in, and the side doors are locked. */
void UDHAirshipMission::StationAlarm(FName Zone, const FVector& At)
{
	const bool bFirst = !Page.bStationAlarm;
	Page.bStationAlarm = true;
	Call(TEXT("StationAlarm"), false);
	if (Watch)
	{
		Watch->LookOver(At, 25.f);
	}
	if (UDHMechBattle* B = UDHMechBattle::Get(this))
	{
		B->Watch(At, 40.f);
	}
	Send(true, Zone, 3, 6, At);
	if (!bFirst)
	{
		return;
	}
	// the hand siren on the house of the commander: heard at every gate
	FDHStock::Play(this, TEXT("SW_DH_Siren"), Station->ToWorld(FVector(0., 0., 1400.)), 0.9f, 1.f, 42000.f);
	StationCrew->Rouse();
	if (UDHLockSubsystem* L = UDHLockSubsystem::Get(this))
	{
		for (const FDHShipDoor& D : FDHShipPlan::Get().Station.Doors)
		{
			if (!D.Lock.Id.IsNone())
			{
				L->SetOpen(D.Lock.Id, false);
			}
		}
	}
	static const TPair<const TCHAR*, const TCHAR*> Feet_[] = {{TEXT("Apron"), TEXT("ramp.sergeant")}, {TEXT("Cargo"), TEXT("bridge.foot")}, {TEXT("Yard"), TEXT("gantry.foot")}, {TEXT("Fuel"), TEXT("hatch.foot")}};
	for (const TPair<const TCHAR*, const TCHAR*>& F : Feet_)
	{
		if (const FDHShipPlace* P = FDHShipPlan::Get().Station.Place(F.Value); P && Zone != F.Key)
		{
			Send(true, F.Key, 2, 6, Station->ToWorld(P->At));
		}
	}
}

/** A light cone or a camera has her. The first time they go and look, the second time soon after everybody comes. */
void UDHAirshipMission::Saw(FName Zone, const FVector& At, bool bCamera)
{
	UDHStealthSubsystem* S = UDHStealthSubsystem::Get(this);
	if (!bUp || !S)
	{
		return;
	}
	const bool bAgain = SinceSaw < 45.f;
	SinceSaw = 0.f;
	if (bCamera)
	{
		Call(TEXT("Seen"), false, DHAirshipLocal::ZoneName(Zone));
	}
	S->Raise(Zone, bAgain ? EDHAlarm::Alerted : EDHAlarm::Searching, At);
	Watch->LookOver(At, 12.f);
}

// ---------------------------------------------------------------------------------------------- what is heard and read
void UDHAirshipMission::Call(FName What, bool bOnce, const FText& Zone)
{
	if (bOnce && Page.Called.Contains(What))
	{
		return;
	}
	Page.Called.AddUnique(What);
	const FText* T = FDHShipPlan::Get().Calls.Find(What);
	if (!T || (!bOnce && VoiceLeft > 3.f))
	{
		return;
	}
	FFormatNamedArguments A;
	A.Add(TEXT("zone"), Zone);
	Voice = FText::Format(*T, A);
	const bool bAshore = (!Ship->IsFlying() && (State() == TEXT("Infiltrate") || State() == TEXT("Travel"))) || What == TEXT("Farewell");
	Mouth = bAshore ? LOCTEXT("StationSpeaker", "Loudspeakers of the station") : LOCTEXT("ShipSpeaker", "Loudspeakers of the ship");
	VoiceLeft = 5.5f;
	FVector P;
	if (Feet(P))
	{
		FDHStock::Play(this, TEXT("SW_DH_Radio"), P + FVector(0, 0, 260.f), 0.7f, 1.f, 4000.f);
	}
}

void UDHAirshipMission::OnHud(AHUD* Hud, UCanvas* Canvas)
{
	using namespace DHCombatDraw;
	if (!Hud || !Canvas || Hud->GetWorld() != GetWorld() || VoiceLeft <= 0.f || !bUp || UDHTitleSubsystem::Covers(GetWorld()) || UDHShipScene::IsPlaying(GetWorld()))
	{
		return;
	}
	const float K = FMath::Max(Canvas->SizeY / 900.f, 0.5f), A = FMath::Clamp(FMath::Min(VoiceLeft * 2.f, (5.5f - VoiceLeft) * 5.f), 0.f, 1.f);
	const FSlateFontInfo Low = Type("Bold", 9.f * K), Main = Type("Italic", 15.f * K);
	const float Wide = FMath::Max(Measure(Voice, Main).X, Measure(Mouth, Low).X) + 48.f * K;
	const FVector2D At((Canvas->SizeX - Wide) * 0.5f, 112.f * K);
	Box(Canvas, At, FVector2D(Wide, 50.f * K), Ink(0.6f * A));
	Box(Canvas, At, FVector2D(3.f * K, 50.f * K), Hex(TEXT("C9A66B"), A));
	Write(Canvas, FVector2D(Canvas->SizeX * 0.5f, At.Y + 6.f * K), Mouth.ToUpper(), Low, Hex(TEXT("C9A66B"), A), 0.5f);
	Write(Canvas, FVector2D(Canvas->SizeX * 0.5f, At.Y + 21.f * K), Voice, Main, Paper(A), 0.5f);
}

FText UDHAirshipMission::Second() const
{
	const FDHStoryState* Row = IsMine() ? Story()->Row() : nullptr;
	if (!Row || !bUp || !IsValid(Station))
	{
		return FText::GetEmpty();
	}
	const UDHStealthSubsystem* S = UDHStealthSubsystem::Get(this);
	const FName Now = Row->Id;
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Me = PC ? PC->GetPawn() : nullptr;
	if (Now == TEXT("Travel") && Me)
	{
		const double Far = FMath::Max(FVector::Dist2D(Me->GetActorLocation(), Station->GetActorLocation()) / 100. - 200., 0.);
		return Far < 995. ? FText::Format(LOCTEXT("Metres", "{0} m"), FMath::RoundToInt(Far / 5.) * 5) : FText::Format(LOCTEXT("Km", "{0} km"), FText::AsNumber(FMath::RoundToDouble(Far / 100.) / 10.));
	}
	if (Now == TEXT("LastFight"))
	{
		const UDHMechBattle* B = UDHMechBattle::Get(this);
		return B ? B->Line() : FText::GetEmpty();
	}
	if ((Now == TEXT("Roof") || Now == TEXT("Board")) && !Has(TEXT("OnRoof")))
	{
		return LOCTEXT("GetUp", "She will only find you on the roof");
	}
	if (Now == TEXT("Away") && Me && IsValid(Ship) && Ship->Holds(Me->GetActorLocation(), 500.f))
	{
		return LOCTEXT("GetOff", "Get off the ship, she is casting off");
	}
	if (const UDHVentSubsystem* V = Now == TEXT("Escape") ? UDHVentSubsystem::Get(this) : nullptr; V && V->IsInside() && V->Where() == DHAirshipLocal::ArchiveVent)
	{
		return LOCTEXT("ThroughShaft", "The archive is locked. The shaft leads on to the pantry");
	}
	if (S && S->After() > 0)
	{
		return LOCTEXT("After", "They are after you");
	}
	return Row->Hint;
}

bool UDHAirshipMission::Aim(FVector2D& Out) const
{
	if (!bUp || !IsValid(Station))
	{
		return false;
	}
	Out = FVector2D(Station->GetActorLocation());
	return true;
}

FString UDHAirshipMission::Report() const
{
	if (!bUp)
	{
		return TEXT("the airship mission is not up");
	}
	static const TCHAR* Scenes[] = {TEXT("none"), TEXT("hears"), TEXT("hides"), TEXT("plays"), TEXT("over")};
	return FString::Printf(TEXT("%s in room %s, scene %s, cast %.1f, plans %d, archive shut %d, station alarm %d, keys %d, sent [%s], called [%s] | %s | %s | %s | %s | %s"), *State().ToString(), *RoomNow.ToString(), Scenes[int32(Scene)], Page.Cast, Page.bPlans, Page.bShut,
		Page.bStationAlarm, Page.Keys.Num(), *FString::JoinBy(Page.Sent, TEXT(" "), [](const TPair<FName, int32>& P) { return FString::Printf(TEXT("%s %d"), *P.Key.ToString(), P.Value); }),
		*FString::JoinBy(Page.Called, TEXT(" "), [](FName N) { return N.ToString(); }), Ship ? *Ship->Report() : TEXT("no ship"), ShipFrame ? *ShipFrame->Report() : TEXT(""), ShipCrew ? *ShipCrew->Report() : TEXT(""), StationCrew ? *StationCrew->Report() : TEXT(""), Watch ? *Watch->Report() : TEXT(""));
}

// ---------------------------------------------------------------------------------------------- for tests
void UDHAirshipMission::TestPut(FVector Metres, float Yaw, bool bStation)
{
	ADHAvocet* A = FDHState::OnFoot(this);
	const AActor* On = bStation ? static_cast<const AActor*>(Station) : static_cast<const AActor*>(Ship);
	if (!A || !On)
	{
		return;
	}
	const float Turn = On->GetActorRotation().Yaw + Yaw;
	A->SetActorLocationAndRotation(On->GetActorTransform().TransformPosition(Metres * 100.) + FVector(0, 0, A->GetSimpleCollisionHalfHeight() + 4.f), FRotator(0, Turn, 0), false, nullptr, ETeleportType::TeleportPhysics);
	if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
	{
		PC->SetControlRotation(FRotator(-6.f, Turn, 0));
	}
}

bool UDHAirshipMission::HadBefore() const
{
	const UDHWorldProgress* W = UDHWorldProgress::Get(this);
	const FDHMissionDef* M = FDHMissionBook::Get().Missions.FindByPredicate([](const FDHMissionDef& X) { return X.Story == DHAirshipLocal::Tale; });
	return W && M && W->Now().Missions.Contains(M->Id);
}

bool UDHAirshipMission::TestAt(FName To)
{
	using namespace DHAirshipLocal;
	UDHStorySubsystem* S = Story();
	const FDHStoryDef* D = FDHStoryBook::Get().Story(Tale);
	if (!S || !D || D->Find(To) == INDEX_NONE)
	{
		return false;
	}
	if (!S->Story().IsNone())
	{
		S->Abandon();
	}
	TakeDown(true);
	S->Begin(Tale);
	return StartAt(To);
}

bool UDHAirshipMission::StartAt(FName To)
{
	using namespace DHAirshipLocal;
	UDHStorySubsystem* S = Story();
	const FDHStoryDef* D = FDHStoryBook::Get().Story(Tale);
	const int32 I = D ? D->Find(To) : INDEX_NONE;
	if (!S || I == INDEX_NONE)
	{
		return false;
	}
	const auto After = [D, I](const TCHAR* Id) { return I >= D->Find(Id); };
	const auto Put = [this](const TCHAR* Place)
	{
		if (const FDHShipPlace* P = FDHShipPlan::Get().Ship.Place(Place))
		{
			TestPut(P->At / 100., P->Yaw, false);
		}
	};
	if (!bUp || I == 0)
	{
		return bUp;
	}
	if (!After(TEXT("Stowed")))
	{
		// in the sand before the mouth of the old water pipe, from where one of the quiet ways begins: not before the gate, under the eyes of the guards
		TestPut(FVector(FDHShipPlan::Get().StationHalf.X / 100. + 38., 132., 0.), 180.f, true);
		ADHAvocet* Her = FDHState::OnFoot(this);
		FVector G, N;
		if (Her && FDHStock::Ground(GetWorld(), Her->GetActorLocation(), G, N, 4000.f, 20000.f))
		{
			Her->SetActorLocation(G + FVector(0, 0, Her->GetSimpleCollisionHalfHeight() + 4.f), false, nullptr, ETeleportType::TeleportPhysics);
		}
	}
	else if (!After(TEXT("Climb")))
	{
		Put(TEXT("hold.start"));
	}
	else
	{
		Ship->TakeOff();
		Ship->Skip(130.f);
		Arrange();
		Put(!After(TEXT("Lock")) ? TEXT("hold.start") : !After(TEXT("Plans")) ? TEXT("anteroom.lock") : TEXT("archive.plans"));
		if (After(TEXT("Plans")))
		{
			UDHLockSubsystem::Get(this)->SetOpen(ArchiveLock, true);
		}
		if (After(TEXT("Discovery")))
		{
			Page.bPlans = true;
			if (UDHPlayerProgress* P = UDHPlayerProgress::Get(this); P->Count(Plans) < 1)
			{
				P->Give(Plans, 1);
			}
		}
		if (After(TEXT("Escape")))
		{
			Scene = EScene::Plays;
			Dark();
			if (!After(TEXT("Roof")))		// out of a shaft nobody can be set down anywhere else
			{
				UDHVentSubsystem::Get(this)->PutIn(ArchiveVent, VentHere, true);
			}
		}
		if (After(TEXT("Roof")))
		{
			Ship->Skip(Home + 10.f);
			Arrange();
			TestPut(FVector(-44., 6., 72.), 180.f, false);
		}
	}
	const bool bDone = S->Jump(To);
	UE_LOG(LogDHAirshipMission, Display, TEXT("set to %s: %s"), *To.ToString(), *Report());
	return bDone;
}

static FAutoConsoleCommandWithWorldAndArgs GDHAirshipAt(TEXT("dh.AirshipAt"), TEXT("Sets the airship mission to the beginning of a state (Travel, Infiltrate, Stowed, Climb, Lock, Plans, Discovery, Escape, Roof, Board, LastFight, Away); without one it says how it stands."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		if (UDHAirshipMission* M = World ? World->GetSubsystem<UDHAirshipMission>() : nullptr)
		{
			if (Args.Num())
			{
				M->TestAt(*Args[0]);
			}
			UE_LOG(LogDHAirshipMission, Display, TEXT("%s"), *M->Report());
		}
	}));

#undef LOCTEXT_NAMESPACE
