#include "DHInteract.h"

#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DHAvocet.h"
#include "DHBoutique.h"
#include "DHCombatDraw.h"
#include "DHCoverComponent.h"
#include "DHCrowdSubsystem.h"
#include "DHKeys.h"
#include "DHMissions.h"
#include "DHRestComponent.h"
#include "DHSleep.h"
#include "DHState.h"
#include "DHTram.h"
#include "DHWatchSubsystem.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/HUD.h"

namespace DHInteractLocal
{
	/** How near to the edge of a piece she has to stand to use it, cm. */
	constexpr float Arm = 120.f;
	constexpr float TramSeat = 47.2f;

	static FVector FeetOf(const ADHAvocet& A)
	{
		return A.GetActorLocation() - FVector(0, 0, A.GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	}

	/** 1 straight ahead of her, -1 behind. */
	static float Ahead(const ADHAvocet& A, const FVector& Feet, const FVector& At)
	{
		const FVector To = (At - Feet).GetSafeNormal2D();
		return To.IsNearlyZero() ? 1.f : float(To | A.GetActorForwardVector());
	}

	/** The box a piece fills, in its own measures. */
	static FBox Box(const AActor& Piece)
	{
		if (const ADHFurniture* F = Cast<ADHFurniture>(&Piece))
		{
			return FBox::BuildAABB(F->Row().Middle, F->Row().Size * 0.5);
		}
		return Piece.CalculateComponentsBoundingBoxInLocalSpace(true);
	}

	/** The point of a piece that is nearest to her, over the ground at the height of her knees. */
	static FVector Nearest(const AActor& Piece, const FVector& Feet)
	{
		const FTransform& T = Piece.GetActorTransform();
		return T.TransformPosition(Box(Piece).GetClosestPointTo(T.InverseTransformPosition(Feet + FVector(0, 0, 60.f))));
	}
}

// ---------------------------------------------------------------------------------------------- what there is
UDHInteractSubsystem* UDHInteractSubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHInteractSubsystem>() : nullptr;
}

void UDHInteractSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	HudHandle = AHUD::OnHUDPostRender.AddUObject(this, &UDHInteractSubsystem::OnHud);
	const auto Page = [this](EDHWatchPage What)
	{
		return [this, What](AActor*, ADHAvocet&)
		{
			UDHWatchSubsystem* W = UDHWatchSubsystem::Get(this);
			if (W)
			{
				W->OpenWatch(int32(What));
			}
			return W && W->IsWatchOpen();
		};
	};
	// whoever knows better has said so already
	const auto Unless = [this](EDHFurnitureUse Use, FPurpose Do)
	{
		if (!Purposes.Contains(Use))
		{
			Purposes.Add(Use, MoveTemp(Do));
		}
	};
	Unless(EDHFurnitureUse::Desk, Page(EDHWatchPage::Works));
	Unless(EDHFurnitureUse::Storage, Page(EDHWatchPage::Things));
	Unless(EDHFurnitureUse::Bed, [this](AActor* Piece, ADHAvocet&)
	{
		UDHSleepSubsystem* S = UDHSleepSubsystem::Get(this);
		return S && S->Open(Piece);
	});
}

void UDHInteractSubsystem::Deinitialize()
{
	AHUD::OnHUDPostRender.Remove(HudHandle);
	Fixed.Reset();
	Asked.Reset();
	Pieces.Reset();
	Purposes.Reset();
	Super::Deinitialize();
}

void UDHInteractSubsystem::Offer(const UObject* Owner, const FDHUse& Use)
{
	Fixed.Add({Owner, Use});
}

void UDHInteractSubsystem::Ask(const UObject* Owner, FSource Source)
{
	Asked.Add({Owner, MoveTemp(Source)});
}

