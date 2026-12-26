#include "DHConvoys.h"

#include "Animation/AnimInstance.h"
#include "Components/SkeletalMeshComponent.h"
#include "DHAvocetAnimInstance.h"
#include "DHBlast.h"
#include "DHDust.h"
#include "DHEngine.h"
#include "DHEncounters.h"
#include "DHFactions.h"
#include "DHHealthComponent.h"
#include "DHHoverBrain.h"
#include "DHHoverMovementComponent.h"
#include "DHHoverVehicle.h"
#include "DHMapSubsystem.h"
#include "DHSky.h"
#include "DHTitleSubsystem.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"

DEFINE_LOG_CATEGORY_STATIC(LogDHConvoys, Log, All);

namespace DHConvoyLocal
{
	/** Metres: closer than this the machines are real ones, further than that they are drawn again; drawn at all, and raising dust. */
	constexpr double Real = 330., Drawn = 440., Seen = 2500., Dust = 5600.;
	/** How far off a band that has been struck still goes after whoever it was, cm. */
	constexpr float Hunt = 50000.f;
	constexpr double TrackStep = 4.;
	/** The city lies in the way of nobody: metres from its middle. */
	constexpr double City = 690.;
	/** The land ends here. */
	constexpr double Edge = 3650.;
}

// ---------------------------------------------------------------------------------------------- one that is only looked at
ADHFarRider::ADHFarRider()
{
	PrimaryActorTick.bCanEverTick = false;
	Machine_ = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Machine"));
	SetRootComponent(Machine_);
	Rider = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Rider"));
	Rider->SetupAttachment(Machine_);
	for (USkeletalMeshComponent* M : {Machine_.Get(), Rider.Get()})
	{
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		M->SetGenerateOverlapEvents(false);
		M->SetCanEverAffectNavigation(false);
		M->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
		M->bEnableUpdateRateOptimizations = true;
	}
}

void ADHFarRider::Dress(UClass* Machine, USkeletalMesh* Who, const UWorld* W)
{
	const ADHHoverVehicle* Like = Machine ? Cast<ADHHoverVehicle>(Machine->GetDefaultObject()) : nullptr;
	if (!Like)
	{
		return;
	}
	const auto Paint = [](USkeletalMeshComponent* To, const USkeletalMeshComponent* From)
	{
		To->SetRenderCustomDepth(From->bRenderCustomDepth);
		To->SetCustomDepthStencilValue(From->CustomDepthStencilValue);
	};
	Machine_->SetSkeletalMeshAsset(Like->Mesh->GetSkeletalMeshAsset());
	Paint(Machine_, Like->Mesh);
	// its pipes glow and burn from afar; the lamps only come with the real one
	if (UDHEngineComponent* E = FindComponentByClass<UDHEngineComponent>() ? nullptr : UDHEngineComponent::Fit(this, FName(*Like->DisplayName.BuildSourceString()), Machine_, false))
	{
		E->Alone(0.7f);
	}
	// the mesh hangs below the middle of the body, as in the real one
	High = Like->Hover->RideHeight * 0.96f - (Like->Hover->LiftPoints.Num() ? float(Like->Hover->LiftPoints[0].Z) : 0.f) + float(Like->Mesh->GetRelativeLocation().Z);
	const ACharacter* Model = UDHForceSubsystem::ModelOf(W);
	const USkeletalMeshComponent* M = Model ? Model->GetMesh() : nullptr;
	Rider->SetVisibility(M && Who && !Like->SeatBone.IsNone());
	if (!Rider->IsVisible())
	{
		return;
	}
	Rider->SetSkeletalMeshAsset(Who);
	Paint(Rider, Like->Rider);
	Rider->SetAnimInstanceClass(M->AnimClass);
	Rider->AttachToComponent(Machine_, FAttachmentTransformRules::SnapToTargetNotIncludingScale, Like->SeatBone);
	Rider->SetRelativeRotation(Like->Rest(Like->SeatBone).GetRotation().Inverse());
	if (UDHAvocetAnimInstance* A = Cast<UDHAvocetAnimInstance>(Rider->GetAnimInstance()))
	{
		A->bSeated = true;
	}
}

