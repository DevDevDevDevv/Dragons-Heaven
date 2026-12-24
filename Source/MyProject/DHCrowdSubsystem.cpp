#include "DHCrowdSubsystem.h"

#include "DHInteract.h"

#include "DHBoutique.h"
#include "DHKeys.h"
#include "DHStreets.h"

#include "DHCityData.h"
#include "DHCivilian.h"
#include "DHCombatDraw.h"
#include "DHHangar.h"
#include "DHMissions.h"
#include "DHProgress.h"
#include "DHHoverVehicle.h"
#include "DHMechSubsystem.h"
#include "DHMech.h"
#include "DHTitleSubsystem.h"
#include "DHTram.h"
#include "SDHTalkCard.h"
#include "Animation/AnimSequenceTransformProviderData.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "CanvasItem.h"
#include "DHSky.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedSkinnedMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "HAL/IConsoleManager.h"
#include "Rendering/SlateRenderer.h"
#include "Styling/CoreStyle.h"
#include "Widgets/SViewport.h"

namespace DHCrowd
{
	static int32 GShow = 1;
	static FAutoConsoleVariableRef CShow(TEXT("dh.Crowd"), GShow, TEXT("0: the city is empty, 1: the people are there."));

	using EState = FDHResident::EState;

	static float Hash01(int32 A, int32 B = 0)
	{
		return float(FCrc::MemCrc32(&A, 4, uint32(B) * 2654435761u + 77u) & 0xFFFFFF) / 16777215.f;
	}

	static FVector2f Right(const FVector2f& D) { return FVector2f(-D.Y, D.X); }

	/** Frames for which both pictures of a person are there when one takes over from the other. */
	constexpr int32 Overlap = 6;

	static bool Walking(EDHCivilClip C) { return C >= EDHCivilClip::WalkF; }

	/** Lamps are lit: work is over, the inns and the squares fill. */
	static bool Evening(float Hour) { return Hour > 18.7f || Hour < 5.f; }
}

UDHCrowdSubsystem::UDHCrowdSubsystem() = default;

bool UDHCrowdSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

APlayerController* UDHCrowdSubsystem::Player() const
{
	return GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
}

void UDHCrowdSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	if (!InWorld.GetMapName().Contains(TEXT("DH_OpenWorld")))
	{
		return;
	}
	City = LoadObject<UDHCityData>(nullptr, TEXT("/Game/DragonsHeaven/City/DA_DH_City.DA_DH_City"));
	Kit = LoadObject<UDHCivilKit>(nullptr, TEXT("/Game/DragonsHeaven/Characters/Civilians/DA_DH_Civil.DA_DH_Civil"));
	if (!City || !Kit || City->Nodes.IsEmpty() || Kit->Pieces.IsEmpty() || Kit->Clips.Num() < int32(EDHCivilClip::Num))
	{
		City = nullptr;
		return;
	}
	FActorSpawnParameters Spawn;
	Spawn.ObjectFlags |= RF_Transient;
	Host = InWorld.SpawnActor<AActor>(Spawn);
	USceneComponent* Root = NewObject<USceneComponent>(Host, TEXT("Root"));
	Host->SetRootComponent(Root);
	Root->RegisterComponent();
	Host->SetActorLocation(FVector(City->Center, 0));
	Crowds.SetNum(Kit->Pieces.Num() * 2);                       // the second half: the same pieces without a shadow, for people far off
	Players.SetNum(Kit->Pieces.Num() * 2);
	for (const FDHCivilPiece& P : Kit->Pieces)
	{
		// glasses and jewels are not worth drawing across a street
		const FString N = P.Name.ToString();
		Small.Add(N == TEXT("gear_glasses") || N == TEXT("gear_earrings") || N == TEXT("gear_necklace"));
	}
	Populate();
	for (int32 I = 0; I < NearCount + 12; ++I)		// some more than are shown: they are needed a moment longer while people change over
	{
		Figures.Add(InWorld.SpawnActor<ADHCivilian>(Spawn));
	}
	HudHandle = AHUD::OnHUDPostRender.AddUObject(this, &UDHCrowdSubsystem::OnHud);
}

void UDHCrowdSubsystem::Deinitialize()
{
	AHUD::OnHUDPostRender.Remove(HudHandle);
	CloseTalk();
	Soften(false);
	Super::Deinitialize();
}

// ---------------------------------------------------------------------------------------------- who lives here
int32 UDHCrowdSubsystem::AddPerson(EDHCivilJob Job, int32 Spot, int32 Seed)
{
	const int32 I = People.AddDefaulted();
	FDHResident& P = People[I];
	P.Job = Job;
	const FDHCitySpot* S = City->Spots.IsValidIndex(Spot) ? &City->Spots[Spot] : nullptr;
	if (S)
	{
		P.Quarter = S->Quarter;
		P.Goods = S->Goods;
		P.At = S->At;
		P.Node = S->Node;
	}
	P.Lane = Dice.FRand();
	P.Pace = Dice.FRandRange(.90f, 1.08f);
	// nobody may look like a neighbour, nor like the last few who were made
	for (int32 Try = 0; Try < 10; ++Try)
	{
		Kit->Dress(Seed + Try * 100003, Job, P.Quarter, P.Goods, P.Look);
		bool bTwin = false;
		for (int32 K = I - 1; K >= 0 && !bTwin; --K)
		{
			const bool bNeighbour = I - K <= 24 || FVector::DistSquaredXY(People[K].At, P.At) < FMath::Square(2200.f);
			bTwin = bNeighbour && P.Look.LooksLike(People[K].Look) && !(Job == EDHCivilJob::Guard && People[K].Look.Face != P.Look.Face);
		}
		if (!bTwin)
		{
			break;
		}
	}
	return I;
}

void UDHCrowdSubsystem::Populate()
{
	Dice.Initialize(4171);
	const int32 NumSpots = City->Spots.Num();
	Owner.Init(-1, NumSpots);
	Net.SetNum(City->Nodes.Num());
	for (int32 E = 0; E < City->Edges.Num(); ++E)
	{
		const FDHCityEdge& G = City->Edges[E];
		const float L = FVector::Dist2D(City->Nodes[G.A], City->Nodes[G.B]);
		Net[G.A].Add({G.B, E, L});
		Net[G.B].Add({G.A, E, L});
	}
	Cost.SetNum(Net.Num());
	Came.SetNum(Net.Num());
	Stamp.Init(0, Net.Num());
	OnSquare.Init(0, NumSpots);
	for (int32 S = 0; S < NumSpots; ++S)
	{
		const FDHCitySpot& K = City->Spots[S];
		for (const FDHCityPlace& Q : City->Places)
		{
			OnSquare[S] |= Q.Kind == EDHPlace::Square && FVector2D::DistSquared(Q.At, FVector2D(K.At)) < FMath::Square(6000.0);
		}
		if (K.Group >= 0)
		{
			if (Groups.Num() <= K.Group)
			{
				Groups.SetNum(K.Group + 1);
			}
			Groups[K.Group].Add(S);
		}
		if (K.Node < 0)
		{
			continue;
		}
		switch (K.Kind)
		{
		case EDHSpot::Work: Works.Add(S); break;
		case EDHSpot::Carry: Loads.Add(S); break;
		case EDHSpot::Guard: GuardNodes.Add(K.Node); break;
		case EDHSpot::Sell: break;
		case EDHSpot::Board: break;
		default: Public.Add(S);
		}
	}
	const double Now = GetWorld()->GetTimeSeconds();
	const auto Station = [&](int32 I, int32 S, bool bHome)
	{
		FDHResident& P = People[I];
		P.Spot = S;
		P.Home = bHome ? S : -1;
		Owner[S] = I;
		Settle(I);
		P.Yaw = P.WantYaw;
		P.Left *= Dice.FRandRange(.03f, 1.f);		// somewhere in the middle of their stay, or the squares would empty all at once
		P.Began = Now - Dice.FRandRange(0.f, 20.f);
	};

	const FDHCityMark* House = City->Mark(TEXT("research_desk"));
	Engineer = -1;
	int32 Seed = 1;
	for (int32 S = 0; S < NumSpots; ++S)
	{
		const FDHCitySpot& K = City->Spots[S];
		if (K.Kind == EDHSpot::Sell)
		{
			// one behind every counter, now and then two
			bool bFirst = true;
			if (Groups.IsValidIndex(K.Group))
			{
				for (int32 O : Groups[K.Group])
				{
					bFirst &= !(O < S && City->Spots[O].Kind == EDHSpot::Sell);
				}
			}
			const bool bThere = Dice.FRand() < (bFirst ? .88f : .22f);
			// the head engineer never stays away: without them nothing can be researched
			const bool bHead = Engineer < 0 && House && FVector::Dist(House->At, K.At) < 500.0;
			if (bThere || bHead)
			{
				const int32 I = AddPerson(EDHCivilJob::Merchant, S, bThere ? Seed++ : 9001);
				Station(I, S, true);
				if (bHead)
				{
					Engineer = I;
					People[I].Title = NSLOCTEXT("DHCrowd", "Engineer", "Head engineer");
				}
			}
		}
		else if (K.Kind == EDHSpot::Guard)
		{
			Station(AddPerson(EDHCivilJob::Guard, S, Seed++), S, true);
		}
		else if (K.bStay)
		{
			Station(AddPerson(K.bWorker ? EDHCivilJob::Worker : EDHCivilJob::Citizen, S, Seed++), S, true);
		}
		else if (K.Kind == EDHSpot::Work && Dice.FRand() < .72f)
		{
			Station(AddPerson(EDHCivilJob::Worker, S, Seed++), S, Dice.FRand() < .45f);
		}
	}
	// who keeps which hours
	for (FDHResident& P : People)
	{
		const FDHCitySpot* K = City->Spots.IsValidIndex(P.Home) ? &City->Spots[P.Home] : nullptr;
		if (P.Job == EDHCivilJob::Merchant)
		{
			// food and fruit are sold into the night, cloth and pots by daylight; a few never close
			const bool bFood = P.Goods == 2 || P.Goods == 4;
			if (Dice.FRand() > (bFood ? .16f : .05f))
			{
				P.Comes = (bFood ? 6.f : 7.4f) + Dice.FRandRange(-.5f, .7f);
				P.Goes = (bFood ? 22.6f : 19.4f) + Dice.FRandRange(-.8f, .9f);
			}
		}
		else if (K && K->bStay)
		{
			if (House && FVector::Dist(House->At, K->At) < 4000.0)
			{
				P.Comes = 6.3f;
				P.Goes = 22.f;
			}
		}
		else if (P.Job == EDHCivilJob::Worker && Dice.FRand() > .18f)
		{
			// the day's shift; whoever has no fixed bench goes for a walk first
			P.Comes = 6.4f + Dice.FRandRange(-.6f, .6f);
			P.Goes = P.Home >= 0 ? 18.5f + Dice.FRandRange(-.5f, .8f) : 21.5f + Dice.FRandRange(-1.f, 1.5f);
		}
	}
	if (Engineer >= 0)
	{
		People[Engineer].Comes = 6.3f;
		People[Engineer].Goes = 22.f;
		People[Engineer].Goods = 5;		// drawings: they have lines and questions of their own
	}
	TArray<int32> Way;
	const auto OnTheRoad = [&](int32 I)
	{
		// somewhere along a way of their own
		Decide(I);
		FDHResident& P = People[I];
		if (P.State == DHCrowd::EState::Walk)
		{
			Walk(P, Dice.FRandRange(0.f, 9000.f));
			P.Yaw = P.WantYaw;
		}
	};
	// patrols go in twos through the garrison, the gate and along the avenue
	for (int32 K = 0; K < 14 && GuardNodes.Num(); ++K)
	{
		int32 Pair[2];
		for (int32 J = 0; J < 2; ++J)
		{
			Pair[J] = AddPerson(EDHCivilJob::Guard, -1, Seed++);
			FDHResident& P = People[Pair[J]];
			P.Node = GuardNodes[K % GuardNodes.Num()];
			P.At = City->Nodes[P.Node];
			P.Lane = J ? .85f : .25f;
			P.Pace = 1.f;
		}
		People[Pair[0]].Friend = Pair[1];
		People[Pair[1]].Friend = Pair[0];
		People[Pair[1]].bLeads = false;
		OnTheRoad(Pair[0]);
	}
	for (int32 K = 0; K < Loads.Num() + 14 && Loads.Num(); ++K)
	{
		const int32 I = AddPerson(EDHCivilJob::Porter, Loads[K % Loads.Num()], Seed++);
		if (K % 4)
		{
			People[I].Comes = 5.f + Dice.FRand();
			People[I].Goes = 19.f + Dice.FRand() * 2.f;
		}
		OnTheRoad(I);
	}
	// everybody else: on a bench, in a chat, at a stall, or on the way there
	for (int32 K = 0; K < Strollers && Public.Num(); ++K)
	{
		const bool bPair = Dice.FRand() < .26f && K + 1 < Strollers;
		int32 S = Public[Dice.RandHelper(Public.Num())];
		for (int32 T = 0; T < 3 && (Occupied(S) || !OnSquare[S]); ++T)
		{
			S = Public[Dice.RandHelper(Public.Num())];
		}
		const int32 I = AddPerson(EDHCivilJob::Citizen, S, Seed++);
		if (Dice.FRand() > .36f)
		{
			// most sleep at night, some long, some hardly; the rest are out at all hours: the city never lies empty
			People[I].Comes = Dice.FRandRange(4.8f, 8.4f);
			People[I].Goes = FMath::Fmod(Dice.FRandRange(20.8f, 26.f), 24.f);
		}
		if (bPair)
		{
			const int32 J = AddPerson(EDHCivilJob::Citizen, S, Seed++);
			People[I].Friend = J;
			People[J].Friend = I;
			People[J].bLeads = false;
			People[J].Comes = People[I].Comes;
			People[J].Goes = People[I].Goes;
			People[I].Lane = .2f;
			People[J].Lane = .8f;
			People[J].Pace = People[I].Pace;
			++K;
			OnTheRoad(I);
		}
		else if (Dice.FRand() < .72f && !Occupied(S))
		{
			Station(I, S, false);
		}
		else
		{
			OnTheRoad(I);
		}
	}
	// the watch of the night: more patrols once the lamps are lit, through every quarter
	for (int32 K = 0; K < 16 && GuardNodes.Num() && Public.Num(); ++K)
	{
		int32 Pair[2];
		const int32 From = City->Spots[Public[Dice.RandHelper(Public.Num())]].Node;
		for (int32 J = 0; J < 2; ++J)
		{
			Pair[J] = AddPerson(EDHCivilJob::Guard, -1, Seed++);
			FDHResident& P = People[Pair[J]];
			P.Node = From;
			P.At = City->Nodes[P.Node];
			P.Lane = J ? .85f : .25f;
			P.Pace = 1.f;
			P.Comes = 18.8f;
			P.Goes = 6.f;
		}
		People[Pair[0]].Friend = Pair[1];
		People[Pair[1]].Friend = Pair[0];
		People[Pair[1]].bLeads = false;
		OnTheRoad(Pair[0]);
	}
}

