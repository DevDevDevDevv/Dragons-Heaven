#include "DHEngine.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DHBlast.h"
#include "DHSky.h"
#include "Dom/JsonObject.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "ReferenceSkeleton.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace
{
	int32 GEngineLights = 2, GEngineBook = 1;
	FAutoConsoleVariableRef CVarEngineLights(TEXT("dh.EngineLights"), GEngineLights, TEXT("Light of engines: 0 none, 1 painted only, 2 painted and real"));
	FAutoConsoleCommand EnginesAgain(TEXT("dh.Engines"), TEXT("Reads engines.json again and fits every engine anew"), FConsoleCommandDelegate::CreateLambda([] { ++GEngineBook; }));

	/** What the numbers of one part mean to its material. */
	enum { EnginePower = 0, EngineSeed = 1, EngineTurn = 2, EngineHot = 3, EnginePilot = 4, EngineTravel = 5 };

	struct FEngineBook
	{
		int32 Read = 0;
		/** What is left of the real lamps at noon. */
		float InSun = 0.15f;
		TArray<FDHEngineKind> Kinds;
		TSharedPtr<FJsonObject> Machines;
	};

	float EngineNum(const FJsonObject& O, const TCHAR* Name, float V)
	{
		double D = V;
		O.TryGetNumberField(Name, D);
		return float(D);
	}

	FVector EngineVec(const FJsonObject& O, const TCHAR* Name, const FVector& V)
	{
		const TArray<TSharedPtr<FJsonValue>>* T = nullptr;
		return O.TryGetArrayField(Name, T) && T->Num() > 2 ? FVector((*T)[0]->AsNumber(), (*T)[1]->AsNumber(), (*T)[2]->AsNumber()) : V;
	}

	const FEngineBook& EngineBook()
	{
		static FEngineBook B;
		if (B.Read == GEngineBook)
		{
			return B;
		}
		B = FEngineBook();
		B.Read = GEngineBook;
		FString Text;
		TSharedPtr<FJsonObject> O;
		const TSharedPtr<FJsonObject>* Q = nullptr;
		if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("DragonsHeaven/Data/engines.json"))) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), O) || !O)
		{
			UE_LOG(LogTemp, Warning, TEXT("engines.json cannot be read"));
			return B;
		}
		B.InSun = EngineNum(*O, TEXT("in_sun"), B.InSun);
		if (O->TryGetObjectField(TEXT("machines"), Q))
		{
			B.Machines = *Q;
		}
		if (O->TryGetObjectField(TEXT("kinds"), Q))
		{
			for (const auto& P : (*Q)->Values)
			{
				const FJsonObject& K = *P.Value->AsObject();
				FDHEngineKind& N = B.Kinds.AddDefaulted_GetRef();
				N.Name = FName(*FString(P.Key));
				N.Mesh = TEXT("SM_DH_Engine_") + FString(P.Key);
				K.TryGetStringField(TEXT("mesh"), N.Mesh);
				N.Mouth = EngineNum(K, TEXT("mouth"), N.Mouth);
				N.From = EngineNum(K, TEXT("from"), N.From);
				N.LongIdle = EngineNum(K, TEXT("long_idle"), N.LongIdle);
				N.LongFull = EngineNum(K, TEXT("long"), N.LongFull);
				N.WideIdle = EngineNum(K, TEXT("wide_idle"), N.WideIdle);
				N.WideFull = EngineNum(K, TEXT("wide"), N.WideFull);
				N.Spin = EngineNum(K, TEXT("spin"), N.Spin);
				N.Flow = EngineNum(K, TEXT("flow"), N.Flow);
				N.Strokes = EngineNum(K, TEXT("strokes"), N.Strokes);
				N.Shiver = EngineNum(K, TEXT("shiver"), N.Shiver);
				N.Shimmer = EngineNum(K, TEXT("shimmer"), N.Shimmer);
				N.Sparks = EngineNum(K, TEXT("sparks"), N.Sparks);
				N.Soot = EngineNum(K, TEXT("soot"), N.Soot);
				N.Blow = EngineNum(K, TEXT("blow"), N.Blow);
				N.Puff = EngineNum(K, TEXT("puff"), N.Puff);
				const TSharedPtr<FJsonObject>* Paint = nullptr;
				if (K.TryGetObjectField(TEXT("paint"), Paint))
				{
					for (const auto& V : (*Paint)->Values)
					{
						const FName Name(*FString(V.Key));
						if (V.Value->Type == EJson::Array)
						{
							const FVector C = EngineVec(**Paint, *FString(V.Key), FVector::OneVector);
							N.Hues.Add(Name, FLinearColor(C.X, C.Y, C.Z));
						}
						else
						{
							N.Numbers.Add(Name, float(V.Value->AsNumber()));
						}
					}
				}
			}
		}
		return B;
	}

	/** Where a bone stands in the mesh at rest. */
	FTransform EngineRest(const USceneComponent* On, FName Bone)
	{
		FTransform T = FTransform::Identity;
		const USkeletalMeshComponent* S = Cast<USkeletalMeshComponent>(On);
		if (const USkeletalMesh* M = S ? S->GetSkeletalMeshAsset() : nullptr)
		{
			const FReferenceSkeleton& R = M->GetRefSkeleton();
			for (int32 I = R.FindBoneIndex(Bone); I != INDEX_NONE; I = R.GetParentIndex(I))
			{
				T = T * R.GetRefBonePose()[I];
			}
		}
		return T;
	}
}

