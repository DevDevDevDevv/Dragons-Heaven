// The scene in the archive of the airship: she lies in the shaft, two officers find the case empty and send the ship home. Words, seconds and cues are
// those of airship.json ("talk"."scene"); here is who stands where, and what the camera sees. All places are in the ship's space, so the scene
// plays the same wherever the ship is. The two men belong to the mission (Agent 4), the shaft to UDHVentSubsystem (Agent 5).

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHShipScene.generated.h"

class ACameraActor;
class ADHAirship;
class ADHFighter;
class APlayerController;
class SWidget;
class UAnimSequence;
class UAudioComponent;

UCLASS()
class MYPROJECT_API UDHShipScene : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHShipScene, STATGROUP_Tickables); }
	static UDHShipScene* Get(const UObject* Context);
	/** The camera is not hers just now: nothing else is drawn on the screen (UDHTitleSubsystem::Covers). */
	static bool IsPlaying(const UWorld* World);

	/** Begins. Both men should stand before the door of the archive or in the anteroom; nobody else in the archive. False without a ship or without them. */
	bool Play(ADHFighter* Colonel, ADHFighter* Captain);
	/** Straight to the darkness at its end. */
	void Skip();

	/** The picture is black and stays so for this one moment: turn the ship round, take the two men away, set everybody to where they are to be. */
	FSimpleMulticastDelegate OnBlack;
	/** It is light again and she has her own view and hands. */
	FSimpleMulticastDelegate OnSceneOver;

	FString Report() const;

private:
	enum class EPart : uint8 { None, In, Talk, Out, Black, Light };
	struct FLine { FName Who, Cue; FString Text; float Secs = 3.f; };
	struct FShot
	{
		/** Where the camera stands and what it looks at, at the beginning and at the end, metres in the ship. */
		FVector From, Sees, FromTo, SeesTo;
		float Fov = 45.f;
	};
	struct FMan
	{
		TWeakObjectPtr<ADHFighter> Who;
		FString Name;
		FVector To = FVector::ZeroVector;
		float Speed = 150.f, Yaw = 0.f;
		bool bGoes = false;
		TArray<FVector> Way;
	};
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }
	bool Read();
	void Begin(int32 LineAt);
	void Cut(FName Shot, float Over);
	void Send(FMan& M, std::initializer_list<FVector> Way, float Yaw, float Speed = 150.f);
	void Move(FMan& M, float DeltaTime);
	void Look(float DeltaTime);
	void Finish();
	/** The mouth of whoever speaks. */
	void Mouths(float DeltaTime);
	APlayerController* Player() const;
	void Fade(float A, float B, float Over) const;
	void Murmur(const FMan* M, float Secs);

	TArray<FLine> Lines;
	TMap<FName, FShot> Shots;
	FMan Colonel, Captain;
	EPart Part = EPart::None;
	int32 At = INDEX_NONE;
	float InPart = 0.f, InLine = 0.f, InShot = 0.f, ShotLasts = 3.f, SkipHeld = 0.f, SinceKey = 100.f;
	bool bSecond = false;
	FShot Now;
	TWeakObjectPtr<ADHAirship> Ship;
	UPROPERTY(Transient) TObjectPtr<ACameraActor> View;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> Voice;
	TSharedPtr<SWidget> Bars;
};