// ---------------------------------------------------------------------------------------------- the hours of the day
bool UDHCrowdSubsystem::IsAbout(const FDHResident& P) const
{
	return P.Comes == P.Goes || UDHSkySubsystem::Within(Hour, P.Comes, P.Goes);
}

bool UDHCrowdSubsystem::Retire(int32 I)
{
	const int32 F = People[I].Friend;
	if (!People[I].bLeads || !Unseen(I) || (F >= 0 && (!Unseen(F) || People[F].State == DHCrowd::EState::Ride)))
	{
		return false;
	}
	for (const int32 W : {I, F})
	{
		if (W < 0)
		{
			continue;
		}
		FDHResident& P = People[W];
		if (Owner.IsValidIndex(P.Spot) && Owner[P.Spot] == W)
		{
			Owner[P.Spot] = -1;
		}
		P.Spot = -1;
		P.Way.Reset();
		P.Aside = P.Seated = 0;
		P.State = DHCrowd::EState::Home;
		P.At = FVector(City->Center, 0) - FVector(1.0e7, 0, 0);		// behind a door, far from everything that asks who is near
		P.Left = Dice.FRandRange(2.f, 6.f);
	}
	return true;
}

void UDHCrowdSubsystem::Return(int32 I, bool bNow)
{
	FDHResident& P = People[I];
	P.Left = Dice.FRandRange(2.f, 6.f);
	if (P.Home >= 0)
	{
		if (Occupied(P.Home) || (!bNow && FVector::DistSquared(City->Spots[P.Home].At, Eye) < FMath::Square(4500.0)))
		{
			return;
		}
		P.Spot = P.Home;
		Owner[P.Home] = I;
		Settle(I);
		P.Yaw = P.WantYaw;
		return;
	}
	if (Public.IsEmpty())
	{
		return;
	}
	for (int32 T = 0; T < 10; ++T)
	{
		const int32 S = P.Job == EDHCivilJob::Porter && Loads.Num() ? Loads[Dice.RandHelper(Loads.Num())] : Public[Dice.RandHelper(Public.Num())];
		const FDHCitySpot& K = City->Spots[S];
		if (K.Node < 0 || (!bNow && FVector::DistSquared(K.At, Eye) < FMath::Square(9000.0)))
		{
			continue;
		}
		for (const int32 W : {I, P.Friend})
		{
			if (W >= 0)
			{
				People[W].State = DHCrowd::EState::Stay;
				People[W].Node = K.Node;
				People[W].At = City->Nodes[K.Node];
				People[W].NextFidget = 0;
				People[W].Left = Dice.FRandRange(.05f, 1.f);
				People[W].Behind = GetWorld()->GetTimeSeconds();
			}
		}
		if (bNow && P.Friend < 0 && P.Job == EDHCivilJob::Citizen && Dice.FRand() < .7f && !Occupied(S))
		{
			P.Spot = S;
			Owner[S] = I;
			Settle(I);
			P.Yaw = P.WantYaw;
			P.Left *= Dice.FRandRange(.03f, 1.f);
		}
		return;
	}
}

/** The clock has jumped, or the player comes back to the city after a while: everybody is where they would be by now. */
void UDHCrowdSubsystem::KeepHours()
{
	for (int32 I = 0; I < People.Num(); ++I)
	{
		FDHResident& P = People[I];
		if (!P.bLeads || I == Speaker || P.State == DHCrowd::EState::Ride)
		{
			continue;
		}
		const bool bHome = P.State == DHCrowd::EState::Home, bAbout = IsAbout(P);
		if (bHome && bAbout)
		{
			Return(I, true);
		}
		else if (!bHome && !bAbout)
		{
			for (const int32 W : {I, P.Friend})
			{
				if (W >= 0)
				{
					Disembody(W);
					Undraw(W);
				}
			}
			Retire(I);
		}
	}
}

// ---------------------------------------------------------------------------------------------- finding the way
bool UDHCrowdSubsystem::FindWay(int32 From, int32 To, TArray<int32>& Out)
{
	Out.Reset();
	if (!Net.IsValidIndex(From) || !Net.IsValidIndex(To))
	{
		return false;
	}
	++Search;
	struct FOpen { float F; int32 N; bool operator<(const FOpen& O) const { return F < O.F; } };
	TArray<FOpen, TInlineAllocator<256>> Open;
	const FVector Goal = City->Nodes[To];
	Cost[From] = 0;
	Came[From] = -1;
	Stamp[From] = Search;
	Open.HeapPush({0, From});
	int32 Steps = 0;
	while (Open.Num() && ++Steps < 4000)
	{
		FOpen O;
		Open.HeapPop(O, EAllowShrinking::No);
		if (O.N == To)
		{
			for (int32 N = To; N >= 0; N = Came[N])
			{
				Out.Add(N);
			}
			Algo::Reverse(Out);
			return true;
		}
		for (const FLink& L : Net[O.N])
		{
			// a little whim in the price of a street keeps them from all taking the same one
			const float G = Cost[O.N] + L.Length * (1.f + .35f * DHCrowd::Hash01(L.Edge, Search));
			if (Stamp[L.To] != Search || G < Cost[L.To])
			{
				Stamp[L.To] = Search;
				Cost[L.To] = G;
				Came[L.To] = O.N;
				Open.HeapPush({G + float(FVector::Dist2D(City->Nodes[L.To], Goal)), L.To});
			}
		}
	}
	return false;
}

void UDHCrowdSubsystem::Lay(FDHResident& P, const TArray<int32>& Nodes, const FDHCitySpot* End)
{
	const auto Local = [this](const FVector& V) { return FVector2f(V.X - City->Center.X, V.Y - City->Center.Y); };
	TArray<FVector2f, TInlineAllocator<128>> Raw;
	Raw.Add(Local(P.At));
	FVector2f In = FVector2f::ZeroVector;
	float InOff = 0;
	for (int32 I = 0; I < Nodes.Num(); ++I)
	{
		const FVector2f N = Local(City->Nodes[Nodes[I]]);
		FVector2f Out = FVector2f::ZeroVector;
		float Off = 0;
		if (I + 1 < Nodes.Num())
		{
			Out = (Local(City->Nodes[Nodes[I + 1]]) - N).GetSafeNormal();
			for (const FLink& L : Net[Nodes[I]])
			{
				if (L.To == Nodes[I + 1])
				{
					const FDHCityEdge& E = City->Edges[L.Edge];
					Off = FMath::Lerp(E.Near, E.Far, P.Lane);
				}
			}
		}
		const FVector2f R0 = DHCrowd::Right(In), R1 = DHCrowd::Right(Out);
		if (I == 0) { Raw.Add(N + R1 * Off); }
		else if (I + 1 == Nodes.Num()) { Raw.Add(N + R0 * InOff); }
		else
		{
			const float C = R0.X * R1.X + R0.Y * R1.Y;
			if (C > -.3f) { Raw.Add(N + (R0 * InOff + R1 * Off) / (1.f + C)); }
			else { Raw.Add(N + R0 * InOff); Raw.Add(N + R1 * Off); }
		}
		In = Out;
		InOff = Off;
	}
	if (End)
	{
		Raw.Add(Local(End->At));
	}
	// corners are walked round, not turned on the spot
	P.Way.Reset(Raw.Num() * 3);
	P.Way.Add(Raw[0]);
	for (int32 I = 1; I < Raw.Num(); ++I)
	{
		const FVector2f A = P.Way.Last(), B = Raw[I];
		if (I + 1 == Raw.Num())
		{
			P.Way.Add(B);
			break;
		}
		const FVector2f C = Raw[I + 1];
		const float L0 = (B - A).Size(), L1 = (C - B).Size();
		if (L0 < 5.f)
		{
			continue;
		}
		const float K = FMath::Min3(110.f, L0 * .48f, L1 * .48f);
		const FVector2f S = B - (B - A) * (K / L0), T = L1 > 1.f ? B + (C - B) * (K / L1) : B;
		P.Way.Add(S);
		P.Way.Add(S * .5625f + B * .375f + T * .0625f);
		P.Way.Add(S * .25f + B * .5f + T * .25f);
		P.Way.Add(S * .0625f + B * .375f + T * .5625f);
		P.Way.Add(T);
	}
	P.Next = 1;
	P.State = DHCrowd::EState::Walk;
	P.Seated = 0;
}

