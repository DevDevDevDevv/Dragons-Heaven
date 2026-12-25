#include "DHPair.h"
#include "DHAvocet.h"
#include "DHCombatComponent.h"
#include "DHFightComponent.h"
#include "DHFighter.h"
#include "DHFighterBrain.h"
#include "DHGunComponent.h"
#include "DHPhysiqueComponent.h"
#include "DHVitalsComponent.h"
#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/IConsoleManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

DEFINE_LOG_CATEGORY_STATIC(LogDHPair, Log, All);

namespace DHPairLocal
{
	/** The most they may be off from where it was drawn, and how fast they come together. */
	constexpr float Apart = 45.f, Askew = 50.f, Pace = 320.f, Slides = 40.f;

	static TMap<FName, TUniquePtr<FDHPairDef>> Defs;
	static bool bRead = false;

	static void Numbers(const TSharedPtr<FJsonObject>& J, const TCHAR* Field, TArray<FVector>& Out)
	{
		const TArray<TSharedPtr<FJsonValue>>* Rows = nullptr;
		if (!J->TryGetArrayField(Field, Rows))
		{
			return;
		}
		for (const TSharedPtr<FJsonValue>& R : *Rows)
		{
			const TArray<TSharedPtr<FJsonValue>>* V = nullptr;
			if (R->TryGetArray(V) && V->Num() >= 2)
			{
				Out.Emplace((*V)[0]->AsNumber(), (*V)[1]->AsNumber(), V->Num() > 2 ? (*V)[2]->AsNumber() : 0.);
			}
		}
	}

	/** Running pairs point at their definition: what is read again is written into the same place. */
	static void Read()
	{
		bRead = true;
		const FString Path = FPaths::ProjectContentDir() / TEXT("DragonsHeaven/Data/pairs.json");
		FString Text;
		TArray<TSharedPtr<FJsonValue>> All;
		if (!FFileHelper::LoadFileToString(Text, *Path) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), All))
		{
			UE_LOG(LogDHPair, Warning, TEXT("%s is missing or is not a JSON list"), *Path);
			return;
		}
		for (const TSharedPtr<FJsonValue>& V : All)
		{
			const TSharedPtr<FJsonObject>* O = nullptr;
			FString Name;
			if (!V->TryGetObject(O) || !(*O)->TryGetStringField(TEXT("Name"), Name))
			{
				continue;
			}
			const TSharedPtr<FJsonObject>& J = *O;
			FDHPairDef D;
			D.Name = FName(*Name);
			double N = 0.;
			D.Length = J->TryGetNumberField(TEXT("Length"), N) ? N : 0.;
			D.Rate = J->TryGetNumberField(TEXT("Rate"), N) && N > 1. ? N : 60.;
			D.Let = J->TryGetNumberField(TEXT("Let"), N) ? N : 0.;
			Numbers(J, TEXT("Track"), D.Track);
			Numbers(J, TEXT("His"), D.His);
			TArray<FVector> Room;
			Numbers(J, TEXT("Room"), Room);
			for (const FVector& R : Room)
			{
				D.Room.Emplace(R.X, R.Y);
			}
			const TArray<TSharedPtr<FJsonValue>>* S = nullptr;
			if (J->TryGetArrayField(TEXT("LetSpeed"), S) && S->Num() >= 3)
			{
				D.LetSpeed = FVector((*S)[0]->AsNumber(), (*S)[1]->AsNumber(), (*S)[2]->AsNumber());
			}
			J->TryGetBoolField(TEXT("Feet"), D.bFeet);
			FString After;
			if (J->TryGetStringField(TEXT("After"), After))
			{
				D.After = FName(*After);
			}
			const TSharedPtr<FJsonObject>* M = nullptr;
			if (J->TryGetObjectField(TEXT("Marks"), M))
			{
				for (const auto& P : (*M)->Values)
				{
					D.Marks.Add(FName(FString(P.Key)), P.Value->AsNumber());
				}
			}
			if (D.Track.IsEmpty() || D.Length <= 0.1f)
			{
				UE_LOG(LogDHPair, Error, TEXT("pairs.json: %s has no Track or no Length"), *Name);
				continue;
			}
			TUniquePtr<FDHPairDef>& Into = Defs.FindOrAdd(D.Name);
			if (Into)
			{
				*Into = MoveTemp(D);
			}
			else
			{
				Into = MakeUnique<FDHPairDef>(MoveTemp(D));
			}
		}
	}

	static FAutoConsoleCommand Reload(TEXT("dh.PairsReload"), TEXT("Reads pairs.json again"), FConsoleCommandDelegate::CreateStatic(&Read));

	template <class T> static T* Part(const TWeakObjectPtr<ACharacter>& Who)
	{
		return Who.IsValid() ? Who->FindComponentByClass<T>() : nullptr;
	}
}

