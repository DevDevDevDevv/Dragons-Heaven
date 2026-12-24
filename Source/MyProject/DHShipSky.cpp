#include "DHShipSky.h"

#include "Components/DirectionalLightComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "DHAirship.h"
#include "DHBlast.h"
#include "DHSea.h"
#include "DHShipPlan.h"
#include "DHSky.h"
#include "EngineUtils.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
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
	constexpr int32 Kinds = 3, RockKinds = 3;
	/** The lid of the storm hangs so far above the water, m. */
	constexpr double LidHigh = 1150.;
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
	if (UDHSeaSubsystem* Sea = UDHSeaSubsystem::Get(this))
	{
		Sea->Fetch();
	}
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
		Paints.Add(Heaps[K]->CreateAndSetMaterialInstanceDynamic(0));
	}
	static const TCHAR* Stones[RockKinds] = {TEXT("SM_DH_S_isle"), TEXT("SM_DH_S_isle_b"), TEXT("SM_DH_S_isle_c")};
	for (int32 K = 0; K < RockKinds; ++K)
	{
		Isles.Add(Many(Mesh(Stones[K])));
		Isles[K]->SetVisibility(false);
		Paints.Add(Isles[K]->CreateAndSetMaterialInstanceDynamic(0));
	}
	Shell = One(Mesh(TEXT("SM_DH_S_white")));
	ShellPaint = Shell->CreateAndSetMaterialInstanceDynamic(0);
	// inside a cloud there is no sun on the deck, only patches of it where the white is torn
	Shell->SetCastShadow(true);
	Shell->bCastShadowAsTwoSided = true;
	Shell->SetVisibleInRayTracing(true);
	// the marks for the pen are drawn through everything that has none itself: without this the edge of the far land shows as a thin line across the white
	Shell->SetRenderCustomDepth(true);
	Shell->SetCustomDepthStencilValue(0);
	if (UMaterialInterface* Wetness = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/DragonsHeaven/Sea/M_DH_SeaRain.M_DH_SeaRain")))
	{
		Veil = One(Mesh(TEXT("SM_DH_S_white")));
		Drops = One(Mesh(TEXT("SM_DH_S_white")));
		VeilPaint = UMaterialInstanceDynamic::Create(Wetness, this);
		DropsPaint = UMaterialInstanceDynamic::Create(Wetness, this);
		Veil->SetMaterial(0, VeilPaint);
		Drops->SetMaterial(0, DropsPaint);
		Drops->SetWorldScale3D(FVector(0.022, 0.035, 0.05));
	}
	if (UMaterialInterface* Lead = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/DragonsHeaven/Sea/M_DH_SeaCeil.M_DH_SeaCeil")))
	{
		Ceiling = One(Mesh(TEXT("SM_DH_S_white")));
		CeilingPaint = UMaterialInstanceDynamic::Create(Lead, this);
		Ceiling->SetMaterial(0, CeilingPaint);
		Ceiling->SetWorldScale3D(FVector(10.));
	}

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
		Clouds.Last().bLow = true;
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
		R.At = FVector(Side * (60000. + FMath::Pow(Dice.FRand(), 1.4f) * 950000.), -SeaReach + 2. * SeaReach * (I + Dice.FRand()) / 26., 0.);
		R.Size = FVector(S * Dice.FRandRange(0.85f, 1.25f), S, S * Dice.FRandRange(0.7f, 1.15f));
		R.Yaw = Dice.FRandRange(0.f, 360.f);
		R.Kind = I % RockKinds;
	}
	Rows.SetNum(Kinds + RockKinds);
	Lay();
	for (int32 K = 0; K < Kinds; ++K)
	{
		Heaps[K]->AddInstances(Rows[K], false, true);
	}
	for (int32 K = 0; K < RockKinds; ++K)
	{
		Isles[K]->AddInstances(Rows[Kinds + K], false, true);
	}
	bLaid = true;
}

