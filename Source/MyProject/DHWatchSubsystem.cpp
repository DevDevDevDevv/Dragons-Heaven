#include "DHWatchSubsystem.h"

#include "CanvasItem.h"
#include "DHAvocet.h"
#include "DHBlast.h"
#include "DHCombatTestSubsystem.h"
#include "DHCrowdSubsystem.h"
#include "DHGraphicsSubsystem.h"
#include "DHHangar.h"
#include "DHKeys.h"
#include "DHMapSubsystem.h"
#include "DHMechSubsystem.h"
#include "DHPaper.h"
#include "DHProgress.h"
#include "DHTitleSubsystem.h"
#include "DHVitalsComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Framework/Application/IInputProcessor.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "SDHControls.h"
#include "SDHWatch.h"

#define LOCTEXT_NAMESPACE "DHWatch"

class FDHWatchInput : public IInputProcessor
{
public:
	explicit FDHWatchInput(UDHWatchSubsystem* InOwner) : Owner(InOwner) {}
	virtual void Tick(const float, FSlateApplication&, TSharedRef<ICursor>) override {}
	virtual bool HandleKeyDownEvent(FSlateApplication&, const FKeyEvent& Event) override
	{
		UDHWatchSubsystem* S = Owner.Get();
		return S && !Event.IsRepeat() && S->HandleKey(Event.GetKey());
	}
	virtual const TCHAR* GetDebugName() const override { return TEXT("DHWatchInput"); }

private:
	TWeakObjectPtr<UDHWatchSubsystem> Owner;
};

UDHWatchSubsystem* UDHWatchSubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHWatchSubsystem>() : nullptr;
}

bool UDHWatchSubsystem::IsOpen(const UWorld* World)
{
	const UDHWatchSubsystem* S = Get(World);
	return S && (S->Watch.IsValid() || S->Controls.IsValid() || S->Other.IsValid());
}

APlayerController* UDHWatchSubsystem::Player() const { return GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr; }

void UDHWatchSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	if (IsRunningDedicatedServer() || !FSlateApplication::IsInitialized())
	{
		return;
	}
	Input = MakeShared<FDHWatchInput>(this);
	FSlateApplication::Get().RegisterInputPreProcessor(Input, 0);
	HudHandle = AHUD::OnHUDPostRender.AddUObject(this, &UDHWatchSubsystem::OnHud);
	if (UDHSaveSubsystem* S = UDHSaveSubsystem::Of<UDHSaveSubsystem>(this))
	{
		NoticeHandle = S->OnNotice.AddUObject(this, &UDHWatchSubsystem::Notice);
	}
}

void UDHWatchSubsystem::Deinitialize()
{
	if (Input.IsValid() && FSlateApplication::IsInitialized())
	{
		FSlateApplication::Get().UnregisterInputPreProcessor(Input);
	}
	Input.Reset();
	AHUD::OnHUDPostRender.Remove(HudHandle);
	if (UDHSaveSubsystem* S = UDHSaveSubsystem::Of<UDHSaveSubsystem>(this))
	{
		S->OnNotice.Remove(NoticeHandle);
	}
	if (UGameViewportClient* V = GetWorld() ? GetWorld()->GetGameViewport() : nullptr)
	{
		if (Watch.IsValid())
		{
			V->RemoveViewportWidgetContent(StaticCastSharedPtr<SWidget>(Watch).ToSharedRef());
		}
		if (Controls.IsValid())
		{
			V->RemoveViewportWidgetContent(StaticCastSharedPtr<SWidget>(Controls).ToSharedRef());
		}
	}
	if (Other.IsValid() && GetWorld() && GetWorld()->GetGameViewport())
	{
		GetWorld()->GetGameViewport()->RemoveViewportWidgetContent(Other.ToSharedRef());
	}
	Other.Reset();
	Watch.Reset();
	Controls.Reset();
	Super::Deinitialize();
}

