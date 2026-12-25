#include "DHVents.h"

#include "Components/PointLightComponent.h"
#include "DHAvocet.h"
#include "DHBlast.h"
#include "DHInteract.h"
#include "DHKeys.h"
#include "DHLock.h"
#include "DHSneakComponent.h"
#include "DHState.h"
#include "DHStory.h"
#include "DHVitalsComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"

#define LOCTEXT_NAMESPACE "DHVents"

namespace DHVentsLocal
{
	/** cm per second: crawling, backwards, on a ladder; and seconds to climb in and out. */
	constexpr float Crawls = 92.f, Backs = 52.f, Rushes = 1.72f, Climbs = 105.f, InTime = 1.9f, OutTime = 1.7f;
	/** The share of the way in after which she is through the wall. */
	constexpr float Through = 0.55f;

	static FVector World(const FVector& At, const USceneComponent* C) { return C ? C->GetComponentTransform().TransformPosition(At) : At; }
	static FVector Way(const FVector& Dir, const USceneComponent* C) { return C ? C->GetComponentTransform().TransformVectorNoScale(Dir) : Dir; }
	static FVector Local(const FVector& At, const USceneComponent* C) { return C ? C->GetComponentTransform().InverseTransformPosition(At) : At; }
	static float YawOf(const USceneComponent* C) { return C ? float(C->GetComponentRotation().Yaw) : 0.f; }
}

UDHVentSubsystem* UDHVentSubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHVentSubsystem>() : nullptr;
}

void UDHVentSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	if (UDHInteractSubsystem* Use = InWorld.GetSubsystem<UDHInteractSubsystem>())
	{
		Use->Ask(this, [this](const ADHAvocet& A, const FVector& Feet, TArray<FDHUse>& Out) { Offers(A, Feet, Out); });
	}
	if (UDHStorySubsystem* Story = InWorld.GetSubsystem<UDHStorySubsystem>())
	{
		Story->Keep<FDHVentsPage>(TEXT("Vents"), [this]
		{
			FDHVentsPage P;
			P.Loose = Loose.Array();
			if (const FDHVentNet* N = IsInside() ? Net() : nullptr)
			{
				P.Net = N->Id;
				P.Line = Line;
				P.Along = Along;
			}
			return P;
		}, [this](const FDHVentsPage& P)
		{
			Loose = TSet<FName>(P.Loose);
			const UDHStorySubsystem* S = UDHStorySubsystem::Get(this);
			Owed.Reset();
			if (!P.Net.IsNone() && S && !S->IsFallingBack())
			{
				Owed = P;		// once her feet have been put down
			}
			if (ADHAvocet* A = FDHState::OnFoot(this); A && Phase != EPhase::None)
			{
				Done(*A);
			}
		});
		Story->OnPlaced.AddWeakLambda(this, [this]
		{
			const FDHVentsPage P = Owed.Get(FDHVentsPage());
			Owed.Reset();
			const int32 I = Nets.IndexOfByPredicate([&P](const FDHVentNet& N) { return N.Id == P.Net; });
			ADHAvocet* A = FDHState::OnFoot(this);
			if (A && !P.Net.IsNone() && Nets.IsValidIndex(I) && Nets[I].Lines.IsValidIndex(P.Line) && A->Sneak->EnterShaft(true))
			{
				Now = I;
				Line = P.Line;
				Along = P.Along;
				const FIntPoint L = Nets[I].Lines[Line];
				Yaw = float((Nets[I].Points[L.Y] - Nets[I].Points[L.X]).Rotation().Yaw);
				Opening = INDEX_NONE;
				Phase = EPhase::Crawl;
				Clock = Pace = 0.f;
				Lamp(A);
				OnInside.Broadcast(true);
			}
		});
	}
}

void UDHVentSubsystem::AddNet(const FDHVentNet& N)
{
	if (N.Points.Num() < 2 || N.Lines.IsEmpty())
	{
		return;
	}
	Nets.Add(N);
}

void UDHVentSubsystem::AddLadder(const FDHLadder& L)
{
	Ladders.Add(L);
}

