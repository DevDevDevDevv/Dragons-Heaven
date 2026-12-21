#include "DHSpeeder.h"

#include "Camera/CameraComponent.h"
#include "Components/BoxComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "DHCameraShake.h"
#include "DHHealthComponent.h"
#include "DHHoverMovementComponent.h"
#include "DHVehicleAnimInstance.h"
#include "DHWeaponComponent.h"
#include "Engine/Canvas.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"

// front left, front right, rear left, rear right; the numbers follow ArtCollection/Tools/sp_common.py
static const TCHAR* const Skates[4] = {TEXT("FL"), TEXT("FR"), TEXT("RL"), TEXT("RR")};
static const float SkateX[4] = {200.f, 200.f, -130.f, -130.f};
static const float SkateY[4] = {102.f, 102.f, 128.f, 128.f};
static const float SkateSide[4] = {-1.f, 1.f, -1.f, 1.f};
static const float LegLength[4] = {72.f, 72.f, 86.f, 86.f};
static constexpr float BodyZ = 96.f;

static FName SkateBone(const TCHAR* Part, const TCHAR* Which)
{
	return FName(*FString::Printf(TEXT("%s_%s"), Part, Which));
}

ADHSpeeder::ADHSpeeder()
{
	DisplayName = NSLOCTEXT("DH", "Whimbrel", "Whimbrel");
	MassKg = 1450.f;
	CentreOfMass = FVector(-25.f, 0.f, -28.f);
	BoardDistance = 480.f;

	Body->SetBoxExtent(FVector(335.f, 46.f, 34.f));
	Mesh->SetRelativeLocation(FVector(0, 0, -BodyZ));
	for (int32 i = 0; i < 5; ++i)
	{
		Parts[i] = CreateDefaultSubobject<UBoxComponent>(i < 4 ? SkateBone(TEXT("Skate"), Skates[i]) : FName(TEXT("Ring")));
		Parts[i]->SetupAttachment(Body);
		Parts[i]->SetCollisionProfileName(TEXT("Vehicle"));
		Parts[i]->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
		Parts[i]->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
		Parts[i]->SetRelativeLocation(i < 4 ? FVector(SkateX[i], SkateSide[i] * SkateY[i], (i < 2 ? 42.f : 48.f) - BodyZ) : FVector(-280.f, 0.f, 124.f - BodyZ));
		Parts[i]->SetBoxExtent(i < 2 ? FVector(88.f, 14.f, 12.f) : i < 4 ? FVector(112.f, 19.f, 15.f) : FVector(46.f, 80.f, 80.f));
	}

	Arm->SetRelativeLocation(FVector(-40.f, 0, 70.f));
	Arm->TargetArmLength = 780.f;
	Arm->SocketOffset = FVector(0, 0, 70.f);
	Arm->CameraLagSpeed = 11.f;
	Arm->CameraLagMaxDistance = 320.f;
	BaseFov = 84.f;
	Camera->SetFieldOfView(BaseFov);

	for (int32 i = 0; i < 4; ++i)
	{
		Hover->LiftPoints.Add(FVector(SkateX[i], SkateSide[i] * SkateY[i], 45.f - BodyZ));
	}
	Hover->RideHeight = 66.f;
	Hover->Reach = 2.8f;
	Hover->Frequency = 1.35f;
	Hover->Damping = 0.55f;
	Hover->LookAhead = 0.2f;
	Hover->MaxSpeed = 4300.f;
	Hover->MaxReverse = 900.f;
	Hover->Acceleration = 1500.f;
	Hover->BoostFactor = 1.4f;
	Hover->Braking = 1900.f;
	Hover->Coasting = 260.f;
	Hover->SideGrip = 1300.f;
	Hover->TurnRate = 88.f;
	Hover->TurnResponse = 3.2f;
	Hover->TurnAtSpeed = 0.45f;
	Hover->MaxBank = 24.f;
	Hover->PitchWithThrust = 3.5f;
	Hover->LevelFrequency = 1.25f;

	Health->MaxHealth = 420.f;
	Health->Armour = 4.f;
	Health->ExplosionShake = UDHShakeHeavy::StaticClass();
	DustRate = 15.f;
	SeatBone = TEXT("seat");
	JetSize = 13.f;

	Gun = CreateDefaultSubobject<UDHWeaponComponent>(TEXT("Gun"));
	Gun->SetupAttachment(Mesh, TEXT("gun"));
	Gun->Muzzles = {TEXT("muzzle_gun")};
	Gun->Interval = 0.12f;
	Gun->Damage = 34.f;
	Gun->BlastRadius = 40.f;
	Gun->ShellSpeed = 32000.f;
	Gun->ShellGravity = 0.4f;
	Gun->Spread = 0.28f;
	Gun->Kick = 1.5f;
	Gun->RecoilStroke = 3.f;
	Gun->RecoilReturn = 0.1f;
	Gun->TracerWidth = 4.f;
	Gun->FlashLight = 0.14f;
	Gun->FireShake = UDHShakeLight::StaticClass();
}

void ADHSpeeder::BeginPlay()
{
	Super::BeginPlay();
	FaceAtRest(Gun, TEXT("gun"), FQuat::Identity);
	AddJet(TEXT("pipe_L"));
	AddJet(TEXT("pipe_R"));
	if (UDHVehicleAnimInstance* A = Cast<UDHVehicleAnimInstance>(Mesh->GetAnimInstance()))
	{
		for (const TCHAR* K : Skates)
		{
			A->Cylinders.Add({FName(*FString::Printf(TEXT("damp_%s_a"), K)), FName(*FString::Printf(TEXT("damp_%s_b"), K))});
		}
	}
}

