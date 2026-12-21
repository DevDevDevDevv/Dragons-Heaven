#include "DHFlashLight.h"

#include "Components/PointLightComponent.h"

static const FLinearColor Hot(1.f, 0.86f, 0.62f), Cold(1.f, 0.32f, 0.07f);

ADHFlashLight::ADHFlashLight()
{
	PrimaryActorTick.bCanEverTick = true;
	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	RootComponent = Light;
	Light->SetCastShadows(false);
	Light->bUseInverseSquaredFalloff = false;
	Light->LightFalloffExponent = 2.2f;
	Light->SetIntensity(0.f);
}

void ADHFlashLight::Begin(float Strength, float Radius, float Seconds)
{
	Peak = Strength * 9.f;
	Life = Seconds;
	Light->SetAttenuationRadius(Radius);
	Light->SetIntensity(Peak);
	Light->SetLightColor(Hot);
	SetLifeSpan(Seconds + 0.1f);
}

void ADHFlashLight::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Age += DeltaTime;
	const float T = FMath::Clamp(Age / Life, 0.f, 1.f);
	Light->SetIntensity(Peak * FMath::Square(1.f - T));
	Light->SetLightColor(FMath::Lerp(Hot, Cold, T));
}
