#include "DHTollkeeper.h"

#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "DHBlast.h"
#include "DHHealthComponent.h"
#include "DHKeys.h"
#include "DHMechBrain.h"
#include "DHMechDuel.h"
#include "DHMechFists.h"
#include "DHVehicleAnimInstance.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"

#define LOCTEXT_NAMESPACE "DHMech"

// the way things point in the mesh at rest: the barrel standing upright, the forearms hanging
static const FVector DHBarrier(-0.1288f, 0.0347f, 0.9911f), DHForeR(0.405f, 0.107f, -0.908f), DHForeL(0.405f, -0.107f, -0.908f);

/** A movement as a few values on a clock from 0 to 1, eased from one to the next. */
static float DHTollKeys(float T, std::initializer_list<FVector2f> Keys)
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

ADHTollkeeper::ADHTollkeeper()
{
	DisplayName = LOCTEXT("Tollkeeper", "Tollkeeper");
	Shape(215.f, 420.f);
	// strong enough to be the end of a raid, weak enough for one machine to beat
	Health->MaxHealth = 2700.f;
	Health->Armour = 3.f;
	MarchSpeed = 980.f;
	MarchAccel = 2100.f;
	Brake = 2500.f;
	BoostSpeed = 3200.f;
	BoostAccel = 5600.f;
	BoostKick = 850.f;
	BoostCost = 6.5f;
	DodgeSpeed = 4700.f;
	DodgeTime = 0.25f;
	DodgeRest = 0.6f;
	DodgeCost = 10.f;
	JumpSpeed = 2000.f;
	JumpWind = 0.18f;
	ClimbSpeed = 1100.f;
	HoverThrust = 3400.f;
	HoverCost = 12.f;
	HoverCeiling = 2100.f;
	AirGrip = 0.45f;
	EnergyRegen = 30.f;
	TurnRate = 150.f;
	TurnAccel = 820.f;
	AimRate = 210.f;
	TwistLimit = 42.f;
	Heft = 1.1f;
	Footing = 1.05f;
	Cooling = 10.f;
	GetCharacterMovement()->GravityScale = 2.1f;
	BoardDistance = 750.f;
	ArmLength = 1500.f;
	ArmOffset = FVector(0, 660.f, 360.f);

	Gait->BodyBone = TEXT("pelvis");
	Leg(TEXT("thigh_L"), TEXT("shin_L"), TEXT("foot_L"), 0.f);
	Leg(TEXT("thigh_R"), TEXT("shin_R"), TEXT("foot_R"), 0.5f);
	Gait->Stride = 240.f;
	Gait->RunStride = 370.f;
	Gait->WalkDuty = 0.64f;
	Gait->RunDuty = 0.50f;
	Gait->FullPace = 980.f;
	Gait->StepHeight = 82.f;
	Gait->Bob = 12.f;
	Gait->Sway = 0.26f;
	Gait->Tuck = 80.f;
	Gait->Lunge = 110.f;
	Gait->MaxSink = 120.f;

	// the organ pipes under its back, and a burner in the bell round each shin
	const FVector Pipe(-0.60f, 0.f, -0.80f);
	Jet(TEXT("jet_1"), Pipe, 50.f, true);
	Jet(TEXT("jet_2"), Pipe, 44.f);
	Jet(TEXT("jet_3"), Pipe, 38.f);
	Jet(TEXT("jet_4"), Pipe, 50.f, true);
	Jet(TEXT("jet_5"), Pipe, 42.f);
	Jet(TEXT("jet_6"), FVector(-0.12f, 0, -0.99f), 105.f);
	Jet(TEXT("jet_7"), FVector(-0.12f, 0, -0.99f), 105.f);

	Gun = Arms<UDHMechCannon>(TEXT("Gun"), EDHMechWeaponSlot::Main);
	Gun->Title = LOCTEXT("TollGun", "Arm gun");
	Gun->Muzzles = {TEXT("muzzle_autogun_R")};
	Gun->Facing = DHForeR;
	Gun->Tier = EDHBlastTier::Burst;
	Gun->bStream = true;
	Gun->Direct = 26.f;
	Gun->Interval = 0.15f;
	Gun->Magazine = 45;
	Gun->ReloadTime = 3.f;
	Gun->ShellSpeed = 36000.f;
	Gun->ShellGravity = 0.5f;
	Gun->Spread = 0.7f;
	Gun->HeatPerShot = 1.5f;
	Gun->Kick = 8.f;
	Gun->Heavy = 0.05f;
	Gun->Stroke = 14.f;
	Gun->StrokeTime = 0.08f;
	Gun->FarRange = 8500.f;

	Cannon = Arms<UDHMechCannon>(TEXT("Cannon"), EDHMechWeaponSlot::Second);
	Cannon->Title = LOCTEXT("TollCannon", "Barrier cannon");
	Cannon->Muzzles = {TEXT("muzzle_cannon")};
	Cannon->Facing = DHBarrier;
	Cannon->Tier = EDHBlastTier::Shell;
	Cannon->Direct = 280.f;
	Cannon->Interval = 0.5f;
	Cannon->ReloadTime = 3.2f;
	Cannon->WindUp = 0.38f;
	Cannon->bPlants = true;
	Cannon->ShellSpeed = 27000.f;
	Cannon->ShellGravity = 0.8f;
	Cannon->HeatPerShot = 18.f;
	Cannon->Kick = 330.f;
	Cannon->Heavy = 0.7f;
	Cannon->Stroke = 54.f;
	Cannon->StrokeTime = 1.1f;
	Cannon->ShellScale = 1.25f;
	Cannon->NearRange = 1700.f;
	Cannon->FarRange = 15000.f;

	UDHMechFists* RamHand = Arms<UDHMechFists>(TEXT("Ram"), EDHMechWeaponSlot::Melee);
	RamHand->Book = TEXT("Tollkeeper");
	Ram = RamHand;
	Ram->Title = LOCTEXT("TollRam", "Ram");
	Ram->Damage = 520.f;
	Ram->Reach = 640.f;
	Ram->HeatPerShot = 3.f;
	Ram->SwingTime = 1.25f;
	Ram->HitFrom = 0.42f;
	Ram->HitTo = 0.56f;
	Ram->Interval = 0.45f;
	Ram->LungeSpeed = 2300.f;
	Ram->LungeTime = 0.36f;
	Ram->Push = 2000.f;
	Ram->FarRange = 560.f;

	DragonBone = TEXT("chest");
	DragonAt = FVector(-40, -250, 830);
	DragonScale = 0.8f;

	Lamp = CreateDefaultSubobject<UPointLightComponent>(TEXT("Lamp"));
	Lamp->SetupAttachment(GetMesh(), TEXT("lantern_light"));
	Lamp->SetLightColor(FLinearColor(1.f, 0.52f, 0.20f));
	Lamp->SetIntensityUnits(ELightUnits::Candelas);
	Lamp->SetIntensity(60.f);
	Lamp->SetAttenuationRadius(1500.f);
	Lamp->SetSourceRadius(14.f);
	Lamp->SetCastShadows(false);

	FDHMechTactics& T = Brain->Tactics;
	T.Near = 1800.f;
	T.Far = 6500.f;
	T.Circle = 0.5f;
	T.Boost = 0.25f;
	T.Dodge = 0.22f;
	T.Leap = 0.07f;
	T.Retreat = 0.12f;
	T.Patience = 1.7f;
	T.Wander = 420.f;
}

