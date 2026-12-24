#include "DHShipTanks.h"

#include "Components/BoxComponent.h"
#include "DHAirship.h"
#include "DHHoverMovementComponent.h"
#include "DHHoverTank.h"
#include "Dom/JsonObject.h"
#include "Engine/AssetManager.h"
#include "Engine/StreamableManager.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

DEFINE_LOG_CATEGORY_STATIC(LogDHShipTanks, Log, All);

namespace DHShipTanks
{
	const TCHAR* Path = TEXT("/Game/DragonsHeaven/Vehicles/Breakwater/BP_DH_HoverTank.BP_DH_HoverTank_C");
	/** She must be this near for them to come, and this far for them to go, cm. */
	constexpr double Near = 120000., Far = 170000.;
	constexpr float Pace = 720.f, Rest = 70.f;
}

UDHShipTanks::UDHShipTanks()
{
	PrimaryComponentTick.bCanEverTick = true;
}

bool UDHShipTanks::Read()
{
	FString Text;
	TSharedPtr<FJsonObject> O;
	if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("DragonsHeaven/Data/ship_tanks.json"))) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), O) || !O)
	{
		return false;
	}
	const auto Line = [](const TArray<TSharedPtr<FJsonValue>>& A)
	{
		TArray<FVector> R;
		for (const TSharedPtr<FJsonValue>& V : A)
		{
			const TArray<TSharedPtr<FJsonValue>>& P = V->AsArray();
			if (P.Num() > 1)
			{
				R.Add(FVector(P[0]->AsNumber(), P[1]->AsNumber(), 0.) * 100.);
			}
		}
		return R;
	};
	const TArray<TSharedPtr<FJsonValue>>* A;
	if (O->TryGetArrayField(TEXT("loop"), A))
	{
		Loop = Line(*A);
	}
	if (O->TryGetArrayField(TEXT("parks"), A))
	{
		for (const TSharedPtr<FJsonValue>& V : *A)
		{
			Parks.Add(Line(V->AsArray()));
		}
	}
	return Loop.Num() > 2 && Parks.Num() > 0;
}

FVector UDHShipTanks::On(const TArray<FVector>& Way, double Along)
{
	for (int32 I = 1; I < Way.Num(); ++I)
	{
		const double L = FVector::Dist2D(Way[I - 1], Way[I]);
		if (Along <= L)
		{
			return FMath::Lerp(Way[I - 1], Way[I], L > 1. ? Along / L : 1.);
		}
		Along -= L;
	}
	return Way.Num() ? Way.Last() : FVector::ZeroVector;
}

double UDHShipTanks::Length(const TArray<FVector>& Way)
{
	double L = 0.;
	for (int32 I = 1; I < Way.Num(); ++I)
	{
		L += FVector::Dist2D(Way[I - 1], Way[I]);
	}
	return L;
}

/** From the mouth or from its place on the apron, once round the ship, and to that place. */
TArray<FVector> UDHShipTanks::Round(int32 Park, bool bFromMouth) const
{
	const ADHAirship* Ship = CastChecked<ADHAirship>(GetOwner());
	TArray<FVector> R;
	if (!bFromMouth)
	{
		for (int32 I = Parks[Park].Num() - 1; I > 0; --I)
		{
			R.Add(Parks[Park][I]);
		}
	}
	R.Append(Loop);
	for (int32 I = 1; I < Parks[Park].Num(); ++I)
	{
		R.Add(Parks[Park][I]);
	}
	for (FVector& P : R)
	{
		P = Ship->ToWorld(P);
	}
	return R;
}

void UDHShipTanks::Come()
{
	const ADHAirship* Ship = CastChecked<ADHAirship>(GetOwner());
	UClass* Class = Loading.IsValid() ? Cast<UClass>(Loading->GetLoadedAsset()) : nullptr;
	if (!Class)
	{
		return;
	}
	for (int32 I = 0; I < FMath::Min(Parks.Num(), 4); ++I)
	{
		// one at the foot of the ramp, one behind it still on the slope, two on the apron
		const FVector Place = I == 0 ? FVector(14700., 0., 330.) : I == 1 ? FVector(12250., 0., 640.) : Parks[I].Last() + FVector(0., 0., 330.);
		const FRotator Facing(I == 1 ? -12. : 0., Ship->GetActorRotation().Yaw + (I < 2 ? 0. : 180.), 0.);
		const FTransform Where(Facing, Ship->ToWorld(Place));
		ADHHoverTank* V = GetWorld()->SpawnActorDeferred<ADHHoverTank>(Class, Where, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
		if (!V)
		{
			continue;
		}
		V->Team = 1;
		V->bAIEnabled = false;
		V->BoardDistance = 0.f;
		V->FinishSpawning(Where);
		FTank& T = Tanks.AddDefaulted_GetRef();
		T.Who = V;
		T.Park = I;
		T.Wait = I == 0 ? 3.f : I == 1 ? 9.f : 45.f + 14.f * I;
		T.Way = Round(I, I < 2);
		if (I == 1)
		{
			T.Way.Insert(Where.GetLocation(), 0);
		}
	}
	UE_LOG(LogDHShipTanks, Display, TEXT("%d hover tanks at the station"), Tanks.Num());
}

void UDHShipTanks::Go()
{
	for (FTank& T : Tanks)
	{
		if (ADHHoverTank* V = T.Who.Get())
		{
			V->Destroy();
		}
	}
	Tanks.Reset();
}

void UDHShipTanks::EndPlay(const EEndPlayReason::Type Reason)
{
	Go();
	Super::EndPlay(Reason);
}

void UDHShipTanks::Fight()
{
	for (FTank& T : Tanks)
	{
		if (ADHHoverTank* V = T.Who.Get())
		{
			V->Hover->bPowered = true;
			V->bAIEnabled = true;
		}
	}
	Tanks.RemoveAll([](const FTank& T) { return !T.Who.IsValid(); });
}

/** Anybody within a tank's length before its nose: another tank, a man, her. */
bool UDHShipTanks::Blocked(const ADHHoverTank& V) const
{
	const FVector Ahead = V.GetActorForwardVector().GetSafeNormal2D(), From = V.GetActorLocation() + Ahead * 780.;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHShipTanks), false, &V);
	return GetWorld()->OverlapAnyTestByObjectType(From + Ahead * 420., FRotationMatrix::MakeFromX(Ahead).ToQuat(), FCollisionObjectQueryParams(ECC_Pawn), FCollisionShape::MakeBox(FVector(560., 430., 260.)), Q);
}

