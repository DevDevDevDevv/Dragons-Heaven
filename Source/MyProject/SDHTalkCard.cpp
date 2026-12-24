#include "SDHTalkCard.h"

#include "DHKeys.h"

#include "DHCrowdSubsystem.h"
#include "Algo/BinarySearch.h"
#include "Brushes/SlateColorBrush.h"
#include "Brushes/SlateNoResource.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Engine/World.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Rendering/DrawElements.h"
#include "Rendering/SlateRenderer.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SDPIScaler.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "DHTalk"

namespace DHTalkInk
{
	static FLinearColor Hex(const TCHAR* H, float A = 1.f)
	{
		FLinearColor C = FLinearColor::FromSRGBColor(FColor::FromHex(H));
		C.A = A;
		return C;
	}
	static FLinearColor Paper() { return Hex(TEXT("F6EFDC")); }
	static FLinearColor Ink() { return Hex(TEXT("2B211B")); }
	static FLinearColor Red() { return Hex(TEXT("A8452F")); }
	static FLinearColor Straw() { return Hex(TEXT("E7C987")); }
	static FSlateFontInfo Font(const ANSICHAR* Face, int32 Size) { return FCoreStyle::GetDefaultFontStyle(FName(Face), Size); }
	static const FSlateFontInfo& Speech()
	{
		static const FSlateFontInfo F = [] { FSlateFontInfo Q = Font("BoldItalic", 12); Q.LetterSpacing = 30; return Q; }();
		return F;
	}
	constexpr float Words = 268.f;                                          // a line of speech is never longer
	constexpr float Edge = 2.5f, Delay = 0.55f;                             // the ink line; the eye arrives before the first word

	static const FSlateBrush* Sheet() { static const FSlateRoundedBoxBrush B(Paper(), 13.f, Ink(), Edge); return &B; }
	static const FSlateBrush* Tab() { static const FSlateRoundedBoxBrush B(Paper(), 2.f, Ink(), Edge); return &B; }
	static const FSlateBrush* Row() { static const FSlateRoundedBoxBrush B(FLinearColor::White, 11.f, Ink(), 2.f); return &B; }
	static const FSlateBrush* Cap() { static const FSlateRoundedBoxBrush B(FLinearColor::White, 6.f); return &B; }
	static const FButtonStyle* Bare()
	{
		static const FButtonStyle S = FButtonStyle().SetNormal(FSlateNoResource()).SetHovered(FSlateNoResource()).SetPressed(FSlateNoResource()).SetNormalPadding(FMargin(0)).SetPressedPadding(FMargin(0, 1, 0, 0));
		return &S;
	}

	/** Lines are broken before a word is written, so that no word begins on one line and jumps to the next. */
	static FString Wrap(const FString& Text)
	{
		const TSharedRef<FSlateFontMeasure> M = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
		TArray<FString> Pieces;
		Text.ParseIntoArray(Pieces, TEXT(" "));
		FString Out, Now;
		for (const FString& W : Pieces)
		{
			const FString Longer = Now.IsEmpty() ? W : Now + TEXT(" ") + W;
			if (!Now.IsEmpty() && M->Measure(Longer, Speech()).X > Words)
			{
				Out += Now + TEXT("\n");
				Now = W;
			}
			else
			{
				Now = Longer;
			}
		}
		return Out + Now;
	}
}

