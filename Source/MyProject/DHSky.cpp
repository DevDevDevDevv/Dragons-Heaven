#include "DHSky.h"

#include "Components/DirectionalLightComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "DHCityCell.h"
#include "DHGraphicsSubsystem.h"
#include "DHHoverVehicle.h"
#include "DHMech.h"
#include "DHMissions.h"
#include "DHProgress.h"
#include "DHTitleSubsystem.h"
#include "Engine/DirectionalLight.h"
#include "Engine/GameInstance.h"
#include "Engine/PointLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"

DEFINE_LOG_CATEGORY_STATIC(LogDHSky, Log, All);

#define LOCTEXT_NAMESPACE "DHSky"

namespace DHSkyLocal
{
	static float GSpeed = 1.f;
	static FAutoConsoleVariableRef CVarSpeed(TEXT("dh.DaySpeed"), GSpeed, TEXT("How fast the day goes by: 1 as in Data/sky.json, 0 stands still."));
	static float GMarch = 1.f;
	static FAutoConsoleVariableRef CVarMarch(TEXT("dh.StormSpeed"), GMarch, TEXT("How fast a storm goes over the country: 1 as in Data/sky.json. For tests."));
	static float GRooms = 0.f;
	static FAutoConsoleVariableRef CVarRooms(TEXT("dh.RoomDay"), GRooms, TEXT("Lamps inside houses by day, times what they are at night: 0 as in Data/sky.json. For tests."));
	static FAutoConsoleCommandWithWorldAndArgs CmdHour(TEXT("dh.Hour"), TEXT("Sets the clock: 0 to 24."), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& A, UWorld* W)
	{
		if (UDHSkySubsystem* S = A.Num() ? UDHSkySubsystem::Get(W) : nullptr)
		{
			S->SetHour(FCString::Atof(*A[0]));
		}
	}));
	static FAutoConsoleCommandWithWorldAndArgs CmdStorm(TEXT("dh.Storm"), TEXT("1: a sandstorm comes, 1 900: from 900 metres off, 0: it goes."), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& A, UWorld* W)
	{
		if (UDHSkySubsystem* S = A.Num() ? UDHSkySubsystem::Get(W) : nullptr)
		{
			S->CallStorm(FCString::Atoi(*A[0]) != 0, A.Num() > 1 ? FCString::Atof(*A[1]) : 0.f, A.Num() > 2 ? FCString::Atof(*A[2]) : 0.f);
		}
	}));
	/** The hour the title is painted at. */
	constexpr float TitleHour = 9.f;
	/** The light in a point's direction at which flat ground is painted as it always was. */
	const float Level = FMath::Sin(FMath::DegreesToRadians(23.5f));
}

UDHSkySubsystem* UDHSkySubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHSkySubsystem>() : nullptr;
}

bool UDHSkySubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UDHSkySubsystem::Read()
{
	FDHCatalogue::Read(TEXT("sky.json"), FDHSkyBook::StaticStruct(), &Book);
	Paints.Reset();
	for (const FDHSkyKey& K : Book.Keys)
	{
		FPaint& P = Paints.AddDefaulted_GetRef();
		P.Hour = K.Hour;
		P.Night = K.Night;
		const FString* All[12] = {&K.Lit, &K.Shadow, &K.Haze, &K.HazeSun, &K.Dust, &K.Zenith, &K.Mid, &K.Horizon, &K.Glow, &K.Cloud, &K.Band, &K.Fx};
		for (int32 I = 0; I < 12; ++I)
		{
			if (All[I]->Len() != 6)
			{
				UE_LOG(LogDHSky, Error, TEXT("sky.json: colour %d of hour %.1f is missing"), I, K.Hour);
			}
			P.C[I] = FLinearColor(FColor::FromHex(*All[I]));
			P.C[I].A = 1.f;
		}
	}
	Book.DayMinutes = FMath::Max(Book.DayMinutes, 0.1f);
	Book.NightMinutes = FMath::Max(Book.NightMinutes, 0.1f);
}

void UDHSkySubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	if (!InWorld.GetMapName().EndsWith(TEXT("DH_OpenWorld")))
	{
		return;
	}
	Read();
	Weathers = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/DragonsHeaven/Materials/MPC_DH_Weather.MPC_DH_Weather"));
	Graphics = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/DragonsHeaven/Materials/MPC_DH_Graphics.MPC_DH_Graphics"));
	for (TActorIterator<ADirectionalLight> It(&InWorld); It && !Sun.IsValid(); ++It)
	{
		Sun = *It;
	}
	for (TActorIterator<AActor> It(&InWorld); It && !Wind.IsValid(); ++It)
	{
		if (It->GetClass()->GetName().Contains(TEXT("WorldWeather")))
		{
			Wind = *It;
		}
	}
	bRuns = Paints.Num() >= 2 && Weathers && Graphics && Sun.IsValid();
	if (!bRuns)
	{
		return;
	}
	Dice.GenerateNewSeed();
	ToStorm = Book.StormFirst * 60.f * Dice.FRandRange(0.8f, 1.3f);
	if (AActor* W = Wind.Get())
	{
		// it no longer blows by the clock; the colours of the storm are kept, to be dimmed at night
		if (const FBoolProperty* B = FindFProperty<FBoolProperty>(W->GetClass(), TEXT("AutoCycle")))
		{
			B->SetPropertyValue_InContainer(W, false);
		}
		for (const TCHAR* Name : {TEXT("StormHaze"), TEXT("StormHazeSun"), TEXT("StormShadow"), TEXT("StormLit")})
		{
			if (const FStructProperty* P = FindFProperty<FStructProperty>(W->GetClass(), Name))
			{
				StormColours.Add(Name, *P->ContainerPtrToValuePtr<FLinearColor>(W));
			}
		}
		Shown(TEXT("StormSpeed"), 1.0 / FMath::Max(Book.StormRise, 1.f));
		if (const FNumericProperty* P = FindFProperty<FNumericProperty>(W->GetClass(), TEXT("BaseWind")))
		{
			Breeze = P->GetFloatingPointPropertyValue(P->ContainerPtrToValuePtr<void>(W));
		}
		if (const FNumericProperty* P = FindFProperty<FNumericProperty>(W->GetClass(), TEXT("WindDirDeg")))
		{
			const double A = FMath::DegreesToRadians(P->GetFloatingPointPropertyValue(P->ContainerPtrToValuePtr<void>(W)));
			Way = FVector2D(FMath::Cos(A), FMath::Sin(A));
		}
		Shown(TEXT("StormHazeDensity"), Book.StormHazeDensity);
	}
	if (const UMaterialParameterCollectionInstance* M = InWorld.GetParameterCollectionInstance(Weathers))
	{
		for (const TCHAR* Name : {TEXT("StormSkyA"), TEXT("StormSkyB")})
		{
			FLinearColor C;
			M->GetVectorParameterValue(Name, C);
			StormColours.Add(Name, C);
		}
	}
	const TPair<const TCHAR*, const FString*> Own[] = {{TEXT("StormHaze"), &Book.StormHaze}, {TEXT("StormHazeSun"), &Book.StormHazeSun}, {TEXT("StormShadow"), &Book.StormShadow}, {TEXT("StormLit"), &Book.StormLit},
		{TEXT("StormSkyA"), &Book.StormSkyA}, {TEXT("StormSkyB"), &Book.StormSkyB}};
	for (const TPair<const TCHAR*, const FString*>& O : Own)
	{
		if (O.Value->Len() == 6)
		{
			StormColours.Add(O.Key, FLinearColor(FColor::FromHex(*O.Value)));
		}
	}
	if (UDHSaveSubsystem* S = UDHSaveSubsystem::Of<UDHSaveSubsystem>(this))
	{
		SecondHandle = S->OnSecond.AddUObject(this, &UDHSkySubsystem::Pass);
	}
	if (const UDHWorldProgress* P = UDHWorldProgress::Get(this))
	{
		Hour = FMath::Fmod(FMath::Max(P->Now().Hour, 0.f), 24.f);
	}
	FActorSpawnParameters Spawn;
	Spawn.ObjectFlags |= RF_Transient;
	Host = InWorld.SpawnActor<AActor>(Spawn);
	USceneComponent* Root = NewObject<USceneComponent>(Host, TEXT("Root"));
	Host->SetRootComponent(Root);
	Root->RegisterComponent();
}

void UDHSkySubsystem::Deinitialize()
{
	if (UDHSaveSubsystem* S = UDHSaveSubsystem::Of<UDHSaveSubsystem>(this))
	{
		S->OnSecond.Remove(SecondHandle);
	}
	Super::Deinitialize();
}

// ---------------------------------------------------------------------------------------------- the clock
float UDHSkySubsystem::Rate(float At) const
{
	const bool bDay = Within(At, Book.Sunrise, Book.Sunset);
	const float Hours = bDay ? Book.Sunset - Book.Sunrise : 24.f - (Book.Sunset - Book.Sunrise);
	return Hours / ((bDay ? Book.DayMinutes : Book.NightMinutes) * 60.f);
}

float UDHSkySubsystem::Reckon(float Amount, bool bHours) const
{
	// day and night need not go at the same pace: from one sunrise or sunset to the next, until it is used up
	float At = Hour, Out = 0.f;
	for (int32 I = 0; I < 200 && Amount > 1e-4f; ++I)
	{
		const float Next = Within(At, Book.Sunrise, Book.Sunset) ? Book.Sunset : Book.Sunrise;
		const float Left = FMath::Max(FMath::Fmod(Next - At + 24.f, 24.f), 1e-3f), R = FMath::Max(Rate(At), 1e-6f);
		const float Hours = FMath::Min(bHours ? Amount : Amount * R, Left);
		Amount -= bHours ? Hours : Hours / R;
		Out += bHours ? Hours / R : Hours;
		At = FMath::Fmod(At + Hours + 1e-4f, 24.f);
	}
	return Out;
}

float UDHSkySubsystem::SecondsFor(float Hours) const
{
	return Reckon(FMath::Max(Hours, 0.f), true);
}

void UDHSkySubsystem::PassStorm(float Seconds)
{
	const auto Roll = [this] { return FMath::Max(Book.StormEvery + Dice.FRandRange(-1.f, 1.f) * Book.StormSpread, 5.f) * 60.f; };
	if (bFront)
	{
		// the storm has gone on meanwhile, and perhaps over
		FrontAt += Book.StormPace * Seconds;
		BackAt += Book.StormPace * Seconds;
		return;
	}
	ToStorm -= Seconds;
	if (ToStorm > 0.f)
	{
		return;
	}
	const float Since = -ToStorm, Over = (Book.StormStarts / FMath::Max(Book.StormPace, 1.f)) + Book.StormLasts * 60.f;
	ToStorm = Roll();
	if (Since > Over)
	{
		// it came and went, and has left its sand on the roofs
		Settled = FMath::Clamp(1.f - (Since - Over) / (FMath::Max(Book.SandStays, 0.5f) * 60.f), Settled, 1.f);
		ToStorm = FMath::Max(ToStorm - (Since - Over), 300.f);
	}
	else
	{
		CallStorm(true);
		FrontAt += Book.StormPace * Since;
		BackAt += Book.StormPace * Since;
	}
}

