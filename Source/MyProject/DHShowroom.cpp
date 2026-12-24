#include "DHShowroom.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DHAvocet.h"
#include "DHBoutique.h"
#include "DHCityData.h"
#include "DHFurniture.h"
#include "DHInteract.h"
#include "DHMapSubsystem.h"
#include "DHProgress.h"
#include "DHSky.h"
#include "DHWatchSubsystem.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "SDHFurnishers.h"

#define LOCTEXT_NAMESPACE "DHShowroom"

namespace DHShowroomLocal
{
	const FName Desk(TEXT("furniture_desk")), Stand(TEXT("furniture_stand"));
	constexpr float Fov = 42.f, Down = 11.f;

	/** How it is set up so that it can be seen well: a rug leans back, what hangs on a wall or from a beam is held up. Seen from the step. */
	static FTransform Pose(const FDHFurnitureDef& D, float Yaw)
	{
		const FQuat Turn = FRotator(0, Yaw, 0).Quaternion();
		FQuat Lean = FQuat::Identity;
		float Lift = 0.f;
		if (D.Surface == EDHSurface::Rug)
		{
			// its far end goes up, the front of a piece being -Y
			Lean = FQuat(FVector::XAxisVector, FMath::DegreesToRadians(52.0));
			Lift = 8.f + 0.5f * float(D.Size.Y) * FMath::Sin(FMath::DegreesToRadians(52.f));
		}
		else if (D.Surface == EDHSurface::Wall || D.Surface == EDHSurface::Ceiling)
		{
			Lift = 95.f + 0.5f * float(D.Size.Z);
		}
		const bool bByMiddle = Lift > 0.f;
		const FQuat Q = Turn * Lean;
		const FVector Mid = bByMiddle ? D.Middle : FVector(D.Middle.X, D.Middle.Y, 0.0);
		return FTransform(Q, FVector(0, 0, Lift) - Q.RotateVector(Mid));
	}
}

UDHShowroomSubsystem* UDHShowroomSubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHShowroomSubsystem>() : nullptr;
}

APlayerController* UDHShowroomSubsystem::Player() const { return GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr; }

const FDHCityMark* UDHShowroomSubsystem::Mark(FName Name) const
{
	const UDHMapSubsystem* Map = UDHMapSubsystem::Get(GetWorld());
	const UDHCityData* City = Map ? Map->GetCity() : nullptr;
	return City ? City->Marks.FindByPredicate([Name](const FDHCityMark& M) { return M.Name == Name; }) : nullptr;
}

// ---------------------------------------------------------------------------------------------- the counter
void UDHShowroomSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	UDHInteractSubsystem* Keys = UDHInteractSubsystem::Get(this);
	if (!Keys)
	{
		return;
	}
	Keys->Ask(this, [this](const ADHAvocet&, const FVector& Feet, TArray<FDHUse>& Out)
	{
		const FDHCityMark* M = bUp ? nullptr : Mark(DHShowroomLocal::Desk);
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
		U.What = Sky && !Sky->IsOpen(DHShowroomLocal::Desk) ? LOCTEXT("Shut", "The shop is closed. Read the note") : LOCTEXT("See", "See what the joiner has made");
		U.About = LOCTEXT("House", "The Joiner's House");
		U.Do = [this] { return UseDesk(); };
		Out.Add(U);
	});
}

void UDHShowroomSubsystem::Deinitialize()
{
	if (UDHInteractSubsystem* Keys = UDHInteractSubsystem::Get(this))
	{
		Keys->Forget(this);
	}
	View = nullptr;
	Piece = nullptr;
	Super::Deinitialize();
}

bool UDHShowroomSubsystem::UseDesk()
{
	const UDHSkySubsystem* Sky = UDHSkySubsystem::Get(this);
	if (Sky && !Sky->IsOpen(DHShowroomLocal::Desk))
	{
		const int32 Opens = FMath::RoundToInt(Sky->OpensAt(DHShowroomLocal::Desk) * 60.f);
		UDHSaveSubsystem::Tell(this, FText::Format(LOCTEXT("ShutNote", "\"Open again at {0}. Please do not sleep in the beds.\""), FText::FromString(FString::Printf(TEXT("%d:%02d"), Opens / 60, Opens % 60))));
		return true;
	}
	return OpenShop();
}

