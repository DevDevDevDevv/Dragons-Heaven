#include "DHDust.h"

#include "Components/BoxComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "DHBlast.h"
#include "DHGraphicsSubsystem.h"
#include "DHHoverBrain.h"
#include "DHHoverMovementComponent.h"
#include "DHHoverVehicle.h"
#include "DHSky.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

DEFINE_LOG_CATEGORY_STATIC(LogDHDust, Log, All);

namespace DHDustLocal
{
	/** Clouds there can be at once; the oldest makes room for the next. */
	constexpr int32 Most = 1800;
	/** Data of one: when it was born, how long it lasts, how wide it gets (cm), a number of its own, how thick it is, and its place. */
	constexpr int32 Data = 8;
}

UDHDustSubsystem* UDHDustSubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHDustSubsystem>() : nullptr;
}

double UDHDustSubsystem::Height(double X, double Y)
{
	// every eighth metre of the land, as it was made (ArtCollection/Environment/World/DH_World_Height.r16)
	constexpr int32 Side = 1017;
	static const TArray<uint8> Raw = []
	{
		TArray<uint8> R;
		const FString File = FPaths::ProjectContentDir() / TEXT("DragonsHeaven/Data/heights.r16");
		if (!FFileHelper::LoadFileToArray(R, *File) || R.Num() != Side * Side * 2)
		{
			UE_LOG(LogDHDust, Error, TEXT("%s is missing or has the wrong size"), *File);
			R.Reset();
		}
		return R;
	}();
	if (Raw.IsEmpty())
	{
		return 0.;
	}
	const uint16* H = reinterpret_cast<const uint16*>(Raw.GetData());
	const double U = FMath::Clamp((X * 0.01 + 4064.) / 8., 0., Side - 1.001), V = FMath::Clamp((Y * 0.01 + 4064.) / 8., 0., Side - 1.001);
	const int32 I = int32(U), J = int32(V);
	const double Fu = U - I, Fv = V - J;
	const auto At = [H](int32 A, int32 B) { return (double(H[B * Side + A]) - 32768.) / 64. * 100.; };
	return FMath::Lerp(FMath::Lerp(At(I, J), At(I + 1, J), Fu), FMath::Lerp(At(I, J + 1), At(I + 1, J + 1), Fu), Fv);
}

void UDHDustSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/DragonsHeaven/FX/Meshes/SM_DH_Cloud.SM_DH_Cloud"));
	if (!M || !UDHSkySubsystem::Get(this))
	{
		return;
	}
	FActorSpawnParameters Spawn;
	Spawn.ObjectFlags |= RF_Transient;
	AActor* Host = InWorld.SpawnActor<AActor>(Spawn);
	Clouds = NewObject<UInstancedStaticMeshComponent>(Host, TEXT("Clouds"));
	Host->SetRootComponent(Clouds);
	Clouds->SetMobility(EComponentMobility::Movable);
	Clouds->SetStaticMesh(M);
	Clouds->SetNumCustomDataFloats(DHDustLocal::Data);
	Clouds->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Clouds->SetCastShadow(false);
	Clouds->bReceivesDecals = false;
	Clouds->SetGenerateOverlapEvents(false);
	Clouds->SetCanEverAffectNavigation(false);
	// the material turns each cloud to the eye, lets it grow and carries it with the wind; the mesh itself only says about where it is
	Clouds->RegisterComponent();
}

void UDHDustSubsystem::Cloud(const FVector& Ground, float Wide, float Lasts, float Thick)
{
	if (Clouds)
	{
		Puffs.Add({Ground, GetWorld()->GetTimeSeconds(), Lasts, Wide * 100.f, Dice.FRand(), Thick, 0.f});
	}
}

void UDHDustSubsystem::Lay()
{
	const double Now = GetWorld()->GetTimeSeconds();
	Puffs.RemoveAll([Now](const FPuff& P) { return Now - P.Born > P.Lasts; });
	if (Puffs.Num() > DHDustLocal::Most)
	{
		// the oldest go first
		Puffs.Sort([](const FPuff& A, const FPuff& B) { return A.Born > B.Born; });
		Puffs.SetNum(DHDustLocal::Most, EAllowShrinking::No);
	}
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const FVector Eye = PC && PC->PlayerCameraManager ? PC->PlayerCameraManager->GetCameraLocation() : FVector::ZeroVector;
	for (FPuff& P : Puffs)
	{
		P.Far = float(FVector::DistSquared(P.At, Eye));
	}
	Puffs.Sort([](const FPuff& A, const FPuff& B) { return A.Far > B.Far; });
	const int32 Had = Clouds->GetInstanceCount();
	Places.Reset();
	for (int32 I = 0, N = FMath::Max(Puffs.Num(), Had); I < N; ++I)
	{
		// room for the drift; those that are not needed are made nothing, not taken away
		Places.Add(I < Puffs.Num() ? FTransform(FQuat::Identity, Puffs[I].At, FVector(Puffs[I].Size / 100.f * 2.4f)) : FTransform(FQuat::Identity, FVector(0, 0, -50000.), FVector::ZeroVector));
	}
	if (Places.Num() > Had)
	{
		TArray<FTransform> More(&Places[Had], Places.Num() - Had);
		Clouds->AddInstances(More, false, true);
	}
	if (Had > 0)
	{
		Clouds->BatchUpdateInstancesTransforms(0, MakeArrayView(Places.GetData(), Had), true, false, true);
	}
	for (int32 I = 0; I < Puffs.Num(); ++I)
	{
		const FPuff& P = Puffs[I];
		const float D[DHDustLocal::Data] = {float(P.Born), P.Lasts, P.Size, P.Own, P.Thick, float(P.At.X), float(P.At.Y), float(P.At.Z)};
		Clouds->SetCustomData(I, MakeArrayView(D, DHDustLocal::Data), false);
	}
	if (Places.Num())
	{
		Clouds->MarkRenderInstancesDirty();
	}
}

