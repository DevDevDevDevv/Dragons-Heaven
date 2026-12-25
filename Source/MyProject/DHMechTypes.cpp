#include "DHMechTypes.h"

#include "DHHealthComponent.h"
#include "DHMechBrain.h"
#include "DHMechDuel.h"
#include "DHMechFists.h"
#include "DHMechWeapon.h"
#include "DHVehicleAnimInstance.h"
#include "GameFramework/CharacterMovementComponent.h"

#define LOCTEXT_NAMESPACE "DHMech"

/** A movement written down as a few values on a clock from 0 to 1, eased from one to the next. */
static float DHKeys(float T, std::initializer_list<FVector2f> Keys)
{
	const FVector2f* Last = Keys.begin();
	for (const FVector2f& K : Keys)
	{
		if (T <= K.X)
		{
			const float A = K.X > Last->X ? (T - Last->X) / (K.X - Last->X) : 1.f;
			return FMath::Lerp(Last->Y, K.Y, A * A * (3.f - 2.f * A));
		}
		Last = &K;
	}
	return Last->Y;
}

// ---------------------------------------------------------------------------------------------- Carillon
ADHCarillon::ADHCarillon()
{
	DisplayName = LOCTEXT("Carillon", "Carillon");
	Shape(240.f, 370.f);
	Health->MaxHealth = 5200.f;
	Health->Armour = 8.f;
	MarchSpeed = 780.f;
	MarchAccel = 1000.f;
	Brake = 1500.f;
	BoostSpeed = 2500.f;
	BoostAccel = 3000.f;
	BoostKick = 420.f;
	BoostCost = 7.5f;
	DodgeSpeed = 3500.f;
	DodgeTime = 0.24f;
	DodgeRest = 0.9f;
	DodgeCost = 13.f;
	JumpSpeed = 1500.f;
	JumpWind = 0.26f;
	ClimbSpeed = 700.f;
	HoverThrust = 2300.f;
	HoverCost = 13.f;
	HoverCeiling = 1700.f;
	AirGrip = 0.22f;
	TurnRate = 85.f;
	TurnAccel = 340.f;
	AimRate = 165.f;
	TwistLimit = 70.f;
	Heft = 1.55f;
	Footing = 2.4f;
	Cooling = 10.f;
	GetCharacterMovement()->GravityScale = 2.3f;
	ArmLength = 1500.f;
	ArmOffset = FVector(0, 640.f, 360.f);

	Gait->BodyBone = TEXT("pelvis");
	Leg(TEXT("thigh_L"), TEXT("shin_L"), TEXT("foot_L"), 0.f);
	Leg(TEXT("thigh_R"), TEXT("shin_R"), TEXT("foot_R"), 0.5f);
	Gait->Stride = 230.f;
	Gait->RunStride = 330.f;
	Gait->WalkDuty = 0.66f;
	Gait->RunDuty = 0.56f;
	Gait->FullPace = 800.f;
	Gait->StepHeight = 78.f;
	Gait->Bob = 11.f;
	Gait->Sway = 0.30f;
	Gait->Tuck = 60.f;
	Gait->Lunge = 90.f;
	Gait->MaxSink = 90.f;

	Jet(TEXT("jet_1"), FVector(0, 0, -1), 130.f);
	Jet(TEXT("jet_2"), FVector(0, 0, -1), 130.f);
	Jet(TEXT("jet_3"), FVector(-0.10f, -0.06f, 0.99f), 60.f, true);
	Jet(TEXT("jet_4"), FVector(-0.18f, -0.37f, 0.91f), 50.f, true);

	Gun = Arms<UDHMechCannon>(TEXT("Gun"), EDHMechWeaponSlot::Main);
	Gun->Title = LOCTEXT("CarillonGun", "Heavy cannon");
	Gun->Muzzles = {TEXT("muzzle")};
	Gun->Facing = FVector(1, 0, 0.09f);
	Gun->Tier = EDHBlastTier::Shell;
	Gun->Direct = 320.f;
	Gun->Interval = 1.6f;
	Gun->ShellSpeed = 30000.f;
	Gun->ShellGravity = 0.8f;
	Gun->HeatPerShot = 15.f;
	Gun->Kick = 170.f;
	Gun->Heavy = 0.45f;
	Gun->Stroke = 85.f;
	Gun->StrokeTime = 0.9f;
	Gun->ShellScale = 1.2f;

	Siege = Arms<UDHMechCannon>(TEXT("Siege"), EDHMechWeaponSlot::Second);
	Siege->Title = LOCTEXT("CarillonSiege", "Siege shell");
	Siege->Muzzles = {TEXT("muzzle")};
	Siege->Facing = FVector(1, 0, 0.09f);
	Siege->Tier = EDHBlastTier::Siege;
	Siege->Direct = 900.f;
	Siege->Interval = 0.6f;
	Siege->ReloadTime = 6.f;
	Siege->WindUp = 0.55f;
	Siege->bPlants = true;
	Siege->ShellSpeed = 24000.f;
	Siege->ShellGravity = 1.f;
	Siege->HeatPerShot = 34.f;
	Siege->Kick = 620.f;
	Siege->Heavy = 1.3f;
	Siege->Stroke = 165.f;
	Siege->StrokeTime = 1.7f;
	Siege->ShellScale = 2.1f;
	Siege->NearRange = 3800.f;
	Siege->FarRange = 26000.f;

	Rockets = Arms<UDHMechMissiles>(TEXT("Rockets"), EDHMechWeaponSlot::Missiles);
	Rockets->Title = LOCTEXT("CarillonRockets", "Rocket rack");
	Rockets->Muzzles = {TEXT("rkt_1"), TEXT("rkt_5"), TEXT("rkt_2"), TEXT("rkt_6"), TEXT("rkt_3"), TEXT("rkt_7"), TEXT("rkt_4"), TEXT("rkt_8")};
	Rockets->Facing = FVector(0.88f, 0.46f, 0.12f);
	Rockets->Salvo = 8;
	Rockets->Gap = 0.12f;
	Rockets->ReloadTime = 9.f;
	Rockets->TopSpeed = 9000.f;
	Rockets->Turn = 80.f;

	UDHMechFists* ClawHand = Arms<UDHMechFists>(TEXT("Claw"), EDHMechWeaponSlot::Melee);
	ClawHand->Book = TEXT("Carillon");
	Claw = ClawHand;
	Claw->Title = LOCTEXT("CarillonClaw", "Claw");
	Claw->Damage = 620.f;
	Claw->Reach = 620.f;
	Claw->HeatPerShot = 3.f;
	Claw->SwingTime = 1.35f;
	Claw->HitFrom = 0.40f;
	Claw->HitTo = 0.56f;
	Claw->Interval = 0.5f;
	Claw->LungeSpeed = 1700.f;
	Claw->LungeTime = 0.4f;
	Claw->Push = 2100.f;
	Claw->FarRange = 480.f;

	DragonBone = TEXT("chest");
	DragonAt = FVector(-30, -210, 690);
	DragonScale = 0.9f;

	FDHMechTactics& T = Brain->Tactics;
	T.Near = 7000.f;
	T.Far = 17000.f;
	T.Circle = 0.35f;
	T.Boost = 0.18f;
	T.Dodge = 0.22f;
	T.Leap = 0.04f;
	T.Retreat = 0.18f;
	T.Patience = 2.f;
	T.Wander = 230.f;
}

