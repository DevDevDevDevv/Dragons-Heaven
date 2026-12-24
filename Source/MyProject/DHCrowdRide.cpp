// The passengers of the tram: residents who come to the foot of a station, climb its stairs, wait on the platform, get in, find a seat, ride
// a few stops and go down into the street again, where they are strollers like any other. Part of UDHCrowdSubsystem.

#include "DHCrowdSubsystem.h"

#include "DHCityData.h"
#include "DHTram.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"

namespace DHRide
{
	using ERide = FDHResident::ERide;
	using EState = FDHResident::EState;

	constexpr float Top = 1042.f;			// height of a platform over the street
	constexpr int32 PerCar = 20;			// places in a carriage
	constexpr int32 Load = 15;				// how many of them are taken at the most, so that the player finds room
	constexpr int32 PerPlatform = 9;

	/** A place to wait, in the measures of a station. Door: where along the platform the doorway is that it belongs to. */
	struct FPlace { FVector At; float Yaw; bool bSit; float Door; };

	static const TArray<FPlace>& Platform()
	{
		static TArray<FPlace> All;
		if (All.IsEmpty())
		{
			const float Doors[4] = {-340.f, 340.f, -860.f, 860.f};
			for (const float X : {5.70f, 0.f})
			{
				if (X > 0)
				{
					for (const float Y : {-105.f, -15.f, 405.f, 495.f, 885.f, 975.f})
					{
						All.Add({FVector(570.f, Y, Top), 180.f, true, Y < 0 ? -340.f : Y < 700.f ? 340.f : 860.f});
					}
				}
				else
				{
					for (const float D : Doors)
					{
						All.Add({FVector(305.f, D - 118.f, Top), 172.f, false, D});
						All.Add({FVector(318.f, D + 122.f, Top), 190.f, false, D});
						All.Add({FVector(392.f, D + 152.f, Top), 178.f, false, D});
						All.Add({FVector(384.f, D - 158.f, Top), 185.f, false, D});
					}
				}
			}
		}
		return All;
	}

	static float Chance(int32 A, int32 B)
	{
		return float(FCrc::MemCrc32(&A, 4, uint32(B) * 2654435761u + 191u) & 0xFFFFFF) / 16777215.f;
	}
}

ADHTram* UDHCrowdSubsystem::TrainOf(const FDHResident& P) const
{
	return Line && Line->GetTrains().IsValidIndex(P.Train) ? Line->GetTrains()[P.Train].Get() : nullptr;
}

bool UDHCrowdSubsystem::IsTramSeatTaken(const ADHTram* Train, int32 Place) const
{
	const int32 T = Line ? Line->GetTrains().IndexOfByPredicate([Train](const TObjectPtr<ADHTram>& X) { return X.Get() == Train; }) : -1;
	return Seated.IsValidIndex(T) && Seated[T].IsValidIndex(Place) && Seated[T][Place] >= 0;
}

void UDHCrowdSubsystem::KeepTramSeat(const ADHTram* Train, int32 Place)
{
	KeptTrain = Line && Train ? Line->GetTrains().IndexOfByPredicate([Train](const TObjectPtr<ADHTram>& X) { return X.Get() == Train; }) : -1;
	KeptPlace = KeptTrain >= 0 ? Place : -1;
}

/** Leaves everything they had to do in the street. */
void UDHCrowdSubsystem::Release(int32 I)
{
	FDHResident& P = People[I];
	if (Owner.IsValidIndex(P.Spot) && Owner[P.Spot] == I)
	{
		Owner[P.Spot] = -1;
	}
	P.Spot = -1;
	P.Way.Reset();
	P.Next = 0;
	P.Aside = 0;
	P.Seated = 0;
	P.State = DHRide::EState::Ride;
}

