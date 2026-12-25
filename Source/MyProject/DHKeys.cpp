#include "DHKeys.h"

#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Misc/ConfigCacheIni.h"

#define LOCTEXT_NAMESPACE "DHKeys"

static const TCHAR* DHKeySection = TEXT("DragonsHeaven.Keys");

FSimpleMulticastDelegate& FDHKeys::OnChanged()
{
	static FSimpleMulticastDelegate D;
	return D;
}

FText FDHKeys::GroupName(EDHKeyGroup Group)
{
	switch (Group)
	{
	case EDHKeyGroup::Move: return LOCTEXT("GMove", "Movement");
	case EDHKeyGroup::Combat: return LOCTEXT("GCombat", "Combat");
	case EDHKeyGroup::Melee: return LOCTEXT("GMelee", "Melee");
	case EDHKeyGroup::Guns: return LOCTEXT("GGuns", "Firearms");
	case EDHKeyGroup::Interact: return LOCTEXT("GInteract", "Interaction");
	case EDHKeyGroup::Vehicle: return LOCTEXT("GVehicle", "Vehicles");
	case EDHKeyGroup::Mech: return LOCTEXT("GMech", "Mech");
	case EDHKeyGroup::Boost: return LOCTEXT("GBoost", "Boost and jump");
	default: return LOCTEXT("GMenus", "Menus");
	}
}

