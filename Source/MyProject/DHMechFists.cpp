#include "DHMechFists.h"

#include "DHMechExecution.h"

#include "DHBlast.h"
#include "DHMech.h"
#include "DHVehicleAnimInstance.h"
#include "Dom/JsonObject.h"
#include "HAL/IConsoleManager.h"
#include "JsonObjectConverter.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

DEFINE_LOG_CATEGORY_STATIC(LogDHDuel, Log, All);

int32 FDHDuelData::Serial = 0;

// ---------------------------------------------------------------------------------------------- the file
namespace
{
	TUniquePtr<FDHDuelData> DHDuelAll;

	FVector DHTriple(const TArray<TSharedPtr<FJsonValue>>& A, int32 From)
	{
		return FVector(A.IsValidIndex(From) ? A[From]->AsNumber() : 0., A.IsValidIndex(From + 1) ? A[From + 1]->AsNumber() : 0., A.IsValidIndex(From + 2) ? A[From + 2]->AsNumber() : 0.);
	}

	FName DHNameOf(const FJsonObject& O, const TCHAR* Field)
	{
		FString S;
		return O.TryGetStringField(Field, S) ? FName(*S) : NAME_None;
	}

	int32 DHChannel(FDHDuelBook& B, const FName Name)
	{
		return B.Channels.AddUnique(Name);
	}

	void DHReadMove(FDHDuelBook& B, const FName Name, const FJsonObject& O)
	{
		FDHDuelMove M;
		M.Name = Name;
		const auto Num = [&O](const TCHAR* F, float& Into) { double V; if (O.TryGetNumberField(F, V)) { Into = V; } };
		Num(TEXT("Seconds"), M.Seconds);
		Num(TEXT("Damage"), M.Damage);
		Num(TEXT("Push"), M.Push);
		Num(TEXT("Lunge"), M.Lunge);
		Num(TEXT("LungeTime"), M.LungeTime);
		Num(TEXT("Next"), M.Next);
		Num(TEXT("Heat"), M.Heat);
		const TArray<TSharedPtr<FJsonValue>>* Hit;
		if (O.TryGetArrayField(TEXT("Hit"), Hit) && Hit->Num() == 2)
		{
			M.From = (*Hit)[0]->AsNumber();
			M.To = (*Hit)[1]->AsNumber();
		}
		Num(TEXT("Setup"), M.Setup);
		Num(TEXT("Kill"), M.Kill);
		Num(TEXT("Turned"), M.Turned);
		Num(TEXT("Yank"), M.Yank);
		Num(TEXT("Depth"), M.Depth);
		if (const FName Bite = DHNameOf(O, TEXT("Bite")); !Bite.IsNone())
		{
			M.Bite = Bite;
		}
		const TArray<TSharedPtr<FJsonValue>>* List;
		if (O.TryGetArrayField(TEXT("Drive"), List))
		{
			M.Drive = DHTriple(*List, 0);
		}
		if (O.TryGetArrayField(TEXT("Stretch"), List) && List->Num() == 2)
		{
			M.Stretch[0] = (*List)[0]->AsNumber();
			M.Stretch[1] = (*List)[1]->AsNumber();
		}
		if (O.TryGetArrayField(TEXT("High"), List) && List->Num() == 2)
		{
			M.High[0] = (*List)[0]->AsNumber();
			M.High[1] = (*List)[1]->AsNumber();
		}
		if (O.TryGetArrayField(TEXT("Keys"), List))
		{
			for (const TSharedPtr<FJsonValue>& V : *List)
			{
				M.Keys.Add(V->AsNumber());
			}
		}
		M.SetupLimb = DHNameOf(O, TEXT("SetupLimb"));
		Num(TEXT("View"), M.View);
		O.TryGetBoolField(TEXT("Heavy"), M.bHeavy);
		O.TryGetBoolField(TEXT("Ground"), M.bGround);
		M.Limb = DHNameOf(O, TEXT("Limb"));
		M.Heel = DHNameOf(O, TEXT("Heel"));
		M.Point = DHNameOf(O, TEXT("Point"));
		const FName Way = DHNameOf(O, TEXT("Way"));
		M.Way = Way == TEXT("Left") ? EDHBlowWay::Left : Way == TEXT("Over") ? EDHBlowWay::Over : Way == TEXT("Up") ? EDHBlowWay::Up : Way == TEXT("Thrust") ? EDHBlowWay::Thrust : EDHBlowWay::Right;
		const TSharedPtr<FJsonObject>* Tracks;
		if (O.TryGetObjectField(TEXT("Tracks"), Tracks))
		{
			for (const auto& P : (*Tracks)->Values)
			{
				FDHDuelMove::FTrack K;
				K.Channel = DHChannel(B, FName(FString(P.Key)));
				for (const TSharedPtr<FJsonValue>& V : P.Value->AsArray())
				{
					const TArray<TSharedPtr<FJsonValue>>& Row = V->AsArray();
					K.T.Add(Row.IsEmpty() ? 0.f : Row[0]->AsNumber());
					K.V.Add(DHTriple(Row, 1));
				}
				if (!K.T.IsEmpty())
				{
					M.Tracks.Add(MoveTemp(K));
				}
			}
		}
		B.Moves.Add(Name, MoveTemp(M));
	}
}

