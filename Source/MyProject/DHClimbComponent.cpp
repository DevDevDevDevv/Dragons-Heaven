#include "DHClimbComponent.h"

#include "Components/CapsuleComponent.h"
#include "DHArmsComponent.h"
#include "DHAvocet.h"
#include "DHCombatComponent.h"
#include "DHSneakComponent.h"
#include "DHBlast.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"

namespace DHClimbLocal
{
	/** Where her feet's level is from the edge, ahead and up, cm: evenly over the clip. Printed by ArtCollection/Tools/av_moves_table.py. */
	const FVector2f PullUp[] = {{-40.0f, -186.0f}, {-40.0f, -186.0f}, {-40.0f, -186.0f}, {-40.0f, -186.0f}, {-40.0f, -184.2f}, {-40.0f, -180.0f}, {-40.0f, -174.7f}, {-40.0f, -169.2f}, {-39.8f, -162.3f}, {-39.6f, -154.3f}, {-39.2f, -145.4f}, {-38.7f, -136.3f}, {-38.2f, -127.5f}, {-37.6f, -119.2f}, {-36.6f, -110.8f}, {-35.3f, -102.3f}, {-33.6f, -93.9f}, {-31.7f, -85.8f}, {-29.3f, -78.0f}, {-25.5f, -70.5f}, {-20.4f, -63.2f}, {-14.4f, -56.1f}, {-8.2f, -49.2f}, {-2.3f, -42.4f}, {3.4f, -35.3f}, {9.4f, -27.7f}, {15.4f, -20.5f}, {21.0f, -14.4f}, {25.6f, -10.2f}, {29.7f, -7.6f}, {33.9f, -5.2f}, {37.8f, -3.1f}, {41.0f, -1.4f}, {43.2f, -0.4f}, {44.0f, 0.0f}};
	const FVector2f Vault[] = {{-44.0f, -98.0f}, {-43.4f, -95.6f}, {-41.8f, -89.5f}, {-39.5f, -81.6f}, {-36.8f, -73.9f}, {-33.4f, -67.2f}, {-28.3f, -60.1f}, {-22.0f, -52.9f}, {-15.3f, -45.8f}, {-9.0f, -39.1f}, {-3.1f, -32.6f}, {2.9f, -26.0f}, {8.8f, -19.6f}, {14.5f, -14.2f}, {19.7f, -10.2f}, {24.6f, -7.2f}, {29.2f, -4.6f}, {33.4f, -2.5f}, {37.0f, -1.2f}, {40.0f, -0.7f}, {42.9f, -0.3f}, {45.1f, -0.1f}, {46.0f, 0.0f}};
	constexpr float Seconds[2] = {1.15f, 0.72f};
	const TArrayView<const FVector2f> Paths[2] = {PullUp, Vault};
	/** Up to here a hand on top is enough. */
	constexpr float Low = 96.f;
	/** Seconds from where the jump had brought her to where the clip has her. */
	constexpr float Catch = 0.13f;

	FVector2f PathAt(int32 K, float T)
	{
		const TArrayView<const FVector2f>& P = Paths[K];
		const float F = FMath::Clamp(T / Seconds[K], 0.f, 1.f) * (P.Num() - 1);
		const int32 I = FMath::Min(FMath::FloorToInt32(F), P.Num() - 2);
		return FMath::Lerp(P[I], P[I + 1], F - I);
	}
}

UDHClimbComponent::UDHClimbComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}

ADHAvocet* UDHClimbComponent::Her() const
{
	return Cast<ADHAvocet>(GetOwner());
}

