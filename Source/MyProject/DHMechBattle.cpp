#include "DHMechBattle.h"

#include "DHAvocet.h"
#include "DHBlast.h"
#include "DHCatalogue.h"
#include "DHDeliverySubsystem.h"
#include "DHFactions.h"
#include "DHHealthComponent.h"
#include "DHMech.h"
#include "DHMechBrain.h"
#include "DHProgress.h"
#include "DHVitalsComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"

#define LOCTEXT_NAMESPACE "DHMechBattle"

DEFINE_LOG_CATEGORY_STATIC(LogDHBattle, Log, All);

/** Seconds from one order to the next. */
static constexpr float DHBattleStep = 0.25f;
/** A volley: everybody waits, then everybody shoots. */
static constexpr float DHVolleyWait = 1.6f, DHVolleyFire = 1.8f;
/** Below this share of its armour a machine is taken out of the front row. */
static constexpr float DHWounded = 0.3f;

const FDHBattleBook& FDHBattleBook::Get()
{
	static FDHBattleBook B;
	static bool bRead = false;
	if (!bRead)
	{
		bRead = true;
		FDHCatalogue::Read(TEXT("battles.json"), StaticStruct(), &B);
	}
	return B;
}

UDHMechBattle* UDHMechBattle::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHMechBattle>() : nullptr;
}

void UDHMechBattle::Deinitialize()
{
	Hear(false);
	Super::Deinitialize();
}

void UDHMechBattle::Enter(EDHBattle To)
{
	if (State != To)
	{
		State = To;
		Hear(To == EDHBattle::Fight);
		UE_LOG(LogDHBattle, Log, TEXT("%s: %s"), Def ? *Def->Id.ToString() : TEXT("no battle"), *StaticEnum<EDHBattle>()->GetNameStringByValue(static_cast<int64>(To)));
		OnState.Broadcast(To);
	}
}

void UDHMechBattle::Say(FName Word)
{
	const FText* T = Def ? Def->Words.Find(Word) : nullptr;
	if (!T || T->IsEmpty())
	{
		return;
	}
	if (OnWord.IsBound())
	{
		OnWord.Broadcast(*T);
	}
	else
	{
		UDHSaveSubsystem::Tell(this, *T);
	}
}

APawn* UDHMechBattle::Player() const
{
	const APlayerController* P = GetWorld()->GetFirstPlayerController();
	return P ? P->GetPawn() : nullptr;
}

FVector UDHMechBattle::PostOf(int32 I) const
{
	return Middle + FRotator(0, Facing, 0).RotateVector(Def->Units[I].At * 100.0);
}

float UDHMechBattle::PostYawOf(int32 I) const
{
	return FRotator::NormalizeAxis(Facing + Def->Units[I].Yaw);
}

int32 UDHMechBattle::CountStanding() const
{
	int32 N = 0;
	for (const FMan& M : Men)
	{
		N += M.bFallen ? 0 : 1;
	}
	return N;
}

FText UDHMechBattle::Line() const
{
	return State == EDHBattle::Fight ? FText::Format(LOCTEXT("Left", "{0}: {1} of {2} left"), Def->Name, CountStanding(), Men.Num()) : FText::GetEmpty();
}

TArray<ADHMech*> UDHMechBattle::GetMachines() const
{
	TArray<ADHMech*> Out;
	for (const FMan& M : Men)
	{
		if (ADHMech* L = M.Live.Get())
		{
			Out.Add(L);
		}
	}
	return Out;
}

// ---------------------------------------------------------------------------------------------- setting it up
bool UDHMechBattle::Deploy(FName Id, FVector At, float Yaw)
{
	const FDHBattleDef* D = FDHBattleBook::Get().Battle(Id);
	if (!D || D->Units.IsEmpty())
	{
		UE_LOG(LogDHBattle, Error, TEXT("There is no battle %s"), *Id.ToString());
		return false;
	}
	FDHBattleRecord R;
	R.Id = Id;
	R.State = EDHBattle::Guard;
	R.At = At;
	R.Yaw = Yaw;
	R.Fetch = Fetch;
	Load(R);
	return true;
}

