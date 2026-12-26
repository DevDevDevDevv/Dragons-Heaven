#include "DHDriveSound.h"

#include "Camera/PlayerCameraManager.h"
#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "Components/AudioComponent.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PrimitiveComponent.h"
#include "DHGaitComponent.h"
#include "DHHoverMovementComponent.h"
#include "DHHoverTank.h"
#include "DHHoverVehicle.h"
#include "DHMech.h"
#include "DHSound.h"
#include "Dom/JsonObject.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"

namespace DHDriveSoundLocal
{
	const TCHAR* const Words[] = {TEXT("speed"), TEXT("march"), TEXT("push"), TEXT("brake"), TEXT("turn"), TEXT("slip"), TEXT("load"), TEXT("climb"), TEXT("thrust"), TEXT("aloft"), TEXT("manned")};
	static_assert(UE_ARRAY_COUNT(Words) == int32(EDHMotion::Num), "every measure needs its word");
	const TCHAR* const Kinds[] = {TEXT("mech"), TEXT("speeder"), TEXT("tank")};

	/** A number made of what was measured: a base and so much of each. */
	struct FSum
	{
		float Base = 0.f, Of[int32(EDHMotion::Num)] = {}, Least = 0.f, Most = 2.f;
		float operator()(const float* Is) const
		{
			float X = Base;
			for (int32 I = 0; I < int32(EDHMotion::Num); ++I)
			{
				X += Of[I] * Is[I];
			}
			return FMath::Clamp(X, Least, Most);
		}
	};
	/** Lets a voice in only between two values of one measure; the other way round it goes out there. */
	struct FGate { int32 Of = 0; float From = 0.f, To = 1.f; };
	struct FVoice
	{
		FString Sound;
		float Reach = 9000.f, Up = 4.f, Down = 2.f, Bend = 5.f;
		bool bAlways = false;
		FSum Loud, Pitch;
		TArray<FGate> Gates;
	};
	struct FBook
	{
		int32 Read = 0;
		TArray<FVoice> Voices[UE_ARRAY_COUNT(Kinds)];
		TMap<FName, float> Numbers;
	};

	int32 GBook = 1;
	FAutoConsoleCommand Again(TEXT("dh.DriveSoundReload"), TEXT("Reads drive_sound.json again"), FConsoleCommandDelegate::CreateLambda([] { ++GBook; }));

	int32 Word(const FString& W)
	{
		for (int32 I = 0; I < int32(EDHMotion::Num); ++I)
		{
			if (W == Words[I])
			{
				return I;
			}
		}
		UE_LOG(LogTemp, Error, TEXT("drive_sound.json: there is no measure called %s"), *W);
		return INDEX_NONE;
	}

	FSum Sum(const FJsonObject& O, const TCHAR* Name, float Base, float Least, float Most)
	{
		FSum S;
		S.Base = Base;
		S.Least = Least;
		S.Most = Most;
		const TSharedPtr<FJsonObject>* Q = nullptr;
		if (O.TryGetObjectField(Name, Q))
		{
			for (const auto& P : (*Q)->Values)
			{
				const FString K(*FString(P.Key));
				const float X = float(P.Value->AsNumber());
				if (K == TEXT("base")) { S.Base = X; }
				else if (K == TEXT("least")) { S.Least = X; }
				else if (K == TEXT("most")) { S.Most = X; }
				else if (const int32 I = Word(K); I != INDEX_NONE) { S.Of[I] = X; }
			}
		}
		return S;
	}

