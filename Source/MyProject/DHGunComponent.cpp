#include "DHGunComponent.h"

#include "DHAirship.h"

#include "AnimationRuntime.h"
#include "Components/CapsuleComponent.h"
#include "Components/LineBatchComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DHArmsComponent.h"
#include "DHArsenal.h"
#include "DHAvocet.h"
#include "DHBlast.h"
#include "DHCameraShake.h"
#include "DHCombatComponent.h"
#include "DHCombatDraw.h"
#include "DHCombatTypes.h"
#include "DHCrowdSubsystem.h"
#include "DHFightComponent.h"
#include "DHGrenade.h"
#include "DHHoverVehicle.h"
#include "DHImpact.h"
#include "DHMech.h"
#include "DHMoveSet.h"
#include "DHSound.h"
#include "DHVitalsComponent.h"
#include "DHWeaponComponent.h"
#include "DHWeaponData.h"
#include "DHTitleSubsystem.h"
#include "Engine/Engine.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"

namespace
{
	const FName ReloadMove(TEXT("Reload"));

	/** A body to a shot: the line from the feet to the top of the head, wherever the body is, standing or lying. */
	void BodyLine(const APawn* Who, FVector& Head, FVector& Feet)
	{
		const ACharacter* C = Cast<ACharacter>(Who);
		const USkeletalMeshComponent* M = C ? C->GetMesh() : nullptr;
		if (M && M->DoesSocketExist(TEXT("head")) && M->DoesSocketExist(TEXT("foot_l")))
		{
			Feet = (M->GetSocketLocation(TEXT("foot_l")) + M->GetSocketLocation(TEXT("foot_r"))) * 0.5f;
			Head = M->GetSocketLocation(TEXT("head"));
			Head += (Head - Feet).GetSafeNormal() * 14.f;
			return;
		}
		const float Half = C ? C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 87.f;
		Feet = Who->GetActorLocation() - FVector(0, 0, Half);
		Head = Who->GetActorLocation() + FVector(0, 0, Half);
	}

	UStaticMeshComponent* Piece(AActor* Owner, USceneComponent* On, UStaticMesh* Mesh, FName Bone = NAME_None)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Owner);
		C->SetStaticMesh(Mesh);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetGenerateOverlapEvents(false);
		C->SetCanEverAffectNavigation(false);
		C->SetRenderCustomDepth(true);
		C->SetCustomDepthStencilValue(2);
		C->SetupAttachment(On, Bone);
		C->RegisterComponent();
		return C;
	}
}

UDHGunComponent::UDHGunComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	// after the body has been posed: the shot leaves the muzzle where it is drawn in this frame
	PrimaryComponentTick.TickGroup = TG_PostPhysics;
}

void UDHGunComponent::BeginPlay()
{
	Super::BeginPlay();
	Body = Cast<ACharacter>(GetOwner());
	Arms = GetOwner()->FindComponentByClass<UDHArmsComponent>();
	Fight = GetOwner()->FindComponentByClass<UDHFightComponent>();
	Combat = GetOwner()->FindComponentByClass<UDHCombatComponent>();
	HudHandle = AHUD::OnHUDPostRender.AddUObject(this, &UDHGunComponent::OnHud);
}

void UDHGunComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	AHUD::OnHUDPostRender.Remove(HudHandle);
	for (FCase& C : Cases)
	{
		if (UStaticMeshComponent* M = C.Mesh.Get())
		{
			M->DestroyComponent();
		}
	}
	Cases.Reset();
	Super::EndPlay(Reason);
}

// ---------------------------------------------------------------------------------------------- what is carried for each gun
UDHGunComponent::FStock* UDHGunComponent::Stock(int32 Slot)
{
	const UDHWeaponData* W = Arms && Arms->Carried.IsValidIndex(Slot) ? Arms->Carried[Slot].Get() : nullptr;
	if (!W || !W->HasRounds())
	{
		return nullptr;
	}
	if (Stocks.Num() < Arms->Carried.Num())
	{
		Stocks.SetNum(Arms->Carried.Num());
	}
	FStock& S = Stocks[Slot];
	if (!S.bFilled || S.Of != W)
	{
		if (S.Of != W)
		{
			S.Strip();
			S = FStock();
			S.Of = W;
		}
		S.bFilled = true;
		S.Loaded = W->bThrown ? FMath::Min(W->Spare, 1) : W->Capacity;
		S.Spare = W->bThrown ? FMath::Max(W->Spare - 1, 0) : W->Spare;
		const UDHArsenal* All = IsHers() ? UDHArsenal::Get(this) : nullptr;
		if (const int32 Kept = All ? All->Kept(UDHArsenal::IdOf(W)) : -1; Kept >= 0)
		{
			// one load of a gun she always has: nobody sets out with an empty one
			const int32 Has = W->bThrown ? Kept : FMath::Max(Kept, W->Capacity);
			S.Loaded = FMath::Min(Has, W->bThrown ? 1 : W->Capacity);
			S.Spare = Has - S.Loaded;
		}
	}
	AActor* Keeper = Machine.IsValid() ? static_cast<AActor*>(Machine.Get()) : GetOwner();
	if (Machine.IsValid() && Rider.IsValid() && Slot == Arms->GetDrawn() && !S.Held.IsValid())
	{
		S.Held = Piece(Keeper, Rider.Get(), W->Mesh, W->HandBone);
		S.Held->SetRelativeTransform(Grip(*W));
	}
	UStaticMeshComponent* Part = Machine.IsValid() ? S.Held.Get() : Arms->GetPart(Slot);
	if (Part && W->BarrelMesh && !S.Barrel.IsValid())
	{
		S.Barrel = Piece(Keeper, Part, W->BarrelMesh);
		S.Barrel->SetRelativeTransform(W->Barrel);
	}
	if (Part && S.Pieces.Num() < W->Pieces.Num())
	{
		S.Pieces.SetNum(W->Pieces.Num());
	}
	for (int32 i = 0; Part && i < W->Pieces.Num(); ++i)
	{
		const FDHGunPiece& P = W->Pieces[i];
		if (P.Mesh && !S.Pieces[i].IsValid())
		{
			S.Pieces[i] = Piece(Keeper, S.Pieces.IsValidIndex(P.On) && S.Pieces[P.On].IsValid() ? S.Pieces[P.On].Get() : Part, P.Mesh);
			S.Pieces[i]->SetRelativeTransform(P.At);
		}
	}
	if (Part && W->ShellMesh && !S.Shell.IsValid())
	{
		S.Shell = Piece(Keeper, S.Pieces.IsValidIndex(W->ShellOn) && S.Pieces[W->ShellOn].IsValid() ? S.Pieces[W->ShellOn].Get() : S.Barrel.IsValid() ? S.Barrel.Get() : Part, W->ShellMesh);
		S.Shell->SetRelativeTransform(W->Chamber);
	}
	return &S;
}

