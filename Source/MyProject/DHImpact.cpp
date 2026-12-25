#include "DHImpact.h"

#include "CanvasItem.h"
#include "Components/AudioComponent.h"
#include "Components/DecalComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DHAirship.h"
#include "DHBlast.h"
#include "DHCoverComponent.h"
#include "DHHoverVehicle.h"
#include "DHMech.h"
#include "DHSound.h"
#include "DHVitalsComponent.h"
#include "DHWeaponComponent.h"
#include "DHWeaponData.h"
#include "Engine/Canvas.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Components/CapsuleComponent.h"
#include "Components/LineBatchComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/HUD.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "SubmixEffects/AudioMixerSubmixEffectEQ.h"

namespace DHImpactLocal
{
	const APawn* She(const UWorld* W)
	{
		const APlayerController* PC = W ? W->GetFirstPlayerController() : nullptr;
		return PC ? PC->GetPawn() : nullptr;
	}

	FVector HeadOf(const AActor* A)
	{
		return A->GetActorLocation() + FVector(0., 0., A->GetSimpleCollisionHalfHeight() * 0.75f);
	}

	bool SameSide(const AActor* A, const AActor* B)
	{
		const UDHVitalsComponent *VA = UDHVitalsComponent::Of(A), *VB = UDHVitalsComponent::Of(B);
		return A == B || (VA && VB && VA->Team == VB->Team);
	}
}

// ---------------------------------------------------------------------------------------------- the number
void UDHSuppression::Feel(const AActor* Who, float Amount, const FVector& From)
{
	UWorld* W = Who ? Who->GetWorld() : nullptr;
	UDHSuppression* Me = W ? W->GetSubsystem<UDHSuppression>() : nullptr;
	if (!Me || Amount <= 0.f)
	{
		return;
	}
	// heavy and steady people mind it less, as they mind blows less
	const UDHVitalsComponent* V = UDHVitalsComponent::Of(Who);
	FNerve& N = Me->Nerves.FindOrAdd(Who);
	// each further shot adds less: a hail of fire comes near 1 and does not sit there
	N.Share += (1.f - N.Share) * FMath::Min(Amount / FMath::Max(V ? V->Poise : 1.f, 0.5f), 0.8f);
	N.From = From;
	N.Last = W->GetTimeSeconds();
}

float UDHSuppression::GetShare(const AActor* Who)
{
	const UWorld* W = Who ? Who->GetWorld() : nullptr;
	const UDHSuppression* Me = W ? W->GetSubsystem<UDHSuppression>() : nullptr;
	const FNerve* N = Me ? Me->Nerves.Find(Who) : nullptr;
	return N ? N->Share : 0.f;
}

void UDHSuppression::Line(const UObject* Context, const AActor* Shooter, const FVector& From, const FVector& To, float Weight)
{
	UWorld* W = Context ? Context->GetWorld() : nullptr;
	UDHSuppression* Me = W ? W->GetSubsystem<UDHSuppression>() : nullptr;
	if (!Me)
	{
		return;
	}
	for (const TWeakObjectPtr<APawn>& P : Me->People)
	{
		const APawn* Who = P.Get();
		if (!Who)
		{
			continue;
		}
		const FVector Head = DHImpactLocal::HeadOf(Who), Next = FMath::ClosestPointOnSegment(Head, From, To);
		const double Off = FVector::DistSquared(Next, Head);
		// nearest at either end of this frame's piece: another frame tells of it, or it ends there and Near does
		if (Off > FMath::Square(Close) || FVector::DistSquared(Next, To) < 1. || FVector::DistSquared(Next, From) < 1. || DHImpactLocal::SameSide(Shooter, Who))
		{
			continue;
		}
		++Me->Passed;
		Feel(Who, 0.07f * Weight * (1.f - 0.6f * float(FMath::Sqrt(Off)) / Close), Shooter ? Shooter->GetActorLocation() : From);
	}
}

void UDHSuppression::Near(const UObject* Context, const AActor* Shooter, const FVector& At, float Radius, float Amount)
{
	UWorld* W = Context ? Context->GetWorld() : nullptr;
	UDHSuppression* Me = W ? W->GetSubsystem<UDHSuppression>() : nullptr;
	if (!Me)
	{
		return;
	}
	for (const TWeakObjectPtr<APawn>& P : Me->People)
	{
		const APawn* Who = P.Get();
		const double Far = Who ? FVector::Dist(Who->GetActorLocation(), At) : Radius;
		if (Far < Radius && !DHImpactLocal::SameSide(Shooter, Who))
		{
			Feel(Who, Amount * (1.f - 0.7f * float(Far) / Radius), At);
		}
	}
}

void UDHSuppression::Gather()
{
	People.Reset();
	const APawn* She = DHImpactLocal::She(GetWorld());
	for (TActorIterator<APawn> It(GetWorld()); She && It; ++It)
	{
		const UDHVitalsComponent* V = UDHVitalsComponent::Of(*It);
		if (V && V->IsAlive() && FVector::DistSquared(It->GetActorLocation(), She->GetActorLocation()) < FMath::Square(9000.))
		{
			People.Add(*It);
		}
	}
	for (auto It = Nerves.CreateIterator(); It; ++It)
	{
		if (!It.Key().IsValid() || It.Value().Share < 0.004f)
		{
			It.RemoveCurrent();
		}
	}
}

