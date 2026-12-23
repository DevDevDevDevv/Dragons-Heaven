#include "DHBoutique.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "DHAvocet.h"
#include "DHBelongings.h"
#include "DHCityData.h"
#include "DHCombatDraw.h"
#include "DHCoverComponent.h"
#include "DHKeys.h"
#include "DHMapSubsystem.h"
#include "DHProgress.h"
#include "DHRestComponent.h"
#include "DHSky.h"
#include "DHTitleSubsystem.h"
#include "DHWardrobe.h"
#include "DHWatchSubsystem.h"
#include "Engine/Canvas.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "SDHBoutique.h"

#define LOCTEXT_NAMESPACE "DHBoutique"

namespace DHBoutiqueNames
{
	const FName Desk(TEXT("clothes_desk")), Stand(TEXT("clothes_stand"));
	constexpr float Dark = 0.28f;
}

UDHBoutiqueSubsystem* UDHBoutiqueSubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHBoutiqueSubsystem>() : nullptr;
}

void UDHBoutiqueSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	HudHandle = AHUD::OnHUDPostRender.AddUObject(this, &UDHBoutiqueSubsystem::OnHud);
}

void UDHBoutiqueSubsystem::Deinitialize()
{
	AHUD::OnHUDPostRender.Remove(HudHandle);
	View = nullptr;
	Super::Deinitialize();
}

APlayerController* UDHBoutiqueSubsystem::Player() const { return GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr; }
ADHAvocet* UDHBoutiqueSubsystem::Her() const { return Player() ? Cast<ADHAvocet>(Player()->GetPawn()) : nullptr; }

// ---------------------------------------------------------------------------------------------- buying
FText UDHBoutiqueSubsystem::WhyNotBuy(FName Garment) const
{
	const FDHGarmentDef* G = FDHClothingBook::Get().Find(Garment);
	const UDHWardrobe* Hers = UDHWardrobe::Get(this);
	const UDHPlayerProgress* Me = UDHPlayerProgress::Get(this);
	if (!G || !Hers || !Me || G->bStart)
	{
		return LOCTEXT("NotSold", "It is not for sale.");
	}
	if (Hers->Owns(Garment))
	{
		return LOCTEXT("Have", "It is yours already.");
	}
	return Me->GetMarks() < G->Marks ? FText::Format(LOCTEXT("Short", "You are {0} marks short."), G->Marks - Me->GetMarks()) : FText::GetEmpty();
}

bool UDHBoutiqueSubsystem::Buy(FName Garment, int32 Tint, bool bWear)
{
	const FDHGarmentDef* G = FDHClothingBook::Get().Find(Garment);
	UDHWardrobe* Hers = UDHWardrobe::Get(this);
	if (!WhyNotBuy(Garment).IsEmpty() || !UDHPlayerProgress::Get(this)->Pay(G->Marks))
	{
		return false;
	}
	if (!Hers->Give(Garment))
	{
		UDHPlayerProgress::Get(this)->Earn(G->Marks, 0);		// nothing was handed over: the money goes back
		return false;
	}
	Hers->Dye(Garment, Tint);
	if (bWear)
	{
		Hers->Wear(Garment, Tint);
	}
	return true;
}

// ---------------------------------------------------------------------------------------------- the shop
void UDHBoutiqueSubsystem::Reach()
{
	Prompt = About = FText::GetEmpty();
	Desk = NAME_None;
	const ADHAvocet* A = Her();
	const UDHMapSubsystem* Map = UDHMapSubsystem::Get(GetWorld());
	const UDHCityData* City = Map ? Map->GetCity() : nullptr;
	if (!A || !City || Stage || UDHWatchSubsystem::IsOpen(GetWorld()))
	{
		return;
	}
	const FVector Feet = A->GetActorLocation() - FVector(0, 0, 88.f);
	for (const FDHCityMark& M : City->Marks)
	{
		const bool bDesk = M.Name == DHBoutiqueNames::Desk;
		if ((!bDesk && M.Name != DHBoutiqueNames::Stand) || FVector::Dist2D(M.At, Feet) > (bDesk ? 190.f : 140.f) || FMath::Abs(M.At.Z - Feet.Z) > 150.f)
		{
			continue;
		}
		Desk = M.Name;
		About = LOCTEXT("House", "House of Cloth");
		const UDHSkySubsystem* Sky = UDHSkySubsystem::Get(this);
		Prompt = Sky && !Sky->IsOpen(DHBoutiqueNames::Desk) ? LOCTEXT("Shut", "The shop is closed. Read the note") : bDesk ? LOCTEXT("See", "See what there is to wear") : LOCTEXT("Mirror", "Stand before the mirrors");
		return;
	}
}

