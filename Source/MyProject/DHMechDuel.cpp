#include "DHMechDuel.h"

#include "Camera/CameraTypes.h"
#include "CanvasItem.h"
#include "DHBlast.h"
#include "DHCombatDraw.h"
#include "DHHealthComponent.h"
#include "DHKeys.h"
#include "DHCombatTypes.h"
#include "DHMech.h"
#include "DHMechBrain.h"
#include "DHMechClash.h"
#include "DHMechExecution.h"
#include "DHMechFists.h"
#include "DHMechWeapon.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"

static TAutoConsoleVariable<float> CVarClash(TEXT("dh.DuelClash"), -1.f, TEXT("Chance that two blows that meet lock both machines: 0 never, 1 always and without a pause between; below zero as in mechduel.json"));

UDHMechDuel::UDHMechDuel()
{
	PrimaryComponentTick.bCanEverTick = false;
}

void UDHMechDuel::BeginPlay()
{
	Super::BeginPlay();
	Mech = Cast<ADHMech>(GetOwner());
	Round = FMath::RandBool() ? 1.f : -1.f;
	// the weapon that also knows how to stand, catch and stagger
	TArray<UDHMechMelee*> All;
	GetOwner()->GetComponents(All);
	for (UDHMechMelee* W : All)
	{
		if (!Hands && W->HasStances())
		{
			Hands = W;
		}
	}
}

void UDHMechDuel::EndPlay(const EEndPlayReason::Type Reason)
{
	if (const TSharedPtr<FDHClash> Held = Lock)
	{
		Held->Break();
	}
	if (const TSharedPtr<FDHExecution> Last = Ending)
	{
		Last->Break();
	}
	Super::EndPlay(Reason);
}

const FDHDuelRules& UDHMechDuel::Rules()
{
	return FDHDuelData::Get().Rules;
}

const FDHDuelKind& UDHMechDuel::Kind() const
{
	const FDHDuelData& D = FDHDuelData::Get();
	if (KindSerial != FDHDuelData::Serial)
	{
		KindSerial = FDHDuelData::Serial;
		const FDHDuelKind* K = nullptr;
		for (const UClass* C = GetOwner()->GetClass(); C && !K; C = C->GetSuperClass())
		{
			FString N = C->GetName();
			N.RemoveFromStart(TEXT("DH"));
			K = D.Kinds.Find(*N);
		}
		Mine = K ? *K : FDHDuelKind();
	}
	return Mine;
}

float UDHMechDuel::GetBalance() const
{
	return Lock ? Lock->For(this) : 0.f;
}

FString UDHMechDuel::Say() const
{
	static const TCHAR* Names[] = {TEXT("free"), TEXT("guard"), TEXT("parry"), TEXT("missed"), TEXT("deflected"), TEXT("flinch"), TEXT("broken"), TEXT("clash"), TEXT("won"), TEXT("lost"), TEXT("parted"), TEXT("kill"), TEXT("doomed")};
	const UDHMechFists* F = Cast<UDHMechFists>(Hands);
	FString Out = FString::Printf(TEXT("%s %.2f of %.2f, guard %.2f, gap %.0f, move %s %.2f"), Names[static_cast<int32>(State)], T, Length, Store, Foe.IsValid() ? Gap() : -1.f, F ? *F->Doing().ToString() : TEXT("-"), F ? F->DoingAt() : 0.f);
	Out += FString::Printf(TEXT(", past by %.0f"), Past);
	for (const TPair<FName, int32>& P : Tally)
	{
		Out += FString::Printf(TEXT(" %s %d"), *P.Key.ToString(), P.Value);
	}
	return Out;
}

void UDHMechDuel::Bid(FName What, float Seconds)
{
	Bidden = Seconds > 0.f ? What : NAME_None;
	BidLeft = Seconds;
	if (What == TEXT("strike"))
	{
		Wish = {1, false, 0.6f};
	}
	else if (What == TEXT("lock"))
	{
		// straight into a clash, for looking at it
		FDHBlow B;
		if (Foe.IsValid() && !Lock)
		{
			if (Seconds > 100.f)
			{
				// coming in at this speed
				Mech->GetCharacterMovement()->Velocity = (Foe->GetActorLocation() - Mech->GetActorLocation()).GetSafeNormal2D() * Seconds;
			}
			LocksWith(Foe->Duel, B, nullptr, 1.f);
		}
		Bidden = NAME_None;
		BidLeft = 0.f;
	}
	else if (What == TEXT("execute"))
	{
		// the last blow at once, for looking at it
		if (Foe.IsValid())
		{
			Foe->Health->Health = FMath::Min(Foe->Health->Health, Foe->Health->MaxHealth * 0.2f);
			if (!Foe->Duel->IsOpen())
			{
				Foe->Duel->Enter(EDHDuel::Broken, Rules().BreakTime);
			}
			Execute(-1.f);
		}
		Bidden = NAME_None;
		BidLeft = 0.f;
	}
	else if (What == TEXT("heavy"))
	{
		Wish = {0, true, FMath::Max(Seconds - 0.1f, 0.3f)};
	}
	else
	{
		Wish = FWish();
	}
}

float UDHMechDuel::Gap() const
{
	const ADHMech* E = Foe.Get();
	return E && Mech ? FVector::Dist2D(E->GetActorLocation(), Mech->GetActorLocation()) - E->GetSimpleCollisionRadius() - Mech->GetSimpleCollisionRadius() : 99999.f;
}

float UDHMechDuel::Stride(float Speed, float Seconds) const
{
	if (!Foe.IsValid() || Seconds <= 0.f || Speed <= 0.f || !Faces(Foe->GetActorLocation() - Mech->GetActorLocation()))
	{
		return Speed;
	}
	// a quarter of a lunge is lost in getting under way and in stopping
	const float Way = Gap() - Kind().Room, Most = Speed * 1.35f, Goes = Seconds * 0.75f;
	return Way > Most * Goes + 500.f ? Speed : FMath::Clamp(Way / Goes, 0.f, Most);
}

bool UDHMechDuel::Faces(const FVector& Way) const
{
	const FVector Look = (Mech->AimPoint - Mech->GetActorLocation()).GetSafeNormal2D(UE_SMALL_NUMBER, Mech->GetActorForwardVector());
	return (Look | Way.GetSafeNormal2D()) > FMath::Cos(FMath::DegreesToRadians(Rules().GuardArc));
}

float UDHMechDuel::Cancel(bool bGo)
{
	float Price = 0.f;
	for (UDHMechWeapon* W : Mech->Weapons)
	{
		UDHMechMelee* X = Cast<UDHMechMelee>(W);
		const int32 K = X ? X->Bound() : 0;
		if (K >= 2)
		{
			return K == 2 ? -1.f : -2.f;		// whoever throws a great blow stands by it; a light one has to come home first
		}
		if (K == 1)
		{
			Price = Rules().CancelCost;
			if (bGo)
			{
				X->Loose();
				Note(TEXT("cancel"));
			}
		}
	}
	if (Hands && !Mech->Weapons.Contains(Hands))
	{
		const int32 K = Hands->Bound();
		if (K >= 2)
		{
			return K == 2 ? -1.f : -2.f;
		}
		if (K == 1)
		{
			Price = Rules().CancelCost;
			if (bGo)
			{
				Hands->Loose();
				Note(TEXT("cancel"));
			}
		}
	}
	return Price;
}

bool UDHMechDuel::IsHelpless() const
{
	switch (State)
	{
	case EDHDuel::Won: return T < Rules().WonHeld;
	case EDHDuel::Kill: return Ending && !Ending->IsFree();
	case EDHDuel::Clash:
	case EDHDuel::Doomed:
	case EDHDuel::Lost:
	case EDHDuel::Flinch: return true;
	case EDHDuel::Deflected: return T < Length * 0.7f;
	case EDHDuel::Broken: return T < Rules().BreakHelpless;
	case EDHDuel::Parted: return T < Length * 0.6f;
	default: return false;
	}
}

