#include "DHShipLight.h"

#include "Components/DirectionalLightComponent.h"
#include "Components/PrimitiveComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DHGraphicsSubsystem.h"
#include "DHShipPlan.h"
#include "Dom/JsonObject.h"
#include "Engine/DirectionalLight.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Actor.h"
#include "GameFramework/Character.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/UObjectIterator.h"

namespace DHShipLightWay
{
	/** How light a floor gets from one unit so far above and so far beside it: the falloff of the engine, thrown back by white. */
	static double Floor(double High, double Beside, double Reach, double Fall)
	{
		const double Far = FMath::Sqrt(High * High + Beside * Beside), Q = 1. - FMath::Square(Far / Reach);
		return Q > 0. ? FMath::Pow(Q, Fall) * High / Far / UE_DOUBLE_PI : 0.;
	}
	constexpr double SunFall = 0.2, LampFall = 1.6;
	static double LampReach(double High) { return FMath::Clamp(High * 3.4, 1100., 3200.); }
}

void UDHShipLight::ReadLooks(const FJsonObject& Whole)
{
	const auto Over = [](const FJsonObject& O, FLook& L)
	{
		const auto Num = [&O](const TCHAR* Name, float& To) { double V = To; O.TryGetNumberField(Name, V); To = float(V); };
		const auto Hue = [&O](const TCHAR* Name, FLinearColor& To)
		{
			const TArray<TSharedPtr<FJsonValue>>* T = nullptr;
			if (O.TryGetArrayField(Name, T) && T->Num() > 2)
			{
				To = FLinearColor((*T)[0]->AsNumber(), (*T)[1]->AsNumber(), (*T)[2]->AsNumber());
			}
		};
		Num(TEXT("shade"), L.Shade);
		Num(TEXT("shade_night"), L.ShadeNight);
		Hue(TEXT("shade_hue"), L.Dusk);
		Hue(TEXT("shade_night_hue"), L.DuskNight);
		Hue(TEXT("tint"), L.Tint);
		Num(TEXT("sun_share"), L.Sun);
		Num(TEXT("sun_wide"), L.SunWide);
		Num(TEXT("bars"), L.Bars);
		Num(TEXT("soft"), L.Soft);
		Num(TEXT("shut"), L.Shut);
		Num(TEXT("shut_many"), L.ShutMany);
		Num(TEXT("focus_far"), L.FocusFar);
		Num(TEXT("focus_fade"), L.FocusFade);
		Num(TEXT("shaft"), L.Shaft);
		Num(TEXT("haze"), L.Haze);
		Num(TEXT("motes"), L.Motes);
		Hue(TEXT("sun_tint"), L.SunTint);
		Hue(TEXT("haze_tint"), L.HazeTint);
		Num(TEXT("lamp_share"), L.Lamp);
		Num(TEXT("lamp_day"), L.LampDay);
		Num(TEXT("lamp_inner"), L.LampInner);
		Num(TEXT("lamp_outer"), L.LampOuter);
		Num(TEXT("rich"), L.Rich);
		Num(TEXT("ochre"), L.Ochre);
		Num(TEXT("vary"), L.Vary);
		Num(TEXT("floor_much"), L.FloorMuch);
		Hue(TEXT("floor"), L.Floor);
		const TArray<TSharedPtr<FJsonValue>>* At = nullptr;
		if (O.TryGetArrayField(TEXT("focus"), At) && At->Num() > 1)
		{
			L.Focus = FVector2D((*At)[0]->AsNumber(), (*At)[1]->AsNumber()) * 100.;
		}
	};
	FLook Any;
	Over(Whole, Any);
	const TSharedPtr<FJsonObject>* Q = nullptr;
	if (Whole.TryGetObjectField(TEXT("keys"), Q))
	{
		Over(**Q, Any);
	}
	Looks = {Any};
	LookAt.Reset();
	const TSharedPtr<FJsonObject>* All = nullptr;
	if (!Whole.TryGetObjectField(TEXT("looks"), All))
	{
		return;
	}
	for (const FDHShipRoom& R : FDHShipPlan::Get().Rooms)
	{
		FLook L = Any;
		bool bOwn = false;
		for (const FName N : {R.Zone, R.Id})
		{
			const TSharedPtr<FJsonObject>* One = nullptr;
			if ((*All)->TryGetObjectField(N.ToString(), One))
			{
				Over(**One, L);
				bOwn = true;
			}
		}
		if (bOwn)
		{
			LookAt.Add(R.Id, Looks.Add(L));
		}
	}
}

