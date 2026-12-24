#include "DHStealth.h"

#include "Components/SkeletalMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "Engine/GameInstance.h"
#include "DHAvocet.h"
#include "DHCombatComponent.h"
#include "DHCombatDraw.h"
#include "DHFactions.h"
#include "DHFighter.h"
#include "DHGunComponent.h"
#include "DHMech.h"
#include "DHProgress.h"
#include "DHSky.h"
#include "DHSneakComponent.h"
#include "DHState.h"
#include "DHStory.h"
#include "DHTitleSubsystem.h"
#include "DHVitalsComponent.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"

namespace DHStealthLocal
{
	/** From here on he looks, from here he goes to see, and at 1 he is sure. */
	constexpr float Looks = 0.22f, Goes = 0.6f;
	/** Seconds: until one who has lost her knows it; until a cry has been understood; until one who is sure has told the zone; until the
	 *  zones beside it have heard of it; until a zone that finds nothing goes back to what it was doing; and how long an empty post is not missed. */
	constexpr float Loses = 1.1f, Speaks = 0.7f, Reports = 4.5f, Spreads = 14.f, Calms = 45.f, Misses = 22.f;
	/** After a fall: so many seconds in which nobody notices her. */
	constexpr float Spares = 8.f;
	/** How far a cry carries, and how far a body or an empty post is noticed, cm. */
	constexpr float CryFar = 1300.f, BodyFar = 1500.f, PostFar = 1700.f;

	static FBox InWorld(const FBox& B, const USceneComponent* Carrier) { return Carrier ? B.TransformBy(Carrier->GetComponentTransform()) : B; }
	static FVector Local(const FVector& World, const USceneComponent* Carrier) { return Carrier ? Carrier->GetComponentTransform().InverseTransformPosition(World) : World; }
	static FVector Out(const FVector& At, const USceneComponent* Carrier) { return Carrier ? Carrier->GetComponentTransform().TransformPosition(At) : At; }

	static bool Walls(const UWorld* W, const FVector& From, const FVector& To)
	{
		FHitResult H;
		return W->LineTraceSingleByObjectType(H, From, To, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionQueryParams(SCENE_QUERY_STAT(DHStealth), false));
	}
}

FDHSpot::FDHSpot(USceneComponent* InCarrier, const FVector& World, float WorldYaw) : Carrier(InCarrier), At(World), Yaw(WorldYaw)
{
	if (InCarrier)
	{
		At = InCarrier->GetComponentTransform().InverseTransformPosition(World);
		Yaw = FRotator::NormalizeAxis(WorldYaw - InCarrier->GetComponentRotation().Yaw);
	}
}

FVector FDHSpot::World() const
{
	return DHStealthLocal::Out(At, Carrier.Get());
}

float FDHSpot::WorldYaw() const
{
	return Yaw + (Carrier.IsValid() ? float(Carrier->GetComponentRotation().Yaw) : 0.f);
}

void FDHNoise::Make(const UObject* Context, const FVector& At, float Metres, const AActor* By)
{
	if (UDHStealthSubsystem* S = UDHStealthSubsystem::Get(Context))
	{
		S->Noise(At, Metres, By);
	}
}

// ================================================================================================ one of them
UDHSensesComponent::UDHSensesComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickInterval = 0.1f;
}

ADHFighter* UDHSensesComponent::Me() const
{
	return Cast<ADHFighter>(GetOwner());
}

void UDHSensesComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	if (const ADHFighter* F = Me(); F && F->Brain && F->Brain->Senses == this)
	{
		F->Brain->Senses = nullptr;
	}
	Super::EndPlay(Reason);
}

/** How fast he becomes sure of her, per second; 0 when he does not see her. OutShare: how much of her is in sight. */
float UDHSensesComponent::Sight(float& OutShare) const
{
	using namespace DHStealthLocal;
	OutShare = 0.f;
	const UDHStealthSubsystem* S = UDHStealthSubsystem::Get(this);
	const UDHStealthSubsystem::FFigure& Her = S->Figure();
	const ADHFighter* F = Me();
	if (Her.bGone || !Her.Pawn.IsValid() || ADHMech::TeamOf(Her.Pawn.Get()) == F->Vitals->Team)
	{
		return 0.f;
	}
	const bool bOnEdge = Mood >= EDHAlarm::Searching;
	const FVector Eye = F->GetPawnViewLocation(), To = Her.Point[0] - Eye;
	const float D = To.Size();
	// how far off she can still be made out: in the dark, low and still, not very
	const float Reach = Far * Sharp * (0.22f + 0.78f * Her.Light) * (0.45f + 0.55f * Her.Low) * (bOnEdge ? 1.25f : 1.f);
	if (D > Reach)
	{
		return 0.f;
	}
	const float Ahead = To.GetSafeNormal2D() | F->GetActorForwardVector();
	const float Angle = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Ahead, -1.f, 1.f)));
	// straight before him everything, out of the corner of the eye little, behind him nothing
	const float Before = Angle < 38.f ? 1.f : Angle < 78.f ? FMath::Lerp(1.f, 0.22f, (Angle - 38.f) / 40.f) : 0.f;
	if (Before <= 0.f)
	{
		return 0.f;
	}
	for (const FVector& P : Her.Point)
	{
		OutShare += Walls(GetWorld(), Eye, P) ? 0.f : 1.f / 3.f;
	}
	if (OutShare <= 0.f)
	{
		return 0.f;
	}
	const float Close = FMath::Square(1.f - FMath::Clamp((D - 150.f) / FMath::Max(Reach - 150.f, 1.f), 0.f, 1.f));
	return FMath::Lerp(0.16f, 3.4f, Close) * Before * (0.35f + 0.65f * OutShare) * Her.Pace * FMath::Lerp(0.5f, 1.f, Her.Light) * (1.f + 0.6f * Nerves) * (bOnEdge ? 2.6f : 1.f);
}

