#include "DHShipSounds.h"

#include "Components/AudioComponent.h"
#include "DHBlast.h"
#include "DHShipPlan.h"
#include "Dom/JsonObject.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"

namespace DHShipSoundsLocal
{
	constexpr float Loud = 0.55f;
}

UDHShipSounds::UDHShipSounds()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void UDHShipSounds::Build(bool bStation)
{
	for (FHeard& H : All)
	{
		Stop(H);
	}
	All.Reset();
	Voices.Reset();
	bIsStation = bStation;
	FString Text;
	TSharedPtr<FJsonObject> Root;
	if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("DragonsHeaven/Data/ship_sounds.json"))) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root)
	{
		return;
	}
	const TArray<TSharedPtr<FJsonValue>>* Rows = nullptr;
	if (!Root->TryGetArrayField(TEXT("sounds"), Rows))
	{
		return;
	}
	for (const TSharedPtr<FJsonValue>& V : *Rows)
	{
		const TSharedPtr<FJsonObject>* O = nullptr;
		const TArray<TSharedPtr<FJsonValue>>* At = nullptr;
		if (!V->TryGetObject(O) || (*O)->GetStringField(TEXT("on")) != (bStation ? TEXT("station") : TEXT("ship")) || !(*O)->TryGetArrayField(TEXT("at"), At) || At->Num() < 3)
		{
			continue;
		}
		FHeard& H = All.AddDefaulted_GetRef();
		H.Room = *(*O)->GetStringField(TEXT("room"));
		H.Loop = TEXT("SW_DH_") + (*O)->GetStringField(TEXT("loop"));
		H.At = FVector((*At)[0]->AsNumber(), (*At)[1]->AsNumber(), (*At)[2]->AsNumber()) * 100.;
		H.Power = float((*O)->GetNumberField(TEXT("power")));
		H.Pitch = float((*O)->GetNumberField(TEXT("pitch")));
		H.Far = float((*O)->GetNumberField(TEXT("far"))) * 100.f;
	}
}

void UDHShipSounds::Start(FHeard& H)
{
	USoundBase* S = FDHStock::Sound(*H.Loop);
	USceneComponent* On = GetOwner() ? GetOwner()->GetRootComponent() : nullptr;
	if (!S || !On)
	{
		return;
	}
	USoundAttenuation* Fall = NewObject<USoundAttenuation>(this);
	Fall->Attenuation.bAttenuate = Fall->Attenuation.bSpatialize = true;
	Fall->Attenuation.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;
	Fall->Attenuation.dBAttenuationAtMax = -38.f;
	Fall->Attenuation.AttenuationShapeExtents = FVector(H.Far * 0.12f, 0, 0);
	Fall->Attenuation.FalloffDistance = H.Far;
	UAudioComponent* A = UGameplayStatics::SpawnSoundAttached(S, On, NAME_None, H.At, EAttachLocation::KeepRelativeOffset, true, 0.001f, H.Pitch, FMath::FRand() * 8.f, Fall, nullptr, false);
	if (!A)
	{
		return;
	}
	A->SetLowPassFilterEnabled(true);
	H.Voice = Voices.IndexOfByPredicate([](const TObjectPtr<UAudioComponent>& V) { return V == nullptr; });
	if (H.Voice == INDEX_NONE)
	{
		H.Voice = Voices.AddDefaulted();
	}
	Voices[H.Voice] = A;
	H.Now = 0.f;
}

void UDHShipSounds::Stop(FHeard& H)
{
	if (Voices.IsValidIndex(H.Voice) && Voices[H.Voice])
	{
		Voices[H.Voice]->Stop();
		Voices[H.Voice]->DestroyComponent();
		Voices[H.Voice] = nullptr;
	}
	H.Voice = INDEX_NONE;
	H.Now = 0.f;
}

void UDHShipSounds::EndPlay(const EEndPlayReason::Type Reason)
{
	for (FHeard& H : All)
	{
		Stop(H);
	}
	Super::EndPlay(Reason);
}

void UDHShipSounds::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	SinceLook += DeltaTime;
	if (SinceLook > 0.25f && GetOwner())
	{
		SinceLook = 0.f;
		const APlayerController* PC = GetWorld()->GetFirstPlayerController();
		if (!PC)
		{
			return;
		}
		FVector Eye, Front, Right;
		PC->GetAudioListenerPosition(Eye, Front, Right);
		const FVector P = GetOwner()->GetActorTransform().InverseTransformPosition(Eye);
		const FDHShipRoom* In = bIsStation ? nullptr : FDHShipPlan::Get().RoomAt(P);
		TArray<TPair<float, int32>> Near;
		for (int32 I = 0; I < All.Num(); ++I)
		{
			FHeard& H = All[I];
			H.Want = 0.f;
			const double Away = FVector::Dist(H.At, P);
			if (Away > H.Far * 1.05)
			{
				continue;
			}
			const FDHShipRoom* Of = bIsStation ? nullptr : FDHShipPlan::Get().Room(H.Room);
			const bool bSame = bIsStation ? Away < H.Far * 0.55 : In && (In->Id == H.Room || (Of && Of->Holds(P, 30.)));
			const bool bFloor = !bSame && FMath::Abs(H.At.Z - P.Z) > 450.;
			H.Dull = bSame ? 1.f : 0.f;
			H.Want = H.Power * DHShipSoundsLocal::Loud * (bSame ? 1.f : bFloor ? 0.22f : 0.5f);
			Near.Emplace(H.Want * float(1. - Away / (H.Far * 1.1)), I);
		}
		Near.Sort([](const TPair<float, int32>& A, const TPair<float, int32>& B) { return A.Key > B.Key; });
		for (int32 I = Most; I < Near.Num(); ++I)
		{
			All[Near[I].Value].Want = 0.f;
		}
	}
	for (FHeard& H : All)
	{
		if (H.Voice == INDEX_NONE)
		{
			if (H.Want <= 0.f)
			{
				continue;
			}
			Start(H);
		}
		UAudioComponent* A = Voices.IsValidIndex(H.Voice) ? Voices[H.Voice].Get() : nullptr;
		if (!A)
		{
			H.Voice = INDEX_NONE;
			H.Want = 0.f;
			continue;
		}
		H.Now = FMath::FInterpConstantTo(H.Now, H.Want, DeltaTime, 0.6f);
		if (H.Now <= 0.f && H.Want <= 0.f)
		{
			Stop(H);
			continue;
		}
		A->SetVolumeMultiplier(FMath::Max(H.Now, 0.001f));
		A->SetLowPassFilterFrequency(H.Dull > 0.5f ? 18000.f : 900.f);
	}
}

FString UDHShipSounds::Report() const
{
	FString Out;
	for (const FHeard& H : All)
	{
		if (H.Voice != INDEX_NONE)
		{
			Out += FString::Printf(TEXT("%s %s %.2f; "), *H.Room.ToString(), *H.Loop.RightChop(6), H.Now);
		}
	}
	return FString::Printf(TEXT("%d known, playing: %s"), All.Num(), Out.IsEmpty() ? TEXT("none") : *Out);
}