void UDHGunComponent::FStock::Strip()
{
	for (TWeakObjectPtr<UStaticMeshComponent>* P : {&Shell, &Barrel, &Held})
	{
		if (P->IsValid())
		{
			(*P)->DestroyComponent();
		}
		P->Reset();
	}
	for (TWeakObjectPtr<UStaticMeshComponent>& P : Pieces)
	{
		if (P.IsValid())
		{
			P->DestroyComponent();
		}
		P.Reset();
	}
}

void UDHGunComponent::Forget()
{
	for (FStock& S : Stocks)
	{
		S.bFilled = false;
	}
}

// ---------------------------------------------------------------------------------------------- in the saddle
void UDHGunComponent::Mount(APawn* On, USkeletalMeshComponent* With)
{
	// the pieces belong to whoever is seen: they are made anew on the other figure
	for (FStock& S : Stocks)
	{
		S.Strip();
	}
	Machine = On;
	Rider = With;
	bReach = true;
	bHold = false;
	Pulled = Up = Raise = 0.f;
}

float UDHGunComponent::LoadTime() const
{
	return Arms && !Loading.IsNone() ? Arms->ActTime(Loading) : -1.f;
}

bool UDHGunComponent::IsHers() const
{
	return Body && Body->IsA<ADHAvocet>();
}

AController* UDHGunComponent::Boss() const
{
	return Machine.IsValid() ? Machine->GetController() : Body->GetController();
}

USkeletalMeshComponent* UDHGunComponent::Figure() const
{
	return Rider.IsValid() ? Rider.Get() : Body ? Body->GetMesh() : nullptr;
}

UStaticMeshComponent* UDHGunComponent::Part(int32 Slot)
{
	return Machine.IsValid() ? Stocks.IsValidIndex(Slot) ? Stocks[Slot].Held.Get() : nullptr : Arms->GetPart(Slot);
}

FTransform UDHGunComponent::Grip(const UDHWeaponData& Gun) const
{
	const USkeletalMeshComponent* M = Figure();
	const USkeletalMesh* A = M ? M->GetSkeletalMeshAsset() : nullptr;
	const int32 Index = A ? A->GetRefSkeleton().FindBoneIndex(Gun.HandBone) : INDEX_NONE;
	return Index != INDEX_NONE ? Gun.InHand.GetRelativeTransform(FAnimationRuntime::GetComponentSpaceTransformRefPose(A->GetRefSkeleton(), Index)) : Gun.InHand;
}

FQuat UDHGunComponent::GetBore() const
{
	const UDHWeaponData* W = GetGun();
	return W ? (W->Muzzle * Grip(*W)).GetRotation() : FQuat::Identity;
}

FVector UDHGunComponent::GetMark() const
{
	const UDHWeaponData* W = GetGun();
	return W && Body ? Mark(*W) : ViewFrom + ViewAlong * 10000.f;
}

const UDHWeaponData* UDHGunComponent::GetGun() const
{
	const UDHWeaponData* W = Arms ? Arms->GetWeapon() : nullptr;
	return W && W->HasRounds() ? W : nullptr;
}

int32 UDHGunComponent::GetLoaded() const
{
	const FStock* S = Arms ? Stock(Arms->GetDrawn()) : nullptr;
	return S ? S->Loaded : 0;
}

int32 UDHGunComponent::GetSpare() const
{
	const FStock* S = Arms ? Stock(Arms->GetDrawn()) : nullptr;
	return S ? S->Spare : 0;
}

bool UDHGunComponent::Count(int32 Slot, int32& Loaded, int32& Spare) const
{
	const FStock* S = Arms ? Stock(Slot) : nullptr;
	Loaded = S ? S->Loaded : -1;
	Spare = S ? S->Spare : 0;
	return S != nullptr;
}

bool UDHGunComponent::IsReloading() const
{
	return LoadTime() >= 0.f;
}

void UDHGunComponent::Recount(int32 Slot)
{
	const UDHArsenal* All = UDHArsenal::Get(this);
	if (FStock* S = All ? Stock(Slot) : nullptr)
	{
		const UDHWeaponData& W = *Arms->Carried[Slot];
		const int32 Has = All->Rounds(UDHArsenal::IdOf(&W));
		S->Loaded = FMath::Min(W.bThrown ? 1 : S->Loaded, Has);
		S->Spare = Has - S->Loaded;
	}
}

void UDHGunComponent::Refill()
{
	for (int32 i = 0; Arms && i < Arms->Carried.Num(); ++i)
	{
		if (FStock* S = Stock(i); S && !Arms->Carried[i]->bThrown)
		{
			S->Loaded = Arms->Carried[i]->Capacity;
			S->Spare = FMath::Max(S->Spare, Arms->Carried[i]->Spare);
		}
	}
}

bool UDHGunComponent::Reload()
{
	const UDHWeaponData* W = GetGun();
	FStock* S = W ? Stock(Arms->GetDrawn()) : nullptr;
	if (!S || W->bThrown || S->Loaded >= W->Capacity || S->Spare <= 0 || IsReloading() || (Combat && !Combat->CanMove()) || (Fight && !Fight->CanStep()))
	{
		return false;
	}
	// a gun whose own clip has not been drawn is loaded with that of its hold
	for (const FName Name : {W->LoadMove, ReloadMove})
	{
		if (Arms->Act(Name, 0.12f))
		{
			Loading = Name;
			LastReload = -1.f;
			return true;
		}
	}
	return false;
}

void UDHGunComponent::SetView(const FVector& From, const FVector& Along, AActor* Held)
{
	ViewFrom = From;
	ViewAlong = Along.GetSafeNormal();
	Locked = Held;
	bView = true;
}