/** The second that goes by is told by the frames; what comes here in one piece is a journey or a rest. */
void UDHSkySubsystem::Pass(float Seconds)
{
	// while another hour is shown the world runs many times as fast, and the hours of the rest have already been counted: nothing here moves the clock
	if (Seconds > 1.5f && Pretends < 0.f)
	{
		SetHour(Hour + Reckon(Seconds, false));
		PassStorm(Seconds);
	}
}

void UDHSkySubsystem::SetHour(float To)
{
	if (UDHWorldProgress* P = UDHWorldProgress::Get(this))
	{
		while (To >= 24.f)
		{
			To -= 24.f;
			++P->Edit().Day;
		}
		P->Edit().Hour = To;
	}
	Hour = FMath::Clamp(To, 0.f, 23.9999f);
	SincePaint = SinceLights = 1.f;
}

void UDHSkySubsystem::ShowHour(float To, float Clouds)
{
	if (!bRuns)
	{
		return;
	}
	if (To < 0.f)
	{
		if (Pretends >= 0.f)
		{
			Pretends = -1.f;
			const UDHWorldProgress* P = UDHWorldProgress::Get(this);
			Hour = P ? FMath::Clamp(P->Now().Hour, 0.f, 23.9999f) : Hour;
			SincePaint = SinceLights = 1.f;
		}
		return;
	}
	Hour = Pretends = FMath::Fmod(To, 24.f);
	SincePaint = 1.f;
	const AActor* W = Wind.Get();
	if (const FNumericProperty* P = W && Clouds > 0.f ? FindFProperty<FNumericProperty>(W->GetClass(), TEXT("WindTime")) : nullptr)
	{
		Shown(TEXT("WindTime"), P->GetFloatingPointPropertyValue(P->ContainerPtrToValuePtr<void>(W)) + Clouds);
	}
}

FText UDHSkySubsystem::Clock() const
{
	const int32 M = FMath::Clamp(int32(Hour * 60.f), 0, 1439);
	return FText::FromString(FString::Printf(TEXT("%d:%02d"), M / 60, M % 60));
}

bool UDHSkySubsystem::IsOpen(FName Place) const
{
	const FDHOpenHours* H = bRuns ? Book.Hours.FindByPredicate([Place](const FDHOpenHours& O) { return O.Place == Place; }) : nullptr;
	return !H || Within(Hour, H->Opens, H->Closes);
}

float UDHSkySubsystem::OpensAt(FName Place) const
{
	const FDHOpenHours* H = Book.Hours.FindByPredicate([Place](const FDHOpenHours& O) { return O.Place == Place; });
	return H ? H->Opens : 0.f;
}

// ---------------------------------------------------------------------------------------------- the colours
bool UDHSkySubsystem::Shown(const TCHAR* Name, const FLinearColor& Colour)
{
	AActor* W = Wind.Get();
	const FStructProperty* P = W ? FindFProperty<FStructProperty>(W->GetClass(), Name) : nullptr;
	if (P && P->Struct == TBaseStructure<FLinearColor>::Get())
	{
		*P->ContainerPtrToValuePtr<FLinearColor>(W) = Colour;
		return true;
	}
	return false;
}

bool UDHSkySubsystem::Shown(const TCHAR* Name, double Number)
{
	AActor* W = Wind.Get();
	const FNumericProperty* P = W ? FindFProperty<FNumericProperty>(W->GetClass(), Name) : nullptr;
	if (P)
	{
		P->SetFloatingPointPropertyValue(P->ContainerPtrToValuePtr<void>(W), Number);
	}
	return P != nullptr;
}

void UDHSkySubsystem::SetGloom(float To)
{
	Gloom = FMath::Clamp(To, 0.f, 1.f);
	if (FMath::Abs(Gloom - Gloomed) > 0.004f || (Gloom <= 0.f && Gloomed > 0.f))
	{
		SincePaint = 1.f;
	}
}