bool UDHWatchSubsystem::Free() const
{
	const UWorld* W = GetWorld();
	const UDHGraphicsSubsystem* Settings = W->GetGameInstance() ? W->GetGameInstance()->GetSubsystem<UDHGraphicsSubsystem>() : nullptr;
	const UDHCombatTestSubsystem* Bench = W->GetSubsystem<UDHCombatTestSubsystem>();
	const UDHMechSubsystem* Mechs = W->GetSubsystem<UDHMechSubsystem>();
	return Player() && Player()->GetPawn() && !IsOpen(W) && !UDHTitleSubsystem::Covers(W) && !(Settings && Settings->IsMenuOpen()) && !(Bench && Bench->IsMenuOpen())
		&& !(Mechs && Mechs->IsExitMenuOpen());
}

bool UDHWatchSubsystem::Closes(const FKey& Key)
{
	const bool bMoves = Key == EKeys::Gamepad_DPad_Up || Key == EKeys::Gamepad_DPad_Down || Key == EKeys::Gamepad_DPad_Left || Key == EKeys::Gamepad_DPad_Right;
	return !bMoves && FDHKeys::Is(EDHAct::Watch, Key);
}

bool UDHWatchSubsystem::HandleKey(const FKey& Key)
{
	if (Controls.IsValid() || Other.IsValid())
	{
		return false;		// the sheet hears every key itself: one of them may be the new one
	}
	if (Watch.IsValid())
	{
		if (Closes(Key))
		{
			CloseWatch();
			return true;
		}
		return false;
	}
	const bool bWatch = FDHKeys::Is(EDHAct::Watch, Key), bControls = FDHKeys::Is(EDHAct::Controls, Key);
	const UDHMechSubsystem* Mechs = GetWorld() ? GetWorld()->GetSubsystem<UDHMechSubsystem>() : nullptr;
	if ((!bWatch && !bControls) || !Mechs || !Free() || !Mechs->GameHasFocus())
	{
		return false;
	}
	bWatch ? OpenWatch() : OpenControls();
	return true;
}

void UDHWatchSubsystem::TakeMouse(const TSharedRef<SWidget>& For)
{
	if (APlayerController* PC = Player())
	{
		PC->FlushPressedKeys();
		FInputModeUIOnly Mode;
		Mode.SetWidgetToFocus(For);
		Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
		PC->SetInputMode(Mode);
		PC->SetShowMouseCursor(true);
	}
}

void UDHWatchSubsystem::GiveMouse()
{
	if (APlayerController* PC = Player())
	{
		PC->SetInputMode(FInputModeGameOnly());
		PC->SetShowMouseCursor(false);
	}
}

void UDHWatchSubsystem::OpenWatch(int32 Page)
{
	UGameViewportClient* V = GetWorld()->GetGameViewport();
	if (!V || !Free() || GetWorld()->GetRealTimeSeconds() - Closed < 0.15)
	{
		return;
	}
	if (UDHMapSubsystem* Map = UDHMapSubsystem::Get(GetWorld()))
	{
		Map->LendMouse(false);
	}
	ADHAvocet* A = Cast<ADHAvocet>(Player()->GetPawn());
	if (A)
	{
		if (!A->Vitals->IsAlive())
		{
			return;
		}
		A->bReadsWatch = true;
	}
	const UDHVitalsComponent* Hp = UDHVitalsComponent::Of(Player()->GetPawn());
	HealthThen = Hp ? Hp->Health : 0.f;
	LastPage = Page >= 0 && Page < int32(EDHWatchPage::Num) ? Page : LastPage;
	SAssignNew(Watch, DHUi::SDHWatch).Owner(this).Page(static_cast<EDHWatchPage>(LastPage)).Delay(A ? 0.35f : 0.f);
	V->AddViewportWidgetContent(StaticCastSharedPtr<SWidget>(Watch).ToSharedRef(), 48);
	TakeMouse(StaticCastSharedPtr<SWidget>(Watch).ToSharedRef());
	Sound(TEXT("SW_DH_PenTick"));
	if (A)
	{
		Sound(TEXT("SW_DH_PaperOpen"), 0.5f);
	}
}

