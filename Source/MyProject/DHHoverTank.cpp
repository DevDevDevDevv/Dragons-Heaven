#include "DHHoverTank.h"

#include "Components/BoxComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "DHCameraShake.h"
#include "DHHealthComponent.h"
#include "DHHoverBrain.h"
#include "DHHoverMovementComponent.h"
#include "DHKeys.h"
#include "DHVehicleAnimInstance.h"
#include "DHWeaponComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"

// front left, front right, rear left, rear right
static const TCHAR* const Pods[4] = {TEXT("FL"), TEXT("FR"), TEXT("RL"), TEXT("RR")};
static const float PodX[4] = {235.f, 235.f, -275.f, -275.f};
static const float PodSide[4] = {-1.f, 1.f, -1.f, 1.f};
static constexpr float PodY = 245.f, ArmLength = 119.f, RootZ = 165.f;

static FName Bone(const TCHAR* Part, const TCHAR* Which)
{
	return FName(*FString::Printf(TEXT("%s_%s"), Part, Which));
}

ADHHoverTank::ADHHoverTank()
{
	DisplayName = NSLOCTEXT("DH", "Breakwater", "Breakwater");
	MassKg = 46000.f;
	CentreOfMass = FVector(-20.f, 0.f, -45.f);
	BoardDistance = 900.f;

	Body->SetBoxExtent(FVector(470.f, 175.f, 78.f));
	Mesh->SetRelativeLocation(FVector(0, 0, -RootZ));
	for (int32 i = 0; i < 5; ++i)
	{
		Parts[i] = CreateDefaultSubobject<UBoxComponent>(i < 4 ? Bone(TEXT("Pod"), Pods[i]) : FName(TEXT("TurretBlock")));
		Parts[i]->SetupAttachment(Body);
		Parts[i]->SetCollisionProfileName(TEXT("Vehicle"));
		Parts[i]->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
		Parts[i]->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
		Parts[i]->SetRelativeLocation(i < 4 ? FVector(PodX[i], PodSide[i] * PodY, 130.f - RootZ) : FVector(-15.f, 0.f, 300.f - RootZ));
		Parts[i]->SetBoxExtent(i < 4 ? FVector(105.f, 105.f, 72.f) : FVector(210.f, 150.f, 52.f));
	}

	Arm->SetRelativeLocation(FVector(0, 0, 210.f));
	Arm->TargetArmLength = 1650.f;
	Arm->SocketOffset = FVector(0, 0, 130.f);

	for (int32 i = 0; i < 4; ++i)
	{
		Hover->LiftPoints.Add(FVector(PodX[i], PodSide[i] * PodY, 140.f - RootZ));
	}
	Hover->RideHeight = 140.f;
	Hover->Frequency = 0.9f;
	Hover->Damping = 0.62f;
	Hover->MaxSpeed = 2500.f;
	Hover->MaxReverse = 1200.f;
	Hover->Acceleration = 1000.f;
	Hover->Braking = 1500.f;
	Hover->Coasting = 260.f;
	Hover->SideGrip = 820.f;
	Hover->TurnRate = 58.f;
	Hover->TurnResponse = 2.8f;
	Hover->MaxBank = 6.5f;
	Hover->PitchWithThrust = 3.f;
	Hover->LevelFrequency = 0.75f;

	Health->MaxHealth = 2400.f;
	Health->Armour = 11.f;
	Health->ExplosionShake = UDHShakeHeavy::StaticClass();
	EngineLoop = TEXT("SW_DH_LoopLift");
	EngineReach = 11000.f;
	Brain->Tactics.Near = 3500.f;
	Brain->Tactics.Far = 8500.f;

	MainGun = CreateDefaultSubobject<UDHWeaponComponent>(TEXT("MainGun"));
	MainGun->SetupAttachment(Mesh, TEXT("gun"));
	MainGun->Muzzles = {TEXT("muzzle_main")};
	MainGun->RecoilStroke = 46.f;
	MainGun->RecoilReturn = 1.1f;
	MainGun->Interval = 2.3f;
	MainGun->bShell = true;
	MainGun->ShotSound = TEXT("SW_DH_GunShell");
	MainGun->LoadSound = TEXT("SW_DH_Breech");
	MainGun->Damage = 360.f;
	MainGun->BlastRadius = 750.f;
	MainGun->ShellSpeed = 26000.f;
	MainGun->Kick = 135.f;
	MainGun->TracerWidth = 14.f;
	MainGun->FireShake = UDHShakeHeavy::StaticClass();
	MainGun->HitShake = UDHShakeHeavy::StaticClass();

	RoofGun = CreateDefaultSubobject<UDHWeaponComponent>(TEXT("RoofGun"));
	RoofGun->SetupAttachment(Mesh, TEXT("rws_pitch"));
	RoofGun->Muzzles = {TEXT("muzzle_rws")};
	NoseGuns = CreateDefaultSubobject<UDHWeaponComponent>(TEXT("NoseGuns"));
	NoseGuns->SetupAttachment(Mesh, TEXT("hull"));
	NoseGuns->Muzzles = {TEXT("muzzle_snout_L"), TEXT("muzzle_snout_R")};
	for (UDHWeaponComponent* W : {RoofGun.Get(), NoseGuns.Get()})
	{
		W->Interval = 0.085f;
		W->Damage = 42.f;
		W->BlastRadius = 45.f;
		W->ShellSpeed = 30000.f;
		W->ShellGravity = 0.4f;
		W->Spread = 0.35f;
		W->TracerWidth = 5.f;
		W->FlashLight = 0.18f;
		W->ShotSound = TEXT("SW_DH_GunAuto");
		W->SoundEvery = 2;
		W->FireShake = UDHShakeLight::StaticClass();
	}
	NoseGuns->Interval = 0.11f;
	NoseGuns->Spread = 0.55f;
}

