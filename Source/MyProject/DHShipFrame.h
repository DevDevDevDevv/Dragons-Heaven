// What ship and station consist of for whoever bumps into it: the boxes of the plan as one body for each deck, doors that slide away before
// people, locked ones that do not, and lifts. What one sees comes from the list of meshes in ship_inside.json, one for each room, passage,
// stair house and vent, fetched when she comes near; where there is no mesh yet the boxes are drawn in plain grey, so that everything can be
// played before it is beautiful.

#pragma once

#include "CoreMinimal.h"
#include "Components/PrimitiveComponent.h"
#include "DHShipPlan.h"
#include "DHShipFrame.generated.h"

class ADHAvocet;
class UBodySetup;
class UInstancedStaticMeshComponent;
class UPointLightComponent;
class UStaticMeshComponent;
struct FStreamableHandle;

/** One body made of many boxes; nothing of it is drawn. */
UCLASS()
class MYPROJECT_API UDHBoxesComponent : public UPrimitiveComponent
{
	GENERATED_BODY()

public:
	UDHBoxesComponent();
	void SetBoxes(const TArray<FDHShipBox>& Boxes, TFunctionRef<bool(const FDHShipBox&)> Take);
	virtual UBodySetup* GetBodySetup() override { return Body; }
	virtual FBoxSphereBounds CalcBounds(const FTransform& LocalToWorld) const override { return FBoxSphereBounds(Extent).TransformBy(LocalToWorld); }

private:
	UPROPERTY(Transient) TObjectPtr<UBodySetup> Body;
	FBox Extent = FBox(FVector(-100.), FVector(100.));
};

/** Put on the ship or on the station; does the rest by itself. */
UCLASS(ClassGroup = (DragonsHeaven))
class MYPROJECT_API UDHShipFrame : public UActorComponent
{
	GENERATED_BODY()

public:
	UDHShipFrame();
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	/** Builds it on the root of its owner. */
	void Build(bool bStation);
	/** Takes a part away or puts it back: the gangways when the ship leaves. */
	void Show(FName Group, bool bShown);

	/** Whether this lock has been opened, asked of whoever knows; a door with a lock lets her through only then. */
	TFunction<bool(FName Lock)> IsOpen;
	/** Shuts a door for good, or lets it be a door again. */
	void Seal(FName Door, bool bOn);
	/** The hatches to the outside are closed as long as the ship flies. */
	void SetSealed(bool bOn);

	struct FLeaf
	{
		FDHShipDoor Door;
		/** Its halves, or the one leaf of a safe: where each stands when it is shut, where it goes, and how far it turns. */
		struct FWing { TWeakObjectPtr<UStaticMeshComponent> Body; FVector At = FVector::ZeroVector, Slide = FVector::ZeroVector; float Turn = 0.f; FVector Hinge = FVector::ZeroVector; };
		TArray<FWing, TInlineAllocator<2>> Wings;
		float Open = 0.f, Want = 0.f, Stay = 0.f;
		bool bHatch = false;
		/** Shut whatever anybody has opened: the archive after the theft. */
		bool bSealed = false;
	};
	const TArray<FLeaf>& GetLeaves() const { return Leaves; }
	/** The drawn body of a room, if it is loaded. */
	UStaticMeshComponent* Drawn(FName Room) const { const FPiece* P = Pieces.Find(Room); return P ? P->Body.Get() : nullptr; }
	/** Where she kneels before a door with a lock, on the side of room A or on the other one; in the measures of the carrier. */
	static void BeforeLock(const FDHShipDoor& D, bool bFromB, FVector& At, float& Yaw);

