#include "DHMapSubsystem.h"

#include "DHWatchSubsystem.h"

#include "DHBlast.h"
#include "DHCatalogue.h"
#include "DHCityCell.h"
#include "DHTram.h"
#include "DHCombatTestSubsystem.h"
#include "DHCrowdSubsystem.h"
#include "DHDeckMap.h"
#include "DHGraphicsSubsystem.h"
#include "DHHoverVehicle.h"
#include "DHIntroduction.h"
#include "DHKeys.h"
#include "DHEncounters.h"
#include "DHMissions.h"
#include "DHMech.h"
#include "DHMechSubsystem.h"
#include "DHTitleSubsystem.h"
#include "DHVitalsComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Engine.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Framework/Application/IInputProcessor.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "SDHDeckMap.h"
#include "SDHMap.h"
#include "TimerManager.h"

namespace DHGo
{
	/** dh.Go x y z yaw wait command: for measurements of the game without the editor. Metres and degrees; the command follows after so many seconds. */
	static void Go(const TArray<FString>& Args, UWorld* World)
	{
		if (!World || Args.Num() < 4)
		{
			return;
		}
		const FVector At(FCString::Atod(*Args[0]) * 100, FCString::Atod(*Args[1]) * 100, FCString::Atod(*Args[2]) * 100);
		const FRotator Facing(0, FCString::Atod(*Args[3]), 0);
		const float Wait = Args.Num() > 4 ? FCString::Atof(*Args[4]) : 0.f;
		FString Then;
		for (int32 I = 5; I < Args.Num(); ++I)
		{
			Then += Args[I] + TEXT(" ");
		}
		FTimerHandle A, B;
		World->GetTimerManager().SetTimer(A, FTimerDelegate::CreateWeakLambda(World, [World, At, Facing]()
		{
			if (APlayerController* P = World->GetFirstPlayerController(); P && P->GetPawn())
			{
				P->GetPawn()->TeleportTo(At, Facing, false, true);
				P->SetControlRotation(Facing);
			}
		}), 6.f, false);
		if (!Then.IsEmpty())
		{
			World->GetTimerManager().SetTimer(B, FTimerDelegate::CreateWeakLambda(World, [World, Then]() { GEngine->Exec(World, *Then); }), 6.f + Wait, false);
		}
	}
	static FAutoConsoleCommandWithWorldAndArgs Command(TEXT("dh.Go"), TEXT("x y z yaw [wait command]: puts the player somewhere, in metres."), FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&Go));
}

#define LOCTEXT_NAMESPACE "DHMap"

class FDHMapInput : public IInputProcessor
{
public:
	explicit FDHMapInput(UDHMapSubsystem* InOwner) : Owner(InOwner) {}
	virtual void Tick(const float, FSlateApplication&, TSharedRef<ICursor>) override {}
	virtual bool HandleKeyDownEvent(FSlateApplication&, const FKeyEvent& Event) override
	{
		UDHMapSubsystem* S = Owner.Get();
		return S && !Event.IsRepeat() && S->HandleKey(Event.GetKey());
	}
	virtual const TCHAR* GetDebugName() const override { return TEXT("DHMapInput"); }

private:
	TWeakObjectPtr<UDHMapSubsystem> Owner;
};

UDHMapSubsystem* UDHMapSubsystem::Get(const UWorld* World) { return World ? World->GetSubsystem<UDHMapSubsystem>() : nullptr; }

bool UDHMapSubsystem::IsOpen(const UWorld* World)
{
	const UDHMapSubsystem* S = Get(World);
	return S && S->Screen.IsValid();
}

bool UDHMapSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

APlayerController* UDHMapSubsystem::Player() const { return GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr; }

bool UDHMapSubsystem::InCity(const FVector2D& At) const
{
	return City && FVector2D::DistSquared(At, City->Center) < FMath::Square(56000.0);
}

FText UDHMapSubsystem::QuarterName(EDHQuarter Q)
{
	switch (Q)
	{
	case EDHQuarter::Core: return LOCTEXT("Core", "The Commons");
	case EDHQuarter::Terrace: return LOCTEXT("Terrace", "The Terraces");
	case EDHQuarter::Gate: return LOCTEXT("Gate", "Gate Quarter");
	case EDHQuarter::Bazaar: return LOCTEXT("Bazaar", "The Bazaar");
	case EDHQuarter::South: return LOCTEXT("South", "South Gardens");
	case EDHQuarter::Works: return LOCTEXT("Works", "The Works");
	case EDHQuarter::Garrison: return LOCTEXT("Garrison", "The Garrison");
	default: return LOCTEXT("Old", "Old Town");
	}
}

