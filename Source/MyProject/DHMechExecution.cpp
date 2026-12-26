#include "DHMechExecution.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "DHBlast.h"
#include "DHCastellan.h"
#include "DHCombatTypes.h"
#include "DHHealthComponent.h"
#include "DHMech.h"
#include "DHMechBrain.h"
#include "DHMechDuel.h"
#include "DHMechFists.h"
#include "DHMechTypes.h"
#include "DHMechWeapon.h"
#include "DHTollkeeper.h"
#include "DHVehicleAnimInstance.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ProceduralMeshComponent.h"

bool FDHExecution::May(const UDHMechDuel* By, const UDHMechDuel* On, float Charge)
{
	if (!By || !On || By == On || !By->Mech || !On->Mech || !By->Hands || By->Ending || On->Ending || By->Lock || On->Lock)
	{
		return false;
	}
	const FDHDuelRules& R = UDHMechDuel::Rules();
	const ADHMech *Me = By->Mech, *It = On->Mech;
	// never the machine somebody sits in at the screen: he always gets the chance to stand up again
	if (It->IsPlayerControlled() || It->IsWrecked() || !On->IsOpen() || !By->MayStrike() || !Me->IsAble() || By->Gap() > R.ExecuteGap || !By->Faces(It->GetActorLocation() - Me->GetActorLocation())
		|| !Me->GetCharacterMovement()->IsMovingOnGround() || !It->GetCharacterMovement()->IsMovingOnGround() || FMath::Abs(It->GetActorLocation().Z - Me->GetActorLocation().Z) > 420.f)
	{
		return false;
	}
	FDHEnding E;
	if (!By->Hands->Ends(FMath::Max(Charge, 0.f), E))
	{
		return false;
	}
	const float Left = It->Health->Health;
	if (Left <= It->Health->MaxHealth * R.ExecuteShare)
	{
		return true;
	}
	// otherwise only the great blow, and only if it would have been the last one anyway
	const float Force = Me->Brain->Task.bSet ? Me->Brain->Task.Force : 1.f;
	return Charge >= 0.f && E.Damage * R.OpenTimes * (By->AnswerLeft > 0.f ? R.AnswerTimes : 1.f) * Force >= Left;
}

/** Its name in mechduel.json. */
static FName DHBookName(const ADHMech* M)
{
	for (const UClass* C = M->GetClass(); C; C = C->GetSuperClass())
	{
		FString N = C->GetName();
		N.RemoveFromStart(TEXT("DH"));
		if (FDHDuelData::Get().Points.Contains(*N))
		{
			return *N;
		}
	}
	return NAME_None;
}

