#include "DHDeckMap.h"

#include "DHAvocet.h"
#include "DHLock.h"
#include "DHLoot.h"
#include "DHProgress.h"
#include "DHStory.h"
#include "DHVents.h"

#include "Algo/Reverse.h"
#include "Components/SceneComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "JsonObjectConverter.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

#define LOCTEXT_NAMESPACE "DHDeckMap"

namespace DHDeckRead
{
	using FObj = TSharedPtr<FJsonObject>;

	static TArray<double> Numbers(const FObj& O, const TCHAR* Key)
	{
		TArray<double> N;
		const TArray<TSharedPtr<FJsonValue>>* A;
		if (O->TryGetArrayField(Key, A))
		{
			for (const TSharedPtr<FJsonValue>& V : *A)
			{
				N.Add(V->AsNumber());
			}
		}
		return N;
	}
	static FName Name(const FObj& O, const TCHAR* Key)
	{
		FString S;
		return O->TryGetStringField(Key, S) && !S.IsEmpty() ? FName(*S) : NAME_None;
	}
	static FVector2D Flat(const TArray<double>& N) { return N.Num() > 1 ? FVector2D(N[0], N[1]) : FVector2D::ZeroVector; }
	static FBox2D Box(const TArray<double>& N) { return N.Num() > 3 ? FBox2D(FVector2D(N[0], N[1]), FVector2D(N[2], N[3])) : FBox2D(ForceInit); }
	static void Each(const FObj& O, const TCHAR* Key, TFunctionRef<void(const FObj&)> Do)
	{
		const TArray<TSharedPtr<FJsonValue>>* A;
		if (O->TryGetArrayField(Key, A))
		{
			for (const TSharedPtr<FJsonValue>& V : *A)
			{
				const FObj* P;
				if (V->TryGetObject(P))
				{
					Do(*P);
				}
			}
		}
	}
	static FDHDeckLock LockOf(const FObj& O, const TMap<FName, FText>& Keys)
	{
		FDHDeckLock N;
		const FObj* L;
		if (O->TryGetObjectField(TEXT("lock"), L))
		{
			N.Id = Name(*L, TEXT("id"));
			N.Bolt = Name(*L, TEXT("bolt"));
			N.Key = Keys.FindRef(Name(*L, TEXT("key")));
			N.bPins = (*L)->HasField(TEXT("pins"));
		}
		return N;
	}
	/** Lists of numbers inside a list: corners, boxes, rails. */
	static TArray<TArray<double>> Rows(const FObj& O, const TCHAR* Key)
	{
		TArray<TArray<double>> All;
		const TArray<TSharedPtr<FJsonValue>>* A;
		if (O->TryGetArrayField(Key, A))
		{
			for (const TSharedPtr<FJsonValue>& V : *A)
			{
				TArray<double>& N = All.AddDefaulted_GetRef();
				for (const TSharedPtr<FJsonValue>& W : V->AsArray())
				{
					N.Add(W->AsNumber());
				}
			}
		}
		return All;
	}
	static FDHDeckShape ShapeOf(const TArray<double>& B)
	{
		FDHDeckShape S;
		S.Set(Box(B));
		return S;
	}

	/** What of a gallery lies inside its room. Only for rooms without inward corners; in any other it stays as it is. */
	static FDHDeckShape Within(const FDHDeckShape& B, const FDHDeckShape& Walls)
	{
		const int32 N = Walls.P.Num();
		TArray<FVector2D> Q = B.P;
		for (int32 I = 0; I < N; ++I)
		{
			const FVector2D A = Walls.P[I], D = Walls.P[(I + 1) % N] - A;
			if (FVector2D::CrossProduct(D, Walls.P[(I + 2) % N] - Walls.P[(I + 1) % N]) < -1e-6)
			{
				return B;
			}
			TArray<FVector2D> In;
			for (int32 J = 0; J < Q.Num(); ++J)
			{
				const FVector2D U = Q[J], V = Q[(J + 1) % Q.Num()];
				const double S = FVector2D::CrossProduct(D, U - A), T = FVector2D::CrossProduct(D, V - A);
				if (S >= -1e-6)
				{
					In.Add(U);
				}
				if ((S > 1e-6 && T < -1e-6) || (S < -1e-6 && T > 1e-6))
				{
					In.Add(FMath::Lerp(U, V, S / (S - T)));
				}
			}
			Q = MoveTemp(In);
		}
		if (Q.Num() < 3)
		{
			return B;
		}
		FDHDeckShape S;
		S.Set(MoveTemp(Q));
		return S;
	}

	static EDHDeckUse Use(const FString& S)
	{
		static const TMap<FString, EDHDeckUse> All = {
			{TEXT("engines"), EDHDeckUse::Machines}, {TEXT("boiler"), EDHDeckUse::Machines}, {TEXT("control"), EDHDeckUse::Machines}, {TEXT("pumps"), EDHDeckUse::Machines}, {TEXT("machinery"), EDHDeckUse::Machines},
			{TEXT("workshop"), EDHDeckUse::Machines}, {TEXT("smithy"), EDHDeckUse::Machines}, {TEXT("barracks"), EDHDeckUse::Beds}, {TEXT("cabins"), EDHDeckUse::Beds}, {TEXT("cabin"), EDHDeckUse::Beds},
			{TEXT("laboratory"), EDHDeckUse::Research}, {TEXT("research"), EDHDeckUse::Research}, {TEXT("test"), EDHDeckUse::Research}, {TEXT("command"), EDHDeckUse::Command}, {TEXT("charts"), EDHDeckUse::Command},
			{TEXT("cipher"), EDHDeckUse::Command}, {TEXT("intelligence"), EDHDeckUse::Command}, {TEXT("office"), EDHDeckUse::Command}, {TEXT("cargo"), EDHDeckUse::Stores}, {TEXT("store"), EDHDeckUse::Stores},
			{TEXT("lockers"), EDHDeckUse::Stores}, {TEXT("vehicles"), EDHDeckUse::Stores}, {TEXT("cold"), EDHDeckUse::Stores}, {TEXT("deploy"), EDHDeckUse::Stores}, {TEXT("medical"), EDHDeckUse::Medical},
			{TEXT("surgery"), EDHDeckUse::Medical}, {TEXT("mess"), EDHDeckUse::Food}, {TEXT("kitchen"), EDHDeckUse::Food}, {TEXT("pantry"), EDHDeckUse::Food}, {TEXT("wardroom"), EDHDeckUse::Food},
			{TEXT("security"), EDHDeckUse::Guard}, {TEXT("archive"), EDHDeckUse::Archive}, {TEXT("ammo"), EDHDeckUse::Arms}, {TEXT("armoury"), EDHDeckUse::Arms}, {TEXT("drill"), EDHDeckUse::Arms},
			{TEXT("radio"), EDHDeckUse::Radio}, {TEXT("library"), EDHDeckUse::Papers}, {TEXT("records"), EDHDeckUse::Papers}, {TEXT("drawing"), EDHDeckUse::Papers}, {TEXT("lecture"), EDHDeckUse::Papers},
			{TEXT("observation"), EDHDeckUse::View}, {TEXT("promenade"), EDHDeckUse::View}, {TEXT("garden"), EDHDeckUse::Garden}, {TEXT("open"), EDHDeckUse::Roof}, {TEXT("wash"), EDHDeckUse::Wash}, {TEXT("laundry"), EDHDeckUse::Wash}};
		const EDHDeckUse* U = All.Find(S);
		return U ? *U : EDHDeckUse::Plain;
	}

