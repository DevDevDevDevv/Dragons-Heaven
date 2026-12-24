#include "DHMissions.h"

#include "Camera/PlayerCameraManager.h"
#include "CanvasItem.h"
#include "DHAirshipMission.h"
#include "DHAvocet.h"
#include "DHBlast.h"
#include "DHCityCell.h"
#include "DHCityData.h"
#include "DHCombatDraw.h"
#include "DHCrowdSubsystem.h"
#include "DHFurnish.h"
#include "DHHoverVehicle.h"
#include "DHKeys.h"
#include "DHMapSubsystem.h"
#include "DHMech.h"
#include "DHMechSubsystem.h"
#include "DHRestComponent.h"
#include "DHShipPlan.h"
#include "DHSky.h"
#include "DHShipScene.h"
#include "DHSleep.h"
#include "DHState.h"
#include "DHStory.h"
#include "DHTitleSubsystem.h"
#include "DHVitalsComponent.h"
#include "DHWatchSubsystem.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "SDHGuild.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

DEFINE_LOG_CATEGORY_STATIC(LogDHMissions, Log, All);

#define LOCTEXT_NAMESPACE "DHMissions"

// ---------------------------------------------------------------------------------------------- the book
const FDHMissionBook& FDHMissionBook::Get()
{
	static FDHMissionBook B;
	static bool bRead = false;
	if (bRead)
	{
		return B;
	}
	bRead = true;
	const TCHAR* File = TEXT("missions.json");
	FDHCatalogue::Read(File, StaticStruct(), &B);
	FString Text;
	TSharedPtr<FJsonObject> Json;
	const TArray<TSharedPtr<FJsonValue>>* Rows = nullptr;
	if (FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("DragonsHeaven/Data") / File)) && FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Json) && Json.IsValid() && Json->TryGetArrayField(TEXT("stages"), Rows))
	{
		for (const TSharedPtr<FJsonValue>& V : *Rows)
		{
			TArray<FDHPiece>& Out = B.Sets.Add(*V->AsObject()->GetStringField(TEXT("id")));
			for (const TSharedPtr<FJsonValue>& P : V->AsObject()->GetArrayField(TEXT("pieces")))
			{
				const TArray<TSharedPtr<FJsonValue>>& R = P->AsArray();
				Out.Add({R[0]->AsString(), FVector2D(R[1]->AsNumber(), R[2]->AsNumber()), float(R[3]->AsNumber())});
			}
		}
	}
	const FDHFactionBook& Who = FDHFactionBook::Get();
	for (const FDHMissionDef& M : B.Missions)
	{
		const auto Known = [&](FName G) { UE_CLOG(!G.IsNone() && !Who.Group(G), LogDHMissions, Error, TEXT("%s wants the group %s, which is not there"), *M.Id.ToString(), *G.ToString()); };
		UE_CLOG(!M.Camp.IsNone() && !Who.Camp(M.Camp), LogDHMissions, Error, TEXT("%s wants the camp %s, which is not there"), *M.Id.ToString(), *M.Camp.ToString());
		for (const FName N : M.Needs)
		{
			UE_CLOG(!B.Mission(N), LogDHMissions, Error, TEXT("%s waits for %s, which is not there"), *M.Id.ToString(), *N.ToString());
		}
		for (const FDHStepDef& S : M.Steps)
		{
			Known(S.Group);
			for (const FName G : S.Waves)
			{
				Known(G);
			}
		}
	}
	return B;
}

FText FDHMissionBook::CategoryName(FName Id) const
{
	const FDHCategoryDef* C = Categories.FindByPredicate([Id](const FDHCategoryDef& D) { return D.Id == Id; });
	return C ? C->Name : FText::FromName(Id);
}

// ---------------------------------------------------------------------------------------------- life cycle
UDHMissionSubsystem* UDHMissionSubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHMissionSubsystem>() : nullptr;
}

void UDHMissionSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	HudHandle = AHUD::OnHUDPostRender.AddUObject(this, &UDHMissionSubsystem::OnHud);
	FelledHandle = FDHFeats::OnFelled().AddUObject(this, &UDHMissionSubsystem::Died);
	if (UDHEncounterSubsystem* E = UDHEncounterSubsystem::Get(this))
	{
		SiteHandle = E->OnCleared.AddUObject(this, &UDHMissionSubsystem::SiteCleared);
	}
	if (UDHSaveSubsystem* S = UDHSaveSubsystem::Of<UDHSaveSubsystem>(this))
	{
		NewHandle = S->OnNewGame.AddWeakLambda(this, [this] { Clean(); bLive = false; });
	}
	if (UDHStorySubsystem* S = UDHStorySubsystem::Get(this))
	{
		S->OnEnd.AddUObject(this, &UDHMissionSubsystem::StoryOver);
		S->OnState.AddWeakLambda(this, [this](FName, FName) { StepAt = GetWorld()->GetTimeSeconds(); });
	}
}

void UDHMissionSubsystem::Deinitialize()
{
	AHUD::OnHUDPostRender.Remove(HudHandle);
	FDHFeats::OnFelled().Remove(FelledHandle);
	if (UDHEncounterSubsystem* E = UDHEncounterSubsystem::Get(this))
	{
		E->OnCleared.Remove(SiteHandle);
	}
	if (UDHSaveSubsystem* S = UDHSaveSubsystem::Of<UDHSaveSubsystem>(this))
	{
		S->OnNewGame.Remove(NewHandle);
	}
	Super::Deinitialize();
}

const FDHMissionRecord& UDHMissionSubsystem::Record() const
{
	static const FDHMissionRecord None;
	const UDHWorldProgress* W = UDHWorldProgress::Get(this);
	return W ? W->Now().Mission : None;
}

const FDHMissionDef* UDHMissionSubsystem::Active() const
{
	const FName Id = Record().Id;
	return Id.IsNone() ? nullptr : FDHMissionBook::Get().Mission(Id);
}

const FDHStepDef* UDHMissionSubsystem::Step() const
{
	const FDHMissionDef* D = Active();
	return D && D->Steps.IsValidIndex(Record().Step) ? &D->Steps[Record().Step] : nullptr;
}

// ---------------------------------------------------------------------------------------------- the board
bool UDHMissionSubsystem::MayHave(const FDHMissionDef& D) const
{
	const UDHWorldProgress* W = UDHWorldProgress::Get(this);
	for (const FName N : D.Needs)
	{
		if (!W->Now().Missions.Contains(N))
		{
			return false;
		}
	}
	// a story is told once
	return D.Story.IsNone() || !W->Now().Missions.Contains(D.Id);
}

int32 UDHMissionSubsystem::Withheld() const
{
	int32 N = 0;
	for (const FDHMissionDef& D : FDHMissionBook::Get().Missions)
	{
		N += MayHave(D) ? 0 : 1;
	}
	return N;
}

