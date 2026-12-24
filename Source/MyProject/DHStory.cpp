#include "DHStory.h"

#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "DHAvocet.h"
#include "DHCatalogue.h"
#include "DHCombatDraw.h"
#include "DHDeliverySubsystem.h"
#include "DHMechSubsystem.h"
#include "DHProgress.h"
#include "DHRestComponent.h"
#include "DHSneakComponent.h"
#include "DHState.h"
#include "DHStealth.h"
#include "DHTitleSubsystem.h"
#include "DHVents.h"
#include "DHVitalsComponent.h"
#include "Engine/Canvas.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"

DEFINE_LOG_CATEGORY_STATIC(LogDHStory, Log, All);

namespace DHStoryLocal
{
	/** Seconds between two notes of one and the same state, and the longest a scene may keep them back or the ground may keep her waiting. */
	constexpr float NoteEvery = 12.f, LongScene = 180.f, LongWait = 15.f, LookDeep = 2.5f, Deep = 1200.f;
	/** A checkpoint in sight of a guard gives way to the one before within so many cm. */
	constexpr float Near = 4000.f;
	/** On a long way a new one is made when she is so many cm further, or a deck higher or lower. */
	constexpr float Further = 2500.f, Deck = 400.f;
	static const FName TimeUp(TEXT("TimeUp"));
	static const FLinearColor Black(0.012f, 0.008f, 0.012f);
}

// ---------------------------------------------------------------------------------------------- the book
const FDHStoryBook& FDHStoryBook::Get()
{
	static FDHStoryBook B;
	static bool bRead = false;
	if (!bRead)
	{
		bRead = true;
		FDHCatalogue::Read(TEXT("stories.json"), StaticStruct(), &B);
		// a story that cannot be finished has to be found here, not by the player
		for (FDHStoryDef& D : B.Stories)
		{
			for (int32 I = 0; I < D.States.Num(); ++I)
			{
				FDHStoryState& S = D.States[I];
				if (S.Needs.IsEmpty())
				{
					UE_LOG(LogDHStory, Error, TEXT("%s: the state %s needs nothing, so it is over as soon as it begins"), *D.Id.ToString(), *S.Id.ToString());
				}
				if (!S.Next.IsNone() && D.Find(S.Next) == INDEX_NONE)
				{
					UE_LOG(LogDHStory, Error, TEXT("%s: the state %s goes on to %s, which is not there"), *D.Id.ToString(), *S.Id.ToString(), *S.Next.ToString());
					S.Next = NAME_None;
				}
				if (D.Find(S.Id) != I)
				{
					UE_LOG(LogDHStory, Error, TEXT("%s: there are two states %s"), *D.Id.ToString(), *S.Id.ToString());
				}
			}
			if (D.States.Num() > 0)
			{
				D.States[0].Keep = true;		// there is always somewhere to go back to
			}
		}
	}
	return B;
}

// ---------------------------------------------------------------------------------------------- beginning and end of the world
UDHStorySubsystem* UDHStorySubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHStorySubsystem>() : nullptr;
}

void UDHStorySubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	HudHandle = AHUD::OnHUDPostRender.AddUObject(this, &UDHStorySubsystem::OnHud);
	// the last chance to write anything down: everybody is still there
	EndHandle = FWorldDelegates::OnWorldBeginTearDown.AddWeakLambda(this, [this](UWorld* W)
	{
		if (W == GetWorld())
		{
			Note();
			bLive = false;
		}
	});
	if (UDHSaveSubsystem* S = UDHSaveSubsystem::Of<UDHSaveSubsystem>(this))
	{
		NewHandle = S->OnNewGame.AddWeakLambda(this, [this]
		{
			const bool bWas = bLive;
			bLive = bRestoring = bScene = bFell = false;
			Dark = EDark::None;
			Owed.Reset();
			if (bWas)
			{
				OnEnd.Broadcast(false);
			}
		});
	}
}

void UDHStorySubsystem::Deinitialize()
{
	AHUD::OnHUDPostRender.Remove(HudHandle);
	FWorldDelegates::OnWorldBeginTearDown.Remove(EndHandle);
	if (UDHSaveSubsystem* S = UDHSaveSubsystem::Of<UDHSaveSubsystem>(this))
	{
		S->OnNewGame.Remove(NewHandle);
	}
	Super::Deinitialize();
}