void UDHSensesComponent::Become(EDHAlarm To)
{
	if (To == Mood)
	{
		return;
	}
	if (To < Mood && To == EDHAlarm::Unaware)
	{
		// he goes back to work, but not quite as he was
		Nerves = FMath::Max(Nerves, Mood >= EDHAlarm::Searching ? 1.f : 0.6f);
		Meter = 0.f;
		bGraveMatter = false;
	}
	Mood = To;
	InMood = There = 0.f;
	SinceWay = 10.f;
	if (To != EDHAlarm::Alerted)
	{
		bCried = bReported = false;
	}
}

void UDHSensesComponent::Investigate(const FVector& At, bool bGrave)
{
	if (Mood >= EDHAlarm::Searching)
	{
		return;
	}
	Known = FDHSpot(Carrier.Get(), At);
	Goal = Known;
	bGraveMatter |= bGrave;
	There = 0.f;
	if (Mood == EDHAlarm::Investigating)
	{
		InMood = 0.f;
	}
	Become(EDHAlarm::Investigating);
}

void UDHSensesComponent::Search(const FVector& At, float Seconds)
{
	if (Mood == EDHAlarm::Alerted && bSees)
	{
		return;
	}
	Known = FDHSpot(Carrier.Get(), At);
	Goal = Known;
	There = 0.f;
	Turns = 0;
	Left = FMath::Max(Left, Seconds);
	Become(EDHAlarm::Searching);
}

void UDHSensesComponent::Told(AActor* Who, const FVector& LastSeen)
{
	if (Mood < EDHAlarm::Searching)
	{
		Search(LastSeen, 34.f);
	}
}

void UDHSensesComponent::Hear(const FVector& At, float Share, bool bFight)
{
	if (Mood == EDHAlarm::Alerted)
	{
		return;
	}
	Known = FDHSpot(Carrier.Get(), At);
	if (bFight)
	{
		Search(At, 30.f);
		return;
	}
	Meter = FMath::Min(Meter + 0.12f + 0.5f * Share, 0.95f);
	if (Mood == EDHAlarm::Searching)
	{
		Goal = Known;		// there!
		There = 0.f;
	}
	else if (Meter > DHStealthLocal::Goes)
	{
		Investigate(At, false);
	}
	else if (Mood == EDHAlarm::Unaware && Meter > DHStealthLocal::Looks)
	{
		Become(EDHAlarm::Suspicious);
	}
	else if (Mood == EDHAlarm::Suspicious)
	{
		InMood = 0.f;
	}
}

bool UDHSensesComponent::Knows(const APawn& Who) const
{
	if (Who.IsPlayerControlled())
	{
		return Mood == EDHAlarm::Alerted && SinceSeen < 0.6f;
	}
	// anybody else is what is before him, or right behind
	const FVector To = Who.GetActorLocation() - GetOwner()->GetActorLocation();
	return To.SizeSquared() < FMath::Square(700.f) || (To.GetSafeNormal2D() | GetOwner()->GetActorForwardVector()) > 0.15f;
}

bool UDHSensesComponent::IsOpen(const FVector& Feet) const
{
	const ADHFighter* F = Me();
	return F && F->Vitals->IsAlive() && !F->IsSubdued() && Mood != EDHAlarm::Alerted && !bSees
		&& ((Feet - F->GetActorLocation()).GetSafeNormal2D() | F->GetActorForwardVector()) < 0.1f;
}

void UDHSensesComponent::TickComponent(float Dt, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	using namespace DHStealthLocal;
	Super::TickComponent(Dt, TickType, ThisTickFunction);
	ADHFighter* F = Me();
	UDHStealthSubsystem* S = UDHStealthSubsystem::Get(this);
	if (!F || !S || !F->Vitals->IsAlive() || F->IsSubdued())
	{
		Mood = EDHAlarm::Unaware;
		Meter = 0.f;
		bSees = false;
		return;
	}
	InMood += Dt;
	SinceSeen += Dt;
	SinceWay += Dt;
	SinceBody += Dt;
	Nerves = FMath::Max(Nerves - Dt / 90.f, 0.f);
	float Share;
	const float Rate = Sight(Share);
	bSees = Rate > 0.f;
	if (bSees)
	{
		Meter = FMath::Min(Meter + Rate * Dt, 1.f);
		if (Mood != EDHAlarm::Alerted || SinceSeen > 0.f)
		{
			Known = FDHSpot(Carrier.Get(), S->Figure().Pawn->GetActorLocation());
		}
		SinceSeen = 0.f;
	}
	else if (SinceSeen > 1.5f && Mood < EDHAlarm::Searching)
	{
		Meter = FMath::Max(Meter - Dt * 0.09f, 0.f);
	}
	// struck or shot at, and still standing: from there it came, more or less
	if (F->Vitals->SinceHit() < 0.15f && Mood != EDHAlarm::Alerted && S->Figure().Pawn.IsValid())
	{
		const FVector At = S->Figure().Pawn->GetActorLocation();
		if (FVector::Dist(At, F->GetActorLocation()) < 500.f)
		{
			Known = FDHSpot(Carrier.Get(), At);
			Meter = 1.f;
			SinceSeen = 0.f;
		}
		else
		{
			Search(At + FMath::VRand() * FVector(500.f, 500.f, 0.f), 34.f);
		}
	}

	if (Meter >= 1.f && SinceSeen < 0.2f && Mood != EDHAlarm::Alerted)
	{
		Become(EDHAlarm::Alerted);
	}
	switch (Mood)
	{
	case EDHAlarm::Unaware:
	case EDHAlarm::Suspicious:
		if (bSees && Meter > Goes)
		{
			Investigate(Known.World(), false);
		}
		else if (bSees && Meter > Looks)
		{
			Become(EDHAlarm::Suspicious);
		}
		else if (Mood == EDHAlarm::Suspicious && InMood > 4.5f && Meter < Looks)
		{
			Become(EDHAlarm::Unaware);
		}
		break;
	case EDHAlarm::Investigating:
		if (bSees)
		{
			Goal = Known;
			There = 0.f;
		}
		if (There > 5.f || InMood > 40.f)
		{
			if (bGraveMatter)
			{
				// somebody ought to be standing here
				bGraveMatter = false;
				S->Raise(Zone, EDHAlarm::Searching, Known.World());
				Search(Known.World(), 30.f);
			}
			else
			{
				Become(EDHAlarm::Unaware);
			}
		}
		break;
	case EDHAlarm::Searching:
		Left -= Dt;
		if (Left <= 0.f)
		{
			Become(EDHAlarm::Unaware);
		}
		break;
	case EDHAlarm::Alerted:
		if (!bCried && InMood > Speaks)
		{
			bCried = true;
			S->Cry(*this, Known.World());
		}
		if (!bReported && InMood > Reports)
		{
			bReported = true;
			S->Raise(Zone, EDHAlarm::Alerted, Known.World());
		}
		if (SinceSeen > Loses)
		{
			const bool bDone = bReported;
			Meter = 0.5f;
			Search(Known.World(), 38.f);
			bReported = bDone;
		}
		break;
	}
	if (Mood < EDHAlarm::Alerted && SinceBody > 0.35f)
	{
		SinceBody = 0.f;
		LookAbout(Dt);
	}
}

