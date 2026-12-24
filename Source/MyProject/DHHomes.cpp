#include "DHHomes.h"

#include "CollisionQueryParams.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DHAvocet.h"
#include "DHFurnishings.h"
#include "DHHomeKeep.h"
#include "DHInteract.h"
#include "DHKeys.h"
#include "DHProgress.h"
#include "DHState.h"
#include "DHWatchSubsystem.h"
#include "Engine/AssetManager.h"
#include "Engine/CollisionProfile.h"
#include "Engine/OverlapResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StreamableManager.h"
#include "Engine/World.h"
#include "TimerManager.h"

#define LOCTEXT_NAMESPACE "DHHomes"

DEFINE_LOG_CATEGORY_STATIC(LogDHHomes, Log, All);

namespace DHHomesLocal
{
	/** Furniture stands while she is so near, and goes when she is so far, cm. */
	constexpr double ComeWithin = 4500.0, GoneBeyond = 6500.0;
	constexpr float Swing = 104.f, SwingTime = 0.55f;

	/** What a piece covers, seen from above, in the frame of the home, and from which height to which. */
	struct FFoot
	{
		FVector2D C, X, Y, Half;
		double Low = 0.0, High = 0.0;

		FFoot() = default;
		FFoot(const FVector2D& InC, const FVector2D& InHalf, float Yaw, double InLow, double InHigh) : C(InC), Half(InHalf), Low(InLow), High(InHigh)
		{
			const double A = FMath::DegreesToRadians(double(Yaw));
			X = FVector2D(FMath::Cos(A), FMath::Sin(A));
			Y = FVector2D(-X.Y, X.X);
		}
		bool Has(const FVector2D& P, double More = 0.0) const { return FMath::Abs((P - C) | X) <= Half.X + More && FMath::Abs((P - C) | Y) <= Half.Y + More; }
		bool Meets(const FFoot& O, double Slack) const
		{
			if (FMath::Min(High, O.High) - FMath::Max(Low, O.Low) <= Slack)
			{
				return false;
			}
			const FVector2D D = O.C - C;
			for (const FVector2D& Axis : {X, Y, O.X, O.Y})
			{
				const double A = Half.X * FMath::Abs(X | Axis) + Half.Y * FMath::Abs(Y | Axis), B = O.Half.X * FMath::Abs(O.X | Axis) + O.Half.Y * FMath::Abs(O.Y | Axis);
				if (FMath::Abs(D | Axis) >= A + B - Slack)
				{
					return false;
				}
			}
			return true;
		}
	};

	/** Leaves may brush against things: of a plant only the pot counts. */
	static double Hard(const FDHFurnitureDef& D) { return D.Category == EDHFurnishKind::Plants && D.Surface == EDHSurface::Floor && D.Size.X > 100.0 ? 0.42 : 1.0; }

	static FFoot FootOf(const FDHFurnitureDef& D, const FVector& At, float Yaw)
	{
		const FVector M = FRotator(0, Yaw, 0).RotateVector(D.Middle);
		return FFoot(FVector2D(At + M), FVector2D(D.Size) * 0.5 * Hard(D), Yaw, At.Z + M.Z - D.Size.Z * 0.5, At.Z + M.Z + D.Size.Z * 0.5);
	}

	/** The floor before a piece that has to stay free. */
	static FFoot FrontOf(const FDHFurnitureDef& D, const FVector& At, float Yaw)
	{
		const FVector M = FRotator(0, Yaw, 0).RotateVector(FVector(D.Middle.X, D.Middle.Y - D.Size.Y * 0.5 - D.Front * 0.5, 0.0));
		return FFoot(FVector2D(At + M), FVector2D(FMath::Max(D.Size.X * 0.5 - 4.0, 10.0), D.Front * 0.5), Yaw, At.Z + 12.0, At.Z + 150.0);
	}

	/** Somebody has to get to it, so nothing heavy may be put before it. A chair may: it is drawn back. */
	static bool Blocks(const FDHFurnitureDef& D) { return D.Surface == EDHSurface::Floor && D.Category != EDHFurnishKind::Seating; }

