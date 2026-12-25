#include "DHFightComponent.h"

#include "DHArmsComponent.h"
#include "DHWeaponData.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "DHWeaponComponent.h"
#include "DHAvocetAnimInstance.h"
#include "DHBlast.h"
#include "DHCameraShake.h"
#include "DHCrowdSubsystem.h"
#include "DHFighterBrain.h"
#include "DHFootMovement.h"
#include "DHImpact.h"
#include "DHMomentum.h"
#include "DHGrapple.h"
#include "DHPhysiqueComponent.h"
#include "DHVitalsComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "TimerManager.h"

namespace
{
	const FName Light1(TEXT("Light_1")), HeavyStand(TEXT("Heavy")), HeavyAhead(TEXT("Heavy_Fwd")), HeavyUp(TEXT("Heavy_Up")), BlockHit(TEXT("Block_Hit")), Knockdown(TEXT("Knockdown")), GetUp(TEXT("Get_Up")), FinishMove(TEXT("Finish")), Finished(TEXT("Finished")), FallFront(TEXT("Fall_Front")), GetUpFront(TEXT("Get_Up_Front"));

	int32 LimbOf(FName Bone)
	{
		static const FName Names[4] = {TEXT("hand_l"), TEXT("hand_r"), TEXT("foot_l"), TEXT("foot_r")};
		for (int32 i = 0; i < 4; ++i)
		{
			if (Names[i] == Bone)
			{
				return i;
			}
		}
		return INDEX_NONE;
	}

	/** What the player asked for, whichever clip came of it: Light for each blow of the chain, and the rest by name. */
	FName KinOf(FName Style, FName Move)
	{
		FString N = Move.ToString();
		if (!Style.IsNone())
		{
			N.RemoveFromStart(Style.ToString());
		}
		if (N.Len() == 7 && N.StartsWith(TEXT("Light_")) && FChar::IsDigit(N[6]))
		{
			N = TEXT("Light");
		}
		return FName(*(Style.IsNone() ? N : Style.ToString() + N));
	}

	/** Where the middle of someone's chest is, lying or standing. */
	FVector ChestOf(const AActor* Who)
	{
		const ACharacter* C = Cast<ACharacter>(Who);
		return C && C->GetMesh() ? C->GetMesh()->GetSocketLocation(TEXT("spine_03")) : Who->GetActorLocation();
	}
}

UDHFightComponent::UDHFightComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PrePhysics;
}

void UDHFightComponent::BeginPlay()
{
	Super::BeginPlay();
	Body = Cast<ACharacter>(GetOwner());
	Combat = GetOwner()->FindComponentByClass<UDHCombatComponent>();
	Vitals = UDHVitalsComponent::Of(GetOwner());
	Physique = GetOwner()->FindComponentByClass<UDHPhysiqueComponent>();
	if (Physique)
	{
		AddTickPrerequisiteComponent(Physique);
	}
	if (Combat)
	{
		Combat->OnStateChanged.AddDynamic(this, &UDHFightComponent::Changed);
	}
	if (Vitals)
	{
		Vitals->OnHit.AddDynamic(this, &UDHFightComponent::Felt);
		Vitals->Filter.BindUObject(this, &UDHFightComponent::Guarding);
	}
	if (Body && Body->GetCharacterMovement())
	{
		// this says how far the body goes in the frame, then the body goes, then it is drawn: in that order, or feet and ground disagree
		Body->GetCharacterMovement()->AddTickPrerequisiteComponent(this);
	}
}

bool UDHFightComponent::Resolve()
{
	if (!Body)
	{
		return false;
	}
	if (!Set)
	{
		Set = Moves;
		if (!Set && Body->GetMesh())
		{
			if (const UDHAvocetAnimInstance* A = Cast<UDHAvocetAnimInstance>(Body->GetMesh()->GetAnimInstance()))
			{
				Set = A->Moves;
			}
		}
	}
	return Set != nullptr;
}

// ---------------------------------------------------------------------------------------------- what the owner asks for
void UDHFightComponent::Press(EDHFightInput Input)
{
	// with both hands on his gun every one of those keys means the same: tear it round
	if (Input != EDHFightInput::Dodge && UDHGrappleSubsystem::Struggle(Body))
	{
		return;
	}
	Held = Input;
	HeldFor = 0.f;
}

FName UDHFightComponent::GetBlow() const
{
	return Now.Move && Combat && Combat->GetState() == EDHCombatState::Attack ? Now.Move->Name : FName();
}

bool UDHFightComponent::Attack(FName Move, AActor* At)
{
	if (!Resolve() || !Combat || (Combat->GetState() != EDHCombatState::Free && Combat->GetState() != EDHCombatState::Block))
	{
		return false;
	}
	return Blow(Move, At);
}

void UDHFightComponent::SetBlock(bool bHeld)
{
	if (bHeld && !bBlock)
	{
		// a guard flapped up and down is no parry: each hurried raise leaves half the time of the one before
		Window = RaisedFor > 0.55f || ParriedAgo < 0.6f ? ParryWindow : Window * 0.5f;
		RaisedFor = 0.f;
	}
	bBlock = bHeld;
}

bool UDHFightComponent::IsParrying() const
{
	return bBlock && RaisedFor <= Window && Combat && Combat->GetState() == EDHCombatState::Block;
}

float UDHFightComponent::LimitSpeed(float Wanted) const
{
	if (!Pose.bStrafe)
	{
		return Wanted;
	}
	return Combat && Combat->GetState() == EDHCombatState::Block ? BlockSpeed : bSight ? AimSpeed : LockSpeed;
}

bool UDHFightComponent::CanStep() const
{
	if (!Now.Move || bFading)
	{
		return true;
	}
	return (Now.Role == ERole::React || Now.Role == ERole::Rise) && Now.Time >= Now.Move->Free;
}

bool UDHFightComponent::IsSafe() const
{
	return Now.Move && !bFading && Now.Role == ERole::Dodge && Now.Time >= Now.Move->SafeStart && Now.Time <= Now.Move->SafeEnd;
}

bool UDHFightComponent::IsLying() const
{
	if (!Now.Move || Now.Role != ERole::Fall || !Combat || Combat->GetState() != EDHCombatState::Down)
	{
		return false;
	}
	return Physique && Physique->IsDown() ? bLaid : Now.Time >= Now.Move->Length * 0.6f;
}

void UDHFightComponent::Pin(float Seconds)
{
	// whoever has not come to rest yet hears of it when he does
	PinnedUntil = FMath::Max(PinnedUntil, GetWorld()->GetTimeSeconds() + Seconds);
	if (IsLying())
	{
		const FDHMove* Up = Find(GetUp);
		RiseAt = FMath::Max(RiseAt, Combat->GetStateTime() + Seconds);
		Combat->SetStateLength(RiseAt + (Up ? Up->Free : 0.6f));
	}
}

// ---------------------------------------------------------------------------------------------- moves
bool UDHFightComponent::Start(FName Name, ERole Role, float Blend, float Step, bool bHold, bool bFeet)
{
	const FDHMove* M = Find(Name);
	if (!M || !M->Clip)
	{
		return false;
	}
	if (Now.Move && Pose.Weight > 0.01f)
	{
		Was = Now;
		Pose.Cross = 0.f;
	}
	else
	{
		Was = FSlot();
		Pose.Cross = 1.f;
	}
	Now = FSlot();
	Now.Move = M;
	Now.Step = Step;
	Now.Role = Role;
	Now.bHold = bHold;
	Now.bFeet = bFeet;
	CrossRate = 1.f / FMath::Max(Blend, 0.01f);
	bFading = false;
	Touched.Reset();
	Victim = nullptr;
	Heat = FightMemory;
	TakeBack = 0.f;
	return true;
}

bool UDHFightComponent::IsWinding() const
{
	return LandsIn() > 0.f;
}

float UDHFightComponent::LandsIn() const
{
	return Now.Move && !bFading && Now.Role == ERole::Attack && Now.Move->Strikes() && Now.Time < Now.Move->HitStart && TakeBack <= 0.f ? Now.Move->HitStart - Now.Time : -1.f;
}

bool UDHFightComponent::Feint()
{
	if (Tired > 0.f || !Attack(Light1, Target.Get()))
	{
		return false;
	}
	// far enough that the shoulder comes, not so far that the fist does
	TakeBack = FMath::Max(Now.Move->HitStart * 0.72f, 0.05f);
	Now.Step = FMath::Min(Now.Step, 0.35f);
	return true;
}

bool UDHFightComponent::Balk()
{
	if (!IsWinding() || !Combat)
	{
		return false;
	}
	Finish(0.18f);
	Combat->Enter(EDHCombatState::Free);
	return true;
}

void UDHFightComponent::Finish(float Blend)
{
	bFading = true;
	FadeRate = 1.f / FMath::Max(Blend, 0.01f);
}

void UDHFightComponent::Cut()
{
	Now = Was = FSlot();
	Pose.Weight = 0.f;
	Pose.Cross = 1.f;
	bFading = false;
}

