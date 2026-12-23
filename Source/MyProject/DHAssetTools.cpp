#include "DHAssetTools.h"

#include "Engine/Engine.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"

TArray<float> UDHAssetTools::SetLodScreenSizes(USkeletalMesh* Mesh, const TArray<float>& Sizes)
{
	TArray<float> Now;
#if WITH_EDITOR
	if (Mesh)
	{
		Mesh->Modify();
		for (int32 i = 0; i < Mesh->GetLODNum(); ++i)
		{
			FSkeletalMeshLODInfo* L = Mesh->GetLODInfo(i);
			if (Sizes.IsValidIndex(i))
			{
				L->ScreenSize.Default = Sizes[i];
				L->LODHysteresis = FMath::Min(0.02f, Sizes[i] * 0.06f);
			}
			Now.Add(L->ScreenSize.Default);
		}
		Mesh->PostEditChange();
		Mesh->MarkPackageDirty();
	}
#endif
	return Now;
}

AActor* UDHAssetTools::SpawnInPlay(const UObject* Context, TSubclassOf<AActor> Class, const FTransform& At)
{
	UWorld* W = GEngine->GetWorldFromContextObject(Context, EGetWorldErrorMode::LogAndReturnNull);
	FActorSpawnParameters P;
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	return W && Class ? W->SpawnActor<AActor>(Class, At, P) : nullptr;
}