// ---------------------------------------------------------------------------------------------- the parts that move
void UDHGunComponent::Parts(float DeltaTime)
{
	for (int32 i = 0; Arms && i < Arms->Carried.Num(); ++i)
	{
		FStock* S = Stock(i);
		if (!S)
		{
			continue;
		}
		const UDHWeaponData& W = *Arms->Carried[i];
		if (UStaticMeshComponent* Held = S->Held.Get())
		{
			// down on the handlebar it would stand in the way of everything: it is out of sight until the arm comes up
			Held->SetHiddenInGame(i != Arms->GetDrawn() || (Raise < 0.12f && Arms->GetUpper(0).Weight < 0.12f), true);
		}
		const float T = i == Arms->GetDrawn() ? LoadTime() : -1.f;
		const FDHMove* M = T >= 0.f ? Arms->GetUpper(0).Move : nullptr;
		float Open = 0.f;
		if (M)
		{
			Open = FMath::SmoothStep(M->Mark(TEXT("open0")), M->Mark(TEXT("open1"), 0.01f), T) - FMath::SmoothStep(M->Mark(TEXT("close0"), M->Length), M->Mark(TEXT("close1"), M->Length + 0.01f), T);
		}
		UStaticMeshComponent* Barrel = S->Barrel.Get();
		if (Barrel)
		{
			Barrel->SetRelativeTransform(FTransform(FRotator(-Open * W.OpenAngle, 0.f, 0.f)) * W.Barrel);
		}
		Work(W, *S, i == Arms->GetDrawn(), Open, DeltaTime);
		UStaticMeshComponent* Shell = S->Shell.Get();
		if (!M)
		{
			if (Shell)
			{
				Shell->SetVisibility(S->bBreech);
				Shell->SetRelativeTransform(W.Chamber);
			}
			if (i == Arms->GetDrawn())
			{
				LastReload = -1.f;
			}
			continue;
		}
		// The spent shell is thrown out as the barrel drops. The new one is in her fingers from the belt to the breech, slides in,
		// and counts as loaded once it is home
		const float Out = M->Mark(TEXT("eject")), Taken = M->Mark(TEXT("take")), In0 = M->Mark(TEXT("load0")), In1 = M->Mark(TEXT("load1"), In0 + 0.01f);
		if (LastReload < Out && T >= Out && S->bBreech)
		{
			Eject(W, *S);
			S->bBreech = false;
		}
		if (LastReload < In1 && T >= In1 && S->Spare > 0)
		{
			--S->Spare;
			++S->Loaded;
			if (W.bMagazine)
			{
				const int32 More = FMath::Min(W.Capacity - S->Loaded, S->Spare);
				S->Loaded += More;
				S->Spare -= More;
			}
			S->Loaded = FMath::Min(S->Loaded, W.Capacity);
			S->Spare = bEndless ? W.Spare : S->Spare;
			S->bBreech = true;
		}
		FDHSound::Hands(this, M->Marks, LastReload, T, Part(i) ? Part(i)->GetComponentLocation() : Body->GetActorLocation());
		LastReload = T;
		if (!Shell)
		{
			continue;
		}
		Shell->SetVisibility(S->bBreech || (T >= Taken && T < In1));
		FTransform Place = W.Chamber;
		const USkeletalMeshComponent* Mesh = Figure();
		if (T >= Taken && T < In1 && Mesh && Mesh->GetSkeletalMeshAsset() && Shell->GetAttachParent())
		{
			const FReferenceSkeleton& Ref = Mesh->GetSkeletalMeshAsset()->GetRefSkeleton();
			const int32 Index = Ref.FindBoneIndex(W.FeedBone);
			if (Index != INDEX_NONE)
			{
				const FTransform InFingers = W.ShellInHand.GetRelativeTransform(FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref, Index)) * Mesh->GetSocketTransform(W.FeedBone);
				FTransform Held = InFingers.GetRelativeTransform(Shell->GetAttachParent()->GetComponentTransform());
				Held.SetScale3D(FVector::OneVector);
				Place.Blend(Held, W.Chamber, FMath::SmoothStep(In0, In1, T));
			}
		}
		Shell->SetRelativeTransform(Place);
	}
}

void UDHGunComponent::Work(const UDHWeaponData& Gun, FStock& S, bool bInHand, float Open, float DeltaTime)
{
	S.Step = FMath::FInterpConstantTo(S.Step, S.Steps, DeltaTime, 14.f);
	for (int32 i = 0; i < Gun.Pieces.Num(); ++i)
	{
		UStaticMeshComponent* C = S.Pieces.IsValidIndex(i) ? S.Pieces[i].Get() : nullptr;
		if (!C)
		{
			continue;
		}
		const FDHGunPiece& P = Gun.Pieces[i];
		float Share = 0.f;
		if (P.By == EDHPieceBy::Open)
		{
			Share = Open;
		}
		else if (P.By == EDHPieceBy::Step)
		{
			Share = S.Step;
		}
		else if (bInHand)
		{
			// back quicker than home again
			const float X = (SinceShot - P.After) / FMath::Max(P.Takes, 0.01f), Before = X - DeltaTime / FMath::Max(P.Takes, 0.01f);
			if (P.By == EDHPieceBy::Pump && X >= 0.f && Before < 0.f)
			{
				FDHStock::Play(this, TEXT("SW_DH_GunPump"), C->GetComponentLocation(), 0.8f, 1.f, 3000.f);
			}
			Share = X <= 0.f || X >= 1.f ? 0.f : X < 0.35f ? X / 0.35f : 1.f - FMath::SmoothStep(0.f, 1.f, (X - 0.35f) / 0.65f);
			if (P.By == EDHPieceBy::Fire && S.Loaded <= 0 && X > 0.35f && P.Move.X != 0. && Gun.Capacity > 1)
			{
				Share = FMath::Max(Share, 1.f - Open);		// on an empty magazine the slide stays back
			}
		}
		C->SetRelativeTransform(FTransform(P.Turn * Share, P.Move * Share) * P.At);
	}
}