FName UDHFightComponent::Side(const TCHAR* Prefix, const FVector& Way) const
{
	const FVector Local = FRotator(0, Body->GetActorRotation().Yaw, 0).UnrotateVector(Way);
	const TCHAR* Letter = FMath::Abs(Local.X) >= FMath::Abs(Local.Y) ? (Local.X >= 0.f ? TEXT("F") : TEXT("B")) : (Local.Y >= 0.f ? TEXT("R") : TEXT("L"));
	return FName(*(FString(Prefix) + Letter));
}

FName UDHFightComponent::Give(const TCHAR* Prefix, const FDHHit& Hit) const
{
	const FName Plain = Side(Prefix, -Hit.Direction);
	if (!Hit.React.IsNone() && Plain == FName(*(FString(Prefix) + TEXT("F"))))
	{
		const FName Own(*(FString(Prefix) + Hit.React.ToString()));
		if (Find(Own))
		{
			return Own;
		}
	}
	return Plain;
}

FName UDHFightComponent::Opening() const
{
	if (!Style.IsNone() || Intent.IsNearlyZero() || !Pose.bStrafe)
	{
		return Light1;
	}
	const FName Way = Side(TEXT("Light_"), Intent);
	return Find(Way) ? Way : Light1;
}

FName UDHFightComponent::Pick(bool bHeavy, FName Plain) const
{
	static const FName Lights[] = {Light1, TEXT("Light_2"), TEXT("Light_3"), TEXT("Light_4"), TEXT("Jab_R"), TEXT("Straight_L"), TEXT("Round_R"), TEXT("Elbow_L"), TEXT("Elbow_R"), TEXT("Palm"), TEXT("Knee")};
	static const FName Heavies[] = {HeavyStand, HeavyUp, TEXT("Heavy_Round"), TEXT("Heavy_Body"), TEXT("Shoulder"), TEXT("Knee")};
	static const FName Ahead[] = {HeavyAhead, TEXT("Shoulder")};
	static const FName Guns[] = {TEXT("Butt"), TEXT("Muzzle"), TEXT("Kick")};
	if (!Body->IsPlayerControlled())
	{
		return Plain;
	}
	static const FName Spear(TEXT("Spear_"));
	static const FName Points[] = {Light1, TEXT("Light_2"), TEXT("Light_3"), TEXT("Butt")};
	static const FName Shafts[] = {HeavyStand, TEXT("Sweep"), TEXT("Light_3")};
	static const FName Lunges[] = {HeavyAhead};
	const bool bSpear = Style == Spear;
	const bool bGun = !bSpear && bHeavy && Find(Guns[0]) && !Style.IsNone();
	if (!Style.IsNone() && !bGun && !bSpear)
	{
		return Plain;
	}
	const AActor* T = Goal() ? Goal() : Now.Move && !bFading && Aim.IsValid() ? Aim.Get() : Target.IsValid() ? Target.Get() : Nearest(Intent.IsNearlyZero() ? Body->GetActorForwardVector() : Intent);
	TConstArrayView<FName> From = bSpear ? (!bHeavy ? MakeArrayView(Points) : Plain == HeavyAhead ? MakeArrayView(Lunges) : MakeArrayView(Shafts)) : bGun ? MakeArrayView(Guns) : !bHeavy ? MakeArrayView(Lights) : Plain == HeavyAhead ? MakeArrayView(Ahead) : MakeArrayView(Heavies);
	// a slip to the side or back was asked for with the feet, and stays what it is
	if (!T || (!bGun && !From.Contains(Plain)))
	{
		return Plain;
	}
	const float Gap = FVector::Dist2D(T->GetActorLocation(), Body->GetActorLocation());
	const FDHMove* Before = Lately.Num() && Chain > 0 ? Find(Lately[0]) : nullptr;
	const bool bLast = !bHeavy && Chain % 4 == 3;
	FName Best = Plain;
	float Least = TNumericLimits<float>::Max();
	for (const FName& N : From)
	{
		const FDHMove* M = Find(N);
		if (!M || !M->Clip || !M->Strikes() || M->Far <= 0.f)
		{
			continue;
		}
		// her step reaches a hand further than it is drawn; too near is worse than too far
		const float Off = FMath::Max3(M->Near - Gap, (Gap - M->Far - 26.f) * 0.7f, 0.f);
		float S = FMath::Min(Off / 9.f, 6.f) + FMath::FRand() * 0.9f;
		for (int32 i = 0; i < Lately.Num(); ++i)
		{
			S += Lately[i] == N ? FMath::Max(3.4f - 0.8f * i, 0.f) : 0.f;
		}
		S += Before && Before->Limb == M->Limb ? 0.9f : 0.f;
		S -= N == Plain ? 0.7f : 0.f;
		// the fourth of a chain is the one with weight behind it
		S += bHeavy || bGun ? 0.f : (M->Kind == EDHHitKind::Heavy) == bLast ? -0.6f : 0.9f;
		if (S < Least)
		{
			Least = S;
			Best = N;
		}
	}
	return Best;
}

bool UDHFightComponent::IsThreatened() const
{
	const FVector Here = Body->GetActorLocation();
	for (TActorIterator<ACharacter> It(GetWorld()); It; ++It)
	{
		if (*It == Body || FVector::DistSquared(It->GetActorLocation(), Here) > FMath::Square(240.f))
		{
			continue;
		}
		const UDHFightComponent* F = It->FindComponentByClass<UDHFightComponent>();
		if (F && F->Aim.Get() == Body && F->Now.Move && F->Now.Role == ERole::Attack && !F->bFading && F->Now.Time < F->Now.Move->HitEnd)
		{
			return true;
		}
	}
	return false;
}

bool UDHFightComponent::TakeHold(AActor* At)
{
	const FVector Way = Intent.IsNearlyZero() ? Body->GetActorForwardVector() : Intent;
	AActor* T = At ? At : Target.IsValid() ? Target.Get() : Nearest(Way);
	Held = EDHFightInput::None;
	static const FName Spear(TEXT("Spear_"));
	if (T && (Style.IsNone() || Style == Spear) && FVector::Dist2D(T->GetActorLocation(), Body->GetActorLocation()) < 150.)
	{
		// she turns to him first: from behind or from the side nobody can be held
		const FVector To = (T->GetActorLocation() - Body->GetActorLocation()).GetSafeNormal2D();
		if ((To | Body->GetActorForwardVector()) < 0.7f)
		{
			Body->SetActorRotation(To.Rotation());
		}
		if (UDHGrappleSubsystem::Grab(Body, T) == EDHGrab::Done)
		{
			Finish(0.15f);
			return true;
		}
	}
	// he will not be held, or there is no room for it: pushed away
	static const FName Shove(TEXT("Shove"));
	return Blow(Find(Shove) ? Shove : HeavyAhead, T);
}

bool UDHFightComponent::MakeEnd(AActor* At, bool bRan)
{
	if (!Body->IsPlayerControlled())
	{
		return false;
	}
	if (!UDHMomentumSubsystem::Finisher(Body, At))
	{
		// thrown back by the blow before: a step or two after him, on her feet, and then the same press once more. Only once.
		ACharacter* Far = bRan || bSight ? nullptr : UDHMomentumSubsystem::Beyond(Body, At);
		if (!Far)
		{
			return false;
		}
		RushAt = Far;
		RushFor = EDHFightInput::Heavy;
		RushGap = 104.f;
		RushWas = FVector::Dist2D(Far->GetActorLocation(), Body->GetActorLocation());
		RushTime = RushStuck = 0.f;
		Held = EDHFightInput::None;
		Finish(0.1f);
		Combat->Enter(EDHCombatState::Free);
		return true;
	}
	Held = EDHFightInput::None;
	Finish(0.15f);
	return true;
}

void UDHFightComponent::Gather()
{
	Around.Reset();
	const FVector Here = Body->GetActorLocation();
	for (TActorIterator<APawn> It(GetWorld()); It; ++It)
	{
		const UDHVitalsComponent* V = *It != Body && FVector::DistSquared(It->GetActorLocation(), Here) < FMath::Square(600.f) ? UDHVitalsComponent::Of(*It) : nullptr;
		if (V && V->IsAlive() && !(Vitals && V->Team == Vitals->Team))
		{
			Around.Add(*It);
		}
	}
}

AActor* UDHFightComponent::Nearest(const FVector& Way) const
{
	AActor* Best = nullptr;
	float BestScore = TNumericLimits<float>::Max();
	const FVector Here = Body->GetActorLocation();
	for (TActorIterator<APawn> It(GetWorld()); It; ++It)
	{
		const UDHVitalsComponent* V = *It != Body ? UDHVitalsComponent::Of(*It) : nullptr;
		if (!V || !V->IsAlive() || (Vitals && V->Team == Vitals->Team))
		{
			continue;
		}
		const FVector To = It->GetActorLocation() - Here;
		const float Gap = To.Size2D(), Facing = To.GetSafeNormal2D() | Way;
		if (Gap > SoftRange || Facing < 0.35f || FMath::Abs(To.Z) > 120.f)
		{
			continue;
		}
		const float Score = Gap * (1.5f - Facing);
		if (Score < BestScore)
		{
			BestScore = Score;
			Best = *It;
		}
	}
	return Best;
}

