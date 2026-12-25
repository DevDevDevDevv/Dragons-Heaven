#include "DHSneakComponent.h"

#include "DHImpact.h"
#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "DHArmsComponent.h"
#include "DHAvocet.h"
#include "DHBlast.h"
#include "DHCameraShake.h"
#include "DHClimbComponent.h"
#include "DHCombatComponent.h"
#include "DHCoverComponent.h"
#include "DHFighter.h"
#include "DHFightComponent.h"
#include "DHGunComponent.h"
#include "DHInteract.h"
#include "DHKeys.h"
#include "DHRestComponent.h"
#include "DHVents.h"
#include "DHVitalsComponent.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"

#define LOCTEXT_NAMESPACE "DHSneak"

/** One way of taking somebody down, as drawn in ArtCollection/Tools/av_take.py and av_quiet.py: START, ROOT, LET and CUES there are the numbers here. */
struct FDHTaking
{
	struct FCue
	{
		float At;
		const TCHAR* Sound;
		/** How much the view feels of it. */
		float Shake;
	};
	const TCHAR* Name;
	/** The moment his own weight takes him, seconds. */
	float Let;
	/** Where she ends: behind him and to his right, cm, and turned by so much; and between which seconds she goes there. */
	FVector2D To;
	float Turn, Begins, Ends;
	/** Where he will lie: ahead of where he stood, cm. 0: on the spot. */
	float Falls;
	FCue Cue[5];
	/** Where she begins, as To, and how she is turned there; what it takes; and how gladly it is used where it can be. */
	FVector2D From = FVector2D(46, 0);
	float FromTurn = 0.f;
	enum ENeed { Back, Beside, AWall, Down, AStaff, AnEdge } Need = Back;
	float Glad = 1.f;
};

namespace DHSneakLocal
{
	const FDHTaking Ways[] = {
		{TEXT("Hold"), 2.42f, FVector2D(74, -24), 0.f, 2.45f, 2.95f, 0.f,
			{{0.10f, TEXT("SW_DH_TakeReach"), 0.f}, {0.24f, TEXT("SW_DH_TakeGrab"), 0.35f}, {0.62f, TEXT("SW_DH_TakeChoke"), 0.f}, {2.10f, TEXT("SW_DH_TakeDrop"), 0.45f}}},
		{TEXT("Kick"), 0.90f, FVector2D(10, -46), 8.f, 0.50f, 1.00f, 135.f,
			{{0.10f, TEXT("SW_DH_TakeReach"), 0.f}, {0.30f, TEXT("SW_DH_TakeBlow"), 0.9f}, {0.47f, TEXT("SW_DH_TakeBone"), 0.6f}, {0.82f, TEXT("SW_DH_TakeDrop"), 1.3f}}},
		{TEXT("Throw"), 0.74f, FVector2D(76, 62), -78.f, 0.30f, 0.90f, -175.f,
			{{0.10f, TEXT("SW_DH_TakeReach"), 0.f}, {0.22f, TEXT("SW_DH_TakeGrab"), 0.4f}, {0.70f, TEXT("SW_DH_TakeDrop"), 1.6f}, {1.16f, TEXT("SW_DH_TakeBlow"), 1.1f}}},
		{TEXT("Side"), 0.86f, FVector2D(4, -72), 70.f, 0.50f, 1.20f, 135.f,
			{{0.10f, TEXT("SW_DH_TakeReach"), 0.f}, {0.18f, TEXT("SW_DH_TakeGrab"), 0.35f}, {0.43f, TEXT("SW_DH_TakeBlow"), 1.f}, {1.00f, TEXT("SW_DH_TakeDrop"), 0.6f}},
			FVector2D(10, -70), 90.f, FDHTaking::Beside},
		{TEXT("SideR"), 0.86f, FVector2D(4, 72), -70.f, 0.50f, 1.20f, 135.f,
			{{0.10f, TEXT("SW_DH_TakeReach"), 0.f}, {0.18f, TEXT("SW_DH_TakeGrab"), 0.35f}, {0.43f, TEXT("SW_DH_TakeBlow"), 1.f}, {1.00f, TEXT("SW_DH_TakeDrop"), 0.6f}},
			FVector2D(10, 70), -90.f, FDHTaking::Beside},
		{TEXT("Wall"), 0.92f, FVector2D(62, 16), 0.f, 0.90f, 1.40f, 0.f,
			{{0.10f, TEXT("SW_DH_TakeReach"), 0.f}, {0.16f, TEXT("SW_DH_TakeGrab"), 0.35f}, {0.40f, TEXT("SW_DH_TakeBlow"), 1.5f}, {1.10f, TEXT("SW_DH_TakeDrop"), 0.6f}},
			FVector2D(56, 6), 0.f, FDHTaking::AWall, 10.f},
		{TEXT("Low"), 0.70f, FVector2D(4, 42), 0.f, 0.90f, 1.95f, 150.f,
			{{0.10f, TEXT("SW_DH_TakeReach"), 0.f}, {0.18f, TEXT("SW_DH_TakeGrab"), 0.4f}, {0.62f, TEXT("SW_DH_TakeDrop"), 1.6f}, {1.24f, TEXT("SW_DH_TakeBlow"), 1.1f}},
			FVector2D(66, 0), 0.f, FDHTaking::Down, 1.5f},
		{TEXT("Shaft"), 2.42f, FVector2D(74, -24), 0.f, 2.45f, 2.95f, 0.f,
			{{0.10f, TEXT("SW_DH_TakeReach"), 0.f}, {0.24f, TEXT("SW_DH_TakeGrab"), 0.35f}, {0.62f, TEXT("SW_DH_TakeChoke"), 0.f}, {2.10f, TEXT("SW_DH_TakeDrop"), 0.45f}},
			FVector2D(53, 0), 0.f, FDHTaking::AStaff, 6.f},
		{TEXT("Edge"), 0.60f, FVector2D(76, 2), 0.f, 0.95f, 1.45f, 0.f,
			{{0.10f, TEXT("SW_DH_TakeReach"), 0.f}, {0.16f, TEXT("SW_DH_TakeGrab"), 0.35f}, {0.40f, TEXT("SW_DH_TakeBlow"), 1.1f}},
			FVector2D(66, 0), 0.f, FDHTaking::AnEdge, 14.f},
	};
	/** The wall he is thrown at, ahead of him as it was drawn, how much nearer or further it may be, cm; and when he goes that way, seconds. */
	constexpr float WallAt = 44.f, WallNear = 6.f, WallFar = 42.f, WallFrom = 0.20f, WallTo = 0.40f;
	/** The same for the edge he is sent over, and how deep it has to be. */
	constexpr float EdgeAt = 62.f, EdgeNear = 14.f, EdgeFar = 60.f, EdgeDeep = 240.f;
	/** For tests: always this one. */
	TAutoConsoleVariable<FString> CVarTake(TEXT("dh.Take"), TEXT(""), TEXT("Hold, Kick, Throw, Side, SideR, Wall, Low, Shaft or Edge: the takedown she uses, whether there is room or not. Empty: she chooses."));