void UDHShipSky::Strike()
{
	HideLand(false);
	if (UDHSeaSubsystem* Sea = UDHSeaSubsystem::Get(this))
	{
		Sea->Lower();
	}
	if (UDHSkySubsystem* Day = UDHSkySubsystem::Get(this))
	{
		Day->SetGloom(0.f);
	}
	if (Host)
	{
		Host->Destroy();
	}
	Host = nullptr;
	Heaps.Reset();
	Isles.Reset();
	Paints.Reset();
	if (Patter)
	{
		Patter->Stop();
	}
	Patter = nullptr;
	Shell = Veil = Drops = Ceiling = nullptr;
	ShellPaint = VeilPaint = DropsPaint = CeilingPaint = nullptr;
	Clouds.Reset();
	Rocks.Reset();
	Rows.Reset();
	Come = Rush = 0.;
	Grown = Gloom = Flash = Wet = 0.f;
	bParked = bLaid = false;
}

void UDHShipSky::EndPlay(const EEndPlayReason::Type Reason)
{
	Strike();
	Super::EndPlay(Reason);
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
		double Y = C.At.Y, Z = C.At.Z, S;
		FVector Size = C.Size;
		if (bParked)
		{
			// over the sea all of them hang above the water, and what lies under the ship lies flat and low
			Z = C.bLow ? Level + 4000. + 0.12 * (Z - 30000.) : Level + 16000. + 0.72 * (Z - 38000.);
			Size.Z *= C.bLow ? 0.55 : 1.;
			Y = Wrap(C.At.Y + Come, Reach);
			S = C.bEnd ? 0. : FMath::SmoothStep(0., Soft, Reach - FMath::Abs(Y));
		}
		else
		{
			S = Up * (C.bEnd ? 1. : FMath::SmoothStep(0., Soft, Begin - Y));
		}
		S = FMath::Max(S, 0.0001);
		Rows[C.Kind].Add(FTransform(FRotator(0., C.Yaw, 0.), FVector(Middle.X + C.At.X, Middle.Y + Y, Z), Size * S));
	}
	for (const FCloud& R : Rocks)
	{
		const double Y = Wrap(R.At.Y + Come, SeaReach);
		const double S = FMath::Max(FMath::SmoothStep(0., SeaSoft, SeaReach - FMath::Abs(Y)), 0.0001);
		// out of the haze they rise, not out of nothing
		Rows[Kinds + R.Kind].Add(FTransform(FRotator(0., R.Yaw, 0.), FVector(Middle.X + R.At.X, Middle.Y + Y, Level + R.At.Z), R.Size * FVector(1., 1., S)));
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
	for (UInstancedStaticMeshComponent* I : Isles)
	{
		I->SetVisibility(bTo);
	}
	if (UDHSeaSubsystem* Sea = UDHSeaSubsystem::Get(this))
	{
		if (bTo)
		{
			Level = Middle.Z - 100. * Sea->GetBook().Under;
			AtSea = 0.f;
			Leg = 0.f;
			Told = -1;
			Weather(0.f);
			Sea->Raise(Level);
			Sea->Under(GetOwner());
		}
		else
		{
			Sea->Lower();
		}
	}
}