void FDHDuelData::Read()
{
	const FString Path = FPaths::ProjectContentDir() / TEXT("DragonsHeaven/Data/mechduel.json");
	FString Text;
	TSharedPtr<FJsonObject> Root;
	if (!DHDuelAll)
	{
		DHDuelAll = MakeUnique<FDHDuelData>();
		Serial = 1;
	}
	if (!FFileHelper::LoadFileToString(Text, *Path) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root)
	{
		UE_LOG(LogDHDuel, Error, TEXT("mechduel.json cannot be read; what was there before stays"));
		return;
	}
	TUniquePtr<FDHDuelData> D = MakeUnique<FDHDuelData>();
	const TSharedPtr<FJsonObject>* Part;
	if (Root->TryGetObjectField(TEXT("Rules"), Part))
	{
		FJsonObjectConverter::JsonObjectToUStruct(Part->ToSharedRef(), &D->Rules);
	}
	if (Root->TryGetObjectField(TEXT("Mechs"), Part))
	{
		for (const auto& P : (*Part)->Values)
		{
			FDHDuelKind K;
			FJsonObjectConverter::JsonObjectToUStruct(P.Value->AsObject().ToSharedRef(), &K);
			D->Kinds.Add(FName(FString(P.Key)), K);
		}
	}
	if (Root->TryGetObjectField(TEXT("Books"), Part))
	{
		for (const auto& P : (*Part)->Values)
		{
			const TSharedPtr<FJsonObject> O = P.Value->AsObject();
			const TSharedPtr<FDHDuelBook> B = MakeShared<FDHDuelBook>();
			DHChannel(*B, TEXT("hip"));
			DHChannel(*B, TEXT("lean"));
			DHChannel(*B, TEXT("chest"));
			const TArray<TSharedPtr<FJsonValue>>* Rows;
			if (O->TryGetArrayField(TEXT("Trunk"), Rows))
			{
				for (const TSharedPtr<FJsonValue>& V : *Rows)
				{
					B->Trunk.Add(FName(*V->AsString()));
				}
			}
			if (O->TryGetArrayField(TEXT("Chain"), Rows))
			{
				for (const TSharedPtr<FJsonValue>& V : *Rows)
				{
					B->Chain.Add(FName(*V->AsString()));
				}
			}
			if (O->TryGetArrayField(TEXT("Limbs"), Rows))
			{
				for (const TSharedPtr<FJsonValue>& V : *Rows)
				{
					const FJsonObject& L = *V->AsObject();
					FDHDuelLimb X;
					X.Name = DHNameOf(L, TEXT("Name"));
					X.Upper = DHNameOf(L, TEXT("Upper"));
					X.Lower = DHNameOf(L, TEXT("Lower"));
					X.Hand = DHNameOf(L, TEXT("Hand"));
					X.Grip = DHNameOf(L, TEXT("Grip"));
					X.Grip = X.Grip.IsNone() ? X.Hand : X.Grip;
					double Side = 1.;
					L.TryGetNumberField(TEXT("Side"), Side);
					X.Side = Side;
					const TArray<TSharedPtr<FJsonValue>>* At;
					if (L.TryGetArrayField(TEXT("Knuckle"), At))
					{
						X.Knuckle = DHTriple(*At, 0);
						X.bKnuckle = true;
					}
					X.Wrist = DHChannel(*B, X.Name);
					X.Pole = DHChannel(*B, FName(*(X.Name.ToString() + TEXT(".pole"))));
					X.Turn = DHChannel(*B, FName(*(X.Name.ToString() + TEXT(".turn"))));
					X.Point = DHChannel(*B, FName(*(X.Name.ToString() + TEXT(".point"))));
					B->Limbs.Add(X);
				}
			}
			const TSharedPtr<FJsonObject>* Moves;
			if (O->TryGetObjectField(TEXT("Moves"), Moves))
			{
				for (const auto& M : (*Moves)->Values)
				{
					DHReadMove(*B, FName(FString(M.Key)), *M.Value->AsObject());
				}
			}
			for (const FName& N : B->Chain)
			{
				if (!B->Find(N))
				{
					UE_LOG(LogDHDuel, Error, TEXT("mechduel.json: %s chains to %s, which is not there"), *FString(P.Key), *N.ToString());
				}
			}
			D->Books.Add(FName(FString(P.Key)), B);
		}
	}
	if (Root->TryGetObjectField(TEXT("Points"), Part))
	{
		for (const auto& P : (*Part)->Values)
		{
			TMap<FName, TArray<FDHHullPoint>>& Mine = D->Points.Add(FName(FString(P.Key)));
			for (const auto& Q : P.Value->AsObject()->Values)
			{
				TArray<FDHHullPoint>& Out = Mine.Add(FName(FString(Q.Key)));
				for (const TSharedPtr<FJsonValue>& V : Q.Value->AsArray())
				{
					const TArray<TSharedPtr<FJsonValue>>& Row = V->AsArray();
					Out.Add({FName(*Row[0]->AsString()), DHTriple(Row, 1)});
				}
			}
		}
	}
	*DHDuelAll = MoveTemp(*D);
	++Serial;
	UE_LOG(LogDHDuel, Display, TEXT("mechduel.json: %d machines, %d books"), DHDuelAll->Kinds.Num(), DHDuelAll->Books.Num());
}

const FDHDuelData& FDHDuelData::Get()
{
	if (!DHDuelAll)
	{
		Read();
	}
	return *DHDuelAll;
}

static FAutoConsoleCommand DHDuelReload(TEXT("dh.DuelReload"), TEXT("Reads mechduel.json again"), FConsoleCommandDelegate::CreateStatic(&FDHDuelData::Read));

