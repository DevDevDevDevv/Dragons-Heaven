#include "DHMechWeapon.h"

#include "Components/CapsuleComponent.h"
#include "Components/LineBatchComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DHCombatTypes.h"
#include "DHCrowdSubsystem.h"
#include "DHFlashLight.h"
#include "DHHealthComponent.h"
#include "DHMech.h"
#include "DHMechDuel.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"

// ---------------------------------------------------------------------------------------------- shells and missiles
ADHShot::ADHShot()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics;
	Shape = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Shape"));
	RootComponent = Shape;
	Shape->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Shape->SetGenerateOverlapEvents(false);
	Shape->SetRenderCustomDepth(true);
	Shape->SetCustomDepthStencilValue(2);
}

ADHShot* ADHShot::Send(AActor* From, const FVector& At, const FPlan& Plan)
{
	UWorld* W = From ? From->GetWorld() : nullptr;
	if (!W)
	{
		return nullptr;
	}
	FActorSpawnParameters P;
	P.Owner = From;
	P.Instigator = Cast<APawn>(From);
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ADHShot* S = W->SpawnActor<ADHShot>(At, Plan.Velocity.Rotation(), P);
	if (S)
	{
		S->Plan = Plan;
		S->V = Plan.Velocity;
		S->Weave = FMath::FRand() * 10.f;
		if (UStaticMesh* M = Plan.Mesh ? FDHStock::Mesh(Plan.Mesh) : nullptr)
		{
			S->Shape->SetStaticMesh(M);
			S->SetActorScale3D(FVector(Plan.Scale));
		}
		if (UNiagaraSystem* N = FDHStock::Fx(Plan.Trail))
		{
			S->Smoke = UNiagaraFunctionLibrary::SpawnSystemAttached(N, S->Shape, NAME_None, FVector::ZeroVector, FRotator::ZeroRotator, EAttachLocation::KeepRelativeOffset, false);
			if (S->Smoke)
			{
				S->Smoke->SetUsingAbsoluteScale(true);
				S->Smoke->SetVariableFloat(TEXT("Size"), Plan.TrailSize);
				S->Smoke->SetVariableFloat(TEXT("Rate"), Plan.Coast > 0.f ? 12.f : 90.f);
			}
		}
		S->bLit = Plan.Coast <= 0.f;
	}
	return S;
}

void ADHShot::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Age += DeltaTime;
	const FVector From = GetActorLocation();
	if (!bLit && Age >= Plan.Coast)
	{
		bLit = true;
		FDHStock::Play(this, TEXT("SW_DH_MissileLight"), From, 0.7f, 1.f, 16000.f);
		if (Smoke)
		{
			Smoke->SetVariableFloat(TEXT("Rate"), 120.f);
		}
	}
	V.Z += GetWorld()->GetGravityZ() * Plan.Gravity * DeltaTime;
	if (bLit && Plan.Thrust > 0.f)
	{
		const AActor* T = Plan.Target.Get();
		const bool bLive = T && ADHMech::IsStanding(T);
		FVector Mark = bLive ? ADHMech::MiddleOf(T) : Plan.Aim;
		const float Away = FVector::Dist(Mark, From);
		if (bLive)
		{
			// flies to where the target will be
			Mark += T->GetVelocity() * FMath::Min(Away / FMath::Max(V.Size(), 1000.f), 1.6f);
			Plan.Aim = Mark;
		}
		// a little drunk on the way, straight at the end
		const float Loose = FMath::Clamp((Away - 1500.f) / 9000.f, 0.f, 1.f);
		const FVector Side = FVector(FMath::PerlinNoise1D(Weave + Age * 1.3f), FMath::PerlinNoise1D(Weave + 40.f + Age * 1.3f), FMath::PerlinNoise1D(Weave + 80.f + Age * 1.1f) + 0.12f) * Away * 0.34f * Loose;
		const FVector Want = (Mark + Side - From).GetSafeNormal();
		const float Speed = FMath::Min(V.Size() + Plan.Thrust * DeltaTime, Plan.TopSpeed);
		FVector Dir = V.GetSafeNormal();
		const float Bend = FMath::Acos(FMath::Clamp<float>(Dir | Want, -1.f, 1.f)), Most = FMath::DegreesToRadians(Plan.Turn) * DeltaTime * FMath::Clamp((Age - Plan.Coast) * 2.5f, 0.2f, 1.f);
		Dir = Bend <= Most ? Want : FQuat::Slerp(Dir.ToOrientationQuat(), Want.ToOrientationQuat(), Most / Bend).GetForwardVector();
		V = Dir * Speed;
	}
	const FVector To = From + V * DeltaTime;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHShot), true, this);
	Q.AddIgnoredActor(GetOwner());
	if (GetOwner())
	{
		TArray<AActor*> Hung;
		GetOwner()->GetAttachedActors(Hung);
		Q.AddIgnoredActors(Hung);
	}
	FHitResult H;
	const ADHMech* By = Cast<ADHMech>(GetOwner());
	const bool bWorld = GetWorld()->LineTraceSingleByChannel(H, From, To, ECC_Visibility, Q);
	if ((By && By->Strikes(From, bWorld ? FVector(H.ImpactPoint) : To, 130.f, H)) || bWorld)
	{
		SetActorLocation(H.ImpactPoint);
		End(&H);
		return;
	}
	SetActorLocationAndRotation(To, V.Rotation());
	if (Age > Plan.Life)
	{
		End(nullptr);
	}
}