bool FDHExecution::Begin(UDHMechDuel* By, UDHMechDuel* On, float Charge)
{
	if (!May(By, On, Charge))
	{
		return false;
	}
	FDHEnding E;
	By->Hands->Ends(FMath::Max(Charge, 0.f), E);
	const TSharedPtr<FDHExecution> X = MakeShared<FDHExecution>();
	X->A = By;
	X->B = On;
	X->Hull = On->Mech;
	X->World = By->GetWorld();
	X->Page = E.Page;
	X->Whose = DHBookName(On->Mech);
	X->Long = E.Seconds;
	X->One = E.One;
	X->Turned = E.Turned;
	X->Two = E.Two;
	X->Three = E.Three;
	X->Side = E.Side;
	X->Seen = E.View < 0.f ? -1.f : 1.f;
	X->Begins[0] = E.HandAt;
	X->Begins[1] = E.ToolAt;
	X->Reach[0] = E.HandLong;
	X->Reach[1] = E.ToolLong;
	X->Last = X->World->GetTimeSeconds();
	X->Axis = (On->Mech->GetActorLocation() - By->Mech->GetActorLocation()).GetSafeNormal2D(UE_SMALL_NUMBER, By->Mech->GetActorForwardVector());
	// ---- how far apart the two stand, so that the hand, and then the weapon, reach what they go for with the arm nearly straight
	const FDHDuelMove* M = X->Move();
	for (int32 i = 0; i < 2; ++i)
	{
		FName Bone;
		FVector P;
		if (!X->Spot(i == 1, Bone, P))
		{
			continue;
		}
		X->Clock01 = i == 1 ? X->Two : X->One;
		if (i == 1)
		{
			FVector Hip, Lean, Chest;
			X->Track(TEXT("you.hip"), Hip);
			X->Track(TEXT("you.lean"), Lean);
			X->Track(TEXT("you.chest"), Chest);
			P = Posed(On->Mech, Bone, P, Hip * On->Mech->Anim()->RestOf(On->Mech->Gait->BodyBone).GetLocation().Z / 600., Lean, Chest);
			FVector Grip;
			X->bBoth = X->Track(TEXT("grip"), Grip) && Grip.X > 0.5;
		}
		X->Clock01 = 0.f;
		const double Up = P.Z - X->Begins[i].Z, Out = -P.Y - X->Begins[i].Y, R = X->Reach[i];
		const double Level = FMath::Sqrt(FMath::Max(R * R - Up * Up - Out * Out, FMath::Square(R * 0.35)));
		if (i == 1)
		{
			X->Straight = FVector(Level, 0., Up).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
		}
		X->Far[i] = X->Begins[i].X + Level + P.X - (i == 1 && M ? M->Depth * (X->IsThrust() ? X->Straight : M->Drive.GetSafeNormal()).X : 0.);
		X->Need[i] = X->Far[i];
	}
	By->Ending = On->Ending = X;
	By->Enter(EDHDuel::Kill, E.Seconds);
	By->Note(TEXT("finish"));
	By->Note(TEXT("execute"));
	// nothing of the one pushes the other away while they are one, and whoever holds sees where the held one is in this very picture
	By->Mech->MoveIgnoreActorAdd(On->Mech);
	On->Mech->MoveIgnoreActorAdd(By->Mech);
	By->Mech->AddTickPrerequisiteActor(On->Mech);
	if (UMaterialInterface* Paint = By->Mech->IsA<ADHCastellan>() ? nullptr : FDHStock::Material(TEXT("M_DH_BladeTrail")))
	{
		UProceduralMeshComponent* K = NewObject<UProceduralMeshComponent>(By->Mech.Get());
		K->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		K->SetCastShadow(false);
		K->SetVisibleInRayTracing(false);
		K->SetUsingAbsoluteLocation(true);
		K->SetUsingAbsoluteRotation(true);
		K->SetUsingAbsoluteScale(true);
		K->SetupAttachment(By->Mech->GetRootComponent());
		K->RegisterComponent();
		K->SetMaterial(0, Paint);
		X->Ink = K;
	}
	FDHStock::Play(By, TEXT("SW_DH_BoostStart"), By->Mech->GetActorLocation(), 0.9f, 1.05f, 16000.f);
	return true;
}

FDHExecution::~FDHExecution()
{
	Thaw();
	if (UProceduralMeshComponent* K = Ink.Get())
	{
		K->DestroyComponent();
	}
}

void FDHExecution::Freeze(float For)
{
	const UWorld* W = World.Get();
	if (!W || For <= 0.f)
	{
		return;
	}
	Until = W->GetTimeSeconds() + For;
	bFrozen = true;
	const UDHMechDuel* D = A.Get();
	for (ADHMech* M : {D ? D->Mech.Get() : nullptr, Hull.Get()})
	{
		if (M)
		{
			M->CustomTimeDilation = 0.02f;
		}
	}
}

void FDHExecution::Thaw()
{
	if (!bFrozen)
	{
		return;
	}
	bFrozen = false;
	const UDHMechDuel* D = A.Get();
	for (ADHMech* M : {D ? D->Mech.Get() : nullptr, Hull.Get()})
	{
		if (M)
		{
			M->CustomTimeDilation = 1.f;
		}
	}
}

// ---------------------------------------------------------------------------------------------- what is drawn for the two of them
const FDHDuelMove* FDHExecution::Move() const
{
	const TSharedPtr<FDHDuelBook>* K = FDHDuelData::Get().Books.Find(Page);
	return K ? (*K)->Find(TEXT("execute")) : nullptr;
}

bool FDHExecution::Track(const TCHAR* Channel, FVector& Out) const
{
	Out = FVector::ZeroVector;
	const TSharedPtr<FDHDuelBook>* K = FDHDuelData::Get().Books.Find(Page);
	const FDHDuelMove* M = Move();
	const int32 N = M ? (*K)->Channels.Find(Channel) : INDEX_NONE;
	const FDHDuelMove::FTrack* T = N != INDEX_NONE ? M->Tracks.FindByPredicate([N](const FDHDuelMove::FTrack& X) { return X.Channel == N; }) : nullptr;
	if (T)
	{
		Out = T->At(Clock01);
	}
	return T != nullptr;
}