	const FBook& Book()
	{
		static FBook B;
		if (B.Read == GBook)
		{
			return B;
		}
		B.Read = GBook;
		FString Text;
		TSharedPtr<FJsonObject> O;
		if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("DragonsHeaven/Data/drive_sound.json"))) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), O) || !O)
		{
			UE_LOG(LogTemp, Error, TEXT("drive_sound.json cannot be read; what was there before stays"));
			return B;
		}
		const TSharedPtr<FJsonObject>* Q = nullptr;
		B.Numbers.Reset();
		if (O->TryGetObjectField(TEXT("once"), Q))
		{
			for (const auto& P : (*Q)->Values)
			{
				if (P.Value->Type == EJson::Number)
				{
					B.Numbers.Add(FName(*FString(P.Key)), float(P.Value->AsNumber()));
				}
			}
		}
		for (int32 I = 0; I < UE_ARRAY_COUNT(Kinds); ++I)
		{
			B.Voices[I].Reset();
			const TArray<TSharedPtr<FJsonValue>>* List = nullptr;
			if (!O->TryGetArrayField(Kinds[I], List))
			{
				continue;
			}
			for (const TSharedPtr<FJsonValue>& J : *List)
			{
				const FJsonObject& R = *J->AsObject();
				const auto Num = [&R](const TCHAR* Name, float V) { double D = V; R.TryGetNumberField(Name, D); return float(D); };
				FVoice& V = B.Voices[I].AddDefaulted_GetRef();
				V.Sound = TEXT("SW_DH_") + R.GetStringField(TEXT("sound"));
				V.Reach = Num(TEXT("reach"), V.Reach);
				V.Up = Num(TEXT("up"), V.Up);
				V.Down = Num(TEXT("down"), V.Down);
				V.Bend = Num(TEXT("bend"), V.Bend);
				V.bAlways = Num(TEXT("unpowered"), 0.f) > 0.f;
				V.Loud = Sum(R, TEXT("loud"), 0.f, 0.f, 2.f);
				V.Pitch = Sum(R, TEXT("pitch"), 1.f, 0.35f, 2.2f);
				const TSharedPtr<FJsonObject>* G = nullptr;
				if (R.TryGetObjectField(TEXT("gate"), G))
				{
					for (const auto& P : (*G)->Values)
					{
						const TArray<TSharedPtr<FJsonValue>>& Two = P.Value->AsArray();
						const int32 W = Word(FString(*FString(P.Key)));
						if (W != INDEX_NONE && Two.Num() == 2)
						{
							V.Gates.Add({W, float(Two[0]->AsNumber()), float(Two[1]->AsNumber())});
						}
					}
				}
			}
		}
		return B;
	}

	float Num(const TCHAR* Name, float V)
	{
		const float* F = Book().Numbers.Find(FName(Name));
		return F ? *F : V;
	}

	float Through(float X, float From, float To)
	{
		return From <= To ? FMath::SmoothStep(From, To, X) : 1.f - FMath::SmoothStep(To, From, X);
	}

	float Rate(float Now, float Want, float DeltaTime, float Up, float Down)
	{
		return FMath::FInterpTo(Now, Want, DeltaTime, Want > Now ? Up : Down);
	}
}

using namespace DHDriveSoundLocal;

// ---------------------------------------------------------------------------------------------- who is heard
FDHDriveSong* UDHDriveSoundSubsystem::Find(const APawn* Who)
{
	return Songs.FindByPredicate([Who](const FDHDriveSong& S) { return S.Who == Who; });
}

void UDHDriveSoundSubsystem::Choose(const FVector& Head)
{
	struct FNear { APawn* Who; float Away; };
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Mine = PC ? PC->GetPawn() : nullptr;
	TArray<FNear, TInlineAllocator<24>> Mechs, Cars;
	for (TActorIterator<ADHMech> It(GetWorld()); It; ++It)
	{
		const float D = *It == Mine ? 0.f : float(FVector::Dist(It->GetActorLocation(), Head));
		if (!It->IsWrecked() && D < Num(TEXT("mech_far"), 26000.f))
		{
			Mechs.Add({*It, D});
		}
	}
	for (TActorIterator<ADHHoverVehicle> It(GetWorld()); It; ++It)
	{
		const float D = *It == Mine ? 0.f : float(FVector::Dist(It->GetActorLocation(), Head));
		if (!It->IsWrecked() && D < Num(TEXT("car_far"), 17000.f))
		{
			Cars.Add({*It, D});
		}
	}
	for (FDHDriveSong& S : Songs)
	{
		S.bWanted = false;
	}
	for (auto* All : {&Mechs, &Cars})
	{
		All->Sort([](const FNear& A, const FNear& B) { return A.Away < B.Away; });
		for (int32 I = 0; I < FMath::Min(All->Num(), int32(Num(TEXT("most"), 6.f))); ++I)
		{
			FDHDriveSong* S = Find((*All)[I].Who);
			if (!S)
			{
				S = &Songs.AddDefaulted_GetRef();
				Begin(*S, (*All)[I].Who);
			}
			S->bWanted = true;
			S->bMine = (*All)[I].Who == Mine;
		}
	}
}