void ADHShot::End(const FHitResult* Hit)
{
	AActor* Struck = Hit ? Hit->GetActor() : nullptr;
	AActor* From = GetOwner();
	if (Struck && Plan.Direct > 0.f)
	{
		UGameplayStatics::ApplyPointDamage(Struck, Plan.Direct, V.GetSafeNormal(), *Hit, GetInstigatorController(), From, UDHDamageBlast::StaticClass());
	}
	if (UDHBlastSubsystem* B = UDHBlastSubsystem::Get(this))
	{
		const bool bSolid = Struck && (Struck->IsA<APawn>());
		B->Burst(Plan.Tier, Hit ? FVector(Hit->ImpactPoint) : GetActorLocation(), Hit ? FVector(Hit->ImpactNormal) : -V.GetSafeNormal(), From, bSolid ? Struck : nullptr);
	}
	if (Smoke)
	{
		// the trail hangs on after the shell is gone
		Smoke->DetachFromComponent(FDetachmentTransformRules::KeepWorldTransform);
		Smoke->SetAutoDestroy(true);
		Smoke->Deactivate();
		Smoke->Rename(nullptr, GetWorld()->GetWorldSettings(), REN_DontCreateRedirectors);
		Smoke = nullptr;
	}
	Destroy();
}

// ---------------------------------------------------------------------------------------------- a line of light
ADHBeam::ADHBeam()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	const auto Part = [this](const TCHAR* Name)
	{
		UStaticMeshComponent* C = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		C->SetupAttachment(RootComponent);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetGenerateOverlapEvents(false);
		C->SetCastShadow(false);
		return C;
	};
	Tube = Part(TEXT("Tube"));
	Glow = Part(TEXT("Glow"));
}

ADHBeam* ADHBeam::Draw(UWorld* World, const FVector& From, const FVector& To, float InWidth, float Seconds, const FLinearColor& Core, const FLinearColor& Halo)
{
	UStaticMesh* M = FDHStock::Mesh(TEXT("SM_DH_Tube"));
	UMaterialInterface* Mat = FDHStock::Material(TEXT("M_DH_Beam"));
	if (!World || !M || !Mat)
	{
		return nullptr;
	}
	FActorSpawnParameters P;
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ADHBeam* R = World->SpawnActor<ADHBeam>(From, FRotator::ZeroRotator, P);
	if (R)
	{
		R->Width = InWidth;
		R->Life = Seconds;
		R->Tube->SetStaticMesh(M);
		R->Glow->SetStaticMesh(M);
		R->TubePaint = UMaterialInstanceDynamic::Create(Mat, R);
		R->GlowPaint = UMaterialInstanceDynamic::Create(Mat, R);
		R->TubePaint->SetVectorParameterValue(TEXT("Tint"), Core);
		R->TubePaint->SetScalarParameterValue(TEXT("Core"), 1.f);
		R->GlowPaint->SetVectorParameterValue(TEXT("Tint"), Halo);
		R->GlowPaint->SetScalarParameterValue(TEXT("Core"), 0.f);
		R->Tube->SetMaterial(0, R->TubePaint);
		R->Glow->SetMaterial(0, R->GlowPaint);
		R->Lay(From, To);
	}
	return R;
}

