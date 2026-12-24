#include "DHStationWatch.h"

#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DHBlast.h"
#include "DHInteract.h"
#include "DHSky.h"
#include "DHStealth.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/PackageName.h"

#define LOCTEXT_NAMESPACE "DHStationWatch"

namespace DHStationWatchLook
{
	/** Seconds in the cone until the man behind it is sure, seconds without her until he gives up, and how fast he can swing it, cm/s on the ground. */
	constexpr float Sure = 0.55f, GivesUp = 5.f, Swing = 1150.f;
	/** Seconds a camera needs for somebody who stands upright right before it; then it rests so long. */
	constexpr float Needs = 1.5f, Rests = 8.f, HalfView = 27.f;
	const FLinearColor Warm(1.f, 0.83f, 0.55f), Calm(0.25f, 0.9f, 0.35f), Doubt(1.f, 0.6f, 0.08f), Alarm(1.f, 0.07f, 0.03f);
}

UDHStationWatch::UDHStationWatch()
{
	PrimaryComponentTick.bCanEverTick = true;
}

USceneComponent* UDHStationWatch::Base() const { return GetOwner() ? GetOwner()->GetRootComponent() : nullptr; }

FVector2D UDHStationWatch::Round(const TArray<FVector2D>& Path, float Turn)
{
	const int32 N = Path.Num();
	if (N < 2)
	{
		return N ? Path[0] : FVector2D::ZeroVector;
	}
	const float A = FMath::Frac(Turn) * N;
	const int32 I = FMath::Min(int32(A), N - 1);
	return FMath::CubicInterp(Path[I], (Path[(I + 1) % N] - Path[(I + N - 1) % N]) * 0.35, Path[(I + 1) % N], (Path[(I + 2) % N] - Path[I]) * 0.35, FMath::SmoothStep(0.f, 1.f, A - I) * 0.5f + (A - I) * 0.5f);
}

