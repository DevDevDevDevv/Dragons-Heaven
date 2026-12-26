#include "DHCastellan.h"

#include "Components/SkeletalMeshComponent.h"
#include "DHBlast.h"
#include "DHHealthComponent.h"
#include "DHKeys.h"
#include "DHMechDuel.h"
#include "DHMechExecution.h"
#include "DHMechBrain.h"
#include "DHSwordHands.inl"
#include "DHVehicleAnimInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"

#define LOCTEXT_NAMESPACE "DHMech"

ADHCastellan::ADHCastellan()
{
	DisplayName = LOCTEXT("Castellan", "Castellan");
	Shape(240.f, 520.f);
	Health->MaxHealth = 5400.f;
	Health->Armour = 7.f;
	MarchSpeed = 1150.f;
	MarchAccel = 2400.f;
	Brake = 2700.f;
	BoostSpeed = 4100.f;
	BoostAccel = 7600.f;
	BoostKick = 1100.f;
	BoostCost = 5.5f;
	DodgeSpeed = 5800.f;
	DodgeTime = 0.25f;
	DodgeRest = 0.42f;
	DodgeCost = 8.f;
	JumpSpeed = 2300.f;
	JumpWind = 0.16f;
	ClimbSpeed = 1500.f;
	HoverThrust = 4600.f;
	HoverCost = 9.f;
	HoverCeiling = 3200.f;
	AirGrip = 0.55f;
	EnergyRegen = 37.f;
	TurnRate = 165.f;
	TurnAccel = 900.f;
	AimRate = 240.f;
	TwistLimit = 60.f;
	Heft = 1.15f;
	Footing = 1.7f;
	Cooling = 12.f;
	GetCharacterMovement()->GravityScale = 2.1f;
	BoardDistance = 850.f;
	ArmLength = 1750.f;
	ArmOffset = FVector(0, 760.f, 420.f);

	Gait->BodyBone = TEXT("pelvis");
	Leg(TEXT("thigh_L"), TEXT("shin_L"), TEXT("foot_L"), 0.f);
	Leg(TEXT("thigh_R"), TEXT("shin_R"), TEXT("foot_R"), 0.5f);
	Gait->Stride = 320.f;
	Gait->RunStride = 480.f;
	Gait->WalkDuty = 0.62f;
	Gait->RunDuty = 0.50f;
	Gait->FullPace = 1150.f;
	Gait->StepHeight = 95.f;
	Gait->Bob = 13.f;
	Gait->Sway = 0.20f;
	Gait->Tuck = 120.f;
	Gait->Lunge = 150.f;
	Gait->MaxSink = 150.f;

	Jet(TEXT("jet_L"), FVector(-0.53f, -0.085f, -0.85f), 115.f);
	Jet(TEXT("jet_R"), FVector(-0.53f, 0.085f, -0.85f), 115.f);

	Guns = Arms<UDHMechCannon>(TEXT("Guns"), EDHMechWeaponSlot::Main);
	Guns->Title = LOCTEXT("CastellanGuns", "Shoulder cannons");
	Guns->Muzzles = {TEXT("muzzle_L"), TEXT("muzzle_R")};
	Guns->Facing = FVector(0.866f, 0, 0.5f);
	Guns->Tier = EDHBlastTier::Shell;
	Guns->Direct = 230.f;
	Guns->Interval = 0.95f;
	Guns->Magazine = 12;
	Guns->ReloadTime = 3.6f;
	Guns->ShellSpeed = 32000.f;
	Guns->ShellGravity = 0.7f;
	Guns->HeatPerShot = 9.f;
	Guns->Kick = 120.f;
	Guns->Heavy = 0.35f;
	Guns->Stroke = 55.f;
	Guns->StrokeTime = 0.75f;
	Guns->FarRange = 16000.f;

	Twins = Arms<UDHMechCannon>(TEXT("Twins"), EDHMechWeaponSlot::Second);
	Twins->Title = LOCTEXT("CastellanTwins", "Forearm guns");
	Twins->Muzzles = {TEXT("agun_1"), TEXT("agun_2")};
	Twins->Facing = DHArmGunWay;
	Twins->Tier = EDHBlastTier::Burst;
	Twins->bStream = true;
	Twins->Direct = 32.f;
	Twins->Interval = 0.11f;
	Twins->Magazine = 80;
	Twins->ReloadTime = 2.8f;
	Twins->ShellSpeed = 40000.f;
	Twins->ShellGravity = 0.5f;
	Twins->Spread = 0.5f;
	Twins->HeatPerShot = 1.4f;
	Twins->Kick = 6.f;
	Twins->Heavy = 0.04f;
	Twins->Stroke = 0.f;
	Twins->NearRange = 1900.f;
	Twins->FarRange = 9000.f;

	Rockets = Arms<UDHMechMissiles>(TEXT("Rockets"), EDHMechWeaponSlot::Missiles);
	Rockets->Title = LOCTEXT("CastellanRockets", "Rocket pod");
	Rockets->Muzzles = {TEXT("rkt_1"), TEXT("rkt_7"), TEXT("rkt_4"), TEXT("rkt_6"), TEXT("rkt_3"), TEXT("rkt_5"), TEXT("rkt_2"), TEXT("rkt_8")};
	Rockets->Facing = FVector(0.622f, 0, 0.783f);
	Rockets->Salvo = 8;
	Rockets->Gap = 0.09f;
	Rockets->ReloadTime = 8.5f;
	Rockets->LaunchSpeed = 3400.f;
	Rockets->TopSpeed = 11000.f;
	Rockets->Turn = 105.f;
	Rockets->Direct = 80.f;

	Sword = Arms<UDHMechSword>(TEXT("Sword"), EDHMechWeaponSlot::Melee);
	Sword->Title = LOCTEXT("CastellanSword", "Sword");

	DragonBone = TEXT("chest");
	DragonAt = FVector(-40, -330, 880);
	DragonScale = 0.9f;

	FDHMechTactics& T = Brain->Tactics;
	T.Near = 0.f;
	T.Far = 2500.f;
	T.Circle = 0.55f;
	T.Boost = 0.45f;
	T.Dodge = 0.5f;
	T.Leap = 0.10f;
	T.Retreat = 0.16f;
	T.Patience = 1.f;
	T.Wander = 230.f;
	T.Guard = 0.6f;
}