void UDHVentSubsystem::Clear(USceneComponent* Carrier)
{
	if ((Phase == EPhase::Climb && Ladders.IsValidIndex(Now) && Ladders[Now].Carrier.Get() == Carrier) || (IsInside() && Net() && Net()->Carrier.Get() == Carrier))
	{
		const APlayerController* PC = GetWorld()->GetFirstPlayerController();
		if (ADHAvocet* A = PC ? Cast<ADHAvocet>(PC->GetPawn()) : nullptr)
		{
			Done(*A);
		}
	}
	// what is left moves up: she keeps hold of hers
	const FName Mine = IsInside() && Net() ? Net()->Id : Phase == EPhase::Climb && Ladders.IsValidIndex(Now) ? Ladders[Now].Id : NAME_None;
	for (const FDHVentNet& N : Nets)
	{
		for (int32 I = 0; N.Carrier.Get() == Carrier && I < N.Openings.Num(); ++I)
		{
			Barred.Remove(Key(N, I));
		}
	}
	Nets.RemoveAll([Carrier](const FDHVentNet& N) { return N.Carrier.Get() == Carrier; });
	Ladders.RemoveAll([Carrier](const FDHLadder& L) { return L.Carrier.Get() == Carrier; });
	Now = Phase == EPhase::Climb ? Ladders.IndexOfByPredicate([Mine](const FDHLadder& L) { return L.Id == Mine; }) : Nets.IndexOfByPredicate([Mine](const FDHVentNet& N) { return N.Id == Mine; });
}

FName UDHVentSubsystem::Where() const
{
	return IsInside() && Net() ? Net()->Id : NAME_None;
}

FVector UDHVentSubsystem::Local() const
{
	const FDHVentNet& N = *Net();
	const FIntPoint L = N.Lines[Line];
	const FVector A = N.Points[L.X], B = N.Points[L.Y];
	return A + (B - A).GetSafeNormal() * Along;
}

int32 UDHVentSubsystem::OpeningHere() const
{
	const FDHVentNet* N = Net();
	if (!N || !N->Lines.IsValidIndex(Line))
	{
		return INDEX_NONE;
	}
	const FVector At = Local();
	return N->Openings.IndexOfByPredicate([&](const FDHVentOpening& O) { return FVector::DistSquared(N->Points[O.Point], At) < FMath::Square(75.); });
}

// ---------------------------------------------------------------------------------------------- the use key
void UDHVentSubsystem::Offers(const ADHAvocet& A, const FVector& Feet, TArray<FDHUse>& Out)
{
	using namespace DHVentsLocal;
	const auto Give = [&](const FVector& At, int32 Rank, const FText& What, const FText& About, TFunction<bool()> Do, float Reach)
	{
		FDHUse& U = Out.AddDefaulted_GetRef();
		U.At = At;
		U.Rank = Rank;
		U.Reach = Reach;
		U.What = What;
		U.About = About;
		U.Do = MoveTemp(Do);
	};
	if (Phase == EPhase::Crawl)
	{
		if (const int32 I = OpeningHere(); I != INDEX_NONE)
		{
			if (const TPair<FText, FText>* Why = Barred.Find(Key(*Net(), I)))
			{
				// the key is taken all the same, so that nothing else answers to it
				Give(Feet, 90, Why->Key, Why->Value, [this]
				{
					FDHStock::Play(this, TEXT("SW_DH_Lock"), GetWorld()->GetFirstPlayerController()->GetPawn()->GetActorLocation(), 0.3f, 0.7f, 600.f);
					return true;
				}, 500.f);
				Out.Last().bTells = true;
				return;
			}
			const bool bShut = Shut(*Net(), I);
			Give(Feet, 90, bShut ? LOCTEXT("Unbolt", "Draw the bolt and climb out") : LOCTEXT("Out", "Climb out"), FText(), [this] { return ClimbOut(); }, 500.f);
		}
		return;
	}
	if (Phase == EPhase::Climb)
	{
		const FDHLadder& On = Ladders[Now];
		if (const float* Stop = On.Stops.FindByPredicate([this](float S) { return FMath::Abs(S - Along) < 60.f; }))
		{
			Give(Feet, 90, LOCTEXT("StepOff", "Step off"), FText(), [this, At = *Stop]
			{
				ADHAvocet* H = FDHState::OnFoot(this);
				return H && GetOff(*H, At);
			}, 500.f);
			return;
		}
		Give(Feet, 90, LOCTEXT("LetGo", "Let go"), FText(), [this]
		{
			if (ADHAvocet* H = FDHState::OnFoot(this))
			{
				Done(*H);
			}
			return true;
		}, 500.f);
		return;
	}
	if (Phase != EPhase::None || A.Sneak->GetMode() != EDHSneak::None)
	{
		return;
	}
	for (int32 K = 0; K < Nets.Num(); ++K)
	{
		const FDHVentNet& N = Nets[K];
		for (int32 I = 0; I < N.Openings.Num(); ++I)
		{
			const FVector At = World(N.Openings[I].Floor, N.Carrier.Get());
			if (FVector::DistSquared(At, Feet) < FMath::Square(135.) && !Shut(N, I))
			{
				// towards the bars, not with her back to them
				const FVector To = (World(N.Openings[I].Wall, N.Carrier.Get()) - A.GetActorLocation()).GetSafeNormal2D();
				if ((To | A.GetActorForwardVector()) > 0.3f)
				{
					Give(At, 35, LOCTEXT("In", "Climb into the shaft"), FText(), [this, Id = N.Id, I] { return PutIn(Id, I); }, 135.f);
				}
			}
		}
	}
	for (int32 K = 0; K < Ladders.Num(); ++K)
	{
		const FDHLadder& L = Ladders[K];
		const float Upto = Most(L);
		TArray<float, TInlineAllocator<6>> Floors;
		Floors.Add(0.f);
		Floors.Append(L.Stops);
		Floors.Add(L.High);
		for (const float H : Floors)
		{
			const bool bTop = H >= L.High, bFoot = H <= 0.f;
			const FVector At = World(L.Foot + FVector(0, 0, H), L.Carrier.Get());
			if (Upto > 60.f && H <= Upto && FVector::DistSquared2D(At, Feet) < FMath::Square(bFoot ? 115. : 150.) && FMath::Abs(At.Z - Feet.Z) < 90.)
			{
				Give(At, 30, bTop ? LOCTEXT("Down", "Climb down") : bFoot ? LOCTEXT("Up", "Climb up") : LOCTEXT("On", "Onto the ladder"), FText(), [this, Id = L.Id, H]
				{
					return StartClimb(Ladders.IndexOfByPredicate([Id](const FDHLadder& X) { return X.Id == Id; }), H);
				}, 155.f);
			}
		}
	}
}