FText ADHTollkeeper::Hint() const
{
	return FText::Format(LOCTEXT("TollKeys", "hold {0} and the barrier comes down"), FDHKeys::Label(EDHAct::MechSecond));
}

bool ADHTollkeeper::Allows(EDHMechWeaponSlot Slot) const
{
	switch (Slot)
	{
	case EDHMechWeaponSlot::Main: return Raised > 0.75f;
	case EDHMechWeaponSlot::Second: return Level > 0.97f && FMath::Abs(LevelSpeed) < 0.4f;
	case EDHMechWeaponSlot::Melee: return Cannon->GetWind() <= 0.f;
	default: return true;
	}
}

float ADHTollkeeper::Pace() const
{
	// with the long barrel out in front of it it goes more carefully
	return FMath::Lerp(1.f, 0.8f, FMath::Clamp(Level, 0.f, 1.f));
}

void ADHTollkeeper::Carry(FVector& Offset, FRotator& Turn, float DeltaTime)
{
	const FVector V = GetMesh()->GetComponentTransform().InverseTransformVectorNoScale(GetVelocity());
	// its legs are nearly straight when it stands: it has to come down in its knees to stride out
	Offset.Z -= 34.f * FMath::Clamp(V.Size2D() / FMath::Max(MarchSpeed, 1.f), 0.f, 1.f) * (1.f - Aloft);
	Offset.Z -= 46.f * Dug;
	Offset.X -= 14.f * Dug;
	const float S = Ram->Swing();
	if (S >= 0.f)
	{
		// winds up over the right leg, then the whole trunk goes in behind the fist
		Turn.Yaw += DHTollKeys(S, {{0, 0}, {0.27f, -13}, {0.44f, 16}, {0.62f, 14}, {1, 0}});
		Turn.Pitch += DHTollKeys(S, {{0, 0}, {0.27f, 4}, {0.44f, -11}, {0.62f, -8}, {1, 0}});
		Offset.Z += DHTollKeys(S, {{0, 0}, {0.27f, -34}, {0.44f, -56}, {0.62f, -44}, {1, 0}});
		Offset.X += DHTollKeys(S, {{0, 0}, {0.27f, -34}, {0.44f, 46}, {0.62f, 38}, {1, 0}});
	}
}