	/** Seconds: to step up behind him, to kneel down beside him or at a lock; and the moments of the lift at which he leaves the ground and is up. */
	constexpr float Steps = 0.18f, Kneels = 0.35f, Leaves = 0.42f, Up = 0.86f;
	/** Two rungs, one turn of the clip, cm. */
	constexpr float Rungs = 68.f;
}

UDHSneakComponent::UDHSneakComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	// after she has been moved, so that whoever hangs on her goes with her
	PrimaryComponentTick.TickGroup = TG_PrePhysics;
}

ADHAvocet* UDHSneakComponent::Her() const
{
	return Cast<ADHAvocet>(GetOwner());
}

FVector UDHSneakComponent::Feet() const
{
	const ADHAvocet* A = Her();
	return A->GetActorLocation() - FVector(0, 0, A->GetSimpleCollisionHalfHeight());
}

USceneComponent* UDHSneakComponent::Floor() const
{
	return Cast<USceneComponent>(Her()->GetMovementBaseObject());
}

void UDHSneakComponent::BeginPlay()
{
	Super::BeginPlay();
	if (UDHInteractSubsystem* Use = UDHInteractSubsystem::Get(this))
	{
		Use->Ask(this, [this](const ADHAvocet& A, const FVector& At, TArray<FDHUse>& Out)
		{
			if (&A == GetOwner())
			{
				Offers(A, At, Out);
			}
		});
	}
}

void UDHSneakComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UDHInteractSubsystem* Use = UDHInteractSubsystem::Get(this))
	{
		Use->Forget(this);
	}
	Super::EndPlay(Reason);
}

UAnimSequence* UDHSneakComponent::Clip(FName Name) const
{
	const TObjectPtr<UAnimSequence>* C = Clips.Find(Name);
	return C ? C->Get() : nullptr;
}

// ---------------------------------------------------------------------------------------------- what the use key can do
ADHFighter* UDHSneakComponent::Open() const
{
	const UDHStealthSubsystem* S = UDHStealthSubsystem::Get(this);
	const ADHAvocet* A = Her();
	if (!S || !A || Mode != EDHSneak::None || !A->GetCharacterMovement()->IsMovingOnGround())
	{
		return nullptr;
	}
	ADHFighter* Best = nullptr;
	float Near = 150.f;
	for (const TWeakObjectPtr<UDHSensesComponent>& G : S->All())
	{
		ADHFighter* F = G.IsValid() ? G->Me() : nullptr;
		if (!F || !G->IsOpen(A->GetActorLocation()))
		{
			continue;
		}
		const FVector To = F->GetActorLocation() - A->GetActorLocation();
		if (FMath::Abs(To.Z) < 70. && To.Size2D() < Near && (To.GetSafeNormal2D() | A->GetActorForwardVector()) > 0.35f)
		{
			Best = F;
			Near = To.Size2D();
		}
	}
	return Best;
}

void UDHSneakComponent::Offers(const ADHAvocet& A, const FVector& At, TArray<FDHUse>& Out)
{
	const auto Give = [&](int32 Rank, const FText& What, const FText& About, TFunction<bool()> Do)
	{
		FDHUse& U = Out.AddDefaulted_GetRef();
		U.At = At;
		U.Rank = Rank;
		U.What = What;
		U.About = About;
		U.Do = MoveTemp(Do);
	};
	if (Mode == EDHSneak::Haul)
	{
		FVector G;
		const UDHStealthSubsystem* S = UDHStealthSubsystem::Get(this);
		const bool bHide = S && Ground(G) && S->IsHide(G);
		Give(90, LOCTEXT("Lay", "Lay down"), bHide ? LOCTEXT("LayHide", "nobody looks here") : FText(), [this] { return LayDown(); });
		return;
	}
	if (Mode != EDHSneak::None || A.Rest->GetShare() > 0.05f)
	{
		return;
	}
	if (Open())
	{
		Give(80, LOCTEXT("Take", "Take down"), LOCTEXT("TakeAbout", "quietly, from behind"), [this] { return Take(Open()); });
		return;
	}
	ADHFighter* Lies = nullptr;
	float Near = 140.f;
	for (TActorIterator<ADHFighter> It(GetWorld()); It; ++It)
	{
		if (It->CanBeCarried())
		{
			const FVector To = It->GetMesh()->GetBoneLocation(TEXT("spine_01")) - At;
			if (To.Size2D() < Near && FMath::Abs(To.Z) < 90. && (To.GetSafeNormal2D() | A.GetActorForwardVector()) > 0.1f)
			{
				Lies = *It;
				Near = To.Size2D();
			}
		}
	}
	if (Lies)
	{
		Give(20, LOCTEXT("Lift", "Pick up"), LOCTEXT("LiftAbout", "and carry off"), [this, W = TWeakObjectPtr<ADHFighter>(Lies)] { return PickUp(W.Get()); });
	}
}