bool UDHBoutiqueSubsystem::HandleUseKey()
{
	if (Desk.IsNone())
	{
		return false;
	}
	const UDHSkySubsystem* Sky = UDHSkySubsystem::Get(this);
	if (Sky && !Sky->IsOpen(DHBoutiqueNames::Desk))
	{
		const int32 Opens = FMath::RoundToInt(Sky->OpensAt(DHBoutiqueNames::Desk) * 60.f);
		UDHSaveSubsystem::Tell(this, FText::Format(LOCTEXT("ShutNote", "\"Open again at {0}. Whoever left a glove here: it is in the drawer.\""), FText::FromString(FString::Printf(TEXT("%d:%02d"), Opens / 60, Opens % 60))));
		return true;
	}
	return OpenShop(Desk == DHBoutiqueNames::Stand);
}

bool UDHBoutiqueSubsystem::OpenShop(bool bOwn)
{
	ADHAvocet* A = Her();
	APlayerController* PC = Player();
	if (!A || Stage || UDHWatchSubsystem::IsOpen(GetWorld()) || !PC->PlayerCameraManager)
	{
		return false;
	}
	bOwnFirst = bOwn;
	Before = A->GetActorTransform();
	Stage = 1;
	StageLeft = DHBoutiqueNames::Dark;
	A->GetCharacterMovement()->StopMovementImmediately();
	A->DisableInput(PC);
	PC->PlayerCameraManager->StartCameraFade(0.f, 1.f, DHBoutiqueNames::Dark, FLinearColor(0.02f, 0.012f, 0.006f), false, true);
	return true;
}

void UDHBoutiqueSubsystem::Settle()
{
	// it is dark: she goes to the step before the mirrors, and the sheet comes out
	ADHAvocet* A = Her();
	APlayerController* PC = Player();
	UDHWatchSubsystem* Watch = UDHWatchSubsystem::Get(this);
	const UDHMapSubsystem* Map = UDHMapSubsystem::Get(GetWorld());
	const UDHCityData* City = Map ? Map->GetCity() : nullptr;
	const FDHCityMark* M = City ? City->Marks.FindByPredicate([](const FDHCityMark& Q) { return Q.Name == DHBoutiqueNames::Stand; }) : nullptr;
	Stage = 0;
	if (PC)
	{
		PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, 0.35f, FLinearColor(0.02f, 0.012f, 0.006f), false, false);
	}
	if (!A || !Watch)
	{
		return;
	}
	A->EnableInput(PC);
	if (M && FVector::Dist(M->At, A->GetActorLocation()) < 4000.f)
	{
		A->SetActorLocationAndRotation(M->At + FVector(0, 0, A->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 2.f), FRotator(0, M->Yaw, 0), false, nullptr, ETeleportType::TeleportPhysics);
	}
	Watch->OpenSheet(SNew(DHUi::SDHBoutique).Owner(this).Own(bOwnFirst));
	if (Watch->IsSheetOpen())
	{
		Stage = 2;
		BeginLook();
	}
	else
	{
		A->SetActorTransform(Before, false, nullptr, ETeleportType::TeleportPhysics);
	}
}

// ---------------------------------------------------------------------------------------------- the view of herself
float UDHBoutiqueSubsystem::Room(const ADHAvocet* A, float Yaw, float Want) const
{
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHLook), false, A);
	const FVector From = A->GetActorLocation() + FVector(0, 0, 10.f);
	FHitResult H;
	return GetWorld()->SweepSingleByChannel(H, From, From + FRotator(0, Yaw, 0).Vector() * Want, FQuat::Identity, ECC_Camera, FCollisionShape::MakeSphere(16.f), Q) ? FMath::Max(H.Distance, 60.f) : Want;
}

