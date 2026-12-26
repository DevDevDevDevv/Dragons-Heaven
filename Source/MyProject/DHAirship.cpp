#include "DHAirship.h"
#include "DHEngine.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DHBlast.h"
#include "DHDust.h"
#include "DHShipFrame.h"
#include "DHShipLight.h"
#include "DHShipPlan.h"
#include "DHShipSky.h"
#include "DHShipTanks.h"
#include "DHSky.h"
#include "DHStory.h"
#include "Dom/JsonObject.h"
#include "Engine/AssetManager.h"
#include "Engine/CollisionProfile.h"
#include "Engine/DirectionalLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/StreamableManager.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialParameterCollection.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"

DEFINE_LOG_CATEGORY_STATIC(LogDHShip, Log, All);

namespace DHShipWay
{
	/** Straight up at first: so high, in so many seconds. */
	constexpr double Rise = 4000.;
	constexpr float RiseTime = 16.f;
	/** Then forward: when it begins to move, how long it gathers speed, and the speed, cm/s. */
	constexpr float Go = 11.f, Gather = 58.f, Fast = 12500.f;
	/** It climbs over the first range of mountains while it covers so much ground. */
	constexpr double Climb = 91000., ClimbOver = 520000.;
	/** Where it stops for real, in the bank of cloud over the valley behind that range. */
	constexpr double Far = 616000.;
	constexpr double GatherWay = double(Fast) * Gather * 0.5;
	constexpr float Until = float(Go + Gather + (Far - GatherWay) / Fast);
	/** The white: nothing else is seen closer to the stop than White, nothing of it further than Clear. */
	constexpr double White = 32000., Clear = 90000.;
	/** The story goes on when it has flown away for so long; it is drawn for longer. */
	constexpr float GoneAfter = 45.f, DrawnFor = 190.f;
	/** The box somebody aboard is in, cm in the ship's space. */
	const FBox Hull(FVector(-15500., -9800., 420.), FVector(16600., 9800., 9900.));
	/** The platform on its back. */
	constexpr double Roof = 7200.;
	const TCHAR* const Meshes = TEXT("/Game/DragonsHeaven/Ship/Meshes/");
	/** The lamps of the city, whose light the paint knows: anything paler is half moonlight to it. */
	const FLinearColor Warm(1.f, 0.552f, 0.188f);

	FName StairName(FName Id) { return FName(*(TEXT("stair.") + Id.ToString())); }

	double Even(double X) { X = FMath::Clamp(X, 0., 1.); return X * X * X * (X * (6. * X - 15.) + 10.); }
	/** The way that comes of a speed that grows like Even. */
	double EvenWay(double X) { X = FMath::Clamp(X, 0., 1.); return X * X * X * X * (X * X - 3. * X + 2.5); }

	ADHAirship* Find(const UObject* Context)
	{
		const UWorld* W = Context ? Context->GetWorld() : nullptr;
		static TWeakObjectPtr<ADHAirship> Last;
		if (!W || (Last.IsValid() && Last->GetWorld() == W))
		{
			return W ? Last.Get() : nullptr;
		}
		// asked for by every shot in every frame: a world without a ship is looked through once a second only
		static TWeakObjectPtr<const UWorld> In;
		static double At = -1.;
		const double Now = FPlatformTime::Seconds();
		if (In.Get() == W && Now - At < 1.)
		{
			return nullptr;
		}
		In = W;
		At = Now;
		for (TActorIterator<ADHAirship> It(W); It; ++It)
		{
			Last = *It;
			return *It;
		}
		return nullptr;
	}

	void Order(const TArray<FString>& A, UWorld* W)
	{
		const FString What = A.Num() ? A[0].ToLower() : FString();
		ADHAirship* S = What == TEXT("come") ? ADHAirship::Summon(W) : ADHAirship::Get(W);
		if (!S)
		{
			UE_LOG(LogDHShip, Display, TEXT("no ship"));
			return;
		}
		const float N = A.Num() > 1 ? FCString::Atof(*A[1]) : 0.f;
		bool bOk = true;
		if (What == TEXT("off")) { bOk = S->TakeOff(); }
		else if (What == TEXT("back")) { bOk = S->TurnBack(N > 0.f ? N : 120.f); }
		else if (What == TEXT("leave")) { bOk = S->Leave(); }
		else if (What == TEXT("skip")) { S->Skip(N); }
		else if (What == TEXT("light")) { S->ReadLight(); }
		UE_LOG(LogDHShip, Display, TEXT("%s%s"), bOk ? TEXT("") : TEXT("NOT NOW. "), *S->Report());
	}
	FAutoConsoleCommandWithWorldAndArgs Command(TEXT("dh.Ship"), TEXT("come, off, back [seconds], leave, skip <seconds>, light, or nothing: what it does."), FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&Order));
}

// ---------------------------------------------------------------------------------------------- its beginnings
ADHAirship::ADHAirship()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;
	PrimaryActorTick.bHighPriority = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Root->SetMobility(EComponentMobility::Movable);
	RootComponent = Root;
	Sky = CreateDefaultSubobject<UDHShipSky>(TEXT("Sky"));
	Tanks = CreateDefaultSubobject<UDHShipTanks>(TEXT("Tanks"));
}

ADHAirship* ADHAirship::Get(const UObject* Context)
{
	return DHShipWay::Find(Context);
}

ADHAirship* ADHAirship::Summon(const UObject* Context)
{
	if (ADHAirship* S = Get(Context))
	{
		return S;
	}
	UWorld* W = Context ? Context->GetWorld() : nullptr;
	if (!W || !W->IsGameWorld())
	{
		return nullptr;
	}
	for (TActorIterator<ADHAirship> It(W); It; ++It)
	{
		return *It;
	}
	const ADHAirship* D = GetDefault<ADHAirship>();
	FActorSpawnParameters P;
	P.ObjectFlags |= RF_Transient;
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	return W->SpawnActor<ADHAirship>(D->Dock, FRotator(0., D->Heading, 0.), P);
}

void ADHAirship::BeginPlay()
{
	Super::BeginPlay();
	Before = GetActorTransform();
	ReadPieces(TEXT("ship.json"), false);
	if (FPaths::FileExists(FPaths::ProjectContentDir() / TEXT("DragonsHeaven/Data/ship_inside.json")))
	{
		ReadPieces(TEXT("ship_inside.json"), true);
	}
	if (Bulbs.IsEmpty())
	{
		ReadPieces(TEXT("airship.json"), true);
	}
	Dress(false);
	Engines = UDHEngineComponent::Fit(this, TEXT("Airship"), Root);
	Sky->Raise(Dock + FRotator(0., Heading, 0.).Vector() * DHShipWay::Far + FVector(0, 0, DHShipWay::Rise + DHShipWay::Climb));
	ReadLight();
	if (UDHStorySubsystem* S = UDHStorySubsystem::Get(this))
	{
		// the number on the screen is the flight itself, and the flight is written down with the story
		const TWeakObjectPtr<ADHAirship> Me(this);
		S->SetClock([Me] { return Me.IsValid() ? Me->SecondsToLanding() : -1.f; });
		S->Keep<FDHShipRecord>(TEXT("Ship"), [Me] { return Me.IsValid() ? Me->GetRecord() : FDHShipRecord(); }, [Me](const FDHShipRecord& R) { if (Me.IsValid()) { Me->Restore(R); } });
	}
	// one is heard from afar, the other only by those who are in it
	static const TCHAR* Names[] = {TEXT("SW_DH_LoopShip"), TEXT("SW_DH_LoopShipIn")};
	for (int32 I = 0; I < 2; ++I)
	{
		USoundBase* S = FDHStock::Sound(Names[I]);
		UAudioComponent* A = nullptr;
		if (S && I == 0)
		{
			USoundAttenuation* Fall = NewObject<USoundAttenuation>(this);
			Fall->Attenuation.bAttenuate = Fall->Attenuation.bSpatialize = true;
			Fall->Attenuation.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;
			Fall->Attenuation.dBAttenuationAtMax = -42.f;
			Fall->Attenuation.AttenuationShapeExtents = FVector(13000.f, 0, 0);
			Fall->Attenuation.FalloffDistance = 260000.f;
			A = UGameplayStatics::SpawnSoundAttached(S, Root, NAME_None, FVector(-9000., 0, 3000.), EAttachLocation::KeepRelativeOffset, false, 0.001f, 1.f, 0.f, Fall, nullptr, false);
		}
		else if (S)
		{
			A = UGameplayStatics::SpawnSound2D(this, S, 0.001f, 1.f, 0.f, nullptr, false, false);
		}
		Loops.Add(A);
	}
}

