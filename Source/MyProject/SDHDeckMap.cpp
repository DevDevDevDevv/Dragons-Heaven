#include "SDHDeckMap.h"

#include "Algo/Sort.h"
#include "Brushes/SlateColorBrush.h"
#include "Brushes/SlateNoResource.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/DrawElements.h"
#include "Rendering/RenderingCommon.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SLeafWidget.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "DHDeckSheet"

namespace DHDeckInk
{
	static FLinearColor Hex(const TCHAR* H, float A = 1.f)
	{
		FLinearColor C = FLinearColor::FromSRGBColor(FColor::FromHex(H));
		C.A = A;
		return C;
	}
	static FLinearColor Paper(float A = 1.f) { return Hex(TEXT("E4D6B4"), A); }
	static FLinearColor Wash(float A = 1.f) { return Hex(TEXT("D3BF93"), A); }
	static FLinearColor Ink(float A = 1.f) { return Hex(TEXT("2B211B"), A); }
	static FLinearColor Soft(float A = 1.f) { return Hex(TEXT("6A5743"), A); }
	static FLinearColor Cream(float A = 1.f) { return Hex(TEXT("F1E6C8"), A); }
	static FLinearColor Red(float A = 1.f) { return Hex(TEXT("A5482F"), A); }
	static FLinearColor Blue(float A = 1.f) { return Hex(TEXT("7FA6B4"), A); }
	static FLinearColor Sand(float A = 1.f) { return Hex(TEXT("D9A24A"), A); }
	static FLinearColor Sea(float A = 1.f) { return Hex(TEXT("22394B"), A); }
	static FLinearColor Plate(float A = 1.f) { return Hex(TEXT("2D4A60"), A); }
	static FLinearColor Dim(const FLinearColor& C, float T)
	{
		FLinearColor R = FMath::Lerp(C, Ink(), T);
		R.A = C.A;
		return R;
	}

	static const FSlateBrush* Flat()
	{
		static const FSlateColorBrush B(FLinearColor::White);
		return &B;
	}
	static FSlateFontInfo Font(const ANSICHAR* Face, int32 Size, int32 Outline = 0, const FLinearColor& Round = Ink(.8f))
	{
		FSlateFontInfo F = FCoreStyle::GetDefaultFontStyle(FName(Face), Size);
		if (Outline)
		{
			F.OutlineSettings = FFontOutlineSettings(Outline, Round);
		}
		return F;
	}
	static const FButtonStyle* Bare()
	{
		static const FButtonStyle S = FButtonStyle().SetNormal(FSlateNoResource()).SetHovered(FSlateNoResource()).SetPressed(FSlateNoResource()).SetNormalPadding(FMargin(0)).SetPressedPadding(FMargin(0, 1, 0, 0));
		return &S;
	}

	/** Open: locked still, but it can be opened from a room she has been in. */
	enum class ESign : uint8 { Stairs, Lift, Ladder, Lock, Open, Vent, Check, Goal };
}

/** Where one looks at the place from. Flat 1: straight from above, one floor. Flat 0: from the side, all of them. */
struct FDHDeckEye
{
	FVector2D Focus = FVector2D::ZeroVector;
	/** The point of the widget the focus lies at. */
	FVector2D Mid = FVector2D::ZeroVector;
	double Zoom = 4., Flat = 1., Turn = -28., Tilt = 30.;
	/** The floor that is looked at; between two while it changes. */
	double Pick = 0.;
	int32 Num = 1;

	/** Metres between two floors in the model: far more than there are, or nothing could be seen between them. */
	static constexpr double Gap = 21., Open = .75;

	double Rise(double L) const { return ((L - (Num - 1) * .5) + FMath::Clamp(L - Pick, -1., 1.) * Open) * Gap * (1. - Flat); }
	double Lean() const { return FMath::DegreesToRadians(FMath::Lerp(Tilt, 90., Flat)); }
	FVector2D To(const FVector2D& At, double L, double Z = 0.) const
	{
		const double Y = FMath::DegreesToRadians(Turn * (1. - Flat)), P = Lean(), S = FMath::Sin(Y), C = FMath::Cos(Y);
		const FVector2D D = At - Focus;
		return Mid + FVector2D(D.X * C - D.Y * S, (D.X * S + D.Y * C) * FMath::Sin(P) - (Rise(L) + Z) * FMath::Cos(P)) * Zoom;
	}
	/** Which point of this floor lies there on the sheet. */
	FVector2D From(const FVector2D& Q, double L) const
	{
		const double Y = FMath::DegreesToRadians(Turn * (1. - Flat)), P = Lean(), S = FMath::Sin(Y), C = FMath::Cos(Y);
		const double A = (Q.X - Mid.X) / Zoom, B = ((Q.Y - Mid.Y) / Zoom + Rise(L) * FMath::Cos(P)) / FMath::Sin(P);
		return Focus + FVector2D(A * C + B * S, B * C - A * S);
	}
};

namespace DHDeckInk
{
	class FPen
	{
	public:
		FPen(const FGeometry& InGeo, FSlateWindowElementList& InOut, int32 InLayer, float InFade, const FDHDeckEye& InEye = FDHDeckEye())
			: Layer(InLayer), Eye(InEye), Geo(InGeo), Out(InOut), Fade(InFade)
			, White(FSlateApplication::Get().GetRenderer()->GetResourceHandle(*FCoreStyle::Get().GetBrush("WhiteBrush")))
		{
		}