// ---------------------------------------------------------------------------------------------- held shut
void UDHVentSubsystem::Bar(FName Id, int32 I, const FText& What, const FText& About)
{
	Barred.Add(Key(Id, I), TPair<FText, FText>(What, About));
}

void UDHVentSubsystem::Unbar(FName Id, int32 I)
{
	Barred.Remove(Key(Id, I));
}

bool UDHVentSubsystem::Face(int32 I)
{
	const FDHVentNet* N = Net();
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (Phase != EPhase::Crawl || !PC || !N || !N->Openings.IsValidIndex(I) || !N->Lines.IsValidIndex(Line))
	{
		return false;
	}
	const FVector To = N->Points[N->Openings[I].Point] - Local();
	if (To.SizeSquared2D() < 1.)
	{
		return false;
	}
	Yaw = float(To.Rotation().Yaw);
	Peek = 0.f;
	PC->SetControlRotation(FRotator(0., Yaw + DHVentsLocal::YawOf(N->Carrier.Get()), 0.));
	return true;
}

// ---------------------------------------------------------------------------------------------- in and out
bool UDHVentSubsystem::PutIn(FName Id, int32 I, bool bNow)
{
	using namespace DHVentsLocal;
	const int32 K = Nets.IndexOfByPredicate([Id](const FDHVentNet& N) { return N.Id == Id; });
	ADHAvocet* A = FDHState::OnFoot(this);
	if (!A || Phase != EPhase::None || !Nets.IsValidIndex(K) || !Nets[K].Openings.IsValidIndex(I))
	{
		return false;
	}
	const FDHVentNet& N = Nets[K];
	const int32 P = N.Openings[I].Point;
	const int32 L = N.Lines.IndexOfByPredicate([P](const FIntPoint& X) { return X.X == P || X.Y == P; });
	if (L == INDEX_NONE || !A->Sneak->EnterShaft(bNow))
	{
		return false;
	}
	Now = K;
	Line = L;
	Along = N.Lines[L].X == P ? 0.f : float(FVector::Dist(N.Points[N.Lines[L].X], N.Points[N.Lines[L].Y]));
	Opening = I;
	Clock = Pace = Peek = 0.f;
	Yaw = float((-N.Openings[I].Out).Rotation().Yaw);
	const USceneComponent* C = N.Carrier.Get();
	From = DHVentsLocal::Local(A->GetActorLocation() - FVector(0, 0, A->GetSimpleCollisionHalfHeight()), C);
	FromYaw = A->GetActorRotation().Yaw - YawOf(C);
	Phase = bNow ? EPhase::Crawl : EPhase::In;
	if (C && C->GetOwner())
	{
		A->Sneak->AddTickPrerequisiteActor(C->GetOwner());
	}
	if (bNow)
	{
		Lamp(A);
		OnInside.Broadcast(true);
	}
	else
	{
		OnBars.Broadcast(N.Id, I, true);
		FDHStock::Play(this, TEXT("SW_DH_Breech"), World(N.Openings[I].Wall, C), 0.45f, 0.75f, 1500.f);
		FDHNoise::Make(this, World(N.Openings[I].Floor, C), 2.5f, A);
	}
	return true;
}

