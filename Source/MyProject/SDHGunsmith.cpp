#include "SDHGunsmith.h"

#include "DHArmsComponent.h"
#include "DHArsenal.h"
#include "DHAvocet.h"
#include "DHFightComponent.h"
#include "DHKeys.h"
#include "DHMoveSet.h"
#include "DHPaper.h"
#include "DHProgress.h"
#include "DHWatchSubsystem.h"
#include "GameFramework/PlayerController.h"
#include "Rendering/DrawElements.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SUniformGridPanel.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "DHGunsmith"

namespace DHUi
{
using namespace DHSheet;

namespace DHGunsmithLook
{
	static constexpr float WindowW = UDHGunsmithSubsystem::WindowW, WindowH = UDHGunsmithSubsystem::WindowH;
	static constexpr float SheetX = UDHGunsmithSubsystem::SheetEdge, SheetY = 26.f, SheetW = 640.f, SheetH = 848.f, Edge = 34.f;
}

void SDHGunsmith::Construct(const FArguments& Args)
{
	using namespace DHGunsmithLook;
	Owner = Args._Owner;
	const UDHArsenal* All = UDHArsenal::Get(Owner.Get());
	for (const UDHWeaponData* W : All ? All->All() : TArray<TObjectPtr<UDHWeaponData>>())
	{
		if (W->Price > 0)
		{
			Kinds.AddUnique(W->Kind);
		}
	}
	UDHPlayerProgress* Me = UDHPlayerProgress::Get(Owner.Get());
	if (Me)
	{
		Handle = Me->OnChanged.AddLambda([this] { bDirty = true; });
	}
	TSharedRef<SHorizontalBox> Links = SNew(SHorizontalBox);
	for (int32 I = -1; I < Kinds.Num(); ++I)
	{
		Links->AddSlot().AutoWidth().Padding(0, 0, 14, 0)[Link(I < 0 ? LOCTEXT("All", "All") : UDHArsenal::KindName(Kinds[I], true), [this, I] { return Shelf == I; }, [this, I] { Go(I); }, 14)];
	}
	ChildSlot
	[
		SNew(SScaleBox).Stretch(EStretch::ScaleToFit).HAlign(HAlign_Right).VAlign(VAlign_Center)
		[
			SAssignNew(Whole, SBox).WidthOverride(WindowW).HeightOverride(WindowH).Padding(FMargin(SheetX, SheetY, WindowW - SheetX - SheetW, WindowH - SheetY - SheetH))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().Padding(Edge, 24, Edge, 0)
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Bottom)[Words(LOCTEXT("House", "The Gunsmith's"), 26, true)]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom).Padding(0, 0, 0, 4)
					[
						Words(TAttribute<FText>::CreateLambda([Me] { return Me ? FText::Format(LOCTEXT("Marks", "You have {0} marks"), Me->GetMarks()) : FText::GetEmpty(); }), 15, true, FSlateColor(Red()))
					]
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(Edge, 8, Edge, 8)[Rule()]
				+ SVerticalBox::Slot().AutoHeight().Padding(Edge, 0, Edge, 10)[Links]
				+ SVerticalBox::Slot().AutoHeight().Padding(Edge, 0, Edge - 8, 0)[SAssignNew(Board, SBox).HeightOverride(284)]
				+ SVerticalBox::Slot().AutoHeight().Padding(Edge, 8, Edge, 10)[Rule()]
				+ SVerticalBox::Slot().FillHeight(1.f).Padding(Edge, 0, Edge, 0)[SAssignNew(Detail, SBox)]
				+ SVerticalBox::Slot().AutoHeight().Padding(Edge, 4, Edge, 0)[SNew(SBox).HeightOverride(22)[Words(TAttribute<FText>::CreateLambda([this] { return Answer; }), 14, true, FSlateColor(Red()))]]
				+ SVerticalBox::Slot().AutoHeight().Padding(Edge, 4, Edge, 20)[Words(LOCTEXT("Keys", "Q  E  kinds     Arrows, Enter     Drag to turn, wheel to come nearer     Esc  leaves"), 12, false, FSlateColor(Soft()))]
			]
		]
	];
	Whole->SetRenderOpacity(0.f);
	Build();
}

