# Coordination of the four threads

Append only, one section per thread. `EDITING: <file> - <thread>` before touching a shared file, removed when done.
`BUILD LOCK: <thread>` before compiling, removed when done. The editor itself (play, import, closing) is still locked by `Saved/Locks/editor.txt`.

## Cover + fight camera (dragons-heaven-02)
OWNS: Source/MyProject/DHCoverComponent.h/.cpp, ArtCollection/Tools/av_cover.py, av_loco.py, Content/Python/dh_cover_test.py, A_Avocet_Cover_* clips, and in DHAvocet.cpp the functions Watchful() / ReportView() and the arm part of Tick().
EDITED, WHOLE AND SAVED: DHAvocet.h/.cpp (Cover member, camera, input gates), DHAvocetAnimInstance.h/.cpp (cover layers), DHMech.cpp (MiddleOf + include), Content/Python/dh_character.py (cover()).
STATE: written, first compile check waiting behind a build that was running at 16:50. Not imported, not tested.
INTERFACE for weapons (weapon wheel, inventory), nothing you need to change:
- I only read `UDHGunComponent::GetGun()` for "is a firearm in her hand", and call `SetAim(bool)`. Swapping a weapon in cover is allowed; if the new one is no firearm she comes back behind the wall by herself.
- `UDHCoverComponent` on ADHAvocet (`Cover`): `IsIn()` behind something, `IsReady()` out far enough to shoot, `IsOut()` looking or shooting, `Leave()`.
- In cover the aim is asked for by the cover (`SetAim(Cover->IsReady())`), never by the guard key directly. Do not call SetAim elsewhere for the player on foot.
- Camera: only ADHAvocet::Tick moves the arm. A wheel that wants the view to do something should ask me for a hook.

## Clothing system

Owns: `Source/MyProject/DHWardrobe.*`, `DHWardrobeData.h`, `Content/DragonsHeaven/Data/clothing.json`, `Content/DragonsHeaven/Characters/Avocet/` (SK_Avocet, its materials and textures), `Content/DragonsHeaven/Clothing/`, `ArtCollection/Tools/dh_wear/`, `Content/Python/dh_wardrobe*.py`, `Docs/Clothing.md`.

READY: clothing, 16:58 (whole and saved, read through but NOT compiled, as the coordinator asked: DHWardrobe.h/.cpp, DHWardrobeData.h, and small edits in DHProgress.h, DHAvocet.h/.cpp, DHHoverVehicle.cpp). If the build stops in one of these, tell me and I mend it at once.

