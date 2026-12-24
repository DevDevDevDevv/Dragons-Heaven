#include "DHLock.h"

#include "DHAvocet.h"
#include "DHBlast.h"
#include "DHCombatDraw.h"
#include "DHInteract.h"
#include "DHKeys.h"
#include "DHSneakComponent.h"
#include "DHState.h"
#include "DHStory.h"
#include "DHTitleSubsystem.h"
#include "Engine/World.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"

#define LOCTEXT_NAMESPACE "DHLock"

namespace DHLockLocal
{
	/** Seconds she needs to kneel down before the hands begin; how fast the pick turns, and how much slower while it lifts. */
	constexpr float Kneels = 0.55f, Turns = 0.85f, Heavy = 0.3f;
	/** How fast a pin goes up, how long it has to be held there, how long a pick that binds holds out. */
	constexpr float Lifts = 2.6f, Holds = 0.16f, Binds = 0.62f;
	/** How far a slip is heard, metres. */
	constexpr float Heard = 6.f;
}

UDHLockSubsystem* UDHLockSubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHLockSubsystem>() : nullptr;
}

void UDHLockSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	HudHandle = AHUD::OnHUDPostRender.AddUObject(this, &UDHLockSubsystem::OnHud);
	if (UDHStorySubsystem* Story = UDHStorySubsystem::Get(this))
	{
		Story->Keep<FDHLocksPage>(TEXT("Locks"), [this]
		{
			FDHLocksPage P;
			P.Open = Open.Array();
			return P;
		}, [this](const FDHLocksPage& P)
		{
			Leave();
			const TSet<FName> Was = MoveTemp(Open);
			Open = TSet<FName>(P.Open);
			for (const FName Id : Was.Difference(Open))
			{
				OnLock.Broadcast(Id, false);
			}
			for (const FName Id : Open.Difference(Was))
			{
				OnLock.Broadcast(Id, true);
				for (int32 I = 0; I < Locks.Num(); ++I)
				{
					if (Locks[I].Id == Id && Locks[I].Opened)
					{
						// it may add locks of its own
						const TFunction<void()> Call = Locks[I].Opened;
						Call();
					}
				}
			}
		});
	}
	if (UDHInteractSubsystem* Use = UDHInteractSubsystem::Get(this))
	{
		Use->Ask(this, [this](const ADHAvocet& A, const FVector& Feet, TArray<FDHUse>& Out)
		{
			if (IsBusy())
			{
				FDHUse& U = Out.AddDefaulted_GetRef();
				U.At = Feet;
				U.Rank = 95;
				U.What = LOCTEXT("Leave", "Leave the lock");
				U.Do = [this] { Leave(); return true; };
				return;
			}
			if (A.Sneak->GetMode() != EDHSneak::None)
			{
				return;
			}
			for (int32 I = 0; I < Locks.Num(); ++I)
			{
				const FLock& L = Locks[I];
				if (IsOpen(L.Id) || (L.bCarried && !L.At.Carrier.IsValid()) || FVector::DistSquared(L.At.World(), Feet) > FMath::Square(260.))
				{
					continue;
				}
				FDHUse& U = Out.AddDefaulted_GetRef();
				U.At = L.At.World();
				U.Reach = 160.f;
				U.Rank = 40;
				if (L.Def.HasKey && L.Def.HasKey())
				{
					U.What = LOCTEXT("Unlock", "Unlock");
					U.About = L.Def.Key;
					U.Do = [this, Id = L.Id, At = L.At]
					{
						FDHStock::Play(this, TEXT("SW_DH_Breech"), At.World() + FVector(0, 0, 100.f), 0.5f, 1.2f, 1500.f);
						SetOpen(Id, true);
						return true;
					};
					continue;
				}
				U.What = LOCTEXT("Pick", "Pick the lock");
				U.About = L.Def.Name.IsEmpty() ? FText::Format(LOCTEXT("Pins", "{0} pins"), FText::AsNumber(L.Def.Pins)) : L.Def.Name;
				U.Do = [this, Id = L.Id, At = L.At.At]
				{
					return Begin(Locks.IndexOfByPredicate([&](const FLock& X) { return X.Id == Id && X.At.At.Equals(At, 1.); }));
				};
			}
		});
	}
}

