#include "DHBlast.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/DecalComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "DHCameraShake.h"
#include "DHCombatTypes.h"
#include "DHCrowdSubsystem.h"
#include "DHFlashLight.h"
#include "DHSound.h"
#include "Engine/CollisionProfile.h"
#include "Engine/OverlapResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialParameterCollection.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "ProceduralMeshComponent.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "TimerManager.h"
#include "UObject/UObjectIterator.h"

// ---------------------------------------------------------------------------------------------- finding things
template <class T>
static T* DHFind(const TCHAR* Folder, const TCHAR* Name)
{
	static TMap<FString, T*> Seen;
	const FString Path = FString::Printf(TEXT("/Game/DragonsHeaven/%s/%s.%s"), Folder, Name, Name);
	if (T** Known = Seen.Find(Path))
	{
		return *Known;
	}
	T* Found = LoadObject<T>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (Found)
	{
		// kept for good: these are used all through the game. What is missing is looked for again, as it may be made while the editor runs
		Found->AddToRoot();
		Seen.Add(Path, Found);
	}
	return Found;
}

UNiagaraSystem* FDHStock::Fx(const TCHAR* Name) { return Name ? DHFind<UNiagaraSystem>(TEXT("FX"), Name) : nullptr; }
UStaticMesh* FDHStock::Mesh(const TCHAR* Name) { return DHFind<UStaticMesh>(TEXT("FX/Meshes"), Name); }
UMaterialInterface* FDHStock::Material(const TCHAR* Name) { return DHFind<UMaterialInterface>(TEXT("FX"), Name); }
USoundBase* FDHStock::Sound(const TCHAR* Name) { return Name ? DHFind<USoundBase>(TEXT("Audio"), Name) : nullptr; }

void FDHStock::Play(const UObject* Context, const TCHAR* Name, const FVector& At, float Volume, float Pitch, float Reach)
{
	FDHSound::Play(Context, Name, At, Volume, Pitch, Reach);
}

void FDHStock::Shake(const UObject* Context, const FVector& At, float Strength, float Radius, bool bLong)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	if (!W || Strength <= 0.f)
	{
		return;
	}
	for (FConstPlayerControllerIterator It = W->GetPlayerControllerIterator(); It; ++It)
	{
		APlayerController* P = It->Get();
		if (P && P->IsLocalController() && P->PlayerCameraManager)
		{
			const float D = FVector::Dist(P->PlayerCameraManager->GetCameraLocation(), At) / FMath::Max(Radius, 1.f);
			const float K = Strength * FMath::Square(FMath::Clamp(1.f - D, 0.f, 1.f));
			if (K > 0.02f)
			{
				P->PlayerCameraManager->StartCameraShake(bLong ? UDHShakeQuake::StaticClass() : UDHShakeHeavy::StaticClass(), K);
			}
		}
	}
}

float FDHStock::Give(const UPrimitiveComponent* What)
{
	return FMath::Clamp(520.f / FMath::Max(What ? What->GetMass() : 1.f, 1.f), 0.02f, 1.f);
}

bool FDHStock::IsSand(const FHitResult& Hit)
{
	const AActor* A = Hit.GetActor();
	if (!A)
	{
		return false;
	}
	static const FName Land(TEXT("LandscapeStreamingProxy")), Whole(TEXT("Landscape"));
	const FName Kind = A->GetClass()->GetFName();
	if (Kind == Land || Kind == Whole || A->IsA<ADHBlastStage>())
	{
		return true;
	}
	const UStaticMeshComponent* M = Cast<UStaticMeshComponent>(Hit.GetComponent());
	return M && M->GetStaticMesh() && M->GetStaticMesh()->GetName().StartsWith(TEXT("SM_DH_Drift"));
}

bool FDHStock::Ground(const UWorld* World, const FVector& At, FVector& Point, FVector& Normal, float Up, float Down, bool* bSand)
{
	if (bSand)
	{
		*bSand = false;
	}
	FHitResult H;
	static const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHBlastGround), false);
	if (World && World->LineTraceSingleByObjectType(H, At + FVector(0, 0, Up), At - FVector(0, 0, Down), FCollisionObjectQueryParams(ECC_WorldStatic), Q) && !H.bStartPenetrating)
	{
		Point = H.ImpactPoint;
		Normal = H.ImpactNormal;
		if (bSand)
		{
			*bSand = IsSand(H);
		}
		return true;
	}
	Point = At;
	Normal = FVector::UpVector;
	return false;
}

// ---------------------------------------------------------------------------------------------- the tiers
const FDHBlastTier& UDHBlastSubsystem::Tier(EDHBlastTier Which)
{
	static const FDHBlastTier T[] = {
		//  effect                       sound                    dmg     radius   push    wave: r, h, t           crater clods puffs size time     light radius time         shake  radius    linger
		{TEXT("NS_DH_BlastBurst"),   TEXT("SW_DH_BlastSmall"),   26.f,   260.f,   500.f,   430.f, 55.f, 0.55f,     0.f,   5,   1,  85.f, 0.8f,   0.7f, 900.f, 0.07f,    0.10f, 3500.f,   0.f},
		{TEXT("NS_DH_BlastMissile"), TEXT("SW_DH_BlastMissile"), 170.f,  850.f,   1100.f,  1500.f, 170.f, 1.1f,    260.f, 14,  7,  230.f, 2.2f,  2.0f, 3600.f, 0.16f,   0.45f, 12000.f,  0.f},
		{TEXT("NS_DH_BlastShell"),   TEXT("SW_DH_BlastShell"),   300.f,  1150.f,  1500.f,  2300.f, 260.f, 1.5f,    420.f, 24,  11, 330.f, 3.2f,  3.0f, 5500.f, 0.22f,   0.8f,  20000.f,  5.f},
		{TEXT("NS_DH_BlastSlam"),    TEXT("SW_DH_Slam"),         180.f,  950.f,   1700.f,  1900.f, 300.f, 1.3f,    0.f,   16,  0,  0.f, 0.f,     0.f, 0.f, 0.f,         0.7f,  9000.f,   0.f},
		{TEXT("NS_DH_BlastSiege"),   TEXT("SW_DH_BlastSiege"),   720.f,  2300.f,  2600.f,  5200.f, 520.f, 2.6f,    900.f, 46,  26, 620.f, 6.5f,  6.0f, 14000.f, 0.38f,  1.5f,  45000.f,  14.f},
		{nullptr,                    nullptr,                    5200.f, 9000.f,  5200.f,  30000.f, 2300.f, 8.5f,  4600.f, 130, 0, 0.f, 0.f,     0.f, 0.f, 0.f,         0.f,   0.f,      0.f}};
	return T[static_cast<int32>(Which)];
}

