#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "DHCombatTypes.h"
#include "DHMoveSet.generated.h"

class UAnimSequence;

/**
 * One thing a body can do in a fight: a blow, a dodge, being thrown back, a stance. The clip is drawn in place; everything the
 * clip cannot say is written beside it here. The numbers come from the tool that draws the clips (ArtCollection/Tools/av_fight.py)
 * and are filled in by Content/Python/dh_fight.py, so a clip that is redrawn brings its own timing with it.
 */
USTRUCT(BlueprintType)
struct FDHMove
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move") FName Name;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move") TObjectPtr<UAnimSequence> Clip;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move") float Length = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move") bool bLoop = false;

	/** Where the body has got to at each sample: cm ahead and cm to its right of where the clip was at its first frame. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Travel") TArray<FVector2D> Travel;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Travel") float TravelRate = 60.f;
	/** For a stepping loop: the ground speed at which its feet stand still, in cm per second. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Travel") float Speed = 0.f;

	/** Seconds between which the blow can land. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Timing") float HitStart = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Timing") float HitEnd = 0.f;
	/** From here the next blow of a chain may begin. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Timing") float Chain = 0.f;
	/** From here anything may begin: the rest of the clip is only coming back to the stance. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Timing") float Free = 0.f;
	/** Seconds between which nothing can touch the one who dodges. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Timing") float SafeStart = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Timing") float SafeEnd = 0.f;

	/** The bone that strikes, how far ahead of the body it gets at full reach and how high, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blow") FName Limb;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blow") float Reach = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blow") float Height = 0.f;
	/** What strikes (Fist, Palm, Elbow, Knee, Foot, Shoulder, Shaft, Point, Blade, Butt); none leaves it to the limb. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blow") FName Tool;
	/** How far apart the two may stand, middle to middle, for this blow to be the right one, cm; 0 and 0 for any. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blow") float Near = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blow") float Far = 0.f;
	/** Where the knuckles or the sole are while the blow can land: in the mesh's space, one for each sample of Travel, from HitStart on. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blow") TArray<FVector> Path;
	/** A blow with a tool: Path is the point of the tool that strikes, Path2 a point further down its shaft, and everything between the
	 *  two lands as well. Radius is half the thickness of what strikes, in cm; 0 leaves it to the limb. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blow") TArray<FVector> Path2;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blow") float Radius = 0.f;
	/** For a finishing blow: the second at which whoever it is done to dies. Such a move is not judged by where it passes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blow") float Kill = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blow") float Damage = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blow") EDHHitKind Kind = EDHHitKind::Light;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blow") float Stagger = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blow") float Push = 0.f;
	/** Seconds both bodies hang still when the blow lands, and how hard the camera is jolted. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blow") float HitStop = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blow") float Shake = 0.f;
	/** What it does to whoever it lands on from the front: Head, Gut, Up, Spin_L, Spin_R, or none for a push the way it travels. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blow") FName React;
	/** The blow that follows this one when the same button is pressed again in time. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Blow") FName Next;

	/** A clip that is played over the rest of the body rather than instead of it takes the figure from this bone down: an arm, or
	 *  everything above the hips. None is the whole body. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move") FName Branch;
	/** Moments of the clip that mean something to whoever plays it, in seconds: when the hand has the weapon, when a barrel drops. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move") TMap<FName, float> Marks;

	float Mark(FName Moment, float Otherwise = 0.f) const
	{
		const float* V = Marks.Find(Moment);
		return V ? *V : Otherwise;
	}

	bool Strikes() const { return HitEnd > HitStart && !Limb.IsNone() && Kill <= 0.f; }
	bool HasTool() const { return Path2.Num() > 0 && Path2.Num() == Path.Num(); }
	FVector2D TravelAt(float Seconds) const
	{
		if (Travel.Num() < 2)
		{
			return FVector2D::ZeroVector;
		}
		const float F = FMath::Clamp(Seconds * TravelRate, 0.f, static_cast<float>(Travel.Num() - 1));
		const int32 I = FMath::Min(FMath::FloorToInt(F), Travel.Num() - 2);
		return FMath::Lerp(Travel[I], Travel[I + 1], F - I);
	}
	static FVector Along(const TArray<FVector>& Path, float F)
	{
		if (Path.Num() < 2)
		{
			return Path.Num() ? Path[0] : FVector::ZeroVector;
		}
		F = FMath::Clamp(F, 0.f, static_cast<float>(Path.Num() - 1));
		const int32 I = FMath::Min(FMath::FloorToInt(F), Path.Num() - 2);
		return FMath::Lerp(Path[I], Path[I + 1], F - I);
	}
	/** Share 0 is the striking point, 1 the point down the shaft. */
	FVector PathAt(float Seconds, float Share = 0.f) const
	{
		const float F = (Seconds - HitStart) * TravelRate;
		return Share > 0.f && HasTool() ? FMath::Lerp(Along(Path, F), Along(Path2, F), Share) : Along(Path, F);
	}
};

/** Everything one kind of body can do in a fight. The Avocet's set serves everyone built on her skeleton. */
UCLASS(BlueprintType)
class MYPROJECT_API UDHMoveSet : public UDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Moves") TArray<FDHMove> Moves;

	const FDHMove* Find(FName Name) const
	{
		return Moves.FindByPredicate([Name](const FDHMove& M) { return M.Name == Name; });
	}
	/** The move as it is done with a weapon whose moves carry Prefix, or the plain one where the weapon has none of its own. */
	const FDHMove* Find(FName Name, FName Prefix) const
	{
		if (!Prefix.IsNone())
		{
			if (const FDHMove* M = Find(FName(*(Prefix.ToString() + Name.ToString()))))
			{
				return M;
			}
		}
		return Find(Name);
	}
};