bool UDHMissionSubsystem::Choose(const FDHMissionDef& D, int32 Seed, FDHMissionRecord& Out) const
{
	const UDHMapSubsystem* Map = UDHMapSubsystem::Get(GetWorld());
	const UDHEncounterSubsystem* Wild = UDHEncounterSubsystem::Get(this);
	const UDHCityData* City = Map ? Map->GetCity() : nullptr;
	if (!City || !Wild)
	{
		return false;
	}
	FRandomStream Dice(HashCombine(GetTypeHash(D.Id.ToString()), Seed));
	Out = FDHMissionRecord();
	Out.Id = D.Id;
	Out.Seed = Dice.RandRange(1, MAX_int32 - 1);
	Out.Yaw = Dice.FRandRange(-180.f, 180.f);
	if (!D.Story.IsNone())
	{
		// a story has a place of its own
		Out.At = FVector2D(FDHShipPlan::Get().StationAt);
		Out.Place = LOCTEXT("AirshipStation", "Imperial airship station");
		return FDHShipPlan::Get().IsThere();
	}
	if (D.Place == TEXT("Street"))
	{
		// before a shop or on a square, not among soldiers and not where a gang already sits
		for (int32 I = 0; I < 200; ++I)
		{
			const FDHCityPlace& P = City->Places[Dice.RandHelper(City->Places.Num())];
			const bool bGuild = City->Mark(TEXT("guild_desk")) && FVector2D::Distance(P.At, FVector2D(City->Mark(TEXT("guild_desk"))->At)) < 9000.0;
			bool bTheirs = false;
			for (const FDHHoldDef& H : FDHFactionBook::Get().Holds)
			{
				bTheirs |= FVector2D::Distance(P.At, City->Center + H.At * 100.0) < 6000.0;
			}
			double Z;
			if (bGuild || bTheirs || (P.Kind != EDHPlace::Shop && P.Kind != EDHPlace::Square && P.Kind != EDHPlace::Inn) || !City->Ground(P.At.X, P.At.Y, Z))
			{
				continue;
			}
			// the middle of a square is a fountain more often than not: they hang about before the nearest counter, or else on the nearest way
			Out.At = P.At;
			double Best = FMath::Square(7000.0);
			for (const FDHCitySpot& Spot : City->Spots)
			{
				const double Far = FVector2D::DistSquared(FVector2D(Spot.At), P.At);
				if (Spot.Kind == EDHSpot::Buy && Spot.Node >= 0 && Far < Best)
				{
					Best = Far;
					Out.At = FVector2D(Spot.At);
				}
			}
			if (Best >= FMath::Square(7000.0))
			{
				Best = MAX_dbl;
				for (const FVector& Node : City->Nodes)
				{
					const double Far = FVector2D::DistSquared(FVector2D(Node), P.At);
					if (Far < Best)
					{
						Best = Far;
						Out.At = FVector2D(Node);
					}
				}
			}
			Out.Place = P.Name;
			return true;
		}
		return false;
	}
	if (D.Place == TEXT("Hold"))
	{
		TArray<const FDHHoldDef*> Some;
		for (const FDHHoldDef& H : FDHFactionBook::Get().Holds)
		{
			const TSharedPtr<FDHSite> S = Wild->Find(H.Id);
			if (H.Tier == D.Tier && S && !S->bCleared)
			{
				Some.Add(&H);
			}
		}
		if (Some.IsEmpty())
		{
			return false;		// they have all been driven out for now
		}
		const FDHHoldDef* H = Some[Dice.RandHelper(Some.Num())];
		Out.Site = H->Id;
		Out.At = City->Center + H->At * 100.0;
		Out.Place = H->Name;
		return true;
	}
	if (D.Place == TEXT("Camp"))
	{
		const FDHCampDef* C = FDHFactionBook::Get().Camp(D.Camp);
		Out.Place = C ? C->Name : FText::GetEmpty();
		// one that is out there already, if there is one at the right distance
		for (const TSharedPtr<FDHSite>& S : Wild->GetSites())
		{
			const double Far = FVector2D::Distance(S->At, City->Center) / 100.0;
			if (S->Camp == C && !S->bCleared && !S->bHopeless && !S->bMission && Far > D.Near * 0.9 && Far < D.Far * 1.1)
			{
				Out.Site = S->Id;
				Out.At = S->At;
				Out.Yaw = S->Yaw;
				return C != nullptr;
			}
		}
		Out.Site = *FString::Printf(TEXT("Work_%s_%d"), *D.Id.ToString(), Seed);
		Out.At = Wild->OpenDesert(Dice, D.Near, D.Far);
		return C != nullptr;
	}
	Out.At = Wild->OpenDesert(Dice, D.Near, D.Far);
	return true;
}

TArray<FDHOffer> UDHMissionSubsystem::Offers() const
{
	TArray<FDHOffer> Out;
	const UDHWorldProgress* W = UDHWorldProgress::Get(this);
	if (!W)
	{
		return Out;
	}
	const FDHMissionBook& B = FDHMissionBook::Get();
	const int32 Seed = W->Now().Board;
	FRandomStream Dice(Seed * 977 + 13);
	struct FCard { const FDHMissionDef* Def; float Weight; };
	TArray<FCard> Cards;
	for (const FDHMissionDef& D : B.Missions)
	{
		if (MayHave(D))
		{
			// what has not been done yet hangs on top, and the harder of it first
			const int32 Done = W->Now().Missions.FindRef(D.Id);
			Cards.Add({&D, (D.Story.IsNone() ? 0.f : 100.f) + (Done ? 0.f : 10.f) + D.Level * 0.4f + Dice.FRand() * 2.f - Done * 0.3f});
		}
	}
	Cards.Sort([](const FCard& X, const FCard& Y) { return X.Weight > Y.Weight; });
	TMap<FName, int32> Of;
	for (int32 Pass = 0; Pass < 2; ++Pass)
	{
		for (const FCard& C : Cards)
		{
			if (Out.Num() >= B.Board || Out.ContainsByPredicate([&C](const FDHOffer& O) { return O.Def == C.Def; }) || (Pass == 0 && Of.FindRef(C.Def->Category) >= 1))
			{
				continue;
			}
			FDHOffer O;
			O.Def = C.Def;
			if (Choose(*C.Def, Seed, O.As))
			{
				++Of.FindOrAdd(C.Def->Category);
				Out.Add(O);
			}
		}
	}
	Out.Sort([](const FDHOffer& X, const FDHOffer& Y) { return X.Def->Story.IsNone() != Y.Def->Story.IsNone() ? !X.Def->Story.IsNone() : X.Def->Level != Y.Def->Level ? X.Def->Level < Y.Def->Level : X.Def->Id.LexicalLess(Y.Def->Id); });
	return Out;
}

FText UDHMissionSubsystem::Lacks(const FDHMissionDef& D) const
{
	const UDHWorldProgress* W = UDHWorldProgress::Get(this);
	const UDHPlayerProgress* Her = UDHPlayerProgress::Get(this);
	const UDHMechProgress* Machines = UDHMechProgress::Get(this);
	if (!W || !Her || !Machines)
	{
		return FText::GetEmpty();
	}
	TArray<FText> Out;
	if (Her->GetLevel() < D.AskLevel)
	{
		Out.Add(FText::Format(LOCTEXT("AskLevel", "level {0} (you are {1})"), D.AskLevel, Her->GetLevel()));
	}
	if (W->Now().Standing.FindRef(TEXT("Guild")) < D.AskKnown)
	{
		int32 Next = 0;
		Out.Add(FText::Format(LOCTEXT("AskKnown", "the rank \"{0}\""), Rank(D.AskKnown, Next)));
	}
	int32 Raised = 0;
	for (const TPair<FName, int32>& P : Machines->Now().Parts)
	{
		Raised += P.Value;
	}
	if (Raised < D.AskRaised)
	{
		Out.Add(FText::Format(LOCTEXT("AskRaised", "{0} upgrades on your machines (you have {1})"), D.AskRaised, Raised));
	}
	return FText::Join(INVTEXT(", "), Out);
}