void UDHShipLight::Read(const FJsonObject& Whole, const TArray<FLamp>& Lamps, bool bPanes)
{
	for (FKey& K : Keys)
	{
		if (K.Body != INDEX_NONE)
		{
			Lights[K.Body]->SetVisibility(false);
			Ups[K.Body]->SetVisibility(false);
			Shafts[K.Body]->SetVisibility(false);
			Idle.Add(K.Body);
		}
	}
	Keys.Reset();
	Fills.Init(1.f, Lamps.Num());
	ReadLooks(Whole);
	const TSharedPtr<FJsonObject>* Q = nullptr;
	if (!Whole.TryGetObjectField(TEXT("keys"), Q))
	{
		return;
	}
	const FJsonObject& O = **Q;
	const auto Num = [&O](const TCHAR* Name, float& To) { double V = To; O.TryGetNumberField(Name, V); To = float(V); };
	const auto Hue = [&O](const TCHAR* Name, FLinearColor& To)
	{
		const TArray<TSharedPtr<FJsonValue>>* T = nullptr;
		if (O.TryGetArrayField(Name, T) && T->Num() > 2)
		{
			To = FLinearColor((*T)[0]->AsNumber(), (*T)[1]->AsNumber(), (*T)[2]->AsNumber());
		}
	};
	Num(TEXT("sun"), SunLevel);
	Num(TEXT("sun_fill"), SunFill);
	Num(TEXT("slant"), Slant);
	Num(TEXT("slant_least"), SlantLeast);
	Num(TEXT("slant_most"), SlantMost);
	Num(TEXT("sun_far"), SunFar);
	Num(TEXT("edge"), Edge);
	Num(TEXT("pane_long"), PaneLong);
	Num(TEXT("pane_wide"), PaneWide);
	Num(TEXT("moon"), Moon);
	Num(TEXT("step"), Step);
	Num(TEXT("bar_wide"), BarWide);
	Num(TEXT("roof"), Roof);
	Num(TEXT("roof_lamp"), RoofLamp);
	Num(TEXT("roof_far"), RoofFar);
	Num(TEXT("bounce"), Bounce);
	Num(TEXT("lamp"), LampLevel);
	Num(TEXT("lamp_fill"), LampFill);
	Num(TEXT("lamp_fill_night"), LampFillNight);
	Num(TEXT("lamp_size"), LampSize);
	Hue(TEXT("moon_tint"), MoonTint);
	O.TryGetNumberField(TEXT("most"), Most);
	O.TryGetNumberField(TEXT("most_sun"), MostSun);
	O.TryGetNumberField(TEXT("most_roof"), MostRoof);
	O.TryGetNumberField(TEXT("most_lamps"), MostLamps);
	O.TryGetBoolField(TEXT("follow"), bFollow);
	O.TryGetBoolField(TEXT("throw"), bThrow);
	const TArray<TSharedPtr<FJsonValue>>* W = nullptr;
	if (O.TryGetArrayField(TEXT("way"), W) && W->Num() > 1)
	{
		Asked = Way = FVector2D((*W)[0]->AsNumber(), (*W)[1]->AsNumber()).GetSafeNormal();
	}
	Vaults.Reset();
	TArray<FString> Names;
	if (bPanes && O.TryGetStringArrayField(TEXT("vaults"), Names))
	{
		for (const FString& N : Names)
		{
			Vaults.Add(FName(*N));
		}
	}
	const FDHShipPlan& Plan = FDHShipPlan::Get();
	for (const FDHShipRoom& R : Plan.Rooms)
	{
		if (!Vaults.Contains(R.Id))
		{
			continue;
		}
		// one sun for the room, and a light upwards for every second bay or so: panes the sun stands on are bright
		const FVector Size = R.Box.GetSize(), Mid = R.Box.GetCenter();
		const bool bAlongX = Size.X >= Size.Y;
		const double Long = bAlongX ? Size.X : Size.Y;
		const int32 N = FMath::Max(1, FMath::RoundToInt32(Long / Step));
		for (int32 I = -1; I < N; ++I)
		{
			FKey& K = Keys.AddDefaulted_GetRef();
			const double T = I < 0 ? 0. : Long * ((I + 0.5) / N - 0.5);
			K.Mid = FVector(Mid.X + (bAlongX ? T : 0.), Mid.Y + (bAlongX ? 0. : T), R.Box.Max.Z);
			K.Room = R.Box;
			K.Area = R.Id;
			K.Look = LookAt.FindRef(R.Id);
			K.bRoof = I >= 0;
			K.Up = K.bRoof ? Roof / FMath::Max(DHShipLightWay::Floor(RoofFar, RoofFar, RoofFar * 5., DHShipLightWay::LampFall), 0.01) : 0.f;
			Turn(K);
		}
	}
	for (int32 I = 0; I < Lamps.Num(); ++I)
	{
		const FLamp& L = Lamps[I];
		const FDHShipRoom* R = Plan.Rooms.FindByPredicate([&L](const FDHShipRoom& Q_) { return Q_.Id == L.Area; });
		const FBox Room = L.Room.IsValid ? L.Room : R ? R->Box : FBox(ForceInit);
		if (!Room.IsValid || L.At.Z < Room.Min.Z + 180.)
		{
			continue;		// the stair houses keep the light they have
		}
		FKey& K = Keys.AddDefaulted_GetRef();
		K.Lamp = I;
		K.Area = L.Area;
		K.Look = LookAt.FindRef(L.Area);
		K.Room = Room;
		K.At = L.At;
		K.To = FVector(L.At.X, L.At.Y, Room.Min.Z);
		K.Tint = L.Tint;
		const double High = L.At.Z - Room.Min.Z;
		K.Power = FMath::Min(LampLevel * Looks[K.Look].Lamp * L.Level / FMath::Max(DHShipLightWay::Floor(High, High * 0.7, DHShipLightWay::LampReach(High), DHShipLightWay::LampFall), 0.03), 12.);
		K.Up = RoofLamp * Looks[K.Look].Lamp * L.Level / FMath::Max(DHShipLightWay::Floor(RoofFar, RoofFar, RoofFar * 5., DHShipLightWay::LampFall), 0.01);
	}
}

