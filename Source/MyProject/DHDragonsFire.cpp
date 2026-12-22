#include "DHDragonsFire.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/LineBatchComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DHBlast.h"
#include "DHCombatDraw.h"
#include "DHFlashLight.h"
#include "DHMech.h"
#include "DHMechWeapon.h"
#include "DHVehicleAnimInstance.h"
#include "DHTitleSubsystem.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialParameterCollection.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"

static const FLinearColor DragonPale(1.f, 0.93f, 0.62f), DragonViolet(0.20f, 0.17f, 1.f), DragonRed(1.f, 0.05f, 0.03f);

/** A crooked line from A to B, broken in the middle again and again. */
static void DragonCrack(TArray<FVector>& Out, const FVector& A, const FVector& B, float Loose, int32 Depth)
{
	if (Depth == 0)
	{
		Out.Add(B);
		return;
	}
	const FVector M = (A + B) * 0.5f + FMath::VRand() * (B - A).Size() * Loose;
	DragonCrack(Out, A, M, Loose, Depth - 1);
	DragonCrack(Out, M, B, Loose, Depth - 1);
}

static void DragonLine(UWorld* W, const TArray<FVector>& P, const FLinearColor& Colour, float Width, float Life)
{
	if (ULineBatchComponent* L = W->GetLineBatcher(UWorld::ELineBatcherType::World))
	{
		for (int32 i = 0; i + 1 < P.Num(); ++i)
		{
			L->DrawLine(P[i], P[i + 1], Colour, SDPG_World, Width, Life);
		}
	}
}

// ---------------------------------------------------------------------------------------------- the blast
static TMap<TWeakObjectPtr<const UWorld>, TPair<double, FVector>> DragonLast;

static UMaterialParameterCollection* DragonWeather()
{
	static UMaterialParameterCollection* C = nullptr;
	if (!C)
	{
		C = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/DragonsHeaven/Materials/MPC_DH_Weather.MPC_DH_Weather"));
		if (C)
		{
			C->AddToRoot();
		}
	}
	return C;
}

ADHDragonBlast::ADHDragonBlast()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	const auto Ball = [this](const TCHAR* Name)
	{
		UStaticMeshComponent* C = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		C->SetupAttachment(RootComponent);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCastShadow(false);
		C->bReceivesDecals = false;
		return C;
	};
	Dome = Ball(TEXT("Dome"));
	Halo = Ball(TEXT("Halo"));
	Shock = Ball(TEXT("Shock"));
	static const TCHAR* Names[] = {TEXT("PuffsA"), TEXT("PuffsB"), TEXT("PuffsC")};
	for (int32 i = 0; i < 3; ++i)
	{
		Puffs[i] = CreateDefaultSubobject<UInstancedStaticMeshComponent>(Names[i]);
		Puffs[i]->SetupAttachment(RootComponent);
		Puffs[i]->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Puffs[i]->SetGenerateOverlapEvents(false);
		Puffs[i]->bReceivesDecals = false;
		Puffs[i]->NumCustomDataFloats = 4;
	}
}

float ADHDragonBlast::SinceLast(const UWorld* World, FVector& Where)
{
	const TPair<double, FVector>* L = DragonLast.Find(World);
	if (!L)
	{
		return 1000.f;
	}
	Where = L->Value;
	return World->GetTimeSeconds() - L->Key;
}

ADHDragonBlast* ADHDragonBlast::Set(UWorld* World, const FVector& At, AActor* Causer)
{
	FActorSpawnParameters P;
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ADHDragonBlast* B = World->SpawnActor<ADHDragonBlast>(At, FRotator::ZeroRotator, P);
	if (!B)
	{
		return nullptr;
	}
	B->Causer = Causer;
	for (auto It = DragonLast.CreateIterator(); It; ++It)
	{
		if (!It.Key().IsValid())
		{
			It.RemoveCurrent();
		}
	}
	DragonLast.Add(World, {World->GetTimeSeconds(), At});

	// ---- the light: too much to look at, then a ragged ball of pale fire inside a violet glow
	UStaticMeshComponent* Parts[3] = {B->Dome, B->Halo, B->Shock};
	static const TCHAR* Mats[3] = {TEXT("M_DH_DragonDome"), TEXT("M_DH_DragonHalo"), TEXT("M_DH_DragonShock")};
	for (int32 i = 0; i < 3; ++i)
	{
		Parts[i]->SetStaticMesh(FDHStock::Mesh(TEXT("SM_DH_Dome")));
		if (UMaterialInterface* M = FDHStock::Material(Mats[i]))
		{
			B->Paint[i] = UMaterialInstanceDynamic::Create(M, B);
			Parts[i]->SetMaterial(0, B->Paint[i]);
		}
		Parts[i]->SetWorldScale3D(FVector(1.f));
	}
	if (ADHFlashLight* F = World->SpawnActor<ADHFlashLight>(At + FVector(0, 0, 3000.f), FRotator::ZeroRotator))
	{
		F->Begin(60.f, 70000.f, 3.2f);
	}
	for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
	{
		if (APlayerController* C = It->Get(); C && C->IsLocalController() && C->PlayerCameraManager)
		{
			FVector Eye;
			FRotator R;
			C->GetPlayerViewPoint(Eye, R);
			const float Toward = FMath::GetMappedRangeValueClamped(FVector2f(-0.3f, 0.7f), FVector2f(0.25f, 0.95f), static_cast<float>((At - Eye).GetSafeNormal() | R.Vector()));
			C->PlayerCameraManager->StartCameraFade(Toward, 0.f, 1.1f, DragonPale, false, false);
		}
	}
	if (UNiagaraSystem* N = FDHStock::Fx(TEXT("NS_DH_DragonBurst")))
	{
		UNiagaraFunctionLibrary::SpawnSystemAtLocation(World, N, At);
	}
	FDHStock::Play(World, TEXT("SW_DH_DragonCrack"), At, 1.f, 1.f, 150000.f);
	FDHStock::Play(World, TEXT("SW_DH_DragonBlast"), At, 1.2f, 1.f, 200000.f);
	FDHStock::Shake(World, At, 3.2f, 90000.f);
	FDHStock::Shake(World, At, 2.6f, 120000.f, true);

	// ---- the sand
	if (UDHBlastSubsystem* S = UDHBlastSubsystem::Get(World))
	{
		const FDHBlastTier& T = UDHBlastSubsystem::Tier(EDHBlastTier::Dragon);
		S->Harm(At + FVector(0, 0, 200.f), T.Radius, T.Damage, T.Push, Causer);
		S->Wave(At, T.WaveRadius, T.WaveHeight, T.WaveTime, T.Damage * 0.35f, T.Push, Causer);
		S->Wave(At, T.WaveRadius * 0.72f, T.WaveHeight * 0.65f, T.WaveTime * 0.95f, 0.f, 0.f, Causer, 1.3f);
		S->Wave(At, T.WaveRadius * 0.46f, T.WaveHeight * 0.42f, T.WaveTime * 0.85f, 0.f, 0.f, Causer, 3.1f);
		S->Crater(At, T.Crater, 1.f, 420.f);
		S->Clods(At, T.Clods, 7500.f, 150.f, FVector(0, 0, 0.35f));
		S->Linger(At, 13000.f, 46.f, 14.f);
	}

	// ---- the tower: every ball of dust has its place in it from the start
	for (int32 i = 0; i < 3; ++i)
	{
		static const TCHAR* Names[] = {TEXT("SM_DH_Puff1"), TEXT("SM_DH_Puff2"), TEXT("SM_DH_Puff3")};
		B->Puffs[i]->SetStaticMesh(FDHStock::Mesh(Names[i]));
	}
	static const int32 Many[4] = {104, 58, 64, 30};
	for (uint8 p = 0; p < 4; ++p)
	{
		for (int32 i = 0; i < Many[p]; ++i)
		{
			FBall Q;
			Q.Part = p;
			Q.Kind = FMath::RandHelper(3);
			Q.Around = (i * 0.618034f + FMath::FRand() * 0.12f) * UE_TWO_PI;
			Q.Along = (i + FMath::FRand()) / Many[p];
			Q.Size = FMath::FRandRange(0.72f, 1.28f);
			Q.Pace = FMath::FRandRange(0.8f, 1.2f);
			Q.Grain = FMath::FRand();
			Q.Turn = FQuat(FMath::VRand(), FMath::FRand() * UE_TWO_PI);
			Q.Slot = B->Puffs[Q.Kind]->AddInstance(FTransform(FQuat::Identity, At, FVector(0.01f)), true);
			B->Balls.Add(Q);
		}
	}
	B->SetLifeSpan(66.f);
	return B;
}