	static FCollisionQueryParams Params(const FDHHomeNow& H, const AActor* Her)
	{
		FCollisionQueryParams Q(SCENE_QUERY_STAT(DHHomes), false, Her);
		for (const ADHFurniture* P : H.Pieces)
		{
			Q.AddIgnoredActor(P);
		}
		Q.AddIgnoredActor(H.Leaf);
		return Q;
	}
}

UDHHomesSubsystem* UDHHomesSubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHHomesSubsystem>() : nullptr;
}

ADHAvocet* UDHHomesSubsystem::Her() const { return FDHState::OnFoot(this); }

// ---------------------------------------------------------------------------------------------- beginning and end
void UDHHomesSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	for (const FDHHomeDef& D : FDHHomeList::Get().Homes)
	{
		const FDHHomeShell* Shell = FDHHomeList::Shell(D.Shell);
		if (!Shell)
		{
			continue;
		}
		FDHHomeNow& H = Homes.AddDefaulted_GetRef();
		H.Id = D.Id;
		H.Def = &D;
		H.Shell = Shell;
		H.Frame = D.Frame();
		UStaticMesh* Mesh = Cast<UStaticMesh>(Shell->Leaf.TryLoad());
		if (!Mesh)
		{
			UE_LOG(LogDHHomes, Error, TEXT("%s has no door: %s"), *D.Id.ToString(), *Shell->Leaf.ToString());
			continue;
		}
		FActorSpawnParameters Spawn;
		Spawn.ObjectFlags |= RF_Transient;
		Spawn.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		H.Leaf = InWorld.SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(), FTransform(Shell->Door) * H.Frame, Spawn);
		UStaticMeshComponent* Body = H.Leaf->GetStaticMeshComponent();
		Body->SetMobility(EComponentMobility::Movable);
		Body->SetStaticMesh(Mesh);
		Body->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
		Body->SetCanEverAffectNavigation(false);
		Body->SetCullDistance(20000.f);
		Body->SetRenderCustomDepth(true);
		Body->SetCustomDepthStencilValue(2);
	}
	Owners();
	if (UDHHomeKeep* Keep = UDHHomeKeep::Get(this))
	{
		ResetHandle = Keep->OnReset.AddUObject(this, &UDHHomesSubsystem::Refill);
	}
	if (UDHFurnishings* Store = UDHFurnishings::Get(this))
	{
		OwnHandle = Store->OnChanged.AddUObject(this, &UDHHomesSubsystem::Owners);
	}
	if (UDHInteractSubsystem* Keys = UDHInteractSubsystem::Get(this))
	{
		Keys->Ask(this, [this](const ADHAvocet&, const FVector& Feet, TArray<FDHUse>& Out)
		{
			for (const FDHHomeNow& H : Homes)
			{
				const FVector Step = H.DoorStep();
				if (!H.Leaf || FVector::DistSquared2D(Step, Feet) > FMath::Square(300.0))
				{
					continue;
				}
				FDHUse U;
				U.At = Step;
				U.Reach = 175.f;
				U.Height = 160.f;
				U.Facing = 0.25f;
				U.What = H.bOpen ? LOCTEXT("Shut", "Close the door") : Now == H.Id ? LOCTEXT("Out", "Open the door") : H.bHers ? LOCTEXT("In", "Open your front door") : LOCTEXT("See", "Open the door and look round");
				U.About = H.bHers ? H.Def->Name : FText::Format(LOCTEXT("Sale", "{0}, for sale"), H.Def->Name);
				U.Do = [this, Id = H.Id, bTo = !H.bOpen] { return SwingDoor(Id, bTo); };
				Out.Add(U);
			}
		});
	}
	InWorld.GetTimerManager().SetTimer(Timer, this, &UDHHomesSubsystem::Look, 0.2f, true);
}

void UDHHomesSubsystem::Deinitialize()
{
	if (UWorld* W = GetWorld())
	{
		W->GetTimerManager().ClearTimer(Timer);
	}
	if (UDHHomeKeep* Keep = UDHHomeKeep::Get(this))
	{
		Keep->OnReset.Remove(ResetHandle);
	}
	if (UDHFurnishings* Store = UDHFurnishings::Get(this))
	{
		Store->OnChanged.Remove(OwnHandle);
	}
	if (UDHInteractSubsystem* Keys = UDHInteractSubsystem::Get(this))
	{
		Keys->Forget(this);
	}
	Homes.Reset();
	Super::Deinitialize();
}