void ADHCarillon::Pose(UDHVehicleAnimInstance* A, float DeltaTime)
{
	A->SetBone(TEXT("chest"), FRotator(0, Twist, 0));
	Track(A, TEXT("head"), FVector::ForwardVector, 22.f, -22.f, 34.f, 160.f, DeltaTime);
	Track(A, TEXT("gun_pitch"), Gun->Facing, 32.f, -13.f, 9.f, AimRate * 0.6f, DeltaTime);
	const float Travel = FMath::Max(Gun->GetStroke(), Siege->GetStroke());
	A->SetBone(TEXT("gun_recoil"), FRotator::ZeroRotator, -FVector(1, 0, 0.09f).GetSafeNormal() * Travel);
	// the drum brings the next shell round once the barrel is home
	const int32 Shots = Gun->GetCount() + Siege->GetCount();
	const bool bHome = FMath::Min(Gun->SinceShot(), Siege->SinceShot()) > 0.45f;
	Drum = FMath::FInterpConstantTo(Drum, (Shots - (bHome ? 0 : 1)) * 60.f, DeltaTime, 150.f);
	A->SetBone(TEXT("drum"), FRotator(0, 0, FMath::Max(Drum, 0.f)));

	const float Dig = FMath::Max(Siege->GetWind(), Siege->SinceShot() < 0.7f ? 1.f : 0.f);
	Spades = FMath::FInterpTo(Spades, Dig, DeltaTime, 11.f);
	A->SetBone(TEXT("spade_L"), FRotator(24.f * Spades, 0, 0));
	A->SetBone(TEXT("spade_R"), FRotator(24.f * Spades, 0, 0));

	// the right hand never leaves the gun
	const FVector Grip = A->RestOf(TEXT("grip_R")).GetLocation();
	Reach(A, TEXT("upperarm_R"), TEXT("forearm_R"), Grip, A->DeltaOf(TEXT("grip_R")).TransformPosition(Grip));

	const float S = Claw->Swing();
	FRotator Upper(2.f * FMath::Sin(Clock * 1.1f) - FMath::Clamp(Nod.X, -8.f, 8.f), 0, 0), Fore(3.f * FMath::Sin(Clock * 1.1f + 0.8f), 0, 0), Hand = FRotator::ZeroRotator;
	if (S >= 0.f)
	{
		Upper.Pitch += DHKeys(S, {{0, 0}, {0.32f, -48}, {0.50f, 74}, {0.68f, 62}, {1, 0}});
		Upper.Yaw += DHKeys(S, {{0, 0}, {0.32f, -38}, {0.52f, 42}, {0.70f, 48}, {1, 0}});
		Fore.Pitch += DHKeys(S, {{0, 0}, {0.32f, 52}, {0.50f, 12}, {0.72f, 30}, {1, 0}});
		Hand.Pitch += DHKeys(S, {{0, 0}, {0.35f, 40}, {0.52f, -10}, {0.75f, 10}, {1, 0}});
	}
	else if (Siege->IsLoading() && Siege->SinceShot() > 0.9f)
	{
		// reaches up for the next great shell while the drum opens
		const float L = Siege->Ready();
		Upper.Pitch += DHKeys(L, {{0.1f, 0}, {0.35f, -30}, {0.7f, -30}, {0.95f, 0}});
		Upper.Yaw += DHKeys(L, {{0.1f, 0}, {0.35f, 24}, {0.7f, 24}, {0.95f, 0}});
		Fore.Pitch += DHKeys(L, {{0.1f, 0}, {0.35f, 60}, {0.55f, 85}, {0.7f, 55}, {0.95f, 0}});
	}
	A->SetBone(TEXT("upperarm_L"), Upper);
	A->SetBone(TEXT("forearm_L"), Fore);
	A->SetBone(TEXT("hand_L"), Hand);
}

