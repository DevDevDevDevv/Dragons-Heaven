#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DHGunComponent.generated.h"

class ACharacter;
class AHUD;
class UCanvas;
class UDHArmsComponent;
class UDHCombatComponent;
class UDHFightComponent;
class UDHWeaponData;
class USkeletalMeshComponent;
class UStaticMeshComponent;

/**
 * Shooting with whatever gun is in hand: raises it, lets the shot go when the sights are on, sends a shot that takes time to
 * arrive and drops on the way, counts what is loaded and what is left, and reloads. It owns the parts of a gun that move, the
 * barrel that drops open and the shell that goes into it. Whoever drives the body says only what it wants: SetAim, Trigger,
 * Reload, and where it is looking.
 */
UCLASS(ClassGroup = (DragonsHeaven), meta = (BlueprintSpawnableComponent))
class MYPROJECT_API UDHGunComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UDHGunComponent();
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** Seconds to bring the gun up onto the mark, and to let it down again. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float RaiseTime = 0.2f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float LowerTime = 0.3f;
	/** Seconds the gun stays up after a shot fired without holding aim. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float StayUp = 0.9f;
	/** Seconds after an emptying shot before she reloads by herself. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float ReloadAfter = 0.45f;
	/** Seconds a pull of the trigger is remembered while the gun comes up. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float BufferTime = 0.6f;
	/** Half the thickness of a body to a shot, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") float BodyRadius = 17.f;
	/** Draws the mark and what is loaded on the screen while a player drives the owner. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gun") bool bShowSights = true;

	/** For whoever is not the player: degrees the aim is off, over the gun's own scatter; the pouch never empties; and a mark that moves is led. */
	float Wander = 0.f;
	/** Share of the gun's harm that its shots do. */
	float Harm = 1.f;
	bool bEndless = false;
	/** How fast the hands draw and load on foot: 1 as the clips were drawn. */
	float HandRate = 1.f;

	/** Held: the gun comes up and stays up. */
	UFUNCTION(BlueprintCallable, Category = "Gun") void SetAim(bool bHeld) { bHold = bHeld; }
	UFUNCTION(BlueprintCallable, Category = "Gun") void Trigger() { Pulled = BufferTime; }
	/** The finger stays on it: a gun that fires by itself goes on as long as it does. */
	UFUNCTION(BlueprintCallable, Category = "Gun") void SetFinger(bool bDown) { bFinger = bDown; }
	UFUNCTION(BlueprintCallable, Category = "Gun") bool Reload();
	/** It goes off while two are pulling at it: heard, seen, one round fewer, and nobody was aimed at. False when it is empty. */
	bool GoOff();
	/** Where the owner looks from and along, and whoever the lock holds: with someone held the shot goes to them. */
	void SetView(const FVector& From, const FVector& Along, AActor* Held);
	/** Loads every gun and fills its pouch to what she sets out with. What is thrown has to be found or bought. */
	UFUNCTION(BlueprintCallable, Category = "Gun") void Refill();
	/** Some were found or bought: looks up again what she has for the weapon of this slot. What is loaded stays loaded. */
	void Recount(int32 Slot);
	/** A new game: everything is counted again from what the saved game says. */
	void Forget();

	/** Fired from the saddle: the machine that carries the owner, and the figure seen riding it, which has the gun in its hand. The
	 *  owner is hidden meanwhile. None of either: on foot again. */
	void Mount(APawn* Machine, USkeletalMeshComponent* Rider);
	/** Whether the arm of the rider can be turned to what is aimed at, and whether it has got there. */
	void SetReach(bool bCan, bool bOnIt) { bReach = bCan; bSteady = bOnIt; }
	/** The bore and the top of the gun, in the space of the bone that holds it. */
	FQuat GetBore() const;
	/** What the shot is meant for. */
	FVector GetMark() const;

	/** What is in hand to be aimed, a gun or something thrown, or none. */
	UFUNCTION(BlueprintPure, Category = "Gun") const UDHWeaponData* GetGun() const;
	/** Sighting on purpose: the view comes in over the shoulder. */
	UFUNCTION(BlueprintPure, Category = "Gun") bool IsAiming() const { return bHold && GetGun() != nullptr; }
	UFUNCTION(BlueprintPure, Category = "Gun") int32 GetLoaded() const;
	UFUNCTION(BlueprintPure, Category = "Gun") int32 GetSpare() const;
	/** The same for any slot, in hand or not. False for what is not a gun. */
	bool Count(int32 Slot, int32& Loaded, int32& Spare) const;
	UFUNCTION(BlueprintPure, Category = "Gun") bool IsReloading() const;

	/** For whoever poses the body: how far the gun is up, how many degrees above level it points, and seconds since the last
	 *  shot (large when there was none). */
	float GetRaise() const { return Raise; }
	float GetPitch() const { return Pitch; }
	float GetSinceShot() const { return SinceShot; }
	/** The last three shots, the newest first: seconds since each. One that comes while the arms are still thrown up by the last adds to it. */
	static constexpr int32 Kicks = 3;
	float GetKickTime(int32 Which) const { return Ago[Which]; }
	/** How hard this gun throws the arms that hold it, times what the movement for its kind was drawn with. */
	float GetKickSize() const;
	/** What repeated shots have added to the scatter, in degrees. */
	float GetBloom() const { return Bloomed; }

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	struct FStock
	{
		/** The weapon these are the rounds and pieces of: another may have come into its slot. */
		TWeakObjectPtr<const UDHWeaponData> Of;
		void Strip();
		int32 Loaded = 0, Spare = 0;
		bool bFilled = false, bBreech = true;
		TWeakObjectPtr<UStaticMeshComponent> Barrel, Shell, Held;
		TArray<TWeakObjectPtr<UStaticMeshComponent>> Pieces;
		/** Chambers its drum has gone on, and how far it is drawn to have. */
		int32 Steps = 0;
		float Step = 0.f;
	};
	struct FShot
	{
		FVector At, Speed;
		/** The motion of the ship it was fired on, cm/s: Speed is what the powder gave it on top of that. */
		FVector Carry = FVector::ZeroVector;
		float Gone = 0.f;
		TWeakObjectPtr<const UDHWeaponData> Gun;
	};
	struct FCase
	{
		TWeakObjectPtr<UStaticMeshComponent> Mesh;
		FVector Speed, Spin;
		float Age = 0.f;
		int32 Bounces = 0;
	};

	FStock* Stock(int32 Slot);
	const FStock* Stock(int32 Slot) const { return const_cast<UDHGunComponent*>(this)->Stock(Slot); }
	void Parts(float DeltaTime);
	AController* Boss() const;
	USkeletalMeshComponent* Figure() const;
	/** The gun of a slot where it can be seen: on the body, or in the rider's hand. */
	UStaticMeshComponent* Part(int32 Slot);
	/** Where a gun sits on the bone that holds it. */
	FTransform Grip(const UDHWeaponData& Gun) const;
	FVector Mark(const UDHWeaponData& Gun) const;
	void Fire(const UDHWeaponData& Gun, FStock& S);
	/** What is thrown leaves the hand. */
	void LetGo(const UDHWeaponData& Kind, FStock& S);
	/** Where it is let go and how fast, now. */
	FVector Toss(const UDHWeaponData& Kind, FVector& From);
	/** The pieces that move by themselves. T: seconds into the loading, -1 when it is not. */
	void Work(const UDHWeaponData& Gun, FStock& S, bool bInHand, float Open, float DeltaTime);
	/** The view thrown up by the shots and coming back. */
	void Kick(float DeltaTime);
	/** Hers is counted in the saved game. */
	bool IsHers() const;
	float LoadTime() const;
	void Fly(float DeltaTime);
	void Eject(const UDHWeaponData& Gun, FStock& S);
	void OnHud(AHUD* Hud, UCanvas* Canvas);

	UPROPERTY(Transient) TObjectPtr<ACharacter> Body;
	UPROPERTY(Transient) TObjectPtr<UDHArmsComponent> Arms;
	UPROPERTY(Transient) TObjectPtr<UDHFightComponent> Fight;
	UPROPERTY(Transient) TObjectPtr<UDHCombatComponent> Combat;

	TArray<FStock> Stocks;
	TArray<FShot> Shots;
	TArray<FCase> Cases;
	FVector ViewFrom = FVector::ZeroVector, ViewAlong = FVector::ForwardVector;
	TWeakObjectPtr<AActor> Locked;
	TWeakObjectPtr<APawn> Machine;
	TWeakObjectPtr<USkeletalMeshComponent> Rider;
	bool bHold = false, bView = false, bReach = true, bSteady = true, bFinger = false, bTossing = false;
	/** The clip it is being loaded with. */
	FName Loading;
	float Bloomed = 0.f;
	/** Degrees of the view still to go up and across, those to come back, and where the view was left. */
	FVector2D Throw = FVector2D::ZeroVector;
	float Due = 0.f, DueRate = 0.f, LeftAt = 0.f;
	float Ago[Kicks] = {100.f, 100.f, 100.f};
	float Pulled = 0.f, Raise = 0.f, Pitch = 0.f, SinceShot = 100.f, Up = 0.f, LastReload = -1.f;
	FDelegateHandle HudHandle;
};