// ---------------------------------------------------------------------------------------------- what they do all day
void UDHCrowdSubsystem::Decide(int32 I)
{
	FDHResident& P = People[I];
	if (!P.bLeads && People.IsValidIndex(P.Friend))
	{
		// waits until the other one gets up
		P.Left = 6.f;
		return;
	}
	const bool bPair = P.Friend >= 0;
	int32 Best = -1, Second = -1, Node = -1;
	if (P.Job == EDHCivilJob::Guard)
	{
		if (P.Home >= 0 || GuardNodes.IsEmpty())
		{
			P.Left = 30.f;
			return;
		}
		Node = Dice.FRand() < .7f ? GuardNodes[Dice.RandHelper(GuardNodes.Num())] : City->Spots[Public[Dice.RandHelper(Public.Num())]].Node;
	}
	else
	{
		const bool bEvening = DHCrowd::Evening(Hour);
		const TArray<int32>& From = P.Job == EDHCivilJob::Worker && (!bEvening || P.Comes == P.Goes) ? Works : P.Job == EDHCivilJob::Porter ? (Dice.FRand() < .5f ? Loads : Works) : Public;
		float Score = -1;
		for (int32 T = 0; T < 80 && From.Num(); ++T)
		{
			const int32 S = From[Dice.RandHelper(From.Num())];
			const FDHCitySpot& K = City->Spots[S];
			if (S == P.Spot || K.Node < 0 || (Occupied(S) && P.Job != EDHCivilJob::Porter))
			{
				continue;
			}
			int32 Other = -1, Present = 0;
			bool bSeller = false;
			if (Groups.IsValidIndex(K.Group))
			{
				for (int32 O : Groups[K.Group])
				{
					if (Occupied(O))
					{
						Present += City->Spots[O].Kind != EDHSpot::Sell;
						bSeller |= City->Spots[O].Kind == EDHSpot::Sell;
					}
					else if (O != S && City->Spots[O].Kind == K.Kind && City->Spots[O].Node >= 0) { Other = O; }
				}
			}
			if (bPair && Other < 0)
			{
				continue;
			}
			const float D = FVector::Dist2D(K.At, P.At);
			// not next door, seldom across the whole city, gladly on a square; and rather to where somebody is already waiting for a chat
			float V = FMath::Clamp(D / 2200.f, 0.f, 1.f) * FMath::Clamp((13000.f - D) / 9000.f, .02f, 1.f) * (OnSquare[S] ? 2.4f : 1.f) * Dice.FRandRange(.5f, 1.f);
			V *= !bPair && K.Kind == EDHSpot::Talk ? (Present ? 1.5f : OnSquare[S] ? .9f : .5f) : 1.f;
			if (K.Kind == EDHSpot::Buy)
			{
				// nobody haggles with a closed shop
				V *= !bSeller ? .02f : bEvening ? .8f : 1.4f;
			}
			else if (bEvening)
			{
				V *= (K.Kind == EDHSpot::Stool ? 1.9f : K.Kind == EDHSpot::Talk ? 1.4f : K.Kind == EDHSpot::Look ? .5f : 1.f) * (OnSquare[S] ? 1.3f : 1.f);
			}
			if (V > Score)
			{
				Score = V;
				Best = S;
				Second = Other;
			}
		}
		if (P.Job == EDHCivilJob::Citizen && (Best < 0 || Dice.FRand() < .28f))
		{
			// a stroll for its own sake: keeps the streets moving, also when every bench is taken
			Best = Second = -1;
			double Near = MAX_dbl;
			for (int32 T = 0; T < 12 && Public.Num(); ++T)
			{
				const int32 S = Public[Dice.RandHelper(Public.Num())];
				const double D = FMath::Abs(FVector::Dist2D(City->Spots[S].At, P.At) - 11000.0) * (OnSquare[S] ? .6 : 1.0);
				if (D < Near)
				{
					Near = D;
					Node = City->Spots[S].Node;
				}
			}
		}
		else if (Best < 0)
		{
			P.Left = 5.f;
			return;
		}
		else
		{
			Node = City->Spots[Best].Node;
		}
	}
	TArray<int32> Way;
	if (!FindWay(P.Node, Node, Way))
	{
		P.Left = 5.f;
		return;
	}
	const auto Send = [&](int32 Who, int32 Spot)
	{
		FDHResident& W = People[Who];
		if (Owner.IsValidIndex(W.Spot) && Owner[W.Spot] == Who)
		{
			Owner[W.Spot] = -1;
		}
		W.Spot = Spot;
		if (Spot >= 0 && !Occupied(Spot))
		{
			Owner[Spot] = Who;
		}
		Lay(W, Way, Spot >= 0 ? &City->Spots[Spot] : nullptr);
		W.Node = Node;
	};
	Send(I, Best);
	if (bPair)
	{
		Send(P.Friend, Second);
	}
}

void UDHCrowdSubsystem::Settle(int32 I)
{
	FDHResident& P = People[I];
	P.State = DHCrowd::EState::Stay;
	P.Way.Reset();
	P.Aside = 0;
	P.Left = Dice.FRandRange(1.f, 4.f);
	P.NextFidget = 0;
	if (!City->Spots.IsValidIndex(P.Spot))
	{
		return;
	}
	const FDHCitySpot& S = City->Spots[P.Spot];
	if (S.Kind == EDHSpot::Board)
	{
		// up to the tram, or, if the platform is full, on to something else
		const int32 Stop = Boards.Find(P.Spot);
		if (Stop < 0 || !Climb(I, Stop))
		{
			P.Spot = -1;
			P.Node = S.Node;
			P.Left = .2f;
		}
		return;
	}
	P.At = S.At;
	P.WantYaw = S.Yaw;
	P.Quarter = S.Quarter;
	if (S.Node >= 0)
	{
		P.Node = S.Node;
	}
	switch (S.Kind)
	{
	case EDHSpot::Buy: P.Left = Dice.FRandRange(25.f, 75.f); break;
	case EDHSpot::Look: P.Left = Dice.FRandRange(25.f, 75.f); break;
	case EDHSpot::Sit: P.Left = Dice.FRandRange(120.f, 360.f); break;
	case EDHSpot::Stool: P.Left = Dice.FRandRange(120.f, 330.f); break;
	case EDHSpot::Talk: P.Left = Dice.FRandRange(90.f, 260.f); break;
	case EDHSpot::Work: P.Left = Dice.FRandRange(30.f, 80.f); break;
	case EDHSpot::Carry: P.Left = Dice.FRandRange(3.f, 8.f); break;
	default: P.Left = Dice.FRandRange(30.f, 90.f);
	}
	if (OnSquare[P.Spot])
	{
		// a square is where one lingers; this is what keeps them full
		P.Left *= 1.5f;
	}
	if (S.Kind == EDHSpot::Sit || S.Kind == EDHSpot::Stool)
	{
		// the seated clips are made for a seat 46 cm high
		P.Seated = S.Seat - 46.f * P.Look.Scale.Z;
		P.At.Z += P.Seated;
	}
	if (P.Job == EDHCivilJob::Porter && S.Kind != EDHSpot::Carry)
	{
		P.Left = Dice.FRandRange(3.f, 8.f);
	}
}

void UDHCrowdSubsystem::Flee(int32 I, const FVector& From)
{
	FDHResident& P = People[I];
	if (P.State == DHCrowd::EState::Flee || P.State == DHCrowd::EState::Ride || I == Speaker)
	{
		return;
	}
	if (P.Node < 0 || P.Job == EDHCivilJob::Guard)
	{
		// behind the counter there is nowhere to run to, and the watch stays
		Use(P, P.Job == EDHCivilJob::Guard ? EDHCivilClip::Guard : EDHCivilClip::Startle, 1.f);
		P.WantYaw = (From - P.At).Rotation().Yaw;
		P.NextFidget = GetWorld()->GetTimeSeconds() + 5.0;
		return;
	}
	// the nearest point of the net that is not past what frightens them, then ten steps that each lead further away
	const auto Past = [&From](const FVector& A, const FVector& B)
	{
		return FMath::PointDistToSegmentSquared(FVector(From.X, From.Y, 0), FVector(A.X, A.Y, 0), FVector(B.X, B.Y, 0));
	};
	int32 N = P.Node;
	if (P.State == DHCrowd::EState::Walk)
	{
		double Best = 1e30;
		for (int32 K = 0; K < City->Nodes.Num(); ++K)
		{
			double D = FVector::DistSquaredXY(City->Nodes[K], P.At);
			if (D < Best && Past(P.At, City->Nodes[K]) < .8 * FVector::DistSquaredXY(P.At, From))
			{
				D = D * 6. + 4e6;                      // a way that leads nearer to it first is taken only for want of another
			}
			if (D < Best)
			{
				Best = D;
				N = K;
			}
		}
	}
	TArray<int32> Way;
	Way.Add(N);
	float Run = 0;
	while (Way.Num() < 14 && Run < 5500.f)
	{
		int32 To = -1;
		double Far = -1;
		for (const FLink& L : Net[Way.Last()])
		{
			const double D = FVector::DistSquaredXY(City->Nodes[L.To], From) * Dice.FRandRange(.8f, 1.2f) * (Past(City->Nodes[Way.Last()], City->Nodes[L.To]) < 500. * 500. ? .02 : 1.);
			if (!Way.Contains(L.To) && D > Far)
			{
				Far = D;
				To = L.To;
			}
		}
		if (To < 0)
		{
			break;
		}
		Run += FVector::Dist2D(City->Nodes[To], City->Nodes[Way.Last()]);
		Way.Add(To);
	}
	if (Owner.IsValidIndex(P.Spot) && Owner[P.Spot] == I)
	{
		Owner[P.Spot] = -1;
	}
	P.Spot = -1;
	Lay(P, Way, nullptr);
	P.State = DHCrowd::EState::Flee;
	P.Node = Way.Last();
}

void UDHCrowdSubsystem::Alarm(const FVector& At, float Radius)
{
	if (!City)
	{
		return;
	}
	for (int32 I = 0; I < People.Num(); ++I)
	{
		// whoever runs already keeps running where they were going
		if (People[I].State != DHCrowd::EState::Flee && FVector::DistSquared(People[I].At, At) < FMath::Square(Radius))
		{
			Flee(I, At);
		}
	}
}

void UDHCrowdSubsystem::Noise(const UObject* Context, const FVector& At, float Radius)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	UDHCrowdSubsystem* S = W ? W->GetSubsystem<UDHCrowdSubsystem>() : nullptr;
	// a burst of fire is one alarm, not thirty
	if (S && S->City && (W->GetTimeSeconds() - S->LastNoise > .25 || Radius > S->LastRadius * 1.5f))
	{
		S->LastNoise = W->GetTimeSeconds();
		S->LastRadius = Radius;
		S->Alarm(At, Radius);
	}
}

void UDHCrowdSubsystem::Walk(FDHResident& P, float Distance)
{
	const FVector2f C(City->Center);
	FVector2f At(P.At.X - City->Center.X, P.At.Y - City->Center.Y);
	if (P.Aside != 0 && P.Way.IsValidIndex(P.Next))
	{
		const FVector2f D = (P.Way[P.Next] - P.Way[P.Next - 1]).GetSafeNormal();
		At -= DHCrowd::Right(D) * P.Aside;
	}
	while (Distance > 0 && P.Next < P.Way.Num())
	{
		const FVector2f To = P.Way[P.Next] - At;
		const float L = To.Size();
		if (L > .5f)
		{
			P.WantYaw = FMath::RadiansToDegrees(FMath::Atan2(To.Y, To.X));
		}
		if (L > Distance)
		{
			At += To * (Distance / L);
			break;
		}
		At = P.Way[P.Next++];
		Distance -= L;
	}
	FVector2f Show = At;
	if (P.Next < P.Way.Num())
	{
		Show += DHCrowd::Right((P.Way[P.Next] - P.Way[P.Next - 1]).GetSafeNormal()) * P.Aside;
	}
	P.At.X = City->Center.X + Show.X;
	P.At.Y = City->Center.Y + Show.Y;
	double Z = P.At.Z;
	if (City->Ground(P.At.X, P.At.Y, Z))
	{
		P.At.Z = Z;
	}
}