FText UDHMissionSubsystem::Rank(int32 Standing, int32& Next)
{
	static const TPair<int32, FText> Ranks[] = {{0, LOCTEXT("R0", "A new face")}, {5, LOCTEXT("R1", "Known at the desk")}, {14, LOCTEXT("R2", "Trusted hunter")}, {30, LOCTEXT("R3", "Hunter of the first table")}, {60, LOCTEXT("R4", "Name on the wall")}};
	FText Now = Ranks[0].Value;
	Next = 0;
	for (const TPair<int32, FText>& R : Ranks)
	{
		if (Standing >= R.Key)
		{
			Now = R.Value;
		}
		else
		{
			Next = R.Key;
			break;
		}
	}
	return Now;
}

FText UDHMissionSubsystem::StepText(const FDHMissionDef& Def, int32 Step, const FText& Place) const
{
	if (!Def.Story.IsNone())
	{
		// a story has no steps of its own: where it stands is what there is to say
		const UDHStorySubsystem* Tale = UDHStorySubsystem::Get(this);
		const FDHStoryState* Row = Tale && Tale->Story() == Def.Story ? Tale->Row() : nullptr;
		return Row ? Row->Text : FText::GetEmpty();
	}
	FFormatNamedArguments A;
	A.Add(TEXT("place"), Place);
	return Def.Steps.IsValidIndex(Step) ? FText::Format(Def.Steps[Step].Text, A) : FText::GetEmpty();
}

bool UDHMissionSubsystem::TakeOn(const FDHOffer& Offer)
{
	UDHWorldProgress* W = UDHWorldProgress::Get(this);
	if (!W || !Offer.Def || Active())
	{
		return false;
	}
	W->Edit().Mission = Offer.As;
	W->Changed();
	Whole = 0.f;
	Resume();
	UDHSaveSubsystem::Tell(this, FText::Format(LOCTEXT("Taken", "{0}: taken on"), Offer.Def->Name));
	return true;
}

bool UDHMissionSubsystem::Take(FName Id)
{
	const FDHMissionDef* D = FDHMissionBook::Get().Mission(Id);
	FDHOffer O;
	O.Def = D;
	return D && Choose(*D, UDHWorldProgress::Get(this)->Now().Board, O.As) && TakeOn(O);
}

FText UDHMissionSubsystem::WhyNotStart() const
{
	const UWorld* W = GetWorld();
	const UDHMapSubsystem* Map = UDHMapSubsystem::Get(W);
	const UDHStorySubsystem* Tale = UDHStorySubsystem::Get(this);
	const UDHSleepSubsystem* Sleep = UDHSleepSubsystem::Get(this);
	const UDHFurnishSubsystem* Furnish = UDHFurnishSubsystem::Get(this);
	const APlayerController* PC = W ? W->GetFirstPlayerController() : nullptr;
	const UDHVitalsComponent* V = PC && PC->GetPawn() ? UDHVitalsComponent::Of(PC->GetPawn()) : nullptr;
	if (!Map || !Map->GetCity() || !Tale || !UDHWorldProgress::Get(this) || !PC || !PC->GetPawn())
	{
		return LOCTEXT("NoWorld", "Not in this place.");
	}
	if (V && !V->IsAlive())
	{
		return LOCTEXT("Fallen", "Not before she is on her feet again.");
	}
	if (Tale->IsScene() || Tale->IsRestoring() || UDHShipScene::IsPlaying(W))
	{
		return LOCTEXT("InScene", "Not in the middle of a scene.");
	}
	if (Sleep && Sleep->IsAsleep())
	{
		return LOCTEXT("Asleep", "Not while she sleeps.");
	}
	if (Furnish && Furnish->IsUp())
	{
		return LOCTEXT("Furnishing", "Not while furnishing.");
	}
	return FText::GetEmpty();
}

bool UDHMissionSubsystem::StartAt(FName Id, FName State)
{
	const FDHMissionDef* D = FDHMissionBook::Get().Mission(Id);
	const FDHStoryDef* Plot = D ? FDHStoryBook::Get().Story(D->Story) : nullptr;
	if (!Plot || (!State.IsNone() && Plot->Find(State) == INDEX_NONE) || !WhyNotStart().IsEmpty())
	{
		return false;
	}
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!FDHState::OnFoot(this))
	{
		if (ADHMech* M = Cast<ADHMech>(PC->GetPawn()))
		{
			M->Leave();
		}
		else if (UDHMechSubsystem* W = GetWorld()->GetSubsystem<UDHMechSubsystem>())
		{
			W->ClimbOut();
		}
		if (ADHHoverVehicle* V = Cast<ADHHoverVehicle>(PC->GetPawn()))
		{
			V->Leave();
		}
	}
	ADHAvocet* Her = FDHState::OnFoot(this);
	if (!Her)
	{
		return false;
	}
	if (Her->Rest)
	{
		Her->Rest->Rise(true);
	}
	UDHStorySubsystem* Tale = UDHStorySubsystem::Get(this);
	{
		TGuardValue<bool> Room(bMakesRoom, true);
		if (Active())
		{
			GiveUp();
		}
		if (!Tale->Story().IsNone())
		{
			Tale->Abandon();		// one that was begun without a paper
		}
	}
	if (!Take(Id) || Active() != D || !Tale->IsLive())
	{
		return false;
	}
	const bool bMiddle = !State.IsNone() && Plot->Find(State) > 0;
	if (bMiddle && PC->PlayerCameraManager)
	{
		PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, 3.5f, FLinearColor::Black, false, false);		// the rooms around her are put up meanwhile
	}
	const bool bDone = !bMiddle || Tale->StartAt(State);
	UE_LOG(LogDHMissions, Log, TEXT("%s begun at %s: %s"), *Id.ToString(), *State.ToString(), bDone ? TEXT("yes") : TEXT("no"));
	return bDone;
}

