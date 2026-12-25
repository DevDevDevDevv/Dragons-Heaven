#include "DHGunsmith.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DHArsenal.h"
#include "DHAvocet.h"
#include "DHCityData.h"
#include "DHInteract.h"
#include "DHMapSubsystem.h"
#include "DHProgress.h"
#include "DHSky.h"
#include "DHWatchSubsystem.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "SDHGunsmith.h"

#define LOCTEXT_NAMESPACE "DHGunsmith"

namespace DHGunsmithNames
{
	static const FName Desk(TEXT("arms_desk")), Step(TEXT("arms_stand"));
	static constexpr float Fov = 44.f;

	static const FDHCityMark* Mark(const UObject* Context, FName Name)
	{
		const UDHMapSubsystem* Map = UDHMapSubsystem::Get(Context->GetWorld());
		const UDHCityData* City = Map ? Map->GetCity() : nullptr;
		return City ? City->Mark(Name) : nullptr;
	}
}

UDHGunsmithSubsystem* UDHGunsmithSubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHGunsmithSubsystem>() : nullptr;
}

APlayerController* UDHGunsmithSubsystem::Player() const { return GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr; }
ADHAvocet* UDHGunsmithSubsystem::Her() const { return Player() ? Cast<ADHAvocet>(Player()->GetPawn()) : nullptr; }

void UDHGunsmithSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	UDHInteractSubsystem* Keys = UDHInteractSubsystem::Get(this);
	if (!Keys)
	{
		return;
	}
	Keys->Ask(this, [this](const ADHAvocet&, const FVector& Feet, TArray<FDHUse>& Uses)
	{
		const FDHCityMark* M = bUp ? nullptr : DHGunsmithNames::Mark(this, DHGunsmithNames::Desk);
		if (!M || FVector::DistSquared2D(M->At, Feet) > FMath::Square(400.0))
		{
			return;
		}
		const UDHSkySubsystem* Sky = UDHSkySubsystem::Get(this);
		FDHUse U;
		U.At = M->At;
		U.Reach = 190.f;
		U.Height = 150.f;
		U.Rank = 1;
		U.What = Sky && !Sky->IsOpen(DHGunsmithNames::Desk) ? LOCTEXT("Shut", "The shop is closed. Read the note") : LOCTEXT("See", "Ask the gunsmith what there is");
		U.About = LOCTEXT("House", "The Gunsmith's");
		U.Do = [this] { return UseDesk(); };
		Uses.Add(U);
	});
}

void UDHGunsmithSubsystem::Deinitialize()
{
	if (UDHInteractSubsystem* Keys = UDHInteractSubsystem::Get(this))
	{
		Keys->Forget(this);
	}
	View = nullptr;
	Stand = nullptr;
	Super::Deinitialize();
}

bool UDHGunsmithSubsystem::UseDesk()
{
	const UDHSkySubsystem* Sky = UDHSkySubsystem::Get(this);
	if (Sky && !Sky->IsOpen(DHGunsmithNames::Desk))
	{
		const int32 Opens = FMath::RoundToInt(Sky->OpensAt(DHGunsmithNames::Desk) * 60.f);
		UDHSaveSubsystem::Tell(this, FText::Format(LOCTEXT("ShutNote", "\"Open again at {0}. Whoever knocks at night had better knock politely.\""), FText::FromString(FString::Printf(TEXT("%d:%02d"), Opens / 60, Opens % 60))));
		return true;
	}
	return OpenShop();
}