void UDHHomesSubsystem::Owners()
{
	const UDHFurnishings* Store = UDHFurnishings::Get(this);
	for (FDHHomeNow& H : Homes)
	{
		const bool bHers = Store ? Store->OwnsHome(H.Id) : H.Def->bStart;
		if (bHers != H.bHers)
		{
			H.bHers = bHers;
			for (ADHFurniture* P : H.Pieces)
			{
				Serve(H, P);
			}
		}
	}
}

/** In a home that is not hers she may sit down, but the beds, the desks and what is in the cupboards belong to somebody else. */
void UDHHomesSubsystem::Serve(const FDHHomeNow& H, ADHFurniture* Piece) const
{
	UDHInteractSubsystem* Keys = UDHInteractSubsystem::Get(this);
	if (!Keys || !Piece)
	{
		return;
	}
	Keys->Forget(Piece);
	if (H.bHers)
	{
		Keys->AddPiece(Piece);
		return;
	}
	const TArray<FDHSeatDef> Seats = Piece->Row().Seats.FilterByPredicate([](const FDHSeatDef& S) { return S.Kind != EDHSeatKind::Lie; });
	Keys->AddPiece(Piece, Seats, EDHFurnitureUse::None);
}

// ---------------------------------------------------------------------------------------------- coming and going
void UDHHomesSubsystem::Look()
{
	using namespace DHHomesLocal;
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	if (!Pawn)
	{
		return;
	}
	const FVector At = Pawn->GetActorLocation();
	const ADHAvocet* A = Her();
	FName In;
	for (FDHHomeNow& H : Homes)
	{
		const double Far = FVector::Dist2D(H.Frame.GetLocation(), At);
		if (!H.bNear && Far < ComeWithin)
		{
			Fill(H);
		}
		else if (H.bNear && Far > GoneBeyond)
		{
			Empty(H);
		}
		if (H.Load.IsValid() && H.Load->HasLoadCompleted() && H.Waiting.Num())
		{
			bBusy = true;
		}
		if (A && Far < 2500.0)
		{
			const FVector P = H.Frame.InverseTransformPosition(At - FVector(0, 0, A->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()));
			const FDHRoomDef* R = RoomAt(*H.Shell, FVector2D(P), Now == H.Id ? 90.f : 0.f);
			if (R && P.Z > R->Floor - 60.f && P.Z < R->Floor + R->High)
			{
				In = H.Id;
			}
		}
		if (H.bOpen && FVector::DistSquared2D(H.DoorStep(), At) > FMath::Square(900.0) && In != H.Id)
		{
			SwingDoor(H.Id, false);
		}
		if (!H.bSolid && !bBusy)
		{
			bBusy = true;		// the leaf waits to be let go of
		}
	}
	SetInside(In);
}

void UDHHomesSubsystem::SetInside(FName Home)
{
	if (Home == Now)
	{
		return;
	}
	const FName Was = Now;
	Now = Home;
	if (!Was.IsNone())
	{
		FDHState::OnHome().Broadcast(Was, false);
	}
	if (const FDHHomeNow* H = Find(Now))
	{
		FDHState::OnHome().Broadcast(Now, true);
		const FText Key = FDHKeys::Label(EDHAct::Furnish);
		UDHSaveSubsystem::Tell(this, H->bHers ? FText::Format(LOCTEXT("Home", "{0}. {1}: arrange the furniture"), H->Def->Name, Key) : FText::Format(LOCTEXT("ForSale", "{0}, for sale at {1} marks. {2}: the papers"), H->Def->Name, H->Def->Price, Key));
	}
}

void UDHHomesSubsystem::Fill(FDHHomeNow& H)
{
	H.bNear = true;
	H.Waiting.Reset();
	const UDHHomeKeep* Keep = UDHHomeKeep::Get(this);
	const FDHHomeRecord Empty_, &R = Keep ? Keep->Home(H.Id) : Empty_;
	for (const FDHPlacedPiece& P : H.Shell->Pieces)
	{
		if (!R.Removed.Contains(P.Key) && !R.Find(P.Key))
		{
			H.Waiting.Add(P);
		}
	}
	H.Waiting.Append(R.Placed);
	TArray<FSoftObjectPath> Meshes;
	for (const FDHPlacedPiece& P : H.Waiting)
	{
		if (const FDHFurnitureDef* D = FDHFurnitureList::Find(P.Id))
		{
			Meshes.AddUnique(D->Mesh);
		}
	}
	if (Meshes.Num())
	{
		H.Load = UAssetManager::GetStreamableManager().RequestAsyncLoad(Meshes, FStreamableDelegate::CreateWeakLambda(this, [this] { bBusy = true; }));
	}
}