void ADHTollkeeper::Pose(UDHVehicleAnimInstance* A, float DeltaTime)
{
	const FTransform Here = GetMesh()->GetComponentTransform();
	const FVector V = Here.InverseTransformVectorNoScale(GetVelocity());
	const bool bGround = GetCharacterMovement()->IsMovingOnGround();
	const float On = bWrecked ? 0.f : 1.f - Rest;
	March = bGround && !bBoosting ? FMath::Clamp(V.Size2D() / FMath::Max(MarchSpeed, 1.f), 0.f, 1.f) : 0.f;
	Step01 = Gait->GetPhase() * UE_TWO_PI;
	Aloft = FMath::FInterpTo(Aloft, bGround || GetCharacterMovement()->MovementMode == MOVE_None ? 0.f : 1.f, DeltaTime, 7.f);
	if (DeltaTime > 0.f)
	{
		Gain = FMath::Lerp(Gain, ((V - WasV) / DeltaTime).GetClampedToMaxSize(7000.f), 1.f - FMath::Exp(-10.f * DeltaTime));
	}
	WasV = V;
	if (Cannon->GetCount() != Shots)
	{
		Shots = Cannon->GetCount();
		// the gun sits on the right shoulder, so that side is knocked back
		Jolt.V += 95.f;
		Mast.V += 150.f;
		Swing.V -= 260.f;
	}
	Jolt.Step(0.f, 62.f, 8.5f, DeltaTime);

	// ---- the trunk: four vertebrae share what the hips leave over
	const float S = Ram->Swing();
	const float Wind = S >= 0.f ? DHTollKeys(S, {{0, 0}, {0.27f, -24}, {0.44f, 24}, {0.62f, 21}, {1, 0}}) : 0.f;
	const float Breath = FMath::Sin(Clock * 1.3f) * On;
	const float Yaw = Twist + Wind + 5.f * March * FMath::Sin(Step01) + 0.55f * Jolt.X;
	const float Pitch = 0.5f * Breath - 2.5f * March + FMath::Clamp(-Nod.X * 0.22f, -3.f, 3.f) + 0.95f * Jolt.X - 7.f * Dug * (1.f - FMath::Clamp(Jolt.X * 0.1f, 0.f, 1.f));
	const float Side = 2.2f * March * FMath::Cos(Step01) - FMath::Clamp(Roll.X * 0.25f, -4.f, 4.f);
	static const FName Spine[4] = {TEXT("spine_1"), TEXT("spine_2"), TEXT("spine_3"), TEXT("chest")};
	for (const FName& N : Spine)
	{
		A->SetBone(N, FRotator(Pitch * 0.25f, Yaw * 0.25f, Side * 0.25f));
	}

	Barrier(A, DeltaTime);
	GunArm(A, DeltaTime);
	RamArm(A);
	Legs(A, DeltaTime);
	Loose(A, DeltaTime);

	// ---- the head follows the aim by itself; the eye looks about when nothing is going on
	Track(A, TEXT("neck_1"), FVector::ForwardVector, 6.f, -8.f, 12.f, 200.f, DeltaTime);
	Track(A, TEXT("head"), FVector::ForwardVector, 12.f, -18.f, 26.f, 300.f, DeltaTime);
	NextLook -= DeltaTime;
	if (NextLook <= 0.f)
	{
		NextLook = FMath::FRandRange(0.5f, 2.6f);
		EyeGoal = Raised > 0.5f || Level > 0.5f ? 0.f : FMath::FRandRange(-22.f, 22.f);
	}
	Eye.Step(EyeGoal * On, 320.f, 30.f, DeltaTime);
	A->SetBone(TEXT("optic_L"), FRotator(0, Eye.X, 0));
	A->SetBone(TEXT("jaw"), FRotator(-1.5f - 1.5f * Breath - (S >= 0.f ? DHTollKeys(S, {{0, 0}, {0.36f, 0}, {0.46f, 11}, {0.7f, 7}, {1, 0}}) : 0.f) - FMath::Clamp(Jolt.X, 0.f, 8.f), 0, 0));
}

