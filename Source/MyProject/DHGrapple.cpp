#include "DHGrapple.h"
#include "DHArmsComponent.h"
#include "DHCombatComponent.h"
#include "DHFightComponent.h"
#include "DHGunComponent.h"
#include "DHImpact.h"
#include "DHMomentum.h"
#include "DHPair.h"
#include "DHVitalsComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/Controller.h"
#include "PhysicsEngine/BodySetup.h"

namespace DHGrappleLocal
{
	/** Metres in the drawing (av_grab.py, WALL): so far behind him the wall is. */
	constexpr float WallAt = 95.f, WallSlide = 40.f;
	/** Where a man who is swung round and let go comes down, seen from where he stood: ahead of him, and a little to the right. */
	constexpr float FlingAngle = 13.f;

	static const FName Catch(TEXT("Catch")), Clinch(TEXT("Clinch")), Toss(TEXT("Toss")), Disarm(TEXT("Disarm")), Sweep(TEXT("Sweep")), WallSlam(TEXT("Wall")), Fling(TEXT("Fling")),
		EndOpen(TEXT("EndOpen")), EndWall(TEXT("EndWall")), EndGun(TEXT("EndGun")), EndShaft(TEXT("EndShaft")), Counter(TEXT("Counter")), Lever(TEXT("Lever")), Tussle(TEXT("Tussle")), TussleLost(TEXT("TussleLost"));
	/** Seconds of the struggle in which she can turn it, av_tussle.py: from the first pull to where the two ways part. */
	constexpr float TurnFrom = 0.40f, TurnTo = 0.90f;

	/** Stands for: he is ended by it; whoever is a veteran or better loses a third of his health. */
	constexpr float Ending = -1.f;

	struct FHarm
	{
		const TCHAR* Pair;
		const TCHAR* Mark;
		float Damage;
		const TCHAR* Tool;
		const TCHAR* Bone;
		float Stop, Shake;
	};
	/** What each blow of it does. */
	static const FHarm Table[] = {
		{TEXT("Catch"), TEXT("Blow"), 22.f, TEXT("Elbow"), TEXT("head"), 0.12f, 1.2f},
		{TEXT("Clinch"), TEXT("Blow"), 14.f, TEXT("Knee"), TEXT("spine_02"), 0.09f, 1.f},
		{TEXT("Clinch"), TEXT("Blow2"), 18.f, TEXT("Knee"), TEXT("spine_03"), 0.11f, 1.2f},
		{TEXT("Toss"), TEXT("Slam"), 34.f, TEXT(""), TEXT("spine_03"), 0.10f, 1.6f},
		{TEXT("Disarm"), TEXT("Blow"), 18.f, TEXT("Butt"), TEXT("head"), 0.11f, 1.1f},
		{TEXT("Sweep"), TEXT("Slam"), 20.f, TEXT(""), TEXT("spine_03"), 0.07f, 1.2f},
		{TEXT("Sweep"), TEXT("Blow"), 18.f, TEXT("Fist"), TEXT("head"), 0.11f, 1.f},
		{TEXT("Wall"), TEXT("Wall"), 22.f, TEXT(""), TEXT("spine_03"), 0.10f, 1.6f},
		{TEXT("Wall"), TEXT("Blow"), 14.f, TEXT("Fist"), TEXT("spine_02"), 0.09f, 1.f},
		{TEXT("Fling"), TEXT("Shove"), 6.f, TEXT(""), TEXT("spine_03"), 0.f, 0.f},
		{TEXT("Counter"), TEXT("Blow"), 12.f, TEXT("Fist"), TEXT("spine_02"), 0.08f, 0.9f},
		{TEXT("Counter"), TEXT("Blow2"), 16.f, TEXT("Fist"), TEXT("head"), 0.11f, 1.1f},
		{TEXT("Lever"), TEXT("Slam"), 20.f, TEXT(""), TEXT("spine_03"), 0.07f, 1.3f},
		{TEXT("Lever"), TEXT("Blow"), 24.f, TEXT("Butt"), TEXT("spine_03"), 0.11f, 1.2f},
		{TEXT("EndOpen"), TEXT("Blow"), 14.f, TEXT("Fist"), TEXT("spine_02"), 0.08f, 1.f},
		{TEXT("EndOpen"), TEXT("Blow2"), 18.f, TEXT("Fist"), TEXT("head"), 0.10f, 1.2f},
		{TEXT("EndOpen"), TEXT("Blow3"), Ending, TEXT("Foot"), TEXT("spine_03"), 0.12f, 1.7f},
		{TEXT("EndWall"), TEXT("Wall"), 20.f, TEXT(""), TEXT("spine_03"), 0.09f, 1.5f},
		{TEXT("EndWall"), TEXT("Blow"), 14.f, TEXT("Fist"), TEXT("spine_02"), 0.08f, 1.f},
		{TEXT("EndWall"), TEXT("Blow2"), Ending, TEXT("Palm"), TEXT("head"), 0.12f, 1.7f},
		{TEXT("EndShaft"), TEXT("Blow"), 14.f, TEXT("Butt"), TEXT("spine_02"), 0.08f, 1.f},
		{TEXT("EndShaft"), TEXT("Blow2"), 18.f, TEXT("Butt"), TEXT("head"), 0.10f, 1.2f},
		{TEXT("EndShaft"), TEXT("Blow3"), Ending, TEXT("Shaft"), TEXT("spine_02"), 0.12f, 1.7f},
		{TEXT("EndGun"), TEXT("Blow"), 18.f, TEXT("Butt"), TEXT("head"), 0.10f, 1.1f},
		{TEXT("EndGun"), TEXT("Blow2"), Ending, TEXT("Foot"), TEXT("spine_03"), 0.12f, 1.7f},
		{TEXT("Tussle"), TEXT("Blow"), 18.f, TEXT("Knee"), TEXT("spine_02"), 0.10f, 1.1f},
		{TEXT("Tussle"), TEXT("Shove"), 6.f, TEXT(""), TEXT("spine_03"), 0.f, 0.f}};
	/** What it costs her when he wins it. */
	constexpr float LostHarm = 7.f;