// ---------------------------------------------------------------------------------------------- Courser
ADHCourser::ADHCourser()
{
	DisplayName = LOCTEXT("Courser", "Courser");
	Shape(200.f, 380.f);
	Health->MaxHealth = 3000.f;
	Health->Armour = 4.f;
	MarchSpeed = 1300.f;
	MarchAccel = 3000.f;
	Brake = 3400.f;
	BoostSpeed = 4700.f;
	BoostAccel = 9500.f;
	BoostKick = 1300.f;
	BoostCost = 4.5f;
	DodgeSpeed = 7200.f;
	DodgeTime = 0.22f;
	DodgeRest = 0.28f;
	DodgeCost = 6.f;
	JumpSpeed = 2500.f;
	JumpWind = 0.10f;
	ClimbSpeed = 2300.f;
	HoverThrust = 6500.f;
	HoverCost = 7.f;
	HoverCeiling = 4400.f;
	AirGrip = 0.75f;
	EnergyRegen = 42.f;
	TurnRate = 210.f;
	TurnAccel = 1300.f;
	AimRate = 330.f;
	TwistLimit = 65.f;
	Heft = 0.75f;
	Footing = 0.85f;
	Cooling = 14.f;
	ArmLength = 1350.f;
	ArmOffset = FVector(0, 540.f, 300.f);
	FieldOfView = 82.f;

	Gait->BodyBone = TEXT("pelvis");
	Leg(TEXT("thigh_L"), TEXT("shin_L"), TEXT("foot_L"), 0.f, TEXT("meta_L"));
	Leg(TEXT("thigh_R"), TEXT("shin_R"), TEXT("foot_R"), 0.5f, TEXT("meta_R"));
	Gait->Stride = 330.f;
	Gait->RunStride = 560.f;
	Gait->WalkDuty = 0.60f;
	Gait->RunDuty = 0.42f;
	Gait->FullPace = 1300.f;
	Gait->StepHeight = 125.f;
	Gait->Bob = 15.f;
	Gait->Sway = 0.16f;
	Gait->Tuck = 150.f;
	Gait->Lunge = 190.f;
	Gait->MaxSink = 150.f;

	Jet(TEXT("jet_1"), FVector(-0.99f, 0.05f, -0.16f), 130.f, true);
	Jet(TEXT("jet_2"), FVector(-0.99f, -0.05f, -0.10f), 130.f, true);
	Jet(TEXT("jet_3"), FVector(-0.99f, -0.05f, -0.10f), 85.f);
	Jet(TEXT("jet_4"), FVector(-0.79f, -0.05f, -0.61f), 75.f);
	Jet(TEXT("jet_5"), FVector(-0.79f, 0.05f, -0.61f), 75.f);

	Gun = Arms<UDHMechCannon>(TEXT("Gun"), EDHMechWeaponSlot::Main);
	Gun->Title = LOCTEXT("CourserGun", "Assault cannon");
	Gun->Muzzles = {TEXT("muzzle")};
	Gun->Facing = FVector(1, 0, -0.01f);
	Gun->Tier = EDHBlastTier::Burst;
	Gun->bStream = true;
	Gun->Direct = 40.f;
	Gun->Interval = 0.135f;
	Gun->Magazine = 60;
	Gun->ReloadTime = 2.4f;
	Gun->ShellSpeed = 42000.f;
	Gun->ShellGravity = 0.5f;
	Gun->Spread = 0.45f;
	Gun->HeatPerShot = 1.9f;
	Gun->Kick = 9.f;
	Gun->Heavy = 0.05f;
	Gun->Stroke = 24.f;
	Gun->StrokeTime = 0.07f;
	Gun->FarRange = 11000.f;

	Breaker = Arms<UDHMechCannon>(TEXT("Breaker"), EDHMechWeaponSlot::Second);
	Breaker->Title = LOCTEXT("CourserBreaker", "Breaker round");
	Breaker->Muzzles = {TEXT("muzzle")};
	Breaker->Facing = FVector(1, 0, -0.01f);
	Breaker->Tier = EDHBlastTier::Shell;
	Breaker->Direct = 230.f;
	Breaker->Interval = 2.3f;
	Breaker->ShellSpeed = 34000.f;
	Breaker->ShellGravity = 0.6f;
	Breaker->HeatPerShot = 17.f;
	Breaker->Kick = 330.f;
	Breaker->Heavy = 0.5f;
	Breaker->Stroke = 70.f;
	Breaker->StrokeTime = 0.6f;
	Breaker->FarRange = 13000.f;

	Rockets = Arms<UDHMechMissiles>(TEXT("Rockets"), EDHMechWeaponSlot::Missiles);
	Rockets->Title = LOCTEXT("CourserRockets", "Seeker missiles");
	Rockets->Muzzles = {TEXT("rkt_1"), TEXT("rkt_4"), TEXT("rkt_2"), TEXT("rkt_5"), TEXT("rkt_3"), TEXT("rkt_6")};
	Rockets->Facing = FVector(0.99f, -0.03f, 0.10f);
	Rockets->Salvo = 6;
	Rockets->Gap = 0.075f;
	Rockets->ReloadTime = 6.f;
	Rockets->TopSpeed = 13000.f;
	Rockets->Thrust = 13000.f;
	Rockets->Turn = 130.f;
	Rockets->MissileScale = 0.8f;
	Rockets->Direct = 70.f;

	UDHMechFists* SlashHand = Arms<UDHMechFists>(TEXT("Slash"), EDHMechWeaponSlot::Melee);
	SlashHand->Book = TEXT("Courser");
	Slash = SlashHand;
	Slash->Title = LOCTEXT("CourserSlash", "Dash and slash");
	Slash->Damage = 480.f;
	Slash->Reach = 560.f;
	Slash->HeatPerShot = 2.f;
	Slash->SwingTime = 0.72f;
	Slash->HitFrom = 0.38f;
	Slash->HitTo = 0.62f;
	Slash->Interval = 0.25f;
	Slash->LungeSpeed = 6200.f;
	Slash->LungeTime = 0.34f;
	Slash->Push = 1200.f;
	Slash->FarRange = 1700.f;

	DragonBone = TEXT("chest");
	DragonAt = FVector(-70, -20, 760);
	DragonScale = 0.85f;

	FDHMechTactics& T = Brain->Tactics;
	T.Near = 2600.f;
	T.Far = 6500.f;
	T.Circle = 1.f;
	T.Boost = 0.65f;
	T.Dodge = 0.85f;
	T.Leap = 0.32f;
	T.Retreat = 0.28f;
	T.Patience = 0.8f;
	T.Wander = 240.f;
}