void ADHAirship::EndPlay(const EEndPlayReason::Type Reason)
{
	ClearWay(false);
	RestSun(false);
	Sky->Strike();
	Undress();
	for (UAudioComponent* A : Loops)
	{
		if (A)
		{
			A->Stop();
		}
	}
	if (const APlayerController* PC = GetWorld()->GetFirstPlayerController(); PC && PC->PlayerCameraManager && Tremble)
	{
		PC->PlayerCameraManager->StopCameraShake(Tremble, true);
	}
	for (const TWeakObjectPtr<ACharacter>& C : Aboard)
	{
		if (C.IsValid())
		{
			C->GetCharacterMovement()->bStayBasedInAir = false;
			C->GetCharacterMovement()->bBasedMovementIgnoreAttachedActors = false;
		}
	}
	Super::EndPlay(Reason);
}

// ---------------------------------------------------------------------------------------------- what it is made of
/** {"pieces": [{"mesh": "SM_DH_S_fore", "at": [x, y, z], "yaw": 0, "shown": true, "solid": false}], "lamps": [[x, y, z, reach, strength]]}, in metres.
 *  Of the inside only the lamps are read: its rooms hang there by UDHShipFrame. The plan of the decks has them as {"at", "power", "colour", "reach"}. */
void ADHAirship::ReadPieces(const TCHAR* File, bool bIn)
{
	FString Text;
	TSharedPtr<FJsonObject> O;
	const FString Path = FPaths::ProjectContentDir() / TEXT("DragonsHeaven/Data") / File;
	if (!FFileHelper::LoadFileToString(Text, *Path) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), O) || !O)
	{
		UE_LOG(LogDHShip, Warning, TEXT("%s is missing or cannot be read"), File);
		return;
	}
	const auto Point = [](const TArray<TSharedPtr<FJsonValue>>& A) { return A.Num() > 2 ? FVector(A[0]->AsNumber(), A[1]->AsNumber(), A[2]->AsNumber()) * 100. : FVector::ZeroVector; };
	const TArray<TSharedPtr<FJsonValue>>* List = nullptr;
	if (!bIn && O->TryGetArrayField(TEXT("pieces"), List))
	{
		for (const TSharedPtr<FJsonValue>& V : *List)
		{
			const TSharedPtr<FJsonObject> P = V->AsObject();
			FPiece& Q = Pieces.AddDefaulted_GetRef();
			Q.Mesh = P->GetStringField(TEXT("mesh"));
			const TArray<TSharedPtr<FJsonValue>>* At = nullptr;
			double Yaw = 0.;
			P->TryGetNumberField(TEXT("yaw"), Yaw);
			Q.At = FTransform(FRotator(0., Yaw, 0.), P->TryGetArrayField(TEXT("at"), At) ? Point(*At) : FVector::ZeroVector);
			Q.bSolid = bIn;
			P->TryGetBoolField(TEXT("solid"), Q.bSolid);
			P->TryGetBoolField(TEXT("shown"), Q.bShown);
			P->TryGetBoolField(TEXT("glass"), Q.bGlass);
			Q.bInside = bIn;
		}
	}
	if (O->TryGetArrayField(TEXT("lamps"), List))
	{
		for (const TSharedPtr<FJsonValue>& V : *List)
		{
			if (V->Type == EJson::Object)
			{
				const TSharedPtr<FJsonObject> P = V->AsObject();
				const TArray<TSharedPtr<FJsonValue>>* At = nullptr;
				double Power = 1., Reach = 15.;
				FString Colour;
				P->TryGetNumberField(TEXT("power"), Power);
				P->TryGetNumberField(TEXT("reach"), Reach);
				P->TryGetStringField(TEXT("colour"), Colour);
				if (P->TryGetArrayField(TEXT("at"), At))
				{
					// a lamp in a hall has further to shine than one in a cabin
					FString Room;
					P->TryGetStringField(TEXT("room"), Room);
					// red counts more in the eye of the paint, cold light less
					FLamp& B = Bulbs.AddDefaulted_GetRef();
					B.At = Point(*At);
					B.Reach = float(Reach) * 100.f;
					B.Tint = Colour == TEXT("cold") ? FLinearColor(0.62f, 0.84f, 1.f) : Colour == TEXT("green") ? FLinearColor(0.62f, 1.f, 0.70f) : Colour == TEXT("red") ? FLinearColor(1.f, 0.24f, 0.14f)
						: Colour == TEXT("fire") ? FLinearColor(1.f, 0.50f, 0.16f) : DHShipWay::Warm;
					B.Strength = Colour == TEXT("cold") || Colour == TEXT("green") ? 1.25f : Colour == TEXT("red") ? 0.65f : 1.f;
					B.Area = FName(*Room);
					B.bCold = Colour == TEXT("cold");
				}
				continue;
			}
			const TArray<TSharedPtr<FJsonValue>>& A = V->AsArray();
			if (A.Num() > 4)
			{
				Bulbs.Add({Point(A), float(A[3]->AsNumber()) * 100.f, 1.f, DHShipWay::Warm, NAME_None});
			}
		}
	}
	if (O->TryGetArrayField(TEXT("legs"), List))
	{
		for (const TSharedPtr<FJsonValue>& V : *List)
		{
			LegAt.Add(Point(V->AsArray()));
		}
	}
	if (O->TryGetArrayField(TEXT("ramp"), List)) { RampAt = Point(*List); }
	if (O->TryGetArrayField(TEXT("door"), List)) { DoorAt = Point(*List); }
}

void ADHAirship::Dress(bool bIn)
{
	const auto Full = [](const FString& Name) { return Name.StartsWith(TEXT("/")) ? Name : FString(DHShipWay::Meshes) + Name + TEXT(".") + Name; };
	const auto Make = [this, &Full](const FString& Name, const FTransform& At, bool bShown, bool bSolid) -> UStaticMeshComponent*
	{
		UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *Full(Name));
		if (!M)
		{
			UE_LOG(LogDHShip, Warning, TEXT("no mesh %s"), *Name);
			return nullptr;
		}
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
		C->SetMobility(EComponentMobility::Movable);
		C->SetStaticMesh(M);
		C->SetupAttachment(Root);
		C->SetRelativeTransform(At);
		if (bSolid)
		{
			C->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
			// brains, cover, shots and the search for ground ask for what does not move, and to whoever is aboard this does not
			C->SetCollisionObjectType(ECC_WorldStatic);
		}
		else
		{
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
		C->SetGenerateOverlapEvents(false);
		C->SetCanEverAffectNavigation(false);
		C->SetRenderCustomDepth(bShown);
		C->SetCustomDepthStencilValue(3);
		C->SetVisibility(bShown);
		C->bReceivesDecals = true;	// the marks of shots
		C->RegisterComponent();
		return C;
	};
	if (bIn && !bAsked)
	{
		// what is inside is fetched while she walks up to it
		TArray<FSoftObjectPath> Want;
		for (const FPiece& P : Pieces)
		{
			if (P.bInside)
			{
				Want.AddUnique(FSoftObjectPath(Full(P.Mesh)));
			}
		}
		bAsked = true;
		if (Want.Num())
		{
			Loading = UAssetManager::GetStreamableManager().RequestAsyncLoad(Want);
		}
		return;
	}
	if (bIn && Loading.IsValid() && !Loading->HasLoadCompleted() && !(IsFlying() || Holds(GetActorLocation())))
	{
		return;
	}
	int32 Made = 0;
	for (FPiece& P : Pieces)
	{
		if (P.bInside != bIn || P.Body.IsValid())
		{
			continue;
		}
		P.Body = Make(P.Mesh, P.At, P.bShown, P.bSolid);
		if (bIn && ++Made >= 3 && !IsFlying())
		{
			return;		// the rest in the next frames
		}
	}
	if (bIn)
	{
		bInside = true;
		return;
	}
	for (const FVector& At : LegAt)
	{
		Legs.Add(Make(TEXT("SM_DH_S_leg"), FTransform(At), true, true));
	}
	Ramp = Make(TEXT("SM_DH_S_ramp"), FTransform(RampAt), true, true);
	Door = Make(TEXT("SM_DH_S_door"), FTransform(DoorAt), true, true);
	Gear(0.f);
}