FDHStoryRecord* UDHStorySubsystem::Record() const
{
	UDHSaveSubsystem* S = UDHSaveSubsystem::Of<UDHSaveSubsystem>(this);
	return S ? &S->Data().Story : nullptr;
}

const FDHStoryDef* UDHStorySubsystem::Def() const
{
	const FDHStoryRecord* R = Record();
	return R && !R->Story.IsNone() ? FDHStoryBook::Get().Story(R->Story) : nullptr;
}

const FDHStoryState* UDHStorySubsystem::Row() const
{
	const FDHStoryDef* D = Def();
	const int32 I = D ? D->Find(Record()->Now.State) : INDEX_NONE;
	return I == INDEX_NONE ? nullptr : &D->States[I];
}

APlayerController* UDHStorySubsystem::Player() const
{
	return GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
}

ADHAvocet* UDHStorySubsystem::Her() const
{
	return FDHState::OnFoot(this);
}

FName UDHStorySubsystem::Story() const
{
	const FDHStoryRecord* R = Record();
	return R ? R->Story : NAME_None;
}

FName UDHStorySubsystem::State() const
{
	const FDHStoryState* S = Row();
	return S ? S->Id : NAME_None;
}

FName UDHStorySubsystem::Phase() const
{
	const FDHStoryState* S = Row();
	return S ? S->Phase : NAME_None;
}

// ---------------------------------------------------------------------------------------------- what happens
bool UDHStorySubsystem::Begin(FName Story)
{
	const FDHStoryDef* D = FDHStoryBook::Get().Story(Story);
	FDHStoryRecord* R = Record();
	if (!R || !D || D->States.IsEmpty() || !R->Story.IsNone())
	{
		UE_LOG(LogDHStory, Warning, TEXT("The story %s cannot begin: %s"), *Story.ToString(), !D ? TEXT("there is none of that name") : TEXT("another one is being played"));
		return false;
	}
	*R = FDHStoryRecord();
	R->Story = Story;
	R->Now.State = D->States[0].Id;
	bLive = true;
	bRestoring = bScene = bFell = false;
	Dark = EDark::None;
	Owed.Reset();
	Enter(NAME_None);
	Advance();
	return true;
}

void UDHStorySubsystem::Abandon()
{
	if (!Story().IsNone())
	{
		Close(false);
	}
}

void UDHStorySubsystem::Close(bool bWon)
{
	*Record() = FDHStoryRecord();
	if (Dark != EDark::None)
	{
		Fade(1.f, 0.f, 0.6f);
	}
	bLive = bRestoring = bScene = bFell = false;
	Dark = EDark::None;
	Owed.Reset();
	Lent = nullptr;
	UDHSaveSubsystem::Of<UDHSaveSubsystem>(this)->Touch();
	OnEnd.Broadcast(bWon);
}

bool UDHStorySubsystem::Has(FName Fact) const
{
	const FDHStoryRecord* R = Record();
	return R && R->Now.Facts.Contains(Fact);
}

void UDHStorySubsystem::Say(FName Fact)
{
	FDHStoryRecord* R = Record();
	if (!R || R->Story.IsNone() || !bLive || Fact.IsNone() || R->Now.Facts.Contains(Fact))
	{
		return;
	}
	R->Now.Facts.Add(Fact);
	UE_LOG(LogDHStory, Log, TEXT("%s, %s: %s"), *R->Story.ToString(), *R->Now.State.ToString(), *Fact.ToString());
	OnFact.Broadcast(Fact);
	Advance();
}

void UDHStorySubsystem::Unsay(FName Fact)
{
	if (FDHStoryRecord* R = Record())
	{
		R->Now.Facts.Remove(Fact);
	}
}

void UDHStorySubsystem::Advance()
{
	// somebody who hears of a new state may say the next thing at once; the outermost call then goes on
	if (bAdvancing || !IsLive() || Dark != EDark::None)
	{
		return;
	}
	TGuardValue<bool> Guard(bAdvancing, true);
	const FDHStoryDef* D = Def();
	for (int32 Steps = 0; bLive && D && Steps <= D->States.Num(); ++Steps)
	{
		FDHStoryNotes& N = Record()->Now;
		const int32 I = D->Find(N.State);
		if (I == INDEX_NONE || D->States[I].Needs.ContainsByPredicate([&N](FName F) { return !N.Facts.Contains(F); }))
		{
			return;
		}
		const int32 To = D->States[I].Next.IsNone() ? I + 1 : D->Find(D->States[I].Next);
		if (!D->States.IsValidIndex(To))
		{
			Close(true);
			return;
		}
		const FName Old = N.State;
		N.State = D->States[To].Id;
		Enter(Old);
	}
}

