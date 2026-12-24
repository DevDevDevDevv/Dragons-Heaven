#include "DHFurnish.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DHAvocet.h"
#include "DHFurnishings.h"
#include "DHHomeKeep.h"
#include "DHHomes.h"
#include "DHInteract.h"
#include "DHKeys.h"
#include "DHProgress.h"
#include "DHRestComponent.h"
#include "DHState.h"
#include "DHWatchSubsystem.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "SDHFurnish.h"

#define LOCTEXT_NAMESPACE "DHFurnish"

namespace DHFurnishLocal
{
	constexpr float Fov = 78.f, EyeHeight = 172.f, Speed = 320.f;
	/** The grid, cm, and the step of a turn on it and off it. */
	constexpr double Step = 20.0;
	constexpr float TurnStep = 15.f, FineTurn = 5.f;
	constexpr double Far = 1600.0;
	const FLinearColor Lit(.62f, .40f, .10f);
}

UDHFurnishSubsystem* UDHFurnishSubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHFurnishSubsystem>() : nullptr;
}

APlayerController* UDHFurnishSubsystem::Player() const { return GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr; }
UDHHomesSubsystem* UDHFurnishSubsystem::Homes() const { return UDHHomesSubsystem::Get(this); }

bool UDHFurnishSubsystem::IsHers() const
{
	const FDHHomeNow* H = Homes() ? Homes()->Find(Home) : nullptr;
	return H && H->bHers;
}

void UDHFurnishSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	HomeHandle = FDHState::OnHome().AddWeakLambda(this, [this](FName, bool bInside) { bAtHome = bInside; });
}

void UDHFurnishSubsystem::Deinitialize()
{
	FDHState::OnHome().Remove(HomeHandle);
	Held.Reset();
	View = nullptr;
	Super::Deinitialize();
}

// ---------------------------------------------------------------------------------------------- in and out
bool UDHFurnishSubsystem::Open()
{
	APlayerController* PC = Player();
	ADHAvocet* A = FDHState::OnFoot(this);
	UDHWatchSubsystem* Watch = UDHWatchSubsystem::Get(this);
	const FDHHomeNow* H = Homes() ? Homes()->Find(Homes()->Inside()) : nullptr;
	if (!PC || !A || !Watch || !H || bUp || FDHState::HasKeysElsewhere(this) || A->Rest->IsResting() || UDHWatchSubsystem::IsOpen(GetWorld()))
	{
		return false;
	}
	if (FDHState::InFight(this))
	{
		UDHSaveSubsystem::Tell(this, LOCTEXT("Fight", "Not while somebody is after you"));
		return false;
	}
	Home = H->Id;
	A->GetCharacterMovement()->StopMovementImmediately();
	bUp = true;
	bByNumbers = false;
	Going = FVector2D::ZeroVector;
	Pace = FVector::ZeroVector;
	Reason = FText::GetEmpty();
	Watch->OpenSheet(SNew(DHUi::SDHFurnish).Owner(this));
	if (!Watch->IsSheetOpen())
	{
		bUp = false;
		return false;
	}
	if (UDHInteractSubsystem* Keys = UDHInteractSubsystem::Get(this))
	{
		Keys->Mute(true);
	}
	if (H->bHers)
	{
		if (!View)
		{
			FActorSpawnParameters Spawn;
			Spawn.ObjectFlags |= RF_Transient;
			View = GetWorld()->SpawnActor<ACameraActor>(Spawn);
			View->GetCameraComponent()->SetConstraintAspectRatio(false);
			View->GetCameraComponent()->SetFieldOfView(DHFurnishLocal::Fov);
		}
		View->GetCameraComponent()->PostProcessSettings = A->Camera->PostProcessSettings;
		View->GetCameraComponent()->PostProcessBlendWeight = A->Camera->PostProcessBlendWeight;
		// over her shoulder, as far as the room allows it
		const FVector Feet = H->Frame.InverseTransformPosition(A->GetActorLocation());
		const FDHRoomDef* R = UDHHomesSubsystem::RoomAt(*H->Shell, FVector2D(Feet), 130.f);
		Eye = H->Frame.TransformPosition(FVector(Feet.X, Feet.Y, (R ? R->Floor : Feet.Z - 88.0) + DHFurnishLocal::EyeHeight));
		Facing = Seen = FRotator(-16.f, float(PC->GetControlRotation().Yaw), 0.f);
		View->SetActorLocationAndRotation(Eye, Seen);
		PC->SetViewTargetWithBlend(View, 0.4f, VTBlend_EaseInOut, 2.f);
		A->SetActorHiddenInGame(true);
	}
	return true;
}