float UDHGunComponent::GetKickSize() const
{
	const UDHWeaponData* W = GetGun();
	if (!W || (W->Buck <= 0.f && W->BuckUp <= 0.f))
	{
		return 1.f;
	}
	// the movements were drawn for the Signal Pistol in one hand and the Longreach at the shoulder
	const bool bLong = W->Prefix.ToString().StartsWith(TEXT("Long"));
	return FMath::Clamp(0.5f * (W->Buck / (bLong ? 5.f : 6.f) + W->BuckUp / (bLong ? 6.f : 16.f)), 0.3f, 1.9f);
}

void UDHGunComponent::Kick(float DeltaTime)
{
	Bloomed = FMath::Max(Bloomed - DeltaTime * (SinceShot > 0.12f ? 2.4f * FMath::Max(Bloomed, 0.8f) : 0.f), 0.f);
	APlayerController* P = Cast<APlayerController>(Boss());
	if (!P || (Throw.IsNearlyZero(0.001) && Due <= 0.f))
	{
		Throw = FVector2D::ZeroVector;
		return;
	}
	FRotator R = P->GetControlRotation();
	const float Now = FRotator::NormalizeAxis(R.Pitch);
	// what the player has pulled down by hand need not come down by itself
	Due = FMath::Max(Due + FMath::Min(Now - LeftAt, 0.f), 0.f);
	const FVector2D Goes = Throw * FMath::Min(1.f - FMath::Exp(-34.f * DeltaTime), 1.f);
	Throw -= Goes;
	float Back = 0.f;
	if (SinceShot > 0.07f && Due > 0.f)
	{
		Back = FMath::Min(Due, FMath::Max(DueRate, Due * 5.f) * DeltaTime);
		Due -= Back;
	}
	R.Pitch = FMath::Clamp(Now + Goes.Y - Back, -89.f, 89.f);
	R.Yaw += Goes.X;
	LeftAt = R.Pitch;
	P->SetControlRotation(R);
}

FVector UDHGunComponent::Toss(const UDHWeaponData& Kind, FVector& From)
{
	const UStaticMeshComponent* Seen = Part(Arms->GetDrawn());
	From = Seen ? Seen->GetComponentLocation() : Body->GetActorLocation() + FVector(0, 0, 60.f);
	// from beside her head, whatever the hand is doing at the moment
	From = FMath::Lerp(From, Body->GetActorLocation() + FVector(0, 0, 78.f) + Body->GetActorRightVector() * 22.f + Body->GetActorForwardVector() * 22.f, 0.7f);
	return ADHGrenade::Toss(this, Kind, From, Mark(Kind));
}

void UDHGunComponent::LetGo(const UDHWeaponData& Kind, FStock& S)
{
	bTossing = false;
	const UStaticMeshComponent* Seen = Part(Arms->GetDrawn());
	FVector From;
	const FVector Speed = Toss(Kind, From);
	ADHGrenade::Throw(Body, &Kind, FTransform(Seen ? Seen->GetComponentQuat() : FQuat::Identity, From), Speed);
	FDHStock::Play(this, TEXT("SW_DH_BombPin"), From, 0.7f, 1.f, 3000.f);
	SinceShot = 0.f;
	S.Loaded = FMath::Min(S.Spare, 1);
	S.Spare -= S.Loaded;
	if (bEndless)
	{
		S.Loaded = 1;
	}
	else if (S.Loaded <= 0)
	{
		Arms->Draw(INDEX_NONE);
	}
}

void UDHGunComponent::Eject(const UDHWeaponData& Gun, FStock& S)
{
	const UStaticMeshComponent* Shell = S.Shell.Get();
	if (!Shell || !Gun.ShellMesh || !Body)
	{
		return;
	}
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Machine.IsValid() ? static_cast<AActor*>(Machine.Get()) : GetOwner());
	C->SetStaticMesh(Gun.ShellMesh);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetGenerateOverlapEvents(false);
	C->SetCanEverAffectNavigation(false);
	C->SetUsingAbsoluteLocation(true);
	C->SetUsingAbsoluteRotation(true);
	C->SetUsingAbsoluteScale(true);
	C->RegisterComponent();
	const FTransform At = Shell->GetComponentTransform();
	C->SetWorldTransform(At);
	FCase Case;
	Case.Mesh = C;
	// out of the breech the way it went in, and over her shoulder
	Case.Speed = (Machine.IsValid() ? Machine->GetVelocity() : Body->GetVelocity()) - At.GetUnitAxis(EAxis::X) * 230.f + FVector(0, 0, 160.f) + Body->GetActorRightVector() * 70.f;
	Case.Spin = FMath::VRand() * 800.f;
	Cases.Add(Case);
}

// ---------------------------------------------------------------------------------------------- aiming and firing
FVector UDHGunComponent::Mark(const UDHWeaponData& Gun) const
{
	if (const AActor* L = Locked.Get())
	{
		const ACharacter* C = Cast<ACharacter>(L);
		const FVector Middle = C && C->GetMesh() && C->GetMesh()->DoesSocketExist(TEXT("spine_03")) ? C->GetMesh()->GetSocketLocation(TEXT("spine_03")) : ADHMech::MiddleOf(L);
		return bEndless ? Middle + L->GetVelocity() * (FVector::Dist(Middle, Body->GetActorLocation()) / FMath::Max(Gun.ShotSpeed, 1.f)) : Middle;
	}
	if (!bView)
	{
		return Body->GetActorLocation() + FVector(0, 0, 45.f) + Body->GetActorForwardVector() * Gun.Range;
	}
	// along the middle of the view, from where it has passed her
	const FVector From = ViewFrom + ViewAlong * (FMath::Max((Body->GetActorLocation() - ViewFrom) | ViewAlong, 0.f) + 40.f);
	FVector To = ViewFrom + ViewAlong * Gun.Range;
	FHitResult H;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHGunMark), true, Body);
	Q.AddIgnoredActor(Machine.Get());
	if (GetWorld()->LineTraceSingleByChannel(H, From, To, ECC_Visibility, Q))
	{
		To = H.ImpactPoint;
	}
	const UDHVitalsComponent* Mine = UDHVitalsComponent::Of(Body);
	float Best = FVector::DistSquared(From, To);
	FVector Found = To;
	// from a moving saddle nobody holds a sight on a thread: whoever it passes close by is meant, and is led
	const bool bRides = Machine.IsValid();
	const float Drop = -GetWorld()->GetGravityZ() * Gun.ShotGravity * 0.5f;
	for (TActorIterator<APawn> It(GetWorld()); It; ++It)
	{
		const UDHVitalsComponent* V = *It != Body ? UDHVitalsComponent::Of(*It) : nullptr;
		if (!V || !V->IsAlive() || (Mine && V->Team == Mine->Team))
		{
			continue;
		}
		FVector Head, Feet, OnShot, OnBody;
		BodyLine(*It, Head, Feet);
		FMath::SegmentDistToSegment(From, To, Head, Feet, OnShot, OnBody);
		if (FVector::DistSquared(OnShot, OnBody) <= FMath::Square(bRides ? BodyRadius * 2.6f + 0.012f * FVector::Dist(From, OnShot) : BodyRadius) && FVector::DistSquared(From, OnShot) < Best)
		{
			Best = FVector::DistSquared(From, OnShot);
			const float Takes = FMath::Sqrt(Best) / FMath::Max(Gun.ShotSpeed, 1.f);
			Found = bRides ? OnBody + It->GetVelocity() * Takes + FVector(0, 0, Drop * Takes * Takes) : OnShot;
		}
	}
	return Found;
}