/** In front of somebody's eyes is no place to begin again: rather the one before, when it is only a few steps away. */
bool UDHStorySubsystem::BetterBefore(const FDHStoryNotes& Before, const FDHStoryNotes& Now) const
{
	const FSpace* In = Before.Space.IsNone() ? nullptr : Spaces.Find(Before.Space);
	const USceneComponent* F = In ? In->Frame.Get() : nullptr;
	const UDHStealthSubsystem* Stealth = UDHStealthSubsystem::Get(this);
	return F && Stealth && Before.bPlace && Before.Space == Now.Space && Before.Machine.IsNone() && Now.Machine.IsNone()
		&& FVector::Dist2D(Before.At, Now.At) < DHStoryLocal::Near && FMath::Abs(Before.At.Z - Now.At.Z) < 300.f
		&& Stealth->IsWatched(F->GetComponentTransform().TransformPosition(Now.At));
}

void UDHStorySubsystem::Enter(FName Old)
{
	FDHStoryRecord* R = Record();
	const FDHStoryState* S = Row();
	R->Now.Left = S->Seconds;
	R->Now.Facts.Remove(DHStoryLocal::TimeUp);
	Named.Reset();
	const FName New = S->Id;
	UE_LOG(LogDHStory, Log, TEXT("%s: %s, after %s"), *R->Story.ToString(), *New.ToString(), *Old.ToString());
	OnState.Broadcast(Old, New);
	if (!bLive || State() != New)
	{
		return;
	}
	if (S->Keep)
	{
		Fill(R->Now);
		if (Named.IsSet())
		{
			R->Now.bPlace = true;
			R->Now.Space = Named->Space;
			R->Now.At = Named->At;
			R->Now.Yaw = Named->Yaw;
			R->Now.Machine = NAME_None;
		}
		const FDHStoryNotes Before = R->Back;
		R->Back = R->Now;
		if (!Named.IsSet() && BetterBefore(Before, R->Now))
		{
			UE_LOG(LogDHStory, Log, TEXT("%s: seen where she stands, so the place of %s is kept"), *New.ToString(), *Before.State.ToString());
			R->Back.At = Before.At;
			R->Back.Yaw = Before.Yaw;
		}
		SinceNote = 0.f;
		UDHSaveSubsystem::Of<UDHSaveSubsystem>(this)->Touch();
	}
	else
	{
		Note();
	}
}

// ---------------------------------------------------------------------------------------------- the clock
float UDHStorySubsystem::SecondsLeft() const
{
	const FDHStoryState* S = Row();
	if (!S || S->Clock.IsEmpty())
	{
		return -1.f;
	}
	return S->Seconds > 0.f ? FMath::Max(Record()->Now.Left, 0.f) : Lent ? FMath::Max(Lent(), 0.f) : -1.f;
}

void UDHStorySubsystem::SetScene(bool bOn)
{
	bScene = bOn;
	InScene = 0.f;
}

// ---------------------------------------------------------------------------------------------- the notes
void UDHStorySubsystem::LendSpace(FName Name, TWeakObjectPtr<USceneComponent> Frame, TFunction<bool(const FVector&)> Holds)
{
	Spaces.Add(Name, {Frame, MoveTemp(Holds)});
}

void UDHStorySubsystem::SetPlace(FName Space, const FVector& At, float Yaw)
{
	FDHStoryNotes& N = Named.Emplace();
	N.Space = Space;
	N.At = At;
	N.Yaw = Yaw;
}

void UDHStorySubsystem::Register(FName Key, TFunction<void(FInstancedStruct&)> Write, TFunction<void(const FInstancedStruct&)> Read)
{
	// a copy: whoever reads may put something up that registers pages of its own, and the list moves
	const FPage P = Pages.Add(Key, {MoveTemp(Write), MoveTemp(Read)});
	if (bLive && Owed.Remove(Key) > 0)
	{
		if (const FInstancedStruct* Page = Record()->Now.Kept.Find(Key))
		{
			TGuardValue<bool> Guard(bRestoring, true);
			const FInstancedStruct Copy = *Page;
			P.Read(Copy);
		}
	}
}

