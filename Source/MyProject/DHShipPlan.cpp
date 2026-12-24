#include "DHShipPlan.h"

#include "Algo/Reverse.h"
#include "Dom/JsonObject.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

DEFINE_LOG_CATEGORY_STATIC(LogDHShipPlan, Log, All);

using FJson = TSharedPtr<FJsonObject>;
using FJsonRow = TArray<TSharedPtr<FJsonValue>>;

namespace DHShipRead
{
	static const FJsonRow Empty;

	static const FJsonRow& Row(const FJson& O, const TCHAR* Key)
	{
		const FJsonRow* R = nullptr;
		return O.IsValid() && O->TryGetArrayField(Key, R) ? *R : Empty;
	}

	static FName Name(const FJson& O, const TCHAR* Key)
	{
		FString S;
		return O.IsValid() && O->TryGetStringField(Key, S) && !S.IsEmpty() ? FName(*S) : NAME_None;
	}

	static FString Words(const FJson& O, const TCHAR* Key)
	{
		FString S;
		if (O.IsValid())
		{
			O->TryGetStringField(Key, S);
		}
		return S;
	}

	static double Num(const FJson& O, const TCHAR* Key, double Else = 0.)
	{
		double V = Else;
		return O.IsValid() && O->TryGetNumberField(Key, V) ? V : Else;
	}

	static double At(const FJsonRow& R, int32 I) { return R.IsValidIndex(I) ? R[I]->AsNumber() : 0.; }

	/** Metres to cm. */
	static FVector Point(const FJsonRow& R) { return FVector(At(R, 0), At(R, 1), At(R, 2)) * 100.; }

	static FJson Obj(const FJson& O, const TCHAR* Key)
	{
		const FJson* P = nullptr;
		return O.IsValid() && O->TryGetObjectField(Key, P) ? *P : FJson();
	}

	static FDHShipLock Lock(const FJson& O)
	{
		FDHShipLock L;
		if (const FJson P = Obj(O, TEXT("lock")))
		{
			L.Id = Name(P, TEXT("id"));
			L.Pins = int32(Num(P, TEXT("pins")));
			L.Key = Name(P, TEXT("key"));
			L.Bolt = Name(P, TEXT("bolt"));
		}
		return L;
	}

	static void People(const FJson& O, FDHShipPlan::FGround& G)
	{
		TMap<FName, int32> Index;
		for (const auto& V : Row(O, TEXT("places")))
		{
			const FJson P = V->AsObject();
			FDHShipPlace& Q = G.Places.AddDefaulted_GetRef();
			Q.Id = Name(P, TEXT("id"));
			Q.Room = Name(P, TEXT("room"));
			Q.Duty = Name(P, TEXT("duty"));
			Q.At = Point(Row(P, TEXT("at")));
			Q.Yaw = Num(P, TEXT("yaw"));
			Index.Add(Q.Id, G.Places.Num() - 1);
		}
		for (const auto& V : Row(O, TEXT("crew")))
		{
			const FJson P = V->AsObject();
			FDHCrewMan& M = G.Crew.AddDefaulted_GetRef();
			M.Id = Name(P, TEXT("id"));
			M.Unit = Name(P, TEXT("unit"));
			M.Zone = Name(P, TEXT("zone"));
			M.With = Name(P, TEXT("with"));
			const FJsonRow& Side = Row(P, TEXT("side"));
			M.Side = FVector2D(At(Side, 0), At(Side, 1)) * 100.;
			for (const auto& T : Row(P, TEXT("tour")))
			{
				const FJson S = T->AsObject();
				FDHCrewStop& Stop = M.Tour.AddDefaulted_GetRef();
				const int32* Found = Index.Find(Name(S, TEXT("place")));
				Stop.Place = Found ? *Found : 0;
				Stop.Duty = Name(S, TEXT("duty"));
				const FJsonRow& Secs = Row(S, TEXT("secs"));
				Stop.Seconds = FVector2D(At(Secs, 0), At(Secs, 1));
				for (const auto& W : Row(S, TEXT("way")))
				{
					Stop.Way.Add(Point(W->AsArray()));
				}
			}
		}
		for (const auto& V : Row(O, TEXT("zones")))
		{
			const FJson P = V->AsObject();
			FDHShipZone& Z = G.Zones.AddDefaulted_GetRef();
			Z.Id = Name(P, TEXT("id"));
			Z.Name = Words(P, TEXT("name"));
			for (const auto& B : Row(P, TEXT("beside")))
			{
				Z.Beside.Add(FName(*B->AsString()));
			}
		}
	}
}

// ---------------------------------------------------------------------------------------------- the file
const FDHShipPlan& FDHShipPlan::Get()
{
	static FDHShipPlan Plan;
	static bool bRead = false;
	if (!bRead)
	{
		bRead = true;
		if (!Plan.Read())
		{
			UE_LOG(LogDHShipPlan, Error, TEXT("The plan of the airship cannot be read: run ArtCollection/Tools/dh_ship/plan.py"));
		}
	}
	return Plan;
}

