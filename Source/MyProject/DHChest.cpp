#include "DHChest.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DHAvocet.h"
#include "DHBlast.h"
#include "DHCombatDraw.h"
#include "DHLoot.h"
#include "DHSneakComponent.h"
#include "DHState.h"
#include "DHTitleSubsystem.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"

#define LOCTEXT_NAMESPACE "DHChest"

namespace DHChestLocal
{
	const TCHAR* const Folder = TEXT("/Game/DragonsHeaven/Ship/Inside/SM_DH_S_");
	const TCHAR* const Paints[3] = {TEXT("a"), TEXT("b"), TEXT("c")};
	/** chests.py: the hinge from the middle of the box, and how high the things lie, cm. */
	const FVector Hinge(-30., 0., 44.45);
	constexpr float Tray = 28.5f;
	/** av_open.py: how long the clip is, its marks, and how far the lid goes back. */
	constexpr float Length = 5.f, Hasp = 0.10f, Lifts = 0.15f, Opens = 0.27f, Looks = 0.36f, Takes = 0.60f, Rises = 0.82f, Wide = 104.f;
	/** Seconds each part takes in the game: the clip is drawn a little slower than it is played. */
	constexpr float Opening = 1.45f, Taking = 0.95f, Rising = 0.7f;
	/** One after the other, and how long one is on its way up and into the bag. */
	constexpr float Next = 0.13f, Up = 0.5f, Off = 0.06f, Home = 0.4f;

	float Lid(float T)
	{
		const float K = FMath::Clamp((T - Lifts) / (Opens - Lifts), 0.f, 1.f), Q = FMath::Clamp((T - Opens) / 0.07f, 0.f, 1.f);
		return Wide * K * K * (2.2f - 1.2f * K) - 7.f * FMath::Sin(UE_PI * Q) * (1.f - Q);
	}
	/** Shoots a little past its end and comes back. */
	float Spring(float T)
	{
		const float Q = T - 1.f;
		return 1.f + 2.4f * Q * Q * Q + 1.4f * Q * Q;
	}
	void Dress(UStaticMeshComponent* C)
	{
		C->SetMobility(EComponentMobility::Movable);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetGenerateOverlapEvents(false);
		C->SetCanEverAffectNavigation(false);
		C->SetRenderCustomDepth(true);
		C->SetCustomDepthStencilValue(3);
		C->bReceivesDecals = false;
	}
}

UDHChestSubsystem* UDHChestSubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHChestSubsystem>() : nullptr;
}

void UDHChestSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	HudHandle = AHUD::OnHUDPostRender.AddUObject(this, &UDHChestSubsystem::OnHud);
}

void UDHChestSubsystem::Deinitialize()
{
	AHUD::OnHUDPostRender.Remove(HudHandle);
	Super::Deinitialize();
}

// ---------------------------------------------------------------------------------------------- the boxes
FTransform UDHChestSubsystem::BoxAt(const FTransform& At, bool bBox)
{
	// a desk or a shelf has no box of ours: what is found comes out at the height of her hands
	const FVector Middle = At.GetLocation() + At.GetRotation().RotateVector(FVector(bBox ? Ahead : 62.f, 0., bBox ? 0. : 68.));
	return FTransform(At.GetRotation() * FQuat(FVector::UpVector, UE_PI), Middle);
}

