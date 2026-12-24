#include "DHState.h"

#include "DHAvocet.h"
#include "DHCombatTestSubsystem.h"
#include "DHCrowdSubsystem.h"
#include "DHFactions.h"
#include "DHGraphicsSubsystem.h"
#include "DHLockOnComponent.h"
#include "DHMapSubsystem.h"
#include "DHMechSubsystem.h"
#include "DHMissions.h"
#include "DHTitleSubsystem.h"
#include "DHVitalsComponent.h"
#include "DHWatchSubsystem.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"

#define LOCTEXT_NAMESPACE "DHState"

FDHState::FHours& FDHState::OnSlept()
{
	static FHours D;
	return D;
}

FDHState::FHome& FDHState::OnHome()
{
	static FHome D;
	return D;
}

ADHAvocet* FDHState::OnFoot(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	const APlayerController* PC = W ? W->GetFirstPlayerController() : nullptr;
	return PC ? Cast<ADHAvocet>(PC->GetPawn()) : nullptr;
}

bool FDHState::InFight(const UObject* Context, float Metres)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	const APlayerController* PC = W ? W->GetFirstPlayerController() : nullptr;
	const APawn* Me = PC ? PC->GetPawn() : nullptr;
	if (!Me)
	{
		return false;
	}
	if (const UDHVitalsComponent* V = UDHVitalsComponent::Of(Me); V && (!V->IsAlive() || V->SinceHit() < 8.f))
	{
		return true;
	}
	if (const ADHAvocet* A = Cast<ADHAvocet>(Me); A && A->LockOn && A->LockOn->GetTarget())
	{
		return true;
	}
	if (const UDHForceSubsystem* Foes = UDHForceSubsystem::Get(Context))
	{
		for (const FDHForce& F : Foes->All())
		{
			if (F.IsAlert() && FVector::DistSquared2D(Foes->Middle(F.Id), Me->GetActorLocation()) < FMath::Square(Metres * 100.))
			{
				return true;
			}
		}
	}
	return false;
}

bool FDHState::OnMission(const UObject* Context)
{
	const UDHMissionSubsystem* M = UDHMissionSubsystem::Get(Context);
	return M && M->Active();
}

bool FDHState::HasKeysElsewhere(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	if (!W)
	{
		return true;
	}
	const UDHGraphicsSubsystem* Settings = W->GetGameInstance() ? W->GetGameInstance()->GetSubsystem<UDHGraphicsSubsystem>() : nullptr;
	const UDHCombatTestSubsystem* Bench = W->GetSubsystem<UDHCombatTestSubsystem>();
	const UDHMechSubsystem* Mechs = W->GetSubsystem<UDHMechSubsystem>();
	const UDHCrowdSubsystem* Crowd = W->GetSubsystem<UDHCrowdSubsystem>();
	return UDHTitleSubsystem::Covers(W) || UDHTitleSubsystem::IsUp(W) || UDHWatchSubsystem::IsOpen(W) || UDHMapSubsystem::IsOpen(W) || (Settings && Settings->IsMenuOpen()) || (Bench && Bench->IsMenuOpen())
		|| (Mechs && Mechs->IsExitMenuOpen()) || (Crowd && Crowd->IsTalking());
}

FText FDHState::WhyNotSleep(const UObject* Context)
{
	const ADHAvocet* A = OnFoot(Context);
	if (!A || A->GetDragon())
	{
		return LOCTEXT("NotNow", "Not now.");
	}
	if (InFight(Context))
	{
		return LOCTEXT("Fight", "Somebody is after you. Nobody sleeps like that.");
	}
	if (OnMission(Context))
	{
		return LOCTEXT("Work", "You have taken on a paper from the guild. Finish it first, or hand it back.");
	}
	return FText::GetEmpty();
}

#undef LOCTEXT_NAMESPACE