bool UDHMechDuel::IsOpen() const
{
	return State == EDHDuel::Missed || State == EDHDuel::Deflected || State == EDHDuel::Broken || State == EDHDuel::Lost || State == EDHDuel::Flinch || State == EDHDuel::Doomed;
}

float UDHMechDuel::Pace() const
{
	switch (State)
	{
	case EDHDuel::Guard: return Hands && Hands->Covers() ? Rules().GuardPace : 1.f;
	case EDHDuel::Broken: return Rules().BreakPace;
	case EDHDuel::Missed:
	case EDHDuel::Deflected:
	case EDHDuel::Parted: return 0.6f;
	default: return Hands && Hands->IsCharging() ? Rules().ChargePace : 1.f;
	}
}

float UDHMechDuel::TurnShare() const
{
	return State == EDHDuel::Guard || State == EDHDuel::Broken ? Rules().GuardTurn : 1.f;
}

float UDHMechDuel::Shelter(const FVector& Way) const
{
	if (State == EDHDuel::Clash || Ending)
	{
		return Rules().ClashShelter;
	}
	// arms before the body keep some of a shot out too; a shield has its own numbers
	return State == EDHDuel::Guard && !bJudged && Hands && Hands->IsA<UDHMechFists>() && Hands->Covers() && Faces(-Way) ? 0.7f : 1.f;
}

FVector UDHMechDuel::Front() const
{
	const FVector Aimed = (Mech->AimPoint - Mech->GetActorLocation()).GetSafeNormal2D(UE_SMALL_NUMBER, Mech->GetActorForwardVector());
	if (const ADHMech* E = Foe.Get())
	{
		const FVector To = (E->GetActorLocation() - Mech->GetActorLocation()).GetSafeNormal2D();
		return (To | Aimed) > 0.55f ? To : Aimed;
	}
	return Aimed;
}

bool UDHMechDuel::Drives(FVector& V) const
{
	if (State == EDHDuel::Clash && Lock)
	{
		// to where both can brace themselves, and on over the ground with whatever they brought
		const FVector To = Lock->StandOf(this) - Mech->GetActorLocation();
		V = Lock->Going + (FVector(To.X, To.Y, 0.) * 9.).GetClampedToMaxSize(1500.);
		return true;
	}
	if (State == EDHDuel::Kill && Ending)
	{
		V = Ending->Drive();
		return !Ending->IsFree();
	}
	if (State == EDHDuel::Doomed)
	{
		const float K = FMath::Clamp(1.f - T / 0.75f, 0.f, 1.f);
		V = Shove * K * K;
		return true;
	}
	if (State == EDHDuel::Lost || State == EDHDuel::Parted || State == EDHDuel::Deflected || State == EDHDuel::Won || (State == EDHDuel::Broken && T < Rules().BreakHelpless))
	{
		// thrown, and digging its feet in: fast at first, then ground to a halt
		const float K = FMath::Clamp(1.f - T / FMath::Max(Length * 0.55f, 0.1f), 0.f, 1.f);
		V = Shove * K * K;
		return !Shove.IsNearlyZero() && K > 0.f;
	}
	return false;
}

void UDHMechDuel::Carry(FVector& Offset, FRotator& Turn) const
{
	if (State == EDHDuel::Doomed)
	{
		// off its balance: thrown back on its heels and over to the side away from the hand
		const float On = FMath::SmoothStep(0.f, 0.16f, T);
		Offset.X -= 46.f * On;
		Offset.Z -= 34.f * On;
		Turn.Pitch += 8.f * On;
		Turn.Roll += 9.f * On * Tilt;
		return;
	}
	if (State != EDHDuel::Clash || !Lock)
	{
		return;
	}
	// both lean into it; whoever is losing is bent back, and the strain runs through the whole frame
	const float On = Lock->Bound, B = Lock->For(this), Now = Clock * 31.f + (Lock->IsFirst(this) ? 0.f : 40.f);
	const float Shiver = On * (0.5f + 0.5f * Lock->Pulse);
	Offset.X += On * (26.f + 46.f * B) + 3.5f * Shiver * FMath::PerlinNoise1D(Now * 0.4f);
	Offset.Z -= On * (34.f + 26.f * FMath::Max(-B, 0.f)) - 3.f * Shiver * FMath::PerlinNoise1D(Now * 0.5f + 9.f);
	Turn.Pitch -= On * (7.f + 9.f * B) + 1.1f * Shiver * FMath::PerlinNoise1D(Now * 0.45f + 5.f);
	Turn.Roll += On * 1.6f * Shiver * FMath::PerlinNoise1D(Now * 0.3f + 21.f);
}

void UDHMechDuel::Sound(const TCHAR* Name, const TCHAR* Else, const FVector& At, float Volume, float Pitch) const
{
	FDHStock::Play(this, FDHStock::Sound(Name) ? Name : Else, At, Volume, Pitch, 22000.f);
}

void UDHMechDuel::Sparks(const FVector& At, const FVector& Way, float Size) const
{
	Effect(TEXT("NS_DH_Clash"), At, Way, Size);
}

void UDHMechDuel::Effect(const TCHAR* Name, const FVector& At, const FVector& Way, float Size) const
{
	if (UNiagaraSystem* N = FDHStock::Fx(Name))
	{
		UNiagaraFunctionLibrary::SpawnSystemAtLocation(GetWorld(), N, At, Way.Rotation(), FVector(Size), true, true, ENCPoolMethod::AutoRelease);
	}
}

bool UDHMechDuel::MayExecute(float Charge) const
{
	return Foe.IsValid() && FDHExecution::May(this, Foe->Duel, Charge);
}

bool UDHMechDuel::Execute(float Charge)
{
	return Foe.IsValid() && FDHExecution::Begin(this, Foe->Duel, Charge);
}

bool UDHMechDuel::IsRushing() const
{
	return State == EDHDuel::Kill && Ending && Ending->IsRushing();
}

void UDHMechDuel::Behold(float Far)
{
	if (Mech && Mech->IsPlayerControlled() && Foe.IsValid())
	{
		HoldRound = Far;
		HoldLeft = Rules().HoldFor;
		HoldOn = Foe;
	}
}

void UDHMechDuel::Enter(EDHDuel New, float Seconds)
{
	State = New;
	T = 0.f;
	Length = Seconds;
	if (New != EDHDuel::Guard)
	{
		WindowLeft = 0.f;
	}
	if (New != EDHDuel::Free && New != EDHDuel::Guard && New != EDHDuel::Parry)
	{
		Wish = FWish();
		HoldGuard = 0.f;
	}
	if (Hands)
	{
		Hands->Stance(New, Seconds);
	}
}

void UDHMechDuel::Seek()
{
	SinceSeek = 0.f;
	ADHMech* Best = nullptr;
	float Least = Rules().Near;
	for (AActor* A : Mech->Foes(Rules().Near + 900.f))
	{
		ADHMech* M = Cast<ADHMech>(A);
		if (!M || M->IsWrecked() || !ADHMech::IsStanding(M))
		{
			continue;
		}
		const float D = (FVector::Dist2D(M->GetActorLocation(), Mech->GetActorLocation()) - M->GetSimpleCollisionRadius() - Mech->GetSimpleCollisionRadius()) * (M == Foe.Get() ? 0.8f : 1.f)
			+ FMath::Max(FMath::Abs(M->GetActorLocation().Z - Mech->GetActorLocation().Z) - 400.f, 0.f);
		if (D < Least)
		{
			Least = D;
			Best = M;
		}
	}
	Foe = Best;
}

bool UDHMechDuel::NowOf(FDHBlow& Out, UDHMechMelee** By) const
{
	if (!Mech || !MayStrike())
	{
		return false;
	}
	for (UDHMechWeapon* W : Mech->Weapons)
	{
		UDHMechMelee* X = Cast<UDHMechMelee>(W);
		if (X && X->Now(Out))
		{
			if (By)
			{
				*By = X;
			}
			return true;
		}
	}
	if (Mech->Close && Mech->Close->Now(Out))
	{
		if (By)
		{
			*By = Mech->Close;
		}
		return true;
	}
	return false;
}

