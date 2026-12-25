#include "DHShipCrew.h"

#include "Animation/AnimSequence.h"
#include "CanvasItem.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DHAirship.h"
#include "DHArmsComponent.h"
#include "DHAvocet.h"
#include "DHCombatComponent.h"
#include "DHCombatDraw.h"
#include "DHFactions.h"
#include "DHFightComponent.h"
#include "DHFighter.h"
#include "DHFighterBrain.h"
#include "DHPhysiqueComponent.h"
#include "DHRestComponent.h"
#include "DHShipFrame.h"
#include "DHState.h"
#include "DHStealth.h"
#include "DHStory.h"
#include "DHTitleSubsystem.h"
#include "DHVitalsComponent.h"
#include "Engine/Canvas.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Misc/PackageName.h"

DEFINE_LOG_CATEGORY_STATIC(LogDHShipCrew, Log, All);

namespace DHShipCrewLocal
{
	/** Cm a second, on a round and once the whole ship is looking. */
	constexpr double Pace = 150., Haste = 205.;
	/** The clips were drawn with a seat this far behind the feet, and somebody lying has his hips this much nearer to the pillow. */
	constexpr float SeatBack = 60.f, Pillow = 13.f;
	/** Duty_Carry: he turns this far to either side, his hands are this far off there and this high, and the crate is in them for this part of either half. */
	constexpr float CrateTurn = 36.5f, CrateFar = 37.f, CrateHigh = 66.f, StackFar = 46.f, HeldFrom = 0.18f, HeldTo = 0.60f;

	UStaticMesh* Thing(const TCHAR* Name)
	{
		const FString Path = FString::Printf(TEXT("/Game/DragonsHeaven/Ship/Station/SM_DH_T_%s"), Name);
		return FPackageName::DoesPackageExist(Path) ? LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("%s.SM_DH_T_%s"), *Path, Name)) : nullptr;
	}

	UStaticMeshComponent* Put(AActor* Owner, UStaticMesh* Mesh, USceneComponent* On, FName Socket = NAME_None)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Owner);
		C->SetStaticMesh(Mesh);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCanEverAffectNavigation(false);
		C->SetCullDistance(6000.f);
		C->SetupAttachment(On, Socket);
		C->RegisterComponent();
		return C;
	}
}

UDHShipCrew::UDHShipCrew()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PrePhysics;
}

const FDHShipPlan::FGround& UDHShipCrew::Ground() const
{
	const FDHShipPlan& P = FDHShipPlan::Get();
	return bIsStation ? P.Station : P.Ship;
}

USceneComponent* UDHShipCrew::Base() const { return GetOwner() ? GetOwner()->GetRootComponent() : nullptr; }
FVector UDHShipCrew::ToWorld(const FVector& Local) const { return Base()->GetComponentTransform().TransformPosition(Local); }
FVector UDHShipCrew::ToLocal(const FVector& World) const { return Base()->GetComponentTransform().InverseTransformPosition(World); }
float UDHShipCrew::BaseYaw() const { return Base()->GetComponentRotation().Yaw; }

// ---------------------------------------------------------------------------------------------- who there is
void UDHShipCrew::Muster(bool bStation)
{
	Dismiss();
	bIsStation = bStation;
	const FDHShipPlan::FGround& G = Ground();
	for (const FDHCrewMan& D : G.Crew)
	{
		if (D.Tour.IsEmpty())
		{
			continue;
		}
		FMan& M = Men.AddDefaulted_GetRef();
		M.Def = D;
		M.Index = Men.Num() - 1;
		// somewhere in the middle of it, the same way each time
		FRandomStream Dice(GetTypeHash(D.Id.ToString()));
		M.Stop = Dice.RandRange(0, D.Tour.Num() - 1);
		M.Left = Dice.FRandRange(2.f, float(FMath::Max(StopOf(M).Seconds.Y, 4.)));
	}
	for (FMan& M : Men)
	{
		if (!M.Def.With.IsNone())
		{
			M.Leader = Men.IndexOfByPredicate([&M](const FMan& O) { return O.Def.Id == M.Def.With; });
		}
	}
	if (AActor* O = GetOwner())
	{
		AddTickPrerequisiteActor(O);
	}
	if (!HudHandle.IsValid())
	{
		HudHandle = AHUD::OnHUDPostRender.AddUObject(this, &UDHShipCrew::OnHud);
	}
	Stack();
}

void UDHShipCrew::Dismiss()
{
	for (FMan& M : Men)
	{
		if (ADHFighter* F = M.Live.Get())
		{
			F->Destroy();
		}
	}
	Men.Reset();
	Called.Reset();
	for (const TObjectPtr<UStaticMeshComponent>& C : Goods)
	{
		if (C)
		{
			C->DestroyComponent();
		}
	}
	Goods.Reset();
	Piles.Reset();
	bRoused = false;
	Line = INDEX_NONE;
}

void UDHShipCrew::EndPlay(const EEndPlayReason::Type Reason)
{
	Dismiss();
	AHUD::OnHUDPostRender.Remove(HudHandle);
	Super::EndPlay(Reason);
}

void UDHShipCrew::SetOnDuty(bool bOn)
{
	bActive = bOn;
	SinceChoice = 1.f;
}

int32 UDHShipCrew::CountLive() const
{
	int32 N = 0;
	for (const FMan& M : Men)
	{
		N += M.Live.IsValid() && !M.Out ? 1 : 0;
	}
	return N;
}

int32 UDHShipCrew::CountOut() const
{
	int32 N = 0;
	for (const FMan& M : Men)
	{
		N += M.Out ? 1 : 0;
	}
	return N;
}

ADHFighter* UDHShipCrew::Find(FName Id) const
{
	const FMan* M = Men.FindByPredicate([Id](const FMan& O) { return O.Def.Id == Id; });
	return M ? M->Live.Get() : nullptr;
}

// ---------------------------------------------------------------------------------------------- numbers
/** Where one stands who is about to sit down there, or simply the place. */
FVector UDHShipCrew::Stand(const FDHShipPlace& P) const
{
	FVector At;
	const FDHWalk& W = Ground().Walk;
	return W.CanStand(P.At) || !W.Nearest(P.At, At, 220.f) ? P.At : FVector(At.X, At.Y, P.At.Z);
}

FVector UDHShipCrew::Along(const TArray<FVector>& Way, double Far, FVector* Dir)
{
	for (int32 I = 0; I + 1 < Way.Num(); ++I)
	{
		const double L = FVector::Dist(Way[I], Way[I + 1]);
		if (Far <= L || I + 2 == Way.Num())
		{
			if (Dir)
			{
				*Dir = (Way[I + 1] - Way[I]).GetSafeNormal2D();
			}
			return FMath::Lerp(Way[I], Way[I + 1], L > 1. ? FMath::Clamp(Far / L, 0., 1.) : 1.);
		}
		Far -= L;
	}
	return Way.Num() ? Way.Last() : FVector::ZeroVector;
}

void UDHShipCrew::Leave(FMan& M)
{
	if (M.Def.Tour.Num() < 2)
	{
		M.Left = 1e6f;
		return;
	}
	const FDHCrewStop& S = StopOf(M);
	const FVector From = Stand(PlaceOf(M));
	M.Stop = (M.Stop + 1) % M.Def.Tour.Num();
	const FVector To = Stand(PlaceOf(M));
	M.Way.Reset();
	M.Way.Add(From);
	if (M.bExtra || bRoused)
	{
		// his round is not in the plan
		TArray<FVector> Found;
		if (Ground().Walk.Way(From, To, Found))
		{
			M.Way.Append(Found);
		}
	}
	else
	{
		M.Way.Append(S.Way);
	}
	M.Way.Add(To);
	M.Long = FDHWalk::Length(From, M.Way);
	M.Walked = M.LastWalked = 0.;
	M.Stuck = 0.f;
	M.bWalks = true;
}

