#include "DHSea.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/StaticMeshComponent.h"
#include "DHCatalogue.h"
#include "DHGraphicsSubsystem.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/KismetRenderingLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"

DEFINE_LOG_CATEGORY_STATIC(LogDHSea, Log, All);

namespace DHSeaLocal
{
	FAutoConsoleCommandWithWorldAndArgs Command(TEXT("dh.Sea"), TEXT("calm, moderate, rough, storm [seconds]; up [metres under the eye], down; or nothing: what it is like."), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& A, UWorld* W)
	{
		UDHSeaSubsystem* S = UDHSeaSubsystem::Get(W);
		if (!S)
		{
			return;
		}
		const FString What = A.Num() ? A[0].ToLower() : FString();
		const float N = A.Num() > 1 ? FCString::Atof(*A[1]) : 0.f;
		const APlayerController* PC = W->GetFirstPlayerController();
		if (What == TEXT("up") && PC && PC->PlayerCameraManager)
		{
			S->Raise(N <= 0.f && S->GetLevel() != 0. ? S->GetLevel() : PC->PlayerCameraManager->GetCameraLocation().Z - 100. * (N > 0.f ? N : 340.f));
		}
		else if (What == TEXT("down"))
		{
			S->Lower();
		}
		else if (!What.IsEmpty() && !S->SetState(FName(*What), N))
		{
			UE_LOG(LogDHSea, Display, TEXT("no such sea: %s"), *What);
		}
		UE_LOG(LogDHSea, Display, TEXT("%s"), *S->Report());
	}));

	UMaterialInterface* Brush(const TCHAR* Name) { return LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/DragonsHeaven/Sea/%s.%s"), Name, Name)); }
}

UDHSeaSubsystem* UDHSeaSubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHSeaSubsystem>() : nullptr;
}

bool UDHSeaSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UDHSeaSubsystem::Deinitialize()
{
	Lower();
	Super::Deinitialize();
}

const FDHSeaBook& UDHSeaSubsystem::GetBook()
{
	if (!bRead)
	{
		bRead = true;
		FDHCatalogue::Read(TEXT("sea.json"), FDHSeaBook::StaticStruct(), &Book);
		if (Book.States.Num())
		{
			State = Was = Will = Book.States[0];
			Goal = State.Id;
		}
	}
	return Book;
}

/** 0 simple, 1 full, 2 fine. */
int32 UDHSeaSubsystem::Choice() const
{
	const UDHGraphicsSubsystem* G = UGameInstance::GetSubsystem<UDHGraphicsSubsystem>(GetWorld()->GetGameInstance());
	return G ? FMath::Clamp(G->GetOption(TEXT("Water")), 0, 2) : 1;
}

/** The pictures the waves are drawn into, and the brushes that draw them. */
bool UDHSeaSubsystem::Prepare()
{
	static const int32 Sizes[] = {128, 256, 512};
	const int32 Want = Sizes[Choice()];
	if (Size == Want && Moved.Num() == Bands)
	{
		return true;
	}
	Size = Want;
	Turn = 0;
	Moved.Reset();
	Slopes.Reset();
	MoveBrush.Reset();
	SlopeBrush.Reset();
	const auto Picture = [this]
	{
		UTextureRenderTarget2D* T = NewObject<UTextureRenderTarget2D>(this);
		T->RenderTargetFormat = RTF_RGBA16f;
		T->ClearColor = FLinearColor::Black;
		T->AddressX = T->AddressY = TA_Wrap;
		T->Filter = TF_Trilinear;
		T->bAutoGenerateMips = true;
		T->InitAutoFormat(Size, Size);
		T->UpdateResourceImmediate(true);
		return T;
	};
	for (int32 B = 0; B < Bands; ++B)
	{
		UMaterialInterface* Move = DHSeaLocal::Brush(*FString::Printf(TEXT("M_DH_SeaMove%d"), B));
		UMaterialInterface* Slope = DHSeaLocal::Brush(*FString::Printf(TEXT("M_DH_SeaSlope%d"), B));
		if (!Move || !Slope)
		{
			UE_LOG(LogDHSea, Warning, TEXT("the brushes of band %d are missing"), B);
			Moved.Reset();
			return false;
		}
		Moved.Add(Picture());
		Slopes.Add(Picture());
		Slopes.Add(Picture());
		MoveBrush.Add(UMaterialInstanceDynamic::Create(Move, this));
		SlopeBrush.Add(UMaterialInstanceDynamic::Create(Slope, this));
	}
	return true;
}

