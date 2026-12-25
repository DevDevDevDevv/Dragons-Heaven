#include "DHGunShow.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DHArsenal.h"
#include "DHCityData.h"
#include "DHMapSubsystem.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"

namespace DHGunShowLocal
{
	/** cm from the counter: hung up when she is so near, taken down when she is so far. */
	constexpr double Near = 6000., Far = 7500.;
	constexpr float SeenFrom = 4500.f;

	struct FOnWall
	{
		const UStaticMesh* Mesh = nullptr;
		FTransform At;
	};

	/** The weapon in one piece, as it lies in its own space. */
	static TArray<FOnWall> Parts(const UDHWeaponData& W)
	{
		TArray<FOnWall> Out;
		Out.Add({ W.Mesh, FTransform::Identity });
		if (W.BarrelMesh)
		{
			Out.Add({ W.BarrelMesh, W.Barrel });
		}
		TArray<FTransform> Places;
		for (const FDHGunPiece& P : W.Pieces)
		{
			const FTransform T = Places.IsValidIndex(P.On) ? P.At * Places[P.On] : P.At;
			Places.Add(T);
			if (P.Mesh)
			{
				Out.Add({ P.Mesh, T });
			}
		}
		if (W.ShellMesh && !W.BarrelMesh)
		{
			Out.Add({ W.ShellMesh, Places.IsValidIndex(W.ShellOn) ? W.Chamber * Places[W.ShellOn] : W.Chamber });
		}
		return Out;
	}

	static FVector AxisOf(int32 I) { return I == 0 ? FVector::XAxisVector : I == 1 ? FVector::YAxisVector : FVector::ZAxisVector; }

	/** Which way it is long, and which way is up on it. */
	static void Axes(const UDHWeaponData& W, const FBox& Box, FVector& Along, FVector& Up)
	{
		if (W.bGun)
		{
			// the hand holds it at the origin, and the bore lies above the hand
			Along = W.Muzzle.GetRotation().GetAxisX();
			const FVector To = W.Muzzle.GetLocation();
			Up = To - Along * FVector::DotProduct(To, Along);
			if (Up.Normalize(0.5))
			{
				return;
			}
		}
		const FVector S = Box.GetSize();
		int32 A = 0, C = 0;
		for (int32 I = 1; I < 3; ++I)
		{
			A = S[I] > S[A] ? I : A;
			C = S[I] < S[C] ? I : C;
		}
		C = C == A ? (A + 1) % 3 : C;
		Along = AxisOf(A);
		Up = AxisOf(3 - A - C);
	}
}

UDHGunShowSubsystem* UDHGunShowSubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHGunShowSubsystem>() : nullptr;
}

void UDHGunShowSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	InWorld.GetTimerManager().SetTimer(Clock, this, &UDHGunShowSubsystem::Look, 1.f, true);
}

void UDHGunShowSubsystem::Deinitialize()
{
	if (UWorld* W = GetWorld())
	{
		W->GetTimerManager().ClearTimer(Clock);
	}
	Wall = nullptr;
	Super::Deinitialize();
}

void UDHGunShowSubsystem::Look()
{
	const UDHMapSubsystem* Map = UDHMapSubsystem::Get(GetWorld());
	const UDHCityData* City = Map ? Map->GetCity() : nullptr;
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	const FDHCityMark* Desk = City ? City->Marks.FindByPredicate([](const FDHCityMark& M) { return M.Name == TEXT("arms_desk"); }) : nullptr;
	if (!Desk || !Pawn)
	{
		return;
	}
	const double D = FVector::Dist(Desk->At, Pawn->GetActorLocation());
	if (!Wall && D < DHGunShowLocal::Near)
	{
		HangUp();
	}
	else if (Wall && D > DHGunShowLocal::Far)
	{
		TakeDown();
	}
}

void UDHGunShowSubsystem::Again()
{
	TakeDown();
	Look();
}

void UDHGunShowSubsystem::TakeDown()
{
	if (Wall)
	{
		Wall->Destroy();
	}
	Wall = nullptr;
	Hung.Reset();
}

