#include "DHStreets.h"

#include "CanvasItem.h"
#include "Components/PrimitiveComponent.h"
#include "DHBoutique.h"
#include "DHCityData.h"
#include "DHCombatDraw.h"
#include "DHCrowdSubsystem.h"
#include "DHHoverVehicle.h"
#include "DHKeys.h"
#include "DHMapSubsystem.h"
#include "DHMech.h"
#include "DHMechSubsystem.h"
#include "DHMissions.h"
#include "DHSpeeder.h"
#include "DHTitleSubsystem.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"

#define LOCTEXT_NAMESPACE "DHStreets"

namespace DHStreets
{
	/** How far past the line somebody can be who came riding: further in, they have not come through the gate, and are set down. */
	constexpr double Slip = 2500.0;

	static const UDHMechSubsystem* Walkers(const UObject* Context)
	{
		const UWorld* W = Context ? Context->GetWorld() : nullptr;
		return W ? W->GetSubsystem<UDHMechSubsystem>() : nullptr;
	}

	static bool IsMachine(const AActor* A)
	{
		const UDHMechSubsystem* M = Walkers(A);
		return A && (A->IsA<ADHMech>() || A->IsA<ADHHoverVehicle>() || (M && M->IsWalker(Cast<APawn>(A))));
	}

	/** Distance from the middle of the city; far away when there is none. */
	static double Away(const UObject* Context, const FVector& At)
	{
		const UDHMapSubsystem* Map = UDHMapSubsystem::Get(Context ? Context->GetWorld() : nullptr);
		const UDHCityData* City = Map ? Map->GetCity() : nullptr;
		return City ? FVector2D::Distance(FVector2D(At), City->Center) : 1.0e9;
	}
}

bool UDHStreetsSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UDHStreetsSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	HudHandle = AHUD::OnHUDPostRender.AddUObject(this, &UDHStreetsSubsystem::OnHud);
}

void UDHStreetsSubsystem::Deinitialize()
{
	AHUD::OnHUDPostRender.Remove(HudHandle);
	Super::Deinitialize();
}

bool UDHStreetsSubsystem::ForbidsAt(const UObject* Context, const UClass* Machine, const FVector& At)
{
	// a hand's breadth inside the line on which riders are held: whoever climbs down there can climb up again
	return Machine && !Machine->IsChildOf<ADHSpeeder>() && DHStreets::Away(Context, At) < Reach - 100.0;
}

bool UDHStreetsSubsystem::Forbids(const AActor* Machine)
{
	return DHStreets::IsMachine(Machine) && ForbidsAt(Machine, Machine->GetClass(), Machine->GetActorLocation());
}

void UDHStreetsSubsystem::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Held = FMath::Max(Held - DeltaSeconds, 0.f);
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	APawn* Ride = PC ? PC->GetPawn() : nullptr;
	if (!Ride || Ride->IsA<ADHSpeeder>() || !DHStreets::IsMachine(Ride))
	{
		Held = 0.f;
		return;
	}
	const FVector At = Ride->GetActorLocation();
	const double Away = DHStreets::Away(this, At), Room = Away - Reach;
	if (Room > 1500.0)
	{
		return;
	}
	if (Room < -DHStreets::Slip)
	{
		// already in the middle of the streets, however that came about
		if (ADHMech* M = Cast<ADHMech>(Ride))
		{
			M->Leave();
		}
		else if (ADHHoverVehicle* V = Cast<ADHHoverVehicle>(Ride))
		{
			V->Leave();
		}
		else if (UDHMechSubsystem* W = GetWorld()->GetSubsystem<UDHMechSubsystem>())
		{
			W->ClimbOut();
		}
		return;
	}
	// it comes to a stop on the line, softly
	const FVector2D Middle = UDHMapSubsystem::Get(GetWorld())->GetCity()->Center;
	const FVector Out = FVector(FVector2D(At) - Middle, 0.0).GetSafeNormal();
	const double Most = FMath::Max(Room, 0.0) * 1.8;
	const auto Slowed = [&](const FVector& V) { const double In = -(V | Out); return In > Most ? V + Out * (In - Most) : V; };
	if (ACharacter* C = Cast<ACharacter>(Ride))
	{
		C->GetCharacterMovement()->Velocity = Slowed(C->GetCharacterMovement()->Velocity);
	}
	else if (UPrimitiveComponent* Body = Cast<UPrimitiveComponent>(Ride->GetRootComponent()); Body && Body->IsSimulatingPhysics())
	{
		Body->SetPhysicsLinearVelocity(Slowed(Body->GetPhysicsLinearVelocity()));
	}
	if (Room < 0.0)
	{
		Ride->SetActorLocation(At - Out * FMath::Max(Room, -400.0 * DeltaSeconds - 60.0), true, nullptr, ETeleportType::TeleportPhysics);
	}
	if (Room < 500.0)
	{
		Held = 1.2f;
	}
}

