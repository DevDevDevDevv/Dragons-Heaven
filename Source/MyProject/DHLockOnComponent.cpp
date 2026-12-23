#include "DHLockOnComponent.h"

#include "Components/CapsuleComponent.h"
#include "DHCombatDraw.h"
#include "DHVitalsComponent.h"
#include "DHTitleSubsystem.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"

UDHLockOnComponent::UDHLockOnComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}

void UDHLockOnComponent::BeginPlay()
{
	Super::BeginPlay();
	if (!IsRunningDedicatedServer())
	{
		HudHandle = AHUD::OnHUDPostRender.AddUObject(this, &UDHLockOnComponent::OnHud);
	}
}

void UDHLockOnComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	AHUD::OnHUDPostRender.Remove(HudHandle);
	Super::EndPlay(Reason);
}

FVector UDHLockOnComponent::FocusOf(const AActor* Actor)
{
	if (!Actor)
	{
		return FVector::ZeroVector;
	}
	const ACharacter* C = Cast<ACharacter>(Actor);
	const float Half = C ? C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : Actor->GetSimpleCollisionHalfHeight();
	return Actor->GetActorLocation() + FVector(0, 0, Half * 0.35f);
}

FVector UDHLockOnComponent::ViewFrom() const
{
	return GetOwner()->GetActorLocation() + FVector(0, 0, 60.f);
}

bool UDHLockOnComponent::Usable(const AActor* Actor, float MaxDistance) const
{
	if (!Actor || Actor == GetOwner() || Actor->IsHidden())
	{
		return false;
	}
	const UDHVitalsComponent* Theirs = UDHVitalsComponent::Of(Actor);
	const UDHVitalsComponent* Mine = UDHVitalsComponent::Of(GetOwner());
	return Theirs && Theirs->IsAlive() && Theirs->Team != (Mine ? Mine->Team : 0)
		&& FVector::DistSquared(Actor->GetActorLocation(), GetOwner()->GetActorLocation()) <= FMath::Square(MaxDistance);
}

bool UDHLockOnComponent::Sees(const AActor* Actor) const
{
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHLockSight), false, GetOwner());
	Q.AddIgnoredActor(Actor);
	FHitResult H;
	return !GetWorld()->LineTraceSingleByChannel(H, ViewFrom(), FocusOf(Actor), ECC_Visibility, Q);
}

void UDHLockOnComponent::Gather(TArray<FCandidate>& Out, float MaxDistance) const
{
	const APawn* Me = Cast<APawn>(GetOwner());
	if (!Me)
	{
		return;
	}
	const float ViewYaw = static_cast<float>(Me->GetControlRotation().Yaw);
	const FVector From = Me->GetActorLocation();
	for (TActorIterator<APawn> It(GetWorld()); It; ++It)
	{
		if (Usable(*It, MaxDistance) && Sees(*It))
		{
			const FVector To = It->GetActorLocation() - From;
			Out.Add({*It, static_cast<float>(FMath::FindDeltaAngleDegrees(ViewYaw, static_cast<float>(To.Rotation().Yaw))), static_cast<float>(To.Size())});
		}
	}
}

void UDHLockOnComponent::Set(AActor* NewTarget)
{
	if (Target.Get() == NewTarget)
	{
		return;
	}
	Target = NewTarget;
	LockedFor = HiddenFor = SightCheck = 0.f;
	Flick = Tilt = 0.f;
	Recenter = 0.f;
	OnTargetChanged.Broadcast(NewTarget);
}

void UDHLockOnComponent::Clear()
{
	Set(nullptr);
}