void ADHAirship::Undress()
{
	for (FPiece& P : Pieces)
	{
		if (P.bInside && P.Body.IsValid())
		{
			P.Body->DestroyComponent();
			P.Body.Reset();
		}
	}
	Loading.Reset();
	bInside = bAsked = false;
}

void ADHAirship::Bring(AActor* Who)
{
	if (Who && Who != this && Who->GetRootComponent())
	{
		Who->GetRootComponent()->SetMobility(EComponentMobility::Movable);
		Who->AttachToComponent(Root, FAttachmentTransformRules::KeepWorldTransform);
	}
}

/** Legs, ramp and door. */
void ADHAirship::Gear(float DeltaTime)
{
	const float Left = SecondsToLanding();
	const bool bStands = Leg == ELeg::Dock || Leg == ELeg::Down;
	const bool bLegs = bStands || (Leg == ELeg::Back && Left < 15.f) || ((Leg == ELeg::Out || Leg == ELeg::Away) && Clock < 5.f);
	const float Was = Open;
	Open = FMath::FInterpConstantTo(Open, bLegs ? 1.f : 0.f, DeltaTime, 0.14f);
	const float In = float(DHShipWay::Even(1. - Open));
	for (int32 I = 0; I < Legs.Num(); ++I)
	{
		if (Legs[I] && (Was != Open || DeltaTime <= 0.f))
		{
			if (FMath::Abs(LegAt[I].Y) > 3000.)
			{
				Legs[I]->SetRelativeLocation(LegAt[I] + FVector(0, 0, 500. * In));
				continue;
			}
			// four stand under the hold and the engine room, whose floor lies at 5 m: there is no room above them to be drawn up into.
			// They end below that floor and fold together against the hull; a foot nine metres high once stood on the crates of the hold
			constexpr double Under = 460., High = 900.;
			Legs[I]->SetRelativeLocation(FVector(LegAt[I].X, LegAt[I].Y, Under));
			Legs[I]->SetRelativeScale3D(FVector(1., 1., Under / High * FMath::Max(1. - In, 0.02)));
			Legs[I]->SetVisibility(In < 0.98f);
			Legs[I]->SetCollisionEnabled(In < 0.98f ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
		}
	}
	const float Mouth = Door ? FMath::Clamp(float((Door->GetRelativeLocation().Z - DoorAt.Z) / 1280.), 0.f, 1.f) : 0.f;
	const float To = DeltaTime > 0.f ? FMath::FInterpConstantTo(Mouth, bStands ? 1.f : 0.f, DeltaTime, 0.22f) : bStands ? 1.f : 0.f;
	if (Door && (To != Mouth || DeltaTime <= 0.f))
	{
		Door->SetRelativeLocation(DoorAt + FVector(0, 0, 1280. * To));
	}
	if (Ramp && (To != Mouth || DeltaTime <= 0.f))
	{
		const float Out = float(DHShipWay::Even(To));
		Ramp->SetRelativeLocationAndRotation(RampAt + FVector(-2700. * (1.f - Out), 0, -90. * (1.f - Out)), FRotator(-12.4f * FMath::Clamp(Out * 3.f - 2.f, 0.f, 1.f), 0, 0));
	}
}

// ---------------------------------------------------------------------------------------------- the flight
void ADHAirship::Course(float Seconds, double& Along, double& Up, float& Pace)
{
	using namespace DHShipWay;
	const double T = FMath::Max(Seconds, 0.f);
	const double G = (T - Go) / Gather;
	Along = G <= 1. ? double(Fast) * Gather * EvenWay(G) : GatherWay + (T - Go - Gather) * Fast;
	Pace = float(Fast * Even(G));
	Up = Rise * Even(T / RiseTime) + Climb * FMath::SmoothStep(0., ClimbOver, Along);
}

float ADHAirship::GetCover() const
{
	using namespace DHShipWay;
	double Away;
	if (Leg == ELeg::Out || Leg == ELeg::Back)
	{
		const float T = Leg == ELeg::Out ? Clock : Total - Clock;
		double Along, Up;
		float V;
		Course(T, Along, Up, V);
		Away = FMath::Abs(Along - Far);
	}
	else
	{
		return 0.f;
	}
	return float(1. - FMath::SmoothStep(White, Clear, Away));
}

float ADHAirship::SecondsToLanding() const
{
	return Leg == ELeg::Back ? FMath::Max(Total - Clock, 0.f) : Leg == ELeg::Down ? 0.f : -1.f;
}

bool ADHAirship::TakeOff()
{
	if (Leg != ELeg::Dock)
	{
		return false;
	}
	if (UDHSkySubsystem* S = UDHSkySubsystem::Get(this); S && S->GetStorm() > 0.05f)
	{
		S->CallStorm(false);
	}
	if (!bInside)
	{
		Dress(true);
	}
	Leg = ELeg::Out;
	Clock = 0.f;
	FDHStock::Play(this, TEXT("SW_DH_ShipLift"), ToWorld(FVector(-4000., 0, 3000.)), 1.f, 1.f, 260000.f);
	SetStage(EDHShipStage::Lifting);
	return true;
}

bool ADHAirship::TurnBack(float Seconds)
{
	if (Leg != ELeg::Out || Stage == EDHShipStage::Lifting)
	{
		return false;
	}
	// at least the way over land, and time enough behind the clouds that they close and open again
	Total = FMath::Max(Seconds, DHShipWay::Until + float(DHShipWay::Clear / DHShipWay::Fast) + 2.f);
	Clock = 0.f;
	Leg = ELeg::Back;
	double Along, Up;
	float V;
	Course(DHShipWay::Until, Along, Up, V);
	const FVector Stop = Dock + FRotator(0., Heading, 0.).Vector() * Along + FVector(0, 0, Up);
	SetParked(true);
	bTurned = true;
	Place(Stop, Heading + 180.f);
	SetStage(EDHShipStage::Returning);
	return true;
}

bool ADHAirship::Leave()
{
	if (Leg != ELeg::Down)
	{
		return false;
	}
	Leg = ELeg::Away;
	Clock = 0.f;
	FDHStock::Play(this, TEXT("SW_DH_ShipLift"), ToWorld(FVector(-4000., 0, 3000.)), 1.f, 1.f, 260000.f);
	SetStage(EDHShipStage::Leaving);
	return true;
}

EDHShipStage ADHAirship::Reckon() const
{
	const bool bWhite = GetCover() > 0.02f;
	switch (Leg)
	{
	case ELeg::Dock: return EDHShipStage::Docked;
	case ELeg::Out: return Clock < DHShipWay::RiseTime ? EDHShipStage::Lifting : bWhite ? EDHShipStage::CloudOut : Clock < DHShipWay::Until ? EDHShipStage::Crossing : EDHShipStage::Cruise;
	case ELeg::Back: return bWhite ? EDHShipStage::CloudBack : Total - Clock > DHShipWay::Until ? EDHShipStage::Returning : EDHShipStage::Approach;
	case ELeg::Down: return EDHShipStage::Landed;
	case ELeg::Away: return Clock < DHShipWay::GoneAfter ? EDHShipStage::Leaving : EDHShipStage::Gone;
	default: return EDHShipStage::Gone;
	}
}

void ADHAirship::SetStage(EDHShipStage To)
{
	if (Stage != To)
	{
		Stage = To;
		UE_LOG(LogDHShip, Display, TEXT("%s"), *Report());
		OnStage.Broadcast(To);
	}
}

/** What is true of the flight now. Said again and again rather than once: nobody has to be there at the right moment to hear it. */
void ADHAirship::Tell() const
{
	UDHStorySubsystem* S = UDHStorySubsystem::Get(this);
	if (!S || !S->IsLive())
	{
		return;
	}
	const auto Say = [S](bool bTrue, const TCHAR* Fact)
	{
		if (bTrue && !S->Has(Fact))
		{
			S->Say(Fact);
		}
	};
	Say(Stage == EDHShipStage::Docked, TEXT("ShipDocked"));
	Say(Leg == ELeg::Out && Stage != EDHShipStage::Lifting, TEXT("Airborne"));
	Say(Leg == ELeg::Out && bParked, TEXT("AtSea"));
	Say(Leg == ELeg::Back, TEXT("Turned"));
	Say(Stage == EDHShipStage::Landed, TEXT("Landed"));
	Say(Stage == EDHShipStage::Gone, TEXT("ShipGone"));
}

void ADHAirship::SetParked(bool bTo)
{
	if (bParked != bTo)
	{
		bParked = bTo;
		Sky->SetParked(bTo);
	}
}

/** Puts the ship somewhere with everybody aboard. */
void ADHAirship::Place(const FVector& At, float Yaw)
{
	const FTransform Was = GetActorTransform();
	const FTransform To(FRotator(0., Yaw, 0.), At);
	if (To.Equals(Was, 0.001))
	{
		return;
	}
	const FTransform Did = Was.Inverse() * To;
	const bool bJump = !To.GetRotation().Equals(Was.GetRotation(), 0.0001) || FVector::DistSquared(At, Was.GetLocation()) > FMath::Square(3000.);
	// Everybody aboard is set down again at his place in the ship, in every step. The engine's own way to carry people fails here: it sweeps them two
	// metres a frame into whoever has not been moved yet, and whoever jumps or falls has no floor to be carried by.
	TArray<TPair<ACharacter*, FTransform>, TInlineAllocator<160>> All;
	const auto Take = [&](ACharacter* C)
	{
		if (C && !C->GetAttachParentActor() && Holds(C->GetActorLocation(), bJump ? 0.f : 300.f))
		{
			All.Emplace(C, C->GetActorTransform() * Did);
		}
	};
	if (bJump)
	{
		for (TActorIterator<ACharacter> It(GetWorld()); It; ++It)
		{
			Take(*It);
		}
	}
	else
	{
		for (const TWeakObjectPtr<ACharacter>& C : Aboard)
		{
			Take(C.Get());
		}
	}
	// never as a moving thing in the eyes of physics: whoever lies on its floor would be dragged along by a floor that rushes at a hundred metres a second
	SetActorLocationAndRotation(At, To.GetRotation(), false, nullptr, ETeleportType::TeleportPhysics);
	for (const TPair<ACharacter*, FTransform>& P : All)
	{
		// Whoever hangs loose altogether is not teleported: with that the engine would lay all his limbs anew, by the pose of the last picture and round the
		// place his walker has when physics begins, and the walker goes after the hips in between. The two chase each other off the ship. His limbs follow below.
		const USkeletalMeshComponent* M = P.Key->GetMesh();
		const FBodyInstance* Hips = M ? M->GetBodyInstance() : nullptr;
		const bool bLoose = Hips && Hips->IsInstanceSimulatingPhysics();
		P.Key->SetActorLocationAndRotation(P.Value.GetLocation(), P.Value.GetRotation(), false, nullptr, bLoose ? ETeleportType::None : ETeleportType::TeleportPhysics);
		P.Key->GetCharacterMovement()->SaveBaseLocation();
		if (APlayerController* PC = bJump ? Cast<APlayerController>(P.Key->GetController()) : nullptr)
		{
			PC->SetControlRotation(PC->GetControlRotation() + FRotator(0., To.Rotator().Yaw - Was.Rotator().Yaw, 0.));
			if (PC->PlayerCameraManager)
			{
				PC->PlayerCameraManager->SetGameCameraCutThisFrame();
			}
		}
	}
	Step = bJump ? FVector::ZeroVector : At - Was.GetLocation();
	// limbs that hang loose belong to physics and to nobody's floor: they are carried along by hand, their own speeds stay what they are
	for (const TWeakObjectPtr<ACharacter>& C : Aboard)
	{
		USkeletalMeshComponent* M = C.IsValid() ? C->GetMesh() : nullptr;
		if (!M || !M->IsAnySimulatingPhysics())
		{
			continue;
		}
		for (FBodyInstance* B : M->Bodies)
		{
			if (B && B->IsInstanceSimulatingPhysics())
			{
				B->SetBodyTransform(B->GetUnrealWorldTransform() * Did, ETeleportType::TeleportPhysics);
			}
		}
	}
	OnMoved.Broadcast(Did);
}

void ADHAirship::Advance(float DeltaTime)
{
	using namespace DHShipWay;
	const FVector North = FRotator(0., Heading, 0.).Vector();
	double Along = 0., Up = 0., Moved = 0.;
	float V = 0.f;
	const float Had = Pace;
	switch (Leg)
	{
	case ELeg::Out:
	case ELeg::Back:
	{
		const bool bOut = Leg == ELeg::Out;
		if (!(bHeld && bParked))
		{
			Clock += DeltaTime;
		}
		if (!bOut && Clock >= Total)
		{
			Clock = Total;
		}
		const float T = bOut ? Clock : Total - Clock;
		Course(FMath::Min(T, Until), Along, Up, V);
		// the change is made at the middle of the white, whichever way it is flown
		const bool bSea = T >= Until;
		if (bSea != bParked)
		{
			SetParked(bSea);
		}
		if (bSea)
		{
			Moved = (bOut ? -1. : 1.) * North.Y * Fast * DeltaTime;		// the sky comes to meet it
		}
		Place(Dock + North * Along + FVector(0, 0, Up), GetActorRotation().Yaw);
		if (!bOut && Clock >= Total)
		{
			Leg = ELeg::Down;
			V = 0.f;
			FDHStock::Play(this, TEXT("SW_DH_ShipLand"), GetActorLocation(), 1.f, 1.f, 200000.f);
			FDHStock::Shake(this, GetActorLocation(), 0.55f, 40000.f, true);
		}
		break;
	}
	case ELeg::Away:
		Clock += DeltaTime;
		Course(Clock, Along, Up, V);
		Place(Dock + GetActorForwardVector() * Along + FVector(0, 0, Up), GetActorRotation().Yaw);
		if (Clock > DrawnFor)
		{
			Leg = ELeg::Gone;
			Destroy();
			return;
		}
		break;
	default:
		break;
	}
	Pace = V;
	Speed = DeltaTime > 0.f ? Step / DeltaTime : FVector::ZeroVector;
	// what the engines have to do: hold it up, and push it or hold it back
	const float Push = DeltaTime > 0.f ? FMath::Abs(Pace - Had) / DeltaTime / 400.f : 0.f;
	const bool bLow = IsFlying() && Up < Rise + 200.;
	const float Work = IsFlying() ? 0.38f + 0.45f * FMath::Min(Push, 1.f) + (bLow ? 0.55f : 0.f) : 0.05f;
	Rumble = FMath::FInterpTo(Rumble, Work, DeltaTime, 0.8f);
	if (Engines)
	{
		Engines->Drive(Rumble, 1.f, DeltaTime);
	}

	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const FVector Eye = PC && PC->PlayerCameraManager ? PC->PlayerCameraManager->GetCameraLocation() : FVector::ZeroVector;
	Sky->Show(GetCover(), Moved, Holds(Eye, 2500.f));
	if (bLow && Leg != ELeg::Dock)
	{
		// the sand is blown away from under it
		if (UDHDustSubsystem* Sand = UDHDustSubsystem::Get(this))
		{
			const float Near = 1.f - float(FMath::Clamp(Up / Rise, 0., 1.));
			if (FMath::FRand() < DeltaTime * 26.f * (0.25f + Near))
			{
				const float A = FMath::FRandRange(0.f, UE_TWO_PI);
				FVector G = ToWorld(FVector(FMath::Cos(A) * 14500., FMath::Sin(A) * 10500., 0.));
				G.Z = UDHDustSubsystem::Height(G.X, G.Y);
				Sand->Cloud(G, FMath::FRandRange(26.f, 52.f), FMath::FRandRange(9.f, 17.f), 0.35f + 0.5f * Near);
			}
		}
	}
	SetStage(Reckon());
}

void ADHAirship::Skip(float Seconds)
{
	// in steps, so that every change is made and told of in its order
	for (float T = 0.f; T < Seconds && IsValid(this); T += 0.1f)
	{
		Advance(0.1f);
	}
}

void ADHAirship::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Step = FVector::ZeroVector;
	// who is aboard is looked up twice a second only. After a game has been loaded in mid flight that was too late for her: the ship had gone on by forty metres
	const APlayerController* Hers = GetWorld()->GetFirstPlayerController();
	if (ACharacter* She = Hers && IsFlying() ? Cast<ACharacter>(Hers->GetPawn()) : nullptr; She && She->GetCharacterMovement() && !Aboard.Contains(She) && Holds(She->GetActorLocation()))
	{
		She->GetCharacterMovement()->bStayBasedInAir = true;
		She->GetCharacterMovement()->bBasedMovementIgnoreAttachedActors = true;
		Aboard.Add(She);
	}
	Advance(DeltaTime);
	if (Leg == ELeg::Gone)
	{
		Tell();
		return;
	}
	Gear(DeltaTime);
	Crew();
	Tell();
	SinceLook += DeltaTime;
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* P = PC ? PC->GetPawn() : nullptr;
	if (P && SinceLook > 0.2f)
	{
		SinceLook = 0.f;
		const double Away = FMath::Sqrt(DHShipWay::Hull.ComputeSquaredDistanceToPoint(ToShip(P->GetActorLocation())));
		if (!bInside && Away < 42000. && Leg != ELeg::Away)
		{
			Dress(true);
		}
		else if ((bInside || bAsked) && Away > 80000.)
		{
			Undress();
		}
	}
	else if (!bInside && bAsked && P && Loading.IsValid() && Loading->HasLoadCompleted())
	{
		Dress(true);
	}
	Lamps();
	Noise(DeltaTime);
}