// ---------------------------------------------------------------------------------------------- setting it up
void UDHMissionSubsystem::Resume()
{
	const FDHMissionDef* D = Active();
	UDHEncounterSubsystem* Wild = UDHEncounterSubsystem::Get(this);
	const UDHMapSubsystem* Map = UDHMapSubsystem::Get(GetWorld());
	if (!D || !Wild || !Map || !Map->GetCity())
	{
		return;
	}
	Clean();
	bLive = true;
	if (!D->Story.IsNone())
	{
		// out of the save the story takes itself up again
		UDHStorySubsystem* S = UDHStorySubsystem::Get(this);
		if (S && S->Story().IsNone() && !S->Begin(D->Story))
		{
			Fail(LOCTEXT("NoStory", "There is nothing more to be done about it."));
			return;
		}
		if (UDHMapSubsystem* M = UDHMapSubsystem::Get(GetWorld()))
		{
			M->SetGoal(Record().At, Record().Place);
		}
		return;
	}
	const FDHMissionRecord& R = Record();
	bCity = Map->InCity(R.At);
	if (D->Place == TEXT("Camp"))
	{
		TSharedPtr<FDHSite> S = Wild->Find(R.Site);
		if (!S || S->bHopeless)
		{
			S = Wild->Raise(R.Site, D->Camp, R.At, R.Yaw);
		}
		if (S)
		{
			S->bMission = true;
		}
	}
	else if (D->Place == TEXT("Hold"))
	{
		if (const TSharedPtr<FDHSite> S = Wild->Find(R.Site))
		{
			S->bMission = S->bFound = true;
		}
	}
	Begin();
}

/** Takes away everything of the last one that the player cannot see, and lets go of the rest. */
void UDHMissionSubsystem::Clean()
{
	if (UDHForceSubsystem* F = UDHForceSubsystem::Get(this))
	{
		for (const int32 Id : Forces)
		{
			F->Dismiss(Id);
		}
	}
	Forces.Reset();
	for (const TWeakObjectPtr<ADHCityCell>& C : Stage)
	{
		Old.Add(C);
	}
	Stage.Reset();
	Things.Reset();
	bGrounded = bStaged = false;
	Wave = 0;
	Alarm = Away = Clock = 0.f;
}

int32 UDHMissionSubsystem::Place(FName Group, const FVector& At, bool bHunts, bool bPatrols)
{
	FDHForceOrder O;
	O.At = At;
	O.Yaw = Record().Yaw;
	O.bHunts = bHunts;
	O.bCity = bCity;
	O.Range = bCity ? 13000.f : 40000.f;
	O.Beat = bCity ? 250.f : 700.f;
	O.Leash = bCity ? 3000.f : 9000.f;
	O.Dice.Initialize(Record().Seed + Wave * 71);
	if (bPatrols)
	{
		const FVector Way = FRotator(0, O.Yaw, 0).Vector(), Side(-Way.Y, Way.X, 0.f);
		O.Route = {At + Way * 6500.f, At + Way * 5000.f + Side * 5000.f, At - Way * 5000.f + Side * 3500.f, At - Way * 5500.f - Side * 2000.f};
		for (FVector& P : O.Route)
		{
			FVector G, N;
			P = FDHStock::Ground(GetWorld(), P, G, N, 8000.f, 16000.f) ? G + FVector(0, 0, 90.f) : P;
		}
	}
	const int32 Id = UDHForceSubsystem::Get(this)->Place(Group, O);
	if (Id)
	{
		Forces.Add(Id);
	}
	return Id;
}

/** Everything that stands at the place, once the ground there is known. */
void UDHMissionSubsystem::SetUp()
{
	const FDHMissionDef* D = Active();
	UDHEncounterSubsystem* Wild = UDHEncounterSubsystem::Get(this);
	bStaged = true;
	const FDHMissionRecord& R = Record();
	if (const TArray<FDHPiece>* Set = FDHMissionBook::Get().Sets.Find(D->Pieces))
	{
		Stage.Add(Wild->SetDown(*Set, Ground, R.Yaw, bCity));
	}
	FRandomStream Dice(R.Seed);
	for (int32 I = 0; I < D->Steps.Num(); ++I)
	{
		const FDHStepDef& S = D->Steps[I];
		if (S.Kind == TEXT("Search"))
		{
			TArray<FDHPiece> P;
			if (!S.Centre.IsEmpty())
			{
				P.Add({S.Centre, FVector2D::ZeroVector, 0.f});
			}
			const float Turn = Dice.FRandRange(0.f, 360.f);
			for (int32 N = 0; N < S.Number; ++N)
			{
				const FVector Off = FRotator(0, Turn + N * 360.f / S.Number + Dice.FRandRange(-25.f, 25.f), 0).Vector() * Dice.FRandRange(0.4f, 1.f) * S.Radius;
				P.Add({S.Piece, FVector2D(Off), float(Dice.FRandRange(-180.f, 180.f))});
				if (I >= R.Step)
				{
					FVector G = Ground + FRotator(0, R.Yaw, 0).RotateVector(Off * 100.f), At, Up;
					Things.Add({FDHStock::Ground(GetWorld(), G, At, Up, 1500.f, 3000.f) ? At : G, false});
				}
			}
			Stage.Add(Wild->SetDown(P, Ground, R.Yaw, bCity));
		}
		else if (S.Kind == TEXT("Take") && I >= R.Step)
		{
			const TSharedPtr<FDHSite> Site = Wild->Find(R.Site);
			const FDHPiece* P = Site && Site->Camp ? Site->Camp->Pieces.FindByPredicate([&S](const FDHPiece& X) { return X.Mesh == S.Piece; }) : nullptr;
			FVector G = Ground + (P ? FRotator(0, R.Yaw, 0).RotateVector(FVector(P->At * 100.0, 0.0)) : FVector::ZeroVector), At, Up;
			Things.Add({FDHStock::Ground(GetWorld(), G, At, Up, 60.f, 2000.f) ? At : G, false});
		}
	}
	// whoever is only waiting to be found is there from the start; an ambush is not
	for (int32 I = R.Step; I < D->Steps.Num() && I <= R.Step + 1; ++I)
	{
		if (D->Steps[I].Kind == TEXT("Fell") && (I == R.Step || D->Steps[R.Step].Kind == TEXT("Go")))
		{
			Place(D->Steps[I].Group, Ground, D->Steps[I].bHunts, D->Steps[I].bPatrols);
			break;
		}
	}
}

/** A step begins. */
void UDHMissionSubsystem::Begin()
{
	const FDHStepDef* S = Step();
	if (!S)
	{
		return;
	}
	Clock = Alarm = Away = 0.f;
	Wave = 0;
	StepAt = GetWorld()->GetTimeSeconds();
	if (UDHMapSubsystem* Map = UDHMapSubsystem::Get(GetWorld()))
	{
		if (S->Kind == TEXT("Go"))
		{
			const FText& Where = Record().Place;
			Map->SetGoal(Record().At, Where.IsEmpty() ? Active()->Name : Where);
		}
		else
		{
			Map->ClearGoal();
		}
	}
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Me = PC ? PC->GetPawn() : nullptr;
	if (S->Kind == TEXT("Fell") && bStaged && Forces.IsEmpty() && Me)
	{
		// an ambush: from behind the next dune, out of the way she is looking
		const FVector Back = FRotator(0, PC->GetControlRotation().Yaw + 180.f + FMath::FRandRange(-70.f, 70.f), 0).Vector();
		Place(S->Group, Me->GetActorLocation() + Back * (bCity ? 5000.f : 9000.f), S->bHunts, S->bPatrols);
	}
	if (S->Kind == TEXT("Clear"))
	{
		const TSharedPtr<FDHSite> Site = UDHEncounterSubsystem::Get(this)->Find(Record().Site);
		if (Site && Site->bCleared)
		{
			Advance();		// somebody was quicker than her orders
		}
	}
}