void UDHSkySubsystem::Paint()
{
	int32 B = 1;
	while (B < Paints.Num() - 1 && Paints[B].Hour <= Hour)
	{
		++B;
	}
	const FPaint &From = Paints[B - 1], &To = Paints[B];
	const float K = FMath::Clamp((Hour - From.Hour) / FMath::Max(To.Hour - From.Hour, 0.01f), 0.f, 1.f);
	for (int32 I = 0; I < 12; ++I)
	{
		Mix.C[I] = FMath::Lerp(From.C[I], To.C[I], K);
	}
	Night = Mix.Night = FMath::Lerp(From.Night, To.Night, K);
	Gloomed = Gloom;
	if (Gloom > 0.f)
	{
		// under heavy clouds everything goes towards slate, as bright as the hour allows; the edge of the sky stays the lightest
		static const float Share[12] = {5.2f, 4.2f, 1.45f, 1.6f, 1.2f, 0.55f, 0.95f, 1.9f, 0.4f, 2.4f, 1.1f, 3.6f};
		const float ByHour = 0.35f + 0.65f * (Mix.C[Cloud].R + Mix.C[Cloud].G + Mix.C[Cloud].B) / 3.f;
		for (int32 I = 0; I < 12; ++I)
		{
			FLinearColor C = FLinearColor(0.0930f, 0.1620f, 0.1946f) * (ByHour * Share[I]);
			// light and shade are what the picture is multiplied with: they keep more of their own
			if (I == Lit || I == Shadow || I == Cloud || I == Fx)
			{
				const float L = C.GetLuminance();
				C = FMath::Lerp(C, FLinearColor(L, L, L), 0.6f);
			}
			C.A = Mix.C[I].A;
			Mix.C[I] = FMath::Lerp(Mix.C[I], C, Gloom * 0.85f);
		}
	}

	// before the wall arrives the light turns: warmer, a little dimmer, and the air thickens toward the colour of the sand
	const FLinearColor* Sandy = StormColours.Find(TEXT("StormHaze"));
	const FLinearColor Air = Sandy ? *Sandy * Mix.C[Fx] : Mix.C[Haze];
	Shown(TEXT("CalmLit"), Mix.C[Lit] * FMath::Lerp(FLinearColor::White, FLinearColor(0.96f, 0.84f, 0.66f), Loom * 0.75f));
	Shown(TEXT("CalmShadow"), Mix.C[Shadow] * FMath::Lerp(FLinearColor::White, FLinearColor(0.94f, 0.86f, 0.78f), Loom * 0.75f));
	Shown(TEXT("CalmHaze"), FMath::Lerp(Mix.C[Haze], Air, Loom * 0.45f));
	Shown(TEXT("CalmHazeSun"), FMath::Lerp(Mix.C[HazeSun], Air, Loom * 0.3f));
	Shown(TEXT("BaseWind"), Breeze + 0.55 * Loom);
	for (const TCHAR* Name : {TEXT("StormHaze"), TEXT("StormHazeSun"), TEXT("StormShadow"), TEXT("StormLit")})
	{
		if (const FLinearColor* C = StormColours.Find(Name))
		{
			Shown(Name, *C * Mix.C[Fx]);
		}
	}
	if (UMaterialParameterCollectionInstance* M = GetWorld()->GetParameterCollectionInstance(Weathers))
	{
		M->SetVectorParameterValue(TEXT("DustColor"), Mix.C[Dust]);
		M->SetVectorParameterValue(TEXT("SkyZenith"), Mix.C[Zenith]);
		M->SetVectorParameterValue(TEXT("SkyMid"), Mix.C[Mid]);
		M->SetVectorParameterValue(TEXT("SkyHorizon"), Mix.C[Horizon]);
		M->SetVectorParameterValue(TEXT("SunGlow"), Mix.C[Glow] * (1.f - 0.85f * Covered));
		for (const TCHAR* Name : {TEXT("StormSkyA"), TEXT("StormSkyB")})
		{
			if (const FLinearColor* C = StormColours.Find(Name))
			{
				M->SetVectorParameterValue(Name, *C * Mix.C[Fx]);
			}
		}
	}
	if (UMaterialParameterCollectionInstance* M = GetWorld()->GetParameterCollectionInstance(Graphics))
	{
		M->SetScalarParameterValue(TEXT("Night"), Night);
		// after eleven one window after another goes dark, before dawn the first are lit again
		const float Small = Hour > 12.f ? Hour - 24.f : Hour;
		M->SetScalarParameterValue(TEXT("Late"), FMath::SmoothStep(-2.f, 1.5f, Small) * (1.f - FMath::SmoothStep(4.2f, 5.6f, Small)));
		M->SetVectorParameterValue(TEXT("CloudTint"), Mix.C[Cloud]);
		M->SetVectorParameterValue(TEXT("BandTint"), Mix.C[Band]);
		M->SetVectorParameterValue(TEXT("FxTint"), Mix.C[Fx]);
	}
	Lamp();
}

/** One lamp for the sun and the moon: they change places below the horizon, where neither shines. */
void UDHSkySubsystem::Lamp()
{
	ADirectionalLight* L = Sun.Get();
	if (!L)
	{
		return;
	}
	const float Long = Book.Sunset - Book.Sunrise;
	// both stay on their way for a while under the horizon
	const float Below = 0.4f;
	const bool bSun = Hour > Book.Sunrise - Below && Hour < Book.Sunset + Below;
	float Up, Round;
	if (bSun)
	{
		const float T = (Hour - Book.Sunrise) / Long;
		Up = Book.SunHeight * FMath::Sin(UE_PI * T);
		Round = Book.SunAt9 + (Hour - 9.f) / Long * Book.SunTurn;
	}
	else
	{
		const float Rises = Book.Sunset + 0.7f, Dark = 24.f - Long - 1.4f;
		const float T = FMath::Fmod(Hour - Rises + 24.f + 1.f, 24.f) - 1.f;
		Up = Book.MoonHeight * FMath::Sin(UE_PI * T / Dark);
		Round = Book.MoonAtMidnight + (T / Dark - 0.5f) * Book.MoonTurn;
	}
	const FVector Toward = FRotator(Up, Round, 0).Vector();
	ToSun = Toward;
	L->SetActorRotation((-Toward).Rotation());
	// low light grazes the ground; it is made stronger by as much, so that the ground is painted as at any hour. Then it goes out
	const float S = FMath::Sin(FMath::DegreesToRadians(FMath::Max(Up, 0.f)));
	// where the hours race the rising moon would flash on every wall
	const float Strong = UE_PI * FMath::Min(DHSkyLocal::Level / FMath::Max(S, 0.02f), !bSun && Pretends >= 0.f ? 1.f : 3.6f) * FMath::SmoothStep(0.4f, 3.f, Up);
	L->GetLightComponent()->SetIntensity((Up >= 23.5f ? UE_PI : Strong) * (1.f - 0.75f * Gloom));
	L->GetLightComponent()->SetCastShadows(Strong > 0.01f);
	if (UMaterialParameterCollectionInstance* M = GetWorld()->GetParameterCollectionInstance(Weathers))
	{
		M->SetVectorParameterValue(TEXT("SunDir"), FLinearColor(Toward.X, Toward.Y, Toward.Z, 0.f));
	}
}