float FDHExecution::You01() const
{
	const float C[] = {0.f, One, Turned, Two, Three, 1.f};
	static const float K[] = {0.f, 0.f, 0.2f, 0.45f, 0.65f, 1.f};
	for (int32 i = 1; i < 5; ++i)
	{
		if (Clock01 < C[i + 1])
		{
			return FMath::Lerp(K[i], K[i + 1], FMath::Clamp((Clock01 - C[i]) / FMath::Max(C[i + 1] - C[i], 0.01f), 0.f, 1.f));
		}
	}
	return 1.f;
}

bool FDHExecution::Spot(bool bWeapon, FName& Bone, FVector& At) const
{
	const TMap<FName, TArray<FDHHullPoint>>* Mine = FDHDuelData::Get().Points.Find(Whose);
	const FDHDuelMove* M = Move();
	if (!Mine || !M)
	{
		return false;
	}
	// a hand on the right side takes hold of what is on the left of the one it faces
	const FString Name = bWeapon ? FString(TEXT("Core")) : M->Bite.ToString() + (Side > 0.f ? TEXT(".L") : TEXT(".R"));
	const TArray<FDHHullPoint>* P = Mine->Find(*Name);
	if (!P || P->IsEmpty())
	{
		return false;
	}
	const FDHHullPoint &High = (*P)[0], &Low = P->Last();
	// as high as the arm likes it, between the two
	const float K = P->Num() > 1 ? FMath::Clamp((High.At.Z - (Begins[bWeapon ? 1 : 0].Z + M->High[bWeapon ? 1 : 0])) / FMath::Max(High.At.Z - Low.At.Z, 1.), 0., 1.) : 0.f;
	Bone = High.Bone;
	At = FMath::Lerp(High.At, Low.At, K);
	return true;
}

FVector FDHExecution::Point(bool bWeapon) const
{
	const ADHMech* V = Hull.Get();
	if (!V)
	{
		return FVector::ZeroVector;
	}
	FName Bone;
	FVector P;
	const UDHVehicleAnimInstance* Pose = V->Anim();
	if (!Pose || !Spot(bWeapon, Bone, P))
	{
		return ADHMech::MiddleOf(V) - Axis * V->GetSimpleCollisionRadius() * 0.5;
	}
	return V->GetMesh()->GetComponentTransform().TransformPosition(Pose->HasBone(Bone) ? Pose->DeltaOf(Bone).TransformPosition(P) : P);
}

bool FDHExecution::IsThrust() const
{
	const FDHDuelMove* M = Move();
	return M && M->Drive.IsNearlyZero();
}

FVector FDHExecution::Into() const
{
	const FDHDuelMove* M = Move();
	const FVector D = !M ? FVector::ForwardVector : M->Drive.IsNearlyZero() ? Straight : M->Drive, Aside(-Axis.Y, Axis.X, 0.);
	return (Axis * D.X + Aside * D.Y + FVector(0, 0, D.Z)).GetSafeNormal(UE_SMALL_NUMBER, Axis);
}

FVector FDHExecution::Mark() const
{
	return Point(true);
}

float FDHExecution::Stretch(bool bWeapon) const
{
	const FDHDuelMove* M = Move();
	return M ? M->Stretch[bWeapon ? 1 : 0] : 0.85f;
}

bool FDHExecution::Holds(bool bWeapon, FVector& At, float& Much) const
{
	// grip: how firmly the hand holds, how firmly the weapon keeps to its line, and how deep it is in: 0 at the skin, 1 as deep as it goes
	FVector G;
	Much = 0.f;
	if (!Hull.IsValid() || !Track(TEXT("grip"), G))
	{
		return false;
	}
	Much = FMath::Clamp(bWeapon ? G.Y : G.X, 0.f, 1.f);
	if (Much <= 0.f)
	{
		return false;
	}
	At = Point(bWeapon);
	if (const FDHDuelMove* M = bWeapon ? Move() : nullptr)
	{
		At += Into() * M->Depth * G.Z;
	}
	return true;
}

