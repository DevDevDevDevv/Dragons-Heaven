#include "SDHEnemyTestMenu.h"

#include "DHArmsComponent.h"
#include "DHArsenal.h"
#include "DHAvocet.h"
#include "DHCombatTestSubsystem.h"
#include "EngineUtils.h"
#include "DHMissions.h"
#include "DHProgress.h"
#include "DHStory.h"
#include "Brushes/SlateColorBrush.h"
#include "Brushes/SlateNoResource.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "DHEnemyTest"

// the settings sheet's paper and ink; its own names stay in its file, as the unity build puts the files together
namespace DHTestInk
{
	static FLinearColor Hex(const TCHAR* H) { return FLinearColor::FromSRGBColor(FColor::FromHex(H)); }
	static FLinearColor Paper() { return Hex(TEXT("E4D6B4")); }
	static FLinearColor Wash() { return Hex(TEXT("D3BF93")); }
	static FLinearColor Ink() { return Hex(TEXT("2B211B")); }
	static FLinearColor Soft() { return Hex(TEXT("6A5743")); }
	static FLinearColor Red() { return Hex(TEXT("9A3F2C")); }

	static const FSlateBrush* Flat()
	{
		static const FSlateColorBrush B(FLinearColor::White);
		return &B;
	}

	static FSlateFontInfo Font(const ANSICHAR* Face, int32 Size) { return FCoreStyle::GetDefaultFontStyle(FName(Face), Size); }

	static const FButtonStyle* Bare()
	{
		static const FButtonStyle S = FButtonStyle().SetNormal(FSlateNoResource()).SetHovered(FSlateNoResource()).SetPressed(FSlateNoResource())
			.SetNormalPadding(FMargin(0)).SetPressedPadding(FMargin(0, 1, 0, 0));
		return &S;
	}

	static FText OnOff(bool bOn) { return bOn ? LOCTEXT("On", "On") : LOCTEXT("Off", "Off"); }

	static FText Blow(int32 Strength)
	{
		return Strength <= 0 ? LOCTEXT("Light", "Light") : Strength == 1 ? LOCTEXT("Heavy", "Heavy") : LOCTEXT("Lethal", "Lethal");
	}
}

void SDHEnemyTestMenu::Construct(const FArguments& InArgs)
{
	Owner = InArgs._Owner;
	using namespace DHTestInk;
	ChildSlot.HAlign(HAlign_Fill).VAlign(VAlign_Fill)
	[
		// laid out for a 900 pixel tall window and scaled to whatever the window is
		SNew(SScaleBox).Stretch(EStretch::UserSpecified).UserSpecifiedScale_Lambda([this]
		{
			return FMath::Max(GetCachedGeometry().GetLocalSize().Y / 900.f, 0.5f);
		})
		.HAlign(HAlign_Left).VAlign(VAlign_Center)
		[
			SNew(SBox).Padding(FMargin(36, 0, 0, 0))
			[
				SNew(SBorder).BorderImage(Flat()).BorderBackgroundColor(Ink()).Padding(4)
				[
					SNew(SBorder).BorderImage(Flat()).BorderBackgroundColor(Paper()).Padding(FMargin(26, 16, 26, 14))
					[
						SNew(SBox).WidthOverride(430)
						[
							SNew(SVerticalBox)
							+ SVerticalBox::Slot().AutoHeight()
							[
								SNew(SHorizontalBox)
								+ SHorizontalBox::Slot().AutoWidth()[Head(Combat, LOCTEXT("Title", "Combat"))]
								+ SHorizontalBox::Slot().AutoWidth().Padding(26, 0, 0, 0)[Head(Missions, LOCTEXT("TitleTwo", "Missions"))]
								+ SHorizontalBox::Slot().AutoWidth().Padding(26, 0, 0, 0)[Head(Arms, LOCTEXT("TitleThree", "Weapons"))]
							]
							+ SVerticalBox::Slot().AutoHeight().Padding(0, 2, 0, 8)
							[
								SNew(STextBlock).Font(Font("Regular", 12)).ColorAndOpacity(Red()).Text(LOCTEXT("Sub", "Developer's bench. Not part of the game."))
							]
							+ SVerticalBox::Slot().AutoHeight()
							[
								SAssignNew(List, SVerticalBox)
							]
							+ SVerticalBox::Slot().AutoHeight().Padding(0, 10, 0, 0)
							[
								SNew(STextBlock).Font(Font("Bold", 13)).ColorAndOpacity(Red()).AutoWrapText(true).Text_Lambda([this] { return Said; })
									.Visibility_Lambda([this] { return Said.IsEmpty() ? EVisibility::Collapsed : EVisibility::HitTestInvisible; })
							]
							+ SVerticalBox::Slot().AutoHeight().Padding(0, 8, 0, 0)
							[
								SNew(STextBlock).Font(Font("Regular", 11)).ColorAndOpacity(Soft()).AutoWrapText(true)
									.Text_Lambda([this]
									{
										return Page == Arms
											? LOCTEXT("KeysThree", "Q E for the other pages.  W S to choose.  A D to show one kind.  Enter gives you the weapon and puts it in your hands; once it is yours, it gives rounds for it.  F6 or Esc closes.  What you take here is kept with your game.")
											: Page == Missions
											? LOCTEXT("KeysTwo", "Q E for the other pages.  W S to choose.  A D to change.  Enter to do it.  F6 or Esc closes.  A mission started here is a real one: it ends the one you are on, is saved with your game, and pays when it is done.")
											: LOCTEXT("Keys", "Q E for the other pages.  W S to choose.  A D to change.  Enter to do it.  F6 or Esc closes.  Blows go to the locked enemy, or the nearest.");
									})
							]
						]
					]
				]
			]
		]
	];
	Fill();
}