bool UDHClimbComponent::Look(const FVector& Way, FEdge& Out) const
{
	const ADHAvocet* A = Her();
	const UCapsuleComponent* Cap = A->GetCapsuleComponent();
	const float Half = Cap->GetScaledCapsuleHalfHeight(), Wide = Cap->GetScaledCapsuleRadius();
	const FVector Feet = A->GetActorLocation() - FVector(0, 0, Half);
	FCollisionObjectQueryParams Solid(ECC_WorldStatic);
	Solid.AddObjectTypesToQuery(ECC_WorldDynamic);
	const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHClimb), false, A);
	const auto Fits = [](const FHitResult& H)
	{
		// only what would stop her counts, and nothing that would come down with her
		const UPrimitiveComponent* C = H.GetComponent();
		return C && C->GetCollisionResponseToChannel(ECC_Pawn) == ECR_Block && !C->IsSimulatingPhysics() && !Cast<APawn>(H.GetActor()) && !C->ComponentHasTag(TEXT("DHNoClimb"));
	};
	// ---- a wall before her, at whatever height it begins
	FHitResult Wall;
	bool bWall = false;
	for (const float Z : {20.f, 60.f, 100.f, 140.f, 170.f})
	{
		FHitResult H;
		const FVector At = Feet + FVector(0, 0, Z);
		if (GetWorld()->LineTraceSingleByObjectType(H, At, At + Way * (Wide + Arm), Solid, Q) && !H.bStartPenetrating && Fits(H) && FMath::Abs(H.ImpactNormal.Z) < 0.35 && (!bWall || H.Distance < Wall.Distance))
		{
			Wall = H;
			bWall = true;
		}
	}
	const FVector In = -Wall.ImpactNormal.GetSafeNormal2D();
	if (!bWall || (In | Way) < 0.6)
	{
		Why = TEXT("no wall");
		return false;
	}
	// ---- its top, a little way in
	const FVector Over = FVector(Wall.ImpactPoint.X, Wall.ImpactPoint.Y, Feet.Z) + In * 9.f;
	FHitResult Top;
	if (!GetWorld()->LineTraceSingleByObjectType(Top, Over + FVector(0, 0, Highest + 12.f), Over + FVector(0, 0, Lowest), Solid, Q) || Top.bStartPenetrating || !Fits(Top) || Top.ImpactNormal.Z < 0.82)
	{
		Why = TEXT("no edge in reach");
		return false;
	}
	Out.High = float(Top.ImpactPoint.Z - Feet.Z);
	if (Out.High > Highest)
	{
		Why = TEXT("too high");
		return false;
	}
	Out.On = Top.GetComponent();
	Out.In = In;
	Out.At = FVector(Wall.ImpactPoint.X, Wall.ImpactPoint.Y, Top.ImpactPoint.Z);
	// ---- a floor to stand on behind it, and room for her there and on the way
	const FCollisionShape Body = FCollisionShape::MakeCapsule(Wide - 6.f, Half - 4.f), Thin = FCollisionShape::MakeSphere(20.f);
	const FVector Up = FVector(A->GetActorLocation().X, A->GetActorLocation().Y, Out.At.Z + 70.f);
	for (const float D : {1.f, 0.62f})
	{
		const FVector End = Out.At + In * 45.f * D;
		FHitResult Floor;
		if (!GetWorld()->LineTraceSingleByObjectType(Floor, End + FVector(0, 0, 30.f), End - FVector(0, 0, 25.f), Solid, Q) || Floor.bStartPenetrating || !Fits(Floor) || Floor.ImpactNormal.Z < 0.75)
		{
			Why = TEXT("no floor behind it");
			continue;
		}
		if (GetWorld()->OverlapBlockingTestByChannel(End + FVector(0, 0, FMath::Max(Floor.ImpactPoint.Z - End.Z, 0.) + Half + 3.f), FQuat::Identity, ECC_Pawn, Body, Q))
		{
			Why = TEXT("no room to stand");
			continue;
		}
		FHitResult Block;
		if (GetWorld()->SweepSingleByChannel(Block, A->GetActorLocation() + FVector(0, 0, 30.f), Up.Z > A->GetActorLocation().Z + 30.f ? Up : A->GetActorLocation() + FVector(0, 0, 31.f), FQuat::Identity, ECC_Pawn, Thin, Q)
			|| GetWorld()->SweepSingleByChannel(Block, Up, End + FVector(0, 0, 70.f), FQuat::Identity, ECC_Pawn, Thin, Q))
		{
			Why = TEXT("something is in the way");
			continue;
		}
		Out.Deep = D;
		Why = TEXT("good");
		return true;
	}
	return false;
}