void UDHDriveSoundSubsystem::Begin(FDHDriveSong& S, APawn* Who)
{
	S.Who = Who;
	S.LastAt = Who->GetActorLocation();
	S.LastYaw = float(Who->GetActorRotation().Yaw);
	S.V = Who->GetVelocity();
	if (ADHMech* M = Cast<ADHMech>(Who))
	{
		S.Heft = M->Heft;
		S.Tone = 1.f / FMath::Pow(FMath::Max(M->Heft, 0.3f), 0.35f);
		S.bAloft = M->GetCharacterMovement()->IsFalling();
		if (M->Gait)
		{
			const TWeakObjectPtr<ADHMech> Weak = M;
			S.Feet = M->Gait->OnFootfall.AddWeakLambda(this, [this, Weak](const FVector& At, float Weight, int32) { Step(Weak, At, Weight); });
		}
	}
	else if (const ADHHoverVehicle* H = Cast<ADHHoverVehicle>(Who))
	{
		S.Kind = H->IsA<ADHHoverTank>() ? 2 : 1;
		S.Tone = H->EnginePitch;
	}
}

void UDHDriveSoundSubsystem::End(FDHDriveSong& S)
{
	for (UAudioComponent* A : S.Voices)
	{
		if (A)
		{
			A->Stop();
			A->DestroyComponent();
		}
	}
	S.Voices.Reset();
	if (ADHMech* M = Cast<ADHMech>(S.Who.Get()); M && M->Gait)
	{
		M->Gait->OnFootfall.Remove(S.Feet);
	}
}

void UDHDriveSoundSubsystem::Deinitialize()
{
	for (FDHDriveSong& S : Songs)
	{
		End(S);
	}
	Songs.Reset();
	Winds.Reset();
	Super::Deinitialize();
}

// ---------------------------------------------------------------------------------------------- how it moves
void UDHDriveSoundSubsystem::Measure(FDHDriveSong& S, float DeltaTime)
{
	APawn* P = S.Who.Get();
	ADHMech* M = Cast<ADHMech>(P);
	ADHHoverVehicle* H = Cast<ADHHoverVehicle>(P);
	const FVector At = P->GetActorLocation();
	// one that is brought in is carried, not driven: its body knows nothing of its speed
	const FVector V = H && H->IsArriving() ? (At - S.LastAt) / DeltaTime : P->GetVelocity();
	const FVector A = S.bNew ? FVector::ZeroVector : (V - S.V) / DeltaTime;
	const float Yaw = float(P->GetActorRotation().Yaw);
	const float YawRate = S.bNew ? 0.f : FMath::Abs(FMath::FindDeltaAngleDegrees(S.LastYaw, Yaw)) / DeltaTime;
	S.LastAt = At;
	S.LastYaw = Yaw;
	S.V = V;
	S.bNew = false;

	const float Fast = float(V.Size2D());
	const float Top = M ? M->BoostSpeed : H ? H->Hover->MaxSpeed : 3000.f;
	const float Slow = M ? M->MarchSpeed : Top * 0.3f;
	// along the way it goes, and across it; from a stand every push counts as forward
	const FVector Way = Fast > 60.f ? V.GetSafeNormal2D() : A.GetSafeNormal2D();
	const float Along = float(A | Way), Across = float((A - Way * Along).Size2D());
	const float Gather = Num(M ? TEXT("mech_push") : TEXT("car_push"), M ? 2600.f : 1600.f), Lose = Num(M ? TEXT("mech_brake") : TEXT("car_brake"), M ? 1900.f : 1700.f);

	const bool bAloft = M ? M->GetCharacterMovement()->IsFalling() : H && H->Hover->GetGroundContact() < 0.1f;
	const auto Set = [&S](EDHMotion What, float Want, float Dt, float Up, float Down) { float& X = S.Is[int32(What)]; X = Rate(X, Want, Dt, Up, Down); };
	Set(EDHMotion::Speed, Fast / Top, DeltaTime, 14.f, 14.f);
	Set(EDHMotion::March, FMath::Min(Fast / Slow, 1.f), DeltaTime, 12.f, 12.f);
	Set(EDHMotion::Push, FMath::Clamp(Along / Gather, 0.f, 1.6f), DeltaTime, 16.f, 5.f);
	Set(EDHMotion::Brake, FMath::Clamp(FMath::Max(-Along / Lose, 0.45f * Across / Lose), 0.f, 1.6f) * FMath::Clamp(Fast / (Slow * 0.4f), 0.f, 1.f), DeltaTime, 12.f, 7.f);
	Set(EDHMotion::Turn, FMath::Min(YawRate / Num(M ? TEXT("mech_turn") : TEXT("car_turn"), M ? 110.f : 60.f), 1.5f), DeltaTime, 9.f, 6.f);
	Set(EDHMotion::Slip, FMath::Min(float(FMath::Abs(V | P->GetActorRightVector())) / (Top * 0.4f), 1.5f), DeltaTime, 8.f, 6.f);
	Set(EDHMotion::Climb, FMath::Clamp(float(V.Z) / 1800.f, -1.2f, 1.2f), DeltaTime, 8.f, 8.f);
	Set(EDHMotion::Aloft, bAloft ? 1.f : 0.f, DeltaTime, 8.f, 14.f);

	bool bManned = P->GetController() != nullptr;
	float Power = 0.f;
	if (M)
	{
		bManned |= M->bAIEnabled;
		Power = M->IsWrecked() ? 0.f : bManned || M->bArriving ? 1.f : 0.f;
		// what the burners do is not whether they burn but how much they give: the speed they have made, and how hard they still push
		const bool bLit = Power > 0.f && (M->IsBoosting() || (bAloft && M->Order.bHover) || (M->bArriving && bAloft));
		const float Gives = Num(TEXT("thrust_base"), 0.34f) + Num(TEXT("thrust_speed"), 0.42f) * S.Is[int32(EDHMotion::Speed)] + Num(TEXT("thrust_push"), 0.42f) * S.Is[int32(EDHMotion::Push)]
			+ (bAloft ? Num(TEXT("thrust_hover"), 0.24f) + 0.2f * FMath::Max(S.Is[int32(EDHMotion::Climb)], 0.f) : 0.f);
		Set(EDHMotion::Thrust, bLit ? Gives : 0.f, DeltaTime, 11.f, 4.5f);
		Set(EDHMotion::Load, FMath::Clamp(S.Is[int32(EDHMotion::Push)] + 0.35f * S.Is[int32(EDHMotion::Brake)] + 0.3f * S.Is[int32(EDHMotion::Turn)], 0.f, 1.5f), DeltaTime, 9.f, 3.5f);
		if (bLit != S.bLit)
		{
			S.bLit = bLit;
			S.bPending = bLit;
			S.LitSpeed = Fast;
			if (!bLit && S.LitFor > 0.35f)
			{
				FDHSound::Play(P, TEXT("SW_DH_ThrustEnd"), At, Num(TEXT("thrust_end"), 0.7f), S.Tone, 15000.f);
			}
			S.LitFor = 0.f;
		}
		S.LitFor += bLit ? DeltaTime : 0.f;
	}
	else if (H)
	{
		bManned |= H->bAIEnabled || H->IsArriving();
		Power = H->IsWrecked() ? 0.f : H->IsArriving() ? 1.f : H->Hover->GetPower();
		float Load = 0.f;
		for (const FDHLiftState& L : H->Hover->Lift)
		{
			Load += L.Load / H->Hover->Lift.Num();
		}
		Set(EDHMotion::Load, FMath::Clamp(Load, 0.f, 3.f), DeltaTime, 20.f, 9.f);
		Set(EDHMotion::Thrust, FMath::Max(H->Hover->GetThrust(), 0.f), DeltaTime, 9.f, 4.f);
	}
	Set(EDHMotion::Manned, bManned ? 1.f : 0.f, DeltaTime, 3.f, 1.5f);
	S.Power = Rate(S.Power, Power, DeltaTime, 2.2f, 1.4f);
	S.Fastest = FMath::Max(Fast, S.Fastest - 2600.f * DeltaTime);
	S.Fell = bAloft ? FMath::Max(-float(V.Z), 0.f) : S.Fell;
	S.bDown = S.bAloft && !bAloft;
	S.bAloft = bAloft;
}

