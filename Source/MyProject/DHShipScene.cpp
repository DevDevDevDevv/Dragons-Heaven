#include "DHShipScene.h"

#include "Brushes/SlateColorBrush.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "DHAirship.h"
#include "DHBlast.h"
#include "DHFightComponent.h"
#include "DHFighter.h"
#include "DHStory.h"
#include "Dom/JsonObject.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Sound/SoundBase.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SDPIScaler.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

DEFINE_LOG_CATEGORY_STATIC(LogDHShipScene, Log, All);

#define LOCTEXT_NAMESPACE "DHShipScene"

namespace DHShipStage
{
	/** Fading out, seconds of darkness, and the last moment of it, after whoever has to has set the ship on its way. */
	constexpr float Out = 1.7f, Dark = 3.2f, Rest = 0.35f;
	constexpr float HoldToSkip = 0.9f;
	/** The archive: its door, the case in the middle, the shaft she lies in. */
	const FVector Door(-21.0, 0.0, 38.0), Case(-32.0, 0.0, 39.05), Slats(-36.0, 14.0, 38.65), Her(-36.0, 15.5, 38.75);
	const FLinearColor Black(0.f, 0.f, 0.f);

	FLinearColor Hex(const TCHAR* H) { return FLinearColor::FromSRGBColor(FColor::FromHex(H)); }

	UDHShipScene* Playing = nullptr;

	void Test(UWorld* W)
	{
		// the two nearest men play it: for looking at the shots
		UDHShipScene* S = UDHShipScene::Get(W);
		const ADHAirship* Ship = ADHAirship::Get(W);
		if (!S || !Ship)
		{
			return;
		}
		TArray<ADHFighter*> Men;
		const FVector At = Ship->ToWorld(Door * 100.);
		for (TActorIterator<ADHFighter> It(W); It; ++It)
		{
			Men.Add(*It);
		}
		Men.Sort([At](const ADHFighter& A, const ADHFighter& B) { return FVector::DistSquared(A.GetActorLocation(), At) < FVector::DistSquared(B.GetActorLocation(), At); });
		UE_LOG(LogDHShipScene, Display, TEXT("%s"), Men.Num() > 1 && S->Play(Men[0], Men[1]) ? TEXT("playing") : TEXT("not enough men"));
	}
	FAutoConsoleCommandWithWorld Command(TEXT("dh.ShipScene"), TEXT("Plays the scene in the archive with the two nearest men."), FConsoleCommandWithWorldDelegate::CreateStatic(&Test));
}

UDHShipScene* UDHShipScene::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UDHShipScene>() : nullptr;
}

bool UDHShipScene::IsPlaying(const UWorld* World)
{
	return DHShipStage::Playing && DHShipStage::Playing->GetWorld() == World;
}

APlayerController* UDHShipScene::Player() const
{
	return GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
}

void UDHShipScene::Deinitialize()
{
	Finish();
	Super::Deinitialize();
}

bool UDHShipScene::Read()
{
	FString Text;
	TSharedPtr<FJsonObject> O;
	if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("DragonsHeaven/Data/airship.json"))) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), O) || !O)
	{
		return false;
	}
	const TSharedPtr<FJsonObject>*Talk, *Scene, *Speakers;
	if (!O->TryGetObjectField(TEXT("talk"), Talk) || !(*Talk)->TryGetObjectField(TEXT("scene"), Scene))
	{
		return false;
	}
	if ((*Scene)->TryGetObjectField(TEXT("speakers"), Speakers))
	{
		for (FMan* M : {&Colonel, &Captain})
		{
			const TSharedPtr<FJsonObject>* P;
			if ((*Speakers)->TryGetObjectField(M == &Colonel ? TEXT("Colonel") : TEXT("Captain"), P))
			{
				(*P)->TryGetStringField(TEXT("name"), M->Name);
			}
		}
	}
	Lines.Reset();
	const TArray<TSharedPtr<FJsonValue>>* List;
	if ((*Scene)->TryGetArrayField(TEXT("lines"), List))
	{
		for (const TSharedPtr<FJsonValue>& V : *List)
		{
			const TSharedPtr<FJsonObject> L = V->AsObject();
			FLine& Q = Lines.AddDefaulted_GetRef();
			FString Who, Cue;
			double Secs = 3.;
			L->TryGetStringField(TEXT("who"), Who);
			L->TryGetStringField(TEXT("cue"), Cue);
			L->TryGetStringField(TEXT("text"), Q.Text);
			L->TryGetNumberField(TEXT("secs"), Secs);
			Q.Who = *Who;
			Q.Cue = *Cue;
			Q.Secs = float(Secs);
		}
	}
	return Lines.Num() > 0;
}

