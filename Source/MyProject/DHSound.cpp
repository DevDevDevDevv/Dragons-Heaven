#include "DHSound.h"

#include "AudioDeviceManager.h"
#include "AudioMixerBlueprintLibrary.h"
#include "AudioMixerDevice.h"
#include "AudioMixerSubmix.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "DHAirship.h"
#include "DHBlast.h"
#include "DHHoverVehicle.h"
#include "DHImpact.h"
#include "DHMech.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/ReverbEffect.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#include "Sound/SoundConcurrency.h"
#include "SubmixEffects/AudioMixerSubmixEffectDynamicsProcessor.h"
#include "TimerManager.h"

namespace DHSoundLocal
{
	/** Sound goes 340 m in a second; over the desert a little of the truth is enough. */
	constexpr float Slow = 45000.f;

	struct FFar
	{
		const TCHAR* Of;
		const TCHAR* Is;
		/** From here on it is heard instead of the near one, and from there on alone, cm. */
		float From, To, Reach;
	};
	const FFar Fars[] = {
		{TEXT("SW_DH_Foot"), TEXT("SW_DH_FootFar"), 3500.f, 11000.f, 70000.f},
		{TEXT("SW_DH_GunAuto"), TEXT("SW_DH_FootFar"), 9000.f, 30000.f, 120000.f},
		{TEXT("SW_DH_GunShell"), TEXT("SW_DH_GunFar"), 16000.f, 60000.f, 300000.f},
		{TEXT("SW_DH_GunSiege"), TEXT("SW_DH_GunFar"), 26000.f, 90000.f, 400000.f},
	};

	bool Ear(const UWorld* W, FVector& At)
	{
		const APlayerController* PC = W ? W->GetFirstPlayerController() : nullptr;
		if (!PC || !PC->PlayerCameraManager)
		{
			return false;
		}
		At = PC->PlayerCameraManager->GetCameraLocation();
		return true;
	}

	/** At most so many of one kind at a time: the oldest makes room, so that a new shot is never the one that is missing. */
	USoundConcurrency* Crowd(const TCHAR* Name)
	{
		static TMap<FName, USoundConcurrency*> Seen;
		USoundConcurrency*& C = Seen.FindOrAdd(Name);
		if (!C)
		{
			C = NewObject<USoundConcurrency>();
			C->AddToRoot();
			C->Concurrency.MaxCount = 7;
			C->Concurrency.ResolutionRule = EMaxConcurrentResolutionRule::StopQuietest;
		}
		return C;
	}

	void Sing(UWorld* W, USoundBase* S, const TCHAR* Name, const FVector& At, float Volume, float Pitch, USoundAttenuation* Fall)
	{
		if (UDHSoundSubsystem* Me = W->GetSubsystem<UDHSoundSubsystem>())
		{
			++Me->Played.FindOrAdd(Name);
		}
		// aboard a ship that flies the place itself flies: a shot left where it was fired would be a hundred metres behind before it has rung out
		const ADHAirship* Ship = ADHAirship::Get(W);
		if (Ship && !ADHAirship::SpeedAt(W, At).IsNearlyZero(1.))
		{
			UGameplayStatics::SpawnSoundAttached(S, Ship->GetRootComponent(), NAME_None, At, EAttachLocation::KeepWorldPosition, false, Volume, Pitch, 0.f, Fall, Crowd(Name), true);
			return;
		}
		UGameplayStatics::PlaySoundAtLocation(W, S, At, Volume, Pitch, 0.f, Fall, Crowd(Name));
	}
}