void SDHEnemyTestMenu::FillCombat()
{
	using namespace DHTestInk;
	const TWeakObjectPtr<UDHCombatTestSubsystem> S = Owner;
	Gaps = {3, 6, 9, 11, 17};
	static const float Healths[] = {25.f, 50.f, 100.f, 200.f, 400.f, 1000.f, 5000.f};

	Lines.Add({LOCTEXT("Type", "Enemy type"),
		[this, S] { const TArray<FText> N = S.IsValid() ? S->TypeNames() : TArray<FText>(); return N.IsValidIndex(Type) ? N[Type] : FText::GetEmpty(); },
		[this, S](int32 D) { const int32 N = S.IsValid() ? S->TypeNames().Num() : 1; Type = (Type + D + N) % FMath::Max(N, 1); }, nullptr});
	Lines.Add({LOCTEXT("Count", "How many"), [this] { return FText::AsNumber(Count); }, [this](int32 D) { Count = FMath::Clamp(Count + D, 1, 12); }, nullptr});
	Lines.Add({LOCTEXT("Health", "Enemy health"), [S] { return FText::AsNumber(S.IsValid() ? FMath::RoundToInt(S->EnemyHealth) : 0); },
		[S](int32 D)
		{
			if (S.IsValid())
			{
				int32 At = 0;
				for (int32 i = 0; i < UE_ARRAY_COUNT(Healths); ++i)
				{
					At = FMath::Abs(Healths[i] - S->EnemyHealth) < FMath::Abs(Healths[At] - S->EnemyHealth) ? i : At;
				}
				S->SetEnemyHealth(Healths[FMath::Clamp(At + D, 0, static_cast<int32>(UE_ARRAY_COUNT(Healths)) - 1)]);
			}
		}, nullptr});
	Lines.Add({LOCTEXT("Spawn", "Spawn"), [S] { return FText::Format(LOCTEXT("Standing", "{0} standing"), FText::AsNumber(S.IsValid() ? S->CountAlive() : 0)); }, nullptr,
		[this, S] { if (S.IsValid()) { S->Spawn(Type, Count); } }});
	Lines.Add({LOCTEXT("Remove", "Remove all"), nullptr, nullptr, [S] { if (S.IsValid()) { S->RemoveAll(); } }});
	Lines.Add({LOCTEXT("Reset", "Reset the encounter"), nullptr, nullptr, [S] { if (S.IsValid()) { S->ResetEncounter(); } }});
	Lines.Add({LOCTEXT("AI", "Enemies think"), [S] { return OnOff(S.IsValid() && S->bAI); }, [S](int32) { if (S.IsValid()) { S->SetAI(!S->bAI); } },
		[S] { if (S.IsValid()) { S->SetAI(!S->bAI); } }});
	Lines.Add({LOCTEXT("Unhurt", "Enemies cannot be hurt"), [S] { return OnOff(S.IsValid() && S->bInvulnerable); }, [S](int32) { if (S.IsValid()) { S->SetInvulnerable(!S->bInvulnerable); } },
		[S] { if (S.IsValid()) { S->SetInvulnerable(!S->bInvulnerable); } }});
	Lines.Add({LOCTEXT("Bars", "Show enemy health"), [S] { return OnOff(S.IsValid() && S->bShowHealth); }, [S](int32) { if (S.IsValid()) { S->bShowHealth = !S->bShowHealth; } },
		[S] { if (S.IsValid()) { S->bShowHealth = !S->bShowHealth; } }});
	Lines.Add({LOCTEXT("BlowEnemy", "Test blow to the enemy"), [this] { return Blow(BlowToEnemy); }, [this](int32 D) { BlowToEnemy = (BlowToEnemy + D + 3) % 3; },
		[this, S] { if (S.IsValid()) { S->Strike(false, BlowToEnemy); } }});
	Lines.Add({LOCTEXT("BlowPlayer", "Test blow to Avocet"), [this] { return Blow(BlowToPlayer); }, [this](int32 D) { BlowToPlayer = (BlowToPlayer + D + 3) % 3; },
		[this, S] { if (S.IsValid()) { S->Strike(true, BlowToPlayer); } }});
	Lines.Add({LOCTEXT("Mech", "Mech"), [this] { return UDHCombatTestSubsystem::MechNames()[Mech]; }, [this](int32 D) { const int32 N = UDHCombatTestSubsystem::MechNames().Num(); Mech = (Mech + D + N) % N; }, nullptr});
	Lines.Add({LOCTEXT("MechBoard", "Pilot this mech"), nullptr, nullptr, [this, S] { if (S.IsValid()) { S->BoardMech(Mech); S->ToggleMenu(); } }});
	Lines.Add({LOCTEXT("MechFoe", "Spawn it as an enemy"), [S] { return FText::Format(LOCTEXT("MechsStanding", "{0} standing"), FText::AsNumber(S.IsValid() ? S->CountMechs() : 0)); }, nullptr,
		[this, S] { if (S.IsValid()) { S->SpawnMech(Mech, 1); } }});
	Lines.Add({LOCTEXT("MechFriend", "Spawn it as an ally"), nullptr, nullptr, [this, S] { if (S.IsValid()) { S->SpawnMech(Mech, 2); } }});
	Lines.Add({LOCTEXT("TankFoe", "Spawn an enemy hover tank"), nullptr, nullptr, [S] { if (S.IsValid()) { S->SpawnVehicle(0); } }});
	Lines.Add({LOCTEXT("SpeederFoe", "Spawn an enemy speeder"), nullptr, nullptr, [S] { if (S.IsValid()) { S->SpawnVehicle(1); } }});
	Lines.Add({LOCTEXT("MechFight", "Four mechs fight, two against two"), nullptr, nullptr, [S] { if (S.IsValid()) { S->MechBattle(false); } }});
	Lines.Add({LOCTEXT("MechFightAll", "Castellan and Courser fight the other three"), nullptr, nullptr, [S] { if (S.IsValid()) { S->MechBattle(true); } }});
	Lines.Add({LOCTEXT("MechFill", "Refill mech and weapons"), nullptr, nullptr, [S] { if (S.IsValid()) { S->RefillMech(); } }});
	Lines.Add({LOCTEXT("Dragon", "Dragon's Fire"), [S] { return S.IsValid() && S->HasDragon() ? LOCTEXT("Carried", "Carried") : LOCTEXT("NotCarried", "Not carried"); }, [S](int32) { if (S.IsValid()) { S->ToggleDragon(); } },
		[S] { if (S.IsValid()) { S->ToggleDragon(); } }});

}