void UDHMissionSubsystem::Advance()
{
	const FDHMissionDef* D = Active();
	UDHWorldProgress* W = UDHWorldProgress::Get(this);
	if (!D)
	{
		return;
	}
	if (Record().Step + 1 >= D->Steps.Num())
	{
		Complete();
		return;
	}
	++W->Edit().Mission.Step;
	W->Changed();
	if (UDHWatchSubsystem* Watch = UDHWatchSubsystem::Get(this))
	{
		Watch->Sound(TEXT("SW_DH_PenTick"));
	}
	Begin();
}

void UDHMissionSubsystem::Complete()
{
	const FDHMissionDef* D = Active();
	UDHWorldProgress* W = UDHWorldProgress::Get(this);
	UDHPlayerProgress* Me = UDHPlayerProgress::Get(this);
	TArray<FText> Lines = {FText::Format(LOCTEXT("PayMarks", "{0} marks"), D->Marks), FText::Format(LOCTEXT("PayXp", "{0} experience"), D->Xp)};
	for (const TPair<FName, int32>& I : D->Items)
	{
		const FDHItemDef* Item = FDHCatalogue::Get().Item(I.Key);
		if (Item && Me->Give(I.Key, I.Value))
		{
			Lines.Add(FText::Format(LOCTEXT("PayItem", "{0} {1}"), I.Value, Item->Name));
		}
	}
	Banner = FText::Format(LOCTEXT("Won", "{0}: done"), D->Name);
	BannerTwo = FText::Join(INVTEXT("    "), Lines);
	BannerAt = GetWorld()->GetRealTimeSeconds();
	UE_LOG(LogDHMissions, Log, TEXT("%s is done"), *D->Id.ToString());
	int32 Next;
	const FText Before = Rank(W->Now().Standing.FindRef(TEXT("Guild")), Next);
	W->Edit().Standing.FindOrAdd(TEXT("Guild")) += D->Standing;
	const FText After = Rank(W->Now().Standing.FindRef(TEXT("Guild")), Next);
	++W->Edit().Missions.FindOrAdd(D->Id);
	++W->Edit().Board;
	Me->Note(TEXT("Missions"));
	const int32 Marks = D->Marks, Xp = D->Xp;
	W->Edit().Mission = FDHMissionRecord();
	W->Changed();
	Me->Earn(Marks, Xp);
	if (!Before.EqualTo(After))
	{
		UDHSaveSubsystem::Tell(this, FText::Format(LOCTEXT("NewRank", "The guild calls you: {0}"), After));
	}
	Clean();
	bLive = false;
	if (UDHWatchSubsystem* Watch = UDHWatchSubsystem::Get(this))
	{
		Watch->Sound(TEXT("SW_DH_PaperOpen"));
	}
	if (UDHMapSubsystem* Map = UDHMapSubsystem::Get(GetWorld()))
	{
		Map->ClearGoal();
	}
}

void UDHMissionSubsystem::Fail(const FText& Why)
{
	const FDHMissionDef* D = Active();
	UDHWorldProgress* W = UDHWorldProgress::Get(this);
	if (!D)
	{
		return;
	}
	if (!bMakesRoom)
	{
		Banner = FText::Format(LOCTEXT("Lost", "{0}: failed"), D->Name);
		BannerTwo = Why;
		BannerAt = GetWorld()->GetRealTimeSeconds();
		UE_LOG(LogDHMissions, Log, TEXT("%s has failed: %s"), *D->Id.ToString(), *Why.ToString());
		UDHPlayerProgress::Get(this)->Note(TEXT("Failed"));
	}
	if (const TSharedPtr<FDHSite> S = UDHEncounterSubsystem::Get(this)->Find(W->Now().Mission.Site))
	{
		S->bMission = false;
	}
	W->Edit().Mission = FDHMissionRecord();
	++W->Edit().Board;
	W->Changed();
	Clean();
	bLive = false;
	if (UDHMapSubsystem* Map = UDHMapSubsystem::Get(GetWorld()))
	{
		Map->ClearGoal();
	}
}

void UDHMissionSubsystem::StoryOver(bool bWon)
{
	const FDHMissionDef* D = Active();
	if (!D || D->Story.IsNone())
	{
		return;
	}
	if (bWon)
	{
		Complete();
	}
	else
	{
		Fail(LOCTEXT("StoryLost", "The paper goes back on the board."));
	}
}

void UDHMissionSubsystem::GiveUp()
{
	if (const FDHMissionDef* D = Active(); D && !D->Story.IsNone())
	{
		UDHStorySubsystem* S = UDHStorySubsystem::Get(this);
		if (S && S->Story() == D->Story)
		{
			S->Abandon();		// and from there to StoryOver
			return;
		}
	}
	Fail(LOCTEXT("GaveUp", "You handed the paper back. Somebody else will take it."));
}

// ---------------------------------------------------------------------------------------------- what happens there
int32 UDHMissionSubsystem::LeftOf() const
{
	const UDHForceSubsystem* F = UDHForceSubsystem::Get(this);
	int32 N = 0;
	for (const int32 Id : Forces)
	{
		N += F->Left(Id);
	}
	return N;
}

bool UDHMissionSubsystem::IsAlarmed() const
{
	const TSharedPtr<FDHSite> S = UDHEncounterSubsystem::Get(this)->Find(Record().Site);
	const UDHForceSubsystem* F = UDHForceSubsystem::Get(this);
	if (S)
	{
		for (const int32 Id : S->Forces)
		{
			const FDHForce* X = F->Find(Id);
			if (X && X->IsAlert())
			{
				return true;
			}
		}
	}
	return false;
}

void UDHMissionSubsystem::SiteCleared(const FDHSite& S)
{
	const FDHStepDef* Now = Step();
	if (Now && S.Id == Record().Site && (Now->Kind == TEXT("Clear") || Now->Kind == TEXT("Go")))
	{
		// everybody can be dealt with from further off than the first step asks for
		while (bLive && Step() && Step()->Kind == TEXT("Go"))
		{
			Advance();
		}
		if (bLive && Step() && Step()->Kind == TEXT("Clear"))
		{
			Advance();
		}
	}
}

void UDHMissionSubsystem::Died(AActor* Victim, AActor*, AController*)
{
	const FDHStepDef* S = Step();
	const APawn* P = Cast<APawn>(Victim);
	if (S && P && P->IsA<ADHAvocet>() && (S->Kind == TEXT("Hold") || Active()->bQuiet))
	{
		Fail(LOCTEXT("Down", "You were carried off the field."));
	}
}

