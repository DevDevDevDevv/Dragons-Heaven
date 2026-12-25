#include "DHAvocetAnimInstance.h"

#include "DHVitalsComponent.h"
#include "Algo/Find.h"
#include "DHPair.h"

#include "DHAirship.h"

#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "Animation/AttributesRuntime.h"
#include "Components/SkeletalMeshComponent.h"
#include "DHArmsComponent.h"
#include "DHFightComponent.h"
#include "DHFighter.h"
#include "DHFighterBrain.h"
#include "DHGunComponent.h"
#include "DHMoveSet.h"
#include "DHPhysiqueComponent.h"
#include "DHWeaponData.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"

static FDHSpringChain Chain(std::initializer_list<const TCHAR*> Bones, float Stiffness, float Damping, float Gravity, float Air, float Radius, float Limit, bool bWhenSeated, float Catch = 0.f, float Lift = 1.f)
{
	FDHSpringChain C;
	for (const TCHAR* B : Bones)
	{
		C.Bones.Add(B);
	}
	C.Stiffness = Stiffness;
	C.Damping = Damping;
	C.Gravity = Gravity;
	C.Air = Air;
	C.Radius = Radius;
	C.Limit = Limit;
	C.bWhenSeated = bWhenSeated;
	C.Catch = Catch;
	C.Lift = Lift;
	return C;
}

UDHAvocetAnimInstance::UDHAvocetAnimInstance()
{
	Chains.Add(Chain({TEXT("hair_bl1"), TEXT("hair_bl2")}, 260.f, 7.f, 0.12f, 1.3f, 0.f, 42.f, true));
	Chains.Add(Chain({TEXT("hair_bc1"), TEXT("hair_bc2")}, 240.f, 7.f, 0.12f, 1.4f, 0.f, 42.f, true));
	Chains.Add(Chain({TEXT("hair_br1"), TEXT("hair_br2")}, 260.f, 7.f, 0.12f, 1.3f, 0.f, 42.f, true));
	Chains.Add(Chain({TEXT("hair_sl1")}, 320.f, 8.f, 0.1f, 1.1f, 0.f, 24.f, true));
	Chains.Add(Chain({TEXT("hair_sr1")}, 320.f, 8.f, 0.1f, 1.1f, 0.f, 24.f, true));
	// the coat tails are heavy and only trail
	Chains.Add(Chain({TEXT("tail_l_01"), TEXT("tail_l_02"), TEXT("tail_l_03")}, 22.f, 3.f, 1.f, 1.2f, 3.f, 80.f, false, 0.12f, 0.5f));
	Chains.Add(Chain({TEXT("tail_r_01"), TEXT("tail_r_02"), TEXT("tail_r_03")}, 22.f, 3.f, 1.f, 1.2f, 3.f, 80.f, false, 0.12f, 0.5f));
	// the scarf hangs in a breeze and streams out behind her at a run. It comes after the tails, for it lies upon them
	Chains.Add(Chain({TEXT("scarf_01"), TEXT("scarf_02"), TEXT("scarf_03"), TEXT("scarf_04")}, 9.f, 2.4f, 1.f, 2.f, 6.5f, 155.f, true, 0.29f, 0.3f));
	Chains.Add(Chain({TEXT("tabard_01"), TEXT("tabard_02"), TEXT("tabard_03")}, 22.f, 3.2f, 1.f, 1.0f, 2.5f, 80.f, false));
}

static TAutoConsoleVariable<int32> CVarInertia(TEXT("dh.Inertia"), 1, TEXT("1: one fighting move goes over into the next with the body's own momentum. 0: the two are cross-faded"));
static TAutoConsoleVariable<int32> CVarFootLock(TEXT("dh.FootLock"), 1, TEXT("1: in a fight the ball of a foot stays where it was set down until the foot is lifted"));

static float Cycle(float T, const UAnimSequence* A)
{
	return A ? FMath::Fmod(T, A->GetPlayLength()) : 0.f;
}

void UDHAvocetAnimInstance::NativeUpdateAnimation(float Dt)
{
	Super::NativeUpdateAnimation(Dt);
	State.Idle = Idle;
	State.Look = IdleInstruments;
	State.Walk = Walk;
	State.Run = Run;
	State.Sprint = Sprint;
	State.Jump = Jump;
	State.Fall = Fall;
	State.Land = Land;
	State.Sit = Sit;
	State.SitLeft = SitLeft;
	State.SitRight = SitRight;
	State.bSeated = bSeated;
	State.GripAt[0] = GripAt[0];
	State.GripAt[1] = GripAt[1];
	State.GripWeight = bSeated ? 0.f : GripWeight;
	Touches.Update(Dt, GetSkelMeshComponent(), GetProxyOnGameThread<FDHAvocetProxy>().Drawn);
	State.Touch = Touches.Get();
	Clock += Dt;
	State.Wind = Wind * (1.f + 0.55f * FMath::PerlinNoise1D(Clock * 0.7f) + 0.35f * FMath::PerlinNoise1D(Clock * 2.9f + 40.f));
	if (const AActor* Me = GetOwningActor())
	{
		State.Ride += ADHAirship::StepAt(Me, Me->GetActorLocation());
		State.Wind = ADHAirship::WindAt(Me, Me->GetActorLocation(), State.Wind);
	}
	if (bSeated)
	{
		// behind the windscreen: half of the wind of the ride
		State.Wind *= 0.5f;
		if (const AActor* Seat = GetOwningActor())
		{
			State.Wind += Seat->GetVelocity() * 0.5f;
		}
		State.SitTime = Cycle(State.SitTime + Dt, Sit);
		State.Steer = FMath::FInterpTo(State.Steer, FMath::Clamp(Steer, -1.f, 1.f), Dt, 10.f);
		Ride(Dt);
		// past what the trunk turns, the head looks along the gun
		const float Turned = FMath::Clamp(State.RideAim.Yaw * 0.62f, -62.f, 62.f);
		const FRotator Along(FMath::Clamp(State.RideAim.Pitch * 0.7f, -30.f, 35.f), FMath::Clamp(State.RideAim.Yaw - Turned, -62.f, 62.f), 0.f);
		State.Head = FMath::RInterpTo(State.Head, FMath::Lerp(FRotator(0, 10.f * Steer, 0), Along, State.RideWeight), Dt, State.RideWeight > 0.f ? 9.f : 4.f);
		State.Surge = State.Twist = State.Sink = State.Panting = State.Lean = State.FootWeight = State.ActWeight = State.GuardWeight = State.BlockWeight = State.StopWeight = 0.f;
		Face(Dt);
		GetProxyOnGameThread<FDHAvocetProxy>().S = State;
		return;
	}
	const APawn* Pawn = TryGetPawnOwner();
	const ACharacter* Body = Cast<ACharacter>(Pawn);
	if (!bFeels && Pawn)
	{
		if (UDHVitalsComponent* Vital = UDHVitalsComponent::Of(Pawn))
		{
			Vital->OnHit.AddUniqueDynamic(this, &UDHAvocetAnimInstance::Felt);
			bFeels = true;
		}
	}
	const FVector V = Pawn ? Pawn->GetVelocity() : FVector::ZeroVector;
	const float Speed = V.Size2D();
	if (!Physique.IsValid() && Pawn)
	{
		Physique = Pawn->FindComponentByClass<UDHPhysiqueComponent>();
	}
	const bool bFallen = Physique.IsValid() && Physique->IsDown();
	State.LimbWeight = bFallen ? Physique->GetLimbs(State.Limbs) : 0.f;
	State.Floor = bFallen ? Physique->GetFloor() : 0.f;
	if (!Resting.IsValid() && Pawn)
	{
		Resting = Pawn->FindComponentByClass<UDHRestComponent>();
		Covering = Pawn->FindComponentByClass<UDHCoverComponent>();
		Minding = Pawn->FindComponentByClass<UDHFighterBrain>();
		Sneaking = Pawn->FindComponentByClass<UDHSneakComponent>();
	}
	State.Rest = Resting.IsValid() && !bFallen ? Resting->GetPose() : FDHRestPose();
	State.Cover = bFallen ? FDHCoverPose() : Covering.IsValid() ? Covering->GetPose() : Minding.IsValid() ? Minding->GetPose() : FDHCoverPose();
	State.Sneak = Sneaking.IsValid() && !bFallen ? Sneaking->GetPose() : FDHSneakPose();
	const ADHFighter* Taken = Sneaking.IsValid() ? nullptr : Cast<ADHFighter>(Pawn);
	State.LedWeight = 0.f;
	State.Led = Taken ? Taken->GetLed(State.LedTime, State.LedWeight) : nullptr;
	if (const UDHPairSubsystem* Two = !State.Led && !bFallen ? UDHPairSubsystem::Get(Pawn) : nullptr)
	{
		State.Led = Two->Pose(Cast<ACharacter>(Pawn), State.LedTime, State.LedWeight);
	}
	// lying on the ground is not being in the air
	const bool bGrounded = bFallen || !Body || !Body->GetCharacterMovement() || Body->GetCharacterMovement()->IsMovingOnGround();

	// ---- on the ground: step length grows from the walk's to the run's, so the feet keep up with the sand
	State.IdleTime = Cycle(State.IdleTime + Dt, Idle);
	// she comes to rest more slowly than she sets off: cut short, the step she is in would snap into the stance
	const float Going = FMath::Clamp(Speed / (WalkSpeed * 0.8f), 0.f, 1.f);
	State.MoveWeight = FMath::FInterpTo(State.MoveWeight, Going, Dt, Going < State.MoveWeight ? 7.f : 12.f);
	State.RunWeight = FMath::FInterpTo(State.RunWeight, FMath::Clamp((Speed - WalkSpeed * 1.15f) / (RunSpeed * 0.85f - WalkSpeed * 1.15f), 0.f, 1.f), Dt, 10.f);
	const float WalkStep = WalkSpeed * (Walk ? Walk->GetPlayLength() : 1.f), RunStep = RunSpeed * (Run ? Run->GetPlayLength() : 1.f);
	State.SprintWeight = FMath::FInterpTo(State.SprintWeight, Sprint ? FMath::Clamp((Speed - RunSpeed * 1.04f) / (SprintSpeed * 0.97f - RunSpeed * 1.04f), 0.f, 1.f) : 0.f, Dt, 7.f);
	const float SprintStep = Sprint ? SprintSpeed * Sprint->GetPlayLength() : RunStep;
	const float Step = FMath::Lerp(FMath::Lerp(WalkStep, RunStep, State.RunWeight), SprintStep, State.SprintWeight) * FMath::Max(State.MoveWeight, 0.5f);
	State.Stride = FMath::Frac(State.Stride + (bGrounded ? Dt * FMath::Max(Speed, WalkSpeed * 0.5f * State.MoveWeight) / FMath::Max(Step, 1.f) : Dt * 0.3f));

	StillFor = Speed < 5.f && bGrounded ? StillFor + Dt : 0.f;
	if (bHoldLook && State.LookTime <= 0.f)
	{
		State.LookTime = 0.5f;
	}
	if (StillFor > LookEvery && State.LookTime <= 0.f)
	{
		State.LookTime = KINDA_SMALL_NUMBER;
	}
	if (State.LookTime > 0.f)
	{
		State.LookTime = bHoldLook ? FMath::Min(State.LookTime + Dt * 2.f, LookHold) : State.LookTime + Dt;
		if (bHoldLook)
		{
			StillFor = 1.f;
		}
		else if (!IdleInstruments || State.LookTime >= IdleInstruments->GetPlayLength() || StillFor <= 0.f)
		{
			State.LookTime = 0.f;
			StillFor = 0.f;
		}
	}
	State.LookWeight = FMath::FInterpTo(State.LookWeight, State.LookTime > 0.f ? 1.f : 0.f, Dt, 6.f);

	// ---- in the air
	if (!bGrounded)
	{
		if (AirFor == 0.f)
		{
			State.JumpTime = V.Z > 100.f ? 0.12f : 10.f;
			State.FallWeight = V.Z > 100.f ? 0.f : 1.f;
		}
		AirFor += Dt;
		State.JumpTime += Dt;
	}
	else if (AirFor > 0.f)
	{
		State.LandWeight = AirFor > 0.25f ? FMath::Clamp(AirFor * 1.1f, 0.35f, 1.f) * (Speed > 200.f ? 0.4f : 1.f) : 0.f;
		State.LandTime = 0.06f;
		AirFor = 0.f;
	}
	State.FallTime = Cycle(State.FallTime + Dt, Fall);
	State.FallWeight = FMath::FInterpTo(State.FallWeight, V.Z < 60.f ? 1.f : 0.f, Dt, 7.f);
	// a step over a ripple in the sand is not a jump
	const bool bAloft = !bGrounded && (AirFor > 0.12f || State.JumpTime < 0.4f);
	State.AirWeight = FMath::FInterpTo(State.AirWeight, bAloft ? 1.f : 0.f, Dt, bGrounded ? 18.f : 14.f);
	if (State.LandWeight > 0.f && bGrounded)
	{
		State.LandTime += Dt;
		if (!Land || State.LandTime >= Land->GetPlayLength())
		{
			State.LandWeight = 0.f;
		}
	}

	// ---- lean into turns
	const float Yaw = Pawn ? Pawn->GetActorRotation().Yaw : 0.f;
	const float Turn = Dt > 0.f ? FMath::FindDeltaAngleDegrees(LastYaw, Yaw) / Dt : 0.f;
	LastYaw = Yaw;
	State.Lean = FMath::FInterpTo(State.Lean, FMath::Clamp(Turn * Speed * 0.00015f, -15.f, 15.f), Dt, 6.f);
	// she looks and turns into a bend with her shoulders before her feet are round it
	State.Twist = FMath::FInterpTo(State.Twist, FMath::Clamp(Turn * 0.05f, -13.f, 13.f) * State.MoveWeight, Dt, 5.f);

	// ---- weight: a start throws the body ahead of the feet, a stop sets it back. Both come to rest without swinging past it:
	// a spring that overshoots looks like a wobble, and after a mere walk there is hardly any weight to catch
	if (Pawn && Dt > 0.f)
	{
		const FVector Ahead = Pawn->GetActorForwardVector();
		const float Pull = FMath::Clamp(float(FVector::DotProduct(V - LastV, Ahead)) / Dt, -2600.f, 2600.f);
		LastV = V;
		Pulled = FMath::FInterpTo(Pulled, bGrounded ? Pull : 0.f, Dt, 14.f);
		const int32 Parts = FMath::Clamp(FMath::CeilToInt(Dt * 120.f), 1, 12);
		const float Bit = FMath::Min(Dt, 0.1f) / Parts;
		const float WantSurge = FMath::Clamp(Pulled * (Pulled < 0.f ? 0.0042f : 0.0060f), -5.f, 8.f), WantSink = FMath::Clamp(FMath::Abs(Pulled) * 0.0018f, 0.f, 3.f);
		for (int32 i = 0; i < Parts; ++i)
		{
			SurgeSpeed += ((WantSurge - State.Surge) * 90.f - SurgeSpeed * 19.5f) * Bit;
			State.Surge += SurgeSpeed * Bit;
			SinkSpeed += ((WantSink - State.Sink) * 110.f - SinkSpeed * 21.5f) * Bit;
			State.Sink += SinkSpeed * Bit;
		}
		State.Surge = FMath::Clamp(State.Surge, -13.f, 13.f);
		State.Sink = FMath::Clamp(State.Sink, -2.f, 7.f);
	}
	// after a run she is out of breath for a while
	State.Panting = FMath::Clamp(State.Panting + Dt * (Speed > RunSpeed * 0.8f ? (Speed > RunSpeed * 1.15f ? 0.22f : 0.09f) : -0.10f), 0.f, 1.f);
	State.Breath = FMath::Fmod(State.Breath + Dt * FMath::Lerp(2.2f, 7.5f, State.Panting), 2.f * UE_PI);

	Fight(Dt, V);

	// ---- the head follows the player's view
	FRotator Want = FRotator::ZeroRotator;
	if (Pawn && Pawn->GetController())
	{
		const FRotator D = (Pawn->GetControlRotation() - Pawn->GetActorRotation()).GetNormalized();
		const float Fade = 1.f - FMath::Clamp((FMath::Abs(D.Yaw) - 95.f) / 45.f, 0.f, 1.f);
		// a move has its own look: a blow is watched home, a fall takes the head with it
		Want = FRotator(FMath::Clamp(D.Pitch + 8.f, -28.f, 28.f) * 0.7f, FMath::Clamp(D.Yaw, -62.f, 62.f), 0.f) * Fade * (1.f - State.LookWeight) * (1.f - State.ActWeight) * (1.f - State.AimWeight) * (1.f - 0.72f * State.Cover.Weight) * (1.f - 0.85f * State.Sneak.Busy);
	}
	State.Head = FMath::RInterpTo(State.Head, Want, Dt, 5.f);
	Feet(Dt, bGrounded && !bFallen);
	Face(Dt);
	// what was worked out just now is drawn in this frame, not the next: a blow has to be on screen when it lands
	GetProxyOnGameThread<FDHAvocetProxy>().S = State;
}

