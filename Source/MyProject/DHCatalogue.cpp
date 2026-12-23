#include "DHCatalogue.h"

#include "JsonObjectConverter.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

DEFINE_LOG_CATEGORY_STATIC(LogDHCatalogue, Log, All);

bool FDHCatalogue::Read(const TCHAR* File, const UScriptStruct* Kind, void* Into)
{
	const FString Path = FPaths::ProjectContentDir() / TEXT("DragonsHeaven/Data") / File;
	FString Text;
	TSharedPtr<FJsonObject> Json;
	if (!FFileHelper::LoadFileToString(Text, *Path) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Json) || !Json.IsValid())
	{
		UE_LOG(LogDHCatalogue, Error, TEXT("%s is missing or is not JSON"), *Path);
		return false;
	}
	FText Why;
	if (!FJsonObjectConverter::JsonObjectToUStruct(Json.ToSharedRef(), Kind, Into, 0, 0, false, &Why))
	{
		UE_LOG(LogDHCatalogue, Error, TEXT("%s: %s"), *Path, *Why.ToString());
		return false;
	}
	return true;
}

const FDHCatalogue& FDHCatalogue::Get()
{
	static FDHCatalogue C;
	static bool bRead = false;
	if (!bRead)
	{
		bRead = true;
		Read(TEXT("catalogue.json"), StaticStruct(), &C);
		// a name written wrongly would show up much later, as a part nobody can build
		for (const FDHPartDef& P : C.Parts)
		{
			if (!C.Slot(P.Slot) || !C.Machine(P.Machine) || (!P.Research.IsNone() && !C.Project(P.Research)))
			{
				UE_LOG(LogDHCatalogue, Error, TEXT("The part %s names a slot, a machine or a project that is not there"), *P.Id.ToString());
			}
			for (const TPair<FName, int32>& N : P.Needs)
			{
				if (!C.Item(N.Key))
				{
					UE_LOG(LogDHCatalogue, Error, TEXT("The part %s needs %s, which is not an item"), *P.Id.ToString(), *N.Key.ToString());
				}
			}
		}
		for (const FDHResearchDef& R : C.Research)
		{
			for (const FName N : R.Needs)
			{
				if (!C.Project(N))
				{
					UE_LOG(LogDHCatalogue, Error, TEXT("The project %s needs %s, which is not a project"), *R.Id.ToString(), *N.ToString());
				}
			}
		}
	}
	return C;
}