void UDHDriveSoundSubsystem::MechOnce(FDHDriveSong& S, ADHMech& M, float DeltaTime)
{
	const double Now = GetWorld()->GetTimeSeconds();
	const FVector At = M.GetActorLocation(), Feet = At - FVector(0, 0, M.GetSimpleCollisionHalfHeight());
	const float Fast = float(S.V.Size2D());
	// lit, and the machine really goes: against a wall the burners only roar
	if (S.bPending && (Fast > S.LitSpeed + 120.f || FMath::Abs(S.V.Z) > 200. || S.LitFor > 0.25f))
	{
		S.bPending = false;
		FDHSound::Play(&M, TEXT("SW_DH_ThrustStart"), At, Num(TEXT("thrust_start"), 0.95f) * (Fast > S.LitSpeed + 120.f ? 1.f : 0.7f), S.Tone, 20000.f);
	}
	if (S.bDown)
	{
		const float Hard = S.Fell / 1900.f * FMath::Pow(S.Heft, 0.6f);
		if (Hard > Num(TEXT("land_least"), 0.16f))
		{
			S.Landed = Now;
			const TCHAR* Name = Hard < Num(TEXT("land_full"), 0.6f) ? TEXT("SW_DH_LandSoft") : Hard < Num(TEXT("land_crash"), 1.45f) ? TEXT("SW_DH_LandFull") : TEXT("SW_DH_LandCrash");
			FDHSound::Play(&M, Name, Feet, Num(TEXT("land"), 1.f) * FMath::Clamp(0.55f + 0.4f * Hard, 0.5f, 1.25f), S.Tone, 26000.f);
		}
		S.Fell = 0.f;
	}
	const float Brake = S.Is[int32(EDHMotion::Brake)];
	S.Braking = Brake > Num(TEXT("mech_brake_from"), 0.55f) && !S.bAloft ? S.Braking + DeltaTime : 0.f;
	if (S.Braking > 0.05f && Fast > M.MarchSpeed * 1.25f && Now - S.Braked > 1.3 && Now - S.Landed > 0.5)
	{
		S.Braked = Now;
		FDHSound::Play(&M, TEXT("SW_DH_MechBrake"), Feet, Num(TEXT("mech_brake_loud"), 0.9f) * FMath::Clamp(Fast / M.BoostSpeed + 0.35f, 0.5f, 1.15f), S.Tone, 18000.f);
	}
	if (!S.bAloft && Fast < 70.f && S.Fastest > M.MarchSpeed * 0.45f)
	{
		if (Now - S.Halted > 0.8 && Now - S.Landed > 0.6 && S.Power > 0.5f)
		{
			S.Halted = Now;
			FDHSound::Play(&M, TEXT("SW_DH_MechHalt"), Feet, Num(TEXT("mech_halt"), 0.7f) * FMath::Clamp(S.Fastest / M.MarchSpeed, 0.5f, 1.2f), S.Tone, 9000.f);
		}
		S.Fastest = 0.f;
	}
}

