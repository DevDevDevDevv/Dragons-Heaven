#include "DHIntroduction.h"
#include "CanvasItem.h"
#include "DHCityData.h"
#include "DHCombatDraw.h"
#include "DHCrowdSubsystem.h"
#include "DHDeckMap.h"
#include "DHMapSubsystem.h"
#include "DHProgress.h"
#include "DHSky.h"
#include "DHTitleSubsystem.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"
#include "GameFramework/HUD.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"

#define LOCTEXT_NAMESPACE "DHIntroduction"

namespace DHIntroduction
{
	static const FName Desk(TEXT("research_desk"));

	static const FDHCityMark* DeskIn(const UWorld* W)
	{
		const UDHMapSubsystem* Map = UDHMapSubsystem::Get(W);
		return Map && Map->GetCity() ? Map->GetCity()->Mark(Desk) : nullptr;
	}
}

UDHIntroductionSubsystem* UDHIntroductionSubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHIntroductionSubsystem>() : nullptr;
}

void UDHIntroductionSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	HudHandle = AHUD::OnHUDPostRender.AddUObject(this, &UDHIntroductionSubsystem::OnHud);
}

void UDHIntroductionSubsystem::Deinitialize()
{
	AHUD::OnHUDPostRender.Remove(HudHandle);
	Super::Deinitialize();
}

bool UDHIntroductionSubsystem::IsDue() const
{
	const UDHWorldProgress* W = UDHWorldProgress::Get(this);
	return W && !W->Now().bResearch && DHIntroduction::DeskIn(GetWorld());
}

bool UDHIntroductionSubsystem::IsShut() const
{
	const UDHSkySubsystem* Sky = UDHSkySubsystem::Get(this);
	return Sky && !Sky->IsOpen(DHIntroduction::Desk);
}

FVector UDHIntroductionSubsystem::Where() const
{
	const UDHCrowdSubsystem* Crowd = GetWorld()->GetSubsystem<UDHCrowdSubsystem>();
	const int32 I = Crowd ? Crowd->GetEngineer() : -1;
	if (I >= 0 && !IsShut())
	{
		return Crowd->FaceOf(Crowd->GetPeople()[I]) + FVector(0, 0, 26.f);
	}
	const FDHCityMark* M = DHIntroduction::DeskIn(GetWorld());
	return M ? M->At + FVector(0, 0, 180.f) : FVector::ZeroVector;
}

FText UDHIntroductionSubsystem::Title() const
{
	if (IsShut())
	{
		const int32 Opens = FMath::RoundToInt(UDHSkySubsystem::Get(this)->OpensAt(DHIntroduction::Desk) * 60.f);
		return FText::Format(LOCTEXT("Shut", "House of Design, opens {0}"), FText::FromString(FString::Printf(TEXT("%d:%02d"), Opens / 60, Opens % 60)));
	}
	return LOCTEXT("Head", "Head engineer");
}

void UDHIntroductionSubsystem::AddMarks(TArray<FDHMapMark>& Out) const
{
	if (!IsDue())
	{
		return;
	}
	const UDHMapSubsystem* Map = UDHMapSubsystem::Get(GetWorld());
	FDHMapMark& M = Out.AddDefaulted_GetRef();
	M.At = FVector2D(Where());
	M.Icon = EDHMapIcon::Talk;
	M.Name = Title();
	// out in the desert the small map has other things to say
	M.bAlways = Map->InCity(Map->GetPlayer());
}

void UDHIntroductionSubsystem::Lead() const
{
	if (UDHMapSubsystem* Map = DHIntroduction::DeskIn(GetWorld()) ? UDHMapSubsystem::Get(GetWorld()) : nullptr)
	{
		Map->SetGoal(FVector2D(Where()), LOCTEXT("Head", "Head engineer"));
	}
}