void UDHLockSubsystem::Deinitialize()
{
	AHUD::OnHUDPostRender.Remove(HudHandle);
	Super::Deinitialize();
}

ADHAvocet* UDHLockSubsystem::Her() const
{
	return FDHState::OnFoot(this);
}

void UDHLockSubsystem::Add(FName Id, const FDHSpot& At, const FDHLockDef& Def, TFunction<void()> Opened)
{
	FLock& L = Locks.AddDefaulted_GetRef();
	L.Id = Id;
	L.At = At;
	L.bCarried = At.Carrier.IsValid();
	L.Def = Def;
	L.Def.Pins = FMath::Clamp(Def.Pins, 1, 8);
	L.Opened = MoveTemp(Opened);
	L.Pins.SetNum(L.Def.Pins);
	// the same lock is the same every time: what she has learned of it is worth something
	FRandomStream Dice(GetTypeHash(Id.ToString()));
	float Last = 0.f;
	for (FPin& P : L.Pins)
	{
		do
		{
			P.Side = Dice.FRandRange(-0.92f, 0.92f);
		}
		while (FMath::Abs(P.Side - Last) < 0.3f);
		Last = P.Side;
	}
	if (IsOpen(Id) && L.Opened)
	{
		const TFunction<void()> Call = L.Opened;
		Call();
	}
}

void UDHLockSubsystem::Clear(USceneComponent* Carrier)
{
	Leave();
	Locks.RemoveAll([Carrier](const FLock& L) { return L.At.Carrier.Get() == Carrier; });
}

void UDHLockSubsystem::SetOpen(FName Id, bool bOpen)
{
	if (IsOpen(Id) == bOpen)
	{
		return;
	}
	if (!bOpen)
	{
		Open.Remove(Id);
		for (FLock& L : Locks)
		{
			for (FPin& P : L.Pins)
			{
				P.bUp &= L.Id != Id;
			}
		}
		OnLock.Broadcast(Id, false);
		return;
	}
	Open.Add(Id);
	FName Fact;
	TArray<TFunction<void()>> Calls;
	for (const FLock& L : Locks)
	{
		if (L.Id == Id)
		{
			Fact = L.Def.Fact.IsNone() ? Fact : L.Def.Fact;
			if (L.Opened)
			{
				Calls.Add(L.Opened);
			}
		}
	}
	// whoever is called may add locks or take them away
	for (const TFunction<void()>& C : Calls)
	{
		C();
	}
	OnLock.Broadcast(Id, true);
	if (UDHStorySubsystem* Story = UDHStorySubsystem::Get(this); Story && !Fact.IsNone())
	{
		Story->Say(Fact);
	}
}

bool UDHLockSubsystem::Begin(int32 I)
{
	ADHAvocet* A = Her();
	if (!A || !Locks.IsValidIndex(I) || Now != INDEX_NONE || !A->Sneak->Kneel(Locks[I].At))
	{
		return false;
	}
	Now = I;
	Pin = Locks[I].Pins.IndexOfByPredicate([](const FPin& P) { return !P.bUp; });
	Pin = FMath::Max(Pin, 0);
	Pick = Lift = Strain = Clock = Held = 0.f;
	SinceUp = SinceSlip = 10.f;
	bNear = false;
	return true;
}

void UDHLockSubsystem::Leave()
{
	if (Now == INDEX_NONE)
	{
		return;
	}
	if (Locks.IsValidIndex(Now))
	{
		Locks[Now].Left = 0.f;
	}
	Now = INDEX_NONE;
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (ADHAvocet* A = PC ? Cast<ADHAvocet>(PC->GetPawn()) : nullptr; A && A->Sneak->GetMode() == EDHSneak::Lock)
	{
		A->Sneak->Stop();
	}
}

void UDHLockSubsystem::Sound(const TCHAR* Name, float Volume, float Pitch) const
{
	if (Locks.IsValidIndex(Now))
	{
		FDHStock::Play(this, Name, Locks[Now].At.World() + FVector(0, 0, 95), Volume, Pitch, 1400.f);
	}
}