void UDHMechBattle::Load(const FDHBattleRecord& R)
{
	// a copy: it may be our own
	const FDHBattleRecord Record = R;
	const FName Same = Fetch;
	Clear();
	Def = FDHBattleBook::Get().Battle(Record.Id);
	if (!Def || Record.State == EDHBattle::None)
	{
		Def = nullptr;
		return;
	}
	Middle = Record.At;
	Facing = Record.Yaw;
	const bool bWon = Record.State == EDHBattle::Won;
	Men.SetNum(Def->Units.Num());
	for (int32 I = 0; I < Men.Num(); ++I)
	{
		FMan& M = Men[I];
		const FDHBattleMan* Old = Record.Men.Num() == Men.Num() ? &Record.Men[I] : nullptr;
		M.At = Old ? Old->At : PostOf(I);
		M.Yaw = Old ? Old->Yaw : PostYawOf(I);
		M.Share = bWon ? 0.f : Old ? Old->Share : 1.f;
		M.bFallen = M.Share <= 0.f;
	}
	if (!Record.Fetch.IsNone())
	{
		Fetch = Record.Fetch;
		FetchAt = Record.FetchAt;
		FetchYaw = Record.FetchYaw;
		// one already standing there, or never sent, is left alone
		if (!FetchAt.IsZero() && !(Same == Fetch && IsExtractionThere() && FVector::DistSquared2D(GetExtraction()->GetActorLocation(), FetchAt) < FMath::Square(300.0) && !bWon))
		{
			SendExtraction(FetchAt, FetchYaw);
		}
		Fetch = FetchAt.IsZero() ? NAME_None : Fetch;
	}
	Enter(bWon ? EDHBattle::Won : EDHBattle::Guard);
}

FDHBattleRecord UDHMechBattle::Save() const
{
	if (State == EDHBattle::Fight || State == EDHBattle::Lost)
	{
		// in the middle of it there is nothing worth going back to but its beginning
		return Before;
	}
	FDHBattleRecord R;
	R.Id = Def ? Def->Id : NAME_None;
	R.State = State;
	R.At = Middle;
	R.Yaw = Facing;
	for (const FMan& M : Men)
	{
		R.Men.Add({M.At, M.Yaw, M.bFallen ? 0.f : FMath::Max(M.Share, 0.05f)});
	}
	R.Fetch = Fetch;
	R.FetchAt = FetchAt;
	R.FetchYaw = FetchYaw;
	return R;
}

void UDHMechBattle::Clear()
{
	for (FMan& M : Men)
	{
		if (ADHMech* L = M.Live.Get())
		{
			L->Destroy();
		}
	}
	Men.Empty();
	Fetch = NAME_None;
	FetchAt = FVector::ZeroVector;
	Landed = FetchLeft = SinceStep = SinceBegin = SinceWave = Volleying = WatchLeft = Asleep = 0.f;
	Lost = Wave = 0;
	bBeenAboard = bAwayTold = bLastTold = false;
	Enter(EDHBattle::None);
	Def = nullptr;
}

void UDHMechBattle::Watch(FVector Where, float Seconds)
{
	WatchAt = Where;
	WatchLeft = Seconds;
}

// ---------------------------------------------------------------------------------------------- beginning and ending
bool UDHMechBattle::Begin()
{
	if (State != EDHBattle::Guard || Men.IsEmpty())
	{
		return false;
	}
	Before = Save();
	for (int32 I = 0; I < Men.Num(); ++I)
	{
		FMan& M = Men[I];
		M.Angry = M.Still = M.Turn = 0.f;
		M.Waited = 100.f;
		M.bPress = M.bJoined = false;
		if (M.bFallen)
		{
			// what she has broken beforehand has been replaced: it comes down from the sky
			M.bFallen = false;
			M.Share = -1.f;
			M.At = PostOf(I);
			M.Yaw = PostYawOf(I);
		}
	}
	SinceBegin = SinceWave = Volleying = 0.f;
	ToVolley = Def->Volley * 0.8f;
	Wave = 0;
	Lost = 0;
	bBeenAboard = bAwayTold = bLastTold = false;
	Join(0);
	Enter(EDHBattle::Fight);
	Say(TEXT("Begin"));
	return true;
}

bool UDHMechBattle::Retry()
{
	if (Before.State != EDHBattle::Guard || (State != EDHBattle::Fight && State != EDHBattle::Lost))
	{
		return false;
	}
	Load(Before);
	return true;
}

