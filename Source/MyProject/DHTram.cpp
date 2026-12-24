#include "DHTram.h"

#include "DHBlast.h"
#include "DHCityData.h"
#include "DHCombatDraw.h"
#include "DHTitleSubsystem.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/Canvas.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/HUD.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Rendering/SlateRenderer.h"
#include "Styling/CoreStyle.h"

namespace DHTramSize
{
	constexpr double Apart = 650.;		// from the middle of the train to the middle of a carriage's own measure
	constexpr double Bogie = 390.;
	constexpr double Nose = 1300.;		// from the middle to the bumper
	constexpr double Gap = 3700.;		// from the middle of one train to the next, at the least
	constexpr float LeafX = 185.5f, LeafShut = 38.25f, LeafSlide = 74.f;
	constexpr float Brake = 82.f, Gain = 88.f;
	constexpr float Sample = 200.f;
}

ADHTram::ADHTram()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	const auto Make = [this](const FString& Name, USceneComponent* On)
	{
		UStaticMeshComponent* C = CreateDefaultSubobject<UStaticMeshComponent>(*Name);
		C->SetupAttachment(On);
		C->SetMobility(EComponentMobility::Movable);
		C->SetCollisionProfileName(UCollisionProfile::BlockAllDynamic_ProfileName);
		C->SetGenerateOverlapEvents(false);
		C->SetCanEverAffectNavigation(false);
		C->SetRenderCustomDepth(true);
		C->SetCustomDepthStencilValue(2);
		C->bReceivesDecals = false;
		return C;
	};
	for (int32 I = 0; I < NumCars; ++I)
	{
		UStaticMeshComponent* C = Make(FString::Printf(TEXT("Car%d"), I), RootComponent);
		Cars.Add(C);
		for (int32 K = 0; K < 8; ++K)
		{
			Leaves.Add(Make(FString::Printf(TEXT("Leaf%d_%d"), I, K), C));
		}
		for (int32 K = 0; K < 2; ++K)
		{
			UTextRenderComponent* W = CreateDefaultSubobject<UTextRenderComponent>(*FString::Printf(TEXT("Words%d_%d"), I, K));
			W->SetupAttachment(C);
			W->SetHorizontalAlignment(EHTA_Center);
			W->SetVerticalAlignment(EVRTA_TextCenter);
			W->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			W->SetCastShadow(false);
			// the first over the way to the other carriage, for those inside; the second over the windscreen
			W->SetRelativeLocationAndRotation(K ? FVector(0, 615.f, 316.f) : FVector(0, -572.f, 286.f), FRotator(0, 90.f, 0));
			W->SetWorldSize(K ? 19.f : 15.f);
			W->SetTextRenderColor(K ? FColor(52, 34, 22) : FColor(120, 38, 26));
			W->SetText(FText::GetEmpty());
			Words.Add(W);
		}
	}
	Bellows = Make(TEXT("Bellows"), RootComponent);
}

USceneComponent* ADHTram::GetCarBody(int32 I) const
{
	return Cars.IsValidIndex(I) ? Cars[I].Get() : nullptr;
}

const TArray<FDHTramSeat>& ADHTram::Seats()
{
	static TArray<FDHTramSeat> All;
	if (All.IsEmpty())
	{
		for (const float S : {-1.f, 1.f})
		{
			for (const float Y : {-532.f, -446.f, -180.f, -115.f, -50.f, 15.f, 80.f, 345.f, 428.f})
			{
				All.Add({FVector(S * 131.f, Y, Floor), S > 0 ? 180.f : 0.f, true});
			}
		}
		// and two who would rather stand, with their backs to the driver
		All.Add({FVector(-42.f, 442.f, Floor), -80.f, false});
		All.Add({FVector(38.f, 452.f, Floor), -102.f, false});
	}
	return All;
}