void ADHCourser::Pose(UDHVehicleAnimInstance* A, float DeltaTime)
{
	const FVector V = GetMesh()->GetComponentTransform().InverseTransformVectorNoScale(GetVelocity());
	A->SetBone(TEXT("chest"), FRotator(-Nod.X * 0.25f, Twist, 0));
	Track(A, TEXT("neck"), FVector::ForwardVector, 14.f, -20.f, 20.f, 260.f, DeltaTime);
	Track(A, TEXT("head"), FVector::ForwardVector, 16.f, -22.f, 24.f, 360.f, DeltaTime);

	// the pods swing down to hold it up, and level out to throw it forward
	const float Up = bHovering ? 72.f : GetCharacterMovement()->IsFalling() ? 34.f : bBoosting ? 6.f + FMath::Clamp(-V.X * 0.004f, -8.f, 22.f) : 0.f;
	Pods = FMath::FInterpTo(Pods, Up, DeltaTime, 9.f);
	const float Side = FMath::Clamp(V.Y * 0.004f, -16.f, 16.f) * FMath::Min(Burn, 1.f);
	A->SetBone(TEXT("pod_R"), FRotator(Pods, -Side, 0));
	A->SetBone(TEXT("pod_L"), FRotator(Pods, -Side, 0));
	Tail.Step(FMath::Clamp(-V.Z * 0.010f - V.X * 0.0022f, -24.f, 24.f), 46.f, 6.f, DeltaTime);
	Wag.Step(FMath::Clamp(-V.Y * 0.005f, -20.f, 20.f), 40.f, 6.f, DeltaTime);
	A->SetBone(TEXT("tail"), FRotator(Tail.X, Wag.X, 0));
	A->SetBone(TEXT("sail"), FRotator(FMath::Clamp(V.X * 0.0028f, -6.f, 14.f) + 1.4f * FMath::Sin(Clock * 3.1f), 0, Wag.X * 0.3f));

	// the gun arm lifts with the aim and gives with every shot
	const float Give = 0.10f * FMath::Max(Gun->GetStroke(), Breaker->GetStroke() * 1.6f);
	Lift = FMath::FInterpTo(Lift, Rest > 0.5f ? -20.f : FMath::Clamp(Aim(A, TEXT("chest")).Pitch, -30.f, 48.f), DeltaTime, 11.f);
	A->SetBone(TEXT("upperarm_R"), FRotator(Lift * 0.45f + Give, 0, 0));
	A->SetBone(TEXT("forearm_R"), FRotator(Lift * 0.35f + Give, 0, 0));
	Track(A, TEXT("gun"), Gun->Facing, 60.f, -60.f, 26.f, 420.f, DeltaTime);
	A->SetBone(TEXT("gun_recoil"), FRotator::ZeroRotator, FVector(-FMath::Max(Gun->GetStroke(), Breaker->GetStroke()), 0, 0));

	const float S = Slash->Swing();
	FRotator Upper(4.f * FMath::Sin(Clock * 1.6f) + Lift * 0.2f - FMath::Clamp(V.X * 0.006f, -14.f, 30.f), 0, 0), Fore = FRotator::ZeroRotator;
	if (S >= 0.f)
	{
		const float Hang = Upper.Pitch;
		Upper.Pitch = DHKeys(S, {{0, Hang}, {0.30f, 58}, {0.52f, 78}, {0.72f, 40}, {1, Hang}});
		Upper.Yaw = DHKeys(S, {{0, 0}, {0.30f, -72}, {0.56f, 66}, {0.74f, 74}, {1, 0}});
		Fore.Pitch = DHKeys(S, {{0, 0}, {0.30f, 30}, {0.52f, -18}, {1, 0}});
	}
	A->SetBone(TEXT("upperarm_L"), Upper);
	A->SetBone(TEXT("forearm_L"), Fore);
}

void ADHCourser::Carry(FVector& Offset, FRotator& Turn, float DeltaTime)
{
	const float S = Slash->Swing();
	if (S >= 0.f)
	{
		Turn.Yaw += DHKeys(S, {{0, 0}, {0.30f, -24}, {0.58f, 26}, {1, 0}});
		Turn.Pitch += DHKeys(S, {{0, 0}, {0.35f, -14}, {0.6f, -10}, {1, 0}});
		Offset.Z += DHKeys(S, {{0, 0}, {0.35f, -60}, {0.6f, -46}, {1, 0}});
	}
}

