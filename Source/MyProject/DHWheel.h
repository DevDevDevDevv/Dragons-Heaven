// The weapon wheel: a small paper dial at the side of the screen that comes out when the mouse wheel is turned. It keeps no list of
// its own. Every time it comes out it reads what hangs on her in UDHArmsComponent, how much is loaded in UDHGunComponent, and whether
// she keeps Dragon's Fire; pressing the wheel asks for the weapon that is marked, exactly as a number key would.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHWheel.generated.h"

class ADHAvocet;
class APlayerController;
class SWidget;
struct FSlateBrush;
enum class EDHArmKind : uint8;

struct FDHWheelEntry
{
	/** Its slot among what she carries; Hands and Dragon stand for themselves. */
	int32 Slot = 0;
	int32 Kind = 0;
	FText Name, KindName, Line;
	const FSlateBrush* Icon = nullptr;
	/** Shots loaded and in the pouch; -1 for what is not loaded. */
	int32 Loaded = -1, Spare = 0;
	bool bInHand = false;
};

UCLASS()
class MYPROJECT_API UDHWheelSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static constexpr int32 Hands = -1;
	static constexpr int32 Dragon = 100;

	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHWheelSubsystem, STATGROUP_Tickables); }
	static UDHWheelSubsystem* Get(const UObject* Context);

	/** Called every frame by whoever drives her: on foot, or in the saddle, where only firearms are of use. */
	void Listen(APlayerController* Player, ADHAvocet* Who, bool bSaddle);

	/** Brings the wheel out and moves the mark on by so many. */
	UFUNCTION(BlueprintCallable, Category = "DH|Wheel") void Turn(int32 Step);
	/** Takes what is marked in hand. With the wheel put away it only brings it out. */
	UFUNCTION(BlueprintCallable, Category = "DH|Wheel") void Take();
	UFUNCTION(BlueprintPure, Category = "DH|Wheel") bool IsUp() const { return bUp; }
	/** For tests: what is marked, and everything on the wheel in one line. */
	UFUNCTION(BlueprintCallable, Category = "DH|Wheel") FString Report() const;

	const TArray<FDHWheelEntry>& GetEntries() const { return Entries; }
	int32 GetMarked() const { return Marked; }
	/** Where the mark is drawn: it slides from one to the next. */
	float GetSlide() const { return Slide; }
	/** 0 put away, 1 out. */
	float GetShow() const { return Show; }
	/** Falls from 1 after something was taken. */
	float GetFlash() const { return Flash; }

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }

private:
	void Read();
	void Away();

	TWeakObjectPtr<ADHAvocet> Who;
	TArray<FDHWheelEntry> Entries;
	TSharedPtr<SWidget> Face;
	int32 Marked = 0;
	float Slide = 0.f, Show = 0.f, Flash = 0.f, Left = 0.f, Heard = 10.f;
	bool bUp = false, bRiding = false;
};
