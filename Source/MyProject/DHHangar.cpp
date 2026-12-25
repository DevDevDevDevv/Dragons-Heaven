#include "DHHangar.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DHCatalogue.h"
#include "DHDragonsFire.h"
#include "DHHoverVehicle.h"
#include "DHMech.h"
#include "DHPaper.h"
#include "DHProgress.h"
#include "DHSound.h"
#include "DHVehicleAnimInstance.h"
#include "Engine/GameViewportClient.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "Engine/AssetManager.h"
#include "Engine/StreamableManager.h"
#include "HAL/IConsoleManager.h"
#include "TimerManager.h"
#include "Kismet/GameplayStatics.h"
#include "Rendering/DrawElements.h"
#include "Widgets/SLeafWidget.h"

DEFINE_LOG_CATEGORY_STATIC(LogDHHangar, Log, All);

static TAutoConsoleVariable<int32> CVarGlass(TEXT("dh.HangarGlass"), 2, TEXT("How the filmed picture in the watch's glass is coloured: 1 the picture is kept in sRGB, 2 drawn without gamma, 3 both. The one that cannot be told from the real view is right."));

namespace DHBay
{
	static const TCHAR* const Halls[] = {TEXT("SM_DH_C_hangarbay"), TEXT("SM_DH_C_hangarview")};
}

namespace DHGlass
{
	void Hear(const UWorld* W, const TCHAR* Name)
	{
		if (USoundBase* S = FDHSound::Take(Name))
		{
			UGameplayStatics::PlaySound2D(W, S, 0.55f);
		}
	}

	/** What is seen through the watch while it opens and closes. */
	class SDHGlass : public SLeafWidget
	{
	public:
		SLATE_BEGIN_ARGS(SDHGlass) {}
			SLATE_ARGUMENT(TWeakObjectPtr<UDHHangarSubsystem>, Of)
		SLATE_END_ARGS()
		void Construct(const FArguments& Args)
		{
			Of = Args._Of;
			SetVisibility(EVisibility::HitTestInvisible);
			ForceVolatile(true);
		}
		virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D::ZeroVector; }
		virtual int32 OnPaint(const FPaintArgs&, const FGeometry& Geo, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const override
		{
			return Of.IsValid() ? Of->DrawGlass(Geo, Out, Layer) : Layer;
		}

	private:
		TWeakObjectPtr<UDHHangarSubsystem> Of;
	};
}

UDHHangarSubsystem* UDHHangarSubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHHangarSubsystem>() : nullptr;
}

APlayerController* UDHHangarSubsystem::Player() const { return GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr; }

bool UDHHangarSubsystem::EyeBelow(const UObject* Context, FVector& Eye)
{
	const UDHHangarSubsystem* S = Get(Context);
	const APawn* Me = S && S->bLent && S->Player() ? S->Player()->GetPawn() : nullptr;
	if (!Me)
	{
		return false;
	}
	const UCameraComponent* C = Me->FindComponentByClass<UCameraComponent>();
	Eye = C ? C->GetComponentLocation() : Me->GetActorLocation();
	return true;
}

void UDHHangarSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	// not in the first moments, when the city itself is being read
	InWorld.GetTimerManager().SetTimer(Soon, this, &UDHHangarSubsystem::Fetch, 8.f, false);
}

void UDHHangarSubsystem::Fetch()
{
	TArray<FSoftObjectPath> Want;
	for (const TCHAR* Name : DHBay::Halls)
	{
		Want.Emplace(FString::Printf(TEXT("/Game/DragonsHeaven/City/Meshes/%s.%s"), Name, Name));
	}
	for (const FDHMachineDef& M : FDHCatalogue::Get().Machines)
	{
		if (!M.Class.IsNull())
		{
			Want.Add(M.Class);
		}
	}
	// held as long as the world stands: the first look into the hangar cost 1.3 seconds of standing still, all of it reading and none of it building
	Fetched = UAssetManager::GetStreamableManager().RequestAsyncLoad(Want);
}

void UDHHangarSubsystem::Deinitialize()
{
	Fetched.Reset();
	bLent = bWant = false;
	if (UGameViewportClient* V = GetWorld() ? GetWorld()->GetGameViewport() : nullptr; V && Alone)
	{
		V->RemoveViewportWidgetContent(Alone.ToSharedRef());
	}
	Alone.Reset();
	Brush.Reset();
	Super::Deinitialize();
}