void UDHWatchSubsystem::CloseWatch()
{
	if (!Watch.IsValid())
	{
		return;
	}
	LastPage = int32(Watch->GetPage());
	if (UGameViewportClient* V = GetWorld()->GetGameViewport())
	{
		V->RemoveViewportWidgetContent(StaticCastSharedPtr<SWidget>(Watch).ToSharedRef());
	}
	Watch.Reset();
	if (UDHHangarSubsystem* H = UDHHangarSubsystem::Get(this))
	{
		// whoever is being shot at gets her own eyes back sooner
		const UDHVitalsComponent* Hp = UDHVitalsComponent::Of(Player() ? Player()->GetPawn() : nullptr);
		H->Leave(!Hp || Hp->Health < HealthThen - 0.5f);
	}
	Closed = GetWorld()->GetRealTimeSeconds();
	for (TActorIterator<ADHAvocet> It(GetWorld()); It; ++It)
	{
		It->bReadsWatch = false;
	}
	GiveMouse();
	Sound(TEXT("SW_DH_PaperClose"));
}

void UDHWatchSubsystem::OpenSheet(const TSharedRef<SWidget>& What)
{
	UGameViewportClient* V = GetWorld()->GetGameViewport();
	if (!V || !Free() || GetWorld()->GetRealTimeSeconds() - Closed < 0.15)
	{
		return;
	}
	if (UDHMapSubsystem* Map = UDHMapSubsystem::Get(GetWorld()))
	{
		Map->LendMouse(false);
	}
	const UDHVitalsComponent* Hp = UDHVitalsComponent::Of(Player()->GetPawn());
	HealthThen = Hp ? Hp->Health : 0.f;
	Other = What;
	V->AddViewportWidgetContent(What, 48);
	TakeMouse(What);
	Sound(TEXT("SW_DH_PaperOpen"));
}

void UDHWatchSubsystem::CloseSheet()
{
	if (!Other.IsValid())
	{
		return;
	}
	if (UGameViewportClient* V = GetWorld()->GetGameViewport())
	{
		V->RemoveViewportWidgetContent(Other.ToSharedRef());
	}
	Other.Reset();
	Closed = GetWorld()->GetRealTimeSeconds();
	GiveMouse();
	Sound(TEXT("SW_DH_PaperClose"));
}

void UDHWatchSubsystem::OpenControls()
{
	UGameViewportClient* V = GetWorld()->GetGameViewport();
	if (!V || Controls.IsValid() || !Player())
	{
		return;
	}
	CloseWatch();
	SAssignNew(Controls, DHUi::SDHControls).Owner(this);
	V->AddViewportWidgetContent(StaticCastSharedPtr<SWidget>(Controls).ToSharedRef(), 55);
	TakeMouse(StaticCastSharedPtr<SWidget>(Controls).ToSharedRef());
	Sound(TEXT("SW_DH_PaperOpen"));
}

void UDHWatchSubsystem::CloseControls()
{
	if (!Controls.IsValid())
	{
		return;
	}
	if (UGameViewportClient* V = GetWorld()->GetGameViewport())
	{
		V->RemoveViewportWidgetContent(StaticCastSharedPtr<SWidget>(Controls).ToSharedRef());
	}
	Controls.Reset();
	Closed = GetWorld()->GetRealTimeSeconds();
	Sound(TEXT("SW_DH_PaperClose"));
	// back to whatever it was opened from
	UDHGraphicsSubsystem* Settings = GetWorld()->GetGameInstance() ? GetWorld()->GetGameInstance()->GetSubsystem<UDHGraphicsSubsystem>() : nullptr;
	if (Settings && Settings->IsMenuOpen())
	{
		Settings->TakeKeys();
		return;
	}
	GiveMouse();
	if (UDHTitleSubsystem* T = GetWorld()->GetSubsystem<UDHTitleSubsystem>())
	{
		T->TakeKeys();
	}
}

void UDHWatchSubsystem::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (Watch.IsValid() || Other.IsValid())
	{
		// nobody reads the time while being shot at
		const APawn* Me = Player() ? Player()->GetPawn() : nullptr;
		const UDHVitalsComponent* Hp = UDHVitalsComponent::Of(Me);
		if (!Me || (Hp && Hp->Health < HealthThen - 0.5f))
		{
			CloseWatch();
			CloseSheet();
		}
		else if (Hp)
		{
			HealthThen = Hp->Health;
		}
	}
	const double Now = GetWorld()->GetRealTimeSeconds();
	if (!bTold && Now > 5.0 && Free())
	{
		bTold = true;
		Notice(FText::Format(LOCTEXT("First", "{0}  your watch: machines, belongings, research"), FDHKeys::Label(EDHAct::Watch)));
		Notice(FText::Format(LOCTEXT("Second", "{0}  all controls"), FDHKeys::Label(EDHAct::Controls)));
	}
	Notices.RemoveAll([Now](const FNotice& N) { return Now - N.Since > 6.5; });
}

