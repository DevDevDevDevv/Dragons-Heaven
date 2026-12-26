#include "DHAvocet.h"

#include "DHAirship.h"

#include "DHProgress.h"

#include "DHArmsComponent.h"
#include "Animation/AnimTypes.h"
#include "AnimationRuntime.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"
#include "DHAvocetAnimInstance.h"
#include "DHCombatComponent.h"
#include "DHCoverComponent.h"
#include "DHCrowdSubsystem.h"
#include "DHDragonsFire.h"
#include "DHFightComponent.h"
#include "DHFighter.h"
#include "DHFootMovement.h"
#include "DHGunComponent.h"
#include "DHKeys.h"
#include "DHLegs.h"
#include "DHLockOnComponent.h"
#include "DHPhysiqueComponent.h"
#include "DHRestComponent.h"
#include "DHClimbComponent.h"
#include "DHSneakComponent.h"
#include "DHSpeedSense.h"
#include "DHTram.h"
#include "DHVitalsComponent.h"
#include "DHWardrobe.h"
#include "DHWheel.h"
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

	Watch = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Watch"));
	Watch->SetupAttachment(M);
	Watch->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Watch->SetGenerateOverlapEvents(false);
	Watch->SetCanEverAffectNavigation(false);
	Watch->SetRenderCustomDepth(true);
	Watch->SetCustomDepthStencilValue(2);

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
	// she is one against many: what throws anybody else down in four hits takes her six
	Vitals->HurtShare = 0.65f;
	Combat = CreateDefaultSubobject<UDHCombatComponent>(TEXT("Combat"));
	Combat->bRespawns = true;
	Fight = CreateDefaultSubobject<UDHFightComponent>(TEXT("Fight"));
	LockOn = CreateDefaultSubobject<UDHLockOnComponent>(TEXT("LockOn"));
	Arms = CreateDefaultSubobject<UDHArmsComponent>(TEXT("Arms"));
	Gun = CreateDefaultSubobject<UDHGunComponent>(TEXT("Gun"));
	Physique = CreateDefaultSubobject<UDHPhysiqueComponent>(TEXT("Physique"));
	Rest = CreateDefaultSubobject<UDHRestComponent>(TEXT("Rest"));
	Cover = CreateDefaultSubobject<UDHCoverComponent>(TEXT("Cover"));
	Sneak = CreateDefaultSubobject<UDHSneakComponent>(TEXT("Sneak"));
	Climb = CreateDefaultSubobject<UDHClimbComponent>(TEXT("Climb"));
	Legs = CreateDefaultSubobject<UDHLegsComponent>(TEXT("Legs"));
	Gun->HandRate = 1.2f;
	Arms->ActRate = Gun->HandRate;
}

FString ADHAvocet::ReportLegs() const
{
	return Legs->Report();
}

FString ADHAvocet::ReportView() const
{
	return FString::Printf(TEXT("%s arm %.0f offset %.0f %.0f fov %.0f turn %.0f shoulder %.2f foes %d nearest %.0f cm away, %.0f tall"), bBrawling ? TEXT("brawl") : TEXT("calm"), Arm->TargetArmLength, Arm->SocketOffset.Y,
		Arm->SocketOffset.Z, Camera->FieldOfView, Camera->GetRelativeRotation().Yaw, Shoulder, Foes, FoeAway, FoeTall);
}

float ADHAvocet::Clear(const FVector& From, const FVector& To, bool bWalls) const
{
	const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHClear), false, this);
	const FCollisionShape Ball = FCollisionShape::MakeSphere(14.f);
	FHitResult H;
	float Free = 1.f;
	if (bWalls && GetWorld()->SweepSingleByChannel(H, From, To, FQuat::Identity, ECC_Camera, Ball, Q))
	{
		Free = H.Time;
	}
	// machines let the view of whoever drives them pass, so the channel of the view does not know them
	const FCollisionObjectQueryParams Rides(ECC_Vehicle);
	if (GetWorld()->SweepSingleByObjectType(H, From, To, FQuat::Identity, Rides, Ball, Q))
	{
		if (!H.bStartPenetrating)
		{
			Free = FMath::Min(Free, H.Time);
		}
		else if (GetWorld()->LineTraceSingleByObjectType(H, From, To, Rides, Q) && !H.bStartPenetrating)
		{
			// it stands so close beside her that the ball touches it from the start: the thin line still tells where its side is
			Free = FMath::Min(Free, FMath::Max(H.Time - 0.06f, 0.02f));
		}
	}
	return Free;
}