bool UDHVentSubsystem::ClimbOut()
{
	const int32 I = OpeningHere();
	ADHAvocet* A = FDHState::OnFoot(this);
	if (Phase != EPhase::Crawl || I == INDEX_NONE || !A || Barred.Contains(Key(*Net(), I)))
	{
		return false;
	}
	const FDHVentNet& N = *Net();
	Loose.Add(Key(N, I));
	Opening = I;
	From = Local() - FVector(0, 0, N.Low);
	FromYaw = Yaw;
	Phase = EPhase::Out;
	Clock = 0.f;
	OnBars.Broadcast(N.Id, I, true);
	FDHStock::Play(this, TEXT("SW_DH_Breech"), DHVentsLocal::World(N.Openings[I].Wall, N.Carrier.Get()), 0.45f, 0.85f, 1500.f);
	FDHNoise::Make(this, DHVentsLocal::World(N.Openings[I].Floor, N.Carrier.Get()), 2.5f, A);
	return true;
}

/** She is on her own feet again, wherever that is. */
void UDHVentSubsystem::Done(ADHAvocet& A)
{
	const bool bWas = IsInside();
	Phase = EPhase::None;
	Now = Opening = INDEX_NONE;
	Peek = 0.f;
	A.Sneak->SetPeek(FVector::ZeroVector, 0.f);
	A.Sneak->Stop();
	Lamp(nullptr);
	if (bWas)
	{
		OnInside.Broadcast(false);
	}
}

/** A little light of her own to crawl by. */
void UDHVentSubsystem::Lamp(ADHAvocet* A)
{
	if (Glow)
	{
		Glow->DestroyComponent();
		Glow = nullptr;
	}
	if (A)
	{
		Glow = NewObject<UPointLightComponent>(A);
		Glow->SetupAttachment(A->GetRootComponent());
		Glow->SetRelativeLocation(FVector(62.f, 0.f, -A->GetSimpleCollisionHalfHeight() + 46.f));
		Glow->SetIntensityUnits(ELightUnits::Candelas);
		Glow->SetIntensity(1.6f);
		Glow->SetLightColor(FLinearColor(1.f, 0.74f, 0.44f));
		Glow->SetAttenuationRadius(420.f);
		Glow->SetCastShadows(false);
		Glow->RegisterComponent();
	}
}

void UDHVentSubsystem::Put(ADHAvocet& A, const FVector& Feet, float LocalYaw) const
{
	const USceneComponent* C = Phase == EPhase::Climb ? Ladders[Now].Carrier.Get() : Net()->Carrier.Get();
	A.SetActorLocationAndRotation(DHVentsLocal::World(Feet, C) + FVector(0, 0, A.GetSimpleCollisionHalfHeight()), FRotator(0, LocalYaw + DHVentsLocal::YawOf(C), 0), false, nullptr, ETeleportType::TeleportPhysics);
}