FText ADHCastellan::Hint() const
{
	return FText::Format(LOCTEXT("CastellanKeys", "{0} strike, hold it for the great blow, at speed a thrust    {1} guard behind the shield"), FDHKeys::Label(EDHAct::MechMelee), FDHKeys::Label(EDHAct::MechGuard));
}

void ADHCastellan::BeginPlay()
{
	Super::BeginPlay();
	Hatch = Rest;
	const int32 Slot = GetMesh()->GetMaterialSlotNames().IndexOfByPredicate([](const FName& N) { return N.ToString().Contains(TEXT("Heat")); });
	if (Slot != INDEX_NONE)
	{
		Heater = GetMesh()->CreateDynamicMaterialInstance(Slot);
	}
}

bool ADHCastellan::Allows(EDHMechWeaponSlot Slot) const
{
	switch (Slot)
	{
	case EDHMechWeaponSlot::Main: return !Sword->IsStriking();
	case EDHMechWeaponSlot::Second: return !Sword->IsDrawn() && Level > 0.6f;
	default: return true;
	}
}

float ADHCastellan::Pace() const
{
	return 1.f;		// what guard and raised blade cost is the same for every machine: UDHMechDuel::Pace
}

float ADHCastellan::Ward(float Damage, const FVector& Way)
{
	const FVector Face = WayOf(TEXT("chest"), FVector::ForwardVector);
	if (!Sword->IsGuarding() || (-Way.GetSafeNormal2D() | Face.GetSafeNormal2D()) < 0.34f)
	{
		return 1.f;
	}
	Drain(FMath::Min(Damage * 0.01f * Sword->WardPrice, 22.f));
	if (Damage > 50.f && SinceWard > 0.12f)
	{
		SinceWard = 0.f;
		const FVector P = PlaceOf(TEXT("shield")) + Face * 90.f;
		if (UNiagaraSystem* N = FDHStock::Fx(TEXT("NS_DH_Clash")))
		{
			UNiagaraFunctionLibrary::SpawnSystemAtLocation(GetWorld(), N, P, Face.Rotation(), FVector::OneVector, true, true, ENCPoolMethod::AutoRelease);
		}
		FDHStock::Play(this, TEXT("SW_DH_Clash"), P, FMath::Clamp(0.4f + Damage / 700.f, 0.4f, 1.f), 1.15f, 16000.f);
	}
	return Sword->WardShare;
}