void ADHBeam::Lay(const FVector& From, const FVector& To)
{
	A = From;
	B = To;
	const float K = FMath::Clamp(1.f - Age / FMath::Max(Life, 0.01f), 0.f, 1.f), L = FMath::Max<float>((B - A).Size(), 1.f);
	SetActorLocationAndRotation(A, (B - A).Rotation());
	// the tube mesh is one metre long and one metre through, from its middle at the start
	Tube->SetRelativeScale3D(FVector(L, Width * FMath::Lerp(0.15f, 1.f, K), Width * FMath::Lerp(0.15f, 1.f, K)) * 0.01f);
	Glow->SetRelativeScale3D(FVector(L, Width * FMath::Lerp(3.4f, 2.6f, K), Width * FMath::Lerp(3.4f, 2.6f, K)) * 0.01f);
	if (TubePaint)
	{
		TubePaint->SetScalarParameterValue(TEXT("Fade"), K);
		GlowPaint->SetScalarParameterValue(TEXT("Fade"), K * K);
		TubePaint->SetScalarParameterValue(TEXT("Length"), L * 0.01f);
		GlowPaint->SetScalarParameterValue(TEXT("Length"), L * 0.01f);
	}
}

void ADHBeam::Hold(const FVector& From, const FVector& To, float NewWidth)
{
	Age = 0.f;
	Width = NewWidth;
	Lay(From, To);
}

void ADHBeam::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Age += DeltaTime;
	if (Age >= Life)
	{
		Destroy();
		return;
	}
	Lay(A, B);
}

// ---------------------------------------------------------------------------------------------- any weapon
UDHMechWeapon::UDHMechWeapon()
{
	PrimaryComponentTick.bCanEverTick = false;
}

void UDHMechWeapon::BeginPlay()
{
	Super::BeginPlay();
	Mech = Cast<ADHMech>(GetOwner());
	Fill();
}

void UDHMechWeapon::Fill()
{
	Rounds = FMath::Max(Magazine, 1);
	Cooldown = Loading = Wind = 0.f;
}

float UDHMechWeapon::Ready() const
{
	if (Loading > 0.f)
	{
		return 1.f - Loading / FMath::Max(ReloadTime, 0.01f);
	}
	return FMath::Clamp(1.f - Cooldown / FMath::Max(Interval, 0.01f), 0.f, 1.f);
}

float UDHMechWeapon::GetStroke() const
{
	const float Out = 0.06f;
	return Since > Out + StrokeTime ? 0.f : Stroke * (Since < Out ? Since / Out : FMath::Square(1.f - (Since - Out) / StrokeTime));
}

FVector UDHMechWeapon::Muzzle() const
{
	return Muzzles.Num() ? Mech->PlaceOf(Muzzles[Count % Muzzles.Num()]) + Barrel() * Ahead : Mech->GetActorLocation();
}

FVector UDHMechWeapon::Barrel() const
{
	return Muzzles.Num() ? Mech->WayOf(Muzzles[Count % Muzzles.Num()], Facing.GetSafeNormal()) : Mech->GetActorForwardVector();
}

FVector UDHMechWeapon::Line(float Give) const
{
	const FVector B = Barrel(), Want = (Mech->AimPoint - Muzzle()).GetSafeNormal(UE_SMALL_NUMBER, B);
	// the player's shot goes to the sight, though the barrel may be a little behind it
	const float Off = FMath::Acos(FMath::Clamp<float>(B | Want, -1.f, 1.f)), Most = FMath::DegreesToRadians(Mech->IsPlayerControlled() ? FMath::Max(Give, 16.f) : Give);
	return Off <= Most ? Want : FQuat::Slerp(B.ToOrientationQuat(), Want.ToOrientationQuat(), Most / Off).GetForwardVector();
}

void UDHMechWeapon::Flash(const TCHAR* Effect, const TCHAR* Sound, float Light, float Radius, float Volume)
{
	UWorld* W = GetWorld();
	const FVector At = Muzzle(), Way = Barrel();
	if (UNiagaraSystem* N = FDHStock::Fx(Effect))
	{
		UNiagaraFunctionLibrary::SpawnSystemAtLocation(W, N, At, Way.Rotation(), FVector::OneVector, true, true, ENCPoolMethod::AutoRelease);
	}
	FDHStock::Play(W, Sound, At, Volume, 1.f, FMath::Max(Radius * 9.f, 16000.f));
	if (Light > 0.f)
	{
		if (ADHFlashLight* F = W->SpawnActor<ADHFlashLight>(At + Way * 60.f, FRotator::ZeroRotator))
		{
			F->Begin(Light, Radius, 0.10f + 0.03f * Light);
		}
	}
}