/** As far as the last corner of the room, and on. */
double UDHShipLight::SunReach(const FKey& K)
{
	double Far = 1.;
	for (int32 C = 0; C < 8; ++C)
	{
		Far = FMath::Max(Far, FVector::Dist(K.At, FVector(C & 1 ? K.Room.Max.X : K.Room.Min.X, C & 2 ? K.Room.Max.Y : K.Room.Min.Y, C & 4 ? K.Room.Max.Z : K.Room.Min.Z)));
	}
	return Far * 1.6;
}

/** The sun of one room: far out along its rays, aimed at the middle of the room. */
void UDHShipLight::Turn(FKey& K) const
{
	if (K.bRoof)
	{
		K.At = K.To = K.Mid;
		return;
	}
	const FVector Ray = FVector(Way * Slant, -1.).GetSafeNormal();
	K.To = K.Room.GetCenter();
	const double Away = SunFar + K.Room.GetExtent().Size() * 0.5;
	K.At = K.To - Ray * Away;
	const double Reach = SunReach(K);
	K.Power = SunLevel * Looks[K.Look].Sun * UE_DOUBLE_PI / (-Ray.Z * FMath::Pow(1. - FMath::Square(Away / Reach), DHShipLightWay::SunFall));
}

int32 UDHShipLight::Take()
{
	if (Idle.Num())
	{
		return Idle.Pop();
	}
	USceneComponent* Root = GetOwner()->GetRootComponent();
	const auto Make = [this, Root](bool bShadows)
	{
		USpotLightComponent* L = NewObject<USpotLightComponent>(GetOwner());
		L->SetMobility(EComponentMobility::Movable);
		L->SetupAttachment(Root);
		L->SetIntensityUnits(ELightUnits::Unitless);
		L->bUseInverseSquaredFalloff = false;
		L->LightFunctionScale = FVector::OneVector;		// M_DH_ShipSun counts in centimetres
		L->SetCastShadows(bShadows);
		// from the shadow maps, not from rays: many small lights cost little there
		L->CastRaytracedShadow = ECastRayTracedShadow::Disabled;
		L->SetIntensity(0.f);
		L->SetVisibility(false);
		L->RegisterComponent();
		return L;
	};
	USpotLightComponent* L = Make(true);
	Ups.Add(Make(false));
	UStaticMeshComponent* S = NewObject<UStaticMeshComponent>(GetOwner());
	S->SetMobility(EComponentMobility::Movable);
	S->SetupAttachment(Root);
	S->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")));
	S->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	S->SetCanEverAffectNavigation(false);
	S->SetGenerateOverlapEvents(false);
	S->SetCastShadow(false);
	S->SetVisibleInRayTracing(false);
	S->bReceivesDecals = false;
	UMaterialInstanceDynamic* Air = nullptr;
	if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/DragonsHeaven/Ship/Materials/M_DH_ShipShaft.M_DH_ShipShaft"), nullptr, LOAD_NoWarn | LOAD_Quiet))
	{
		Air = UMaterialInstanceDynamic::Create(M, this);
		S->SetMaterial(0, Air);
	}
	S->SetVisibility(false);
	S->RegisterComponent();
	Shafts.Add(S);
	Airs.Add(Air);
	UMaterialInterface* Sun = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/DragonsHeaven/Ship/Materials/M_DH_ShipSun.M_DH_ShipSun"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	Grids.Add(Sun ? UMaterialInstanceDynamic::Create(Sun, this) : nullptr);
	return Lights.Add(L);
}

