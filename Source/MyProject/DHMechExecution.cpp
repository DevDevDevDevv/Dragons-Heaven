#include "DHMechExecution.h"

#include "Camera/PlayerCameraManager.h"
#include "DHBlast.h"
#include "DHCastellan.h"
#include "DHCombatTypes.h"
#include "DHHealthComponent.h"
#include "DHMech.h"
#include "DHMechBrain.h"
#include "DHMechDuel.h"
#include "DHMechTypes.h"
#include "DHMechWeapon.h"
#include "DHTollkeeper.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"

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
	X->Long = E.Seconds;
	X->One = E.One;
	X->Two = E.Two;
	X->Side = E.Side;
	X->Seen = E.View < 0.f ? -1.f : 1.f;
	X->Last = X->World->GetTimeSeconds();
	X->Axis = (On->Mech->GetActorLocation() - By->Mech->GetActorLocation()).GetSafeNormal2D(UE_SMALL_NUMBER, By->Mech->GetActorForwardVector());
	By->Ending = On->Ending = X;
	By->Enter(EDHDuel::Kill, E.Seconds);
	By->Note(TEXT("finish"));
	By->Note(TEXT("execute"));
	FDHStock::Play(By, TEXT("SW_DH_BoostStart"), By->Mech->GetActorLocation(), 0.9f, 1.05f, 16000.f);
	return true;
}

FDHExecution::~FDHExecution()
{
	Thaw();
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

float FDHExecution::Room() const
{
	const UDHMechDuel* D = A.Get();
	return D ? D->Kind().Room * (bShoved ? 0.4f : 1.f) : 60.f;
}

FVector FDHExecution::Drive() const
{
	const UDHMechDuel* D = A.Get();
	const ADHMech* V = Hull.Get();
	if (!D || !V || bFree)
	{
		return FVector::ZeroVector;
	}
	const FVector To = (V->GetActorLocation() - Axis * (V->GetSimpleCollisionRadius() + D->Mech->GetSimpleCollisionRadius() + Room()) - D->Mech->GetActorLocation()) * FVector(1, 1, 0);
	if (!bShoved)
	{
		return (To * 9.).GetClampedToMaxSize(UDHMechDuel::Rules().ExecuteSpeed);
	}
	// after it, as fast as it is thrown back: the two never come apart between the beats
	return V->GetVelocity() * FVector(1, 1, 0) * (bKilled ? 0.3 : 1.) + (To * 9.).GetClampedToMaxSize(bKilled ? 700. : 2200.);
}

int32 FDHExecution::Beat(float& Much) const
{
	const float T = Clock01 * Long, T1 = One * Long, T2 = Two * Long;
	const auto Rise = [](float X, float From, float To) { return FMath::SmoothStep(From, To, X); };
	if (T < T1 + 0.15f)
	{
		Much = Rise(T, T1 - 0.10f, T1) * (1.f - Rise(T, T1 + 0.05f, T1 + 0.15f));
		return 1;
	}
	Much = Rise(T, T2 - 0.09f, T2) * (1.f - Rise(T, T2 + 0.26f, T2 + 0.42f));
	return 2;
}

FVector FDHExecution::Mark() const
{
	const ADHMech* V = Hull.Get();
	if (!V)
	{
		return FVector::ZeroVector;
	}
	const float Wide = V->GetSimpleCollisionRadius();
	float Much;
	if (Beat(Much) == 1)
	{
		// the shoulder before the hand that shoves
		return V->GetActorLocation() + FVector(0, 0, V->GetSimpleCollisionHalfHeight() * 0.40f) - Axis * Wide * 0.70 + FVector(-Axis.Y, Axis.X, 0.) * Side * Wide * 0.35;
	}
	return ADHMech::MiddleOf(V) - Axis * Wide * 0.35;
}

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
	if (!bShoved)
	{
		Axis = (V->Mech->GetActorLocation() - D->Mech->GetActorLocation()).GetSafeNormal2D(UE_SMALL_NUMBER, Axis);
		// drawn back it waits until the thrusters have brought it near enough: the hand comes home with the machine
		const float Hold = One * 0.5f, Near = Room() + (One - Hold) * Long * R.ExecuteSpeed * 0.7f;
		if (Clock01 > Hold && D->Gap() > Near)
		{
			Clock01 = Hold;
			Waited += DeltaTime;
			if (Waited > 0.7f)
			{
				Break();
				return;
			}
		}
		if (Clock01 >= One)
		{
			if (D->Gap() > 420.f)
			{
				// something stood in the way
				Break();
				return;
			}
			Shove();
		}
	}
	else if (!bKilled && Clock01 >= Two)
	{
		Kill();
	}
	bFree |= bKilled && Now - Struck > R.ExecuteFree;
	if (Clock01 >= 1.f)
	{
		End();
	}
}

void FDHExecution::Shove()
{
	UDHMechDuel *D = A.Get(), *V = B.Get();
	const FDHDuelRules& R = UDHMechDuel::Rules();
	const FVector At = Mark();
	const float Weight = FMath::Clamp(FMath::Pow(D->Kind().Mass / FMath::Max(V->Kind().Mass, 0.1f), 0.7f), 0.6f, 1.5f);
	bShoved = true;
	V->Store = 0.f;
	V->Shove = Axis * 820.f * Weight;
	V->Tilt = -Side;
	V->Enter(EDHDuel::Doomed, R.DoomTime);
	V->Note(TEXT("shoved"));
	V->Mech->Back.V -= 420.f;
	V->Mech->Knees.V -= 340.f;
	V->Mech->Roll.V -= 34.f * Side;
	D->Sound(TEXT("SW_DH_ExeShove"), TEXT("SW_DH_GuardBreak"), At, 0.7f, 1.f);
	D->Sparks(At, (FVector::UpVector * 0.4 - Axis).GetSafeNormal(), 1.1f);
	FDHStock::Shake(D, At, 0.7f, 6000.f);
	Freeze(R.ShoveStop);
}