void UDHDustSubsystem::Ride(uint32 Who, const FVector& Ground, float Speed, float Weight, float Hang)
{
	FWay& W = Ways.FindOrAdd(Who);
	const double Now = GetWorld()->GetTimeSeconds();
	if (Now - W.Seen > 1.5 || FVector::DistSquared2D(W.Last, Ground) > FMath::Square(9000.))
	{
		W.Last = Ground;
		W.Since = 0.f;
	}
	W.Seen = Now;
	const float Fast = FMath::Clamp((Speed - 600.f) / 2600.f, 0.f, 1.4f);
	const FVector Step = Ground - W.Last;
	const double Way = Step.Size2D();
	if (Fast <= 0.f || Way < 1.)
	{
		W.Last = Ground;
		return;
	}
	// one every nine metres near by, sparser and wider far away: there nobody can count them
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const FVector Eye = PC && PC->PlayerCameraManager ? PC->PlayerCameraManager->GetCameraLocation() : FVector::ZeroVector;
	const float Far = float(FVector::Dist2D(Eye, Ground)), Apart = Far < 30000.f ? 900.f : Far < 90000.f ? 1500.f : 2400.f;
	const UDHSkySubsystem* Sky = UDHSkySubsystem::Get(this);
	const float Calm = Sky ? 1.f - 0.8f * Sky->GetStorm() : 1.f;
	double Gone = Apart - W.Since;
	for (; Gone < Way; Gone += Apart)
	{
		const FVector P = W.Last + Step * (Gone / Way) + FVector(Dice.FRandRange(-160.f, 160.f), Dice.FRandRange(-160.f, 160.f), 0.f);
		// the faster and the heavier, the wider and the longer it hangs
		Cloud(P, (13.f + 19.f * Fast) * FMath::Sqrt(Weight) * Dice.FRandRange(0.75f, 1.3f) * FMath::Lerp(1.f, 2.9f, FMath::Clamp((Far - 20000.f) / 130000.f, 0.f, 1.f)), (26.f + 42.f * Fast) * Hang * Dice.FRandRange(0.7f, 1.25f) * FMath::Lerp(1.f, 1.7f, FMath::Clamp((Far - 40000.f) / 80000.f, 0.f, 1.f)), FMath::Clamp(0.35f + 0.6f * Fast, 0.f, 1.f) * Calm * FMath::Lerp(0.6f, 1.f, Hang));
	}
	W.Since = float(Way - (Gone - Apart));
	W.Last = Ground;
}

/** The player's own machine and everybody else's. */
void UDHDustSubsystem::Vehicles()
{
	for (TActorIterator<ADHHoverVehicle> It(GetWorld()); It; ++It)
	{
		const ADHHoverVehicle* V = *It;
		const float Speed = V->IsHidden() ? 0.f : FMath::Abs(V->Hover->GetForwardSpeed());
		if (Speed < 650.f || V->Hover->GetGroundContact() < 0.3f)
		{
			continue;
		}
		// over paving there is nothing to whirl up
		FVector G, N;
		bool bSand = false;
		if (FDHStock::Ground(GetWorld(), V->GetActorLocation(), G, N, 50.f, 900.f, &bSand) && bSand)
		{
			// those who fight circle over the same sand again and again: at full length their dust would soon hide the whole fight
			const bool bFights = V->Brain && V->Brain->IsAwake() && !V->IsPlayerControlled();
			Ride(V->GetUniqueID(), G, Speed, FMath::Clamp(V->MassKg / 6000.f, 1.f, 3.f) * (bFights ? 0.5f : 1.f), bFights ? 0.3f : 1.f);
		}
	}
}

void UDHDustSubsystem::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Clouds)
	{
		return;
	}
	SinceLook += DeltaSeconds;
	if (SinceLook > 0.12f)
	{
		SinceLook = 0.f;
		Vehicles();
		const UGameInstance* I = GetWorld()->GetGameInstance();
		const UDHGraphicsSubsystem* G = I ? I->GetSubsystem<UDHGraphicsSubsystem>() : nullptr;
		Clouds->SetVisibility(!G || G->GetOption(TEXT("Sand")) > 0);
		if (Ways.Num() > 200)
		{
			const double Now = GetWorld()->GetTimeSeconds();
			for (auto It = Ways.CreateIterator(); It; ++It)
			{
				if (Now - It.Value().Seen > 5.)
				{
					It.RemoveCurrent();
				}
			}
		}
	}
	SinceLay += DeltaSeconds;
	if (SinceLay > 0.2f && (Puffs.Num() || Clouds->GetInstanceCount()))
	{
		SinceLay = 0.f;
		Lay();
	}
}

FString UDHDustSubsystem::Report() const
{
	return FString::Printf(TEXT("%d clouds, %d ways"), Clouds ? Puffs.Num() : -1, Ways.Num());
}