// ---------------------------------------------------------------------------------------------- the warning
void FDHImpact::Aimed(const AActor* Shooter, const AActor* Target, float SecondsLeft)
{
	UWorld* W = Shooter ? Shooter->GetWorld() : nullptr;
	UDHSuppression* Me = W ? W->GetSubsystem<UDHSuppression>() : nullptr;
	if (!Me || !Target || Target != DHImpactLocal::She(W))
	{
		return;
	}
	const double Now = W->GetTimeSeconds();
	UDHSuppression::FAim* A = Me->Aims.FindByPredicate([Shooter](const UDHSuppression::FAim& B) { return B.Who == Shooter; });
	if (!A)
	{
		A = &Me->Aims.AddDefaulted_GetRef();
		A->Who = Shooter;
		A->Began = Now;
		++Me->Warnings;
		Me->Shortest = FMath::Min(Me->Shortest, SecondsLeft);
	}
	A->At = Now + SecondsLeft;
	if (!A->Note.IsValid() && SecondsLeft > Hush)
	{
		if (USoundBase* S = FDHSound::Take(TEXT("SW_DH_LoopAim")))
		{
			A->Note = UGameplayStatics::SpawnSoundAttached(S, Shooter->GetRootComponent(), NAME_None, FVector(0., 0., 60.), EAttachLocation::KeepRelativeOffset, true, 0.001f, 0.8f, 0.f, FDHSound::Fall(16000.f, false), nullptr, false);
			A->bHushed = false;
		}
	}
}

void FDHImpact::AimOff(const AActor* Shooter)
{
	UWorld* W = Shooter ? Shooter->GetWorld() : nullptr;
	if (UDHSuppression* Me = W ? W->GetSubsystem<UDHSuppression>() : nullptr)
	{
		for (int32 I = Me->Aims.Num() - 1; I >= 0; --I)
		{
			if (Me->Aims[I].Who == Shooter)
			{
				Me->Quiet(Me->Aims[I]);
				Me->Aims.RemoveAt(I);
			}
		}
	}
}

void UDHSuppression::Quiet(FAim& A)
{
	if (UAudioComponent* N = A.Note.Get())
	{
		N->FadeOut(0.03f, 0.f);
		N->bAutoDestroy = true;
	}
	A.Note = nullptr;
}

// ---------------------------------------------------------------------------------------------- blows
void UDHPushPattern::UpdateShakePatternImpl(const FCameraShakePatternUpdateParams& Params, FCameraShakePatternUpdateResult& R)
{
	Age += Params.DeltaTime;
	// there in two hundredths of a second, back over the rest, a hair past the middle
	const float T = FMath::Clamp(Age / Lasts, 0.f, 1.f), K = FMath::Min(Age / 0.022f, 1.f) * FMath::Exp(-T * 4.2f) * FMath::Cos(T * 4.6f) * (1.f - T * T);
	R.Location = FVector(9.f * K, 0., 0.) * Params.GetTotalScale();
	R.FOV = -1.1f * K * Params.GetTotalScale();
}

UDHPush::UDHPush(const FObjectInitializer& O) : Super(O.SetDefaultSubobjectClass(TEXT("RootShakePattern"), UDHPushPattern::StaticClass()))
{
	bSingleInstance = true;
}

namespace DHImpactLocal
{
	struct FTool
	{
		const TCHAR *Name, *Sound;
	};
	const FTool Tools[] = {
		{TEXT("Fist"), TEXT("SW_DH_BlowFist")}, {TEXT("Palm"), TEXT("SW_DH_BlowPalm")}, {TEXT("Elbow"), TEXT("SW_DH_BlowElbow")}, {TEXT("Knee"), TEXT("SW_DH_BlowKnee")},
		{TEXT("Foot"), TEXT("SW_DH_BlowFoot")}, {TEXT("Shoulder"), TEXT("SW_DH_BlowShoulder")}, {TEXT("Shaft"), TEXT("SW_DH_BlowShaft")}, {TEXT("Point"), TEXT("SW_DH_BlowPoint")},
		{TEXT("Blade"), TEXT("SW_DH_BlowPoint")}, {TEXT("Butt"), TEXT("SW_DH_BlowButt")}};
	const FTool Cues[] = {
		{TEXT("Grip"), TEXT("SW_DH_MoveGrip")}, {TEXT("Cloth"), TEXT("SW_DH_MoveCloth")}, {TEXT("Shove"), TEXT("SW_DH_MoveShove")}, {TEXT("Disarm"), TEXT("SW_DH_MoveDisarm")},
		{TEXT("Air"), TEXT("SW_DH_MoveAir")}, {TEXT("AirHeavy"), TEXT("SW_DH_MoveAirHeavy")}, {TEXT("Wall"), TEXT("SW_DH_OnWall")}, {TEXT("Floor"), TEXT("SW_DH_BodyFall")}};

	bool Hard(FName Tool) { return Tool == TEXT("Shaft") || Tool == TEXT("Point") || Tool == TEXT("Blade") || Tool == TEXT("Butt"); }

