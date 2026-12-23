#include "DHHealthComponent.h"
#include "DHProgress.h"
#include "DHWeaponComponent.h"

#include "GameFramework/Actor.h"

void UDHHealthComponent::BeginPlay()
{
	Super::BeginPlay();
	Health = MaxHealth;
	GetOwner()->OnTakeAnyDamage.AddDynamic(this, &UDHHealthComponent::Damaged);
}

void UDHHealthComponent::Repair(float Amount)
{
	const float Before = Health;
	Health = FMath::Clamp(Health + Amount, 0.f, MaxHealth);
	OnHealthChanged.Broadcast(Health, Health - Before);
}

void UDHHealthComponent::Damaged(AActor* Actor, float Damage, const UDamageType* Type, AController* By, AActor* Causer)
{
	const float D = FMath::Max(Damage - Armour, 0.f);
	if (D <= 0.f || Health <= 0.f)
	{
		return;
	}
	Health = FMath::Max(Health - D, 0.f);
	OnHealthChanged.Broadcast(Health, -D);
	if (Health <= 0.f)
	{
		UDHWeaponComponent::Blast(this, GetOwner()->GetActorLocation(), 900.f, ExplosionEffect, ExplosionShake, 2.5f);
		OnDestroyed.Broadcast(Causer);
		FDHFeats::OnFelled().Broadcast(GetOwner(), Causer, By);
	}
}