	static const FDHDeckPlace* Place(FName Id)
	{
		static FDHDeckPlaces Book;
		static bool bRead = false;
		if (!bRead)
		{
			bRead = true;
			FString Text;
			if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("DragonsHeaven/Data/deckmaps.json"))) || !FJsonObjectConverter::JsonObjectStringToUStruct(Text, &Book))
			{
				UE_LOG(LogTemp, Warning, TEXT("DHDeckMap: deckmaps.json cannot be read"));
			}
		}
		return Book.Places.FindByPredicate([Id](const FDHDeckPlace& P) { return P.Id == Id; });
	}

	/** Boxes thrown together into one plate: what it covers in strips that do not overlap, and the lines round it. A strip or a line ends where
	    the rooms it belongs to change, so that each can be shown or not. */
	struct FPart { FBox2D Box; int32 Room = INDEX_NONE, Link = INDEX_NONE; };
	static void Join(const TArray<FPart>& Parts, FDHDeck& Out)
	{
		TArray<FBox2D> In;
		for (const FPart& P : Parts)
		{
			In.Add(P.Box);
		}
		TArray<double> X, Y;
		for (const FBox2D& B : In)
		{
			X.AddUnique(B.Min.X);
			X.AddUnique(B.Max.X);
			Y.AddUnique(B.Min.Y);
			Y.AddUnique(B.Max.Y);
		}
		X.Sort();
		Y.Sort();
		const int32 NX = X.Num() - 1, NY = Y.Num() - 1;
		if (NX < 1 || NY < 1)
		{
			return;
		}
		TArray<bool> On;
		TArray<TArray<int32>> Of;
		On.SetNumZeroed(NX * NY);
		Of.SetNum(NX * NY);
		for (int32 J = 0; J < NY; ++J)
		{
			for (int32 I = 0; I < NX; ++I)
			{
				const FVector2D M((X[I] + X[I + 1]) * .5, (Y[J] + Y[J + 1]) * .5);
				for (int32 K = 0; K < In.Num(); ++K)
				{
					if (In[K].IsInside(M))
					{
						Of[J * NX + I].Add(K);
						On[J * NX + I] = true;
					}
				}
			}
		}
		const auto Same = [&](int32 I0, int32 J0, int32 I1, int32 J1) { return Of[J0 * NX + I0] == Of[J1 * NX + I1]; };
		const auto Piece = [&](const FVector2D& A, const FVector2D& B, int32 I, int32 J)
		{
			FDHDeck::FPiece P;
			P.A = A;
			P.B = B;
			for (const int32 K : Of[J * NX + I])
			{
				if (Parts[K].Room != INDEX_NONE)
				{
					P.Rooms.Add(Parts[K].Room);
				}
				else
				{
					P.Links.Add(Parts[K].Link);
				}
			}
			return P;
		};
		const auto Is = [&](int32 I, int32 J) { return I >= 0 && J >= 0 && I < NX && J < NY && On[J * NX + I]; };
		for (int32 J = 0; J < NY; ++J)
		{
			for (int32 I = 0; I < NX; ++I)
			{
				if (Is(I, J))
				{
					const int32 From = I;
					while (Is(I + 1, J) && Same(I, J, I + 1, J))
					{
						++I;
					}
					Out.Fill.Add(Piece(FVector2D(X[From], Y[J]), FVector2D(X[I + 1], Y[J + 1]), I, J));
				}
			}
		}
		// a line runs on as long as the same side of it is covered
		for (int32 J = 0; J <= NY; ++J)
		{
			for (int32 I = 0; I < NX; ++I)
			{
				const bool bAbove = Is(I, J - 1), bBelow = Is(I, J);
				if (bAbove == bBelow)
				{
					continue;
				}
				const int32 From = I;
				const int32 K = bBelow ? J : J - 1;
				while (I + 1 < NX && Is(I + 1, J - 1) == bAbove && Is(I + 1, J) == bBelow && Same(I, K, I + 1, K))
				{
					++I;
				}
				const FVector2D A(X[From], Y[J]), B(X[I + 1], Y[J]);
				Out.Edge.Add(Piece(A, B, I, K));
			}
		}
		for (int32 I = 0; I <= NX; ++I)
		{
			for (int32 J = 0; J < NY; ++J)
			{
				const bool bLeft = Is(I - 1, J), bRight = Is(I, J);
				if (bLeft == bRight)
				{
					continue;
				}
				const int32 From = J;
				const int32 K = bRight ? I : I - 1;
				while (J + 1 < NY && Is(I - 1, J + 1) == bLeft && Is(I, J + 1) == bRight && Same(K, J, K, J + 1))
				{
					++J;
				}
				const FVector2D A(X[I], Y[From]), B(X[I], Y[J + 1]);
				Out.Edge.Add(Piece(A, B, K, J));
			}
		}
	}
}

// ---------------------------------------------------------------------------------------------- the plan
void FDHDeckShape::Set(TArray<FVector2D> Corners)
{
	P = MoveTemp(Corners);
	Tris.Reset();
	double Area = 0.;
	for (int32 I = 0; I < P.Num(); ++I)
	{
		Area += FVector2D::CrossProduct(P[I], P[(I + 1) % P.Num()]);
	}
	if (Area < 0.)
	{
		Algo::Reverse(P);
	}
	// ears are cut off until a triangle is left
	TArray<int32> Left;
	for (int32 I = 0; I < P.Num(); ++I)
	{
		Left.Add(I);
	}
	for (int32 Guard = 0; Left.Num() > 2 && Guard < 200; ++Guard)
	{
		bool bCut = false;
		for (int32 I = 0; I < Left.Num() && !bCut; ++I)
		{
			const int32 A = Left[(I + Left.Num() - 1) % Left.Num()], B = Left[I], C = Left[(I + 1) % Left.Num()];
			const double Bend = FVector2D::CrossProduct(P[B] - P[A], P[C] - P[B]);
			if (Bend < -1e-9)
			{
				continue;
			}
			bool bFree = true;
			for (const int32 Q : Left)
			{
				bFree &= Q == A || Q == B || Q == C || !(FVector2D::CrossProduct(P[B] - P[A], P[Q] - P[A]) > 1e-9 && FVector2D::CrossProduct(P[C] - P[B], P[Q] - P[B]) > 1e-9 && FVector2D::CrossProduct(P[A] - P[C], P[Q] - P[C]) > 1e-9);
			}
			if (bFree)
			{
				if (Bend > 1e-9)
				{
					Tris.Emplace(A, B, C);
				}
				Left.RemoveAt(I);
				bCut = true;
			}
		}
		if (!bCut)
		{
			break;
		}
	}
}