void ADHAvocet::Watchful(float DeltaTime)
{
	// whoever the lock holds, otherwise the nearest of those who mean her harm
	const float Reach = bBrawling ? 720.f : 520.f;
	const FVector Me = GetActorLocation();
	AActor* Near = LockOn->GetTarget();
	float Best = Near ? -1.f : Reach;
	Foes = 0;
	bool bFaced = false;
	TArray<FVector, TInlineAllocator<12>> Around;
	for (TActorIterator<ADHFighter> It(GetWorld()); It; ++It)
	{
		const float D = FVector::Dist(It->GetActorLocation(), Me);
		if (D > Reach || !It->Vitals->IsAlive() || !(It->bAIEnabled || It->Fight->IsFighting()))
		{
			continue;
		}
		bFaced = true;
		++Foes;
		Around.Add(It->GetActorLocation());
		// the one she is already looking at counts as a little nearer, so that the view does not hop between two
		const float Seems = D - (Foe == *It ? 90.f : 0.f);
		if (Seems < Best)
		{
			Best = Seems;
			Near = *It;
		}
	}
	Foe = Near;
	if (bFaced)
	{
		// nobody strolls through a brawl
		UDHCrowdSubsystem::Noise(this, Me, 1100.f);
	}
	// the view goes to the shoulder as soon as somebody squares up to her, not only once she strikes back
	bBrawling = !IsValid(Dragon) && !Gun->GetGun() && !Cover->IsIn() && Vitals->IsAlive() && (Fight->IsFighting() || LockOn->GetTarget() || bFaced);
	SinceSwap += DeltaTime;
	if (!bBrawling)
	{
		Hidden = 0.f;
		FoeTall = 176.f;
		FoeAway = 200.f;
		Crowd = 0.f;
		LockOn->Swing = LockOn->Level = 0.f;
	}
	else
	{
		const float Tall = Near ? FMath::Clamp(Near->GetSimpleCollisionHalfHeight() * 2.f, 150.f, 1400.f) : 176.f;
		FoeTall = FMath::FInterpTo(FoeTall, Tall, DeltaTime, 2.f);
		FoeAway = FMath::FInterpTo(FoeAway, Near ? FMath::Clamp(static_cast<float>(FVector::Dist2D(Near->GetActorLocation(), Me)), 120.f, 1200.f) : 200.f, DeltaTime, 2.2f);
		Crowd = FMath::FInterpTo(Crowd, FMath::Clamp(Foes - 1.f, 0.f, 3.f), DeltaTime, 1.6f);
		// Over one shoulder her own body can stand before the one she fights, a wall or a machine can push the view into her back, and of
		// several who are round her some can be outside the picture. When that lasts, and the other side shows more, the view goes
		// round once, and stays there for a while
		const AActor* Held = LockOn->GetTarget();
		const float Small = 1.f - FMath::Clamp((FoeTall - 190.f) / 300.f, 0.f, 1.f), Swings = Held ? CloseSwing * Small * (1.f - FMath::Clamp((FoeAway - 380.f) / 320.f, 0.f, 1.f)) : 0.f;
		const FVector Eye = Arm->GetComponentLocation();
		const float Line = Held ? static_cast<float>((Held->GetActorLocation() - Me).Rotation().Yaw) : static_cast<float>(GetControlRotation().Yaw);
		const float Length = CloseArmLength + 34.f * Crowd;
		const auto Shows = [&](float Side)
		{
			const FRotator Yaw(0, Line - Swings * Side, 0);
			const FVector Cam = Eye - Yaw.Vector() * Length + Yaw.RotateVector(FVector::RightVector) * ((CloseOffset.Y + (Held ? 0.f : 24.f)) * Side) + FVector(0, 0, CloseOffset.Z);
			const float View = Yaw.Yaw - CloseTurnIn * Side, Hers = FMath::FindDeltaAngleDegrees(View, static_cast<float>((Me - Cam).Rotation().Yaw));
			const float ToHer = FVector::Dist2D(Me, Cam);
			float Sum = 0.f;
			for (const FVector& F : Around)
			{
				const float At = FMath::FindDeltaAngleDegrees(View, static_cast<float>((F - Cam).Rotation().Yaw)), Off = FVector::Dist2D(F, Cam);
				const bool bInside = FMath::Abs(At) < CloseFieldOfView * 0.46f && Off > 60.f;
				const bool bBehindHer = Off > ToHer && FMath::Abs(At - Hers) < FMath::RadiansToDegrees(24.f / FMath::Max(ToHer, 100.f));
				// whoever she is fighting counts most, and the near ones more than those further off
				const float Counts = Near && F.Equals(Near->GetActorLocation(), 5.) ? 2.f : FVector::Dist2D(F, Me) < 320. ? 1.f : 0.5f;
				Sum += bInside ? (bBehindHer ? 0.35f : 1.f) * Counts : 0.f;
			}
			const float Free = Clear(Eye, Cam, true);
			return Sum - (Free < 0.62f ? 3.f * (1.f - Free) : 0.f);
		};
		const bool bBad = Shows(-WantShoulder) > Shows(WantShoulder) + 0.85f;
		LockOn->Swing = FMath::FInterpTo(LockOn->Swing, -Swings * WantShoulder, DeltaTime, 2.6f);
		LockOn->Level = FMath::FInterpTo(LockOn->Level, Small, DeltaTime, 3.f);
		Hidden = bBad ? Hidden + DeltaTime : FMath::Max(Hidden - DeltaTime * 2.f, 0.f);
		if (Hidden > 0.7f && SinceSwap > 2.2f)
		{
			WantShoulder = -WantShoulder;
			SinceSwap = Hidden = 0.f;
		}
	}
	if (Cover->IsIn())
	{
		// along a wall the view is on the side she is looking to, so that it sees past the end of it first
		WantShoulder = Cover->GetSide();
	}
	Shoulder = FMath::FInterpTo(Shoulder, WantShoulder, DeltaTime, 4.5f);
}