void FDHExecution::Short(bool bWeapon, float By, float DeltaTime)
{
	const int32 i = bWeapon ? 1 : 0;
	const UDHMechDuel* D = A.Get();
	const ADHMech* V = Hull.Get();
	if (!D || !V)
	{
		return;
	}
	FVector Step;
	Track(TEXT("root"), Step);
	const float Now = (V->GetActorLocation() - D->Mech->GetActorLocation()) | Axis;
	Need[i] = FMath::Clamp(Need[i] + (Now + Step.X - By - Need[i]) * (1.f - FMath::Exp(-14.f * DeltaTime)), Far[i] - 320.f, Far[i] + 320.f);
}

// ---------------------------------------------------------------------------------------------- where they stand
float FDHExecution::Stand() const
{
	const UDHMechDuel* D = A.Get();
	const ADHMech* V = Hull.Get();
	const float Least = D && V ? 0.72f * (D->Mech->GetSimpleCollisionRadius() + V->GetSimpleCollisionRadius()) : 0.f;
	const float K = FMath::SmoothStep(Turned + (Two - Turned) * 0.35f, Two, Clock01);
	// near enough for both while both hold on
	return FMath::Max(FMath::Lerp(Need[0], bBoth ? FMath::Min(Need[0], Need[1]) : Need[1], K), Least);
}

FVector FDHExecution::Posed(const ADHMech* M, FName Trunk, FVector P, const FVector& Hip, const FVector& Lean, const FVector& Chest)
{
	const UDHVehicleAnimInstance* Pose = M ? M->Anim() : nullptr;
	if (!Pose || !M->Gait)
	{
		return P;
	}
	const FName Body = M->Gait->BodyBone;
	if (!Trunk.IsNone() && Trunk != Body)
	{
		const FVector T = Pose->RestOf(Trunk).GetLocation();
		P = T + FRotator(Chest.X, Chest.Y, Chest.Z).RotateVector(P - T);
	}
	const FVector T = Pose->RestOf(Body).GetLocation();
	return T + FRotator(Lean.X, Lean.Y, Lean.Z).RotateVector(P - T) + Hip;
}

bool FDHExecution::Drives(const UDHMechDuel* Who, FVector& Out) const
{
	const UDHMechDuel* D = A.Get();
	const ADHMech* V = Hull.Get();
	const UWorld* W = World.Get();
	Out = FVector::ZeroVector;
	if (!D || !V || !W || bOver)
	{
		return false;
	}
	const FVector Aside(-Axis.Y, Axis.X, 0.);
	const bool bBy = Who == D;
	const ADHMech* M = bBy ? D->Mech.Get() : V;
	const float Dt = FMath::Max(W->GetDeltaSeconds() * M->CustomTimeDilation, 0.0005f);
	// straight to its place, softened over two pictures
	const auto Go = [&](const FVector& Place, float Most)
	{
		const FVector To = (Place - M->GetActorLocation()) * FVector(1, 1, 0);
		return (To * FMath::Min(0.5f / Dt, 30.f)).GetClampedToMaxSize(Most);
	};
	FVector Step;
	if (!bBy)
	{
		if (!IsHeld())
		{
			return false;
		}
		Track(TEXT("you.root"), Step);
		Out = Go(Anchor + Axis * Step.X + Aside * Step.Y, 2600.f);
		return true;
	}
	if (bFree)
	{
		return false;
	}
	Track(TEXT("root"), Step);
	if (bKilled)
	{
		Out = Go(Home + Axis * Step.X + Aside * Step.Y, 1200.f);
		return true;
	}
	const FVector Place = V->GetActorLocation() - Axis * (Stand() - Step.X) + Aside * Step.Y;
	Out = bShoved ? V->GetVelocity() * FVector(1, 1, 0) * 0.5 + Go(Place, 2600.f) : ((Place - M->GetActorLocation()) * FVector(9, 9, 0)).GetClampedToMaxSize(UDHMechDuel::Rules().ExecuteSpeed);
	return true;
}

void FDHExecution::Face(ADHMech* M, const FVector& To, float DeltaTime) const
{
	// round on its feet, never in a jump
	const FRotator R = M->GetActorRotation();
	const float Off = FRotator::NormalizeAxis(To.Rotation().Yaw - R.Yaw), Turn = FMath::Clamp(Off * (1.f - FMath::Exp(-9.f * DeltaTime)), -260.f * DeltaTime, 260.f * DeltaTime);
	M->SetActorRotation(FRotator(0, R.Yaw + Turn, 0));
}