	struct FCage
	{
		FDHShipLift Lift;
		TWeakObjectPtr<UStaticMeshComponent> Plate;
		TArray<TWeakObjectPtr<UStaticMeshComponent>> Gates, Fence;
		double Z = 0.;
		int32 Goal = 0;
		float Wait = 0.f;
	};
	const TArray<FCage>& GetCages() const { return Cages; }
	/** The lift goes to its next floor, up as long as it can and then down again. */
	UFUNCTION(BlueprintCallable, Category = "DH|Ship") void CallLift(int32 Cage, int32 Floor);
	UFUNCTION(BlueprintPure, Category = "DH|Ship") FString Report() const;

private:
	USceneComponent* Base() const;
	void Grey(const TArray<FDHShipBox>& Boxes, FName Group);
	void Book();
	/** The meshes of the station: ship_station.json, written by ArtCollection/Tools/dh_ship/station.py. */
	void BookStation();
	/** The leaves of a door that has a mesh for them, on the boxes which are there already. At: the middle of the opening on the floor, x along it. */
	void Dress(FLeaf& L, const FString& Mesh, const FTransform& At);
	/** The covers of the shafts swing when she goes in or out. */
	void Bars(FName Net, int32 Opening, bool bOpen);
	void Turns(float DeltaTime);
	/** Asks for the meshes of what is near, and hides what is far away. */
	void Look();
	UStaticMeshComponent* Hang(UStaticMesh* Mesh, const FTransform& At, USceneComponent* To);
	void Swing(FLeaf& L);
	UStaticMeshComponent* Slab(const FVector& At, const FVector& Size, const FLinearColor& Colour);
	void Doors(float DeltaTime);
	void Lifts(float DeltaTime);

	/** One room, passage, stair house, vent: its boxes in grey or its mesh. */
	struct FPiece
	{
		FName Group;
		FBox Extent = FBox(ForceInit);
		TArray<TWeakObjectPtr<UPrimitiveComponent>> Grey;
		FString Mesh;
		FTransform At;
		TWeakObjectPtr<UStaticMeshComponent> Body;
		TSharedPtr<FStreamableHandle> Loading;
		/** Turns for ever, degrees a second. */
		FRotator Spin = FRotator::ZeroRotator;
		bool bShown = true, bGone = false;
	};
	TMap<FName, FPiece> Pieces;
	/** Meshes of the station that stand there more than once, each kind in one component. */
	struct FMany
	{
		FName Group;
		FSoftObjectPath Mesh;
		TArray<FTransform> At;
		TWeakObjectPtr<UInstancedStaticMeshComponent> Body;
	};
	TArray<FMany> Many;
	TSharedPtr<FStreamableHandle> LoadingMany;
	struct FCover
	{
		FName Net;
		int32 Opening = 0;
		FTransform At;
		FName Room;
		TWeakObjectPtr<UStaticMeshComponent> Body;
		float Open = 0.f, Want = 0.f;
	};
	TArray<FCover> Covers;
	FDelegateHandle BarsHandle;
	TArray<FLeaf> Leaves;
	TArray<FCage> Cages;
	TMap<FName, TArray<TWeakObjectPtr<USceneComponent>>> Parts;
	bool bIsStation = false, bSealed = false, bBuilt = false;
	float SinceLook = 1.f, SinceNear = 1.f;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInterface>> Tints;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> Paint;
	UPROPERTY(Transient) TObjectPtr<UStaticMesh> Cube;
};

/** The station: a level plate in the desert with everything on it. */
UCLASS()
class MYPROJECT_API ADHStation : public AActor
{
	GENERATED_BODY()

public:
	ADHStation();
	/** The one in this world; with bCome it is built when there is none. */
	static ADHStation* Get(const UObject* Context, bool bCome = false);
	virtual void BeginPlay() override;

	FVector ToWorld(const FVector& Local) const { return GetActorTransform().TransformPosition(Local); }
	FVector ToStation(const FVector& World) const { return GetActorTransform().InverseTransformPosition(World); }
	/** Inside its walls. */
	bool Holds(const FVector& World, float Slack = 0.f) const;

	UPROPERTY(VisibleAnywhere, Category = "Station") TObjectPtr<UDHShipFrame> Frame;

private:
	struct FLamp
	{
		FVector At = FVector::ZeroVector;
		float Reach = 0.f, Strength = 0.f;
		FLinearColor Tint = FLinearColor::White;
		/** Out in the yard: burns only when the lamps of the town do. */
		bool bYard = false;
	};
	/** "lamps" of ship_station.json: far more than are ever lit. */
	void ReadLamps();
	/** Gives the few real lights to the lamps nearest the camera; all are dark while nobody is within the walls. */
	void Burn();

	TArray<FLamp> Lamps;
	UPROPERTY(Transient) TArray<TObjectPtr<UPointLightComponent>> Lights;
	/** The nearest lamps throw shadows, as aboard. */
	UPROPERTY(Transient) TObjectPtr<class UDHShipLight> Keys;
	FTimerHandle Watch;
};