// ---------------------------------------------------------------------------------------------- Thresher
ADHThresher::ADHThresher()
{
	DisplayName = LOCTEXT("Thresher", "Thresher");
	Shape(290.f, 330.f);
	Health->MaxHealth = 5800.f;
	Health->Armour = 7.f;
	MarchSpeed = 1050.f;
	MarchAccel = 2300.f;
	Brake = 2300.f;
	BoostSpeed = 3700.f;
	BoostAccel = 6800.f;
	BoostKick = 1100.f;
	BoostCost = 6.f;
	DodgeSpeed = 4600.f;
	DodgeTime = 0.26f;
	DodgeRest = 0.6f;
	DodgeCost = 9.f;
	JumpSpeed = 2300.f;
	JumpWind = 0.22f;
	ClimbSpeed = 900.f;
	HoverThrust = 3000.f;
	HoverCost = 12.f;
	HoverCeiling = 2600.f;
	AirGrip = 0.4f;
	TurnRate = 135.f;
	TurnAccel = 700.f;
	AimRate = 200.f;
	TwistLimit = 34.f;
	Heft = 1.4f;
	Footing = 3.f;
	Cooling = 12.f;
	GetCharacterMovement()->GravityScale = 2.2f;
	ArmLength = 1700.f;
	ArmOffset = FVector(0, 640.f, 560.f);

	Gait->BodyBone = TEXT("hull");
	Leg(TEXT("thigh_f_L"), TEXT("shin_f_L"), TEXT("foot_f_L"), 0.f);
	Leg(TEXT("thigh_f_R"), TEXT("shin_f_R"), TEXT("foot_f_R"), 0.5f);
	Leg(TEXT("thigh_h_L"), TEXT("shin_h_L"), TEXT("foot_h_L"), 0.55f);
	Leg(TEXT("thigh_h_R"), TEXT("shin_h_R"), TEXT("foot_h_R"), 0.05f);
	Gait->Stride = 220.f;
	Gait->RunStride = 340.f;
	Gait->WalkDuty = 0.60f;
	Gait->RunDuty = 0.50f;
	Gait->FullPace = 1050.f;
	Gait->StepHeight = 85.f;
	Gait->Bob = 9.f;
	Gait->Sway = 0.12f;
	Gait->TiltShare = 0.85f;
	Gait->Tuck = 80.f;
	Gait->Lunge = 90.f;
	Gait->MaxSink = 110.f;

	for (const TCHAR* J : {TEXT("jet_1"), TEXT("jet_2"), TEXT("jet_3"), TEXT("jet_4"), TEXT("jet_5")})
	{
		Jet(J, FVector(-0.50f, -0.34f, 0.80f), 62.f, true);
	}

	UDHMechFists* SickleHand = Arms<UDHMechFists>(TEXT("Sickle"), EDHMechWeaponSlot::Main);
	SickleHand->Book = TEXT("Thresher");
	Sickle = SickleHand;
	Sickle->Title = LOCTEXT("ThresherSickle", "Boom sickle");
	Sickle->Damage = 950.f;
	Sickle->Reach = 900.f;
	Sickle->Arc = 62.f;
	Sickle->SwingTime = 1.15f;
	Sickle->HitFrom = 0.40f;
	Sickle->HitTo = 0.60f;
	Sickle->Interval = 0.12f;
	Sickle->LungeSpeed = 3300.f;
	Sickle->LungeTime = 0.36f;
	Sickle->Push = 2400.f;
	Sickle->bStrikesGround = true;
	Sickle->Moves = 2;
	Sickle->HeatPerShot = 2.5f;
	Sickle->FarRange = 1100.f;

	Mortar = Arms<UDHMechCannon>(TEXT("Mortar"), EDHMechWeaponSlot::Second);
	Mortar->Title = LOCTEXT("ThresherMortar", "Mortar");
	Mortar->Muzzles = {TEXT("muzzle")};
	Mortar->Tier = EDHBlastTier::Shell;
	Mortar->bLobs = true;
	Mortar->Direct = 200.f;
	Mortar->Interval = 1.9f;
	Mortar->ShellSpeed = 5200.f;
	Mortar->ShellGravity = 1.f;
	Mortar->Spread = 0.5f;
	Mortar->HeatPerShot = 14.f;
	Mortar->Kick = 90.f;
	Mortar->Heavy = 0.35f;
	Mortar->Stroke = 40.f;
	Mortar->ShellScale = 1.3f;
	Mortar->NearRange = 2500.f;
	Mortar->FarRange = 20000.f;

	Rockets = Arms<UDHMechMissiles>(TEXT("Rockets"), EDHMechWeaponSlot::Missiles);
	Rockets->Title = LOCTEXT("ThresherRockets", "Breach rockets");
	Rockets->Muzzles = {TEXT("rkt_1"), TEXT("rkt_2"), TEXT("rkt_3"), TEXT("rkt_4")};
	Rockets->Facing = FVector(1, 0, 0.06f);
	Rockets->Salvo = 4;
	Rockets->Gap = 0.14f;
	Rockets->ReloadTime = 7.f;
	Rockets->MissileScale = 1.25f;
	Rockets->Direct = 140.f;
	Rockets->Turn = 90.f;

	UDHMechFists* JawsHand = Arms<UDHMechFists>(TEXT("Jaws"), EDHMechWeaponSlot::Melee);
	JawsHand->Book = TEXT("Thresher.Jaws");
	Jaws = JawsHand;
	Jaws->Title = LOCTEXT("ThresherJaws", "Ram and jaws");
	Jaws->Damage = 780.f;
	Jaws->Reach = 620.f;
	Jaws->Arc = 48.f;
	Jaws->SwingTime = 1.1f;
	Jaws->HitFrom = 0.25f;
	Jaws->HitTo = 0.62f;
	Jaws->Interval = 1.6f;
	Jaws->LungeSpeed = 6000.f;
	Jaws->LungeTime = 0.55f;
	Jaws->Push = 4200.f;
	Jaws->HeatPerShot = 4.f;
	Jaws->FarRange = 3000.f;

	DragonBone = TEXT("hull");
	DragonAt = FVector(-60, 0, 700);
	DragonScale = 0.95f;

	FDHMechTactics& T = Brain->Tactics;
	T.Near = 0.f;
	T.Far = 900.f;
	T.Circle = 0.5f;
	T.Boost = 0.6f;
	T.Dodge = 0.45f;
	T.Leap = 0.14f;
	T.Retreat = 0.12f;
	T.Patience = 0.9f;
	T.Wander = 300.f;
}