// ---------------------------------------------------------------------------------------------- those aboard
bool ADHAirship::Holds(const FVector& World, float Slack) const
{
	return DHShipWay::Hull.ExpandBy(Slack).IsInsideOrOn(ToShip(World));
}

FVector ADHAirship::StepAt(const UObject* Context, const FVector& World)
{
	const ADHAirship* S = Get(Context);
	return S && !S->Step.IsZero() && S->Holds(World, 300.f) ? S->Step : FVector::ZeroVector;
}

FVector ADHAirship::SpeedAt(const UObject* Context, const FVector& World)
{
	const ADHAirship* S = Get(Context);
	return S && !S->Speed.IsZero() && S->Holds(World, 300.f) ? S->Speed : FVector::ZeroVector;
}

FVector ADHAirship::WindAt(const UObject* Context, const FVector& World, const FVector& Outside)
{
	const ADHAirship* S = Get(Context);
	if (!S || !S->Holds(World))
	{
		return Outside;
	}
	const FVector L = S->ToShip(World);
	if (L.Z < DHShipWay::Roof - 100.)
	{
		return Outside * 0.08f;                                                // a draught in the corridors
	}
	// up on the platform the ride itself blows; the back of the ship keeps most of it off
	return Outside * 0.6f - S->GetActorForwardVector() * FMath::Min(S->Pace * 0.12f, 1100.f);
}