// ---------------------------------------------------------------------------------------------- the bands
UDHConvoySubsystem* UDHConvoySubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHConvoySubsystem>() : nullptr;
}

void UDHConvoySubsystem::Deinitialize()
{
	All.Reset();
	Super::Deinitialize();
}

bool UDHConvoySubsystem::Somewhere(FVector2D& Out, float Near, float Far) const
{
	const UDHMapSubsystem* Map = UDHMapSubsystem::Get(GetWorld());
	const FVector2D City = Map && Map->GetCity() ? Map->GetCity()->Center * 0.01 : FVector2D::ZeroVector;
	for (int32 I = 0; I < 40; ++I)
	{
		const FVector2D P = Me + FVector2D(FRotator(0, Dice.FRandRange(-180.f, 180.f), 0).Vector()) * Dice.FRandRange(Near, Far);
		if (P.GetAbsMax() > DHConvoyLocal::Edge || FVector2D::Distance(P, City) < DHConvoyLocal::City + 90.)
		{
			continue;
		}
		const double Dx = UDHDustSubsystem::Height((P.X + 12) * 100, P.Y * 100) - UDHDustSubsystem::Height((P.X - 12) * 100, P.Y * 100);
		const double Dy = UDHDustSubsystem::Height(P.X * 100, (P.Y + 12) * 100) - UDHDustSubsystem::Height(P.X * 100, (P.Y - 12) * 100);
		if (FMath::Sqrt(Dx * Dx + Dy * Dy) < 2400. * 0.22)
		{
			Out = P;
			return true;
		}
	}
	return false;
}

FDHConvoy& UDHConvoySubsystem::SetOut(FName Faction, const FVector2D& From, const FVector2D& To, int32 Machines)
{
	const FDHWildDef& W = FDHFactionBook::Get().World;
	FDHConvoy& C = All.AddDefaulted_GetRef();
	C.Id = Next++;
	C.Faction = Faction;
	C.At = From;
	C.To = To;
	const FVector2D Way = (To - From).GetSafeNormal();
	C.Yaw = FMath::RadiansToDegrees(FMath::Atan2(Way.Y, Way.X));
	C.Pace = Dice.FRandRange(W.ConvoySlow, W.ConvoyFast);
	C.Speed = C.Pace * 0.5f;
	for (int32 I = 44; I >= 0; --I)
	{
		C.Track.Add(From - Way * DHConvoyLocal::TrackStep * I);
	}
	const bool bArmy = Faction == TEXT("Empire");
	for (int32 I = 0; I < Machines; ++I)
	{
		FDHConvoyRider& R = C.Riders.AddDefaulted_GetRef();
		R.Machine = TEXT("Whimbrel");
		R.Crew = bArmy ? TEXT("Trooper") : TEXT("Raider");
		R.Health = bArmy ? 1.f : 0.7f;
		// the army rides in two clean rows, raiders as they please
		R.Slot = I == 0 ? FVector2D::ZeroVector : bArmy ? FVector2D(14. * ((I + 1) / 2), I % 2 ? -5.5 : 5.5) : FVector2D(11. * I + Dice.FRandRange(-3.5f, 3.5f), (I % 2 ? -1. : 1.) * Dice.FRandRange(4.f, 11.f));
		R.Phase = Dice.FRandRange(0.f, 6.28f);
	}
	return C;
}

