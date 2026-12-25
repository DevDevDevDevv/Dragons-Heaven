#include "DHHoverVehicle.h"

#include "DHMech.h"

#include "Camera/CameraComponent.h"
#include "CanvasItem.h"
#include "Components/AudioComponent.h"
#include "Components/BoxComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "DHAvocetAnimInstance.h"
#include "DHBlast.h"
#include "DHHealthComponent.h"
#include "DHHoverBrain.h"
#include "DHHoverMovementComponent.h"
#include "DHKeys.h"
#include "DHStreets.h"
#include "DHVehicleAnimInstance.h"
#include "DHTitleSubsystem.h"
#include "DHWardrobe.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "Kismet/GameplayStatics.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"

static const FLinearColor HudCream(0.95f, 0.86f, 0.68f, 0.95f), HudInk(0.05f, 0.04f, 0.035f, 0.75f);

ADHHoverVehicle::ADHHoverVehicle()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics;
	AutoPossessAI = EAutoPossessAI::Disabled;

	Body = CreateDefaultSubobject<UBoxComponent>(TEXT("Body"));
	RootComponent = Body;
	Body->SetCollisionProfileName(TEXT("Vehicle"));
	Body->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	Body->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Body->SetLinearDamping(0.02f);
	Body->SetAngularDamping(0.3f);
	Body->SetHiddenInGame(true);
	Body->CanCharacterStepUpOn = ECB_No;

	Mesh = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(Body);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetAnimInstanceClass(UDHVehicleAnimInstance::StaticClass());
	Mesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	Mesh->bComponentUseFixedSkelBounds = true;
	// the paint pass outlines machines by this mark
	Mesh->SetRenderCustomDepth(true);
	Mesh->SetCustomDepthStencilValue(2);

	Rider = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Rider"));
	Rider->SetupAttachment(Mesh);
	Rider->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Rider->SetVisibility(false);
	Rider->bComponentUseFixedSkelBounds = true;
	Rider->SetRenderCustomDepth(true);
	Rider->SetCustomDepthStencilValue(2);
	Rider->AddTickPrerequisiteComponent(Mesh);

	Arm = CreateDefaultSubobject<USpringArmComponent>(TEXT("Arm"));
	Arm->SetupAttachment(Body);
	Arm->bUsePawnControlRotation = true;
	Arm->bEnableCameraLag = true;
	Arm->CameraLagSpeed = 9.f;
	Arm->CameraLagMaxDistance = 260.f;
	Arm->bEnableCameraRotationLag = true;
	Arm->CameraRotationLagSpeed = 16.f;
	Arm->ProbeSize = 20.f;

	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(Arm, USpringArmComponent::SocketName);
	Camera->SetFieldOfView(BaseFov);

	Hover = CreateDefaultSubobject<UDHHoverMovementComponent>(TEXT("Hover"));
	Health = CreateDefaultSubobject<UDHHealthComponent>(TEXT("Health"));
	Brain = CreateDefaultSubobject<UDHHoverBrain>(TEXT("Brain"));
}

void ADHHoverVehicle::BeginPlay()
{
	Super::BeginPlay();
	Health->OnDestroyed.AddDynamic(this, &ADHHoverVehicle::Wreck);
	HudHandle = AHUD::OnHUDPostRender.AddUObject(this, &ADHHoverVehicle::OnHud);
	AimPoint = GetActorLocation() + GetActorForwardVector() * 20000.f + FVector(0, 0, 150);
	BaseFov = Camera->FieldOfView;
	OnTakeAnyDamage.AddDynamic(this, &ADHHoverVehicle::Hurt);
	if (USoundBase* S = EngineLoop.IsEmpty() ? nullptr : FDHStock::Sound(*EngineLoop))
	{
		USoundAttenuation* Fall = NewObject<USoundAttenuation>(this);
		Fall->Attenuation.bAttenuate = Fall->Attenuation.bSpatialize = true;
		Fall->Attenuation.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;
		Fall->Attenuation.dBAttenuationAtMax = -46.f;
		Fall->Attenuation.AttenuationShapeExtents = FVector(700.f, 0, 0);
		Fall->Attenuation.FalloffDistance = EngineReach;
		Engine = UGameplayStatics::SpawnSoundAttached(S, Body, NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, false, 0.001f, 1.f, 0.f, Fall, nullptr, false);
		if (USoundBase* High = EngineHigh.IsEmpty() ? nullptr : FDHStock::Sound(*EngineHigh))
		{
			Scream = UGameplayStatics::SpawnSoundAttached(High, Body, NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, false, 0.001f, 1.f, 0.f, Fall, nullptr, false);
		}
	}
	Hover->bBrake = true;
	if (DustEffect)
	{
		for (int32 i = 0; i < Hover->LiftPoints.Num(); ++i)
		{
			UNiagaraComponent* N = UNiagaraFunctionLibrary::SpawnSystemAttached(DustEffect, Body, NAME_None, Hover->LiftPoints[i], FRotator::ZeroRotator, EAttachLocation::KeepRelativeOffset, false);
			if (N)
			{
				N->SetUsingAbsoluteLocation(true);
				N->SetUsingAbsoluteRotation(true);
				Dust.Add(N);
			}
		}
	}
}

