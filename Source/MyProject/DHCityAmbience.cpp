#include "DHCityAmbience.h"

#include "Algo/Count.h"
#include "Components/AudioComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "DHBlast.h"
#include "DHCityCell.h"
#include "DHCityData.h"
#include "DHCrowdSubsystem.h"
#include "DHSky.h"
#include "DHTitleSubsystem.h"
#include "DHTram.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"

bool UDHCityAmbience::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UDHCityAmbience::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	if (IsRunningDedicatedServer() || !InWorld.GetMapName().EndsWith(TEXT("DH_OpenWorld")))
	{
		return;
	}
	static const TCHAR* Names[Num] = {TEXT("SW_DH_LoopCrowd"), TEXT("SW_DH_LoopMarket"), TEXT("SW_DH_LoopWorks"), TEXT("SW_DH_LoopWind"), TEXT("SW_DH_LoopStorm"), TEXT("SW_DH_LoopWater"), TEXT("SW_DH_LoopTram")};
	for (int32 I = 0; I < Num; ++I)
	{
		USoundBase* S = FDHStock::Sound(Names[I]);
		UAudioComponent* A = nullptr;
		if (S && I >= Water)
		{
			// these two are somewhere: one hears where
			USoundAttenuation* Fall = NewObject<USoundAttenuation>(this);
			Fall->Attenuation.bAttenuate = Fall->Attenuation.bSpatialize = true;
			Fall->Attenuation.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;
			Fall->Attenuation.dBAttenuationAtMax = -40.f;
			Fall->Attenuation.AttenuationShapeExtents = FVector(I == Water ? 650.f : 900.f, 0, 0);
			Fall->Attenuation.FalloffDistance = I == Water ? 3200.f : 7500.f;
			A = UGameplayStatics::SpawnSoundAtLocation(&InWorld, S, FVector::ZeroVector, FRotator::ZeroRotator, .001f, 1.f, 0.f, Fall, nullptr, false);
		}
		else if (S)
		{
			A = UGameplayStatics::SpawnSound2D(&InWorld, S, .001f, 1.f, 0.f, nullptr, false, false);
		}
		Loops.Add(A);
	}
}

