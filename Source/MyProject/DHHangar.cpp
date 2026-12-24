#include "DHHangar.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DHCatalogue.h"
#include "DHDragonsFire.h"
#include "DHHoverVehicle.h"
#include "DHMech.h"
#include "DHPaper.h"
#include "DHProgress.h"
#include "DHVehicleAnimInstance.h"
#include "Engine/GameViewportClient.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"

DEFINE_LOG_CATEGORY_STATIC(LogDHHangar, Log, All);

UDHHangarSubsystem* UDHHangarSubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHHangarSubsystem>() : nullptr;
}

APlayerController* UDHHangarSubsystem::Player() const { return GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr; }

bool UDHHangarSubsystem::EyeBelow(const UObject* Context, FVector& Eye)
{
	const UDHHangarSubsystem* S = Get(Context);
	const APawn* Me = S && S->bOpen && S->Player() ? S->Player()->GetPawn() : nullptr;
	if (!Me)
	{
		return false;
	}
	const UCameraComponent* C = Me->FindComponentByClass<UCameraComponent>();
	Eye = C ? C->GetComponentLocation() : Me->GetActorLocation();
	return true;
}

void UDHHangarSubsystem::Deinitialize()
{
	bOpen = false;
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
	for (const TCHAR* Name : {TEXT("SM_DH_C_hangarbay"), TEXT("SM_DH_C_hangarview")})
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

bool UDHHangarSubsystem::Open()
{
	APlayerController* PC = Player();
	APawn* Me = PC ? PC->GetPawn() : nullptr;
	if (bOpen)
	{
		return true;
	}
	if (!Me)
	{
		return false;
	}
	const double Start = FPlatformTime::Seconds();
	Book = FDHBayBook();
	FDHCatalogue::Read(TEXT("hangar.json"), FDHBayBook::StaticStruct(), &Book);
	Origin = Me->GetActorLocation() + FVector(0, 0, Book.Lift * 100.f);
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
	bOpen = true;
	bNew = true;
	Age = 0.f;
	Zoom = 1.f;
	const FName Was = Shown, With = Tried;
	Shown = NAME_None;
	if (!Was.IsNone())
	{
		Show(Was, With);
	}
	Look(Slot);		// once more, now that there is a machine to look at
	Place(0.f, true);
	PC->SetViewTarget(View);
	if (PC->PlayerCameraManager)
	{
		PC->PlayerCameraManager->SetGameCameraCutThisFrame();
	}
	UE_LOG(LogDHHangar, Log, TEXT("open after %.0f ms"), (FPlatformTime::Seconds() - Start) * 1000.0);
	return true;
}

void UDHHangarSubsystem::Close()
{
	if (!bOpen)
	{
		return;
	}
	bOpen = false;
	APlayerController* PC = Player();
	if (PC && PC->GetPawn())
	{
		PC->SetViewTarget(PC->GetPawn());
		if (PC->PlayerCameraManager)
		{
			PC->PlayerCameraManager->SetGameCameraCutThisFrame();
			PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, 0.35f, DHSheet::Paper(), false, false);
		}
	}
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
	if (!bOpen)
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
	if (!bOpen)
	{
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
	// The view looks straight at the rear wall and stands aside for the sheets, so that nothing is drawn askew.
	const float Far = FMath::Min(Size * 0.5f / FMath::Tan(FMath::DegreesToRadians(Book.Lens * 0.5f)), Book.Back * 97.f), Upright = Size * 0.5f / Far;
	const FRotator Gaze(-Pitch, 90.f, 0);
	const FRotationMatrix Axes(Gaze);
	FVector At = Aim - Gaze.Vector() * Far - Axes.GetUnitAxis(EAxis::Y) * (Far * Upright * Aspect * MiddleNow.X) - Axes.GetUnitAxis(EAxis::Z) * (Far * Upright * MiddleNow.Y);
	At.Y = FMath::Max(At.Y, Origin.Y - Book.Back * 100.f);
	At.Z = FMath::Max(At.Z, Origin.Z + 90.f);
	View->SetActorLocationAndRotation(At, Gaze);
	View->GetCameraComponent()->SetFieldOfView(FMath::Clamp(FMath::RadiansToDegrees(2.f * FMath::Atan(Upright * Aspect)), 10.f, 140.f));
	bNew = false;
}