	const TCHAR* Met(const FDHHit& Hit, const UDHVitalsComponent* V)
	{
		const EDHShell Shell = V ? V->Shell : EDHShell::Cloth;
		const EDHBodyPart Part = Hit.Part != EDHBodyPart::Unknown ? Hit.Part : V ? V->PartAt(Hit.Point, Hit.Limb.IsNone() ? Hit.Bone : Hit.Limb) : EDHBodyPart::Body;
		if (Part == EDHBodyPart::Head)
		{
			return Shell == EDHShell::Plate ? TEXT("SW_DH_OnHelmet") : TEXT("SW_DH_OnSkin");
		}
		// arms and legs are never in plate: there it is what is worn under it
		return Shell == EDHShell::Plate && Part == EDHBodyPart::Body ? TEXT("SW_DH_OnPlate") : Shell == EDHShell::Cloth ? TEXT("SW_DH_OnCloth") : TEXT("SW_DH_OnLeather");
	}

	void Push(const AActor* Who, const FVector& Way, float Much)
	{
		const APawn* P = Cast<APawn>(Who);
		if (APlayerController* PC = P ? Cast<APlayerController>(P->GetController()) : nullptr; PC && Much > 0.f)
		{
			PC->ClientStartCameraShake(UDHPush::StaticClass(), FMath::Min(Much, 1.4f), ECameraShakePlaySpace::UserDefined, Way.Rotation());
		}
	}
}

float FDHImpact::Blow(const FDHHit& Hit, AActor* By, AActor* On, float Stop, float Shake)
{
	using namespace DHImpactLocal;
	UWorld* W = On ? On->GetWorld() : nullptr;
	UDHSuppression* Me = W ? W->GetSubsystem<UDHSuppression>() : nullptr;
	if (!Me)
	{
		return Stop;
	}
	const APawn* Player = She(W);
	const bool bHers = Player && (By == Player || On == Player), bHeavy = Hit.Kind == EDHHitKind::Heavy || Hit.Reel >= EDHReel::Heavy;
	const double Now = W->GetTimeSeconds();
	// three blows of others at once are a brawl, ten are noise
	bool bHeard = bHers;
	for (int32 I = 0; I < 3 && !bHeard; ++I)
	{
		if (Now - Me->Others[I] > 0.35)
		{
			Me->Others[I] = Now;
			bHeard = true;
		}
	}
	const UDHVitalsComponent* V = UDHVitalsComponent::Of(On);
	const TCHAR* Surface = Met(Hit, V);
	const bool bMetal = !Hit.bBlocked && (FCString::Strcmp(Surface, TEXT("SW_DH_OnPlate")) == 0 || FCString::Strcmp(Surface, TEXT("SW_DH_OnHelmet")) == 0);
	if (bHeard)
	{
		const TCHAR* Struck = Tools[0].Sound;
		for (const FTool& T : Tools)
		{
			Struck = Hit.Tool == T.Name ? T.Sound : Struck;
		}
		const float Loud = (bHers ? 1.f : 0.6f) * FMath::GetMappedRangeValueClamped(FVector2f(5.f, 26.f), FVector2f(0.62f, 1.f), Hit.Damage), Reach = bHeavy ? 3600.f : 2600.f;
		FDHSound::Play(W, Struck, Hit.Point, Loud * (Hit.bBlocked ? 0.55f : 1.f), 1.f, Reach);
		FDHSound::Play(W, Hit.bBlocked ? (Hard(Hit.Tool) ? TEXT("SW_DH_HitHook") : TEXT("SW_DH_HitGuard")) : Surface, Hit.Point, Loud * (bMetal ? 0.8f : 0.7f), 1.f, Reach);
		if (bHeavy && !Hit.bBlocked)
		{
			FDHSound::Play(W, TEXT("SW_DH_BlowHeavy"), Hit.Point, Loud * 0.85f, 1.f, Reach);
		}
		++Me->Blows.FindOrAdd(FName(*FString::Printf(TEXT("%s/%s"), *Hit.Tool.ToString(), Surface + 6)));
	}
	// dust beaten out of clothes, sparks off plate, and a scuff of sand where a hard blow drives the feet back
	if (UNiagaraSystem* N = FDHStock::Fx(bMetal && Hard(Hit.Tool) ? TEXT("NS_DH_HitHard") : bHeavy ? TEXT("NS_DH_BlowHeavy") : TEXT("NS_DH_BlowLight")))
	{
		UDHWeaponComponent::Puff(W, N, Hit.Point, (-Hit.Direction).Rotation());
	}
	const ACharacter* Them = Cast<ACharacter>(On);
	if (bHeavy && Them && Them->GetCharacterMovement() && Them->GetCharacterMovement()->IsMovingOnGround())
	{
		if (UNiagaraSystem* N = FDHStock::Fx(TEXT("NS_DH_BlowScuff")))
		{
			UDHWeaponComponent::Puff(W, N, Them->GetActorLocation() - FVector(0, 0, Them->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() - 4.f), Hit.Direction.Rotation());
		}
	}
	const float Felt = Shake * (Hit.bBlocked ? 0.6f : 1.f) * (bMetal ? 1.15f : 1.f);
	Push(By, Hit.Direction, Felt * 0.8f);
	Push(On, Hit.Direction, Felt * 1.2f);
	// the pause belongs to blows that mean something, and she is never held more than so long in any one second
	float Hang = bHeavy || Hit.bCounter ? Stop * (Hit.bBlocked ? 0.6f : 1.f) : 0.f;
	if (bHers && Hang > 0.f)
	{
		constexpr float Most = 0.18f;
		Me->Held = FMath::Max(Me->Held - float(Now - Me->HeldAt) * Most, 0.f);
		Me->HeldAt = Now;
		Hang = FMath::Clamp(Hang, 0.f, FMath::Max(Most - Me->Held, 0.f));
		Hang = Hang < 0.02f ? 0.f : Hang;
		Me->Held += Hang;
		Me->HeldMost = FMath::Max(Me->HeldMost, Me->Held);
	}
	return Hang;
}