void UDHHomesSubsystem::Empty(FDHHomeNow& H)
{
	for (ADHFurniture* P : H.Pieces)
	{
		if (P)
		{
			P->Destroy();
		}
	}
	H.Pieces.Reset();
	H.Waiting.Reset();
	H.Load.Reset();
	H.bNear = false;
}

void UDHHomesSubsystem::Refill()
{
	for (FDHHomeNow& H : Homes)
	{
		if (H.bNear)
		{
			Empty(H);
		}
	}
	Owners();
}

void UDHHomesSubsystem::Tick(float DeltaSeconds)
{
	using namespace DHHomesLocal;
	Super::Tick(DeltaSeconds);
	bBusy = false;
	for (FDHHomeNow& H : Homes)
	{
		// a few pieces in a frame, so that coming home costs no stutter
		if (H.Waiting.Num() && H.Load.IsValid() && H.Load->HasLoadCompleted())
		{
			for (int32 I = 0; I < 4 && H.Waiting.Num(); ++I)
			{
				PutUp(H.Id, H.Waiting.Pop(EAllowShrinking::No));
			}
			bBusy |= H.Waiting.Num() > 0;
		}
		const float To = H.bOpen ? 1.f : 0.f;
		if (H.Leaf && H.Swung != To)
		{
			H.Swung = FMath::FInterpConstantTo(H.Swung, To, DeltaSeconds, 1.f / SwingTime);
			const float Yaw = Swing * FMath::InterpEaseInOut(0.f, 1.f, H.Swung, 2.f);
			H.Leaf->SetActorTransform(FTransform(FRotator(0, Yaw, 0), H.Shell->Door) * H.Frame);
			bBusy |= H.Swung != To;
		}
		if (H.Leaf && !H.bSolid && H.Swung == To && DoorFree(H))
		{
			H.bSolid = true;
			H.Leaf->GetStaticMeshComponent()->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
		}
	}
}

bool UDHHomesSubsystem::DoorFree(const FDHHomeNow& H) const
{
	const ADHAvocet* A = Her();
	if (!A || !H.Leaf)
	{
		return true;
	}
	const FVector P = H.Leaf->GetActorTransform().InverseTransformPosition(A->GetActorLocation());
	return FMath::Abs(P.Y) > 48.0 || P.X < -48.0 || P.X > H.Shell->DoorSize.X + 48.0;
}

bool UDHHomesSubsystem::SwingDoor(FName Home, bool bOpen)
{
	FDHHomeNow* H = Grab(Home);
	if (!H || !H->Leaf || H->bOpen == bOpen)
	{
		return false;
	}
	H->bOpen = bOpen;
	H->bSolid = false;
	H->Leaf->GetStaticMeshComponent()->SetCollisionProfileName(TEXT("NoCollision"));
	bBusy = true;
	if (UDHWatchSubsystem* W = UDHWatchSubsystem::Get(this); W && Her() && FVector::DistSquared(Her()->GetActorLocation(), H->DoorStep()) < FMath::Square(600.0))
	{
		W->Sound(bOpen ? TEXT("SW_DH_DoorOpen") : TEXT("SW_DH_DoorShut"), 0.6f);
	}
	return true;
}

// ---------------------------------------------------------------------------------------------- the pieces
ADHFurniture* UDHHomesSubsystem::PutUp(FName Home, const FDHPlacedPiece& Piece)
{
	FDHHomeNow* H = Grab(Home);
	const FDHFurnitureDef* D = FDHFurnitureList::Find(Piece.Id);
	if (!H || !D)
	{
		return nullptr;
	}
	FActorSpawnParameters Spawn;
	Spawn.ObjectFlags |= RF_Transient;
	Spawn.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ADHFurniture* P = GetWorld()->SpawnActor<ADHFurniture>(ADHFurniture::StaticClass(), FTransform(FRotator(0, Piece.Yaw, 0), Piece.At) * H->Frame, Spawn);
	if (P)
	{
		P->Become(*D, Home, Piece.Key);
		H->Pieces.Add(P);
		Serve(*H, P);
	}
	return P;
}