void UDHGunComponent::Fire(const UDHWeaponData& Gun, FStock& S)
{
	const UStaticMeshComponent* Seen = Part(Arms->GetDrawn());
	if (!Seen)
	{
		return;
	}
	const FTransform Muzzle = Gun.Muzzle * Seen->GetComponentTransform();
	const FVector From = Muzzle.GetLocation(), To = Mark(Gun) - From;
	// what she means to hit may be nearer than her arm is long: then the bore decides
	FVector Dir = To.Size() > 120.f && (Machine.IsValid() || (To.GetSafeNormal() | Body->GetActorForwardVector()) > 0.3f) ? To.GetSafeNormal() : Muzzle.GetUnitAxis(EAxis::X);
	Dir = Wander > 0.f ? FMath::VRandCone(Dir, FMath::DegreesToRadians(Wander)) : Dir;
	for (int32 i = 0; i < FMath::Max(Gun.Pellets, 1); ++i)
	{
		FShot Shot;
		Shot.At = From;
		Shot.Carry = ADHAirship::SpeedAt(Body, From);
		Shot.Speed = FMath::VRandCone(Dir, FMath::DegreesToRadians((bHold ? Gun.Spread : Gun.SpreadQuick) * (1.f + 0.15f * UDHSuppression::GetShare(Body)) + Bloomed)) * Gun.ShotSpeed * (Gun.Pellets > 1 ? FMath::FRandRange(0.88f, 1.05f) : 1.f);
		Shot.Gun = &Gun;
		Shots.Add(Shot);
	}
	if (!Gun.ShotSound.IsEmpty())
	{
		FDHStock::Play(this, *Gun.ShotSound, From, 0.85f, FMath::FRandRange(0.95f, 1.05f), 26000.f);
	}
	--S.Loaded;
	++S.Steps;
	SinceShot = 0.f;
	Ago[2] = Ago[1];
	Ago[1] = Ago[0];
	Ago[0] = 0.f;
	// the others' aim has its own way of going astray (DHFighterShoot)
	Bloomed = IsHers() ? FMath::Min(Bloomed + Gun.Bloom, FMath::Max(Gun.BloomMost, Gun.Bloom)) : 0.f;
	UDHCrowdSubsystem::Noise(this, From, 3200.f);
	UDHWeaponComponent::Blast(this, From + Dir * 6.f, 300.f, Gun.MuzzleEffect, nullptr, Gun.Flash, Dir.Rotation());
	if (APlayerController* P = Cast<APlayerController>(Boss()))
	{
		P->ClientStartCameraShake(UDHShakeLight::StaticClass(), Gun.Shake);
		if (Due <= 0.f && Throw.IsNearlyZero(0.001))
		{
			LeftAt = FRotator::NormalizeAxis(P->GetControlRotation().Pitch);
		}
		// steadier when it is held up to the eye
		const float Hold = bHold ? 1.f : 1.25f;
		Throw += FVector2D(FMath::FRandRange(-1.f, 1.f) * Gun.Side, Gun.Climb) * Hold;
		Due += Gun.Climb * Hold * Gun.Settle;
		DueRate = Due / FMath::Max(Gun.SettleTime, 0.05f);
	}
}

bool UDHGunComponent::GoOff()
{
	const UDHWeaponData* Gun = GetGun();
	const UStaticMeshComponent* Seen = Gun && Arms ? Part(Arms->GetDrawn()) : nullptr;
	if (!Seen || GetLoaded() < 1)
	{
		return false;
	}
	const FTransform Muzzle = Gun->Muzzle * Seen->GetComponentTransform();
	const FVector From = Muzzle.GetLocation();
	if (!Gun->ShotSound.IsEmpty())
	{
		FDHStock::Play(this, *Gun->ShotSound, From, 0.85f, FMath::FRandRange(0.95f, 1.05f), 26000.f);
	}
	if (Stocks.IsValidIndex(Arms->GetDrawn()))
	{
		--Stocks[Arms->GetDrawn()].Loaded;
	}
	UDHCrowdSubsystem::Noise(this, From, 3200.f);
	UDHWeaponComponent::Blast(this, From + Muzzle.GetUnitAxis(EAxis::X) * 6.f, 300.f, Gun->MuzzleEffect, nullptr, Gun->Flash, Muzzle.Rotator());
	return true;
}