void UDHFurnishSubsystem::Close()
{
	if (UDHWatchSubsystem* Watch = UDHWatchSubsystem::Get(this); Watch && bUp)
	{
		Watch->CloseSheet();
		End();
	}
}

void UDHFurnishSubsystem::End()
{
	if (!bUp)
	{
		return;
	}
	LetGo();
	Shine(nullptr);
	bUp = false;
	if (UDHInteractSubsystem* Keys = UDHInteractSubsystem::Get(this))
	{
		Keys->Mute(false);
	}
	APlayerController* PC = Player();
	if (PC && PC->GetPawn())
	{
		PC->GetPawn()->SetActorHiddenInGame(false);
		if (PC->GetViewTarget() == View)
		{
			PC->SetViewTargetWithBlend(PC->GetPawn(), 0.35f, VTBlend_EaseInOut, 2.f);
		}
	}
}

void UDHFurnishSubsystem::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bUp)
	{
		// the key is only listened for while she stands in a home
		if (const APlayerController* PC = Player(); PC && FDHKeys::Hit(PC, EDHAct::Furnish))
		{
			Open();
		}
		return;
	}
	const UDHWatchSubsystem* Watch = UDHWatchSubsystem::Get(this);
	if (!Watch || !Watch->IsSheetOpen())
	{
		End();
		return;
	}
	if (!View || !IsHers() || !Player() || Player()->GetViewTarget() != View)
	{
		return;
	}
	MoveView(DeltaSeconds);
	if (Held.Num())
	{
		Follow();
	}
	else
	{
		Seek();
	}
}

// ---------------------------------------------------------------------------------------------- the view
void UDHFurnishSubsystem::Turn(float InYaw, float Pitch)
{
	Facing.Yaw += InYaw;
	Facing.Pitch = FMath::Clamp(Facing.Pitch + Pitch, -75.0, 55.0);
}

void UDHFurnishSubsystem::MoveView(float Dt)
{
	const FDHHomeNow* H = Homes()->Find(Home);
	Seen = FRotator(FMath::FInterpTo(Seen.Pitch, Facing.Pitch, Dt, 22.0), FMath::FInterpTo(Seen.Yaw, Facing.Yaw, Dt, 22.0), 0.0);
	const FRotator Level(0, Seen.Yaw, 0);
	const FVector Want = (Level.RotateVector(FVector(Going.X, Going.Y, 0.0))).GetClampedToMaxSize(1.0) * DHFurnishLocal::Speed;
	Pace = FMath::VInterpTo(Pace, Want, Dt, 10.f);
	// one way after the other, so that it slides along a wall instead of sticking to it
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHFurnishView), false, Player()->GetPawn());
	for (const ADHFurniture* P : H->Pieces)
	{
		Q.AddIgnoredActor(P);
	}
	for (int32 Axis = 0; Axis < 2; ++Axis)
	{
		FVector Move = FVector::ZeroVector;
		Move[Axis] = Pace[Axis] * Dt;
		if (Move.IsNearlyZero(0.01))
		{
			continue;
		}
		FHitResult Hit;
		if (UDHHomesSubsystem::RoomAt(*H->Shell, FVector2D(H->Frame.InverseTransformPosition(Eye + Move)), 110.f) && !GetWorld()->SweepSingleByObjectType(Hit, Eye, Eye + Move, FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(16.f), Q))
		{
			Eye += Move;
		}
	}
	View->SetActorLocationAndRotation(Eye, Seen);
}