void FDHExecution::Kill()
{
	UDHMechDuel *D = A.Get(), *V = B.Get();
	ADHMech *Me = D->Mech, *It = V->Mech;
	const FDHDuelRules& R = UDHMechDuel::Rules();
	const FVector At = Mark();
	bKilled = true;
	Struck = World->GetTimeSeconds();
	// it stands, sags and breaks before it blows up
	It->Fell(Axis, Side);
	FHitResult H;
	H.ImpactPoint = H.Location = At;
	H.ImpactNormal = H.Normal = -Axis;
	H.Component = It->GetMesh();
	H.HitObjectHandle = FActorInstanceHandle(It);
	const float Force = Me->Brain->Task.bSet ? FMath::Max(Me->Brain->Task.Force, 0.05f) : 1.f;
	V->bJudged = true;
	UGameplayStatics::ApplyPointDamage(It, (It->Health->Health + 50.f) / Force, Axis, H, Me->GetController(), Me, UDHDamageHeavy::StaticClass());
	V->bJudged = false;
	V->Ending.Reset();
	V->Note(TEXT("executed"));
	if (!It->IsWrecked())
	{
		// something keeps it alive: then it was a great blow and no more
		It->Fell(FVector::ZeroVector, 0.f);
		V->Enter(EDHDuel::Flinch, R.FlinchTime * 1.4f);
	}
	// ---- seen on the hull, on the side of whoever looks on
	const APlayerCameraManager* Eye = UGameplayStatics::GetPlayerCameraManager(D, 0);
	const FVector Front = At - Axis * It->GetSimpleCollisionRadius() * 0.35, Out = At + Axis * It->GetSimpleCollisionRadius() * 1.1;
	// drawn on the picture where the weapon goes in: well before all arms and armour, and as much smaller as it is nearer
	const float Near = Eye ? 0.45f : 0.f;
	const FVector Star = Eye ? FMath::Lerp(At, Eye->GetCameraLocation(), Near) : At;
	D->Effect(TEXT("NS_DH_KillCore"), Star, FVector::UpVector, (1.f - Near) * 0.55f);
	// through and out at the back, and a little of it into the face of the one who strikes
	D->Effect(TEXT("NS_DH_KillSparks"), Out, (Axis + FVector(0, 0, 0.12)).GetSafeNormal(), 1.f);
	D->Effect(TEXT("NS_DH_KillSparks"), Front, (FVector(0, 0, 0.55) - Axis).GetSafeNormal(), 0.55f);
	if (UDHBlastSubsystem* S = UDHBlastSubsystem::Get(D))
	{
		S->Plates(Front + FVector(0, 0, 60), 3, 1500.f, 120.f, Axis);
		S->Chips(Out, 7, 1500.f, 13.f, Axis * 1.6);
		// low over the ground, under their knees
		S->Wave(It->GetActorLocation() - FVector(0, 0, It->GetSimpleCollisionHalfHeight()), 900.f, 60.f, 0.9f);
	}
	const TCHAR* Bite = Me->IsA<ADHCastellan>() ? TEXT("SW_DH_ExeBlade") : Me->IsA<ADHThresher>() ? TEXT("SW_DH_ExeScythe") : Me->IsA<ADHTollkeeper>() ? TEXT("SW_DH_ExeRam") : TEXT("SW_DH_ExeFist");
	D->Sound(Bite, TEXT("SW_DH_ClashHit"), At, 0.95f, 1.f);
	if (It->IsWrecked())
	{
		D->Sound(TEXT("SW_DH_ExeSag"), TEXT("SW_DH_Stagger"), At, 0.5f, 1.f);
	}
	FDHStock::Shake(D, At, 1.2f, 8000.f);
	Freeze(R.ExecuteStop);
}

float FDHExecution::Arc() const
{
	if (!bKilled)
	{
		// it lingers behind the shoulder for the first beat and is round when the weapon goes in
		return FMath::SmoothStep(0.f, 1.f, FMath::Pow(FMath::Clamp(Clock01 / FMath::Max(Two, 0.1f), 0.f, 1.f), 1.5f));
	}
	return 1.f + 0.4f * FMath::SmoothStep(0.05f, 0.9f, static_cast<float>(Last - Struck));
}

float FDHExecution::Punch() const
{
	const float T = static_cast<float>(Last - Struck) - UDHMechDuel::Rules().ExecuteStop;
	return !bKilled ? 0.f : T <= 0.f ? 1.f : FMath::Exp(-5.f * T);
}

bool FDHExecution::Shows() const
{
	return !bOver && (!bKilled || Last - Struck < UDHMechDuel::Rules().ExecuteShow);
}

void FDHExecution::End()
{
	Break();
}

void FDHExecution::Break()
{
	bOver = true;
	Thaw();
	// both may hold the last of it: it stays until this is done
	const TSharedPtr<FDHExecution> Keep = A.IsValid() && A->Ending.Get() == this ? A->Ending : B.IsValid() ? B->Ending : nullptr;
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