void ADHHoverVehicle::Hurt(AActor*, float, const UDamageType*, AController* By, AActor* Causer)
{
	Brain->Felt(By && By->GetPawn() ? By->GetPawn() : Causer);
}

void ADHHoverVehicle::Sing(float DeltaTime)
{
	const float Push = FMath::Abs(Hover->GetThrust()), Speed = FMath::Clamp(FMath::Abs(Hover->GetForwardSpeed()) / FMath::Max(Hover->MaxSpeed, 1.f), 0.f, 1.5f);
	const bool bManned = GetController() || bAIEnabled || Arriving > 0.f;
	// nobody aboard: it idles, and one hears it only beside it
	const float Loud = Arriving > 0.f ? 0.9f : Hover->GetPower() * (bManned ? 0.42f + 0.28f * FMath::Min(Push, 1.5f) + 0.2f * Speed : 0.14f);
	Song = FMath::FInterpTo(Song, Loud, DeltaTime, 3.5f);
	Singing = FMath::FInterpTo(Singing, EnginePitch * (0.35f + 0.65f * FMath::Max(Hover->GetPower(), Arriving > 0.f ? 1.f : 0.f)) * (0.82f + 0.22f * Speed + 0.16f * Push - (bManned ? 0.f : 0.12f)), DeltaTime, 3.f);
	// the work it does, quicker up than down: that is what one hears of a foot on the throttle
	const float Work = bManned && !bWrecked ? FMath::Clamp(0.55f * Push + 0.35f * Speed + (Hover->bBoost ? 0.35f : 0.f) - 0.2f, 0.f, 1.f) : 0.f;
	Strain = FMath::FInterpTo(Strain, Work, DeltaTime, Work > Strain ? 7.f : 2.2f);
	if (Engine)
	{
		Engine->SetVolumeMultiplier(FMath::Max(Song * (Scream ? 1.25f - 0.45f * Strain : 1.f), 0.001f));
		Engine->SetPitchMultiplier(FMath::Clamp(Singing + (Scream ? 0.22f * Strain : 0.f), 0.2f, 2.2f));
	}
	if (Scream)
	{
		Scream->SetVolumeMultiplier(FMath::Max(Song * FMath::SmoothStep(0.12f, 0.95f, Strain) * 1.05f, 0.001f));
		Scream->SetPitchMultiplier(FMath::Clamp(0.72f + 0.42f * Strain + 0.18f * Speed, 0.4f, 1.8f));
	}
	// only the one who drives has the wind in the ears
	const bool bMine = IsPlayerControlled() && !WindLoop.IsEmpty();
	if (bMine && !Wind)
	{
		if (USoundBase* S = FDHStock::Sound(*WindLoop))
		{
			Wind = UGameplayStatics::SpawnSound2D(this, S, 0.001f, 1.f, 0.f, nullptr, false, false);
		}
	}
	if (Wind)
	{
		Wind->SetVolumeMultiplier(FMath::FInterpTo(Wind->VolumeMultiplier, bMine ? 0.001f + 0.6f * FMath::Square(FMath::Min(Speed, 1.2f)) : 0.001f, DeltaTime, bMine ? 3.f : 8.f));
		Wind->SetPitchMultiplier(0.8f + 0.35f * Speed);
	}
	const bool bRush = Hover->bBoost && Hover->Throttle > 0.5f && !bWrecked;
	if (bRush && !bRushed)
	{
		FDHStock::Play(this, *BoostSound, GetActorLocation(), 0.95f, 1.f, 16000.f);
	}
	bRushed = bRush;
}

