#include "DHWheel.h"

#include "DHArmsComponent.h"
#include "DHArsenal.h"
#include "DHAvocet.h"
#include "DHDragonsFire.h"
#include "DHGunComponent.h"
#include "DHKeys.h"
#include "DHPaper.h"
#include "DHTitleSubsystem.h"
#include "DHWatchSubsystem.h"
#include "DHWeaponData.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "Engine/Texture2D.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"
#include "UObject/StrongObjectPtr.h"
#include "Widgets/SLeafWidget.h"

#define LOCTEXT_NAMESPACE "DHWheel"

// ---------------------------------------------------------------------------------------------- how it is drawn
// A brass instrument with a paper dial. Everything here only reads the subsystem; what is marked, turned and taken is decided further down.
// All sizes are for a screen 1080 high.
namespace DHWheelLook
{
	constexpr float Rim = 132.f;			// the paper ends here
	constexpr float Groove = 136.f;			// thin brass, then a dark groove, then the thick brass
	constexpr float Bezel = 154.f;
	constexpr float Hub = 58.f;
	constexpr float Collar = 66.f;			// the muted ring round the middle
	constexpr float Pop = 0.07f;			// how much larger the marked slice stands
	constexpr float CardWide = 312.f, CardHigh = 98.f, Notch = 13.f, Bevel = 13.f;
	constexpr float Sun = 225.f;			// the light falls from the upper left

	FVector2f Way(float Deg) { return FVector2f(FMath::Cos(FMath::DegreesToRadians(Deg)), FMath::Sin(FMath::DegreesToRadians(Deg))); }
	FSlateResourceHandle White() { return FSlateApplication::Get().GetRenderer()->GetResourceHandle(*FCoreStyle::Get().GetBrush("WhiteBrush")); }

	/** Many small shapes drawn as one. */
	struct FHeap
	{
		explicit FHeap(const FGeometry& Geo) : RT(Geo.GetAccumulatedRenderTransform()) {}
		void Quad(const FVector2f& A, const FVector2f& B, const FVector2f& C, const FVector2f& D, const FLinearColor& Ab, const FLinearColor& Cd)
		{
			const SlateIndex N = SlateIndex(V.Num());
			const FColor X = Ab.ToFColor(true), Y = Cd.ToFColor(true);
			V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(RT, A, FVector2f::ZeroVector, X));
			V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(RT, B, FVector2f::ZeroVector, X));
			V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(RT, C, FVector2f::ZeroVector, Y));
			V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(RT, D, FVector2f::ZeroVector, Y));
			I.Append({N, SlateIndex(N + 1), SlateIndex(N + 2), N, SlateIndex(N + 2), SlateIndex(N + 3)});
		}
		void Stroke(const FVector2f& A, const FVector2f& B, float Thick, const FLinearColor& C)
		{
			const FVector2f D = (B - A).GetSafeNormal() * Thick * 0.5f, S(-D.Y, D.X);
			Quad(A - S, B - S, B + S, A + S, C, C);
		}
		void Draw(FSlateWindowElementList& Out, int32 Layer) const
		{
			if (I.Num() > 0)
			{
				FSlateDrawElement::MakeCustomVerts(Out, Layer, White(), V, I, nullptr, 0, 0);
			}
		}
		const FSlateRenderTransform& RT;
		TArray<FSlateVertex> V;
		TArray<SlateIndex> I;
	};

	/** A ring between two radii whose colour may change on the way round and from the inside out. */
	void Band(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2f& Mid, float Inner, float Outer, float From, float To, TFunctionRef<FLinearColor(float, bool)> Colour)
	{
		FHeap H(Geo);
		const int32 N = FMath::Max(FMath::CeilToInt((To - From) / 3.f), 1);
		for (int32 I = 0; I < N; ++I)
		{
			const float A = FMath::Lerp(From, To, float(I) / N), End = FMath::Lerp(From, To, float(I + 1) / N), M = (A + End) * 0.5f;
			const float B = End >= From + 360.f ? From : End;		// all the way round it ends exactly where it began
			H.Quad(Mid + Way(A) * Inner, Mid + Way(B) * Inner, Mid + Way(B) * Outer, Mid + Way(A) * Outer, Colour(M, false), Colour(M, true));
		}
		H.Draw(Out, Layer);
	}

	/** An ink line round the dial. Shake: how far the hand that drew it was from a compass. */
	void Arc(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2f& Mid, float Radius, float From, float To, const FLinearColor& C, float Thick, float Shake = 0.f)
	{
		TArray<FVector2f> P;
		const int32 N = FMath::Max(FMath::CeilToInt((To - From) / 4.f), 2);
		for (int32 I = 0; I <= N; ++I)
		{
			const float A = I == N && To >= From + 360.f ? From : FMath::Lerp(From, To, float(I) / N), T = FMath::DegreesToRadians(A);
			P.Add(Mid + Way(A) * (Radius + Shake * (0.6f * FMath::Sin(T * 3.f + Radius) + 0.4f * FMath::Sin(T * 7.f + Radius * 0.3f))));
		}
		FSlateDrawElement::MakeLines(Out, Layer, Geo.ToPaintGeometry(), P, ESlateDrawEffect::None, C, true, Thick);
	}

	void Fan(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2f& Mid, const TArray<FVector2f>& Edge, const FLinearColor& Middle, const FLinearColor& Side)
	{
		const FSlateRenderTransform& RT = Geo.GetAccumulatedRenderTransform();
		TArray<FSlateVertex> V;
		TArray<SlateIndex> Idx;
		V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(RT, Mid, FVector2f::ZeroVector, Middle.ToFColor(true)));
		for (int32 I = 0; I < Edge.Num(); ++I)
		{
			V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(RT, Edge[I], FVector2f::ZeroVector, Side.ToFColor(true)));
			if (I)
			{
				Idx.Append({SlateIndex(0), SlateIndex(I), SlateIndex(I + 1)});
			}
		}
		FSlateDrawElement::MakeCustomVerts(Out, Layer, White(), V, Idx, nullptr, 0, 0);
	}

	/** Brass in three flat tones, as it is painted on a cel. */
	FLinearColor Metal(float Deg, float Light)
	{
		const float D = FMath::Cos(FMath::DegreesToRadians(Deg - Light));
		return D > 0.62f ? DHSheet::Hex(TEXT("D8B36C")) : D > -0.38f ? DHSheet::Brass() : DHSheet::Hex(TEXT("76552A"));
	}

	/** The grain of the paper: specks, a few fibres, and pen hatching in the shade at the lower right. In parts of the radius. */
	struct FGrain { FVector2f A, B; float Thick, Dark; };
	const TArray<FGrain>& DialGrain()
	{
		static const TArray<FGrain> All = []
		{
			TArray<FGrain> G;
			FRandomStream R(1988);
			for (int32 I = 0; I < 460; ++I)
			{
				// thicker towards the rim
				const FVector2f P = Way(R.FRandRange(0.f, 360.f)) * FMath::Pow(R.FRand(), 0.42f) * 0.985f;
				const bool bFibre = I % 9 == 0;
				const FVector2f D = Way(R.FRandRange(0.f, 360.f)) * (bFibre ? R.FRandRange(0.02f, 0.05f) : R.FRandRange(0.005f, 0.011f));
				if ((P + D).Size() < 0.99f)
				{
					G.Add({P, P + D, float(bFibre ? 0.0055f : R.FRandRange(0.006f, 0.012f)), float(bFibre ? 0.13f : R.FRandRange(0.08f, 0.26f))});
				}
			}
			for (int32 I = 0; I < 58; ++I)
			{
				const float T = float(I) / 57.f, Far = FMath::Sin(T * UE_PI);
				const FVector2f P = Way(FMath::Lerp(-14.f, 104.f, T)) * 0.985f;
				G.Add({P, P - Way(45.f + R.FRandRange(-5.f, 5.f)) * (0.03f + 0.085f * Far * R.FRandRange(0.7f, 1.f)), 0.0085f, 0.34f});
			}
			return G;
		}();
		return All;
	}
	/** The same for the card, in parts of its half width and half height. */
	const TArray<FGrain>& CardGrain()
	{
		static const TArray<FGrain> All = []
		{
			TArray<FGrain> G;
			FRandomStream R(88);
			for (int32 I = 0; I < 210; ++I)
			{
				const FVector2f P(R.FRandRange(-0.95f, 0.95f), R.FRandRange(-0.9f, 0.9f));
				G.Add({P, P + FVector2f(R.FRandRange(0.004f, I % 8 ? 0.008f : 0.04f), R.FRandRange(-0.02f, 0.02f)), float(R.FRandRange(0.7f, 1.4f)), float(R.FRandRange(0.07f, 0.2f))});
			}
			return G;
		}();
		return All;
	}
}