void ADHHoverTank::BeginPlay()
{
	Super::BeginPlay();
	const FVector Bore = (Rest(TEXT("muzzle_main")).GetLocation() - Rest(TEXT("barrel")).GetLocation()).GetSafeNormal();
	if (!Bore.IsNearlyZero())
	{
		BoreBack = -Bore;
		BorePitch = Bore.Rotation().Pitch;
		FaceAtRest(MainGun, TEXT("gun"), Bore.ToOrientationQuat());
		FaceAtRest(RoofGun, TEXT("rws_pitch"), FQuat::Identity);
		FaceAtRest(NoseGuns, TEXT("hull"), FQuat::Identity);
	}
	AddJet(TEXT("thrust_L"));
	AddJet(TEXT("thrust_R"));
	if (UDHVehicleAnimInstance* A = Cast<UDHVehicleAnimInstance>(Mesh->GetAnimInstance()))
	{
		TArray<FString> Names = {TEXT("elev_L"), TEXT("elev_R")};
		for (const TCHAR* P : Pods)
		{
			Names.Add(FString::Printf(TEXT("susp_%s_a"), P));
			Names.Add(FString::Printf(TEXT("susp_%s_b"), P));
		}
		for (const FString& N : Names)
		{
			A->Cylinders.Add({FName(*(N + TEXT("_a"))), FName(*(N + TEXT("_b")))});
		}
	}
}

void ADHHoverTank::Drive(APlayerController* Player, float DeltaTime)
{
	Super::Drive(Player, DeltaTime);
	MainGun->bTrigger = FDHKeys::Down(Player, EDHAct::VehicleFire);
	RoofGun->bTrigger = NoseGuns->bTrigger = FDHKeys::Down(Player, EDHAct::VehicleSecond);
}

void ADHHoverTank::Triggers(bool bMain, bool bSecond)
{
	MainGun->bTrigger = bMain;
	RoofGun->bTrigger = NoseGuns->bTrigger = bSecond;
}