// ---------------------------------------------------------------------------------------------- once a frame
void UDHVentSubsystem::Lead(ADHAvocet& A, float Dt)
{
	using namespace DHVentsLocal;
	if (Phase == EPhase::None)
	{
		return;
	}
	Clock += Dt;
	if (!A.Vitals->IsAlive())
	{
		Done(A);
		return;
	}
	if (Phase == EPhase::Climb)
	{
		if (Ladders.IsValidIndex(Now))
		{
			Climb(A, Dt);
		}
		else
		{
			Done(A);
		}
		return;
	}
	const FDHVentNet* N = Net();
	if (!N)
	{
		Done(A);
		return;
	}
	if (Phase == EPhase::Crawl)
	{
		Crawl(A, Dt);
		return;
	}
	const FDHVentOpening& O = N->Openings[Opening];
	const FVector Deep = N->Points[O.Point] - FVector(0, 0, N->Low);
	// on the way in she steps up to the bars first, and is through the wall by the middle of it; out is the same way back
	const float Steps = 0.3f;
	if (Phase == EPhase::In)
	{
		const float K = FMath::Clamp((Clock - Steps) / InTime, 0.f, 1.f), S = FMath::SmoothStep(0.f, 1.f, FMath::Min(Clock / Steps, 1.f));
		const FVector Sill(O.Wall.X, O.Wall.Y, Deep.Z);
		const FVector At = K <= 0.f ? FMath::Lerp(From, O.Floor, S)
			: K < Through ? FMath::Lerp(O.Floor, FMath::Lerp(O.Floor, Sill, 0.72f), FMath::SmoothStep(0.f, Through, K))
			: FMath::Lerp(FMath::Lerp(O.Floor, Sill, 0.72f), Deep, FMath::SmoothStep(Through, 1.f, K));
		Put(A, At, FromYaw + FMath::FindDeltaAngleDegrees(FromYaw, Yaw) * S);
		A.Sneak->InShaft(K, 0.f);
		if (K >= 1.f)
		{
			Phase = EPhase::Crawl;
			Clock = 0.f;
			OnBars.Broadcast(N->Id, Opening, false);
			Lamp(&A);
			OnInside.Broadcast(true);
		}
		return;
	}
	// out: round to the bars first, if she does not face them
	const float To = float(O.Out.Rotation().Yaw), Turned = FMath::Clamp(FMath::Abs(FMath::FindDeltaAngleDegrees(FromYaw, To)) / 200.f, 0.f, 1.f);
	if (Clock < Turned)
	{
		const float S = FMath::SmoothStep(0.f, 1.f, Clock / Turned);
		Yaw = FromYaw + FMath::FindDeltaAngleDegrees(FromYaw, To) * S;
		Put(A, FMath::Lerp(From, Deep, S), Yaw);
		A.Sneak->InShaft(1.f, 40.f);
		return;
	}
	Yaw = To;
	const float K = FMath::Clamp((Clock - Turned) / OutTime, 0.f, 1.f);
	const FVector Sill(O.Wall.X, O.Wall.Y, Deep.Z), Mid = FMath::Lerp(Sill, O.Floor, 0.28f);
	Put(A, K < 1.f - Through ? FMath::Lerp(Deep, Mid, FMath::SmoothStep(0.f, 1.f - Through, K)) : FMath::Lerp(Mid, O.Floor, FMath::SmoothStep(1.f - Through, 1.f, K)), Yaw);
	A.Sneak->InShaft(1.f - K, 0.f);
	Peek = FMath::FInterpConstantTo(Peek, 0.f, Dt, 5.f);
	A.Sneak->SetPeek(World(O.Wall - O.Out * 22.f, N->Carrier.Get()), Peek);
	if (K >= 1.f)
	{
		OnBars.Broadcast(N->Id, Opening, false);
		Done(A);
	}
}

bool UDHVentSubsystem::Turn(const FVector& Wish)
{
	const FDHVentNet& N = *Net();
	const FIntPoint L = N.Lines[Line];
	const float Long = float(FVector::Dist(N.Points[L.X], N.Points[L.Y]));
	const int32 P = Along <= 1.f ? L.X : Along >= Long - 1.f ? L.Y : INDEX_NONE;
	if (P == INDEX_NONE)
	{
		return false;
	}
	int32 Best = INDEX_NONE;
	double Most = 0.35;
	for (int32 I = 0; I < N.Lines.Num(); ++I)
	{
		const FIntPoint X = N.Lines[I];
		if (X.X == P || X.Y == P)
		{
			const double D = (N.Points[X.X == P ? X.Y : X.X] - N.Points[P]).GetSafeNormal() | Wish;
			if (D > Most)
			{
				Most = D;
				Best = I;
			}
		}
	}
	if (Best == INDEX_NONE || Best == Line)
	{
		return false;
	}
	Line = Best;
	Along = N.Lines[Best].X == P ? 0.f : float(FVector::Dist(N.Points[N.Lines[Best].X], N.Points[N.Lines[Best].Y]));
	return true;
}

FVector UDHVentSubsystem::Heading(const FVector& Wish, bool bForward) const
{
	const FDHVentNet& N = *Net();
	const FIntPoint L = N.Lines[Line];
	const FVector Along1 = (N.Points[L.Y] - N.Points[L.X]).GetSafeNormal();
	const float Long = float(FVector::Dist(N.Points[L.X], N.Points[L.Y]));
	// every way that leads on from here
	TArray<FVector, TInlineAllocator<6>> Ways;
	const int32 P = Along <= 1.f ? L.X : Along >= Long - 1.f ? L.Y : INDEX_NONE;
	if (P == INDEX_NONE)
	{
		Ways.Add(Along1);
		Ways.Add(-Along1);
	}
	else
	{
		for (const FIntPoint& X : N.Lines)
		{
			if (X.X == P || X.Y == P)
			{
				Ways.Add((N.Points[X.X == P ? X.Y : X.X] - N.Points[P]).GetSafeNormal());
			}
		}
	}
	const auto Nearest = [&Ways](const FVector& To, double Least)
	{
		const FVector* Best = nullptr;
		for (const FVector& W : Ways)
		{
			if ((W | To) > Least)
			{
				Least = W | To;
				Best = &W;
			}
		}
		return Best;
	};
	const FVector* Best = Nearest(Wish, 0.35);
	if (!Best && bForward)
	{
		// the view looks at a wall: then forward is the way she faces, or round the corner, but never back where she came from
		Best = Nearest(FRotator(0, Yaw, 0).Vector(), -0.5);
	}
	return Best ? *Best : FVector::ZeroVector;
}