void UDHShipLight::Place(const FKey& K)
{
	USpotLightComponent* L = Lights[K.Body];
	const FLook& Look = Looks[K.Look];
	const bool bSun = K.Lamp == INDEX_NONE;
	const FVector Down = K.bRoof ? FVector::DownVector : K.To - K.At;
	const FRotator Turned = FRotationMatrix::MakeFromX(Down).Rotator();
	const double High = -Down.Z;
	L->SetRelativeLocationAndRotation(K.At, Turned);
	L->LightFalloffExponent = bSun ? DHShipLightWay::SunFall : DHShipLightWay::LampFall;
	if (bSun)
	{
		// as narrow as the room allows, and as far as its last corner
		const FVector Ray = Down.GetSafeNormal();
		double Wide = 1.;
		for (int32 C = 0; C < 8; ++C)
		{
			const FVector To = FVector(C & 1 ? K.Room.Max.X : K.Room.Min.X, C & 2 ? K.Room.Max.Y : K.Room.Min.Y, C & 4 ? K.Room.Max.Z : K.Room.Min.Z) - K.At;
			Wide = FMath::Max(Wide, FMath::RadiansToDegrees(FMath::Acos(To.GetSafeNormal() | Ray)));
		}
		L->SetInnerConeAngle(Wide + 1.);
		L->SetOuterConeAngle(Wide + 2.);
		L->SetAttenuationRadius(SunReach(K));
		L->SetSourceRadius(Down.Size() * Look.SunWide);
	}
	else
	{
		L->SetInnerConeAngle(Look.LampInner);
		L->SetOuterConeAngle(Look.LampOuter);
		L->SetAttenuationRadius(DHShipLightWay::LampReach(High));
		L->SetSourceRadius(LampSize);
	}
	UMaterialInstanceDynamic* Grid = bSun && !K.bRoof ? Grids[K.Body].Get() : nullptr;
	// the panes, for the light on things and for the light in the air
	const auto Panes = [this, &K, &Look](UMaterialInstanceDynamic* M)
	{
		const FVector Size = K.Room.GetSize(), Mid = K.Room.GetCenter();
		const FVector2D At = Look.Focus.IsZero() ? FVector2D::ZeroVector : Look.Focus - FVector2D(Mid);
		M->SetVectorParameterValue(TEXT("Cell"), Size.X >= Size.Y ? FLinearColor(PaneLong, PaneWide, 0.f, 0.f) : FLinearColor(PaneWide, PaneLong, 0.f, 0.f));
		M->SetVectorParameterValue(TEXT("Shut"), FLinearColor(Look.Shut, Look.ShutMany, FMath::Frac(Mid.X * 0.0137), FMath::Frac(Mid.Y * 0.0171)));
		M->SetVectorParameterValue(TEXT("Focus"), FLinearColor(At.X, At.Y, FMath::Max(Look.FocusFar, 1.f), Look.FocusFade));
	};
	if (Grid)
	{
		const FVector Foot(K.Room.GetCenter().X, K.Room.GetCenter().Y, K.Room.Min.Z), Half(K.Room.GetExtent().X, K.Room.GetExtent().Y, K.Room.GetSize().Z);
		const FRotationMatrix M(Turned);
		const auto Give = [Grid](const TCHAR* Name, const FVector& V) { Grid->SetVectorParameterValue(Name, FLinearColor(V.X, V.Y, V.Z, 0.)); };
		Give(TEXT("At"), K.At - Foot);
		Give(TEXT("Dir"), M.GetScaledAxis(EAxis::X));
		Give(TEXT("Right"), M.GetScaledAxis(EAxis::Y));
		Give(TEXT("Up"), M.GetScaledAxis(EAxis::Z));
		Give(TEXT("Half"), Half);
		Panes(Grid);
		Grid->SetScalarParameterValue(TEXT("Bars"), Look.Bars);
		Grid->SetScalarParameterValue(TEXT("Wide"), BarWide);
		Grid->SetScalarParameterValue(TEXT("Edge"), Edge);
		Grid->SetScalarParameterValue(TEXT("Soft"), Look.Soft);
	}
	L->SetLightFunctionMaterial(Grid);
	L->SetIndirectLightingIntensity(Bounce);
	L->SetAffectGlobalIllumination(bThrow);
	L->MarkRenderStateDirty();
	USpotLightComponent* U = Ups[K.Body];
	const double Top = K.Room.Max.Z - RoofFar;
	U->SetRelativeLocationAndRotation(bSun ? FVector(K.Mid.X, K.Mid.Y, Top) : FVector(K.At.X, K.At.Y, FMath::Min(Top, K.At.Z)), FRotator(90., 0., 0.));
	U->LightFalloffExponent = DHShipLightWay::LampFall;
	U->SetAttenuationRadius(RoofFar * 5.f);
	U->SetInnerConeAngle(50.f);
	U->SetOuterConeAngle(80.f);
	U->SetAffectGlobalIllumination(false);
	U->MarkRenderStateDirty();
	if (Grid)
	{
		// the air of the whole room: the material draws the rays in it
		Shafts[K.Body]->SetRelativeLocationAndRotation(K.Room.GetCenter(), FRotator::ZeroRotator);
		Shafts[K.Body]->SetRelativeScale3D(K.Room.GetSize() / 100.);
		if (UMaterialInstanceDynamic* Air = Airs[K.Body])
		{
			const FVector Half = K.Room.GetExtent(), Ray = Down.GetSafeNormal();
			Air->SetVectorParameterValue(TEXT("Half"), FLinearColor(Half.X, Half.Y, Half.Z, 0.));
			Air->SetVectorParameterValue(TEXT("Dir"), FLinearColor(Ray.X, Ray.Y, Ray.Z, 0.));
			Air->SetScalarParameterValue(TEXT("Edge"), Edge);
			Panes(Air);
		}
	}
}