void ADHTollkeeper::Barrier(UDHVehicleAnimInstance* A, float DeltaTime)
{
	// ---- the barrier comes down when it is wanted, and goes up again when nobody has wanted it for a while
	const AActor* Foe = bAIEnabled ? Brain->GetEnemy() : nullptr;
	const float Away = Foe ? FVector::Dist(Foe->GetActorLocation(), GetActorLocation()) : 0.f;
	const bool bWant = Order.bSecond || Cannon->GetWind() > 0.f || (Foe && Away > Cannon->NearRange && Away < Cannon->FarRange);
	Hold = bWant ? 5.f : FMath::Max(Hold - DeltaTime, 0.f);
	const bool bDown = Hold > 0.f && Rest < 0.4f && !bWrecked && !Ram->Busy() && !Duel->IsNear();
	// it falls into its cradle, bounces once, and is wound up again slowly
	const float Was = Level;
	if (bDown)
	{
		// lying in the cradle it rests: a long frame must not throw it
		LevelSpeed = Level < 1.f ? FMath::Min(LevelSpeed + 7.5f * DeltaTime, 2.6f) : FMath::Min(LevelSpeed, 0.f);
		Level = FMath::Max(Level + LevelSpeed * DeltaTime, 0.f);
		if (Level >= 1.f && LevelSpeed > 0.f)
		{
			Level = 1.f;
			if (LevelSpeed > 0.8f)
			{
				FDHStock::Play(this, TEXT("SW_DH_Brace"), PlaceOf(TEXT("gun_pitch")), 0.8f, 1.1f, 11000.f);
				Jolt.V -= 16.f;
				LevelSpeed *= -0.16f;
			}
			else
			{
				LevelSpeed = 0.f;
			}
		}
	}
	else
	{
		if (Was >= 1.f)
		{
			FDHStock::Play(this, TEXT("SW_DH_Brace"), PlaceOf(TEXT("gun_pitch")), 0.5f, 0.85f, 9000.f);
		}
		LevelSpeed = FMath::FInterpTo(LevelSpeed, bWrecked ? 0.f : -1.05f, DeltaTime, 4.f);
		Level = FMath::Max(Level + LevelSpeed * DeltaTime, 0.f);
		LevelSpeed = Level <= 0.f ? 0.f : LevelSpeed;
	}
	const FRotator At = Aim(A, TEXT("gun_pitch"));
	const float Step = AimRate * 0.7f * DeltaTime, Ease = 1.f - FMath::Exp(-13.f * DeltaTime);
	Bore += FMath::Clamp((FMath::Clamp(At.Pitch, -15., 40.) - Bore) * Ease, -Step, Step);
	Slew += FMath::Clamp((FMath::Clamp(FRotator::NormalizeAxis(At.Yaw) - 1.5, -15., 15.) * Level - Slew) * Ease, -Step, Step);
	const float Rise = FMath::RadiansToDegrees(FMath::Atan2(DHBarrier.Z, DHBarrier.X)), Low = FMath::Clamp(Level, 0.f, 1.f);
	A->SetBone(TEXT("gun_base"), FRotator(0, Slew, 0));
	A->SetBone(TEXT("gun_pitch"), FRotator((Bore - Rise) * Low + 0.35f * Jolt.X * Low, 0, 0));
	A->SetBone(TEXT("gun_recoil"), FRotator::ZeroRotator, -DHBarrier * Cannon->GetStroke());

	// ---- the spade at the end of the tail goes into the ground behind it before the shot
	const bool bBite = Cannon->GetWind() > 0.f || (Cannon->SinceShot() < 0.65f && IsPlanted());
	Dug = FMath::FInterpTo(Dug, bBite && Aloft < 0.3f && !bWrecked ? 1.f : 0.f, DeltaTime, bBite ? 13.f : 4.5f);
}