void UDHMechBattle::Join(int32 W)
{
	for (int32 I = 0; I < Men.Num(); ++I)
	{
		Men[I].bJoined |= Def->Units[I].Wave <= W;
	}
}

void UDHMechBattle::Hear(bool bOn)
{
	if (UDHVitalsComponent* V = Heard.Get())
	{
		V->OnDied.RemoveDynamic(this, &UDHMechBattle::Fallen);
	}
	Heard.Reset();
	if (!bOn)
	{
		return;
	}
	for (TActorIterator<ADHAvocet> It(GetWorld()); It; ++It)
	{
		if (UDHVitalsComponent* V = UDHVitalsComponent::Of(*It))
		{
			V->OnDied.AddUniqueDynamic(this, &UDHMechBattle::Fallen);
			Heard = V;
			return;
		}
	}
}

void UDHMechBattle::Fallen(const FDHHit& Hit)
{
	if (State == EDHBattle::Fight)
	{
		Enter(EDHBattle::Lost);
	}
}

void UDHMechBattle::Hit(ADHMech* Who, AActor* By)
{
	AActor* From = By && !By->IsA<APawn>() ? By->GetInstigator() : By;
	FMan* M = Men.FindByPredicate([Who](const FMan& X) { return X.Live == Who; });
	if (!M || !Def || (From && ADHMech::TeamOf(From) == Def->Team))
	{
		return;
	}
	if (State == EDHBattle::Fight)
	{
		M->bJoined = true;		// nobody stands there and lets itself be shot
		return;
	}
	if (State == EDHBattle::Guard)
	{
		if (M->Angry <= 0.f)
		{
			OnStruck.Broadcast(Who, From);
		}
		// it and those who stand by it defend themselves; the battle has not begun for that
		for (FMan& X : Men)
		{
			if (From && X.Live.IsValid() && FVector::DistSquared2D(X.At, M->At) < FMath::Square(15000.0))
			{
				X.Angry = 25.f;
				X.By = From;
			}
		}
	}
}

// ---------------------------------------------------------------------------------------------- numbers and machines
bool UDHMechBattle::Wake(int32 I)
{
	FMan& M = Men[I];
	const FDHBattleUnit& U = Def->Units[I];
	UDHForceSubsystem* Forces = GetWorld()->GetSubsystem<UDHForceSubsystem>();
	FVector G, N;
	if (!Forces || !FDHStock::Ground(GetWorld(), M.At, G, N, 3000.f, 8000.f))
	{
		return false;		// the desert has not come in there yet
	}
	const bool bDrops = M.Share < 0.f;
	ADHMech* L = Cast<ADHMech>(Forces->SpawnMachine(U.Machine, NAME_None, Def->Team, G + FVector(0, 0, bDrops ? 17000.0 : 0.0), M.Yaw, U.Health));
	if (!L)
	{
		return false;
	}
	M.Share = bDrops ? 1.f : M.Share;
	L->bArriving = bDrops;
	L->Health->Health = L->Health->MaxHealth * M.Share;
	L->Brain->Awareness = 60000.f;
	L->Brain->Task.bSet = L->Brain->Task.bGuard = true;
	L->Brain->Task.Post = M.At;
	L->Brain->Task.PostYaw = M.Yaw;
	L->Brain->OnStruck.BindUObject(this, &UDHMechBattle::Hit);
	M.Live = L;
	M.Was = L->GetActorLocation();
	M.Still = 0.f;
	return true;
}

void UDHMechBattle::Sleep(FMan& M)
{
	if (ADHMech* L = M.Live.Get())
	{
		L->Destroy();
	}
	M.Live.Reset();
	M.bPress = false;
}