FVector FDHDuelMove::FTrack::At(float X) const
{
	const int32 N = T.Num();
	if (N == 1 || X <= T[0])
	{
		return V[0];
	}
	if (X >= T[N - 1])
	{
		return V[N - 1];
	}
	int32 i = 0;
	while (i < N - 2 && X > T[i + 1])
	{
		++i;
	}
	// through the keys without swinging past them: where the way turns round, it stands still for a moment
	const auto Slope = [this](int32 k, int32 c) { return (V[k + 1][c] - V[k][c]) / FMath::Max(T[k + 1] - T[k], 1.e-4f); };
	const auto Tangent = [&](int32 k, int32 c)
	{
		if (k == 0 || k == N - 1)
		{
			return 0.;
		}
		const double a = Slope(k - 1, c), b = Slope(k, c);
		return a * b <= 0. ? 0. : 2. * a * b / (a + b);
	};
	const double H = FMath::Max(T[i + 1] - T[i], 1.e-4f), s = (X - T[i]) / H, s2 = s * s, s3 = s2 * s;
	FVector Out;
	for (int32 c = 0; c < 3; ++c)
	{
		Out[c] = (2. * s3 - 3. * s2 + 1.) * V[i][c] + (s3 - 2. * s2 + s) * H * Tangent(i, c) + (3. * s2 - 2. * s3) * V[i + 1][c] + (s3 - s2) * H * Tangent(i + 1, c);
	}
	return Out;
}

// ---------------------------------------------------------------------------------------------- the weapon
UDHMechFists::UDHMechFists()
{
	Magazine = 1;
	Interval = 0.f;
	Moves = 1;
}

const FDHDuelBook* UDHMechFists::Pages() const
{
	const TSharedPtr<FDHDuelBook>* B = FDHDuelData::Get().Books.Find(Book);
	return B ? B->Get() : nullptr;
}

const FDHDuelMove* UDHMechFists::Doing2() const
{
	const FDHDuelBook* B = Pages();
	return B && !Do.IsNone() ? B->Find(Do) : nullptr;
}

bool UDHMechFists::HasStances() const
{
	const FDHDuelBook* B = Pages();
	return B && B->Find(TEXT("guard"));
}

bool UDHMechFists::Covers() const
{
	return Do == TEXT("guard") && Seconds > 0.07f;
}

bool UDHMechFists::IsStriking() const
{
	const FDHDuelMove* M = Doing2();
	return M && M->IsBlow() && T < 1.f;
}

bool UDHMechFists::Now(FDHBlow& Out) const
{
	const FDHDuelMove* M = Doing2();
	if (bCharging)
	{
		// drawn back: it can be seen, and the soonest it can come
		const FDHDuelMove* H = Pages() ? Pages()->Find(TEXT("heavy")) : nullptr;
		if (!H || HeldFor < 0.3f)
		{
			return false;
		}
		Out.Way = H->Way;
		Out.bHeavy = true;
		Out.Charge = Charge;
		Out.Damage = H->Damage;
		Out.Push = H->Push;
		Out.Due = 0.2f + H->From * H->Seconds;
		Out.Left = Out.Due + 0.2f;
		Out.Serial = Count + 1;
		return true;
	}
	if (!M || !M->IsBlow() || T > M->To)
	{
		return false;
	}
	const FDHDuelRules& R = UDHMechDuel::Rules();
	const float Power = Mech && Mech->Duel ? Mech->Duel->Kind().Power : 1.f;
	Out.Way = M->Way;
	Out.bHeavy = M->bHeavy;
	Out.bBlade = false;
	Out.Charge = M->bHeavy ? Charge : 0.f;
	Out.Damage = M->Damage * Power * (M->bHeavy ? FMath::Lerp(R.HeavyLeast, R.HeavyMost, Charge) : 1.f);
	Out.Push = M->Push * (M->bHeavy ? 1.f + 0.6f * Charge : 1.f);
	Out.Due = (M->From - T) * Length;
	Out.Left = (M->To - T) * Length;
	Out.Serial = Count;
	return true;
}

void UDHMechFists::Go(FName Move, float Blend, float InSeconds)
{
	Before = Shown;
	BlendFor = FMath::Max(Blend, 0.01f);
	Seconds = 0.f;
	T = 0.f;
	Do = Move;
	const FDHDuelMove* M = Doing2();
	const float Speed = Mech && Mech->Duel ? Mech->Duel->Kind().Speed : 1.f;
	Length = InSeconds > 0.f ? InSeconds : M ? M->Seconds / FMath::Max(M->IsBlow() ? Speed : 1.f, 0.2f) : 1.f;
	bLanded = false;
}

void UDHMechFists::Show(FName Move, float At01)
{
	Shows = Move;
	ShowsAt = FMath::Clamp(At01, 0.f, 1.f);
	if (!Move.IsNone())
	{
		Do = Move;
	}
	else
	{
		Go(NAME_None, 0.2f);
	}
}

