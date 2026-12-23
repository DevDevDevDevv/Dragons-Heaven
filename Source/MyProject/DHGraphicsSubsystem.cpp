#include "DHGraphicsSubsystem.h"

#include "DHKeys.h"
#include "DHTitleSubsystem.h"
#include "DHWatchSubsystem.h"
#include "SDHSettingsMenu.h"
#include "Engine/GameInstance.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Level.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/World.h"
#include "Framework/Application/IInputProcessor.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialParameterCollection.h"
#include "Misc/ConfigCacheIni.h"
#include "Widgets/SViewport.h"

static const TCHAR* DHSection = TEXT("DragonsHeaven.Graphics");

// ---------------------------------------------------------------------------------------------- keys
/** Listens ahead of the pawn so the menu opens in every level, whatever is being driven. */
class FDHMenuInput : public IInputProcessor
{
public:
	explicit FDHMenuInput(UDHGraphicsSubsystem* InOwner) : Owner(InOwner) {}

	virtual void Tick(const float, FSlateApplication&, TSharedRef<ICursor>) override {}

	virtual bool HandleKeyDownEvent(FSlateApplication&, const FKeyEvent& Event) override
	{
		UDHGraphicsSubsystem* S = Owner.Get();
		if (!S || Event.IsRepeat() || UDHWatchSubsystem::IsOpen(S->GetWorld()) || !(S->IsMenuOpen() || S->GameHasFocus()))
		{
			return false;
		}
		const FKey Key = Event.GetKey();
		if (FDHKeys::Is(EDHAct::Settings, Key))
		{
			S->ToggleMenu();
			return true;
		}
		if (FDHKeys::Is(EDHAct::FastPicture, Key))
		{
			S->ToggleFastResolution();
			return true;
		}
		return false;
	}

	virtual const TCHAR* GetDebugName() const override { return TEXT("DHMenuInput"); }

private:
	TWeakObjectPtr<UDHGraphicsSubsystem> Owner;
};

// ---------------------------------------------------------------------------------------------- life cycle
void UDHGraphicsSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	BuildOptions();
	Load();
	if (IsRunningDedicatedServer() || !FSlateApplication::IsInitialized())
	{
		return;
	}
	Input = MakeShared<FDHMenuInput>(this);
	FSlateApplication::Get().RegisterInputPreProcessor(Input);
	TickHandle = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateUObject(this, &UDHGraphicsSubsystem::Tick));
	LevelHandle = FWorldDelegates::LevelAddedToWorld.AddWeakLambda(this, [this](ULevel* Level, UWorld* World)
	{
		if (bFineLand && World == GetWorld())
		{
			FineLand(Level);
		}
	});
}

void UDHGraphicsSubsystem::FineLand(ULevel* Level) const
{
	// Nanite draws the country in full. Only the copy that rays meet goes by this number, and 1.6 lets it grow coarse a few steps away
	static UClass* Land = FindObject<UClass>(nullptr, TEXT("/Script/Landscape.LandscapeProxy"));
	static const FFloatProperty* Size = Land ? FindFProperty<FFloatProperty>(Land, TEXT("LOD0ScreenSize")) : nullptr;
	if (!Level || !Size)
	{
		return;
	}
	const float Want = bFineLand ? 0.1f : 1.6f;
	for (AActor* A : Level->Actors)
	{
		if (A && A->IsA(Land) && Size->GetPropertyValue_InContainer(A) != Want)
		{
			Size->SetPropertyValue_InContainer(A, Want);
			A->MarkComponentsRenderStateDirty();
		}
	}
}

void UDHGraphicsSubsystem::SetFineLand(bool bFine)
{
	const bool bChanged = bFineLand != bFine;
	bFineLand = bFine;
	if (UWorld* World = GetWorld(); World && (bFine || bChanged))
	{
		for (ULevel* Level : World->GetLevels())
		{
			FineLand(Level);
		}
	}
}

void UDHGraphicsSubsystem::Deinitialize()
{
	FTSTicker::GetCoreTicker().RemoveTicker(TickHandle);
	FWorldDelegates::LevelAddedToWorld.Remove(LevelHandle);
	if (Menu.IsValid())
	{
		CloseMenu();
	}
	SetCounterVisible(false);
	if (FSlateApplication::IsInitialized() && Input.IsValid())
	{
		FSlateApplication::Get().UnregisterInputPreProcessor(Input);
	}
	if (GIsEditor)		// console variables belong to the whole editor, so hand them back
	{
		for (const TPair<FString, FString>& P : OldValues)
		{
			if (IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(*P.Key))
			{
				V->Set(*P.Value, ECVF_SetByConsole);
			}
		}
	}
	Super::Deinitialize();
}

bool UDHGraphicsSubsystem::Tick(float)
{
	// a level may set its own render variables when play begins, so the player's choices go in just after that
	UWorld* World = GetWorld();
	if (World && World != AppliedWorld.Get() && World->HasBegunPlay() && World->GetTimeSeconds() > 0.25f)
	{
		AppliedWorld = World;
		ApplyAll();
	}
	Anchor();
	return true;
}