ADHBlastStage::ADHBlastStage()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	const auto Many = [this](const TCHAR* Name)
	{
		UInstancedStaticMeshComponent* C = CreateDefaultSubobject<UInstancedStaticMeshComponent>(Name);
		C->SetupAttachment(RootComponent);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetGenerateOverlapEvents(false);
		C->bReceivesDecals = false;
		C->NumCustomDataFloats = 4;
		return C;
	};
	Clods = Many(TEXT("Clods"));
	Chips = Many(TEXT("Chips"));
	Puffs[0] = Many(TEXT("Puffs0"));
	Puffs[1] = Many(TEXT("Puffs1"));
	Puffs[2] = Many(TEXT("Puffs2"));
	Plates[0] = Many(TEXT("Plates0"));
	Plates[1] = Many(TEXT("Plates1"));
	Plates[2] = Many(TEXT("Plates2"));
	Prints = Many(TEXT("Prints"));
	Prints->NumCustomDataFloats = 1;
	Prints->SetCastShadow(false);
}

UDHBlastSubsystem* UDHBlastSubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHBlastSubsystem>() : nullptr;
}

bool UDHBlastSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UDHBlastSubsystem::Deinitialize()
{
	Waves.Reset();
	Holes.Reset();
	Set = nullptr;
	Super::Deinitialize();
}

ADHBlastStage* UDHBlastSubsystem::Stage()
{
	if (!IsValid(Set))
	{
		FActorSpawnParameters P;
		P.ObjectFlags |= RF_Transient;
		Set = GetWorld()->SpawnActor<ADHBlastStage>(FVector::ZeroVector, FRotator::ZeroRotator, P);
		if (Set)
		{
			Set->Clods->SetStaticMesh(FDHStock::Mesh(TEXT("SM_DH_Clod")));
			Set->Chips->SetStaticMesh(FDHStock::Mesh(TEXT("SM_DH_Clod")));
			Set->Chips->SetMaterial(0, FDHStock::Material(TEXT("MI_DH_Chip")));
			Set->Prints->SetStaticMesh(FDHStock::Mesh(TEXT("SM_DH_MechPrint")));
			static const TCHAR* Names[] = {TEXT("SM_DH_Puff1"), TEXT("SM_DH_Puff2"), TEXT("SM_DH_Puff3")}, *Torn[] = {TEXT("SM_DH_Plate1"), TEXT("SM_DH_Plate2"), TEXT("SM_DH_Plate3")};
			for (int32 i = 0; i < 3; ++i)
			{
				Set->Puffs[i]->SetStaticMesh(FDHStock::Mesh(Names[i]));
				Set->Plates[i]->SetStaticMesh(FDHStock::Mesh(Torn[i]));
			}
		}
	}
	return Set;
}

// ---------------------------------------------------------------------------------------------- a blast
void UDHBlastSubsystem::Burst(EDHBlastTier Which, FVector At, FVector Normal, AActor* Causer, AActor* Direct, float Scale)
{
	UWorld* W = GetWorld();
	const FDHBlastTier& T = Tier(Which);
	Normal = Normal.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	FVector Floor, Up;
	bool bSand = false;
	const bool bGround = FDHStock::Ground(W, At + Normal * 20.f, Floor, Up, 60.f, T.Radius * 0.6f, &bSand);
	// what it struck, which may be a wall with sand at its foot
	FHitResult Struck;
	const bool bStruck = W->LineTraceSingleByObjectType(Struck, At + Normal * 60.f, At - Normal * 140.f, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionQueryParams(SCENE_QUERY_STAT(DHBlastStruck), false)) && !Struck.bStartPenetrating;
	const bool bHard = bStruck && !FDHStock::IsSand(Struck);
	const FVector Out = At + Normal * 20.f;
	if (UNiagaraSystem* N = FDHStock::Fx(T.Effect))
	{
		UNiagaraFunctionLibrary::SpawnSystemAtLocation(W, N, Out, FRotationMatrix::MakeFromZ(bGround ? Up : Normal).Rotator(), FVector::OneVector, true, true, ENCPoolMethod::AutoRelease);
	}
	FDHStock::Play(W, T.Sound, At, 1.f, 1.f, FMath::Max(T.ShakeRadius * 2.6f, 14000.f));
	FDHStock::Shake(W, At, T.Shake, T.ShakeRadius);
	UDHCrowdSubsystem::Noise(this, At, FMath::Clamp(T.Radius * 7.f, 3500.f, 16000.f));
	if (T.Light > 0.f)
	{
		if (ADHFlashLight* F = W->SpawnActor<ADHFlashLight>(Out + Normal * T.Radius * 0.12f, FRotator::ZeroRotator))
		{
			F->Begin(T.Light, T.LightRadius, T.LightTime);
		}
	}
	Stage();
	Harm(Out, T.Radius, T.Damage * Scale, T.Push, Causer, Direct);
	for (int32 i = 0; i < T.Puffs; ++i)
	{
		// half of the smoke climbs, the other half is thrown out low
		const float A = (i + FMath::FRand()) * UE_TWO_PI / T.Puffs;
		const bool bLow = i % 2 == 1;
		const FVector Way = FVector(FMath::Cos(A), FMath::Sin(A), 0.f) * (bLow ? FMath::FRandRange(2.2f, 3.4f) : FMath::FRandRange(0.4f, 1.3f)) + Normal * (bLow ? 0.5f : FMath::FRandRange(1.6f, 4.2f));
		Puff(Out + Way * T.PuffSize * 0.22f, Way * T.PuffSize * 1.6f, T.PuffSize * FMath::FRandRange(0.65f, 1.15f), T.PuffTime * FMath::FRandRange(0.6f, 1.1f), bLow ? 0.35f : 1.f, T.PuffSize * 0.55f, 0.f, bLow ? 0.f : 1.f);
	}
	if (bHard)
	{
		Chips(Struck.ImpactPoint, T.Clods, 700.f + T.Radius * 0.7f, FMath::Clamp(T.Radius * 0.016f, 6.f, 42.f), Struck.ImpactNormal * 1.1f);
		if (T.Damage > 0.f && Which != EDHBlastTier::Slam)
		{
			Scar(Struck.ImpactPoint, Struck.ImpactNormal, FMath::Clamp(T.Radius * 0.36f, 70.f, 900.f));
		}
	}
	if (bGround)
	{
		Wave(Floor, T.WaveRadius, T.WaveHeight, T.WaveTime);
		if (bSand)
		{
			Clods(Floor, bHard ? T.Clods / 2 : T.Clods, 900.f + T.Radius * 0.9f, FMath::Clamp(T.Radius * 0.02f, 7.f, 60.f), Up * 0.4f);
		}
		// a hole only where the desert itself was struck
		if (T.Crater > 0.f && bSand && !bHard && At.Z - Floor.Z < 120.f + T.Crater * 0.5f)
		{
			Crater(Floor, T.Crater, 1.f, 60.f + T.Crater * 0.05f);
		}
	}
	if (T.Linger > 0.f)
	{
		Linger(Floor, T.Radius * 1.5f, T.Linger, 5.f + T.Radius * 0.002f);
	}
}