void UDHMechFists::Stance(EDHDuel State, float InSeconds)
{
	static const FName Names[] = {NAME_None, TEXT("guard"), TEXT("parry"), TEXT("missed"), TEXT("deflected"), TEXT("flinch"), TEXT("broken"), TEXT("clash"), TEXT("won"), TEXT("lost"), TEXT("parted"), TEXT("execute"), TEXT("ended")};
	FName N = Names[static_cast<int32>(State)];
	if (State == EDHDuel::Doomed && !(Pages() && Pages()->Find(N)))
	{
		N = TEXT("broken");
	}
	bCharging = bQueue = false;
	HeldFor = 0.f;
	if (N.IsNone())
	{
		if (bStance)
		{
			Go(NAME_None, 0.28f);
		}
		bStance = false;
		return;
	}
	bStance = true;
	Step = 0;
	const FDHDuelBook* B = Pages();
	const float Blend = State == EDHDuel::Guard ? 0.13f : State == EDHDuel::Parry ? 0.06f : State == EDHDuel::Clash ? 0.07f : State == EDHDuel::Missed ? 0.18f : State == EDHDuel::Kill ? 0.12f : 0.09f;
	Go(B && B->Find(N) ? N : NAME_None, Blend, InSeconds);
}

bool UDHMechFists::Ends(float InCharge, FDHEnding& Out) const
{
	const FDHDuelBook* B = Pages();
	const FDHDuelMove *X = B ? B->Find(TEXT("execute")) : nullptr, *F = B ? B->Find(TEXT("finish")) : nullptr;
	if (!X || !F || !Mech || !Mech->Duel || X->Setup <= 0.f || X->Turned <= X->Setup || X->Kill <= X->Turned || X->Yank <= X->Kill)
	{
		return false;
	}
	const FDHDuelRules& R = UDHMechDuel::Rules();
	Out.Seconds = X->Seconds;
	Out.One = X->Setup;
	Out.Turned = X->Turned;
	Out.Two = X->Kill;
	Out.Three = X->Yank;
	Out.Page = Book;
	Out.Damage = F->Damage * Mech->Duel->Kind().Power * FMath::Lerp(R.HeavyLeast, R.HeavyMost, InCharge);
	const FName Hand = X->SetupLimb.IsNone() ? X->Limb : X->SetupLimb;
	const FDHDuelLimb* L = B->Limbs.FindByPredicate([Hand](const FDHDuelLimb& Y) { return Y.Name == Hand; });
	Out.Side = L ? L->Side : 1.f;
	const FDHDuelLimb* K = B->Limbs.FindByPredicate([X](const FDHDuelLimb& Y) { return Y.Name == X->Limb; });
	Out.View = X->View != 0.f ? X->View : K ? K->Side : 1.f;
	const UDHVehicleAnimInstance* A = Mech->Anim();
	const auto Begins = [A](const FDHDuelLimb* Y, float Stretched, FVector& From, float& Reaches)
	{
		if (A && Y)
		{
			From = A->RestOf(Y->Upper).GetLocation();
			const FVector E = A->RestOf(Y->Lower).GetLocation(), W = A->RestOf(Y->Hand).GetLocation();
			Reaches = ((E - From).Size() + (W - E).Size()) * Stretched + (Y->bKnuckle ? (Y->Knuckle - W).Size() * 0.85 : 0.);
		}
	};
	Begins(L, X->Stretch[0], Out.HandAt, Out.HandLong);
	Begins(K, X->Stretch[1], Out.ToolAt, Out.ToolLong);
	// as it leans by then
	const auto Leans = [&](FVector& P, float When)
	{
		FVector V[3] = {FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector};
		for (const FDHDuelMove::FTrack& Y : X->Tracks)
		{
			if (Y.Channel < 3)
			{
				V[Y.Channel] = Y.At(When);
			}
		}
		P = FDHExecution::Posed(Mech, B->Trunk.IsEmpty() ? NAME_None : B->Trunk[B->Trunk.Num() / 2], P, V[0], V[1], V[2]);
	};
	Leans(Out.HandAt, X->Setup);
	Leans(Out.ToolAt, X->Kill);
	return true;
}

int32 UDHMechFists::Bound() const
{
	const FDHDuelMove* M = Doing2();
	return !M || !M->IsBlow() ? 0 : M->bHeavy ? 2 : T > M->To || (bLanded && T > (M->From + M->To) * 0.5f) ? 1 : 3;
}

void UDHMechFists::Loose()
{
	bQueue = false;
	Step = 0;
	Rest = 0.f;
	Go(NAME_None, 0.16f);
}

void UDHMechFists::Strike(bool bChain)
{
	const FDHDuelBook* B = Pages();
	if (!B || B->Chain.IsEmpty() || !Mech)
	{
		return;
	}
	const bool bHeavy = bCharging;
	bCharging = false;
	if (Mech->Duel->Execute(bHeavy ? Charge : -1.f))
	{
		return;
	}
	Step = bHeavy ? 0 : bChain ? (Step + 1) % B->Chain.Num() : 0;
	FName N = bHeavy ? FName(TEXT("heavy")) : B->Chain[Step];
	if (bHeavy && Charge > UDHMechDuel::Rules().FinishCharge && B->Find(TEXT("finish")) && Mech->Duel->GetFoe() && Mech->Duel->GetFoe()->Duel->IsOpen())
	{
		N = TEXT("finish");		// somebody who cannot answer gets the great one
		Mech->Duel->Finishing();
	}
	Go(N, bHeavy ? 0.08f : 0.14f);
	const FDHDuelMove* M = Doing2();
	if (!M)
	{
		return;
	}
	bThrown = bQueue = false;
	Cut.Reset();
	bGround = false;
	++Count;
	Since = 0.f;
	Mech->AddHeat(M->Heat);
	const float Low = 1.08f - 0.16f * Mech->Heft;
	FDHStock::Play(this, FDHStock::Sound(TEXT("SW_DH_FistSwing")) ? TEXT("SW_DH_FistSwing") : bHeavy ? TEXT("SW_DH_SwingHeavy") : TEXT("SW_DH_Swing"), Mech->GetActorLocation(), bHeavy ? 1.f : 0.8f, Low + 0.08f * FMath::FRandRange(-1.f, 1.f), 12000.f);
}