		int32 Layer;
		FDHDeckEye Eye;
		/** What names keep away from: where a sign is drawn, and how large. */
		TArray<TPair<FVector2D, double>> Signs;
		/** Where the names of the rooms stood last time, so that they do not hop about while the ship is turned. */
		TMap<int32, FIntPoint>* Kept = nullptr;
		// ------------------------------------------------------------------ what everything is made of
		FLinearColor Tint(FLinearColor C) const
		{
			C.A *= Fade;
			return C;
		}
		void Box(const FVector2D& At, const FVector2D& Size, const FLinearColor& C) const
		{
			FSlateDrawElement::MakeBox(Out, Layer, Geo.ToPaintGeometry(FVector2f(Size), FSlateLayoutTransform(FVector2f(At))), Flat(), ESlateDrawEffect::None, Tint(C));
		}
		/** Collected until Flush. */
		void Fill(std::initializer_list<FVector2D> P, const FLinearColor& C)
		{
			const SlateIndex N = SlateIndex(Verts.Num());
			const FColor Paint = Tint(C).ToFColor(true);
			const FSlateRenderTransform& T = Geo.GetAccumulatedRenderTransform();
			for (const FVector2D& Q : P)
			{
				Verts.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(T, FVector2f(Q), FVector2f(.5f, .5f), Paint));
			}
			for (int32 I = 2; I < int32(P.size()); ++I)
			{
				Index.Append({N, SlateIndex(N + I - 1), SlateIndex(N + I)});
			}
		}
		void Flush()
		{
			if (Verts.Num())
			{
				FSlateDrawElement::MakeCustomVerts(Out, Layer, White, Verts, Index, nullptr, 0, 0);
				Verts.Reset();
				Index.Reset();
				++Layer;
			}
		}
		void Line(std::initializer_list<FVector2D> P, const FLinearColor& C, float W, float Dash = 0.f) const
		{
			TArray<FVector2f> Q;
			for (const FVector2D& V : P)
			{
				Q.Add(FVector2f(V));
			}
			if (Dash > 0.f)
			{
				FSlateDrawElement::MakeDashedLines(Out, Layer, Geo.ToPaintGeometry(), MoveTemp(Q), ESlateDrawEffect::None, Tint(C), W, Dash * Geo.Scale);
			}
			else
			{
				FSlateDrawElement::MakeLines(Out, Layer, Geo.ToPaintGeometry(), MoveTemp(Q), ESlateDrawEffect::None, Tint(C), true, W);
			}
		}
		static FVector2D Measure(const FText& T, const FSlateFontInfo& F) { return FVector2D(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(T, F)); }
		/** Side: 0 begins there, .5 its middle is there, 1 ends there. */
		void Text(const FText& T, const FVector2D& At, const FSlateFontInfo& F, const FLinearColor& C, double Side = .5) const
		{
			const FVector2D S = Measure(T, F);
			FSlateDrawElement::MakeText(Out, Layer, Geo.ToPaintGeometry(FVector2f(S), FSlateLayoutTransform(FVector2f(At - FVector2D(S.X * Side, S.Y * .5)))), T, F, ESlateDrawEffect::None, Tint(C));
		}
		void Badge(ESign Sign, const FVector2D& At, double R, float A = 1.f)
		{
			static const auto Coin = [](const FLinearColor& C) { FSlateRoundedBoxBrush B(C, Ink(), 2.f); B.OutlineSettings.bUseBrushTransparency = true; return B; };
			static const FSlateRoundedBoxBrush Way = Coin(Hex(TEXT("3C5A70"))), Warm = Coin(Red()), Brown = Coin(Soft()), Green = Coin(Hex(TEXT("5F7A45"))), Dark = Coin(Hex(TEXT("4A3A2C")));
			const FSlateBrush* B = Sign == ESign::Lock || Sign == ESign::Goal ? &Warm : Sign == ESign::Vent ? &Brown : Sign == ESign::Open ? &Green : Sign == ESign::Check ? &Dark : &Way;
			const FVector2D S(R * 2. + 4.);
			// a brush does not bring its own colour along, it has to be told
			FLinearColor Face = B->TintColor.GetSpecifiedColor();
			Face.A *= A;
			FSlateDrawElement::MakeBox(Out, Layer, Geo.ToPaintGeometry(FVector2f(S), FSlateLayoutTransform(FVector2f(At - S * .5))), B, ESlateDrawEffect::None, Tint(Face));
			Signs.Emplace(At, R + 2.);
			++Layer;
			const double K = R / 10.;
			const FLinearColor C = Cream(A);
			const float W = FMath::Max(1.f, float(1.8 * K));
			const auto L = [&](std::initializer_list<FVector2D> P)
			{
				TArray<FVector2f> Q;
				for (const FVector2D& V : P)
				{
					Q.Add(FVector2f(At + V * K));
				}
				FSlateDrawElement::MakeLines(Out, Layer, Geo.ToPaintGeometry(), MoveTemp(Q), ESlateDrawEffect::None, Tint(C), true, W);
			};
			const auto F = [&](double X0, double Y0, double X1, double Y1) { Box(At + FVector2D(X0, Y0) * K, FVector2D(X1 - X0, Y1 - Y0) * K, C); };
			switch (Sign)
			{
			case ESign::Stairs:
				L({{-6, 5}, {-3, 5}, {-3, 2}, {0, 2}, {0, -1}, {3, -1}, {3, -4}, {6, -4}});
				break;
			case ESign::Lift:
				L({{-4, -5.5}, {4, -5.5}, {4, 5.5}, {-4, 5.5}, {-4, -5.5}});
				L({{-2, -1}, {0, -3.2}, {2, -1}});
				L({{-2, 1}, {0, 3.2}, {2, 1}});
				break;
			case ESign::Ladder:
				L({{-3, -6}, {-3, 6}});
				L({{3, -6}, {3, 6}});
				for (const double Y : {-3.5, 0., 3.5})
				{
					L({{-3, Y}, {3, Y}});
				}
				break;
			case ESign::Lock:
				F(-4.5, -1, 4.5, 5.5);
				L({{-3, -1}, {-3, -3}, {-1.6, -4.8}, {1.6, -4.8}, {3, -3}, {3, -1}});
				break;
			case ESign::Open:
				F(-4.5, -.5, 4.5, 6);
				L({{2.6, -.5}, {2.6, -3.4}, {4, -5.4}, {6.6, -5.4}, {8, -3.6}, {8, -1.6}});
				break;
			case ESign::Check:
				L({{-4.6, -4.6}, {0, -6.4}, {4.6, -4.6}, {4.4, .4}, {2.6, 3.8}, {0, 6.2}, {-2.6, 3.8}, {-4.4, .4}, {-4.6, -4.6}});
				break;
			case ESign::Vent:
				for (const double Y : {-3.5, 0., 3.5})
				{
					L({{-5, Y}, {5, Y}});
				}
				break;
			default:
				Fill({At + FVector2D(0, -6) * K, At + FVector2D(5.5, 0) * K, At + FVector2D(0, 6) * K, At + FVector2D(-5.5, 0) * K}, C);
				Flush();
				break;
			}
		}
		/** What a room is for, drawn with a pen; R: half its height. */
		void Use(EDHDeckUse U, const FVector2D& At, double R, float A)
		{
			using FStroke = TArray<FVector2D>;
			static const auto Ring = [](double R, int32 N, double From = 0., double To = 360.)
			{
				FStroke S;
				for (int32 I = 0; I <= N; ++I)
				{
					const double T = FMath::DegreesToRadians(FMath::Lerp(From, To, double(I) / N));
					S.Emplace(R * FMath::Cos(T), R * FMath::Sin(T));
				}
				return S;
			};
			static const TArray<TArray<FStroke>> All = []
			{
				TArray<TArray<FStroke>> T;
				T.SetNum(int32(EDHDeckUse::Num));
				const auto Of = [&T](EDHDeckUse U) -> TArray<FStroke>& { return T[int32(U)]; };
				Of(EDHDeckUse::Machines) = {Ring(5.2, 18), Ring(1.8, 10)};
				for (int32 I = 0; I < 8; ++I)
				{
					const double W = I * PI / 4.;
					Of(EDHDeckUse::Machines).Add({FVector2D(FMath::Cos(W), FMath::Sin(W)) * 5.2, FVector2D(FMath::Cos(W), FMath::Sin(W)) * 8.4});
				}
				Of(EDHDeckUse::Beds) = {{{-8.5, -5.5}, {-8.5, 6}}, {{-8.5, 3}, {8.5, 3}, {8.5, 6}}, {{-6.5, 2.5}, {-6.5, -1}, {-2.5, -1}, {-2.5, 2.5}}, {{-1, -.2}, {6, -.2}, {8.5, 1.5}, {8.5, 3}}};
				Of(EDHDeckUse::Research) = {{{-3, -8}, {3, -8}}, {{-1.7, -8}, {-1.7, -2.5}, {-6.5, 7}, {6.5, 7}, {1.7, -2.5}, {1.7, -8}}, {{-4.2, 2.6}, {4.2, 2.6}}};
				FStroke Star;
				for (int32 I = 0; I <= 10; ++I)
				{
					const double W = -PI * .5 + I * PI / 5.;
					Star.Add(FVector2D(FMath::Cos(W), FMath::Sin(W)) * (I % 2 ? 3.7 : 8.8));
				}
				Of(EDHDeckUse::Command) = {Star};
				Of(EDHDeckUse::Stores) = {{{-7, -7}, {7, -7}, {7, 7}, {-7, 7}, {-7, -7}}, {{-7, -3.6}, {7, -3.6}}, {{-7, 3.6}, {7, 3.6}}, {{-6, 3.6}, {6, -3.6}}};
				Of(EDHDeckUse::Medical) = {{{-2.6, -7.5}, {2.6, -7.5}, {2.6, -2.6}, {7.5, -2.6}, {7.5, 2.6}, {2.6, 2.6}, {2.6, 7.5}, {-2.6, 7.5}, {-2.6, 2.6}, {-7.5, 2.6}, {-7.5, -2.6}, {-2.6, -2.6}, {-2.6, -7.5}}};
				Of(EDHDeckUse::Food) = {{{-4, -8}, {-4, 8}}, {{-6.8, -8}, {-6.8, -3}, {-1.2, -3}, {-1.2, -8}}, {{4, 8}, {4, -8}, {7, -4.5}, {7, .5}, {4, .5}}};
				Of(EDHDeckUse::Guard) = {{{-6.5, -6.5}, {0, -8.5}, {6.5, -6.5}, {6.2, .5}, {3.6, 5}, {0, 8.5}, {-3.6, 5}, {-6.2, .5}, {-6.5, -6.5}}, {{-3, -.5}, {-.6, 2.4}, {3.4, -3}}};
				Of(EDHDeckUse::Archive) = {{{0, 8.5}, {-4.6, 6.4}, {-6, 2.4}, {-4.6, -1.4}, {-2, -4}, {-1.6, -9}, {2.8, -5.4}, {5.6, -.6}, {5.8, 3.4}, {4, 6.8}, {0, 8.5}}, {{0, 8}, {-2.4, 5}, {-.2, .4}, {2.4, 4.6}, {0, 8}}};
				for (const double X : {-5.4, 0., 5.4})
				{
					Of(EDHDeckUse::Arms).Add({{X - 1.9, 7}, {X - 1.9, -2.5}, {X, -8}, {X + 1.9, -2.5}, {X + 1.9, 7}, {X - 1.9, 7}});
				}
				Of(EDHDeckUse::Radio) = {{{0, -1}, {0, 8}}, {{-3.5, 8}, {3.5, 8}}, Ring(4.4, 6, -45, 45), Ring(8.4, 8, -45, 45), Ring(4.4, 6, 135, 225), Ring(8.4, 8, 135, 225)};
				Of(EDHDeckUse::Papers) = {{{0, -5}, {-4, -6.8}, {-8.5, -6.8}, {-8.5, 5}, {-4, 5}, {0, 7}, {4, 5}, {8.5, 5}, {8.5, -6.8}, {4, -6.8}, {0, -5}}, {{0, -5}, {0, 7}}};
				Of(EDHDeckUse::View) = {{{-8.8, 0}, {-5, -4}, {0, -5.6}, {5, -4}, {8.8, 0}, {5, 4}, {0, 5.6}, {-5, 4}, {-8.8, 0}}, Ring(2.4, 12)};
				Of(EDHDeckUse::Garden) = {{{-6, 6}, {-6, -1}, {-2, -5.6}, {7.5, -7.5}, {5.6, 2}, {1, 6}, {-6, 6}}, {{-8, 8}, {3, -3}}};
				Of(EDHDeckUse::Roof) = {{{-7.5, 7.5}, {7.5, 7.5}}, {{0, 4.5}, {0, -7.5}}, {{-4.6, -3}, {0, -7.5}, {4.6, -3}}};
				Of(EDHDeckUse::Wash) = {{{0, -8.5}, {-4.8, .4}, {-4.4, 4.6}, {0, 7.5}, {4.4, 4.6}, {4.8, .4}, {0, -8.5}}};
				return T;
			}();
			const double K = R / 10.;
			for (int32 Turn = 0; Turn < 2; ++Turn)
			{
				for (const FStroke& S : All[int32(U)])
				{
					TArray<FVector2f> Q;
					for (const FVector2D& V : S)
					{
						Q.Add(FVector2f(At + V * K));
					}
					FSlateDrawElement::MakeLines(Out, Layer, Geo.ToPaintGeometry(), MoveTemp(Q), ESlateDrawEffect::None, Tint(Turn ? Cream(A) : Ink(.6f * A)), true, FMath::Max(1.2f, float(1.7 * K)) + (Turn ? 0.f : 2.6f));
				}
				++Layer;
			}
		}
		/** She herself; Way: where she looks, on the sheet. */
		void Arrow(const FVector2D& At, const FVector2D& Way, double K, const FLinearColor& Rim)
		{
			const FVector2D A = Way.GetSafeNormal(), B(-A.Y, A.X);
			const FVector2D Tip = At + A * 15. * K, L = At - A * 10. * K + B * 10. * K, M = At - A * 5. * K, R = At - A * 10. * K - B * 10. * K;
			Fill({Tip, L, M}, Red());
			Fill({Tip, M, R}, Red());
			Flush();
			Line({Tip, L, M, R, Tip}, Rim, float(2.6 * K));
			++Layer;
		}

		// ------------------------------------------------------------------ a floor
		void Grid(const FVector2D& Size) const
		{
			for (double X = 32.; X < Size.X; X += 32.)
			{
				Box(FVector2D(X, 0), FVector2D(1, Size.Y), Cream(.055f));
			}
			for (double Y = 32.; Y < Size.Y; Y += 32.)
			{
				Box(FVector2D(0, Y), FVector2D(Size.X, 1), Cream(.055f));
			}
		}
		struct FCorners { FVector2D P[4]; };
		FCorners Corners(const FBox2D& B, int32 L, double Z = 0.) const { return {{Eye.To(B.Min, L, Z), Eye.To(FVector2D(B.Max.X, B.Min.Y), L, Z), Eye.To(B.Max, L, Z), Eye.To(FVector2D(B.Min.X, B.Max.Y), L, Z)}}; }
		using FPoints = TArray<FVector2D>;
		FPoints Points(const FDHDeckShape& S, int32 L, double Z = 0.) const
		{
			FPoints Q;
			for (const FVector2D& V : S.P)
			{
				Q.Add(Eye.To(V, L, Z));
			}
			return Q;
		}
		void Body(const FDHDeckShape& S, int32 L, const FLinearColor& C, double Z = 0.)
		{
			const FPoints Q = Points(S, L, Z);
			for (const FIntVector& T : S.Tris)
			{
				Fill({Q[T.X], Q[T.Y], Q[T.Z]}, C);
			}
		}
		void Rim(const FDHDeckShape& S, int32 L, const FLinearColor& C, float W, float Dash = 0.f, double Z = 0.) const
		{
			TArray<FVector2f> Q;
			for (int32 I = 0; I <= S.P.Num(); ++I)
			{
				Q.Add(FVector2f(Eye.To(S.P[I % S.P.Num()], L, Z)));
			}
			if (Dash > 0.f)
			{
				FSlateDrawElement::MakeDashedLines(Out, Layer, Geo.ToPaintGeometry(), MoveTemp(Q), ESlateDrawEffect::None, Tint(C), W, Dash * Geo.Scale);
			}
			else
			{
				FSlateDrawElement::MakeLines(Out, Layer, Geo.ToPaintGeometry(), MoveTemp(Q), ESlateDrawEffect::None, Tint(C), true, W);
			}
		}
		void Room(const FCorners& Q, const FLinearColor& C) { Fill({Q.P[0], Q.P[1], Q.P[2], Q.P[3]}, C); }
		void Round(const FCorners& Q, const FLinearColor& C, float W, float Dash = 0.f) const { Line({Q.P[0], Q.P[1], Q.P[2], Q.P[3], Q.P[0]}, C, W, Dash); }