void UDHShipCrew::Arrive(FMan& M)
{
	M.bWalks = false;
	const FVector2D S = StopOf(M).Seconds;
	M.Left = float(FMath::FRandRange(S.X, S.Y)) * (bRoused ? 0.45f : 1.f);
	M.Clock = 0.f;
}

/** Back to what he was doing, from wherever he has got to. */
void UDHShipCrew::WayBack(FMan& M, const FVector& From)
{
	const FVector To = Stand(PlaceOf(M));
	TArray<FVector> Found;
	M.Way.Reset();
	M.Way.Add(From);
	if (Ground().Walk.Way(From, To, Found))
	{
		M.Way.Append(Found);
	}
	else
	{
		M.Way.Add(To);
	}
	M.Long = FDHWalk::Length(From, M.Way);
	M.Walked = M.LastWalked = 0.;
	M.Stuck = 0.f;
	M.bWalks = true;
}

void UDHShipCrew::Advance(FMan& M, float Dt)
{
	if (M.Out || M.Leader != INDEX_NONE)
	{
		return;
	}
	if (M.bWalks)
	{
		M.Walked += Dt * (bRoused ? DHShipCrewLocal::Haste : DHShipCrewLocal::Pace);
		if (M.Walked >= M.Long)
		{
			Arrive(M);
		}
	}
	else if ((M.Left -= Dt) <= 0.f)
	{
		Leave(M);
	}
}

void UDHShipCrew::Where(const FMan& M, FVector& At, float& Yaw) const
{
	if (M.Out)
	{
		At = M.OutAt;
		Yaw = M.OutYaw;
	}
	else if (Men.IsValidIndex(M.Leader))
	{
		const FMan& L = Men[M.Leader];
		if (const ADHFighter* F = L.Live.Get())
		{
			At = ToLocal(F->GetActorLocation()) - FVector(0, 0, 87.);
			Yaw = F->GetActorRotation().Yaw - BaseYaw();
		}
		else
		{
			Where(L, At, Yaw);
		}
		const FVector Beside = At + FRotator(0, Yaw, 0).RotateVector(FVector(M.Def.Side, 0.));
		FVector Free;
		At = Ground().Walk.CanStand(Beside) ? Beside : Ground().Walk.Nearest(Beside, Free, 200.f) ? Free : At;
	}
	else if (M.bWalks)
	{
		FVector Dir = FVector::ForwardVector;
		At = Along(M.Way, M.Walked, &Dir);
		Yaw = Dir.Rotation().Yaw;
	}
	else
	{
		At = Stand(PlaceOf(M));
		Yaw = PlaceOf(M).Yaw;
	}
}

/** He has lost whoever he walked with and goes the round himself. */
void UDHShipCrew::Lead(FMan& M)
{
	if (!Men.IsValidIndex(M.Leader))
	{
		return;
	}
	const FMan& L = Men[M.Leader];
	M.Def.Tour = L.Def.Tour;
	M.bExtra = true;
	M.Stop = L.Stop;
	FVector At;
	float Yaw;
	Where(M, At, Yaw);
	M.Leader = INDEX_NONE;
	WayBack(M, M.Live.IsValid() ? ToLocal(M.Live->GetActorLocation()) - FVector(0, 0, 87.) : At);
}

/** A round through his zone: from one place where one can look about to the next. */
void UDHShipCrew::Patrol(FMan& M, bool bAll)
{
	const FDHShipPlan::FGround& G = Ground();
	TArray<int32> Good;
	for (int32 I = 0; I < G.Places.Num(); ++I)
	{
		const FDHShipPlace& P = G.Places[I];
		const FDHShipRoom* R = bIsStation ? nullptr : FDHShipPlan::Get().Room(P.Room);
		const bool bHere = bIsStation || (R && R->Zone == M.Def.Zone);
		if (bHere && (P.Duty == TEXT("Look") || P.Duty == TEXT("Guard") || (bAll && !IsSeat(P.Duty) && P.Duty != TEXT("Hide"))))
		{
			Good.Add(I);
		}
	}
	if (Good.Num() < 2)
	{
		return;
	}
	if (M.ExtraPlaces.IsEmpty())
	{
		for (int32 I = 0; I < 5; ++I)
		{
			const int32 P = Good[FMath::RandRange(0, Good.Num() - 1)];
			if (M.ExtraPlaces.IsEmpty() || M.ExtraPlaces.Last() != P)
			{
				M.ExtraPlaces.Add(P);
			}
		}
	}
	M.Def.Tour.Reset();
	for (const int32 P : M.ExtraPlaces)
	{
		FDHCrewStop& S = M.Def.Tour.AddDefaulted_GetRef();
		S.Place = P;
		S.Duty = TEXT("Look");
		S.Seconds = FVector2D(4., 11.);
	}
	M.Stop = 0;
	M.bExtra = true;
}

void UDHShipCrew::Rouse()
{
	if (bRoused)
	{
		return;
	}
	bRoused = true;
	for (FMan& M : Men)
	{
		if (M.Out)
		{
			continue;
		}
		FVector At;
		float Yaw;
		if (const ADHFighter* F = M.Live.Get())
		{
			At = ToLocal(F->GetActorLocation()) - FVector(0, 0, 87.);
		}
		else
		{
			Where(M, At, Yaw);
		}
		// who guards a door goes on guarding it; everybody else goes and looks
		const bool bGuards = M.Def.Tour.Num() == 1 && StopOf(M).Duty == TEXT("Guard");
		if (!bGuards && M.Leader == INDEX_NONE)
		{
			Patrol(M, true);
			WayBack(M, At);
		}
		if (UDHSensesComponent* S = M.Senses.Get())
		{
			S->Sharp = FMath::Max(S->Sharp, 1.25f);
		}
	}
}

int32 UDHShipCrew::Reinforce(FName Zone, int32 Number, const FVector& At)
{
	const FDHShipPlan& Plan = FDHShipPlan::Get();
	const FDHShipPlan::FGround& G = Ground();
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const FVector Her = PC && PC->GetPawn() ? ToLocal(PC->GetPawn()->GetActorLocation()) : At;
	// ---- out of which door: the nearest one from which she is far enough and which she cannot see
	double Best = 1e9;
	FVector Door = FVector::ZeroVector;
	for (const FDHShipDoor& D : G.Doors)
	{
		if (bIsStation ? !D.Lock.Id.IsNone() : !D.bStair)
		{
			continue;
		}
		const FVector From = bIsStation ? D.From : D.From + (D.From - D.To).GetSafeNormal2D() * 70.;
		const double Gap = FVector::Dist2D(From, Her) + FMath::Abs(From.Z - Her.Z) * 4.;
		if (Gap < (bIsStation ? 4500. : 1900.) || (bIsStation && Seen(ToWorld(From + FVector(0, 0, 120)), 1e6f)))
		{
			continue;
		}
		TArray<FVector> Way;
		const FDHShipRoom* R = bIsStation ? nullptr : Plan.Room(D.B);
		if (Gap < Best && (bIsStation || (R && FMath::Abs(R->Box.Min.Z - At.Z) < 900.)) && G.Walk.Way(From, At, Way))
		{
			const double Far = FDHWalk::Length(From, Way);
			if (Far < Best && Far < 16000.)
			{
				Best = Far;
				Door = From;
			}
		}
	}
	if (Best > 1e8)
	{
		return 0;
	}
	int32 Came = 0;
	for (int32 I = 0; I < Number; ++I)
	{
		FMan& M = Men.AddDefaulted_GetRef();
		M.Index = Men.Num() - 1;
		M.Def.Id = FName(*FString::Printf(TEXT("extra%d"), M.Index));
		M.Def.Unit = I == 0 && Number > 2 ? TEXT("Sergeant") : TEXT("Trooper");
		M.Def.Zone = Zone;
		M.Def.Tour.AddDefaulted();
		Patrol(M, false);
		if (M.ExtraPlaces.IsEmpty())
		{
			Men.Pop();
			break;
		}
		FVector From;
		const FVector Spread = Door + FRotator(0, I * 130.f, 0).Vector() * (I ? 85. : 0.);
		WayBack(M, G.Walk.CanStand(Spread) ? Spread : G.Walk.Nearest(Spread, From, 200.f) ? From : Door);
		if (bActive && Wake(M))
		{
			if (UDHSensesComponent* S = M.Senses.Get())
			{
				S->Search(ToWorld(At), 45.f);
			}
		}
		++Came;
	}
	Called.FindOrAdd(Zone) += Came;
	UE_LOG(LogDHShipCrew, Display, TEXT("%d more for %s, %.0f m away"), Came, *Zone.ToString(), Best / 100.);
	return Came;
}