void UDHBlastSubsystem::Harm(const FVector& At, float Radius, float Damage, float Push, AActor* Causer, AActor* Skip)
{
	UWorld* W = GetWorld();
	TArray<AActor*> Not;
	if (Causer)
	{
		Not.Add(Causer);
	}
	if (Skip)
	{
		Not.Add(Skip);
	}
	if (Damage > 0.f)
	{
		UGameplayStatics::ApplyRadialDamageWithFalloff(W, Damage, Damage * 0.12f, At, Radius * 0.22f, Radius, 1.2f, UDHDamageBlast::StaticClass(), Not, Causer, Causer ? Causer->GetInstigatorController() : nullptr);
	}
	TArray<FOverlapResult> Near;
	W->OverlapMultiByObjectType(Near, At, FQuat::Identity, FCollisionObjectQueryParams(FCollisionObjectQueryParams::AllDynamicObjects), FCollisionShape::MakeSphere(Radius));
	for (const FOverlapResult& O : Near)
	{
		UPrimitiveComponent* C = O.GetComponent();
		if (C && C->IsSimulatingPhysics() && O.GetActor() != Causer)
		{
			C->AddRadialImpulse(At, Radius, Push * FDHStock::Give(C), RIF_Linear, true);
		}
	}
}

void UDHBlastSubsystem::Linger(const FVector& At, float Radius, float Seconds, float Rate)
{
	UNiagaraSystem* N = FDHStock::Fx(TEXT("NS_DH_Linger"));
	if (!N)
	{
		return;
	}
	if (UNiagaraComponent* C = UNiagaraFunctionLibrary::SpawnSystemAtLocation(GetWorld(), N, At + FVector(0, 0, Radius * 0.12f), FRotator::ZeroRotator, FVector::OneVector, true))
	{
		C->SetVariableVec3(TEXT("Area"), FVector(Radius * 1.6f, Radius * 1.6f, Radius * 0.22f));
		C->SetVariableFloat(TEXT("Rate"), Rate);
		C->SetVariableFloat(TEXT("Size"), FMath::Clamp(Radius * 0.55f, 300.f, 5200.f));
		Dusts.Add({C, Seconds});
	}
}

// ---------------------------------------------------------------------------------------------- clods and smoke
void UDHBlastSubsystem::Clods(const FVector& At, int32 Count, float Speed, float Size, const FVector& Lean)
{
	FVector G, Up;
	bool bSand = false;
	if (FDHStock::Ground(GetWorld(), At, G, Up, 80.f, 500.f, &bSand) && !bSand)
	{
		Chips(At, Count, Speed, Size, Lean);
		return;
	}
	Stage();
	Count = FMath::Min(Count, 420 - Flying.Num());
	for (int32 i = 0; i < Count; ++i)
	{
		FClod C;
		const float A = FMath::FRand() * UE_TWO_PI, High = FMath::FRandRange(0.7f, 2.2f);
		C.V = (FVector(FMath::Cos(A), FMath::Sin(A), High).GetSafeNormal() + Lean) * Speed * FMath::FRandRange(0.35f, 1.f);
		C.P = At + C.V.GetSafeNormal() * Size * 2.f;
		C.Q = FRotator(FMath::FRand() * 360.f, FMath::FRand() * 360.f, 0).Quaternion();
		C.Spin = FMath::VRand() * FMath::FRandRange(2.f, 9.f);
		C.Size = Size * FMath::Pow(FMath::FRandRange(0.25f, 1.f), 1.6f) * 1.6f;
		C.Age = 0.f;
		C.Life = FMath::FRandRange(3.f, 6.f);
		Flying.Add(C);
	}
}

void UDHBlastSubsystem::Chips(const FVector& At, int32 Count, float Speed, float Size, const FVector& Lean)
{
	Stage();
	Count = FMath::Min(Count, 420 - Flying.Num());
	for (int32 i = 0; i < Count; ++i)
	{
		FClod C;
		const FVector Way = (FMath::VRand() * 0.8f + Lean + FVector(0, 0, 0.35f)).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
		C.V = Way * Speed * FMath::FRandRange(0.3f, 1.f);
		C.P = At + Way * Size * 2.f;
		C.Q = FRotator(FMath::FRand() * 360.f, FMath::FRand() * 360.f, 0).Quaternion();
		C.Spin = FMath::VRand() * FMath::FRandRange(3.f, 12.f);
		C.Size = Size * FMath::Pow(FMath::FRandRange(0.2f, 1.f), 1.8f) * 1.5f;
		C.Age = 0.f;
		C.Life = FMath::FRandRange(3.5f, 7.f);
		C.bStone = true;
		Flying.Add(C);
	}
}

void UDHBlastSubsystem::Plates(const FVector& At, int32 Count, float Speed, float Size, const FVector& Lean)
{
	Stage();
	const int32 First = FMath::RandHelper(3);
	for (int32 i = 0; i < Count && Flying.Num() < 420; ++i)
	{
		FClod C;
		const FVector Way = (Lean + FMath::VRand() * 0.45f + FVector(0, 0, FMath::FRandRange(0.35f, 0.8f))).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
		C.V = Way * Speed * FMath::FRandRange(0.65f, 1.f);
		C.P = At + Way * Size * 0.6f;
		C.Q = FRotator(FMath::FRand() * 360.f, FMath::FRand() * 360.f, 0).Quaternion();
		C.Spin = FMath::VRand() * FMath::FRandRange(5.f, 9.f);
		C.Size = Size * FMath::FRandRange(0.75f, 1.15f);
		C.Age = 0.f;
		C.Life = FMath::FRandRange(14.f, 20.f);
		C.Plate = (First + i) % 3;
		Flying.Add(C);
	}
}

void UDHBlastSubsystem::Scar(const FVector& At, const FVector& Normal, float Radius, float Life)
{
	UMaterialInterface* Mat = FDHStock::Material(TEXT("M_DH_Scar"));
	if (!Mat || Radius < 5.f)
	{
		return;
	}
	Scars.RemoveAll([](const TWeakObjectPtr<UDecalComponent>& D) { return !D.IsValid(); });
	while (Scars.Num() >= 36)
	{
		Scars[0]->DestroyComponent();
		Scars.RemoveAt(0);
	}
	FRotator Way = (-Normal).Rotation();
	Way.Roll = FMath::FRand() * 360.f;
	if (UDecalComponent* D = UGameplayStatics::SpawnDecalAtLocation(GetWorld(), Mat, FVector(FMath::Clamp(Radius * 0.35f, 25.f, 160.f), Radius, Radius), At, Way, 0.f))
	{
		D->SetFadeScreenSize(0.002f);
		D->SetFadeOut(Life * 0.7f, Life * 0.3f, true);
		Scars.Add(D);
	}
}

