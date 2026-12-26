#include "DHSpeeder.h"

#include "Camera/CameraComponent.h"
#include "Components/BoxComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "DHArmsComponent.h"
#include "DHAvocet.h"
#include "DHAvocetAnimInstance.h"
#include "DHCameraShake.h"
#include "DHGunComponent.h"
#include "DHHealthComponent.h"
#include "DHHoverBrain.h"
#include "DHHoverMovementComponent.h"
#include "DHKeys.h"
#include "DHVehicleAnimInstance.h"
#include "DHWeaponComponent.h"
#include "DHWeaponData.h"
#include "DHWheel.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "GameFramework/Character.h"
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
	EngineLoop = TEXT("SW_DH_LoopSkim");
	EngineHigh = TEXT("SW_DH_LoopSkimHigh");
	WindLoop = TEXT("SW_DH_LoopRush");
	StartSound = TEXT("SW_DH_SkimStart");
	BoostSound = TEXT("SW_DH_SkimBurst");
	Brain->Tactics.bRuns = true;
	Brain->Tactics.Far = 6500.f;
	Brain->Tactics.Slack = 4.f;
	Brain->Tactics.Wander = 380.f;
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
	Gun->ShotSound = TEXT("SW_DH_GunAuto");
	Gun->SoundEvery = 2;
	Gun->FireShake = UDHShakeLight::StaticClass();
}

void ADHSpeeder::BeginPlay()
{
	Super::BeginPlay();
	FarLength = Arm->TargetArmLength;
	FarOffset = Arm->SocketOffset;
	FarLag = Arm->CameraLagSpeed;
	FarTurn = Arm->CameraRotationLagSpeed;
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
	HandGun(Player, DeltaTime);
	Gun->bTrigger = !bSighting && FDHKeys::Down(Player, EDHAct::VehicleFire);
}

// ---------------------------------------------------------------------------------------------- the rider's own firearm
void ADHSpeeder::SeatRider(APawn* Who)
{
	Super::SeatRider(Who);
	APawn* Whose = Who ? Who : Driver.Get();
	UDHGunComponent* Hand = Whose ? Whose->FindComponentByClass<UDHGunComponent>() : nullptr;
	const bool bRides = Who && Rider->IsVisible();
	if (Hand)
	{
		Hand->Mount(bRides ? this : nullptr, bRides ? Rider.Get() : nullptr);
		if (bRides)
		{
			// there are shells for it under the seat
			Hand->Refill();
		}
	}
	if (UDHAvocetAnimInstance* A = bRides ? Cast<UDHAvocetAnimInstance>(Rider->GetAnimInstance()) : nullptr)
	{
		A->Hands = Cast<ACharacter>(Who);
	}
	bSighting = false;
	Sighting = 0.f;
	Pointed = FRotator::ZeroRotator;
	FovShare = LookShare = 1.f;
	LookTop = 24.f;
	Arm->TargetArmLength = FarLength;
	Arm->SocketOffset = FarOffset;
	Arm->CameraLagSpeed = FarLag;
	Arm->CameraRotationLagSpeed = FarTurn;
}