void UDHLockOnComponent::Toggle()
{
	if (Target.IsValid())
	{
		Clear();
		return;
	}
	TArray<FCandidate> All;
	Gather(All, Range);
	// whoever is nearest the middle of the view, with nearer enemies favoured: 6 m counts like 10 degrees
	const FCandidate* Best = nullptr;
	float BestScore = 0.f;
	for (const FCandidate& C : All)
	{
		// someone behind the camera only counts when close enough to be a threat
		if (FMath::Abs(C.Side) > 75.f && C.Distance > Range * 0.4f)
		{
			continue;
		}
		const float Score = FMath::Abs(C.Side) + C.Distance / 60.f;
		if (!Best || Score < BestScore)
		{
			Best = &C;
			BestScore = Score;
		}
	}
	if (Best)
	{
		Set(Best->Actor);
	}
	else
	{
		// nobody there: bring the camera round behind her instead
		Recenter = 0.45f;
		RecenterYaw = GetOwner()->GetActorRotation().Yaw;
	}
}

bool UDHLockOnComponent::Switch(int32 Direction)
{
	const AActor* Now = Target.Get();
	if (!Now || Direction == 0)
	{
		return false;
	}
	TArray<FCandidate> All;
	Gather(All, BreakRange);
	const FVector From = GetOwner()->GetActorLocation();
	const float NowYaw = (Now->GetActorLocation() - From).Rotation().Yaw;
	AActor* Best = nullptr;
	float BestTurn = 360.f;
	for (const FCandidate& C : All)
	{
		if (C.Actor == Now)
		{
			continue;
		}
		const float Turn = FMath::FindDeltaAngleDegrees(NowYaw, (C.Actor->GetActorLocation() - From).Rotation().Yaw) * (Direction > 0 ? 1.f : -1.f);
		if (Turn > 0.5f && Turn < BestTurn)
		{
			Best = C.Actor;
			BestTurn = Turn;
		}
	}
	if (!Best)
	{
		return false;
	}
	Set(Best);
	return true;
}

float UDHLockOnComponent::WantedArm(float FreeLength) const
{
	const AActor* T = Target.Get();
	if (!T)
	{
		return FreeLength;
	}
	const float D = FVector::Dist(T->GetActorLocation(), GetOwner()->GetActorLocation());
	return FMath::Lerp(ArmNear, ArmFar, FMath::Clamp(D / FMath::Max(Range, 1.f), 0.f, 1.f));
}

bool UDHLockOnComponent::Steer(APlayerController* Player, const FVector2D& Look, float DeltaTime)
{
	if (!Player)
	{
		return false;
	}
	AActor* T = Target.Get();
	if (!T)
	{
		if (Recenter <= 0.f)
		{
			return false;
		}
		// the player's own hand on the view ends the swing at once
		Recenter = FMath::Abs(Look.X) > 1.5f ? 0.f : Recenter - DeltaTime;
		const FRotator R = FMath::RInterpTo(Player->GetControlRotation(), FRotator(-10.f, RecenterYaw, 0.f), DeltaTime, 11.f);
		Player->SetControlRotation(FRotator(R.Pitch, R.Yaw, 0.f));
		return Recenter > 0.f;
	}
	if (!Usable(T, BreakRange))
	{
		Clear();
		return false;
	}
	LockedFor += DeltaTime;
	if ((SightCheck -= DeltaTime) <= 0.f)
	{
		SightCheck = 0.15f;
		HiddenFor = Sees(T) ? 0.f : HiddenFor + 0.15f;
		if (HiddenFor > LostSightTime)
		{
			Clear();
			return false;
		}
	}

	// a quick sideways sweep of the mouse or push of the stick moves to the next enemy on that side
	FlickRest -= DeltaTime;
	Flick = Flick * FMath::Exp(-6.f * DeltaTime) + Look.X;
	if (FlickRest <= 0.f && FMath::Abs(Flick) > FlickThreshold)
	{
		Switch(Flick > 0.f ? 1 : -1);
		Flick = 0.f;
		FlickRest = 0.35f;
		T = Target.Get();
	}
	// up and down stays the player's, within limits
	Tilt = FMath::Clamp(Tilt + Look.Y * 0.35f, -14.f, 16.f);

	const FVector To = FocusOf(T) - ViewFrom();
	FRotator Want = To.Rotation();
	Want.Pitch = Want.Pitch - LookDown;
	if (Level > 0.f)
	{
		// at arm's length the line to an enemy points at the ground: the view stays as level as if they stood a few steps off
		const float Flat = FMath::RadiansToDegrees(FMath::Atan2(static_cast<float>(To.Z), FMath::Max(static_cast<float>(To.Size2D()), 420.f))) - 9.f;
		Want.Pitch = FMath::Lerp(static_cast<float>(Want.Pitch), Flat, Level);
	}
	Want.Pitch = FMath::Clamp(Want.Pitch + Tilt, -50.f, 35.f);
	Want.Yaw += Swing;
	// right on top of the enemy the bearing swings wildly, so the camera follows it more gently
	const float Ease = FMath::Clamp(static_cast<float>(To.Size2D()) / 140.f, 0.15f, 1.f);
	const FRotator R = FMath::RInterpTo(Player->GetControlRotation(), Want, DeltaTime, TurnSpeed * Ease);
	Player->SetControlRotation(FRotator(R.Pitch, R.Yaw, 0.f));
	return true;
}

