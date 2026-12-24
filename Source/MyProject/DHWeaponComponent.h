#pragma once

#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "DHWeaponComponent.generated.h"

class UNiagaraSystem;
class UCameraShakeBase;

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FDHFired);

/**
 * One gun of any size. Attach it to the bone that aims and call Fire or hold the trigger: it keeps its own rate of fire,
 * sends a shell that drops and takes time to arrive, deals direct and blast damage, pushes loose physics bodies, and
 * kicks back at whatever carries it. The component's forward is the line of fire.
 */
UCLASS(ClassGroup = (DragonsHeaven), meta = (BlueprintSpawnableComponent))
class MYPROJECT_API UDHWeaponComponent : public USceneComponent
{
	GENERATED_BODY()

public:
	UDHWeaponComponent();
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** Bones of the parent mesh the shots leave from, used in turn. Empty fires from the component itself. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") TArray<FName> Muzzles;
	/** Recoil stroke of the barrel in cm, and the seconds it takes to run back out. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float RecoilStroke = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float RecoilReturn = 0.9f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float Interval = 2.4f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float Damage = 220.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float BlastRadius = 600.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float ShellSpeed = 24000.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float ShellGravity = 1.f;
	/** Half angle of the scatter, in degrees. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float Spread = 0.05f;
	/** Speed change of the body that carries the gun, in cm/s. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float Kick = 0.f;
	/** Push given to loose physics bodies near the hit, in cm/s. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float BlastPush = 900.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon|Effects") TObjectPtr<UNiagaraSystem> MuzzleEffect;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon|Effects") TObjectPtr<UNiagaraSystem> HitEffect;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon|Effects") TSubclassOf<UCameraShakeBase> FireShake;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon|Effects") TSubclassOf<UCameraShakeBase> HitShake;
	/** Size of the light thrown by flash and burst: 1 is a large gun, 0 throws none. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon|Effects") float FlashLight = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon|Effects") FLinearColor TracerColour = FLinearColor(1.f, 0.62f, 0.2f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon|Effects") float TracerWidth = 9.f;

	/** Sends a real shell with its own trail, that goes off like the shells of the machines on legs, instead of a streak. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") bool bShell = false;
	/** The sound of the shot, how many shots share one, and the sound when it is ready again. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon|Effects") FString ShotSound;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon|Effects") int32 SoundEvery = 1;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon|Effects") FString LoadSound;

	UPROPERTY(BlueprintReadWrite, Category = "Weapon") bool bTrigger = false;
	UPROPERTY(BlueprintAssignable, Category = "Weapon") FDHFired OnFired;

	UFUNCTION(BlueprintCallable, Category = "Weapon") bool Fire();
	UFUNCTION(BlueprintPure, Category = "Weapon") FVector GetMuzzle() const;
	/** 0 just fired, 1 ready. */
	UFUNCTION(BlueprintPure, Category = "Weapon") float GetReload() const { return FMath::Clamp(1.f - Cooldown / FMath::Max(Interval, 0.01f), 0.f, 1.f); }
	/** Backward travel of the barrel right now, in cm. */
	UFUNCTION(BlueprintPure, Category = "Weapon") float GetRecoil() const;

	/** A puff of dust, sparks or smoke that belongs to the place it is made at: aboard a ship under way it goes along with the ship. */
	static void Puff(const UObject* Context, UNiagaraSystem* Effect, const FVector& At, const FRotator& Facing);
	/** The shared explosion: effect, a light that flares and dies, and a camera shake that fades with distance. */
	static void Blast(const UObject* Context, const FVector& At, float Size, UNiagaraSystem* Effect, TSubclassOf<UCameraShakeBase> Shake, float Light, const FRotator& Facing = FRotator::ZeroRotator);

private:
	struct FShell
	{
		FVector P, V;
		float Age = 0.f;
	};
	void Hit(const FHitResult& H, const FVector& Dir);

	TArray<FShell> Shells;
	float Cooldown = 0.f;
	float SinceShot = 100.f;
	int32 Next = 0;
	bool bLoading = false;
};