void ADHAvocet::Veil()
{
	const float Away = FVector::Dist(Camera->GetComponentLocation(), Arm->GetComponentLocation());
	const bool bNear = Away < (bVeiled ? 95.f : 80.f) && Sneak->GetMode() != EDHSneak::Shaft;
	if (bNear == bVeiled)
	{
		return;
	}
	bVeiled = bNear;
	const auto Take = [this](const AActor* A)
	{
		TInlineComponentArray<UPrimitiveComponent*> All(A);
		for (UPrimitiveComponent* C : All)
		{
			// her shadow stays on the wall; what is hidden for reasons of its own casts none
			C->SetCastHiddenShadow(bVeiled && C->CastShadow && C->IsVisible());
			C->SetOwnerNoSee(bVeiled);
		}
	};
	Take(this);
	TArray<AActor*> With;
	GetAttachedActors(With, true, true);
	for (const AActor* A : With)
	{
		Take(A);
	}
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

void ADHAvocet::BeginPlay()
{
	Super::BeginPlay();
	FDHFeel::Apply(this);
	if (GetMesh()->GetSkeletalMeshAsset())
	{
		const FReferenceSkeleton& Ref = GetMesh()->GetSkeletalMeshAsset()->GetRefSkeleton();
		const int32 Bone = Ref.FindBoneIndex(WatchBone);
		if (Bone != INDEX_NONE)
		{
			Watch->AttachToComponent(GetMesh(), FAttachmentTransformRules::KeepRelativeTransform, WatchBone);
			Watch->SetRelativeTransform(WatchSeat.GetRelativeTransform(FAnimationRuntime::GetComponentSpaceTransformRefPose(Ref, Bone)));
			WatchBase = Watch->GetRelativeTransform();
		}
	}
	if (UDHWardrobe* W = UDHWardrobe::Get(this))
	{
		W->Follow(GetMesh());
	}
}

void ADHAvocet::SeatWatch(float Share)
{
	// closer to the bone and smaller by the same share, so that the strap goes around whatever is on her wrist
	const USkeletalMesh* M = GetMesh()->GetSkeletalMeshAsset();
	const int32 Hand = M ? M->GetRefSkeleton().FindBoneIndex(TEXT("hand_l")) : INDEX_NONE;
	if (Hand != INDEX_NONE)
	{
		const FVector Along = WatchBase.GetLocation().ProjectOnTo(M->GetRefSkeleton().GetRefBonePose()[Hand].GetLocation());
		Watch->SetRelativeLocation(FMath::Lerp(Along, WatchBase.GetLocation(), Share));
		Watch->SetRelativeScale3D(WatchBase.GetScale3D() * Share);
	}
}

void ADHAvocet::CalcCamera(float DeltaTime, FMinimalViewInfo& OutResult)
{
	Super::CalcCamera(DeltaTime, OutResult);
	const bool bOn = bReadsWatch && !IsValid(Dragon);
	ReadShare = FMath::FInterpConstantTo(ReadShare, bOn ? 1.f : 0.f, DeltaTime, bOn ? 2.4f : 3.2f);
	if (ReadShare <= 0.f)
	{
		WatchHeld = FVector::ZeroVector;
		return;
	}
	// The watch is followed where it is on her, not where it is in the world, so that the eye is steady and she may stand on something that moves
	const FTransform Her = GetActorTransform();
	const FVector Now = Her.InverseTransformPosition(Watch->Bounds.Origin);
	WatchHeld = WatchHeld.IsZero() ? Now : FMath::VInterpTo(WatchHeld, Now, DeltaTime, 7.f);
	const FVector At = Her.TransformPosition(WatchHeld), Eye = Her.TransformPosition(WatchHeld + WatchEye);
	const float Wide = FMath::Tan(FMath::DegreesToRadians(WatchFov * 0.5f));
	FRotator Look = (At - Eye).Rotation();
	const FVector Right = FRotationMatrix(Look).GetUnitAxis(EAxis::Y);
	Look = (At + Right * (FVector::Dist(At, Eye) * Wide * WatchAside) - Eye).Rotation();
	const float K = FMath::InterpEaseInOut(0.f, 1.f, ReadShare, 2.f);
	OutResult.Location = FMath::Lerp(OutResult.Location, Eye, K);
	OutResult.Rotation = FQuat::Slerp(OutResult.Rotation.Quaternion(), Look.Quaternion(), K).Rotator();
	OutResult.FOV = FMath::Lerp(OutResult.FOV, WatchFov, K);
}

void ADHAvocet::PossessedBy(AController* NewController)
{
	Super::PossessedBy(NewController);
	if (UDHPlayerProgress* P = UDHPlayerProgress::Get(this); P && NewController && NewController->IsPlayerController())
	{
		P->Dress(this);
	}
}

void ADHAvocet::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Legs->Begin(DeltaTime);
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
	if (UDHAvocetAnimInstance* A = Cast<UDHAvocetAnimInstance>(GetMesh()->GetAnimInstance()))
	{
		A->bHoldLook = bReadsWatch && P && !Gun->GetGun();
	}
	if (!P)
	{
		bReadsWatch = false;
		return;
	}
	const auto Stick = [P](const FKey& K) { const float V = P->GetInputAnalogKeyState(K); return FMath::Abs(V) > 0.18f ? V : 0.f; };
	const float Fwd = FDHKeys::Axis(P, EDHAct::Forward, EDHAct::Back) + Stick(EKeys::Gamepad_LeftY);
	const float Side = FDHKeys::Axis(P, EDHAct::Right, EDHAct::Left) + Stick(EKeys::Gamepad_LeftX);

	float Mx = 0.f, My = 0.f;
	P->GetInputMouseDelta(Mx, My);
	// sighting along a gun, the view turns slower: the same sweep of the hand moves the mark less
	const bool bSighting = Gun->IsAiming();
	const FVector2D Look = FVector2D(Mx * 1.1f + Stick(EKeys::Gamepad_RightX) * 140.f * DeltaTime, My * 1.1f + Stick(EKeys::Gamepad_RightY) * 90.f * DeltaTime) * (bSighting ? AimLook : 1.f);
	if (FDHKeys::Hit(P, EDHAct::Lock))
	{
		LockOn->Toggle();
	}
	if (FDHKeys::Hit(P, EDHAct::NextFoe))
	{
		LockOn->Switch(1);
	}
	else if (FDHKeys::Hit(P, EDHAct::LastFoe))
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
	if (FDHKeys::Hit(P, EDHAct::Shoulder))
	{
		// what the player chose stays for a good while
		WantShoulder = -WantShoulder;
		SinceSwap = -4.f;
	}
	Watchful(DeltaTime);
	Veil();
	const bool bBrawl = bBrawling;
	const UDHTramLine* Trams = GetWorld()->GetSubsystem<UDHTramLine>();
	const bool bAboard = Trams && Trams->GetRidden();
	// aboard, the view must move with the carriage and not swim after it
	Arm->bEnableCameraLag = !bAboard && !ADHAirship::Under(this) && Sneak->GetMode() != EDHSneak::Shaft;
	if (IsValid(Dragon))
	{
		// the gun is longer than two people: the view stands off to its side, draws in as it gathers, and falls far back to take in what it did
		const float Charge = Dragon->GetCharge(), After = Dragon->GetSinceShot();
		Yielded = 0.f;
		Behold = FMath::FInterpTo(Behold, After < 13.f ? 4.4f : 1.f, DeltaTime, After < 13.f ? 1.6f : 0.8f);
		Arm->TargetArmLength = FMath::FInterpTo(Arm->TargetArmLength, FMath::Lerp(520.f, 390.f, Charge) * Behold, DeltaTime, 4.f);
		Arm->SocketOffset = FMath::VInterpTo(Arm->SocketOffset, FVector(0.f, FMath::Lerp(105.f, 140.f, Charge), 55.f + 90.f * (Behold - 1.f)), DeltaTime, 4.f);
	}
	else
	{
		Behold = 1.f;
		// hand to hand, over the shoulder: further back as the other steps away, for one who is taller, and for every one more
		float Length = ArmLength;
		FVector Offset = EaseOffset * FVector(1.f, Shoulder, 1.f);
		if (bBrawl)
		{
			const float Over = FMath::Clamp((FoeTall - 190.f) / 600.f, 0.f, 1.f);
			Length = CloseArmLength + FMath::Clamp((FoeAway - 210.f) * 0.2f, -14.f, 120.f) + 34.f * Crowd + 210.f * Over;
			Offset = FVector(0.f, (CloseOffset.Y + (LockOn->GetTarget() ? 6.f * Crowd : 24.f)) * Shoulder, CloseOffset.Z + 9.f * Crowd + 46.f * Over);
		}
		if (Rest->GetShare() > 0.01f && !bBrawl)
		{
			// seated or leaning she is looked at from nearer by, and from where a seated head is
			const float K = Rest->GetShare();
			Length = FMath::Lerp(Length, 300.f, K);
			Offset = FMath::Lerp(Offset, FVector(0.f, 46.f, Rest->GetKind() == EDHRest::Seat ? -14.f : 14.f), K);
			// lying she is looked at from a little higher
			Offset = FMath::Lerp(Offset, FVector(0.f, 30.f, 34.f), Rest->GetPose().Lying);
		}
		if (!bBrawl)
		{
			Sneak->View(Length, Offset);
		}
		if (Cover->IsIn())
		{
			// from behind something low the view looks over it, from behind something high past the end of it
			const bool bPeeks = Cover->IsPeeking();
			Length = bPeeks ? 225.f : 290.f;
			Offset = Cover->IsLow() ? FVector(0.f, 62.f * Shoulder, bPeeks ? 16.f : -6.f) : FVector(0.f, (bPeeks ? 118.f : 78.f) * Shoulder, 16.f);
		}
		if (bAboard)
		{
			// inside a carriage there is no room behind her
			Length = FMath::Min(Length, 185.f);
			Offset = FVector(0.f, 40.f, FMath::Lerp(26.f, -12.f, Rest->GetShare()));
		}
		// she is caught by her knees, and the view gives with her: less of it in a fight and along a gun
		Arm->SetRelativeLocation(FVector(0.f, 0.f, 34.f + Legs->GetSink() * (bSighting ? 0.25f : bBrawl ? 0.5f : 1.f)));
		if (!bBrawl)
		{
			Length += Legs->GetFurther();
		}
		const FVector Sight(AimOffset.X, AimOffset.Y * Shoulder, AimOffset.Z);
		// the view follows her late, by her speed over the lag: coming towards it she would leave the picture below
		const float Towards = bBrawl && !bSighting && !bAboard && Arm->bEnableCameraLag ? FMath::Clamp(static_cast<float>(-(GetVelocity() | FRotationMatrix(FRotator(0.f, GetControlRotation().Yaw, 0.f)).GetUnitAxis(EAxis::X))), 0.f, 1000.f) : 0.f;
		const float Base = FMath::Max(Arm->TargetArmLength - Yielded, 0.f);
		Yielded = FMath::FInterpTo(Yielded, Towards * CloseYield / FMath::Max(Arm->CameraLagSpeed, 1.f), DeltaTime, Arm->CameraLagSpeed);
		Arm->TargetArmLength = FMath::FInterpTo(Base, bSighting ? AimArmLength : Length, DeltaTime, bSighting ? 9.f : bBrawl ? 4.2f : 2.8f) + Yielded;
		Arm->SocketOffset = FMath::VInterpTo(Arm->SocketOffset, bSighting ? Sight : Offset, DeltaTime, bSighting ? 9.f : bBrawl ? 5.f : 3.2f);
		if (!bAboard)
		{
			// a machine that stops right behind her must not fill the view
			const FRotator View = GetControlRotation();
			const FVector Eye = Arm->GetComponentLocation() + Arm->TargetOffset;
			const float Free = Clear(Eye, Eye - View.Vector() * Arm->TargetArmLength + View.RotateVector(Arm->SocketOffset), false);
			if (Free < 1.f)
			{
				Arm->TargetArmLength *= Free;
				Yielded *= Free;
				Arm->SocketOffset *= Free;
			}
		}
	}
	Camera->SetRelativeRotation(FRotator(0.f, FMath::FInterpTo(static_cast<float>(Camera->GetRelativeRotation().Yaw), bBrawl && !bAboard && !bSighting ? -CloseTurnIn * Shoulder : 0.f, DeltaTime, 4.f), 0.f));

	const bool bSprint = FDHKeys::Down(P, EDHAct::Sprint);
	const bool bWalk = FDHKeys::Down(P, EDHAct::Walk);
	// on a bench, at a railing or on the way there her body is not the keys' to move
	if (!IsValid(Dragon) && Rest->Drive(P, Fwd, Side, DeltaTime))
	{
		Cover->Leave();
		Fight->SetIntent(FVector::ZeroVector, false);
		Fight->SetBlock(false);
		Gun->SetAim(false);
		StopJumping();
		Camera->SetFieldOfView(FMath::FInterpTo(Camera->FieldOfView, FMath::Lerp(FieldOfView, 66.f, Rest->GetShare()), DeltaTime, 3.f));
		return;
	}
	// nor with an arm round somebody's neck, with him over her shoulder, at a lock or in a shaft
	if (!IsValid(Dragon) && Sneak->Drive(P, Fwd, Side, DeltaTime))
	{
		Fight->SetIntent(FVector::ZeroVector, false);
		Fight->SetBlock(false);
		Gun->SetAim(false);
		StopJumping();
		Camera->SetFieldOfView(FMath::FInterpTo(Camera->FieldOfView, FieldOfView, DeltaTime, 3.f));
		return;
	}
	const float Want = IsValid(Dragon) ? (Dragon->IsBusy() ? 40.f : bWalk ? WalkSpeed * 0.8f : 260.f) : Legs->Limit(Sneak->LimitSpeed(Fight->LimitSpeed(bSprint ? SprintSpeed : bWalk ? WalkSpeed : RunSpeed), bWalk));
	GetCharacterMovement()->MaxWalkSpeed = FMath::FInterpConstantTo(GetCharacterMovement()->MaxWalkSpeed, Want, DeltaTime, SpeedRise);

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
	// ---- what she has in her hands: 1 puts everything away, 2 and up draw, and the wheel goes through all of it
	for (int32 i = 0; i < 5; ++i)
	{
		if (FDHKeys::Hit(P, static_cast<EDHAct>(static_cast<int32>(EDHAct::Slot1) + i)))
		{
			TakeDragon(false);
			Arms->Draw(i - 1);
		}
	}
	if (UDHWheelSubsystem* Wheel = UDHWheelSubsystem::Get(this))
	{
		Wheel->Listen(P, this, false);
	}
	// behind a wall her legs are the cover's to move, and so is the moment at which the gun may come up
	if (IsValid(Dragon))
	{
		Cover->Leave();
	}
	const bool bCovered = Cover->Drive(P, Move, DeltaTime);
	// ---- the fight: what she is told to do, and who she is watching
	Fight->SetTarget(bCovered ? nullptr : LockOn->GetTarget());
	Fight->SetIntent(bCovered ? FVector::ZeroVector : Move, bSprint && !bCovered);
	// A gun in hand is sighted where another weapon is raised to guard, and fired where another strikes
	const bool bGun = Gun->GetGun() != nullptr;
	const bool bRaise = FDHKeys::Down(P, bGun ? EDHAct::Aim : EDHAct::Guard);
	const bool bDragon = IsValid(Dragon);
	Fight->SetBlock(bRaise && !bGun && !bDragon && !bCovered);
	Gun->SetAim(bGun && (bCovered ? Cover->IsReady() : bRaise));
	Gun->SetFinger(bGun && FDHKeys::Down(P, EDHAct::Fire));
	if (const APlayerCameraManager* View = P->PlayerCameraManager)
	{
		// the picture is one frame old: aboard a ship under way the eye has gone on with her since, up as well as along
		Gun->SetView(View->GetCameraLocation() + ADHAirship::StepAt(this, GetActorLocation()), View->GetCameraRotation().Vector(), LockOn->GetTarget());
	}
	if (FDHKeys::Hit(P, bGun || bDragon ? EDHAct::Fire : EDHAct::Strike))
	{
		if (bDragon)
		{
			Dragon->Begin();
		}
		else if (bGun)
		{
			// from behind a wall the shot waits until she is out
			if (!bCovered)
			{
				Gun->Trigger();
			}
		}
		else
		{
			Fight->Press(EDHFightInput::Light);
		}
	}
	if (FDHKeys::Hit(P, EDHAct::Reload))
	{
		if (bGun)
		{
			Gun->Reload();
		}
		else if (!bDragon && !bCovered)
		{
			// empty hands have nothing to load: they take hold
			Fight->Press(EDHFightInput::Grab);
		}
	}
	if (bDragon)
	{
		// both hands are full
	}
	else if (FDHKeys::Hit(P, EDHAct::Heavy))
	{
		Fight->Press(EDHFightInput::Heavy);
	}
	if (!bDragon && FDHKeys::Hit(P, EDHAct::Dodge))
	{
		Fight->Press(EDHFightInput::Dodge);
	}
	// in a blow, a dodge or a fall, thrown off her feet or dead, her legs are not hers to command
	const bool bHers = Combat->CanMove() && Fight->CanStep() && !bCovered;
	Legs->Drive(Move, bHers, DeltaTime);
	if (bHers && !Move.IsNearlyZero())
	{
		AddMovementInput(Move);
	}
	if (bHers && Combat->CanAct() && !(bDragon && Dragon->IsBusy()) && FDHKeys::Hit(P, EDHAct::Jump))
	{
		Legs->AskJump();
	}
	const float Kick = 5.f * FMath::Square(FMath::Clamp(1.f - Fight->SinceParry() / 0.35f, 0.f, 1.f));
	const float Fov = bSighting ? AimFieldOfView : bBrawl ? CloseFieldOfView - Kick : FieldOfView * (1.f + 0.07f * (Behold - 1.f)) * (1.f + 0.08f * FMath::Clamp((GetVelocity().Size2D() - RunSpeed) / 200.f, 0.f, 1.f));
	Camera->SetFieldOfView(FMath::FInterpTo(Camera->FieldOfView, Fov, DeltaTime, bSighting ? 9.f : 4.f));
}

void ADHAvocet::UnPossessed()
{
	Super::UnPossessed();
	Rest->Rise(true);
	Cover->Leave();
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