// ---------------------------------------------------------------------------------------------- beginning and ending
void UDHSneakComponent::Begin(EDHSneak To)
{
	ADHAvocet* A = Her();
	Mode = To;
	bLedged = To == EDHSneak::Ledge;
	Clock = 0.f;
	if (UDHCombatComponent* Fights = A->FindComponentByClass<UDHCombatComponent>())
	{
		Fights->SetPaired(To == EDHSneak::Take);
	}
	bInside = bHasHim = false;
	From = FDHSpot(Floor(), A->GetActorLocation(), A->GetActorRotation().Yaw);
	Wish = FVector2D::ZeroVector;
	WasHit = A->Vitals->SinceHit();
	A->Cover->Leave();
	A->StopJumping();
	A->Fight->SetBlock(false);
	A->Fight->SetIntent(FVector::ZeroVector, false);
	A->Gun->SetAim(false);
}

bool UDHSneakComponent::Take(ADHFighter* Who)
{
	ADHAvocet* A = Her();
	if (!Who || Mode != EDHSneak::None || !A->Combat->CanAct())
	{
		return false;
	}
	A->MoveIgnoreActorAdd(Who);
	How = Choose(*Who);
	if (!(How ? Who->Seize(A, false, Clip(FName(FString(TEXT("Taken")) + How->Name))) : Who->Subdue(A, false, Clip(TEXT("Taken")))))
	{
		A->MoveIgnoreActorRemove(Who);
		return false;
	}
	Begin(EDHSneak::Take);
	if (!How || How->Need != FDHTaking::AStaff)
	{
		A->Arms->Stow();
	}
	Him = Who;
	bLow = true;
	if (How)
	{
		Last = How;
		// where he stood when it began: once he falls, his actor goes with his hips
		Goal = FDHSpot(Floor(), Who->GetActorLocation(), Who->GetActorRotation().Yaw);
		const FVector To = Goal.World() + FRotator(0, Goal.WorldYaw(), 0).RotateVector(FVector(-How->From.X, How->From.Y, 0));
		Further = 0.f;
		if (How->Need == FDHTaking::AWall)
		{
			WallAhead(*Who, Further);
		}
		else if (How->Need == FDHTaking::AnEdge)
		{
			EdgeAhead(*Who, Further);
		}
		Reaches = FMath::Clamp(FVector::Dist2D(To, A->GetActorLocation()) / 380.f, 0.1f, 0.4f);
	}
	FDHNoise::Make(this, Who->GetActorLocation(), 2.2f, A);
	return true;
}

bool UDHSneakComponent::EdgeAhead(const ADHFighter& Who, float& Off) const
{
	using namespace DHSneakLocal;
	const FVector Way = Who.GetActorForwardVector().GetSafeNormal2D();
	const FVector Feet_ = Who.GetActorLocation() - FVector(0, 0, Who.GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHTake), false, GetOwner());
	Q.AddIgnoredActor(&Who);
	FCollisionObjectQueryParams Solid(ECC_WorldStatic);
	Solid.AddObjectTypesToQuery(ECC_WorldDynamic);
	FHitResult H;
	// no railing, no parapet
	for (const double High : {42., 88., 140.})
	{
		const FVector Eye = Feet_ + FVector(0, 0, High);
		if (GetWorld()->SweepSingleByObjectType(H, Eye, Eye + Way * (EdgeAt + EdgeFar + 50.f), FQuat::Identity, Solid, FCollisionShape::MakeSphere(20.f), Q))
		{
			return false;
		}
	}
	const auto Deep = [&](float Ahead)
	{
		const FVector Top = Feet_ + Way * Ahead + FVector(0, 0, 40);
		return !GetWorld()->LineTraceSingleByObjectType(H, Top, Top - FVector(0, 0, 40.f + EdgeDeep), Solid, Q);
	};
	for (float Ahead = EdgeAt - EdgeNear; Ahead <= EdgeAt + EdgeFar; Ahead += 6.f)
	{
		if (Deep(Ahead))
		{
			Off = FMath::Max(Ahead - EdgeAt, 0.f);
			// a gap he would only stumble over is none
			return Deep(Ahead + 25.f) && Deep(Ahead + 50.f) && !Deep(0.f);
		}
	}
	return false;
}

bool UDHSneakComponent::WallAhead(const ADHFighter& Who, float& Off) const
{
	using namespace DHSneakLocal;
	const FVector Way = Who.GetActorForwardVector().GetSafeNormal2D(), At = Who.GetActorLocation();
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHTake), false, GetOwner());
	Q.AddIgnoredActor(&Who);
	FCollisionObjectQueryParams Solid(ECC_WorldStatic);
	Solid.AddObjectTypesToQuery(ECC_WorldDynamic);
	// at his hips, his chest and his brow it has to be the same upright thing
	float Near = 1.e4f, Most = 0.f;
	for (const double High : {-5., 40., 68.})
	{
		FHitResult H;
		const FVector Eye = At + FVector(0, 0, High);
		if (!GetWorld()->LineTraceSingleByObjectType(H, Eye, Eye + Way * (WallAt + WallFar), Solid, Q) || (H.ImpactNormal | Way) > -0.9)
		{
			return false;
		}
		Near = FMath::Min(Near, H.Distance);
		Most = FMath::Max(Most, H.Distance);
	}
	Off = Near - WallAt;
	return Most - Near < 10.f && Off > -WallNear;
}