void UDHVentSubsystem::Follow(ADHAvocet& A, float Dt)
{
	AController* C = A.GetController();
	if (!C)
	{
		return;
	}
	FRotator R = C->GetControlRotation();
	SinceMouse = FMath::Abs(FMath::FindDeltaAngleDegrees(float(R.Yaw), ViewYaw)) > 0.05f ? 0.f : SinceMouse + Dt;
	ViewYaw = R.Yaw;
	const float To = Yaw + DHVentsLocal::YawOf(Net()->Carrier.Get()), Left = FMath::FindDeltaAngleDegrees(ViewYaw, To);
	if (SinceMouse > 0.7f && FMath::Abs(Pace) > 20.f && FMath::Abs(Left) < 150.f && Peek < 0.05f)
	{
		ViewYaw = FRotator::NormalizeAxis(ViewYaw + FMath::Sign(Left) * FMath::Min(FMath::Abs(Left), FMath::Clamp(FMath::Abs(Left) * 2.6f, 4.f, 130.f) * Dt));
		R.Yaw = ViewYaw;
		R.Pitch = FMath::FInterpTo(FRotator::NormalizeAxis(float(R.Pitch)), -6.f, Dt, 1.5f);
		C->SetControlRotation(R);
	}
}

void UDHVentSubsystem::Crawl(ADHAvocet& A, float Dt)
{
	using namespace DHVentsLocal;
	const FDHVentNet& N = *Net();
	const USceneComponent* C = N.Carrier.Get();
	const APlayerController* PC = Cast<APlayerController>(A.GetController());
	const FVector2D Keys = PC && !FDHState::HasKeysElsewhere(this) ? A.Sneak->GetWish() : FVector2D::ZeroVector;
	const float View = PC ? float(PC->GetControlRotation().Yaw) - YawOf(C) : Yaw;
	// where the keys mean, seen from where the view stands; along the shaft only what lies in it counts
	const FVector Wish = FRotator(0, View, 0).RotateVector(FVector(Keys.X, Keys.Y, 0)).GetClampedToMaxSize(1.);
	float Want = 0.f;
	if (const FVector Head = Wish.SizeSquared() > 0.05 ? Heading(Wish.GetSafeNormal(), Keys.X > 0.5) : FVector::ZeroVector; !Head.IsZero())
	{
		Turn(Head);
		const FIntPoint L = N.Lines[Line];
		const FVector Dir = (N.Points[L.Y] - N.Points[L.X]).GetSafeNormal();
		const double Along1 = Dir | Head;
		if (FMath::Abs(Along1) > 0.3)
		{
			const FVector Go = Dir * FMath::Sign(Along1);
			const float To = float(Go.Rotation().Yaw), Off = FMath::Abs(FMath::FindDeltaAngleDegrees(Yaw, To));
			// back the way she came she goes feet first, unless the view has been turned that way too: then she turns round
			const bool bBack = Off > 100.f && FMath::Abs(FMath::FindDeltaAngleDegrees(View, To)) > 80.f;
			const float Face = bBack ? FRotator::NormalizeAxis(To + 180.f) : To, Left = FMath::FindDeltaAngleDegrees(Yaw, Face);
			Yaw = FRotator::NormalizeAxis(Yaw + FMath::Clamp(Left, -190.f * Dt, 190.f * Dt));
			// while she turns she hardly gets on
			Want = (bBack ? Backs : Crawls) * FMath::Sign(Along1) * FMath::Clamp(1.25f - FMath::Abs(Left) / 60.f, 0.f, 1.f) * (FDHKeys::Down(PC, EDHAct::Walk) ? 0.5f : FDHKeys::Down(PC, EDHAct::Sprint) && !bBack ? Rushes : 1.f);
		}
	}
	const FIntPoint L = N.Lines[Line];
	const float Long = float(FVector::Dist(N.Points[L.X], N.Points[L.Y])), Was = Along;
	Pace = FMath::FInterpConstantTo(Pace, Want, Dt, 420.f);
	Along = FMath::Clamp(Along + Pace * Dt, 0.f, Long);
	if (Along == Was)
	{
		Pace = 0.f;
	}
	const FVector Dir = (N.Points[L.Y] - N.Points[L.X]).GetSafeNormal();
	const float Ahead = Pace * FMath::Sign(float(Dir | FRotator(0, Yaw, 0).Vector()));
	Put(A, Local() - FVector(0, 0, N.Low), Yaw);
	A.Sneak->InShaft(1.f, Ahead);
	if ((SinceStep += FMath::Abs(Pace) * Dt) > 62.f)
	{
		SinceStep = 0.f;
		FDHStock::Play(this, TEXT("SW_DH_Step"), A.GetActorLocation(), 0.28f, FMath::FRandRange(0.6f, 0.72f), 900.f);
		// hurrying, the tin of the shaft can be heard through the bars
		FDHNoise::Make(this, A.GetActorLocation(), FMath::Abs(Pace) > 115.f ? 5.f : FMath::Abs(Pace) > 60.f ? 2.2f : 0.9f, &A);
	}
	// at an opening she can look out: turning the view to the bars brings the eye up to them
	const int32 I = OpeningHere();
	bool bLooks = false;
	FVector Eye = FVector::ZeroVector;
	if (I != INDEX_NONE)
	{
		const FDHVentOpening& O = N.Openings[I];
		bLooks = FMath::Abs(FMath::FindDeltaAngleDegrees(View, float(O.Out.Rotation().Yaw))) < 62.f && FMath::Abs(Pace) < 25.f;
		Eye = World(O.Wall - O.Out * 22.f, C);
	}
	Peek = FMath::FInterpConstantTo(Peek, bLooks ? 1.f : 0.f, Dt, 2.6f);
	A.Sneak->SetPeek(Eye, Peek);
	Follow(A, Dt);
}