// ---------------------------------------------------------------------------------------------- the bay
void UDHHangarSubsystem::Build()
{
	FActorSpawnParameters P;
	P.ObjectFlags |= RF_Transient;
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Bay = GetWorld()->SpawnActor<AActor>(P);
	USceneComponent* Root = NewObject<USceneComponent>(Bay);
	Bay->SetRootComponent(Root);
	Root->SetMobility(EComponentMobility::Movable);
	Root->RegisterComponent();
	Bay->SetActorLocation(Origin);
	Kept.Reset();
	for (const TCHAR* Name : DHBay::Halls)
	{
		UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/DragonsHeaven/City/Meshes/%s.%s"), Name, Name), nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (!M)
		{
			UE_LOG(LogDHHangar, Error, TEXT("%s is missing"), Name);
			continue;
		}
		Kept.Add(M);
		const bool bView = Kept.Num() == 2;
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Bay);
		C->SetStaticMesh(M);
		C->SetMobility(EComponentMobility::Movable);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCanEverAffectNavigation(false);
		C->SetCastShadow(!bView);
		C->SetRenderCustomDepth(true);
		C->SetCustomDepthStencilValue(0);
		C->SetLightingChannels(false, true, false);		// the bay has lamps of its own; the sun outside and the city below stay out of it
		C->SetupAttachment(Root);
		C->RegisterComponent();
	}
	for (const FDHBayLamp& L : Book.Lamps)
	{
		UPointLightComponent* C = L.Cone > 0.f ? NewObject<USpotLightComponent>(Bay) : NewObject<UPointLightComponent>(Bay);
		C->SetMobility(EComponentMobility::Movable);
		C->SetIntensityUnits(ELightUnits::Candelas);
		C->SetIntensity(L.Candela);
		C->SetAttenuationRadius(L.Reach * 100.f);
		C->SetLightColor(DHSheet::Hex(*L.Colour));
		C->SetCastShadows(L.bShadow);
		C->SetLightingChannels(false, true, false);
		C->SetSourceRadius(40.f);
		C->SetupAttachment(Root);
		C->SetRelativeLocation(L.At * 100.0);
		C->SetRelativeRotation((L.To - L.At).Rotation());
		if (USpotLightComponent* S = Cast<USpotLightComponent>(C))
		{
			S->SetOuterConeAngle(L.Cone);
			S->SetInnerConeAngle(L.Cone * 0.6f);
		}
		C->RegisterComponent();
	}
}

void UDHHangarSubsystem::Prepare()
{
	APlayerController* PC = Player();
	APawn* Me = PC ? PC->GetPawn() : nullptr;
	if (UGameViewportClient* V = GetWorld()->GetGameViewport(); V && Alone)
	{
		V->RemoveViewportWidgetContent(Alone.ToSharedRef());		// the watch is back and draws the glass itself
	}
	Alone.Reset();
	bGone = bHaste = false;
	if (!Me)
	{
		return;
	}
	const FVector Over = Me->GetActorLocation() + FVector(0, 0, Book.Lift * 100.f);
	if (Bay)
	{
		if (bHidden && FVector::Dist2D(Over, Origin) > 20000.0)
		{
			Origin = Over;
			Bay->SetActorLocation(Origin);
		}
		return;
	}
	const double Start = FPlatformTime::Seconds();
	Book = FDHBayBook();
	FDHCatalogue::Read(TEXT("hangar.json"), FDHBayBook::StaticStruct(), &Book);
	Origin = Me->GetActorLocation() + FVector(0, 0, Book.Lift * 100.f);
	bHidden = true;
	Build();
	FActorSpawnParameters P;
	P.ObjectFlags |= RF_Transient;
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	View = GetWorld()->SpawnActor<ACameraActor>(P);
	UCameraComponent* C = View->GetCameraComponent();
	C->SetConstraintAspectRatio(false);
	if (const UCameraComponent* Mine = Me->FindComponentByClass<UCameraComponent>())
	{
		// the same painted look as everywhere
		C->PostProcessSettings = Mine->PostProcessSettings;
		C->PostProcessBlendWeight = Mine->PostProcessBlendWeight;
	}
	if (Book.Exposure != 0.f)
	{
		C->PostProcessSettings.AutoExposureBias = (C->PostProcessSettings.bOverride_AutoExposureBias ? C->PostProcessSettings.AutoExposureBias : 0.f) + Book.Exposure;
		C->PostProcessSettings.bOverride_AutoExposureBias = true;
		C->PostProcessBlendWeight = FMath::Max(C->PostProcessBlendWeight, 1.f);
	}
	// the eye that films the bay for the glass: it looks from where the view will stand, and sees nothing but the bay
	Eye = NewObject<USceneCaptureComponent2D>(View);
	Eye->CaptureSource = SCS_FinalColorLDR;
	Eye->PrimitiveRenderMode = ESceneCapturePrimitiveRenderMode::PRM_UseShowOnlyList;
	Eye->bCaptureEveryFrame = Eye->bCaptureOnMovement = false;
	Eye->bAlwaysPersistRenderingState = true;
	Eye->PostProcessSettings = C->PostProcessSettings;
	Eye->PostProcessBlendWeight = C->PostProcessBlendWeight;
	Eye->ShowFlags.SetMotionBlur(false);
	Eye->SetupAttachment(C);
	Eye->RegisterComponent();
	Way = Glide = Cover = 0.f;
	bWant = bLent = bFilms = false;
	bNew = true;
	const FName Was = Shown, With = Tried;
	Shown = NAME_None;
	Show(Was.IsNone() ? FName(TEXT("Castellan")) : Was, With);
	Hide(true);
	TArray<UMeshComponent*> All;
	Bay->GetComponents(All);
	for (UMeshComponent* M : All)
	{
		M->PrestreamTextures(20.f, true);
	}
	UE_LOG(LogDHHangar, Log, TEXT("up after %.0f ms"), (FPlatformTime::Seconds() - Start) * 1000.0);
}