TArray<FDHKeyAct>& FDHKeys::Table()
{
	static TArray<FDHKeyAct> T;
	if (T.Num())
	{
		return T;
	}
	T.SetNum(int32(EDHAct::Num));
	const auto Add = [](EDHAct A, const TCHAR* Id, const FText& Name, EDHKeyGroup G, uint8 Where, const FKey& Main, const FKey& Other = EKeys::Invalid, const FKey& Pad = EKeys::Invalid, uint8 PadWhere = 0)
	{
		FDHKeyAct& K = T[int32(A)];
		K.Act = A;
		K.Id = Id;
		K.Name = Name;
		K.Group = G;
		K.Where = Where;
		K.PadWhere = PadWhere ? PadWhere : Where;
		K.Default.Key[0] = Main;
		K.Default.Key[1] = Other;
		K.Default.Key[2] = Pad;
		K.Now = K.Default;
	};
	using namespace DHWhere;
	const EDHKeyGroup M = EDHKeyGroup::Move, C = EDHKeyGroup::Combat, E = EDHKeyGroup::Melee, G = EDHKeyGroup::Guns, V = EDHKeyGroup::Vehicle, W = EDHKeyGroup::Mech, B = EDHKeyGroup::Boost, U = EDHKeyGroup::Menus;
	Add(EDHAct::Forward, TEXT("Forward"), LOCTEXT("Forward", "Forward"), M, Foot, EKeys::W, EKeys::Up);
	Add(EDHAct::Back, TEXT("Back"), LOCTEXT("Back", "Back"), M, Foot, EKeys::S, EKeys::Down);
	Add(EDHAct::Left, TEXT("Left"), LOCTEXT("Left", "Left"), M, Foot, EKeys::A, EKeys::Left);
	Add(EDHAct::Right, TEXT("Right"), LOCTEXT("Right", "Right"), M, Foot, EKeys::D, EKeys::Right);
	Add(EDHAct::Sprint, TEXT("Sprint"), LOCTEXT("Sprint", "Sprint, held"), M, Foot, EKeys::LeftShift, EKeys::Invalid, EKeys::Gamepad_LeftThumbstick);
	Add(EDHAct::Walk, TEXT("Walk"), LOCTEXT("Walk", "Walk slowly, held"), M, Foot, EKeys::LeftControl);
	Add(EDHAct::Sneak, TEXT("Sneak"), LOCTEXT("Sneak", "Keep low, on and off"), M, Foot, EKeys::C);
	Add(EDHAct::Jump, TEXT("Jump"), LOCTEXT("Jump", "Jump"), M, Foot, EKeys::SpaceBar, EKeys::Invalid, EKeys::Gamepad_FaceButton_Bottom);

	Add(EDHAct::Lock, TEXT("Lock"), LOCTEXT("Lock", "Hold the view on an enemy"), C, Foot, EKeys::T, EKeys::Invalid, EKeys::Gamepad_RightThumbstick);
	Add(EDHAct::NextFoe, TEXT("NextFoe"), LOCTEXT("NextFoe", "Next enemy, or sweep the mouse aside"), C, Foot, EKeys::X);
	Add(EDHAct::LastFoe, TEXT("LastFoe"), LOCTEXT("LastFoe", "Previous enemy"), C, Foot, EKeys::Z);
	Add(EDHAct::Cover, TEXT("Cover"), LOCTEXT("Cover", "Take cover, and leave it again"), C, Foot, EKeys::Q, EKeys::Invalid, EKeys::Gamepad_LeftShoulder);
	Add(EDHAct::Shoulder, TEXT("Shoulder"), LOCTEXT("Shoulder", "Look over the other shoulder"), C, Foot, EKeys::V);
	Add(EDHAct::Dodge, TEXT("Dodge"), LOCTEXT("Roll", "Roll"), C, Foot, EKeys::LeftAlt, EKeys::Invalid, EKeys::Gamepad_FaceButton_Right);
	Add(EDHAct::Slot1, TEXT("Slot1"), LOCTEXT("Slot1", "Put weapons away"), C, Foot | Vehicle, EKeys::One);
	Add(EDHAct::Slot2, TEXT("Slot2"), LOCTEXT("Slot2", "Draw the first weapon"), C, Foot | Vehicle, EKeys::Two);
	Add(EDHAct::Slot3, TEXT("Slot3"), LOCTEXT("Slot3", "Draw the second weapon"), C, Foot | Vehicle, EKeys::Three);
	Add(EDHAct::Slot4, TEXT("Slot4"), LOCTEXT("Slot4", "Draw the third weapon"), C, Foot | Vehicle, EKeys::Four);
	Add(EDHAct::Slot5, TEXT("Slot5"), LOCTEXT("Slot5", "Draw the fourth weapon"), C, Foot | Vehicle, EKeys::Five);
	Add(EDHAct::NextArm, TEXT("NextArm"), LOCTEXT("NextArm", "Weapon wheel, onward"), C, Foot | Vehicle, EKeys::MouseScrollDown, EKeys::Invalid, EKeys::Gamepad_DPad_Right);
	Add(EDHAct::LastArm, TEXT("LastArm"), LOCTEXT("LastArm", "Weapon wheel, back"), C, Foot | Vehicle, EKeys::MouseScrollUp, EKeys::Invalid, EKeys::Gamepad_DPad_Left);
	Add(EDHAct::TakeArm, TEXT("TakeArm"), LOCTEXT("TakeArm", "Weapon wheel, take what is marked"), C, Foot | Vehicle, EKeys::MiddleMouseButton, EKeys::Invalid, EKeys::Gamepad_DPad_Up);

	Add(EDHAct::Strike, TEXT("Strike"), LOCTEXT("Strike", "Strike, again for a chain"), E, Hands, EKeys::LeftMouseButton, EKeys::Invalid, EKeys::Gamepad_RightShoulder);
	Add(EDHAct::Heavy, TEXT("Heavy"), LOCTEXT("Heavy", "Heavy blow, a kick when moving forward"), E, Foot, EKeys::E, EKeys::Invalid, EKeys::Gamepad_RightTrigger);
	Add(EDHAct::Guard, TEXT("Guard"), LOCTEXT("Guard", "Guard, held. Just in time it parries"), E, Hands, EKeys::RightMouseButton, EKeys::Invalid, EKeys::Gamepad_LeftTrigger);

	Add(EDHAct::Aim, TEXT("Aim"), LOCTEXT("Aim", "Aim, held"), G, Gun, EKeys::RightMouseButton, EKeys::Invalid, EKeys::Gamepad_LeftTrigger);
	Add(EDHAct::Fire, TEXT("Fire"), LOCTEXT("Fire", "Fire"), G, Gun, EKeys::LeftMouseButton, EKeys::Invalid, EKeys::Gamepad_RightShoulder);
	Add(EDHAct::Reload, TEXT("Reload"), LOCTEXT("ReloadGrab", "Reload. With empty hands: take hold and throw"), G, Foot | Vehicle, EKeys::R, EKeys::Invalid, EKeys::Gamepad_FaceButton_Left, Foot);

	Add(EDHAct::Use, TEXT("Use"), LOCTEXT("Use", "Talk, open, sit, sleep, lean, climb in or out"), EDHKeyGroup::Interact, DHWhere::All, EKeys::F, EKeys::Invalid, EKeys::Gamepad_FaceButton_Top);
	Add(EDHAct::Furnish, TEXT("Furnish"), LOCTEXT("Furnish", "Arrange the furniture, at home"), EDHKeyGroup::Interact, Foot, EKeys::B, EKeys::Invalid);

	Add(EDHAct::Drive, TEXT("Drive"), LOCTEXT("Drive", "Drive"), V, Vehicle, EKeys::W, EKeys::Up);
	Add(EDHAct::Reverse, TEXT("Reverse"), LOCTEXT("Reverse", "Reverse"), V, Vehicle, EKeys::S, EKeys::Down);
	Add(EDHAct::SteerLeft, TEXT("SteerLeft"), LOCTEXT("SteerLeft", "Steer left"), V, Vehicle, EKeys::A, EKeys::Left);
	Add(EDHAct::SteerRight, TEXT("SteerRight"), LOCTEXT("SteerRight", "Steer right"), V, Vehicle, EKeys::D, EKeys::Right);
	Add(EDHAct::Brake, TEXT("Brake"), LOCTEXT("Brake", "Brake"), V, Vehicle, EKeys::SpaceBar, EKeys::Invalid, EKeys::Gamepad_FaceButton_Right);
	Add(EDHAct::Rush, TEXT("Rush"), LOCTEXT("Rush", "Boost, held"), V, Vehicle, EKeys::LeftShift, EKeys::Invalid, EKeys::Gamepad_FaceButton_Left);
	Add(EDHAct::VehicleFire, TEXT("VehicleFire"), LOCTEXT("VehicleFire", "Fire the main gun"), V, Vehicle, EKeys::LeftMouseButton, EKeys::Invalid, EKeys::Gamepad_RightTrigger);
	Add(EDHAct::VehicleSecond, TEXT("VehicleSecond"), LOCTEXT("VehicleSecond", "Other guns, or your own from the saddle"), V, Vehicle, EKeys::RightMouseButton, EKeys::Invalid, EKeys::Gamepad_LeftTrigger);

	Add(EDHAct::March, TEXT("March"), LOCTEXT("March", "Forward"), W, Mech, EKeys::W, EKeys::Up);
	Add(EDHAct::MarchBack, TEXT("MarchBack"), LOCTEXT("MarchBack", "Back"), W, Mech, EKeys::S, EKeys::Down);
	Add(EDHAct::MarchLeft, TEXT("MarchLeft"), LOCTEXT("MarchLeft", "Left"), W, Mech, EKeys::A, EKeys::Left);
	Add(EDHAct::MarchRight, TEXT("MarchRight"), LOCTEXT("MarchRight", "Right"), W, Mech, EKeys::D, EKeys::Right);
	Add(EDHAct::MechMain, TEXT("MechMain"), LOCTEXT("MechMain", "Main weapon"), W, Mech, EKeys::LeftMouseButton, EKeys::Invalid, EKeys::Gamepad_RightTrigger);
	Add(EDHAct::MechSecond, TEXT("MechSecond"), LOCTEXT("MechSecond", "Second weapon"), W, Mech, EKeys::RightMouseButton, EKeys::Invalid, EKeys::Gamepad_LeftTrigger);
	Add(EDHAct::MechMissiles, TEXT("MechMissiles"), LOCTEXT("MechMissiles", "Missiles"), W, Mech, EKeys::Q, EKeys::Invalid, EKeys::Gamepad_RightShoulder);
	Add(EDHAct::MechMelee, TEXT("MechMelee"), LOCTEXT("MechMelee", "Strike; held and let go, the great blow"), W, Mech, EKeys::E, EKeys::Invalid, EKeys::Gamepad_LeftShoulder);
	Add(EDHAct::MechGuard, TEXT("MechGuard"), LOCTEXT("MechGuard", "Guard, held; tapped just in time it parries"), W, Mech, EKeys::R, EKeys::Invalid, EKeys::Gamepad_FaceButton_Left);
	Add(EDHAct::MechClash, TEXT("MechClash"), LOCTEXT("MechClash", "Push back in a clash, again and again"), W, DHWhere::Clash, EKeys::E, EKeys::Invalid, EKeys::Gamepad_FaceButton_Left);
	Add(EDHAct::MechDragon, TEXT("MechDragon"), LOCTEXT("MechDragon", "Dragon's Fire"), W, Mech, EKeys::X, EKeys::Invalid, EKeys::Gamepad_DPad_Up);
	Add(EDHAct::MechLock, TEXT("MechLock"), LOCTEXT("MechLock", "Hold the view on an enemy"), W, Mech, EKeys::T, EKeys::MiddleMouseButton, EKeys::Gamepad_RightThumbstick);
	Add(EDHAct::MechZoom, TEXT("MechZoom"), LOCTEXT("MechZoom", "Look closer, held"), W, Mech, EKeys::C, EKeys::Invalid, EKeys::Gamepad_DPad_Down);
	Add(EDHAct::MechShoulder, TEXT("MechShoulder"), LOCTEXT("MechShoulder", "Look over the other shoulder"), W, Mech, EKeys::V, EKeys::Invalid, EKeys::Gamepad_DPad_Right);

	Add(EDHAct::Boost, TEXT("Boost"), LOCTEXT("Boost", "Boost, held"), B, Mech, EKeys::LeftShift, EKeys::Invalid, EKeys::Gamepad_LeftThumbstick);
	Add(EDHAct::MechDodge, TEXT("MechDodge"), LOCTEXT("MechDodge", "Quick boost aside"), B, Mech, EKeys::LeftAlt, EKeys::Invalid, EKeys::Gamepad_FaceButton_Right);
	Add(EDHAct::MechJump, TEXT("MechJump"), LOCTEXT("MechJump", "Jump, held to hover"), B, Mech, EKeys::SpaceBar, EKeys::Invalid, EKeys::Gamepad_FaceButton_Bottom);

	// a pad has fewer buttons than a machine has weapons: there the watch is for those on foot or in a vehicle
	Add(EDHAct::Watch, TEXT("Watch"), LOCTEXT("Watch", "Wrist watch"), U, DHWhere::All, EKeys::I, EKeys::Invalid, EKeys::Gamepad_DPad_Down, Foot | Vehicle);
	Add(EDHAct::Map, TEXT("Map"), LOCTEXT("Map", "Map"), U, DHWhere::All, EKeys::N, EKeys::Invalid, EKeys::Gamepad_Special_Left);
	Add(EDHAct::Mouse, TEXT("Mouse"), LOCTEXT("Mouse", "Free the mouse for the small map"), U, DHWhere::All, EKeys::Tab);
	Add(EDHAct::Controls, TEXT("Controls"), LOCTEXT("Controls", "Controls, this sheet"), U, DHWhere::All, EKeys::K);
	Add(EDHAct::Settings, TEXT("Settings"), LOCTEXT("Settings", "Settings"), U, DHWhere::All, EKeys::M, EKeys::Invalid, EKeys::Gamepad_Special_Right);
	Add(EDHAct::FastPicture, TEXT("FastPicture"), LOCTEXT("FastPicture", "Faster picture, on and off"), U, DHWhere::All, EKeys::P);
	Add(EDHAct::Bench, TEXT("Bench"), LOCTEXT("Bench", "Combat test bench"), U, DHWhere::All, EKeys::F6);

	// what the player has changed
	for (FDHKeyAct& K : T)
	{
		check(K.Id);
		FString S;
		if (GConfig && GConfig->GetString(DHKeySection, K.Id, S, GGameUserSettingsIni))
		{
			TArray<FString> P;
			S.ParseIntoArray(P, TEXT(","), false);
			for (int32 I = 0; I < 3 && I < P.Num(); ++I)
			{
				const FKey Key(*P[I]);
				K.Now.Key[I] = Key.IsValid() ? Key : EKeys::Invalid;
			}
		}
	}
	return T;
}