void UDHShipCrew::KeepOut(FName Room)
{
	Closed = Room;
	const FDHShipRoom* R = Room.IsNone() ? nullptr : FDHShipPlan::Get().Room(Room);
	for (FMan& M : Men)
	{
		if (ADHFighter* F = R && !M.Out ? M.Live.Get() : nullptr)
		{
			if (R->Box.ExpandBy(60.).IsInside(ToLocal(F->GetActorLocation())))
			{
				Sleep(M);
			}
		}
	}
}

// ---------------------------------------------------------------------------------------------- for the saved game
FDHCrewPage UDHShipCrew::Write() const
{
	FDHCrewPage P;
	P.bRoused = bRoused;
	P.Called = Called;
	for (const FMan& M : Men)
	{
		FDHCrewManPage& Q = P.Men.AddDefaulted_GetRef();
		Q.Stop = uint8(M.Stop);
		Q.bWalks = M.bWalks;
		Q.Walked = float(M.Walked);
		Q.Left = M.Left;
		Q.Out = M.Out;
		Q.At = M.OutAt;
		Q.Yaw = M.OutYaw;
		if (M.Def.Id.ToString().StartsWith(TEXT("extra")))
		{
			FDHCrewExtraPage& E = P.Extra.AddDefaulted_GetRef();
			E.Unit = M.Def.Unit;
			E.Zone = M.Def.Zone;
			E.Places = M.ExtraPlaces;
		}
	}
	return P;
}

void UDHShipCrew::Read(const FDHCrewPage& Page)
{
	Muster(bIsStation);
	const int32 First = Men.Num();
	const int32 Places = Ground().Places.Num();
	for (const FDHCrewExtraPage& E : Page.Extra)
	{
		FMan& M = Men.AddDefaulted_GetRef();
		M.Index = Men.Num() - 1;
		M.Def.Id = FName(*FString::Printf(TEXT("extra%d"), M.Index));
		M.Def.Unit = E.Unit;
		M.Def.Zone = E.Zone;
		M.Def.Tour.AddDefaulted();
		M.ExtraPlaces = E.Places.FilterByPredicate([Places](int32 P) { return P >= 0 && P < Places; });
		Patrol(M, false);
	}
	Called = Page.Called;
	const bool bFits = Page.Men.Num() == First + Page.Extra.Num();
	UE_CLOG(!bFits, LogDHShipCrew, Warning, TEXT("The saved crew has %d people, the plan %d: they begin their rounds anew"), Page.Men.Num(), Men.Num());
	for (int32 I = 0; bFits && I < Men.Num(); ++I)
	{
		FMan& M = Men[I];
		const FDHCrewManPage& Q = Page.Men[I];
		M.Out = Q.Out;
		M.OutAt = Q.At;
		M.OutYaw = Q.Yaw;
		if (M.Leader == INDEX_NONE && !Page.bRoused)
		{
			M.Stop = Q.Stop % M.Def.Tour.Num();
			M.Left = Q.Left;
			if (Q.bWalks && M.Def.Tour.Num() > 1)
			{
				M.Stop = (M.Stop + M.Def.Tour.Num() - 1) % M.Def.Tour.Num();
				Leave(M);
				M.Walked = FMath::Min(double(Q.Walked), M.Long);
			}
		}
	}
	for (FMan& M : Men)
	{
		if (Men.IsValidIndex(M.Leader) && Men[M.Leader].Out)
		{
			Lead(M);
		}
	}
	if (Page.bRoused)
	{
		Rouse();
	}
	SinceChoice = 1.f;
}

// ---------------------------------------------------------------------------------------------- ways
bool UDHShipCrew::Guide(int32 Man, const FVector& From, const FVector& To, FVector& Next)
{
	if (!Men.IsValidIndex(Man) || !Base())
	{
		return false;
	}
	FMan& M = Men[Man];
	const FDHWalk& W = Ground().Walk;
	const FVector A = ToLocal(From) - FVector(0, 0, 60.), B = ToLocal(To);
	if (FMath::Abs(A.Z - B.Z) < 170. && W.IsStraight(A, B))
	{
		M.Path.Reset();
		M.bNoWay = false;
		Next = To;
		return true;
	}
	const bool bMoved = FVector::DistSquared(B, M.PathTo) > FMath::Square(M.Path.Num() > 6 ? 350. : 160.);
	const double Off = M.Path.IsValidIndex(M.Leg) ? FMath::PointDistToSegment(A, M.Leg ? M.Path[M.Leg - 1] : A, M.Path[M.Leg]) : 0.;
	if (bMoved || M.PathAge > 6.f || Off > 260. || (M.Path.IsEmpty() && !M.bNoWay) || (M.bNoWay && M.PathAge > 1.5f))
	{
		if (SearchFrame != GFrameCounter)
		{
			SearchFrame = GFrameCounter;
			Searches = 0;
		}
		if (Searches < 2)
		{
			++Searches;
			M.PathTo = B;
			M.PathAge = FMath::FRand();
			M.Leg = 0;
			M.bNoWay = !W.Way(A, B, M.Path);
		}
	}
	if (M.bNoWay || M.Path.IsEmpty())
	{
		// his turn to think has not come yet: he stays where he is that long
		Next = From;
		return !M.bNoWay;
	}
	while (M.Leg < M.Path.Num() - 1 && FVector::DistSquared2D(A, M.Path[M.Leg]) < FMath::Square(75.) && FMath::Abs(A.Z - M.Path[M.Leg].Z) < 160.)
	{
		++M.Leg;
	}
	Next = M.Leg == M.Path.Num() - 1 ? To : ToWorld(M.Path[M.Leg]);
	return true;
}

void UDHShipCrew::Carry(const FTransform& Step)
{
	for (FMan& M : Men)
	{
		if (ADHFighter* F = M.Live.Get())
		{
			F->Brain->Carry(Step);
		}
	}
}

// ---------------------------------------------------------------------------------------------- people
bool UDHShipCrew::Seen(const FVector& World, float Near) const
{
	FVector Eye;
	FRotator Look;
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!PC)
	{
		return false;
	}
	PC->GetPlayerViewPoint(Eye, Look);
	const FVector D = World - Eye;
	if (D.SizeSquared() > FMath::Square(double(Near)) || (D.GetSafeNormal() | Look.Vector()) < 0.45)
	{
		return false;
	}
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHCrewSeen), false, PC->GetPawn());
	return !GetWorld()->LineTraceTestByChannel(Eye, World, ECC_Visibility, Q);
}

