#include "DHMech.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/SkeletalMeshComponent.h"
#include "DHAvocet.h"
#include "DHBlast.h"
#include "DHCombatDraw.h"
#include "DHCombatTypes.h"
#include "DHCoverComponent.h"
#include "DHDragonsFire.h"
#include "DHEngine.h"
#include "DHHealthComponent.h"
#include "DHCombatTestSubsystem.h"
#include "DHHoverVehicle.h"
#include "DHKeys.h"
#include "DHMechBrain.h"
#include "DHMechDuel.h"
#include "DHMechExecution.h"
#include "DHMechWeapon.h"
#include "DHSky.h"
#include "DHStreets.h"
#include "DHVehicleAnimInstance.h"
#include "DHVitalsComponent.h"
#include "DHTitleSubsystem.h"
#include "Engine/Canvas.h"
#include "Engine/DamageEvents.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"

ADHMech::ADHMech()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics;
	AutoPossessAI = EAutoPossessAI::Disabled;
	bReplicates = true;

	UCapsuleComponent* C = GetCapsuleComponent();
	C->InitCapsuleSize(220.f, 340.f);
	C->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	// guns of every size find their mark on this channel
	C->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	C->CanCharacterStepUpOn = ECB_No;

	USkeletalMeshComponent* M = GetMesh();
	M->SetRelativeLocation(FVector(0, 0, -340.f));
	M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	M->SetAnimInstanceClass(UDHVehicleAnimInstance::StaticClass());
	M->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	M->bComponentUseFixedSkelBounds = true;
	M->BoundsScale = 1.6f;
	// the paint pass outlines machines by this mark
	M->SetRenderCustomDepth(true);
	M->SetCustomDepthStencilValue(2);

	bUseControllerRotationYaw = false;
	UCharacterMovementComponent* Mv = GetCharacterMovement();
	Mv->bOrientRotationToMovement = false;
	Mv->bRunPhysicsWithNoController = true;
	Mv->Mass = 60000.f;
	Mv->GravityScale = 1.9f;
	Mv->MaxStepHeight = 130.f;
	Mv->SetWalkableFloorAngle(52.f);
	Mv->BrakingFrictionFactor = 0.6f;
	Mv->FallingLateralFriction = 0.35f;
	Mv->bCanWalkOffLedges = true;
	Mv->bEnablePhysicsInteraction = false;
	Mv->SetCrouchedHalfHeight(300.f);

	Gait = CreateDefaultSubobject<UDHGaitComponent>(TEXT("Gait"));
	Health = CreateDefaultSubobject<UDHHealthComponent>(TEXT("Health"));
	Health->MaxHealth = 4000.f;
	Health->Armour = 5.f;
	Brain = CreateDefaultSubobject<UDHMechBrain>(TEXT("Brain"));
	Duel = CreateDefaultSubobject<UDHMechDuel>(TEXT("Duel"));

	Arm = CreateDefaultSubobject<USpringArmComponent>(TEXT("Arm"));
	Arm->SetupAttachment(RootComponent);
	Arm->bUsePawnControlRotation = true;
	Arm->bEnableCameraLag = true;
	Arm->CameraLagSpeed = 7.f;
	Arm->CameraLagMaxDistance = 420.f;
	// the view turns with the hand at once: a view that trails behind it cannot be aimed
	Arm->bEnableCameraRotationLag = false;
	Arm->ProbeSize = 40.f;
	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(Arm, USpringArmComponent::SocketName);
}

void ADHMech::Shape(float Radius, float HalfHeight)
{
	GetCapsuleComponent()->InitCapsuleSize(Radius, HalfHeight);
	GetMesh()->SetRelativeLocation(FVector(0, 0, -HalfHeight));
}

void ADHMech::Leg(FName Thigh, FName Shin, FName Foot, float Phase, FName Meta)
{
	FDHLegDef& L = Gait->Legs.AddDefaulted_GetRef();
	L.Thigh = Thigh;
	L.Shin = Shin;
	L.Foot = Foot;
	L.Meta = Meta;
	L.Phase = Phase;
}

void ADHMech::Jet(FName Bone, const FVector& Way, float Size, bool bIdles, const FVector& Beside)
{
	FDHJetDef& J = JetDefs.AddDefaulted_GetRef();
	J.Bone = Bone;
	J.Way = Way;
	J.Size = Size;
	J.bIdles = bIdles;
	J.Beside = Beside;
}

UDHVehicleAnimInstance* ADHMech::Anim() const
{
	return Cast<UDHVehicleAnimInstance>(GetMesh()->GetAnimInstance());
}

FVector ADHMech::PlaceOf(FName Bone, const FVector& Beside) const
{
	const UDHVehicleAnimInstance* A = Anim();
	return A ? GetMesh()->GetComponentTransform().TransformPosition(A->DeltaOf(Bone).TransformPosition(A->RestOf(Bone).GetLocation() + Beside)) : GetActorLocation();
}

FVector ADHMech::WayOf(FName Bone, const FVector& Way) const
{
	const UDHVehicleAnimInstance* A = Anim();
	return A ? GetMesh()->GetComponentTransform().TransformVectorNoScale(A->DeltaOf(Bone).TransformVectorNoScale(Way)) : GetActorForwardVector();
}

FRotator ADHMech::Aim(UDHVehicleAnimInstance* A, FName Bone, const FVector* Way) const
{
	const FVector D = Way ? *Way : GetMesh()->GetComponentTransform().InverseTransformVectorNoScale(AimPoint - PlaceOf(Bone));
	return A->DeltaOf(A->ParentOf(Bone)).InverseTransformVectorNoScale(D).Rotation();
}

void ADHMech::Track(UDHVehicleAnimInstance* A, FName Bone, const FVector& Facing, float MostUp, float MostDown, float MostAside, float Rate, float DeltaTime, const FVector* Way)
{
	FRotator Want = Aim(A, Bone, Way) - Facing.Rotation();
	Want.Normalize();
	const float On = bWrecked ? 0.f : 1.f - Rest;
	FRotator& R = Turned.FindOrAdd(Bone);
	const float P = FMath::Clamp(Want.Pitch, MostDown, MostUp) * On + (bWrecked ? MostDown * 0.8f : 0.f), Y = FMath::Clamp(Want.Yaw, -MostAside, MostAside) * On;
	const float Step = Rate * DeltaTime, Ease = 1.f - FMath::Exp(-14.f * DeltaTime);
	R.Pitch += FMath::Clamp((P - R.Pitch) * Ease, -Step, Step);
	R.Yaw += FMath::Clamp((Y - R.Yaw) * Ease, -Step, Step);
	R.Roll = 0.f;
	A->SetBone(Bone, R);
}

void ADHMech::Reach(UDHVehicleAnimInstance* A, FName Upper, FName Lower, const FVector& End, const FVector& Target)
{
	const FTransform P = A->DeltaOf(A->ParentOf(Upper));
	const FVector H = A->RestOf(Upper).GetLocation(), K = A->RestOf(Lower).GetLocation(), T = P.InverseTransformPosition(Target);
	const double a = (K - H).Size(), b = (End - K).Size(), d = FMath::Clamp((T - H).Size(), FMath::Abs(a - b) + 1.0, a + b - 0.5);
	const FVector Was = (End - H).GetSafeNormal(), Now = (T - H).GetSafeNormal();
	const FVector Bend0 = ((K - H) - Was * ((K - H) | Was)).GetSafeNormal(), Bend = FQuat::FindBetweenNormals(Was, Now).RotateVector(Bend0);
	const double Along = (a * a + d * d - b * b) / (2.0 * d), Off = FMath::Sqrt(FMath::Max(a * a - Along * Along, 0.0));
	const FVector K1 = H + Now * Along + Bend * Off;
	const auto Basis = [](const FVector& Dir, const FVector& Side) { return FRotationMatrix::MakeFromXY(Dir, Side).ToQuat(); };
	const FQuat Up = Basis(K1 - H, Bend) * Basis(K - H, Bend0).Inverse(), Low = Basis(H + Now * d - K1, Bend) * Basis(End - K, Bend0).Inverse();
	A->SetBoneQuat(Upper, Up);
	A->SetBoneQuat(Lower, Up.Inverse() * Low);
}

void ADHMech::BeginPlay()
{
	Super::BeginPlay();
	FDHFeel::Apply(this);
	// it is posed after the physics, its mesh by itself before: drawn one picture late, the feet went along with the body by a picture's way
	GetMesh()->AddTickPrerequisiteActor(this);
	Health->OnDestroyed.AddDynamic(this, &ADHMech::Wreck);
	Gait->OnFootfall.AddUObject(this, &ADHMech::Footfall);
	HudHandle = AHUD::OnHUDPostRender.AddUObject(this, &ADHMech::OnHud);
	AimPoint = GetActorLocation() + GetActorForwardVector() * 20000.f;
	Energy = MaxEnergy;
	LastYaw = GetActorRotation().Yaw;
	Arm->TargetArmLength = ArmNow = ArmLength;
	Arm->SocketOffset = ArmOffset;
	Camera->SetFieldOfView(FieldOfView);
	Rest = GetController() || bAIEnabled ? 0.f : 1.f;
	Knees.X = 0.f;
	GetCharacterMovement()->DisableMovement();
	if (UDHVehicleAnimInstance* A = Anim())
	{
		A->FindCylinders();
	}
	Engines = UDHEngineComponent::Fit(this, FName(*GetClass()->GetDefaultObject<ADHMech>()->DisplayName.BuildSourceString()), GetMesh());
	if (UNiagaraSystem* N = FDHStock::Fx(TEXT("NS_DH_MechWake")))
	{
		for (int32 i = 0; i < Gait->Legs.Num(); ++i)
		{
			UNiagaraComponent* C = UNiagaraFunctionLibrary::SpawnSystemAttached(N, RootComponent, NAME_None, FVector::ZeroVector, FRotator::ZeroRotator, EAttachLocation::KeepRelativeOffset, false);
			if (C)
			{
				C->SetUsingAbsoluteLocation(true);
				C->SetUsingAbsoluteRotation(true);
				C->SetVariableFloat(TEXT("Rate"), 0.f);
				C->SetVariableFloat(TEXT("GritRate"), 0.f);
			}
			Skids.Add(C);
		}
	}
}

void ADHMech::EndPlay(const EEndPlayReason::Type Reason)
{
	AHUD::OnHUDPostRender.Remove(HudHandle);
	if (Dragon)
	{
		Dragon->Destroy();
		Dragon = nullptr;
	}
	Super::EndPlay(Reason);
}

