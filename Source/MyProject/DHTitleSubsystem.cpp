#include "DHTitleSubsystem.h"

#include "DHShipScene.h"
#include "DHSleep.h"

#include "DHProgress.h"
#include "DHWatchSubsystem.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "DHBlast.h"
#include "DHCrowdSubsystem.h"
#include "DHGraphicsSubsystem.h"
#include "DHMapSubsystem.h"
#include "SDHTitleMenu.h"
#include "Engine/GameInstance.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "WorldPartition/WorldPartitionSubsystem.h"

DEFINE_LOG_CATEGORY_STATIC(LogDHTitle, Log, All);

static TAutoConsoleVariable<int32> CVarDHTitle(TEXT("dh.Title"), 1, TEXT("0 begins play without the main menu, for tests."));

UDHTitleSubsystem::UDHTitleSubsystem()
{
	Level = TEXT("DH_OpenWorld");
	Eye = FVector(60000.f, -15000.f, 110.f);
	EyeYaw = 41.f;
	EyePitch = 11.f;
	Lens = 78.f;
	Machine = FVector(-31.f, 2500.f, 228.f);
	Pilot = FVector(-18.5f, 1350.f, 24.f);
	MachineClass = TSoftClassPtr<APawn>(FSoftObjectPath(TEXT("/Game/DragonsHeaven/Mecha/Castellan/BP_DH_Castellan.BP_DH_Castellan_C")));
	PilotClass = TSoftClassPtr<APawn>(FSoftObjectPath(TEXT("/Game/DragonsHeaven/Characters/Avocet/BP_DH_Avocet.BP_DH_Avocet_C")));
}

TStatId UDHTitleSubsystem::GetStatId() const { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHTitleSubsystem, STATGROUP_Tickables); }

bool UDHTitleSubsystem::IsUp(const UWorld* World)
{
	const UDHTitleSubsystem* T = World ? World->GetSubsystem<UDHTitleSubsystem>() : nullptr;
	return T && T->IsUp();
}

bool UDHTitleSubsystem::Covers(const UWorld* World)
{
	const UGameInstance* Game = World ? World->GetGameInstance() : nullptr;
	const UDHGraphicsSubsystem* Settings = Game ? Game->GetSubsystem<UDHGraphicsSubsystem>() : nullptr;
	const UDHCrowdSubsystem* Crowd = World ? World->GetSubsystem<UDHCrowdSubsystem>() : nullptr;
	return IsUp(World) || (Settings && Settings->IsMenuOpen()) || (Crowd && Crowd->IsTalking()) || UDHMapSubsystem::IsOpen(World) || UDHWatchSubsystem::IsOpen(World) || UDHShipScene::IsPlaying(World) || UDHSleepSubsystem::IsShowing(World);
}

APlayerController* UDHTitleSubsystem::Player() const
{
	return GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
}

// ---------------------------------------------------------------------------------------------- life cycle
void UDHTitleSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	const FString Here = UWorld::RemovePIEPrefix(InWorld.GetMapName());
	if ((InWorld.WorldType != EWorldType::Game && InWorld.WorldType != EWorldType::PIE) || InWorld.GetNetMode() != NM_Standalone || IsRunningDedicatedServer()
		|| !FSlateApplication::IsInitialized() || CVarDHTitle.GetValueOnGameThread() == 0 || FPackageName::GetShortName(Here) != Level || !InWorld.GetGameViewport())
	{
		return;
	}
	const auto Load = [this](const TCHAR* Name, FSlateBrush& B, const FVector2f& Size)
	{
		UTexture2D* T = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/DragonsHeaven/Textures/%s.%s"), Name, Name));
		if (!T)
		{
			UE_LOG(LogDHTitle, Warning, TEXT("The menu's picture %s is missing"), Name);
			B.DrawAs = ESlateBrushDrawType::NoDrawType;
			return;
		}
		Pictures.Add(T);
		B.SetResourceObject(T);
		B.ImageSize = Size;
		B.DrawAs = ESlateBrushDrawType::Image;
	};
	Load(TEXT("T_DH_TitleName"), NameBrush, FVector2f(1024.f, 576.f));
	Load(TEXT("T_DH_TitlePaper"), PaperBrush, FVector2f(1280.f, 1080.f));
	Load(TEXT("T_DH_TitleSwash"), SwashBrush, FVector2f(420.f, 66.f));
	SAssignNew(Menu, SDHTitleMenu).Owner(this);
	InWorld.GetGameViewport()->AddViewportWidgetContent(Menu.ToSharedRef(), 45);
	Enter(EDHTitleState::Arriving);
}