void FDHExecution::Bear(FVector& Offset, FRotator& Turn)
{
	ADHMech* V = Hull.Get();
	FVector Hip, Lean;
	if (!V)
	{
		return;
	}
	if (!IsHeld() || !Track(TEXT("you.hip"), Hip) || !Track(TEXT("you.lean"), Lean))
	{
		// let go: out of it, not in one picture
		V->Swung *= FMath::Exp(-12.f * V->GetWorld()->GetDeltaSeconds());
		Offset.Y += V->Swung.X;
		Turn.Yaw += V->Swung.Y;
		return;
	}
	if (!bWas)
	{
		bWas = true;
		WasOffset = Offset;
		WasTurn = Turn;
	}
	// drawn for a machine whose hips are six metres up
	const float Size = V->Gait && V->Anim() ? V->Anim()->RestOf(V->Gait->BodyBone).GetLocation().Z / 600.f : 1.f;
	const float K = FMath::SmoothStep(0.f, 0.16f, static_cast<float>(Last - Seized));
	Offset = FMath::Lerp(WasOffset, Hip * Size, K);
	Turn = FRotator(FMath::Lerp(WasTurn.Pitch, Lean.X, K), FMath::Lerp(WasTurn.Yaw, Lean.Y, K), FMath::Lerp(WasTurn.Roll, Lean.Z, K));
	// what comes after it goes on from here
	V->Knees.X = Offset.Z;
	V->Back.X = Offset.X;
	V->Nod.X = Turn.Pitch;
	V->Roll.X = Turn.Roll;
	V->Swung = FVector2D(Offset.Y, Turn.Yaw);
	V->Knees.V = V->Back.V = V->Nod.V = V->Roll.V = 0.f;
}

FVector FDHExecution::Trunk() const
{
	FVector C;
	return IsHeld() && Track(TEXT("you.chest"), C) ? C * FMath::SmoothStep(0.f, 0.16f, static_cast<float>(Last - Seized)) : FVector::ZeroVector;
}

// ---------------------------------------------------------------------------------------------- the clock
void FDHExecution::Step(float DeltaTime)
{
	UDHMechDuel *D = A.Get(), *V = B.Get();
	if (bOver)
	{
		return;
	}
	if (!D || D->Mech->IsWrecked() || (!bKilled && (!V || V->Mech->IsWrecked())))
	{
		Break();
		return;
	}
	const FDHDuelRules& R = UDHMechDuel::Rules();
	const double Now = D->GetWorld()->GetTimeSeconds();
	Last = Now;
	if (bFrozen && Now >= Until)
	{
		Thaw();
	}
	Clock01 += DeltaTime / FMath::Max(Long, 0.2f);
	if (!bFree)
	{
		Face(D->Mech, Axis, DeltaTime);
	}
	if (!bKilled)
	{
		Face(V->Mech, -Axis, DeltaTime);
		V->Mech->AimPoint = D->Mech->GetActorLocation();
	}
	if (!bShoved)
	{
		Axis = (V->Mech->GetActorLocation() - D->Mech->GetActorLocation()).GetSafeNormal2D(UE_SMALL_NUMBER, Axis);
		// drawn back it waits until the thrusters have brought it near enough: the hand comes home with the machine
		const float Left = FVector::Dist2D(V->Mech->GetActorLocation(), D->Mech->GetActorLocation()) - Stand();
		const float Hold = One * 0.5f, Near = (One - Hold) * Long * R.ExecuteSpeed * 0.55f;
		if (Clock01 > Hold && Left > Near)
		{
			Clock01 = Hold;
			Waited += DeltaTime;
			if (Waited > 0.8f)
			{
				Break();
				return;
			}
		}
		if (Clock01 >= One)
		{
			if (Left > 420.f)
			{
				// something stood in the way
				Break();
				return;
			}
			Seize();
		}
	}
	else if (!bGroans && Clock01 >= Turned - 0.8f / Long)
	{
		// the grip slips and slips, and the hull gives way as it is wrenched round
		bGroans = true;
		D->Sound(TEXT("SW_DH_ExeTwist"), TEXT("SW_DH_ExeSag"), Point(false), 0.8f, 1.f);
	}
	else if (!bTurned && Clock01 >= Turned)
	{
		Wrench();
	}
	else if (!bStruck && Clock01 >= Two)
	{
		Strike();
	}
	else if (bStruck && !bLeant && Clock01 >= FMath::Lerp(Two, Three, 0.5f))
	{
		Lean();
	}
	else if (bLeant && !bDraws && Clock01 >= Three - 0.27f / Long)
	{
		bDraws = true;
		D->Sound(TEXT("SW_DH_ExeYank"), TEXT("SW_DH_ExeShove"), Mark(), 0.75f, 1.f);
	}
	else if (!bKilled && Clock01 >= Three)
	{
		Kill();
	}
	const ADHMech* H = Hull.Get();
	bLoose |= !H || H->bBlown;
	bFree |= bKilled && Now - Torn > R.ExecuteFree;
	Ribbon();
	if (Clock01 >= 1.f)
	{
		Break();
	}
}