FVector FDHPairDef::At(const TArray<FVector>& Way, float Seconds) const
{
	if (Way.IsEmpty())
	{
		return FVector::ZeroVector;
	}
	const float F = FMath::Clamp(Seconds * Rate, 0.f, static_cast<float>(Way.Num() - 1));
	const int32 I = FMath::FloorToInt(F), J = FMath::Min(I + 1, Way.Num() - 1);
	FVector V = FMath::Lerp(Way[I], Way[J], F - I);
	V.Z = Way[I].Z + FMath::FindDeltaAngleDegrees(Way[I].Z, Way[J].Z) * (F - I);
	return V;
}

void FDHPairTick::ExecuteTick(float DeltaTime, ELevelTick TickType, ENamedThreads::Type, const FGraphEventRef&)
{
	if (Pairs && TickType != LEVELTICK_ViewportsOnly)
	{
		Pairs->Run(DeltaTime);
	}
}

// ---------------------------------------------------------------------------------------------- the world
UDHPairSubsystem* UDHPairSubsystem::Get(const UObject* World)
{
	const UWorld* W = World ? World->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHPairSubsystem>() : nullptr;
}

const FDHPairDef* UDHPairSubsystem::Find(FName Name)
{
	if (!DHPairLocal::bRead)
	{
		DHPairLocal::Read();
	}
	const TUniquePtr<FDHPairDef>* D = DHPairLocal::Defs.Find(Name);
	return D ? D->Get() : nullptr;
}

void UDHPairSubsystem::OnWorldBeginPlay(UWorld& World)
{
	Super::OnWorldBeginPlay(World);
	Find(NAME_None);
	for (const auto& D : DHPairLocal::Defs)
	{
		// at the start, not in the middle of a fight
		for (const TCHAR* Kind : {TEXT("Pair"), TEXT("Paired")})
		{
			const FString Name = FString::Printf(TEXT("A_Avocet_%s_%s"), Kind, *D.Key.ToString());
			const FString Path = TEXT("/Game/DragonsHeaven/Characters/Avocet/Fight/") + Name;
			if (UAnimSequence* A = FPackageName::DoesPackageExist(Path) ? LoadObject<UAnimSequence>(nullptr, *(Path + TEXT(".") + Name)) : nullptr)
			{
				Clips.Add(FName(FString(Kind) + D.Key.ToString()), A);
			}
			else
			{
				UE_LOG(LogDHPair, Warning, TEXT("%s is not there: %s cannot be done"), *Path, *D.Key.ToString());
			}
		}
	}
	Tick.Pairs = this;
	Tick.TickGroup = TG_PrePhysics;
	Tick.bCanEverTick = true;
	Tick.bStartWithTickEnabled = false;
	Tick.RegisterTickFunction(World.PersistentLevel);
	Tick.SetTickFunctionEnable(false);
}

void UDHPairSubsystem::Deinitialize()
{
	Pairs.Empty();
	if (Tick.IsTickFunctionRegistered())
	{
		Tick.UnRegisterTickFunction();
	}
	Tick.Pairs = nullptr;
	Super::Deinitialize();
}

UAnimSequence* UDHPairSubsystem::Clip(const TCHAR* Kind, FName Name) const
{
	const TObjectPtr<UAnimSequence>* C = Clips.Find(FName(FString(Kind) + Name.ToString()));
	return C ? C->Get() : nullptr;
}

int32 UDHPairSubsystem::Of(const ACharacter* Who) const
{
	return !Who ? INDEX_NONE : Pairs.IndexOfByPredicate([Who](const TUniquePtr<FPair>& P) { return !P->bOver && (P->One[0].Who == Who || (!P->bLoose && P->One[1].Who == Who)); });
}

ACharacter* UDHPairSubsystem::Other(const ACharacter* Either) const
{
	const int32 I = Of(Either);
	return I == INDEX_NONE ? nullptr : Pairs[I]->One[Pairs[I]->One[0].Who == Either ? 1 : 0].Who.Get();
}