void UDHTitleSubsystem::Deinitialize()
{
	if (Menu.IsValid())
	{
		if (UGameViewportClient* V = GetWorld() ? GetWorld()->GetGameViewport() : nullptr)
		{
			V->RemoveViewportWidgetContent(Menu.ToSharedRef());
		}
		Menu.Reset();
	}
	State = EDHTitleState::Off;
	Super::Deinitialize();
}

void UDHTitleSubsystem::Enter(EDHTitleState To)
{
	State = To;
	Age = 0.f;
}

// ---------------------------------------------------------------------------------------------- the stage
void UDHTitleSubsystem::Arrange()
{
	UWorld* W = GetWorld();
	APlayerController* PC = Player();
	if (!W || !PC || State == EDHTitleState::Off)
	{
		return;
	}
	if (!Camera)
	{
		FActorSpawnParameters P;
		P.ObjectFlags |= RF_Transient;
		Camera = W->SpawnActor<ACameraActor>(P);
		Camera->GetCameraComponent()->SetMobility(EComponentMobility::Movable);
		Camera->GetCameraComponent()->SetConstraintAspectRatio(false);
	}
	FVector G = FVector(Eye.X, Eye.Y, 0.f), N;
	FDHStock::Ground(W, FVector(Eye.X, Eye.Y, 0.f), G, N, 60000.f, 60000.f);
	EyeAt = G + FVector(0, 0, Eye.Z);
	Camera->SetActorLocationAndRotation(EyeAt, FRotator(EyePitch, EyeYaw, 0.f));
	Camera->GetCameraComponent()->SetFieldOfView(Lens);
	PC->SetViewTarget(Camera);
}

void UDHTitleSubsystem::ClearStage()
{
	for (APawn* P : Figures)
	{
		if (P)
		{
			P->Destroy();
		}
	}
	Figures.Reset();
	if (Camera)
	{
		Camera->Destroy();
		Camera = nullptr;
	}
}

/** Set down once the ground under them has loaded; without a controller she stands and he waits with his chest open. */
static APawn* DHSetDown(UWorld* W, const TSoftClassPtr<APawn>& Kind, const FVector& Eye, float Yaw, const FVector& Way)
{
	UClass* C = Kind.LoadSynchronous();
	if (!C)
	{
		return nullptr;
	}
	const FVector At = Eye + FRotator(0, Yaw + Way.X, 0).Vector() * Way.Y;
	FVector G = At, N;
	if (!FDHStock::Ground(W, At, G, N, 5000.f, 20000.f))
	{
		return nullptr;
	}
	const FVector Stand = G + FVector(0, 0, C->GetDefaultObject<APawn>()->GetSimpleCollisionHalfHeight() + 4.f);
	FActorSpawnParameters P;
	P.ObjectFlags |= RF_Transient;
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	APawn* Made = W->SpawnActor<APawn>(C, Stand, FRotator(0, Way.Z, 0), P);
	if (ACharacter* Body = Cast<ACharacter>(Made))
	{
		Body->GetCharacterMovement()->bRunPhysicsWithNoController = true;		// or she would hang in the air she was set down in
	}
	return Made;
}

bool UDHTitleSubsystem::LandIsThere() const
{
	UWorldPartitionSubsystem* S = GetWorld()->GetSubsystem<UWorldPartitionSubsystem>();
	return !S || S->IsAllStreamingCompleted();
}