	template <class T> static T* Part(const AActor* Who)
	{
		return Who ? Who->FindComponentByClass<T>() : nullptr;
	}
}

EDHGrab UDHGrappleSubsystem::Grab(ACharacter* Lead, AActor* At)
{
	using namespace DHGrappleLocal;
	UWorld* W = Lead ? Lead->GetWorld() : nullptr;
	UDHGrappleSubsystem* Me = W ? W->GetSubsystem<UDHGrappleSubsystem>() : nullptr;
	UDHPairSubsystem* Pairs = W ? W->GetSubsystem<UDHPairSubsystem>() : nullptr;
	ACharacter* Him = Cast<ACharacter>(At);
	if (!Me || !Pairs || !Him || FVector::Dist2D(Him->GetActorLocation(), Lead->GetActorLocation()) > 150.)
	{
		return EDHGrab::None;
	}
	const UDHVitalsComponent* His = Part<UDHVitalsComponent>(Him);
	const UDHVitalsComponent* Hers = Part<UDHVitalsComponent>(Lead);
	if (!His || !His->IsAlive() || (Hers && Hers->Team == His->Team))
	{
		return EDHGrab::None;
	}
	const UDHGunComponent* Gun = Part<UDHGunComponent>(Him);
	const bool bArmed = Gun && Gun->GetGun();
	const bool bHeavy = His->Rank == EDHRank::Heavy;

	// what could be done here, and how well it would suit
	struct FMay { FName Name; float Weight; FDHPairWish Wish; };
	TArray<FMay, TInlineAllocator<8>> May;
	const auto Add = [&](FName Name, float Weight, const FDHPairWish& Wish = FDHPairWish())
	{
		if (Pairs->Fits(Lead, Him, Name, Wish))
		{
			May.Add({Name, Weight * (Name == Me->Last ? 0.12f : Name == Me->Before ? 0.5f : 1.f), Wish});
		}
	};
	const UDHFightComponent* Fights = Part<UDHFightComponent>(Lead);
	const bool bStaff = Fights && !Fights->GetStyle().IsNone();
	if (bStaff)
	{
		// with the shaft in both hands there is one way, and no hand free for his gun
		if (!bHeavy)
		{
			Add(Lever, 1.f);
		}
	}
	else if (bArmed)
	{
		Add(Disarm, 30.f);
	}
	FDHPairWish Against;
	if (!bStaff && Me->Wall(Lead, Him, Against.Slide))
	{
		Add(WallSlam, 5.f, Against);
	}
	FDHPairWish Into;
	int32 Others = 0;
	for (TActorIterator<APawn> It(W); It; ++It)
	{
		const UDHVitalsComponent* V = *It != Him && *It != Lead ? UDHVitalsComponent::Of(*It) : nullptr;
		Others += V && V->IsAlive() && V->Team == His->Team && FVector::DistSquared(It->GetActorLocation(), Lead->GetActorLocation()) < FMath::Square(420.);
	}
	if (!bHeavy && !bStaff)
	{
		if (Others && Me->Aim(Lead, Him, Into.Turn))
		{
			Into.TurnFrom = 0.14f;
			Into.TurnTo = 0.62f;
			Add(Fling, 6.f, Into);
		}
		Add(Toss, 2.f);
		Add(Sweep, Others ? 1.2f : 2.f);
	}
	if (!bStaff)
	{
		Add(Clinch, Others ? 0.8f : 1.6f);
	}
	if (May.IsEmpty())
	{
		return EDHGrab::None;
	}

	const float No = Resists(Him);
	FTried& T = Me->Tried.FindOrAdd(Him);
	const double Now = W->GetTimeSeconds();
	T.Times = Now - T.At > 9. ? 1 : T.Times + 1;
	T.At = Now;
	if (FMath::FRand() < No)
	{
		++Me->Refused;
		FDHPairWish Both;
		if (bArmed && !bStaff && Me->Begin(Lead, Him, TussleLost, Both))
		{
			// he does not let go of it: now they both have it
			return EDHGrab::Done;
		}
		UDHFightComponent* F = Part<UDHFightComponent>(Him);
		const UDHCombatComponent* C = Part<UDHCombatComponent>(Him);
		if (F && C && C->GetState() == EDHCombatState::Free && His->Rank >= EDHRank::Elite)
		{
			// he has seen it coming, and answers
			F->Attack(F->GetStyle().IsNone() ? FName(TEXT("Elbow_L")) : FName(TEXT("Light_1")), Lead);
		}
		return EDHGrab::Refused;
	}
	while (!May.IsEmpty())
	{
		float Sum = 0.f;
		for (const FMay& M : May)
		{
			Sum += M.Weight;
		}
		float At01 = FMath::FRand() * Sum;
		int32 Pick = 0;
		while (Pick < May.Num() - 1 && (At01 -= May[Pick].Weight) > 0.f)
		{
			++Pick;
		}
		if (Me->Begin(Lead, Him, May[Pick].Name, May[Pick].Wish))
		{
			return EDHGrab::Done;
		}
		May.RemoveAt(Pick);
	}
	return EDHGrab::None;
}