bool UDHStorySubsystem::MayNote() const
{
	if (!IsLive() || Dark != EDark::None || bScene || bFell || !Row())
	{
		return false;
	}
	const APlayerController* PC = Player();
	const APawn* P = PC ? PC->GetPawn() : nullptr;
	const UDHVitalsComponent* V = P ? UDHVitalsComponent::Of(P) : nullptr;
	const ACharacter* C = Cast<ACharacter>(P);
	// not in the middle of a fall or a jump, and not half way up a ladder: she would be put back into the air
	const UDHVentSubsystem* Vents = UDHVentSubsystem::Get(this);
	return !(Vents && Vents->IsClimbing()) && P && (!V || V->IsAlive()) && !(C && C->GetCharacterMovement()->IsFalling());
}

bool UDHStorySubsystem::Note()
{
	if (!MayNote())
	{
		return false;
	}
	Fill(Record()->Now);
	SinceNote = 0.f;
	UDHSaveSubsystem::Of<UDHSaveSubsystem>(this)->Touch();
	return true;
}

bool UDHStorySubsystem::IsGoodPlace() const
{
	const ADHAvocet* A = Her();
	const UDHStealthSubsystem* Stealth = UDHStealthSubsystem::Get(this);
	const UDHVentSubsystem* Vents = UDHVentSubsystem::Get(this);
	const UDHSneakComponent* Sneak = A ? A->FindComponentByClass<UDHSneakComponent>() : nullptr;
	if (!A || !Stealth || !MayNote() || Stealth->After() > 0 || (Vents && Vents->IsInside()) || (Sneak && Sneak->IsLaden()))
	{
		return false;
	}
	const FVector Feet = A->GetActorLocation() - FVector(0, 0, A->GetSimpleCollisionHalfHeight());
	const FDHStoryNotes& B = Record()->Back;
	const FSpace* In = B.Space.IsNone() ? nullptr : Spaces.Find(B.Space);
	const USceneComponent* F = In ? In->Frame.Get() : nullptr;
	if (!F || !In->Holds || !In->Holds(Feet))
	{
		return false;
	}
	const FVector At = F->GetComponentTransform().InverseTransformPosition(Feet);
	return (FVector::Dist2D(At, B.At) > DHStoryLocal::Further || FMath::Abs(At.Z - B.At.Z) > DHStoryLocal::Deck) && !Stealth->IsWatched(Feet);
}

void UDHStorySubsystem::Fill(FDHStoryNotes& N) const
{
	const APlayerController* PC = Player();
	if (const APawn* P = PC ? PC->GetPawn() : nullptr)
	{
		FVector At = P->GetActorLocation() - FVector(0, 0, P->GetSimpleCollisionHalfHeight());
		if (const ADHAvocet* A = Her(); A && A->GetCharacterMovement()->IsFalling())
		{
			// in the middle of a jump or a drop: what is kept is the ground she comes down on
			FHitResult H;
			const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHStoryLand), false, A);
			if (GetWorld()->LineTraceSingleByObjectType(H, At + FVector(0, 0, 40.f), At - FVector(0, 0, DHStoryLocal::Deep), FCollisionObjectQueryParams(ECC_WorldStatic), Q))
			{
				At = H.ImpactPoint;
			}
		}
		N.bPlace = true;
		N.Space = NAME_None;
		N.At = At;
		N.Yaw = P->GetActorRotation().Yaw;
		const UDHDeliverySubsystem* D = UDHDeliverySubsystem::Get(this);
		N.Machine = D && !Her() ? D->IdOf(P) : NAME_None;
		for (const TPair<FName, FSpace>& S : Spaces)
		{
			const USceneComponent* F = S.Value.Frame.Get();
			if (F && S.Value.Holds && S.Value.Holds(At))
			{
				N.Space = S.Key;
				N.At = F->GetComponentTransform().InverseTransformPosition(At);
				N.Yaw = FRotator::NormalizeAxis(N.Yaw - F->GetComponentRotation().Yaw);
				break;
			}
		}
	}
	for (const TPair<FName, FPage>& P : Pages)
	{
		P.Value.Write(N.Kept.FindOrAdd(P.Key));
	}
}

// ---------------------------------------------------------------------------------------------- taking it up again
void UDHStorySubsystem::Fade(float A, float B, float Over) const
{
	if (const APlayerController* PC = Player(); PC && PC->PlayerCameraManager)
	{
		PC->PlayerCameraManager->StartCameraFade(A, B, Over, DHStoryLocal::Black, false, B > 0.f);
	}
}