void UDHLockSubsystem::Slip(FLock& L)
{
	Sound(TEXT("SW_DH_Clash"), 0.35f, 1.7f);
	FDHNoise::Make(this, L.At.World(), DHLockLocal::Heard, Her());
	Lift = Strain = Held = 0.f;
	SinceSlip = 0.f;
	Pick = FMath::Clamp(Pick + (FMath::RandBool() ? 0.3f : -0.3f), -1.f, 1.f);
	if (Pin > 0 && L.Def.Pins > 3)
	{
		L.Pins[--Pin].bUp = false;
	}
}

void UDHLockSubsystem::Work(FLock& L, float Turn, bool bLift, float Dt)
{
	using namespace DHLockLocal;
	// a pick that carries a pin turns heavily
	Pick = FMath::Clamp(Pick + Turn * Dt * Turns * (bLift ? Heavy : 1.f), -1.f, 1.f);
	FPin& P = L.Pins[Pin];
	const float Off = FMath::Abs(Pick - P.Side), Past = FMath::Max(Off - L.Def.Room, 0.f);
	// how far it can be lifted from there: at the right place all the way, beside it a little, elsewhere hardly
	const float May = Past <= 0.f ? 1.f : FMath::Clamp(0.86f - Past / 0.62f, 0.08f, 0.86f);
	const bool bIn = Off < L.Def.Room * 1.7f;
	if (bIn && !bNear && !bLift)
	{
		// something gives a little: here it hangs
		Sound(TEXT("SW_DH_PenTick"), 0.35f, 1.35f);
	}
	bNear = bIn;
	if (!bLift || SinceSlip < 0.35f)
	{
		Lift = FMath::FInterpConstantTo(Lift, 0.f, Dt, 5.f);
		Strain = FMath::Max(Strain - Dt * 1.8f, 0.f);
		Held = 0.f;
		return;
	}
	Lift = FMath::FInterpConstantTo(Lift, May, Dt, Lifts);
	if (May >= 1.f)
	{
		Strain = FMath::Max(Strain - Dt, 0.f);
		if (Lift > 0.99f && (Held += Dt) > Holds)
		{
			P.bUp = true;
			SinceUp = Lift = Strain = Held = 0.f;
			++Pin;
			Sound(TEXT("SW_DH_Lock"), 0.55f, 0.8f + 0.06f * Pin);
			if (Pin >= L.Pins.Num())
			{
				const FName Id = L.Id;
				Sound(TEXT("SW_DH_Breech"), 0.7f, 1.2f);
				FDHNoise::Make(this, L.At.World(), 2.f, Her());
				Leave();
				SetOpen(Id, true);
			}
		}
	}
	else if (Lift >= May - 0.01f)
	{
		Held = 0.f;
		Strain += Dt / Binds;
		if (Strain >= 1.f)
		{
			Slip(L);
		}
	}
}