// ---------------------------------------------------------------------------------------------- the hands at a gun
void FDHSound::Hands(const UObject* Context, const TMap<FName, float>& Marks, float From, float To, const FVector& At, float Volume)
{
	static const TPair<FName, const TCHAR*> Plain[] = {{TEXT("open0"), TEXT("SW_DH_BarrelOpen")}, {TEXT("eject"), TEXT("SW_DH_ShellOut")}, {TEXT("load1"), TEXT("SW_DH_RoundIn")}, {TEXT("close1"), TEXT("SW_DH_BarrelShut")}};
	bool bOwn = false;
	for (const TPair<FName, float>& M : Marks)
	{
		TStringBuilder<64> Name;
		M.Key.AppendString(Name);
		const FStringView V = Name.ToView();
		if (!V.StartsWith(TEXT("snd_")))
		{
			continue;
		}
		bOwn = true;
		if (M.Value >= From && M.Value < To)
		{
			int32 Cut = V.Len();
			V.FindChar(TEXT('#'), Cut);
			Play(Context, *FString::Printf(TEXT("SW_DH_%s"), *FString(V.SubStr(4, (Cut == INDEX_NONE ? V.Len() : Cut) - 4))), At, Volume, FMath::FRandRange(0.97f, 1.03f), 2500.f);
		}
	}
	for (const TPair<FName, const TCHAR*>& P : Plain)
	{
		const float* T = bOwn ? nullptr : Marks.Find(P.Key);
		if (T && *T >= From && *T < To)
		{
			Play(Context, P.Value, At, Volume, FMath::FRandRange(0.97f, 1.03f), 2500.f);
		}
	}
}

// ---------------------------------------------------------------------------------------------- one sound
USoundBase* FDHSound::Take(const TCHAR* Name)
{
	struct FTakes
	{
		TArray<USoundBase*, TInlineAllocator<5>> All;
		int32 Last = INDEX_NONE;
	};
	static TMap<FName, FTakes> Known;
	FTakes& T = Known.FindOrAdd(Name);
	if (T.All.IsEmpty())
	{
		// looked for once: asking for what does not exist goes to the disk each time
		for (USoundBase* S = FDHStock::Sound(Name); S && T.All.Num() < 9; S = FDHStock::Sound(*FString::Printf(TEXT("%s_%d"), Name, T.All.Num() + 1)))
		{
			T.All.Add(S);
		}
		if (T.All.IsEmpty())
		{
			return nullptr;
		}
	}
	const int32 N = T.All.Num();
	T.Last = N == 1 ? 0 : T.Last == INDEX_NONE ? FMath::RandHelper(N) : (T.Last + 1 + FMath::RandHelper(N - 1)) % N;
	return T.All[T.Last];
}

USoundAttenuation* FDHSound::Fall(float Reach, bool bWalls)
{
	static TMap<int32, USoundAttenuation*> Falls;
	USoundAttenuation*& A = Falls.FindOrAdd(FMath::RoundToInt(Reach / 500.f) * 2 + (bWalls ? 1 : 0));
	if (!A)
	{
		A = NewObject<USoundAttenuation>();
		A->AddToRoot();
		FSoundAttenuationSettings& S = A->Attenuation;
		S.bAttenuate = true;
		S.bSpatialize = true;
		S.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;
		S.dBAttenuationAtMax = -46.f;
		S.AttenuationShapeExtents = FVector(Reach * 0.035f, 0, 0);
		S.FalloffDistance = Reach;
		S.bAttenuateWithLPF = true;
		S.LPFRadiusMin = Reach * 0.12f;
		S.LPFRadiusMax = Reach;
		S.LPFFrequencyAtMin = 20000.f;
		S.LPFFrequencyAtMax = 900.f;
		// the room answers what is far off in it more than what is at the ear
		S.bEnableReverbSend = true;
		S.ReverbSendMethod = EReverbSendMethod::Linear;
		S.ReverbDistanceMin = 0.f;
		S.ReverbDistanceMax = 2500.f;
		S.ReverbWetLevelMin = 0.45f;
		S.ReverbWetLevelMax = 0.95f;
		S.bEnableOcclusion = bWalls;
		S.OcclusionTraceChannel = ECC_Visibility;
		S.OcclusionLowPassFilterFrequency = 1300.f;
		S.OcclusionVolumeAttenuation = 0.62f;
		S.OcclusionInterpolationTime = 0.12f;
	}
	return A;
}