void UDHMissionSubsystem::Reach(const APawn* Me)
{
	Prompt = About = FText::GetEmpty();
	Desk = NAME_None;
	AtThing = -1;
	if (!Me->IsA<ADHAvocet>())
	{
		return;
	}
	const FVector Feet = Me->GetActorLocation() - FVector(0, 0, 88.f);
	const FDHStepDef* S = Step();
	if (S && bStaged && (S->Kind == TEXT("Search") || S->Kind == TEXT("Take")))
	{
		for (int32 I = 0; I < Things.Num(); ++I)
		{
			if (!Things[I].bDone && FVector::Dist2D(Feet, Things[I].At) < 260.f && FMath::Abs(Feet.Z - Things[I].At.Z) < 250.f)
			{
				AtThing = I;
				Prompt = S->Kind == TEXT("Take") ? LOCTEXT("TakeIt", "Take the papers") : LOCTEXT("SearchIt", "Look through it");
				About = Active()->Name;
				return;
			}
		}
	}
	const UDHMapSubsystem* Map = UDHMapSubsystem::Get(GetWorld());
	const UDHCityData* City = Map ? Map->GetCity() : nullptr;
	if (!City)
	{
		return;
	}
	for (const FDHCityMark& M : City->Marks)
	{
		if (FVector::Dist2D(M.At, Feet) > 190.f || FMath::Abs(M.At.Z - Feet.Z) > 150.f)
		{
			continue;
		}
		if (M.Name.ToString().StartsWith(TEXT("guild")))
		{
			Desk = M.Name;
			Prompt = Active() ? LOCTEXT("DeskHas", "The guild's work") : LOCTEXT("DeskNew", "Ask for work");
			About = LOCTEXT("Guild", "Hunters' Guild");
		}
		else if (M.Name == TEXT("research_desk"))
		{
			Desk = M.Name;
			const UDHSkySubsystem* Sky = UDHSkySubsystem::Get(this);
			if (Sky && !Sky->IsOpen(Desk))
			{
				Prompt = LOCTEXT("Shut", "The engineers have gone home. Read the note on the desk");
				About = LOCTEXT("House", "House of Design");
				continue;
			}
			const UDHWorldProgress* W = UDHWorldProgress::Get(this);
			const UDHCrowdSubsystem* Crowd = GetWorld()->GetSubsystem<UDHCrowdSubsystem>();
			const int32 Head = Crowd ? Crowd->GetEngineer() : -1;
			const bool bNew = !(W && W->Now().bResearch);
			Prompt = !bNew ? LOCTEXT("Research", "Look at the drawings") : Head >= 0 ? FText::Format(LOCTEXT("ResearchTalk", "Talk to {0}"), FText::FromString(Crowd->GetPeople()[Head].Look.Name)) : LOCTEXT("ResearchNew", "Introduce yourself to the engineers");
			About = bNew && Head >= 0 ? LOCTEXT("HouseHead", "Head engineer, House of Design") : LOCTEXT("House", "House of Design");
		}
	}
}

bool UDHMissionSubsystem::HandleUseKey()
{
	const FDHStepDef* S = Step();
	if (AtThing >= 0 && S && Things.IsValidIndex(AtThing))
	{
		Things[AtThing].bDone = true;
		int32 Done = 0;
		for (const FThing& T : Things)
		{
			Done += T.bDone ? 1 : 0;
		}
		if (UDHWatchSubsystem* Watch = UDHWatchSubsystem::Get(this))
		{
			Watch->Sound(TEXT("SW_DH_PaperOpen"));
		}
		const TArray<FText>& Finds = Active()->Finds;
		if (Finds.IsValidIndex(Done - 1))
		{
			UDHSaveSubsystem::Tell(this, Finds[Done - 1]);
		}
		AtThing = -1;
		Prompt = FText::GetEmpty();
		if (Done >= Things.Num())
		{
			Advance();
		}
		return true;
	}
	if (Desk.IsNone())
	{
		return false;
	}
	if (Desk == TEXT("research_desk"))
	{
		const UDHSkySubsystem* Sky = UDHSkySubsystem::Get(this);
		if (Sky && !Sky->IsOpen(Desk))
		{
			const int32 Opens = FMath::RoundToInt(Sky->OpensAt(Desk) * 60.f);
			UDHSaveSubsystem::Tell(this, FText::Format(LOCTEXT("ShutNote", "\"Back at {0}. Please do not touch the models.\""), FText::FromString(FString::Printf(TEXT("%d:%02d"), Opens / 60, Opens % 60))));
			return true;
		}
		UDHWorldProgress* W = UDHWorldProgress::Get(this);
		if (!W->Now().bResearch)
		{
			// the first time one meets the head engineer; the talk itself opens research when it ends
			UDHCrowdSubsystem* Crowd = GetWorld()->GetSubsystem<UDHCrowdSubsystem>();
			if (Crowd && Crowd->GetEngineer() >= 0)
			{
				Crowd->OpenTalk(Crowd->GetEngineer());
				return true;
			}
			W->GrantResearch();
		}
		UDHWatchSubsystem::Get(this)->OpenWatch(int32(EDHWatchPage::Works));
		return true;
	}
	OpenBoard();
	return true;
}

void UDHMissionSubsystem::OpenBoard()
{
	if (UDHWatchSubsystem* W = UDHWatchSubsystem::Get(this))
	{
		W->OpenSheet(SNew(DHUi::SDHGuild).Owner(this));
	}
}