void UDHStorySubsystem::FallBack()
{
	if (IsLive() && Dark == EDark::None)
	{
		TakeUp(true, 0.6f);
	}
}

void UDHStorySubsystem::TakeUp(bool bBack, float Over)
{
	bFromBack = bBack;
	bLive = true;
	bScene = bFell = false;
	Dark = EDark::Falls;
	InDark = -Over;
	Fade(Over > 0.f ? 0.f : 1.f, 1.f, FMath::Max(Over, 0.02f));
}

void UDHStorySubsystem::GiveBack()
{
	FDHStoryRecord* R = Record();
	const FDHStoryDef* D = Def();
	bRestoring = true;
	if (bFromBack)
	{
		R->Now = R->Back;
	}
	UE_LOG(LogDHStory, Log, TEXT("%s is taken up again at %s%s"), *R->Story.ToString(), *R->Now.State.ToString(), bFromBack ? TEXT(", after a fall") : TEXT(""));
	if (ADHAvocet* A = Her(); A && A->Rest)
	{
		A->Rest->Rise(true);
	}
	TArray<FName> Order = D->Restore;
	for (const TPair<FName, FInstancedStruct>& K : R->Now.Kept)
	{
		Order.AddUnique(K.Key);
	}
	Owed.Reset();
	for (const FName Key : Order)
	{
		// copies: whoever reads may write at once, or put something up that registers pages of its own
		const FInstancedStruct* Page = R->Now.Kept.Find(Key);
		const FPage* P = Pages.Find(Key);
		if (Page && P)
		{
			const FInstancedStruct Copy = *Page;
			const FPage Mine = *P;
			Mine.Read(Copy);
		}
		else if (Page)
		{
			Owed.Add(Key);
		}
	}
	Dark = EDark::Dark;
	InDark = 0.f;
}

/** In the dark: puts her where she belongs, as soon as there is something to stand on. */
void UDHStorySubsystem::Settle(float DeltaSeconds)
{
	InDark += DeltaSeconds;
	if (Dark == EDark::Falls)
	{
		if (InDark > 0.05f)
		{
			GiveBack();
		}
		return;
	}
	const FDHStoryNotes& N = Record()->Now;
	bool bReady = InDark > 0.4f;
	APlayerController* PC = Player();
	if (N.bPlace && PC && PC->GetPawn())
	{
		ADHAvocet* A = Her();
		if (!A)
		{
			if (UDHMechSubsystem* M = GetWorld()->GetSubsystem<UDHMechSubsystem>())
			{
				M->ClimbOut();
			}
			A = Her();
		}
		const FSpace* S = N.Space.IsNone() ? nullptr : Spaces.Find(N.Space);
		const USceneComponent* F = S ? S->Frame.Get() : nullptr;
		if (A && (N.Space.IsNone() || F))
		{
			const FTransform T = F ? F->GetComponentTransform() : FTransform::Identity;
			const FVector Feet = T.TransformPosition(N.At);
			const float Yaw = FRotator::NormalizeAxis(N.Yaw + (F ? T.Rotator().Yaw : 0.f)), Half = A->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
			UCharacterMovementComponent* Move = A->GetCharacterMovement();
			Move->StopMovementImmediately();
			Move->DisableMovement();
			A->SetActorLocationAndRotation(Feet + FVector(0, 0, Half + 3.f), FRotator(0, Yaw, 0), false, nullptr, ETeleportType::TeleportPhysics);
			PC->SetControlRotation(FRotator(-8.f, Yaw, 0));
			FHitResult H;
			const FCollisionQueryParams Q(SCENE_QUERY_STAT(DHStoryStand), false, A);
			const bool bFloor = GetWorld()->LineTraceSingleByObjectType(H, Feet + FVector(0, 0, 70.f), Feet - FVector(0, 0, N.Space.IsNone() && InDark > DHStoryLocal::LookDeep ? DHStoryLocal::Deep : 160.f), FCollisionObjectQueryParams(ECC_WorldStatic), Q);
			bReady &= bFloor;
			if (bReady || InDark > DHStoryLocal::LongWait)
			{
				if (bFloor)
				{
					A->SetActorLocation(H.ImpactPoint + FVector(0, 0, Half + 2.f), false, nullptr, ETeleportType::TeleportPhysics);
				}
				Move->SetDefaultMovementMode();
				if (!N.Machine.IsNone())
				{
					if (UDHMechSubsystem* M = GetWorld()->GetSubsystem<UDHMechSubsystem>())
					{
						M->ClimbIn();
					}
				}
			}
		}
		else
		{
			bReady = false;
		}
	}
	if (!bReady && InDark < DHStoryLocal::LongWait)
	{
		return;
	}
	if (!bReady)
	{
		UE_LOG(LogDHStory, Warning, TEXT("There is no ground at (%s) in %s; she stays where she is"), *N.At.ToCompactString(), *N.Space.ToString());
		if (ADHAvocet* A = Her())
		{
			A->GetCharacterMovement()->SetDefaultMovementMode();
		}
	}
	OnPlaced.Broadcast();
	OnState.Broadcast(NAME_None, N.State);
	bRestoring = false;
	Dark = EDark::None;
	SinceNote = 0.f;
	Fade(1.f, 0.f, 0.9f);
	Advance();
}

