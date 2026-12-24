// What is heard in the rooms of the airship and in the houses of its station: the engines, the kitchen, the listeners' sounders, a clock, a
// gramophone. Which loop belongs where, how loud and how far it carries stands in ship_sounds.json (written by plan.py). One component for the
// ship and one for the station; only the few nearest ones play, and through a wall or a floor they are duller and fainter.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DHShipSounds.generated.h"

class UAudioComponent;

UCLASS(ClassGroup = (DragonsHeaven))
class MYPROJECT_API UDHShipSounds : public UActorComponent
{
	GENERATED_BODY()

public:
	UDHShipSounds();
	/** Reads its share of the list; again, and it begins anew. */
	void Build(bool bStation);
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	UFUNCTION(BlueprintPure, Category = "DH|Ship") FString Report() const;

	/** How many may play at once. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound") int32 Most = 4;

private:
	struct FHeard
	{
		FName Room;
		FString Loop;
		FVector At = FVector::ZeroVector;
		float Power = 1.f, Pitch = 1.f, Far = 2000.f, Now = 0.f, Want = 0.f, Dull = 1.f;
		int32 Voice = INDEX_NONE;
	};
	void Start(FHeard& H);
	void Stop(FHeard& H);

	TArray<FHeard> All;
	UPROPERTY(Transient) TArray<TObjectPtr<UAudioComponent>> Voices;
	float SinceLook = 1.f;
	bool bIsStation = false;
};