UStaticMesh* UDHChestSubsystem::Model(const FString& Name)
{
	TObjectPtr<UStaticMesh>& M = Models.FindOrAdd(FName(*Name));
	if (!M)
	{
		const FString Path = DHChestLocal::Folder + Name;
		M = LoadObject<UStaticMesh>(nullptr, *(Path + TEXT(".SM_DH_S_") + Name), nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (!M)
		{
			UE_LOG(LogTemp, Warning, TEXT("chest: no mesh %s"), *Path);
		}
	}
	return M;
}

void UDHChestSubsystem::Put(FName Id, const FTransform& At, USceneComponent* On)
{
	Boxes.RemoveAll([Id](const FBox& B) { return B.Id == Id; });
	if (!On)
	{
		if (!Ground)
		{
			FActorSpawnParameters P;
			P.ObjectFlags |= RF_Transient;
			Ground = GetWorld()->SpawnActor<AActor>(P);
			USceneComponent* R = NewObject<USceneComponent>(Ground, TEXT("Root"));
			R->SetMobility(EComponentMobility::Movable);
			Ground->SetRootComponent(R);
			R->RegisterComponent();
		}
		On = Ground->GetRootComponent();
	}
	FBox& B = Boxes.AddDefaulted_GetRef();
	B.Id = Id;
	B.At = BoxAt(At, true);
	B.Carrier = On;
	bDirty = true;
}

void UDHChestSubsystem::Forget(const FString& Prefix)
{
	if (IsBusy() && Now.ToString().StartsWith(Prefix))
	{
		Finish();
	}
	bDirty |= Boxes.RemoveAll([&Prefix](const FBox& B) { return B.Id.ToString().StartsWith(Prefix); }) > 0;
}

void UDHChestSubsystem::Build()
{
	using namespace DHChestLocal;
	bDirty = false;
	for (const TWeakObjectPtr<UInstancedStaticMeshComponent>& D : Drawn)
	{
		if (D.IsValid())
		{
			D->DestroyComponent();
		}
	}
	Drawn.Reset();
	const UDHLootSubsystem* Loot = UDHLootSubsystem::Get(this);
	TMap<TPair<USceneComponent*, int32>, TPair<UInstancedStaticMeshComponent*, UInstancedStaticMeshComponent*>> Racks;
	for (FBox& B : Boxes)
	{
		USceneComponent* On = B.Carrier.Get();
		if (!On || !On->GetOwner())
		{
			continue;
		}
		// the same box has the same paint every time
		const int32 Paint = GetTypeHash(B.Id.ToString()) % 3;
		TPair<UInstancedStaticMeshComponent*, UInstancedStaticMeshComponent*>& R = Racks.FindOrAdd({On, Paint});
		if (!R.Key)
		{
			const auto Make = [&](const TCHAR* Kind)
			{
				UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(On->GetOwner(), NAME_None, RF_Transient);
				Dress(C);
				C->SetStaticMesh(Model(FString(Kind) + Paints[Paint]));
				C->SetCullDistances(5500, 6500);
				C->SetupAttachment(On);
				C->RegisterComponent();
				On->GetOwner()->AddInstanceComponent(C);
				Drawn.Add(C);
				return C;
			};
			R.Key = Make(TEXT("chest_"));
			R.Value = Make(TEXT("chest_lid_"));
		}
		R.Key->AddInstance(B.At);
		B.Lid = R.Value;
		B.Index = R.Value->AddInstance(B.At);
		B.Angle = -1.f;
		Turn(B, Loot && Loot->IsEmpty(B.Id) ? Wide : 0.f);
	}
}

void UDHChestSubsystem::Turn(FBox& B, float Angle)
{
	if (B.Angle != Angle && B.Lid.IsValid())
	{
		B.Angle = Angle;
		B.Lid->UpdateInstanceTransform(B.Index, FTransform(FRotator(Angle, 0, 0), DHChestLocal::Hinge) * B.At, false, true, true);
	}
}

// ---------------------------------------------------------------------------------------------- she opens one
FTransform UDHChestSubsystem::World() const
{
	return Carrier.IsValid() ? Place * Carrier->GetComponentTransform() : Place;
}

void UDHChestSubsystem::Sound(const TCHAR* Name, float Volume, float Pitch) const
{
	FDHStock::Play(this, Name, World().TransformPosition(FVector(0, 0, 45)), Volume, Pitch, 1800.f);
}

bool UDHChestSubsystem::Begin(FName Id, const FTransform& At, USceneComponent* On, bool bBox, const TArray<FDHShownFind>& Finds, TFunction<void(bool)> InTake)
{
	ADHAvocet* A = FDHState::OnFoot(this);
	if (!A || IsBusy())
	{
		return false;
	}
	const FTransform Stands = On ? At * On->GetComponentTransform() : At;
	const FVector Way = Stands.GetRotation().GetForwardVector();
	if (!A->Sneak->Work(FDHSpot(On, Stands.GetLocation() + Way * (bBox ? Ahead - Kneels : 0.f), Stands.Rotator().Yaw)))
	{
		return false;
	}
	Now = Id;
	Place = BoxAt(At, bBox);
	Carrier = On;
	bCarried = On != nullptr;
	bBoxed = bBox;
	bTaken = bLetGo = false;
	bViews = true;
	Share = Clock = Seen = 0.f;
	Take = MoveTemp(InTake);
	Phase = EPhase::Open;
	View = FRotator::ZeroRotator;
	Lay(Finds);
	return true;
}

void UDHChestSubsystem::Lay(const TArray<FDHShownFind>& Finds)
{
	using namespace DHChestLocal;
	USceneComponent* On = Carrier.Get();
	AActor* Owner = On ? On->GetOwner() : FDHState::OnFoot(this);
	Things.Reset();
	for (const FDHShownFind& F : Finds)
	{
		UStaticMesh* M = F.Mesh.IsValid() ? F.Mesh.Get() : Model(TEXT("find_") + F.Model.ToString());
		FThing& T = Things.AddDefaulted_GetRef();
		T.Find = F;
		if (!M || !Owner)
		{
			continue;
		}
		const FBoxSphereBounds B = M->GetBounds();
		const FVector E = B.BoxExtent;
		const float Long = FMath::Max(2. * E.GetMax(), 1.);
		T.Middle = B.Origin;
		T.bFlat = E.Z < 0.42 * FMath::Max(E.X, E.Y);
		T.Size = F.Mesh.IsValid() ? FMath::Min(58.f / Long, 1.f) : FMath::Clamp(32.f / Long, 0.95f, 1.85f);
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(Owner, NAME_None, RF_Transient);
		Dress(C);
		C->SetStaticMesh(M);
		C->SetUsingAbsoluteLocation(!On);
		C->SetUsingAbsoluteRotation(!On);
		C->SetUsingAbsoluteScale(!On);
		C->SetupAttachment(On ? On : Owner->GetRootComponent());
		C->SetVisibility(false);
		C->RegisterComponent();
		T.Body = C;
	}
	// where each lies, and where it hangs: her right hand side of the box, where the view passes her shoulder. Up to four in a row
	const int32 N = Things.Num(), Rows = N > 4 ? 2 : 1;
	for (int32 Row = 0, First = 0; Row < Rows; ++Row)
	{
		const int32 Many = Rows == 1 ? N : Row == 0 ? (N + 1) / 2 : N / 2;
		TArray<float> Wide1;
		float Sum = 0.f;
		for (int32 I = 0; I < Many; ++I)
		{
			Wide1.Add(Things[First + I].Find.Mesh.IsValid() ? 62.f : 36.f);
			Sum += Wide1.Last();
		}
		// the first beside her head, not behind it: from there on to her right, where the view looks past her
		float At = FMath::Min(Sum * 0.5f, bBoxed ? 9.f : -5.f);
		for (int32 I = 0; I < Many; ++I)
		{
			FThing& T = Things[First + I];
			const float Y = At - Wide1[I] * 0.5f, Off1 = Many > 1 ? (I / float(Many - 1) - 0.5f) * 2.f : 0.f;
			At -= Wide1[I];
			T.Row = Row;
			T.Hangs = FVector(Row ? -12. : 6., Y, (Row ? 126. : 84.) - 5. * Off1 * Off1);
			const float Low = T.Body.IsValid() ? T.Body->GetStaticMesh()->GetBounds().BoxExtent.Z : 5.f;
			T.Lies = FVector(Rows == 1 ? (I & 1 ? -9. : 8.) : Row ? -13. : 11., FMath::Clamp(Many > 1 ? -Off1 * 30.f : 0.f, -32.f, 32.f), Tray + Low);
			T.Yaw = (I * 47 + Row * 71) % 70 - 35.f;
		}
		First += Many;
	}
}

void UDHChestSubsystem::Hurry()
{
	if (Phase == EPhase::Look)
	{
		Phase = EPhase::Take;
		Clock = 0.f;
		Share = DHChestLocal::Takes;
	}
}

void UDHChestSubsystem::Finish()
{
	for (FThing& T : Things)
	{
		if (T.Body.IsValid())
		{
			T.Body->DestroyComponent();
		}
	}
	Things.Reset();
	Take = nullptr;
	const bool bWas = IsBusy();
	Phase = EPhase::None;
	Now = NAME_None;
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (ADHAvocet* A = PC && bWas ? Cast<ADHAvocet>(PC->GetPawn()) : nullptr; A && A->Sneak->GetMode() == EDHSneak::Work)
	{
		A->Sneak->Stop();
	}
}

/** The things, wherever they are on their way. */
void UDHChestSubsystem::Move(ADHAvocet* A, float Dt)
{
	using namespace DHChestLocal;
	const FTransform W = World();
	const FVector Bag = W.InverseTransformPosition(A->GetMesh()->GetBoneLocation(TEXT("pelvis")) + A->GetActorRightVector() * -16.f + FVector(0, 0, 6));
	const float Time = GetWorld()->GetTimeSeconds();
	for (int32 I = 0; I < Things.Num(); ++I)
	{
		FThing& T = Things[I];
		if (Share > Opens - 0.02f && !bTaken)
		{
			const float Was = T.Up;
			T.Up = FMath::Min(T.Up + Dt / Up, 1.f + I * Next / Up);
			// each waits for the one before it
			if (Was <= I * Next / Up && T.Up > I * Next / Up)
			{
				Sound(TEXT("SW_DH_PenTick"), 0.3f, 0.9f + 0.08f * I);
			}
		}
		const float K = FMath::Clamp(T.Up - I * Next / Up, 0.f, 1.f);
		float Hung = K > 0.f ? Spring(K) : 0.f, Size = FMath::Lerp(1.f, T.Size, K);
		FVector At = FMath::Lerp(T.Lies, T.Hangs, Hung);
		At.Z += 1.3 * K * FMath::Sin(Time * 2.1f + I * 1.3f);
		if (bTaken)
		{
			T.Gone = FMath::Min(T.Gone + Dt, I * Off + Home);
			const float G = FMath::Clamp((T.Gone - I * Off) / Home, 0.f, 1.f), S = G * G * (3.f - 2.f * G);
			if (T.Find.bStays)
			{
				Hung *= 1.f - S;
				At = FMath::Lerp(At, T.Lies, S);
				Size = FMath::Lerp(Size, 1.f, S);
			}
			else
			{
				At = FMath::Lerp(At, Bag, S) + FVector(0, 0, 14. * FMath::Sin(UE_PI * S));
				Size *= FMath::Lerp(1.f, 0.22f, S);
				if (G >= 1.f && !T.bHome)
				{
					T.bHome = true;
					Sound(TEXT("SW_DH_PenTick"), 0.35f, 1.25f + 0.07f * I);
				}
			}
		}
		if (UStaticMeshComponent* C = T.Body.Get())
		{
			// what is flat turns its face to the view and sways, the rest turns round slowly
			const float Tilt = (T.bFlat ? 48.f : 12.f) * FMath::Clamp(Hung, 0.f, 1.f);
			const float Spin = T.Yaw * (1.f - K) + K * (T.bFlat || T.Find.Mesh.IsValid() ? 90.f * T.Find.Mesh.IsValid() + 16.f * FMath::Sin(Time * 0.9f + I) : FMath::Fmod(Time * 42.f + I * 60.f, 360.f));
			const FQuat R = FRotator(-Tilt, 0, 0).Quaternion() * FRotator(0, Spin, 0).Quaternion();
			const FTransform In = FTransform(R, At - R.RotateVector(T.Middle * Size), FVector(Size)) * (Carrier.IsValid() ? Place : W);
			C->SetRelativeTransform(In);
			// out of a drawer they come only when it is open, and in a box they lie before the lid is up
			C->SetVisibility(!T.bHome && (bBoxed ? Share > Hasp : K > 0.12f && !(T.Find.bStays && bTaken && T.Gone > I * Off + Home * 0.7f)));
		}
	}
}

void UDHChestSubsystem::Tick(float Dt)
{
	using namespace DHChestLocal;
	Super::Tick(Dt);
	if (bDirty)
	{
		Build();
	}
	// the saved game may have been loaded, or a chest filled again: the lids say how it is
	Since += Dt;
	const bool bLook = Since > 0.25f;
	const UDHLootSubsystem* Loot = UDHLootSubsystem::Get(this);
	for (FBox& B : Boxes)
	{
		if (B.Id == Now && IsBusy())
		{
			Turn(B, FMath::Max(Lid(Share), 0.f));
		}
		else if ((bLook || (B.Angle > 0.f && B.Angle < Wide)) && Loot)
		{
			const float Want = Loot->IsEmpty(B.Id) ? Wide : 0.f;
			Turn(B, B.Angle == Want ? Want : FMath::FInterpConstantTo(B.Angle, Want, FMath::Min(Dt, 0.05f), 210.f));
		}
	}
	Since = bLook ? 0.f : Since;
	if (!IsBusy())
	{
		return;
	}
	ADHAvocet* A = FDHState::OnFoot(this);
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	// she has been hit or has been taken away: nothing is hers that she had not taken yet
	if (!A || !PC || A->Sneak->GetMode() != EDHSneak::Work || (bCarried && !Carrier.IsValid()))
	{
		Finish();
		return;
	}
	Clock += Dt;
	// the key that brought her here may still be held: it only counts once it has been let go
	const bool bWish = A->Sneak->GetWish().SizeSquared() > 0.1;
	bLetGo |= !bWish;
	const bool bGo = bWish && bLetGo && !FDHState::HasKeysElsewhere(this);
	const float Was = Share;
	const auto Passes = [&](float Mark) { return Was < Mark && Share >= Mark; };
	switch (Phase)
	{
	case EPhase::Open:
		Share = FMath::Min(Share + Dt * Looks / Opening, Looks);
		if (Passes(Hasp))
		{
			Sound(TEXT("SW_DH_Lock"), 0.5f, 1.15f);
		}
		if (Passes(Lifts + 0.01f))
		{
			Sound(TEXT("SW_DH_DoorOpen"), 0.4f, bBoxed ? 1.35f : 1.7f);
		}
		if (Passes(Opens) && bBoxed)
		{
			Sound(TEXT("SW_DH_DoorShut"), 0.3f, 1.5f);
		}
		if (bGo && Share < Lifts)
		{
			Finish();		// she thinks better of it
			return;
		}
		if (Share >= Looks)
		{
			Phase = EPhase::Look;
			Clock = 0.f;
		}
		break;
	case EPhase::Look:
	{
		const float For = Things.Num() ? 0.95f + 0.3f * FMath::Min(Things.Num(), 6) : 0.45f;
		Share = FMath::Min(Looks + (Takes - Looks) * Clock / For, Takes);
		if (Clock >= For || bGo)
		{
			Hurry();
		}
		break;
	}
	case EPhase::Take:
	{
		const float U = FMath::Min(Clock / Taking, 1.f);
		Share = FMath::Lerp(Takes, Rises, U);
		if (U > 0.34f && !bTaken)
		{
			bTaken = true;
			if (Take)
			{
				const TFunction<void(bool)> Call = MoveTemp(Take);
				Take = nullptr;
				Call(Seen > 0.7f);
			}
		}
		if (U >= 1.f)
		{
			Phase = EPhase::Up;
			Clock = 0.f;
		}
		break;
	}
	default:
		Share = FMath::Lerp(Rises, 0.995f, FMath::Min(Clock / Rising, 1.f));
		if (Clock >= Rising || (bGo && Clock > 0.12f))
		{
			Finish();
			return;
		}
		break;
	}
	A->Sneak->Working(bBoxed ? TEXT("Open") : TEXT("Search"), Share);
	Move(A, Dt);
	const bool bAllUp = !Things.Num() || Things.Last().Up >= 0.8f + (Things.Num() - 1) * Next / Up;
	Seen += bAllUp && !bTaken ? Dt : 0.f;
	// the view comes round to look past her into the box, unless the player turns it
	if (bViews && Share < Takes)
	{
		const FRotator Is = PC->GetControlRotation().GetNormalized();
		if (!View.IsZero() && (FMath::Abs(FMath::FindDeltaAngleDegrees(Is.Yaw, View.Yaw)) > 0.6f || FMath::Abs(FMath::FindDeltaAngleDegrees(Is.Pitch, View.Pitch)) > 0.6f))
		{
			bViews = false;
		}
		else
		{
			const FRotator Goal(bBoxed ? -25.f : -14.f, A->GetActorRotation().Yaw - 9.f, 0.f);
			View = FMath::RInterpTo(Is, Goal, Dt, 3.2f).GetNormalized();
			PC->SetControlRotation(View);
			View = PC->GetControlRotation().GetNormalized();
		}
	}
}

// ---------------------------------------------------------------------------------------------- what it is and how many
void UDHChestSubsystem::OnHud(AHUD* Hud, UCanvas* Canvas)
{
	using namespace DHCombatDraw;
	if (!Hud || !Canvas || Hud->GetWorld() != GetWorld() || !Things.Num() || UDHTitleSubsystem::Covers(GetWorld()))
	{
		return;
	}
	const float K = FMath::Max(Canvas->SizeY / 900.f, 0.5f);
	const FTransform W = World();
	const FSlateFontInfo Small = Type("Bold", 11.f * K), Large = Type("Bold", 17.f * K);
	struct FTag { FVector2D At; float Wide = 0.f, Tall = 0.f, Alpha = 0.f; TArray<FText> Lines; FText Number; bool bStays = false; };
	for (int32 Row = 0; Row < 2; ++Row)
	{
		TArray<FTag> Tags;
		for (int32 I = 0; I < Things.Num(); ++I)
		{
			const FThing& T = Things[I];
			const float Up = FMath::Clamp((T.Up - I * DHChestLocal::Next / DHChestLocal::Up - 0.45f) / 0.4f, 0.f, 1.f);
			const float Alpha = Up * (bTaken ? FMath::Clamp(1.f - (T.Gone - I * DHChestLocal::Off) / (T.Find.bStays ? 0.9f : 0.22f), 0.f, 1.f) : 1.f);
			if (T.Row != Row || Alpha < 0.02f)
			{
				continue;
			}
			const FVector P = Canvas->Project(W.TransformPosition(T.Hangs - FVector(0, 0, 19.)));
			if (P.Z <= 0.)
			{
				continue;
			}
			FTag& G = Tags.AddDefaulted_GetRef();
			G.At = FVector2D(P.X, P.Y + (1.f - Up) * 8.f * K);
			G.Alpha = Alpha;
			G.bStays = T.Find.bStays;
			// a long name goes onto two lines, parted near its middle
			const FString Name = T.Find.Name.ToString();
			int32 Cut = INDEX_NONE;
			if (Measure(T.Find.Name, Small).X > 92.f * K)
			{
				for (int32 C = 1; C < Name.Len() - 1; ++C)
				{
					if (Name[C] == TEXT(' ') && (Cut == INDEX_NONE || FMath::Abs(C - Name.Len() / 2) < FMath::Abs(Cut - Name.Len() / 2)))
					{
						Cut = C;
					}
				}
			}
			if (Cut == INDEX_NONE)
			{
				G.Lines = {T.Find.Name};
			}
			else
			{
				G.Lines = {FText::FromString(Name.Left(Cut)), FText::FromString(Name.Mid(Cut + 1))};
			}
			if (G.bStays)
			{
				G.Number = LOCTEXT("NoRoom", "no room");
			}
			else if (T.Find.Number > 1)
			{
				G.Number = FText::Format(INVTEXT("\x00d7 {0}"), FText::AsNumber(T.Find.Number));
			}
			for (const FText& L : G.Lines)
			{
				G.Wide = FMath::Max(G.Wide, float(Measure(L, Small).X));
			}
			G.Tall = G.Lines.Num() * 15.f * K;
			if (!G.Number.IsEmpty())
			{
				G.Wide = FMath::Max(G.Wide, float(Measure(G.Number, G.bStays ? Small : Large).X));
				G.Tall += (G.bStays ? 15.f : 21.f) * K;
			}
			G.Wide += 16.f * K;
			G.Tall += 9.f * K;
		}
		// side by side, none over another: pushed apart from the middle outwards
		Tags.Sort([](const FTag& A, const FTag& B) { return A.At.X < B.At.X; });
		for (int32 Turns = 0; Turns < 4; ++Turns)
		{
			for (int32 I = 1; I < Tags.Num(); ++I)
			{
				const float Lacks = (Tags[I - 1].Wide + Tags[I].Wide) * 0.5f + 6.f * K - (Tags[I].At.X - Tags[I - 1].At.X);
				if (Lacks > 0.f)
				{
					Tags[I - 1].At.X -= Lacks * 0.5f;
					Tags[I].At.X += Lacks * 0.5f;
				}
			}
		}
		for (const FTag& G : Tags)
		{
			const FVector2D Corner(G.At.X - G.Wide * 0.5, G.At.Y);
			Box(Canvas, Corner - FVector2D(2.f * K), FVector2D(G.Wide + 4.f * K, G.Tall + 4.f * K), Ink(0.85f * G.Alpha));
			Box(Canvas, Corner, FVector2D(G.Wide, G.Tall), Paper(0.95f * G.Alpha));
			Box(Canvas, Corner, FVector2D(3.f * K, G.Tall), Red(G.Alpha));
			float Y = Corner.Y + 3.f * K;
			if (!G.Number.IsEmpty())
			{
				Write(Canvas, FVector2D(G.At.X + 1.5f * K, Y), G.Number, G.bStays ? Small : Large, Red(G.Alpha), 0.5f);
				Y += (G.bStays ? 15.f : 21.f) * K;
			}
			for (const FText& L : G.Lines)
			{
				Write(Canvas, FVector2D(G.At.X + 1.5f * K, Y), L, Small, Ink(G.Alpha), 0.5f);
				Y += 15.f * K;
			}
		}
	}
}

FString UDHChestSubsystem::Report() const
{
	int32 Open = 0;
	for (const FBox& B : Boxes)
	{
		Open += B.Angle > 90.f;
	}
	const TCHAR* Names[] = {TEXT("none"), TEXT("open"), TEXT("look"), TEXT("take"), TEXT("up")};
	FString R = FString::Printf(TEXT("boxes %d, open %d, drawn by %d; %s %s at %.2f, things %d, seen %.2f s, taken %d"), Boxes.Num(), Open, Drawn.Num(), Names[int32(Phase)], *Now.ToString(), Share, Things.Num(), Seen, bTaken);
	for (const FThing& T : Things)
	{
		R += FString::Printf(TEXT("; %s x%d%s%s"), *T.Find.Name.ToString(), T.Find.Number, T.Find.bStays ? TEXT(" stays") : TEXT(""), T.Body.IsValid() ? TEXT("") : TEXT(" WITHOUT A MODEL"));
	}
	return R;
}

#undef LOCTEXT_NAMESPACE