void UDHGunShowSubsystem::HangUp()
{
	const UDHMapSubsystem* Map = UDHMapSubsystem::Get(GetWorld());
	const UDHCityData* City = Map ? Map->GetCity() : nullptr;
	const UDHArsenal* Arsenal = UDHArsenal::Get(this);
	if (!City || !Arsenal)
	{
		return;
	}
	FActorSpawnParameters Spawn;
	Spawn.ObjectFlags |= RF_Transient;
	Wall = GetWorld()->SpawnActor<AActor>(Spawn);
	if (!Wall)
	{
		return;
	}
	USceneComponent* Root = NewObject<USceneComponent>(Wall);
	Wall->SetRootComponent(Root);
	Root->RegisterComponent();

	static const TPair<EDHArmKind, const TCHAR*> Kinds[] = {
		{ EDHArmKind::Pistol, TEXT("pistol") }, { EDHArmKind::Revolver, TEXT("revolver") }, { EDHArmKind::Shotgun, TEXT("shotgun") },
		{ EDHArmKind::Rifle, TEXT("rifle") }, { EDHArmKind::Grenade, TEXT("grenade") }, { EDHArmKind::Melee, TEXT("melee") } };
	for (const TPair<EDHArmKind, const TCHAR*>& K : Kinds)
	{
		TArray<const UDHWeaponData*> Of;
		for (const UDHWeaponData* W : Arsenal->All())
		{
			if (W && W->Kind == K.Key && W->Price > 0 && W->Mesh)
			{
				Of.Add(W);
			}
		}
		for (int32 N = 0; Of.Num(); ++N)
		{
			// a shop has more than one of a thing: the pegs go round its list until they are full
			const FName Peg(*FString::Printf(TEXT("arms_peg_%s_%d"), K.Value, N));
			const FDHCityMark* M = City->Marks.FindByPredicate([Peg](const FDHCityMark& Q) { return Q.Name == Peg; });
			if (!M)
			{
				break;
			}
			const UDHWeaponData* W = Of[N % Of.Num()];
			if (Hang(*W, M->At, M->Yaw))
			{
				Hung.Add(FString::Printf(TEXT("%s=%s"), *Peg.ToString(), *UDHArsenal::IdOf(W).ToString()));
			}
		}
	}
}

bool UDHGunShowSubsystem::Hang(const UDHWeaponData& W, const FVector& At, float Yaw)
{
	using namespace DHGunShowLocal;
	const TArray<FOnWall> All = Parts(W);
	FBox Own(ForceInit);
	for (const FOnWall& P : All)
	{
		Own += P.Mesh->GetBoundingBox().TransformBy(P.At);
	}
	FVector Along, Up;
	Axes(W, Own, Along, Up);
	const FQuat Rest = FRotationMatrix::MakeFromXZ(Along, Up).ToQuat();

	// on the wall it lies along it, flat, muzzle to the right of whoever looks; what is thrown stands on its foot
	const FVector Out = FRotator(0, Yaw, 0).Vector();
	const FQuat Want = W.bThrown ? FRotationMatrix::MakeFromXZ(FVector::UpVector, Out).ToQuat()
		: FRotationMatrix::MakeFromXZ(FVector::CrossProduct(Out, FVector::UpVector), FVector::UpVector).ToQuat();
	const FQuat Turn = Want * Rest.Inverse();

	FBox Lies(ForceInit);
	for (const FOnWall& P : All)
	{
		Lies += P.Mesh->GetBoundingBox().TransformBy(P.At * FTransform(Turn));
	}
	const FVector Mid = Lies.GetCenter();
	const FTransform Place(Turn, At - (W.bThrown ? FVector(Mid.X, Mid.Y, Lies.Min.Z) : Mid));
	for (const FOnWall& P : All)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Wall);
		C->SetStaticMesh(const_cast<UStaticMesh*>(P.Mesh));
		C->SetMobility(EComponentMobility::Movable);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetGenerateOverlapEvents(false);
		C->SetCanEverAffectNavigation(false);
		C->SetCastShadow(false);
		// painted like whatever people carry, not like a wall
		C->SetRenderCustomDepth(true);
		C->SetCustomDepthStencilValue(2);
		C->SetCullDistance(SeenFrom);
		C->SetupAttachment(Wall->GetRootComponent());
		C->RegisterComponent();
		C->SetWorldTransform(P.At * Place);
	}
	return true;
}

FString UDHGunShowSubsystem::Report() const
{
	return FString::Printf(TEXT("%d hang: %s"), Hung.Num(), *FString::Join(Hung, TEXT(", ")));
}
