#include "DHWardrobe.h"

#include "DHAvocet.h"
#include "DHCatalogue.h"
#include "DHProgress.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/SkeletalMesh.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"

#define LOCTEXT_NAMESPACE "DHWardrobe"

DEFINE_LOG_CATEGORY_STATIC(LogDHWardrobe, Log, All);

/** Marks the components DressFigure made. */
static const FName DHWearTag(TEXT("DHWear"));

// ---------------------------------------------------------------------------------------------- the book
FName FDHGarmentDef::SeatOf(EDHWearSlot Of)
{
	static const FName Names[] = {TEXT("Head"), TEXT("Upper"), TEXT("Lower"), TEXT("Feet"), TEXT("Hands"), TEXT("Accessory"), TEXT("Outer")};
	static_assert(UE_ARRAY_COUNT(Names) == int32(EDHWearSlot::Num));
	return Of < EDHWearSlot::Num ? Names[int32(Of)] : NAME_None;
}

static bool GDHBookRead = false;

const FDHClothingBook& FDHClothingBook::Get()
{
	static FDHClothingBook B;
	if (!GDHBookRead)
	{
		GDHBookRead = true;
		B = FDHClothingBook();
		FDHCatalogue::Read(TEXT("clothing.json"), StaticStruct(), &B);
		for (FDHGarmentDef& G : B.Garments)
		{
			if (G.Tints.IsEmpty())
			{
				G.Tints.AddDefaulted();
			}
			if ((G.Slot == EDHWearSlot::Accessory) == G.Place.IsNone())
			{
				UE_LOG(LogDHWardrobe, Error, TEXT("%s: accessories have a place, everything else has none"), *G.Id.ToString());
			}
			if (!G.Collection.IsNone() && !B.Collection(G.Collection))
			{
				UE_LOG(LogDHWardrobe, Error, TEXT("%s belongs to the collection %s, which is not there"), *G.Id.ToString(), *G.Collection.ToString());
			}
		}
	}
	return B;
}

// ---------------------------------------------------------------------------------------------- what she has
void UDHWardrobe::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	Book = Collection.InitializeDependency<UDHSaveSubsystem>();
	GDHBookRead = false;                     // the book may have been written again since the last game in this editor
	Tidy();
	Book->OnNewGame.AddWeakLambda(this, [this]
	{
		Trial = NAME_None;
		Tidy();
		Changed(false);
	});
}

UDHWardrobe* UDHWardrobe::Get(const UObject* Context)
{
	return UDHSaveSubsystem::Of<UDHWardrobe>(Context);
}

FDHWardrobeRecord& UDHWardrobe::Page() const
{
	return Book->Data().Player.Wardrobe;
}

void UDHWardrobe::Tidy()
{
	FDHWardrobeRecord& P = Page();
	const FDHClothingBook& B = FDHClothingBook::Get();
	for (auto It = P.Worn.CreateIterator(); It; ++It)
	{
		const FDHGarmentDef* G = B.Find(It->Value);
		if (!G || G->Seat() != It->Key)
		{
			It.RemoveCurrent();
		}
	}
	for (const FDHGarmentDef& G : B.Garments)
	{
		if (!G.bStart)
		{
			continue;
		}
		P.Owned.AddUnique(G.Id);
		// she begins in all of it; later only what nobody can go without is put back
		const bool bNeeded = G.Slot == EDHWearSlot::Upper || G.Slot == EDHWearSlot::Lower || G.Slot == EDHWearSlot::Feet;
		if ((!P.bDressed || bNeeded) && !P.Worn.Contains(G.Seat()))
		{
			P.Worn.Add(G.Seat(), G.Id);
		}
	}
	P.bDressed = !B.Garments.IsEmpty();
	P.Outfits.SetNum(OutfitCount);
}

bool UDHWardrobe::Owns(FName Garment) const
{
	return Page().Owned.Contains(Garment);
}

