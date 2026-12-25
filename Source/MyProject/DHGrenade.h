// Something thrown that goes off: it flies, bounces and rolls until its fuse is burnt, or stays where it first touches. All its numbers are
// those of its weapon (UDHWeaponData, "Thrown"); what it does to the ground, the air and whoever is near goes through UDHBlastSubsystem.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DHGrenade.generated.h"

class UDHWeaponData;
class UStaticMeshComponent;

UCLASS(NotPlaceable, Transient)
class MYPROJECT_API ADHGrenade : public AActor
{
	GENERATED_BODY()

public:
	ADHGrenade();
	virtual void Tick(float DeltaTime) override;

	/** Lets one go from a hand. By is whoever threw it. */
	static ADHGrenade* Throw(APawn* By, const UDHWeaponData* Kind, const FTransform& From, const FVector& Speed);
	/** How it has to be thrown to come down there; as far as it goes when that is too far. */
	static FVector Toss(const UObject* Context, const UDHWeaponData& Kind, const FVector& From, const FVector& To);
	/** The way it would fly, for whoever draws it, up to where it first touches; true when it touches something. */
	static bool Way(const APawn* By, const UDHWeaponData& Kind, const FVector& From, const FVector& Speed, TArray<FVector>& Points);
	/** One that is about to go off this close to here, for whoever would rather be elsewhere. */
	static const ADHGrenade* Near(const UObject* Context, const FVector& At, float Within);
	/** Seconds until it goes off, and as far as it does harm. */
	float GetLeft() const { return Left; }
	float GetRadius() const;

	UPROPERTY(VisibleAnywhere, Category = "Grenade") TObjectPtr<UStaticMeshComponent> Mesh;

private:
	void GoOff();

	UPROPERTY(Transient) TObjectPtr<const UDHWeaponData> Kind;
	FVector Speed = FVector::ZeroVector, Spin = FVector::ZeroVector;
	float Left = 3.f, Age = 0.f, Hissed = 0.f;
	bool bLies = false, bStuck = false;
};
