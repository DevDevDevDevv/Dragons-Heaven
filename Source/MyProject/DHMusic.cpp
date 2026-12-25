#include "DHMusic.h"

#include "DHAirship.h"
#include "DHMapSubsystem.h"
#include "DHMech.h"
#include "DHState.h"
#include "DHTitleSubsystem.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/WorldSettings.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "MediaPlayer.h"
#include "MediaSoundComponent.h"
#include "Misc/Paths.h"

float UDHMusicSubsystem::Volume = 0.3f;
static TAutoConsoleVariable<float> CVarMusic(TEXT("dh.Music"), 1.f, TEXT("Times the volume of the music from the settings; 0 for tests that record sounds."));

static TAutoConsoleVariable<FString> CVarMusicFolder(TEXT("dh.MusicFolder"), TEXT(""), TEXT("Another folder of songs, for tests; empty is Music beside the project."));

FString UDHMusicSubsystem::Folder()
{
	if (const FString Other = CVarMusicFolder.GetValueOnGameThread(); !Other.IsEmpty())
	{
		return FPaths::ConvertRelativePathToFull(FPaths::ProjectDir() / Other);
	}
	return FPaths::ConvertRelativePathToFull(FPaths::ProjectDir() / TEXT("Music"));
}

const TArray<FString>& UDHMusicSubsystem::Songs(const FString& Key)
{
	FList& L = Lists.FindOrAdd(Key);
	const double T = FPlatformTime::Seconds();
	if (T - L.When > 3.)
	{
		// looked at again and again: songs may be laid there while the game runs
		L.When = T;
		L.Files.Reset();
		const FString Dir = Key.IsEmpty() ? Folder() : Folder() / Key;
		IFileManager::Get().FindFiles(L.Files, *(Dir / TEXT("*.*")), true, false);
		L.Files.RemoveAll([&](const FString& F)
		{
			const FString X = FPaths::GetExtension(F).ToLower();
			return (X != TEXT("mp3") && X != TEXT("wav") && X != TEXT("m4a")) || Broken.Contains(Dir / F);
		});
		for (FString& F : L.Files)
		{
			F = Dir / F;
		}
	}
	return L.Files;
}

void UDHMusicSubsystem::Moment(TArray<FString, TInlineAllocator<4>>& Out)
{
	UWorld* W = GetWorld();
	if (UDHTitleSubsystem::Covers(W))
	{
		Out = {TEXT("Title"), FString()};
		return;
	}
	const APlayerController* PC = W->GetFirstPlayerController();
	const APawn* She = PC ? PC->GetPawn() : nullptr;
	if (!She)
	{
		return;
	}
	if (bFight)
	{
		if (She->IsA<ADHMech>())
		{
			Out.Add(TEXT("Mech fight"));
		}
		Out.Add(TEXT("Fight"));
	}
	const FVector At = She->GetActorLocation();
	const ADHAirship* Ship = ADHAirship::Get(this);
	const UDHMapSubsystem* Map = W->GetSubsystem<UDHMapSubsystem>();
	Out.Add(Ship && Ship->Holds(At, 300.f) ? TEXT("Airship") : Map && Map->InCity(FVector2D(At)) ? TEXT("City") : TEXT("Desert"));
	Out.Add(FString());
}

bool UDHMusicSubsystem::Ready()
{
	if (Sounds.Num() == 2 && Sounds[0] && Sounds[1])
	{
		return true;
	}
	AWorldSettings* Owner = GetWorld()->GetWorldSettings();
	if (!Owner)
	{
		return false;
	}
	for (int32 I = 0; I < 2; ++I)
	{
		UMediaPlayer* P = NewObject<UMediaPlayer>(this);
		P->PlayOnOpen = false;
		P->SetLooping(false);
		// Windows plays the files itself; it knows MP3 although its list of endings does not say so
		P->SetDesiredPlayerName(TEXT("WmfMedia"));
		UMediaSoundComponent* S = NewObject<UMediaSoundComponent>(Owner, NAME_None, RF_Transient);
		S->bAllowSpatialization = false;
		S->bIsUISound = true;
		S->bAlwaysPlay = true;
		S->bAutoActivate = false;
		S->PrimaryComponentTick.bTickEvenWhenPaused = true;
		S->RegisterComponentWithWorld(GetWorld());
		S->SetMediaPlayer(P);
		S->SetVolumeMultiplier(0.f);
		Players.Add(P);
		Sounds.Add(S);
	}
	return true;
}

void UDHMusicSubsystem::Close(int32 I)
{
	FDeck& D = Decks[I];
	if (D.bOpen && Players.IsValidIndex(I) && Players[I])
	{
		if (D.bRuns)
		{
			Left.Add(D.Key, {D.File, Players[I]->GetTime(), FPlatformTime::Seconds()});
		}
		Players[I]->Close();
		Sounds[I]->Stop();
	}
	D = FDeck();
}

void UDHMusicSubsystem::Start(const FString& Key, bool bGoOn)
{
	const TArray<FString>& All = Songs(Key);
	if (All.IsEmpty() || !Ready())
	{
		bQuiet = true;
		return;
	}
	FString File;
	FTimespan At = FTimespan::Zero();
	const FPlace* P = Left.Find(Key);
	if (bGoOn && P && All.Contains(P->File) && FPlatformTime::Seconds() - P->When < 900.)
	{
		File = P->File;
		At = P->At;
	}
	else
	{
		// every song once, then all of them anew, and never the same twice running
		TArray<FString>& Bag = Bags.FindOrAdd(Key);
		Bag.RemoveAll([&](const FString& F) { return !All.Contains(F); });
		if (Bag.IsEmpty())
		{
			Bag = All;
			for (int32 I = Bag.Num() - 1; I > 0; --I)
			{
				Bag.Swap(I, FMath::RandHelper(I + 1));
			}
			if (Bag.Num() > 1 && P && Bag.Last() == P->File)
			{
				Bag.Swap(0, Bag.Num() - 1);
			}
		}
		File = Bag.Pop();
	}
	Now = 1 - Now;
	Close(Now);
	FDeck& D = Decks[Now];
	D.Key = Key;
	D.File = File;
	D.At = At;
	D.bOpen = true;
	bQuiet = false;
	Players[Now]->OpenFile(File);
}