const FDHTaking* UDHSneakComponent::Choose(const ADHFighter& Who) const
{
	using namespace DHSneakLocal;
	const FString Asked = CVarTake.GetValueOnGameThread();
	const FTransform His(FRotator(0, Who.GetActorRotation().Yaw, 0), Who.GetActorLocation() - FVector(0, 0, Who.GetCapsuleComponent()->GetScaledCapsuleHalfHeight()));
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHTake), false, GetOwner());
	Q.AddIgnoredActor(&Who);
	FCollisionObjectQueryParams Solid(ECC_WorldStatic);
	Solid.AddObjectTypesToQuery(ECC_WorldDynamic);
	// free all the way at the height of the knees and of the hips, and ground to lie or stand on where it ends
	const auto Free = [&](const FVector2D& To)
	{
		FHitResult H;
		for (const float High : {42.f, 88.f})
		{
			if (GetWorld()->SweepSingleByObjectType(H, His.TransformPosition(FVector(0, 0, High)), His.TransformPosition(FVector(To, High)), FQuat::Identity, Solid, FCollisionShape::MakeSphere(24.f), Q))
			{
				return false;
			}
		}
		const FVector End = His.TransformPosition(FVector(To, 0));
		return GetWorld()->LineTraceSingleByObjectType(H, End + FVector(0, 0, 42), End - FVector(0, 0, 32), Solid, Q);
	};
	// not the same twice running, unless it is the place itself that asks for it
	const auto Glad = [&](const FDHTaking& W) { return W.Glad * (&W != Last ? 1.f : W.Need == FDHTaking::AnEdge || W.Need == FDHTaking::AWall ? 0.6f : 0.1f); };
	const FDHTaking* Can[UE_ARRAY_COUNT(Ways)];
	int32 Num = 0;
	float Sum = 0.f;
	// where she comes from, in his eyes: behind him, or at one of his shoulders
	const FVector2D Comes = FVector2D(His.InverseTransformPosition(GetOwner()->GetActorLocation())).GetSafeNormal();
	const bool bBeside = Comes.X > -0.55f;
	static const FName Spear(TEXT("Spear_"));
	const bool bStaff = Her()->Fight->GetStyle() == Spear;
	for (const FDHTaking& W : Ways)
	{
		if (!Clip(FName(FString(TEXT("Take")) + W.Name)) || !Clip(FName(FString(TEXT("Taken")) + W.Name)))
		{
			continue;
		}
		if (Asked == W.Name)
		{
			return &W;
		}
		float Off = 0.f;
		if ((W.Need == FDHTaking::Beside) != bBeside || (bBeside && (W.From.Y > 0.f) != (Comes.Y > 0.f)) || (W.Need == FDHTaking::AWall && !WallAhead(Who, Off))
			|| (W.Need == FDHTaking::AnEdge && !EdgeAhead(Who, Off))
			|| (W.Need == FDHTaking::Down && !IsLow()) || (W.Need == FDHTaking::AStaff && !bStaff))
		{
			continue;
		}
		if (W.Falls != 0.f && (!Free(FVector2D(W.Falls, 0)) || !Free(FVector2D(-W.To.X, W.To.Y))))
		{
			continue;
		}
		Can[Num++] = &W;
		Sum += Glad(W);
	}
	if (!Num && bBeside)
	{
		// no room for him to fall where he looks: she steps round behind him
		return &Ways[0];
	}
	float At = FMath::FRand() * Sum;
	for (int32 i = 0; i < Num; ++i)
	{
		At -= Glad(*Can[i]);
		if (At <= 0.f || i == Num - 1)
		{
			return Can[i];
		}
	}
	return nullptr;
}

/** She and he in one frame, his: whatever the ground under them does, her hands stay where they were drawn. */
void UDHSneakComponent::Taking(ADHFighter& Who, float Dt)
{
	using namespace DHSneakLocal;
	ADHAvocet* A = Her();
	const float T = Clock - Reaches, Yaw = Goal.WorldYaw();
	const float K = FMath::SmoothStep(How->Begins, How->Ends, T);
	const FVector2D Off = FMath::Lerp(How->From, How->To, K);
	// a wall that is further off: both go that much further with the push
	const float Push = Further * FMath::SmoothStep(WallFrom, WallTo, T);
	FVector At = Goal.World() + FRotator(0, Yaw, 0).RotateVector(FVector(Push - Off.X, Off.Y, 0));
	float Turn = Yaw + FMath::Lerp(How->FromTurn, How->Turn, K);
	if (T < 0.f)
	{
		const float Near = FMath::SmoothStep(0.f, 1.f, Clock / Reaches);
		At = FMath::Lerp(From.World(), At, Near);
		Turn = From.WorldYaw() + FMath::FindDeltaAngleDegrees(From.WorldYaw(), Turn) * Near;
	}
	const float Half = A->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	FHitResult H;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHTake), false, A);
	Q.AddIgnoredActor(&Who);
	At.Z = A->GetActorLocation().Z;
	if (GetWorld()->LineTraceSingleByObjectType(H, At, At - FVector(0, 0, Half + 45.f), FCollisionObjectQueryParams(ECC_WorldStatic), Q))
	{
		At.Z = H.ImpactPoint.Z + Half + 2.f;
	}
	A->SetActorLocation(At, true);
	A->SetActorRotation(FRotator(0, Turn, 0));
	A->GetCharacterMovement()->Velocity = FVector::ZeroVector;
	if (T < 0.f)
	{
		Show(TEXT("Go"), Dt, 1.3f, true, 9.f);
		return;
	}
	const FName Mine(FString(TEXT("Take")) + How->Name);
	Show(Mine, Dt, 1.f, false, 9.f);
	if (Who.IsLed())
	{
		if (Further != 0.f)
		{
			const FVector Stands = Goal.World() + FRotator(0, Yaw, 0).RotateVector(FVector(Push, 0, 0));
			Who.SetActorLocation(FVector(Stands.X, Stands.Y, Who.GetActorLocation().Z));
		}
		Who.Lead(T);
		if (T >= How->Let)
		{
			Who.LetGo();
		}
	}
	for (const FDHTaking::FCue& C : How->Cue)
	{
		if (C.Sound && C.At <= T && C.At > T - Dt)
		{
			FDHStock::Play(this, C.Sound, Who.GetMesh()->GetBoneLocation(C.Shake > 0.8f ? TEXT("spine_02") : TEXT("neck_01")), 1.f, FMath::FRandRange(0.95f, 1.05f), 2600.f);
			if (C.Shake > 0.8f && !FCString::Strcmp(How->Name, TEXT("Wall")))
			{
				FDHImpact::Move(TEXT("Wall"), &Who, Who.GetMesh()->GetBoneLocation(TEXT("spine_03")), 1.f);
			}
			APlayerController* P = Cast<APlayerController>(A->GetController());
			if (P && C.Shake > 0.f)
			{
				P->ClientStartCameraShake(UDHShakeBlow::StaticClass(), C.Shake);
			}
		}
	}
	const UAnimSequence* C = Clip(Mine);
	if (T > (C ? C->GetPlayLength() : 2.f) - 0.1f)
	{
		Who.LetGo();
		A->MoveIgnoreActorRemove(&Who);
		Him = nullptr;
		Mode = EDHSneak::None;
		bLow = true;
	}
}