void UDHStationWatch::Build()
{
	USceneComponent* Root = Base();
	if (bBuilt || !Root)
	{
		return;
	}
	bBuilt = true;
	const FDHShipPlan& Plan = FDHShipPlan::Get();
	UDHStealthSubsystem* Stealth = UDHStealthSubsystem::Get(this);
	UStaticMesh* Cone = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cone.Cone"));
	UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	// the lamp and the eye themselves, once they are drawn: both look along x and hang at their middle
	const auto Drawn = [](const TCHAR* Name) -> UStaticMesh*
	{
		const FString Path = FString(TEXT("/Game/DragonsHeaven/Ship/Station/")) + Name;
		return FPackageName::DoesPackageExist(Path) ? LoadObject<UStaticMesh>(nullptr, *(Path + TEXT(".") + Name)) : nullptr;
	};
	UStaticMesh* LampMesh = Drawn(TEXT("SM_DH_T_searchlight"));
	UStaticMesh* EyeMesh = Drawn(TEXT("SM_DH_T_camera"));
	const auto Paint = [](UStaticMeshComponent* C)
	{
		C->SetRenderCustomDepth(true);
		C->SetCustomDepthStencilValue(3);
		C->bReceivesDecals = false;
	};
	UMaterialInterface* Shine = FDHStock::Material(TEXT("M_DH_Beam"));
	for (const FDHSearchlight& D : Plan.Searchlights)
	{
		FCone& C = All.AddDefaulted_GetRef();
		C.Def = D;
		C.Clock = All.Num() * 3.7f;
		C.Aim = FVector(Round(D.Path, C.Clock / FMath::Max(D.Seconds, 1.f)), 0.);
		USpotLightComponent* L = NewObject<USpotLightComponent>(GetOwner());
		L->SetMobility(EComponentMobility::Movable);
		L->SetupAttachment(Root);
		L->SetRelativeLocation(D.At);
		L->SetIntensityUnits(ELightUnits::Candelas);
		L->SetIntensity(26000.f);
		L->SetLightColor(DHStationWatchLook::Warm);
		L->SetAttenuationRadius(17000.f);
		L->SetCastShadows(false);
		L->RegisterComponent();
		C.Lamp = L;
		if (Cone && Shine)
		{
			UStaticMeshComponent* B = NewObject<UStaticMeshComponent>(GetOwner());
			B->SetMobility(EComponentMobility::Movable);
			B->SetupAttachment(Root);
			B->SetStaticMesh(Cone);
			B->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			B->SetGenerateOverlapEvents(false);
			B->SetCastShadow(false);
			UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Shine, B);
			M->SetVectorParameterValue(TEXT("Tint"), DHStationWatchLook::Warm * 0.5f);
			M->SetScalarParameterValue(TEXT("Core"), 0.f);
			M->SetScalarParameterValue(TEXT("Fade"), 0.1f);
			B->SetMaterial(0, M);
			B->RegisterComponent();
			C.Beam = B;
		}
		if (LampMesh)
		{
			UStaticMeshComponent* H = NewObject<UStaticMeshComponent>(GetOwner());
			H->SetMobility(EComponentMobility::Movable);
			H->SetupAttachment(Root);
			H->SetStaticMesh(LampMesh);
			H->SetRelativeLocation(D.At);
			H->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			H->SetGenerateOverlapEvents(false);
			Paint(H);
			H->RegisterComponent();
			C.Head = H;
		}
		if (Stealth)
		{
			Stealth->AddLamp(L, 16000.f);
		}
	}
	for (const FDHWatchCamera& D : Plan.Cameras)
	{
		FEye& E = Watching.AddDefaulted_GetRef();
		E.Def = D;
		E.Clock = Watching.Num() * 2.3f;
		E.Yaw = D.Yaw;
		UStaticMeshComponent* H = NewObject<UStaticMeshComponent>(GetOwner());
		H->SetMobility(EComponentMobility::Movable);
		H->SetupAttachment(Root);
		H->SetStaticMesh(EyeMesh ? EyeMesh : Cube);
		H->SetRelativeLocationAndRotation(D.At, FRotator(-16.f, D.Yaw, 0.f));
		if (EyeMesh)
		{
			Paint(H);
		}
		else
		{
			H->SetRelativeScale3D(FVector(0.5, 0.24, 0.26));
		}
		H->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		H->RegisterComponent();
		E.Head = H;
		UPointLightComponent* L = NewObject<UPointLightComponent>(GetOwner());
		L->SetMobility(EComponentMobility::Movable);
		L->SetupAttachment(Root);
		L->SetIntensityUnits(ELightUnits::Candelas);
		L->SetIntensity(9.f);
		L->SetAttenuationRadius(420.f);
		L->SetCastShadows(false);
		L->RegisterComponent();
		E.Lamp = L;
	}
	if (UDHInteractSubsystem* Use = UDHInteractSubsystem::Get(this))
	{
		Use->Ask(this, [this](const ADHAvocet& Her, const FVector& Feet, TArray<FDHUse>& Out)
		{
			for (const FDHStationSwitch& S : FDHShipPlan::Get().Switches)
			{
				if (!bActive || Off.Contains(S.Id))
				{
					continue;
				}
				FDHUse U;
				U.At = Base()->GetComponentTransform().TransformPosition(S.At);
				U.Reach = 170.f;
				U.Rank = 30;
				U.What = FText::FromString(S.Name);
				U.Do = [this, Id = S.Id, At = U.At]
				{
					FDHStock::Play(this, TEXT("SW_DH_Breech"), At, 0.7f, 0.6f, 2500.f);
					FDHNoise::Make(this, At, 5.f, nullptr);
					SetOff(Id, true);
					return true;
				};
				Out.Add(U);
			}
		});
	}
}

void UDHStationWatch::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UDHInteractSubsystem* Use = UDHInteractSubsystem::Get(this))
	{
		Use->Forget(this);
	}
	Super::EndPlay(Reason);
}

void UDHStationWatch::SetOnDuty(bool bOn)
{
	bActive = bOn;
	for (FEye& E : Watching)
	{
		E.Sure = 0.f;
	}
}

void UDHStationWatch::SetOff(FName Switch, bool bOff)
{
	if (bOff)
	{
		Off.Add(Switch);
	}
	else
	{
		Off.Remove(Switch);
	}
}

void UDHStationWatch::Read(const FDHWatchPage& P)
{
	Off = TSet<FName>(P.Off);
	for (FCone& C : All)
	{
		C.bFollows = false;
		C.Held = C.Busy = 0.f;
	}
	for (FEye& E : Watching)
	{
		E.Sure = E.Rest = 0.f;
	}
}

void UDHStationWatch::LookOver(const FVector& World, float Seconds)
{
	const FVector At = Base()->GetComponentTransform().InverseTransformPosition(World);
	for (FCone& C : All)
	{
		// each looks after its own part of the yard
		if (FVector::Dist2D(C.Def.At, At) < 16000. && !C.bFollows)
		{
			C.Spot = FVector(At.X, At.Y, 0.);
			C.Busy = Seconds;
		}
	}
}