namespace DHUi
{
class SDHWheel : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SDHWheel) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UDHWheelSubsystem>, Owner)
	SLATE_END_ARGS()

	void Construct(const FArguments& Args)
	{
		Owner = Args._Owner;
		SetVisibility(EVisibility::HitTestInvisible);
		Outline.Reset(LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/DragonsHeaven/Textures/Watch/M_DH_WheelIcon.M_DH_WheelIcon"), nullptr, LOAD_Quiet | LOAD_NoWarn));
	}
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(100.0); }

	/** Watches which slice is marked, only to let it spring out when that changes. */
	virtual void Tick(const FGeometry& Geo, const double Now, const float Dt) override
	{
		SLeafWidget::Tick(Geo, Now, Dt);
		const UDHWheelSubsystem* W = Owner.Get();
		if (W && W->GetMarked() != Seen)
		{
			Seen = W->GetMarked();
			Since = 0.f;
		}
		Since += FMath::Min(Dt, 0.05f);
	}

	/** An open hand in ink and paper: it stands for carrying nothing. */
	static void Hand(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2f& Mid, float Side, const FLinearColor& Line, const FLinearColor& Skin, float Edge = 0.06f)
	{
		// each finger from the palm to its tip and the thumb, in parts of the square; then the palm as three broad strokes
		static const FVector2f Bones[8][2] = {
			{FVector2f(-0.17f, 0.04f), FVector2f(-0.22f, -0.23f)}, {FVector2f(-0.06f, 0.f), FVector2f(-0.075f, -0.35f)}, {FVector2f(0.05f, 0.f), FVector2f(0.07f, -0.33f)},
			{FVector2f(0.15f, 0.04f), FVector2f(0.205f, -0.20f)}, {FVector2f(-0.12f, 0.26f), FVector2f(-0.34f, 0.08f)},
			{FVector2f(-0.12f, 0.08f), FVector2f(-0.08f, 0.32f)}, {FVector2f(0.f, 0.06f), FVector2f(0.f, 0.34f)}, {FVector2f(0.11f, 0.08f), FVector2f(0.07f, 0.32f)}};
		for (int32 Pass = 0; Pass < 2; ++Pass)
		{
			const FLinearColor& C = Pass ? Skin : Line;
			for (int32 I = 0; I < 8; ++I)
			{
				const float Thick = ((I < 5 ? 0.092f : 0.14f) + (Pass ? 0.f : Edge)) * Side;
				const FVector2f From = Mid + Bones[I][0] * Side, To = Mid + Bones[I][1] * Side;
				// round pieces close together: a line of the same width comes out thinner than its round ends
				for (int32 S = 0; S <= 9; ++S)
				{
					DHSheet::Disc(Out, Layer + Pass, Geo, FMath::Lerp(From, To, S / 9.f), Thick * 0.5f, C, C);
				}
			}
		}
	}

	virtual int32 OnPaint(const FPaintArgs&, const FGeometry& Geo, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const override
	{
		using namespace DHSheet;
		using namespace DHWheelLook;
		const UDHWheelSubsystem* W = Owner.Get();
		const float A = W ? W->GetShow() : 0.f;
		if (A <= 0.f || W->GetEntries().IsEmpty())
		{
			return Layer;
		}
		const TArray<FDHWheelEntry>& All = W->GetEntries();
		const FVector2f S = Geo.GetLocalSize();
		const float U = S.Y / 1080.f, K = U * (0.88f + 0.12f * A);
		const FVector2f Mid(S.X - 208.f * U, S.Y - 402.f * U);
		const auto Fade = [A](FLinearColor C, float By = 1.f) { C.A *= A * By; return C; };
		const FLinearColor Dark(0.02f, 0.012f, 0.008f);
		const int32 N = All.Num();
		const FDHWheelEntry& Now = All[FMath::Clamp(W->GetMarked(), 0, N - 1)];

		Card(Out, Layer, Geo, Mid, U, K, A, Now);
		Layer += 9;

		// ---- its shadow, soft at the edge
		const FVector2f Drop = Mid + FVector2f(6.f, 9.f) * K;
		Band(Out, Layer, Geo, Drop, 0.f, (Bezel - 4.f) * K, 0.f, 360.f, [&](float, bool) { return Fade(Dark, 0.42f); });
		Band(Out, Layer, Geo, Drop, (Bezel - 4.f) * K, (Bezel + 9.f) * K, 0.f, 360.f, [&](float, bool bOut) { return Fade(Dark, bOut ? 0.f : 0.42f); });

		// ---- the paper: light in the middle, browner towards the rim, with rings of thin ink and a grain
		Disc(Out, Layer + 1, Geo, Mid, Bezel * K, Fade(Ink()), Fade(Ink()));
		const FLinearColor Old = FMath::Lerp(Wash(), Brass(), 0.22f);
		Band(Out, Layer + 2, Geo, Mid, 0.f, 104.f * K, 0.f, 360.f, [&](float, bool bOut) { return Fade(bOut ? Paper() : Light()); });
		Band(Out, Layer + 2, Geo, Mid, 103.f * K, Rim * K, 0.f, 360.f, [&](float, bool bOut) { return Fade(bOut ? Old : Paper()); });
		for (const float R : {80.f, 92.f, 107.f, 118.f, 124.f})
		{
			Arc(Out, Layer + 3, Geo, Mid, R * K, 0.f, 360.f, Fade(Soft(), R > 115.f ? 0.42f : 0.24f), 1.1f * K, 0.7f * K);
		}
		{
			FHeap H(Geo);
			for (const FGrain& G : DialGrain())
			{
				H.Stroke(Mid + G.A * Rim * K, Mid + G.B * Rim * K, FMath::Max(G.Thick * Rim * K, 0.8f), Fade(Ink(), G.Dark));
			}
			H.Draw(Out, Layer + 3);
		}
		const float Step = 360.f / N;
		for (int32 I = 0; I < N && N > 1; ++I)
		{
			// a heavier stroke where one kind of weapon ends and the next begins
			const FVector2f D = Way(-90.f + (I + 0.5f) * Step);
			const bool bKind = All[(I + 1) % N].Kind != All[I].Kind;
			FSlateDrawElement::MakeLines(Out, Layer + 4, Geo.ToPaintGeometry(), TArray<FVector2f>{Mid + D * Collar * K, Mid + D * Rim * K}, ESlateDrawEffect::None, Fade(Ink(), bKind ? 0.8f : 0.32f), true, (bKind ? 2.f : 1.2f) * K);
		}

		// ---- the instrument round it: a thin brass ring, a dark groove, a thick one with its marks
		Band(Out, Layer + 5, Geo, Mid, (Rim - 4.f) * K, Rim * K, 0.f, 360.f, [&](float Deg, bool) { return Fade(Metal(Deg, Sun + 180.f)); });
		Band(Out, Layer + 5, Geo, Mid, Groove * K, (Bezel - 2.f) * K, 0.f, 360.f, [&](float Deg, bool) { return Fade(Metal(Deg, Sun)); });
		{
			FHeap H(Geo);
			for (int32 I = 0; I < 72; ++I)
			{
				const float Deg = I * 5.f;
				const bool bQuarter = I % 18 == 0, bLong = I % 6 == 0;
				H.Stroke(Mid + Way(Deg) * Groove * K, Mid + Way(Deg) * (Groove + (bQuarter ? 15.f : bLong ? 9.f : 5.f)) * K, (bQuarter ? 2.6f : bLong ? 1.9f : 1.1f) * K, Fade(Ink(), bLong ? 0.9f : 0.62f));
			}
			H.Draw(Out, Layer + 6);
		}
		Arc(Out, Layer + 6, Geo, Mid, (Bezel - 4.6f) * K, Sun - 34.f, Sun + 26.f, Fade(Hex(TEXT("F6E6B8")), 0.9f), 1.7f * K);
		Arc(Out, Layer + 6, Geo, Mid, (Rim - 4.f) * K, 0.f, 360.f, Fade(Ink()), 1.4f * K);
		Arc(Out, Layer + 6, Geo, Mid, (Groove - 2.f) * K, 0.f, 360.f, Fade(Ink()), 4.f * K);
		Arc(Out, Layer + 7, Geo, Mid, (Bezel - 1.f) * K, 0.f, 360.f, Fade(Ink()), 3.4f * K, 0.5f * K);
		for (int32 I = 0; I < 8; ++I)
		{
			const FVector2f P = Mid + Way(22.5f + I * 45.f) * (Bezel - 6.8f) * K;
			Disc(Out, Layer + 7, Geo, P, 3.7f * K, Fade(Ink()), Fade(Ink()));
			Disc(Out, Layer + 8, Geo, P, 2.5f * K, Fade(Brass()), Fade(Brass()));
			Disc(Out, Layer + 9, Geo, P - FVector2f(0.7f, 0.8f) * K, 1.1f * K, Fade(Light()), Fade(Light()));
		}

		// ---- the marked slice. It slides along the dial as before, and springs out a little when it comes to rest on another weapon
		const float Spring = 1.f + Pop * (1.f - FMath::Exp(-11.f * Since) * FMath::Cos(16.f * Since));
		const float On = -90.f + W->GetSlide() * Step, Wide = FMath::Min(Step, 74.f) * 0.5f * (1.f + (Spring - 1.f) * 0.8f), Tip = Rim * Spring;
		const FLinearColor Hot = FMath::Lerp(Red(), Brass(), W->GetFlash());
		const auto Slice = [&](const FVector2f& At, float In, float End, float Half)
		{
			TArray<FVector2f> P;
			const int32 M = FMath::Max(FMath::CeilToInt(Half / 2.f), 2);
			for (int32 I = 0; I <= M; ++I)
			{
				P.Add(At + Way(On - Half + 2.f * Half * I / M) * End * K);
			}
			for (int32 I = M; I >= 0; --I)
			{
				P.Add(At + Way(On - Half + 2.f * Half * I / M) * In * K);
			}
			P.Add(FVector2f(P[0]));
			return P;
		};
		Band(Out, Layer + 10, Geo, Mid + FVector2f(3.5f, 5.f) * K, Collar * K, Tip * K, On - Wide, On + Wide, [&](float, bool) { return Fade(Dark, 0.45f); });
		Band(Out, Layer + 11, Geo, Mid, Collar * K, Tip * K, On - Wide, On + Wide, [&](float, bool bOut) { return Fade(bOut ? FMath::Lerp(Hot, Hex(TEXT("D2674A")), 0.45f) : FMath::Lerp(Hot, Dark, 0.22f)); });
		FSlateDrawElement::MakeLines(Out, Layer + 12, Geo.ToPaintGeometry(), Slice(Mid, Collar + 5.f, Tip - 4.5f, Wide - 2.3f), ESlateDrawEffect::None, Fade(Light(), 0.55f), true, 1.2f * K);
		FSlateDrawElement::MakeLines(Out, Layer + 13, Geo.ToPaintGeometry(), Slice(Mid, Collar, Tip, Wide), ESlateDrawEffect::None, Fade(Ink()), true, 3.f * K);

		// ---- what lies on it
		for (int32 I = 0; I < N; ++I)
		{
			const FDHWheelEntry& E = All[I];
			const FVector2f Dir = Way(-90.f + I * Step);
			const bool bMarked = I == W->GetMarked();
			const float Side = FMath::Min(60.f, 430.f / FMath::Max(N, 1)) * (bMarked ? 1.14f * Spring : 1.f) * K;
			const FVector2f P = Mid + Dir * ((Collar + Rim) * 0.5f - 1.f + (bMarked ? (Spring - 1.f) * Rim * 0.5f : 0.f)) * K;
			if (E.Slot == UDHWheelSubsystem::Hands)
			{
				if (bMarked)
				{
					Hand(Out, Layer + 14, Geo, P, Side * 0.92f, Fade(Light()), Fade(Light()), 0.15f);
				}
				Hand(Out, Layer + 16, Geo, P, Side * 0.92f, Fade(Ink(), bMarked ? 1.f : 0.86f), Fade(Light()));
			}
			else if (E.Icon)
			{
				const FSlateBrush* Lit = bMarked ? Bright(E.Icon) : nullptr;
				FSlateDrawElement::MakeBox(Out, Layer + 17, Geo.ToPaintGeometry(FVector2f(Side, Side), FSlateLayoutTransform(P - FVector2f(Side * 0.5f, Side * 0.5f))), Lit ? Lit : E.Icon, ESlateDrawEffect::None, Fade(FLinearColor::White, bMarked ? 1.f : 0.9f));
			}
			if (E.bInHand)
			{
				// a green pin in the brass by what she holds
				const FVector2f Pin = Mid + Dir * (Bezel - 7.f) * K;
				Disc(Out, Layer + 18, Geo, Pin, 5.4f * K, Fade(Ink()), Fade(Ink()));
				Disc(Out, Layer + 19, Geo, Pin, 3.7f * K, Fade(Hex(TEXT("7FA65A"))), Fade(Hex(TEXT("7FA65A"))));
			}
		}

		// ---- the middle: its shadow on the slices, a muted ring, and the marked weapon on clean paper
		Band(Out, Layer + 20, Geo, Mid + FVector2f(1.5f, 2.5f) * K, (Collar - 5.f) * K, (Collar + 11.f) * K, 0.f, 360.f, [&](float, bool bOut) { return Fade(Dark, bOut ? 0.f : 0.5f); });
		Disc(Out, Layer + 21, Geo, Mid, Collar * K, Fade(Ink()), Fade(Ink()));
		Band(Out, Layer + 22, Geo, Mid, Hub * K, (Collar - 1.f) * K, 0.f, 360.f, [&](float Deg, bool)
		{
			const float D = FMath::Cos(FMath::DegreesToRadians(Deg - Sun));
			return Fade(FMath::Lerp(Soft(), Wash(), D > 0.4f ? 0.72f : D > -0.4f ? 0.5f : 0.28f));
		});
		Disc(Out, Layer + 23, Geo, Mid, Hub * K, Fade(FMath::Lerp(Light(), Wash(), 0.42f)), Fade(Hex(TEXT("F7EFD8"))));
		Arc(Out, Layer + 24, Geo, Mid, (Hub - 5.f) * K, 0.f, 360.f, Fade(Soft(), 0.4f), 1.f * K, 0.5f * K);
		Arc(Out, Layer + 24, Geo, Mid, Hub * K, 0.f, 360.f, Fade(Ink()), 2.2f * K);
		Arc(Out, Layer + 24, Geo, Mid, Collar * K, 0.f, 360.f, Fade(Ink()), 2.2f * K);
		if (Now.Slot == UDHWheelSubsystem::Hands)
		{
			Hand(Out, Layer + 25, Geo, Mid, 86.f * K, Fade(Ink()), Fade(Paper()));
		}
		else if (Now.Icon)
		{
			const float Side = 96.f * K;
			FSlateDrawElement::MakeBox(Out, Layer + 25, Geo.ToPaintGeometry(FVector2f(Side, Side), FSlateLayoutTransform(Mid - FVector2f(Side * 0.5f, Side * 0.5f))), Now.Icon, ESlateDrawEffect::None, Fade(FLinearColor::White));
		}
		return Layer + 27;
	}

private:
	/** The card that hangs from the wheel by a tab: what is marked, its numbers, and the key that takes it. */
	void Card(FSlateWindowElementList& Out, int32 Layer, const FGeometry& Geo, const FVector2f& Mid, float U, float K, float A, const FDHWheelEntry& Now) const
	{
		using namespace DHSheet;
		using namespace DHWheelLook;
		const auto Fade = [A](FLinearColor C, float By = 1.f) { C.A *= A * By; return C; };
		const FLinearColor Dark(0.02f, 0.012f, 0.008f);
		const float Top = Bezel + Notch;
		const FVector2f Heart = Mid + FVector2f(0.f, (Top + CardHigh * 0.5f) * K);
		// corners cut off, and a tab in the middle that goes up under the brass; In: how far inside the edge
		const auto Shape = [&](float In, const FVector2f& Shift)
		{
			const float X = CardWide * 0.5f - In, T = Top + In, B = Top + CardHigh - In, C = Bevel - In * 0.4f, Low = 50.f - In * 0.8f, High = 35.f - In;
			TArray<FVector2f> P;
			for (const FVector2f& Q : {FVector2f(-High, Bezel - 7.f), FVector2f(High, Bezel - 7.f), FVector2f(Low, T), FVector2f(X - C, T), FVector2f(X, T + C), FVector2f(X, B - C), FVector2f(X - C, B),
				FVector2f(C - X, B), FVector2f(-X, B - C), FVector2f(-X, T + C), FVector2f(C - X, T), FVector2f(-Low, T), FVector2f(-High, Bezel - 7.f)})
			{
				P.Add(Mid + (Q + Shift) * K);
			}
			return P;
		};
		const FVector2f None = FVector2f::ZeroVector;
		for (int32 I = 0; I < 3; ++I)
		{
			Fan(Out, Layer, Geo, Heart, Shape(1.5f - 2.f * I, FVector2f(5.f, 7.f)), Fade(Dark, 0.16f), Fade(Dark, 0.16f));
		}
		Fan(Out, Layer + 1, Geo, Heart, Shape(0.f, None), Fade(Light()), Fade(FMath::Lerp(Paper(), Wash(), 0.55f)));
		{
			FHeap H(Geo);
			const FVector2f Half(CardWide * 0.5f * K, CardHigh * 0.5f * K);
			for (const FGrain& G : CardGrain())
			{
				H.Stroke(Heart + G.A * Half, Heart + G.B * Half, G.Thick * K, Fade(Ink(), G.Dark));
			}
			H.Draw(Out, Layer + 2);
		}
		FSlateDrawElement::MakeLines(Out, Layer + 3, Geo.ToPaintGeometry(), Shape(5.f, None), ESlateDrawEffect::None, Fade(Brass(), 0.9f), true, 1.5f * K);
		FSlateDrawElement::MakeLines(Out, Layer + 4, Geo.ToPaintGeometry(), Shape(0.f, None), ESlateDrawEffect::None, Fade(Ink()), true, 3.f * K);

		const TSharedRef<FSlateFontMeasure> Rule = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
		const auto Face = [U](const ANSICHAR* Name, float Size) { return Font(Name, FMath::Max(FMath::RoundToInt(Size * U), 1)); };
		const auto Long = [&](const FText& T, const FSlateFontInfo& F) { return FVector2f(Rule->Measure(T, F)) / U; };		// for a screen 1080 high
		// X is the left end, Y the middle of the line, both from the middle of the wheel
		const auto Write = [&](const FText& T, const FSlateFontInfo& F, float X, float Y, float By, const FLinearColor& C)
		{
			const FVector2f L = Long(T, F);
			FSlateDrawElement::MakeText(Out, Layer + 7, Geo.ToPaintGeometry(L * U, FSlateLayoutTransform(By * K / U, Mid + FVector2f(X, Y - L.Y * By * 0.5f) * K)), T, F, ESlateDrawEffect::None, C);
		};
		const float Room = CardWide - 34.f;

		// the name, large, with a pen stroke under it that thins out to both sides
		const FSlateFontInfo Big = Face("Bold", 18.f);
		const float NameLong = Long(Now.Name, Big).X, NameBy = FMath::Min(1.f, Room / FMath::Max(NameLong, 1.f));
		Write(Now.Name, Big, -NameLong * NameBy * 0.5f, Top + 21.f, NameBy, Fade(Ink()));
		FHeap H(Geo);
		const float Under = Top + 37.f;
		for (const float Side : {-1.f, 1.f})
		{
			H.Quad(Mid + FVector2f(0.f, Under - 0.8f) * K, Mid + FVector2f(0.f, Under + 0.8f) * K, Mid + FVector2f(Side * 122.f, Under + 0.4f) * K, Mid + FVector2f(Side * 122.f, Under - 0.4f) * K, Fade(Ink(), 0.7f), Fade(Ink(), 0.f));
		}
		const auto Diamond = [&](float X, float Y, float R, const FLinearColor& C)
		{
			H.Quad(Mid + FVector2f(X - R, Y) * K, Mid + FVector2f(X, Y - R) * K, Mid + FVector2f(X + R, Y) * K, Mid + FVector2f(X, Y + R) * K, C, C);
		};
		Diamond(0.f, Under, 3.4f, Fade(Red()));

		// the numbers: dark, each on its own, with room between them
		TArray<FString> StatWords;
		Now.Line.ToString().ParseIntoArray(StatWords, TEXT("\x2022"));
		const FSlateFontInfo Stat = Face("Medium", 12.5f);
		constexpr float Gap = 26.f;
		float Whole = Gap * FMath::Max(StatWords.Num() - 1, 0);
		for (FString& P : StatWords)
		{
			P.TrimStartAndEndInline();
			Whole += Long(FText::FromString(P), Stat).X;
		}
		const float StatBy = FMath::Min(1.f, Room / FMath::Max(Whole, 1.f)), StatY = Top + 52.f;
		float X = -Whole * StatBy * 0.5f;
		for (int32 I = 0; I < StatWords.Num(); ++I)
		{
			const FText T = FText::FromString(StatWords[I]);
			Write(T, Stat, X, StatY, StatBy, Fade(FMath::Lerp(Ink(), Soft(), 0.12f)));
			X += Long(T, Stat).X * StatBy;
			if (I + 1 < StatWords.Num())
			{
				Diamond(X + Gap * StatBy * 0.5f, StatY + 0.5f, 2.6f, Fade(Brass()));
				X += Gap * StatBy;
			}
		}
		H.Draw(Out, Layer + 6);

		// the key as a key, and what it does
		const bool bNone = Now.Slot == UDHWheelSubsystem::Hands;
		const FSlateFontInfo Small = Face("Bold", 10.5f);
		const float KeyY = Top + 77.f;
		if (Now.bInHand)
		{
			const FText T = bNone ? LOCTEXT("Bare", "Hands are free") : LOCTEXT("InHand", "In hand");
			const float L = Long(T, Small).X;
			Disc(Out, Layer + 6, Geo, Mid + FVector2f(-L * 0.5f - 7.f, KeyY) * K, 4.f * K, Fade(Green()), Fade(Green()));
			Write(T, Small, -L * 0.5f + 5.f, KeyY, 1.f, Fade(Green()));
			return;
		}
		const FText Key = FDHKeys::Label(EDHAct::TakeArm), Does = bNone ? LOCTEXT("PutAway", "put everything away") : LOCTEXT("Press", "take it in hand");
		const float KeyLong = Long(Key, Small).X + 18.f, DoesLong = Long(Does, Small).X, All = KeyLong + 9.f + DoesLong, By = FMath::Min(1.f, Room / All), From = -All * By * 0.5f;
		static const FSlateRoundedBoxBrush Cap(FLinearColor::White, 5.5f);
		const auto Plate = [&](float Grow, float Down, const FLinearColor& C, int32 Up)
		{
			const FVector2f Size(KeyLong * By + Grow * 2.f, 19.f + Grow * 2.f);
			FSlateDrawElement::MakeBox(Out, Layer + Up, Geo.ToPaintGeometry(Size * K, FSlateLayoutTransform(Mid + FVector2f(From - Grow, KeyY - Size.Y * 0.5f + Down) * K)), &Cap, ESlateDrawEffect::None, C);
		};
		Plate(1.6f, 2.4f, Fade(Ink()), 4);
		Plate(1.6f, 0.f, Fade(Ink()), 5);
		Plate(0.f, 0.f, Fade(Hex(TEXT("F9F1DC"))), 6);
		Write(Key, Small, From + 9.f * By, KeyY, By, Fade(Ink()));
		Write(Does, Small, From + (KeyLong + 9.f) * By, KeyY, By, Fade(Red()));
	}

	/** The same picture with a cream line round it, for the red slice. Null while its material does not exist. */
	const FSlateBrush* Bright(const FSlateBrush* Icon) const
	{
		UTexture* T = Cast<UTexture>(Icon->GetResourceObject());
		if (!Outline.IsValid() || !T)
		{
			return nullptr;
		}
		FBright& B = Brights.FindOrAdd(Icon);
		if (!B.Brush)
		{
			UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Outline.Get(), GetTransientPackage());
			M->SetTextureParameterValue(TEXT("Art"), T);
			B.Material.Reset(M);
			B.Brush = MakeShared<FSlateBrush>();
			B.Brush->SetResourceObject(M);
			B.Brush->DrawAs = ESlateBrushDrawType::Image;
			B.Brush->ImageSize = FVector2D(256.0);
		}
		return B.Brush.Get();
	}

	struct FBright
	{
		TSharedPtr<FSlateBrush> Brush;
		TStrongObjectPtr<UMaterialInstanceDynamic> Material;
	};
	TWeakObjectPtr<UDHWheelSubsystem> Owner;
	TStrongObjectPtr<UMaterialInterface> Outline;
	mutable TMap<const FSlateBrush*, FBright> Brights;
	int32 Seen = MIN_int32;
	float Since = 1.f;
};
}