bool UDHFurnishSubsystem::Ray(FVector& From, FVector& Way) const
{
	const UGameViewportClient* V = GetWorld()->GetGameViewport();
	if (!V || !View || bOffRoom)
	{
		return false;
	}
	FVector2D Size(1600.0, 900.0);
	V->GetViewportSize(Size);
	const double Wide = FMath::Tan(FMath::DegreesToRadians(DHFurnishLocal::Fov * 0.5)), Tall = Wide * Size.Y / FMath::Max(Size.X, 1.0);
	From = Eye;
	Way = Seen.RotateVector(FVector(1.0, (Mouse.X * 2.0 - 1.0) * Wide, (1.0 - Mouse.Y * 2.0) * Tall)).GetSafeNormal();
	return true;
}

// ---------------------------------------------------------------------------------------------- pointing
void UDHFurnishSubsystem::Shine(ADHFurniture* Piece)
{
	if (Under.Get() == Piece)
	{
		return;
	}
	if (Under.IsValid())
	{
		Under->Skin(nullptr);
	}
	Under = Piece;
	if (Piece)
	{
		Piece->Skin(&DHFurnishLocal::Lit);
	}
}

void UDHFurnishSubsystem::Seek()
{
	FVector From, Way;
	if (bByNumbers)
	{
		return;
	}
	if (!Ray(From, Way))
	{
		Shine(nullptr);
		return;
	}
	const FDHHomeNow* H = Homes()->Find(Home);
	FHitResult Hit;
	const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHFurnishSeek), true, Player()->GetPawn());
	ADHFurniture* Found = nullptr;
	if (GetWorld()->LineTraceSingleByObjectType(Hit, From, From + Way * DHFurnishLocal::Far, FCollisionObjectQueryParams(ECC_WorldStatic), Q))
	{
		Found = Cast<ADHFurniture>(Hit.GetActor());
		if (!Found)
		{
			// rugs lie flat and stop nobody, so they are looked for where the floor is hit
			const FVector P = H->Frame.InverseTransformPosition(Hit.ImpactPoint);
			for (ADHFurniture* O : H->Pieces)
			{
				const FVector L = H->Frame.InverseTransformPosition(O->GetActorLocation());
				if (O->Row().Surface == EDHSurface::Rug && FMath::Abs(P.Z - L.Z) < 12.0 && UDHHomesSubsystem::Covers(O->Row(), L, float(O->GetActorRotation().Yaw - H->Def->Yaw), FVector2D(P)))
				{
					Found = O;
				}
			}
		}
	}
	Shine(Found && Found->GetHome() == Home ? Found : nullptr);
}