// ---------------------------------------------------------------------------------------------- beginning and end
bool UDHShipScene::Play(ADHFighter* InColonel, ADHFighter* InCaptain)
{
	APlayerController* PC = Player();
	Ship = ADHAirship::Get(this);
	if (Part != EPart::None || !Ship.IsValid() || !InColonel || !InCaptain || !PC || !PC->PlayerCameraManager || !Read())
	{
		return false;
	}
	Colonel.Who = InColonel;
	Captain.Who = InCaptain;
	for (FMan* M : {&Colonel, &Captain})
	{
		M->Who->bAIEnabled = false;
		M->Who->GetCharacterMovement()->bRunPhysicsWithNoController = true;
		M->Way.Reset();
		M->bGoes = false;
		M->Yaw = 180.f;
		// they come from outside
		const FVector From = DHShipStage::Door * 100. + FVector(260., M == &Colonel ? -45. : 60., 4. + M->Who->GetSimpleCollisionHalfHeight());
		M->Who->SetActorLocationAndRotation(Ship->ToWorld(From), FRotator(0., Ship->GetActorRotation().Yaw + 180., 0.), false, nullptr, ETeleportType::TeleportPhysics);
	}
	FActorSpawnParameters P;
	P.ObjectFlags |= RF_Transient;
	View = GetWorld()->SpawnActor<ACameraActor>(P);
	View->GetCameraComponent()->bConstrainAspectRatio = false;
	View->AttachToActor(Ship.Get(), FAttachmentTransformRules::KeepWorldTransform);
	if (UDHStorySubsystem* S = UDHStorySubsystem::Get(this))
	{
		S->SetScene(true);
	}
	if (APawn* Her = PC->GetPawn())
	{
		Her->DisableInput(PC);
	}
	DHShipStage::Playing = this;

	// two bars, and the words in the lower one
	static const FSlateColorBrush Ink(FLinearColor(0.004f, 0.003f, 0.003f, 1.f));
	const auto Tall = [this]
	{
		const float In = Part == EPart::In || Part == EPart::Talk ? FMath::SmoothStep(0.f, 0.7f, Part == EPart::In ? InPart : 1.f) : 1.f;
		return FOptionalSize(104.f * In);
	};
	const auto Spoken = [this] { return Part == EPart::Talk && Lines.IsValidIndex(At) && InLine > 0.12f && InLine < Lines[At].Secs - 0.08f; };
	Bars = SNew(SDPIScaler).DPIScale_Lambda([this] { return Bars.IsValid() ? FMath::Max(float(Bars->GetCachedGeometry().GetLocalSize().Y) / 900.f, 0.4f) : 1.f; })
	[
		SNew(SOverlay).Visibility(EVisibility::HitTestInvisible)
		+ SOverlay::Slot().VAlign(VAlign_Top)[SNew(SBox).HeightOverride_Lambda(Tall)[SNew(SImage).Image(&Ink)]]
		+ SOverlay::Slot().VAlign(VAlign_Bottom)
		[
			SNew(SBox).HeightOverride_Lambda(Tall)
			[
				SNew(SOverlay)
				+ SOverlay::Slot()[SNew(SImage).Image(&Ink)]
				+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
					[
						SNew(STextBlock).Font(FCoreStyle::GetDefaultFontStyle("Bold", 11)).ColorAndOpacity(DHShipStage::Hex(TEXT("E7C987")))
						.Text_Lambda([this, Spoken]
						{
							const FName W = Spoken() ? Lines[At].Who : NAME_None;
							return FText::FromString(W == TEXT("Colonel") ? Colonel.Name : W == TEXT("Captain") ? Captain.Name : FString());
						})
					]
					+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 4, 0, 0)
					[
						SNew(STextBlock).Justification(ETextJustify::Center)
						.Font_Lambda([this] { return FCoreStyle::GetDefaultFontStyle(Lines.IsValidIndex(At) && Lines[At].Who.IsNone() ? "Italic" : "Regular", 18); })
						.ColorAndOpacity_Lambda([this] { return FSlateColor(DHShipStage::Hex(Lines.IsValidIndex(At) && Lines[At].Who.IsNone() ? TEXT("B9AE98") : TEXT("F6EFDC"))); })
						.Text_Lambda([this, Spoken] { return Spoken() ? FText::FromString(Lines[At].Text) : FText::GetEmpty(); })
					]
				]
				+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(0, 0, 22, 12)
				[
					SNew(STextBlock).Font(FCoreStyle::GetDefaultFontStyle("Regular", 10)).ColorAndOpacity(FLinearColor(1, 1, 1, 0.45f))
					.Text(LOCTEXT("Skip", "Hold the jump key to skip"))
					.Visibility_Lambda([this] { return SinceKey < 2.5f && Part == EPart::Talk ? EVisibility::HitTestInvisible : EVisibility::Hidden; })
				]
			]
		]
	];
	if (UGameViewportClient* V = GetWorld()->GetGameViewport())
	{
		V->AddViewportWidgetContent(Bars.ToSharedRef(), 60);
	}
	Part = EPart::In;
	InPart = 0.f;
	At = INDEX_NONE;
	SkipHeld = 0.f;
	SinceKey = 100.f;
	Fade(1.f, 0.f, 0.5f);
	Begin(0);
	PC->SetViewTarget(View);
	UE_LOG(LogDHShipScene, Display, TEXT("the scene begins"));
	return true;
}