ADHAirship* ADHAirship::Under(const AActor* Who)
{
	ADHAirship* S = Who ? Get(Who) : nullptr;
	return S && S->Holds(Who->GetActorLocation(), 100.f) ? S : nullptr;
}

/** The mountains stand in the world as great simple blocks that reach far above their peaks, and an unseen wall keeps wanderers from them. The ship passes through both,
	and whoever stands on it would be pushed off, or stopped in the middle of the air. */
void ADHAirship::ClearWay(bool bClear)
{
	if (bClear == bClearWay)
	{
		return;
	}
	bClearWay = bClear;
	if (!bClear)
	{
		for (const TWeakObjectPtr<AActor>& A : InTheWay)
		{
			if (A.IsValid())
			{
				A->SetActorEnableCollision(true);
			}
		}
		InTheWay.Reset();
		return;
	}
	const FVector Far = Dock + FRotator(0., Heading, 0.).Vector() * 1200000.;
	FBox Way(ForceInit);
	Way += Dock;
	Way += Far;
	Way = Way.ExpandBy(FVector(20000., 20000., 200000.));
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (*It == this || !It->GetActorEnableCollision() || !It->GetRootComponent())
		{
			continue;
		}
		FVector Middle, Half;
		It->GetActorBounds(true, Middle, Half);
		// as wide as a range of mountains and as high, and not as large as the sky
		if (Half.GetMax() > 250000. && Half.GetMax() < 1600000. && Middle.Z + Half.Z > 70000. && Way.Intersect(FBox::BuildAABB(Middle, Half)))
		{
			It->SetActorEnableCollision(false);
			InTheWay.Add(*It);
		}
	}
	UE_LOG(LogDHShip, Display, TEXT("%d great things are out of the way"), InTheWay.Num());
}

void ADHAirship::Crew()
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	ACharacter* She = PC ? Cast<ACharacter>(PC->GetPawn()) : nullptr;
	if (She && She->GetCharacterMovement())
	{
		const FVector At = She->GetActorLocation();
		const double Up = GetActorLocation().Z - Dock.Z;
		if (Holds(At))
		{
			if (She->GetCharacterMovement()->IsMovingOnGround())
			{
				Safe = ToShip(At);
				bSafe = true;
			}
		}
		else if (bSafe && IsFlying() && Up > 1500. && !She->GetAttachParentActor() && !Holds(At, 400.f))
		{
			// nobody falls into the sea: she finds herself where she last stood
			She->SetActorLocation(ToWorld(Safe) + FVector(0, 0, 4.), false, nullptr, ETeleportType::TeleportPhysics);
			She->GetCharacterMovement()->StopMovementImmediately();
			if (PC->PlayerCameraManager)
			{
				PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, 0.9f, FLinearColor::Black);
			}
			UE_LOG(LogDHShip, Display, TEXT("she fell overboard and is back"));
		}
		else if (Up <= 1500.)
		{
			bSafe = false;
		}
	}
	SinceCrew += GetWorld()->GetDeltaSeconds();
	if (SinceCrew < 0.4f)
	{
		return;
	}
	SinceCrew = 0.f;
	ClearWay(She && IsFlying() && Holds(She->GetActorLocation(), 2000.f));
	// a storm of sand belongs to the desert: none comes up while she is away with the ship, and one that blows when it casts off dies down
	SinceCalm += 0.4f;
	if (bClearWay && SinceCalm > 120.f)
	{
		SinceCalm = 0.f;
		if (UDHSkySubsystem* Weather = GetWorld()->GetSubsystem<UDHSkySubsystem>())
		{
			Weather->CallStorm(false);
		}
	}
	const auto Tell = [](ACharacter* C, bool bOn)
	{
		if (UCharacterMovementComponent* M = C ? C->GetCharacterMovement() : nullptr)
		{
			// a jump is a jump from the deck, and a door that flies along is not in the way
			M->bStayBasedInAir = bOn;
			M->bBasedMovementIgnoreAttachedActors = bOn;
		}
	};
	for (int32 I = Aboard.Num() - 1; I >= 0; --I)
	{
		if (!Aboard[I].IsValid() || !Holds(Aboard[I]->GetActorLocation(), 300.f))
		{
			Tell(Aboard[I].Get(), false);
			Aboard.RemoveAtSwap(I);
		}
	}
	for (TActorIterator<ACharacter> It(GetWorld()); It; ++It)
	{
		if (Holds(It->GetActorLocation()) && !Aboard.Contains(*It))
		{
			Tell(*It, true);
			Aboard.Add(*It);
		}
	}
}

