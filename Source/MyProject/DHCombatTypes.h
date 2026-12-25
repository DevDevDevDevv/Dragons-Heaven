// What a hit is, for people on foot: one description shared by guns, blades, fists and blasts.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/DamageType.h"
#include "DHCombatTypes.generated.h"

class AActor;
class AController;

UENUM(BlueprintType)
enum class EDHHitKind : uint8
{
	Light,
	Heavy,
	Bullet,
	Energy,
	Blast,
	Other
};

UENUM(BlueprintType)
enum class EDHBodyPart : uint8
{
	Unknown,
	Body,
	Head,
	Arm,
	Leg
};

/** How hard the one who was hit is thrown off what they were doing. */
UENUM(BlueprintType)
enum class EDHReaction : uint8
{
	None,
	Flinch,
	Stagger,
	Knockdown
};

/** The same as it shows on the body, finer: what the one who was hit has to give up for it. Light is felt and no more; Heavy takes the blow
 *  he was about to give; Back sends him some steps away; Down puts him on the floor; Countered leaves him open for whoever stands there. */
UENUM(BlueprintType)
enum class EDHReel : uint8
{
	None,
	Light,
	Heavy,
	Back,
	Down,
	Countered
};

/** How well somebody has learned to stand. From Veteran on it takes the loss of their balance to move them. */
UENUM(BlueprintType)
enum class EDHRank : uint8
{
	Rabble,
	Infantry,
	Veteran,
	Elite,
	Heavy
};

/** What a blow on the body meets. */
UENUM(BlueprintType)
enum class EDHShell : uint8
{
	Cloth,
	Leather,
	Plate
};

USTRUCT(BlueprintType)
struct FDHHit
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hit") float Damage = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hit") EDHHitKind Kind = EDHHitKind::Other;
	/** The way the blow or the shot was travelling, in the world. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hit") FVector Direction = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hit") FVector Point = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hit") FName Bone;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hit") EDHBodyPart Part = EDHBodyPart::Unknown;
	/** 0 is not felt, 1 staggers someone of ordinary poise, 2 knocks them down. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hit") float Stagger = 0.f;
	/** Speed given along Direction, in cm/s. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hit") float Push = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hit") bool bBlockable = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hit") float HeadScale = 1.6f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hit") float LimbScale = 0.8f;
	UPROPERTY(BlueprintReadWrite, Category = "Hit") TObjectPtr<AActor> Causer = nullptr;
	UPROPERTY(BlueprintReadWrite, Category = "Hit") TObjectPtr<AController> By = nullptr;
	/** What a body of flesh feels of it: the limb that was met first, named by its bone, and the weight behind the blow times its speed, in
	 *  kg cm/s. Left empty, the limb is the one nearest to Point and the impulse is reckoned from Push. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hit") FName Limb;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hit") float Impulse = 0.f;
	/** How a body gives to this blow in particular (Head, Gut, Up, Spin_L, Spin_R), when it comes from the front; none: by its direction alone. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hit") FName React;
	/** What struck: Fist, Palm, Elbow, Knee, Foot, Shoulder, Shaft, Point, Blade, Butt; none for shots and blasts. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hit") FName Tool;
	/** His own blow turned against him: it throws him open whatever his rank, and costs him most of his balance. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Hit") bool bCounter = false;
	/** Set by the one who was hit: what it did to them. */
	UPROPERTY(BlueprintReadWrite, Category = "Hit") EDHReel Reel = EDHReel::None;
	/** Set by the one who was hit: the blow landed on a guard. */
	UPROPERTY(BlueprintReadWrite, Category = "Hit") bool bBlocked = false;
	/** Set by the one who was hit: the blow was beaten aside just as it arrived. */
	UPROPERTY(BlueprintReadWrite, Category = "Hit") bool bParried = false;
};

/**
 * A kind of damage to people. Weapons name one of these when they deal engine damage, and the vitals of whoever is hit read
 * the rest of the hit from it. A new kind is a new child of this class, in C++ or as a Blueprint.
 */
UCLASS(Blueprintable)
class MYPROJECT_API UDHDamageType : public UDamageType
{
	GENERATED_BODY()

public:
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Damage") EDHHitKind Kind = EDHHitKind::Other;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Damage") float Stagger = 0.5f;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Damage") float Push = 0.f;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Damage") bool bBlockable = true;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Damage") float HeadScale = 1.6f;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Damage") float LimbScale = 0.8f;
};

/** A jab, a quick cut. */
UCLASS()
class MYPROJECT_API UDHDamageLight : public UDHDamageType
{
	GENERATED_BODY()
public:
	UDHDamageLight() { Kind = EDHHitKind::Light; Stagger = 0.6f; Push = 120.f; HeadScale = 1.3f; LimbScale = 0.9f; }
};

/** A full swing with the body behind it. */
UCLASS()
class MYPROJECT_API UDHDamageHeavy : public UDHDamageType
{
	GENERATED_BODY()
public:
	UDHDamageHeavy() { Kind = EDHHitKind::Heavy; Stagger = 1.6f; Push = 420.f; HeadScale = 1.4f; LimbScale = 0.9f; }
};

UCLASS()
class MYPROJECT_API UDHDamageBullet : public UDHDamageType
{
	GENERATED_BODY()
public:
	UDHDamageBullet() { Kind = EDHHitKind::Bullet; Stagger = 0.5f; Push = 60.f; bBlockable = false; HeadScale = 2.f; LimbScale = 0.7f; }
};

UCLASS()
class MYPROJECT_API UDHDamageEnergy : public UDHDamageType
{
	GENERATED_BODY()
public:
	UDHDamageEnergy() { Kind = EDHHitKind::Energy; Stagger = 1.2f; Push = 260.f; bBlockable = false; HeadScale = 1.5f; LimbScale = 0.85f; }
};

UCLASS()
class MYPROJECT_API UDHDamageBlast : public UDHDamageType
{
	GENERATED_BODY()
public:
	UDHDamageBlast() { Kind = EDHHitKind::Blast; Stagger = 2.2f; Push = 700.f; bBlockable = false; HeadScale = 1.f; LimbScale = 1.f; }
};
