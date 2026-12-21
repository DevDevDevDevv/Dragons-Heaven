#include "DHAvocet.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputCoreTypes.h"

ADHAvocet::ADHAvocet()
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
	Mv->RotationRate = FRotator(0, 560.f, 0);
	Mv->MaxWalkSpeed = RunSpeed;
	Mv->MaxAcceleration = 1500.f;
	Mv->BrakingDecelerationWalking = 1500.f;
	Mv->BrakingFrictionFactor = 1.f;
	Mv->GroundFriction = 6.f;
	Mv->MaxStepHeight = 42.f;
	Mv->SetWalkableFloorAngle(46.f);
	Mv->JumpZVelocity = 470.f;
	Mv->GravityScale = 1.25f;
	Mv->AirControl = 0.3f;

	Arm = CreateDefaultSubobject<USpringArmComponent>(TEXT("Arm"));
	Arm->SetupAttachment(RootComponent);
	Arm->SetRelativeLocation(FVector(0, 0, 34.f));
	Arm->TargetArmLength = 400.f;
	Arm->SocketOffset = FVector(0, 34.f, 10.f);
	Arm->bUsePawnControlRotation = true;
	Arm->bEnableCameraLag = true;
	Arm->CameraLagSpeed = 11.f;
	Arm->ProbeSize = 10.f;

	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(Arm, USpringArmComponent::SocketName);
	Camera->SetFieldOfView(FieldOfView);

	GroundShadow = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("GroundShadow"));
	GroundShadow->SetupAttachment(RootComponent);
	GroundShadow->SetUsingAbsoluteLocation(true);
	GroundShadow->SetUsingAbsoluteRotation(true);
	GroundShadow->SetUsingAbsoluteScale(true);
	GroundShadow->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	GroundShadow->SetGenerateOverlapEvents(false);
	GroundShadow->SetCastShadow(false);
	GroundShadow->bReceivesDecals = false;
	// its flat mesh and its paint are set in the Blueprint, like the body's mesh
}

void ADHAvocet::Shade()
{
	FHitResult H;
	const FVector From = GetActorLocation();
	const float Feet = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHShade), false, this);
	const bool bShow = bShowGroundShadow && !IsHidden() && GetWorld()->LineTraceSingleByChannel(H, From, From - FVector(0, 0, Feet + 450.f), ECC_Visibility, Q);
	GroundShadow->SetVisibility(bShow);
	if (bShow)
	{
		const float Up = FMath::Max(From.Z - Feet - H.ImpactPoint.Z, 0.f);
		const float Size = 1.f - 0.55f * FMath::Clamp(Up / 220.f, 0.f, 1.f);
		const FVector Ahead = FVector::VectorPlaneProject(GetActorForwardVector(), H.ImpactNormal).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
		GroundShadow->SetWorldLocationAndRotation(H.ImpactPoint + H.ImpactNormal * 1.5f, FRotationMatrix::MakeFromZX(H.ImpactNormal, Ahead).Rotator());
		GroundShadow->SetWorldScale3D(FVector(0.62f, 0.80f, 1.f) * Size);
	}
}

void ADHAvocet::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Shade();
	APlayerController* P = Cast<APlayerController>(GetController());
	if (!P)
	{
		return;
	}
	const auto Down = [P](const FKey& A, const FKey& B) { return P->IsInputKeyDown(A) || P->IsInputKeyDown(B) ? 1.f : 0.f; };
	const auto Stick = [P](const FKey& K) { const float V = P->GetInputAnalogKeyState(K); return FMath::Abs(V) > 0.18f ? V : 0.f; };
	const float Fwd = Down(EKeys::W, EKeys::Up) - Down(EKeys::S, EKeys::Down) + Stick(EKeys::Gamepad_LeftY);
	const float Side = Down(EKeys::D, EKeys::Right) - Down(EKeys::A, EKeys::Left) + Stick(EKeys::Gamepad_LeftX);

	float Mx = 0.f, My = 0.f;
	P->GetInputMouseDelta(Mx, My);
	FRotator R = P->GetControlRotation();
	R.Yaw += Mx * 1.1f + Stick(EKeys::Gamepad_RightX) * 140.f * DeltaTime;
	R.Pitch = FMath::Clamp(FRotator::NormalizeAxis(R.Pitch) + My * 1.1f + Stick(EKeys::Gamepad_RightY) * 90.f * DeltaTime, -62.f, 48.f);
	R.Roll = 0.f;
	P->SetControlRotation(R);

	const bool bSprint = P->IsInputKeyDown(EKeys::LeftShift) || P->IsInputKeyDown(EKeys::Gamepad_LeftThumbstick);
	const bool bWalk = P->IsInputKeyDown(EKeys::LeftControl);
	const float Want = bSprint ? SprintSpeed : bWalk ? WalkSpeed : RunSpeed;
	GetCharacterMovement()->MaxWalkSpeed = FMath::FInterpConstantTo(GetCharacterMovement()->MaxWalkSpeed, Want, DeltaTime, 900.f);

	const FRotator Flat(0, R.Yaw, 0);
	const FVector Move = (Flat.RotateVector(FVector::ForwardVector) * Fwd + Flat.RotateVector(FVector::RightVector) * Side).GetClampedToMaxSize(1.f);
	if (!Move.IsNearlyZero())
	{
		AddMovementInput(Move);
	}
	if (P->WasInputKeyJustPressed(EKeys::SpaceBar) || P->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Bottom))
	{
		Jump();
	}
	else if (!P->IsInputKeyDown(EKeys::SpaceBar) && !P->IsInputKeyDown(EKeys::Gamepad_FaceButton_Bottom))
	{
		StopJumping();
	}
	const float Fov = FieldOfView * (1.f + 0.08f * FMath::Clamp((GetVelocity().Size2D() - RunSpeed) / 200.f, 0.f, 1.f));
	Camera->SetFieldOfView(FMath::FInterpTo(Camera->FieldOfView, Fov, DeltaTime, 4.f));
}