bool FDHShipPlan::Read()
{
	using namespace DHShipRead;
	const FString Dir = FPaths::ProjectContentDir() / TEXT("DragonsHeaven/Data/");
	FString Text;
	FJson O;
	if (!FFileHelper::LoadFileToString(Text, *(Dir + TEXT("airship.json"))) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), O) || !O.IsValid())
	{
		return false;
	}
	for (const auto& V : Row(O, TEXT("rooms")))
	{
		const FJson P = V->AsObject();
		FDHShipRoom& R = Rooms.AddDefaulted_GetRef();
		R.Id = Name(P, TEXT("id"));
		R.Zone = Name(P, TEXT("zone"));
		R.Use = Name(P, TEXT("use"));
		R.Name = Words(P, TEXT("name"));
		R.Light = Num(P, TEXT("light"), 1.);
		const FJsonRow& B = Row(P, TEXT("box"));
		const double Z = Num(P, TEXT("z"));
		R.Box = FBox(FVector(At(B, 0), At(B, 1), Z) * 100., FVector(At(B, 2), At(B, 3), Z + Num(P, TEXT("h"))) * 100.);
		R.bOptional = P->HasField(TEXT("optional"));
		for (const auto& Q : Row(P, TEXT("outline")))
		{
			R.Outline.Add(FVector2D(Point(Q->AsArray())));
		}
		for (const auto& Q : Row(P, TEXT("up")))
		{
			const FJsonRow& U = Q->AsArray();
			R.Up.Add(FBox(FVector(At(U, 0), At(U, 1), Z) * 100., FVector(At(U, 2), At(U, 3), At(U, 4)) * 100.));
		}
		for (const auto& Q : Row(P, TEXT("levels")))
		{
			R.Levels.Add(Num(Q->AsObject(), TEXT("z")) * 100.);
		}
	}
	for (const auto& V : Row(O, TEXT("keys")))
	{
		const FJson P = V->AsObject();
		FDHShipKey& K = Keys.AddDefaulted_GetRef();
		K.Id = Name(P, TEXT("id"));
		K.Room = Name(P, TEXT("room"));
		K.Name = Words(P, TEXT("name"));
		K.At = Point(Row(P, TEXT("at")));
		for (const auto& Q : Row(P, TEXT("opens")))
		{
			K.Opens.Add(FName(*Q->AsString()));
		}
	}
	for (const auto& V : Row(O, TEXT("checkpoints")))
	{
		Checkpoints.Add({Name(V->AsObject(), TEXT("room")), Words(V->AsObject(), TEXT("name"))});
	}
	People(O, Ship);
	for (const auto& V : Row(O, TEXT("doors")))
	{
		const FJson P = V->AsObject();
		FDHShipDoor& D = Ship.Doors.AddDefaulted_GetRef();
		D.Id = Name(P, TEXT("id"));
		D.A = Name(P, TEXT("a"));
		D.B = Name(P, TEXT("b"));
		D.Kind = Name(P, TEXT("kind"));
		D.From = Point(Row(P, TEXT("from")));
		D.To = Point(Row(P, TEXT("to")));
		D.bAlongX = Words(P, TEXT("along")) == TEXT("x");
		D.Width = Num(P, TEXT("w")) * 100.;
		D.Height = Num(P, TEXT("h")) * 100.;
		D.Lock = Lock(P);
	}
	for (const auto& V : Row(O, TEXT("stairs")))
	{
		const FJson P = V->AsObject();
		FDHShipStair& S = Ship.Walk.Stairs.AddDefaulted_GetRef();
		S.Id = Name(P, TEXT("id"));
		const FJsonRow& B = Row(P, TEXT("box"));
		const FJsonRow& Fl = Row(P, TEXT("floors"));
		S.Box = FBox(FVector(At(B, 0), At(B, 1), At(Fl, 0)) * 100., FVector(At(B, 2), At(B, 3), Num(P, TEXT("top"))) * 100.);
		// up the middle of every flight: the first goes away from the doors, the next one comes back beside it
		const bool bFlip = P->HasField(TEXT("flip")) && P->GetBoolField(TEXT("flip"));
		const double Near = bFlip ? S.Box.Max.X - 90. : S.Box.Min.X + 90., Off = bFlip ? S.Box.Min.X + 90. : S.Box.Max.X - 90.;
		const FJsonRow& Flights = Row(P, TEXT("flights"));
		for (int32 I = 0; I < Flights.Num(); ++I)
		{
			const FJsonRow& F = Flights[I]->AsArray();
			const bool bOut = I % 2 == 0;
			const double Y = bOut ? S.Box.Min.Y + 160. : S.Box.Max.Y - 160., Slope = 90.;
			const double A = bOut ? Near : Off, C = bOut ? Off : Near, Sign = C > A ? 1. : -1.;
			S.Line.Add(FVector(A, Y, At(F, 0) * 100.));
			S.Line.Add(FVector(A + Sign * Slope, Y, At(F, 0) * 100.));
			S.Line.Add(FVector(C - Sign * Slope, Y, At(F, 1) * 100.));
			S.Line.Add(FVector(C, Y, At(F, 1) * 100.));
		}
		double Sum = 0.;
		for (int32 I = 0; I < S.Line.Num(); ++I)
		{
			Sum += I ? FVector::Dist(S.Line[I], S.Line[I - 1]) : 0.;
			S.Far.Add(Sum);
		}
		for (const auto& W : Row(P, TEXT("doors")))
		{
			const FJson E = W->AsObject();
			FDHShipStair::FEnd& End = S.Ends.AddDefaulted_GetRef();
			End.Room = Name(E, TEXT("room"));
			End.In = Point(Row(E, TEXT("in")));
			double Best = 1e9;
			for (int32 I = 0; I < S.Line.Num(); ++I)
			{
				if (const double D = FVector::Dist(S.Line[I], End.In) + FMath::Abs(S.Line[I].Z - End.In.Z) * 10.; D < Best)
				{
					Best = D;
					End.Along = S.Far[I];
				}
			}
			FDHShipDoor& D = Ship.Doors.AddDefaulted_GetRef();
			D.Id = Name(E, TEXT("id"));
			D.A = S.Id;
			D.B = End.Room;
			D.Kind = TEXT("slide");
			D.bStair = true;
			D.From = Point(Row(E, TEXT("from")));
			D.To = Point(Row(E, TEXT("to")));
			D.bAlongX = Words(E, TEXT("along")) == TEXT("x");
			D.Width = Num(E, TEXT("w")) * 100.;
			D.Height = Num(E, TEXT("h")) * 100.;
			D.Lock = Lock(E);
		}
	}
	for (const auto& V : Row(O, TEXT("flights")))
	{
		const FJson P = V->AsObject();
		FDHShipStair& S = Ship.Walk.Stairs.AddDefaulted_GetRef();
		S.Id = Name(P, TEXT("id"));
		S.bOpen = true;
		const FJsonRow& In = Row(P, TEXT("in"));
		if (In.Num() < 2)
		{
			Ship.Walk.Stairs.Pop();
			continue;
		}
		S.Line = {Point(In[0]->AsArray()), Point(Row(P, TEXT("from"))), Point(Row(P, TEXT("to"))), Point(In[1]->AsArray())};
		double Sum = 0.;
		for (int32 I = 0; I < 4; ++I)
		{
			Sum += I ? FVector::Dist(S.Line[I], S.Line[I - 1]) : 0.;
			S.Far.Add(Sum);
		}
		const FVector Side = FVector::CrossProduct((S.Line[2] - S.Line[1]).GetSafeNormal2D(), FVector::UpVector) * Num(P, TEXT("w")) * 50.;
		for (const FVector& Q : {S.Line[1] - Side, S.Line[1] + Side, S.Line[2] - Side, S.Line[2] + Side})
		{
			S.Box += Q;
		}
		for (int32 I = 0; I < 2; ++I)
		{
			S.Ends.Add({Name(P, TEXT("room")), S.Line[I * 3], S.Far[I * 3]});
		}
	}
	for (const auto& V : Row(O, TEXT("lifts")))
	{
		const FJson P = V->AsObject();
		FDHShipLift& L = Lifts.AddDefaulted_GetRef();
		L.Id = Name(P, TEXT("id"));
		L.Name = Words(P, TEXT("name"));
		const FJsonRow& A = Row(P, TEXT("at"));
		L.At = FVector2D(At(A, 0), At(A, 1)) * 100.;
		L.Size = FVector2D(Num(P, TEXT("l")), Num(P, TEXT("w"))) * 100.;
		L.Speed = Num(P, TEXT("speed"), 1.6) * 100.;
		for (const auto& F : Row(P, TEXT("floors")))
		{
			L.Floors.Add(F->AsNumber() * 100.);
		}
		for (const auto& R : Row(P, TEXT("rooms")))
		{
			L.Rooms.Add(FName(*R->AsString()));
		}
	}
	for (const auto& V : Row(O, TEXT("ladders")))
	{
		const FJson P = V->AsObject();
		FDHShipLadder& L = Ladders.AddDefaulted_GetRef();
		L.Id = Name(P, TEXT("id"));
		L.A = Name(P, TEXT("a"));
		L.B = Name(P, TEXT("b"));
		const FJsonRow& A = Row(P, TEXT("at"));
		const FJsonRow& Z = Row(P, TEXT("z"));
		L.Low = FVector(At(A, 0), At(A, 1), At(Z, 0)) * 100.;
		L.High = FVector(At(A, 0), At(A, 1), At(Z, 1)) * 100.;
		L.Yaw = Num(P, TEXT("yaw"));
		L.Lock = Lock(P);
		for (const auto& Q : Row(P, TEXT("stops")))
		{
			L.Stops.Add(Q->AsNumber() * 100.);
		}
	}
	for (const auto& V : Row(O, TEXT("vents")))
	{
		const FJson P = V->AsObject();
		FDHShipVent& N = Vents.AddDefaulted_GetRef();
		N.Id = Name(P, TEXT("id"));
		for (const auto& Q : Row(P, TEXT("points")))
		{
			N.Points.Add(Point(Q->AsArray()));
		}
		for (const auto& Q : Row(P, TEXT("lines")))
		{
			N.Lines.Add(FIntPoint(int32(At(Q->AsArray(), 0)), int32(At(Q->AsArray(), 1))));
		}
		for (const auto& Q : Row(P, TEXT("openings")))
		{
			const FJson E = Q->AsObject();
			FDHShipVent::FOpening& D = N.Openings.AddDefaulted_GetRef();
			D.Point = int32(Num(E, TEXT("point")));
			D.Room = Name(E, TEXT("room"));
			const FJsonRow& W = Row(E, TEXT("out"));
			D.Out = FVector2D(At(W, 0), At(W, 1));
			D.Wall = Point(Row(E, TEXT("wall")));
			D.Floor = Point(Row(E, TEXT("floor")));
			D.bBolted = E->GetBoolField(TEXT("bolted"));
		}
	}
	const auto Chest = [this](const FJson& P, bool bStation)
	{
		FDHShipChest& C = Chests.AddDefaulted_GetRef();
		C.Id = Name(P, TEXT("id"));
		C.Table = Name(P, TEXT("table"));
		C.Paper = Name(P, TEXT("paper"));
		C.Room = Name(P, TEXT("room"));
		C.At = Point(Row(P, TEXT("at")));
		C.Yaw = Num(P, TEXT("yaw"));
		C.bStation = bStation;
	};
	for (const auto& V : Row(O, TEXT("chests")))
	{
		Chest(V->AsObject(), false);
	}
	for (const auto& V : Row(O, TEXT("ways")))
	{
		const FJson P = V->AsObject();
		FDHShipWayIn& W = WaysIn.AddDefaulted_GetRef();
		W.Id = Name(P, TEXT("id"));
		W.Room = Name(P, TEXT("room"));
		W.Kind = Name(P, TEXT("kind"));
		W.Name = Words(P, TEXT("name"));
		W.At = Point(Row(P, TEXT("at")));
		W.Out = Point(Row(P, TEXT("out")));
		W.Width = Num(P, TEXT("w")) * 100.;
		W.Height = Num(P, TEXT("h")) * 100.;
	}

	// ---- the station
	const FJson S = Obj(O, TEXT("station"));
	StationAt = Point(Row(S, TEXT("at")));
	StationHalf = FVector2D(At(Row(S, TEXT("half")), 0), At(Row(S, TEXT("half")), 1)) * 100.;
	People(S, Station);
	for (const auto& V : Row(S, TEXT("doors")))
	{
		const FJson P = V->AsObject();
		FDHShipDoor& D = Station.Doors.AddDefaulted_GetRef();
		D.Id = Name(P, TEXT("id"));
		D.A = Name(P, TEXT("building"));
		D.From = D.To = Point(Row(P, TEXT("at")));
		D.bAlongX = Words(P, TEXT("along")) == TEXT("x");
		D.Width = Num(P, TEXT("w")) * 100.;
		D.Height = Num(P, TEXT("h")) * 100.;
		D.Kind = D.Width > 350.f ? FName(TEXT("gate")) : FName(TEXT("slide"));
		D.Lock = Lock(P);
	}
	if (const FJson A = Obj(S, TEXT("areas")))
	{
		for (const auto& [Key, V] : A->Values)
		{
			TArray<FBox>& Boxes = Areas.Add(FName(*FString(Key)));
			for (const auto& B : V->AsArray())
			{
				const FJsonRow& R = B->AsArray();
				Boxes.Add(FBox(FVector(At(R, 0), At(R, 1), -3.) * 100., FVector(At(R, 2), At(R, 3), 30.) * 100.));
			}
		}
	}
	for (const auto& V : Row(S, TEXT("searchlights")))
	{
		const FJson P = V->AsObject();
		FDHSearchlight& L = Searchlights.AddDefaulted_GetRef();
		L.Id = Name(P, TEXT("id"));
		L.Zone = Name(P, TEXT("zone"));
		L.At = Point(Row(P, TEXT("at")));
		L.Seconds = Num(P, TEXT("secs"), 25.);
		L.Radius = Num(P, TEXT("r"), 6.) * 100.;
		for (const auto& Q : Row(P, TEXT("path")))
		{
			L.Path.Add(FVector2D(Point(Q->AsArray())));
		}
	}
	for (const auto& V : Row(S, TEXT("buildings")))
	{
		const FJson P = V->AsObject();
		const FJsonRow& B = Row(P, TEXT("box"));
		Houses.Emplace(FBox(FVector(At(B, 0), At(B, 1), -1.) * 100., FVector(At(B, 2), At(B, 3), Num(P, TEXT("h"), 5.)) * 100.), float(Num(P, TEXT("light"), 0.5)));
	}
	for (const auto& V : Row(S, TEXT("chests")))
	{
		Chest(V->AsObject(), true);
	}
	for (const auto& V : Row(S, TEXT("switches")))
	{
		const FJson P = V->AsObject();
		FDHStationSwitch& W = Switches.AddDefaulted_GetRef();
		W.Id = Name(P, TEXT("id"));
		W.Name = Words(P, TEXT("name"));
		W.At = Point(Row(P, TEXT("at")));
		W.Yaw = Num(P, TEXT("yaw"));
	}
	for (const auto& V : Row(S, TEXT("hides")))
	{
		const FJsonRow& R = V->AsArray();
		Hides.Add(FVector4(At(R, 0) * 100., At(R, 1) * 100., 0., At(R, 2) * 100.));
	}
	for (const auto& V : Row(S, TEXT("cameras")))
	{
		const FJson P = V->AsObject();
		FDHWatchCamera& C = Cameras.AddDefaulted_GetRef();
		C.Id = Name(P, TEXT("id"));
		C.Zone = Name(P, TEXT("zone"));
		C.At = Point(Row(P, TEXT("at")));
		C.Yaw = Num(P, TEXT("yaw"));
		C.Arc = Num(P, TEXT("arc"), 70.);
		C.Seconds = Num(P, TEXT("secs"), 12.);
		C.Range = Num(P, TEXT("range"), 25.) * 100.;
	}
	for (const auto& V : Row(S, TEXT("routes")))
	{
		const FJson P = V->AsObject();
		FDHStationWay& W = Routes.AddDefaulted_GetRef();
		W.Id = Name(P, TEXT("id"));
		W.Way = Name(P, TEXT("way"));
		W.Name = Words(P, TEXT("name"));
		for (const auto& Q : Row(P, TEXT("walk")))
		{
			W.Walk.Add(FVector2D(Point(Q->AsArray())));
		}
	}

	// ---- what is said
	const FJson T = Obj(O, TEXT("talk"));
	const FJson Play = Obj(T, TEXT("scene"));
	for (const auto& V : Row(Play, TEXT("lines")))
	{
		const FJson P = V->AsObject();
		FDHShipLine& L = Scene.AddDefaulted_GetRef();
		L.Who = Name(P, TEXT("who"));
		L.Cue = Name(P, TEXT("cue"));
		L.Text = FText::FromString(Words(P, TEXT("text")));
		L.Seconds = Num(P, TEXT("secs"), 3.);
	}
	if (const FJson W = Obj(Play, TEXT("speakers")))
	{
		for (const auto& [Key, V] : W->Values)
		{
			Speakers.Add(FName(*FString(Key)), FText::FromString(Words(V->AsObject(), TEXT("name"))));
		}
	}
	if (const FJson W = Obj(T, TEXT("chat")))
	{
		for (const auto& [Key, V] : W->Values)
		{
			TArray<TArray<FText>>& All = Chat.Add(FName(*FString(Key)));
			for (const auto& Q : V->AsArray())
			{
				TArray<FText>& One = All.AddDefaulted_GetRef();
				for (const auto& L : Q->AsArray())
				{
					One.Add(FText::FromString(L->AsString()));
				}
			}
		}
	}
	if (const FJson W = Obj(T, TEXT("calls")))
	{
		for (const auto& [Key, V] : W->Values)
		{
			Calls.Add(FName(*FString(Key)), FText::FromString(V->AsString()));
		}
	}

	// ---- the ground
	const FJson G = Obj(O, TEXT("walk"));
	TArray<uint8> Bytes;
	if (!FFileHelper::LoadFileToArray(Bytes, *(Dir + TEXT("airship_walk.bin"))))
	{
		return false;
	}
	int32 At_ = 0;
	const auto Lay = [&](FDHWalk& W, const FJsonRow& R, const TArray<double>& Z)
	{
		W.Cell = Num(G, TEXT("cell"), 0.5) * 100.;
		W.X0 = At(R, 0) * 100.;
		W.Y0 = At(R, 1) * 100.;
		W.NX = int32(At(R, 2));
		W.NY = int32(At(R, 3));
		const int32 Size = (W.NX * W.NY + 7) / 8;
		for (const double H : Z)
		{
			FDHWalk::FFloor& F = W.Floors.AddDefaulted_GetRef();
			F.Z = H;
			F.Bits.SetNumZeroed(Size);
			if (At_ + Size <= Bytes.Num())
			{
				FMemory::Memcpy(F.Bits.GetData(), Bytes.GetData() + At_, Size);
			}
			At_ += Size;
		}
		W.Label();
	};
	TArray<double> Levels;
	for (const auto& V : Row(G, TEXT("floors")))
	{
		Levels.Add(V->AsNumber() * 100.);
	}
	Lay(Ship.Walk, Row(G, TEXT("ship")), Levels);
	Lay(Station.Walk, Row(G, TEXT("station")), {0.});

	// ---- the boxes
	FJson B;
	if (FFileHelper::LoadFileToString(Text, *(Dir + TEXT("airship_solid.json"))) && FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), B) && B.IsValid())
	{
		if (const FJson Groups = Obj(B, TEXT("groups")))
		{
			for (const auto& [KeyText, V] : Groups->Values)
			{
				const FString Key(KeyText);
				TArray<FDHShipBox>& All = (Key == TEXT("Station") || Key == TEXT("Gangways") ? Station : Ship).Solid.Add(FName(*Key));
				for (const auto& Q : V->AsArray())
				{
					const FJsonRow& R = Q->AsArray();
					FDHShipBox& X = All.AddDefaulted_GetRef();
					X.At = Point(R);
					X.Size = FVector(At(R, 3), At(R, 4), At(R, 5)) * 100.;
					X.Pitch = At(R, 6);
					X.Yaw = At(R, 7);
					X.Kind = uint8(FMath::Clamp(int32(At(R, 8)), 0, int32(DHShipSolid::Num) - 1));
					X.bThin = R.Num() > 9;
				}
				// which of them belong to which room: so many of this one, then so many of that one
				int32 I = 0;
				for (const auto& Q : Row(Obj(B, TEXT("runs")), *Key))
				{
					const FJsonRow& Run = Q->AsArray();
					const FName Of = Run.Num() > 1 ? FName(*Run[0]->AsString()) : NAME_None;
					for (int32 N = int32(At(Run, 1)); N > 0 && All.IsValidIndex(I); --N)
					{
						All[I++].Of = Of;
					}
				}
			}
		}
	}
	UE_LOG(LogDHShipPlan, Display, TEXT("Airship: %d rooms, %d doors, %d places, %d people; station: %d people"), Rooms.Num(), Ship.Doors.Num(), Ship.Places.Num(), Ship.Crew.Num(), Station.Crew.Num());
	return true;
}