bool UDHSneakComponent::PickUp(ADHFighter* Who)
{
	ADHAvocet* A = Her();
	if (!Who || !Who->CanBeCarried() || Mode != EDHSneak::None || !A->Combat->CanAct())
	{
		return false;
	}
	Begin(EDHSneak::Lift);
	Him = Who;
	A->Arms->Stow();
	Who->Claim();
	const FVector At = Who->GetMesh()->GetBoneLocation(TEXT("spine_01"));
	const FVector Way = (At - A->GetActorLocation()).GetSafeNormal2D();
	Goal = FDHSpot(Floor(), FVector(At.X, At.Y, A->GetActorLocation().Z) - Way * 48.f, Way.Rotation().Yaw);
	return true;
}

bool UDHSneakComponent::Ground(FVector& Out) const
{
	const ADHAvocet* A = Her();
	const FCollisionObjectQueryParams Solid(ECC_WorldStatic);
	const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHSneak), false, A);
	FHitResult H;
	const FVector Knee = Feet() + FVector(0, 0, 45.f), Way = A->GetActorForwardVector();
	const bool bWall = GetWorld()->LineTraceSingleByObjectType(H, Knee, Knee + Way * 125.f, Solid, Q);
	const FVector At = Knee + Way * FMath::Max((bWall ? H.Distance : 125.f) - 65.f, 0.f);
	if (!GetWorld()->LineTraceSingleByObjectType(H, At, At - FVector(0, 0, 110.f), Solid, Q))
	{
		return false;		// there it goes down
	}
	Out = H.ImpactPoint;
	return true;
}

bool UDHSneakComponent::LayDown(bool bAtOnce)
{
	ADHFighter* F = Him.Get();
	if (!IsLaden())
	{
		return false;
	}
	FVector At;
	if (bAtOnce || !F)
	{
		if (F && bHasHim)
		{
			F->Lay(Ground(At) ? At : Feet(), Her()->GetActorRotation().Yaw + 90.f, Clip(TEXT("Lain")));
		}
		Him = nullptr;
		Mode = EDHSneak::None;
		bHasHim = false;
		return true;
	}
	if (Mode != EDHSneak::Haul || !Ground(At))
	{
		return false;
	}
	Mode = EDHSneak::Lay;
	Clock = 0.f;
	Goal = FDHSpot(Floor(), At, Her()->GetActorRotation().Yaw + 90.f);
	return true;
}

bool UDHSneakComponent::Kneel(const FDHSpot& At)
{
	if (Mode != EDHSneak::None || !Her()->Combat->CanAct())
	{
		return false;
	}
	Begin(EDHSneak::Lock);
	Her()->Arms->Stow();
	Goal = At;
	return true;
}

bool UDHSneakComponent::Work(const FDHSpot& At)
{
	if (Mode != EDHSneak::None || !Her()->Combat->CanAct())
	{
		return false;
	}
	Begin(EDHSneak::Work);
	Her()->Arms->Stow();
	Goal = At;
	WorkClip = NAME_None;
	WorkShare = 0.f;
	return true;
}

/** Walls and gravity do not count while somebody else moves her. */
void UDHSneakComponent::Loose(bool bOn)
{
	ADHAvocet* A = Her();
	A->GetCapsuleComponent()->SetCollisionEnabled(bOn ? ECollisionEnabled::QueryOnly : ECollisionEnabled::QueryAndPhysics);
	A->GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, bOn ? ECR_Ignore : ECR_Block);
	A->GetCharacterMovement()->StopMovementImmediately();
	A->GetCharacterMovement()->SetMovementMode(bOn ? MOVE_None : MOVE_Falling);
	A->bShowGroundShadow = !bOn;
}

bool UDHSneakComponent::EnterShaft(bool bNow)
{
	if (Mode == EDHSneak::Shaft)
	{
		return true;
	}
	if (bNow)
	{
		Stop();
	}
	if (Mode != EDHSneak::None || (!bNow && !Her()->Combat->CanAct()))
	{
		return false;
	}
	Begin(EDHSneak::Shaft);
	Her()->Arms->Stow();
	ShaftIn = bNow ? 1.f : 0.f;
	ShaftSpeed = 0.f;
	Loose(true);
	return true;
}

bool UDHSneakComponent::EnterClimb()
{
	if (Mode != EDHSneak::None || !Her()->Combat->CanAct())
	{
		return false;
	}
	Begin(EDHSneak::Climb);
	Her()->Arms->Stow();
	ShaftSpeed = 0.f;
	Loose(true);
	return true;
}

bool UDHSneakComponent::EnterLedge()
{
	if (Mode != EDHSneak::None || !Her()->Combat->CanAct())
	{
		return false;
	}
	Begin(EDHSneak::Ledge);
	bLow = false;
	Her()->Arms->Stow();
	Loose(true);
	return true;
}

void UDHSneakComponent::Stop()
{
	ADHAvocet* A = Her();
	Peek = 0.f;
	if (UDHCombatComponent* Fights = A->FindComponentByClass<UDHCombatComponent>())
	{
		Fights->SetPaired(false);
	}
	const bool bLedge = Mode == EDHSneak::Ledge;
	if (Mode == EDHSneak::Shaft || Mode == EDHSneak::Climb || bLedge)
	{
		bLow = Mode == EDHSneak::Shaft;
		Loose(false);
	}
	if (IsLaden())
	{
		LayDown(true);
	}
	if (Him.IsValid())
	{
		Him->LetGo();
		A->MoveIgnoreActorRemove(Him.Get());
	}
	Him = nullptr;
	Mode = EDHSneak::None;
	bInside = false;
	if (bLedge)
	{
		A->Climb->Done();
	}
}

// ---------------------------------------------------------------------------------------------- once a frame
float UDHSneakComponent::LimitSpeed(float Want, bool bSlowly) const
{
	return Mode == EDHSneak::Haul ? HaulSpeed * (bSlowly ? 0.6f : 1.f) : IsLow() ? FMath::Min(Want, bSlowly ? SlowSpeed : LowSpeed) : Want;
}