/** Whoever lies about, and whoever is not where he ought to be. */
void UDHSensesComponent::LookAbout(float)
{
	using namespace DHStealthLocal;
	UDHStealthSubsystem* S = UDHStealthSubsystem::Get(this);
	const ADHFighter* F = Me();
	const FVector Eye = F->GetPawnViewLocation(), Ahead = F->GetActorForwardVector();
	for (UDHStealthSubsystem::FGone& G : S->Gone)
	{
		const ADHFighter* B = G.Who.Get();
		if (B && !G.bFound && !B->IsHeld())
		{
			const FVector At = B->GetMesh()->GetBoneLocation(TEXT("spine_01"));
			const FVector To = At - Eye;
			if (To.Size() < BodyFar * (0.35f + 0.65f * S->LightAt(At)) && (To.GetSafeNormal2D() | Ahead) > 0.45f && !S->IsHide(At) && !Walls(GetWorld(), Eye, At + FVector(0, 0, 25.f)))
			{
				G.bFound = G.bMissed = true;
				S->Cry(*this, At);
				Search(At, 45.f);
				S->Raise(Zone, EDHAlarm::Searching, At);
				return;
			}
		}
		if (!G.bMissed && Mood == EDHAlarm::Unaware && G.Zone == Zone && G.Since > Misses)
		{
			const FVector At = G.Post.World(), To = At - Eye;
			if (To.Size2D() < PostFar && FMath::Abs(To.Z) < 300.f && (To.GetSafeNormal2D() | Ahead) > 0.55f && !Walls(GetWorld(), Eye, At + FVector(0, 0, 60.f)))
			{
				G.bMissed = true;
				Investigate(At, true);
				return;
			}
		}
	}
}

FVector UDHSensesComponent::Way(const FVector& To)
{
	const FVector At = GetOwner()->GetActorLocation();
	if (SinceWay > 0.8f || FVector::DistSquared2D(Step.World(), At) < FMath::Square(90.f))
	{
		SinceWay = 0.f;
		Step = FDHSpot(Carrier.Get(), UDHStealthSubsystem::Get(this)->StepTo(At, To));
	}
	return Step.World();
}

/** Somewhere else to look: round about the place, a little further each time, and never where he cannot go. */
void UDHSensesComponent::NextGoal()
{
	const UDHStealthSubsystem* S = UDHStealthSubsystem::Get(this);
	const FVector Middle = Known.World(), Here = GetOwner()->GetActorLocation();
	const auto& Guide = Me()->Brain->Guide;
	FVector Next;
	++Turns;
	for (int32 I = 0; I < 8; ++I)
	{
		const FVector At = Middle + FRotator(0, FMath::FRandRange(0.f, 360.f), 0).Vector() * FMath::FRandRange(250.f, 350.f + 220.f * FMath::Min(Turns, 5));
		if (Guide ? Guide(Here, At, Next) : S->Free(Middle, At))
		{
			Goal = FDHSpot(Carrier.Get(), At);
			return;
		}
	}
	Goal = Known;
}

bool UDHSensesComponent::Errand(FDHErrand& Out)
{
	const FVector At = GetOwner()->GetActorLocation();
	const float Dt = GetWorld()->GetDeltaSeconds();
	if (Mood == EDHAlarm::Unaware)
	{
		return false;
	}
	if (Mood == EDHAlarm::Suspicious)
	{
		Out.To = At;
		Out.bFaces = true;
		Out.Yaw = (Known.World() - At).Rotation().Yaw;
		return true;
	}
	const FVector To = Goal.World();
	const bool bThere = FVector::DistSquared2D(To, At) < FMath::Square(150.f) && FMath::Abs(To.Z - At.Z) < 220.f;
	if (!bThere)
	{
		// where somebody has given the brain a guide through the rooms, it finds the way by itself
		Out.To = Me()->Brain->Guide ? To : Way(To);
		Out.Speed = Mood == EDHAlarm::Investigating ? 175.f : 340.f;
		// he cannot get there: wherever he has got to has to do
		if (GetOwner()->GetVelocity().SizeSquared2D() < 900.f && (Alone += Dt) > 3.f)
		{
			Alone = 0.f;
			There = 0.01f;
			Goal = FDHSpot(Carrier.Get(), At);
		}
		return true;
	}
	// he looks round where he stands: to one side, to the other, behind him
	Alone = 0.f;
	if (There <= 0.f)
	{
		From = FDHSpot(Carrier.Get(), At, GetOwner()->GetActorRotation().Yaw);
	}
	There += Dt;
	Out.To = At;
	Out.bFaces = true;
	static const float Turn[] = {0.f, 65.f, -65.f, 170.f};
	Out.Yaw = From.WorldYaw() + Turn[FMath::Clamp(FMath::FloorToInt(There / 1.15f), 0, 3)];
	if (Mood >= EDHAlarm::Searching && There > 2.6f)
	{
		There = 0.f;
		NextGoal();
	}
	return true;
}