void UDHAvocetAnimInstance::Overlay()
{
	for (int32 i = 0; i < 2; ++i)
	{
		FDHAvocetState::FOver& O = State.Over[i];
		const FDHUpperPose* U = Armory.IsValid() ? &Armory->GetUpper(i) : nullptr;
		O.Clip = U && U->Move ? U->Move->Clip.Get() : nullptr;
		O.Time = U ? U->Time : 0.f;
		O.Weight = U ? U->Weight : 0.f;
		O.Bone = U && U->Move ? U->Move->Branch : NAME_None;
	}
}

void UDHAvocetAnimInstance::Ride(float Dt)
{
	const ACharacter* C = Hands.Get();
	if (!C)
	{
		State.RideWeight = State.Over[0].Weight = State.Over[1].Weight = 0.f;
		return;
	}
	if (!Armory.IsValid())
	{
		Armory = C->FindComponentByClass<UDHArmsComponent>();
		Gunnery = C->FindComponentByClass<UDHGunComponent>();
	}
	Overlay();
	const UDHGunComponent* G = Gunnery.Get();
	if (const UDHWeaponData* W = G ? G->GetGun() : nullptr; W && Moves && Styled != W->Prefix)
	{
		Styled = W->Prefix;
		const FDHMove* M = Moves->Find(FName(*(W->Prefix.ToString() + TEXT("Aim"))));
		State.Aim[1] = M ? M->Clip.Get() : nullptr;
		State.RideBore = G->GetBore();
	}
	State.RideWeight = G ? FMath::SmoothStep(0.f, 1.f, G->GetRaise()) : 0.f;
	State.RideAim = RideAim;
	State.FireTime = G ? G->GetSinceShot() : 100.f;
	State.AimTime = Cycle(State.AimTime + Dt, State.Aim[1]);
}

// ---------------------------------------------------------------------------------------------- where a blow lands
static TAutoConsoleVariable<int32> CVarLand(TEXT("dh.Land"), 1, TEXT("1: a striking hand is brought to the body it is meant for; 0: it goes where it was drawn"));

void UDHAvocetAnimInstance::Lands(const FDHFightPose& P, const UDHFightComponent& F)
{
	State.MeetWeight = 0.f;
	const FDHMove* M = P.Move[1];
	const ACharacter* Him = Cast<ACharacter>(F.GetAim());
	const APawn* Me = TryGetPawnOwner();
	const USkeletalMeshComponent* Mine = GetSkelMeshComponent();
	if (!CVarLand.GetValueOnGameThread() || !M || !M->Strikes() || M->HasTool() || M->Path.Num() < 2 || P.Limb < 0 || P.Limb > 1 || !Him || !Him->GetMesh() || !Me || !Mine)
	{
		Landed = nullptr;
		return;
	}
	const float T = P.Time[1];
	if (Landed != M->Clip || T < LandTime - 0.03f)
	{
		Landed = M->Clip;
		LandAt = -1.f;
	}
	LandTime = T;
	constexpr float Comes = 0.11f, Stays = 0.05f, Goes = 0.13f, Most = 17.f;
	// a hook goes on past him; a straight blow stands in him for as long as it is drawn out, and stays on his surface all that time
	const bool bPast = M->React.ToString().StartsWith(TEXT("Spin")) || M->React == TEXT("Up");
	const float Until = LandAt < 0.f ? M->HitEnd + Stays : bPast ? LandAt + Stays : FMath::Max(LandAt + Stays, M->HitEnd + 0.02f);
	if (T < M->HitStart - Comes || T > Until + Goes)
	{
		return;
	}
	struct FPlace
	{
		FName Bone;
		float Up, R;
	};
	static const FPlace Places[] = {{TEXT("head"), 7.f, 12.5f}, {TEXT("spine_03"), 4.f, 16.f}, {TEXT("spine_02"), 2.f, 15.f}, {TEXT("spine_01"), 0.f, 15.f}};
	const USkeletalMeshComponent* Theirs = Him->GetMesh();
	const auto Middle = [Theirs](const FPlace& Q) { return Theirs->GetSocketLocation(Q.Bone) + Theirs->GetSocketQuaternion(Q.Bone).GetAxisX() * Q.Up; };
	const FTransform& Space = Mine->GetComponentTransform();
	const FVector Ahead = Me->GetActorForwardVector(), Right = Me->GetActorRightVector();
	const auto Drawn = [&](float At)
	{
		const FVector2D D = (M->TravelAt(At) - M->TravelAt(T)) * P.Step[1];
		return Space.TransformPosition(M->PathAt(At)) + Ahead * D.X + Right * D.Y;
	};
	if (LandAt < 0.f || T < LandAt)
	{
		// the first moment the knuckles come to a body's surface; or, if they pass it, the moment they are nearest
		float Best = 1.e9f;
		const int32 Steps = FMath::Clamp(FMath::CeilToInt((M->HitEnd - M->HitStart) * 60.f), 2, 16);
		for (int32 i = 0; i <= Steps && Best > 0.f; ++i)
		{
			const float At = FMath::Lerp(M->HitStart, M->HitEnd, static_cast<float>(i) / Steps);
			const FVector K = Drawn(At);
			for (const FPlace& Q : Places)
			{
				const FVector C = Middle(Q), Off = K - C;
				const float Gap = FMath::Max(static_cast<float>(Off.Size()) - Q.R, 0.f);
				if (Gap < Best)
				{
					Best = Gap;
					LandAt = At;
					LandBone = Q.Bone;
					LandSide = Off.GetSafeNormal(UE_SMALL_NUMBER, -Ahead);
				}
			}
		}
	}
	const FPlace* Q = Algo::FindBy(Places, LandBone, &FPlace::Bone);
	if (!Q || LandAt < 0.f)
	{
		return;
	}
	const FVector Off = Middle(*Q) + LandSide * Q->R - Drawn(T < LandAt ? LandAt : FMath::Min(T, M->HitEnd));
	const float Far = Off.Size();
	const float K = T < LandAt ? FMath::SmoothStep(LandAt - Comes, LandAt, T) : 1.f - FMath::SmoothStep(Until, Until + Goes, T);
	// a blow that misses is not pulled in
	State.MeetWeight = K * P.Cross * P.Weight * (1.f - FMath::SmoothStep(22.f, 34.f, Far));
	State.Meet = Space.InverseTransformVectorNoScale(Off.GetClampedToMaxSize(Most));
}