TArray<FName> UDHWardrobe::GetOwned() const
{
	return Page().Owned;
}

bool UDHWardrobe::Give(FName Garment)
{
	if (!FDHClothingBook::Get().Find(Garment) || Owns(Garment))
	{
		return false;
	}
	Page().Owned.Add(Garment);
	Changed(true);
	return true;
}

// ---------------------------------------------------------------------------------------------- what she wears
FName UDHWardrobe::Worn(EDHWearSlot Slot, FName Place) const
{
	return Page().Worn.FindRef(Place.IsNone() ? FDHGarmentDef::SeatOf(Slot) : Place);
}

bool UDHWardrobe::IsWorn(FName Garment) const
{
	const FDHGarmentDef* G = FDHClothingBook::Get().Find(Garment);
	return G && Page().Worn.FindRef(G->Seat()) == Garment;
}

TArray<FName> UDHWardrobe::WornAll() const
{
	TArray<FName> Out;
	Page().Worn.GenerateValueArray(Out);
	return Out;
}

int32 UDHWardrobe::TintOf(FName Garment) const
{
	const FDHGarmentDef* G = FDHClothingBook::Get().Find(Garment);
	return G ? FMath::Clamp(Page().Tints.FindRef(Garment), 0, G->Tints.Num() - 1) : 0;
}

FText UDHWardrobe::WhyNotWear(FName Garment) const
{
	if (!FDHClothingBook::Get().Find(Garment))
	{
		return LOCTEXT("NoSuch", "There is no such thing.");
	}
	return Owns(Garment) ? FText::GetEmpty() : LOCTEXT("NotOwned", "You do not own this.");
}

FText UDHWardrobe::WhyNotTakeOff(FName Garment) const
{
	const FDHGarmentDef* G = FDHClothingBook::Get().Find(Garment);
	if (!G || !IsWorn(Garment))
	{
		return LOCTEXT("NotWorn", "You are not wearing this.");
	}
	switch (G->Slot)
	{
	case EDHWearSlot::Upper: return LOCTEXT("KeepUpper", "Put on another top instead.");
	case EDHWearSlot::Lower: return LOCTEXT("KeepLower", "Put on other trousers or a skirt instead.");
	case EDHWearSlot::Feet: return LOCTEXT("KeepFeet", "The sand is hot. Put on other shoes instead.");
	default: return FText::GetEmpty();
	}
}

bool UDHWardrobe::Wear(FName Garment, int32 Tint)
{
	if (!WhyNotWear(Garment).IsEmpty())
	{
		return false;
	}
	const FDHGarmentDef* G = FDHClothingBook::Get().Find(Garment);
	if (G->Tints.IsValidIndex(Tint))
	{
		Page().Tints.Add(Garment, Tint);
	}
	Page().Worn.Add(G->Seat(), Garment);
	Trial = NAME_None;
	Changed(true);
	return true;
}

bool UDHWardrobe::TakeOff(FName Garment)
{
	if (!WhyNotTakeOff(Garment).IsEmpty())
	{
		return false;
	}
	Page().Worn.Remove(FDHClothingBook::Get().Find(Garment)->Seat());
	Trial = NAME_None;
	Changed(true);
	return true;
}

bool UDHWardrobe::Dye(FName Garment, int32 Tint)
{
	const FDHGarmentDef* G = FDHClothingBook::Get().Find(Garment);
	if (!G || !Owns(Garment) || !G->Tints.IsValidIndex(Tint))
	{
		return false;
	}
	Page().Tints.Add(Garment, Tint);
	Changed(true);
	return true;
}

bool UDHWardrobe::Try(FName Garment, int32 Tint)
{
	const FDHGarmentDef* G = FDHClothingBook::Get().Find(Garment);
	if (!G)
	{
		return false;
	}
	Trial = Garment;
	TrialTint = FMath::Clamp(Tint, 0, G->Tints.Num() - 1);
	Changed(false);
	return true;
}