EDHCivilClip UDHCrowdSubsystem::Pose(int32 I) const
{
	const FDHResident& P = People[I];
	const double Now = GetWorld()->GetTimeSeconds();
	const EDHCivilClip Rest = P.Look.bOld ? EDHCivilClip::IdleOld : EDHCivilClip(int32(EDHCivilClip::IdleA) + int32(DHCrowd::Hash01(I, int32(Now / 9.0 + I)) * 2.99f));
	if (!City->Spots.IsValidIndex(P.Spot))
	{
		return P.Job == EDHCivilJob::Guard ? EDHCivilClip::Guard : Rest;
	}
	const FDHCitySpot& S = City->Spots[P.Spot];
	// a conversation has one speaker at a time; everybody in it works out the same one from the clock
	int32 Company = 0, Speaks = -1;
	if (Groups.IsValidIndex(S.Group))
	{
		TArray<int32, TInlineAllocator<8>> Here;
		for (int32 O : Groups[S.Group])
		{
			if (Owner[O] >= 0 && People[Owner[O]].State == DHCrowd::EState::Stay)
			{
				Here.Add(Owner[O]);
			}
		}
		Company = Here.Num();
		if (Company > 1)
		{
			Speaks = Here[FMath::Min(int32(DHCrowd::Hash01(S.Group, int32(Now / 5.2 + S.Group * .37)) * Company), Company - 1)];
		}
	}
	const bool bSpeaks = Speaks == I;
	const EDHCivilClip Talk = DHCrowd::Hash01(I, int32(Now / 5.2)) < .5f ? EDHCivilClip::TalkA : EDHCivilClip::TalkB;
	switch (S.Kind)
	{
	case EDHSpot::Sell: return bSpeaks || (Company <= 1 && DHCrowd::Hash01(I, int32(Now / 7.0)) < .35f) ? EDHCivilClip::Sell : Company > 1 ? EDHCivilClip::Listen : Rest;
	case EDHSpot::Buy: return bSpeaks ? Talk : EDHCivilClip::Buy;
	case EDHSpot::Look: return EDHCivilClip::Look;
	case EDHSpot::Talk: return bSpeaks ? Talk : Company > 1 ? (DHCrowd::Hash01(I, int32(Now / 8.0)) < .6f ? EDHCivilClip::Listen : Rest) : Rest;
	case EDHSpot::Sit: return bSpeaks ? EDHCivilClip::SitTalk : EDHCivilClip::SitA;
	case EDHSpot::Stool: return bSpeaks ? EDHCivilClip::SitTalk : EDHCivilClip::SitEat;
	case EDHSpot::Work: return DHCrowd::Hash01(P.Spot) < .6f ? EDHCivilClip::Bench : EDHCivilClip::Crank;
	case EDHSpot::Guard: return EDHCivilClip::Guard;
	default: return P.Job == EDHCivilJob::Guard ? EDHCivilClip::Guard : Rest;
	}
}