void ADHHoverVehicle::EndPlay(const EEndPlayReason::Type Reason)
{
	for (UAudioComponent* A : {Engine.Get(), Scream.Get(), Wind.Get()})
	{
		if (A)
		{
			A->Stop();
		}
	}
	AHUD::OnHUDPostRender.Remove(HudHandle);
	Super::EndPlay(Reason);
}

FTransform ADHHoverVehicle::Rest(FName Bone) const
{
	FTransform T = FTransform::Identity;
	if (const USkeletalMesh* M = Mesh->GetSkeletalMeshAsset())
	{
		const FReferenceSkeleton& R = M->GetRefSkeleton();
		for (int32 i = R.FindBoneIndex(Bone); i != INDEX_NONE; i = R.GetParentIndex(i))
		{
			T = T * R.GetRefBonePose()[i];
		}
	}
	return T;
}

void ADHHoverVehicle::FaceAtRest(USceneComponent* Component, FName Bone, const FQuat& Facing) const
{
	Component->SetRelativeRotation(Rest(Bone).GetRotation().Inverse() * Facing);
}

void ADHHoverVehicle::AddJet(FName Bone)
{
	if (JetEffect)
	{
		if (UNiagaraComponent* N = UNiagaraFunctionLibrary::SpawnSystemAttached(JetEffect, Mesh, Bone, FVector::ZeroVector, FRotator::ZeroRotator, EAttachLocation::KeepRelativeOffset, false))
		{
			FaceAtRest(N, Bone, FRotator(0, 180, 0).Quaternion());
			Jets.Add(N);
		}
	}
}

FRotator ADHHoverVehicle::AimFrom(FName Pivot) const
{
	// the pivot's place now, the direction in the mesh's axes
	return Mesh->GetComponentTransform().InverseTransformVectorNoScale(AimPoint - Mesh->GetSocketLocation(Pivot)).Rotation();
}