void UDHWardrobe::EndTry()
{
	if (!Trial.IsNone())
	{
		Trial = NAME_None;
		Changed(false);
	}
}

// ---------------------------------------------------------------------------------------------- outfits
bool UDHWardrobe::HasOutfit(int32 Number) const
{
	return Page().Outfits.IsValidIndex(Number) && !Page().Outfits[Number].Worn.IsEmpty();
}

TArray<FName> UDHWardrobe::OutfitOf(int32 Number) const
{
	TArray<FName> Out;
	if (HasOutfit(Number))
	{
		Page().Outfits[Number].Worn.GenerateKeyArray(Out);
	}
	return Out;
}

void UDHWardrobe::SaveOutfit(int32 Number)
{
	if (Page().Outfits.IsValidIndex(Number))
	{
		TMap<FName, int32>& O = Page().Outfits[Number].Worn;
		O.Reset();
		for (const TPair<FName, FName>& W : Page().Worn)
		{
			O.Add(W.Value, TintOf(W.Value));
		}
		Changed(true);
	}
}

bool UDHWardrobe::WearOutfit(int32 Number)
{
	if (!HasOutfit(Number))
	{
		return false;
	}
	FDHWardrobeRecord& P = Page();
	P.Worn.Reset();
	for (const TPair<FName, int32>& W : P.Outfits[Number].Worn)
	{
		const FDHGarmentDef* G = FDHClothingBook::Get().Find(W.Key);
		if (G && Owns(W.Key))
		{
			P.Worn.Add(G->Seat(), W.Key);
			P.Tints.Add(W.Key, W.Value);
		}
	}
	Trial = NAME_None;
	Tidy();
	Changed(true);
	return true;
}

void UDHWardrobe::ClearOutfit(int32 Number)
{
	if (HasOutfit(Number))
	{
		Page().Outfits[Number].Worn.Reset();
		Changed(true);
	}
}

// ---------------------------------------------------------------------------------------------- the dressing
void UDHWardrobe::Changed(bool bWrite)
{
	if (bWrite)
	{
		Book->Touch();
	}
	Refresh();
	OnChanged.Broadcast();
}

TMap<FName, int32> UDHWardrobe::Look() const
{
	TMap<FName, int32> Out;
	const FDHGarmentDef* T = FDHClothingBook::Get().Find(Trial);
	for (const TPair<FName, FName>& W : Page().Worn)
	{
		if (!T || T->Seat() != W.Key)
		{
			Out.Add(W.Value, TintOf(W.Value));
		}
	}
	if (T)
	{
		Out.Add(Trial, TrialTint);
	}
	return Out;
}

void UDHWardrobe::Follow(USkeletalMeshComponent* Body)
{
	if (Body)
	{
		Bodies.AddUnique(Body);
		DressFigure(Body, Look());
		SetWatch(Cast<ADHAvocet>(Body->GetOwner()), Look());
	}
}

void UDHWardrobe::Unfollow(USkeletalMeshComponent* Body)
{
	if (Bodies.Remove(Body) > 0)
	{
		Undress(Body);
	}
}

void UDHWardrobe::Refresh()
{
	Bodies.RemoveAll([](const TWeakObjectPtr<USkeletalMeshComponent>& B) { return !B.IsValid(); });
	const TMap<FName, int32> L = Look();
	for (const TWeakObjectPtr<USkeletalMeshComponent>& B : Bodies)
	{
		DressFigure(B.Get(), L);
		SetWatch(Cast<ADHAvocet>(B->GetOwner()), L);
	}
}

/** "MI_Avocet_Cloth_Sleeve" and "W_Dye_Sleeve" are both the part called Sleeve. */
static FName DHPartOf(const FSkeletalMaterial& M)
{
	FString Left, Right;
	const FString S = M.MaterialSlotName.ToString();
	return FName(*(S.Split(TEXT("_"), &Left, &Right, ESearchCase::CaseSensitive, ESearchDir::FromEnd) ? Right : S));
}