void UDHHomesSubsystem::MoveTo(ADHFurniture* Piece, const FVector& At, float Yaw)
{
	if (const FDHHomeNow* H = Piece ? Find(Piece->GetHome()) : nullptr)
	{
		Piece->SetActorTransform(FTransform(FRotator(0, Yaw, 0), At) * H->Frame);
	}
}

void UDHHomesSubsystem::TakeDown(ADHFurniture* Piece)
{
	if (FDHHomeNow* H = Piece ? Grab(Piece->GetHome()) : nullptr)
	{
		H->Pieces.Remove(Piece);
		if (UDHInteractSubsystem* Keys = UDHInteractSubsystem::Get(this))
		{
			Keys->Forget(Piece);
		}
		Piece->Destroy();
	}
}

TArray<ADHFurniture*> UDHHomesSubsystem::StandingOn(const ADHFurniture* Piece) const
{
	TArray<ADHFurniture*> Out;
	const FDHHomeNow* H = Piece ? Find(Piece->GetHome()) : nullptr;
	if (!H || Piece->Row().Top <= 0.f)
	{
		return Out;
	}
	const FTransform T = Piece->GetActorTransform();
	for (ADHFurniture* P : H->Pieces)
	{
		const FVector L = T.InverseTransformPosition(P->GetActorLocation());
		if (P != Piece && P->Row().Surface == EDHSurface::Top && FMath::Abs(L.Z - Piece->Row().Top) < 4.0 && Covers(Piece->Row(), FVector::ZeroVector, 0.f, FVector2D(L)))
		{
			Out.Add(P);
		}
	}
	return Out;
}

// ---------------------------------------------------------------------------------------------- the rules
const FDHRoomDef* UDHHomesSubsystem::RoomAt(const FDHHomeShell& Shell, const FVector2D& P, float More)
{
	return Shell.Rooms.FindByPredicate([&](const FDHRoomDef& R)
	{
		return R.Round > 0.f ? FVector2D::DistSquared(P, R.At) <= FMath::Square(R.Round + More) : FMath::Abs(P.X - R.At.X) <= R.Half.X + More && FMath::Abs(P.Y - R.At.Y) <= R.Half.Y + More;
	});
}

bool UDHHomesSubsystem::Covers(const FDHFurnitureDef& Def, const FVector& At, float Yaw, const FVector2D& P) { return DHHomesLocal::FootOf(Def, At, Yaw).Has(P, 1.0); }