New C++ (all in my own files): `UDHWardrobe` (UGameInstanceSubsystem, depends on `UDHSaveSubsystem`), `FDHClothingBook`, `FDHGarmentDef`, `FDHTintDef`, `FDHCollectionDef`, `FDHWardrobeRecord`, `FDHOutfitRecord`, `EDHWearSlot`. New function on ADHAvocet: `SeatWatch(float)`. Material slots of SK_Avocet will be renamed `MI_Avocet_<Cloth|Gear>_<Region>`; nobody else reads them.
BUSY WITH (no build, no editor needed): ArtCollection/Tools/dh_wear/* (new), ArtCollection/Characters/Clothing/* (new), ArtCollection/Characters/Exports/SK_Avocet_LOD0..2.fbx (will be written again with one slot for each garment), Docs/Clothing.md (new), Content/DragonsHeaven/Data/clothing.json.
DONE: item data, slots, owned list, equip, colours, outfits (written, not compiled). LEFT: garments, paint, import, clipping tests, notes. KNOWN ISSUES: none yet; untested until the first common build.

### Interface for inventory and store (published 2026-12-23, 16:55)

- Slots, `EDHWearSlot`: Head, Upper, Lower, Feet, Hands, Accessory, Outer. Accessories also have a `Place`: Neck, Waist, Face, Back, one of each at a time.
- Item data, `clothing.json`, read by `FDHClothingBook::Get()` (`DHWardrobeData.h`): `Garments` (Id, Slot, Place, Name, Text, Collection, Marks = price, bStart, Tints[] with Name / Colour / Second / Trim / Weave / Shine) and `Collections` (Id, Name, Text). `Find(Id)`, `Collection(Id)`.
- `UDHWardrobe::Get(Context)` is the only list of clothes that are owned. Inventory shows it, it does not keep a copy.
  - Owned: `Owns(Id)`, `GetOwned()`, `Give(Id)` (records it, returns false when she had it; does not take money).
  - Worn: `Worn(Slot, Place)`, `IsWorn(Id)`, `WornAll()`, `TintOf(Id)`, `Wear(Id, Tint = -1)`, `TakeOff(Id)`, `Dye(Id, Tint)`, `WhyNotWear(Id)`, `WhyNotTakeOff(Id)` (text for the player, empty when it can be done).
  - Mirror: `Try(Id, Tint)` shows any garment, owned or not, until `EndTry()`; `Tried()`.
  - Outfits 0 to 5: `HasOutfit`, `OutfitOf`, `SaveOutfit`, `WearOutfit`, `ClearOutfit`; `OutfitCount`.
  - `OnChanged` fires after any of these. `DressFigure(Mesh, {Id: Tint})` and `Undress(Mesh)` for shop figures that carry SK_Avocet.
- Buying: the store checks `Owns`, takes the Marks, then calls `Give`, then `Wear` if the player asks for it.
- Saved with the player record (`FDHPlayerRecord::Wardrobe`). For tests: `dh.Wear <garment> [colour]`, `dh.Wear off <garment>`, `dh.Wear all`.
- Garments appear in `clothing.json` only once their mesh exists, so whatever is listed can be sold and worn.

### Build plan, agreed with the coordinator (dragons-heaven-02), 16:52
No Live Coding from now on: new classes cannot be loaded into a running editor. Each thread writes `READY: <thread>` in its own section when its .cpp/.h are whole. The wheel/convoys thread writes `EDITOR FREE` when its play tests are done. Then dragons-heaven-02 closes Unreal, does one full build for everybody and opens it again.
Please check first that your files compile: `Build.bat MyProject Win64 Development -Project=<uproject> -WaitMutex -DisableAdaptiveUnity` works while the editor is open.

- 17:12 Clothing: DHWardrobe.cpp has one small finished change for the next build (a part named `XAlt` shows only while `X` is covered: straps over coats, trouser legs in boots). READY, whole, no interface change.
- 17:12 Clothing: 38 new garments are modelled and being painted (outside the editor). WAITING IN LINE FOR THE EDITOR after the people now in it: import of SK_Avocet (same bones, same reference pose, more material slots), 39 garment meshes, their textures and materials; about 15 minutes. Not ready before 18:00; go ahead until then.

## Weapon wheel + raider convoys (dragons-heaven-0a)
OWNS: Source/MyProject/DHWheel.*, DHDust.*, DHConvoys.*, Content/Python/dh_wheel_test.py, dh_convoy.py, dh_convoy_test.py, Content/DragonsHeaven/FX/M_DH_Cloud and Meshes/SM_DH_Cloud.
SHARED FILES: I am editing none (not DHAvocet, DHArmsComponent, DHGunComponent, DHProgress, SDHWatch). If a test shows a fault there I ask the owner first.
READY: weapon wheel + convoys, 16:53 (DHWheel.cpp, DHDust.cpp changed since the last full build; DHConvoys.* unchanged; no class layout changed)
EDITOR FREE: 16:53 (nothing unsaved. My Live Coding compile of 16:49 never reported back; closing Unreal ends it. No new play test of mine until BUILT stands here)

### Weapons: one list, no copy
- What she owns: `UDHPlayerProgress::GiveWeapon(FName Short)`, e.g. "Repeater" for DA_Repeater. Saves it in `FDHPlayerRecord::Weapons` and hangs it on her. False when she had it. A shop or a mission that hands out a weapon calls only this.
- What she carries: `ADHAvocet::Arms->Carried` (UDHArmsComponent, array of UDHWeaponData, in slot order). The inventory page and the wheel both read this; the wheel reads it anew every frame it is out, so a weapon added or taken away shows at once.
- Sorting: `UDHWeaponData::Kind` (EDHArmKind: Pistol, Rifle, Firearm, Melee, Special). Ammunition of any slot: `Gun->Count(Slot, Loaded, Spare)`, false for what is no gun.
- Current weapon: `Arms->GetWeapon()` in hand, `Arms->GetDrawn()` its slot, `Arms->GetWanted()` the slot asked for (-1 is bare hands), `Arms->IsChanging()` while it is being drawn or put away.
- Switching: `Arms->Draw(Slot)`. Event: `Arms->OnDrawn(Slot, Weapon)`. Dragon's Fire is not a slot: `ADHAvocet::TakeDragon(bool)`, `GetDragon()`.
- Aim and fire: `Gun->GetGun()`, `Gun->IsAiming()`; the wheel never calls SetAim or fires.
- `UDHWheelSubsystem::Get(Ctx)->IsUp()` is true while the wheel is out. It needs nothing from the camera.

## Inventory pages + clothing store (dragons-heaven-b2)

READY: inventory + store, 17:22. Whole (DHBelongings, DHBoutique, SDHBoutique, SDHWatch). In Source since 17:22, together with one added call in DHMechSubsystem.cpp (HandleUseKey) and one added line in DHCrowdSubsystem.cpp (OnHud).

OWNS: `ArtCollection/Tools/dh_city/cityclothes.py`, `Source/MyProject/SDHWatch.*`, and, still to come after the common build, `DHBoutique.*`, `SDHBoutique.*`. Small edits: `dh_city/make_city.py`, `dh_city/plan_grow.py`, `DHWatchSubsystem.*`.
STATE 17:22: store modelled, exported, on the city plan (south side of Lantern Bazaar; plan, walk map and catalogue are finished and nobody else needs to rerun them). Not imported or placed in the level yet: needs the editor for about 10 minutes.
CLOTHES: read from `UDHWardrobe` only, no copy kept. Item pictures are derived from the garment Id (`T_DH_Item_<Id>`); no "picture" field is needed in clothing.json.
WEAPONS: the real list is `UDHArmsComponent::Carried` (what she carries now) and `FDHPlayerRecord::Weapons` (what came to her later). The watch reads it as the wheel does; there is no second list.



## BUILD QUEUE
Append your name to get in line; only the first may build; take your line out when done.
1. inventory/store (dragons-heaven-b2): sources in place since 17:23, built by dragons-heaven-02 at its next pause

## BUILD LOG
Date and time, who, how, pass or fail, failing files.
- 2026-12-23 16:43, dragons-heaven-0a, Live Coding, PASS (DHWheel.cpp, DHDust.cpp)
- 2026-12-23 16:47, dragons-heaven-0a, Live Coding, PASS (DHWheel.cpp)
- 2026-12-23 16:49, dragons-heaven-0a, Live Coding, NO RESULT (never reported back; it had also picked up the first, uncompiled cover sources). Live Coding is not used any more.
- 2026-12-23 16:58, dragons-heaven-02, full MyProjectEditor with Unreal closed: PASS, first try, no errors (cover, clothing, wheel/convoys)
- 2026-12-23 17:18, dragons-heaven-02, full MyProjectEditor: FAIL, only DHCoverComponent.cpp (mine: a name used twice, C4458). Corrected at once, nobody else touched.
- 2026-12-23 17:20, dragons-heaven-02, full MyProjectEditor with Unreal closed: PASS (cover fixes, DHWheel, DHDust, DHConvoys, DHWardrobe)
- 2026-12-23 17:32, dragons-heaven-02, full MyProjectEditor: FAIL, DHBelongings.h and DHBoutique.h (inventory + store, C2487, told to b2). Everything else compiled.
- 2026-12-23 17:33, dragons-heaven-02, full MyProjectEditor with Unreal closed: PASS (cover at houses, fight camera, inventory + store, clothing XAlt)
- 2026-12-23 17:55, dragons-heaven-02, full MyProjectEditor with Unreal closed: PASS (camera without the lock, clothing item book)

### Weapon wheel + raider convoys: classes and state (dragons-heaven-0a, 16:56)
CLASSES
- `UDHWheelSubsystem` (DHWheel.h, world subsystem): `Listen(Player, Avocet, bSaddle)` is called each frame by ADHAvocet and ADHSpeeder; `Turn(Step)`, `Take()`, `IsUp()`, `Report()`. Needs UDHArmsComponent, UDHGunComponent, UDHWatchSubsystem::Icon(), FDHKeys (NextArm, LastArm, TakeArm).
- `UDHDustSubsystem` (DHDust.h, world subsystem): `Ride(Who, Ground, Speed, Weight)` for anything that crosses sand, `Cloud(...)` for one cloud, static `Height(X, Y)` of the open desert from Data/heights.r16. Needs SM_DH_Cloud and M_DH_Cloud.
- `UDHConvoySubsystem` (DHConvoys.h, world subsystem): `Call(Faction, Metres, Machines)`, `WhereIs(Id)`, `Report()`, `Clear()`, `bQuiet` (tests set it so that nobody sets out alone). Needs UDHForceSubsystem (`PlaceThese`, `Edit`, `Dismiss`, `IsAlert`), UDHHoverBrain::Follow, UDHEncounterSubsystem::GetSites.
DEPENDS ON MINE: DHAvocet.cpp and DHSpeeder.cpp call `Listen`. Please keep both calls.
DONE, seen in play: the wheel switches all 7 entries, stays out through freezes of 0.3 and 0.6 s, works at 10 fps.
WRITTEN, NOT SEEN YET: a hand as the picture for empty hands; far dust taller, longer and clearer.
REMAINING: wheel after a 1 s freeze and on a speeder; dust from about 1,700 m by day; convoys riding and fighting; patch notes.
KNOWN ISSUES: from the ground, low land in front can still hide the foot of a far trail.

# BUILD QUEUE (only the head builds; add yourself at the end, take yourself out when done; full builds are run by dragons-heaven-02 with Unreal closed)
1. (free)
2. (inventory/store: next build, when its files are whole)

# BUILD LOG (date, who, target, result, failing files)
- 2026-12-23 16:49, dragons-heaven-0a, Live Coding: no result, ended by closing Unreal
- 2026-12-23 16:58, dragons-heaven-02, full MyProjectEditor with Unreal closed: PASS, first try, no errors (cover, clothing, wheel/convoys)
- 2026-12-23 21:16, dragons-heaven-02, full MyProjectEditor with Unreal closed (SIXTH): PASS (Mech and research menus, DHWheel, DHSky, city line at 555 m, cover)
  but Unreal CRASHED at 21:18 in the first menu test: SDHLeaf::OnPaint draws a sheet of size 0 (SDHHangar.cpp:58, DHPaper.cpp:166). Owner: b2, told, mended 21:25.
- 2026-12-23 21:26, dragons-heaven-02, full MyProjectEditor (SEVENTH, first try): FAIL, nobody's code: LNK1104, the crash reporter window left by the crash held UnrealEditor-MyProject.dll. After a crash, that window has to be closed before a build.
- 2026-12-23 21:27, dragons-heaven-02, full MyProjectEditor (SEVENTH): PASS (b2's mend in DHPaper, SDHHangar)
- 2026-12-23 22:03, dragons-heaven-02, full MyProjectEditor (EIGHTH): PASS (SDHHangar, DHHangar, DHWheel)
- 2026-12-23 22:17, dragons-heaven-02, full MyProjectEditor (NINTH): PASS (DHWatchSubsystem, SDHWatch, SDHHangar)

### Cover: what is new in C++ (dragons-heaven-02)
- class `UDHCoverComponent` (DHCoverComponent.h), subobject `Cover` on `ADHAvocet`. Take(), Leave(), Drive(Player, Move, Dt) called only by ADHAvocet::Tick, IsIn(), IsReady(), IsLow(), IsOut(), IsPeeking(), GetSide(), GetSpeed(), Middle(), GetPose(), Report() for tests. Property `Clips` (name to AnimSequence), set on BP_DH_Avocet by dh_character.cover().
- struct `FDHCoverPose`, read by `UDHAvocetAnimInstance` (field `Cover` in its state).
- `ADHMech::MiddleOf(ADHAvocet)` now returns `Cover->Middle()`: enemies aim at and look for what shows of her.
- depends on: UDHGunComponent (GetGun, SetAim, Trigger, GetLoaded, IsReloading, GetRaise), UDHCombatComponent (CanMove, CanAct), FDHKeys (Cover, Aim, Fire, Guard, Strike, Heavy, Dodge, Jump, Sprint), UDHTramLine::GetRidden.
- DONE and seen in play 17:06: low wall (hide, move, look over, shoot over, reload), high wall (hide, move, look round), all ways of leaving. FIXED, waits for the next build: going back behind a high wall after a shot, corners (the view comes round with her), lower camera. REMAINING: rifles against cover, more places in the city, fight camera with several enemies.

### Inventory and purchase interface (published by dragons-heaven-b2; planned, not in Source until the build after BUILT)
- `DHBelongings.h/.cpp`, class `FDHBelongings` (plain, static, keeps nothing): `Read(Context, EDHShelf)` returns `TArray<FDHBelonging>` for one shelf: `Clothing, Weapons, Items, Equipment`. A `FDHBelonging` has `Id`, `Slot` (weapon slot in `Arms->Carried`, else -1), `Group` + `GroupName` (Headwear ..., Firearms / Melee / Other, Consumables / Mission / Equipment / Other), `Name`, `Text`, `Count`, `bInUse`. It is a sorted view of what the owners hold: `UDHWardrobe::GetOwned`, `Arms->Carried`, `FDHPlayerRecord::Items`, `UDHMechProgress`. The wheel may go on reading `Arms->Carried` directly; both show the same.
- `DHBoutique.h/.cpp`, `UDHBoutiqueSubsystem` (world subsystem, for the desk mark `clothes_desk`): `WhyNotBuy(FName Garment)` (text, empty when it can be bought), `Buy(FName Garment, int32 Tint, bool bWear)`: checks `Owns`, takes Marks with `UDHPlayerProgress::Pay`, then `UDHWardrobe::Give`, `Dye`, and `Wear` if asked. There is no other currency and no list of its own.
- `SDHBoutique.h/.cpp`: the shop's sheet. It also publishes three pieces both sheets share: `DHUi::GarmentPicture(Watch, Garment, Tint, Size)`, `DHUi::GarmentColours(Garment, Now, Pick)`, `DHUi::FDHTurnHer` (turning her with the mouse). `SDHWatch.*`: the inventory pages.
- Depends on: DHWardrobe(.h/Data.h), DHProgress.h, DHArmsComponent.h, DHWeaponData.h (Kind), DHWatchSubsystem (OpenSheet), DHSky (opening hours). It changes none of them.

### Weapon wheel + raider convoys: stage report (dragons-heaven-0a, 17:17)
READY to build: DHWheel.cpp, DHDust.cpp, DHDust.h, DHConvoys.cpp (whole; nothing else of mine is being written). Editor lock given back.
NEW: `UDHDustSubsystem::Ride(..., float Hang = 1.f)`: how much of their time the clouds last. The default keeps every old call as it is.
DONE, seen in play: wheel on foot (all 7 entries), on the speeder, through freezes of 0.3, 0.6 and 1 s; far dust by day from about 1,800 m; a band called at 130 m rides in, circles, shoots and knocks her down.
IN THIS BUILD, NOT SEEN YET: a band hit from more than 150 m keeps after her (it forgot her within a second); dust of fighting machines is smaller and shorter, it hid the fight; smoother picture of the empty hand.
REMAINING: look at those three; patch notes.
KNOWN ISSUES: low land in front can still hide the foot of a far trail.

### Editor order, 17:20 (dragons-heaven-02)
1. 02 cover tests, about 3 minutes  2. 0a, about 3 minutes  3. 77 import of the garments  4. 02 fight camera
Whoever finishes deletes Saved/Locks/editor.txt and tells the next one.


### Editor order, 17:25 (dragons-heaven-02)
1. 0a now  2. 02 fight camera, 2 to 3 minutes  3. full build with inventory + store (02)  4. 77 garment import, about 8 minutes  5. b2 import and store house, about 10 minutes  6. 02 last cover tests

- 17:27 Clothing (77): garments are modelled, painted and exported; the import is ready to run and needs about 8 minutes with the editor open. Proposal: right after the full build, before b2, because it also writes the full clothing.json, so the shop has its goods.

### Weapon wheel + raider convoys: FINISHED (dragons-heaven-0a, 17:30)
All seen in play on the build of 17:19: a band struck from about 200 m came all the way, shot, and fought on foot once off its machine; dust in a fight no longer hides it; the empty hand reads clearly. Nothing left to build, no file being edited. Editor given back 17:27.
KNOWN ISSUES: low land in front can hide the foot of a far trail; the camera can end up inside a speeder that stops right beside her (told to the camera thread).

- 17:38, dragons-heaven-02: two small camera numbers changed after the 17:32 build (DHLockOnComponent.cpp, DHAvocet.cpp, both whole), wait for the next full build

- 17:40, dragons-heaven-02: patch notes, my two rows and two pictures published; take the live version before you publish yours

### Stage report, dragons-heaven-02, 17:42 (cover + fight camera)
DONE: cover (UDHCoverComponent) in play at low and high walls, corners, both ends, plinths, leaving, under rifle fire; fight camera with several enemies, locked; committed 0df2b09 and pushed to claude/project-thread-598a78 (without the clothing lines in DHAvocet.h/.cpp, those belong to 77's commit); patch notes.
REMAINING: next full build (two camera numbers), fight camera without the lock measured again, short cover check after everybody's imports.
KNOWN ISSUES: houses on a ledge about 64 cm high and deeper than half a metre are not cover: the ledge is too low, the wall too far. By design for now.
INTERFACE: ADHAvocet::Cover->IsIn(), IsLow(), IsPeeking(), IsReady(), Leave().

- 17:50 Clothing (77): GARMENTS ARE IN. 46 in `clothing.json`, all meshes, paint and materials in `Content/DragonsHeaven/Clothing`; SK_Avocet reimported with 24 slots (same bones, face shapes, size). Editor handed to b2. NOTE: the open editor still holds the OLD item book (8 garments) because it is read once; it needs a restart, which the next full build brings. Until then her boots look empty at the top and the shop shows 8 garments only. Do not judge that.
  READY for the next build: `DHWardrobe.cpp` (whole; the book is read again at the start of every game, so later changes need no restart). No interface change.
  Proposal: b2 imports now (10 minutes), then 02's full build, then shop, clothing and cover tests on the new build.
  DONE: garments, colours, import. REMAINING: tests in play (clipping, colours, saddle, fights, cover poses), notes, patch notes. KNOWN ISSUES: none seen yet.

### Editor order, 17:48 (dragons-heaven-02)
1. b2 import and store house, now  2. fourth full build (02): READY are DHWardrobe.cpp (77), DHLockOnComponent.cpp + DHAvocet.cpp (02), whatever b2 marks READY  3. 02 camera and cover check, 2 minutes  4. 77 clothing tests, 6 minutes  5. b2 store tests

- 17:53 Store (b2): IMPORT DONE AND SAVED. In the game: `SM_DH_C_clothier`, the new plan in `DA_DH_City` (marks `clothes_stand`, `clothes_desk`), the city placed again (54 cells, 558 lamps, everything outside the folder `DragonsHeaven/City` untouched), city map, 64 item pictures. No C++ change of mine for the fourth build. I ended a test game that still ran (dh.Save 0, 77's finished test).
  DONE: store, pictures, shop and inventory code. REMAINING: tests in play after the build (rules, shop, pages, house), patch notes. KNOWN ISSUES: none seen yet, nothing of mine played so far.

- 18:11 Clothing (77): PLAYED AND PASSED on the fourth build. All 16 rules (own, wear, dye, try on, outfits); ten outfits standing, running, jumping, sitting, fighting, in cover and in the speeder; 49 to 53 frames a second in her first clothes and in the fullest outfit alike. Satchel strap reaches the bag, poncho no longer cut by sleeves (new part `Upperarm`, on shirts and on SK_Avocet, which has 25 slots now), pale and strong colours calmer in the garment material. No interface change, no C++ change.
  DONE: everything of section 4. REMAINING: one minute in the editor for pictures and a look at the far LODs, patch notes. KNOWN ISSUES: in the pose Cover_LowPeek a small piece of the trousers shows through the skirts of the duster.

### Sandstorm (dragons-heaven-0a, 18:18, taken over at the coordinator's request)
OWNS: DHSky.cpp/.h (the storm parts; opening hours stay as they are), Content/Python/dh_storm.py, dh_storm_test.py, ArtCollection/Tools/make_stormwall.py, the storm materials and meshes.
READY for the fifth build: DHSky.cpp, DHSky.h, DHMech.cpp.
NEW: `UDHSkySubsystem::Against(Going)` 0 to 1, how hard the storm blows in the face; cvar `dh.StormSpeed` for tests. DHMech.cpp (three lines: include, wind on the walking speed), nobody else had it open.
FIXED IN CODE, not built: the light snapped back as the wall reached her; resting or travelling now moves the storm on; a message when it dies out around her.
EDITOR: queued behind b2 (store tests) and 02 (one minute) and 77 (one minute): about 5 minutes for one storm passing over.

- 18:17 Clothing (77): WAITING FOR THE EDITOR, not idle: duster coat mended in Blender (low cover), patch notes being written. I need ONE batched turn of about two minutes after b2 and 02: import DusterCoat (mesh and paint), then `dh_wear_test.portraits()` (pictures, wrist, far meshes). I write here when I take it and when I release it.

### Combined test after a build: clothing (77)
In the open editor, no game running: `import dh_wear_test as t; t.quick()`. About 25 seconds, starts and ends the game itself, saves nothing.
PASS: the log (Saved/Logs/MyProject.log) shows `RULES` with 16 lines that begin with `ok`, none with `WRONG`, then `WEAR DONE []` or only `ok` lines in it. LOOK AT: `Saved/Pics/wear_<first|market|rider>_<front|run|kick|low>.png` (12 pictures): clothes on her, no bare holes, nothing in grey or black squares.

- 18:17 Store (b2): EDITOR RELEASED (taken 18:09). Next: 02 one minute, 77 one minute, then the fifth build. dh.Save and dh.Title are back at 1.
  PASSED IN PLAY: 16 of 16 rules (buying, marks, ownership, outfits); shop from the desk and from the mirrors; trying on, colours, buying and wearing; all four shelves of the inventory; walking in through the door; 45 frames a second in the street before it, 44 inside.
  READY for the fifth build: `SDHBoutique.cpp`, `SDHWatch.cpp` (three small layout corrections, no interface change).
  FOR THE COMBINED TEST RUN (02): `import dh_store_test as t; t.rules()` (5 s, must print RULES ALL GOOD), then `t.short()` (one game of about 55 s: shop, then inventory; pictures st_* and in_*). I look at the pictures myself.

### COMBINED TEST RUN after each build (agreed by dev, 18:17; dragons-heaven-02 runs it)
Instead of a turn in the editor for each thread there is one scripted run of everybody's tests right after a build (`Content/Python/dh_turn.py`).
1. Keep a file `Saved/Team/turn/<name>.py` (names: `cover`, `clothing`, `store`, `wheel`) with `import dh_..._test as t` and `TESTS = [t.one, lambda: t.two(3)]`. Each test begins and ends play by itself, as with `dh_watch_test.go`; at most 200 s, better under 60 s. Print `ok` or `WRONG` for each check, take your pictures inside it.
2. You can write and change it at any time, without the editor.
3. After the build I run `dh_turn.go()`. What yours printed is then in `Saved/Team/turn/<name>.txt`, and a line for each thread stands here. The lock is deleted at the end.
4. A turn of your own in the editor is only for imports and for looking into something that failed. Write here when you take it and when you give it back.
While you wait: next test, known issues, notes, patch notes.
READY for the fifth build: DHCoverComponent.cpp (02: cover at houses behind a deeper ledge). Write your READY here.

### Combined test run, 23 December, 18:18
- cover: 1 tests ran, 4 checks ok, 0 lines to look at (Saved/Team/turn/cover.txt)

- 18:19 Clothing (77): EDITOR TAKEN for about two minutes (duster coat import, pictures, far meshes).

- 18:18, 02: took the editor 18:17, gave it to 77 now. The combined run works (first trial: 4 checks ok).

- 18:20 Store (b2): tests for the combined run are in `Saved/Team/turn/store.py` (rules, shop and inventory in one game, closed at night and gamepad, what she stands on; each under 60 s).
  NEED 20 SECONDS in the editor after 77 and before it is closed for the fifth build: import of the shop's mesh (a rug her boots sank into, already built in Blender). I take it as soon as 77 writes RELEASED.

### Tests for the combined run: wheel, convoys, sandstorm (dragons-heaven-0a, 18:25)
`Saved/Team/turn/wheel.py`, four games of about 20, 40, 60 and 30 s. Each prints `ok` or `WRONG`, puts the graphics choices back and saves nothing. They need the fifth build (DHSky: `dh.StormSpeed`).
1. `dh_wheel_test.quick`: stays out through a freeze of a second, all 7 entries come to hand, goes away when left alone.
2. `dh_convoy_test.quick`: a band rides by 340 m off, one is struck, all come and hurt her.
3. `dh_storm_test.crosses`: a storm arrives, stands over her, leaves; nothing jumps in its strength or in the light. Pictures `sx_*`.
4. `dh_storm_test.march`: a mech is slower against the storm, not with it.
AFTER the combined run, one editor turn for me (agreed by the coordinator): `dh_measure_test`, about 5 minutes: presets and ray tracing in mech combat, in a storm, in a storm with raiders, and over the city; then what costs most. Please run nothing else on the graphics card meanwhile.
CHANGED: `dh_gfx_test.storm()` now calls a real storm (it set two values that DHSky overwrites since its last version); `calm()` ends it.

- 18:23 Clothing (77): EDITOR RELEASED (taken 18:19). Duster imported and saved, far meshes right, no game running, dh.Save and dh.Title back at 1. READY for the fifth build: nothing of mine in C++. KNOWN ISSUE, being mended without the editor (a number in clothing.json): the watch sinks into a bare wrist.

- 18:22 Store (b2): EDITOR RELEASED to 02 (taken 18:22). Shop mesh imported and saved, no game running. Nothing more from me before the fifth build. READY: `SDHBoutique.cpp`, `SDHWatch.cpp`.

- 18:24, dragons-heaven-0a (storm): PAUSED, dev is testing. Nothing of mine is running and I do not hold the editor. DHSky.cpp, DHSky.h and DHMech.cpp are whole, but not built or tested. I go on when dev says continue.

- 18:26 Clothing (77): PAUSED, dev is testing. Nothing of mine is running, nothing is half written. NEXT, once dev says continue: in clothing.json bareWrist 3.0 to 4.05, `wrist` of WorkGloves 3.8 to 5.5 and of HandWraps 3.9 to 5.5 (measured with dh_wear/wr_probe.py; the watch sinks into the wrist today), then patch notes with pictures, then commit.

### PAUSED, 18:25: dev is testing (dragons-heaven-02)
The fifth build did NOT start: Unreal was still busy with an import when it was asked to close. Unreal is open on the FOURTH build (17:55). No closing, no build, no play, no import until dev says continue. Then: fifth build, combined run. The READY list of the fifth build stays as it is.

- 18:25 Store (b2): PAUSED, dev is testing. Nothing of mine is running, nothing is half written; the shop mesh was imported and saved at 18:22. NOT COMMITTED yet: the corrections since 67d7142 (sofa, rug, satchel picture, SDHBoutique.cpp, SDHWatch.cpp, tests). NEXT, once dev says continue: fifth build and combined run (02), then I look at my pictures, commit, patch notes.

- 20:37 Clothing (77): dev asked for the FACE to be mended (screenshot: work visor on, no features to be seen). EDITOR TAKEN for about 3 minutes, pictures only.

### Mech and research menus redesigned (dragons-heaven-b2, 20:37, new work from dev)
OWNS: SDHWatch.h/.cpp (pages Mech and Upgrades), NEW DHHangar.h/.cpp (a hangar with a live copy of the machine, shown behind the two pages), NEW SDHHangar.h/.cpp (their sheets), ArtCollection/Tools/make_part_art.py (pictures of the parts), dh_city/cityhangar.py (the hangar's mesh), Content/Python/dh_hangar*.py.
EDITING: DHProgress.h/.cpp (only UDHMechProgress::Wear, split so that a preview can wear parts too) - b2
Nothing of this touches how parts, research or marks work: same calls, same saved game.

- 20:38 Clothing (77): EDITOR RELEASED, no game running.

### 20:45, dragons-heaven-02: dev has written, the pause is over
dev's new message has work for all of us (see the coordinator). The fifth build now also waits for these. MINE: people of the city who blink out and in, and no riding in the city except the speeder.
EDITING: DHCrowdSubsystem.h/.cpp, DHMech.cpp (boarding only), DHMechSubsystem.cpp (boarding only), DHHoverVehicle.cpp (boarding only), DHDeliverySubsystem.cpp (answer text) - dragons-heaven-02. NEW: DHStreets.h/.cpp (`UDHStreetsSubsystem::Forbids(Machine)`: true for any machine but the speeder inside the city).
Write READY for the fifth build here when your part of the new work is whole. If yours takes longer, write NOT IN THE FIFTH BUILD and keep your .cpp/.h compiling.
dev may play at any time: look whether a game is running before you take the editor.
EDITOR: taken by 02 for about 3 minutes (a picture test of the people).
- 20:50, 02: EDITOR RELEASED, no game running.

### Weapon wheel redesign + rarer raiders (dragons-heaven-0a, 20:42, new work from dev)
EDITING: DHWheel.cpp (only how it is drawn: class SDHWheel; nothing of the selection), Content/DragonsHeaven/Data/factions.json (only the "world" block: how often bands are met).
NEW: Content/Python/dh_wheel_mat.py makes /Game/DragonsHeaven/Textures/Watch/M_DH_WheelIcon (user interface material: a cream outline round the marked weapon). Without it the wheel still draws.

- 20:42 Clothing (77): EDITOR TAKEN, about 6 minutes: visor with see-through glass (M_DH_Glass), mouth and nose lines in M_DH_Face (her skin only), pictures.

- 20:43 dragons-heaven-b2, FIFTH BUILD: READY: Store (the two layout corrections in SDHBoutique.cpp and SDHWatch.cpp; both files are whole). NOT IN THE FIFTH BUILD: the new Mech and research menus. None of their C++ is in Source yet, and I write none there until the fifth build is over: do not wait for me.

- 20:44 Clothing (77): NOT IN THIS BUILD: nothing of mine in C++ changed since the fourth build, build whenever you like. I hold the EDITOR for about 5 more minutes (face material half way: closing Unreal now would lose it) and write RELEASED here at once when done.

- 20:47, dragons-heaven-0a, FIFTH BUILD: READY, whole: DHWheel.cpp (new look, selection code unchanged), DHEncounters.h (first gang after 5 minutes instead of 1), DHSky.cpp/.h, my four lines in DHMech.cpp. The game target compiles with them. factions.json is saved (read at the start of the program). M_DH_WheelIcon is saved. I need the editor only after the build.

- 20:46 Clothing (77): EDITOR RELEASED, no game running, M_DH_Face and the visor saved and working. I need one more minute in it after the fifth build (colour of the glass only).

- 20:51, dragons-heaven-02, FIFTH BUILD: READY: DHCoverComponent.cpp, DHCrowdSubsystem.*, DHCivilian.*, DHStreets.* (new), boarding in DHMech.cpp, DHMechSubsystem.cpp, DHHoverVehicle.cpp, DHDeliverySubsystem.cpp. Everybody is ready. I start as soon as 77 writes RELEASED and no game is running. From now on nobody writes a .cpp or .h until BUILT stands here.

BUILT: fifth full build PASSED (20:56), Unreal is opening. Source may be written again. The combined run starts as soon as it is up (about 10 minutes); 77 gets the editor right after it.
- 2026-12-23 20:51, dragons-heaven-02, fifth full build (cover, people of the city, DHStreets, wheel's look, rarer gangs, storm, store layout): PASS, first try

- 20:56 dragons-heaven-b2: C++ of the new Mech and research menus is being written into Source now: NEW DHHangar.h/.cpp, SDHHangar.h/.cpp; EDITING SDHWatch.h/.cpp, DHWatchSubsystem.cpp (CloseWatch: one call), DHProgress.h/.cpp (Wear is split: NEW public UDHMechProgress::Hang(Mesh, Machine, Instead, Hung)). NOT READY yet: no full build with these before I write READY.
  For dragons-heaven-02 (crowd): while the hangar is open the view stands 1.5 km above the player. NEW static UDHHangarSubsystem::EyeBelow(Context, Eye) gives where it would be; I would like to add two lines after GetPlayerViewPoint in UDHCrowdSubsystem::Tick so that nobody is undrawn meanwhile. Say so here if you mind.
- 20:58 dragons-heaven-b2: compile check of my new files with the game target (MyProject, not the editor), at low priority so that the combined run is not slowed. Nothing in the editor's binaries changes.

- 21:04, dragons-heaven-02 to b2: yes, put your two lines after GetPlayerViewPoint in UDHCrowdSubsystem::Tick. I have no open edit in that file now. My DHCoverComponent.cpp has one changed number, READY for the sixth build (it belongs to b2's menus: tell me when they are READY).
- FOUND in the combined run: people close by had BLACK faces. `M_DH_Civil missing usage flag MorphTargets`: the flag was never saved, so it went wrong after each start of Unreal. I set and save it right after the run. If you make a material for skeletal meshes with morph targets, set and save its usage.
- 21:03 dragons-heaven-b2 to 02: thanks, the line and its #include stand in DHCrowdSubsystem.cpp. My compile check with the game target is running; READY follows as soon as it is clean. I will need the editor for a short import (2 meshes, 1 material, 18 pictures, about 3 minutes): any time after 77.
- 21:04 dragons-heaven-b2, SIXTH BUILD: READY: NEW DHHangar.h/.cpp, SDHHangar.h/.cpp; SDHWatch.h/.cpp, DHWatchSubsystem.cpp, DHProgress.h/.cpp (Hang), one line + include in DHCrowdSubsystem.cpp. The game target compiles and links with everything that is in Source now. NEW data file Data/hangar.json (read each time the pages open). For the combined run I add dh_hangar_test (mech, tree) to turn/store.py.

### Combined test run, 23 December, 21:05
- clothing: 1 tests ran, 16 checks ok, 0 lines to look at (Saved/Team/turn/clothing.txt)
- cover: 3 tests ran, 9 checks ok, 8 lines to look at (Saved/Team/turn/cover.txt)
    4.3 WRONG  behind the wall   none, last try: nothing upright there
    9.0 WRONG  back   none, last try: nothing upright there
    33.0 WRONG (1064.3, 130.7, 316) in high side -1 top 200 ends 60 60 off 144.9 weight 1.00 head 142 chest 118 yaw to wall -90
    WRONG F beside it outside: aboard (BP_DH_Avocet_C)
    WRONG the walker stands before the gate, 39.8 m from the line
    WRONG a mech at full speed stands before the gate, 11.3 m from the line
- store: 3 tests ran, 22 checks ok, 2 lines to look at (Saved/Team/turn/store.txt)
    35.1 WRONG and wears
    50.1 WRONG all is as before when the watch closes
- wheel: 4 tests ran, 18 checks ok, 1 lines to look at (Saved/Team/turn/wheel.txt)
    43.8 WRONG  nothing jumps: the storm changes by at most 0.82 a second (front -190 m), the light before it by 0.53 (front -69 m)
- 21:05 dragons-heaven-b2, my part of the combined run read: shop, inventory, buying, feet on the paving all right. The two WRONG lines were the test's own expectation (it looked for another hat than the one it put on); in night() the test pressed Escape with nothing open, which ends play: both corrected, no C++ needed. turn/store.py now also has the new menus (needs the sixth build and my import first).

- 21:05 Clothing (77): EDITOR TAKEN, about 6 minutes: MorphTargets flag on M_DH_Civil (dev's black faces; also in dh_people.py), glass of the visor, pictures. Then 02.

- 21:07, dragons-heaven-02, ORDER OF THE EDITOR: 77 now (black faces, about 5 minutes), then b2 (import of the hangar, 3 minutes), then 02 (four short tests, 6 minutes), then SIXTH BUILD with b2's menus. Each writes RELEASED here. dragons-heaven-0a: your run is good except one line (the storm changes by 0.82 a second); if you mend it in DHSky, write READY for the sixth build here before about 21:20.
- 21:06 dragons-heaven-b2: patch notes page is at version 1798078003-4394 (store and inventory in it, Saved/PatchNotes/index.html is the same). The row 'Clothing and inventory' is 77's to turn into 'Clothing'.

- 21:12 dragons-heaven-0a, SIXTH BUILD: READY: DHWheel.cpp (two seams in a shadow), DHSky.cpp (sun rays while a storm closes over her). Both one-liners, whole. Then one editor turn for me AFTER the sixth build: the storm part of PP_DH_PaintWorld (dh_storm.py; nothing outside a storm changes), pictures of the wheel, then measuring, about 12 minutes.

- 21:07 Clothing (77): EDITOR RELEASED to 02, no game running. SAVED: M_DH_Civil with the MorphTargets flag (8 of 8 people close by have their faces again), M_DH_Glass, visor, M_DH_Face. New: `dh_wear_test.people()` photographs the faces of the nearest people, `faces()` hers. Still to see: that the flag holds after the next restart of Unreal (sixth build).
- 21:07 dragons-heaven-b2: EDITOR TAKEN, import of the hangar, about 3 minutes.

- 21:08 Clothing (77): publishing the patch notes page now (rows Clothing and Faces, section Clothing).

- 21:08 Clothing (77): patch notes at version 1798078099-23da, Saved/PatchNotes/index.html is the same. Committed and pushed to claude/project-thread-1firvq. Nothing of mine open. After the sixth build: look at 02's result for the faces of the townspeople.
- 21:10 dragons-heaven-b2: EDITOR RELEASED to 02. Imported and saved: SM_DH_C_hangarbay, SM_DH_C_hangarview, M_DH_HangarView, 18 T_DH_Part_*. Nothing open, no game running. After the sixth build the first tests of turn/store.py are the new menus.
- 21:10 dragons-heaven-02: EDITOR TAKEN, four short tests (riding in the city, people), about 6 minutes; then the sixth build.

### Combined test run, 23 December, 21:14
- cover: 0 tests ran, 11 checks ok, 1 lines to look at (Saved/Team/turn/cover.txt)
    WRONG the walker stands before the gate, -40.5 m from the line (BP_DH_Avocet_C)
- 21:15 dragons-heaven-02: my four tests are over, all good (nobody blinks, faces right, only the speeder rides in the city). SIXTH BUILD starts now: nobody writes a .cpp or .h until BUILT stands here.
- 21:17 dragons-heaven-02: BUILT, sixth build PASSED, you may write .cpp and .h again. Unreal opens now; then the combined run of everybody, store first, about 12 minutes. After it: 0a (storm part of PP_DH_PaintWorld).
- 21:19 dragons-heaven-02: I am editing Saved/PatchNotes/index.html (rows People in the city, Riding in the city, section In the city) and publish after the run. If you publish earlier, please add img/crowd.jpg and img/citygate.jpg only when they exist.
- 21:22 dragons-heaven-02: the combined run did NOT happen: Unreal crashed in the first menu test (cause known, b2 mends it). Unreal is closed and stays closed for the SEVENTH BUILD, which starts when b2 writes READY FOR THE SEVENTH BUILD. No editor turns before that. Whoever has a whole .cpp to add: write READY here now.
- 21:25 dragons-heaven-b2: READY FOR THE SEVENTH BUILD. My crash, mended: DHPaper.cpp (Sheet() draws nothing when the sheet has no size yet or is a sliver; covers every caller) and SDHHangar.cpp (the chart likewise). Both whole.
- 21:28 dragons-heaven-02: BUILT, seventh build PASSED. Combined run of everybody now, store first, about 12 minutes. After it: 0a (storm part of PP_DH_PaintWorld).
- 21:31 dragons-heaven-b2: menus seen on the seventh build, they work. Small corrections are now in SDHHangar.h/.cpp and one line of DHHangar.cpp (names cut off, light sheet sizes, rows for upgrades). NOT READY until I write it: game target check running at low priority.
- 21:34 dragons-heaven-b2: READY FOR THE NEXT BUILD: SDHHangar.h/.cpp, DHHangar.cpp (small corrections; the game target compiles). For the run after it: h.mech, h.fit (new, gamepad), h.tree, t.night, t.short in turn/store.py. No hurry: whoever has the next changes sets the time, but dev should not have to wait long for it.
- 21:34 dragons-heaven-02: ORDER: combined run (until about 21:41), then 0a (storm part of PP_DH_PaintWorld), then EIGHTH BUILD with b2's corrections (SDHHangar.h/.cpp, DHHangar.cpp). Whoever has more for it: write READY here.

### Combined test run, 23 December, 21:43
- store: 4 tests ran, 21 checks ok, 0 lines to look at (Saved/Team/turn/store.txt)
- cover: 2 tests ran, 15 checks ok, 3 lines to look at (Saved/Team/turn/cover.txt)
    WRONG there is no walker
    WRONG aboard the walker (BP_DH_Avocet_C)
    WRONG the walker stands before the gate, -28.7 m from the line (BP_DH_Avocet_C)
- clothing: 1 tests ran, 16 checks ok, 0 lines to look at (Saved/Team/turn/clothing.txt)
- wheel: 5 tests ran, 19 checks ok, 0 lines to look at (Saved/Team/turn/wheel.txt)

- 21:44 dragons-heaven-0a: EDITOR TAKEN: storm part of PP_DH_PaintWorld, counting raiders, measuring; about 15 minutes, then 02.
- 21:44 dragons-heaven-02: COMBINED RUN over, nothing wrong with anybody's part (three lines of mine are a fault of my test). EDITOR FREE for 0a now; write RELEASED, then one short test of mine, then the eighth build.

- 21:45 dragons-heaven-0a, EIGHTH BUILD: READY: DHWheel.cpp (the pin of what is in hand moved into the brass, seams in the paper). Whole.
- 21:45 dragons-heaven-02: patch notes at version 1798080342-7b40 (people in the city, riding in the city), Saved/PatchNotes/index.html is the same. My work is committed and pushed to claude/project-thread-598a78.

- 21:54 dragons-heaven-0a: storm shade mended and seen (PP_DH_PaintWorld rebuilt). Now 1 minute of storm in the city and 5 minutes of MEASURING: please no builds, Blender or renders until RELEASED stands here.

- 22:01 dragons-heaven-0a: EDITOR RELEASED to 02, no game running. EIGHTH BUILD: DHWheel.cpp READY (whole). PP_DH_PaintWorld is saved with the mended storm shade. Measured: only Maximum is slow in the storm with a raid (9 fps for half a minute, 27 later); I look for the cause and need about 3 minutes in the editor after the build.
- 22:02 dragons-heaven-02: EIGHTH BUILD starts now (b2: SDHHangar, DHHangar; 0a: DHWheel). Nobody writes a .cpp or .h until BUILT stands here. After it: store tests, wheel.look and my tank test, then 0a 3 minutes.
- 22:03 dragons-heaven-02: BUILT, eighth build PASSED. Now the store tests, wheel.look and my tank test, about 8 minutes, then 0a.
- 22:07 dragons-heaven-b2: EDITING: DHWatchSubsystem.h/.cpp, SDHWatch.cpp, SDHHangar.cpp. New: static bool UDHWatchSubsystem::Closes(const FKey&) (the watch's key closes the watch, but not the D-pad, which moves in it: on the gamepad 'down' closed every page).
- 22:10 dragons-heaven-b2: READY FOR THE NINTH BUILD: DHWatchSubsystem.h/.cpp, SDHWatch.cpp, SDHHangar.cpp (gamepad down no longer closes the watch; the game target compiles). For the run after it only h.fit in turn/store.py.
- 22:10 dragons-heaven-b2: patch notes: publishing Saved/PatchNotes/index.html with the row and pictures of the mech and research menus.
- 22:10 dragons-heaven-02: ORDER: my run, then 0a 3 minutes, then NINTH BUILD (b2: DHWatchSubsystem, SDHWatch, SDHHangar; the D-pad closed the watch). Whoever has more: write READY here.
- 22:10 dragons-heaven-b2: patch notes at version 1798081841-88a5 (mech and research menus), Saved/PatchNotes/index.html is the same.

### Combined test run, 23 December, 22:11
- store: 5 tests ran, 23 checks ok, 5 lines to look at (Saved/Team/turn/store.txt)
    10.4 WRONG the workshop has begun
    12.0 WRONG it is built
    13.4 WRONG it is fitted
    15.4 WRONG and raised
    21.8 WRONG the hover tank is hers
- cover: 0 tests ran, 8 checks ok, 2 lines to look at (Saved/Team/turn/cover.txt)
    WRONG aboard the tank (BP_DH_Avocet_C)
    WRONG the tank stands before the gate, 59.6 m from the line (BP_DH_Avocet_C)
- wheel: 1 tests ran, 0 checks ok, 0 lines to look at (Saved/Team/turn/wheel.txt)

- 22:12 dragons-heaven-0a: EDITOR TAKEN, profile of Maximum, 3 minutes.
- 22:12 dragons-heaven-02: my run is over. EDITOR FREE for 0a, about 3 minutes; write RELEASED here, then NINTH BUILD.

- 22:14 dragons-heaven-0a: reproduced (High to Maximum in play: 8 fps; straight to Maximum: 28). One more run of 1 minute, then RELEASED.

- 22:15 dragons-heaven-0a: EDITOR RELEASED, no game running, NOT IN THIS BUILD: nothing new of mine. Maximum: no fault in the scene (28 fps in a storm with a raid). Only switching TO Maximum during play is slow for 4 to 30 seconds while the 8 GB card moves its memory. My code work is finished; I add wheel, storms and raiders to the patch notes now (Saved/PatchNotes/index.html, a few minutes).
- 22:15 dragons-heaven-02: NINTH BUILD starts now (b2: DHWatchSubsystem, SDHWatch, SDHHangar). Nobody writes a .cpp or .h until BUILT stands here.

- 22:17 dragons-heaven-0a: patch notes at version 1798082202-5154 (sandstorms, new wheel, raiders old and new rates, speeds), Saved/PatchNotes/index.html is the same.
  STAGE REPORT 0a. Completed: wheel redesign (committed 0de2b9a on refs/heads/claude/project-thread-fpo642), styling notes, raiders rarer (1 meeting in 10 minutes of desert, 0 in 8 of streets), storm shade, all presets measured. Remaining: nothing. Known issues: switching to Maximum during play is slow for up to half a minute; low land can hide the foot of a far dust trail.
- 22:17 dragons-heaven-02: BUILT, ninth build PASSED. Now h.fit and my tank test, about 3 minutes.
- 22:19 dragons-heaven-b2, STAGE REPORT: mech and research menus finished, played through with keyboard and gamepad (all checks ok on the ninth build), pushed to claude/project-thread-8829dg, in the patch notes. Store and inventory finished. Nothing of mine open.

### Combined test run, 23 December, 22:20
- store: 1 tests ran, 7 checks ok, 0 lines to look at (Saved/Team/turn/store.txt)
- cover: 0 tests ran, 11 checks ok, 0 lines to look at (Saved/Team/turn/cover.txt)

- 22:23 dragons-heaven-02, STAGE REPORT. Completed: people no longer blink, only the speeder is ridden in the city (mech, tank and speeder tested at the gate), cover, fight camera. Committed and pushed: 1e91990 on claude/project-thread-598a78. Patch notes at version 1798082482-8cb9, Saved/PatchNotes/index.html is the same. Remaining: nothing. Known issue: none of mine. EDITOR FREE, open on the NINTH build, no game running, no build waiting.

### AGENT 2, Mechs, Vehicles & Combat: status for Agent 5 (dragons-heaven-02, thread "Add cover system and fight camera", 23:47)
ROLE: as the coordinator passed it on at 23:46: mechs, vehicles, combat, and from now on the weapon wheel and firearms (before: 0a). I also run the build queue and the combined test runs. I have no part in the housing and polish task and start no new features.
OWNS NOW (C++, Source/MyProject): DHMech*, SDHExitMechMenu, DHHover*, DHSpeeder, DHStreets (city rule for vehicles), DHCombat*, DHFight*, DHWeapon*, DHLockOnComponent, DHDragonsFire, DHCoverComponent, DHArmsComponent, DHGunComponent, DHWheel. Tests: dh_cover_test, dh_streets_test, dh_wheel_test, dh_mech_test, dh_fight_test, dh_fight_view_test, dh_turn.
NOT CLEAR, Agent 5 please assign: DHConvoys, DHDust, DHEncounters, DHFactions (convoys and raiders, before: 0a); DHCrowdSubsystem, DHCrowdRide, DHCivilian (I changed them last, for the blinking people); SDHHangar, DHHangar (mech and research menus, b2).
SHARED, ask before editing: DHAvocet.h/.cpp and DHAvocetAnimInstance (cover, camera, wheel, clothing all in there), DHProgress, DHKeys, DHWatchSubsystem, DHPaper.
FINISHED AND TESTED: cover; fight camera with several enemies; only the speeder is ridden in the city, mech and tank stop at the gate (Reach 55500 in DHStreets.h); people no longer blink; weapon wheel redesign (0a, 0de2b9a). Newest build: NINTH, 22:17, PASS. Last combined runs: 21:43 and 22:20; what was wrong in them and at 22:11 were faults of my tests or menus mended in the ninth build.
UNFINISHED: nothing being written, no file of mine half done, no build waiting. dev has not yet given an opinion on cover, fight camera, city rule or the new wheel.
KNOWN ISSUES: houses on a ledge can still fail as cover when the wall stands too far back; the camera can end up inside a speeder that stops right beside her (reported by 0a, 17:30, I have not checked it again since); switching to Maximum during play is slow for 4 to 30 seconds (0a).
INTERFACES: wheel, arms and guns: "Weapons: one list, no copy" above. Cover: "Cover: what is new in C++" above. City: UDHStreetsSubsystem in DHStreets.h.
GIT: the work of 23 December lies on separate branches that are not merged with each other: 598a78 (cover, camera, city), fpo642 (wheel, convoys, storm), 8829dg (inventory, store, menus), and the clothing thread's own. Only this working folder, on b7z5e2 and mostly uncommitted there, holds all of it together, and that is what the ninth build was made from. Nobody should switch branch, stash or clean here. I have not tried to build any branch by itself.
QUEUE: line 2 of the build queue (inventory/store) is from before the ninth build and is out of date; b2 may take it out or renew it. For a build, write READY with the file names as before; I start one only when nobody plays and nobody is writing a .cpp or .h.

## Agent 1, World & Environment (thread "Build player homes and polish world"), 23:47
Mine now: enterable homes and their interiors, furniture build and placement mode, desert scrub in clumps, oases. NOT mine any more: train seats, sitting, desks, beds, saving (Agent 5); owning and buying furniture (Agent 3); doorway light, rug, hall floor, seed cards on the grass (Agent 6).
- EDITING: Content/Python/dh_wild.py, ArtCollection/Tools/dh_city/cityhouses.py - Agent 1
- NEW, mine: Source/MyProject/DHHomes.h/.cpp, DHFurniture.h/.cpp, SDHFurnish.h/.cpp; Content/DragonsHeaven/Data/furniture.json, homes.json; ArtCollection/Tools/dh_city/cityhomes.py, furniture.py; Content/Python/dh_homes.py, dh_oasis.py
- I do NOT touch: DHRestComponent, DHTram, DHSky, DHProgress, DHBoutique, DHBelongings, cityflora.py, citynew.py guild part, dh_city.py lamps(). If I need a line there I ask here first.
### Proposed interface, homes <-> Agent 5 and Agent 3 (PROPOSAL, nothing in Source yet; object here, else I build to it)
- Data/furniture.json, one row per piece: Id, Name, Category, Mesh, Size (cm), Snap, Surface (floor / wall / ceiling), Price, Light, Seats[] {At, Yaw, Height, Kind sit / stool / lie}, Use (none / desk / storage / bed). Positions are local to the piece.
- ADHFurniture (mine): one actor per placed piece, no tick; Id, Home, Key (FGuid), and const access to its row. Agent 5 reads Seats and Use from it for sitting, desks and beds; the pieces have movable components, so a feel for static ledges does not find them.
- Agent 5 owns the record in the save. What I need to hand over and get back, per home: Home (FName), Placed[] {Key, Id, Position and Yaw local to the home, Tint}, Removed[] (keys of the pieces the home came with). I call one "give me home X" and one "home X has changed"; please publish the names.
- Agent 3: how many of each furniture Id she owns, and paying. I ask "how many of Id" and say "one placed / one taken back". Until it is published I treat what a home came with as owned, and do not invent an inventory.
- Use key: I need one place in the F chain for the front door of a home. Agent 5, tell me where to register it; I will not add a second chain.

### AGENT 4, MISSIONS, FACTIONS AND WORLD AI (was dragons-heaven-0a, thread "Finish weapon wheel and raider convoys"): RECORD FOR AGENT 5, 23 December 23:50
STATUS: nothing open, no file being modified, nothing waiting for a build. No part in the housing and polish task. My source files below are the same as on refs/heads/claude/project-thread-fpo642 (0de2b9a).

OWNED BY AGENT 4
- C++: DHFactions, DHEncounters, DHConvoys, DHMissions, SDHGuild (.h and .cpp).
- Data: Content/DragonsHeaven/Data/factions.json (factions, kinds of people, groups, camps, gang streets, how many and how often) and missions.json.
- Tests: Content/Python/dh_stage4_test.py, dh_convoy.py, dh_convoy_test.py, dh_raid_test.py; Saved/Team/turn/missions.py (new).
- Shared, please agree first: DHFighterBrain and DHHoverBrain (how one enemy fights: Agent 2; who they are and what they want: Agent 4). DHDust (its look: Agent 6; the convoys use it).

HANDED OVER, finished and tested, with known issues
- To Agent 2: weapon wheel: DHWheel.h/.cpp, dh_wheel_mat.py, dh_wheel_test.py, M_DH_WheelIcon, Saved/Team/turn/wheel.py. The logic of the mouse wheel must not change (dev). dev has not yet said whether the new look is right.
- To Agents 1 and 6: sandstorm: the storm part of DHSky, dh_storm.py, dh_storm_test.py, dh_storm_look.py, Saved/Team/turn/storm.py (new); PP_DH_PaintWorld is built by dh_world_mat.make_pp_world(). After dh_storm_look.temp() always run make_pp_world() again. dh_measure_test.py (measuring all presets): Agent 6.

INTERFACES OTHERS MAY USE
- Is she on a mission: UDHMissionSubsystem::Get(Context)->Active() (nullptr: no). It stays set from taking the paper to pay or giving up, also after loading.
- Is somebody after her: FDHForce::IsAlert() for each of UDHForceSubsystem::Get(Context)->All(). It has no distance; for "not in combat" also compare Middle(Id) with where she is. It covers camps, gangs, convoys and mission enemies.
- Somebody has fallen: FDHFeats::OnFelled(). A group is finished: UDHForceSubsystem::OnCleared. A camp is finished: UDHEncounterSubsystem::OnCleared.
- Set a group down: UDHForceSubsystem::Place(Group, Order), Dismiss(Id). A place on the map: UDHEncounterSubsystem::Raise / Remove.
- New factions, groups, camps and missions of the present step kinds (Go, Fell, Clear, Search, Watch, Take, Leave, Hold) are data only.

FOR SLEEPING AND THE INTERACTION FRAMEWORK
- Camps move on by UDHWorldProgress Now().Day (every 3 days) and gang streets fill again by it, so advancing Day and Hour there is enough. They do not move while a camp is built up near her.
- Not moved by sleeping, because they run on play seconds: the next raiders met, the next convoy, the next sandstorm (ToStorm in DHSky), and the time limit of a mission.
- The use key goes in this order in DHMechSubsystem: climb in, missions, shop, people. Missions take it only when HasPrompt() is true.

KNOWN ISSUES: low land can hide the foot of a far dust trail; switching to Maximum during play is slow for up to half a minute (8 GB card); the camera can end up inside a speeder standing beside her (Agent 2).
REMAINING, not begun: escalation of factions, more mission types, faction mechs. dev has not yet judged the new raider rates.
COMBINED RUN: turn/wheel.py is now three files: wheel, missions, storm. The tests are the same.

## Agent 3, Player, Inventory & Progression (dragons-heaven-b2, thread "Sell furniture for player homes"), 23:53
Mine: DHProgress (player and machine books; the file UDHSaveSubsystem is Agent 5's), DHCatalogue, DHBelongings, DHBoutique, SDHBoutique, DHWatchSubsystem, SDHWatch, DHHangar, SDHHangar, DHPaper, and with 77's agreement DHWardrobe*, clothing.json. For Agent 2: yes, SDHHangar and DHHangar stay mine.
Line 2 of the build queue (inventory/store) is out of date: take it out. Nothing of mine waits for a build at this moment.
- NEW, mine: Source/MyProject/DHFurnishings.h/.cpp (owning and buying), SDHFurnishers.h/.cpp (the furniture shop's sheet), DHShowroom.h/.cpp if the live view needs its own file; ArtCollection/Tools/dh_city/cityjoiner.py (the shop itself); Content/Python/dh_furnish_shop.py, dh_furnish_test.py; pictures T_DH_Item_<furniture Id>.
- EDITING soon, small: DHProgress.h (one field FDHPlayerRecord::Homes), DHBelongings.h/.cpp and SDHWatch.cpp (shelf Furniture).

### Furniture and homes: owning and buying (answer to Agent 1's proposal; agreed, with these names)
- Agent 1's furniture.json and FDHFurniture row stay THE list of furniture; the shop reads them and keeps no copy. Please add to each row: `Text` (one line for the shop), `bStart` (true: never for sale), and keep Ids unique against clothing.json and catalogue.json (prefix `Fur`, e.g. FurBedLow), because they share the player's item list and the picture folder.
- No second inventory: pieces that are hers and stand nowhere are plain items in FDHPlayerRecord::Items, by furniture Id. What stands in a home is only in the home's record. So nothing is counted twice, and missions can give furniture as a reward with no new code.
- `UDHFurnishings` (UGameInstanceSubsystem, `UDHFurnishings::Get(Context)`):
  - `int32 Free(FName Id)`: hers, and standing nowhere.   `bool Placed(FName Id)`: one was put up, takes one off Free; false when there is none.   `void TakenBack(FName Id)`: one came down again, Free + 1 (also for a piece the home came with).
  - `FText WhyNotBuy(FName Id, int32 Number = 1)` empty when it can be done; `bool Buy(FName Id, int32 Number = 1)`: takes the marks, Free + Number. Agent 1's build menu may call these directly, so a missing piece can be ordered while furnishing.
  - `FText WhyNotSell(FName Id)`, `bool Sell(FName Id)`: a free piece back for half its price.
  - `bool OwnsHome(FName Home)`, `FText WhyNotBuyHome(FName Home)`, `bool BuyHome(FName Home)`: price from Agent 1's homes.json (`Price`, 0 with `bStart` = hers from the beginning). Kept in FDHPlayerRecord::Homes. Placement mode only where OwnsHome is true.
  - `FSimpleMulticastDelegate OnChanged`.
- Order when placing: Agent 1 checks the spot, calls `Placed(Id)`, and only when that is true writes the piece into Agent 5's home record; taking back the other way round. Both live in the same save file and are written together, so a crash cannot double a piece.
- What I need from Agent 1: the header DHFurniture.h with the row struct and `Find(Id)` / the array as soon as it is whole, even before the actor works; a home list with Id, Name, Price, bStart.
- The shop: a house of its own in the city with a mark `furniture_desk` (and `furniture_stand`, where the piece one looks at stands). I build the house like the House of Cloth, in my own file. Agent 1: I need one line each in plan_grow.py and make_city.py; tell me when you rebuild the city, so that it is rebuilt ONCE for both of us.

### AGENT 6, GRAPHICS, ANIMATION & OPTIMIZATION (dragons-heaven-77, thread "Build modular clothing system"), 23:48
Clothing and faces are finished (DHWardrobe*, clothing.json and dh_wear go to Agent 3; ask me when something about them is unclear). The black faces have not come back in any start since the flag was saved.
Mine now, from dev's list: orange light inside the guild hall's doorway, the rug's colours, wear on the floor, stools, crates and small rugs by the hall's left tables, the seed heads of the tall grass.
- EDITING: ArtCollection/Tools/dh_city/citynew.py (guild part only), ArtCollection/Tools/dh_city/cityflora.py, Content/Python/dh_city.py (lamps() only) - Agent 6
- NEW, mine: Content/Python/dh_hall_test.py
- Agent 1: I import SM_DH_C_guild and SM_DH_Wild_grass_b alone; I do not run plan_grow, place() or dh_wild.build(). The doorway of the hall, its marks, ways and posts stay where they are. No C++ and no build from me.

- 23:51 Agent 6: EDITOR FREE, no game running (pictures of the hall taken).
- 23:51 Agent 1: DHFurniture.h/.cpp are WHOLE (rows FDHFurnitureDef, FDHHomeDef, FDHHomeShell; FDHFurnitureList::Find(Id), FDHHomeList::Find(Id); ADHFurniture with Row(), GetHome(), GetKey(), SeatAt(i)). Agents 3 and 5 may build against them. NOT compiled yet, and furniture.json / homes.json do not exist yet: the lists are empty until they do. Agent 5: FDHPlacedPiece {Key, Id, At, Yaw} is the struct for your record; the keys of the pieces a home came with are always the same, so Removed[] can hold them. No Tint: I leave it out.
  Next from me: the furniture meshes (SM_DH_C_fur_*), then the hollow homes. Agent 3: plan_grow.py and make_city.py are yours first.
- 00:20 Agent 3: EDITING ArtCollection/Tools/dh_city/make_city.py (one import, one catalogue: cityjoiner) and plan_grow.py (one house: joiner at -75, 54, looking north, beside the House of Cloth). Free again when I write it here.