void UDHMechDuel::Guarding(float DeltaTime, bool bKey)
{
	const FDHDuelRules& R = Rules();
	const bool bPress = bKey && !bKeyWas;
	bKeyWas = bKey;
	SincePress += DeltaTime;
	SinceHeld += DeltaTime;
	WindowLeft = FMath::Max(WindowLeft - DeltaTime, 0.f);
	if (State == EDHDuel::Guard)
	{
		SinceHeld = 0.f;
		Store -= R.GuardDrain / FMath::Max(Kind().GuardStore, 0.1f) * DeltaTime;
		if (Store <= 0.f)
		{
			// nothing left to hold it up with
			Store = 0.f;
			NoGuardLeft = 1.6f;
			Note(TEXT("tired"));
			Enter(EDHDuel::Free, 0.f);
		}
		else if (!bKey)
		{
			const bool bTried = T < R.TapTime && IsNear() && Gap() < 1100.f;
			if (bTried)
			{
				Note(TEXT("missed"));
				FDHStock::Play(this, TEXT("SW_DH_Swing"), Mech->GetActorLocation(), 0.6f, 1.3f, 9000.f);
			}
			Enter(bTried ? EDHDuel::Missed : EDHDuel::Free, bTried ? R.MissedTime / FMath::Max(Kind().Recovery, 0.2f) : 0.f);
		}
		return;
	}
	if (SinceHeld > R.GuardWait)
	{
		Store = FMath::Min(Store + R.GuardBack * DeltaTime, 1.f);
	}
	if (!bKey || State != EDHDuel::Free || NoGuardLeft > 0.f || !Hands || Store < 0.08f || !Mech->IsAble())
	{
		return;
	}
	FDHBlow B;
	if (NowOf(B) && B.Due < 0.12f && B.Left > -0.05f)
	{
		return;		// the blow is already on its way
	}
	Enter(EDHDuel::Guard, 0.f);
	if (bPress && SincePress > R.ParryAgain && (bReads || Mech->IsPlayerControlled() || Bidden != NAME_None))
	{
		WindowLeft = R.ParryWindow * Kind().Parry;
	}
	SincePress = 0.f;
}

void UDHMechDuel::Step(float DeltaTime)
{
	if (!Mech || DeltaTime <= 0.f)
	{
		return;
	}
	Clock += DeltaTime;
	T += DeltaTime;
	SinceFlinch += DeltaTime;
	SinceClash += DeltaTime;
	SinceSeek += DeltaTime;
	AnswerLeft = FMath::Max(AnswerLeft - DeltaTime, 0.f);
	NoGuardLeft = FMath::Max(NoGuardLeft - DeltaTime, 0.f);
	if (Mech->IsWrecked() && Mech->IsFelled())
	{
		// it is run through and sags: the stagger it is in goes on to the end
		return;
	}
	if (Mech->IsWrecked() || Mech->Rest > 0.6f)
	{
		if (const TSharedPtr<FDHClash> Held = Lock)
		{
			Held->Break();
		}
		if (const TSharedPtr<FDHExecution> Last = Ending)
		{
			Last->Break();
		}
		State = EDHDuel::Free;
		Foe = nullptr;
		return;
	}
	if (SinceSeek > 0.12f && !Lock && !Ending)
	{
		Seek();
	}
	FDHMechOrder& O = Mech->Order;
	if (BidLeft > 0.f)
	{
		BidLeft -= DeltaTime;
		const bool bHis = Mech->IsPlayerControlled();
		O.bMelee |= Bidden == TEXT("heavy") ? bHis || Wish.bHeavy : Bidden == TEXT("strike") && (bHis ? BidLeft > 0.f : Wish.Blows > 0);
		O.bGuard |= Bidden == TEXT("guard");
		if (Bidden == TEXT("strike") && !bHis && Wish.Blows <= 0 && Hands && !Hands->Busy())
		{
			Wish.Blows = 1;		// and again
		}
		FDHBlow B;
		if (Bidden == TEXT("parry") && Foe.IsValid() && Foe->Duel->NowOf(B) && B.Due < 0.09f && B.Left > 0.f)
		{
			O.bGuard = true;
			BidLeft = FMath::Min(BidLeft, 0.35f);
		}
		if (BidLeft <= 0.f)
		{
			Bidden = NAME_None;
		}
	}
	if (const TSharedPtr<FDHClash> Held = Lock)
	{
		if (Held->IsFirst(this))
		{
			Held->Step(DeltaTime);
		}
		if (State == EDHDuel::Clash)
		{
			if (const APlayerController* P = Cast<APlayerController>(Mech->GetController()); P && FDHKeys::Hit(P, EDHAct::MechClash))
			{
				Pressed += 1.f;
				Note(TEXT("press"));
			}
			// it is held; but the pilot's hand on the stick is remembered, and a quick boost tears it loose
			Steer = O.Move;
			const bool bOut = O.bDodge && Held->MayQuit(this) && Mech->GetEnergy() * Mech->MaxEnergy > Rules().CancelCost + Mech->DodgeCost;
			const FDHMechOrder Asked = O;
			O = FDHMechOrder();
			if (const UDHMechDuel* You = Held->Other(this))
			{
				Mech->AimPoint = You->GetOwner()->GetActorLocation();
			}
			if (bOut)
			{
				Mech->Drain(Rules().CancelCost);
				Held->Quit(this);
				O.Move = Asked.Move;
				O.bBoost = Asked.bBoost;
				O.bDodge = true;
			}
			return;
		}
	}
	if (const TSharedPtr<FDHExecution> Last = Ending; Last && Last->IsBy(this))
	{
		Last->Step(DeltaTime);
		if (State == EDHDuel::Kill)
		{
			if (const UDHMechDuel* You = Last->Victim(); You && !Last->HasStruck())
			{
				Mech->AimPoint = You->GetOwner()->GetActorLocation();
			}
			if (Last->IsFree() && (O.bDodge || O.bBoost || O.bJump || O.bGuard || O.bMelee))
			{
				// it is done: whoever wants to go on may
				Last->Break();
			}
		}
	}
	if (State != EDHDuel::Free && State != EDHDuel::Guard && !Ending && T >= Length)
	{
		if (State == EDHDuel::Broken)
		{
			NoGuardLeft = Rules().NoGuard;
			Store = FMath::Max(Store, 0.45f);
		}
		Enter(EDHDuel::Free, 0.f);
	}
	Guarding(DeltaTime, O.bGuard);
	if (!MayStrike())
	{
		O.bMain = O.bSecond = O.bMissiles = O.bMelee = O.bDragon = false;
		O.bBoost &= State == EDHDuel::Won;
		if (IsHelpless())
		{
			O.Move = FVector::ZeroVector;
			O.bDodge = O.bJump = O.bHover = false;
		}
	}
	else
	{
		TryClash(DeltaTime);
	}
}

void UDHMechDuel::TryClash(float DeltaTime)
{
	FDHBlow M, Y;
	UDHMechDuel* You = Foe.IsValid() ? Foe->Duel.Get() : nullptr;
	if (!You || !NowOf(M) || M.Serial == Tried || M.Due > 0.04f || M.Left <= 0.f)
	{
		return;
	}
	const FDHDuelRules& R = Rules();
	if (!You->NowOf(Y) || FMath::Abs(Y.Due - M.Due) > R.ClashWindow || Y.Left <= 0.f)
	{
		return;
	}
	if (Gap() > R.ClashGap)
	{
		return;			// they are still running at each other: asked again as long as both blows are on their way
	}
	Tried = M.Serial;
	You->Tried = Y.Serial;
	Note(TEXT("met"));
	// which way they come: two from the right meet in the middle, one from the right and one from the left run beside each other
	float Chance = R.ClashChance * (M.bBlade == Y.bBlade ? 1.f : R.ClashMixed) * (M.bHeavy && Y.bHeavy ? R.ClashHeavy : M.bHeavy || Y.bHeavy ? (1.f + R.ClashHeavy) * 0.5f : 1.f);
	Chance *= M.Way == EDHBlowWay::Thrust || Y.Way == EDHBlowWay::Thrust ? R.ClashThrust : M.Way == Y.Way || (M.Way == EDHBlowWay::Over && Y.Way == EDHBlowWay::Up) || (M.Way == EDHBlowWay::Up && Y.Way == EDHBlowWay::Over) ? R.ClashMeeting : 0.8f;
	LocksWith(You, M, &Y, Chance);
}