bool UDHFightComponent::Homes(const AActor* At) const
{
	return At && At == Goal() && Body && Body->IsPlayerControlled();
}

AActor* UDHFightComponent::Goal() const
{
	if (Target.IsValid())
	{
		return Target.Get();
	}
	const UDHVitalsComponent* V = UDHVitalsComponent::Of(Soft.Get());
	return V && V->IsAlive() ? Soft.Get() : nullptr;
}

AActor* UDHFightComponent::Meant(AActor* Who)
{
	if (!Body->IsPlayerControlled())
	{
		return Who;
	}
	Soft = nullptr;
	if (Target.IsValid())
	{
		return Target.Get();
	}
	const FVector Here = Body->GetActorLocation();
	const bool bStick = !Intent.IsNearlyZero();
	const FVector Way = bStick ? Intent.GetSafeNormal2D() : FRotator(0, Body->GetControlRotation().Yaw, 0).Vector();
	AActor* Best = nullptr;
	float Least = TNumericLimits<float>::Max();
	for (TActorIterator<APawn> It(GetWorld()); It; ++It)
	{
		const FVector To = It->GetActorLocation() - Here;
		const float Gap = To.Size2D();
		if (*It == Body || Gap > MeantRange || FMath::Abs(To.Z) > 120.f)
		{
			continue;
		}
		const UDHVitalsComponent* V = UDHVitalsComponent::Of(*It);
		const UDHFightComponent* F = V && V->IsAlive() && !(Vitals && V->Team == Vitals->Team) ? It->FindComponentByClass<UDHFightComponent>() : nullptr;
		if (!F)
		{
			continue;
		}
		const float Facing = Gap > 1.f ? static_cast<float>(To.GetSafeNormal2D() | Way) : 1.f;
		// she only runs at, or turns about for, somebody who is after her
		// (one who shoots at her has her for an enemy, though his hands are not meant for her)
		const UDHFighterBrain* Mind = It->FindComponentByClass<UDHFighterBrain>();
		const bool bAfter = F->Target.Get() == Body || (Mind && Mind->GetEnemy() == Body);
		if (Gap > SoftRange * 0.6f && !bAfter)
		{
			continue;
		}
		if (Facing < 0.35f && (bStick || !bAfter || Gap > 230.f))
		{
			continue;
		}
		// whoever she is at keeps her, and whoever lies there comes last
		const float Score = Gap * (1.5f - Facing) - (*It == Who && Gap < 230.f ? 90.f : 0.f) + (F->IsLying() ? 400.f : 0.f);
		if (Score < Least)
		{
			Least = Score;
			Best = *It;
		}
	}
	Soft = Best;
	return Best;
}

bool UDHFightComponent::RunOn(EDHFightInput Input)
{
	const AActor* T = Goal();
	const FName Name = Input != EDHFightInput::Heavy ? Light1 : Intent.IsNearlyZero() ? HeavyStand : HeavyAhead;
	const FDHMove* M = Find(Name);
	if (!M || !T || !Homes(T) || bSight || FVector::Dist2D(T->GetActorLocation(), Body->GetActorLocation()) <= Covers(*M, AimStep))
	{
		return false;
	}
	Finish(0.12f);
	Combat->Enter(EDHCombatState::Free);
	Rush(Input, Name);
	return true;
}

float UDHFightComponent::Covers(const FDHMove& Move, float Longer) const
{
	const float Made = Move.TravelAt((Move.HitStart + Move.HitEnd) * 0.5f).X;
	return Move.Reach + BodyRadius - 6.f + (Made > 1.f ? Made + Longer : 0.f);
}

bool UDHFightComponent::Rush(EDHFightInput Input, FName Name)
{
	if (IsRushing())
	{
		Held = EDHFightInput::None;
		return true;
	}
	const FDHMove* M = Find(Name);
	const AActor* T = Goal();
	if (!M || !Homes(T) || bSight || Combat->GetState() != EDHCombatState::Free)
	{
		return false;
	}
	const FVector To = T->GetActorLocation() - Body->GetActorLocation();
	const float Gap = To.Size2D(), Near = Covers(*M, 20.f);
	// pulled back on the stick, she means to strike where she stands
	if (Gap <= Covers(*M, AimStep) || Gap > RushRange || FMath::Abs(To.Z) > 90.f || (Intent | To.GetSafeNormal2D()) < -0.4f)
	{
		return false;
	}
	RushAt = nullptr;
	RushFor = Input;
	RushGap = Near;
	RushWas = Gap;
	RushTime = RushStuck = 0.f;
	Held = EDHFightInput::None;
	return true;
}

void UDHFightComponent::Rushing(float DeltaTime)
{
	const AActor* T = RushAt.IsValid() ? RushAt.Get() : Goal();
	UDHFootMovement* Feet = Cast<UDHFootMovement>(Body->GetCharacterMovement());
	const EDHCombatState State = Combat->GetState();
	const FVector To = T ? T->GetActorLocation() - Body->GetActorLocation() : FVector::ZeroVector;
	const FVector Way = To.GetSafeNormal2D();
	if ((T != RushAt.Get() && !Homes(T)) || !T || !Feet || State != EDHCombatState::Free || bBlock || bSight || Held == EDHFightInput::Dodge || !CanStep() || (Intent | Way) < -0.4f || RushTime > 1.9f)
	{
		RushFor = EDHFightInput::None;
		return;
	}
	const float Gap = To.Size2D();
	RushTime += DeltaTime;
	if (!Feet->IsMovingOnGround())
	{
		// off a step or a raised strip for a moment: her speed carries her, and the blow waits until she stands
		RushWas = Gap;
		return;
	}
	// something stands between them: she strikes from where she got to
	// (the way was made in the frame before: one long frame says nothing about an obstacle)
	const float Beat = FMath::Min(DeltaTime, 1.f / 30.f);
	RushStuck = RushWas - Gap < RushSpeed * 0.15f * Beat ? RushStuck + Beat : 0.f;
	RushWas = Gap;
	if (Gap <= RushGap || RushTime > 1.4f || RushStuck > 0.22f)
	{
		Held = RushFor;
		HeldFor = 0.f;
		RushFor = EDHFightInput::None;
		return;
	}
	const float Rate = FMath::Min(FMath::Lerp(260.f, RushSpeed, FMath::Min(RushTime / 0.18f, 1.f)), FMath::Max((Gap - RushGap) / FMath::Max(DeltaTime, 0.001f), 60.f));
	Feet->Drive(Way * Rate);
	Body->SetActorRotation(FMath::RInterpConstantTo(FRotator(0, Body->GetActorRotation().Yaw, 0), Way.Rotation(), DeltaTime, TurnRate));
}

bool UDHFightComponent::Blow(FName Name, AActor* At)
{
	const FDHMove* M = Find(Name);
	if (!M)
	{
		return false;
	}
	AimWay = Intent.IsNearlyZero() ? Body->GetActorForwardVector() : Intent;
	AActor* T = At ? At : Target.IsValid() ? Target.Get() : Nearest(AimWay);
	float Step = 1.f;
	if (T)
	{
		// the step is made as long as it takes for the blow to arrive, within what legs can do; out of reach, she steps as the clip does
		const FVector To = T->GetActorLocation() - Body->GetActorLocation();
		const float Made = M->TravelAt((M->HitStart + M->HitEnd) * 0.5f).X;
		const float Wanted = Made > 1.f ? (To.Size2D() - BodyRadius + 6.f - M->Reach) / Made : 1.f;
		// a lunge adds a foot's length, no more; after someone held in view, half as much again
		const float Most = Made > 1.f ? 1.f + (Homes(T) ? FMath::Clamp(AimStep / Made, .4f, 2.8f) : FMath::Clamp(36.f / Made, .4f, 1.8f)) : 1.f;
		Step = (Wanted - Most) * Made > 55.f ? 1.f : FMath::Clamp(Wanted, 0.f, Most);
		AimWay = To.GetSafeNormal2D(UE_SMALL_NUMBER, AimWay);
	}
	Chain = Now.Move && !bFading && Now.Role == ERole::Attack ? Chain + 1 : 0;
	if (!Start(Name, ERole::Attack, Now.Move && !bFading ? 0.13f : 0.08f, Step))
	{
		return false;
	}
	Gather();
	Aim = T;
	Held = EDHFightInput::None;
	Lately.Insert(Name, 0);
	Lately.SetNum(FMath::Min(Lately.Num(), 5));
	Combat->Enter(EDHCombatState::Attack);
	return true;
}