void SDHEnemyTestMenu::FillMissions()
{
	using namespace DHTestInk;
	struct FMain { FName Id; FText Name; TArray<TPair<FName, FText>> Parts; };
	const TSharedRef<TArray<FMain>> Mains = MakeShared<TArray<FMain>>();
	for (const FDHMissionDef& D : FDHMissionBook::Get().Missions)
	{
		if (const FDHStoryDef* Plot = D.Story.IsNone() ? nullptr : FDHStoryBook::Get().Story(D.Story))
		{
			FMain& M = Mains->AddDefaulted_GetRef();
			M.Id = D.Id;
			M.Name = D.Name;
			for (const FDHStoryState& State : Plot->States)
			{
				if (!State.Part.IsEmpty())
				{
					M.Parts.Emplace(State.Id, State.Part);
				}
			}
			if (M.Parts.IsEmpty())
			{
				M.Parts.Emplace(NAME_None, LOCTEXT("Whole", "From the beginning"));
			}
		}
	}
	Gaps = {2, 3};
	if (Mains->IsEmpty())
	{
		Lines.Add({LOCTEXT("NoMissions", "There are no main missions yet"), nullptr, nullptr, nullptr});
		return;
	}
	Story = FMath::Clamp(Story, 0, Mains->Num() - 1);
	Part = FMath::Clamp(Part, 0, (*Mains)[Story].Parts.Num() - 1);
	const TWeakObjectPtr<UDHCombatTestSubsystem> S = Owner;
	const auto Jobs = [S] { return S.IsValid() ? UDHMissionSubsystem::Get(S.Get()) : nullptr; };
	Lines.Add({LOCTEXT("Main", "Mission"), [this, Mains] { return (*Mains)[Story].Name; }, [this, Mains](int32 D) { Story = (Story + D + Mains->Num()) % Mains->Num(); Part = 0; Said = FText::GetEmpty(); }, nullptr});
	Lines.Add({LOCTEXT("Part", "Begin"), [this, Mains] { return (*Mains)[Story].Parts[Part].Value; },
		[this, Mains](int32 D) { const int32 N = (*Mains)[Story].Parts.Num(); Part = (Part + D + N) % N; Said = FText::GetEmpty(); }, nullptr});
	Lines.Add({LOCTEXT("StartNow", "Start it now"), nullptr, nullptr, [this, Mains, Jobs, S]
	{
		UDHMissionSubsystem* M = Jobs();
		if (!M)
		{
			return;
		}
		Said = M->WhyNotStart();
		if (Said.IsEmpty())
		{
			const TSharedRef<SWidget> Keep = AsShared();
			const FName Id = (*Mains)[Story].Id, State = (*Mains)[Story].Parts[Part].Key;
			S->ToggleMenu();		// first the keys go back to the game: a story may want them at once
			if (!M->StartAt(Id, State) && !S->IsMenuOpen())
			{
				UDHSaveSubsystem::Tell(M, LOCTEXT("NotBegun", "The mission could not be started here. Get out into the open and try again."));
			}
		}
	}});
	Lines.Add({LOCTEXT("GiveBack", "End the present mission"), [Jobs]
	{
		const UDHMissionSubsystem* M = Jobs();
		return M && M->Active() ? M->Active()->Name : LOCTEXT("NoneOn", "None");
	}, nullptr, [this, Jobs]
	{
		UDHMissionSubsystem* M = Jobs();
		if (M && M->Active())
		{
			Said = M->WhyNotStart();
			if (Said.IsEmpty())
			{
				M->GiveUp();
			}
		}
	}});
}