bool UDHMechDuel::LocksWith(UDHMechDuel* You, const FDHBlow& M, const FDHBlow* Y, float Chance)
{
	const FDHDuelRules& R = Rules();
	ADHMech* E = You->Mech;
	const FVector To = (E->GetActorLocation() - Mech->GetActorLocation()).GetSafeNormal2D();
	if (Lock || You->Lock || Gap() > R.ClashGap || !Faces(To) || !You->Faces(-To) || !Mech->GetCharacterMovement()->IsMovingOnGround() || !E->GetCharacterMovement()->IsMovingOnGround()
		|| FMath::Abs(E->GetActorLocation().Z - Mech->GetActorLocation().Z) > 420.f)
	{
		return false;
	}
	const float Forced = CVarClash.GetValueOnGameThread();
	const float Uneven = FMath::Max(Kind().Mass, You->Kind().Mass) / FMath::Max(FMath::Min(Kind().Mass, You->Kind().Mass), 0.1f);
	Chance *= FMath::Lerp(1.f, R.ClashUneven, FMath::Clamp((Uneven - 1.15f) / 1.2f, 0.f, 1.f));
	if (Forced < 0.f && FMath::Min(SinceClash, You->SinceClash) < R.ClashRest)
	{
		return false;
	}
	if (FMath::FRand() >= (Forced >= 0.f ? Forced : Chance))
	{
		return false;
	}
	FVector H, P, H2, P2;
	const FVector Halfway = (Mech->GetActorLocation() + E->GetActorLocation()) * 0.5;
	const FVector One = Hands && Hands->Steel(H, P) ? FMath::Lerp(H, P, 0.6) : Halfway, Two = You->Hands && You->Hands->Steel(H2, P2) ? FMath::Lerp(H2, P2, 0.6) : Halfway;
	const float Power = 1.f + (M.bHeavy ? 0.5f + 0.5f * M.Charge : 0.f) + (Y && Y->bHeavy ? 0.5f + 0.5f * Y->Charge : 0.f);
	const float Head = 0.16f * ((M.bHeavy ? 0.5f + M.Charge : 0.f) - (Y && Y->bHeavy ? 0.5f + Y->Charge : 0.f));
	return FDHClash::Begin(this, You, (One + Two) * 0.5, Power, Head);
}

EDHMeet UDHMechDuel::Land(UDHMechMelee* With, const FDHBlow& B, ADHMech* On, const FVector& At)
{
	const FDHDuelRules& R = Rules();
	UDHMechDuel* You = On->Duel;
	const FDHDuelKind &I = Kind(), &U = You->Kind();
	const FVector Way = (On->GetActorLocation() - Mech->GetActorLocation()).GetSafeNormal2D(UE_SMALL_NUMBER, Mech->GetActorForwardVector());
	const bool bAwake = !On->IsWrecked() && (On->GetController() || On->bAIEnabled);
	const float Strong = I.Power * (B.bHeavy ? 1.f + 0.6f * B.Charge : 0.6f), Weight = FMath::Pow(I.Mass / FMath::Max(U.Mass, 0.1f), 0.7f);
	EDHMeet Out = EDHMeet::Hit;
	float Harm = B.Damage, Push = B.Push * (B.bHeavy ? R.HeavyPush : R.HitPush);
	FDHBlow Theirs;
	if (bAwake && You->State == EDHDuel::Guard && You->Hands && You->Hands->Covers() && You->Faces(-Way))
	{
		if (You->WindowLeft > 0.f)
		{
			Out = EDHMeet::Parried;
		}
		else
		{
			const float Had = You->Store;
			You->Store = FMath::Max(Had - R.GuardCost * (B.Damage / 560.f) * I.Power / FMath::Max(U.GuardStore, 0.1f), 0.f);
			Out = (B.bHeavy && Strong >= U.BreakResist * (0.55f + 0.35f * Had)) || You->Store <= 0.f ? EDHMeet::Broken : EDHMeet::Blocked;
			if (Out == EDHMeet::Blocked && You->T < 0.6f && LocksWith(You, B, nullptr, R.CaughtChance))
			{
				return EDHMeet::Clash;
			}
		}
	}
	const float Vol = FMath::Clamp(0.65f + B.Damage / 2200.f, 0.6f, 1.f);
	switch (Out)
	{
	case EDHMeet::Parried:
	{
		Harm = 0.f;
		Push = 0.f;
		Note(TEXT("wasparried"));
		You->Note(TEXT("parried"));
		You->AnswerLeft = R.AnswerTime;
		You->Store = FMath::Min(You->Store + 0.25f, 1.f);
		You->Enter(EDHDuel::Parry, R.ParryTime);
		Shove = -Way * 620.f;
		Enter(EDHDuel::Deflected, (B.bHeavy ? R.DeflectHeavyTime : R.DeflectTime) / FMath::Max(I.Recovery, 0.2f));
		Mech->Back.V -= 420.f;
		Mech->Nod.V += 46.f;
		Sound(TEXT("SW_DH_MechParry"), TEXT("SW_DH_Clash"), At, 1.f, 1.45f);
		Sparks(At, -Way, 1.7f);
		Sparks(At, FVector::UpVector, 1.2f);
		FDHStock::Shake(this, At, 0.8f, 6000.f);
		break;
	}
	case EDHMeet::Broken:
	{
		Harm *= 1.f - U.Block * 0.55f;
		Push *= 1.25f;
		Note(TEXT("broke"));
		You->Note(TEXT("wasbroken"));
		AnswerLeft = R.AnswerTime + 0.8f;
		Behold(0.3f);
		You->Store = 0.f;
		You->Shove = Way * FMath::Min(1050.f * Weight, 1900.f);
		You->Enter(EDHDuel::Broken, R.BreakTime / FMath::Max(U.Recovery, 0.2f));
		On->Back.V -= 520.f;
		On->Knees.V -= 380.f;
		Sound(TEXT("SW_DH_GuardBreak"), TEXT("SW_DH_Stagger"), At, 1.f, 0.85f);
		Sound(TEXT("SW_DH_ClashHit"), TEXT("SW_DH_Clash"), At, 1.f, 0.7f);
		Sparks(At, -Way, 2.1f);
		FDHStock::Shake(this, At, 1.2f, 8000.f);
		if (UDHBlastSubsystem* S = UDHBlastSubsystem::Get(this))
		{
			S->Wave(On->GetActorLocation() - FVector(0, 0, On->GetSimpleCollisionHalfHeight()), 1300.f, 150.f, 1.f);
		}
		break;
	}
	case EDHMeet::Blocked:
	{
		// caught early, while the arms are still coming up to meet it, it costs least
		Harm *= (1.f - U.Block) * (You->T < 0.45f ? 0.6f : 1.f);
		Push *= 0.35f;
		Note(TEXT("wasblocked"));
		You->Note(TEXT("blocked"));
		On->Back.V -= 190.f * Weight * (B.bHeavy ? 1.6f : 1.f);
		On->Knees.V -= 120.f * Weight;
		Mech->Back.V -= 90.f;
		Sound(TEXT("SW_DH_MechBlock"), TEXT("SW_DH_Clash"), At, Vol, 0.92f + 0.12f * FMath::FRand());
		Sparks(At, -Way, B.bHeavy ? 1.4f : 1.f);
		FDHStock::Shake(this, At, B.bHeavy ? 0.8f : 0.5f, 6000.f);
		break;
	}
	default:
	{
		Harm *= (You->IsOpen() ? R.OpenTimes : 1.f) * (AnswerLeft > 0.f ? R.AnswerTimes : 1.f);
		Note(B.bHeavy ? TEXT("hitheavy") : TEXT("hit"));
		You->Note(TEXT("washit"));
		if (bAwake && You->State != EDHDuel::Broken && You->State != EDHDuel::Clash)
		{
			// a plain blow throws a machine off its own only while it still draws back, and not one after the other
			const bool bCaught = You->NowOf(Theirs) && Theirs.Due > 0.06f && Strong * Weight > (Theirs.bHeavy ? 0.75f : 0.45f);
			if (B.bHeavy || (bCaught && You->SinceFlinch > R.FlinchAgain))
			{
				You->SinceFlinch = 0.f;
				You->Shove = FVector::ZeroVector;
				You->Enter(EDHDuel::Flinch, R.FlinchTime * (B.bHeavy ? 1.f + 0.4f * B.Charge : 0.55f) / FMath::Max(U.Recovery, 0.2f));
				You->Note(TEXT("flinched"));
			}
		}
		Sound(B.bBlade ? TEXT("SW_DH_Clash") : TEXT("SW_DH_FistHit"), TEXT("SW_DH_Clash"), At, Vol, B.bHeavy ? 0.78f : B.bBlade ? 1.f : 0.85f);
		Sparks(At, -Way, B.bHeavy ? 1.6f : 1.f);
		FDHStock::Shake(this, At, B.bHeavy ? 1.3f : 0.8f, 7000.f);
		Mech->Recoil(Way, 40.f, B.bHeavy ? 0.7f : 0.45f);
		if (B.bHeavy)
		{
			if (UDHBlastSubsystem* S = UDHBlastSubsystem::Get(this))
			{
				S->Wave(On->GetActorLocation() - FVector(0, 0, On->GetSimpleCollisionHalfHeight()), 900.f + 700.f * B.Charge, 140.f, 0.9f);
			}
		}
		break;
	}
	}
	if (Harm > 0.f)
	{
		FHitResult H;
		H.ImpactPoint = H.Location = At;
		H.ImpactNormal = H.Normal = -Way;
		H.Component = On->GetMesh();
		H.HitObjectHandle = FActorInstanceHandle(On);
		You->bJudged = true;
		UGameplayStatics::ApplyPointDamage(On, Harm, Way, H, Mech->GetController(), Mech, UDHDamageHeavy::StaticClass());
		You->bJudged = false;
	}
	if (Push > 0.f && IsValid(On) && You->State != EDHDuel::Clash && You->State != EDHDuel::Broken)
	{
		On->GetCharacterMovement()->AddImpulse((Way + FVector(0, 0, B.bHeavy ? 0.12f : 0.05f)) * Push * Weight / FMath::Max(On->Footing, 0.3f), true);
	}
	return Out;
}