void ADHTollkeeper::GunArm(UDHVehicleAnimInstance* A, float DeltaTime)
{
	const AActor* Foe = bAIEnabled ? Brain->GetEnemy() : nullptr;
	const bool bShoot = (Order.bMain || Gun->SinceShot() < 1.4f || (Foe && FVector::Dist(Foe->GetActorLocation(), GetActorLocation()) < Gun->FarRange * 1.1f)) && Rest < 0.4f && !bWrecked;
	Raised = FMath::FInterpConstantTo(Raised, bShoot ? 1.f : 0.f, DeltaTime, bShoot ? 5.5f : 2.f);
	const float Up01 = FMath::SmoothStep(0.f, 1.f, Raised);
	const FTransform Chest = A->DeltaOf(TEXT("clavicle_R"));
	const FVector E = A->RestOf(TEXT("forearm_R")).GetLocation();
	FRotator D = Chest.InverseTransformVectorNoScale(GetMesh()->GetComponentTransform().InverseTransformVectorNoScale(AimPoint - PlaceOf(TEXT("muzzle_autogun_R")))).Rotation();
	D = FRotator(FMath::Clamp(D.Pitch, -60., 50.), FMath::Clamp(D.Yaw, -26., 60.), 0);
	Point = FMath::RInterpTo(Point, D, DeltaTime, 20.f);

	const float Go = March * FMath::Sin(Step01), Air = Aloft * (1.f - Up01);
	const float S = Ram->Swing(), Counter = S >= 0.f ? DHTollKeys(S, {{0, 0}, {0.27f, 24}, {0.44f, -20}, {0.62f, -16}, {1, 0}}) : 0.f;
	const float Shiver = Gun->SinceShot() < 0.06f ? 1.6f : 0.f;
	const FRotator Hang(13.f * Go + 1.2f * FMath::Sin(Clock * 1.1f) - (bBoosting ? 22.f : 0.f) - 10.f * Air + Counter - 0.5f * Jolt.X, 0, -14.f * Air - (bBoosting ? 7.f : 0.f));
	const FRotator Lifted(-9.f + 0.12f * Point.Pitch + Shiver, 0, -9.f);
	const FQuat Upper = FQuat::Slerp(Hang.Quaternion(), Lifted.Quaternion(), Up01);
	const FQuat Free = Upper * FRotator(9.f * FMath::Max(Go, 0.f) + 14.f * Air + 0.6f * FMath::Abs(Jolt.X), 0, 0).Quaternion();
	const FQuat Aimed = FQuat::FindBetweenNormals(DHForeR.GetSafeNormal(), FRotator(Point.Pitch + Shiver, Point.Yaw, 0).Vector());
	A->SetBoneQuat(TEXT("upperarm_R"), Upper);
	A->SetBoneQuat(TEXT("forearm_R"), Upper.Inverse() * FQuat::Slerp(Free, Aimed, Up01));
	// the hand is turned down out of the line of the barrels
	A->SetBone(TEXT("hand_R"), FRotator(-24.f * Up01, 0, 0));
	A->SetBone(TEXT("autogun_R"), FRotator::ZeroRotator, -DHForeR * Gun->GetStroke());
	A->SetBone(TEXT("pauldron_R"), FRotator(6.f * Up01, 0, -10.f * Up01 - 12.f * Air));
}