void UDHLockSubsystem::Tick(float Dt)
{
	Super::Tick(Dt);
	for (int32 I = 0; I < Locks.Num(); ++I)
	{
		FLock& L = Locks[I];
		if (I != Now && L.Pins.Num() && L.Pins[0].bUp && !IsOpen(L.Id) && (L.Left += Dt) > L.Def.Falls)
		{
			for (FPin& P : L.Pins)
			{
				P.bUp = false;
			}
		}
	}
	if (Now == INDEX_NONE)
	{
		return;
	}
	ADHAvocet* A = Her();
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	// she has been hit, has let go, or the lock is gone
	if (!A || !PC || !Locks.IsValidIndex(Now) || A->Sneak->GetMode() != EDHSneak::Lock || IsOpen(Locks[Now].Id))
	{
		Leave();
		return;
	}
	Clock += Dt;
	SinceUp += Dt;
	SinceSlip += Dt;
	if (Clock < DHLockLocal::Kneels || FDHState::HasKeysElsewhere(this))
	{
		return;
	}
	if (FDHKeys::Hit(PC, EDHAct::Dodge) || FDHKeys::Hit(PC, EDHAct::Sprint) || FDHKeys::Hit(PC, EDHAct::Sneak))
	{
		Leave();
		return;
	}
	float Turn = FMath::Clamp(float(A->Sneak->GetWish().Y), -1.f, 1.f);
	bool bLift = FDHKeys::Down(PC, EDHAct::Forward) || FDHKeys::Down(PC, EDHAct::Jump) || FDHKeys::Down(PC, EDHAct::Strike) || A->Sneak->GetWish().X > 0.5;
	if (Robot >= 0.f)
	{
		// a hand for tests: it turns towards where it thinks the pin is and lifts when it believes to be there
		const float Aim = Locks[Now].Pins[Pin].Side + (1.f - Robot) * 0.4f * FMath::Sin(GetWorld()->GetTimeSeconds() * 1.3f);
		Turn = FMath::Clamp((Aim - Pick) * 9.f, -1.f, 1.f);
		RobotAt = FMath::Abs(Aim - Pick) < 0.04f ? RobotAt + Dt : 0.f;
		bLift = RobotAt > 0.1f || (Lift > 0.05f && Strain < 0.7f);
	}
	Work(Locks[Now], Turn, bLift, Dt);
}

