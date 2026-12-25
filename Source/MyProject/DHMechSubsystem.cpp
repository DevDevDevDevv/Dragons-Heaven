#include "DHMechSubsystem.h"

#include "DHCrowdSubsystem.h"
#include "CanvasItem.h"
#include "Components/SkeletalMeshComponent.h"
#include "DHAvocet.h"
#include "DHBoutique.h"
#include "DHInteract.h"
#include "DHCombatTestSubsystem.h"
#include "DHGraphicsSubsystem.h"
#include "DHHoverVehicle.h"
#include "DHStreets.h"
#include "DHKeys.h"
#include "DHMech.h"
#include "DHMissions.h"
#include "DHTitleSubsystem.h"
#include "DHWatchSubsystem.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Framework/Application/IInputProcessor.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "SDHExitMechMenu.h"
#include "Widgets/SViewport.h"

DEFINE_LOG_CATEGORY_STATIC(LogDHMech, Log, All);

// the vehicles' prompt colours; named apart from theirs, as the unity build puts the files together
static const FLinearColor MechHudCream(0.95f, 0.86f, 0.68f, 0.95f), MechHudInk(0.05f, 0.04f, 0.035f, 0.75f);

// ---------------------------------------------------------------------------------------------- keys
/** Listens ahead of the pawn, so the walker's own Blueprint never needs to know about the menu. */
class FDHMechInput : public IInputProcessor
{
public:
	explicit FDHMechInput(UDHMechSubsystem* InOwner) : Owner(InOwner) {}

	virtual void Tick(const float, FSlateApplication&, TSharedRef<ICursor>) override {}

	virtual bool HandleKeyDownEvent(FSlateApplication&, const FKeyEvent& Event) override
	{
		UDHMechSubsystem* S = Owner.Get();
		if (!S || Event.IsRepeat())
		{
			return false;
		}
		const FKey Key = Event.GetKey();
		if (FDHKeys::Is(EDHAct::Settings, Key))
		{
			S->OnOtherMenuKey();
			return false;		// the settings sheet still opens
		}
		if (FDHKeys::Is(EDHAct::Use, Key))
		{
			return S->HandleUseKey();
		}
		return false;
	}

	virtual const TCHAR* GetDebugName() const override { return TEXT("DHMechInput"); }

private:
	TWeakObjectPtr<UDHMechSubsystem> Owner;
};

// ---------------------------------------------------------------------------------------------- life cycle
UDHMechSubsystem::UDHMechSubsystem()
{
	MechClass = TSoftClassPtr<APawn>(FSoftObjectPath(TEXT("/Game/DragonsHeaven/Blueprints/BP_DH_PlayerMech.BP_DH_PlayerMech_C")));
	PilotClass = TSoftClassPtr<APawn>(FSoftObjectPath(TEXT("/Game/DragonsHeaven/Characters/Avocet/BP_DH_Avocet.BP_DH_Avocet_C")));
	MechName = NSLOCTEXT("DH", "Tollkeeper", "Tollkeeper");
}

bool UDHMechSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UDHMechSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	MechType = MechClass.LoadSynchronous();
	PilotType = PilotClass.LoadSynchronous();
	if (!MechType)
	{
		UE_LOG(LogDHMech, Warning, TEXT("No walker class at %s: the exit menu is off"), *MechClass.ToString());
		return;
	}
	if (!PilotType)
	{
		UE_LOG(LogDHMech, Warning, TEXT("No pilot class at %s: a bare Avocet climbs out"), *PilotClass.ToString());
		PilotType = ADHAvocet::StaticClass();
	}
	if (IsRunningDedicatedServer() || !FSlateApplication::IsInitialized())
	{
		return;
	}
	Input = MakeShared<FDHMechInput>(this);
	// first in line, ahead of the settings sheet's keys, so M can close this card before the sheet opens
	FSlateApplication::Get().RegisterInputPreProcessor(Input, 0);
	HudHandle = AHUD::OnHUDPostRender.AddUObject(this, &UDHMechSubsystem::OnHud);
}