bool FDHShipRoom::Holds(const FVector& Local, double Slack) const
{
	const FVector Out(Slack, Slack, Slack ? 60. : 0.);
	return Box.ExpandBy(Out).IsInsideOrOn(Local) || Up.ContainsByPredicate([&](const FBox& B) { return B.ExpandBy(Out).IsInsideOrOn(Local); });
}

const FDHShipRoom* FDHShipPlan::RoomAt(const FVector& Local) const
{
	// a little under the floor still counts, for feet are not exact; the true shape first, then whoever has it in its box
	const FVector P = Local + FVector(0, 0, 30);
	const FDHShipRoom* Near = nullptr;
	for (const FDHShipRoom& R : Rooms)
	{
		if (!R.Holds(P, 25.))
		{
			continue;
		}
		bool bIn = false;
		for (int32 I = 0, J = R.Outline.Num() - 1; I < R.Outline.Num(); J = I++)
		{
			const FVector2D &A = R.Outline[I], &B = R.Outline[J];
			if ((A.Y > P.Y) != (B.Y > P.Y) && P.X < (B.X - A.X) * (P.Y - A.Y) / (B.Y - A.Y) + A.X)
			{
				bIn = !bIn;
			}
		}
		if (bIn && R.Holds(P))
		{
			return &R;
		}
		Near = Near ? Near : &R;
	}
	return Near;
}

