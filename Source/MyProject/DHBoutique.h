// The House of Cloth, and the view of herself. The shop has no list and no money of its own: it sells what stands in clothing.json, takes
// Marks from the player's record and hands the garment to UDHWardrobe. The view of herself is a camera before her that leaves the right side
// of the screen to a sheet; the shop uses it before its mirrors, the watch wherever she stands.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHBoutique.generated.h"

class ACameraActor;
class ADHAvocet;
class AHUD;
class APlayerController;
class UCanvas;

UCLASS()
class MYPROJECT_API UDHBoutiqueSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHBoutiqueSubsystem, STATGROUP_Tickables); }
	static UDHBoutiqueSubsystem* Get(const UObject* Context);

	// ---- buying
	/** Why it cannot be bought, or nothing when it can. */
	UFUNCTION(BlueprintPure, Category = "DH|Boutique") FText WhyNotBuy(FName Garment) const;
	/** Takes the marks and gives her the garment, in this colour; puts it on when asked to. */
	UFUNCTION(BlueprintCallable, Category = "DH|Boutique") bool Buy(FName Garment, int32 Tint = 0, bool bWear = false);

	// ---- the shop
	/** At the counter or before the mirrors. */
	UFUNCTION(BlueprintPure, Category = "DH|Boutique") bool HasPrompt() const { return !Prompt.IsEmpty(); }
	UFUNCTION(BlueprintCallable, Category = "DH|Boutique") bool HandleUseKey();
	/** Leads her before the mirrors and opens the shop's sheet; bOwn begins with her own things. */
	UFUNCTION(BlueprintCallable, Category = "DH|Boutique") bool OpenShop(bool bOwn = false);

	// ---- the view of herself
	/** The camera goes before her. False when she cannot be seen: in a machine, or in the air. */
	UFUNCTION(BlueprintCallable, Category = "DH|Boutique") bool BeginLook();
	UFUNCTION(BlueprintCallable, Category = "DH|Boutique") void EndLook();
	UFUNCTION(BlueprintPure, Category = "DH|Boutique") bool IsLooking() const { return bLook; }
	/** Turns her, or the view about her when she sits; degrees. */
	UFUNCTION(BlueprintCallable, Category = "DH|Boutique") void TurnLook(float Degrees);
	/** 0 the whole figure, 1 head and shoulders, -1 her feet. */
	UFUNCTION(BlueprintCallable, Category = "DH|Boutique") void Nearer(float To) { WantNear = FMath::Clamp(To, -1.f, 1.f); }
	/** For tests. */
	UFUNCTION(BlueprintPure, Category = "DH|Boutique") FString Report() const;

	/** The sheets are drawn for this window and scaled to the real one; what is left of LookEdge is hers. */
	static constexpr float WindowW = 1600.f;
	static constexpr float WindowH = 900.f;
	static constexpr float LookEdge = 470.f;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }

private:
	void OnHud(AHUD* Hud, UCanvas* Canvas);
	APlayerController* Player() const;
	ADHAvocet* Her() const;
	void Reach();
	void Settle();
	void Place(float DeltaSeconds, bool bAtOnce);
	/** How far the view can stand from her on this side before something is in the way. */
	float Room(const ADHAvocet* A, float Yaw, float Want) const;

	UPROPERTY(Transient) TObjectPtr<ACameraActor> View;
	FDelegateHandle HudHandle;
	FText Prompt, About;
	FName Desk;
	bool bLook = false, bTurnsHer = true, bOwnFirst = false;
	/** The side the view stands on, the way she faces and is to face. */
	float Side = 0.f, WantYaw = 0.f, Near = 0.f, WantNear = 0.f, Far = 400.f;
	/** In the shop: 0 not, 1 it grows dark, 2 the sheet is up. */
	int32 Stage = 0;
	float StageLeft = 0.f;
	FTransform Before;
};