// ---------------------------------------------------------------------------------------------- every frame
void ADHMech::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Clock += DeltaTime;
	if (!bAwake)
	{
		// the desert streams in around the player: stay put until there is ground underneath
		FVector P, N;
		if (!FDHStock::Ground(GetWorld(), GetActorLocation(), P, N, 500.f, bArriving ? 25000.f : 8000.f))
		{
			return;
		}
		bAwake = true;
		GetCharacterMovement()->SetMovementMode(MOVE_Falling);
	}
	SinceBoarding += DeltaTime;
	if (bArriving)
	{
		// it falls until the ground is near, then stands on its burners and sinks the rest of the way
		UCharacterMovementComponent* M = GetCharacterMovement();
		AimPoint = GetActorLocation() + GetActorForwardVector() * 20000.f;
		if (M->IsMovingOnGround())
		{
			bArriving = false;
			SinceBoarding = 0.f;
		}
		else
		{
			const double Most = FMath::Clamp(static_cast<double>(HeightAbove) * 0.95, 620., 4200.);
			M->Velocity = FVector(0., 0., FMath::Max(M->Velocity.Z, -Most));
		}
	}
	APlayerController* P = Cast<APlayerController>(GetController());
	if (P && !bWrecked)
	{
		Keys(P, DeltaTime);
		if (SinceBoarding > 0.4f && FDHKeys::Hit(P, EDHAct::Use))
		{
			Leave();
			P = nullptr;
		}
	}
	else if (!P)
	{
		if (bAIEnabled && !bWrecked)
		{
			Brain->Think(DeltaTime);
		}
		else
		{
			Order = FDHMechOrder();
		}
		APlayerController* Near = GetWorld()->GetFirstPlayerController();
		if (Near && !bAIEnabled && !bArriving && !bWrecked && SinceBoarding > 0.4f && NearestToPlayer(Near->GetPawn()) && FDHKeys::Hit(Near, EDHAct::Use))
		{
			Board(Near);
		}
	}
	Duel->Step(DeltaTime);
	Drive(DeltaTime);
	if (bWrecked && bFelled && (SinceWreck < 1.f || Duel->GetEnding()) && Duel->Hands)
	{
		Duel->Hands->Advance(DeltaTime, false);		// the arms fall as they would have
	}
	Body(DeltaTime);
	if (!bWrecked)
	{
		Seek(P, DeltaTime);
		const bool bTriggers[4] = {Order.bMain, Order.bSecond, Order.bMissiles, Order.bMelee};
		const bool bBusy = Dragon && Dragon->IsBusy();
		// one key for two things: with an enemy machine at arm's length it strikes, else it is what it always was
		const bool bHands = Close && ((Duel->IsNear() && Duel->Gap() < Duel->Kind().Reach + 350.f) || Close->Busy());
		if (Close)
		{
			Close->Advance(DeltaTime, bTriggers[3] && bHands && !bBusy && Stun <= 0.f && Rest < 0.4f);
		}
		for (int32 i = 0; i < Weapons.Num(); ++i)
		{
			if (Weapons[i])
			{
				Weapons[i]->Advance(DeltaTime, bTriggers[i] && !(i == 3 && bHands) && Allows(static_cast<EDHMechWeaponSlot>(i)) && !bBusy && Stun <= 0.f && Rest < 0.4f);
			}
		}
	}
	if (Dragon)
	{
		if (Order.bDragon && !bWrecked && Stun <= 0.f)
		{
			Dragon->Begin();
		}
		if (Dragon->IsBusy())
		{
			// it takes all the machine has just to hold the thing still
			Plant(0.3f);
		}
		const UDHVehicleAnimInstance* A = Anim();
		const FTransform Seat = (A ? FTransform(DragonAt) * A->DeltaOf(DragonBone) : FTransform(DragonAt)) * GetMesh()->GetComponentTransform();
		Dragon->Place(FTransform(Seat.GetRotation(), Seat.GetLocation(), FVector(DragonScale)), AimPoint, DeltaTime);
	}
	Effects(DeltaTime);
	if (P && P == GetController())
	{
		View(P, DeltaTime);
	}
	Order.bDodge = Order.bJump = Order.bDragon = false;
}

void ADHMech::Keys(APlayerController* P, float DeltaTime)
{
	const auto Down = [P](EDHAct A) { return FDHKeys::Down(P, A); };
	const auto Hit = [P](EDHAct A) { return FDHKeys::Hit(P, A); };
	const auto Stick = [P](const FKey& K) { const float V = P->GetInputAnalogKeyState(K); return FMath::Abs(V) > 0.18f ? V : 0.f; };
	const float Fwd = FDHKeys::Axis(P, EDHAct::March, EDHAct::MarchBack) + Stick(EKeys::Gamepad_LeftY);
	const float Side = FDHKeys::Axis(P, EDHAct::MarchRight, EDHAct::MarchLeft) + Stick(EKeys::Gamepad_LeftX);

	float Mx = 0.f, My = 0.f;
	P->GetInputMouseDelta(Mx, My);
	FRotator R = P->GetControlRotation();
	bZoom = Down(EDHAct::MechZoom);
	if (Hit(EDHAct::MechLock))
	{
		bTrack = !bTrack;
		if (bTrack && !Lock.IsValid())
		{
			// nobody near the middle of the view: whoever is nearest to it
			AActor* Best = nullptr;
			float Least = 0.6f;
			for (AActor* A : Foes(LockRange))
			{
				const float On = (MiddleOf(A) - GetActorLocation()).GetSafeNormal() | P->GetControlRotation().Vector();
				if (On > Least)
				{
					Least = On;
					Best = A;
				}
			}
			SetLock(Best, false);
		}
	}
	bTrack &= Lock.IsValid() && IsStanding(Lock.Get());
	if (Hit(EDHAct::MechShoulder))
	{
		Shoulder = -Shoulder;
	}
	const float Hand = FMath::Lerp(1.f, ZoomLook, Zoom) * (Under.IsValid() ? SteadyLook : 1.f);
	R.Yaw += (Mx * 1.05f + Stick(EKeys::Gamepad_RightX) * 130.f * DeltaTime) * Hand;
	R.Pitch = FMath::Clamp(FRotator::NormalizeAxis(R.Pitch) + (My * 1.05f + Stick(EKeys::Gamepad_RightY) * 80.f * DeltaTime) * Hand, -52.f, 62.f);
	R.Roll = 0.f;
	if (bTrack)
	{
		// the view is held on whoever is locked, as on foot; the hand may still pull it a little aside
		FVector Stand;
		FRotator Facing;
		P->GetPlayerViewPoint(Stand, Facing);
		FRotator To = (MiddleOf(Lock.Get()) - Stand).Rotation();
		To.Pitch = FMath::Clamp(To.Pitch, -52., 62.);
		R = FMath::RInterpTo(R, To, DeltaTime, 20.f);
		R.Roll = 0.f;
	}
	P->SetControlRotation(R);

	const FRotator Flat(0, R.Yaw, 0);
	Order.Move = (Flat.RotateVector(FVector::ForwardVector) * Fwd + Flat.RotateVector(FVector::RightVector) * Side).GetClampedToMaxSize(1.f);
	Order.bBoost = Down(EDHAct::Boost);
	Order.bDodge = Hit(EDHAct::MechDodge);
	Order.bJump = Hit(EDHAct::MechJump);
	Order.bHover = Down(EDHAct::MechJump);
	Order.bMain = Down(EDHAct::MechMain);
	Order.bSecond = Down(EDHAct::MechSecond);
	Order.bMissiles = Down(EDHAct::MechMissiles);
	Order.bMelee = Down(EDHAct::MechMelee);
	Order.bGuard = Down(EDHAct::MechGuard);
	Order.bDragon = Hit(EDHAct::MechDragon);

	// what the pilot is looking at, ignoring anything between the camera and the machine
	FVector Eye;
	FRotator Seen;
	P->GetPlayerViewPoint(Eye, Seen);
	const FVector Dir = R.Vector();
	const FVector From = Eye + Dir * (FVector::Dist(Eye, GetActorLocation()) + GetSimpleCollisionRadius());
	FHitResult H;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHMechAim), true, this);
	if (Dragon)
	{
		Q.AddIgnoredActor(Dragon);
	}
	Sight = GetWorld()->LineTraceSingleByChannel(H, From, From + Dir * 200000.f, ECC_Visibility, Q) ? FVector(H.ImpactPoint) : From + Dir * 200000.f;
	AimPoint = Sight;

	// An enemy the sight rests on, or all but rests on, is what is meant: the shot goes to them, and to where they will be when it arrives
	Under = nullptr;
	const float Seen2 = FVector::Dist(From, Sight);
	float Best = 1.f;
	for (AActor* A : Foes(LockRange))
	{
		const FVector Mid = MiddleOf(A);
		const float Along = (Mid - From) | Dir;
		const float Wide2 = A->GetSimpleCollisionRadius(), Tall = A->GetSimpleCollisionHalfHeight();
		if (Along < 0.f || (H.GetActor() != A && Along - Wide2 * 1.5f > Seen2))
		{
			continue;
		}
		const FVector Off = From + Dir * Along - Mid;
		const float Slack = Along * (bTrack && A == Lock.Get() ? 0.1f : 0.01f);
		const float Miss = FMath::Max(Off.Size2D() / (Wide2 * 1.1f + Slack), FMath::Abs(Off.Z) / (Tall * 0.95f + Slack));
		if (Miss < Best)
		{
			Best = Miss;
			Under = A;
			// kept inside the body, so that a near miss of the sight is a hit of the gun
			AimPoint = Mid + FVector(Off.X, Off.Y, 0.).GetClampedToMaxSize(Wide2 * 0.6f) + FVector(0, 0, FMath::Clamp(Off.Z, -Tall * 0.7f, Tall * 0.7f));
		}
	}
	if (const AActor* A = Under.Get())
	{
		const UDHMechWeapon* Main = Weapon(Order.bSecond && !Order.bMain ? EDHMechWeaponSlot::Second : EDHMechWeaponSlot::Main);
		const float Speed = Main ? Main->FlightSpeed() : 0.f;
		if (Speed > 1.f)
		{
			AimPoint += A->GetVelocity() * FMath::Min(FVector::Dist(GetActorLocation(), AimPoint) / Speed, 1.2f);
		}
	}
}

