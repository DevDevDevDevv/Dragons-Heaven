// What speed looks like. Everything here follows the real velocity of the machine, never a key: a machine that is still fast after its boost
// has ended still looks fast. There is no blur anywhere in it.
// - FDHFeel: Content/DragonsHeaven/Data/feel.json holds the numbers of how things move and how the view answers; dh.FeelReload reads it again.
// - FDHSpeedRide: the view that widens, falls back, sinks and leans with speed, push and turn, on springs that never swing past their rest.
// - UDHSpeedSense: grains of sand that hang in the air and are drawn out along the way as they go by.
#pragma once

#include "CoreMinimal.h"
#include "DHGaitComponent.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHSpeedSense.generated.h"

/** How the view answers to the motion of a machine. */
USTRUCT(BlueprintType)
struct FDHSpeedLook
{
	GENERATED_BODY()

	/** Degrees the view is wider at full speed, and how late on the way there it comes: 1 is even, 2 mostly near the top. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Speed") float Widen = 11.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Speed") float Late = 1.3f;
	/** Degrees more while it pushes with all it has, and as many less while it brakes as hard. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Speed") float WidenPush = 3.f;
	/** The acceleration that counts as all it has, in cm/s2. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Speed") float FullPush = 5000.f;
	/** Cm the machine runs ahead of the view under full push; braking it comes nearer by the second number. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Speed") float Trail = 170.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Speed") float Gather = 110.f;
	/** Share of the arm the view stands further back at full speed, and cm it is lower. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Speed") float Behind = 0.06f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Speed") float Lower = 40.f;
	/** Degrees the view leans into a full turn at full speed. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Speed") float Lean = 3.f;
	/** How quickly all of it follows. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Speed") float Quick = 5.f;
};

/** The state of such a view. */
struct MYPROJECT_API FDHSpeedRide
{
	FDHSpring Wide, Back, Low, Roll;
	/** Speed as a share of full speed, push along the way in cm/s2, turn from -1 (left) to 1. */
	void Step(const FDHSpeedLook& L, float Share, float Push, float Turn, float DeltaTime);
	/** Something has gone by closely on that side: the view gives way by a hair. */
	void Nudge(float Side, float Strength) { Roll.V -= Side * Strength; }
	void Clear() { Wide = Back = Low = Roll = FDHSpring(); }

private:
	float Smooth = 0.f;
};

struct MYPROJECT_API FDHFeel
{
	/** Gives an actor its numbers from feel.json: for each of its classes, from the oldest to its own, the section of that name, and for its
	 *  components "Class.Component". What the file does not name stays as it is. Called again for everything alive after dh.FeelReload. */
	static void Apply(AActor* Who);
	/** A number of the section "Air". */
	static float Air(const TCHAR* Name, float Else);
	static void Read();
};

UCLASS()
class MYPROJECT_API UDHSpeedSense : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool DoesSupportWorldType(const EWorldType::Type Type) const override { return Type == EWorldType::Game || Type == EWorldType::PIE; }
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHSpeedSense, STATGROUP_Tickables); }
	/** What the player's machine does, in words, for tests. */
	UFUNCTION(BlueprintPure, Category = "DH|Speed") FString Report() const;

private:
	struct FGrain
	{
		FVector P = FVector::ZeroVector;
		float Thick = 1.f, Seed = 0.f, Age = 0.f;
	};
	void Place(FGrain& G, const FVector& Eye, const FVector& Way, float Floor, bool bAnywhere) const;
	void Hide();
	/** Something stood close beside the player's machine as it went by. */
	void Passed(const FVector& At, float Closeness, float Side);

	TArray<FGrain> Grains;
	TArray<FTransform> Where;
	UPROPERTY(Transient) TObjectPtr<AActor> Holder;
	UPROPERTY(Transient) TObjectPtr<class UInstancedStaticMeshComponent> Drawn;
	UPROPERTY(Transient) TObjectPtr<class UMaterialInstanceDynamic> Paint;
	float Shown = 0.f, Share = 0.f, Pace = 0.f;
	bool bTried = false, bListens = false;
};