void UDHSneakComponent::View(float& Length, FVector& Offset) const
{
	if (Mode == EDHSneak::Shaft && ShaftIn > 0.4f)
	{
		Length = 0.f;
		Offset = FVector::ZeroVector;
	}
	else if (Mode == EDHSneak::Lock)
	{
		Length = 235.f;
		Offset = FVector(0.f, 74.f, -10.f);
	}
	else if (Mode == EDHSneak::Work)
	{
		Length = 225.f;
		Offset = FVector(0.f, 62.f, 14.f);
	}
	else if (Mode == EDHSneak::Climb)
	{
		Length = 290.f;
		Offset = FVector(0.f, 52.f, 6.f);
	}
	else if (Mode == EDHSneak::Take)
	{
		Length = 235.f;
		Offset = FVector(0.f, 70.f, 0.f);
	}
	else if (Shown > 0.01f && !bLedged)
	{
		Length = FMath::Lerp(Length, Mode == EDHSneak::None ? 315.f : 330.f, Shown);
		Offset = FMath::Lerp(Offset, FVector(0.f, 58.f, Mode == EDHSneak::Haul ? 14.f : -22.f), Shown);
	}
}

bool UDHSneakComponent::Drive(APlayerController* P, float Ahead, float Side, float Dt)
{
	ADHAvocet* A = Her();
	Wish = FVector2D(Ahead, Side);
	const bool bFit = A->Vitals->IsAlive() && A->Combat->CanMove();
	if (Mode == EDHSneak::None)
	{
		if (FDHKeys::Hit(P, EDHAct::Sneak))
		{
			// behind a wall it is the cover that says how she stands; the key means what comes after it
			bLow = !bLow;
		}
		const bool bRuns = FDHKeys::Down(P, EDHAct::Sprint) && (FMath::Abs(Ahead) > 0.1f || FMath::Abs(Side) > 0.1f);
		const bool bStrikes = A->Combat->GetState() == EDHCombatState::Attack || A->Combat->GetState() == EDHCombatState::Dodge;
		if (bFit && !A->Rest->IsResting() && A->GetCharacterMovement()->IsFalling() && (FMath::Abs(Ahead) > 0.1f || FMath::Abs(Side) > 0.1f))
		{
			const FRotator Flat(0, P->GetControlRotation().Yaw, 0);
			if (A->Climb->Try(Flat.RotateVector(FVector(Ahead, Side, 0.f))))
			{
				return true;
			}
		}
		if (!bFit || bRuns || bStrikes || A->GetCharacterMovement()->IsFalling() || FDHKeys::Hit(P, EDHAct::Jump))
		{
			bLow = false;
		}
		return false;
	}
	if (Mode == EDHSneak::Shaft)
	{
		return true;
	}
	// a blow, on a ladder too, ends whatever she is at
	const float Hit = A->Vitals->SinceHit();
	if (!bFit || (Hit < WasHit && Hit < 0.3f))
	{
		Stop();
		return false;
	}
	WasHit = Hit;
	if (Mode == EDHSneak::Haul)
	{
		if (FDHKeys::Hit(P, EDHAct::Strike) || FDHKeys::Hit(P, EDHAct::Dodge) || FDHKeys::Hit(P, EDHAct::Jump) || FDHKeys::Hit(P, EDHAct::Slot2) || A->GetCharacterMovement()->IsFalling())
		{
			LayDown(true);		// both hands are needed now
			return false;
		}
		A->GetCharacterMovement()->MaxWalkSpeed = LimitSpeed(HaulSpeed, FDHKeys::Down(P, EDHAct::Walk));
		const FRotator Flat(0, P->GetControlRotation().Yaw, 0);
		const FVector Move = (Flat.RotateVector(FVector::ForwardVector) * Ahead + Flat.RotateVector(FVector::RightVector) * Side).GetClampedToMaxSize(1.f);
		if (!Move.IsNearlyZero())
		{
			A->AddMovementInput(Move);
		}
	}
	return true;
}

FTransform UDHSneakComponent::OnShoulder(const ADHFighter& Who) const
{
	const ADHAvocet* A = Her();
	// it is her chest that carries him, with every step it takes. How tall he is his capsule says: the actor says 0 while nothing can touch him,
	// and he hung at her knees
	const FTransform Me(FRotator(0, A->GetActorRotation().Yaw, 0), Feet());
	const FVector Rest = Me.TransformPosition(FVector(2.f, 0.f, 128.f));
	const FVector Moves = (A->GetMesh()->GetBoneLocation(TEXT("spine_03")) - Rest).GetClampedToMaxSize(26.f);
	return FTransform(FRotator(0, A->GetActorRotation().Yaw + 180.f, 0), Me.TransformPosition(HaulAt) + Moves + FVector(0, 0, Who.GetCapsuleComponent()->GetScaledCapsuleHalfHeight()));
}