void UDHMechSubsystem::Deinitialize()
{
	AHUD::OnHUDPostRender.Remove(HudHandle);
	if (Menu.IsValid())
	{
		CloseExitMenu();
	}
	if (FSlateApplication::IsInitialized() && Input.IsValid())
	{
		FSlateApplication::Get().UnregisterInputPreProcessor(Input);
	}
	Input.Reset();
	Super::Deinitialize();
}

// ---------------------------------------------------------------------------------------------- lookups
APlayerController* UDHMechSubsystem::Player() const
{
	UWorld* W = GetWorld();
	return W ? W->GetFirstPlayerController() : nullptr;
}

bool UDHMechSubsystem::IsMech(const APawn* Pawn) const
{
	return Pawn && MechType && Pawn->IsA(MechType);
}

bool UDHMechSubsystem::GameHasFocus() const
{
	UWorld* W = GetWorld();
	UGameViewportClient* V = W ? W->GetGameViewport() : nullptr;
	const TSharedPtr<SViewport> Widget = V ? V->GetGameViewportWidget() : nullptr;
	return Widget.IsValid() && !UDHWatchSubsystem::IsOpen(W) && (Widget->HasAnyUserFocus().IsSet() || Widget->HasFocusedDescendants());
}

float UDHMechSubsystem::HalfWidth(const APawn* Mech)
{
	float R = Mech->GetSimpleCollisionRadius();
	if (const ACharacter* C = Cast<ACharacter>(Mech))
	{
		if (const USkeletalMeshComponent* M = C->GetMesh())
		{
			// the legs reach out past the capsule
			R = FMath::Max(R, FMath::Min<float>(FMath::Min(M->Bounds.BoxExtent.X, M->Bounds.BoxExtent.Y), R * 4.f));
		}
	}
	return R;
}

APawn* UDHMechSubsystem::MechInReach() const
{
	APlayerController* PC = Player();
	APawn* Me = PC ? PC->GetPawn() : nullptr;
	if (!Me || !MechType || IsMech(Me) || Me->IsA<ADHHoverVehicle>() || Me->IsA<ADHMech>())
	{
		return nullptr;
	}
	const FVector At = Me->GetActorLocation();
	APawn* Best = nullptr;
	float BestDistance = TNumericLimits<float>::Max();
	for (TActorIterator<APawn> It(GetWorld(), MechType); It; ++It)
	{
		const float D = FVector::Dist2D(It->GetActorLocation(), At);
		if (!It->GetController() && D < HalfWidth(*It) + BoardReach && D < BestDistance && !UDHStreetsSubsystem::Forbids(*It))
		{
			Best = *It;
			BestDistance = D;
		}
	}
	if (!Best)
	{
		return nullptr;
	}
	// a speeder or tank nearer than the walker gets the key instead
	for (TActorIterator<ADHHoverVehicle> It(GetWorld()); It; ++It)
	{
		const float D = FVector::Dist2D(It->GetActorLocation(), At);
		if (!It->IsWrecked() && !It->GetController() && D < It->BoardDistance && D < BestDistance && !UDHStreetsSubsystem::Forbids(*It))
		{
			return nullptr;
		}
	}
	// and so does a war machine
	for (TActorIterator<ADHMech> It(GetWorld()); It; ++It)
	{
		const float D = FVector::Dist2D(It->GetActorLocation(), At);
		if (!It->IsWrecked() && !It->GetController() && !It->bAIEnabled && D < It->BoardDistance && D < BestDistance && !UDHStreetsSubsystem::Forbids(*It))
		{
			return nullptr;
		}
	}
	return Best;
}

FVector UDHMechSubsystem::Ground(const FVector& At, const APawn* Mech) const
{
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHMechGround), false, Mech);
	if (Pilot.IsValid())
	{
		Q.AddIgnoredActor(Pilot.Get());
	}
	const FVector From(At.X, At.Y, Mech->GetActorLocation().Z + 800.f);
	FHitResult H;
	return GetWorld()->LineTraceSingleByChannel(H, From, From - FVector(0, 0, 8000.f), ECC_Visibility, Q) ? FVector(H.ImpactPoint) : At;
}