void UDHDriveSoundSubsystem::Step(TWeakObjectPtr<ADHMech> Who, const FVector& At, float Weight)
{
	ADHMech* M = Who.Get();
	const FDHDriveSong* S = M ? Find(M) : nullptr;
	// a landing has its own sound, with both feet in it
	if (!S || !S->bWanted || GetWorld()->GetTimeSeconds() - S->Landed < 0.3 || (S->bAloft && S->Fell > 300.f))
	{
		return;
	}
	const float Big = Weight * FMath::Pow(S->Heft, 0.6f) * (0.72f + 0.4f * S->Is[int32(EDHMotion::March)]);
	FDHSound::Play(M, Big > Num(TEXT("step_heavy"), 1.02f) ? TEXT("SW_DH_MechFootHeavy") : TEXT("SW_DH_MechFoot"), At,
		Num(TEXT("step"), 0.8f) * FMath::Clamp(0.35f + 0.6f * Big, 0.35f, 1.3f), S->Tone * FMath::Lerp(1.05f, 0.95f, FMath::Clamp(Weight - 0.5f, 0.f, 1.f)), 16000.f);
}

void UDHDriveSoundSubsystem::HoverOnce(FDHDriveSong& S, ADHHoverVehicle& H, float DeltaTime)
{
	const double Now = GetWorld()->GetTimeSeconds();
	const FVector At = H.GetActorLocation();
	const float Speed = S.Is[int32(EDHMotion::Speed)], Brake = S.Is[int32(EDHMotion::Brake)], Load = S.Is[int32(EDHMotion::Load)], Push = S.Is[int32(EDHMotion::Push)];
	const bool bRush = H.Hover->bBoost && Push > Num(TEXT("burst_push"), 0.3f) && Speed > 0.06f;
	if (bRush && !S.bRush && Now - S.Burst > 0.9)
	{
		S.Burst = Now;
		FDHSound::Play(&H, S.Kind == 2 ? TEXT("SW_DH_BoostStart") : TEXT("SW_DH_SkimBurst"), At, Num(TEXT("burst"), 0.95f), S.Tone, 16000.f);
	}
	S.bRush = bRush || (S.bRush && H.Hover->bBoost);
	if (Brake > Num(TEXT("car_brake_from"), 0.55f) && Speed > 0.3f && Now - S.Braked > 1.1)
	{
		S.Braked = Now;
		FDHSound::Play(&H, TEXT("SW_DH_SkimBrake"), At, Num(TEXT("car_brake_loud"), 0.8f) * FMath::Clamp(0.4f + 0.6f * Speed, 0.4f, 1.1f), S.Tone, 9000.f);
	}
	const float Hard = Load - Num(TEXT("dip_from"), 1.7f);
	if (Hard > 0.f && Now - S.Dipped > 0.45 && S.Power > 0.6f && Speed > 0.12f)
	{
		S.Dipped = Now;
		FDHSound::Play(&H, TEXT("SW_DH_SkimDip"), At, Num(TEXT("dip"), 0.85f) * FMath::Clamp(0.45f + 0.6f * Hard, 0.4f, 1.2f), 1.f, 8000.f);
	}
}