void UDHFurnishSubsystem::Follow()
{
	FVector From, Way;
	if (bByNumbers || !Ray(From, Way) || !InHand())
	{
		return;
	}
	const FDHFurnitureDef& D = *InHand();
	const FDHHomeNow* H = Homes()->Find(Home);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHFurnishFollow), true, Player()->GetPawn());
	for (const ADHFurniture* P : H->Pieces)
	{
		// only what things may stand on is in the way of the mouse
		if (D.Surface != EDHSurface::Top || P->Row().Top <= 0.f)
		{
			Q.AddIgnoredActor(P);
		}
	}
	const FCollisionObjectQueryParams Static(ECC_WorldStatic);
	FHitResult Hit;
	if (!GetWorld()->LineTraceSingleByObjectType(Hit, From, From + Way * DHFurnishLocal::Far, Static, Q))
	{
		return;
	}
	FVector P = H->Frame.InverseTransformPosition(Hit.ImpactPoint);
	const FVector N = H->Frame.InverseTransformVectorNoScale(Hit.ImpactNormal);
	const bool bSide = FMath::Abs(N.Z) < 0.5;
	const FDHRoomDef* R = UDHHomesSubsystem::RoomAt(*H->Shell, FVector2D(P), 60.f);
	if (!R)
	{
		return;
	}
	// the front of a piece is its -Y: with its back to a wall it looks along the wall's normal
	const float FromWall = FMath::RadiansToDegrees(float(FMath::Atan2(N.Y, N.X))) + 90.f;
	const auto Snap = [this](FVector& V)
	{
		if (bGrid)
		{
			V.X = FMath::GridSnap(V.X, DHFurnishLocal::Step);
			V.Y = FMath::GridSnap(V.Y, DHFurnishLocal::Step);
		}
	};
	const FVector2D Off = FVector2D(N.X, N.Y).GetSafeNormal();
	switch (D.Surface)
	{
	case EDHSurface::Wall:
		if (!bSide)
		{
			return;		// it stays on the wall it was on
		}
		if (bGrid)
		{
			P.Z = R->Floor + FMath::GridSnap(P.Z - R->Floor, 10.0);
		}
		Lay(FVector(P.X + Off.X * 1.0, P.Y + Off.Y * 1.0, P.Z), FromWall);
		return;
	case EDHSurface::Ceiling:
	{
		if (bSide)
		{
			P += FVector(Off * (D.Size.X * 0.5 + 6.0), 0.0);
		}
		Snap(P);
		FHitResult Up;
		const FVector Low = H->Frame.TransformPosition(FVector(P.X, P.Y, R->Floor + 120.0));
		if (GetWorld()->LineTraceSingleByObjectType(Up, Low, Low + FVector(0, 0, 600), Static, Q))
		{
			P.Z = H->Frame.InverseTransformPosition(Up.ImpactPoint).Z;
		}
		else
		{
			P.Z = R->Floor + R->High;
		}
		Lay(P, Own);
		return;
	}
	default: break;
	}
	const ADHFurniture* Table = D.Surface == EDHSurface::Top ? Cast<ADHFurniture>(Hit.GetActor()) : nullptr;
	if (Table)
	{
		P.Z = H->Frame.InverseTransformPosition(Table->GetActorLocation()).Z + Table->Row().Top;
		Lay(P, Own);		// on a table the hand is finer than the grid
		return;
	}
	if (bSide && D.Surface == EDHSurface::Floor)
	{
		// pointed at a wall, it goes there with its back to it
		const double Back = D.Middle.Y + D.Size.Y * 0.5 + 6.0;
		Lay(FVector(P.X + Off.X * Back, P.Y + Off.Y * Back, R->Floor), FromWall + Own);
		return;
	}
	if (bSide)
	{
		P += FVector(Off * (D.Size.Y * 0.5 + 4.0), 0.0);
	}
	Snap(P);
	P.Z = R->Floor;
	Lay(P, Own);
}

TArray<ADHFurniture*> UDHFurnishSubsystem::Carried() const
{
	TArray<ADHFurniture*> Out;
	for (const FDHHeldPiece& P : Held)
	{
		Out.Add(P.Piece);
	}
	return Out;
}

void UDHFurnishSubsystem::Lay(const FVector& InAt, float InYaw)
{
	UDHHomesSubsystem* S = Homes();
	InYaw = FRotator::NormalizeAxis(InYaw);
	if (At.Equals(InAt, 0.05) && FMath::IsNearlyEqual(Yaw, InYaw, 0.05f))
	{
		return;
	}
	At = InAt;
	Yaw = InYaw;
	const TArray<ADHFurniture*> But = Carried();
	Reason = S->WhyNot(Home, Held[0].Piece->Row(), At, Yaw, But);
	for (FDHHeldPiece& P : Held)
	{
		S->MoveTo(P.Piece, At + FRotator(0, Yaw, 0).RotateVector(P.Rel), Yaw + P.RelYaw);
	}
	for (FDHHeldPiece& P : Held)
	{
		P.Piece->Ghost(true, Reason.IsEmpty());
	}
}

// ---------------------------------------------------------------------------------------------- taking and putting
FDHPlacedPiece UDHFurnishSubsystem::Placed(const ADHFurniture* Piece) const
{
	const FDHHomeNow* H = Homes()->Find(Home);
	FDHPlacedPiece P;
	P.Key = Piece->GetKey();
	P.Id = Piece->Row().Id;
	P.At = H->Frame.InverseTransformPosition(Piece->GetActorLocation());
	P.Yaw = FRotator::NormalizeAxis(float(Piece->GetActorRotation().Yaw - H->Def->Yaw));
	return P;
}