void ADHHoverVehicle::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Sing(DeltaTime);
	if (Arriving > 0.f)
	{
		Arriving = FMath::Max(Arriving - DeltaTime, 0.f);
		// fast at first, slower and slower, and never into the ground on the way
		const float T = 1.f - Arriving / ArriveTime, Ease = 1.f - FMath::Pow(1.f - T, 2.4f);
		FVector P = FMath::Lerp(ArriveFrom, ArriveAt, Ease);
		P.Z = FMath::Lerp(ArriveFrom.Z, ArriveAt.Z, FMath::Pow(Ease, 0.8f));
		FHitResult H;
		const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHArrive), false, this);
		if (GetWorld()->LineTraceSingleByChannel(H, P + FVector(0, 0, 400), P - FVector(0, 0, 1500), ECC_WorldStatic, Q))
		{
			P.Z = FMath::Max(P.Z, H.ImpactPoint.Z + Hover->RideHeight * 1.05f);
		}
		const float Left = 1.f - Ease;
		SetActorLocationAndRotation(P, FRotator(7.f * FMath::Sin(T * UE_PI) - 3.f * Left, ArriveYaw + 14.f * FMath::Sin(Left * 5.f) * Left, 6.f * FMath::Sin(Left * 5.f) * Left), false, nullptr, ETeleportType::TeleportPhysics);
		for (UNiagaraComponent* J : Jets)
		{
			J->SetVariableFloat(TEXT("Rate"), 110.f);
			J->SetVariableFloat(TEXT("Speed"), 420.f + 1500.f * Left);
			J->SetVariableFloat(TEXT("Size"), JetSize);
		}
		return;
	}
	if (!bAwake)
	{
		// the desert streams in around the player: stay put until there is ground underneath
		FHitResult H;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(DHWake), false, this);
		if (!GetWorld()->LineTraceSingleByChannel(H, GetActorLocation() + FVector(0, 0, 500), GetActorLocation() - FVector(0, 0, 8000), ECC_Visibility, Q))
		{
			return;
		}
		bAwake = true;
		Body->SetSimulatePhysics(true);
		Body->SetMassOverrideInKg(NAME_None, MassKg, true);
		Body->SetCenterOfMass(CentreOfMass);
		if (!Running.IsNearlyZero())
		{
			Body->SetPhysicsLinearVelocity(Running);
		}
	}
	SinceBoarding += DeltaTime;
	APlayerController* Player = Cast<APlayerController>(GetController());
	if (Player && !bWrecked)
	{
		Drive(Player, DeltaTime);
		if (SinceBoarding > 0.4f && FDHKeys::Hit(Player, EDHAct::Use))
		{
			Leave();
		}
	}
	else if (!Player && !bWrecked && bAIEnabled)
	{
		Brain->Think(DeltaTime);
	}
	else if (!Player && !bWrecked && SinceBoarding > 0.4f)
	{
		APlayerController* P = GetWorld()->GetFirstPlayerController();
		if (P && P->GetPawn() && !P->GetPawn()->IsA<ADHHoverVehicle>() && !ADHMech::Claims(P->GetPawn(), GetActorLocation()) && FVector::DistSquared(P->GetPawn()->GetActorLocation(), GetActorLocation()) < FMath::Square(BoardDistance)
			&& FDHKeys::Hit(P, EDHAct::Use) && !UDHStreetsSubsystem::Forbids(this))
		{
			Board(P);
		}
	}
	if (UDHVehicleAnimInstance* A = Cast<UDHVehicleAnimInstance>(Mesh->GetAnimInstance()))
	{
		Animate(A, DeltaTime);
	}
	if (UDHAvocetAnimInstance* R = Rider->IsVisible() ? Cast<UDHAvocetAnimInstance>(Rider->GetAnimInstance()) : nullptr)
	{
		R->Steer = Hover->Steering;
	}
	const float Speed = FMath::Clamp(FMath::Abs(Hover->GetForwardSpeed()) / FMath::Max(Hover->MaxSpeed, 1.f), 0.f, 1.5f);
	for (int32 i = 0; i < Dust.Num() && i < Hover->Lift.Num(); ++i)
	{
		const FDHLiftState& S = Hover->Lift[i];
		const float K = S.bGrounded ? FMath::Clamp(S.Load, 0.f, 2.f) * Hover->GetPower() : 0.f;
		Dust[i]->SetWorldLocation(S.Ground + FVector(0, 0, 15));
		// the sand trails off outwards and is drawn along behind
		const FVector Out = FVector::VectorPlaneProject(S.Ground - Body->GetComponentLocation(), FVector::UpVector).GetSafeNormal() * 170.f;
		Dust[i]->SetVariableVec3(TEXT("WindVelocity"), Body->GetPhysicsLinearVelocity() * 0.16f + Out);
		Dust[i]->SetVariableFloat(TEXT("Rate"), DustRate * K * (0.55f + Speed));
		Dust[i]->SetVariableFloat(TEXT("GritRate"), DustRate * K * (0.5f + 2.f * Speed));
	}
	const float Burn = FMath::Max(Hover->GetThrust(), 0.f) * Hover->GetPower();
	for (UNiagaraComponent* J : Jets)
	{
		J->SetVariableFloat(TEXT("Rate"), (40.f + 70.f * Burn) * Hover->GetPower());
		J->SetVariableFloat(TEXT("Speed"), 420.f + 1500.f * Burn);
		J->SetVariableFloat(TEXT("Size"), JetSize * (0.75f + 0.45f * Burn));
	}
	if (Player)
	{
		const float Want = BaseFov * (1.f + 0.16f * FMath::Clamp(Speed - 0.6f, 0.f, 0.9f)) * FovShare;
		Camera->SetFieldOfView(FMath::FInterpTo(Camera->FieldOfView, Want, DeltaTime, FovShare < 1.f ? 9.f : 2.5f));
	}
}

void ADHHoverVehicle::Arrive(const FVector& At, float Yaw, float Seconds)
{
	ArriveFrom = GetActorLocation();
	ArriveAt = At + FVector(0, 0, Hover->RideHeight * 1.05f);
	ArriveYaw = Yaw;
	Arriving = ArriveTime = FMath::Max(Seconds, 0.1f);
}

