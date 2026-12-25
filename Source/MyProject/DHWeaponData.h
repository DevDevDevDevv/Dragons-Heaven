#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "DHWeaponData.generated.h"

class UNiagaraSystem;
class UStaticMesh;

/** What sort of weapon it is. New ones go to the end; the order on every page is UDHArsenal::Rank. */
UENUM(BlueprintType)
enum class EDHArmKind : uint8 { Pistol, Rifle, Firearm, Melee, Special, Revolver, Shotgun, Grenade };

/** What a shot looks like on its way and where it strikes. */
UENUM(BlueprintType)
enum class EDHShotLook : uint8 { Ball, Heavy, Scrap, Long, Flare };

/** What sets a piece of a gun moving. */
UENUM(BlueprintType)
enum class EDHPieceBy : uint8
{
	/** A slide or a bolt: thrown back by the shot, and home again. */
	Fire,
	/** Worked by hand after the shot. */
	Pump,
	/** Opened and shut while it is loaded: the marks open0, open1, close0 and close1 of the clip. */
	Open,
	/** A drum: goes on by one chamber with every shot. */
	Step
};

/** A piece of a gun that moves by itself: its mesh about its own origin, and how far it goes. */
USTRUCT(BlueprintType)
struct FDHGunPiece
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Piece") TObjectPtr<UStaticMesh> Mesh;
	/** Its place in the space of the piece it sits on: the gun, or an earlier one of the list. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Piece") FTransform At;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Piece") int32 On = -1;
	/** cm and degrees at the end of its way, in its own axes; for a drum the degrees from one chamber to the next. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Piece") FVector Move = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Piece") FRotator Turn = FRotator::ZeroRotator;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Piece") EDHPieceBy By = EDHPieceBy::Fire;
	/** Seconds from the shot until it begins, and until it is home again. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Piece") float After = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Piece") float Takes = 0.12f;
};

/**
 * One thing a person carries to fight with: what it looks like, where it sits in the hand and where it hangs when it is put
 * away, and which moves go with it. The places are written for the figure standing at rest, in the space of its mesh, so one
 * weapon serves everyone built on the same skeleton. Content/Python/dh_weapon.py fills them from the numbers the tools write.
 *
 * What a weapon does and costs stands in Content/DragonsHeaven/Data/weapons.json: any property of this class, by its name. UDHArsenal finds
 * every asset of this class by itself and writes those numbers over it when a game begins (SYSTEM_ARCHITECTURE.md, section 20).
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
	/** Held with both hands: it hangs on the back and is of no use in the saddle. Where the left hand holds it, in the mesh's own space. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") bool bTwoHands = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") FTransform LeftHand;

	// ---- the shop and the pages
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Shop") FText Text;
	/** Marks; 0 is not for sale. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Shop") int32 Price = 0;
	/** Rounds in a pack and what that costs; and as many as the pouch holds, 0: twice what she sets out with. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Shop") int32 Pack = 0;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Shop") int32 PackPrice = 0;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Shop") int32 Most = 0;
	int32 GetMost() const { return Most > 0 ? Most : Spare * 2; }
	/** It is counted: a gun, or something thrown. */
	bool HasRounds() const { return bGun || bThrown; }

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
	/** Goes on firing as long as the trigger is held. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") bool bAuto = false;
	/** Up to here a shot does all its harm, cm; from there it falls to this share at Range. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float Reach = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float Far = 1.f;
	float HarmAt(float Gone) const { return Reach > 0.f && Gone > Reach ? FMath::GetMappedRangeValueClamped(FVector2f(Reach, FMath::Max(Range, Reach + 1.f)), FVector2f(1.f, Far), Gone) : 1.f; }
	/** Its harm to vehicles and machines on legs, times. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float MachineHarm = 1.f;
	/** The clip it is loaded with, without the weapon's letters; one round for each turn of it, over and over until it is full. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") FName LoadMove = TEXT("Reload");
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") bool bSingly = false;
	/** Seconds one turn of that clip is to last; 0: as it was drawn. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float ReloadTime = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") FName FireMove = TEXT("Fire");
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") TArray<FDHGunPiece> Pieces;
	/** The piece that holds what is loaded, a drum for one; -1: the barrel that opens, or the gun itself. Chamber is in its space. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") int32 ShellOn = -1;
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
	/** Degrees it pulls to either side; how much of the climb comes back by itself, and in how many seconds. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float Side = 0.7f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float Settle = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float SettleTime = 0.3f;
	/** Degrees of scatter every shot adds, and the most it comes to; it is gone after half a second's rest. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float Bloom = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float BloomMost = 0.f;
	/** cm it is thrown back in her hands, and degrees its muzzle goes up. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float Buck = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float BuckUp = 0.f;
	/** 0 to 1: how slowly it comes up and turns. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float Weight = 0.f;
	/** Times the harm of the blows struck with it, for what is no gun: two weapons may share their moves and still differ. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float Edge = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun|Effects") EDHShotLook Shot = EDHShotLook::Ball;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun|Effects") TObjectPtr<UNiagaraSystem> MuzzleEffect;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun|Effects") TObjectPtr<UNiagaraSystem> HitEffect;
	/** Size of the light thrown by the flash and by the hit: 1 is a large gun. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun|Effects") float Flash = 0.35f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun|Effects") FLinearColor TracerColour = FLinearColor(1.f, 0.34f, 0.12f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun|Effects") float TracerWidth = 6.f;

	// ---- something thrown: Damage is what it does in the middle, Spare how many she sets out with, Push how far it throws them
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Thrown") bool bThrown = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Thrown") float Fuse = 3.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Thrown") float ThrowSpeed = 1500.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Thrown") float BlastRadius = 450.f;
	/** Stays where it first touches, on a wall or on a machine. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Thrown") bool bSticks = false;
};