void SDHTalkCard::Construct(const FArguments& InArgs)
{
	using namespace DHTalkInk;
	Owner = InArgs._Owner;
	Person = InArgs._Person;
	Opened = FSlateApplication::Get().GetCurrentTime();
	UDHCrowdSubsystem* S = Owner.Get();
	if (!S || !S->GetPeople().IsValidIndex(Person))
	{
		return;
	}
	const FDHResident& P = S->GetPeople()[Person];
	SAssignNew(Answers, SVerticalBox);
	const auto Shown = [this](float From) { return FMath::Clamp((float(FSlateApplication::Get().GetCurrentTime() - Opened) - From) / 0.16f, 0.f, 1.f); };
	ChildSlot.HAlign(HAlign_Fill).VAlign(VAlign_Fill)
	[
		SNew(SDPIScaler).DPIScale_Lambda([this] { return FMath::Max(GetCachedGeometry().GetLocalSize().Y / 900.f, 0.5f); })
		[
			SNew(SBox).HAlign(HAlign_Left).VAlign(VAlign_Top).Padding_Lambda([this] { return FMargin(Hang.X, Hang.Y, 0, 0); })
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Left)
				[
					SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush("NoBorder")).Padding(0)
					.ColorAndOpacity_Lambda([Shown] { return FLinearColor(1, 1, 1, Shown(DHTalkInk::Delay - 0.12f)); })
					[
						SNew(SOverlay)
						// what they say: the balloon is as large as the whole line will be
						+ SOverlay::Slot().Padding(0, 13, 0, 0)
						[
							SAssignNew(Balloon, SBorder).BorderImage(Sheet()).Padding(FMargin(17, 19, 15, 13))
							[
								SNew(SBox).MinDesiredWidth(150)
								.WidthOverride_Lambda([this] { return FOptionalSize(Wide); })
								.HeightOverride_Lambda([this] { return FOptionalSize(High); })
								[
									SNew(STextBlock).Font(Speech()).ColorAndOpacity(Ink()).Text_Lambda([this] { return Spoken(); })
								]
							]
						]
						// who says it
						+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(12, 0, 0, 0)
						[
							SNew(SBorder).BorderImage(Tab()).Padding(FMargin(9, 4, 10, 4))
							[
								SNew(SHorizontalBox)
								+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
								[
									SNew(STextBlock).Font(Font("BlackItalic", 10)).ColorAndOpacity(Ink()).Text(FText::FromString(P.Look.Name + TEXT(":")).ToUpper())
								]
								+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(5, 0, 0, 0)
								[
									SNew(STextBlock).Font(Font("BlackItalic", 10)).ColorAndOpacity(Red()).Text(UDHCrowdSubsystem::Trade(P).ToUpper())
								]
							]
						]
					]
				]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Left).Padding(20, 11, 0, 0)[Answers.ToSharedRef()]
			]
		]
	];
	Show(EDHTalkTopic::Greeting);
}

void SDHTalkCard::Offer()
{
	UDHCrowdSubsystem* S = Owner.Get();
	if (!S || !Answers.IsValid() || !S->GetPeople().IsValidIndex(Person) || !S->GetKit())
	{
		return;
	}
	const FDHResident& P = S->GetPeople()[Person];
	TArray<int32> Open;
	S->Choices(Person, Open);
	Topics.Reset();
	for (const int32 A : Open)
	{
		Topics.Add({A, S->GetKit()->Asks[A].Text});
	}
	// goodbye is not the same to everybody either
	const FText Bye = !P.Title.IsEmpty() ? LOCTEXT("ByeTitle", "Good. I will look at the drawings.") : P.Job == EDHCivilJob::Guard ? LOCTEXT("ByeGuard", "I'll move along.") : P.Job == EDHCivilJob::Merchant ? LOCTEXT("ByeMerchant", "Just looking. Thank you.")
		: P.Job == EDHCivilJob::Worker ? LOCTEXT("ByeWorker", "I'll let you get back to it.") : P.Job == EDHCivilJob::Porter ? LOCTEXT("ByePorter", "Don't let me hold you up.")
		: P.Look.bOld ? LOCTEXT("ByeOld", "Take care of yourself.") : LOCTEXT("Bye", "Goodbye.");
	Topics.Add({-1, Bye});
	Answers->ClearChildren();
	for (int32 I = 0; I < Topics.Num(); ++I)
	{
		Answers->AddSlot().AutoHeight().HAlign(HAlign_Left).Padding(0, I ? 4 : 0, 0, 0)[Choice(I)];
	}
}