// ---------------------------------------------------------------------------------------------- the mind
bool UDHMechDuel::Think(AActor* Enemy, float DeltaTime, FDHMechOrder& O)
{
	ADHMech* E = Cast<ADHMech>(Enemy);
	if (!E || !Mech || !Hands || E->IsWrecked())
	{
		bGoing = false;
		return false;
	}
	const FDHDuelKind& K = Kind();
	const FDHDuelRules& R = Rules();
	Away = FMath::Max(Away - DeltaTime, 0.f);
	const FVector Off = E->GetActorLocation() - Mech->GetActorLocation(), Dir = Off.GetSafeNormal2D(UE_SMALL_NUMBER, Mech->GetActorForwardVector()), Aside(-Dir.Y * Round, Dir.X * Round, 0.f);
	const float G = Off.Size2D() - E->GetSimpleCollisionRadius() - Mech->GetSimpleCollisionRadius();
	if (bPuppet)
	{
		return true;
	}
	if (Away > 0.f || G > FMath::Min(K.Seeks, R.Near) * (bGoing ? 1.2f : 1.f) || FMath::Abs(Off.Z) > 900.f)
	{
		bGoing = false;
		Wish = FWish();
		return false;
	}
	if (!bGoing)
	{
		bGoing = true;
		Bouts = 0;
		MindRest = FMath::FRandRange(0.1f, 0.6f);
	}
	UDHMechDuel* You = E->Duel;
	FDHBlow Own, B;
	const bool bStriking = NowOf(Own), bComes = You->NowOf(B) && B.Left > 0.f && G < You->Kind().Reach + 420.f && You->Faces(-Dir);

	// ---- what comes at it: noticed after a moment, answered once
	if (bComes && B.Serial != ReplyTo)
	{
		ReplyTo = B.Serial;
		SameWay = B.Way == LastWay ? SameWay + 1 : 0;
		LastWay = B.Way;
		ReplyIn = K.React * FMath::FRandRange(0.7f, 1.35f);
		// what it has seen before, and what is drawn back for a long time, it reads better
		const float Parry = K.Skill * (1.f + 0.35f * FMath::Min(SameWay, 3)) * (B.bHeavy ? 1.5f : 1.f), Cover = K.Caution * (B.bHeavy ? 0.4f : 1.f) * (0.35f + 0.65f * Store), Slip = K.Evade * (B.bHeavy ? 1.8f : 1.f), Roll = FMath::FRand();
		Reply = Roll < Parry ? EReply::Parry : Roll < Parry + Cover ? EReply::Guard : Roll < Parry + Cover + Slip ? EReply::Dodge : EReply::Take;
	}
	ReplyIn -= DeltaTime;
	HoldGuard = FMath::Max(HoldGuard - DeltaTime, 0.f);
	if (!bComes)
	{
		Reply = EReply::None;
	}
	else if (ReplyIn <= 0.f && MayStrike() && !(bStriking && Own.Due < 0.2f))
	{
		if (Reply == EReply::Parry && B.Due < R.ParryWindow * K.Parry * 0.6f)
		{
			HoldGuard = 0.32f;
			bReads = true;
			Reply = EReply::None;
		}
		else if (Reply == EReply::Guard)
		{
			HoldGuard = FMath::Max(HoldGuard, 0.3f);
			bReads = false;
		}
		else if (Reply == EReply::Dodge && B.Due < 0.32f)
		{
			O.bDodge = true;
			O.Move = (Aside - Dir * 0.7f).GetSafeNormal();
			Reply = EReply::None;
			return true;
		}
	}
	O.bGuard = HoldGuard > 0.f && NoGuardLeft <= 0.f;

	// ---- whom it does not trust itself to strike, it goes round
	MindRest -= bStriking ? 0.f : DeltaTime;
	RoundLeft -= DeltaTime;
	if (RoundLeft <= 0.f)
	{
		RoundLeft = FMath::FRandRange(1.4f, 3.4f);
		Round = FMath::RandBool() ? Round : -Round;
	}
	const bool bOpen = You->IsOpen() || (You->State == EDHDuel::Clash);
	if (IsOpen() || State == EDHDuel::Parted)
	{
		// it has just been beaten: first find its feet
		MindRest = FMath::Max(MindRest, K.RestLeast * 0.7f);
	}
	else if (AnswerLeft > 0.f && bOpen && MindRest > 0.12f)
	{
		MindRest = 0.12f;
	}
	const bool bWants = Wish.Blows > 0 || Wish.bHeavy;
	if (!bWants && !bStriking && MindRest <= 0.f && HoldGuard <= 0.f && MayStrike() && Mech->IsAble())
	{
		const float Great = You->IsGuarding() ? K.Heavy * 2.f + 0.1f : bOpen ? K.Heavy * 1.6f : K.Heavy * 0.7f;
		Wish.bHeavy = FMath::FRand() < Great;
		Wish.Hold = FMath::FRandRange(0.45f, 1.15f) * (bOpen ? 0.7f : 1.f);
		if (You->IsOpen() && You->Length - You->T > 1.7f && FMath::FRand() < 0.35f + K.Heavy * 0.5f)
		{
			// there is time for the finishing blow, which wants the whole charge
			Wish.bHeavy = true;
			Wish.Hold = Rules().ChargeTime * 0.75f;
		}
		Wish.Blows = Wish.bHeavy ? 0 : 1 + FMath::RandRange(0, FMath::RoundToInt32(K.Aggression * 2.6f));
		MindRest = FMath::FRandRange(K.RestLeast, K.RestMost);
		Pressed = 0.f;
		if (K.Stays > 0 && ++Bouts > K.Stays)
		{
			// enough: it wants its distance back
			Away = FMath::FRandRange(8.f, 14.f);
			Wish = FWish();
			return false;
		}
	}
	const bool bNow = Wish.Blows > 0 || Wish.bHeavy;
	const float Best = K.Reach * 0.8f;
	if (bNow)
	{
		Pressed += DeltaTime;
		O.Move = G > Best ? Dir + Aside * 0.15f : FVector::ZeroVector;
		O.bBoost = G > 750.f && Mech->GetEnergy() > 0.2f;
		if (G < K.Reach || bStriking)
		{
			// which of its triggers is the one for its hands
			const int32 Slot = Mech->Weapons.IndexOfByPredicate([this](const TObjectPtr<UDHMechWeapon>& W) { return W == Hands; });
			(Slot == 0 ? O.bMain : O.bMelee) = true;
		}
		if (Pressed > 4.f && !bStriking)
		{
			Wish = FWish();
		}
	}
	else
	{
		const float Stay = K.Reach + (IsGuarding() ? 120.f : 260.f);
		O.Move = (Aside * 0.6f + Dir * FMath::Clamp((G - Stay) / 300.f, -0.85f, 0.85f)).GetClampedToMaxSize(1.f);
	}
	return true;
}