// ---------------------------------------------------------------------------------------------- the drive
void ADHMech::Drive(float DeltaTime)
{
	UCharacterMovementComponent* M = GetCharacterMovement();
	const bool bGround = M->IsMovingOnGround();
	SinceBoost += DeltaTime;
	SinceDodge += DeltaTime;
	SinceKick += DeltaTime;
	Braced = FMath::Max(Braced - DeltaTime, 0.f);
	SinceLand += DeltaTime;
	SinceHit += DeltaTime;
	Stiff = FMath::Max(Stiff - DeltaTime, 0.f);
	Stun = FMath::Max(Stun - DeltaTime, 0.f);
	Planted = FMath::Max(Planted - DeltaTime, 0.f);
	Shaken = FMath::Max(Shaken - DeltaTime * 0.5f, 0.f);
	Drained = FMath::Max(Drained - DeltaTime, 0.f);
	Seeing = FMath::Max(Seeing - DeltaTime, 0.f);
	Heat = FMath::Max(Heat - Cooling * (bOverheated ? 1.5f : 1.f) * DeltaTime, 0.f);
	bOverheated &= Heat > 35.f;
	const bool bCrewed = GetController() || bAIEnabled || bArriving;
	Rest = FMath::FInterpTo(Rest, bCrewed && !bWrecked ? 0.f : 1.f, DeltaTime, bCrewed ? 3.f : 1.6f);

	const bool bHeld = bWrecked || Planted > 0.f || Stun > 0.f || Rest > 0.35f || Duel->IsHelpless();
	FVector Want = bHeld ? FVector::ZeroVector : FVector(Order.Move.X, Order.Move.Y, 0.f).GetClampedToMaxSize(1.f);
	if (Energy <= 0.f)
	{
		bSpent = true;
	}
	else if (Energy > MaxEnergy * 0.2f)
	{
		bSpent = false;
	}

	// ---- boost
	const bool bWas = bBoosting;
	bBoosting = Order.bBoost && Duel->MayBoost() && !bSpent && !bHeld && Want.SizeSquared() > 0.05f && Stiff <= 0.12f && WindUp < 0.f;
	if (bBoosting)
	{
		if (!bWas && SinceBoost > 0.35f)
		{
			KickWay = Want.GetSafeNormal();
			KickLeft = KickTime;
			Wide.V += 26.f;
			if (UDHBlastSubsystem* B = UDHBlastSubsystem::Get(this); B && bGround)
			{
				B->Wave(Gait->FootAt(0), 900.f, 110.f, 0.8f);
			}
		}
		SinceBoost = 0.f;
		Energy -= BoostCost * DeltaTime;
	}

	// ---- dodge: one hard shove, spent at once
	// it cuts the end of a light blow short, or the kick of a light gun, at a price; never a great blow or a heavy shot
	const float Kick = SinceKick < 0.3f ? UDHMechDuel::Rules().KickCost : 0.f, Extra = Order.bDodge || DodgeAsked > 0.f ? Duel->Cancel(false) : 0.f;
	DodgeAsked = Order.bDodge && Extra < -1.5f ? 0.45f : FMath::Max(DodgeAsked - DeltaTime, 0.f);
	if ((Order.bDodge || DodgeAsked > 0.f) && !bHeld && !bSpent && DodgeLeft <= 0.f && SinceDodge > DodgeTime + DodgeRest && Extra >= 0.f && Braced <= 0.f && Energy > DodgeCost * 0.4f + Extra + Kick && WindUp < 0.f)
	{
		Duel->Cancel(true);
		Energy -= Extra + Kick;
		DodgeAsked = 0.f;
		if (Kick > 0.f)
		{
			SinceKick = 9.f;
			Back.V *= 0.2f;
			Nod.V *= 0.2f;
		}
		LungeLeft = 0.f;
		DodgeWay = Want.IsNearlyZero() ? -GetActorForwardVector() : Want.GetSafeNormal();
		DodgeLeft = DodgeTime;
		SinceDodge = 0.f;
		Energy -= DodgeCost;
		AddHeat(0.8f);
		Wide.V += 40.f;
		FDHStock::Play(this, TEXT("SW_DH_Dodge"), GetActorLocation(), 1.f, 1.f, 20000.f);
		if (UDHBlastSubsystem* B = UDHBlastSubsystem::Get(this))
		{
			const FVector Feet = GetActorLocation() - FVector(0, 0, GetSimpleCollisionHalfHeight());
			if (bGround)
			{
				B->Wave(Feet, 1100.f, 150.f, 0.9f);
			}
			for (int32 i = 0; i < 5; ++i)
			{
				B->Puff(GetActorLocation() - DodgeWay * 220.f + FMath::VRand() * 120.f, -DodgeWay * FMath::FRandRange(900.f, 2200.f), 130.f, 0.7f, 0.9f, 60.f, 0.f, 0.f);
			}
		}
	}
	if (DodgeLeft > 0.f)
	{
		DodgeLeft -= DeltaTime;
		const float K = FMath::Clamp(DodgeLeft / DodgeTime, 0.f, 1.f);
		const FVector V = DodgeWay * FMath::Lerp(BoostSpeed * 0.75f, DodgeSpeed, FMath::Sqrt(K));
		M->Velocity = FVector(V.X, V.Y, bGround ? M->Velocity.Z : FMath::Max(M->Velocity.Z, 0.f) * 0.9f);
	}
	FVector Thrown;
	const bool bThrown = Duel->Drives(Thrown);
	if (bThrown)
	{
		LungeLeft = DodgeLeft = 0.f;
		M->Velocity = FVector(Thrown.X, Thrown.Y, M->Velocity.Z);
	}
	if (LungeLeft > 0.f)
	{
		LungeLeft -= DeltaTime;
		// stops short of what it strikes
		const AActor* T = Duel->GetFoe() ? Duel->GetFoe() : Lock.Get();
		const float Gap = T ? FVector::Dist2D(T->GetActorLocation(), GetActorLocation()) - T->GetSimpleCollisionRadius() - GetSimpleCollisionRadius() : 9999.f;
		const float S = LungeSpeed * FMath::Clamp(Gap / 500.f, 0.f, 1.f);
		M->Velocity = FVector(LungeWay.X * S, LungeWay.Y * S, M->Velocity.Z);
	}

	// ---- jump and hover
	if (Order.bJump && bGround && WindUp < 0.f && !bHeld)
	{
		WindUp = 0.f;
		Knees.V -= 700.f;
	}
	if (WindUp >= 0.f)
	{
		WindUp += DeltaTime;
		if (WindUp >= JumpWind)
		{
			WindUp = -1.f;
			LaunchCharacter(Want * MarchSpeed * 0.35f + FVector(0, 0, JumpSpeed), false, true);
			Energy -= JumpCost;
			FDHStock::Play(this, TEXT("SW_DH_Jump"), GetActorLocation(), 1.f, 1.f, 20000.f);
			FDHStock::Shake(this, GetActorLocation(), 0.35f, 5000.f);
			if (UDHBlastSubsystem* B = UDHBlastSubsystem::Get(this))
			{
				const FVector Feet = GetActorLocation() - FVector(0, 0, GetSimpleCollisionHalfHeight());
				B->Wave(Feet, 1500.f, 200.f, 1.1f);
				B->Clods(Feet, 10, 900.f, 16.f);
			}
		}
	}
	bHovering = !bGround && Order.bHover && !bSpent && !bHeld && WindUp < 0.f && M->Velocity.Z < ClimbSpeed;
	if (bHovering)
	{
		const float G = -GetWorld()->GetGravityZ() * M->GravityScale;
		// against a fall it burns harder than into a climb
		const float Room = FMath::Clamp((HoverCeiling - HeightAbove) / 1000.f, 0.f, 1.f), Coasting = M->Velocity.Z - G * DeltaTime;
		M->Velocity.Z = FMath::Min(M->Velocity.Z + (G + HoverThrust * (M->Velocity.Z < 0.f ? 1.5f : 0.6f)) * DeltaTime, FMath::Max(static_cast<double>(ClimbSpeed * Room), static_cast<double>(Coasting)));
		Energy -= HoverCost * DeltaTime;
	}
	if (!bBoosting && !bHovering && DodgeLeft <= 0.f && SinceDodge > 0.45f && Drained <= 0.f)
	{
		Energy += EnergyRegen * (bGround ? 1.f : 0.6f) * DeltaTime;
	}
	Energy = FMath::Clamp(Energy, 0.f, MaxEnergy);

	// ---- what the legs may do
	const float Slow = (Stiff > 0.f ? 0.25f : 1.f) * (WindUp >= 0.f ? 0.4f : 1.f);
	// even such a machine leans into a sandstorm
	const UDHSkySubsystem* Sky = UDHSkySubsystem::Get(this);
	const float Wind = Sky ? 1.f - 0.2f * Sky->Against(Want) : 1.f;
	const float Walk = MarchSpeed * Slow * Pace() * Duel->Pace() * Wind, Top = bBoosting ? BoostSpeed * Wind : Walk;
	// the speed is made here: the walker only carries it over the ground, and takes nothing off it
	M->MaxWalkSpeed = FMath::Max(BoostSpeed, DodgeSpeed) * 2.f;
	M->GroundFriction = M->BrakingDecelerationWalking = M->FallingLateralFriction = M->BrakingDecelerationFalling = 0.f;
	const bool bClose = Duel->IsNear() && !bBoosting && M->Velocity.Size2D() < MarchSpeed * 1.3f;
	const bool bMeasured = bThrown || DodgeLeft > 0.f || LungeLeft > 0.f || (SinceDodge < DodgeTime + 0.35f && !bBoosting);
	Move(DeltaTime, LungeLeft > 0.f || bThrown ? FVector::ZeroVector : Want, Top, Walk, bHeld, bHeld || bMeasured || bClose);

	// what the burners give for it: all they have while it gathers speed, less once it only has to be kept, a glow while it runs on
	const float Of = Top > 1.f ? FMath::Clamp((M->Velocity | Want.GetSafeNormal()) / Top, 0.0, 1.0) : 1.f;
	const float On = bGround ? FMath::Clamp((M->Velocity.Size2D() - MarchSpeed * 1.1f) / FMath::Max(BoostSpeed - MarchSpeed, 1.f), 0.0, 1.0) : 0.f;
	const float Fire = bWrecked ? 0.f : bArriving ? FMath::GetMappedRangeValueClamped(FVector2f(7000.f, 3000.f), FVector2f(0.35f, 1.5f), HeightAbove) : DodgeLeft > 0.f ? 1.7f
		: LungeLeft > 0.f || Duel->IsRushing() ? 1.3f : FMath::Max(bHovering ? 1.15f : 0.f, bBoosting ? FMath::Lerp(1.4f, 0.85f, Of * Of) : bThrown ? 0.f : 0.3f * On);
	Thrust = FMath::FInterpTo(Thrust, Fire, DeltaTime, Fire > Thrust ? 22.f : 6.f);

	// ---- turning: the hips face near the way it goes, the guns look where the pilot looks
	const float Yaw = GetActorRotation().Yaw;
	float Go = Yaw;
	if (bCrewed && !bWrecked && Rest < 0.6f)
	{
		const float Look = (AimPoint - GetActorLocation()).Rotation().Yaw;
		if (Want.SizeSquared() > 0.05f)
		{
			float Off = FRotator::NormalizeAxis(Want.Rotation().Yaw - Look);
			Off = Off > 100.f ? Off - 180.f : Off < -100.f ? Off + 180.f : Off;
			Go = Look + FMath::Clamp(Off, -1.f, 1.f) * FMath::Min(FMath::Abs(Off), FMath::Min(TwistLimit * 0.6f, 42.f));
		}
		else if (FMath::Abs(FRotator::NormalizeAxis(Look - Yaw)) > TwistLimit * 0.5f || FMath::Abs(YawSpeed) > 14.f || Planted > 0.f)
		{
			Go = Look;
		}
	}
	const float Rate = TurnRate * (bBoosting || !bGround ? TurnFast : 1.f) * (Stiff > 0.f ? 0.4f : 1.f) * Duel->TurnShare();
	YawSpeed = FMath::FInterpConstantTo(YawSpeed, FMath::Clamp(FRotator::NormalizeAxis(Go - Yaw) * 5.f, -Rate, Rate), DeltaTime, TurnAccel);
	SetActorRotation(FRotator(0, Yaw + YawSpeed * DeltaTime, 0));
	// the upper body stays on its mark while the hips turn under it
	const float Moved = FRotator::NormalizeAxis(GetActorRotation().Yaw - LastYaw);
	LastYaw = GetActorRotation().Yaw;
	Twist = FMath::Clamp(Twist - Moved, -TwistLimit, TwistLimit);
}

void ADHMech::Move(float DeltaTime, const FVector& Want, float Top, float Walk, bool bHeld, bool bOld)
{
	UCharacterMovementComponent* M = GetCharacterMovement();
	const bool bGround = M->IsMovingOnGround(), bDriven = !Want.IsNearlyZero();
	FVector V(M->Velocity.X, M->Velocity.Y, 0.);
	const FVector Was = V, Dir = Want.GetSafeNormal();
	const double Speed = V.Size(), Push = Want.Size();
	float Brakes = 0.f, Slip = 0.f, Against = 0.f;
	KickLeft = bBoosting ? KickLeft : 0.f;
	if (!bGround)
	{
		// in the air there is little to push against, and little that holds
		V += Want * ((bBoosting ? BoostAccel : MarchAccel) * AirGrip * (bBoosting ? 1.f : 0.6f) * DeltaTime);
		V = V.GetClampedToMaxSize(FMath::Max(Speed, static_cast<double>(Top))) * (1. - FMath::Min(0.35 * DeltaTime, 1.));
		Spooled = Bite = 0.f;
	}
	else if (bOld)
	{
		// every distance in a fight was measured with this
		const double Friction = bBoosting ? 1.6 : 3.4;
		if (!bDriven || Speed > Top)
		{
			const double Less = Speed - (Speed * Friction * 0.6 + Brake * (bHeld ? 1.8 : 1.)) * DeltaTime;
			V = Was.GetSafeNormal() * FMath::Max(Less, bDriven ? FMath::Min(Speed, static_cast<double>(Top)) : 0.);
		}
		else
		{
			V -= (V - Dir * Speed) * FMath::Min(DeltaTime * Friction, 1.);
		}
		if (bDriven)
		{
			V = (V + Want * ((bBoosting ? BoostAccel : MarchAccel) * DeltaTime)).GetClampedToMaxSize(FMath::Max(V.Size(), static_cast<double>(Top)));
		}
		Spooled = 1.f;
		Bite = 0.f;
	}
	else if (bDriven)
	{
		// the legs answer in the same frame, and give all they have a moment later
		Spooled = FMath::Min(FMath::Max(Spooled, 0.4f) + DeltaTime / FMath::Max(Spool, 0.01f), 1.f);
		Bite = 0.f;
		if (KickLeft > 0.f)
		{
			const float Now = FMath::Min(KickLeft, DeltaTime);
			V += KickWay * (BoostKick * Now / FMath::Max(KickTime, 0.01f));
			KickLeft -= Now;
		}
		double Along = V | Dir;
		FVector Side = V - Dir * Along;
		const double Limit = Top * Push, X = Along / FMath::Max(Limit, 1.);
		if (Along < Limit)
		{
			const double Share = bBoosting ? FMath::Max(BoostPunch * (1. - FMath::Pow(FMath::Max(X, 0.), static_cast<double>(BoostTaper))), static_cast<double>(BoostLast)) : FMath::Max(1.25 * (1. - 0.75 * FMath::Square(FMath::Max(X, 0.))), 0.3);
			double A = (bBoosting ? BoostAccel : MarchAccel) * Share * Spooled;
			if (Along < 0.)
			{
				// against its own motion the feet brake as well
				A += FMath::Lerp(Brake, BoostBrake, FMath::Clamp(Speed / FMath::Max(BoostSpeed, 1.f), 0., 1.));
				Against = FMath::Clamp(-Along / FMath::Max(MarchSpeed, 1.f), 0., 1.);
				Brakes = Against;
			}
			Along = FMath::Min(Along + A * DeltaTime, Limit);
		}
		else
		{
			// faster than it is driven: it runs on, and the feet let it
			Along = FMath::Max(Along - (CoastDrag * (Along - Limit) + CoastBrake) * DeltaTime, Limit);
		}
		const double Off = Side.Size(), Most = Speed > MarchSpeed * 1.3f ? GripFast : Grip, Less = FMath::Min(Off, FMath::Min(Off * GripRate, Most) * DeltaTime);
		if (Off > 1.)
		{
			Side *= (Off - Less) / Off;
			// a turn costs speed, but not all that went the old way is lost
			Along = FMath::Min(Along + Less * GripKeeps, FMath::Max(Along, Limit));
			Slip = Speed > MarchSpeed * 0.6f ? FMath::Clamp(Off / FMath::Max(Speed, 1.), 0., 1.) : 0.f;
		}
		V = Dir * Along + Side;
	}
	else
	{
		// nobody drives: the feet dig in, bite, and hold
		Spooled = 0.f;
		Bite = FMath::Min(Bite + DeltaTime / FMath::Max(BiteTime, 0.01f), 1.f);
		const double Fast = FMath::Clamp((Speed - MarchSpeed) / FMath::Max(BoostSpeed - MarchSpeed, 1.f), 0., 1.);
		const double A = (FMath::Lerp(Brake, BoostBrake, Fast) + 1.2 * FMath::Min(Speed, static_cast<double>(MarchSpeed))) * (0.45 + 0.55 * Bite);
		V = Was.GetSafeNormal() * FMath::Max(Speed - A * DeltaTime, 0.);
		Brakes = FMath::Clamp(Speed / FMath::Max(MarchSpeed, 1.f), 0., 1.) * Bite;
	}
	if (bGround && !bOld && Speed > MarchSpeed * 0.3f)
	{
		// uphill it labours, downhill it runs
		const FVector N = M->CurrentFloor.HitResult.ImpactNormal;
		if (N.Z > 0.5)
		{
			V += FVector(N.X, N.Y, 0.) * (980. * M->GravityScale * SlopeShare * DeltaTime);
		}
	}
	if (!bDriven && V.SizeSquared() < 64.)
	{
		V = FVector::ZeroVector;
	}
	M->Velocity.X = V.X;
	M->Velocity.Y = V.Y;
	SpeedShare = V.Size() / FMath::Max(BoostSpeed, 1.f);
	const float Ease = 1.f - FMath::Exp(-14.f * DeltaTime);
	Braking = FMath::Lerp(Braking, Brakes, Ease);
	Skid = FMath::Lerp(Skid, Slip, Ease);
	Turnabout = FMath::Lerp(Turnabout, Against, Ease);
}

