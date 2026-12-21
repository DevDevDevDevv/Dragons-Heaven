#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DHFlashLight.generated.h"

class UPointLightComponent;

/** The light of a shot or an explosion: full at once, orange as it cools, then gone. */
UCLASS(NotPlaceable)
class MYPROJECT_API ADHFlashLight : public AActor
{
	GENERATED_BODY()

public:
	ADHFlashLight();
	void Begin(float Strength, float Radius, float Seconds);
	virtual void Tick(float DeltaTime) override;

private:
	UPROPERTY() TObjectPtr<UPointLightComponent> Light;
	float Peak = 1.f;
	float Life = 0.2f;
	float Age = 0.f;
};