void SDHTalkCard::Lips()
{
	UDHCrowdSubsystem* S = Owner.Get();
	if (!S)
	{
		return;
	}
	const float T = float(FSlateApplication::Get().GetCurrentTime() - Began);
	const int32 At = Algo::UpperBound(When, T) - 1;
	if (At < 0 || T > When.Last() + .08f || T - When[At] > .13f)
	{
		S->Mouth(0.f, 0.f);                                                // before, after, and at a comma the lips meet
		return;
	}
	// nobody shapes every letter: the vowel that is nearest rules, and lips that meet for a b, an m or a p close it
	float Open = 0.f, Round = 0.f, Weight = 0.f;
	for (int32 I = FMath::Max(At - 2, 0); I <= FMath::Min(At + 2, Line.Len() - 1); ++I)
	{
		float O = -1.f, R = 0.f;
		switch (FChar::ToUpper(Line[I]))
		{
		case 'A': O = 1.f; break;
		case 'E': O = .62f; R = -.75f; break;
		case 'I': case 'Y': O = .5f; R = -1.f; break;
		case 'O': O = .95f; R = .7f; break;
		case 'U': case 'W': O = .7f; R = 1.f; break;
		case 'B': case 'M': case 'P': O = 0.f; break;
		case 'F': case 'V': O = .12f; R = -.3f; break;
		default: O = FChar::IsAlpha(Line[I]) ? .28f : .05f; break;
		}
		const float W = I == At ? 1.f : FMath::Abs(I - At) == 1 ? .45f : .1f;
		Open += O * W;
		Round += R * W;
		Weight += W;
	}
	S->Mouth(FMath::Clamp((Open / Weight - .2f) * 2.1f, 0.f, 1.1f), FMath::Clamp(Round / Weight * 1.4f, -1.f, 1.f));
}

