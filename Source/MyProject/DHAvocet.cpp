#include "DHAvocet.h"

#include "DHArmsComponent.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"
#include "DHAvocetAnimInstance.h"
#include "DHCombatComponent.h"
#include "DHCrowdSubsystem.h"
#include "DHDragonsFire.h"
#include "DHFightComponent.h"
#include "DHFighter.h"
#include "DHFootMovement.h"
#include "DHGunComponent.h"
#include "DHLockOnComponent.h"
#include "DHPhysiqueComponent.h"
#include "DHTram.h"
#include "DHVitalsComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputCoreTypes.h"

ADHAvocet::ADHAvocet(const FObjectInitializer& Initializer)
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
	Arm->TargetArmLength = ArmLength;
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

	Vitals = CreateDefaultSubobject<UDHVitalsComponent>(TEXT("Vitals"));
	// left alone for a few seconds she gets her breath back
	Vitals->RestRate = 9.f;
	Combat = CreateDefaultSubobject<UDHCombatComponent>(TEXT("Combat"));
	Combat->bRespawns = true;
	Fight = CreateDefaultSubobject<UDHFightComponent>(TEXT("Fight"));
	LockOn = CreateDefaultSubobject<UDHLockOnComponent>(TEXT("LockOn"));
	Arms = CreateDefaultSubobject<UDHArmsComponent>(TEXT("Arms"));
	Gun = CreateDefaultSubobject<UDHGunComponent>(TEXT("Gun"));
	Physique = CreateDefaultSubobject<UDHPhysiqueComponent>(TEXT("Physique"));
}

void ADHAvocet::ShadeUnder(const ACharacter* Body, UStaticMeshComponent* Patch, bool bShow)
{
	if (!Body || !Patch)
	{
		return;
	}
	FHitResult H;
	const FVector From = Body->GetActorLocation();
	const float Feet = Body->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHShade), false, Body);
	bShow = bShow && !Body->IsHidden() && Body->GetWorld()->LineTraceSingleByChannel(H, From, From - FVector(0, 0, Feet + 450.f), ECC_Visibility, Q);
	Patch->SetVisibility(bShow);
	if (bShow)
	{
		const float Up = FMath::Max(From.Z - Feet - H.ImpactPoint.Z, 0.f);
		const float Size = 1.f - 0.55f * FMath::Clamp(Up / 220.f, 0.f, 1.f);
		const FVector Ahead = FVector::VectorPlaneProject(Body->GetActorForwardVector(), H.ImpactNormal).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
		Patch->SetWorldLocationAndRotation(H.ImpactPoint + H.ImpactNormal * 1.5f, FRotationMatrix::MakeFromZX(H.ImpactNormal, Ahead).Rotator());
		Patch->SetWorldScale3D(FVector(0.62f, 0.80f, 1.f) * Size);
	}
}