void UDHSeaSubsystem::Fetch()
{
	GetBook();
	if (Kept.IsEmpty())
	{
		Kept.Add(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/DragonsHeaven/Sea/SM_DH_SeaNet.SM_DH_SeaNet")));
		Kept.Add(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/DragonsHeaven/Sea/SM_DH_SeaNetWide.SM_DH_SeaNetWide")));
		Kept.Add(DHSeaLocal::Brush(TEXT("M_DH_Sea")));
		for (int32 B = 0; B < Bands; ++B)
		{
			Kept.Add(DHSeaLocal::Brush(*FString::Printf(TEXT("M_DH_SeaMove%d"), B)));
			Kept.Add(DHSeaLocal::Brush(*FString::Printf(TEXT("M_DH_SeaSlope%d"), B)));
		}
	}
}

void UDHSeaSubsystem::Raise(double To)
{
	Level = To;
	if (Net || !GetWorld())
	{
		return;
	}
	GetBook();
	const int32 Fine = Laid = Choice();
	if (Blend < 1.f)
	{
		State = Will;
		Blend = 1.f;
	}
	UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, Fine ? TEXT("/Game/DragonsHeaven/Sea/SM_DH_SeaNet.SM_DH_SeaNet") : TEXT("/Game/DragonsHeaven/Sea/SM_DH_SeaNetWide.SM_DH_SeaNetWide"));
	UMaterialInterface* P = DHSeaLocal::Brush(TEXT("M_DH_Sea"));
	if (Book.Bands.Num() != Bands || !Book.States.Num() || !M || !P || !Prepare())
	{
		UE_LOG(LogDHSea, Warning, TEXT("no sea: something of it is missing"));
		return;
	}
	FActorSpawnParameters Spawn;
	Spawn.ObjectFlags |= RF_Transient;
	Host = GetWorld()->SpawnActor<AActor>(Spawn);
	Net = NewObject<UStaticMeshComponent>(Host);
	Net->SetMobility(EComponentMobility::Movable);
	Net->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Net->SetGenerateOverlapEvents(false);
	Net->SetCanEverAffectNavigation(false);
	Net->SetCastShadow(false);
	Net->bReceivesDecals = false;
	Net->bAffectDynamicIndirectLighting = false;
	Net->bAffectDistanceFieldLighting = false;
	Net->bVisibleInRayTracing = false;
	// the net is a kilometre wide until the paint spreads it to the horizon
	Net->SetBoundsScale(26.f);
	Net->SetStaticMesh(M);
	Host->SetRootComponent(Net);
	Net->RegisterComponent();
	Look = UMaterialInstanceDynamic::Create(P, this);
	Net->SetMaterial(0, Look);
	Clock = 0.;
	Had = Come;
	// a sea that has been there for a while: the foam of the last seconds lies on it
	for (int32 I = 0; I < 12; ++I)
	{
		Clock += 0.25;
		Wave(0.25f);
	}
	Paint();
}

void UDHSeaSubsystem::Lower()
{
	if (Host)
	{
		Host->Destroy();
	}
	Host = nullptr;
	Net = nullptr;
	Look = nullptr;
	Moved.Reset();
	Slopes.Reset();
	MoveBrush.Reset();
	SlopeBrush.Reset();
	Size = 0;
	Flies = nullptr;
}

bool UDHSeaSubsystem::SetState(FName To, float Seconds)
{
	const FDHSeaState* S = GetBook().States.FindByPredicate([To](const FDHSeaState& X) { return X.Id == To; });
	if (!S)
	{
		return false;
	}
	Goal = To;
	Was = State;
	Will = *S;
	Takes = Seconds;
	Blend = 0.f;
	if (Seconds <= 0.f)
	{
		State = Will;
		Blend = 1.f;
	}
	return true;
}

void UDHSeaSubsystem::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!Net)
	{
		return;
	}
	if (Blend < 1.f)
	{
		Blend = FMath::Min(Blend + Dt / Takes, 1.f);
		const float K = FMath::SmoothStep(0.f, 1.f, Blend);
		State = Will;
		for (float FDHSeaState::*V : {&FDHSeaState::Wind, &FDHSeaState::Swell, &FDHSeaState::High, &FDHSeaState::Chop, &FDHSeaState::Breaks, &FDHSeaState::Stay, &FDHSeaState::Gloom, &FDHSeaState::Clear, &FDHSeaState::Rain})
		{
			State.*V = FMath::Lerp(Was.*V, Will.*V, K);
		}
	}
	Clock += Dt;
	if (Laid != Choice())
	{
		// somebody is in the settings: laid out anew, as fine as is wanted now
		const TWeakObjectPtr<const AActor> Whose = Flies;
		Lower();
		Raise(Level);
		Flies = Whose;
	}
	if (!Net || !Prepare())
	{
		return;
	}
	if (Dt > 0.f)
	{
		Wave(Dt);
	}
	Paint();
	Had = Come;
}