float UDHPairSubsystem::Clock(const ACharacter* Either) const
{
	const int32 I = Of(Either);
	return I == INDEX_NONE ? 0.f : Pairs[I]->Time - Pairs[I]->Into;
}

const UAnimSequence* UDHPairSubsystem::Pose(const ACharacter* Who, float& Time, float& Weight) const
{
	// the newest first: a pair that is over may still be fading when he is taken hold of again
	for (int32 i = Pairs.Num() - 1; i >= 0; --i)
	{
		const FPair& P = *Pairs[i];
		for (const FOne& O : P.One)
		{
			if (O.Who == Who && O.Weight > 0.f)
			{
				Time = FMath::Clamp(P.Time - P.Into, 0.f, O.Clip ? O.Clip->GetPlayLength() : 0.f);
				Weight = O.Weight;
				return O.Clip;
			}
		}
	}
	return nullptr;
}

// ---------------------------------------------------------------------------------------------- whether it can be done
/** How the frame lies: he faces so that whoever does it stands where it was drawn, and stays where he is but for a third of what is missing. */
static bool DHFrameOf(const ACharacter& Lead, const ACharacter& Follow, const FDHPairDef& D, FVector& At, float& Yaw, float& Missing, float& Turned)
{
	const FVector To = Lead.GetActorLocation() - Follow.GetActorLocation(), First = D.Track[0];
	if (To.Size2D() < 5.)
	{
		return false;
	}
	Yaw = FRotator::NormalizeAxis(To.Rotation().Yaw - FVector(First.X, First.Y, 0.).Rotation().Yaw);
	const FVector Drawn = FRotator(0, Yaw, 0).RotateVector(FVector(First.X, First.Y, 0.));
	const FVector Off = FVector(To.X, To.Y, 0.) - Drawn;
	Missing = Off.Size2D();
	Turned = FMath::Abs(FMath::FindDeltaAngleDegrees(Follow.GetActorRotation().Yaw, Yaw));
	At = Follow.GetActorLocation() - FVector(0, 0, Follow.GetCapsuleComponent()->GetScaledCapsuleHalfHeight()) + Off / 3.;
	return true;
}