bool UDHGrappleSubsystem::Endable(const ACharacter* Lead, const ACharacter* Him)
{
	using namespace DHGrappleLocal;
	const UDHVitalsComponent* Hers = Lead ? Part<UDHVitalsComponent>(Lead) : nullptr;
	const UDHVitalsComponent* His = Him ? Part<UDHVitalsComponent>(Him) : nullptr;
	const UDHFightComponent* F = Him ? Part<UDHFightComponent>(Him) : nullptr;
	const UDHCombatComponent* My = Lead ? Part<UDHCombatComponent>(Lead) : nullptr;
	const UDHCombatComponent* C = Him ? Part<UDHCombatComponent>(Him) : nullptr;
	// not while something else has her hands
	if (!Hers || !His || !F || !My || !C || !His->IsAlive() || Hers->Team == His->Team
		|| (My->GetState() != EDHCombatState::Free && My->GetState() != EDHCombatState::Block && My->GetState() != EDHCombatState::Attack))
	{
		return false;
	}
	// whoever she is running up to already stays caught, unless he strikes or jumps aside
	const bool bCaught = UDHMomentumSubsystem::IsCaught(Him) && (C->GetState() == EDHCombatState::Free || C->GetState() == EDHCombatState::Block);
	return His->IsBroken() || bCaught || (His->Rank < EDHRank::Veteran && (F->IsOpen() || C->GetState() == EDHCombatState::Hit));
}


bool UDHGrappleSubsystem::Finish(ACharacter* Lead, ACharacter* Him, bool bAsk)
{
	using namespace DHGrappleLocal;
	UWorld* W = Lead && Him ? Lead->GetWorld() : nullptr;
	UDHGrappleSubsystem* Me = W ? W->GetSubsystem<UDHGrappleSubsystem>() : nullptr;
	const UDHPairSubsystem* Pairs = W ? W->GetSubsystem<UDHPairSubsystem>() : nullptr;
	const UDHFightComponent* Mine = Part<UDHFightComponent>(Lead);
	if (!Me || !Pairs || !Mine || !Endable(Lead, Him))
	{
		return false;
	}
	const FRotator Was = Lead->GetActorRotation();
	const FVector To = (Him->GetActorLocation() - Lead->GetActorLocation()).GetSafeNormal2D();
	if (bAsk && (To | Lead->GetActorForwardVector()) < 0.3f)
	{
		return false;
	}
	const UDHGunComponent* Gun = Part<UDHGunComponent>(Him);
	FDHPairWish Against;
	const bool bWall = Me->Wall(Lead, Him, Against.Slide);
	const auto Goes = [&](FName Name, FDHPairWish Wish)
	{
		return bAsk ? Pairs->Fits(Lead, Him, Name, Wish) : Me->Begin(Lead, Him, Name, Wish);
	};
	if (!bAsk)
	{
		Lead->SetActorRotation(To.Rotation());
	}
	// with the staff in both hands there is one way, and the hands are not free for his gun or his collar
	const bool bStaff = !Mine->GetStyle().IsNone();
	if (bStaff ? Goes(EndShaft, FDHPairWish()) : (bWall && Goes(EndWall, Against)) || (Gun && Gun->GetGun() && Goes(EndGun, FDHPairWish())) || Goes(EndOpen, FDHPairWish()))
	{
		return true;
	}
	Lead->SetActorRotation(Was);
	return false;
}

bool UDHGrappleSubsystem::Do(ACharacter* Lead, ACharacter* Him, FName Name)
{
	UDHGrappleSubsystem* Me = Lead && Him ? Lead->GetWorld()->GetSubsystem<UDHGrappleSubsystem>() : nullptr;
	if (!Me)
	{
		return false;
	}
	FDHPairWish W;
	if (Name == DHGrappleLocal::WallSlam)
	{
		Me->Wall(Lead, Him, W.Slide);
	}
	else if (Name == DHGrappleLocal::Fling && Me->Aim(Lead, Him, W.Turn))
	{
		W.TurnFrom = 0.14f;
		W.TurnTo = 0.62f;
	}
	return Me->Begin(Lead, Him, Name, W);
}

