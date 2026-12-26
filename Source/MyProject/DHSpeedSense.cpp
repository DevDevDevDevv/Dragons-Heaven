#include "DHSpeedSense.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "DHBlast.h"
#include "DHDriveSound.h"
#include "DHHoverMovementComponent.h"
#include "DHHoverVehicle.h"
#include "DHMech.h"
#include "DHMechDuel.h"
#include "DHSky.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "JsonObjectConverter.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

DEFINE_LOG_CATEGORY_STATIC(LogDHFeel, Log, All);

// ---------------------------------------------------------------------------------------------- the numbers
static TSharedPtr<FJsonObject> DHFeelBook;
static bool bDHFeelRead = false;
static TArray<TWeakObjectPtr<AActor>> DHFeelAlive;

static void DHFeelSet(UObject* What, const FString& Section)
{
	const TSharedPtr<FJsonObject>* O = nullptr;
	if (What && DHFeelBook && DHFeelBook->TryGetObjectField(Section, O) && O && O->IsValid())
	{
		if (!FJsonObjectConverter::JsonObjectToUStruct(O->ToSharedRef(), What->GetClass(), What))
		{
			UE_LOG(LogDHFeel, Error, TEXT("feel.json: section %s does not fit"), *Section);
		}
	}
}

static void DHFeelGive(AActor* Who)
{
	TArray<const UClass*> Line;
	for (const UClass* C = Who->GetClass(); C && C != AActor::StaticClass(); C = C->GetSuperClass())
	{
		Line.Insert(C, 0);
	}
	TInlineComponentArray<UActorComponent*> Parts(Who);
	for (const UClass* C : Line)
	{
		const FString Name = C->GetName();
		DHFeelSet(Who, Name);
		for (UActorComponent* Part : Parts)
		{
			DHFeelSet(Part, Name + TEXT(".") + Part->GetName());
		}
	}
}

void FDHFeel::Read()
{
	bDHFeelRead = true;
	FString Text;
	TSharedPtr<FJsonObject> O;
	if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("DragonsHeaven/Data/feel.json"))) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), O) || !O)
	{
		UE_LOG(LogDHFeel, Error, TEXT("feel.json cannot be read; what was there before stays"));
		return;
	}
	DHFeelBook = O;
	DHFeelAlive.RemoveAll([](const TWeakObjectPtr<AActor>& A) { return !A.IsValid(); });
	for (const TWeakObjectPtr<AActor>& A : DHFeelAlive)
	{
		DHFeelGive(A.Get());
	}
	UE_LOG(LogDHFeel, Display, TEXT("feel.json: %d sections, given to %d"), O->Values.Num(), DHFeelAlive.Num());
}

void FDHFeel::Apply(AActor* Who)
{
	if (!bDHFeelRead)
	{
		Read();
	}
	if (Who)
	{
		if (DHFeelAlive.Num() > 400)
		{
			DHFeelAlive.RemoveAll([](const TWeakObjectPtr<AActor>& A) { return !A.IsValid(); });
		}
		DHFeelAlive.AddUnique(Who);
		DHFeelGive(Who);
	}
}

float FDHFeel::Air(const TCHAR* Name, float Else)
{
	const TSharedPtr<FJsonObject>* O = nullptr;
	double V = Else;
	return DHFeelBook && DHFeelBook->TryGetObjectField(TEXT("Air"), O) && (*O)->TryGetNumberField(Name, V) ? static_cast<float>(V) : Else;
}

static FAutoConsoleCommand DHFeelReload(TEXT("dh.FeelReload"), TEXT("Reads feel.json again and gives it to everything that moves"), FConsoleCommandDelegate::CreateStatic(&FDHFeel::Read));