bool UDHPairSubsystem::Fits(const ACharacter* Lead, const ACharacter* Follow, FName Name, const FDHPairWish& Wish, FString* Why) const
{
	using namespace DHPairLocal;
	const auto No = [&](const TCHAR* What) { if (Why) { *Why = What; } return false; };
	const FDHPairDef* D = Find(Name);
	if (!D || !Clip(TEXT("Pair"), Name) || !Clip(TEXT("Paired"), Name))
	{
		return No(TEXT("no such pair, or its clips are missing"));
	}
	if (!Lead || !Follow || Lead == Follow)
	{
		return No(TEXT("nobody there"));
	}
	for (const ACharacter* C : {Lead, Follow})
	{
		const UDHCombatComponent* F = C->FindComponentByClass<UDHCombatComponent>();
		const UDHVitalsComponent* V = C->FindComponentByClass<UDHVitalsComponent>();
		const UDHPhysiqueComponent* B = C->FindComponentByClass<UDHPhysiqueComponent>();
		if (!F || !V || !V->IsAlive() || F->IsPaired() || IsIn(C) || F->GetState() == EDHCombatState::Down || F->GetState() == EDHCombatState::Dead || (B && B->IsDown()))
		{
			return No(C == Lead ? TEXT("whoever does it is not free") : TEXT("he is down, dead or held already"));
		}
		if (!C->GetCharacterMovement()->IsMovingOnGround() || C->IsHidden())
		{
			return No(TEXT("one of them is not on the ground"));
		}
	}
	const USkeletalMeshComponent* Mine = Lead->GetMesh();
	const USkeletalMeshComponent* His = Follow->GetMesh();
	if (FMath::Abs(Mine->GetComponentScale().Z / FMath::Max(His->GetComponentScale().Z, 0.01) - 1.) > 0.12)
	{
		return No(TEXT("they are not of a size"));
	}
	const auto Feet = [](const ACharacter* C) { return C->GetActorLocation().Z - C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight(); };
	if (FMath::Abs(Feet(Lead) - Feet(Follow)) > 22.)
	{
		return No(TEXT("one stands higher than the other"));
	}
	FVector At;
	float Yaw, Missing, Turned;
	if (!DHFrameOf(*Lead, *Follow, *D, At, Yaw, Missing, Turned) || Missing > Apart || Turned > Askew)
	{
		return No(Missing > Apart ? TEXT("too near or too far") : TEXT("he faces another way"));
	}
	const float Faces = Yaw + D->Track[0].Z;
	if (FMath::Abs(FMath::FindDeltaAngleDegrees(Lead->GetActorRotation().Yaw, Faces)) > Askew)
	{
		return No(TEXT("whoever does it faces another way"));
	}

	// free all the way at the height of the knees and of the hips, and ground to stand or to lie on
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHPair), false, Lead);
	Q.AddIgnoredActor(Follow);
	FCollisionObjectQueryParams Solid(ECC_WorldStatic);
	Solid.AddObjectTypesToQuery(ECC_WorldDynamic);
	Solid.AddObjectTypesToQuery(ECC_Vehicle);
	const FVector Middle = At + Wish.Slide.GetClampedToMaxSize2D(Slides) * FVector(1, 1, 0);
	const auto Spot = [&](double X, double Y, float Turn, double High) { return Middle + FRotator(0, Yaw + Turn, 0).RotateVector(FVector(X, Y, 0)) + FVector(0, 0, High); };
	const auto Free = [&](const FVector2D& To, float Turn)
	{
		FHitResult H;
		for (const double High : {46., 90.})
		{
			if (GetWorld()->SweepSingleByObjectType(H, Spot(0, 0, Turn, High), Spot(To.X, To.Y, Turn, High), FQuat::Identity, Solid, FCollisionShape::MakeSphere(20.f), Q))
			{
				return false;
			}
		}
		return GetWorld()->LineTraceSingleByObjectType(H, Spot(To.X, To.Y, Turn, 45.), Spot(To.X, To.Y, Turn, -30.), Solid, Q);
	};
	const auto TurnAt = [&](float T) { return Wish.Turn == 0.f ? 0.f : Wish.Turn * FMath::SmoothStep(Wish.TurnFrom, FMath::Max(Wish.TurnTo, Wish.TurnFrom + 0.05f), T); };
	const int32 Every = FMath::Max(FMath::RoundToInt(D->Rate * 0.15f), 1);
	for (int32 i = 0; i < D->Track.Num() + Every - 1; i += Every)
	{
		const int32 k = FMath::Min(i, D->Track.Num() - 1);
		if (!Free(FVector2D(D->Track[k]), TurnAt(k / D->Rate)))
		{
			return No(TEXT("no room on the way"));
		}
	}
	for (const FVector2D& R : D->Room)
	{
		if (!Free(R, Wish.Turn))
		{
			return No(TEXT("no room where he goes down"));
		}
	}
	return true;
}

// ---------------------------------------------------------------------------------------------- beginning and ending
void UDHPairSubsystem::Order(FPair& P, bool bOn)
{
	const auto Set = [bOn](FTickFunction& After, UObject* Of, FTickFunction& First)
	{
		bOn ? After.AddPrerequisite(Of, First) : After.RemovePrerequisite(Of, First);
	};
	if (UPrimitiveComponent* On = P.On.Get())
	{
		Set(Tick, On, On->PrimaryComponentTick);
		if (AActor* O = On->GetOwner())
		{
			Set(Tick, O, O->PrimaryActorTick);
		}
	}
	for (FOne& O : P.One)
	{
		if (ACharacter* C = O.Who.Get())
		{
			// their feet first, then this, then the pose
			Set(Tick, C->GetCharacterMovement(), C->GetCharacterMovement()->PrimaryComponentTick);
			Set(C->GetMesh()->PrimaryComponentTick, this, Tick);
		}
	}
}