AActor* UDHFightComponent::Beaten() const
{
	const FDHMove* M = Body ? Find(FinishMove) : nullptr;
	if (!M || M->Kill <= 0.f)
	{
		return nullptr;
	}
	// only someone the point of the weapon can be brought down on: she takes a longer or a shorter step to it, and no more than that
	const float Point = M->PathAt(M->Kill).X, Made = M->TravelAt(M->Kill).X;
	const float Near = Point - Made * FinishBack, Far = Point + Made * FinishStep;
	AActor* Best = nullptr;
	float BestGap = Far;
	for (TActorIterator<APawn> It(GetWorld()); It; ++It)
	{
		const UDHVitalsComponent* V = *It != Body ? UDHVitalsComponent::Of(*It) : nullptr;
		const UDHFightComponent* Theirs = V ? It->FindComponentByClass<UDHFightComponent>() : nullptr;
		if (!Theirs || !V->IsAlive() || V->bInvulnerable || (Vitals && V->Team == Vitals->Team) || V->GetFraction() > FinishBelow || !Theirs->IsLying())
		{
			continue;
		}
		const FVector To = ChestOf(*It) - Body->GetActorLocation();
		const float Gap = To.Size2D() - (*It == Target.Get() ? 60.f : 0.f);
		if (Gap < BestGap && To.Size2D() >= Near && To.Size2D() <= Far && FMath::Abs(To.Z) < 160.f)
		{
			BestGap = Gap;
			Best = *It;
		}
	}
	return Best;
}

bool UDHFightComponent::Execute(AActor* Who)
{
	const FDHMove* M = Find(FinishMove);
	UDHFightComponent* Theirs = Who ? Who->FindComponentByClass<UDHFightComponent>() : nullptr;
	if (!M || !Theirs)
	{
		return false;
	}
	// she comes to stand where the point of the weapon comes down on the chest, however far off she began
	const FVector To = ChestOf(Who) - Body->GetActorLocation();
	const float Point = M->PathAt(M->Kill).X, Made = M->TravelAt(M->Kill).X;
	const float Step = Made > 1.f ? FMath::Clamp((To.Size2D() - Point) / Made, -FinishBack, FinishStep) : 1.f;
	AimWay = To.GetSafeNormal2D(UE_SMALL_NUMBER, Body->GetActorForwardVector());
	if (!Start(FinishMove, ERole::Attack, 0.1f, Step))
	{
		return false;
	}
	Aim = Who;
	Victim = Who;
	Held = EDHFightInput::None;
	Combat->Enter(EDHCombatState::Attack);
	Theirs->Pin(M->Kill + 0.5f);
	return true;
}

bool UDHFightComponent::FollowDown(bool bHeavy)
{
	static const FName Fist(TEXT("Ground_Fist")), Hammer(TEXT("Ground_Hammer"));
	const FName Name = bHeavy ? Hammer : Fist;
	const FDHMove* M = Body->IsPlayerControlled() && Style.IsNone() ? Find(Name) : nullptr;
	if (!M || M->Path.Num() == 0)
	{
		return false;
	}
	const FVector Here = Body->GetActorLocation();
	// down there, whether his body has come to rest yet or not
	const auto Down_ = [](const UDHFightComponent* F)
	{
		return F && (F->IsLying() || (F->Combat && F->Combat->GetState() == EDHCombatState::Down && F->Now.Role == ERole::Fall && F->Physique && F->Physique->IsLow()));
	};
	const auto Lies = [&](const AActor* Who) { return Down_(Who ? Who->FindComponentByClass<UDHFightComponent>() : nullptr); };
	// somebody on his feet and near is the one that is meant
	const AActor* T = Target.Get();
	if (T && !Lies(T) && FVector::DistSquared2D(T->GetActorLocation(), Here) < FMath::Square(230.f))
	{
		return false;
	}
	const float Down = M->HitEnd - 0.01f, Point = M->PathAt(Down).X, Made = M->TravelAt(Down).X;
	const float Near = Point - Made * FinishBack, Far = Point + Made * FinishStep;
	const FVector Way = Intent.IsNearlyZero() ? Body->GetActorForwardVector() : Intent.GetSafeNormal2D();
	ACharacter* Best = nullptr;
	UDHFightComponent* Theirs = nullptr;
	float Least = 1.e4f;
	for (TActorIterator<ACharacter> It(GetWorld()); It; ++It)
	{
		const UDHVitalsComponent* V = *It != Body && FVector::DistSquared(It->GetActorLocation(), Here) < FMath::Square(400.f) ? UDHVitalsComponent::Of(*It) : nullptr;
		UDHFightComponent* F = V && V->IsAlive() && !V->bInvulnerable && !(Vitals && V->Team == Vitals->Team) ? It->FindComponentByClass<UDHFightComponent>() : nullptr;
		if (!F || F->bFollowed || !Down_(F))
		{
			continue;
		}
		const FVector To = ChestOf(*It) - Here;
		const float Gap = To.Size2D(), Worth = Gap - (*It == T ? 60.f : 0.f);
		if (Worth < Least && Gap >= Near && Gap <= Far && FMath::Abs(To.Z) < 160.f && (*It == T || (To.GetSafeNormal2D() | Way) > 0.25f))
		{
			Least = Worth;
			Best = *It;
			Theirs = F;
		}
	}
	if (!Best)
	{
		return false;
	}
	const FVector To = ChestOf(Best) - Here;
	AimWay = To.GetSafeNormal2D(UE_SMALL_NUMBER, Body->GetActorForwardVector());
	if (!Start(Name, ERole::Attack, 0.1f, Made > 1.f ? FMath::Clamp((To.Size2D() - Point) / Made, -FinishBack, FinishStep) : 1.f))
	{
		return false;
	}
	Aim = Best;
	Held = EDHFightInput::None;
	Combat->Enter(EDHCombatState::Attack);
	Gather();
	// long enough for the blow, and not a moment longer
	Theirs->Pin(M->HitEnd + 0.25f);
	Theirs->bFollowed = true;
	return true;
}

void UDHFightComponent::Slay(const FDHMove& Move, AActor* Who)
{
	UDHVitalsComponent* V = UDHVitalsComponent::Of(Who);
	if (!V || !V->IsAlive())
	{
		return;
	}
	FDHHit H;
	H.Damage = V->MaxHealth * 10.f;
	H.Kind = EDHHitKind::Heavy;
	H.bBlockable = false;
	H.HeadScale = H.LimbScale = 1.f;
	H.Direction = FVector(0, 0, -1);
	H.Point = ChestOf(Who);
	H.Causer = Body;
	H.By = Body->GetController();
	V->ApplyHit(H);
	Freeze(Move.HitStop);
	if (UDHFightComponent* Theirs = Who->FindComponentByClass<UDHFightComponent>())
	{
		Theirs->Freeze(Move.HitStop);
	}
	if (APlayerController* P = Cast<APlayerController>(Body->GetController()))
	{
		P->ClientStartCameraShake(UDHShakeLight::StaticClass(), Move.Shake);
	}
}

bool UDHFightComponent::Dodge()
{
	FName Name(TEXT("Dodge_B"));
	if (Body->IsPlayerControlled() && Style.IsNone() && Pose.bStrafe && Target.IsValid() && IsThreatened() && (Intent | Body->GetActorForwardVector()) < 0.5f)
	{
		// a blow is on its way and she has him in view: a step to the side or the head out of the way is enough, and she stays near him
		const FVector Local = FRotator(0, Body->GetActorRotation().Yaw, 0).UnrotateVector(Intent);
		static const FName Leans[] = {TEXT("Lean_B"), TEXT("Lean_L"), TEXT("Lean_R")};
		const FName Slip = FMath::Abs(Local.Y) > 0.5f ? FName(Local.Y > 0.f ? TEXT("Side_R") : TEXT("Side_L")) : Intent.IsNearlyZero() ? Leans[FMath::RandRange(0, 2)] : Leans[0];
		if (Find(Slip) && Start(Slip, ERole::Dodge, 0.04f))
		{
			FDHImpact::Move(TEXT("Cloth"), Body, Body->GetActorLocation(), 0.4f);
			Held = EDHFightInput::None;
			Combat->Enter(EDHCombatState::Dodge);
			return true;
		}
	}
	if (static const FName Rolls(TEXT("Roll")); Body->IsPlayerControlled() && Find(Rolls))
	{
		// she rolls the way she means to go, whichever way she faced; with no way given, out of reach of whoever she watches, or else ahead
		const AActor* T = Target.Get();
		const FVector Way = !Intent.IsNearlyZero() ? Intent.GetSafeNormal2D() : T ? (Body->GetActorLocation() - T->GetActorLocation()).GetSafeNormal2D() : Body->GetActorForwardVector();
		if (!Start(Rolls, ERole::Dodge, 0.07f))
		{
			return false;
		}
		Body->SetActorRotation(FRotator(0, Way.Rotation().Yaw, 0));
		FDHImpact::Move(TEXT("Cloth"), Body, Body->GetActorLocation(), 0.6f);
		Held = EDHFightInput::None;
		Combat->Enter(EDHCombatState::Dodge);
		return true;
	}
	if (!Intent.IsNearlyZero())
	{
		Name = Side(TEXT("Dodge_"), Intent);
		if (!Pose.bStrafe)
		{
			// the hop is drawn for four ways; the body turns the rest of the way to where she wants to go
			const FRotator Facing(0, Body->GetActorRotation().Yaw, 0);
			const FVector Local = Facing.UnrotateVector(Intent);
			const float Angle = FMath::RadiansToDegrees(FMath::Atan2(Local.Y, Local.X));
			Body->SetActorRotation(FRotator(0, Facing.Yaw + Angle - FMath::RoundToFloat(Angle / 90.f) * 90.f, 0));
		}
	}
	if (!Start(Name, ERole::Dodge, 0.06f))
	{
		return false;
	}
	Held = EDHFightInput::None;
	Combat->Enter(EDHCombatState::Dodge);
	return true;
}

