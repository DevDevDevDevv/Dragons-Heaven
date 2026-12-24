#include "DHSleep.h"

#include "Camera/PlayerCameraManager.h"
#include "DHAvocet.h"
#include "DHCombatDraw.h"
#include "DHProgress.h"
#include "DHRestComponent.h"
#include "DHSky.h"
#include "DHState.h"
#include "DHVitalsComponent.h"
#include "DHWatchSubsystem.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "SDHSleep.h"

#define LOCTEXT_NAMESPACE "DHSleep"

namespace DHSleepLocal
{
	/** Seconds: until it is dark, how long it stays dark, until it is light again. */
	constexpr float Darkens = 1.3f, Dark = 3.2f, Lights = 1.6f;
	/** When somebody gets up who has nothing else to do; and how many hours make her whole again. */
	constexpr float Morning = 6.75f, Whole = 7.f;
	static const FLinearColor Night(0.012f, 0.008f, 0.012f);
}

UDHSleepSubsystem* UDHSleepSubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHSleepSubsystem>() : nullptr;
}

void UDHSleepSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	HudHandle = AHUD::OnHUDPostRender.AddUObject(this, &UDHSleepSubsystem::OnHud);
}

void UDHSleepSubsystem::Deinitialize()
{
	AHUD::OnHUDPostRender.Remove(HudHandle);
	Super::Deinitialize();
}

APlayerController* UDHSleepSubsystem::Player() const
{
	return GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
}

// ---------------------------------------------------------------------------------------------- what the sheet asks
FText UDHSleepSubsystem::WhyNot() const
{
	return Stage != EStage::None ? LOCTEXT("Already", "Not now.") : FDHState::WhyNotSleep(this);
}

float UDHSleepSubsystem::HourNow() const
{
	const UDHSkySubsystem* Sky = UDHSkySubsystem::Get(this);
	return Sky ? Sky->GetHour() : 12.f;
}

float UDHSleepSubsystem::UntilMorning() const
{
	const float H = FMath::Fmod(DHSleepLocal::Morning - HourNow() + 24.f, 24.f);
	return H < 0.5f ? H + 24.f : H;
}

float UDHSleepSubsystem::HealthAfter(float InHours) const
{
	const UDHVitalsComponent* V = UDHVitalsComponent::Of(FDHState::OnFoot(this));
	return V ? FMath::Min(V->GetFraction() + InHours / DHSleepLocal::Whole, 1.f) : 1.f;
}

FText UDHSleepSubsystem::Clock(float Hour)
{
	const int32 M = (FMath::RoundToInt(Hour * 60.f) % 1440 + 1440) % 1440;
	return FText::FromString(FString::Printf(TEXT("%d:%02d"), M / 60, M % 60));
}

bool UDHSleepSubsystem::Open(AActor* Bed)
{
	const FText Why = WhyNot();
	if (!Why.IsEmpty())
	{
		UDHSaveSubsystem::Tell(this, Why);
		return true;
	}
	UDHWatchSubsystem* Watch = UDHWatchSubsystem::Get(this);
	if (!Watch)
	{
		return false;
	}
	Watch->OpenSheet(SNew(DHUi::SDHSleep).Owner(this));
	return Watch->IsSheetOpen();
}

// ---------------------------------------------------------------------------------------------- the night
void UDHSleepSubsystem::Fade(float A, float B, float Over) const
{
	if (const APlayerController* PC = Player(); PC && PC->PlayerCameraManager)
	{
		PC->PlayerCameraManager->StartCameraFade(A, B, Over, DHSleepLocal::Night, false, B > 0.f);
	}
}

void UDHSleepSubsystem::Begin(EStage Next)
{
	Stage = Next;
	Since = 0.f;
}

bool UDHSleepSubsystem::Sleep(float InHours)
{
	const FText Why = WhyNot();
	ADHAvocet* A = FDHState::OnFoot(this);
	if (!Why.IsEmpty() || !A)
	{
		UDHSaveSubsystem::Tell(this, Why);
		return false;
	}
	Hours = FMath::Clamp(InHours, 0.25f, 24.f);
	From = HourNow();
	bPassed = false;
	if (A->Rest->LieDown())
	{
		Begin(EStage::LyingDown);
	}
	else
	{
		Begin(EStage::Darkens);
		Fade(0.f, 1.f, DHSleepLocal::Darkens);
	}
	A->Rest->SetAsleep(true);
	if (!A->Rest->IsResting())
	{
		A->DisableInput(Player());
	}
	return true;
}