void UDHStorySubsystem::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	FDHStoryRecord* R = Record();
	if (!R || R->Story.IsNone() || UDHTitleSubsystem::IsUp(GetWorld()) || !Player() || !Player()->GetPawn())
	{
		return;
	}
	if (!bLive)
	{
		if (!Row())
		{
			UE_LOG(LogDHStory, Warning, TEXT("The saved story %s, %s is not in the book any more"), *R->Story.ToString(), *R->Now.State.ToString());
			Close(false);
			return;
		}
		TakeUp(false, 0.f);		// it was in the save
		return;
	}
	if (Dark != EDark::None)
	{
		Settle(DeltaSeconds);
		return;
	}
	if (const ADHAvocet* A = Her())
	{
		// whoever falls lies there, the screen goes dark and she gets up again: that is the moment to go back
		const bool bAlive = A->Vitals->IsAlive();
		if (bFell && bAlive)
		{
			TakeUp(true, 0.f);
			return;
		}
		bFell = !bAlive;
	}
	if (bScene)
	{
		if ((InScene += DeltaSeconds) > DHStoryLocal::LongScene)
		{
			UE_LOG(LogDHStory, Error, TEXT("A scene in %s has not ended by itself"), *State().ToString());
			SetScene(false);
		}
		return;
	}
	const FDHStoryState* S = Row();
	if (S && S->Seconds > 0.f && R->Now.Left > 0.f && (R->Now.Left -= DeltaSeconds) <= 0.f)
	{
		R->Now.Left = 0.f;
		Say(DHStoryLocal::TimeUp);
	}
	if (S && S->Trail && (SinceTrail += DeltaSeconds) > 2.f)
	{
		SinceTrail = 0.f;
		if (IsGoodPlace() && Note())
		{
			R->Back = R->Now;
			UE_LOG(LogDHStory, Log, TEXT("%s: a new place to begin again, (%s)"), *S->Id.ToString(), *R->Back.At.ToCompactString());
		}
	}
	if ((SinceNote += DeltaSeconds) > DHStoryLocal::NoteEvery)
	{
		Note();
	}
}

// ---------------------------------------------------------------------------------------------- on the screen
void UDHStorySubsystem::OnHud(AHUD* Hud, UCanvas* Canvas)
{
	using namespace DHCombatDraw;
	if (!Hud || !Canvas || Hud->GetWorld() != GetWorld() || !IsLive() || Dark != EDark::None || bScene || UDHTitleSubsystem::Covers(GetWorld()))
	{
		return;
	}
	const float Left = SecondsLeft();
	if (Left < 0.f)
	{
		return;
	}
	const float K = FMath::Max(Canvas->SizeY / 900.f, 0.5f);
	const int32 Whole = FMath::CeilToInt(Left);
	const bool bLast = Left < 30.f;
	// in the last half minute every second is a beat
	const float Beat = bLast && Left > 0.f ? FMath::Square(FMath::Frac(Left)) : 0.f;
	const FSlateFontInfo Big = Type("Bold", (30.f + 3.f * Beat) * K), Low = Type("Bold", 11.f * K);
	const FText Number = FText::FromString(FString::Printf(TEXT("%d:%02d"), Whole / 60, Whole % 60)), Of = Row()->Clock.ToUpper();
	const float Wide = FMath::Max(Measure(FText::FromString(TEXT("0:00")), Big).X, Measure(Of, Low).X) + 44.f * K;
	const FVector2D At((Canvas->SizeX - Wide) * 0.5f, 26.f * K);
	Box(Canvas, At, FVector2D(Wide, 72.f * K), Ink(0.72f));
	Box(Canvas, At + FVector2D(0, 69.f * K), FVector2D(Wide, 3.f * K), Red(1.f));
	Write(Canvas, FVector2D(Canvas->SizeX * 0.5f, At.Y + 4.f * K), Number, Big, bLast ? FMath::Lerp(Paper(), Hex(TEXT("E08A5C")), 0.4f + 0.6f * Beat) : Paper(), 0.5f);
	Write(Canvas, FVector2D(Canvas->SizeX * 0.5f, At.Y + 48.f * K), Of, Low, Paper(0.85f), 0.5f);
}