// ---------------------------------------------------------------------------------------------- light and noise
void ADHAirship::Lamps()
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!PC || !PC->PlayerCameraManager)
	{
		return;
	}
	const bool bIn = bInside && Holds(PC->PlayerCameraManager->GetCameraLocation(), -60.f);
	// from inside the panes are not there, except for the rain that runs down on them
	const bool bWater = bIn && Sky->GetWet() > 0.01f;
	if (bIn && !PanePaint)
	{
		if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/DragonsHeaven/Sea/M_DH_SeaPane.M_DH_SeaPane")))
		{
			PanePaint = UMaterialInstanceDynamic::Create(M, this);
		}
	}
	if (bIn != bEyeIn || bWater != bRuns)
	{
		bEyeIn = bIn;
		bRuns = bWater;
		for (const FPiece& P : Pieces)
		{
			if (P.bGlass && P.Body.IsValid())
			{
				P.Body->SetVisibility(!bIn || (bWater && PanePaint));
				if (bWater && PanePaint)
				{
					for (int32 I = 0; I < P.Body->GetNumMaterials(); ++I)
					{
						P.Body->SetMaterial(I, PanePaint);
					}
				}
				else
				{
					P.Body->EmptyOverrideMaterials();
				}
			}
		}
	}
	if (bRuns && PanePaint)
	{
		PanePaint->SetScalarParameterValue(TEXT("Wet"), Sky->GetWet());
		PanePaint->SetScalarParameterValue(TEXT("Falls"), Sky->GetFalls());
	}
	if (Bulbs.IsEmpty())
	{
		return;
	}
	const FVector Eye = ToShip(PC->PlayerCameraManager->GetCameraLocation());
	const bool bNear = bInside && DHShipWay::Hull.ExpandBy(Leg == ELeg::Dock || Leg == ELeg::Down ? 6000. : 2500.).IsInside(Eye);
	if (Soft)
	{
		Soft->bEnabled = bIn;
	}
	// ---- what can be seen: where the eye is and where she is, and from there through every door that stands open
	TArray<FName> Now;
	if (bNear)
	{
		Areas(Eye, Now);
		if (const APawn* Her = PC->GetPawn())
		{
			if (const FVector At = ToShip(Her->GetActorLocation()); FVector::DistSquared(At, Eye) < FMath::Square(1500.))
			{
				Areas(At, Now);
			}
		}
		if (Now.IsEmpty() && !bIn && Open > 0.f)
		{
			Now.Add(TEXT("hold"));		// from outside, up the ramp into its mouth
		}
		if (Now.IsEmpty())
		{
			Now = InSight;		// in the thickness of a wall
		}
		if (!Frame.IsValid())
		{
			Frame = FindComponentByClass<UDHShipFrame>();
		}
		for (int32 Turn = 0; Turn < 2; ++Turn)
		{
			const int32 Known = Now.Num();
			const auto Through = [&](FName A, FName B, const FVector& At)
			{
				const int32 IA = Now.Find(A), IB = Now.Find(B);
				if ((IA != INDEX_NONE && IA < Known) != (IB != INDEX_NONE && IB < Known) && FVector::DistSquared(At, Eye) < FMath::Square(Light.Door))
				{
					Now.AddUnique(IA != INDEX_NONE && IA < Known ? B : A);
				}
			};
			if (Frame.IsValid())
			{
				for (const UDHShipFrame::FLeaf& L : Frame->GetLeaves())
				{
					if (!L.bHatch && L.Open > 0.02f)
					{
						Through(L.Door.bStair ? DHShipWay::StairName(L.Door.A) : L.Door.A, L.Door.B, L.Door.From);
					}
				}
			}
			for (const FGap& G : Gaps)
			{
				Through(G.A, G.B, G.At);
			}
		}
	}
	InSight = Now;
	// a room without a window has no use for the sun; it comes back in the picture in which a door to one with a window opens
	const bool bShut = bIn && !InSight.IsEmpty() && !InSight.ContainsByPredicate([this](FName A) { return A.IsNone() || Light.Sky.Contains(A) || (Open > 0.f && Light.Ways.Contains(A)); });
	Closed = bShut ? Closed + GetWorld()->GetDeltaSeconds() : 0.f;
	RestSun(Closed > 0.5f);
	const bool bLeap = FVector::DistSquared(Eye, LastEye) > FMath::Square(1200.);
	LastEye = Eye;

	// ---- all their lamps burn, those of the nearest rooms first if there are too many
	TArray<TPair<double, int32>, TInlineAllocator<128>> Want;
	for (int32 I = 0; I < Bulbs.Num(); ++I)
	{
		if (const int32 Rank = InSight.Find(Bulbs[I].Area); Rank != INDEX_NONE)
		{
			if (const double D = FVector::Dist(Bulbs[I].At, Eye); D < 9000. + Bulbs[I].Reach)
			{
				Want.Emplace(D + Rank * 1500., I);
			}
		}
	}
	Want.Sort([](const TPair<double, int32>& A, const TPair<double, int32>& B) { return A.Key < B.Key; });
	TBitArray<> Burns(false, Bulbs.Num());
	for (int32 I = 0; I < FMath::Min(Want.Num(), Light.Most); ++I)
	{
		Burns[Want[I].Value] = true;
	}
	const float Rate = bLeap ? 1.f : GetWorld()->GetDeltaSeconds() / FMath::Max(Light.Fade, 0.01f);
	const UDHSkySubsystem* Day = UDHSkySubsystem::Get(this);
	const float Gain = FMath::Lerp(Light.Day, 1.f, Day ? Day->GetNight() : 0.f);
	if (SoftPaint)
	{
		// the paint lets the open sky fall into every shadow. In a room there is none: by day the shade is as much darker here as Shade says. A colour as dark as
		// this one takes light away and leaves the hue of the thing itself; at night the lamps leave a cool shade, but not the blue of the desert under the moon
		const float Late = Day ? Day->GetNight() : 0.f;
		// every room has its own; from one to the next they pass over into each other
		if (Keys)
		{
			const UDHShipLight::FLook& To = Keys->LookOf(InSight.Num() ? InSight[0] : NAME_None);
			const float Over = bLeap ? 1.f : FMath::Min(GetWorld()->GetDeltaSeconds() / 0.6f, 1.f);
			Light.Shade = FMath::Lerp(Light.Shade, To.Shade, Over);
			Light.ShadeNight = FMath::Lerp(Light.ShadeNight, To.ShadeNight, Over);
			Light.Dusk = FMath::Lerp(Light.Dusk, To.Dusk, Over);
			Light.DuskNight = FMath::Lerp(Light.DuskNight, To.DuskNight, Over);
			Light.Tint = FMath::Lerp(Light.Tint, To.Tint, Over);
		}
		SoftPaint->SetScalarParameterValue(TEXT("CoolMech"), FMath::Lerp(Light.Shade, Light.ShadeNight, Late));
		SoftPaint->SetVectorParameterValue(TEXT("ShadeMech"), FMath::Lerp(Light.Dusk * 0.01f, Light.DuskNight, Late));
		SoftPaint->SetVectorParameterValue(TEXT("LampTint"), Light.Tint);
	}
	PaintRooms(false);
	if (Keys)
	{
		Keys->Burn(InSight, Eye, GetWorld()->GetDeltaSeconds(), bLeap, Day ? Day->GetNight() : 0.f, Gain, Light.Sky, Light.Window);
	}
	for (int32 Turn = 0; Turn < 2; ++Turn)		// first those that go out: they leave their light to others
	{
		for (int32 I = 0; I < Bulbs.Num(); ++I)
		{
			FLamp& B = Bulbs[I];
			if (bool(Burns[I]) != (Turn == 1) || (!Burns[I] && B.Light == INDEX_NONE))
			{
				continue;
			}
			B.On = FMath::Clamp(B.On + (Burns[I] ? Rate : -Rate), 0.f, 1.f);
			if (B.Light == INDEX_NONE)
			{
				if (Idle.IsEmpty())
				{
					UPointLightComponent* L = NewObject<UPointLightComponent>(this);
					L->SetMobility(EComponentMobility::Movable);
					L->SetupAttachment(Root);
					L->SetCastShadows(false);
					L->SetIntensityUnits(ELightUnits::Unitless);
					L->bUseInverseSquaredFalloff = false;
					L->LightFalloffExponent = 2.2f;
					L->SetIntensity(0.f);
					L->SetVisibility(false);
					L->RegisterComponent();
					Idle.Add(Lights.Add(L));
				}
				B.Light = Idle.Pop();
				UPointLightComponent* L = Lights[B.Light];
				L->SetRelativeLocation(B.At);
				L->SetAttenuationRadius(B.Reach);
				L->SetLightColor(B.Tint);
				L->SetVisibility(true);
			}
			UPointLightComponent* L = Lights[B.Light];
			if (const float To = B.Strength * Gain * (Keys ? Keys->Fill(I) : 1.f) * B.On * B.On * (3.f - 2.f * B.On); FMath::Abs(L->Intensity - To) > 0.002f)
			{
				L->SetIntensity(To);
			}
			if (B.On <= 0.f)
			{
				L->SetVisibility(false);
				Idle.Add(B.Light);
				B.Light = INDEX_NONE;
			}
		}
	}
}