FText UDHMapSubsystem::KindName(EDHPlace K)
{
	switch (K)
	{
	case EDHPlace::Square: return LOCTEXT("KSquare", "Squares and gardens");
	case EDHPlace::Civic: return LOCTEXT("KCivic", "Landmarks");
	case EDHPlace::Shop: return LOCTEXT("KShop", "Shops");
	case EDHPlace::Inn: return LOCTEXT("KInn", "Inns and kitchens");
	case EDHPlace::Work: return LOCTEXT("KWork", "Workshops");
	case EDHPlace::Garrison: return LOCTEXT("KMil", "Garrison");
	case EDHPlace::Tram: return LOCTEXT("KTram", "Tram stops");
	case EDHPlace::Home: return LOCTEXT("KHome", "Homes");
	default: return LOCTEXT("KGate", "Gate");
	}
}

void UDHMapSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	if (IsRunningDedicatedServer() || !FSlateApplication::IsInitialized() || !InWorld.GetMapName().EndsWith(TEXT("DH_OpenWorld")))
	{
		return;
	}
	const auto Picture = [](const TCHAR* Name) { return LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/DragonsHeaven/City/Textures/%s.%s"), Name, Name)); };
	City = LoadObject<UDHCityData>(nullptr, TEXT("/Game/DragonsHeaven/City/DA_DH_City.DA_DH_City"));
	CityPicture = Picture(TEXT("T_DH_MapCity"));
	WorldPicture = Picture(TEXT("T_DH_MapWorld"));
	IconPicture = Picture(TEXT("T_DH_MapIcons"));
	if (!City || !CityPicture || !WorldPicture || !IconPicture)
	{
		City = nullptr;
		return;
	}
	const auto Dress = [](FSlateBrush& B, UTexture2D* T, float Size)
	{
		B.SetResourceObject(T);
		B.ImageSize = FVector2D(Size);
		B.DrawAs = ESlateBrushDrawType::Image;
	};
	Dress(CityBrush, CityPicture, 2048.f);
	Dress(WorldBrush, WorldPicture, 1536.f);
	for (int32 I = 0; I < int32(EDHMapIcon::Num); ++I)
	{
		Dress(Icons[I], IconPicture, 128.f);
		const FVector2f A(I % 4 * .25f, I / 4 * .25f);
		Icons[I].SetUVRegion(FBox2f(A, A + FVector2f(.25f)));
	}
	FVector2D Sum[8];
	int32 Count[8] = {};
	for (FVector2D& S : Sum)
	{
		S = FVector2D::ZeroVector;
	}
	for (const FDHCitySpot& S : City->Spots)
	{
		Sum[int32(S.Quarter)] += FVector2D(S.At);
		++Count[int32(S.Quarter)];
	}
	for (int32 I = 0; I < 8; ++I)
	{
		if (Count[I])
		{
			Quarters.Add({EDHQuarter(I), Sum[I] / Count[I]});
		}
	}
	for (const FDHCityPlace& Q : City->Places)
	{
		Spots.Add({Q.Name, Q.At, Q.Kind, 0.f});
	}
	FDHOasisFile Waters;
	FDHCatalogue::Read(TEXT("oases.json"), FDHOasisFile::StaticStruct(), &Waters);
	for (const FDHOasisDef& Q : Waters.Oases)
	{
		Spots.Add({Q.Name, FVector2D(Q.At), EDHPlace::Square, FMath::Max(Q.Radius, 1000.f)});
	}
	Input = MakeShared<FDHMapInput>(this);
	FSlateApplication::Get().RegisterInputPreProcessor(Input, 0);
}