bool FDHDeckShape::Holds(const FVector2D& At) const
{
	bool bIn = false;
	for (int32 I = 0, J = P.Num() - 1; I < P.Num(); J = I++)
	{
		if ((P[I].Y > At.Y) != (P[J].Y > At.Y) && At.X < (P[J].X - P[I].X) * (At.Y - P[I].Y) / (P[J].Y - P[I].Y) + P[I].X)
		{
			bIn = !bIn;
		}
	}
	return bIn;
}

FDHDeckShape FDHDeckShape::Inside(double By) const
{
	TArray<FVector2D> Q;
	for (int32 I = 0; I < P.Num(); ++I)
	{
		const FVector2D A = (P[I] - P[(I + P.Num() - 1) % P.Num()]).GetSafeNormal(), B = (P[(I + 1) % P.Num()] - P[I]).GetSafeNormal();
		// inwards is to the right of the way round
		const FVector2D N(-A.Y, A.X), M(-B.Y, B.X);
		Q.Add(P[I] + (N + M) * (By / FMath::Max(1. + (N | M), .2)));
	}
	FDHDeckShape S;
	S.P = MoveTemp(Q);
	S.Tris = Tris;
	return S;
}

TSharedPtr<const FDHDeckPlan> FDHDeckPlan::Read(FName Id)
{
	using namespace DHDeckRead;
	FString Text;
	FObj O;
	if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("DragonsHeaven/Data") / Id.ToString() + TEXT(".json"))) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), O) || !O.IsValid())
	{
		UE_LOG(LogTemp, Warning, TEXT("DHDeckMap: no plan %s"), *Id.ToString());
		return nullptr;
	}
	TSharedRef<FDHDeckPlan> P = MakeShared<FDHDeckPlan>();
	TArray<FName> ZoneOf;
	TMap<FName, FString> Zones;
	TMap<FName, FText> Keys;
	Each(O, TEXT("keys"), [&](const FObj& K) { Keys.Add(Name(K, TEXT("id")), FText::FromString(K->GetStringField(TEXT("name")))); });
	Each(O, TEXT("zones"), [&](const FObj& Z) { Zones.Add(Name(Z, TEXT("id")), Z->GetStringField(TEXT("name"))); });
	Each(O, TEXT("rooms"), [&](const FObj& R)
	{
		FDHDeckRoom& N = P->Rooms.AddDefaulted_GetRef();
		N.Id = Name(R, TEXT("id"));
		N.Name = FText::FromString(R->GetStringField(TEXT("name")));
		N.Box = Box(Numbers(R, TEXT("box")));
		N.Z = R->GetNumberField(TEXT("z"));
		N.High = R->GetNumberField(TEXT("h"));
		N.Use = Use(R->GetStringField(TEXT("use")));
		P->Bounds += N.Box;
		ZoneOf.Add(Name(R, TEXT("zone")));
	});
	TArray<double> Floors;
	for (const FDHDeckRoom& R : P->Rooms)
	{
		Floors.AddUnique(R.Z);
	}
	Floors.Sort();
	for (const double Z : Floors)
	{
		P->Decks.AddDefaulted_GetRef().Z = Z;
	}
	// the floor under a height that is not one itself
	const auto Under = [&Floors](double Z) { int32 Best = 0; for (int32 I = 1; I < Floors.Num() && Floors[I] < Z + 1.; ++I) { Best = I; } return Best; };
	const auto DeckOf = [&Floors](double Z) { int32 Best = 0; for (int32 I = 1; I < Floors.Num(); ++I) { if (FMath::Abs(Floors[I] - Z) < FMath::Abs(Floors[Best] - Z)) { Best = I; } } return Best; };
	int32 Count = 0;
	Each(O, TEXT("rooms"), [&](const FObj& Q)
	{
		const int32 I = Count++;
		FDHDeckRoom& R = P->Rooms[I];
		R.Deck = DeckOf(R.Z);
		P->Decks[R.Deck].Rooms.Add(I);
		TArray<FVector2D> Corners;
		for (const TArray<double>& C : Rows(Q, TEXT("outline")))
		{
			Corners.Add(Flat(C));
		}
		Corners.Num() > 2 ? R.Shape.Set(MoveTemp(Corners)) : R.Shape.Set(R.Box);
		for (const TArray<double>& W : Rows(Q, TEXT("wells")))
		{
			R.Wells.Add(ShapeOf(W));
		}
		Q->TryGetBoolField(TEXT("hidden"), R.bHidden);
		Each(Q, TEXT("levels"), [&](const FObj& V)
		{
			FDHDeckRoom::FLevel& N = R.Levels.AddDefaulted_GetRef();
			N.Z = V->GetNumberField(TEXT("z"));
			N.Deck = Under(N.Z);
			for (const TArray<double>& B : Rows(V, TEXT("boxes")))
			{
				N.Boxes.Add(Within(ShapeOf(B), R.Shape));
			}
			for (const TArray<double>& B : Rows(V, TEXT("rails")))
			{
				if (B.Num() > 3)
				{
					N.Rails.Emplace(FVector2D(B[0], B[1]), FVector2D(B[2], B[3]));
				}
			}
		});
		// one that is higher than the next floor is open through it, unless it has the sky above it
		if (R.Use != EDHDeckUse::Roof)
		{
			FDHDeckRoom::FShaft S;
			S.Shape = R.Shape;
			S.Top = R.Z + R.High;
			R.Shafts.Add(S);
			for (const TArray<double>& U : Rows(Q, TEXT("up")))
			{
				if (U.Num() > 4)
				{
					S.Shape = ShapeOf(U);
					S.Top = U[4];
					R.Shafts.Add(S);
				}
			}
			for (int32 K = 0; K < R.Shafts.Num(); ++K)
			{
				R.Shafts[K].TopDeck = R.Deck;
				for (int32 F = R.Deck + 1; F < Floors.Num() && Floors[F] + 1. < R.Shafts[K].Top; ++F)
				{
					R.Shafts[K].TopDeck = F;
					P->Decks[F].Voids.Emplace(I, K);
				}
			}

		}
		const FObj* Mark;
		if (Q->TryGetObjectField(TEXT("landmark"), Mark))
		{
			FString What;
			(*Mark)->TryGetStringField(TEXT("what"), What);
			R.Landmark = FText::FromString(What);
			const TArray<double> Where = Numbers(*Mark, TEXT("at")), Size = Numbers(*Mark, TEXT("size"));
			if (Where.Num() > 2 && Size.Num() > 2)
			{
				FDHDeckThing T;
				T.bLandmark = true;
				T.Deck = Under(Where[2]);
				T.Up = FMath::Max(0., Where[2] - Floors[T.Deck]);
				T.At = Flat(Where);
				T.Size = FVector(Size[0], Size[1], Size[2]);
				(*Mark)->TryGetNumberField(TEXT("yaw"), T.Yaw);
				R.Things.Add(P->Things.Add(T));
			}
		}
	});
	Each(O, TEXT("checkpoints"), [&](const FObj& C)
	{
		const int32 I = P->Find(Name(C, TEXT("room")));
		if (I != INDEX_NONE)
		{
			P->Rooms[I].bCheck = true;
		}
	});
	const TArray<TSharedPtr<FJsonValue>>* Props;
	if (O->TryGetArrayField(TEXT("props"), Props))
	{
		static const TSet<FString> Not = {TEXT("chest"), TEXT("banner"), TEXT("curtain"), TEXT("clothes_line"), TEXT("mat"), TEXT("bell"), TEXT("gramophone"), TEXT("mast")};
		for (const TSharedPtr<FJsonValue>& V : *Props)
		{
			const TArray<TSharedPtr<FJsonValue>>& C = V->AsArray();
			const int32 Room = C.Num() > 8 ? P->Find(FName(*C[1]->AsString())) : INDEX_NONE;
			if (Room == INDEX_NONE || Not.Contains(C[0]->AsString()))
			{
				continue;
			}
			FDHDeckThing T;
			T.At = FVector2D(C[2]->AsNumber(), C[3]->AsNumber());
			T.Deck = Under(C[4]->AsNumber());
			T.Up = FMath::Max(0., C[4]->AsNumber() - Floors[T.Deck]);
			T.Yaw = C[5]->AsNumber();
			T.Size = FVector(C[6]->AsNumber(), C[7]->AsNumber(), C[8]->AsNumber());
			T.bLine = FMath::Min(T.Size.X, T.Size.Y) < .35;
			if (T.bLine ? FMath::Max(T.Size.X, T.Size.Y) > 1.5 : T.Size.X * T.Size.Y > .75)
			{
				P->Rooms[Room].Things.Add(P->Things.Add(T));
			}
		}
	}
	Each(O, TEXT("doors"), [&](const FObj& D)
	{
		const TArray<double> A = Numbers(D, TEXT("from")), B = Numbers(D, TEXT("to"));
		FDHDeckDoor& N = P->Doors.AddDefaulted_GetRef();
		N.A = Name(D, TEXT("a"));
		N.B = Name(D, TEXT("b"));
		N.From = Flat(A);
		N.To = Flat(B);
		N.At = (N.From + N.To) * .5;
		N.bAlongX = D->GetStringField(TEXT("along")) == TEXT("x");
		N.Width = D->GetNumberField(TEXT("w"));
		N.bHidden = Name(D, TEXT("kind")) == TEXT("panel");
		D->TryGetBoolField(TEXT("hidden"), N.bHidden);
		N.Lock = LockOf(D, Keys);
		N.Deck = A.Num() > 2 ? DeckOf(A[2]) : 0;
	});
	Each(O, TEXT("stairs"), [&](const FObj& S)
	{
		FDHDeckLink& N = P->Links.AddDefaulted_GetRef();
		N.Box = Box(Numbers(S, TEXT("box")));
		N.At = N.Box.GetCenter();
		for (const double Z : Numbers(S, TEXT("floors")))
		{
			N.Decks.AddUnique(DeckOf(Z));
		}
		Each(S, TEXT("doors"), [&](const FObj& D)
		{
			const TArray<double> A = Numbers(D, TEXT("from"));
			FDHDeckDoor& W = P->Doors.AddDefaulted_GetRef();
			W.A = Name(D, TEXT("room"));
			W.At = W.From = W.To = Flat(A);
			W.bAlongX = D->GetStringField(TEXT("along")) == TEXT("x");
			W.Width = D->GetNumberField(TEXT("w"));
			W.Lock = LockOf(D, Keys);
			W.Deck = A.Num() > 2 ? DeckOf(A[2]) : 0;
			N.Rooms.AddUnique(W.A);
		});
	});
	Each(O, TEXT("lifts"), [&](const FObj& L)
	{
		FDHDeckLink& N = P->Links.AddDefaulted_GetRef();
		N.Kind = EDHDeckWay::Lift;
		N.At = Flat(Numbers(L, TEXT("at")));
		for (const double Z : Numbers(L, TEXT("floors")))
		{
			N.Decks.AddUnique(DeckOf(Z));
		}
		TArray<FString> Rooms;
		L->TryGetStringArrayField(TEXT("rooms"), Rooms);
		for (const FString& R : Rooms)
		{
			N.Rooms.Add(FName(*R));
		}
	});
	Each(O, TEXT("ladders"), [&](const FObj& L)
	{
		FDHDeckLink& N = P->Links.AddDefaulted_GetRef();
		N.Kind = EDHDeckWay::Ladder;
		N.At = Flat(Numbers(L, TEXT("at")));
		for (const double Z : Numbers(L, TEXT("z")))
		{
			N.Decks.AddUnique(DeckOf(Z));
		}
		N.Rooms = {Name(L, TEXT("a")), Name(L, TEXT("b"))};
		N.Lock = LockOf(L, Keys);
	});
	Each(O, TEXT("flights"), [&](const FObj& L)
	{
		const TArray<double> A = Numbers(L, TEXT("from")), B = Numbers(L, TEXT("to"));
		if (A.Num() > 2 && B.Num() > 2)
		{
			FDHDeckLink& N = P->Links.AddDefaulted_GetRef();
			N.bFlight = true;
			N.At = Flat(A);
			N.To = Flat(B);
			N.Width = L->GetNumberField(TEXT("w"));
			N.Decks.AddUnique(Under(A[2]));
			N.Decks.AddUnique(Under(B[2]));
			N.Rooms = {Name(L, TEXT("room"))};
		}
	});
	Each(O, TEXT("vents"), [&](const FObj& V)
	{
		FDHDeckVent& N = P->Vents.AddDefaulted_GetRef();
		N.Id = Name(V, TEXT("id"));
		const TArray<TSharedPtr<FJsonValue>>* A;
		if (V->TryGetArrayField(TEXT("points"), A))
		{
			for (const TSharedPtr<FJsonValue>& Q : *A)
			{
				const TArray<TSharedPtr<FJsonValue>>& C = Q->AsArray();
				N.Points.Add(C.Num() > 1 ? FVector2D(C[0]->AsNumber(), C[1]->AsNumber()) : FVector2D::ZeroVector);
			}
		}
		if (V->TryGetArrayField(TEXT("lines"), A))
		{
			for (const TSharedPtr<FJsonValue>& Q : *A)
			{
				const TArray<TSharedPtr<FJsonValue>>& C = Q->AsArray();
				if (C.Num() > 1 && N.Points.IsValidIndex(int32(C[0]->AsNumber())) && N.Points.IsValidIndex(int32(C[1]->AsNumber())))
				{
					N.Lines.Emplace(int32(C[0]->AsNumber()), int32(C[1]->AsNumber()));
				}
			}
		}
		Each(V, TEXT("openings"), [&](const FObj& W)
		{
			const TArray<double> F = Numbers(W, TEXT("floor"));
			N.Mouths.Add({Flat(F), F.Num() > 2 ? DeckOf(F[2]) : 0});
		});
		N.Deck = N.Mouths.Num() ? N.Mouths[0].Deck : 0;
	});
	Each(O, TEXT("chests"), [&](const FObj& C)
	{
		FDHDeckChest& N = P->Chests.AddDefaulted_GetRef();
		const TArray<double> Where = Numbers(C, TEXT("at"));
		N.Id = Name(C, TEXT("id"));
		N.At = Flat(Where);
		N.Deck = Where.Num() > 2 ? Under(Where[2]) : 0;
		N.Room = P->Find(Name(C, TEXT("room")));
		if (N.Room != INDEX_NONE)
		{
			P->Rooms[N.Room].Chests.Add(P->Chests.Num() - 1);
		}
	});
	// a floor is called by whatever most of it belongs to; one with a single room, like that room
	for (int32 I = 0; I < P->Decks.Num(); ++I)
	{
		FDHDeck& D = P->Decks[I];
		TMap<FName, double> Size;
		TArray<FPart> Plates;
		constexpr double Rim = 4.2;
		for (const int32 R : D.Rooms)
		{
			const FBox2D& B = P->Rooms[R].Box;
			Size.FindOrAdd(ZoneOf[R]) += B.GetArea();
			Plates.Add({B.ExpandBy(Rim), R, INDEX_NONE});
		}
		for (const FIntPoint& V : D.Voids)
		{
			Plates.Add({FBox2D(P->Rooms[V.X].Shafts[V.Y].Shape.P).ExpandBy(Rim), V.X, INDEX_NONE});
		}
		for (int32 K = 0; K < P->Links.Num(); ++K)
		{
			if (P->Links[K].Kind == EDHDeckWay::Stairs && !P->Links[K].bFlight && P->Links[K].Decks.Contains(I))
			{
				Plates.Add({P->Links[K].Box.ExpandBy(Rim), INDEX_NONE, K});
			}
		}
		// a passage that is longer than the rims of its two rooms are wide
		for (const FDHDeckDoor& W : P->Doors)
		{
			if (W.Deck == I && !W.bHidden && FVector2D::Distance(W.From, W.To) > Rim * 2.)
			{
				const FVector2D S = W.bAlongX ? FVector2D(0., W.Width * .5 + 1.6) : FVector2D(W.Width * .5 + 1.6, 0.);
				const FBox2D B(FVector2D::Min(W.From, W.To) - S, FVector2D::Max(W.From, W.To) + S);
				for (const FName R : {W.A, W.B})
				{
					if (const int32 K = P->Find(R); K != INDEX_NONE)
					{
						Plates.Add({B, K, INDEX_NONE});
					}
				}
			}
		}
		Size.ValueSort([](double A, double B) { return A > B; });
		D.Name = D.Rooms.Num() == 1 ? P->Rooms[D.Rooms[0]].Name : FText::Format(LOCTEXT("Deck", "Deck {0}"), FText::AsNumber(I + 1));
		if (D.Rooms.Num() > 1)
		{
			for (const TPair<FName, double>& S : Size)
			{
				const FString* Called = Zones.Find(S.Key);
				if (Called && Called->EndsWith(TEXT("deck")))
				{
					D.Name = FText::FromString(*Called);
					break;
				}
			}
		}
		Join(Plates, D);
	}
	// what the plan itself says counts more
	Each(O, TEXT("decks"), [&](const FObj& D)
	{
		double Z;
		FString Called;
		if (D->TryGetNumberField(TEXT("z"), Z) && D->TryGetStringField(TEXT("name"), Called))
		{
			P->Decks[DeckOf(Z)].Name = FText::FromString(Called);
		}
	});
	return P->Rooms.Num() ? TSharedPtr<const FDHDeckPlan>(P) : nullptr;
}

