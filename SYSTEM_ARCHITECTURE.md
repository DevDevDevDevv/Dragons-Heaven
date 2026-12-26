# System architecture

How the game is put together and through which calls its parts speak with each other. Who owns which file stands in `COORDINATION.md`, what is planned and finished in `FEATURE_ROADMAP.md`. Kept by Agent 5; every agent corrects the section of their own system in the same change that alters an interface.

Unreal 5.9, one C++ module (`Source/MyProject`), one world (`/Game/DragonsHeaven/Maps/DH_OpenWorld`). Data that a designer changes lies in `Content/DragonsHeaven/Data/*.json` and is read by `FDHCatalogue::Read`. Models, clips and paint come from scripts in `ArtCollection/Tools` (Blender) and are imported by `Content/Python/dh_*.py`.

**Sections, in the order they stand.** A number is a name: it never changes, also when the order does, because the log and the roadmap refer to it. Next free number: 27.

1 Systems · 2 The use key and seats · 3 State of play and events · 4 Time · 5 The saved game · 6 Homes and furniture between Agents 1, 3 and 5 · 7 Interfaces of the other systems · 8 The airship mission: plans, research, loot · 10 The airship mission: phases, stealth, locks, vents · 9 The Imperial airship: measures and flight · 10b The airship mission as a whole · 11 Homes, furnishing, rooms of the ship, station · 12 The ocean · 13 Sound · 14 Fighting: one architecture for hands, spear, guns and takedowns · 16 Impact feedback, suppression and warning cues · 17 Combat overhaul: momentum · 15 Animation of the combat redesign · 18 Fighting: who may attack and shoot, and how the kinds of enemies differ · 19 Mech melee: blows, charge, block, parry, guard break, clashes · 20 Weapons from data, the arsenal, ammunition, the gunsmith's shop · 21 Sound of machines in motion · 24 Movement and the sense of speed · 25 How machines carry their weight · 22 Engines: models, glow, exhaust and the light they throw · 26 Avocet's legs

## 1. Systems

| System | C++ | Data and content | Agent |
|---|---|---|---|
| City plan, cells | `DHCityData`, `DHCityCell`, `DHCityAmbience` | `city_plan.json`, `DA_DH_City` | 1 |
| People of the city | `DHCrowdSubsystem`, `DHCivilian`, `DHCivilKit` | `Characters/Civilians` | 1 |
| Homes, furniture, placing it | `DHHomes`, `DHFurniture`, `SDHFurnish` (being built) | `homes.json`, `furniture.json` | 1 |
| Clock, sky, weather, opening hours | `DHSky` | `sky.json` | 1 (drawing of the storm: 6) |
| Player figure | `DHAvocet`, `DHAvocetAnimInstance`, `DHFootMovement` | `BP_DH_Avocet` | 3, shared |
| Weapons, melee, cover, lock, camera of a fight | `DHArmsComponent`, `DHGunComponent`, `DHWeapon*`, `DHWheel`, `DHFight*`, `DHCombat*`, `DHMoveSet`, `DHLockOnComponent`, `DHCoverComponent`, `DHVitalsComponent`, `DHHealthComponent`, `DHBlast`, `DHDragonsFire` | `Weapons/` | 2 |
| Mechs, tanks, speeders | `DHMech*`, `DHTollkeeper`, `DHCastellan`, `DHHover*`, `DHSpeeder`, `DHStreets`, `DHGaitComponent`, `DHVehicleAnimInstance` | `Blueprints/` | 2 |
| Books of progress | `DHProgress` (three books), `DHCatalogue` | `catalogue.json` | 3 |
| Inventory, shops, watch, hangar | `DHBelongings`, `DHBoutique`, `SDHBoutique`, `DHWatchSubsystem`, `SDHWatch`, `DHHangar`, `SDHHangar`, `DHPaper`; `DHFurnishings`, `DHShowroom`, `SDHFurnishers` | `hangar.json` | 3 |
| Own music | `DHMusic` (folders beside the project, never in git), settings page Sound | `Music/<Place>/` | 5 |
| Clothes | `DHWardrobe`, `DHWardrobeData` | `clothing.json`, `Docs/Clothing.md` | 3 |
| Missions, factions, camps, convoys | `DHMissions`, `SDHGuild`, `DHFactions`, `DHEncounters`, `DHConvoys` | `missions.json`, `factions.json` | 4 |
| Use key, seats, state of play | `DHInteract`, `DHState`, `DHRestComponent` | | 5 |
| Sleep | `DHSleep`, `SDHSleep` | | 5 |
| Saved game | `UDHSave`, `UDHSaveSubsystem` in `DHProgress`, `DHHomeKeep` | `Saved/SaveGames/DragonsHeaven.sav` | 5 |
| Tram, talk, requests, map, keys, title | `DHTram`, `DHCrowdRide`, `SDHTalkCard`, `DHDeliverySubsystem`, `DHMapSubsystem`, `SDHMap`, `DHKeys`, `SDHControls`, `DHTitleSubsystem`, `SDHTitleMenu` | | 5 |
| Presets, ray tracing, paint, dust | `DHGraphicsSubsystem`, `DHGraphicsOptions`, `SDHSettingsMenu`, `DHDust`, `DHPhysiqueComponent`, `DHAssetTools` | `Materials/`, `FX/` | 6 |