void UDHShipCrew::Choose()
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	if (!Pawn)
	{
		return;
	}
	const FVector Her = ToLocal(Pawn->GetActorLocation()) - FVector(0, 0, 87.);
	struct FNear { double Far; int32 I; };
	TArray<FNear> Order;
	for (FMan& M : Men)
	{
		FVector At;
		float Yaw;
		if (const ADHFighter* F = M.Live.Get())
		{
			At = ToLocal(F->GetActorLocation()) - FVector(0, 0, 87.);
		}
		else
		{
			Where(M, At, Yaw);
		}
		const double Far = FVector::Dist2D(At, Her) + 4. * FMath::Max(FMath::Abs(At.Z - Her.Z) - 250., 0.);
		Order.Add(FNear{Far, M.Index});
	}
	Order.Sort([](const FNear& A, const FNear& B) { return A.Far < B.Far; });
	int32 N = 0, New = 0;
	for (const FNear& O : Order)
	{
		FMan& M = Men[O.I];
		const bool bIs = M.Live.IsValid();
		const bool bMay = bActive && O.Far < Range * (bIs ? 1.25 : 1.) && N < Most + (bIs ? 2 : 0);
		if (bMay)
		{
			N += M.Out ? 0 : 1;
			// two at a time, so that nobody notices
			if (!bIs && New < 2 && Wake(M))
			{
				++New;
			}
		}
		else if (bIs)
		{
			Sleep(M);
		}
	}
}

bool UDHShipCrew::Wake(FMan& M)
{
	UDHForceSubsystem* Forces = UDHForceSubsystem::Get(this);
	FVector At;
	float Yaw;
	Where(M, At, Yaw);
	if (!Forces || !Base())
	{
		return false;
	}
	if (!Closed.IsNone() && !bIsStation)
	{
		const FDHShipRoom* R = FDHShipPlan::Get().Room(Closed);
		if (R && R->Box.IsInside(At + FVector(0, 0, 50)))
		{
			return false;
		}
	}
	FName Unit = M.Def.Unit;
	if (!FDHFactionBook::Get().Unit(Unit))
	{
		Unit = TEXT("Trooper");
	}
	ADHFighter* F = Forces->Spawn(Unit, ToWorld(At) + FVector(0, 0, 2), Yaw + BaseYaw(), M.Index);
	if (!F)
	{
		return false;
	}
	M.Live = F;
	M.Does = EDoes::Duty;
	M.Settle = 0.f;
	M.bIn = M.bSeat = false;
	M.Path.Reset();
	M.PathAge = 100.f;
	F->Combat->BodyTime = 100000.f;
	if (M.Out)
	{
		F->Subdue(nullptr, M.Out == 2, Clip(TEXT("Lain"), M.Index));
		F->Lay(ToWorld(At), Yaw + BaseYaw(), Clip(TEXT("Lain"), M.Index));
		return true;
	}
	UDHFighterBrain* B = F->Brain;
	B->bPosted = true;
	B->Post = ToWorld(At);
	B->PostYaw = Yaw + BaseYaw();
	B->Leash = 12000.f;
	B->Close = 25.f;
	B->Squad = 0;
	const int32 Index = M.Index;
	const TWeakObjectPtr<UDHShipCrew> Me(this);
	B->Guide = [Me, Index](const FVector& From, const FVector& To, FVector& Next) { return Me.IsValid() && Me->Guide(Index, From, To, Next); };
	if (UDHStealthSubsystem* S = UDHStealthSubsystem::Get(this))
	{
		UDHSensesComponent* C = S->Give(F, M.Def.Zone, Base());
		M.Senses = C;
		if (C)
		{
			C->Sharp = bRoused ? 1.25f : 1.f;
			C->Far = bIsStation ? 4200.f : 3000.f;
		}
	}
	UDHRestComponent* R = NewObject<UDHRestComponent>(F, TEXT("Duty"));
	R->RegisterComponent();
	M.Pose = R;
	if (!M.bWalks && M.Leader == INDEX_NONE)
	{
		// he has been at it for a while
		SitDown(M);
		M.Clock = FMath::FRand() * 20.f;
		M.Settle = 1.f;
		Show(M, 0.f);
	}
	return true;
}

void UDHShipCrew::Sleep(FMan& M)
{
	if (ADHFighter* F = M.Live.Get())
	{
		if (!M.Out && M.Does != EDoes::Duty)
		{
			// out of her sight he goes back to his work
			WayBack(M, ToLocal(F->GetActorLocation()) - FVector(0, 0, 87.));
		}
		F->Destroy();
	}
	M.Live = nullptr;
	M.Senses = nullptr;
	M.Pose = nullptr;
	M.Does = EDoes::Duty;
	M.Settle = 0.f;
	M.bIn = false;
}