int32 SDHTalkCard::OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Clip, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const
{
	// the edges of the picture step back while two people talk
	const float A = FMath::SmoothStep(0.f, 1.f, float(FSlateApplication::Get().GetCurrentTime() - Opened) / 0.5f);
	const FVector2f Size = Geo.GetLocalSize();
	const FLinearColor Dark = DHTalkInk::Hex(TEXT("1B1410"));
	const auto Fade = [&](EOrientation Way, float From, float To, float AtStart, float AtEnd)
	{
		const bool bAcross = Way == Orient_Vertical;                         // stops of a "vertical" gradient run from left to right
		const float L = bAcross ? Size.X : Size.Y;
		const FVector2f At = bAcross ? FVector2f(From * L, 0) : FVector2f(0, From * L), Extent = bAcross ? FVector2f((To - From) * L, Size.Y) : FVector2f(Size.X, (To - From) * L);
		TArray<FSlateGradientStop> Stops;
		for (int32 I = 0; I <= 6; ++I)
		{
			const float T = I / 6.f, Ease = T * T * (3.f - 2.f * T);
			Stops.Add(FSlateGradientStop(FVector2f(T * Extent.X, T * Extent.Y), Dark.CopyWithNewOpacity(A * FMath::Lerp(AtStart, AtEnd, Ease))));
		}
		FSlateDrawElement::MakeGradient(Out, Layer, Geo.ToPaintGeometry(Extent, FSlateLayoutTransform(At)), Stops, Way);
	};
	Fade(Orient_Horizontal, 0.72f, 1.f, 0.f, 0.45f);
	Fade(Orient_Horizontal, 0.f, 0.22f, 0.42f, 0.f);
	Fade(Orient_Vertical, 0.f, 0.28f, 0.52f, 0.f);
	Fade(Orient_Vertical, 0.72f, 1.f, 0.f, 0.52f);
	int32 Top = SCompoundWidget::OnPaint(Args, Geo, Clip, Out, Layer + 1, Style, bEnabled);
	const float Seen = FMath::Clamp((float(FSlateApplication::Get().GetCurrentTime() - Opened) - DHTalkInk::Delay + 0.12f) / 0.16f, 0.f, 1.f);
	if (bPlaced && Balloon.IsValid() && Seen > 0.f)
	{
		// the tail: it leaves the balloon's lower left and bends to the mouth
		const float Scale = FMath::Max(Size.Y / 900.f, 0.5f);
		const FGeometry& G = Balloon->GetCachedGeometry();
		const FVector2f From = FVector2f(Geo.AbsoluteToLocal(G.GetAbsolutePosition())), To0 = FVector2f(Geo.AbsoluteToLocal(G.GetAbsolutePositionAtCoordinates(FVector2f(1, 1))));
		const float Rim = DHTalkInk::Edge * Scale, X = From.X + Rim * 0.5f;
		const float Low = FMath::Min(To0.Y - 13.f * Scale, From.Y + 66.f * Scale), Hi = Low - 23.f * Scale;
		const FVector2f Tip = Mouth * Scale;
		const FVector2f Foot[2] = {FVector2f(X, Hi), FVector2f(X, Low)};
		TArray<FVector2f> Side[2];
		for (int32 K = 0; K < 2; ++K)
		{
			const FVector2f Bend = FMath::Lerp(Foot[K], Tip, 0.5f) + FVector2f(0, (K ? 7.f : 10.f) * -Scale);
			for (int32 I = 0; I <= 10; ++I)
			{
				const float T = I / 10.f;
				Side[K].Add(Foot[K] * FMath::Square(1.f - T) + Bend * (2.f * T * (1.f - T)) + Tip * (T * T));
			}
		}
		const FSlateRenderTransform& To = Geo.GetAccumulatedRenderTransform();
		const FColor Fill = DHTalkInk::Paper().CopyWithNewOpacity(Seen).ToFColor(true);
		TArray<FSlateVertex> V;
		TArray<SlateIndex> N;
		const auto Add = [&](const FVector2f& P) { V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(To, P, FVector2f::ZeroVector, Fill)); };
		Add(Foot[0] + FVector2f(Rim * 1.2f, 0));
		Add(Foot[1] + FVector2f(Rim * 1.2f, 0));
		for (int32 I = 0; I <= 10; ++I)
		{
			Add(Side[0][I]);
			Add(Side[1][I]);
		}
		for (int32 I = 0; I + 3 < V.Num(); I += 2)
		{
			N.Append({SlateIndex(I), SlateIndex(I + 1), SlateIndex(I + 2), SlateIndex(I + 1), SlateIndex(I + 3), SlateIndex(I + 2)});
		}
		FSlateDrawElement::MakeCustomVerts(Out, ++Top, FSlateApplication::Get().GetRenderer()->GetResourceHandle(*FCoreStyle::Get().GetBrush("WhiteBrush")), V, N, nullptr, 0, 0);
		++Top;
		for (int32 K = 0; K < 2; ++K)
		{
			FSlateDrawElement::MakeLines(Out, Top, Geo.ToPaintGeometry(), MoveTemp(Side[K]), ESlateDrawEffect::None, DHTalkInk::Ink().CopyWithNewOpacity(Seen), true, Rim);
		}
	}
	return Top;
}

void SDHTalkCard::Tick(const FGeometry& Geo, const double Now, const float Dt)
{
	SCompoundWidget::Tick(Geo, Now, Dt);
	Lips();
	const UDHCrowdSubsystem* S = Owner.Get();
	const APlayerController* PC = S && S->GetWorld() ? S->GetWorld()->GetFirstPlayerController() : nullptr;
	int32 W = 0, H = 0;
	FVector2D At;
	if (!PC || !S->GetPeople().IsValidIndex(Person))
	{
		return;
	}
	PC->GetViewportSize(W, H);
	const FVector Face = S->FaceOf(S->GetPeople()[Person]);
	if (H <= 0 || !UGameplayStatics::ProjectWorldToScreen(PC, Face, At, false))
	{
		return;
	}
	// everything is measured on a screen 900 high; half the head is as wide as the eye makes it
	const float K = 900.f / H;
	FVector2D Beside;
	const FVector Right = FRotationMatrix(PC->PlayerCameraManager ? PC->PlayerCameraManager->GetCameraRotation() : FRotator::ZeroRotator).GetUnitAxis(EAxis::Y);
	const float Head = UGameplayStatics::ProjectWorldToScreen(PC, Face + Right * 15.0, Beside, false) ? float(Beside.X - At.X) * K : 60.f;
	const FVector2f Point(float(At.X) * K + Head * 1.05f, float(At.Y) * K + Head * 0.35f);
	const float Room = W * K;
	const FVector2f Want(FMath::Clamp(Point.X + 46.f, 20.f, Room - 340.f), FMath::Clamp(Point.Y - 118.f, 24.f, 560.f));
	const float Ease = bPlaced && Now - Opened > 1.2 ? 1.f - FMath::Exp(-Dt * 9.f) : 1.f;
	Hang = FMath::Lerp(Hang, Want, Ease);
	Mouth = FMath::Lerp(Mouth, Point, Ease);
	bPlaced = true;
}