bool UDHHangarSubsystem::Open()
{
	if (bWant)
	{
		return true;
	}
	Prepare();
	if (!Bay || !Player() || !Player()->GetPawn())
	{
		return false;
	}
	bWant = true;
	Hide(false);
	DHGlass::Hear(GetWorld(), TEXT("SW_DH_BayOpen"));
	if (Way <= 0.f && !bLent)
	{
		bNew = true;
		Age = Glide = 0.f;
		Zoom = 1.f;
		Look(Slot);		// once more, now that there is a machine to look at
		Place(0.f, true);
	}
	return true;
}

void UDHHangarSubsystem::Close()
{
	if (bWant)
	{
		bWant = false;
		DHGlass::Hear(GetWorld(), TEXT("SW_DH_BayShut"));
	}
}

void UDHHangarSubsystem::Leave(bool bInHaste)
{
	Close();
	bGone = true;
	bHaste = bInHaste;
	UGameViewportClient* V = GetWorld()->GetGameViewport();
	if (V && !Alone && (bLent || Way > 0.f))
	{
		Alone = MakeGlass();
		V->AddViewportWidgetContent(Alone.ToSharedRef(), 47);
	}
}

/** The bay is taken down: nobody has the watch in hand any more. */
void UDHHangarSubsystem::Down()
{
	Film(false);
	Clear();
	for (TObjectPtr<AActor> A : {Bay, TObjectPtr<AActor>(View.Get())})
	{
		if (A)
		{
			A->Destroy();
		}
	}
	Bay = nullptr;
	View = nullptr;
	Eye = nullptr;
	Picture = nullptr;
	Brush.Reset();
	if (UGameViewportClient* V = GetWorld()->GetGameViewport(); V && Alone)
	{
		V->RemoveViewportWidgetContent(Alone.ToSharedRef());
	}
	Alone.Reset();
	bGone = false;
}

void UDHHangarSubsystem::Hide(bool bIn)
{
	bHidden = bIn;
	for (AActor* A : {Bay.Get(), Doll.Get()})
	{
		if (A)
		{
			A->SetActorHiddenInGame(bIn);
		}
	}
}