void ADHTram::BeginPlay()
{
	Super::BeginPlay();
	for (UStaticMeshComponent* C : Cars)
	{
		C->SetStaticMesh(Car);
	}
	for (UStaticMeshComponent* C : Leaves)
	{
		C->SetStaticMesh(Leaf);
	}
	Bellows->SetStaticMesh(Joint);
	if (!City || City->Rail.Num() < 8 || City->Stops.Num() < 2 || City->RailLength < 1000.f || !Car)
	{
		SetActorTickEnabled(false);
		return;
	}
	// bends are taken slowly enough to stand in, and it knows of them in good time
	const int32 N = FMath::CeilToInt32(City->RailLength / DHTramSize::Sample);
	Pacing.SetNum(N);
	for (int32 I = 0; I < N; ++I)
	{
		const double D = I * double(DHTramSize::Sample);
		const FVector2D A(RailAt(D) - RailAt(D - 700.)), B(RailAt(D + 700.) - RailAt(D));
		const double Turn = FMath::Abs(FMath::Atan2(A.X * B.Y - A.Y * B.X, A | B));
		Pacing[I] = float(FMath::Clamp(FMath::Sqrt(135. * 700. / FMath::Max(Turn, .001)), 430., double(Speed)));
	}
	for (int32 I = 2 * N - 1; I >= 0; --I)
	{
		Pacing[I % N] = FMath::Min(Pacing[I % N], FMath::Sqrt(FMath::Square(Pacing[(I + 1) % N]) + 2.f * 60.f * DHTramSize::Sample));
	}
	Next = FMath::Clamp(First, 0, City->Stops.Num() - 1);
	Lay(City->Stops[Next].Along);
	Before = Place[0];
	Phase = EPhase::Open;
	Doors = 1.f;
	Rest = FMath::Lerp(.45f, 1.f, FMath::Frac(First * .37f)) * Wait;		// they do not all leave at one stroke
	SetDoors(Doors);
	Write();
	if (UDHTramLine* Line = GetWorld()->GetSubsystem<UDHTramLine>())
	{
		Line->Add(this);
	}
}

void ADHTram::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UDHTramLine* Line = GetWorld() ? GetWorld()->GetSubsystem<UDHTramLine>() : nullptr)
	{
		Line->Remove(this);
	}
	Super::EndPlay(Reason);
}

FVector ADHTram::RailAt(double D) const
{
	const int32 N = City->Rail.Num();
	double U = FMath::Fmod(D / City->RailLength, 1.0);
	U = (U < 0 ? U + 1.0 : U) * N;
	const int32 I = int32(U);
	const double T = U - I;
	const auto P = [&](int32 K) -> const FVector& { return City->Rail[(I + K + N) % N]; };
	// a smooth curve through the points
	const FVector A = P(-1), B = P(0), C = P(1), E = P(2);
	return .5 * (2.0 * B + (C - A) * T + (2.0 * A - 5.0 * B + 4.0 * C - E) * T * T + (3.0 * B - A - 3.0 * C + E) * T * T * T);
}

void ADHTram::SetAlong(float To)
{
	Lay(To);
	if (!City || City->Stops.IsEmpty())
	{
		return;
	}
	double Near = MAX_dbl;
	for (int32 K = 0; K < City->Stops.Num(); ++K)
	{
		const double D = FMath::Fmod(City->Stops[K].Along - To + 2. * City->RailLength, double(City->RailLength));
		if (D > 100. && D < Near)
		{
			Near = D;
			Next = K;
		}
	}
	Phase = EPhase::Run;
	Pace = Push = 0.f;
	SetDoors(0.f);
	Write();
}

