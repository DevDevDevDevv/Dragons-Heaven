// The one person the player has to have met before anything can be researched: the head engineer at the House of Design. Until they have
// spoken for the first time, a red mark stands over the engineer's head and both maps point there. Afterwards none of it is seen again.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHIntroduction.generated.h"

UCLASS()
class MYPROJECT_API UDHIntroductionSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;

	static UDHIntroductionSubsystem* Get(const UObject* Context);
	/** Research is still closed, and there is somebody in this city who opens it. */
	UFUNCTION(BlueprintPure, Category = "DH|Introduction") bool IsDue() const;
	/** The top of the engineer's head, or the desk while the house is shut. */
	UFUNCTION(BlueprintPure, Category = "DH|Introduction") FVector Where() const;
	/** "Head engineer", or that the house is shut and until when. */
	FText Title() const;
	/** For both maps. */
	void AddMarks(TArray<struct FDHMapMark>& Out) const;
	/** Sets the way there as the goal on the map. */
	UFUNCTION(BlueprintCallable, Category = "DH|Introduction") void Lead() const;
	/** For tests. */
	UFUNCTION(BlueprintCallable, Category = "DH|Introduction") FString Report() const;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }

private:
	void OnHud(class AHUD* Hud, class UCanvas* Canvas);
	bool IsShut() const;

	FDelegateHandle HudHandle;
};