void UDHMechWeapon::Spend()
{
	--Rounds;
	Cooldown = Interval;
	Since = 0.f;
	if (Rounds <= 0)
	{
		Loading = ReloadTime;
		if (ReloadTime <= 0.f)
		{
			Rounds = FMath::Max(Magazine, 1);
		}
	}
	Mech->AddHeat(HeatPerShot);
	Mech->Recoil(Barrel(), Kick, Heavy);
	Mech->Kicked(Kick, Heavy);
}

void UDHMechWeapon::Advance(float DeltaTime, bool bTrigger)
{
	if (!Mech)
	{
		return;
	}
	Since += DeltaTime;
	Cooldown = FMath::Max(Cooldown - DeltaTime, 0.f);
	if (Loading > 0.f)
	{
		Loading -= DeltaTime;
		if (Loading <= 0.f)
		{
			Loading = 0.f;
			Rounds = FMath::Max(Magazine, 1);
			FDHStock::Play(this, TEXT("SW_DH_Breech"), Mech->GetActorLocation(), 0.8f, 1.f, 9000.f);
		}
	}
	// a blade is swung, not fired: heat does not stop it
	const bool bWant = bTrigger && CanFire() && (IsA<UDHMechMelee>() || !Mech->IsOverheated());
	if (WindUp > 0.f)
	{
		// once begun it goes through: the machine has thrown its weight into it
		const bool bGoing = Wind > 0.f && CanFire();
		if (bWant && Wind <= 0.f)
		{
			FDHStock::Play(this, bPlants ? TEXT("SW_DH_Brace") : TEXT("SW_DH_Gather"), Muzzle(), 1.f, 1.f, 14000.f);
		}
		if (bWant || bGoing)
		{
			Wind = FMath::Min(Wind + DeltaTime / WindUp, 1.f);
			if (bPlants)
			{
				Mech->Plant(0.25f);
			}
			if (Wind >= 1.f)
			{
				Shoot();
				if (bPlants)
				{
					Mech->Plant(0.55f);
				}
				Wind = 0.999f;
			}
		}
		else
		{
			Wind = FMath::Max(Wind - DeltaTime / 0.6f, 0.f);
		}
	}
	else if (bWant)
	{
		Shoot();
	}
}

// ---------------------------------------------------------------------------------------------- guns
FVector UDHMechCannon::Lob(const FVector& From) const
{
	const FVector D = Mech->AimPoint - From;
	const float X = FMath::Max<float>(D.Size2D(), 100.f), G = -GetWorld()->GetGravityZ() * ShellGravity, V2 = ShellSpeed * ShellSpeed;
	const float S = V2 * V2 - G * (G * X * X + 2.f * D.Z * V2);
	// the high one of the two ways there; out of reach, as far as it goes
	const float Tan = S > 0.f ? (V2 + FMath::Sqrt(S)) / (G * X) : 1.f;
	return (D.GetSafeNormal2D() + FVector(0, 0, Tan)).GetSafeNormal();
}

void UDHMechCannon::Shoot()
{
	const FVector At = Muzzle();
	UDHCrowdSubsystem::Noise(this, At, 7000.f);
	const FVector Dir = FMath::VRandCone(bLobs ? Lob(At) : Line(), FMath::DegreesToRadians(Spread));
	if (bStream)
	{
		Stream.Add({At, Dir * ShellSpeed, 0.f});
		Flash(TEXT("NS_DH_MuzzleAuto"), TEXT("SW_DH_GunAuto"), Count % 2 ? 0.f : 0.7f, 1100.f, 0.8f);
	}
	else
	{
		const bool bSiege = Tier == EDHBlastTier::Siege;
		ADHShot::FPlan P;
		P.Tier = Tier;
		P.Direct = Direct;
		P.Velocity = Dir * ShellSpeed;
		P.Gravity = ShellGravity;
		P.Mesh = TEXT("SM_DH_Shell");
		P.Scale = ShellScale;
		P.Trail = bSiege ? TEXT("NS_DH_TrailSiege") : TEXT("NS_DH_TrailShell");
		P.TrailSize = bSiege ? 190.f : 80.f * ShellScale;
		ADHShot::Send(Mech, At, P);
		Flash(bSiege ? TEXT("NS_DH_MuzzleSiege") : TEXT("NS_DH_MuzzleShell"), bSiege ? TEXT("SW_DH_GunSiege") : bLobs ? TEXT("SW_DH_GunMortar") : TEXT("SW_DH_GunShell"), bSiege ? 5.f : 2.2f, bSiege ? 6500.f : 2800.f);
		// the blast from the muzzle lifts the sand under it
		FVector G, N;
		if (UDHBlastSubsystem* B = UDHBlastSubsystem::Get(this); B && FDHStock::Ground(GetWorld(), At, G, N, 50.f, bSiege ? 1500.f : 700.f))
		{
			B->Wave(G, bSiege ? 1900.f : 800.f, bSiege ? 190.f : 80.f, bSiege ? 1.3f : 0.8f);
		}
	}
	Spend();
	++Count;
}