float SDHTalkCard::Since() const
{
	return float(FSlateApplication::Get().GetCurrentTime() - Began) - (When.Num() ? When.Last() : 0.f) - 0.12f;
}

float SDHTalkCard::Up(int32 Index) const
{
	const float T = FMath::Clamp((Since() - Index * 0.07f) / 0.18f, 0.f, 1.f);
	return bLeaving ? 0.f : 1.f - FMath::Square(1.f - T);
}

FText SDHTalkCard::Spoken() const
{
	return FText::FromString(Line.Left(Algo::UpperBound(When, float(FSlateApplication::Get().GetCurrentTime() - Began))));
}

FText SDHTalkCard::Show(EDHTalkTopic Topic)
{
	UDHCrowdSubsystem* S = Owner.Get();
	if (!S || bLeaving)
	{
		return FText::GetEmpty();
	}
	const FText T = S->Say(Person, Topic);
	Write(T, Topic == EDHTalkTopic::Farewell);
	return T;
}

void SDHTalkCard::Write(const FText& T, bool bLast)
{
	Line = DHTalkInk::Wrap(T.ToString().ToUpper());
	const FVector2f Whole = FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Line, DHTalkInk::Speech());
	Wide = FMath::Max(Whole.X + 13.f, 170.f);                              // slanted letters lean out of their measure
	High = Whole.Y + 1.f;
	When.Reset(Line.Len());
	float At = FMath::Max(DHTalkInk::Delay - float(FSlateApplication::Get().GetCurrentTime() - Opened), 0.06f);
	for (int32 I = 0; I < Line.Len(); ++I)
	{
		When.Add(At);
		const TCHAR C = Line[I];
		const bool bEnds = I + 1 < Line.Len() && FChar::IsWhitespace(Line[I + 1]);
		At += 1.f / 48.f + (bEnds && (C == '.' || C == '?' || C == '!') ? 0.24f : bEnds && (C == ',' || C == ':' || C == ';') ? 0.10f : 0.f);
	}
	Began = FSlateApplication::Get().GetCurrentTime();
	Cursor = -1;
	if (!bLast)
	{
		Offer();
	}
	else
	{
		bLeaving = true;
		RegisterActiveTimer(At + 1.1f, FWidgetActiveTimerDelegate::CreateSP(this, &SDHTalkCard::Leave));
	}
}

bool SDHTalkCard::Hurry()
{
	const double Now = FSlateApplication::Get().GetCurrentTime();
	if (When.IsEmpty() || Now - Began >= When.Last())
	{
		return false;
	}
	Began = Now - When.Last();
	return true;
}

EActiveTimerReturnType SDHTalkCard::Leave(double, float)
{
	const TSharedRef<SWidget> Keep = AsShared();
	if (UDHCrowdSubsystem* S = Owner.Get())
	{
		S->CloseTalk();
	}
	return EActiveTimerReturnType::Stop;
}