bool UDHGrappleSubsystem::Catch(ACharacter* Lead, ACharacter* Him, const FDHMove& Blow)
{
	UDHGrappleSubsystem* Me = Lead && Him ? Lead->GetWorld()->GetSubsystem<UDHGrappleSubsystem>() : nullptr;
	const UDHVitalsComponent* His = Him ? UDHVitalsComponent::Of(Him) : nullptr;
	static const FName Right(TEXT("hand_r"));
	// it is drawn for his right fist; now and then it is only turned aside, as before, and never caught twice in a row
	if (!Me || !His || Blow.Limb != Right || Blow.HasTool() || His->Rank == EDHRank::Heavy || Me->GetWorld()->GetTimeSeconds() - Me->Caught < 5. || FMath::FRand() < 0.25f)
	{
		return false;
	}
	FDHPairWish W;
	// caught, or turned aside for two short ones: both are drawn from the same moment of his blow
	Me->bCounter = !Me->bCounter;
	const FName First = Me->bCounter ? DHGrappleLocal::Counter : DHGrappleLocal::Catch, Second = Me->bCounter ? DHGrappleLocal::Catch : DHGrappleLocal::Counter;
	if (!Me->Begin(Lead, Him, First, W) && !Me->Begin(Lead, Him, Second, W))
	{
		return false;
	}
	Me->Caught = Me->GetWorld()->GetTimeSeconds();
	return true;
}

ACharacter* UDHGrappleSubsystem::Winnable(const ACharacter* Lead)
{
	using namespace DHGrappleLocal;
	const UDHPairSubsystem* Pairs = Lead && Lead->GetWorld() ? Lead->GetWorld()->GetSubsystem<UDHPairSubsystem>() : nullptr;
	if (!Pairs || !Pairs->IsIn(Lead) || Pairs->Which(Lead) != TussleLost)
	{
		return nullptr;
	}
	const float T = Pairs->Clock(Lead);
	ACharacter* Him = T >= TurnFrom && T <= TurnTo ? Pairs->Other(Lead) : nullptr;
	const UDHVitalsComponent* V = Him ? Part<UDHVitalsComponent>(Him) : nullptr;
	return V && V->Rank == EDHRank::Heavy && !V->IsBroken() && V->GetBalance() > 0.5f ? nullptr : Him;
}

bool UDHGrappleSubsystem::Struggle(ACharacter* Lead)
{
	using namespace DHGrappleLocal;
	UWorld* W = Lead ? Lead->GetWorld() : nullptr;
	UDHPairSubsystem* Pairs = W ? W->GetSubsystem<UDHPairSubsystem>() : nullptr;
	if (!Pairs || !Pairs->IsIn(Lead))
	{
		return false;
	}
	const ACharacter* Him = Pairs->Other(Lead);
	const float T = Pairs->Clock(Lead);
	if (Pairs->Which(Lead) != TussleLost || T < TurnFrom || T > TurnTo || !Him)
	{
		return Pairs->Which(Lead) == TussleLost || Pairs->Which(Lead) == Tussle;
	}
	// the strongest only give way once they are off their balance
	const UDHVitalsComponent* V = Part<UDHVitalsComponent>(Him);
	if (V && V->Rank == EDHRank::Heavy && !V->IsBroken() && V->GetBalance() > 0.5f)
	{
		return true;
	}
	Pairs->Switch(Lead, Tussle);
	return true;
}

float UDHGrappleSubsystem::Resists(const ACharacter* Him)
{
	using namespace DHGrappleLocal;
	const UDHVitalsComponent* V = Him ? Part<UDHVitalsComponent>(Him) : nullptr;
	const UDHCombatComponent* C = Part<UDHCombatComponent>(Him);
	const UDHFightComponent* F = Part<UDHFightComponent>(Him);
	const UDHGrappleSubsystem* Me = Him ? Him->GetWorld()->GetSubsystem<UDHGrappleSubsystem>() : nullptr;
	if (!V || !C || !F || !Me)
	{
		return 1.f;
	}
	const bool bLost = V->IsBroken() || F->IsOpen() || C->GetState() == EDHCombatState::Hit;
	if (bLost || F->IsRecovering())
	{
		// thrown off his balance he cannot help it; only the heavy ones still can, unless they are broken
		return V->Rank == EDHRank::Heavy && !V->IsBroken() ? 0.4f : 0.f;
	}
	static const float By[] = {0.f, 0.08f, 0.4f, 0.75f, 0.95f};
	float R = By[FMath::Clamp(static_cast<int32>(V->Rank), 0, 4)];
	if (C->GetState() == EDHCombatState::Block)
	{
		// a guard stops fists, not hands
		R *= 0.6f;
	}
	if (const FTried* T = Me->Tried.Find(Him); T && Me->GetWorld()->GetTimeSeconds() - T->At < 9.)
	{
		R += 0.15f * T->Times;
	}
	return FMath::Clamp(R * (V->GetFraction() < 0.35f ? 0.6f : 1.f), 0.f, 0.97f);
}