/** Where to next. */
void UDHConvoySubsystem::Onward(FDHConvoy& C)
{
	C.State = EDHConvoy::Ride;
	C.Pace = Dice.FRandRange(FDHFactionBook::Get().World.ConvoySlow, FDHFactionBook::Get().World.ConvoyFast);
	if (C.Round.Num())
	{
		// round again, now and then no more
		C.Leg = (C.Leg + 1) % C.Round.Num();
		C.To = C.Round[C.Leg];
		if (C.Leg == 0 && Dice.FRand() < 0.5f)
		{
			C.Round.Reset();
		}
		return;
	}
	const float Which = Dice.FRand();
	const UDHEncounterSubsystem* Wild = UDHEncounterSubsystem::Get(this);
	if (Which < 0.42f && Wild)
	{
		// over to one of their own camps
		TArray<FVector2D> Theirs;
		for (const TSharedPtr<FDHSite>& S : Wild->GetSites())
		{
			const FVector2D P = S->At * 0.01;
			if (S->Camp && !S->bCleared && S->Camp->Faction == C.Faction && FVector2D::Distance(P, C.At) > 350. && FVector2D::Distance(P, Me) < 3000.)
			{
				Theirs.Add(P + (C.At - P).GetSafeNormal() * (S->Camp->Radius + 34.));
			}
		}
		if (Theirs.Num())
		{
			C.To = Theirs[Dice.RandHelper(Theirs.Num())];
			return;
		}
	}
	if (Which > 0.78f)
	{
		// a patrol: three or four places, again and again
		for (int32 I = 0, N = Dice.RandRange(3, 4); I < N; ++I)
		{
			FVector2D P;
			if (Somewhere(P, 450.f, 1900.f))
			{
				C.Round.Add(P);
			}
		}
		if (C.Round.Num() > 1)
		{
			C.Leg = 0;
			C.To = C.Round[0];
			return;
		}
		C.Round.Reset();
	}
	FVector2D P;
	for (int32 I = 0; I < 6; ++I)
	{
		if (Somewhere(P, 500.f, 2500.f) && FVector2D::Distance(P, C.At) > 500.)
		{
			break;
		}
	}
	C.To = P;
}

/** Looks for a way over the dunes, round the city and whatever stands about. */
void UDHConvoySubsystem::Steer(FDHConvoy& C, float Dt)
{
	const FVector2D Off = C.To - C.At;
	const float Straight = float(FMath::RadiansToDegrees(FMath::Atan2(Off.Y, Off.X)));
	C.SinceWay += Dt;
	if (C.SinceWay > 0.25f)
	{
		C.SinceWay = 0.f;
		const UDHMapSubsystem* Map = UDHMapSubsystem::Get(GetWorld());
		const FVector2D City = Map && Map->GetCity() ? Map->GetCity()->Center * 0.01 : FVector2D(1.e6, 1.e6);
		const double Here = UDHDustSubsystem::Height(C.At.X * 100, C.At.Y * 100) * 0.01;
		const bool bNear = FVector2D::Distance(C.At, Me) < 900.;
		const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHConvoy), false);
		float Least = TNumericLimits<float>::Max();
		const float Was = C.Bend;
		for (const float Turn : {0.f, 18.f, -18.f, 36.f, -36.f, 60.f, -60.f, 90.f, -90.f, 130.f, -130.f})
		{
			const FVector2D D(FRotator(0, Straight + Turn, 0).Vector());
			float Cost = FMath::Abs(Turn) + FMath::Abs(Turn - Was) * 0.35f;
			double Before = Here, At = 0.;
			for (const double Far : {18., 42., 75., 120.})
			{
				const FVector2D P = C.At + D * Far;
				const double H = UDHDustSubsystem::Height(P.X * 100, P.Y * 100) * 0.01, Rise = (H - Before) / (Far - At);
				Cost += FMath::Max(FMath::Abs(Rise) - 0.16, 0.) * 260.;
				const double Out = FVector2D::Distance(P, City);
				Cost += Out < DHConvoyLocal::City ? 90. + (DHConvoyLocal::City - Out) : 0.;
				Cost += P.GetAbsMax() > DHConvoyLocal::Edge + 150. ? 160. : 0.;
				Before = H;
				At = Far;
			}
			FHitResult Hit;
			const FVector Foot(C.At * 100, Here * 100 + 260.);
			if (bNear && GetWorld()->SweepSingleByObjectType(Hit, Foot, Foot + FVector(D * 8500., 0.), FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(220.f), Q) && Hit.ImpactNormal.Z < 0.6f)
			{
				Cost += 260.f * (1.2f - Hit.Time);
			}
			if (Cost < Least)
			{
				Least = Cost;
				C.Bend = Turn;
			}
		}
	}
	const float Want = Straight + C.Bend, Turn = FMath::FindDeltaAngleDegrees(C.Yaw, Want);
	C.Yaw = FRotator::NormalizeAxis(C.Yaw + FMath::Clamp(Turn * 1.4f, -26.f, 26.f) * Dt);
}