// ---------------------------------------------------------------------------------------------- what the player sees
void UDHMechDuel::View(float DeltaTime, FMinimalViewInfo& Out)
{
	const FDHDuelRules& R = Rules();
	const float Real = DeltaTime / FMath::Max(UGameplayStatics::GetGlobalTimeDilation(this), 0.05f);
	const bool bClash = State == EDHDuel::Clash && Lock, bEnd = State == EDHDuel::Kill && Ending && Ending->Shows();
	// a longer look at a guard that breaks or at the last blow; whoever boosts or steps aside wants to see where he goes
	HoldLeft = bClash || bEnd || Mech->Order.bBoost || Mech->IsDodging() || State == EDHDuel::Guard ? 0.f : FMath::Max(HoldLeft - Real, 0.f);
	const ADHMech* E = HoldLeft > 0.f ? HoldOn.Get() : Foe.Get();
	const bool bHold = !bClash && !bEnd && HoldLeft > 0.f && E, bArc = bHold || bEnd, bOn = bClash || bArc;
	ViewBack = bEnd ? R.ArcOut : bHold ? 0.6f : bClash ? R.ViewOut : State == EDHDuel::Kill ? ViewBack : FMath::Min(ViewBack, Mech->Order.bBoost || Mech->IsDodging() ? 0.5f : ViewBack);
	ViewShare = FMath::FInterpConstantTo(ViewShare, bOn ? 1.f : 0.f, Real, 1.f / FMath::Max(bClash ? R.ViewIn : bOn ? R.HoldIn : ViewBack, 0.03f));
	HoldShare = FMath::FInterpConstantTo(HoldShare, bArc ? 1.f : 0.f, Real, 5.f);
	if (ViewShare <= 0.f)
	{
		SeenAt = SeenEye = FVector::ZeroVector;
		Wash(Out, 0.f);		// made ready before it is wanted: the first clash showed one wrong picture
		return;
	}
	// everything from the middle of the pilot's own machine: the two of them slide, and the view slides along
	const FVector Me = Mech->GetActorLocation();
	if (bOn)
	{
		const UDHMechDuel* You = bClash ? Lock->Other(this) : bEnd ? Ending->Victim() : E->Duel.Get();
		const FVector Way = bClash ? Lock->WayOf(this) : bEnd ? Ending->Way() : (E->GetActorLocation() - Me).GetSafeNormal2D(UE_SMALL_NUMBER, Mech->GetActorForwardVector());
		const FVector Side(-Way.Y, Way.X, 0.f);
		const float Apart = You ? FVector::Dist2D(You->Mech->GetActorLocation(), Me) : 900.f;
		// where steel meets steel; for a longer look, half way between the two
		// and at the end of the arc, where the weapon goes in
		const float Goal = bEnd ? Ending->Arc() : HoldRound * FMath::SmoothStep(0.f, 0.7f, R.HoldFor - HoldLeft);
		const FVector Half2 = Me + Way * Apart * 0.5 + FVector(0, 0, 90.);
		const FVector At = bClash ? Lock->Point + Lock->Ahead : bEnd ? FMath::Lerp(Half2, Ending->HasStruck() ? Ending->Mark() : You ? ADHMech::MiddleOf(You->Mech) - Way * You->Mech->GetSimpleCollisionRadius() * 0.35 : Half2, FMath::Min(Goal, 1.f) * 0.75f) : Half2;
		const bool bFirst = SeenAt.IsZero();
		const double Beside = (Out.Location - At).GetSafeNormal2D() | Side;
		if (bClash && bFirst)
		{
			HoldSide = Beside >= 0. ? 1.f : -1.f;		// the shoulder it looks over already
		}
		else if (bArc && (bFirst || HoldShare <= 5.f * Real + 0.001f))
		{
			// the shoulder it looks over already, for the last blow the one the weapon is on, unless a wall stands where the arc ends
			HoldSide = bEnd ? Ending->From() : Beside >= 0. ? 1.f : -1.f;
			const auto Free = [&](float S)
			{
				const float Turned = FMath::DegreesToRadians(R.ArcTo);
				FHitResult Wall;
				const FVector To = At + (Side * S * FMath::Sin(Turned) - Way * FMath::Cos(Turned)) * 1700.;
				return !GetWorld()->SweepSingleByObjectType(Wall, At, To, FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(60.f), FCollisionQueryParams(SCENE_QUERY_STAT(DHArcView), false, Mech));
			};
			HoldSide = !Free(HoldSide) && Free(-HoldSide) ? -HoldSide : HoldSide;
			const FVector Back = Out.Location - At;
			ArcTurn = FMath::Clamp(FMath::RadiansToDegrees(FMath::Atan2(Back | (Side * HoldSide), Back | -Way)), -10.f, R.ArcTo);
			ArcNow = 0.f;
		}
		if (bArc)
		{
			ArcNow = FMath::Lerp(ArcNow, Goal, 1.f - FMath::Exp(-14.f * Real));
			if (APlayerController* Pilot = Cast<APlayerController>(Mech->GetController()); Pilot && bEnd)
			{
				// it turns to the other machine by itself: when the view goes back there is nothing to jump to
				FRotator Turn = Pilot->GetControlRotation();
				Turn.Yaw += FRotator::NormalizeAxis(Way.Rotation().Yaw - Turn.Yaw) * (1.f - FMath::Exp(-5.f * Real));
				Turn.Pitch = FMath::Lerp(FRotator::NormalizeAxis(Turn.Pitch), FMath::Clamp(FRotator::NormalizeAxis(Turn.Pitch), -12., 0.), 1. - FMath::Exp(-5. * Real));
				Pilot->SetControlRotation(Turn);
			}
		}
		FVector Mid, Eye, G, N;
		float Fov = R.HoldFov;
		if (bClash)
		{
			// no cut: the eye stays behind the pilot's own shoulder, comes closer, and steps aside only as far as the shoulder needs
			Lock->Aside = Side * HoldSide * R.PointAside;
			if (APlayerController* Pilot = Cast<APlayerController>(Mech->GetController()))
			{
				// it turns to the other machine by itself, so that the view needs no jump when it is over
				FRotator Turn = Pilot->GetControlRotation();
				Turn.Yaw += FRotator::NormalizeAxis(Way.Rotation().Yaw - Turn.Yaw) * (1.f - FMath::Exp(-7.f * Real));
				Turn.Pitch = FMath::Lerp(FRotator::NormalizeAxis(Turn.Pitch), FMath::Clamp(FRotator::NormalizeAxis(Turn.Pitch), -14., 2.), 1. - FMath::Exp(-7. * Real));
				Pilot->SetControlRotation(Turn);
			}
			const FVector Back = Out.Location - At;
			const float Off = FMath::RadiansToDegrees(FMath::Atan2(Back | (Side * HoldSide), Back | -Way)), Turned = FMath::DegreesToRadians(FMath::Clamp(R.ViewTurn, Off - R.ViewStep, Off + R.ViewStep));
			Eye = At + (Side * HoldSide * FMath::Sin(Turned) - Way * FMath::Cos(Turned)) * Back.Size2D() * R.ViewNear;
			Eye.Z = FMath::Lerp(Out.Location.Z, At.Z, R.ViewLow);
			FRotator Look = (At - Eye).Rotation();
			Look.Yaw = Way.Rotation().Yaw + FMath::Clamp(FRotator::NormalizeAxis(Look.Yaw - Way.Rotation().Yaw), -R.ViewAside, R.ViewAside);
			Look.Pitch -= 3.;		// what the two do stands a little above the middle, the meter below it
			Mid = Eye + Look.Vector() * (At - Eye).Size();
			Fov = FMath::Clamp(Out.FOV * R.ViewPunch, R.ViewLeast, R.ViewMost);
		}
		else
		{
			const float Wide = FMath::Tan(FMath::DegreesToRadians(Fov * 0.5f));
			// the higher of the two heads stays just inside the picture, the point where they are locked a little below its middle
			double Top = At.Z + 300.;
			for (const UDHMechDuel* D : {static_cast<const UDHMechDuel*>(this), You})
			{
				Top = D ? FMath::Max(Top, D->Mech->GetActorLocation().Z + D->Mech->GetSimpleCollisionHalfHeight()) : Top;
			}
			const float Up = FMath::Clamp(static_cast<float>(Top - At.Z) + 70.f, 340.f, 750.f), Rise = Up * 0.10f;
			const float Half = Apart * 0.5f + 380.f;
			const float Dist = FMath::Max(Half / Wide, (Up - Rise) * 1.78f / Wide) * 1.2f;
			// from beside, a little behind the pilot's own machine and low, so that its shoulder stays out of the way and both stand against the sky
			// one arc: low behind the pilot's own shoulder first, round and nearer to where the weapon goes in
			ArcTurn = FMath::Lerp(ArcTurn, FMath::Lerp(R.ArcFrom, R.ArcTo, ArcNow), 1.f - FMath::Exp(-12.f * Real));
			const float Turned = FMath::DegreesToRadians(ArcTurn), In = FMath::Min(ArcNow, 1.f), Beyond = FMath::Max(ArcNow - 1.f, 0.f);
			const FVector Dirs = Side * HoldSide * FMath::Sin(Turned) - Way * FMath::Cos(Turned);
			Mid = At + FVector(0, 0, Rise * 0.5f);
			Eye = Mid + Dirs * Dist * (FMath::Lerp(1.f, R.ArcNear, In) + 0.9f * Beyond) + FVector(0, 0, FMath::Lerp(60.f, -110.f, In));
			Fov = R.HoldFov * (1.f - R.ArcPunch * (bEnd ? Ending->Punch() : 0.f));
		}
		if (FDHStock::Ground(GetWorld(), Eye, G, N, 1500.f, 3000.f))
		{
			Eye.Z = FMath::Max(Eye.Z, G.Z + 160.);
		}
		FHitResult H;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(DHClashView), false, Mech);
		if (GetWorld()->SweepSingleByObjectType(H, Mid, Eye, FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(40.f), Q))
		{
			Eye = Mid + (Eye - Mid) * FMath::Max(H.Time * 0.96f, 0.35f);
		}
		const float Ease = 1.f - FMath::Exp(-16.f * Real);
		SeenAt = bFirst ? Mid - Me : FMath::Lerp(SeenAt, Mid - Me, Ease);
		SeenEye = SeenEye.IsZero() || ViewShare < 0.1f ? Eye - Me : FMath::Lerp(SeenEye, Eye - Me, Ease);
		SeenFov = bFirst || bClash ? Fov : FMath::Lerp(SeenFov, Fov, 1.f - FMath::Exp(-40.f * Real));
		if (bClash)
		{
			const float Rough = R.ViewShake * (0.25f + Lock->Pulse) * Lock->Bound;
			SeenEye += FVector(FMath::PerlinNoise1D(Clock * 9.f), FMath::PerlinNoise1D(Clock * 9.f + 30.f), FMath::PerlinNoise1D(Clock * 11.f + 60.f)) * 14.f * Rough;
		}
	}
	// round the two of them, never through them
	const float K = ViewShare * ViewShare * ViewShare * (ViewShare * (ViewShare * 6.f - 15.f) + 10.f);
	const FVector Look = Me + SeenAt, From = Out.Location - Look, To = SeenEye - SeenAt;
	const FRotator A = From.Rotation(), B = To.Rotation();
	const FRotator Way(FMath::Lerp(A.Pitch, B.Pitch, K), A.Yaw + FRotator::NormalizeAxis(B.Yaw - A.Yaw) * K, 0.f);
	const FVector Eye = Look + Way.Vector() * FMath::Lerp(From.Size(), To.Size(), K);
	Out.Rotation = FQuat::Slerp(Out.Rotation.Quaternion(), (Look - Eye).Rotation().Quaternion(), FMath::Min(K * 1.25f, 1.f)).Rotator();
	Out.Rotation.Roll = 0.f;
	Out.Location = Eye;
	Out.FOV = FMath::Lerp(Out.FOV, SeenFov, K);
	if (bOn)
	{
		// sharp as a drawing, and nothing before the blades. In a longer look only what drifts right before the eye goes: the fire belongs to it
		Out.PostProcessSettings.bOverride_MotionBlurAmount = true;
		Out.PostProcessSettings.MotionBlurAmount = 0.f;
		Out.PostProcessBlendWeight = 1.f;
		if (UDHBlastSubsystem* Smoke = UDHBlastSubsystem::Get(this))
		{
			Smoke->Clear(Me + SeenEye, bClash ? Lock->Point : Look, Me.Z - Mech->GetSimpleCollisionHalfHeight(), bHold);
		}
	}
	Wash(Out, K * (1.f - 0.5f * HoldShare));
}