		/** bSmall: for the corner of the screen, without names, signs of the goal and herself. */
		void Deck(const UDHDeckMap& Map, int32 L, bool bPicked, bool bSmall, int32 Over, int32 Chosen)
		{
			const FDHDeckPlan& P = Map.Get();
			const FDHDeck& D = P.Decks[L];
			const float Was = Fade;
			// the others come out from under the one that is looked at
			Fade *= bPicked ? 1.f : float(FMath::Clamp(1. - Eye.Flat, 0., 1.));
			if (Fade < .01f)
			{
				Fade = Was;
				return;
			}
			Signs.Reset();
			const bool bAbove = !bPicked && L > Eye.Pick;
			const bool bModel = Eye.Flat < .97;
			const float Main = bPicked ? 1.f : .62f;
			if (!bAbove)
			{
				if (bModel)
				{
					const FLinearColor Side = Dim(Plate(), .55f);
					for (const FDHDeck::FPiece& E : D.Edge)
					{
						if (Map.Knows(E))
						{
							Fill({Eye.To(E.A, L), Eye.To(E.B, L), Eye.To(E.B, L, -1.6), Eye.To(E.A, L, -1.6)}, Side);
						}
					}
					Flush();
				}
				// what she has not found yet is only a shadow of itself
				for (const FDHDeck::FPiece& B : D.Fill)
				{
					Room(Corners(FBox2D(B.A, B.B), L), Map.Knows(B) ? Plate() : FMath::Lerp(Sea(), Plate(), .35f));
				}
				Flush();
			}
			for (const FDHDeck::FPiece& E : D.Edge)
			{
				// a hair over the corner, so that two lines meet
				const bool bKnown = Map.Knows(E);
				const FVector2D A = Eye.To(E.A, L), B = Eye.To(E.B, L), H = (B - A).GetSafeNormal() * (bPicked ? .9 : .5);
				Line({A - H, B + H}, Cream((bAbove ? .4f : bPicked ? 1.f : .8f) * (bKnown ? 1.f : .5f)), bKnown && bPicked ? 2.f : 1.2f, bKnown ? 0.f : 9.f);
			}
			++Layer;
			Openings(Map, L, bPicked, bAbove);

			// rooms, those at the back first
			TArray<int32> Rooms = D.Rooms.FilterByPredicate([&Map](int32 R) { return Map.State(R) != EDHDeckRoom::Unknown; });
			Rooms.Sort([&](int32 A, int32 B) { return Eye.To(P.Rooms[A].Box.GetCenter(), L).Y < Eye.To(P.Rooms[B].Box.GetCenter(), L).Y; });
			const auto Paint = [&Map](int32 R) { return Map.State(R) == EDHDeckRoom::Done ? Blue() : Red(); };
			if (bAbove)
			{
				for (const int32 R : Rooms)
				{
					if (Map.State(R) >= EDHDeckRoom::Entered)
					{
						Body(P.Rooms[R].Shape, L, Paint(R).CopyWithNewOpacity(.16f));
					}
				}
				Flush();
				for (const int32 R : Rooms)
				{
					const bool bIn = Map.State(R) >= EDHDeckRoom::Entered;
					Rim(P.Rooms[R].Shape, L, Cream(bIn ? .38f : .22f), 1.1f, bIn ? 0.f : 5.f);
				}
				++Layer;
			}
			else
			{
				for (const int32 R : Rooms)
				{
					const bool bIn = Map.State(R) >= EDHDeckRoom::Entered;
					FLinearColor C = bIn ? Paint(R).CopyWithNewOpacity(bPicked ? .97f : .72f) : Cream(.07f);
					if (bPicked && (R == Over || R == Chosen))
					{
						C = bIn ? FMath::Lerp(C, Cream(C.A), .22f) : Cream(.18f);
					}
					Body(P.Rooms[R].Shape, L, C);
				}
				Flush();
				for (const int32 R : Rooms)
				{
					if (Map.State(R) >= EDHDeckRoom::Entered)
					{
						for (const FDHDeckShape& W : P.Rooms[R].Wells)
						{
							Hole(W, L, bPicked ? 1.f : .6f);
						}
					}
				}
				++Layer;
				if (bPicked)
				{
					for (const int32 R : Rooms)
					{
						if (Map.State(R) >= EDHDeckRoom::Entered)
						{
							Ground(P.Rooms[R], L);
						}
					}
					++Layer;
					Things(Map, L, Rooms, bModel);
				}
				for (const int32 R : Rooms)
				{
					const bool bIn = Map.State(R) >= EDHDeckRoom::Entered;
					Rim(P.Rooms[R].Shape, L, Cream((bIn ? 1.f : .55f) * Main), bIn ? (bPicked ? 2.f : 1.5f) : 1.2f, bIn ? 0.f : 5.f);
				}
				++Layer;
				if (bModel)
				{
					// two of its walls stand, those at the back; the others would hide the floor
					TArray<TPair<FCorners, bool>> Walls;
					for (const int32 R : Rooms)
					{
						const FPoints Q = Points(P.Rooms[R].Shape, L), U = Points(P.Rooms[R].Shape, L, FMath::Min(P.Rooms[R].High, 12.) * .42);
						const bool bIn = Map.State(R) >= EDHDeckRoom::Entered;
						for (int32 A = 0; A < Q.Num(); ++A)
						{
							// one goes round it with the room to the right: a wall that runs to the right on the sheet has it in front
							const int32 B = (A + 1) % Q.Num();
							if (Q[B].X > Q[A].X + .5)
							{
								const FCorners W = {{Q[A], Q[B], U[B], U[A]}};
								Room(W, bIn ? Dim(Paint(R), .28f).CopyWithNewOpacity(bPicked ? .9f : .55f) : Cream(.05f));
								Walls.Emplace(W, bIn);
							}
						}
					}
					Flush();
					for (const TPair<FCorners, bool>& W : Walls)
					{
						Round(W.Key, Cream((W.Value ? .85f : .3f) * Main), 1.2f, W.Value ? 0.f : 4.f);
					}
					++Layer;
				}
				Levels(Map, L, bPicked);
				if (bPicked && Rooms.Contains(Map.MyRoom()))
				{
					Rim(P.Rooms[Map.MyRoom()].Shape, L, Ink(), bSmall ? 5.f : 7.f);
					++Layer;
					Rim(P.Rooms[Map.MyRoom()].Shape, L, Sand(), bSmall ? 3.f : 4.4f);
					++Layer;
				}
				if (bPicked && Rooms.Contains(Chosen) && Chosen != Map.MyRoom())
				{
					Rim(P.Rooms[Chosen].Shape, L, Cream(), 4.f);
					++Layer;
				}
			}

			// houses with stairs in them
			const auto Mine = [&](const FDHDeckLink& K) { return K.Decks.Contains(L) && Map.Knows(K); };
			if (!bAbove)
			{
				for (const FDHDeckLink& K : P.Links)
				{
					if (K.Kind == EDHDeckWay::Stairs && Mine(K))
					{
						K.bFlight ? Room(Steps(K, L), Ink(.45f * Main)) : Room(Corners(K.Box, L), Ink(.55f * Main));
					}
				}
				Flush();
				for (const FDHDeckLink& K : P.Links)
				{
					if (K.bFlight && Mine(K))
					{
						const FCorners Q = Steps(K, L);
						Round(Q, Cream(.85f * Main), 1.1f);
						for (int32 I = 1; I < 6; ++I)
						{
							Line({FMath::Lerp(Q.P[0], Q.P[1], I / 6.), FMath::Lerp(Q.P[3], Q.P[2], I / 6.)}, Cream(.6f * Main), 1.f);
						}
					}
					else if (K.Kind == EDHDeckWay::Stairs && Mine(K))
					{
						Round(Corners(K.Box, L), Cream(Main), 1.6f);
						for (int32 I = 1; I < 7; ++I)
						{
							const double X = FMath::Lerp(K.Box.Min.X, K.Box.Max.X, I / 7.);
							Line({Eye.To(FVector2D(X, K.Box.Min.Y), L), Eye.To(FVector2D(X, K.Box.Max.Y), L)}, Cream(.7f * Main), 1.2f);
						}
					}
				}
				++Layer;
				// what lies between two rooms that do not touch
				const auto Passages = [&](auto&& Do)
				{
					for (const FDHDeckDoor& W : P.Doors)
					{
						if (W.Deck == L && FVector2D::Distance(W.From, W.To) > 5. && Map.Knows(W))
						{
							const FVector2D S = W.bAlongX ? FVector2D(0., W.Width * .5 + .3) : FVector2D(W.Width * .5 + .3, 0.);
							Do(FCorners{{Eye.To(W.From - S, L), Eye.To(W.To - S, L), Eye.To(W.To + S, L), Eye.To(W.From + S, L)}});
						}
					}
				};
				Passages([&](const FCorners& Q) { Room(Q, Cream(.16f * Main)); });
				Flush();
				Passages([&](const FCorners& Q)
				{
					Line({Q.P[0], Q.P[1]}, Cream(.8f * Main), 1.3f);
					Line({Q.P[3], Q.P[2]}, Cream(.8f * Main), 1.3f);
				});
				++Layer;
				// doors: thresholds, sand coloured while they are locked
				for (int32 Turn = 0; Turn < 2; ++Turn)
				{
					for (const FDHDeckDoor& W : P.Doors)
					{
						if (W.Deck != L || !Map.Knows(W))
						{
							continue;
						}
						const FVector2D H = W.bAlongX ? FVector2D(1.15, FMath::Max(W.Width, 2.2) * .5) : FVector2D(FMath::Max(W.Width, 2.2) * .5, 1.15);
						const FCorners Q = Corners(FBox2D(W.At - H, W.At + H), L);
						if (Turn == 0)
						{
							Room(Q, Map.IsShut(W.Lock) ? Sand(Main) : Cream(Main));
						}
						else
						{
							Round(Q, Ink(Main), 1.f);
						}
					}
					Turn == 0 ? Flush() : void(++Layer);
				}
			}
			if (bModel)
			{
				// what leads on to the next floor above
				for (const FDHDeckLink& K : P.Links)
				{
					const int32 I = K.Decks.IndexOfByKey(L);
					if (I != INDEX_NONE && I + 1 < K.Decks.Num() && Map.Knows(K))
					{
						Line({Eye.To(K.At, L), Eye.To(K.bFlight ? K.To : K.At, K.Decks[I + 1])}, K.Kind == EDHDeckWay::Lift ? Sand(.95f) : Cream(.8f), K.Kind == EDHDeckWay::Lift ? 3.f : 1.8f, K.Kind == EDHDeckWay::Lift ? 0.f : K.Kind == EDHDeckWay::Stairs ? 3.f : 7.f);
					}
				}
				++Layer;
			}
			Way(Map, L, bPicked, bModel);
			if (bPicked)
			{
				for (const FDHDeckVent& V : P.Vents)
				{
					if (V.Deck == L && Map.Knows(V))
					{
						for (const FIntPoint& E : V.Lines)
						{
							Line({Eye.To(V.Points[E.X], L), Eye.To(V.Points[E.Y], L)}, Sand(.95f), 2.4f, 3.f);
						}
					}
				}
				++Layer;
				for (const FDHDeckVent& V : P.Vents)
				{
					for (const FDHDeckVent::FMouth& M : V.Mouths)
					{
						if (M.Deck == L && Map.Knows(V))
						{
							Badge(ESign::Vent, Eye.To(M.At, L), 6.5);
						}
					}
				}
			}
			const float Clear = bPicked ? 1.f : bAbove ? .35f : .8f;
			const double R0 = bSmall ? 8. : bPicked ? FMath::Lerp(9., 10., Eye.Flat) : 6.;
			for (const FDHDeckLink& K : P.Links)
			{
				if (Mine(K) && !(K.bFlight && K.Decks.Num() < 2))
				{
					Badge(K.Kind == EDHDeckWay::Stairs ? ESign::Stairs : K.Kind == EDHDeckWay::Lift ? ESign::Lift : ESign::Ladder, Eye.To(K.bFlight ? (K.At + K.To) * .5 : K.At, L), K.Kind == EDHDeckWay::Ladder || K.bFlight ? R0 * .85 : R0, Clear);
					if (!K.Lock.Id.IsNone() && Map.IsShut(K.Lock))
					{
						Badge(Map.CanOpen(K.Lock) ? ESign::Open : ESign::Lock, Eye.To(K.At, L) + FVector2D(R0 * 1.9, 0), R0 * .8, Clear);
					}
				}
			}
			for (const int32 R : Rooms)
			{
				// her papers are looked at there
				if (P.Rooms[R].bCheck && P.Rooms[R].Use != EDHDeckUse::Guard)
				{
					const FBox2D& B = P.Rooms[R].Box;
					Badge(ESign::Check, Eye.To(FVector2D(FMath::Lerp(B.Min.X, B.Max.X, .88), FMath::Lerp(B.Min.Y, B.Max.Y, .14)), L), R0, Clear);
				}
			}
			for (const FDHDeckDoor& W : P.Doors)
			{
				if (W.Deck == L && Map.Knows(W) && Map.IsShut(W.Lock))
				{
					Badge(Map.CanOpen(W.Lock) ? ESign::Open : ESign::Lock, Eye.To(W.At, L), R0 * .9, Clear);
				}
			}
			++Layer;
			if (bPicked)
			{
				// what is left lying in rooms she has been in
				for (int32 Turn = 0; Turn < 2; ++Turn)
				{
					for (int32 I = 0; I < P.Chests.Num(); ++I)
					{
						const int32 R = P.Chests[I].Room;
						if (R != INDEX_NONE && P.Chests[I].Deck == L && Map.State(R) == EDHDeckRoom::Entered && Map.IsLeft(I))
						{
							const double S = Turn == 0 ? 9. : 6.;
							Box(Eye.To(P.Chests[I].At, L) - FVector2D(S * .5), FVector2D(S), Turn == 0 ? Ink() : Sand());
							Signs.Emplace(Eye.To(P.Chests[I].At, L), 4.5);
						}
					}
					++Layer;
				}
			}
			if (!bSmall)
			{
				Goal(Map, L);
				if (bPicked)
				{
					if (Map.MyDeck() == L)
					{
						Signs.Emplace(Eye.To(FVector2D(Map.Me()), L), 14.);
					}
					Names(Map, L, Rooms);
				}
				if (Map.MyDeck() == L)
				{
					const FVector2D A(Map.Me()), W(FMath::Cos(FMath::DegreesToRadians(Map.MyYaw())), FMath::Sin(FMath::DegreesToRadians(Map.MyYaw())));
					Arrow(Eye.To(A, L), Eye.To(A + W * 3., L) - Eye.To(A, L), bPicked ? 1. : .7, Cream());
				}
				if (bModel && !(bPicked && Eye.Flat > .5))
				{
					// its name to the left of it, whichever side that is just now
					FVector2D Left(1e9, 0);
					for (const FDHDeck::FPiece& B : D.Fill)
					{
						const FCorners Q = Corners(FBox2D(B.A, B.B), L);
						for (const FVector2D& V : Q.P)
						{
							Left = V.X < Left.X ? V : Left;
						}
					}
					Text(Map.IsFound(L) ? D.Name : FText::FromString(TEXT("?")), Left - FVector2D(12, 0), Font("Black", bPicked ? 13 : 10, 2, Sea(.9f)), Cream(bPicked ? 1.f : .7f), 1.);
					++Layer;
				}
			}
			Fade = Was;
		}

