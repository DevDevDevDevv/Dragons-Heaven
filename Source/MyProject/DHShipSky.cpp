#include "DHShipSky.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"

DEFINE_LOG_CATEGORY_STATIC(LogDHShipSky, Log, All);

namespace DHShipSky
{
	/** The clouds reach so far to either side of the ship along its way, and begin and end over so much. */
	constexpr double Reach = 900000., Soft = 170000.;
	/** The rocks in the sea. */
	constexpr double SeaReach = 1700000., SeaSoft = 260000.;
	/** Nothing hangs in the lane the ship flies through: half as wide as this. */
	constexpr double Lane = 34000.;
	/** While the ship really moves there are clouds only from here on: over the desert the sky stays open. */
	constexpr double Begin = 360000.;
	constexpr int32 Kinds = 3;
	constexpr float GrowTime = 24.f;
	/** What stands closer to the ship than this belongs to it. */
	constexpr double Own = 60000.;

	double Wrap(double X, double Half)
	{
		const double Y = FMath::Fmod(X + Half, 2. * Half);
		return (Y < 0. ? Y + 2. * Half : Y) - Half;
	}

	void Plain(UPrimitiveComponent* C)
	{
		C->SetMobility(EComponentMobility::Movable);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetGenerateOverlapEvents(false);
		C->SetCanEverAffectNavigation(false);
		C->SetCastShadow(false);
		C->bReceivesDecals = false;
		C->bAffectDynamicIndirectLighting = false;
		C->bAffectDistanceFieldLighting = false;
		C->bVisibleInRayTracing = false;
	}
}

void UDHShipSky::Raise(const FVector& Stop)
{
	using namespace DHShipSky;
	Strike();
	UWorld* W = GetWorld();
	if (!W)
	{
		return;
	}
	Middle = Stop;
	FActorSpawnParameters P;
	P.ObjectFlags |= RF_Transient;
	Host = W->SpawnActor<AActor>(P);
	USceneComponent* Root = NewObject<USceneComponent>(Host);
	Root->SetMobility(EComponentMobility::Movable);
	Host->SetRootComponent(Root);
	Root->RegisterComponent();
	const auto Mesh = [](const TCHAR* Name) { return LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/DragonsHeaven/Ship/Meshes/%s.%s"), Name, Name)); };
	const auto Many = [this, Root](UStaticMesh* M)
	{
		UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(Host);
		Plain(C);
		C->SetStaticMesh(M);
		C->SetupAttachment(Root);
		C->RegisterComponent();
		return C;
	};
	const auto One = [this, Root](UStaticMesh* M)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Host);
		Plain(C);
		C->SetStaticMesh(M);
		C->SetupAttachment(Root);
		C->SetVisibility(false);
		C->RegisterComponent();
		return C;
	};
	static const TCHAR* Shapes[Kinds] = {TEXT("SM_DH_S_cloud_a"), TEXT("SM_DH_S_cloud_b"), TEXT("SM_DH_S_cloud_c")};
	for (int32 K = 0; K < Kinds; ++K)
	{
		Heaps.Add(Many(Mesh(Shapes[K])));
	}
	Isles = Many(Mesh(TEXT("SM_DH_S_isle")));
	Isles->SetVisibility(false);
	Sea = One(Mesh(TEXT("SM_DH_S_sea")));
	SeaPaint = Sea->CreateAndSetMaterialInstanceDynamic(0);
	Shell = One(Mesh(TEXT("SM_DH_S_white")));
	ShellPaint = Shell->CreateAndSetMaterialInstanceDynamic(0);

	// the same sky every time
	FRandomStream Dice(4127);
	const auto Add = [&](double X, double Y, double Z, double Wide, double High, bool bEnd)
	{
		FCloud& C = Clouds.AddDefaulted_GetRef();
		C.At = FVector(X, Y, Z);
		C.Size = FVector(Wide * Dice.FRandRange(0.8f, 1.35f), Wide, High) / FVector(10000., 10000., 5000.);
		C.Yaw = Dice.FRandRange(0.f, 360.f);
		C.Kind = Dice.RandHelper(Kinds);
		C.bEnd = bEnd;
	};
	// a wide field on both sides, thinner far away
	for (int32 I = 0; I < 74; ++I)
	{
		const double Side = I % 2 ? 1. : -1.;
		const double Far = FMath::Pow(Dice.FRand(), 1.5f);
		const double Wide = FMath::Lerp(22000., 95000., FMath::Clamp(Far + Dice.FRandRange(-0.25f, 0.3f), 0., 1.));
		const double High = Wide * Dice.FRandRange(0.38f, 0.72f);
		const double X = Side * (Lane + Wide * 0.72 + Far * 620000.);
		const double Y = -Reach + 2. * Reach * (I + Dice.FRand()) / 74.;
		Add(X, Y, FMath::Lerp(38000., 105000., double(Dice.FRand())), Wide, High, false);
	}
	// some low under the ship, so that the panes in its floor have something to show
	for (int32 I = 0; I < 9; ++I)
	{
		const double Wide = Dice.FRandRange(17000.f, 42000.f), High = Wide * Dice.FRandRange(0.28f, 0.4f);
		Add(Dice.FRandRange(-30000.f, 30000.f), -Reach + (Reach + 90000.) * (I + Dice.FRand()) / 9., FMath::Min(Dice.FRandRange(30000.f, 52000.f), Middle.Z - 22000. - High), Wide, High, false);
	}
	// the bank itself: walls on both sides of the stop, a roof over it and what closes it behind
	for (int32 I = 0; I < 22; ++I)
	{
		const double Side = I % 2 ? 1. : -1.;
		const double Wide = Dice.FRandRange(42000.f, 70000.f), High = Wide * Dice.FRandRange(0.6f, 0.85f);
		Add(Side * (Lane + Wide * 0.70 + Dice.FRandRange(0.f, 26000.f)), -90000. + 190000. * (I + Dice.FRand()) / 22., Middle.Z - 30000. + Dice.FRandRange(-9000.f, 12000.f), Wide, High, true);
	}
	for (int32 I = 0; I < 7; ++I)
	{
		const double Wide = Dice.FRandRange(60000.f, 90000.f);
		Add((I - 3) * 26000. + Dice.FRandRange(-8000.f, 8000.f), -150000. - Dice.FRandRange(0.f, 60000.f), Middle.Z - 40000. + Dice.FRandRange(-10000.f, 16000.f), Wide, Wide * Dice.FRandRange(0.7f, 0.95f), true);
	}
	for (int32 I = 0; I < 26; ++I)
	{
		FCloud& R = Rocks.AddDefaulted_GetRef();
		const double Side = Dice.FRand() < 0.5f ? 1. : -1.;
		const double S = FMath::Lerp(1., 5.5, FMath::Square(double(Dice.FRand())));
		R.At = FVector(Side * (60000. + FMath::Pow(Dice.FRand(), 1.4f) * 950000.), -SeaReach + 2. * SeaReach * (I + Dice.FRand()) / 26., -120. * S);
		R.Size = FVector(S * Dice.FRandRange(0.8f, 1.5f), S, S * Dice.FRandRange(0.6f, 1.2f));
		R.Yaw = Dice.FRandRange(0.f, 360.f);
		R.Kind = 0;
	}
	Rows.SetNum(Kinds + 1);
	Lay();
	for (int32 K = 0; K < Kinds; ++K)
	{
		Heaps[K]->AddInstances(Rows[K], false, true);
	}
	Isles->AddInstances(Rows[Kinds], false, true);
	bLaid = true;
}