void ADHCastellan::Carry(FVector& Offset, FRotator& Turn, float DeltaTime)
{
	const FDHSwordPose& K = Sword->Pose();
	Offset.X += K.V[FDHSwordPose::Hip];
	Offset.Z += K.V[FDHSwordPose::Hip + 1];
	Turn.Yaw += K.V[FDHSwordPose::Hip + 2];
	Turn.Pitch += K.V[FDHSwordPose::Hip + 3];
}

/** Moves a bone and all it carries by D, given in the mesh, wherever its parent has gone. */
static void DHPut(UDHVehicleAnimInstance* A, FName Bone, const FTransform& D)
{
	const FTransform M = D * A->DeltaOf(A->ParentOf(Bone)).Inverse();
	const FVector H = A->RestOf(Bone).GetLocation();
	A->SetBoneQuat(Bone, M.GetRotation(), M.GetLocation() - H + M.GetRotation().RotateVector(H));
}

static FQuat DHBasis(const FVector& Along, const FVector& Beside)
{
	return FRotationMatrix::MakeFromXY(Along, Beside).ToQuat();
}

// left and right
static const FName DHUpper[2] = {TEXT("upperarm_L"), TEXT("upperarm_R")}, DHFore[2] = {TEXT("forearm_L"), TEXT("forearm_R")}, DHPalm[2] = {TEXT("hand_L"), TEXT("hand_R")}, DHCap[2] = {TEXT("pauldron_L"), TEXT("pauldron_R")};

/** Names that only differ by a number, made once. */
static TArray<FName> DHNames(std::initializer_list<const TCHAR*> Stems, int32 Count, const TCHAR* End)
{
	TArray<FName> Out;
	for (const TCHAR* S : Stems)
	{
		for (int32 i = 1; i <= Count; ++i)
		{
			Out.Add(*FString::Printf(TEXT("%s_%d%s"), S, i, End));
		}
	}
	return Out;
}

void ADHCastellan::Limb(UDHVehicleAnimInstance* A, int32 Side, const FVector& Wrist, const FVector& Pole, const FVector& Along, const FVector& Down, float Grasp)
{
	const FVector S = A->RestOf(DHUpper[Side]).GetLocation(), E = A->RestOf(DHFore[Side]).GetLocation(), W = A->RestOf(DHPalm[Side]).GetLocation();
	const double a = (E - S).Size(), b = (W - E).Size(), d = FMath::Clamp((Wrist - S).Size(), FMath::Abs(a - b) + 1.0, (a + b) * 0.998);
	const FVector Was = (W - S).GetSafeNormal(), Now = (Wrist - S).GetSafeNormal(UE_SMALL_NUMBER, Was);
	const FVector Bend0 = ((E - S) - Was * ((E - S) | Was)).GetSafeNormal(), Bend = (Pole - Now * (Pole | Now)).GetSafeNormal(UE_SMALL_NUMBER, Bend0);
	const double X = (a * a + d * d - b * b) / (2.0 * d), Off = FMath::Sqrt(FMath::Max(a * a - X * X, 0.0));
	const FVector E1 = S + Now * X + Bend * Off, W1 = S + Now * d;
	const FQuat Up = DHBasis(E1 - S, Bend) * DHBasis(E - S, Bend0).Inverse(), Low = DHBasis(W1 - E1, Bend) * DHBasis(W - E, Bend0).Inverse();
	A->SetBoneQuat(DHUpper[Side], Up);
	A->SetBoneQuat(DHFore[Side], Up.Inverse() * Low);
	const FQuat Hold = DHBasis(Along, Down) * DHBasis(DHHandAlong[Side], DHHandDown[Side]).Inverse();
	const float G = FMath::Clamp(Grasp, 0.f, 1.f);
	A->SetBoneQuat(DHPalm[Side], Low.Inverse() * FQuat::Slerp(Low, Hold, G));
	// the shoulder plate gives way as the arm goes up
	const float High = FMath::Clamp(((E1 - S).GetSafeNormal().Z + 0.85f) / 1.5f, 0.f, 1.f);
	A->SetBone(DHCap[Side], FRotator(0, 0, (Side ? -15.f : 15.f) * High));
	static const TArray<FName> Fingers[2] = {DHNames({TEXT("finger1"), TEXT("finger2"), TEXT("finger3"), TEXT("finger4"), TEXT("thumb")}, 3, TEXT("_L")), DHNames({TEXT("finger1"), TEXT("finger2"), TEXT("finger3"), TEXT("finger4"), TEXT("thumb")}, 3, TEXT("_R"))};
	for (int32 i = 0; i < Fingers[Side].Num(); ++i)
	{
		A->SetBoneQuat(Fingers[Side][i], FQuat(DHHandCurl[Side], FMath::DegreesToRadians(DHFingerCurl[i / 3][i % 3] * G)));
	}
}