void UDHBlastSubsystem::Dust(const FVector& At, float Radius, float Height, float Seconds)
{
	const int32 Many = FMath::Clamp(FMath::RoundToInt(Radius / 260.f), 3, 14);
	const float Size = FMath::Clamp(Height * 0.55f, 14.f, 260.f), Turn = FMath::FRand();
	for (int32 i = 0; i < Many; ++i)
	{
		const float A = (i + Turn + FMath::FRandRange(-0.2f, 0.2f)) * UE_TWO_PI / Many;
		const FVector Way(FMath::Cos(A), FMath::Sin(A), 0.08f);
		Puff(At + Way * Radius * 0.12f + FVector(0, 0, Size * 0.3f), Way * Radius / FMath::Max(Seconds, 0.3f) * FMath::FRandRange(0.6f, 1.1f), Size * FMath::FRandRange(0.7f, 1.2f), Seconds * FMath::FRandRange(1.f, 1.6f), 0.f, Size * 0.25f);
	}
}

void UDHBlastSubsystem::Puff(const FVector& At, const FVector& Speed, float Size, float Life, float Heat, float Rise, float Delay, float Tone)
{
	if (Smoke.Num() < 520)
	{
		Stage();
		Smoke.Add({At, Speed, FRotator(FMath::FRand() * 360.f, FMath::FRand() * 360.f, FMath::FRand() * 360.f).Quaternion(), Size, -Delay, Life, Heat, Rise, Tone, FMath::RandHelper(3)});
	}
}

void UDHBlastSubsystem::Clear(const FVector& Eye, const FVector& Place, float Floor, bool bEyeOnly)
{
	bClearEye = bEyeOnly;
	ClearLow = bEyeOnly ? 380.f : 210.f;
	ClearEye = Eye;
	ClearAt = Place;
	ClearFloor = Floor;
	const float Now = GetWorld()->GetTimeSeconds();
	const bool bBegins = ClearLeft <= 0.f;
	ClearLeft = 0.05f;
	if (!bBegins && Now < ClearNext)
	{
		return;
	}
	ClearNext = Now + 0.08f;
	// the painted clouds of landings, blows and fires as well; the dust of the feet and what flies off the steel stay
	static const FName Clouds[] = {TEXT("NS_DH_SandFront"), TEXT("NS_DH_BlastSlam"), TEXT("NS_DH_BlastBurst"), TEXT("NS_DH_BlastShell"), TEXT("NS_DH_BlastMissile"), TEXT("NS_DH_BlastSiege"), TEXT("NS_DH_Linger"), TEXT("NS_DH_MechStep")};
	for (TObjectIterator<UNiagaraComponent> It; It; ++It)
	{
		UNiagaraComponent* C = *It;
		if (!IsValid(C) || C->GetWorld() != GetWorld() || !C->IsActive() || C->GetAttachParent() || !C->GetAsset())
		{
			continue;
		}
		const FName N = C->GetAsset()->GetFName();
		// in the longer look only the sand that a great blow throws up goes, before it has grown: the fire belongs to it
		if ((bEyeOnly ? N == Clouds[0] || N == Clouds[1] : bBegins || N != Clouds[7]) && FVector::DistSquared(C->GetComponentLocation(), Place) < FMath::Square(3200.) && MakeArrayView(Clouds).Contains(N))
		{
			C->DeactivateImmediate();
		}
	}
}

void UDHBlastSubsystem::Print(const FVector& At, float Yaw, float Size)
{
	ADHBlastStage* S = Stage();
	FVector G, Up;
	bool bSand = false;
	if (!S || !S->Prints->GetStaticMesh() || !FDHStock::Ground(GetWorld(), At, G, Up, 200.f, 400.f, &bSand) || !bSand)
	{
		return;
	}
	static UMaterialParameterCollection* Weather = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/DragonsHeaven/Materials/MPC_DH_Weather.MPC_DH_Weather"));
	const float Now = Weather ? UKismetMaterialLibrary::GetScalarParameterValue(GetWorld(), Weather, TEXT("WindTime")) : 0.f;
	const FTransform T(FQuat::FindBetweenNormals(FVector::UpVector, Up) * FRotator(0, Yaw, 0).Quaternion(), G + Up * 1.5f, FVector(Size));
	int32 i = NextPrint;
	NextPrint = (NextPrint + 1) % 320;
	if (i < S->Prints->GetInstanceCount())
	{
		S->Prints->UpdateInstanceTransform(i, T, true, true, true);
	}
	else
	{
		i = S->Prints->AddInstance(T, true);
	}
	S->Prints->SetCustomDataValue(i, 0, Now, true);
}

