// The main menu: a sheet of paper over a living view of the city. Shown whenever the open world begins, whoever began it.
// The world runs behind it; the player's own machine stands still and out of reach until the paper has covered the screen once more.

#pragma once

#include "CoreMinimal.h"
#include "Styling/SlateBrush.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHTitleSubsystem.generated.h"

class ACameraActor;
class APawn;
class APlayerController;
class SDHTitleMenu;
class UTexture2D;

UENUM(BlueprintType)
enum class EDHTitleState : uint8
{
	Off,
	/** Paper over everything while the land near the city loads. */
	Arriving,
	/** The view stands open: "press Enter", then the list. */
	Open,
	/** The paper closes over the city. */
	Leaving,
	/** Covered: the eye is back with the player and their own land loads. */
	Handing,
	/** The paper fades and the game begins. */
	Revealing
};

UCLASS(Config = Game)
class MYPROJECT_API UDHTitleSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	UDHTitleSubsystem();

	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

	/** True until the player has the game in hand. Everything else that listens for keys leaves them alone until then. */
	UFUNCTION(BlueprintPure, Category = "DH|Title") bool IsUp() const { return State != EDHTitleState::Off && State != EDHTitleState::Revealing; }
	static bool IsUp(const UWorld* World);
	/** The main menu or the settings sheet lies over the picture, so nothing of the game may be drawn there. */
	static bool Covers(const UWorld* World);
	UFUNCTION(BlueprintPure, Category = "DH|Title") EDHTitleState GetState() const { return State; }

	/** The first key: the list takes the place of the prompt. */
	UFUNCTION(BlueprintCallable, Category = "DH|Title") void ShowList();
	/** A line of the list: 0 play, 1 settings, 2 quit. */
	UFUNCTION(BlueprintCallable, Category = "DH|Title") void Choose(int32 Line);
	/** Begins the level again, which brings the menu back. */
	UFUNCTION(BlueprintCallable, Category = "DH|Title") void BackToTitle();
	/** Puts the camera and the two figures where the numbers below say. Again at any time, to try other numbers. */
	UFUNCTION(BlueprintCallable, Category = "DH|Title") void Arrange();
	/** The machine on the stage, if it stands there yet. */
	const APawn* GetMachine() const { return Figures.IsEmpty() ? nullptr : Figures[0].Get(); }
	/** The keys go back to the menu when the settings sheet closes over it. */
	void TakeKeys();

	/** Name of the level that has the menu. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "DH|Title") FString Level;
	/** Where the eye is, in cm; its height is above the ground there. Low, so that the towers stand tall. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "DH|Title") FVector Eye;
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "DH|Title") float EyeYaw;
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "DH|Title") float EyePitch;
	/** A slightly wide lens. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "DH|Title") float Lens;
	/** The machine and the pilot: angle from the eye's own direction, distance in cm, and the way they face. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "DH|Title") FVector Machine;
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "DH|Title") FVector Pilot;
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "DH|Title") TSoftClassPtr<APawn> MachineClass;
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "DH|Title") TSoftClassPtr<APawn> PilotClass;

	UPROPERTY(Transient) FSlateBrush NameBrush;
	UPROPERTY(Transient) FSlateBrush PaperBrush;
	UPROPERTY(Transient) FSlateBrush SwashBrush;

private:
	APlayerController* Player() const;
	void Enter(EDHTitleState To);
	void Hold(bool bHold);
	void ShowOwn();
	void Calm(bool bCalm);
	void ClearStage();
	bool LandIsThere() const;
	void Sound(const TCHAR* Name, float Volume) const;
	void HandOver();

	EDHTitleState State = EDHTitleState::Off;
	float Age = 0.f;
	float Clock = 0.f;
	TSharedPtr<SDHTitleMenu> Menu;
	UPROPERTY(Transient) TObjectPtr<ACameraActor> Camera;
	UPROPERTY(Transient) TArray<TObjectPtr<APawn>> Figures;
	UPROPERTY(Transient) TArray<TObjectPtr<UTexture2D>> Pictures;
	TWeakObjectPtr<APawn> Held;
	/** What was hidden with it: it stands at the gate, in the middle of the title's picture. */
	TArray<TWeakObjectPtr<AActor>> Unseen;
	FVector EyeAt = FVector::ZeroVector;
	bool bWasCycling = true;
	bool bCalmed = false;
	bool bHudWas = true;
};
