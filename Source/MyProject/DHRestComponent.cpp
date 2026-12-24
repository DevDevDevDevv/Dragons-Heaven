#include "DHRestComponent.h"

#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/PrimitiveComponent.h"
#include "DHArmsComponent.h"
#include "DHCityData.h"
#include "DHCombatComponent.h"
#include "DHCrowdSubsystem.h"
#include "DHHoverVehicle.h"
#include "DHInteract.h"
#include "DHKeys.h"
#include "DHMech.h"
#include "DHTram.h"
#include "DHVitalsComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"

namespace DHRest
{
	/** The numbers the clips were drawn for, cm: see ArtCollection/Tools/av_rest.py. */
	constexpr float SeatBack = 60.f, SeatHigh = 46.f, WallBack = 34.f, RailAhead = 42.f, RailHigh = 102.f;
	/** How far back from a seat's front edge she sits. */
	constexpr float Deep = 23.f;
	constexpr float Pace = 165.f;
	/** Lying, her hips are this much nearer to the pillow than the middle of the bed. */
	constexpr float Pillow = 13.f;
	static const float Bench[] = {0.f, 20.f, -20.f}, Stool[] = {0.f, 40.f, -40.f, 75.f, -75.f, 105.f, -105.f, 140.f, -140.f, 180.f};
}

UDHRestComponent::UDHRestComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}

ACharacter* UDHRestComponent::Body() const
{
	return Cast<ACharacter>(GetOwner());
}

void UDHRestComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	Finish();
	Super::EndPlay(Reason);
}

const TCHAR* UDHRestComponent::Family() const
{
	switch (Place.Kind)
	{
	case EDHRest::Seat: return TEXT("Sit");
	case EDHRest::Wall: return TEXT("Wall");
	case EDHRest::Rail: return TEXT("Rail");
	default: return TEXT("Stand");
	}
}

int32 UDHRestComponent::Poses() const
{
	return Place.Kind == EDHRest::Seat ? 4 : 2;
}

void UDHRestComponent::Play(const TCHAR* Name, bool bLoop, float Over, float From)
{
	const TObjectPtr<UAnimSequence>* Clip = Clips.Find(FName(*FString::Printf(TEXT("%s_%s"), Family(), Name)));
	if (!Clip || !*Clip)
	{
		return;
	}
	Pose.Clip[1] = Pose.Clip[0];
	Pose.Time[1] = Pose.Time[0];
	Pose.bLoop[1] = Pose.bLoop[0];
	Speed[1] = Speed[0];
	Pose.Clip[0] = *Clip;
	Pose.bLoop[0] = bLoop;
	Pose.Time[0] = From;
	Speed[0] = 1.f;
	Pose.Cross = Pose.Clip[1] && Over > 0.f ? 0.f : 1.f;
	CrossSpeed = Over > 0.f ? 1.f / Over : 100.f;
}

// ---------------------------------------------------------------------------------------------- finding something
bool UDHRestComponent::Free(const FVector& From, const FVector& To) const
{
	// at the height of her knees and of her chest: over a kerb she steps
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHRestWay), false, GetOwner());
	FHitResult H;
	for (const float Up : {62.f, 120.f})
	{
		if (GetWorld()->SweepSingleByChannel(H, From + FVector(0, 0, Up), To + FVector(0, 0, Up), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(22.f), Q))
		{
			return false;
		}
	}
	return true;
}

bool UDHRestComponent::Fits(FVector& Feet) const
{
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHRestFit), false, GetOwner());
	FHitResult H;
	if (!GetWorld()->LineTraceSingleByChannel(H, Feet + FVector(0, 0, 60.f), Feet - FVector(0, 0, 70.f), ECC_Pawn, Q) || H.bStartPenetrating || H.ImpactNormal.Z < 0.85f)
	{
		return false;
	}
	Feet = H.ImpactPoint;
	const FCollisionShape Shape = FCollisionShape::MakeCapsule(31.f, 72.f);
	return !GetWorld()->OverlapBlockingTestByChannel(Feet + FVector(0, 0, 90.f), FQuat::Identity, ECC_Pawn, Shape, Q);
}