bool UDHGrappleSubsystem::Wall(const ACharacter* Lead, const ACharacter* Him, FVector& Slide) const
{
	using namespace DHGrappleLocal;
	const FVector At = Him->GetActorLocation(), Way = (At - Lead->GetActorLocation()).GetSafeNormal2D();
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHGrapple), false, Him);
	Q.AddIgnoredActor(Lead);
	FCollisionObjectQueryParams Solid(ECC_WorldStatic);
	Solid.AddObjectTypesToQuery(ECC_WorldDynamic);
	float Far = 0.f;
	for (const double High : {-20., 45.})
	{
		FHitResult H;
		if (!GetWorld()->LineTraceSingleByObjectType(H, At + FVector(0, 0, High), At + FVector(0, 0, High) + Way * (WallAt + WallSlide - 2.f), Solid, Q) || (H.ImpactNormal | Way) > -0.8)
		{
			return false;
		}
		if (Far > 0.f && FMath::Abs(H.Distance - Far) > 14.f)
		{
			return false;
		}
		Far = H.Distance;
	}
	if (Far < WallAt - WallSlide)
	{
		return false;
	}
	Slide = Way * (Far - WallAt);
	return true;
}

bool UDHGrappleSubsystem::Aim(const ACharacter* Lead, const ACharacter* Him, float& Turn) const
{
	using namespace DHGrappleLocal;
	const FVector At = Him->GetActorLocation();
	const float Ahead = (Lead->GetActorLocation() - At).Rotation().Yaw + FlingAngle;
	const UDHVitalsComponent* His = UDHVitalsComponent::Of(Him);
	float Best = 1.e6f;
	for (TActorIterator<ACharacter> It(GetWorld()); It; ++It)
	{
		const UDHVitalsComponent* V = *It != Him && *It != Lead ? UDHVitalsComponent::Of(*It) : nullptr;
		const UDHCombatComponent* C = V ? Part<UDHCombatComponent>(*It) : nullptr;
		if (!C || !V->IsAlive() || !His || V->Team != His->Team || C->GetState() == EDHCombatState::Down)
		{
			continue;
		}
		const FVector To = It->GetActorLocation() - At;
		const float Away = To.Size2D(), Angle = FMath::FindDeltaAngleDegrees(Ahead, To.Rotation().Yaw);
		if (Away < 170.f || Away > 430.f || FMath::Abs(Angle) > 105.f || FMath::Abs(To.Z) > 60.)
		{
			continue;
		}
		const float Score = Away + 1.2f * FMath::Abs(Angle);
		if (Score < Best)
		{
			Best = Score;
			Turn = Angle;
		}
	}
	return Best < 1.e6f;
}

bool UDHGrappleSubsystem::Begin(ACharacter* Lead, ACharacter* Him, FName Name, FDHPairWish& Wish)
{
	UDHPairSubsystem* Pairs = GetWorld()->GetSubsystem<UDHPairSubsystem>();
	if (!Pairs)
	{
		return false;
	}
	const TWeakObjectPtr<ACharacter> L(Lead), H(Him);
	const TWeakObjectPtr<UDHGrappleSubsystem> Me(this);
	Wish.OnMark = [Me, L, H, Name](FName What)
	{
		if (Me.IsValid() && L.IsValid() && H.IsValid())
		{
			// a struggle may have gone over into its other end since
			const UDHPairSubsystem* P = L->GetWorld()->GetSubsystem<UDHPairSubsystem>();
			const FName Is = P ? P->Which(L.Get()) : FName();
			Me->Mark(L.Get(), H.Get(), Is.IsNone() ? Name : Is, What);
		}
	};
	Wish.OnOver = [Me, L](FName Why)
	{
		if (Me.IsValid() && Me->Taken && Me->Holder == L)
		{
			Me->DropIn = FMath::Min(Me->DropIn, 0.02f);
		}
	};
	if (!Pairs->Begin(Lead, Him, Name, Wish))
	{
		return false;
	}
	Before = Last;
	Last = Name;
	++Begun;
	return true;
}