void UDHMechFists::Advance(float DeltaTime, bool bTrigger)
{
	if (!Mech || !Mech->Duel)
	{
		return;
	}
	const FDHDuelBook* B = Pages();
	Since += DeltaTime;
	if (!Shows.IsNone())
	{
		Do = Shows;
		T = ShowsAt;
		Shown = Sample(Doing2(), T);
		return;
	}
	UDHMechDuel* Duel = Mech->Duel;
	const FDHDuelRules& R = UDHMechDuel::Rules();
	Rest = FMath::Max(Rest - DeltaTime, 0.f);
	bool bOther = false;
	for (const UDHMechWeapon* X : Mech->Weapons)
	{
		const UDHMechMelee* Y = Cast<UDHMechMelee>(X);
		bOther |= Y && Y != this && Y->Busy();
	}
	const bool bMay = B && Mech->IsAble() && Duel->MayStrike() && !Duel->IsGuarding() && !bOther;
	const bool bPlayer = Mech->IsPlayerControlled(), bPress = bTrigger && !bHeld;
	bHeld = bTrigger;
	Seconds += DeltaTime;

	// ---- what the hand on the trigger, or the brain, asks for
	const FDHDuelMove* M = Doing2();
	const bool bStrikes = M && M->IsBlow();
	if (bMay && bPlayer)
	{
		if (bStrikes)
		{
			bQueue |= bPress && T > 0.25f;
		}
		else if (bPress && !bCharging && !Duel->Execute(-1.f) && Rest <= 0.f)
		{
			bCharging = true;
			HeldFor = Charge = 0.f;
			Go(B->Find(TEXT("charge")) ? FName(TEXT("charge")) : NAME_None, 0.24f, R.ChargeTime);
		}
	}
	else if (bMay && bTrigger && !bStrikes && !bCharging && Rest <= 0.f)
	{
		UDHMechDuel::FWish& W = Duel->Wish;
		if (W.bHeavy)
		{
			bCharging = true;
			HeldFor = Charge = 0.f;
			Go(B->Find(TEXT("charge")) ? FName(TEXT("charge")) : NAME_None, 0.24f, R.ChargeTime);
		}
		else
		{
			// against people and tanks nobody has thought about it: one blow
			W.Blows = FMath::Max(W.Blows - 1, 0);
			Strike(false);
		}
	}
	if (bCharging && !bMay)
	{
		bCharging = false;
		if (!bStance)
		{
			Go(NAME_None, 0.25f);
		}
	}
	if (bCharging)
	{
		const float Was = HeldFor;
		HeldFor += DeltaTime;
		Charge = FMath::Clamp((HeldFor - R.ChargeLeast) / FMath::Max(R.ChargeTime - R.ChargeLeast, 0.1f), 0.f, 1.f);
		if (Was < R.ChargeLeast && HeldFor >= R.ChargeLeast)
		{
			FDHStock::Play(this, FDHStock::Sound(TEXT("SW_DH_MechCharge")) ? TEXT("SW_DH_MechCharge") : TEXT("SW_DH_Brace"), Mech->GetActorLocation(), 0.9f, 1.05f - 0.12f * Mech->Heft, 12000.f);
		}
		const float Until = bPlayer ? R.ChargeMost : FMath::Min(Duel->Wish.Hold, R.ChargeMost);
		if (HeldFor >= Until || (bPlayer && !bTrigger))
		{
			if (HeldFor < R.ChargeLeast)
			{
				bCharging = false;		// only a tap: a quick blow from where the arm already is
			}
			Duel->Wish.bHeavy = false;
			Strike(false);
		}
	}

	// ---- the blow runs
	M = Doing2();
	if (Stop > 0.f)
	{
		Stop -= DeltaTime;
	}
	else if (M)
	{
		const float Was = T;
		T += DeltaTime / FMath::Max(Length, 0.05f);
		if (M->IsBlow())
		{
			if (!bThrown && T >= M->From - 0.30f / FMath::Max(Length, 0.1f))
			{
				bThrown = true;
				const float Gap = Duel->GetFoe() ? Duel->Gap() : 9999.f;
				if (Gap > Duel->Kind().Room)
				{
					Mech->Lunge(Duel->Front(), Duel->Stride(M->Lunge * (M->bHeavy ? 1.f + 0.4f * Charge : 1.f), M->LungeTime), M->LungeTime);
				}
			}
			if (T >= M->From && Was <= M->To)
			{
				FDHBlow Now2;
				Now(Now2);
				const float Power = Duel->Kind().Power;
				Damage = M->Damage * Power * (M->bHeavy ? FMath::Lerp(R.HeavyLeast, R.HeavyMost, Charge) : 1.f);
				Push = M->Push;
				Sweep();
				M = Doing2();		// it may have been turned aside
				if (M && M->bGround && !bGround && T >= (M->From + M->To) * 0.5f)
				{
					bGround = true;
					if (UDHBlastSubsystem* S = UDHBlastSubsystem::Get(this))
					{
						S->Burst(EDHBlastTier::Slam, Mech->GetActorLocation() - FVector(0, 0, Mech->GetSimpleCollisionHalfHeight()) + Duel->Front() * (Mech->GetSimpleCollisionRadius() + Reach * 0.55f), FVector::UpVector, Mech);
					}
				}
			}
			if (M && M->IsBlow() && bQueue && T > M->To && T < 1.f && bMay && Duel->MayExecute())
			{
				Strike(true);			// pressed again while the blow that opened him still swings out: that is the end of him
				M = Doing2();
			}
			else if (M && M->IsBlow() && T >= M->Next && T < 1.f && bMay)
			{
				if (bQueue || (!bPlayer && Duel->Wish.Blows > 0))
				{
					Duel->Wish.Blows = FMath::Max(Duel->Wish.Blows - 1, 0);
					Strike(true);
					M = Doing2();
				}
			}
		}
		if (T >= 1.f && !bStance && !bCharging && M)
		{
			// a blow into the air costs a moment more
			Rest = M->IsBlow() ? (bLanded ? 0.10f : 0.28f) / FMath::Max(Duel->Kind().Recovery, 0.2f) : 0.f;
			Go(NAME_None, 0.30f);
			Step = 0;
		}
		T = FMath::Min(T, 1.f);
	}

	// ---- and what of it can be seen
	float X = T;
	if (Do == TEXT("clash"))
	{
		X = 0.5f + 0.5f * Duel->GetBalance();		// not a movement in time: from losing to winning
	}
	else if (const FDHExecution* Last = Duel->GetEnding(); Last && Last->IsBy(Duel) && Do == TEXT("execute"))
	{
		X = T = Last->At01();						// both beats wait for the machine to be near enough
	}
	else if (Last && Last->IsHeld() && Do == TEXT("ended"))
	{
		X = T = Last->You01();						// one clock for the two of them
	}
	const FLine Goal = Sample(Doing2(), X);
	const float K = FMath::Clamp(Seconds / BlendFor, 0.f, 1.f);
	Mix(Shown, Before, Goal, K * K * (3.f - 2.f * K));
}