void UDHGraphicsSubsystem::Anchor()
{
	static const TCHAR* Path = TEXT("/Game/DragonsHeaven/Materials/MPC_DH_Graphics.MPC_DH_Graphics");
	UWorld* World = GetWorld();
	const APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
	if (!PC)
	{
		return;
	}
	if (!Paints)
	{
		Paints = LoadObject<UMaterialParameterCollection>(nullptr, Path, nullptr, LOAD_Quiet | LOAD_NoWarn);
	}
	const UDHTitleSubsystem* Title = World->GetSubsystem<UDHTitleSubsystem>();
	const APawn* P = Title && Title->IsUp() ? Title->GetMachine() : PC->GetPawn();
	FLinearColor At(0, 0, 0, 0), Turn(1, 0, 0, 0);
	if (P)
	{
		const FVector L = P->GetActorLocation();
		const float Yaw = FMath::DegreesToRadians(P->GetActorRotation().Yaw);
		At = FLinearColor(L.X, L.Y, L.Z, FMath::Max(P->GetSimpleCollisionRadius(), P->GetSimpleCollisionHalfHeight()) * 1.9f);
		Turn = FLinearColor(FMath::Cos(Yaw), FMath::Sin(Yaw), 0.f, 0.f);
	}
	if (Paints)
	{
		UKismetMaterialLibrary::SetVectorParameterValue(World, Paints, TEXT("Anchor"), At);
		UKismetMaterialLibrary::SetVectorParameterValue(World, Paints, TEXT("Turn"), Turn);
	}
}

bool UDHGraphicsSubsystem::Cvar(const TCHAR* Name, const TCHAR* Value)
{
	if (IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(Name))
	{
		if (!OldValues.Contains(Name))
		{
			OldValues.Add(Name, V->GetString());
		}
		const FString Before = V->GetString();
		V->Set(Value, ECVF_SetByConsole);
		return V->GetString() != Before;
	}
	UE_LOG(LogTemp, Warning, TEXT("DHSettings: no console variable %s"), Name);
	return false;
}

APostProcessVolume* UDHGraphicsSubsystem::Volume()
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return nullptr;
	}
	if (!OverrideVolume.IsValid() || OverrideVolume->GetWorld() != World)
	{
		FActorSpawnParameters Params;
		Params.ObjectFlags |= RF_Transient;
		if (APostProcessVolume* P = World->SpawnActor<APostProcessVolume>(Params))
		{
			P->bUnbound = true;
			P->Priority = 1000.f;
			OverrideVolume = P;
		}
	}
	return OverrideVolume.Get();
}

// ---------------------------------------------------------------------------------------------- choices
void UDHGraphicsSubsystem::ApplyAll()
{
	for (FDHOption& O : Options)
	{
		O.Apply(*this, O.Blocked(O.Value).IsEmpty() ? O.Value : 0);
	}
}

void UDHGraphicsSubsystem::SetValue(int32 Index, int32 Choice)
{
	if (!Options.IsValidIndex(Index))
	{
		return;
	}
	FDHOption& O = Options[Index];
	if (O.Choices.IsValidIndex(Choice) && O.Blocked(Choice).IsEmpty())
	{
		O.Value = Choice;
		O.Apply(*this, Choice);
		Save();
	}
}

bool UDHGraphicsSubsystem::SetOption(FName Key, int32 Choice)
{
	const int32 I = Options.IndexOfByPredicate([Key](const FDHOption& O) { return O.Key == Key; });
	if (I == INDEX_NONE || !Options[I].Choices.IsValidIndex(Choice) || !Options[I].Blocked(Choice).IsEmpty())
	{
		return false;
	}
	SetValue(I, Choice);
	return true;
}

int32 UDHGraphicsSubsystem::GetOption(FName Key) const
{
	const FDHOption* O = Options.FindByPredicate([Key](const FDHOption& Q) { return Q.Key == Key; });
	return O ? O->Value : INDEX_NONE;
}

TArray<FString> UDHGraphicsSubsystem::DescribeOptions() const
{
	TArray<FString> Out;
	for (const FDHOption& O : Options)
	{
		Out.Add(FString::Printf(TEXT("%s|%d|%d|%s"), *O.Key.ToString(), O.Choices.Num(), O.Value, *O.Blocked(O.Choices.Num() - 1).ToString()));
	}
	return Out;
}

int32 UDHGraphicsSubsystem::PresetChoice(const FDHOption& O, int32 Preset) const
{
	int32 V = O.Presets.IsValidIndex(Preset) ? O.Presets[Preset] : INDEX_NONE;
	while (V > 0 && !O.Blocked(V).IsEmpty())		// fall back to the best this computer can do
	{
		--V;
	}
	return V;
}

void UDHGraphicsSubsystem::ApplyPreset(int32 Preset)
{
	for (FDHOption& O : Options)
	{
		const int32 V = PresetChoice(O, Preset);
		if (V != INDEX_NONE)
		{
			O.Value = V;
			O.Apply(*this, V);
		}
	}
	Save();
}