/** Shows or hides the parts of a mesh at every distance. Says whether anything of it is left to see. */
static bool DHShowParts(USkeletalMeshComponent* C, TFunctionRef<bool(FName)> Shown)
{
	const USkeletalMesh* M = C->GetSkeletalMeshAsset();
	bool bAny = false;
	for (int32 I = 0; M && I < M->GetMaterials().Num(); ++I)
	{
		const bool bShow = Shown(DHPartOf(M->GetMaterials()[I]));
		bAny |= bShow;
		for (int32 L = 0; L < M->GetLODNum(); ++L)
		{
			if (C->IsMaterialSectionShown(I, L) != bShow)
			{
				C->ShowMaterialSection(I, INDEX_NONE, bShow, L);
			}
		}
	}
	return bAny;
}

static void DHPaint(USkeletalMeshComponent* C, int32 Slot, UMaterialInterface* Base, const FDHTintDef& T, const FLinearColor* Key)
{
	UMaterialInstanceDynamic* D = Cast<UMaterialInstanceDynamic>(C->GetMaterial(Slot));
	if (!D || D->Parent != Base)
	{
		D = UMaterialInstanceDynamic::Create(Base, C);
		C->SetMaterial(Slot, D);
	}
	D->SetVectorParameterValue(TEXT("Main"), T.Colour);
	D->SetVectorParameterValue(TEXT("Second"), T.Second);
	D->SetVectorParameterValue(TEXT("Trim"), T.Trim);
	D->SetScalarParameterValue(TEXT("Weave"), T.Weave);
	D->SetScalarParameterValue(TEXT("Gloss"), T.Shine);
	if (Key)
	{
		D->SetVectorParameterValue(TEXT("Key"), *Key);
	}
}