bool UDHBoutiqueSubsystem::BeginLook()
{
	ADHAvocet* A = Her();
	APlayerController* PC = Player();
	if (bLook)
	{
		return true;
	}
	if (!A || A->IsHidden() || A->GetDragon() || !A->GetCharacterMovement()->IsMovingOnGround())
	{
		return false;
	}
	bTurnsHer = !A->Rest->IsResting() && !A->Cover->IsIn();
	// before her if there is room; otherwise wherever there is most of it, and she turns to face it
	Side = A->GetActorRotation().Yaw;
	float Best = Room(A, Side, 420.f);
	for (int32 I = 1; I < 8 && Best < 380.f && bTurnsHer; ++I)
	{
		const float Yaw = A->GetActorRotation().Yaw + 45.f * (I % 2 ? (I + 1) / 2 : -I / 2), R = Room(A, Yaw, 420.f);
		if (R > Best + 40.f)
		{
			Best = R;
			Side = Yaw;
		}
	}
	WantYaw = Side;
	Near = WantNear = 0.f;
	if (!View)
	{
		FActorSpawnParameters Spawn;
		Spawn.ObjectFlags |= RF_Transient;
		View = GetWorld()->SpawnActor<ACameraActor>(Spawn);
		View->GetCameraComponent()->SetConstraintAspectRatio(false);
	}
	View->GetCameraComponent()->PostProcessSettings = A->Camera->PostProcessSettings;
	View->GetCameraComponent()->PostProcessBlendWeight = A->Camera->PostProcessBlendWeight;
	bLook = true;
	Place(0.f, true);
	PC->SetViewTargetWithBlend(View, Stage == 2 ? 0.f : 0.45f, VTBlend_EaseInOut, 2.4f);
	return true;
}

void UDHBoutiqueSubsystem::EndLook()
{
	if (!bLook)
	{
		return;
	}
	bLook = false;
	if (UDHWardrobe* Hers = UDHWardrobe::Get(this))
	{
		Hers->EndTry();
	}
	APlayerController* PC = Player();
	if (PC && PC->GetPawn() && PC->GetViewTarget() == View)
	{
		PC->SetViewTargetWithBlend(PC->GetPawn(), Stage == 2 ? 0.f : 0.4f, VTBlend_EaseInOut, 2.4f);
	}
}

void UDHBoutiqueSubsystem::TurnLook(float Degrees) { (bTurnsHer ? WantYaw : Side) += Degrees; }

void UDHBoutiqueSubsystem::Place(float Dt, bool bAtOnce)
{
	ADHAvocet* A = Her();
	const UGameViewportClient* V = GetWorld()->GetGameViewport();
	if (!A || !View || !V)
	{
		return;
	}
	if (bTurnsHer)
	{
		const float Yaw = A->GetActorRotation().Yaw;
		A->SetActorRotation(FRotator(0, bAtOnce && Stage == 2 ? WantYaw : Yaw + FMath::FInterpTo(0.f, FMath::FindDeltaAngleDegrees(Yaw, WantYaw), Dt, 9.f), 0));
	}
	Near = bAtOnce ? WantNear : FMath::FInterpTo(Near, WantNear, Dt, 6.f);
	// The figure stands in the middle of what the sheet leaves free. The view looks straight ahead and stands aside for it: turned towards her
	// she would be drawn askew at the edge of the picture.
	constexpr float Fov = 48.f;
	FVector2D Size(1600.0, 900.0);
	V->GetViewportSize(Size);
	const float Wide = FMath::Tan(FMath::DegreesToRadians(Fov * 0.5f)), High = Wide * Size.Y / FMath::Max(Size.X, 1.0);
	const float K = FMath::Min(Size.X / WindowW, Size.Y / WindowH), Free = Size.X - (WindowW - LookEdge) * K;
	const float Aside = 1.f - Free / FMath::Max(Size.X, 1.0);		// from the middle of the picture to hers, in halves of the picture
	const float Body = FMath::Lerp(222.f, 104.f, FMath::Abs(Near)), Want = Body * 0.5f / High;
	const float R = Room(A, Side, Want + 20.f) - 20.f;
	Far = bAtOnce ? FMath::Min(Want, R) : FMath::FInterpTo(Far, FMath::Min(Want, R), Dt, 8.f);
	const float Feet = A->GetActorLocation().Z - A->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const float Middle = Near >= 0.f ? FMath::Lerp(92.f, 142.f, Near) : FMath::Lerp(92.f, 46.f, -Near);
	const FRotator Back(0, Side + 180.f, 0);
	FVector At = A->GetActorLocation() + FRotator(0, Side, 0).Vector() * Far + FRotationMatrix(Back).GetUnitAxis(EAxis::Y) * (Far * Wide * Aside);
	At.Z = Feet + Middle;
	// a wall may stand where the view would stand aside to: then it keeps this side of it
	FHitResult H;
	const FVector Straight(A->GetActorLocation().X + FRotator(0, Side, 0).Vector().X * Far, A->GetActorLocation().Y + FRotator(0, Side, 0).Vector().Y * Far, At.Z);
	if (GetWorld()->SweepSingleByChannel(H, Straight, At, FQuat::Identity, ECC_Camera, FCollisionShape::MakeSphere(12.f), FCollisionQueryParams(SCENE_QUERY_STAT(DHLookAside), false, A)))
	{
		At = H.Location;
	}
	// what is missing to the side is made up for by turning
	const FVector To = A->GetActorLocation() - At;
	const float Off = FMath::RadiansToDegrees(FMath::Atan2(FVector::DotProduct(To, FRotationMatrix(Back).GetUnitAxis(EAxis::Y)), FMath::Max(FVector::DotProduct(To, Back.Vector()), 1.0)));
	const FRotator Look(0, Back.Yaw + Off + FMath::RadiansToDegrees(FMath::Atan(Wide * Aside)), 0);
	View->SetActorLocationAndRotation(At, Look);
	View->GetCameraComponent()->SetFieldOfView(Fov);
}