SDHGunsmith::~SDHGunsmith()
{
	if (UDHPlayerProgress* Me = UDHPlayerProgress::Get(Owner.Get()))
	{
		Me->OnChanged.Remove(Handle);
	}
}

const UDHWeaponData* SDHGunsmith::Marked() const
{
	const UDHArsenal* All = UDHArsenal::Get(Owner.Get());
	return All && Goods.IsValidIndex(Cursor) ? All->Find(Goods[Cursor]) : nullptr;
}

void SDHGunsmith::Tick(const FGeometry& Geo, const double Now, const float Delta)
{
	SCompoundWidget::Tick(Geo, Now, Delta);
	Shown = FMath::FInterpConstantTo(Shown, 1.f, Delta, 3.f);
	Whole->SetRenderOpacity(FMath::Clamp(Shown * 2.f - 1.f, 0.f, 1.f));
	if (bDirty)
	{
		Build();
	}
	if (Owner.IsValid() && Owner->IsOpen() && Goods.IsValidIndex(Cursor))
	{
		Owner->Show(Goods[Cursor]);
	}
}

void SDHGunsmith::Build()
{
	bDirty = false;
	const UDHArsenal* All = UDHArsenal::Get(Owner.Get());
	if (!All)
	{
		return;
	}
	Goods.Reset();
	for (const UDHWeaponData* W : All->All())
	{
		if (W->Price > 0 && (!Kinds.IsValidIndex(Shelf) || W->Kind == Kinds[Shelf]))
		{
			Goods.Add(UDHArsenal::IdOf(W));
		}
	}
	Cursor = FMath::Clamp(Cursor, 0, FMath::Max(Goods.Num() - 1, 0));
	const float Offset = Scroll.IsValid() ? Scroll->GetScrollOffset() : 0.f;
	TSharedRef<SUniformGridPanel> Grid = SNew(SUniformGridPanel).SlotPadding(FMargin(0, 0, 8, 8));
	Tiles.Reset();
	for (int32 I = 0; I < Goods.Num(); ++I)
	{
		Tiles.Add(Tile(I));
		Grid->AddSlot(I % Columns, I / Columns)[Tiles.Last().ToSharedRef()];
	}
	SAssignNew(Scroll, SScrollBox).ScrollBarThickness(FVector2D(5, 5)) + SScrollBox::Slot()[Grid];
	Board->SetContent(Scroll.ToSharedRef());
	Scroll->SetScrollOffset(Offset);
	BuildDetail();
}

TSharedRef<SWidget> SDHGunsmith::Tile(int32 Index)
{
	const UDHArsenal* All = UDHArsenal::Get(Owner.Get());
	const FName Id = Goods[Index];
	const UDHWeaponData* W = All->Find(Id);
	UDHWatchSubsystem* Watch = UDHWatchSubsystem::Get(Owner.Get());
	const bool bHers = All->Owns(Id), bCan = All->WhyNotBuy(Id).IsEmpty();
	const FText Foot = bHers && !W->bThrown ? LOCTEXT("Hers", "yours") : FText::Format(LOCTEXT("Price", "{0} marks"), W->Price);
	const FSlateBrush* B = Watch ? Watch->Icon(W->GetFName()) : nullptr;
	return SNew(SButton).ButtonStyle(Bare()).ContentPadding(0).IsFocusable(false).Cursor(EMouseCursor::Hand)
		.OnClicked_Lambda([this, Index] { Choose(Index); return FReply::Handled(); })
		[
			SNew(SBox).WidthOverride(136).HeightOverride(134)
			[
				SNew(SBorder).BorderImage(Flat()).Padding(2.5f)
				.BorderBackgroundColor_Lambda([this, Index] { return FSlateColor(Cursor == Index ? Red() : Ink().CopyWithNewOpacity(0.28f)); })
				[
					SNew(SBorder).BorderImage(Flat()).Padding(FMargin(7, 5))
					.BorderBackgroundColor_Lambda([this, Index] { return FSlateColor(Cursor == Index ? Wash() : Light()); })
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().FillHeight(1.f)[SNew(SScaleBox).Stretch(EStretch::ScaleToFit)[SNew(SImage).Image(B && B->GetDrawType() != ESlateBrushDrawType::NoDrawType ? B : FStyleDefaults::GetNoBrush())]]
						+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Left)[SNew(SScaleBox).Stretch(EStretch::ScaleToFit).StretchDirection(EStretchDirection::DownOnly)[Words(W->DisplayName, 12, true, FSlateColor(Ink()))]]
						+ SVerticalBox::Slot().AutoHeight()[Words(Foot, 12, true, FSlateColor(bHers && !W->bThrown ? Green() : bCan ? Red() : Soft()))]
					]
				]
			]
		];
}