void UDHCrowdSubsystem::Use(FDHResident& P, EDHCivilClip Clip, float Rate, bool bAnyMoment)
{
	if (P.Clip == Clip && FMath::IsNearlyEqual(P.Rate, Rate, .03f))
	{
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	const float Length = Kit->Length(Clip);
	double Moment = bAnyMoment && !DHCrowd::Walking(Clip) ? Dice.FRand() * Length * .3f : 0;
	if (P.Clip == Clip)
	{
		// only the pace changes: the step goes on where it is
		Moment = FMath::Fmod((Now - P.Began) * P.Rate, double(Length));
	}
	else
	{
		P.Was = P.Clip;
		P.WasBegan = P.Began;
		P.WasRate = P.Rate;
		P.Changed = Now;
	}
	P.Clip = Clip;
	P.Rate = Rate;
	P.Began = Now - Moment / FMath::Max(Rate, .01f);
	if (P.bDrawn)
	{
		SendTracks(P);
	}
}

void UDHCrowdSubsystem::Live(int32 I, float Dt, bool bNear)
{
	using EState = DHCrowd::EState;
	FDHResident& P = People[I];
	if (P.State == EState::Ride)
	{
		return;		// RideAll sees to them
	}
	if (P.State == EState::Home)
	{
		P.Left -= Dt;
		if (P.Left <= 0)
		{
			P.Left = 4.f;
			if (P.bLeads && IsAbout(P))
			{
				Return(I, false);
			}
		}
		return;
	}
	if (!bNear && P.bLeads && P.State != EState::Flee && !IsAbout(P) && Unseen(I) && Retire(I))
	{
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	switch (P.State)
	{
	case EState::Walk:
	case EState::Flee:
	{
		const bool bFlee = P.State == EState::Flee;
		const EDHCivilClip C = bFlee ? EDHCivilClip::Flee : P.Job == EDHCivilJob::Porter ? EDHCivilClip::Carry : P.Look.bOld ? EDHCivilClip::WalkOld : P.Look.bFemale ? EDHCivilClip::WalkF : EDHCivilClip::WalkM;
		if (P.Going < .15f)
		{
			Use(P, P.Job == EDHCivilJob::Porter ? EDHCivilClip::Carry : EDHCivilClip::IdleA, P.Job == EDHCivilJob::Porter ? .01f : 1.f);
		}
		else
		{
			Use(P, C, P.Pace, false);
			Walk(P, Kit->Speed(C) * P.Look.Scale.Z * P.Pace * Dt);
		}
		if (P.Next >= P.Way.Num())
		{
			P.Going = 1;
			if (bFlee)
			{
				P.State = EState::Stay;
				P.Left = Dice.FRandRange(6.f, 14.f);
				P.Way.Reset();
				P.Aside = 0;
				Use(P, EDHCivilClip::Startle, 1.f);
				P.NextFidget = Now + 3.0;
			}
			else
			{
				Settle(I);
			}
		}
		break;
	}
	case EState::Stay:
		P.Left -= Dt;
		if (Now > P.NextFidget)
		{
			P.NextFidget = Now + 1.2 + DHCrowd::Hash01(I, int32(Now)) * 1.4;
			Use(P, Pose(I), P.Pace);
		}
		if (P.Left <= 0)
		{
			if (P.Home >= 0)
			{
				P.Left = 30.f;
			}
			else
			{
				Decide(I);
			}
		}
		break;
	default:
		break;
	}
	// a body turns no faster than a body can
	const float Off = FMath::FindDeltaAngleDegrees(P.Yaw, P.WantYaw);
	const float Most = (P.State == EState::Walk || P.State == EState::Flee ? 420.f : 200.f) * Dt;
	P.Yaw = FRotator::NormalizeAxis(P.Yaw + FMath::Clamp(Off * FMath::Min(Dt * 9.f, 1.f), -Most, Most));
}

/** What only those close by bother with: making room, glancing about, greeting. */
void UDHCrowdSubsystem::Mind(int32 I, float Dt)
{
	using EState = DHCrowd::EState;
	FDHResident& P = People[I];
	const double Now = GetWorld()->GetTimeSeconds();
	const APlayerController* PC = Player();
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	const FVector Seen = Pawn ? Pawn->GetActorLocation() : Eye;
	const FVector2D To(Seen.X - P.At.X, Seen.Y - P.At.Y);
	const double D = To.Size();
	const bool bWalks = P.State == EState::Walk;

	float Want = 0, Going = 1, Brisk = 95.f;
	if (bWalks && P.Way.IsValidIndex(P.Next))
	{
		const FVector2f F = (P.Way[P.Next] - P.Way[P.Next - 1]).GetSafeNormal(), R = DHCrowd::Right(F);
		const auto Meet = [&](const FVector& O, float Size, bool bStop)
		{
			const FVector2f V(O.X - P.At.X, O.Y - P.At.Y);
			const float Along = V.X * F.X + V.Y * F.Y, Side = V.X * R.X + V.Y * R.Y;
			if (Along > -20.f && Along < 230.f + Size && FMath::Abs(Side) < Size + 45.f)
			{
				Want += (Side > 2.f ? -1.f : 1.f) * (Size + 45.f - FMath::Abs(Side)) * FMath::Clamp(1.3f - Along / (260.f + Size), .3f, 1.f);
				if (bStop && Along > 0 && Along < Size + 22.f && FMath::Abs(Side) < Size + 6.f)
				{
					Going = 0;
				}
			}
		};
		for (int32 O : Close)
		{
			if (O != I && O != P.Friend)
			{
				Meet(People[O].At, 26.f, false);
			}
		}
		if (Pawn)
		{
			const float Size = FMath::Min(Pawn->GetSimpleCollisionRadius() + 8.f, 400.f);
			const float SideMe = To.X * R.X + To.Y * R.Y, SideEye = (Eye.X - P.At.X) * R.X + (Eye.Y - P.At.Y) * R.Y;
			const float AlongMe = To.X * F.X + To.Y * F.Y, AlongEye = (Eye.X - P.At.X) * F.X + (Eye.Y - P.At.Y) * F.Y;
			if (Size < 70.f && FMath::Abs(SideEye - SideMe) < 130.f && FMath::Abs(AlongEye - AlongMe) < 600.f)
			{
				// the player on foot and the eye behind them are passed on the same side, in one go: nobody walks through the camera.
				// Somebody running is given way to earlier.
				const float Low = FMath::Min(SideMe - Size, SideEye - 42.f), High = FMath::Max(SideMe + Size, SideEye + 42.f);
				const float Mid = (Low + High) * .5f, Half = (High - Low) * .5f, Along = FMath::Min(AlongMe, AlongEye), Last = FMath::Max(AlongMe, AlongEye);
				const float Early = 230.f + Size + .8f * float(Pawn->GetVelocity().Size2D());
				if (Last > -20.f && Along < Early && FMath::Abs(Mid) < Half + 45.f)
				{
					Want += (Mid > 2.f ? -1.f : 1.f) * (Half + 45.f - FMath::Abs(Mid)) * FMath::Clamp(1.3f - FMath::Max(Along, 0.f) / Early, .3f, 1.f);
				}
				Going = AlongMe > 0 && AlongMe < Size + 22.f && FMath::Abs(SideMe) < Size + 6.f ? 0.f : Going;
				Brisk = 95.f + .15f * float(Pawn->GetVelocity().Size2D());
			}
			else
			{
				Meet(Seen, Size, true);
			}
		}
	}
	// a step to the side is added to the way ahead; it wears off once the way is free
	const float Target = FMath::Clamp(P.Aside + Want, -95.f, 95.f) * (Want == 0 ? 0.f : 1.f);
	const float NewAside = FMath::FInterpConstantTo(P.Aside, bWalks ? Target : 0.f, Dt, Want != 0 ? Brisk : 35.f);
	if (bWalks && Going == 0 && NewAside != P.Aside)
	{
		// standing in front of somebody: the sidestep itself has to be walked
		const FVector2f R = DHCrowd::Right((P.Way[P.Next] - P.Way[P.Next - 1]).GetSafeNormal()) * (NewAside - P.Aside);
		P.At.X += R.X;
		P.At.Y += R.Y;
	}
	P.Aside = bWalks ? NewAside : 0.f;
	P.Going = Going;

	// where the head turns
	float Yaw = 0, Pitch = 0;
	const auto LookAt = [&](const FVector& At)
	{
		const FVector V = At - (P.At + FVector(0, 0, 152.f * P.Look.Scale.Z - (P.Seated != 0 ? 38.f : 0.f)));
		const float Y = FMath::FindDeltaAngleDegrees(P.Yaw, float(FMath::RadiansToDegrees(FMath::Atan2(V.Y, V.X))));
		if (FMath::Abs(Y) < 105.f)
		{
			Yaw = FMath::Clamp(Y, -62.f, 62.f);
			Pitch = FMath::Clamp(float(FMath::RadiansToDegrees(FMath::Atan2(V.Z, V.Size2D()))), -22.f, 28.f);
		}
	};
	const bool bBig = Pawn && Pawn->GetSimpleCollisionRadius() > 90.f;
	const bool bGlance = D < (bBig ? 2600.0 : 430.0) && (I == Speaker || bBig || DHCrowd::Hash01(I, int32(Now / 5.0)) < (D < 220.0 ? .85f : .5f));
	if (bGlance)
	{
		LookAt(Seen + FVector(0, 0, bBig ? 250.f : 62.f));
	}
	else if (P.State == EState::Stay && City->Spots.IsValidIndex(P.Spot) && Groups.IsValidIndex(City->Spots[P.Spot].Group) && City->Spots[P.Spot].Kind != EDHSpot::Work)
	{
		// or to whoever is speaking
		for (int32 O : Groups[City->Spots[P.Spot].Group])
		{
			const int32 W = Owner[O];
			if (W >= 0 && W != I && People[W].State == EState::Stay && (People[W].Clip == EDHCivilClip::TalkA || People[W].Clip == EDHCivilClip::TalkB || People[W].Clip == EDHCivilClip::SitTalk || People[W].Clip == EDHCivilClip::Sell))
			{
				LookAt(People[W].At + FVector(0, 0, People[W].Seated != 0 ? 112.f : 150.f));
				break;
			}
		}
	}
	const float K = FMath::Min(Dt * 4.5f, 1.f);
	P.HeadYaw += (Yaw - P.HeadYaw) * K;
	P.HeadPitch += (Pitch - P.HeadPitch) * K;

	if (Pawn && P.State != EState::Flee && P.State != EState::Speak && P.State != EState::Ride)
	{
		const double Speed = Pawn->GetVelocity().Size2D();
		if (bBig && D < Pawn->GetSimpleCollisionRadius() + 260.0 && Speed > 120.0)
		{
			// out from under the walker's feet, and out of the speeder's way
			Flee(I, Seen);
		}
		else if (P.Job == EDHCivilJob::Merchant && P.State == EState::Stay && D < 620.0 && D > 200.0 && Now - P.LastGreeting > 75.0 && !bBig && DHCrowd::Hash01(I, int32(Now)) < .02f)
		{
			P.LastGreeting = Now;
			Use(P, EDHCivilClip::Wave, 1.f, false);
			P.NextFidget = Now + Kit->Length(EDHCivilClip::Wave) - .15;
		}
	}
}

// ---------------------------------------------------------------------------------------------- how they are shown
void UDHCrowdSubsystem::SendTracks(FDHResident& P)
{
	const float Length = Kit->Length(P.Clip);
	FAnimSequenceTrackAutoPlayData A;
	A.SequenceIndex = int32(P.Clip);
	A.Position = float(FMath::Fmod((GetWorld()->GetTimeSeconds() - P.Began) * P.Rate, double(Length)));
	A.PlayRate = P.Rate;
	A.BlendTime = .30f;
	for (int32 K = 0; K < P.Look.Num; ++K)
	{
		if (P.Track[K] >= 0)
		{
			Players[P.Batch(K, Kit->Pieces.Num())]->SetAutoPlayData(P.Track[K], 0, A);
		}
	}
}

void UDHCrowdSubsystem::Draw(int32 I)
{
	FDHResident& P = People[I];
	if (P.bDrawn)
	{
		return;
	}
	P.bDrawn = true;
	const FTransform T(FRotator(0, P.Yaw, 0), P.At, P.Look.Scale);
	for (int32 K = 0; K < P.Look.Num; ++K)
	{
		const int32 N = P.Look.Piece[K];
		if (Small[N] || !Kit->Pieces[N].Crowd || !Kit->Pieces[N].Mesh)
		{
			continue;
		}
		const int32 C0 = P.Batch(K, Kit->Pieces.Num());
		if (!Crowds[C0])
		{
			UInstancedSkinnedMeshComponent* C = NewObject<UInstancedSkinnedMeshComponent>(Host, *FString::Printf(TEXT("Crowd_%s%s"), P.bFaint ? TEXT("Far_") : TEXT(""), *Kit->Pieces[N].Name.ToString()));
			C->SetupAttachment(Host->GetRootComponent());
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			C->SetSkinnedAssetAndUpdate(Kit->Pieces[N].Mesh);
			C->SetNumCustomDataFloats(FDHCivilLook::NumData);
			C->bRenderCustomDepth = true;
			C->CustomDepthStencilValue = 2;
			C->bReceivesDecals = false;
			C->SetCastShadow(!P.bFaint);
			C->SetCanEverAffectNavigation(false);
			Players[C0] = UAnimSequenceTransformProviderDataInstance::CreateAnimSequenceTransformProviderDataInstance(Kit->Pieces[N].Crowd, C);
			C->SetTransformProvider(Players[C0]);
			C->RegisterComponent();
			Crowds[C0] = C;
		}
		P.Track[K] = Players[C0]->AllocateTrack();
		P.Shown[K] = Crowds[C0]->AddInstance(T, P.Track[K], true);
		Crowds[C0]->SetCustomData(P.Shown[K], MakeArrayView(P.Look.Data, FDHCivilLook::NumData));
	}
	SendTracks(P);
}

void UDHCrowdSubsystem::Undraw(int32 I, bool bOverlap)
{
	FDHResident& P = People[I];
	if (!P.bDrawn)
	{
		return;
	}
	P.bDrawn = false;
	for (int32 K = 0; K < P.Look.Num; ++K)
	{
		if (P.Track[K] >= 0)
		{
			const int32 C = P.Batch(K, Kit->Pieces.Num());
			if (bOverlap)
			{
				FLeaving& L = Leaving.AddDefaulted_GetRef();
				L.Person = I;
				L.Crowd = C;
				L.Track = P.Track[K];
				L.Id = P.Shown[K];
				L.Left = DHCrowd::Overlap;
			}
			else
			{
				Crowds[C]->RemoveInstance(P.Shown[K]);
				Players[C]->DeallocateTrack(P.Track[K]);
			}
			P.Track[K] = -1;
		}
	}
}

void UDHCrowdSubsystem::ChangeOver(bool bAll)
{
	for (int32 K = Leaving.Num() - 1; K >= 0; --K)
	{
		FLeaving& L = Leaving[K];
		if (bAll || --L.Left <= 0)
		{
			Crowds[L.Crowd]->RemoveInstance(L.Id);
			Players[L.Crowd]->DeallocateTrack(L.Track);
			Leaving.RemoveAtSwap(K);
			continue;
		}
		const FDHResident& P = People[L.Person];
		Crowds[L.Crowd]->SetInstanceTransform(L.Id, FTransform(FRotator(0, P.Yaw, 0), P.At, P.Look.Scale), true);
	}
	for (int32 K = Parting.Num() - 1; K >= 0; --K)
	{
		FParting& L = Parting[K];
		ADHCivilian* F = Figures[L.Figure];
		if (bAll || --L.Left <= 0 || !F)
		{
			if (F)
			{
				F->Release();
			}
			Parting.RemoveAtSwap(K);
			continue;
		}
		Place(People[L.Person], *F);
	}
}

bool UDHCrowdSubsystem::Embody(int32 I)
{
	FDHResident& P = People[I];
	if (const int32 K = Parting.IndexOfByPredicate([I](const FParting& L) { return L.Person == I; }); K != INDEX_NONE)
	{
		// they were about to give theirs back
		P.Figure = Parting[K].Figure;
		Parting.RemoveAtSwap(K);
		return true;
	}
	for (int32 F = 0; F < Figures.Num(); ++F)
	{
		if (Figures[F] && Figures[F]->Person < 0)
		{
			P.Figure = F;
			Figures[F]->Wear(*Kit, P.Look, I);
			Place(P, *Figures[F]);
			return true;
		}
	}
	return false;
}

void UDHCrowdSubsystem::Place(FDHResident& P, ADHCivilian& F)
{
	const double Now = GetWorld()->GetTimeSeconds();
	const auto Moment = [&](EDHCivilClip C, double Began, float Rate) { return float(FMath::Fmod(FMath::Max(Now - Began, 0.0) * Rate, double(Kit->Length(C)))); };
	F.SetActorLocationAndRotation(P.At + FVector(0, 0, 84.f), FRotator(0, P.Yaw, 0));
	F.Play(*Kit, P.Clip, Moment(P.Clip, P.Began, P.Rate), P.Was, Moment(P.Was, P.WasBegan, P.WasRate), FMath::SmoothStep(0.f, 1.f, float((Now - P.Changed) / .34)), P.HeadYaw, P.HeadPitch);
}

void UDHCrowdSubsystem::Disembody(int32 I, bool bOverlap)
{
	FDHResident& P = People[I];
	if (Figures.IsValidIndex(P.Figure) && Figures[P.Figure])
	{
		if (bOverlap && Figures[P.Figure]->IsReady())
		{
			FParting& L = Parting.AddDefaulted_GetRef();
			L.Person = I;
			L.Figure = P.Figure;
			L.Left = DHCrowd::Overlap;
		}
		else
		{
			Figures[P.Figure]->Release();
		}
	}
	P.Figure = -1;
	P.HeadYaw = P.HeadPitch = 0;
	P.Going = 1;
}

/** Who is a figure, who is crowd, who is neither: worked out four times a second. */
void UDHCrowdSubsystem::Choose()
{
	struct FKey { float K; int32 I; bool operator<(const FKey& O) const { return K < O.K; } };
	static TArray<FKey> Near, Far;
	Near.Reset();
	Far.Reset();
	for (int32 I = 0; I < People.Num(); ++I)
	{
		const FDHResident& P = People[I];
		const float D = FVector::Dist(P.At, Eye);
		const float Mine = D - (P.Figure >= 0 ? 300.f : 0.f);
		if (Mine < NearRange)
		{
			Near.Add({I == Speaker ? -1.f : Mine, I});
		}
		if (D < FarRange)
		{
			// the crowd is thinned with distance rather than cut off, and always the same people are left out
			Far.Add({D * FMath::Lerp(.5f, 1.5f, DHCrowd::Hash01(I, 5)) - (P.bDrawn ? 500.f : 0.f), I});
		}
	}
	Near.Sort();
	Far.Sort();
	const int32 NumNear = FMath::Min(Near.Num(), NearCount);
	TBitArray<> Is(false, People.Num()), Keep(false, People.Num());
	for (int32 K = 0; K < NumNear; ++K)
	{
		Is[Near[K].I] = true;
	}
	int32 Left = FarCount;
	// those who were near enough for a figure but found none left come first
	for (int32 K = NumNear; K < Near.Num() && Left > 0; ++K, --Left)
	{
		Keep[Near[K].I] = true;
	}
	for (int32 K = 0; K < Far.Num() && Left > 0; ++K)
	{
		if (!Is[Far[K].I] && !Keep[Far[K].I])
		{
			Keep[Far[K].I] = true;
			--Left;
		}
	}
	for (int32 I = 0; I < People.Num(); ++I)
	{
		if (People[I].Figure >= 0 && !Is[I])
		{
			Disembody(I, Keep[I]);
		}
	}
	Close.Reset();
	Drawn.Reset();
	for (int32 I = 0; I < People.Num(); ++I)
	{
		if (Is[I])
		{
			if (People[I].Figure >= 0 || Embody(I))
			{
				Undraw(I, true);
				Close.Add(I);
				continue;
			}
		}
		if (Is[I] || Keep[I])
		{
			FDHResident& P = People[I];
			if (const bool bFaint = FVector::Dist(P.At, Eye) > (P.bFaint ? 7600.0 : 8400.0); bFaint != P.bFaint)
			{
				Undraw(I, true);
				P.bFaint = bFaint;
			}
			Draw(I);
			Drawn.Add(I);
		}
		else
		{
			Undraw(I);
		}
	}
}

void UDHCrowdSubsystem::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!City || People.IsEmpty())
	{
		return;
	}
	const double Start = FPlatformTime::Seconds();
	TRACE_CPUPROFILER_EVENT_SCOPE(DHCrowd_Tick);
	const APlayerController* PC = Player();
	if (PC)
	{
		FRotator R;
		PC->GetPlayerViewPoint(Eye, R);
		UDHHangarSubsystem::EyeBelow(this, Eye);		// while the watch shows the hangar the city stays drawn for where she stands
	}
	const bool bWant = DHCrowd::GShow && FVector2D::Distance(FVector2D(Eye), City->Center) < 52000.0 + FarRange;
	if (!bWant)
	{
		if (bAwake)
		{
			bAwake = false;
			for (int32 I = 0; I < People.Num(); ++I)
			{
				Disembody(I);
				Undraw(I);
			}
			ChangeOver(true);
			Close.Reset();
			Drawn.Reset();
		}
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	const bool bWoke = !bAwake;
	bAwake = true;
	if (const UDHSkySubsystem* Sky = GetWorld()->GetSubsystem<UDHSkySubsystem>())
	{
		Hour = Sky->GetHour();
	}
	if (bWoke || LastHour < 0.f || FMath::Abs(FMath::FindDeltaAngleDegrees(LastHour * 15.f, Hour * 15.f)) > 4.f)
	{
		KeepHours();
	}
	LastHour = Hour;
	const float Dt = FMath::Min(DeltaSeconds, .1f);

	RideAll(Dt);
	// those out of sight: a thirtieth of them each frame, for the time that has gone by since
	const int32 Slice = 30;
	Turn = (Turn + 1) % Slice;
	for (int32 I = Turn; I < People.Num(); I += Slice)
	{
		if (People[I].Figure < 0 && !People[I].bDrawn)
		{
			Live(I, float(FMath::Clamp(Now - People[I].Behind, 0.0, 3.0)), false);
			People[I].Behind = Now;
		}
	}
	for (int32 I : Drawn)
	{
		FDHResident& P = People[I];
		// far off, every other frame is enough
		const bool bRare = FVector::DistSquared(P.At, Eye) > FMath::Square(7000.f);
		if (bRare && ((I + Turn) & 1) && !P.bMoved)
		{
			continue;
		}
		const FVector Before = P.At;
		const float YawBefore = P.Yaw;
		P.Going = 1;
		P.Aside = P.Aside * .97f;
		Live(I, FMath::Min(float(Now - P.Behind), .2f), false);
		P.Behind = Now;
		if (P.bMoved || !P.At.Equals(Before, .01) || P.Yaw != YawBefore)
		{
			P.bMoved = false;
			const FTransform T(FRotator(0, P.Yaw, 0), P.At, P.Look.Scale);
			for (int32 K = 0; K < P.Look.Num; ++K)
			{
				if (P.Track[K] >= 0)
				{
					Crowds[P.Batch(K, Kit->Pieces.Num())]->SetInstanceTransform(P.Shown[K], T, true);
				}
			}
		}
	}
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	const bool bOnFoot = Pawn && Pawn->IsA<ACharacter>() && Pawn->GetSimpleCollisionRadius() < 60.f;
	// a narrow view brings people nearer: they are drawn as finely as they look large
	const float Lens = PC && PC->PlayerCameraManager ? FMath::Tan(FMath::DegreesToRadians(FMath::Clamp(PC->PlayerCameraManager->GetFOVAngle(), 5.f, 150.f) * .5f)) : 1.f;
	const FVector Heard = Speaker >= 0 ? People[Speaker].At : Eye;
	for (int32 I : Close)
	{
		FDHResident& P = People[I];
		Mind(I, Dt);
		Face(I, Dt);
		Live(I, Dt, true);
		P.Behind = Now;
		if (ADHCivilian* F = Figures.IsValidIndex(P.Figure) ? Figures[P.Figure].Get() : nullptr)
		{
			Place(P, *F);
			F->SetSolid(bOnFoot && (P.State != DHCrowd::EState::Ride || (P.Ride == FDHResident::ERide::Wait && !P.bSits)));
			// whoever the camera is about to pass through is left out for that moment; only then, for vanishing at arm's length is seen
			const bool bBrushes = FVector::DistSquared2D(P.At, Eye) < FMath::Square(F->IsHidden() ? 58.f : 48.f) && Eye.Z > P.At.Z - 20.f && Eye.Z < P.At.Z + 215.f;
			// and so is whoever walks between the player and the one they talk to
			const bool bBetween = Speaker >= 0 && I != Speaker && FMath::PointDistToSegmentSquared(FVector(P.At.X, P.At.Y, 0), FVector(Eye.X, Eye.Y, 0), FVector(Heard.X, Heard.Y, 0)) < FMath::Square(F->IsHidden() ? 80.f : 62.f);
			// a new figure is seen from the frame on in which it has taken up its pose; until then the crowd still shows them
			F->SetActorHiddenInGame(!F->GetReady() || bBrushes || bBetween);
			const float Looks = float(FVector::Dist(P.At + FVector(0, 0, 120.f), Eye)) * Lens;
			F->SetDetail(Looks < 420.f ? 0 : Looks < 950.f ? 1 : Looks < 2100.f ? 2 : 3);
		}
	}
	ChangeOver(false);
	if (Now > NextChoice || bWoke)
	{
		NextChoice = Now + .25;
		Choose();
	}
	if (Speaker >= 0 && (!Pawn || FVector::Dist2D(Pawn->GetActorLocation(), People[Speaker].At) > 520.0))
	{
		CloseTalk();
	}
	if (TalkView && PC && PC->GetPawn())
	{
		// the player is left out while the eye passes through them, and as long as they would stand in the picture
		APawn* Me = PC->GetPawn();
		const FVector Mine = Me->GetActorLocation();
		const bool bIn = FVector::DistSquared2D(Mine, Eye) < FMath::Square(bVeiled ? 95.f : 80.f)
			|| (Speaker >= 0 && FMath::PointDistToSegmentSquared(FVector(Mine.X, Mine.Y, 0), FVector(Eye.X, Eye.Y, 0), FVector(People[Speaker].At.X, People[Speaker].At.Y, 0)) < FMath::Square(75.f));
		const bool bVeil = bIn && (Speaker >= 0 || GetWorld()->GetRealTimeSeconds() - TalkClosed < 1.f);
		if (bVeil != bVeiled)
		{
			bVeiled = bVeil;
			Me->SetActorHiddenInGame(bVeil);
		}
	}
	if (Speaker < 0 && SoftBefore >= 0 && GetWorld()->GetRealTimeSeconds() - TalkClosed > .55)
	{
		Soften(false);
	}
	if (Speaker >= 0 && TalkView)
	{
		FVector At;
		FRotator Way;
		float Wide = 60.f;
		TalkFor += DeltaSeconds;
		if (const ADHTram* T = People[Speaker].bInCar ? TrainOf(People[Speaker]) : nullptr)
		{
			// the eye rides along
			const FTransform Step = T->GetStep();
			TalkView->SetActorLocationAndRotation(Step.TransformPosition(TalkView->GetActorLocation()), Step.TransformRotation(TalkView->GetActorQuat()));
		}
		if (TalkShot(At, Way, Wide))
		{
			TalkView->SetActorLocationAndRotation(FMath::VInterpTo(TalkView->GetActorLocation(), At, DeltaSeconds, 5.f), FMath::RInterpTo(TalkView->GetActorRotation(), Way, DeltaSeconds, 5.f));
			TalkView->GetCameraComponent()->SetFieldOfView(Wide);
		}
	}
	SpentMs = FMath::Lerp(SpentMs, (FPlatformTime::Seconds() - Start) * 1000.0, .05);
}

// ---------------------------------------------------------------------------------------------- talking to them
FText UDHCrowdSubsystem::Trade(const FDHResident& P)
{
	if (!P.Title.IsEmpty())
	{
		return P.Title;
	}
	switch (P.Job)
	{
	case EDHCivilJob::Merchant:
		switch (P.Goods)
		{
		case 1: return NSLOCTEXT("DHCrowd", "Cloth", "Cloth merchant");
		case 2: return NSLOCTEXT("DHCrowd", "Cook", "Cook");
		case 3: return NSLOCTEXT("DHCrowd", "Parts", "Parts dealer");
		case 4: return NSLOCTEXT("DHCrowd", "Fruit", "Fruit seller");
		default: return NSLOCTEXT("DHCrowd", "Jars", "Potter");
		}
	case EDHCivilJob::Worker: return NSLOCTEXT("DHCrowd", "Worker", "Mechanic");
	case EDHCivilJob::Porter: return NSLOCTEXT("DHCrowd", "Porter", "Porter");
	case EDHCivilJob::Guard: return NSLOCTEXT("DHCrowd", "Guard", "City watch");
	default: return P.Look.bOld ? NSLOCTEXT("DHCrowd", "Elder", "Elder") : NSLOCTEXT("DHCrowd", "Citizen", "Citizen");
	}
}

bool UDHCrowdSubsystem::Suits(const FDHTalkWho& T, const FDHResident& P, float& Fits) const
{
	if (!P.Title.IsEmpty() && T.Jobs.Num() == 1 && T.Goods != P.Goods)
	{
		return false;		// what belongs to a single trade is not said by somebody with an office of their own
	}
	if ((T.Jobs.Num() && !T.Jobs.Contains(P.Job)) || (T.Quarters.Num() && !T.Quarters.Contains(P.Quarter)) || (T.Goods >= 0 && (P.Job != EDHCivilJob::Merchant || T.Goods != P.Goods))
		|| (T.bOldOnly && !P.Look.bOld) || (T.bRiding && P.State != DHCrowd::EState::Ride && P.Ride == FDHResident::ERide::None) || (T.bSeated && P.Seated == 0) || (T.bAgain && P.Met < 2))
	{
		return false;
	}
	Fits = (T.Jobs.Num() ? 1.f : 0.f) + (T.Quarters.Num() ? 1.2f : 0.f) + (T.Goods >= 0 ? 1.3f : 0.f) + (T.bOldOnly ? 1.f : 0.f) + (T.bRiding ? 1.6f : 0.f) + (T.bSeated ? 1.f : 0.f) + (T.bAgain ? 4.f : 0.f);
	return true;
}

void UDHCrowdSubsystem::Choices(int32 Person, TArray<int32>& Out, int32 Most) const
{
	Out.Reset();
	if (!People.IsValidIndex(Person) || !Kit)
	{
		return;
	}
	const FDHResident& P = People[Person];
	TArray<TPair<float, int32>, TInlineAllocator<48>> Fit;
	for (int32 A = 0; A < Kit->Asks.Num(); ++A)
	{
		const FDHTalkAsk& T = Kit->Asks[A];
		float Fits = 0.f;
		if (P.Asked.Contains(T.Name) || (!T.After.IsNone() && !P.Asked.Contains(T.After)) || !Suits(T, P, Fits))
		{
			continue;
		}
		// what follows from the last answer comes first, then what belongs to who they are; the rest is their own order
		const float Follows = T.After.IsNone() ? 0.f : P.Asked.Num() && P.Asked.Last() == T.After ? 6.f : 2.f;
		Fit.Add({DHCrowd::Hash01(Person, 700 + A) + Fits * .8f + Follows, A});
	}
	Fit.Sort([](const TPair<float, int32>& A, const TPair<float, int32>& B) { return A.Key > B.Key; });
	for (const TPair<float, int32>& F : Fit)
	{
		if (Out.Num() < Most)
		{
			Out.Add(F.Value);
		}
	}
}

FText UDHCrowdSubsystem::Answer(int32 Person, int32 Ask)
{
	if (!People.IsValidIndex(Person) || !Kit || !Kit->Asks.IsValidIndex(Ask))
	{
		return FText::GetEmpty();
	}
	People[Person].Asked.Add(Kit->Asks[Ask].Name);
	return Say(Person, EDHTalkTopic::Answer, Kit->Asks[Ask].Name);
}

bool UDHCrowdSubsystem::Researches() const
{
	const UDHWorldProgress* W = UDHWorldProgress::Get(this);
	return !W || W->Now().bResearch;
}

FText UDHCrowdSubsystem::Say(int32 Person, EDHTalkTopic Topic, FName Ask)
{
	if (!People.IsValidIndex(Person) || !Kit)
	{
		return FText::GetEmpty();
	}
	FDHResident& P = People[Person];
	if (Person == Engineer && Topic == EDHTalkTopic::Greeting && !Researches())
	{
		const FText First = FText::Format(NSLOCTEXT("DHCrowd", "FirstMeeting", "So you are the one with the old walker. {0}, head engineer. Bring me marks and field notes, and we will draw you something better."), FText::FromString(P.Look.Name));
		if (Person == Speaker)
		{
			Use(P, EDHCivilClip::TalkA, 1.f);
		}
		OnTalk.Broadcast(Person, Topic, First);
		return First;
	}
	TArray<TPair<float, int32>, TInlineAllocator<48>> Fit;
	for (int32 Round = 0; Round < 2 && Fit.IsEmpty(); ++Round)
	{
		for (int32 L = 0; L < Kit->Lines.Num(); ++L)
		{
			const FDHTalkLine& T = Kit->Lines[L];
			float Fits = 0.f;
			if (T.Topic != Topic || (Topic == EDHTalkTopic::Answer && T.Ask != Ask) || !Suits(T, P, Fits))
			{
				continue;
			}
			if (Round && P.Said.Contains(L))
			{
				P.Said.Remove(L);
			}
			if (!P.Said.Contains(L))
			{
				// what fits them best comes first; the order among equals is their own
				Fit.Add({DHCrowd::Hash01(Person, L) + Fits * .55f, L});
			}
		}
	}
	if (Fit.IsEmpty())
	{
		return FText::GetEmpty();
	}
	Fit.Sort([](const TPair<float, int32>& A, const TPair<float, int32>& B) { return A.Key > B.Key; });
	P.Said.Add(Fit[0].Value);
	FString Words = Kit->Lines[Fit[0].Value].Text.ToString();
	if (Words.Contains(TEXT("{")) && City && City->Stops.Num())
	{
		int32 Stop = 0;
		for (int32 S = 1; S < City->Stops.Num(); ++S)
		{
			Stop = FVector::DistSquared2D(City->Stops[S].At.GetLocation(), P.At) < FVector::DistSquared2D(City->Stops[Stop].At.GetLocation(), P.At) ? S : Stop;
		}
		const FVector To = City->Stops[Stop].At.GetLocation() - P.At;
		static const TCHAR* Winds[8] = {TEXT("east"), TEXT("south-east"), TEXT("south"), TEXT("south-west"), TEXT("west"), TEXT("north-west"), TEXT("north"), TEXT("north-east")};
		const UDHTramLine* Trams = GetWorld()->GetSubsystem<UDHTramLine>();
		const float Due = Trams ? Trams->GetDue(Stop) : 60.f;
		Words.ReplaceInline(TEXT("{stop}"), *City->Stops[Stop].Name);
		Words.ReplaceInline(TEXT("{way}"), To.Size2D() < 2500.0 ? TEXT("just over there") : *FString::Printf(TEXT("to the %s"), Winds[(FMath::RoundToInt(FMath::RadiansToDegrees(FMath::Atan2(To.Y, To.X)) / 45.f) + 8) % 8]));
		Words.ReplaceInline(TEXT("{due}"), Due < 20.f ? TEXT("any moment now") : Due < 50.f ? TEXT("in half a minute or so") : Due < 90.f ? TEXT("in about a minute") : TEXT("in a couple of minutes"));
		Words.ReplaceInline(TEXT("{name}"), *P.Look.Name);
	}
	const FText Told = FText::FromString(Words);
	if (Person == Speaker)
	{
		Use(P, P.Seated != 0 ? EDHCivilClip::SitTalk : DHCrowd::Hash01(Person, Fit[0].Value) < .5f ? EDHCivilClip::TalkA : EDHCivilClip::TalkB, 1.f);
	}
	OnTalk.Broadcast(Person, Topic, Told);
	return Told;
}

/** Lids, mouth and brows. Whoever speaks to the player forms the very words that appear; people deep in talk with each other move their lips by turns. */
void UDHCrowdSubsystem::Face(int32 I, float Dt)
{
	FDHResident& P = People[I];
	ADHCivilian* F = Figures.IsValidIndex(P.Figure) ? Figures[P.Figure].Get() : nullptr;
	if (!F)
	{
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	float WantOpen = 0.f, WantRound = 0.f, WantSmile = 0.f, WantFrown = 0.f;
	if (I == Speaker)
	{
		WantOpen = MouthOpen;
		WantRound = MouthRound;
		WantSmile = P.Job == EDHCivilJob::Guard ? .1f : MouthOpen > .02f ? .2f : .55f;
	}
	else
	{
		const bool bTalks = P.Clip == EDHCivilClip::TalkA || P.Clip == EDHCivilClip::TalkB || P.Clip == EDHCivilClip::SitTalk || P.Clip == EDHCivilClip::Sell;
		if (bTalks)
		{
			// a phrase, a pause for the answer, a phrase
			const float Own = DHCrowd::Hash01(I, 31), T = float(Now) + Own * 40.f;
			const bool bSays = FMath::Frac(T / (3.1f + Own)) < .62f;
			const float Beat = T * (6.6f + 1.3f * Own);
			const float Syllable = DHCrowd::Hash01(I, 900 + int32(Beat) % 977);
			WantOpen = bSays && Syllable > .16f ? FMath::Sin(FMath::Frac(Beat) * UE_PI) * (.35f + .65f * Syllable) : 0.f;
			WantRound = FMath::Frac(Syllable * 13.f) * 2.f - 1.f;
			WantSmile = bSays ? .15f : .4f;
		}
		else if (P.Clip == EDHCivilClip::Wave)
		{
			WantSmile = .9f;
			WantOpen = .25f;
		}
		else if (P.Clip == EDHCivilClip::Flee || P.Clip == EDHCivilClip::Startle)
		{
			WantOpen = .8f;
		}
		else if (P.Clip == EDHCivilClip::SitEat)
		{
			WantOpen = .22f * FMath::Max(FMath::Sin(float(Now) * 7.f + I), 0.f);
		}
		else
		{
			WantSmile = DHCrowd::Hash01(I, 32) * .35f;
			WantFrown = P.Job == EDHCivilJob::Guard ? .45f : 0.f;
		}
	}
	const auto Ease = [Dt](float& X, float To, float Rate) { X += (To - X) * (1.f - FMath::Exp(-Rate * Dt)); };
	Ease(P.Open, WantOpen, 26.f);
	Ease(P.Round, WantRound, 18.f);
	Ease(P.Smile, WantSmile, 5.f);
	Ease(P.Frown, WantFrown, 5.f);
	// a blink takes a sixth of a second; now and then there are two in a row
	if (Now > P.Blink + .17)
	{
		const float R = FMath::FRand();
		P.Blink = Now + (R < .14f ? .22 : 1.6 + 4.2 * FMath::FRand());
	}
	const float B = float(Now - P.Blink) / .17f, Lid = B > 0.f && B < 1.f ? FMath::Sin(B * UE_PI) : 0.f;
	F->Emote(P.Open, P.Round, P.Smile, P.Frown, FMath::Min(Lid * 1.25f, 1.f));
}

int32 UDHCrowdSubsystem::InReach() const
{
	const APlayerController* PC = Player();
	const ACharacter* C = PC ? Cast<ACharacter>(PC->GetPawn()) : nullptr;
	if (!C || C->GetSimpleCollisionRadius() > 60.f || !City)
	{
		return -1;
	}
	int32 Best = -1;
	float Score = 1e9f;
	const FVector At = C->GetActorLocation(), F = C->GetActorForwardVector();
	for (int32 I : Close)
	{
		const FDHResident& P = People[I];
		const FVector V = P.At - At;
		const float D = V.Size2D();
		// a counter stands between a merchant and the street
		const float Reach = P.Job == EDHCivilJob::Merchant ? 330.f : 230.f;
		if (P.State == DHCrowd::EState::Flee || P.Path.Num() || D > Reach || FMath::Abs(V.Z) > 260.f)
		{
			continue;
		}
		const float Ahead = D > 1.f ? float(V.X * F.X + V.Y * F.Y) / D : 1.f;
		const float S = D * (1.6f - Ahead);
		if (Ahead > .25f && S < Score)
		{
			Score = S;
			Best = I;
		}
	}
	if (Best >= 0 && City->Spots.IsValidIndex(People[Best].Spot) && People[Best].State == DHCrowd::EState::Stay)
	{
		// the free place beside somebody who sits: whoever turns to it wants to sit down, not to talk
		const EDHSpot Kind = City->Spots[People[Best].Spot].Kind;
		for (int32 S = 0; S < City->Spots.Num() && (Kind == EDHSpot::Sit || Kind == EDHSpot::Stool); ++S)
		{
			const FDHCitySpot& K = City->Spots[S];
			const FVector V = K.At - At;
			const float D = V.Size2D();
			if ((K.Kind == EDHSpot::Sit || K.Kind == EDHSpot::Stool) && D < 170.f && FMath::Abs(V.Z) < 180.f && !IsSpotTaken(S))
			{
				const float Ahead = D > 1.f ? float(V.X * F.X + V.Y * F.Y) / D : 1.f;
				if (Ahead > .8f && D * (1.6f - Ahead) < Score * .92f)
				{
					return -1;
				}
			}
		}
	}
	if (Best >= 0)
	{
		const UDHMechSubsystem* Mechs = GetWorld()->GetSubsystem<UDHMechSubsystem>();
		if (Mechs && Mechs->CanClimbIn())
		{
			return -1;
		}
		// a machine that is as near wants the key for itself
		for (TActorIterator<ADHHoverVehicle> It(GetWorld()); It; ++It)
		{
			if (!It->IsWrecked() && !It->GetController() && FVector::Dist2D(It->GetActorLocation(), At) < It->BoardDistance && !UDHStreetsSubsystem::Forbids(*It))
			{
				return -1;
			}
		}
	}
	return Best;
}

bool UDHCrowdSubsystem::HandleUseKey()
{
	if (Speaker >= 0)
	{
		CloseTalk();
		return true;
	}
	if (GetWorld()->GetRealTimeSeconds() - TalkClosed < .25)
	{
		return true;
	}
	const int32 I = InReach();
	if (I < 0)
	{
		return false;
	}
	OpenTalk(I);
	return true;
}

bool UDHCrowdSubsystem::IsWaitingForAnswer() const
{
	return Speaker >= 0 && Card.IsValid() && Card->IsWaiting();
}

FVector UDHCrowdSubsystem::FaceOf(const FDHResident& P) const
{
	return P.At + FVector(0, 0, P.Seated != 0 ? 112.f : 152.f * P.Look.Scale.Z);
}

void UDHCrowdSubsystem::Soften(bool bSoft)
{
	IConsoleVariable* Q = IConsoleManager::Get().FindConsoleVariable(TEXT("r.DepthOfFieldQuality"));
	if (Q && bSoft && SoftBefore < 0)
	{
		SoftBefore = Q->GetInt();
		Q->Set(2, ECVF_SetByConsole);
	}
	else if (Q && !bSoft && SoftBefore >= 0)
	{
		Q->Set(SoftBefore, ECVF_SetByConsole);
		SoftBefore = -1;
	}
}

bool UDHCrowdSubsystem::TalkShot(FVector& At, FRotator& Way, float& Lens) const
{
	const APlayerController* PC = Player();
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	const UGameViewportClient* View = GetWorld()->GetGameViewport();
	if (!Pawn || !View || !People.IsValidIndex(Speaker))
	{
		return false;
	}
	const FDHResident& P = People[Speaker];
	const FVector Me = Pawn->GetActorLocation();
	FVector To = FVector(P.At.X - Me.X, P.At.Y - Me.Y, 0).GetSafeNormal(UE_SMALL_NUMBER, Pawn->GetActorForwardVector());
	if (P.Seated != 0)
	{
		// whoever stays on a bench does not turn round: the eye comes round to them, so that nobody is spoken to from behind
		const float Off = FMath::FindDeltaAngleDegrees(P.WantYaw, float((-To).Rotation().Yaw));
		To = -FRotator(0, P.WantYaw + FMath::Clamp(Off, -50.f, 50.f), 0).Vector();
	}
	const FVector Side = FVector(-To.Y, To.X, 0) * TalkSide;
	const float Face = FaceOf(P).Z;
	// the eye goes up to them, past the player, and creeps a little closer still while they talk
	const float In = 12.f * FMath::SmoothStep(0.f, 1.f, TalkFor / 9.f);
	At = FVector(P.At.X, P.At.Y, Face - 4.f) - To * (172.f - In) + Side * 34.f;
	const FVector Look = FVector(P.At.X - At.X, P.At.Y - At.Y, 0).GetSafeNormal();
	const FVector Mark = FVector(P.At.X, P.At.Y, Face - 11.f) + FVector(-Look.Y, Look.X, 0) * 21.f;             // they stand left of the middle, their words right of it
	FVector2D Size(16, 9);
	View->GetViewportSize(Size);
	Lens = FMath::RadiansToDegrees(2.f * FMath::Atan(FMath::Tan(FMath::DegreesToRadians(12.8f)) * float(Size.X / FMath::Max(Size.Y, 1.))));
	FHitResult H;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHTalkShot), false, Pawn);
	const FVector From = FVector(Me.X, Me.Y, At.Z);
	if (GetWorld()->SweepSingleByChannel(H, From, At, FQuat::Identity, ECC_Camera, FCollisionShape::MakeSphere(11.f), Q) && !H.bStartPenetrating)
	{
		At = H.Location;
	}
	Way = (Mark - At).Rotation();
	return true;
}