void ADHDragonBlast::Haze(float Share)
{
	UMaterialParameterCollection* C = DragonWeather();
	if (!C)
	{
		return;
	}
	if (NormalHaze < 0.f)
	{
		NormalHaze = UKismetMaterialLibrary::GetScalarParameterValue(this, C, TEXT("HazeDensity"));
		NormalMax = UKismetMaterialLibrary::GetScalarParameterValue(this, C, TEXT("HazeMax"));
	}
	UKismetMaterialLibrary::SetScalarParameterValue(this, C, TEXT("HazeDensity"), NormalHaze * (1.f + 5.f * Share));
	UKismetMaterialLibrary::SetScalarParameterValue(this, C, TEXT("HazeMax"), FMath::Lerp(NormalMax, 0.985f, Share));
}

void ADHDragonBlast::EndPlay(const EEndPlayReason::Type Reason)
{
	if (NormalHaze >= 0.f)
	{
		Haze(0.f);
	}
	Super::EndPlay(Reason);
}

void ADHDragonBlast::Cloud(float DeltaTime)
{
	const FVector At = GetActorLocation();
	const auto Ease = [](float T, float Time) { return 1.f - FMath::Exp(-FMath::Max(T, 0.f) / Time); };
	// the cap climbs and spreads, quick at first; the stem follows it up; the skirt runs out over the ground
	const float Up = 2200.f + 15500.f * Ease(Age - 0.5f, 7.5f) + 55.f * Age;
	const float Wide = 2600.f + 6900.f * Ease(Age - 0.8f, 6.f) + 60.f * Age;
	const float Thick = 1300.f + 2900.f * Ease(Age - 0.6f, 6.f);
	const float Skirt = 2500.f + 15500.f * Ease(Age - 0.3f, 5.f);
	const float Roll = 2.1f * Ease(Age, 9.f) * 4.2f + Age * 0.16f;
	const float Heat = FMath::Clamp(1.f - (Age - 1.2f) / 8.5f, 0.f, 1.f);
	const FVector Drift = FVector(0.35f, 0.94f, 0.f) * 38.f * FMath::Square(FMath::Max(Age - 6.f, 0.f)) * 0.22f;
	TArray<FTransform> Out[3];
	TArray<FVector4f> Data[3];
	for (int32 k = 0; k < 3; ++k)
	{
		Out[k].SetNum(Puffs[k]->GetInstanceCount());
		Data[k].SetNum(Out[k].Num());
	}
	for (const FBall& B : Balls)
	{
		const FVector Dir(FMath::Cos(B.Around), FMath::Sin(B.Around), 0.f);
		FVector P;
		float Size, Hot, Wear, Tone = 0.f, Show;
		if (B.Part == 0)
		{
			// the cap is a ring that keeps rolling: up through the middle, out over the top, down at the rim and back in under
			const float A = B.Along * UE_TWO_PI + Roll * B.Pace;
			const float r = Wide * 0.56f + Thick * 1.15f * FMath::Cos(-A);
			P = Dir * r + FVector(0, 0, Up + Thick * 0.92f * FMath::Sin(-A) + Thick * 0.35f);
			Size = Thick * 1.05f * B.Size;
			// it burns on the underside and in the middle, where the fire still is
			Hot = Heat * FMath::Clamp(0.75f - 0.6f * FMath::Sin(-A) - 0.35f * FMath::Cos(-A), 0.05f, 1.f);
			Show = Ease(Age - 0.35f, 0.7f);
			Wear = FMath::Clamp((Age - 34.f - 8.f * B.Grain) / 20.f, 0.f, 1.f);
			Tone = 0.35f;
		}
		else if (B.Part == 1)
		{
			// the stem is drawn up without end, wide at the foot, thin in the middle, wide again where the cap takes it in
			const float T = FMath::Frac(B.Along + Age * 0.050f * B.Pace);
			const float r = 900.f + 2300.f * FMath::Pow(1.f - T, 3.f) + 1500.f * FMath::Pow(T, 5.f) + 14.f * Age;
			P = FRotator(0, Age * 7.f * B.Pace, 0).RotateVector(Dir) * r * (0.55f + 0.45f * B.Grain) + FVector(0, 0, T * Up);
			Size = (1150.f + 900.f * FMath::Pow(1.f - T, 2.f) + 700.f * T * T) * B.Size;
			Hot = Heat * FMath::Clamp(0.35f + 0.5f * T, 0.f, 1.f);
			Show = Ease(Age - 0.5f, 1.f) * FMath::Clamp(FMath::Min(T, 1.f - T) * 9.f, 0.12f, 1.f);
			Wear = FMath::Clamp((Age - 28.f - 7.f * B.Grain - 6.f * (1.f - T)) / 18.f, 0.f, 1.f);
			Tone = 0.55f;
		}
		else if (B.Part == 2)
		{
			const float r = Skirt * (0.28f + 0.72f * B.Along);
			P = Dir * r;
			P.Z = FMath::Sin(B.Around * 3.f + Age * 0.5f) * 120.f + 260.f;
			Size = (900.f + 1500.f * Ease(Age - 0.4f, 5.f)) * B.Size * FMath::Lerp(1.15f, 0.7f, B.Along);
			Hot = Heat * 0.35f * (1.f - B.Along);
			Show = Ease(Age - 0.25f, 0.8f);
			Wear = FMath::Clamp((Age - 15.f - 12.f * (1.f - B.Along) - 5.f * B.Grain) / 16.f, 0.f, 1.f);
			Tone = 0.f;
		}
		else
		{
			// a thin collar of cloud pressed out of the air as the cap goes up through it
			const float r = Wide * (0.55f + 0.5f * Ease(Age - 4.f, 4.f)) * (0.9f + 0.2f * B.Grain);
			P = Dir * r + FVector(0, 0, Up * 0.62f + 240.f * FMath::Sin(B.Around * 5.f));
			Size = 1250.f * B.Size * (0.6f + 0.6f * Ease(Age - 4.f, 5.f));
			Hot = 0.f;
			Show = Ease(Age - 3.4f, 1.2f);
			Wear = FMath::Clamp((Age - 13.f - 5.f * B.Grain) / 9.f, 0.f, 1.f);
			Tone = 0.15f;
		}
		const float High = P.Z / 15000.f;
		P += Drift * High;
		const FQuat Turn = FQuat(FVector(-Dir.Y, Dir.X, 0.f), B.Part == 0 ? Roll * B.Pace : Age * 0.12f) * B.Turn;
		Out[B.Kind][B.Slot] = FTransform(Turn, At + P, FVector(FMath::Max(Size * Show * 0.01f * (B.Part == 2 ? 1.f : 1.12f), 0.01f)) * FVector(1, 1, B.Part == 2 ? 0.55f : B.Part == 3 ? 0.3f : 0.9f));
		Data[B.Kind][B.Slot] = FVector4f(Hot, Wear, Tone, B.Grain);
	}
	for (int32 k = 0; k < 3; ++k)
	{
		if (Out[k].Num())
		{
			for (int32 i = 0; i < Data[k].Num(); ++i)
			{
				Puffs[k]->SetCustomData(i, TArrayView<const float>(&Data[k][i].X, 4), false);
			}
			Puffs[k]->BatchUpdateInstancesTransforms(0, Out[k], true, true, true);
		}
	}
}