void SDHGunsmith::BuildDetail()
{
	Acts[0] = Acts[1] = nullptr;
	const UDHWeaponData* W = Marked();
	UDHArsenal* All = UDHArsenal::Get(Owner.Get());
	if (!W)
	{
		Detail->SetContent(SNullWidget::NullWidget);
		return;
	}
	const FName Id = Goods[Cursor];
	const bool bHers = All->Owns(Id);
	TSharedRef<SVerticalBox> V = SNew(SVerticalBox);
	V->AddSlot().AutoHeight()
	[
		SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Bottom)[Words(W->DisplayName, 24, true)]
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom).Padding(0, 0, 0, 4)[Words(W->bTwoHands ? FText::Format(LOCTEXT("TwoHands", "{0}, held with both hands"), UDHArsenal::KindName(W->Kind)) : UDHArsenal::KindName(W->Kind), 13, false, FSlateColor(Soft()))]
	];
	V->AddSlot().AutoHeight().Padding(0, 3, 0, 8)[SNew(SBox).MinDesiredHeight(38)[Words(W->Text, 13, false, FSlateColor(Ink()), true)]];
	// beside the one of its sort that she has in hand, or else the first of that sort that is hers
	const UDHWeaponData* Other = nullptr;
	const APlayerController* PC = Owner->GetWorld()->GetFirstPlayerController();
	const ADHAvocet* A = PC ? Cast<ADHAvocet>(PC->GetPawn()) : nullptr;
	for (const TObjectPtr<UDHWeaponData>& C : A ? A->Arms->Carried : TArray<TObjectPtr<UDHWeaponData>>())
	{
		if (C && C != W && C->bGun == W->bGun && !C->bThrown && !W->bThrown && (!Other || C == A->Arms->GetWeapon()))
		{
			Other = C;
		}
	}
	const auto Line = [&](const FText& Name, TFunction<float(const UDHWeaponData&)> Value, const FText& Unit, bool bLess = false)
	{
		float Most = 1.f;
		for (const UDHWeaponData* C : All->All())
		{
			Most = C->bGun == W->bGun && C->bThrown == W->bThrown ? FMath::Max(Most, Value(*C)) : Most;
		}
		const int32 N = FMath::RoundToInt(Value(*W)), M = Other ? FMath::RoundToInt(Value(*Other)) : N;
		FNumberFormattingOptions O;
		O.AlwaysSign = true;
		V->AddSlot().AutoHeight().Padding(0, 3)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(SBox).WidthOverride(156)[Words(Name, 13, false, FSlateColor(Soft()))]]
			+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)[Gauge(Value(*W) / Most, {}, 8.f)]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(SBox).WidthOverride(74).HAlign(HAlign_Right)[Words(Unit.IsEmpty() ? FText::AsNumber(N) : FText::Format(INVTEXT("{0} {1}"), N, Unit), 14, true)]]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(SBox).WidthOverride(54).HAlign(HAlign_Right)[Words(N == M ? FText::GetEmpty() : FText::AsNumber(N - M, &O), 13, true, FSlateColor((N > M) != bLess ? Green() : Red()))]]
		];
	};
	if (W->bGun)
	{
		Line(LOCTEXT("Damage", "Damage"), [](const UDHWeaponData& D) { return UDHArsenal::HarmOf(D); }, FText::GetEmpty());
		Line(LOCTEXT("Rate", "Shots a minute"), [](const UDHWeaponData& D) { return UDHArsenal::RateOf(D) * 60.f; }, FText::GetEmpty());
		Line(LOCTEXT("Holds", "Shots it holds"), [](const UDHWeaponData& D) { return static_cast<float>(D.Capacity); }, FText::GetEmpty());
		Line(LOCTEXT("Range", "Full force up to"), [](const UDHWeaponData& D) { return D.Reach / 100.f; }, INVTEXT("m"));
		Line(LOCTEXT("Kick", "Kick"), [](const UDHWeaponData& D) { return D.Climb * 10.f; }, FText::GetEmpty(), true);
		if (Other)
		{
			V->AddSlot().AutoHeight().HAlign(HAlign_Right).Padding(0, 2, 0, 0)[Words(FText::Format(LOCTEXT("Beside", "beside your {0}"), Other->DisplayName), 12, false, FSlateColor(Soft()))];
		}
	}
	else if (W->bThrown)
	{
		Line(LOCTEXT("Damage", "Damage"), [](const UDHWeaponData& D) { return D.Damage; }, FText::GetEmpty());
		Line(LOCTEXT("Hull", "Against machines"), [](const UDHWeaponData& D) { return D.Damage * D.MachineHarm; }, FText::GetEmpty());
		Line(LOCTEXT("Blast", "Reaches"), [](const UDHWeaponData& D) { return D.BlastRadius / 100.f; }, INVTEXT("m"));
		Line(LOCTEXT("Fuse", "Goes off after"), [](const UDHWeaponData& D) { return D.Fuse; }, INVTEXT("s"));
	}
	else
	{
		// what its own blows do, read from the moves that go with it
		const UDHMoveSet* Set = A && A->Fight ? A->Fight->GetMoves() : nullptr;
		const auto Best = [Set](const UDHWeaponData& D, const TCHAR* Which, float FDHMove::* What)
		{
			float Most = 0.f;
			const FString Of = D.Prefix.ToString() + Which;
			for (const FDHMove& M : Set ? Set->Moves : TArray<FDHMove>())
			{
				Most = M.HasTool() && M.Name.ToString().StartsWith(Of) ? FMath::Max(Most, M.*What) : Most;
			}
			return Most;
		};
		Line(LOCTEXT("LightBlow", "Quick blow"), [Best](const UDHWeaponData& D) { return Best(D, TEXT("Light_"), &FDHMove::Damage) * D.Edge; }, FText::GetEmpty());
		Line(LOCTEXT("HeavyBlow", "Heavy blow"), [Best](const UDHWeaponData& D) { return Best(D, TEXT("Heavy"), &FDHMove::Damage) * D.Edge; }, FText::GetEmpty());
		Line(LOCTEXT("BlowReach", "Reach"), [Best](const UDHWeaponData& D) { return FMath::Max(Best(D, TEXT("Light_"), &FDHMove::Reach), Best(D, TEXT("Heavy"), &FDHMove::Reach)); }, INVTEXT("cm"));
		if (Other)
		{
			V->AddSlot().AutoHeight().HAlign(HAlign_Right).Padding(0, 2, 0, 0)[Words(FText::Format(LOCTEXT("Beside", "beside your {0}"), Other->DisplayName), 12, false, FSlateColor(Soft()))];
		}
	}
	V->AddSlot().FillHeight(1.f)[SNullWidget::NullWidget];
	if (bHers && W->HasRounds())
	{
		V->AddSlot().AutoHeight().Padding(0, 0, 0, 6)[Words(FText::Format(W->bThrown ? LOCTEXT("HasBombs", "You have {0} of {1}.") : LOCTEXT("HasRounds", "You have {0} rounds for it, and room for {1}."), All->Rounds(Id), W->GetMost() + (W->bThrown ? 0 : W->Capacity)), 13, true)];
	}
	const auto Heard = [this](const TCHAR* Name) { UDHWatchSubsystem::Get(Owner.Get())->Sound(Name, 0.7f); };
	const bool bRounds = bHers && W->bGun;
	const FText Why = bRounds ? All->WhyNotLoad(Id) : All->WhyNotBuy(Id);
	const int32 Costs = bRounds ? W->PackPrice : W->Price;
	const FText What = bRounds ? FText::Format(LOCTEXT("BuyRounds", "Buy {0} rounds"), W->Pack) : W->bThrown && bHers ? FText::Format(LOCTEXT("BuyMore", "Buy {0} more"), FMath::Max(W->Pack, 1)) : LOCTEXT("Buy", "Buy it");
	const auto Buy = [this, All, Id, bRounds, bHers, Heard, Name = W->DisplayName, bThrown = W->bThrown]
	{
		const int32 Had = All->Rounds(Id);
		if (bRounds ? All->BuyRounds(Id) : All->Buy(Id))
		{
			Heard(bRounds ? TEXT("SW_DH_RoundIn") : TEXT("SW_DH_GunCock"));
			Answer = bRounds ? FText::Format(LOCTEXT("GotRounds", "{0} rounds more for the {1}."), All->Rounds(Id) - Had, Name) : bHers ? FText::Format(LOCTEXT("GotMore", "{0}: you have {1} now."), Name, All->Rounds(Id))
				: FText::Format(LOCTEXT("Got", "The {0} is yours. It is on your wheel."), Name);
		}
	};
	const bool bShow = !bHers || W->HasRounds();
	Acts[0] = bShow && Why.IsEmpty() ? TFunction<void()>(Buy) : TFunction<void()>();
	if (bShow)
	{
		V->AddSlot().AutoHeight()
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Plate(What, Buy, Why.IsEmpty(), LOCTEXT("Enter", "Enter"))]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(16, 0, 0, 0)[Words(FText::Format(LOCTEXT("Price", "{0} marks"), Costs), 20, true, FSlateColor(Red()))]
			+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center).Padding(14, 0, 0, 0)[Words(Why, 13, true, FSlateColor(Soft()), true)]
		];
	}
	else
	{
		V->AddSlot().AutoHeight()[Words(LOCTEXT("Yours", "It is yours."), 15, true, FSlateColor(Green()))];
	}
	Detail->SetContent(V);
}

