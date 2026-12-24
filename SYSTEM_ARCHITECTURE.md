# System architecture

How the game is put together and through which calls its parts speak with each other. Who owns which file stands in `COORDINATION.md`, what is planned and finished in `FEATURE_ROADMAP.md`. Kept by Agent 5; every agent corrects the section of their own system in the same change that alters an interface.

Unreal 5.9, one C++ module (`Source/MyProject`), one world (`/Game/DragonsHeaven/Maps/DH_OpenWorld`). Data that a designer changes lies in `Content/DragonsHeaven/Data/*.json` and is read by `FDHCatalogue::Read`. Models, clips and paint come from scripts in `ArtCollection/Tools` (Blender) and are imported by `Content/Python/dh_*.py`.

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
Sleeping: `UDHSleepSubsystem` (`DHSleep.h`): `Open(Bed)` shows the sheet, `Sleep(Hours)` does it, `WhyNot()` says what is against it. Seven hours make her whole again. A sandstorm that was due meanwhile has come and gone, or is under way when she wakes.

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
