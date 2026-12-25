// Ways only she takes: shafts behind the walls, and ladders. A net of shafts is a few points with lines between them and two to four openings
// into rooms; she crawls along the lines wherever the keys say, and lies where a line ends at an opening looking out through its bars. Some
// openings are bolted and can be opened only from inside. While she is in there nobody sees her, but she can be heard.
// A ladder goes from one floor to another. She steps off it wherever there is ground beside its end.
// What the shafts, bars and rungs look like is no business of this file. Everything stands in the measures of whatever carries it.

#pragma once

#include "CoreMinimal.h"
#include "DHStealth.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHVents.generated.h"

class ADHAvocet;
class UPointLightComponent;

/** All in the measures of the carrier, cm. */
struct FDHVentOpening
{
	/** The point of the net it belongs to; the middle of the bars in the wall; the floor before it; and which way it looks into the room. */
	int32 Point = 0;
	FVector Wall = FVector::ZeroVector, Floor = FVector::ZeroVector, Out = FVector::ForwardVector;
	bool bBolted = false;
};

struct FDHVentNet
{
	FName Id;
	TWeakObjectPtr<USceneComponent> Carrier;
	/** Middle of the shaft. */
	TArray<FVector> Points;
	TArray<FIntPoint> Lines;
	TArray<FDHVentOpening> Openings;
	/** From the middle down to the floor of the shaft. */
	float Low = 50.f;
};

struct FDHLadder
{
	FName Id;
	TWeakObjectPtr<USceneComponent> Carrier;
	/** Where her feet are when she begins to climb, how high the upper floor is above that, and which way she faces on it. */
	FVector Foot = FVector::ZeroVector;
	float High = 300.f, Yaw = 0.f;
	/** Floors on the way at which she can get on and off, above Foot in cm. */
	TArray<float> Stops;
	/** A hatch across it that is shut as long as this lock is: nobody gets past it, from below or from above. HatchAt: how high above Foot it
	 *  lies; 0 for a ladder that cannot be used at all before. */
	FName Lock;
	float HatchAt = 0.f;
};

USTRUCT()
struct FDHVentsPage
{
	GENERATED_BODY()

	/** Openings she has unbolted, as net.number. */
	UPROPERTY() TArray<FName> Loose;
	/** The net she lies in, none when she is not in one, and where. */
	UPROPERTY() FName Net;
	UPROPERTY() int32 Line = 0;
	UPROPERTY() float Along = 0.f;
};

UCLASS()
class MYPROJECT_API UDHVentSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	static UDHVentSubsystem* Get(const UObject* Context);
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;

	void AddNet(const FDHVentNet& Net);
	void AddLadder(const FDHLadder& Ladder);
	/** Takes away all that belongs to this carrier. */
	void Clear(USceneComponent* Carrier);

	/** Puts her in with the way she climbs in, from wherever she stands: for a scene. bNow: she lies in it already. */
	UFUNCTION(BlueprintCallable, Category = "DH|Vents") bool PutIn(FName Net, int32 Opening, bool bNow = false);
	/** From inside nobody gets out at this opening, and the line on the screen says why instead of offering it. She can still look out there, and
	 *  whoever stands in the room can get in. Not saved, and forgotten with the net: whoever wants it asks for it again after that. */
	void Bar(FName Net, int32 Opening, const FText& What, const FText& About = FText());
	void Unbar(FName Net, int32 Opening);
	UFUNCTION(BlueprintPure, Category = "DH|Vents") bool IsBarred(FName Id, int32 Number) const { return Barred.Contains(Key(Id, Number)); }
	/** While she lies in a shaft: she and the view look along it towards this opening of the same net. */
	UFUNCTION(BlueprintCallable, Category = "DH|Vents") bool Face(int32 Opening);
	UFUNCTION(BlueprintPure, Category = "DH|Vents") bool IsInside() const { return Phase != EPhase::None && Phase != EPhase::Climb; }
	UFUNCTION(BlueprintPure, Category = "DH|Vents") bool IsClimbing() const { return Phase == EPhase::Climb; }
	/** The net she is in, or none. */
	UFUNCTION(BlueprintPure, Category = "DH|Vents") FName Where() const;
	/** Raised when she is right in, and when she stands in a room again. */
	DECLARE_MULTICAST_DELEGATE_OneParam(FOnInside, bool);
	FOnInside OnInside;
	/** Bars swing open, or are shut again behind her: for whoever has their mesh. */
	DECLARE_MULTICAST_DELEGATE_ThreeParams(FOnBars, FName /*Net*/, int32 /*Opening*/, bool /*bOpen*/);
	FOnBars OnBars;

	/** Called by UDHSneakComponent once a frame while she is in a shaft or on a ladder, before the view is set. */
	void Lead(ADHAvocet& Her, float DeltaSeconds);

	UFUNCTION(BlueprintPure, Category = "DH|Vents") FString Report() const;
	/** For tests: three points and two openings in the open, the first of them there; or a ladder. */
	UFUNCTION(BlueprintCallable, Category = "DH|Vents") void TestNet(FName Id, FVector Floor, FVector Out);
	UFUNCTION(BlueprintCallable, Category = "DH|Vents") void TestLadder(FName Id, FVector Foot, float Yaw, float High);

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }

private:
	enum class EPhase : uint8 { None, In, Crawl, Out, Climb };
	void Offers(const ADHAvocet& A, const FVector& Feet, TArray<struct FDHUse>& Out);
	const FDHVentNet* Net() const { return Nets.IsValidIndex(Now) ? &Nets[Now] : nullptr; }
	static FName Key(FName Id, int32 I) { return FName(*FString::Printf(TEXT("%s.%d"), *Id.ToString(), I)); }
	static FName Key(const FDHVentNet& N, int32 I) { return Key(N.Id, I); }
	bool Shut(const FDHVentNet& N, int32 I) const { return N.Openings[I].bBolted && !Loose.Contains(Key(N, I)); }
	/** The opening at the end of the line she lies at, or none. */
	int32 OpeningHere() const;
	FVector Local() const;
	void Crawl(ADHAvocet& A, float Dt);
	void Climb(ADHAvocet& A, float Dt);
	/** On along another line, when the one she is on ends here. */
	bool Turn(const FVector& Wish);
	/** Which way there is from here that comes nearest to where the keys mean; for the key forward there always is one. */
	FVector Heading(const FVector& Wish, bool bForward) const;
	/** The view comes round behind her while she crawls, unless somebody holds it. */
	void Follow(ADHAvocet& A, float Dt);
	bool ClimbOut();
	/** At: the floor she gets on from, above the foot of the ladder. */
	bool StartClimb(int32 I, float At);
	/** How high she can get now: less than the whole while a hatch is shut. */
	float Most(const FDHLadder& L) const;
	/** Off it onto the floor at this height, if there is one to stand on. */
	bool GetOff(ADHAvocet& A, float At);
	/** Ground beside the end of a ladder. */
	bool StepOff(const FDHLadder& L, float At, FVector& Out) const;
	void Put(ADHAvocet& A, const FVector& Feet, float Yaw) const;
	void Lamp(ADHAvocet* A);
	void Done(ADHAvocet& A);

	TArray<FDHVentNet> Nets;
	TArray<FDHLadder> Ladders;
	TSet<FName> Loose;
	/** Openings that are held shut, and the two texts that say why. */
	TMap<FName, TPair<FText, FText>> Barred;
	EPhase Phase = EPhase::None;
	int32 Now = INDEX_NONE, Line = 0, Opening = INDEX_NONE;
	/** Along the line in cm; which way she faces, in the carrier's measures; how long she has been in this phase; how fast she goes. */
	float Along = 0.f, Yaw = 0.f, Clock = 0.f, Pace = 0.f, SinceStep = 0.f, Peek = 0.f, ViewYaw = 0.f, SinceMouse = 0.f;
	FVector From = FVector::ZeroVector;
	float FromYaw = 0.f;
	/** From a saved game: where she lay. */
	TOptional<FDHVentsPage> Owed;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> Glow;
};