void UDHFightComponent::Strike(const FDHMove& Move, float Old, float New)
{
	const USkeletalMeshComponent* Mesh = Body->GetMesh();
	const bool bFoot = LimbOf(Move.Limb) >= 2;
	// Where the knuckles or the sole are is read from the clip, not from the figure on screen: the figure is blended with whatever she did
	// before and is only drawn once this frame is over, and a blow that lands on a fast machine has to land on a slow one. The way the
	// blow went since the last frame is walked in short stretches, with the ground she covers in that time.
	const FTransform Space = Mesh->GetComponentTransform();
	const FVector Ahead = Body->GetActorForwardVector(), Right = Body->GetActorRightVector();
	const float T0 = FMath::Max(Old, Move.HitStart), T1 = FMath::Max(FMath::Min(New, Move.HitEnd), T0);
	// A tool strikes along its length: the same walk is made for its point and for three places down the shaft, the point first
	const int32 Lanes = Move.HasTool() ? 4 : 1;
	int32 Count = 2;
	TArray<FVector, TInlineAllocator<68>> Way;
	if (Move.Path.Num() > 0)
	{
		const int32 Stretches = FMath::Clamp(FMath::CeilToInt((T1 - T0) * 120.f), 1, 16);
		Count = Stretches + 1;
		for (int32 l = 0; l < Lanes; ++l)
		{
			for (int32 i = 0; i <= Stretches; ++i)
			{
				const float T = FMath::Lerp(T0, T1, static_cast<float>(i) / Stretches);
				const FVector2D D = (Move.TravelAt(T) - Move.TravelAt(Old)) * Now.Step;
				Way.Add(Space.TransformPosition(Move.PathAt(T, Lanes > 1 ? l / (Lanes - 1.f) : 0.f)) + Ahead * D.X + Right * D.Y);
			}
		}
	}
	else
	{
		// a move with no path written for it: the bone is the wrist or the ankle, and what lands is a little further on
		const FVector Joint = Mesh->GetSocketLocation(Move.Limb);
		const FVector Along = (Joint - Mesh->GetSocketLocation(Mesh->GetParentBone(Move.Limb))).GetSafeNormal();
		Way.Add(Joint + (bFoot ? Ahead * 9.f : Along * 8.f));
		Way.Add(Way[0]);
	}
	const float Mine = Move.Radius > 0.f ? Move.Radius : bFoot ? 9.f : 6.f;
	for (const TWeakObjectPtr<APawn>& Each : Around)
	{
		APawn* Other = Each.Get();
		UDHVitalsComponent* V = Other ? UDHVitalsComponent::Of(Other) : nullptr;
		if (!V || !V->IsAlive() || Touched.Contains(Other))
		{
			continue;
		}
		const FVector At = Other->GetActorLocation();
		if (FVector::DistSquared2D(At, Way[0]) > FMath::Square(220.f))
		{
			continue;
		}
		const ACharacter* Them = Cast<ACharacter>(Other);
		const float Half = Them ? Them->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 87.f;
		// whoever is held in view is meant: near is as good as on them
		const float Wide = Homes(Other) ? Mine + AimRadius : Mine;
		const UDHPhysiqueComponent* Flesh = Other->FindComponentByClass<UDHPhysiqueComponent>();
		const bool bLies = Flesh && Flesh->IsDown();
		FName Limb;
		FVector Skin = FVector::ZeroVector;
		// a body is the line from its feet to its head, as thick as a chest: far thinner than the capsule it walks in
		FVector OnBlow = Way[0], OnBody = At, From = Way[0], Here = Way[0];
		bool bLanded = false;
		for (int32 i = 1; i < Way.Num() && !bLanded; ++i)
		{
			if (i % Count == 0)
			{
				continue;		// the next place along the tool begins here
			}
			From = Way[i - 1];
			Here = Way[i];
			if (bLies)
			{
				// someone on the ground is where their limbs are
				Limb = Flesh->Meet(From, Here, Wide, Skin);
				OnBlow = Skin;
				bLanded = !Limb.IsNone();
				continue;
			}
			FMath::SegmentDistToSegment(From, Here, At - FVector(0, 0, Half - 8.f), At + FVector(0, 0, Half - 6.f), OnBlow, OnBody);
			bLanded = FVector::DistSquared(OnBlow, OnBody) <= FMath::Square(BodyRadius + Wide);
		}
		if (!bLanded)
		{
			continue;
		}
		Touched.Add(Other);
		UDHFightComponent* Theirs = Other->FindComponentByClass<UDHFightComponent>();
		if (Theirs && Theirs->IsSafe())
		{
			UDHMomentumSubsystem::Feed(Other, EDHFeat::Dodge, Move.Name, Body);
			continue;
		}
		const UDHDamageType* Kind = GetDefault<UDHDamageType>(Move.Kind == EDHHitKind::Heavy ? UDHDamageHeavy::StaticClass() : UDHDamageLight::StaticClass());
		FDHHit H;
		const bool bArmed = Move.HasTool() && Body->IsPlayerControlled();
		H.Damage = Move.Damage * (bArmed ? ArmedDamage : Body->IsPlayerControlled() ? HandDamage : 1.f);
		if (const UDHArmsComponent* Arms = Move.HasTool() ? Body->FindComponentByClass<UDHArmsComponent>() : nullptr)
		{
			// one blade is better made than the other
			const UDHWeaponData* Tool = Arms->GetWeapon();
			H.Damage *= Tool && !Tool->bGun ? Tool->Edge : 1.f;
		}
		H.Kind = Move.Kind;
		H.Stagger = Move.Stagger * (bArmed ? ArmedStagger : 1.f);
		H.Push = Move.Push;
		H.bBlockable = Kind->bBlockable;
		H.HeadScale = Kind->HeadScale;
		H.LimbScale = Kind->LimbScale;
		// a hook comes round from the side, a jab straight on: the blow travels partly the way the fist was going
		H.Direction = (Body->GetActorForwardVector() * 0.65f + (Here - From).GetSafeNormal2D() * 0.35f).GetSafeNormal2D();
		H.Point = OnBlow;
		// What the body feels: the limb the knuckles meet first, and the weight behind them at the speed they really have. That a blow landed is
		// judged a little generously, so where no limb is touched the nearest one takes it
		if (Flesh && !bLies)
		{
			Limb = Flesh->Meet(From, Here + (Here - From).GetSafeNormal() * 6.f, Mine + 3.f, Skin);
			if (Limb.IsNone())
			{
				Limb = Flesh->Nearest(OnBlow);
			}
		}
		H.Limb = Limb;
		{
			const float Mid = FMath::Clamp(T1, Move.HitStart + 0.01f, FMath::Max(Move.HitEnd - 0.01f, Move.HitStart + 0.01f)), Span = 0.02f;
			const FVector2D Walked = (Move.TravelAt(Mid) - Move.TravelAt(Mid - Span)) * Now.Step;
			const FVector Went = Move.PathAt(Mid) - Move.PathAt(FMath::Max(Mid - Span, Move.HitStart)) + FVector(Walked.X, Walked.Y, 0.);
			const float Speed = FMath::Clamp(static_cast<float>(Went.Size()) / FMath::Clamp(Mid - FMath::Max(Mid - Span, Move.HitStart), 0.005f, Span), 350.f, 1400.f);
			// a fist has the forearm and some of the shoulder behind it, a foot the leg; a heavy blow is thrown with the hips
			const float Behind = (Move.HasTool() ? 4.5f : bFoot ? 7.f : 3.6f) * (Move.Kind == EDHHitKind::Heavy ? 1.6f : 1.f);
			H.Impulse = Behind * Speed;
		}
		H.React = Move.React;
		H.Tool = !Move.Tool.IsNone() ? Move.Tool : Move.HasTool() ? FName(TEXT("Shaft")) : bFoot ? FName(TEXT("Foot")) : FName(TEXT("Fist"));
		H.Causer = Body;
		H.By = Body->GetController();
		const bool bBlocked = Theirs && Theirs->WouldBlock(H);
		if (bBlocked && (Theirs->IsParrying() || (!Theirs->Body->IsPlayerControlled() && FMath::FRand() < Theirs->ParryChance)))
		{
			// beaten aside: nothing lands, and whoever threw it stands open
			if (Theirs->Body->IsPlayerControlled() && Theirs->Style.IsNone() && UDHGrappleSubsystem::Catch(Theirs->Body, Body, Move))
			{
				++Theirs->Parries;
				Theirs->ParriedAgo = 0.f;
				Theirs->Heat = Theirs->FightMemory;
				Theirs->Finish(0.12f);
				Finish(0.12f);
				return;
			}
			Theirs->Parry(H, this, Move.Kind == EDHHitKind::Heavy);
			return;
		}
		if (Theirs && Theirs->IsOpen() && !bBlocked)
		{
			H.Damage *= OpenDamage;
			H.Stagger = FMath::Max(H.Stagger * 1.35f, 1.05f * V->Poise);
			Theirs->OpenLeft = 0.f;
		}
		else if (Theirs && Theirs->IsRecovering() && !bBlocked)
		{
			H.Stagger *= Theirs->RecoverStagger;
		}
		V->ApplyHit(H);
		if (Physique && !Move.HasTool() && !bFoot)
		{
			Physique->Recoil(Move.Limb, -H.Direction * H.Impulse * (bBlocked ? 0.45f : 0.25f));
		}
		// heard, felt and seen (DHImpact); a blow with weight holds both still for a moment
		H.bBlocked = bBlocked;
		const float Hang = FDHImpact::Blow(H, Body, Other, Move.HitStop, Move.Shake);
		Freeze(Hang);
		if (Theirs)
		{
			Theirs->Freeze(Hang);
		}
		Land(Move, H, Other, bBlocked);
	}
}