void UDHShipSky::Strike()
{
	HideLand(false);
	if (Host)
	{
		Host->Destroy();
	}
	Host = nullptr;
	Heaps.Reset();
	Isles = nullptr;
	Sea = Shell = nullptr;
	SeaPaint = ShellPaint = nullptr;
	Clouds.Reset();
	Rocks.Reset();
	Rows.Reset();
	Come = Rush = 0.;
	Grown = 0.f;
	bParked = bLaid = false;
}

/** Where everything is now. */
void UDHShipSky::Lay()
{
	using namespace DHShipSky;
	for (TArray<FTransform>& R : Rows)
	{
		R.Reset();
	}
	const double Up = FMath::SmoothStep(0., 1., double(Grown));
	for (const FCloud& C : Clouds)
	{
		double Y = C.At.Y, S;
		if (bParked)
		{
			Y = Wrap(C.At.Y + Come, Reach);
			S = C.bEnd ? 0. : FMath::SmoothStep(0., Soft, Reach - FMath::Abs(Y));
		}
		else
		{
			S = Up * (C.bEnd ? 1. : FMath::SmoothStep(0., Soft, Begin - Y));
		}
		S = FMath::Max(S, 0.0001);
		Rows[C.Kind].Add(FTransform(FRotator(0., C.Yaw, 0.), FVector(Middle.X + C.At.X, Middle.Y + Y, C.At.Z), C.Size * S));
	}
	for (const FCloud& R : Rocks)
	{
		const double Y = Wrap(R.At.Y + Come, SeaReach);
		const double S = FMath::Max(FMath::SmoothStep(0., SeaSoft, SeaReach - FMath::Abs(Y)), 0.0001);
		// out of the haze they rise, not out of nothing
		Rows[Kinds].Add(FTransform(FRotator(0., R.Yaw, 0.), FVector(Middle.X + R.At.X, Middle.Y + Y, R.At.Z), R.Size * FVector(1., 1., S)));
	}
}