void FDHImpact::Streak(const UObject* Context, const FVector& From, const FVector& To, float Long, const FLinearColor& Colour, float Width, float Seconds)
{
	UWorld* W = Context ? Context->GetWorld() : nullptr;
	ULineBatchComponent* L = W && Width > 0.f ? W->GetLineBatcher(UWorld::ELineBatcherType::World) : nullptr;
	if (!L)
	{
		return;
	}
	const APlayerController* P = W->GetFirstPlayerController();
	const bool bEyes = P && P->PlayerCameraManager;
	const FVector Eye = bEyes ? P->PlayerCameraManager->GetCameraLocation() : From;
	const float Lens = bEyes ? FMath::Tan(FMath::DegreesToRadians(P->PlayerCameraManager->GetFOVAngle() * 0.5f)) : 1.f;
	const FVector Tail = To - (To - From).GetClampedToMaxSize(Long);
	constexpr int32 Parts = 5;
	for (int32 I = 0; I < Parts; ++I)
	{
		const float T = float(I + 1) / Parts;
		const FVector A = FMath::Lerp(Tail, To, double(I) / Parts), B = FMath::Lerp(Tail, To, double(T));
		const float Away = bEyes ? float(FMath::PointDistToSegment(Eye, A, B)) : 1000.f;
		if (bEyes && Away < 90.f)
		{
			continue;	// through the camera: it would be a bar across the whole picture
		}
		// between a hair and a thin stroke: a part of the width of the picture at that distance
		const float Across = 2.f * Away * Lens, Thick = FMath::Clamp(Width, Across * 0.0008f, Across * 0.0028f) * FMath::Lerp(0.25f, 1.f, T);
		L->DrawLine(A, B, FMath::Lerp(Colour * 0.8f, Colour * 1.7f + FLinearColor(0.25f, 0.22f, 0.16f), T * T), SDPG_World, Thick, Seconds);
	}
}

// ---------------------------------------------------------------------------------------------- shots
namespace DHImpactLocal
{
	/** Words in the names of meshes. The first that fits counts, so what is special stands above what is common. */
	const TPair<const TCHAR*, EDHStruck> Words[] = {
		{TEXT("Banner"), EDHStruck::Cloth}, {TEXT("Canopy"), EDHStruck::Cloth}, {TEXT("Tent"), EDHStruck::Cloth}, {TEXT("Yurt"), EDHStruck::Cloth}, {TEXT("Rug"), EDHStruck::Cloth},
		{TEXT("Flag"), EDHStruck::Cloth}, {TEXT("Sofa"), EDHStruck::Cloth}, {TEXT("Bed"), EDHStruck::Cloth}, {TEXT("Cushion"), EDHStruck::Cloth}, {TEXT("Curtain"), EDHStruck::Cloth}, {TEXT("Sack"), EDHStruck::Cloth},
		{TEXT("Pipes"), EDHStruck::Steel}, {TEXT("Tank"), EDHStruck::Steel}, {TEXT("Lamp"), EDHStruck::Steel}, {TEXT("Pole"), EDHStruck::Steel}, {TEXT("Tram"), EDHStruck::Steel}, {TEXT("Barrier"), EDHStruck::Steel},
		{TEXT("Bollard"), EDHStruck::Steel}, {TEXT("Pump"), EDHStruck::Steel}, {TEXT("Skiff"), EDHStruck::Steel}, {TEXT("Hauler"), EDHStruck::Steel}, {TEXT("Wreck"), EDHStruck::Steel}, {TEXT("Mast"), EDHStruck::Steel},
		{TEXT("Cooler"), EDHStruck::Steel}, {TEXT("Stove"), EDHStruck::Steel}, {TEXT("Locker"), EDHStruck::Steel}, {TEXT("Safe"), EDHStruck::Steel}, {TEXT("Hangar"), EDHStruck::Steel}, {TEXT("Highwalk"), EDHStruck::Steel},
		{TEXT("Crate"), EDHStruck::Wood}, {TEXT("Table"), EDHStruck::Wood}, {TEXT("Bench"), EDHStruck::Wood}, {TEXT("Rack"), EDHStruck::Wood}, {TEXT("Stall"), EDHStruck::Wood}, {TEXT("Desk"), EDHStruck::Wood},
		{TEXT("Chair"), EDHStruck::Wood}, {TEXT("Stool"), EDHStruck::Wood}, {TEXT("Shelf"), EDHStruck::Wood}, {TEXT("Cabinet"), EDHStruck::Wood}, {TEXT("Cupboard"), EDHStruck::Wood}, {TEXT("Notice"), EDHStruck::Wood},
		{TEXT("Sign"), EDHStruck::Wood}, {TEXT("Billboard"), EDHStruck::Wood}, {TEXT("Cart"), EDHStruck::Wood}, {TEXT("Barrel"), EDHStruck::Wood}, {TEXT("Palms"), EDHStruck::Wood}, {TEXT("Tree"), EDHStruck::Wood},
		{TEXT("Camp_"), EDHStruck::Wood}, {TEXT("DH_S_"), EDHStruck::Steel}};