void SDHEnemyTestMenu::FillArms()
{
	UDHArsenal* All = Owner.IsValid() ? UDHArsenal::Get(Owner.Get()) : nullptr;
	if (!All)
	{
		return;
	}
	const TWeakObjectPtr<UDHArsenal> S = All;
	const auto InHand = [S](const UDHWeaponData* D)
	{
		TActorIterator<ADHAvocet> It(S->GetWorld());
		if (const int32 Slot = It ? It->Arms->Carried.IndexOfByKey(D) : INDEX_NONE; Slot != INDEX_NONE && !It->IsHidden())
		{
			It->Arms->Draw(Slot);
		}
	};
	TArray<EDHArmKind> Kinds;
	for (const UDHWeaponData* W : All->All())
	{
		Kinds.AddUnique(W->Kind);
	}
	Kind = FMath::Clamp(Kind, -1, Kinds.Num() - 1);
	Lines.Add({LOCTEXT("ArmKind", "Show"), [this, Kinds] { return Kinds.IsValidIndex(Kind) ? UDHArsenal::KindName(Kinds[Kind], true) : LOCTEXT("ArmAll", "All weapons"); },
		[this, N = Kinds.Num() + 1](int32 D) { Kind = (Kind + 1 + D + N) % N - 1; Again(); }, nullptr});
	Gaps.Add(1);
	const UDHWeaponData* Before = nullptr;
	TArray<FName> Shown;
	for (const UDHWeaponData* W : All->All())
	{
		if (Kinds.IsValidIndex(Kind) && W->Kind != Kinds[Kind])
		{
			continue;
		}
		if (Before && Before->Kind != W->Kind)
		{
			Gaps.Add(Lines.Num());
		}
		Before = W;
		const FName Id = UDHArsenal::IdOf(W);
		Shown.Add(Id);
		Lines.Add({W->DisplayName, [S, Id]
		{
			const UDHWeaponData* D = S.IsValid() ? S->Find(Id) : nullptr;
			if (!D || !S->Owns(Id))
			{
				return LOCTEXT("ArmNone", "not yours");
			}
			return D->HasRounds() ? FText::Format(D->bThrown ? LOCTEXT("ArmLeft", "{0} left") : LOCTEXT("ArmRounds", "{0} rounds"), S->Rounds(Id)) : LOCTEXT("ArmYours", "yours");
		}, nullptr, [this, S, Id, InHand]
		{
			const UDHWeaponData* D = S.IsValid() ? S->Find(Id) : nullptr;
			if (!D)
			{
				Said = LOCTEXT("ArmGone", "There is no such weapon.");
			}
			else if (!S->Owns(Id))
			{
				Said = S->Grant(Id) ? FText::Format(LOCTEXT("ArmGiven", "{0}: yours now. It is on your wheel."), D->DisplayName) : FText::Format(LOCTEXT("ArmRefused", "{0} could not be added."), D->DisplayName);
				InHand(D);
			}
			else if (!D->HasRounds())
			{
				Said = FText::Format(LOCTEXT("ArmTwice", "You have the {0} already. One is enough."), D->DisplayName);
				InHand(D);
			}
			else
			{
				const int32 N = S->AddRounds(Id, FMath::Max(D->Pack, D->bThrown ? 1 : D->Capacity));
				Said = N > 0 ? FText::Format(LOCTEXT("ArmMore", "{0}: {1} more, {2} in all."), D->DisplayName, N, S->Rounds(Id)) : FText::Format(LOCTEXT("ArmFull", "{0}: the pouch is full."), D->DisplayName);
				InHand(D);
			}
		}});
	}
	Gaps.Add(Lines.Num());
	Lines.Add({LOCTEXT("ArmEvery", "Give me all of these"), nullptr, nullptr, [this, S, Shown]
	{
		int32 N = 0;
		for (const FName Id : Shown)
		{
			N += S.IsValid() && S->Grant(Id) ? 1 : 0;
		}
		Said = N > 0 ? FText::Format(LOCTEXT("ArmManyGiven", "{0} {0}|plural(one=weapon,other=weapons) added."), N) : LOCTEXT("ArmHadAll", "You had them all already.");
	}});
	Lines.Add({LOCTEXT("ArmFill", "Fill the pouches of these"), nullptr, nullptr, [this, S, Shown]
	{
		int32 N = 0;
		for (const FName Id : Shown)
		{
			N += S.IsValid() ? S->AddRounds(Id, S->Room(Id)) : 0;
		}
		Said = N > 0 ? FText::Format(LOCTEXT("ArmFilled", "{0} {0}|plural(one=round,other=rounds) added."), N) : LOCTEXT("ArmWasFull", "Every pouch is full, or you own none of these.");
	}});
	Lines.Add({LOCTEXT("ArmMarks", "Marks for the shops"), [S] { const UDHPlayerProgress* P = S.IsValid() ? UDHPlayerProgress::Get(S.Get()) : nullptr; return FText::AsNumber(P ? P->GetMarks() : 0); }, nullptr, [this, S]
	{
		if (UDHPlayerProgress* P = S.IsValid() ? UDHPlayerProgress::Get(S.Get()) : nullptr)
		{
			P->Earn(1000, 0);
			Said = LOCTEXT("ArmPaid", "1000 marks added.");
		}
	}});
}