void UDHGunComponent::Fly(float DeltaTime)
{
	const UDHVitalsComponent* Mine = UDHVitalsComponent::Of(Body);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHGunShot), true, Body);
	Q.AddIgnoredActor(Machine.Get());
	// aboard a ship under way everything that flies inside flies along with it
	const ADHAirship* Ship = ADHAirship::Get(Body);
	const FVector Ride = ADHAirship::StepAt(Body, Body->GetActorLocation());
	for (int32 i = Shots.Num() - 1; i >= 0; --i)
	{
		FShot& S = Shots[i];
		const UDHWeaponData* Gun = S.Gun.Get();
		if (!Gun)
		{
			Shots.RemoveAtSwap(i);
			continue;
		}
		if (Ship && Ship->Holds(S.At, 300.f))
		{
			S.At += ADHAirship::StepAt(Body, S.At);
			S.Carry = ADHAirship::SpeedAt(Body, S.At);
		}
		else
		{
			// out in the open it keeps the way the ship had when it left
			S.At += S.Carry * DeltaTime;
		}
		const FVector From = S.At;
		S.Speed.Z += GetWorld()->GetGravityZ() * Gun->ShotGravity * DeltaTime;
		S.At += S.Speed * DeltaTime;
		S.Gone += (S.At - From).Size();
		const FVector Dir = S.Speed.GetSafeNormal();
		FHitResult H;
		const bool bWorld = GetWorld()->LineTraceSingleByChannel(H, From, S.At, ECC_Visibility, Q);
		FVector To = bWorld ? FVector(H.ImpactPoint) : S.At;
		// people are thinner than the capsules they walk in, and no trace finds them: each is tried as the line of their body
		APawn* Struck = nullptr;
		float Best = FVector::DistSquared(From, To), Share = 0.5f;
		for (TActorIterator<APawn> It(GetWorld()); It; ++It)
		{
			const UDHVitalsComponent* V = *It != Body ? UDHVitalsComponent::Of(*It) : nullptr;
			if (!V || !V->IsAlive() || (Mine && V->Team == Mine->Team))
			{
				continue;
			}
			FVector Head, Feet, OnShot, OnBody;
			BodyLine(*It, Head, Feet);
			FMath::SegmentDistToSegment(From, To, Head, Feet, OnShot, OnBody);
			if (FVector::DistSquared(OnShot, OnBody) <= FMath::Square(BodyRadius) && FVector::DistSquared(From, OnShot) <= Best)
			{
				Best = FVector::DistSquared(From, OnShot);
				Struck = *It;
				Share = FVector::Dist(Head, OnBody) / FMath::Max(FVector::Dist(Head, Feet), 1.f);
			}
		}
		if (Struck)
		{
			To = From + Dir * FMath::Sqrt(Best);
		}
		FDHImpact::Streak(this, From, To, 700.f, Gun->TracerColour, Gun->TracerWidth, DeltaTime * (S.Carry.IsNearlyZero(100.) ? 1.5f : 0.7f));
		AController* By = Boss();
		UDHSuppression::Line(this, Body, From, To, 1.f);
		if (!By || !By->IsPlayerController())
		{
			FDHSound::Flew(this, From, To);
		}
		if (Struck)
		{
			const UDHDamageType* Kind = GetDefault<UDHDamageType>(UDHDamageBullet::StaticClass());
			FDHHit Hit;
			Hit.Damage = Gun->Damage * Harm * Gun->HarmAt(S.Gone);
			Hit.Kind = EDHHitKind::Bullet;
			Hit.Stagger = Gun->Stagger;
			Hit.Push = Gun->Push;
			Hit.bBlockable = Kind->bBlockable;
			Hit.HeadScale = Kind->HeadScale;
			Hit.LimbScale = Kind->LimbScale;
			Hit.Direction = Dir;
			Hit.Point = To;
			// the top seventh of a body is its head, the lower half its legs
			Hit.Bone = Share < 0.14f ? FName(TEXT("head")) : Share > 0.52f ? FName(TEXT("thigh_r")) : FName(TEXT("spine_02"));
			Hit.Causer = Body;
			Hit.By = By;
			UDHVitalsComponent::Of(Struck)->ApplyHit(Hit);
			FDHSound::Struck(this, To);
			// a hit on somebody is a hand's breadth of dust: she must stay visible under fire
			UDHWeaponComponent::Blast(this, To - Dir * 6.f, 220.f, FDHStock::Fx(TEXT("NS_DH_HitBody")), nullptr, Gun->Flash * 0.8f, (-Dir).Rotation());
			if (APlayerController* P = Cast<APlayerController>(By))
			{
				P->ClientStartCameraShake(UDHShakeLight::StaticClass(), Gun->Shake * 0.5f);
			}
			Shots.RemoveAtSwap(i);
		}
		else if (bWorld)
		{
			if (AActor* A = H.GetActor())
			{
				const bool bMachine = A->IsA<ADHMech>() || A->IsA<ADHHoverVehicle>();
				UGameplayStatics::ApplyPointDamage(A, Gun->Damage * Harm * Gun->HarmAt(S.Gone) * (bMachine ? Gun->MachineHarm : 1.f), Dir, H, By, Body, UDHDamageBullet::StaticClass());
			}
			FDHSound::Landed(this, H);
			UDHSuppression::Near(this, Body, H.ImpactPoint, 300.f, 0.06f);
			// sand is thrown up in a cloud; steel, planks and plaster give sparks and a few chips, sprayed along +X
			UNiagaraSystem* Hard = FDHStock::IsSand(H) ? nullptr : FDHStock::Fx(TEXT("NS_DH_HitHard"));
			UDHWeaponComponent::Blast(this, H.ImpactPoint + H.ImpactNormal * 8.f, 260.f, Hard ? Hard : Gun->HitEffect.Get(), nullptr, Gun->Flash, Hard ? H.ImpactNormal.Rotation() : FRotationMatrix::MakeFromZ(H.ImpactNormal).Rotator());
			Shots.RemoveAtSwap(i);
		}
		else if (S.Gone > Gun->Range)
		{
			Shots.RemoveAtSwap(i);
		}
	}

	// spent shells fall, bounce once or twice and lie a while
	for (int32 i = Cases.Num() - 1; i >= 0; --i)
	{
		FCase& C = Cases[i];
		UStaticMeshComponent* M = C.Mesh.Get();
		C.Age += DeltaTime;
		if (!M || C.Age > 6.f)
		{
			if (M)
			{
				M->DestroyComponent();
			}
			Cases.RemoveAtSwap(i);
			continue;
		}
		if (!Ride.IsZero())
		{
			M->AddWorldOffset(Ride);
		}
		if (C.Bounces >= 3)
		{
			continue;
		}
		C.Speed.Z += GetWorld()->GetGravityZ() * DeltaTime;
		const FVector From = M->GetComponentLocation();
		FVector To = From + C.Speed * DeltaTime;
		FHitResult H;
		if (GetWorld()->LineTraceSingleByChannel(H, From, To - FVector(0, 0, 1.f), ECC_Visibility, Q))
		{
			To = H.ImpactPoint + H.ImpactNormal * 1.f;
			C.Speed = (C.Speed - 2.f * (C.Speed | H.ImpactNormal) * H.ImpactNormal) * 0.32f;
			C.Spin *= 0.4f;
			if (++C.Bounces >= 3 || C.Speed.SizeSquared() < FMath::Square(40.f))
			{
				C.Bounces = 3;
			}
		}
		const float Turn = C.Spin.Size() * DeltaTime;
		const FQuat R = Turn > 0.01f ? FQuat(C.Spin.GetSafeNormal(), FMath::DegreesToRadians(Turn)) * M->GetComponentQuat() : M->GetComponentQuat();
		M->SetWorldLocationAndRotation(To, R);
	}
}