void ADHSpeeder::HandGun(APlayerController* Player, float DeltaTime)
{
	UDHGunComponent* Hand = Driver && Rider->IsVisible() ? Driver->FindComponentByClass<UDHGunComponent>() : nullptr;
	UDHArmsComponent* Arms = Hand ? Driver->FindComponentByClass<UDHArmsComponent>() : nullptr;
	if (!Arms)
	{
		bSighting = false;
		Trail(DeltaTime);
		return;
	}
	const auto IsGun = [Arms](int32 Slot) { return Arms->Carried.IsValidIndex(Slot) && Arms->Carried[Slot] && Arms->Carried[Slot]->bGun && !Arms->Carried[Slot]->bTwoHands; };

	// ---- which one: the same numbers as on foot, or the wheel. Only firearms are of use up here
	for (int32 i = 0; i < 5; ++i)
	{
		if (FDHKeys::Hit(Player, static_cast<EDHAct>(static_cast<int32>(EDHAct::Slot1) + i)) && (i == 0 || IsGun(i - 1)))
		{
			Arms->Draw(i - 1);
		}
	}
	if (UDHWheelSubsystem* Wheel = UDHWheelSubsystem::Get(this))
	{
		Wheel->Listen(Player, Cast<ADHAvocet>(Driver), true);
	}
	const bool bWants = FDHKeys::Down(Player, EDHAct::VehicleSecond);
	if (bWants && !IsGun(Arms->GetWanted()))
	{
		const int32 Count = Arms->Carried.Num();
		for (int32 k = 1; k <= Count; ++k)
		{
			const int32 Slot = (FMath::Max(Arms->GetWanted(), 0) + k) % Count;
			if (IsGun(Slot))
			{
				Arms->Draw(Slot);
				break;
			}
		}
	}

	// ---- where it points: the view has moved on with the machine since it was last drawn
	bSighting = bWants && IsGun(Arms->GetWanted());
	Hand->SetAim(bSighting);
	FVector Eye;
	FRotator Seen;
	Player->GetPlayerViewPoint(Eye, Seen);
	Hand->SetView(Eye + GetVelocity() * DeltaTime, Player->GetControlRotation().Vector(), nullptr);
	const FVector To = Hand->GetMark() - Rider->GetSocketLocation(TEXT("upperarm_r"));
	const FRotator Want = Rider->GetComponentTransform().InverseTransformVectorNoScale(To).Rotation();
	const bool bCan = Want.Yaw > RideReach.X && Want.Yaw < RideReach.Y;
	// an arm that cannot follow waits at the end nearer to the mark
	const float Yaw = bCan ? Want.Yaw : FMath::Abs(FRotator::NormalizeAxis(Want.Yaw - RideReach.X)) < FMath::Abs(FRotator::NormalizeAxis(Want.Yaw - RideReach.Y)) ? RideReach.X : RideReach.Y;
	const float Pitch = FMath::Clamp(Want.Pitch, -50.f, 65.f);
	if (Hand->GetRaise() < 0.05f)
	{
		Pointed = FRotator(Pitch, Yaw, 0.f);
	}
	// turned the long way round, in front of the chest: never through the back
	Pointed.Yaw = FMath::FInterpConstantTo(Pointed.Yaw, Yaw, DeltaTime, RideTurn);
	Pointed.Pitch = FMath::FInterpConstantTo(Pointed.Pitch, Pitch, DeltaTime, RideTurn);
	Hand->SetReach(bCan, FMath::Abs(Pointed.Yaw - Yaw) < 7.f && FMath::Abs(Pointed.Pitch - Pitch) < 7.f);
	if (UDHAvocetAnimInstance* A = Cast<UDHAvocetAnimInstance>(Rider->GetAnimInstance()))
	{
		A->RideAim = Pointed;
	}
	Hand->SetFinger(bSighting && FDHKeys::Down(Player, EDHAct::VehicleFire));
	if (bSighting && FDHKeys::Down(Player, EDHAct::VehicleFire))
	{
		Hand->Trigger();
	}
	if (FDHKeys::Hit(Player, EDHAct::Reload))
	{
		Hand->Reload();
	}

	Trail(DeltaTime);
}

void ADHSpeeder::Trail(float DeltaTime)
{
	// ---- the view comes in over the shoulder, and stops trailing behind the machine
	Sighting = FMath::FInterpConstantTo(Sighting, bSighting ? 1.f : 0.f, DeltaTime, bSighting ? 4.5f : 3.f);
	const float K = FMath::SmoothStep(0.f, 1.f, Sighting);
	// at speed it runs ahead of the view and the view sinks towards the sand
	Arm->TargetArmLength = FMath::Lerp(FarLength * (1.f + SpeedLook.Behind * FMath::Min(Hover->GetSpeedShare(), 1.4f)) + Ride.Back.X, RideArmLength, K);
	Arm->SocketOffset = FMath::Lerp(FarOffset - FVector(0., 0., Ride.Low.X), RideOffset, K);
	Arm->CameraLagSpeed = FMath::Lerp(FarLag, 60.f, K);
	Arm->CameraRotationLagSpeed = FMath::Lerp(FarTurn, 60.f, K);
	FovShare = FMath::Lerp(1.f, RideView, K);
	LookShare = FMath::Lerp(1.f, RideLook, K);
	LookTop = FMath::Lerp(24.f, 52.f, K);
}