void UDHFightComponent::Land(const FDHMove& Move, const FDHHit& Hit, AActor* Other, bool bBlocked)
{
	if (!bBlocked)
	{
		UDHMomentumSubsystem::Feed(Body, EDHFeat::Blow, KinOf(Style, Move.Name), Other);
	}
	UDHCrowdSubsystem::Noise(this, Hit.Point, 1100.f);
}

void UDHFightComponent::Parry(const FDHHit& Hit, UDHFightComponent* Theirs, bool bHeavy)
{
	++Parries;
	UDHMomentumSubsystem::Feed(Body, EDHFeat::Counter, TEXT("Parry"), Theirs ? Theirs->Body.Get() : nullptr);
	ParriedAgo = 0.f;
	Heat = FightMemory;
	// she turns to the blow, and the arms sweep it away; from the next moment on she may strike
	Body->SetActorRotation((-Hit.Direction.GetSafeNormal2D()).Rotation());
	if (!Start(TEXT("Parry"), ERole::React, 0.03f))
	{
		Start(BlockHit, ERole::React, 0.03f, 0.5f);
	}
	FDHHit Told = Hit;
	Told.Damage = Told.Stagger = Told.Push = 0.f;
	Told.bBlocked = Told.bParried = true;
	if (Vitals)
	{
		Vitals->OnHit.Broadcast(Told, EDHReaction::None);
	}
	const bool bMetal = !Style.IsNone() || (Theirs && !Theirs->Style.IsNone());
	FVector At = Hit.Point + Body->GetActorForwardVector() * 12.f;
	if (const APlayerController* Eyes = GetWorld()->GetFirstPlayerController(); Eyes && Eyes->PlayerCameraManager)
	{
		// seen from behind her shoulder, the clash lies hidden by her head: drawn a little nearer to the eye and to the open side
		const FRotationMatrix View(Eyes->PlayerCameraManager->GetCameraRotation());
		At += View.GetScaledAxis(EAxis::Y) * 34.f + (Eyes->PlayerCameraManager->GetCameraLocation() - At).GetSafeNormal() * 45.f;
	}
	FDHStock::Play(this, TEXT("SW_DH_Parry"), At, bHeavy ? 1.f : .85f, FMath::FRandRange(.96f, 1.05f), 4200.f);
	FDHStock::Play(this, bMetal ? TEXT("SW_DH_HitHook") : TEXT("SW_DH_HitGuard"), At, .7f, FMath::FRandRange(1.05f, 1.15f), 2600.f);
	if (UNiagaraSystem* N = FDHStock::Fx(TEXT("NS_DH_Parry")))
	{
		UDHWeaponComponent::Puff(this, N, At, Body->GetActorRotation());
	}
	// the world holds its breath: longer than for any blow
	const float Hang = bHeavy ? 0.17f : 0.13f;
	Freeze(Hang);
	for (UDHFightComponent* Each : {this, Theirs})
	{
		if (APlayerController* P = Each && Each->Body ? Cast<APlayerController>(Each->Body->GetController()) : nullptr)
		{
			P->ClientStartCameraShake(UDHShakeBlow::StaticClass(), Each == this ? 1.5f : 2.f);
		}
	}
	if (Theirs && Theirs->Vitals && Theirs->Combat && Theirs->Vitals->IsAlive())
	{
		// thrown back by their own weight, arms wide
		FDHHit Back;
		Back.Kind = Hit.Kind;
		Back.Stagger = 1.25f * Theirs->Vitals->Poise;
		Back.Push = bHeavy ? 330.f : 240.f;
		Back.bBlockable = false;
		Back.bCounter = true;
		Back.HeadScale = Back.LimbScale = 1.f;
		Back.Direction = -Hit.Direction;
		Back.Point = ChestOf(Theirs->Body);
		Back.Causer = Body;
		Back.By = Body->GetController();
		if (Theirs->Find(TEXT("Stagger_Open")))
		{
			Back.React = TEXT("Open");
		}
		Theirs->Vitals->ApplyHit(Back);
		if (Theirs->Combat->GetState() == EDHCombatState::Hit)
		{
			Theirs->OpenLeft = Theirs->OpenTime;
			Theirs->Combat->SetStateLength(FMath::Max(Theirs->OpenTime, Theirs->Now.Move ? Theirs->Now.Move->Free : 0.f));
		}
		Theirs->Freeze(Hang);
	}
	UDHCrowdSubsystem::Noise(this, Hit.Point, 1300.f);
}

void UDHFightComponent::Freeze(float Seconds)
{
	if (Seconds <= 0.f || !GetOwner())
	{
		return;
	}
	// a short pause that comes during a long one does not end it early
	const double Until = GetWorld()->GetTimeSeconds() + Seconds;
	if (GetWorld()->GetTimerManager().IsTimerActive(Thaw) && ThawAt >= Until)
	{
		return;
	}
	ThawAt = Until;
	GetOwner()->CustomTimeDilation = 0.04f;
	GetWorld()->GetTimerManager().SetTimer(Thaw, FTimerDelegate::CreateWeakLambda(this, [this]()
	{
		if (AActor* O = GetOwner())
		{
			O->CustomTimeDilation = 1.f;
		}
	}), Seconds, false);
}

// ---------------------------------------------------------------------------------------------- being hit
bool UDHFightComponent::WouldBlock(const FDHHit& Hit) const
{
	return Body && Combat && Combat->GetState() == EDHCombatState::Block && Hit.bBlockable && (Hit.Direction | Body->GetActorForwardVector()) < -0.2f;
}

void UDHFightComponent::Guarding(FDHHit& Hit)
{
	if (IsSafe())
	{
		// out of the way in time: the blow passes through where she was
		Hit.Damage = Hit.Stagger = Hit.Push = 0.f;
	}
	else if (WouldBlock(Hit))
	{
		Hit.bBlocked = true;
		Hit.Damage *= BlockDamage;
		Hit.Stagger *= BlockStagger;
	}
}

void UDHFightComponent::Felt(const FDHHit& Hit, EDHReaction Reaction)
{
	if (!Combat || !Resolve())
	{
		return;
	}
	Heat = FightMemory;
	const EDHCombatState State = Combat->GetState();
	if (State == EDHCombatState::Down && Now.Role == ERole::Rise && Vitals && Vitals->IsAlive() && (Reaction == EDHReaction::Stagger || Reaction == EDHReaction::Knockdown))
	{
		// caught while getting up: down again
		Topple(Hit);
		return;
	}
	if (State == EDHCombatState::Attack && Reaction == EDHReaction::Flinch && !Hit.bBlocked && Vitals && !Body->IsPlayerControlled() && Vitals->Rank <= EDHRank::Veteran
		&& IsWinding() && FMath::FRand() < BalkChance * (Vitals->Rank == EDHRank::Veteran ? 0.5f : 1.f))
	{
		// struck while winding up: he lets it be
		Combat->Enter(EDHCombatState::Free);
		Start(Give(TEXT("Flinch_"), Hit), ERole::React, 0.05f);
		return;
	}
	if (State != EDHCombatState::Free && State != EDHCombatState::Block)
	{
		return;
	}
	if (Hit.bBlocked)
	{
		if (Reaction == EDHReaction::None || Reaction == EDHReaction::Flinch)
		{
			Start(BlockHit, ERole::React, 0.04f, FMath::Clamp(Hit.Push / 300.f, 0.6f, 1.6f));
		}
	}
	else if (Reaction == EDHReaction::Flinch && (!Now.Move || bFading || Now.Role == ERole::React))
	{
		Start(Give(TEXT("Flinch_"), Hit), ERole::React, 0.05f);
	}
}

/** Lets the body fall by its own weight. The clip is only what the muscles still try to do: to break a fall backward, or one onto the face. */
bool UDHFightComponent::Topple(const FDHHit& Hit)
{
	if (!Physique || !Physique->IsReady())
	{
		return false;
	}
	const bool bAhead = (Hit.Direction.GetSafeNormal2D() | Body->GetActorForwardVector()) > 0.3f;
	if (!Start(bAhead && Find(FallFront) ? FallFront : Knockdown, ERole::Fall, 0.12f, 1.f, true, false))
	{
		return false;
	}
	Physique->Throw(Hit);
	bLaid = false;
	// not before the body has come to rest; this is only for one that never does
	const FDHMove* Up = Find(GetUp);
	RiseAt = Combat->GetStateTime() + 5.5f;
	Combat->SetStateLength(Combat->GetState() == EDHCombatState::Down ? RiseAt + (Up ? Up->Free : 0.6f) : 0.f);
	return true;
}