void SDHEnemyTestMenu::Again()
{
	const int32 At = Cursor;
	Fill();
	Cursor = FMath::Clamp(At, 0, FMath::Max(Lines.Num() - 1, 0));
}

void SDHEnemyTestMenu::Fill()
{
	Lines.Reset();
	Gaps.Reset();
	Said = FText::GetEmpty();
	Page == Arms ? FillArms() : Page == Missions ? FillMissions() : FillCombat();
	Cursor = 0;
	List->ClearChildren();
	for (int32 i = 0; i < Lines.Num(); ++i)
	{
		List->AddSlot().AutoHeight().Padding(0, Gaps.Contains(i) ? 10 : 1, 0, 0)[Row(i)];
	}
}

void SDHEnemyTestMenu::Turn(int32 To)
{
	To = (To + Pages) % Pages;
	if (To != Page)
	{
		Page = To;
		Fill();
	}
}

/** The name of a page, over its list: the open one in ink with a red line under it. */
TSharedRef<SWidget> SDHEnemyTestMenu::Head(int32 Which, const FText& Name)
{
	using namespace DHTestInk;
	return SNew(SButton).ButtonStyle(Bare()).ContentPadding(0).IsFocusable(false).Cursor(EMouseCursor::Hand)
		.OnClicked_Lambda([this, Which] { Turn(Which); return FReply::Handled(); })
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()
			[
				SNew(STextBlock).Font(Font("Black", 24)).Text(Name)
					.ColorAndOpacity_Lambda([this, Which] { return FSlateColor(Page == Which ? Ink() : Soft().CopyWithNewOpacity(0.55f)); })
			]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 1, 0, 0)
			[
				SNew(SBox).HeightOverride(3)[SNew(SImage).Image(Flat()).ColorAndOpacity_Lambda([this, Which] { return FSlateColor(Page == Which ? Red() : FLinearColor::Transparent); })]
			]
		];
}