void UDHMechDuel::Wash(FMinimalViewInfo& Out, float Much)
{
	if (!Washing && !bNoWash)
	{
		// the far desert as a light wash behind the two of them, and a painted edge on the machines
		UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/DragonsHeaven/FX/M_DH_ClashWash.M_DH_ClashWash"), nullptr, LOAD_Quiet | LOAD_NoWarn);
		Washing = M ? UMaterialInstanceDynamic::Create(M, this) : nullptr;
		bNoWash = !Washing;
		if (Washing)
		{
#if WITH_EDITOR
			M->EnsureIsComplete();
#endif
			// light rather than grey: the sky keeps being a sky
			Washing->SetScalarParameterValue(TEXT("Dull"), Rules().WashDull);
			Washing->SetScalarParameterValue(TEXT("Veil"), Rules().WashVeil);
		}
	}
	if (Washing && Much > 0.01f)
	{
		Washing->SetScalarParameterValue(TEXT("Much"), Much);
		Washing->SetScalarParameterValue(TEXT("Rim"), Much);
		Out.PostProcessSettings.AddBlendable(Washing, 1.f);
		Out.PostProcessBlendWeight = 1.f;
	}
}

void UDHMechDuel::Draw(UCanvas* Canvas, float Scale) const
{
	using namespace DHCombatDraw;
	const float X = Canvas->SizeX, Y = Canvas->SizeY;
	const auto Slab = [&](const FVector2D& Mid, float W, float H, float Lean, const FLinearColor& C)
	{
		// a stroke of the pen: a bar that leans
		const FVector2D A(Mid.X - W * 0.5f + Lean, Mid.Y - H * 0.5f), B(Mid.X + W * 0.5f + Lean, Mid.Y - H * 0.5f), D(Mid.X + W * 0.5f - Lean, Mid.Y + H * 0.5f), E(Mid.X - W * 0.5f - Lean, Mid.Y + H * 0.5f);
		FCanvasTriangleItem One(A, B, D, GWhiteTexture), Two(A, D, E, GWhiteTexture);
		One.SetColor(C);
		Two.SetColor(C);
		One.BlendMode = Two.BlendMode = SE_BLEND_Translucent;
		Canvas->DrawItem(One);
		Canvas->DrawItem(Two);
	};
	// ---- the store of the guard, under the sight, only while it matters
	if (ViewShare < 0.05f && (State == EDHDuel::Guard || Store < 0.98f || State == EDHDuel::Broken || AnswerLeft > 0.f) && IsNear())
	{
		const FVector2D At(X * 0.5f, Y * 0.5f + 62.f * Scale);
		const bool bBroken = State == EDHDuel::Broken || NoGuardLeft > 0.f;
		Slab(At, 168.f * Scale, 10.f * Scale, 4.f * Scale, Ink(0.75f));
		const float K = bBroken ? 1.f : Store;
		const FLinearColor C = bBroken ? Red(0.55f + 0.4f * FMath::Sin(Clock * 14.f)) : AnswerLeft > 0.f ? Hex(TEXT("F4E27A"), 0.95f) : WindowLeft > 0.f ? Hex(TEXT("FFF6D8"), 1.f) : Paper(0.9f);
		Slab(At, 162.f * Scale * K, 5.f * Scale, 2.f * Scale, C);
		if (State == EDHDuel::Broken || AnswerLeft > 0.f)
		{
			Write(Canvas, At + FVector2D(0, 9.f * Scale), State == EDHDuel::Broken ? NSLOCTEXT("DH", "DuelBroken", "GUARD BROKEN") : NSLOCTEXT("DH", "DuelAnswer", "STRIKE NOW"), Type("Bold", 13.f * Scale), C, 0.5f, 0.8f);
		}
	}
	// ---- it can be ended now: the key for it, low in the picture where it covers nothing
	if (MayExecute())
	{
		const FVector2D At(X * 0.5f, Y * 0.86f);
		const float Beat = 0.5f + 0.5f * FMath::Sin(Clock * 12.f), S = (40.f + 3.f * Beat) * Scale;
		const FText Name = FDHKeys::Label(EDHAct::MechMelee);
		const float Wide = FMath::Max(S, Measure(Name, Type("Bold", 20.f * Scale)).X + 20.f * Scale);
		Box(Canvas, At - FVector2D(Wide, S) * 0.5f - FVector2D(3, 3) * Scale, FVector2D(Wide, S) + FVector2D(6, 6) * Scale, Ink(0.9f));
		Box(Canvas, At - FVector2D(Wide, S) * 0.5f, FVector2D(Wide, S), Hex(TEXT("F4E27A"), 1.f));
		Write(Canvas, At - FVector2D(0, 15.f * Scale), Name, Type("Bold", 20.f * Scale), Ink(1.f), 0.5f);
		Write(Canvas, At + FVector2D(0, 26.f * Scale), NSLOCTEXT("DH", "DuelExecute", "EXECUTE"), Type("Bold", 15.f * Scale), Hex(TEXT("F4E27A"), 1.f), 0.5f, 0.9f);
	}
	if (State != EDHDuel::Clash || !Lock)
	{
		return;
	}
	const UDHMechDuel* You = Lock->Other(this);
	if (!You)
	{
		return;
	}
	const float On = FMath::Clamp((ViewShare - 0.35f) / 0.5f, 0.f, 1.f), W = 620.f * Scale * FMath::InterpEaseOut(0.f, 1.f, On, 3.f), H = 20.f * Scale, B = Lock->For(this);
	// every push goes through the stroke itself: it jumps, and for one picture it is bare paper
	const float Jump = Scale * (2.f * Lock->Pulse + 7.f * Lock->Tick), Blow = FMath::Square(Lock->Tick);
	const FVector2D At(X * 0.5f + Jump * FMath::Sin(Lock->Seconds * 97.f), Y * 0.875f + 0.6f * Jump * FMath::Cos(Lock->Seconds * 83.f));
	const auto Bare = [Blow](const FLinearColor& C) { return FMath::Lerp(C, FLinearColor(1.f, 0.96f, 0.86f, C.A), 0.8f * Blow); };
	Slab(At, W + 12.f * Scale, H + 10.f * Scale, 9.f * Scale, Ink(0.85f * On));
	const float Cut = At.X + W * 0.5f * B, L = At.X - W * 0.5f, Rt = At.X + W * 0.5f;
	Slab(FVector2D((L + Cut) * 0.5f, At.Y), Cut - L, H, 6.f * Scale, Bare(Hex(TEXT("E4D6B4"), 0.95f * On)));
	Slab(FVector2D((Cut + Rt) * 0.5f, At.Y), Rt - Cut, H, 6.f * Scale, Bare(Hex(TEXT("9A3F2C"), 0.95f * On)));
	// where it began, and where they stand
	Slab(At, 2.5f * Scale, H + 8.f * Scale, 6.f * Scale, Ink(0.6f * On));
	Slab(FVector2D(Cut, At.Y), 9.f * Scale, H + (20.f + 12.f * Lock->Pulse) * Scale, 9.f * Scale, Ink(0.95f * On));
	Slab(FVector2D(Cut, At.Y), 5.f * Scale, H + (14.f + 12.f * Lock->Pulse) * Scale, 8.f * Scale, Hex(TEXT("F4E27A"), On));
	Write(Canvas, FVector2D(L, At.Y - 42.f * Scale), Mech->DisplayName.ToUpper(), Type("Bold", 15.f * Scale), Paper(On), 0.f, 0.9f);
	Write(Canvas, FVector2D(Rt, At.Y - 42.f * Scale), You->Mech->DisplayName.ToUpper(), Type("Bold", 15.f * Scale), Hex(TEXT("E0907A"), On), 1.f, 0.9f);
	// the key, struck again and again
	const float Beat = FMath::Frac(Clock * 5.5f), Down = Beat < 0.4f ? 1.f : 0.f, S = (46.f - 5.f * Down) * Scale;
	const FVector2D Key(X * 0.5f + Jump * 0.6f * FMath::Cos(Lock->Seconds * 91.f), At.Y + 50.f * Scale + 3.f * Down * Scale);
	const FText Name = FDHKeys::Label(EDHAct::MechClash);
	const float Wide = FMath::Max(S, Measure(Name, Type("Bold", 22.f * Scale)).X + 22.f * Scale);
	Box(Canvas, Key - FVector2D(Wide, S) * 0.5f - FVector2D(3, 3) * Scale, FVector2D(Wide, S) + FVector2D(6, 6) * Scale, Ink(0.9f * On));
	Box(Canvas, Key - FVector2D(Wide, S) * 0.5f, FVector2D(Wide, S), Bare(Hex(Down > 0.f ? TEXT("F4E27A") : TEXT("E4D6B4"), On)));
	Write(Canvas, Key - FVector2D(0, 17.f * Scale), Name, Type("Bold", 22.f * Scale), Ink(On), 0.5f);
}

bool UDHMechDuel::LockedAt(FVector& At, float& Much, int32* Beat) const
{
	if (Beat)
	{
		*Beat = 0;
	}
	if (State == EDHDuel::Kill && Ending)
	{
		// the hand on the other one's shoulder, then the weapon in its middle
		const int32 Which = Ending->Beat(Much);
		At = Ending->Mark();
		if (Beat)
		{
			*Beat = Which;
		}
		return Much > 0.f;
	}
	if (State != EDHDuel::Clash || !Lock)
	{
		return false;
	}
	At = Lock->Point;
	Much = Lock->Bound;
	return true;
}