void ADHAirship::Areas(const FVector& At, TArray<FName>& Out) const
{
	const FDHShipPlan& Plan = FDHShipPlan::Get();
	const int32 Known = Out.Num();
	for (const TPair<FName, FBox>& S : Houses)
	{
		if (S.Value.IsInside(At))
		{
			Out.AddUnique(S.Key);
			return;
		}
	}
	if (const FDHShipRoom* R = Plan.RoomAt(At))
	{
		Out.AddUnique(R->Id);
	}
	// one looks out of the cage of a lift, and down the shaft of a ladder
	for (const FDHShipLift& L : Plan.Lifts)
	{
		if (FMath::Abs(At.X - L.At.X) < L.Size.X * 0.5 + 20. && FMath::Abs(At.Y - L.At.Y) < L.Size.Y * 0.5 + 20. && L.Floors.Num() && At.Z > L.Floors[0] - 50. && At.Z < L.Floors.Last() + 500.)
		{
			for (int32 I = 0; I < FMath::Min(L.Rooms.Num(), L.Floors.Num()); ++I)
			{
				if (FMath::Abs(L.Floors[I] + 150. - At.Z) < 700.)
				{
					Out.AddUnique(L.Rooms[I]);
				}
			}
		}
	}
	for (const FDHShipLadder& L : Plan.Ladders)
	{
		if (FVector::DistSquared2D(At, L.Low) < FMath::Square(250.) && At.Z > L.Low.Z - 50. && At.Z < L.High.Z + 250.)
		{
			Out.AddUnique(L.A);
			Out.AddUnique(L.B);
		}
	}
	if (Out.Num() > Known)
	{
		return;
	}
	// in a shaft light comes in through the covers
	for (const FDHShipVent& V : Plan.Vents)
	{
		for (const FIntPoint& L : V.Lines)
		{
			if (FMath::PointDistToSegmentSquared(At, V.Points[L.X], V.Points[L.Y]) < FMath::Square(160.))
			{
				for (const FDHShipVent::FOpening& O : V.Openings)
				{
					if (FVector::DistSquared(O.Wall, At) < FMath::Square(1800.))
					{
						Out.AddUnique(O.Room);
					}
				}
				break;
			}
		}
	}
}

void ADHAirship::RestSun(bool bRest)
{
	if (bRest == Resting.IsValid())
	{
		return;
	}
	if (bRest)
	{
		for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It)
		{
			if (ULightComponent* L = It->GetLightComponent(); L && L->IsVisible())
			{
				Resting = L;
				L->SetVisibility(false);
				break;
			}
		}
		return;
	}
	Resting->SetVisibility(true);
	Resting.Reset();
}

void ADHAirship::PaintRooms(bool bAgain)
{
	if (!Keys || !Frame.IsValid())
	{
		return;
	}
	for (const FName Room : InSight)
	{
		const UDHShipLight::FLook& Look = Keys->LookOf(Room);
		UStaticMeshComponent* Body = Frame->Drawn(Room);
		UMaterialInstanceDynamic* M = Body ? Cast<UMaterialInstanceDynamic>(Body->GetMaterial(0)) : nullptr;
		if (!Body || (M ? !bAgain : !Look.IsPainted()))
		{
			continue;
		}
		const FDHShipRoom* R = FDHShipPlan::Get().Rooms.FindByPredicate([Room](const FDHShipRoom& Q) { return Q.Id == Room; });
		if (M = M ? M : Body->CreateDynamicMaterialInstance(0); M && R)
		{
			// the fourth number of the floor: how high it lies, in metres of the ship
			M->SetVectorParameterValue(TEXT("Palette"), FLinearColor(Look.Rich, Look.Ochre, Look.Vary, Look.FloorMuch));
			M->SetVectorParameterValue(TEXT("FloorHue"), FLinearColor(Look.Floor.R, Look.Floor.G, Look.Floor.B, R->Box.Min.Z * 0.01));
		}
	}
}

void ADHAirship::ReadLight()
{
	FString Text;
	TSharedPtr<FJsonObject> O;
	if (FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("DragonsHeaven/Data/ship_light.json"))) && FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), O) && O)
	{
		const auto Read = [&O](const TCHAR* Name, float& To) { double V = To; O->TryGetNumberField(Name, V); To = float(V); };
		Read(TEXT("dark"), Light.Dark);
		Read(TEXT("bright"), Light.Bright);
		Read(TEXT("day"), Light.Day);
		Read(TEXT("fade"), Light.Fade);
		Read(TEXT("door"), Light.Door);
		Read(TEXT("stairs"), Light.Stairs);
		Read(TEXT("calm"), Light.Calm);
		Read(TEXT("window"), Light.Window);
		Read(TEXT("shade"), Light.Shade);
		Read(TEXT("shade_night"), Light.ShadeNight);
		O->TryGetNumberField(TEXT("most"), Light.Most);
		const auto Hue = [&O](const TCHAR* Name, FLinearColor& To)
		{
			const TArray<TSharedPtr<FJsonValue>>* T = nullptr;
			if (O->TryGetArrayField(Name, T) && T->Num() > 2)
			{
				To = FLinearColor((*T)[0]->AsNumber(), (*T)[1]->AsNumber(), (*T)[2]->AsNumber());
			}
		};
		Hue(TEXT("tint"), Light.Tint);
		Hue(TEXT("cold"), Light.Cold);
		Hue(TEXT("shade_hue"), Light.Dusk);
		Hue(TEXT("shade_night_hue"), Light.DuskNight);
		const auto Names = [&O](const TCHAR* Name, TArray<FName>& To)
		{
			TArray<FString> Q;
			if (O->TryGetStringArrayField(Name, Q))
			{
				To.Reset();
				for (const FString& N : Q)
				{
					To.Add(FName(*N));
				}
			}
		};
		Names(TEXT("sky"), Light.Sky);
		Names(TEXT("ways"), Light.Ways);
	}
	Level();
	if (O && Bulbs.Num())
	{
		if (!Keys)
		{
			Keys = NewObject<UDHShipLight>(this);
			Keys->RegisterComponent();
		}
		TArray<UDHShipLight::FLamp> Lamps;
		for (const FLamp& B : Bulbs)
		{
			Lamps.Add({B.At, B.Area, B.Tint, B.Level});
		}
		Keys->Read(*O, Lamps, true);
		PaintRooms(true);
	}
	if (!Soft)
	{
		if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/DragonsHeaven/Materials/PP_DH_PaintWorld.PP_DH_PaintWorld")))
		{
			SoftPaint = UMaterialInstanceDynamic::Create(M, this);
			Soft = NewObject<UPostProcessComponent>(this);
			Soft->SetupAttachment(Root);
			Soft->bUnbound = true;
			Soft->bEnabled = false;
			Soft->Priority = 10.f;		// as in the hall of the guild
			Soft->Settings.AddBlendable(SoftPaint, 1.f);
			Soft->RegisterComponent();
		}
	}
	if (SoftPaint)
	{
		SoftPaint->SetScalarParameterValue(TEXT("Calm"), Light.Calm);
		SoftPaint->SetVectorParameterValue(TEXT("LampTint"), Light.Tint);
	}
}