void UDHFightComponent::Changed(EDHCombatState State, EDHCombatState Before)
{
	if (!Resolve() || !Combat)
	{
		return;
	}
	const FDHHit& Hit = Combat->GetLastHit();
	const auto Fall = [&]()
	{
		// she falls onto her back, away from the blow
		if (!Hit.Direction.IsNearlyZero())
		{
			Body->SetActorRotation((-Hit.Direction.GetSafeNormal2D()).Rotation());
		}
		return Start(Knockdown, ERole::Fall, 0.06f, FMath::Clamp(Hit.Push / 420.f, 0.7f, 1.4f), true, false);
	};
	if (State == EDHCombatState::Hit)
	{
		Tired = 0.f;
		// sent back, he goes twice as far as one who only gives way
		const bool bBack = Hit.Reel == EDHReel::Back;
		if (Start(Give(TEXT("Stagger_"), Hit), ERole::React, 0.05f, bBack ? FMath::Clamp(Hit.Push / 190.f, 1.7f, 2.5f) : FMath::Clamp(Hit.Push / 300.f, 0.5f, 1.5f)))
		{
			// broken, he stands there for as long as it lasts
			const float Broken = Vitals && Vitals->IsBroken() && !Body->IsPlayerControlled() ? FMath::Min(Vitals->BrokenTime * 0.6f, 1.5f) : 0.f;
			Combat->SetStateLength(FMath::Max(Now.Move->Free, Broken));
		}
	}
	else if (State == EDHCombatState::Down)
	{
		if (Topple(Hit))
		{
			return;
		}
		if (Fall())
		{
			const FDHMove* Up = Find(GetUp);
			// someone nearly done for is slow to get up: that is when they can be finished
			const bool bBeaten = Vitals && Vitals->GetFraction() <= FinishBelow && !Body->IsPlayerControlled();
			RiseAt = Now.Move->Length + (bBeaten ? BeatenTime : LieTime);
			Combat->SetStateLength(RiseAt + (Up ? Up->Free : 0.6f));
		}
	}
	else if (State == EDHCombatState::Dead)
	{
		if (Now.Role == ERole::Fall && Before == EDHCombatState::Down && Hit.Direction.Z < -0.5f)
		{
			// run through where they lay
			Start(Finished, ERole::Fall, 0.05f, 1.f, true, false);
			if (Physique)
			{
				Physique->Die();
			}
		}
		else if (Now.Role != ERole::Fall)
		{
			if (!Topple(Hit))
			{
				Fall();
			}
		}
		else if (Physique)
		{
			Physique->Die();
		}
	}
	else if (State == EDHCombatState::Free && Before == EDHCombatState::Dead)
	{
		Cut();
		Heat = 0.f;
		if (Physique)
		{
			Physique->Restore();
		}
	}
}