void UDHInteractSubsystem::AddPiece(AActor* Piece, const TArray<FDHSeatDef>& Seats, EDHFurnitureUse Use)
{
	if (!Piece || (Seats.IsEmpty() && Use == EDHFurnitureUse::None))
	{
		return;
	}
	Pieces.RemoveAll([Piece](const FPiece& P) { return P.Actor == Piece; });
	Pieces.Add({Piece, Seats, Use});
}

void UDHInteractSubsystem::AddPiece(ADHFurniture* Piece)
{
	if (Piece)
	{
		AddPiece(Piece, Piece->Row().Seats, Piece->Row().Use);
	}
}

void UDHInteractSubsystem::Forget(const UObject* Owner)
{
	Fixed.RemoveAll([Owner](const FFixed& F) { return F.Owner == Owner; });
	Asked.RemoveAll([Owner](const FAsked& A) { return A.Owner == Owner; });
	Pieces.RemoveAll([Owner](const FPiece& P) { return P.Actor.Get() == Owner; });
}

void UDHInteractSubsystem::SetPurpose(EDHFurnitureUse Use, FPurpose Do)
{
	Purposes.Add(Use, MoveTemp(Do));
}

// ---------------------------------------------------------------------------------------------- seats
void UDHInteractSubsystem::SeatsOf(const FPiece& P, const FVector& Feet, float Reach, TArray<FDHSeatFound>& Out) const
{
	const AActor* A = P.Actor.Get();
	if (!A)
	{
		return;
	}
	const FTransform& T = A->GetActorTransform();
	for (int32 I = 0; I < P.Seats.Num(); ++I)
	{
		const FDHSeatDef& D = P.Seats[I];
		FDHSeatFound S;
		S.At = T.TransformPosition(D.At);
		if (FVector::DistSquared2D(S.At, Feet) > FMath::Square(Reach) || FMath::Abs(S.At.Z - Feet.Z) > 90.)
		{
			continue;
		}
		S.Piece = P.Actor;
		S.Index = I;
		S.Yaw = FRotator::NormalizeAxis(T.Rotator().Yaw + D.Yaw);
		S.Height = D.Height;
		S.Kind = D.Kind;
		S.Use = P.Use;
		if (D.Kind == EDHSeatKind::Lie)
		{
			// how far it is to each long side: the measures of the piece say so
			const FBox B = DHInteractLocal::Box(*A);
			const FVector C = B.GetCenter() - D.At, E = B.GetExtent();
			for (int32 K = 0; K < 2; ++K)
			{
				const FVector Dir = FRotator(0, D.Yaw + (K ? -90.f : 90.f), 0).Vector();
				S.Side[K] = FMath::Max(float((C | Dir) + FMath::Abs(Dir.X) * E.X + FMath::Abs(Dir.Y) * E.Y), 20.f);
			}
			const FVector Along = FRotator(0, D.Yaw, 0).Vector();
			S.Long = 2.f * float(FMath::Abs(Along.X) * E.X + FMath::Abs(Along.Y) * E.Y);
		}
		Out.Add(S);
	}
}

void UDHInteractSubsystem::FindSeats(const FVector& Feet, float Reach, TArray<FDHSeatFound>& Out) const
{
	for (const FPiece& P : Pieces)
	{
		SeatsOf(P, Feet, Reach, Out);
	}
	const UDHTramLine* Line = GetWorld()->GetSubsystem<UDHTramLine>();
	ADHTram* Train = Line ? Line->GetRidden() : nullptr;
	const UDHCrowdSubsystem* Crowd = GetWorld()->GetSubsystem<UDHCrowdSubsystem>();
	if (!Train)
	{
		return;
	}
	const TArray<FDHTramSeat>& Seats = ADHTram::Seats();
	for (int32 Car = 0; Car < ADHTram::NumCars; ++Car)
	{
		const FTransform& T = Train->GetCar(Car);
		for (int32 K = 0; K < Seats.Num(); ++K)
		{
			FDHSeatFound S;
			S.At = T.TransformPosition(Seats[K].At);
			S.Index = Car * Seats.Num() + K;
			if (!Seats[K].bSit || FVector::DistSquared2D(S.At, Feet) > FMath::Square(Reach) || FMath::Abs(S.At.Z - Feet.Z) > 90. || (Crowd && Crowd->IsTramSeatTaken(Train, S.Index)))
			{
				continue;
			}
			S.Piece = Train;
			S.Base = Train->GetCarBody(Car);
			S.Yaw = FRotator::NormalizeAxis(T.Rotator().Yaw + Seats[K].Yaw);
			S.Height = DHInteractLocal::TramSeat;
			Out.Add(S);
		}
	}
}