// ---------------------------------------------------------------------------------------------- for tests
bool UDHStorySubsystem::StartAt(FName To)
{
	const FDHStoryDef* D = Def();
	const int32 I = D ? D->Find(To) : INDEX_NONE;
	if (I == INDEX_NONE || !IsLive())
	{
		return false;
	}
	const TFunction<bool(FName)>* How = Parts.Find(D->Id);
	return I == 0 || (How ? (*How)(To) : Jump(To));
}

bool UDHStorySubsystem::Jump(FName To)
{
	const FDHStoryDef* D = Def();
	const int32 I = D ? D->Find(To) : INDEX_NONE;
	if (I == INDEX_NONE || !IsLive())
	{
		return false;
	}
	FDHStoryNotes& N = Record()->Now;
	const FName Old = N.State;
	{
		TGuardValue<bool> Guard(bAdvancing, true);
		for (int32 K = 0; K < I; ++K)
		{
			for (const FName F : D->States[K].Needs)
			{
				N.Facts.AddUnique(F);
			}
		}
		for (const FName F : D->States[I].Needs)
		{
			N.Facts.Remove(F);
		}
		N.State = To;
		Enter(Old);
	}
	Advance();
	return true;
}

FString UDHStorySubsystem::Report() const
{
	const FDHStoryRecord* R = Record();
	if (!R || R->Story.IsNone())
	{
		return TEXT("no story");
	}
	TArray<FString> Facts, Kept;
	for (const FName F : R->Now.Facts)
	{
		Facts.Add(F.ToString());
	}
	for (const TPair<FName, FInstancedStruct>& P : R->Now.Kept)
	{
		Kept.Add(P.Key.ToString());
	}
	return FString::Printf(TEXT("%s %s (%s)%s%s%s%s, clock %.1f, said [%s], pages [%s], back to %s, place %s %s %.0f %s"), *R->Story.ToString(), *R->Now.State.ToString(), *Phase().ToString(),
		bLive ? TEXT("") : TEXT(" not set up"), Dark != EDark::None ? TEXT(" in the dark") : TEXT(""), bScene ? TEXT(" scene") : TEXT(""), bFell ? TEXT(" fallen") : TEXT(""), SecondsLeft(),
		*FString::Join(Facts, TEXT(" ")), *FString::Join(Kept, TEXT(" ")), *R->Back.State.ToString(), *R->Now.Space.ToString(), *R->Now.At.ToCompactString(), R->Now.Yaw, *R->Now.Machine.ToString());
}

static FAutoConsoleCommandWithWorldAndArgs CmdDHStory(TEXT("dh.Story"), TEXT("Begins a story, for tests: dh.Story Airship. With a second word it goes on to that state at once: dh.Story Airship Climb."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		UDHStorySubsystem* S = World ? World->GetSubsystem<UDHStorySubsystem>() : nullptr;
		if (S && Args.Num() > 0)
		{
			if (S->Story() != FName(*Args[0]))
			{
				S->Abandon();
				S->Begin(*Args[0]);
			}
			if (Args.Num() > 1)
			{
				S->Jump(*Args[1]);
			}
		}
	}));
static FAutoConsoleCommandWithWorldAndArgs CmdDHStorySay(TEXT("dh.StorySay"), TEXT("Says a fact of the story, for tests."), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		if (UDHStorySubsystem* S = World ? World->GetSubsystem<UDHStorySubsystem>() : nullptr; S && Args.Num() > 0)
		{
			S->Say(*Args[0]);
		}
	}));
