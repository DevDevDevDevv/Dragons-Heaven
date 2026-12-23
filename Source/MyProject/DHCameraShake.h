#pragma once

#include "CoreMinimal.h"
#include "Camera/CameraShakeBase.h"
#include "DHCameraShake.generated.h"

/** A jolt followed by a dying rattle: what a gun or a blast does to a camera. */
UCLASS(EditInlineNew)
class MYPROJECT_API UDHShakePattern : public UCameraShakePattern
{
	GENERATED_BODY()

public:
	UDHShakePattern(const FObjectInitializer& O) : Super(O) {}

	UPROPERTY(EditAnywhere, Category = "Shake") float Duration = 0.7f;
	UPROPERTY(EditAnywhere, Category = "Shake") float Frequency = 11.f;
	/** Peak turn in degrees. */
	UPROPERTY(EditAnywhere, Category = "Shake") FRotator Turn = FRotator(1.1f, 0.6f, 0.9f);
	/** Peak move in cm. */
	UPROPERTY(EditAnywhere, Category = "Shake") FVector Move = FVector(10.f, 7.f, 12.f);
	/** Widening of the view at the first moment, in degrees. */
	UPROPERTY(EditAnywhere, Category = "Shake") float Punch = 2.f;

private:
	virtual void GetShakePatternInfoImpl(FCameraShakeInfo& OutInfo) const override { OutInfo.Duration = FCameraShakeDuration(Duration); }
	virtual void StartShakePatternImpl(const FCameraShakePatternStartParams& Params) override;
	virtual void UpdateShakePatternImpl(const FCameraShakePatternUpdateParams& Params, FCameraShakePatternUpdateResult& OutResult) override;
	virtual bool IsFinishedImpl() const override { return Age >= Duration; }

	float Age = 0.f;
	float Seed = 0.f;
};

/** Main gun and heavy blasts. Make a Blueprint of it to tune one. */
UCLASS(Blueprintable)
class MYPROJECT_API UDHShakeHeavy : public UCameraShakeBase
{
	GENERATED_BODY()
public:
	UDHShakeHeavy(const FObjectInitializer& O);
};

/** Automatic fire and small hits. */
UCLASS(Blueprintable)
class MYPROJECT_API UDHShakeLight : public UCameraShakeBase
{
	GENERATED_BODY()
public:
	UDHShakeLight(const FObjectInitializer& O);
};

/** A fist or a boot that lands: one short nod of the camera and the view drawn in by a hair, over before the next blow. */
UCLASS(Blueprintable)
class MYPROJECT_API UDHShakeBlow : public UCameraShakeBase
{
	GENERATED_BODY()
public:
	UDHShakeBlow(const FObjectInitializer& O);
};

/** The ground itself moving: a long roll that takes seconds to die, for the largest blasts. */
UCLASS(Blueprintable)
class MYPROJECT_API UDHShakeQuake : public UCameraShakeBase
{
	GENERATED_BODY()
public:
	UDHShakeQuake(const FObjectInitializer& O);
};