	private:
		/** Open stairs in a room: their first corner, along them, and back. */
		FCorners Steps(const FDHDeckLink& K, int32 L) const
		{
			const FVector2D Along = K.To - K.At, S = FVector2D(-Along.Y, Along.X).GetSafeNormal() * K.Width * .5;
			return {{Eye.To(K.At - S, L), Eye.To(K.To - S, L), Eye.To(K.To + S, L), Eye.To(K.At + S, L)}};
		}
		/** An opening in the floor: crossed out, as on a builder's plan. */
		void Hole(const FDHDeckShape& S, int32 L, float A)
		{
			Body(S, L, Ink(.55f * A));
			Flush();
			Rim(S, L, Cream(.9f * A), 1.5f);
			if (S.P.Num() == 4)
			{
				Line({Eye.To(S.P[0], L), Eye.To(S.P[2], L)}, Cream(.45f * A), 1.f);
				Line({Eye.To(S.P[1], L), Eye.To(S.P[3], L)}, Cream(.45f * A), 1.f);
			}
			else
			{
				const FVector2D M = FBox2D(S.P).GetCenter();
				for (const FVector2D& V : S.P)
				{
					Line({Eye.To(V, L), Eye.To(M, L)}, Cream(.3f * A), 1.f);
				}
			}
		}
		/** Galleries and catwalks: on the floor they are nearest to, and in the model as high above it as they are. */
		void Levels(const UDHDeckMap& Map, int32 L, bool bPicked)
		{
			const FDHDeckPlan& P = Map.Get();
			TArray<TPair<const FDHDeckRoom::FLevel*, int32>> All;
			for (int32 R = 0; R < P.Rooms.Num(); ++R)
			{
				if (P.Rooms[R].Levels.Num() && Map.State(R) >= EDHDeckRoom::Entered)
				{
					for (const FDHDeckRoom::FLevel& V : P.Rooms[R].Levels)
					{
						if (V.Deck == L)
						{
							All.Emplace(&V, R);
						}
					}
				}
			}
			const auto Up = [&](const FDHDeckRoom::FLevel& V) { return FMath::Max(0., V.Z - P.Decks[L].Z) * .42; };
			for (const TPair<const FDHDeckRoom::FLevel*, int32>& V : All)
			{
				const FLinearColor C = FMath::Lerp(Map.State(V.Value) == EDHDeckRoom::Done ? Blue() : Red(), Cream(), .22f).CopyWithNewOpacity(bPicked ? .8f : .5f);
				for (const FDHDeckShape& B : V.Key->Boxes)
				{
					Body(B, L, C, Up(*V.Key));
				}
			}
			Flush();
			for (const TPair<const FDHDeckRoom::FLevel*, int32>& V : All)
			{
				for (const TPair<FVector2D, FVector2D>& E : V.Key->Rails)
				{
					Line({Eye.To(E.Key, L, Up(*V.Key)), Eye.To(E.Value, L, Up(*V.Key))}, Cream(bPicked ? .85f : .5f), 1.2f);
				}
			}
			++Layer;
		}
		/** A line of a pattern, cut off at the walls. */
		void Cut(const FDHDeckShape& S, const FVector2D& A, const FVector2D& Dir, int32 L, const FLinearColor& C, float W) const
		{
			TArray<double, TInlineAllocator<8>> T;
			for (int32 I = 0; I < S.P.Num(); ++I)
			{
				const FVector2D P = S.P[I], E = S.P[(I + 1) % S.P.Num()] - P;
				const double D = FVector2D::CrossProduct(Dir, E);
				if (FMath::Abs(D) > 1e-6)
				{
					const double U = FVector2D::CrossProduct(P - A, Dir) / D;
					if (U >= 0. && U < 1.)
					{
						T.Add(FVector2D::CrossProduct(P - A, E) / D);
					}
				}
			}
			T.Sort();
			for (int32 I = 0; I + 1 < T.Num(); I += 2)
			{
				Line({Eye.To(A + Dir * T[I], L), Eye.To(A + Dir * T[I + 1], L)}, C, W);
			}
		}
		/** What one walks on: iron plates askew among machines, great squares where goods stand, an edging in rooms with a carpet. */
		void Ground(const FDHDeckRoom& R, int32 L) const
		{
			const FVector2D S = R.Box.GetSize();
			if (R.Use == EDHDeckUse::Machines)
			{
				for (double T = 3.; T < S.X + S.Y; T += 3.)
				{
					Cut(R.Shape, R.Box.Min + FVector2D(T, .01), FVector2D(-1, 1), L, Ink(.13f), 1.2f);
				}
			}
			else if (R.Use == EDHDeckUse::Stores || R.Use == EDHDeckUse::Arms)
			{
				for (double X = 5.; X < S.X - 1.; X += 5.)
				{
					Cut(R.Shape, R.Box.Min + FVector2D(X, 0.), FVector2D(0, 1), L, Ink(.13f), 1.2f);
				}
				for (double Y = 5.; Y < S.Y - 1.; Y += 5.)
				{
					Cut(R.Shape, R.Box.Min + FVector2D(0., Y), FVector2D(1, 0), L, Ink(.13f), 1.2f);
				}
			}
			else if (R.Use == EDHDeckUse::Command || R.Use == EDHDeckUse::Archive || R.Use == EDHDeckUse::View)
			{
				Rim(R.Shape.Inside(1.2), L, Sand(.7f), 1.4f);
				if (R.Use == EDHDeckUse::Archive)
				{
					Rim(R.Shape.Inside(2.1), L, Sand(.7f), 1.4f);
				}
			}
			else if (R.Use == EDHDeckUse::Research || R.Use == EDHDeckUse::Medical)
			{
				Rim(R.Shape.Inside(1.2), L, Cream(.35f), 1.2f, 3.f);
			}
		}
		/** Whatever really stands in the rooms she has been in; what is tall stands up in the model. */
		void Things(const UDHDeckMap& Map, int32 L, const TArray<int32>& Rooms, bool bModel)
		{
			const FDHDeckPlan& P = Map.Get();
			struct FShape { FCorners Low, High; double Y; bool bTall, bMark; };
			TArray<FShape> Shapes;
			for (int32 R = 0; R < P.Rooms.Num(); ++R)
			{
				if (Map.State(R) < EDHDeckRoom::Entered)
				{
					continue;
				}
				for (const int32 I : P.Rooms[R].Things)
				{
					const FDHDeckThing& T = P.Things[I];
					if (T.Deck != L)
					{
						continue;
					}
					const double Up = T.Up * .42;
					const double W = FMath::DegreesToRadians(T.Yaw);
					const FVector2D X = FVector2D(FMath::Cos(W), FMath::Sin(W)) * T.Size.X * .5, Y = FVector2D(-FMath::Sin(W), FMath::Cos(W)) * T.Size.Y * .5;
					if (T.bLine)
					{
						const FVector2D A = T.Size.X > T.Size.Y ? X : Y;
						Line({Eye.To(T.At - A, L, Up), Eye.To(T.At + A, L, Up)}, Ink(.55f), 1.4f);
						continue;
					}
					FShape& S = Shapes.AddDefaulted_GetRef();
					S.bMark = T.bLandmark;
					S.bTall = bModel && T.Size.Z > 1.7;
					const double H = Up + (S.bTall ? FMath::Min(T.Size.Z, 14.) * .42 : 0.);
					const FVector2D C[4] = {T.At - X - Y, T.At + X - Y, T.At + X + Y, T.At - X + Y};
					for (int32 K = 0; K < 4; ++K)
					{
						S.Low.P[K] = Eye.To(C[K], L, Up);
						S.High.P[K] = Eye.To(C[K], L, H);
					}
					S.Y = Eye.To(T.At, L).Y;
				}
			}
			++Layer;
			Shapes.Sort([](const FShape& A, const FShape& B) { return A.Y < B.Y; });
			for (const FShape& S : Shapes)
			{
				if (S.bTall)
				{
					for (int32 K = 0; K < 4; ++K)
					{
						const int32 N = (K + 1) % 4;
						// only the sides that face this way: their lower edge runs to the left
						if (S.Low.P[N].X < S.Low.P[K].X)
						{
							Fill({S.Low.P[K], S.Low.P[N], S.High.P[N], S.High.P[K]}, Dim(Plate(), .62f).CopyWithNewOpacity(.85f));
						}
					}
				}
				Room(S.High, S.bMark ? Sand(.75f) : S.bTall ? Dim(Plate(), .25f).CopyWithNewOpacity(.85f) : Ink(.2f));
			}
			Flush();
			for (const FShape& S : Shapes)
			{
				Round(S.High, S.bMark ? Ink() : S.bTall ? Cream(.5f) : Ink(.42f), S.bMark ? 1.6f : 1.f);
			}
			++Layer;
		}
		/** Halls that come up through this floor from below: open, so crossed out as on a builder's plan. In the model their corners run through. */
		void Openings(const UDHDeckMap& Map, int32 L, bool bPicked, bool bAbove)
		{
			const FDHDeckPlan& P = Map.Get();
			const bool bModel = Eye.Flat < .97;
			for (const FIntPoint& V : P.Decks[L].Voids)
			{
				if (Map.State(V.X) >= EDHDeckRoom::Entered)
				{
					const FDHDeckShape& S = P.Rooms[V.X].Shafts[V.Y].Shape;
					Hole(S, L, bPicked ? 1.f : bAbove ? .35f : .65f);
					if (bPicked && V.X == Map.MyRoom())
					{
						++Layer;
						Rim(S, L, Sand(), 3.f);
					}
				}
			}
			++Layer;
			if (bModel)
			{
				for (const int32 R : P.Decks[L].Rooms)
				{
					for (const FDHDeckRoom::FShaft& S : P.Rooms[R].Shafts)
					{
						if (S.TopDeck > L && Map.State(R) >= EDHDeckRoom::Entered)
						{
							for (const FVector2D& V : S.Shape.P)
							{
								Line({Eye.To(V, L), Eye.To(V, S.TopDeck)}, Cream(.5f), 1.4f);
							}
						}
					}
				}
			}
			++Layer;
		}
		/** The way the mission wants her to go, on this floor and up from it. */
		void Way(const UDHDeckMap& Map, int32 L, bool bPicked, bool bModel)
		{
			const TArray<FVector>& W = Map.GetWay();
			for (int32 I = 0; I + 1 < W.Num(); ++I)
			{
				const int32 A = int32(W[I].Z), B = int32(W[I + 1].Z);
				if (FMath::Min(A, B) == L && (A == B || bModel))
				{
					const FVector2D P = Eye.To(FVector2D(W[I]), A), Q = Eye.To(FVector2D(W[I + 1]), B);
					Line({P, Q}, Ink(bPicked ? .7f : .35f), bPicked ? 7.f : 4.f);
				}
			}
			++Layer;
			for (int32 I = 0; I + 1 < W.Num(); ++I)
			{
				const int32 A = int32(W[I].Z), B = int32(W[I + 1].Z);
				if (FMath::Min(A, B) == L && (A == B || bModel))
				{
					Line({Eye.To(FVector2D(W[I]), A), Eye.To(FVector2D(W[I + 1]), B)}, Sand(bPicked ? 1.f : .7f), bPicked ? 3.6f : 2.f);
				}
			}
			++Layer;
		}
		void Goal(const UDHDeckMap& Map, int32 L)
		{
			const FDHDeckPlan& P = Map.Get();
			const int32 G = Map.GetGoal();
			if (G == INDEX_NONE || P.Rooms[G].Deck != L)
			{
				return;
			}
			if (Map.State(G) == EDHDeckRoom::Unknown)
			{
				Body(P.Rooms[G].Shape, L, Red(.14f));
				Flush();
				Rim(P.Rooms[G].Shape, L, Sand(.95f), 2.2f, 6.f);
				++Layer;
			}
			// at its edge, so that its name can be read
			const FBox2D& B = P.Rooms[G].Box;
			Badge(ESign::Goal, Eye.To(FVector2D(B.GetCenter().X, FMath::Lerp(B.Min.Y, B.Max.Y, .12)), L), 12.);
		}
		/** Where a name of this size finds room between the signs: in the middle, or as near to it as it can. */
		FVector2D Free(const UDHDeckMap& Map, int32 R, int32 L, const FVector2D& Size) const
		{
			const FDHDeckRoom& Room = Map.Get().Rooms[R];
			FDHDeckShape Walls;
			Walls.P = Points(Room.Shape, L);
			const FVector2D H = Size * .5;
			const auto Place = [&](const FIntPoint& C) { return Eye.To(FVector2D(FMath::Lerp(Room.Box.Min.X, Room.Box.Max.X, C.X / 12.), FMath::Lerp(Room.Box.Min.Y, Room.Box.Max.Y, C.Y / 12.)), L); };
			const auto InTheWay = [&](const FVector2D& M)
			{
				double N = 0.;
				for (const TPair<FVector2D, double>& S : Signs)
				{
					const FVector2D D(FMath::Max(FMath::Abs(S.Key.X - M.X) - H.X, 0.), FMath::Max(FMath::Abs(S.Key.Y - M.Y) - H.Y, 0.));
					N += FMath::Max(0., S.Value + 1. - D.Size());
				}
				return N;
			};
			const auto Fits = [&](const FVector2D& M)
			{
				const FVector2D E(FMath::Max(H.X - 4., 1.), FMath::Max(H.Y - 4., 1.));
				return Walls.Holds(M + E) && Walls.Holds(M - E) && Walls.Holds(M + FVector2D(E.X, -E.Y)) && Walls.Holds(M + FVector2D(-E.X, E.Y));
			};
			const FIntPoint Mid(6, 6);
			if (const FIntPoint* Was = Kept ? Kept->Find(R) : nullptr)
			{
				const FVector2D M = Place(*Was);
				if (InTheWay(M) <= 0. && (*Was == Mid || Fits(M)))
				{
					return M;
				}
			}
			const FVector2D C = Place(Mid);
			FIntPoint Best = Mid;
			double Least = InTheWay(C) * 100.;
			for (int32 Y = 1; Y < 12 && Least > 0.; ++Y)
			{
				for (int32 X = 1; X < 12; ++X)
				{
					const FVector2D M = Place(FIntPoint(X, Y));
					const double Far = FVector2D::Distance(M, C) + 1.;
					if (Far < Least && Fits(M))
					{
						if (const double N = Far + InTheWay(M) * 100.; N < Least)
						{
							Least = N;
							Best = FIntPoint(X, Y);
						}
					}
				}
			}
			if (Kept)
			{
				Kept->Add(R, Best);
			}
			return Place(Best);
		}
		void Names(const UDHDeckMap& Map, int32 L, const TArray<int32>& Rooms)
		{
			const FDHDeckPlan& P = Map.Get();
			const int32 Size = Eye.Flat > .5 ? 10 : 9;
			for (const int32 R : Rooms)
			{
				const FBox2D& B = P.Rooms[R].Box;
				const bool bIn = Map.State(R) >= EDHDeckRoom::Entered;
				const double Wide = B.GetSize().X * Eye.Zoom - 12., High = B.GetSize().Y * Eye.Zoom * FMath::Sin(Eye.Lean());
				FVector2D At = Eye.To(B.GetCenter(), L);
				const EDHDeckUse What = P.Rooms[R].Use;
				if (!Map.IsNamed(R))
				{
					// a guarded door tells what is behind it, and so do the doors of the archive
					if (What == EDHDeckUse::Guard || What == EDHDeckUse::Archive)
					{
						Use(What, At, 11., .85f);
					}
					else if (High > 26.)
					{
						Text(FText::FromString(TEXT("?")), At, Font("Black", Size + 4), Cream(.6f));
					}
					continue;
				}
				const FSlateFontInfo F = Font("Bold", Size, 1);
				TArray<FString> Words, Rows;
				P.Rooms[R].Name.ToString().ParseIntoArrayWS(Words);
				for (const FString& W : Words)
				{
					const FString Longer = Rows.Num() ? Rows.Last() + TEXT(" ") + W : W;
					if (Rows.Num() && Measure(FText::FromString(Longer), F).X <= Wide)
					{
						Rows.Last() = Longer;
					}
					else
					{
						Rows.Add(W);
					}
				}
				const double Step = Size * 1.6;
				const bool bSign = What != EDHDeckUse::Plain, bName = Rows.Num() * Step <= High + 2. && Measure(FText::FromString(Rows[0]), F).X <= Wide + 10.;
				if (!bName)
				{
					if (bSign && High > 20. && Wide > 14.)
					{
						Use(What, At, 9., bIn ? .95f : .6f);
					}
					continue;
				}
				const bool bOver = bSign && High > Rows.Num() * Step + 32.;
				double Broad = 0.;
				for (const FString& W : Rows)
				{
					Broad = FMath::Max(Broad, Measure(FText::FromString(W), F).X);
				}
				At = Free(Map, R, L, FVector2D(Broad, Rows.Num() * Step + (bOver ? 26. : 0.)));
				if (bOver)
				{
					// its sign above its name
					Use(What, At - FVector2D(0, Rows.Num() * Step * .5 + 3.), 10., bIn ? .95f : .6f);
					At.Y += 13.;
				}
				for (int32 I = 0; I < Rows.Num(); ++I)
				{
					Text(FText::FromString(Rows[I]), At + FVector2D(0, (I - (Rows.Num() - 1) * .5) * Step), F, Cream(bIn ? 1.f : .7f));
				}
			}
			++Layer;
		}