/** What does not move his feet still shows: whoever is too heavy to flinch gives with the part that was struck. */
void UDHAvocetAnimInstance::Felt(const FDHHit& Hit, EDHReaction Reaction)
{
	if (Reaction != EDHReaction::None || Hit.Damage <= 0.f || Hit.Direction.IsNearlyZero())
	{
		return;
	}
	const USkeletalMeshComponent* Mine = GetSkelMeshComponent();
	FName Bone = TEXT("spine_03");
	float Near = 1.e9f;
	for (const FName B : {FName(TEXT("head")), FName(TEXT("spine_03")), FName(TEXT("spine_02")), FName(TEXT("lowerarm_l")), FName(TEXT("lowerarm_r"))})
	{
		const float D = Mine ? FVector::DistSquared(Mine->GetSocketLocation(B), Hit.Point) : 0.f;
		if (D < Near)
		{
			Near = D;
			Bone = B;
		}
	}
	Nudge(Bone, Hit.Direction, FMath::Clamp(2.5f + Hit.Damage * 0.12f, 2.5f, 8.f));
}

void UDHAvocetAnimInstance::Fight(float Dt, const FVector& V)
{
	const APawn* Pawn = TryGetPawnOwner();
	if (!Fighting.IsValid() && Pawn)
	{
		Fighting = Pawn->FindComponentByClass<UDHFightComponent>();
	}
	const UDHFightComponent* F = Fighting.Get();
	if (!F || !Moves)
	{
		State.ActWeight = State.GuardWeight = State.BlockWeight = State.StopWeight = State.Strafe = 0.f;
		State.AimWeight = State.Over[0].Weight = State.Over[1].Weight = 0.f;
		return;
	}
	const FName Style = F->GetStyle();
	if (!State.Guard[0] || Style != Styled)
	{
		// the stance is the weapon's own where it has one. With the weapon put away its clips are kept a moment longer, to fade out of
		Styled = Style;
		static const TCHAR* Ways[4] = {TEXT("Guard_F"), TEXT("Guard_B"), TEXT("Guard_L"), TEXT("Guard_R")};
		for (int32 k = Style.IsNone() && State.Guard[0] ? 2 : 0; k < 2; ++k)
		{
			const auto Clip = [&](const TCHAR* Name) -> const UAnimSequence* { const FDHMove* M = Moves->Find(FName(Name), k ? Style : FName()); return M ? M->Clip.Get() : nullptr; };
			State.Guard[k] = Clip(TEXT("Guard"));
			State.Block[k] = Clip(TEXT("Block"));
			for (int32 d = 0; d < 4; ++d)
			{
				State.Step[k][d] = Clip(Ways[d]);
			}
		}
		if (!Style.IsNone())
		{
			const FDHMove* M = Moves->Find(FName(*(Style.ToString() + TEXT("Carry"))));
			State.Carry = M ? M->Clip.Get() : nullptr;
			static const TCHAR* Sights[3] = {TEXT("Aim_Down"), TEXT("Aim"), TEXT("Aim_Up")};
			const auto Own = [&](const TCHAR* Name) -> const UAnimSequence* { const FDHMove* Mine = Moves->Find(FName(*(Style.ToString() + Name))); return Mine ? Mine->Clip.Get() : nullptr; };
			for (int32 k = 0; k < 3; ++k)
			{
				State.Aim[k] = Own(Sights[k]);
			}
			State.Fire = Own(TEXT("Fire"));
		}
		if (const FDHMove* M = Moves->Find(TEXT("Guard_F")))
		{
			StepSpeed = FMath::Max(M->Speed, 20.f);
		}
	}
	State.Armed = FMath::FInterpTo(State.Armed, Style.IsNone() ? 0.f : 1.f, Dt, 9.f);
	const FDHFightPose& P = F->GetPose();
	for (int32 i = 0; i < 2; ++i)
	{
		FDHAvocetState::FAct& A = State.Act[i];
		A.Clip = P.Move[i] ? P.Move[i]->Clip.Get() : nullptr;
		A.Time = P.Time[i];
		A.Step = P.Step[i];
		A.bLoop = P.Move[i] && P.Move[i]->bLoop;
		A.bFeet = P.bFeet[i];
	}
	// out of one movement and into the next without a corner at either end
	State.Cross = FMath::SmoothStep(0.f, 1.f, P.Cross);
	State.ActWeight = FMath::SmoothStep(0.f, 1.f, P.Weight);
	// the moment one movement gives way to another, and how long the body has for it
	{
		const FDHAvocetState::FAct& A = State.Act[0];
		const bool bAgain = A.Clip && A.Clip == Shown && !A.bLoop && A.Time < ShownTime - 0.03f;
		bool bAct = A.Clip != nullptr;
		if (A.Clip && A.Clip == Shown && !bAgain)
		{
			bAct = P.Weight < ShownWeight - 1.e-4f ? false : P.Weight > ShownWeight + 1.e-4f ? true : State.bAct;
		}
		if (bAgain || bAct != State.bAct || (A.Clip != Shown && bAct))
		{
			++State.Cut;
			State.Ease = 0.14f;
		}
		const float Rate = Dt > 1.e-4f ? FMath::Max3(P.Cross - ShownCross, FMath::Abs(P.Weight - ShownWeight), 0.f) / Dt : 0.f;
		if (Rate > 0.5f && Rate < 60.f)
		{
			State.Ease = FMath::Clamp(1.4f / Rate, 0.09f, 0.34f);
		}
		State.bAct = bAct;
		Shown = A.Clip;
		ShownTime = A.Time;
		ShownWeight = P.Weight;
		ShownCross = P.Cross;
	}
	State.GuardWeight = P.Guard;
	State.BlockWeight = P.Block;
	State.StrikeLimb = P.Limb;
	State.Stop = P.Stop;
	State.StopWeight = P.StopWeight;
	Lands(P, *F);
	State.GuardTime = Cycle(State.GuardTime + Dt, State.Guard[0]);
	State.BlockTime = Cycle(State.BlockTime + Dt, State.Block[0]);

	// ---- what her hands are doing with what she carries
	if (!Armory.IsValid())
	{
		Armory = Pawn->FindComponentByClass<UDHArmsComponent>();
		Gunnery = Pawn->FindComponentByClass<UDHGunComponent>();
	}
	Overlay();
	const UDHGunComponent* G = Gunnery.Get();
	State.AimWeight = G ? G->GetRaise() : 0.f;
	State.AimPitch = G ? G->GetPitch() : 0.f;
	State.FireTime = G ? G->GetSinceShot() : 100.f;
	State.AimTime = Cycle(State.AimTime + Dt, State.Aim[1]);

	// ---- stepping in the stance: the four ways are mixed by where she is going, seen from where she faces
	State.Strafe = FMath::FInterpTo(State.Strafe, P.bStrafe ? 1.f : 0.f, Dt, 9.f);
	const FVector Local = Pawn->GetActorRotation().UnrotateVector(FVector(V.X, V.Y, 0.f));
	const float Speed = Local.Size2D(), Ahead = Local.X, Right = Local.Y;
	const float Ways[4] = {FMath::Max(Ahead, 0.f), FMath::Max(-Ahead, 0.f), FMath::Max(-Right, 0.f), FMath::Max(Right, 0.f)};
	const float Sum = Ways[0] + Ways[1] + Ways[2] + Ways[3];
	const float Amount = FMath::Clamp(Speed / 70.f, 0.f, 1.f) * State.Strafe;
	for (int32 i = 0; i < 4; ++i)
	{
		State.StepWeight[i] = FMath::FInterpTo(State.StepWeight[i], Sum > 1.f ? Ways[i] / Sum * Amount : 0.f, Dt, 11.f);
	}
	const float Length = State.Step[0][0] ? State.Step[0][0]->GetPlayLength() : 0.5f;
	State.StepPhase = FMath::Frac(State.StepPhase + Dt * Speed / (StepSpeed * Length));
}

void UDHAvocetAnimInstance::Feet(float Dt, bool bGrounded)
{
	const USkeletalMeshComponent* M = GetSkelMeshComponent();
	const ACharacter* Body = Cast<ACharacter>(TryGetPawnOwner());
	State.FootWeight = FMath::FInterpTo(State.FootWeight, Body && bGrounded ? 1.f : 0.f, Dt, 10.f);
	if (!Body || !M || !bGrounded || !M->IsVisible())
	{
		return;
	}
	const UPrimitiveComponent* On = Cast<UPrimitiveComponent>(Body->GetMovementBaseObject());
	State.Base = On ? On->GetUniqueID() : 0;
	State.Ground = On ? M->GetComponentTransform().GetRelativeTransform(On->GetComponentTransform()) : M->GetComponentTransform();
	const float Floor = M->GetComponentLocation().Z;
	static const FName Bones[2] = {TEXT("foot_l"), TEXT("foot_r")};
	for (int32 i = 0; i < 2; ++i)
	{
		const FVector P = M->GetSocketLocation(Bones[i]) + M->GetForwardVector() * 5.f;
		FHitResult H;
		const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHFeet), false, Body);
		float Lift = 0.f;
		FVector N = FVector::UpVector;
		// under a table or beside a bench only the ground counts, not what stands over her feet
		if (GetWorld()->LineTraceSingleByChannel(H, FVector(P.X, P.Y, Floor + (State.Rest.Weight > 0.f || State.Cover.Weight > 0.f || State.Sneak.Weight > 0.f ? 24.f : 55.f)), FVector(P.X, P.Y, Floor - 60.f), ECC_Visibility, Q) && !H.bStartPenetrating)
		{
			Lift = FMath::Clamp(H.ImpactPoint.Z - Floor, -38.f, 38.f);
			N = H.ImpactNormal;
		}
		State.FootLift[i] = FMath::FInterpTo(State.FootLift[i], Lift, Dt, 16.f);
		State.FootNormal[i] = FMath::VInterpTo(State.FootNormal[i], M->GetComponentTransform().InverseTransformVectorNoScale(N), Dt, 12.f).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	}
}

void UDHAvocetAnimInstance::Face(float Dt)
{
	// blinks, and the small jumps that keep eyes alive
	if ((NextBlink -= Dt) < 0.f)
	{
		NextBlink = FMath::FRandRange(1.8f, 5.5f);
		Blink = 1.f;
	}
	Blink = FMath::Max(Blink - Dt / 0.17f, 0.f);
	if ((NextDart -= Dt) < 0.f)
	{
		NextDart = FMath::FRandRange(0.5f, 2.6f);
		Dart = FRotator(FMath::FRandRange(-2.5f, 2.5f), FMath::FRandRange(-6.f, 6.f), 0.f);
	}
	State.Eyes = FMath::RInterpTo(State.Eyes, Dart + FRotator(0, FMath::Clamp(State.Head.Yaw * 0.12f, -6.f, 6.f), 0), Dt, 22.f);
	if (USkeletalMeshComponent* M = GetSkelMeshComponent())
	{
		static const FName BlinkName(TEXT("blink")), BrowName(TEXT("brow")), OpenName(TEXT("open"));
		static const FName LookLeft(TEXT("look_l")), LookRight(TEXT("look_r")), LookUp(TEXT("look_u")), LookDown(TEXT("look_d"));
		// The gaze is four shapes that lay the iris on the face anew. A bone turning the iris sank it under the white of the eye,
		// because the face is not round there.
		const float Side = FMath::Clamp(State.Eyes.Yaw / 12.f, -1.f, 1.f), Rise = FMath::Clamp(State.Eyes.Pitch / 5.f, -1.f, 1.f);
		M->SetMorphTarget(LookRight, FMath::Max(Side, 0.f));
		M->SetMorphTarget(LookLeft, FMath::Max(-Side, 0.f));
		M->SetMorphTarget(LookUp, FMath::Max(Rise, 0.f));
		M->SetMorphTarget(LookDown, FMath::Max(-Rise, 0.f));
		const float Effort = State.RunWeight * State.MoveWeight;
		M->SetMorphTarget(BlinkName, FMath::Sin(Blink * UE_PI));
		M->SetMorphTarget(BrowName, bSeated ? 0.7f : Effort);
		M->SetMorphTarget(OpenName, bSeated ? 0.f : FMath::Max(0.14f * Effort * (0.6f + 0.4f * FMath::Sin(Clock * 9.f)), 1.5f * Speaks * (1.f - FMath::Abs(Mouth))));
		if (Speaks > 0.01f || bSpoke)
		{
			static const FName WideName(TEXT("wide")), RoundName(TEXT("round"));
			bSpoke = Speaks > 0.01f;
			M->SetMorphTarget(WideName, bSpoke ? 1.6f * Speaks * FMath::Max(-Mouth, 0.f) : 0.f);
			M->SetMorphTarget(RoundName, bSpoke ? 1.5f * Speaks * FMath::Max(Mouth, 0.f) : 0.f);
		}
	}
}