bool UDHGunsmithSubsystem::OpenShop()
{
	ADHAvocet* A = Her();
	APlayerController* PC = Player();
	UDHWatchSubsystem* Watch = UDHWatchSubsystem::Get(this);
	if (!A || bUp || !Watch || UDHWatchSubsystem::IsOpen(GetWorld()) || A->IsHidden())
	{
		return false;
	}
	if (const FDHCityMark* M = DHGunsmithNames::Mark(this, DHGunsmithNames::Step); M && FVector::Dist(M->At, A->GetActorLocation()) < 3000.f)
	{
		Middle = M->At + FVector(0, 0, 26.f);
		Out = M->Yaw;
	}
	else
	{
		// no step is near: it lies in the air before her, the view between the two
		Middle = A->GetActorLocation() + A->GetActorForwardVector() * 330.f + FVector(0, 0, 45.f);
		Out = A->GetActorRotation().Yaw + 180.f;
	}
	A->GetCharacterMovement()->StopMovementImmediately();
	FActorSpawnParameters Spawn;
	Spawn.ObjectFlags |= RF_Transient;
	Spawn.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	if (!View)
	{
		View = GetWorld()->SpawnActor<ACameraActor>(Spawn);
		View->GetCameraComponent()->SetConstraintAspectRatio(false);
	}
	if (!Stand)
	{
		Stand = GetWorld()->SpawnActor<AActor>(Spawn);
		Spin = NewObject<USceneComponent>(Stand);
		Spin->SetMobility(EComponentMobility::Movable);
		Stand->SetRootComponent(Spin);
		Spin->RegisterComponent();
	}
	View->GetCameraComponent()->PostProcessSettings = A->Camera->PostProcessSettings;
	View->GetCameraComponent()->PostProcessBlendWeight = A->Camera->PostProcessBlendWeight;
	Shown = NAME_None;
	Near = WantNear = 0.f;
	Watch->OpenSheet(SNew(DHUi::SDHGunsmith).Owner(this));
	if (!Watch->IsSheetOpen())
	{
		return false;
	}
	bUp = true;
	Stand->SetActorHiddenInGame(false);
	Place(0.f, true);
	PC->SetViewTargetWithBlend(View, 0.65f, VTBlend_EaseInOut, 2.4f);
	return true;
}

void UDHGunsmithSubsystem::Leave()
{
	bUp = false;
	Shown = NAME_None;
	if (Stand)
	{
		Stand->SetActorHiddenInGame(true);
	}
	APlayerController* PC = Player();
	if (PC && PC->GetPawn() && PC->GetViewTarget() == View)
	{
		PC->SetViewTargetWithBlend(PC->GetPawn(), 0.55f, VTBlend_EaseInOut, 2.4f);
	}
}

void UDHGunsmithSubsystem::Show(FName Weapon)
{
	const UDHArsenal* All = UDHArsenal::Get(this);
	const UDHWeaponData* W = All ? All->Find(Weapon) : nullptr;
	if (!Stand || !W || Weapon == Shown)
	{
		return;
	}
	Shown = Weapon;
	TArray<UStaticMeshComponent*> Old;
	Stand->GetComponents(Old);
	for (UStaticMeshComponent* C : Old)
	{
		C->DestroyComponent();
	}
	FBox Whole(ForceInit);
	const auto Add = [&](UStaticMesh* Mesh, USceneComponent* On, const FTransform& At, const FTransform& Under) -> UStaticMeshComponent*
	{
		if (!Mesh)
		{
			return nullptr;
		}
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Stand);
		C->SetMobility(EComponentMobility::Movable);
		C->SetStaticMesh(Mesh);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetRenderCustomDepth(true);
		C->SetCustomDepthStencilValue(2);
		C->SetupAttachment(On);
		C->SetRelativeTransform(At);
		C->RegisterComponent();
		Whole += Mesh->GetBoundingBox().TransformBy(At * Under);
		return C;
	};
	const FTransform None = FTransform::Identity;
	UStaticMeshComponent* Body = Add(W->Mesh, Spin, None, None);
	if (!Body)
	{
		return;
	}
	Add(W->BarrelMesh, Body, W->Barrel, None);
	TArray<UStaticMeshComponent*> Parts;
	TArray<FTransform> Places;
	for (const FDHGunPiece& P : W->Pieces)
	{
		const bool bOn = Parts.IsValidIndex(P.On) && Parts[P.On];
		const FTransform Under = bOn ? Places[P.On] : None;
		Parts.Add(Add(P.Mesh, bOn ? Parts[P.On] : Body, P.At, Under));
		Places.Add(P.At * Under);
	}
	if (W->ShellMesh && !W->BarrelMesh)
	{
		const bool bOn = Parts.IsValidIndex(W->ShellOn) && Parts[W->ShellOn];
		Add(W->ShellMesh, bOn ? Parts[W->ShellOn] : Body, W->Chamber, bOn ? Places[W->ShellOn] : None);
	}
	// a gun lies with its bore level, a staff on its side; both a little raised at the far end
	const FVector Size = Whole.GetSize();
	const bool bStaff = !W->bGun && !W->bThrown;
	const FQuat Lie = W->bGun ? FRotator(7.f, 0, 0).Quaternion() * W->Muzzle.GetRotation().Inverse() : bStaff ? FRotator(-78.f, 0, 0).Quaternion() : FQuat::Identity;
	Body->SetRelativeTransform(FTransform(Lie, -Lie.RotateVector(Whole.GetCenter())));
	const FBox Lies = FBox(-Size * 0.5f, Size * 0.5f).TransformBy(FTransform(Lie));
	Long = FMath::Max3(Lies.GetSize().X, Lies.GetSize().Y, 1.0);
	High = Lies.GetSize().Z;
	Swing = 1.f;
	Rested = 0.f;
	Yaw = WantYaw = 0.f;
	Tilt = WantTilt = 0.f;
	WantNear = 0.f;
	Place(0.f, false);
}