UDHEngineComponent::UDHEngineComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
}

void UDHEngineComponent::Alone(float Burn)
{
	Hold = Burn;
	SetComponentTickEnabled(true);
}

void UDHEngineComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	Drive(Hold, 1.f, DeltaTime);
}

UDHEngineComponent* UDHEngineComponent::Fit(AActor* Owner, FName Machine, USceneComponent* On, bool bLights)
{
	if (!Owner || !On)
	{
		return nullptr;
	}
	UDHEngineComponent* E = NewObject<UDHEngineComponent>(Owner);
	E->Root = On;
	E->Machine = Machine;
	E->bLit = bLights;
	E->RegisterComponent();
	if (!E->Build())
	{
		E->DestroyComponent();
		return nullptr;
	}
	return E;
}

void UDHEngineComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	Strip();
	Super::EndPlay(Reason);
}

void UDHEngineComponent::Strip()
{
	for (USceneComponent* C : Made)
	{
		if (C)
		{
			C->DestroyComponent();
		}
	}
	Made.Reset();
	Paints.Reset();
	Nozzles.Reset();
	Lights.Reset();
}

UStaticMeshComponent* UDHEngineComponent::Put(const TCHAR* Mesh, UMaterialInterface* Paint, FName Bone, const FTransform& At, float Seen)
{
	UStaticMesh* M = FDHStock::Mesh(Mesh);
	if (!M)
	{
		return nullptr;
	}
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(GetOwner());
	C->SetStaticMesh(M);
	C->SetMaterial(0, Paint);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetGenerateOverlapEvents(false);
	C->SetCastShadow(false);
	C->SetReceivesDecals(false);
	C->SetCanEverAffectNavigation(false);
	C->SetCullDistance(Seen);
	if (const UPrimitiveComponent* On = Cast<UPrimitiveComponent>(Root))
	{
		C->LightingChannels = On->LightingChannels;
	}
	C->SetupAttachment(Root, Bone);
	C->SetRelativeTransform(At);
	C->RegisterComponent();
	Made.Add(C);
	return C;
}