void UDHLockOnComponent::OnHud(AHUD* Hud, UCanvas* Canvas)
{
	const AActor* T = Target.Get();
	const APawn* Me = Cast<APawn>(GetOwner());
	if (!T || !Me || !Hud || !Canvas || Hud->GetWorld() != GetWorld() || UDHTitleSubsystem::Covers(GetWorld()) || Hud->GetOwningPlayerController() != Me->GetController())
	{
		return;
	}
	const FVector S = Canvas->Project(FocusOf(T));
	if (S.Z <= 0.f)
	{
		return;
	}
	const float Scale = Canvas->SizeY / 900.f;
	const FVector2D Mid(S.X, S.Y);
	const float Distance = FVector::Dist(T->GetActorLocation(), Me->GetActorLocation());
	// four inked darts closing on the enemy, turning slowly; they fly in from outside when the lock is made
	const float In = FMath::InterpEaseOut(1.f, 0.f, FMath::Clamp(LockedFor / 0.22f, 0.f, 1.f), 2.5f);
	const float Radius = FMath::Clamp(5200.f / FMath::Max(Distance, 150.f), 15.f, 44.f) * Scale * (1.f + 1.6f * In);
	const float Alpha = 1.f - 0.6f * In;
	const float Turn = LockedFor * 0.7f;
	for (int32 Pass = 0; Pass < 2; ++Pass)
	{
		const FLinearColor Colour = Pass == 0 ? DHCombatDraw::Ink(0.85f * Alpha) : DHCombatDraw::Red(Alpha);
		const float Thick = (Pass == 0 ? 5.5f : 2.6f) * Scale;
		for (int32 k = 0; k < 4; ++k)
		{
			const float A = Turn + UE_HALF_PI * k + UE_PI * 0.25f;
			const FVector2D Out(FMath::Cos(A), FMath::Sin(A));
			const FVector2D Tip = Mid + Out * Radius * 0.62f;
			for (int32 Leg = -1; Leg <= 1; Leg += 2)
			{
				const float B = A + Leg * 0.55f;
				DHCombatDraw::Line(Canvas, Tip, Tip + FVector2D(FMath::Cos(B), FMath::Sin(B)) * Radius * 0.55f, Colour, Thick);
			}
		}
	}
	if (const UDHVitalsComponent* V = UDHVitalsComponent::Of(T))
	{
		const FVector2D Size(66.f * Scale, 5.f * Scale);
		DHCombatDraw::Bar(Canvas, Mid + FVector2D(-Size.X * 0.5f, Radius * 1.25f + 8.f * Scale), Size, V->GetFraction(), Alpha);
	}
}