FString UDHIntroductionSubsystem::Report() const
{
	const UDHCrowdSubsystem* Crowd = GetWorld()->GetSubsystem<UDHCrowdSubsystem>();
	const int32 I = Crowd ? Crowd->GetEngineer() : -1;
	return FString::Printf(TEXT("due %d, engineer %d %s (%s), at %s, %s"), IsDue(), I, I >= 0 ? *Crowd->GetPeople()[I].Look.Name : TEXT("nobody"),
		I >= 0 ? *UDHCrowdSubsystem::Trade(Crowd->GetPeople()[I]).ToString() : TEXT(""), *Where().ToCompactString(), *Title().ToString());
}

void UDHIntroductionSubsystem::OnHud(AHUD* Hud, UCanvas* Canvas)
{
	using namespace DHCombatDraw;
	if (!Hud || !Canvas || Hud->GetWorld() != GetWorld() || UDHTitleSubsystem::Covers(GetWorld()) || !IsDue())
	{
		return;
	}
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Me = PC ? PC->GetPawn() : nullptr;
	const UDHDeckMap* Ship = UDHDeckMap::Get(this);
	if (!Me || (Ship && Ship->IsOn()))
	{
		return;
	}
	// with the height: from the airship over the roofs nobody is to be pointed out below
	const FVector At = Where();
	const double Far = FVector::Distance(At, Me->GetActorLocation());
	const float A = FMath::Clamp(float(12000. - Far) / 2500.f, 0.f, 1.f);
	const FVector P = A > 0.f ? Canvas->Project(At) : FVector::ZeroVector;
	if (P.Z <= 0.)
	{
		return;
	}
	// a red square on its corner with a stroke and a dot in it, standing on a point just over the head
	const float K = FMath::Max(Canvas->SizeY / 900.f, .5f), R = 13.f * K;
	const float Bob = 3.f * K * FMath::Sin(float(GetWorld()->GetRealTimeSeconds()) * 2.6f);
	const FVector2D Mid(P.X, P.Y - R * 1.7f - 4.f * K + Bob);
	const auto Diamond = [&](float Half, const FLinearColor& C)
	{
		const float Side = Half * UE_SQRT_2;
		FCanvasTileItem T(Mid - FVector2D(Side * .5f), FVector2D(Side), C);
		T.BlendMode = SE_BLEND_Translucent;
		T.PivotPoint = FVector2D(.5, .5);
		T.Rotation = FRotator(0, 45, 0);
		Canvas->DrawItem(T);
	};
	Diamond(R * 1.42f, Ink(A));
	Diamond(R * 1.24f, Paper(A));
	Diamond(R, Red(A));
	Box(Canvas, Mid + FVector2D(-1.6f * K, -7.f * K), FVector2D(3.2f * K, 8.f * K), Paper(A));
	Box(Canvas, Mid + FVector2D(-1.6f * K, 3.4f * K), FVector2D(3.2f * K, 3.2f * K), Paper(A));
	// who it is, and what for
	const FText Who = Title(), What = Far > 900. ? FText::Format(LOCTEXT("Metres", "{0} m"), FMath::RoundToInt(Far / 100.)) : LOCTEXT("Opens", "Opens research");
	const FSlateFontInfo Big = Type("Bold", 12 * K), Low = Type("Regular", 10 * K);
	const FVector2D Size(FMath::Max(Measure(Who, Big).X, Measure(What, Low).X) + 18.f * K, 37.f * K);
	const FVector2D Card(Mid.X - Size.X * .5, Mid.Y - R * 1.42f - 6.f * K - Size.Y);
	Box(Canvas, Card, Size, Paper(.93f * A));
	Box(Canvas, Card + FVector2D(0, Size.Y - 2.5f * K), FVector2D(Size.X, 2.5f * K), Red(A));
	Write(Canvas, FVector2D(Mid.X, Card.Y + 2.f * K), Who, Big, Ink(A), .5f);
	Write(Canvas, FVector2D(Mid.X, Card.Y + 18.f * K), What, Low, Red(A), .5f);
}

#undef LOCTEXT_NAMESPACE