// ---------------------------------------------------------------------------------------------- craters
void UDHBlastSubsystem::Crater(const FVector& At, float Radius, float Scorch, float Life)
{
	ADHBlastStage* S = Stage();
	UMaterialInterface* Mat = FDHStock::Material(TEXT("M_DH_Crater"));
	if (!S || !Mat)
	{
		return;
	}
	// only the desert can be dug into. Where a street, a wall or a rock lies within its rim the hole is made smaller, and where there is no sand at all it is a burnt patch
	for (int32 Try = 0; ; ++Try)
	{
		FVector G, Up;
		bool bSand = false;
		int32 Good = 0;
		const bool bAny = FDHStock::Ground(GetWorld(), At, G, Up, 150.f, 400.f, &bSand);
		for (int32 i = 0; bSand && i < 10; ++i)
		{
			const float A = i * UE_TWO_PI / 10;
			bool bHere = false;
			FVector Q, N;
			Good += FDHStock::Ground(GetWorld(), At + FVector(FMath::Cos(A), FMath::Sin(A), 0.f) * Radius * 1.25f, Q, N, Radius + 200.f, Radius + 400.f, &bHere) && bHere && FMath::Abs(Q.Z - G.Z) < Radius * 0.9f + 60.f;
		}
		if (Good >= 10)
		{
			break;
		}
		if (!bSand || Try >= 5 || Radius < 60.f)
		{
			if (bAny && !bSand && Scorch > 0.f)
			{
				Scar(G, Up, FMath::Min(Radius, 2600.f), FMath::Min(Life * 1.5f, 90.f));
			}
			return;
		}
		Radius *= 0.72f;
	}
	const auto Drop = [this](int32 i)
	{
		if (Holes[i].Mesh.IsValid())
		{
			Holes[i].Mesh->DestroyComponent();
		}
		Holes.RemoveAt(i);
	};
	// a blast on top of an old crater of its own size or smaller throws that one away: it digs anew from the old ground, or craters would pile up into hills
	for (int32 i = Holes.Num() - 1; i >= 0; --i)
	{
		if (Holes[i].Radius <= Radius * 1.3f && FVector::Dist2D(Holes[i].At, At) < Radius * 0.9f)
		{
			Drop(i);
		}
	}
	while (Holes.Num() >= 28)
	{
		// the least of them goes first: small, and nearly blown over
		int32 Least = 0;
		for (int32 i = 1; i < Holes.Num(); ++i)
		{
			const auto Worth = [](const FHole& H) { return H.Radius * (1.f - H.Age / H.Life); };
			Least = Worth(Holes[i]) < Worth(Holes[Least]) ? i : Least;
		}
		Drop(Least);
	}
	// from the middle out: share of the radius, height above the old ground, how dark the floor is, how pale the rim, how solid
	static const float Cut[][5] = {{0.f, 0.008f, 1.f, 0.f, 1.f}, {0.22f, 0.014f, 1.f, 0.f, 1.f}, {0.44f, 0.036f, 0.92f, 0.f, 1.f}, {0.62f, 0.084f, 0.7f, 0.1f, 1.f}, {0.76f, 0.148f, 0.32f, 0.5f, 1.f},
		{0.88f, 0.196f, 0.05f, 1.f, 1.f}, {0.98f, 0.180f, 0.f, 0.9f, 1.f}, {1.12f, 0.100f, 0.f, 0.55f, 0.9f}, {1.30f, 0.036f, 0.f, 0.25f, 0.6f}, {1.55f, 0.f, 0.f, 0.05f, 0.f}};
	// People walk on it, so a large one is laid in finer rings that follow the sand under them
	const int32 Finer = FMath::Clamp(FMath::RoundToInt(Radius / 900.f), 1, 5), Rings = (UE_ARRAY_COUNT(Cut) - 1) * Finer + 1, Spokes = FMath::Clamp(FMath::RoundToInt(Radius / 26.f), 20, 96);
	TArray<TStaticArray<float, 5>> R;
	R.SetNum(Rings);
	for (int32 r = 0; r < Rings; ++r)
	{
		const int32 K = FMath::Min(r / Finer, static_cast<int32>(UE_ARRAY_COUNT(Cut)) - 2);
		const float F = static_cast<float>(r - K * Finer) / Finer;
		for (int32 v = 0; v < 5; ++v)
		{
			const float Before = Cut[FMath::Max(K - 1, 0)][v], After = Cut[FMath::Min<int32>(K + 2, UE_ARRAY_COUNT(Cut) - 1)][v];
			R[r][v] = v == 1 ? FMath::CubicInterp(Cut[K][v], (Cut[K + 1][v] - Before) * 0.5f, Cut[K + 1][v], (After - Cut[K][v]) * 0.5f, F) : FMath::Lerp(Cut[K][v], Cut[K + 1][v], F);
		}
	}
	TArray<FVector> V, N;
	TArray<FVector2D> Uv;
	TArray<FColor> C;
	TArray<int32> I;
	const TArray<FProcMeshTangent> Tan;
	const float Seed = FMath::FRand() * 100.f;
	for (int32 r = 0; r < Rings; ++r)
	{
		for (int32 s = 0; s <= Spokes; ++s)
		{
			const float A = (s % Spokes) * UE_TWO_PI / Spokes;
			const FVector2D D(FMath::Cos(A), FMath::Sin(A));
			// a crater is never round: its edge wanders and its rim is thrown higher on one side than another
			const float Wander = 1.f + 0.13f * FMath::PerlinNoise1D(Seed + D.X * 1.7f) + 0.10f * FMath::PerlinNoise1D(Seed + 31.f + D.Y * 2.6f);
			const float Lump = 1.f + 0.42f * FMath::PerlinNoise2D(FVector2D(Seed, Seed) + D * 3.1f + FVector2D(R[r][0] * 2.f, 0));
			const FVector P = At + FVector(D * Radius * R[r][0] * Wander, 0.f);
			FVector G, Up;
			FDHStock::Ground(GetWorld(), P, G, Up, Radius * 1.2f + 200.f, Radius * 1.5f + 400.f);
			G.Z += R[r][1] * Radius * Lump + (R[r][4] > 0.f ? 3.f + Radius * 0.004f : -Radius * 0.02f - 4.f);
			V.Add(G - At);
			Uv.Add(FVector2D(R[r][0], A));
			C.Add(FLinearColor(R[r][2] * Scorch, R[r][3], 0.f, R[r][4]).ToFColor(false));
		}
	}
	const int32 Row = Spokes + 1;
	N.SetNumZeroed(V.Num());
	for (int32 r = 0; r + 1 < Rings; ++r)
	{
		for (int32 s = 0; s < Spokes; ++s)
		{
			const int32 a = r * Row + s, b = a + 1, c = a + Row, d = c + 1;
			for (const int32 k : {a, b, c, b, d, c})
			{
				I.Add(k);
			}
			const FVector F = ((V[d] - V[a]) ^ (V[c] - V[b])).GetSafeNormal();
			const FVector U = F.Z < 0.f ? -F : F;
			N[a] += U;
			N[b] += U;
			N[c] += U;
			N[d] += U;
		}
	}
	for (int32 r = 0; r < Rings; ++r)
	{
		const FVector Seam = N[r * Row] + N[r * Row + Spokes];
		N[r * Row] = N[r * Row + Spokes] = Seam;
	}
	for (FVector& n : N)
	{
		n = n.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	}
	UProceduralMeshComponent* M = NewObject<UProceduralMeshComponent>(S);
	M->SetupAttachment(S->GetRootComponent());
	// as solid as the ground it lies on: feet, skates, shots and the camera all meet it
	M->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
	M->bUseComplexAsSimpleCollision = true;
	M->SetCanEverAffectNavigation(false);
	M->SetCastShadow(false);
	M->SetVisibleInRayTracing(false);      // no mirror shows it, and the engine forgets such a shape when it is unseen for a while
	M->bReceivesDecals = false;
	M->SetWorldLocation(At);
	M->RegisterComponent();
	M->CreateMeshSection(0, V, I, N, Uv, C, Tan, true);
	UMaterialInstanceDynamic* D = UMaterialInstanceDynamic::Create(Mat, M);
	M->SetMaterial(0, D);
	FHole H;
	H.Mesh = M;
	H.Paint = D;
	H.Life = Life;
	H.At = At;
	H.Radius = Radius;
	Holes.Add(H);

	// whoever stands where the rim has been thrown up is standing on it now, not in it
	for (TActorIterator<APawn> It(GetWorld()); It; ++It)
	{
		if (It->GetAttachParentActor() || !It->GetActorEnableCollision() || FVector::Dist2D(It->GetActorLocation(), At) > Radius * 1.9f)
		{
			continue;
		}
		const FVector Here = It->GetActorLocation();
		const float Half = It->GetSimpleCollisionHalfHeight();
		FHitResult Top;
		if (M->LineTraceComponent(Top, FVector(Here.X, Here.Y, At.Z + Radius * 1.5f + 400.f), FVector(Here.X, Here.Y, At.Z - Radius * 1.5f - 400.f), FCollisionQueryParams(SCENE_QUERY_STAT(DHCraterLift), true)))
		{
			const float Under = Top.ImpactPoint.Z - (Here.Z - Half);
			if (Under > 0.f && Under < Radius * 0.5f + Half)
			{
				It->SetActorLocation(Here + FVector(0, 0, Under + 6.f), false, nullptr, ETeleportType::TeleportPhysics);
			}
		}
	}
}

