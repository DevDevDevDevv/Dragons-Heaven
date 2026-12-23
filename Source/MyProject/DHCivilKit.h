// The wardrobe of the city: every head, hairstyle and piece of clothing, the clips they move with, and the lines they speak.
// Dress() puts a person together from it: the same seed always gives the same person.
// Filled by Content/Python/dh_people.py from ArtCollection/Characters/Civilians.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "DHCityData.h"
#include "DHCivilKit.generated.h"

class UAnimSequence;
class UAnimSequenceTransformProviderData;
class USkeletalMesh;

/** The clips, in the order dh_people.py files them. */
UENUM()
enum class EDHCivilClip : uint8
{
	IdleA, IdleB, IdleC, IdleOld, TalkA, TalkB, Listen, SitA, SitTalk, SitEat, Sell, Buy, Bench, Crank, Guard, Wave, Look, Startle, WalkF, WalkM, WalkOld, Carry, Flee, Num
};

UENUM(BlueprintType)
enum class EDHCivilJob : uint8 { Citizen, Merchant, Worker, Guard, Porter };

/** What a line is about. Quests and longer stories can add topics of their own at the end. */
UENUM(BlueprintType)
enum class EDHTalkTopic : uint8 { Greeting, Farewell, City, Work, News, Busy, Afraid, Answer };

USTRUCT(BlueprintType)
struct FDHCivilPiece
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Civilians") FName Name;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Civilians") TObjectPtr<USkeletalMesh> Mesh;
	/** Plays the clips for a crowd wearing this piece, on the graphics card. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Civilians") TObjectPtr<UAnimSequenceTransformProviderData> Crowd;
};

/** Which people something is meant for. Empty lists mean anybody, anywhere. */
USTRUCT(BlueprintType)
struct FDHTalkWho
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Talk") TArray<EDHCivilJob> Jobs;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Talk") TArray<EDHQuarter> Quarters;
	/** For merchants: only those who sell this; -1: any. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Talk") int32 Goods = -1;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Talk") bool bOldOnly = false;
	/** Only on the tram, or waiting for it; only at a table or on a bench; only someone the player has talked to before. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Talk") bool bRiding = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Talk") bool bSeated = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Talk") bool bAgain = false;
};

/** One line of talk, and who may say it. In the text {stop} is the nearest tram stop, {way} where it lies, {due} when the next tram comes, {name} the speaker. */
USTRUCT(BlueprintType)
struct FDHTalkLine : public FDHTalkWho
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Talk") EDHTalkTopic Topic = EDHTalkTopic::Greeting;
	/** For answers: the question they belong to. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Talk") FName Ask;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Talk") FText Text;
};

/** Something the player can say or ask, and to whom. */
USTRUCT(BlueprintType)
struct FDHTalkAsk : public FDHTalkWho
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Talk") FName Name;
	/** Only once this other question has been answered. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Talk") FName After;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Talk") FText Text;
};

/** A finished person: which pieces, which colours, how tall. */
struct FDHCivilLook
{
	static constexpr int32 MaxPieces = 7;
	static constexpr int32 NumData = 11;
	int32 Piece[MaxPieces] = {-1, -1, -1, -1, -1, -1, -1};
	int32 Num = 0;
	/** What the material reads: eight dyes, the eyes, the pattern of the cloth, a number of their own. */
	float Data[NumData] = {};
	FVector Scale = FVector::OneVector;
	FString Name;
	bool bFemale = true, bOld = false;
	/** To tell whether two people could be mistaken for each other. */
	uint8 Face = 0, Hair = 0, Top = 0, Dye = 0;

	bool LooksLike(const FDHCivilLook& O) const { return (Top == O.Top && Dye == O.Dye) || (Face == O.Face && Hair == O.Hair) || (Hair == O.Hair && Top == O.Top); }
};

UCLASS(BlueprintType)
class MYPROJECT_API UDHCivilKit : public UDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Civilians") TArray<FDHCivilPiece> Pieces;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Civilians") TArray<TObjectPtr<UAnimSequence>> Clips;
	/** How fast the ground passes under each clip, cm per second; 0 for clips that stand. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Civilians") TArray<float> Speeds;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Civilians") TArray<FString> WomenNames;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Civilians") TArray<FString> MenNames;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Civilians") TArray<FString> FamilyNames;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Talk") TArray<FDHTalkLine> Lines;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Talk") TArray<FDHTalkAsk> Asks;

	void Dress(int32 Seed, EDHCivilJob Job, EDHQuarter Quarter, int32 Goods, FDHCivilLook& Out) const;
	float Length(EDHCivilClip Clip) const;
	float Speed(EDHCivilClip Clip) const { return Speeds.IsValidIndex(int32(Clip)) ? Speeds[int32(Clip)] : 0.f; }
	int32 Find(FName Name) const;

private:
	mutable TMap<FName, int32> Index;
};