void ADHSpeeder::Animate(UDHVehicleAnimInstance* Anim, float DeltaTime)
{
	const float Power = Hover->GetPower();
	if (!GetController() && !bAIEnabled)
	{
		Gun->bTrigger = false;
	}
	// as quick as the rider's hands (UDHAvocetAnimInstance), which lie on the bar
	Steer = FMath::FInterpTo(Steer, Hover->Steering, DeltaTime, 10.f);
	Trim = FMath::FInterpTo(Trim, Hover->bBrake ? 0.f : Hover->GetThrust(), DeltaTime, 6.f);
	const float Share = FMath::Min(Hover->GetSpeedShare(), 1.4f);
	Haul = FMath::FInterpTo(Haul, FMath::Clamp(Hover->GetPush() / 1900.f, -1.3f, 1.3f) * Power, DeltaTime, 9.f);
	// the brakes are flaps in the wind: standing still there is nothing for them to catch
	Bite = FMath::FInterpTo(Bite, Hover->bBrake && !bWrecked ? FMath::Min(Share * 2.f, 1.f) * Power : 0.f, DeltaTime, Hover->bBrake ? 10.f : 5.f);
	Round = FMath::FInterpTo(Round, Hover->GetTurn() * (0.35f + 0.65f * FMath::Min(Share, 1.f)), DeltaTime, 8.f);

	// ---- skates: each rides its own patch of sand, stays upright and noses along the slope under it
	const FVector Ahead = GetActorForwardVector();
	for (int32 i = 0; i < 4; ++i)
	{
		const bool bHas = Hover->Lift.IsValidIndex(i) && Hover->Lift[i].bGrounded;
		// in a bend the outer ones reach out and down, the inner ones are drawn in
		const float Push = bHas ? Hover->Lift[i].Compression * 0.6f + 6.f * SkateSide[i] * Round : -SkateTravel;
		SkateLift[i] = FMath::FInterpTo(SkateLift[i], bWrecked ? SkateTravel * 0.5f : FMath::Clamp(Push, -SkateTravel, SkateTravel), DeltaTime, 11.f);
		float Slope = 0.f;
		if (bHas)
		{
			const FVector Along = FVector::VectorPlaneProject(Ahead, Hover->Lift[i].Normal).GetSafeNormal();
			Slope = FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(Along.Z, -1.0, 1.0))) - GetActorRotation().Pitch;
		}
		// pushed, the front ones nose up and the rear ones dig in; braking, all four set themselves against the wind
		const float Lean = i < 2 ? 3.f * Trim + 5.f * FMath::Max(Haul, 0.f) + 13.f * Bite : -2.f * Trim - 4.f * FMath::Max(Haul, 0.f) + 9.f * Bite;
		SkatePitch[i] = FMath::FInterpTo(SkatePitch[i], FMath::Clamp(Slope + Lean, -16.f, 24.f) * Power, DeltaTime, 9.f);
		const FQuat A(FVector::ForwardVector, SkateSide[i] * FMath::Asin(SkateLift[i] / LegLength[i]));
		Anim->SetBoneQuat(SkateBone(TEXT("arm"), Skates[i]), A);
		Anim->SetBoneQuat(SkateBone(TEXT("skate"), Skates[i]), A.Inverse() * FRotator(SkatePitch[i], (i < 2 ? 13.f : -7.f) * Steer, 5.f * Steer + 9.f * Round).Quaternion());
	}

	// ---- propellers run up and down with the throttle, against each other
	const float Want = bWrecked ? 0.f : Power * FMath::Lerp(0.22f, 1.f, FMath::Clamp(FMath::Abs(Hover->GetThrust()), 0.f, 1.3f));
	Spin = FMath::FInterpTo(Spin, Want, DeltaTime, Want > Spin ? 2.2f : 0.8f);
	Turns = FMath::Fmod(Turns + DeltaTime * Spin * PropellerSpeed * 360.f, 360.f);
	Anim->SetBone(TEXT("prop_a"), FRotator(0, 0, Turns));
	Anim->SetBone(TEXT("prop_b"), FRotator(0, 0, -Turns));
	// the rudders turn against a slide as well, and open to both sides to brake
	const float Rudder = FMath::Clamp(-24.f * Steer - 16.f * Hover->GetSlip() * FMath::Min(Share, 1.f), -30.f, 30.f);
	Anim->SetBone(TEXT("rudder_L"), FRotator(0, Rudder + 20.f * Bite, 0));
	Anim->SetBone(TEXT("rudder_R"), FRotator(0, Rudder - 20.f * Bite, 0));
	Anim->SetBone(TEXT("trim"), FRotator(12.f * Trim - 26.f * Bite, 0, 0));
	Anim->SetBone(TEXT("yoke"), FRotator(-3.f * Trim, 0, 16.f * Steer));
	if (UDHAvocetAnimInstance* R = Rider->IsVisible() ? Cast<UDHAvocetAnimInstance>(Rider->GetAnimInstance()) : nullptr)
	{
		// she lies down behind the screen at speed, is pressed back by the start, holds herself off the bar in braking, and goes with the bend, on top of what her clips do with the wheel
		R->Bent = FVector2D(FMath::Clamp(6.f * FMath::Square(FMath::Min(Share, 1.2f)) - (Haul > 0.f ? 7.f : 9.f) * Haul, -6.f, 15.f), 5.f * Round);
	}

	// ---- gun
	if (!bWrecked)
	{
		const FRotator R = AimFrom(TEXT("gun"));
		const bool bAhead = FMath::Abs(R.Yaw) < 50.f;
		Swing.Yaw = FMath::FInterpConstantTo(Swing.Yaw, bAhead ? FMath::Clamp(R.Yaw, (bAIEnabled ? -1.f : -0.25f) * GunSwing, GunSwing) : 0.f, DeltaTime, 90.f);
		Swing.Pitch = FMath::FInterpConstantTo(Swing.Pitch, bAhead ? FMath::Clamp(R.Pitch, -7.f, 22.f) : 0.f, DeltaTime, 90.f);
	}
	Anim->SetBone(TEXT("gun"), Swing, FVector(-Gun->GetRecoil(), 0, 0));
}