int32 FDHDeckPlan::DeckAt(double Z) const
{
	int32 Best = 0;
	for (int32 I = 1; I < Decks.Num() && Decks[I].Z < Z + 1.; ++I)
	{
		Best = I;
	}
	return Best;
}

int32 FDHDeckPlan::RoomAt(const FVector& At) const
{
	const FVector2D F(At);
	const int32 In = Rooms.IndexOfByPredicate([&](const FDHDeckRoom& R)
	{
		return At.Z > R.Z - 1. && ((At.Z < R.Z + R.High && R.Shape.Holds(F)) || R.Shafts.ContainsByPredicate([&](const FDHDeckRoom::FShaft& S) { return At.Z < S.Top && S.Shape.Holds(F); }));
	});
	if (In != INDEX_NONE)
	{
		return In;
	}
	// further forward than any room at this height: she stands in the mouth of the foremost one, between its doors
	int32 First = INDEX_NONE;
	for (int32 I = 0; I < Rooms.Num(); ++I)
	{
		const FDHDeckRoom& R = Rooms[I];
		if (At.Z > R.Z - 1. && At.Z < R.Z + R.High && (First == INDEX_NONE || R.Box.Max.X > Rooms[First].Box.Max.X))
		{
			First = I;
		}
	}
	const FBox2D B = First == INDEX_NONE ? FBox2D(ForceInit) : Rooms[First].Box;
	return First != INDEX_NONE && F.X >= B.Max.X && F.X < B.Max.X + 9. && F.Y > B.Min.Y && F.Y < B.Max.Y ? First : INDEX_NONE;
}