bool UDHRestComponent::Way(FPlace& P) const
{
	const ACharacter* C = Body();
	const FVector From = C->GetActorLocation() - FVector(0, 0, C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	P.bVia = false;
	if (FMath::Abs(From.Z - P.Stand.Z) > 40.)
	{
		// up on a terrace or down below it
		return false;
	}
	if (Free(From, P.Stand))
	{
		return true;
	}
	// round one end of it
	const FVector Ahead = FRotator(0, P.Yaw, 0).Vector(), Right(-Ahead.Y, Ahead.X, 0.);
	const float S = ((From - P.Stand) | Right) < 0. ? -1.f : 1.f;
	for (const float Side : {S * 110.f, S * 170.f, -S * 110.f, -S * 170.f})
	{
		FVector Via = P.Stand + Right * Side;
		if (FVector::Dist2D(From, Via) < 380. && Fits(Via) && Free(Via, P.Stand) && Free(From, Via))
		{
			P.bVia = true;
			P.Via = Via;
			return true;
		}
	}
	return false;
}

bool UDHRestComponent::Before(const FVector& At, float Yaw, float Height, TArrayView<const float> Turns, bool bStool, FPlace& Out) const
{
	for (const float Off : Turns)
	{
		for (const float Back : {DHRest::SeatBack, DHRest::SeatBack + 7.f, DHRest::SeatBack - 7.f})
		{
			FPlace P;
			P.Kind = EDHRest::Seat;
			P.Yaw = Yaw + Off;
			P.Seat = At;
			P.Stand = At + FRotator(0, P.Yaw, 0).Vector() * Back;
			if (!Fits(P.Stand) || FMath::Abs(P.Stand.Z - At.Z) > 25. || !Way(P))
			{
				continue;
			}
			P.Swivel = bStool ? -Off : 0.f;
			P.Hips = FVector(DHRest::SeatBack - Back, 0., At.Z + Height - P.Stand.Z - DHRest::SeatHigh);
			Out = P;
			return true;
		}
	}
	return false;
}

bool UDHRestComponent::Before(const FDHSeatFound& S, FPlace& Out) const
{
	bool bFound = false;
	if (S.Kind == EDHSeatKind::Lie)
	{
		// at the long side that is nearer to her, unless there is no room there
		const FVector Feet = GetOwner()->GetActorLocation(), Head = -FRotator(0, S.Yaw, 0).Vector();
		int32 First = 0;
		double Near = MAX_dbl;
		for (int32 K = 0; K < 2; ++K)
		{
			const double D = FVector::DistSquared2D(S.At + FRotator(0, S.Yaw + (K ? -90.f : 90.f), 0).Vector() * S.Side[K], Feet);
			if (D < Near)
			{
				Near = D;
				First = K;
			}
		}
		for (int32 N = 0; N < 2 && !bFound; ++N)
		{
			const int32 K = N ? 1 - First : First;
			const float Out90 = S.Yaw + (K ? -90.f : 90.f), In = FMath::Max(S.Side[K] - DHRest::Deep, 0.f);
			const FVector Edge = S.At + FRotator(0, Out90, 0).Vector() * In + Head * DHRest::Pillow;
			const float Straight[] = {0.f};
			if (Before(Edge, Out90, S.Height, Straight, false, Out))
			{
				bFound = Out.bBed = true;
				Out.Deeper = In;
				Out.bHeadLeft = K == 0 ? false : true;
			}
		}
	}
	else if (S.Kind == EDHSeatKind::Stool)
	{
		bFound = Before(S.At, S.Yaw, S.Height, DHRest::Stool, true, Out);
	}
	else
	{
		// from the front; a chair pushed up to a table is got onto from the side
		bFound = Before(S.At, S.Yaw, S.Height, DHRest::Bench, false, Out) || (!S.Base.IsValid() && Before(S.At, S.Yaw, S.Height, TArrayView<const float>(DHRest::Stool).Slice(3, 4), true, Out));
	}
	if (bFound && S.Base.IsValid())
	{
		Out.Base = S.Base;
		Out.Was = S.Base->GetComponentTransform();
		Out.Tram = S.Index;
	}
	return bFound;
}

bool UDHRestComponent::FindSeat(FPlace& Out) const
{
	const UDHCrowdSubsystem* Crowd = GetWorld()->GetSubsystem<UDHCrowdSubsystem>();
	const UDHCityData* City = Crowd ? Crowd->GetCity() : nullptr;
	const ACharacter* C = Body();
	if (!C)
	{
		return false;
	}
	const FVector Feet = C->GetActorLocation() - FVector(0, 0, C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	const FVector Look = C->GetActorForwardVector();
	const auto Score = [&](const FVector& At) { return float(FVector::Dist2D(At, Feet) * (1.7 - 0.7 * ((At - Feet).GetSafeNormal2D() | Look))); };
	// the city's own benches count from 0 up, what has been put up since and the seats of the tram from -1 down
	TArray<TPair<float, int32>, TInlineAllocator<16>> Found;
	for (int32 I = 0; City && I < City->Spots.Num(); ++I)
	{
		const FDHCitySpot& S = City->Spots[I];
		if ((S.Kind != EDHSpot::Sit && S.Kind != EDHSpot::Stool) || FMath::Abs(S.At.Z - Feet.Z) > 90. || FVector::DistSquared2D(S.At, Feet) > FMath::Square(Reach))
		{
			continue;
		}
		if (!Crowd->IsSpotTaken(I))
		{
			Found.Add({Score(S.At), I});
		}
	}
	TArray<FDHSeatFound> Others;
	if (const UDHInteractSubsystem* Things = UDHInteractSubsystem::Get(this))
	{
		Things->FindSeats(Feet, Reach, Others);
	}
	for (int32 I = 0; I < Others.Num(); ++I)
	{
		if (Others[I].Kind != EDHSeatKind::Lie)
		{
			Found.Add({Score(Others[I].At), -1 - I});
		}
	}
	Found.Sort();
	for (const TPair<float, int32>& F : Found)
	{
		if (F.Value < 0)
		{
			if (Before(Others[-1 - F.Value], Out))
			{
				return true;
			}
			continue;
		}
		const FDHCitySpot& S = City->Spots[F.Value];
		const bool bStool = S.Kind == EDHSpot::Stool;
		if (Before(S.At, S.Yaw, S.Seat, bStool ? TArrayView<const float>(DHRest::Stool) : TArrayView<const float>(DHRest::Bench), bStool, Out))
		{
			Out.Spot = F.Value;
			return true;
		}
	}
	return false;
}

bool UDHRestComponent::FindShape(FPlace& Out) const
{
	const ACharacter* C = Body();
	const FVector Feet = C->GetActorLocation() - FVector(0, 0, C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHRestFeel), false, GetOwner());
	const auto Line = [&](FHitResult& H, const FVector& A, const FVector& B)
	{
		// only what stands still, and what one would lean on: no people, no machines
		return GetWorld()->LineTraceSingleByChannel(H, A, B, ECC_Visibility, Q) && !H.bStartPenetrating && H.GetComponent() && H.GetComponent()->Mobility != EComponentMobility::Movable;
	};
	const auto Up = [](float Z) { return FVector(0, 0, Z); };
	for (const float Turn : {0.f, 25.f, -25.f, 55.f, -55.f, 90.f, -90.f, 135.f, -135.f, 180.f})
	{
		const FVector Dir = FRotator(0, C->GetActorRotation().Yaw + Turn, 0).Vector();
		const float Far = Turn == 0.f ? 170.f : FMath::Abs(Turn) < 90.f ? 140.f : 105.f;
		FHitResult Low, Mid, High, Top;
		// ---- a ledge to sit on
		for (float D = 40.f; D < Far; D += 14.f)
		{
			if (!Line(Top, Feet + Dir * D + Up(96.f), Feet + Dir * D + Up(14.f)))
			{
				continue;
			}
			const float H = Top.ImpactPoint.Z - Feet.Z;
			if (H < 33.f || H > 62.f || Top.ImpactNormal.Z < 0.96f || !Line(Low, Feet + Up(H - 7.f), Feet + Dir * (D + 30.f) + Up(H - 7.f)))
			{
				break;
			}
			const FVector N = FVector(Low.ImpactNormal.X, Low.ImpactNormal.Y, 0.).GetSafeNormal(), S(-N.Y, N.X, 0.), Edge(Low.ImpactPoint.X, Low.ImpactPoint.Y, Top.ImpactPoint.Z);
			bool bWide = !N.IsNearlyZero();
			for (const FVector& At : {Edge - N * 34.f, Edge - N * 12.f + S * 20.f, Edge - N * 12.f - S * 20.f})
			{
				FHitResult Flat;
				bWide = bWide && Line(Flat, At + Up(45.f), At - Up(12.f)) && FMath::Abs(Flat.ImpactPoint.Z - Edge.Z) < 4.;
			}
			const FVector Seat = Edge - N * DHRest::Deep;
			if (!bWide || GetWorld()->OverlapBlockingTestByChannel(Seat + Up(62.f), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(20.f, 48.f), Q))
			{
				break;
			}
			FPlace P;
			P.Kind = EDHRest::Seat;
			P.Yaw = N.Rotation().Yaw;
			P.Seat = Seat;
			P.Stand = Edge + N * 37.f;
			if (Fits(P.Stand) && FMath::Abs(P.Stand.Z - Feet.Z) < 30. && Way(P))
			{
				P.Hips = FVector(DHRest::SeatBack - DHRest::Deep - 37.f, 0., Edge.Z - P.Stand.Z - DHRest::SeatHigh);
				Out = P;
				return true;
			}
			break;
		}
		// ---- a railing: something at the height of her hips and nothing at that of her face
		const bool bMid = Line(Mid, Feet + Up(84.f), Feet + Dir * Far + Up(84.f)), bHigh = Line(High, Feet + Up(142.f), Feet + Dir * (Far + 30.f) + Up(142.f));
		if (!bMid || FMath::Abs(Mid.ImpactNormal.Z) > 0.3f)
		{
			continue;
		}
		const FVector N = FVector(Mid.ImpactNormal.X, Mid.ImpactNormal.Y, 0.).GetSafeNormal(), S(-N.Y, N.X, 0.);
		if (!bHigh || High.Distance > Mid.Distance + 45.f)
		{
			bool bEven = true;
			float Height = 0.f;
			for (const float Side : {0.f, 24.f, -24.f})
			{
				const FVector At = Mid.ImpactPoint - N * 3.f + S * Side;
				bEven = bEven && Line(Top, FVector(At.X, At.Y, Feet.Z + 134.f), FVector(At.X, At.Y, Feet.Z + 80.f)) && (Side == 0.f || FMath::Abs(Top.ImpactPoint.Z - Height) < 4.f);
				Height = Side == 0.f ? Top.ImpactPoint.Z : Height;
			}
			FPlace P;
			P.Kind = EDHRest::Rail;
			P.Yaw = (-N).Rotation().Yaw;
			P.Stand = Mid.ImpactPoint + N * (DHRest::RailAhead - 5.f);
			P.Stand.Z = Feet.Z;
			if (bEven && Fits(P.Stand) && Way(P))
			{
				P.Arms = Height - P.Stand.Z - DHRest::RailHigh;
				if (P.Arms > -19.f && P.Arms < 17.f)
				{
					Out = P;
					return true;
				}
			}
			continue;
		}
		// ---- a wall, flat from her heels to her shoulders
		bool bFlat = true;
		for (const FVector& At : {Up(42.f), Up(105.f) + S * 24.f, Up(105.f) - S * 24.f, Up(148.f) + S * 14.f, Up(148.f) - S * 14.f})
		{
			FHitResult Hit;
			const FVector On(Mid.ImpactPoint.X, Mid.ImpactPoint.Y, Feet.Z);
			bFlat = bFlat && Line(Hit, On + At + N * 30.f, On + At - N * 12.f) && FMath::Abs(Hit.Distance - 30.f) < 7.f;
		}
		FPlace P;
		P.Kind = EDHRest::Wall;
		P.Yaw = N.Rotation().Yaw;
		P.Stand = Mid.ImpactPoint + N * (DHRest::WallBack + 1.f);
		P.Stand.Z = Feet.Z;
		if (bFlat && Fits(P.Stand) && Way(P))
		{
			Out = P;
			return true;
		}
	}
	return false;
}

bool UDHRestComponent::Settle(bool bStand)
{
	ACharacter* C = Body();
	if (Phase != EPhase::None || !C || !C->GetCharacterMovement()->IsMovingOnGround() || !Clips.Num())
	{
		return false;
	}
	const UDHTramLine* Trams = GetWorld()->GetSubsystem<UDHTramLine>();
	// in a carriage there are its seats and nothing else: walls and rails there do not stand still
	const bool bAboard = Trams && Trams->GetRidden();
	FPlace P;
	if (!FindSeat(P) && (bAboard || !FindShape(P)))
	{
		if (bAboard || !bStand || C->GetVelocity().SizeSquared2D() > 900.f)
		{
			return false;
		}
		P.Kind = EDHRest::Stand;
		P.Stand = C->GetActorLocation() - FVector(0, 0, C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
		P.Yaw = C->GetActorRotation().Yaw;
	}
	Take(P);
	return true;
}

bool UDHRestComponent::SitOn(const FDHSeatFound& Seat)
{
	const ACharacter* C = Body();
	FPlace P;
	if (Phase != EPhase::None || !C || !C->GetCharacterMovement()->IsMovingOnGround() || !Clips.Num() || !Before(Seat, P))
	{
		return false;
	}
	Take(P);
	return true;
}

/** From here on she is on her way there. */
void UDHRestComponent::Take(const FPlace& P)
{
	Place = P;
	bAsleep = false;
	Pose = FDHRestPose();
	Pose.Hips = P.Hips;
	Pose.Arms = P.Arms;
	Share = Turned = 0.f;
	bView = false;
	bPassed = !P.bVia;
	if (UDHCrowdSubsystem* Crowd = GetWorld()->GetSubsystem<UDHCrowdSubsystem>())
	{
		Crowd->KeepSpot(P.Spot);
		if (P.Base.IsValid())
		{
			Crowd->KeepTramSeat(Cast<ADHTram>(P.Base->GetOwner()), P.Tram);
		}
	}
	if (P.Base.IsValid())
	{
		// first the carriage moves, then she with it
		GetOwner()->AddTickPrerequisiteActor(P.Base->GetOwner());
	}
	if (UDHArmsComponent* Arms = GetOwner()->FindComponentByClass<UDHArmsComponent>(); Arms && Arms->GetDrawn() != INDEX_NONE)
	{
		Arms->Draw(INDEX_NONE);
	}
	const UDHVitalsComponent* V = GetOwner()->FindComponentByClass<UDHVitalsComponent>();
	LastHealth = V ? V->Health : 0.f;
	if (P.Kind == EDHRest::Stand)
	{
		Which = FMath::RandRange(0, 1);
		Play(Which ? TEXT("B") : TEXT("A"), true, 0.f);
		Begin(EPhase::Hold);
	}
	else
	{
		Begin(EPhase::Go);
	}
}

// ---------------------------------------------------------------------------------------------- settling and getting up
void UDHRestComponent::Begin(EPhase Next)
{
	ACharacter* C = Body();
	UCharacterMovementComponent* Mv = C ? C->GetCharacterMovement() : nullptr;
	Phase = Next;
	Clock = 0.f;
	if (!Mv)
	{
		return;
	}
	if (Next == EPhase::Turn)
	{
		Mv->StopMovementImmediately();
		Mv->bOrientRotationToMovement = false;
		FirstYaw = C->GetActorRotation().Yaw;
	}
	else if (Next == EPhase::In)
	{
		// from here on she is where the furniture has her: nothing pushes her about and she pushes nothing
		Mv->SetMovementMode(MOVE_None);
		if (Place.Base.IsValid())
		{
			// it is Carry that takes her along now, and the floor must not do it a second time when she gets up
			C->SetBase(static_cast<FMovementBaseInterfaceData*>(nullptr));
		}
		Play(TEXT("In"), false, 0.f);
	}
	else if (Next == EPhase::Hold)
	{
		NextPose = FMath::FRandRange(24.f, 45.f);
	}
}

void UDHRestComponent::Finish()
{
	if (Phase == EPhase::None)
	{
		return;
	}
	Phase = EPhase::None;
	Pose.Shuffle = 0.f;
	bAsleep = false;
	if (AActor* Carrier = Place.Base.IsValid() ? Place.Base->GetOwner() : nullptr)
	{
		GetOwner()->RemoveTickPrerequisiteActor(Carrier);
	}
	Place.Base = nullptr;
	if (UDHCrowdSubsystem* Crowd = GetWorld() ? GetWorld()->GetSubsystem<UDHCrowdSubsystem>() : nullptr)
	{
		Crowd->KeepSpot(-1);
		Crowd->KeepTramSeat(nullptr, -1);
	}
	if (ACharacter* C = Body())
	{
		UCharacterMovementComponent* Mv = C->GetCharacterMovement();
		Mv->bOrientRotationToMovement = true;
		if (Mv->MovementMode == MOVE_None)
		{
			Mv->SetMovementMode(MOVE_Walking);
		}
	}
}

void UDHRestComponent::Swing(float Angle)
{
	// she turns about the middle of the seat, not about her feet
	ACharacter* C = Body();
	const float Half = C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Arm = FVector(Place.Stand.X - Place.Seat.X, Place.Stand.Y - Place.Seat.Y, 0.);
	const FVector At = FVector(Place.Seat.X, Place.Seat.Y, Place.Stand.Z + Half + 2.f) + FRotator(0, Angle, 0).RotateVector(Arm);
	C->SetActorLocationAndRotation(At, FRotator(0, Place.Yaw + Angle, 0));
	Turned = Angle;
}

void UDHRestComponent::Rise(bool bAtOnce)
{
	if (Phase == EPhase::None)
	{
		return;
	}
	if (Phase == EPhase::Go || Phase == EPhase::Turn || Place.Kind == EDHRest::Stand)
	{
		Finish();
		return;
	}
	if (bAtOnce)
	{
		if (FMath::Abs(Turned) > 1.f)
		{
			Swing(0.f);
		}
		Finish();
		return;
	}
	if (Phase == EPhase::Back || Phase == EPhase::Out || Phase == EPhase::Up)
	{
		return;
	}
	if (Phase == EPhase::Lie || Phase == EPhase::Down)
	{
		// from lying she sits up first
		SitUp();
		return;
	}
	if (Phase == EPhase::In)
	{
		// halfway down she thinks better of it
		Speed[0] = -1.3f;
		Phase = EPhase::Out;
		Clock = 0.f;
		return;
	}
	Begin(FMath::Abs(Turned) > 1.f ? EPhase::Back : EPhase::Out);
	if (Phase == EPhase::Out)
	{
		const TObjectPtr<UAnimSequence>* In = Clips.Find(FName(*FString::Printf(TEXT("%s_In"), Family())));
		Play(TEXT("In"), false, Which == 0 ? 0.15f : 0.38f, In && *In ? (*In)->GetPlayLength() : 1.f);
		Speed[0] = -1.3f;
	}
}

bool UDHRestComponent::LieDown()
{
	const TCHAR* Name = Place.bHeadLeft ? TEXT("LieInL") : TEXT("LieInR");
	if (Phase != EPhase::Hold || !Place.bBed || !Clips.Contains(FName(*FString::Printf(TEXT("Sit_%s"), Name))))
	{
		return false;
	}
	Play(Name, false, 0.35f);
	Begin(EPhase::Down);
	return true;
}

void UDHRestComponent::SitUp()
{
	if (Phase != EPhase::Lie && Phase != EPhase::Down)
	{
		return;
	}
	if (Phase == EPhase::Lie)
	{
		const TCHAR* Name = Place.bHeadLeft ? TEXT("LieInL") : TEXT("LieInR");
		const TObjectPtr<UAnimSequence>* In = Clips.Find(FName(*FString::Printf(TEXT("Sit_%s"), Name)));
		Play(Name, false, 0.4f, In && *In ? (*In)->GetPlayLength() : 1.f);
	}
	Speed[0] = -1.1f;
	Begin(EPhase::Up);
}

/** The places she keeps to are the world's; when the carriage has moved on, they and she move with it, and the view turns with it. */
void UDHRestComponent::Carry(APlayerController* Player)
{
	const USceneComponent* B = Place.Base.Get();
	ACharacter* C = Body();
	if (!B || Phase == EPhase::None)
	{
		return;
	}
	const FTransform Now = B->GetComponentTransform(), Was = Place.Was;
	Place.Was = Now;
	const float Turn = FRotator::NormalizeAxis(float(Now.Rotator().Yaw - Was.Rotator().Yaw));
	const auto Moved = [&](const FVector& P) { return Now.TransformPosition(Was.InverseTransformPosition(P)); };
	Place.Stand = Moved(Place.Stand);
	Place.Seat = Moved(Place.Seat);
	Place.Via = Moved(Place.Via);
	Place.Yaw += Turn;
	FirstYaw += Turn;
	ViewYaw += Turn;
	ViewGoal += Turn;
	if (Phase != EPhase::Go && Phase != EPhase::Turn)
	{
		C->SetActorLocationAndRotation(Moved(C->GetActorLocation()), FRotator(0, C->GetActorRotation().Yaw + Turn, 0));
		if (FMath::Abs(Turn) > 1e-5f)
		{
			FRotator R = Player->GetControlRotation();
			R.Yaw += Turn;
			Player->SetControlRotation(R);
		}
	}
}

void UDHRestComponent::ChangePose(int32 Way)
{
	if (Phase != EPhase::Hold)
	{
		return;
	}
	const int32 N = Poses();
	Which = ((Which + Way) % N + N) % N;
	static const TCHAR* Names[4] = {TEXT("A"), TEXT("B"), TEXT("C"), TEXT("D")};
	Play(Names[Which], true, 0.85f, 0.f);
	NextPose = FMath::FRandRange(24.f, 45.f);
}

bool UDHRestComponent::Drive(APlayerController* Player, float Ahead, float Side, float Dt)
{
	ACharacter* C = Body();
	if (!C || !Player)
	{
		return false;
	}
	// ---- the clips run on, also while the last of them fades
	for (int32 I = 0; I < 2; ++I)
	{
		if (const UAnimSequence* A = Pose.Clip[I])
		{
			const float L = A->GetPlayLength();
			Pose.Time[I] = Pose.bLoop[I] ? FMath::Fmod(Pose.Time[I] + Dt * Speed[I], L) : FMath::Clamp(Pose.Time[I] + Dt * Speed[I], 0.f, L);
		}
	}
	Pose.Cross = FMath::Min(Pose.Cross + Dt * CrossSpeed, 1.f);
	Carry(Player);
	const bool bShown = Phase != EPhase::None && Phase != EPhase::Go && Phase != EPhase::Turn;
	Pose.Weight = FMath::FInterpConstantTo(Pose.Weight, bShown ? 1.f : 0.f, Dt, Place.Kind == EDHRest::Stand ? 2.4f : bShown ? 6.f : 4.5f);

	Pose.Seated = Phase == EPhase::In || Phase == EPhase::Out ? FMath::SmoothStep(0.12f, 0.9f, Pose.Clip[0] ? Pose.Time[0] / Pose.Clip[0]->GetPlayLength() : 1.f) : Phase == EPhase::None ? FMath::Min(Pose.Seated, 0.4f * Pose.Weight) : 1.f;

	if (Phase == EPhase::Down || Phase == EPhase::Lie || Phase == EPhase::Up)
	{
		// further in, onto the middle of the bed, while the legs come up
		const float K = Phase == EPhase::Lie || !Pose.Clip[0] ? 1.f : Pose.Time[0] / Pose.Clip[0]->GetPlayLength();
		Pose.Lying = FMath::SmoothStep(0.10f, 0.35f, K);
		Pose.Hips.X = -Place.Deeper * FMath::SmoothStep(0.25f, 0.9f, K);
	}
	else if (Phase != EPhase::None)
	{
		Pose.Lying = 0.f;
		Pose.Hips.X = Place.Hips.X;
	}
	if (UDHArmsComponent* Arms = C->FindComponentByClass<UDHArmsComponent>())
	{
		Arms->SetSeated(Place.Kind == EDHRest::Seat ? Pose.Seated * Pose.Weight : 0.f);
	}

	const bool bKey = FDHKeys::Hit(Player, EDHAct::Use);
	if (Phase == EPhase::None)
	{
		Share = FMath::FInterpTo(Share, 0.f, Dt, 6.f);
		if (!bKey)
		{
			return false;
		}
		// a machine that could be climbed into has the key first; people were asked before it came here
		bool bMachine = ADHMech::Claims(C, C->GetActorLocation() + FVector(1e6, 0, 0));
		for (TActorIterator<ADHHoverVehicle> It(GetWorld()); It && !bMachine; ++It)
		{
			bMachine = !It->GetController() && FVector::DistSquared(It->GetActorLocation(), C->GetActorLocation()) < FMath::Square(It->BoardDistance);
		}
		const UDHCombatComponent* Combat = C->FindComponentByClass<UDHCombatComponent>();
		if (bMachine || (Combat && !Combat->CanAct()) || !Settle())
		{
			return false;
		}
	}
	UCharacterMovementComponent* Mv = C->GetCharacterMovement();
	Clock += Dt;

	// ---- what gets her up
	const UDHVitalsComponent* V = C->FindComponentByClass<UDHVitalsComponent>();
	const UDHCombatComponent* Combat = C->FindComponentByClass<UDHCombatComponent>();
	if ((V && V->Health < LastHealth - 0.01f) || (Combat && !Combat->CanAct()))
	{
		Rise(true);
		return false;
	}
	LastHealth = V ? V->Health : 0.f;
	const bool bWay = Phase == EPhase::Go || Phase == EPhase::Turn;
	const bool bWish = FDHKeys::Hit(Player, EDHAct::Jump) || FDHKeys::Hit(Player, EDHAct::Dodge) || FDHKeys::Hit(Player, EDHAct::Strike) || FDHKeys::Hit(Player, EDHAct::Heavy) || FDHKeys::Hit(Player, EDHAct::Guard)
		|| FDHKeys::Hit(Player, EDHAct::Aim) || FDHKeys::Hit(Player, EDHAct::Slot2) || FDHKeys::Hit(Player, EDHAct::Slot3) || FDHKeys::Hit(Player, EDHAct::Slot4) || FDHKeys::Hit(Player, EDHAct::Slot5) || FDHKeys::Hit(Player, EDHAct::Sprint);
	// right after the key she may still be running: only a key pressed anew turns her away
	const bool bSteps = FDHKeys::Hit(Player, EDHAct::Forward) || FDHKeys::Hit(Player, EDHAct::Back) || (Clock > 0.6f && FMath::Abs(Ahead) > 0.5f);
	const bool bSides = FDHKeys::Hit(Player, EDHAct::Left) || FDHKeys::Hit(Player, EDHAct::Right);
	if (bAsleep)
	{
		// nothing the keys say reaches her
	}
	else if (Phase == EPhase::Hold && Place.Kind != EDHRest::Stand && bSides)
	{
		ChangePose(FDHKeys::Hit(Player, EDHAct::Right) ? 1 : -1);
	}
	else if (bWish || bSteps || (bKey && Clock > 0.3f) || (bSides && (bWay || Place.Kind == EDHRest::Stand)))
	{
		Rise();
		if (Phase == EPhase::None)
		{
			return false;
		}
	}

	if (Phase == EPhase::Turn && (Place.Kind == EDHRest::Wall || Place.Base.IsValid()) && Clock <= Dt * 1.5f)
	{
		// with her back to a wall or to a window there is no room for the view behind her
		const float Off = FMath::FindDeltaAngleDegrees(Place.Yaw, static_cast<float>(Player->GetControlRotation().Yaw));
		bView = FMath::Abs(Off) < 125.f;
		ViewYaw = Player->GetControlRotation().Yaw;
		const float Round = Place.Base.IsValid() ? 116.f : 146.f;
		ViewGoal = Place.Yaw + (Off < 0.f ? -Round : Round);
	}
	if (bView)
	{
		FRotator R = Player->GetControlRotation();
		const float Left = FMath::FindDeltaAngleDegrees(ViewYaw, ViewGoal);
		if (FMath::Abs(FMath::FindDeltaAngleDegrees(static_cast<float>(R.Yaw), ViewYaw)) > 1.f || FMath::Abs(Left) < 1.f || Phase == EPhase::Out)
		{
			bView = false;
		}
		else
		{
			ViewYaw += FMath::Sign(Left) * FMath::Min(FMath::Abs(Left), FMath::Clamp(FMath::Abs(Left) * 3.2f, 12.f, 170.f) * Dt);
			R.Yaw = ViewYaw;
			Player->SetControlRotation(R);
		}
	}

	const float Half = C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Feet = C->GetActorLocation() - FVector(0, 0, Half);
	switch (Phase)
	{
	case EPhase::Go:
	{
		const FVector Goal = bPassed ? Place.Stand : Place.Via;
		const FVector To = FVector(Goal.X - Feet.X, Goal.Y - Feet.Y, 0.);
		const float D = To.Size();
		if (!bPassed && D < 34.f)
		{
			bPassed = true;
			break;
		}
		if (D < 16.f || (D < 42.f && Clock > 2.5f))
		{
			Begin(EPhase::Turn);
			break;
		}
		if (Clock > 5.f)
		{
			Finish();
			return false;
		}
		Mv->MaxWalkSpeed = FMath::Min(Mv->MaxWalkSpeed, FMath::Max(DHRest::Pace, C->GetVelocity().Size2D() - 900.f * Dt));
		C->AddMovementInput(To / FMath::Max(D, 1.f), FMath::Clamp(D / 45.f, 0.55f, 1.f));
		break;
	}
	case EPhase::Turn:
	case EPhase::In:
	{
		// the last steps: round onto her place while the feet keep moving, and down before the turn is quite over
		const float Left = FMath::FindDeltaAngleDegrees(static_cast<float>(C->GetActorRotation().Yaw), Place.Yaw);
		const float Whole = FMath::Abs(FMath::FindDeltaAngleDegrees(FirstYaw, Place.Yaw));
		const float Rate = FMath::Clamp(FMath::Abs(Left) * 5.f, 40.f, 330.f);
		const FRotator R(0, C->GetActorRotation().Yaw + FMath::Clamp(Left, -Rate * Dt, Rate * Dt), 0);
		const FVector Goal(Place.Stand.X, Place.Stand.Y, Phase == EPhase::In ? Place.Stand.Z + Half + 2.f : C->GetActorLocation().Z);
		C->SetActorLocationAndRotation(FMath::VInterpConstantTo(C->GetActorLocation(), Goal, Dt, 60.f), R);
		Pose.Shuffle = FMath::FInterpTo(Pose.Shuffle, FMath::Clamp((FMath::Abs(Left) - 12.f) / 40.f, 0.f, 1.f) * (Phase == EPhase::Turn && Whole > 25.f ? 1.f : 0.f), Dt, 12.f);
		if (Phase == EPhase::Turn && (FMath::Abs(Left) < 14.f || Clock > 1.6f))
		{
			Begin(EPhase::In);
		}
		else if (Phase == EPhase::In)
		{
			Share = Pose.Clip[0] ? Pose.Time[0] / Pose.Clip[0]->GetPlayLength() : 1.f;
			if (!Pose.Clip[0] || Share >= 0.999f)
			{
				C->SetActorLocationAndRotation(FVector(Goal), FRotator(0, Place.Yaw, 0));
				Which = 0;
				Play(TEXT("A"), true, 0.3f);
				Begin(EPhase::Hold);
				// not always the same way of sitting
				NextPose = FMath::FRand() < 0.65f ? 0.4f : NextPose;
			}
		}
		break;
	}
	case EPhase::Hold:
		Share = FMath::FInterpTo(Share, 1.f, Dt, 5.f);
		if (Place.Kind == EDHRest::Seat && FMath::Abs(Place.Swivel - Turned) > 0.1f)
		{
			Swing(FMath::FInterpConstantTo(Turned, Place.Swivel, Dt, FMath::Clamp(FMath::Abs(Place.Swivel - Turned) * 4.f, 14.f, 120.f)));
		}
		if ((NextPose -= Dt) < 0.f)
		{
			ChangePose(FMath::RandRange(1, Poses() - 1));
		}
		break;
	case EPhase::Back:
		Swing(FMath::FInterpConstantTo(Turned, 0.f, Dt, FMath::Clamp(FMath::Abs(Turned) * 5.f, 25.f, 190.f)));
		if (FMath::Abs(Turned) < 2.f)
		{
			Swing(0.f);
			Phase = EPhase::Hold;
			Rise();
		}
		break;
	case EPhase::Out:
	{
		const float L = Pose.Clip[0] ? Pose.Clip[0]->GetPlayLength() : 1.f;
		Share = FMath::Min(Share, Pose.Time[0] / L);
		// on her feet again: the rest of the straightening up goes into her first step
		if (Pose.Time[0] <= L * (FMath::Abs(Ahead) + FMath::Abs(Side) > 0.4f ? 0.34f : 0.05f))
		{
			Finish();
			return false;
		}
		break;
	}
	case EPhase::Down:
		if (!Pose.Clip[0] || Pose.Time[0] >= Pose.Clip[0]->GetPlayLength() * 0.999f)
		{
			Play(Place.bHeadLeft ? TEXT("LieL") : TEXT("LieR"), true, 0.3f);
			Begin(EPhase::Lie);
		}
		break;
	case EPhase::Up:
		if (!Pose.Clip[0] || Pose.Time[0] <= 0.02f)
		{
			Which = 0;
			Play(TEXT("A"), true, 0.3f);
			Begin(EPhase::Hold);
		}
		break;
	default:
		break;
	}
	return Phase != EPhase::None;
}

FString UDHRestComponent::Report() const
{
	static const TCHAR* Phases[] = {TEXT("none"), TEXT("going"), TEXT("turning"), TEXT("settling"), TEXT("settled"), TEXT("turning back"), TEXT("rising"), TEXT("lying down"), TEXT("lying"), TEXT("sitting up")};
	static const TCHAR* Kinds[] = {TEXT("nothing"), TEXT("seat"), TEXT("wall"), TEXT("rail"), TEXT("standing")};
	const FVector At = GetOwner()->GetActorLocation();
	return FString::Printf(TEXT("%s on %s, pose %d, spot %d, tram %d, bed %d, hips %.0f %.0f, arms %.0f, swivel %.0f, off by %.1f cm and %.1f deg"), Phases[int32(Phase)], Kinds[int32(Place.Kind)], Which, Place.Spot, Place.Base.IsValid() ? Place.Tram : -1, Place.bBed ? 1 : 0, Pose.Hips.X, Pose.Hips.Z, Place.Arms, Place.Swivel,
		FVector::Dist2D(At, Place.Stand), FMath::FindDeltaAngleDegrees(static_cast<float>(GetOwner()->GetActorRotation().Yaw), Place.Yaw));
}