void FDHExecution::Seize()
{
	UDHMechDuel *D = A.Get(), *V = B.Get();
	const FDHDuelRules& R = UDHMechDuel::Rules();
	const FVector At = Point(false);
	bShoved = true;
	Seized = World->GetTimeSeconds();
	Anchor = V->Mech->GetActorLocation();
	V->Store = 0.f;
	V->Tilt = -Side;
	V->Shove = FVector::ZeroVector;
	V->Enter(EDHDuel::Doomed, Long);
	V->Note(TEXT("shoved"));
	D->Sound(TEXT("SW_DH_ExeShove"), TEXT("SW_DH_GuardBreak"), At, 0.7f, 1.f);
	D->Sparks(At, (FVector::UpVector * 0.5 - Axis).GetSafeNormal(), 0.7f);
	FDHStock::Shake(D, At, 0.5f, 6000.f);
	Freeze(R.ShoveStop);
}

void FDHExecution::Wrench()
{
	const UDHMechDuel* D = A.Get();
	const FVector At = Point(false);
	bTurned = true;
	D->Sparks(At, (FVector::UpVector * 0.8 + FVector(-Axis.Y, Axis.X, 0.) * Side).GetSafeNormal(), 0.45f);
	if (UDHBlastSubsystem* S = UDHBlastSubsystem::Get(D))
	{
		S->Chips(At, 3, 500.f, 9.f);
	}
	FDHStock::Shake(D, At, 0.3f, 6000.f);
}

void FDHExecution::Strike()
{
	UDHMechDuel *D = A.Get(), *V = B.Get();
	ADHMech *Me = D->Mech, *It = V->Mech;
	const FDHDuelRules& R = UDHMechDuel::Rules();
	const FVector At = Mark(), Out = At + Axis * It->GetSimpleCollisionRadius() * 1.3;
	bStruck = true;
	Struck = World->GetTimeSeconds();
	// a star no larger than the wound, right where the weapon goes in: only so far before the plate that it is not cut by it
	const APlayerCameraManager* Eye = UGameplayStatics::GetPlayerCameraManager(D, 0);
	const FVector Star = Eye ? At + (Eye->GetCameraLocation() - At).GetClampedToMaxSize(90.) : At;
	D->Effect(TEXT("NS_DH_KillCore"), Star, FVector::UpVector, R.StarSize);
	// through and out at the back, and a little of it into the face of the one who strikes
	D->Effect(TEXT("NS_DH_KillSparks"), Out, (Axis + FVector(0, 0, 0.12)).GetSafeNormal(), 0.9f);
	D->Effect(TEXT("NS_DH_KillSparks"), At, (FVector(0, 0, 0.55) - Axis).GetSafeNormal(), 0.45f);
	if (UDHBlastSubsystem* S = UDHBlastSubsystem::Get(D))
	{
		S->Plates(Out, 2, 1500.f, 110.f, Axis);
		S->Chips(Out, 7, 1500.f, 13.f, Axis * 1.6);
		// low over the ground, under their knees
		S->Wave(It->GetActorLocation() - FVector(0, 0, It->GetSimpleCollisionHalfHeight()), 800.f, 45.f, 0.8f);
	}
	const TCHAR* Bite = Me->IsA<ADHCastellan>() ? TEXT("SW_DH_ExeBlade") : Me->IsA<ADHThresher>() ? TEXT("SW_DH_ExeScythe") : Me->IsA<ADHTollkeeper>() ? TEXT("SW_DH_ExeRam") : TEXT("SW_DH_ExeFist");
	D->Sound(Bite, TEXT("SW_DH_ClashHit"), At, 0.95f, 1.f);
	V->Note(TEXT("struck"));
	FDHStock::Shake(D, At, 1.f, 8000.f);
	Freeze(R.ExecuteStop);
}