// ---------------------------------------------------------------------------------------------- the loops
void UDHDriveSoundSubsystem::Sing(FDHDriveSong& S, const FVector& Head, const FVector& EarV, float DeltaTime)
{
	APawn* P = S.Who.Get();
	const TArray<FVoice>& All = Book().Voices[S.Kind];
	S.Voices.SetNum(All.Num());
	S.Loud.SetNumZeroed(All.Num());
	S.Pitch.SetNumZeroed(All.Num());
	S.Still.SetNumZeroed(All.Num());
	S.Here = FMath::FInterpConstantTo(S.Here, S.bWanted && P ? 1.f : 0.f, DeltaTime, 2.f);
	if (!P)
	{
		return;
	}
	// it comes higher and goes lower. The ear travels with the player's machine, so that one is always heard as it is
	const FVector To = Head - P->GetActorLocation();
	const float Nearing = S.bMine || To.SizeSquared() < 1. ? 0.f : float((S.V - EarV) | To.GetUnsafeNormal());
	const float Doppler = FMath::Clamp(34000.f / (34000.f - FMath::Clamp(Nearing * Num(TEXT("doppler"), 1.4f), -12000.f, 9000.f)), 0.75f, 1.35f);
	for (int32 I = 0; I < All.Num(); ++I)
	{
		const FVoice& V = All[I];
		float Want = V.Loud(S.Is) * S.Here * (V.bAlways ? 1.f : S.Power);
		for (const FGate& G : V.Gates)
		{
			Want *= Through(S.Is[G.Of], G.From, G.To);
		}
		S.Loud[I] = Rate(S.Loud[I], Want, DeltaTime, V.Up, V.Down);
		const float High = V.Pitch(S.Is) * S.Tone * (V.bAlways ? 1.f : 0.45f + 0.55f * S.Power);
		S.Pitch[I] = S.Pitch[I] <= 0.f ? High : FMath::FInterpTo(S.Pitch[I], High, DeltaTime, V.Bend);
		UAudioComponent* A = S.Voices[I];
		if (!A)
		{
			USoundBase* W = S.Loud[I] > 0.006f ? FDHSound::Take(*V.Sound) : nullptr;
			if (!W)
			{
				continue;
			}
			A = UGameplayStatics::SpawnSoundAttached(W, P->GetRootComponent(), NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, true, 0.001f, 1.f, FMath::FRandRange(0.f, 4.f), FDHSound::Fall(V.Reach, false), nullptr, false);
			if (!A)
			{
				continue;
			}
			S.Voices[I] = A;
			if (UDHSoundSubsystem* Ears = GetWorld()->GetSubsystem<UDHSoundSubsystem>())
			{
				++Ears->Played.FindOrAdd(*V.Sound);
			}
		}
		A->SetVolumeMultiplier(FMath::Max(S.Loud[I], 0.0005f));
		A->SetPitchMultiplier(FMath::Clamp(S.Pitch[I] * Doppler, 0.3f, 2.4f));
		S.Still[I] = S.Loud[I] < 0.004f ? S.Still[I] + DeltaTime : 0.f;
		if (S.Still[I] > 2.5f)
		{
			A->Stop();
			A->DestroyComponent();
			S.Voices[I] = nullptr;
			S.Still[I] = 0.f;
		}
	}
}