// ---------------------------------------------------------------------------------------------- the wall of sand
void UDHBlastSubsystem::Wave(const FVector& At, float Radius, float Height, float Seconds, float Damage, float Push, AActor* Causer, float Delay)
{
	ADHBlastStage* S = Stage();
	UMaterialInterface* Mat = FDHStock::Material(TEXT("M_DH_SandWave"));
	if (!S || Radius <= 0.f || Waves.Num() >= 26)
	{
		return;
	}
	{
		FVector G, Up;
		bool bSand = false;
		if (FDHStock::Ground(GetWorld(), At, G, Up, 200.f, 1500.f, &bSand) && !bSand)
		{
			// paving gives no sand: only dust runs over it
			if (Delay <= 0.f)
			{
				Dust(G, Radius, Height, Seconds);
			}
			if (Damage <= 0.f)
			{
				return;
			}
		}
	}
	FWave W;
	W.At = At;
	W.Radius = Radius;
	W.Height = Height;
	W.Time = Seconds;
	W.Age = -Delay;
	W.Damage = Damage;
	W.Push = Push;
	W.Causer = Causer;
	W.Seed = FMath::FRand() * 100.f;
	W.Spokes = FMath::Clamp(FMath::RoundToInt(UE_TWO_PI * Radius / 260.f), 20, 128);
	W.Rings = FMath::Clamp(FMath::RoundToInt(Radius / 260.f), 3, 22);
	const int32 Col = W.Rings + 1;
	W.Floor.SetNum(W.Spokes * Col);
	W.Loose.Init(1.f, W.Spokes * Col);
	for (int32 s = 0; s < W.Spokes; ++s)
	{
		// every other spoke is measured and the ones between are taken from their neighbours
		if (s % 2 == 0 || s == W.Spokes - 1)
		{
			const float A = s * UE_TWO_PI / W.Spokes;
			for (int32 r = 0; r <= W.Rings; ++r)
			{
				FVector G, Up;
				bool bSand = false;
				const bool bHit = FDHStock::Ground(GetWorld(), At + FVector(FMath::Cos(A), FMath::Sin(A), 0) * Radius * r / W.Rings, G, Up, Radius * 0.35f + 400.f, Radius * 0.6f + 1500.f, &bSand);
				W.Loose[s * Col + r] = bHit && !bSand ? 0.f : 1.f;
				W.Floor[s * Col + r] = bHit ? G.Z : r ? W.Floor[s * Col + r - 1] : At.Z;
			}
		}
	}
	for (int32 s = 1; s < W.Spokes - 1; s += 2)
	{
		for (int32 r = 0; r <= W.Rings; ++r)
		{
			W.Floor[s * Col + r] = 0.5f * (W.Floor[(s - 1) * Col + r] + W.Floor[(s + 1) * Col + r]);
			W.Loose[s * Col + r] = 0.5f * (W.Loose[(s - 1) * Col + r] + W.Loose[(s + 1) * Col + r]);
		}
	}
	if (Mat)
	{
		UProceduralMeshComponent* M = NewObject<UProceduralMeshComponent>(S);
		M->SetupAttachment(S->GetRootComponent());
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		M->SetCastShadow(false);
		M->SetVisibleInRayTracing(false);
		M->bReceivesDecals = false;
		M->RegisterComponent();
		M->SetWorldLocation(At);
		UMaterialInstanceDynamic* D = UMaterialInstanceDynamic::Create(Mat, M);
		M->SetMaterial(0, D);
		W.Mesh = M;
		W.Paint = D;
	}
	Waves.Add(MoveTemp(W));
}

// the rolling wall in section, from behind it to the ground ahead: along the way it goes and up, in shares of its height
static const float DHRoll[][2] = {{-2.6f, 0.f}, {-1.7f, 0.22f}, {-0.95f, 0.55f}, {-0.40f, 0.86f}, {0.05f, 1.f}, {0.36f, 0.90f}, {0.50f, 0.62f}, {0.44f, 0.32f}, {0.62f, 0.10f}, {0.95f, 0.f}};

void UDHBlastSubsystem::Build(FWave& W)
{
	UProceduralMeshComponent* M = W.Mesh.Get();
	if (!M)
	{
		return;
	}
	const float T = FMath::Clamp(W.Age / W.Time, 0.f, 1.f);
	const int32 K = UE_ARRAY_COUNT(DHRoll), Row = W.Spokes + 1, Col = W.Rings + 1;
	const float Tall = W.Height * FMath::Min(T * 9.f, 1.f) * FMath::Pow(1.f - T, 0.55f);
	TArray<FVector> V, N;
	TArray<FVector2D> Uv;
	TArray<FColor> C;
	TArray<int32> I;
	const TArray<FProcMeshTangent> Tan;
	V.Reserve(K * Row);
	const auto Floor = [&W, Col](const TArray<float>& Of, int32 s, float r)
	{
		const float x = FMath::Clamp(r / W.Radius, 0.f, 1.f) * W.Rings;
		const int32 a = FMath::Min(FMath::FloorToInt(x), W.Rings - 1);
		return FMath::Lerp(Of[s * Col + a], Of[s * Col + a + 1], x - a);
	};
	for (int32 k = 0; k < K; ++k)
	{
		for (int32 i = 0; i <= W.Spokes; ++i)
		{
			const int32 s = i % W.Spokes;
			const float A = s * UE_TWO_PI / W.Spokes;
			const FVector D(FMath::Cos(A), FMath::Sin(A), 0);
			// lobes: the front runs ahead in some places and hangs back in others, and boils as it goes
			const float Lobe = FMath::PerlinNoise2D(FVector2D(D.X, D.Y) * (2.f + W.Radius / 5000.f) + FVector2D(W.Seed, W.Age * 0.5f));
			const float Boil = FMath::PerlinNoise2D(FVector2D(s * 0.83f + W.Seed, W.Age * 2.1f + k * 0.37f));
			const float h = Tall * (1.f + 0.6f * Lobe + 0.35f * Boil) * Floor(W.Loose, s, FMath::Max(W.Front, 1.f));
			const float r = FMath::Max(W.Front * (1.f + 0.07f * Lobe) + DHRoll[k][0] * h, 1.f);
			FVector P = D * r;
			P.Z = Floor(W.Floor, s, r) - W.At.Z + DHRoll[k][1] * h - 6.f;
			V.Add(P);
			Uv.Add(FVector2D(i * W.Front / W.Spokes * UE_TWO_PI / FMath::Max(W.Height, 1.f), DHRoll[k][1]));
			C.Add(FLinearColor(DHRoll[k][1], DHRoll[k][0] > 0.f ? 1.f : 0.f, static_cast<float>(k) / (K - 1), 1.f).ToFColor(false));
		}
	}
	const bool bNew = M->GetNumSections() == 0;
	N.SetNumZeroed(V.Num());
	for (int32 k = 0; k + 1 < K; ++k)
	{
		for (int32 s = 0; s < W.Spokes; ++s)
		{
			const int32 a = k * Row + s, b = a + 1, c = a + Row, d = c + 1;
			if (bNew)
			{
				for (const int32 q : {a, b, c, b, d, c})
				{
					I.Add(q);
				}
			}
			const FVector F = ((V[c] - V[b]) ^ (V[d] - V[a])).GetSafeNormal();
			N[a] += F;
			N[b] += F;
			N[c] += F;
			N[d] += F;
		}
	}
	for (int32 k = 0; k < K; ++k)
	{
		const FVector Seam = N[k * Row] + N[k * Row + W.Spokes];
		N[k * Row] = N[k * Row + W.Spokes] = Seam;
	}
	for (FVector& n : N)
	{
		n = n.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	}
	if (bNew)
	{
		M->CreateMeshSection(0, V, I, N, Uv, C, Tan, false);
	}
	else
	{
		M->UpdateMeshSection(0, V, N, Uv, C, Tan);
	}
	if (UMaterialInstanceDynamic* D = W.Paint.Get())
	{
		D->SetScalarParameterValue(TEXT("Wear"), T);
		D->SetScalarParameterValue(TEXT("Age"), W.Age);
	}
}