// ---------------------------------------------------------------------------------------------- what she knows
UDHDeckMap* UDHDeckMap::Get(const UObject* Context)
{
	const UWorld* W = Context && GEngine ? GEngine->GetWorldFromContextObject(Context, EGetWorldErrorMode::ReturnNull) : nullptr;
	return W ? W->GetSubsystem<UDHDeckMap>() : nullptr;
}

void UDHDeckMap::Begin(FName Id, USceneComponent* InRoot)
{
	if (!Plan.IsValid() || PlanId != Id)
	{
		Plan = FDHDeckPlan::Read(Id);
		PlanId = Id;
		const FDHDeckPlace* P = DHDeckRead::Place(Id);
		Place = P ? *P : FDHDeckPlace();
	}
	Root = InRoot;
	bTest = false;
	NextRenew = 0.f;
}

void UDHDeckMap::End()
{
	Plan.Reset();
	PlanId = NAME_None;
	Root.Reset();
	bOn = bTest = false;
	Goal = INDEX_NONE;
	GoalLine = FText::GetEmpty();
	TestState = NAME_None;
	Way.Reset();
}

bool UDHDeckMap::Seen(FName What) const
{
	const UDHWorldProgress* World = UDHWorldProgress::Get(this);
	return World && World->Now().Seen.Contains(FName(*(PlanId.ToString() + TEXT(".") + What.ToString())));
}