void ADHThresher::Pose(UDHVehicleAnimInstance* A, float DeltaTime)
{
	const float S = Sickle->Swing(), J = Jaws->Swing();
	Track(A, TEXT("neck"), FVector::ForwardVector, 10.f, -12.f, 26.f, 160.f, DeltaTime);
	Track(A, TEXT("head"), FVector::ForwardVector, 12.f, -14.f, 26.f, 220.f, DeltaTime);

	// ---- the boom: over the top and down, or right across
	float Yaw = Twist * 0.9f, One = 1.5f * FMath::Sin(Clock * 0.9f), Two = 0.f, Tip = 1.5f * FMath::Sin(Clock * 0.9f + 1.f), Lay = 0.f;
	if (S >= 0.f && Sickle->Move() == 0)
	{
		One += DHKeys(S, {{0, 0}, {0.34f, 26}, {0.50f, -58}, {0.66f, -60}, {1, 0}});
		Two += DHKeys(S, {{0, 0}, {0.34f, 12}, {0.51f, -14}, {0.66f, -10}, {1, 0}});
		Tip += DHKeys(S, {{0, 0}, {0.34f, 38}, {0.52f, 8}, {0.66f, 24}, {1, 0}});
	}
	else if (S >= 0.f)
	{
		Yaw += DHKeys(S, {{0, 0}, {0.34f, 74}, {0.58f, -62}, {0.70f, -66}, {1, 0}});
		One += DHKeys(S, {{0, 0}, {0.30f, -30}, {0.60f, -44}, {1, 0}});
		Two += DHKeys(S, {{0, 0}, {0.30f, -6}, {0.60f, -10}, {1, 0}});
		Tip += DHKeys(S, {{0, 0}, {0.32f, 30}, {0.60f, 34}, {1, 0}});
		Lay = DHKeys(S, {{0, 0}, {0.34f, -26}, {0.60f, 30}, {1, 0}});
	}
	A->SetBone(TEXT("boom_yaw"), FRotator(0, Yaw, 0));
	A->SetBone(TEXT("boom_1"), FRotator(One, 0, 0));
	A->SetBone(TEXT("boom_2"), FRotator(Two, 0, 0));
	A->SetBone(TEXT("sickle"), FRotator(Tip, 0, Lay));

	// the flywheel gives its speed to the saws, slows with the blow and is wound up again
	const float Want = bWrecked ? 0.f : S >= 0.f || J >= 0.f ? 900.f : 130.f + 260.f * FMath::Min(Burn, 1.f);
	WheelSpeed = FMath::FInterpTo(WheelSpeed, Want, DeltaTime, S >= 0.f ? 6.f : 1.3f);
	Wheel = FMath::Fmod(Wheel - WheelSpeed * DeltaTime, 360.f);
	A->SetBone(TEXT("flywheel"), FRotator(Wheel, 0, 0));
	for (int32 i = 1; i <= 5; ++i)
	{
		A->SetBone(*FString::Printf(TEXT("saw_%d"), i), FRotator(FMath::Fmod(Wheel * 3.f * (i % 2 ? 1.f : -1.f), 360.f), 0, 0));
	}

	// ---- the mortar looks up to where its shell has to go
	const FVector Way = GetMesh()->GetComponentTransform().InverseTransformVectorNoScale(Mortar->Lob(PlaceOf(TEXT("mortar"))));
	Track(A, TEXT("turret"), FVector::ForwardVector, 0.f, 0.f, 120.f, 170.f, DeltaTime);
	Track(A, TEXT("mortar"), FVector::ForwardVector, 80.f, 0.f, 4.f, 110.f, DeltaTime, &Way);
	A->SetBone(TEXT("mortar_recoil"), FRotator::ZeroRotator, FVector(-Mortar->GetStroke(), 0, 0));

	// ---- jaws
	const float Idle = 2.f * FMath::Sin(Clock * 1.3f);
	const float Open = J >= 0.f ? DHKeys(J, {{0, 0}, {0.22f, 34}, {0.46f, 36}, {0.54f, -7}, {0.75f, -7}, {1, 0}}) : 3.f + Idle;
	const float Out = J >= 0.f ? DHKeys(J, {{0, 0}, {0.2f, -16}, {0.46f, 22}, {0.7f, 16}, {1, 0}}) : 0.f;
	A->SetBone(TEXT("upperarm"), FRotator(Out + Idle, 0, 0));
	A->SetBone(TEXT("forearm"), FRotator(-Out * 0.7f - Idle * 0.6f, FMath::Clamp(Twist, -20.f, 20.f), 0));
	A->SetBone(TEXT("jaw_upper"), FRotator(Open, 0, 0));
	A->SetBone(TEXT("jaw_lower"), FRotator(-Open, 0, 0));
}

void ADHThresher::Carry(FVector& Offset, FRotator& Turn, float DeltaTime)
{
	const float S = Sickle->Swing(), J = Jaws->Swing();
	if (S >= 0.f && Sickle->Move() == 0)
	{
		Turn.Pitch += DHKeys(S, {{0, 0}, {0.32f, 9}, {0.52f, -9}, {0.7f, -6}, {1, 0}});
		Offset.X += DHKeys(S, {{0, 0}, {0.32f, -45}, {0.52f, 60}, {1, 0}});
		Offset.Z += DHKeys(S, {{0, 0}, {0.32f, 26}, {0.54f, -60}, {1, 0}});
	}
	else if (S >= 0.f)
	{
		Turn.Yaw += DHKeys(S, {{0, 0}, {0.34f, 14}, {0.6f, -15}, {1, 0}});
		Turn.Roll += DHKeys(S, {{0, 0}, {0.34f, 6}, {0.6f, -7}, {1, 0}});
	}
	if (J >= 0.f)
	{
		Turn.Pitch += DHKeys(J, {{0, 0}, {0.2f, -7}, {0.5f, 6}, {1, 0}});
		Offset.X += DHKeys(J, {{0, 0}, {0.18f, -50}, {0.46f, 70}, {1, 0}});
		Offset.Z += DHKeys(J, {{0, 0}, {0.2f, -60}, {0.5f, -20}, {1, 0}});
	}
}