/** To his chair, his bed or his work: from here on his body is not his own to move. */
void UDHShipCrew::SitDown(FMan& M)
{
	ADHFighter* F = M.Live.Get();
	const FName Duty = StopOf(M).Duty;
	const FDHShipPlace& P = PlaceOf(M);
	M.bIn = true;
	M.bSeat = IsSeat(Duty) && IsSeat(P.Duty);
	M.Clock = FMath::FRand() * 20.f;
	if (UDHRestComponent* R = M.Pose.Get())
	{
		FDHRestPose& Q = R->EditPose();
		Q = FDHRestPose();
		Q.Clip[0] = Clip(Duty, M.Index);
		Q.bLoop[0] = true;
		Q.Seated = M.bSeat ? 1.f : 0.f;
		Q.Lying = Duty == TEXT("Sleep") && M.bSeat ? 1.f : 0.f;
		if (const FPile* Pile = Duty == TEXT("Carry") && Q.Clip[0] ? PileOf(M) : nullptr)
		{
			// he begins on the side where the crate stands
			M.Clock = Pile->bRight ? Q.Clip[0]->GetPlayLength() * 0.5f : 0.f;
		}
	}
	if (!M.bSeat)
	{
		return;
	}
	F->Brain->bBusy = true;
	UCharacterMovementComponent* Mv = F->GetCharacterMovement();
	Mv->StopMovementImmediately();
	Mv->DisableMovement();
	M.StoodAt = ToLocal(F->GetActorLocation());
	M.StoodYaw = F->GetActorRotation().Yaw - BaseYaw();
	M.SeatYaw = P.Yaw;
	FVector Feet = P.At;
	if (Duty == TEXT("Sleep"))
	{
		// he lies with his feet the way the bed points and his head on his left hand, seen from its side
		M.SeatYaw = P.Yaw - 90.f;
		Feet -= FRotator(0, P.Yaw, 0).Vector() * DHShipCrewLocal::Pillow;
	}
	M.SeatAt = Feet + FRotator(0, M.SeatYaw, 0).Vector() * DHShipCrewLocal::SeatBack + FVector(0, 0, F->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	F->AttachToComponent(Base(), FAttachmentTransformRules::KeepWorldTransform);
	F->Arms->SetSeated(1.f);
}

/** True once he is on his feet. */
bool UDHShipCrew::GetUp(FMan& M, float Dt, bool bQuick)
{
	ADHFighter* F = M.Live.Get();
	if (!M.bIn || !F)
	{
		return true;
	}
	M.Settle = FMath::Max(M.Settle - Dt * (bQuick ? 2.8f : 1.1f), 0.f);
	Show(M, Dt);
	if (M.Settle > 0.f)
	{
		return false;
	}
	M.bIn = false;
	Drop(M);
	if (M.bSeat)
	{
		F->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
		F->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
		F->Arms->SetSeated(0.f);
	}
	F->Brain->bBusy = false;
	return true;
}

/** Moves the picture on: the clip, and his body between standing and sitting. */
void UDHShipCrew::Show(FMan& M, float Dt)
{
	ADHFighter* F = M.Live.Get();
	UDHRestComponent* R = M.Pose.Get();
	if (!F || !R)
	{
		return;
	}
	M.Clock += Dt;
	const float K = FMath::SmoothStep(0.f, 1.f, M.Settle);
	FDHRestPose& Q = R->EditPose();
	if (Q.Clip[0])
	{
		Q.Time[0] = FMath::Fmod(M.Clock, Q.Clip[0]->GetPlayLength());
	}
	Q.Weight = Q.Clip[0] ? M.Settle : 0.f;
	if (M.bSeat && M.bIn)
	{
		const float Yaw = M.StoodYaw + FRotator::NormalizeAxis(M.SeatYaw - M.StoodYaw) * K;
		F->SetActorRelativeLocation(FMath::Lerp(M.StoodAt, M.SeatAt, double(K)));
		F->SetActorRelativeRotation(FRotator(0, Yaw, 0));
	}
	Hold(M);
}

// ---------------------------------------------------------------------------------------------- what they have in their hands
FTransform UDHShipCrew::FPile::Rest() const
{
	const FRotator R(0, Yaw + (bRight ? 1.f : -1.f) * DHShipCrewLocal::CrateTurn, 0);
	return FTransform(R, At + R.Vector() * DHShipCrewLocal::CrateFar + FVector(0, 0, DHShipCrewLocal::CrateHigh));
}

void UDHShipCrew::Stack()
{
	UStaticMesh* Crate = DHShipCrewLocal::Thing(TEXT("hand_crate"));
	UStaticMesh* Below = DHShipCrewLocal::Thing(TEXT("hand_stack"));
	if (!Crate || !Below || !Base())
	{
		return;
	}
	const TArray<FDHShipPlace>& Places = Ground().Places;
	for (int32 I = 0; I < Places.Num(); ++I)
	{
		if (Places[I].Duty != TEXT("Carry"))
		{
			continue;
		}
		FPile& P = Piles.AddDefaulted_GetRef();
		P.Place = I;
		P.At = Places[I].At;
		P.Yaw = Places[I].Yaw;
		for (const float Side : {-1.f, 1.f})
		{
			const FRotator R(0, P.Yaw + Side * DHShipCrewLocal::CrateTurn, 0);
			UStaticMeshComponent* C = DHShipCrewLocal::Put(GetOwner(), Below, Base());
			C->SetRelativeLocationAndRotation(P.At + R.Vector() * DHShipCrewLocal::StackFar, R + FRotator(0, Side * 5.f, 0));
			Goods.Add(C);
		}
		UStaticMeshComponent* C = DHShipCrewLocal::Put(GetOwner(), Crate, Base());
		C->SetRelativeTransform(P.Rest());
		Goods.Add(C);
		P.Crate = C;
	}
}

/** The crate goes where his hands go, and the list lies on his arm. */
void UDHShipCrew::Hold(FMan& M)
{
	ADHFighter* F = M.Live.Get();
	const FDHRestPose& Q = M.Pose->EditPose();
	const FName Duty = StopOf(M).Duty;
	if (!M.bIn || M.Out || !Q.Clip[0])
	{
		return;
	}
	USkeletalMeshComponent* Body = F->GetMesh();
	if (Duty == TEXT("Carry") && M.Settle > 0.97f)
	{
		FPile* P = PileOf(M);
		if (UStaticMeshComponent* C = P ? P->Crate.Get() : nullptr)
		{
			const float Half = Q.Time[0] / Q.Clip[0]->GetPlayLength() * 2.f, U = FMath::Frac(Half);
			P->bRight = (Half < 1.f) == (U > (DHShipCrewLocal::HeldFrom + DHShipCrewLocal::HeldTo) * 0.5f);
			if (U >= DHShipCrewLocal::HeldFrom && U <= DHShipCrewLocal::HeldTo)
			{
				const FVector L = (Body->GetSocketLocation(TEXT("hand_l")) + Body->GetSocketLocation(TEXT("middle_01_l"))) * 0.5;
				const FVector R = (Body->GetSocketLocation(TEXT("hand_r")) + Body->GetSocketLocation(TEXT("middle_01_r"))) * 0.5;
				P->bHeld = true;
				// he need not stand to the centimetre where he should: taking it and putting it down make up for that
				const float K = FMath::SmoothStep(0.f, 0.05f, FMath::Min(U - DHShipCrewLocal::HeldFrom, DHShipCrewLocal::HeldTo - U));
				FTransform At = P->Rest() * Base()->GetComponentTransform();
				At.BlendWith(FTransform(FRotator(0, (R - L).Rotation().Yaw - 90., 0), (L + R) * 0.5), K);
				C->SetWorldTransform(At);
			}
		}
	}
	if (Duty != TEXT("Tally"))
	{
		Drop(M);
	}
	else if (!M.Board.IsValid() && M.Settle > (bBoardKnown ? 0.25f : 0.97f))
	{
		if (UStaticMesh* Mesh = DHShipCrewLocal::Thing(TEXT("hand_board")))
		{
			if (!bBoardKnown)
			{
				const FVector Hand = Body->GetSocketLocation(TEXT("hand_l")), X = (Hand - Body->GetSocketLocation(TEXT("lowerarm_l"))).GetSafeNormal();
				const FVector Up = FVector::UpVector + (Body->GetSocketLocation(TEXT("head")) - Hand).GetSafeNormal() * 0.6;
				const FQuat Lies = FRotationMatrix::MakeFromXZ(X, Up).ToQuat();
				BoardAt = FTransform(Lies, Hand + X * 7. + Lies.GetUpVector() * 4.5).GetRelativeTransform(Body->GetSocketTransform(TEXT("hand_l")));
				BoardAt.SetScale3D(FVector::OneVector);
				bBoardKnown = true;
			}
			UStaticMeshComponent* C = DHShipCrewLocal::Put(F, Mesh, Body, TEXT("hand_l"));
			C->SetRelativeTransform(BoardAt);
			M.Board = C;
		}
	}
}

void UDHShipCrew::Drop(FMan& M)
{
	if (UStaticMeshComponent* C = M.Board.Get())
	{
		C->DestroyComponent();
	}
	M.Board = nullptr;
}

/** One without a weapon runs for somebody who has one, and only when he has got there does anybody hear of it. */
void UDHShipCrew::Run(FMan& M, float Dt)
{
	ADHFighter* F = M.Live.Get();
	UDHSensesComponent* S = M.Senses.Get();
	F->bAIEnabled = false;
	M.Ran += Dt;
	const FVector At = F->GetActorLocation();
	if (F->Brain->Aside(FDHState::OnFoot(this), Dt))
	{
		return;
	}
	if (M.Ran >= 1000.f)
	{
		// he has told it: what follows is for those who have weapons, and he keeps out of their way
		F->Brain->Cower(FDHState::OnFoot(this), S->GetKnown() + FVector(0, 0, 25), Dt);
		return;
	}
	const ADHFighter* Help = nullptr;
	double Best = FMath::Square(7000.);
	for (const FMan& O : Men)
	{
		const ADHFighter* H = O.Out ? nullptr : O.Live.Get();
		if (H && O.Index != M.Index && H->Arms->Carried.Num() > 0)
		{
			const double D = FVector::DistSquared(H->GetActorLocation(), At) + FMath::Square((H->GetActorLocation().Z - At.Z) * 4.);
			if (D < Best)
			{
				Best = D;
				Help = H;
			}
		}
	}
	const bool bThere = Help && Best < FMath::Square(380.);
	if (M.Ran < 1000.f && (bThere || M.Ran > 9.f))
	{
		if (UDHStealthSubsystem* All = UDHStealthSubsystem::Get(this))
		{
			All->Raise(M.Def.Zone, EDHAlarm::Searching, S->GetKnown());
		}
		M.Ran = 1000.f;
	}
	FVector Next = At;
	const bool bGoes = M.Ran < 1000.f && Help && Guide(M.Index, At, Help->GetActorLocation() - FVector(0, 0, 87), Next);
	const FVector Dir = bGoes ? (Next - At).GetSafeNormal2D() : FVector::ZeroVector;
	F->GetCharacterMovement()->MaxWalkSpeed = 440.f;
	F->Fight->SetIntent(Dir, true);
	if (!Dir.IsNearlyZero() && F->Combat->CanMove())
	{
		F->AddMovementInput(Dir);
	}
}

void UDHShipCrew::Gone(FMan& M)
{
	ADHFighter* F = M.Live.Get();
	M.OutAt = ToLocal(F->GetMesh()->GetBoneLocation(TEXT("pelvis")));
	if (FHitResult H; GetWorld()->LineTraceSingleByObjectType(H, ToWorld(M.OutAt) + FVector(0, 0, 40), ToWorld(M.OutAt) - FVector(0, 0, 250), FCollisionObjectQueryParams(ECC_WorldStatic)))
	{
		M.OutAt = ToLocal(H.ImpactPoint);
	}
	M.OutYaw = F->GetActorRotation().Yaw - BaseYaw();
	if (M.Out)
	{
		return;
	}
	Drop(M);
	M.Out = F->IsSubdued() && !F->IsKilled() ? 1 : 2;
	if (UDHRestComponent* R = M.Pose.Get())
	{
		R->EditPose() = FDHRestPose();
	}
	if (M.bIn && M.bSeat)
	{
		F->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
		F->Arms->SetSeated(0.f);
	}
	M.bIn = false;
	for (FMan& O : Men)
	{
		if (O.Leader == M.Index && !O.Out)
		{
			Lead(O);
			if (ADHFighter* L = O.Live.Get())
			{
				L->Brain->Leader = nullptr;
			}
		}
	}
	OnOut.Broadcast(M.Def.Zone);
}

/** Who writes, eats or turns a wheel has his eyes on that: so much is left for whatever goes on around him. */
float UDHShipCrew::Mind(const FMan& M) const
{
	if (M.bWalks || Men.IsValidIndex(M.Leader))
	{
		return 1.f;
	}
	static const TMap<FName, float> Busy = {{TEXT("Sleep"), 0.1f}, {TEXT("Write"), 0.45f}, {TEXT("Eat"), 0.55f}, {TEXT("Sit"), 0.6f}, {TEXT("Work"), 0.55f}, {TEXT("Crank"), 0.55f},
		{TEXT("Tally"), 0.55f}, {TEXT("Carry"), 0.55f}, {TEXT("Drill"), 0.5f}, {TEXT("Spar"), 0.5f}, {TEXT("Talk"), 0.75f}};
	const float* B = Busy.Find(StopOf(M).Duty);
	return B ? *B : 1.f;
}

void UDHShipCrew::Drive(FMan& M, float Dt)
{
	ADHFighter* F = M.Live.Get();
	if (!F)
	{
		return;
	}
	M.PathAge += Dt;
	if (F->IsSubdued() || !F->Vitals->IsAlive())
	{
		// he may be carried off: where he lies is looked at again and again
		M.Clock -= Dt;
		if (!M.Out || M.Clock < 0.f)
		{
			M.Clock = 1.f;
			Gone(M);
		}
		return;
	}
	if (M.Out)
	{
		// somebody has woken him
		M.Out = 0;
		M.Does = EDoes::Disturbed;
	}
	UDHFighterBrain* B = F->Brain;
	const UDHSensesComponent* S = M.Senses.Get();
	const EDHAlarm Mood = S ? S->GetMood() : EDHAlarm::Unaware;
	const bool bDisturbed = Mood != EDHAlarm::Unaware || B->IsAlert();
	const FVector At = ToLocal(F->GetActorLocation()) - FVector(0, 0, 87.);
	if (bDisturbed)
	{
		if (!GetUp(M, Dt, Mood >= EDHAlarm::Searching))
		{
			return;
		}
		if (UDHSensesComponent* C = M.Senses.Get())
		{
			C->Sharp = FMath::Max(C->Sharp, bRoused ? 1.25f : 1.f);		// now he looks
		}
		if (M.Does == EDoes::Duty)
		{
			M.Does = EDoes::Disturbed;
			M.Ran = 0.f;
			B->Leader = nullptr;
		}
		if (F->Arms->Carried.IsEmpty() && Mood == EDHAlarm::Alerted)
		{
			M.Does = EDoes::Runs;
		}
		else if (F->Arms->Carried.IsEmpty() && M.Does != EDoes::Runs && Mood >= EDHAlarm::Searching)
		{
			// the others know it already, and looking for her is not his work
			if (const UDHStealthSubsystem* All = UDHStealthSubsystem::Get(this); All && All->AlarmOf(M.Def.Zone) >= EDHAlarm::Alerted)
			{
				M.Does = EDoes::Runs;
				M.Ran = 1000.f;
			}
		}
		if (M.Does == EDoes::Runs)
		{
			Run(M, Dt);
		}
		return;
	}
	if (M.Does != EDoes::Duty)
	{
		M.Does = EDoes::Duty;
		F->bAIEnabled = true;
		if (M.Leader == INDEX_NONE)
		{
			WayBack(M, At);
		}
	}

	if (UDHSensesComponent* C = M.Senses.Get())
	{
		C->Sharp = bRoused ? 1.25f * FMath::Max(Mind(M), 0.8f) : Mind(M);
	}

	// ---- beside somebody
	if (Men.IsValidIndex(M.Leader))
	{
		ADHFighter* L = Men[M.Leader].Live.Get();
		if (L && !Men[M.Leader].Out)
		{
			B->Leader = L;
			B->Station = M.Def.Side;
			B->Post = F->GetActorLocation();
		}
		else
		{
			B->Leader = nullptr;
			FVector To;
			float Yaw;
			Where(M, To, Yaw);
			B->Post = ToWorld(To);
			B->PostYaw = Yaw + BaseYaw();
		}
		return;
	}

	// ---- on his way
	if (M.bWalks)
	{
		if (!GetUp(M, Dt, false))
		{
			return;
		}
		// as far along it as he has really come
		double Best = 1e18, Here = M.Walked, Sum = 0.;
		for (int32 I = 0; I + 1 < M.Way.Num(); ++I)
		{
			const double L = FVector::Dist(M.Way[I], M.Way[I + 1]);
			if (Sum + L > M.Walked - 60. && Sum < M.Walked + 600.)
			{
				const FVector P = FMath::ClosestPointOnSegment(At, M.Way[I], M.Way[I + 1]);
				const double D = FVector::DistSquared2D(P, At) + FMath::Square((P.Z - At.Z) * 2.);
				if (D < Best)
				{
					Best = D;
					Here = Sum + FVector::Dist(M.Way[I], P);
				}
			}
			Sum += L;
		}
		M.Walked = FMath::Max(M.Walked, Here);
		FVector Dir = FVector::ForwardVector;
		const FVector Ahead = Along(M.Way, M.Walked + 330., &Dir);
		B->Post = ToWorld(Ahead);
		const bool bEnd = M.Walked + 330. >= M.Long;
		B->PostYaw = (bEnd ? PlaceOf(M).Yaw : float(Dir.Rotation().Yaw)) + BaseYaw();
		if (bEnd && FVector::DistSquared2D(At, M.Way.Last()) < FMath::Square(45.))
		{
			Arrive(M);
			return;
		}
		// ---- somebody or something stands in his way
		M.Stuck = M.Walked > M.LastWalked + 25. ? 0.f : M.Stuck + Dt;
		if (M.Stuck <= 0.f)
		{
			M.LastWalked = M.Walked;
		}
		else if (M.Stuck > 7.f)
		{
			const FVector To = Along(M.Way, FMath::Min(M.Walked + 260., M.Long));
			if (!Seen(F->GetActorLocation(), 6000.f) && !Seen(ToWorld(To) + FVector(0, 0, 90), 6000.f))
			{
				F->SetActorLocation(ToWorld(To) + FVector(0, 0, 90), false, nullptr, ETeleportType::TeleportPhysics);
				M.Walked += 260.;
			}
			else
			{
				WayBack(M, At);
			}
			M.Stuck = 0.f;
			M.LastWalked = M.Walked;
		}
		return;
	}

	// ---- at his place
	const FDHShipPlace& P = PlaceOf(M);
	if (UDHSensesComponent* C = M.Senses.Get())
	{
		C->Post.At = P.At;
		C->Post.Yaw = P.Yaw;
	}
	if (M.bIn)
	{
		M.Settle = FMath::Min(M.Settle + Dt * (M.bSeat ? 0.95f : 2.f), 1.f);
		Show(M, Dt);
	}
	else
	{
		B->Post = ToWorld(Stand(P));
		B->PostYaw = P.Yaw + BaseYaw();
		M.Clock += Dt;
		const float Turned = FMath::Abs(FRotator::NormalizeAxis(F->GetActorRotation().Yaw - B->PostYaw));
		if (F->GetVelocity().SizeSquared2D() < 100. && (Turned < 12.f || IsSeat(P.Duty) || M.Clock > 5.f))
		{
			SitDown(M);
		}
	}
	M.Left -= Dt;
	if (M.Left <= 0.f)
	{
		Leave(M);
	}
}

/** What somebody doing this looks like. Where nothing has been drawn for it he stands as he likes. */
UAnimSequence* UDHShipCrew::Clip(FName Duty, int32 Man)
{
	if (const TObjectPtr<UAnimSequence>* Known = Clips.Find(FName(Duty, Man % 4 + 1)))
	{
		return *Known;
	}
	static const TMap<FName, TArray<const TCHAR*>> Names = {
		{TEXT("Guard"), {TEXT("Duty_Guard_A"), TEXT("Duty_Guard_B"), TEXT("Rest_Stand_B")}},
		{TEXT("Work"), {TEXT("Duty_Work_A"), TEXT("Duty_Work_B")}},
		{TEXT("Steer"), {TEXT("Duty_Steer")}},
		{TEXT("Tally"), {TEXT("Duty_Tally")}},
		{TEXT("Write"), {TEXT("Duty_Write"), TEXT("Rest_Sit_B")}},
		{TEXT("Eat"), {TEXT("Duty_Eat"), TEXT("Rest_Sit_B")}},
		{TEXT("Order"), {TEXT("Duty_Order"), TEXT("Rest_Stand_A")}},
		{TEXT("Talk"), {TEXT("Duty_Talk_A"), TEXT("Duty_Talk_B"), TEXT("Rest_Stand_A")}},
		{TEXT("Crank"), {TEXT("Duty_Crank")}},
		{TEXT("Carry"), {TEXT("Duty_Carry")}},
		{TEXT("Drill"), {TEXT("Duty_Drill")}},
		{TEXT("Spar"), {TEXT("Duty_Spar")}},
		{TEXT("Sit"), {TEXT("Rest_Sit_A"), TEXT("Rest_Sit_C"), TEXT("Rest_Sit_D"), TEXT("Rest_Sit_B")}},
		{TEXT("Sleep"), {TEXT("Rest_Sit_LieL")}},
		{TEXT("Lain"), {TEXT("Sneak_Lain")}}};
	TArray<UAnimSequence*> Found;
	if (const TArray<const TCHAR*>* All = Names.Find(Duty))
	{
		for (const TCHAR* N : *All)
		{
			const FString Path = FString::Printf(TEXT("/Game/DragonsHeaven/Characters/Avocet/Animations/A_Avocet_%s"), N);
			if (FPackageName::DoesPackageExist(Path))
			{
				if (UAnimSequence* A = LoadObject<UAnimSequence>(nullptr, *FString::Printf(TEXT("%s.A_Avocet_%s"), *Path, N)))
				{
					Found.Add(A);
				}
			}
		}
	}
	// what has a clip of its own does not fall back on those for resting
	UAnimSequence* Mine = Found.Num() ? Found[(Man % 4) % Found.Num()] : nullptr;
	if (Mine && Duty != TEXT("Sit") && Duty != TEXT("Sleep") && Mine->GetName().Contains(TEXT("Rest_")) && Found.Num() > 1 && Found[0]->GetName().Contains(TEXT("Duty_")))
	{
		Mine = Found[0];
	}
	Clips.Add(FName(Duty, Man % 4 + 1), Mine);
	return Mine;
}

// ---------------------------------------------------------------------------------------------- every frame
void UDHShipCrew::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	const UDHStorySubsystem* Story = UDHStorySubsystem::Get(this);
	if (Men.IsEmpty() || !Base() || (Story && Story->IsRestoring()))
	{
		return;
	}
	SinceNumbers += DeltaTime;
	if (SinceNumbers > 0.2f)
	{
		for (FMan& M : Men)
		{
			if (!M.Live.IsValid())
			{
				M.Live = nullptr;
				Advance(M, SinceNumbers);
			}
		}
		SinceNumbers = 0.f;
	}
	SinceChoice += DeltaTime;
	if (SinceChoice > 0.25f)
	{
		SinceChoice = 0.f;
		Choose();
	}
	for (FPile& P : Piles)
	{
		P.bHeld = false;
	}
	for (int32 I = 0; I < Men.Num(); ++I)
	{
		Drive(Men[I], DeltaTime);
	}
	for (const FPile& P : Piles)
	{
		// out of his hands it stands on the nearer stack
		UStaticMeshComponent* C = P.bHeld ? nullptr : P.Crate.Get();
		const FTransform To = P.Rest();
		if (C && !C->GetRelativeTransform().Equals(To, 0.05))
		{
			FTransform Now = C->GetRelativeTransform();
			Now.BlendWith(To, FMath::Min(DeltaTime * 12.f, 1.f));
			C->SetRelativeTransform(Now);
		}
	}
	Chat(DeltaTime);
}