float UDHStationWatch::Share(const FVector& From) const
{
	const UDHStealthSubsystem* Stealth = UDHStealthSubsystem::Get(this);
	if (!Stealth || Stealth->Figure().bGone || !Stealth->Figure().Pawn.IsValid())
	{
		return 0.f;
	}
	const UDHStealthSubsystem::FFigure& She = Stealth->Figure();
	int32 Free = 0;
	for (const FVector& P : She.Point)
	{
		FHitResult H;
		Free += GetWorld()->LineTraceSingleByObjectType(H, From + (P - From).GetSafeNormal() * 60., P, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionQueryParams(SCENE_QUERY_STAT(DHStationWatch), false)) ? 0 : 1;
	}
	return Free / 3.f;
}

void UDHStationWatch::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (bBuilt && Base())
	{
		Cones(DeltaTime);
		Eyes(DeltaTime);
	}
}

void UDHStationWatch::Cones(float Dt)
{
	using namespace DHStationWatchLook;
	const UDHSkySubsystem* Sky = UDHSkySubsystem::Get(this);
	const UDHStealthSubsystem* Stealth = UDHStealthSubsystem::Get(this);
	const bool bBurn = bActive && !Off.Contains(TEXT("lamps")) && (!Sky || Sky->LampsBurn() || Sky->GetNight() > 0.35f || Sky->GetStorm() > 0.5f);
	const FTransform T = Base()->GetComponentTransform();
	const bool bThere = Stealth && !Stealth->Figure().bGone && Stealth->Figure().Pawn.IsValid();
	const FVector She = bThere ? T.InverseTransformPosition(Stealth->Figure().Point[1]) : FVector::ZeroVector;
	for (FCone& C : All)
	{
		USpotLightComponent* L = C.Lamp.Get();
		if (!L)
		{
			continue;
		}
		if (L->IsVisible() != bBurn)
		{
			L->SetVisibility(bBurn);
			if (UStaticMeshComponent* B = C.Beam.Get())
			{
				B->SetVisibility(bBurn);
			}
		}
		if (!bBurn)
		{
			C.bFollows = false;
			C.Held = 0.f;
			continue;
		}
		// ---- has he got her?
		const bool bIn = bThere && She.Z < 700. && FVector::Dist2D(She, C.Aim) < C.Def.Radius && Share(T.TransformPosition(C.Def.At)) > 0.3f;
		C.Held = bIn ? C.Held + Dt * (Stealth->Figure().Low < 0.8f ? 0.65f : 1.f) : FMath::Max(C.Held - Dt * 0.5f, 0.f);
		C.Lost = bIn ? 0.f : C.Lost + Dt;
		if (bIn && C.Held > Sure)
		{
			C.Spot = FVector(She.X, She.Y, 0.);
			C.Busy = GivesUp;
			if (!C.bFollows)
			{
				C.bFollows = true;
				FDHStock::Play(this, TEXT("SW_DH_Breech"), T.TransformPosition(C.Def.At), 0.6f, 1.4f, 14000.f);
				OnSaw.Broadcast(C.Def.Zone, T.TransformPosition(C.Spot), false);
			}
		}
		else if (C.bFollows && C.Lost > GivesUp)
		{
			C.bFollows = false;
			C.Busy = 9.f;
		}
		// ---- where it goes
		C.Busy = FMath::Max(C.Busy - Dt, 0.f);
		FVector To;
		if (C.bFollows)
		{
			To = C.Spot;
		}
		else if (C.Busy > 0.f)
		{
			// round the last place, wider and wider
			const float A = GetWorld()->GetTimeSeconds() * 1.3f + C.Def.At.X;
			To = C.Spot + FVector(FMath::Cos(A), FMath::Sin(A * 0.8f), 0.) * FMath::Clamp(1900.f - C.Busy * 80.f, 350.f, 1700.f);
		}
		else
		{
			C.Clock += Dt;
			To = FVector(Round(C.Def.Path, C.Clock / FMath::Max(C.Def.Seconds, 1.f)), 0.);
		}
		C.Aim = FMath::VInterpConstantTo(C.Aim, To, Dt, C.bFollows ? Swing : 750.f);
		// ---- how it looks
		const FVector Way = C.Aim - C.Def.At;
		const double Far = FMath::Max(Way.Size(), 100.);
		const float Half = FMath::RadiansToDegrees(FMath::Atan(C.Def.Radius / Far));
		L->SetRelativeRotation(Way.Rotation());
		L->SetOuterConeAngle(FMath::Clamp(Half, 1.5f, 40.f));
		L->SetInnerConeAngle(FMath::Clamp(Half * 0.7f, 1.f, 38.f));
		if (UStaticMeshComponent* H = C.Head.Get())
		{
			// it stands on its foot, so it bows only a little
			const FRotator To_ = Way.Rotation();
			H->SetRelativeRotation(FRotator(To_.Pitch * 0.4, To_.Yaw, 0.));
		}
		if (UStaticMeshComponent* B = C.Beam.Get())
		{
			// the cone of the engine stands on its base, one metre high, its point up
			B->SetRelativeLocationAndRotation(C.Def.At + Way * 0.5, FRotationMatrix::MakeFromZ(-Way / Far).ToQuat());
			B->SetRelativeScale3D(FVector(C.Def.Radius * 0.02, C.Def.Radius * 0.02, Far * 0.01));
		}
	}
}