bool UDHShowroomSubsystem::OpenShop()
{
	APlayerController* PC = Player();
	ADHAvocet* A = PC ? Cast<ADHAvocet>(PC->GetPawn()) : nullptr;
	UDHWatchSubsystem* Watch = UDHWatchSubsystem::Get(this);
	const FDHCityMark* M = Mark(DHShowroomLocal::Stand);
	if (!A || !M || !Watch || bUp || UDHWatchSubsystem::IsOpen(GetWorld()) || FVector::Dist(M->At, A->GetActorLocation()) > 4000.f)
	{
		return false;
	}
	A->GetCharacterMovement()->StopMovementImmediately();
	Step = FTransform(FRotator(0, M->Yaw, 0), M->At);
	if (!View)
	{
		FActorSpawnParameters Spawn;
		Spawn.ObjectFlags |= RF_Transient;
		View = GetWorld()->SpawnActor<ACameraActor>(Spawn);
		View->GetCameraComponent()->SetConstraintAspectRatio(false);
		View->GetCameraComponent()->SetFieldOfView(DHShowroomLocal::Fov);
	}
	View->GetCameraComponent()->PostProcessSettings = A->Camera->PostProcessSettings;
	View->GetCameraComponent()->PostProcessBlendWeight = A->Camera->PostProcessBlendWeight;
	Turned = WantTurned = 28.f;
	Near = WantNear = 0.f;
	bUp = true;
	Watch->OpenSheet(SNew(DHUi::SDHFurnishers).Owner(this));		// it marks the first piece, which is put on the step
	if (!Watch->IsSheetOpen())
	{
		End();
		return false;
	}
	Place(0.f, true);
	PC->SetViewTargetWithBlend(View, 0.55f, VTBlend_EaseInOut, 2.4f);
	return true;
}

void UDHShowroomSubsystem::End()
{
	bUp = false;
	Show(NAME_None);
	APlayerController* PC = Player();
	if (PC && PC->GetPawn() && PC->GetViewTarget() == View)
	{
		PC->SetViewTargetWithBlend(PC->GetPawn(), 0.45f, VTBlend_EaseInOut, 2.4f);
	}
}

// ---------------------------------------------------------------------------------------------- the step
void UDHShowroomSubsystem::Show(FName Id)
{
	const FDHFurnitureDef* D = bUp ? FDHFurnitureList::Find(Id) : nullptr;
	if (D && Id == Now && Piece)
	{
		return;
	}
	if (Piece)
	{
		Piece->Destroy();
		Piece = nullptr;
	}
	Now = NAME_None;
	if (!D)
	{
		return;
	}
	FActorSpawnParameters Spawn;
	Spawn.ObjectFlags |= RF_Transient;
	Spawn.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Piece = GetWorld()->SpawnActor<ADHFurniture>(ADHFurniture::StaticClass(), Step, Spawn);
	if (!Piece)
	{
		return;
	}
	Piece->Become(*D, NAME_None, FGuid());
	Piece->GetBody()->SetCollisionProfileName(TEXT("NoCollision"));
	Now = Id;
	Turned = WantTurned = D->Surface == EDHSurface::Rug || D->Surface == EDHSurface::Wall ? 16.f : 28.f;
	Rests = 1.2f;
	Grown = 0.f;
	Place(0.f, false);
}

void UDHShowroomSubsystem::TurnPiece(float Degrees)
{
	WantTurned += Degrees;
	Rests = 3.f;
}