TSharedRef<SWidget> SDHEnemyTestMenu::Row(int32 Index)
{
	using namespace DHTestInk;
	const FLine& L = Lines[Index];
	const bool bDoes = static_cast<bool>(L.Do), bSteps = static_cast<bool>(L.Step);
	TSharedRef<SButton> B = SNew(SButton).ButtonStyle(Bare()).ContentPadding(0).IsFocusable(false).Cursor(EMouseCursor::Hand)
		.OnClicked_Lambda([this, Index]
		{
			Cursor = Index;
			if (Lines[Index].Do)
			{
				Do(Index);
			}
			else
			{
				Step(Index, 1);
			}
			return FReply::Handled();
		});
	B->SetContent(
		SNew(SBorder).BorderImage(Flat()).Padding(FMargin(10, 3))
			.BorderBackgroundColor_Lambda([this, Index] { return FSlateColor(Cursor == Index ? Wash() : FLinearColor::Transparent); })
			.OnMouseMove_Lambda([this, Index](const FGeometry&, const FPointerEvent&) { Cursor = Index; return FReply::Unhandled(); })
		[
			SNew(SHorizontalBox)
			// a red tick in the margin marks the chosen line
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Fill).Padding(0, 1, 10, 1)
			[
				SNew(SBox).WidthOverride(4)
				[
					SNew(SImage).Image(Flat()).ColorAndOpacity_Lambda([this, Index] { return FSlateColor(Cursor == Index ? Red() : FLinearColor::Transparent); })
				]
			]
			+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)
			[
				// lines that do something are set heavier than lines that only hold a value
				SNew(STextBlock).Font(Font(bDoes && !bSteps ? "Bold" : "Regular", 14)).Text(L.Name)
					.ColorAndOpacity_Lambda([this, Index] { return FSlateColor(Cursor == Index ? Ink() : Soft()); })
			]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
			[
				SNew(STextBlock).Font(Font("Bold", 14)).ColorAndOpacity(Ink())
					.Text_Lambda([this, Index, bSteps]
					{
						const FText V = Lines[Index].Value ? Lines[Index].Value() : FText::GetEmpty();
						return bSteps ? FText::Format(LOCTEXT("Stepped", "<  {0}  >"), V) : V;
					})
			]
		]);
	return B;
}

