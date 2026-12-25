// What a fight does to whoever is in it, apart from harm: being shot at close by (UDHSuppression) and the warning before a precise shot (FDHImpact).
// Blows, grips and falls are heard, felt and seen through here as well, and nowhere else (SYSTEM_ARCHITECTURE.md, section 16).
#pragma once

#include "CoreMinimal.h"
#include "Camera/CameraShakeBase.h"
#include "DHCombatTypes.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHImpact.generated.h"

class AHUD;
class UAudioComponent;
class UCanvas;
class UDHWeaponData;

/** What a shot has met; its dust, its mark and its sound go by this. */
enum class EDHStruck : uint8 { Sand, Stone, Steel, Wood, Cloth };

struct MYPROJECT_API FDHImpact
{
	/** Shooter begins to aim precisely and will fire in so many seconds. Call it once when he begins; calling again only corrects the time.
	 *  When Target is the player a thin note rises from where he stands, his sight glints, and both break off Hush seconds before the shot. */
	static void Aimed(const AActor* Shooter, const AActor* Target, float SecondsLeft);
	/** He has fired, or been hit, or thought better of it. */
	static void AimOff(const AActor* Shooter);
	/** A blow has landed (or met a guard): two sounds, what struck and what it met, dust or sparks, a push of the camera along the blow. Stop and
	 *  Shake are the move's own numbers. Gives back how many seconds both should hang still: nothing for light blows, and never so often that a
	 *  fight with many becomes a row of pictures. */
	static float Blow(const FDHHit& Hit, AActor* By, AActor* On, float Stop, float Shake);
	/** Everything of a fight that is no blow: Grip, Cloth, Shove, Disarm, Air, AirHeavy, Wall, Floor. Weight 0 to 1. */
	static void Move(FName Cue, const AActor* Who, const FVector& At, float Weight = 0.7f);
	/** The trail of a shot, drawn like a stroke of the brush: thin behind, full in front, in the gun's own colour, and never wide in the picture
	 *  however close it goes by. */
	static void Streak(const UObject* Context, const FVector& From, const FVector& To, float Long, const FLinearColor& Colour, float Width, float Seconds);
	/** What a shot has met. Read from what was hit: sand, the ship, machines and cars by their kind, everything else by the name of its mesh. */
	static EDHStruck SurfaceOf(const FHitResult& Hit);
	/** One picture of a shot in flight, drawn by the kind of its weapon (EDHShotLook): a pistol's ball, a heavy one, scrap, a long one, a flare. */
	static void Shot(const UObject* Context, const FVector& From, const FVector& To, const UDHWeaponData& Gun, float Seconds);
	/** It has struck something that is nobody: dust, splinters or sparks after what it met, and a mark that stays a while. The sound is FDHSound::Landed. */
	static void Landed(const UObject* Context, const FHitResult& Hit, const UDHWeaponData& Gun, const FVector& Dir);
	/** It has struck somebody: dust out of the clothes, or sparks off a breastplate or helmet. */
	static void LandedOn(const AActor* Who, const FVector& At, FName Bone, const UDHWeaponData& Gun, const FVector& Dir);
	/** The silence before a precise shot: the moment to dodge. */
	static constexpr float Hush = 0.3f;
};

/** A push along the blow and back, once: no tremble. The way it goes is the X of the space it is played in. */
UCLASS()
class MYPROJECT_API UDHPushPattern : public UCameraShakePattern
{
	GENERATED_BODY()

public:
	UDHPushPattern(const FObjectInitializer& O) : Super(O) {}
	static constexpr float Lasts = 0.2f;

private:
	virtual void GetShakePatternInfoImpl(FCameraShakeInfo& OutInfo) const override { OutInfo.Duration = FCameraShakeDuration(Lasts); }
	virtual void StartShakePatternImpl(const FCameraShakePatternStartParams& Params) override { Age = 0.f; }
	virtual void UpdateShakePatternImpl(const FCameraShakePatternUpdateParams& Params, FCameraShakePatternUpdateResult& OutResult) override;
	virtual bool IsFinishedImpl() const override { return Age >= Lasts; }
	float Age = 0.f;
};

UCLASS()
class MYPROJECT_API UDHPush : public UCameraShakeBase
{
	GENERATED_BODY()

public:
	UDHPush(const FObjectInitializer& O);
};

/**
 * How hard somebody is being shot at, 0 to 1. It rises with what goes by or lands close, and falls by itself. It takes nobody's control or
 * speed: the player hears and sees it a little, enemies and the director read the number.
 */
UCLASS()
class MYPROJECT_API UDHSuppression : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool DoesSupportWorldType(const EWorldType::Type Type) const override { return Type == EWorldType::Game || Type == EWorldType::PIE; }
	virtual void OnWorldBeginPlay(UWorld& World) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHSuppression, STATGROUP_Tickables); }

	/** Danger from over there. 0.06 is a pistol's ball past the ear, 0.45 a shell close by. */
	static void Feel(const AActor* Who, float Amount, const FVector& From);
	/** 0 for whoever nothing has come near. */
	UFUNCTION(BlueprintPure, Category = "DH|Combat") static float GetShare(const AActor* Who);
	/** The way a shot flew in this frame. Everybody it goes by closely feels it, once a shot, unless they stand on the shooter's side. */
	static void Line(const UObject* Context, const AActor* Shooter, const FVector& From, const FVector& To, float Weight);
	/** Something has struck or burst there. */
	static void Near(const UObject* Context, const AActor* Shooter, const FVector& At, float Radius, float Amount);

	UFUNCTION(BlueprintPure, Category = "DH|Combat") FString Report() const;

	/** A shot this close counts, cm. */
	static constexpr float Close = 250.f;

private:
	friend struct FDHImpact;
	struct FNerve
	{
		float Share = 0.f;
		FVector From = FVector::ZeroVector;
		double Last = -100.;
	};
	struct FAim
	{
		TWeakObjectPtr<const AActor> Who;
		TWeakObjectPtr<UAudioComponent> Note;
		double Began = 0., At = 0.;
		bool bHushed = false;
	};
	void Gather();
	void Ears(float DeltaTime);
	void Quiet(FAim& A);
	void OnHud(AHUD* Hud, UCanvas* Canvas);
	void DrawEdge(UCanvas* Canvas) const;
	void DrawGlints(UCanvas* Canvas) const;

	/** Everybody on foot who could be shot at, found anew twice a second: asking the world for every shot in every frame would be dear. */
	TArray<TWeakObjectPtr<APawn>> People;
	TMap<TWeakObjectPtr<const AActor>, FNerve> Nerves;
	TArray<FAim> Aims;
	/** The player's own, for the ear and the picture, which follow more softly than the number. */
	float Mine = 0.f, Told = 0.f, SinceGather = 10.f;
	FVector MineFrom = FVector::ZeroVector;
	/** For tests: the highest the player's went, how many warnings there were, and the shortest of them. */
	float Highest = 0.f, Shortest = 100.f;
	int32 Warnings = 0, Passed = 0;
	/** When the last blows of others were heard, and how long the player has been held still of late (it wears off a second for a second). */
	double Others[3] = {-10., -10., -10.};
	double HeldAt = 0.;
	float Held = 0.f, HeldMost = 0.f;
	TMap<FName, int32> Blows;
	FDelegateHandle HudHandle;
	UPROPERTY(Transient) TObjectPtr<class USubmixEffectSubmixEQPreset> Dull;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> Pulse;
};