	struct FLook
	{
		float Long, Wide, Bright;
	};
	/** By EDHShotLook: how long the stroke is, how wide and how bright, as a share of what the weapon says. */
	const FLook Looks[] = {{620.f, 0.9f, 0.85f}, {480.f, 1.35f, 1.f}, {230.f, 0.75f, 0.7f}, {1350.f, 0.8f, 0.95f}, {420.f, 1.5f, 1.15f}};

	/** Marks lie on what was hit and go with it; the oldest makes room. */
	TArray<TWeakObjectPtr<UDecalComponent>> Marks;
	constexpr int32 MostMarks = 40;
}

EDHStruck FDHImpact::SurfaceOf(const FHitResult& Hit)
{
	if (FDHStock::IsSand(Hit))
	{
		return EDHStruck::Sand;
	}
	const AActor* A = Hit.GetActor();
	if (A && (A->IsA<ADHMech>() || A->IsA<ADHHoverVehicle>()))
	{
		return EDHStruck::Steel;
	}
	const UStaticMeshComponent* C = Cast<UStaticMeshComponent>(Hit.GetComponent());
	if (const UStaticMesh* Mesh = C ? C->GetStaticMesh() : nullptr)
	{
		static TMap<FObjectKey, EDHStruck> Known;
		if (const EDHStruck* Is = Known.Find(Mesh))
		{
			return *Is;
		}
		const FString Name = Mesh->GetName();
		EDHStruck Is = EDHStruck::Stone;
		for (const TPair<const TCHAR*, EDHStruck>& W : DHImpactLocal::Words)
		{
			if (Name.Contains(W.Key))
			{
				Is = W.Value;
				break;
			}
		}
		return Known.Add(Mesh, Is);
	}
	// the solids of the ship are boxes without a mesh
	const ADHAirship* Ship = ADHAirship::Get(A);
	return Ship && Ship->Holds(Hit.ImpactPoint, 200.f) ? EDHStruck::Steel : EDHStruck::Stone;
}

void FDHImpact::Shot(const UObject* Context, const FVector& From, const FVector& To, const UDHWeaponData& Gun, float Seconds)
{
	const DHImpactLocal::FLook& L = DHImpactLocal::Looks[FMath::Min(int32(Gun.Shot), int32(UE_ARRAY_COUNT(DHImpactLocal::Looks)) - 1)];
	Streak(Context, From, To, L.Long, Gun.TracerColour * L.Bright, Gun.TracerWidth * L.Wide, Seconds);
}

void FDHImpact::Landed(const UObject* Context, const FHitResult& Hit, const UDHWeaponData& Gun, const FVector& Dir)
{
	const EDHStruck On = SurfaceOf(Hit);
	const FVector N = Hit.ImpactNormal;
	if (On == EDHStruck::Sand)
	{
		UDHWeaponComponent::Blast(Context, Hit.ImpactPoint + N * 8.f, 260.f, FDHStock::Fx(TEXT("NS_DH_HitSand")), nullptr, 0.f, N.Rotation());
		return;
	}
	const TCHAR* Effect = On == EDHStruck::Steel ? TEXT("NS_DH_HitHard") : On == EDHStruck::Wood ? TEXT("NS_DH_HitWood") : On == EDHStruck::Cloth ? TEXT("NS_DH_HitCloth") : TEXT("NS_DH_HitStone");
	// sparks fly on the way the shot was going, dust and splinters come back out of the hole
	const FVector Out = On == EDHStruck::Steel ? (Dir.MirrorByVector(N) + N * 0.8).GetSafeNormal() : N;
	UDHWeaponComponent::Blast(Context, Hit.ImpactPoint + N * 5.f, 220.f, FDHStock::Fx(Effect), nullptr, On == EDHStruck::Steel ? Gun.Flash * 0.7f : 0.f, Out.Rotation());
	UMaterialInterface* Mark = On == EDHStruck::Cloth ? nullptr : FDHStock::Material(On == EDHStruck::Steel ? TEXT("MI_DH_MarkSteel") : On == EDHStruck::Wood ? TEXT("MI_DH_MarkWood") : TEXT("MI_DH_MarkStone"));
	UPrimitiveComponent* C = Hit.GetComponent();
	if (!Mark || !C || Gun.Pellets > 1 && FMath::FRand() < 0.5f)
	{
		return;
	}
	TArray<TWeakObjectPtr<UDecalComponent>>& Marks = DHImpactLocal::Marks;
	Marks.RemoveAll([](const TWeakObjectPtr<UDecalComponent>& D) { return !D.IsValid(); });
	while (Marks.Num() >= DHImpactLocal::MostMarks)
	{
		Marks[0]->DestroyComponent();
		Marks.RemoveAt(0);
	}
	const float Wide = (On == EDHStruck::Stone ? 7.f : 4.5f) * FMath::GetMappedRangeValueClamped(FVector2f(8.f, 80.f), FVector2f(0.8f, 1.6f), Gun.Damage);
	FRotator Way = (-N).Rotation();
	Way.Roll = FMath::FRandRange(0.f, 360.f);
	if (UDecalComponent* D = UGameplayStatics::SpawnDecalAttached(Mark, FVector(6.f, Wide, Wide), C, NAME_None, Hit.ImpactPoint, Way, EAttachLocation::KeepWorldPosition, 40.f))
	{
		D->SetFadeScreenSize(0.0015f);
		D->SetFadeOut(36.f, 4.f, false);
		Marks.Add(D);
	}
}

