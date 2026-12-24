// What is written down about a story that is being played: where it has got to, what has happened, and a page from everybody who has
// something to set up again. Two moments are kept: the present one, and the last one the player may fall back to.

#pragma once

#include "CoreMinimal.h"
#include "StructUtils/InstancedStruct.h"
#include "DHStoryNotes.generated.h"

/** One moment of a story. */
USTRUCT()
struct FDHStoryNotes
{
	GENERATED_BODY()

	UPROPERTY() FName State;
	UPROPERTY() TArray<FName> Facts;
	/** Seconds that are left, for a state with a clock of its own. */
	UPROPERTY() float Left = 0.f;
	/** Where she is: in the measures of a space somebody has lent, a ship say, or of the world. */
	UPROPERTY() bool bPlace = false;
	UPROPERTY() FName Space;
	UPROPERTY() FVector At = FVector::ZeroVector;
	UPROPERTY() float Yaw = 0.f;
	/** The machine of hers she was sitting in. */
	UPROPERTY() FName Machine;
	/** The pages of everybody else, by the names they gave. */
	UPROPERTY() TMap<FName, FInstancedStruct> Kept;
};

USTRUCT()
struct FDHStoryRecord
{
	GENERATED_BODY()

	UPROPERTY() FName Story;
	UPROPERTY() FDHStoryNotes Now;
	UPROPERTY() FDHStoryNotes Back;
};