void UDHMissionSubsystem::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (UDHTitleSubsystem::IsUp(GetWorld()))
	{
		return;
	}
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Me = PC ? PC->GetPawn() : nullptr;
	if (!Me)
	{
		return;
	}
	SinceLook += DeltaSeconds;
	if (SinceLook > 0.1f)
	{
		SinceLook = 0.f;
		Reach(Me);
	}
	SinceTurn += DeltaSeconds;
	if (SinceTurn < 0.25f)
	{
		return;
	}
	const float Dt = SinceTurn;
	SinceTurn = 0.f;
	const FVector At = Me->GetActorLocation();
	for (int32 I = Old.Num() - 1; I >= 0; --I)
	{
		if (!Old[I].IsValid() || FVector::Dist2D(Old[I]->GetActorLocation(), At) > 45000.f)
		{
			if (Old[I].IsValid())
			{
				Old[I]->Destroy();
			}
			Old.RemoveAtSwap(I);
		}
	}
	UDHEncounterSubsystem* Wild = UDHEncounterSubsystem::Get(this);
	if (!bLive && Active() && Wild->GetSites().Num() > 0)
	{
		Resume();		// it was in the save
	}
	const FDHStepDef* S = Step();
	if (!bLive || !S)
	{
		return;
	}
	const FDHMissionDef* D = Active();
	const FDHMissionRecord& R = Record();
	const TSharedPtr<FDHSite> Site = R.Site.IsNone() ? nullptr : Wild->Find(R.Site);
	const double Far = FVector2D::Distance(bGrounded ? FVector2D(Ground) : R.At, FVector2D(At));
	if (!bGrounded)
	{
		if (Site)
		{
			bGrounded = Site->bGrounded;
			Ground = Site->Ground;
			if (Site->bHopeless)
			{
				// nothing can stand there: the same thing, somewhere else
				FRandomStream Dice(R.Seed + 1);
				UDHWorldProgress* W = UDHWorldProgress::Get(this);
				W->Edit().Mission.At = Wild->OpenDesert(Dice, D->Near, D->Far);
				W->Edit().Mission.Seed = R.Seed + 1;
				W->Changed();
				Wild->Remove(R.Site);
				Resume();
				return;
			}
		}
		else if (bCity)
		{
			double Z;
			const UDHCityData* City = UDHMapSubsystem::Get(GetWorld())->GetCity();
			bGrounded = City->Ground(R.At.X, R.At.Y, Z);
			Ground = FVector(R.At, Z);
		}
		else if (Far < 70000.0)
		{
			bGrounded = Wild->Level(R.At, 1400.f, Ground);
			if (!bGrounded && Far < 30000.0)
			{
				FVector N;
				bGrounded = FDHStock::Ground(GetWorld(), FVector(R.At, 20000.f), Ground, N, 60000.f, 60000.f);
			}
		}
	}
	if (bGrounded && !bStaged && Far < 72000.0)
	{
		SetUp();
	}
	Whole += Dt;
	if (D->Limit > 0.f && Whole > D->Limit)
	{
		Fail(LOCTEXT("Late", "It took too long."));
		return;
	}
	if (D->bQuiet && Site && !Site->bCleared)
	{
		Alarm = IsAlarmed() ? Alarm + Dt : FMath::Max(Alarm - Dt * 0.5f, 0.f);
		if (Alarm > 7.f)
		{
			Fail(LOCTEXT("Seen", "They have seen you, and now they are counting too."));
			return;
		}
	}

	if (S->Kind == TEXT("Go"))
	{
		if (Far < S->Radius * 100.0 && bStaged)
		{
			Advance();
		}
	}
	else if (S->Kind == TEXT("Fell"))
	{
		if (bStaged && Forces.Num() > 0 && LeftOf() == 0)
		{
			Advance();
		}
	}
	else if (S->Kind == TEXT("Watch"))
	{
		const FVector Eye = Me->GetPawnViewLocation(), To = Ground + FVector(0, 0, 250.f) - Eye;
		const bool bLooks = Far > S->Near * 100.0 && Far < S->Radius * 100.0 && FVector::DotProduct(PC->GetControlRotation().Vector(), To.GetSafeNormal()) > 0.94;
		FHitResult Hit;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(DHWatch), false, Me);
		bool bClear = false;
		for (int32 K = 0; bLooks && K < 3 && !bClear; ++K)
		{
			// the tents, or at least their roofs and the mast
			bClear = !GetWorld()->LineTraceSingleByChannel(Hit, Eye, Eye + To + FVector(0, 0, K * 280.f), ECC_Visibility, Q) || FVector::Dist2D(Hit.ImpactPoint, Ground) < Site->Radius() + 400.f;
		}
		Clock = bClear ? Clock + Dt : Clock;
		Away = bClear ? 0.f : bLooks ? 2.f : 1.f;
		if (Clock >= S->Seconds)
		{
			Advance();
		}
	}
	else if (S->Kind == TEXT("Leave"))
	{
		if (Far > S->Radius * 100.0)
		{
			Advance();
		}
	}
	else if (S->Kind == TEXT("Hold"))
	{
		Clock += Dt;
		const int32 Left = LeftOf();
		if (Wave < S->Waves.Num() && (Wave == 0 ? Clock > 6.f : (Left == 0 && Clock > 5.f) || Clock > 80.f))
		{
			if (Left == 0)
			{
				Forces.Reset();
			}
			FRandomStream Dice(R.Seed + Wave * 31);
			const FVector From = Ground + FRotator(0, Dice.FRandRange(0.f, 360.f), 0).Vector() * 9000.f;
			const FName Who = S->Waves[Wave++];
			Place(Who, From, true, false);
			Clock = 0.f;
			UDHSaveSubsystem::Tell(this, Wave == S->Waves.Num() ? LOCTEXT("LastWave", "Here come the last of them.") : LOCTEXT("NextWave", "Somebody is coming."));
		}
		else if (Wave >= S->Waves.Num() && Left == 0 && Clock > 2.f)
		{
			Advance();
			return;
		}
		Away = Far > S->Radius * 100.0 ? Away + Dt : FMath::Max(Away - Dt * 2.f, 0.f);
		if (Away > 20.f)
		{
			Fail(LOCTEXT("LeftIt", "Nobody was there to hold it."));
		}
	}
}

// ---------------------------------------------------------------------------------------------- what is shown
FText UDHMissionSubsystem::Task(FText& Second) const
{
	const FDHMissionDef* D = Active();
	const FDHStepDef* S = Step();
	Second = FText::GetEmpty();
	if (D && !D->Story.IsNone())
	{
		const UDHStorySubsystem* Tale = UDHStorySubsystem::Get(this);
		const FDHStoryState* Row = Tale && Tale->Story() == D->Story ? Tale->Row() : nullptr;
		const UDHAirshipMission* Ship = UDHAirshipMission::Get(this);
		Second = Ship && Ship->IsUp() ? Ship->Second() : Row ? Row->Hint : FText::GetEmpty();
		return Row ? Row->Text : FText::GetEmpty();
	}
	if (!D || !S)
	{
		return FText::GetEmpty();
	}
	const UDHMapSubsystem* Map = UDHMapSubsystem::Get(GetWorld());
	const double Far = Map ? FVector2D::Distance(bGrounded ? FVector2D(Ground) : Record().At, Map->GetPlayer()) / 100.0 : 0.0;
	const auto Metres = [](double M) { return M < 995.0 ? FText::Format(LOCTEXT("Mtr", "{0} m"), FMath::RoundToInt(M / 5.0) * 5) : FText::Format(LOCTEXT("Km", "{0} km"), FText::AsNumber(FMath::RoundToDouble(M / 100.0) / 10.0)); };
	if (S->Kind == TEXT("Go"))
	{
		Second = Metres(Far);
	}
	else if (S->Kind == TEXT("Fell"))
	{
		Second = FText::Format(LOCTEXT("LeftN", "{0} left"), LeftOf());
	}
	else if (S->Kind == TEXT("Clear"))
	{
		const TSharedPtr<FDHSite> Site = UDHEncounterSubsystem::Get(this)->Find(Record().Site);
		int32 N = 0;
		if (Site)
		{
			for (const int32 Id : Site->Forces)
			{
				N += UDHForceSubsystem::Get(this)->Left(Id);
			}
		}
		Second = Site && Site->Forces.Num() ? FText::Format(LOCTEXT("LeftN", "{0} left"), N) : Metres(Far);
	}
	else if (S->Kind == TEXT("Search"))
	{
		int32 N = 0;
		for (const FThing& T : Things)
		{
			N += T.bDone ? 1 : 0;
		}
		Second = FText::Format(LOCTEXT("OfN", "{0} of {1}"), N, Things.Num());
	}
	else if (S->Kind == TEXT("Watch"))
	{
		Second = Far < S->Near ? LOCTEXT("TooNear", "Too near") : Far > S->Radius ? FText::Format(LOCTEXT("TooFar", "Too far away to see: {0}"), Metres(Far)) : Away > 1.5f ? LOCTEXT("Hidden", "A dune is in the way: go round, or higher up") : Away > 0.f ? LOCTEXT("LookThere", "Look at the post") : FText::Format(LOCTEXT("SecOf", "{0} of {1} seconds"), FMath::FloorToInt(Clock), FMath::RoundToInt(S->Seconds));
	}
	else if (S->Kind == TEXT("Leave"))
	{
		Second = FText::Format(LOCTEXT("ToGo", "{0} to go"), Metres(FMath::Max(S->Radius - Far, 0.0)));
	}
	else if (S->Kind == TEXT("Hold"))
	{
		Second = Away > 0.5f ? FText::Format(LOCTEXT("GoBack", "Go back: {0}"), FMath::CeilToInt(20.f - Away)) : FText::Format(LOCTEXT("WaveN", "Attack {0} of {1},  {2} left"), Wave, S->Waves.Num(), LeftOf());
	}
	if (Alarm > 0.3f)
	{
		Second = FText::Format(LOCTEXT("Hide", "They are looking for you: {0}"), FMath::CeilToInt(7.f - Alarm));
	}
	return StepText(*D, Record().Step, Record().Place);
}