void UDHMusicSubsystem::Choose()
{
	TArray<FString, TInlineAllocator<4>> Try;
	Moment(Try);
	for (const FString& Key : Try)
	{
		if (!Songs(Key).IsEmpty())
		{
			if (bQuiet || !Decks[Now].bOpen || Decks[Now].Key != Key)
			{
				Fade = Key.EndsWith(TEXT("ight")) ? 0.8f : 3.f;
				Start(Key, true);
			}
			return;
		}
	}
	bQuiet = true;
}

void UDHMusicSubsystem::Tick(float Dt)
{
	Super::Tick(Dt);
	Dt = FMath::Min(Dt, 0.1f);
	const float Loud = Volume * CVarMusic.GetValueOnGameThread();
	if ((SinceLook += Dt) > 0.5f)
	{
		// a fight has to last a moment to change the song, and to be over for a while before the old one comes back
		const bool bIs = FDHState::InFight(this, 60.f);
		FightFor = bIs ? FightFor + SinceLook : 0.f;
		CalmFor = bIs ? 0.f : CalmFor + SinceLook;
		bFight = bFight ? CalmFor < 10.f : FightFor > 1.f;
		SinceLook = 0.f;
		if (Loud > 0.f)
		{
			Choose();
		}
		else
		{
			bQuiet = true;
		}
	}
	for (int32 I = 0; I < 2; ++I)
	{
		FDeck& D = Decks[I];
		if (!D.bOpen)
		{
			continue;
		}
		UMediaPlayer* P = Players[I];
		D.Since += Dt;
		const bool bMine = I == Now && !bQuiet;
		if (!D.bRuns)
		{
			if (!bMine)
			{
				Close(I);
			}
			else if (P->HasError() || D.Since > 10.f)
			{
				UE_LOG(LogTemp, Warning, TEXT("DHMusic: cannot play %s"), *FPaths::GetCleanFilename(D.File));
				Broken.Add(D.File);
				Lists.Reset();
				Close(I);
			}
			else if (P->IsReady())
			{
				P->Play();
				Sounds[I]->Start();
				D.bRuns = true;
				D.Since = 0.f;
			}
			continue;
		}
		// It goes on from the middle only once it runs: sent there before, Windows says it plays and stands at nought for ever.
		const double Clock = P->GetTime().GetTotalSeconds();
		if (Clock > 0.05 && D.At > FTimespan::FromSeconds(1.))
		{
			P->Seek(D.At);
			D.At = FTimespan::Zero();
			D.Stuck = 0.f;
			continue;
		}
		D.Stuck = Clock != D.Clock ? 0.f : D.Stuck + Dt;
		D.Clock = Clock;
		if (bMine && D.Stuck > 2.5f && P->IsPlaying())
		{
			UE_LOG(LogTemp, Warning, TEXT("DHMusic: %s stands still at %.1f s, from the beginning"), *FPaths::GetCleanFilename(D.File), Clock);
			P->Close();
			Sounds[I]->Stop();
			D.At = FTimespan::Zero();
			D.bRuns = false;
			D.Since = D.Stuck = D.Level = 0.f;
			P->OpenFile(D.File);
			continue;
		}
		D.Level = FMath::FInterpConstantTo(D.Level, bMine ? 1.f : 0.f, Dt, 1.f / Fade);
		Sounds[I]->SetVolumeMultiplier(FMath::Sin(D.Level * HALF_PI) * Loud);
		if (!bMine && D.Level <= 0.f)
		{
			Close(I);
		}
		else if (bMine && D.Since > 2.f && !P->IsPlaying())
		{
			// it is over: the next one of the same folder
			const FString Key = D.Key, File = D.File;
			Close(I);
			Left.Add(Key, {File, FTimespan::Zero(), 0.});
			Start(Key, false);
			break;
		}
	}
}

void UDHMusicSubsystem::Deinitialize()
{
	for (int32 I = 0; I < Players.Num(); ++I)
	{
		if (Players[I])
		{
			Players[I]->Close();
		}
	}
	Players.Reset();
	Sounds.Reset();
	// what a test has set must not stay in the editor: whoever plays next would hear nothing
	CVarMusic->Set(1.f, ECVF_SetByConsole);
	CVarMusicFolder->Set(TEXT(""), ECVF_SetByConsole);
	Super::Deinitialize();
}

FString UDHMusicSubsystem::Report() const
{
	const FDeck& D = Decks[Now];
	if (bQuiet || !D.bOpen)
	{
		return FString::Printf(TEXT("quiet, fight %d"), bFight);
	}
	return FString::Printf(TEXT("%s: %s, %s at %.1f of %.1f s, level %.2f, volume %.2f, fight %d, other %s"), D.Key.IsEmpty() ? TEXT("Music") : *D.Key, *FPaths::GetCleanFilename(D.File), D.bRuns ? TEXT("plays") : TEXT("opens"),
		Players[Now]->GetTime().GetTotalSeconds(), Players[Now]->GetDuration().GetTotalSeconds(), D.Level, Volume, bFight, Decks[1 - Now].bOpen ? *FPaths::GetCleanFilename(Decks[1 - Now].File) : TEXT("-"));
}