void UDHShipLight::Clear(const TArray<int32>& Suns, const TArray<FName>& InSight)
{
	// other rooms stand in the way once the sun has gone on by three degrees, and a room that comes in sight must throw its shadow again
	const FVector Ray = FVector(Way * Slant, -1.).GetSafeNormal();
	const TSet<FName> Seen(InSight), Before(ClearedSight);
	const bool bAll = Suns != Cleared || (Suns.Num() && ((Ray | ClearedRay) < 0.9986 || Seen.Num() != Before.Num() || Seen.Difference(Before).Num()));
	Cleared = Suns;
	if (bAll)
	{
		ClearedRay = Ray;
		ClearedSight = InSight;
	}
	SinceClear = 0.f;
	TSet<TWeakObjectPtr<UPrimitiveComponent>> Now;
	const FTransform Ship = GetOwner()->GetActorTransform();
	const FDHShipRoom* Own = FDHShipPlan::Get().Rooms.FindByPredicate([&InSight](const FDHShipRoom& R) { return InSight.Num() && R.Id == InSight[0]; });
	const auto Look = [&](UPrimitiveComponent* C)
	{
		if (!C->IsRegistered() || !C->IsVisible() || !(C->CastShadow || Off.Contains(C)))
		{
			return;
		}
		const FBox Box = C->Bounds.GetBox().InverseTransformBy(Ship);
		if (Own && Own->Box.IsInsideOrOn(Box.GetCenter()))
		{
			return;
		}
		for (const int32 I : Suns)
		{
			// what stands between the panes and the sun; of what reaches down beside the room only the hull and rooms nobody looks into
			const FKey& K = Keys[I];
			const double Ceiling = K.Room.Max.Z;
			if (Box.Max.Z < Ceiling + 60. || Box.Min.Z > K.At.Z)
			{
				continue;
			}
			if (Box.Min.Z < Ceiling - 60.)
			{
				const UStaticMeshComponent* Mesh = Cast<UStaticMeshComponent>(C);
				if (!Mesh || !Mesh->GetStaticMesh() || InSight.Contains(FName(*Mesh->GetStaticMesh()->GetName().Replace(TEXT("SM_DH_S_"), TEXT("")))))
				{
					continue;
				}
			}
			const FVector2D Back = FVector2D(K.At - K.To) * FMath::Clamp((Box.Max.Z - Ceiling) / FMath::Max(K.At.Z - Ceiling, 1.), 0., 1.);
			const FBox2D Over(FVector2D(K.Room.Min) + FVector2D(FMath::Min(Back.X, 0.), FMath::Min(Back.Y, 0.)), FVector2D(K.Room.Max) + FVector2D(FMath::Max(Back.X, 0.), FMath::Max(Back.Y, 0.)));
			if (Over.Intersect(FBox2D(FVector2D(Box.Min), FVector2D(Box.Max))))
			{
				Now.Add(C);
				return;
			}
		}
	};
	if (bAll)
	{
		for (TObjectIterator<UPrimitiveComponent> It; It && Suns.Num(); ++It)
		{
			if (It->GetWorld() == GetWorld())
			{
				Look(*It);
			}
		}
	}
	else
	{
		// what stands fast stays as it was found; people come and go up there, and pieces of the ship are loaded late
		for (const TWeakObjectPtr<UPrimitiveComponent>& W : Off)
		{
			if (W.IsValid() && !Cast<ACharacter>(W->GetOwner()))
			{
				Now.Add(W);
			}
		}
		for (TActorIterator<ACharacter> It(GetWorld()); It; ++It)
		{
			It->ForEachComponent<UPrimitiveComponent>(false, Look);
		}
		GetOwner()->ForEachComponent<UPrimitiveComponent>(false, Look);
	}
	for (const TWeakObjectPtr<UPrimitiveComponent>& W : Off)
	{
		if (UPrimitiveComponent* C = W.Get(); C && !Now.Contains(W))
		{
			C->SetCastShadow(true);
		}
	}
	for (const TWeakObjectPtr<UPrimitiveComponent>& W : Now)
	{
		if (!Off.Contains(W))
		{
			W->SetCastShadow(false);
		}
	}
	Off = MoveTemp(Now);
}

