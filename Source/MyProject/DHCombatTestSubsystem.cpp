#include "DHCombatTestSubsystem.h"

#include "Components/CapsuleComponent.h"
#include "DHAvocet.h"
#include "DHBlast.h"
#include "DHCatalogue.h"
#include "DHCombatComponent.h"
#include "DHCombatDraw.h"
#include "DHDragonsFire.h"
#include "DHFighter.h"
#include "DHFightComponent.h"
#include "DHGraphicsSubsystem.h"
#include "DHLockOnComponent.h"
#include "DHHealthComponent.h"
#include "DHHoverVehicle.h"
#include "DHKeys.h"
#include "DHMechBrain.h"
#include "DHMechSubsystem.h"
#include "DHTitleSubsystem.h"
#include "DHMechTypes.h"
#include "DHVitalsComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/GameViewportClient.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "Framework/Application/IInputProcessor.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/Character.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "SDHEnemyTestMenu.h"
#include "Widgets/SViewport.h"

DEFINE_LOG_CATEGORY_STATIC(LogDHCombatTest, Log, All);

static TAutoConsoleVariable<int32> CVarDHCombatTest(TEXT("dh.CombatTest"), 1, TEXT("1 lets F6 open the combat test menu, 0 turns the menu off."));

// ---------------------------------------------------------------------------------------------- keys
class FDHCombatTestInput : public IInputProcessor
{
public:
	explicit FDHCombatTestInput(UDHCombatTestSubsystem* InOwner) : Owner(InOwner) {}

	virtual void Tick(const float, FSlateApplication&, TSharedRef<ICursor>) override {}

	virtual bool HandleKeyDownEvent(FSlateApplication&, const FKeyEvent& Event) override
	{
		UDHCombatTestSubsystem* S = Owner.Get();
		if (!S || Event.IsRepeat() || !FDHKeys::Is(EDHAct::Bench, Event.GetKey()) || !(S->IsMenuOpen() || (UDHCombatTestSubsystem::IsSwitchedOn() && S->GameHasFocus())))
		{
			return false;
		}
		S->ToggleMenu();
		return true;
	}

	virtual const TCHAR* GetDebugName() const override { return TEXT("DHCombatTestInput"); }

private:
	TWeakObjectPtr<UDHCombatTestSubsystem> Owner;
};

// ---------------------------------------------------------------------------------------------- life cycle
bool UDHCombatTestSubsystem::IsSwitchedOn()
{
	return CVarDHCombatTest.GetValueOnGameThread() != 0;
}

bool UDHCombatTestSubsystem::ShouldCreateSubsystem(UObject* Outer) const
{
#if UE_BUILD_SHIPPING
	return false;
#else
	return Super::ShouldCreateSubsystem(Outer);
#endif
}

bool UDHCombatTestSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UDHCombatTestSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	if (IsRunningDedicatedServer() || !FSlateApplication::IsInitialized())
	{
		return;
	}
	Input = MakeShared<FDHCombatTestInput>(this);
	FSlateApplication::Get().RegisterInputPreProcessor(Input);
	HudHandle = AHUD::OnHUDPostRender.AddUObject(this, &UDHCombatTestSubsystem::OnHud);
}

void UDHCombatTestSubsystem::Deinitialize()
{
	AHUD::OnHUDPostRender.Remove(HudHandle);
	CloseMenu();
	if (FSlateApplication::IsInitialized() && Input.IsValid())
	{
		FSlateApplication::Get().UnregisterInputPreProcessor(Input);
	}
	Input.Reset();
	Super::Deinitialize();
}

APlayerController* UDHCombatTestSubsystem::Player() const
{
	UWorld* W = GetWorld();
	return W ? W->GetFirstPlayerController() : nullptr;
}

