#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "DHWeaponData.generated.h"

class UNiagaraSystem;
class UStaticMesh;

/** What sort of weapon it is: the wheel and the belongings are sorted by it. */
UENUM(BlueprintType)
enum class EDHArmKind : uint8 { Pistol, Rifle, Firearm, Melee, Special };

/**
 * One thing a person carries to fight with: what it looks like, where it sits in the hand and where it hangs when it is put
 * away, and which moves go with it. The places are written for the figure standing at rest, in the space of its mesh, so one
 * weapon serves everyone built on the same skeleton. Content/Python/dh_weapon.py fills them from the numbers the tools write.
 */
UCLASS(BlueprintType)
class MYPROJECT_API UDHWeaponData : public UDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") FText DisplayName;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") EDHArmKind Kind = EDHArmKind::Melee;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") TObjectPtr<UStaticMesh> Mesh;

	/** The bone that carries it when it is drawn, and where the mesh is when the figure stands at rest. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") FName HandBone = TEXT("hand_grip_r");
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") FTransform InHand;
	/** The same for when it is put away. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") FName BackBone = TEXT("spine_03");
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") FTransform OnBack;

	/** Moves drawn for this weapon carry this before their name: with "Hook_", a light blow is Hook_Light_1. A move the weapon
	 *  has none of its own for is done as with bare hands. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") FName Prefix;

	// ---- a gun is aimed and fired where another weapon strikes: UDHGunComponent reads the rest
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") bool bGun = false;
	/** Where the shot leaves, in the mesh's own space; X is the line of the bore. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") FTransform Muzzle;
	/** A barrel that drops open to be loaded: its hinge in the mesh's space, and how far it drops in degrees. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") TObjectPtr<UStaticMesh> BarrelMesh;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") FTransform Barrel;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float OpenAngle = 54.f;
	/** What it is loaded with: where one lies in the breech, in the barrel's space, and in the fingers of the hand that feeds
	 *  it, for the figure at rest. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") TObjectPtr<UStaticMesh> ShellMesh;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") FTransform Chamber;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") FName FeedBone = TEXT("hand_l");
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") FTransform ShellInHand;

	/** Shots it holds, and how many more she sets out with. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") int32 Capacity = 1;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") int32 Spare = 12;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float Damage = 55.f;
	/** 1 throws someone of ordinary poise off balance, 2 knocks them down. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float Stagger = 1.7f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float Push = 380.f;
	/** How many pieces fly at each pull: a handful of scrap is still one shot. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") int32 Pellets = 1;
	/** One reload fills it, as far as the pouch goes, instead of putting in a single shot. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") bool bMagazine = false;
	/** Least seconds from one shot to the next. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float Refire = 0.f;
	/** The name of what is heard when it goes off. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") FString ShotSound;
	/** Speed of the shot in cm/s, how much of gravity it feels, and how far it flies before it is spent, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float ShotSpeed = 15000.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float ShotGravity = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float Range = 12000.f;
	/** Half angle of the scatter in degrees: sighted, and fired without taking the time. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float Spread = 0.25f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float SpreadQuick = 1.6f;
	/** Degrees the view is thrown up by a shot, and how hard the camera is jolted. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float Climb = 2.2f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float Shake = 1.2f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun|Effects") TObjectPtr<UNiagaraSystem> MuzzleEffect;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun|Effects") TObjectPtr<UNiagaraSystem> HitEffect;
	/** Size of the light thrown by the flash and by the hit: 1 is a large gun. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun|Effects") float Flash = 0.35f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun|Effects") FLinearColor TracerColour = FLinearColor(1.f, 0.34f, 0.12f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun|Effects") float TracerWidth = 6.f;
};