void UDHGrappleSubsystem::Mark(ACharacter* Lead, ACharacter* Him, FName Name, FName What)
{
	using namespace DHGrappleLocal;
	const FVector Chest = Him->GetMesh()->GetBoneLocation(TEXT("spine_03"));
	const FString M = What.ToString();
	// what the strip was spent on does not fill it again
	const bool bEnd = Name == EndOpen || Name == EndWall || Name == EndGun || Name == EndShaft;
	if (M == TEXT("Grab"))
	{
		FDHImpact::Move(TEXT("Grip"), Lead, Chest, 0.7f);
		if (Name != TussleLost && !bEnd)
		{
			UDHMomentumSubsystem::Feed(Lead, Name == DHGrappleLocal::Catch || Name == Counter ? EDHFeat::Counter : EDHFeat::Grapple, Name, Him);
		}
	}
	else if (M == TEXT("Lift") || M == TEXT("Sweep"))
	{
		FDHImpact::Move(TEXT("Cloth"), Lead, Chest, 0.8f);
	}
	else if (M == TEXT("Take"))
	{
		Take(Lead, Him);
		FDHImpact::Move(TEXT("Disarm"), Lead, Him->GetMesh()->GetBoneLocation(TEXT("hand_r")), 0.8f);
		if (!bEnd)
		{
			UDHMomentumSubsystem::Feed(Lead, EDHFeat::Disarm, Name, Him);
		}
	}
	else if (M.StartsWith(TEXT("Pull")))
	{
		FDHImpact::Move(TEXT("Cloth"), Lead, Chest, 0.9f);
		if (UDHGunComponent* Gun = Part<UDHGunComponent>(Him); Gun && (M == TEXT("Pull2") || FMath::FRand() < 0.5f))
		{
			Gun->GoOff();
		}
	}
	else if (M == TEXT("Shove") && Name == TussleLost)
	{
		// his: she is thrown back by it, and has learned where the moment was
		++Lost;
		Told.Add(TussleLost);
		FDHImpact::Move(TEXT("Shove"), Him, Lead->GetMesh()->GetBoneLocation(TEXT("spine_03")), 1.f);
		if (UDHVitalsComponent* Hers = UDHVitalsComponent::Of(Lead); Hers && Hers->GetFraction() * Hers->MaxHealth > 2.f * LostHarm)
		{
			FDHHit H;
			H.Damage = LostHarm;
			H.Stagger = 0.f;
			H.bBlockable = false;
			H.HeadScale = H.LimbScale = 1.f;
			H.Direction = (Lead->GetActorLocation() - Him->GetActorLocation()).GetSafeNormal2D();
			H.Point = Lead->GetMesh()->GetBoneLocation(TEXT("spine_03"));
			H.Causer = Him;
			H.By = Him->GetController();
			Hers->ApplyHit(H);
		}
	}
	else if (M == TEXT("Shove"))
	{
		if (Name == Tussle)
		{
			++Won;
			Told.Add(Tussle);
			UDHMomentumSubsystem::Feed(Lead, EDHFeat::Grapple, Name, Him);
		}
		FDHImpact::Move(TEXT("Shove"), Lead, Chest, 0.8f);
		Harm(Lead, Him, Name, What);
	}
	else if (M == TEXT("Slam"))
	{
		FDHImpact::Move(TEXT("Floor"), Him, Chest, Name == Toss ? 1.f : 0.75f);
		if (Name == Lever)
		{
			Knock(Lead, Him, Name);
		}
		Harm(Lead, Him, Name, What);
	}
	else if (M == TEXT("Wall"))
	{
		++Walls;
		Told.Add(TEXT("Wall"));
		FDHImpact::Move(TEXT("Wall"), Him, Chest, 1.f);
		if (!bEnd)
		{
			UDHMomentumSubsystem::Feed(Lead, EDHFeat::Environment, TEXT("Wall"), Him);
		}
		Harm(Lead, Him, Name, What);
	}
	else if (M.StartsWith(TEXT("Blow")))
	{
		Harm(Lead, Him, Name, What);
	}
	else if (M == TEXT("Let") && (Name == Fling || Name == Toss))
	{
		FThrown& T = Thrown.AddDefaulted_GetRef();
		T.Who = Him;
		T.By = Lead;
		T.Was = Chest;
		// thrown down before her he stays there until she has let go, and long enough to be followed down to
		if (UDHFightComponent* F = Name == Toss ? Part<UDHFightComponent>(Him) : nullptr)
		{
			F->Pin(1.4f);
		}
	}
	if ((Name == Disarm || Name == EndGun) && M.StartsWith(TEXT("Blow")) && Taken)
	{
		// she has no use for it beyond this
		DropIn = 0.34f;
	}
}