void FDHSound::Play(const UObject* Context, const TCHAR* Name, const FVector& At, float Volume, float Pitch, float Reach)
{
	using namespace DHSoundLocal;
	UWorld* W = Context ? Context->GetWorld() : nullptr;
	if (!W || !Name)
	{
		return;
	}
	FVector Head = At;
	Ear(W, Head);
	const float Away = float(FVector::Dist(Head, At));
	const ADHAirship* Ship = ADHAirship::Get(W);
	const bool bHeadIn = Ship && Ship->Holds(Head), bIn = Ship && Ship->Holds(At);
	if (bHeadIn && FCString::Strcmp(Name, TEXT("SW_DH_ShipLift")) == 0)
	{
		// who is in it when it lifts off hears it with the whole body, from everywhere
		if (USoundBase* S = Take(TEXT("SW_DH_ShipLiftIn")))
		{
			UGameplayStatics::PlaySound2D(W, S, Volume);
			if (UDHSoundSubsystem* Me = W->GetSubsystem<UDHSoundSubsystem>())
			{
				++Me->Played.FindOrAdd(TEXT("SW_DH_ShipLiftIn"));
			}
			return;
		}
	}
	const float P = Pitch * FMath::FRandRange(0.965f, 1.035f);
	float Near = Volume;
	if (!bIn && !bHeadIn)
	{
		for (const FFar& F : Fars)
		{
			if (Away <= F.From || FCString::Strncmp(Name, F.Of, FCString::Strlen(F.Of)) != 0)
			{
				continue;
			}
			const float K = FMath::SmoothStep(F.From, F.To, Away);
			USoundBase* S = Away < F.Reach ? Take(F.Is) : nullptr;
			if (S)
			{
				FTimerHandle T;
				W->GetTimerManager().SetTimer(T, FTimerDelegate::CreateWeakLambda(W, [W, S, Is = F.Is, At, V = Volume * FMath::Sqrt(K), P, A = Fall(F.Reach, false)] { Sing(W, S, Is, At, V, P, A); }), FMath::Max(Away / Slow, 0.01f), false);
				Near = Volume * FMath::Sqrt(1.f - K);
			}
			break;
		}
	}
	USoundBase* S = Away < Reach * 1.05f && Near > 0.02f ? Take(Name) : nullptr;
	if (!S)
	{
		return;
	}
	USoundAttenuation* A = Fall(Reach, Reach < 60000.f);
	const float Late = Away > 9000.f ? Away / Slow : 0.f;
	if (Late <= 0.f)
	{
		Sing(W, S, Name, At, Near, P, A);
		return;
	}
	FTimerHandle T;
	W->GetTimerManager().SetTimer(T, FTimerDelegate::CreateWeakLambda(W, [W, S, Is = FString(Name), At, Near, P, A] { Sing(W, S, *Is, At, Near, P, A); }), Late, false);
}

// ---------------------------------------------------------------------------------------------- bullets
void FDHSound::Landed(const UObject* Context, const FHitResult& Hit, float Weight)
{
	UWorld* W = Context ? Context->GetWorld() : nullptr;
	UDHSoundSubsystem* Me = W ? W->GetSubsystem<UDHSoundSubsystem>() : nullptr;
	// a handful of scrap lands at once: two or three are enough to tell of it
	if (!Me || W->GetTimeSeconds() - Me->LastLanded < 0.025)
	{
		return;
	}
	Me->LastLanded = W->GetTimeSeconds();
	const FVector At = Hit.ImpactPoint;
	const TCHAR* const Names[] = {TEXT("SW_DH_ShotSand"), TEXT("SW_DH_ShotStone"), TEXT("SW_DH_ShotSteel"), TEXT("SW_DH_ShotWood"), TEXT("SW_DH_ShotCloth")};
	Play(W, Names[FMath::Min(int32(FDHImpact::SurfaceOf(Hit)), 4)], At + Hit.ImpactNormal * 10.f, FMath::Min(0.5f * Weight, 1.f), 1.f / FMath::Pow(Weight, 0.3f), 5500.f * Weight);
}