// ---------------------------------------------------------------------------------------------- Theodolite
ADHTheodolite::ADHTheodolite()
{
	DisplayName = LOCTEXT("Theodolite", "Theodolite");
	Shape(270.f, 480.f);
	Health->MaxHealth = 2600.f;
	Health->Armour = 3.f;
	MarchSpeed = 1100.f;
	MarchAccel = 2200.f;
	Brake = 2600.f;
	BoostSpeed = 3600.f;
	BoostAccel = 6200.f;
	BoostKick = 900.f;
	BoostCost = 5.f;
	DodgeSpeed = 5400.f;
	DodgeTime = 0.25f;
	DodgeRest = 0.45f;
	DodgeCost = 8.f;
	JumpSpeed = 2100.f;
	JumpWind = 0.16f;
	ClimbSpeed = 1700.f;
	HoverThrust = 5000.f;
	HoverCost = 8.f;
	HoverCeiling = 3700.f;
	AirGrip = 0.6f;
	EnergyRegen = 38.f;
	TurnRate = 150.f;
	TurnAccel = 800.f;
	AimRate = 240.f;
	TwistLimit = 130.f;
	Heft = 0.85f;
	Footing = 0.9f;
	Cooling = 12.f;
	LockRange = 60000.f;
	LockAngle = 15.f;
	LockTime = 0.4f;
	ArmLength = 1700.f;
	ArmOffset = FVector(0, 660.f, 520.f);

	Gait->BodyBone = TEXT("hull");
	Leg(TEXT("thigh_L"), TEXT("shin_L"), TEXT("foot_L"), 0.f);
	Leg(TEXT("thigh_R"), TEXT("shin_R"), TEXT("foot_R"), 0.3333f);
	Leg(TEXT("thigh_B"), TEXT("shin_B"), TEXT("foot_B"), 0.6667f);
	Gait->Stride = 330.f;
	Gait->RunStride = 460.f;
	Gait->WalkDuty = 0.70f;
	Gait->RunDuty = 0.66f;
	Gait->FullPace = 1100.f;
	Gait->StepHeight = 120.f;
	Gait->Bob = 9.f;
	Gait->Sway = 0.12f;
	Gait->TiltShare = 0.5f;
	Gait->Tuck = 130.f;
	Gait->Lunge = 120.f;
	Gait->MaxSink = 190.f;

	Jet(TEXT("jet_1"), FVector(-0.10f, 0.99f, 0.12f), 90.f, true);
	Jet(TEXT("jet_2"), FVector(-0.10f, 0.99f, 0.12f), 90.f, true);
	// the lift jets sit under the hull
	Jet(TEXT("hull"), FVector(-0.35f, 0, -0.94f), 120.f, false, FVector(-60, 0, -70));

	Gun = Arms<UDHMechCannon>(TEXT("Gun"), EDHMechWeaponSlot::Main);
	Gun->Title = LOCTEXT("TheodoliteGun", "Long gun");
	Gun->Muzzles = {TEXT("muzzle")};
	Gun->Facing = FVector(1, 0, 0.05f);
	Gun->Tier = EDHBlastTier::Shell;
	Gun->Direct = 480.f;
	Gun->Interval = 1.9f;
	Gun->Magazine = 6;
	Gun->ReloadTime = 4.5f;
	Gun->ShellSpeed = 90000.f;
	Gun->ShellGravity = 0.25f;
	Gun->Spread = 0.03f;
	Gun->HeatPerShot = 13.f;
	Gun->Kick = 150.f;
	Gun->Heavy = 0.5f;
	Gun->Stroke = 95.f;
	Gun->StrokeTime = 0.8f;
	Gun->FarRange = 45000.f;

	Dish = Arms<UDHMechBeam>(TEXT("Dish"), EDHMechWeaponSlot::Second);
	Dish->Title = LOCTEXT("TheodoliteDish", "Dish beam");
	Dish->Muzzles = {TEXT("dish")};
	Dish->Facing = FVector(0.80f, -0.16f, 0.58f);
	Dish->Interval = 0.5f;
	Dish->ReloadTime = 8.f;
	Dish->WindUp = 1.2f;
	Dish->BeamTime = 1.4f;
	Dish->HeatPerShot = 38.f;
	Dish->Kick = 20.f;
	Dish->Heavy = 0.3f;
	Dish->FarRange = 24000.f;

	Rockets = Arms<UDHMechMissiles>(TEXT("Rockets"), EDHMechWeaponSlot::Missiles);
	Rockets->Title = LOCTEXT("TheodoliteRockets", "Guided missiles");
	Rockets->Muzzles = {TEXT("rkt_1"), TEXT("rkt_2"), TEXT("rkt_3")};
	Rockets->Facing = FVector(-0.19f, -0.16f, 0.97f);
	Rockets->Salvo = 3;
	Rockets->Gap = 0.24f;
	Rockets->ReloadTime = 8.f;
	Rockets->LaunchSpeed = 4200.f;
	Rockets->TopSpeed = 15000.f;
	Rockets->Thrust = 10000.f;
	Rockets->Turn = 110.f;
	Rockets->MissileScale = 1.5f;
	Rockets->Direct = 220.f;
	Rockets->NearRange = 5000.f;
	Rockets->FarRange = 60000.f;

	Sensors = Arms<UDHMechSensors>(TEXT("Sensors"), EDHMechWeaponSlot::Melee);
	Sensors->Title = LOCTEXT("TheodoliteSensors", "Sensor sweep");
	Sensors->Interval = 0.5f;
	Sensors->ReloadTime = 16.f;
	Sensors->HeatPerShot = 0.f;
	Sensors->Kick = 0.f;
	Sensors->Heavy = 0.f;
	Sensors->FarRange = 100000.f;

	UDHMechFists* Staff = CreateDefaultSubobject<UDHMechFists>(TEXT("Staff"));
	Staff->Title = LOCTEXT("TheodoliteStaff", "Staff");
	Staff->Book = TEXT("Theodolite");
	Staff->Reach = 720.f;
	Staff->Arc = 70.f;
	Close = Staff;

	DragonBone = TEXT("yaw");
	DragonAt = FVector(-20, 210, 1000);
	DragonScale = 0.85f;

	FDHMechTactics& T = Brain->Tactics;
	T.Near = 12000.f;
	T.Far = 26000.f;
	T.Circle = 0.55f;
	T.Boost = 0.4f;
	T.Dodge = 0.65f;
	T.Leap = 0.10f;
	T.Retreat = 0.35f;
	T.MoveAfter = 4;
	T.Patience = 1.5f;
	T.Wander = 110.f;
}