void UDHShipScene::Skip()
{
	if (Part == EPart::In || Part == EPart::Talk)
	{
		Part = EPart::Out;
		Fade(0.f, 1.f, DHShipStage::Out * 0.5f);
		InPart = DHShipStage::Out * 0.5f;
	}
}

void UDHShipScene::Finish()
{
	if (DHShipStage::Playing == this)
	{
		DHShipStage::Playing = nullptr;
	}
	if (Bars.IsValid())
	{
		if (UGameViewportClient* V = GetWorld() ? GetWorld()->GetGameViewport() : nullptr)
		{
			V->RemoveViewportWidgetContent(Bars.ToSharedRef());
		}
		Bars.Reset();
	}
	if (Voice)
	{
		Voice->Stop();
		Voice = nullptr;
	}
	if (View)
	{
		View->Destroy();
		View = nullptr;
	}
}

void UDHShipScene::Fade(float A, float B, float Over) const
{
	if (const APlayerController* PC = Player(); PC && PC->PlayerCameraManager)
	{
		PC->PlayerCameraManager->StartCameraFade(A, B, Over, DHShipStage::Black, false, B > 0.f);
	}
}

// ---------------------------------------------------------------------------------------------- what is seen
void UDHShipScene::Cut(const FShot& Shot, float Over)
{
	Now = Shot;
	InShot = 0.f;
	ShotLasts = FMath::Max(Over, 0.1f);
	if (const APlayerController* PC = Player(); PC && PC->PlayerCameraManager)
	{
		PC->PlayerCameraManager->SetGameCameraCutThisFrame();
	}
	if (View)
	{
		View->GetCameraComponent()->SetFieldOfView(Shot.Fov);
	}
	Look(0.f);
}