void ADHMech::Lunge(const FVector& Way, float Speed, float Seconds)
{
	LungeWay = Way.GetSafeNormal2D();
	LungeSpeed = Speed;
	LungeLeft = Seconds;
	Wide.V += 18.f;
}

void ADHMech::BaseChange()
{
	UCharacterMovementComponent* M = GetCharacterMovement();
	if (!M || M->MovementMode == MOVE_None)
	{
		return;
	}
	AActor* On = GetMovementBaseActor(this);
	if (!On || On->CanBeBaseForCharacter(this))
	{
		return;
	}
	// the engine would make it hop off at most of its top speed, and that stands at twice the fastest dodge: a speeder of 200 kg threw it 130 m
	SetBase(static_cast<FMovementBaseInterfaceData*>(nullptr));
	if (On->IsA<ADHMech>())
	{
		// off the shoulders of another machine it slides, no faster than it walks
		const FVector Off = (GetActorLocation() - On->GetActorLocation()).GetSafeNormal2D();
		M->Velocity = (Off.IsNearlyZero() ? GetActorForwardVector() : Off) * MarchSpeed;
		M->SetMovementMode(MOVE_Falling);
	}
}

void ADHMech::Landed(const FHitResult& Hit)
{
	Super::Landed(Hit);
	const float Fall = FMath::Max(-LastV.Z, 0.0), K = Fall / 1900.f * Heft;
	SinceLand = 0.f;
	Knees.V -= FMath::Min(Fall * 0.42f, 1100.f);
	Nod.V -= 26.f * FMath::Min(K, 1.5f);
	Stiff = FMath::Clamp((K - 0.35f) * 0.42f, 0.f, 0.75f);
	Gait->Land(FMath::Clamp(K, 0.f, 1.3f));
	if (K < 0.12f)
	{
		return;
	}
	FDHStock::Shake(this, Hit.ImpactPoint, FMath::Min(K * 0.75f, 1.6f), 7000.f);
	Pullback.V += 700.f * FMath::Min(K, 1.5f);
	if (UDHBlastSubsystem* B = UDHBlastSubsystem::Get(this))
	{
		B->Wave(Hit.ImpactPoint, 900.f + 1500.f * FMath::Min(K, 1.6f), 90.f + 210.f * FMath::Min(K, 1.6f), 0.9f + 0.5f * FMath::Min(K, 1.6f));
		B->Clods(Hit.ImpactPoint, FMath::RoundToInt(14.f * FMath::Min(K, 2.f)), 900.f, 18.f);
		if (K > 0.75f)
		{
			// coming down on someone is a weapon too
			B->Harm(Hit.ImpactPoint, GetSimpleCollisionRadius() + 350.f, 160.f * FMath::Min(K, 2.f), 900.f, this);
			if (UNiagaraSystem* N = FDHStock::Fx(TEXT("NS_DH_BlastSlam")))
			{
				UNiagaraFunctionLibrary::SpawnSystemAtLocation(GetWorld(), N, Hit.ImpactPoint, FRotationMatrix::MakeFromZ(Hit.ImpactNormal).Rotator(), FVector::OneVector, true, true, ENCPoolMethod::AutoRelease);
			}
		}
	}
}

// ---------------------------------------------------------------------------------------------- how the body is carried
void ADHMech::Body(float DeltaTime)
{
	UDHVehicleAnimInstance* A = Anim();
	if (!A || DeltaTime <= 0.f)
	{
		return;
	}
	const FTransform Xf = GetMesh()->GetComponentTransform();
	const UCharacterMovementComponent* M = GetCharacterMovement();
	const bool bGround = M->IsMovingOnGround();
	const FVector V = GetVelocity();
	const FVector Gain = Xf.InverseTransformVectorNoScale(V - LastV) / DeltaTime;
	Pull = FMath::Lerp(Pull, Gain.GetClampedToMaxSize(9000.f), 1.f - FMath::Exp(-7.f * DeltaTime));
	const FVector Mine = Xf.InverseTransformVectorNoScale(V);
	const float Fast = FMath::Clamp(V.Size2D() / FMath::Max(BoostSpeed, 1.f), 0.f, 1.4f);
	// locked with another one, both slide on their soles, braced against each other
	Gait->bBraced = Duel->GetState() == EDHDuel::Clash || Duel->GetEnding() || (bFelled && SinceWreck < 0.8f);
	const bool bSkate = bGround && (Gait->bBraced || bBoosting || DodgeLeft > 0.f || LungeLeft > 0.f || V.Size2D() > MarchSpeed * 1.3f);

	if (Gait->Machine.IsNone())
	{
		Gait->Machine = FDHBearing::NameFor(GetClass());
	}
	Gait->Sense(DeltaTime, Xf, V, bGround);
	// locked with another one, or brought down: those poses are staged and carry themselves
	const bool bStaged = Gait->bBraced || bWrecked;

	const FVector Pivot = A->RestOf(Gait->BodyBone).GetLocation();
	float Down = -Rest * Pivot.Z * 0.16f;
	Down -= Planted > 0.f ? Pivot.Z * 0.07f : 0.f;
	Down -= bSkate ? Pivot.Z * 0.08f : 0.f;
	Down -= WindUp >= 0.f ? Pivot.Z * 0.20f : 0.f;
	Down -= bStaged && Stiff > 0.f ? Pivot.Z * 0.12f : 0.f;
	float Tip = FMath::Clamp(-Pull.X * 0.0016f, -9.f, 9.f) - (bSkate ? 9.f * Mine.X / FMath::Max(BoostSpeed, 1.f) : 0.f);
	float Lean = FMath::Clamp(Pull.Y * 0.0016f, -9.f, 9.f) + (bSkate ? 8.f * Mine.Y / FMath::Max(BoostSpeed, 1.f) : 0.f) + FMath::Clamp(YawSpeed * Fast * 0.05f, -8.f, 8.f);
	if (!bGround)
	{
		Tip = FMath::Clamp(-Mine.X * 0.0032f, -12.f, 12.f);
		Lean = FMath::Clamp(Mine.Y * 0.0032f, -12.f, 12.f);
	}
	else if (!bStaged)
	{
		// it leans into what pushes it and sits down on its legs to brake; the feet are set out against the same push (UDHGaitComponent)
		const FDHBearing& K = Gait->Bearing();
		const FVector Push = Gait->GetPush();
		const float Slowing = Gait->GetBraking(), Crouch = Gait->GetCrouch();
		bool bBlow = Close && Close->Busy();
		for (const UDHMechWeapon* W : Weapons)
		{
			const UDHMechMelee* X = Cast<UDHMechMelee>(W);
			bBlow |= X && X->Busy();
		}
		// a blow brings its own weight along
		const float Much = bBlow ? 0.55f : 1.f, Run = bSkate ? FMath::Clamp(1.f - 1.4f * Slowing, 0.f, 1.f) / FMath::Max(BoostSpeed, 1.f) : 0.f;
		Down -= Pivot.Z * (K.Crouch * Crouch + K.Sit * Slowing + 0.04f * Push.Size()) * Much;
		Tip = -Push.X * K.MaxTip * Much - 9.f * Mine.X * Run - 5.f * Crouch * Much;
		Lean = Push.Y * K.MaxLean * Much + 8.f * Mine.Y * Run;
	}
	if (bWrecked)
	{
		Down = -Pivot.Z * 0.46f;
		Tip = -9.f;
		Lean = 12.f;
		if (bFelled)
		{
			// held up by what is in it, then it goes over that way, and down for good when it blows up
			const bool bHeld = SinceWreck < 0.5f;
			Down = -Pivot.Z * (bBlown ? 0.46f : bHeld ? 0.12f : 0.30f);
			Tip = bBlown ? -14.f : bHeld ? 5.f : -8.f;
			Lean = -FellSide * (bBlown ? 24.f : bHeld ? 5.f : 15.f);
		}
	}
	else
	{
		// alive even at rest: the engine turns over and the frame breathes
		Down += FMath::Sin(Clock * 1.7f) * 2.2f * (1.f - Rest);
		Lean += FMath::Sin(Clock * 0.9f) * 0.25f * (1.f - Rest);
	}
	const float Weight = FMath::Max(Heft, 0.4f);
	Knees.Step(Down, bWrecked ? bFelled ? 34.f : 16.f : 95.f / Weight, bWrecked ? bFelled ? 8.f : 7.f : 14.f / FMath::Sqrt(Weight), DeltaTime);
	Knees.X = FMath::Clamp(Knees.X, -Pivot.Z * 0.5f, Pivot.Z * 0.08f);
	Nod.Step(Tip, 60.f / Weight, 10.f, DeltaTime);
	Roll.Step(Lean, 60.f / Weight, 10.f, DeltaTime);
	Back.Step(0.f, 90.f / Weight, 13.f, DeltaTime);

	const float Low = bGround && !bStaged ? Gait->Bearing().Low * FMath::Clamp(V.Size2D() / FMath::Max(MarchSpeed, 1.f), 0.f, 1.f) : 0.f;
	Stoop = FMath::Lerp(Stoop, Low, 1.f - FMath::Exp(-10.f * DeltaTime));
	FVector Offset(Back.X, 0, Knees.X - Stoop);
	FRotator Turn(Nod.X, 0, Roll.X);
	Carry(Offset, Turn, DeltaTime);
	TArray<UDHMechMelee*, TInlineAllocator<3>> Hands;
	for (UDHMechWeapon* W : Weapons)
	{
		if (UDHMechMelee* X = Cast<UDHMechMelee>(W))
		{
			Hands.Add(X);
		}
	}
	if (Close)
	{
		Hands.Add(Close);
	}
	if (!bWrecked || bFelled)
	{
		Duel->Carry(Offset, Turn);
		for (const UDHMechMelee* X : Hands)
		{
			X->Carry(Offset, Turn);
		}
		if (const TSharedPtr<FDHExecution> Last = Duel->Ending; Last && !Last->IsBy(Duel))
		{
			Last->Bear(Offset, Turn);		// whoever is ended goes where the other one takes it, and nowhere by itself
		}
		else if (!Swung.IsNearlyZero(0.05))
		{
			Swung *= FMath::Exp(-12.f * DeltaTime);
			Offset.Y += Swung.X;
			Turn.Yaw += Swung.Y;
		}
	}
	Gait->ExtraOffset = Offset;
	Gait->ExtraTurn = Turn.Quaternion();
	Gait->Advance(DeltaTime, bWrecked ? EDHGait::Dead : !bGround ? EDHGait::Air : bSkate ? EDHGait::Skate : EDHGait::Walk, Xf, bGround ? FVector(V.X, V.Y, V.Z) : V, YawSpeed, A);
	LastV = V;
	const float Look = bWrecked || Rest > 0.5f ? 0.f : FMath::Clamp(FRotator::NormalizeAxis((AimPoint - GetActorLocation()).Rotation().Yaw - GetActorRotation().Yaw), -TwistLimit, TwistLimit);
	Twist += FMath::Clamp((Look - Twist) * (1.f - FMath::Exp(-12.f * DeltaTime)), -AimRate * DeltaTime, AimRate * DeltaTime);
	Pose(A, DeltaTime);
	if (!bWrecked || bFelled)
	{
		// blows and stances go over whatever the arms were doing
		for (UDHMechMelee* X : Hands)
		{
			X->Apply(A, DeltaTime);
		}
	}
}