void UDHCityAmbience::Listen()
{
	UWorld* W = GetWorld();
	if (!bFound)
	{
		for (TActorIterator<ADHCityCell> It(W); It; ++It)
		{
			TInlineComponentArray<UInstancedStaticMeshComponent*> All(*It);
			for (const UInstancedStaticMeshComponent* C : All)
			{
				if (C->GetStaticMesh() && C->GetStaticMesh()->GetName().Contains(TEXT("fountain")))
				{
					for (int32 I = 0; I < C->GetInstanceCount(); ++I)
					{
						FTransform T;
						C->GetInstanceTransform(I, T, true);
						Fountains.Add(T.GetLocation() + FVector(0, 0, 120));
					}
				}
			}
			bFound = true;
		}
	}
	const APlayerController* PC = W->GetFirstPlayerController();
	const UDHCrowdSubsystem* People = W->GetSubsystem<UDHCrowdSubsystem>();
	const UDHCityData* City = People ? People->GetCity() : nullptr;
	if (!PC || !PC->PlayerCameraManager || !City)
	{
		return;
	}
	const FVector Ear = PC->PlayerCameraManager->GetCameraLocation();
	if (const UDHTramLine* Trams = W->GetSubsystem<UDHTramLine>())
	{
		Line = Trams->GetNearest(Ear);
	}
	double Ground = Ear.Z;
	const double Out = FVector2D::Distance(FVector2D(Ear), City->Center);
	City->Ground(Ear.X, Ear.Y, Ground);
	const float Low = FMath::Clamp(1.f - float(Ear.Z - Ground - 1500.) / 6000.f, .15f, 1.f), In = FMath::Clamp(float(57000. - Out) / 9000.f, 0.f, 1.f);
	float Voices = 0, Stalls = 0, Trade = 0;
	const auto Near = [&Ear](const FVector& At, double Full)
	{
		return float(1. / (1. + FMath::Square(FVector::Dist2D(At, Ear) / Full)));
	};
	for (const FDHResident& P : People->GetPeople())
	{
		if (FMath::Abs(P.At.X - Ear.X) < 6000. && FMath::Abs(P.At.Y - Ear.Y) < 6000.)
		{
			const float K = Near(P.At, 1300.);
			Voices += P.State == FDHResident::EState::Flee ? 2.f * K : K;
			Stalls += P.Job == EDHCivilJob::Merchant ? K : 0.f;
		}
	}
	for (const FDHCitySpot& S : City->Spots)
	{
		if (S.Quarter == EDHQuarter::Works && S.Kind == EDHSpot::Work)
		{
			Trade += Near(S.At, 3600.);
		}
	}
	const auto Full = [](float N, float Half) { return N / (N + Half); };
	Want[Crowd] = .62f * Full(Voices, 9.f) * Low * In;
	Want[Market] = .55f * Full(FMath::Max(Stalls - .4f, 0.f), 4.f) * Low * In;
	Want[Works] = .60f * Full(Trade, 7.f) * FMath::Lerp(.4f, 1.f, Low) * In;
	Want[Wind] = FMath::Lerp(.42f, .30f - .20f * Full(Voices, 9.f) + .16f * (1.f - Low), In);
	if (const UDHSkySubsystem* Sky = W->GetSubsystem<UDHSkySubsystem>())
	{
		// sand in the air: the wind takes over, and what is said in the street is lost in it
		const float Blows = Sky->GetStorm();
		const float Loom = Sky->GetLoom();
		Want[Storm] = FMath::Max(.95f * Blows, .42f * Loom * Loom) * FMath::Lerp(1.f, .8f, In);		// its wall is heard before it is there
		Want[Wind] = FMath::Lerp(Want[Wind], .55f, Blows);
		Want[Crowd] *= 1.f - .6f * Blows;
		Want[Market] *= 1.f - .5f * Blows;
	}
	Want[Water] = Fountains.Num() ? .55f : 0.f;
	Want[Tram] = Line.IsValid() ? .16f + .55f * FMath::Clamp(Line->GetPace() / 1350.f, 0.f, 1.f) : 0.f;
	if (Fountains.Num() && Loops[Water])
	{
		FVector Best = Fountains[0];
		for (const FVector& F : Fountains)
		{
			Best = FVector::DistSquared(F, Ear) < FVector::DistSquared(Best, Ear) ? F : Best;
		}
		Loops[Water]->SetWorldLocation(Best);
	}
}

void UDHCityAmbience::Tick(float Dt)
{
	if (Loops.Num() < Num)
	{
		return;
	}
	if ((Next -= Dt) <= 0.f)
	{
		Next = .33f;
		Listen();
	}
	if (Line.IsValid() && Loops[Tram])
	{
		FVector At;
		float Yaw;
		Line->Where(At, Yaw);
		Loops[Tram]->SetWorldLocation(At);
		Loops[Tram]->SetPitchMultiplier(.72f + .34f * FMath::Clamp(Line->GetPace() / 1350.f, 0.f, 1.f));
	}
	const float Quiet = UDHTitleSubsystem::IsUp(GetWorld()) ? .35f : 1.f;
	for (int32 I = 0; I < Num; ++I)
	{
		const float To = Want[I] * Quiet, Old = Now[I];
		Now[I] = FMath::FInterpTo(Now[I], To, Dt, 1.6f);
		if (Loops[I] && (FMath::Abs(Now[I] - Old) > .0004f || Old == 0.f))
		{
			Loops[I]->SetVolumeMultiplier(FMath::Max(Now[I], .001f));
		}
	}
}

FString UDHCityAmbience::Report() const
{
	return FString::Printf(TEXT("crowd %.2f  market %.2f  works %.2f  wind %.2f  storm %.2f  water %.2f  tram %.2f; %d fountains, %d of 7 play"), Now[Crowd], Now[Market], Now[Works], Now[Wind], Now[Storm], Now[Water], Now[Tram], Fountains.Num(),
		int32(Algo::CountIf(Loops, [](const UAudioComponent* A) { return A && A->IsPlaying(); })));
}