void ADHDragonBlast::Lightning(float DeltaTime)
{
	UWorld* W = GetWorld();
	NextBolt -= DeltaTime;
	if (NextBolt <= 0.f && Age < 15.f)
	{
		NextBolt = FMath::FRandRange(0.03f, 0.16f) * (1.f + Age * 0.35f);
		const FVector At = GetActorLocation();
		const float R = 9000.f * (1.f - FMath::Exp(-Age / 0.5f)), Up = Age < 3.f ? 0.f : 2200.f + 15500.f * (1.f - FMath::Exp(-(Age - 0.5f) / 7.5f));
		FVector A = FMath::VRand();
		A.Z = FMath::Abs(A.Z);
		FVector From, To;
		if (Age < 3.f)
		{
			// out of the ball of fire and down into the desert
			From = At + A * R * 0.85f;
			To = At + A.GetSafeNormal2D() * R * FMath::FRandRange(1.1f, 1.9f);
		}
		else
		{
			// round the cloud
			From = At + FVector(0, 0, Up) + A * 7000.f;
			To = At + FVector(0, 0, Up * FMath::FRandRange(0.2f, 0.9f)) + FMath::VRand() * 5200.f;
		}
		FBolt B;
		B.Points.Add(From);
		DragonCrack(B.Points, From, To, 0.17f, 5);
		B.Left = FMath::FRandRange(0.06f, 0.18f);
		B.Width = FMath::FRandRange(24.f, 60.f);
		Bolts.Add(B);
		if (FMath::FRand() < 0.6f)
		{
			// a fork
			const FVector Fork = B.Points[FMath::RandRange(6, 22)];
			FBolt C;
			C.Points.Add(Fork);
			DragonCrack(C.Points, Fork, Fork + ((To - From).GetSafeNormal() + FMath::VRand() * 0.8f) * R * 0.5f, 0.2f, 4);
			C.Left = B.Left;
			C.Width = B.Width * 0.55f;
			Bolts.Add(C);
		}
		if (FMath::FRand() < 0.25f)
		{
			FDHStock::Play(this, TEXT("SW_DH_Spark"), From, 0.8f, 0.6f, 90000.f);
		}
	}
	for (int32 i = Bolts.Num() - 1; i >= 0; --i)
	{
		Bolts[i].Left -= DeltaTime;
		DragonLine(W, Bolts[i].Points, DragonRed * 14.f, Bolts[i].Width, DeltaTime * 1.5f);
		if (Bolts[i].Left <= 0.f)
		{
			Bolts.RemoveAtSwap(i);
		}
	}
}