// ---------------------------------------------------------------------------------------------- the weather
FVector UDHSkySubsystem::Eye() const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	return PC && PC->PlayerCameraManager ? PC->PlayerCameraManager->GetCameraLocation() * 0.01 : FVector::ZeroVector;
}

float UDHSkySubsystem::Along() const
{
	return float(FVector2D(Eye()) | Way);
}

float UDHSkySubsystem::Across() const
{
	return float(FVector2D(Eye()) | FVector2D(-Way.Y, Way.X));
}

void UDHSkySubsystem::CallStorm(bool bCome, float From, float Deep)
{
	if (!bCome)
	{
		ToStorm = FMath::Max(Book.StormEvery + Dice.FRandRange(-1.f, 1.f) * Book.StormSpread, 5.f) * 60.f;
		if (bFront && !bFades)
		{
			bFades = true;
			UDHSaveSubsystem::Tell(this, LOCTEXT("Goes", "The wind is dropping."));
		}
		return;
	}
	const float Lasts = FMath::Max(Book.StormLasts + Dice.FRandRange(-1.f, 1.f) * Book.StormLastsSpread, 0.5f) * 60.f;
	bFront = true;
	bFades = false;
	Wall = From != 0.f ? 1.f : 0.f;
	FrontAt = BeganAt = Along() - (From != 0.f ? From : Book.StormStarts);
	BackAt = FrontAt - (Deep > 0.f ? Deep : Lasts * Book.StormPace);
	Middle = Across() + Dice.FRandRange(-900.f, 900.f);
	// said as the people of the city say it: the map has its north above
	static const FText Ways[8] = {LOCTEXT("E", "east"), LOCTEXT("SE", "south-east"), LOCTEXT("S", "south"), LOCTEXT("SW", "south-west"), LOCTEXT("W", "west"), LOCTEXT("NW", "north-west"), LOCTEXT("N", "north"), LOCTEXT("NE", "north-east")};
	const int32 At = (FMath::RoundToInt(FMath::RadiansToDegrees(FMath::Atan2(-Way.Y, -Way.X)) / 45.) + 8) % 8;
	UDHSaveSubsystem::Tell(this, FText::Format(LOCTEXT("Comes", "A wall of sand stands on the horizon, to the {0}."), Ways[At]));
}

/** The storm is a stretch of country full of sand that goes over the world with the wind. Whoever drives fast enough gets away from it. */
void UDHSkySubsystem::March(float Dt)
{
	const float Near = Along();
	const bool bWasIn = Storm > 0.25f;
	if (bFront)
	{
		FrontAt += Book.StormPace * Dt;
		BackAt += Book.StormPace * Dt;
		Wall = FMath::Clamp(Wall + (bFades ? -Dt / 30.f : Dt / 25.f), 0.f, 1.f);
		if (!bFades && (BackAt > Near + 3500.f || FrontAt > BeganAt + Book.StormReach))
		{
			bFades = true;
			ToStorm = FMath::Max(Book.StormEvery + Dice.FRandRange(-1.f, 1.f) * Book.StormSpread, 5.f) * 60.f;
			if (bWasIn)
			{
				// it falls apart round the player instead of going over
				UDHSaveSubsystem::Tell(this, LOCTEXT("Goes", "The wind is dropping."));
			}
		}
		if (bFades && Wall <= 0.f)
		{
			bFront = bFades = false;
		}
	}
	const float In = FrontAt - Near;
	Storm = bFront ? FMath::Clamp((In + 40.f) / 400.f, 0.f, 1.f) * FMath::Clamp((Near - BackAt + 120.f) / 600.f, 0.f, 1.f) * Wall : 0.f;
	Loom = bFront && In < 40.f ? Wall * FMath::SmoothStep(-2300.f, -60.f, In) * (1.f - Storm) : FMath::Min(FMath::Max(Loom - Dt * 0.1f, 0.f), 1.f - Storm);
	// is the sun behind it? Then no rays come down past its crest
	const float Over = float(FVector2D(ToSun) | Way), Gap = bFront ? (Over < 0.f ? -In : BackAt - Near) / FMath::Max(FMath::Abs(Over), 0.05f) : -1.f;
	// and its foremost part still stands before the sun when it has just closed over her
	const bool bHidden = Gap > 0.f || (bFront && Over < 0.f && Near > BackAt);
	Covered = FMath::FInterpTo(Covered, FMath::Max(Storm, bHidden ? Wall * FMath::SmoothStep(-120.f, 120.f, 560.f - FMath::Max(Gap, 0.f) * float(ToSun.Z)) : 0.f), Dt, 1.2f);
	Settled = FMath::Clamp(Settled + Dt * (Storm > 0.3f ? Storm / 70.f : -1.f / (FMath::Max(Book.SandStays, 0.5f) * 60.f)), 0.f, 1.f);
	Shown(TEXT("Storm"), Storm);
	Shown(TEXT("TargetStorm"), Storm);
	if (bFront && !bFades && bWasIn != (Storm > 0.25f))
	{
		UDHSaveSubsystem::Tell(this, bWasIn ? LOCTEXT("Over", "The storm has gone over.") : LOCTEXT("Arrives", "The storm is here."));
	}
	// under a roof the sand stays outside
	SinceRoof += Dt;
	if (Storm > 0.01f && SinceRoof > 0.3f)
	{
		SinceRoof = 0.f;
		const FVector From = Eye() * 100.;
		FHitResult Hit;
		const APlayerController* PC = GetWorld()->GetFirstPlayerController();
		const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHRoof), false, PC ? PC->GetPawn() : nullptr);
		bRoof = GetWorld()->LineTraceSingleByChannel(Hit, From, From + FVector(0, 0, 1500.), ECC_Visibility, Q);
	}
	Roof = FMath::FInterpTo(Roof, bRoof && Storm > 0.01f ? 1.f : 0.f, Dt, 2.f);
}