void UDHGrappleSubsystem::Harm(ACharacter* Lead, ACharacter* Him, FName Name, FName What)
{
	using namespace DHGrappleLocal;
	UDHVitalsComponent* V = UDHVitalsComponent::Of(Him);
	const FString Pair = Name.ToString(), Mark = What.ToString();
	for (const FHarm& Row : Table)
	{
		if (Pair != Row.Pair || Mark != Row.Mark || !V || !V->IsAlive())
		{
			continue;
		}
		FDHHit H;
		H.Damage = Row.Damage >= 0.f ? Row.Damage : V->Rank >= EDHRank::Veteran ? V->MaxHealth / 3.f : 2.f * V->MaxHealth / FMath::Max(V->HurtShare, 0.1f);
		H.Kind = EDHHitKind::Heavy;
		// what it does to his feet is drawn: the hit itself moves nobody, or he would be torn out of the hold
		H.Stagger = 0.f;
		// only the last blow of it can end him, so that no hold goes on with somebody who has fallen out of it
		bool bMore = false;
		for (const FHarm* Next = &Row + 1; Next < Table + UE_ARRAY_COUNT(Table); ++Next)
		{
			bMore |= Pair == Next->Pair;
		}
		if (bMore)
		{
			H.Damage = FMath::Min(H.Damage, FMath::Max(V->GetFraction() * V->MaxHealth - 1.f, 0.f) / FMath::Max(V->HurtShare, 1.f));
		}
		H.bBlockable = false;
		H.HeadScale = H.LimbScale = 1.f;
		H.Direction = (Him->GetActorLocation() - Lead->GetActorLocation()).GetSafeNormal2D();
		H.Point = Him->GetMesh()->GetBoneLocation(FName(Row.Bone));
		H.Limb = FName(Row.Bone);
		H.Tool = FName(Row.Tool);
		H.Causer = Lead;
		H.By = Lead->GetController();
		V->ApplyHit(H);
		if (Row.Stop > 0.f)
		{
			const float Hang = FDHImpact::Blow(H, Lead, Him, Row.Stop, Row.Shake);
			if (UDHPairSubsystem* Pairs = GetWorld()->GetSubsystem<UDHPairSubsystem>(); Pairs && Hang > 0.f)
			{
				Pairs->Hold(Lead, Hang);
			}
		}
	}
}

// ---------------------------------------------------------------------------------------------- his gun
void UDHGrappleSubsystem::Take(ACharacter* Lead, ACharacter* Him)
{
	UDHArmsComponent* Arms = DHGrappleLocal::Part<UDHArmsComponent>(Him);
	Drop();
	UStaticMeshComponent* Gun = Arms ? Arms->Rob() : nullptr;
	if (!Gun)
	{
		return;
	}
	++Guns;
	Told.Add(TEXT("Disarm"));
	// their hands are alike: it lies in hers as it lay in his
	const FName Bone = Gun->GetAttachSocketName();
	const FTransform As = Gun->GetRelativeTransform();
	Gun->AttachToComponent(Lead->GetMesh(), FAttachmentTransformRules::KeepRelativeTransform, Bone);
	Gun->SetRelativeTransform(As);
	Taken = Gun;
	Holder = Lead;
	DropIn = 1.2f;
}

void UDHGrappleSubsystem::Knock(ACharacter* Lead, ACharacter* Him, FName Name)
{
	using namespace DHGrappleLocal;
	UDHArmsComponent* Arms = Part<UDHArmsComponent>(Him);
	const UDHVitalsComponent* His = UDHVitalsComponent::Of(Him);
	// who has been through many fights keeps hold of it even on his back
	if (!Arms || !Arms->GetWeapon() || !His || His->Rank >= EDHRank::Elite)
	{
		return;
	}
	const FVector Hand = Him->GetMesh()->GetBoneLocation(TEXT("hand_r"));
	Drop();
	UStaticMeshComponent* Gun = Arms->Rob();
	if (!Gun)
	{
		return;
	}
	++Guns;
	Told.Add(TEXT("Knock"));
	Taken = Gun;
	Holder = Lead;
	Drop();
	FDHImpact::Move(TEXT("Disarm"), Lead, Hand, 0.6f);
	UDHMomentumSubsystem::Feed(Lead, EDHFeat::Disarm, Name, Him);
}

void UDHGrappleSubsystem::Drop()
{
	UStaticMeshComponent* Gun = Taken;
	Taken = nullptr;
	if (!Gun || !IsValid(Gun))
	{
		return;
	}
	UStaticMesh* Mesh = Gun->GetStaticMesh();
	FTransform At = Gun->GetComponentTransform();
	const ACharacter* By = Holder.Get();
	const FVector Speed = By ? By->GetActorRightVector() * 130. + FVector(0, 0, 90) : FVector::ZeroVector;
	const UBodySetup* Body = Mesh ? Mesh->GetBodySetup() : nullptr;
	const bool bFalls = Body && Body->AggGeom.GetElementCount() > 0;
	if (!bFalls)
	{
		// nothing to roll with: it is laid down flat
		FHitResult H;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(DHGrapple), false, By);
		if (GetWorld()->LineTraceSingleByObjectType(H, At.GetLocation(), At.GetLocation() - FVector(0, 0, 300), FCollisionObjectQueryParams(ECC_WorldStatic), Q))
		{
			At.SetLocation(H.ImpactPoint + FVector(0, 0, 3));
			At.SetRotation(FRotator(0, At.Rotator().Yaw, 90).Quaternion());
		}
	}
	FActorSpawnParameters P;
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	P.ObjectFlags |= RF_Transient;
	if (AStaticMeshActor* A = Mesh ? GetWorld()->SpawnActor<AStaticMeshActor>(At.GetLocation(), At.Rotator(), P) : nullptr)
	{
		UStaticMeshComponent* C = A->GetStaticMeshComponent();
		A->SetMobility(EComponentMobility::Movable);
		C->SetStaticMesh(Mesh);
		for (int32 i = 0; i < Gun->GetNumMaterials(); ++i)
		{
			C->SetMaterial(i, Gun->GetMaterial(i));
		}
		A->SetActorScale3D(At.GetScale3D());
		C->SetCollisionProfileName(bFalls ? TEXT("PhysicsActor") : TEXT("NoCollision"));
		C->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
		C->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
		if (bFalls)
		{
			C->SetSimulatePhysics(true);
			C->SetPhysicsLinearVelocity(Speed);
			C->SetPhysicsAngularVelocityInDegrees(FVector(120, 260, 60));
		}
		// a barrel or a shell is a part of its own
		TArray<USceneComponent*> Parts;
		Gun->GetChildrenComponents(true, Parts);
		for (USceneComponent* Each : Parts)
		{
			UStaticMeshComponent* Of = Cast<UStaticMeshComponent>(Each);
			if (Of && Of->GetStaticMesh() && Of->IsVisible())
			{
				UStaticMeshComponent* N = NewObject<UStaticMeshComponent>(A);
				N->SetMobility(EComponentMobility::Movable);
				N->SetStaticMesh(Of->GetStaticMesh());
				for (int32 i = 0; i < Of->GetNumMaterials(); ++i)
				{
					N->SetMaterial(i, Of->GetMaterial(i));
				}
				N->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				N->SetupAttachment(C);
				N->RegisterComponent();
				N->SetRelativeTransform(Of->GetComponentTransform().GetRelativeTransform(Gun->GetComponentTransform()));
			}
		}
		A->SetLifeSpan(40.f);
	}
	TArray<USceneComponent*> Rest;
	Gun->GetChildrenComponents(true, Rest);
	for (USceneComponent* Each : Rest)
	{
		Each->DestroyComponent();
	}
	Gun->DestroyComponent();
}