// ---------------------------------------------------------------------------------------------- walking
void FDHWalk::Label()
{
	for (FFloor& F : Floors)
	{
		F.Isle.SetNumZeroed(NX * NY);
	}
	TArray<int32> Todo;
	for (int32 K = 0; K < Floors.Num(); ++K)
	{
		FFloor& F = Floors[K];
		uint16 N = 0;
		for (int32 C = 0; C < NX * NY; ++C)
		{
			if (F.Isle[C] || !Open(K, C % NX, C / NX))
			{
				continue;
			}
			F.Isle[C] = ++N;
			Todo.Add(C);
			while (Todo.Num())
			{
				const int32 Q = Todo.Pop(EAllowShrinking::No);
				const int32 I = Q % NX, J = Q / NX;
				for (const FIntPoint D : {FIntPoint(1, 0), FIntPoint(-1, 0), FIntPoint(0, 1), FIntPoint(0, -1)})
				{
					const int32 R = (J + D.Y) * NX + I + D.X;
					if (Open(K, I + D.X, J + D.Y) && !F.Isle[R])
					{
						F.Isle[R] = N;
						Todo.Add(R);
					}
				}
			}
		}
	}
	Joins.Reset();
	for (const FDHShipStair& S : Stairs)
	{
		TArray<FNode>& Row = Joins.AddDefaulted_GetRef();
		for (const FDHShipStair::FEnd& E : S.Ends)
		{
			FNode& N = Row.AddDefaulted_GetRef();
			if (!NodeOf(E.In, N))
			{
				UE_LOG(LogDHShipPlan, Warning, TEXT("nobody can stand at the end of %s in %s"), *S.Id.ToString(), *E.Room.ToString());
			}
		}
	}
}