void ADHTollkeeper::RamArm(UDHVehicleAnimInstance* A)
{
	const float Go = -March * FMath::Sin(Step01), S = Ram->Swing();
	FRotator Upper(13.f * Go + 1.2f * FMath::Sin(Clock * 1.1f + 1.4f) - (bBoosting ? 22.f : 0.f) - 10.f * Aloft - 0.5f * Jolt.X, 0, 14.f * Aloft + (bBoosting ? 7.f : 0.f) + 10.f * Dug);
	FRotator Fore(9.f * FMath::Max(Go, 0.f) + 14.f * Aloft + 0.6f * FMath::Abs(Jolt.X) + 12.f * Dug, 0, 0);
	const UDHMechFists* Fists = Cast<UDHMechFists>(Ram);
	float Out = Fists ? Fists->Snap() : 0.f, Grip = FMath::Max(0.25f * Aloft, Fists ? Fists->Fist() : 0.f);
	if (S >= 0.f)
	{
		const float HangUp = Upper.Pitch, HangSide = Upper.Roll, HangFore = Fore.Pitch;
		// back behind the shield, forward with the step, and when the fist is home the charge throws the ram
		Upper.Pitch = DHTollKeys(S, {{0, HangUp}, {0.27f, -40}, {0.31f, -39}, {0.43f, 62}, {0.60f, 59}, {0.80f, 14}, {1, HangUp}});
		Upper.Roll = DHTollKeys(S, {{0, HangSide}, {0.27f, 12}, {0.43f, -3}, {0.62f, 0}, {1, HangSide}});
		Fore.Pitch = DHTollKeys(S, {{0, HangFore}, {0.27f, 62}, {0.33f, 64}, {0.43f, 7}, {0.49f, 20}, {0.62f, 12}, {0.80f, 34}, {1, HangFore}});
		Out = S < 0.43f ? 0.f : S < 0.46f ? (S - 0.43f) / 0.03f : S < 0.56f ? 1.f : FMath::Max(1.f - (S - 0.56f) / 0.32f, 0.f);
		Grip = DHTollKeys(S, {{0, 0}, {0.15f, 1}, {0.7f, 1}, {0.95f, 0}});
	}
	A->SetBone(TEXT("upperarm_L"), Upper);
	A->SetBone(TEXT("forearm_L"), Fore);
	A->SetBone(TEXT("hand_L"), FRotator(-6.f * Grip, 0, 0));
	A->SetBone(TEXT("ram_L"), FRotator::ZeroRotator, DHForeL * 62.f * Out);
	A->SetBone(TEXT("pauldron_L"), FRotator(FMath::Clamp(Upper.Pitch * 0.10f, -4.f, 6.f), 0, FMath::Clamp(0.45f * Upper.Roll + 0.08f * FMath::Abs(Upper.Pitch), 0.f, 9.f)));
	static const FName Finger[2][12] = {
		{TEXT("finger1_1_L"), TEXT("finger1_2_L"), TEXT("finger1_3_L"), TEXT("finger2_1_L"), TEXT("finger2_2_L"), TEXT("finger2_3_L"), TEXT("finger3_1_L"), TEXT("finger3_2_L"), TEXT("finger3_3_L"), TEXT("thumb_1_L"), TEXT("thumb_2_L"), TEXT("thumb_3_L")},
		{TEXT("finger1_1_R"), TEXT("finger1_2_R"), TEXT("finger1_3_R"), TEXT("finger2_1_R"), TEXT("finger2_2_R"), TEXT("finger2_3_R"), TEXT("finger3_1_R"), TEXT("finger3_2_R"), TEXT("finger3_3_R"), TEXT("thumb_1_R"), TEXT("thumb_2_R"), TEXT("thumb_3_R")}};
	for (int32 i = 0; i < 9; ++i)
	{
		const float Idle = 3.f * FMath::Sin(Clock * 0.8f + i * 0.7f);
		A->SetBone(Finger[0][i], FRotator(-46.f * Grip - Idle, 0, 0));
		A->SetBone(Finger[1][i], FRotator(-30.f * Raised - Idle, 0, 0));
	}
}