void UDHWardrobe::DressFigure(USkeletalMeshComponent* Body, const TMap<FName, int32>& Garments)
{
	const USkeletalMesh* Skin = Body ? Body->GetSkeletalMeshAsset() : nullptr;
	AActor* Owner = Body ? Body->GetOwner() : nullptr;
	if (!Skin || !Owner)
	{
		return;
	}
	const FDHClothingBook& B = FDHClothingBook::Get();
	struct FOn
	{
		const FDHGarmentDef* G;
		int32 Tint;
		USkeletalMesh* Mesh;
	};
	TArray<FOn, TInlineAllocator<12>> On;
	for (const TPair<FName, int32>& W : Garments)
	{
		if (const FDHGarmentDef* G = B.Find(W.Key))
		{
			USkeletalMesh* M = G->Mesh.IsNull() ? nullptr : Cast<USkeletalMesh>(G->Mesh.TryLoad());
			if (!M && G->Own.IsEmpty())
			{
				// what cannot be seen must not hide what lies under it
				UE_LOG(LogDHWardrobe, Warning, TEXT("%s has no mesh"), *G->Id.ToString());
				continue;
			}
			On.Add({G, FMath::Clamp(W.Value, 0, G->Tints.Num() - 1), M});
		}
	}
	const auto IsCovered = [&On](FName Part, const FDHGarmentDef* Of)
	{
		return On.ContainsByPredicate([Part, Of](const FOn& O) { return O.G != Of && O.G->Covers.Contains(Part); });
	};
	// "StrapAlt" stands in for "Strap" while that is covered: a strap that lies on top of a thick coat, trouser legs that go into a boot
	const auto IsSeen = [&IsCovered](FName Part, const FDHGarmentDef* Of)
	{
		FString Name = Part.ToString();
		return !IsCovered(Part, Of) && (!Name.RemoveFromEnd(TEXT("Alt"), ESearchCase::CaseSensitive) || IsCovered(FName(*Name), Of));
	};

	// ---- what is part of herself
	DHShowParts(Body, [&](FName Part)
	{
		const FDHGarmentDef* Of = B.Garments.FindByPredicate([Part](const FDHGarmentDef& G) { return G.Own.Contains(Part); });
		return (!Of || On.ContainsByPredicate([Of](const FOn& O) { return O.G == Of; })) && IsSeen(Part, Of);
	});
	for (const FOn& O : On)
	{
		for (int32 I = 0; I < Skin->GetMaterials().Num() && !O.G->Own.IsEmpty(); ++I)
		{
			const FName Part = DHPartOf(Skin->GetMaterials()[I]);
			// only cloth is dyed; in the first colour it keeps the very paint it came with
			if (!O.G->Own.Contains(Part) || !Skin->GetMaterials()[I].MaterialSlotName.ToString().Contains(TEXT("_Cloth_")))
			{
				continue;
			}
			UMaterialInterface* Dyed = O.Tint > 0 ? LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/DragonsHeaven/Characters/Avocet/MI_DH_Avocet_ClothDyed.MI_DH_Avocet_ClothDyed")) : nullptr;
			if (Dyed)
			{
				DHPaint(Body, I, Dyed, O.G->Tints[O.Tint], &O.G->Key);
			}
			else
			{
				Body->SetMaterial(I, nullptr);
			}
		}
	}

	// ---- what hangs on her
	TArray<USkeletalMeshComponent*> Old;
	for (USceneComponent* C : Body->GetAttachChildren())
	{
		if (C && C->ComponentHasTag(DHWearTag))
		{
			Old.Add(CastChecked<USkeletalMeshComponent>(C));
		}
	}
	const auto Hang = [&](USkeletalMesh* M) -> USkeletalMeshComponent*
	{
		const int32 I = Old.IndexOfByPredicate([M](const USkeletalMeshComponent* C) { return C->GetSkeletalMeshAsset() == M; });
		if (I != INDEX_NONE)
		{
			USkeletalMeshComponent* C = Old[I];
			Old.RemoveAtSwap(I);
			return C;
		}
		USkeletalMeshComponent* C = NewObject<USkeletalMeshComponent>(Owner, NAME_None, RF_Transient);
		C->ComponentTags.Add(DHWearTag);
		C->SetupAttachment(Body);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetGenerateOverlapEvents(false);
		C->SetCanEverAffectNavigation(false);
		C->bUseAttachParentBound = true;
		C->bReceivesDecals = Body->bReceivesDecals;
		C->SetRenderCustomDepth(Body->bRenderCustomDepth);
		C->SetCustomDepthStencilValue(Body->CustomDepthStencilValue);
		C->SetLightingChannels(Body->LightingChannels.bChannel0, Body->LightingChannels.bChannel1, Body->LightingChannels.bChannel2);
		C->SetSkeletalMeshAsset(M);
		C->SetLeaderPoseComponent(Body);
		C->RegisterComponent();
		return C;
	};
	for (const FOn& O : On)
	{
		if (!O.Mesh)
		{
			continue;
		}
		USkeletalMeshComponent* C = Hang(O.Mesh);
		const bool bSeen = DHShowParts(C, [&](FName Part) { return IsSeen(Part, O.G); });
		C->SetVisibility(bSeen && Body->GetVisibleFlag());
		for (int32 I = 0; I < O.Mesh->GetMaterials().Num(); ++I)
		{
			if (O.Mesh->GetMaterials()[I].MaterialSlotName.ToString().StartsWith(TEXT("W_Dye")))
			{
				DHPaint(C, I, O.Mesh->GetMaterials()[I].MaterialInterface, O.G->Tints[O.Tint], nullptr);
			}
		}
	}
	if (USkeletalMesh* Bare = Cast<USkeletalMesh>(B.Skin.TryLoad()))
	{
		const bool bBare = Bare->GetMaterials().ContainsByPredicate([&](const FSkeletalMaterial& M) { return IsSeen(DHPartOf(M), nullptr); });
		if (bBare)
		{
			USkeletalMeshComponent* C = Hang(Bare);
			DHShowParts(C, [&](FName Part) { return IsSeen(Part, nullptr); });
			C->SetVisibility(Body->GetVisibleFlag());
		}
	}
	for (USkeletalMeshComponent* C : Old)
	{
		C->DestroyComponent();
	}
}