// ---------------------------------------------------------------------------------------------- the key
ADHAvocet* UDHInteractSubsystem::Her() const
{
	ADHAvocet* A = bMuted || FDHState::HasKeysElsewhere(this) ? nullptr : FDHState::OnFoot(this);
	return A && !A->GetDragon() && !A->Rest->IsResting() && !A->Cover->IsIn() ? A : nullptr;
}

bool UDHInteractSubsystem::Best(FDHUse& Out) const
{
	const ADHAvocet* A = Her();
	if (!A)
	{
		return false;
	}
	const FVector Feet = DHInteractLocal::FeetOf(*A);
	TArray<FDHUse> Changing;
	for (const FAsked& S : Asked)
	{
		if (S.Owner.IsValid())
		{
			S.Source(*A, Feet, Changing);
		}
	}
	const FDHUse* First = nullptr;
	double Near = 0.;
	const auto Weigh = [&](const FDHUse& U)
	{
		const double D = FVector::Dist2D(U.At, Feet);
		if (D > U.Reach || FMath::Abs(U.At.Z - Feet.Z) > U.Height || (U.Facing > -1.f && D > 30. && DHInteractLocal::Ahead(*A, Feet, U.At) < U.Facing))
		{
			return;
		}
		if (!First || U.Rank > First->Rank || (U.Rank == First->Rank && D < Near))
		{
			First = &U;
			Near = D;
		}
	};
	for (const FFixed& F : Fixed)
	{
		if (F.Owner.IsValid())
		{
			Weigh(F.Use);
		}
	}
	for (const FDHUse& U : Changing)
	{
		Weigh(U);
	}
	if (First)
	{
		Out = *First;
	}
	return First != nullptr;
}