// ---------------------------------------------------------------------------------------------- what it does
UDHWheelSubsystem* UDHWheelSubsystem::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHWheelSubsystem>() : nullptr;
}

void UDHWheelSubsystem::Deinitialize()
{
	Away();
	Super::Deinitialize();
}

void UDHWheelSubsystem::Away()
{
	if (Face.IsValid() && GetWorld() && GetWorld()->GetGameViewport())
	{
		GetWorld()->GetGameViewport()->RemoveViewportWidgetContent(Face.ToSharedRef());
	}
	Face.Reset();
	bUp = false;
	Show = 0.f;
}

void UDHWheelSubsystem::Read()
{
	const int32 Was = Entries.IsValidIndex(Marked) ? Entries[Marked].Slot : Hands;
	Entries.Reset();
	ADHAvocet* A = Who.Get();
	UDHWatchSubsystem* Art = UDHWatchSubsystem::Get(this);
	if (!A || !Art)
	{
		return;
	}
	const bool bDragon = IsValid(A->GetDragon());
	FDHWheelEntry Bare;
	Bare.Slot = Hands;
	Bare.Kind = -1;
	Bare.Name = LOCTEXT("Hands", "Empty hands");
	Bare.Line = bRiding ? LOCTEXT("HandsRide", "Both hands on the bars") : LOCTEXT("HandsLine", "Everything put away. Fists and feet");
	Bare.Icon = Art->Icon(TEXT("Hands"));
	Bare.bInHand = A->Arms->GetWanted() == INDEX_NONE && !bDragon;
	Entries.Add(Bare);
	for (int32 I = 0; I < A->Arms->Carried.Num(); ++I)
	{
		const UDHWeaponData* D = A->Arms->Carried[I];
		if (!D || (bRiding && (!D->bGun || D->bTwoHands)))
		{
			continue;
		}
		FDHWheelEntry E;
		E.Slot = I;
		E.Kind = UDHArsenal::Rank(D->Kind);
		E.KindName = UDHArsenal::KindName(D->Kind);
		E.Name = D->DisplayName;
		E.Icon = Art->Icon(D->GetFName());
		E.bInHand = A->Arms->GetWanted() == I && !bDragon;
		if (A->Gun->Count(I, E.Loaded, E.Spare) && D->bThrown)
		{
			E.Spare += E.Loaded;
			E.Loaded = -1;
			E.Line = FText::Format(LOCTEXT("ThrownLine", "{0}   \x2022   damage {1}   \x2022   {2} left"), E.KindName, FMath::RoundToInt(D->Damage), E.Spare);
		}
		else if (E.Loaded >= 0)
		{
			const FText Harm = D->Pellets > 1 ? FText::Format(LOCTEXT("Many", "{0} \x00d7 {1}"), D->Pellets, FMath::RoundToInt(D->Damage)) : FText::AsNumber(FMath::RoundToInt(D->Damage));
			E.Line = FText::Format(LOCTEXT("GunLine", "{0}   \x2022   damage {1}   \x2022   {2} / {3}"), E.KindName, Harm, E.Loaded, E.Spare);
		}
		else
		{
			E.Line = FText::Format(LOCTEXT("BladeLine", "{0}   \x2022   strikes, sweeps and guards"), E.KindName);
		}
		Entries.Add(E);
	}
	if (A->bKeepsDragon && !bRiding)
	{
		FDHWheelEntry E;
		E.Slot = Dragon;
		E.Kind = UDHArsenal::Rank(EDHArmKind::Special);
		E.KindName = UDHArsenal::KindName(EDHArmKind::Special);
		E.Name = LOCTEXT("Dragon", "Dragon\u2019s Fire");
		E.Line = FText::Format(LOCTEXT("DragonLine", "{0}   \x2022   one great shot, then it has to cool"), E.KindName);
		E.Icon = Art->Icon(TEXT("DA_DragonsFire"));
		E.bInHand = bDragon;
		Entries.Add(E);
	}
	// kinds stand together, in the order they have everywhere
	Entries.StableSort([](const FDHWheelEntry& X, const FDHWheelEntry& Y) { return X.Kind < Y.Kind; });
	const int32 Same = Entries.IndexOfByPredicate([Was](const FDHWheelEntry& E) { return E.Slot == Was; });
	Marked = FMath::Max(Same, 0);
}