// ---------------------------------------------------------------------------------------------- what the player does
void SDHGunsmith::Go(int32 To)
{
	const int32 N = Kinds.Num() + 1;
	Shelf = (To + 1 + N) % N - 1;
	Scroll.Reset();
	Cursor = 0;
	Build();
	Choose(0);
}

void SDHGunsmith::Choose(int32 Index, bool bHeard)
{
	if (!Goods.IsValidIndex(Index))
	{
		return;
	}
	Cursor = Index;
	Answer = FText::GetEmpty();
	if (bHeard)
	{
		UDHWatchSubsystem::Get(Owner.Get())->Sound(TEXT("SW_DH_PenTick"), 0.5f);
	}
	if (Scroll.IsValid() && Tiles.IsValidIndex(Index))
	{
		Scroll->ScrollDescendantIntoView(Tiles[Index], true);
	}
	BuildDetail();
}

void SDHGunsmith::Press(int32 Button)
{
	if (Acts[Button])
	{
		const TFunction<void()> Click = Acts[Button];		// the page may be built anew under it
		Click();
	}
}

void SDHGunsmith::Close()
{
	const TSharedRef<SWidget> Keep = AsShared();		// closing takes this widget away: it must last until the call is over
	if (UDHWatchSubsystem* W = UDHWatchSubsystem::Get(Owner.Get()))
	{
		W->CloseSheet();
	}
}