// ---------------------------------------------------------------------------------------------- the glass
void UDHHangarSubsystem::Film(bool bOn)
{
	if (!Eye || bOn == bFilms)
	{
		return;
	}
	bFilms = bOn;
	Warm = 0;
	if (bOn)
	{
		FVector2D Screen(1600.0, 900.0);
		if (const UGameViewportClient* V = GetWorld()->GetGameViewport())
		{
			V->GetViewportSize(Screen);
		}
		const double Less = FMath::Min(1.0, 1920.0 / FMath::Max(Screen.X, 1.0));
		const FIntPoint Want(FMath::Max(FMath::RoundToInt(Screen.X * Less), 64), FMath::Max(FMath::RoundToInt(Screen.Y * Less), 64));
		const ETextureRenderTargetFormat F = CVarGlass.GetValueOnGameThread() & 1 ? RTF_RGBA8_SRGB : RTF_RGBA8;
		if (!Picture || Picture->SizeX != Want.X || Picture->SizeY != Want.Y || Picture->RenderTargetFormat != F)
		{
			Picture = NewObject<UTextureRenderTarget2D>(this);
			Picture->RenderTargetFormat = F;
			Picture->ClearColor = FLinearColor::Black;
			Picture->bAutoGenerateMips = false;
			Picture->InitAutoFormat(Want.X, Want.Y);
			Picture->UpdateResourceImmediate(true);
			Brush = MakeShared<FSlateBrush>();
			Brush->SetResourceObject(Picture);
			Brush->ImageSize = FVector2f(float(Want.X), float(Want.Y));
			Brush->DrawAs = ESlateBrushDrawType::Image;
		}
		Eye->TextureTarget = Picture;
	}
	Eye->bCaptureEveryFrame = bOn;
}

void UDHHangarSubsystem::Lend()
{
	APlayerController* PC = Player();
	bLent = true;
	Held = 0;
	Cover = 1.f;
	if (PC)
	{
		PC->SetViewTarget(View);
		if (PC->PlayerCameraManager)
		{
			PC->PlayerCameraManager->SetGameCameraCutThisFrame();
		}
	}
}

void UDHHangarSubsystem::GiveBack()
{
	APlayerController* PC = Player();
	bLent = false;
	Held = 0;
	if (PC && PC->GetPawn() && PC->GetViewTarget() == View)
	{
		PC->SetViewTarget(PC->GetPawn());
		if (PC->PlayerCameraManager)
		{
			PC->PlayerCameraManager->SetGameCameraCutThisFrame();
		}
	}
}

/** One step of the way in or out. The view changes places only while the filmed picture covers it, and gets a few frames to settle under it. */
void UDHHangarSubsystem::Step(float Dt)
{
	const float Fast = bHaste ? 2.f : 1.f;
	Warm += bFilms ? 1 : 0;
	++Held;
	if (bWant && !bLent)
	{
		Film(true);
		Cover = 1.f;
		Way = Warm > 3 ? FMath::Min(Way + Dt / 0.95f, 1.f) : Way;
		if (Way >= 1.f)
		{
			Lend();
		}
	}
	else if (bWant)
	{
		Cover = Held > 5 ? FMath::Max(Cover - Dt * 4.f, 0.f) : Cover;
		if (Cover <= 0.f)
		{
			Film(false);
		}
	}
	else if (bLent)
	{
		Film(true);
		Cover = Warm > 3 ? FMath::Min(Cover + Dt * 9.f * Fast, 1.f) : Cover;
		if (Cover >= 1.f)
		{
			GiveBack();
		}
	}
	else if (Way > 0.f)
	{
		Way = Held > 4 ? FMath::Max(Way - Dt * Fast / 0.6f, 0.f) : Way;
		if (Way <= 0.f)
		{
			Film(false);
			Cover = 0.f;
		}
	}
	Glide = FMath::FInterpConstantTo(Glide, bWant ? (Way > 0.f ? 1.f : 0.f) : 0.f, Dt, bWant ? 0.62f : 1.3f * Fast);
	// what is left behind comes nearer too, as if one leaned towards the watch
	if (APlayerCameraManager* M = Player() ? Player()->PlayerCameraManager.Get() : nullptr)
	{
		if (!bLent && Way > 0.f)
		{
			M->SetFOV(M->GetCameraCacheView().FOV * (1.f - 0.3f * FMath::SmoothStep(0.f, 1.f, Way)));
			bNarrow = true;
		}
		else if (bNarrow)
		{
			M->UnlockFOV();
			bNarrow = false;
		}
	}
}

TSharedRef<SWidget> UDHHangarSubsystem::MakeGlass() { return SNew(DHGlass::SDHGlass).Of(this); }