bool UDHEngineComponent::Build()
{
	Strip();
	const FEngineBook& B = EngineBook();
	Read = B.Read;
	const TSharedPtr<FJsonObject>* Q = nullptr;
	if (!B.Machines || !B.Machines->TryGetObjectField(Machine.ToString(), Q) || !Root)
	{
		return false;
	}
	const FJsonObject& All = **Q;
	UMaterialInterface* Base[4] = {FDHStock::Material(TEXT("M_DH_Engine")), FDHStock::Material(TEXT("M_DH_EnginePlume")), FDHStock::Material(TEXT("M_DH_EngineAir")), FDHStock::Material(TEXT("M_DH_EngineWash"))};
	TMap<int32, UMaterialInstanceDynamic*> Mixed;
	const auto Paint = [&](int32 Kind, int32 What) -> UMaterialInstanceDynamic*
	{
		UMaterialInstanceDynamic*& D = Mixed.FindOrAdd(Kind * 4 + What);
		if (!D && Base[What])
		{
			D = UMaterialInstanceDynamic::Create(Base[What], this);
			for (const auto& H : B.Kinds[Kind].Hues)
			{
				D->SetVectorParameterValue(H.Key, H.Value);
			}
			for (const auto& N : B.Kinds[Kind].Numbers)
			{
				D->SetScalarParameterValue(N.Key, N.Value);
			}
			Paints.Add(D);
		}
		return D;
	};
	const auto KindOf = [&B](const FJsonObject& O)
	{
		FString Name;
		O.TryGetStringField(TEXT("kind"), Name);
		return B.Kinds.IndexOfByPredicate([&Name](const FDHEngineKind& K) { return K.Name == FName(*Name); });
	};
	// a place in the axes of the mesh at rest, carried by a bone
	const auto Place = [this](const FJsonObject& O, FName& Bone, float Out, float Scale)
	{
		FString Name;
		O.TryGetStringField(TEXT("bone"), Name);
		Bone = Name.IsEmpty() ? NAME_None : FName(*Name);
		const FTransform Rest = EngineRest(Root, Bone);
		const FVector Way = EngineVec(O, TEXT("way"), FVector(-1, 0, 0)).GetSafeNormal(), Side = EngineVec(O, TEXT("side"), FVector::ZeroVector);
		const FQuat Facing = Side.IsNearlyZero() ? FRotationMatrix::MakeFromX(Way).ToQuat() : FRotationMatrix::MakeFromXY(Way, Side).ToQuat();
		return FTransform(Facing, Rest.GetLocation() + EngineVec(O, TEXT("at"), FVector::ZeroVector) + Way * Out, FVector(Scale)).GetRelativeTransform(Rest);
	};
	const bool bMech = Cast<USkeletalMeshComponent>(Root) != nullptr;
	const float Far = EngineNum(All, TEXT("seen"), 25000.f);
	const TArray<TSharedPtr<FJsonValue>>* List = nullptr;
	if (All.TryGetArrayField(TEXT("nozzles"), List))
	{
		for (const TSharedPtr<FJsonValue>& V : *List)
		{
			const FJsonObject& O = *V->AsObject();
			const int32 Kind = KindOf(O);
			if (Kind == INDEX_NONE)
			{
				continue;
			}
			const FDHEngineKind& K = B.Kinds[Kind];
			FDHNozzle& N = Nozzles.AddDefaulted_GetRef();
			N.Kind = Kind;
			N.Scale = EngineNum(O, TEXT("scale"), 1.f);
			N.Idle = EngineNum(O, TEXT("idle"), 0.f);
			N.Phase = EngineNum(O, TEXT("phase"), 0.f);
			N.Share = EngineNum(O, TEXT("share"), 1.f);
			FName Bone;
			const FTransform At = Place(O, Bone, 0.f, N.Scale);
			if (UStaticMeshComponent* C = EngineNum(O, TEXT("body"), 1.f) > 0.f ? Put(*K.Mesh, Paint(Kind, 0), Bone, At, Far) : nullptr)
			{
				C->SetCustomPrimitiveDataFloat(EngineSeed, N.Phase);
				if (bMech)
				{
					C->SetRenderCustomDepth(true);		// the painter knows machines by this
					C->SetCustomDepthStencilValue(2);
				}
				N.Body = C;
			}
			const FTransform Mouth = Place(O, Bone, K.From * N.Scale, 1.f);
			if (N.Share > 0.f)
			{
				N.Plume = Put(TEXT("SM_DH_EngineFlame"), Paint(Kind, 1), Bone, Mouth, Far * 6.f);
				N.Air = K.Shimmer > 0.f ? Put(TEXT("SM_DH_EngineFlame"), Paint(Kind, 2), Bone, Mouth, 9000.f) : nullptr;
				if (UNiagaraSystem* S = K.Sparks + K.Soot > 0.f && EngineNum(O, TEXT("breath"), 1.f) > 0.f ? FDHStock::Fx(TEXT("NS_DH_EngineBreath")) : nullptr)
				{
					if (UNiagaraComponent* C = UNiagaraFunctionLibrary::SpawnSystemAttached(S, Root, Bone, Mouth.GetLocation(), Mouth.Rotator(), EAttachLocation::KeepRelativeOffset, false))
					{
						C->SetVariableFloat(TEXT("Rate"), 0.f);
						C->SetVariableFloat(TEXT("SootRate"), 0.f);
						C->SetVariableFloat(TEXT("Size"), K.Puff * N.Scale);
						Made.Add(C);
						N.Breath = C;
					}
				}
				for (UStaticMeshComponent* C : {N.Plume.Get(), N.Air.Get()})
				{
					if (C)
					{
						C->SetCustomPrimitiveDataFloat(EngineSeed, N.Phase + 0.13f * Nozzles.Num());
						C->SetVisibility(false);
						C->SetBoundsScale(1.5f);
					}
				}
			}
		}
	}
	if (bLit && All.TryGetArrayField(TEXT("lights"), List))
	{
		for (const TSharedPtr<FJsonValue>& V : *List)
		{
			const FJsonObject& O = *V->AsObject();
			const int32 Kind = KindOf(O);
			if (Kind == INDEX_NONE)
			{
				continue;
			}
			FDHEngineLight& L = Lights.AddDefaulted_GetRef();
			L.Kind = Kind;
			L.Strength = EngineNum(O, TEXT("strength"), L.Strength);
			L.Radius = EngineNum(O, TEXT("radius"), L.Radius);
			L.Paint = EngineNum(O, TEXT("paint"), L.Paint);
			L.Long = EngineNum(O, TEXT("long"), L.Long);
			L.bShadow = EngineNum(O, TEXT("shadow"), 0.f) > 0.f;
			const TArray<TSharedPtr<FJsonValue>>* Of = nullptr;
			if (O.TryGetArrayField(TEXT("of"), Of))
			{
				for (const TSharedPtr<FJsonValue>& I : *Of)
				{
					if (Nozzles.IsValidIndex(int32(I->AsNumber())))
					{
						L.Of.Add(int32(I->AsNumber()));
					}
				}
			}
			FName Bone;
			const FTransform At = Place(O, Bone, EngineNum(O, TEXT("out"), 60.f), 1.f);
			UPointLightComponent* C = NewObject<UPointLightComponent>(GetOwner());
			C->SetMobility(EComponentMobility::Movable);
			C->SetupAttachment(Root, Bone);
			C->SetRelativeTransform(At);
			C->SetIntensityUnits(ELightUnits::Unitless);
			C->bUseInverseSquaredFalloff = false;
			C->LightFalloffExponent = EngineNum(O, TEXT("falloff"), 2.6f);
			C->SetAttenuationRadius(L.Radius);
			C->SetCastShadows(L.bShadow);
			C->SetSourceRadius(EngineNum(O, TEXT("source"), 20.f));
			C->MaxDrawDistance = EngineNum(O, TEXT("seen"), 14000.f);
			C->MaxDistanceFadeRange = C->MaxDrawDistance * 0.3f;
			C->SetVolumetricScatteringIntensity(1.f);
			const FLinearColor* Hue = B.Kinds[Kind].Hues.Find(TEXT("Light"));
			C->SetLightColor(Hue ? *Hue : FLinearColor(1.f, 0.48f, 0.16f));
			C->SetIntensity(0.f);
			C->SetVisibility(false);
			C->RegisterComponent();
			Made.Add(C);
			L.Lamp = C;
			if (L.Paint > 0.f)
			{
				FTransform W = At;
				W.SetScale3D(FVector((L.Radius + L.Long) * 0.01f));
				if (UStaticMeshComponent* S = Put(TEXT("SM_DH_EngineWash"), Paint(Kind, 3), Bone, W, C->MaxDrawDistance * 1.6f))
				{
					S->SetTranslucentSortPriority(-20);
					S->SetCustomPrimitiveDataFloat(1, L.Radius);
					S->SetCustomPrimitiveDataFloat(2, L.Long);
					S->SetVisibility(false);
					L.Wash = S;
				}
			}
		}
	}
	return Nozzles.Num() > 0;
}