void ADHMech::Footfall(const FVector& At, float Weight, int32 Leg)
{
	const float K = Weight * Heft;
	FDHStock::Shake(this, At, 0.13f * K, 2600.f);
	if (UNiagaraSystem* N = FDHStock::Fx(TEXT("NS_DH_MechStep")))
	{
		UNiagaraFunctionLibrary::SpawnSystemAtLocation(GetWorld(), N, At, FRotator::ZeroRotator, FVector::OneVector, true, true, ENCPoolMethod::AutoRelease);
	}
	if (UDHBlastSubsystem* B = UDHBlastSubsystem::Get(this))
	{
		B->Print(At, GetActorRotation().Yaw, 0.55f + 0.3f * Heft);
		if (K > 0.75f)
		{
			// a heavy foot pushes a ring of sand out from under itself
			B->Wave(At, 330.f + 160.f * K, 34.f + 18.f * K, 0.55f);
		}
	}
	Nod.V += (Leg % 2 ? 1.f : -1.f) * 1.4f * K;
	Roll.V += (At - GetActorLocation() | GetActorRightVector()) > 0.f ? 3.f * K : -3.f * K;
}

// ---------------------------------------------------------------------------------------------- blows, heat, recoil
void ADHMech::AddHeat(float Amount)
{
	Heat = FMath::Min(Heat + Amount, 100.f);
	if (Heat >= 100.f && !bOverheated)
	{
		bOverheated = true;
		FDHStock::Play(this, TEXT("SW_DH_Overheat"), GetActorLocation(), 1.f, 1.f, 14000.f);
		if (UDHBlastSubsystem* B = UDHBlastSubsystem::Get(this))
		{
			for (int32 i = 0; i < 6; ++i)
			{
				B->Puff(GetActorLocation() + FMath::VRand() * 160.f + FVector(0, 0, 150), FVector(FMath::FRandRange(-400.f, 400.f), FMath::FRandRange(-400.f, 400.f), 700.f), 110.f, 1.3f, 0.f, 500.f, i * 0.12f, 0.f);
			}
		}
	}
}

void ADHMech::Recoil(const FVector& Way, float Speed, float Heavy)
{
	const FVector L = GetMesh()->GetComponentTransform().InverseTransformVectorNoScale(Way);
	const float K = Speed / FMath::Max(Footing, 0.3f);
	Back.V -= L.X * K * 1.9f;
	Nod.V += L.X * K * 0.10f;
	Roll.V -= L.Y * K * 0.07f;
	Knees.V -= K * 0.35f;
	if (Planted <= 0.f)
	{
		GetCharacterMovement()->Velocity -= FVector(Way.X, Way.Y, 0.f) * K * (GetCharacterMovement()->IsFalling() ? 1.6f : 1.f);
	}
	if (Heavy > 0.f)
	{
		// the view is thrown back with the gun and drifts in again
		Pullback.V += 1900.f * Heavy;
		Wide.V += 38.f * Heavy;
		if (const APlayerController* P = Cast<APlayerController>(GetController()))
		{
			FDHStock::Shake(this, P->PlayerCameraManager ? P->PlayerCameraManager->GetCameraLocation() : GetActorLocation(), Heavy, 1000.f);
		}
	}
}

float ADHMech::TakeDamage(float Damage, const FDamageEvent& Event, AController* By, AActor* Causer)
{
	const float Before = Health->Health;
	if (const ADHMech* From = Cast<ADHMech>(Causer); From && From != this && From->Brain->Task.bSet)
	{
		Damage *= From->Brain->Task.Force;
	}
	const float Share = GetController() && GetController()->IsPlayerController() && Causer != this ? PlayerShare : 1.f;
	FVector Way = Causer ? (GetActorLocation() - Causer->GetActorLocation()).GetSafeNormal() : FVector::ZeroVector;
	if (Event.IsOfType(FPointDamageEvent::ClassID))
	{
		Way = static_cast<const FPointDamageEvent&>(Event).ShotDirection;
	}
	else if (Event.IsOfType(FRadialDamageEvent::ClassID))
	{
		// what goes off at its feet comes from everywhere: then who sent it counts
		const FVector Off = GetActorLocation() - static_cast<const FRadialDamageEvent&>(Event).Origin;
		Way = Off.Size2D() > GetSimpleCollisionRadius() * 0.6f ? Off.GetSafeNormal() : Way;
	}
	// a blow that the duel has judged already is not stopped a second time
	const float Through = bWrecked || Causer == this || Duel->IsJudged() ? 1.f : Ward(Damage, Way) * Duel->Shelter(Way);
	const float Taken = Super::TakeDamage(Damage * Share * Through, Event, By, Causer);
	const float Lost = Before - Health->Health;
	if (Lost <= 0.f || bWrecked)
	{
		return Taken;
	}
	SinceHit = 0.f;
	HitMark = 1.f;
	Brain->Felt(Lost, Causer);
	const FVector L = GetMesh()->GetComponentTransform().InverseTransformVectorNoScale(Way);
	const float K = FMath::Min(Lost / 220.f, 4.f) / FMath::Max(Footing, 0.3f);
	Back.V += L.X * 260.f * K;
	Nod.V -= L.X * 30.f * K;
	Roll.V += L.Y * 34.f * K;
	Knees.V -= 120.f * K;
	Shaken += Duel->IsJudged() ? K * 0.4f : K;
	if (Shaken > 3.2f && Stun <= 0.f && Duel->MayStrike())
	{
		// knocked out of its stride
		Shaken = 0.f;
		Stun = 0.75f;
		Knees.V -= 420.f;
		Nod.V -= 45.f * FMath::Sign(L.X);
		FDHStock::Play(this, TEXT("SW_DH_Stagger"), GetActorLocation(), 1.f, 1.f, 20000.f);
	}
	if (GetController() && GetController()->IsPlayerController())
	{
		FDHStock::Shake(this, GetActorLocation(), FMath::Clamp(K * 0.5f, 0.08f, 1.2f), 5000.f);
	}
	return Taken;
}

bool ADHMech::IsAble() const
{
	return !bWrecked && Stun <= 0.f && Rest < 0.4f && !(Dragon && Dragon->IsBusy());
}

void ADHMech::Refill()
{
	if (bWrecked)
	{
		return;
	}
	Health->Repair(Health->MaxHealth);
	Energy = MaxEnergy;
	Heat = 0.f;
	bOverheated = bSpent = false;
	for (UDHMechWeapon* W : Weapons)
	{
		if (W)
		{
			W->Fill();
		}
	}
}

bool ADHMech::IsWatched(const AActor* What)
{
	const APlayerController* P = What && What->GetWorld() ? What->GetWorld()->GetFirstPlayerController() : nullptr;
	return P && P->GetPawn() && FVector::DistSquared(P->GetPawn()->GetActorLocation(), What->GetActorLocation()) < FMath::Square(25000.f) && What->WasRecentlyRendered(0.5f);
}

void ADHMech::LifeSpanExpired()
{
	if (bWrecked && SinceWreck < 240.f && IsWatched(this))
	{
		SetLifeSpan(6.f);
		return;
	}
	Super::LifeSpanExpired();
}

void ADHMech::Wreck(AActor* Killer)
{
	bWrecked = true;
	Order = FDHMechOrder();
	const FVector At = GetActorLocation();
	if (bFelled)
	{
		FellBy = Killer;
		Knees.V -= 90.f;
		Leave();
		SetLifeSpan(45.f);
		return;
	}
	if (UDHBlastSubsystem* B = UDHBlastSubsystem::Get(this))
	{
		B->Burst(EDHBlastTier::Shell, At, FVector::UpVector, this, this);
		B->Clods(At, 18, 1700.f, 26.f);
	}
	if (UNiagaraSystem* N = FDHStock::Fx(TEXT("NS_DH_Wreck")))
	{
		UNiagaraFunctionLibrary::SpawnSystemAttached(N, GetMesh(), Gait->BodyBone, FVector::ZeroVector, FRotator::ZeroRotator, EAttachLocation::KeepRelativeOffset, true);
	}
	Knees.V -= 300.f;
	Leave();
	SetLifeSpan(45.f);
}

void ADHMech::Fell(const FVector& Way, float Side)
{
	bFelled = !Way.IsNearlyZero();
	FellWay = Way.GetSafeNormal2D(UE_SMALL_NUMBER, GetActorForwardVector() * -1.);
	FellSide = Side;
}

void ADHMech::Blow()
{
	bBlown = true;
	const FVector Mid = MiddleOf(this), Feet = GetActorLocation() - FVector(0, 0, GetSimpleCollisionHalfHeight());
	if (UNiagaraSystem* N = FDHStock::Fx(TEXT("NS_DH_KillBlast")))
	{
		UNiagaraFunctionLibrary::SpawnSystemAtLocation(GetWorld(), N, Mid, FRotator::ZeroRotator, FVector::OneVector, true, true, ENCPoolMethod::AutoRelease);
	}
	FDHStock::Play(this, FDHStock::Sound(TEXT("SW_DH_ExeBlow")) ? TEXT("SW_DH_ExeBlow") : TEXT("SW_DH_BlastShell"), Mid, 0.8f, 1.f);
	FDHStock::Shake(this, Mid, 0.6f, 12000.f);
	if (UDHBlastSubsystem* B = UDHBlastSubsystem::Get(this))
	{
		B->Harm(Mid, 700.f, 90.f, 900.f, this, FellBy.Get());
		B->Plates(Mid, 2, 1300.f, 105.f, FellWay * 0.6);
		B->Chips(Mid, 8, 1300.f, 16.f, FellWay * 0.4);
		B->Wave(Feet, 1200.f, 90.f, 1.1f);
		// the dust it goes down into: round its feet and no higher than its hips
		for (int32 i = 0; i < 9; ++i)
		{
			const float A = (i + 0.7f * FMath::FRand()) * UE_TWO_PI / 9.f;
			const FVector Out(FMath::Cos(A), FMath::Sin(A), 0.);
			B->Puff(Feet + Out * GetSimpleCollisionRadius() * 0.9 + FVector(0, 0, 70), Out * FMath::FRandRange(420.f, 900.f), FMath::FRandRange(110.f, 170.f), FMath::FRandRange(1.2f, 1.9f), 0.f, 30.f, 0.02f * i, 0.f);
		}
		// and a thin column that begins where the weapon went in
		for (int32 i = 0; i < 3; ++i)
		{
			B->Puff(Mid + FellWay * 60. + FVector(0, 0, 40.f * i), FellWay * 200. + FVector(0, 0, 420.f + 160.f * i), 120.f - 14.f * i, 1.7f + 0.3f * i, 0.8f, 230.f, 0.07f * i, 0.55f);
		}
	}
	if (UNiagaraSystem* N = FDHStock::Fx(TEXT("NS_DH_Wreck")))
	{
		UNiagaraFunctionLibrary::SpawnSystemAttached(N, GetMesh(), Gait->BodyBone, FVector::ZeroVector, FRotator::ZeroRotator, EAttachLocation::KeepRelativeOffset, true);
	}
	Knees.V -= 260.f;
	Roll.V -= 40.f * FellSide;
}