void UDHMechCannon::Advance(float DeltaTime, bool bTrigger)
{
	Super::Advance(DeltaTime, bTrigger);
	if (!Mech || Stream.IsEmpty())
	{
		return;
	}
	UWorld* W = GetWorld();
	const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHStream), true, Mech);
	ULineBatchComponent* L = W->GetLineBatcher(UWorld::ELineBatcherType::World);
	for (int32 i = Stream.Num() - 1; i >= 0; --i)
	{
		FRound& S = Stream[i];
		const FVector From = S.P;
		S.V.Z += W->GetGravityZ() * ShellGravity * DeltaTime;
		S.P += S.V * DeltaTime;
		S.Age += DeltaTime;
		FHitResult H;
		const bool bWorld = W->LineTraceSingleByChannel(H, From, S.P, ECC_Visibility, Q);
		const bool bHit = Mech->Strikes(From, bWorld ? FVector(H.ImpactPoint) : S.P, 60.f, H) || bWorld;
		const FVector To = bHit ? FVector(H.ImpactPoint) : S.P, Tail = To - (To - From).GetClampedToMaxSize(1100.f);
		if (L)
		{
			L->DrawLine(Tail, To, FLinearColor(1.f, 0.42f, 0.10f) * 5.f, SDPG_World, 24.f, DeltaTime * 1.5f);
			L->DrawLine(FMath::Lerp(Tail, To, 0.3f), To, FLinearColor(1.f, 0.9f, 0.55f) * 9.f, SDPG_World, 10.f, DeltaTime * 1.5f);
		}
		if (bHit)
		{
			const FVector Dir = S.V.GetSafeNormal();
			Stream.RemoveAtSwap(i);
			if (AActor* A = H.GetActor())
			{
				UGameplayStatics::ApplyPointDamage(A, Direct, Dir, H, Mech->GetController(), Mech, UDHDamageBlast::StaticClass());
			}
			if (UDHBlastSubsystem* B = UDHBlastSubsystem::Get(this))
			{
				B->Burst(Tier, H.ImpactPoint, H.ImpactNormal, Mech, H.GetActor());
			}
		}
		else if (S.Age > 4.f)
		{
			Stream.RemoveAtSwap(i);
		}
	}
}

// ---------------------------------------------------------------------------------------------- missiles
UDHMechMissiles::UDHMechMissiles()
{
	Interval = 0.5f;
	ReloadTime = 7.f;
	HeatPerShot = 14.f;
	Kick = 0.f;
	Heavy = 0.15f;
	NearRange = 1800.f;
	FarRange = 22000.f;
}

void UDHMechMissiles::Shoot()
{
	Left = Salvo;
	Next = 0.f;
	Spend();
}

void UDHMechMissiles::Advance(float DeltaTime, bool bTrigger)
{
	Super::Advance(DeltaTime, bTrigger);
	if (!Mech || Left <= 0)
	{
		return;
	}
	Next -= DeltaTime;
	while (Left > 0 && Next <= 0.f)
	{
		Next += Gap;
		--Left;
		const FVector Way = FMath::VRandCone(Barrel(), FMath::DegreesToRadians(5.f));
		ADHShot::FPlan P;
		P.Tier = Tier;
		P.Direct = Direct;
		P.Velocity = Way * LaunchSpeed + Mech->GetVelocity() * 0.6f;
		P.Gravity = 0.25f;
		P.Thrust = Thrust;
		P.TopSpeed = TopSpeed;
		P.Turn = Turn;
		P.Coast = 0.16f + 0.1f * FMath::FRand();
		P.Target = Mech->IsLocked() ? Mech->GetLock() : nullptr;
		P.Aim = Mech->AimPoint + FMath::VRand() * 350.f;
		P.Mesh = TEXT("SM_DH_Missile");
		P.Scale = MissileScale;
		P.Trail = TEXT("NS_DH_TrailMissile");
		P.TrailSize = 70.f * MissileScale;
		ADHShot::Send(Mech, Muzzle(), P);
		Flash(TEXT("NS_DH_MuzzleMissile"), TEXT("SW_DH_MissileOut"), 1.1f, 1600.f, 0.85f);
		Mech->Recoil(Way, 14.f, 0.1f);
		Since = 0.f;
		++Count;
	}
}