void UDHGunsmithSubsystem::Turn(float Degrees, float Up)
{
	WantYaw += Degrees;
	WantTilt = FMath::Clamp(WantTilt + Up, -50.f, 50.f);
	Rested = 0.f;
}

void UDHGunsmithSubsystem::Place(float Dt, bool bAtOnce)
{
	const UGameViewportClient* V = GetWorld()->GetGameViewport();
	if (!View || !Stand || !V)
	{
		return;
	}
	Rested += Dt;
	Swing = FMath::FInterpTo(Swing, 0.f, Dt, 6.f);
	Yaw = FMath::FInterpTo(Yaw, WantYaw, Dt, 10.f);
	Tilt = FMath::FInterpTo(Tilt, WantTilt, Dt, 10.f);
	Near = bAtOnce ? WantNear : FMath::FInterpTo(Near, WantNear, Dt, 6.f);
	// left alone it sways a little, so that the light runs along it
	const float Sway = Rested > 1.2f ? 9.f * FMath::Sin((Rested - 1.2f) * 0.6f) : 0.f;
	// its muzzle to the left of the picture, away from the sheet
	Stand->SetActorLocationAndRotation(Middle, FRotator(0, Out + 90.f + 14.f + Yaw + Sway + Swing * 70.f, 0).Quaternion() * FRotator(0, 0, Tilt).Quaternion());
	FVector2D Size(1600.0, 900.0);
	V->GetViewportSize(Size);
	float Wide = FMath::Tan(FMath::DegreesToRadians(DHGunsmithNames::Fov * 0.5f));
	const float K = FMath::Min(Size.X / WindowW, Size.Y / WindowH), Share = 1.f - (WindowW - SheetEdge) * K / FMath::Max(Size.X, 1.0);
	const float Aspect = Size.Y / FMath::Max(Size.X, 1.0), Fill = FMath::Lerp(0.80f, 1.5f, Near);
	const float Room = FMath::Max(Long * 0.5f / (Wide * Share * Fill), High * 0.5f / (Wide * Aspect * 0.62f * FMath::Lerp(1.f, 1.8f, Near)));
	const float Want = FMath::Max(Room, 45.f);
	const FVector Into = FRotator(0, Out, 0).Vector();
	FHitResult H;
	const bool bWall = GetWorld()->SweepSingleByChannel(H, Middle + Into * 20.f, Middle + Into * (Want + 20.f), FQuat::Identity, ECC_Camera, FCollisionShape::MakeSphere(10.f), FCollisionQueryParams(SCENE_QUERY_STAT(DHGunsmith), false, Her()));
	const float May = bWall ? FMath::Max(H.Distance, 40.f) : Want;
	Far = bAtOnce ? May : FMath::FInterpTo(Far, May, Dt, 9.f);
	if (bWall)
	{
		Wide *= FMath::Clamp(Want / May, 1.f, 1.6f);		// no room to stand back: the view takes in more instead
	}
	const FRotator Back(0, Out + 180.f, 0);
	View->SetActorLocationAndRotation(Middle + Into * Far + FRotationMatrix(Back).GetUnitAxis(EAxis::Y) * (Far * Wide * (1.f - Share)), Back);
	View->GetCameraComponent()->SetFieldOfView(FMath::RadiansToDegrees(2.f * FMath::Atan(Wide)));
}

void UDHGunsmithSubsystem::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bUp)
	{
		return;
	}
	const UDHWatchSubsystem* Watch = UDHWatchSubsystem::Get(this);
	if (!Watch || !Watch->IsSheetOpen() || !Her())
	{
		Leave();
		return;
	}
	Place(DeltaSeconds, false);
}

FString UDHGunsmithSubsystem::Report() const
{
	return FString::Printf(TEXT("open %d shows %s long %.0f far %.0f"), bUp ? 1 : 0, *Shown.ToString(), Long, Far);
}

#undef LOCTEXT_NAMESPACE