void UDHShipLight::Burn(const TArray<FName>& InSight, const FVector& Eye, float DeltaTime, bool bLeap, float Night, float Gain, const TArray<FName>& Windows, float Window)
{
	if (Keys.IsEmpty())
	{
		return;
	}
	const UDHGraphicsSubsystem* G = UGameInstance::GetSubsystem<UDHGraphicsSubsystem>(GetWorld()->GetGameInstance());
	const int32 Quality = G ? FMath::Clamp(G->GetOption(TEXT("Shadows")), 0, 3) : 2;
	static const int32 Less[] = {100, 2, 1, 0};
	const int32 Shadows = FMath::Max(Most - Less[Quality], 0), Lamps = Quality > 0 ? MostLamps : 0, Suns = Quality > 0 ? MostSun : 0;
	// the light that falls through the panes comes from where the sun stands, seen from the ship
	bool bTurned = false;
	if (bFollow && InSight.Num() && Vaults.Num())
	{
		for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It)
		{
			const FVector D = GetOwner()->GetActorTransform().InverseTransformVectorNoScale(It->GetLightComponent()->GetForwardVector());
			// low as it may stand, it still reaches the floor
			const float High = FMath::Clamp(float(FVector2D(D).Size() / FMath::Max(-D.Z, 0.01)), SlantLeast, SlantMost);
			if (const FVector2D To = FVector2D(D).GetSafeNormal(); !To.IsZero() && ((To | Way) < 0.9994 || FMath::Abs(High - Slant) > 0.03f))		// two degrees
			{
				Way = To;
				Slant = High;
				bTurned = true;
			}
			break;
		}
	}
	TArray<TPair<double, int32>, TInlineAllocator<64>> Want[3];
	for (int32 I = 0; I < Keys.Num(); ++I)
	{
		FKey& K = Keys[I];
		const bool bSun = K.Lamp == INDEX_NONE;
		if (bTurned && bSun)
		{
			Turn(K);
			if (K.Body != INDEX_NONE)
			{
				Place(K);
			}
		}
		const int32 Rank = InSight.Find(K.Area);
		if (Rank == INDEX_NONE || (bSun ? FMath::Lerp(1.f, Moon, Night) : Vaults.Contains(K.Area) ? FMath::Max(Night, Looks[K.Look].LampDay) : 1.f) < 0.05f)
		{
			continue;
		}
		if (const double D = FVector::Dist(bSun ? K.Mid : K.At, Eye); D < 5000.)
		{
			Want[K.bRoof ? 2 : bSun].Emplace(D + Rank * 900. - (K.bShadow ? 150. : 0.), I);
		}
	}
	TBitArray<> Burns(false, Keys.Num());
	const int32 Many[] = {Lamps, Suns, Quality > 0 ? MostRoof : 0};
	for (int32 S = 0; S < 3; ++S)
	{
		Want[S].Sort([](const TPair<double, int32>& A, const TPair<double, int32>& B) { return A.Key < B.Key; });
		for (int32 I = 0; I < FMath::Min(Want[S].Num(), Many[S]); ++I)
		{
			Burns[Want[S][I].Value] = true;
		}
		Want[S].SetNum(FMath::Min(Want[S].Num(), Many[S]));
	}
	// The hull must go on throwing its shadow while a room with a window is in sight, or the real sun would come in from all sides: as long as that is so,
	// the sun of the vaults shines without shadows
	const bool bHull = InSight.ContainsByPredicate([&Windows](FName A) { return Windows.Contains(A); });
	TArray<int32> Shining;
	for (const TPair<double, int32>& W : Want[1])
	{
		if (!bHull && Shadows > 0)
		{
			Shining.Add(W.Value);
		}
	}
	Shining.Sort();		// the same rooms in another order are the same rooms
	SinceClear += DeltaTime;
	if (Shining != Cleared || (Shining.Num() && SinceClear > 1.f))		// people walk about up there
	{
		Clear(Shining, InSight);
	}
	// every one in sight burns, so that no part of a large room lies dark; a shadow is only seen near by
	for (TPair<double, int32>& W : Want[1])
	{
		W.Key -= Night < 0.5f ? 100000. : 0.;		// by day the sun comes first, however near a lamp hangs
	}
	Want[0].Append(Want[1]);		// lights on the ceiling have none
	Want[0].Sort([](const TPair<double, int32>& A, const TPair<double, int32>& B) { return A.Key < B.Key; });
	TBitArray<> Throws(false, Keys.Num());
	for (int32 I = 0, Left = Shadows; I < Want[0].Num() && Left > 0; ++I)
	{
		const FKey& K = Keys[Want[0][I].Value];
		if (!K.bRoof && !(bHull && K.Lamp == INDEX_NONE))
		{
			Throws[Want[0][I].Value] = true;
			--Left;
		}
	}
	const float Rate = bLeap ? 1.f : DeltaTime / 0.5f;
	for (int32 I = 0; I < Keys.Num(); ++I)
	{
		FKey& K = Keys[I];
		const bool bSun = K.Lamp == INDEX_NONE, bVault = Vaults.Contains(K.Area);
		const float Day = !bSun && Windows.Contains(K.Area) ? FMath::Lerp(Window, 1.f, Night) : 1.f;
		if (Burns[I] || K.Body != INDEX_NONE)
		{
			K.On = FMath::Clamp(K.On + (Burns[I] ? Rate : -Rate), 0.f, 1.f);
			if (K.Body == INDEX_NONE)
			{
				K.Body = Take();
				Place(K);
				Lights[K.Body]->SetVisibility(!K.bRoof);
				Ups[K.Body]->SetVisibility(K.Up > 0.f);
			}
			const float Ease = K.On * K.On * (3.f - 2.f * K.On);
			USpotLightComponent* L = Lights[K.Body];
			K.bShadow = Throws[I];
			if (bool(L->CastShadows) != K.bShadow)
			{
				L->SetCastShadows(K.bShadow);
			}
			const float Share = Ease * (bSun ? FMath::Lerp(1.f, Moon, Night) : bVault ? FMath::Lerp(Looks[K.Look].LampDay, Gain, Night) : Gain * Day), Is = K.bRoof ? 0.f : Share * K.Power;
			if (FMath::Abs(L->Intensity - Is) > 0.004f)
			{
				L->SetIntensity(Is);
			}
			if (FMath::Abs(Ups[K.Body]->Intensity - Share * K.Up) > 0.004f)
			{
				Ups[K.Body]->SetIntensity(Share * K.Up);
			}
			L->SetLightColor(bSun ? FMath::Lerp(Looks[K.Look].SunTint, MoonTint, Night) : K.Tint);
			Ups[K.Body]->SetLightColor(L->GetLightColor());
			const FLook& Look = Looks[K.Look];
			const float Dim = 1.f - 0.8f * Night, Air = bSun && !K.bRoof && Airs[K.Body] ? Ease * Dim : 0.f;
			const bool bAir = Air * FMath::Max3(Look.Shaft, Look.Haze, Look.Motes) > 0.003f;
			if (Shafts[K.Body]->IsVisible() != bAir)
			{
				Shafts[K.Body]->SetVisibility(bAir);
			}
			if (bAir)
			{
				Airs[K.Body]->SetScalarParameterValue(TEXT("Strength"), Air * Look.Shaft);
				Airs[K.Body]->SetScalarParameterValue(TEXT("Haze"), Air * Look.Haze);
				Airs[K.Body]->SetScalarParameterValue(TEXT("Motes"), Air * Look.Motes);
				Airs[K.Body]->SetVectorParameterValue(TEXT("Tint"), FMath::Lerp(Look.SunTint, MoonTint, Night));
				Airs[K.Body]->SetVectorParameterValue(TEXT("HazeTint"), FMath::Lerp(Look.HazeTint, MoonTint, Night));
			}
			if (K.On <= 0.f)
			{
				L->SetVisibility(false);
				Ups[K.Body]->SetVisibility(false);
				Shafts[K.Body]->SetVisibility(false);
				Idle.Add(K.Body);
				K.Body = INDEX_NONE;
			}
		}
		if (!bSun)
		{
			const float Own = FMath::Lerp(1.f, FMath::Lerp(LampFill, LampFillNight, Night), K.On);
			Fills[K.Lamp] = bVault && Suns ? FMath::Lerp(SunFill, Own, Night) : Own * Day;
		}
	}
}

FString UDHShipLight::Report() const
{
	int32 Suns = 0, Lamps = 0, Shadows = 0;
	for (const FKey& K : Keys)
	{
		(K.Lamp == INDEX_NONE ? Suns : Lamps) += K.Body != INDEX_NONE ? 1 : 0;
		Shadows += K.Body != INDEX_NONE && K.bShadow ? 1 : 0;
	}
	return FString::Printf(TEXT("%d bays of sun, %d lamps, %d of them with shadows, sun from %.2f %.2f"), Suns, Lamps, Shadows, Way.X, Way.Y);
}