bool UDHCombatTestSubsystem::GameHasFocus() const
{
	UWorld* W = GetWorld();
	UGameViewportClient* V = W ? W->GetGameViewport() : nullptr;
	const TSharedPtr<SViewport> Widget = V ? V->GetGameViewportWidget() : nullptr;
	return Widget.IsValid() && (Widget->HasAnyUserFocus().IsSet() || Widget->HasFocusedDescendants());
}

// ---------------------------------------------------------------------------------------------- the card
void UDHCombatTestSubsystem::ToggleMenu()
{
	if (Menu.IsValid())
	{
		CloseMenu();
		return;
	}
	UWorld* W = GetWorld();
	UGameViewportClient* V = W ? W->GetGameViewport() : nullptr;
	APlayerController* PC = Player();
	const UDHGraphicsSubsystem* Settings = W && W->GetGameInstance() ? W->GetGameInstance()->GetSubsystem<UDHGraphicsSubsystem>() : nullptr;
	const UDHMechSubsystem* Mech = W ? W->GetSubsystem<UDHMechSubsystem>() : nullptr;
	if (!IsSwitchedOn() || UDHTitleSubsystem::IsUp(W) || !V || !PC || (Settings && Settings->IsMenuOpen()) || (Mech && Mech->IsExitMenuOpen()))
	{
		return;
	}
	SAssignNew(Menu, SDHEnemyTestMenu).Owner(this);
	V->AddViewportWidgetContent(Menu.ToSharedRef(), 55);
	PC->FlushPressedKeys();
	PC->SetShowMouseCursor(true);
	FInputModeUIOnly Mode;
	Mode.SetWidgetToFocus(Menu);
	Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
	PC->SetInputMode(Mode);
}

void UDHCombatTestSubsystem::CloseMenu()
{
	if (!Menu.IsValid())
	{
		return;
	}
	const TSharedRef<SDHEnemyTestMenu> Card = Menu.ToSharedRef();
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

// ---------------------------------------------------------------------------------------------- enemies
TArray<FText> UDHCombatTestSubsystem::TypeNames() const
{
	// more types join this list as they are built. The trooper is the Empire's foot soldier; the double wears the Avocet's body.
	return {NSLOCTEXT("DHCombatTest", "Trooper", "Empire trooper"), NSLOCTEXT("DHCombatTest", "Double", "Training double")};
}

void UDHCombatTestSubsystem::Apply(ADHFighter* Fighter) const
{
	if (Fighter)
	{
		Fighter->bAIEnabled = bAI;
		Fighter->Vitals->bInvulnerable = bInvulnerable;
	}
}

ADHFighter* UDHCombatTestSubsystem::SpawnOne(int32 Type, const FVector& At, const FRotator& Facing)
{
	UWorld* W = GetWorld();
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	ADHFighter* F = W->SpawnActor<ADHFighter>(ADHFighter::StaticClass(), At, Facing, Params);
	if (!F)
	{
		return nullptr;
	}
	if (const UDHMechSubsystem* Mech = W->GetSubsystem<UDHMechSubsystem>())
	{
		const UClass* Pilot = Mech->PilotClass.LoadSynchronous();
		// the trooper is built on the Avocet's skeleton: he takes her clips and ground patch and wears his own body.
		// The bench names his mesh by path; enemies placed in the game will come as Blueprints of their own
		USkeletalMesh* Body = Type == 0 ? LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/DragonsHeaven/Characters/Trooper/SK_Trooper.SK_Trooper")) : nullptr;
		F->DressAs(Pilot ? Cast<ACharacter>(Pilot->GetDefaultObject()) : nullptr, Body);
	}
	F->DisplayName = TypeNames()[FMath::Clamp(Type, 0, TypeNames().Num() - 1)];
	F->Vitals->SetMaxHealth(EnemyHealth, true);
	Apply(F);
	Spawned.Add(F);
	return F;
}

int32 UDHCombatTestSubsystem::Spawn(int32 Type, int32 Count)
{
	UWorld* W = GetWorld();
	APlayerController* PC = Player();
	const APawn* Me = PC ? PC->GetPawn() : nullptr;
	if (!W || !Me)
	{
		return 0;
	}
	Count = FMath::Clamp(Count, 1, 12);
	const FRotator View(0, PC->GetControlRotation().Yaw, 0);
	const FVector Ahead = View.RotateVector(FVector::ForwardVector), Right = View.RotateVector(FVector::RightVector);
	const FVector Middle = Me->GetActorLocation() + Ahead * 520.f;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHTestGround), false, Me);
	int32 Made = 0;
	for (int32 i = 0; i < Count; ++i)
	{
		// a loose row across the view, every other one a step further back
		const FVector Flat = Middle + Right * (i - (Count - 1) * 0.5f) * 190.f + Ahead * ((i % 2) * 150.f);
		FHitResult H;
		if (!W->LineTraceSingleByChannel(H, Flat + FVector(0, 0, 900.f), Flat - FVector(0, 0, 5000.f), ECC_Visibility, Q))
		{
			continue;
		}
		const FVector At = H.ImpactPoint + FVector(0, 0, 89.5f);
		if (SpawnOne(Type, At, (Me->GetActorLocation() - At).GetSafeNormal2D().Rotation()))
		{
			++Made;
		}
	}
	if (Made > 0)
	{
		Asked.Add(TPair<int32, int32>(Type, Made));
	}
	UE_LOG(LogDHCombatTest, Log, TEXT("Set down %d of type %d"), Made, Type);
	return Made;
}