void UDHShipSky::Weather(float D)
{
	UDHSeaSubsystem* Sea = UDHSeaSubsystem::Get(this);
	if (!Sea)
	{
		return;
	}
	if (bParked)
	{
		// out and back have their own weather; it begins anew when the ship has turned
		const bool bBack = Way < 0.;
		if ((Leg < 0.f) != bBack)
		{
			Leg = bBack ? -1.f : 1.f;
			AtSea = 0.f;
			Told = -1;
		}
		AtSea += D;
		const TArray<FDHSeaLeg>& Course = bBack ? Sea->GetBook().Back : Sea->GetBook().Out;
		int32 Is = -1;
		while (Is + 1 < Course.Num() && Course[Is + 1].From <= AtSea)
		{
			++Is;
		}
		if (Is > Told)
		{
			Told = Is;
			// the water is laid out while there is only white to be seen: then it is at once what it has to be
			Sea->SetState(Course[Is].State, Sea->IsUp() ? Course[Is].Takes : 0.f);
		}
	}
	const float Dark = bParked ? Sea->Now().Gloom : 0.f;
	Gloom = FMath::FInterpConstantTo(Gloom, Dark, D, 0.3f);
	// far lightning: the clouds are lit from inside, twice in quick succession
	Flash = FMath::Max(Flash - D * 3.4f, 0.f);
	if (Dark > 0.75f && (ToFlash -= D) < 0.f)
	{
		if (Flash <= 0.f)
		{
			const double Turn = FMath::FRandRange(0., 2. * UE_DOUBLE_PI);
			FlashAt = FVector2D(FMath::Cos(Turn), FMath::Sin(Turn)) * FMath::FRandRange(2200., 6500.);
		}
		ToFlash = Flash > 0.f ? FMath::FRandRange(7.f, 19.f) : 0.16f;
		Flash = Flash > 0.f ? 1.f : 0.6f;
		if (Flash >= 1.f)
		{
			ToRoll = FMath::FRandRange(1.6f, 4.5f);
		}
	}
	if (ToRoll > 0.f && (ToRoll -= D) <= 0.f)
	{
		if (USoundBase* Roll = FDHStock::Sound(TEXT("SW_DH_Thunder")))
		{
			UGameplayStatics::PlaySound2D(this, Roll, bOpen ? 0.75f : 0.40f, FMath::FRandRange(0.82f, 1.06f) * (bOpen ? 1.f : 0.86f));
		}
	}
	if (UDHSkySubsystem* Day = UDHSkySubsystem::Get(this))
	{
		Day->SetGloom(Gloom * (1.f - 0.62f * Flash));
	}
}

void UDHShipSky::Rain(float D, const FVector& At, bool bSeen)
{
	if (!Veil)
	{
		return;
	}
	const UDHSeaSubsystem* Sea = UDHSeaSubsystem::Get(this);
	Wet = FMath::FInterpConstantTo(Wet, bParked && Sea ? Sea->Now().Rain : 0.f, D, 0.12f);
	Falls = FMath::Fmod(Falls + D, 600.f);
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const FVector Eye = PC && PC->PlayerCameraManager ? PC->PlayerCameraManager->GetCameraLocation() : At;
	const bool bWet = bSeen && Wet > 0.01f;
	if (bWet && !Patter)
	{
		if (USoundBase* Loop = FDHStock::Sound(TEXT("SW_DH_LoopRain")))
		{
			Patter = UGameplayStatics::SpawnSound2D(this, Loop, 0.001f, 1.f, 0.f, nullptr, false, false);
		}
	}
	if (Patter)
	{
		// on the plates from inside: quieter and duller than out on the deck
		Patter->SetVolumeMultiplier(FMath::Max(FMath::FInterpTo(Patter->VolumeMultiplier, bWet ? Wet * (bOpen ? 0.85f : 0.24f) : 0.f, D, 2.5f), 0.001f));
		Patter->SetPitchMultiplier(FMath::FInterpTo(Patter->PitchMultiplier, bOpen ? 1.f : 0.74f, D, 2.5f));
	}
	if (bWet && (SinceRoof += D) > 0.3f)
	{
		SinceRoof = 0.f;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(DHRain), false, PC ? PC->GetPawn() : nullptr);
		// a room is closed even where nothing of it can be hit: they are only solid round whoever walks there
		const ADHAirship* Ship = Cast<ADHAirship>(GetOwner());
		bOpen = !(Ship && FDHShipPlan::Get().RoomAt(Ship->ToShip(Eye))) && !GetWorld()->LineTraceTestByChannel(Eye, Eye + FVector(0, 0, 8000.), ECC_Visibility, Q);
	}
	if (Veil->IsVisible() != bWet)
	{
		Veil->SetVisibility(bWet);
	}
	if (Drops->IsVisible() != (bWet && bOpen))
	{
		Drops->SetVisibility(bWet && bOpen);
	}
	if (bWet)
	{
		Veil->SetWorldLocationAndRotation(At + FVector(0, 0, 4200.), GetOwner()->GetActorRotation());
		Drops->SetWorldLocation(Eye);
		// the way the air passes: from the nose to the tail, whichever way she flies
		const FVector Tail = -GetOwner()->GetActorForwardVector();
		for (UMaterialInstanceDynamic* M : {VeilPaint.Get(), DropsPaint.Get()})
		{
			M->SetVectorParameterValue(TEXT("Aft"), FLinearColor(float(Tail.X), float(Tail.Y), 0.f, 0.f));
			M->SetScalarParameterValue(TEXT("Wet"), Wet);
			M->SetScalarParameterValue(TEXT("Falls"), Falls);
			M->SetScalarParameterValue(TEXT("Near"), M == DropsPaint ? 1.f : 0.f);
		}
	}
}