// ---------------------------------------------------------------------------------------------- the beam
void UDHMechBeam::Shoot()
{
	Burning = BeamTime;
	SinceScorch = 0.f;
	LastEnd = FVector::ZeroVector;
	Flash(TEXT("NS_DH_MuzzleBeam"), TEXT("SW_DH_Beam"), 3.f, 4200.f);
	Spend();
	++Count;
}

void UDHMechBeam::Advance(float DeltaTime, bool bTrigger)
{
	Super::Advance(DeltaTime, bTrigger && Burning <= 0.f);
	if (!Mech)
	{
		return;
	}
	const FVector At = Muzzle();
	if (Wind > 0.f && Burning <= 0.f && CanFire())
	{
		if (!Gather)
		{
			if (UNiagaraSystem* N = FDHStock::Fx(TEXT("NS_DH_Gather")))
			{
				Gather = UNiagaraFunctionLibrary::SpawnSystemAtLocation(GetWorld(), N, At, FRotator::ZeroRotator, FVector::OneVector, false);
			}
		}
		if (Gather)
		{
			Gather->SetWorldLocation(At);
			Gather->SetVariableFloat(TEXT("Rate"), 20.f + 90.f * Wind);
			Gather->SetVariableFloat(TEXT("Size"), 40.f + 120.f * Wind);
			if (!Gather->IsActive())
			{
				Gather->Activate();
			}
		}
	}
	else if (Gather && Gather->IsActive())
	{
		Gather->Deactivate();
	}
	if (Burning <= 0.f)
	{
		return;
	}
	Burning -= DeltaTime;
	SinceScorch += DeltaTime;
	UWorld* W = GetWorld();
	const FVector Dir = Line(14.f);
	const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHBeam), true, Mech);
	FHitResult H;
	const bool bHit = W->LineTraceSingleByChannel(H, At, At + Dir * Reach, ECC_Visibility, Q);
	const FVector End = bHit ? FVector(H.ImpactPoint) : At + Dir * Reach;
	const float Flicker = 1.f + 0.22f * FMath::Sin(W->GetTimeSeconds() * 71.f) + 0.12f * FMath::Sin(W->GetTimeSeconds() * 113.f);
	if (IsValid(Ray))
	{
		Ray->Hold(At, End, Width * Flicker);
	}
	else
	{
		Ray = ADHBeam::Draw(W, At, End, Width, 0.28f, Core, Halo);
	}
	if (bHit)
	{
		if (AActor* A = H.GetActor(); A && A->CanBeDamaged() && A->IsA<APawn>())
		{
			// in ticks large enough that armour does not swallow them
			if (SinceScorch > 0.1f)
			{
				UGameplayStatics::ApplyPointDamage(A, DamagePerSecond * SinceScorch, Dir, H, Mech->GetController(), Mech, UDHDamageEnergy::StaticClass());
			}
		}
		if (SinceScorch > 0.1f)
		{
			SinceScorch = 0.f;
			if (UDHBlastSubsystem* B = UDHBlastSubsystem::Get(this))
			{
				// it ploughs a glowing furrow and throws the sand up behind it
				if (!H.GetActor() || !H.GetActor()->IsA<APawn>())
				{
					B->Crater(H.ImpactPoint, 130.f, 1.f, 30.f);
					B->Clods(H.ImpactPoint, 4, 900.f, 12.f, Dir * 0.4f);
				}
				B->Harm(H.ImpactPoint, 420.f, 26.f, 300.f, Mech, H.GetActor());
				B->Puff(H.ImpactPoint, FVector(0, 0, 500.f) - Dir * 200.f, 130.f, 1.4f, 1.f, 260.f, 0.f, 1.f);
			}
			if (UNiagaraSystem* N = FDHStock::Fx(TEXT("NS_DH_BeamHit")))
			{
				UNiagaraFunctionLibrary::SpawnSystemAtLocation(W, N, H.ImpactPoint, FRotationMatrix::MakeFromZ(H.ImpactNormal).Rotator(), FVector::OneVector, true, true, ENCPoolMethod::AutoRelease);
			}
			FDHStock::Shake(this, H.ImpactPoint, 0.25f, 7000.f);
		}
	}
}