void UDHBlastSubsystem::Roll(FWave& W, float DeltaTime)
{
	W.Age += DeltaTime;
	if (W.Age <= 0.f)
	{
		return;
	}
	const float T = FMath::Clamp(W.Age / W.Time, 0.f, 1.f), Was = W.Front;
	// quick at first, then the sand's own weight slows it
	W.Front = W.Radius * (1.f - FMath::Pow(1.f - T, 2.4f));
	Build(W);
	// loose dust torn off the crest: it hangs where the wall has passed
	const float Step = FMath::Max(W.Radius * 0.16f, 320.f);
	const bool bSeen = ClearLeft > 0.f && FVector::Dist2D(W.At, ClearAt) < 3200.;		// somebody looks on closely: no cloud before the two
	if (W.Front - W.Dusted > Step && T < 0.92f && !bSeen)
	{
		W.Dusted = W.Front;
		if (UNiagaraSystem* N = FDHStock::Fx(TEXT("NS_DH_SandFront")))
		{
			const int32 Many = FMath::Clamp(FMath::RoundToInt(W.Front * UE_TWO_PI / FMath::Max(W.Height * 4.5f, 420.f)), 5, 26);
			const float Turn = FMath::FRand();
			for (int32 i = 0; i < Many; ++i)
			{
				const float A = (i + Turn) * UE_TWO_PI / Many;
				const int32 s = FMath::RoundToInt(A / UE_TWO_PI * W.Spokes) % W.Spokes;
				const int32 r = FMath::Clamp(FMath::RoundToInt(W.Front / W.Radius * W.Rings), 0, W.Rings);
				if (W.Loose[s * (W.Rings + 1) + r] < 0.5f)
				{
					continue;
				}
				const FVector P(W.At.X + FMath::Cos(A) * W.Front, W.At.Y + FMath::Sin(A) * W.Front, W.Floor[s * (W.Rings + 1) + r] + W.Height * 0.35f);
				if (UNiagaraComponent* C = UNiagaraFunctionLibrary::SpawnSystemAtLocation(GetWorld(), N, P, FRotator(0, FMath::RadiansToDegrees(A), 0), FVector::OneVector, true, false, ENCPoolMethod::AutoRelease))
				{
					C->SetVariableFloat(TEXT("Size"), FMath::Clamp(W.Height * 1.25f, 90.f, 2600.f) * (1.f - 0.4f * T));
					C->SetVariableFloat(TEXT("Speed"), FMath::Clamp(W.Radius / W.Time * (1.f - T) * 0.8f, 100.f, 5000.f));
					C->Activate(true);
				}
			}
		}
	}
	if (W.Damage > 0.f && W.Front > Was)
	{
		TArray<FOverlapResult> Near;
		GetWorld()->OverlapMultiByObjectType(Near, W.At, FQuat::Identity, FCollisionObjectQueryParams(FCollisionObjectQueryParams::AllDynamicObjects), FCollisionShape::MakeSphere(W.Front));
		AActor* Causer = W.Causer.Get();
		for (const FOverlapResult& O : Near)
		{
			AActor* A = O.GetActor();
			UPrimitiveComponent* P = O.GetComponent();
			if (!A || !P || A == Causer || W.Reached.Contains(A))
			{
				continue;
			}
			W.Reached.Add(A);
			const float K = FMath::Square(1.f - FMath::Clamp(FVector::Dist(A->GetActorLocation(), W.At) / W.Radius, 0.f, 1.f));
			const FVector Way = ((A->GetActorLocation() - W.At).GetSafeNormal2D() + FVector(0, 0, 0.35f)).GetSafeNormal();
			if (W.Damage * K > 1.f)
			{
				FHitResult H;
				H.ImpactPoint = H.Location = A->GetActorLocation();
				H.Component = P;
				UGameplayStatics::ApplyPointDamage(A, W.Damage * K, Way, H, Causer ? Causer->GetInstigatorController() : nullptr, Causer, UDHDamageBlast::StaticClass());
			}
			if (!IsValid(A))
			{
				continue;
			}
			if (P->IsSimulatingPhysics())
			{
				P->AddImpulse(Way * W.Push * (0.25f + K) * FDHStock::Give(P), NAME_None, true);
			}
			else if (ACharacter* Who = Cast<ACharacter>(A))
			{
				Who->GetCharacterMovement()->AddImpulse(Way * W.Push * (0.15f + K) * 0.5f, true);
			}
		}
	}
}

