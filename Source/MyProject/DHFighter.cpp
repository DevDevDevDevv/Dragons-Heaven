#include "DHFighter.h"

#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Animation/AnimSequence.h"
#include "Components/StaticMeshComponent.h"
#include "DHArmsComponent.h"
#include "DHAvocet.h"
#include "DHCombatComponent.h"
#include "DHFightComponent.h"
#include "DHFighterBrain.h"
#include "Camera/PlayerCameraManager.h"
#include "DHFootMovement.h"
#include "DHGunComponent.h"
#include "DHPhysiqueComponent.h"
#include "DHProgress.h"
#include "DHVitalsComponent.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"

ADHFighter::ADHFighter(const FObjectInitializer& Initializer)
	: Super(Initializer.SetDefaultSubobjectClass<UDHFootMovement>(ACharacter::CharacterMovementComponentName))
{
	PrimaryActorTick.bCanEverTick = true;
	AutoPossessAI = EAutoPossessAI::Disabled;
	GetCapsuleComponent()->InitCapsuleSize(32.f, 87.f);
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	// nobody asks whom he touches, and on a flying ship finding it out in every frame costs more than walking
	GetCapsuleComponent()->SetGenerateOverlapEvents(false);

	USkeletalMeshComponent* M = GetMesh();
	M->SetRelativeLocation(FVector(0, 0, -87.f));
	M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	M->bComponentUseFixedSkelBounds = true;
	// the paint pass outlines figures by this mark
	M->SetRenderCustomDepth(true);
	M->SetCustomDepthStencilValue(2);

	bUseControllerRotationYaw = false;
	UCharacterMovementComponent* Mv = GetCharacterMovement();
	Mv->bOrientRotationToMovement = true;
	Mv->bFastAttachedMove = true;                                  // the floor of a flying ship takes him along without being asked what is in the way
	Mv->RotationRate = FRotator(0, 480.f, 0);
	Mv->MaxWalkSpeed = 420.f;
	Mv->MaxAcceleration = 1500.f;
	Mv->BrakingDecelerationWalking = 1500.f;
	Mv->BrakingFrictionFactor = 1.f;
	Mv->GroundFriction = 6.f;
	Mv->MaxStepHeight = 42.f;
	Mv->SetWalkableFloorAngle(46.f);
	Mv->GravityScale = 1.25f;
	// it stands, falls and is thrown back with nobody driving it
	Mv->bRunPhysicsWithNoController = true;

	GroundShadow = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("GroundShadow"));
	GroundShadow->SetupAttachment(RootComponent);
	GroundShadow->SetUsingAbsoluteLocation(true);
	GroundShadow->SetUsingAbsoluteRotation(true);
	GroundShadow->SetUsingAbsoluteScale(true);
	GroundShadow->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	GroundShadow->SetGenerateOverlapEvents(false);
	GroundShadow->SetCastShadow(false);
	GroundShadow->bReceivesDecals = false;

	Vitals = CreateDefaultSubobject<UDHVitalsComponent>(TEXT("Vitals"));
	Vitals->Team = 1;
	Combat = CreateDefaultSubobject<UDHCombatComponent>(TEXT("Combat"));
	Combat->bShowHealth = false;
	Fight = CreateDefaultSubobject<UDHFightComponent>(TEXT("Fight"));
	Physique = CreateDefaultSubobject<UDHPhysiqueComponent>(TEXT("Physique"));
	Arms = CreateDefaultSubobject<UDHArmsComponent>(TEXT("Arms"));
	Gun = CreateDefaultSubobject<UDHGunComponent>(TEXT("Gun"));
	Gun->bShowSights = false;
	Gun->bEndless = true;
	Brain = CreateDefaultSubobject<UDHFighterBrain>(TEXT("Brain"));
}

void ADHFighter::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (!bHeld && GetMesh() && GetMesh()->WasRecentlyRendered(0.4f))
	{
		ADHAvocet::ShadeUnder(this, GroundShadow, true);
	}
	// whom nobody sees, and who has nobody before him, need not have his limbs worked out: only where he is in his clip
	if (USkeletalMeshComponent* M = GetMesh())
	{
		const bool bMoves = !bHeld && Vitals->IsAlive() && !IsSubdued() && !M->IsAnySimulatingPhysics();
		const bool bRests = bMoves && !(Brain && Brain->GetEnemy()) && !M->WasRecentlyRendered(0.4f);
		// from twelve metres off every other frame will do for his limbs, as with the people of the city
		const APlayerController* PC = GetWorld()->GetFirstPlayerController();
		const bool bFar = PC && PC->PlayerCameraManager && FVector::DistSquared(PC->PlayerCameraManager->GetCameraLocation(), GetActorLocation()) > FMath::Square(1200.);
		M->bEnableUpdateRateOptimizations = bMoves && bFar;
		if (UDHFootMovement* Feet = Cast<UDHFootMovement>(GetCharacterMovement()))
		{
			Feet->bLight = bRests && bFar;
		}
		M->VisibilityBasedAnimTickOption = bRests ? EVisibilityBasedAnimTickOption::AlwaysTickPose : EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	}
}