void UDHCrowdSubsystem::OpenTalk(int32 I)
{
	APlayerController* PC = Player();
	UGameViewportClient* View = GetWorld()->GetGameViewport();
	if (!People.IsValidIndex(I) || !PC || !View || Speaker >= 0)
	{
		return;
	}
	FDHResident& P = People[I];
	Speaker = I;
	++P.Met;
	MouthOpen = MouthRound = 0.f;
	{
		// someone who has been asked nearly everything can be asked again
		TArray<int32> Open;
		Choices(I, Open);
		if (Open.Num() < 2)
		{
			P.Asked.Reset();
		}
	}
	if (P.State != DHCrowd::EState::Ride)
	{
		P.Left = FMath::Max(P.Left, 5.f);
		P.State = DHCrowd::EState::Speak;
	}
	if (PC->GetPawn())
	{
		const FVector V = PC->GetPawn()->GetActorLocation() - P.At;
		if (P.Seated == 0 || (City->Spots.IsValidIndex(P.Spot) && City->Spots[P.Spot].Kind == EDHSpot::Stool))
		{
			P.WantYaw = FMath::RadiansToDegrees(FMath::Atan2(V.Y, V.X));
		}
		PC->GetPawn()->SetActorRotation(FRotator(0, FMath::RadiansToDegrees(FMath::Atan2(-V.Y, -V.X)), 0));
	}
	// the view goes over the shoulder that has more room behind it
	FVector At[2];
	FRotator Way[2];
	float Wide = 60.f;
	TalkFor = 0.f;
	bool bShot = true;
	for (int32 K = 0; K < 2; ++K)
	{
		TalkSide = K ? -1.f : 1.f;
		bShot &= TalkShot(At[K], Way[K], Wide);
	}
	if (bShot)
	{
		const FVector Me = PC->GetPawn()->GetActorLocation();
		const int32 K = FVector::Dist2D(At[1], Me) > FVector::Dist2D(At[0], Me) + 25.0 ? 1 : 0;
		TalkSide = K ? -1.f : 1.f;
		if (!TalkView)
		{
			FActorSpawnParameters Spawn;
			Spawn.ObjectFlags |= RF_Transient;
			TalkView = GetWorld()->SpawnActor<ACameraActor>(Spawn);
			UCameraComponent* C = TalkView->GetCameraComponent();
			C->SetConstraintAspectRatio(false);
			// what lies behind them goes soft
			C->PostProcessSettings.bOverride_DepthOfFieldFstop = true;
			C->PostProcessSettings.DepthOfFieldFstop = 1.2f;
			C->PostProcessSettings.bOverride_DepthOfFieldFocalDistance = true;
			C->PostProcessSettings.DepthOfFieldFocalDistance = 168.f;
		}
		TalkView->SetActorLocationAndRotation(At[K], Way[K]);
		TalkView->GetCameraComponent()->SetFieldOfView(Wide);
		PC->SetViewTargetWithBlend(TalkView, .75f, VTBlend_EaseInOut, 2.6f);
		Soften(true);
	}
	Card = SNew(SDHTalkCard).Owner(this).Person(I);
	View->AddViewportWidgetContent(Card.ToSharedRef(), 40);
	FInputModeUIOnly Mode;
	Mode.SetWidgetToFocus(Card);
	Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
	PC->SetInputMode(Mode);
	PC->SetShowMouseCursor(true);
	PC->FlushPressedKeys();
}