float UDHSkySubsystem::Against(const FVector& Going) const
{
	return Storm * FMath::Clamp(-float(FVector2D(Going.GetSafeNormal2D()) | Way), 0.f, 1.f);
}

void UDHSkySubsystem::TellPainter(bool bTitle)
{
	if (UMaterialParameterCollectionInstance* M = GetWorld()->GetParameterCollectionInstance(Graphics))
	{
		const UGameInstance* I = GetWorld()->GetGameInstance();
		const UDHGraphicsSubsystem* G = I ? I->GetSubsystem<UDHGraphicsSubsystem>() : nullptr;
		M->SetScalarParameterValue(TEXT("Wall"), bFront && !bTitle ? Wall : 0.f);
		M->SetScalarParameterValue(TEXT("Middle"), Middle);
		M->SetScalarParameterValue(TEXT("Loom"), bTitle ? 0.f : Loom);
		M->SetScalarParameterValue(TEXT("Settled"), bTitle ? 0.f : Settled);
		M->SetScalarParameterValue(TEXT("Roof"), Roof);
		M->SetScalarParameterValue(TEXT("Dust"), G ? float(G->GetOption(TEXT("Sand"))) : 1.f);
		M->SetVectorParameterValue(TEXT("March"), FLinearColor(float(Way.X), float(Way.Y), FrontAt, BackAt));
	}
}

void UDHSkySubsystem::Weather(float Dt)
{
	March(FMath::Min(Dt, 0.25f) * FMath::Clamp(DHSkyLocal::GMarch, 0.f, 30.f));
	if (bFront)
	{
		return;
	}
	ToStorm -= Dt;
	if (ToStorm <= 0.f)
	{
		// not in the middle of a piece of work: it waits
		const UDHMissionSubsystem* M = GetWorld()->GetSubsystem<UDHMissionSubsystem>();
		if (M && M->Active())
		{
			ToStorm = 90.f;
			return;
		}
		CallStorm(true);
	}
}

// ---------------------------------------------------------------------------------------------- lamps
int32 UDHSkySubsystem::LampChoice() const
{
	const UGameInstance* I = GetWorld()->GetGameInstance();
	const UDHGraphicsSubsystem* G = I ? I->GetSubsystem<UDHGraphicsSubsystem>() : nullptr;
	return G ? G->GetOption(TEXT("Lamps")) : 1;
}

void UDHSkySubsystem::Under(float Dt)
{
	SinceUnder += Dt;
	if (SinceUnder > 0.25f)
	{
		SinceUnder = 0.f;
		const APlayerController* PC = GetWorld()->GetFirstPlayerController();
		Shelter = 0.f;
		if (PC && PC->PlayerCameraManager)
		{
			FCollisionQueryParams Q(SCENE_QUERY_STAT(DHUnder), false, PC->GetPawn());
			const auto Shut = [&](const FVector& From, const FVector& Way) { return GetWorld()->LineTraceTestByChannel(From, From + Way, ECC_Visibility, Q); };
			// under a bridge or an awning the street goes on: a room has a wall almost everywhere one looks, a little above the heads
			const auto Room = [&](const FVector& From)
			{
				int32 Walls = 0;
				for (int32 I = 0; I < 8; ++I)
				{
					Walls += Shut(From, FRotator(6.f, 45.f * I + 11.f, 0.f).Vector() * 3000.f) ? 1 : 0;
				}
				return Walls >= 7;
			};
			const FVector Eye = PC->PlayerCameraManager->GetCameraLocation(), Up(0, 0, 2200);
			const FVector Ahead = FRotator(0.f, PC->PlayerCameraManager->GetCameraRotation().Yaw, 0.f).Vector() * 350.f;
			if (Shut(Eye, Up))
			{
				// in an open door it is the room ahead that fills the picture
				Shelter = Room(Eye) || (!Shut(Eye, Ahead) && Shut(Eye + Ahead, Up) && Room(Eye + Ahead)) ? 1.f : 0.f;
			}
		}
	}
	const float Was = Sheltered;
	Sheltered = FMath::FInterpConstantTo(Sheltered, Shelter, Dt, 1.6f);
	if (Sheltered == Was && Sheltered == 0.f)
	{
		return;
	}
	const UDHGraphicsSubsystem* G = UGameInstance::GetSubsystem<UDHGraphicsSubsystem>(GetWorld()->GetGameInstance());
	UMaterialParameterCollectionInstance* M = GetWorld()->GetParameterCollectionInstance(Graphics);
	if (G && M)
	{
		M->SetScalarParameterValue(TEXT("CloudShade"), float(G->GetOption(TEXT("CloudShade"))) * (1.f - Sheltered));
	}
}

/** Lamps inside houses (dh_city.lamps gives them their name) burn stronger while the sun is high, and as they were set before the evening's colours begin. */
void UDHSkySubsystem::Rooms()
{
	if (RoomLamps.IsEmpty())
	{
		if (++RoomLooks % 10 != 1 || RoomLooks > 600)
		{
			return;
		}
		static const FName Name(TEXT("DH_RoomLamp"));
		for (TActorIterator<APointLight> It(GetWorld()); It; ++It)
		{
			UPointLightComponent* L = It->ActorHasTag(Name) ? It->PointLightComponent : nullptr;
			if (L)
			{
				RoomLamps.Add({L, L->Intensity});
			}
		}
		RoomsAt = 1.f;
	}
	const float High = FMath::SmoothStep(7.2f, 8.2f, Hour) * (1.f - FMath::SmoothStep(15.6f, 16.8f, Hour));
	const float To = FMath::Lerp(1.f, DHSkyLocal::GRooms > 0.f ? DHSkyLocal::GRooms : Book.RoomDay, High);
	if (FMath::Abs(To - RoomsAt) < (To == 1.f ? 0.001f : 0.03f))
	{
		return;
	}
	RoomsAt = To;
	for (const TPair<TWeakObjectPtr<UPointLightComponent>, float>& L : RoomLamps)
	{
		if (UPointLightComponent* C = L.Key.Get())
		{
			C->SetIntensity(L.Value * To);
		}
	}
}