void UDHWheelSubsystem::Turn(int32 Step)
{
	UGameViewportClient* V = GetWorld()->GetGameViewport();
	if (!Who.IsValid() || !V)
	{
		return;
	}
	Read();
	if (!bUp)
	{
		// it comes out on what she holds, and the first notch already moves the mark on
		const int32 Held = Entries.IndexOfByPredicate([](const FDHWheelEntry& E) { return E.bInHand; });
		Marked = FMath::Max(Held, 0);
		Slide = Marked;
		bUp = true;
		if (!Face.IsValid())
		{
			Face = SNew(DHUi::SDHWheel).Owner(this);
			V->AddViewportWidgetContent(Face.ToSharedRef(), 6);
		}
	}
	const int32 N = Entries.Num();
	if (Step != 0 && N > 1)
	{
		Marked = ((Marked + Step) % N + N) % N;
		if (const UDHWatchSubsystem* Art = UDHWatchSubsystem::Get(this))
		{
			Art->Sound(TEXT("SW_DH_PenTick"), 0.35f);
		}
	}
	Left = 2.4f;
	Flash = 0.f;
}

void UDHWheelSubsystem::Take()
{
	if (!bUp)
	{
		Turn(0);
		return;
	}
	ADHAvocet* A = Who.Get();
	if (!A || !Entries.IsValidIndex(Marked))
	{
		return;
	}
	const int32 Slot = Entries[Marked].Slot;
	if (Slot == Dragon)
	{
		A->TakeDragon(true);
	}
	else
	{
		A->TakeDragon(false);
		A->Arms->Draw(Slot);
	}
	Flash = 1.f;
	Left = 0.45f;
	Read();
}