void UDHCrowdSubsystem::CloseTalk()
{
	if (Speaker < 0)
	{
		return;
	}
	FDHResident& P = People[Speaker];
	if (Speaker == Engineer && !Researches())
	{
		UDHWorldProgress::Get(this)->GrantResearch();
	}
	Speaker = -1;
	TalkClosed = GetWorld()->GetRealTimeSeconds();
	if (P.Ride != FDHResident::ERide::None)
	{
		P.NextFidget = GetWorld()->GetTimeSeconds() + 1.5;
		if (!P.Path.Num() && !P.bSits)
		{
			TakePlace(int32(&P - People.GetData()));
			P.NextFidget = GetWorld()->GetTimeSeconds() + 1.5;
		}
	}
	else if (P.Way.IsValidIndex(P.Next))
	{
		P.State = DHCrowd::EState::Walk;
	}
	else
	{
		P.State = DHCrowd::EState::Stay;
		P.NextFidget = GetWorld()->GetTimeSeconds() + 1.5;
		if (City->Spots.IsValidIndex(P.Spot))
		{
			P.WantYaw = City->Spots[P.Spot].Yaw;
		}
	}
	if (Card.IsValid())
	{
		if (UGameViewportClient* View = GetWorld()->GetGameViewport())
		{
			View->RemoveViewportWidgetContent(Card.ToSharedRef());
		}
		Card.Reset();
	}
	if (APlayerController* PC = Player())
	{
		PC->SetInputMode(FInputModeGameOnly());
		PC->SetShowMouseCursor(false);
		if (PC->GetPawn() && PC->GetViewTarget() == TalkView)
		{
			PC->SetViewTargetWithBlend(PC->GetPawn(), .5f, VTBlend_EaseInOut, 2.2f);
		}
	}
}