int32 UDHGraphicsSubsystem::CurrentPreset() const
{
	for (int32 P = 0; P < PresetNames().Num(); ++P)
	{
		if (!Options.ContainsByPredicate([this, P](const FDHOption& O) { const int32 V = PresetChoice(O, P); return V != INDEX_NONE && V != O.Value; }))
		{
			return P;
		}
	}
	return INDEX_NONE;
}

void UDHGraphicsSubsystem::ToggleFastResolution()
{
	SetOption(TEXT("Resolution"), GetOption(TEXT("Resolution")) == 5 ? 2 : 5);
}

// ---------------------------------------------------------------------------------------------- saving
void UDHGraphicsSubsystem::Load()
{
	for (FDHOption& O : Options)
	{
		int32 V = O.Default;
		if (GConfig && GConfig->GetInt(DHSection, *O.Key.ToString(), V, GGameUserSettingsIni) && O.Choices.IsValidIndex(V))
		{
			O.Value = V;
		}
	}
}

void UDHGraphicsSubsystem::Save() const
{
	for (const FDHOption& O : Options)
	{
		GConfig->SetInt(DHSection, *O.Key.ToString(), O.Value, GGameUserSettingsIni);
	}
	GConfig->Flush(false, GGameUserSettingsIni);
}

// ---------------------------------------------------------------------------------------------- menu
void UDHGraphicsSubsystem::BackToTitle()
{
	if (Menu.IsValid())
	{
		CloseMenu();
	}
	if (UDHTitleSubsystem* T = GetWorld() ? GetWorld()->GetSubsystem<UDHTitleSubsystem>() : nullptr)
	{
		T->BackToTitle();
	}
}

bool UDHGraphicsSubsystem::GameHasFocus() const
{
	UGameInstance* GI = GetGameInstance();
	UGameViewportClient* V = GI ? GI->GetGameViewportClient() : nullptr;
	const TSharedPtr<SViewport> W = V ? V->GetGameViewportWidget() : nullptr;
	return W.IsValid() && (W->HasAnyUserFocus().IsSet() || W->HasFocusedDescendants());
}

void UDHGraphicsSubsystem::ToggleMenu()
{
	if (Menu.IsValid())
	{
		CloseMenu();
	}
	else
	{
		OpenMenu();
	}
}

void UDHGraphicsSubsystem::OpenMenu()
{
	UGameViewportClient* V = GetGameInstance()->GetGameViewportClient();
	APlayerController* PC = GetGameInstance()->GetFirstLocalPlayerController();
	if (!V || !PC)
	{
		return;
	}
	SAssignNew(Menu, SDHSettingsMenu).Owner(this);
	V->AddViewportWidgetContent(Menu.ToSharedRef(), 50);
	PC->FlushPressedKeys();
	PC->SetShowMouseCursor(true);
	FInputModeUIOnly Mode;
	Mode.SetWidgetToFocus(Menu);
	Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
	PC->SetInputMode(Mode);
}

void UDHGraphicsSubsystem::TakeKeys()
{
	APlayerController* PC = GetGameInstance()->GetFirstLocalPlayerController();
	if (Menu.IsValid() && PC)
	{
		FInputModeUIOnly Mode;
		Mode.SetWidgetToFocus(Menu);
		Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
		PC->SetInputMode(Mode);
		PC->SetShowMouseCursor(true);
	}
}

void UDHGraphicsSubsystem::CloseMenu()
{
	if (UGameInstance* GI = GetGameInstance())
	{
		if (UGameViewportClient* V = GI->GetGameViewportClient())
		{
			V->RemoveViewportWidgetContent(Menu.ToSharedRef());
		}
		if (APlayerController* PC = GI->GetFirstLocalPlayerController())
		{
			PC->SetShowMouseCursor(false);
			PC->SetInputMode(FInputModeGameOnly());
		}
	}
	Menu.Reset();
	if (UDHTitleSubsystem* T = GetWorld() ? GetWorld()->GetSubsystem<UDHTitleSubsystem>() : nullptr)
	{
		T->TakeKeys();		// the sheet was opened from the main menu
	}
}

void UDHGraphicsSubsystem::SetCounterVisible(bool bShow)
{
	UGameViewportClient* V = GetGameInstance() ? GetGameInstance()->GetGameViewportClient() : nullptr;
	if (bShow && !Counter.IsValid() && V)
	{
		SAssignNew(Counter, SDHFrameCounter);
		V->AddViewportWidgetContent(
			SNew(SBox).HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(0, 18, 22, 0).Visibility(EVisibility::HitTestInvisible)[Counter.ToSharedRef()], 40);
	}
	else if (!bShow && Counter.IsValid())
	{
		if (V && Counter->GetParentWidget().IsValid())
		{
			V->RemoveViewportWidgetContent(Counter->GetParentWidget().ToSharedRef());
		}
		Counter.Reset();
	}
}