void UDHStationWatch::Eyes(float Dt)
{
	using namespace DHStationWatchLook;
	const UDHStealthSubsystem* Stealth = UDHStealthSubsystem::Get(this);
	const bool bOn = bActive && !Off.Contains(TEXT("cameras"));
	const FTransform T = Base()->GetComponentTransform();
	const bool bThere = Stealth && !Stealth->Figure().bGone && Stealth->Figure().Pawn.IsValid();
	for (FEye& E : Watching)
	{
		UStaticMeshComponent* H = E.Head.Get();
		UPointLightComponent* L = E.Lamp.Get();
		if (!H || !L)
		{
			continue;
		}
		if (L->IsVisible() != bOn)
		{
			L->SetVisibility(bOn);
		}
		if (!bOn)
		{
			E.Sure = 0.f;
			H->SetRelativeRotation(FRotator(-48.f, E.Yaw, 0.f));
			continue;
		}
		const FVector From = T.TransformPosition(E.Def.At);
		E.bSees = false;
		if (bThere)
		{
			const FVector To = Stealth->Figure().Point[1] - From;
			const double Far = To.Size();
			const float Aside = FMath::Abs(FRotator::NormalizeAxis(To.Rotation().Yaw - GetOwner()->GetActorRotation().Yaw - E.Yaw));
			if (Far < E.Def.Range && Aside < HalfView)
			{
				const float S = Share(From);
				if (S > 0.3f)
				{
					E.bSees = true;
					const float Near = 1.f - 0.65f * float(Far / E.Def.Range);
					E.Sure += Dt / Needs * S * Near * FMath::Clamp(Stealth->Figure().Light * 1.4f, 0.35f, 1.f) * Stealth->Figure().Low;
				}
			}
		}
		E.Rest = FMath::Max(E.Rest - Dt, 0.f);
		if (!E.bSees)
		{
			E.Sure = FMath::Max(E.Sure - Dt * 0.4f, 0.f);
			// it goes to and fro and waits a little at both ends
			E.Clock += Dt;
			const float A = FMath::Sin(E.Clock * UE_TWO_PI / FMath::Max(E.Def.Seconds, 1.f)) * 1.25f;
			E.Yaw = FMath::FInterpTo(E.Yaw, E.Def.Yaw + FMath::Clamp(A, -1.f, 1.f) * E.Def.Arc * 0.5f, Dt, 3.f);
		}
		else if (E.Sure >= 1.f)
		{
			E.Sure = 1.f;
			if (E.Rest <= 0.f)
			{
				E.Rest = Rests;
				OnSaw.Broadcast(E.Def.Zone, Stealth->Figure().Point[0], true);
			}
		}
		H->SetRelativeRotation(FRotator(-16.f, E.Yaw, 0.f));
		L->SetRelativeLocation(E.Def.At + FRotator(0, E.Yaw, 0).Vector() * 42. + FVector(0, 0, 16));
		L->SetLightColor(E.Sure > 0.95f ? Alarm : E.Sure > 0.12f ? Doubt : Calm);
	}
}

float UDHStationWatch::MostSure() const
{
	float M = 0.f;
	for (const FEye& E : Watching)
	{
		M = FMath::Max(M, E.Sure);
	}
	return M;
}

FString UDHStationWatch::Report() const
{
	int32 Follow = 0, Lit = 0, See = 0;
	for (const FCone& C : All)
	{
		Follow += C.bFollows ? 1 : 0;
		Lit += C.Lamp.IsValid() && C.Lamp->IsVisible() ? 1 : 0;
	}
	for (const FEye& E : Watching)
	{
		See += E.bSees ? 1 : 0;
	}
	return FString::Printf(TEXT("watch: %d cones, %d lit, %d follow her; %d cameras, %d see her, surest %.2f; off: %s"), All.Num(), Lit, Follow, Watching.Num(), See, MostSure(), *FString::JoinBy(Off, TEXT(" "), [](FName N) { return N.ToString(); }));
}

#undef LOCTEXT_NAMESPACE