void ADHCastellan::Arms2(UDHVehicleAnimInstance* A, const FTransform& Chest, const FVector& Fist, const FVector& Blade, const FVector& Edge, float DeltaTime)
{
	const FDHSwordPose& K = Sword->Pose();
	const float Breath = 2.f * FMath::Sin(Clock * 1.4f) * (1.f - Rest);
	const bool bShoot = (Order.bSecond || Twins->SinceShot() < 1.1f) && !Sword->IsDrawn() && Rest < 0.4f && !bWrecked;
	Level = FMath::FInterpConstantTo(Level, bShoot ? 1.f : 0.f, DeltaTime, bShoot ? 5.f : 2.2f);
	if (Order.bSecond && !bWrecked)
	{
		// the hand is wanted for something else
		Sword->PutAway();
	}
	const FTransform Here = GetMesh()->GetComponentTransform();
	for (int32 s = 0; s < 2; ++s)
	{
		const float Out = s ? 1.f : -1.f;
		const FVector S = A->RestOf(DHUpper[s]).GetLocation(), E = A->RestOf(DHFore[s]).GetLocation(), W = A->RestOf(DHPalm[s]).GetLocation();
		// hanging, with the swing of the walk
		const float Go = March * FMath::Sin(Step01 + (s ? 0.f : UE_PI));
		FVector Goal = W + FVector(42.f * Go - (bBoosting ? 46.f : 0.f), bBoosting ? Out * 26.f : 0.f, 10.f * FMath::Abs(Go) + Breath), Bow(-1.f, Out * 0.25f, -0.1f);
		if (s)
		{
			// the forearm guns: the elbow is lifted a little ahead, the forearm lies along the line of fire
			const float Aimed = FMath::SmoothStep(0.f, 1.f, Level);
			if (Aimed > 0.f)
			{
				FRotator D = Chest.InverseTransformVectorNoScale(Here.InverseTransformVectorNoScale(AimPoint - Here.TransformPosition(Chest.TransformPosition(E)))).Rotation();
				D = FRotator(FMath::Clamp(D.Pitch, -50., 55.), FMath::Clamp(D.Yaw, -24., 60.), 0);
				const FVector Hang = FVector(0.18f, 0.30f, -0.93f).GetSafeNormal();
				// it shivers with every round
				Goal = FMath::Lerp(Goal, S + Hang * (E - S).Size() + D.Vector() * ((W - E).Size() - (Twins->SinceShot() < 0.05f ? 5. : 0.)), Aimed);
				Bow = FMath::Lerp(Bow, Hang, Aimed);
			}
		}
		else
		{
			const float Ruled = FMath::Clamp(K.V[FDHSwordPose::Left], 0.f, 1.f);
			Goal = FMath::Lerp(Goal, K.At(FDHSwordPose::L) + FVector(0, 0, Breath), Ruled);
			Bow = FMath::Lerp(Bow, K.At(FDHSwordPose::Pole), Ruled);
			if (ShoveMuch > 0.f)
			{
				// the palm lands, not the wrist
				const FVector Palm = ShoveAt - (ShoveAt - S).GetSafeNormal() * 75.;
				Goal += (Palm - Goal) * ShoveMuch;
				const double Span = (E - S).Size() + (W - E).Size(), Far = (Palm - S).Size();
				if (FDHExecution* Pair = Duel->Ending.Get(); Pair && ShoveMuch > 0.15f)
				{
					Pair->Short(false, Far - Span * Pair->Stretch(false), DeltaTime * (1.f + ShoveMuch));
					if (ShoveMuch > 0.98f && Far - Span > Pair->Gaps[0])
					{
						Pair->Gaps[0] = static_cast<float>(Far - Span);
						Pair->GapsAt[0] = Pair->At01();
					}
				}
			}
		}
		const float Grasp = FMath::Clamp(K.V[s ? FDHSwordPose::Hand : FDHSwordPose::Two], 0.f, 1.f);
		const FQuat Hold = DHBasis(Blade, Edge) * DHBasis(DHHandAlong[s], DHHandDown[s]).Inverse();
		const FVector OnGrip = Fist + Blade * (s ? 0.f : DHSwordLeft) - Hold.RotateVector(DHHandGrip[s] - W);
		Limb(A, s, FMath::Lerp(Goal, OnGrip, Grasp), FMath::Lerp(Bow, FVector(-0.35f, Out * 0.8f, -0.75f), Grasp), Blade, Edge, Grasp);
	}
}