FVector2D UDHConvoySubsystem::Behind(const FDHConvoy& C, float Metres, float& Yaw)
{
	FVector2D Last = C.At;
	double Left = Metres;
	for (int32 I = C.Track.Num() - 1; I >= 0; --I)
	{
		const FVector2D D = C.Track[I] - Last;
		const double L = D.Size();
		if (L > 0.05)
		{
			Yaw = float(FMath::RadiansToDegrees(FMath::Atan2(-D.Y, -D.X)));
			if (L >= Left)
			{
				return Last + D * (Left / L);
			}
			Left -= L;
			Last = C.Track[I];
		}
	}
	return Last;
}

void UDHConvoySubsystem::Ride(FDHConvoy& C, float Dt)
{
	using namespace DHConvoyLocal;
	const double Away = FVector2D::Distance(C.At, Me);
	UDHDustSubsystem* Dust_ = UDHDustSubsystem::Get(this);
	// ---- the first of them
	if (C.State == EDHConvoy::Halt)
	{
		C.Speed = FMath::FInterpConstantTo(C.Speed, 0.f, Dt, 6.f);
		if ((C.Left -= Dt) <= 0.f)
		{
			Onward(C);
		}
	}
	else
	{
		if (C.State == EDHConvoy::Look)
		{
			C.To = Me;
			if ((C.Left -= Dt) <= 0.f)
			{
				Onward(C);
			}
		}
		Steer(C, Dt);
		// nobody is left behind
		float Lag = 0.f;
		for (const FDHConvoyRider& R : C.Riders)
		{
			if (const APawn* P = R.bDead ? nullptr : R.Live.Get())
			{
				Lag = FMath::Max(Lag, float(FVector2D::Distance(FVector2D(P->GetActorLocation()), FVector2D(R.At))) * 0.01f);
			}
		}
		const UDHSkySubsystem* Sky = UDHSkySubsystem::Get(this);
		const float Sand = Sky && Away < 700. ? 1.f - 0.4f * Sky->GetStorm() : 1.f, Turn = FMath::Abs(C.Bend) > 50.f ? 0.7f : 1.f;
		C.Speed = FMath::FInterpConstantTo(C.Speed, C.Pace * Sand * Turn * FMath::Clamp(1.f - (Lag - 28.f) / 60.f, 0.15f, 1.f), Dt, 5.f);
		if (C.State == EDHConvoy::Ride && FVector2D::Distance(C.At, C.To) < 40.)
		{
			if (Dice.FRand() < (C.Round.Num() ? 0.2f : 0.45f))
			{
				C.State = EDHConvoy::Halt;
				C.Left = Dice.FRandRange(18.f, 55.f);
			}
			else
			{
				Onward(C);
			}
		}
	}
	C.At += FVector2D(FRotator(0, C.Yaw, 0).Vector()) * C.Speed * Dt;
	if (C.Track.IsEmpty() || FVector2D::Distance(C.Track.Last(), C.At) > TrackStep)
	{
		C.Track.Add(C.At);
		if (C.Track.Num() > 56)
		{
			C.Track.RemoveAt(0, C.Track.Num() - 48);
		}
	}
	// ---- everybody in his place
	const double Now = GetWorld()->GetTimeSeconds();
	for (int32 I = 0; I < C.Riders.Num(); ++I)
	{
		FDHConvoyRider& R = C.Riders[I];
		if (R.bDead)
		{
			continue;
		}
		float Yaw = C.Yaw;
		const FVector2D Middle = Behind(C, R.Slot.X, Yaw);
		const FVector2D Fore(FRotator(0, Yaw, 0).Vector()), Side(-Fore.Y, Fore.X);
		const double Weave = FMath::Sin(Now * 0.31 + R.Phase) * 1.6 * FMath::Min(C.Speed / 15.f, 1.f);
		const FVector2D P = Middle + Side * (R.Slot.Y + Weave);
		const double D = FVector2D::Distance(P, Me);
		// near by the ground is looked up where it is, since the file knows only every eighth metre
		R.SinceLift += Dt;
		if (D < 1300. && R.SinceLift > 0.16f)
		{
			R.SinceLift = Dice.FRandRange(0.f, 0.05f);
			const double File = UDHDustSubsystem::Height(P.X * 100, P.Y * 100);
			FVector G, N;
			const float Was = R.Lift;
			R.Lift = FDHStock::Ground(GetWorld(), FVector(P * 100, File), G, N, 1500.f, 2500.f) ? FMath::Lerp(Was, float(G.Z - File), 0.6f) : Was * 0.5f;
		}
		else if (D >= 1300.)
		{
			R.Lift = FMath::FInterpTo(R.Lift, 0.f, Dt, 1.f);
		}
		const double H = UDHDustSubsystem::Height(P.X * 100, P.Y * 100), Hf = UDHDustSubsystem::Height((P.X + Fore.X * 7) * 100, (P.Y + Fore.Y * 7) * 100);
		const double Z = H + R.Lift, Was = R.At.Z;
		R.At = FVector(P * 100, R.At.IsZero() ? Z : FMath::Lerp(Was, Z, FMath::Min(Dt * 9.f, 1.f)));
		const float Lean = FMath::Clamp(FMath::FindDeltaAngleDegrees(R.Turn.Yaw, Yaw) / FMath::Max(Dt, 0.005f) * 0.55f, -22.f, 22.f);
		R.Turn = FRotator(FMath::FInterpTo(R.Turn.Pitch, FMath::RadiansToDegrees(FMath::Atan2(Hf - H, 700.)), Dt, 3.f), Yaw, FMath::FInterpTo(R.Turn.Roll, Lean, Dt, 2.f));
		if (R.Live.IsValid())
		{
			continue;		// the real one raises its own dust
		}
		if (Dust_ && D < Dust)
		{
			// the last of a long row ride through what the first have whirled up
			Dust_->Ride(0x40000000u + C.Id * 32 + I, R.At, C.Speed * 100.f, 1.2f + 0.25f * I);
		}
		if (D < Seen)
		{
			ADHFarRider* F = R.Far.Get();
			if (!F)
			{
				F = GetWorld()->SpawnActor<ADHFarRider>(ADHFarRider::StaticClass(), FTransform(R.Turn, R.At));
				const FDHUnitDef* U = FDHFactionBook::Get().Unit(R.Crew);
				if (F)
				{
					F->Dress(UDHForceSubsystem::MachineClass(R.Machine), U ? UDHForceSubsystem::BodyOf(*U) : nullptr, GetWorld());
				}
				R.Far = F;
			}
			if (F)
			{
				F->SetActorLocationAndRotation(R.At + FVector(0, 0, F->High + 6. * FMath::Sin(Now * 1.7 + R.Phase)), R.Turn);
			}
		}
		else if (ADHFarRider* F = R.Far.Get(); F && D > Seen + 200.)
		{
			F->Destroy();
			R.Far.Reset();
		}
	}
}