// ---------------------------------------------------------------------------------------------- keys and menu
bool UDHMechSubsystem::HandleUseKey()
{
	if (Menu.IsValid())
	{
		CloseExitMenu();
		return true;
	}
	const UDHGraphicsSubsystem* Settings = GetWorld()->GetGameInstance() ? GetWorld()->GetGameInstance()->GetSubsystem<UDHGraphicsSubsystem>() : nullptr;
	const UDHCombatTestSubsystem* Bench = GetWorld()->GetSubsystem<UDHCombatTestSubsystem>();
	APlayerController* PC = Player();
	if (!PC || UDHTitleSubsystem::IsUp(GetWorld()) || !GameHasFocus() || (Settings && Settings->IsMenuOpen()) || (Bench && Bench->IsMenuOpen()) || GetWorld()->GetRealTimeSeconds() - LastSwap < 0.4)
	{
		return false;
	}
	if (IsMech(PC->GetPawn()))
	{
		OpenExitMenu();
		return true;
	}
	if (ClimbIn())
	{
		return true;
	}
	UDHMissionSubsystem* Work = GetWorld()->GetSubsystem<UDHMissionSubsystem>();
	if (Work && Work->HandleUseKey())
	{
		return true;
	}
	UDHBoutiqueSubsystem* Shop = GetWorld()->GetSubsystem<UDHBoutiqueSubsystem>();
	if (Shop && Shop->HandleUseKey())
	{
		return true;
	}
	UDHCrowdSubsystem* Crowd = GetWorld()->GetSubsystem<UDHCrowdSubsystem>();
	// doors, shops and furniture, unless a talk is open: then the key ends the talk
	if (UDHInteractSubsystem* Things = UDHInteractSubsystem::Get(this); Things && !(Crowd && Crowd->IsTalking()) && Things->HandleUseKey())
	{
		return true;
	}
	return Crowd && Crowd->HandleUseKey();
}

void UDHMechSubsystem::OnOtherMenuKey()
{
	if (Menu.IsValid())
	{
		CloseExitMenu();
	}
}

void UDHMechSubsystem::OpenExitMenu()
{
	UWorld* W = GetWorld();
	UGameViewportClient* V = W ? W->GetGameViewport() : nullptr;
	APlayerController* PC = Player();
	if (Menu.IsValid() || !V || !PC || !IsMech(PC->GetPawn()))
	{
		return;
	}
	SAssignNew(Menu, SDHExitMechMenu).Owner(this).MechName(MechName);
	V->AddViewportWidgetContent(Menu.ToSharedRef(), 60);
	// the walker stands still while the card is up
	if (ACharacter* C = Cast<ACharacter>(PC->GetPawn()))
	{
		C->GetCharacterMovement()->StopMovementImmediately();
	}
	PC->FlushPressedKeys();
	PC->SetShowMouseCursor(true);
	FInputModeUIOnly Mode;
	Mode.SetWidgetToFocus(Menu);
	Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
	PC->SetInputMode(Mode);
}

void UDHMechSubsystem::CloseExitMenu()
{
	if (!Menu.IsValid())
	{
		return;
	}
	const TSharedRef<SDHExitMechMenu> Card = Menu.ToSharedRef();
	Menu.Reset();
	UWorld* W = GetWorld();
	if (UGameViewportClient* V = W ? W->GetGameViewport() : nullptr)
	{
		V->RemoveViewportWidgetContent(Card);
	}
	if (APlayerController* PC = Player())
	{
		PC->SetShowMouseCursor(false);
		PC->SetInputMode(FInputModeGameOnly());
	}
}