// ---------------------------------------------------------------------------------------------- blades and claws
void UDHMechMelee::Shoot()
{
	At = 0.f;
	Which = Count % FMath::Max(Moves, 1);
	bGround = false;
	Cut.Reset();
	const FVector Way = (Mech->AimPoint - Mech->GetActorLocation()).GetSafeNormal2D(UE_SMALL_NUMBER, Mech->GetActorForwardVector());
	Mech->Lunge(Way, LungeSpeed, LungeTime);
	FDHStock::Play(this, TEXT("SW_DH_Swing"), Mech->GetActorLocation(), 1.f, 1.f, 12000.f);
	--Rounds;
	Rounds = FMath::Max(Magazine, 1);
	Cooldown = SwingTime + Interval;
	Since = 0.f;
	Mech->AddHeat(HeatPerShot);
	++Count;
}

void UDHMechMelee::Advance(float DeltaTime, bool bTrigger)
{
	// one swing at a time: the whole machine is in it
	bool bFree = At < 0.f;
	for (const UDHMechWeapon* X : Mech ? Mech->Weapons : TArray<TObjectPtr<UDHMechWeapon>>())
	{
		const UDHMechMelee* Other = Cast<UDHMechMelee>(X);
		bFree &= !Other || Other->At < 0.f;
	}
	Super::Advance(DeltaTime, bTrigger && bFree);
	if (!Mech || At < 0.f)
	{
		return;
	}
	const float Was = At;
	At += DeltaTime / FMath::Max(SwingTime, 0.1f);
	if (At >= HitFrom && Was <= HitTo)
	{
		Sweep();
		if (bStrikesGround && !bGround && At >= (HitFrom + HitTo) * 0.5f)
		{
			bGround = true;
			if (UDHBlastSubsystem* B = UDHBlastSubsystem::Get(this))
			{
				B->Burst(EDHBlastTier::Slam, Mech->GetActorLocation() - FVector(0, 0, Mech->GetSimpleCollisionHalfHeight()) + Mech->GetActorForwardVector() * Reach * 0.72f, FVector::UpVector, Mech);
			}
		}
	}
	if (At >= 1.f)
	{
		At = -1.f;
	}
}

bool UDHMechMelee::Now(FDHBlow& Out) const
{
	if (At < 0.f || At > HitTo)
	{
		return false;
	}
	Out.Way = Which % 2 ? EDHBlowWay::Left : EDHBlowWay::Right;
	Out.Damage = Damage;
	Out.Push = Push;
	Out.Due = (HitFrom - At) * SwingTime;
	Out.Left = (HitTo - At) * SwingTime;
	Out.Serial = Count;
	return true;
}

FVector UDHMechMelee::Front() const
{
	return Mech->GetActorForwardVector();
}