void FDHImpact::LandedOn(const AActor* Who, const FVector& At, FName Bone, const UDHWeaponData& Gun, const FVector& Dir)
{
	const UDHVitalsComponent* V = UDHVitalsComponent::Of(Who);
	const bool bPlate = V && V->Shell == EDHShell::Plate && !Bone.ToString().StartsWith(TEXT("thigh"));
	// a hand's breadth of it: whoever is under fire must stay visible
	UDHWeaponComponent::Blast(Who, At - Dir * 6.f, 220.f, FDHStock::Fx(bPlate ? TEXT("NS_DH_HitPlate") : TEXT("NS_DH_HitBody")), nullptr, bPlate ? Gun.Flash * 0.7f : 0.f, (-Dir).Rotation());
}

void FDHImpact::Move(FName Cue, const AActor* Who, const FVector& At, float Weight)
{
	for (const DHImpactLocal::FTool& C : DHImpactLocal::Cues)
	{
		if (Who && Cue == C.Name)
		{
			FDHSound::Play(Who, C.Sound, At, FMath::Clamp(0.35f + 0.65f * Weight, 0.f, 1.f), 1.f, Cue == TEXT("Wall") || Cue == TEXT("Floor") ? 2800.f : 1500.f);
			if (Cue == TEXT("Wall"))
			{
				DHImpactLocal::Push(Who, (At - Who->GetActorLocation()).GetSafeNormal(), Weight);
			}
			return;
		}
	}
}

// ---------------------------------------------------------------------------------------------- living through it
void UDHSuppression::OnWorldBeginPlay(UWorld& World)
{
	Super::OnWorldBeginPlay(World);
	HudHandle = AHUD::OnHUDPostRender.AddUObject(this, &UDHSuppression::OnHud);
	Dull = NewObject<USubmixEffectSubmixEQPreset>(this);
	if (UDHSoundSubsystem* Ear = World.GetSubsystem<UDHSoundSubsystem>())
	{
		Ear->Lay(Dull);
	}
}

void UDHSuppression::Deinitialize()
{
	AHUD::OnHUDPostRender.Remove(HudHandle);
	for (FAim& A : Aims)
	{
		Quiet(A);
	}
	if (UDHSoundSubsystem* Ear = GetWorld() ? GetWorld()->GetSubsystem<UDHSoundSubsystem>() : nullptr)
	{
		Ear->Lift(Dull);
	}
	Super::Deinitialize();
}

void UDHSuppression::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	SinceGather += DeltaTime;
	if (SinceGather > 0.5f)
	{
		SinceGather = 0.f;
		Gather();
	}
	const double Now = GetWorld()->GetTimeSeconds();
	const APawn* She = DHImpactLocal::She(GetWorld());
	for (TPair<TWeakObjectPtr<const AActor>, FNerve>& P : Nerves)
	{
		const AActor* Who = P.Key.Get();
		if (!Who)
		{
			continue;
		}
		// a moment of quiet first, then it goes; twice as fast behind something
		const UDHCoverComponent* C = Who->FindComponentByClass<UDHCoverComponent>();
		const float Ease = Now - P.Value.Last < 0.35 ? 0.15f : 1.f;
		P.Value.Share = FMath::Max(P.Value.Share - DeltaTime * 0.65f * Ease * (C && C->IsIn() ? 2.f : 1.f), 0.f);
	}
	const FNerve* N = She ? Nerves.Find(She) : nullptr;
	Mine = FMath::FInterpTo(Mine, N ? N->Share : 0.f, DeltaTime, N && N->Share > Mine ? 9.f : 2.5f);
	MineFrom = N ? N->From : MineFrom;
	Highest = FMath::Max(Highest, N ? N->Share : 0.f);
	Ears(DeltaTime);

	for (int32 I = Aims.Num() - 1; I >= 0; --I)
	{
		FAim& A = Aims[I];
		const double Left = A.At - Now;
		// whoever forgets to say that he has stopped is taken off the list by himself
		if (!A.Who.IsValid() || Left < -0.6)
		{
			Quiet(A);
			Aims.RemoveAt(I);
			continue;
		}
		if (Left <= FDHImpact::Hush)
		{
			if (!A.bHushed)
			{
				A.bHushed = true;
				Quiet(A);
			}
		}
		else if (UAudioComponent* Note = A.Note.Get())
		{
			const float K = float(FMath::Clamp(1. - (Left - FDHImpact::Hush) / FMath::Max(A.At - FDHImpact::Hush - A.Began, 0.1), 0., 1.));
			Note->SetVolumeMultiplier(0.25f + 0.65f * K);
			Note->SetPitchMultiplier(0.8f + 0.5f * K * K);
		}
	}
}