void FDHAvocetProxy::PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);
	if (const UDHAvocetAnimInstance* A = Cast<UDHAvocetAnimInstance>(InAnimInstance))
	{
		S = A->State;
		if (Chains.Num() != A->Chains.Num())
		{
			Chains = A->Chains;
		}
		S.bInertia = CVarInertia.GetValueOnGameThread() != 0;
		S.bFootLock = CVarFootLock.GetValueOnGameThread() != 0;
		Elapsed += DeltaSeconds;
		Clock += DeltaSeconds;
	}
}

/** Turns about a point. */
static FTransform About(const FVector& P, const FQuat& Q)
{
	return FTransform(Q, P - Q.RotateVector(P));
}

void FDHAvocetProxy::Learn(const FBoneContainer& Bones)
{
	const int32 N = Bones.GetCompactPoseNumBones();
	TArray<FTransform> At;
	At.SetNum(N);
	for (int32 i = 0; i < N; ++i)
	{
		const FCompactPoseBoneIndex I(i), P = Bones.GetParentBoneIndex(I);
		At[i] = P.IsValid() ? Bones.GetRefPoseTransform(I) * At[P.GetInt()] : Bones.GetRefPoseTransform(I);
	}
	const int32* Toes = Index.Find(TEXT("ball_l"));
	BallRest = Toes ? At[*Toes].GetLocation().Z : 4.f;
	static const TCHAR* Names[5] = {TEXT("index"), TEXT("middle"), TEXT("ring"), TEXT("pinky"), TEXT("thumb")};
	for (int32 L = 0; L < 2; ++L)
	{
		FPalm& H = Palm[L];
		H = FPalm();
		const TCHAR* Side = L ? TEXT("r") : TEXT("l");
		const int32* Hand = Index.Find(FName(*FString::Printf(TEXT("hand_%s"), Side)));
		bool bAll = Hand != nullptr;
		for (int32 f = 0; f < 5; ++f)
		{
			for (int32 k = 0; k < 3; ++k)
			{
				const int32* J = Index.Find(FName(*FString::Printf(TEXT("%s_0%d_%s"), Names[f], k + 1, Side)));
				H.Joint[f][k] = J ? *J : INDEX_NONE;
				bAll &= J != nullptr;
			}
		}
		if (!Hand)
		{
			continue;
		}
		const FTransform& T = At[*Hand];
		if (!bAll)
		{
			continue;									// a coarser body without fingers: the bone of the hand has to do
		}
		// the palm looks where the fingers already bend to at rest
		const FVector Wrist = T.GetLocation(), Knuckle = At[H.Joint[1][0]].GetLocation(), Along = (Knuckle - Wrist).GetSafeNormal();
		const FVector Across = (At[H.Joint[0][0]].GetLocation() - At[H.Joint[3][0]].GetLocation()).GetSafeNormal();
		FVector Way = FVector::CrossProduct(Along, Across).GetSafeNormal();
		if (FVector::DotProduct(At[H.Joint[1][2]].GetLocation() - Knuckle, Way) < 0.f)
		{
			Way = -Way;
		}
		H.At = T.InverseTransformPosition(Wrist + Along * 6.2f + Way * 1.9f);
		H.Way = T.InverseTransformVectorNoScale(Way);
		H.Axis = T.InverseTransformVectorNoScale(FVector::CrossProduct(Along, Way).GetSafeNormal());
	}
}