/** Real ones take over from the drawn ones, and back again. */
void UDHConvoySubsystem::Near(FDHConvoy& C, float Dt)
{
	using namespace DHConvoyLocal;
	UDHForceSubsystem* Force = UDHForceSubsystem::Get(this);
	double Away = TNumericLimits<double>::Max();
	for (const FDHConvoyRider& R : C.Riders)
	{
		if (!R.bDead)
		{
			const APawn* P = R.Live.Get();
			Away = FMath::Min(Away, FVector2D::Distance((P ? FVector2D(P->GetActorLocation()) : FVector2D(R.At)) * 0.01, Me));
		}
	}
	if (!C.Force)
	{
		if (Away > Real)
		{
			return;
		}
		TArray<FDHForceMember> Who;
		for (const FDHConvoyRider& R : C.Riders)
		{
			FDHForceMember& M = Who.AddDefaulted_GetRef();
			M.Id = R.Machine;
			M.Crew = R.Crew;
			M.bMachine = true;
			M.bDead = R.bDead;
			M.Health = R.Health;
			M.At = R.At;
			M.Yaw = R.Turn.Yaw;
		}
		C.Force = Force->PlaceThese(C.Faction, Who, C.Riders[0].At);
		if (!C.bAsked)
		{
			// some want to know who that is
			C.bAsked = true;
			if (Dice.FRand() < 0.55f)
			{
				C.State = EDHConvoy::Look;
				C.Left = 28.f;
			}
		}
	}
	FDHForce* F = Force->Edit(C.Force);
	if (!F)
	{
		C.Force = 0;
		return;
	}
	for (int32 I = 0; I < C.Riders.Num(); ++I)
	{
		FDHConvoyRider& R = C.Riders[I];
		FDHForceMember& M = F->Members[I];
		if (M.bDead)
		{
			R.bDead = true;
			if (ADHFarRider* Drawn_ = R.Far.Get())
			{
				Drawn_->Destroy();
			}
			continue;
		}
		if (!M.bOut)
		{
			// still to come: it will stand where its picture is by then
			M.At = R.At;
			M.Yaw = R.Turn.Yaw;
			continue;
		}
		if (!R.Live.IsValid() && M.Live.IsValid())
		{
			R.Live = M.Live;
			if (ADHHoverVehicle* V = Cast<ADHHoverVehicle>(M.Live.Get()))
			{
				const float High = V->Hover->RideHeight * 0.96f - (V->Hover->LiftPoints.Num() ? float(V->Hover->LiftPoints[0].Z) : 0.f);
				V->SetActorLocationAndRotation(R.At + FVector(0, 0, High), R.Turn, false, nullptr, ETeleportType::TeleportPhysics);
				V->Running = R.Turn.Vector() * C.Speed * 100.f;
				V->Brain->Roam = 9000.f;
				V->Brain->Awareness = 15000.f;
			}
			if (ADHFarRider* Drawn_ = R.Far.Get())
			{
				Drawn_->Destroy();
			}
			R.Far.Reset();
		}
		if (ADHHoverVehicle* V = Cast<ADHHoverVehicle>(R.Live.Get()))
		{
			// riding they only look about near by; once struck they go after whoever it was, also from far off
			V->Brain->Awareness = C.State == EDHConvoy::Fight ? Hunt : 15000.f;
			if (C.State != EDHConvoy::Fight)
			{
				V->Brain->Follow(R.At, C.Speed * 100.f);
			}
		}
	}
	if (F->IsAlert())
	{
		C.State = EDHConvoy::Fight;
		C.Calm = 0.f;
	}
	else if (C.State == EDHConvoy::Fight && (C.Calm += Dt) > 7.f)
	{
		// nobody left to fight: whoever is still there forms up and goes on
		for (const FDHConvoyRider& R : C.Riders)
		{
			if (const APawn* P = R.bDead ? nullptr : R.Live.Get())
			{
				C.At = FVector2D(P->GetActorLocation()) * 0.01;
				C.Yaw = P->GetActorRotation().Yaw;
				C.Speed = float(P->GetVelocity().Size2D()) * 0.01f;
				C.Track.Reset();
				for (int32 K = 44; K >= 0; --K)
				{
					C.Track.Add(C.At - FVector2D(FRotator(0, C.Yaw, 0).Vector()) * TrackStep * K);
				}
				break;
			}
		}
		Onward(C);
	}
	if (Away > (C.State == EDHConvoy::Fight ? Drawn * 1.8 : Drawn))
	{
		if (C.State == EDHConvoy::Fight)
		{
			C.Calm = 100.f;
			Onward(C);
		}
		Drop(C);
	}
}