// ---------------------------------------------------------------------------------------------- jets and sand
void ADHMech::Effects(float DeltaTime)
{
	const bool bGround = GetCharacterMovement()->IsMovingOnGround();
	Burn = Thrust;
	if (Engines)
	{
		Engines->Drive(Burn, bWrecked || Rest > 0.8f ? 0.f : 1.f, DeltaTime);
	}
	const FVector V = GetVelocity();
	FVector G, N;
	const FVector Feet = GetActorLocation() - FVector(0, 0, GetSimpleCollisionHalfHeight());
	const bool bNear = FDHStock::Ground(GetWorld(), Feet, G, N, 300.f, 6000.f);
	const float High = bNear ? Feet.Z - G.Z : 9999.f;
	HeightAbove = FMath::Max(High, 0.f);
	// the last blow is to be seen: only grit at the feet, no clouds
	const bool bSeen = Duel->GetEnding() || bFelled;
	const float Slide = bSeen ? FMath::Clamp(V.Size2D() / 2500.f, 0.f, 0.4f) : bGround && Gait->bBraced ? FMath::Clamp(V.Size2D() / 700.f, 0.f, 1.2f) : bGround ? FMath::Clamp((V.Size2D() - MarchSpeed * 1.05f) / FMath::Max(BoostSpeed - MarchSpeed, 1.f), 0.f, 1.5f) : Burn * FMath::Clamp(1.f - High / 1300.f, 0.f, 1.f);
	for (int32 i = 0; i < Skids.Num(); ++i)
	{
		if (UNiagaraComponent* S = Skids[i])
		{
			const FVector P = Gait->FootAt(i);
			S->SetWorldLocation(bGround ? P + FVector(0, 0, 20) : FVector(P.X, P.Y, G.Z + 20.f));
			const FVector Out = (P - GetActorLocation()).GetSafeNormal2D() * 320.f;
			S->SetVariableVec3(TEXT("WindVelocity"), V * 0.14f + Out);
			S->SetVariableFloat(TEXT("Rate"), bSeen ? 0.f : Slide * FMath::Clamp(V.Size2D() / 125.f, 12.f, 38.f));
			S->SetVariableFloat(TEXT("GritRate"), 46.f * Slide);
		}
	}
	if (bWrecked)
	{
		SinceWreck += DeltaTime;
		if (bFelled && !bShed && SinceWreck > 0.55f)
		{
			// the weapon comes out and the frame gives: a plate drops, sparks run down it
			bShed = true;
			const FVector Mid = MiddleOf(this);
			Duel->Effect(TEXT("NS_DH_KillSparks"), Mid + FVector(0, 0, 120), (FVector(0, 0, 0.3) - FellWay * 0.6 + GetActorRightVector() * FellSide).GetSafeNormal(), 0.5f);
			if (UDHBlastSubsystem* B = UDHBlastSubsystem::Get(this))
			{
				B->Plates(Mid + FVector(0, 0, 160), 1, 420.f, 130.f, GetActorRightVector() * FellSide);
				B->Chips(Mid, 5, 600.f, 11.f);
			}
			FDHStock::Play(this, FDHStock::Sound(TEXT("SW_DH_ExePlate")) ? TEXT("SW_DH_ExePlate") : TEXT("SW_DH_Stagger"), Mid, 0.6f, 1.f, 16000.f);
		}
		if (bFelled && !bBlown && SinceWreck > UDHMechDuel::Rules().SlumpTime)
		{
			Blow();
		}
	}
	HitMark = FMath::Max(HitMark - DeltaTime * 2.f, 0.f);
}

// ---------------------------------------------------------------------------------------------- camera
void ADHMech::Behold(float Times, float Seconds, const FVector& What)
{
	BeholdTimes = Times;
	BeholdLeft = Seconds;
	BeholdWhat = What;
}

void ADHMech::View(APlayerController* P, float DeltaTime)
{
	const FVector V = GetVelocity();
	const bool bAir = !GetCharacterMovement()->IsMovingOnGround();
	const float March = FMath::Clamp(V.Size2D() / FMath::Max(MarchSpeed, 1.f), 0.f, 1.f);
	const float Fast = FMath::Clamp((V.Size2D() - MarchSpeed) / FMath::Max(BoostSpeed - MarchSpeed, 1.f), 0.f, 1.5f);
	Pullback.Step(0.f, 26.f, 9.f, DeltaTime);
	Wide.Step(0.f, 60.f, 11.f, DeltaTime);
	// the view answers to what the machine really does: it falls back under thrust, closes up in braking, widens with speed and leans into a turn
	const FVector Gain = DeltaTime > 0.f ? (V - ViewV) / DeltaTime : FVector::ZeroVector;
	ViewV = V;
	const FVector Ahead = V.SizeSquared2D() > 1e4 ? V.GetSafeNormal2D() : GetActorForwardVector(), Right = FRotator(0., P->GetControlRotation().Yaw + 90., 0.).Vector();
	Ride.Step(SpeedLook, V.Size2D() / FMath::Max(BoostSpeed, 1.f), Gain | Ahead, FMath::Clamp((Gain | Right) / FMath::Max(SpeedLook.FullPush, 1.f), -1., 1.), DeltaTime);

	// walking it stands back a little, boosting it falls behind and opens up, and for a great gun it settles in low beside the barrel
	float Times = 1.f + 0.06f * March + SpeedLook.Behind * FMath::Min(SpeedShare, 1.2f) + (bAir ? 0.12f : 0.f);
	// firing, it draws in a little; sighting closely it narrows
	Zoom = FMath::FInterpConstantTo(Zoom, bZoom ? 1.f : 0.f, DeltaTime, 6.f);
	Focus = FMath::FInterpConstantTo(Focus, Order.bMain || Order.bSecond ? 1.f : 0.f, DeltaTime, Order.bMain || Order.bSecond ? 5.f : 0.9f);
	ShoulderNow = FMath::FInterpTo(ShoulderNow, Shoulder, DeltaTime, 7.f);
	const float Near = FMath::Max(FMath::SmoothStep(0.f, 1.f, Focus) * 0.6f, Zoom);
	Times = FMath::Lerp(Times, 0.86f, Near);
	FVector Offset = ArmOffset;
	float Fov = FMath::Lerp(FieldOfView + 1.5f * March + Ride.Wide.X, FieldOfView - 5.f, Near);
	Offset.Z -= Ride.Low.X * (1.f - Near);
	Fov *= FMath::Lerp(1.f, ZoomView, FMath::SmoothStep(0.f, 1.f, Zoom));
	float Quick = 3.2f;
	const float Charge = Dragon ? Dragon->GetCharge() : 0.f;
	float Brace = 0.f;
	for (const UDHMechWeapon* W : Weapons)
	{
		Brace = W && W->bPlants ? FMath::Max(Brace, W->GetWind()) : Brace;
	}
	if (Charge > 0.f || Brace > 0.05f)
	{
		const float K = FMath::Max(Charge, Brace * 0.7f);
		Times *= FMath::Lerp(1.f, 0.74f, K);
		Offset += FVector(0, ArmOffset.Y * 0.12f, -ArmOffset.Z * 0.2f) * K;
		Fov -= 10.f * K;
	}
	BeholdLeft = FMath::Max(BeholdLeft - DeltaTime, 0.f);
	BeholdNow = FMath::FInterpTo(BeholdNow, BeholdLeft > 0.f ? BeholdTimes : 1.f, DeltaTime, BeholdLeft > 0.f ? 1.5f : 0.7f);
	if (BeholdNow > 1.02f)
	{
		Times *= BeholdNow;
		Offset.Z += ArmOffset.Z * 0.6f * (BeholdNow - 1.f);
		Offset.Y *= FMath::Max(2.f - BeholdNow, 0.f);
		Fov += 13.f * FMath::Min(BeholdNow - 1.f, 1.f);
	}
	ArmNow = FMath::FInterpTo(ArmNow, ArmLength * Times, DeltaTime, Quick) + Pullback.X * DeltaTime * 6.f;
	Arm->TargetArmLength = ArmNow + Ride.Back.X * (1.f - Near);
	Offset.Y *= ShoulderNow;
	// going to the side it stands on, it would run out of the picture ahead of the view: the shoulder gives that way back
	const float Over = FMath::Sign(float(Offset.Y)), Aside = -Over * float(V | Right);
	if (Aside > 0.f)
	{
		const float Lag = FMath::Min(Aside / FMath::Max(Arm->CameraLagSpeed, 1.f), Arm->CameraLagMaxDistance);
		Offset.Y -= Over * FMath::Min(FDHFeel::Air(TEXT("Keep"), 0.85f) * Lag, FMath::Abs(float(Offset.Y)));
	}
	Arm->SocketOffset = FMath::VInterpTo(Arm->SocketOffset, Offset, DeltaTime, 9.f);
	// Looking up, the view would sink into the sand behind the machine and be pushed up against its back: the whole arm rises instead
	const float Up = FMath::DegreesToRadians(FRotator::NormalizeAxis(P->GetControlRotation().Pitch));
	const float High = GetSimpleCollisionHalfHeight() + Arm->SocketOffset.Z * FMath::Cos(Up) - Arm->TargetArmLength * FMath::Sin(Up);
	Arm->TargetOffset = FVector(0, 0, FMath::Max(300.f - High, 0.f));
	// where there is no room for the arm at all, the machine is not drawn for its own pilot rather than fill the screen
	const bool bClose = FVector::Dist(Camera->GetComponentLocation(), GetActorLocation()) < GetSimpleCollisionRadius() * 1.7f;
	if (GetMesh()->bOwnerNoSee != bClose)
	{
		GetMesh()->SetOwnerNoSee(bClose);
	}
	// at speed the machine runs ahead of the view before it is caught up with
	Arm->CameraLagSpeed = FMath::FInterpTo(Arm->CameraLagSpeed, FMath::Lerp(8.f, 9.5f, FMath::Min(Fast, 1.f)), DeltaTime, 3.f);
	Camera->SetFieldOfView(FMath::Clamp(FMath::FInterpTo(Camera->FieldOfView, Fov, DeltaTime, Zoom > 0.f ? 10.f : 4.f) + Wide.X * DeltaTime * 8.f, 34.f, 112.f));
}

void ADHMech::CalcCamera(float DeltaTime, FMinimalViewInfo& OutResult)
{
	Super::CalcCamera(DeltaTime, OutResult);
	OutResult.Rotation.Roll += Ride.Roll.X * (1.f - Zoom) * (1.f - Duel->Hides());
	Duel->View(DeltaTime, OutResult);
}

// ---------------------------------------------------------------------------------------------- friend and foe
bool ADHMech::IsStanding(const AActor* Who)
{
	if (const ADHMech* M = Cast<ADHMech>(Who))
	{
		return !M->bWrecked;
	}
	if (const ADHHoverVehicle* V = Cast<ADHHoverVehicle>(Who))
	{
		return !V->IsWrecked();
	}
	const UDHVitalsComponent* V = Who && !Who->IsHidden() ? UDHVitalsComponent::Of(Who) : nullptr;
	return V ? V->IsAlive() : Who && !Who->IsHidden() && Who->IsA<APawn>();
}

uint8 ADHMech::TeamOf(const AActor* Who)
{
	if (const ADHMech* M = Cast<ADHMech>(Who))
	{
		return M->Team;
	}
	if (const ADHHoverVehicle* H = Cast<ADHHoverVehicle>(Who))
	{
		return H->Team;
	}
	const UDHVitalsComponent* V = Who ? UDHVitalsComponent::Of(Who) : nullptr;
	return V ? V->Team : 0;
}