// ---------------------------------------------------------------------------------------------- the view
void FDHSpeedRide::Step(const FDHSpeedLook& L, float Share, float Push, float Turn, float DeltaTime)
{
	if (DeltaTime <= 0.f)
	{
		return;
	}
	// the push of a body on springs trembles: only what lasts moves the view
	Smooth = FMath::Lerp(Smooth, FMath::Clamp(Push / FMath::Max(L.FullPush, 1.f), -1.3f, 1.3f), 1.f - FMath::Exp(-12.f * DeltaTime));
	const float S = FMath::Clamp(Share, 0.f, 1.4f), K = L.Quick * L.Quick, D = 2.f * L.Quick;
	Wide.Step(L.Widen * FMath::Pow(S, L.Late) + L.WidenPush * Smooth, K, D, DeltaTime);
	Back.Step(Smooth > 0.f ? L.Trail * Smooth : L.Gather * Smooth, K, D, DeltaTime);
	Low.Step(L.Lower * S * S, K, D, DeltaTime);
	Roll.Step(L.Lean * FMath::Clamp(Turn, -1.2f, 1.2f) * FMath::Min(S * 1.2f, 1.f), K, D, DeltaTime);
}

// ---------------------------------------------------------------------------------------------- the air that goes by
FString UDHSpeedSense::Report() const
{
	return FString::Printf(TEXT("speed %.0f cm/s, share %.2f, grains %.2f"), Pace, Share, Shown);
}

void UDHSpeedSense::Hide()
{
	if (Drawn && Drawn->IsVisible())
	{
		Drawn->SetVisibility(false);
	}
	Shown = 0.f;
}

void UDHSpeedSense::Passed(const FVector& At, float Closeness, float Side)
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const float K = FDHFeel::Air(TEXT("PassNudge"), 14.f) * FMath::Clamp(Closeness, 0.f, 1.f) * FMath::Min(Share, 1.3f);
	if (ADHMech* M = PC ? Cast<ADHMech>(PC->GetPawn()) : nullptr)
	{
		M->Passed(Side, K);
	}
	else if (ADHHoverVehicle* H = PC ? Cast<ADHHoverVehicle>(PC->GetPawn()) : nullptr)
	{
		H->Passed(Side, K);
	}
}

void UDHSpeedSense::Place(FGrain& G, const FVector& Eye, const FVector& Way, float Floor, bool bAnywhere) const
{
	// in a tube round the way the eye goes: near enough to rush past, never so near that one of them fills the picture
	const FVector Side = FVector::CrossProduct(FVector::UpVector, Way).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector), Up = FVector::CrossProduct(Way, Side);
	const float A = FMath::FRandRange(0.f, UE_TWO_PI), R = FMath::Lerp(260.f, 2100.f, FMath::Sqrt(FMath::FRand()));
	G.P = Eye + Way * (bAnywhere ? FMath::FRandRange(0.f, 7000.f) : FMath::FRandRange(4500.f, 7000.f)) + Side * (FMath::Cos(A) * R) + Up * (FMath::Sin(A) * R * 0.55f);
	if (G.P.Z < Floor)
	{
		// most of what flies is just over the sand
		G.P.Z = Floor + FMath::Square(FMath::FRand()) * 320.f;
	}
	G.Thick = FMath::FRandRange(0.7f, 1.7f);
	G.Seed = FMath::FRand();
	G.Age = 0.f;
}