void UDHMechBattle::Embody(const FVector& Eye)
{
	const double Near = Def->Wake * 100.0;
	bool bWoke = false, bAny = false;
	for (int32 I = 0; I < Men.Num(); ++I)
	{
		FMan& M = Men[I];
		if (M.bFallen)
		{
			continue;
		}
		if (ADHMech* L = M.Live.Get())
		{
			if (L->IsWrecked())
			{
				M.bFallen = true;
				M.bPress = false;
				M.Share = 0.f;
				M.Live.Reset();
				continue;
			}
			bAny = true;
			M.At = L->GetActorLocation() - FVector(0, 0, L->GetSimpleCollisionHalfHeight());
			M.Yaw = L->GetActorRotation().Yaw;
			M.Share = L->Health->Health / FMath::Max(L->Health->MaxHealth, 1.f);
			if (FVector::DistSquared2D(M.At, Eye) > FMath::Square(Near * 1.25) && !L->bArriving)
			{
				Sleep(M);
			}
		}
		else if (!bWoke && FVector::DistSquared2D(M.At, Eye) < Near * Near)
		{
			// one at a time, so that nothing stutters
			bWoke = Wake(I);
			bAny |= bWoke;
		}
	}
	Asleep = bAny ? 0.f : Asleep + DHBattleStep;
	if (State == EDHBattle::Guard && Asleep > 60.f)
	{
		// nobody has been near for a while: what was broken has been replaced, what was hit repaired, and everybody is back at his post
		for (int32 I = 0; I < Men.Num(); ++I)
		{
			Men[I] = FMan();
			Men[I].At = PostOf(I);
			Men[I].Yaw = PostYawOf(I);
		}
	}
}

// ---------------------------------------------------------------------------------------------- leading them
bool UDHMechBattle::IsSpared() const
{
	// on foot, and her machine is not there yet or has only just come down
	return !IsAboard() && ((!bBeenAboard && SinceBegin < Def->Grace) || FetchLeft > 0.f || (GetExtraction() && Landed < Def->Grace));
}

void UDHMechBattle::Turns(APawn* Her, float Step)
{
	const bool bFoot = !IsAboard();
	const bool bSpared = IsSpared();
	const int32 Most = bSpared ? 0 : bFoot ? 1 : FMath::Max(Def->Press, 1);
	int32 Able = 0, Busy = 0;
	for (const FMan& M : Men)
	{
		Able += M.bJoined && M.Live.IsValid() ? 1 : 0;
	}
	for (FMan& M : Men)
	{
		if (!M.bJoined || !M.Live.IsValid())
		{
			M.bPress = false;
			continue;
		}
		M.Turn -= Step;
		M.Waited += Step;
		if (M.bPress && (Busy >= Most || (Able > Most && (M.Turn <= 0.f || M.Share < DHWounded))))
		{
			M.bPress = false;
			M.Waited = 0.f;
		}
		Busy += M.bPress ? 1 : 0;
	}
	for (; Busy < Most; ++Busy)
	{
		FMan* Next = nullptr;
		float Best = -1.e6f;
		for (FMan& M : Men)
		{
			// whoever has waited longest; the wounded only when there is nobody else
			const float Score = M.Waited - (M.Share < DHWounded ? 200.f : 0.f);
			if (M.bJoined && M.Live.IsValid() && !M.Live->bArriving && !M.bPress && Score > Best)
			{
				Best = Score;
				Next = &M;
			}
		}
		if (!Next)
		{
			break;
		}
		Next->bPress = true;
		Next->Turn = Def->Turn * FMath::FRandRange(0.8f, 1.25f);
	}
}

void UDHMechBattle::Places(const APawn* Her)
{
	const FVector At = Her->GetActorLocation();
	struct FSeat { FMan* Man; double Bearing; };
	TArray<FSeat> Row;
	FVector Sum = FVector::ZeroVector;
	const FMan* Heavy = nullptr;
	for (FMan& M : Men)
	{
		if (M.bJoined && M.Live.IsValid())
		{
			const FVector Off = (M.At - At).GetSafeNormal2D(UE_SMALL_NUMBER, FVector::ForwardVector);
			Sum += Off;
			Row.Add({&M, 0.0});
			if (M.Share >= DHWounded && (!Heavy || M.Live->Health->Health > Heavy->Live->Health->Health))
			{
				Heavy = &M;
			}
		}
	}
	if (Row.IsEmpty())
	{
		return;
	}
	// the middle of the row is where most of them are already, so that nobody has to run past her
	const double Mid = Sum.IsNearlyZero(0.1) ? (Middle - At).Rotation().Yaw : Sum.Rotation().Yaw;
	for (FSeat& S : Row)
	{
		S.Bearing = FRotator::NormalizeAxis((S.Man->At - At).Rotation().Yaw - Mid);
	}
	Row.Sort([](const FSeat& A, const FSeat& B) { return A.Bearing < B.Bearing; });
	const double Gap = Row.Num() > 1 ? FMath::Clamp(200.0 / (Row.Num() - 1), 40.0, 70.0) : 0.0;
	for (int32 I = 0; I < Row.Num(); ++I)
	{
		FMan& M = *Row[I].Man;
		const FDHMechTactics& T = M.Live->Brain->Tactics;
		double Out = FMath::Clamp((T.Near + T.Far) * 0.5, 4500.0, 15000.0), Yaw = Mid + (I - (Row.Num() - 1) * 0.5) * Gap;
		if (M.Share < DHWounded && Heavy && Heavy != &M)
		{
			// behind the one who can still take something
			Yaw = (Heavy->At - At).Rotation().Yaw;
			Out = FVector::Dist2D(Heavy->At, At) + 5000.0;
		}
		// not on a roof, not in a hall, not beyond what they are to guard
		for (const double Aside : {0.0, 18.0, -18.0, 36.0, -36.0, 60.0, -60.0, 90.0, -90.0})
		{
			FVector P = At + FRotator(0, Yaw + Aside, 0).Vector() * Out;
			P = Middle + (P - Middle).GetClampedToMaxSize2D(Def->Leash * 95.0);
			P.Z = Middle.Z;
			FVector G, N;
			M.Place = P;
			if (FDHStock::Ground(GetWorld(), P, G, N, 15000.f, 15000.f) && G.Z < Middle.Z + 2500.0 && N.Z > 0.7f)
			{
				M.Place = G;
				break;
			}
		}
	}
}