void UDHShipTanks::Drive(FTank& T, float DeltaTime)
{
	ADHHoverTank* V = T.Who.Get();
	UDHHoverMovementComponent* H = V->Hover;
	const FVector Me = V->GetActorLocation(), Fore = V->GetActorForwardVector().GetSafeNormal2D();
	// it looks where it goes, and now and then to both sides
	const float Scan = 16.f * FMath::Sin(GetWorld()->GetTimeSeconds() * 0.23f + T.Park * 2.1f);
	V->AimPoint = Me + FRotator(0., Scan, 0.).RotateVector(Fore) * 15000. + FVector(0., 0., 260.);
	if (T.Wait > 0.f)
	{
		T.Wait -= DeltaTime;
		H->Throttle = H->Steering = 0.f;
		H->bBrake = true;
		// at rest it settles on the ground
		H->bPowered = T.bRound ? T.Wait < 4.f : true;
		return;
	}
	const double Whole = Length(T.Way);
	while (T.Along < Whole && FVector::Dist2D(On(T.Way, T.Along), Me) < 1000.)
	{
		T.Along += 100.;
	}
	const FVector To = On(T.Way, T.Along);
	if (T.Along >= Whole && FVector::Dist2D(To, Me) < 350.)
	{
		T.bRound = true;
		T.Along = 0.;
		T.Wait = DHShipTanks::Rest + 12.f * T.Park;
		T.Way = Round(T.Park, false);
		return;
	}
	if ((T.Look -= DeltaTime) <= 0.f)
	{
		T.Look = 0.25f;
		T.bHeld = Blocked(*V);
	}
	const float Off = FMath::FindDeltaAngleDegrees(V->GetActorRotation().Yaw, (To - Me).Rotation().Yaw);
	const float Left = float(FMath::Max(Whole - T.Along, 0.) + FVector::Dist2D(To, Me));
	const float Want = T.bHeld ? 0.f : DHShipTanks::Pace * FMath::Clamp(1.15f - FMath::Abs(Off) / 60.f, 0.f, 1.f) * FMath::Clamp(Left / 1600.f, 0.25f, 1.f);
	H->bPowered = true;
	H->bBoost = false;
	H->Steering = FMath::Clamp(Off / 28.f, -1.f, 1.f);
	H->Throttle = FMath::Clamp((Want - H->GetForwardSpeed()) / 300.f, -0.6f, 1.f);
	H->bBrake = T.bHeld || Want < 40.f;
}

void UDHShipTanks::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	const ADHAirship* Ship = Cast<ADHAirship>(GetOwner());
	if (!Ship || !GetWorld()->IsGameWorld())
	{
		return;
	}
	for (FTank& T : Tanks)
	{
		const ADHHoverTank* V = T.Who.Get();
		if (V && !V->IsWrecked() && !V->bAIEnabled && !V->GetController())
		{
			Drive(T, DeltaTime);
		}
	}
	if ((Since += DeltaTime) < 0.5f)
	{
		return;
	}
	Since = 0.f;
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Her = PC ? PC->GetPawn() : nullptr;
	if (!Her)
	{
		return;
	}
	const EDHShipStage Stage = Ship->GetStage();
	const double Away = FVector::Dist2D(Her->GetActorLocation(), Ship->GetActorLocation());
	if (Tanks.Num())
	{
		// they stay where they are as the ship goes up, and are gone once the station is far below
		if (Stage == EDHShipStage::Docked ? Away > DHShipTanks::Far : Stage != EDHShipStage::Lifting && Stage != EDHShipStage::Crossing)
		{
			Go();
		}
	}
	else if (Stage == EDHShipStage::Docked && Away < DHShipTanks::Near)
	{
		if (!bRead)
		{
			bRead = true;
			if (!Read())
			{
				UE_LOG(LogDHShipTanks, Warning, TEXT("ship_tanks.json is missing or cannot be read"));
				Parks.Reset();
			}
		}
		if (Parks.IsEmpty())
		{
			return;
		}
		if (!Loading.IsValid())
		{
			Loading = UAssetManager::GetStreamableManager().RequestAsyncLoad(FSoftObjectPath(DHShipTanks::Path));
		}
		else if (Loading->HasLoadCompleted())
		{
			// not before there is ground for them
			FHitResult H;
			const FVector P = Ship->ToWorld(Parks[0].Last());
			if (GetWorld()->LineTraceSingleByObjectType(H, P + FVector(0., 0., 1500.), P - FVector(0., 0., 3000.), FCollisionObjectQueryParams(ECC_WorldStatic)))
			{
				Come();
			}
		}
	}
}