/** Two who stand together and are left in peace talk; she hears it when she is near enough. */
void UDHShipCrew::Chat(float Dt)
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Her = PC ? PC->GetPawn() : nullptr;
	const auto Calm = [&](int32 I)
	{
		const FMan* M = Men.IsValidIndex(I) ? &Men[I] : nullptr;
		return M && !M->Out && M->Live.IsValid() && M->Does == EDoes::Duty && !M->bWalks;
	};
	if (Line != INDEX_NONE)
	{
		LineLeft -= Dt;
		const FMan* A = Men.IsValidIndex(Talkers[0]) ? &Men[Talkers[0]] : nullptr;
		if (!Calm(Talkers[0]) || !Calm(Talkers[1]) || !Her || FVector::DistSquared(A->Live->GetActorLocation(), Her->GetActorLocation()) > FMath::Square(1500.))
		{
			Line = INDEX_NONE;
			Quiet = 12.f;
		}
		else if (LineLeft <= 0.f)
		{
			Line = Line + 1 < Lines.Num() ? Line + 1 : INDEX_NONE;
			LineLeft = Line == INDEX_NONE ? 0.f : 1.6f + Lines[Line].ToString().Len() * 0.055f;
			Quiet = Line == INDEX_NONE ? 22.f : Quiet;
		}
		return;
	}
	Quiet -= Dt;
	if (Quiet > 0.f || !Her)
	{
		return;
	}
	Quiet = 1.5f;
	for (const FMan& M : Men)
	{
		const FName Duty = M.bWalks ? NAME_None : StopOf(M).Duty;
		if (!Calm(M.Index) || (Duty != TEXT("Talk") && Duty != TEXT("Eat") && Duty != TEXT("Guard") && Duty != TEXT("Sit")) || FVector::DistSquared(M.Live->GetActorLocation(), Her->GetActorLocation()) > FMath::Square(1100.))
		{
			continue;
		}
		const FMan* With = Men.FindByPredicate([&](const FMan& O) { return O.Index != M.Index && Calm(O.Index) && StopOf(O).Duty != TEXT("Sleep") && FVector::DistSquared(O.Live->GetActorLocation(), M.Live->GetActorLocation()) < FMath::Square(420.); });
		if (!With)
		{
			continue;
		}
		static const TMap<FName, FName> Of = {{TEXT("Hold"), TEXT("Hold")}, {TEXT("Engines"), TEXT("Hold")}, {TEXT("Service"), TEXT("Mess")}, {TEXT("Crew"), TEXT("Mess")}, {TEXT("Works"), TEXT("Works")}, {TEXT("Research"), TEXT("Works")}, {TEXT("Officers"), TEXT("Officers")}, {TEXT("Command"), TEXT("Officers")}, {TEXT("Roof"), TEXT("Guard")}};
		const FName* Zone = Of.Find(M.Def.Zone);
		const TMap<FName, TArray<TArray<FText>>>& All = FDHShipPlan::Get().Chat;
		const TArray<TArray<FText>>* Mine = All.Find(Duty == TEXT("Guard") ? FName(TEXT("Guard")) : bIsStation ? FName(TEXT("Station")) : Zone ? *Zone : FName(TEXT("Guard")));
		for (int32 I = 0; Mine && I < Mine->Num(); ++I)
		{
			const uint32 Key = GetTypeHash((*Mine)[I][0].ToString());
			if (!Said.Contains(Key))
			{
				Said.Add(Key);
				Lines = (*Mine)[I];
				Line = 0;
				LineLeft = 1.6f + Lines[0].ToString().Len() * 0.055f;
				Talkers[0] = M.Index;
				Talkers[1] = With->Index;
				return;
			}
		}
	}
}