TSharedRef<SWidget> SDHTalkCard::Choice(int32 Index)
{
	using namespace DHTalkInk;
	const TSharedRef<SButton> B = SNew(SButton).ButtonStyle(Bare()).ContentPadding(0).IsFocusable(false).Cursor(EMouseCursor::Hand).OnClicked_Lambda([this, Index] { Pick(Index); return FReply::Handled(); });
	B->SetContent(
		SNew(SBorder).BorderImage(Row()).Padding(FMargin(4, 4, 13, 4))
			.BorderBackgroundColor_Lambda([this, Index] { return FSlateColor(Cursor == Index ? Straw() : Paper()); })
			.OnMouseMove_Lambda([this, Index](const FGeometry&, const FPointerEvent&) { Cursor = Index; return FReply::Unhandled(); })
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 10, 0)
			[
				SNew(SBox).WidthOverride(20).HeightOverride(19)
				[
					SNew(SBorder).BorderImage(Cap()).Padding(0).HAlign(HAlign_Center).VAlign(VAlign_Center)
						.BorderBackgroundColor_Lambda([this, Index] { return FSlateColor(Cursor == Index ? Red() : Ink()); })
					[
						SNew(STextBlock).Font(Font("Bold", 11)).ColorAndOpacity(Paper()).Text(FText::AsNumber(Index + 1))
					]
				]
			]
			+ SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)
			[
				SNew(STextBlock).Font(Font("BoldItalic", 10)).ColorAndOpacity(Ink()).Text(Topics[Index].Value.ToUpper())
			]
		]);

	return SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush("NoBorder")).Padding(0)
		.ColorAndOpacity_Lambda([this, Index] { return FLinearColor(1, 1, 1, Up(Index)); })
		.RenderTransform_Lambda([this, Index] { return TOptional<FSlateRenderTransform>(FSlateRenderTransform(FVector2f((Up(Index) - 1.f) * 14.f, 0.f))); })
		.Visibility_Lambda([this, Index] { return Up(Index) > 0.02f ? EVisibility::Visible : EVisibility::Hidden; })
		[
			B
		];
}

void SDHTalkCard::Pick(int32 Index)
{
	if (!bLeaving && Topics.IsValidIndex(Index) && !Hurry())
	{
		const int32 Ask = Topics[Index].Key;
		UDHCrowdSubsystem* S = Owner.Get();
		if (Ask < 0 || !S)
		{
			Show(EDHTalkTopic::Farewell);
		}
		else
		{
			Write(S->Answer(Person, Ask), false);
		}
	}
}

FReply SDHTalkCard::OnKeyDown(const FGeometry& Geo, const FKeyEvent& Event)
{
	const FKey K = Event.GetKey();
	if (Event.IsRepeat())
	{
		return FReply::Handled();
	}
	static const FKey Numbers[][2] = {{EKeys::One, EKeys::NumPadOne}, {EKeys::Two, EKeys::NumPadTwo}, {EKeys::Three, EKeys::NumPadThree}, {EKeys::Four, EKeys::NumPadFour}, {EKeys::Five, EKeys::NumPadFive}};
	for (int32 I = 0; I < UE_ARRAY_COUNT(Numbers); ++I)
	{
		if (K == Numbers[I][0] || K == Numbers[I][1])
		{
			Pick(I);
			return FReply::Handled();
		}
	}
	if (K == EKeys::Up || K == EKeys::W || K == EKeys::Gamepad_DPad_Up)
	{
		Cursor = Cursor < 0 ? Topics.Num() - 1 : (Cursor + Topics.Num() - 1) % Topics.Num();
	}
	else if (K == EKeys::Down || K == EKeys::S || K == EKeys::Gamepad_DPad_Down)
	{
		Cursor = (Cursor + 1) % Topics.Num();
	}
	else if (K == EKeys::Enter || K == EKeys::SpaceBar || K == EKeys::Gamepad_FaceButton_Bottom)
	{
		if (!Hurry())
		{
			Pick(Cursor);
		}
	}
	else if (K == EKeys::Escape || FDHKeys::Is(EDHAct::Use, K) || K == EKeys::Gamepad_FaceButton_Right || K == EKeys::Gamepad_FaceButton_Top)
	{
		if (bLeaving)
		{
			Leave(0, 0);
		}
		else
		{
			Show(EDHTalkTopic::Farewell);
		}
	}
	else
	{
		return SCompoundWidget::OnKeyDown(Geo, Event);
	}
	return FReply::Handled();
}

FReply SDHTalkCard::OnMouseButtonDown(const FGeometry&, const FPointerEvent&)
{
	if (!Hurry() && bLeaving)
	{
		Leave(0, 0);
		return FReply::Handled();
	}
	return FReply::Handled().SetUserFocus(SharedThis(this));
}

#undef LOCTEXT_NAMESPACE