void ADHTram::Lay(double To)
{
	Along = To;
	if (!City || City->Rail.Num() < 8 || City->RailLength < 1000.f)
	{
		return;
	}
	for (int32 I = 0; I < NumCars; ++I)
	{
		// each carriage stands on its two bogies; the second runs backwards
		const double Mid = Along + (I ? -DHTramSize::Apart : DHTramSize::Apart);
		const FVector A = RailAt(Mid - DHTramSize::Bogie), B = RailAt(Mid + DHTramSize::Bogie);
		const FVector Y = (I ? A - B : B - A).GetSafeNormal();
		Place[I] = FTransform(FRotationMatrix::MakeFromYZ(Y, FVector::UpVector).ToQuat(), (A + B) * .5);
		Cars[I]->SetWorldTransform(Place[I]);
	}
	const FVector A = Place[0].TransformPosition(FVector(0, -DHTramSize::Apart + 65., 0)), B = Place[1].TransformPosition(FVector(0, -DHTramSize::Apart + 65., 0));
	Bellows->SetWorldTransform(FTransform(FRotationMatrix::MakeFromYZ((A - B).GetSafeNormal(), FVector::UpVector).ToQuat(), (A + B) * .5));
}

void ADHTram::SetDoors(float To)
{
	Doors = To;
	const float Slide = FMath::SmoothStep(0.f, 1.f, Doors) * DHTramSize::LeafSlide;
	for (int32 I = 0; I < NumCars; ++I)
	{
		const float Open = SideAt(Next, I);
		for (int32 K = 0; K < 8; ++K)
		{
			const float Side = K & 1 ? 1.f : -1.f, End = K & 2 ? 1.f : -1.f, Y = Doorway[K >> 2];
			Leaves[I * 8 + K]->SetRelativeLocation(FVector(Side * DHTramSize::LeafX, Y + End * (DHTramSize::LeafShut + (Side == Open ? Slide : 0.f)), 0));
		}
	}
}

float ADHTram::SideAt(int32 Stop, int32 I) const
{
	if (!City || !City->Stops.IsValidIndex(Stop))
	{
		return 1.f;
	}
	// asked of the rail beside the platform, so that it can be answered from anywhere on the line
	const FDHTramStop& S = City->Stops[Stop];
	const FVector Ahead = RailAt(S.Along + 200.) - RailAt(S.Along - 200.), To = S.At.TransformVector(FVector(1, 0, 0));
	const double Left = Ahead.Y * To.X - Ahead.X * To.Y;		// +X of the first carriage lies to the left of its way
	return (Left > 0) == (I == 0) ? 1.f : -1.f;
}

void ADHTram::Write()
{
	const FText Name = City && City->Stops.IsValidIndex(Next) ? FText::FromString(City->Stops[Next].Name) : FText::GetEmpty();
	for (int32 I = 0; I < NumCars; ++I)
	{
		Words[I * 2]->SetText(FText::Format(Phase == EPhase::Run ? NSLOCTEXT("DHTram", "Next", "Next stop: {0}") : NSLOCTEXT("DHTram", "Here", "{0}"), Name));
		Words[I * 2 + 1]->SetText(NSLOCTEXT("DHTram", "Ring", "RING LINE"));
	}
}

float ADHTram::May(double D) const
{
	const int32 N = Pacing.Num();
	const double U = FMath::Fmod(D / DHTramSize::Sample, double(N));
	return Pacing[FMath::Clamp(int32(U < 0 ? U + N : U), 0, N - 1)];
}

bool ADHTram::Holds(const FVector& World, float Slack) const
{
	for (int32 I = 0; I < NumCars; ++I)
	{
		const FVector L = Place[I].InverseTransformPosition(World);
		if (FMath::Abs(L.X) < 178. + Slack && L.Y > -720. - Slack && L.Y < 495. + Slack && L.Z > 0. - Slack && L.Z < 340. + Slack)
		{
			return true;
		}
	}
	return false;
}