bool UDHPairSubsystem::Begin(ACharacter* Lead, ACharacter* Follow, FName Name, const FDHPairWish& Wish)
{
	using namespace DHPairLocal;
	FString Why;
	if (!Fits(Lead, Follow, Name, Wish, &Why))
	{
		UE_LOG(LogDHPair, Verbose, TEXT("%s: %s"), *Name.ToString(), *Why);
		return false;
	}
	TUniquePtr<FPair> New = MakeUnique<FPair>();
	FPair& P = *New;
	P.Def = Find(Name);
	P.Wish = Wish;
	P.Wish.Slide = Wish.Slide.GetClampedToMaxSize2D(Slides) * FVector(1, 1, 0);
	P.One[0].Who = Lead;
	P.One[1].Who = Follow;
	P.One[0].Clip = Clip(TEXT("Pair"), Name);
	P.One[1].Clip = Clip(TEXT("Paired"), Name);
	FVector At;
	float Yaw, Missing, Turned;
	DHFrameOf(*Lead, *Follow, *P.Def, At, Yaw, Missing, Turned);
	At += P.Wish.Slide;
	UPrimitiveComponent* On = Cast<UPrimitiveComponent>(Follow->GetMovementBaseObject());
	P.On = On && On->Mobility == EComponentMobility::Movable ? On : nullptr;
	const FTransform Base = P.On.IsValid() ? FTransform(FRotator(0, On->GetComponentRotation().Yaw, 0), On->GetComponentLocation()) : FTransform::Identity;
	P.At = Base.InverseTransformPosition(At);
	P.Yaw = Yaw - Base.Rotator().Yaw;
	const FTransform F = Frame(P);
	float Far = 0.f;
	for (int32 i = 0; i < 2; ++i)
	{
		ACharacter* C = P.One[i].Who.Get();
		const FVector Here = F.InverseTransformPosition(C->GetActorLocation());
		P.One[i].From = FVector(Here.X, Here.Y, FMath::FindDeltaAngleDegrees(F.Rotator().Yaw, C->GetActorRotation().Yaw));
		const FVector Goal = P.Def->At(i ? P.Def->His : P.Def->Track, 0.f);
		Far = FMath::Max3(Far, static_cast<float>(FVector::Dist2D(P.One[i].From, Goal)), static_cast<float>(FMath::Abs(FMath::FindDeltaAngleDegrees(P.One[i].From.Z, Goal.Z))));
		if (UDHFightComponent* Fight = C->FindComponentByClass<UDHFightComponent>())
		{
			Fight->SetBlock(false);
			Fight->SetIntent(FVector::ZeroVector, false);
		}
		C->StopJumping();
		C->FindComponentByClass<UDHCombatComponent>()->SetPaired(true);
		// neither attacks nor guards nor walks, and it lasts for as long as this does
		C->FindComponentByClass<UDHCombatComponent>()->Enter(EDHCombatState::Dodge);
		if (UDHGunComponent* Gun = C->FindComponentByClass<UDHGunComponent>())
		{
			Gun->SetAim(false);
			if (!C->IsPlayerControlled())
			{
				P.One[i].bGun = Gun->IsComponentTickEnabled();
				Gun->SetComponentTickEnabled(false);
			}
		}
		if (UDHFighterBrain* Brain = C->FindComponentByClass<UDHFighterBrain>())
		{
			P.One[i].bBrain = Brain->IsComponentTickEnabled();
			Brain->SetComponentTickEnabled(false);
		}
	}
	P.Into = FMath::Clamp(Far / Pace, 0.08f, 0.2f);
	Lead->MoveIgnoreActorAdd(Follow);
	Follow->MoveIgnoreActorAdd(Lead);
	Order(P, true);
	Pairs.Add(MoveTemp(New));
	Tick.SetTickFunctionEnable(true);
	OnMark.Broadcast(Lead, Follow, Name, TEXT("Begin"));
	return true;
}

void UDHPairSubsystem::Break(const ACharacter* Either, FName Why)
{
	const int32 I = Of(Either);
	if (I != INDEX_NONE)
	{
		const ACharacter* His = Pairs[I]->One[1].Who.Get();
		End(I, Why, His && OffFeet(*His));
	}
}

void UDHPairSubsystem::Hold(const ACharacter* Either, float Seconds)
{
	const int32 I = Of(Either);
	if (I != INDEX_NONE)
	{
		Pairs[I]->Still = FMath::Max(Pairs[I]->Still, Seconds);
	}
}

FName UDHPairSubsystem::Which(const ACharacter* Either) const
{
	const int32 I = Of(Either);
	return I != INDEX_NONE ? Pairs[I]->Def->Name : NAME_None;
}