// ---------------------------------------------------------------------------------------------- ladders
float UDHVentSubsystem::Most(const FDHLadder& L) const
{
	const UDHLockSubsystem* Locks = L.Lock.IsNone() ? nullptr : UDHLockSubsystem::Get(this);
	// her head stays below it
	return Locks && !Locks->IsOpen(L.Lock) ? FMath::Max(L.HatchAt - 190.f, 0.f) : L.High;
}

bool UDHVentSubsystem::GetOff(ADHAvocet& A, float At)
{
	FVector Off;
	if (!StepOff(Ladders[Now], At, Off))
	{
		return false;
	}
	Done(A);
	A.SetActorLocation(Off + FVector(0, 0, A.GetSimpleCollisionHalfHeight() + 3.f), false, nullptr, ETeleportType::TeleportPhysics);
	A.Sneak->SetLow(false);
	return true;
}

bool UDHVentSubsystem::StartClimb(int32 I, float At)
{
	ADHAvocet* A = FDHState::OnFoot(this);
	if (!A || Phase != EPhase::None || !Ladders.IsValidIndex(I) || !A->Sneak->EnterClimb())
	{
		return false;
	}
	const FDHLadder& L = Ladders[I];
	const USceneComponent* C = L.Carrier.Get();
	Now = I;
	Phase = EPhase::Climb;
	Clock = Pace = 0.f;
	Along = At >= L.High ? L.High - 100.f : FMath::Max(At, 18.f);
	From = DHVentsLocal::Local(A->GetActorLocation() - FVector(0, 0, A->GetSimpleCollisionHalfHeight()), C);
	FromYaw = A->GetActorRotation().Yaw - DHVentsLocal::YawOf(C);
	if (C && C->GetOwner())
	{
		A->Sneak->AddTickPrerequisiteActor(C->GetOwner());
	}
	return true;
}