FVector UDHMechFists::Front() const
{
	return Mech && Mech->Duel ? Mech->Duel->Front() : Super::Front();
}

void UDHMechFists::Met(EDHMeet How)
{
	bLanded = true;
	if (How == EDHMeet::Hit || How == EDHMeet::Broken || How == EDHMeet::Blocked)
	{
		const FDHDuelMove* M = Doing2();
		Stop = UDHMechDuel::Rules().HitStop * (M && M->bHeavy ? 1.8f : 1.f);
	}
}

UDHMechFists::FLine UDHMechFists::Sample(const FDHDuelMove* M, float At01) const
{
	FLine L;
	const FDHDuelBook* B = Pages();
	const int32 N = B ? B->Channels.Num() : 0;
	L.V.SetNumZeroed(N);
	L.W.SetNumZeroed(N);
	if (M)
	{
		for (const FDHDuelMove::FTrack& K : M->Tracks)
		{
			if (L.V.IsValidIndex(K.Channel))
			{
				L.V[K.Channel] = K.At(At01);
				L.W[K.Channel] = 1.f;
			}
		}
	}
	return L;
}

void UDHMechFists::Mix(FLine& Out, const FLine& A, const FLine& B, float K)
{
	const int32 N = B.V.Num();
	FLine R;
	R.V.SetNumZeroed(N);
	R.W.SetNumZeroed(N);
	for (int32 i = 0; i < N; ++i)
	{
		const bool bA = A.W.IsValidIndex(i) && A.W[i] > 0.001f, bB = B.W[i] > 0.001f;
		R.V[i] = bA && bB ? FMath::Lerp(A.V[i], B.V[i], K) : bA ? A.V[i] : B.V[i];
		R.W[i] = FMath::Lerp(bA ? A.W[i] : 0.f, B.W[i], K);
	}
	Out = MoveTemp(R);
}

void UDHMechFists::Carry(FVector& Offset, FRotator& Turn) const
{
	// the first three channels are always the same: hips, lean, trunk
	if (Shown.V.Num() > 1)
	{
		Offset += Shown.V[0] * Shown.W[0];
		const FVector L = Shown.V[1] * Shown.W[1];
		Turn += FRotator(L.X, L.Y, L.Z);
	}
}

bool UDHMechFists::Steel(FVector& HeelAt, FVector& PointAt) const
{
	const FDHDuelBook* B = Pages();
	if (!B || B->Limbs.IsEmpty() || !Mech)
	{
		return false;
	}
	const FDHDuelMove* M = Doing2();
	const FDHDuelLimb* L = M && !M->Limb.IsNone() ? B->Limbs.FindByPredicate([M](const FDHDuelLimb& X) { return X.Name == M->Limb; }) : nullptr;
	L = L ? L : &B->Limbs[0];
	const UDHVehicleAnimInstance* A = Mech->Anim();
	if (!A)
	{
		return false;
	}
	const FTransform Here = Mech->GetMesh()->GetComponentTransform();
	HeelAt = Mech->PlaceOf(M && !M->Heel.IsNone() ? M->Heel : L->Lower);
	PointAt = L->bKnuckle ? Here.TransformPosition(A->DeltaOf(L->Grip).TransformPosition(L->Knuckle)) : Mech->PlaceOf(L->Hand);
	return true;
}