void UDHEngineComponent::Drive(float Burn, float Awake, float DeltaTime)
{
	if (Read != GEngineBook && !Build())
	{
		return;
	}
	const FEngineBook& B = EngineBook();
	if (Hold >= 0.f)
	{
		Burn = Hold;
		Awake = 1.f;
	}
	Life = FMath::FInterpTo(Life, Awake, DeltaTime, Awake > Life ? 2.5f : 1.2f);
	// it catches with a thump: for a moment the light is stronger than what the thrust alone would give
	if (Burn > 0.35f && Was <= 0.35f)
	{
		Kick = 1.f;
	}
	Was = Burn;
	Kick = FMath::Max(Kick - DeltaTime * 3.2f, 0.f);
	Clock += DeltaTime;
	Turned = FMath::Fmod(Turned + DeltaTime * UE_TWO_PI * (0.12f * Life + 0.9f * FMath::Min(Burn, 1.3f)), UE_TWO_PI * 60.f);
	Flowed = FMath::Fmod(Flowed + DeltaTime * (0.35f * Life + 1.5f * Burn), 1000.f);

	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const FVector Eye = PC && PC->PlayerCameraManager ? PC->PlayerCameraManager->GetCameraLocation() : FVector::ZeroVector;
	const float Away = Root ? float(FVector::Dist(Eye, Root->GetComponentLocation())) - Root->Bounds.SphereRadius : 0.f;
	for (int32 I = 0; I < Nozzles.Num(); ++I)
	{
		FDHNozzle& N = Nozzles[I];
		const FDHEngineKind& K = B.Kinds[N.Kind];
		float P = FMath::Max(Burn * FMath::Min(N.Share, 1.f), N.Idle * Life * 0.12f);
		if (K.Strokes > 0.f)
		{
			// pipe after pipe: a stroke comes fast and dies away
			const float T = FMath::Frac(Clock * K.Strokes * (0.35f + 0.65f * FMath::Min(Burn, 1.f)) + N.Phase);
			P *= 0.50f + 0.75f * FMath::Exp(-3.2f * T);
		}
		N.Burn = P;
		N.Heat = FMath::FInterpTo(N.Heat, FMath::Clamp(P * 0.95f + 0.10f * Life, 0.f, 1.f), DeltaTime, P > N.Heat ? 1.1f : 0.35f);
		if (UStaticMeshComponent* C = Away < 30000.f ? N.Body.Get() : nullptr)
		{
			C->SetCustomPrimitiveDataFloat(EnginePower, P + 0.35f * Kick * P);
			C->SetCustomPrimitiveDataFloat(EngineTurn, Turned * K.Spin);
			C->SetCustomPrimitiveDataFloat(EngineHot, N.Heat);
			C->SetCustomPrimitiveDataFloat(EnginePilot, Life);
			C->SetCustomPrimitiveDataFloat(EngineTravel, Flowed * K.Flow);
		}
		const bool bFlame = P > 0.05f;
		const float R = K.Mouth * N.Scale;
		const float Long = R * FMath::Lerp(K.LongIdle, K.LongFull, P * FMath::Max(N.Share, 1.f)) * (1.f + K.Shiver * FMath::Sin(Clock * 47.f + I * 2.1f) + 0.35f * Kick);
		const float Fat = R * 2.f * FMath::Lerp(K.WideIdle, K.WideFull, FMath::Min(P, 1.2f)) * (1.f + 0.2f * Kick);
		if (UStaticMeshComponent* C = N.Plume.Get())
		{
			C->SetVisibility(bFlame);
			if (bFlame)
			{
				C->SetRelativeScale3D(FVector(Long, Fat, Fat) * 0.01f);
				C->SetCustomPrimitiveDataFloat(EnginePower, P);
				C->SetCustomPrimitiveDataFloat(2, Fat * 0.5f);
				C->SetCustomPrimitiveDataFloat(EngineTravel, Flowed * K.Flow);
			}
		}
		if (UNiagaraComponent* C = N.Breath.Get())
		{
			// it breathes hard when it catches, evenly afterwards
			const float Much = Away < 9000.f && P > 0.2f ? P * (1.f + 2.5f * Kick) : 0.f;
			C->SetVariableFloat(TEXT("Rate"), K.Sparks * Much);
			C->SetVariableFloat(TEXT("SootRate"), K.Soot * Much);
			C->SetVariableFloat(TEXT("Speed"), K.Blow * (0.5f + 0.5f * P));
		}
		if (UStaticMeshComponent* C = N.Air.Get())
		{
			const bool bSee = P > 0.25f && Away < 6000.f;
			C->SetVisibility(bSee);
			if (bSee)
			{
				C->SetRelativeScale3D(FVector(Long * 1.7f, Fat * 1.9f, Fat * 1.9f) * 0.01f);
				C->SetCustomPrimitiveDataFloat(EnginePower, FMath::Min(P, 1.f) * K.Shimmer);
				C->SetCustomPrimitiveDataFloat(2, Fat * 0.95f);
				C->SetCustomPrimitiveDataFloat(EngineTravel, Flowed);
			}
		}
	}
	// in full sun the real lamp is held back: it would wipe out the machine's own shadow on the sand. The painted light goes on showing there
	const UDHSkySubsystem* Sky = GetWorld()->GetSubsystem<UDHSkySubsystem>();
	const float Dark = Sky ? FMath::Clamp(Sky->GetNight(), 0.f, 1.f) : 1.f, Sun = FMath::Lerp(B.InSun, 1.f, Dark);
	for (FDHEngineLight& L : Lights)
	{
		float P = 0.f;
		for (const int32 I : L.Of)
		{
			P = FMath::Max(P, Nozzles[I].Burn);
		}
		// uneven as a fire is, in both lights alike
		const float Live = 1.f + 0.07f * FMath::Sin(Clock * 31.f + L.Radius) + 0.05f * FMath::Sin(Clock * 53.f + 1.7f);
		const float S = (FMath::Min(P, 1.5f) + 0.045f * Life) * Live * (1.f + 0.7f * Kick);
		if (UPointLightComponent* C = L.Lamp.Get())
		{
			const bool bOn = GEngineLights > 1 && L.Strength > 0.f && S > 0.012f && Away < C->MaxDrawDistance;
			C->SetVisibility(bOn);
			if (bOn)
			{
				C->SetIntensity(L.Strength * S * Sun);
				// red light in a violet shadow of the day comes out pink on the sand; after dark its hue is what tells a lamp from the moon
				const FLinearColor* Hue = B.Kinds[L.Kind].Hues.Find(TEXT("Light"));
				C->SetLightColor(FMath::Lerp(FLinearColor(1.f, 0.95f, 0.88f), Hue ? *Hue : FLinearColor(1.f, 0.48f, 0.16f), Dark));
			}
		}
		if (UStaticMeshComponent* C = L.Wash.Get())
		{
			const bool bOn = GEngineLights > 0 && S > 0.012f;
			C->SetVisibility(bOn);
			if (bOn)
			{
				C->SetCustomPrimitiveDataFloat(EnginePower, S * L.Paint);
				C->SetCustomPrimitiveDataFloat(3, Flowed);
			}
		}
	}
}

FString UDHEngineComponent::Report() const
{
	FString S = Machine.ToString() + FString::Printf(TEXT(" life %.2f kick %.2f:"), Life, Kick);
	for (const FDHNozzle& N : Nozzles)
	{
		S += FString::Printf(TEXT(" [%s burn %.2f heat %.2f body %d flame %d]"), *EngineBook().Kinds[N.Kind].Name.ToString(), N.Burn, N.Heat, N.Body.IsValid(), N.Plume.IsValid() && N.Plume->IsVisible());
	}
	for (const FDHEngineLight& L : Lights)
	{
		S += FString::Printf(TEXT(" (light %.2f at %s, painted %d)"), L.Lamp.IsValid() && L.Lamp->IsVisible() ? L.Lamp->Intensity : 0.f, L.Lamp.IsValid() ? *L.Lamp->GetComponentLocation().ToCompactString() : TEXT("-"), L.Wash.IsValid() && L.Wash->IsVisible());
	}
	return S;
}
