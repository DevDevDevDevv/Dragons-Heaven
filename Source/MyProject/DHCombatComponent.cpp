#include "DHCombatComponent.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "DHCombatDraw.h"
#include "DHCombatTestSubsystem.h"
#include "DHFightComponent.h"
#include "DHPhysiqueComponent.h"
#include "DHVitalsComponent.h"
#include "DHTitleSubsystem.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"

UDHCombatComponent::UDHCombatComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void UDHCombatComponent::BeginPlay()
{
	Super::BeginPlay();
	Vitals = UDHVitalsComponent::Of(GetOwner());
	if (Vitals)
	{
		Vitals->OnHit.AddDynamic(this, &UDHCombatComponent::Struck);
		Vitals->OnDied.AddDynamic(this, &UDHCombatComponent::Died);
		Vitals->OnRevived.AddDynamic(this, &UDHCombatComponent::Revived);
	}
	SafeSpot = GetOwner()->GetActorLocation();
	if (!IsRunningDedicatedServer())
	{
		HudHandle = AHUD::OnHUDPostRender.AddUObject(this, &UDHCombatComponent::OnHud);
	}
}

void UDHCombatComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	AHUD::OnHUDPostRender.Remove(HudHandle);
	Super::EndPlay(Reason);
}

void UDHCombatComponent::Enter(EDHCombatState NewState, float Seconds)
{
	const EDHCombatState Before = State;
	State = NewState;
	StateTime = 0.f;
	StateLength = Seconds;
	if (Before == EDHCombatState::Down && NewState != EDHCombatState::Dead && Vitals)
	{
		SinceDown = 0.f;
		Vitals->Firm(FirmTime);
	}
	if (Before != NewState)
	{
		OnStateChanged.Broadcast(NewState, Before);
	}
}

void UDHCombatComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	StateTime += DeltaTime;
	SinceDown += DeltaTime;
	PairedFor += bPaired ? DeltaTime : 0.f;
	ACharacter* C = Cast<ACharacter>(GetOwner());
	if (State == EDHCombatState::Dead)
	{
		if (bRespawns)
		{
			APlayerController* P = C ? Cast<APlayerController>(C->GetController()) : nullptr;
			if (!bFaded && StateTime > RespawnDelay - 0.7f && P && P->PlayerCameraManager)
			{
				bFaded = true;
				P->PlayerCameraManager->StartCameraFade(0.f, 1.f, 0.6f, FLinearColor(0.03f, 0.02f, 0.015f), false, true);
			}
			if (StateTime > RespawnDelay)
			{
				Respawn();
			}
		}
		return;
	}
	if (StateLength > 0.f && StateTime >= StateLength)
	{
		Enter(EDHCombatState::Free);
	}
	// remember firm ground to come back to
	if (C && State == EDHCombatState::Free && C->GetCharacterMovement()->IsMovingOnGround())
	{
		SafeFor += DeltaTime;
		if (SafeFor > 0.6f)
		{
			SafeFor = 0.f;
			UPrimitiveComponent* Floor = Cast<UPrimitiveComponent>(C->GetMovementBaseObject());
			SafeOn = Floor && Floor->Mobility == EComponentMobility::Movable ? Floor : nullptr;
			SafeSpot = SafeOn.IsValid() ? SafeOn->GetComponentTransform().InverseTransformPosition(C->GetActorLocation()) : C->GetActorLocation();
		}
	}
	else
	{
		SafeFor = 0.f;
	}
}

float UDHCombatComponent::Exposure() const
{
	if (bPaired)
	{
		return FMath::GetMappedRangeValueClamped(FVector2f(0.9f, 1.8f), FVector2f(0.1f, 0.75f), PairedFor);
	}
	switch (State)
	{
	case EDHCombatState::Dead:
	case EDHCombatState::Down:
		return 0.f;
	case EDHCombatState::Dodge:
		return 0.3f;
	case EDHCombatState::Hit:
		return 0.4f;
	default:
		return FMath::GetMappedRangeValueClamped(FVector2f(0.2f, FMath::Max(FirmTime, 0.3f)), FVector2f(0.15f, 1.f), SinceDown);
	}
}

void UDHCombatComponent::Struck(const FDHHit& Hit, EDHReaction Reaction)
{
	LastHit = Hit;
	LastReaction = Reaction;
	ACharacter* C = Cast<ACharacter>(GetOwner());
	if (!C || State == EDHCombatState::Dead)
	{
		return;
	}
	if (Hit.Reel != EDHReel::None)
	{
		OnReeled.Broadcast(Hit.Reel, Hit);
	}
	if (State == EDHCombatState::Down)
	{
		// on the ground already: the blow hurts and moves nothing
		return;
	}
	const FVector Way = Hit.Direction.GetSafeNormal2D();
	const float Push = Hit.Push * (Hit.bBlocked ? 0.5f : 1.f);
	// someone who fights is carried by the clip of their stagger or their fall, feet and all; only a blast throws them through the air
	const bool bCarried = C->FindComponentByClass<UDHFightComponent>() != nullptr;
	if (Reaction == EDHReaction::Knockdown)
	{
		// and one with a body that can fall is thrown by that body
		const UDHPhysiqueComponent* Falls = C->FindComponentByClass<UDHPhysiqueComponent>();
		if ((!bCarried || Hit.Kind == EDHHitKind::Blast) && !(Falls && Falls->IsReady()))
		{
			C->LaunchCharacter(Way * Push + FVector(0, 0, 240.f), true, true);
		}
		if (Vitals && Vitals->IsAlive())
		{
			Enter(EDHCombatState::Down, DownTime);
		}
		return;
	}
	if (Push > 0.f && !Way.IsNearlyZero() && !bCarried)
	{
		// a shove along the ground, which her own footing then brakes
		C->GetCharacterMovement()->AddImpulse(Way * Push, true);
	}
	if (Reaction == EDHReaction::Stagger)
	{
		Enter(EDHCombatState::Hit, StaggerTime);
	}
}