void ADHDragonBlast::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Age += DeltaTime;
	const FVector At = GetActorLocation();
	const auto Show = [this](UStaticMeshComponent* C, int32 i, float Radius, float Wear, bool bOn)
	{
		C->SetVisibility(bOn && Paint[i]);
		if (bOn && Paint[i])
		{
			// the dome mesh is one metre in radius
			C->SetWorldScale3D(FVector(Radius * 0.01f));
			Paint[i]->SetScalarParameterValue(TEXT("Wear"), FMath::Clamp(Wear, 0.f, 1.f));
			Paint[i]->SetScalarParameterValue(TEXT("Age"), Age);
		}
	};
	const float R = 9000.f * (1.f - FMath::Pow(1.f - FMath::Clamp(Age / 1.7f, 0.f, 1.f), 3.2f)) + 260.f * Age;
	Show(Dome, 0, R, (Age - 1.1f) / 3.6f, Age < 4.8f);
	Show(Halo, 1, R * 1.75f, Age / 5.2f, Age < 5.2f);
	Show(Shock, 2, 1500.f + 26000.f * FMath::Clamp(Age / 1.9f, 0.f, 1.f), Age / 1.9f, Age < 1.9f);
	Cloud(DeltaTime);
	Lightning(DeltaTime);

	// sand that went up comes down again all round
	NextRain -= DeltaTime;
	if (NextRain <= 0.f && Age < 17.f)
	{
		NextRain = 0.12f;
		if (UDHBlastSubsystem* S = UDHBlastSubsystem::Get(this))
		{
			const float A = FMath::FRand() * UE_TWO_PI, D = FMath::FRandRange(3500.f, 17000.f);
			FVector G, N;
			if (FDHStock::Ground(GetWorld(), At + FVector(FMath::Cos(A), FMath::Sin(A), 0.f) * D, G, N, 6000.f, 12000.f))
			{
				S->Wave(G, FMath::FRandRange(500.f, 1100.f), FMath::FRandRange(60.f, 130.f), 0.8f);
				S->Clods(G, 3, 900.f, 30.f);
			}
		}
	}

	// the air fills with it: whoever is inside sees little, and it clears slowly
	const APlayerController* P = GetWorld()->GetFirstPlayerController();
	if (P && P->PlayerCameraManager)
	{
		const float Away = FVector::Dist(P->PlayerCameraManager->GetCameraLocation(), At);
		const float Reached = FMath::Clamp((Age * 5200.f - Away) / 6000.f + 0.2f, 0.f, 1.f), Near = FMath::Clamp(1.f - (Away - 12000.f) / 34000.f, 0.f, 1.f);
		Haze(0.8f * Reached * Near * FMath::SmoothStep(0.5f, 6.f, Age) * (1.f - FMath::SmoothStep(20.f, 62.f, Age)));
	}
}

// ---------------------------------------------------------------------------------------------- the bolt
ADHDragonBolt::ADHDragonBolt()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics;
	Head = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Head"));
	RootComponent = Head;
	Head->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Head->SetCastShadow(false);
}

ADHDragonBolt* ADHDragonBolt::Send(AActor* From, const FVector& At, const FVector& Way)
{
	FActorSpawnParameters P;
	P.Owner = From;
	P.Instigator = Cast<APawn>(From);
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ADHDragonBolt* B = From->GetWorld()->SpawnActor<ADHDragonBolt>(At, Way.Rotation(), P);
	if (B)
	{
		B->V = Way.GetSafeNormal() * 42000.f;
		B->Start = At;
		B->Head->SetStaticMesh(FDHStock::Mesh(TEXT("SM_DH_Dome")));
		if (UMaterialInterface* M = FDHStock::Material(TEXT("M_DH_DragonDome")))
		{
			B->Head->SetMaterial(0, UMaterialInstanceDynamic::Create(M, B));
		}
		B->SetActorScale3D(FVector(2.6f, 1.5f, 1.5f));
		if (UNiagaraSystem* N = FDHStock::Fx(TEXT("NS_DH_TrailSiege")))
		{
			B->Smoke = UNiagaraFunctionLibrary::SpawnSystemAttached(N, B->Head, NAME_None, FVector::ZeroVector, FRotator::ZeroRotator, EAttachLocation::KeepRelativeOffset, false);
			if (B->Smoke)
			{
				B->Smoke->SetUsingAbsoluteScale(true);
				B->Smoke->SetVariableFloat(TEXT("Size"), 420.f);
				B->Smoke->SetVariableFloat(TEXT("Rate"), 260.f);
			}
		}
	}
	return B;
}

void ADHDragonBolt::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Age += DeltaTime;
	const FVector From = GetActorLocation();
	V.Z += GetWorld()->GetGravityZ() * 0.4f * DeltaTime;
	FVector To = From + V * DeltaTime;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHDragon), true, this);
	Q.AddIgnoredActor(GetOwner());
	if (GetOwner())
	{
		TArray<AActor*> Hung;
		GetOwner()->GetAttachedActors(Hung);
		Q.AddIgnoredActors(Hung);
	}
	FHitResult H;
	const bool bHit = GetWorld()->LineTraceSingleByChannel(H, From, To, ECC_Visibility, Q);
	To = bHit ? FVector(H.ImpactPoint) : To;
	SetActorLocationAndRotation(To, V.Rotation());
	Gone += (To - From).Size();
	const FVector End = To - V.GetSafeNormal() * FMath::Min(Gone, 9000.f);
	if (IsValid(Tail))
	{
		Tail->Hold(End, To, 170.f);
	}
	else
	{
		Tail = ADHBeam::Draw(GetWorld(), End, To, 170.f, 0.5f, DragonPale, DragonViolet);
	}
	// red threads crawl along it, and the sand under its path leaps up
	TArray<FVector> Thread;
	Thread.Add(End);
	DragonCrack(Thread, End, To, 0.07f, 4);
	DragonLine(GetWorld(), Thread, DragonRed * 12.f, 14.f, DeltaTime * 1.5f);
	SinceWave += (To - From).Size();
	FVector G, N;
	if (SinceWave > 1700.f && FDHStock::Ground(GetWorld(), To, G, N, 50.f, 1600.f))
	{
		SinceWave = 0.f;
		if (UDHBlastSubsystem* B = UDHBlastSubsystem::Get(this))
		{
			B->Wave(G, 1300.f, 190.f, 1.f);
		}
	}
	if (bHit || Age > 5.f)
	{
		if (Smoke)
		{
			Smoke->DetachFromComponent(FDetachmentTransformRules::KeepWorldTransform);
			Smoke->SetAutoDestroy(true);
			Smoke->Deactivate();
			Smoke->Rename(nullptr, GetWorld()->GetWorldSettings(), REN_DontCreateRedirectors);
			Smoke = nullptr;
		}
		// it always comes down on the sand, even if a machine stopped it in the air
		FVector Place = To;
		FDHStock::Ground(GetWorld(), To, Place, N, 200.f, 30000.f);
		ADHDragonBlast::Set(GetWorld(), Place, GetOwner());
		Destroy();
	}
}

