// Every key of the game in one table: what it does, where it counts, what it is set to now. Pawns, menus and the words on the screen
// all ask here, so a key changed in the controls menu is changed everywhere at once.

#pragma once

#include "CoreMinimal.h"
#include "InputCoreTypes.h"

class APlayerController;

/** The headings of the controls menu. */
enum class EDHKeyGroup : uint8 { Move, Combat, Melee, Guns, Interact, Vehicle, Mech, Boost, Menus, Num };

enum class EDHAct : uint8
{
	// on foot
	Forward, Back, Left, Right, Sprint, Walk, Sneak, Jump,
	Lock, NextFoe, LastFoe, Dodge, Slot1, Slot2, Slot3, Slot4, Slot5, NextArm, LastArm, TakeArm, Cover, Shoulder,
	Strike, Heavy, Guard,
	Aim, Fire, Reload,
	// with the world
	Use, Furnish,
	// hover vehicles
	Drive, Reverse, SteerLeft, SteerRight, Brake, Rush, VehicleFire, VehicleSecond,
	// machines on legs
	March, MarchBack, MarchLeft, MarchRight, MechMain, MechSecond, MechMissiles, MechMelee, MechGuard, MechDragon, MechLock, MechZoom, MechShoulder,
	// two machines locked in each other
	MechClash,
	Boost, MechDodge, MechJump,
	// anywhere
	Watch, Map, Mouse, Controls, Settings, FastPicture, Bench,
	Num
};

/** Where a key counts. Two actions may share a key as long as they never count at the same time. */
namespace DHWhere
{
	enum : uint8 { Hands = 1, Gun = 2, Foot = 3, Vehicle = 4, Mech = 8, All = 15, Clash = 16 };
}

struct FDHKeyBind
{
	/** The key, a second one, and the button of a gamepad. Any of them may be none. */
	FKey Key[3];
};

struct FDHKeyAct
{
	EDHAct Act = EDHAct::Num;
	const TCHAR* Id = nullptr;
	FText Name;
	EDHKeyGroup Group = EDHKeyGroup::Move;
	uint8 Where = 0, PadWhere = 0;
	FDHKeyBind Default, Now;
};

class MYPROJECT_API FDHKeys
{
public:
	static const TArray<FDHKeyAct>& All();
	static const FDHKeyAct& Of(EDHAct Act);
	static FText GroupName(EDHKeyGroup Group);

	static bool Down(const APlayerController* Player, EDHAct Act);
	static bool Hit(const APlayerController* Player, EDHAct Act);
	/** 1, 0 or -1 from a pair of keys. */
	static float Axis(const APlayerController* Player, EDHAct Plus, EDHAct Minus);
	/** For keys that are heard before the pawn hears them. */
	static bool Is(EDHAct Act, const FKey& Key);

	/** The key as it is written on the screen: "F", "Shift", "Left mouse". */
	static FText Label(EDHAct Act);
	static FText Written(const FKey& Key);

	/** Which other actions already use this key at a time when this one counts. */
	static TArray<EDHAct> Clashes(EDHAct Act, int32 Which, const FKey& Key);
	/** All clashes in the table as it stands. */
	static bool HasClash(EDHAct Act, int32 Which);
	/** False for a key that cannot be used: the ones menus need, or a gamepad button in a keyboard's place. */
	static bool Allowed(int32 Which, const FKey& Key);
	static void Set(EDHAct Act, int32 Which, const FKey& Key);
	static void Restore(EDHAct Act);
	static void RestoreAll();
	static bool IsChanged(EDHAct Act);
	/** Raised whenever a key has been changed. */
	static FSimpleMulticastDelegate& OnChanged();

private:
	static TArray<FDHKeyAct>& Table();
	static void Save(const FDHKeyAct& A);
};