void UDHMissionSubsystem::AddMarks(TArray<FDHMapMark>& Out) const
{
	const FDHMissionDef* D = Active();
	if (bLive && (Step() || (D && !D->Story.IsNone())))
	{
		FDHMapMark& M = Out.AddDefaulted_GetRef();
		M.At = bGrounded ? FVector2D(Ground) : Record().At;
		M.Icon = EDHMapIcon::Chosen;
		M.bAlways = true;
	}
}

void UDHMissionSubsystem::OnHud(AHUD* Hud, UCanvas* Canvas)
{
	using namespace DHCombatDraw;
	if (!Hud || !Canvas || Hud->GetWorld() != GetWorld() || UDHTitleSubsystem::Covers(GetWorld()))
	{
		return;
	}
	const float K = FMath::Max(Canvas->SizeY / 900.f, 0.5f);
	if (HasPrompt())
	{
		DHCombatDraw::Prompt(Canvas, FDHKeys::Label(EDHAct::Use), Prompt, About);
	}
	const FDHMissionDef* D = Active();
	FText Hint;
	if (D && bLive && (D->Story.IsNone() || !Task(Hint).IsEmpty() || !Hint.IsEmpty()))
	{
		// a strip of paper in the upper right corner: whose work it is, what comes next, how far it has got
		FText Second;
		const FText First = Task(Second);
		const FSlateFontInfo Head = Type("Bold", 9 * K), Main = Type("Bold", 12 * K), Low = Type("Regular", 11 * K);
		const float Wide = FMath::Max3(Measure(D->Name, Head).X, Measure(First, Main).X, Measure(Second, Low).X) + 26.f * K, High = 62.f * K;
		const FVector2D At(Canvas->SizeX - 28.f * K - Wide, 54.f * K);
		const float Fresh = FMath::Clamp(1.f - float(GetWorld()->GetTimeSeconds() - StepAt) / 1.2f, 0.f, 1.f);
		Box(Canvas, At, FVector2D(Wide, High), Ink(0.62f));
		Box(Canvas, At + FVector2D(Wide - 3.f * K, 0), FVector2D(3.f * K, High), Red(1.f));
		if (Fresh > 0.f)
		{
			Box(Canvas, At, FVector2D(Wide, High), Paper(0.55f * Fresh));
		}
		const float X = At.X + Wide - 13.f * K;
		Write(Canvas, FVector2D(X, At.Y + 5.f * K), D->Name, Head, Paper(0.7f), 1.f);
		Write(Canvas, FVector2D(X, At.Y + 20.f * K), First, Main, Paper(), 1.f);
		Write(Canvas, FVector2D(X, At.Y + 39.f * K), Second, Low, Alarm > 0.3f || Away > 0.5f ? Hex(TEXT("E08A5C")) : Paper(0.85f), 1.f);
		// things to be found are pointed at when she is near enough to have seen them herself
		const FDHStepDef* S = Step();
		const FVector2D Me = UDHMapSubsystem::Get(GetWorld())->GetPlayer();
		if (S && (S->Kind == TEXT("Search") || S->Kind == TEXT("Take")))
		{
			for (const FThing& T : Things)
			{
				const double Far = FVector2D::Distance(FVector2D(T.At), Me);
				const FVector P = T.bDone || Far > 9000.0 || Far < 200.0 ? FVector::ZeroVector : Canvas->Project(T.At + FVector(0, 0, 190.f));
				if (P.Z > 0.0)
				{
					const float R = 5.f * K, A = FMath::Clamp(2.f - Far / 4500.0, 0.0, 1.0);
					for (int32 I = 0; I < 4; ++I)
					{
						const FVector2D U = FVector2D(0, -R).GetRotated(I * 90.f), V = FVector2D(0, -R).GetRotated(I * 90.f + 90.f);
						Line(Canvas, FVector2D(P) + U * 1.3f, FVector2D(P) + V * 1.3f, Ink(A), 4.f * K);
						Line(Canvas, FVector2D(P) + U, FVector2D(P) + V, Paper(A), 2.f * K);
					}
				}
			}
		}
	}
	const float Age = GetWorld()->GetRealTimeSeconds() - BannerAt;
	if (Age < 7.f)
	{
		const float A = FMath::Clamp(FMath::Min(Age * 3.f, (7.f - Age) * 1.2f), 0.f, 1.f);
		const FSlateFontInfo Big = Type("Bold", 24 * K), Low = Type("Regular", 13 * K);
		const float Wide = FMath::Max(Measure(Banner, Big).X, Measure(BannerTwo, Low).X) + 90.f * K;
		const FVector2D At((Canvas->SizeX - Wide) * 0.5f, 150.f * K);
		Box(Canvas, At, FVector2D(Wide, 82.f * K), Paper(0.92f * A));
		Box(Canvas, At + FVector2D(0, 4.f * K), FVector2D(Wide, 1.5f * K), Ink(0.8f * A));
		Box(Canvas, At + FVector2D(0, 76.f * K), FVector2D(Wide, 1.5f * K), Ink(0.8f * A));
		Write(Canvas, FVector2D(Canvas->SizeX * 0.5f, At.Y + 11.f * K), Banner, Big, Ink(A), 0.5f);
		Write(Canvas, FVector2D(Canvas->SizeX * 0.5f, At.Y + 49.f * K), BannerTwo, Low, Red(A), 0.5f);
	}
}

FString UDHMissionSubsystem::Report() const
{
	const FDHMissionDef* D = Active();
	if (!D)
	{
		return FString::Printf(TEXT("no mission; board %d; banner %s"), UDHWorldProgress::Get(this)->Now().Board, *Banner.ToString());
	}
	FText Second;
	const FText First = Task(Second);
	FString Where;
	for (const FThing& T : Things)
	{
		Where += FString::Printf(TEXT(" (%.0f %.0f %.0f%s)"), T.At.X, T.At.Y, T.At.Z, T.bDone ? TEXT(" done") : TEXT(""));
	}
	return FString::Printf(TEXT("%s step %d/%d %s | %s | live %d ground %d staged %d left %d wave %d alarm %.1f at (%.0f, %.0f) site %s things%s"), *D->Id.ToString(), Record().Step + 1, D->Steps.Num(), *First.ToString(), *Second.ToString(), bLive, bGrounded, bStaged, LeftOf(), Wave, Alarm,
		Record().At.X / 100.0, Record().At.Y / 100.0, *Record().Site.ToString(), *Where);
}

#undef LOCTEXT_NAMESPACE