		const FGeometry& Geo;
		FSlateWindowElementList& Out;
		float Fade;
		FSlateResourceHandle White;
		TArray<FSlateVertex> Verts;
		TArray<SlateIndex> Index;
	};
}

// ---------------------------------------------------------------------------------------------- the small map
int32 DHPaintSmallDeck(const UDHDeckMap& Map, const FGeometry& Geo, FSlateWindowElementList& Out, int32 Layer, float Fade, float Side, float Foot, bool bLit)
{
	using namespace DHDeckInk;
	const double Began = FPlatformTime::Seconds();
	const FDHDeckPlan& P = Map.Get();
	FDHDeckEye Eye;
	Eye.Num = P.Decks.Num();
	Eye.Pick = Map.MyDeck();
	Eye.Focus = FVector2D(Map.Me());
	Eye.Mid = FVector2D(Side * .5);
	Eye.Zoom = (Side * .5 - 4.) / 32.;
	FPen Pen(Geo, Out, Layer, Fade, Eye);
	Pen.Box(FVector2D::ZeroVector, FVector2D(Side, Side + Foot), bLit ? Red() : Ink());
	++Pen.Layer;
	Pen.Box(FVector2D(4.), FVector2D(Side - 8.), Sea());
	++Pen.Layer;
	Out.PushClip(FSlateClippingZone(Geo.ToPaintGeometry(FVector2f(Side - 8.f, Side - 8.f), FSlateLayoutTransform(FVector2f(4.f, 4.f)))));
	Pen.Grid(FVector2D(Side));
	++Pen.Layer;
	Pen.Deck(Map, Map.MyDeck(), true, true, INDEX_NONE, INDEX_NONE);
	const double Edge = Side * .5 - 18.;
	if (Map.GetGoal() != INDEX_NONE && Map.GetGoal() != Map.MyRoom())
	{
		const FDHDeckRoom& G = P.Rooms[Map.GetGoal()];
		FVector2D D = Eye.To(G.Box.GetCenter(), Eye.Pick) - Eye.Mid;
		D.X = FMath::Clamp(D.X, -Edge, Edge);
		D.Y = FMath::Clamp(D.Y, -Edge, Edge);
		const FVector2D At = Eye.Mid + D;
		Pen.Badge(ESign::Goal, At, 9.);
		if (G.Deck != Map.MyDeck())
		{
			// further up, or further down
			const double S = G.Deck > Map.MyDeck() ? -1. : 1.;
			const FVector2D T = At + FVector2D(0, S * (At.Y + S * 18. < 8. || At.Y + S * 18. > Side - 8. ? -15. : 15.));
			++Pen.Layer;
			Pen.Line({T + FVector2D(-6, -S * 3), T + FVector2D(0, S * 3), T + FVector2D(6, -S * 3)}, Ink(), 5.f);
			++Pen.Layer;
			Pen.Line({T + FVector2D(-6, -S * 3), T + FVector2D(0, S * 3), T + FVector2D(6, -S * 3)}, Sand(), 2.6f);
		}
		++Pen.Layer;
	}
	const double Y = FMath::DegreesToRadians(Map.MyYaw());
	Pen.Arrow(Eye.Mid, FVector2D(FMath::Cos(Y), FMath::Sin(Y)), .8, Cream());
	Out.PopClip();
	Pen.Text(FText::AsNumber(Map.MyDeck() + 1), FVector2D(13, Side + Foot * .5 - 2.), Font("Black", 12), Sand(), 0.);
	Pen.Text(Map.Where(), FVector2D(Side * .5 + 6., Side + Foot * .5 - 2.), Font("Bold", 11), Paper());
	Map.Cost = FMath::Lerp(Map.Cost, float((FPlatformTime::Seconds() - Began) * 1000.), .1f);
	return Pen.Layer + 1;
}

