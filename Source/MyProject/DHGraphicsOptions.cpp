// The table behind the settings menu: what each line is called, what it changes, and what stops it on a given computer.

#include "DHGraphicsSubsystem.h"

#include "Components/DirectionalLightComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/Engine.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/GameUserSettings.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialParameterCollection.h"
#include "Engine/GameInstance.h"
#include "Engine/GameViewportClient.h"
#include "RenderUtils.h"
#include "RHIGlobals.h"

#define LOCTEXT_NAMESPACE "DHSettings"

using FDHVar = TPair<const TCHAR*, const TCHAR*>;
/** Amounts the paint pass reads: how strongly occlusion, bounce light and reflections show in the painted picture. */
static void Paint(UDHGraphicsSubsystem& G, const TCHAR* Name, float Value)
{
	static const TCHAR* Path = TEXT("/Game/DragonsHeaven/Materials/MPC_DH_Graphics.MPC_DH_Graphics");
	UMaterialParameterCollection* C = LoadObject<UMaterialParameterCollection>(nullptr, Path, nullptr, LOAD_Quiet | LOAD_NoWarn);
	if (C && G.GetWorld())
	{
		UKismetMaterialLibrary::SetScalarParameterValue(G.GetWorld(), C, Name, Value);
	}
}

using FDHApply = TFunction<void(UDHGraphicsSubsystem&, int32)>;

/** The glow answers to two lines of the menu: its own, and the Retro OVA look, which always wants a little of it on the brightest paint. */
static void Glow(UDHGraphicsSubsystem& G)
{
	const int32 V = G.GetOption(TEXT("Bloom"));
	const bool bRetro = G.GetOption(TEXT("Retro")) == 1;
	if (APostProcessVolume* P = G.Volume())
	{
		P->Settings.bOverride_BloomIntensity = P->Settings.bOverride_BloomThreshold = true;
		P->Settings.BloomIntensity = FMath::Max(V <= 0 ? 0.f : V == 1 ? 0.30f : 0.60f, bRetro ? 0.55f : 0.f);
		P->Settings.BloomThreshold = bRetro ? 0.78f : -1.f;
	}
	G.Cvar(TEXT("r.BloomQuality"), V > 0 || bRetro ? TEXT("5") : TEXT("0"));
}

// ---------------------------------------------------------------------------------------------- what this computer can do
static FText NoReason(int32) { return FText::GetEmpty(); }

static FText RayTracingBlocked(int32 Choice)
{
	if (Choice == 0 || IsRayTracingAllowed())
	{
		return FText::GetEmpty();
	}
	return GRHISupportsRayTracing ? LOCTEXT("RTDX", "Needs the game to run on DirectX 12") : LOCTEXT("RTCard", "Needs a graphics card with ray tracing");
}

static FText LumenBlocked(int32 Choice)
{
	return Choice < 2 || DoesPlatformSupportLumenGI(GMaxRHIShaderPlatform) ? FText::GetEmpty() : LOCTEXT("LumenNo", "Lumen needs a DirectX 12 graphics card");
}

static FText VirtualShadowBlocked(int32 Choice)
{
	return Choice == 0 || DoesPlatformSupportVirtualShadowMaps(GMaxRHIShaderPlatform) ? FText::GetEmpty() : LOCTEXT("VsmNo", "Needs a DirectX 12 graphics card");
}

static FText WindowBlocked(int32)
{
	return GIsEditor ? LOCTEXT("PieWindow", "The editor sets this while testing") : FText::GetEmpty();
}

// ---------------------------------------------------------------------------------------------- ways to apply a choice
/** Each choice is a list of console variables and values. */
static FDHApply Vars(TArray<TArray<FDHVar>> Sets)
{
	return [Sets = MoveTemp(Sets)](UDHGraphicsSubsystem& G, int32 V)
	{
		for (const FDHVar& P : Sets[V])
		{
			G.Cvar(P.Key, P.Value);
		}
	};
}