/** The wind belongs to whoever drives, in the open or behind the visor: nothing of it at a walk, all of it at full speed. */
void UDHDriveSoundSubsystem::Air(float DeltaTime)
{
	static const TCHAR* const Names[] = {TEXT("SW_DH_LoopRush"), TEXT("SW_DH_LoopRushHigh")};
	const FDHDriveSong* S = Songs.FindByPredicate([](const FDHDriveSong& X) { return X.bMine && X.bWanted && X.Who.IsValid(); });
	const float Fast = S ? float(S->V.Size()) / Num(TEXT("wind_full"), 5200.f) : 0.f;
	const float Open = S ? Num(S->Kind == 0 ? TEXT("wind_mech") : S->Kind == 1 ? TEXT("wind_car") : TEXT("wind_tank"), 0.6f) : 0.f;
	Winds.SetNum(UE_ARRAY_COUNT(Names));
	for (int32 I = 0; I < Winds.Num(); ++I)
	{
		const float Want = Open * (I ? Num(TEXT("wind_high"), 0.75f) * Through(Fast, 0.55f, 1.15f) : FMath::Square(FMath::Min(Fast, 1.25f)));
		UAudioComponent* A = Winds[I];
		if (!A)
		{
			USoundBase* W = Want > 0.004f ? FDHSound::Take(Names[I]) : nullptr;
			A = W ? UGameplayStatics::SpawnSound2D(this, W, 0.001f, 1.f, FMath::FRandRange(0.f, 5.f), nullptr, false, false) : nullptr;
			if (!A)
			{
				continue;
			}
			Winds[I] = A;
			if (UDHSoundSubsystem* Ears = GetWorld()->GetSubsystem<UDHSoundSubsystem>())
			{
				++Ears->Played.FindOrAdd(Names[I]);
			}
		}
		A->SetVolumeMultiplier(FMath::Max(Rate(A->VolumeMultiplier, Want, DeltaTime, 5.f, 6.f), 0.0005f));
		A->SetPitchMultiplier(FMath::Clamp(0.78f + 0.38f * Fast, 0.6f, 1.5f));
		if (!S && A->VolumeMultiplier < 0.002f)
		{
			A->Stop();
			A->DestroyComponent();
			Winds[I] = nullptr;
		}
	}
}

// ---------------------------------------------------------------------------------------------- what goes by
/** Another machine is about to pass the ear. The recording is loudest 0.55 seconds after it begins, so it has to begin before. */
void UDHDriveSoundSubsystem::GoesBy(FDHDriveSong& S, const FVector& Head, const FVector& EarV)
{
	const double Now = GetWorld()->GetTimeSeconds();
	if (S.bMine || !S.bWanted || Now - S.Past < 2.5)
	{
		return;
	}
	const FVector R = S.Who->GetActorLocation() - Head, V = S.V - EarV;
	const float Fast = float(V.Size());
	if (Fast < Num(TEXT("past_speed"), 1700.f))
	{
		return;
	}
	const float In = float(-(R | V) / (Fast * Fast));
	const float Near = float((R + V * In).Size()), Far = Num(TEXT("past_far"), S.Kind == 0 ? 3600.f : 2600.f);
	if (In < 0.2f || In > 0.56f || Near > Far)
	{
		return;
	}
	S.Past = Now;
	FDHSound::Play(S.Who.Get(), TEXT("SW_DH_MachinePast"), Head + (R + V * In), Num(TEXT("past"), 0.9f) * FMath::Clamp(Fast / 4500.f, 0.45f, 1.15f) * (1.f - 0.5f * Near / Far), S.Kind == 0 ? 0.82f * S.Tone : S.Kind == 2 ? 0.85f : 1.05f, 9000.f);
}

/** What stands beside the way of the player's machine: felt for with a ball on both sides, a little ahead, because this recording too needs its run-up. */
void UDHDriveSoundSubsystem::Sides(const FDHDriveSong& S, float DeltaTime)
{
	UWorld* W = GetWorld();
	const APawn* P = S.Who.Get();
	const float Fast = float(S.V.Size2D()), Least = Num(TEXT("rush_speed"), 1500.f);
	if (Fast < Least)
	{
		bFelt = false;
		Beside[0] = Beside[1] = 0;
		return;
	}
	constexpr float Ahead = 0.17f, Ball = 60.f;
	const float Wide = Num(TEXT("rush_far"), 950.f);
	const float Body = S.Kind == 0 ? P->GetSimpleCollisionRadius() : 130.f;
	const FVector Way = S.V.GetSafeNormal2D(), Right(-Way.Y, Way.X, 0.);
	const FVector At = P->GetActorLocation() + S.V * Ahead - FVector(0, 0, S.Kind == 0 ? P->GetSimpleCollisionHalfHeight() * 0.45f : -40.f);
	// at sixty metres a second one picture is a metre and more: without a step missed even a post is found
	const FVector From = bFelt && FVector::DistSquared(Felt, At) < FMath::Square(900.) ? Felt : At;
	const int32 Steps = FMath::Clamp(FMath::CeilToInt(FVector::Dist(From, At) / (Ball * 2.f)), 1, 4);
	Felt = At;
	bFelt = true;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHRushPast), false, P);
	const double Now = W->GetTimeSeconds();
	for (int32 Side = 0; Side < 2; ++Side)
	{
		uint32 Found = 0;
		FHitResult Best;
		for (int32 I = 1; I <= Steps; ++I)
		{
			const FVector A = FMath::Lerp(From, At, double(I) / Steps);
			FHitResult Hit;
			if (!W->SweepSingleByChannel(Hit, A, A + Right * (Side ? 1. : -1.) * (Body + Wide), FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(Ball), Q)
				|| Hit.bStartPenetrating || Hit.ImpactNormal.Z > 0.55 || Cast<APawn>(Hit.GetActor()))
			{
				continue;        // nothing, or the flank of a dune, or another machine: that one has its own sound
			}
			if (!Found || Hit.Distance < Best.Distance)
			{
				Best = Hit;
				Found = HashCombine(GetTypeHash(Hit.GetComponent()), GetTypeHash(Hit.Item));
			}
		}
		const uint32 Before = Beside[Side];
		Beside[Side] = Found;
		if (!Found || Found == Before || Now - LastSide[Side] < (Before ? 0.34 : 0.14))
		{
			continue;
		}
		LastSide[Side] = Now;
		const float Close = FMath::Clamp(1.f - (Best.Distance - Body) / Wide, 0.f, 1.f);
		const float Quick = FMath::Clamp((Fast - Least) / (Num(TEXT("wind_full"), 5200.f) - Least), 0.f, 1.2f);
		// a wall that goes on and on is one long rush, not a drum
		FDHSound::Play(P, TEXT("SW_DH_RushPast"), Best.ImpactPoint, Num(TEXT("rush"), 0.85f) * (0.35f + 0.65f * Close) * (0.4f + 0.6f * Quick) * (Before ? 0.6f : 1.f), 0.85f + 0.3f * Quick, 5000.f);
		Coming.Add({Best.ImpactPoint, Close, Side ? 1.f : -1.f, Now + Ahead});
		++Passed;
	}
}