void UDHCrowdSubsystem::OnHud(AHUD* Hud, UCanvas* Canvas)
{
	if (!Hud || !Canvas || Hud->GetWorld() != GetWorld() || Speaker >= 0 || UDHTitleSubsystem::Covers(GetWorld()) || Hud->GetOwningPlayerController() != Player())
	{
		return;
	}
	const int32 I = InReach();
	if (I < 0)
	{
		return;
	}
	// nothing is drawn over the person: a quiet line low on the screen says who it is and which key speaks to them
	const FDHResident& P = People[I];
	if (const UDHBoutiqueSubsystem* Shop = UDHBoutiqueSubsystem::Get(this); Shop && Shop->HasPrompt())
	{
		return;		// the shop says it itself: its desk and its mirrors
	}
	if (const UDHMissionSubsystem* Work = UDHMissionSubsystem::Get(this); Work && Work->HasPrompt())
	{
		return;		// the desk comes before the clerk
	}
	if (const UDHInteractSubsystem* Things = UDHInteractSubsystem::Get(this); Things && Things->HoldsKey())
	{
		return;		// a door, a bed or a free seat lies nearer than they do
	}
	DHCombatDraw::Prompt(Canvas, FDHKeys::Label(EDHAct::Use), FText::Format(NSLOCTEXT("DHCrowd", "TalkTo", "Talk to {0}"), FText::FromString(P.Look.Name)), Trade(P));
}

// ---------------------------------------------------------------------------------------------- tests
FString UDHCrowdSubsystem::Report() const
{
	int32 Count[6] = {}, Jobs[5] = {}, Pieces = 0, Parts = 0;
	for (const FDHResident& P : People)
	{
		++Count[int32(P.State)];
		++Jobs[int32(P.Job)];
	}
	for (const UInstancedSkinnedMeshComponent* C : Crowds)
	{
		Pieces += C != nullptr;
		Parts += C ? C->GetInstanceCount() : 0;
	}
	int32 Around = 0;
	for (const FDHResident& P : People)
	{
		Around += P.State == DHCrowd::EState::Stay && OnSquare.IsValidIndex(P.Spot) && OnSquare[P.Spot];
	}
	return FString::Printf(TEXT("%d residents (%d citizens, %d merchants, %d workers, %d watch, %d porters); %d stay (%d on squares), %d walk, %d flee, %d speak, %d ride, %d at home; %d figures, %d in the crowd as %d instances of %d pieces; %.3f ms"), People.Num(),
		Jobs[0], Jobs[1], Jobs[2], Jobs[3], Jobs[4], Count[0], Around, Count[1], Count[2], Count[3], Count[4], Count[5], Close.Num(), Drawn.Num(), Parts, Pieces, SpentMs);
}

void UDHCrowdSubsystem::SetCounts(int32 Near, int32 Far)
{
	NearCount = FMath::Clamp(Near, 0, Figures.Num());
	FarCount = FMath::Max(Far, 0);
	NextChoice = 0;
}

FString UDHCrowdSubsystem::TalkToNearest()
{
	const APlayerController* PC = Player();
	const FVector At = PC && PC->GetPawn() ? PC->GetPawn()->GetActorLocation() : Eye;
	int32 Best = -1;
	for (int32 I : Close)
	{
		if (Best < 0 || FVector::Dist(People[I].At, At) < FVector::Dist(People[Best].At, At))
		{
			Best = I;
		}
	}
	if (Best < 0)
	{
		return TEXT("nobody");
	}
	OpenTalk(Best);
	return FString::Printf(TEXT("%s, %s, %.1f m away"), *People[Best].Look.Name, *Trade(People[Best]).ToString(), FVector::Dist2D(People[Best].At, At) / 100.0);
}

FString UDHCrowdSubsystem::Ask(EDHTalkTopic Topic)
{
	if (Speaker < 0 || !Card.IsValid())
	{
		return FString();
	}
	return Card->Show(Topic).ToString();
}

TArray<FString> UDHCrowdSubsystem::OffersOf(int32 Person) const
{
	TArray<FString> Out;
	if (People.IsValidIndex(Person) && Kit)
	{
		const FDHResident& P = People[Person];
		Out.Add(FString::Printf(TEXT("%s, %s"), *P.Look.Name, *Trade(P).ToString()));
		TArray<int32> Open;
		Choices(Person, Open);
		for (const int32 A : Open)
		{
			Out.Add(Kit->Asks[A].Text.ToString());
		}
	}
	return Out;
}

TArray<FString> UDHCrowdSubsystem::Offers() const
{
	TArray<FString> Out;
	if (Card.IsValid())
	{
		for (const TPair<int32, FText>& T : Card->GetChoices())
		{
			Out.Add(T.Value.ToString());
		}
	}
	return Out;
}
