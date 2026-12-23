#include "DHFighter.h"

#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DHArmsComponent.h"
#include "DHAvocet.h"
#include "DHCombatComponent.h"
#include "DHFightComponent.h"
#include "DHFighterBrain.h"
#include "DHFootMovement.h"
#include "DHGunComponent.h"
#include "DHPhysiqueComponent.h"
#include "DHVitalsComponent.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/CharacterMovementComponent.h"

ADHFighter::ADHFighter(const FObjectInitializer& Initializer)
	: Super(Initializer.SetDefaultSubobjectClass<UDHFootMovement>(ACharacter::CharacterMovementComponentName))
{
	PrimaryActorTick.bCanEverTick = true;
	AutoPossessAI = EAutoPossessAI::Disabled;
	GetCapsuleComponent()->InitCapsuleSize(32.f, 87.f);
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);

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
	ADHAvocet::ShadeUnder(this, GroundShadow, true);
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
