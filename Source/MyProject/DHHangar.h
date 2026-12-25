// The hangar behind the pages Mech and Upgrades of the watch: a painted bay with the machine itself on a turntable, wearing what is fitted to it or
// what is only being looked at. It stands high above the player, where nobody ever comes; while a page is open the view is lent to it.
// There is no cut on the way: the glass of the watch opens like the shutter of a lens and the bay is seen through it, the view already gliding in.
// When the glass has grown past the picture the view itself changes over, to the very same sight, and the filmed one fades from it.
// Lamps, lenses and the side each part is seen from stand in Content/DragonsHeaven/Data/hangar.json and are read anew each time it opens.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "DHHangar.generated.h"

class ACameraActor;
class FSlateWindowElementList;
class SWidget;
class USceneCaptureComponent2D;
class UTextureRenderTarget2D;
struct FGeometry;
struct FSlateBrush;
class APlayerController;
class UMeshComponent;
class USceneComponent;
class USkeletalMeshComponent;
class UStaticMesh;
class UStaticMeshComponent;

/** A lamp, in metres from the middle of the turntable: x to the left as the view sees it, y away from the view, z up. */
USTRUCT()
struct FDHBayLamp
{
	GENERATED_BODY()

	UPROPERTY() FVector At = FVector::ZeroVector;
	/** What a spot points at; half its angle in degrees. Without an angle it shines all round. */
	UPROPERTY() FVector To = FVector::ZeroVector;
	UPROPERTY() float Cone = 0.f;
	UPROPERTY() float Candela = 100.f;
	UPROPERTY() float Reach = 30.f;
	UPROPERTY() FString Colour = TEXT("FFE2B8");
	UPROPERTY() bool bShadow = false;
};

/** How a slot of the machine is looked at. */
USTRUCT()
struct FDHBayLook
{
	GENERATED_BODY()

	UPROPERTY() FName Id;
	UPROPERTY() FName Bone;
	/** Metres above the bone, the height of the picture in metres, and how far the machine turns; it turns the side the bone is on towards the view. */
	UPROPERTY() float Up = 0.f;
	UPROPERTY() float Size = 8.f;
	UPROPERTY() float Yaw = 0.f;
	UPROPERTY() float Pitch = 0.f;
};

/** A bone held a little differently than the machine is built, so that it stands there and is not only parked. */
USTRUCT()
struct FDHBayPose
{
	GENERATED_BODY()

	UPROPERTY() FName Machine;
	UPROPERTY() FName Bone;
	UPROPERTY() FRotator Turn = FRotator::ZeroRotator;
};

USTRUCT()
struct FDHBayBook
{
	GENERATED_BODY()

	/** Metres above the player. */
	UPROPERTY() float Lift = 1500.f;
	/** Upright angle of the view, in degrees. */
	UPROPERTY() float Lens = 30.f;
	/** Added to the exposure of the player's own view, in stops. */
	UPROPERTY() float Exposure = 0.f;
	/** Height of the turntable, and how high a hovering machine hangs over it. */
	UPROPERTY() float Floor = 0.57f;
	UPROPERTY() float Hover = 1.1f;
	/** The view never stands further out than this. */
	UPROPERTY() float Back = 32.f;
	UPROPERTY() float Yaw = 28.f;
	UPROPERTY() float Pitch = 2.f;
	UPROPERTY() TArray<FDHBayLamp> Lamps;
	UPROPERTY() TArray<FDHBayLook> Looks;
	UPROPERTY() TArray<FDHBayPose> Poses;
};