void ADHCastellan::Cannons(UDHVehicleAnimInstance* A, float DeltaTime)
{
	const FVector Bore = Guns->Facing.GetSafeNormal();
	// thrown up out of the way of the blade
	const bool bClear = Sword->IsStriking();
	const FVector High = A->DeltaOf(TEXT("chest")).TransformVectorNoScale(FRotator(44.f, 0, 0).Vector());
	const int32 Last = Guns->GetCount() - 1;
	static const FName Ring[2] = {TEXT("gun_yaw_L"), TEXT("gun_yaw_R")}, Tube[2] = {TEXT("gun_L"), TEXT("gun_R")}, Slide[2] = {TEXT("gun_recoil_L"), TEXT("gun_recoil_R")}, Drum[2] = {TEXT("drum_L"), TEXT("drum_R")};
	for (int32 s = 0; s < 2; ++s)
	{
		Track(A, Ring[s], FVector::ForwardVector, 0.f, 0.f, 34.f, AimRate, DeltaTime, bClear ? &High : nullptr);
		Track(A, Tube[s], Guns->Facing, 14.f, -44.f, 0.f, AimRate, DeltaTime, bClear ? &High : nullptr);
		const bool bMine = Last >= 0 && Last % 2 == s;
		A->SetBone(Slide[s], FRotator::ZeroRotator, bMine ? -Bore * Guns->GetStroke() : FVector::ZeroVector);
		// each drum brings the next shell round once its own barrel is home
		const int32 Fired = (Guns->GetCount() + (s ? 0 : 1)) / 2 - (bMine && Guns->SinceShot() < 0.4f ? 1 : 0);
		Drums[s] = FMath::FInterpConstantTo(Drums[s], Fired * 60.f, DeltaTime, 150.f);
		A->SetBoneQuat(Drum[s], FQuat(Bore, FMath::DegreesToRadians(FMath::Fmod(Drums[s], 360.f))));
	}
}

