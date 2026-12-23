// Getting out of the Tollkeeper and back in: F opens the exit menu while piloting, climbing out sets Avocet down on one side
// of the walker and a Whimbrel speeder on the other, and F on foot next to the walker climbs back in.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHMechSubsystem.generated.h"

class ACharacter;
class ADHHoverVehicle;
class AHUD;
class APawn;
class APlayerController;
class FDHMechInput;
class SDHExitMechMenu;
class UCanvas;

UCLASS(Config = Game)
class MYPROJECT_API UDHMechSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	UDHMechSubsystem();

	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;

	/** The walker the player starts in. */
	UPROPERTY(Config, EditAnywhere, Category = "DH|Mech") TSoftClassPtr<APawn> MechClass;
	/** Who climbs out of it. */
	UPROPERTY(Config, EditAnywhere, Category = "DH|Mech") TSoftClassPtr<APawn> PilotClass;
	/** The speeder that waits beside the walker when the pilot climbs out. */
	UPROPERTY(Config, EditAnywhere, Category = "DH|Mech") TSoftClassPtr<ADHHoverVehicle> SpeederClass;
	UPROPERTY(Config, EditAnywhere, Category = "DH|Mech") FText MechName;
	/** How close the pilot must stand to climb back in, in cm beyond the walker's own width. */
	UPROPERTY(Config, EditAnywhere, Category = "DH|Mech") float BoardReach = 450.f;
	/** Gap between the walker's side and the speeder's middle, in cm. */
	UPROPERTY(Config, EditAnywhere, Category = "DH|Mech") float SpeederGap = 420.f;

	UFUNCTION(BlueprintCallable, Category = "DH|Mech") void OpenExitMenu();
	UFUNCTION(BlueprintCallable, Category = "DH|Mech") void CloseExitMenu();
	UFUNCTION(BlueprintPure, Category = "DH|Mech") bool IsExitMenuOpen() const { return Menu.IsValid(); }

	/** Sets the pilot down beside the walker, puts a speeder on its other side and hands the player the pilot. */
	UFUNCTION(BlueprintCallable, Category = "DH|Mech") bool ClimbOut();
	/** Puts the pilot back in the walker the player stands next to. */
	UFUNCTION(BlueprintCallable, Category = "DH|Mech") bool ClimbIn();

	/** The keys: F or the gamepad's top button. Returns true when the press was used. */
	bool HandleUseKey();
	/** The exit menu is closed by whatever opens the settings sheet. */
	void OnOtherMenuKey();
	bool GameHasFocus() const;
	/** The player's own walker. */
	bool IsWalker(const APawn* Pawn) const { return IsMech(Pawn); }
	/** The use key would climb in. */
	bool CanClimbIn() const { return MechInReach() != nullptr; }

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	APlayerController* Player() const;
	bool IsMech(const APawn* Pawn) const;
	/** The walker near enough for the player on foot to climb in, unless a speeder or tank is nearer. */
	APawn* MechInReach() const;
	/** Half the walker's width, in cm. */
	static float HalfWidth(const APawn* Mech);
	/** Ground under a point, ignoring the walker and the pilot. */
	FVector Ground(const FVector& At, const APawn* Mech) const;
	void PlaceSpeeder(APawn* Mech);
	void OnHud(AHUD* Hud, UCanvas* Canvas);

	UPROPERTY(Transient) TObjectPtr<UClass> MechType;
	UPROPERTY(Transient) TObjectPtr<UClass> PilotType;
	UPROPERTY(Transient) TObjectPtr<UClass> SpeederType;
	TSharedPtr<FDHMechInput> Input;
	TSharedPtr<SDHExitMechMenu> Menu;
	FDelegateHandle HudHandle;
	/** The pilot rides hidden inside the walker between trips, so she keeps whatever she had. */
	TWeakObjectPtr<APawn> Pilot;
	TWeakObjectPtr<ADHHoverVehicle> Speeder;
	/** Time of the last climb in or out, so one press does not undo itself. */
	double LastSwap = -10.0;
};