/** The player's own machine waits where it stands: its ground unloads while the eye is at the city. */
void UDHTitleSubsystem::Hold(bool bHold)
{
	APlayerController* PC = Player();
	APawn* P = bHold ? (PC ? static_cast<APawn*>(PC->GetPawn()) : nullptr) : Held.Get();
	if (!P || (bHold && Held.Get() == P))
	{
		return;
	}
	Held = bHold ? P : nullptr;
	P->SetActorTickEnabled(!bHold);
	if (bHold)
	{
		TArray<AActor*> Own;
		P->GetAttachedActors(Own, true, true);
		Own.Add(P);
		for (AActor* A : Own)
		{
			if (!A->IsHidden())
			{
				A->SetActorHiddenInGame(true);
				Unseen.Add(A);
			}
		}
	}
	else
	{
		ShowOwn();
	}
	if (const ACharacter* C = Cast<ACharacter>(P))
	{
		if (bHold)
		{
			C->GetCharacterMovement()->DisableMovement();
		}
		else
		{
			C->GetCharacterMovement()->SetDefaultMovementMode();
		}
	}
}

void UDHTitleSubsystem::ShowOwn()
{
	for (const TWeakObjectPtr<AActor>& A : Unseen)
	{
		if (A.IsValid())
		{
			A->SetActorHiddenInGame(false);
		}
	}
	Unseen.Reset();
}

/** No storm rolls over the menu. The weather is a Blueprint, so its values are reached by name. */
void UDHTitleSubsystem::Calm(bool bCalm)
{
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (!It->GetClass()->GetName().Contains(TEXT("WorldWeather")))
		{
			continue;
		}
		if (const FBoolProperty* B = FindFProperty<FBoolProperty>(It->GetClass(), TEXT("AutoCycle")))
		{
			if (bCalm && !bCalmed)
			{
				bWasCycling = B->GetPropertyValue_InContainer(*It);
			}
			B->SetPropertyValue_InContainer(*It, bCalm ? false : bWasCycling);
		}
		for (const TCHAR* Name : {TEXT("Storm"), TEXT("TargetStorm")})
		{
			if (const FNumericProperty* F = bCalm ? FindFProperty<FNumericProperty>(It->GetClass(), Name) : nullptr)
			{
				F->SetFloatingPointPropertyValue(F->ContainerPtrToValuePtr<void>(*It), 0.0);
			}
		}
		bCalmed = bCalm;
	}
}

// ---------------------------------------------------------------------------------------------- the course of it
void UDHTitleSubsystem::Tick(float)
{
	if (State == EDHTitleState::Off)
	{
		return;
	}
	APlayerController* PC = Player();
	if (!PC || !PC->GetPawn())
	{
		return;
	}
	const float Delta = FMath::Min(float(FApp::GetDeltaTime()), 0.1f);
	Age += Delta;
	Clock += Delta;
	if (IsUp())
	{
		Hold(true);
		if (PC->MyHUD && PC->MyHUD->bShowHUD)
		{
			PC->MyHUD->bShowHUD = false;
		}
	}
	const bool bAtCity = State == EDHTitleState::Arriving || State == EDHTitleState::Open || State == EDHTitleState::Leaving;
	if (bAtCity && (!Camera || PC->GetViewTarget() != Camera))
	{
		Arrange();
		Calm(true);
		TakeKeys();
	}
	switch (State)
	{
	case EDHTitleState::Arriving:
		if ((Age > 1.f && LandIsThere()) || Age > 25.f)
		{
			Arrange();		// the ground may only now be there
			if (Figures.IsEmpty())
			{
				Figures.Add(DHSetDown(GetWorld(), MachineClass, EyeAt, EyeYaw, Machine));
				Figures.Add(DHSetDown(GetWorld(), PilotClass, EyeAt, EyeYaw, Pilot));
				Age = FMath::Min(Age, 1.f);
				Clock = 0.f;
			}
			else if (Clock > 1.6f)		// they have settled on their feet and his chest has opened
			{
				Enter(EDHTitleState::Open);
				Sound(TEXT("SW_DH_PaperOpen"), 0.6f);
			}
		}
		break;
	case EDHTitleState::Open:
	case EDHTitleState::Leaving:
		// the eye breathes: a hand's width of drift, too slow to notice
		if (Camera)
		{
			const FVector Side = FRotator(0, EyeYaw, 0).RotateVector(FVector(0, 1, 0));
			Camera->SetActorLocationAndRotation(EyeAt + Side * 45.f * FMath::Sin(Clock * 0.11f) + FVector(0, 0, 9.f * FMath::Sin(Clock * 0.17f)),
				FRotator(EyePitch + 0.25f * FMath::Sin(Clock * 0.13f), EyeYaw + 0.35f * FMath::Sin(Clock * 0.09f), 0.f));
		}
		if (State == EDHTitleState::Leaving && Age > 1.15f)
		{
			ClearStage();
			ShowOwn();		// under the paper, so that light and shadow have settled when it lifts
			PC->SetViewTarget(PC->GetPawn());
			Enter(EDHTitleState::Handing);
		}
		break;
	case EDHTitleState::Handing:
		if ((Age > 0.9f && LandIsThere()) || Age > 25.f)
		{
			HandOver();
		}
		break;
	case EDHTitleState::Revealing:
		if (Age > 1.3f)
		{
			if (UGameViewportClient* V = GetWorld()->GetGameViewport(); V && Menu.IsValid())
			{
				V->RemoveViewportWidgetContent(Menu.ToSharedRef());
			}
			Menu.Reset();
			Enter(EDHTitleState::Off);
		}
		break;
	default:
		break;
	}
}