double ADHTram::Free()
{
	const double Ring = City->RailLength;
	const auto Ahead = [&](double D) { const double V = FMath::Fmod(D - Along, Ring); return V < 0 ? V + Ring : V; };
	double Left = 1e9;
	bBlocked = false;
	const UDHTramLine* Line = GetWorld()->GetSubsystem<UDHTramLine>();
	for (const ADHTram* T : Line->GetTrains())
	{
		if (T && T != this)
		{
			Left = FMath::Min(Left, FMath::Max(Ahead(T->Along) - DHTramSize::Gap, 0.));
		}
	}
	// somebody walks on the track
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* P = PC ? PC->GetPawn() : nullptr;
	if (P && Line->GetRidden() != this)
	{
		const FVector At = P->GetActorLocation();
		if (FVector::DistSquared2D(At, Place[0].GetLocation()) < FMath::Square(12000.))
		{
			const double R = P->GetSimpleCollisionRadius(), H = P->GetSimpleCollisionHalfHeight();
			for (double D = DHTramSize::Nose - 100.; D < DHTramSize::Nose + 1700. + Pace * Pace / (2. * DHTramSize::Brake); D += 150.)
			{
				const FVector Q = RailAt(Along + D);
				if (FVector::Dist2D(Q, At) < 215. + R && At.Z - H < Q.Z + 380. && At.Z + H > Q.Z + 20.)
				{
					Left = FMath::Min(Left, FMath::Max(D - DHTramSize::Nose - 320. - R, 0.));
					bBlocked = true;
					break;
				}
			}
		}
	}
	return Left;
}

void ADHTram::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Before = Place[0];
	const float Dt = FMath::Min(DeltaTime, .1f);
	const FVector Middle = Bellows->GetComponentLocation();
	// far from the player the doors are only a picture, and nobody reads the words
	if (const APlayerController* Eyes = GetWorld()->GetFirstPlayerController(); Eyes && Eyes->PlayerCameraManager)
	{
		const bool bWas = Words[0]->IsRegistered();
		const bool bNear = FVector::DistSquared(Eyes->PlayerCameraManager->GetCameraLocation(), Middle) < FMath::Square(bWas ? 8000. : 7000.);
		if (bNear != bWas)
		{
			for (UTextRenderComponent* W : Words)
			{
				bNear ? W->RegisterComponent() : W->UnregisterComponent();
			}
			for (UStaticMeshComponent* L : Leaves)
			{
				L->SetCollisionEnabled(bNear ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
				L->SetCastShadow(bNear);
			}
		}
	}
	switch (Phase)
	{
	case EPhase::Opening:
		SetDoors(FMath::Min(Doors + Dt / 1.1f, 1.f));
		if (Doors >= 1.f)
		{
			Phase = EPhase::Open;
		}
		break;
	case EPhase::Open:
		if ((Rest -= Dt) <= 0.f)
		{
			Phase = EPhase::Closing;
			FDHStock::Play(this, TEXT("SW_DH_TramBell"), Middle, .8f, 1.f, 9000.f);
			FDHStock::Play(this, TEXT("SW_DH_TramDoor"), Middle, .7f, .94f, 5000.f);
		}
		break;
	case EPhase::Closing:
	{
		// never on anybody
		const APlayerController* PC = GetWorld()->GetFirstPlayerController();
		const APawn* P = PC ? PC->GetPawn() : nullptr;
		for (int32 I = 0; P && I < NumCars; ++I)
		{
			const FVector L = Place[I].InverseTransformPosition(P->GetActorLocation());
			if (L.X * SideAt(Next, I) > 105. && L.X * SideAt(Next, I) < 255. && L.Z > 0. && L.Z < 330. && FMath::Min(FMath::Abs(L.Y - Doorway[0]), FMath::Abs(L.Y - Doorway[1])) < 125.)
			{
				Phase = EPhase::Opening;
				Rest = 2.f;
				return;
			}
		}
		SetDoors(FMath::Max(Doors - Dt / 1.3f, 0.f));
		if (Doors <= 0.f)
		{
			Phase = EPhase::Ready;
			Rest = .7f;
		}
		break;
	}
	case EPhase::Ready:
		if ((Rest -= Dt) <= 0.f)
		{
			Phase = EPhase::Run;
			Next = (Next + 1) % City->Stops.Num();
			Pace = Push = 0.f;
			SetDoors(0.f);
			Write();
		}
		break;
	case EPhase::Run:
	{
		const double Ring = City->RailLength;
		double Goal = FMath::Fmod(City->Stops[Next].Along - Along, Ring);
		Goal = Goal < -5. ? Goal + Ring : Goal;
		const double Clear = Free();
		const double Left = FMath::Min(Goal, Clear);
		// it gathers way and brakes softly: what is left decides how fast it may still be, and no change comes as a jolt
		const float Most = FMath::Min(May(Along), FMath::Sqrt(2.f * DHTramSize::Brake * float(FMath::Max(Left - 3., 0.))) + 7.f);
		const float Want = FMath::Clamp((Most - Pace) / .4f, -170.f, DHTramSize::Gain);
		Push = FMath::FInterpConstantTo(Push, Want, Dt, Want < Push ? 420.f : 90.f);
		Pace = FMath::Clamp(Pace + Push * Dt, 0.f, FMath::Max(Most * 1.04f, 7.f));
		if (Clear < 4.)
		{
			Pace = 0.f;
		}
		else
		{
			Pace = FMath::Max(Pace, 6.f);
		}
		if (bBlocked && GetWorld()->GetTimeSeconds() - Rang > 3.2f)
		{
			Rang = GetWorld()->GetTimeSeconds();
			FDHStock::Play(this, TEXT("SW_DH_TramBell"), Place[0].GetLocation(), 1.f, 1.06f, 14000.f);
		}
		const double Step = FMath::Min(double(Pace * Dt), Left);
		Lay(FMath::Fmod(Along + Step, Ring));
		if (Goal - Step < 1.5)
		{
			Lay(City->Stops[Next].Along);
			Pace = Push = 0.f;
			Phase = EPhase::Opening;
			Rest = Wait;
			Write();
			FDHStock::Play(this, TEXT("SW_DH_TramChime"), Middle, .75f, 1.f, 6500.f);
			FDHStock::Play(this, TEXT("SW_DH_TramDoor"), Middle, .7f, 1.f, 5000.f);
		}
		break;
	}
	}
	// whoever jumps in a moving carriage flies on with it
	const FVector Moves = DeltaTime > UE_SMALL_NUMBER ? (Place[0].GetLocation() - Before.GetLocation()) / DeltaTime : FVector::ZeroVector;
	for (UStaticMeshComponent* C : Cars)
	{
		C->ComponentVelocity = Moves;
	}
	Bellows->ComponentVelocity = Moves;
}