void UDHConvoySubsystem::Drop(FDHConvoy& C)
{
	for (FDHConvoyRider& R : C.Riders)
	{
		if (const ADHHoverVehicle* V = Cast<ADHHoverVehicle>(R.Live.Get()))
		{
			R.Health = FMath::Min(R.Health, V->Health->Health / FMath::Max(V->Health->MaxHealth, 1.f));
		}
		R.Live.Reset();
	}
	UDHForceSubsystem::Get(this)->Dismiss(C.Force, true);
	C.Force = 0;
	C.bAsked = false;
}

void UDHConvoySubsystem::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const UDHMapSubsystem* Map = UDHMapSubsystem::Get(GetWorld());
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* P = PC ? PC->GetPawn() : nullptr;
	if (!P || !Map || !Map->GetCity() || UDHTitleSubsystem::IsUp(GetWorld()))
	{
		return;
	}
	const float Dt = FMath::Min(DeltaSeconds, 0.1f);
	Me = FVector2D(P->GetActorLocation()) * 0.01;
	if (!bQuiet && (Wait -= Dt) <= 0.f)
	{
		if (Next == 1)
		{
			Dice.GenerateNewSeed();
		}
		Wait = 6.f;
		const FDHWildDef& W = FDHFactionBook::Get().World;
		int32 Raiders = 0, Army = 0;
		for (const FDHConvoy& C : All)
		{
			++(C.Faction == TEXT("Empire") ? Army : Raiders);
		}
		const bool bRaiders = Raiders < W.Convoys, bArmy = !bRaiders && Army < W.ArmyConvoys;
		FVector2D From, To;
		// they come into being beyond where a machine can be made out: the first that is seen of them is a little dust
		if ((bRaiders || bArmy) && Somewhere(From, 1500.f, 2900.f) && Somewhere(To, 500.f, 1700.f))
		{
			SetOut(bRaiders ? TEXT("Raiders") : TEXT("Empire"), From, To, bRaiders ? Dice.RandRange(W.ConvoyLeast, W.ConvoyMost) : 4);
		}
	}
	for (int32 I = All.Num() - 1; I >= 0; --I)
	{
		FDHConvoy& C = All[I];
		if (C.State != EDHConvoy::Fight)
		{
			Ride(C, Dt);
		}
		Near(C, Dt);
		if (!C.Riders.ContainsByPredicate([](const FDHConvoyRider& R) { return !R.bDead; }))
		{
			UDHForceSubsystem::Get(this)->Dismiss(C.Force);
			All.RemoveAtSwap(I);
			Wait = FDHFactionBook::Get().World.ConvoyAgain;
		}
	}
}

