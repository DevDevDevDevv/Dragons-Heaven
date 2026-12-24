// The watch on her left wrist, and the sheet of keys. The watch is where everything of her own is looked after: what she carries,
// her machines, research, how far she has come. This opens and closes both, raises her arm, and writes the short notices.

#pragma once

#include "CoreMinimal.h"
#include "Styling/SlateBrush.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHWatchSubsystem.generated.h"

class AHUD;
class APlayerController;
class IInputProcessor;
class SWidget;
class UCanvas;
class UTexture2D;

namespace DHUi { class SDHControls; class SDHWatch; }

enum class EDHWatchPage : uint8 { Things, Mech, Works, Stats, Skills, Call, Num };

UCLASS()
class MYPROJECT_API UDHWatchSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHWatchSubsystem, STATGROUP_Tickables); }
	static UDHWatchSubsystem* Get(const UObject* Context);
	/** Either sheet is up. */
	static bool IsOpen(const UWorld* World);

	UFUNCTION(BlueprintCallable, Category = "DH|Watch") void OpenWatch(int32 Page = -1);
	UFUNCTION(BlueprintCallable, Category = "DH|Watch") void CloseWatch();
	/** Over the game, the settings or the title. */
	UFUNCTION(BlueprintCallable, Category = "DH|Watch") void OpenControls();
	UFUNCTION(BlueprintCallable, Category = "DH|Watch") void CloseControls();
	/** Any other sheet that wants the whole screen and every key: the guild's board, the engineers' table. */
	void OpenSheet(const TSharedRef<SWidget>& What);
	UFUNCTION(BlueprintCallable, Category = "DH|Watch") void CloseSheet();
	bool IsSheetOpen() const { return Other.IsValid(); }
	bool IsWatchOpen() const { return Watch.IsValid(); }
	bool IsControlsOpen() const { return Controls.IsValid(); }
	/** Whether this key shuts an open watch. On the gamepad the watch hangs on the D-pad, which moves within it: B closes there. */
	static bool Closes(const FKey& Key);
	bool HandleKey(const FKey& Key);

	/** A short line at the side of the screen, for a few seconds. */
	void Notice(const FText& Line);
	/** A picture from the game's textures, or an empty brush. The same one every time it is asked for. */
	const FSlateBrush* Picture(const FString& Name, FVector2D Size);
	/** One of the small drawings of things: see make_watch_art.py. */
	const FSlateBrush* Icon(FName Item);
	void Sound(const TCHAR* Name, float Volume = 0.7f) const;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }

private:
	bool Free() const;
	APlayerController* Player() const;
	void TakeMouse(const TSharedRef<SWidget>& For);
	void GiveMouse();
	void OnHud(AHUD* Hud, UCanvas* Canvas);

	struct FNotice { FText Line; double Since; };
	TArray<FNotice> Notices;
	TSharedPtr<IInputProcessor> Input;
	TSharedPtr<DHUi::SDHWatch> Watch;
	TSharedPtr<DHUi::SDHControls> Controls;
	TSharedPtr<SWidget> Other;
	TMap<FString, TSharedPtr<FSlateBrush>> Brushes;
	UPROPERTY() TArray<TObjectPtr<UTexture2D>> Kept;
	FDelegateHandle HudHandle, NoticeHandle;
	int32 LastPage = 1;
	float HealthThen = 0.f;
	double Closed = -10.0;
	bool bTold = false;
};