void UDHMapSubsystem::Deinitialize()
{
	if (Input.IsValid() && FSlateApplication::IsInitialized())
	{
		FSlateApplication::Get().UnregisterInputPreProcessor(Input);
	}
	Input.Reset();
	if (UGameViewportClient* V = GetWorld() ? GetWorld()->GetGameViewport() : nullptr)
	{
		if (Small.IsValid())
		{
			V->RemoveViewportWidgetContent(Small.ToSharedRef());
		}
		if (Screen.IsValid())
		{
			V->RemoveViewportWidgetContent(Screen.ToSharedRef());
		}
	}
	Small.Reset();
	Screen.Reset();
	Super::Deinitialize();
}

bool UDHMapSubsystem::Free() const
{
	const UWorld* W = GetWorld();
	const UDHGraphicsSubsystem* Settings = W->GetGameInstance() ? W->GetGameInstance()->GetSubsystem<UDHGraphicsSubsystem>() : nullptr;
	const UDHCombatTestSubsystem* Bench = W->GetSubsystem<UDHCombatTestSubsystem>();
	const UDHMechSubsystem* Mechs = W->GetSubsystem<UDHMechSubsystem>();
	const UDHCrowdSubsystem* Crowd = W->GetSubsystem<UDHCrowdSubsystem>();
	return City && Player() && Player()->GetPawn() && !UDHWatchSubsystem::IsOpen(W) && !UDHTitleSubsystem::IsUp(W) && !(Settings && Settings->IsMenuOpen()) && !(Bench && Bench->IsMenuOpen())
		&& !(Mechs && Mechs->IsExitMenuOpen()) && !(Crowd && Crowd->IsTalking());
}

bool UDHMapSubsystem::HandleKey(const FKey& Key)
{
	if (Screen.IsValid())
	{
		if (FDHKeys::Is(EDHAct::Map, Key) || FDHKeys::Is(EDHAct::Mouse, Key) || Key == EKeys::Escape || Key == EKeys::Gamepad_FaceButton_Right)
		{
			CloseMap();
			return true;
		}
		// nothing else gets past the open sheet to the menus behind it
		return FDHKeys::Is(EDHAct::Settings, Key) || FDHKeys::Is(EDHAct::Use, Key) || FDHKeys::Is(EDHAct::Bench, Key) || FDHKeys::Is(EDHAct::Controls, Key) || FDHKeys::Is(EDHAct::Watch, Key);
	}
	const UDHMechSubsystem* Mechs = GetWorld() ? GetWorld()->GetSubsystem<UDHMechSubsystem>() : nullptr;
	if (bMouse && (FDHKeys::Is(EDHAct::Mouse, Key) || Key == EKeys::Escape))
	{
		LendMouse(false);
		return true;
	}
	if ((!FDHKeys::Is(EDHAct::Map, Key) && !FDHKeys::Is(EDHAct::Mouse, Key)) || !Free() || !Mechs || !(bMouse || Mechs->GameHasFocus()))
	{
		return false;
	}
	if (FDHKeys::Is(EDHAct::Mouse, Key))
	{
		LendMouse(true);
	}
	else
	{
		OpenMap();
	}
	return true;
}

void UDHMapSubsystem::LendMouse(bool bOn)
{
	APlayerController* PC = Player();
	if (!PC || bOn == bMouse || (bOn && !Free()))
	{
		return;
	}
	bMouse = bOn;
	if (Small.IsValid())
	{
		Small->SetVisibility(bOn ? EVisibility::Visible : EVisibility::HitTestInvisible);
	}
	if (bOn)
	{
		PC->FlushPressedKeys();
		FInputModeGameAndUI Mode;
		Mode.SetHideCursorDuringCapture(false);
		Mode.SetLockMouseToViewportBehavior(EMouseLockMode::LockInFullscreen);
		PC->SetInputMode(Mode);
		// the hand is free, but the head does not turn with it
		PC->SetIgnoreLookInput(true);
	}
	else
	{
		PC->ResetIgnoreLookInput();
		PC->SetInputMode(FInputModeGameOnly());
	}
	PC->SetShowMouseCursor(bOn);
}