void ADHHoverTank::Animate(UDHVehicleAnimInstance* Anim, float DeltaTime)
{
	const float Power = Hover->GetPower();
	if (!GetController() && !bAIEnabled)
	{
		MainGun->bTrigger = RoofGun->bTrigger = NoseGuns->bTrigger = false;
	}
	// ---- pods: ride the ground on their arms, stay level, and lean to push
	Tilt = FMath::FInterpTo(Tilt, Hover->bBrake ? -9.f * FMath::Clamp(Hover->GetForwardSpeed() / 600.f, -1.f, 1.f) : 12.f * Hover->GetThrust(), DeltaTime, 4.f);
	Steer = FMath::FInterpTo(Steer, Hover->Steering, DeltaTime, 4.f);
	for (int32 i = 0; i < 4; ++i)
	{
		const bool bHas = Hover->Lift.IsValidIndex(i);
		const float Push = bHas && Hover->Lift[i].bGrounded ? Hover->Lift[i].Compression * 0.55f : -PodTravel;
		PodLift[i] = FMath::FInterpTo(PodLift[i], bWrecked ? PodTravel * 0.6f : FMath::Clamp(Push, -PodTravel, PodTravel), DeltaTime, 7.f);
		const FQuat A(FVector::ForwardVector, PodSide[i] * FMath::Asin(PodLift[i] / ArmLength));
		const FQuat G = FQuat(FVector::RightVector, FMath::DegreesToRadians((Tilt - PodSide[i] * Steer * 8.f) * Power));
		Anim->SetBoneQuat(Bone(TEXT("arm"), Pods[i]), A);
		Anim->SetBoneQuat(Bone(TEXT("pod"), Pods[i]), A.Inverse() * G);
		const float Load = bHas ? FMath::Clamp(Hover->Lift[i].Load, 0.f, 2.f) : 0.f;
		FanTurn[i] = FMath::Fmod(FanTurn[i] + DeltaTime * Power * (900.f + 700.f * Load) * ((i == 0 || i == 3) ? 1.f : -1.f), 360.f);
		Anim->SetBone(Bone(TEXT("fan"), Pods[i]), FRotator(0, FanTurn[i], 0));
	}
	Anim->SetBone(TEXT("fin_L"), FRotator(0, -24.f * Steer, 0));
	Anim->SetBone(TEXT("fin_R"), FRotator(0, -24.f * Steer, 0));

	// ---- turret and guns
	if (!bWrecked)
	{
		const FRotator Main = AimFrom(TEXT("gun"));
		TurretYaw = FMath::FixedTurn(TurretYaw, Main.Yaw, TurretSpeed * DeltaTime);
		GunPitch = FMath::FInterpConstantTo(GunPitch, FMath::Clamp(Main.Pitch, GunLowest, GunHighest), DeltaTime, GunSpeed);
		const FRotator R = AimFrom(TEXT("rws_pitch"));
		Roof.Yaw = FMath::FixedTurn(Roof.Yaw, R.Yaw, 160.f * DeltaTime);
		Roof.Pitch = FMath::FInterpConstantTo(Roof.Pitch, FMath::Clamp(R.Pitch, -10.f, 50.f), DeltaTime, 90.f);
		const FRotator S = AimFrom(TEXT("snout_L"));
		const bool bAhead = FMath::Abs(S.Yaw) < 40.f;
		Nose.Yaw = FMath::FInterpConstantTo(Nose.Yaw, bAhead ? FMath::Clamp(S.Yaw, -12.f, 12.f) : 0.f, DeltaTime, 60.f);
		Nose.Pitch = FMath::FInterpConstantTo(Nose.Pitch, bAhead ? FMath::Clamp(S.Pitch, -7.f, 8.f) : 0.f, DeltaTime, 60.f);
		if (!bAhead)
		{
			NoseGuns->bTrigger = false;
		}
	}
	Anim->SetBone(TEXT("turret"), FRotator(0, TurretYaw, 0));
	Anim->SetBone(TEXT("gun"), FRotator(GunPitch - BorePitch, 0, 0));
	Anim->SetBone(TEXT("barrel"), FRotator::ZeroRotator, BoreBack * MainGun->GetRecoil());
	Anim->SetBone(TEXT("rws_yaw"), FRotator(0, Roof.Yaw - TurretYaw, 0));
	Anim->SetBone(TEXT("rws_pitch"), FRotator(Roof.Pitch, 0, 0));
	Anim->SetBone(TEXT("snout_L"), Nose);
	Anim->SetBone(TEXT("snout_R"), Nose);
	FaceAtRest(NoseGuns, TEXT("hull"), Nose.Quaternion());
}

void ADHHoverTank::DrawSight(AHUD* Hud, UCanvas* Canvas, float Scale)
{
	Super::DrawSight(Hud, Canvas, Scale);
	// the cross is where the driver looks, the ring where the gun really points
	const FLinearColor Cream(0.95f, 0.86f, 0.68f, 0.95f), Red(0.85f, 0.2f, 0.1f, 0.95f);
	const FVector Look = Hud->Project(AimPoint);
	if (Look.Z > 0.f)
	{
		Mark(Canvas, FVector2D(Look), 13.f * Scale, Cream, 1.6f, true);
	}
	FCanvasTextItem Keys(FVector2D(48.f * Scale, Canvas->SizeY - 118.f * Scale), FText::Format(NSLOCTEXT("DH", "TankKeys", "{0}  cannon    {1}  automatic guns    {2}  boost    {3}  brake    {4}  get out"), FDHKeys::Label(EDHAct::VehicleFire), FDHKeys::Label(EDHAct::VehicleSecond), FDHKeys::Label(EDHAct::Rush), FDHKeys::Label(EDHAct::Brake), FDHKeys::Label(EDHAct::Use)), GEngine->GetSmallFont(), Cream);
	Keys.Scale = FVector2D(1.15f * Scale);
	Keys.EnableShadow(FLinearColor(0.05f, 0.04f, 0.05f, 0.9f));
	Canvas->DrawItem(Keys);
	const FVector From = MainGun->GetMuzzle(), Dir = MainGun->GetForwardVector();
	const float Far = FMath::Max(FVector::Dist(From, AimPoint), 1500.f);
	FHitResult H;
	const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHSight), false, this);
	const FVector To = GetWorld()->LineTraceSingleByChannel(H, From, From + Dir * Far, ECC_Visibility, Q) ? FVector(H.ImpactPoint) : From + Dir * Far;
	const FVector Gun = Hud->Project(To);
	if (Gun.Z > 0.f)
	{
		const float Ready = MainGun->GetReload();
		Mark(Canvas, FVector2D(Gun), (Ready < 1.f ? 22.f - 8.f * Ready : 14.f) * Scale, Ready < 1.f ? Red : Cream, 2.f, false);
	}
}

void ADHHoverTank::Wreck(AActor* Killer)
{
	Super::Wreck(Killer);
	MainGun->bTrigger = RoofGun->bTrigger = NoseGuns->bTrigger = false;
	GunPitch = GunLowest;
	Roof = FRotator(-10.f, Roof.Yaw + 50.f, 0);
}