void UDHMechMelee::Sweep()
{
	UWorld* W = GetWorld();
	const FVector Middle = Mech->GetActorLocation(), Way = Front();
	TArray<FOverlapResult> Near;
	const float Out = Reach + Mech->GetSimpleCollisionRadius();
	FVector Heel, Point;
	const bool bSteel = Steel(Heel, Point);
	const FVector Was = bSteel && FVector::DistSquared(WasPoint, Point) < FMath::Square(900.) ? WasPoint : Point;
	WasPoint = Point;
	W->OverlapMultiByObjectType(Near, Middle, FQuat::Identity, FCollisionObjectQueryParams(FCollisionObjectQueryParams::AllDynamicObjects), FCollisionShape::MakeSphere(Out));
	for (const FOverlapResult& O : Near)
	{
		AActor* A = O.GetActor();
		UPrimitiveComponent* C = O.GetComponent();
		if (!A || !C || A == Mech || A->IsAttachedTo(Mech) || A->IsA<ADHShot>() || Cut.Contains(A))
		{
			continue;
		}
		const FVector To = (A->GetActorLocation() - Middle).GetSafeNormal2D();
		if ((To | Way) < FMath::Cos(FMath::DegreesToRadians(Arc)) && FVector::Dist2D(A->GetActorLocation(), Middle) > Mech->GetSimpleCollisionRadius() * 1.6f)
		{
			continue;
		}
		if (ADHMech* M = Cast<ADHMech>(A); M && M->Duel && Mech->Duel && !M->IsWrecked())
		{
			// machine against machine: it lands where steel really comes to steel, and then it is judged
			FVector Where = FMath::Lerp(ADHMech::MiddleOf(M), Middle, 0.15f);
			if (bSteel)
			{
				if (Cut.IsEmpty() && Mech->Duel->Past <= 0.f)
				{
					Mech->Duel->Past = 9999.f;
				}
				const float Wide = M->GetSimpleCollisionRadius(), Tall = M->GetSimpleCollisionHalfHeight();
				const FVector Low = M->GetActorLocation() - FVector(0, 0, FMath::Max(Tall - Wide, 0.f)), High = M->GetActorLocation() + FVector(0, 0, FMath::Max(Tall - Wide, 0.f));
				FVector P, Q, P2, Q2;
				FMath::SegmentDistToSegmentSafe(Heel, Point, Low, High, P, Q);
				FMath::SegmentDistToSegmentSafe(Was, Point, Low, High, P2, Q2);
				if (FVector::DistSquared(P2, Q2) < FVector::DistSquared(P, Q))
				{
					P = P2;
					Q = Q2;
				}
				if (FVector::Dist(P, Q) > Wide + 110.f)
				{
					Mech->Duel->Past = FMath::Min(Mech->Duel->Past, static_cast<float>(FVector::Dist(P, Q)) - Wide);
					continue;
				}
				Where = Q + (P - Q).GetClampedToMaxSize(Wide * 0.8f);
			}
			Cut.Add(A);
			Mech->Duel->Past = 0.f;
			FDHBlow B;
			if (!Now(B))
			{
				B.Damage = Damage;
				B.Push = Push;
			}
			const EDHMeet How = Mech->Duel->Land(this, B, M, Where);
			Met(How);
			if (How == EDHMeet::Parried || How == EDHMeet::Clash)
			{
				return;
			}
			continue;
		}
		Cut.Add(A);
		FHitResult H;
		H.ImpactPoint = H.Location = FMath::Lerp(ADHMech::MiddleOf(A), Middle, 0.15f);
		H.ImpactNormal = H.Normal = -To;
		H.Component = C;
		H.HitObjectHandle = FActorInstanceHandle(A);
		UGameplayStatics::ApplyPointDamage(A, Damage, To, H, Mech->GetController(), Mech, UDHDamageHeavy::StaticClass());
		if (!IsValid(A))
		{
			continue;
		}
		const FVector Shove = (To + FVector(0, 0, 0.25f)) * Push;
		if (C->IsSimulatingPhysics())
		{
			C->AddImpulse(Shove * FDHStock::Give(C), NAME_None, true);
		}
		else if (ADHMech* M = Cast<ADHMech>(A))
		{
			M->GetCharacterMovement()->AddImpulse(Shove / FMath::Max(M->Footing, 0.3f), true);
		}
		else if (ACharacter* Who = Cast<ACharacter>(A))
		{
			Who->GetCharacterMovement()->AddImpulse(Shove, true);
		}
		if (A->IsA<APawn>())
		{
			const bool bMetal = !A->IsA<ACharacter>() || A->IsA<ADHMech>();
			if (UNiagaraSystem* N = FDHStock::Fx(bMetal ? TEXT("NS_DH_Clash") : TEXT("NS_DH_HitSmall")))
			{
				UNiagaraFunctionLibrary::SpawnSystemAtLocation(W, N, H.ImpactPoint, To.Rotation(), FVector::OneVector, true, true, ENCPoolMethod::AutoRelease);
			}
			if (bMetal)
			{
				FDHStock::Play(this, TEXT("SW_DH_Clash"), H.ImpactPoint, 1.f, 1.f, 20000.f);
				FDHStock::Shake(this, H.ImpactPoint, 0.9f, 7000.f);
				Mech->Recoil(Way, 40.f, 0.5f);
			}
		}
	}
}

// ---------------------------------------------------------------------------------------------- sensors
void UDHMechSensors::Shoot()
{
	Mech->Seeing = Seconds;
	FDHStock::Play(this, TEXT("SW_DH_Sweep"), Mech->GetActorLocation(), 1.f, 1.f, 30000.f);
	float Best = TNumericLimits<float>::Max();
	AActor* Near = nullptr;
	for (AActor* A : Mech->Foes(Mech->LockRange))
	{
		const float D = FVector::DistSquared(A->GetActorLocation(), Mech->AimPoint);
		if (D < Best)
		{
			Best = D;
			Near = A;
		}
	}
	if (Near && !Mech->GetLock())
	{
		Mech->SetLock(Near, true);
	}
	if (UDHBlastSubsystem* B = UDHBlastSubsystem::Get(this))
	{
		B->Wave(Mech->GetActorLocation() - FVector(0, 0, Mech->GetSimpleCollisionHalfHeight()), 3800.f, 60.f, 1.8f);
	}
	Spend();
	++Count;
}