void UDHDeckMap::See(FName What)
{
	UDHWorldProgress* World = UDHWorldProgress::Get(this);
	if (World && !What.IsNone() && !Seen(What))
	{
		World->Edit().Seen.Add(FName(*(PlanId.ToString() + TEXT(".") + What.ToString())));
		World->Changed();
		NextRenew = 0.f;
	}
}

void UDHDeckMap::Reveal(int32 InDeck)
{
	if (Plan.IsValid() && Plan->Decks.IsValidIndex(InDeck))
	{
		See(FName(*FString::Printf(TEXT("deck%d"), InDeck + 1)));
	}
}

void UDHDeckMap::Forget(FName Id)
{
	if (UDHWorldProgress* World = UDHWorldProgress::Get(this))
	{
		// without a name: the place that is there, and when none is there, every one of them
		const FName Which = Id.IsNone() ? PlanId : Id;
		const FString Head = Which.ToString() + TEXT(".");
		World->Edit().Seen.RemoveAll([&](FName N) { return Which.IsNone() || N.ToString().StartsWith(Head); });
		World->Changed();
		NextRenew = 0.f;
	}
}

void UDHDeckMap::Tick(float Dt)
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* P = PC ? PC->GetPawn() : nullptr;
	if (!bTest)
	{
		const USceneComponent* R = Root.Get();
		bOn = false;
		if (!R || !P || !P->IsA<ADHAvocet>())
		{
			return;
		}
		At = R->GetComponentTransform().InverseTransformPosition(P->GetActorLocation() - FVector(0, 0, P->GetSimpleCollisionHalfHeight())) * .01;
		const FVector Ahead = R->GetComponentTransform().InverseTransformVector(FRotator(0., (P->GetVelocity().SizeSquared2D() > 400.f ? P->GetActorRotation() : PC->GetControlRotation()).Yaw, 0.).Vector());
		Yaw = FMath::RadiansToDegrees(FMath::Atan2(Ahead.Y, Ahead.X));
		bOn = Plan->Bounds.ExpandBy(5.).IsInside(FVector2D(At)) && At.Z > Plan->Decks[0].Z - 2. && At.Z < Plan->Decks.Last().Z + 10.;
	}
	if (!bOn)
	{
		return;
	}
	Deck = Plan->DeckAt(At.Z);
	Room = Plan->RoomAt(At);
	if (Room != INDEX_NONE)
	{
		See(Plan->Rooms[Room].Id);
	}
	if (const UDHVentSubsystem* V = UDHVentSubsystem::Get(this); V && V->IsInside())
	{
		See(V->Where());
	}
	if ((NextRenew -= Dt) <= 0.f)
	{
		NextRenew = .4f;
		Renew();
	}
}

void UDHDeckMap::Renew()
{
	const UDHLootSubsystem* Loot = UDHLootSubsystem::Get(this);
	Left.SetNum(Plan->Chests.Num());
	for (int32 I = 0; I < Left.Num(); ++I)
	{
		Left[I] = Loot && !Loot->IsEmpty(Plan->Chests[I].Id);
	}
	// papers with a plan of a floor on them
	if (const UDHWorldProgress* World = UDHWorldProgress::Get(this))
	{
		const TArray<FName> Papers = World->Now().Papers;
		for (const FName& Id : Papers)
		{
			const FDHPaperDef* Paper = FDHLootBook::Get().Paper(Id);
			if (Paper && Paper->Place == PlanId)
			{
				for (const int32 D : Paper->Decks)
				{
					Reveal(D - 1);
				}
			}
		}
	}
	const int32 N = Plan->Rooms.Num();
	States.Init(EDHDeckRoom::Unknown, N);
	Named.Reset();
	for (int32 D = 0; D < Plan->Decks.Num(); ++D)
	{
		if (Seen(FName(*FString::Printf(TEXT("deck%d"), D + 1))))
		{
			for (const int32 R : Plan->Decks[D].Rooms)
			{
				if (!Plan->Rooms[R].bHidden)
				{
					States[R] = EDHDeckRoom::Seen;
					Named.Add(R);
				}
			}
		}
	}
	for (int32 I = 0; I < N; ++I)
	{
		if (Seen(Plan->Rooms[I].Id))
		{
			States[I] = LeftIn(I) ? EDHDeckRoom::Entered : EDHDeckRoom::Done;
		}
	}
	for (const FDHDeckDoor& D : Plan->Doors)
	{
		const int32 A = Plan->Find(D.A), B = Plan->Find(D.B);
		if (!D.bHidden && A != INDEX_NONE && B != INDEX_NONE && !Plan->Rooms[A].bHidden && !Plan->Rooms[B].bHidden)
		{
			if (States[A] >= EDHDeckRoom::Entered)
			{
				States[B] = FMath::Max(States[B], EDHDeckRoom::Seen);
			}
			if (States[B] >= EDHDeckRoom::Entered)
			{
				States[A] = FMath::Max(States[A], EDHDeckRoom::Seen);
			}
		}
	}
	Aim();
	Found.Init(false, Plan->Decks.Num());
	for (int32 I = 0; I < N; ++I)
	{
		Found[Plan->Rooms[I].Deck] |= States[I] != EDHDeckRoom::Unknown || I == Goal;
		// a hall she stands in shows the floors it is open through
		for (const FDHDeckRoom::FShaft& S : Plan->Rooms[I].Shafts)
		{
			for (int32 K = Plan->Rooms[I].Deck + 1; K <= S.TopDeck; ++K)
			{
				Found[K] |= States[I] >= EDHDeckRoom::Entered;
			}
		}
	}
}