/** One console variable with one value per choice. */
static FDHApply Var(const TCHAR* Name, TArray<const TCHAR*> Values)
{
	return [Name, Values = MoveTemp(Values)](UDHGraphicsSubsystem& G, int32 V) { G.Cvar(Name, Values[V]); };
}

static void EachSun(UWorld* World, TFunctionRef<void(UDirectionalLightComponent*)> Fn)
{
	for (TActorIterator<ADirectionalLight> It(World); It; ++It)
	{
		if (UDirectionalLightComponent* C = Cast<UDirectionalLightComponent>(It->GetLightComponent()))
		{
			Fn(C);
		}
	}
}

static void SetWindow(TFunctionRef<bool(UGameUserSettings*)> Change)
{
	UGameUserSettings* U = GEngine ? GEngine->GetGameUserSettings() : nullptr;
	if (U && !GIsEditor && Change(U))
	{
		U->ApplyResolutionSettings(false);
		U->SaveSettings();
	}
}

// ---------------------------------------------------------------------------------------------- the table
const TArray<FText>& UDHGraphicsSubsystem::PageNames()
{
	static const TArray<FText> P = {LOCTEXT("PgDisplay", "Display"), LOCTEXT("PgLight", "Light"), LOCTEXT("PgDetail", "Detail"), LOCTEXT("PgLens", "Effects")};
	return P;
}

const TArray<FText>& UDHGraphicsSubsystem::PresetNames()
{
	static const TArray<FText> P = {LOCTEXT("PrFast", "Fast"), LOCTEXT("PrPainted", "Painted"), LOCTEXT("PrHigh", "High"), LOCTEXT("PrMax", "Maximum")};
	return P;
}