bool UDHInteractSubsystem::BestPiece(const ADHAvocet& A, const FVector& Feet, FSeen& Out) const
{
	using namespace DHInteractLocal;
	// somebody to speak to who stands nearer goes first
	const UDHCrowdSubsystem* Crowd = GetWorld()->GetSubsystem<UDHCrowdSubsystem>();
	const int32 Who = Crowd ? Crowd->GetInReach() : -1;
	const float Person = Who >= 0 ? float(FVector::Dist2D(Crowd->GetPeople()[Who].At, Feet)) * 0.92f : 1e9f;
	const FPiece* Found = nullptr;
	float Score = 1e9f;
	for (const FPiece& P : Pieces)
	{
		const AActor* Piece = P.Actor.Get();
		if (!Piece || P.Use == EDHFurnitureUse::None || !Purposes.Contains(P.Use) || FVector::DistSquared2D(Piece->GetActorLocation(), Feet) > FMath::Square(600.))
		{
			continue;
		}
		const FVector At = Nearest(*Piece, Feet);
		const float D = float(FVector::Dist2D(At, Feet)), F = Ahead(A, Feet, D > 25.f ? At : Piece->GetActorTransform().TransformPosition(Box(*Piece).GetCenter()));
		const float S = (D + 30.f) * (1.7f - 0.7f * F);
		if (D > Arm || F < 0.3f || FMath::Abs(At.Z - Feet.Z) > 170. || D > Person || S >= Score)
		{
			continue;
		}
		// not through a wall
		FHitResult H;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(DHUsePiece), false, &A);
		if (GetWorld()->LineTraceSingleByChannel(H, A.GetActorLocation() + FVector(0, 0, 30.f), At, ECC_Visibility, Q) && H.GetActor() != Piece && FVector::DistSquared(H.ImpactPoint, At) > FMath::Square(18.) && !Cast<ADHFurniture>(H.GetActor()))
		{
			continue;
		}
		Score = S;
		Found = &P;
	}
	const auto Wish = [&](const FVector& At) { return float(FVector::Dist2D(At, Feet) + 40.) * (1.9f - Ahead(A, Feet, At)); };
	TArray<FDHSeatFound> Seats;
	if (Found)
	{
		Out.Piece = Found->Actor;
		Out.Use = Found->Use;
		SeatsOf(*Found, Feet, 420.f, Seats);
		if (Seats.IsEmpty() && Found->Use == EDHFurnitureUse::Desk)
		{
			// a table to work at with no chair of its own: one that has been put before it does as well
			FindSeats(Feet, 260.f, Seats);
			Seats.RemoveAll([Found](const FDHSeatFound& S) { return S.Kind == EDHSeatKind::Lie || FVector::Dist2D(Nearest(*Found->Actor, S.At), S.At) > 75.; });
		}
	}
	else if (Who >= 0)
	{
		// a free seat among people: whoever turns to the seat wants to sit down, whoever turns to the person wants to talk. On a bench in the
		// tram they are half a metre apart, so it is the way she faces that tells, and only then which of them is nearer
		const float Talk = Wish(Crowd->GetPeople()[Who].At);
		FindSeats(Feet, 200.f, Seats);
		Seats.RemoveAll([&](const FDHSeatFound& S) { return S.Kind == EDHSeatKind::Lie || Ahead(A, Feet, S.At) < 0.55f || Wish(S.At) > Talk * 1.1f; });
	}
	Seats.Sort([&](const FDHSeatFound& X, const FDHSeatFound& Y) { return Wish(X.At) < Wish(Y.At); });
	Out.bSeat = Seats.Num() > 0;
	if (Out.bSeat)
	{
		Out.Seat = Seats[0];
	}
	return Found || Out.bSeat;
}

bool UDHInteractSubsystem::UsePiece(const FSeen& Seen, ADHAvocet& A)
{
	if (Seen.bSeat && A.Rest->SitOn(Seen.Seat))
	{
		Going = Seen;
		return true;
	}
	const FPurpose* Do = Purposes.Find(Seen.Use);
	return Do && Seen.Piece.IsValid() && (*Do)(Seen.Piece.Get(), A);
}

bool UDHInteractSubsystem::HandleUseKey()
{
	ADHAvocet* A = Her();
	if (!A)
	{
		return false;
	}
	FDHUse Use;
	if (Best(Use) && Use.Do && Use.Do())
	{
		Since = 1.f;
		return true;
	}
	FSeen Seen;
	return A->GetCharacterMovement()->IsMovingOnGround() && BestPiece(*A, DHInteractLocal::FeetOf(*A), Seen) && UsePiece(Seen, *A);
}

void UDHInteractSubsystem::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (Going.bSeat)
	{
		ADHAvocet* A = FDHState::OnFoot(this);
		if (!A || !A->Rest->IsResting())
		{
			Going = FSeen();
		}
		else if (A->Rest->IsSettled())
		{
			// she sits: now for what she came for
			const FSeen Done = Going;
			Going = FSeen();
			const FPurpose* Do = Purposes.Find(Done.Use);
			if (Do && Done.Piece.IsValid())
			{
				(*Do)(Done.Piece.Get(), *A);
			}
		}
	}
	Since += DeltaSeconds;
	if (Since < 0.1f)
	{
		return;
	}
	Since = 0.f;
	Pieces.RemoveAll([](const FPiece& P) { return !P.Actor.IsValid(); });
	FDHUse Use;
	bHolds = Best(Use);
	What = Use.What;
	About = Use.About;
	bTells = Use.bTells;
	const ADHAvocet* A = bHolds ? nullptr : Her();
	const UDHCrowdSubsystem* Crowd = A ? GetWorld()->GetSubsystem<UDHCrowdSubsystem>() : nullptr;
	if (Crowd && Crowd->GetInReach() >= 0)
	{
		FSeen Seen;
		bHolds = BestPiece(*A, DHInteractLocal::FeetOf(*A), Seen);
	}
}