void ADHTram::Where(FVector& At, float& Yaw) const
{
	At = Bellows->GetComponentLocation();
	Yaw = float(Bellows->GetComponentRotation().Yaw) + 90.f;
}

// ---------------------------------------------------------------------------------------------- the line
bool UDHTramLine::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UDHTramLine::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	HudHandle = AHUD::OnHUDPostRender.AddUObject(this, &UDHTramLine::OnHud);
}

void UDHTramLine::Deinitialize()
{
	AHUD::OnHUDPostRender.Remove(HudHandle);
	Super::Deinitialize();
}

void UDHTramLine::Add(ADHTram* T)
{
	Trains.AddUnique(T);
}

void UDHTramLine::Remove(ADHTram* T)
{
	Trains.Remove(T);
	Ridden = Ridden == T ? nullptr : Ridden.Get();
}

ADHTram* UDHTramLine::GetStanding(int32 Stop) const
{
	for (ADHTram* T : Trains)
	{
		if (T && T->GetAtStop() == Stop)
		{
			return T;
		}
	}
	return nullptr;
}

ADHTram* UDHTramLine::GetNearest(const FVector& To) const
{
	ADHTram* Best = nullptr;
	double D = MAX_dbl;
	for (ADHTram* T : Trains)
	{
		const double Q = T ? FVector::DistSquared(T->Bellows->GetComponentLocation(), To) : MAX_dbl;
		if (Q < D)
		{
			D = Q;
			Best = T;
		}
	}
	return Best;
}