void ADHHoverVehicle::Drive(APlayerController* Player, float DeltaTime)
{
	const auto Stick = [Player](const FKey& K) { const float V = Player->GetInputAnalogKeyState(K); return FMath::Abs(V) > 0.18f ? V : 0.f; };
	Hover->Throttle = FMath::Clamp(FDHKeys::Axis(Player, EDHAct::Drive, EDHAct::Reverse) + Stick(EKeys::Gamepad_LeftY), -1.f, 1.f);
	Hover->Steering = FMath::Clamp(FDHKeys::Axis(Player, EDHAct::SteerRight, EDHAct::SteerLeft) + Stick(EKeys::Gamepad_LeftX), -1.f, 1.f);
	Hover->bBrake = FDHKeys::Down(Player, EDHAct::Brake);
	Hover->bBoost = FDHKeys::Down(Player, EDHAct::Rush);

	float Mx = 0.f, My = 0.f;
	Player->GetInputMouseDelta(Mx, My);
	FRotator R = Player->GetControlRotation();
	R.Yaw += (Mx * 1.1f + Stick(EKeys::Gamepad_RightX) * 110.f * DeltaTime) * LookShare;
	R.Pitch = FMath::Clamp(FRotator::NormalizeAxis(R.Pitch) + (My * 1.1f + Stick(EKeys::Gamepad_RightY) * 70.f * DeltaTime) * LookShare, -42.f, LookTop);
	R.Roll = 0.f;
	Player->SetControlRotation(R);

	// what the driver is looking at, ignoring anything between the camera and the machine
	FVector Eye;
	FRotator View;
	Player->GetPlayerViewPoint(Eye, View);
	const FVector Dir = R.Vector();
	const FVector From = Eye + Dir * Arm->TargetArmLength;
	FHitResult H;
	const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHAim), true, this);
	AimPoint = GetWorld()->LineTraceSingleByChannel(H, From, From + Dir * 200000.f, ECC_Visibility, Q) ? FVector(H.ImpactPoint) : From + Dir * 200000.f;
}