void UDHWatchSubsystem::Notice(const FText& Line)
{
	const double Now = GetWorld()->GetRealTimeSeconds();
	Notices.RemoveAll([&Line](const FNotice& N) { return N.Line.EqualTo(Line); });
	Notices.Add({Line, Now});
	if (Notices.Num() > 5)
	{
		Notices.RemoveAt(0);
	}
}

void UDHWatchSubsystem::OnHud(AHUD* Hud, UCanvas* Canvas)
{
	if (!Hud || !Canvas || Hud->GetWorld() != GetWorld() || !Notices.Num() || UDHTitleSubsystem::Covers(GetWorld()))
	{
		return;
	}
	const float K = Canvas->SizeY / 900.f;
	const double Now = GetWorld()->GetRealTimeSeconds();
	float Y = 288.f * K;
	for (const FNotice& N : Notices)
	{
		const float Age = Now - N.Since, A = FMath::Clamp(FMath::Min(Age * 5.f, (6.5f - Age) * 1.6f), 0.f, 1.f);
		const float Size = 0.8f * K;
		float W = 0.f, H = 0.f;
		const UFont* F = GEngine->GetMediumFont();
		Canvas->TextSize(F, N.Line.ToString(), W, H, Size, Size);
		const FVector2D At(48.f * K - 26.f * (1.f - FMath::Clamp(Age * 5.f, 0.f, 1.f)) * K, Y);
		FCanvasTileItem Back(At - FVector2D(12, 5) * K, FVector2D(W + 24.f * K, H + 10.f * K), DHSheet::Paper().CopyWithNewOpacity(0.86f * A));
		Back.BlendMode = SE_BLEND_Translucent;
		Canvas->DrawItem(Back);
		FCanvasTileItem Edge(At - FVector2D(12, 5) * K, FVector2D(3.f * K, H + 10.f * K), DHSheet::Red().CopyWithNewOpacity(A));
		Edge.BlendMode = SE_BLEND_Translucent;
		Canvas->DrawItem(Edge);
		FCanvasTextItem T(At, N.Line, F, DHSheet::Ink().CopyWithNewOpacity(A));
		T.Scale = FVector2D(Size);
		T.BlendMode = SE_BLEND_Translucent;
		Canvas->DrawItem(T);
		Y += H + 18.f * K;
	}
}

const FSlateBrush* UDHWatchSubsystem::Picture(const FString& Name, FVector2D Size)
{
	TSharedPtr<FSlateBrush>& B = Brushes.FindOrAdd(Name);
	if (!B)
	{
		B = MakeShared<FSlateBrush>();
		B->DrawAs = ESlateBrushDrawType::NoDrawType;
		const FString Path = FString::Printf(TEXT("/Game/DragonsHeaven/Textures/Watch/%s.%s"), *Name, *Name);
		if (UTexture2D* T = LoadObject<UTexture2D>(nullptr, *Path, nullptr, LOAD_Quiet | LOAD_NoWarn))
		{
			Kept.Add(T);
			B->SetResourceObject(T);
			B->DrawAs = ESlateBrushDrawType::Image;
		}
		B->ImageSize = Size;
	}
	return B.Get();
}

const FSlateBrush* UDHWatchSubsystem::Icon(FName Item)
{
	return Picture(FString::Printf(TEXT("T_DH_Item_%s"), *Item.ToString()), FVector2D(256.0));
}

void UDHWatchSubsystem::Sound(const TCHAR* Name, float Volume) const
{
	if (USoundBase* S = FDHStock::Sound(Name))
	{
		UGameplayStatics::PlaySound2D(GetWorld(), S, Volume);
	}
}

#undef LOCTEXT_NAMESPACE