void ADHTollkeeper::Legs(UDHVehicleAnimInstance* A, float DeltaTime)
{
	static const FName Thigh[2] = {TEXT("thigh_L"), TEXT("thigh_R")}, Shin[2] = {TEXT("shin_L"), TEXT("shin_R")}, Foot[2] = {TEXT("foot_L"), TEXT("foot_R")}, Cap[2] = {TEXT("kneecap_L"), TEXT("kneecap_R")}, Plate[2] = {TEXT("skirt_L"), TEXT("skirt_R")}, Heel[2] = {TEXT("heel_L"), TEXT("heel_R")};
	static const FName Toes[2][3] = {{TEXT("toe_1_L"), TEXT("toe_2_L"), TEXT("toe_3_L")}, {TEXT("toe_1_R"), TEXT("toe_2_R"), TEXT("toe_3_R")}};
	const FTransform Pelvis = A->DeltaOf(TEXT("pelvis"));
	const float Ease = 1.f - FMath::Exp(-18.f * DeltaTime);
	for (int32 s = 0; s < 2; ++s)
	{
		// the knee cap goes half the way with the shin
		const FTransform T = A->DeltaOf(Thigh[s]);
		const FQuat Knee = T.GetRotation().Inverse() * A->DeltaOf(Shin[s]).GetRotation();
		A->SetBoneQuat(Cap[s], FQuat::Slerp(FQuat::Identity, Knee, 0.5f));
		// the plates over the hips give way to the thighs
		const FVector D0 = A->RestOf(Shin[s]).GetLocation() - A->RestOf(Thigh[s]).GetLocation(), D = Pelvis.InverseTransformVectorNoScale(T.TransformVectorNoScale(D0));
		const float Fore = FMath::RadiansToDegrees(FMath::Atan2(D.X, -D.Z) - FMath::Atan2(D0.X, -D0.Z));
		Skirt[s] += (FMath::Clamp(Fore * 0.8f, -45.f, 60.f) - Skirt[s]) * Ease;
		A->SetBone(Plate[s], FRotator(Skirt[s], 0, (s ? -1.f : 1.f) * 0.06f * FMath::Abs(Skirt[s])));
		// claws: flat on the ground while the heel comes up, hanging and half closed in the air, spread as they reach for the ground
		const FVector Way = A->DeltaOf(Foot[s]).TransformVectorNoScale(FVector::ForwardVector);
		const float Down = FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(Way.Z, -1., 1.)));
		const bool bDown = Gait->IsDown(s);
		const float Want = bDown ? FMath::Clamp(-Down, -12.f, 42.f) : -16.f - 12.f * Aloft;
		Toe[s] += (Want - Toe[s]) * Ease;
		for (const FName& N : Toes[s])
		{
			A->SetBone(N, FRotator(Toe[s], 0, 0));
		}
		A->SetBone(Heel[s], FRotator(FMath::Clamp(-Toe[s] * 0.5f, -10.f, 14.f), 0, 0));
	}
	A->SetBone(TEXT("tasset"), FRotator(FMath::Clamp(0.5f * FMath::Max(Skirt[0], Skirt[1]), 0.f, 30.f), 0, 0));
}

