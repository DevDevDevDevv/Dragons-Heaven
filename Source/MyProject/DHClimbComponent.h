// Up onto things. When she has jumped at something and will not clear it, her hands find the edge and she pulls herself up: from hanging, or with
// a hand on top and over when it is low. Not every wall is climbed: only an edge she can reach, with a floor behind it that carries her and room to
// stand. What is climbed may be on the move, a ship under way for one. A component with the tag DHNoClimb is left alone.
// The clips and the paths are drawn in ArtCollection/Tools/av_moves.py; UDHSneakComponent shows them (EDHSneak::Ledge) and calls Lead.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DHStealth.h"
#include "DHClimbComponent.generated.h"

class ADHAvocet;

UCLASS(ClassGroup = (DragonsHeaven), meta = (BlueprintSpawnableComponent))
class MYPROJECT_API UDHClimbComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UDHClimbComponent();

	/** Edges this far above her feet are caught, cm, at the moment she catches them: the jump comes on top of it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Climb") float Lowest = 14.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Climb") float Highest = 178.f;
	/** How far off the wall may be, from the front of her, cm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Climb") float Arm = 30.f;

	/** Every frame she is in the air with the keys pressed that way. True when she has caught hold of something. */
	bool Try(const FVector& Way);
	/** Moves her on her way up; false when she is there. Share: how much of the clip is over. */
	bool Lead(float DeltaTime, FName& Clip, float& Share);
	/** She is up, or was struck off. */
	void Done();
	UFUNCTION(BlueprintPure, Category = "Climb") bool IsClimbing() const { return Kind != 0; }
	UFUNCTION(BlueprintPure, Category = "Climb") FString Report() const;

private:
	struct FEdge
	{
		TWeakObjectPtr<USceneComponent> On;
		/** The edge itself, and the way in over it. */
		FVector At = FVector::ZeroVector, In = FVector::ForwardVector;
		float High = 0.f, Deep = 1.f;
	};
	bool Look(const FVector& Way, FEdge& Out) const;
	ADHAvocet* Her() const;

	FDHSpot Edge, From;
	/** 0 not at all, 1 pulling up, 2 over. */
	int32 Kind = 0;
	int32 Weapon = INDEX_NONE;
	float Clock = 0.f, Since = 0.f, Deep = 1.f, Last = -10.f;
	mutable FString Why;
};