int32 UDHHangarSubsystem::DrawGlass(const FGeometry& Geo, FSlateWindowElementList& Out, int32 Layer) const
{
	if (!Brush || !bFilms || Cover <= 0.f || (!bLent && Way <= 0.f))
	{
		return Layer;
	}
	const FVector2f Pic = Geo.GetLocalSize();
	const FSlateRenderTransform& RT = Geo.GetAccumulatedRenderTransform();
	const FSlateResourceHandle H = FSlateApplication::Get().GetRenderer()->GetResourceHandle(*Brush);
	const ESlateDrawEffect How = ESlateDrawEffect::IgnoreTextureAlpha | (CVarGlass.GetValueOnAnyThread() & 2 ? ESlateDrawEffect::NoGamma : ESlateDrawEffect::None);
	TArray<FSlateVertex> V;
	TArray<SlateIndex> Idx;
	const auto Put = [&](const FVector2f& P, float A) { V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(RT, P, P / Pic, FLinearColor(1, 1, 1, A).ToFColor(false))); };
	if (bLent)
	{
		for (const FVector2f& P : {FVector2f(0, 0), FVector2f(Pic.X, 0), Pic, FVector2f(0, Pic.Y)})
		{
			Put(P, Cover);
		}
		Idx = {0, 1, 2, 0, 2, 3};
		FSlateDrawElement::MakeCustomVerts(Out, Layer + 1, H, V, Idx, nullptr, 0, 0, How);
		return Layer + 2;
	}
	// it grows by the same share in every moment, as a thing does that one moves towards
	const float S = FMath::SmoothStep(0.f, 1.f, Way), First = FMath::Max(DialR * Pic.Y, 4.f), Last = 0.5f * Pic.Size() * 1.04f;
	const FVector2f Mid = FMath::Lerp(DialAt * Pic, Pic * 0.5f, S);
	const float R = First * FMath::Pow(Last / First, S), A = FMath::Clamp(Way * 14.f, 0.f, 1.f);
	constexpr int32 N = 180;
	Put(Mid, A);
	for (int32 I = 0; I <= N; ++I)
	{
		const float Q = I * UE_TWO_PI / N;
		Put(Mid + FVector2f(FMath::Cos(Q), FMath::Sin(Q)) * R, A);
		if (I)
		{
			Idx.Append({SlateIndex(0), SlateIndex(I), SlateIndex(I + 1)});
		}
	}
	FSlateDrawElement::MakeCustomVerts(Out, Layer + 1, H, V, Idx, nullptr, 0, 0, How);
	// the brass rim of the watch goes past on every side
	const auto Band = [&](int32 On, float From, float To, const FLinearColor& C) { DHSheet::Wedge(Out, Layer + On, Geo, Mid, R * From, R * To, 0.f, 360.f, C.CopyWithNewOpacity(A)); };
	Band(2, 0.992f, 1.17f, DHSheet::Ink());
	Band(3, 1.01f, 1.15f, DHSheet::Hex(TEXT("8A6426")));
	Band(4, 1.045f, 1.1f, DHSheet::Hex(TEXT("D8B066")));
	return Layer + 5;
}

void UDHHangarSubsystem::Clear()
{
	if (Doll)
	{
		Doll->Destroy();
	}
	Doll = nullptr;
	Body = Dragon = nullptr;
	Fresh.Reset();
}

// ---------------------------------------------------------------------------------------------- the machine
USkeletalMeshComponent* UDHHangarSubsystem::Hang(USceneComponent* On, const USkeletalMeshComponent* Like, FName Bone)
{
	USkeletalMeshComponent* C = NewObject<USkeletalMeshComponent>(Doll);
	C->SetSkeletalMeshAsset(Like->GetSkeletalMeshAsset());
	for (int32 I = 0; I < Like->OverrideMaterials.Num(); ++I)
	{
		if (Like->OverrideMaterials[I])
		{
			C->SetMaterial(I, Like->OverrideMaterials[I]);
		}
	}
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetGenerateOverlapEvents(false);
	C->SetCanEverAffectNavigation(false);
	C->SetRenderCustomDepth(true);
	C->SetCustomDepthStencilValue(2);
	C->SetLightingChannels(false, true, false);
	C->SetForcedLOD(1);
	C->SetAnimInstanceClass(UDHVehicleAnimInstance::StaticClass());
	C->SetupAttachment(On, Bone);
	C->RegisterComponent();
	return C;
}

