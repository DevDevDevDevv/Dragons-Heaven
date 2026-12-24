// What is going on with the player at this moment, in one place, for whoever has to know before doing something of their own; and the few
// things that happen in the game that several systems want to hear of. Falls are told by FDHFeats, time by UDHSaveSubsystem.

#pragma once

#include "CoreMinimal.h"

class ADHAvocet;

struct MYPROJECT_API FDHState
{
	/** The player on foot, or nobody. */
	static ADHAvocet* OnFoot(const UObject* Context);
	/** She has been hit just now, holds somebody with the lock, or somebody who is after her is within so many metres. */
	static bool InFight(const UObject* Context, float Metres = 120.f);
	static bool OnMission(const UObject* Context);
	/** A sheet, the settings, the title, a talk: something else has the keys. */
	static bool HasKeysElsewhere(const UObject* Context);
	/** Why she cannot lie down to sleep now, for the player to read; empty when she can. */
	static FText WhyNotSleep(const UObject* Context);

	/** She has slept, and so many hours went by. The clock, the sky, the workshop and the people have moved on already. */
	DECLARE_MULTICAST_DELEGATE_OneParam(FHours, float);
	static FHours& OnSlept();
	/** She has come into one of her homes, or left it. Raised by whoever builds the homes. */
	DECLARE_MULTICAST_DELEGATE_TwoParams(FHome, FName /*Home*/, bool /*bInside*/);
	static FHome& OnHome();
};