void UDHShipScene::Look(float DeltaTime)
{
	InShot += DeltaTime;
	if (!View)
	{
		return;
	}
	const double K = FMath::SmoothStep(0.f, 1.f, FMath::Clamp(InShot / ShotLasts, 0.f, 1.f)) * 0.5 + FMath::Clamp(InShot / ShotLasts, 0.f, 1.f) * 0.5;
	// a hand holds it, breathing
	const float T = GetWorld()->GetTimeSeconds();
	const FVector Hand(0.008 * FMath::PerlinNoise1D(T * 0.55f), 0.008 * FMath::PerlinNoise1D(T * 0.6f + 31.f), 0.010 * FMath::PerlinNoise1D(T * 0.7f + 77.f));
	const FVector From = FMath::Lerp(Now.From, Now.FromTo, K) + Hand, Sees = FMath::Lerp(Now.Sees, Now.SeesTo, K) + Hand * 0.4;
	View->SetActorRelativeLocation(From * 100.);
	View->SetActorRelativeRotation((Sees - From).Rotation());
}

/** What happens with each line: who goes where, and one or two views of it. */
void UDHShipScene::Begin(int32 LineAt)
{
	using namespace DHShipStage;
	At = LineAt;
	InLine = 0.f;
	bSecond = false;
	const FLine& L = Lines[At];
	const FName Cue = L.Cue;
	Murmur(L.Who == TEXT("Colonel") ? &Colonel : L.Who == TEXT("Captain") ? &Captain : nullptr, L.Secs);
	const double Eye = 38. + 1.62;
	if (Cue == TEXT("Steps"))
	{
		// beside her in the shaft: she looks up, light falls through the bars on her
		Cut({Her + FVector(-1.55, -0.12, 0.20), Her + FVector(0.10, -0.10, 0.02), Her + FVector(-1.25, -0.12, 0.17), Her + FVector(0.15, -0.16, 0.04), 58.f}, L.Secs + 0.6f);
	}
	else if (Cue == TEXT("Enter"))
	{
		// what she sees: through the bars, between the shelves, the door
		Send(Colonel, {FVector(-24.6, -0.7, 38.), FVector(-28.4, -1.7, 38.)}, 170.f, 135.f);
		Send(Captain, {FVector(-24.8, 0.8, 38.), FVector(-28.6, 1.6, 38.)}, 185.f, 160.f);
		Cut({Slats + FVector(0.05, 0.42, 0.10), FVector(-26.5, 1.0, 39.0), Slats + FVector(0.02, 0.30, 0.12), FVector(-28.0, 0.6, 39.1), 38.f}, L.Secs + 0.5f);
	}
	else if (Cue == TEXT("Look"))
	{
		// low, over the case, as they come up to it
		Send(Colonel, {FVector(-30.2, -1.5, 38.)}, 165.f, 120.f);
		Send(Captain, {FVector(-30.5, 0.9, 38.)}, 180.f, 140.f);
		Cut({FVector(-35.6, -1.3, 38.75), FVector(-29.6, -0.2, 39.5), FVector(-35.0, -1.0, 38.85), FVector(-29.8, -0.1, 39.5), 42.f}, L.Secs);
	}
	else if (Cue == TEXT("Case"))
	{
		// the captain's face, bent over the lock
		Send(Captain, {FVector(-30.75, 0.45, 38.)}, 190.f, 90.f);
		Cut({FVector(-33.4, 1.7, 39.35), FVector(-30.8, 0.5, 39.42), FVector(-33.0, 1.6, 39.32), FVector(-30.8, 0.45, 39.40), 34.f}, L.Secs);
	}
	else if (Cue == TEXT("Empty"))
	{
		// from above: red cloth, glass, and nothing on it
		Cut({FVector(-31.2, -0.4, 43.6), Case + FVector(0.15, 0, 0), FVector(-31.4, -0.3, 42.6), Case, 40.f}, L.Secs);
	}
	else if (Cue == TEXT("Turn"))
	{
		// he turns away from the case, towards the shelves, the walls, her
		Send(Colonel, {FVector(-30.6, -1.7, 38.)}, 112.f, 60.f);
		Cut({FVector(-31.7, 1.6, Eye - 0.12), FVector(-30.5, -1.6, Eye - 0.05), FVector(-31.6, 1.1, Eye - 0.10), FVector(-30.55, -1.6, Eye - 0.02), 36.f}, L.Secs * 0.55f);
	}
	else if (Cue == TEXT("Leave"))
	{
		// again through the bars; they go, and the dark comes in from the sides
		Send(Captain, {FVector(-26.0, 0.9, 38.), FVector(-21.6, 0.2, 38.), FVector(-16.0, 0.0, 38.)}, 0.f, 210.f);
		Send(Colonel, {FVector(-26.0, -0.6, 38.), FVector(-21.6, -0.1, 38.), FVector(-16.0, 0.0, 38.)}, 0.f, 130.f);
		Cut({Slats + FVector(0.02, 0.30, 0.12), FVector(-28.0, 0.6, 39.0), Slats + FVector(0.06, 0.95, 0.10), FVector(-27.0, 0.9, 39.0), 40.f}, L.Secs + 1.4f);
	}
	else if (L.Who == TEXT("Captain"))
	{
		if (Lines.IsValidIndex(At - 1) && Lines[At - 1].Cue == TEXT("Empty"))
		{
			// he understands what is missing
			Send(Captain, {}, 214.f);
			Cut({FVector(-32.5, -0.7, Eye - 0.06), FVector(-30.75, 0.45, Eye - 0.06), FVector(-32.1, -0.5, Eye - 0.05), FVector(-30.75, 0.45, Eye - 0.05), 32.f}, L.Secs);
		}
		else
		{
			// both of them, wide, small under the shelves
			Send(Captain, {}, 262.f);
			Cut({FVector(-35.4, 4.6, 40.9), FVector(-30.3, -0.6, 39.2), FVector(-35.0, 4.0, 40.7), FVector(-30.4, -0.6, 39.25), 46.f}, L.Secs);
		}
	}
	else if (L.Who == TEXT("Colonel"))
	{
		// from below: a man who is used to being obeyed
		Send(Colonel, {}, 78.f);
		Cut({FVector(-30.0, 0.9, 38.95), FVector(-30.55, -1.6, Eye - 0.05), FVector(-30.1, 0.7, 38.98), FVector(-30.55, -1.6, Eye - 0.02), 40.f}, L.Secs);
	}
}