bool FDHWalk::NodeOf(const FVector& P, FNode& N) const
{
	const int32 F = FloorAt(P.Z);
	FIntPoint C;
	if (F == INDEX_NONE || !Snap(F, P, C, 6))
	{
		N = FNode();
		return false;
	}
	N.Floor = F;
	N.Isle = Floors[F].Isle[C.Y * NX + C.X];
	return true;
}

int32 FDHWalk::FloorAt(double Z) const
{
	int32 Best = INDEX_NONE;
	for (int32 I = 0; I < Floors.Num(); ++I)
	{
		// the floor one stands on, or a little way under one's feet
		if (Floors[I].Z < Z + 90. && (Best == INDEX_NONE || Floors[I].Z > Floors[Best].Z))
		{
			Best = I;
		}
	}
	return Best == INDEX_NONE && Floors.Num() ? 0 : Best;
}

const FDHShipStair* FDHWalk::StairAt(const FVector& At) const
{
	return Stairs.FindByPredicate([&At](const FDHShipStair& S)
	{
		if (!S.Box.ExpandBy(FVector(S.bOpen ? 10. : -15., S.bOpen ? 10. : -15., 60.)).IsInside(At))
		{
			return false;
		}
		// under open steps one is on the floor, not on the steps
		return !S.bOpen || FMath::Abs(FMath::ClosestPointOnSegment(At, S.Line[1], S.Line[2]).Z - At.Z) < 75.;
	});
}