void UDHCombatTestSubsystem::RemoveAll()
{
	if (APlayerController* PC = Player())
	{
		if (UDHLockOnComponent* Lock = PC->GetPawn() ? PC->GetPawn()->FindComponentByClass<UDHLockOnComponent>() : nullptr)
		{
			Lock->Clear();
		}
	}
	for (const TWeakObjectPtr<ADHFighter>& F : Spawned)
	{
		if (F.IsValid())
		{
			F->Destroy();
		}
	}
	for (const TWeakObjectPtr<ADHMech>& M : Mechs)
	{
		// not the one the player sits in
		if (M.IsValid() && !(M->GetController() && M->GetController()->IsPlayerController()))
		{
			M->Destroy();
		}
	}
	Mechs.RemoveAll([](const TWeakObjectPtr<ADHMech>& M) { return !M.IsValid() || M->IsActorBeingDestroyed(); });
	for (const TWeakObjectPtr<ADHHoverVehicle>& V : Vehicles)
	{
		if (V.IsValid())
		{
			V->Destroy();
		}
	}
	Vehicles.Reset();
	Spawned.Reset();
	Asked.Reset();
}

// ---------------------------------------------------------------------------------------------- war machines
TArray<FText> UDHCombatTestSubsystem::MechNames()
{
	return {NSLOCTEXT("DHCombatTest", "Carillon", "Carillon"), NSLOCTEXT("DHCombatTest", "Courser", "Courser"), NSLOCTEXT("DHCombatTest", "Thresher", "Thresher"), NSLOCTEXT("DHCombatTest", "Theodolite", "Theodolite"), NSLOCTEXT("DHCombatTest", "Castellan", "Castellan"), NSLOCTEXT("DHCombatTest", "Tollkeeper", "Tollkeeper")};
}

UClass* UDHCombatTestSubsystem::MechClassOf(int32 Type)
{
	static const TCHAR* Names[] = {TEXT("Carillon"), TEXT("Courser"), TEXT("Thresher"), TEXT("Theodolite"), TEXT("Castellan"), TEXT("Tollkeeper")};
	Type = FMath::Clamp(Type, 0, 5);
	return LoadClass<ADHMech>(nullptr, *FString::Printf(TEXT("/Game/DragonsHeaven/Mecha/%s/BP_DH_%s.BP_DH_%s_C"), Names[Type], Names[Type], Names[Type]));
}