/** A free place on a platform; -1: it is full. */
int32 UDHCrowdSubsystem::PlatformPlace(int32 Stop)
{
	TArray<int32>& Q = Waiting[Stop];
	int32 Taken = 0, Best = -1;
	float Score = -1;
	for (int32 K = 0; K < Q.Num(); ++K)
	{
		Taken += Q[K] >= 0;
		const float S = Dice.FRand();
		if (Q[K] < 0 && S > Score)
		{
			Score = S;
			Best = K;
		}
	}
	return Taken < DHRide::PerPlatform + 3 ? Best : -1;
}

/** From the foot of the stairs up to a place on the platform. False: there is none. */
bool UDHCrowdSubsystem::Climb(int32 I, int32 Stop)
{
	const int32 K = Line && Waiting.IsValidIndex(Stop) ? PlatformPlace(Stop) : -1;
	if (K < 0)
	{
		return false;
	}
	FDHResident& P = People[I];
	const FTransform& S = City->Stops[Stop].At;
	const DHRide::FPlace& To = DHRide::Platform()[K];
	Release(I);
	Waiting[Stop][K] = I;
	P.Ride = DHRide::ERide::Climb;
	P.Stop = Stop;
	P.Place = K;
	P.Train = -1;
	P.bInCar = false;
	P.Where = P.At;
	P.Local = P.WantLocal = P.Yaw;
	P.Delay = 0;
	const float Lane = P.Lane * 55.f;
	P.Path.Reset();
	for (const FVector& V : {FVector(965.f + Lane, 1310.f, 0), FVector(965.f + Lane, 1265.f, 0), FVector(965.f + Lane, -385.f, DHRide::Top), FVector(955.f + Lane * .5f, -500.f - Lane, DHRide::Top), FVector(640.f, -515.f - Lane, DHRide::Top),
			FVector(To.bSit ? 470.f : 445.f + Lane * .5f, To.At.Y < -550.f ? FMath::Max(To.At.Y, -640.f) : FMath::Min(To.At.Y, -470.f), DHRide::Top), FVector(To.bSit ? 480.f : 455.f, To.At.Y, DHRide::Top), To.At})
	{
		P.Path.Add(S.TransformPosition(V));
	}
	P.Step = 0;
	P.Leaves = -1;
	Riders.AddUnique(I);
	return true;
}

/** Sits or stands where they have arrived. */
void UDHCrowdSubsystem::TakePlace(int32 I)
{
	FDHResident& P = People[I];
	P.Path.Reset();
	P.Step = 0;
	P.NextFidget = 0;
	bool bSit = false;
	float High = 0;
	if (P.Ride == DHRide::ERide::Wait)
	{
		const DHRide::FPlace& To = DHRide::Platform()[P.Place];
		P.Where = City->Stops[P.Stop].At.TransformPosition(To.At);
		P.WantLocal = FRotator::NormalizeAxis(To.Yaw + City->Stops[P.Stop].At.Rotator().Yaw);
		bSit = To.bSit;
		High = 47.8f;
	}
	else
	{
		const FDHTramSeat& To = ADHTram::Seats()[P.Place % DHRide::PerCar];
		P.Where = To.At;
		P.WantLocal = To.Yaw;
		bSit = To.bSit;
		High = 47.2f;
	}
	P.Seated = bSit ? High - 46.f * P.Look.Scale.Z : 0.f;
	P.Seated = bSit && P.Seated == 0.f ? .01f : P.Seated;
	P.bSits = bSit;
	const ADHTram* T = P.bInCar ? TrainOf(P) : nullptr;
	P.At = (T ? T->GetCar(P.Place / DHRide::PerCar).TransformPosition(P.Where) : P.Where) + FVector(0, 0, bSit ? P.Seated : 0.f);
}

