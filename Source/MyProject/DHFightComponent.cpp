#include "DHFightComponent.h"

#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "DHWeaponComponent.h"
#include "DHAvocetAnimInstance.h"
#include "DHBlast.h"
#include "DHCameraShake.h"
#include "DHCrowdSubsystem.h"
#include "DHFootMovement.h"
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
	Held = Input;
	HeldFor = 0.f;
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
	return At && At == Target.Get() && Body && Body->IsPlayerControlled();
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
	const AActor* T = Target.Get();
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
	RushFor = Input;
	RushGap = Near;
	RushWas = Gap;
	RushTime = RushStuck = 0.f;
	Held = EDHFightInput::None;
	return true;
}

void UDHFightComponent::Rushing(float DeltaTime)
{
	const AActor* T = Target.Get();
	UDHFootMovement* Feet = Cast<UDHFootMovement>(Body->GetCharacterMovement());
	const EDHCombatState State = Combat->GetState();
	const FVector To = T ? T->GetActorLocation() - Body->GetActorLocation() : FVector::ZeroVector;
	const FVector Way = To.GetSafeNormal2D();
	if (!Homes(T) || !Feet || !Feet->IsMovingOnGround() || State != EDHCombatState::Free || bBlock || bSight || Held == EDHFightInput::Dodge || !CanStep() || (Intent | Way) < -0.4f)
	{
		RushFor = EDHFightInput::None;
		return;
	}
	const float Gap = To.Size2D();
	RushTime += DeltaTime;
	// something stands between them: she strikes from where she got to
	RushStuck = RushWas - Gap < RushSpeed * 0.15f * DeltaTime ? RushStuck + DeltaTime : 0.f;
	RushWas = Gap;
	if (Gap <= RushGap || RushTime > 1.1f || RushStuck > 0.22f)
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
	if (!Start(Name, ERole::Attack, Now.Move && !bFading ? 0.13f : 0.08f, Step))
	{
		return false;
	}
	Gather();
	Aim = T;
	Held = EDHFightInput::None;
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
		FDHStock::Play(this, TEXT("SW_DH_SwingLight"), Body->GetActorLocation(), 0.35f, 0.7f, 1200.f);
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
			continue;
		}
		const UDHDamageType* Kind = GetDefault<UDHDamageType>(Move.Kind == EDHHitKind::Heavy ? UDHDamageHeavy::StaticClass() : UDHDamageLight::StaticClass());
		FDHHit H;
		const bool bArmed = Move.HasTool() && Body->IsPlayerControlled();
		H.Damage = Move.Damage * (bArmed ? ArmedDamage : 1.f);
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
		H.Causer = Body;
		H.By = Body->GetController();
		const bool bBlocked = Theirs && Theirs->WouldBlock(H);
		if (bBlocked && (Theirs->IsParrying() || (!Theirs->Body->IsPlayerControlled() && FMath::FRand() < Theirs->ParryChance)))
		{
			// beaten aside: nothing lands, and whoever threw it stands open
			Theirs->Parry(H, this, Move.Kind == EDHHitKind::Heavy);
			return;
		}
		if (Theirs && Theirs->IsOpen() && !bBlocked)
		{
			H.Damage *= OpenDamage;
			H.Stagger = FMath::Max(H.Stagger * 1.35f, 1.05f * V->Poise);
			Theirs->OpenLeft = 0.f;
		}
		V->ApplyHit(H);
		if (Physique && !Move.HasTool() && !bFoot)
		{
			Physique->Recoil(Move.Limb, -H.Direction * H.Impulse * (bBlocked ? 0.45f : 0.25f));
		}
		// both hang still for a moment: that pause is most of what makes a blow feel heavy
		const float Hang = Move.HitStop * (bBlocked ? 0.6f : 1.f);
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
	const bool bHeavy = Move.Kind == EDHHitKind::Heavy;
	static const TCHAR* Light[3] = {TEXT("SW_DH_HitLight1"), TEXT("SW_DH_HitLight2"), TEXT("SW_DH_HitLight3")};
	static const TCHAR* Hard[2] = {TEXT("SW_DH_HitHeavy1"), TEXT("SW_DH_HitHeavy2")};
	// never the same sound twice running
	const int32 Kinds = bHeavy ? 2 : 3;
	LastSound = (LastSound + 1 + (Kinds > 2 ? FMath::RandHelper(Kinds - 1) : 0)) % Kinds;
	const float Full = FMath::GetMappedRangeValueClamped(FVector2f(6.f, 26.f), FVector2f(.55f, 1.f), Move.Damage);
	FDHStock::Play(this, bBlocked ? TEXT("SW_DH_HitGuard") : Move.HasTool() ? TEXT("SW_DH_HitHook") : bHeavy ? Hard[LastSound] : Light[LastSound], Hit.Point, Full, FMath::FRandRange(.94f, 1.07f), 2600.f);
	// dust beaten out of clothes, and a scuff of sand where a hard blow drives the feet back
	if (UNiagaraSystem* N = FDHStock::Fx(bHeavy ? TEXT("NS_DH_BlowHeavy") : TEXT("NS_DH_BlowLight")))
	{
		UDHWeaponComponent::Puff(this, N, Hit.Point, (-Hit.Direction).Rotation());
	}
	const ACharacter* Them = Cast<ACharacter>(Other);
	if (bHeavy && Them && Them->GetCharacterMovement() && Them->GetCharacterMovement()->IsMovingOnGround())
	{
		if (UNiagaraSystem* N = FDHStock::Fx(TEXT("NS_DH_BlowScuff")))
		{
			const FVector Floor = Them->GetActorLocation() - FVector(0, 0, Them->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() - 4.f);
			UDHWeaponComponent::Puff(this, N, Floor, Hit.Direction.Rotation());
		}
	}
	if (APlayerController* P = Cast<APlayerController>(Body->GetController()))
	{
		P->ClientStartCameraShake(UDHShakeBlow::StaticClass(), Move.Shake * (bBlocked ? .6f : 1.f));
	}
	if (const APawn* Pawn = Cast<APawn>(Other))
	{
		if (APlayerController* P = Cast<APlayerController>(Pawn->GetController()))
		{
			P->ClientStartCameraShake(UDHShakeBlow::StaticClass(), Move.Shake * 1.5f);
		}
	}
	UDHCrowdSubsystem::Noise(this, Hit.Point, 1100.f);
}