UCLASS()
class MYPROJECT_API UDHHangarSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UDHHangarSubsystem, STATGROUP_Tickables); }
	static UDHHangarSubsystem* Get(const UObject* Context);

	/** Puts the bay up, unseen, so that nothing has to be waited for later. */
	void Prepare();
	/** Opens the glass on the hangar; the view is lent to it when the glass has passed the picture. False when there is no player to lend it. */
	UFUNCTION(BlueprintCallable, Category = "DH|Hangar") bool Open();
	/** Gives it back, and the glass closes on it. */
	UFUNCTION(BlueprintCallable, Category = "DH|Hangar") void Close();
	UFUNCTION(BlueprintPure, Category = "DH|Hangar") bool IsOpen() const { return bLent; }
	/** The watch is put away: the glass closes without it, and then the bay is taken down. */
	void Leave(bool bInHaste);
	/** How far the glass is open, from 0 to 1. */
	UFUNCTION(BlueprintPure, Category = "DH|Hangar") float GetWay() const { return Way; }
	/** Where the watch's own face lies in the picture, as shares of its width and height, and its radius as a share of the height. */
	void Dial(const FVector2f& At, float Radius) { DialAt = At; DialR = Radius; }
	/** The glass, to be laid between the sheets that stay behind and those that belong to the hangar. */
	TSharedRef<SWidget> MakeGlass();
	int32 DrawGlass(const FGeometry& Geo, FSlateWindowElementList& Out, int32 Layer) const;
	/** Which machine stands there, and a part it tries on in the place of the one fitted. */
	UFUNCTION(BlueprintCallable, Category = "DH|Hangar") void Show(FName Machine, FName With = NAME_None);
	/** The slot looked at; none: the whole machine. */
	UFUNCTION(BlueprintCallable, Category = "DH|Hangar") void Look(FName Slot);
	UFUNCTION(BlueprintCallable, Category = "DH|Hangar") void Turn(float Degrees);
	UFUNCTION(BlueprintCallable, Category = "DH|Hangar") void Nearer(float Step);
	/** What the sheets leave free of the picture: its middle from -1 to 1 (right, up), and its share of the width and the height. */
	void Frame(FVector2D InMiddle, FVector2D InShare) { Middle = InMiddle; Share = InShare; }
	/** Where the player's view would be if it were not lent: for whoever draws the city for it. False while it is not. */
	static bool EyeBelow(const UObject* Context, FVector& Eye);

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override { return WorldType == EWorldType::Game || WorldType == EWorldType::PIE; }

private:
	APlayerController* Player() const;
	void Build();
	/** Has the hall and the machines read from the disk while nobody waits for them. */
	void Fetch();
	void Machine(FName Id);
	TSharedPtr<struct FStreamableHandle> Fetched;
	FTimerHandle Soon;
	void Clear();
	void Down();
	void Hide(bool bIn);
	void Film(bool bOn);
	void Step(float Dt);
	void Lend();
	void GiveBack();
	void Place(float Dt, bool bAtOnce);
	USkeletalMeshComponent* Hang(USceneComponent* On, const USkeletalMeshComponent* Like, FName Bone = NAME_None);

	UPROPERTY(Transient) TObjectPtr<AActor> Bay;
	UPROPERTY(Transient) TObjectPtr<AActor> Doll;
	UPROPERTY(Transient) TObjectPtr<ACameraActor> View;
	UPROPERTY(Transient) TObjectPtr<USceneCaptureComponent2D> Eye;
	UPROPERTY(Transient) TObjectPtr<UTextureRenderTarget2D> Picture;
	TSharedPtr<FSlateBrush> Brush;
	TSharedPtr<SWidget> Alone;
	UPROPERTY(Transient) TObjectPtr<USkeletalMeshComponent> Body;
	UPROPERTY(Transient) TObjectPtr<USkeletalMeshComponent> Dragon;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMesh>> Kept;
	FDHBayBook Book;
	FName Shown, Tried, Slot;
	TArray<TWeakObjectPtr<UStaticMeshComponent>> Fresh;
	FVector Origin = FVector::ZeroVector, Aim = FVector::ZeroVector;
	FVector2D Middle = FVector2D::ZeroVector, Share = FVector2D(1.0, 1.0), MiddleNow = FVector2D::ZeroVector;
	float Tall = 1200.f, Wide = 800.f, Lifted = 0.f;
	float Yaw = 0.f, WantYaw = 0.f, Size = 1200.f, Pitch = 0.f, Zoom = 1.f, Age = 0.f, SinceFit = 10.f;
	FVector2f DialAt = FVector2f(0.335f, 0.12f);
	/** The glass, the glide of the view, and how much of the filmed picture lies over the real one. */
	float Way = 0.f, Glide = 0.f, Cover = 0.f, DialR = 0.06f;
	int32 Warm = 0, Held = 0;
	bool bWant = false, bLent = false, bHidden = true, bFilms = false, bHaste = false, bGone = false, bNarrow = false, bNew = true;
};