void UDHShipScene::Send(FMan& M, std::initializer_list<FVector> Way, float Yaw, float Speed)
{
	M.Way = Way;
	M.Yaw = Yaw;
	M.Speed = Speed;
}

void UDHShipScene::Move(FMan& M, float DeltaTime)
{
	ADHFighter* F = M.Who.Get();
	if (!F || !Ship.IsValid())
	{
		return;
	}
	const FVector Here = Ship->ToShip(F->GetActorLocation());
	FVector Dir = FVector::ZeroVector;
	while (M.Way.Num())
	{
		const FVector To = M.Way[0] * 100. - Here;
		if (To.Size2D() > (M.Way.Num() > 1 ? 45. : 12.))
		{
			Dir = Ship->GetActorRotation().RotateVector(FVector(To.X, To.Y, 0.).GetSafeNormal());
			break;
		}
		M.Way.RemoveAt(0);
	}
	F->Fight->SetIntent(Dir);
	F->GetCharacterMovement()->MaxWalkSpeed = M.Speed;
	if (!Dir.IsNearlyZero())
	{
		F->AddMovementInput(Dir);
		F->SetActorRotation(FMath::RInterpConstantTo(F->GetActorRotation(), FRotator(0., Dir.Rotation().Yaw, 0.), DeltaTime, 260.f));
	}
	else
	{
		F->SetActorRotation(FMath::RInterpConstantTo(F->GetActorRotation(), FRotator(0., Ship->GetActorRotation().Yaw + M.Yaw, 0.), DeltaTime, 105.f));
	}
}

/** Nobody has recorded them: a murmur with the melody of speech, low for the old one, higher for the young one; muffled as long as she lies in the shaft. */
void UDHShipScene::Murmur(const FMan* M, float Secs)
{
	if (Voice)
	{
		Voice->FadeOut(0.12f, 0.f);
		Voice = nullptr;
	}
	if (!M || !M->Who.IsValid())
	{
		return;
	}
	if (USoundBase* S = FDHStock::Sound(M == &Colonel ? TEXT("SW_DH_VoiceOld") : TEXT("SW_DH_VoiceYoung")))
	{
		Voice = UGameplayStatics::SpawnSound2D(this, S, 0.42f, FMath::FRandRange(0.97f, 1.03f), FMath::FRandRange(0.f, 6.f), nullptr, false, true);
	}
}