void ADHCastellan::Skirts(UDHVehicleAnimInstance* A, float DeltaTime)
{
	static const FName Thigh[2] = {TEXT("thigh_L"), TEXT("thigh_R")}, Shin[2] = {TEXT("shin_L"), TEXT("shin_R")};
	static const FName Plate[6] = {TEXT("skirt_f_L"), TEXT("skirt_s_L"), TEXT("skirt_r_L"), TEXT("skirt_f_R"), TEXT("skirt_s_R"), TEXT("skirt_r_R")};
	const FTransform Pelvis = A->DeltaOf(TEXT("pelvis"));
	const float Ease = 1.f - FMath::Exp(-16.f * DeltaTime);
	for (int32 s = 0; s < 2; ++s)
	{
		// how far the thigh has gone forward and outward from where it hangs
		const FVector D0 = A->RestOf(Shin[s]).GetLocation() - A->RestOf(Thigh[s]).GetLocation(), D = Pelvis.InverseTransformVectorNoScale(A->DeltaOf(Thigh[s]).TransformVectorNoScale(D0));
		const float Fore = FMath::RadiansToDegrees(FMath::Atan2(D.X, -D.Z) - FMath::Atan2(D0.X, -D0.Z));
		const float Spread = FMath::RadiansToDegrees(FMath::Atan2(D.Y, -D.Z) - FMath::Atan2(D0.Y, -D0.Z)) * (s ? 1.f : -1.f);
		const FRotator Want[3] = {FRotator(FMath::Clamp(Fore * 0.95f, 0.f, 75.f), 0, 0), FRotator(0, 0, (s ? -1.f : 1.f) * FMath::Clamp(Spread + 0.10f * FMath::Abs(Fore), 0.f, 40.f)), FRotator(FMath::Clamp(Fore * 0.8f, -55.f, 0.f), 0, 0)};
		for (int32 i = 0; i < 3; ++i)
		{
			FRotator& R = Aside[s * 3 + i];
			R += (Want[i] - R) * Ease;
			A->SetBone(Plate[s * 3 + i], R);
		}
	}
}

void ADHCastellan::Door(UDHVehicleAnimInstance* A, float DeltaTime)
{
	// nobody aboard: the chest stands open and the stirrup hangs down; it closes behind the pilot
	const bool bOpen = !GetController() && !bAIEnabled && !bArriving && !bWrecked;
	Hatch = FMath::FInterpConstantTo(Hatch, bOpen ? 1.f : 0.f, DeltaTime, bOpen ? 0.55f : 0.75f);
	A->SetBone(TEXT("hatch_up"), FRotator(57.f * FMath::SmoothStep(0.f, 0.7f, Hatch), 0, 0));
	A->SetBone(TEXT("hatch_lo"), FRotator(-62.f * FMath::SmoothStep(0.1f, 0.85f, Hatch), 0, 0));
	A->SetBone(TEXT("reel"), FRotator(DHReelTurn * FMath::SmoothStep(0.35f, 0.75f, Hatch), 0, 0));
	static const TArray<FName> Cable = DHNames({TEXT("cable")}, 13, TEXT(""));
	const FVector Out = DHCableRun * FMath::SmoothStep(0.45f, 1.f, Hatch);
	for (const FName& N : Cable)
	{
		A->SetBone(N, FRotator::ZeroRotator, Out);
	}
}