bool FDHWalk::Snap(int32 F, const FVector& At, FIntPoint& Out, int32 Reach) const
{
	if (!Floors.IsValidIndex(F))
	{
		return false;
	}
	const int32 I = FMath::FloorToInt32((At.X - X0) / Cell), J = FMath::FloorToInt32((At.Y - Y0) / Cell);
	if (Open(F, I, J))
	{
		Out = FIntPoint(I, J);
		return true;
	}
	double Best = 1e18;
	for (int32 B = -Reach; B <= Reach; ++B)
	{
		for (int32 A = -Reach; A <= Reach; ++A)
		{
			if (Open(F, I + A, J + B))
			{
				if (const double D = FVector::DistSquared2D(Middle(F, FIntPoint(I + A, J + B)), At); D < Best)
				{
					Best = D;
					Out = FIntPoint(I + A, J + B);
				}
			}
		}
	}
	return Best < 1e17;
}

bool FDHWalk::Free(int32 F, FIntPoint A, FIntPoint B) const
{
	const int32 N = FMath::Max(FMath::Abs(A.X - B.X), FMath::Abs(A.Y - B.Y)) * 3;
	for (int32 K = 0; K <= N; ++K)
	{
		const double T = N ? double(K) / N : 0.;
		if (!Open(F, FMath::FloorToInt32(A.X + (B.X - A.X) * T + 0.5), FMath::FloorToInt32(A.Y + (B.Y - A.Y) * T + 0.5)))
		{
			return false;
		}
	}
	return true;
}

