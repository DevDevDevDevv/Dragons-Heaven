#pragma once

#include "Components/ActorComponent.h"
#include "CoreMinimal.h"
#include "DHShipLight.generated.h"

class FJsonObject;
class UMaterialInstanceDynamic;
class UPrimitiveComponent;
class USpotLightComponent;
class UStaticMeshComponent;

/** The leading lights aboard, the ones that throw shadows. By day the sun shines through the panes of the vaults: one light for a whole room, standing far outside, so that its
	rays run side by side. The ribs throw their shadows into it, the bars between the panes and the solid edge are drawn by M_DH_ShipSun, projected along the rays;
	elsewhere, and at night, the hanging lamps nearest to the eye shine downwards. The lamps of ADHAirship::Lamps are left with what fills the shade.
	All numbers: ship_light.json, 'keys'. Without shadows in the settings none of them burns, and the lamps are what they were. */
UCLASS()
class UDHShipLight : public UActorComponent
{
	GENERATED_BODY()

public:
	/** A lamp: where, its room, its colour, how light the floor under it is to be. Room: only where the plan of the ship does not know the room. */
	struct FLamp { FVector At; FName Area; FLinearColor Tint; float Level; FBox Room = FBox(ForceInit); };

	/** What a room has of its own: ship_light.json, 'looks', by the zone of the ship and then by the name of the room. What is not said there is as in all rooms. */
	struct FLook
	{
		/** For the paint: how deep a shadow is and the breath of colour it gets, by day and by night, and the light of lamps after dark. */
		float Shade = 0.6f, ShadeNight = 0.85f;
		FLinearColor Dusk = FLinearColor(0.3f, 0.2f, 0.3f), DuskNight = FLinearColor(0.23f, 0.29f, 0.34f), Tint = FLinearColor(1.06f, 0.78f, 0.46f);
		/** The sun: its share of the usual strength, how large it stands in the sky, the bars; how much light a blinded pane takes and what share of the panes is blinded. */
		float Sun = 1.f, SunWide = 0.008f, Bars = 0.9f, Soft = 0.012f, Shut = 0.f, ShutMany = 0.f;
		/** Where in the room (metres of the ship) the light gathers, how far it reaches, cm, and how much less there is outside. */
		FVector2D Focus = FVector2D::ZeroVector;
		float FocusFar = 1000.f, FocusFade = 0.f;
		/** The air: the rays in it, a thin haze, the dust that shines in the rays. */
		float Shaft = 0.2f, Haze = 0.f, Motes = 0.f;
		FLinearColor SunTint = FLinearColor(1.f, 0.94f, 0.8f), HazeTint = FLinearColor(1.f, 0.94f, 0.8f);
		/** The hanging lamps: their strength, what is left of them by day under panes, their cones. */
		float Lamp = 1.f, LampDay = 0.f, LampInner = 34.f, LampOuter = 68.f;
		/** The paint on walls and floor: richer, browns nearer to ochre, uneven from plate to plate, the floor drawn towards a colour. */
		float Rich = 0.f, Ochre = 0.f, Vary = 0.f, FloorMuch = 0.f;
		FLinearColor Floor = FLinearColor::White;
		bool IsPainted() const { return Rich != 0.f || Ochre != 0.f || Vary != 0.f || FloorMuch != 0.f; }
	};
	const FLook& LookOf(FName Room) const { const int32* I = LookAt.Find(Room); return Looks[I ? *I : 0]; }

	/** Reads the numbers again and makes the list of lights anew. bPanes: rooms under panes have the sun. */
	void Read(const FJsonObject& O, const TArray<FLamp>& Lamps, bool bPanes);
	/** InSight: the rooms that can be seen into, the nearest first; Eye in the space of the ship. Windows: rooms the sun itself reaches; by day their lamps
		give only that share. */
	void Burn(const TArray<FName>& InSight, const FVector& Eye, float DeltaTime, bool bLeap, float Night, float Gain, const TArray<FName>& Windows, float Window);
	/** What is left of a lamp as fill, 0 to 1. */
	float Fill(int32 Lamp) const { return Fills.IsValidIndex(Lamp) ? Fills[Lamp] : 1.f; }
	FString Report() const;

private:
	struct FKey
	{
		FVector At = FVector::ZeroVector, To = FVector::ZeroVector;
		/** Of the sun: the middle under the ceiling, of the room or, for a light that only brightens the ceiling, of its bay; and the room. */
		FVector Mid = FVector::ZeroVector;
		FBox Room = FBox(ForceInit);
		FName Area;
		FLinearColor Tint = FLinearColor::White;
		float Power = 0.f, Up = 0.f, Wide = 0.f, On = 0.f;
		int32 Lamp = INDEX_NONE, Body = INDEX_NONE, Look = 0;
		bool bShadow = false;
		/** Only the light on the ceiling, in one bay of a vault. */
		bool bRoof = false;
	};
	void Turn(FKey& K) const;
	static double SunReach(const FKey& K);
	void Place(const FKey& K);
	int32 Take();
	/** What lies over these rooms, in the way of the sun, throws no shadow while it shines in. */
	void Clear(const TArray<int32>& Suns, const TArray<FName>& InSight);

	void ReadLooks(const FJsonObject& Whole);

	/** The first is that of every room that has none of its own. */
	TArray<FLook> Looks = {FLook()};
	TMap<FName, int32> LookAt;
	TArray<FKey> Keys;
	TArray<float> Fills;
	TArray<int32> Idle;
	/** Which rooms have panes over them. */
	TArray<FName> Vaults;
	FVector2D Way = FVector2D(-0.93, 0.36), Asked = FVector2D(-0.93, 0.36);
	bool bFollow = true;
	float SunLevel = 1.f, SunFill = 0.25f, Slant = 1.1f, SlantLeast = 0.75f, SlantMost = 1.25f, SunFar = 3000.f, Edge = 90.f, PaneLong = 165.f, PaneWide = 330.f, Moon = 0.3f, BarWide = 12.f, Step = 800.f;
	float LampLevel = 0.8f, LampFill = 0.2f, LampFillNight = 0.45f, LampSize = 7.f;
	/** The light under the ceiling, without shadows and only upwards: panes the sun stands on and the plaster around a lamp are bright, while the floor keeps its shadows. */
	float Roof = 0.9f, RoofLamp = 0.6f, RoofFar = 170.f, Bounce = 0.5f;
	FLinearColor MoonTint = FLinearColor(0.55f, 0.72f, 1.f);
	/** How many burn at once, and how many of those, the nearest, throw shadows. */
	int32 MostSun = 2, MostRoof = 14, MostLamps = 16, Most = 4;
	/** Whether what the leading lights throw on is worked out as well; it costs for every light. */
	bool bThrow = true;

	UPROPERTY(Transient) TArray<TObjectPtr<USpotLightComponent>> Lights;
	UPROPERTY(Transient) TArray<TObjectPtr<USpotLightComponent>> Ups;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Shafts;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> Airs;
	/** The panes and the bars between them, as a shadow in the light of the sun. */
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> Grids;
	/** What throws no shadow for now, and for which rooms that was last looked up. */
	TSet<TWeakObjectPtr<UPrimitiveComponent>> Off;
	TArray<int32> Cleared;
	/** Where the sun stood and what was in sight at that time. */
	FVector ClearedRay = FVector::ZeroVector;
	TArray<FName> ClearedSight;
	float SinceClear = 0.f;
};