const TArray<FDHKeyAct>& FDHKeys::All() { return Table(); }
const FDHKeyAct& FDHKeys::Of(EDHAct Act) { return Table()[int32(Act)]; }

bool FDHKeys::Down(const APlayerController* Player, EDHAct Act)
{
	for (const FKey& K : Of(Act).Now.Key)
	{
		if (Player && K.IsValid() && Player->IsInputKeyDown(K))
		{
			return true;
		}
	}
	return false;
}

bool FDHKeys::Hit(const APlayerController* Player, EDHAct Act)
{
	for (const FKey& K : Of(Act).Now.Key)
	{
		if (Player && K.IsValid() && Player->WasInputKeyJustPressed(K))
		{
			return true;
		}
	}
	return false;
}

float FDHKeys::Axis(const APlayerController* Player, EDHAct Plus, EDHAct Minus)
{
	return (Down(Player, Plus) ? 1.f : 0.f) - (Down(Player, Minus) ? 1.f : 0.f);
}

bool FDHKeys::Is(EDHAct Act, const FKey& Key)
{
	const FDHKeyBind& B = Of(Act).Now;
	return Key.IsValid() && (B.Key[0] == Key || B.Key[1] == Key || B.Key[2] == Key);
}

FText FDHKeys::Written(const FKey& Key)
{
	static const TMap<FKey, FText> Short = {
		{EKeys::LeftMouseButton, LOCTEXT("LMB", "Left mouse")}, {EKeys::RightMouseButton, LOCTEXT("RMB", "Right mouse")}, {EKeys::MiddleMouseButton, LOCTEXT("MMB", "Middle mouse")},
		{EKeys::ThumbMouseButton, LOCTEXT("TMB", "Thumb mouse")}, {EKeys::ThumbMouseButton2, LOCTEXT("TMB2", "Thumb mouse 2")},
		{EKeys::MouseScrollUp, LOCTEXT("WUp", "Wheel up")}, {EKeys::MouseScrollDown, LOCTEXT("WDown", "Wheel down")},
		{EKeys::LeftShift, LOCTEXT("Shift", "Shift")}, {EKeys::LeftControl, LOCTEXT("Ctrl", "Ctrl")}, {EKeys::LeftAlt, LOCTEXT("Alt", "Alt")}, {EKeys::SpaceBar, LOCTEXT("Space", "Space")},
		{EKeys::Gamepad_FaceButton_Bottom, INVTEXT("Pad A")}, {EKeys::Gamepad_FaceButton_Right, INVTEXT("Pad B")}, {EKeys::Gamepad_FaceButton_Left, INVTEXT("Pad X")}, {EKeys::Gamepad_FaceButton_Top, INVTEXT("Pad Y")},
		{EKeys::Gamepad_LeftShoulder, INVTEXT("Pad LB")}, {EKeys::Gamepad_RightShoulder, INVTEXT("Pad RB")}, {EKeys::Gamepad_LeftTrigger, INVTEXT("Pad LT")}, {EKeys::Gamepad_RightTrigger, INVTEXT("Pad RT")},
		{EKeys::Gamepad_LeftThumbstick, LOCTEXT("L3", "Left stick click")}, {EKeys::Gamepad_RightThumbstick, LOCTEXT("R3", "Right stick click")},
		{EKeys::Gamepad_DPad_Up, LOCTEXT("DU", "Cross up")}, {EKeys::Gamepad_DPad_Down, LOCTEXT("DD", "Cross down")}, {EKeys::Gamepad_DPad_Left, LOCTEXT("DL", "Cross left")}, {EKeys::Gamepad_DPad_Right, LOCTEXT("DR", "Cross right")},
		{EKeys::Gamepad_Special_Left, LOCTEXT("PView", "Pad View")}, {EKeys::Gamepad_Special_Right, LOCTEXT("PMenu", "Pad Menu")}};
	if (!Key.IsValid())
	{
		return INVTEXT("\x2013");
	}
	const FText* S = Short.Find(Key);
	return S ? *S : Key.GetDisplayName(false);
}