void UDHTitleSubsystem::HandOver()
{
	APlayerController* PC = Player();
	Hold(false);
	Calm(false);
	if (PC->MyHUD)
	{
		PC->MyHUD->bShowHUD = true;
	}
	PC->FlushPressedKeys();
	PC->SetShowMouseCursor(false);
	PC->SetInputMode(FInputModeGameOnly());
	Enter(EDHTitleState::Revealing);
}

// ---------------------------------------------------------------------------------------------- choices
void UDHTitleSubsystem::TakeKeys()
{
	APlayerController* PC = Player();
	if (!PC || !Menu.IsValid() || !IsUp())
	{
		return;
	}
	PC->FlushPressedKeys();
	PC->SetShowMouseCursor(true);
	FInputModeUIOnly Mode;
	Mode.SetWidgetToFocus(Menu);
	Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
	PC->SetInputMode(Mode);
}

void UDHTitleSubsystem::Sound(const TCHAR* Name, float Volume) const
{
	if (USoundBase* S = LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/DragonsHeaven/Audio/%s.%s"), Name, Name), nullptr, LOAD_Quiet | LOAD_NoWarn))
	{
		UGameplayStatics::PlaySound2D(GetWorld(), S, Volume);
	}
}

void UDHTitleSubsystem::ShowList()
{
	if (State == EDHTitleState::Open && Menu.IsValid() && Menu->OpenList())
	{
		Sound(TEXT("SW_DH_PenTick"), 0.7f);
	}
}

void UDHTitleSubsystem::Choose(int32 Line)
{
	if (State != EDHTitleState::Open)
	{
		return;
	}
	if (Line == 0 || Line == 1)
	{
		if (UDHSaveSubsystem* Book = UDHSaveSubsystem::Of<UDHSaveSubsystem>(this); Book && Line == 1)
		{
			Book->NewGame();
			Book->Write();
		}
		Sound(TEXT("SW_DH_PaperClose"), 0.7f);
		Enter(EDHTitleState::Leaving);
	}
	else if (Line == 2)
	{
		Sound(TEXT("SW_DH_PenTick"), 0.7f);
		UDHGraphicsSubsystem* S = GetWorld()->GetGameInstance() ? GetWorld()->GetGameInstance()->GetSubsystem<UDHGraphicsSubsystem>() : nullptr;
		if (S && !S->IsMenuOpen())
		{
			S->ToggleMenu();
		}
	}
	else if (Line == 3)
	{
		if (UDHWatchSubsystem* W = UDHWatchSubsystem::Get(this))
		{
			W->OpenControls();
		}
	}
	else if (Line == 4)
	{
		UKismetSystemLibrary::QuitGame(GetWorld(), Player(), EQuitPreference::Quit, false);
	}
}

void UDHTitleSubsystem::BackToTitle()
{
	if (State == EDHTitleState::Off)
	{
		UGameplayStatics::OpenLevel(GetWorld(), FName(*UWorld::RemovePIEPrefix(GetWorld()->GetOutermost()->GetName())));
	}
}