FText UDHHomesSubsystem::WhyNot(FName Home, const FDHFurnitureDef& Def, const FVector& At, float Yaw, const TArray<ADHFurniture*>& But) const
{
	using namespace DHHomesLocal;
	const FDHHomeNow* H = Find(Home);
	if (!H)
	{
		return LOCTEXT("NoHome", "This is not a home.");
	}
	const FFoot F = FootOf(Def, At, Yaw);
	const bool bWall = Def.Surface == EDHSurface::Wall, bCeiling = Def.Surface == EDHSurface::Ceiling, bRug = Def.Surface == EDHSurface::Rug;
	const ADHAvocet* A = Her();
	const FCollisionQueryParams Near = Params(*H, A);
	FCollisionQueryParams Fine = Near;
	Fine.bTraceComplex = true;
	const FCollisionObjectQueryParams Static(ECC_WorldStatic);
	const auto Strikes = [&](const FVector& From, const FVector& To)
	{
		FHitResult Hit;
		return GetWorld()->LineTraceSingleByObjectType(Hit, H->Frame.TransformPosition(From), H->Frame.TransformPosition(To), Static, Fine);
	};
	const auto Filled = [&](const FFoot& B, double Shrink, double Low, double High)
	{
		const FVector Half(FMath::Max(B.Half.X - Shrink, 1.0), FMath::Max(B.Half.Y - Shrink, 1.0), FMath::Max((High - Low) * 0.5, 1.0));
		const FQuat Turn = H->Frame.GetRotation() * FRotator(0, FMath::RadiansToDegrees(FMath::Atan2(B.X.Y, B.X.X)), 0).Quaternion();
		return GetWorld()->OverlapAnyTestByObjectType(H->Frame.TransformPosition(FVector(B.C, (Low + High) * 0.5)), Turn, Static, FCollisionShape::MakeBox(Half), Near);
	};
	const auto Names = [](const FDHFurnitureDef& D) { return FText::Format(LOCTEXT("InWay", "In the way: {0}"), D.Name); };

	// ---- in a room at all
	const FDHRoomDef* Room = nullptr;
	for (int32 I = -1; I < 2; ++I)
	{
		for (int32 J = -1; J < 2; ++J)
		{
			const FDHRoomDef* R = RoomAt(*H->Shell, F.C + F.X * (I * F.Half.X) + F.Y * (J * F.Half.Y), bWall ? 14.f : 2.f);
			if (!R)
			{
				return LOCTEXT("NoRoom", "It does not fit into the room there");
			}
			if (!I && !J)
			{
				Room = R;
			}
		}
	}

	// ---- what it stands on or hangs from
	const ADHFurniture* Under = nullptr;
	if (bWall)
	{
		const FRotator Turn(0, Yaw, 0);
		for (const double X : {-1.0, 1.0})
		{
			for (const double Z : {-1.0, 1.0})
			{
				const FVector C(Def.Middle.X + X * FMath::Max(Def.Size.X * 0.5 - 4.0, 1.0), 0.0, Def.Middle.Z + Z * FMath::Max(Def.Size.Z * 0.5 - 4.0, 1.0));
				if (!Strikes(At + Turn.RotateVector(C + FVector(0, -14, 0)), At + Turn.RotateVector(C + FVector(0, 16, 0))))
				{
					return LOCTEXT("NoWall", "It needs a whole wall behind it");
				}
			}
		}
	}
	else if (bCeiling)
	{
		if (!Strikes(At - FVector(0, 0, 25), At + FVector(0, 0, 18)))
		{
			return LOCTEXT("NoCeiling", "It has to hang from the ceiling");
		}
	}
	else if (FMath::Abs(At.Z - Room->Floor) > 5.0)
	{
		for (const ADHFurniture* P : H->Pieces)
		{
			const FVector L = H->Frame.InverseTransformPosition(P->GetActorLocation());
			if (P->Row().Top > 0.f && !But.Contains(P) && FMath::Abs(L.Z + P->Row().Top - At.Z) < 4.0 && Covers(P->Row(), L, float(P->GetActorRotation().Yaw - H->Def->Yaw), FVector2D(At)))
			{
				Under = P;
				break;
			}
		}
		if (Def.Surface != EDHSurface::Top || !Under)
		{
			return LOCTEXT("NoTop", "It needs a table, a cupboard or the floor to stand on");
		}
	}

	// ---- walls
	if (!bRug && !bWall && Filled(F, 3.5, F.Low + 9.0, FMath::Max(F.High - (bCeiling ? 12.0 : 3.0), F.Low + 10.0)))
	{
		return LOCTEXT("WallInWay", "A wall is in the way");
	}

	// ---- the way through the house
	if (!bRug)
	{
		for (const FDHBoxDef& W : H->Shell->Ways)
		{
			if (F.Meets(FFoot(FVector2D(W.At), FVector2D(W.Half), W.Yaw, W.At.Z, W.At.Z + W.Half.Z * 2.0), 2.0) && F.Low < Room->Floor + 182.0)
			{
				return LOCTEXT("Way", "It would block the way through the house");
			}
		}
		if (A && Def.Surface == EDHSurface::Floor)
		{
			const FVector P = H->Frame.InverseTransformPosition(A->GetActorLocation());
			if (F.Has(FVector2D(P), A->GetCapsuleComponent()->GetScaledCapsuleRadius()) && FMath::Abs(P.Z - Room->Floor) < 200.0)
			{
				return LOCTEXT("Her", "You are standing there");
			}
		}
	}

	// ---- the other pieces, and the room before them
	const bool bFront = Def.Front > 0.f && Def.Surface == EDHSurface::Floor;
	const FFoot Front = bFront ? FrontOf(Def, At, Yaw) : FFoot();
	for (const ADHFurniture* P : H->Pieces)
	{
		if (!P || P == Under || But.Contains(P))
		{
			continue;
		}
		const FDHFurnitureDef& O = P->Row();
		if (bRug != (O.Surface == EDHSurface::Rug))
		{
			continue;		// things stand on rugs
		}
		const FVector L = H->Frame.InverseTransformPosition(P->GetActorLocation());
		const float Turned = float(P->GetActorRotation().Yaw - H->Def->Yaw);
		const FFoot Of = FootOf(O, L, Turned);
		if (F.Meets(Of, 2.0))
		{
			return Names(O);
		}
		if (!bRug && O.Front > 0.f && O.Surface == EDHSurface::Floor && Blocks(Def) && F.Meets(FrontOf(O, L, Turned), 4.0))
		{
			return FText::Format(LOCTEXT("Before", "One could no longer get to it: {0}"), O.Name);
		}
		if (bFront && Blocks(O) && Front.Meets(Of, 4.0))
		{
			return FText::Format(LOCTEXT("Front", "One has to get to it, and there stands: {0}"), O.Name);
		}
	}
	if (bFront && Filled(Front, 4.0, At.Z + 30.0, At.Z + 150.0))
	{
		return LOCTEXT("FrontWall", "One has to get to its front, and there is a wall");
	}
	return FText::GetEmpty();
}