/** Into a train that stands at their platform. */
bool UDHCrowdSubsystem::Enter(int32 I, int32 TrainIndex, float Delay)
{
	FDHResident& P = People[I];
	ADHTram* T = Line->GetTrains()[TrainIndex];
	const DHRide::FPlace& From = DHRide::Platform()[P.Place];
	const FTransform& S = City->Stops[P.Stop].At;
	const FVector Door = S.TransformPosition(FVector(180.f, From.Door, DHRide::Top));
	int32 Car = 0, Way = 0;
	double Near = MAX_dbl;
	for (int32 C = 0; C < ADHTram::NumCars; ++C)
	{
		for (int32 K = 0; K < 2; ++K)
		{
			const double D = FVector::DistSquared(T->GetCar(C).TransformPosition(FVector(T->SideAt(P.Stop, C) * 180.f, ADHTram::Doorway[K], ADHTram::Floor)), Door);
			if (D < Near)
			{
				Near = D;
				Car = C;
				Way = K;
			}
		}
	}
	TArray<int32>& Mine = Seated[TrainIndex];
	const TArray<FDHTramSeat>& Seats = ADHTram::Seats();
	int32 Taken = 0, Best = -1;
	float Score = 1e9f;
	const float Y0 = ADHTram::Doorway[Way];
	for (int32 K = 0; K < DHRide::PerCar; ++K)
	{
		if (Mine[Car * DHRide::PerCar + K] >= 0 || (TrainIndex == KeptTrain && Car * DHRide::PerCar + K == KeptPlace))
		{
			++Taken;
			continue;
		}
		const float V = float(FMath::Abs(Seats[K].At.Y - Y0)) + Dice.FRand() * 260.f + (Seats[K].bSit ? 0.f : 260.f);
		if (V < Score)
		{
			Score = V;
			Best = K;
		}
	}
	if (Best < 0 || Taken >= DHRide::Load)
	{
		return false;
	}
	const FTransform& C = T->GetCar(Car);
	const float Side = T->SideAt(P.Stop, Car);
	const FVector To = Seats[Best].At;
	const float Lane = To.Y > Y0 ? 26.f : -26.f, Off = (P.Lane - .5f) * 40.f;
	const float DoorY = Y0 + Off;
	Waiting[P.Stop][P.Place] = -1;
	Mine[Car * DHRide::PerCar + Best] = I;
	P.Where = C.InverseTransformPosition(P.At - FVector(0, 0, P.bSits ? P.Seated : 0.f));
	P.Local = P.WantLocal = FRotator::NormalizeAxis(P.Yaw - C.Rotator().Yaw);
	P.Path.Reset();
	const float In = float(P.Where.X) * Side;
	if (In > 330.f)
	{
		P.Path.Add(FVector(Side * 330.f, FMath::Lerp(float(P.Where.Y), DoorY, .55f), ADHTram::Floor));
	}
	P.Path.Add(FVector(Side * 235.f, DoorY, ADHTram::Floor));
	P.Path.Add(FVector(Side * 100.f, DoorY, ADHTram::Floor));
	P.Leaves = P.Path.Num();
	P.Path.Add(FVector(Lane, Y0 + (To.Y > Y0 ? 45.f : -45.f), ADHTram::Floor));
	if (FMath::Abs(To.Y - Y0) > 90.f)
	{
		P.Path.Add(FVector(Lane, To.Y - (To.Y > Y0 ? 25.f : -25.f), ADHTram::Floor));
	}
	P.Path.Add(FVector(FMath::Lerp(double(Lane), To.X, .5), To.Y, ADHTram::Floor));
	P.Path.Add(To);
	P.Step = 0;
	P.bInCar = true;
	P.bSits = false;
	P.Seated = 0;
	P.Train = TrainIndex;
	P.Place = Car * DHRide::PerCar + Best;
	P.Ride = DHRide::ERide::Board;
	P.Delay = Delay;
	// one to four stops further
	P.Stop = (P.Stop + 1 + Dice.RandHelper(4)) % City->Stops.Num();
	return true;
}