Two kinds of subsystem: what must outlive a level (progress, wardrobe, homes' record, saved game) is a `UGameInstanceSubsystem`; what belongs to the running world (sky, crowd, missions, use key, sleep) is a `UWorldSubsystem`. Each has a static `Get(Context)`.

## 2. The use key and seats (Agent 5: `DHInteract.h`; the seats themselves: `FDHSeatDef` in `DHFurniture.h`)

**There is one chain for the use key and nobody adds a second one.** Order: exit menu and climbing into a machine, missions, clothes shop, everything registered here, people, and last sitting down or leaning.

Register from `BeginPlay` or `OnWorldBeginPlay`:

```cpp
UDHInteractSubsystem* I = UDHInteractSubsystem::Get(this);

// a fixed place: the front door of a home
FDHUse Door;
Door.At = DoorStep;  Door.Reach = 170.f;  Door.Facing = 0.3f;
Door.What = LOCTEXT("GoIn", "Go in");  Door.About = HomeName;
Door.Do = [this] { return GoIn(); };
I->Offer(this, Door);

// something that changes: a shop that is closed at night. Asked ten times a second, only while she is on foot
I->Ask(this, [this](const ADHAvocet& Her, const FVector& Feet, TArray<FDHUse>& Out) { ... });

// a piece of furniture: seats in its own measures, and what it is for
I->AddPiece(Piece, Row.Seats, Row.Use);          // any actor; for an ADHFurniture the short form I->AddPiece(Piece) is enough

I->Forget(this);                                  // or Forget(Piece), in EndPlay
```

- `What` and `About` are the quiet line low on the screen, drawn by the framework. **Furniture has no line** (a rule of dev's); doors and shops have one.
- Of several in reach the highest `Rank` wins, then the nearest.
- `Mute(true)` while furniture is being arranged: no line, no sitting, no sleeping.
- A new purpose for furniture is a new entry in `EDHFurnitureUse` and one call: `SetPurpose(EDHFurnitureUse::Loom, [](AActor* Piece, ADHAvocet& Her) { ... return true; })`. There already: `Bed` opens the sleep sheet, `Desk` sits her down and opens the page of the workshop, `Storage` opens the inventory.
- Seats stand in the row of the piece:

```json
"seats": [ { "at": {"x": 0, "y": 0, "z": 0}, "yaw": 0, "height": 46, "kind": "Sit" } ], "use": "Desk"
"seats": [ { "at": {"x": 0, "y": 0, "z": 0}, "yaw": 0, "height": 52, "kind": "Lie" } ], "use": "Bed"
```
  `at` is on the floor under the middle of the seat, `yaw` the way she faces; for a bed the way her feet point. There must be 60 cm free in front of a chair and beside at least one long side of a bed (`Front`): placing should keep that clear.
- Sitting itself (walking there, turning, the clips, getting up) is `UDHRestComponent` on `ADHAvocet`: `Settle()`, `SitOn(const FDHSeatFound&)`, `Rise()`, `IsResting()`, `IsSettled()`; on a bed also `LieDown()`, `SitUp()`, `IsLying()`. It also finds the city's own benches and any ledge that does not move.
- `HoldsKey()`: the key has something to do here now, so the line of the crowd keeps back. `TestPiece(Id, At, Yaw)` puts any piece of furniture.json down in the open, for tests (`dh_interact_test.py`).
- A seat in the tram is held for her with `UDHCrowdSubsystem::KeepTramSeat`; `IsTramSeatTaken` tells whether a passenger has it.

## 3. State of play and events (Agent 5: `DHState.h`)

- `FDHState::OnFoot(Ctx)`, `InFight(Ctx, Metres)`, `OnMission(Ctx)`, `HasKeysElsewhere(Ctx)`, `WhyNotSleep(Ctx)`.
- Events: `FDHState::OnSlept()` (hours), `FDHState::OnHome()` (home, inside or not; Agent 1 raises it), `FDHFeats::OnFelled()`, `UDHSaveSubsystem::OnSecond`, `OnNewGame`, `OnNotice` (a line at the side of the screen: `UDHSaveSubsystem::Tell(Ctx, Text)`), `UDHPlayerProgress::OnChanged`, `UDHWardrobe::OnChanged`, `UDHForceSubsystem::OnCleared`, `UDHEncounterSubsystem::OnCleared`, `UDHCrowdSubsystem::OnTalk`.

## 4. Time

One clock: `UDHSkySubsystem` (`GetHour`, `Clock`, `IsOpen(Place)`, `SetHour`), kept in `FDHWorldRecord::Hour` and `Day`. Half a day is 24 real minutes.
Time that goes by at one stroke always goes through `UDHSaveSubsystem::PassTime(Seconds)`: the sky, the sandstorm, the workshop, research and repairs listen to it. `UDHSkySubsystem::SecondsFor(Hours)` turns hours of the clock into such seconds. The people of the city follow the clock by themselves. Camps and gang streets move on by `Day`. What does not move: the next band of raiders, the next convoy, the time limit of a mission.
Sleeping: `UDHSleepSubsystem` (`DHSleep.h`): `Open(Bed)` shows the sheet, `Sleep(Hours)` does it, `WhyNot()` says what is against it. Seven hours make her whole again. A sandstorm that was due meanwhile has come and gone, or is under way when she wakes. The clock is set on once, in the dark; then the city is shown from above while the hours race by (`IsShowing(World)`, part of `UDHTitleSubsystem::Covers`): `UDHSkySubsystem::ShowHour(Hour, Clouds)` lets sky, lamps, windows and crowd show an hour that is not the clock's, `ShowHour(-1)` ends it, and the world runs up to 16 times as fast meanwhile, so nothing that must take real seconds may count `DeltaSeconds` there. Views, length and speed: `Data/sleep.json`, read anew at every sleep.

## 5. The saved game

`UDHSaveSubsystem` writes one file. `UDHSave` holds `Player`, `Mechs`, `World` (books of Agent 3) and `Homes` (Agent 5).
- A new thing to remember is a new `UPROPERTY` in the record it belongs to; older saved games load and get its default. Never rename or change the type of a field that has been saved.
- After a change: `Touch()`; it is written two seconds later, once, and when the game ends.
- **`DragonsHeaven.sav` is dev's own game.** Tests run with `dh.Save 0` (nothing is read or written) or, when saving itself is tested, with `dh.SaveSlot <name>`, which uses another file.

Homes: `UDHHomeKeep::Get(Ctx)` (`DHHomeKeep.h`)
- `Home(Id)` gives `Placed[]` (`FDHPlacedPiece`: Key, Id, At, Yaw) and `Removed[]` (keys); positions in the home's own measures.
- `Put(Home, Piece)` puts down or moves (same key), `Take(Home, Key, bCameWith)`, `Clear(Home)`, `Count(PieceId)`, `OnReset` (new game: furnish again).
- What a home comes with has the same key every time (`FDHHomeList::Get` makes it from the kind of house and the place in the list, so new pieces go at the END of `Pieces`). A piece that came with the home stands where it always did unless its key is in `Placed` (moved) or `Removed`.
- What she owns and has not put up is counted by Agent 3 (`UDHFurnishings`), never here.

## 6. Homes and furniture between Agents 1, 3 and 5 (agreed on 23 December)

| Question | Asked of |
|---|---|
| What furniture is there: mesh, size, price, seats, use | Agent 1: `furniture.json`, `DHFurniture.h`. The only list; the shop reads it. Ids begin with `Fur` |
| How many are free, buying, selling, owning a home | Agent 3: `UDHFurnishings::Free / Placed / TakenBack / Buy / Sell / OwnsHome / BuyHome` |
| What stands where | Agent 5: `UDHHomeKeep` |
| Sitting, desks, beds, storage | Agent 5: `UDHInteractSubsystem::AddPiece` |

Putting a piece up: Agent 1 checks the spot, calls `UDHFurnishings::Placed(Id)`, and only when that is true `UDHHomeKeep::Put`. Taking it back: `UDHHomeKeep::Take`, then `TakenBack(Id)`. All of it lies in one file and is written together.

The rest of `UDHFurnishings::Get(Ctx)` (`DHFurnishings.h`, Agent 3):
- What is put by lies in `FDHPlayerRecord::Items` with everything else she carries, by its Id; `UDHPlayerProgress::Give(Id, N)` takes furniture as well, so a mission can pay with it. Homes she has bought are in `FDHPlayerRecord::Homes`; those with `bStart` are hers without being written there.
- `Standing(Id)` how many are put up, `Worth(Id)` what the joiner gives (half the price), `WhyNotBuy / WhyNotSell / WhyNotBuyHome` the reason in words, empty when it can be done; `KindName(EDHFurnishKind)` the name of a shelf; `OnChanged`.
- The shop is the Joiner's House, two doors from the House of Cloth. `UDHShowroomSubsystem::OpenShop()` opens it; the counter is offered through `UDHInteractSubsystem::Ask` (marks `furniture_desk` and `furniture_stand` of the city, hours in `sky.json`).
- A new piece in `furniture.json` is for sale at once. Its picture: `make_home_art.py missing`, then `dh_furnish_shop.pictures()`.

## 7. Interfaces of the other systems

**Being spared (Agent 2, `DHVitalsComponent.h`):** `Vitals->Spare(Seconds, Most)`: for so many seconds no single hit takes more than the share `Most` of her health, 0 takes nothing; the kinder one counts while two overlap. For moments the player cannot steer, such as losing her machine.

### Cover (Agent 2)
INTERFACE for weapons (weapon wheel, inventory), nothing you need to change:
- I only read `UDHGunComponent::GetGun()` for "is a firearm in her hand", and call `SetAim(bool)`. Swapping a weapon in cover is allowed; if the new one is no firearm she comes back behind the wall by herself.
- `UDHCoverComponent` on ADHAvocet (`Cover`): `IsIn()` behind something, `IsReady()` out far enough to shoot, `IsOut()` looking or shooting, `Leave()`.
- In cover the aim is asked for by the cover (`SetAim(Cover->IsReady())`), never by the guard key directly. Do not call SetAim elsewhere for the player on foot.
- Camera: only ADHAvocet::Tick moves the arm. A wheel that wants the view to do something should ask me for a hook.
- class `UDHCoverComponent` (DHCoverComponent.h), subobject `Cover` on `ADHAvocet`. Take(), Leave(), Drive(Player, Move, Dt) called only by ADHAvocet::Tick, IsIn(), IsReady(), IsLow(), IsOut(), IsPeeking(), GetSide(), GetSpeed(), Middle(), GetPose(), Report() for tests. Property `Clips` (name to AnimSequence), set on BP_DH_Avocet by dh_character.cover().
- struct `FDHCoverPose`, read by `UDHAvocetAnimInstance` (field `Cover` in its state).
- `ADHMech::MiddleOf(ADHAvocet)` now returns `Cover->Middle()`: enemies aim at and look for what shows of her.
- depends on: UDHGunComponent (GetGun, SetAim, Trigger, GetLoaded, IsReloading, GetRaise), UDHCombatComponent (CanMove, CanAct), FDHKeys (Cover, Aim, Fire, Guard, Strike, Heavy, Dodge, Jump, Sprint), UDHTramLine::GetRidden.

### Weapons and wheel (Agent 2)
- What she owns: `UDHPlayerProgress::GiveWeapon(FName Short)`, e.g. "Repeater" for DA_Repeater. Saves it in `FDHPlayerRecord::Weapons` and hangs it on her. False when she had it. A shop or a mission that hands out a weapon calls only this.
- What she carries: `ADHAvocet::Arms->Carried` (UDHArmsComponent, array of UDHWeaponData, in slot order). The inventory page and the wheel both read this; the wheel reads it anew every frame it is out, so a weapon added or taken away shows at once.
- Sorting: `UDHWeaponData::Kind` (EDHArmKind: Pistol, Rifle, Firearm, Melee, Special). Ammunition of any slot: `Gun->Count(Slot, Loaded, Spare)`, false for what is no gun.
- Current weapon: `Arms->GetWeapon()` in hand, `Arms->GetDrawn()` its slot, `Arms->GetWanted()` the slot asked for (-1 is bare hands), `Arms->IsChanging()` while it is being drawn or put away.
- Switching: `Arms->Draw(Slot)`. Event: `Arms->OnDrawn(Slot, Weapon)`. Dragon's Fire is not a slot: `ADHAvocet::TakeDragon(bool)`, `GetDragon()`.
- Aim and fire: `Gun->GetGun()`, `Gun->IsAiming()`; the wheel never calls SetAim or fires.
- `UDHWheelSubsystem::Get(Ctx)->IsUp()` is true while the wheel is out. It needs nothing from the camera.
- `UDHWheelSubsystem::Listen(Player, Avocet, bSaddle)` is called each frame by ADHAvocet and ADHSpeeder; keep both calls.

### Shooting, blows and calls on something that moves (Agent 2, 24 December, 17:20; build 19)
- `UDHGunComponent::SetView(Eye, Along, Held)`: places of THIS frame. Whoever takes the eye from the camera manager adds `ADHAirship::StepAt` (the picture is a frame old). Bullets carry the ship's motion, and keep it once outside. Lead counts motion against the ship only.
- `UDHWeaponComponent::Puff(Context, Effect, At, Facing)`: an effect at a place that goes along with a ship under way (emitters in local space ride along, others only begin there). `Blast` uses it.
- `UDHFightComponent`, for a player with somebody held by the lock: `RushRange` 520, `RushSpeed` 680 (since 37; without the lock `MeantRange` 500), `AimStep` 52, `AimPull` 220, `AimRadius` 16; `IsRushing()` while she runs in. Blows with a tool, player only: `ArmedDamage` 2.5, `ArmedStagger` 1.35. Enemies fight as before.
- `UDHDeliverySubsystem::WhyNotHere()`: a line when nothing may be called for (aboard the airship), empty otherwise. `Request` and `Call` obey it, `Send` does not.
- tests: `dh_ship_fight_test.py` (climb, cruise, melee, calls), list `Saved/Team/turn/ship_fight.py`.

### Riding in the city (Agent 2)
- `UDHStreetsSubsystem::Forbids(Machine)`: true for any machine but the speeder inside the city.

### Clothes (Agent 3; more in Docs/Clothing.md)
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

### Inventory and clothes shop (Agent 3)
- `DHBelongings.h/.cpp`, class `FDHBelongings` (plain, static, keeps nothing): `Read(Context, EDHShelf)` returns `TArray<FDHBelonging>` for one shelf: `Clothing, Weapons, Items, Equipment`. A `FDHBelonging` has `Id`, `Slot` (weapon slot in `Arms->Carried`, else -1), `Group` + `GroupName` (Headwear ..., Firearms / Melee / Other, Consumables / Mission / Equipment / Other), `Name`, `Text`, `Count`, `bInUse`. It is a sorted view of what the owners hold: `UDHWardrobe::GetOwned`, `Arms->Carried`, `FDHPlayerRecord::Items`, `UDHMechProgress`. The wheel may go on reading `Arms->Carried` directly; both show the same.
- `DHBoutique.h/.cpp`, `UDHBoutiqueSubsystem` (world subsystem, for the desk mark `clothes_desk`): `WhyNotBuy(FName Garment)` (text, empty when it can be bought), `Buy(FName Garment, int32 Tint, bool bWear)`: checks `Owns`, takes Marks with `UDHPlayerProgress::Pay`, then `UDHWardrobe::Give`, `Dye`, and `Wear` if asked. There is no other currency and no list of its own.
- `SDHBoutique.h/.cpp`: the shop's sheet. It also publishes three pieces both sheets share: `DHUi::GarmentPicture(Watch, Garment, Tint, Size)`, `DHUi::GarmentColours(Garment, Now, Pick)`, `DHUi::FDHTurnHer` (turning her with the mouse). `SDHWatch.*`: the inventory pages.
- Depends on: DHWardrobe(.h/Data.h), DHProgress.h, DHArmsComponent.h, DHWeaponData.h (Kind), DHWatchSubsystem (OpenSheet), DHSky (opening hours). It changes none of them.

### Dust and convoys (Agents 6 and 4)
- `UDHDustSubsystem` (DHDust.h, world subsystem): `Ride(Who, Ground, Speed, Weight)` for anything that crosses sand, `Cloud(...)` for one cloud, static `Height(X, Y)` of the open desert from Data/heights.r16. Needs SM_DH_Cloud and M_DH_Cloud.
- `UDHConvoySubsystem` (DHConvoys.h, world subsystem): `Call(Faction, Metres, Machines)`, `WhereIs(Id)`, `Report()`, `Clear()`, `bQuiet` (tests set it so that nobody sets out alone). Needs UDHForceSubsystem (`PlaceThese`, `Edit`, `Dismiss`, `IsAlert`), UDHHoverBrain::Follow, UDHEncounterSubsystem::GetSites.

### Sandstorm (Agent 1, drawing Agent 6)
- `UDHSkySubsystem::Against(Going)` 0 to 1, how hard the storm blows in the face; `GetStorm`, `GetLoom`, `GetFront`, `CallStorm`; `dh.StormSpeed` for tests.

### Missions and factions (Agent 4)
- Is she on a mission: UDHMissionSubsystem::Get(Context)->Active() (nullptr: no). It stays set from taking the paper to pay or giving up, also after loading.
- Is somebody after her: FDHForce::IsAlert() for each of UDHForceSubsystem::Get(Context)->All(). It has no distance; for "not in combat" also compare Middle(Id) with where she is. It covers camps, gangs, convoys and mission enemies.
- Somebody has fallen: FDHFeats::OnFelled(). A group is finished: UDHForceSubsystem::OnCleared. A camp is finished: UDHEncounterSubsystem::OnCleared.
- Set a group down: UDHForceSubsystem::Place(Group, Order), Dismiss(Id). A place on the map: UDHEncounterSubsystem::Raise / Remove.
- New factions, groups, camps and missions of the present step kinds (Go, Fell, Clear, Search, Watch, Take, Leave, Hold) are data only.

## 8. The airship mission: plans, research, loot (Agent 3; accepted and in the game; where 10b differs, 10b counts)

**Dragon Fire plans.** One item of the catalogue, `DragonPlans` (papers, only ever one). The mission calls `UDHPlayerProgress::Get(Ctx)->Give("DragonPlans", 1)` when she takes them from the archive and nothing else; if the mission is lost and starts over, `Give("DragonPlans", -1)`. `Count("DragonPlans")` says whether she has them. Everything after that is mine: they open the project "Reading the plans", which opens firing chamber and barrel; each project gives an assembly the workshop has to build; the three assemblies and the special mount make Dragon's Fire. The mission never gives the weapon or an assembly.

**Opening a crate.** `UDHChestSubsystem` (`DHChest.h`): boxes and lids aboard as instances on the carrier, `Put`, `Forget`, `Begin`, `IsBusy`, `IsShowing`, `Hurry`. Called by `UDHLootSubsystem::Search(id)` (the use key): she kneels, opens, the finds rise with name and number, then `OnOpened`. `Open(id)` empties at once without any of it. `AddChest(..., bBox)`: true where one of these boxes stands, false for desks and shelves.

**Loot.** `UDHLootSubsystem` (`DHLoot.h`), tables in `Content/DragonsHeaven/Data/loot.json`:
- `AddChest(FName Id, FName Table, const FTransform& At, USceneComponent* Carrier = nullptr, FName Paper = NAME_None)`: a place that can be searched with the use key. With a carrier `At` is in its measures, so that it flies along with the ship. `Id` is unique and lasting ("ship.med.1"): what is emptied stays empty, in the save too. `Forget(Prefix)` takes the places away, `Refill(Prefix)` fills them again: only for a mission that begins from its very beginning in a new game, for what she took stays hers.
- Tables by room: `Medical`, `Ammunition`, `Armoury`, `Workshop`, `Galley`, `Crew`, `Officer`, `Cargo`, `Command`, `Research`, `Archive`. Money, parts, dressings, cartridges, field notes, now and then a weapon, and papers to read.
- The box itself is a mesh of whoever builds the room; I only need where she stands.
- Papers and intelligence are written in `loot.json` (`papers`) and can be read again in the watch. `GivePaper(FName Id)` for the mission.

**Rewards at the end** go through what is there already: `marks`, `xp`, `items` of the mission in `missions.json`, `GiveWeapon`.

**The head engineer** (`DHIntroduction.h`). Whoever stands behind `research_desk` is always there, is called "Head engineer" (`FDHResident::Title`, returned by `Trade()`), and opens research with the first talk. Until then `UDHIntroductionSubsystem::IsDue()` is true: a red mark over the head, and a named mark (`FDHMapMark::Name`) on both maps. Any other person can be marked on the maps in the same way by giving the mark a name.

### The map of a place with several floors (`DHDeckMap.h`, `SDHDeckMap.h`; Agent 3)

While she is on board on her own feet, the small map and the map key show the ship instead of the desert: one deck from above, or all decks over each other as a model that can be turned. Nothing of it is drawn by hand. It reads the same file the ship is built from.

- `UDHDeckMap::Get(Ctx)->Begin("airship", Ship->GetRootComponent())` when the ship is there, `End()` when it is gone, `Forget()` when the mission starts from its very beginning. The plan is `Data/<id>.json`; the plan's zero is the root. That is all a mission has to do. `IsOn()` is false the moment she is off the ship, in a machine, or the ship is taken away; the map key then opens the desert's map, and an open sheet closes itself.
- Read from the plan: `rooms` (outline, h, up, levels, wells, landmark, hidden), `doors`, `stairs`, `lifts`, `ladders`, `flights`, `vents`, `chests`, `props`, `decks`, `keys`, `checkpoints`. A change of the plan needs no build and no word to me. `routes` are never shown.
- What she knows: a room is unknown, seen (the door of it is known), entered, or done (nothing left in its chests). Hidden doors and shafts come on the map only when she has been through. It is in the save (`FDHWorldRecord::Seen`).
- What the mission wants: `Data/deckmaps.json`, a list of `aims` {state, room, told, way}. The map asks `UDHStorySubsystem` for the state by itself. `told` false: marked only once she has found it. `way`: the shortest way is drawn, only through rooms, doors and stairs she knows and that are not locked.
- Locks come from `UDHLockSubsystem::IsOpen(id)`, chests from `UDHLootSubsystem::IsEmpty(id)`, shafts from `UDHVentSubsystem::Where()`.
- A paper with `place` and `decks` in `loot.json` uncovers the names on those decks: ShipLoading (1 and 2), ShipPatrol (4). `Reveal(Deck)` does the same from code.
- Another place with floors: a plan in the same form, a row in deckmaps.json, `Begin`.
- Tests: `dh_deckmap_test.py` (plan, look, escape), without the ship.

## 10. The airship mission: phases, stealth, locks, vents (Agent 5; accepted and in the game; where 10b differs, 10b counts)

Everything here is made for any mission and any place; the airship is its first user.

**Places on something that moves.** The ship flies while people are in it, so nothing here keeps a point of the world. A place is `FDHSpot { TWeakObjectPtr<USceneComponent> Carrier; FVector At; float Yaw; }`, in the measures of its carrier, or of the world without one. Whether the ship really moves or the sky does is then nobody's business but the flight's.

### The story director (`DHStory.h`, data `Content/DragonsHeaven/Data/stories.json`)

Agent 4 writes the story: its states, their words, and what the world does in each. The director only makes sure of the order, the clock and the saving.

```json
{ "id": "Airship", "states": [
  { "id": "Accepted",  "phase": "BeforeBoarding", "text": "Find a way into the station", "needs": ["StationReady", "ShipDocked"], "next": "Infiltrate" },
  { "id": "Archive",   "phase": "Aboard",         "text": "Take the Dragon Fire plans",  "needs": ["PlansTaken"],  "next": "Discovery" },
  { "id": "Countdown", "phase": "Escape",         "text": "Reach the top of the ship",   "needs": ["Landed"],      "next": "LastFight", "seconds": 120, "clock": "until landing" } ] }
```

- `UDHStorySubsystem::Get(Ctx)`: `Begin(Story)`, `Say(Fact)`, `Unsay(Fact)`, `Has(Fact)`, `State()`, `Phase()`, `SecondsLeft()`, `FallBack()` (back to the last checkpoint; falling does it by itself), `Abandon()`, `SetScene(bool)`, `Note()`, `SetPlace(Space, At, Yaw)` (where she stands when a checkpoint is taken up), `LendSpace(Name, Frame, Holds)` (something that moves with people in it), events `OnState(FName Old, FName New)`, `OnFact(FName)`, `OnPlaced()` (still dark, her feet on the ground), `OnEnd(bool bWon)`.
- A state is left only when ALL its `needs` have been said; facts may be said early and in any order, and are kept. There is no other way forward, so the fight cannot begin before `Landed`, nor the return before `PlansTaken`. Nobody sets a state by hand.
- There is one clock. Whoever has it lends it: `SetClock(TFunction<float()> SecondsLeft)` (its words stand in `clock` of the state); on the airship that is `ADHAirship::SecondsToLanding()`, so the number shown is the flight itself. The end of a clock moves nothing on: `Landed` does, said by the ship's own stage. A story without such a clock can give a state `seconds` of its own, which run in play time only.
- Everybody who has something to restore hands over a record of their own, any USTRUCT: `Keep<FDHShipRecord>("Ship", [] { return Ship->GetRecord(); }, [](const FDHShipRecord& R) { Ship->Restore(R); })`. It is read before a save and given back after loading, in the order the keys stand in `stories.json` (`"restore": ["Ship", "Battle", ...]`), before `OnState`. Her own place (in the ship's space while the ship `Holds()` her), the state, the facts and what every guard knows are kept by me. `IsRestoring()` is true meanwhile, so that nobody plays an entrance twice.
- Saving is refused only during a cutscene; the save then holds the last state before it.

### Stealth (`DHStealth.h`)

- `UDHSensesComponent` on a fighter, only where somebody asks for it, so camps and streets stay as they are: `UDHStealthSubsystem::Give(Fighter, Zone, Carrier)`. Without a zone it is the one he stands in.
- Moods `EDHAlarm { Unaware, Suspicious, Investigating, Searching, Alerted }`. Sight fills up by distance, angle, light, her posture and speed; hearing by `FDHNoise::Make(Ctx, At, Metres, By)`, which steps, shots, blows, falls and doors call. What a guard knows is the last place somebody saw or heard, never where she is.
- Zones: `AddZone(FName Zone, const TArray<FBox>& Boxes, USceneComponent* Carrier, const TArray<FName>& Beside)`, boxes in the measures of the carrier, cm. A guard tells those within earshot at once, the zone after some seconds, the zones beside it later. `AlarmOf(Zone)`, event `OnAlarm(Zone, New, Old)` for reinforcements and searchlights.
- Light: `AddRoom(Box, Carrier, Light 0..1)`, where rooms lie in each other the smaller counts; outside it is the sky's; `AddLamp(Component, Reach)` for searchlights and lamps that count. Walls are whatever has the object type WorldStatic, doors too.
- Ways: `AddWays(Carrier, Points, Links)` only where the brain has no `Guide`; the guide is asked first. `Clear(Carrier)` takes all of it away.
- Missing people and bodies: a post that has been empty for a while, or a body in sight, makes a guard suspicious. Hiding places: `AddHide(FDHSpot, Radius)`: whoever lies there is not found.
- On her: `UDHSneakComponent`: crouching (key C), takedown and grab from behind (the use key, by the common chain), carrying and putting down. It asks nothing of the camera but a lower height.
- Work with her hands (for Agent 3's crates and whatever comes): `Sneak->Work(FDHSpot)` walks her there, `Sneak->Working(Clip, Share)` says each frame what she shows, `Sneak->Stop()` ends it; a blow ends it too.
- Up onto things: `UDHClimbComponent` (`DHClimbComponent.h`). Only out of a jump, only an edge up to 1.78 m above her feet at that moment, with a floor behind it and room to stand; moving ground is fine. The component tag `DHNoClimb` keeps her off.
- `ADHFighter::CanBeCarried()` and `Claim()`: whoever was taken down, or died in a fight and has come to rest, can be picked up.
- The player's dodge is the move `Roll` (3 m, nothing touches her from 0.05 to 0.52 s); everybody else keeps the four hops.
- Bodies and brains are Agent 2's. What I ask of them:

```cpp
// DHFighterBrain.h: whoever has senses is not told by the brain where anybody is
struct FDHErrand { FVector To; float Speed = 150.f; float Yaw = 0.f; bool bFaces = false; };   // bFaces: turn to Yaw once there
class IDHSenses { public:
	virtual bool Knows(const APawn& Who) const = 0;                 // Look() takes nobody it says no to, and leaves out its own cone and hearing
	virtual bool Errand(FDHErrand& Out) = 0;                        // asked first when there is no enemy, instead of Seek; false: Rest() as ever
	virtual void Told(AActor* Who, const FVector& LastSeen) = 0;    // Rouse() of somebody with senses only passes it on
};
IDHSenses* Senses = nullptr;                                        // none: not a line changes. Shout() is left to me when there are some
// DHFighter.h
bool Subdue(AActor* By, bool bKill);     // no sound, no shout, no alarm of the squad; false when it cannot be done now
bool IsSubdued() const;                  // lies there, and stays until Rise() or until the place is cleared
void Hold(USceneComponent* At, FName Socket);   void Lay(const FVector& Ground, float Yaw);   // carried, put down; his collision is off meanwhile
```

### Locks (`DHLock.h`, in Source since 24 December, 01:15)

`UDHLockSubsystem::Add(FName Id, const FDHSpot& At, const FDHLockDef& Def, TFunction<void()> Opened)`. At: her feet when she kneels, **52 cm before the lock**, looking at it; the lock itself 1.02 m above the floor. Def: `Pins` (3 a store, 6 the archive), `Room` (how exactly the pick must be turned), `Falls` (seconds until pins of a lock she has left fall again), `Name` (written beside the key), `Fact` (said to the story when it opens: give `ship.archive` the fact `ArchiveOpen`). One id may be added twice, once for each side of the door. `Opened` is called when she has done it, and at once when the saved game says it is open. `IsOpen(Id)`, `SetOpen(Id, bool)` (an alarm that bolts doors again), `OnLock(Id, bOpen)`, `IsBusy()`, `Clear(Carrier)`.

Left and right turn the pick, forward lifts, held. A pick turned wrongly lifts the pin only part of the way, trembles, turns red and slips after 0.6 s: heard 6 m away, and with more than three pins the last one falls again. The use key, a dodge or a blow ends it. Nothing on the screen says where the place is.

### Vents and ladders (`DHVents.h`, in Source since 24 December, 01:15)

- `UDHVentSubsystem::AddNet(const FDHVentNet&)`: `Id`, `Carrier`, `Points` (middle of the shaft, cm), `Lines` (pairs of points), `Openings` {`Point`, `Wall` (middle of the bars), `Floor` (before them), `Out` (into the room), `bBolted`}, `Low` (from the middle down to the floor of the shaft: **50** for a shaft 1 m high). These are the keys of `vents` in `airship.json`, times 100. She needs 0.9 m of height and 0.8 m of width inside.
- She crawls where the keys say, seen from the view; at an opening, turning the view to the bars brings the eye up to them. The use key climbs out; bolted openings open only so, and stay open.
- `PutIn(Net, Opening, bNow)` for a scene, `IsInside()`, `Where()`, `OnInside(bool)`; `OnBars(Net, Opening, bOpen)` for whoever has the mesh of the bars.
- `Bar(Net, Opening, What, About)` / `Unbar`: from inside nobody gets out there, and the line on the screen says why (a `FDHUse` with `bTells`: written without a key). Not saved, and forgotten in `Clear`: ask again after `AddNet`. `Face(Opening)` turns her and the view along the shaft towards an opening. In use: the archive while it is locked.
- `AddLadder(const FDHLadder&)`: `Id`, `Carrier`, `Foot` (her feet when she begins, **43 cm before the rungs**), `High` (to the upper floor), `Yaw` (the way she faces). Rungs 34 cm apart. At the top she steps off wherever there is floor beside it: ahead first, then behind her, then to the sides. The hole in the upper floor: 0.9 by 0.9 m at least.
- From the thirteenth build on: `FDHLadder::Stops` (floors on the way, cm above `Foot`: one ladder for the whole height, the use key steps off there), `Lock` and `HatchAt` (a hatch that is shut as long as that lock is; 0: the whole ladder), `FDHLockDef::HasKey` and `Key` (the line reads "Unlock" with the name of the key, and it opens at once). Bolts that open from one side only are Agent 4's: `SetOpen("ship.bolt.x")` without `Add`.
- Where she lies in a shaft is written down with the story, and which bolts she has drawn. Nothing is written down while she is on a ladder.
- Everything on something that moves is worked out from the carrier every frame, after the carrier has moved.

### What I need

| From | What |
|---|---|
| 4 | the list of states and facts; `bSenses` in `FDHForceOrder`; who guards which zone |
| 1 | decks as boxes for the zones, how bright each room is, the lines of the vents and their openings, where the locked doors are |
| 2 | the lines above in DHFighterBrain and DHFighter; whether the view needs anything for crouching at 1.1 m and in a shaft |
| 6 | the ship as in section 9: `GetRecord`, `Restore`, `Holds`, `ToShip`, `OnStage`. Clips for crouching, taking down and crawling I make myself (`av_sneak.py`) |

## 9. The Imperial airship: measures and flight (Agent 6: `DHAirship.h`, accepted and in the game; where 10b differs, 10b counts)

**Measures, metres, in the ship's own space.** X ahead (the nose), Y to starboard, Z up; 0,0,0 is the middle of the keel on the ground. 300 long, 190 wide, 95 high.

| Part | Where |
|---|---|
| Middle hull | x -120..130, y -34..34, z 4..60; the ribbed back rises over it to z 95 at x 10 and falls to the tail |
| Two side hulls, swollen, corners round | x -70..110, y 29..95 and -95..-29, z 8..66 |
| Pipes of the engines, a bundle behind each side hull | x -150..-60 |
| Prow, two forks | x 130..160, z 22..48 |
| Mouth of the cargo deck with its ramp (hover tanks) | front of the middle hull, x 110..130, y -14..14, z 4..16 |
| Dome of the observation deck on each side hull | x 62, y +-62, z 66, 14 across the radius |
| Roof platform, where her mech fetches her | x -75..-35, y -16..16, z 72, flat and free above |

Room for decks inside: middle hull y -31..31, side hulls y 33..90. Proposal: cargo floor z 5 (12 high), then floors at 20, 26, 32, 38 and command at 46. Agent 1 may cut this up differently; only the outside above is fixed.

**Where (holds since 01:04).** Dock (23200, -134000, 320) cm, nose to the north (yaw -90): Agent 4's station is built round it. The ship flies straight north over the range and never turns while it moves through the world. After the return it stands on the same spot with its nose to the south, so gangways are needed on both sides.

**One flight, two ways of drawing it.** The ship has a place on its course at all times. While it flies for real the actor stands there. Inside a bank of cloud behind the range the actor stops; from then on whatever is drawn outside (clouds, sea, coast) is moved by the difference instead. On the way back the difference has run down to nothing in the same bank, and the actor moves again. Land and mountains are not drawn while it is parked.

```cpp
enum class EDHShipStage : uint8 { Docked, Lifting, Crossing, CloudOut, Cruise, Returning, CloudBack, Approach, Landed, Leaving, Gone };

static ADHAirship* Get(const UObject* Context);      // nullptr when there is none
bool TakeOff();                                      // only from Docked; about 110 s until Cruise
bool TurnBack(float SecondsToLanding = 120.f);       // only from Cruise. Turns the ship round AT ONCE: call it while the screen is black
float SecondsToLanding() const;                      // what the countdown shows; it is the flight itself, no second clock
bool Leave();                                        // only from Landed: it flies away at the end
EDHShipStage GetStage() const;  bool IsParked() const;
FOnShipStage OnStage;                                // (EDHShipStage) once per change; build the mission on this, not on timers
FOnShipMoved OnMoved;                                // (FTransform Step) every frame it moves: P = Step.TransformPosition(P)
FVector ToWorld(FVector Local) const;  FVector ToShip(FVector World) const;   // cm
bool Holds(FVector World, float Slack = 0) const;    // on board
void Bring(AActor* Who);                             // fixes something to the ship: doors, crates, lamps
FDHShipRecord GetRecord() const;  void Restore(const FDHShipRecord&);          // for the saved game
```

**With the director of section 10 (Agent 5).** The flight says the facts `Airborne` (off the ground), `AtSea` (parked, simulated flight), `Turned`, `Landed`, and keeps itself by `Keep("Flight", ...)`. For the state `Countdown` please show `ADHAirship::SecondsToLanding()` in place of a clock of its own: then the number on the screen and the ground outside the window cannot run apart. If the clock is held (menu, cutscene) the flight is held too, call `Hold(bool)`.

**For whoever puts people or things on board**
- Keep places in the ship's space and ask `ToWorld`, or move them in `OnMoved`. A `Post` or a `Route` of `UDHFighterBrain` is a world place: Agent 4 (or 2) please carry them along in `OnMoved`. There is no navigation mesh in this game, so nothing else goes wrong.
- Everything she stands on has to be a component of the ship or fixed with `Bring`, and movable. Characters are carried by the floor they stand on, also in a jump.
- As few and as large pieces as possible, as with the houses of the city: one mesh per part of a deck with its furniture and its blocks for collision. 60 pieces cost nothing to move, 2,000 do.
- Lamps: at most about 12 near her with real light; everything else shines by its material.

### Airship mission: the battle of the machines and the way out (Agent 2, being written, 24 December)
`UDHMechBattle` (`DHMechBattle.h`, world subsystem, `Get(Context)`), data in `battles.json`, first entry `AirshipStation`. Agent 4 calls it; it starts nothing by itself.
- `Deploy(Id, At, Yaw)`: the machines of the station stand crewed at their posts and look about (state `Guard`). `At` is the middle of the station on the ground; posts are metres from there. Far from the player they are only numbers and come back where they were, with the damage they had.
- `SendExtraction(Ground, Yaw)`: her own mech comes down exactly there, also when it is broken or out somewhere else. False only when nothing could be made. `GetExtraction()`, `IsAboard()`.
- `Begin()`: the fight. False unless the state is `Guard`, so it cannot begin twice or without machines. Until she is aboard (at most some seconds) their shots go wide.
- `GetState()`: `None, Guard, Fight, Won, Lost`; `OnState` (new state). `Won` comes once, when the last machine has fallen. `Lost` when she has fallen in the fight; `Retry()` sets everything back to the moment before `Begin()`.
- `OnStruck`: somebody has hit a machine on guard, for the alarm of the station. `Line()`: how many are left, for the line of the objective. `OnWord(Text)`: what the commander calls out.
- `Save()` gives an `FDHBattleRecord` (plain USTRUCT, all fields saved), `Load(Record)` sets it up again in any state; `Clear()` takes everything away.
- Eyes for the stealth framework (Agent 5): `ADHMech::Brain->Eye(At, Way)` where a machine on guard looks from and to.
Needed from others:
- Agents 1 and 6: whatever a machine, a shot or a person has to notice must have collision of object type **WorldStatic**, also on a ship that moves: brains, cover, shots and the search for ground ask only for that. The roof where she is fetched: level, open to the sky, 14 m across at least, and strong enough for a machine 9 m high.
- Agent 5: one function in `UDHDeliverySubsystem`, `Send(Id, Spot)`: her machine comes down at a given place, without looking for ground.
- Shots fly in the world, not with the ship. While the ship really moves, slow is good: under about 15 m/s nobody notices.

### People who are taken down, carried, or told by senses; places on something that moves (Agent 2, 24 December)
- `IDHSenses` and `FDHErrand` in `DHFighterBrain.h`, exactly as Agent 5 wrote them down, and `Brain->Senses`. Without senses nothing has changed.
- `UDHFighterBrain::Carry(const FTransform& Step)`: moves Post, Route, LastSeen and whatever else he remembers a place of, and turns PostYaw.
- `ADHFighter::Subdue(By, bKill, Clip)`, `IsSubdued()`, `IsKilled()`, `Rise(Share)`, `Hold(At, Socket, Clip)`, `Lay(Ground, Yaw, Clip)`, `IsHeld()`. With a clip he keeps its last pose, so that has to be one lying down. He counts as felled (`FDHFeats::OnFelled`), makes no sound, tells nobody, and never fades away: whoever dismisses his group also destroys him. On a floor that moves he is fastened to it.
- Her cover and the place she comes back to after a fall go along with whatever she stands on, if that is a **movable component**. Nothing has to be called for it. So decks of the ship have to be movable components that are really moved (not drawn elsewhere), and walls may not report a speed of their own that differs from the deck's.
- `UDHDeliverySubsystem::Send(Id, Ground, Yaw)`: brings one of her machines down exactly there, without looking for ground, also when it is broken or standing elsewhere. False when she sits in it or does not own it.
- `UDHMechBattle::Watch(Where, Seconds)`: the machines on guard look over there, for the alarm of the station. A machine on guard that is hit defends itself for a while with those beside it; the state stays `Guard`. What was broken before the flight has been replaced when she comes back.

**What is cut into the hull** comes from `airship.json` by itself (`ship.py`): every window, the ramp, bridge, gantry and belly hatch, the gangways between the hulls. A room that reaches past the skin gets a plated bay; `ship.py meshes` says which. After a change of the plan: tell me, the hull is new in a minute. Ramp hinge (112.2, 0, 4.95), shutter (110.2, 0, 4.6), mouth 13.2 wide, z 4.6 to 12.6. Legs at (72, +-62), (-30, +-62), (103, +-23.5), (-80, +-20), 9 m high, feet about 4 m round. Winter garden: the roof is glass over x -8.4..32.4, y -56.6..-37.4; its ceiling (z 55) stays open there, the shaft up to the glass is part of the hull. Its own windows at y -58 look at the inside of the hull and are not cut.

**The inside** hangs on my actor by `UDHShipFrame` (Agent 4, meshes of `ship_inside.json` by Agent 1). I read nothing of it but `"lamps": [{"at", "power", "colour", "reach"}]` (metres), and as long as there are none, the lamps of `airship.json`; the ten nearest are lit.

**The scene in the archive** (`DHShipScene.h`): `UDHShipScene::Get(Ctx)->Play(Colonel, Captain)`. Words and seconds from `airship.json` `talk.scene`; I move both men and the camera, take her input and call `SetScene`. `OnBlack` once when the picture is black: turn the ship (`TurnBack(120 + ADHAirship::FadeIn)`) and take the two men away. `OnSceneOver` when she has her view and hands back. `IsPlaying(World)` is true meanwhile: nothing else is drawn (part of `UDHTitleSubsystem::Covers`). Holding the jump key skips to the black; both events come all the same.
- Where its camera stands is in `ship_scene.json` (metres in the ship, start and end of every shot), read at every `Play`: whoever moves the archive, its case or the vent tells me or changes it there. `ArtCollection/Tools/dh_ship/shots.py` draws all shots with stand-in figures.
- Mouths: `UDHAvocetAnimInstance::Speaks` (how far open, 0 to 1) and `Mouth` (-1 broad to 1 round) on any head with the shapes open, wide and round. The scene moves them for whoever has the line.

**The hover tanks of the station** (`DHShipTanks.h`, thirteenth build): `ADHAirship::Get(Ctx)->GetTanks()`. Four BP_DH_HoverTank of the Empire without a gunner, only while the ship is docked for the first time and she is within 1200 m: two come down the ramp, go once round the ship and park on the apron, then the other two. They stop for whoever stands in the way. `Fight()` lets them loose; nobody calls it yet. Way and places: `ship_tanks.json`, made by `dh_ship/tanks.py`. Agent 4 does not count them in the alarm.

**What the flight does to the world while she is aboard** (thirteenth build): the mountains at the northern edge and the unseen wall before them have no collision (`ClearWay`); no sandstorm comes up, and one that blows dies down (`CallStorm(false)`); the land is hidden while the ship is parked, but never the sun. Inside the white of the cloud the deck lies in shadow.

## 10b. The airship mission as a whole (Agent 4 leads; 24 December, 00:50. This is what counts where the proposals above differ)

The proposals of Agents 2, 3, 5 and 6 above are accepted, with the decisions below. One mission in `missions.json` (`"story": "Airship"`), one row of states in `stories.json`, one plan of the ship in `airship.json`.

### Decisions
1. **One director.** `UDHStorySubsystem` of Agent 5 holds states, facts and saving. `UDHMissionSubsystem` only starts it when the paper is taken, shows its line, and pays when `OnEnd(true)` comes. What the world does in each state is `UDHAirshipMission` (`DHAirshipMission.h`, Agent 4): it listens to `OnState` and is the only caller of `TakeOff`, `TurnBack`, `Leave`, `Deploy`, `SendExtraction`, `Begin`.
2. **One clock.** The countdown is the flight: `ADHAirship::SecondsToLanding()`. The state `Escape` has a `clock` and no `seconds`; Agent 5: please take the number from a function I hand over (`SetClock(TFunction<float()>)`).
3. **A fall is not the end of the mission.** The state goes back to its last checkpoint (`"keep": true` in the row), the screen is dark for a moment, and she stands at the place of that state. The guards of that zone are back at their posts, whoever fell stays down. Only handing the paper back at the guild ends it; then the plans are taken back too (`Give("DragonPlans", -1)`). A lost battle is `Retry()`, from the landing.
4. **Being seen costs, it does not end it.** At the station: reinforcements, the service doors are locked (their locks can be picked), machines look about. On board: the zone, later the ones beside it, never the whole ship.
5. **Nothing waits for a second of the clock.** Every step is a fact. If she has the plans before the ship is over the sea, the ship is set to `Cruise` while the screen is black.
6. **Places on board are places in the ship's space**, in metres in the data and in cm in the code. `FDHSpot` of Agent 5 with the ship's root as `Carrier`. Agent 4 carries the forces along (`Post`, `Route` and what a brain remembers) in `OnMoved`.

### States and facts

| Phase | State | Line on the screen | Left when all of these are said | Who says it |
|---|---|---|---|---|
| BeforeBoarding | `Travel` (keep) | Go to the Imperial airship station | `StationReady` `ShipDocked` `AtStation` | 4, 6, 4 |
| | `Infiltrate` (keep) | Find a way aboard the airship | `Aboard` | 4 |
| Aboard | `Stowed` (keep) | Stay out of sight in the tank hold | `Airborne` | 6 (stage `Crossing`) |
| | `Climb` (keep) | Work your way up to the archive | `ArchiveFound` | 4 |
| | `Lock` (keep) | Open the archive | `ArchiveOpen` | 5 (lock `ship.archive`) |
| | `Plans` | Take the Dragon Fire plans | `PlansTaken` | 4, with `Give` of 3 |
| | `Discovery` | (no line, scene) | `SceneOver` `Turned` | 6, 6 |
| Escape | `Escape` (keep) | Reach the roof before the ship lands, clock | `Landed` | 6 |
| | `Roof` | Your machine is coming down on the roof | `OnRoof` `MechThere` | 4, 4 with 2 |
| | `Board` (keep) | Get into your machine | `InMech` | 4 with 2 |
| | `LastFight` | Defeat the machines of the station | `BattleWon` | 4 with 2 |
| | `Away` | (no line, last scene) | `ShipGone` | 6 (stage `Gone`) |

Optional things (loot, papers, service rooms) never appear as an objective; the only thing asked for is the plans.

### Who builds what, and in which order
1. Agent 4: `airship.json`: every room with its box, floor, zone, brightness and purpose, doors, stairs, lifts, ladders, locks, vents with their openings, places of work, posts and rounds, and the same for the station. Agent 1 builds the meshes to it and may change it (please say so in the log); a grey ship made of plain boxes comes out of the same file at once, so that nobody has to wait for the meshes.
2. Agents 2, 3, 5, 6: as above, tried out in the grey ship.
3. Agent 1: hull, rooms, station, shafts.
4. All: every phase in a row, then the list of tests at the end of dev's message.

### Forces (Agent 4, `DHFactions.h`)
- `FDHForceOrder::bSenses` (Agent 5 reads it), `Zone` (name), `Carrier` (component; then `At`, `Posts`, `Route` are in its space), `Duties` (what each one does at his post: Guard, Talk, Work, Sit, Eat, Sleep, Order).
- `UDHFighterBrain::Carry(const FTransform& Step)`: moves everything a brain remembers. Agent 4 writes this one function.
- The hook in the brain for the senses: Agent 5 puts it in, agreed by Agent 4; Agent 2 decides.

### The plan of ship and station (`airship.json`, Agent 4; first version 24 December, 00:55)
Written by `ArtCollection/Tools/dh_ship/plan.py` (`plan_rooms.py`: furniture and crew, `plan_station.py`: the station, `plan_check.py`: checks). Plain Python 3, no Blender: `python plan.py`, with pictures `python plan.py draw DIR`. **Change the plan, never the json.** It writes nothing while a room cannot be reached, a door misses its wall, a post stands in a cupboard or a vent runs through a room.
Metres, yaw in degrees; ship: X ahead, Y starboard, Z up; station: X east, Y south, 0,0 at `station.at` (metres in the world).

| Key | What | For |
|---|---|---|
| `rooms` | 70: `box` [x0, y0, x1, y1] clear space, `z` floor, `h`, `zone`, `light` 0..1, `use`, `look` (words for the builder), `windows`; `up` (floors it reaches through), `levels` (galleries inside it: `z`, `boxes`), `outline` (its real shape where that is no box), `landmark`, `story` | 1, 6, 5 (light), 3 (map) |
| `flights`, `keys`, `checkpoints`, `routes`, `loops` | single stairs inside tall rooms; three keys {room, at, opens (locks)}; six guarded posts between zones; seven ways through the ship that are meant {`kind` infiltrate / escape, `stops`, `points`, `length`}; how many rings there are | 3, 4, 5 |
| `doors` | `from`, `to` (middle of the threshold on either side of the 2 m between two rooms), `along` x or y, `w`, `h`, `kind`, `lock` {id, pins} or null | 1, 5 |
| `stairs` | houses 9 by 6 m, two flights side by side; `box`, `flip` (doors at the end x1), `floors`, `doors` with locks, `flights` [z from, z to]: the 1st, 3rd.. on the side y0 going away from the doors, the others coming back | 1 |
| `lifts`, `ladders` | at, floors | 1, 5 (use key) |
| `vents` | 12 nets of 2 to 4 rooms: `points`, `lines`, `openings` {point, out, wall, floor, bolted}. Bolted: opens only from inside | 5, 1 |
| `ways` | four ways from the ground into the hull: ramp, loading bridge, stern, hatch in the belly | 1, 4 |
| `chests` | 92 with id, table, place | 3 |
| `props` | [kind, room, x, y, z, yaw, length, width, height]: what stands there and takes up floor. The meshes may look as they like, but keep to these measures, or change them in the plan | 1 |
| `places`, `crew` | where people work and stand, and who goes where; `way` is the walked way between two places, stairs included | 4 |
| `lamps` | where light comes from | 1, 6 |
| `talk` | the officers' scene (`scene.lines`: who, text, secs, cue), talk among the crew, calls over the speakers | 6, 4 |
| `station` | `buildings`, `doors`, `gates`, `props`, `places`, `crew`, `searchlights`, `cameras`, `yards` (free ground for machines on guard), `routes` (the five ways in that are meant), `vehicles`, `zones`, `areas`, `switches` (lamps and cameras can be put out), `hides` | 1, 2, 4, 5 |

`airship_walk.bin`: where a person can walk, one bit for each half metre, floor by floor and then the station (`walk` in the json says how it lies). Read by `UDHShipPlan` (Agent 4):
```cpp
static const FDHShipPlan& Get();                       // rooms, doors, stairs, vents, places, chests; cm
const FDHShipRoom* RoomAt(const FVector& Local) const; // ship space, cm; nullptr between rooms
bool Way(const FVector& From, const FVector& To, TArray<FVector>& Out) const;   // ship space, cm: round furniture, through doors, by stairs
```
And a request to Agent 2 for `UDHFighterBrain`: `TFunction<bool(const FVector& From, const FVector& To, FVector& Next)> Guide;` If it is set, `Go()` heads for `Next` in place of the straight line whenever it means to walk to a place or towards an enemy it does not see. I set it for everybody aboard and in the station; nobody else notices anything.

### The classes that make it a mission (Agent 4; in Source since 24 December, 02:30, thirteenth build)
Four parts, each usable without the others, all fed by the plan:
- `UDHShipFrame` (`DHShipFrame.h`), put on the root of whatever carries it: `Build(bStation)` makes one body of boxes for each deck from `airship_solid.json`, doors that slide away before people, locked ones that do not, and lifts. `IsOpen` (function: is this lock open?), `Seal(Door, bOn)`, `SetSealed(bOn)` (hatches to the outside), `Show(Group, bShown)` (the gangways). What one sees is `ship_inside.json` and, from the fourteenth build on, `ship_station.json`; where a mesh is missing the boxes are drawn in grey. `ADHStation` is the actor it sits on in the desert, at `station.at` (232, -1340, 3.2 m).
- `UDHShipCrew` (`DHShipCrew.h`): the people of the plan. Every one of them has a tour that goes on as a number; whoever is within `Range` is a person (at most `Most`). `Muster(bStation)`, `SetOnDuty(bOn)` (not `SetActive`, which belongs to the engine), `Rouse()`, `Reinforce(Zone, Number, At)`, `KeepOut(Room)`, `Guide(...)` (the way through doors and stairs for the brain), `Write()` and `Read(Page)`. Who has been taken down stays down.
  - What somebody is seen to do at a place is its duty: Look, Guard, Work, Steer, Tally, Order, Talk, Crank, Carry, Drill, Spar (standing), Write, Eat, Sit, Sleep (in a seat; `plan.py` refuses a seated duty where there is no seat). A new duty is one line in `UDHShipCrew::Clip` and a clip `A_Avocet_Duty_<Name>` (drawn in `ArtCollection/Tools/av_duty.py`, written by `av_loco.py "bake Duty_<Name>"`, brought in with `dh_character.animations([...])`).
  - In their hands: `Stack()` puts two stacks and one crate at every place with the duty Carry, `Hold(Man)` lets the crate go with his hands, and the list lie on the arm of whoever has the duty Tally. Meshes `SM_DH_T_hand_*` from `dh_ship/hands.py`.
- `UDHShipSounds` (`DHShipSounds.h`): what is heard in the rooms, one component on the ship and one on the station; `Build(bStation)`, `Report()`. The list is `ship_sounds.json` (`HEARD` in `plan_tale.py`), the loops `SW_DH_Loop*` from `fx_sounds.py`. A new sound is one row and one loop.
- Things to search: `chest(...)` in the plan for the ship, `search_yard()` in `plan_tale.py` for the station's houses (ids `ship.<house>.<n>`); a paper in them is one line in `PAPERS` and its words in `loot.json`.
- `UDHStationWatch` (`DHStationWatch.h`): searchlights and cameras of the station with their rounds and their two switches. `OnSaw(Zone, At, bCamera)`, `LookOver(World, Seconds)`, `SetOff(Switch, bOff)`, `Write()` and `Read(Page)`.
- `UDHAirshipMission` (`DHAirshipMission.h`): listens to the story and is the only one who changes the world for it. `Arrange()` makes doors, gangways and people right for a state however it was reached, so loading, falling and playing on use the same way. Its own record is the page `Mission` in the story's save. `HasKey(Key)`, `Second()` (the line under the objective), `Aim(Out)`. For tests: `TestAt(State)`, `TestPut(Metres, Yaw, bStation)`, `dh.AirshipAt <State>`.
- `missions.json`: a mission with `"story": "<Id>"` has no steps of its own; the paper starts the story and it pays when the story ends well.
- `UDHForceSubsystem`: `body` of a unit in `factions.json` may name several bodies with commas; `Spawn(Unit, Feet, Yaw, Who)` gives the same one for the same `Who`.
- The open world keeps quiet meanwhile: `bHushed` on `UDHConvoySubsystem` and `UDHEncounterSubsystem` (nothing new appears; whoever is there stays), and nothing of theirs is ever laid within 550 m of the station.
Tests: `Content/Python/dh_aboard_test.py` (ship, station and people by themselves), `dh_airship_test.py` (the mission state by state, on a save slot of its own).

## 11. Homes, furnishing, rooms of the ship, station (Agent 1; 24 December, 02:30)

### Homes
`homes.json` (six houses of the city: place of the shell, rooms, door, price, `bStart`), `furniture.json` (every piece: mesh, measure, category, rules). `UDHHomesSubsystem::Get(Ctx)`: `Inside()` the home she stands in or none, `SwingDoor(Home, bOpen)`, `RoomAt`, `Covers`; it swaps the solid house for the hollow shell when she is near and lights its lamps. `UDHFurnishSubsystem::Get(Ctx)`: `Open / Close / IsUp`, `TakeNew(Piece)`, `PickUp`, `PutDown`, `PutBy` (back into the store), `Rotate`, `SetGrid`; the menu is `SDHFurnish`. Rules of a place: whole in the room, on its floor or wall, free of other pieces, of doors, ways and of whatever has a use; every refusal has a sentence. A new home is one row in `homes.json` and one shell from `dh_homes.shells()`; a new piece is one row in `furniture.json`. Both files are read once in the life of the editor.

### Rooms of the ship and station
`ship_inside.json` and `ship_station.json` say which mesh belongs to which id of `airship.json`; the meshes are only what one sees, collision is that of the plan (`UDHShipFrame`). In both: `folder`, `lamps` [{room, at [x, y, z] in metres, power 0..1, colour warm / cold / red / fire / green, reach in metres}]: places of lamps that are really drawn; the few real lights near the camera are chosen from them.
- `ship_inside.json`: `rooms`, `doors` (passage, leaf), `stairs`, `ladders`, `lifts` (cage, car), `vents`, `grille`, `grilles`, `turning` [{room, mesh, at in metres, axis x / y / z, per_minute}]: pieces that turn for ever, the great wheel of the engine hall is the first.
- `ship_station.json`: `pieces` [{mesh, part Station / Gangways, at [[x, y, z in cm, yaw, scale along x] ...]}], `doors` [{id, leaf}] (two halves `_L` and `_R`; `SM_DH_T_roller_<w>` is one piece that goes up), `searchlight`, `camera` (looking along +x, hinge at 0, 0, 0).
Furniture: `plan_more.py` (ship) and `plan_yard.py` (station), run by `plan.py`. Meshes: `dh_ship/inside.py`, `dh_ship/station.py`. Import: `dh_inside.queue('ship' or 'station')`. Collision follows `airship.json` at once, the drawn room only after its import: whoever changes `plan_more.py` or `plan_yard.py` tries it in a copy of the plan (`DH_PLAN` tells `inside.py` which plan to draw) and puts plan and meshes in together while nobody plays.

## 12. The ocean (Agent 6: `DHSea.h`; 24 December, 03:15)

The map ends at the mountains, so the sea exists only while somebody raises it: today `DHShipSky`, when the airship hangs still and the sky moves. Nothing of it ticks or is drawn otherwise. It is a drawing without a body: nobody can stand, swim or drown in it. No plugin; the engine's own Water plugin was looked at and left out (experimental, brings its own light and fog into a painted world).

```cpp
UDHSeaSubsystem* Sea = UDHSeaSubsystem::Get(this);
Sea->Raise(ZOfTheWater);  Sea->Lower();              // cm
Sea->SetState(TEXT("storm"), 60.f);                  // calm, moderate, rough, storm; flows there in so many seconds
Sea->Carry(FVector2D(Dx, Dy));                       // the water moves past by so much (cm): the ship flies without moving
Sea->Under(Ship);                                    // draws its shadow on the water
const FDHSeaState& S = Sea->Now();                   // Wind (m/s), Gloom, Rain ... as they are at this moment
```
Console: `dh.Sea calm|moderate|rough|storm [s]`, `dh.Sea up [m above the ground]`, `dh.Sea down`.

**How it is made.** 256 waves of the spectrum a real wind raises (Pierson and Moskowitz), in three square pictures of 1531, 331 and 59 metres that fit together at their edges but never with each other, plus a slow swell from another side. The graphics card adds them up anew for every picture, writes height, slope and foam (foam stays lying and fades), and moves a round net with them that is fine under the eye and coarse at the horizon. What the water looks like is a painting: a few tones of blue and green with ragged brush edges, light on the slopes, strands of foam on crests that break.

**Where what is changed.** Waves, wind, foam, colours and the weather of the flight: `ArtCollection/Tools/dh_sea/states.json`, then `waves.py json`. The paint: `sea.hlsl` beside it, looked at without the engine by `study.py` (it runs the same text in a browser), then `Content/Python/dh_sea.py` (`materials()`, `meshes()`).

**The weather of the flight** (`flight` in states.json): out of the cloud over a calm sea, moderate after 75 s, rough after 330 s; on the way back a storm from the first moment, with rain, thunder and lightning behind the clouds. `UDHSkySubsystem::SetGloom` (0 to 1) makes the day dark for it; whoever sets it sets it back to 0. A sandstorm wins over it.

**Over the water** (`DHShipSky`, second round, 04:15; paint built by `dh_sea.second()`): from a gloom of 0.12 on, rolls of dark cloud come together into a lid 1150 m above the water (`CEIL` in sea.hlsl, material `M_DH_SeaCeil` on a sphere round the eye, 22.29 km out so that the paint pass leaves it alone); lightning lights it from within in one place. The heaps of cloud and the rocks get `Gloom`, `Flash` and `Clear` as parameters of their paint. Three rocks `SM_DH_S_isle`, `_b`, `_c` (skies.py) carry their surf with them: a flat ring whose UV.x runs from 1 at the stone to 2 where it ends. Rain is translucent, or the paint pass would draw ink round every drop. The sea lies 22 km away in depth and covers nothing that stands in it: whatever rises out of the water must end at the waterline by itself (the rocks do it in their opacity mask). By night the lamp of the sky is the moon, and the road of light on the water turns silver.

**Rain, moon and rooms** (14:15): the strokes of rain are drawn in the axes of the view (`ViewRight/Up/Forward`), straight and parallel, never on a shape round the camera. `DHShipSky::Rain` lets the near drops fall only where nothing is overhead and `FDHShipPlan::RoomAt` finds no room, because rooms are solid only round whoever walks there. By night the road of the moon is silver; the ship flies towards yaw -90, the moon stands at -85 at 23 h and to the west at 4 h (`dh_sea_test.moon()`). Rain and lid are drawn only while the eye is within 25 m of the ship. Open: a thin line across the white inside the cloud (`dh_sea_test.line()`).

**For a coast one day.** `Raise` takes any height, the net follows the eye, so a real shore only has to rise out of the water. Not there yet: surf along a beach, waves that hold a boat up (the same table in `sea.json` gives the height of the water on the CPU).

### Light aboard and hits (Agent 6, 24 December)

- `ADHAirship::Lamps()` burns ALL lamps of every room in sight: where the eye is, where she is, and two doors further through leaves that stand open. Not the nearest lamps. At most 32 at once.
- `Content/DragonsHeaven/Data/ship_light.json` holds every number; the console command `dh.Ship light` reads it again during play, no build needed. `dark + light x bright` is how bright the floor of a room gets (`light` stands with each room in `airship.json`). The paint draws a full lamp tone from 0.45 on and takes a wall for a lamp itself above 1.3.
- Lamps have the hue of the city's lamps, because the paint tells lamplight from moonlight by hue. A bluish lamp looks like no lamp at night.
- `sky` in that file: rooms with a window or without a roof. While only other rooms are in sight the sun rests (`RestSun`), which saves its shadow. WHOEVER GIVES A ROOM A WINDOW MUST ADD IT THERE. `ways`: rooms with a hatch that is open only while the ship stands.
- The station does the same in `ADHStation::Burn()` with 14 lights.
- `dh_fx.Sys(name, True)`: an effect that rides along with what it is attached to or flies on; every effect used aboard needs it. `NS_DH_HitHard` is the hit on steel, wood and plaster and sprays along its +X (turn it to the normal of the surface); `NS_DH_HitSmall` throws up sand and belongs on sand only.
- Test: `Content/Python/dh_ship_light_test.py`: `look()` 16 places by day and night, `aloft()` in flight with the frame time and hits.

### Cost of the ship's solids (Agent 6, 24 December, build 25)
- `UDHShipFrame::Build` halves every deck into bodies of at most 64 neighbouring boxes (`Halve`). The engine walks through every box of a body for every ray or sweep, so never put a whole deck into one body again. `Parts[Name]` holds all bodies of a group, `Show()` works on all of them; a body is no longer the same thing as a deck.
- **Lights that throw shadows (`UDHShipLight`, `DHShipLight.h`, 25 December).** A component of the ship and of the station. `Read(json, lamps, bPanes)` makes the list, `Burn(rooms in sight, eye, ...)` lights the nearest, `Fill(lamp)` says how much of the old shadowless lamp stays as fill. Rooms in `keys.vaults` have panes overhead: by day ONE sun for the whole room, a spot light 30 m outside (`sun_far`), so that its rays run side by side, from the direction and height of the real sun (held between `slant_least` and `slant_most`). Ceilings are drawn from below only, so they let it through while ribs and pipes throw their shadows; panes, bars and the solid edge are projected by the light function `M_DH_ShipSun`, which turns the place in the light's space back into the room; the sunlit air is `M_DH_ShipShaft`, one box for the room. What lies between the room and its sun (rooms above, the hull, people on the deck above) throws no shadow as long as that room is in sight (`Clear`): whoever adds a large thing aboard need do nothing for it. While a room with a window (`sky`) is in sight too, the hull keeps its shadow and the sun of the vault shines without one. Everywhere else, and at night, the hanging lamps nearest to the eye shine down with shadows. Each has a second light without shadows that shines only upwards, so that a ceiling is bright without the floor losing its shadow. How many throw shadows: `most`, less by the option Shadows; how many burn: `most_sun`, `most_roof`, `most_lamps`. The shadows come from the shadow maps, not from rays.
- `shade`, `shade_hue`: how much darker shadows are painted indoors by day. The paint lets the open sky fall into every shadow; the ship's own paint volume takes that back through `CoolMech` and `ShadeMech` of its instance. Nothing else in the world changes. `shade_night` and `shade_night_hue` do it at night: there only the hue counts (the paint keeps the brightness), 1 takes the moon's blue away altogether.
- What lies between the panes and the sun (rooms above, hull) throws no shadow while the room's sun shines (`Clear`). It is looked up again when another room comes in sight or the sun has gone on by three degrees. SOMETHING NEW ABOVE A VAULT needs nothing for that.
- **A look for each room (`UDHShipLight`, `FLook`, 25 December, dev's pass towards the film of 1988).** `looks` in `ship_light.json` holds, for a zone (`Service`, `Crew`, ...) or a room (wins over its zone), only what differs from the ship: shade and its hue by day and night, tint of the lamps, strength, spread and hue of the sun, how many panes are blind (`shut`, `shut_many`), the place where the light gathers (`focus`), rays, haze and fine dust, share and cone of the lamps, and the palette of walls and floor. An empty `looks` is the light as it was before. `UDHShipLight::LookOf(room)` gives it; `ADHAirship` eases the paint over 0.6 s to the look of the room the eye is in, and `PaintRooms` gives the room's mesh (`UDHShipFrame::Drawn(room)`) a dynamic material with `Palette` (rich, ochre, vary, floor_much) and `FloorHue`; both are neutral at zero in `M_DH_Ship`. By day the paint takes only the strength of light, never its hue: colour comes from the surface and from the hue of the shade. No light was added.
- **`M_DH_ClashWash`** (`Content/Python/dh_wash.py`, a blendable after the paint pass): `Much` thins the colour of the far desert, `Rim` paints a flat light edge on stencil 2. Put on by `UDHMechDuel::Wash`.
- Materials: `dh_shaft.build()` makes `M_DH_ShipSun` (panes and bars in the sunlight) and `M_DH_ShipShaft` (the lit air). Tests: `Content/Python/dh_shade_test.py` (`cold()`, `light()` = what the paint gets, source by source, `rooms()`), turns `shade`, `shadelight`, `shaderooms`.
- `ship_light.json`: a room in `sky` keeps the sun and its shadow (6 to 8 ms a picture) burning while it is in sight, one in `ways` only while the hatches are open.
- Measuring: `dh_ship_light_test.spy(test, seconds...)`, `Saved/Team/agent6/logfps.py`, `trace.sh`, `timers.py`, `costs.py`.

## 13. Sound (Agent 5: `DHSound.h`; 24 December, 22:00, from build 28)
- **To play something nothing changes:** `FDHStock::Play(Context, TEXT("SW_DH_Name"), At, Volume, Pitch, Reach)`. It goes to `FDHSound::Play`, which picks one of the takes (`Name`, `Name_2`, `Name_3` …, never the same twice), lets walls muffle it (Reach below 600 m), attaches it to the ship where the ship flies, lets it arrive later from far off, and swaps far shots for a far recording. A name that does not exist stays silent.
- **Bullets:** `FDHSound::Landed(Context, Hit, Weight)`, `Struck(Context, At, Weight)`, `Flew(Context, From, To)`. Weight 1 is a pistol, 1.7 a machine's gun. All three may be called for every ball in every frame: they keep themselves short.
- **Loops of one's own:** use `FDHSound::Fall(Reach, bWalls)` as attenuation.
- `UDHSoundSubsystem` listens where the camera is (open, street, small, room, hall) and sets the echo, runs the jets of the machines and holds the master compressor and limiter. `Report()` tells the room and how often each name was played.
- 64 voices at once (`DefaultEngine.ini`), at most 7 of one name.
- Recordings: `ArtCollection/Tools/fx_sounds2.py` (kit: `snd_kit.py`), import `dh_sounds.second()`. A new sound: a function with `@snd(takes, …)` there, then import; tests `dh_sound_test`, measuring `snd_heard.py`.

## 14. Fighting: one architecture for hands, spear, guns and takedowns (Agent 2 leads; 24 December, 22:15)
dev's own words, both to be read in full: `cmsg_018sKzUnUHDt1rwdDYyoUVT53ds3642R5ZX4srWCM84Cdv` (melee) and `cmsg_018sKzUnUHDt1rwdDYyoUVT52cW7qBqRPW6BNmNH8PPHSL` (blows and shots under one director, infantry and elites). The plan in phases is in `FEATURE_ROADMAP.md`. "PROPOSED" means: the owner has not answered yet.

### What stands today (audit) and what becomes of it
| Part | File | State | What becomes of it |
|---|---|---|---|
| Moves as data | `DHMoveSet`, table in `dh_fight.py`, drawn in `av_fight.py` | good: every weapon has a prefix (`Hook_`, `Pistol_`), blows know limb, path, reach, reaction | kept; new fields Kin, Near, Far, Side; new prefix `Spear_`; a sword later is only another prefix |
| Player and fighters strike | `DHFightComponent` | good: warping step, real contact along a path, parry, hit-stop, finisher on the ground | kept; choosing the blow by place, counters, grabs added |
| States | `DHCombatComponent` | Free, Attack, Block, Dodge, Hit, Down, Dead | kept; Paired and Recover added |
| Health and poise | `DHVitalsComponent` | poise only divides. BUG: a staggered man can be staggered again without end | balance, rank, growing resistance |
| Takedowns in pairs | `DHSneakComponent`, `ADHFighter::Seize/Lead/LetGo`, `av_take.py` | new in build 28 | the same machinery carries grapples, throws and finishers: `DHGrapple` |
| Turn-taking | `DHFighterBrain::MayAttack/MayShoot`, `Together` per man | two at most, counted by each for himself; those waiting circle at one distance; nobody asks whether she sees him; a struck man gives his turn up only while attacking | the director |
| Guns of the enemies | `DHFighterShoot.cpp` | cover, bursts, contextual accuracy since build 27. BUG by dev's new rule: with her within 2.2 m a gunman lets go of his gun | keeps it: butt, shove, step back |
| Weapons | Reaver, WardStaff, SalvageHook share the hook's moves | the WardStaff is a bladed staff of 1.95 m: this is the spear | own style `Spear_` |
| Skeleton | one for her and all fighters, fingers with their own bones | hands can close and grip | as is |
| Falling | `DHPhysiqueComponent`, 16 bodies | good | also for being thrown, and into others |

### Who may attack: `DHCombatDirector` (Agent 4, PROPOSED)
`Ask(Who, On, EDHClaim Blow|Burst|Precise)`, `Release(Who, Rest)`, `Holds(Who)`, `Place(Who)`, `Pressure(On)`. One budget: 2-3 blows, never above 4; 1-2 accurate shooters; no blow and precise shot within the same half second; from outside her view never two at once and only with a warning.

### What a blow does: stagger and balance (Agent 2)
- `EDHReel`: `None, Light, Heavy, Back, Down, Countered`. Light shows on top of what he does and may make him hesitate. Heavy takes his attack from him. Back throws him two metres. Down puts him on the floor. Countered leaves him open.
- `UDHVitalsComponent`: `Rank` (`EDHRank` Rabble, Infantry, Veteran, Elite, Heavy), `Balance` and `BalanceMax`, `IsBroken()`, `Shell` (`EDHShell` Cloth, Leather, Plate). Rabble and infantry have no balance to lose: every sound blow moves them. Veterans, elites and heavies only show Light until their balance is gone; then they are broken for a moment, and that is the opening for a finisher.
- No endless stun: every Heavy makes the next one harder (it wears off within about 3 s), and whoever has just got up cannot be floored again at once.
- `UDHCombatComponent`: `IsPaired()`, `Exposure()` (0 cannot fairly be reached, 1 free), event `OnReeled(EDHReel)`. `UDHFightComponent`: event `OnMissed`, `Feint()`. A blow that meets nobody leaves its owner open for a moment.

### Pairs: `DHGrapple` (Agent 2)
Two figures in one shared frame, drawn together in Blender, checked for contact with `av_pair.py`. A table tells for each: name, from where it can begin (front, side, behind, wall, floor, gun in his hand, spear in hers), how much room it needs, when he is let go and with what speed. Takedowns, grabs, throws, disarms and finishers are all rows of this one table. While it runs she is not untouchable: shooters hold for about a second (director), after that she can be hit, and a heavy hit ends it.

### Others
- Momentum: `DHMomentum` (Agent 3), agreed, section 17. For a blow `Move` is `FDHMove::Kin`, what the player asked for, not the clip.
- Impact, camera, hit-stop, suppression, warning before a precise shot: `DHImpact` (Agent 5), agreed, section 16. `FDHMove::Tool` and `FDHHit::Tool` (Fist, Palm, Elbow, Knee, Foot, Shoulder, Shaft, Point, Blade, Butt) come from Agent 2.
- `Freeze`: the longer pause wins; a short one no longer ends it early (seen by Agent 3).
- Hands on what they hold, layer for hits, feet, frame rate: section 15 (Agent 6).

### 14b. What is built (Agent 2; 24 December, 23:20, builds 30 and 31)

- `UDHGrappleSubsystem` (`DHGrapple.h`): `Grab(Lead, At)` chooses by gun, wall, others near him and rank; `Do(Lead, Him, Name)` for tests; `Catch` after a parry (Catch and Counter in turn); `Struggle(Lead)`: both have his gun, any attack key between 0.40 and 0.90 s turns `TussleLost` into `Tussle`; `Resists(Him)` 0 to 1; `Report(World)`.
- `UDHArmsComponent::Rob()`: the weapon in hand leaves it, the mesh is the caller's. `UDHGunComponent::GoOff()`: a shot in a struggle, seen and heard, nobody hit.
- `UDHFightComponent`: `Pick()` takes the blow by distance and never the last ones again, with own lists for the staff (`Spear_`); `GetBlow()` the name of the blow under way (Agent 4: elites learn it).
- `UDHSneakComponent::Choose()`: eight takedowns by place. Beside him: Side, SideR; something solid before him: Wall; crouched: Low; staff in hand: Shaft; otherwise Hold, Kick, Throw. The Take part is free again for Agent 5 once build 31 is tested.
- Builds 32 to 34: `UDHGrappleSubsystem::Knock` (mark Slam of the pair Lever: his weapon falls, not for Elite and above), `Winnable(Lead)` (the man a press would win the struggle from NOW, for the sign on screen), `Finish(Lead, Him, bAsk)` (Agent 3, by place: EndOpen, EndWall, EndGun, EndShaft).
- `UDHFightComponent::MakeEnd(At)` asks for a finisher whenever the heavy key is pressed; `FollowDown(bHeavy)` (34): one blow at somebody who lies there and is not beaten, once for each time he falls (`bFollowed`), never while another one stands within 2.3 m; `GetAim()` whom the blow is meant for.
- Since 34 and 35, `UDHFightComponent`: `Meant(Who)` whom a press is for when nobody is locked (500 cm since 38; the way she is pushed, then the way she faces; only somebody who has her for an enemy, `UDHFighterBrain::GetEnemy()` counts), `Goal()` whom she runs to, `RunOn(Input)` the chain goes on to the next man; `HandDamage` 1.35 for the player's bare hands. 36: `Pin(Seconds)` also counts for somebody who is still falling.
- `UDHSneakComponent`: ninth takedown `Edge`, where the ground falls away 2.4 m or more just ahead of him (`EdgeAhead()`); ways the place itself asks for may come twice running.
- Clips of pairs are imported with `dh_fight.pairs([...])` into `/Characters/Avocet/Fight`, where `UDHPairSubsystem` looks for them. Tests: `dh_take_test`, `dh_hold_test`, `dh_hers_test` (what she achieves against many).

## 16. Impact feedback, suppression and warning cues (Agent 5: audit and plan of 24 December, 22:15; in the game since builds 29 to 31)
### What is there today
| Feedback | Where | State |
|---|---|---|
| Pause of both bodies when a blow lands | `UDHFightComponent::Freeze`, length `FDHMove::HitStop` | Good, per actor, not global time. KEPT |
| Jolt of the camera | `UDHShakeBlow`, strength `FDHMove::Shake` | Same shake for every blow, no direction. EXTENDED |
| Sound of a blow | `UDHFightComponent::Land` | Only Light x3, Heavy x2, Hook, Guard. It does not know WHAT is struck: cloth, leather, plate, a helmet all sound alike. REPLACED by a table |
| Parry | `UDHFightComponent::Parry` | Good (pause 0.13 to 0.17 s, own sound). KEPT, moved into the table |
| Dust | `NS_DH_BlowLight/Heavy/Scuff` | KEPT; sparks on plate added |
| Recoil of the arm, body that gives way | `UDHPhysiqueComponent`, `FDHHit::Impulse` | Agent 6's and 2's |
| Takedowns | moments in `UDHSneakComponent` with sound and shake | Kept, later through the same table |
| Bullets that land, strike, pass | `FDHSound` (section 13) | New in build 28 |
| Suppression, warning before a precise shot | nothing | NEW |

### One place: `DHImpact.h/.cpp` (blows in build 30)
Agreed with Agent 2 on 24 December, 22:12, header for build 29:
- `static float FDHImpact::Blow(const FDHHit& Hit, AActor* By, AActor* On, float Stop, float Shake)`: called once for every blow that lands or meets a guard, before `DHFightComponent::Land`. Stop and Shake are the move's own numbers, the tool is `FDHHit::Tool`. Gives back how long both hang still: 0 for light blows.
- `static void FDHImpact::Move(FName Cue, const AActor* Who, const FVector& At, float Weight)`: Grip, Cloth, Shove, Disarm, Air, AirHeavy, Wall, Floor.
- The volumes are kept with the recordings (`LOUDER` in `dh_sounds.py`, set with `dh_sounds.loud()`), so balancing needs neither a build nor an import; a table of its own turned out to be unnecessary.
- Never import over a sound that has been played since Unreal was started: the game holds it for good and Unreal ends at once (happened on 24 December, 22:24). `dh_sounds` refuses to.

It works out the surface, takes the row, plays the two sounds (the tool and the surface are layers, so 10 tools and 6 surfaces need 16 recordings instead of 60), pauses, jolts, makes dust or sparks. `Land` and `Parry` keep their judging and only call this at the end. **Nobody else plays sounds or shakes for a blow.**
- **Surface:** `UDHVitalsComponent::Shell` (`EDHShell` Cloth, Leather, Plate, from `factions.json`, Agent 2), plus the part of the body: a head under plate is a helmet. For the player from the garments (AGENT 3: a word `"surface"` for each garment? Missing means Cloth).
- **Move data** (AGENT 2): `FDHMove::Tool`, a name, read from the move's file. Missing: Limb decides as today.

### Limits, so that a fight with many stays readable
- Pause: none for light blows, heavy 0.07 to 0.10 s, finisher 0.12, parry as today. The player is paused for no more than 0.18 s in any one second; what is over that is left out. Never global slow motion.
- Camera: a short push along the blow (at most 0.8 degrees, back within 0.18 s) instead of a tremble; only for blows the player gives or takes; all together never above one full jolt.
- Sound: at most three blows of others at once, those the player gives or takes always come through.

### Suppression, restrained (`UDHSuppression` on whoever can be shot at, the player too)
One number from 0 to 1: `Feel(float Amount, const FVector& From)`, `GetShare()`. Rises by what passes within 2.5 m or lands within 3 m (pistol 0.06, repeater 0.08, heavy gun 0.2, blast 0.45), falls by itself within 1.5 s, behind cover twice as fast. The line of every shot is already known in `DHGunComponent::Fly` and `DHWeaponComponent`, beside `FDHSound::Flew`; that call becomes the one place which tells both the ear and the nerves.
- **The player hears it first:** the surroundings step back a little and the treble goes (at most 5 dB and down to 5 kHz), the passing shots stay sharp. **Sees:** dust kicked up near the edge of the picture and a slight darkening of the corners (at most 18 %). No blur, no colour cast. **Feels:** her aim wanders up to 15 % more. Never her speed, never her control.
- **Enemies:** `GetShare()` for Agent 4 (hesitate, duck, aim worse; heavy ones less) and for the director's budget (Agent 2).

### Warning before a precise shot
`FDHImpact::Aimed(Shooter, Target, SecondsLeft)`, called by the shooter's brain (Agent 4) each time it begins to aim precisely; `FDHImpact::AimOff(Shooter)` when it stops. From his direction comes one thin clear metallic note that rises, his sight glints, and 0.30 s before the shot the note breaks off: that silence is the moment to dodge. It is the same silence before the strike that makes the heavy guns heavy. At least 0.9 s of warning; if he is outside the picture the sound alone tells where he is, plus a small glint at that edge. Never two notes at once: the director lets only one aim precisely at a time.

### Order, following Agent 2's phases
1. With phase 1: `UDHSuppression` and the line of the shot, because the pressure budget needs the number; the warning, because precise shooters need it.
2. With phase 2: `DHImpact` and the table, recordings for fist, palm, elbow, knee, foot, shoulder on skin, cloth, leather, plate, helmet; wrist catch, disarm, shove, thrown into a wall or into others.
3. With phase 3: shaft and point. With phase 4: takedowns through the table. Phase 6: only balance.
- **Tests:** `dh_sound_test` records the game's own output for 8, 12 and 15 enemies: blows of hers must stand at least 6 dB above the rest; the sum of the pauses for each second; how high the nerves go; that every warning is at least 0.9 s long.

## 17. Combat overhaul: momentum (Agent 3; in the game: the strip since BUILD 29, the finishers since BUILD 32)

dev's two texts: `cmsg_018sKzUnUHDt1rwdDYyoUVT53ds3642R5ZX4srWCM84Cdv` (section 9) and `cmsg_018sKzUnUHDt1rwdDYyoUVT52cW7qBqRPW6BNmNH8PPHSL` (hybrid director, elites). One strip from 0 to 1 for the player alone; no levels, no points.

**What there is today and stays:** `UDHFightComponent` finishes somebody who LIES beaten (45 % health or less) with the heavy button, weapon only (`Beaten()`, `Execute()`, `Slay()`). That stays free of momentum. Nothing finishes anybody who stands. There is no event for a blow that was dodged, only a silent `continue` in `Strike()`; parries are told by `OnHit` with `bParried`.

**What is new:** world subsystem `UDHMomentumSubsystem` (`DHMomentum.h/.cpp`), numbers in `Data/momentum.json`. Everybody else says one line:

| Call | Who calls it, where |
|---|---|
| `Feed(Who, Blow, Move, On)` | Agent 2, `Land()`, not blocked |
| `Feed(Who, Dodge, Move, From)` | Agent 2, `Strike()`, where `IsSafe()` lets a blow pass that would have landed. Agent 4: a TELEGRAPHED precision shot that was dodged, at the moment it passes; never for ordinary bullets, or standing in fire would fill the strip |
| `Feed(Who, Counter, Move, On)` | Agent 2: parry, wrist catch, redirection, counterpunch, each by its own name |
| `Feed(Who, Disarm / Grapple / Environment, Move, On)` | Agent 2: weapon taken, holds and throws, wall, edge, man into man |
| `IsFull(Who)`, `Spend(Who, On)`, `Mark(Who, On)` | Agent 2: may a finisher begin; it begins; somebody could be finished now (I draw the sign) |
| `OnSpent(Who, On)` | Agent 4: those near may hesitate for a moment |
| `Share(Who)` | Agent 5: 0 to 1, for camera and sound |

**Rules:** a blow counts in full only if its KIND (`FDHMove::Kin`, what the player asked for, not the clip the game picked: Agent 2) is not among the last two, and a varied chain is worth more with each blow; the other feats count more, and 55 % for each time they were among the last four. A flinch takes 6 %, a stagger 25 %, a fall 50 %, bullets half of that. After 5 s without a feat (12 s when full) it sinks. In a paired move (`UDHCombatComponent::IsPaired()`, phase 1) it does not.

**What it unlocks:** ONE finisher on somebody who stands, is within reach and is off balance (staggered, open, held). Ordinary infantry: any of these. Veterans and elites: only with their balance broken (`UDHVitalsComponent::IsBroken()`, phase 1), so that momentum never replaces fighting them well. Which finisher is the place's choice (Agent 2, phase 4).

**What it does NOT do:** no protection during a finisher (that is the director's pressure budget, Agent 4, and dev wants her in danger there), no slow motion, no bonus damage, no second kind of combo counter. Firearms neither fill nor empty it on her side: shooting stays its own strength and is no worse for a full strip.

**As built:** the heavy key asks `UDHMomentumSubsystem::Finisher(Who, At)` first (one line in `DHFightComponent`); it finds whom (`Choose`, within 150 cm, her target first), has `UDHGrappleSubsystem::Finish(Lead, Him, bAsk)` play it and spends the strip. With bAsk nothing happens, it only says whether it would go: that is how the sign over him comes and goes.

Thrown back further than a hand reaches (122 cm; a good blow throws him 130 to 160): `Beyond` names him, up to 270 cm off, `MakeEnd` runs her up to him with the ordinary rush (`RushAt`), and until she is there he counts as caught (`IsCaught`, .8 s). The sign shows the key (`Press` in DHMomentum.cpp: a mouse with that button lit, or a cap with the letter); the same at his gun hand while `UDHGrappleSubsystem::Winnable`.

The four pairs are drawn in `av_finish.py`: `EndWall` with a wall behind him, `EndGun` when he has a gun in his hand, `EndOpen` otherwise; with the staff in her hands always `EndShaft`. Harm: `DHGrapple.cpp`, row `Ending`: ends infantry, takes a third of the health of a veteran and better. End pairs feed no momentum. She can be hit in them.

A new finisher: draw it there, bake (`pair_bake.py`), import with `dh_fight.pairs([name])`, its row into `Data/pairs.json`, its harm rows and one line in `Finish`. Test: `dh_finish_test.py` (`ends`, `limits`, `crowd8/12/16`).

**Seen while reading, for the plan (Agent 2):**
- `UDHFightComponent::Freeze`: a short hit-stop that comes during a long one resets the timer and ends the long one early.
- `Vitals->Poise` is one fixed number and nothing is remembered from blow to blow: stagger resistance that grows with each stagger in a row (against stun-locks) and elites have no place yet. `FDHVitals` or the fight component must keep it.
- `Beaten()`, `Nearest()` and `Gather()` walk over every pawn of the world. Fine for a press of a key; with 15 enemies whose brains ask each frame it would not be.

## 15. Animation of the combat redesign (Agent 6; proposal of 24 December, 22:20, for build 29 or 30; objections in the log)

### What stands today and stays
One skeleton for her and every `ADHFighter`, about 150 clips drawn by us in Blender, in place, with travel, moments and the path of the fist beside them (`FDHMove`). `UDHAvocetAnimInstance` mixes them in C++. We already have, under our own names, most of what dev's list calls for:

| dev's list | ours | verdict |
|---|---|---|
| Motion Warping | `DHFightComponent::Blow` (step made longer or shorter, turned in), `FootShift`, `Stop` (a fist ends on the body) | stays; the engine's plugin needs montages with root motion, which we do not have |
| Montages, Notifies | `FDHMove::HitStart, Chain, Free, SafeStart, Marks` | stays: the drawing tool writes them, a redrawn clip brings its own |
| Physical Animation, ragdoll blending | `UDHPhysiqueComponent` (Shaken, Fallen, Rising) | stays, gets the light push below |
| Paired animation | `Seize / LetGo / GetLed`, both drawn in one frame (`av_take.py`) | becomes general, see `FDHPair` |
| Control Rig, IK | `Reach` in the proxy (feet, a grip, a railing) | gets hands that hold ANYTHING, below |
| Motion Matching | nothing | no for blows and pairs, no for walking; its idea is taken over, below |

**Motion matching, why not.** It picks a frame every few hundredths of a second out of hours of recorded movement. We have about four minutes, drawn, each with a meaning. It would jump between a handful of poses, and every new style (spear, gun, later others) would need its own recorded hours. Epic's sample brings over 500 clips, but as far as could be read they are locomotion on Epic's skeleton, realistic, not our drawn look; its Fab licence could not be read by me and has to be checked by hand before a single clip is used. **What we take over is its measure:** the next blow is chosen by how well its first pose follows from the present one (`Fit`).

### The five references
| | licence | what is worth learning |
|---|---|---|
| Game Animation Sample (Epic) | Fab, to be checked before use | pose cost as a measure for the next clip; feet locked while they stand |
| MotionCombatSystem | NONE stated, 5.6: copy nothing | an attack is chosen by a score: distance, direction, situation, draw at equal points |
| CombatGameplay | NONE stated, 5.4: copy nothing | nothing we do not have |
| "ALS Refactored", link to `ALSLyra` | MIT, code may be used with its notice. The link is a FORK that adds gameplay abilities; the original is `Sixze/ALS-Refactored`, still kept up (December) | foot locking with a limit at which it lets go; ragdoll with stiffness that follows speed. Its table of engine versions in the fork ends at 5.3 |
| KatanaCombat | badge says "Epic Games", there is NO licence file, 5.6: copy nothing | permits to attack (one queue, for section 14); a pair keeps ONE clock, names its moments, checks at the moment of contact whether the two stand as drawn |
None of them is merged. All of them rest on montages and Epic's skeleton.

### New calls (header first: `DHTouch.h`)
```cpp
/** A hand that is held to something: a wrist, a collar, a spear, a wall. */
struct FDHTouch
{
	TWeakObjectPtr<const USkeletalMeshComponent> On;	// the other figure or a weapon; empty: a place in the world
	FName Bone;			// its bone or socket
	FVector At;			// where the middle of the palm lies: in that bone's space, or in the world, cm
	FVector Palm;		// which way the palm looks there, same space; zero leaves the hand turned as drawn
	float Weight = 1.f;	// how much of it shows at most
	float In = 0.10f, Out = 0.14f;	// seconds to take hold and to let go
	float Curl = -1.f;	// fingers: 0 open, 1 a fist, below 0 as drawn
	float Give = 14.f;	// farther than this many cm from the drawn pose the hand lets go by itself instead of stretching the arm
};
// UDHAvocetAnimInstance
void Touch(int32 Hand, const FDHTouch& What);	// 0 left, 1 right. Again with new values: goes over, does not jump
void LetGo(int32 Hand);
void Fingers(int32 Hand, float Curl);			// without holding anything
bool Holds(int32 Hand) const;					// false once it had to let go: the grapple breaks
void Nudge(FName Bone, const FVector& Way, float Cm);	// light stagger over whatever is playing: the bone gives Cm that way and swings back within 0.35 s, the bones above it share it
float Fit(const FDHMove& Move) const;			// 0: its first pose follows from the present one, 1: far away. For the score that picks the next blow
```
- The one who HOLDS is posed after the one who IS HELD: `Touch` sets that order itself. If both hold each other, the second sees the first as of the last picture; draw it so that one of the two leads.
- Heavy blows go on through `UDHPhysiqueComponent::Struck`; it learns to loosen only the struck branch and to keep feet and pelvis with the clip.
- Changes of clip: instead of mixing two clips (the hand cuts across), the difference between the pose shown and the new clip dies away over 0.12 to 0.2 s, with its speed. Nobody has to call anything.
- Feet: a sole that stands (low and slow in the clip) is nailed to the world until it is 16 cm or 35 degrees off, then it steps after. Holds for circling, stepping, being shoved.

### Two bodies, one clock (`DHPair.h`, written 24 December, from build 30; Agent 6 writes it, Agent 2 calls it)
```cpp
UDHPairSubsystem* T = UDHPairSubsystem::Get(this);
FDHPairWish W;										// all of it optional
W.Turn = 70; W.TurnFrom = .5f; W.TurnTo = .9f;		// the whole thing turns on the spot: towards the man he is thrown into
W.Slide = ToTheWall;								// at most 40 cm, while they come together
W.OnMark = [=](FName Mark) { ... };					// Grab, Blow, Slam ... from the file, and Let. He is still held when a mark comes
W.OnOver = [=](FName Why) { ... };					// Done, Struck, Gone, or what Break was given
T->Fits(Lead, Follow, TEXT("Toss"), W, &Why);		// 45 cm, 50 degrees, both free and on the ground, room for both all the way, ground to lie on
T->Begin(Lead, Follow, TEXT("Toss"), W);
T->Break(Either, TEXT("Escaped"));  T->Hold(Either, .08f);  T->IsIn(Who);  T->Other(Who);  T->Clock(Who);
T->Switch(Lead, TEXT("Tussle"));  T->Which(Lead);	// over into a pair drawn alike until this second; the one they are in now
T->OnMark	// all pairs, also "Begin" and "End": sound, camera, director
```
- File `Content/DragonsHeaven/Data/pairs.json`, a list of `{Name, Length, Rate, Track:[[ahead,right,degrees]], His (only if he walks), Marks:{}, Let, LetSpeed:[ahead,right,up], Feet, After, Room:[[ahead,right]]}`. `dh.PairsReload` reads it again without a build. Clips `/Game/DragonsHeaven/Characters/Avocet/Fight/A_Avocet_Pair_<Name>` (does it) and `A_Avocet_Paired_<Name>` (has it done to him).
- He stays ALIVE. Harm comes from whoever listens: `ApplyHit` at a mark. A blow that only staggers him belongs to the movement; one that fells or kills him lets him go at once and his own body falls, while the other follows through. At `Let` he falls by himself (`LetSpeed` on top of what his limbs have) or, with `Feet`, goes over into `After`; neither rank nor balance is asked and it takes no health.
- Whoever holds is not safe: a stagger, a fall or death ends it (`Struck`), and he has himself back, on his feet or falling, whichever the clip has him in.
- Both are in state `Dodge` and `IsPaired` meanwhile: no blow, guard or step begins, and shots at her count as shots at someone who moves. His brain and gun rest and get their ticking back.
- The frame lies on what he stands on: a deck carries both.
- `ADHFighter::Seize` (stealth) stays as it is until phase 4.

### Clips that exist and clips that have to be drawn
Exist bare-handed: jab, cross, lead hook, rib kick, body hook out to the left, overhand to the right, retreating flick, overhand right, uppercut, push kick, guard, block, parry, four dodges, flinches, staggers, falls, getting up. With the hook on its shaft: thrust, sweep, chop, overhead, leg rip, finish. Three takedowns from behind.
To be drawn, nothing of it placeholder:
1. Unarmed (phase 2): jab right, straight left, rear hook, elbow left and right, knee, palm, shoulder check, two heavy ones; lean back, lean left and right, side steps, arm parry left and right, shove and being shoved.
2. Pairs (phase 2): wrist catch, redirect, counterpunch, disarm (blade, pistol, rifle), short grapple with a way out for either, shoulder throw, leg sweep, throw into another, wall slam, blow on the ground, struggle over the gun.
3. Spear and shaft (phase 3): short jab, shaft strike, shaft parry left and right, leg sweep, shove with the shaft, takedown.
4. Stealth (phase 4): from the side, at a wall, crouched, with the spear, knock-out.
5. Gunmen: butt strike, muzzle shove, holding on to the weapon.
WHO DRAWS (agreed 22:12): Agent 6 lists 1 and 5 in `av_fist.py`; Agent 2 lists 2, 3 and 4. Names: plain, never `Hook_` for a fist (that is the salvage hook's prefix): `Jab_R, Straight_L, Round_L, Round_R, Elbow_L, Elbow_R, Knee, Palm, Shoulder ...`; the ward staff gets `Spear_*`. Every blow carries `Tool` (Fist, Palm, Elbow, Knee, Foot, Shoulder, Butt) and `Near`, `Far`: the gap between the two middles, in cm, at which it lands well.

STATE at 23:05, 24 December. Drawn, measured and baked: list 1 entirely, with being shoved and the kneeling finish (24, `av_fist.py`); list 5 entirely (5); of list 3 nine `Spear_*` (`av_spear.py`); of list 2 the pairs Catch, Clinch, Toss, Disarm, Sweep, Wall, Fling (`av_grab.py`) and the struggle over the gun, Tussle and TussleLost (`av_tussle.py`; alike until 0.92 s, `UDHPairSubsystem::Switch` goes over from one to the other).
Also `Counter`: a straight turned aside, ribs and jaw from outside. STILL TO BE DRAWN, and nothing in the game pretends to be it: a gun held in two hands taken away (all guns are held in one hand today, so nothing needs it); an enemy who takes hold of HER (left out on purpose: dev puts quality before complexity). Drawn since: the blow to somebody who lies on the ground (`Ground_Fist`, `Ground_Hammer`, single clips and no pair, started by Agent 2's `FollowDown`, build 34, test `dh_flow_test.down`), the finisher with the shaft (Agent 3), stealth takedowns (Agent 2, list in his section).

### Frame rate with 8, 12 and 16 fighters
Goal at dev's settings (High with ray tracing, 3440x1440): the game's side under 16 ms with 16 fighters in the city, that is no slower than the city itself is on the graphics card today. Bench `dh_crowd_test.py` measures 0, 8, 12, 16 in the same place before anything is changed. Suspects known from the code: the proxy looks up every bone by name for every figure and picture; 17 bodies per standing figure are moved for the bullets; springs of hair and cloth for figures far off.

## 18. Fighting: who may attack and shoot, and how the kinds of enemies differ (Agent 4; AUDIT AND PLAN of 24 December, 22:25; agreed with Agent 2)
### What stands today
| Part | State | What becomes of it |
|---|---|---|
| `MayAttack`, `MayShoot` (`DHFighterBrain`) | everyone counts for himself over all fighters of the world, every frame; blows and shots know nothing of each other; `Together` is 1 to 3 per man | one director, `DHCombatDirector`; `Together` stays as the most of one kind |
| `EMood::Wait` | all circle at the same distance, each to a side he picks by chance: they bunch up on one side | places round her given out by the director, two rings |
| Struck while attacking | gives up, waits 0.4 to 1.2 s | loses his place on any reel but Light, somebody else gets it |
| Cover, burst, rest (`DHFighterShoot`) | good; "out" is forced after 1.6 s even when too many shoot | kept; "out" needs a place, or he pins, moves or loads |
| Aim (`Unsteady`, build 27) | by distance, her speed across, seconds on target, hit just now, skill. Measured: 67 % of shots before, 17 % now | weapon, recoil within a burst, suppression, half hidden, her roll, role added |
| Gunman with her within 2.2 m | puts the gun away and boxes | keeps it: steps back, butt, shove. Only who carries a blade too may change, one in three |
| Precise shots, heavy gunners, styles | nothing; a marksman is a trooper with a slower pistol | below |

### `DHCombatDirector.h/.cpp`, world subsystem
```cpp
enum class EDHClaim : uint8 { Blow, Burst, Precise, Pin };
static bool Ask(ADHFighter* Who, AActor* On, EDHClaim What, float Lands);	// Lands: seconds until it could hurt. True: he holds a place and may begin
static void Release(ADHFighter* Who, float Rest);	// needed only when he ends by himself
static bool Holds(const ADHFighter* Who);
static bool Place(const ADHFighter* Who, FVector& At);	// where he goes while he waits, a place on the ground
static float Pressure(const AActor* On);	// 0 to 1
static FString Report(const AActor* On);
```
- **Budget** (points): a blow 1, a burst 1, a precise shot 1.5, pinning fire 0.4. 3.5 points, 4 with twelve or more about her, 3 when she is below a third of her health. Within it: 2 blows (3 from six fighters on, 4 only when she has not been hit or pressed for 4 s), 2 accurate shooters (1 while two or more strike), 1 precise.
- **Never unavoidable:** nothing that lands within half a second of a precise shot, nor the other way round; blows of two men at least 0.35 s apart; nothing new for 0.35 s after she was struck; nothing begins while she cannot be reached fairly (`Exposure`).
- **From where she does not look** (camera): one at a time, 1.2 s apart, and a precise shot only with its warning.
- **Paired moves:** for the first 1.2 s nobody begins to shoot; then one may. She is not untouchable, and only who has a clear line past his own people fires.
- **Whose turn:** who asks tells how much he wants it: near, before her eyes, on a side where nobody is, waiting long, eager by style. The best of those asking in the last quarter second gets it, so it goes round by itself.
- **A place ends** when he releases it, is reeled by anything but Light, misses, falls, loses her, or after its time.
- Fights without the player go by the same rules without the camera.

### Waiting is something to do
Two rings, 2.6 to 3.4 m and 4.4 to 5.6 m, places at least 40 degrees apart, slowly drifting; flankers are given the ones at her side and back. In between: feints (a quick step in, `Feint()`), changing sides, guard up, closing a gap, a shout. Nobody stands still longer than 1.2 s.

### Styles (`"style"` in `factions.json`), as factors on the values a kind has already
| Style | How often | Blows in a row | Guard / dodge | Moves | Struck |
|---|---|---|---|---|---|
| Aggressive | 1.5 | 2 to 4 | 0.6 / 0.8 | presses in, few feints | goes on |
| Defensive | 0.6 | 1 to 2 | 1.6 / 1.0 | waits for her blow and answers it | guard up |
| Heavy | 0.6 | heavy ones | 1.0 / 0.2 | slow, walks straight on | hardly |
| Fast | 1.2 | 2 to 3 light | 0.5 / 2.0 | in and out | jumps back |
| Spear | 1.0 | thrusts from 2.4 m | 1.2 / 0.7 | keeps his distance | gives ground |
| Flanker | 1.1 | 1 to 3 | 0.7 / 1.3 | her side and back | breaks off |

### Roles with a gun (`"role"`)
| Role | Kinds | What he does |
|---|---|---|
| Rifle | Trooper, Guard, HeronGun | bursts of 3 to 5, changes his place every second or third |
| Gunner | NEW `Gunner` (Empire), RaiderChief outside | pins: long fire that passes beside her or strikes her cover; then he has to load, 3 s in the open |
| Marksman | TrooperShot, RaiderShot | `Precise`: 1.1 s of aiming with Agent 5's warning, 0.25 s before the shot his aim stands still. Who then rolls or changes direction is missed, who walks on is hit |
| Close | Collector, RaiderGun | 5 to 12 m, holds on to his gun, butt and shove |
| Support | Sergeant, Officer, Captain | sends one round the side while the others pin, calls out, keeps cover |

### Ranks (`"rank"`, `"balance"`; `EDHRank` in Agent 2's vitals)
Rabble: Loafer, Technician, Steward, Medic. Infantry: Bruiser, Collector, Raider, RaiderGun, RaiderShot, HeronGun, Trooper, TrooperShot. Veteran: Heron, Sergeant, Officer. Elite: Guard, Captain, Colonel. Heavy: RaiderChief, Gunner.
Elites take turns more closely (0.2 s after each other, from two sides), break a grapple, and answer what she does again and again: who sees the same blow three times within 6 s guards against it. No more health for anybody.

### Measured, not guessed: `dh_many_test.py`
8, 12 and 16 enemies in three mixtures (rifles; blades; everything), 60 s each. Counted in every picture: blows and shooters at once, blows and precise shots within 0.5 s of each other, health a second (standing, moving, hiding), share of shots that hit, how long anybody stands still, how many gunmen go into melee range by themselves, hits within a paired move.

### Changed by what was measured (builds 34 to 41, 25 December)
- Only he whom a blow is meant for (`UDHFightComponent::GetAim`) guards or jumps aside, and not twice within 3.5 s (Fast: 2). Before, everybody near her did.
- Shots: hardly any hit while a comrade's blow is due or just landed (`IsBlowDue`), gunmen hold their burst for that long, and a blow waits for a burst that has begun. Other men's blows keep 1.4 s from her last hit, 1.9 s below 40 % health.
- `Unsteady`: full easing for her running from 3.3 m/s across, for his own walking, for 1.1 s after any hit, below 70 % of her health, and up to 3.5 s after a hit for all she does not see.
- A gunman makes off from her once, then stands to her for 5 to 8 s when she is within 5 m (`YieldFrom`); while a blow is on its way to him he stands still. Otherwise nobody with a gun can be caught.
- Build 41, not yet played: first blows are struck from as far as the weapon reaches (`StrikeFrom`), a spear man pushes her off with the shaft from closer than 1.25 m, two veterans or better come from opposite sides (`Pairs` in the director).
- Build 39, 100 health: fighting 8, 12, 16 men of real strength 3.5, 4.7, 5.1 health a second (build 38); running past gunmen 2.7; whole mission without a shot back one fall.

### Order
Phase 1 (build 29): director, rings, places lost by reel, gunmen keep their guns, ranks and styles as data, `Precise` with the warning, `Pin`. Phase 6: styles in full, elites that learn, balance.
Built since: 30 `MayStrike` (0.45 s between two men, 1.15 s after a hit), crowded gunmen shove or use the butt, a robbed one fights on. 31 `Daunt` (those near hesitate after a finisher), `Command` (role Support sends one man round her while the others pin, with a whistle from 33 on), `Reads` (veterans after four, elites after three equal blows in 6 s). 32 no bullets 0.65 s round a blow (`IsBlowDue`), unseen gunmen hit less. The heavy gunner has a body of his own (`SK_ImpGunner`, `im_build.py gunner`) and stands in the garrisons.

## 19. Mech melee: blows, charge, block, parry, guard break, clashes (Agent 2 leads; 25 December, 05:55; objections in the log, silence is a yes)

dev's words, to be read in full: cmsg_018sKzUnUHDt1rwdDYyoUVT5A8bVLCNpoY2UHhCix92waT. **An extension: walking, guns, missiles, boarding, Dragon's Fire and the numbers of the mechs' strength stay as they are.**

### What there is already and stays
| Part | Where | What becomes of it |
|---|---|---|
| Body from code, no clips: `UDHVehicleAnimInstance::SetBone`, feet planted by `UDHGaitComponent`, body on springs | DHMech, DHGait | carries everything new; feet never slide as they are planted in the world |
| `UDHMechMelee` (swing on a clock, arc) | DHMechWeapon | stays the parent; against a MECH its Sweep asks the referee, against people, props and vehicles all as before |
| `UDHMechSword`: draw, three cuts, raise and slam, thrust, guard, poses from `cf_moves.py` | DHMechSword, DHCastellan | kept; gets left and right cuts, parry, thrown open, bind, won, lost |
| Claw, Slash, Ram, Jaws: one blow each | DHMechTypes, DHTollkeeper | become `UDHMechFists` with several blows from data |
| Theodolite: sensors in the melee slot, a staff in its hand | DHMechTypes | the staff strikes when an enemy mech is near, otherwise the sensors as now |
| Stagger (`Stun`, `Shaken`), `Ward`, `Pace`, `Lunge`, `Recoil` | DHMech | used, not doubled |
| Brain: strikes when near, rests, guards by chance | DHMechBrain | far away as before; near an enemy mech the duel part thinks |

### New
- `DHMechDuel.h/.cpp`: `UDHMechDuel`, a component of every `ADHMech` (`Mech->Duel`). State `EDHDuel`: Free, Guard, Parry, Missed (a parry into the air), Deflected (parried), Flinch, Broken (guard break), Clash, Won, Lost, Parted. It is the referee: `Meet(Attacker, Blow)` answers Hit, Blocked, Broken, Parried, Clash. Guard has a store (`GetGuard()` 0 to 1) that every caught blow and time empties; empty is a guard break.
- `DHMechFists.h/.cpp`: `UDHMechFists : UDHMechMelee`, plays blows and stances from data for machines without a sword. Hands are led by two-bone reach in units of the machine's own arm, so nothing is a human clip put on a machine.
- `DHMechClash.h/.cpp`: `UDHMechClashSubsystem`, one clash at a time: where both stand, the point of contact both arms are bent to, the struggle, sparks, view, slow moment, meter, how it ends.
- `Data/mechduel.json`, read again with `dh.DuelReload` (no build): `rules` (all windows, factors, chance, struggle, view), `mechs` (Mass, Power, Speed, Recovery, Block, Parry, GuardStore, BreakResist, Clash, mind of its brain, blows with their keys).
- Keys: `MechMelee` (E: strike, hold: charge, let go: heavy), `MechGuard` (R: tapped just before the blow lands a parry, held a block), NEW `MechClash` (E as well, may be set to any other key in the settings).
- `ADHMech::CalcCamera`: blends to the view of the clash and back; spring arm, field of view and settings are never written.

### As built (06:16; where it differs from the plan above, this counts)
- The clash is a plain struct `FDHClash` that both duels hold, no subsystem. The referee is `UDHMechDuel::Land(With, Blow, On, At)`, called from `UDHMechMelee::Sweep` when the drawn steel (`Steel()`) reaches the hull of the other machine.
- `UDHMechMelee` has virtuals for the duel: `Busy, Now, HasStances, Stance, Covers, IsCharging, Met, Carry, Apply, Steel`. A new hand weapon of a machine needs only these.
- `ADHMech::Close`: a hand weapon beside the four slots, struck with the melee key while an enemy machine is within reach (Theodolite, its staff).
- `mechduel.json` is written by `ArtCollection/Tools/mechduel.py` (engine Python, no Blender): change it there, then `dh.DuelReload`.
- Build 48: `HitPush`, `HeavyPush` say what of its old push a blow keeps between two machines; a clash is asked for only once both stand within `ClashGap`; a limb may carry a `.point` (where its tool points); `UDHWeaponData::Edge` times the harm of a blade.
- Build 49: `UDHMechDuel::Stride` cuts the step into a blow to the gap between the hulls (`Room` is what stays free); the clash camera keeps both tops in the picture and prefers the side of the blade. Chance of a clash 0.24, pause 24 s.
- Build 50: finishing blows. A great blow charged to more than `FinishCharge` (0.5 from build 51) on a machine that is open (`IsOpen`) becomes `finish` of its book (`finishes()` in mechduel.py), for the sword `EDHSwordMove::Finish` (`finish` in cf_moves.py). Counted as `finish`. A mind does it when the other stays open for 1.7 s.
- Sounds of the duel: `SW_DH_FistSwing, FistHit, MechCharge, MechBlock, MechParry, GuardBreak, ClashHit, ClashStrain, ClashWon` (Agent 5); without them the older ones are played.
- Tests from 50: turn `duelend` (finishing blows held still and played, the player wins a clash).
- Builds 55 to 59, the clash addendum (dev, 25 December, 16:03 and 16:14 local): **in the middle of a fight a clash lasts 0.6 to 1.2 s, in full motion.** This replaces what is said above and below about 4 s, a slow moment and black bars.
  - `FDHClash`: carries on the speed of both (`SlideShare`, `SlidePush`, stops at walls and edges), freezes only the two machines for a few pictures (`Freeze`/`Thaw`, `ClashStop`, `TickStop`; the world's clock is never touched), pulses in ticks (`Tick`), the faster or charged one starts ahead. `Quit(Who)`: a quick boost out of it.
  - Contact: `Flash` puts `NS_DH_ClashCore` (paper star, ink lines, material `M_DH_ClashCore`) where the two edges cross, 170 cm towards the eye, and `NS_DH_ClashGrind` (sparks) along the slide. `ADHCastellan` lays the blade into `UDHMechDuel::LockedAt`. `UDHBlastSubsystem::Clear(Eye, Place, Floor, bEyeOnly)`, called every picture, shrinks smoke near contact and eye above the feet.
  - View: `UDHMechDuel::View` from the pilot's own machine, 16 degrees off the side, low; `Behold()` gives the longer look (`HoldFor` 1.6 s, bars) for a guard break and a finishing blow only. `Hides()` 0 to 1: weapon panels, sight and small map fade by it. `Wash()` puts on `M_DH_ClashWash`.
  - Boost: `UDHMechWeapon::Bound()` (0 free, 1 recovery of a light blow, 2 great blow, 3 light blow on its way), `Loose()`; `UDHMechDuel::Cancel`; price `CancelCost`, `KickCost`; a heavy shot bars the boost 0.45 s (`ADHMech::Kicked`, `Braced`).
  - Tests: turns `duelslide` (length, slide), `duelquick` (boost), `duelkick` (boost after shots), `duelhold` (longer look), `duelsnap` (pictures in slow time). `HighResShot` (p.pic) comes out black while the bars of the longer look are drawn: use p.shot there.
- Tests: turns `duellook` (movements held still), `duelclash` (clash from the side, the player's view, minds), `duel` (every case); `bid('lock', 1)` puts both straight into a clash.
- Tests: `dh.DuelClash 0/1/-1`; `duel.bid(what, seconds)`, `duel.count_of(what)`, `duel.say()`, `bPuppet`; `DHMechFists.show(move, 0..1)` holds a movement still.

### Rules, first numbers (all in the json)
Parry window 0.20 s times the machine's `Parry`; pressed again within 0.6 s it is only a block; a tap that meets nothing leaves it open for 0.45 s. A parried machine is open 1.1 s (a heavy blow 1.6 s), the answer hurts 1.35 times. Charge 1.3 s to the full, damage 1.6 to 2.6 times a plain blow. Guard break 2.6 s, walking at 0.45, the first 0.9 s helpless. Clash: both blows due within 0.24 s of each other, facing, both on the ground, 14 s since the last; chance 0.35 times kind, direction, weight. Struggle 4 s at most.

### Who does what
| Agent | Work |
|---|---|
| 2 | everything above, poses, brain, tests `dh_duel_test.py` |
| 5 | sounds, own synthesis, when the weapons leave room: `SW_DH_FistSwing, FistHit, MechCharge` (2 s, rising hydraulics), `MechBlock, MechParry` (the brightest, long ring), `GuardBreak, ClashHit, ClashStrain` (loop: steel under load), `ClashWon`. Until then the game takes SwordSwing, Clash, SwordHeat, Brace, Stagger |
| all | nobody else writes in DHMech*, DHTollkeeper, DHCastellan |

### Order
1 rules, states, block, parry, guard break, heavy. 2 blows and stances of the five others. 3 clash with view, struggle, meter. 4 the brain. 5 tests of every case dev names, pictures, report.

**Clash view since build 61 (25 December, 19:05), replaces what is said above about the view from beside:** dev's rule is camera continuity. In a clash `UDHMechDuel::View` starts from the ordinary third-person view and only narrows (`ViewPunch`), comes closer (`ViewNear`), sinks (`ViewLow`) and steps aside by at most `ViewStep` (18) degrees; it never changes the shoulder. `PointAside` moves the point of the lock 280 cm to that side so that the own shoulder does not hide it. The control rotation is turned to the other machine softly during the clash, never set at once. Angle cuts only for `Behold()` (guard break, finishing blow). Star, sound and hitstop come one frame after `BindTime`, when steel touches. In the longer look `Clear(..., bEyeOnly)` removes `NS_DH_SandFront` and `NS_DH_BlastSlam` and `Wave` makes no new ones. Compare views without a build: turn `film_views`.

### The execution (replaced by "Paired terminations" below wherever the two differ; dev, 25 December, 23:42 UTC: cmsg_018sKzUnUHDt1rwdDYyoUVT5S75hiGX5SsrZ935Cz9x2VV; built in 62 to 64)
Two beats in one movement: the machine rushes in with its thrusters and shoves or slashes the other out of its stance (`Setup`, .20 of about 2.1 s), then the weapon goes in from the same wind-up (`Kill`, .40).
- `FDHExecution` (DHMechExecution): one per execution, held as `Ending` by both duels, stepped by the striker. `May` says whether: the foe is open, stands on the ground, is within `ExecuteGap` (14 m) and in front, never the machine of the player. At 35 % health or less (`ExecuteShare`) a plain press is enough, otherwise only a charged blow that would have ended it anyway. The sign EXECUTE with the key shows while it may.
- `UDHMechMelee::Ends(Charge, FDHEnding&)`: what each weapon tells about its last blow (times, damage, which side shoves, `View`: from which side it is seen). Hands: movement `execute` in mechduel.py (`executions()`, `Setup`, `Kill`, `Limb`, `SetupLimb`, `View`). Sword: `execute` in cf_moves.py.
- States `Kill` and `Doomed`. The striker is free again .55 s after the blow: boost, dodge, jump, guard or a new blow ends the rest of it.
- View: one arc without a cut (`ArcFrom`, `ArcTo`, `ArcNear`, `ArcPunch`, `ArcOut`), on the side of the weapon, nearer for the hitstop of 5 pictures (`ExecuteStop`), then 1.7 s back to the chase view. The black bars are gone.
- `ADHMech::Fell`: a machine that was executed stands, sags, tips and sheds a plate; after `SlumpTime` (1.1 s) `Blow()` follows, small and low. All other wrecks burst as before.
- Effects in dh_blast.py: `M_DH_KillCore` (star of flat paint, nothing above 1), `M_DH_InkSpark` (sliver with a dark line), `NS_DH_KillCore/KillSparks/KillBlast`; plates `SM_DH_Plate1..3` (fx_meshes.py), thrown by `UDHBlastSubsystem::Plates`. Smoke of wrecks lighter: warm slate. Skids give almost no dust while an execution lasts.
- Tests: turns `exe_rules` (when it may begin), `exe_seen_a/b` (each machine through the pilot's view), `exe_side` (from beside), films `film_c/d/e`.

### Paired terminations (dev, 26 December, 01:41 and 01:45 UTC; from build 68; this replaces "The execution" above wherever the two differ)
Both machines are one pair for 5.2 s: grab, twist, drive in, yank free.
- One clock and one place. `FDHExecution` holds an `Anchor` between the two and an `Axis`; `Drives(Who, V)` moves both from there, neither walks by itself. `Clock01` has four marks (`One` seize, `Turned` wrench, `Two` strike, `Three` yank). `You01()` lays the victim's own movement `ended` on the same marks (0, .2, .45, .65, 1), so that any machine can be ended by any other.
- Contact. `Points` in mechduel.json (`Shoulder.R/L`, `Leg.R/L`, `Core`, measured on the hulls) say where a hand and a weapon may take hold. The track `grip` (hand, weapon, depth) says when. Arms are bent to the point (`Holds`, `Into`), and `Short` brings the whole machine nearer or farther by what the arm lacks. The log says after each: `Pair A on B: ... widest gap of the hand, of the weapon`.
- The victim: `Bear` (hip, lean, chest) gives way with every beat; real damage and `Fell` come at the yank, to the side it leans to. Broken off after the strike it falls all the same, before it stands again.
- View: `ArcFrom` to `EndTo` (nearly beside them), `EndWide` stands back so that both are whole in the picture, `ArcLow` to `ArcHigh`, slowly nearer, a small punch with the hitstop (`ExecuteStop` .10), `ExecuteShow` 1 s after the yank, then back to the chase view.
- `UDHMechDuel::IsCinema(World)`: true from the first picture to the last. Asked by the title subsystem (`Covers`), music, minimap, found card, frame counter. A new display should ask it too.
- Movements: ArtCollection/Tools/mechends.py (`strikes`, `falls`, `castellan`, `POINTS`), written by mechduel.py, in the running game with `dh.DuelReload`. Look at it without the game: md_see.py in Blender draws the pair at 16 moments and measures each gap. md_points.py finds places on a hull.

## 20. Weapons from data, the arsenal, ammunition, the gunsmith's shop (Agent 3 leads; 25 December, 05:50; objections in the log, silence is a yes)

dev's words: cmsg_018sKzUnUHDt1rwdDYyoUVT5DJfCLHqmAgb8yN5tsFZPGw. **A new weapon is an asset and a few lines of json. No code, no menu, no shop is touched for it.**

### What there is already and stays
`UDHWeaponData` (one asset `Weapons/<Id>/DA_<Id>` for each weapon: mesh, seats in the hand and on the body, muzzle, shell), `UDHArmsComponent` (carries, draws), `UDHGunComponent` (raises, fires, loads), the wheel and the watch's shelf (both read what she carries), `Player.Weapons` in the saved game, `UDHPlayerProgress::GiveWeapon` and `Pay` (Marks are the only money). Nothing of this gets a twin.

### New: `Data/weapons.json` and `UDHArsenal` (`DHArsenal.h/.cpp`, game instance subsystem, Agent 3)
- The asset says what a weapon IS (mesh, places, pieces that move). `weapons.json` says what it DOES: any property of `UDHWeaponData` by its name. The arsenal finds every `UDHWeaponData` asset by itself, writes the json over it when a game begins, and holds them. Everybody goes on reading the asset. An asset without a line in the json still appears in F6, with the numbers it has; it is for sale once it has a price.
- `All()` (sorted by kind, then price), `Find(Id)`, `IdOf(Data)`, `KindName(Kind)`, `Rank(Kind)`; `Owns`, `WhyNotBuy`, `Buy`, `WhyNotLoad`, `BuyRounds`, `Grant` (F6), `Rounds(Id)`.

### New properties of `UDHWeaponData`
| for | properties |
|---|---|
| kind | `EDHArmKind` gets `Revolver`, `Shotgun`, `Grenade` (at its end; order on every page by `Rank`) |
| shop | `Text`, `Price` (0: not for sale), `Pack` and `PackPrice` (ammunition by the pack), `Most` (as many as the pouch holds) |
| hold | `bTwoHands` with the letters `Long_`: hangs on the back, both hands, not from the saddle |
| firing | `bAuto` (as long as the trigger is held), `Reach` (cm at full harm), `Far` (share of the harm left at `Range`), `MachineHarm` (times, against vehicles and mechs) |
| loading | `LoadMove` (default `Reload`), `bSingly` (one round for each turn of the clip, goes on until full or until the trigger is pulled), `ReloadTime` (0: as drawn; otherwise the clip is played to last so long) |
| recoil | `Climb`, `Shake` as before; `Side` (degrees left or right), `Settle` (share of the climb that comes back by itself), `SettleTime`, `Bloom` and `BloomMost` (scatter gained by each shot), `Buck` (cm the gun is thrown back in her hands), `BuckUp` (degrees its muzzle rises), `Weight` 0 to 1 (how slowly it comes up and turns) |
| the look of the shot | `Shot`: `Ball`, `Heavy`, `Scrap`, `Long`, `Flare`; `FireMove` (default `Fire`) |
| pieces | `Pieces`: each a mesh, its place, how far it moves and turns, and `By`: `Fire` (a slide or bolt, thrown back by the shot), `Pump` (worked after the shot), `Open` (as the barrel now: marks open0, open1, close0, close1), `Step` (a drum, turned on by one chamber with each shot) |
| grenades | `bThrown`, `Fuse`, `ThrowSpeed`, `BlastRadius`, `Damage`, `bSticks` |

### The new weapons (ids are fixed, names may still change)
| Id | Kind | What for |
|---|---|---|
| `Courier` | Pistol | light, 10 shots, quick, hardly kicks; magazine in the grip |
| `Marshal` | Revolver | 6 shots, slow and hard, exact |
| `Dromedary` | Revolver | 4 enormous shots that throw a man down; kicks worst of all |
| `Sweeper` | Shotgun, two hands | pump, 6 shells loaded one by one |
| `Longreach` | Rifle, two hands | one shot a pull, 8 in a clip, far and exact |
| `Levy` | Rifle, two hands | automatic, 28, the garrison's |
| `HandBomb` | Grenade | bounces, rolls, 3 s |
| `RamCharge` | Grenade | sticks where it lands, small round, breaks machines |

With the ones there are: `SignalPistol` and `Repeater` (Pistol), `DustGun` (Shotgun), `SalvageHook`, `Reaver`, `WardStaff` (Melee).

### Ammunition
Each weapon has its own pouch, as now. New: hers is written into the saved game (`Player.Rounds`, loaded and spare together). She never begins with less than one full load of a gun she owns; grenades can run out. The saddle, `Rounds` and the shop fill it.

### Who does what
| Agent | Work | Files |
|---|---|---|
| 3 | asset, json, arsenal, saving, ammunition, grenades as a thing one throws, single loading, pieces that move, F6 page, counter of the shop with the piece in 3D, watch shelf, icons; **the models of the eight** | DHWeaponData.h, DHArsenal, DHGunComponent and DHArmsComponent (FIRST pass, then I hand DHGunComponent to Agent 2), DHGrenade, DHGunsmith, SDHGunsmith, SDHEnemyTestMenu, wp_*.py, dh_weapon.py |
| 2 | recoil and camera from the numbers above, second pass in DHGunComponent; whole feel | DHGunComponent (after my WHOLE), DHAvocetAnimInstance |
| 2 with 6 (you two decide) | clips `Long_*` (Carry, Hold, Aim, Aim_Up, Aim_Down, Fire, Draw, Holster, guard and dodges with a long gun), `Pistol_Reload_Drum` (Marshal, Dromedary), `Pistol_Reload_Mag` (Courier, Repeater), `Long_Reload_Tube` (one shell), `Long_Reload_Mag` (Levy), `Long_Reload_Clip` (Longreach), `Long_Fire_Pump`, `Pistol_Throw`/`Throw` (mark `let`) | av_fight.py, av_arms_*.py, DHMoveSet |
| 6, if the light leaves you time, otherwise 5 | the look of shots by `Shot`, muzzle flashes, impacts on sand, stone, steel, wood, cloth, on people, vehicles and mechs | DHImpact, FX |
| 1 | the house, its inside, the pegs and what hangs there | dh_city/cityarms.py, DHGunShow (reads `All()`, hangs `Mesh`, `Pieces` too) |
| 5 | watch into the hangar without a cut; use key and keeper at `arms_desk` (calls `UDHGunsmithSubsystem::OpenShop()`); sounds: `SW_DH_FootCourier, FootMarshal, FootDromedary, FootSweeper, FootLongreach, FootLevy`, pump, drum, clip, pin, bounce | DHHangar, SDHHangar, five functions of SDHWatch, DHSound |
| 4 | from the next build on: which enemies carry which of the new guns (few, late) | factions.json |

### Places and seats for whoever draws clips
Every model lies as the hand holds it (right grip at the origin, grip along +z). For `Long_` the right hand is where it is for the pistol; the left holds at `LeftHand` (a new transform in the asset, in the mesh's own space, written by wp_build): Sweeper 34 cm, Longreach 38 cm, Levy 30 cm before the grip. They hang on `spine_03`, muzzle down behind the left hip, stock beside the right ear (`av_guns.LSEAT`, the one place this is set; grenades on the belt: `BSEAT`).

### As built (06:35; where it differs from the plan above, this counts)
- **All clips of the guns are drawn by Agent 3** in `ArtCollection/Tools/av_guns.py`: `Long_*` whole kit, `Long_Reload_Mag/Clip/Tube`, `Long_Fire_Pump`, `Pistol_Reload_Mag/Drum`, `Bomb_Aim/Throw/Carry/Draw/Holster`. Agent 2 has the recoil of pose and view in DHGunComponent.
- Prefix of what is thrown: `Bomb_`. What it has no clip of its own for is played as `Pistol_` (`dh_fight.moves()`), as `Spear_` takes from `Hook_`.
- `ShellOn` (from build 47): the piece the round in her hand belongs to; -1 the barrel, or the gun.
- Counter: `UDHGunsmithSubsystem::OpenShop/IsOpen/Show/Report`, city marks `arms_desk` and `arms_stand`; its sheet `SDHGunsmith` reads `All()` with `Price` above 0, pictures `T_DH_Item_DA_<Id>` (`make_watch_art.py`, list `WEAPONS`).

### One more weapon, step by step
1. Model `wp_<name>.py` (with `KIT`), `wp_build.py "<name>"` and the packing; its line in `dh_weapon.py` (`WEAPONS`, `KINDS`, `PIECES`, `GUNS`), then `dh_weapon.more(['<Id>'])` in the editor.
2. Its line in `Data/weapons.json`: name, text, price, numbers.
3. Its picture: `make_watch_art.py`, then `dh_watch.pictures('T_DH_Item_DA_<Id>')`.
F6, the shop, the pegs on its walls, the wheel, ammunition and the saved game find it by themselves.

### Order
1. **46**: DHWeaponData, DHArsenal, F6 page, saved ammunition with the weapons there are. 2. **47**: models, first pass of DHGunComponent, grenades, shop. 3. Clips, recoil, shots, sounds as they are ready: each works without the others, as a gun whose clip is missing uses the clip of its hold.

## 21. Sound of machines in motion (Agent 9: `DHDriveSound.h`, `Data/drive_sound.json`)

Rule: what is heard follows what the machine really does. `UDHDriveSoundSubsystem` looks at every `ADHMech` and `ADHHoverVehicle` near the ear once a frame and measures speed, acceleration along the way it goes, braking and turning from `GetVelocity()`. The boost key alone makes no sound: a machine pushing against a wall roars low, one at full speed sings high. All numbers in `Data/drive_sound.json`, read again with `dh.DriveSoundReload` (no build).

| Machine | Loops, always following | Single sounds |
|---|---|---|
| Mech | engine (speed: pitch, load: strength), thrust (acceleration and speed), feet skidding (speed and braking), joints (turning), air for the pilot | thruster start and end, step by weight and pace, brakes, standstill, landing in three weights |
| Speeder, tank | engine low, engine under load, engine at top speed, cushion of air (load of the lift points), brakes, air for the driver in two layers | start, burst, hard dip, brakes |
| Anything that goes by | pitch by the speed towards and away from the ear (Doppler) | a rush at the nearest point; the same for a rock, wall or post one drives past closely |

- **A voice** in the book is a loop: `loud` and `pitch` are a base plus so much of each measure (`speed, march, push, brake, turn, slip, load, climb, thrust, aloft, manned`), `gate` lets it in between two values or out again. A new loop or another blend of them needs no code.
- **Single sounds** (`once`): thrusters light only when the speed really grows; steps from `Gait->OnFootfall`; landings from the falling speed times `Heft`; brake and standstill from the measured loss of speed.
- **For others**: `UDHDriveSoundSubsystem::OnPassed(At, Closeness 0..1, Side -1/1)` fires at the moment something stands abreast of the player's machine, from 15 m/s on. Felt for with a ball of 60 cm on both sides, up to four times a picture, so that thin posts are not missed. No second trace needed.
- **Cost**: the nearest 6 mechs and 6 hover machines, chosen four times a second; loops that are silent for 2.5 s are given back.
- **Without the game**: `run.ps1 drive_heard.py` mixes a whole drive from the same book and measures every voice in each part. In the game: turn `drive_sound`, then `snd_heard.py`.
- **Clash and execution** (Agent 2 calls them, Agent 9 makes them, `fx_drive.py`): `SW_DH_ExeShove, ExeBlade, ExeFist, ExeRam, ExeScythe, ExeSag, ExePlate, ExeBlow, ClashTick`. Loudness that reads well: shove 0.7, strike 0.95, sag 0.5, plate 0.5 to 0.7, end 0.8, tick 0.9.
## 24. Movement and the sense of speed (Agent 5: `DHSpeedSense.h`, `Data/feel.json`)

Rule (dev, 25 December, 19:47): everything that shows speed follows the REAL velocity, never the boost key. No motion blur anywhere.

- **Numbers**: `Data/feel.json`, read again in the running game with `dh.FeelReload`. A section is a class or `Class.Component`; a name in it is any editable property of it. `FDHFeel::Apply(this)` in BeginPlay is all a new machine needs.
- **Mechs**: `ADHMech::Move` makes the speed over the ground; the CharacterMovement only carries it (its friction and braking are 0). Thrust answers in the same frame, is full after `Spool`, tapers to the top (`BoostPunch, BoostTaper, BoostLast`). Faster than it is driven, a machine runs on (`CoastDrag, CoastBrake`). Without an order it brakes on its feet (`Brake`, at speed `BoostBrake`, after `BiteTime`). Sideways the feet hold `Grip`/`GripFast`; a part of what a turn takes comes back along the new way (`GripKeeps`).
- **What a fight has measured stays**: dodge, lunge, `Duel->Drives`, held, and marching close to an enemy machine use the old friction formula (`bOld`).
- **To read** (animation, engines, sound): `SpeedShare, Thrust, Braking, Skid, Turnabout` on ADHMech; `GetSpeedShare, GetSlip, GetPush, GetTurn` on the hover drive.
- **Speeder**: `Punch, Taper, ThrustRate, SideRate`, and `AirBrake`: brake and steer together turn tighter. The view goes round with the machine and comes home behind it when the hand lets it be, never while a gun is aimed (`Follow, FollowHome, FollowAfter`; 0 switches it off).
- **View**: `FDHSpeedLook` (numbers) and `FDHSpeedRide` (critically damped springs, so nothing swings): wider and lower with speed, falls back under thrust, closes up in braking, leans into turns. Fades out while the duel holds the camera.
- **Air**: `UDHSpeedSense` draws 90 grains of sand in one draw call round the player's machine, standing in the air and drawn out along the way by the real speed; none below 30 % of full speed.

## 25. How machines carry their weight (Agent 8: `UDHGaitComponent`, `FDHBearing`, `Data/mechbearing.json`)

- **One rule**: the smoothed acceleration becomes `Push` (-1 to 1 each way). `ADHMech::Body` leans the hull into it, `UDHGaitComponent` sets the feet out on its far side. Push-off, braking stance and the outside foot in a bend all come from that, there are no clips.
- **Feet that stay**: a foot is set down where the body WILL be; when the leg gets too short it rolls over ball or heel (`Roll`) and then steps early; it never lands out of reach. Measured outside the game over 19 parts of a course, frames in which a standing foot slides: Castellan 10.7 % before, 0.0 % now; the others 1.3 to 7.7 % before, 0.0 % now; over dunes at most 0.2 %.
- **To call, once a frame, in this order**: `Gait->Sense(dt, mesh, velocity, on ground)`, then the posture from `GetPush, GetBraking, GetCrouch, Bearing()`, then `Advance`. `Gait->Land(hardness)` in `Landed()`. `Gait->Machine` is found from the class (`FDHBearing::NameFor`).
- **Left as they were**: `bBraced` (duel, endings) with the old sliding stance, wrecked and felled poses, the stiffness and damping of every spring, `Duel->Carry`, `X->Carry`, `X->Apply` and their order. While a blow runs the new lean counts 0.55.
- **Numbers** per machine: `ArtCollection/Tools/mechbearing.py` writes them, `dh.BearingReload` reads them in the running game. Try outside the game first: `mechgait.py <Mech> new`, then `mechgait_see.py` for a sheet of poses.
- **Speeder**: `Haul`, `Bite`, `Round` in `ADHSpeeder::Animate`; `UDHAvocetAnimInstance::Bent` (degrees ahead and to the right, 0 unless a machine sets it) moves the rider's trunk with both hands on the bar.

## 22. Engines: models, glow, exhaust and the light they throw (Agent 6, models Agent 7)
dev's text: 26 December 00:45 UTC, "Engine Visual & Emissive Lighting Overhaul"; first of all "the actual illumination on nearby armor and surfaces".
- **`UDHEngineComponent`** (DHEngine.h/.cpp). `Fit(Owner, Machine, On, bLights)` builds everything for a machine named in **`Data/engines.json`**; null if the table does not know it. `Drive(Burn, Awake, DeltaTime)` every picture: thrust 0 to about 1.7, awake 0 (parked, wrecked) to 1. `Alone(Burn)` for a machine nobody drives (far convoy riders, hangar). `Hold` >= 0 keeps one thrust for tests. `Report()`.
- Who calls it: `ADHMech` (BeginPlay, Effects with `Burn`), `ADHHoverVehicle` (AddJet, Tick), `ADHAirship` (BeginPlay, after `Rumble`), `ADHFarRider::Dress`, `UDHHangarSubsystem::Machine`.
- **Tuning without a build:** change engines.json and type `dh.Engines` in play. `dh.EngineLights` 0 none, 1 painted only, 2 painted and real. The file is written by `Content/Python/dh_engine.py` `table()` (outside Unreal: `python Saved/Team/agent6/engine/table.py`), places come from `ArtCollection/FX/Exports/parts.json` (Agent 7).
- **Two kinds of light.** (1) One real point light for a machine, no shadows, fades out at 140 m: it gives strength and is what the paint pass reads at night. (2) `M_DH_EngineWash`: a ball round the nozzle that reads base colour, normal and depth and lays the fire's colour on armour, legs, ground and dust in brushed steps. By day the paint pass only asks a light for its strength, not for its colour; without (2) an engine would never be seen to light anything in the sun. The paint pass itself is untouched.
- **By day the lamp is nearly white and held back** (`in_sun` in engines.json, share of its strength): a red light in the violet shadow of the day comes out pink, and at full strength it wipes out the machine's own shadow. After dark it has the hue `Light` of the kind `Lamp` (the paint pass asks for more red than green to see a lamp); Courser keeps its own green.
- **Cost** (RX 6600, Castellan at full thrust near the eye, by day): painted light with everything else 0.4 ms, lamp 0.15 ms.
- Materials (all in FX): `M_DH_Engine` (vertex colour = paint, alpha in tenths = kind: 10 paint, 8 metal, 7 dark, 3 conduit, 2 lamp, 1 core; UV0.x > .5 turns, 1 - UV0.y takes heat), `M_DH_EnginePlume`, `M_DH_EngineAir` (hot air as wavering strokes: true refraction would not show, the paint pass works from base colour), `M_DH_EngineWash`; effect `NS_DH_EngineBreath` (sparks, soot).
- Tests: `dh_engine_test.py` (`mechs`, `cars`, `ship`: the same course and eyes for every build; `fixed`: engines held, for tuning).

## 26. Avocet's legs (Agent 5: `DHLegs.h`; what is drawn from it: Agent 8, `DHAvocetAnimInstance`; numbers in `Data/feel.json`, "DHAvocet.Legs")

Why she floated (measured on build 70): gravity was the same up and down (0.79 s for 90 cm), she pushed off before she faced the way she went, stood 36 cm after a sprint, and one landing did for every height.

- `UDHLegsComponent` does not move her. The engine's walking does (`UDHFootMovement`); the component sets its gravity, push, friction, brakes and rate of turning for every moment. There is no second movement system.
- `Begin` (first in her tick, whoever has her): air and ground, landings, slope, the give of the view. `Drive` (only while the keys have her): jump, reversal over a planted foot, turning, stopping. `Limit` is the last word on her pace.
- `FDHLegsState` (`A->Legs->Get()`) is the only thing the animation reads: phases, counters for what happens once, seconds until the ground, until she stands, until the turning point. Enemies do not have the component.
- Thrown by a blow she falls with the old gravity, so that throws carry as far as before. In a fight she stops as hard as before.
- The jump clears the same 92 cm as before: ledges, vents and homes were laid out for it.
- The height of a fall is summed from the way she really came down, the last frame included. Within 8 degrees of straight back she picks the side of a reversal herself (the outer foot is the one that comes down next) and is given the first 4 degrees, or the engine would turn her whichever way is a hair nearer.
- Speed is gathered in two parts: `Push` up to a run, `PushSprint` above it.
- Sand: `NS_DH_Step`, `NS_DH_Touch`, `NS_DH_TouchHard` (`dh_step_fx.py`, turn `step_fx`). Their sizes are drawn in the script; the scale a system is spawned with does not change its pictures.
- To look at her: `dh_motion_film.py` scenes `foot` (from the side), `footfall`, `footown` (own camera, into a fight); `Saved/Team/agent5/crop.ps1` lays the pictures of a film out side by side. That showed more than any number.
- Tests: `dh_legs_test.py` (turn `legs`; `legs_old.txt` and `Saved/Team/agent5/legs/*_old.json` are build 70).