void UDHMechBattle::Unstick(const APawn* Her, float Step)
{
	for (FMan& M : Men)
	{
		ADHMech* L = M.Live.Get();
		if (!L || !M.bJoined || L->bArriving)
		{
			continue;
		}
		const FVector Now = L->GetActorLocation();
		const bool bFell = Now.Z < Middle.Z - 15000.0;
		if (!bFell && (L->Brain->SeesEnemy() || FVector::DistSquared2D(Now, M.Was) > FMath::Square(500.0) || FVector::DistSquared2D(Now, Her->GetActorLocation()) < FMath::Square(9000.0)))
		{
			M.Was = Now;
			M.Still = 0.f;
			continue;
		}
		M.Still += Step;
		FVector G, N;
		// it hangs somewhere where nobody finds it: then the fight would never end
		if ((bFell || (M.Still > 25.f && !ADHMech::IsWatched(L))) && !M.Place.IsZero() && FDHStock::Ground(GetWorld(), M.Place, G, N, 3000.f, 8000.f))
		{
			L->GetCharacterMovement()->StopMovementImmediately();
			L->SetActorLocation(G + FVector(0, 0, L->GetSimpleCollisionHalfHeight() + 60.f), false, nullptr, ETeleportType::TeleportPhysics);
			M.Was = L->GetActorLocation();
			M.Still = 0.f;
			UE_LOG(LogDHBattle, Log, TEXT("%s was stuck and has been set down again"), *L->GetName());
		}
	}
}