ADHMech* UDHCombatTestSubsystem::PutMech(int32 Type, const FVector& At, float Yaw, int32 Role)
{
	UClass* Kind = MechClassOf(Type);
	if (!Kind)
	{
		UE_LOG(LogDHCombatTest, Warning, TEXT("No Blueprint for the war machine %d"), Type);
		return nullptr;
	}
	FVector G, N;
	FDHStock::Ground(GetWorld(), At, G, N, 4000.f, 20000.f);
	const float Half = Kind->GetDefaultObject<ADHMech>()->GetSimpleCollisionHalfHeight();
	const FTransform T(FRotator(0, Yaw, 0), G + FVector(0, 0, Half + 40.f));
	ADHMech* M = GetWorld()->SpawnActorDeferred<ADHMech>(Kind, T, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn);
	if (M)
	{
		M->Team = Role == 1 ? 1 : 0;
		M->bAIEnabled = Role != 0 && bAI;
		M->FinishSpawning(T);
		Mechs.Add(M);
	}
	return M;
}

ADHMech* UDHCombatTestSubsystem::SpawnMech(int32 Type, int32 Role)
{
	APlayerController* PC = Player();
	const APawn* Me = PC ? PC->GetPawn() : nullptr;
	if (!Me)
	{
		return nullptr;
	}
	const FRotator View(0, PC->GetControlRotation().Yaw, 0);
	const FVector Ahead = View.RotateVector(FVector::ForwardVector), Right = View.RotateVector(FVector::RightVector);
	const float Out = Me->GetSimpleCollisionRadius();
	const int32 Before = CountMechs();
	const FVector At = Me->GetActorLocation() + (Role == 1 ? Ahead * 9000.f + Right * ((Before % 5) - 2) * 1700.f : Role == 2 ? Ahead * 600.f - Right * (1500.f + Out + (Before % 3) * 1200.f) : Ahead * (900.f + Out));
	return PutMech(Type, At, Role == 1 ? View.Yaw + 180.f : Role == 0 ? View.Yaw + 90.f : View.Yaw, Role);
}

ADHHoverVehicle* UDHCombatTestSubsystem::SpawnVehicle(int32 Type)
{
	const APlayerController* PC = Player();
	const APawn* Me = PC ? PC->GetPawn() : nullptr;
	const FDHMachineDef* D = FDHCatalogue::Get().Machine(Type == 0 ? TEXT("Breakwater") : TEXT("Whimbrel"));
	UClass* Kind = D ? D->Class.TryLoadClass<ADHHoverVehicle>() : nullptr;
	if (!Me || !Kind)
	{
		return nullptr;
	}
	const FRotator View(0, PC->GetControlRotation().Yaw, 0);
	FVector G, N;
	FDHStock::Ground(GetWorld(), Me->GetActorLocation() + View.RotateVector(FVector(9000.f, ((Vehicles.Num() % 5) - 2) * 1500.f, 0)), G, N, 4000.f, 20000.f);
	const FTransform T(FRotator(0, View.Yaw + 180.f, 0), G + FVector(0, 0, 250.f));
	ADHHoverVehicle* V = GetWorld()->SpawnActorDeferred<ADHHoverVehicle>(Kind, T, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn);
	V->Team = 1;
	V->bAIEnabled = bAI;
	V->FinishSpawning(T);
	Vehicles.Add(V);
	return V;
}

ADHMech* UDHCombatTestSubsystem::BoardMech(int32 Type)
{
	APlayerController* PC = Player();
	if (ADHMech* Old = PC ? Cast<ADHMech>(PC->GetPawn()) : nullptr)
	{
		Old->Leave();
		Mechs.Remove(Old);
		if (PC->GetPawn() != Old)
		{
			Old->Destroy();
		}
	}
	if (Mine.IsValid() && !Mine->GetController())
	{
		Mechs.Remove(Mine);
		Mine->Destroy();
	}
	const APawn* Me = PC ? PC->GetPawn() : nullptr;
	if (!Me || !Me->IsA<ADHAvocet>())
	{
		return nullptr;
	}
	ADHMech* M = PutMech(Type, Me->GetActorLocation() + FRotator(0, PC->GetControlRotation().Yaw, 0).RotateVector(FVector(3000.f, 0, 0)), PC->GetControlRotation().Yaw, 0);
	if (M)
	{
		Mine = M;
		M->Board(PC);
	}
	return M;
}