void SDHEnemyTestMenu::Step(int32 Index, int32 Direction)
{
	if (Lines.IsValidIndex(Index) && Lines[Index].Step)
	{
		const TFunction<void(int32)> Go = Lines[Index].Step;		// it may write the list anew
		Go(Direction);
	}
}

void SDHEnemyTestMenu::Do(int32 Index)
{
	if (Lines.IsValidIndex(Index) && Lines[Index].Do)
	{
		const TFunction<void()> Go = Lines[Index].Do;
		Go();
	}
}

FReply SDHEnemyTestMenu::OnKeyDown(const FGeometry& Geo, const FKeyEvent& Event)
{
	const FKey K = Event.GetKey();
	const int32 N = Lines.Num();
	if (K == EKeys::Up || K == EKeys::W || K == EKeys::Gamepad_DPad_Up)
	{
		Cursor = (Cursor + N - 1) % N;
	}
	else if (K == EKeys::Down || K == EKeys::S || K == EKeys::Gamepad_DPad_Down)
	{
		Cursor = (Cursor + 1) % N;
	}
	else if (K == EKeys::Q || K == EKeys::E || K == EKeys::Gamepad_LeftShoulder || K == EKeys::Gamepad_RightShoulder)
	{
		if (!Event.IsRepeat())
		{
			Turn(Page + (K == EKeys::Q || K == EKeys::Gamepad_LeftShoulder ? -1 : 1));
		}
	}
	else if (K == EKeys::Left || K == EKeys::A || K == EKeys::Gamepad_DPad_Left)
	{
		Step(Cursor, -1);
	}
	else if (K == EKeys::Right || K == EKeys::D || K == EKeys::Gamepad_DPad_Right)
	{
		Step(Cursor, 1);
	}
	else if (Event.IsRepeat())
	{
		return FReply::Handled();
	}
	else if (K == EKeys::Enter || K == EKeys::SpaceBar || K == EKeys::Gamepad_FaceButton_Bottom)
	{
		if (Lines[Cursor].Do)
		{
			Do(Cursor);
		}
		else
		{
			Step(Cursor, 1);
		}
	}
	else if (K == EKeys::Escape || K == EKeys::Gamepad_FaceButton_Right)
	{
		if (UDHCombatTestSubsystem* S = Owner.Get())
		{
			const TSharedRef<SWidget> Keep = AsShared();		// closing lets go of the card while it is still handling the press
			S->ToggleMenu();
		}
	}
	else
	{
		return SCompoundWidget::OnKeyDown(Geo, Event);
	}
	return FReply::Handled();
}

FReply SDHEnemyTestMenu::OnMouseButtonDown(const FGeometry&, const FPointerEvent&)
{
	return FReply::Handled().SetUserFocus(SharedThis(this));		// a click beside a line must not take the keys away
}

#undef LOCTEXT_NAMESPACE