// ---------------------------------------------------------------------------------------------- the sheet
class SDHDeckSheet : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SDHDeckSheet) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UDHDeckMap>, Map)
	SLATE_END_ARGS()

	/** What she chose last time holds for the next. */
	static inline bool bWhole = true;
	int32 Deck = 0, Over = INDEX_NONE, Chosen = INDEX_NONE;

	void Construct(const FArguments& InArgs)
	{
		Map = InArgs._Map;
		SetClipping(EWidgetClipping::ClipToBounds);
		if (const UDHDeckMap* M = Map.Get())
		{
			Deck = M->MyDeck();
			Eye.Num = M->Get().Decks.Num();
			Eye.Pick = Deck;
			// opens as one floor and unfolds
			Eye.Flat = 1.;
		}
	}
	void ShowWhole(bool bNew)
	{
		bWhole = bNew;
		Kept.Reset();
		WantShift = FVector2D::ZeroVector;
		WantIn = 1.;
	}
	void ShowDeck(int32 New)
	{
		if (New != Deck)
		{
			Deck = New;
			Kept.Reset();
			Chosen = Over = INDEX_NONE;
			if (!bWhole)
			{
				WantShift = FVector2D::ZeroVector;
				WantIn = 1.;
			}
		}
	}
	void ToMe()
	{
		if (const UDHDeckMap* M = Map.Get())
		{
			ShowDeck(M->MyDeck());
			Chosen = INDEX_NONE;
			WantTurn = -28.;
			WantTilt = 30.;
			WantShift = FVector2D::ZeroVector;
			WantIn = 1.;
		}
	}
	void Turn(double By) { WantTurn += By; }
	void Tilt(double By) { WantTilt = FMath::Clamp(WantTilt + By, 14., 72.); }
	void Zoom(double By, const FVector2D& Hand = FVector2D::ZeroVector)
	{
		const double Old = WantIn;
		WantIn = FMath::Clamp(WantIn * By, .7, 5.);
		// what is under the hand stays under it
		WantShift = Hand + (WantShift - Hand) * (WantIn / Old);
	}
	void Pan(const FVector2D& By) { WantShift += By; }
	void SetTurn(double New) { WantTurn = New; }

	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(700, 700); }
	virtual bool ComputeVolatility() const override { return true; }

	virtual void Tick(const FGeometry& Geo, const double, const float Dt) override
	{
		const UDHDeckMap* M = Map.Get();
		if (!M || !M->IsOn())
		{
			return;
		}
		const double K = 1. - FMath::Exp(-11. * FMath::Min(Dt, .1f));
		Eye.Flat = FMath::Lerp(Eye.Flat, bWhole ? 0. : 1., K);
		if (FMath::Abs(Eye.Flat - (bWhole ? 0. : 1.)) < .001)
		{
			Eye.Flat = bWhole ? 0. : 1.;
		}
		Eye.Pick = FMath::Lerp(Eye.Pick, double(Deck), K);
		Eye.Turn = FMath::Lerp(Eye.Turn, WantTurn, K);
		Eye.Tilt = FMath::Lerp(Eye.Tilt, WantTilt, K);
		In = FMath::Lerp(In, WantIn, K);
		Shift = FMath::Lerp(Shift, WantShift, K);

		// both ways of looking fill the sheet; in between, something in between
		const FVector2D Size = Geo.GetLocalSize();
		const FDHDeckPlan& P = M->Get();
		const auto Fit = [&](bool bFlat, FVector2D& Focus, FVector2D& Off, double& Z)
		{
			FDHDeckEye E = Eye;
			E.Flat = bFlat ? 1. : 0.;
			E.Pick = Deck;
			E.Zoom = 1.;
			E.Mid = FVector2D::ZeroVector;
			FBox2D Whole(ForceInit);
			for (const FDHDeck::FPiece& B : P.Decks[Deck].Fill)
			{
				Whole += FBox2D(B.A, B.B);
			}
			E.Focus = Focus = bFlat ? Whole.GetCenter() : P.Bounds.GetCenter();
			FBox2D Seen(ForceInit);
			for (int32 L = bFlat ? Deck : 0; L < (bFlat ? Deck + 1 : P.Decks.Num()); ++L)
			{
				for (const FDHDeck::FPiece& B : P.Decks[L].Fill)
				{
					for (const FVector2D& Q : {B.A, B.B, FVector2D(B.A.X, B.B.Y), FVector2D(B.B.X, B.A.Y)})
					{
						Seen += E.To(Q, L);
					}
				}
			}
			const FVector2D Room = bFlat ? Size - FVector2D(90, 130) : Size - FVector2D(250, 60);
			Z = FMath::Min(FMath::Min(Room.X / Seen.GetSize().X, Room.Y / Seen.GetSize().Y), 9.);
			Off = -Seen.GetCenter() * Z + (bFlat ? FVector2D(0, 18) : FVector2D(55, 0));
		};
		FVector2D FocusA, FocusB, OffA, OffB;
		double ZoomA, ZoomB;
		Fit(true, FocusA, OffA, ZoomA);
		Fit(false, FocusB, OffB, ZoomB);
		const FVector2D Focus = FMath::Lerp(FocusB, FocusA, Eye.Flat), Off = FMath::Lerp(OffB, OffA, Eye.Flat);
		const double Z = FMath::Lerp(ZoomB, ZoomA, Eye.Flat);
		const double J = bFirst ? 1. : K;
		bFirst = false;
		Eye.Focus = FMath::Lerp(Eye.Focus, Focus, J);
		Base = FMath::Lerp(Base, Off, J);
		BaseZoom = FMath::Lerp(BaseZoom, Z, J);
		Eye.Zoom = BaseZoom * In;
		Eye.Mid = Size * .5 + Base * In + Shift;
	}

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override
	{
		using namespace DHDeckInk;
		const UDHDeckMap* M = Map.Get();
		FPen Pen(Geo, Out, Layer, Style.GetColorAndOpacityTint().A, Eye);
		Pen.Kept = &Kept;
		Pen.Box(FVector2D::ZeroVector, Geo.GetLocalSize(), Sea());
		++Pen.Layer;
		Pen.Grid(Geo.GetLocalSize());
		++Pen.Layer;
		if (!M || !M->IsOn() || bFirst)
		{
			return Pen.Layer;
		}
		for (int32 L = 0; L < M->Get().Decks.Num(); ++L)
		{
			Pen.Deck(*M, L, L == Deck, false, Over, Chosen);
		}
		Pen.Text(M->IsFound(Deck) ? M->Get().Decks[Deck].Name : LOCTEXT("NotFound", "Not yet found"), FVector2D(28, 40), Font("Black", 23, 2, Sea()), Cream(), 0.);
		return Pen.Layer + 1;
	}

	virtual FReply OnMouseButtonDown(const FGeometry& Geo, const FPointerEvent& E) override
	{
		Dragged = 0.f;
		bRight = E.GetEffectingButton() != EKeys::LeftMouseButton;
		return FReply::Handled().CaptureMouse(SharedThis(this));
	}
	virtual FReply OnMouseMove(const FGeometry& Geo, const FPointerEvent& E) override
	{
		if (HasMouseCapture())
		{
			const FVector2D D = E.GetCursorDelta() / Geo.Scale;
			Dragged += D.Size();
			if (Dragged > 5.f)
			{
				if (bWhole && !bRight)
				{
					Turn(-D.X * .3);
					Tilt(D.Y * .2);
					Eye.Turn = WantTurn;
					Eye.Tilt = WantTilt;
				}
				else
				{
					Pan(D);
					Shift = WantShift;
				}
			}
			return FReply::Handled();
		}
		int32 L;
		Over = At(Geo, E.GetScreenSpacePosition(), L);
		OverDeck = L;
		return FReply::Unhandled();
	}
	virtual FReply OnMouseButtonUp(const FGeometry& Geo, const FPointerEvent& E) override
	{
		if (!HasMouseCapture())
		{
			return FReply::Unhandled();
		}
		if (Dragged <= 5.f && !bRight)
		{
			int32 L;
			const int32 R = At(Geo, E.GetScreenSpacePosition(), L);
			if (R != INDEX_NONE)
			{
				Chosen = R == Chosen ? INDEX_NONE : R;
			}
			else if (L != INDEX_NONE && L != Deck)
			{
				ShowDeck(L);
			}
			else
			{
				Chosen = INDEX_NONE;
			}
		}
		return FReply::Handled().ReleaseMouseCapture();
	}
	virtual FReply OnMouseWheel(const FGeometry& Geo, const FPointerEvent& E) override
	{
		Zoom(FMath::Pow(1.2, double(E.GetWheelDelta())), FVector2D(Geo.AbsoluteToLocal(E.GetScreenSpacePosition())) - FVector2D(Geo.GetLocalSize()) * .5 - Base * WantIn);
		return FReply::Handled();
	}
	virtual void OnMouseLeave(const FPointerEvent&) override { Over = OverDeck = INDEX_NONE; }
	virtual FCursorReply OnCursorQuery(const FGeometry&, const FPointerEvent&) const override
	{
		return FCursorReply::Cursor(HasMouseCapture() && Dragged > 5.f ? EMouseCursor::GrabHandClosed : Over != INDEX_NONE || (OverDeck != INDEX_NONE && OverDeck != Deck) ? EMouseCursor::Hand : EMouseCursor::Default);
	}