void UDHMechBattle::Command(float Step)
{
	APawn* Her = Player();
	if (!Her || !Def)
	{
		return;
	}
	const FVector At = Her->GetActorLocation();
	Embody(At);
	WatchLeft = FMath::Max(WatchLeft - Step, 0.f);
	if (State != EDHBattle::Fight)
	{
		for (int32 I = 0; I < Men.Num(); ++I)
		{
			FMan& M = Men[I];
			M.Angry = FMath::Max(M.Angry - Step, 0.f);
			if (ADHMech* L = M.Live.Get())
			{
				FDHMechTask& T = L->Brain->Task;
				T = FDHMechTask();
				T.bSet = true;
				T.bGuard = State != EDHBattle::Guard || M.Angry <= 0.f || !M.By.IsValid() || !ADHMech::IsStanding(M.By.Get());
				T.Post = PostOf(I);
				T.PostYaw = PostYawOf(I);
				T.Look = WatchLeft > 0.f ? WatchAt : FVector::ZeroVector;
				T.Focus = M.By;
			}
		}
		return;
	}

	// ---- how it stands
	SinceBegin += Step;
	SinceWave += Step;
	bBeenAboard |= IsAboard();
	const int32 Left = CountStanding();
	if (Left == 0)
	{
		Enter(EDHBattle::Won);
		Say(TEXT("Won"));
		return;
	}
	int32 In = 0, Last = 0;
	for (int32 I = 0; I < Men.Num(); ++I)
	{
		In += Men[I].bJoined && !Men[I].bFallen ? 1 : 0;
		Last = FMath::Max(Last, Def->Units[I].Wave);
	}
	if (Wave < Last && (In <= Def->NextWave || SinceWave > Def->NextAfter))
	{
		SinceWave = 0.f;
		Join(++Wave);
		Say(TEXT("Wave"));
	}
	if (Left == 1 && Men.Num() > 2 && !bLastTold)
	{
		bLastTold = true;
		Say(TEXT("Last"));
	}
	// whoever runs far off is not followed for ever; it goes on when she comes back
	const bool bAway = FVector::DistSquared2D(At, Middle) > FMath::Square(Def->Leash * (bAwayTold ? 100.0 : 115.0));
	if (bAway && !bAwayTold)
	{
		Say(TEXT("Away"));
	}
	bAwayTold = bAway;

	// ---- who does what
	Turns(Her, Step);
	Places(Her);
	const bool bFoot = !IsAboard(), bGrace = !bBeenAboard && SinceBegin < Def->Grace, bSpare = IsSpared();
	if (UDHVitalsComponent* V = bSpare ? UDHVitalsComponent::Of(Her) : nullptr)
	{
		// a shell meant for a machine would end it at once: it hurts, and she has time to run
		V->Spare(DHBattleStep * 3.f, 0.12f);
	}
	if (Volleying > 0.f)
	{
		Volleying = FMath::Max(Volleying - Step, 0.f);
	}
	else if (!bGrace && !bFoot && !bAway && In > 1 && (ToVolley -= Step) <= 0.f)
	{
		ToVolley = Def->Volley * FMath::FRandRange(0.85f, 1.15f);
		Volleying = DHVolleyWait + DHVolleyFire;
		Say(TEXT("Volley"));
	}
	const bool bHold = Volleying > DHVolleyFire, bVolley = Volleying > 0.f && !bHold;
	for (int32 I = 0; I < Men.Num(); ++I)
	{
		FMan& M = Men[I];
		ADHMech* L = M.Live.Get();
		if (!L)
		{
			continue;
		}
		FDHMechTask& T = L->Brain->Task;
		T = FDHMechTask();
		T.bSet = true;
		T.bGuard = !M.bJoined || bAway || L->bArriving;
		// those who are held back watch her; those she has run from stay where they are
		T.Post = M.bJoined ? M.At : PostOf(I);
		T.PostYaw = PostYawOf(I);
		T.Look = At;
		T.Focus = Her;
		T.bPress = M.bPress;
		T.Place = M.Place;
		T.bHold = bHold;
		T.bVolley = bVolley;
		T.Force = Def->Force;
		T.Loose = bGrace || bSpare ? 7.f : bFoot ? 2.f : bVolley ? 1.6f : M.bPress ? 1.f : 1.5f;
	}
	Unstick(Her, Step);
}

void UDHMechBattle::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if ((SinceStep += DeltaSeconds) < DHBattleStep)
	{
		return;
	}
	const float Step = FMath::Min(SinceStep, 1.f);
	SinceStep = 0.f;
	Fetching(Step);
	Command(Step);
}

// ---------------------------------------------------------------------------------------------- the way out
bool UDHMechBattle::IsAboard() const
{
	const ADHMech* M = Cast<ADHMech>(Player());
	return M && !M->IsWrecked();
}

APawn* UDHMechBattle::GetExtraction() const
{
	const UDHDeliverySubsystem* D = UDHDeliverySubsystem::Get(this);
	APawn* P = D && !Fetch.IsNone() ? D->Live(Fetch) : nullptr;
	const ADHMech* M = Cast<ADHMech>(P);
	return M && !M->IsWrecked() ? P : nullptr;
}

bool UDHMechBattle::IsExtractionThere() const
{
	const ADHMech* M = Cast<ADHMech>(GetExtraction());
	return M && !M->bArriving && M->GetCharacterMovement()->IsMovingOnGround();
}