bool UDHCombatTestSubsystem::HasDragon() const
{
	const APlayerController* PC = Player();
	const ADHMech* M = PC ? Cast<ADHMech>(PC->GetPawn()) : nullptr;
	const ADHAvocet* A = PC ? Cast<ADHAvocet>(PC->GetPawn()) : nullptr;
	return (M && M->GetDragon()) || (A && A->bKeepsDragon);
}

bool UDHCombatTestSubsystem::ToggleDragon()
{
	APlayerController* PC = Player();
	const bool bGive = !HasDragon();
	if (ADHMech* M = PC ? Cast<ADHMech>(PC->GetPawn()) : nullptr)
	{
		return M->CarryDragon(bGive) != nullptr;
	}
	if (ADHAvocet* A = PC ? Cast<ADHAvocet>(PC->GetPawn()) : nullptr)
	{
		A->bKeepsDragon = bGive;
		return A->TakeDragon(bGive) != nullptr;
	}
	return false;
}

void UDHCombatTestSubsystem::RefillMech()
{
	APlayerController* PC = Player();
	ADHMech* M = PC ? Cast<ADHMech>(PC->GetPawn()) : nullptr;
	const ADHAvocet* A = PC ? Cast<ADHAvocet>(PC->GetPawn()) : nullptr;
	if (M)
	{
		M->Refill();
	}
	if (ADHDragonsFire* D = M ? M->GetDragon() : A ? A->GetDragon() : nullptr)
	{
		D->Refill();
	}
}

void UDHCombatTestSubsystem::MechBattle(bool bFlagship)
{
	APlayerController* PC = Player();
	const APawn* Me = PC ? PC->GetPawn() : nullptr;
	if (!Me)
	{
		return;
	}
	const FRotator View(0, PC->GetControlRotation().Yaw, 0);
	const FVector Ahead = View.RotateVector(FVector::ForwardVector), Right = View.RotateVector(FVector::RightVector), Middle = Me->GetActorLocation() + Ahead * 8500.f;
	if (bFlagship)
	{
		static const FVector2D Spot[] = {{-900.f, 5200.f}, {-1200.f, -4200.f}, {1800.f, 3600.f}, {4200.f, 5400.f}, {1500.f, -4800.f}};	// ahead, to the right
		for (int32 i = 0; i < 5; ++i)
		{
			const bool bRight = Spot[i].Y > 0.f;
			PutMech(i, Middle + Ahead * Spot[i].X + Right * Spot[i].Y, View.Yaw - (bRight ? 90.f : -90.f), bRight ? 1 : 2);
		}
		return;
	}
	for (int32 i = 0; i < 4; ++i)
	{
		const float Way = i % 2 ? 1.f : -1.f;
		PutMech(i, Middle + Right * Way * (i < 2 ? 4500.f : 3000.f) + Ahead * (i < 2 ? -900.f : 1500.f), View.Yaw - 90.f * Way, i % 2 ? 1 : 2);
	}
}

int32 UDHCombatTestSubsystem::CountMechs() const
{
	int32 N = 0;
	for (const TWeakObjectPtr<ADHMech>& M : Mechs)
	{
		N += M.IsValid() && !M->IsWrecked() ? 1 : 0;
	}
	return N;
}

void UDHCombatTestSubsystem::ResetEncounter()
{
	const TArray<TPair<int32, int32>> Again = Asked;
	RemoveAll();
	if (APlayerController* PC = Player())
	{
		if (UDHVitalsComponent* V = UDHVitalsComponent::Of(PC->GetPawn()))
		{
			V->Revive();
		}
	}
	for (const TPair<int32, int32>& A : Again)
	{
		Spawn(A.Key, A.Value);
	}
}