// ---------------------------------------------------------------------------------------------- every frame
void UDHFightComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	UDHFootMovement* Feet = Body ? Cast<UDHFootMovement>(Body->GetCharacterMovement()) : nullptr;
	if (Feet)
	{
		Feet->Release();
	}
	if (!Resolve() || !Combat)
	{
		return;
	}
	UCharacterMovementComponent* Mv = Body->GetCharacterMovement();
	const bool bGround = Mv->IsMovingOnGround();
	const FRotator Facing(0, Body->GetActorRotation().Yaw, 0);
	// one long frame must not throw a press away before it was looked at
	if (Held != EDHFightInput::None && (HeldFor += FMath::Min(DeltaTime, 0.05f)) > BufferTime)
	{
		Held = EDHFightInput::None;
	}
	RaisedFor += DeltaTime;
	ParriedAgo += DeltaTime;
	OpenLeft = FMath::Max(OpenLeft - DeltaTime, 0.f);
	Tired = FMath::Max(Tired - DeltaTime, 0.f);
	const bool bWants = Held != EDHFightInput::None || !Intent.IsNearlyZero();
	const auto HeavyNow = [&]() { return !Intent.IsNearlyZero() && (Intent | Body->GetActorForwardVector()) > 0.5f ? HeavyAhead : HeavyStand; };
	// the heavy button finishes someone who lies beaten, and is the heavy blow otherwise
	const auto Heavy = [&](AActor* At)
	{
		AActor* Down = Beaten();
		return (Down && Execute(Down)) || Blow(Pick(true, HeavyNow()), At);
	};

	// ---- the move in hand
	if (Now.Move)
	{
		const FDHMove& M = *Now.Move;
		const EDHCombatState State = Combat->GetState();
		const float Old = Now.Time;
		Now.Time = M.bLoop ? Old + DeltaTime : FMath::Min(Old + DeltaTime, M.Length);
		if (Feet && bGround && !bFading && DeltaTime > UE_SMALL_NUMBER && M.Travel.Num() > 1)
		{
			const FVector2D D = (M.TravelAt(Now.Time) - M.TravelAt(Old)) * Now.Step;
			FVector Go = (Facing.RotateVector(FVector::ForwardVector) * D.X + Facing.RotateVector(FVector::RightVector) * D.Y) / DeltaTime;
			const float Mid = (M.HitStart + M.HitEnd) * 0.5f;
			if (Now.Role == ERole::Attack && M.Strikes() && Now.Time < Mid && Homes(Aim.Get()))
			{
				// they gave ground since the blow began: she is drawn after them by what is missing, and no faster than a slide of the foot
				const FVector To = Aim->GetActorLocation() - Body->GetActorLocation();
				const float Short = To.Size2D() - BodyRadius + 6.f - M.Reach - (M.TravelAt(Mid).X - M.TravelAt(Now.Time).X) * Now.Step;
				if (Short > 0.f && Short < 120.f && FMath::Abs(To.Z) < 90.f)
				{
					Go += To.GetSafeNormal2D() * FMath::Min(Short / FMath::Max(Mid - Now.Time, DeltaTime), AimPull);
				}
			}
			Feet->Drive(Go);
		}
		if (Now.Role == ERole::Attack)
		{
			if (M.Kill > 0.f)
			{
				if (AActor* V = Victim.Get())
				{
					if (Now.Time < M.Kill)
					{
						Body->SetActorRotation(FMath::RInterpConstantTo(Facing, (ChestOf(V) - Body->GetActorLocation()).GetSafeNormal2D(UE_SMALL_NUMBER, AimWay).Rotation(), DeltaTime, TurnRate));
					}
					else if (Old < M.Kill)
					{
						Slay(M, V);
					}
				}
			}
			else if (Now.Time < (Homes(Aim.Get()) ? M.HitEnd : M.HitStart))
			{
				const FVector Way = Aim.IsValid() ? (Aim->GetActorLocation() - Body->GetActorLocation()).GetSafeNormal2D() : AimWay;
				if (!Way.IsNearlyZero())
				{
					Body->SetActorRotation(FMath::RInterpConstantTo(Facing, Way.Rotation(), DeltaTime, TurnRate));
				}
			}
			const float Swing = FMath::Max(M.HitStart - (M.Kind == EDHHitKind::Heavy ? .09f : .05f), .01f);
			if (M.Strikes() && Old < Swing && Now.Time >= Swing && !bFading)
			{
				const bool bBig = M.Kind == EDHHitKind::Heavy || M.HasTool() || LimbOf(M.Limb) >= 2;
				FDHImpact::Move(bBig ? TEXT("AirHeavy") : TEXT("Air"), Body, Body->GetActorLocation() + Body->GetActorForwardVector() * 40.f + FVector(0, 0, 40), bBig ? 0.5f : 0.25f);
			}
			if (M.Strikes() && Now.Time >= M.HitStart && Old <= M.HitEnd && !bFading)
			{
				Strike(M, Old, Now.Time);
			}
			if (M.Strikes() && Old <= M.HitEnd && Now.Time > M.HitEnd && Touched.IsEmpty() && !bFading)
			{
				OnMissed.Broadcast(M.Name);
				if (!Body->IsPlayerControlled())
				{
					// too far into it to do anything else at once
					Tired = FMath::Max(M.Free - Now.Time, 0.f) + RecoverTime;
					Held = EDHFightInput::None;
				}
			}
			if (TakeBack > 0.f && Now.Time >= TakeBack && State == EDHCombatState::Attack)
			{
				Finish(0.22f);
				Combat->Enter(EDHCombatState::Free);
			}
			else if (State != EDHCombatState::Attack)
			{
				// something else took her out of the blow and has not replaced the clip
				Finish(0.12f);
			}
			else if (Held == EDHFightInput::Dodge && Now.Time >= M.Chain)
			{
				Dodge();
			}
			else if (Held == EDHFightInput::Grab && Now.Time >= M.Chain)
			{
				TakeHold(Meant(Aim.Get()));
			}
			else if ((Held == EDHFightInput::Light || Held == EDHFightInput::Heavy) && Now.Time >= M.Chain)
			{
				const FName Next = !M.Next.IsNone() ? M.Next : Now.Time >= M.Free ? Opening() : NAME_None;
				AActor* For = Meant(Aim.Get());
				if (Held == EDHFightInput::Heavy)
				{
					// out of a light blow she is in close already: the heavy one comes up from under, unless she is told to go forward or someone lies there to be finished
					const FDHMove* Up = Style.IsNone() && !Body->IsPlayerControlled() && M.Kind == EDHHitKind::Light && HeavyNow() == HeavyStand ? Find(HeavyUp) : nullptr;
					AActor* Down = Up ? Beaten() : nullptr;
					if (!MakeEnd(For) && !(Down && Execute(Down)) && (Beaten() || !FollowDown(true)) && !(Up && Blow(HeavyUp, For)) && (Beaten() || !RunOn(EDHFightInput::Heavy)))
					{
						Heavy(For);
					}
				}
				else if (!Next.IsNone() && !FollowDown(false) && !RunOn(EDHFightInput::Light))
				{
					Blow(Pick(false, Next), For);
				}
			}
			else if (Now.Time >= M.Length || (Now.Time >= M.Free && bWants))
			{
				Finish(bWants ? 0.24f : 0.2f);
				Combat->Enter(EDHCombatState::Free);
			}
		}
		else if (Now.Role == ERole::Dodge)
		{
			if (State != EDHCombatState::Dodge)
			{
				Finish(0.12f);
			}
			else if (Now.Time >= M.Length || (Now.Time >= M.Free && bWants))
			{
				Finish(0.15f);
				Combat->Enter(EDHCombatState::Free);
			}
		}
		else if (Now.Role == ERole::Fall)
		{
			const bool bFlesh = Physique && Physique->IsDown();
			if (State == EDHCombatState::Down && bFlesh && !bLaid && Physique->IsSettled())
			{
				bLaid = true;
				FDHStock::Play(this, TEXT("SW_DH_BodyFall"), ChestOf(Body), .7f, FMath::FRandRange(.93f, 1.05f), 2200.f);
				const FDHMove* Up = Find(Physique->IsProne() ? GetUpFront : GetUp);
				const bool bBeaten = Vitals && Vitals->GetFraction() <= FinishBelow && !Body->IsPlayerControlled();
				RiseAt = Combat->GetStateTime() + FMath::Max(bBeaten ? BeatenTime : LieTime, float(PinnedUntil - GetWorld()->GetTimeSeconds()));
				Combat->SetStateLength(RiseAt + (Up ? Up->Free : 0.6f));
			}
			if (State == EDHCombatState::Down && Combat->GetStateTime() >= RiseAt)
			{
				const bool bFace = bFlesh && Physique->IsProne() && Find(GetUpFront);
				Start(bFace ? GetUpFront : GetUp, ERole::Rise, bFlesh ? 0.02f : 0.12f, 1.f, false, false);
				if (bFlesh)
				{
					Physique->Rise();
					Combat->SetStateLength(Combat->GetStateTime() + Now.Move->Free);
				}
			}
		}
		else if (!Now.bHold && !bFading)
		{
			const bool bCalm = State == EDHCombatState::Free || State == EDHCombatState::Block;
			if (Now.Time >= M.Length || (bCalm && Now.Time >= M.Free && bWants))
			{
				Finish(0.16f);
			}
		}
	}

	// ---- something new
	const bool bWasRushing = IsRushing();
	if (IsRushing())
	{
		Rushing(DeltaTime);
	}
	const bool bRan = bWasRushing && !IsRushing();
	EDHCombatState State = Combat->GetState();
	const bool bIdle = Tired > 0.f ? false : !Now.Move || bFading || ((Now.Role == ERole::React || Now.Role == ERole::Rise) && Now.Time >= Now.Move->Free);
	if ((State == EDHCombatState::Free || State == EDHCombatState::Block) && bIdle && bGround && Held != EDHFightInput::None)
	{
		// whom she ran in on is whom the blow is for
		AActor* For = Held != EDHFightInput::Dodge ? Meant(bRan ? Goal() : nullptr) : nullptr;
		if (Held == EDHFightInput::Dodge)
		{
			Dodge();
		}
		else if (Held == EDHFightInput::Heavy)
		{
			// after a run in she is as near as she gets: a second one would never end
			if (!MakeEnd(For, bRan) && (Beaten() || !FollowDown(true)) && (bRan || Beaten() || !Rush(EDHFightInput::Heavy, HeavyNow())))
			{
				Heavy(For);
			}
		}
		else if (Held == EDHFightInput::Grab)
		{
			if (bRan || !Rush(EDHFightInput::Grab, TEXT("Shove")))
			{
				TakeHold(For);
			}
		}
		else if (!FollowDown(false) && (bRan || !Rush(EDHFightInput::Light, Opening())))
		{
			Blow(Pick(false, Opening()), For);
		}
		State = Combat->GetState();
	}
	if (bBlock && State == EDHCombatState::Free && bIdle && bGround)
	{
		Combat->Enter(EDHCombatState::Block);
	}
	else if (!bBlock && State == EDHCombatState::Block)
	{
		Combat->Enter(EDHCombatState::Free);
	}
	State = Combat->GetState();

	bFollowed &= State == EDHCombatState::Down;
	// ---- how she stands and steps between moves
	AActor* T = Target.Get();
	const bool bCalm = State == EDHCombatState::Free || State == EDHCombatState::Block;
	Pose.bStrafe = bGround && bCalm && !IsRushing() && ((T && !bSprint) || State == EDHCombatState::Block || bSight);
	if (bSight && bCalm && CanStep() && !SightWay.IsNearlyZero())
	{
		// where the gun points is where she faces, on the ground or off it
		Body->SetActorRotation(FMath::RInterpConstantTo(Facing, SightWay.Rotation(), DeltaTime, TurnRate * 0.8f));
	}
	else if (Pose.bStrafe && T && CanStep())
	{
		const FVector Way = (T->GetActorLocation() - Body->GetActorLocation()).GetSafeNormal2D();
		if (!Way.IsNearlyZero())
		{
			Body->SetActorRotation(FMath::RInterpConstantTo(Facing, Way.Rotation(), DeltaTime, TurnRate * 0.6f));
		}
	}
	Mv->bOrientRotationToMovement = bCalm && !Pose.bStrafe && !bSight;
	if (Now.Move || T || State != EDHCombatState::Free || bSight)
	{
		Heat = FightMemory;
	}
	else
	{
		Heat = FMath::Max(Heat - DeltaTime, 0.f);
	}
	Pose.Guard = FMath::FInterpTo(Pose.Guard, Heat > 0.f ? 1.f : 0.f, DeltaTime, Heat > 0.f ? 9.f : 2.5f);
	Pose.Block = FMath::FInterpTo(Pose.Block, State == EDHCombatState::Block ? 1.f : 0.f, DeltaTime, 16.f);

	// ---- what the animation is to show
	Pose.Cross = FMath::Min(Pose.Cross + DeltaTime * CrossRate, 1.f);
	if (Was.Move)
	{
		Was.Time = Was.Move->bLoop ? Was.Time + DeltaTime : FMath::Min(Was.Time + DeltaTime, Was.Move->Length);
		if (Pose.Cross >= 1.f)
		{
			Was = FSlot();
		}
	}
	if (Now.Move)
	{
		if (bFading)
		{
			Pose.Weight -= DeltaTime * FadeRate;
			if (Pose.Weight <= 0.f)
			{
				Cut();
			}
		}
		else
		{
			Pose.Weight = FMath::Min(Pose.Weight + DeltaTime * CrossRate, 1.f);
		}
	}
	const FSlot* Slots[2] = {&Now, &Was};
	for (int32 i = 0; i < 2; ++i)
	{
		Pose.Move[i] = Slots[i]->Move;
		Pose.Time[i] = Slots[i]->Time;
		Pose.Step[i] = Slots[i]->Step;
		Pose.bFeet[i] = Slots[i]->bFeet;
	}
	Pose.Limb = INDEX_NONE;
	Pose.StopWeight = 0.f;
	if (Now.Move && Now.Role == ERole::Attack && Aim.IsValid())
	{
		// the fist stops on the other's chest and the foot on their belly, however close they stand
		const FVector To = Aim->GetActorLocation() - Body->GetActorLocation(), Ahead = Body->GetActorForwardVector();
		if (FMath::Abs(FVector::CrossProduct(Ahead, To).Z) < 45.f && FMath::Abs(To.Z) < 80.f)
		{
			// what is held in the hands goes where the clip puts it: only a bare fist or foot is stopped
			Pose.Limb = Now.Move->HasTool() ? INDEX_NONE : LimbOf(Now.Move->Limb);
			Pose.Stop = (To | Ahead) - BodyRadius + 4.f;
			Pose.StopWeight = Pose.Limb != INDEX_NONE ? 1.f : 0.f;
		}
	}
}