// ---------------------------------------------------------------------------------------------- in and out
bool UDHMechSubsystem::ClimbOut()
{
	UWorld* World = GetWorld();
	APlayerController* PC = Player();
	APawn* Mech = PC ? PC->GetPawn() : nullptr;
	if (!World || !IsMech(Mech))
	{
		return false;
	}
	if (ACharacter* C = Cast<ACharacter>(Mech))
	{
		C->GetCharacterMovement()->StopMovementImmediately();
	}
	const float Yaw = Mech->GetActorRotation().Yaw;
	const FVector Right = FRotator(0, Yaw, 0).RotateVector(FVector::RightVector);
	const float Half = HalfWidth(Mech);

	// the pilot comes down on the walker's left
	APawn* P = Pilot.Get();
	const APawn* Shape = P ? P : PilotType->GetDefaultObject<APawn>();
	const float Feet = Shape ? Shape->GetSimpleCollisionHalfHeight() : 90.f;
	FVector Spot = Ground(Mech->GetActorLocation() - Right * (Half + 120.f), Mech) + FVector(0, 0, Feet + 5.f);
	const FRotator Facing(0, Yaw, 0);
	if (P)
	{
		P->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
		P->SetActorHiddenInGame(false);
		P->SetActorEnableCollision(true);
		World->FindTeleportSpot(P, Spot, Facing);
		P->SetActorLocationAndRotation(Spot, Facing, false, nullptr, ETeleportType::TeleportPhysics);
	}
	else
	{
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
		P = World->SpawnActor<APawn>(PilotType, Spot, Facing, Params);
		Pilot = P;
	}
	if (!P)
	{
		UE_LOG(LogDHMech, Warning, TEXT("The pilot could not be set down beside the walker"));
		return false;
	}

	PC->Possess(P);
	PC->SetControlRotation(FRotator(-10.f, Yaw, 0));
	LastSwap = World->GetRealTimeSeconds();
	return true;
}

bool UDHMechSubsystem::ClimbIn()
{
	APlayerController* PC = Player();
	APawn* Me = PC ? PC->GetPawn() : nullptr;
	APawn* Mech = MechInReach();
	if (!Me || !Mech)
	{
		return false;
	}
	if (ACharacter* C = Cast<ACharacter>(Me))
	{
		C->GetCharacterMovement()->StopMovementImmediately();
	}
	// she rides inside, out of sight, until the next trip out
	Me->SetActorHiddenInGame(true);
	Me->SetActorEnableCollision(false);
	Me->AttachToActor(Mech, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
	Pilot = Me;
	PC->Possess(Mech);
	PC->SetControlRotation(FRotator(-10.f, Mech->GetActorRotation().Yaw, 0));
	LastSwap = GetWorld()->GetRealTimeSeconds();
	return true;
}

// ---------------------------------------------------------------------------------------------- prompts
void UDHMechSubsystem::OnHud(AHUD* Hud, UCanvas* Canvas)
{
	if (!Hud || !Canvas || Hud->GetWorld() != GetWorld() || Menu.IsValid() || UDHTitleSubsystem::Covers(GetWorld()))
	{
		return;
	}
	APlayerController* PC = Hud->GetOwningPlayerController();
	if (!PC || PC != Player())
	{
		return;
	}
	const float Scale = Canvas->SizeY / 900.f;
	if (IsMech(PC->GetPawn()))
	{
		FCanvasTextItem T(FVector2D(48.f * Scale, Canvas->SizeY - 56.f * Scale), FText::Format(NSLOCTEXT("DH", "MechOut", "{1}   Climb out of the {0}"), MechName, FDHKeys::Label(EDHAct::Use)),
			GEngine->GetMediumFont(), MechHudCream);
		T.Scale = FVector2D(1.2f * Scale);
		T.EnableShadow(MechHudInk);
		Canvas->DrawItem(T);
	}
	else if (MechInReach())
	{
		// a little above the vehicles' own prompt, in case one is in reach too
		FCanvasTextItem T(FVector2D(Canvas->SizeX * 0.5f, Canvas->SizeY * 0.74f), FText::Format(NSLOCTEXT("DH", "MechIn", "{1}   Climb into the {0}"), MechName, FDHKeys::Label(EDHAct::Use)),
			GEngine->GetMediumFont(), MechHudCream);
		T.Scale = FVector2D(1.6f * Scale);
		T.bCentreX = true;
		T.EnableShadow(MechHudInk);
		Canvas->DrawItem(T);
	}
}