void UDHShipCrew::OnHud(AHUD* Hud, UCanvas* Canvas)
{
	using namespace DHCombatDraw;
	if (Line == INDEX_NONE || !Lines.IsValidIndex(Line) || !Hud || !Canvas || Hud->GetWorld() != GetWorld() || UDHTitleSubsystem::Covers(GetWorld()))
	{
		return;
	}
	const FMan& M = Men[Talkers[Line % 2]];
	const ADHFighter* F = M.Live.Get();
	const APawn* Her = Hud->GetOwningPawn();
	if (!F || !Her)
	{
		return;
	}
	// low on the screen, fainter the further off they are
	const float K = FMath::Max(Canvas->SizeY / 900.f, 0.5f);
	const float A = FMath::Clamp(1.5f - float(FVector::Dist(F->GetActorLocation(), Her->GetActorLocation())) / 1500.f, 0.25f, 1.f) * FMath::Clamp(LineLeft * 4.f, 0.f, 1.f);
	const FSlateFontInfo Who = Type("Bold", 10 * K), What = Type("Regular", 14 * K);
	const float Wide = FMath::Max(Measure(Lines[Line], What).X, Measure(F->DisplayName, Who).X) + 36.f * K;
	const FVector2D At((Canvas->SizeX - Wide) * 0.5f, Canvas->SizeY - 176.f * K);
	Box(Canvas, At, FVector2D(Wide, 44.f * K), Ink(0.5f * A));
	DHCombatDraw::Write(Canvas, FVector2D(Canvas->SizeX * 0.5f, At.Y + 4.f * K), F->DisplayName, Who, Hex(TEXT("C9A66B"), A), 0.5f);
	DHCombatDraw::Write(Canvas, FVector2D(Canvas->SizeX * 0.5f, At.Y + 18.f * K), Lines[Line], What, Paper(A), 0.5f);
}