/** What the mission wants just now. The map reads it from the story itself, so it cannot fall behind it. */
void UDHDeckMap::Aim()
{
	const UDHStorySubsystem* Story = UDHStorySubsystem::Get(this);
	const bool bPlays = Story && !Place.Story.IsNone() && Story->Story() == Place.Story;
	const FName Now = !TestState.IsNone() ? TestState : bPlays ? Story->State() : NAME_None;
	const FDHStoryDef* Told = Now.IsNone() ? nullptr : FDHStoryBook::Get().Story(Place.Story);
	const int32 Row = Told ? Told->Find(Now) : INDEX_NONE;
	GoalLine = Row != INDEX_NONE ? Told->States[Row].Text : FText::GetEmpty();
	const FDHDeckAim* A = Now.IsNone() ? nullptr : Place.Aims.FindByPredicate([Now](const FDHDeckAim& Q) { return Q.State == Now; });
	const int32 R = A ? Plan->Find(A->Room) : INDEX_NONE;
	Goal = R != INDEX_NONE && (A->Told || States[R] != EDHDeckRoom::Unknown) ? R : INDEX_NONE;
	Way.Reset();
	if (Goal != INDEX_NONE && A->Way)
	{
		FindWay();
	}
}

/** From where she is to the goal, the shortest way over doors, stairs, lifts and ladders she knows. Locked doors are no way. */
void UDHDeckMap::FindWay()
{
	struct FKnot { FVector At; TArray<TPair<int32, double>> To; };
	TArray<FKnot> Knots;
	TMap<FName, TArray<int32>> Of;
	const auto Known = [this](FName R) { const int32 I = Plan->Find(R); return I != INDEX_NONE && (State(I) >= EDHDeckRoom::Entered || I == Goal); };
	for (const FDHDeckDoor& D : Plan->Doors)
	{
		if (!D.B.IsNone() && Knows(D) && !IsShut(D.Lock) && Known(D.A) && Known(D.B))
		{
			const int32 K = Knots.Add({FVector(D.At, D.Deck), {}});
			Of.FindOrAdd(D.A).Add(K);
			Of.FindOrAdd(D.B).Add(K);
		}
	}
	for (const FDHDeckLink& L : Plan->Links)
	{
		if (IsShut(L.Lock))
		{
			continue;
		}
		int32 Last = INDEX_NONE;
		for (const int32 D : L.Decks)
		{
			const int32 K = Knots.Add({FVector(L.bFlight && Last != INDEX_NONE ? L.To : L.At, D), {}});
			for (const FName R : L.Rooms)
			{
				const int32 I = Plan->Find(R);
				// the door of a stair house may be locked on this floor
				const bool bBarred = L.Kind == EDHDeckWay::Stairs && Plan->Doors.ContainsByPredicate([&](const FDHDeckDoor& Q) { return Q.B.IsNone() && Q.A == R && Q.Deck == D && L.Box.ExpandBy(1.).IsInside(Q.At) && IsShut(Q.Lock); });
				if (I != INDEX_NONE && (Plan->Rooms[I].Deck == D || L.bFlight || (Plan->Rooms[I].Deck < D && Plan->Rooms[I].Shafts.ContainsByPredicate([D](const FDHDeckRoom::FShaft& S) { return S.TopDeck >= D; }))) && Known(R) && !bBarred)
				{
					Of.FindOrAdd(R).Add(K);
				}
			}
			if (Last != INDEX_NONE && Knows(L))
			{
				const double Far = FMath::Abs(Plan->Decks[D].Z - Plan->Decks[int32(Knots[Last].At.Z)].Z) * 2.2;
				Knots[Last].To.Emplace(K, Far);
				Knots[K].To.Emplace(Last, Far);
			}
			Last = K;
		}
	}
	for (const TPair<FName, TArray<int32>>& R : Of)
	{
		for (const int32 A : R.Value)
		{
			for (const int32 B : R.Value)
			{
				// from one gallery of a hall to another only over its stairs
				if (A != B && Knots[A].At.Z == Knots[B].At.Z)
				{
					Knots[A].To.Emplace(B, FVector2D::Distance(FVector2D(Knots[A].At), FVector2D(Knots[B].At)));
				}
			}
		}
	}
	const FVector Me(At.X, At.Y, Deck), End(Plan->Rooms[Goal].Box.GetCenter(), Plan->Rooms[Goal].Deck);
	TArray<double> Far;
	TArray<int32> From;
	TArray<bool> Done;
	Far.Init(1e18, Knots.Num());
	From.Init(INDEX_NONE, Knots.Num());
	Done.Init(false, Knots.Num());
	if (Room == Goal)
	{
		return;
	}
	if (Room != INDEX_NONE)
	{
		if (const TArray<int32>* Here = Of.Find(Plan->Rooms[Room].Id))
		{
			for (const int32 K : *Here)
			{
				if (int32(Knots[K].At.Z) == Deck)
				{
					Far[K] = FVector2D::Distance(FVector2D(Me), FVector2D(Knots[K].At));
				}
			}
		}
	}
	else
	{
		// on stairs: from the landing beside her
		int32 Near = INDEX_NONE;
		for (int32 K = 0; K < Knots.Num(); ++K)
		{
			if (int32(Knots[K].At.Z) == Deck && (Near == INDEX_NONE || FVector2D::DistSquared(FVector2D(Knots[K].At), FVector2D(Me)) < FVector2D::DistSquared(FVector2D(Knots[Near].At), FVector2D(Me))))
			{
				Near = K;
			}
		}
		if (Near != INDEX_NONE)
		{
			Far[Near] = 0.;
		}
	}
	const TArray<int32>* Last = Of.Find(Plan->Rooms[Goal].Id);
	int32 Best = INDEX_NONE;
	for (;;)
	{
		int32 K = INDEX_NONE;
		for (int32 I = 0; I < Knots.Num(); ++I)
		{
			if (!Done[I] && Far[I] < 1e17 && (K == INDEX_NONE || Far[I] < Far[K]))
			{
				K = I;
			}
		}
		if (K == INDEX_NONE)
		{
			break;
		}
		Done[K] = true;
		if (Last && Last->Contains(K))
		{
			Best = K;
			break;
		}
		for (const TPair<int32, double>& T : Knots[K].To)
		{
			if (Far[K] + T.Value < Far[T.Key])
			{
				Far[T.Key] = Far[K] + T.Value;
				From[T.Key] = K;
			}
		}
	}
	if (Best != INDEX_NONE)
	{
		Way.Add(End);
		for (int32 K = Best; K != INDEX_NONE; K = From[K])
		{
			Way.Insert(Knots[K].At, 0);
		}
		Way.Insert(Me, 0);
	}
}