FReply SDHGunsmith::OnKeyDown(const FGeometry& Geo, const FKeyEvent& Event)
{
	const FKey K = Event.GetKey();
	if (!Owner.IsValid())
	{
		return FReply::Handled();
	}
	if (K == EKeys::Escape || K == EKeys::Gamepad_FaceButton_Right || (FDHKeys::Is(EDHAct::Use, K) && !Event.IsRepeat()))
	{
		Close();
	}
	else if (K == EKeys::Q || K == EKeys::Gamepad_LeftShoulder)
	{
		Go(Shelf - 1);
	}
	else if (K == EKeys::E || K == EKeys::Tab || K == EKeys::Gamepad_RightShoulder)
	{
		Go(Shelf + 1);
	}
	else if (K == EKeys::Left || K == EKeys::A || K == EKeys::Gamepad_DPad_Left)
	{
		Choose(FMath::Max(Cursor - 1, 0));
	}
	else if (K == EKeys::Right || K == EKeys::D || K == EKeys::Gamepad_DPad_Right)
	{
		Choose(FMath::Min(Cursor + 1, Goods.Num() - 1));
	}
	else if (K == EKeys::Up || K == EKeys::W || K == EKeys::Gamepad_DPad_Up)
	{
		Choose(Cursor >= Columns ? Cursor - Columns : Cursor);
	}
	else if (K == EKeys::Down || K == EKeys::S || K == EKeys::Gamepad_DPad_Down)
	{
		Choose(FMath::Min(Cursor + Columns, Goods.Num() - 1));
	}
	else if (K == EKeys::Z || K == EKeys::Gamepad_LeftTrigger)
	{
		Owner->Turn(-30.f);
	}
	else if (K == EKeys::X || K == EKeys::Gamepad_RightTrigger)
	{
		Owner->Turn(30.f);
	}
	else if ((K == EKeys::Enter || K == EKeys::SpaceBar || K == EKeys::Gamepad_FaceButton_Bottom) && !Event.IsRepeat())
	{
		Press(0);
	}
	return FReply::Handled();
}