void ADHSpeeder::DrawSight(AHUD* Hud, UCanvas* Canvas, float Scale)
{
	Super::DrawSight(Hud, Canvas, Scale);
	const FLinearColor Cream(0.95f, 0.86f, 0.68f, 0.95f);
	if (Rider->IsVisible())
	{
		FCanvasTextItem Keys(FVector2D(48.f * Scale, Canvas->SizeY - 118.f * Scale), FText::Format(NSLOCTEXT("DH", "SpeederKeys", "{0}  nose gun    {1}, held  aim your own gun    {2}  get off"), FDHKeys::Label(EDHAct::VehicleFire), FDHKeys::Label(EDHAct::VehicleSecond), FDHKeys::Label(EDHAct::Use)), GEngine->GetSmallFont(), Cream);
		Keys.Scale = FVector2D(1.15f * Scale);
		Keys.EnableShadow(FLinearColor(0.05f, 0.04f, 0.05f, 0.9f));
		Canvas->DrawItem(Keys);
	}
	if (bSighting)
	{
		// the hand gun draws its own mark
		return;
	}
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

void ADHSpeeder::Triggers(bool bMain, bool bSecond)
{
	Gun->bTrigger = bMain;
}

void ADHSpeeder::Wreck(AActor* Killer)
{
	Super::Wreck(Killer);
	Gun->bTrigger = false;
	Swing = FRotator(-7.f, 10.f, 0);
}