// ---------------------------------------------------------------------------------------------- every frame
void UDHBlastSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	UWorld* World = GetWorld();
	for (int32 i = Waves.Num() - 1; i >= 0; --i)
	{
		// harm done by a wave can start another blast and so another wave: it is worked on outside the list
		FWave W = MoveTemp(Waves[i]);
		Waves.RemoveAt(i);
		Roll(W, DeltaTime);
		if (W.Age < W.Time)
		{
			Waves.Insert(MoveTemp(W), i);
		}
		else if (W.Mesh.IsValid())
		{
			W.Mesh->DestroyComponent();
		}
	}
	for (int32 i = Holes.Num() - 1; i >= 0; --i)
	{
		FHole& H = Holes[i];
		H.Age += DeltaTime;
		if (H.Paint.IsValid())
		{
			H.Paint->SetScalarParameterValue(TEXT("Fill"), FMath::Clamp(H.Age / H.Life, 0.f, 1.f));
			H.Paint->SetScalarParameterValue(TEXT("Glow"), FMath::Max(1.f - H.Age / 5.f, 0.f));
		}
		if (H.Mesh.IsValid() && H.Age > H.Life * 0.55f)
		{
			// the wind levels it: it goes down into the sand, and whoever stands on it goes down with it
			const float K = FMath::SmoothStep(0.55f, 0.97f, H.Age / H.Life);
			H.Mesh->SetWorldLocation(H.At - FVector(0, 0, H.Radius * 0.36f * K));
		}
		if (H.Age > H.Life)
		{
			if (H.Mesh.IsValid())
			{
				H.Mesh->DestroyComponent();
			}
			Holes.RemoveAt(i);
		}
	}
	for (int32 i = Dusts.Num() - 1; i >= 0; --i)
	{
		Dusts[i].Left -= DeltaTime;
		if (Dusts[i].Left <= 0.f)
		{
			if (Dusts[i].Effect.IsValid())
			{
				Dusts[i].Effect->Deactivate();
			}
			Dusts.RemoveAtSwap(i);
		}
	}
	if (!IsValid(Set) || (Flying.IsEmpty() && Smoke.IsEmpty() && Shown == 0))
	{
		return;
	}
	const auto Fit = [](UInstancedStaticMeshComponent* M, const TArray<FTransform>& P)
	{
		while (M->GetInstanceCount() > P.Num())
		{
			M->RemoveInstance(M->GetInstanceCount() - 1);
		}
		const int32 Have = M->GetInstanceCount();
		if (Have)
		{
			M->BatchUpdateInstancesTransforms(0, TArray<FTransform>(P.GetData(), Have), true, true, true);
		}
		for (int32 i = Have; i < P.Num(); ++i)
		{
			M->AddInstance(P[i], true);
		}
	};
	const float Fall = World->GetGravityZ();
	TArray<FTransform> Places, Stones, Torn[3];
	for (int32 i = Flying.Num() - 1; i >= 0; --i)
	{
		FClod& C = Flying[i];
		C.Age += DeltaTime;
		if (C.Age > C.Life)
		{
			Flying.RemoveAtSwap(i);
			continue;
		}
		if (!C.V.IsZero())
		{
			C.V.Z += Fall * DeltaTime;
			C.P += C.V * DeltaTime;
			C.Q = FQuat(C.Spin.GetSafeNormal(), C.Spin.Size() * DeltaTime) * C.Q;
			FVector G, Up;
			if (C.V.Z < 0.f && FDHStock::Ground(World, C.P, G, Up, 400.f, 600.f) && C.P.Z < G.Z + C.Size * 0.3f)
			{
				C.P.Z = G.Z + C.Size * 0.1f;
				C.V = C.V.Size() > 700.f ? C.V.MirrorByVector(Up) * 0.26f : FVector::ZeroVector;
				if (C.Plate >= 0 && C.V.IsZero())
				{
					// it comes to lie on its face, a little askew
					const FVector Face = C.Q.GetUpVector() * (C.Q.GetUpVector().Z < 0. ? -1. : 1.);
					C.Q = FQuat::FindBetweenNormals(Face, (Up + FMath::VRand() * 0.15).GetSafeNormal()) * C.Q;
				}
			}
		}
		// at the end it sinks into the sand
		const float Left = FMath::Clamp((C.Life - C.Age) / 1.2f, 0.f, 1.f);
		(C.Plate >= 0 ? Torn[C.Plate] : C.bStone ? Stones : Places).Add(FTransform(C.Q, C.P - FVector(0, 0, (1.f - Left) * C.Size), FVector(C.Size * 0.01f)));
	}
	Shown = Places.Num() + Stones.Num();
	Fit(Set->Clods, Places);
	Fit(Set->Chips, Stones);
	for (int32 k = 0; k < 3; ++k)
	{
		Shown += Torn[k].Num();
		Fit(Set->Plates[k], Torn[k]);
	}
	TArray<FTransform> Balls[3];
	TArray<FVector4f> Data[3];
	ClearLeft -= DeltaTime;
	const FVector Beyond = ClearAt + (ClearAt - ClearEye).GetSafeNormal() * 900.;
	const float Shrink = FMath::Exp(-32.f * World->GetDeltaSeconds());
	for (int32 i = Smoke.Num() - 1; i >= 0; --i)
	{
		FPuff& P = Smoke[i];
		P.Age += DeltaTime;
		if (P.Age < 0.f)
		{
			continue;
		}
		if (P.Age > P.Life)
		{
			Smoke.RemoveAtSwap(i);
			continue;
		}
		P.V *= FMath::Exp(-2.6f * DeltaTime);
		P.V.Z += P.Rise * DeltaTime * 2.6f;
		P.P += P.V * DeltaTime;
		if (ClearLeft > 0.f)
		{
			// two of them are locked and somebody looks on: the dust stays at their feet
			const double Wide = P.Size * 0.6;
			const bool bNear = bClearEye ? FMath::PointDistToSegment(P.P, ClearEye, FMath::Lerp(ClearEye, ClearAt, 0.45)) < 500. + Wide : FVector::Dist(P.P, ClearAt) < 1500. + Wide || FMath::PointDistToSegment(P.P, ClearEye, Beyond) < 700. + Wide;
			// in the longer look fire and black smoke may stand, but the dust of a blow stays under the knees of the two
			const bool bHigh = bClearEye && P.Heat <= 0.f && P.P.Z + Wide > ClearFloor + ClearLow && FVector::Dist(P.P, ClearAt) < 1500. + Wide;
			if (bHigh || (bNear && (P.P.Z + Wide > ClearFloor + 210.f || FVector::Dist(P.P, ClearEye) < 700. + Wide)))
			{
				P.Size *= Shrink;
				P.V.Z = FMath::Min(P.V.Z, 0.);
				if (P.Size < 8.f)
				{
					P.Age = P.Life;
				}
			}
		}
		const float T = P.Age / P.Life;
		const float Grow = 1.f - FMath::Exp(-T * 7.f);
		const FQuat Turn(FVector(P.Q.Y, P.Q.Z, 0.3f).GetSafeNormal(), P.Age * 0.35f);
		Balls[P.Kind].Add(FTransform(Turn * P.Q, P.P, FVector(P.Size * 0.01f * (0.35f + 0.85f * Grow + 0.3f * T))));
		Data[P.Kind].Add(FVector4f(FMath::Clamp(P.Heat * (1.f - P.Age / FMath::Min(P.Life * 0.45f, 1.6f)), 0.f, 1.f), FMath::Clamp((T - 0.45f) / 0.55f, 0.f, 1.f), P.Tone, FMath::Frac(FMath::Abs(P.Q.Z) * 7.f)));
	}
	for (int32 k = 0; k < 3; ++k)
	{
		Shown += Balls[k].Num();
		Fit(Set->Puffs[k], Balls[k]);
		for (int32 i = 0; i < Data[k].Num(); ++i)
		{
			Set->Puffs[k]->SetCustomData(i, TArrayView<const float>(&Data[k][i].X, 4), i == Data[k].Num() - 1);
		}
	}
}