bool FDHAvocetProxy::Evaluate(FPoseContext& Output)
{
	const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
	const int32 N = Output.Pose.GetNumBones();
	Output.ResetToRefPose();
	if (!S.Idle && !S.Sit)
	{
		return true;
	}

	const auto Sample = [&](const UAnimSequence* Clip, float Time, bool bLoop, FCompactPose& P)
	{
		P.SetBoneContainer(&Bones);
		P.ResetToRefPose();
		if (Clip)
		{
			FBlendedCurve Curve;
			Curve.InitFrom(Bones);
			UE::Anim::FStackAttributeContainer Attributes;
			FAnimationPoseData Data(P, Curve, Attributes);
			Clip->GetAnimationPose(Data, FAnimExtractContext(static_cast<double>(FMath::Clamp(Time, 0.f, Clip->GetPlayLength())), false, FDeltaTimeRecord(), bLoop));
		}
	};
	const auto Mix = [&](FCompactPose& To, const FCompactPose& With, float K)
	{
		if (K > 0.001f)
		{
			for (int32 i = 0; i < N; ++i)
			{
				const FCompactPoseBoneIndex I(i);
				FTransform T;
				T.Blend(To[I], With[I], FMath::Min(K, 1.f));
				To[I] = T;
			}
		}
	};
	// names first: the fight has to tell feet from hands before the pose is laid out
	const FReferenceSkeleton& Ref = Bones.GetReferenceSkeleton();
	if (IndexOf != Bones.GetSerialNumber() || Index.Num() != N)
	{
		IndexOf = Bones.GetSerialNumber();
		Index.Empty(N);
		for (int32 i = 0; i < N; ++i)
		{
			Index.Add(Ref.GetBoneName(Bones.MakeMeshPoseIndex(FCompactPoseBoneIndex(i)).GetInt()), i);
		}
		Learn(Bones);
	}
	const auto Find = [&](const TCHAR* Name) { const int32* I = Index.Find(FName(Name)); return I ? *I : INDEX_NONE; };
	const int32 Pelvis = Find(TEXT("pelvis"));
	const int32 Thigh[2] = {Find(TEXT("thigh_l")), Find(TEXT("thigh_r"))}, Calf[2] = {Find(TEXT("calf_l")), Find(TEXT("calf_r"))}, Foot[2] = {Find(TEXT("foot_l")), Find(TEXT("foot_r"))};
	const int32 UpperArm[2] = {Find(TEXT("upperarm_l")), Find(TEXT("upperarm_r"))}, ForeArm[2] = {Find(TEXT("lowerarm_l")), Find(TEXT("lowerarm_r"))}, Hand[2] = {Find(TEXT("hand_l")), Find(TEXT("hand_r"))};
	const int32 Neck = Find(TEXT("neck_01")), HeadBone = Find(TEXT("head"));
	// where a bone is in the mesh's space, for a pose that has not been laid out yet
	const auto Where = [&](const FCompactPose& P, int32 I)
	{
		FTransform T = P[FCompactPoseBoneIndex(I)];
		for (FCompactPoseBoneIndex Q = Bones.GetParentBoneIndex(FCompactPoseBoneIndex(I)); Q.IsValid(); Q = Bones.GetParentBoneIndex(Q))
		{
			T = T * P[Q];
		}
		return T.GetLocation();
	};
	FVector FootShift[2] = {FVector::ZeroVector, FVector::ZeroVector};

	FCompactPose A, B;
	// takes one branch of the body from another pose: everything from a bone down
	const auto Branch = [&](const FCompactPose& With, int32 From, float K)
	{
		TArray<bool, TInlineAllocator<128>> In;
		In.Init(false, N);
		for (int32 i = 0; i < N && From != INDEX_NONE; ++i)
		{
			const FCompactPoseBoneIndex I(i), P = Bones.GetParentBoneIndex(I);
			In[i] = i == From || (P.IsValid() && In[P.GetInt()]);
			if (In[i])
			{
				FTransform T;
				T.Blend(A[I], With[I], FMath::Min(K, 1.f));
				A[I] = T;
			}
		}
	};
	const auto Overs = [&]()
	{
		for (int32 k = 1; k >= 0; --k)
		{
			if (S.Over[k].Clip && S.Over[k].Weight > 0.001f)
			{
				// reaching for a weapon, putting it away, loading it: the clip has the arm or the whole upper body, the legs go on
				const int32* From = Index.Find(S.Over[k].Bone);
				Sample(S.Over[k].Clip, S.Over[k].Time, false, B);
				Branch(B, From ? *From : Find(TEXT("spine_01")), FMath::SmoothStep(0.f, 1.f, S.Over[k].Weight));
			}
		}
	};
	if (S.bSeated)
	{
		Sample(S.Sit, S.SitTime, true, A);
		if (FMath::Abs(S.Steer) > 0.002f)
		{
			Sample(S.Steer < 0.f ? S.SitLeft : S.SitRight, S.SitTime, true, B);
			Mix(A, B, FMath::Abs(S.Steer));
		}
		if (S.RideWeight > 0.001f && S.Aim[1])
		{
			// the hand closes on the gun as it does on foot; where the arm goes is worked out below
			Sample(S.Aim[1], S.AimTime, true, B);
			Branch(B, Find(TEXT("clavicle_r")), S.RideWeight);
		}
		Overs();
	}
	else
	{
		Sample(S.Idle, S.IdleTime, true, A);
		if (S.LookWeight > 0.001f)
		{
			Sample(S.Look, S.LookTime, false, B);
			Mix(A, B, S.LookWeight);
		}
		if (S.GuardWeight > 0.001f && S.Guard[0])
		{
			// in a fight she waits in the stance, not at ease, and steps in it without turning from whoever she is watching
			const auto Stance = [&](int32 K, FCompactPose& G)
			{
				Sample(S.Guard[K], S.GuardTime, true, G);
				float Share = FMath::Max(1.f - (S.StepWeight[0] + S.StepWeight[1] + S.StepWeight[2] + S.StepWeight[3]), 0.f);
				for (int32 d = 0; d < 4; ++d)
				{
					if (S.StepWeight[d] > 0.001f && S.Step[K][d])
					{
						Sample(S.Step[K][d], S.StepPhase * S.Step[K][d]->GetPlayLength(), true, B);
						Share += S.StepWeight[d];
						Mix(G, B, S.StepWeight[d] / Share);
					}
				}
			};
			// with a weapon in hand the stance is the weapon's; drawing it and putting it away goes from one to the other
			const bool bOwn = S.Armed > 0.001f && S.Guard[1];
			FCompactPose G;
			Stance(bOwn && S.Armed > 0.999f ? 1 : 0, G);
			if (bOwn && S.Armed <= 0.999f)
			{
				FCompactPose H;
				Stance(1, H);
				Mix(G, H, S.Armed);
			}
			Mix(A, G, S.GuardWeight);
		}
		const float Stroll = S.MoveWeight * (1.f - S.Strafe);
		if (Stroll > 0.001f && S.Walk && S.Run)
		{
			Sample(S.Walk, S.Stride * S.Walk->GetPlayLength(), true, B);
			if (S.RunWeight > 0.001f)
			{
				FCompactPose C;
				Sample(S.Run, S.Stride * S.Run->GetPlayLength(), true, C);
				Mix(B, C, S.RunWeight);
			}
			if (S.SprintWeight > 0.001f && S.Sprint)
			{
				FCompactPose C;
				Sample(S.Sprint, S.Stride * S.Sprint->GetPlayLength(), true, C);
				Mix(B, C, S.SprintWeight);
			}
			Mix(A, B, Stroll);
		}
		if (S.LandWeight > 0.f && S.Land)
		{
			const float T = S.LandTime / S.Land->GetPlayLength();
			Sample(S.Land, S.LandTime, false, B);
			Mix(A, B, S.LandWeight * FMath::Min(T * 8.f, 1.f) * FMath::Clamp((1.f - T) * 2.5f, 0.f, 1.f));
		}
		if (S.AirWeight > 0.001f)
		{
			FCompactPose C;
			Sample(S.Jump, S.JumpTime, false, B);
			Sample(S.Fall, S.FallTime, true, C);
			Mix(B, C, S.FallWeight);
			Mix(A, B, S.AirWeight);
		}
		// Walking, running, in the air and at ease, a weapon in hand is carried: the arm that holds it stops swinging and lays it on
		// her shoulder. In the stance both hands have it, and that is drawn in the stance itself
		if (S.Sneak.Weight > 0.001f)
		{
			// down low, and whatever she does there: every clip that still shows, in the share it has
			FCompactPose Now;
			float Sum = 0.f;
			for (const FDHSneakPose::FLayer& L : S.Sneak.Layer)
			{
				if (L.Clip && L.Weight > 0.001f)
				{
					Sample(L.Clip, L.Time, L.bLoop, Sum > 0.f ? B : Now);
					Sum += L.Weight;
					if (Sum > L.Weight)
					{
						Mix(Now, B, L.Weight / Sum);
					}
				}
			}
			if (Sum > 0.f)
			{
				Mix(A, Now, FMath::SmoothStep(0.f, 1.f, S.Sneak.Weight));
			}
		}
		const float Covered = FMath::SmoothStep(0.f, 1.f, S.Cover.Weight);
		if (Covered > 0.001f)
		{
			// behind a wall: every clip that still shows, in the share it has
			FCompactPose Now;
			float Sum = 0.f;
			for (const FDHCoverPose::FLayer& L : S.Cover.Layer)
			{
				if (L.Clip && L.Weight > 0.001f)
				{
					Sample(L.Clip, L.Time, true, Sum > 0.f ? B : Now);
					Sum += L.Weight;
					if (Sum > L.Weight)
					{
						Mix(Now, B, L.Weight / Sum);
					}
				}
			}
			if (Sum > 0.f)
			{
				Mix(A, Now, Covered);
			}
		}
		// (not where the hands are at work with it: the takedown with the staff's shaft is drawn whole)
		const float Carried = S.Armed * FMath::Max(FMath::Max3(1.f - S.GuardWeight, Stroll, S.AirWeight), Covered) * (1.f - S.Sneak.Weight * S.Sneak.Busy);
		if (Carried > 0.001f && S.Carry)
		{
			Sample(S.Carry, 0.f, true, B);
			if (S.Cover.Gun && Covered > 0.001f)
			{
				// a gun is held up beside her shoulder, clear of the wall
				FCompactPose C;
				Sample(S.Cover.Gun, 0.f, true, C);
				Mix(B, C, Covered);
			}
			Branch(B, Find(TEXT("clavicle_r")), Carried);
		}
		const UAnimSequence* Raised = S.Armed > 0.5f && S.Block[1] ? S.Block[1] : S.Block[0];
		if (S.BlockWeight > 0.001f && Raised)
		{
			// the guard is carried by the trunk and the arms; the legs go on stepping under it
			Sample(Raised, S.BlockTime, true, B);
			Branch(B, Find(TEXT("spine_01")), S.BlockWeight);
		}
		if (S.AimWeight > 0.001f && S.Aim[1])
		{
			// sighting: the trunk, the arms and the head are the gun's, mixed from three poses by how high she aims; the legs stand or step
			Sample(S.Aim[1], S.AimTime, true, B);
			const UAnimSequence* Other = S.AimPitch >= 0.f ? S.Aim[2] : S.Aim[0];
			if (Other && FMath::Abs(S.AimPitch) > 0.5f)
			{
				FCompactPose C;
				Sample(Other, S.AimTime, true, C);
				Mix(B, C, FMath::Abs(S.AimPitch) / 50.f);
			}
			if (S.Fire && S.FireTime < S.Fire->GetPlayLength())
			{
				// The kick of a shot was drawn on the level pose. What it changes there, bone by bone, is added to wherever she is aiming
				FCompactPose Still, Kick;
				Sample(S.Fire, 0.f, false, Still);
				Sample(S.Fire, S.FireTime, false, Kick);
				for (int32 i = 0; i < N; ++i)
				{
					const FCompactPoseBoneIndex I(i);
					B[I].SetRotation((Kick[I].GetRotation() * Still[I].GetRotation().Inverse() * B[I].GetRotation()).GetNormalized());
					B[I].AddToTranslation(Kick[I].GetTranslation() - Still[I].GetTranslation());
				}
			}
			Branch(B, Find(TEXT("spine_01")), FMath::SmoothStep(0.f, 1.f, S.AimWeight));
		}
		Overs();
		if (S.Rest.Weight > 0.001f && S.Rest.Clip[0])
		{
			// on a bench, at a wall or a railing: the whole body, and over it the arm that holds up the watch
			FCompactPose Now;
			Sample(S.Rest.Clip[0], S.Rest.Time[0], S.Rest.bLoop[0], Now);
			if (S.Rest.Cross < 0.999f && S.Rest.Clip[1])
			{
				Sample(S.Rest.Clip[1], S.Rest.Time[1], S.Rest.bLoop[1], B);
				Mix(B, Now, FMath::SmoothStep(0.f, 1.f, S.Rest.Cross));
				Mix(A, B, FMath::SmoothStep(0.f, 1.f, S.Rest.Weight));
			}
			else
			{
				Mix(A, Now, FMath::SmoothStep(0.f, 1.f, S.Rest.Weight));
			}
			if (S.LookWeight > 0.001f)
			{
				Sample(S.Look, S.LookTime, false, B);
				Branch(B, Find(TEXT("spine_03")), S.LookWeight);
			}
		}
		if (S.ActWeight > 0.001f && S.Act[0].Clip)
		{
			FCompactPose Now;
			Sample(S.Act[0].Clip, S.Act[0].Time, S.Act[0].bLoop, Now);
			const float Mine = S.ActWeight * S.Cross;
			if (S.Act[0].bFeet && FMath::Abs(S.Act[0].Step - 1.f) > 0.01f && Mine > 0.01f)
			{
				// The body travels less or more than the clip was drawn for, so that the blow arrives where the other stands. A foot on the
				// ground then has to be moved by the difference, or it would slide: it goes the same share of its way from where it stood
				// when the move began. A foot in the air is left to the clip
				Sample(S.Act[0].Clip, 0.f, false, B);
				for (int32 L = 0; L < 2; ++L)
				{
					if (Foot[L] != INDEX_NONE)
					{
						const FVector Here = Where(Now, Foot[L]), First = Where(B, Foot[L]);
						const float Near = 1.f - FMath::SmoothStep(14.f, 30.f, static_cast<float>(Here.Z));
						FootShift[L] = FVector(First.X - Here.X, First.Y - Here.Y, 0.) * ((1.f - S.Act[0].Step) * Near * Mine);
					}
				}
			}
			if (S.bInertia)
			{
				// the new movement is there at once; what the body still has of the old one is added below and dies away
				Mix(A, Now, S.bAct ? 1.f : 0.f);
			}
			else if (S.Cross < 0.999f && S.Act[1].Clip)
			{
				FCompactPose Before;
				Sample(S.Act[1].Clip, S.Act[1].Time, S.Act[1].bLoop, Before);
				Mix(Before, Now, S.Cross);
				Mix(A, Before, S.ActWeight);
			}
			else
			{
				Mix(A, Now, S.ActWeight);
			}
		}
		if (S.Led && S.LedWeight > 0.001f)
		{
			Sample(S.Led, S.LedTime, false, B);
			Mix(A, B, S.LedWeight);
		}
	}

	// ---- one movement into the next: every joint starts where it was, with the speed it had, and comes over to the new movement without
	// swinging past it
	const float Passed = FMath::Clamp(static_cast<float>(Clock - Then), 0.f, 0.1f);
	const bool bGap = Clock - Then > 0.1;
	Then = Clock;
	if (S.bInertia && !S.bSeated)
	{
		if (Seen.Num() != N || bGap)
		{
			Seen.Reset();
			Prior.Reset();
			Swung.SetNum(N);
			CutSeen = S.Cut;
			Since = 10.f;
		}
		if (CutSeen != S.Cut)
		{
			CutSeen = S.Cut;
			Since = 0.f;
			const bool bSpeed = Prior.Num() == N && LastDt > 0.002f;
			const float Pull = 4.7f / S.Ease;
			for (int32 i = 0; i < N && Seen.Num() == N; ++i)
			{
				const FQuat Now = A[FCompactPoseBoneIndex(i)].GetRotation();
				FQuat Off = Now.Inverse() * Seen[i];
				Off.EnforceShortestArcWith(FQuat::Identity);
				FCarried& K = Swung[i];
				K.Turn = Off.ToRotationVector();
				K.Speed = FVector::ZeroVector;
				if (bSpeed)
				{
					FQuat Ran = Prior[i].Inverse() * Seen[i];
					Ran.EnforceShortestArcWith(FQuat::Identity);
					K.Speed = (Off * Ran * Off.Inverse()).ToRotationVector() / LastDt;
					for (int32 x = 0; x < 3; ++x)
					{
						// not so fast towards the new place that it would go past it, nor so fast away that it would leave it far behind
						const double Edge = -Pull * K.Turn[x], Most = 9.;
						K.Speed[x] = FMath::Clamp(K.Speed[x], K.Turn[x] > 0. ? FMath::Max(Edge, -Most) : -Most, K.Turn[x] < 0. ? FMath::Min(Edge, Most) : Most);
					}
				}
			}
			if (Seen.Num() == N && Pelvis != INDEX_NONE)
			{
				HipsOff = HipsLast - A[FCompactPoseBoneIndex(Pelvis)].GetLocation();
				HipsSpeed = FVector::ZeroVector;
			}
		}
		if (Since < S.Ease * 1.8f && Seen.Num() == N)
		{
			const float Pull = 4.7f / S.Ease, Dies = FMath::Exp(-Pull * Passed);
			const auto Settle = [&](FVector& X, FVector& V)
			{
				const FVector C = V + X * Pull;
				X = (X + C * Passed) * Dies;
				V = (V - C * (Pull * Passed)) * Dies;
			};
			for (int32 i = 0; i < N; ++i)
			{
				FCarried& K = Swung[i];
				Settle(K.Turn, K.Speed);
				if (K.Turn.SizeSquared() > 1.e-7)
				{
					FTransform& T = A[FCompactPoseBoneIndex(i)];
					T.SetRotation((T.GetRotation() * FQuat::MakeFromRotationVector(K.Turn)).GetNormalized());
				}
			}
			if (Pelvis != INDEX_NONE)
			{
				Settle(HipsOff, HipsSpeed);
				A[FCompactPoseBoneIndex(Pelvis)].AddToTranslation(HipsOff);
			}
		}
		Since += Passed;
		if (Passed > 0.f || Seen.Num() != N)
		{
			Swap(Prior, Seen);
			Seen.SetNum(N);
			for (int32 i = 0; i < N; ++i)
			{
				Seen[i] = A[FCompactPoseBoneIndex(i)].GetRotation();
			}
			HipsLast = Pelvis != INDEX_NONE ? A[FCompactPoseBoneIndex(Pelvis)].GetLocation() : FVector::ZeroVector;
			LastDt = Passed;
		}
	}

	// ---- fingers: open or closed, over the hand that was drawn
	for (int32 L = 0; L < 2; ++L)
	{
		const FPalm& H = Palm[L];
		if (S.Touch.Hand[L].CurlWeight < 0.001f || H.Axis.IsZero() || Hand[L] == INDEX_NONE)
		{
			continue;
		}
		static const float Bend[3] = {0.9f, 1.1f, 0.7f}, Thumb[3] = {0.5f, 0.8f, 0.9f};
		const float C = S.Touch.Hand[L].Curl;
		for (int32 f = 0; f < 5; ++f)
		{
			FQuat Turned = FQuat::Identity;				// of the joint against the hand, at rest
			for (int32 k = 0; k < 3; ++k)
			{
				const FCompactPoseBoneIndex I(H.Joint[f][k]);
				const FQuat Still = Bones.GetRefPoseTransform(I).GetRotation();
				Turned = Turned * Still;
				const float Angle = f == 4 ? (6.f + 40.f * C) * Thumb[k] : (6.f + 78.f * C) * Bend[k];
				const FQuat Want = Still * FQuat(Turned.UnrotateVector(H.Axis), FMath::DegreesToRadians(Angle));
				A[I].SetRotation(FQuat::Slerp(A[I].GetRotation(), Want, S.Touch.Hand[L].CurlWeight).GetNormalized());
			}
		}
	}

	// ---- from here on in the mesh's space: Rest is the clip's pose, Delta what is added to it
	TArray<FTransform, TInlineAllocator<128>> Rest, Delta;
	TArray<bool, TInlineAllocator<128>> Swinging;
	Rest.SetNum(N);
	Delta.SetNum(N);
	Swinging.Init(false, N);
	for (int32 i = 0; i < N; ++i)
	{
		const FCompactPoseBoneIndex I(i), P = Bones.GetParentBoneIndex(I);
		Rest[i] = P.IsValid() ? A[I] * Rest[P.GetInt()] : A[I];
	}
	for (const FDHSpringChain& C : Chains)
	{
		for (const FName& Name : C.Bones)
		{
			if (const int32* I = Index.Find(Name))
			{
				Swinging[*I] = true;
			}
		}
	}

	// ---- how far each leg has to reach, and how low the hips must come for both to get there
	const float Plant = S.bSeated ? 0.f : S.FootWeight * (1.f - S.LedWeight);
	const float Drop = FMath::Min(FMath::Min(S.FootLift[0], S.FootLift[1]), 0.f) * Plant;
	// Shooting from the saddle: the trunk turns towards the mark, the right arm goes out straight along it and the hand lays the bore on
	// it, and the left hand stays on the bar however the trunk turns
	const float Ridden = S.bSeated && S.Aim[1] ? S.RideWeight : 0.f;
	const float Kick = S.FireTime < 0.5f ? FMath::Exp(-S.FireTime * 9.f) * FMath::Min(S.FireTime * 40.f, 1.f) : 0.f;
	const float Trunk = FMath::Clamp(S.RideAim.Yaw * 0.62f, -62.f, 62.f) * Ridden;
	const FVector Bore = FRotator(S.RideAim.Pitch + 16.f * Kick, S.RideAim.Yaw, 0.f).Vector();
	const int32 Spines[3] = {Find(TEXT("spine_01")), Find(TEXT("spine_02")), Find(TEXT("spine_03"))}, Holds = Find(TEXT("hand_grip_r"));
	// how much of the body's own weight shows: a move, a stance and an aim are drawn with their own
	const float Rested = S.bSeated ? 0.f : FMath::SmoothStep(0.f, 1.f, S.Rest.Weight) * (1.f - S.ActWeight);
	const float Hidden = S.bSeated ? 0.f : FMath::SmoothStep(0.f, 1.f, S.Cover.Weight) * (1.f - S.ActWeight);
	const float Own = S.bSeated ? 0.f : (1.f - Rested) * (1.f - Hidden) * (1.f - S.Sneak.Weight) * (1.f - S.LedWeight) * (1.f - S.ActWeight) * (1.f - S.GuardWeight) * (1.f - S.AimWeight) * (1.f - S.LimbWeight) * (1.f - S.AirWeight);
	// ---- in a fight the ball of a foot stays where it was set down, whatever the body does above it, until the foot is lifted or the way
	// gets too long
	FVector Kept[2] = {FVector::ZeroVector, FVector::ZeroVector};
	const float Fights = S.bFootLock && !S.bSeated ? Plant * FMath::Max(S.GuardWeight, S.ActWeight) * (1.f - Rested) * (1.f - Hidden) * (1.f - S.Sneak.Weight) * (1.f - S.AirWeight) * (1.f - S.LimbWeight) : 0.f;
	const int32 Ball[2] = {Find(TEXT("ball_l")), Find(TEXT("ball_r"))};
	for (int32 L = 0; L < 2; ++L)
	{
		FNail& Q = Nail[L];
		if (Fights < 0.05f || Ball[L] == INDEX_NONE || S.Base != NailBase || bGap)
		{
			Q = FNail();
			if (Ball[L] != INDEX_NONE)
			{
				Q.Was = S.Ground.TransformPosition(Rest[Ball[L]].GetLocation());
			}
			continue;
		}
		const FVector Drawn_ = Rest[Ball[L]].GetLocation(), Goal = S.Ground.TransformPosition(Drawn_ + FootShift[L]);
		const float Pace = Passed > 0.001f ? FVector::Dist2D(Goal, Q.Was) / Passed : 0.f;
		Q.Was = Goal;
		const bool bLow = Drawn_.Z < BallRest + 2.2f && S.StrikeLimb != 2 + L;
		if (Q.bDown)
		{
			const FVector Off = FVector(Q.At.X - Goal.X, Q.At.Y - Goal.Y, 0.);
			Q.bDown = bLow && Off.SizeSquared() < 16. * 16. && Pace < 190.f;
			Q.Off = Off.GetClampedToMaxSize(16.);
		}
		else
		{
			Q.Off *= FMath::Exp(-14.f * Passed);
			if (bLow && Pace < 90.f)
			{
				Q.bDown = true;
				Q.At = Goal + Q.Off;
			}
		}
		Kept[L] = S.Ground.InverseTransformVector(Q.Off) * Fights;
	}
	NailBase = S.Base;
	const FVector OnBar = Hand[0] != INDEX_NONE ? Rest[Hand[0]].GetLocation() : FVector::ZeroVector;
	// ---- a light push at a bone: every joint between the hips and it turns a little, the hips themselves give, the feet stay
	struct FPushed
	{
		int32 Bone, Shares;
		FVector Way;
		float Cm;
	};
	TArray<FPushed, TInlineAllocator<4>> Pushed;
	TArray<uint8, TInlineAllocator<128>> Gives;
	const auto Above = [&](int32 I, int32 Of) { for (; Of != INDEX_NONE; Of = Bones.GetParentBoneIndex(FCompactPoseBoneIndex(Of)).IsValid() ? Bones.GetParentBoneIndex(FCompactPoseBoneIndex(Of)).GetInt() : INDEX_NONE) { if (Of == I) { return true; } } return false; };
	if (S.Touch.Push.Num() && !S.bSeated)
	{
		Gives.Init(0, N);
		const int32 Joints[] = {Spines[0], Spines[1], Spines[2], Neck, HeadBone, UpperArm[0], UpperArm[1], ForeArm[0], ForeArm[1]};
		for (const FDHTouchPose::FPush& P : S.Touch.Push)
		{
			const int32* I = Index.Find(P.Bone);
			if (!I)
			{
				continue;
			}
			FPushed& Q = Pushed.Add_GetRef({*I, 0, P.Way, P.Cm * (1.f - S.LimbWeight) * (1.f - S.LedWeight)});
			for (int32 J : Joints)
			{
				if (J != INDEX_NONE && J != Q.Bone && Above(J, Q.Bone))
				{
					Gives[J] |= 1 << (Pushed.Num() - 1);
					++Q.Shares;
				}
			}
		}
	}
	FQuat Laid[2] = {FQuat::Identity, FQuat::Identity};
	FQuat KneeTurn[2] = {FQuat::Identity, FQuat::Identity}, ElbowTurn[2] = {FQuat::Identity, FQuat::Identity};
	bool bBent[2] = {false, false};
	// A limb of two bones, from H by K0 to A0, laid so that its end comes to To: the whole limb swings onto the new line, then the
	// joint opens or closes in its own plane. Spare says which way a straight limb is to bend.
	const auto Reach = [](const FVector& H, const FVector& K0, const FVector& A0, const FVector& To, const FVector& Spare, FQuat& Upper, FQuat& Lower)
	{
		const float La = FVector::Dist(H, K0), Lb = FVector::Dist(K0, A0);
		const float D = FMath::Clamp(FVector::Dist(H, To), FMath::Abs(La - Lb) * 1.1f, (La + Lb) * 0.998f);
		const FVector Dir = (To - H).GetSafeNormal();
		const FQuat Swing = FQuat::FindBetweenNormals((A0 - H).GetSafeNormal(), Dir);
		const FVector K1 = H + Swing.RotateVector(K0 - H);
		FVector Bend = FVector::VectorPlaneProject(K1 - H, Dir);
		Bend = Bend.SizeSquared() < 0.25f ? FVector::VectorPlaneProject(Spare, Dir).GetSafeNormal() : Bend.GetSafeNormal();
		const float Ca = FMath::Clamp((La * La + D * D - Lb * Lb) / (2.f * La * D), -1.f, 1.f);
		const FVector K2 = H + (Dir * Ca + Bend * FMath::Sqrt(1.f - Ca * Ca)) * La, A2 = H + Dir * D;
		Upper = FQuat::FindBetweenNormals((K1 - H).GetSafeNormal(), (K2 - H).GetSafeNormal()) * Swing;
		Lower = FQuat::FindBetweenNormals(Upper.RotateVector(A0 - K0).GetSafeNormal(), (A2 - K2).GetSafeNormal());
	};

	for (int32 i = 0; i < N; ++i)
	{
		const FCompactPoseBoneIndex P = Bones.GetParentBoneIndex(FCompactPoseBoneIndex(i));
		Delta[i] = P.IsValid() ? Delta[P.GetInt()] : FTransform::Identity;
		if (Swinging[i])
		{
			continue;
		}
		const FVector H = Delta[i].TransformPosition(Rest[i].GetLocation());
		if (i == Pelvis)
		{
			if (FMath::Abs(S.Lean) > 0.01f)
			{
				Delta[i] = Delta[i] * About(FVector::ZeroVector, FRotator(0, 0, S.Lean).Quaternion());
			}
			if (Own > 0.01f)
			{
				// about the feet, so that the hips go ahead of them or stay behind
				Delta[i] = Delta[i] * About(FVector::ZeroVector, FRotator(-S.Surge * 0.55f * Own, 0, 0).Quaternion());
				Delta[i].AddToTranslation(FVector(0, 0, -S.Sink * Own));
			}
			// sighting from the saddle she comes up off the seat, clear of the cockpit's edge
			Delta[i].AddToTranslation(FVector(0, 0, Drop + 13.f * Ridden));
			// this bench is higher or lower than the one the clip was drawn on, and stands nearer or further off
			Delta[i].AddToTranslation(S.Rest.Hips * (Rested * S.Rest.Seated));
			Delta[i].AddToTranslation(FVector(0, 0, S.Cover.Hips * Hidden));
			for (const FPushed& Q : Pushed)
			{
				Delta[i].AddToTranslation(FVector(Q.Way.X, Q.Way.Y, 0.f) * (Q.Cm * 0.3f));
			}
		}
		else if (Own > 0.01f && (i == Spines[0] || i == Spines[1] || i == Spines[2]))
		{
			const float Heave = FMath::Sin(S.Breath) * S.Panting * (1.f - 0.6f * S.MoveWeight);
			const float Bow = i == Spines[2] ? 1.4f * Heave : -0.8f * Heave - 1.2f * S.Panting * (1.f - S.MoveWeight);
			Delta[i] = Delta[i] * About(H, FRotator((Bow - S.Surge * 0.22f) * Own, S.Twist / 3.f * Own, 0).Quaternion());
		}
		else if (i == Neck || i == HeadBone)
		{
			const float K = (i == Neck ? 0.4f : 0.6f) * (1.f - S.LedWeight);
			Delta[i] = Delta[i] * About(H, FRotator(S.Head.Pitch * K, S.Head.Yaw * K, 0).Quaternion());
		}
		for (int32 k = 0; k < Pushed.Num(); ++k)
		{
			if (Gives[i] & (1 << k))
			{
				const FPushed& Q = Pushed[k];
				const FVector Lever = Delta[i].TransformPosition(Rest[Q.Bone].GetLocation()) - H;
				const FVector Axis = FVector::CrossProduct(Lever, Q.Way);
				if (Axis.SizeSquared() > 1.f)
				{
					const float Angle = FMath::Min(Q.Cm * 0.7f / FMath::Max(static_cast<float>(Lever.Size()), 12.f) / Q.Shares, 0.3f);
					Delta[i] = Delta[i] * About(H, FQuat(Axis.GetSafeNormal(), Angle));
				}
			}
		}
		for (int32 L = 0; L < 2 && Plant > 0.01f; ++L)
		{
			if (Thigh[L] == INDEX_NONE || Calf[L] == INDEX_NONE || Foot[L] == INDEX_NONE)
			{
				continue;
			}
			if (i == Thigh[L])
			{
				const FVector K0 = Delta[i].TransformPosition(Rest[Calf[L]].GetLocation()), A0 = Delta[i].TransformPosition(Rest[Foot[L]].GetLocation());
				FVector To = Rest[Foot[L]].GetLocation() + FootShift[L] + Kept[L] + FVector(0, 0, S.FootLift[L] * Plant * (1.f - S.Rest.Lying * Rested) * (1.f - S.Sneak.Flat));
				// on a bed the feet lie where the hips have taken them
				To += S.Rest.Hips * (Rested * S.Rest.Seated * S.Rest.Lying);
				if (S.StrikeLimb == 2 + L && S.StopWeight > 0.01f && To.X > S.Stop && To.X - H.X > 5.f)
				{
					// a kick lands on the other's body and goes no further
					To = FMath::Lerp(To, H + (To - H) * FMath::Clamp((S.Stop - H.X) / (To.X - H.X), 0.4f, 1.f), S.StopWeight);
				}
				FQuat LegTurn;
				Reach(H, K0, A0, To, FVector::ForwardVector, LegTurn, KneeTurn[L]);
				Delta[i] = Delta[i] * About(H, LegTurn);
			}
			else if (i == Calf[L])
			{
				Delta[i] = Delta[i] * About(H, KneeTurn[L]);
			}
			else if (i == Foot[L])
			{
				// the sole keeps the clip's angle, tilted with the sand while it is near the ground
				const float Near = 1.f - FMath::Clamp((Rest[i].GetLocation().Z - 10.f) / 14.f, 0.f, 1.f);
				const FQuat Flat = FQuat::Slerp(FQuat::Identity, FQuat::FindBetweenNormals(FVector::UpVector, S.FootNormal[L]), Near);
				const FQuat Tilt = FQuat::Slerp(Delta[i].GetRotation(), Flat, Plant);
				Delta[i] = FTransform(Tilt, H - Tilt.RotateVector(Rest[i].GetLocation()));
			}
		}
		if (Ridden > 0.001f && Hand[0] != INDEX_NONE && Hand[1] != INDEX_NONE && UpperArm[0] != INDEX_NONE && UpperArm[1] != INDEX_NONE)
		{
			if (i == Spines[0] || i == Spines[1] || i == Spines[2])
			{
				Delta[i] = Delta[i] * About(H, FQuat(FVector::UpVector, FMath::DegreesToRadians(Trunk / 3.f)));
			}
			for (int32 L = 0; L < 2; ++L)
			{
				if (i == UpperArm[L])
				{
					const FVector K0 = Delta[i].TransformPosition(Rest[ForeArm[L]].GetLocation()), A0 = Delta[i].TransformPosition(Rest[Hand[L]].GetLocation());
					const float Long = FVector::Dist(H, K0) + FVector::Dist(K0, A0);
					const FVector To = L == 0 ? OnBar : H + Bore * Long * (0.95f - 0.12f * Kick);
					FQuat ArmTurn;
					Reach(H, K0, A0, FMath::Lerp(A0, To, L == 0 ? 1.f : Ridden), FVector(-0.2f, L == 0 ? -0.6f : 0.5f, -0.8f), ArmTurn, ElbowTurn[L]);
					Delta[i] = Delta[i] * About(H, ArmTurn);
				}
				else if (i == ForeArm[L])
				{
					Delta[i] = Delta[i] * About(H, ElbowTurn[L]);
				}
			}
			if (i == Hand[0])
			{
				// the left hand keeps the turn it has on the bar
				Delta[i] = FTransform(FQuat::Identity, H - Rest[i].GetLocation());
			}
			else if (i == Hand[1] && Holds != INDEX_NONE)
			{
				const FQuat Now = Delta[i].GetRotation() * Rest[Holds].GetRotation() * S.RideBore;
				const FQuat Want = FRotationMatrix::MakeFromXZ(Bore, FVector::UpVector).ToQuat();
				Delta[i] = Delta[i] * About(H, FQuat::Slerp(FQuat::Identity, Want * Now.Inverse(), Ridden));
			}
		}
		for (int32 L = 0; L < 2 && S.GripWeight > 0.01f; ++L)
		{
			if (UpperArm[L] == INDEX_NONE || ForeArm[L] == INDEX_NONE || Hand[L] == INDEX_NONE)
			{
				continue;
			}
			if (i == UpperArm[L])
			{
				const FVector K0 = Delta[i].TransformPosition(Rest[ForeArm[L]].GetLocation()), A0 = Delta[i].TransformPosition(Rest[Hand[L]].GetLocation());
				// the palm goes to the handle, and the wrist stays short of it
				const FVector Handle = S.GripAt[L] - (S.GripAt[L] - H).GetSafeNormal() * 8.5f;
				FQuat ArmTurn;
				Reach(H, K0, A0, FMath::Lerp(A0, Handle, S.GripWeight), FVector(-0.4f, L == 0 ? -0.6f : 0.6f, -0.7f), ArmTurn, ElbowTurn[L]);
				Delta[i] = Delta[i] * About(H, ArmTurn);
			}
			else if (i == ForeArm[L])
			{
				Delta[i] = Delta[i] * About(H, ElbowTurn[L]);
			}
		}
		for (int32 L = 0; L < 2 && Rested * FMath::Abs(S.Rest.Arms) * (1.f - S.LookWeight) > 0.2f; ++L)
		{
			// the railing is higher or lower than the drawn one: the forearms go with it
			if (UpperArm[L] != INDEX_NONE && ForeArm[L] != INDEX_NONE && Hand[L] != INDEX_NONE && i == UpperArm[L])
			{
				const FVector K0 = Delta[i].TransformPosition(Rest[ForeArm[L]].GetLocation()), A0 = Delta[i].TransformPosition(Rest[Hand[L]].GetLocation());
				FQuat ArmTurn;
				Reach(H, K0, A0, A0 + FVector(0, 0, S.Rest.Arms * Rested * S.Rest.Seated), FVector(0, L == 0 ? -0.6f : 0.6f, -0.8f), ArmTurn, ElbowTurn[L]);
				Delta[i] = Delta[i] * About(H, ArmTurn);
			}
			else if (i == ForeArm[L])
			{
				Delta[i] = Delta[i] * About(H, ElbowTurn[L]);
			}
		}
		for (int32 L = 0; L < 2 && (S.StopWeight > 0.01f || S.MeetWeight > 0.001f) && S.GripWeight <= 0.01f; ++L)
		{
			if (S.StrikeLimb != L || UpperArm[L] == INDEX_NONE || ForeArm[L] == INDEX_NONE || Hand[L] == INDEX_NONE)
			{
				continue;
			}
			if (i == UpperArm[L])
			{
				// a fist stops on the other's body: the arm stays as bent as it takes, however close they stand
				const FVector K0 = Delta[i].TransformPosition(Rest[ForeArm[L]].GetLocation()), A0 = Delta[i].TransformPosition(Rest[Hand[L]].GetLocation());
				FVector To = A0;
				if (A0.X > S.Stop && A0.X - H.X > 5.f)
				{
					To = FMath::Lerp(A0, H + (A0 - H) * FMath::Clamp((S.Stop - H.X) / (A0.X - H.X), 0.45f, 1.f), S.StopWeight * (1.f - S.MeetWeight));
				}
				// and it comes to where it was meant to land: neither short of him nor through him
				To += S.Meet * S.MeetWeight * (1.f - S.LimbWeight);
				if (!To.Equals(A0, 0.05))
				{
					FQuat ArmTurn;
					Reach(H, K0, A0, To, FVector(0, L == 0 ? -0.6f : 0.6f, -0.8f), ArmTurn, ElbowTurn[L]);
					Delta[i] = Delta[i] * About(H, ArmTurn);
					bBent[L] = true;
				}
			}
			else if (i == ForeArm[L] && bBent[L])
			{
				Delta[i] = Delta[i] * About(H, ElbowTurn[L]);
			}
		}
		for (int32 L = 0; L < 2; ++L)
		{
			if (UpperArm[L] == INDEX_NONE || ForeArm[L] == INDEX_NONE || Hand[L] == INDEX_NONE || (i != UpperArm[L] && i != ForeArm[L] && i != Hand[L]))
			{
				continue;
			}
			const FDHTouchPose::FHand& T = S.Touch.Hand[L];
			const FPalm& M = Palm[L];
			const float K = T.Weight * (1.f - S.LimbWeight);
			if (i == UpperArm[L])
			{
				const FVector K0 = Delta[i].TransformPosition(Rest[ForeArm[L]].GetLocation()), A0 = Delta[i].TransformPosition(Rest[Hand[L]].GetLocation());
				const FQuat Held = Delta[i].GetRotation() * Rest[Hand[L]].GetRotation();
				Drawn[L] = A0 + Held.RotateVector(M.At);
				if (K < 0.001f)
				{
					continue;
				}
				// the hand turns until its palm looks the right way, no further than a wrist goes, and the arm brings it there
				FQuat Turn = FQuat::Identity;
				if (!T.Palm.IsZero() && !M.Way.IsZero())
				{
					Turn = FQuat::FindBetweenNormals(Held.RotateVector(M.Way), T.Palm);
					const float Angle = Turn.GetAngle();
					Turn = Angle > 1.2f ? FQuat::Slerp(FQuat::Identity, Turn, 1.2f / Angle) : Turn;
				}
				Laid[L] = Turn * Delta[i].GetRotation();
				const FVector To = T.At - (Turn * Held).RotateVector(M.At);
				FQuat ArmTurn;
				Reach(H, K0, A0, FMath::Lerp(A0, To, K), FVector(-0.3f, L == 0 ? -0.6f : 0.6f, -0.7f), ArmTurn, ElbowTurn[L]);
				Delta[i] = Delta[i] * About(H, ArmTurn);
			}
			else if (K >= 0.001f && i == ForeArm[L])
			{
				Delta[i] = Delta[i] * About(H, ElbowTurn[L]);
			}
			else if (K >= 0.001f)
			{
				const FQuat Now = FQuat::Slerp(Delta[i].GetRotation(), Laid[L], K).GetNormalized();
				Delta[i] = FTransform(Now, H - Now.RotateVector(Rest[i].GetLocation()));
			}
		}
	}

	// ---- a fallen body: the bones go where the physics has them, and what hangs from them has to hang from there
	TArray<FTransform, TInlineAllocator<128>> Real;
	Real = Delta;
	const bool bLies = S.LimbWeight > 0.001f && S.Limbs.Num() > 0;
	if (bLies)
	{
		TArray<int32, TInlineAllocator<128>> Lies;
		Lies.Init(INDEX_NONE, N);
		for (int32 k = 0; k < S.Limbs.Num(); ++k)
		{
			if (const int32* I = Index.Find(S.Limbs[k].Bone))
			{
				Lies[*I] = k;
			}
		}
		for (int32 i = 0; i < N; ++i)
		{
			const FCompactPoseBoneIndex P = Bones.GetParentBoneIndex(FCompactPoseBoneIndex(i));
			FTransform Now = Rest[i] * Delta[i];
			if (P.IsValid())
			{
				const int32 U = P.GetInt();
				Now = Now.GetRelativeTransform(Rest[U] * Delta[U]) * (Rest[U] * Real[U]);
			}
			if (Lies[i] != INDEX_NONE)
			{
				FTransform T;
				T.Blend(Now, S.Limbs[Lies[i]].At, S.LimbWeight);
				Now = T;
			}
			Real[i] = Rest[i].Inverse() * Now;
		}
	}

	// ---- hair and cloth
	struct FLimb { FVector A, B; float R; };
	TArray<FLimb, TInlineAllocator<8>> Limbs;
	const FTransform& World = GetComponentTransform();
	const auto Place = [&](int32 I) { return World.TransformPosition(Real[I].TransformPosition(Rest[I].GetLocation())); };
	const auto Limb = [&](int32 From, int32 To, float R)
	{
		if (From != INDEX_NONE && To != INDEX_NONE)
		{
			Limbs.Add({Place(From), Place(To), R});
		}
	};
	for (int32 L = 0; L < 2; ++L)
	{
		Limb(Thigh[L], Calf[L], 9.f);
		Limb(Calf[L], Foot[L], 7.f);
	}
	const int32 Spine = Find(TEXT("spine_02"));
	Limb(Pelvis, Spine, 12.f);
	Limb(Spine, Neck, 12.5f);
	// what only the scarf can reach, which hangs from the shoulder and flies: arms, shoulders and head
	const int32 Trunks = Limbs.Num();
	for (int32 L = 0; L < 2; ++L)
	{
		Limb(UpperArm[L], ForeArm[L], 6.5f);
		Limb(ForeArm[L], Hand[L], 5.5f);
	}
	Limb(UpperArm[0], UpperArm[1], 11.f);
	Limb(Neck, HeadBone, 8.f);

	const float Dt = FMath::Min(Elapsed, 0.1f);
	Elapsed = 0.f;
	const int32 Steps = Dt > 0.f ? FMath::Clamp(FMath::CeilToInt(Dt * 90.f), 1, 9) : 0;
	const float h = Steps ? Dt / Steps : 0.f;
	Swings.SetNum(Chains.Num());
	if (const FVector By = S.Ride - Rode; !By.IsZero())
	{
		for (FSwing& W : Swings)
		{
			W.Root += By;
			for (FLink& X : W.Links)
			{
				X.At += By;
				X.Was += By;
			}
		}
		Rode = S.Ride;
	}
	for (int32 c = 0; c < Chains.Num(); ++c)
	{
		const FDHSpringChain& C = Chains[c];
		FSwing& W = Swings[c];
		TArray<int32, TInlineAllocator<8>> Id;
		for (const FName& Name : C.Bones)
		{
			if (const int32* I = Index.Find(Name))
			{
				Id.Add(*I);
			}
		}
		if (!Id.Num())
		{
			continue;
		}
		const int32 Count = Id.Num();
		const bool bScarf = C.bWhenSeated && C.Catch > 0.f;
		const FTransform Carry = Real[Bones.GetParentBoneIndex(FCompactPoseBoneIndex(Id[0])).GetInt()];
		if (S.bSeated && !C.bWhenSeated)
		{
			for (int32 k = 0; k < Count; ++k)
			{
				Delta[Id[k]] = Carry;
			}
			W.bLive = false;
			continue;
		}
		// the clip's own line through the chain, in the world
		TArray<FVector, TInlineAllocator<9>> Line;
		for (int32 k = 0; k < Count; ++k)
		{
			Line.Add(World.TransformPosition(Carry.TransformPosition(Rest[Id[k]].GetLocation())));
		}
		const FVector Last = Count > 1 ? Line[Count - 1] - Line[Count - 2] : World.TransformVectorNoScale(Carry.TransformVectorNoScale(FVector(0, 0, -10)));
		Line.Add(Line[Count - 1] + Last);
		if (!W.bLive || W.Links.Num() != Count || FVector::DistSquared(W.Root, Line[0]) > FMath::Square(250.f + 12000.f * Dt))
		{
			W.Links.SetNum(Count);
			for (int32 k = 0; k < Count; ++k)
			{
				W.Links[k].At = W.Links[k].Was = Line[k + 1];
			}
			W.Root = Line[0];
			W.bLive = true;
		}
		const FVector From = W.Root;
		// cloth she sits on, or that a wall holds against her back, lies where the pose has it
		const float Held = FMath::Max(Rested, Hidden * S.Cover.High * 0.8f) * (bScarf ? 0.6f : C.bWhenSeated ? 0.f : 1.f);
		const float Stiff = FMath::Lerp(C.Stiffness, 420.f, Held), Damping = FMath::Lerp(C.Damping, 14.f, Held), Weigh = C.Gravity * (1.f - Held), Airy = C.Air * (1.f - 0.85f * Held), Round = C.Radius * (bScarf ? 1.f : 1.f - Held);
		const float MaxCos = FMath::Cos(FMath::DegreesToRadians(C.Limit)), Keep = FMath::Exp(-Damping * h);
		for (int32 s = 1; s <= Steps; ++s)
		{
			FVector Up = FMath::Lerp(From, Line[0], static_cast<double>(s) / Steps);
			const FVector Shift = Up - Line[0];
			for (int32 k = 0; k < Count; ++k)
			{
				FLink& X = W.Links[k];
				const FVector Aim = Line[k + 1] - Line[k];
				const float Len = Aim.Size();
				const FVector Dir = Aim / FMath::Max(Len, 0.01f);
				const FVector Speed = (X.At - X.Was) / h;
				FVector Flow = S.Wind - Speed;
				if (Flow.Z > 0.f)
				{
					// only the push from below is cut: cloth moving up through the air is still braked in full, or a jump would fling it over her head
					Flow.Z *= C.Lift;
				}
				const float Hold = Airy * (1.f + C.Catch * FMath::Min(Flow.Size(), 1500.f) * 0.01f);
				const FVector Pull = FVector(0, 0, -980.f * Weigh) + Flow * Hold + (Up + Aim - X.At) * Stiff;
				FVector Old = X.At;
				// the swing dies down relative to the body, not to the desert
				const FVector Carried = (Line[0] - From) / FMath::Max(Dt, 0.001f);
				X.At += (Carried + (Speed - Carried) * Keep) * h + Pull * h * h;
				const auto Shove = [&]()
				{
					const int32 Many = bScarf ? Limbs.Num() : Trunks;
					for (int32 q = 0; q < Many; ++q)
					{
						const FLimb& Q = Limbs[q];
						const float R = Q.R * (bScarf ? 1.f : 1.f - Held) + Round;
						// the end of the piece, and for the scarf its middle too: between two ends that are clear it could still cut through a shoulder
						for (int32 m = 0; m < (bScarf && k > 0 ? 2 : 1); ++m)
						{
							const FVector P = m ? (Up + X.At) * 0.5 : X.At;
							const FVector On = FMath::ClosestPointOnSegment(P, Q.A + Shift, Q.B + Shift), O = P - On;
							const float D = O.Size(), Far = m ? R - 1.f : R;
							if (D < Far && D > 0.01f)
							{
								// a limb shoves cloth aside, it does not bat it away: most of the shove is taken out of the cloth's speed again,
								// or every stride would throw the coat tails out level and the scarf over her head
								const FVector Out = O * ((Far / D - 1.f) * (m ? 1.5f : 1.f));
								X.At += Out;
								Old += Out * 0.85f;
							}
						}
					}
				};
				if (Round > 0.f)
				{
					Shove();
				}
				if (bScarf)
				{
					// brought back to its length a piece can sink into her again: so it is settled between the two
					for (int32 Again = 0; Again < 3; ++Again)
					{
						X.At = Up + (X.At - Up).GetSafeNormal(UE_SMALL_NUMBER, Dir) * Len;
						Shove();
					}
				}
				if (bLies && X.At.Z < S.Floor + 1.5f)
				{
					X.At.Z = S.Floor + 1.5f;
				}
				FVector Now = (X.At - Up).GetSafeNormal(UE_SMALL_NUMBER, Dir);
				if ((Now | Dir) < MaxCos)
				{
					const FVector Side = FVector::VectorPlaneProject(Now, Dir).GetSafeNormal();
					Now = Dir * MaxCos + Side * FMath::Sqrt(1.f - MaxCos * MaxCos);
				}
				X.At = Up + Now * Len;
				X.Was = Old;
				Up = X.At;
			}
		}
		W.Root = Line[0];
		// turn the bones onto the swinging line
		FTransform D = Carry;
		FVector Up = Line[0];
		for (int32 k = 0; k < Count; ++k)
		{
			const FVector At = D.TransformPosition(Rest[Id[k]].GetLocation());
			const FVector Still = World.InverseTransformVectorNoScale(Line[k + 1] - Line[k]).GetSafeNormal();
			const FVector Was = (D.GetRotation() * Carry.GetRotation().Inverse()).RotateVector(Still);
			const FVector Now = World.InverseTransformVectorNoScale(W.Links[k].At - Up).GetSafeNormal();
			D = D * About(At, FQuat::FindBetweenNormals(Was, Now));
			Delta[Id[k]] = D;
			if (!C.bWhenSeated && C.Catch > 0.f)
			{
				// the coat tails lie between her and the scarf
				Limbs.Add({Up, W.Links[k].At, 3.f});
			}
			Up = W.Links[k].At;
		}
	}

	for (int32 i = 0; i < N; ++i)
	{
		const FCompactPoseBoneIndex I(i), P = Bones.GetParentBoneIndex(I);
		const FTransform Now = Rest[i] * Delta[i];
		// the root of a lock of hair or a coat tail was worked out from where its bearer really is
		const bool bHangs = P.IsValid() && Swinging[i] && !Swinging[P.GetInt()];
		Output.Pose[I] = P.IsValid() ? Now.GetRelativeTransform(Rest[P.GetInt()] * (bHangs ? Real[P.GetInt()] : Delta[P.GetInt()])) : Now;
		Output.Pose[I].NormalizeRotation();
	}
	return true;
}