void ADHAvocet::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	ShadeUnder(this, GroundShadow, bShowGroundShadow);
	if (UDHAvocetAnimInstance* A = Cast<UDHAvocetAnimInstance>(GetMesh()->GetAnimInstance()))
	{
		// both hands stay on the great gun wherever it swings
		const bool bHolds = IsValid(Dragon) && !IsHidden() && Combat->CanMove();
		A->GripWeight = FMath::FInterpTo(A->GripWeight, bHolds ? 1.f : 0.f, DeltaTime, 9.f);
		for (int32 i = 0; bHolds && i < 2; ++i)
		{
			A->GripAt[i] = GetMesh()->GetComponentTransform().InverseTransformPosition(Dragon->Grip(i));
		}
	}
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
	// sighting along a gun, the view turns slower: the same sweep of the hand moves the mark less
	const bool bSighting = Gun->IsAiming();
	const FVector2D Look = FVector2D(Mx * 1.1f + Stick(EKeys::Gamepad_RightX) * 140.f * DeltaTime, My * 1.1f + Stick(EKeys::Gamepad_RightY) * 90.f * DeltaTime) * (bSighting ? AimLook : 1.f);
	if (P->WasInputKeyJustPressed(EKeys::T) || P->WasInputKeyJustPressed(EKeys::MiddleMouseButton) || P->WasInputKeyJustPressed(EKeys::Gamepad_RightThumbstick))
	{
		LockOn->Toggle();
	}
	if (P->WasInputKeyJustPressed(EKeys::MouseScrollUp))
	{
		LockOn->Switch(1);
	}
	else if (P->WasInputKeyJustPressed(EKeys::MouseScrollDown))
	{
		LockOn->Switch(-1);
	}
	FRotator R = P->GetControlRotation();
	// an enemy held by the lock steers the view; otherwise it is the player's
	if (LockOn->Steer(P, Look, DeltaTime))
	{
		R = P->GetControlRotation();
	}
	else
	{
		R.Yaw += Look.X;
		R.Pitch = FMath::Clamp(FRotator::NormalizeAxis(R.Pitch) + Look.Y, -62.f, 48.f);
		R.Roll = 0.f;
		P->SetControlRotation(R);
	}
	if (!bEaseOffset)
	{
		bEaseOffset = true;
		EaseOffset = Arm->SocketOffset;
	}
	// the view goes to the shoulder as soon as somebody squares up to her, not only once she strikes back
	bool bFaced = false;
	const double Reach = Camera->GetRelativeRotation().Yaw < -1. ? 720. : 520.;
	for (TActorIterator<ADHFighter> It(GetWorld()); It && !bFaced; ++It)
	{
		bFaced = It->Vitals->IsAlive() && (It->bAIEnabled || It->Fight->IsFighting()) && FVector::DistSquared(It->GetActorLocation(), GetActorLocation()) < Reach * Reach;
	}
	const bool bBrawl = !IsValid(Dragon) && !Gun->GetGun() && Vitals->IsAlive() && (Fight->IsFighting() || LockOn->GetTarget() || bFaced);
	if (bFaced)
	{
		// nobody strolls through a brawl
		UDHCrowdSubsystem::Noise(this, GetActorLocation(), 1100.f);
	}
	const UDHTramLine* Trams = GetWorld()->GetSubsystem<UDHTramLine>();
	const bool bAboard = Trams && Trams->GetRidden();
	// aboard, the view must move with the carriage and not swim after it
	Arm->bEnableCameraLag = !bAboard;
	if (IsValid(Dragon))
	{
		// the gun is longer than two people: the view stands off to its side, draws in as it gathers, and falls far back to take in what it did
		const float Charge = Dragon->GetCharge(), After = Dragon->GetSinceShot();
		Behold = FMath::FInterpTo(Behold, After < 13.f ? 4.4f : 1.f, DeltaTime, After < 13.f ? 1.6f : 0.8f);
		Arm->TargetArmLength = FMath::FInterpTo(Arm->TargetArmLength, FMath::Lerp(520.f, 390.f, Charge) * Behold, DeltaTime, 4.f);
		Arm->SocketOffset = FMath::VInterpTo(Arm->SocketOffset, FVector(0.f, FMath::Lerp(105.f, 140.f, Charge), 55.f + 90.f * (Behold - 1.f)), DeltaTime, 4.f);
	}
	else
	{
		Behold = 1.f;
		// hand to hand, over the shoulder; an enemy held far off lets the view stand back a little
		float Length = ArmLength;
		FVector Offset = EaseOffset;
		if (bBrawl)
		{
			Length = FightArmLength;
			if (const AActor* Held = LockOn->GetTarget())
			{
				Length += FMath::Clamp((FVector::Dist(Held->GetActorLocation(), GetActorLocation()) - 250.f) * 0.10f, 0.f, 90.f);
			}
			Offset = FightOffset;
		}
		if (bAboard)
		{
			// inside a carriage there is no room behind her
			Length = FMath::Min(Length, 185.f);
			Offset = FVector(0.f, 40.f, 26.f);
		}
		Arm->TargetArmLength = FMath::FInterpTo(Arm->TargetArmLength, bSighting ? AimArmLength : Length, DeltaTime, bSighting ? 9.f : bBrawl ? 5.f : 3.f);
		Arm->SocketOffset = FMath::VInterpTo(Arm->SocketOffset, bSighting ? AimOffset : Offset, DeltaTime, bSighting ? 9.f : bBrawl ? 5.5f : 3.5f);
	}
	Camera->SetRelativeRotation(FRotator(0.f, FMath::FInterpTo(static_cast<float>(Camera->GetRelativeRotation().Yaw), bBrawl && !bAboard && !bSighting ? -FightTurnIn : 0.f, DeltaTime, 5.f), 0.f));

	const bool bSprint = P->IsInputKeyDown(EKeys::LeftShift) || P->IsInputKeyDown(EKeys::Gamepad_LeftThumbstick);
	const bool bWalk = P->IsInputKeyDown(EKeys::LeftControl);
	const float Want = IsValid(Dragon) ? (Dragon->IsBusy() ? 40.f : bWalk ? WalkSpeed * 0.8f : 260.f) : Fight->LimitSpeed(bSprint ? SprintSpeed : bWalk ? WalkSpeed : RunSpeed);
	GetCharacterMovement()->MaxWalkSpeed = FMath::FInterpConstantTo(GetCharacterMovement()->MaxWalkSpeed, Want, DeltaTime, 900.f);

	// Watching someone, ahead is toward them and sideways goes round them, wherever the camera has got to; otherwise the camera says
	FRotator Flat(0, R.Yaw, 0);
	if (const AActor* Watched = LockOn->GetTarget())
	{
		const FVector To = Watched->GetActorLocation() - GetActorLocation();
		if (To.SizeSquared2D() > 400.f)
		{
			Flat.Yaw = To.Rotation().Yaw;
		}
	}
	// Going round someone, she keeps her distance: whatever carries her outward as she turns is leaned against
	float Hold = 0.f;
	if (LockOn->GetTarget() && FMath::Abs(Fwd) < 0.1f && FMath::Abs(Side) > 0.1f)
	{
		Hold = FMath::Clamp((GetVelocity() | -Flat.Vector()) / FMath::Max(GetCharacterMovement()->MaxWalkSpeed, 1.f) * 2.f, -0.6f, 0.6f);
	}
	const FVector Move = (Flat.RotateVector(FVector::ForwardVector) * (Fwd + Hold) + Flat.RotateVector(FVector::RightVector) * Side).GetClampedToMaxSize(1.f);
	// ---- what she has in her hands. Until the weapon wheel is made: 1 puts everything away, 2 and up draw, the pad's cross goes round
	static const FKey Numbers[] = {EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five};
	for (int32 i = 0; i < UE_ARRAY_COUNT(Numbers); ++i)
	{
		if (P->WasInputKeyJustPressed(Numbers[i]))
		{
			TakeDragon(false);
			Arms->Draw(i - 1);
		}
	}
	if (P->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Right) || P->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Left))
	{
		TakeDragon(false);
		Arms->Cycle(P->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Right) ? 1 : -1);
	}
	// ---- the fight: what she is told to do, and who she is watching
	Fight->SetTarget(LockOn->GetTarget());
	Fight->SetIntent(Move, bSprint);
	// A gun in hand is sighted where another weapon is raised to guard, and fired where another strikes
	const bool bGun = Gun->GetGun() != nullptr;
	const bool bRaise = P->IsInputKeyDown(EKeys::RightMouseButton) || P->IsInputKeyDown(EKeys::Gamepad_LeftTrigger);
	const bool bDragon = IsValid(Dragon);
	Fight->SetBlock(bRaise && !bGun && !bDragon);
	Gun->SetAim(bRaise && bGun);
	if (const APlayerCameraManager* View = P->PlayerCameraManager)
	{
		Gun->SetView(View->GetCameraLocation(), View->GetCameraRotation().Vector(), LockOn->GetTarget());
	}
	if (P->WasInputKeyJustPressed(EKeys::LeftMouseButton) || P->WasInputKeyJustPressed(EKeys::Gamepad_RightShoulder))
	{
		if (bDragon)
		{
			Dragon->Begin();
		}
		else if (bGun)
		{
			Gun->Trigger();
		}
		else
		{
			Fight->Press(EDHFightInput::Light);
		}
	}
	if (P->WasInputKeyJustPressed(EKeys::R) || P->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Left))
	{
		Gun->Reload();
	}
	if (bDragon)
	{
		// both hands are full
	}
	else if (P->WasInputKeyJustPressed(EKeys::E) || P->WasInputKeyJustPressed(EKeys::Gamepad_RightTrigger))
	{
		Fight->Press(EDHFightInput::Heavy);
	}
	if (!bDragon && (P->WasInputKeyJustPressed(EKeys::LeftAlt) || P->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Right)))
	{
		Fight->Press(EDHFightInput::Dodge);
	}
	// in a blow, a dodge or a fall, thrown off her feet or dead, her legs are not hers to command
	const bool bHers = Combat->CanMove() && Fight->CanStep();
	if (bHers && !Move.IsNearlyZero())
	{
		AddMovementInput(Move);
	}
	if (bHers && Combat->CanAct() && !(bDragon && Dragon->IsBusy()) && (P->WasInputKeyJustPressed(EKeys::SpaceBar) || P->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Bottom)))
	{
		Jump();
	}
	else if (!P->IsInputKeyDown(EKeys::SpaceBar) && !P->IsInputKeyDown(EKeys::Gamepad_FaceButton_Bottom))
	{
		StopJumping();
	}
	const float Kick = 5.f * FMath::Square(FMath::Clamp(1.f - Fight->SinceParry() / 0.35f, 0.f, 1.f));
	const float Fov = bSighting ? AimFieldOfView : bBrawl ? FightFieldOfView - Kick : FieldOfView * (1.f + 0.07f * (Behold - 1.f)) * (1.f + 0.08f * FMath::Clamp((GetVelocity().Size2D() - RunSpeed) / 200.f, 0.f, 1.f));
	Camera->SetFieldOfView(FMath::FInterpTo(Camera->FieldOfView, Fov, DeltaTime, bSighting ? 9.f : 4.f));
}

void ADHAvocet::UnPossessed()
{
	Super::UnPossessed();
	// climbing into a machine lets go of whoever she was watching
	LockOn->Clear();
}

ADHDragonsFire* ADHAvocet::TakeDragon(bool bTake)
{
	if (bTake && !IsValid(Dragon))
	{
		Arms->Draw(-1);
		Dragon = ADHDragonsFire::Make(this, false);
	}
	else if (!bTake && IsValid(Dragon))
	{
		Dragon->Destroy();
		Dragon = nullptr;
	}
	return Dragon;
}