FString UDHShipCrew::Report() const
{
	int32 Walk = 0, In = 0, Off = 0, Run_ = 0, Stuck = 0;
	for (const FMan& M : Men)
	{
		if (M.Live.IsValid() && !M.Out)
		{
			Walk += M.Does == EDoes::Duty && M.bWalks ? 1 : 0;
			In += M.bIn ? 1 : 0;
			Off += M.Does == EDoes::Disturbed ? 1 : 0;
			Run_ += M.Does == EDoes::Runs ? 1 : 0;
			Stuck += M.Stuck > 3.f ? 1 : 0;
		}
	}
	return FString::Printf(TEXT("%s: %d people, %d in the world (%d walk, %d at their place, %d disturbed, %d run for help, %d stuck), %d out%s"), bIsStation ? TEXT("station") : TEXT("ship"), Men.Num(), CountLive(), Walk, In, Off, Run_, Stuck, CountOut(), bRoused ? TEXT(", roused") : TEXT(""));
}

// ---------------------------------------------------------------------------------------------- to look at it without the mission
/** dh.Aboard station | ship | all | away | report : builds what the plan says, with its people. */
static FAutoConsoleCommandWithWorldAndArgs GDHShipShow(TEXT("dh.Aboard"), TEXT("station, ship, all, away or report"), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
{
	const FString What = Args.Num() ? Args[0].ToLower() : TEXT("report");
	const auto Put = [](AActor* On, bool bStation)
	{
		if (!On)
		{
			return;
		}
		UDHShipFrame* Frame = On->FindComponentByClass<UDHShipFrame>();
		if (!Frame)
		{
			Frame = NewObject<UDHShipFrame>(On);
			Frame->RegisterComponent();
		}
		Frame->Build(bStation);
		UDHShipCrew* Crew = On->FindComponentByClass<UDHShipCrew>();
		if (!Crew)
		{
			Crew = NewObject<UDHShipCrew>(On);
			Crew->RegisterComponent();
			Crew->Muster(bStation);
		}
	};
	if (What == TEXT("station") || What == TEXT("all"))
	{
		Put(ADHStation::Get(World, true), true);
	}
	if (What == TEXT("ship") || What == TEXT("all"))
	{
		Put(ADHAirship::Summon(World), false);
	}
	if (What == TEXT("away"))
	{
		if (ADHStation* S = ADHStation::Get(World)) { S->Destroy(); }
		if (ADHAirship* S = ADHAirship::Get(World)) { S->Destroy(); }
	}
	for (const AActor* A : {static_cast<AActor*>(ADHStation::Get(World)), static_cast<AActor*>(ADHAirship::Get(World))})
	{
		if (A)
		{
			const UDHShipFrame* F = A->FindComponentByClass<UDHShipFrame>();
			const UDHShipCrew* C = A->FindComponentByClass<UDHShipCrew>();
			UE_LOG(LogDHShipCrew, Display, TEXT("%s; %s"), F ? *F->Report() : TEXT("no frame"), C ? *C->Report() : TEXT("no crew"));
		}
	}
}));