void UDHCombatComponent::Died(const FDHHit& Hit)
{
	Enter(EDHCombatState::Dead);
	bFaded = false;
	if (ACharacter* C = Cast<ACharacter>(GetOwner()))
	{
		// the living walk past a body, they are not stopped by it
		C->GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
		if (!bRespawns)
		{
			C->SetLifeSpan(BodyTime);
		}
	}
}

void UDHCombatComponent::Revived()
{
	if (ACharacter* C = Cast<ACharacter>(GetOwner()))
	{
		C->GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
		C->SetLifeSpan(0.f);
		APlayerController* P = Cast<APlayerController>(C->GetController());
		if (bFaded && P && P->PlayerCameraManager)
		{
			P->PlayerCameraManager->StartCameraFade(1.f, 0.f, 0.8f, FLinearColor(0.03f, 0.02f, 0.015f), false, false);
		}
	}
	bFaded = false;
	Enter(EDHCombatState::Free);
}

void UDHCombatComponent::Respawn()
{
	ACharacter* C = Cast<ACharacter>(GetOwner());
	if (!C || !Vitals)
	{
		return;
	}
	C->GetCharacterMovement()->StopMovementImmediately();
	C->SetActorLocation(SafeOn.IsValid() ? SafeOn->GetComponentTransform().TransformPosition(SafeSpot) : SafeSpot, false, nullptr, ETeleportType::TeleportPhysics);
	Vitals->Revive();
}

void UDHCombatComponent::OnHud(AHUD* Hud, UCanvas* Canvas)
{
	const APawn* Me = Cast<APawn>(GetOwner());
	if (!bShowHealth || !Hud || !Canvas || !Vitals || !Me || Hud->GetWorld() != GetWorld() || UDHTitleSubsystem::Covers(GetWorld()) || Hud->GetOwningPlayerController() != Me->GetController())
	{
		return;
	}
	if (const UDHCombatTestSubsystem* Bench = GetWorld()->GetSubsystem<UDHCombatTestSubsystem>(); Bench && Bench->IsMenuOpen())
	{
		return;		// the menu lies over this corner
	}
	const float Scale = Canvas->SizeY / 900.f;
	const FVector2D At(48.f * Scale, Canvas->SizeY - 58.f * Scale), Size(250.f * Scale, 11.f * Scale);
	const float Now = Vitals->GetFraction();
	const float Step = FMath::Min(GetWorld()->GetDeltaSeconds(), 0.05f);
	Shown = Now > Shown ? Now : Vitals->SinceHit() > 0.45f ? FMath::Max(Shown - Step * 0.8f, Now) : Shown;
	DHCombatDraw::Bar(Canvas, At, Size, Now);
	if (Shown > Now)
	{
		DHCombatDraw::Box(Canvas, At + FVector2D(Size.X * Now, 0.f), FVector2D(Size.X * (Shown - Now), Size.Y), DHCombatDraw::Hex(TEXT("D98C5F"), 0.9f));
	}
	if (Vitals->IsResting())
	{
		// getting better: a soft light runs along what there is, and its end glows
		const float In = FMath::Clamp(Vitals->SinceHit() - Vitals->RestDelay, 0.f, 1.f), Run = FMath::Frac(GetWorld()->GetTimeSeconds() * 0.7f);
		for (int32 i = 0; i < 9; ++i)
		{
			const float X = Run * 1.3f - 0.15f + (i - 4) * 0.018f, Wide = 0.019f;
			const float From = FMath::Clamp(X, 0.f, Now), To = FMath::Clamp(X + Wide, 0.f, Now);
			if (To > From)
			{
				DHCombatDraw::Box(Canvas, At + FVector2D(Size.X * From, 0.f), FVector2D(Size.X * (To - From), Size.Y), DHCombatDraw::Hex(TEXT("F3D9A0"), 0.55f * In * (1.f - FMath::Abs(i - 4) / 5.f)));
			}
		}
		const float Edge = 3.f * Scale;
		DHCombatDraw::Box(Canvas, At + FVector2D(Size.X * Now - Edge * 0.5f, -Edge * 0.5f), FVector2D(Edge, Size.Y + Edge), DHCombatDraw::Hex(TEXT("F3D9A0"), In * (0.65f + 0.3f * FMath::Sin(GetWorld()->GetTimeSeconds() * 5.f))));
	}
	// a blow shows as a pale flash over the strip
	const float Flash = 1.f - FMath::Clamp(Vitals->SinceHit() / 0.3f, 0.f, 1.f);
	if (Flash > 0.f)
	{
		DHCombatDraw::Box(Canvas, At, Size, FLinearColor(1.f, 0.95f, 0.85f, 0.7f * Flash));
	}
	FCanvasTextItem T(At - FVector2D(0, 24.f * Scale), FText::FromString(FString::Printf(TEXT("%d"), FMath::CeilToInt(Vitals->Health))), GEngine->GetMediumFont(), DHCombatDraw::Paper(0.95f));
	T.Scale = FVector2D(1.1f * Scale);
	T.EnableShadow(DHCombatDraw::Ink(0.8f));
	Canvas->DrawItem(T);
}