void FDHSound::Struck(const UObject* Context, const FVector& At, float Weight)
{
	Play(Context, TEXT("SW_DH_ShotBody"), At, FMath::Min(0.85f * Weight, 1.2f), 1.f, 6000.f);
}

void FDHSound::Flew(const UObject* Context, const FVector& From, const FVector& To)
{
	UWorld* W = Context ? Context->GetWorld() : nullptr;
	UDHSoundSubsystem* Me = W ? W->GetSubsystem<UDHSoundSubsystem>() : nullptr;
	const APlayerController* PC = W ? W->GetFirstPlayerController() : nullptr;
	const APawn* She = PC ? PC->GetPawn() : nullptr;
	if (!Me || !She || W->GetTimeSeconds() - Me->LastPast < 0.07)
	{
		return;
	}
	const FVector Head = She->GetActorLocation() + FVector(0, 0, She->GetSimpleCollisionHalfHeight() * 0.8f);
	const FVector Next = FMath::ClosestPointOnSegment(Head, From, To);
	// only when it has really gone by, and not when it ends in front of her
	if (FVector::DistSquared(Next, Head) > FMath::Square(260.) || FVector::DistSquared(Next, To) < 1. || FVector::DistSquared(Next, From) < 1.)
	{
		return;
	}
	Me->LastPast = W->GetTimeSeconds();
	Play(W, TEXT("SW_DH_ShotPast"), Next, 0.75f, 1.f, 3000.f);
}

// ---------------------------------------------------------------------------------------------- the ear
void UDHSoundSubsystem::OnWorldBeginPlay(UWorld& World)
{
	Super::OnWorldBeginPlay(World);
	// decay, how much of the treble lives on, first answers, their delay, the wash, its delay
	struct FEcho { float Decay, High, First, After, Wash, Late, Gain; };
	static const FEcho All[] = {
		{0.3f, 0.5f, 0.f, 0.f, 0.f, 0.f, 0.f},                  // open: the recordings bring the desert with them
		{1.1f, 0.45f, 0.40f, 0.045f, 0.30f, 0.06f, 0.20f},      // a street
		{0.55f, 0.70f, 0.75f, 0.006f, 0.85f, 0.008f, 0.42f},    // a corridor, a cabin
		{1.0f, 0.62f, 0.55f, 0.014f, 0.90f, 0.018f, 0.40f},     // a room
		{2.4f, 0.50f, 0.40f, 0.030f, 1.10f, 0.040f, 0.42f}};    // the hold, the engine room, the guild hall
	for (const FEcho& E : All)
	{
		UReverbEffect* R = NewObject<UReverbEffect>(this);
		R->DecayTime = E.Decay;
		R->DecayHFRatio = E.High;
		R->ReflectionsGain = E.First;
		R->ReflectionsDelay = E.After;
		R->LateGain = E.Wash;
		R->LateDelay = E.Late;
		R->Gain = E.Gain;
		R->GainHF = 0.75f;
		R->Density = 1.f;
		R->Diffusion = 0.9f;
		Echoes.Add(R);
	}
	// everything together goes through one hand: a shot pushes the rest of the world down for a moment, and nothing ever breaks
	for (int32 I = 0; I < 2; ++I)
	{
		USubmixEffectDynamicsProcessorPreset* D = NewObject<USubmixEffectDynamicsProcessorPreset>(this);
		FSubmixEffectDynamicsProcessorSettings S;
		S.DynamicsProcessorType = I ? ESubmixEffectDynamicsProcessorType::Limiter : ESubmixEffectDynamicsProcessorType::Compressor;
		S.PeakMode = I ? ESubmixEffectDynamicsPeakMode::Peak : ESubmixEffectDynamicsPeakMode::RootMeanSquared;
		// the louder ear decides: averaged, a gun at one side counts for half and breaks through
		S.LinkMode = I ? ESubmixEffectDynamicsChannelLinkMode::Peak : ESubmixEffectDynamicsChannelLinkMode::Average;
		S.ThresholdDb = I ? -4.f : -15.f;
		S.Ratio = I ? 20.f : 2.6f;
		S.KneeBandwidthDb = I ? 0.f : 8.f;
		S.LookAheadMsec = I ? 0.5f : 0.f;       // no longer: the hand lets go again while the sound is still held back
		S.AttackTimeMsec = I ? 0.02f : 14.f;     // a crack is over in a few samples: at 0.3 the limiter had not seen it yet (Saved/Team/agent5/sound/after.py)
		S.ReleaseTimeMsec = I ? 120.f : 190.f;
		S.InputGainDb = I ? 3.f : 0.f;          // whoever makes it louder must also be the one who holds it: eight guns broke through by just these 3 dB
		S.OutputGainDb = 0.f;
		// not SetSettings: in play it only reaches effects that run already, and the first to be made begins with what stands here
		D->Settings = S;
		Glue.Add(D);
	}
}