void UDHCombatTestSubsystem::SetAI(bool bOn)
{
	bAI = bOn;
	for (const TWeakObjectPtr<ADHMech>& M : Mechs)
	{
		// a machine that waits for a pilot goes on waiting
		if (M.IsValid() && !M->GetController() && (M->Team == 1 || M->bAIEnabled))
		{
			M->bAIEnabled = bOn;
		}
	}
	for (const TWeakObjectPtr<ADHFighter>& F : Spawned)
	{
		Apply(F.Get());
	}
}

void UDHCombatTestSubsystem::SetInvulnerable(bool bOn)
{
	bInvulnerable = bOn;
	for (const TWeakObjectPtr<ADHFighter>& F : Spawned)
	{
		Apply(F.Get());
	}
}

void UDHCombatTestSubsystem::SetEnemyHealth(float Health)
{
	EnemyHealth = FMath::Clamp(Health, 1.f, 100000.f);
	for (const TWeakObjectPtr<ADHFighter>& F : Spawned)
	{
		if (F.IsValid() && F->Vitals->IsAlive())
		{
			F->Vitals->SetMaxHealth(EnemyHealth, true);
		}
	}
}

int32 UDHCombatTestSubsystem::CountAlive() const
{
	int32 N = 0;
	for (const TWeakObjectPtr<ADHFighter>& F : Spawned)
	{
		N += F.IsValid() && F->Vitals->IsAlive() ? 1 : 0;
	}
	return N;
}

bool UDHCombatTestSubsystem::Strike(bool bPlayer, int32 Strength)
{
	APlayerController* PC = Player();
	APawn* Me = PC ? PC->GetPawn() : nullptr;
	if (!Me)
	{
		return false;
	}
	AActor* Whom = Me;
	AActor* From = nullptr;
	// the nearest living enemy either takes the blow or is the one who deals it
	float Best = TNumericLimits<float>::Max();
	for (const TWeakObjectPtr<ADHFighter>& F : Spawned)
	{
		const float D = F.IsValid() && F->Vitals->IsAlive() ? FVector::DistSquared(F->GetActorLocation(), Me->GetActorLocation()) : Best;
		if (D < Best)
		{
			Best = D;
			From = F.Get();
		}
	}
	if (!bPlayer)
	{
		const UDHLockOnComponent* Lock = Me->FindComponentByClass<UDHLockOnComponent>();
		Whom = Lock && Lock->HasTarget() ? Lock->GetTarget() : From;
		From = Me;
	}
	else if (ADHFighter* F = Cast<ADHFighter>(From))
	{
		static const TCHAR* Quick[4] = {TEXT("Light_1"), TEXT("Light_2"), TEXT("Light_R"), TEXT("Light_L")};
		// near enough, the enemy throws a real blow, which can be blocked and dodged like any other; further off the hit is simply dealt
		if (Strength <= 1 && FVector::Dist2D(F->GetActorLocation(), Me->GetActorLocation()) < 190.f && F->Fight->Attack(Strength <= 0 ? Quick[FMath::RandHelper(4)] : FMath::RandBool() ? TEXT("Heavy") : TEXT("Heavy_Fwd"), Me))
		{
			return true;
		}
	}
	UDHVitalsComponent* V = UDHVitalsComponent::Of(Whom);
	if (!V || !V->IsAlive())
	{
		return false;
	}
	const UDHDamageType* Kind = GetDefault<UDHDamageType>(Strength <= 0 ? UDHDamageLight::StaticClass() : Strength == 1 ? UDHDamageHeavy::StaticClass() : UDHDamageBlast::StaticClass());
	FDHHit H;
	H.Damage = Strength <= 0 ? 8.f : Strength == 1 ? 24.f : 1.e6f;
	H.Kind = Kind->Kind;
	H.Stagger = Kind->Stagger;
	H.Push = Kind->Push;
	H.bBlockable = Kind->bBlockable;
	H.HeadScale = Kind->HeadScale;
	H.LimbScale = Kind->LimbScale;
	H.Part = EDHBodyPart::Body;
	H.Causer = From;
	H.Direction = From ? (Whom->GetActorLocation() - From->GetActorLocation()).GetSafeNormal2D() : -Whom->GetActorForwardVector();
	H.Point = UDHLockOnComponent::FocusOf(Whom);
	V->ApplyHit(H);
	return true;
}