FVector ADHMech::MiddleOf(const AActor* Who)
{
	if (const ADHMech* M = Cast<ADHMech>(Who))
	{
		return M->GetActorLocation() + FVector(0, 0, M->GetSimpleCollisionHalfHeight() * 0.35f + M->Knees.X * 0.5f);
	}
	if (const ADHAvocet* A = Cast<ADHAvocet>(Who))
	{
		// on one knee behind a wall she is lower than her capsule says
		return A->Cover->Middle();
	}
	return Who ? Who->GetActorLocation() : FVector::ZeroVector;
}

TArray<AActor*> ADHMech::FoesOf(const AActor* Me, uint8 Team, float Reach)
{
	TArray<AActor*> Out;
	for (TActorIterator<APawn> It(Me->GetWorld()); It; ++It)
	{
		APawn* A = *It;
		if (A == Me || TeamOf(A) == Team || !IsStanding(A) || FVector::DistSquared(A->GetActorLocation(), Me->GetActorLocation()) > FMath::Square(Reach))
		{
			continue;
		}
		// an empty machine is nobody's enemy
		const bool bMachine = A->IsA<ADHMech>() || A->IsA<ADHHoverVehicle>() || !UDHVitalsComponent::Of(A);
		const ADHMech* M = Cast<ADHMech>(A);
		const ADHHoverVehicle* H = Cast<ADHHoverVehicle>(A);
		if (bMachine && !A->GetController() && !(M && M->bAIEnabled) && !(M && M->Team != 0) && !(H && H->bAIEnabled))
		{
			continue;
		}
		Out.Add(A);
	}
	return Out;
}

bool ADHMech::Strikes(const FVector& From, const FVector& To, float Near, FHitResult& Hit) const
{
	if (!IsPlayerControlled())
	{
		return false;
	}
	for (TActorIterator<ADHMech> It(GetWorld()); It; ++It)
	{
		ADHMech* M = *It;
		if (M == this || M->bWrecked || M->Team == Team)
		{
			continue;
		}
		const float Wide2 = M->GetSimpleCollisionRadius(), Half = FMath::Max(M->GetSimpleCollisionHalfHeight() - Wide2, 1.f);
		FVector OnShot, OnBody;
		FMath::SegmentDistToSegmentSafe(From, To, M->GetActorLocation() - FVector(0, 0, Half), M->GetActorLocation() + FVector(0, 0, Half), OnShot, OnBody);
		if (FVector::DistSquared(OnShot, OnBody) < FMath::Square(Wide2 * 0.85f + Near))
		{
			Hit = FHitResult(M, M->GetMesh(), OnShot, (OnShot - OnBody).GetSafeNormal(UE_SMALL_NUMBER, (From - To).GetSafeNormal()));
			return true;
		}
	}
	return false;
}

void ADHMech::SetLock(AActor* Who, bool bAtOnce)
{
	if (Lock.Get() != Who)
	{
		Lock = Who;
		LockFor = 0.f;
	}
	if (bAtOnce && Who)
	{
		LockFor = LockTime;
	}
}

void ADHMech::Seek(APlayerController* P, float DeltaTime)
{
	SinceScan += DeltaTime;
	AActor* T = Lock.Get();
	if (T && (!IsStanding(T) || FVector::DistSquared(T->GetActorLocation(), GetActorLocation()) > FMath::Square(LockRange * 1.15f)))
	{
		SetLock(nullptr, false);
		T = nullptr;
	}
	const float Before = LockFor;
	LockFor += T ? DeltaTime : 0.f;
	if (P && T && Before < LockTime && LockFor >= LockTime)
	{
		FDHStock::Play(this, TEXT("SW_DH_Lock"), GetActorLocation(), 0.6f, 1.f, 20000.f);
	}
	if (!P || SinceScan < 0.12f || (bTrack && T))
	{
		return;
	}
	SinceScan = 0.f;
	// the enemy nearest the middle of the view
	FVector Eye;
	FRotator R;
	P->GetPlayerViewPoint(Eye, R);
	const FVector Dir = R.Vector();
	const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHSeek), false, this);
	AActor* Best = nullptr;
	float Least = LockAngle;
	for (AActor* A : Foes(LockRange))
	{
		const FVector To = MiddleOf(A) - Eye;
		// what already is held is let go less easily, and machines come before men
		const float Off = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp<float>(To.GetSafeNormal() | Dir, -1.f, 1.f))) * (A == T ? 0.6f : 1.f) + (A->IsA<ADHMech>() ? 0.f : 1.5f);
		if (Off < Least)
		{
			FHitResult H;
			if (Seeing > 0.f || !GetWorld()->LineTraceSingleByObjectType(H, Eye, Eye + To, FCollisionObjectQueryParams(ECC_WorldStatic), Q))
			{
				Least = Off;
				Best = A;
			}
		}
	}
	SetLock(Best, false);
}

// ---------------------------------------------------------------------------------------------- in and out
bool ADHMech::Claims(const APawn* Who, const FVector& Other)
{
	if (!Who || Who->IsA<ADHMech>())
	{
		return true;
	}
	const float D = FVector::DistSquared2D(Who->GetActorLocation(), Other);
	for (TActorIterator<ADHMech> It(Who->GetWorld()); It; ++It)
	{
		const float Mine = FVector::DistSquared2D(Who->GetActorLocation(), It->GetActorLocation());
		if (!It->bWrecked && !It->bAIEnabled && !It->bArriving && !It->GetController() && Mine < D && Mine < FMath::Square(It->BoardDistance) && !UDHStreetsSubsystem::Forbids(*It))
		{
			return true;
		}
	}
	return false;
}

bool ADHMech::NearestToPlayer(const APawn* Me) const
{
	if (!Me || Me->IsA<ADHMech>() || Me->IsA<ADHHoverVehicle>() || !Me->IsA<ACharacter>() || !UDHVitalsComponent::Of(Me))
	{
		return false;
	}
	const float D = FVector::DistSquared2D(Me->GetActorLocation(), GetActorLocation());
	if (D > FMath::Square(BoardDistance) || UDHStreetsSubsystem::Forbids(this))
	{
		return false;
	}
	for (TActorIterator<APawn> It(GetWorld()); It; ++It)
	{
		if (*It != this && *It != Me && !It->GetController() && (It->IsA<ADHMech>() || It->IsA<ADHHoverVehicle>()) && FVector::DistSquared2D(Me->GetActorLocation(), It->GetActorLocation()) < D && !UDHStreetsSubsystem::Forbids(*It))
		{
			return false;
		}
	}
	return true;
}