void ADHHoverVehicle::Board(APlayerController* Player)
{
	if (!Player || bWrecked || Arriving > 0.f || bAIEnabled || UDHStreetsSubsystem::Forbids(this))
	{
		return;
	}
	Driver = Player->GetPawn();
	Player->Possess(this);
	Player->SetControlRotation(FRotator(-9.f, GetActorRotation().Yaw, 0.f));
	FDHStock::Play(this, *StartSound, GetActorLocation(), 0.8f, 1.f, 7000.f);
	if (Driver)
	{
		Driver->SetActorHiddenInGame(true);
		Driver->SetActorEnableCollision(false);
		Driver->AttachToComponent(Body, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
		SeatRider(Driver);
	}
}

void ADHHoverVehicle::SeatRider(APawn* Who)
{
	const ACharacter* C = Cast<ACharacter>(Who);
	const USkeletalMeshComponent* M = C ? C->GetMesh() : nullptr;
	const bool bSit = M && !SeatBone.IsNone() && M->AnimClass && M->AnimClass->IsChildOf(UDHAvocetAnimInstance::StaticClass());
	Rider->SetVisibility(bSit);
	if (bSit)
	{
		Rider->SetSkeletalMeshAsset(M->GetSkeletalMeshAsset());
		Rider->SetAnimInstanceClass(M->AnimClass);
		Rider->AttachToComponent(Mesh, FAttachmentTransformRules::SnapToTargetNotIncludingScale, SeatBone);
		FaceAtRest(Rider, SeatBone, FQuat::Identity);
		if (UDHAvocetAnimInstance* A = Cast<UDHAvocetAnimInstance>(Rider->GetAnimInstance()))
		{
			A->bSeated = true;
		}
	}
	// she rides in what she wears
	if (UDHWardrobe* W = UDHWardrobe::Get(this))
	{
		bSit ? W->Follow(Rider) : W->Unfollow(Rider);
	}
}

void ADHHoverVehicle::Man(const ACharacter* Model, USkeletalMesh* Who)
{
	const USkeletalMeshComponent* M = Model ? Model->GetMesh() : nullptr;
	if (!M || !Who || SeatBone.IsNone())
	{
		return;
	}
	Rider->SetVisibility(true);
	Rider->SetSkeletalMeshAsset(Who);
	Rider->SetAnimInstanceClass(M->AnimClass);
	Rider->AttachToComponent(Mesh, FAttachmentTransformRules::SnapToTargetNotIncludingScale, SeatBone);
	FaceAtRest(Rider, SeatBone, FQuat::Identity);
	if (UDHAvocetAnimInstance* A = Cast<UDHAvocetAnimInstance>(Rider->GetAnimInstance()))
	{
		A->bSeated = true;
	}
}

void ADHHoverVehicle::Leave()
{
	APlayerController* Player = Cast<APlayerController>(GetController());
	if (!Player || !Driver)
	{
		return;
	}
	Driver->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHLeave), false, this);
	Q.AddIgnoredActor(Driver);
	const float High = Driver->GetSimpleCollisionHalfHeight(), Round = Driver->GetSimpleCollisionRadius(), Reach = BoardDistance * 0.5f + Round;
	const FVector Middle = Body->GetComponentLocation(), Fwd = Body->GetForwardVector().GetSafeNormal2D(), Beside(-Fwd.Y, Fwd.X, 0.);
	FVector Foot = Middle - Beside * Reach;
	// on the left, or wherever there is room to stand
	for (const FVector& D : {FVector(-Beside), Beside, FVector(-Fwd * 1.3), FVector(Fwd * 1.4), FVector(-Beside * 1.5 - Fwd), FVector(Beside * 1.5 - Fwd)})
	{
		const FVector At = Middle + D * Reach;
		FHitResult H;
		if (!GetWorld()->LineTraceSingleByChannel(H, At + FVector(0, 0, 300), At - FVector(0, 0, 3000), ECC_Visibility, Q) || H.ImpactNormal.Z < 0.6f)
		{
			continue;
		}
		Foot = H.ImpactPoint;
		if (!GetWorld()->OverlapBlockingTestByChannel(Foot + FVector(0, 0, High + 12.f), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(Round, High), Q)
			&& !GetWorld()->LineTraceTestByChannel(Middle + FVector(0, 0, 60), Foot + FVector(0, 0, High), ECC_Visibility, Q))
		{
			break;
		}
	}
	Driver->SetActorLocationAndRotation(Foot + FVector(0, 0, High + 5.f), FRotator(0, GetActorRotation().Yaw, 0), false, nullptr, ETeleportType::TeleportPhysics);
	Driver->SetActorHiddenInGame(false);
	Driver->SetActorEnableCollision(true);
	SeatRider(nullptr);
	APawn* Out2 = Driver;
	Driver = nullptr;
	Player->Possess(Out2);
}

void ADHHoverVehicle::PossessedBy(AController* NewController)
{
	Super::PossessedBy(NewController);
	SinceBoarding = 0.f;
	Hover->bBrake = false;
}

void ADHHoverVehicle::UnPossessed()
{
	Super::UnPossessed();
	SinceBoarding = 0.f;
	Hover->Throttle = Hover->Steering = 0.f;
	Hover->bBoost = false;
	Hover->bBrake = true;
}

void ADHHoverVehicle::LifeSpanExpired()
{
	if (bWrecked && ADHMech::IsWatched(this) && GetWorld()->GetTimeSeconds() - WreckedAt < 240.0)
	{
		SetLifeSpan(6.f);
		return;
	}
	Super::LifeSpanExpired();
}

void ADHHoverVehicle::Wreck(AActor* Killer)
{
	bWrecked = true;
	WreckedAt = GetWorld()->GetTimeSeconds();
	SetLifeSpan(50.f);
	if (!Driver)
	{
		Rider->SetVisibility(false);
	}
	Hover->bPowered = false;
	Hover->Throttle = Hover->Steering = 0.f;
	Body->AddImpulse(FVector(0, 0, 320), NAME_None, true);
	Body->AddAngularImpulseInDegrees(FMath::VRand() * 28.f, NAME_None, true);
	if (WreckEffect)
	{
		UNiagaraFunctionLibrary::SpawnSystemAttached(WreckEffect, Body, NAME_None, FVector(0, 0, 60), FRotator::ZeroRotator, EAttachLocation::KeepRelativeOffset, true);
	}
	Leave();
}