void UDHSeaSubsystem::Wave(float Dt)
{
	const auto Set = [&](UMaterialInstanceDynamic* M, int32 B)
	{
		M->SetScalarParameterValue(TEXT("Now"), float(Clock));
		M->SetScalarParameterValue(TEXT("Wind"), State.Wind);
		M->SetScalarParameterValue(TEXT("Swell"), State.Swell);
		M->SetScalarParameterValue(TEXT("High"), State.High);
		M->SetScalarParameterValue(TEXT("Chop"), State.Chop);
	};
	for (int32 B = 0; B < Bands; ++B)
	{
		Set(MoveBrush[B], B);
		UKismetRenderingLibrary::DrawMaterialToRenderTarget(this, Moved[B], MoveBrush[B]);
		UMaterialInstanceDynamic* S = SlopeBrush[B];
		Set(S, B);
		S->SetScalarParameterValue(TEXT("Stay"), FMath::Exp(-Dt / FMath::Max(State.Stay, 0.1f)));
		S->SetScalarParameterValue(TEXT("Breaks"), State.Breaks);
		S->SetTextureParameterValue(TEXT("Old"), Slopes[2 * B + Turn]);
		UKismetRenderingLibrary::DrawMaterialToRenderTarget(this, Slopes[2 * B + 1 - Turn], S);
	}
	Turn = 1 - Turn;
}

void UDHSeaSubsystem::Paint()
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const FVector Eye = PC && PC->PlayerCameraManager ? PC->PlayerCameraManager->GetCameraLocation() : FVector::ZeroVector;
	// the net hangs under the eye; it is not moved, or it would tell the picture that the water moves with it
	const FVector At(FMath::GridSnap(Eye.X, 100000.), FMath::GridSnap(Eye.Y, 100000.), Level);
	if (!Net->GetComponentLocation().Equals(At, 1.))
	{
		Net->SetWorldLocation(At);
	}
	const double A = FMath::DegreesToRadians(double(Book.WindTo));
	const FVector2D Along(FMath::Cos(A), FMath::Sin(A)), Across(-FMath::Sin(A), FMath::Cos(A));
	const auto Turned = [&](const FVector2D& V) { return FVector2D(V | Along, V | Across); };
	// metres from here on, x along the wind, counted from the middle of the net: there the numbers are small
	const FVector2D E = Turned(FVector2D(Eye) - FVector2D(At)) / 100.;
	const FVector2D F = Turned(Come - FVector2D(At)) / 100., Fw = Turned(Had - Come) / 100.;
	Look->SetVectorParameterValue(TEXT("Turn"), FLinearColor(float(Along.X), float(Along.Y), 0.f, 0.f));
	Look->SetVectorParameterValue(TEXT("Hangs"), FLinearColor(float(E.X), float(E.Y), float((Eye.Z - Level) / 100.), 0.f));
	Look->SetVectorParameterValue(TEXT("Flow"), FLinearColor(float(F.X), float(F.Y), float(Fw.X), float(Fw.Y)));
	Look->SetScalarParameterValue(TEXT("Wind"), State.Wind);
	Look->SetScalarParameterValue(TEXT("Coarse"), Choice() ? 1.f : 2.f);
	Look->SetScalarParameterValue(TEXT("Heavy"), FMath::Sqrt(FMath::Square(State.Swell) + FMath::Square(0.021f * State.Wind * State.Wind)) * State.High * 0.5f);
	Look->SetScalarParameterValue(TEXT("Gloom"), State.Gloom);
	Look->SetScalarParameterValue(TEXT("Clear"), State.Clear);
	FLinearColor Loss = FLinearColor::Black;
	const float Peak = 7.593f / FMath::Max(FMath::Square(State.Wind), 0.5f);
	for (int32 B = 0; B < Bands; ++B)
	{
		const FDHSeaBand& W = Book.Bands[B];
		float Sum = 0.f;
		for (int32 I = 0; I < W.Number.Num(); ++I)
		{
			const float K = W.Number[I];
			Sum += FMath::Square(W.Height[I] * State.High * K * FMath::Exp(-0.625f * FMath::Square(Peak / K))) * 0.5f;
		}
		Loss.Component(B) = Sum;
		Look->SetTextureParameterValue(*FString::Printf(TEXT("A%d"), B), Moved[B]);
		Look->SetTextureParameterValue(*FString::Printf(TEXT("B%d"), B), Slopes[2 * B + Turn]);
	}
	Look->SetVectorParameterValue(TEXT("Loss"), Loss);
	const AActor* Ship = Flies.Get();
	FLinearColor S(0.f, 0.f, 1.f, 0.f);
	if (Ship)
	{
		const FVector2D P = Turned(FVector2D(Ship->GetActorLocation()) - FVector2D(At)) / 100., Ahead = Turned(FVector2D(Ship->GetActorForwardVector())).GetSafeNormal();
		S = FLinearColor(float(P.X), float(P.Y), float(Ahead.X), float(Ahead.Y));
	}
	Look->SetVectorParameterValue(TEXT("Ship"), S);
	Look->SetScalarParameterValue(TEXT("ShipHigh"), Ship ? float((Ship->GetActorLocation().Z - Level) / 100.) : -100000.f);
}

FString UDHSeaSubsystem::Report() const
{
	return FString::Printf(TEXT("sea: %s at %.0f m, %s (%.0f%%), wind %.1f m/s, swell %.1f m, gloom %.2f, pictures of %d, come %.0f m"), Net ? TEXT("up") : TEXT("down"), Level / 100., *Goal.ToString(), Blend * 100.f, State.Wind, State.Swell, State.Gloom, Size, Come.Size() / 100.);
}