bool UDHFurnishSubsystem::TakeNew(FName Id)
{
	const FDHFurnitureDef* D = FDHFurnitureList::Find(Id);
	const UDHFurnishings* Store = UDHFurnishings::Get(this);
	const FDHHomeNow* H = Homes()->Find(Home);
	if (!bUp || !D || !Store || !H || !H->bHers || Store->Free(Id) < 1)
	{
		return false;
	}
	LetGo();
	Shine(nullptr);
	FDHPlacedPiece P;
	P.Key = FGuid::NewGuid();
	P.Id = Id;
	// it comes into view before her until the mouse says where
	const FVector Ahead = H->Frame.InverseTransformPosition(Eye + FRotator(0, Seen.Yaw, 0).Vector() * 220.0);
	const FDHRoomDef* R = UDHHomesSubsystem::RoomAt(*H->Shell, FVector2D(Ahead), 200.f);
	P.At = FVector(Ahead.X, Ahead.Y, R ? R->Floor : Ahead.Z - 170.0);
	P.Yaw = FMath::GridSnap(FRotator::NormalizeAxis(float(Seen.Yaw - H->Def->Yaw + 90.0)), 90.f);
	ADHFurniture* Piece = Homes()->PutUp(Home, P);
	if (!Piece)
	{
		return false;
	}
	FDHHeldPiece& Hand = Held.AddDefaulted_GetRef();
	Hand.Piece = Piece;
	Hand.Was = P;
	bNew = true;
	bByNumbers = false;
	Own = P.Yaw;
	At = FVector(1e9);
	Lay(P.At, P.Yaw);
	return true;
}

bool UDHFurnishSubsystem::Grip(ADHFurniture* Piece)
{
	if (!bUp || !Piece || Held.Num() || !IsHers())
	{
		return false;
	}
	Shine(nullptr);
	TArray<ADHFurniture*> All = Homes()->StandingOn(Piece);
	All.Insert(Piece, 0);
	const FDHPlacedPiece First = Placed(Piece);
	for (ADHFurniture* P : All)
	{
		FDHHeldPiece& Hand = Held.AddDefaulted_GetRef();
		Hand.Piece = P;
		Hand.Was = Placed(P);
		Hand.Rel = FRotator(0, -First.Yaw, 0).RotateVector(Hand.Was.At - First.At);
		Hand.RelYaw = Hand.Was.Yaw - First.Yaw;
	}
	bNew = false;
	bByNumbers = false;
	Own = First.Yaw;
	At = FVector(1e9);
	Lay(First.At, First.Yaw);
	if (UDHWatchSubsystem* W = UDHWatchSubsystem::Get(this))
	{
		W->Sound(TEXT("SW_DH_PenTick"), 0.5f);
	}
	return true;
}

bool UDHFurnishSubsystem::PickUp() { return Grip(Under.Get()); }

bool UDHFurnishSubsystem::PutDown()
{
	UDHFurnishings* Store = UDHFurnishings::Get(this);
	UDHHomeKeep* Keep = UDHHomeKeep::Get(this);
	if (!InHand() || !Store || !Keep)
	{
		return false;
	}
	Reason = Homes()->WhyNot(Home, *InHand(), At, Yaw, Carried());		// asked once more: something may have changed since it last moved
	if (!Reason.IsEmpty())
	{
		return false;
	}
	if (bNew && !Store->Placed(InHand()->Id))
	{
		Reason = LOCTEXT("Gone", "There is none left to put up");
		return false;
	}
	TArray<FDHHeldPiece> Down = MoveTemp(Held);
	Held.Reset();
	for (const FDHHeldPiece& P : Down)
	{
		P.Piece->Ghost(false);
		Keep->Put(Home, Placed(P.Piece));
	}
	bNew = bByNumbers = false;
	if (UDHWatchSubsystem* W = UDHWatchSubsystem::Get(this))
	{
		W->Sound(TEXT("SW_DH_BodyFall"), 0.25f);
	}
	return true;
}