void UDHFightComponent::Parry(const FDHHit& Hit, UDHFightComponent* Theirs, bool bHeavy)
{
	++Parries;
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
		if (Start(Give(TEXT("Stagger_"), Hit), ERole::React, 0.05f, FMath::Clamp(Hit.Push / 300.f, 0.5f, 1.5f)))
		{
			Combat->SetStateLength(Now.Move->Free);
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
	if (Held != EDHFightInput::None && (HeldFor += DeltaTime) > BufferTime)
	{
		Held = EDHFightInput::None;
	}
	RaisedFor += DeltaTime;
	ParriedAgo += DeltaTime;
	OpenLeft = FMath::Max(OpenLeft - DeltaTime, 0.f);
	const bool bWants = Held != EDHFightInput::None || !Intent.IsNearlyZero();
	const auto HeavyNow = [&]() { return !Intent.IsNearlyZero() && (Intent | Body->GetActorForwardVector()) > 0.5f ? HeavyAhead : HeavyStand; };
	// the heavy button finishes someone who lies beaten, and is the heavy blow otherwise
	const auto Heavy = [&](AActor* At)
	{
		AActor* Down = Beaten();
		return (Down && Execute(Down)) || Blow(HeavyNow(), At);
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
				FDHStock::Play(this, bBig ? TEXT("SW_DH_SwingHeavy") : TEXT("SW_DH_SwingLight"), Body->GetActorLocation() + Body->GetActorForwardVector() * 40.f + FVector(0, 0, 40), bBig ? .6f : .42f, FMath::FRandRange(.93f, 1.08f), 1600.f);
			}
			if (M.Strikes() && Now.Time >= M.HitStart && Old <= M.HitEnd && !bFading)
			{
				Strike(M, Old, Now.Time);
			}
			if (State != EDHCombatState::Attack)
			{
				// something else took her out of the blow and has not replaced the clip
				Finish(0.12f);
			}
			else if (Held == EDHFightInput::Dodge && Now.Time >= M.Chain)
			{
				Dodge();
			}
			else if ((Held == EDHFightInput::Light || Held == EDHFightInput::Heavy) && Now.Time >= M.Chain)
			{
				const FName Next = !M.Next.IsNone() ? M.Next : Now.Time >= M.Free ? Opening() : NAME_None;
				if (Held == EDHFightInput::Heavy)
				{
					// out of a light blow she is in close already: the heavy one comes up from under, unless she is told to go forward or someone lies there to be finished
					const FDHMove* Up = Style.IsNone() && M.Kind == EDHHitKind::Light && HeavyNow() == HeavyStand ? Find(HeavyUp) : nullptr;
					AActor* Down = Up ? Beaten() : nullptr;
					if (!(Down && Execute(Down)) && !(Up && Blow(HeavyUp, Aim.Get())))
					{
						Heavy(Aim.Get());
					}
				}
				else if (!Next.IsNone())
				{
					Blow(Next, Aim.Get());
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
				RiseAt = Combat->GetStateTime() + (bBeaten ? BeatenTime : LieTime);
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
	const bool bIdle = !Now.Move || bFading || ((Now.Role == ERole::React || Now.Role == ERole::Rise) && Now.Time >= Now.Move->Free);
	if ((State == EDHCombatState::Free || State == EDHCombatState::Block) && bIdle && bGround && Held != EDHFightInput::None)
	{
		if (Held == EDHFightInput::Dodge)
		{
			Dodge();
		}
		else if (Held == EDHFightInput::Heavy)
		{
			// after a run in she is as near as she gets: a second one would never end
			if (bRan || Beaten() || !Rush(EDHFightInput::Heavy, HeavyNow()))
			{
				Heavy(nullptr);
			}
		}
		else if (bRan || !Rush(EDHFightInput::Light, Opening()))
		{
			Blow(Opening(), nullptr);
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