// ---------------------------------------------------------------------------------------------- the gun
ADHDragonsFire::ADHDragonsFire()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics;
	Mesh = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Mesh"));
	RootComponent = Mesh;
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetAnimInstanceClass(UDHVehicleAnimInstance::StaticClass());
	Mesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	Mesh->bComponentUseFixedSkelBounds = true;
	Mesh->SetRenderCustomDepth(true);
	Mesh->SetCustomDepthStencilValue(2);
}

ADHDragonsFire* ADHDragonsFire::Make(AActor* InBearer, bool bOnMech)
{
	UWorld* W = InBearer ? InBearer->GetWorld() : nullptr;
	if (!W)
	{
		return nullptr;
	}
	const TSubclassOf<ADHDragonsFire> Kind = LoadClass<ADHDragonsFire>(nullptr, TEXT("/Game/DragonsHeaven/Weapons/DragonsFire/BP_DH_DragonsFire.BP_DH_DragonsFire_C"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	FActorSpawnParameters P;
	P.Owner = InBearer;
	P.Instigator = Cast<APawn>(InBearer);
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ADHDragonsFire* D = W->SpawnActorDeferred<ADHDragonsFire>(Kind ? Kind.Get() : ADHDragonsFire::StaticClass(), FTransform(InBearer->GetActorLocation()), InBearer, Cast<APawn>(InBearer), ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	if (D)
	{
		D->Bearer = InBearer;
		D->bMech = bOnMech;
		D->FinishSpawning(FTransform(InBearer->GetActorRotation(), InBearer->GetActorLocation()));
	}
	return D;
}

void ADHDragonsFire::BeginPlay()
{
	Super::BeginPlay();
	Gate.X = 1.f;
	Slide.X = 1.f;
	Hood.X = 1.f;
	Pitch = bMech ? 24.f : -14.f;
	HudHandle = AHUD::OnHUDPostRender.AddUObject(this, &ADHDragonsFire::OnHud);
	if (!bMech)
	{
		Mesh->SetWorldScale3D(FVector(HandScale));
		Mesh->HideBoneByName(TEXT("mount"), PBO_None);
	}
	if (UNiagaraSystem* N = FDHStock::Fx(TEXT("NS_DH_MechJet")))
	{
		for (int32 i = 0; i < 3; ++i)
		{
			UNiagaraComponent* C = UNiagaraFunctionLibrary::SpawnSystemAttached(N, Mesh, NAME_None, FVector::ZeroVector, FRotator::ZeroRotator, EAttachLocation::KeepRelativeOffset, false);
			if (C)
			{
				C->SetUsingAbsoluteLocation(true);
				C->SetUsingAbsoluteRotation(true);
				C->SetUsingAbsoluteScale(true);
				C->SetVariableFloat(TEXT("Rate"), 0.f);
			}
			Vents.Add(C);
		}
	}
	FDHStock::Play(this, TEXT("SW_DH_Brace"), GetActorLocation(), 0.8f, 1.1f, 9000.f);
}

void ADHDragonsFire::EndPlay(const EEndPlayReason::Type Reason)
{
	AHUD::OnHUDPostRender.Remove(HudHandle);
	if (Light)
	{
		Light->DestroyComponent();
	}
	Super::EndPlay(Reason);
}

FVector ADHDragonsFire::At(FName Bone, const FVector& Beside) const
{
	const UDHVehicleAnimInstance* A = Cast<UDHVehicleAnimInstance>(Mesh->GetAnimInstance());
	return A ? Mesh->GetComponentTransform().TransformPosition(A->DeltaOf(Bone).TransformPosition(A->RestOf(Bone).GetLocation() + Beside)) : GetActorLocation();
}

FVector ADHDragonsFire::Bore() const
{
	const UDHVehicleAnimInstance* A = Cast<UDHVehicleAnimInstance>(Mesh->GetAnimInstance());
	return A ? Mesh->GetComponentTransform().TransformVectorNoScale(A->DeltaOf(TEXT("barrel")).TransformVectorNoScale(FVector::ForwardVector)) : GetActorForwardVector();
}

FVector ADHDragonsFire::Grip(int32 Hand) const
{
	return At(Hand ? TEXT("grip_R") : TEXT("grip_L"));
}

void ADHDragonsFire::Begin()
{
	if (Charge > 0.f)
	{
		if (Charge < 0.85f)
		{
			// broken off: it lets go of what it had gathered and wants a little time
			Cool = CoolTime * 0.12f;
			Charge = 0.f;
			FDHStock::Play(this, TEXT("SW_DH_Overheat"), GetActorLocation(), 0.8f, 0.9f, 14000.f);
		}
		return;
	}
	if (Cool <= 0.f && Bearer)
	{
		Charge = 0.001f;
		Pulse = 0.f;
		FDHStock::Play(this, TEXT("SW_DH_DragonCharge"), GetActorLocation(), 1.f, 4.2f / FMath::Max(ChargeTime, 0.5f), 60000.f);
	}
}

void ADHDragonsFire::Place(const FTransform& Seat, const FVector& Aim, float DeltaTime)
{
	Mark = Aim;
	// idle it rides with its nose in the air; to fire it comes down onto the mark
	const FVector Local = Seat.InverseTransformVectorNoScale(Aim - Seat.GetLocation());
	const FRotator To = Local.Rotation();
	const bool bAims = Charge > 0.f || SinceShot < 1.5f;
	const float Rate = bAims ? 75.f : 28.f;
	Yaw = FMath::FInterpConstantTo(Yaw, bAims ? FMath::Clamp(To.Yaw, -75.f, 75.f) : 0.f, DeltaTime, Rate);
	Pitch = FMath::FInterpConstantTo(Pitch, bAims ? FMath::Clamp(To.Pitch, -40.f, 55.f) : 24.f, DeltaTime, Rate);
	const UDHVehicleAnimInstance* A = Cast<UDHVehicleAnimInstance>(Mesh->GetAnimInstance());
	const FVector Foot = A ? A->RestOf(TEXT("mount")).GetLocation() : FVector(-55, 0, -146);
	FTransform T = Seat;
	T.SetLocation(Seat.TransformPosition(-Foot));
	SetActorTransform(T);
	SetActorHiddenInGame(Bearer && Bearer->IsHidden());
}

void ADHDragonsFire::Hold(float DeltaTime)
{
	ACharacter* C = Cast<ACharacter>(Bearer);
	if (!C)
	{
		return;
	}
	SetActorHiddenInGame(C->IsHidden());
	if (C->IsHidden())
	{
		return;
	}
	const APlayerController* P = Cast<APlayerController>(C->GetController());
	FRotator Look = C->GetActorRotation();
	if (P)
	{
		FVector Eye;
		P->GetPlayerViewPoint(Eye, Look);
		const FVector Dir = Look.Vector(), From = Eye + Dir * (FVector::Dist(Eye, C->GetActorLocation()) + 80.f);
		FHitResult H;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(DHDragonAim), true, this);
		Q.AddIgnoredActor(C);
		Mark = GetWorld()->LineTraceSingleByChannel(H, From, From + Dir * 250000.f, ECC_Visibility, Q) ? FVector(H.ImpactPoint) : From + Dir * 250000.f;
	}
	// it is as long as two people: it swings a little behind every step and every turn, and comes up only when it is wanted
	const float Speed = C->GetVelocity().Size2D();
	const bool bAims = Charge > 0.f || SinceShot < 1.5f;
	const FRotator To = (Mark - (C->GetActorLocation() + FVector(0, 0, 20.f))).Rotation();
	const float Ease = 1.f - FMath::Exp(-(bAims ? 7.f : 5.f) * DeltaTime);
	Yaw += FRotator::NormalizeAxis(To.Yaw - Yaw) * Ease;
	Pitch += (FMath::Clamp(FRotator::NormalizeAxis(To.Pitch), -40.f, 55.f) * (bAims ? 1.f : 0.5f) - (bAims ? 0.f : 9.f) - Pitch) * Ease;
	Heave.Step(0.f, 120.f, 11.f, DeltaTime);
	Droop.Step(0.f, 90.f, 9.f, DeltaTime);
	const float Step = FMath::Sin(Clock * 9.f) * FMath::Min(Speed / 300.f, 1.f);
	const FRotator R(Pitch + Droop.X + Step * 0.9f, Yaw, 0.f);
	// the rear grip sits by the right hip; everything else follows from that
	const FVector Hip = C->GetActorLocation() + FRotator(0, Yaw, 0).RotateVector(FVector(6.f, 25.f, 22.f + Step * 1.4f)) - R.Vector() * Heave.X;
	const UDHVehicleAnimInstance* A = Cast<UDHVehicleAnimInstance>(Mesh->GetAnimInstance());
	const FVector Rear = A ? A->RestOf(TEXT("grip_R")).GetLocation() : FVector(-233, 0, 90);
	SetActorTransform(FTransform(R, Hip - R.RotateVector(Rear * HandScale), FVector(HandScale)));
	// she turns with it
	const float Turn = FRotator::NormalizeAxis(Yaw - C->GetActorRotation().Yaw);
	if (bAims || Speed < 40.f)
	{
		C->SetActorRotation(FRotator(0, C->GetActorRotation().Yaw + Turn * (1.f - FMath::Exp(-9.f * DeltaTime)), 0));
	}
}

void ADHDragonsFire::Pose(float DeltaTime)
{
	UDHVehicleAnimInstance* A = Cast<UDHVehicleAnimInstance>(Mesh->GetAnimInstance());
	if (!A)
	{
		return;
	}
	// ---- the order of things: the gate opens, the barrel runs out on its slide, the hood lifts, and it begins to sing
	const float T = Charge * ChargeTime;
	const bool bOpen = Charge > 0.f || SinceShot < 6.f;
	Gate.Step(bOpen && (T > 0.05f || SinceShot < 6.f) ? 0.f : 1.f, 70.f, 13.f, DeltaTime);
	Slide.Step(bOpen && (T > 0.7f || SinceShot < 6.f) ? 0.f : 1.f, 46.f, 9.f, DeltaTime);
	Hood.Step(bOpen && (T > 1.3f || SinceShot < 6.f) ? 0.f : 1.f, 80.f, 9.f, DeltaTime);
	const float Kick = SinceShot < 2.4f ? (SinceShot < 0.05f ? SinceShot / 0.05f : FMath::Square(1.f - (SinceShot - 0.05f) / 2.35f)) : 0.f;
	const float Sing = FMath::Square(FMath::Clamp((Charge - 0.35f) / 0.65f, 0.f, 1.f));
	const FVector Shiver = FMath::VRand() * 2.2f * Sing;
	A->SetBone(TEXT("gate"), FRotator::ZeroRotator, FVector(-95.f, 0.f, 6.f) * Gate.X);
	A->SetBone(TEXT("barrel"), FRotator::ZeroRotator, FVector(-115.f * Slide.X - 62.f * Kick, 0.f, 0.f) + Shiver);
	A->SetBone(TEXT("hood"), FRotator(-9.f * Hood.X + 7.f * Kick + 1.2f * Sing * FMath::Sin(Clock * 60.f), 0, 0));
	// the cooling fins stand up one after the other and stay up while it is hot
	for (int32 i = 1; i <= 3; ++i)
	{
		const float Up = FMath::Clamp((Charge - 0.3f - 0.13f * i) * 7.f, 0.f, 1.f) + (SinceShot < 9.f ? FMath::Clamp((9.f - SinceShot) / 3.f, 0.f, 1.f) : 0.f);
		A->SetBone(*FString::Printf(TEXT("fin_%d_L"), i), FRotator(0, 0, -20.f * FMath::Min(Up, 1.f)));
		A->SetBone(*FString::Printf(TEXT("fin_%d_R"), i), FRotator(0, 0, 20.f * FMath::Min(Up, 1.f)));
	}
	A->SetBone(TEXT("pipes"), FRotator::ZeroRotator, Shiver * 0.6f);
	if (bMech)
	{
		// the whole gun turns about the foot it stands on
		const FVector Foot = A->RestOf(TEXT("mount")).GetLocation(), Body = A->RestOf(TEXT("body")).GetLocation();
		const FQuat Q = FRotator(Pitch, Yaw, 0).Quaternion();
		A->SetBoneQuat(TEXT("mount"), FRotator(0, Yaw, 0).Quaternion());
		A->SetBoneQuat(TEXT("body"), Q, Foot + Q.RotateVector(Body - Foot) - Body - Q.RotateVector(FVector(46.f * Kick, 0, 0)));
	}
}

void ADHDragonsFire::Gather(float DeltaTime)
{
	UWorld* W = GetWorld();
	const float Size = Mesh->GetComponentScale().X, Sing = FMath::Clamp((Charge - 0.25f) / 0.75f, 0.f, 1.f);
	const FVector Mouth = At(TEXT("muzzle"));
	if (!Light)
	{
		if (UNiagaraSystem* N = FDHStock::Fx(TEXT("NS_DH_DragonGather")))
		{
			Light = UNiagaraFunctionLibrary::SpawnSystemAtLocation(W, N, Mouth, FRotator::ZeroRotator, FVector::OneVector, false, false);
		}
	}
	if (Light)
	{
		Light->SetWorldLocation(Mouth);
		Light->SetVariableFloat(TEXT("Rate"), Charge > 0.f ? 10.f + 110.f * Sing : 0.f);
		Light->SetVariableFloat(TEXT("Size"), (90.f + 420.f * Sing) * Size);
		if (Charge > 0.f && !Light->IsActive())
		{
			Light->Activate(true);
		}
		else if (Charge <= 0.f && Light->IsActive())
		{
			Light->Deactivate();
		}
	}
	// ---- what it breathes out behind, and what comes off it for a while after the shot
	const float Out = Charge > 0.f ? Sing : FMath::Clamp(1.f - SinceShot / 7.f, 0.f, 1.f) * 0.8f;
	for (int32 i = 0; i < Vents.Num(); ++i)
	{
		if (Vents[i])
		{
			Vents[i]->SetWorldLocationAndRotation(At(*FString::Printf(TEXT("jet_%d"), i + 1)), (-Bore()).Rotation());
			Vents[i]->SetVariableFloat(TEXT("Rate"), Out > 0.03f ? 12.f + 60.f * Out : 0.f);
			Vents[i]->SetVariableFloat(TEXT("Speed"), (400.f + 2400.f * Out) * Size);
			Vents[i]->SetVariableFloat(TEXT("Size"), 95.f * Size * (0.4f + Out));
		}
	}
	if (Charge <= 0.f)
	{
		return;
	}
	// ---- red threads crawl over the barrel, more and more of them
	if (FMath::FRand() < DeltaTime * (6.f + 46.f * Sing) * (Sing > 0.f ? 1.f : 0.f))
	{
		const FVector Side = FVector(0, FMath::FRandRange(-90.f, 90.f), FMath::FRandRange(-90.f, 110.f));
		const FVector A = At(TEXT("barrel"), FVector(FMath::FRandRange(0.f, 420.f), 0, 0) + Side), B = FMath::FRand() < 0.35f ? Mouth + FMath::VRand() * 330.f * Size * (0.5f + Sing) : At(TEXT("barrel"), FVector(FMath::FRandRange(0.f, 460.f), 0, 0) - Side * 0.7f);
		TArray<FVector> P;
		P.Add(A);
		DragonCrack(P, A, B, 0.2f, 4);
		DragonLine(W, P, DragonRed * 12.f, 5.f * FMath::Max(Size, 0.4f), 0.07f);
		if (FMath::FRand() < 0.3f)
		{
			FDHStock::Play(this, TEXT("SW_DH_Spark"), A, 0.5f, 1.2f, 12000.f);
		}
	}
	// ---- the ground feels it: rings of sand run out from under whoever holds it, closer and closer together
	Pulse -= DeltaTime;
	if (Pulse <= 0.f && Charge > 0.2f)
	{
		Pulse = FMath::Lerp(0.95f, 0.22f, Sing);
		FVector G, N;
		if (UDHBlastSubsystem* B = UDHBlastSubsystem::Get(this); B && FDHStock::Ground(W, Bearer->GetActorLocation(), G, N, 50.f, 1500.f))
		{
			B->Wave(G, (700.f + 1100.f * Sing) * (bMech ? 1.5f : 1.f), (26.f + 60.f * Sing) * (bMech ? 1.5f : 1.f), 0.9f);
		}
		FDHStock::Shake(this, Mouth, 0.15f + 0.4f * Sing, 5000.f);
	}
}

void ADHDragonsFire::Fire()
{
	UWorld* W = GetWorld();
	const FVector Mouth = At(TEXT("muzzle")), Way = Bore();
	const float Size = Mesh->GetComponentScale().X;
	// as true as its barrel: if it is still swinging round when it is full, that is where the bolt goes
	const FVector Want = (Mark - Mouth).GetSafeNormal(UE_SMALL_NUMBER, Way);
	const float Off = FMath::Acos(FMath::Clamp<float>(Want | Way, -1.f, 1.f)), Most = FMath::DegreesToRadians(8.f);
	const FVector Dir = Off < Most ? Want : FQuat::Slerp(Way.ToOrientationQuat(), Want.ToOrientationQuat(), Most / Off).GetForwardVector();
	Charge = 0.f;
	Cool = CoolTime;
	SinceShot = 0.f;
	ADHDragonBolt::Send(Bearer, Mouth, Dir);
	if (UNiagaraSystem* N = FDHStock::Fx(TEXT("NS_DH_DragonMuzzle")))
	{
		if (UNiagaraComponent* C = UNiagaraFunctionLibrary::SpawnSystemAtLocation(W, N, Mouth, Dir.Rotation()))
		{
			C->SetVariableFloat(TEXT("Size"), 1500.f * FMath::Max(Size, 0.5f));
		}
	}
	ADHBeam::Draw(W, Mouth, Mouth + Dir * 5200.f, 260.f * FMath::Max(Size, 0.5f), 0.45f, DragonPale, DragonViolet);
	for (int32 i = 0; i < 9; ++i)
	{
		TArray<FVector> P;
		P.Add(Mouth);
		DragonCrack(P, Mouth, Mouth + (Dir + FMath::VRand() * 0.75f) * FMath::FRandRange(700.f, 2600.f), 0.17f, 5);
		DragonLine(W, P, DragonRed * 14.f, 11.f, 0.16f);
	}
	if (ADHFlashLight* F = W->SpawnActor<ADHFlashLight>(Mouth + Dir * 200.f, FRotator::ZeroRotator))
	{
		F->Begin(16.f, 16000.f, 0.7f);
	}
	FDHStock::Play(this, TEXT("SW_DH_DragonFire"), Mouth, 1.2f, 1.f, 160000.f);
	FDHStock::Shake(this, Mouth, 2.4f, 16000.f);
	FVector G, N;
	if (UDHBlastSubsystem* B = UDHBlastSubsystem::Get(this))
	{
		if (FDHStock::Ground(W, Mouth, G, N, 50.f, 1800.f))
		{
			B->Wave(G, 4200.f, 330.f, 2.2f);
			B->Clods(G, 26, 2200.f, 24.f, Dir * 0.3f);
		}
		for (int32 i = 0; i < 16; ++i)
		{
			B->Puff(Mouth + FMath::VRand() * 120.f, (-Dir + FMath::VRand() * 0.9f) * FMath::FRandRange(900.f, 3600.f), 240.f, 2.6f, 0.6f, 120.f, 0.f, 0.f);
		}
	}
	// ---- what it does to whoever fired it
	if (ADHMech* M = Cast<ADHMech>(Bearer))
	{
		M->Recoil(Dir, 1150.f, 2.2f);
		M->Plant(1.6f);
		M->AddHeat(100.f);
		M->Behold(3.1f, 11.f, Mark);
	}
	else if (ACharacter* C = Cast<ACharacter>(Bearer))
	{
		C->LaunchCharacter(-Dir.GetSafeNormal2D() * 720.f + FVector(0, 0, 170.f), true, true);
		Heave.V += 260.f;
		Droop.V += 150.f;
	}
}

void ADHDragonsFire::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (!IsValid(Bearer))
	{
		Destroy();
		return;
	}
	Clock += DeltaTime;
	SinceShot += DeltaTime;
	Cool = FMath::Max(Cool - DeltaTime, 0.f);
	if (!bMech)
	{
		Hold(DeltaTime);
	}
	if (Charge > 0.f)
	{
		Charge += DeltaTime / FMath::Max(ChargeTime, 0.1f);
	}
	Pose(DeltaTime);
	Gather(DeltaTime);
	if (Charge >= 1.f)
	{
		Fire();
	}
}

const ADHDragonsFire* ADHDragonsFire::Threat(const FVector& At, uint8 Team)
{
	for (TObjectIterator<ADHDragonsFire> It; It; ++It)
	{
		if (!IsValid(*It) || !It->Bearer || It->IsTemplate() || (It->Charge < 0.12f && It->SinceShot > 5.f) || It->Bearer->IsHidden())
		{
			continue;
		}
		const FVector To = At - It->GetActorLocation();
		// everyone in front of it who is not its own
		if (ADHMech::TeamOf(It->Bearer) != Team && To.Size() < 60000.f && (To.GetSafeNormal() | It->Bore()) > 0.35f)
		{
			return *It;
		}
	}
	return nullptr;
}

void ADHDragonsFire::OnHud(AHUD* Hud, UCanvas* Canvas)
{
	using namespace DHCombatDraw;
	if (bMech || !Hud || !Canvas || Hud->GetWorld() != GetWorld() || UDHTitleSubsystem::Covers(GetWorld()) || !Bearer || Bearer->IsHidden())
	{
		return;
	}
	const APlayerController* P = Hud->GetOwningPlayerController();
	if (!P || P->GetPawn() != Bearer)
	{
		return;
	}
	const float Scale = Canvas->SizeY / 900.f;
	const FVector2D C(Canvas->SizeX * 0.5f, Canvas->SizeY * 0.5f);
	const auto Ring = [&](float R, const FLinearColor& Colour, float To, float T)
	{
		const int32 N = FMath::Max(FMath::RoundToInt(48 * To), 1);
		for (int32 i = 0; i < N; ++i)
		{
			const float A = (To * i / N - 0.25f) * UE_TWO_PI, B = (To * (i + 1) / N - 0.25f) * UE_TWO_PI;
			Line(Canvas, C + FVector2D(FMath::Cos(A), FMath::Sin(A)) * R, C + FVector2D(FMath::Cos(B), FMath::Sin(B)) * R, Colour, T * Scale);
		}
	};
	Ring(26.f * Scale, Ink(0.7f), 1.f, 5.f);
	Ring(26.f * Scale, Paper(0.9f), GetReady(), 2.f);
	if (Charge > 0.f)
	{
		Ring(42.f * Scale, Ink(0.8f), 1.f, 9.f);
		Ring(42.f * Scale, Hex(TEXT("F4E27A")), FMath::Min(Charge, 1.f), 5.f);
	}
	const FText Words = Charge > 0.f ? NSLOCTEXT("DH", "DragonGathers", "Dragon's Fire is gathering") : Cool > 0.f ? NSLOCTEXT("DH", "DragonCools", "Dragon's Fire is cooling") : NSLOCTEXT("DH", "DragonReady", "Dragon's Fire    left mouse button");
	FCanvasTextItem T(FVector2D(C.X, Canvas->SizeY * 0.88f), Words, GEngine->GetMediumFont(), Paper(0.95f));
	T.Scale = FVector2D(1.3f * Scale);
	T.bCentreX = true;
	T.EnableShadow(Ink(0.8f));
	Canvas->DrawItem(T);
}