// ---------------------------------------------------------------------------------------------- what comes of it
void UDHGrappleSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (Told.Num() > 32)
	{
		Told.RemoveAt(0, Told.Num() - 32);
	}
	if (Taken && (DropIn -= DeltaTime) <= 0.f)
	{
		Drop();
	}
	for (int32 i = Thrown.Num() - 1; i >= 0; --i)
	{
		FThrown& T = Thrown[i];
		ACharacter* Who = T.Who.Get();
		ACharacter* By = T.By.Get();
		T.Left -= DeltaTime;
		if (!Who || !By || T.Left <= 0.f)
		{
			Thrown.RemoveAt(i);
			continue;
		}
		const FVector At = Who->GetMesh()->GetBoneLocation(TEXT("spine_02"));
		const FVector Went = DeltaTime > UE_SMALL_NUMBER ? (At - T.Was) / DeltaTime : FVector::ZeroVector;
		T.Was = At;
		if (Went.Size2D() < 110.)
		{
			continue;
		}
		const UDHVitalsComponent* His = UDHVitalsComponent::Of(Who);
		for (TActorIterator<ACharacter> It(GetWorld()); It; ++It)
		{
			UDHVitalsComponent* V = *It != Who && *It != By ? UDHVitalsComponent::Of(*It) : nullptr;
			const FVector To = It->GetActorLocation() - At;
			if (!V || !V->IsAlive() || !His || V->Team != His->Team || To.SizeSquared2D() > FMath::Square(72.) || FMath::Abs(To.Z) > 130. || T.Met.Contains(*It))
			{
				continue;
			}
			T.Met.Add(*It);
			++Struck;
			Told.Add(TEXT("Struck"));
			FDHHit H;
			H.Damage = 14.f;
			H.Kind = EDHHitKind::Heavy;
			H.Stagger = V->Rank >= EDHRank::Elite ? 1.1f * V->Poise : 2.1f * V->Poise;
			H.Push = 300.f;
			H.bBlockable = false;
			H.HeadScale = H.LimbScale = 1.f;
			H.Direction = Went.GetSafeNormal2D();
			H.Point = It->GetActorLocation() + FVector(0, 0, 20);
			H.Tool = TEXT("Shoulder");
			H.Causer = By;
			H.By = By->GetController();
			V->ApplyHit(H);
			FDHImpact::Move(TEXT("Floor"), *It, H.Point, 0.7f);
			UDHMomentumSubsystem::Feed(By, EDHFeat::Environment, TEXT("Thrown"), *It);
		}
	}
	for (auto It = Tried.CreateIterator(); It; ++It)
	{
		if (!It.Key().IsValid())
		{
			It.RemoveCurrent();
		}
	}
}

FString UDHGrappleSubsystem::Report(const UObject* World)
{
	const UWorld* W = World ? World->GetWorld() : nullptr;
	const UDHGrappleSubsystem* Me = W ? W->GetSubsystem<UDHGrappleSubsystem>() : nullptr;
	return Me ? FString::Printf(TEXT("begun %d, refused %d, last %s, walls %d, struck by a thrown man %d, guns taken %d, struggles won %d lost %d"), Me->Begun, Me->Refused, *Me->Last.ToString(), Me->Walls, Me->Struck, Me->Guns, Me->Won, Me->Lost) : FString(TEXT("no world"));
}