void UDHSuppression::Ears(float DeltaTime)
{
	// the treble steps back by at most five decibels: enough to feel it, not enough to miss a step behind her
	if (Dull && FMath::Abs(Mine - Told) > (Mine < 0.01f ? 0.001f : 0.04f))
	{
		Told = Mine < 0.01f ? 0.f : Mine;
		FSubmixEffectSubmixEQSettings S;
		for (const TPair<float, float>& B : {TPair<float, float>(4200.f, -5.f), TPair<float, float>(9500.f, -7.f)})
		{
			FSubmixEffectEQBand& E = S.EQBands.AddDefaulted_GetRef();
			E.Frequency = B.Key;
			E.Bandwidth = 1.6f;
			E.GainDb = B.Value * Told;
			E.bEnabled = Told > 0.f;
		}
		Dull->SetSettings(S);
	}
	if (!Pulse && Mine > 0.12f)
	{
		if (USoundBase* S = FDHSound::Take(TEXT("SW_DH_LoopPulse")))
		{
			Pulse = UGameplayStatics::SpawnSound2D(this, S, 0.001f, 1.f, 0.f, nullptr, false, false);
		}
	}
	if (Pulse)
	{
		Pulse->SetVolumeMultiplier(FMath::Max(0.55f * FMath::SmoothStep(0.12f, 0.9f, Mine), 0.001f));
		Pulse->SetPitchMultiplier(0.94f + 0.14f * Mine);
	}
}

// ---------------------------------------------------------------------------------------------- the picture
void UDHSuppression::OnHud(AHUD* Hud, UCanvas* Canvas)
{
	if (!Hud || !Canvas || Hud->GetWorld() != GetWorld() || !Canvas->Canvas || UGameplayStatics::IsGamePaused(this))
	{
		return;
	}
	if (Mine > 0.05f)
	{
		DrawEdge(Canvas);
	}
	if (Aims.Num())
	{
		DrawGlints(Canvas);
	}
}

void UDHSuppression::DrawEdge(UCanvas* Canvas) const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!PC)
	{
		return;
	}
	const FVector2D Size(Canvas->SizeX, Canvas->SizeY), Mid = Size * 0.5;
	const FVector To = PC->GetControlRotation().UnrotateVector(MineFrom - PC->GetFocalLocation());
	const FVector2D Side = FVector2D(To.Y, -To.X).GetSafeNormal();
	const float K = FMath::SmoothStep(0.05f, 0.95f, Mine);
	// a ring of soft shade outside the picture's middle, a little heavier where the shots come from
	constexpr int32 Steps = 32;
	TArray<FCanvasUVTri> Shade;
	Shade.Reserve(Steps * 2 + 16);
	const auto At = [&](int32 I, float Out)
	{
		const float A = 2.f * PI * I / Steps;
		return Mid + FVector2D(FMath::Cos(A) * Size.X, FMath::Sin(A) * Size.Y) * Out;
	};
	const auto Dark = [&](int32 I)
	{
		const float A = 2.f * PI * I / Steps;
		const float Lean = 0.5f + 0.5f * float(FVector2D(FMath::Cos(A), FMath::Sin(A)) | Side);
		return FLinearColor(0.055f, 0.035f, 0.03f, K * (0.10f + 0.14f * Lean));
	};
	const FLinearColor None(0.055f, 0.035f, 0.03f, 0.f);
	const auto Tri = [&Shade](const FVector2D& A, const FLinearColor& CA, const FVector2D& B, const FLinearColor& CB, const FVector2D& C, const FLinearColor& CC)
	{
		FCanvasUVTri& T = Shade.AddDefaulted_GetRef();
		T.V0_Pos = A; T.V1_Pos = B; T.V2_Pos = C;
		T.V0_Color = CA; T.V1_Color = CB; T.V2_Color = CC;
	};
	for (int32 I = 0; I < Steps; ++I)
	{
		const FVector2D A = At(I, 0.38f), B = At(I + 1, 0.38f), C = At(I + 1, 0.76f), D = At(I, 0.76f);
		Tri(A, None, B, None, C, Dark(I + 1));
		Tri(A, None, C, Dark(I + 1), D, Dark(I));
	}
	// a few flecks of sand driven in from that side, drawn like everything else: flat and with an edge
	const double Time = GetWorld()->GetTimeSeconds();
	for (int32 I = 0; I < 14; ++I)
	{
		FRandomStream Dice(I * 977 + int32(Time * 1.6 + I * 0.37) * 131);
		const float Age = float(FMath::Frac(Time * 1.6 + I * 0.37));
		if (Dice.FRand() > K)
		{
			continue;
		}
		const FVector2D Across(-Side.Y, Side.X);
		const FVector2D P = Mid + FVector2D(Side.X * Size.X, Side.Y * Size.Y) * (0.52f - 0.13f * Age) + FVector2D(Across.X * Size.X, Across.Y * Size.Y) * Dice.FRandRange(-0.45f, 0.45f);
		const float R = float(Size.Y) * Dice.FRandRange(0.0025f, 0.007f) * (1.f - 0.4f * Age);
		const FVector2D Go = -Side * R * 2.2f, Wide = Across * R;
		const FLinearColor Sand(0.62f, 0.44f, 0.24f, 0.55f * K * (1.f - Age));
		Tri(P - Go, Sand, P + Wide, Sand, P + Go, Sand);
		Tri(P - Go, Sand, P + Go, Sand, P - Wide, Sand);
	}
	FCanvasTriangleItem Item(Shade, GWhiteTexture);
	Item.BlendMode = SE_BLEND_Translucent;
	Canvas->DrawItem(Item);
}