void FDHExecution::Lean()
{
	const UDHMechDuel* D = A.Get();
	const FVector At = Mark();
	bLeant = true;
	D->Sound(TEXT("SW_DH_ExeSag"), TEXT("SW_DH_Stagger"), At, 0.55f, 0.94f);
	D->Effect(TEXT("NS_DH_KillSparks"), At, (FVector(0, 0, 0.9) - Axis * 0.4).GetSafeNormal(), 0.35f);
	if (UDHBlastSubsystem* S = UDHBlastSubsystem::Get(D))
	{
		S->Chips(At, 4, 600.f, 10.f, FVector(0, 0, 0.4));
	}
	FDHStock::Shake(D, At, 0.35f, 6000.f);
}

void FDHExecution::Kill()
{
	UDHMechDuel *D = A.Get(), *V = B.Get();
	if (bKilled || !V || !World.IsValid())
	{
		return;
	}
	ADHMech *Me = D ? D->Mech.Get() : nullptr, *It = V->Mech;
	const FDHDuelRules& R = UDHMechDuel::Rules();
	const FVector At = Mark();
	bKilled = true;
	Torn = World->GetTimeSeconds();
	Home = Me ? Me->GetActorLocation() : At;
	// it stands, sags and breaks before it blows up; to the side its movement ends on
	FVector End(0, 0, -Side);
	if (const FDHDuelMove* M = Move())
	{
		const float Was = Clock01;
		Clock01 = 1.f;
		Track(TEXT("you.lean"), End);
		Clock01 = Was;
	}
	It->Fell(Axis, End.Z > 0. ? -1.f : 1.f);
	FHitResult H;
	H.ImpactPoint = H.Location = At;
	H.ImpactNormal = H.Normal = -Axis;
	H.Component = It->GetMesh();
	H.HitObjectHandle = FActorInstanceHandle(It);
	const float Force = Me && Me->Brain->Task.bSet ? FMath::Max(Me->Brain->Task.Force, 0.05f) : 1.f;
	V->bJudged = true;
	UGameplayStatics::ApplyPointDamage(It, (It->Health->Health + 50.f) / Force, Axis, H, Me ? Me->GetController() : nullptr, Me, UDHDamageHeavy::StaticClass());
	V->bJudged = false;
	V->Note(TEXT("executed"));
	if (!It->IsWrecked())
	{
		// something keeps it alive: then it was a great blow and no more
		It->Fell(FVector::ZeroVector, 0.f);
		bLoose = true;
		V->Ending.Reset();
		V->Enter(EDHDuel::Flinch, R.FlinchTime * 1.4f);
	}
	if (!D)
	{
		return;
	}
	// what comes out with the steel goes the way the steel goes
	D->Effect(TEXT("NS_DH_KillSparks"), At, (FVector(0, 0, 0.35) - Axis).GetSafeNormal(), 0.7f);
	if (UDHBlastSubsystem* S = UDHBlastSubsystem::Get(D))
	{
		S->Plates(At, 1, 1000.f, 95.f, FVector(-Axis.Y, Axis.X, 0.) * Seen * 0.7 - Axis * 0.4);
		S->Chips(At, 5, 900.f, 11.f, Axis * -0.8);
	}
	FDHStock::Shake(D, At, 0.55f, 7000.f);
	Freeze(R.ShoveStop);
}