void UDHLockSubsystem::OnHud(AHUD* Hud, UCanvas* Canvas)
{
	using namespace DHCombatDraw;
	if (!Hud || !Canvas || Hud->GetWorld() != GetWorld() || !Locks.IsValidIndex(Now) || UDHTitleSubsystem::Covers(GetWorld()))
	{
		return;
	}
	const FLock& L = Locks[Now];
	const float K = FMath::Max(Canvas->SizeY / 900.f, 0.5f), In = FMath::SmoothStep(0.25f, 0.65f, Clock);
	if (In <= 0.f)
	{
		return;
	}
	const int32 N = L.Pins.Num();
	const float Wide = (46.f * N + 60.f) * K, Tall = 176.f * K;
	const FVector2D At(Canvas->SizeX * 0.5 + 170. * K + (1.f - In) * 24.f * K, Canvas->SizeY * 0.5 - Tall * 0.62);
	Box(Canvas, At - FVector2D(3.f * K), FVector2D(Wide + 6.f * K, Tall + 6.f * K), Paper(0.85f * In));
	Box(Canvas, At, FVector2D(Wide, Tall), Ink(0.94f * In));
	// the line the pins have to come up to
	const float Shear = At.Y + 74.f * K, Step = 46.f * K, Left = At.X + 30.f * K, PinWide = 22.f * K, Rest = 30.f * K;
	Box(Canvas, FVector2D(At.X + 10.f * K, Shear - K), FVector2D(Wide - 20.f * K, 2.f * K), Paper(0.45f * In));
	const float Shake = Strain * Strain * 3.2f * K, Time = GetWorld()->GetTimeSeconds();
	const auto Wobble = [&](float Speed) { return FMath::Sin(Time * Speed) * Shake; };
	for (int32 I = 0; I < N; ++I)
	{
		const bool bMine = I == Pin, bUp = L.Pins[I].bUp;
		const float Up = bUp ? 1.f : bMine ? Lift : 0.f, X = Left + Step * I + (Step - PinWide) * 0.5f + (bMine ? Wobble(71.f) : 0.f);
		const float Foot = Shear + Rest * (1.f - Up) + 26.f * K, Head = Foot - 26.f * K;
		// the spring above it, closer the higher it is
		FVector2D Last(X + PinWide * 0.5f, At.Y + 12.f * K);
		const float Coil = (Head - 4.f * K - Last.Y) / 8.f;
		for (int32 J = 1; J <= 8; ++J)
		{
			const FVector2D P(X + PinWide * (J == 8 ? 0.5f : J & 1 ? 0.9f : 0.1f), At.Y + 12.f * K + Coil * J);
			Line(Canvas, Last, P, Paper((bMine ? 0.75f : 0.35f) * In), 1.6f * K);
			Last = P;
		}
		const FLinearColor Body = bUp ? Paper(0.95f * In) : bMine ? FMath::Lerp(Hex(TEXT("E08A3C"), In), Hex(TEXT("C2402A"), In), Strain) : Paper(0.4f * In);
		Box(Canvas, FVector2D(X, Head), FVector2D(PinWide, Foot - Head), Body);
		if (bUp)
		{
			Box(Canvas, FVector2D(X, Head), FVector2D(PinWide, 3.f * K), Red(In));
		}
		if (I == Pin - 1 && SinceUp < 0.4f)
		{
			const float G = 1.f - SinceUp / 0.4f, More = 10.f * K * (1.f - G);
			Box(Canvas, FVector2D(X - More, Head - More), FVector2D(PinWide + More * 2.f, Foot - Head + More * 2.f), Paper(0.4f * G * In));
		}
	}
	// the pick: in from the left, its tip under the pin she is at
	const float TipX = Left + Step * (Pin + 0.5f) + Wobble(71.f), TipY = Shear + Rest * (1.f - Lift) + 30.f * K + Wobble(53.f) + (SinceSlip < 0.3f ? 8.f * K * FMath::Sin(SinceSlip * 34.f) : 0.f);
	const FVector2D Tip(TipX, TipY), Bend(TipX - 12.f * K, Shear + Rest + 42.f * K), Grip(At.X - 26.f * K, Shear + Rest + 48.f * K);
	Line(Canvas, Grip, Bend, Paper(In), 4.f * K);
	Line(Canvas, Bend, Tip, Paper(In), 4.f * K);
	// which way it is turned: a scale with a needle. Nothing says where the place is; that is felt by how far the pin comes up
	const float ScaleY = At.Y + Tall - 20.f * K, ScaleL = At.X + 16.f * K, ScaleW = Wide - 32.f * K;
	Box(Canvas, FVector2D(ScaleL, ScaleY), FVector2D(ScaleW, 2.f * K), Paper(0.4f * In));
	for (int32 I = 0; I <= 10; ++I)
	{
		const float H = I % 5 ? 4.f * K : 8.f * K;
		Box(Canvas, FVector2D(ScaleL + ScaleW * I / 10.f - 0.5f * K, ScaleY - H), FVector2D(K, H), Paper(0.4f * In));
	}
	const float NeedleX = ScaleL + ScaleW * (Pick * 0.5f + 0.5f) + Wobble(83.f);
	Box(Canvas, FVector2D(NeedleX - 2.f * K, ScaleY - 13.f * K), FVector2D(4.f * K, 18.f * K), FMath::Lerp(Paper(In), Hex(TEXT("C2402A"), In), Strain));
	const FText Hint = FText::Format(LOCTEXT("Hint", "{0} {1} turn    {2} lift, held"), FDHKeys::Label(EDHAct::Left), FDHKeys::Label(EDHAct::Right), FDHKeys::Label(EDHAct::Forward));
	Write(Canvas, FVector2D(At.X, At.Y + Tall + 10.f * K), Hint, Type("Regular", 11.f * K), Paper(0.9f * In), 0.f, 1.f);
}

bool UDHLockSubsystem::TestLock(FName Id, FVector Feet, float Yaw, int32 Pins)
{
	FDHLockDef D;
	D.Pins = Pins;
	Add(Id, FDHSpot(nullptr, Feet, Yaw), D);
	return Begin(Locks.Num() - 1);
}

FString UDHLockSubsystem::Report() const
{
	FString R = FString::Printf(TEXT("%d locks, %d open"), Locks.Num(), Open.Num());
	if (Locks.IsValidIndex(Now))
	{
		R += FString::Printf(TEXT("; at %s, pin %d of %d hangs at %.2f, pick %.2f, lift %.2f, strain %.2f, %.1f s"), *Locks[Now].Id.ToString(), Pin + 1, Locks[Now].Pins.Num(),
			Locks[Now].Pins.IsValidIndex(Pin) ? Locks[Now].Pins[Pin].Side : 0.f, Pick, Lift, Strain, Clock);
	}
	return R;
}

#undef LOCTEXT_NAMESPACE