// ---------------------------------------------------------------------------------------------- every frame
void UDHGunComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (!Body || !Arms || !Fight || !Combat)
	{
		return;
	}
	SinceShot += DeltaTime;
	for (float& A : Ago)
	{
		A += DeltaTime;
	}
	Pulled = FMath::Max(Pulled - DeltaTime, 0.f);
	Up = FMath::Max(Up - DeltaTime, 0.f);
	Parts(DeltaTime);
	Fly(DeltaTime);
	Kick(DeltaTime);
	if (UDHArsenal* All = IsHers() ? UDHArsenal::Get(this) : nullptr)
	{
		for (int32 i = 0; i < Stocks.Num(); ++i)
		{
			if (Stocks[i].bFilled && Arms->Carried.IsValidIndex(i) && Arms->Carried[i] && Stocks[i].Of == Arms->Carried[i])
			{
				All->Keep(UDHArsenal::IdOf(Arms->Carried[i]), Stocks[i].Loaded + Stocks[i].Spare);
			}
		}
	}
	const UDHWeaponData* W = GetGun();
	FStock* S = W ? Stock(Arms->GetDrawn()) : nullptr;
	{
		// the hands work as fast as they always do, but a gun may say how long its loading is to last
		const FDHMove* M = W && W->ReloadTime > 0.f && LoadTime() >= 0.f ? Arms->GetUpper(0).Move : nullptr;
		Arms->ActRate = M ? M->Length / W->ReloadTime * (Machine.IsValid() ? 1.25f : 1.f) : Machine.IsValid() ? 1.5f : HandRate;
	}
	if (!S)
	{
		bTossing = false;
		Raise = FMath::FInterpConstantTo(Raise, 0.f, DeltaTime, 1.f / FMath::Max(LowerTime, 0.01f));
		Pulled = Up = 0.f;
		Fight->SetAim(false);
		return;
	}
	// on her feet, not in a blow, and the gun is in her hand to stay
	const bool bCalm = Combat->CanMove() && Fight->CanStep() && !Arms->IsChanging();
	if (bFinger && W->bAuto && S->Loaded > 0 && Raise >= 0.92f)
	{
		Pulled = FMath::Max(Pulled, 0.05f);
	}
	bool bLoading = IsReloading();
	if (bLoading && W->bSingly && S->Loaded > 0 && Pulled > 0.f)
	{
		// what is in it is enough: the rest can wait
		Arms->StopAct(0.12f);
		bLoading = false;
	}
	if (bLoading && !(Combat->CanMove() && Fight->CanStep()))
	{
		// knocked about in the middle of it, the shell is lost and it is all to do again
		Arms->StopAct(0.1f);
		bLoading = false;
	}
	if (Pulled > 0.f && S->Loaded <= 0 && !bLoading)
	{
		// a pull on an empty breech is a reason to fill it
		Pulled = 0.f;
		if (IsHers())
		{
			FDHStock::Play(this, TEXT("SW_DH_GunEmpty"), Body->GetActorLocation(), 0.7f, 1.f, 1800.f);
		}
		bLoading = Reload();
	}
	const bool bWants = bCalm && !bLoading && bReach && (bHold || Pulled > 0.f || Up > 0.f || bTossing);
	if (bWants && Arms->ActTime(TEXT("Draw")) >= 0.f)
	{
		Arms->StopAct(0.14f);
	}
	Raise = FMath::FInterpConstantTo(Raise, bWants ? 1.f : 0.f, DeltaTime, 1.f / FMath::Max((bWants ? RaiseTime : LowerTime) * (1.f + W->Weight), 0.01f));
	const FVector To = Mark(*W) - (Body->GetActorLocation() + FVector(0, 0, 50.f));
	Pitch = FMath::FInterpTo(Pitch, FMath::Clamp(FMath::RadiansToDegrees(FMath::Atan2(To.Z, To.Size2D())), -60.f, 60.f), DeltaTime, 14.f);
	const FVector Way = To.GetSafeNormal2D();
	Fight->SetAim(!Machine.IsValid() && (bWants || Raise > 0.05f), Way);
	if (Pulled > 0.f && S->Loaded > 0 && SinceShot >= W->Refire && bCalm && !bLoading && Raise >= 0.92f && (Machine.IsValid() ? bSteady : (Way | Body->GetActorForwardVector()) > 0.9f))
	{
		Pulled = 0.f;
		Up = StayUp;
		if (!W->bThrown)
		{
			Fire(*W, *S);
		}
		else if (!bTossing)
		{
			bTossing = true;
			Arms->Act(W->FireMove, 0.08f);
		}
	}
	if (bTossing)
	{
		// it leaves the hand when the clip says so; without a clip at once
		const float T = Arms->ActTime(W->FireMove);
		const FDHMove* M = T >= 0.f ? Arms->GetUpper(0).Move : nullptr;
		if (!bCalm)
		{
			bTossing = false;
		}
		else if (!M || T >= M->Mark(TEXT("let"), M->Length * 0.5f))
		{
			LetGo(*W, *S);
		}
	}
	else if (W->bThrown)
	{
		// the next one is in her hand a moment later
		if (UStaticMeshComponent* Seen = Part(Arms->GetDrawn()))
		{
			Seen->SetVisibility(S->Loaded > 0 && SinceShot > 0.45f, true);
		}
	}
	if (W->bSingly && !bLoading && bCalm && !bHold && Pulled <= 0.f && S->Loaded > 0 && S->Loaded < W->Capacity && S->Spare > 0 && !Loading.IsNone())
	{
		Reload();		// and the next one
	}
	if (!IsReloading() && (S->Loaded >= W->Capacity || SinceShot < 0.1f))
	{
		Loading = NAME_None;
	}
	if (!W->bThrown && S->Loaded <= 0 && S->Spare > 0 && !bLoading && bCalm && SinceShot > ReloadAfter)
	{
		Reload();
	}
}

