// What the use key does. Whoever has something to be used says so here, once, and need not listen for the key, measure how near she is or
// write the line on the screen. The key goes to machines first (UDHMechSubsystem), then to missions, the clothes shop, everything that is
// registered here, people, and last to sitting down (UDHRestComponent). See SYSTEM_ARCHITECTURE.md.

#pragma once

#include "CoreMinimal.h"
#include "DHFurniture.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHInteract.generated.h"

class ADHAvocet;
class AHUD;
class UCanvas;

/** One thing the use key can do. */
struct FDHUse
{
	/** Where one stands to use it, or where it is; world cm, at the height of the floor. */
	FVector At = FVector::ZeroVector;
	/** How far off her feet may be, cm: over the ground, and up or down. */
	float Reach = 190.f, Height = 130.f;
	/** How much she has to look towards it: -1 from any side, 0.5 about a third of a circle, 0.8 straight at it. */
	float Facing = -1.f;
	/** Of several in reach the highest goes first, and among equals the nearest. */
	int32 Rank = 0;
	/** The quiet line low on the screen, and a word about it. Left empty nothing is written: that is the rule for furniture. */
	FText What, About;
	/** True when the key was used. */
	TFunction<bool()> Do;
	/** It only tells her something, why not here for one: the line is written without the key. */
	bool bTells = false;
};

/** A seat as it stands in the world now. */
struct FDHSeatFound
{
	/** What it belongs to, and which of its seats it is. */
	TWeakObjectPtr<AActor> Piece;
	int32 Index = -1;
	/** What carries it, when that can move while she sits. */
	TWeakObjectPtr<USceneComponent> Base;
	FVector At = FVector::ZeroVector;
	float Yaw = 0.f, Height = 46.f;
	/** Beds: from where one lies to the long side on the right of somebody lying there (0) and on the left (1), and how long it is. */
	float Side[2] = {50.f, 50.f}, Long = 200.f;
	EDHSeatKind Kind = EDHSeatKind::Sit;
	EDHFurnitureUse Use = EDHFurnitureUse::None;
};

UCLASS()
class MYPROJECT_API UDHInteractSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	using FSource = TFunction<void(const ADHAvocet& Her, const FVector& Feet, TArray<FDHUse>& Out)>;
	/** What a piece of furniture is for, beyond sitting. Her: she has gone to it already when it has a seat. */
	using FPurpose = TFunction<bool(AActor* Piece, ADHAvocet& Her)>;

	static UDHInteractSubsystem* Get(const UObject* Context);

	/** Something that stays where it is. Several calls with one owner add up. */
	void Offer(const UObject* Owner, const FDHUse& Use);
	/** Something that changes: asked ten times a second while she is on foot, and once more when the key is pressed. Keep it cheap. */
	void Ask(const UObject* Owner, FSource Source);
	/** Furniture: its seats, in its own measures, and what it is for (Desk, Bed, Storage, or none). It may be moved about afterwards. */
	void AddPiece(AActor* Piece, const TArray<FDHSeatDef>& Seats, EDHFurnitureUse Use = EDHFurnitureUse::None);
	/** The same for a piece of a home, from its own row. */
	void AddPiece(ADHFurniture* Piece);
	/** Takes back everything this owner or piece has said. A thing that is destroyed is forgotten by itself. */
	void Forget(const UObject* Owner);
	/** What happens at every piece with this purpose. Desk, Bed and Storage are there already; a second call takes the place of the first. */
	void SetPurpose(EDHFurnitureUse Use, FPurpose Do);

	/** Free seats near a point, those of the tram included. */
	void FindSeats(const FVector& Feet, float Reach, TArray<FDHSeatFound>& Out) const;

	/** Asked by UDHMechSubsystem. */
	bool HandleUseKey();
	/** While she arranges furniture nothing here answers and no line is written. */
	void Mute(bool bOn) { bMuted = bOn; }
	bool IsMuted() const { return bMuted; }
	/** The key has something to do here just now, so nobody else offers it: the crowd keeps its own line back. */
	bool HoldsKey() const { return bHolds; }

	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHInteractSubsystem, STATGROUP_Tickables); }
	/** For tests: what is known here, and what the key would do now. */
	UFUNCTION(BlueprintCallable, Category = "DH|Interact") FString Report() const;
	/** For tests: as if the key had been pressed. */
	UFUNCTION(BlueprintCallable, Category = "DH|Interact") bool Press() { return HandleUseKey(); }
	/** For tests: a piece of furniture out of furniture.json, put down anywhere. */
	UFUNCTION(BlueprintCallable, Category = "DH|Interact") AActor* TestPiece(FName Id, FVector At, float Yaw);

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }

private:
	struct FFixed { TWeakObjectPtr<const UObject> Owner; FDHUse Use; };
	struct FAsked { TWeakObjectPtr<const UObject> Owner; FSource Source; };
	struct FPiece { TWeakObjectPtr<AActor> Actor; TArray<FDHSeatDef> Seats; EDHFurnitureUse Use; };
	struct FSeen { TWeakObjectPtr<AActor> Piece; EDHFurnitureUse Use = EDHFurnitureUse::None; FDHSeatFound Seat; bool bSeat = false; };

	ADHAvocet* Her() const;
	bool Best(FDHUse& Out) const;
	/** The piece of furniture she turns to, when it is for something, or a seat that lies nearer than whoever could be spoken to. */
	bool BestPiece(const ADHAvocet& A, const FVector& Feet, FSeen& Out) const;
	void SeatsOf(const FPiece& P, const FVector& Feet, float Reach, TArray<FDHSeatFound>& Out) const;
	bool UsePiece(const FSeen& Seen, ADHAvocet& A);
	void OnHud(AHUD* Hud, UCanvas* Canvas);

	TArray<FFixed> Fixed;
	TArray<FAsked> Asked;
	TArray<FPiece> Pieces;
	TMap<EDHFurnitureUse, FPurpose> Purposes;
	/** She is on her way to it, and does there what it is for. */
	FSeen Going;
	FText What, About;
	float Since = 0.f;
	bool bMuted = false, bHolds = false, bTells = false;
	FDelegateHandle HudHandle;
};