void UDHGraphicsSubsystem::BuildOptions()
{
	auto Add = [this](const TCHAR* Key, int32 Page, FText Name, FText Hint, TArray<FText> Choices, TArray<int32> Presets, int32 Default, FDHApply Apply,
		TFunction<FText(int32)> Blocked = NoReason)
	{
		FDHOption O;
		O.Key = Key;
		O.Page = Page;
		O.Name = MoveTemp(Name);
		O.Hint = MoveTemp(Hint);
		O.Choices = MoveTemp(Choices);
		O.Presets = MoveTemp(Presets);
		O.Default = O.Value = Default;
		O.Apply = MoveTemp(Apply);
		O.Blocked = MoveTemp(Blocked);
		Options.Add(MoveTemp(O));
	};
	const FText Off = LOCTEXT("Off", "Off"), On = LOCTEXT("On", "On"), Low = LOCTEXT("Low", "Low"), Med = LOCTEXT("Med", "Medium"), High = LOCTEXT("High", "High");
	const FText VHigh = LOCTEXT("VHigh", "Very high"), Near = LOCTEXT("Near", "Near"), Mid = LOCTEXT("Mid", "Middle"), Far = LOCTEXT("Far", "Far");
	const FText Screen = LOCTEXT("ScreenSpace", "Screen space"), Lumen = INVTEXT("Lumen");
	const TArray<int32> Keep = {INDEX_NONE, INDEX_NONE, INDEX_NONE, INDEX_NONE};

	// ---- display
	Add(TEXT("Window"), 0, LOCTEXT("Window", "Window"), LOCTEXT("WindowH", "How the game sits on the screen."),
		{LOCTEXT("Windowed", "Window"), LOCTEXT("Borderless", "Borderless"), LOCTEXT("Full", "Full screen")}, Keep, 0,
		[](UDHGraphicsSubsystem&, int32 V)
		{
			static const EWindowMode::Type Modes[] = {EWindowMode::Windowed, EWindowMode::WindowedFullscreen, EWindowMode::Fullscreen};
			SetWindow([V](UGameUserSettings* U) { const bool bNew = U->GetFullscreenMode() != Modes[V]; U->SetFullscreenMode(Modes[V]); return bNew; });
		}, WindowBlocked);
	Add(TEXT("Size"), 0, LOCTEXT("Size", "Window size"), LOCTEXT("SizeH", "Used by the window and full screen modes."),
		{INVTEXT("1280 x 720"), INVTEXT("1600 x 900"), INVTEXT("1920 x 1080"), INVTEXT("2560 x 1440"), INVTEXT("3840 x 2160")}, Keep, 0,
		[](UDHGraphicsSubsystem&, int32 V)
		{
			static const FIntPoint Sizes[] = {{1280, 720}, {1600, 900}, {1920, 1080}, {2560, 1440}, {3840, 2160}};
			SetWindow([V](UGameUserSettings* U) { const bool bNew = U->GetScreenResolution() != Sizes[V]; U->SetScreenResolution(Sizes[V]); return bNew; });
		}, WindowBlocked);
	Add(TEXT("Resolution"), 0, LOCTEXT("Res", "Render resolution"),
		LOCTEXT("ResH", "The strongest speed setting. Lower values soften the ink lines. P jumps between 70% and 100%."),
		{INVTEXT("50%"), INVTEXT("60%"), INVTEXT("70%"), INVTEXT("80%"), INVTEXT("90%"), INVTEXT("100%")}, {2, 5, 5, 5}, 5,
		Var(TEXT("r.ScreenPercentage"), {TEXT("50"), TEXT("60"), TEXT("70"), TEXT("80"), TEXT("90"), TEXT("100")}));
	Add(TEXT("AntiAlias"), 0, LOCTEXT("AA", "Edge smoothing"),
		LOCTEXT("AAH", "FXAA is cheap and keeps the lines crisp. TSR is the steadiest in motion and the most expensive."),
		{Off, INVTEXT("FXAA"), INVTEXT("TAA"), INVTEXT("TSR")}, {1, 1, 1, 3}, 1, Var(TEXT("r.AntiAliasingMethod"), {TEXT("0"), TEXT("1"), TEXT("2"), TEXT("4")}));
	Add(TEXT("FrameLimit"), 0, LOCTEXT("Cap", "Frame rate limit"), LOCTEXT("CapH", "A limit keeps the computer cooler and the speed steadier."),
		{LOCTEXT("None", "None"), INVTEXT("30"), INVTEXT("45"), INVTEXT("60"), INVTEXT("120")}, Keep, 0,
		Var(TEXT("t.MaxFPS"), {TEXT("0"), TEXT("30"), TEXT("45"), TEXT("60"), TEXT("120")}));
	Add(TEXT("VSync"), 0, LOCTEXT("VSync", "Match screen refresh"), LOCTEXT("VSyncH", "Stops the picture tearing, at some cost in response."), {Off, On}, Keep, 0,
		Var(TEXT("r.VSync"), {TEXT("0"), TEXT("1")}));
	Add(TEXT("ShowRate"), 0, LOCTEXT("Rate", "Show frame rate"), LOCTEXT("RateH", "A small counter in the corner while playing."), {Off, On}, Keep, 0,
		[](UDHGraphicsSubsystem& G, int32 V) { G.SetCounterVisible(V == 1); });

	// ---- light
	Add(TEXT("RayTracing"), 1, LOCTEXT("RT", "Ray tracing"), LOCTEXT("RTH", "Traced sun shadows, and traced rays for Lumen when Lumen is on."), {Off, On}, {0, 0, 0, 1}, 0,
		Vars({{{TEXT("r.RayTracing.Enable"), TEXT("0")}, {TEXT("r.RayTracing.Shadows"), TEXT("0")}, {TEXT("r.Lumen.HardwareRayTracing"), TEXT("0")}},
			{{TEXT("r.RayTracing.Enable"), TEXT("1")}, {TEXT("r.RayTracing.Shadows"), TEXT("1")}, {TEXT("r.Lumen.HardwareRayTracing"), TEXT("1")}}}), RayTracingBlocked);
	Add(TEXT("BounceLight"), 1, LOCTEXT("GI", "Bounce light"), LOCTEXT("GIH", "Light that reflects from sand and walls into the shade."), {Off, Screen, Lumen}, {0, 0, 1, 2}, 0,
		[](UDHGraphicsSubsystem& G, int32 V)
		{
			if (APostProcessVolume* P = G.Volume())
			{
				static const EDynamicGlobalIlluminationMethod::Type M[] = {EDynamicGlobalIlluminationMethod::None, EDynamicGlobalIlluminationMethod::ScreenSpace,
					EDynamicGlobalIlluminationMethod::Lumen};
				P->Settings.bOverride_DynamicGlobalIlluminationMethod = true;
				P->Settings.DynamicGlobalIlluminationMethod = M[V];
			}
			Paint(G, TEXT("Bounce"), V ? 1.f : 0.f);
			G.Cvar(TEXT("r.DynamicGlobalIlluminationMethod"), V == 0 ? TEXT("0") : V == 1 ? TEXT("2") : TEXT("1"));
		}, LumenBlocked);
	Add(TEXT("Reflections"), 1, LOCTEXT("Refl", "Reflections"), LOCTEXT("ReflH", "Mirror images on glass, chrome and bare metal."), {Off, Screen, Lumen}, {0, 0, 1, 2}, 0,
		[](UDHGraphicsSubsystem& G, int32 V)
		{
			if (APostProcessVolume* P = G.Volume())
			{
				static const EReflectionMethod::Type M[] = {EReflectionMethod::None, EReflectionMethod::ScreenSpace, EReflectionMethod::Lumen};
				P->Settings.bOverride_ReflectionMethod = P->Settings.bOverride_ScreenSpaceReflectionIntensity = true;
				P->Settings.ReflectionMethod = M[V];
				P->Settings.ScreenSpaceReflectionIntensity = V == 1 ? 100.f : 0.f;
			}
			Paint(G, TEXT("Shine"), V ? 1.f : 0.f);
			G.Cvar(TEXT("r.ReflectionMethod"), V == 0 ? TEXT("0") : V == 1 ? TEXT("2") : TEXT("1"));
			G.Cvar(TEXT("r.SSR.Quality"), V == 1 ? TEXT("3") : TEXT("0"));
		}, LumenBlocked);
	Add(TEXT("Shadows"), 1, LOCTEXT("Shadows", "Shadow quality"), LOCTEXT("ShadowsH", "Sharpness of the sun's shadows, and how small an object still casts one."),
		{Off, Low, Med, High, VHigh}, {1, 3, 4, 4}, 3,
		Vars({{{TEXT("r.ShadowQuality"), TEXT("0")}},
			{{TEXT("r.ShadowQuality"), TEXT("2")}, {TEXT("r.Shadow.MaxCSMResolution"), TEXT("1024")}, {TEXT("r.Shadow.RadiusThreshold"), TEXT("0.04")}},
			{{TEXT("r.ShadowQuality"), TEXT("3")}, {TEXT("r.Shadow.MaxCSMResolution"), TEXT("1536")}, {TEXT("r.Shadow.RadiusThreshold"), TEXT("0.02")}},
			{{TEXT("r.ShadowQuality"), TEXT("5")}, {TEXT("r.Shadow.MaxCSMResolution"), TEXT("2048")}, {TEXT("r.Shadow.RadiusThreshold"), TEXT("0.01")}},
			{{TEXT("r.ShadowQuality"), TEXT("5")}, {TEXT("r.Shadow.MaxCSMResolution"), TEXT("4096")}, {TEXT("r.Shadow.RadiusThreshold"), TEXT("0.005")}}}));
	Add(TEXT("ShadowDistance"), 1, LOCTEXT("ShDist", "Shadow distance"), LOCTEXT("ShDistH", "How far away cliffs and ruins still cast shadows."), {Near, Mid, Far}, {0, 2, 2, 2}, 2,
		Var(TEXT("r.Shadow.DistanceScale"), {TEXT("0.35"), TEXT("0.65"), TEXT("1")}));
	Add(TEXT("VirtualShadows"), 1, LOCTEXT("VSM", "Virtual shadow maps"), LOCTEXT("VSMH", "Very fine shadow edges at every distance."), {Off, On}, {0, 0, 0, 1}, 0,
		Var(TEXT("r.Shadow.Virtual.Enable"), {TEXT("0"), TEXT("1")}), VirtualShadowBlocked);
	Add(TEXT("ContactShadows"), 1, LOCTEXT("Contact", "Contact shadows"), LOCTEXT("ContactH", "Small shadows where feet, rocks and plates touch."), {Off, On}, {0, 0, 1, 1}, 0,
		[](UDHGraphicsSubsystem& G, int32 V)
		{
			EachSun(G.GetWorld(), [V](UDirectionalLightComponent* C) { C->ContactShadowLength = V ? 0.04f : 0.f; C->MarkRenderStateDirty(); });
		});
	Add(TEXT("Occlusion"), 1, LOCTEXT("AO", "Corner shading"), LOCTEXT("AOH", "Ambient occlusion: shadow paint gathers in creases and between plates."), {Off, Low, High}, {0, 0, 1, 2}, 0,
		[](UDHGraphicsSubsystem& G, int32 V)
		{
			Paint(G, TEXT("Crease"), float(V));
		});

	// ---- detail
	Add(TEXT("Filtering"), 2, LOCTEXT("Filter", "Texture filtering"), LOCTEXT("FilterH", "Keeps ground paint sharp at shallow angles."),
		{INVTEXT("1x"), INVTEXT("2x"), INVTEXT("4x"), INVTEXT("8x"), INVTEXT("16x")}, {0, 1, 3, 4}, 1,
		Var(TEXT("r.MaxAnisotropy"), {TEXT("1"), TEXT("2"), TEXT("4"), TEXT("8"), TEXT("16")}));
	Add(TEXT("Textures"), 2, LOCTEXT("Tex", "Texture size"), LOCTEXT("TexH", "Lower this when the game stutters while loading."), {Low, Med, High}, {1, 2, 2, 2}, 2,
		Var(TEXT("r.Streaming.MipBias"), {TEXT("2"), TEXT("1"), TEXT("0")}));
	// ---- effects
	Add(TEXT("Retro"), 3, LOCTEXT("Retro", "Retro OVA"),
		LOCTEXT("RetroH", "The picture of a painted 1980s film cel: paper grain, light bleeding from the brightest paint, machines shaded in flat bands with chipped edges."),
		{Off, On}, Keep, 0,
		[](UDHGraphicsSubsystem& G, int32 V)
		{
			Paint(G, TEXT("Retro"), float(V));
			Glow(G);
		});
	Add(TEXT("Sand"), 3, LOCTEXT("Sand", "Sand and dust"), LOCTEXT("SandH", "Blowing sand, spindrift and the dust thrown up by footsteps."), {Off, On}, {1, 1, 1, 1}, 1,
		[](UDHGraphicsSubsystem& G, int32 V)
		{
			if (UGameViewportClient* C = G.GetGameInstance()->GetGameViewportClient())
			{
				C->EngineShowFlags.SetNiagara(V == 1);
			}
		});
	Add(TEXT("Bloom"), 3, LOCTEXT("Bloom", "Glow"), LOCTEXT("BloomH", "Light spills softly from lamps, muzzle flashes and the sun."), {Off, Low, High}, {0, 0, 1, 2}, 0,
		[](UDHGraphicsSubsystem& G, int32)
		{
			Glow(G);
		});
	Add(TEXT("MotionBlur"), 3, LOCTEXT("Blur", "Motion blur"), LOCTEXT("BlurH", "Smears fast movement. Off keeps the hand-drawn look."), {Off, Low, High}, {0, 0, 0, 1}, 0,
		[](UDHGraphicsSubsystem& G, int32 V)
		{
			if (APostProcessVolume* P = G.Volume())
			{
				P->Settings.bOverride_MotionBlurAmount = P->Settings.bOverride_MotionBlurMax = true;
				P->Settings.MotionBlurAmount = V == 0 ? 0.f : V == 1 ? 0.25f : 0.5f;
				P->Settings.MotionBlurMax = 4.f;
			}
			G.Cvar(TEXT("r.MotionBlurQuality"), V == 0 ? TEXT("0") : V == 1 ? TEXT("2") : TEXT("4"));
		});
}

#undef LOCTEXT_NAMESPACE