void UDHShowroomSubsystem::Place(float Dt, bool bAtOnce)
{
	using namespace DHShowroomLocal;
	const FDHFurnitureDef* D = Piece ? &Piece->Row() : nullptr;
	const UGameViewportClient* V = GetWorld()->GetGameViewport();
	if (!V || !View)
	{
		return;
	}
	float High = 120.f, Radius = 90.f, Foot = 0.f;
	if (D)
	{
		const bool bFlat = D->Surface == EDHSurface::Rug || D->Surface == EDHSurface::Wall;		// has no back worth seeing: it swings instead of going round
		Rests -= Dt;
		if (Rests <= 0.f)
		{
			WantTurned = bFlat ? FMath::FInterpConstantTo(WantTurned, 22.f * FMath::Sin(float(GetWorld()->GetRealTimeSeconds()) * 0.5f), Dt, 14.f) : WantTurned + 13.f * Dt;
		}
		Turned = FMath::FInterpTo(Turned, WantTurned, Dt, 9.f);
		Grown = bAtOnce ? 1.f : FMath::FInterpConstantTo(Grown, 1.f, Dt, 4.5f);
		// the front of a piece is its -Y, and the way out into the room is the X of the step
		const FTransform P = Pose(*D, 90.f + Turned);
		const float Size = FMath::InterpEaseOut(0.86f, 1.f, Grown, 2.5f);
		Piece->SetActorTransform(FTransform(FQuat::Identity, FVector::ZeroVector, FVector(Size)) * P * Step);
		const FBox Box = FBox::BuildAABB(D->Middle, D->Size * 0.5).TransformBy(P);
		Foot = float(Box.Min.Z);
		High = float(Box.Max.Z) - Foot;
		// so far as it reaches while it goes round
		Radius = 0.5f * float(D->Surface == EDHSurface::Rug ? D->Size.X : D->Size.Size2D());
	}
	Near = bAtOnce ? WantNear : FMath::FInterpTo(Near, WantNear, Dt, 6.f);
	// all of it has to lie in what the sheet leaves free of the picture: see UDHBoutiqueSubsystem::Place
	FVector2D Size(1600.0, 900.0);
	V->GetViewportSize(Size);
	const float Wide = FMath::Tan(FMath::DegreesToRadians(Fov * 0.5f)), Tall = Wide * Size.Y / FMath::Max(Size.X, 1.0);
	const float K = FMath::Min(Size.X / UDHBoutiqueSubsystem::WindowW, Size.Y / UDHBoutiqueSubsystem::WindowH);
	const float Free = Size.X - (UDHBoutiqueSubsystem::WindowW - UDHBoutiqueSubsystem::LookEdge) * K, Part = Free / FMath::Max(Size.X, 1.0), Aside = 1.f - Part;
	const float Want = FMath::Max(FMath::Max(Radius / (Wide * Part), (High * 0.5f + Radius * 0.25f) / Tall) * 1.14f, 95.f) * FMath::Lerp(1.f, 0.55f, Near);
	Middle = bAtOnce ? Foot + High * 0.5f : FMath::FInterpTo(Middle, Foot + High * 0.5f, Dt, 7.f);
	const FVector Out = Step.GetUnitAxis(EAxis::X), At = Step.GetLocation() + FVector(0, 0, Middle);
	const FVector Back = (Out * FMath::Cos(FMath::DegreesToRadians(Down)) + FVector(0, 0, FMath::Sin(FMath::DegreesToRadians(Down)))).GetSafeNormal();
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHShowroom), false, Player() ? Player()->GetPawn() : nullptr);
	Q.AddIgnoredActor(Piece);
	const FVector From = At + Back * FMath::Min(Radius, Want * 0.5f);
	FHitResult H;
	const float Room = GetWorld()->SweepSingleByObjectType(H, From, At + Back * (Want + 20.f), FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(14.f), Q) ? FMath::Max(float(FVector::Dist(H.Location, At)) - 10.f, 80.f) : Want;
	Far = bAtOnce ? FMath::Min(Want, Room) : FMath::FInterpTo(Far, FMath::Min(Want, Room), Dt, 7.f);
	const FRotator Look = (-Back).Rotation();
	View->SetActorLocationAndRotation(At + Back * Far + FRotationMatrix(Look).GetUnitAxis(EAxis::Y) * (Far * Wide * Aside), Look);
}

void UDHShowroomSubsystem::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const UDHWatchSubsystem* Watch = UDHWatchSubsystem::Get(this);
	if (!Watch || !Watch->IsSheetOpen())
	{
		End();
		return;
	}
	Place(DeltaSeconds, false);
}

FString UDHShowroomSubsystem::Report() const
{
	return FString::Printf(TEXT("up %d, on the step %s at %s turned %.0f, camera %.0f off at %s"), bUp ? 1 : 0, *Now.ToString(), Piece ? *Piece->GetActorLocation().ToCompactString() : TEXT("-"), Turned, Far, View ? *View->GetActorLocation().ToCompactString() : TEXT("-"));
}

#undef LOCTEXT_NAMESPACE