float UDHTramLine::GetDue(int32 Stop) const
{
	float Best = 1e9f;
	for (const ADHTram* T : Trains)
	{
		if (!T || !T->City || !T->City->Stops.IsValidIndex(Stop))
		{
			continue;
		}
		const TArray<FDHTramStop>& Stops = T->City->Stops;
		if (T->Next == Stop && T->Phase == ADHTram::EPhase::Open)
		{
			return 0.f;
		}
		const double Ring = T->City->RailLength;
		double Way = FMath::Fmod(Stops[Stop].Along - T->Along, Ring);
		Way += Way < 1. ? Ring : 0.;
		// between two stops it takes as long as the way at full speed, and what gathering way and braking cost
		int32 Between = 0;
		float Time = T->Phase == ADHTram::EPhase::Run ? 0.f : FMath::Max(T->Rest, 0.f) + 10.f;
		for (const FDHTramStop& S : Stops)
		{
			double To = FMath::Fmod(S.Along - T->Along, Ring);
			To += To < 1. ? Ring : 0.;
			Between += To < Way - 1.;
		}
		Time += float(Way / (T->Speed * .92)) + Between * (T->Wait + 19.f) + 8.f - 7.f * T->Pace / T->Speed;
		Best = FMath::Min(Best, Time);
	}
	return Best;
}

void UDHTramLine::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Ridden = nullptr;
	Platform = -1;
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* P = PC ? PC->GetPawn() : nullptr;
	if (P && P->GetSimpleCollisionRadius() < 60.f && Trains.Num())
	{
		const FVector At = P->GetActorLocation();
		for (ADHTram* T : Trains)
		{
			if (T && T->Holds(At))
			{
				Ridden = T;
			}
		}
		if (const UDHCityData* City = Trains[0] ? Trains[0]->City.Get() : nullptr; City && !Ridden)
		{
			for (int32 I = 0; I < City->Stops.Num(); ++I)
			{
				const FVector L = City->Stops[I].At.InverseTransformPosition(At);
				if (L.X > 150. && L.X < 1120. && FMath::Abs(L.Y) < 1360. && L.Z > 1000. && L.Z < 1400.)
				{
					Platform = I;
				}
			}
		}
	}
	Shown = FMath::FInterpTo(Shown, Ridden || Platform >= 0 ? 1.f : 0.f, DeltaSeconds, 7.f);
}