void UDHShipSky::SetParked(bool bTo)
{
	if (bParked == bTo)
	{
		return;
	}
	bParked = bTo;
	bLaid = false;
	SinceLand = 0.f;
	HideLand(bTo);
	if (Sea)
	{
		Sea->SetVisibility(bTo);
		Isles->SetVisibility(bTo);
	}
}

void UDHShipSky::HideLand(bool bHide)
{
	if (!bHide)
	{
		for (const TWeakObjectPtr<AActor>& A : Hidden)
		{
			if (A.IsValid())
			{
				A->SetActorHiddenInGame(false);
			}
		}
		Hidden.Reset();
		return;
	}
	const AActor* Ship = GetOwner();
	if (!Ship || !GetWorld())
	{
		return;
	}
	const FVector At = Ship->GetActorLocation();
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		AActor* A = *It;
		// a plain actor holds the pools of effects, which are wanted here as well; and people come and go with their own rules
		if (A == Ship || A->GetClass() == AActor::StaticClass() || A->IsHidden() || A->IsA<APawn>() || A->GetAttachParentActor() || !A->GetRootComponent())
		{
			continue;
		}
		if (!A->FindComponentByClass<UPrimitiveComponent>())
		{
			continue;
		}
		// the land comes in very large pieces, so it is its bounds that count, not its zero; the dome of the sky is larger than any of them
		FVector Centre, Half;
		A->GetActorBounds(false, Centre, Half);
		const double Size = Half.GetMax();
		if (Size > 1600000. || (Size < 1. && FVector::DistSquared(A->GetActorLocation(), At) < FMath::Square(DHShipSky::Own)))
		{
			continue;
		}
		if (FBox::BuildAABB(Centre, Half).ComputeSquaredDistanceToPoint(At) < FMath::Square(DHShipSky::Own) && Size < DHShipSky::Own && Centre.Z > At.Z - 15000.)
		{
			continue;
		}
		A->SetActorHiddenInGame(true);
		Hidden.Add(A);
	}
}

void UDHShipSky::Show(float Cover, double Moved, bool bSeen)
{
	if (!Host)
	{
		return;
	}
	const float D = GetWorld()->GetDeltaSeconds();
	Come += Moved;
	if (Moved != 0.)
	{
		Way = Moved > 0. ? 1. : -1.;
	}
	Rush += Way * 12500. * D;
	if (Grown < 1.f)
	{
		Grown = FMath::Min(Grown + D / DHShipSky::GrowTime, 1.f);
		bLaid = false;
	}
	if (!bLaid || (bParked && Moved != 0.))
	{
		bLaid = true;
		Lay();
		for (int32 K = 0; K < Heaps.Num(); ++K)
		{
			Heaps[K]->BatchUpdateInstancesTransforms(0, Rows[K], true, true, true);
		}
		if (bParked)
		{
			Isles->BatchUpdateInstancesTransforms(0, Rows[DHShipSky::Kinds], true, true, true);
		}
	}
	const FVector At = GetOwner()->GetActorLocation();
	if (bParked)
	{
		Sea->SetWorldLocation(FVector(At.X, At.Y, 0.));
		// the waves are drawn by the place in the world: it repeats after 4 km, so the number stays small
		SeaPaint->SetScalarParameterValue(TEXT("Come"), float(FMath::Fmod(Come, 400000.)));
		if ((SinceLand += D) > 1.5f)
		{
			// pieces of the land that have been loaded since
			SinceLand = 0.f;
			HideLand(true);
		}
	}
	const bool bWhite = bSeen && Cover > 0.004f;
	if (Shell->IsVisible() != bWhite)
	{
		Shell->SetVisibility(bWhite);
	}
	if (bWhite)
	{
		Shell->SetWorldLocationAndRotation(At + FVector(0, 0, 4200.), GetOwner()->GetActorRotation());
		ShellPaint->SetScalarParameterValue(TEXT("Cover"), Cover);
		ShellPaint->SetScalarParameterValue(TEXT("Rush"), float(FMath::Fmod(Rush, 400000.)));
	}
}

FString UDHShipSky::Report() const
{
	return FString::Printf(TEXT("sky: %d clouds, %d rocks, %s, come %.0f m, %d of the land hidden"), Clouds.Num(), Rocks.Num(), bParked ? TEXT("moving") : TEXT("standing"), Come / 100., Hidden.Num());
}