void UDHSkySubsystem::Lights(float Dt)
{
	if (Lamps.IsEmpty())
	{
		if (SinceLights < 1.f)
		{
			return;
		}
		SinceLights = 0.f;
		for (TActorIterator<ADHCityCell> It(GetWorld()); It; ++It)
		{
			TInlineComponentArray<UInstancedStaticMeshComponent*> All(*It);
			for (const UInstancedStaticMeshComponent* C : All)
			{
				const FString N = C->GetStaticMesh() ? C->GetStaticMesh()->GetName() : FString();
				const bool bTwin = N.StartsWith(TEXT("SM_DH_C_lamp_twin"));
				if (!bTwin && N != TEXT("SM_DH_C_lamp"))
				{
					continue;
				}
				for (int32 I = 0; I < C->GetInstanceCount(); ++I)
				{
					FTransform T;
					C->GetInstanceTransform(I, T, true);
					Lamps.Add({T.TransformPosition(bTwin ? FVector(60, 0, 560) : FVector(62, 0, 395)), bTwin});
				}
			}
		}
		return;
	}
	const bool bBurn = LampsBurn();
	if (UDHGraphicsSubsystem* Look = UGameInstance::GetSubsystem<UDHGraphicsSubsystem>(GetWorld()->GetGameInstance()))
	{
		Look->SetLampsBurn(bBurn);
	}
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!PC || (!bBurn && Pool.IsEmpty()))
	{
		return;
	}
	const int32 Choice = FMath::Clamp(LampChoice(), 0, 3);
	static const IConsoleVariable* Traced = IConsoleManager::Get().FindConsoleVariable(TEXT("r.MegaLights.EnableForProject"));
	const bool bTraced = Traced && Traced->GetInt() > 0;
	static const float Share[] = {0.55f, 1.f, 1.7f, 1.7f}, Reach[] = {0.75f, 1.f, 1.55f, 1.55f};
	const int32 Most = FMath::RoundToInt(Book.LampLights * Share[Choice]);
	if (Pool.Num() < Most)
	{
		for (int32 I = Pool.Num(); I < Most; ++I)
		{
			UPointLightComponent* L = NewObject<UPointLightComponent>(Host);
			L->SetMobility(EComponentMobility::Movable);
			L->SetupAttachment(Host->GetRootComponent());
			L->SetIntensityUnits(ELightUnits::Candelas);
			L->SetIntensity(0.f);
			L->SetLightColor(FLinearColor(FColor(255, 196, 120)));
			L->SetCastShadows(false);
			L->SetSourceRadius(20.f);
			L->SetVisibility(false);
			L->RegisterComponent();
			Pool.Add(L);
			Holds.Add(-1);
			Bright.Add(0.f);
		}
	}
	FVector Eye;
	FRotator Look;
	PC->GetPlayerViewPoint(Eye, Look);
	const float Range = Book.LampRange * 100.f * Reach[Choice];
	if (SinceLights > 0.3f)
	{
		SinceLights = 0.f;
		// the nearest ones shine, those in front of the eye before those behind it
		const FVector Fore = Look.Vector();
		struct FBest { float K; int32 I; };
		TArray<FBest, TInlineAllocator<128>> Best;
		for (int32 I = 0; I < Lamps.Num(); ++I)
		{
			const FVector To = Lamps[I].At - Eye;
			const float D = To.Size();
			if (bBurn && D < Range)
			{
				Best.Add({D * ((To | Fore) < -400.f ? 2.2f : 1.f) * (Lamps[I].Light >= 0 ? 0.85f : 1.f), I});
			}
		}
		Best.Sort([](const FBest& A, const FBest& B) { return A.K < B.K; });
		TSet<int32> Chosen;
		for (int32 K = 0; K < FMath::Min(Best.Num(), Most); ++K)
		{
			Chosen.Add(Best[K].I);
			// the two nearest throw shadows when the settings ask for it, and all of them when rays are traced
			const int32 L = Lamps[Best[K].I].Light;
			const bool bShadow = Choice == 3 && (K < 2 || bTraced);
			if (L >= 0 && Pool[L]->CastShadows != bShadow)
			{
				Pool[L]->SetCastShadows(bShadow);
			}
		}
		for (int32 K = 0; K < Pool.Num(); ++K)
		{
			if (Holds[K] >= 0 && !Chosen.Contains(Holds[K]) && Bright[K] <= 0.01f)
			{
				Lamps[Holds[K]].Light = -1;
				Holds[K] = -1;
				Pool[K]->SetVisibility(false);
			}
			else if (Holds[K] >= 0)
			{
				// one that is no longer wanted fades first; asked again below
				Pool[K]->ComponentTags.Reset();
				if (!Chosen.Contains(Holds[K]))
				{
					Pool[K]->ComponentTags.Add(TEXT("Out"));
				}
			}
		}
		for (const int32 I : Chosen)
		{
			const int32 K = Lamps[I].Light < 0 ? Holds.Find(-1) : -1;
			if (K >= 0)
			{
				Holds[K] = I;
				Lamps[I].Light = K;
				Bright[K] = 0.f;
				Pool[K]->ComponentTags.Reset();
				Pool[K]->SetWorldLocation(Lamps[I].At);
				Pool[K]->SetAttenuationRadius((Lamps[I].bTall ? 3000.f : 2200.f) * (Choice >= 2 ? 1.45f : 1.f));
				Pool[K]->SetVisibility(true);
			}
		}
	}
	for (int32 K = 0; K < Pool.Num(); ++K)
	{
		if (Holds[K] < 0)
		{
			continue;
		}
		const float D = FVector::Dist(Lamps[Holds[K]].At, Eye);
		const float To = Pool[K]->ComponentTags.Num() ? 0.f : 1.f - FMath::SmoothStep(Range * 0.72f, Range, D);
		const float Now = FMath::FInterpConstantTo(Bright[K], To, Dt, 1.8f);
		if (Now != Bright[K])
		{
			Bright[K] = Now;
			Pool[K]->SetIntensity(Now * (Lamps[Holds[K]].bTall ? Book.TallPower : Book.LampPower));
		}
	}
}

