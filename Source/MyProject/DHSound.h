// How the world sounds, whoever makes the noise. FDHStock::Play goes through here, so nobody who plays a sound has to know any of it:
// - a sound may have several takes (SW_DH_X, SW_DH_X_2, ...); one is drawn, never the same twice running;
// - a gun far away is another sound, not a quiet one (SW_DH_FootFar, SW_DH_GunFar), and comes late;
// - what is played aboard the flying airship stays aboard;
// - walls muffle, and the room she is in answers;
// - bullets are heard where they land, in whom they land, and when they miss her head.
#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHSound.generated.h"

class USoundBase;
class UAudioComponent;
class ADHMech;

struct MYPROJECT_API FDHSound
{
	static void Play(const UObject* Context, const TCHAR* Name, const FVector& At, float Volume, float Pitch, float Reach);
	/** A bullet or a small shell has struck something that is not a person. Weight: 1 for a gun in the hand, more for one on a machine. */
	static void Landed(const UObject* Context, const FHitResult& Hit, float Weight = 1.f);
	/** ... a person. */
	static void Struck(const UObject* Context, const FVector& At, float Weight = 1.f);
	/** The way a shot flew in this frame, if nobody of hers fired it: heard when it goes by close to her. */
	static void Flew(const UObject* Context, const FVector& From, const FVector& To);
	/** The hands at a gun: plays what the marks of a clip say between two of its moments. A mark "snd_GunPump" plays SW_DH_GunPump; what stands behind a
	 *  "#" only tells two marks of one sound apart (snd_RoundIn#2). Clips without such marks are heard at the moments they have (open0, eject, load1, close1). */
	static void Hands(const UObject* Context, const TMap<FName, float>& Marks, float From, float To, const FVector& At, float Volume = 0.6f);
	/** One take of a sound, null when it does not exist. */
	static USoundBase* Take(const TCHAR* Name);
	static class USoundAttenuation* Fall(float Reach, bool bWalls);
};

/** The ear: what room it is in, how the whole is held together, and the jets that burn. */
UCLASS()
class MYPROJECT_API UDHSoundSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool DoesSupportWorldType(const EWorldType::Type Type) const override { return Type == EWorldType::Game || Type == EWorldType::PIE; }
	virtual void OnWorldBeginPlay(UWorld& World) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHSoundSubsystem, STATGROUP_Tickables); }
	/** What it knows, in words, for tests. */
	UFUNCTION(BlueprintPure, Category = "DH|Sound") FString Report() const;
	/** Lays an effect on the whole mix, before the hand that holds the loudness, and lays it on again when the mix is set up anew: whatever is added
	 *  by itself while a world begins is lost a moment later. */
	void Lay(class USoundEffectSubmixPreset* Effect);
	void Lift(class USoundEffectSubmixPreset* Effect);

	/** How often each sound was played since the world began: for tests. */
	TMap<FName, int32> Played;
	double LastPast = -1., LastLanded = -1.;

private:
	enum class ERoom : uint8 { Open, Street, Small, Room, Hall };
	ERoom Listen() const;
	void Jets(float DeltaTime);

	ERoom Room = ERoom::Open;
	float SinceRoom = 0.f;
	UPROPERTY(Transient) TArray<TObjectPtr<class UReverbEffect>> Echoes;
	/** Lays the hand that holds the loudness on the whole mix, and again if the mix has been set up anew since. */
	void Hold();
	float SinceHold = 0.f;
	/** In the order they work: what others laid on, then the compressor, last the limiter. */
	UPROPERTY(Transient) TArray<TObjectPtr<class USoundEffectSubmixPreset>> Glue;
	UPROPERTY(Transient) TMap<TObjectPtr<ADHMech>, TObjectPtr<UAudioComponent>> Burning;
};