void UDHSuppression::DrawGlints(UCanvas* Canvas) const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const double Now = GetWorld()->GetTimeSeconds();
	TArray<FCanvasUVTri> Star;
	for (const FAim& A : Aims)
	{
		const AActor* Who = A.Who.Get();
		if (!Who || !PC || A.At - Now <= FDHImpact::Hush)
		{
			continue;
		}
		const float K = float(FMath::Clamp(1. - (A.At - Now - FDHImpact::Hush) / FMath::Max(A.At - FDHImpact::Hush - A.Began, 0.1), 0., 1.));
		const FVector P = Canvas->Project(DHImpactLocal::HeadOf(Who));
		const float Rim = Canvas->SizeY * 0.045f;
		FVector2D On(P.X, P.Y);
		const bool bSeen = P.Z > 0. && On.X > Rim && On.Y > Rim && On.X < Canvas->SizeX - Rim && On.Y < Canvas->SizeY - Rim;
		if (!bSeen)
		{
			// at the edge of the picture, on the side where he is
			const FVector To = PC->GetControlRotation().UnrotateVector(Who->GetActorLocation() - PC->GetFocalLocation());
			const FVector2D Way = FVector2D(To.Y, -To.X).GetSafeNormal(), Mid(Canvas->SizeX * 0.5, Canvas->SizeY * 0.5);
			const double Long = FMath::Min((Mid.X - Rim) / FMath::Max(FMath::Abs(Way.X), 1e-3), (Mid.Y - Rim) / FMath::Max(FMath::Abs(Way.Y), 1e-3));
			On = Mid + Way * Long;
		}
		// four thin points that grow and turn a little: light on a lens
		const float R = Canvas->SizeY * (0.010f + 0.020f * K) * (bSeen ? 1.f : 1.3f) * (0.92f + 0.08f * FMath::Sin(float(Now) * 40.f)), Turn = 0.35f * K;
		const FLinearColor Lit(1.f, 0.93f, 0.74f, 0.35f + 0.6f * K), Gone(1.f, 0.78f, 0.42f, 0.f);
		const FLinearColor Under(0.07f, 0.05f, 0.05f, 0.5f * K), UnderGone(0.07f, 0.05f, 0.05f, 0.f);
		// a dark one beneath it, or it is lost against sand and sky
		for (int32 I = 0; I < 8; ++I)
		{
			const bool bUnder = I < 4;
			const float W = Turn + I * PI * 0.5f, Wide = bUnder ? 0.30f : 0.15f, Far = bUnder ? 1.12f : 1.f;
			const FVector2D Out(FMath::Cos(W), FMath::Sin(W)), Across(-Out.Y, Out.X);
			FCanvasUVTri& T = Star.AddDefaulted_GetRef();
			T.V0_Pos = On + Out * R * Far * (I & 1 ? 1.f : 1.7f);
			T.V1_Pos = On + Across * R * Wide;
			T.V2_Pos = On - Across * R * Wide;
			T.V0_Color = bUnder ? UnderGone : Gone;
			T.V1_Color = T.V2_Color = bUnder ? Under : Lit;
		}
	}
	if (Star.Num())
	{
		FCanvasTriangleItem Item(Star, GWhiteTexture);
		Item.BlendMode = SE_BLEND_Translucent;
		Canvas->DrawItem(Item);
	}
}

FString UDHSuppression::Report() const
{
	int32 Felt = 0;
	for (const TPair<TWeakObjectPtr<const AActor>, FNerve>& P : Nerves)
	{
		Felt += P.Value.Share > 0.05f ? 1 : 0;
	}
	FString Struck;
	for (const TPair<FName, int32>& B : Blows)
	{
		Struck += FString::Printf(TEXT(" %s %d"), *B.Key.ToString(), B.Value);
	}
	return FString::Printf(TEXT("hers %.2f, highest %.2f, people %d, under fire %d, passed close %d, aiming %d, warnings %d, shortest %.2f s, held at most %.2f s |%s"),
		Mine, Highest, People.Num(), Felt, Passed, Aims.Num(), Warnings, Warnings ? Shortest : 0.f, HeldMost, *Struck);
}