void UDHWardrobe::Undress(USkeletalMeshComponent* Body)
{
	if (!Body)
	{
		return;
	}
	const TArray<USceneComponent*> Hung = Body->GetAttachChildren();
	for (USceneComponent* C : Hung)
	{
		if (C && C->ComponentHasTag(DHWearTag))
		{
			C->DestroyComponent();
		}
	}
	DHShowParts(Body, [](FName) { return true; });
	const USkeletalMesh* M = Body->GetSkeletalMeshAsset();
	for (int32 I = 0; M && I < M->GetMaterials().Num(); ++I)
	{
		if (M->GetMaterials()[I].MaterialSlotName.ToString().Contains(TEXT("_Cloth_")))
		{
			Body->SetMaterial(I, nullptr);
		}
	}
}

void UDHWardrobe::SetWatch(ADHAvocet* Her, const TMap<FName, int32>& Garments)
{
	if (!Her || !Her->Watch || !Her->GetMesh())
	{
		return;
	}
	const FDHClothingBook& B = FDHClothingBook::Get();
	float Wrist = B.BareWrist;
	for (const TPair<FName, int32>& W : Garments)
	{
		const FDHGarmentDef* G = B.Find(W.Key);
		Wrist = FMath::Max(Wrist, G ? G->Wrist : 0.f);
	}
	Her->SeatWatch(Wrist / FMath::Max(B.WatchWrist, 0.1f));
}

FString UDHWardrobe::Report(USkeletalMeshComponent* Body)
{
	FString Out;
	const auto Tell = [&Out](USkeletalMeshComponent* C)
	{
		const USkeletalMesh* M = C->GetSkeletalMeshAsset();
		Out += FString::Printf(TEXT("%s%s:"), Out.IsEmpty() ? TEXT("") : TEXT("; "), M ? *M->GetName() : TEXT("nothing"));
		for (int32 I = 0; M && I < M->GetMaterials().Num(); ++I)
		{
			if (C->IsMaterialSectionShown(I, 0))
			{
				Out += TEXT(" ") + DHPartOf(M->GetMaterials()[I]).ToString();
			}
		}
	};
	if (Body)
	{
		Tell(Body);
		for (USceneComponent* C : Body->GetAttachChildren())
		{
			if (C && C->ComponentHasTag(DHWearTag))
			{
				Tell(CastChecked<USkeletalMeshComponent>(C));
			}
		}
	}
	return Out;
}

// ---------------------------------------------------------------------------------------------- for tests
static FAutoConsoleCommandWithWorldAndArgs GDHWear(TEXT("dh.Wear"), TEXT("dh.Wear <garment> [colour]: gives her a garment and puts it on; dh.Wear off <garment>; dh.Wear all: gives her everything"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& A, UWorld* W)
	{
		UDHWardrobe* D = UDHWardrobe::Get(W);
		if (!D || A.IsEmpty())
		{
			return;
		}
		if (A[0] == TEXT("all"))
		{
			for (const FDHGarmentDef& G : FDHClothingBook::Get().Garments)
			{
				D->Give(G.Id);
			}
		}
		else if (A[0] == TEXT("off") && A.Num() > 1)
		{
			D->TakeOff(FName(*A[1]));
		}
		else
		{
			D->Give(FName(*A[0]));
			D->Wear(FName(*A[0]), A.Num() > 1 ? FCString::Atoi(*A[1]) : -1);
		}
	}));

#undef LOCTEXT_NAMESPACE