FString UDHSensesComponent::Report() const
{
	const UEnum* E = StaticEnum<EDHAlarm>();
	return FString::Printf(TEXT("%s in %s: %s %.1f s, sure %.2f, %s, nerves %.2f, knows (%s), left %.0f"), *GetNameSafe(GetOwner()), *Zone.ToString(), *E->GetNameStringByValue(int64(Mood)), InMood, Meter,
		bSees ? TEXT("sees her") : TEXT("does not see her"), Nerves, *Known.World().ToCompactString(), Left);
}

// ================================================================================================ all of them
UDHStealthSubsystem* UDHStealthSubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHStealthSubsystem>() : nullptr;
}

void UDHStealthSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	HudHandle = AHUD::OnHUDPostRender.AddUObject(this, &UDHStealthSubsystem::OnHud);
	FelledHandle = FDHFeats::OnFelled().AddUObject(this, &UDHStealthSubsystem::Felled);
	if (UDHStorySubsystem* Story = UDHStorySubsystem::Get(this))
	{
		Story->Keep<FDHStealthPage>(TEXT("Senses"), [this] { return Write(); }, [this](const FDHStealthPage& P) { Read(P); });
	}
}

void UDHStealthSubsystem::Deinitialize()
{
	AHUD::OnHUDPostRender.Remove(HudHandle);
	FDHFeats::OnFelled().Remove(FelledHandle);
	Super::Deinitialize();
}

void UDHStealthSubsystem::AddZone(FName Zone, const TArray<FBox>& Boxes, USceneComponent* Carrier, const TArray<FName>& Beside)
{
	FZone& Z = Zones.FindOrAdd(Zone);
	Z.Boxes.Append(Boxes);
	Z.Carrier = Carrier;
	Z.bCarried = Carrier != nullptr;
	for (const FName B : Beside)
	{
		Z.Beside.AddUnique(B);
	}
}

void UDHStealthSubsystem::AddRoom(const FBox& Box, USceneComponent* Carrier, float Light)
{
	Rooms.Add({Box, Carrier, Carrier != nullptr, Light});
	Rooms.Sort([](const FRoom& X, const FRoom& Y) { return X.Box.GetVolume() < Y.Box.GetVolume(); });
}

void UDHStealthSubsystem::AddLamp(USceneComponent* Lamp, float Reach)
{
	Lamps.Add({Lamp, Reach});
}

void UDHStealthSubsystem::AddWays(USceneComponent* Carrier, const TArray<FVector>& Points, const TArray<FIntPoint>& Links)
{
	FWays& W = Ways.AddDefaulted_GetRef();
	W.Carrier = Carrier;
	W.bCarried = Carrier != nullptr;
	W.Points = Points;
	W.Next.SetNum(Points.Num());
	for (const FIntPoint& L : Links)
	{
		if (Points.IsValidIndex(L.X) && Points.IsValidIndex(L.Y))
		{
			W.Next[L.X].Add(L.Y);
			W.Next[L.Y].Add(L.X);
		}
	}
}

void UDHStealthSubsystem::AddHide(const FDHSpot& At, float Radius)
{
	Hides.Add({At, Radius});
}

void UDHStealthSubsystem::Clear(USceneComponent* Carrier)
{
	for (auto It = Zones.CreateIterator(); It; ++It)
	{
		if (It.Value().Carrier.Get() == Carrier)
		{
			It.RemoveCurrent();
		}
	}
	Rooms.RemoveAll([Carrier](const FRoom& R) { return R.Carrier.Get() == Carrier; });
	Ways.RemoveAll([Carrier](const FWays& W) { return W.Carrier.Get() == Carrier; });
	Hides.RemoveAll([Carrier](const FHide& H) { return H.At.Carrier.Get() == Carrier; });
	Gone.RemoveAll([Carrier](const FGone& G) { return G.Post.Carrier.Get() == Carrier; });
}

UDHSensesComponent* UDHStealthSubsystem::Give(ADHFighter* Who, FName Zone, USceneComponent* Carrier)
{
	if (!Who || !Who->Brain)
	{
		return nullptr;
	}
	UDHSensesComponent* C = Who->FindComponentByClass<UDHSensesComponent>();
	if (!C)
	{
		C = NewObject<UDHSensesComponent>(Who, TEXT("Senses"));
		C->RegisterComponent();
		// not all of them in the same frame
		C->SetComponentTickInterval(FMath::FRandRange(0.09f, 0.12f));
		Guards.Add(C);
	}
	const FVector At = Who->Brain->bPosted ? Who->Brain->Post : Who->GetActorLocation();
	C->Carrier = Carrier;
	C->Post = FDHSpot(Carrier, At, Who->GetActorRotation().Yaw);
	C->Zone = Zone.IsNone() ? ZoneAt(At) : Zone;
	Who->Brain->Senses = C;
	const int32 I = Owed.IndexOfByPredicate([C](const FDHSensesPage& P) { return FVector::DistSquared(P.Post, C->Post.At) < FMath::Square(150.f); });
	if (I != INDEX_NONE)
	{
		// one who had her in sight has to find her again: she has only just been put there
		const FDHSensesPage P = Owed[I];
		Owed.RemoveAtSwap(I);
		const FVector Known = DHStealthLocal::Out(P.Known, Carrier);
		if (P.Mood >= uint8(EDHAlarm::Searching))
		{
			C->Search(Known, FMath::Clamp(P.Left, 12.f, 40.f));
		}
		else if (P.Mood == uint8(EDHAlarm::Investigating))
		{
			C->Investigate(Known, false);
		}
	}
	return C;
}

EDHAlarm UDHStealthSubsystem::AlarmOf(FName Zone) const
{
	const FZone* Z = Zones.Find(Zone);
	return Z ? Z->Alarm : EDHAlarm::Unaware;
}