/** Out onto the platform of the stop the train stands at, along it, and down into the street. */
void UDHCrowdSubsystem::Leave(int32 I, float Delay)
{
	FDHResident& P = People[I];
	ADHTram* T = TrainOf(P);
	const int32 Car = P.Place / DHRide::PerCar;
	const FTransform& C = T->GetCar(Car);
	const FTransform& S = City->Stops[P.Stop].At;
	const float Side = T->SideAt(P.Stop, Car);
	const float Y0 = FMath::Abs(P.Where.Y - ADHTram::Doorway[0]) < FMath::Abs(P.Where.Y - ADHTram::Doorway[1]) ? ADHTram::Doorway[0] : ADHTram::Doorway[1];
	const float Off = (P.Lane - .5f) * 40.f, Lane = Y0 > P.Where.Y ? 26.f : -26.f;
	Seated[P.Train][P.Place] = -1;
	P.Path.Reset();
	P.Path.Add(FVector(FMath::Lerp(P.Where.X, double(Lane), .6), P.Where.Y, ADHTram::Floor));
	if (FMath::Abs(P.Where.Y - Y0) > 90.f)
	{
		P.Path.Add(FVector(Lane, Y0 + (Y0 > P.Where.Y ? -45.f : 45.f), ADHTram::Floor));
	}
	P.Path.Add(FVector(Side * 95.f, Y0 + Off, ADHTram::Floor));
	P.Path.Add(FVector(Side * 240.f, Y0 + Off, ADHTram::Floor));
	P.Leaves = P.Path.Num();
	const double Y = S.InverseTransformPosition(C.TransformPosition(P.Path.Last())).Y;
	const float Mine = P.Lane * 55.f;
	for (const FVector& V : {FVector(415.f + Mine * .5f, Y + (Y < -550. ? 60. : -60.), DHRide::Top), FVector(430.f + Mine * .5f, Y < -550. ? -650. : -470., DHRide::Top), FVector(640.f, -560.f + Mine * .4f, DHRide::Top), FVector(840.f + Mine, -500.f, DHRide::Top),
			FVector(850.f + Mine, -385.f, DHRide::Top), FVector(850.f + Mine, 1265.f, 0), FVector(860.f + Mine, 1330.f, 0)})
	{
		P.Path.Add(S.TransformPosition(V));
	}
	if (City->Spots.IsValidIndex(Boards[P.Stop]))
	{
		P.Path.Add(City->Spots[Boards[P.Stop]].At);
	}
	P.Step = 0;
	P.bSits = false;
	P.Seated = 0;
	P.Ride = DHRide::ERide::Alight;
	P.Delay = Delay;
}