bool UDHVentSubsystem::StepOff(const FDHLadder& L, float At, FVector& Out) const
{
	using namespace DHVentsLocal;
	const USceneComponent* C = L.Carrier.Get();
	const FCollisionObjectQueryParams Solid(ECC_WorldStatic);
	const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHLadder), false);
	// where there is a way out between the rails, through there; where they stand on every side, over them
	for (const float Up : {95.f, 150.f})
	{
		const float Wide = Up > 100.f ? 114.f : 82.f;
		const FVector Middle = World(L.Foot + FVector(0, 0, At + Up), C);
		for (const float Turn : {0.f, 180.f, 90.f, -90.f})
		{
			const FVector Way1 = Way(FRotator(0, L.Yaw + Turn, 0).Vector(), C), To = Middle + Way1 * Wide;
			FHitResult H;
			if (GetWorld()->SweepSingleByObjectType(H, Middle, To, FQuat::Identity, Solid, FCollisionShape::MakeSphere(26.f), Q))
			{
				continue;
			}
			if (GetWorld()->LineTraceSingleByObjectType(H, To, To - FVector(0, 0, Up + 55.f), Solid, Q) && FMath::Abs(H.ImpactPoint.Z - (Middle.Z - Up)) < 45.f)
			{
				Out = H.ImpactPoint;
				return true;
			}
		}
	}
	return false;
}

void UDHVentSubsystem::Climb(ADHAvocet& A, float Dt)
{
	const FDHLadder& L = Ladders[Now];
	const USceneComponent* C = L.Carrier.Get();
	const float K = FMath::SmoothStep(0.f, 1.f, FMath::Min(Clock / 0.4f, 1.f));
	const float Ahead = FDHState::HasKeysElsewhere(this) ? 0.f : float(A.Sneak->GetWish().X);
	Pace = Clock < 0.4f ? 0.f : FMath::FInterpConstantTo(Pace, FMath::Clamp(Ahead, -1.f, 1.f) * DHVentsLocal::Climbs, Dt, 500.f);
	const float Was = Along;
	Along = FMath::Clamp(Along + Pace * Dt, 0.f, FMath::Max(Most(L), Was));
	Pace = Along == Was ? 0.f : Pace;
	Put(A, FMath::Lerp(From, L.Foot + FVector(0, 0, Along), K), FromYaw + FMath::FindDeltaAngleDegrees(FromYaw, L.Yaw) * K);
	A.Sneak->Climbing(Pace);
	if ((SinceStep += FMath::Abs(Pace) * Dt) > 34.f)
	{
		SinceStep = 0.f;
		FDHStock::Play(this, TEXT("SW_DH_Step"), A.GetActorLocation(), 0.3f, FMath::FRandRange(1.25f, 1.4f), 1400.f);
		FDHNoise::Make(this, A.GetActorLocation(), 3.f, &A);
	}
	const bool bTop = Along >= L.High && Ahead > 0.1f, bFoot = Along <= 0.f && Ahead < -0.1f && Was <= 0.f;
	if (bTop)
	{
		GetOff(A, L.High);
	}
	else if (bFoot || FDHKeys::Hit(Cast<APlayerController>(A.GetController()), EDHAct::Jump))
	{
		Done(A);
		A.Sneak->SetLow(false);
	}
}

// ---------------------------------------------------------------------------------------------- for tests
void UDHVentSubsystem::TestNet(FName Id, FVector Floor, FVector Out)
{
	const FVector O = Out.GetSafeNormal2D(), Side(-O.Y, O.X, 0);
	FDHVentNet N;
	N.Id = Id;
	const FVector Start = Floor - O * 240.f + FVector(0, 0, 65.f);
	N.Points = {Start, Start + Side * 600.f, Start + Side * 600.f - O * 300.f};
	N.Lines = {{0, 1}, {1, 2}};
	N.Openings.Add({0, Floor - O * 90.f, Floor, O, false});
	N.Openings.Add({2, Start + Side * 750.f - O * 300.f - FVector(0, 0, 65.f), Start + Side * 840.f - O * 300.f - FVector(0, 0, 65.f), Side, true});
	AddNet(N);
}

void UDHVentSubsystem::TestLadder(FName Id, FVector Foot, float InYaw, float High)
{
	FDHLadder L;
	L.Id = Id;
	L.Foot = Foot;
	L.Yaw = InYaw;
	L.High = High;
	AddLadder(L);
}

FString UDHVentSubsystem::Report() const
{
	static const TCHAR* Names[] = {TEXT("not in one"), TEXT("climbing in"), TEXT("crawling"), TEXT("climbing out"), TEXT("on a ladder")};
	return FString::Printf(TEXT("%d nets, %d ladders, %s %s, line %d at %.0f, %.0f cm/s, yaw %.0f, opening %d, looks out %.2f, %.2f s"), Nets.Num(), Ladders.Num(), Names[int32(Phase)],
		*(Phase == EPhase::Climb && Ladders.IsValidIndex(Now) ? Ladders[Now].Id : Where()).ToString(), Line, Along, Pace, Yaw, OpeningHere(), Peek, Clock);
}

#undef LOCTEXT_NAMESPACE