void UDHInteractSubsystem::OnHud(AHUD* Hud, UCanvas* Canvas)
{
	if (!Hud || !Canvas || Hud->GetWorld() != GetWorld() || What.IsEmpty() || !Her())
	{
		return;
	}
	const UDHMissionSubsystem* Work = UDHMissionSubsystem::Get(this);
	const UDHBoutiqueSubsystem* Shop = UDHBoutiqueSubsystem::Get(this);
	if ((Work && Work->HasPrompt()) || (Shop && Shop->HasPrompt()))
	{
		return;
	}
	if (!bTells)
	{
		DHCombatDraw::Prompt(Canvas, FDHKeys::Label(EDHAct::Use), What, About);
		return;
	}
	// the same line at the same height, only there is no key to press
	const float K = FMath::Max(Canvas->SizeY / 900.f, 0.5f), Gap = 9.f * K;
	const FSlateFontInfo Bold = DHCombatDraw::Type("Bold", 12 * K), Plain = DHCombatDraw::Type("Regular", 10 * K);
	const FVector2D A = DHCombatDraw::Measure(What, Bold), B = DHCombatDraw::Measure(About, Plain);
	const float X = (Canvas->SizeX - float(A.X + B.X) - Gap) * 0.5f, Mid = Canvas->SizeY * 0.80f + 11.f * K;
	DHCombatDraw::Write(Canvas, FVector2D(X, Mid - A.Y * 0.5), What, Bold, DHCombatDraw::Paper(), 0.f, 1.2f * K);
	DHCombatDraw::Write(Canvas, FVector2D(X + A.X + Gap, Mid - B.Y * 0.5), About, Plain, DHCombatDraw::Paper(0.72f), 0.f, 1.2f * K);
}

AActor* UDHInteractSubsystem::TestPiece(FName Id, FVector At, float Yaw)
{
	const FDHFurnitureDef* Def = FDHFurnitureList::Find(Id);
	ADHFurniture* P = Def ? GetWorld()->SpawnActor<ADHFurniture>(At, FRotator(0.f, Yaw, 0.f)) : nullptr;
	if (P)
	{
		P->Become(*Def, NAME_None, FGuid::NewGuid());
		AddPiece(P);
	}
	return P;
}

FString UDHInteractSubsystem::Report() const
{
	const ADHAvocet* A = Her();
	FSeen Seen;
	FDHUse Use;
	const bool bUse = Best(Use), bPiece = A && !bUse && BestPiece(*A, DHInteractLocal::FeetOf(*A), Seen);
	TArray<FDHSeatFound> Seats;
	if (A)
	{
		FindSeats(DHInteractLocal::FeetOf(*A), 230.f, Seats);
	}
	return FString::Printf(TEXT("%d fixed, %d asked, %d pieces, %d seats near; now: %s%s use %d seat %d%s%s"), Fixed.Num(), Asked.Num(), Pieces.Num(), Seats.Num(), bUse ? *Use.What.ToString() : TEXT("no line"), bPiece ? *FString::Printf(TEXT(", %s"), *GetNameSafe(Seen.Piece.Get())) : TEXT(""),
		int32(Seen.Use), Seen.bSeat ? Seen.Seat.Index : -1, bMuted ? TEXT(", muted") : TEXT(""), FDHState::HasKeysElsewhere(this) ? TEXT(", keys elsewhere") : TEXT(""));
}