void UDHFurnishSubsystem::LetGo()
{
	TArray<FDHHeldPiece> Back = MoveTemp(Held);
	Held.Reset();
	for (const FDHHeldPiece& P : Back)
	{
		if (!P.Piece)
		{
			continue;
		}
		if (bNew)
		{
			Homes()->TakeDown(P.Piece);
			continue;
		}
		Homes()->MoveTo(P.Piece, P.Was.At, P.Was.Yaw);
		P.Piece->Ghost(false);
	}
	bNew = bByNumbers = false;
	Reason = FText::GetEmpty();
}

bool UDHFurnishSubsystem::PutBy()
{
	if (Held.Num() && bNew)
	{
		LetGo();
		return true;
	}
	UDHFurnishings* Store = UDHFurnishings::Get(this);
	UDHHomeKeep* Keep = UDHHomeKeep::Get(this);
	const FDHHomeNow* H = Homes()->Find(Home);
	if (!Store || !Keep || !H || (!Held.Num() && !Grip(Under.Get())))
	{
		return false;
	}
	TArray<FDHHeldPiece> Away = MoveTemp(Held);
	Held.Reset();
	for (const FDHHeldPiece& P : Away)
	{
		const FGuid Key = P.Piece->GetKey();
		const FName Id = P.Piece->Row().Id;
		Keep->Take(Home, Key, H->Shell->Pieces.ContainsByPredicate([&Key](const FDHPlacedPiece& O) { return O.Key == Key; }));
		Store->TakenBack(Id);
		Homes()->TakeDown(P.Piece);
	}
	bByNumbers = false;
	Reason = FText::GetEmpty();
	if (UDHWatchSubsystem* W = UDHWatchSubsystem::Get(this))
	{
		W->Sound(TEXT("SW_DH_PaperClose"), 0.5f);
	}
	return true;
}

void UDHFurnishSubsystem::Rotate(int32 Steps)
{
	if (!InHand() || InHand()->Surface == EDHSurface::Wall)
	{
		return;
	}
	const float By = bGrid ? DHFurnishLocal::TurnStep : DHFurnishLocal::FineTurn;
	Own = FRotator::NormalizeAxis(bGrid ? FMath::GridSnap(Own + Steps * By, By) : Own + Steps * By);
	if (bByNumbers)
	{
		Lay(At, Own);
	}
}

// ---------------------------------------------------------------------------------------------- for tests
FString UDHFurnishSubsystem::TestAt(FVector InAt, float InYaw)
{
	if (!InHand())
	{
		return TEXT("nothing in hand");
	}
	bByNumbers = true;
	Own = InYaw;
	At = FVector(1e9);
	Lay(InAt, InYaw);
	return Reason.ToString();
}

bool UDHFurnishSubsystem::TestPick(FVector InAt)
{
	const FDHHomeNow* H = Homes()->Find(Home);
	ADHFurniture* Best = nullptr;
	double Near = 60.0;
	for (ADHFurniture* P : H ? H->Pieces : TArray<TObjectPtr<ADHFurniture>>())
	{
		const double D = FVector::Dist(H->Frame.InverseTransformPosition(P->GetActorLocation()), InAt);
		if (D < Near)
		{
			Near = D;
			Best = P;
		}
	}
	const bool b = Grip(Best);
	bByNumbers = b;
	return b;
}

void UDHFurnishSubsystem::TestView(FVector InAt, float InYaw, float Pitch)
{
	if (const FDHHomeNow* H = Homes()->Find(Home))
	{
		Eye = H->Frame.TransformPosition(InAt);
		Facing = Seen = FRotator(Pitch, InYaw + H->Def->Yaw, 0.f);
	}
}

FString UDHFurnishSubsystem::Report() const
{
	return FString::Printf(TEXT("up %d in %s, in hand %s and %d with it, at %s turned %.0f, grid %d, pointed at %s, why not: %s"), bUp ? 1 : 0, *Home.ToString(), InHand() ? *InHand()->Id.ToString() : TEXT("-"), FMath::Max(Held.Num() - 1, 0),
		*At.ToCompactString(), Yaw, bGrid ? 1 : 0, Pointed() ? *Pointed()->Id.ToString() : TEXT("-"), *Reason.ToString());
}

#undef LOCTEXT_NAMESPACE