bool UDHClimbComponent::Try(const FVector& Way)
{
	using namespace DHClimbLocal;
	ADHAvocet* A = Her();
	const UCharacterMovementComponent* Mv = A->GetCharacterMovement();
	const float Now = GetWorld()->GetTimeSeconds();
	const FVector To = Way.GetSafeNormal2D();
	// only out of a jump of her own, and not again the moment she is up
	if (Kind || To.IsNearlyZero() || !Mv->IsFalling() || A->JumpCurrentCount < 1 || Now - Last < 0.3f || !A->Combat->CanAct())
	{
		return false;
	}
	FEdge E;
	if (!Look(To, E))
	{
		return false;
	}
	// what the jump clears by itself is left to it, and she reaches for a high edge at the top of the jump and not at the foot of the wall
	const float Rise = float(Mv->Velocity.Z), Still = Rise > 0.f ? Rise * Rise / (2.f * FMath::Max(-Mv->GetGravityZ(), 1.f)) : 0.f;
	if (Still > E.High + 4.f || (Rise > 170.f && E.High > Low))
	{
		Why = TEXT("still rising");
		return false;
	}
	Weapon = A->Arms->GetDrawn();
	if (!A->Sneak->EnterLedge())
	{
		return false;
	}
	Kind = E.High > Low ? 1 : 2;
	Deep = E.Deep;
	const float Yaw = float(E.In.Rotation().Yaw);
	Edge = FDHSpot(E.On.Get(), E.At, Yaw);
	From = FDHSpot(E.On.Get(), A->GetActorLocation() - FVector(0, 0, A->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()), A->GetActorRotation().Yaw);
	// she joins the clip where it has her as far below the edge as she is
	const int32 K = Kind - 1;
	Clock = 0.f;
	while (Clock < Seconds[K] && PathAt(K, Clock).Y < -E.High)
	{
		Clock += 1.f / 120.f;
	}
	Since = 0.f;
	if (E.On.IsValid() && E.On->GetOwner())
	{
		A->Sneak->AddTickPrerequisiteActor(E.On->GetOwner());
	}
	FDHStock::Play(this, TEXT("SW_DH_Step"), E.At, 0.45f, 0.82f, 1200.f);
	FDHNoise::Make(this, E.At, 3.f, A);
	return true;
}

bool UDHClimbComponent::Lead(float Dt, FName& Clip, float& Share)
{
	using namespace DHClimbLocal;
	ADHAvocet* A = Her();
	if (!Kind)
	{
		return false;
	}
	const int32 K = Kind - 1;
	Clock += Dt;
	Since += Dt;
	const FVector2f P = PathAt(K, Clock);
	const float Yaw = Edge.WorldYaw(), In = FMath::SmoothStep(0.f, 1.f, FMath::Min(Since / Catch, 1.f));
	const FVector To = Edge.World() + FRotator(0, Yaw, 0).Vector() * (P.X > 0.f ? P.X * Deep : P.X) + FVector(0, 0, P.Y);
	const float WasYaw = From.WorldYaw();
	A->SetActorLocationAndRotation(FMath::Lerp(From.World(), To, In) + FVector(0, 0, A->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 2.f),
		FRotator(0, WasYaw + FMath::FindDeltaAngleDegrees(WasYaw, Yaw) * In, 0), false, nullptr, ETeleportType::TeleportPhysics);
	Clip = K ? TEXT("Vault") : TEXT("PullUp");
	Share = Clock / Seconds[K];
	return Clock < Seconds[K];
}

void UDHClimbComponent::Done()
{
	if (!Kind)
	{
		return;
	}
	ADHAvocet* A = Her();
	const bool bUp = Clock >= DHClimbLocal::Seconds[Kind - 1];
	Kind = 0;
	Last = GetWorld()->GetTimeSeconds();
	if (bUp)
	{
		A->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
		FDHStock::Play(this, TEXT("SW_DH_Step"), A->GetActorLocation() - FVector(0, 0, 80), 0.4f, 0.95f, 1200.f);
	}
	if (Weapon != INDEX_NONE && A->Combat->CanAct())
	{
		// what she had in her hand is there again
		A->Arms->Draw(Weapon);
	}
	Weapon = INDEX_NONE;
}

FString UDHClimbComponent::Report() const
{
	return FString::Printf(TEXT("%s %.2f s, last look: %s"), Kind == 1 ? TEXT("pulls up") : Kind == 2 ? TEXT("goes over") : TEXT("not climbing"), Clock, *Why);
}