void UDHMapSubsystem::OpenMap()
{
	UGameViewportClient* V = GetWorld()->GetGameViewport();
	APlayerController* PC = Player();
	if (Screen.IsValid() || !V || !Free() || GetWorld()->GetRealTimeSeconds() - Closed < .15)
	{
		return;
	}
	LendMouse(false);
	Look();
	if (UDHDeckMap* Decks = UDHDeckMap::Get(this); Decks && Decks->IsOn())
	{
		const TSharedRef<SDHDeckScreen> Sheet = SNew(SDHDeckScreen).Map(Decks).OnClose(FSimpleDelegate::CreateUObject(this, &UDHMapSubsystem::CloseMap));
		Floors = Sheet;
		Screen = Sheet;
	}
	else
	{
		const TSharedRef<SDHMapScreen> Sheet = SNew(SDHMapScreen).Owner(this);
		Wide = Sheet;
		Screen = Sheet;
	}
	V->AddViewportWidgetContent(Screen.ToSharedRef(), 50);
	PC->FlushPressedKeys();
	FInputModeUIOnly Mode;
	Mode.SetWidgetToFocus(Screen);
	Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
	PC->SetInputMode(Mode);
	PC->SetShowMouseCursor(true);
	UGameplayStatics::PlaySound2D(GetWorld(), FDHStock::Sound(TEXT("SW_DH_PaperOpen")), .7f);
}

void UDHMapSubsystem::CloseMap()
{
	if (!Screen.IsValid())
	{
		return;
	}
	if (UGameViewportClient* V = GetWorld()->GetGameViewport())
	{
		V->RemoveViewportWidgetContent(Screen.ToSharedRef());
	}
	Screen.Reset();
	Closed = GetWorld()->GetRealTimeSeconds();
	if (APlayerController* PC = Player())
	{
		PC->SetInputMode(FInputModeGameOnly());
		PC->SetShowMouseCursor(false);
	}
	UGameplayStatics::PlaySound2D(GetWorld(), FDHStock::Sound(TEXT("SW_DH_PaperClose")), .7f);
}

void UDHMapSubsystem::SetGoal(FVector2D At, FText Name)
{
	Goal = At;
	GoalName = Name;
	bGoal = true;
}

bool UDHMapSubsystem::Pick(const FString& Name)
{
	const TSharedPtr<SDHMapScreen> Sheet = Wide.Pin();
	return Sheet.IsValid() && Sheet->PickByName(Name);
}

bool UDHMapSubsystem::ShowDeck(int32 View, int32 Deck, float Turn)
{
	const TSharedPtr<SDHDeckScreen> Sheet = Floors.Pin();
	if (Sheet.IsValid())
	{
		Sheet->Set(View, Deck, Turn);
	}
	return Sheet.IsValid();
}

/** Looks round for what moves: a few times a second is often enough for a map. */
void UDHMapSubsystem::Look()
{
	Movers.Reset();
	UWorld* W = GetWorld();
	const APlayerController* PC = Player();
	const APawn* Mine = PC ? PC->GetPawn() : nullptr;
	const auto Add = [this](const AActor* A, EDHMapIcon I, bool bAlways)
	{
		FDHMapMark& M = Movers.AddDefaulted_GetRef();
		M.At = FVector2D(A->GetActorLocation());
		M.Yaw = A->GetActorRotation().Yaw;
		M.Icon = I;
		M.bAlways = bAlways;
	};
	for (TActorIterator<ADHTram> It(W); It; ++It)
	{
		FDHMapMark& M = Movers.AddDefaulted_GetRef();
		FVector At;
		float Yaw;
		It->Where(At, Yaw);
		M.At = FVector2D(At);
		M.Yaw = Yaw;
		M.Icon = EDHMapIcon::Car;
	}
	const UDHMechSubsystem* Mechs = W->GetSubsystem<UDHMechSubsystem>();
	for (TActorIterator<APawn> It(W); It; ++It)
	{
		const APawn* A = *It;
		if (A == Mine || A->IsHidden() || A->GetAttachParentActor())
		{
			continue;
		}
		if (const ADHHoverVehicle* V = Cast<ADHHoverVehicle>(A))
		{
			if (!V->IsWrecked())
			{
				Add(A, V->Team != 0 ? EDHMapIcon::Enemy : EDHMapIcon::Speeder, false);
			}
			continue;
		}
		const ADHMech* M = Cast<ADHMech>(A);
		const UDHVitalsComponent* Vitals = UDHVitalsComponent::Of(A);
		if (ADHMech::TeamOf(A) != 0)
		{
			if (!(M && M->IsWrecked()) && !(Vitals && !Vitals->IsAlive()))
			{
				Add(A, EDHMapIcon::Enemy, false);
			}
		}
		else if ((M && !M->IsWrecked() && !M->bAIEnabled) || (Mechs && Mechs->IsWalker(A)))
		{
			Add(A, EDHMapIcon::Walker, true);
		}
	}
	if (const UDHEncounterSubsystem* Wild = UDHEncounterSubsystem::Get(this))
	{
		Wild->AddMarks(Movers);
	}
	if (const UDHMissionSubsystem* Work = UDHMissionSubsystem::Get(this))
	{
		Work->AddMarks(Movers);
	}
	if (const UDHIntroductionSubsystem* Intro = UDHIntroductionSubsystem::Get(this))
	{
		Intro->AddMarks(Movers);
	}
	if (const UDHCrowdSubsystem* Crowd = W->GetSubsystem<UDHCrowdSubsystem>())
	{
		const int32 I = Crowd->GetInReach();
		if (I >= 0)
		{
			FDHMapMark& M = Movers.AddDefaulted_GetRef();
			M.At = FVector2D(Crowd->GetPeople()[I].At);
			M.Icon = EDHMapIcon::Talk;
		}
	}
}