void ADHAirship::Level()
{
	const FDHShipPlan& Plan = FDHShipPlan::Get();
	if (Gaps.IsEmpty())
	{
		for (const FDHShipDoor& D : Plan.Ship.Doors)
		{
			if (D.bStair && D.Lock.Id.IsNone())
			{
				Gaps.Add({DHShipWay::StairName(D.A), D.B, D.From});
			}
		}
		// the stair houses have no lamps in the plan: one over every second landing. How large they are, their walls and floors tell
		for (const auto& [Deck, Boxes] : Plan.Ship.Solid)
		{
			for (const FDHShipBox& B : Boxes)
			{
				if (B.Of.IsNone() || (B.Kind != DHShipSolid::Wall && B.Kind != DHShipSolid::Floor) || B.Pitch || !B.Of.ToString().StartsWith(TEXT("stair.")))
				{
					continue;
				}
				TPair<FName, FBox>* H = Houses.FindByPredicate([&B](const TPair<FName, FBox>& Q) { return Q.Key == B.Of; });
				FBox& Whole = (H ? *H : Houses.Emplace_GetRef(B.Of, FBox(ForceInit))).Value;
				Whole += FBox::BuildAABB(B.At, B.Size * 0.5);
			}
		}
		for (const TPair<FName, FBox>& H : Houses)
		{
			const FVector Mid = H.Value.GetCenter();
			int32 Side = 1;
			for (double Z = H.Value.Min.Z; Z < H.Value.Max.Z - 250.; Z += 500., Side = -Side)
			{
				FLamp& B = Bulbs.AddDefaulted_GetRef();
				B.At = FVector(Mid.X + Side * (H.Value.GetExtent().X - 130.), Mid.Y, FMath::Min(Z + 350., H.Value.Max.Z - 60.));
				B.Reach = 1000.f;
				B.Strength = 1.f;
				B.Tint = DHShipWay::Warm;
				B.Area = H.Key;
			}
		}
		for (FLamp& B : Bulbs)
		{
			if (B.Area.IsNone())
			{
				const FDHShipRoom* R = Plan.RoomAt(B.At);
				B.Area = R ? R->Id : NAME_None;
			}
			B.Weight = B.Strength;
		}
	}
	TMap<FName, TArray<int32>> Of;
	for (int32 I = 0; I < Bulbs.Num(); ++I)
	{
		Of.FindOrAdd(Bulbs[I].Area).Add(I);
		Bulbs[I].Strength = Light.Stairs;
		if (Bulbs[I].bCold)
		{
			Bulbs[I].Tint = Light.Cold;
		}
	}
	for (const FDHShipRoom& R : Plan.Rooms)
	{
		const TArray<int32>* Mine = Of.Find(R.Id);
		if (!Mine)
		{
			continue;
		}
		// what one unit in every lamp makes of the floor, at places all over it; the one in the middle counts
		TArray<double> Floor;
		for (double X = R.Box.Min.X + 100.; X < R.Box.Max.X; X += 250.)
		{
			for (double Y = R.Box.Min.Y + 100.; Y < R.Box.Max.Y; Y += 250.)
			{
				double Sum = 0.;
				for (const int32 I : *Mine)
				{
					const FVector D = Bulbs[I].At - FVector(X, Y, R.Box.Min.Z);
					const double Far = D.Size(), Q = 1. - FMath::Square(Far / Bulbs[I].Reach);
					Sum += Q > 0. && D.Z > 0. ? FMath::Pow(Q, 2.2) * D.Z / Far / UE_DOUBLE_PI : 0.;
				}
				Floor.Add(Sum);
			}
		}
		Floor.Sort();
		const float Power = FMath::Min(float((Light.Dark + Light.Bright * R.Light) / FMath::Max(Floor[Floor.Num() / 2], 0.05)), 3.4f);
		for (const int32 I : *Mine)
		{
			Bulbs[I].Strength = Power * Bulbs[I].Weight;
			Bulbs[I].Level = Light.Dark + Light.Bright * R.Light;
		}
	}
}

void ADHAirship::Noise(float DeltaTime)
{
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!PC || !PC->PlayerCameraManager)
	{
		return;
	}
	const bool bIn = Holds(PC->PlayerCameraManager->GetCameraLocation(), 200.f);
	if (Loops.IsValidIndex(0) && Loops[0])
	{
		Loops[0]->SetVolumeMultiplier(FMath::Max((bIn ? 0.22f : 1.f) * FMath::Min(Rumble, 1.1f), 0.001f));
		Loops[0]->SetPitchMultiplier(0.72f + 0.40f * Rumble);
	}
	if (Loops.IsValidIndex(1) && Loops[1])
	{
		const float Now = Loops[1]->VolumeMultiplier;
		Loops[1]->SetVolumeMultiplier(FMath::Max(FMath::FInterpTo(Now, bIn ? 0.16f + 0.62f * Rumble : 0.f, DeltaTime, 2.f), 0.001f));
		Loops[1]->SetPitchMultiplier(0.84f + 0.22f * Rumble);
	}
	const bool bShiver = bIn && IsFlying();
	if (bShiver && !Tremble)
	{
		Tremble = PC->PlayerCameraManager->StartCameraShake(UDHTremble::StaticClass(), 1.f);
	}
	else if (!bShiver && Tremble)
	{
		PC->PlayerCameraManager->StopCameraShake(Tremble, false);
		Tremble = nullptr;
	}
	if (Tremble)
	{
		// felt when it lifts and brakes, hardly at all on the way
		Tremble->ShakeScale = FMath::Square(FMath::Max(Rumble - 0.22f, 0.f)) * 1.6f + 0.35f * GetCover();
	}
	// brush and pen are pinned to the walls instead of the desert (Content/Python/dh_ship.py)
	static TWeakObjectPtr<UMaterialParameterCollection> Paints;
	if (!Paints.IsValid())
	{
		Paints = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/DragonsHeaven/Materials/MPC_DH_Graphics.MPC_DH_Graphics"));
	}
	if (Paints.IsValid())
	{
		const FVector A = GetActorLocation();
		const bool bPin = Leg != ELeg::Dock || bIn;
		UKismetMaterialLibrary::SetVectorParameterValue(this, Paints.Get(), TEXT("Ride"), FLinearColor(A.X, A.Y, A.Z, bPin ? 21000.f : 0.f));
	}
}

void UDHTremblePattern::UpdateShakePatternImpl(const FCameraShakePatternUpdateParams& Params, FCameraShakePatternUpdateResult& R)
{
	Age += Params.DeltaTime;
	const float K = Params.GetTotalScale();
	const auto N = [this](float Lane, float Rate) { return FMath::PerlinNoise1D(Lane * 23.7f + Age * Rate); };
	R.Rotation = FRotator(0.10f * N(1, 13.f) + 0.16f * N(2, 1.1f), 0.06f * N(3, 11.f), 0.08f * N(4, 9.f) + 0.22f * N(5, 0.7f)) * K;
	R.Location = FVector(0.f, 0.5f * N(6, 12.f), 0.9f * N(7, 15.f)) * K;
}

UDHTremble::UDHTremble(const FObjectInitializer& O) : Super(O.SetDefaultSubobjectClass(TEXT("RootShakePattern"), UDHTremblePattern::StaticClass()))
{
	bSingleInstance = true;
}

// ---------------------------------------------------------------------------------------------- the saved game
FDHShipRecord ADHAirship::GetRecord() const
{
	FDHShipRecord R;
	R.Leg = uint8(Leg);
	R.Clock = Clock;
	R.Total = Total;
	R.bTurned = bTurned;
	return R;
}

void ADHAirship::Restore(const FDHShipRecord& Record)
{
	Leg = ELeg(FMath::Min(Record.Leg, uint8(ELeg::Gone)));
	Clock = Record.Clock;
	Total = Record.Total;
	bTurned = Record.bTurned;
	bHeld = false;
	double Along = 0., Up = 0.;
	Pace = 0.f;
	const float T = Leg == ELeg::Out || Leg == ELeg::Away ? Clock : Leg == ELeg::Back ? Total - Clock : 0.f;
	const bool bSea = (Leg == ELeg::Out || Leg == ELeg::Back) && T >= DHShipWay::Until;
	Course(Leg == ELeg::Away ? T : FMath::Min(T, DHShipWay::Until), Along, Up, Pace);
	const float Yaw = Heading + (bTurned ? 180.f : 0.f);
	SetParked(bSea);
	Place(Dock + FRotator(0., Leg == ELeg::Away ? Yaw : Heading, 0.).Vector() * Along + FVector(0, 0, Up), Yaw);
	Open = Leg == ELeg::Dock || Leg == ELeg::Down ? 1.f : 0.f;
	Gear(0.f);
	Stage = Reckon();
	if (IsFlying())
	{
		Dress(true);
		Dress(true);
	}
	UE_LOG(LogDHShip, Display, TEXT("restored: %s"), *Report());
}

FString ADHAirship::Report() const
{
	const FVector A = GetActorLocation() / 100.;
	const FString In = FString::JoinBy(InSight, TEXT(" "), [](FName N) { return N.ToString(); });
	int32 Shown = 0;
	for (const FPiece& P : Pieces)
	{
		Shown += P.Body.IsValid() ? 1 : 0;
	}
	return FString::Printf(TEXT("ship: %s, clock %.1f of %.1f, at %.0f %.0f %.0f, yaw %.0f, pace %.0f m/s, %s, cover %.2f, to landing %.1f, pieces %d of %d, aboard %d, rumble %.2f, %d lamps burn in %s; %s"),
		*StaticEnum<EDHShipStage>()->GetNameStringByValue(int64(Stage)), Clock, Total, A.X, A.Y, A.Z, GetActorRotation().Yaw, Pace / 100.f, bParked ? TEXT("the sky moves") : TEXT("it moves"), GetCover(),
		SecondsToLanding(), Shown, Pieces.Num(), Aboard.Num(), Rumble, Lights.Num() - Idle.Num(), *In, *Sky->Report());
}