/** What she sits in carries a light at night; so does she herself, a small one, away from the lamps. */
void UDHSkySubsystem::Headlight(float Dt)
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	APawn* Me = PC ? PC->GetPawn() : nullptr;
	const bool bMech = Me && Me->IsA<ADHMech>(), bCar = Me && Me->IsA<ADHHoverVehicle>();
	const float Want = (bMech || bCar) && LampsBurn() ? 1.f : 0.f;
	if (!Beam)
	{
		if (Want <= 0.f)
		{
			return;
		}
		Beam = NewObject<USpotLightComponent>(Host);
		Beam->SetMobility(EComponentMobility::Movable);
		Beam->SetupAttachment(Host->GetRootComponent());
		Beam->SetIntensityUnits(ELightUnits::Candelas);
		Beam->SetLightColor(FLinearColor(FColor(255, 206, 140)));
		Beam->SetCastShadows(false);
		Beam->RegisterComponent();
	}
	Beam->SetVisibility(Want > 0.f);
	if (Beam->CastShadows != (LampChoice() == 3))
	{
		Beam->SetCastShadows(LampChoice() == 3);
	}
	if (Want > 0.f)
	{
		const FVector Size = Me->GetComponentsBoundingBox(true).GetExtent();
		const FRotator Aim(bMech ? -9.f : -4.5f, bMech ? PC->GetControlRotation().Yaw : Me->GetActorRotation().Yaw, 0.f);
		const FVector Fore = FRotator(0, Aim.Yaw, 0).Vector();
		Beam->SetWorldLocationAndRotation(Me->GetActorLocation() + Fore * (bMech ? 260.f : FMath::Min(Size.GetMax(), 420.f)) + FVector(0, 0, bMech ? 420.f : 90.f), Aim);
		Beam->SetIntensity(bMech ? 14000.f : 7000.f);
		Beam->SetAttenuationRadius(bMech ? 16000.f : 12000.f);
		Beam->SetInnerConeAngle(18.f);
		Beam->SetOuterConeAngle(bMech ? 38.f : 32.f);
	}
}

// ---------------------------------------------------------------------------------------------- the course of it
void UDHSkySubsystem::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bRuns)
	{
		return;
	}
	UDHWorldProgress* P = UDHWorldProgress::Get(this);
	const bool bTitle = UDHTitleSubsystem::IsUp(GetWorld());
	if (bTitle)
	{
		Hour = DHSkyLocal::TitleHour;
	}
	else if (Pretends >= 0.f)
	{
		Hour = Pretends;
		Shown(TEXT("Storm"), 0.0);
		Shown(TEXT("TargetStorm"), 0.0);
	}
	else if (P)
	{
		if (bBefore)
		{
			SincePaint = SinceLights = 1.f;
		}
		FDHWorldRecord& R = P->Edit();
		Hour = FMath::Clamp(R.Hour, 0.f, 23.9999f);
		R.Hour = Hour + FMath::Min(DeltaSeconds, 0.5f) * Rate() * DHSkyLocal::GSpeed;
		if (R.Hour >= 24.f)
		{
			R.Hour -= 24.f;
			++R.Day;
		}
		Weather(DeltaSeconds);
	}
	TellPainter(bTitle || Pretends >= 0.f);
	bBefore = bTitle;
	SincePaint += DeltaSeconds;
	SinceLights += DeltaSeconds;
	if (SincePaint > 0.1f)
	{
		SincePaint = 0.f;
		Paint();
		Rooms();
	}
	Under(FMath::Min(DeltaSeconds, 0.1f));
	Lights(FMath::Min(DeltaSeconds, 0.1f));
	Headlight(DeltaSeconds);
}

FString UDHSkySubsystem::Report() const
{
	int32 Lit_ = 0;
	for (const float B : Bright)
	{
		Lit_ += B > 0.f ? 1 : 0;
	}
	return FString::Printf(TEXT("%s runs %d night %.2f storm %.2f (next in %.0f s, front %.0f m off, wall %.2f, loom %.2f, settled %.2f, roof %.1f) light %.2f at %s; %d lamps, %d shine"), *Clock().ToString(), bRuns ? 1 : 0, Night, Storm, ToStorm, GetFront(), Wall, Loom, Settled, Roof,
		Sun.IsValid() ? Sun->GetLightComponent()->Intensity : -1.f, Sun.IsValid() ? *Sun->GetActorRotation().ToCompactString() : TEXT("-"), Lamps.Num(), Lit_);
}

#undef LOCTEXT_NAMESPACE