// ---------------------------------------------------------------------------------------------- for tests
bool UDHHomesSubsystem::TestGo(FName Home, bool bInside)
{
	const FDHHomeNow* H = Find(Home);
	ADHAvocet* A = Her();
	if (!H || !A)
	{
		return false;
	}
	const FVector Local = bInside ? H->Shell->Door + FVector(H->Shell->DoorSize.X * 0.5, 190.0, 20.0) : H->Shell->Door + FVector(H->Shell->DoorSize.X * 0.5, -130.0, 20.0);
	const float Yaw = H->Def->Yaw + 90.f;
	const bool b = A->TeleportTo(H->Frame.TransformPosition(Local) + FVector(0, 0, A->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()), FRotator(0, Yaw, 0), false, true);
	if (AController* C = A->GetController())
	{
		C->SetControlRotation(FRotator(-8, Yaw, 0));
	}
	Look();
	return b;
}

FString UDHHomesSubsystem::Report() const
{
	FString S = FString::Printf(TEXT("inside %s"), *Now.ToString());
	for (const FDHHomeNow& H : Homes)
	{
		S += FString::Printf(TEXT("\n%s %s%s door %.2f%s, %d pieces up, %d to come"), *H.Id.ToString(), H.bHers ? TEXT("hers ") : TEXT(""), H.bNear ? TEXT("near") : TEXT("far"), H.Swung, H.bSolid ? TEXT("") : TEXT(" loose"), H.Pieces.Num(), H.Waiting.Num());
	}
	return S;
}

FString UDHHomesSubsystem::TestRules(FName Home) const
{
	FString S;
	int32 Good = 0;
	if (const FDHHomeNow* H = Find(Home))
	{
		for (ADHFurniture* P : H->Pieces)
		{
			const FVector L = H->Frame.InverseTransformPosition(P->GetActorLocation());
			TArray<ADHFurniture*> But = StandingOn(P);
			But.Add(P);
			const FText Why = WhyNot(Home, P->Row(), L, float(P->GetActorRotation().Yaw - H->Def->Yaw), But);
			if (Why.IsEmpty())
			{
				++Good;
			}
			else
			{
				S += FString::Printf(TEXT("\n  %s at %.0f %.0f %.0f: %s"), *P->Row().Id.ToString(), L.X, L.Y, L.Z, *Why.ToString());
			}
		}
		S = FString::Printf(TEXT("%s: %d of %d stand by the rules"), *Home.ToString(), Good, H->Pieces.Num()) + S;
	}
	return S;
}

FString UDHHomesSubsystem::TestWhyNot(FName Home, FName Piece, FVector At, float Yaw) const
{
	const FDHFurnitureDef* D = FDHFurnitureList::Find(Piece);
	return D ? WhyNot(Home, *D, At, Yaw, {}).ToString() : TEXT("no such piece");
}

#undef LOCTEXT_NAMESPACE