bool UDHMechBattle::SendExtraction(FVector Ground, float Yaw)
{
	UDHDeliverySubsystem* D = UDHDeliverySubsystem::Get(this);
	const UDHMechProgress* Mine = UDHMechProgress::Get(this);
	if (!D || !Mine)
	{
		return false;
	}
	FetchAt = Ground;
	FetchYaw = Yaw;
	FetchLeft = 0.f;
	if (IsAboard())
	{
		return true;		// she has what she needs
	}
	// the one she had out last, else one that is whole, else any
	FName Best;
	int32 Worth = -1;
	for (const FDHMachineRecord& R : Mine->Now().Machines)
	{
		const FDHMachineDef* Of = FDHCatalogue::Get().Machine(R.Id);
		if (Of && Of->Kind == EDHMachineKind::Mech)
		{
			const int32 W = (R.Id == Fetch ? 8 : 0) + (D->Live(R.Id) ? 4 : 0) + (R.Repair <= 0.f ? 2 : 0) + (Of->bStart ? 1 : 0);
			if (W > Worth)
			{
				Worth = W;
				Best = R.Id;
			}
		}
	}
	if (Best.IsNone() || !D->Send(Best, Ground, Yaw))
	{
		UE_LOG(LogDHBattle, Error, TEXT("No machine could be sent for her (%s)"), *Best.ToString());
		return false;
	}
	Fetch = Best;
	return true;
}

void UDHMechBattle::Fetching(float Step)
{
	APawn* Her = Player();
	if (Fetch.IsNone() || !Her || State == EDHBattle::Won || State == EDHBattle::Lost)
	{
		return;
	}
	Landed = !IsAboard() && IsExtractionThere() ? Landed + Step : 0.f;
	if (IsAboard() || GetExtraction())
	{
		FetchLeft = 0.f;
		return;
	}
	const bool bFight = State == EDHBattle::Fight;
	if (FetchLeft <= 0.f)
	{
		FetchLeft = !bFight ? 6.f : Def->Spare * (Lost > 0 ? 2.f : 1.f);
		Lost += bFight ? 1 : 0;
		if (bFight)
		{
			Say(TEXT("Spare"));
		}
	}
	if ((FetchLeft -= Step) > 0.f)
	{
		return;
	}
	FVector To = FetchAt;
	const UDHDeliverySubsystem* D = UDHDeliverySubsystem::Get(this);
	const FDHMachineDef* Of = FDHCatalogue::Get().Machine(Fetch);
	if (bFight && D && Of)
	{
		// close to where she is now, on the side away from them
		const double Back = (Her->GetActorLocation() - Middle).Rotation().Yaw;
		bool bFound = false;
		for (const double Out : {2000.0, 3000.0, 4500.0, 7000.0})
		{
			for (int32 I = 0; I < 12 && !bFound; ++I)
			{
				const double Yaw = Back + (I % 2 ? 1 : -1) * ((I + 1) / 2) * 30.0;
				bFound = D->IsOpenGround(Her->GetActorLocation() + FRotator(0, Yaw, 0).Vector() * Out, Of->Radius, Of->Height, To, 0.45f);
			}
		}
		To = bFound ? To : FetchAt;
	}
	const FVector Kept = FetchAt;
	SendExtraction(To, FetchYaw);
	FetchAt = Kept;		// a new beginning is where it was
}

FString UDHMechBattle::Report() const
{
	FString S = FString::Printf(TEXT("%s, wave %d, %d of %d stand, aboard %d, fetch %s there %d in %.1f s, volley in %.1f s (%.1f)"), *StaticEnum<EDHBattle>()->GetNameStringByValue(static_cast<int64>(State)), Wave,
		CountStanding(), Men.Num(), IsAboard() ? 1 : 0, *Fetch.ToString(), IsExtractionThere() ? 1 : 0, FetchLeft, ToVolley, Volleying);
	const APawn* Her = Player();
	for (int32 I = 0; I < Men.Num(); ++I)
	{
		const FMan& M = Men[I];
		const ADHMech* L = M.Live.Get();
		S += FString::Printf(TEXT(" | %d %s %s%s%s %.2f %s %.0f m"), I, *Def->Units[I].Machine.ToString(), M.bFallen ? TEXT("fallen") : L ? TEXT("there") : TEXT("far"), M.bJoined ? TEXT(" joined") : TEXT(""), M.bPress ? TEXT(" press") : TEXT(""),
			M.Share, L ? *L->Brain->Mood() : TEXT("-"), Her ? FVector::Dist2D(M.At, Her->GetActorLocation()) / 100.0 : 0.0);
	}
	return S;
}

#undef LOCTEXT_NAMESPACE
