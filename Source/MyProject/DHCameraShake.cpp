#include "DHCameraShake.h"

void UDHShakePattern::StartShakePatternImpl(const FCameraShakePatternStartParams& Params)
{
	Age = 0.f;
	Seed = FMath::FRandRange(0.f, 900.f);
}

void UDHShakePattern::UpdateShakePatternImpl(const FCameraShakePatternUpdateParams& Params, FCameraShakePatternUpdateResult& R)
{
	Age += Params.DeltaTime;
	const float K = FMath::Square(1.f - FMath::Clamp(Age / Duration, 0.f, 1.f)) * Params.GetTotalScale();
	const float T = Age * Frequency;
	const auto N = [this, T](float Lane) { return FMath::PerlinNoise1D(Seed + Lane * 17.3f + T) * 1.6f; };
	R.Rotation = FRotator(Turn.Pitch * N(0), Turn.Yaw * N(1), Turn.Roll * N(2)) * K;
	R.Location = FVector(Move.X * N(3), Move.Y * N(4), Move.Z * N(5)) * K;
	R.FOV = Punch * FMath::Exp(-Age * 14.f) * Params.GetTotalScale();
}

UDHShakeHeavy::UDHShakeHeavy(const FObjectInitializer& O) : Super(O.SetDefaultSubobjectClass(TEXT("RootShakePattern"), UDHShakePattern::StaticClass()))
{
	bSingleInstance = false;
}

UDHShakeLight::UDHShakeLight(const FObjectInitializer& O) : Super(O.SetDefaultSubobjectClass(TEXT("RootShakePattern"), UDHShakePattern::StaticClass()))
{
	bSingleInstance = true;
	if (UDHShakePattern* P = Cast<UDHShakePattern>(GetRootShakePattern()))
	{
		P->Duration = 0.16f;
		P->Frequency = 18.f;
		P->Turn = FRotator(0.22f, 0.16f, 0.12f);
		P->Move = FVector(2.5f, 1.2f, 1.5f);
		P->Punch = 0.2f;
	}
}

UDHShakeBlow::UDHShakeBlow(const FObjectInitializer& O) : Super(O.SetDefaultSubobjectClass(TEXT("RootShakePattern"), UDHShakePattern::StaticClass()))
{
	bSingleInstance = true;
	if (UDHShakePattern* P = Cast<UDHShakePattern>(GetRootShakePattern()))
	{
		P->Duration = 0.24f;
		P->Frequency = 10.f;
		P->Turn = FRotator(0.55f, 0.35f, 0.5f);
		P->Move = FVector(4.f, 2.f, 2.5f);
		P->Punch = -0.9f;
	}
}

UDHShakeQuake::UDHShakeQuake(const FObjectInitializer& O) : Super(O.SetDefaultSubobjectClass(TEXT("RootShakePattern"), UDHShakePattern::StaticClass()))
{
	bSingleInstance = false;
	if (UDHShakePattern* P = Cast<UDHShakePattern>(GetRootShakePattern()))
	{
		P->Duration = 5.5f;
		P->Frequency = 7.f;
		P->Turn = FRotator(1.6f, 1.0f, 1.8f);
		P->Move = FVector(40.f, 40.f, 70.f);
		P->Punch = 5.f;
	}
}