void UDHSneakComponent::TickComponent(float Dt, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	using namespace DHSneakLocal;
	Super::TickComponent(Dt, TickType, ThisTickFunction);
	ADHAvocet* A = Her();
	if (!A)
	{
		return;
	}
	Clock += Dt;
	A->Arms->SetUpright(Mode == EDHSneak::Climb);
	if (Mode != EDHSneak::None && Mode != EDHSneak::Shaft && Mode != EDHSneak::Climb && (!A->IsPlayerControlled() || !A->Vitals->IsAlive() || A->IsHidden()))
	{
		Stop();
	}
	const auto StepTo = [&](const FVector& At, float Yaw, float Seconds)
	{
		const float K = FMath::SmoothStep(0.f, 1.f, FMath::Min(Clock / Seconds, 1.f));
		if (Clock - Dt < Seconds)
		{
			const FVector Was = From.World();
			const float WasYaw = From.WorldYaw();
			A->SetActorLocation(FVector(FMath::Lerp(Was.X, At.X, K), FMath::Lerp(Was.Y, At.Y, K), A->GetActorLocation().Z), true);
			A->SetActorRotation(FRotator(0, WasYaw + FMath::FindDeltaAngleDegrees(WasYaw, Yaw) * K, 0));
			A->GetCharacterMovement()->Velocity = FVector::ZeroVector;
		}
	};
	ADHFighter* F = Him.Get();
	if ((Mode == EDHSneak::Take || IsLaden()) && !F)
	{
		// whoever set him down has taken him away
		Mode = EDHSneak::None;
		bHasHim = false;
	}
	if (Mode == EDHSneak::Shaft || Mode == EDHSneak::Climb)
	{
		// whoever has the shaft moves her now, so that what follows shows her where she is; it may also be over with this
		UDHVentSubsystem* V = UDHVentSubsystem::Get(this);
		if (V && (V->IsInside() || V->IsClimbing()))
		{
			V->Lead(*A, Dt);
		}
		else
		{
			Stop();
		}
	}
	if (Mode == EDHSneak::Ledge)
	{
		if (!A->Climb->Lead(Dt, WorkClip, WorkShare))
		{
			Stop();
		}
	}
	const float Pace = A->GetVelocity().Size2D();
	bLedged &= Mode == EDHSneak::Ledge || (!bLow && Shown > 0.01f);
	switch (Mode)
	{
	case EDHSneak::None:
	{
		bShown = bLow && !A->Cover->IsIn() && !A->Gun->IsAiming() && !A->IsHidden() && A->Rest->GetShare() < 0.05f && !A->GetDragon() && A->Combat->CanMove() && A->GetCharacterMovement()->IsMovingOnGround();
		if (bShown && Pace > 18.f)
		{
			Show(TEXT("Go"), Dt, FMath::Clamp(Pace / 155.f, 0.4f, 1.3f));
		}
		else if (bShown)
		{
			Show(TEXT("Idle"), Dt, 1.f);
		}
		break;
	}
	case EDHSneak::Take:
	{
		if (How)
		{
			Taking(*F, Dt);
			break;
		}
		const FVector Back = F->GetActorForwardVector();
		StepTo(F->GetActorLocation() - Back * Behind, Back.Rotation().Yaw, Steps);
		Show(TEXT("Take"), Dt, 1.f, false, 9.f);
		const UAnimSequence* C = Clip(TEXT("Take"));
		if (Clock > (C ? C->GetPlayLength() : 2.7f) - 0.12f)
		{
			A->MoveIgnoreActorRemove(F);
			Him = nullptr;
			Mode = EDHSneak::None;
			bLow = true;
		}
		break;
	}
	case EDHSneak::Lift:
	{
		StepTo(Goal.World(), Goal.WorldYaw(), Kneels);
		const UAnimSequence* C = Clip(TEXT("Lift"));
		const float T = C ? C->GetPlayLength() : 1.5f, K = Clock / T;
		Show(TEXT("Lift"), Dt, 1.f, false, 7.f);
		if (K > Leaves && !bHasHim)
		{
			bHasHim = true;
			HimWas = F->GetActorTransform();
			// lying, his middle is not where his feet would be: he is taken by the middle
			const FVector Middle = F->GetMesh()->GetBoneLocation(TEXT("pelvis"));
			F->Hold(A->GetRootComponent(), NAME_None, Clip(TEXT("Hauled")));
			HimWas = FTransform(OnShoulder(*F).GetRotation(), Middle - FVector(0, 0, 8.f));
		}
		if (bHasHim)
		{
			const float Up1 = FMath::SmoothStep(0.f, 1.f, FMath::Clamp((K - Leaves) / (Up - Leaves), 0.f, 1.f));
			const FTransform To = OnShoulder(*F);
			F->SetActorTransform(FTransform(To.GetRotation(), FMath::Lerp(HimWas.GetLocation(), To.GetLocation(), Up1) + A->GetActorForwardVector() * 14.f * FMath::Sin(PI * Up1)), false, nullptr, ETeleportType::TeleportPhysics);
		}
		if (K > 0.97f)
		{
			Mode = EDHSneak::Haul;
			Clock = 0.f;
		}
		break;
	}
	case EDHSneak::Haul:
		F->SetActorTransform(OnShoulder(*F), false, nullptr, ETeleportType::TeleportPhysics);
		if (Pace > 18.f)
		{
			Show(TEXT("HaulGo"), Dt, FMath::Clamp(Pace / 130.f, 0.4f, 1.3f));
		}
		else
		{
			Show(TEXT("Haul"), Dt, 1.f);
		}
		break;
	case EDHSneak::Lay:
	{
		const float K = Clock / 1.35f;
		ShowAt(TEXT("Lift"), 1.f - K, Dt);
		A->GetCharacterMovement()->Velocity = FVector::ZeroVector;
		if (bHasHim)
		{
			const float Down = FMath::SmoothStep(0.f, 1.f, FMath::Clamp((K - 1.f + Up) / (Up - Leaves), 0.f, 1.f));
			const FTransform On = OnShoulder(*F);
			F->SetActorTransform(FTransform(On.GetRotation(), FMath::Lerp(On.GetLocation(), Goal.World() + FVector(0, 0, 10.f), Down)), false, nullptr, ETeleportType::TeleportPhysics);
			if (Down >= 1.f)
			{
				bHasHim = false;
				F->Lay(Goal.World(), Goal.WorldYaw(), Clip(TEXT("Lain")));
				FDHNoise::Make(this, Goal.World(), 2.f, A);
			}
		}
		if (K > 0.98f)
		{
			Him = nullptr;
			Mode = EDHSneak::None;
			bLow = true;
		}
		break;
	}
	case EDHSneak::Lock:
		StepTo(Goal.World(), Goal.WorldYaw(), Kneels);
		Show(TEXT("Lock"), Dt, 1.f);
		break;
	case EDHSneak::Work:
		StepTo(Goal.World(), Goal.WorldYaw(), Kneels);
		if (!WorkClip.IsNone())
		{
			ShowAt(WorkClip, WorkShare, Dt);
		}
		break;
	case EDHSneak::Shaft:
		bInside = ShaftIn > 0.6f;
		if (ShaftIn < 0.999f)
		{
			ShowAt(TEXT("In"), ShaftIn, Dt);
		}
		else if (FMath::Abs(ShaftSpeed) > 6.f)
		{
			// flat out she has a gait of its own
			const bool bFast = FMath::Abs(ShaftSpeed) > 118.f && Clip(TEXT("Scurry"));
			Show(bFast ? TEXT("Scurry") : TEXT("Crawl"), Dt, ShaftSpeed / (bFast ? 155.f : 80.f), true, 7.f);
		}
		else
		{
			Show(TEXT("CrawlIdle"), Dt, 1.f);
		}
		break;
	case EDHSneak::Ledge:
		ShowAt(WorkClip, WorkShare, Dt);
		break;
	case EDHSneak::Climb:
	{
		const UAnimSequence* C = Clip(TEXT("Climb"));
		Show(TEXT("Climb"), Dt, ShaftSpeed / Rungs * (C ? C->GetPlayLength() : 1.f), true, 6.f);
		break;
	}
	}
	const bool bOn = Mode != EDHSneak::None || bShown;
	bShown &= Mode == EDHSneak::None;
	Shown = FMath::FInterpConstantTo(Shown, bOn ? 1.f : 0.f, Dt, Mode == EDHSneak::Take || bLedged ? 8.f : 3.6f);
	Pose.Weight = Shown;
	Pose.Flat = FMath::FInterpConstantTo(Pose.Flat, (Mode == EDHSneak::Shaft && ShaftIn > 0.25f) || Mode == EDHSneak::Climb ? 1.f : 0.f, Dt, 5.f);
	Pose.Busy = FMath::FInterpConstantTo(Pose.Busy, Mode == EDHSneak::None ? 0.f : Mode == EDHSneak::Haul ? 0.4f : 1.f, Dt, 5.f);
	// in a shaft the view goes along over her back, looking past her head at what lies ahead
	if (USpringArmComponent* Arm = A->Arm)
	{
		Over = FMath::FInterpTo(Over, Mode == EDHSneak::Shaft ? FMath::SmoothStep(0.f, 0.8f, ShaftIn) : 0.f, Dt, 6.f);
		Over = Over < 0.002f ? 0.f : Over;
		const FVector Eye = A->GetActorLocation() + FRotator(0, A->GetActorRotation().Yaw, 0).RotateVector(FVector(ShaftEye.X, ShaftEye.Y, 0)) + FVector(0, 0, ShaftEye.Z - A->GetSimpleCollisionHalfHeight());
		Arm->TargetOffset = (Eye - Arm->GetComponentLocation()) * Over;
		if (Mode == EDHSneak::Shaft)
		{
			Arm->TargetArmLength = FMath::Min(Arm->TargetArmLength, 330.f * (1.f - Over));
			Arm->SocketOffset *= 1.f - Over;
		}
		if (Peek > 0.f)
		{
			const float K = FMath::SmoothStep(0.f, 1.f, Peek);
			Arm->TargetOffset = FMath::Lerp(Arm->TargetOffset, PeekAt - Arm->GetComponentLocation(), K);
			Arm->TargetArmLength = FMath::Min(Arm->TargetArmLength, 95.f * (1.f - K));
			Arm->SocketOffset *= 1.f - K;
		}
	}
}