void UDHSpeedSense::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (!bListens)
	{
		bListens = true;
		if (UDHDriveSoundSubsystem* D = GetWorld()->GetSubsystem<UDHDriveSoundSubsystem>())
		{
			D->OnPassed.AddUObject(this, &UDHSpeedSense::Passed);
		}
	}
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Me = PC ? PC->GetPawn() : nullptr;
	const ADHMech* M = Cast<ADHMech>(Me);
	const ADHHoverVehicle* H = Cast<ADHHoverVehicle>(Me);
	if (!PC || !PC->PlayerCameraManager || (!M && !H) || (M && M->IsWrecked()) || (H && H->IsWrecked()) || DeltaTime <= 0.f)
	{
		Hide();
		return;
	}
	const FVector V = Me->GetVelocity();
	Pace = V.Size();
	Share = Pace / FMath::Max(M ? M->BoostSpeed : H->Hover->MaxSpeed, 1.f);
	const float From = FDHFeel::Air(TEXT("From"), 0.3f), Hold = M ? M->Duel->Hides() : 0.f;
	const float Want = FMath::SmoothStep(From, FMath::Max(FDHFeel::Air(TEXT("Full"), 1.05f), From + 0.05f), Share) * (1.f - Hold);
	Shown = FMath::FInterpTo(Shown, Want, DeltaTime, 4.f);
	const int32 Count = FMath::Clamp(FMath::RoundToInt(FDHFeel::Air(TEXT("Grains"), 90.f)), 0, 400);
	if (Shown < 0.01f || Count == 0 || Pace < 300.f)
	{
		Hide();
		return;
	}
	if (!Drawn && !bTried)
	{
		bTried = true;
		UStaticMesh* Shape = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
		UMaterialInterface* Look = FDHStock::Material(TEXT("M_DH_AirGrain"));
		if (Shape && Look)
		{
			FActorSpawnParameters How;
			How.ObjectFlags |= RF_Transient;
			Holder = GetWorld()->SpawnActor<AActor>(How);
			Drawn = NewObject<UInstancedStaticMeshComponent>(Holder);
			Paint = UMaterialInstanceDynamic::Create(Look, this);
			Drawn->SetStaticMesh(Shape);
			Drawn->SetMaterial(0, Paint);
			Drawn->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Drawn->SetGenerateOverlapEvents(false);
			Drawn->SetCanEverAffectNavigation(false);
			Drawn->SetCastShadow(false);
			Drawn->bReceivesDecals = false;
			Drawn->SetAffectDistanceFieldLighting(false);
			Drawn->SetVisibleInRayTracing(false);
			Drawn->SetNumCustomDataFloats(1);
			Holder->SetRootComponent(Drawn);
			Drawn->RegisterComponent();
		}
	}
	if (!Drawn)
	{
		return;
	}
	const FVector Eye = PC->PlayerCameraManager->GetCameraLocation(), Way = V / Pace;
	const float Floor = Me->GetActorLocation().Z - Me->GetSimpleCollisionHalfHeight() + 15.f;
	const bool bFresh = Grains.Num() != Count || !Drawn->IsVisible();
	if (Grains.Num() != Count)
	{
		Grains.SetNum(Count);
		Where.SetNum(Count);
		Drawn->ClearInstances();
		Drawn->AddInstances(Where, false, true);
	}
	Drawn->SetVisibility(true);
	const FQuat Along = FRotationMatrix::MakeFromX(Way).ToQuat();
	// drawn out by what the eye does in this many seconds: the faster, the longer, and a grain is never longer than a stride
	const float Long = FMath::Min(Pace * FDHFeel::Air(TEXT("Seconds"), 0.022f), FDHFeel::Air(TEXT("Longest"), 190.f)), Fat = FDHFeel::Air(TEXT("Thick"), 1.f);
	const FVector Drift(60., 35., 0.);
	for (int32 i = 0; i < Count; ++i)
	{
		FGrain& G = Grains[i];
		G.Age += DeltaTime;
		G.P += Drift * DeltaTime;
		const FVector Off = G.P - Eye;
		const double Ahead = Off | Way, Aside = (Off - Way * Ahead).Size();
		if (bFresh || Ahead < -500. || Ahead > 7600. || Aside > 2700.)
		{
			Place(G, Eye, Way, Floor, bFresh);
		}
		const float Far = FVector::Dist(G.P, Eye);
		// further off they are a little thicker, or they would flicker between two points of the picture
		const float Thick = G.Thick * Fat * FMath::Lerp(0.8f, 3.2f, FMath::Clamp(Far / 6000.f, 0.f, 1.f));
		Where[i] = FTransform(Along, G.P, FVector(Long * (0.6f + 0.8f * G.Seed), Thick, Thick) * 0.01f);
		const float See = Shown * FMath::Min(G.Age * 5.f, 1.f) * FMath::Clamp((Far - 220.f) / 400.f, 0.f, 1.f) * (0.5f + 0.5f * G.Seed);
		Drawn->SetCustomDataValue(i, 0, See, false);
	}
	Drawn->BatchUpdateInstancesTransforms(0, Where, true, true, true);
	const UDHSkySubsystem* Sky = UDHSkySubsystem::Get(this);
	Paint->SetScalarParameterValue(TEXT("Night"), Sky ? Sky->GetNight() : 0.f);
	Paint->SetScalarParameterValue(TEXT("Most"), FDHFeel::Air(TEXT("Most"), 0.42f));
}