FText UDHStreetsSubsystem::Parked(const APawn* Me) const
{
	const UDHBoutiqueSubsystem* Shop = UDHBoutiqueSubsystem::Get(this);
	const UDHMissionSubsystem* Work = UDHMissionSubsystem::Get(this);
	const UDHCrowdSubsystem* Crowd = GetWorld()->GetSubsystem<UDHCrowdSubsystem>();
	if (DHStreets::Away(this, Me->GetActorLocation()) > Reach + 1000.0 || (Shop && Shop->HasPrompt()) || (Work && Work->HasPrompt()) || (Crowd && (Crowd->IsTalking() || Crowd->GetInReach() >= 0)))
	{
		return FText::GetEmpty();
	}
	const auto Near = [Me](const AActor* A, double Extra) { return FVector::DistSquared2D(A->GetActorLocation(), Me->GetActorLocation()) < FMath::Square(Extra); };
	FText Name;
	for (TActorIterator<APawn> It(GetWorld()); It; ++It)
	{
		if (*It == Me || It->GetController())
		{
			continue;
		}
		if (const ADHSpeeder* S = Cast<ADHSpeeder>(*It); S && !S->IsWrecked() && Near(S, S->BoardDistance))
		{
			return FText::GetEmpty();		// this one can be ridden, and says so
		}
		if (const ADHMech* M = Cast<ADHMech>(*It); M && !M->IsWrecked() && !M->bAIEnabled && !M->bArriving && Near(M, M->BoardDistance) && Forbids(M))
		{
			Name = M->DisplayName;
		}
		else if (const ADHHoverVehicle* V = Cast<ADHHoverVehicle>(*It); V && !V->IsWrecked() && !V->bAIEnabled && !V->IsArriving() && Near(V, V->BoardDistance) && Forbids(V))
		{
			Name = V->DisplayName;
		}
		else if (const UDHMechSubsystem* W = DHStreets::Walkers(this); W && W->IsWalker(*It) && Near(*It, It->GetSimpleCollisionRadius() + W->BoardReach) && Forbids(*It))
		{
			Name = W->MechName;
		}
	}
	return Name;
}

void UDHStreetsSubsystem::OnHud(AHUD* Hud, UCanvas* Canvas)
{
	if (!Hud || !Canvas || Hud->GetWorld() != GetWorld() || UDHTitleSubsystem::Covers(GetWorld()))
	{
		return;
	}
	const APlayerController* PC = Hud->GetOwningPlayerController();
	const APawn* Me = PC ? PC->GetPawn() : nullptr;
	if (!Me || PC != GetWorld()->GetFirstPlayerController())
	{
		return;
	}
	FText Words;
	if (Held > 0.f)
	{
		Words = FText::Format(LOCTEXT("Held", "Only speeders may ride in the city.   {0}   Climb down"), FDHKeys::Label(EDHAct::Use));
	}
	else if (!DHStreets::IsMachine(Me))
	{
		const FText Name = Parked(Me);
		if (!Name.IsEmpty())
		{
			Words = FText::Format(LOCTEXT("Parked", "The {0} stays parked inside the city"), Name);
		}
	}
	if (Words.IsEmpty())
	{
		return;
	}
	const float Scale = Canvas->SizeY / 900.f;
	FCanvasTextItem T(FVector2D(Canvas->SizeX * 0.5f, Canvas->SizeY * (Held > 0.f ? 0.78f : 0.86f)), Words, GEngine->GetMediumFont(), DHCombatDraw::Paper(0.95f));
	T.Scale = FVector2D((Held > 0.f ? 1.6f : 1.3f) * Scale);
	T.bCentreX = true;
	T.EnableShadow(DHCombatDraw::Ink(0.8f));
	Canvas->DrawItem(T);
}

#undef LOCTEXT_NAMESPACE