// ---------------------------------------------------------------------------------------------- tests
int32 UDHConvoySubsystem::Call(FName Faction, float Away, int32 Machines)
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!PC || !PC->GetPawn())
	{
		return 0;
	}
	Me = FVector2D(PC->GetPawn()->GetActorLocation()) * 0.01;
	const FVector2D Fore(FRotator(0, PC->GetControlRotation().Yaw, 0).Vector()), Side(-Fore.Y, Fore.X);
	return SetOut(Faction, Me + Fore * Away - Side * Away * 0.45, Me + Fore * Away * 0.9 + Side * Away * 0.9, FMath::Clamp(Machines, 1, 12)).Id;
}

FVector UDHConvoySubsystem::WhereIs(int32 Id) const
{
	const FDHConvoy* C = All.FindByPredicate([Id](const FDHConvoy& X) { return X.Id == Id; });
	return C ? FVector(C->At * 100., UDHDustSubsystem::Height(C->At.X * 100, C->At.Y * 100)) : FVector::ZeroVector;
}

FString UDHConvoySubsystem::Report() const
{
	static const TCHAR* Names[] = {TEXT("rides"), TEXT("halts"), TEXT("looks"), TEXT("fights")};
	FString S;
	for (const FDHConvoy& C : All)
	{
		int32 Left = 0, Live = 0, Far = 0;
		for (const FDHConvoyRider& R : C.Riders)
		{
			Left += !R.bDead;
			Live += R.Live.IsValid();
			Far += R.Far.IsValid();
		}
		S += FString::Printf(TEXT("%d %s %s %d of %d (%d real, %d drawn) %.0f m off at %.0f m/s, %.0f m to go | "), C.Id, *C.Faction.ToString(), Names[int32(C.State)], Left, C.Riders.Num(), Live, Far,
			FVector2D::Distance(C.At, Me), C.Speed, FVector2D::Distance(C.At, C.To));
	}
	return S;
}

void UDHConvoySubsystem::Clear()
{
	for (FDHConvoy& C : All)
	{
		if (C.Force)
		{
			Drop(C);
		}
		for (FDHConvoyRider& R : C.Riders)
		{
			if (ADHFarRider* F = R.Far.Get())
			{
				F->Destroy();
			}
		}
	}
	All.Reset();
}