bool FDHWalk::CanStand(const FVector& At) const
{
	const int32 F = FloorAt(At.Z);
	return F != INDEX_NONE && Open(F, FMath::FloorToInt32((At.X - X0) / Cell), FMath::FloorToInt32((At.Y - Y0) / Cell));
}

bool FDHWalk::IsStraight(const FVector& From, const FVector& To) const
{
	const int32 F = FloorAt(From.Z);
	FIntPoint A, B;
	return F != INDEX_NONE && F == FloorAt(To.Z) && !StairAt(From) && !StairAt(To) && Snap(F, From, A, 2) && Snap(F, To, B, 2) && Free(F, A, B);
}

bool FDHWalk::Nearest(const FVector& At, FVector& Out, float Reach) const
{
	const int32 F = FloorAt(At.Z);
	FIntPoint C;
	if (F == INDEX_NONE || !Snap(F, At, C, FMath::CeilToInt32(Reach / Cell)))
	{
		return false;
	}
	Out = Middle(F, C);
	return true;
}

double FDHWalk::Length(const FVector& From, const TArray<FVector>& Way)
{
	double Sum = 0.;
	FVector Last = From;
	for (const FVector& P : Way)
	{
		Sum += FVector::Dist(Last, P);
		Last = P;
	}
	return Sum;
}

bool FDHWalk::Search(int32 F, const FVector& From, const FVector& To, TArray<FVector>& Out) const
{
	FIntPoint A, B;
	if (!Snap(F, From, A, 6) || !Snap(F, To, B, 6) || Floors[F].Isle[A.Y * NX + A.X] != Floors[F].Isle[B.Y * NX + B.X])
	{
		return false;
	}
	if (Free(F, A, B))
	{
		Out.Add(Middle(F, B));
		return true;
	}
	struct FOpen { float Cost; int32 Cell; bool operator<(const FOpen& O) const { return Cost < O.Cost; } };
	// kept between two searches: a floor has a hundred thousand fields, and most searches touch a few hundred
	static TArray<float> Cost;
	static TArray<int32> Came;
	static TArray<uint32> Mark;
	static uint32 Turn = 0;
	const int32 N = NX * NY;
	if (Cost.Num() < N)
	{
		Cost.SetNumUninitialized(N);
		Came.SetNumUninitialized(N);
		Mark.SetNumZeroed(N);
	}
	++Turn;
	TArray<FOpen> Todo;
	const int32 Start = A.Y * NX + A.X, End = B.Y * NX + B.X;
	Cost[Start] = 0.f;
	Came[Start] = INDEX_NONE;
	Mark[Start] = Turn;
	Todo.HeapPush(FOpen{0.f, Start});
	bool bFound = false;
	while (Todo.Num())
	{
		FOpen Top;
		Todo.HeapPop(Top, EAllowShrinking::No);
		if (Top.Cell == End)
		{
			bFound = true;
			break;
		}
		const int32 I = Top.Cell % NX, J = Top.Cell / NX;
		const float Here = Cost[Top.Cell];
		for (int32 DY = -1; DY <= 1; ++DY)
		{
			for (int32 DX = -1; DX <= 1; ++DX)
			{
				if ((!DX && !DY) || !Open(F, I + DX, J + DY) || (DX && DY && !(Open(F, I + DX, J) && Open(F, I, J + DY))))
				{
					continue;
				}
				const int32 Q = (J + DY) * NX + I + DX;
				const float C = Here + (DX && DY ? 1.4142f : 1.f);
				if (Mark[Q] != Turn || C < Cost[Q])
				{
					Mark[Q] = Turn;
					Cost[Q] = C;
					Came[Q] = Top.Cell;
					Todo.HeapPush(FOpen{C + FMath::Sqrt(float(FMath::Square(I + DX - B.X) + FMath::Square(J + DY - B.Y))), Q});
				}
			}
		}
	}
	if (!bFound)
	{
		return false;
	}
	TArray<FIntPoint> Steps;
	for (int32 C = End; C != INDEX_NONE; C = Came[C])
	{
		Steps.Add(FIntPoint(C % NX, C / NX));
	}
	Algo::Reverse(Steps);
	// only the corners are kept
	for (int32 I = 0; I < Steps.Num() - 1;)
	{
		int32 K = Steps.Num() - 1;
		while (K > I + 1 && !Free(F, Steps[I], Steps[K]))
		{
			K -= K - I < 12 ? 1 : (K - I) / 12;
		}
		Out.Add(Middle(F, Steps[K]));
		I = K;
	}
	return true;
}

double FDHWalk::AlongAt(const FDHShipStair& S, const FVector& At)
{
	double Best = 1e18, Along = 0.;
	for (int32 I = 0; I + 1 < S.Line.Num(); ++I)
	{
		const FVector P = FMath::ClosestPointOnSegment(At, S.Line[I], S.Line[I + 1]);
		if (const double D = FVector::DistSquared2D(P, At) + FMath::Square((P.Z - At.Z) * 3.); D < Best)
		{
			Best = D;
			Along = S.Far[I] + FVector::Dist(S.Line[I], P);
		}
	}
	return Along;
}