FText FDHKeys::Label(EDHAct Act)
{
	for (const FKey& K : Of(Act).Now.Key)
	{
		if (K.IsValid())
		{
			return Written(K);
		}
	}
	return LOCTEXT("None", "no key");
}

TArray<EDHAct> FDHKeys::Clashes(EDHAct Act, int32 Which, const FKey& Key)
{
	TArray<EDHAct> Out;
	if (!Key.IsValid())
	{
		return Out;
	}
	const FDHKeyAct& Mine = Of(Act);
	for (const FDHKeyAct& K : Table())
	{
		const bool bSame = Which == 2 ? K.Now.Key[2] == Key && (K.PadWhere & Mine.PadWhere) : (K.Now.Key[0] == Key || K.Now.Key[1] == Key) && (K.Where & Mine.Where);
		if (K.Act != Act && bSame)
		{
			Out.Add(K.Act);
		}
	}
	return Out;
}

bool FDHKeys::HasClash(EDHAct Act, int32 Which) { return Clashes(Act, Which, Of(Act).Now.Key[Which]).Num() > 0; }

bool FDHKeys::Allowed(int32 Which, const FKey& Key)
{
	if (!Key.IsValid() || Key.IsAxis1D() || Key.IsAxis2D() || Key.IsAxis3D() || Key.IsTouch() || Key.IsGesture() || (Which == 2) != Key.IsGamepadKey())
	{
		return false;
	}
	// Escape and Enter work the menus themselves; the Windows key and the console's never reach the game
	return Key != EKeys::Escape && Key != EKeys::Enter && Key != EKeys::LeftCommand && Key != EKeys::RightCommand && Key != EKeys::Tilde && Key != EKeys::F8 && Key != EKeys::F11;
}