bool UDHPairSubsystem::Switch(const ACharacter* Either, FName Name)
{
	const int32 I = Of(Either);
	const FDHPairDef* New = Find(Name);
	const UAnimSequence* Hers = Clip(TEXT("Pair"), Name);
	const UAnimSequence* His = Clip(TEXT("Paired"), Name);
	if (I == INDEX_NONE || !New || !Hers || !His || Pairs[I]->bLoose || Pairs[I]->bOver)
	{
		return false;
	}
	FPair& P = *Pairs[I];
	// only where nobody can see it: both must stand where they would have stood in the other one
	const float T = FMath::Max(P.Time - P.Into, 0.f);
	const auto Same = [T](const TArray<FVector>& A, const TArray<FVector>& B, const FDHPairDef& DA, const FDHPairDef& DB)
	{
		return DA.At(A, T).Equals(DB.At(B, T), 1.5);
	};
	if (!Same(P.Def->Track, New->Track, *P.Def, *New) || !Same(P.Def->His, New->His, *P.Def, *New))
	{
		return false;
	}
	P.Def = New;
	P.One[0].Clip = Hers;
	P.One[1].Clip = His;
	return true;
}

/** Whether the clip has him where he cannot simply go on standing. */
bool UDHPairSubsystem::OffFeet(const ACharacter& Who)
{
	const FVector Hips = Who.GetMesh()->GetBoneLocation(TEXT("pelvis")), At = Who.GetActorLocation();
	const double High = Hips.Z - (At.Z - Who.GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	const FVector Up = Who.GetMesh()->GetBoneLocation(TEXT("neck_01")) - Hips;
	return High < 62. || High > 125. || FVector::Dist2D(Hips, At) > 45. || Up.GetSafeNormal().Z < 0.45;
}

void UDHPairSubsystem::Wake(FOne& One, float Fade) const
{
	// what the clip had of the body goes over into whatever comes now
	One.Fade = Fade;
	ACharacter* C = One.Who.Get();
	if (!C)
	{
		return;
	}
	if (UDHGunComponent* Gun = C->FindComponentByClass<UDHGunComponent>(); Gun && One.bGun)
	{
		Gun->SetComponentTickEnabled(true);
	}
	if (UDHFighterBrain* Brain = C->FindComponentByClass<UDHFighterBrain>(); Brain && One.bBrain)
	{
		Brain->SetComponentTickEnabled(true);
	}
	UDHCombatComponent* State = C->FindComponentByClass<UDHCombatComponent>();
	State->SetPaired(false);
	if (State->GetState() == EDHCombatState::Dodge)
	{
		State->Enter(EDHCombatState::Free);
	}
}

void UDHPairSubsystem::Release(FPair& P, FName Why, bool bDrop, FName After)
{
	if (P.bLoose)
	{
		return;
	}
	P.bLoose = true;
	Wake(P.One[1], bDrop ? 0.3f : 0.18f);
	ACharacter* Lead = P.One[0].Who.Get();
	ACharacter* Follow = P.One[1].Who.Get();
	UDHVitalsComponent* His = DHPairLocal::Part<UDHVitalsComponent>(P.One[1].Who);
	const UDHCombatComponent* State = DHPairLocal::Part<UDHCombatComponent>(P.One[1].Who);
	if (!His || !State || !His->IsAlive() || State->GetState() == EDHCombatState::Down || (!bDrop && After.IsNone()))
	{
		return;
	}
	// neither rank nor balance is asked: he is in the air already, or has no hold any more. It takes nothing of his health, whoever listens to
	// the marks does that
	FDHHit H;
	H.Causer = Lead;
	H.By = Lead ? Lead->GetController() : nullptr;
	H.bBlockable = false;
	H.Point = Follow->GetMesh()->GetBoneLocation(TEXT("spine_02"));
	H.Kind = EDHHitKind::Heavy;
	if (bDrop)
	{
		const FVector Speed = Frame(P).TransformVectorNoScale(Why == TEXT("Let") ? P.Def->LetSpeed : FVector::ZeroVector);
		H.Direction = Speed.IsNearlyZero() ? -Follow->GetActorForwardVector() : Speed.GetSafeNormal();
		H.Push = Speed.Size();
		H.Stagger = 3.f;
		H.Reel = EDHReel::Down;
		His->OnHit.Broadcast(H, EDHReaction::Knockdown);
	}
	else
	{
		FString Kind = After.ToString();
		Kind.RemoveFromStart(TEXT("Stagger_"));
		H.Direction = -Follow->GetActorForwardVector();
		H.React = FName(*Kind);
		H.Stagger = 1.f;
		H.Reel = EDHReel::Countered;
		His->OnHit.Broadcast(H, EDHReaction::Stagger);
	}
}

void UDHPairSubsystem::End(int32 Which, FName Why, bool bDrop)
{
	FPair& P = *Pairs[Which];
	if (P.bOver)
	{
		return;
	}
	P.bOver = true;
	P.Since = 0.f;
	Order(P, false);
	Release(P, Why, bDrop, NAME_None);
	Wake(P.One[0], 0.2f);
	const TFunction<void(FName)> Over = P.Wish.OnOver;
	OnMark.Broadcast(P.One[0].Who.Get(), P.One[1].Who.Get(), P.Def->Name, TEXT("End"));
	if (Over)
	{
		Over(Why);
	}
}

void UDHPairSubsystem::Tell(FPair& P, FName Mark)
{
	OnMark.Broadcast(P.One[0].Who.Get(), P.One[1].Who.Get(), P.Def->Name, Mark);
	if (const TFunction<void(FName)> Do = P.Wish.OnMark)
	{
		Do(Mark);
	}
}

FString UDHPairSubsystem::Play(ACharacter* Lead, ACharacter* Follow, FName Name, float Turn, bool bPut)
{
	const FDHPairDef* D = Find(Name);
	if (!D || !Lead || !Follow)
	{
		return TEXT("no such pair, or nobody there");
	}
	if (bPut)
	{
		// she stays, he comes to where he has to stand
		const FVector First = D->Track[0];
		const float Yaw = Lead->GetActorRotation().Yaw - First.Z;
		const FVector At = Lead->GetActorLocation() - FRotator(0, Yaw, 0).RotateVector(FVector(First.X, First.Y, 0));
		Follow->SetActorLocationAndRotation(At, FRotator(0, Yaw, 0), false, nullptr, ETeleportType::TeleportPhysics);
	}
	FDHPairWish W;
	W.Turn = Turn;
	W.TurnTo = FMath::Max(D->Let, 0.1f);
	FString Why;
	if (!Fits(Lead, Follow, Name, W, &Why))
	{
		return Why;
	}
	Said.Reset();
	const TWeakObjectPtr<UDHPairSubsystem> Me(this);
	const TWeakObjectPtr<ACharacter> Her(Lead);
	W.OnMark = [Me, Her](FName Mark) { if (Me.IsValid()) { Me->Said += FString::Printf(TEXT("%s %.2f, "), *Mark.ToString(), Me->Clock(Her.Get())); } };
	W.OnOver = [Me](FName Over) { if (Me.IsValid()) { Me->Said += TEXT("over: ") + Over.ToString(); } };
	return Begin(Lead, Follow, Name, W) ? FString() : FString(TEXT("it did not begin"));
}

// ---------------------------------------------------------------------------------------------- once a frame
FTransform UDHPairSubsystem::Frame(const FPair& P) const
{
	const UPrimitiveComponent* On = P.On.Get();
	const FTransform Base = On ? FTransform(FRotator(0, On->GetComponentRotation().Yaw, 0), On->GetComponentLocation()) : FTransform::Identity;
	const float T = P.Time - P.Into;
	const float Turn = P.Wish.Turn == 0.f ? 0.f : P.Wish.Turn * FMath::SmoothStep(P.Wish.TurnFrom, FMath::Max(P.Wish.TurnTo, P.Wish.TurnFrom + 0.05f), T);
	return FTransform(FRotator(0, P.Yaw + Turn, 0), P.At) * Base;
}

void UDHPairSubsystem::Place(FPair& P, int32 Which) const
{
	ACharacter* C = P.One[Which].Who.Get();
	const FTransform F = Frame(P);
	const float T = P.Time - P.Into;
	FVector Spot = P.Def->At(Which ? P.Def->His : P.Def->Track, FMath::Max(T, 0.f));
	if (T < 0.f)
	{
		const float K = FMath::SmoothStep(0.f, 1.f, P.Time / P.Into);
		const FVector From = P.One[Which].From;
		Spot = FVector(FMath::Lerp(From.X, Spot.X, K), FMath::Lerp(From.Y, Spot.Y, K), From.Z + FMath::FindDeltaAngleDegrees(From.Z, Spot.Z) * K);
	}
	const float Half = C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	FVector At = F.TransformPosition(FVector(Spot.X, Spot.Y, 0.));
	FCollisionQueryParams Q(SCENE_QUERY_STAT(DHPair), false, P.One[0].Who.Get());
	Q.AddIgnoredActor(P.One[1].Who.Get());
	FCollisionObjectQueryParams Solid(ECC_WorldStatic);
	Solid.AddObjectTypesToQuery(ECC_WorldDynamic);
	FHitResult H;
	if (GetWorld()->LineTraceSingleByObjectType(H, At + FVector(0, 0, 45), At - FVector(0, 0, 45), Solid, Q))
	{
		At.Z = H.ImpactPoint.Z;
	}
	At.Z += Half + 2.;
	// whoever does it is stopped by a wall that was not there before; he goes with her hands
	C->SetActorLocation(At, Which == 0);
	C->SetActorRotation(FRotator(0, F.Rotator().Yaw + Spot.Z, 0));
	C->GetCharacterMovement()->Velocity = FVector::ZeroVector;
	C->ConsumeMovementInputVector();
}

void UDHPairSubsystem::Run(float Dt)
{
	for (int32 i = Pairs.Num() - 1; i >= 0; --i)
	{
		FPair& P = *Pairs[i];
		ACharacter* Lead = P.One[0].Who.Get();
		ACharacter* Follow = P.One[1].Who.Get();
		if (P.bOver)
		{
			P.Since += Dt;
			bool bShows = false;
			for (FOne& O : P.One)
			{
				O.Weight = FMath::Max(O.Weight - Dt / FMath::Max(O.Fade, 0.01f), 0.f);
				bShows |= O.Weight > 0.f && O.Who.IsValid();
			}
			const bool bApart = !Lead || !Follow || P.Since > 2.5f || FVector::Dist2D(Lead->GetActorLocation(), Follow->GetActorLocation()) > 75.;
			if (!bShows && bApart)
			{
				if (Lead && Follow && !IsIn(Lead) && !IsIn(Follow))
				{
					Lead->MoveIgnoreActorRemove(Follow);
					Follow->MoveIgnoreActorRemove(Lead);
				}
				Pairs.RemoveAt(i);
			}
			continue;
		}
		if (!Lead || !Follow)
		{
			End(i, TEXT("Gone"), Follow && OffFeet(*Follow));
			continue;
		}
		UDHCombatComponent* Mine = Lead->FindComponentByClass<UDHCombatComponent>();
		UDHCombatComponent* His = Follow->FindComponentByClass<UDHCombatComponent>();
		// ---- what was done to them since the last frame. A blow to him that only staggers is part of it; one that fells either is the end of it
		if (Mine->GetState() != EDHCombatState::Dodge)
		{
			End(i, TEXT("Struck"), OffFeet(*Follow));
			continue;
		}
		if (!P.bLoose && (His->GetState() == EDHCombatState::Down || His->GetState() == EDHCombatState::Dead))
		{
			// his own weight has him now; she goes on with what she was doing
			Release(P, TEXT("Fell"), false, NAME_None);
		}
		if (!P.bLoose && His->GetState() != EDHCombatState::Dodge)
		{
			His->Enter(EDHCombatState::Dodge);
		}

		// ---- one clock, and a hit stop holds it for both
		float Step = Dt * FMath::Min(Lead->CustomTimeDilation, P.bLoose ? 1.f : Follow->CustomTimeDilation);
		if (P.Still > 0.f)
		{
			P.Still -= Dt;
			Step *= 0.04f;
		}
		const float Was = P.Time - P.Into;
		P.Time += Step;
		const float T = P.Time - P.Into;
		for (FOne& O : P.One)
		{
			O.Weight = P.bLoose && &O == &P.One[1] ? FMath::Max(O.Weight - Dt / O.Fade, 0.f) : FMath::SmoothStep(0.f, P.Into + 0.05f, P.Time);
		}
		Place(P, 0);
		if (!P.bLoose)
		{
			Place(P, 1);
		}

		// ---- what happens when. Whoever listens may kill him, or end it all
		const FDHPairDef& D = *P.Def;
		for (const TPair<FName, float>& M : D.Marks)
		{
			if (M.Value > Was && M.Value <= T && !P.bOver)
			{
				Tell(P, M.Key);
			}
		}
		if (P.bOver)
		{
			continue;
		}
		const float Let = D.Let > 0.f ? FMath::Min(D.Let, D.Length) : D.Length;
		if (T >= Let && Was < Let)
		{
			Tell(P, TEXT("Let"));
			if (P.bOver)
			{
				continue;
			}
			Release(P, TEXT("Let"), !D.bFeet, D.bFeet ? D.After : NAME_None);
		}
		if (T >= FMath::Max(Let, D.Length - 0.12f))
		{
			End(i, TEXT("Done"), false);
		}
	}
	if (Pairs.IsEmpty())
	{
		Tick.SetTickFunctionEnable(false);
	}
}
