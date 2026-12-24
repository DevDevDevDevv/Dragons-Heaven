#include "DHSleep.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/WorldPartitionStreamingSourceComponent.h"
#include "DHAirship.h"
#include "DHAvocet.h"
#include "DHCatalogue.h"
#include "DHCombatDraw.h"
#include "DHKeys.h"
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
#include "Kismet/GameplayStatics.h"
#include "Misc/App.h"
#include "SDHSleep.h"
#include "WorldPartition/WorldPartitionSubsystem.h"

#define LOCTEXT_NAMESPACE "DHSleep"

namespace DHSleepLocal
{
	/** Seconds: until it is dark, how long it stays dark, until it is light again. */
	constexpr float Darkens = 1.3f, Dark = 3.2f, Lights = 1.6f;
	/** Seconds: how long the city takes to appear and to go again, and at least and at most in the dark before and after it, until all is loaded. */
	constexpr float Opens = 0.7f, Closes = 0.9f, Least = 0.9f, Most = 6.f;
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
	LeaveCity();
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
bool UDHSleepSubsystem::IsShowing(const UWorld* World)
{
	const UDHSleepSubsystem* S = World ? World->GetSubsystem<UDHSleepSubsystem>() : nullptr;
	return S && (S->Stage == EStage::Goes || S->Stage == EStage::City || S->Stage == EStage::Comes);
}

void UDHSleepSubsystem::Cover(float Share) const
{
	if (const APlayerController* PC = Player(); PC && PC->PlayerCameraManager)
	{
		if (Share > 0.f)
		{
			PC->PlayerCameraManager->SetManualCameraFade(FMath::Min(Share, 1.f), DHSleepLocal::Night, false);
		}
		else
		{
			PC->PlayerCameraManager->StopCameraFade();
		}
	}
}

bool UDHSleepSubsystem::LandIsThere() const
{
	UWorldPartitionSubsystem* S = GetWorld()->GetSubsystem<UWorldPartitionSubsystem>();
	return !S || S->IsAllStreamingCompleted();
}

bool UDHSleepSubsystem::GoToCity()
{
	ADHAvocet* A = FDHState::OnFoot(this);
	APlayerController* PC = Player();
	Plan = FDHNightBook();
	// aboard the airship the ground is another one, and it moves
	if (!A || !PC || ADHAirship::Under(A) || !GetWorld()->GetMapName().EndsWith(TEXT("DH_OpenWorld")) || !FDHCatalogue::Read(TEXT("sleep.json"), FDHNightBook::StaticStruct(), &Plan))
	{
		return false;
	}
	const float Wakes = FMath::Fmod(From + Hours, 24.f);
	const FDHNightView* V = Plan.Views.FindByPredicate([Wakes](const FDHNightView& O) { return UDHSkySubsystem::Within(Wakes, O.WakesFrom, O.WakesUntil); });
	if (!V)
	{
		return false;
	}
	Seen = *V;
	Lasts = FMath::Clamp(Plan.Least + Plan.PerHour * Hours, 2.f, FMath::Max(Plan.Most, 2.f));
	Until = Lasts;
	FActorSpawnParameters P;
	P.ObjectFlags |= RF_Transient;
	Camera = GetWorld()->SpawnActor<ACameraActor>(P);
	if (!Camera)
	{
		return false;
	}
	Camera->GetCameraComponent()->SetMobility(EComponentMobility::Movable);
	Camera->GetCameraComponent()->SetConstraintAspectRatio(false);
	Camera->GetCameraComponent()->SetFieldOfView(Seen.Lens);
	Ground = NewObject<UWorldPartitionStreamingSourceComponent>(A);
	Ground->RegisterComponent();
	ShowCity(0.f);
	PC->SetViewTarget(Camera);
	return true;
}

void UDHSleepSubsystem::ShowCity(float Delta)
{
	// it sets off and arrives gently, and is quick in between
	const float T = Stage == EStage::City ? FMath::Clamp(Since / Lasts, 0.f, 1.f) : Stage == EStage::Comes ? 1.f : 0.f;
	const float K = FMath::Lerp(T, FMath::SmoothStep(0.f, 1.f, T), 0.75f);
	if (Camera)
	{
		const FRotator Look(Seen.Pitch, Seen.Yaw + Seen.Turn * (K - 0.5f), 0.f);
		const FVector Side = FRotationMatrix(FRotator(0.f, Seen.Yaw, 0.f)).GetUnitAxis(EAxis::Y);
		Camera->SetActorLocationAndRotation((Seen.At + Side * (Seen.Slide * (K - 0.5f)) + FVector(0, 0, Seen.Climb * (K - 0.5f))) * 100., Look);
	}
	if (UDHSkySubsystem* Sky = UDHSkySubsystem::Get(this))
	{
		Sky->ShowHour(From + Hours * K, Plan.Clouds * Delta);
	}
}

void UDHSleepSubsystem::LeaveCity()
{
	if (Ground)
	{
		Ground->DestroyComponent();
		Ground = nullptr;
	}
	if (!Camera)
	{
		return;
	}
	UGameplayStatics::SetGlobalTimeDilation(this, 1.f);
	if (UDHSkySubsystem* Sky = UDHSkySubsystem::Get(this))
	{
		Sky->ShowHour(-1.f);
	}
	if (APlayerController* PC = Player(); PC && PC->GetPawn() && PC->GetViewTarget() == Camera)
	{
		PC->SetViewTarget(PC->GetPawn());
	}
	Camera->Destroy();
	Camera = nullptr;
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
	// by the clock on the wall: the world may be hurrying
	const float Delta = FMath::Min(float(FApp::GetDeltaTime()), 0.1f);
	Since += Delta;
	ADHAvocet* A = FDHState::OnFoot(this);
	const UDHVitalsComponent* V = UDHVitalsComponent::Of(A);
	if (!A || !V || !V->IsAlive() || V->SinceHit() < 0.5f)
	{
		// woken by something worse than the morning
		LeaveCity();
		Cover(0.f);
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
		}
		break;
	case EStage::Darkens:
		Cover(Since / Darkens);
		if (Since > Darkens + 0.1f)
		{
			// what goes by goes by here, at once; then the eye may leave her
			Pass();
			Begin(GoToCity() ? EStage::Goes : EStage::Dark);
		}
		break;
	case EStage::Goes:
		ShowCity(0.f);
		if ((Since > Least && LandIsThere()) || Since > Most)
		{
			Begin(EStage::City);
			UGameplayStatics::SetGlobalTimeDilation(this, FMath::Clamp(Plan.Fast, 1.f, 16.f));
		}
		break;
	case EStage::City:
	{
		const APlayerController* PC = Player();
		if (Since > 1.f && Since < Until - Closes && PC && (FDHKeys::Hit(PC, EDHAct::Use) || PC->WasInputKeyJustPressed(EKeys::SpaceBar) || PC->WasInputKeyJustPressed(EKeys::LeftMouseButton)))
		{
			// whoever has seen enough of it
			Until = Since + Closes;
		}
		ShowCity(Delta);
		Cover(FMath::Max(1.f - Since / Opens, 1.f - (Until - Since) / Closes));
		if (Since >= Until)
		{
			Begin(EStage::Comes);
			Cover(1.f);
			LeaveCity();
		}
		break;
	}
	case EStage::Comes:
		if ((Since > Least && LandIsThere()) || Since > Most)
		{
			Begin(EStage::Wakes);
			UDHSaveSubsystem::Tell(this, FText::Format(LOCTEXT("Woke", "You slept until {0}."), Clock(HourNow())));
		}
		break;
	case EStage::Dark:
		if (Since > Dark)
		{
			Begin(EStage::Wakes);
			UDHSaveSubsystem::Tell(this, FText::Format(LOCTEXT("Woke", "You slept until {0}."), Clock(HourNow())));
		}
		break;
	case EStage::Wakes:
		Cover(1.f - Since / Lights);
		if (Since > Lights)
		{
			Cover(0.f);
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
	if (!Hud || !Canvas || Hud->GetWorld() != GetWorld() || (Stage != EStage::Dark && Stage != EStage::City))
	{
		return;
	}
	if (Stage == EStage::City)
	{
		// small and low, so that the city has the picture to itself
		const float Shows = FMath::Min(FMath::SmoothStep(0.f, DHSleepLocal::Opens, Since), FMath::SmoothStep(0.f, DHSleepLocal::Closes, Until - Since));
		const float High = Canvas->SizeY / 900.f;
		DHCombatDraw::Write(Canvas, FVector2D(Canvas->SizeX * 0.5, Canvas->SizeY - 92.f * High), Clock(FMath::FloorToFloat(HourNow() * 12.f + 0.01f) / 12.f), DHCombatDraw::Type("Regular", 34.f * High), DHCombatDraw::Paper(Shows), 0.5f, 0.85f);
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
	static const TCHAR* Names[] = {TEXT("awake"), TEXT("lying down"), TEXT("getting dark"), TEXT("asleep"), TEXT("on the way to the city"), TEXT("above the city"), TEXT("on the way back"), TEXT("waking")};
	return FString::Printf(TEXT("%s, %.2f s, %.2f hours from %s, now %s"), Names[int32(Stage)], Since, Hours, *Clock(From).ToString(), *Clock(HourNow()).ToString());
}

#undef LOCTEXT_NAMESPACE