void UDHStealthSubsystem::Raise(FName Zone, EDHAlarm To, const FVector& At)
{
	FZone* Z = Zones.Find(Zone);
	for (const TWeakObjectPtr<UDHSensesComponent>& G : Guards)
	{
		if (G.IsValid() && G->Zone == Zone && G->Me() && G->Me()->Vitals->IsAlive() && !G->Me()->IsSubdued() && G->Mood < EDHAlarm::Searching)
		{
			// the nearest go there, the others look round where they are
			const FVector Mine = G->Me()->GetActorLocation();
			G->Search(FVector::Dist(Mine, At) < 2600.f ? At : Mine, 30.f);
		}
	}
	if (!Z)
	{
		return;
	}
	Z->Quiet = 0.f;
	Z->At = FDHSpot(Z->Carrier.Get(), At);
	if (To > Z->Alarm)
	{
		const EDHAlarm Old = Z->Alarm;
		Z->Alarm = To;
		if (To == EDHAlarm::Alerted)
		{
			Z->Spread = DHStealthLocal::Spreads;
		}
		OnAlarm.Broadcast(Zone, To, Old);
	}
}

void UDHStealthSubsystem::Cry(const UDHSensesComponent& By, const FVector& At)
{
	const ADHFighter* F = By.Me();
	const FVector From = F->GetActorLocation();
	for (const TWeakObjectPtr<UDHSensesComponent>& G : Guards)
	{
		const ADHFighter* O = G.IsValid() && G.Get() != &By ? G->Me() : nullptr;
		if (!O || !O->Vitals->IsAlive() || O->IsSubdued() || O->Vitals->Team != F->Vitals->Team)
		{
			continue;
		}
		const float D = FVector::Dist(O->GetActorLocation(), From);
		const bool bWall = DHStealthLocal::Walls(GetWorld(), From + FVector(0, 0, 60.f), O->GetActorLocation() + FVector(0, 0, 60.f));
		if (D < DHStealthLocal::CryFar * (bWall ? 0.5f : 1.f) && FMath::Abs(O->GetActorLocation().Z - From.Z) < 330.f)
		{
			G->Told(nullptr, At);
		}
	}
}

void UDHStealthSubsystem::Noise(const FVector& At, float Metres, const AActor* By)
{
	const uint8 Side = By ? ADHMech::TeamOf(By) : 255;
	const bool bFight = Metres >= 25.f;
	for (const TWeakObjectPtr<UDHSensesComponent>& G : Guards)
	{
		const ADHFighter* F = G.IsValid() ? G->Me() : nullptr;
		if (!F || F == By || !F->Vitals->IsAlive() || F->IsSubdued() || (F->Vitals->Team == Side && !bFight))
		{
			continue;
		}
		const FVector Ear = F->GetPawnViewLocation();
		float Reach = Metres * 100.f;
		const float D = FVector::Dist(Ear, At);
		if (D > Reach)
		{
			continue;
		}
		Reach *= FMath::Abs(Ear.Z - 150.f - At.Z) > 280.f ? 0.4f : 1.f;		// another deck
		Reach *= DHStealthLocal::Walls(GetWorld(), Ear, At + FVector(0, 0, 40.f)) ? 0.55f : 1.f;
		if (D < Reach)
		{
			G->Hear(At, 1.f - D / Reach, bFight);
		}
	}
}

bool UDHStealthSubsystem::IsWatched(const FVector& Feet) const
{
	const FVector Chest = Feet + FVector(0, 0, 110.f);
	for (const TWeakObjectPtr<UDHSensesComponent>& G : Guards)
	{
		const ADHFighter* F = G.IsValid() ? G->Me() : nullptr;
		if (!F || !F->Vitals->IsAlive() || F->IsSubdued())
		{
			continue;
		}
		const float D = FVector::Dist(F->GetActorLocation(), Chest);
		// which way he looks does not count: he goes his round, and will look here soon enough
		if ((G->GetMood() >= EDHAlarm::Investigating && D < 4000.f) || (D < 2000.f && !DHStealthLocal::Walls(GetWorld(), F->GetPawnViewLocation(), Chest)))
		{
			return true;
		}
	}
	return false;
}

FName UDHStealthSubsystem::ZoneAt(const FVector& World) const
{
	for (const TPair<FName, FZone>& Z : Zones)
	{
		if (Z.Value.bCarried && !Z.Value.Carrier.IsValid())
		{
			continue;
		}
		const FVector P = DHStealthLocal::Local(World, Z.Value.Carrier.Get());
		if (Z.Value.Boxes.ContainsByPredicate([&P](const FBox& B) { return B.IsInsideOrOn(P); }))
		{
			return Z.Key;
		}
	}
	return NAME_None;
}

float UDHStealthSubsystem::LightAt(const FVector& World) const
{
	const FRoom* R = Rooms.FindByPredicate([&World](const FRoom& X) { return (!X.bCarried || X.Carrier.IsValid()) && X.Box.IsInsideOrOn(DHStealthLocal::Local(World, X.Carrier.Get())); });
	const UDHSkySubsystem* Sky = UDHSkySubsystem::Get(this);
	float L = R ? R->Light : Sky ? 1.f - 0.78f * Sky->GetNight() - 0.4f * Sky->GetStorm() * (1.f - Sky->GetNight()) : 1.f;
	for (const FLamp& X : Lamps)
	{
		const USceneComponent* C = X.Lamp.Get();
		if (!C || !C->IsVisible())
		{
			continue;
		}
		const FVector To = World - C->GetComponentLocation();
		const float D = To.Size();
		if (D > X.Reach)
		{
			continue;
		}
		if (const USpotLightComponent* Spot = Cast<USpotLightComponent>(C); Spot && (To.GetSafeNormal() | C->GetForwardVector()) < FMath::Cos(FMath::DegreesToRadians(Spot->OuterConeAngle)))
		{
			continue;
		}
		if (!DHStealthLocal::Walls(GetWorld(), C->GetComponentLocation() + To.GetSafeNormal() * 40.f, World))
		{
			L = FMath::Max(L, 1.f - 0.6f * FMath::Square(D / X.Reach));
		}
	}
	return FMath::Clamp(L, 0.04f, 1.f);
}