void UDHHangarSubsystem::Machine(FName Id)
{
	Clear();
	const FDHMachineDef* D = FDHCatalogue::Get().Machine(Id);
	const UClass* K = D ? D->Class.TryLoadClass<AActor>() : nullptr;
	const AActor* Like = K ? Cast<AActor>(K->GetDefaultObject()) : nullptr;
	const ADHMech* Mech = Cast<ADHMech>(Like);
	const ADHHoverVehicle* Craft = Cast<ADHHoverVehicle>(Like);
	const USkeletalMeshComponent* M = Mech ? Mech->GetMesh() : Craft ? Craft->Mesh.Get() : nullptr;
	if (!M || !M->GetSkeletalMeshAsset())
	{
		UE_LOG(LogDHHangar, Error, TEXT("%s has nothing to show"), *Id.ToString());
		return;
	}
	FActorSpawnParameters P;
	P.ObjectFlags |= RF_Transient;
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Doll = GetWorld()->SpawnActor<AActor>(P);
	Doll->SetActorHiddenInGame(bHidden);
	if (Eye)
	{
		Eye->ShowOnlyActors = {Bay, Doll};
	}
	USceneComponent* Root = NewObject<USceneComponent>(Doll);
	Doll->SetRootComponent(Root);
	Root->SetMobility(EComponentMobility::Movable);
	Root->RegisterComponent();
	Body = Hang(Root, M);
	Body->SetRelativeRotation(M->GetRelativeRotation());
	Body->SetRelativeScale3D(M->GetRelativeScale3D());
	const FBoxSphereBounds B = M->GetSkeletalMeshAsset()->GetImportedBounds();
	const double Up = M->GetRelativeScale3D().Z;
	Tall = float((B.Origin.Z + B.BoxExtent.Z) * Up);
	Wide = float(FMath::Max(B.BoxExtent.X, B.BoxExtent.Y) * 2.0 * Up);
	// a machine on legs is drawn standing on nothing; one that hovers hangs over the plate by its lowest point
	Lifted = Craft ? float(-(B.Origin.Z - B.BoxExtent.Z) * Up) + Book.Hover * 100.f : 0.f;
	if (Craft)
	{
		Tall = float(B.BoxExtent.Z * 2.0 * Up);
	}
	Body->SetRelativeLocation(FVector(0, 0, Lifted));
	if (UDHVehicleAnimInstance* A = Cast<UDHVehicleAnimInstance>(Body->GetAnimInstance()))
	{
		A->FindCylinders();
	}
}

void UDHHangarSubsystem::Show(FName Id, FName With)
{
	const bool bOther = Id != Shown;
	Shown = Id;
	Tried = With;
	if (!Bay)
	{
		return;
	}
	if (bOther || !Body)
	{
		Machine(Id);
		bNew = true;
	}
	const UDHMechProgress* Mine = UDHMechProgress::Get(this);
	if (!Body || !Mine)
	{
		return;
	}
	TArray<UStaticMeshComponent*> Hung;
	Mine->Hang(Body, Id, With, &Hung);
	for (UStaticMeshComponent* C : Hung)
	{
		C->SetLightingChannels(false, true, false);
	}
	if (!bOther)
	{
		SinceFit = Hung.Num() ? 0.f : SinceFit;
		for (UStaticMeshComponent* C : Hung)
		{
			C->SetRelativeScale3D(FVector(1.35));
			Fresh.Add(C);
		}
	}
	// the siege weapon is an actor of its own in the game; here its mesh is enough
	const FDHCatalogue& C = FDHCatalogue::Get();
	const FDHPartDef* Try = C.Part(With);
	const FDHSlotDef* Special = C.Slot(TEXT("Special"));
	const FDHPartDef* On = Try && Try->Slot == TEXT("Special") ? Try : Special && Mine->SlotOpen(*Special) ? C.Part(Mine->Fitted(Id, Special->Id)) : nullptr;
	const bool bDragon = On && (On->bDragon || On->bAssembly) && On->Machine == Id;
	if (bDragon != (Dragon != nullptr))
	{
		if (Dragon)
		{
			Dragon->DestroyComponent();
			Dragon = nullptr;
		}
		else
		{
			const FDHMachineDef* D = C.Machine(Id);
			const UClass* K = D ? D->Class.TryLoadClass<ADHMech>() : nullptr;
			const ADHMech* Like = K ? Cast<ADHMech>(K->GetDefaultObject()) : nullptr;
			const UClass* W = LoadClass<ADHDragonsFire>(nullptr, TEXT("/Game/DragonsHeaven/Weapons/DragonsFire/BP_DH_DragonsFire.BP_DH_DragonsFire_C"), nullptr, LOAD_NoWarn | LOAD_Quiet);
			const ADHDragonsFire* Gun = W ? Cast<ADHDragonsFire>(W->GetDefaultObject()) : GetDefault<ADHDragonsFire>();
			if (Like && Gun && Gun->Mesh && Gun->Mesh->GetSkeletalMeshAsset())
			{
				Dragon = Hang(Body, Gun->Mesh);
				const UDHVehicleAnimInstance* A = Cast<UDHVehicleAnimInstance>(Dragon->GetAnimInstance());
				const FVector Foot = A ? A->RestOf(TEXT("mount")).GetLocation() : FVector(-55, 0, -146);
				const FTransform Seat(FQuat::Identity, Like->DragonAt, FVector(Like->DragonScale));
				Dragon->SetRelativeTransform(FTransform(Seat.GetRotation(), Seat.TransformPosition(-Foot), Seat.GetScale3D()));
				SinceFit = bOther ? SinceFit : 0.f;
			}
		}
	}
}

