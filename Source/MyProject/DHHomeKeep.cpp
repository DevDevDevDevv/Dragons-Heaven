#include "DHHomeKeep.h"

#include "DHProgress.h"
#include "Engine/World.h"

void UDHHomeKeep::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	Book = Collection.InitializeDependency<UDHSaveSubsystem>();
	Book->OnNewGame.AddWeakLambda(this, [this] { OnReset.Broadcast(); });
}

UDHHomeKeep* UDHHomeKeep::Get(const UObject* Context)
{
	return UDHSaveSubsystem::Of<UDHHomeKeep>(Context);
}

const FDHHomeRecord& UDHHomeKeep::Home(FName Id) const
{
	static const FDHHomeRecord None;
	const FDHHomeRecord* H = Book->Data().Homes.Find(Id);
	return H ? *H : None;
}

void UDHHomeKeep::Put(FName Home, const FDHPlacedPiece& Piece)
{
	if (Home.IsNone() || Piece.Id.IsNone() || !Piece.Key.IsValid())
	{
		return;
	}
	FDHHomeRecord& H = Book->Data().Homes.FindOrAdd(Home);
	H.Removed.Remove(Piece.Key);
	if (FDHPlacedPiece* Old = H.Placed.FindByPredicate([&Piece](const FDHPlacedPiece& P) { return P.Key == Piece.Key; }))
	{
		*Old = Piece;
	}
	else
	{
		H.Placed.Add(Piece);
	}
	Book->Touch();
}

void UDHHomeKeep::Take(FName Home, const FGuid& Key, bool bCameWith)
{
	if (Home.IsNone() || !Key.IsValid())
	{
		return;
	}
	FDHHomeRecord& H = Book->Data().Homes.FindOrAdd(Home);
	H.Placed.RemoveAll([&Key](const FDHPlacedPiece& P) { return P.Key == Key; });
	if (bCameWith)
	{
		H.Removed.AddUnique(Key);
	}
	Book->Touch();
}

void UDHHomeKeep::Clear(FName Home)
{
	if (Book->Data().Homes.Remove(Home) > 0)
	{
		Book->Touch();
		OnReset.Broadcast();
	}
}

int32 UDHHomeKeep::Count(FName Piece) const
{
	int32 N = 0;
	for (const TPair<FName, FDHHomeRecord>& H : Book->Data().Homes)
	{
		for (const FDHPlacedPiece& P : H.Value.Placed)
		{
			N += P.Id == Piece;
		}
	}
	return N;
}

FString UDHHomeKeep::TestPut(FName Home, FName Piece, FVector At, float Yaw)
{
	FDHPlacedPiece P;
	P.Key = FGuid::NewGuid();
	P.Id = Piece;
	P.At = At;
	P.Yaw = Yaw;
	Put(Home, P);
	return P.Key.ToString();
}

FString UDHHomeKeep::Report() const
{
	FString S;
	for (const TPair<FName, FDHHomeRecord>& H : Book->Data().Homes)
	{
		S += FString::Printf(TEXT("%s: %d put, %d gone;"), *H.Key.ToString(), H.Value.Placed.Num(), H.Value.Removed.Num());
		for (const FDHPlacedPiece& P : H.Value.Placed)
		{
			S += FString::Printf(TEXT(" %s (%.1f %.1f %.1f) %.1f"), *P.Id.ToString(), P.At.X, P.At.Y, P.At.Z, P.Yaw);
		}
		S += TEXT("\n");
	}
	return S.IsEmpty() ? TEXT("no home has been changed") : S;
}