bool UDHStealthSubsystem::IsHide(const FVector& World) const
{
	return Hides.ContainsByPredicate([&World](const FHide& H) { const FVector P = H.At.World(); return FVector::DistSquared2D(P, World) < FMath::Square(H.Radius) && FMath::Abs(P.Z - World.Z) < 200.; });
}

float UDHStealthSubsystem::MostSure() const
{
	float M = 0.f;
	for (const TWeakObjectPtr<UDHSensesComponent>& G : Guards)
	{
		M = G.IsValid() ? FMath::Max(M, G->Mood == EDHAlarm::Alerted ? 1.f : G->Meter) : M;
	}
	return M;
}

int32 UDHStealthSubsystem::After() const
{
	int32 N = 0;
	for (const TWeakObjectPtr<UDHSensesComponent>& G : Guards)
	{
		N += G.IsValid() && G->Mood >= EDHAlarm::Searching ? 1 : 0;
	}
	return N;
}

// ---------------------------------------------------------------------------------------------- ways
bool UDHStealthSubsystem::Free(const FVector& From, const FVector& To) const
{
	if (FMath::Abs(From.Z - To.Z) > 130.f)
	{
		return false;
	}
	FHitResult H;
	const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHStealthWay), false);
	// as wide as somebody is, at the height of the knees
	return !GetWorld()->SweepSingleByObjectType(H, From, To, FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(28.f), Q);
}

FVector UDHStealthSubsystem::StepTo(const FVector& From, const FVector& To) const
{
	if (Free(From, To))
	{
		return To;
	}
	for (const FWays& W : Ways)
	{
		if ((W.bCarried && !W.Carrier.IsValid()) || W.Points.IsEmpty())
		{
			continue;
		}
		const FVector A = DHStealthLocal::Local(From, W.Carrier.Get()), B = DHStealthLocal::Local(To, W.Carrier.Get());
		// the points nearest to both ends that can be reached from there
		const auto Near = [&](const FVector& P, const FVector& World)
		{
			TArray<TPair<double, int32>> D;
			for (int32 I = 0; I < W.Points.Num(); ++I)
			{
				const double Up = FMath::Abs(W.Points[I].Z + 90.0 - P.Z);
				if (Up < 190.0)
				{
					D.Add({FVector::DistSquared2D(W.Points[I], P) + Up * Up * 4.0, I});
				}
			}
			D.Sort([](const TPair<double, int32>& X, const TPair<double, int32>& Y) { return X.Key < Y.Key; });
			for (int32 I = 0; I < FMath::Min(D.Num(), 6); ++I)
			{
				if (Free(World, DHStealthLocal::Out(W.Points[D[I].Value] + FVector(0, 0, 90.f), W.Carrier.Get())))
				{
					return D[I].Value;
				}
			}
			return D.Num() > 0 ? D[0].Value : INDEX_NONE;
		};
		const int32 First = Near(A, From), Last = Near(B, To);
		if (First == INDEX_NONE || Last == INDEX_NONE || FVector::DistSquared(W.Points[First], A) > FMath::Square(3000.f))
		{
			continue;
		}
		// from the end to the beginning, so that the way can be read off forwards
		TArray<float> Cost;
		TArray<int32> Then;
		Cost.Init(MAX_flt, W.Points.Num());
		Then.Init(INDEX_NONE, W.Points.Num());
		TArray<TPair<float, int32>> Open;
		const auto Less = [](const TPair<float, int32>& X, const TPair<float, int32>& Y) { return X.Key < Y.Key; };
		Cost[Last] = 0.f;
		Open.HeapPush({0.f, Last}, Less);
		while (Open.Num() > 0)
		{
			TPair<float, int32> Now;
			Open.HeapPop(Now, Less);
			if (Now.Value == First)
			{
				break;
			}
			if (Now.Key > Cost[Now.Value])
			{
				continue;
			}
			for (const int32 N : W.Next[Now.Value])
			{
				const float C = Now.Key + float(FVector::Dist(W.Points[N], W.Points[Now.Value]));
				if (C < Cost[N])
				{
					Cost[N] = C;
					Then[N] = Now.Value;
					Open.HeapPush({C, N}, Less);
				}
			}
		}
		if (Cost[First] == MAX_flt)
		{
			continue;
		}
		// the furthest point of the way he can walk to straight
		int32 Best = First;
		for (int32 I = First, K = 0; I != INDEX_NONE && K < 4; I = Then[I], ++K)
		{
			if (Free(From, DHStealthLocal::Out(W.Points[I] + FVector(0, 0, 90.f), W.Carrier.Get())))
			{
				Best = I;
			}
		}
		// standing on it already: the next one, whatever the feeler says about a door frame
		if (FVector::DistSquared2D(W.Points[Best], A) < FMath::Square(80.f) && Then[Best] != INDEX_NONE)
		{
			Best = Then[Best];
		}
		return DHStealthLocal::Out(W.Points[Best] + FVector(0, 0, 90.f), W.Carrier.Get());
	}
	return To;
}