bool UDHDeckMap::Knows(const FDHDeck::FPiece& P) const
{
	return P.Rooms.ContainsByPredicate([this](int32 R) { return State(R) != EDHDeckRoom::Unknown; }) || P.Links.ContainsByPredicate([this](int32 L) { return Knows(Plan->Links[L]); });
}

bool UDHDeckMap::Knows(const FDHDeckDoor& D) const
{
	const EDHDeckRoom A = State(Plan->Find(D.A)), B = State(Plan->Find(D.B));
	return D.bHidden ? A >= EDHDeckRoom::Entered && B >= EDHDeckRoom::Entered : A >= EDHDeckRoom::Entered || B >= EDHDeckRoom::Entered;
}

bool UDHDeckMap::Knows(const FDHDeckLink& L) const
{
	return L.Rooms.ContainsByPredicate([this](FName R) { return State(Plan->Find(R)) >= EDHDeckRoom::Entered; });
}

bool UDHDeckMap::IsShut(const FDHDeckLock& L) const
{
	const UDHLockSubsystem* Locks = L.Id.IsNone() ? nullptr : UDHLockSubsystem::Get(this);
	return Locks && !Locks->IsOpen(L.Id);
}

bool UDHDeckMap::CanOpen(const FDHDeckLock& L) const
{
	return !L.Bolt.IsNone() && State(Plan->Find(L.Bolt)) >= EDHDeckRoom::Entered;
}

FText UDHDeckMap::LocksOf(int32 InRoom) const
{
	if (State(InRoom) < EDHDeckRoom::Entered)
	{
		return FText::GetEmpty();
	}
	const FName Id = Plan->Rooms[InRoom].Id;
	for (const FDHDeckDoor& D : Plan->Doors)
	{
		if ((D.A == Id || D.B == Id) && Knows(D) && IsShut(D.Lock))
		{
			if (D.Lock.Bolt == Id)
			{
				return LOCTEXT("BoltHere", "A bolted door can be opened from here");
			}
			if (!D.Lock.Bolt.IsNone() && !D.Lock.bPins && D.Lock.Key.IsEmpty())
			{
				return LOCTEXT("BoltThere", "A door is bolted from the other side");
			}
			if (!D.Lock.Key.IsEmpty())
			{
				return FText::Format(D.Lock.bPins ? LOCTEXT("KeyOrPick", "A locked door: {0}, or a lock pick") : LOCTEXT("KeyOnly", "A locked door: {0}"), D.Lock.Key);
			}
			return LOCTEXT("PickOnly", "A locked door: it can be picked");
		}
	}
	return FText::GetEmpty();
}

int32 UDHDeckMap::LeftIn(int32 InRoom) const
{
	int32 N = 0;
	for (const int32 C : Plan->Rooms[InRoom].Chests)
	{
		N += IsLeft(C) ? 1 : 0;
	}
	return N;
}

float UDHDeckMap::Share(int32 InDeck) const
{
	int32 N = 0;
	const TArray<int32>& All = Plan->Decks[InDeck].Rooms;
	for (const int32 R : All)
	{
		N += State(R) >= EDHDeckRoom::Entered ? 1 : 0;
	}
	return All.Num() ? float(N) / All.Num() : 0.f;
}

FText UDHDeckMap::Where() const
{
	if (Room != INDEX_NONE)
	{
		return Plan->Rooms[Room].Name;
	}
	if (const UDHVentSubsystem* V = UDHVentSubsystem::Get(this); V && V->IsInside())
	{
		return LOCTEXT("InShaft", "In a shaft");
	}
	const FVector2D F(At);
	if (Plan->Links.ContainsByPredicate([&F](const FDHDeckLink& W) { return W.Kind == EDHDeckWay::Stairs && W.Box.bIsValid && W.Box.ExpandBy(.5).IsInside(F); }))
	{
		return LOCTEXT("OnStairs", "On the stairs");
	}
	// in the thickness of a wall, under a door: the nearest room she knows already
	int32 Best = INDEX_NONE;
	double Near = 2.5 * 2.5;
	for (int32 I = 0; I < Plan->Rooms.Num(); ++I)
	{
		const FDHDeckRoom& R = Plan->Rooms[I];
		const double D = R.Box.ComputeSquaredDistanceToPoint(F);
		if (At.Z > R.Z - 1. && At.Z < R.Z + R.High && D < Near && State(I) >= EDHDeckRoom::Entered)
		{
			Near = D;
			Best = I;
		}
	}
	return Best != INDEX_NONE ? Plan->Rooms[Best].Name : LOCTEXT("Between", "Between decks");
}

// ---------------------------------------------------------------------------------------------- tests
void UDHDeckMap::TestAt(FName Id, FVector Metres, float InYaw)
{
	if (Id.IsNone())
	{
		End();
		return;
	}
	Begin(Id, nullptr);
	bTest = bOn = Plan.IsValid();
	At = Metres;
	Yaw = InYaw;
}

void UDHDeckMap::TestSeen(FName What)
{
	if (Plan.IsValid())
	{
		See(What);
	}
}

FString UDHDeckMap::Report() const
{
	if (!Plan.IsValid())
	{
		return TEXT("no plan");
	}
	int32 Num[4] = {0, 0, 0, 0}, Shut = 0;
	for (const EDHDeckRoom S : States)
	{
		++Num[int32(S)];
	}
	for (const FDHDeckDoor& D : Plan->Doors)
	{
		Shut += IsShut(D.Lock) ? 1 : 0;
	}
	FString Names;
	for (const FDHDeck& D : Plan->Decks)
	{
		Names += (Names.IsEmpty() ? TEXT("") : TEXT(", ")) + D.Name.ToString();
	}
	const FString Aimed = FString::Printf(TEXT("goal %s \"%s\", way %d, small map %.2f ms; "), Goal == INDEX_NONE ? TEXT("-") : *Plan->Rooms[Goal].Id.ToString(), *GoalLine.ToString(), Way.Num(), Cost);
	return Aimed + FString::Printf(TEXT("on %d, deck %d, room %s, rooms %d: unknown %d seen %d entered %d done %d, doors %d (shut %d), links %d, vents %d, chests %d; decks: %s"), IsOn() ? 1 : 0, Deck + 1, Room == INDEX_NONE ? TEXT("-") : *Plan->Rooms[Room].Id.ToString(),
		Plan->Rooms.Num(), Num[0], Num[1], Num[2], Num[3], Plan->Doors.Num(), Shut, Plan->Links.Num(), Plan->Vents.Num(), Plan->Chests.Num(), *Names);
}

#undef LOCTEXT_NAMESPACE