// ---------------------------------------------------------------------------------------------- time
void UDHShipScene::Tick(float DeltaTime)
{
	using namespace DHShipStage;
	if (Part == EPart::None)
	{
		return;
	}
	if (!Ship.IsValid())
	{
		// the ship is gone, whatever the reason: give everything back
		Fade(1.f, 0.f, 0.3f);
		Finish();
		Part = EPart::None;
		return;
	}
	InPart += DeltaTime;
	APlayerController* PC = Player();
	if (Part == EPart::In || Part == EPart::Talk)
	{
		if (Part == EPart::In && InPart > 0.7f)
		{
			Part = EPart::Talk;
		}
		InLine += DeltaTime;
		const FLine& L = Lines[At];
		if (L.Cue == TEXT("Turn") && !bSecond && InLine > L.Secs * 0.55f)
		{
			// her eyes behind the bars
			bSecond = true;
			Cut({Slats + FVector(-0.5, -1.9, 0.25), Slats + FVector(0.02, 0.9, 0.02), Slats + FVector(-0.35, -1.35, 0.20), Slats + FVector(0.02, 0.9, 0.04), 30.f}, L.Secs * 0.5f);
		}
		if (Voice && InLine > L.Secs - 0.45f)
		{
			Voice->FadeOut(0.25f, 0.f);
			Voice = nullptr;
		}
		if (InLine >= L.Secs)
		{
			if (Lines.IsValidIndex(At + 1))
			{
				Begin(At + 1);
			}
			else
			{
				Part = EPart::Out;
				InPart = 0.f;
				Fade(0.f, 1.f, Out);
			}
		}
		SinceKey += DeltaTime;
		if (PC)
		{
			const bool bHeld = PC->IsInputKeyDown(EKeys::SpaceBar) || PC->IsInputKeyDown(EKeys::Gamepad_FaceButton_Bottom);
			if (bHeld || PC->WasInputKeyJustPressed(EKeys::AnyKey))
			{
				SinceKey = 0.f;
			}
			SkipHeld = bHeld ? SkipHeld + DeltaTime : 0.f;
			if (SkipHeld > HoldToSkip)
			{
				Skip();
			}
		}
	}
	else if (Part == EPart::Out && InPart > Out + 0.05f)
	{
		Part = EPart::Black;
		InPart = 0.f;
	}
	else if (Part == EPart::Black && InPart > Dark)
	{
		// her own view again, still in the dark; then whoever listens turns the ship round
		Finish();
		if (PC)
		{
			PC->SetViewTarget(PC->GetPawn());
		}
		Fade(1.f, 1.f, 0.1f);
		Part = EPart::Light;
		InPart = 0.f;
		UE_LOG(LogDHShipScene, Display, TEXT("black"));
		OnBlack.Broadcast();
		return;
	}
	else if (Part == EPart::Light)
	{
		if (InPart >= Rest && InPart - DeltaTime < Rest)
		{
			Fade(1.f, 0.f, ADHAirship::FadeIn - Rest);
		}
		if (InPart >= ADHAirship::FadeIn)
		{
			Part = EPart::None;
			if (PC && PC->GetPawn())
			{
				PC->GetPawn()->EnableInput(PC);
			}
			if (UDHStorySubsystem* S = UDHStorySubsystem::Get(this))
			{
				S->SetScene(false);
			}
			UE_LOG(LogDHShipScene, Display, TEXT("the scene is over"));
			OnSceneOver.Broadcast();
		}
		return;
	}
	Move(Colonel, DeltaTime);
	Move(Captain, DeltaTime);
	Look(DeltaTime);
}

FString UDHShipScene::Report() const
{
	static const TCHAR* Names[] = {TEXT("none"), TEXT("in"), TEXT("talk"), TEXT("out"), TEXT("black"), TEXT("light")};
	return FString::Printf(TEXT("scene: %s, line %d of %d, %.1f s"), Names[int32(Part)], At, Lines.Num(), InPart);
}

#undef LOCTEXT_NAMESPACE