void UDHCrowdSubsystem::RideOn(int32 I, float Dt)
{
	using ERide = DHRide::ERide;
	FDHResident& P = People[I];
	ADHTram* T = TrainOf(P);
	const double Now = GetWorld()->GetTimeSeconds();
	if (P.Path.IsValidIndex(P.Step))
	{
		if (T && P.bInCar && (P.Ride == ERide::Alight || P.Step < P.Leaves))
		{
			// the doors wait for whoever is on the way through them
			T->Hold(P.Delay > 0 ? P.Delay + 1.5f : 1.2f);
		}
		bool bHalt = P.Delay > 0;
		P.Delay -= Dt;
		const APlayerController* PC = Player();
		if (const APawn* Pawn = PC ? PC->GetPawn() : nullptr; Pawn && !bHalt)
		{
			// the player is in the way: they wait a moment, then squeeze past
			const FVector To = (P.bInCar && T ? T->GetCar(P.Place / DHRide::PerCar).TransformPosition(P.Path[P.Step]) : P.Path[P.Step]) - P.At, V = Pawn->GetActorLocation() - P.At;
			if (V.SizeSquared2D() < FMath::Square(85.) && FMath::Abs(V.Z) < 190. && (V.GetSafeNormal2D() | To.GetSafeNormal2D()) > .5)
			{
				P.Patience += Dt;
				bHalt = P.Patience < 2.2f;
			}
			else
			{
				P.Patience = FMath::Max(P.Patience - Dt * .5f, 0.f);
			}
		}
		const EDHCivilClip C = P.Look.bOld ? EDHCivilClip::WalkOld : P.Look.bFemale ? EDHCivilClip::WalkF : EDHCivilClip::WalkM;
		if (bHalt)
		{
			if (P.Delay < .25f || P.Clip == C)
			{
				Use(P, EDHCivilClip::IdleA, 1.f);
			}
		}
		else
		{
			Use(P, C, P.Pace, false);
			float Go = Kit->Speed(C) * P.Look.Scale.Z * P.Pace * Dt;
			while (Go > 0 && P.Path.IsValidIndex(P.Step))
			{
				const FVector To = P.Path[P.Step] - P.Where;
				const float L = float(To.Size());
				if (To.SizeSquared2D() > .5)
				{
					P.WantLocal = FMath::RadiansToDegrees(FMath::Atan2(To.Y, To.X));
				}
				if (L > Go)
				{
					P.Where += To * (Go / L);
					break;
				}
				P.Where = P.Path[P.Step];
				Go -= L;
				++P.Step;
				if (P.Ride == ERide::Alight && P.Step == P.Leaves && T)
				{
					// from here on the ground is the city's
					const FTransform& Car = T->GetCar(P.Place / DHRide::PerCar);
					P.Where = Car.TransformPosition(P.Where);
					P.Local = FRotator::NormalizeAxis(P.Local + Car.Rotator().Yaw);
					P.bInCar = false;
					P.Train = -1;
					T = nullptr;
				}
			}
			if (!P.Path.IsValidIndex(P.Step))
			{
				if (P.Ride == ERide::Alight)
				{
					// a stroller again
					const FDHCitySpot* S = City->Spots.IsValidIndex(Boards[P.Stop]) ? &City->Spots[Boards[P.Stop]] : nullptr;
					P.At = P.Where;
					City->Ground(P.At.X, P.At.Y, P.At.Z);
					P.Ride = ERide::None;
					P.State = DHRide::EState::Stay;
					P.Yaw = P.Local;
					P.Path.Reset();
					P.bMoved = true;
					if (S)
					{
						P.Node = S->Node;
						P.Quarter = S->Quarter;
					}
					P.Left = 0;
					Decide(I);
					P.Left = P.State == DHRide::EState::Stay ? .5f : P.Left;
					return;
				}
				P.Ride = P.Ride == ERide::Climb ? ERide::Wait : ERide::Aboard;
				TakePlace(I);
			}
		}
		P.bMoved = true;
	}
	else if (I == Speaker)
	{
		if (const APlayerController* PC = Player(); PC && PC->GetPawn() && !P.bSits)
		{
			const FVector V = PC->GetPawn()->GetActorLocation() - P.At;
			P.WantLocal = FMath::RadiansToDegrees(FMath::Atan2(V.Y, V.X)) - (P.bInCar && T ? T->GetCar(P.Place / DHRide::PerCar).Rotator().Yaw : 0.);
		}
	}
	else if (Now > P.NextFidget)
	{
		P.NextFidget = Now + 2.5 + DHRide::Chance(I, int32(Now)) * 2.5;
		const float K = DHRide::Chance(I, int32(Now / 7.0) + 9);
		Use(P, P.bSits ? (K < .2f ? EDHCivilClip::SitTalk : EDHCivilClip::SitA) : P.Look.bOld ? EDHCivilClip::IdleOld : K < .34f ? EDHCivilClip::IdleA : K < .67f ? EDHCivilClip::IdleB : EDHCivilClip::IdleC, P.Pace);
	}
	const float Off = FMath::FindDeltaAngleDegrees(P.Local, P.WantLocal);
	const float Most = 330.f * Dt;
	const float Swing = FMath::Clamp(Off * FMath::Min(Dt * 8.f, 1.f), -Most, Most);
	P.Local = FRotator::NormalizeAxis(P.Local + Swing);
	P.bMoved |= FMath::Abs(Swing) > .02f;
	if (P.bInCar && T)
	{
		const FTransform& Car = T->GetCar(P.Place / DHRide::PerCar);
		P.At = Car.TransformPosition(P.Where) + FVector(0, 0, P.bSits ? P.Seated : 0.f);
		P.Yaw = FRotator::NormalizeAxis(P.Local + Car.Rotator().Yaw);
		P.bMoved |= T->GetPace() > 0.f;
	}
	else
	{
		P.At = P.Where + FVector(0, 0, P.bSits ? P.Seated : 0.f);
		P.Yaw = P.Local;
	}
	P.WantYaw = P.Yaw;
}