void UDHHangarSubsystem::Look(FName InSlot)
{
	if (InSlot == Slot && !bNew)
	{
		return;
	}
	Slot = InSlot;
	Zoom = 1.f;
	const FDHBayLook* L = Book.Looks.FindByPredicate([this](const FDHBayLook& Q) { return Q.Id == Slot; });
	WantYaw = Book.Yaw;
	if (L && Body)
	{
		// the side the piece is on comes round to the view, whichever of the two that is
		const UDHVehicleAnimInstance* A = Cast<UDHVehicleAnimInstance>(Body->GetAnimInstance());
		const double Beside = A && A->HasBone(L->Bone) ? A->RestOf(L->Bone).GetLocation().Y : 0.0;
		WantYaw = FMath::Abs(Beside) > 20.0 ? L->Yaw * (Beside > 0.0 ? -1.f : 1.f) : L->Yaw;
	}
	// the shorter way round
	WantYaw = Yaw + FMath::FindDeltaAngleDegrees(Yaw, WantYaw);
}

void UDHHangarSubsystem::Turn(float Degrees) { WantYaw += Degrees; }
void UDHHangarSubsystem::Nearer(float Step) { Zoom = FMath::Clamp(Zoom * FMath::Pow(0.9f, Step), 0.45f, 1.25f); }

void UDHHangarSubsystem::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Bay || !View)
	{
		return;
	}
	if (!bWant && !bLent && Way <= 0.f)
	{
		if (bGone)
		{
			Down();
		}
		else if (!bHidden)
		{
			Hide(true);
		}
		return;
	}
	const float Dt = FMath::Min(DeltaSeconds, 0.05f);
	Age += Dt;
	SinceFit += Dt;
	if (Body)
	{
		if (UDHVehicleAnimInstance* A = Cast<UDHVehicleAnimInstance>(Body->GetAnimInstance()))
		{
			for (const FDHBayPose& Q : Book.Poses)
			{
				if (Q.Machine == Shown && A->HasBone(Q.Bone))
				{
					A->SetBone(Q.Bone, Q.Turn);
				}
			}
			// it idles: the chest breathes with the reactor, the head looks about, and a new part makes it settle on its springs
			const float Jolt = FMath::Exp(-SinceFit * 5.f) * FMath::Sin(SinceFit * 26.f);
			const auto Still = [&](FName Bone, const FRotator& R)
			{
				if (A->HasBone(Bone))
				{
					const FDHBayPose* Q = Book.Poses.FindByPredicate([&](const FDHBayPose& O) { return O.Machine == Shown && O.Bone == Bone; });
					A->SetBone(Bone, (Q ? Q->Turn : FRotator::ZeroRotator) + R);
				}
			};
			Still(TEXT("chest"), FRotator(0.35f * FMath::Sin(Age * 1.1f) + 1.1f * Jolt, 0.f, 0.f));
			Still(TEXT("head"), FRotator(0.f, 7.f * FMath::Sin(Age * 0.37f) * FMath::Sin(Age * 0.11f + 1.f), 0.f));
		}
		if (Lifted > 0.f)
		{
			Body->SetRelativeLocation(FVector(0, 0, Lifted + 9.f * FMath::Sin(Age * 1.3f)));
		}
	}
	for (int32 I = Fresh.Num() - 1; I >= 0; --I)
	{
		UStaticMeshComponent* C = Fresh[I].Get();
		const float S = C ? FMath::FInterpTo(float(C->GetRelativeScale3D().X), 1.f, Dt, 14.f) : 1.f;
		if (C)
		{
			C->SetRelativeScale3D(FVector(S < 1.004f ? 1.f : S));
		}
		if (S < 1.004f)
		{
			Fresh.RemoveAt(I);
		}
	}
	Step(Dt);
	Place(Dt, bNew);
}