// ---------------------------------------------------------------------------------------------- once a while
void UDHStealthSubsystem::Look(float)
{
	Seen = FFigure();
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	APawn* P = PC ? PC->GetPawn() : nullptr;
	if (!P || UDHTitleSubsystem::IsUp(GetWorld()))
	{
		return;
	}
	const UDHVitalsComponent* V = UDHVitalsComponent::Of(P);
	const UDHStorySubsystem* Story = UDHStorySubsystem::Get(this);
	const bool bScene = Story && (Story->IsScene() || Story->IsRestoring());
	Seen.Pawn = P;
	const FVector At = P->GetActorLocation();
	const float Half = P->GetSimpleCollisionHalfHeight(), Pace = P->GetVelocity().Size2D();
	Seen.Point[0] = At + FVector(0, 0, Half * 0.75f);
	Seen.Point[1] = At + FVector(0, 0, Half * 0.15f);
	Seen.Point[2] = At - FVector(0, 0, Half * 0.55f);
	Seen.Light = LightAt(At);
	Seen.bGone = (V && !V->IsAlive()) || bScene || Spared > 0.f;
	if (const ADHAvocet* A = Cast<ADHAvocet>(P))
	{
		const UDHSneakComponent* Sneak = A->FindComponentByClass<UDHSneakComponent>();
		if (const USkeletalMeshComponent* M = A->GetMesh())
		{
			// where she really is: bent over a wall her head is not where her capsule has it
			Seen.Point[0] = M->GetBoneLocation(TEXT("head"));
			Seen.Point[1] = M->GetBoneLocation(TEXT("spine_02"));
			Seen.Point[2] = M->GetBoneLocation(TEXT("calf_l"));
		}
		Seen.Low = Sneak && Sneak->IsLow() ? 0.5f : 1.f;
		Seen.Pace = Pace < 20.f ? 0.7f : Pace < 220.f ? 1.f : Pace < 520.f ? 1.35f : 1.7f;
		Seen.bGone |= (Sneak && Sneak->IsAway()) || IsHide(At);
	}
	else
	{
		Seen.Low = Seen.Pace = 1.8f;		// nobody overlooks a machine
	}
}

/** What she can be heard doing. Asked of her here, so that nobody else has to think of it. */
void UDHStealthSubsystem::Steps(float Dt)
{
	const ADHAvocet* A = FDHState::OnFoot(this);
	if (!A || Guards.IsEmpty())
	{
		return;
	}
	const FVector Feet = A->GetActorLocation() - FVector(0, 0, A->GetSimpleCollisionHalfHeight());
	const UDHSneakComponent* Sneak = A->FindComponentByClass<UDHSneakComponent>();
	const bool bFalling = A->GetCharacterMovement()->IsFalling();
	if (A->Gun && A->Gun->GetSinceShot() < Dt)
	{
		Noise(Feet, 48.f, A);
	}
	if (!bFalling && WasFalling > 0.35f && Spared <= 0.f)
	{
		Noise(Feet, FMath::Min(4.f + WasFalling * 9.f, 18.f), A);
	}
	WasFalling = bFalling ? WasFalling + Dt : 0.f;
	const float Pace = A->GetVelocity().Size2D();
	if (Spared <= 0.f && (SinceStep += Dt) > 0.42f && !bFalling)
	{
		SinceStep = 0.f;
		const float Far = Pace < 30.f ? 0.f : Sneak && Sneak->IsLow() ? 1.3f : Pace < 190.f ? 3.2f : Pace < 520.f ? 9.f : 14.f;
		if (Far > 0.f)
		{
			Noise(Feet, Far, A);
		}
		if (A->Combat->GetState() == EDHCombatState::Attack)
		{
			Noise(Feet, 7.f, A);
		}
	}
}

void UDHStealthSubsystem::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Guards.RemoveAllSwap([](const TWeakObjectPtr<UDHSensesComponent>& G) { return !G.IsValid(); });
	if (Guards.IsEmpty())
	{
		return;
	}
	if (Spared > 0.f)
	{
		const UDHStorySubsystem* Story = UDHStorySubsystem::Get(this);
		const ADHAvocet* A = FDHState::OnFoot(this);
		if (!Story || !Story->IsRestoring())
		{
			Spared -= DeltaSeconds;
		}
		if (A && ((A->Gun && A->Gun->GetSinceShot() < DeltaSeconds) || A->Combat->GetState() == EDHCombatState::Attack))
		{
			Spared = 0.f;
		}
	}
	if ((SinceLook += DeltaSeconds) > 0.08f)
	{
		SinceLook = 0.f;
		Look(DeltaSeconds);
	}
	Steps(DeltaSeconds);
	for (FGone& G : Gone)
	{
		G.Since += DeltaSeconds;
	}
	TArray<TPair<FName, FVector>> Onward;
	for (TPair<FName, FZone>& Z : Zones)
	{
		if (Z.Value.Alarm == EDHAlarm::Unaware)
		{
			continue;
		}
		if (Z.Value.Spread > 0.f && (Z.Value.Spread -= DeltaSeconds) <= 0.f)
		{
			// the zones beside it look towards it. From there it goes no further unless they see something themselves
			for (const FName B : Z.Value.Beside)
			{
				Onward.Add({B, Z.Value.At.World()});
			}
		}
		const FName Id = Z.Key;
		const bool bBusy = Guards.ContainsByPredicate([Id](const TWeakObjectPtr<UDHSensesComponent>& G) { return G->Zone == Id && G->Mood >= EDHAlarm::Searching; });
		Z.Value.Quiet = bBusy ? 0.f : Z.Value.Quiet + DeltaSeconds;
		if (Z.Value.Quiet > DHStealthLocal::Calms)
		{
			const EDHAlarm Old = Z.Value.Alarm;
			Z.Value.Alarm = EDHAlarm::Unaware;
			Z.Value.Spread = -1.f;
			OnAlarm.Broadcast(Id, EDHAlarm::Unaware, Old);
			break;		// whoever hears of it may have changed the zones
		}
	}
	for (const TPair<FName, FVector>& O : Onward)
	{
		Raise(O.Key, EDHAlarm::Searching, O.Value);
	}
}

void UDHStealthSubsystem::Felled(AActor* Victim, AActor*, AController*)
{
	ADHFighter* F = Cast<ADHFighter>(Victim);
	if (const UDHSensesComponent* C = F ? F->FindComponentByClass<UDHSensesComponent>() : nullptr)
	{
		Gone.Add({F, C->Post, C->Zone});
	}
}