void ADHTollkeeper::Loose(UDHVehicleAnimInstance* A, float DeltaTime)
{
	// ---- what hangs and what sways: the mast bends, the lantern swings, the tail keeps the balance
	Mast.Step(FMath::Clamp(Gain.X * 0.0022f, -9.f, 9.f), 70.f, 4.5f, DeltaTime);
	MastSide.Step(FMath::Clamp(Gain.Y * 0.0022f, -8.f, 8.f), 62.f, 4.5f, DeltaTime);
	Swing.Step(FMath::Clamp(-Gain.X * 0.008f, -42.f, 42.f), 30.f, 2.2f, DeltaTime);
	SwingSide.Step(FMath::Clamp(-Gain.Y * 0.008f, -36.f, 36.f), 30.f, 2.2f, DeltaTime);
	const float Bend = Mast.X + 1.2f * FMath::Sin(Clock * 1.9f) + 2.f * March * FMath::Sin(Step01 * 2.f);
	A->SetBone(TEXT("mast_1"), FRotator(Bend * 0.6f, 0, -MastSide.X * 0.6f));
	A->SetBone(TEXT("mast_2"), FRotator(Bend * 0.8f, 0, -MastSide.X * 0.8f));
	// it hangs straight down whatever the mast does
	const FRotator Up = A->DeltaOf(TEXT("mast_2")).GetRotation().Rotator();
	A->SetBone(TEXT("lantern"), FRotator(-Up.Pitch + Swing.X + 2.f * FMath::Sin(Clock * 1.6f), 0, -Up.Roll + SwingSide.X + 1.5f * FMath::Sin(Clock * 1.25f)));
	A->SetBone(TEXT("beard"), FRotator(FMath::Clamp(Swing.X * 0.3f, -10.f, 10.f), 0, 0));

	const FVector V = WasV;
	TailUp.Step(FMath::Clamp(V.X * 0.0045f + 0.6f * Nod.X, -10.f, 18.f) * (1.f - Dug) + 9.f * Aloft, 44.f, 7.f, DeltaTime);
	TailSide.Step(FMath::Clamp(-V.Y * 0.008f - 0.35f * Twist, -20.f, 20.f) * (1.f - Dug) + 6.f * March * FMath::Sin(Step01 + 0.8f), 36.f, 6.f, DeltaTime);
	static const FName Tail[4] = {TEXT("tail_1"), TEXT("tail_2"), TEXT("tail_3"), TEXT("tail_4")};
	const float Idle = 2.f * FMath::Sin(Clock * 0.7f) * (1.f - Rest);
	for (int32 i = 0; i < 4; ++i)
	{
		// pitched the other way it lifts: nose up is tail down
		A->SetBone(Tail[i], FRotator(-0.30f * TailUp.X + (i == 0 ? 9.f : 3.f) * Dug, 0.28f * TailSide.X + Idle * 0.4f * i, 0));
	}
	A->SetBone(TEXT("spade"), FRotator(-14.f * TailUp.X / 18.f + 6.f * Dug, 0, 0));
	Lamp->SetIntensity(bWrecked ? 0.f : 60.f * (0.94f + 0.06f * FMath::Sin(Clock * 17.f) * FMath::Sin(Clock * 5.3f)));
}

#undef LOCTEXT_NAMESPACE