void ADHFighter::DressAs(const ACharacter* Model, USkeletalMesh* Body)
{
	if (!Model || !Model->GetMesh())
	{
		return;
	}
	USkeletalMeshComponent* Mine = GetMesh();
	const USkeletalMeshComponent* Theirs = Model->GetMesh();
	Mine->SetSkeletalMeshAsset(Body ? Body : Theirs->GetSkeletalMeshAsset());
	Mine->SetRelativeTransform(Theirs->GetRelativeTransform());
	Mine->SetAnimInstanceClass(Theirs->AnimClass);
	for (int32 i = 0; !Body && i < Theirs->GetNumOverrideMaterials(); ++i)
	{
		Mine->SetMaterial(i, Theirs->GetMaterial(i));
	}
	if (const ADHAvocet* A = Cast<ADHAvocet>(Model))
	{
		GroundShadow->SetStaticMesh(A->GroundShadow->GetStaticMesh());
		for (int32 i = 0; i < A->GroundShadow->GetNumMaterials(); ++i)
		{
			GroundShadow->SetMaterial(i, A->GroundShadow->GetMaterial(i));
		}
	}
}

// ---------------------------------------------------------------------------------------------- taken down quietly
bool ADHFighter::Subdue(AActor* By, bool bKill, UAnimSequence* Clip)
{
	if (bSubdued || !Vitals->IsAlive() || Combat->GetState() == EDHCombatState::Down || Physique->IsDown())
	{
		return false;
	}
	bSubdued = true;
	bKilled = bKill;
	bAIEnabled = false;
	Fight->SetBlock(false);
	Fight->SetTarget(nullptr);
	Fight->SetIntent(FVector::ZeroVector);
	Gun->SetAim(false);
	Vitals->Health = 0.f;
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->DisableMovement();
	// the others step over him
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	const TArray<UActorComponent*> Still = {Brain.Get(), Combat.Get(), Fight.Get(), Gun.Get()};
	for (UActorComponent* C : Still)
	{
		C->SetComponentTickEnabled(false);
	}
	if (Clip)
	{
		Physique->SetComponentTickEnabled(false);
		GetMesh()->PlayAnimation(Clip, false);
		Rest();
	}
	else
	{
		FDHHit H;
		H.Direction = By ? (GetActorLocation() - By->GetActorLocation()).GetSafeNormal2D() : GetActorForwardVector();
		H.Point = GetActorLocation() + FVector(0, 0, 40);
		H.Stagger = 2.f;
		H.Push = 60.f;
		H.Causer = By;
		Physique->Throw(H);
	}
	const APawn* P = Cast<APawn>(By);
	FDHFeats::OnFelled().Broadcast(this, By, P ? P->GetController() : nullptr);
	return true;
}

bool ADHFighter::CanBeCarried() const
{
	// those of the practice ground get up again by themselves
	return !bHeld && (bSubdued || (!Vitals->IsAlive() && !Combat->bRespawns && Physique->IsSettled()));
}

void ADHFighter::Claim()
{
	if (bSubdued || Vitals->IsAlive())
	{
		return;
	}
	bSubdued = bKilled = true;
	bAIEnabled = false;
	SetLifeSpan(0.f);
	Fight->SetTarget(nullptr);
	Gun->SetAim(false);
	const TArray<UActorComponent*> Still = {Brain.Get(), Combat.Get(), Fight.Get(), Gun.Get()};
	for (UActorComponent* C : Still)
	{
		C->SetComponentTickEnabled(false);
	}
}

void ADHFighter::Rest()
{
	FHitResult H;
	const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHBodyRests), false, this);
	if (GetWorld()->LineTraceSingleByObjectType(H, GetActorLocation(), GetActorLocation() - FVector(0, 0, 200), FCollisionObjectQueryParams(ECC_WorldStatic), Q) && H.GetComponent() && H.GetComponent()->Mobility == EComponentMobility::Movable)
	{
		AttachToComponent(H.GetComponent(), FAttachmentTransformRules::KeepWorldTransform);
	}
}

void ADHFighter::Hold(USceneComponent* At, FName Socket, UAnimSequence* Clip)
{
	if (!bSubdued || !At)
	{
		return;
	}
	bHeld = true;
	Physique->Restore();
	Physique->SetComponentTickEnabled(false);
	GetCharacterMovement()->DisableMovement();
	SetActorEnableCollision(false);
	GroundShadow->SetVisibility(false);
	DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
	AttachToComponent(At, FAttachmentTransformRules::SnapToTargetNotIncludingScale, Socket);
	if (Clip)
	{
		GetMesh()->PlayAnimation(Clip, true);
	}
}

void ADHFighter::Lay(const FVector& Ground, float Yaw, UAnimSequence* Clip)
{
	if (!bSubdued)
	{
		return;
	}
	bHeld = false;
	DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
	SetActorLocationAndRotation(Ground + FVector(0, 0, GetCapsuleComponent()->GetScaledCapsuleHalfHeight()), FRotator(0, Yaw, 0), false, nullptr, ETeleportType::TeleportPhysics);
	SetActorEnableCollision(true);
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	GroundShadow->SetVisibility(true);
	if (Clip)
	{
		GetMesh()->PlayAnimation(Clip, false);
	}
	Rest();
}

bool ADHFighter::Rise(float Share)
{
	if (!bSubdued || bKilled || bHeld)
	{
		return false;
	}
	bSubdued = false;
	DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
	GetMesh()->SetAnimationMode(EAnimationMode::AnimationBlueprint);
	const TArray<UActorComponent*> Again = {Brain.Get(), Combat.Get(), Fight.Get(), Gun.Get(), Physique.Get()};
	for (UActorComponent* C : Again)
	{
		C->SetComponentTickEnabled(true);
	}
	Physique->Restore();
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
	GetCharacterMovement()->SetMovementMode(MOVE_Falling);
	Vitals->Revive();
	Vitals->Health = FMath::Max(Vitals->MaxHealth * FMath::Clamp(Share, 0.05f, 1.f), 1.f);
	bAIEnabled = true;
	return true;
}