private:
	/** The room of the floor that is looked at, under this point; else which floor lies there, the uppermost first. */
	int32 At(const FGeometry& Geo, const FVector2D& Screen, int32& OutDeck) const
	{
		OutDeck = INDEX_NONE;
		const UDHDeckMap* M = Map.Get();
		if (!M || !M->IsOn())
		{
			return INDEX_NONE;
		}
		const FVector2D H(Geo.AbsoluteToLocal(Screen));
		const FDHDeckPlan& P = M->Get();
		const FVector2D Here = Eye.From(H, Deck);
		for (const int32 R : P.Decks[Deck].Rooms)
		{
			if (M->State(R) != EDHDeckRoom::Unknown && P.Rooms[R].Shape.Holds(Here))
			{
				OutDeck = Deck;
				return R;
			}
		}
		for (const FIntPoint& V : P.Decks[Deck].Voids)
		{
			if (M->State(V.X) >= EDHDeckRoom::Entered && P.Rooms[V.X].Shafts[V.Y].Shape.Holds(Here))
			{
				OutDeck = Deck;
				return V.X;
			}
		}
		if (bWhole)
		{
			for (int32 L = P.Decks.Num() - 1; L >= 0; --L)
			{
				const FVector2D There = Eye.From(H, L);
				if (P.Decks[L].Fill.ContainsByPredicate([&](const FDHDeck::FPiece& B) { return FBox2D(B.A, B.B).IsInside(There); }))
				{
					OutDeck = L;
					// the floor in front hides those below it, but not those above
					if (L <= Deck)
					{
						break;
					}
				}
			}
		}
		return INDEX_NONE;
	}

	TWeakObjectPtr<UDHDeckMap> Map;
	FDHDeckEye Eye;
	mutable TMap<int32, FIntPoint> Kept;
	double WantTurn = -28., WantTilt = 30., In = 1., WantIn = 1., BaseZoom = 4.;
	FVector2D Shift = FVector2D::ZeroVector, WantShift = FVector2D::ZeroVector, Base = FVector2D::ZeroVector;
	float Dragged = 0.f;
	int32 OverDeck = INDEX_NONE;
	bool bRight = false, bFirst = true;
};

// ---------------------------------------------------------------------------------------------- beside it
/** One floor in the list: its number and name, how much of it she has seen, and whether she or the goal is there. */
class SDHDeckRow : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SDHDeckRow) : _Deck(0) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UDHDeckMap>, Map)
		SLATE_ARGUMENT(TSharedPtr<SDHDeckSheet>, Sheet)
		SLATE_ARGUMENT(int32, Deck)
	SLATE_END_ARGS()
	void Construct(const FArguments& InArgs)
	{
		Map = InArgs._Map;
		Sheet = InArgs._Sheet;
		Deck = InArgs._Deck;
	}
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(288, 35); }
	virtual bool ComputeVolatility() const override { return true; }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override
	{
		using namespace DHDeckInk;
		const UDHDeckMap* M = Map.Get();
		if (!M || !M->IsOn())
		{
			return Layer;
		}
		const FVector2D S = Geo.GetLocalSize();
		const bool bNow = Sheet->Deck == Deck, bFound = M->IsFound(Deck);
		const FDHDeck& D = M->Get().Decks[Deck];
		FPen Pen(Geo, Out, Layer, 1.f);
		Pen.Box(FVector2D::ZeroVector, S, bNow ? Ink() : IsHovered() ? Hex(TEXT("C4AC7C")) : Wash());
		++Pen.Layer;
		Pen.Box(FVector2D(0, S.Y - 4), FVector2D(S.X, 4), bNow ? Soft() : Hex(TEXT("C4AC7C")));
		++Pen.Layer;
		const bool bDone = !D.Rooms.ContainsByPredicate([M](int32 R) { return M->State(R) != EDHDeckRoom::Done; });
		Pen.Box(FVector2D(0, S.Y - 4), FVector2D(S.X * M->Share(Deck), 4), bDone ? Blue() : Red());
		Pen.Text(FText::AsNumber(Deck + 1), FVector2D(20, S.Y * .5 - 2), Font("Black", 15), bNow ? Sand() : Red());
		Pen.Text(bFound ? D.Name : LOCTEXT("NotFound", "Not yet found"), FVector2D(42, S.Y * .5 - 2), Font("Bold", 12), bNow ? Paper(bFound ? 1.f : .6f) : bFound ? Ink() : Ink(.45f), 0.);
		++Pen.Layer;
		double X = S.X - 18.;
		if (M->MyDeck() == Deck)
		{
			Pen.Arrow(FVector2D(X, S.Y * .5 - 2), FVector2D(0, -1), .62, bNow ? Paper() : Ink());
			X -= 26.;
		}
		if (M->GetGoal() != INDEX_NONE && M->Get().Rooms[M->GetGoal()].Deck == Deck)
		{
			Pen.Badge(ESign::Goal, FVector2D(X, S.Y * .5 - 2), 9.);
		}
		return Pen.Layer + 1;
	}
	virtual FReply OnMouseButtonDown(const FGeometry&, const FPointerEvent&) override
	{
		Sheet->ShowDeck(Deck);
		return FReply::Handled();
	}
	virtual FCursorReply OnCursorQuery(const FGeometry&, const FPointerEvent&) const override { return FCursorReply::Cursor(EMouseCursor::Hand); }

private:
	TWeakObjectPtr<UDHDeckMap> Map;
	TSharedPtr<SDHDeckSheet> Sheet;
	int32 Deck = 0;
};

/** What the colours and signs mean. */
class SDHDeckKey : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SDHDeckKey) {}
	SLATE_END_ARGS()
	void Construct(const FArguments&) { SetCanTick(false); }
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(288, 149); }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override
	{
		using namespace DHDeckInk;
		FPen Pen(Geo, Out, Layer, 1.f);
		const FSlateFontInfo F = Font("Regular", 11);
		const auto Swatch = [&](double Y, const FLinearColor* C, const FText& T)
		{
			if (C)
			{
				Pen.Box(FVector2D(0, Y - 8), FVector2D(24, 16), *C);
			}
			++Pen.Layer;
			Pen.Line({FVector2D(0, Y - 8), FVector2D(24, Y - 8), FVector2D(24, Y + 8), FVector2D(0, Y + 8), FVector2D(0, Y - 8)}, Ink(), 1.5f, C ? 0.f : 3.f);
			Pen.Text(T, FVector2D(34, Y), F, Ink(), 0.);
		};
		const FLinearColor A = Red(), B = Blue();
		Swatch(9, &A, LOCTEXT("Left", "Something is left here"));
		Swatch(33, &B, LOCTEXT("Done", "Nothing more to find"));
		Swatch(57, nullptr, LOCTEXT("Seen", "Not entered yet"));
		const auto Sign = [&](ESign S, double X, double Y, const FText& T)
		{
			Pen.Badge(S, FVector2D(X + 11, Y), 8.5);
			Pen.Text(T, FVector2D(X + 27, Y), F, Ink(), 0.);
		};
		Sign(ESign::Stairs, 0, 85, LOCTEXT("KStairs", "Stairs"));
		Sign(ESign::Lift, 98, 85, LOCTEXT("KLift", "Lift"));
		Sign(ESign::Ladder, 184, 85, LOCTEXT("KLadder", "Ladder"));
		Sign(ESign::Lock, 0, 111, LOCTEXT("KLock", "Locked"));
		Sign(ESign::Open, 98, 111, LOCTEXT("KOpen", "Opens"));
		Sign(ESign::Vent, 184, 111, LOCTEXT("KVent", "Shaft"));
		Sign(ESign::Check, 0, 137, LOCTEXT("KCheck", "Checkpoint"));
		Pen.Box(FVector2D(190.5, 132.5), FVector2D(9), Ink());
		++Pen.Layer;
		Pen.Box(FVector2D(192, 134), FVector2D(6), Sand());
		Pen.Text(LOCTEXT("KChest", "Chest"), FVector2D(211, 137), F, Ink(), 0.);
		return Pen.Layer + 1;
	}
};