void ADHCastellan::Cover(float DeltaTime)
{
	SmokeRest = FMath::Max(SmokeRest - DeltaTime, 0.f);
	SmokeLeft = FMath::Max(SmokeLeft - DeltaTime, 0.f);
	SinceLook += DeltaTime;
	if (SinceLook < 0.1f || bWrecked || Rest > 0.5f || (SmokeRest > 0.f && SmokeLeft <= 0.f))
	{
		return;
	}
	SinceLook = 0.f;
	UDHBlastSubsystem* B = UDHBlastSubsystem::Get(this);
	const FVector Me = GetActorLocation();
	for (TActorIterator<ADHShot> It(GetWorld()); It; ++It)
	{
		if (!It->IsGuided() || It->GetTarget() != this || FVector::Dist(It->GetActorLocation(), Me) > (SmokeLeft > 0.f ? 3500.f : 5200.f))
		{
			continue;
		}
		if (SmokeLeft <= 0.f)
		{
			SmokeLeft = 3.2f;
			SmokeRest = 18.f;
			FDHStock::Play(this, TEXT("SW_DH_GunMortar"), Me, 0.6f, 1.5f, 9000.f);
			const FVector Toward = (It->GetActorLocation() - Me).GetSafeNormal2D(), Side(-Toward.Y, Toward.X, 0.f);
			static const TArray<FName> Tubes = DHNames({TEXT("smoke")}, 6, TEXT(""));
			for (int32 i = 0; B && i < 6; ++i)
			{
				B->Puff(PlaceOf(Tubes[i]), WayOf(TEXT("pauldron_R"), FVector(0.25f, 0.5f, 0.8f)) * 700.f, 70.f, 0.7f, 0.2f, 60.f, 0.04f * i, 0.f);
				for (int32 k = 0; k < 3; ++k)
				{
					// each bomb opens into a bank of it, between the machine and what is coming
					const FVector At = Me + Toward * FMath::FRandRange(500.f, 1000.f) + Side * ((i - 2.5f) * 260.f + FMath::FRandRange(-120.f, 120.f)) + FVector(0, 0, FMath::FRandRange(-250.f, 450.f));
					B->Puff(At, (Toward + Side * (i - 2.5f) * 0.3f) * 260.f, FMath::FRandRange(260.f, 420.f), FMath::FRandRange(2.8f, 4.4f), 0.f, 50.f, 0.22f + 0.05f * (i + k), 0.f);
				}
			}
		}
		// it has lost its mark and goes on to where it thinks that was
		const float Lost = FMath::FRand() * UE_TWO_PI;
		It->Blind(Me + FVector(FMath::Cos(Lost), FMath::Sin(Lost), 0.f) * FMath::FRandRange(900.f, 1900.f) - FVector(0, 0, GetSimpleCollisionHalfHeight()));
	}
}