FReply SDHGunsmith::OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& Event)
{
	const FVector2f Size(Geo.GetLocalSize());
	const float K = FMath::Min(Size.X / DHGunsmithLook::WindowW, Size.Y / DHGunsmithLook::WindowH);
	bHeld = Geo.AbsoluteToLocal(Event.GetScreenSpacePosition()).X < Size.X - (DHGunsmithLook::WindowW - DHGunsmithLook::SheetX) * K;
	const FReply R = FReply::Handled().SetUserFocus(SharedThis(this));
	return bHeld ? FReply(R).CaptureMouse(SharedThis(this)) : R;
}

FReply SDHGunsmith::OnMouseButtonUp(const FGeometry&, const FPointerEvent&)
{
	bHeld = false;
	return FReply::Handled().ReleaseMouseCapture();
}

FReply SDHGunsmith::OnMouseMove(const FGeometry&, const FPointerEvent& Event)
{
	if (!bHeld || !Owner.IsValid())
	{
		return FReply::Unhandled();
	}
	Owner->Turn(-Event.GetCursorDelta().X * 0.45f, Event.GetCursorDelta().Y * 0.3f);
	return FReply::Handled();
}

FReply SDHGunsmith::OnMouseWheel(const FGeometry&, const FPointerEvent& Event)
{
	if (!Owner.IsValid())
	{
		return FReply::Unhandled();
	}
	Owner->Nearer(Event.GetWheelDelta() * 0.25f);
	return FReply::Handled();
}

int32 SDHGunsmith::OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const
{
	using namespace DHGunsmithLook;
	const FVector2f Size(Geo.GetLocalSize());
	const float K = FMath::Min(Size.X / WindowW, Size.Y / WindowH), Grown = FMath::InterpEaseOut(0.f, 1.f, Shown, 2.5f);
	const FVector2f Zero(Size.X - WindowW * K, (Size.Y - WindowH * K) * 0.5f);
	if (Shown > 0.02f)
	{
		Sheet(Out, Layer, Geo, Zero + FVector2f(SheetX + SheetW * (1.f - Grown), SheetY) * K, FVector2f(SheetW * Grown, SheetH) * K, K, 5.3f);
	}
	return SCompoundWidget::OnPaint(Args, Geo, Cull, Out, Layer + 6, Style, bEnabled);
}
}

#undef LOCTEXT_NAMESPACE