void ADHHoverVehicle::Mark(UCanvas* Canvas, FVector2D At, float Size, const FLinearColor& Colour, float Width, bool bCross)
{
	const auto Line = [&](FVector2D A, FVector2D B)
	{
		for (int32 i = 0; i < 2; ++i)
		{
			FCanvasLineItem L(At + A * Size, At + B * Size);
			L.SetColor(i ? Colour : HudInk);
			L.LineThickness = i ? Width : Width + 3.f;
			L.BlendMode = SE_BLEND_Translucent;
			Canvas->DrawItem(L);
		}
	};
	if (bCross)
	{
		Line({-1.f, 0}, {-0.35f, 0});
		Line({0.35f, 0}, {1.f, 0});
		Line({0, 0.35f}, {0, 1.f});
	}
	else
	{
		const int32 N = 28;
		for (int32 i = 0; i < N; ++i)
		{
			const float A = i * UE_TWO_PI / N, B = (i + 1) * UE_TWO_PI / N;
			Line({FMath::Cos(A), FMath::Sin(A)}, {FMath::Cos(B), FMath::Sin(B)});
		}
	}
}

void ADHHoverVehicle::DrawSight(AHUD* Hud, UCanvas* Canvas, float Scale)
{
	const FString T = FString::Printf(TEXT("%d km/h"), FMath::RoundToInt(FMath::Abs(Hover->GetForwardSpeed()) * 0.036f));
	const FVector2D At(48.f * Scale, Canvas->SizeY - 92.f * Scale);
	const float S = 1.7f * Scale;
	FCanvasTextItem Name(At, DisplayName, GEngine->GetMediumFont(), HudCream);
	Name.Scale = FVector2D(S * 0.72f);
	Name.EnableShadow(HudInk);
	Canvas->DrawItem(Name);
	FCanvasTextItem Text(At + FVector2D(0, 22.f * Scale), FText::FromString(T), GEngine->GetMediumFont(), HudCream);
	Text.Scale = FVector2D(S);
	Text.EnableShadow(HudInk);
	Canvas->DrawItem(Text);
	const float W = 190.f * Scale, K = Health->Health / FMath::Max(Health->MaxHealth, 1.f);
	FCanvasTileItem Back(At + FVector2D(0, 58.f * Scale), FVector2D(W, 6.f * Scale), HudInk);
	Back.BlendMode = SE_BLEND_Translucent;
	Canvas->DrawItem(Back);
	FCanvasTileItem Bar(At + FVector2D(0, 58.f * Scale), FVector2D(W * K, 6.f * Scale), K > 0.35f ? HudCream : FLinearColor(0.75f, 0.16f, 0.08f));
	Bar.BlendMode = SE_BLEND_Translucent;
	Canvas->DrawItem(Bar);
}

void ADHHoverVehicle::OnHud(AHUD* Hud, UCanvas* Canvas)
{
	if (!Hud || !Canvas || Hud->GetWorld() != GetWorld() || UDHTitleSubsystem::Covers(GetWorld()) || bWrecked)
	{
		return;
	}
	const float Scale = Canvas->SizeY / 900.f;
	APlayerController* P = Hud->GetOwningPlayerController();
	if (P && P == GetController())
	{
		DrawSight(Hud, Canvas, Scale);
	}
	else if (P && Arriving <= 0.f && !bAIEnabled && P->GetPawn() && !P->GetPawn()->IsA<ADHHoverVehicle>() && !ADHMech::Claims(P->GetPawn(), GetActorLocation()) && FVector::DistSquared(P->GetPawn()->GetActorLocation(), GetActorLocation()) < FMath::Square(BoardDistance) && !UDHStreetsSubsystem::Forbids(this))
	{
		FCanvasTextItem T(FVector2D(Canvas->SizeX * 0.5f, Canvas->SizeY * 0.78f), FText::Format(NSLOCTEXT("DH", "BoardVehicle", "{0}   Board the {1}"), FDHKeys::Label(EDHAct::Use), DisplayName), GEngine->GetMediumFont(), HudCream);
		T.Scale = FVector2D(1.6f * Scale);
		T.bCentreX = true;
		T.EnableShadow(HudInk);
		Canvas->DrawItem(T);
	}
}