void UDHMapSubsystem::Tick(float Dt)
{
	APlayerController* PC = City ? Player() : nullptr;
	const APawn* P = PC ? PC->GetPawn() : nullptr;
	if (!P)
	{
		return;
	}
	Me = FVector2D(P->GetActorLocation());
	MyYaw = P->IsA<ADHHoverVehicle>() || (P->GetVelocity().SizeSquared2D() > 400.f) || PC->PlayerCameraManager == nullptr ? P->GetActorRotation().Yaw : PC->GetControlRotation().Yaw;
	const bool bShow = !UDHTitleSubsystem::Covers(GetWorld());
	if (!Small.IsValid())
	{
		if (UGameViewportClient* V = bShow ? GetWorld()->GetGameViewport() : nullptr)
		{
			SAssignNew(Small, SDHMiniMap).Owner(this).Visibility(EVisibility::HitTestInvisible);
			V->AddViewportWidgetContent(Small.ToSharedRef(), 5);
		}
	}
	else
	{
		Small->SetRenderOpacity(FMath::FInterpConstantTo(Small->GetRenderOpacity(), bShow ? 1.f : 0.f, Dt, 6.f));
	}
	if (bMouse && !Free())
	{
		LendMouse(false);
	}
	const bool bRides = P->IsA<ADHHoverVehicle>(), bWalker = P->GetSimpleCollisionRadius() > 120.f;
	const float Want = !InCity(Me) ? (bRides ? 900.f : bWalker ? 520.f : 260.f) : bRides ? 230.f : bWalker ? 160.f : 95.f;
	Reach = FMath::FInterpTo(Reach, Want, Dt, 2.2f);
	if ((NextLook -= Dt) <= 0.f)
	{
		NextLook = .2f;
		Look();
	}
	if ((NextWhere -= Dt) <= 0.f)
	{
		NextWhere = .6f;
		Where = LOCTEXT("Desert", "The open desert");
		if (InCity(Me))
		{
			double Best = FMath::Square(4200.0);
			const FDHCityPlace* Near = nullptr;
			for (const FDHCityPlace& Q : City->Places)
			{
				const double D = FVector2D::DistSquared(Q.At, Me) * (Q.Kind == EDHPlace::Square || Q.Kind == EDHPlace::Civic ? .5 : 1.6);
				if (D < Best)
				{
					Best = D;
					Near = &Q;
				}
			}
			if (Near)
			{
				Where = Near->Name;
			}
			else
			{
				Best = 1e18;
				for (const FDHCitySpot& S : City->Spots)
				{
					const double D = FVector2D::DistSquared(FVector2D(S.At), Me);
					if (D < Best)
					{
						Best = D;
						Where = QuarterName(S.Quarter);
					}
				}
			}
		}
		else if (const FDHMapSpot* Water = Spots.FindByPredicate([this](const FDHMapSpot& Q) { return Q.Water > 0.f && FVector2D::DistSquared(Q.At, Me) < FMath::Square(double(Q.Water)); }))
		{
			Where = Water->Name;
		}
		if (bGoal && FVector2D::DistSquared(Goal, Me) < FMath::Square(1500.0))
		{
			bGoal = false;		// arrived
		}
	}
}

#undef LOCTEXT_NAMESPACE