void UDHWheelSubsystem::Listen(APlayerController* Player, ADHAvocet* Her, bool bSaddle)
{
	if (!Player || !Her)
	{
		return;
	}
	if (Who != Her || bRiding != bSaddle)
	{
		Away();
		Who = Her;
		bRiding = bSaddle;
	}
	Heard = 0.f;
	const int32 Step = (FDHKeys::Hit(Player, EDHAct::NextArm) ? 1 : 0) - (FDHKeys::Hit(Player, EDHAct::LastArm) ? 1 : 0);
	if (Step != 0)
	{
		Turn(Step);
	}
	if (FDHKeys::Hit(Player, EDHAct::TakeArm))
	{
		Take();
	}
}

void UDHWheelSubsystem::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Face.IsValid())
	{
		return;
	}
	// one slow frame is not the end of it
	Heard += FMath::Min(DeltaSeconds, 0.08f);
	Left -= FMath::Min(DeltaSeconds, 0.1f);
	if (Left <= 0.f || Heard > 0.25f || !Who.IsValid() || UDHTitleSubsystem::Covers(GetWorld()) || UDHWatchSubsystem::IsOpen(GetWorld()))
	{
		bUp = false;
	}
	else
	{
		Read();
	}
	Show = FMath::FInterpConstantTo(Show, bUp ? 1.f : 0.f, DeltaSeconds, bUp ? 11.f : 6.f);
	Flash = FMath::Max(Flash - DeltaSeconds * 2.6f, 0.f);
	// the short way round
	const float N = FMath::Max(Entries.Num(), 1);
	float Way = FMath::Fmod(Marked - Slide, N);
	Way += Way > N * 0.5f ? -N : Way < -N * 0.5f ? N : 0.f;
	Slide += Way * (1.f - FMath::Exp(-26.f * DeltaSeconds));
	if (!bUp && Show <= 0.f)
	{
		Away();
	}
}

FString UDHWheelSubsystem::Report() const
{
	FString S = bUp ? TEXT("up:") : TEXT("away:");
	for (int32 I = 0; I < Entries.Num(); ++I)
	{
		const FDHWheelEntry& E = Entries[I];
		S += FString::Printf(TEXT(" %s%s%s"), I == Marked ? TEXT(">") : TEXT(""), *E.Name.ToString(), E.bInHand ? TEXT("*") : TEXT(""));
	}
	return S;
}

#undef LOCTEXT_NAMESPACE