/** A strip like a painted board, at the top of the picture: the next stops for those who ride, the next train for those who wait. */
void UDHTramLine::OnHud(AHUD* Hud, UCanvas* Canvas)
{
	const APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	if (!Hud || !Canvas || Hud->GetWorld() != GetWorld() || Hud->GetOwningPlayerController() != PC || Trains.IsEmpty() || !Trains[0] || !Trains[0]->City || UDHTitleSubsystem::Covers(GetWorld()) || !(Ridden || Platform >= 0))
	{
		return;
	}
	const TArray<FDHTramStop>& Stops = Trains[0]->City->Stops;
	const float K = FMath::Max(Canvas->SizeY / 900.f, .5f), A = Shown;
	const TSharedRef<FSlateFontMeasure> Measure = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
	const auto Font = [K](const ANSICHAR* Face, float Size) { return DHCombatDraw::Type(Face, Size * K); };
	const auto Put = [&](const FText& T, const FSlateFontInfo& F, FVector2D At, const FLinearColor& C, float Align)
	{
		const FVector2D S(Measure->Measure(T, F));
		FCanvasTextItem Item(FVector2D(At.X - S.X * Align, At.Y - S.Y * .5f), T, F, C);
		Item.BlendMode = SE_BLEND_Translucent;
		Canvas->DrawItem(Item);
	};
	const float Mid = Canvas->SizeX * .5f, Top = (14.f - 30.f * (1.f - A)) * K;
	const FLinearColor Gold = DHCombatDraw::Hex(TEXT("D9B66E"), A);
	if (Ridden)
	{
		// the line as a row of dots, this train between two of them
		const int32 N = Stops.Num(), Next = Ridden->GetNextStop();
		const bool bStands = Ridden->Phase != ADHTram::EPhase::Run;
		const FVector2D Size(430.f * K, 62.f * K), At(Mid - Size.X * .5f, Top);
		DHCombatDraw::Box(Canvas, At, Size, DHCombatDraw::Ink(.84f * A));
		DHCombatDraw::Box(Canvas, At, FVector2D(Size.X, 3.f * K), Gold);
		Put(bStands ? NSLOCTEXT("DHTram", "HudHere", "Now at") : NSLOCTEXT("DHTram", "HudNext", "Next stop"), Font("Regular", 9), At + FVector2D(16.f * K, 21.f * K), Gold, 0.f);
		Put(FText::FromString(Stops[Next].Name), Font("Bold", 14), At + FVector2D(Size.X * .5f, 20.f * K), DHCombatDraw::Paper(A), .5f);
		if (bStands && Ridden->GetStay() > 0.f)
		{
			Put(FText::Format(NSLOCTEXT("DHTram", "HudLeaves", "leaves in {0} s"), FText::AsNumber(FMath::CeilToInt(Ridden->GetStay()))), Font("Regular", 9), At + FVector2D(Size.X - 16.f * K, 21.f * K), Gold, 1.f);
		}
		const float Y = At.Y + 45.f * K, X0 = At.X + 28.f * K, Wide = (Size.X - 56.f * K) / N;
		DHCombatDraw::Box(Canvas, FVector2D(X0, Y - 1.f * K), FVector2D(Wide * N, 2.f * K), DHCombatDraw::Paper(.45f * A));
		for (int32 I = 0; I <= N; ++I)
		{
			const bool bHere = I % N == Next;
			const float R = (bHere ? 4.5f : 3.f) * K;
			DHCombatDraw::Box(Canvas, FVector2D(X0 + Wide * I - R, Y - R), FVector2D(R * 2.f), bHere ? Gold : DHCombatDraw::Paper(.8f * A));
		}
		const int32 Last = (Next + N - 1) % N;
		const double Ring = Trains[0]->City->RailLength;
		const auto Mod = [Ring](double V) { V = FMath::Fmod(V, Ring); return V < 0 ? V + Ring : V; };
		const float Part = bStands ? 1.f : float(FMath::Clamp(Mod(Ridden->Along - Stops[Last].Along) / FMath::Max(Mod(Stops[Next].Along - Stops[Last].Along), 1.), 0., 1.));
		const float X = X0 + Wide * (Last + Part);
		DHCombatDraw::Box(Canvas, FVector2D(X - 9.f * K, Y - 5.f * K), FVector2D(18.f, 10.f) * K, DHCombatDraw::Red(A));
		DHCombatDraw::Box(Canvas, FVector2D(X - 6.f * K, Y - 3.f * K), FVector2D(12.f, 3.f) * K, DHCombatDraw::Paper(A));
	}
	else if (Stops.IsValidIndex(Platform))
	{
		const float Due = GetDue(Platform);
		const FText When = Due < 1.f ? NSLOCTEXT("DHTram", "Aboard", "The tram is here. Walk in.") : Due < 12.f ? NSLOCTEXT("DHTram", "Soon", "The tram is arriving") : FText::Format(NSLOCTEXT("DHTram", "Due", "Next tram in about {0} s"), FText::AsNumber(5 * FMath::RoundToInt(Due / 5.f)));
		const FSlateFontInfo F0 = Font("Bold", 13), F1 = Font("Regular", 10);
		const float Wide = FMath::Max(float(Measure->Measure(FText::FromString(Stops[Platform].Name), F0).X), float(Measure->Measure(When, F1).X)) + 44.f * K;
		const FVector2D Size(Wide, 50.f * K), At(Mid - Wide * .5f, Top);
		DHCombatDraw::Box(Canvas, At, Size, DHCombatDraw::Ink(.84f * A));
		DHCombatDraw::Box(Canvas, At, FVector2D(Size.X, 3.f * K), Gold);
		Put(FText::FromString(Stops[Platform].Name), F0, FVector2D(Mid, At.Y + 18.f * K), DHCombatDraw::Paper(A), .5f);
		Put(When, F1, FVector2D(Mid, At.Y + 37.f * K), Gold, .5f);
	}
}