void ADHSpeeder::Drive(APlayerController* Player, float DeltaTime)
{
	Super::Drive(Player, DeltaTime);
	Gun->bTrigger = Player->IsInputKeyDown(EKeys::LeftMouseButton) || Player->IsInputKeyDown(EKeys::Gamepad_RightTrigger);
}

void ADHSpeeder::Animate(UDHVehicleAnimInstance* Anim, float DeltaTime)
{
	const float Power = Hover->GetPower();
	if (!GetController())
	{
		Gun->bTrigger = false;
	}
	Steer = FMath::FInterpTo(Steer, Hover->Steering, DeltaTime, 6.f);
	Trim = FMath::FInterpTo(Trim, Hover->bBrake ? -1.f : Hover->GetThrust(), DeltaTime, 4.f);

	// ---- skates: each rides its own patch of sand, stays upright and noses along the slope under it
	const FVector Ahead = GetActorForwardVector();
	for (int32 i = 0; i < 4; ++i)
	{
		const bool bHas = Hover->Lift.IsValidIndex(i) && Hover->Lift[i].bGrounded;
		const float Push = bHas ? Hover->Lift[i].Compression * 0.6f : -SkateTravel;
		SkateLift[i] = FMath::FInterpTo(SkateLift[i], bWrecked ? SkateTravel * 0.5f : FMath::Clamp(Push, -SkateTravel, SkateTravel), DeltaTime, 11.f);
		float Slope = 0.f;
		if (bHas)
		{
			const FVector Along = FVector::VectorPlaneProject(Ahead, Hover->Lift[i].Normal).GetSafeNormal();
			Slope = FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(Along.Z, -1.0, 1.0))) - GetActorRotation().Pitch;
		}
		const float Lean = i < 2 ? 5.f * Trim : -3.f * Trim;
		SkatePitch[i] = FMath::FInterpTo(SkatePitch[i], FMath::Clamp(Slope + Lean, -14.f, 14.f) * Power, DeltaTime, 7.f);
		const FQuat A(FVector::ForwardVector, SkateSide[i] * FMath::Asin(SkateLift[i] / LegLength[i]));
		Anim->SetBoneQuat(SkateBone(TEXT("arm"), Skates[i]), A);
		Anim->SetBoneQuat(SkateBone(TEXT("skate"), Skates[i]), A.Inverse() * FRotator(SkatePitch[i], (i < 2 ? 10.f : -5.f) * Steer, 9.f * Steer).Quaternion());
	}

	// ---- propellers run up and down with the throttle, against each other
	const float Want = bWrecked ? 0.f : Power * FMath::Lerp(0.22f, 1.f, FMath::Clamp(FMath::Abs(Hover->GetThrust()), 0.f, 1.3f));
	Spin = FMath::FInterpTo(Spin, Want, DeltaTime, Want > Spin ? 2.2f : 0.8f);
	Turns = FMath::Fmod(Turns + DeltaTime * Spin * PropellerSpeed * 360.f, 360.f);
	Anim->SetBone(TEXT("prop_a"), FRotator(0, 0, Turns));
	Anim->SetBone(TEXT("prop_b"), FRotator(0, 0, -Turns));
	Anim->SetBone(TEXT("rudder_L"), FRotator(0, -26.f * Steer, 0));
	Anim->SetBone(TEXT("rudder_R"), FRotator(0, -26.f * Steer, 0));
	Anim->SetBone(TEXT("trim"), FRotator(14.f * Trim, 0, 0));
	Anim->SetBone(TEXT("yoke"), FRotator(-4.f * Trim, 0, 16.f * Steer));

	// ---- gun
	if (!bWrecked)
	{
		const FRotator R = AimFrom(TEXT("gun"));
		const bool bAhead = FMath::Abs(R.Yaw) < 50.f;
		Swing.Yaw = FMath::FInterpConstantTo(Swing.Yaw, bAhead ? FMath::Clamp(R.Yaw, -0.25f * GunSwing, GunSwing) : 0.f, DeltaTime, 90.f);
		Swing.Pitch = FMath::FInterpConstantTo(Swing.Pitch, bAhead ? FMath::Clamp(R.Pitch, -7.f, 22.f) : 0.f, DeltaTime, 90.f);
	}
	Anim->SetBone(TEXT("gun"), Swing, FVector(-Gun->GetRecoil(), 0, 0));
}

void ADHSpeeder::DrawSight(AHUD* Hud, UCanvas* Canvas, float Scale)
{
	Super::DrawSight(Hud, Canvas, Scale);
	const FLinearColor Cream(0.95f, 0.86f, 0.68f, 0.95f);
	const FVector Look = Hud->Project(AimPoint);
	if (Look.Z > 0.f)
	{
		Mark(Canvas, FVector2D(Look), 11.f * Scale, Cream, 1.6f, true);
	}
	const FVector To = Hud->Project(Gun->GetMuzzle() + Gun->GetForwardVector() * FMath::Max(FVector::Dist(Gun->GetMuzzle(), AimPoint), 1500.f));
	if (To.Z > 0.f)
	{
		Mark(Canvas, FVector2D(To), 9.f * Scale, Cream, 1.6f, false);
	}
}

void ADHSpeeder::Wreck(AActor* Killer)
{
	Super::Wreck(Killer);
	Gun->bTrigger = false;
	Swing = FRotator(-7.f, 10.f, 0);
}