void UDHSleepSubsystem::Pass()
{
	bPassed = true;
	const UDHSkySubsystem* Sky = UDHSkySubsystem::Get(this);
	UDHSaveSubsystem* Book = UDHSaveSubsystem::Of<UDHSaveSubsystem>(this);
	if (Sky && Book)
	{
		Book->PassTime(Sky->SecondsFor(Hours));
		Book->Touch();
	}
	const ADHAvocet* A = FDHState::OnFoot(this);
	if (UDHVitalsComponent* V = UDHVitalsComponent::Of(A))
	{
		V->Heal(V->MaxHealth * Hours / DHSleepLocal::Whole);
	}
	FDHState::OnSlept().Broadcast(Hours);
}

void UDHSleepSubsystem::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (Stage == EStage::None)
	{
		return;
	}
	using namespace DHSleepLocal;
	Since += DeltaSeconds;
	ADHAvocet* A = FDHState::OnFoot(this);
	const UDHVitalsComponent* V = UDHVitalsComponent::Of(A);
	if (!A || !V || !V->IsAlive() || V->SinceHit() < 0.5f)
	{
		// woken by something worse than the morning
		if (Stage != EStage::LyingDown)
		{
			Fade(Stage == EStage::Wakes ? 0.3f : 1.f, 0.f, 0.3f);
		}
		if (A)
		{
			A->Rest->SetAsleep(false);
			A->EnableInput(Player());
		}
		Begin(EStage::None);
		return;
	}
	switch (Stage)
	{
	case EStage::LyingDown:
		if (A->Rest->IsLying() || Since > 5.f)
		{
			Begin(EStage::Darkens);
			Fade(0.f, 1.f, Darkens);
		}
		break;
	case EStage::Darkens:
		if (Since > Darkens + 0.1f)
		{
			Begin(EStage::Dark);
		}
		break;
	case EStage::Dark:
		if (!bPassed && Since > 0.2f)
		{
			Pass();
		}
		if (Since > Dark)
		{
			Begin(EStage::Wakes);
			Fade(1.f, 0.f, Lights);
			UDHSaveSubsystem::Tell(this, FText::Format(LOCTEXT("Woke", "You slept until {0}."), Clock(HourNow())));
		}
		break;
	case EStage::Wakes:
		if (Since > Lights * 0.8f)
		{
			A->Rest->SetAsleep(false);
			A->EnableInput(Player());
			A->Rest->SitUp();
			Begin(EStage::None);
		}
		break;
	default:
		break;
	}
}

void UDHSleepSubsystem::OnHud(AHUD* Hud, UCanvas* Canvas)
{
	if (!Hud || !Canvas || Hud->GetWorld() != GetWorld() || Stage != EStage::Dark)
	{
		return;
	}
	// the clock runs on in the dark, slowly at both ends
	const float T = FMath::SmoothStep(0.25f, DHSleepLocal::Dark - 0.75f, Since);
	const float A = FMath::Min(FMath::SmoothStep(0.f, 0.35f, Since), 1.f - FMath::SmoothStep(DHSleepLocal::Dark - 0.35f, DHSleepLocal::Dark, Since));
	const float K = Canvas->SizeY / 900.f;
	// in steps of five minutes, as a hand moves that one looks at half asleep
	const float Shown = T >= 1.f ? From + Hours : FMath::FloorToFloat((From + Hours * T) * 12.f) / 12.f;
	DHCombatDraw::Write(Canvas, FVector2D(Canvas->SizeX * 0.5, Canvas->SizeY * 0.5 - 40.f * K), Clock(Shown), DHCombatDraw::Type("Light", 52.f * K), DHCombatDraw::Paper(A), 0.5f);
}

FString UDHSleepSubsystem::Report() const
{
	static const TCHAR* Names[] = {TEXT("awake"), TEXT("lying down"), TEXT("getting dark"), TEXT("asleep"), TEXT("waking")};
	return FString::Printf(TEXT("%s, %.2f s, %.2f hours from %s, now %s"), Names[int32(Stage)], Since, Hours, *Clock(From).ToString(), *Clock(HourNow()).ToString());
}

#undef LOCTEXT_NAMESPACE