/** Fills the trains and the platforms once, so that the line is in full swing from the first moment. */
void UDHCrowdSubsystem::SeedRiders()
{
	const int32 Stops = City->Stops.Num(), Trains = Line->GetTrains().Num();
	Waiting.SetNum(Stops);
	Boards.Init(-1, Stops);
	Served.Init(-1, Trains);
	Seated.SetNum(Trains);
	for (TArray<int32>& Q : Waiting)
	{
		Q.Init(-1, DHRide::Platform().Num());
	}
	for (TArray<int32>& Q : Seated)
	{
		Q.Init(-1, DHRide::PerCar * ADHTram::NumCars);
	}
	for (int32 S = 0; S < City->Spots.Num(); ++S)
	{
		if (City->Spots[S].Kind == EDHSpot::Board)
		{
			int32 Best = 0;
			for (int32 K = 1; K < Stops; ++K)
			{
				Best = FVector::DistSquared2D(City->Stops[K].At.GetLocation(), City->Spots[S].At) < FVector::DistSquared2D(City->Stops[Best].At.GetLocation(), City->Spots[S].At) ? K : Best;
			}
			Boards[Best] = S;
		}
	}
	int32 From = 0;
	const auto Someone = [&]()
	{
		// from the end of the list, where the strollers are
		for (; From < People.Num(); ++From)
		{
			const int32 I = People.Num() - 1 - From;
			const FDHResident& P = People[I];
			if (P.Job == EDHCivilJob::Citizen && P.Friend < 0 && P.Home < 0 && P.State != DHRide::EState::Ride && P.State != DHRide::EState::Home)
			{
				return I;
			}
		}
		return -1;
	};
	for (int32 T = 0; T < Trains; ++T)
	{
		for (int32 N = 0; N < 20; ++N)
		{
			const int32 I = Someone();
			const int32 K = Dice.RandHelper(Seated[T].Num());
			const int32 InCar = K / DHRide::PerCar * DHRide::PerCar;
			int32 Taken = 0;
			for (int32 Q = InCar; Q < InCar + DHRide::PerCar; ++Q)
			{
				Taken += Seated[T][Q] >= 0;
			}
			if (I < 0 || Seated[T][K] >= 0 || (T == KeptTrain && K == KeptPlace) || Taken >= DHRide::Load - 3)
			{
				continue;
			}
			Release(I);
			FDHResident& P = People[I];
			Seated[T][K] = I;
			P.Ride = DHRide::ERide::Aboard;
			P.Train = T;
			P.Place = K;
			P.bInCar = true;
			P.Stop = (Line->GetTrains()[T]->GetNextStop() + 1 + Dice.RandHelper(4)) % Stops;
			TakePlace(I);
			P.Local = P.WantLocal;
			Riders.Add(I);
		}
	}
	for (int32 S = 0; S < Stops; ++S)
	{
		for (int32 N = 0; N < 6; ++N)
		{
			const int32 I = Someone(), K = PlatformPlace(S);
			if (I < 0 || K < 0)
			{
				continue;
			}
			Release(I);
			FDHResident& P = People[I];
			Waiting[S][K] = I;
			P.Ride = DHRide::ERide::Wait;
			P.Stop = S;
			P.Place = K;
			P.bInCar = false;
			TakePlace(I);
			P.Local = P.WantLocal;
			Riders.Add(I);
		}
	}
	// those who stand in an open train have been dealt with
	for (int32 T = 0; T < Trains; ++T)
	{
		Served[T] = -1;
	}
}