void ADHTheodolite::Pose(UDHVehicleAnimInstance* A, float DeltaTime)
{
	A->SetBone(TEXT("yaw"), FRotator(0, Twist, 0));
	Track(A, TEXT("gun"), Gun->Facing, 34.f, -24.f, 7.f, 150.f, DeltaTime);
	A->SetBone(TEXT("gun_recoil"), FRotator::ZeroRotator, -FVector(1, 0, 0.05f).GetSafeNormal() * Gun->GetStroke());
	Cylinder = FMath::FInterpConstantTo(Cylinder, FMath::Max(Gun->GetCount() - (Gun->SinceShot() > 0.4f ? 0 : 1), 0) * 60.f, DeltaTime, 170.f);
	A->SetBone(TEXT("cylinder"), FRotator(0, 0, Cylinder));
	Track(A, TEXT("finder"), FVector::ForwardVector, 20.f, -25.f, 40.f, 320.f, DeltaTime);
	Spin = FMath::Fmod(Spin + (bWrecked ? 0.f : 210.f) * DeltaTime, 360.f);
	A->SetBone(TEXT("gyro_ring"), FRotator(0, Spin * 0.25f, 0));
	A->SetBone(TEXT("gyro_wheel"), FRotator(Spin, 0, 0));

	// ---- the dish: it listens to the sky, sweeps round for the sensors, and shuts like a bud to burn
	const FVector Face = Dish->Facing.GetSafeNormal();
	if (Dish->GetWind() > 0.02f || Dish->IsBurning())
	{
		FRotator R = Aim(A, TEXT("dish")) - Face.Rotation();
		R.Normalize();
		DishYaw = FMath::FInterpTo(DishYaw, FMath::Clamp(R.Yaw, -110.f, 110.f), DeltaTime, 9.f);
		DishPitch = FMath::FInterpTo(DishPitch, FMath::Clamp(R.Pitch, -75.f, 40.f), DeltaTime, 9.f);
	}
	else if (Seeing > Sensors->Seconds - 2.2f)
	{
		DishYaw = FMath::FInterpTo(DishYaw, 150.f * FMath::Sin((Sensors->Seconds - Seeing) * UE_PI / 1.1f), DeltaTime, 10.f);
		DishPitch = FMath::FInterpTo(DishPitch, -30.f, DeltaTime, 6.f);
	}
	else
	{
		DishYaw = FMath::FInterpTo(DishYaw, 24.f * FMath::Sin(Clock * 0.4f), DeltaTime, 2.f);
		DishPitch = FMath::FInterpTo(DishPitch, 6.f * FMath::Sin(Clock * 0.27f), DeltaTime, 2.f);
	}
	// turned about the upright and then tipped, so that it can look anywhere without rolling over
	const FVector Level = (FVector::UpVector ^ Face.GetSafeNormal2D()).GetSafeNormal();
	A->SetBoneQuat(TEXT("dish"), FQuat(FVector::UpVector, FMath::DegreesToRadians(DishYaw)) * FQuat(Level, -FMath::DegreesToRadians(DishPitch)));
	// at speed the leaves fold against the wind
	const float Fast = FMath::Clamp((GetVelocity().Size() - MarchSpeed) / BoostSpeed, 0.f, 1.f);
	Shut = FMath::FInterpTo(Shut, FMath::Max(Dish->IsBurning() ? 0.62f : Dish->GetWind() * 0.62f, Fast * 0.95f), DeltaTime, 7.f);
	const FVector Middle = A->RestOf(TEXT("dish")).GetLocation();
	for (int32 i = 1; i <= 9; ++i)
	{
		const FName Leaf(*FString::Printf(TEXT("petal_%d"), i));
		FVector Out = A->RestOf(Leaf).GetLocation() - Middle;
		Out = (Out - Face * (Out | Face)).GetSafeNormal();
		A->SetBoneQuat(Leaf, FQuat((Out ^ Face).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector), FMath::DegreesToRadians(70.f * Shut + 1.5f * FMath::Sin(Clock * 2.3f + i))));
	}

	// standing to shoot, it props itself on its staff
	const bool bStill = GetVelocity().Size() < 60.f && FMath::Min(Gun->SinceShot(), Dish->SinceShot()) < 5.f;
	Prop = FMath::FInterpTo(Prop, bStill ? 1.f : 0.f, DeltaTime, bStill ? 5.f : 8.f);
	A->SetBone(TEXT("staff_low"), FRotator::ZeroRotator, FVector(0, 0, -190.f * Prop));
	A->SetBone(TEXT("upperarm"), FRotator(FMath::Clamp(-GetVelocity().Size() * 0.003f, -10.f, 0.f) + 2.f * FMath::Sin(Clock), 0, 0));
}

#undef LOCTEXT_NAMESPACE