void FDHWalk::Climb(const FDHShipStair& S, double A, double B, TArray<FVector>& Out)
{
	if (A <= B)
	{
		for (int32 I = 0; I < S.Line.Num(); ++I)
		{
			if (S.Far[I] > A + 10. && S.Far[I] <= B + 1.)
			{
				Out.Add(S.Line[I]);
			}
		}
	}
	else
	{
		for (int32 I = S.Line.Num() - 1; I >= 0; --I)
		{
			if (S.Far[I] < A - 10. && S.Far[I] >= B - 1.)
			{
				Out.Add(S.Line[I]);
			}
		}
	}
}

bool FDHWalk::Way(const FVector& From, const FVector& To, TArray<FVector>& Out) const
{
	Out.Reset();
	const FDHShipStair* SA = StairAt(From);
	const FDHShipStair* SB = StairAt(To);
	if (SA && SA == SB)
	{
		Climb(*SA, AlongAt(*SA, From), AlongAt(*SA, To), Out);
		Out.Add(To);
		return true;
	}
	// ---- which stairs: from one piece of ground to the next, the shortest way as the crow flies
	struct FHop { FNode At; FVector Here; int32 Before; int32 Stair; int32 In, Off; double Cost; bool bDone; };
	TArray<FHop> Hops;
	const auto Add = [&](int32 S, int32 In, int32 Off, int32 Before, double Cost)
	{
		const FNode N = Joins[S][Off];
		if (N.Floor == INDEX_NONE)
		{
			return;
		}
		if (FHop* Old = Hops.FindByPredicate([&](const FHop& H) { return H.Stair == S && H.Off == Off; }))
		{
			if (!Old->bDone && Cost < Old->Cost)
			{
				Old->Before = Before;
				Old->In = In;
				Old->Cost = Cost;
			}
			return;
		}
		Hops.Add(FHop{N, Stairs[S].Ends[Off].In, Before, S, In, Off, Cost, false});
	};
	FNode First, Final;
	if (SA)
	{
		const int32 S = int32(SA - Stairs.GetData());
		const double Here = AlongAt(*SA, From);
		for (int32 I = 0; I < SA->Ends.Num(); ++I)
		{
			Add(S, INDEX_NONE, I, INDEX_NONE, FMath::Abs(SA->Ends[I].Along - Here));
		}
	}
	else
	{
		if (!NodeOf(From, First))
		{
			return false;
		}
		Hops.Add(FHop{First, From, INDEX_NONE, INDEX_NONE, 0, 0, 0., false});
	}
	if (!SB && !NodeOf(To, Final))
	{
		return false;
	}
	int32 Last = INDEX_NONE, LastEnd = INDEX_NONE;
	double Best = 1e18;
	while (true)
	{
		int32 H = INDEX_NONE;
		for (int32 I = 0; I < Hops.Num(); ++I)
		{
			if (!Hops[I].bDone && Hops[I].Cost < Best && (H == INDEX_NONE || Hops[I].Cost < Hops[H].Cost))
			{
				H = I;
			}
		}
		if (H == INDEX_NONE)
		{
			break;
		}
		Hops[H].bDone = true;
		const FHop Now = Hops[H];
		if (!SB && Now.At == Final)
		{
			if (const double C = Now.Cost + FVector::Dist2D(Now.Here, To); C < Best)
			{
				Best = C;
				Last = H;
			}
		}
		for (int32 S = 0; S < Stairs.Num(); ++S)
		{
			for (int32 I = 0; I < Joins[S].Num(); ++I)
			{
				if (!(Joins[S][I] == Now.At))
				{
					continue;
				}
				const double There = Now.Cost + FVector::Dist2D(Now.Here, Stairs[S].Ends[I].In) * 1.2;
				if (&Stairs[S] == SB)
				{
					if (const double C = There + FMath::Abs(SB->Ends[I].Along - AlongAt(*SB, To)); C < Best)
					{
						Best = C;
						Last = H;
						LastEnd = I;
					}
				}
				for (int32 K = 0; K < Joins[S].Num(); ++K)
				{
					if (K != I)
					{
						Add(S, I, K, H, There + FMath::Abs(Stairs[S].Ends[K].Along - Stairs[S].Ends[I].Along) + 150.);
					}
				}
			}
		}
	}
	if (Last == INDEX_NONE)
	{
		return false;
	}
	TArray<int32> Legs;
	for (int32 H = Last; H != INDEX_NONE; H = Hops[H].Before)
	{
		Legs.Insert(H, 0);
	}
	// ---- and on every floor round whatever stands there
	FVector Here = From;
	for (const int32 H : Legs)
	{
		const FHop& Hop = Hops[H];
		if (Hop.Stair == INDEX_NONE)
		{
			continue;
		}
		const FDHShipStair& S = Stairs[Hop.Stair];
		if (Hop.In == INDEX_NONE)
		{
			Climb(S, AlongAt(S, From), S.Ends[Hop.Off].Along, Out);
		}
		else
		{
			if (!Search(Joins[Hop.Stair][Hop.In].Floor, Here, S.Ends[Hop.In].In, Out))
			{
				return false;
			}
			Climb(S, S.Ends[Hop.In].Along, S.Ends[Hop.Off].Along, Out);
		}
		Here = S.Ends[Hop.Off].In;
		Out.Add(Here);
	}
	if (SB)
	{
		const FDHShipStair::FEnd& E = SB->Ends[LastEnd];
		if (!Search(Hops[Last].At.Floor, Here, E.In, Out))
		{
			return false;
		}
		Climb(*SB, E.Along, AlongAt(*SB, To), Out);
	}
	else if (!Search(Final.Floor, Here, To, Out))
	{
		return false;
	}
	Out.Add(To);
	return true;
}