void UDHShipSky::Lid(const FVector& At, bool bSeen)
{
	UDHSeaSubsystem* Sea = UDHSeaSubsystem::Get(this);
	const float Clear = Sea ? Sea->Now().Clear : 20000.f;
	for (UMaterialInstanceDynamic* M : Paints)
	{
		if (M)
		{
			M->SetScalarParameterValue(TEXT("Gloom"), bParked ? Gloom : 0.f);
			M->SetScalarParameterValue(TEXT("Flash"), Flash);
			M->SetScalarParameterValue(TEXT("Clear"), Clear);
		}
	}
	if (!Ceiling)
	{
		return;
	}
	const bool bOver = bSeen && bParked && Gloom > 0.12f;
	if (Ceiling->IsVisible() != bOver)
	{
		Ceiling->SetVisibility(bOver);
	}
	if (!bOver)
	{
		return;
	}
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const FVector Eye = PC && PC->PlayerCameraManager ? PC->PlayerCameraManager->GetCameraLocation() : At;
	const double Turn = FMath::DegreesToRadians(Sea ? double(Sea->GetBook().WindTo) : 0.);
	const FVector2D Along(FMath::Cos(Turn), FMath::Sin(Turn));
	// the eye in the air that comes along, with the wind as its first axis
	const FVector2D In((Eye.X - Middle.X) * 0.01, (Eye.Y - Middle.Y - Come) * 0.01);
	Ceiling->SetWorldLocation(Eye);
	CeilingPaint->SetVectorParameterValue(TEXT("Turn"), FLinearColor(float(Along.X), float(Along.Y), 0.f, 0.f));
	CeilingPaint->SetVectorParameterValue(TEXT("At"), FLinearColor(float(In.X * Along.X + In.Y * Along.Y), float(In.Y * Along.X - In.X * Along.Y), 0.f, 0.f));
	CeilingPaint->SetVectorParameterValue(TEXT("FlashAt"), FLinearColor(float(FlashAt.X), float(FlashAt.Y), 0.f, 0.f));
	CeilingPaint->SetScalarParameterValue(TEXT("High"), float(FMath::Max((Level - Eye.Z) * 0.01 + DHShipSky::LidHigh, 60.)));
	CeilingPaint->SetScalarParameterValue(TEXT("Cover"), Gloom);
	CeilingPaint->SetScalarParameterValue(TEXT("Flash"), Flash);
}

void UDHShipSky::HideLand(bool bHide)
{
	// grass is worked out anew in every frame, also where all the land is hidden: that costs as much as ten people
	if (IConsoleVariable* Grass = IConsoleManager::Get().FindConsoleVariable(TEXT("grass.TickInterval")))
	{
		Grass->SetWithCurrentPriority(bHide ? 60 : 1);
	}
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
		// the sun is an actor too, and in the editor it even has a body: a small arrow. Hidden, it does not shine
		if (!A->FindComponentByClass<UPrimitiveComponent>() || A->FindComponentByClass<UDirectionalLightComponent>() || A->FindComponentByClass<USkyLightComponent>())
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
			for (int32 K = 0; K < Isles.Num(); ++K)
			{
				Isles[K]->BatchUpdateInstancesTransforms(0, Rows[DHShipSky::Kinds + K], true, true, true);
			}
		}
	}
	const FVector At = GetOwner()->GetActorLocation();
	if (bParked)
	{
		if (UDHSeaSubsystem* Sea = UDHSeaSubsystem::Get(this))
		{
			Sea->Carry(FVector2D(0., Moved));
		}
		if ((SinceLand += D) > 1.5f)
		{
			// pieces of the land that have been loaded since
			SinceLand = 0.f;
			HideLand(true);
		}
	}
	Weather(D);
	Rain(D, At, bSeen);
	Lid(At, bSeen);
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