void UDHSoundSubsystem::Hold()
{
	// not when play begins: the mix is set up once more just after, and drops whatever was laid on it before. For six builds nothing was held at all
	Audio::FMixerDevice* Mix = FAudioDeviceManager::GetAudioMixerDeviceFromWorldContext(this);
	const Audio::FMixerSubmixPtr Main = Mix ? Mix->GetMainSubmix().Pin() : nullptr;
	if (!Main || Glue.IsEmpty())
	{
		return;
	}
	for (int32 I = 0; I < Main->GetNumChainEffects(); ++I)
	{
		const FSoundEffectSubmixPtr On = Main->GetSubmixEffect(I);
		if (On.IsValid() && On->GetPreset() == Glue[0])
		{
			return;
		}
	}
	for (USoundEffectSubmixPreset* D : Glue)
	{
		UAudioMixerBlueprintLibrary::RemoveMasterSubmixEffect(this, D);
		UAudioMixerBlueprintLibrary::AddMasterSubmixEffect(this, D);
	}
	UE_LOG(LogTemp, Log, TEXT("DHSound: the loudness is held"));
}

void UDHSoundSubsystem::Lay(USoundEffectSubmixPreset* Effect)
{
	if (Effect && !Glue.Contains(Effect))
	{
		Glue.Insert(Effect, 0);
	}
}

void UDHSoundSubsystem::Lift(USoundEffectSubmixPreset* Effect)
{
	if (Glue.Remove(Effect) > 0)
	{
		UAudioMixerBlueprintLibrary::RemoveMasterSubmixEffect(GetWorld(), Effect);
	}
}

void UDHSoundSubsystem::Deinitialize()
{
	for (USoundEffectSubmixPreset* D : Glue)
	{
		UAudioMixerBlueprintLibrary::RemoveMasterSubmixEffect(GetWorld(), D);
	}
	Glue.Reset();
	Burning.Reset();
	Super::Deinitialize();
}

UDHSoundSubsystem::ERoom UDHSoundSubsystem::Listen() const
{
	const UWorld* W = GetWorld();
	FVector Head;
	if (!DHSoundLocal::Ear(W, Head))
	{
		return ERoom::Open;
	}
	const APlayerController* PC = W->GetFirstPlayerController();
	const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHEar), false, PC->GetPawn());
	const auto Way = [&](const FVector& Dir, float Long)
	{
		FHitResult H;
		return W->LineTraceSingleByChannel(H, Head, Head + Dir * Long, ECC_Visibility, Q) ? H.Distance : Long;
	};
	const float Roof = Way(FVector::UpVector, 3000.f);
	float Wide = 0.f;
	int32 Walls = 0;
	for (int32 I = 0; I < 6; ++I)
	{
		const float D = Way(FRotator(0., PC->GetControlRotation().Yaw + 60. * I, 0.).Vector(), 3000.f);
		Wide += D / 6.f;
		Walls += D < 2900.f ? 1 : 0;
	}
	if (Roof >= 2900.f)
	{
		return Walls >= 3 ? ERoom::Street : ERoom::Open;
	}
	if (Walls < 4)
	{
		return ERoom::Street;
	}
	return Wide < 420.f ? ERoom::Small : Wide < 1100.f && Roof < 700.f ? ERoom::Room : ERoom::Hall;
}

void UDHSoundSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Jets(DeltaTime);
	if ((SinceHold += DeltaTime) > 1.5f)
	{
		SinceHold = 0.f;
		Hold();
	}
	SinceRoom += DeltaTime;
	if (SinceRoom < 0.4f || Echoes.IsEmpty())
	{
		return;
	}
	SinceRoom = 0.f;
	const ERoom Now = Listen();
	if (Now == Room)
	{
		return;
	}
	const auto Tag = [](ERoom R) { return FName(TEXT("DHRoom"), int32(R) + 1); };
	UGameplayStatics::DeactivateReverbEffect(this, Tag(Room));
	Room = Now;
	if (Room != ERoom::Open)
	{
		UGameplayStatics::ActivateReverbEffect(this, Echoes[int32(Room)], Tag(Room), 1.f, 0.55f, 0.5f);
	}
}

void UDHSoundSubsystem::Jets(float DeltaTime)
{
	FVector Head;
	USoundBase* S = DHSoundLocal::Ear(GetWorld(), Head) ? FDHSound::Take(TEXT("SW_DH_LoopThrust")) : nullptr;
	if (!S)
	{
		return;
	}
	for (TActorIterator<ADHMech> It(GetWorld()); It; ++It)
	{
		ADHMech* M = *It;
		const bool bAir = M->GetCharacterMovement()->IsFalling();
		const float Want = M->IsWrecked() ? 0.f : M->IsBoosting() ? 0.8f : bAir && M->Order.bHover ? 0.62f : 0.f;
		TObjectPtr<UAudioComponent>* C = Burning.Find(M);
		if (!C)
		{
			if (Want <= 0.f || FVector::DistSquared(M->GetActorLocation(), Head) > FMath::Square(26000.))
			{
				continue;
			}
			UAudioComponent* N = UGameplayStatics::SpawnSoundAttached(S, M->GetRootComponent(), NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, true, 0.001f, 1.f, FMath::FRandRange(0.f, 5.f), FDHSound::Fall(26000.f, false), nullptr, false);
			if (!N)
			{
				continue;
			}
			C = &Burning.Add(M, N);
			++Played.FindOrAdd(TEXT("SW_DH_LoopThrust"));
		}
		UAudioComponent* A = *C;
		if (!A)
		{
			continue;
		}
		const float Now = FMath::FInterpConstantTo(A->VolumeMultiplier, FMath::Max(Want, 0.001f), DeltaTime, Want > A->VolumeMultiplier ? 5.f : 2.2f);
		A->SetVolumeMultiplier(Now);
		A->SetPitchMultiplier(0.82f + 0.3f * Now + 0.12f * float(FMath::Clamp(M->GetVelocity().Z / 2500., -1., 1.)));
		if (Now <= 0.0011f && Want <= 0.f)
		{
			A->Stop();
			A->DestroyComponent();
			Burning.Remove(M);
		}
	}
	for (auto It = Burning.CreateIterator(); It; ++It)
	{
		if (!IsValid(It.Key()))
		{
			It.RemoveCurrent();
		}
	}
}

FString UDHSoundSubsystem::Report() const
{
	static const TCHAR* Names[] = {TEXT("open"), TEXT("street"), TEXT("small"), TEXT("room"), TEXT("hall")};
	TArray<FString> All;
	for (const TPair<FName, int32>& P : Played)
	{
		All.Add(FString::Printf(TEXT("%s %d"), *P.Key.ToString().RightChop(6), P.Value));
	}
	All.Sort();
	return FString::Printf(TEXT("room %s, jets %d | %s"), Names[int32(Room)], Burning.Num(), *FString::Join(All, TEXT(", ")));
}