void ADHMech::Board(APlayerController* Player)
{
	if (!Player || bWrecked || UDHStreetsSubsystem::Forbids(this))
	{
		return;
	}
	Driver = Player->GetPawn();
	Player->Possess(this);
	Player->SetControlRotation(FRotator(-8.f, GetActorRotation().Yaw, 0.f));
	Team = 0;
	bAIEnabled = false;
	if (Driver)
	{
		if (ADHAvocet* A = Cast<ADHAvocet>(Driver); A && (A->GetDragon() || A->bKeepsDragon))
		{
			// what she carried is hung on the machine
			A->TakeDragon(false);
			A->bKeepsDragon = false;
			CarryDragon(true);
		}
		Driver->SetActorHiddenInGame(true);
		Driver->SetActorEnableCollision(false);
		if (ACharacter* C = Cast<ACharacter>(Driver))
		{
			C->GetCharacterMovement()->StopMovementImmediately();
			C->GetCharacterMovement()->DisableMovement();
		}
		Driver->AttachToComponent(RootComponent, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
	}
	FDHStock::Play(this, TEXT("SW_DH_PowerUp"), GetActorLocation(), 0.9f, 1.f, 12000.f);
}

void ADHMech::Leave()
{
	APlayerController* Player = Cast<APlayerController>(GetController());
	if (!Player || !IsValid(Driver) || (Dragon && Dragon->IsBusy() && !bWrecked))
	{
		return;
	}
	Driver->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
	const FVector Out = GetActorLocation() - GetActorRightVector() * (GetSimpleCollisionRadius() + 260.f + Driver->GetSimpleCollisionRadius());
	FVector G, N;
	FDHStock::Ground(GetWorld(), Out, G, N, 900.f, 9000.f);
	Driver->SetActorLocationAndRotation(G + FVector(0, 0, Driver->GetSimpleCollisionHalfHeight() + 5.f), FRotator(0, GetActorRotation().Yaw, 0), false, nullptr, ETeleportType::TeleportPhysics);
	Driver->SetActorHiddenInGame(false);
	Driver->SetActorEnableCollision(true);
	if (ACharacter* C = Cast<ACharacter>(Driver))
	{
		C->GetCharacterMovement()->SetMovementMode(MOVE_Falling);
	}
	APawn* Who = Driver;
	Driver = nullptr;
	if (UDHVitalsComponent* V = bWrecked ? UDHVitalsComponent::Of(Who) : nullptr)
	{
		// thrown clear: what still flies towards the wreck is not meant for her
		V->Spare(3.f);
	}
	Player->Possess(Who);
}

void ADHMech::PossessedBy(AController* NewController)
{
	Super::PossessedBy(NewController);
	SinceBoarding = 0.f;
}

void ADHMech::UnPossessed()
{
	Super::UnPossessed();
	SinceBoarding = 0.f;
	Order = FDHMechOrder();
	SetLock(nullptr, false);
}

ADHDragonsFire* ADHMech::CarryDragon(bool bCarry)
{
	if (!bCarry && Dragon)
	{
		Dragon->Destroy();
		Dragon = nullptr;
	}
	else if (bCarry && !Dragon && !bWrecked)
	{
		Dragon = ADHDragonsFire::Make(this, true);
	}
	return Dragon;
}

// ---------------------------------------------------------------------------------------------- on screen
void ADHMech::OnHud(AHUD* Hud, UCanvas* Canvas)
{
	if (!Hud || !Canvas || Hud->GetWorld() != GetWorld() || UDHTitleSubsystem::Covers(GetWorld()) || bWrecked)
	{
		return;
	}
	const float Scale = Canvas->SizeY / 900.f;
	APlayerController* P = Hud->GetOwningPlayerController();
	const UDHCombatTestSubsystem* Bench = GetWorld()->GetSubsystem<UDHCombatTestSubsystem>();
	if (P && P == GetController() && !(Bench && Bench->IsMenuOpen()))
	{
		if (Duel->Hides() < 0.35f)
		{
			DrawPanel(Canvas, P, Scale);
		}
		Duel->Draw(Canvas, Scale);
	}
	else if (P && P != GetController() && !bAIEnabled && !bArriving && NearestToPlayer(P->GetPawn()))
	{
		FCanvasTextItem T(FVector2D(Canvas->SizeX * 0.5f, Canvas->SizeY * 0.78f), FText::Format(NSLOCTEXT("DH", "BoardMech", "{1}   Climb into the {0}"), DisplayName, FDHKeys::Label(EDHAct::Use)), GEngine->GetMediumFont(), DHCombatDraw::Paper(0.95f));
		T.Scale = FVector2D(1.6f * Scale);
		T.bCentreX = true;
		T.EnableShadow(DHCombatDraw::Ink(0.8f));
		Canvas->DrawItem(T);
	}
}

void ADHMech::DrawPanel(UCanvas* Canvas, APlayerController* P, float Scale)
{
	using namespace DHCombatDraw;
	UFont* Font = GEngine->GetMediumFont();
	const auto Say = [&](const FVector2D& At, const FText& Words, float Size, const FLinearColor& C, bool bCentre = false, bool bRight = false)
	{
		FVector2D Where = At;
		if (bRight)
		{
			float W = 0.f, H = 0.f;
			Canvas->TextSize(Font, Words.ToString(), W, H, Size * Scale, Size * Scale);
			Where.X -= W;
		}
		FCanvasTextItem T(Where, Words, Font, C);
		T.Scale = FVector2D(Size * Scale);
		T.bCentreX = bCentre;
		T.bOutlined = true;
		T.OutlineColor = Ink(0.9f);
		Canvas->DrawItem(T);
	};
	const auto Strip = [&](const FVector2D& At, float W, float H, float K, const FLinearColor& C)
	{
		Box(Canvas, At - FVector2D(2, 2) * Scale, FVector2D(W + 4 * Scale, H + 4 * Scale), Ink(0.8f));
		Box(Canvas, At, FVector2D(W * FMath::Clamp(K, 0.f, 1.f), H), C);
	};
	// ---- the machine, bottom left
	const float Hp = Health->Health / FMath::Max(Health->MaxHealth, 1.f);
	FVector2D At(48.f * Scale, Canvas->SizeY - 160.f * Scale);
	const FText Own = Hint();									// what only this machine can do has a line to itself, above the panel
	if (!Own.IsEmpty())
	{
		Say(At - FVector2D(0, 34.f * Scale), Own, 0.85f, Paper(0.8f));
	}
	Box(Canvas, At - FVector2D(16, 12) * Scale, FVector2D(400.f, 146.f) * Scale, Ink(0.5f));
	Say(At, DisplayName, 1.25f, Paper(0.95f));
	Say(At + FVector2D(300.f * Scale, 0), FText::FromString(FString::Printf(TEXT("%d km/h"), FMath::RoundToInt32(GetVelocity().Size2D() * 0.036))), 1.25f, Paper(0.95f), false, true);
	At.Y += 30.f * Scale;
	Strip(At, 300.f * Scale, 12.f * Scale, Hp, Hp > 0.3f ? Red(0.95f) : Hex(TEXT("D8472A"), 0.6f + 0.4f * FMath::Sin(Clock * 9.f)));
	Say(At + FVector2D(306.f, -3.f) * Scale, FText::AsNumber(FMath::CeilToInt(Health->Health)), 0.9f, Paper(0.9f));
	At.Y += 24.f * Scale;
	Strip(At, 300.f * Scale, 7.f * Scale, GetEnergy(), bSpent ? Hex(TEXT("8A8F86"), 0.9f) : Hex(TEXT("5E8FA8"), 0.95f));
	Say(At + FVector2D(306.f, -5.f) * Scale, NSLOCTEXT("DH", "MechEnergy", "Boost"), 0.8f, Paper(0.8f));
	At.Y += 18.f * Scale;
	Strip(At, 300.f * Scale, 7.f * Scale, Heat / 100.f, bOverheated ? Hex(TEXT("E2572B"), 0.6f + 0.4f * FMath::Sin(Clock * 12.f)) : Hex(TEXT("D89A3C"), 0.95f));
	Say(At + FVector2D(306.f, -5.f) * Scale, bOverheated ? NSLOCTEXT("DH", "MechHot", "Overheated") : NSLOCTEXT("DH", "MechHeat", "Heat"), 0.8f, bOverheated ? Hex(TEXT("F0A070")) : Paper(0.8f));
	Say(At + FVector2D(0, 20.f * Scale), FText::Format(NSLOCTEXT("DH", "MechKeysAll", "{0} boost    {1} dodge    {2} jump, hold to hover    {3} zoom"), FDHKeys::Label(EDHAct::Boost), FDHKeys::Label(EDHAct::MechDodge), FDHKeys::Label(EDHAct::MechJump), FDHKeys::Label(EDHAct::MechZoom)), 0.78f, Paper(0.8f));
	Say(At + FVector2D(0, 37.f * Scale), FText::Format(NSLOCTEXT("DH", "MechKeysMore", "{0} hold the view on the enemy    {1} climb out    {2} watch"), FDHKeys::Label(EDHAct::MechLock), FDHKeys::Label(EDHAct::Use), FDHKeys::Label(EDHAct::Watch)), 0.78f, Paper(0.8f));

	// ---- weapons, bottom right
	static const EDHAct Names[] = {EDHAct::MechMain, EDHAct::MechSecond, EDHAct::MechMissiles, EDHAct::MechMelee};
	FVector2D W(Canvas->SizeX - 48.f * Scale, Canvas->SizeY - 60.f * Scale);
	const auto Row = [&](EDHAct Key, const FText& Name, float Ready, const FString& Extra, bool bHot)
	{
		Say(W - FVector2D(0, 6.f * Scale), FText::FromString(FString::Printf(TEXT("%s%s   %s"), *Name.ToString(), *Extra, *FDHKeys::Label(Key).ToString())), 1.f, bHot ? Hex(TEXT("F0A070")) : Paper(Ready >= 1.f ? 0.95f : 0.6f), false, true);
		Strip(W + FVector2D(-190.f, 14.f) * Scale, 190.f * Scale, 4.f * Scale, Ready, Ready >= 1.f ? Paper(0.9f) : Hex(TEXT("D89A3C"), 0.9f));
		W.Y -= 36.f * Scale;
	};
	const float Rows = 36.f * (Weapons.Num() + (Dragon ? 1 : 0));
	Box(Canvas, W + FVector2D(-236.f, 30.f - Rows) * Scale, FVector2D(252.f, Rows) * Scale, Ink(0.5f));
	if (Dragon)
	{
		Row(EDHAct::MechDragon, NSLOCTEXT("DH", "DragonsFire", "Dragon's Fire"), Dragon->GetReady(), TEXT(""), Dragon->GetCharge() > 0.f);
	}
	for (int32 i = Weapons.Num() - 1; i >= 0; --i)
	{
		if (const UDHMechWeapon* X = Weapons[i])
		{
			Row(Names[i], X->Title, X->Ready(), X->Magazine > 1 ? FString::Printf(TEXT("  %d"), X->GetRounds()) : FString(), X->GetWind() > 0.02f);
		}
	}

	// ---- the sight: where the view points, and where the main gun really does
	const FVector2D C(Canvas->SizeX * 0.5f, Canvas->SizeY * 0.5f);
	const FVector Mark = Canvas->Project(Sight);
	const FVector2D S = Mark.Z > 0.f ? FVector2D(Mark.X, Mark.Y) : C;
	const auto Cross = [&](const FVector2D& O, float R, const FLinearColor& Colour)
	{
		for (int32 q = 0; q < 2; ++q)
		{
			const FLinearColor X = q ? Colour : Ink(0.8f);
			const float T = (q ? 2.f : 5.f) * Scale;
			Line(Canvas, O + FVector2D(-R, 0), O + FVector2D(-R * 0.4f, 0), X, T);
			Line(Canvas, O + FVector2D(R * 0.4f, 0), O + FVector2D(R, 0), X, T);
			Line(Canvas, O + FVector2D(0, R * 0.4f), O + FVector2D(0, R), X, T);
		}
	};
	Cross(S, 17.f * Scale, Under.IsValid() ? Hex(TEXT("E8553A")) : Paper(0.95f));
	const auto Ring = [&](const FVector2D& O, float R, const FLinearColor& Colour, float From, float To, float T)
	{
		const int32 N = FMath::Max(FMath::RoundToInt(40 * (To - From)), 2);
		for (int32 i = 0; i < N; ++i)
		{
			const float A = (FMath::Lerp(From, To, static_cast<float>(i) / N) - 0.25f) * UE_TWO_PI, B = (FMath::Lerp(From, To, static_cast<float>(i + 1) / N) - 0.25f) * UE_TWO_PI;
			Line(Canvas, O + FVector2D(FMath::Cos(A), FMath::Sin(A)) * R, O + FVector2D(FMath::Cos(B), FMath::Sin(B)) * R, Colour, T * Scale);
		}
	};
	if (const UDHMechWeapon* Main = Weapon(EDHMechWeaponSlot::Main); Main && Main->Muzzles.Num())
	{
		const FName Bone = Main->Muzzles[0];
		const FVector From = PlaceOf(Bone);
		const FVector Hits = Canvas->Project(From + WayOf(Bone, Main->Facing.GetSafeNormal()) * FMath::Max<float>(FVector::Dist(From, AimPoint), 500.f));
		if (Hits.Z > 0.f && !(Cast<UDHMechCannon>(Main) && Cast<UDHMechCannon>(Main)->bLobs))
		{
			Ring(FVector2D(Hits.X, Hits.Y), 9.f * Scale, Ink(0.8f), 0.f, 1.f, 4.5f);
			Ring(FVector2D(Hits.X, Hits.Y), 9.f * Scale, Main->Ready() >= 1.f ? Paper(0.95f) : Hex(TEXT("D89A3C")), 0.f, 1.f, 2.f);
		}
		if (Main->Ready() < 1.f)
		{
			Ring(S, 27.f * Scale, Hex(TEXT("D89A3C"), 0.9f), 0.f, Main->Ready(), 3.f);
		}
	}
	if (Dragon && Dragon->GetCharge() > 0.f)
	{
		Ring(S, 46.f * Scale, Ink(0.8f), 0.f, 1.f, 9.f);
		Ring(S, 46.f * Scale, Hex(TEXT("F4E27A")), 0.f, Dragon->GetCharge(), 5.f);
	}

	// ---- the enemy held by the sensors, and all of them after a sweep
	const auto Bracket = [&](const AActor* A, float K, const FLinearColor& Colour)
	{
		const FVector M = MiddleOf(A);
		const FVector O = Canvas->Project(M);
		if (O.Z <= 0.f)
		{
			return;
		}
		const FVector Top = Canvas->Project(M + FVector(0, 0, FMath::Max(A->GetSimpleCollisionHalfHeight(), 90.f)));
		const float R = FMath::Clamp<float>(FMath::Abs(O.Y - Top.Y) * 1.2f, 15.f * Scale, 130.f * Scale) * K;
		for (int32 q = 0; q < 2; ++q)
		{
			for (int32 i = 0; i < 4; ++i)
			{
				const FVector2D Way(i & 1 ? 1.f : -1.f, i & 2 ? 1.f : -1.f), Corner = FVector2D(O.X, O.Y) + Way * R;
				Line(Canvas, Corner, Corner - FVector2D(Way.X * R * 0.45f, 0), q ? Colour : Ink(0.8f), (q ? 2.f : 5.f) * Scale);
				Line(Canvas, Corner, Corner - FVector2D(0, Way.Y * R * 0.45f), q ? Colour : Ink(0.8f), (q ? 2.f : 5.f) * Scale);
			}
		}
		const FText Far = FText::FromString(FString::Printf(TEXT("%d m"), FMath::RoundToInt32(FVector::Dist(M, GetActorLocation()) * 0.01)));
		Say(FVector2D(O.X, O.Y + R + 4.f * Scale), Far, 0.85f, Colour, true);
	};
	if (Seeing > 0.f)
	{
		for (const AActor* A : Foes(LockRange * 1.5f))
		{
			if (A != Lock.Get())
			{
				Bracket(A, 1.f, Hex(TEXT("8FB7C4"), 0.75f));
			}
		}
	}
	if (const AActor* T = Lock.Get())
	{
		const float K = FMath::Clamp(LockFor / FMath::Max(LockTime, 0.01f), 0.f, 1.f);
		Bracket(T, FMath::Lerp(1.7f, 1.f, K), IsLocked() ? Hex(TEXT("E8553A")) : Paper(0.9f));
		if (const UDHHealthComponent* H = T->FindComponentByClass<UDHHealthComponent>())
		{
			const FVector O = Canvas->Project(MiddleOf(T) + FVector(0, 0, T->GetSimpleCollisionHalfHeight() * 1.5f));
			if (O.Z > 0.f)
			{
				Bar(Canvas, FVector2D(O.X - 60.f * Scale, O.Y - 22.f * Scale), FVector2D(120.f, 8.f) * Scale, H->Health / FMath::Max(H->MaxHealth, 1.f), 0.95f);
			}
		}
	}
	if (HitMark > 0.f)
	{
		const float B = 14.f * Scale;
		const FLinearColor Edge = Hex(TEXT("B5402A"), 0.55f * HitMark);
		Box(Canvas, FVector2D(0, 0), FVector2D(Canvas->SizeX, B), Edge);
		Box(Canvas, FVector2D(0, Canvas->SizeY - B), FVector2D(Canvas->SizeX, B), Edge);
		Box(Canvas, FVector2D(0, 0), FVector2D(B, Canvas->SizeY), Edge);
		Box(Canvas, FVector2D(Canvas->SizeX - B, 0), FVector2D(B, Canvas->SizeY), Edge);
	}
}