// ---------------------------------------------------------------------------------------------- the saved game
FDHStealthPage UDHStealthSubsystem::Write() const
{
	FDHStealthPage P;
	for (const TWeakObjectPtr<UDHSensesComponent>& G : Guards)
	{
		if (G.IsValid() && G->Mood >= EDHAlarm::Investigating)
		{
			P.Guards.Add({G->Post.At, uint8(G->Mood), G->Known.At, G->Left});
		}
	}
	for (const TPair<FName, FZone>& Z : Zones)
	{
		if (Z.Value.Alarm != EDHAlarm::Unaware)
		{
			P.Zones.Add(Z.Key, uint8(Z.Value.Alarm));
		}
	}
	return P;
}

void UDHStealthSubsystem::Read(const FDHStealthPage& Page)
{
	const UDHStorySubsystem* Story = UDHStorySubsystem::Get(this);
	const bool bFell = Story && Story->IsFallingBack();
	Gone.Reset();
	Owed.Reset();
	for (const TWeakObjectPtr<UDHSensesComponent>& G : Guards)
	{
		if (G.IsValid())
		{
			G->Become(EDHAlarm::Unaware);
			G->Nerves = G->Meter = G->Left = 0.f;
		}
	}
	for (TPair<FName, FZone>& Z : Zones)
	{
		const uint8* A = bFell ? nullptr : Page.Zones.Find(Z.Key);
		const EDHAlarm Old = Z.Value.Alarm;
		Z.Value.Alarm = A ? EDHAlarm(*A) : EDHAlarm::Unaware;
		Z.Value.Quiet = 0.f;
		Z.Value.Spread = -1.f;
		if (Old != Z.Value.Alarm)
		{
			OnAlarm.Broadcast(Z.Key, Z.Value.Alarm, Old);
		}
	}
	Spared = bFell ? DHStealthLocal::Spares : 0.f;
	if (!bFell)
	{
		// she has lost a fight and begins again: then nobody knows of her. After loading they go on looking
		Owed = Page.Guards;
	}
}

// ---------------------------------------------------------------------------------------------- on the screen
void UDHStealthSubsystem::OnHud(AHUD* Hud, UCanvas* Canvas)
{
	using namespace DHCombatDraw;
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const ADHAvocet* A = FDHState::OnFoot(this);
	if (!Hud || !Canvas || Hud->GetWorld() != GetWorld() || Guards.IsEmpty() || !A || !PC || !PC->PlayerCameraManager || UDHTitleSubsystem::Covers(GetWorld()))
	{
		return;
	}
	const UDHStorySubsystem* Story = UDHStorySubsystem::Get(this);
	if (Story && Story->IsScene())
	{
		return;
	}
	const float K = FMath::Max(Canvas->SizeY / 900.f, 0.5f), Radius = Canvas->SizeY * 0.2f;
	const FVector2D Middle(Canvas->SizeX * 0.5f, Canvas->SizeY * 0.5f);
	const float View = PC->PlayerCameraManager->GetCameraRotation().Yaw;
	for (const TWeakObjectPtr<UDHSensesComponent>& G : Guards)
	{
		const ADHFighter* F = G.IsValid() ? G->Me() : nullptr;
		if (!F || !F->Vitals->IsAlive() || F->IsSubdued() || (G->Meter < 0.06f && G->Mood == EDHAlarm::Unaware))
		{
			continue;
		}
		const FVector To = F->GetActorLocation() - A->GetActorLocation();
		const float Away = To.Size();
		if (Away > 4500.f || FMath::Abs(To.Z) > 500.f)
		{
			continue;
		}
		// a short arc on the side he is on, filling from its middle as he grows sure
		const float Yaw = FMath::DegreesToRadians(FRotator::NormalizeAxis(To.Rotation().Yaw - View));
		const float Share = G->Mood >= EDHAlarm::Alerted ? 1.f : FMath::Max(G->Meter, G->Mood >= EDHAlarm::Searching ? 0.6f : 0.f), Alpha = FMath::Clamp(1.4f - Away / 4500.f, 0.35f, 1.f);
		const FLinearColor Mark = G->Mood >= EDHAlarm::Alerted ? Hex(TEXT("C2402A"), Alpha) : G->Mood >= EDHAlarm::Investigating ? Hex(TEXT("E08A3C"), Alpha) : Paper(0.9f * Alpha);
		constexpr int32 Bits = 12;
		constexpr float Width = 0.30f;
		const auto Arc = [&](float Part, const FLinearColor& Colour, float Thick)
		{
			FVector2D Last;
			for (int32 I = 0; I <= Bits; ++I)
			{
				const float T = Yaw + (float(I) / Bits - 0.5f) * Width * 2.f * Part;
				const FVector2D P = Middle + FVector2D(FMath::Sin(T), -FMath::Cos(T)) * Radius;
				if (I)
				{
					Line(Canvas, Last, P, Colour, Thick);
				}
				Last = P;
			}
		};
		Arc(1.05f, Ink(0.6f * Alpha), 7.f * K);
		Arc(FMath::Max(Share, 0.05f), Mark, 4.f * K);
	}
}

// ---------------------------------------------------------------------------------------------- for tests
ADHFighter* UDHStealthSubsystem::TestGuard(FVector Feet, float Yaw, FName Unit)
{
	ADHFighter* F = UDHForceSubsystem::Get(this) ? UDHForceSubsystem::Get(this)->Spawn(Unit, Feet, Yaw) : nullptr;
	if (F)
	{
		F->Brain->bPosted = true;
		F->Brain->Post = F->GetActorLocation();
		F->Brain->PostYaw = Yaw;
		Give(F);
	}
	return F;
}

FString UDHStealthSubsystem::Report() const
{
	FString R = FString::Printf(TEXT("light %.2f low %.2f pace %.2f%s, %d zones, %d rooms, %d gone"), Seen.Light, Seen.Low, Seen.Pace, Seen.bGone ? TEXT(" not to be seen") : TEXT(""), Zones.Num(), Rooms.Num(), Gone.Num());
	for (const TWeakObjectPtr<UDHSensesComponent>& G : Guards)
	{
		R += G.IsValid() ? TEXT("\n  ") + G->Report() : FString();
	}
	return R;
}