// ---------------------------------------------------------------------------------------------- on the screen
void UDHGunComponent::OnHud(AHUD* Hud, UCanvas* Canvas)
{
	const UDHWeaponData* W = GetGun();
	if (!bShowSights || !W || !Canvas || !Hud || !Body || Hud->GetWorld() != GetWorld() || UDHTitleSubsystem::Covers(GetWorld()) || Hud->GetOwningPlayerController() != Boss())
	{
		return;
	}
	using namespace DHCombatDraw;
	const float Scale = Canvas->SizeY / 900.f;
	const FVector2D Mid(Canvas->SizeX * 0.5f, Canvas->SizeY * 0.5f);
	if (Machine.IsValid() && bHold && !bReach)
	{
		// behind the shoulder the arm cannot follow: a cross through the mark says so
		const float D = 9.f * Scale;
		Line(Canvas, Mid - FVector2D(D, D), Mid + FVector2D(D, D), Ink(0.8f), 5.f * Scale);
		Line(Canvas, Mid - FVector2D(D, -D), Mid + FVector2D(D, -D), Ink(0.8f), 5.f * Scale);
		Line(Canvas, Mid - FVector2D(D, D), Mid + FVector2D(D, D), Red(), 2.5f * Scale);
		Line(Canvas, Mid - FVector2D(D, -D), Mid + FVector2D(D, -D), Red(), 2.5f * Scale);
	}
	else if (W->bThrown && Raise > 0.5f && !bTossing)
	{
		// the way it will fly, dotted, and a ring where it comes down
		FVector From;
		const FVector Speed = Toss(*W, From);
		TArray<FVector> Way;
		const bool bLands = ADHGrenade::Way(Body, *W, From, Speed, Way);
		for (int32 i = 2; i < Way.Num(); ++i)
		{
			const FVector P = Canvas->Project(Way[i]);
			if (P.Z > 0.)
			{
				const float D = (i % 2 ? 2.f : 3.f) * Scale;
				Box(Canvas, FVector2D(P.X, P.Y) - FVector2D(D + Scale), FVector2D(2.f * (D + Scale)), Ink(0.75f));
				Box(Canvas, FVector2D(P.X, P.Y) - FVector2D(D), FVector2D(2.f * D), Paper(0.95f));
			}
		}
		if (bLands)
		{
			const FVector Down = Way.Last() + FVector(0, 0, 4.f);
			FVector2D Last = FVector2D::ZeroVector;
			for (int32 i = 0; i <= 20; ++i)
			{
				const float A = i * UE_TWO_PI / 20.f;
				const FVector P = Canvas->Project(Down + FVector(FMath::Cos(A), FMath::Sin(A), 0.f) * 60.f);
				const FVector2D At(P.X, P.Y);
				if (i > 0 && P.Z > 0.)
				{
					Line(Canvas, Last, At, Ink(0.8f), 5.f * Scale);
					Line(Canvas, Last, At, Red(), 2.5f * Scale);
				}
				Last = At;
			}
		}
	}
	else if (Raise > 0.15f && !Locked.IsValid())
	{
		// four strokes round the middle of the view, drawing in as the gun steadies
		const float Gap = (6.f + 16.f * (1.f - Raise) + 5.f * Bloomed) * Scale, Len = 8.f * Scale;
		static const FVector2D Ways[4] = {FVector2D(1, 0), FVector2D(-1, 0), FVector2D(0, 1), FVector2D(0, -1)};
		for (const FVector2D& D : Ways)
		{
			Line(Canvas, Mid + D * (Gap - Scale), Mid + D * (Gap + Len + Scale), Ink(0.8f * Raise), 4.f * Scale);
			Line(Canvas, Mid + D * Gap, Mid + D * (Gap + Len), Paper(Raise), 2.f * Scale);
		}
		Box(Canvas, Mid - FVector2D(1.5f * Scale), FVector2D(3.f * Scale), Paper(Raise));
	}
	// what is in the breech, and what is left in the pouch
	const FStock* S = Stock(Arms->GetDrawn());
	if (!S)
	{
		return;
	}
	const FVector2D At(Canvas->SizeX - 210.f * Scale, Canvas->SizeY - 92.f * Scale);
	FCanvasTextItem Name(At, W->DisplayName, GEngine->GetSmallFont(), Paper(0.95f));
	Name.Scale = FVector2D(1.3f * Scale);
	Name.EnableShadow(Ink(0.9f));
	Canvas->DrawItem(Name);
	// a long magazine is drawn as a row of fine strokes, and no longer than six shells are
	const float Wide = W->Capacity > 10 ? FMath::Max(96.f / W->Capacity - 1.5f, 2.f) : 9.f, Apart = W->Capacity > 10 ? 1.5f : 7.f;
	const FVector2D Pip(Wide * Scale, 22.f * Scale);
	FVector2D P = At + FVector2D(0, 24.f * Scale);
	if (W->Capacity > 10)
	{
		Box(Canvas, P - FVector2D(2.f * Scale), FVector2D((Wide + Apart) * W->Capacity * Scale + 2.5f * Scale, Pip.Y + 4.f * Scale), Ink(0.9f));
	}
	for (int32 i = 0; !W->bThrown && i < W->Capacity; ++i)
	{
		if (W->Capacity <= 10)
		{
			Box(Canvas, P - FVector2D(2.f * Scale), Pip + FVector2D(4.f * Scale), Ink(0.9f));
		}
		Box(Canvas, P, Pip, i < S->Loaded ? Red() : Paper(0.25f));
		P.X += Pip.X + Apart * Scale;
	}
	FCanvasTextItem Left(P + FVector2D(6.f * Scale, -2.f * Scale), FText::FromString((W->bThrown ? TEXT("\x00d7 ") : TEXT("")) + FString::FromInt(S->Spare + (W->bThrown ? S->Loaded : 0))), GEngine->GetMediumFont(), Paper(0.95f));
	Left.Scale = FVector2D(1.5f * Scale);
	Left.EnableShadow(Ink(0.9f));
	Canvas->DrawItem(Left);
}