void SDHDeckScreen::Construct(const FArguments& InArgs)
{
	using namespace DHDeckInk;
	Map = InArgs._Map;
	Close = InArgs._OnClose;
	const UDHDeckMap* M = Map.Get();
	if (!M || !M->IsOn())
	{
		return;
	}
	SAssignNew(Sheet, SDHDeckSheet).Map(Map);
	const auto Press = [](const FText& Label, TFunction<void()> Do, TFunction<bool()> Lit)
	{
		TSharedPtr<SButton> B;
		SAssignNew(B, SButton).ButtonStyle(Bare()).IsFocusable(false).OnClicked_Lambda([Do] { Do(); return FReply::Handled(); });
		TWeakPtr<SButton> Weak = B;
		B->SetContent(SNew(SBorder).BorderImage(Flat()).Padding(FMargin(10, 8)).HAlign(HAlign_Center).BorderBackgroundColor_Lambda([Weak, Lit] { return FSlateColor((Lit && Lit()) || (Weak.IsValid() && Weak.Pin()->IsHovered()) ? Red() : Ink()); })
			[SNew(STextBlock).Font(Font("Bold", 13)).ColorAndOpacity(Paper()).Text(Label)]);
		return B.ToSharedRef();
	};
	const auto Rule = [] { return SNew(SBox).HeightOverride(3)[SNew(SBorder).BorderImage(Flat()).BorderBackgroundColor(Ink())]; };
	TSharedRef<SVerticalBox> List = SNew(SVerticalBox);
	for (int32 L = M->Get().Decks.Num() - 1; L >= 0; --L)
	{
		List->AddSlot().AutoHeight().Padding(0, 0, 0, 4)[SNew(SDHDeckRow).Map(Map).Sheet(Sheet).Deck(L)];
	}
	const TSharedPtr<SDHDeckSheet> S = Sheet;
	const TWeakObjectPtr<UDHDeckMap> W = Map;
	// the room under the hand, or the chosen one, or hers
	const auto Shown = [S, W]() -> int32 { const UDHDeckMap* N = W.Get(); return !N || !N->IsOn() ? INDEX_NONE : S->Over != INDEX_NONE ? S->Over : S->Chosen != INDEX_NONE ? S->Chosen : N->MyRoom(); };
	const auto Head = [Shown, W]
	{
		const int32 R = Shown();
		return R == INDEX_NONE ? (W.IsValid() && W->IsOn() ? W->Where() : FText::GetEmpty()) : W->IsNamed(R) ? W->Get().Rooms[R].Name : LOCTEXT("Closed", "Behind a door");
	};
	const auto Told = [Shown, W]
	{
		const int32 R = Shown();
		if (R == INDEX_NONE)
		{
			return LOCTEXT("Here", "You are here");
		}
		const int32 N = W->LeftIn(R);
		const FText What = W->State(R) < EDHDeckRoom::Entered ? LOCTEXT("NotIn", "Not entered yet") : N ? FText::Format(LOCTEXT("Chests", "{0} {0}|plural(one=chest,other=chests) not opened"), N) : LOCTEXT("Nothing", "Nothing more to find");
		return R == W->MyRoom() ? FText::Format(LOCTEXT("HereAnd", "You are here. {0}"), What) : What;
	};
	// what one remembers it by, and what one stands before in it
	const auto More = [Shown, W]
	{
		const int32 R = Shown();
		if (R == INDEX_NONE || W->State(R) < EDHDeckRoom::Entered)
		{
			return FText::GetEmpty();
		}
		const FText Locks = W->LocksOf(R);
		return Locks.IsEmpty() ? W->Get().Rooms[R].Landmark : Locks;
	};
	ChildSlot
	[
		SNew(SOverlay)
		+ SOverlay::Slot()[SNew(SBorder).BorderImage(Flat()).BorderBackgroundColor(Ink(.62f))]
		+ SOverlay::Slot()
		[
			SNew(SScaleBox).Stretch(EStretch::UserSpecified).UserSpecifiedScale_Lambda([this] { return FMath::Max(GetCachedGeometry().GetLocalSize().Y / 900.f, .5f); })
			.HAlign(HAlign_Center).VAlign(VAlign_Center)
			[
				SNew(SBox).HeightOverride(836)
				.WidthOverride_Lambda([this] { const FVector2D G = GetCachedGeometry().GetLocalSize(); return FOptionalSize(FMath::Clamp(G.X / FMath::Max(G.Y, 1.) * 900. - 64., 900., 1640.)); })
				[
					SNew(SBorder).BorderImage(Flat()).BorderBackgroundColor(Ink()).Padding(4)
					[
						SNew(SHorizontalBox)
						+ SHorizontalBox::Slot().FillWidth(1)[Sheet.ToSharedRef()]
						+ SHorizontalBox::Slot().AutoWidth().Padding(4, 0, 0, 0)
						[
							SNew(SBorder).BorderImage(Flat()).BorderBackgroundColor(Paper()).Padding(FMargin(22, 18, 22, 16))
							[
								SNew(SBox).WidthOverride(288)
								[
									SNew(SVerticalBox)
									+ SVerticalBox::Slot().AutoHeight()[SNew(STextBlock).Font(Font("Black", 22)).ColorAndOpacity(Ink()).Text(M->GetName())]
									+ SVerticalBox::Slot().AutoHeight().Padding(0, 10, 0, 14)
									[
										SNew(SHorizontalBox)
										+ SHorizontalBox::Slot().FillWidth(1).Padding(0, 0, 6, 0)[Press(LOCTEXT("OneDeck", "Deck"), [S] { S->ShowWhole(false); }, [] { return !SDHDeckSheet::bWhole; })]
										+ SHorizontalBox::Slot().FillWidth(1.35f).Padding(0, 0, 6, 0)[Press(M->GetWhole(), [S] { S->ShowWhole(true); }, [] { return SDHDeckSheet::bWhole; })]
										+ SHorizontalBox::Slot().FillWidth(.7f)[Press(LOCTEXT("ToMe", "Me"), [S] { S->ToMe(); }, nullptr)]
									]
									+ SVerticalBox::Slot().AutoHeight()[List]
									+ SVerticalBox::Slot().AutoHeight().Padding(0, 9, 0, 0)[Rule()]
									+ SVerticalBox::Slot().AutoHeight().Padding(0, 9, 0, 0)
									[
										SNew(STextBlock).Font(Font("Bold", 12)).ColorAndOpacity(Red()).AutoWrapText(true).Text_Lambda([W] { return W.IsValid() ? W->GetGoalLine() : FText::GetEmpty(); })
										.Visibility_Lambda([W] { return W.IsValid() && !W->GetGoalLine().IsEmpty() ? EVisibility::Visible : EVisibility::Collapsed; })
									]
									+ SVerticalBox::Slot().AutoHeight().Padding(0, 7, 0, 0)[SNew(STextBlock).Font(Font("Black", 16)).ColorAndOpacity(Ink()).AutoWrapText(true).Text_Lambda(Head)]
									+ SVerticalBox::Slot().AutoHeight().Padding(0, 1, 0, 0)[SNew(STextBlock).Font(Font("Bold", 11)).ColorAndOpacity(Soft()).AutoWrapText(true).Text_Lambda(Told)]
									+ SVerticalBox::Slot().FillHeight(1).Padding(0, 2, 0, 8)[SNew(STextBlock).Font(Font("Regular", 11)).ColorAndOpacity(Soft()).AutoWrapText(true).Text_Lambda(More)]
									+ SVerticalBox::Slot().AutoHeight()[Rule()]
									+ SVerticalBox::Slot().AutoHeight().Padding(0, 9, 0, 9)[SNew(SDHDeckKey)]
									+ SVerticalBox::Slot().AutoHeight()[Press(LOCTEXT("Close", "Close"), [this] { Close.ExecuteIfBound(); }, nullptr)]
									+ SVerticalBox::Slot().AutoHeight().Padding(0, 9, 0, 0)
									[SNew(STextBlock).Font(Font("Regular", 10)).ColorAndOpacity(Soft()).AutoWrapText(true).Text_Lambda([] { return SDHDeckSheet::bWhole ? LOCTEXT("HelpAll", "Drag to turn, right button to move, wheel to zoom. Up and Down change the deck, Space shows it alone.") : LOCTEXT("HelpOne", "Drag to move, wheel to zoom. Up and Down change the deck, Space shows all of them."); })]
								]
							]
						]
					]
				]
			]
		]
	];
}

void SDHDeckScreen::Tick(const FGeometry& Geo, const double Time, const float Dt)
{
	SCompoundWidget::Tick(Geo, Time, Dt);
	const UDHDeckMap* M = Map.Get();
	if (!bClosing && (!M || !M->IsOn()))
	{
		// she has left the place, or it has left her
		bClosing = true;
		RegisterActiveTimer(0.f, FWidgetActiveTimerDelegate::CreateLambda([this](double, float) { Close.ExecuteIfBound(); return EActiveTimerReturnType::Stop; }));
	}
}

void SDHDeckScreen::Set(int32 View, int32 Deck, float Turn)
{
	if (Sheet.IsValid() && Map.IsValid() && Map->IsOn())
	{
		Sheet->ShowWhole(View != 0);
		Sheet->ShowDeck(Deck > 0 ? FMath::Min(Deck, Map->Get().Decks.Num()) - 1 : Map->MyDeck());
		Sheet->SetTurn(Turn);
	}
}

FReply SDHDeckScreen::OnKeyDown(const FGeometry&, const FKeyEvent& Event)
{
	const UDHDeckMap* M = Map.Get();
	if (!Sheet.IsValid() || !M || !M->IsOn())
	{
		return FReply::Handled();
	}
	const FKey K = Event.GetKey();
	const bool bAll = SDHDeckSheet::bWhole;
	if (K == EKeys::Up || K == EKeys::Gamepad_DPad_Up)
	{
		Sheet->ShowDeck(FMath::Min(Sheet->Deck + 1, M->Get().Decks.Num() - 1));
	}
	else if (K == EKeys::Down || K == EKeys::Gamepad_DPad_Down)
	{
		Sheet->ShowDeck(FMath::Max(Sheet->Deck - 1, 0));
	}
	else if (K == EKeys::SpaceBar || K == EKeys::Gamepad_FaceButton_Left)
	{
		Sheet->ShowWhole(!bAll);
	}
	else if (K == EKeys::Home || K == EKeys::Gamepad_FaceButton_Top)
	{
		Sheet->ToMe();
	}
	else if (K == EKeys::A || K == EKeys::D || K == EKeys::Left || K == EKeys::Right || K == EKeys::Gamepad_DPad_Left || K == EKeys::Gamepad_DPad_Right)
	{
		const double Way = K == EKeys::A || K == EKeys::Left || K == EKeys::Gamepad_DPad_Left ? 1. : -1.;
		if (bAll)
		{
			Sheet->Turn(Way * 15.);
		}
		else
		{
			Sheet->Pan(FVector2D(Way * 90., 0.));
		}
	}
	else if (K == EKeys::W || K == EKeys::S)
	{
		const double Way = K == EKeys::W ? 1. : -1.;
		if (bAll)
		{
			Sheet->Tilt(Way * 6.);
		}
		else
		{
			Sheet->Pan(FVector2D(0., Way * 90.));
		}
	}
	else if (K == EKeys::Q || K == EKeys::Gamepad_LeftShoulder)
	{
		Sheet->Zoom(.8);
	}
	else if (K == EKeys::E || K == EKeys::Gamepad_RightShoulder)
	{
		Sheet->Zoom(1.25);
	}
	return FReply::Handled();
}

#undef LOCTEXT_NAMESPACE
