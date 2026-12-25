// Every weapon there is, and which of them are hers. It has no list: whatever asset of UDHWeaponData lies in the game is a weapon, and what
// it does and costs is written over it from Content/DragonsHeaven/Data/weapons.json. The gunsmith, the bench on F6, the pegs on the shop's
// walls and the watch all ask here, so a new weapon is an asset and a few lines there (SYSTEM_ARCHITECTURE.md, section 20).

#pragma once

#include "CoreMinimal.h"
#include "DHWeaponData.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "DHArsenal.generated.h"

class ADHAvocet;

UCLASS()
class MYPROJECT_API UDHArsenal : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	static UDHArsenal* Get(const UObject* Context);

	/** Reads weapons.json again and writes it over the assets: while a game runs, for whoever is setting the numbers. */
	UFUNCTION(BlueprintCallable, Category = "DH|Arsenal") void Read();

	/** All of them, by kind and then by price. */
	const TArray<TObjectPtr<UDHWeaponData>>& All() const { return Weapons; }
	/** By the short name of its asset: Repeater is DA_Repeater. */
	UFUNCTION(BlueprintPure, Category = "DH|Arsenal") UDHWeaponData* Find(FName Id) const;
	static FName IdOf(const UDHWeaponData* Weapon);
	static FText KindName(EDHArmKind Kind, bool bMany = false);
	/** Its place among the kinds on every page. */
	static int32 Rank(EDHArmKind Kind);
	/** Harm of one pull of the trigger, and shots in a second. */
	static float HarmOf(const UDHWeaponData& W) { return W.Damage * FMath::Max(W.Pellets, 1); }
	static float RateOf(const UDHWeaponData& W);

	// ---- hers
	UFUNCTION(BlueprintPure, Category = "DH|Arsenal") bool Owns(FName Id) const;
	/** Loaded and in the pouch together; 0 for what she has not got or what is not loaded. */
	UFUNCTION(BlueprintPure, Category = "DH|Arsenal") int32 Rounds(FName Id) const;
	/** Room for so many more. */
	UFUNCTION(BlueprintPure, Category = "DH|Arsenal") int32 Room(FName Id) const;
	/** Puts that many in her pouch, as far as it holds them, and says how many went in. */
	UFUNCTION(BlueprintCallable, Category = "DH|Arsenal") int32 AddRounds(FName Id, int32 Number);
	/** Hers from now on, with its first rounds, and nothing asked for it: the bench. False when it is not a weapon or she has it. */
	UFUNCTION(BlueprintCallable, Category = "DH|Arsenal") bool Grant(FName Id);

	/** Why it cannot be bought, or nothing when it can. Something thrown is bought again and again. */
	UFUNCTION(BlueprintPure, Category = "DH|Arsenal") FText WhyNotBuy(FName Id) const;
	UFUNCTION(BlueprintCallable, Category = "DH|Arsenal") bool Buy(FName Id);
	/** A pack of rounds for a gun of hers. */
	UFUNCTION(BlueprintPure, Category = "DH|Arsenal") FText WhyNotLoad(FName Id) const;
	UFUNCTION(BlueprintCallable, Category = "DH|Arsenal") bool BuyRounds(FName Id);

	/** For the gun in her hands: what was left when it was last counted, -1 when it never was; and counting it again. */
	int32 Kept(FName Id) const;
	void Keep(FName Id, int32 Number);

private:
	ADHAvocet* Her() const;

	UPROPERTY(Transient) TArray<TObjectPtr<UDHWeaponData>> Weapons;
};