// ---------------------------------------------------------------------------------------------- every frame
void UDHBoutiqueSubsystem::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const UDHWatchSubsystem* Watch = UDHWatchSubsystem::Get(this);
	if (Stage == 1)
	{
		StageLeft -= DeltaSeconds;
		if (StageLeft <= 0.f)
		{
			Settle();
		}
	}
	else if (Stage == 2 && (!Watch || !Watch->IsSheetOpen()))
	{
		// she leaves the mirrors for where she stood
		ADHAvocet* A = Her();
		EndLook();
		Stage = 0;
		if (A)
		{
			A->SetActorTransform(Before, false, nullptr, ETeleportType::TeleportPhysics);
			Player()->SetControlRotation(FRotator(-8.f, Before.Rotator().Yaw, 0));
			Player()->PlayerCameraManager->StartCameraFade(1.f, 0.f, 0.4f, FLinearColor(0.02f, 0.012f, 0.006f), false, false);
		}
	}
	if (bLook)
	{
		if (!Her() || !Watch || (!Watch->IsWatchOpen() && !Watch->IsSheetOpen()))
		{
			EndLook();
		}
		else
		{
			Place(DeltaSeconds, false);
		}
	}
	if (!UDHTitleSubsystem::IsUp(GetWorld()))
	{
		Reach();
	}
}

void UDHBoutiqueSubsystem::OnHud(AHUD* Hud, UCanvas* Canvas)
{
	if (Hud && Canvas && Hud->GetWorld() == GetWorld() && HasPrompt() && !UDHTitleSubsystem::Covers(GetWorld()))
	{
		DHCombatDraw::Prompt(Canvas, FDHKeys::Label(EDHAct::Use), Prompt, About);
	}
}

FString UDHBoutiqueSubsystem::Report() const
{
	const UDHWardrobe* Hers = UDHWardrobe::Get(this);
	const ADHAvocet* A = Her();
	FString Worn;
	for (const FName N : Hers ? Hers->WornAll() : TArray<FName>())
	{
		Worn += N.ToString() + TEXT(" ");
	}
	return FString::Printf(TEXT("stage %d look %d far %.0f side %.0f desk %s prompt '%s' tried %s worn %sat %s"), Stage, bLook ? 1 : 0, Far, Side, *Desk.ToString(), *Prompt.ToString(), Hers ? *Hers->Tried().ToString() : TEXT("-"), *Worn, A ? *A->GetActorLocation().ToCompactString() : TEXT("-"));
}

#undef LOCTEXT_NAMESPACE