void ADHCastellan::Pose(UDHVehicleAnimInstance* A, float DeltaTime)
{
	const FDHSwordPose& K = Sword->Pose();
	const FVector V = GetMesh()->GetComponentTransform().InverseTransformVectorNoScale(GetVelocity());
	const float Breath = FMath::Sin(Clock * 1.4f) * (1.f - Rest);
	March = GetCharacterMovement()->IsMovingOnGround() && !bBoosting ? FMath::Clamp(V.Size2D() / FMath::Max(MarchSpeed, 1.f), 0.f, 1.f) : 0.f;
	Step01 = Gait->GetPhase() * UE_TWO_PI;
	SinceWard += DeltaTime;
	A->SetBone(TEXT("waist"), FRotator(0, Twist * 0.3f, 0));
	const FVector Bent = Duel->GetEnding() && !Duel->GetEnding()->IsBy(Duel) ? Duel->GetEnding()->Trunk() : FVector::ZeroVector;
	A->SetBone(TEXT("chest"), FRotator(Bent.X, Bent.Y, Bent.Z) + FRotator(K.V[FDHSwordPose::Chest + 1] + 0.5f * Breath - FMath::Clamp(Nod.X, -10.f, 10.f) * 0.25f, Twist * 0.7f + K.V[FDHSwordPose::Chest] + 5.f * March * FMath::Sin(Step01), K.V[FDHSwordPose::Chest + 2]));
	Track(A, TEXT("neck"), FVector::ForwardVector, 6.f, -8.f, 26.f, 200.f, DeltaTime);
	Track(A, TEXT("head"), FVector::ForwardVector, 14.f, -20.f, 34.f, 300.f, DeltaTime);
	Cannons(A, DeltaTime);
	Skirts(A, DeltaTime);
	Door(A, DeltaTime);
	Cover(DeltaTime);

	// ---- the sword: in its rack, in the hand, or on the way from one to the other. All in the frame of the chest
	const FTransform C = A->DeltaOf(TEXT("chest"));
	A->SetBone(TEXT("rack"), FRotator(0, K.V[FDHSwordPose::Swing], 0));
	const float InRack = FMath::Clamp(K.V[FDHSwordPose::Rack], 0.f, 1.f), InHand = FMath::Clamp(K.V[FDHSwordPose::Hand], 0.f, 1.f);
	Latch = FMath::FInterpConstantTo(Latch, InRack < 0.98f || (InHand > 0.55f && Sword->IsDrawn()) ? 1.f : 0.f, DeltaTime, 6.f);
	A->SetBone(TEXT("latch_1"), FRotator(0, 0, -80.f * Latch));
	A->SetBone(TEXT("latch_2"), FRotator(0, 0, -80.f * Latch));
	const FTransform Rk = A->DeltaOf(TEXT("rack")) * C.Inverse();
	const FQuat Sq = FQuat::Slerp(K.Turn(), Rk.GetRotation(), InRack);
	const FVector Bob(0, 0, 7.f * March * FMath::Sin(Step01 * 2.f) + 2.f * Breath);
	FVector Fist = FMath::Lerp(K.At(FDHSwordPose::P) + Bob, Rk.TransformPosition(DHSwordFist), InRack);
	FVector LockAt;
	ShoveMuch = 0.f;
	const FDHExecution* Last = Duel->GetEnding();
	const bool bEnds = Last && Last->IsBy(Duel) && Sword->IsEnding();
	float Locked = 0.f;
	if (bEnds && Last->Holds(false, LockAt, Locked))
	{
		// the left hand has hold of the other one
		ShoveMuch = Locked;
		ShoveAt = C.InverseTransformPosition(GetMesh()->GetComponentTransform().InverseTransformPosition(LockAt));
	}
	if (bEnds && Last->Holds(true, LockAt, Locked))
	{
		// the blade goes through the wound and nowhere else, however either of them leans
		const FVector To = C.InverseTransformPosition(GetMesh()->GetComponentTransform().InverseTransformPosition(LockAt)), Along = Sq.RotateVector(DHSwordWay);
		const double In = (To - Fist) | Along;
		Fist += (To - (Fist + Along * In)).GetClampedToMaxSize(280.) * Locked;
		if (Locked > 0.6f)
		{
			FDHExecution* Pair = Duel->Ending.Get();
			Pair->Short(true, In - Last->Stretch(true) * 326., DeltaTime);
			Pair->Gaps[1] = Locked > 0.98f ? FMath::Max(Pair->Gaps[1], static_cast<float>((To - Fist - Along * In).Size())) : Pair->Gaps[1];
		}
	}
	else if (!bEnds && Duel->LockedAt(LockAt, Locked) && Locked > 0.f)
	{
		// the blade really lies in the place where the two are locked, however the balance goes
		const FVector To = C.InverseTransformPosition(GetMesh()->GetComponentTransform().InverseTransformPosition(LockAt)), Along = Sq.RotateVector(DHSwordWay);
		const FVector Steel = Fist + Along * FMath::Clamp((To - Fist) | Along, 230., 620.);
		Fist += (To - Steel).GetClampedToMaxSize(170.) * Locked * InHand;
	}
	DHPut(A, TEXT("sword"), FTransform(Sq, Fist - Sq.RotateVector(DHSwordFist)) * C);
	Arms2(A, C, Fist, Sq.RotateVector(DHSwordWay), Sq.RotateVector(DHSwordEdge), DeltaTime);
	if (bWrecked)
	{
		Sword->Drop();
	}
	if (Heater)
	{
		Heater->SetScalarParameterValue(TEXT("Glow"), bWrecked ? 0.f : Sword->GetGlow());
	}

	// ---- the thrusters turn to where they push, the vanes trim
	Tilt = FMath::FInterpTo(Tilt, bHovering ? 22.f : bBoosting ? -38.f * FMath::Clamp(V.X / BoostSpeed, -0.6f, 1.f) : 0.f, DeltaTime, 9.f);
	const float Slew = FMath::Clamp(V.Y * 0.005f, -18.f, 18.f) * FMath::Min(Burn, 1.f);
	A->SetBone(TEXT("nozzle_L"), FRotator(Tilt, 0, -Slew));
	A->SetBone(TEXT("nozzle_R"), FRotator(Tilt, 0, -Slew));
	const float Trim = FMath::Clamp(V.Z * 0.006f - V.X * 0.003f, -14.f, 14.f) + 1.2f * FMath::Sin(Clock * 2.6f) * FMath::Min(March + Burn, 1.f);
	A->SetBone(TEXT("vane_L"), FRotator(Trim, 0, 0));
	A->SetBone(TEXT("vane_R"), FRotator(Trim, 0, 0));
}

#undef LOCTEXT_NAMESPACE