void UDHHangarSubsystem::Place(float Dt, bool bAtOnce)
{
	const UGameViewportClient* V = GetWorld()->GetGameViewport();
	if (!View || !V)
	{
		return;
	}
	FVector2D Screen(1600.0, 900.0);
	V->GetViewportSize(Screen);
	const float Aspect = float(Screen.X / FMath::Max(Screen.Y, 1.0));
	if (Doll)
	{
		// facing the view, which stands towards -Y of it
		Yaw = bAtOnce ? WantYaw : FMath::FInterpTo(Yaw, WantYaw, Dt, 6.f);
		Doll->SetActorLocationAndRotation(Origin + FVector(0, 0, Book.Floor * 100.f), FRotator(0, -90.f + Yaw, 0));
	}
	const FDHBayLook* L = Book.Looks.FindByPredicate([this](const FDHBayLook& Q) { return Q.Id == Slot; });
	const UDHVehicleAnimInstance* A = Body ? Cast<UDHVehicleAnimInstance>(Body->GetAnimInstance()) : nullptr;
	const FVector2D Room(FMath::Max(Share.X, 0.2), FMath::Max(Share.Y, 0.2));
	FVector To = Origin + FVector(0, 0, Book.Floor * 100.f + Lifted * 0.5f + Tall * 0.5f);
	float High = FMath::Max(Tall * 0.97f / float(Room.Y), Wide * 1.0f / float(Room.X) / Aspect), Tip = Book.Pitch;
	if (L && A && A->HasBone(L->Bone))
	{
		To = Body->GetComponentTransform().TransformPosition(A->RestOf(L->Bone).GetLocation()) + FVector(0, 0, L->Up * 100.f);
		High = L->Size * 100.f / float(Room.Y);
		Tip = L->Pitch;
	}
	High *= Zoom;
	Aim = bAtOnce ? To : FMath::VInterpTo(Aim, To, Dt, 5.f);
	Size = bAtOnce ? High : FMath::FInterpTo(Size, High, Dt, 5.f);
	Pitch = bAtOnce ? Tip : FMath::FInterpTo(Pitch, Tip, Dt, 5.f);
	MiddleNow = bAtOnce ? Middle : FMath::Vector2DInterpTo(MiddleNow, Middle, Dt, 6.f);
	// how much of the glide is left: it comes from a little higher, further round and wider, and settles into the place it always had
	const float Yet = FMath::Pow(1.f - Glide, 3.f);
	// The view looks straight at the rear wall and stands aside for the sheets, so that nothing is drawn askew.
	const float Far = FMath::Min(Size * 0.5f / FMath::Tan(FMath::DegreesToRadians(Book.Lens * 0.5f)), Book.Back * 97.f), Upright = Size * 0.5f / Far * (1.f + 0.4f * Yet);
	const FRotator Gaze(-Pitch - 8.f * Yet, 90.f + 12.f * Yet, 0);
	const FRotationMatrix Axes(Gaze);
	FVector At = Aim - Gaze.Vector() * Far - Axes.GetUnitAxis(EAxis::Y) * (Far * Upright * Aspect * MiddleNow.X) - Axes.GetUnitAxis(EAxis::Z) * (Far * Upright * MiddleNow.Y);
	At.Y = FMath::Max(At.Y, Origin.Y - Book.Back * 100.f);
	At.Z = FMath::Max(At.Z, Origin.Z + 90.f);
	View->SetActorLocationAndRotation(At, Gaze);
	const float Fov = FMath::Clamp(FMath::RadiansToDegrees(2.f * FMath::Atan(Upright * Aspect)), 10.f, 140.f);
	View->GetCameraComponent()->SetFieldOfView(Fov);
	if (Eye)
	{
		Eye->FOVAngle = Fov;
	}
	bNew = false;
}