void UDHCrowdSubsystem::RideAll(float Dt)
{
	using ERide = DHRide::ERide;
	if (!Line)
	{
		Line = GetWorld()->GetSubsystem<UDHTramLine>();
	}
	if (!Line || Line->GetTrains().IsEmpty() || City->Stops.IsEmpty())
	{
		return;
	}
	if (Waiting.IsEmpty())
	{
		SeedRiders();
	}
	for (int32 T = 0; T < Line->GetTrains().Num(); ++T)
	{
		const ADHTram* Train = Line->GetTrains()[T];
		const int32 At = Train ? Train->GetAtStop() : -1;
		if (At < 0 || !Served.IsValidIndex(T))
		{
			if (Served.IsValidIndex(T))
			{
				Served[T] = -1;
			}
			continue;
		}
		if (Served[T] != At)
		{
			Served[T] = At;
			// first those who get out, one after the other at each doorway, then those who get in
			int32 Out[4] = {}, In[4] = {};
			TArray<TPair<float, int32>, TInlineAllocator<48>> Order;
			for (int32 K = 0; K < Seated[T].Num(); ++K)
			{
				const int32 I = Seated[T][K];
				if (I >= 0 && People[I].Ride == ERide::Aboard && People[I].Stop == At && I != Speaker)
				{
					const double Y = People[I].Where.Y;
					Order.Add({float(FMath::Min(FMath::Abs(Y - ADHTram::Doorway[0]), FMath::Abs(Y - ADHTram::Doorway[1]))), I});
				}
			}
			Order.Sort([](const TPair<float, int32>& A, const TPair<float, int32>& B) { return A.Key < B.Key; });
			for (const TPair<float, int32>& O : Order)
			{
				const FDHResident& P = People[O.Value];
				const int32 D = P.Place / DHRide::PerCar * 2 + (FMath::Abs(P.Where.Y - ADHTram::Doorway[1]) < FMath::Abs(P.Where.Y - ADHTram::Doorway[0]) ? 1 : 0);
				Leave(O.Value, .15f + .95f * Out[D]++ + Dice.FRand() * .25f);
			}
			const int32 Most = FMath::Max(FMath::Max3(Out[0], Out[1], Out[2]), Out[3]);
			Order.Reset();
			for (int32 K = 0; K < Waiting[At].Num(); ++K)
			{
				if (const int32 I = Waiting[At][K]; I >= 0 && People[I].Ride == ERide::Wait && I != Speaker)
				{
					Order.Add({float(DHRide::Platform()[K].At.X), I});
				}
			}
			Order.Sort([](const TPair<float, int32>& A, const TPair<float, int32>& B) { return A.Key < B.Key; });
			for (const TPair<float, int32>& O : Order)
			{
				const float Y = DHRide::Platform()[People[O.Value].Place].Door;
				const int32 D = Y < -600.f ? 0 : Y < 0.f ? 1 : Y < 600.f ? 2 : 3;
				if (Enter(O.Value, T, (Most ? 2.4f + .95f * Most : .3f) + 1.05f * In[D] + Dice.FRand() * .3f))
				{
					++In[D];
				}
			}
		}
		else if (Train->GetStay() > 5.f)
		{
			// and those who have only just come up the stairs
			for (int32 K = 0; K < Waiting[At].Num(); ++K)
			{
				if (const int32 I = Waiting[At][K]; I >= 0 && People[I].Ride == ERide::Wait && I != Speaker && Enter(I, T, .1f))
				{
					break;
				}
			}
		}
	}
	for (int32 R = Riders.Num() - 1; R >= 0; --R)
	{
		const int32 I = Riders[R];
		RideOn(I, Dt);
		People[I].Behind = GetWorld()->GetTimeSeconds();
		if (People[I].Ride == ERide::None)
		{
			Riders.RemoveAtSwap(R);
		}
	}
	// nobody is solid in a moving train, but nobody is walked through either: the player is eased aside
	const APlayerController* PC = Player();
	if (ACharacter* Me = PC ? Cast<ACharacter>(PC->GetPawn()) : nullptr; Me && Me->GetSimpleCollisionRadius() < 60.f && (Line->GetRidden() || Line->GetPlatform() >= 0))
	{
		FVector Aside = FVector::ZeroVector;
		for (const int32 I : Riders)
		{
			const FDHResident& P = People[I];
			const FVector V = Me->GetActorLocation() - P.At;
			const double D = V.Size2D();
			if (!P.bSits && D < 58. && V.Z > -20. && V.Z < 200.)
			{
				Aside += (D > 1. ? FVector(V.X / D, V.Y / D, 0) : Me->GetActorRightVector()) * (1. - D / 58.);
			}
		}
		if (!Aside.IsNearlyZero(.02))
		{
			Me->AddMovementInput(Aside.GetClampedToMaxSize(1.), .8f);
		}
	}
	// somebody nearby feels like a ride
	const double Now = GetWorld()->GetTimeSeconds();
	if (Now > NextRider)
	{
		NextRider = Now + 1.4;
		CallRider = (CallRider + 1) % City->Stops.Num();
		const int32 S = Boards[CallRider];
		int32 Coming = 0;
		for (const int32 I : Waiting[CallRider])
		{
			Coming += I >= 0;
		}
		for (const FDHResident& P : People)
		{
			Coming += P.Spot == S && P.State == DHRide::EState::Walk;
		}
		if (S >= 0 && Coming < DHRide::PerPlatform)
		{
			int32 Best = -1;
			double Near = FMath::Square(16000.);
			for (int32 K = 0; K < 90; ++K)
			{
				const int32 I = Dice.RandHelper(People.Num());
				const FDHResident& P = People[I];
				if (P.Job != EDHCivilJob::Citizen || P.Friend >= 0 || P.Home >= 0 || P.State != DHRide::EState::Stay || P.Node < 0 || I == Speaker)
				{
					continue;
				}
				const double D = FVector::DistSquared2D(P.At, City->Spots[S].At);
				if (D < Near)
				{
					Near = D;
					Best = I;
				}
			}
			TArray<int32> Way;
			if (Best >= 0 && FindWay(People[Best].Node, City->Spots[S].Node, Way))
			{
				FDHResident& P = People[Best];
				if (Owner.IsValidIndex(P.Spot) && Owner[P.Spot] == Best)
				{
					Owner[P.Spot] = -1;
				}
				P.Spot = S;
				Lay(P, Way, &City->Spots[S]);
				P.Node = City->Spots[S].Node;
			}
		}
	}
}

FString UDHCrowdSubsystem::ReportRiders() const
{
	int32 N[7] = {};
	for (const int32 I : Riders)
	{
		++N[int32(People[I].Ride)];
	}
	FString Out = FString::Printf(TEXT("%d riders: %d climb, %d wait, %d board, %d aboard, %d get off;"), Riders.Num(), N[1], N[2], N[3], N[4], N[5]);
	for (int32 T = 0; Line && T < Line->GetTrains().Num(); ++T)
	{
		int32 Taken = 0;
		if (Seated.IsValidIndex(T))
		{
			for (const int32 I : Seated[T])
			{
				Taken += I >= 0;
			}
		}
		const ADHTram* K = Line->GetTrains()[T];
		Out += FString::Printf(TEXT(" train %d: %d aboard, at %.0f m, %.1f m/s, %s %s (%.0f s);"), T, Taken, K->GetAlong() / 100.f, K->GetPace() / 100.f, K->GetAtStop() >= 0 ? TEXT("stands at") : TEXT("next"), *City->Stops[K->GetNextStop()].Name, K->GetStay());
	}
	return Out;
}
