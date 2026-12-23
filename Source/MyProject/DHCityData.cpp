#include "DHCityData.h"

#include "Dom/JsonObject.h"
#include "Misc/FileHelper.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

bool UDHCityData::Ground(double X, double Y, double& Z) const
{
	const double U = (X - Center.X) * 0.01 + 560.0 - 0.5, V = (Y - Center.Y) * 0.01 + 560.0 - 0.5;
	const int32 I = FMath::FloorToInt32(U), J = FMath::FloorToInt32(V);
	if (I < 0 || J < 0 || I >= WalkSide - 1 || J >= WalkSide - 1 || Walk.Num() != WalkSide * WalkSide)
	{
		return false;
	}
	const double Fu = U - I, Fv = V - J;
	const uint16* P = Walk.GetData() + J * WalkSide + I;
	const double H = (P[0] * (1 - Fu) + P[1] * Fu) * (1 - Fv) + (P[WalkSide] * (1 - Fu) + P[WalkSide + 1] * Fu) * Fv;
	Z = (H / 256.0 - 64.0) * 100.0;
	return true;
}

FString UDHCityData::ReadPlan(const FString& JsonFile, const FString& WalkFile)
{
#if WITH_EDITOR
	FString Text;
	TArray<uint8> Raw;
	TSharedPtr<FJsonObject> Root;
	if (!FFileHelper::LoadFileToString(Text, *JsonFile) || !FFileHelper::LoadFileToArray(Raw, *WalkFile) || Raw.Num() != WalkSide * WalkSide * 2
		|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root.IsValid())
	{
		return TEXT("the plan could not be read");
	}
	Modify();
	Walk.SetNumUninitialized(WalkSide * WalkSide);
	FMemory::Memcpy(Walk.GetData(), Raw.GetData(), Raw.Num());
	const TArray<TSharedPtr<FJsonValue>>& C = Root->GetArrayField(TEXT("center"));
	Center = FVector2D(C[0]->AsNumber() * 100.0, C[1]->AsNumber() * 100.0);
	const auto World = [this](double X, double Y) { return FVector2D(Center.X + X * 100.0, Center.Y + Y * 100.0); };
	const auto Which = [](const FString& S, std::initializer_list<const TCHAR*> Names) { int32 I = 0; for (const TCHAR* N : Names) { if (S == N) { return I; } ++I; } return 0; };

	Nodes.Reset();
	for (const TSharedPtr<FJsonValue>& V : Root->GetArrayField(TEXT("nodes")))
	{
		const FVector2D P = World(V->AsArray()[0]->AsNumber(), V->AsArray()[1]->AsNumber());
		double Z = 0;
		Ground(P.X, P.Y, Z);
		Nodes.Add(FVector(P, Z));
	}
	Edges.Reset();
	for (const TSharedPtr<FJsonValue>& V : Root->GetArrayField(TEXT("edges")))
	{
		const TArray<TSharedPtr<FJsonValue>>& E = V->AsArray();
		FDHCityEdge& N = Edges.AddDefaulted_GetRef();
		N.A = int32(E[0]->AsNumber());
		N.B = int32(E[1]->AsNumber());
		N.Near = float(E[2]->AsNumber() * 100.0);
		N.Far = float(E[3]->AsNumber() * 100.0);
	}
	Spots.Reset();
	for (const TSharedPtr<FJsonValue>& V : Root->GetArrayField(TEXT("spots")))
	{
		const TSharedPtr<FJsonObject>& O = V->AsObject();
		FDHCitySpot& S = Spots.AddDefaulted_GetRef();
		S.At = FVector(World(O->GetNumberField(TEXT("x")), O->GetNumberField(TEXT("y"))), O->GetNumberField(TEXT("z")) * 100.0);
		S.Yaw = float(O->GetNumberField(TEXT("yaw")));
		S.Seat = float(O->GetNumberField(TEXT("h")) * 100.0);
		S.Group = int32(O->GetNumberField(TEXT("g")));
		S.Node = int32(O->GetNumberField(TEXT("n")));
		S.Kind = EDHSpot(Which(O->GetStringField(TEXT("k")), {TEXT("stand"), TEXT("talk"), TEXT("sit"), TEXT("stool"), TEXT("sell"), TEXT("buy"), TEXT("work"), TEXT("carry"), TEXT("guard"), TEXT("look"), TEXT("board")}));
		S.Quarter = EDHQuarter(Which(O->GetStringField(TEXT("q")), {TEXT("core"), TEXT("terrace"), TEXT("gate"), TEXT("bazaar"), TEXT("south"), TEXT("works"), TEXT("mil"), TEXT("old")}));
		S.Goods = uint8(Which(O->GetStringField(TEXT("s")), {TEXT("jars"), TEXT("cloth"), TEXT("food"), TEXT("parts"), TEXT("fruit")}));
		double Stay = 0;
		FString Role;
		S.bStay = O->TryGetNumberField(TEXT("st"), Stay) && Stay > 0;
		S.bWorker = O->TryGetStringField(TEXT("r"), Role) && Role == TEXT("worker");
	}
	Marks.Reset();
	const TArray<TSharedPtr<FJsonValue>>* Known = nullptr;
	if (Root->TryGetArrayField(TEXT("marks"), Known))
	{
		for (const TSharedPtr<FJsonValue>& V : *Known)
		{
			const TSharedPtr<FJsonObject>& O = V->AsObject();
			FDHCityMark& M = Marks.AddDefaulted_GetRef();
			M.Name = FName(*O->GetStringField(TEXT("n")));
			M.At = FVector(World(O->GetNumberField(TEXT("x")), O->GetNumberField(TEXT("y"))), O->GetNumberField(TEXT("z")) * 100.0);
			M.Yaw = float(O->GetNumberField(TEXT("yaw")));
		}
	}
	Places.Reset();
	for (const TSharedPtr<FJsonValue>& V : Root->GetArrayField(TEXT("poi")))
	{
		const TSharedPtr<FJsonObject>& O = V->AsObject();
		FDHCityPlace& P = Places.AddDefaulted_GetRef();
		P.Name = FText::FromString(O->GetStringField(TEXT("n")));
		P.At = World(O->GetNumberField(TEXT("x")), O->GetNumberField(TEXT("y")));
		P.Kind = EDHPlace(Which(O->GetStringField(TEXT("k")), {TEXT("square"), TEXT("civic"), TEXT("shop"), TEXT("inn"), TEXT("work"), TEXT("mil"), TEXT("tram"), TEXT("home"), TEXT("gate")}));
	}
	Rail.Reset();
	for (const TSharedPtr<FJsonValue>& V : Root->GetArrayField(TEXT("tram")))
	{
		const TArray<TSharedPtr<FJsonValue>>& E = V->AsArray();
		Rail.Add(FVector(World(E[0]->AsNumber(), E[1]->AsNumber()), E[2]->AsNumber() * 100.0));
	}
	RailLength = float(Root->GetNumberField(TEXT("ring")) * 100.0);
	Stops.Reset();
	for (const TSharedPtr<FJsonValue>& V : Root->GetArrayField(TEXT("stops")))
	{
		const TSharedPtr<FJsonObject>& O = V->AsObject();
		FDHTramStop& S = Stops.AddDefaulted_GetRef();
		S.Name = O->GetStringField(TEXT("n"));
		S.Along = float(O->GetNumberField(TEXT("d")) * 100.0);
		S.At = FTransform(FRotator(0, O->GetNumberField(TEXT("yaw")), 0), FVector(World(O->GetNumberField(TEXT("px")), O->GetNumberField(TEXT("py"))), O->GetNumberField(TEXT("pz")) * 100.0));
	}
	Stops.Sort([](const FDHTramStop& A, const FDHTramStop& B) { return A.Along < B.Along; });
	MarkPackageDirty();
	return FString::Printf(TEXT("%d points, %d ways, %d spots, %d places, %d of rail, %d stops"), Nodes.Num(), Edges.Num(), Spots.Num(), Places.Num(), Rail.Num(), Stops.Num());
#else
	return FString();
#endif
}