void UDHSneakComponent::Show(FName Name, float Dt, float Rate, bool bLoop, float Blend)
{
	const UAnimSequence* Want = Clip(Name);
	if (!Want)
	{
		return;
	}
	int32 Mine = INDEX_NONE, Least = 0;
	for (int32 I = 0; I < 4; ++I)
	{
		Mine = Pose.Layer[I].Clip == Want ? I : Mine;
		Least = Pose.Layer[I].Weight < Pose.Layer[Least].Weight ? I : Least;
	}
	if (Mine == INDEX_NONE || (!bLoop && Pose.Layer[Mine].Weight <= 0.f))
	{
		Mine = Mine == INDEX_NONE ? Least : Mine;
		Pose.Layer[Mine] = {Want, 0.f, 0.f, bLoop};
	}
	if (Pose.Weight < 0.02f)
	{
		// nothing of it is to be seen yet: there is nothing to fade from
		for (FDHSneakPose::FLayer& L : Pose.Layer)
		{
			L.Weight = 0.f;
		}
		Pose.Layer[Mine].Weight = 1.f;
	}
	for (int32 I = 0; I < 4; ++I)
	{
		FDHSneakPose::FLayer& L = Pose.Layer[I];
		L.Weight = FMath::FInterpConstantTo(L.Weight, I == Mine ? 1.f : 0.f, Dt, Blend);
		if (L.Clip && (I == Mine || L.bLoop))
		{
			const float T = L.Clip->GetPlayLength(), At = L.Time + Dt * (I == Mine ? Rate : 1.f);
			L.Time = L.bLoop ? FMath::Fmod(At + T, T) : FMath::Clamp(At, 0.f, T - 0.001f);
		}
	}
}

void UDHSneakComponent::ShowAt(FName Name, float Share, float Dt)
{
	Show(Name, Dt, 0.f, false, 8.f);
	const UAnimSequence* C = Clip(Name);
	for (FDHSneakPose::FLayer& L : Pose.Layer)
	{
		if (C && L.Clip == C)
		{
			L.Time = FMath::Clamp(Share, 0.f, 0.999f) * C->GetPlayLength();
		}
	}
}

FString UDHSneakComponent::Report() const
{
	FString R = FString::Printf(TEXT("%s %.2f s, %s, shown %.2f"), *StaticEnum<EDHSneak>()->GetNameStringByValue(int64(Mode)), Clock, IsLow() ? TEXT("low") : bLow ? TEXT("means to be low") : TEXT("upright"), Shown);
	for (const FDHSneakPose::FLayer& L : Pose.Layer)
	{
		R += L.Clip && L.Weight > 0.01f ? FString::Printf(TEXT(", %s %.2f at %.2f"), *L.Clip->GetName(), L.Weight, L.Time) : FString();
	}
	return R + (Him.IsValid() ? TEXT(", with ") + Him->GetName() : FString()) + (Open() ? TEXT(", behind ") + Open()->GetName() : FString());
}

#undef LOCTEXT_NAMESPACE