// ---------------------------------------------------------------------------------------------- on screen
void UDHCombatTestSubsystem::OnHud(AHUD* Hud, UCanvas* Canvas)
{
	if (!bShowHealth || !IsSwitchedOn() || !Hud || !Canvas || Hud->GetWorld() != GetWorld() || UDHTitleSubsystem::Covers(GetWorld()))
	{
		return;
	}
	const float Scale = Canvas->SizeY / 900.f;
	for (const TWeakObjectPtr<ADHMech>& M : Mechs)
	{
		if (!M.IsValid() || M->IsWrecked() || (M->GetController() && M->GetController()->IsPlayerController()))
		{
			continue;
		}
		const FVector S = Canvas->Project(M->GetActorLocation() + FVector(0, 0, M->GetSimpleCollisionHalfHeight() * 1.7f));
		if (S.Z <= 0.f)
		{
			continue;
		}
		const FVector2D Size(110.f * Scale, 7.f * Scale), At(S.X - Size.X * 0.5f, S.Y - Size.Y);
		DHCombatDraw::Bar(Canvas, At, Size, M->Health->Health / FMath::Max(M->Health->MaxHealth, 1.f), 0.9f);
		FCanvasTextItem T(FVector2D(S.X, At.Y - 17.f * Scale), FText::FromString(FString::Printf(TEXT("%s  %d  %s"), *M->DisplayName.ToString(), FMath::CeilToInt(M->Health->Health), M->bAIEnabled ? *M->Brain->Mood() : TEXT("empty"))), GEngine->GetSmallFont(), M->Team == 1 ? DHCombatDraw::Hex(TEXT("F0A070")) : DHCombatDraw::Paper(0.95f));
		T.Scale = FVector2D(Scale);
		T.bCentreX = true;
		T.EnableShadow(DHCombatDraw::Ink(0.85f));
		Canvas->DrawItem(T);
	}
	for (const TWeakObjectPtr<ADHFighter>& F : Spawned)
	{
		if (!F.IsValid())
		{
			continue;
		}
		const float Half = F->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		const FVector S = Canvas->Project(F->GetActorLocation() + FVector(0, 0, Half + 22.f));
		if (S.Z <= 0.f)
		{
			continue;
		}
		const FVector2D Size(74.f * Scale, 6.f * Scale), At(S.X - Size.X * 0.5f, S.Y - Size.Y);
		DHCombatDraw::Bar(Canvas, At, Size, F->Vitals->GetFraction(), 0.9f);
		const FString Words = FString::Printf(TEXT("%d / %d%s%s"), FMath::CeilToInt(F->Vitals->Health), FMath::RoundToInt(F->Vitals->MaxHealth),
			F->Vitals->bInvulnerable ? TEXT("  unhurt") : TEXT(""), F->bAIEnabled ? TEXT("") : TEXT("  still"));
		FCanvasTextItem T(FVector2D(S.X, At.Y - 17.f * Scale), FText::FromString(Words), GEngine->GetSmallFont(), DHCombatDraw::Paper(0.95f));
		T.Scale = FVector2D(Scale);
		T.bCentreX = true;
		T.EnableShadow(DHCombatDraw::Ink(0.85f));
		Canvas->DrawItem(T);
	}
}