// ---------------------------------------------------------------------------------------------- every picture
void UDHDriveSoundSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!PC || !PC->PlayerCameraManager || DeltaTime < 1.e-4f)
	{
		return;
	}
	const FVector Head = PC->PlayerCameraManager->GetCameraLocation();
	const FVector EarV = PC->GetPawn() ? PC->GetPawn()->GetVelocity() : FVector::ZeroVector;
	if ((SinceChoice += DeltaTime) > 0.25f)
	{
		SinceChoice = 0.f;
		Choose(Head);
	}
	const float Dt = FMath::Min(DeltaTime, 0.1f);
	for (int32 I = Songs.Num() - 1; I >= 0; --I)
	{
		FDHDriveSong& S = Songs[I];
		APawn* P = S.Who.Get();
		if (!P || (!S.bWanted && S.Here <= 0.f))
		{
			End(S);
			Songs.RemoveAtSwap(I);
			continue;
		}
		Measure(S, DeltaTime);
		if (S.bWanted)
		{
			if (ADHMech* M = Cast<ADHMech>(P))
			{
				MechOnce(S, *M, Dt);
			}
			else if (ADHHoverVehicle* H = Cast<ADHHoverVehicle>(P))
			{
				HoverOnce(S, *H, Dt);
			}
			GoesBy(S, Head, EarV);
			if (S.bMine)
			{
				Sides(S, Dt);
			}
		}
		Sing(S, Head, EarV, Dt);
	}
	Air(Dt);
	const double Now = GetWorld()->GetTimeSeconds();
	for (int32 I = Coming.Num() - 1; I >= 0; --I)
	{
		if (Now >= Coming[I].When)
		{
			const FComing C = Coming[I];
			Coming.RemoveAtSwap(I);
			OnPassed.Broadcast(C.At, C.Closeness, C.Side);
		}
	}
}

FString UDHDriveSoundSubsystem::Report() const
{
	const FDHDriveSong* S = Songs.FindByPredicate([](const FDHDriveSong& X) { return X.bMine; });
	S = S ? S : Songs.Num() ? &Songs[0] : nullptr;
	FString T = FString::Printf(TEXT("machines %d, passed %d"), Songs.Num(), Passed);
	if (S)
	{
		T += FString::Printf(TEXT(" | %s power %.2f"), Kinds[S->Kind], S->Power);
		for (int32 I = 0; I < int32(EDHMotion::Num); ++I)
		{
			T += FString::Printf(TEXT(" %s %.2f"), Words[I], S->Is[I]);
		}
		T += TEXT(" |");
		const TArray<FVoice>& All = Book().Voices[S->Kind];
		for (int32 I = 0; I < FMath::Min(All.Num(), S->Loud.Num()); ++I)
		{
			T += FString::Printf(TEXT(" %s %.2f@%.2f"), *All[I].Sound.RightChop(6), S->Loud[I], S->Pitch[I]);
		}
	}
	for (const UAudioComponent* A : Winds)
	{
		T += FString::Printf(TEXT(" wind %.2f"), A ? A->VolumeMultiplier : 0.f);
	}
	return T;
}