void UDHMechFists::Apply(UDHVehicleAnimInstance* A, float DeltaTime)
{
	const FDHDuelBook* B = Pages();
	if (!B || !Mech || Shown.V.Num() != B->Channels.Num())
	{
		return;
	}
	const auto Add = [A](FName Bone, const FRotator& R)
	{
		if (A->HasBone(Bone))
		{
			const FDHBoneMove Was = A->Moves.FindRef(Bone);
			A->SetBoneQuat(Bone, Was.Rotation * R.Quaternion(), Was.Offset);
		}
	};
	// ---- the trunk, shared out over its joints
	const FDHExecution* Last = Mech->Duel && Mech->Duel->Hands == this ? Mech->Duel->GetEnding() : nullptr;
	const FVector Bent = Last && !Last->IsBy(Mech->Duel) ? Last->Trunk() : FVector::ZeroVector;
	if ((Shown.W[2] > 0.001f || !Bent.IsZero()) && !B->Trunk.IsEmpty())
	{
		const FVector C = (Shown.V[2] * Shown.W[2] + Bent) / B->Trunk.Num();
		for (const FName& N : B->Trunk)
		{
			Add(N, FRotator(C.X, C.Y, C.Z));
		}
	}
	// ---- single bones
	for (int32 i = 3; i < B->Channels.Num(); ++i)
	{
		if (Shown.W[i] > 0.001f)
		{
			FString N = B->Channels[i].ToString();
			if (N.RemoveFromStart(TEXT("bone:")))
			{
				const FVector V = Shown.V[i] * Shown.W[i];
				Add(FName(*N), FRotator(V.X, V.Y, V.Z));
			}
		}
	}
	// ---- the arms
	const FTransform Here = Mech->GetMesh()->GetComponentTransform();
	const FQuat Aimed(FVector::UpVector, FMath::DegreesToRadians(Mech->GetTwist()));
	const FDHDuelMove* M = Doing2();
	UDHMechDuel* Duel = Mech->Duel;
	FVector LockAt = FVector::ZeroVector;
	float Locked = 0.f;
	const bool bLocked = Duel && Duel->LockedAt(LockAt, Locked) && Duel->Hands == this;
	// in the last blow hand and weapon each hold on to their own place of the other hull
	const bool bEnds = Last && Last->IsBy(Mech->Duel) && M && M->Kill > 0.f;
	const FName Striker = M ? M->Limb : NAME_None;
	for (const FDHDuelLimb& L : B->Limbs)
	{
		if (!A->HasBone(L.Upper) || !A->HasBone(L.Lower) || !A->HasBone(L.Hand))
		{
			continue;
		}
		const float W = Shown.W[L.Wrist];
		const bool bMine = M && (Striker == L.Name || (Striker.IsNone() && &L == &B->Limbs[0]));
		float Hold = bLocked && bMine && !bEnds ? Locked : 0.f;
		bool bTool = false;
		if (bEnds)
		{
			for (const bool bWeapon : {false, true})
			{
				FVector Held;
				float Much = 0.f;
				if (L.Name == (bWeapon || M->SetupLimb.IsNone() ? M->Limb : M->SetupLimb) && Last->Holds(bWeapon, Held, Much) && Much > Hold)
				{
					Hold = Much;
					LockAt = Held;
					bTool = bWeapon;
				}
			}
		}
		// close to the body it means, the arm goes for it, not past it
		float Seek = 0.f;
		FVector Mark = FVector::ZeroVector;
		if (bMine && M->IsBlow() && Duel && Duel->GetFoe() && Duel->Gap() < Reach + 200.f)
		{
			const float Mid = (M->From + M->To) * 0.5f, Half = FMath::Max((M->To - M->From) * 0.5f + 0.07f, 0.05f);
			Seek = FMath::Clamp(1.f - FMath::Abs(T - Mid) / Half, 0.f, 1.f);
			Seek = Seek * Seek * (3.f - 2.f * Seek) * 0.65f;
		}
		if (W < 0.001f && Hold < 0.001f && Seek < 0.001f)
		{
			continue;
		}
		const FTransform P = A->DeltaOf(A->ParentOf(L.Upper));
		const FVector H = A->RestOf(L.Upper).GetLocation(), K = A->RestOf(L.Lower).GetLocation(), End = A->RestOf(L.Hand).GetLocation();
		const double a = (K - H).Size(), b = (End - K).Size(), Long = a + b;
		const FVector Shoulder = P.TransformPosition(H), WristWas = A->DeltaOf(L.Hand).TransformPosition(End), ElbowWas = A->DeltaOf(L.Lower).TransformPosition(K);
		FVector Goal = FMath::Lerp(WristWas, Shoulder + Aimed.RotateVector(Shown.V[L.Wrist]) * Long, W);
		FVector Pole = (ElbowWas - (Shoulder + WristWas) * 0.5).GetSafeNormal(UE_SMALL_NUMBER, FVector(-0.4, L.Side, -0.4));
		if (Shown.W[L.Pole] > 0.001f)
		{
			Pole = FMath::Lerp(Pole, Aimed.RotateVector(Shown.V[L.Pole]).GetSafeNormal(), Shown.W[L.Pole]).GetSafeNormal(UE_SMALL_NUMBER, Pole);
		}
		const auto Bend = [&](const FVector& Aim, const FVector& Out)
		{
			const FVector To = P.InverseTransformPosition(Aim) - H, Way = To.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
			const double d = FMath::Clamp(To.Size(), FMath::Abs(a - b) + Long * 0.12, Long * 0.995);
			const FVector Q = P.InverseTransformVectorNoScale(Out), Off = (Q - Way * (Q | Way)).GetSafeNormal(UE_SMALL_NUMBER, FVector(0, 0, -1));
			const FVector Rest0 = (End - H).GetSafeNormal();
			FVector Bend0 = (K - H) - Rest0 * ((K - H) | Rest0);
			Bend0 = Bend0.GetSafeNormal(1.e-3, FVector(0, 0, -1));
			const double Along = (a * a + d * d - b * b) / (2.0 * d), Up2 = FMath::Sqrt(FMath::Max(a * a - Along * Along, 0.0));
			const FVector K1 = H + Way * Along + Off * Up2;
			const auto Basis = [](const FVector& X1, const FVector& Y1) { return FRotationMatrix::MakeFromXY(X1, Y1).ToQuat(); };
			const FQuat Up = Basis(K1 - H, Off) * Basis(K - H, Bend0).Inverse(), Low = Basis(H + Way * d - K1, Off) * Basis(End - K, Bend0).Inverse();
			A->SetBoneQuat(L.Upper, Up);
			A->SetBoneQuat(L.Lower, Up.Inverse() * Low);
		};
		Bend(Goal, Pole);
		if (Shown.W[L.Turn] > 0.001f)
		{
			const FVector R = Shown.V[L.Turn] * Shown.W[L.Turn];
			Add(L.Hand, FRotator(R.X, R.Y, R.Z));
		}
		const auto Aim2 = [&]
		{
			const float Share = L.bKnuckle ? Shown.W[L.Point] : 0.f;
			if (Share <= 0.001f)
			{
				return;
			}
			const FQuat Q = A->DeltaOf(L.Hand).GetRotation(), Above = A->DeltaOf(A->ParentOf(L.Hand)).GetRotation();
			const FVector Now2 = Q.RotateVector((L.Knuckle - End).GetSafeNormal()), Drawn = Aimed.RotateVector(Shown.V[L.Point]).GetSafeNormal(UE_SMALL_NUMBER, Now2);
			const FVector To = bTool && Last->IsThrust() ? FMath::Lerp(Drawn, Here.InverseTransformVectorNoScale(Last->Into()), Hold).GetSafeNormal(UE_SMALL_NUMBER, Drawn) : Drawn;
			A->SetBoneQuat(L.Hand, Above.Inverse() * FQuat::Slerp(FQuat::Identity, FQuat::FindBetweenNormals(Now2, To), Share) * Q);
		};
		Aim2();
		if (Hold > 0.001f || Seek > 0.001f)
		{
			// a long thing held across is met near the hand, not at its end
			const FVector Tool = !L.bKnuckle ? End : Hold > 0.001f && !bEnds && Shown.W[L.Point] > 0.5f ? FMath::Lerp(End, L.Knuckle, 0.3) : L.Knuckle;
			if (Hold <= 0.001f)
			{
				// the nearest of the enemy's hull at the height the fist comes in
				const ADHMech* E = Duel->GetFoe();
				const FVector Mid = Here.InverseTransformPosition(E->GetActorLocation()), Fist = A->DeltaOf(L.Grip).TransformPosition(Tool);
				const FVector Off2 = FVector(Fist.X - Mid.X, Fist.Y - Mid.Y, 0.);
				Mark = FVector(Mid.X, Mid.Y, FMath::Clamp(Fist.Z, Mid.Z - E->GetSimpleCollisionHalfHeight() * 0.35, Mid.Z + E->GetSimpleCollisionHalfHeight() * 0.85)) + Off2.GetSafeNormal() * E->GetSimpleCollisionRadius() * 0.7;
				Mark = Fist + (Mark - Fist).GetClampedToMaxSize(Long * 0.5);
			}
			else
			{
				Mark = Here.InverseTransformPosition(LockAt);
			}
			const float Much = FMath::Max(Hold, Seek);
			for (int32 i = 0; i < 3; ++i)
			{
				const FVector Fist = A->DeltaOf(L.Grip).TransformPosition(Tool);
				Goal += (Mark - Fist) * (i == 0 ? Much : Hold > 0.f ? Much : 0.f);
				Bend(Goal, Pole);
				Aim2();
				if (Hold <= 0.f)
				{
					break;
				}
			}
			if (bEnds && Hold > 0.15f)
			{
				// the whole machine comes as much nearer as the arm is too short, or gives way
				const FVector Fist = A->DeltaOf(L.Grip).TransformPosition(Tool);
				const float Miss = (Mark - Fist).Size();
				FDHExecution* Pair = Mech->Duel->Ending.Get();
				Pair->Short(bTool, (Goal + (Mark - Fist) * (1.f - Hold) - Shoulder).Size() - Long * Last->Stretch(bTool), DeltaTime * (1.f + Hold));
				float& Gap = Pair->Gaps[bTool ? 1 : 0];
				if (Hold > 0.98f && Miss > Gap)
				{
					Gap = Miss;
					Pair->GapsAt[bTool ? 1 : 0] = Pair->At01();
				}
			}
		}
	}
}

float UDHMechFists::Snap() const
{
	const FDHDuelMove* M = Doing2();
	if (M && M->Kill > 0.f)
	{
		// the ram goes out as the fist is home, and stays in until the arm draws back
		return FMath::Clamp((T - M->Kill + 0.012f) / 0.022f, 0.f, 1.f) * FMath::Clamp((M->Yank + 0.05f - T) / 0.05f, 0.f, 1.f);
	}
	if (!M || !M->IsBlow() || T < M->From)
	{
		return 0.f;
	}
	const float Mid = (M->From + M->To) * 0.5f;
	return T < Mid ? (T - M->From) / FMath::Max(Mid - M->From, 0.01f) : T < M->To ? 1.f : FMath::Max(1.f - (T - M->To) / 0.25f, 0.f);
}