/** One stroke of ink behind the point of the weapon as it goes in, and another as it is torn out. */
void FDHExecution::Ribbon()
{
	UProceduralMeshComponent* K = Ink.Get();
	const UDHMechDuel* D = A.Get();
	if (!K || !D || !D->Hands)
	{
		return;
	}
	const double Now = World->GetTimeSeconds(), Life = 0.20;
	const float T = Clock01 * Long;
	Traces.RemoveAll([&](const FTrace& X) { return Now - X.At > Life; });
	if (const float In = Two * Long, Out = Three * Long; !bFrozen && ((T > In - 0.16f && T < In + 0.02f) || (T > Out && T < Out + 0.30f)))
	{
		FVector Heel, Tip;
		if (D->Hands->Steel(Heel, Tip))
		{
			// as wide as a brush, not as long as the arm
			Traces.Add({Tip + (Heel - Tip).GetClampedToMaxSize(95.), Tip, Now});
		}
	}
	if (Traces.Num() < 2)
	{
		if (K->GetNumSections() > 0)
		{
			K->ClearAllMeshSections();
		}
		return;
	}
	const FVector O = Traces.Last().Out;
	K->SetWorldLocation(O);
	TArray<FVector> V, Normals;
	TArray<int32> I;
	TArray<FVector2D> Uv;
	TArray<FLinearColor> Colours;
	TArray<FProcMeshTangent> Tangents;
	const int32 Sub = 5, End = Traces.Num() - 1;
	for (int32 i = 0; i < End; ++i)
	{
		const FTrace &P0 = Traces[FMath::Max(i - 1, 0)], &P1 = Traces[i], &P2 = Traces[i + 1], &P3 = Traces[FMath::Min(i + 2, End)];
		for (int32 k = 0; k < Sub + (i == End - 1 ? 1 : 0); ++k)
		{
			const float X = static_cast<float>(k) / Sub;
			const double Age = (Now - FMath::Lerp(P1.At, P2.At, static_cast<double>(X))) / Life;
			const FVector In = FMath::CubicInterp(P1.In, (P2.In - P0.In) * 0.5, P2.In, (P3.In - P1.In) * 0.5, X), Out = FMath::CubicInterp(P1.Out, (P2.Out - P0.Out) * 0.5, P2.Out, (P3.Out - P1.Out) * 0.5, X);
			// it runs out to a point
			V.Add(FMath::Lerp(In, Out, FMath::Clamp(Age, 0., 1.)) - O);
			V.Add(Out - O);
			Uv.Add(FVector2D(Age, 0.));
			Uv.Add(FVector2D(Age, 1.));
		}
	}
	for (int32 i = 0; i + 3 < V.Num(); i += 2)
	{
		I.Append({i, i + 1, i + 2, i + 2, i + 1, i + 3});
	}
	K->CreateMeshSection_LinearColor(0, V, I, Normals, Uv, Colours, Tangents, false);
}

// ---------------------------------------------------------------------------------------------- how it is shown
float FDHExecution::Arc() const
{
	// one slow move from the first picture on, that never stops until it goes back
	return FMath::SmoothStep(0.f, 1.f, Clock01 / FMath::Max(Two, 0.1f)) + 0.2f * FMath::SmoothStep(Two * 0.9f, FMath::Max(Three, Two + 0.05f) + 0.1f, Clock01);
}

float FDHExecution::Punch() const
{
	const float T = static_cast<float>(Last - Struck) - UDHMechDuel::Rules().ExecuteStop;
	return !bStruck ? 0.f : T <= 0.f ? 1.f : FMath::Exp(-3.f * T);
}

bool FDHExecution::Shows() const
{
	return !bOver && (!bKilled || Last - Torn < UDHMechDuel::Rules().ExecuteShow);
}

void FDHExecution::Break()
{
	if (bOver)
	{
		return;
	}
	if (bStruck && !bKilled)
	{
		// it has the steel in it: whatever happens to the other one, it does not get up again
		Kill();
	}
	bOver = true;
	Thaw();
	UE_LOG(LogTemp, Display, TEXT("Pair %s on %s: seized %d, struck %d, torn out %d; widest gap of the hand %.0f cm at %.2f s, of the weapon %.0f cm at %.2f s; stood %.0f and %.0f apart, reckoned %.0f and %.0f"), *Page.ToString(), *Whose.ToString(), bShoved, bStruck, bKilled, Gaps[0], GapsAt[0] * Long, Gaps[1], GapsAt[1] * Long, Need[0], Need[1], Far[0], Far[1]);
	// both may hold the last of it: it stays until this is done
	const TSharedPtr<FDHExecution> Keep = A.IsValid() && A->Ending.Get() == this ? A->Ending : B.IsValid() ? B->Ending : nullptr;
	ADHMech* It = Hull.Get();
	if (UDHMechDuel* D = A.Get())
	{
		if (It)
		{
			D->Mech->MoveIgnoreActorRemove(It);
			It->MoveIgnoreActorRemove(D->Mech);
			D->Mech->RemoveTickPrerequisiteActor(It);
		}
	}
	if (UDHMechDuel* V = B.Get(); V && V->Ending.Get() == this)
	{
		V->Ending.Reset();
	}
	if (UDHMechDuel* D = A.Get(); D && D->Ending.Get() == this)
	{
		D->Ending.Reset();
		D->SinceClash = 0.f;
		if (D->State == EDHDuel::Kill)
		{
			D->Enter(EDHDuel::Free, 0.f);
		}
	}
}