void FDHKeys::Save(const FDHKeyAct& A)
{
	if (IsChanged(A.Act))
	{
		const auto Raw = [](const FKey& K) { return K.IsValid() ? K.GetFName().ToString() : FString(TEXT("None")); };
		GConfig->SetString(DHKeySection, A.Id, *FString::Printf(TEXT("%s,%s,%s"), *Raw(A.Now.Key[0]), *Raw(A.Now.Key[1]), *Raw(A.Now.Key[2])), GGameUserSettingsIni);
	}
	else
	{
		GConfig->RemoveKey(DHKeySection, A.Id, GGameUserSettingsIni);
	}
}

void FDHKeys::Set(EDHAct Act, int32 Which, const FKey& Key)
{
	FDHKeyAct& A = Table()[int32(Act)];
	if (Which < 0 || Which > 2 || (Key.IsValid() && !Allowed(Which, Key)))
	{
		return;
	}
	A.Now.Key[Which] = Key;
	Save(A);
	GConfig->Flush(false, GGameUserSettingsIni);
	OnChanged().Broadcast();
}

void FDHKeys::Restore(EDHAct Act)
{
	FDHKeyAct& A = Table()[int32(Act)];
	A.Now = A.Default;
	Save(A);
	GConfig->Flush(false, GGameUserSettingsIni);
	OnChanged().Broadcast();
}

static FAutoConsoleCommand DHKeysRestore(TEXT("dh.Keys.Restore"), TEXT("Puts every key back to what it was in the beginning."), FConsoleCommandDelegate::CreateStatic(&FDHKeys::RestoreAll));

void FDHKeys::RestoreAll()
{
	for (FDHKeyAct& A : Table())
	{
		A.Now = A.Default;
		Save(A);
	}
	GConfig->Flush(false, GGameUserSettingsIni);
	OnChanged().Broadcast();
}

bool FDHKeys::IsChanged(EDHAct Act)
{
	const FDHKeyAct& A = Of(Act);
	return A.Now.Key[0] != A.Default.Key[0] || A.Now.Key[1] != A.Default.Key[1] || A.Now.Key[2] != A.Default.Key[2];
}

#undef LOCTEXT_NAMESPACE
