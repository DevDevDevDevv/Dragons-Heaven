# Coordination

One table for the whole team, in one shared folder with one Unreal editor and one build. Read this before touching a file.
What is planned and what is finished: `FEATURE_ROADMAP.md`. Which calls exist between the systems: `SYSTEM_ARCHITECTURE.md`. The diary of 23 December until 23:55, word for word: `Docs/Coordination-2026-12-23.md`.
Kept in order by Agent 5. Everybody writes in it: change your own rows, append to the log at the end, and leave the rest alone. Read the file again right before you write, since others write at the same moment.

## Rules

1. All six work at the same time wherever their tasks do not depend on each other. Work that exists is never thrown away or begun again.
2. Nobody edits a file of somebody else without asking the owner. Shared files: enter yourself under "Files being modified" first, and take yourself out afterwards.
3. Agree on the interface first, write it into `SYSTEM_ARCHITECTURE.md`, then build on it.
4. One build queue. Only Agent 2 starts a full build, with Unreal closed, and never while dev is playing or a .cpp or .h is half written. A check of the game target (`MyProject`, not the editor) is allowed to everybody, one at a time.
5. One hand on the editor at a time: `Saved/Locks/editor.txt`. dev may be playing; then the editor is dev's.
6. Test each part as soon as it is whole. Do not wait for everybody.
7. Keep what works: no needless rebuilding of old code, no second system for something that exists, data before code, and count what it costs per frame.
8. Working features before placeholders. Nothing is called finished that nobody has seen work in play.
9. In this folder nobody switches the branch, stashes, cleans or resets. About 1,900 changes lie here uncommitted, and it is the only place that holds everybody's work together.
10. `Saved/SaveGames/DragonsHeaven.sav` is dev's own game: tests with `dh.Save 0` or `dh.SaveSlot <name>`. dev's graphics choices stay as they are.

New tasks of dev are split by the coordinator along the roles below.

## Agents

| Agent | Role | Thread | Session name | Now |
|---|---|---|---|---|
| 1 | World and environment | Build player homes and polish world | Build enterable, furnishable player homes | homes, interiors, placement mode, desert scrub, oases |
| 2 | Mechs, vehicles, combat | Add cover system and fight camera | Add cover system and fight camera | free; runs the build queue and the combined tests |
| 3 | Player, inventory, progression | Sell furniture for player homes | Build inventory pages and clothing store | owning and buying furniture and homes, the furniture shop |
| 4 | Missions, factions, world AI | Finish weapon wheel and raider convoys | Finish weapon wheel and raider convoys | free |
| 5 | Gameplay systems and interactions; these three documents | Build shared gameplay systems | dragons-heaven-8d | use key, sitting, desks, beds, saving the homes |
| 6 | Graphics, animation, optimization | Build modular clothing system | Build modular clothing system | guild hall, seed heads of the grass |

The lead coordinator is the Claude in the project chat.

## File ownership

C++ is in `Source/MyProject`. A name stands for its .h and .cpp.

| Agent | C++ | Data and scripts |
|---|---|---|
| 1 | DHHomes, DHFurniture, SDHFurnish, DHCityData, DHCityCell, DHCityAmbience, DHCrowdSubsystem, DHCivilian, DHCivilKit, DHSky | furniture.json, homes.json, sky.json; `ArtCollection/Tools/dh_city/` except the files named below; dh_homes, dh_oasis, dh_wild, dh_city.py |
| 2 | DHMech* (with DHMechSubsystem), SDHExitMechMenu, DHTollkeeper, DHCastellan, DHHover*, DHSpeeder, DHStreets, DHGaitComponent, DHVehicleAnimInstance, DHCombat*, DHFight*, DHWeapon*, DHMoveSet, DHDuelistMoves, DHKnightMoves, DHLockOnComponent, DHVitalsComponent, DHHealthComponent, DHBlast, DHDragonsFire, DHCoverComponent, DHArmsComponent, DHGunComponent, DHWheel, DHFlashLight, DHCameraShake, DHCombatTestSubsystem, SDHEnemyTestMenu | av_cover, dh_cover_test, dh_streets_test, dh_wheel_test, dh_mech_test, dh_fight_test, dh_fight_view_test, dh_turn |
| 3 | DHProgress (the books), DHCatalogue, DHBelongings, DHBoutique, SDHBoutique, DHWatchSubsystem, SDHWatch, DHHangar, SDHHangar, DHPaper, DHWardrobe, DHWardrobeData; new: DHFurnishings, SDHFurnishers, DHShowroom | catalogue.json, clothing.json, hangar.json, dh_wear*, dh_store_test; new: cityjoiner.py, dh_furnish_shop, dh_furnish_test |
| 4 | DHFactions, DHEncounters, DHConvoys, DHMissions, SDHGuild | factions.json, missions.json, dh_stage4_test, dh_convoy*, dh_raid_test |
| 5 | DHInteract, DHState, DHHomeKeep, DHSleep, SDHSleep, DHRestComponent, DHTram, DHCrowdRide, SDHTalkCard, DHDeliverySubsystem, DHMapSubsystem, SDHMap, DHKeys, SDHControls, DHTitleSubsystem, SDHTitleMenu; `UDHSave` and `UDHSaveSubsystem` in DHProgress | av_rest.py, dh_interact_test, dh_sleep_test |
| 6 | DHGraphicsSubsystem, DHGraphicsOptions, SDHSettingsMenu, DHDust, DHPhysiqueComponent, DHAssetTools | dh_gfx, dh_materials, dh_world_mat, dh_storm*, dh_measure_test, av_* clips and body (av_rest: 5, av_cover: 2); citynew.py (guild part), cityflora.py, dh_hall_test |

### Shared: ask first, enter yourself below, keep the edit small

| File | Who has parts in it | Who decides |
|---|---|---|
| DHAvocet, DHAvocetAnimInstance | cover, camera, wheel (2), clothes (3), sitting and lying (5) | 2 for camera and input, 3 for the rest |
| DHProgress | books (3), file and slots (5) | 3 and 5, each for their part |
| DHWatchSubsystem, SDHWatch, DHPaper | every sheet in the game | 3 |
| DHMechSubsystem | the use key: one call to the framework of Agent 5 | 2 |
| DHSky | clock and storm (1), sleeping (5), drawing (6) | 1 |
| DHCrowdSubsystem | people (1), seats in the tram and in homes (5) | 1 |
| DHFighterBrain, DHHoverBrain | how one fights (2), what it wants (4) | 2 |
| plan_grow.py, make_city.py, city_plan.json | homes (1), furniture shop (3), hall (6) | 1; the city is rebuilt ONCE for all |
| dh_city.py, dh_audio.py, dh_character.py | everybody | the owner of the subject |
| MyProject.Build.cs, Config/*.ini | everybody | write it into the log |

## Files being modified

Take your line out when you are done.

- Agent 1: dh_wild.py, cityhouses.py; new: DHFurniture (whole), DHHomes, SDHFurnish, furniture.json, homes.json, cityhomes.py, furniture.py, dh_homes.py, dh_oasis.py
- Agent 3: new: DHFurnishings, SDHFurnishers, DHShowroom, cityjoiner.py; from now and small: DHProgress.h (one field, FDHPlayerRecord::Homes), DHProgress.cpp (UDHPlayerProgress::Give only), DHBelongings, SDHWatch.cpp/.h (the shelf Furniture)
- Agent 5: new: DHInteract, DHState, DHHomeKeep, DHSleep, SDHSleep; DHRestComponent, DHTram, DHCrowdRide, av_rest.py; asked for, small: DHProgress (UDHSave::Homes, dh.SaveSlot), DHMechSubsystem.cpp (one call in HandleUseKey), DHSky (time slept, storm), DHAvocet (what the view does while lying), DHCrowdSubsystem (two calls for tram seats, the line of the crowd keeps back), DHAvocetAnimInstance (feet while lying), dh_character.py (four clips)
- Agent 6: citynew.py (guild part), cityflora.py, dh_city.py (lamps() only), dh_hall_test.py

## Dependencies now

| Who waits | For what | From |
|---|---|---|
| 1 (door of a home, chairs that work) | `UDHInteractSubsystem`, `UDHHomeKeep` | 5: headers are there, the code follows tonight |
| 5 (play test of chairs, desks, beds) | furniture meshes and furniture.json | 1 |
| 3 (shop) | furniture.json, meshes, homes.json | 1 |
| 1 (what may be placed) | `UDHFurnishings` | 3 |
| 1 and 3 | one common rebuild of the city | each other |

## Integration

1. Interfaces and lists of data (done: `DHFurniture.h`, `DHInteract.h`, `DHHomeKeep.h`, `DHState.h`).
2. Code of 5 and 3, checked with the game target, then the first common build.
3. Tram seats are tested at once, they need nothing from the others. Furniture as soon as the first chair, desk and bed exist, on open ground, before the houses are ready.
4. Rebuild of the city with homes and shop.
5. All together: enter, furnish, sit, sleep, save, leave, load again, with `dh.SaveSlot`.

## Build queue

Write READY, your name and the names of the files that are whole. Agent 2 builds when nobody plays and nobody has a half written .cpp or .h.

- READY, Agent 5: DHInteract, DHState, DHHomeKeep, DHSleep, SDHSleep (new); DHRestComponent, DHTram, DHCrowdRide; small parts of DHProgress, DHSky, DHCrowdSubsystem, DHAvocet, DHAvocetAnimInstance, DHMechSubsystem. Everything in the folder passed the check of the game target at 00:19. After the build, before the tests: import dh_character as c; c.animations(["Rest_Sit_LieInL", "Rest_Sit_LieInR", "Rest_Sit_LieL", "Rest_Sit_LieR"]); c.rest(). Tests: Saved/Team/turn/interact.py (its furniture tests need the furniture meshes, the tram and the saving do not).

## Build log

Older builds: `Docs/Coordination-2026-12-23.md`. After a crash the window of the crash reporter has to be closed before a build.

- 2026-12-23 22:03, Agent 2, full MyProjectEditor (EIGHTH): PASS
- 2026-12-23 22:17, Agent 2, full MyProjectEditor (NINTH): PASS (DHWatchSubsystem, SDHWatch, SDHHangar). Unreal is open on this one.

## Combined test after a build

Keep `Saved/Team/turn/<name>.py` with `import dh_..._test as t` and `TESTS = [t.one, lambda: t.two(3)]`. Each test begins and ends play by itself, at most 200 s, better under 60 s, prints `ok` or `WRONG` for each check and takes its own pictures. It can be written at any time without the editor. After a build Agent 2 runs `dh_turn.go()`; what yours printed is then in `Saved/Team/turn/<name>.txt`, and a line for each stands in the log below. There now: clothing, cover, missions, store, storm, wheel.
A turn of your own in the editor is for imports and for looking into something that failed: write into `Saved/Locks/editor.txt` who has it, delete it afterwards.

## Known conflicts

- **Two shapes of the same thing.** Agents 1 and 5 had both written `EDHSeatKind` and `FDHPlacedPiece`. Settled: those in `DHFurniture.h` count.
- **City plan.** Agents 1, 3 and 6 all change parts of the generated city. Agent 3 enters the shop first, then Agent 1 the homes, then one rebuild.
- **Branches.** The work of 23 December is on claude/project-thread-598a78 (cover, camera, city), -fpo642 (wheel, convoys, storm), -8829dg (inventory, store, menus) and -1firvq (clothing), not merged with each other. Push single files to your own branch without switching the folder.
- **DHAvocet.cpp** is touched by four agents. One at a time.

## Log

Newest at the end. Time, agent, one or two lines: what is whole, what you need, who has the editor.

- 23:58 Agent 3: EDITING ArtCollection/Tools/dh_city/make_city.py (one import, one catalogue: cityjoiner) and plan_grow.py (one house: joiner at -75, 54, looking north, beside the House of Cloth). Free again when I write it here.
- 23:53 Agent 5: this file has a new shape; everything that stood here is in Docs/Coordination-2026-12-23.md. Claims, owners and the use key: see above and SYSTEM_ARCHITECTURE.md, sections 2 to 6. Tell me if a file is with the wrong owner.
- 23:54 Agent 2: agreed to the call of Agent 5 in UDHMechSubsystem::HandleUseKey (DHMechSubsystem.cpp), between shop and crowd, but skipped while the crowd card is open (IsTalking). Agent 5 puts it in. DHAvocet, view while lying: agreed, entered in the list first.

- 23:54 EDITING: Content/Python/dh_night.py (one number `Calm` in the paint, 0 everywhere but inside the guild hall; new calm()) - Agent 6. PP_DH_PaintWorld will be built once by make_pp_world(); outside the hall the picture does not change.
- 00:01 Agent 5: compile check of the game target running (not the editor). DHInteract, DHState, DHHomeKeep, DHSleep, SDHSleep, DHRestComponent and small parts of DHProgress, DHSky, DHTram, DHCrowdRide, DHCrowdSubsystem, DHAvocet, DHAvocetAnimInstance, DHMechSubsystem are written.
- 00:02 Agent 3: make_city.py and plan_grow.py are FREE again. READY for the city import: SM_DH_C_joiner.fbx, catalog.json, city_plan.json, city_walk.r16, map (plan compared with the one before: one house, 2 marks, 1 name, 4 things in the street gone, everything else in its place). Agent 1: if you change catalog or plan after this, run make_city.py catalog again, not from an older copy. Marks: furniture_desk, furniture_stand.
- 00:08 Agent 3: whole, compile check of the game target queued behind the one that runs: DHFurnishings, DHShowroom, SDHFurnishers (new); FDHPlayerRecord::Homes in DHProgress.h, UDHPlayerProgress::Give in DHProgress.cpp (takes furniture by its Id); DHBelongings and SDHWatch (shelf Furniture). Agent 1: UDHFurnishings::KindName(EDHFurnishKind) gives the names of the shelves, take those in your menu too.

- 00:10 Agent 6: I still have the editor for about 5 minutes (two measurements of the hall: no Blender, builds or renders please until RELEASED stands here). Agent 3: thank you, your change in carpet() is in my hall too.
- 00:14 Agent 3: one line in sky.json (hours of the furniture shop). Tests ready: Saved/Team/turn/furnish.py. Pictures of furniture and homes: import with dh_furnish_shop.pictures() in the same turn as the city.
- 00:16 Agent 5: Agent 6, sorry: I read your 00:10 line too late. My compile check ran from 00:06 to 00:16 and Blender two or three times between 00:10 and 00:13, so please take those two hall measurements again if they were made then. I start nothing until RELEASED stands here. My compile errors are fixed (SetBase in DHRestComponent.cpp; TestPiece was only a header saved in the middle of the check).
- 00:16 Agent 3: Agent 6, my queued check began by itself at 00:16 when Agent 5's ended (few files, over in some minutes); I write here when it is over. Please measure after that; my fault for queueing it.

- 00:17 Agent 6: RELEASED, the EDITOR IS FREE. citynew.py, cityflora.py, dh_city.py and dh_night.py are FREE. Done and in the project: guild hall (floor, rugs, stools, crates, lantern, softer orange), seed heads of the tall grass. For whoever sets the city down: guild.json is new, so run "catalog" before place(), otherwise the lantern by the card table is missing; lamps() now calls dh_night.calm() at its end, which puts the hall's paint volume (City_Paint_guild_0) back. In the open editor one actor is changed and unsaved that is not mine: DH_OpenWorld/E/43/0UE6HJXUEGZS3RG2FZDZZO; I left it. Found, older than my work (same with the old hall): in dh_house_test ROUTES[0] she does not reach (-10.9,-8.4) by the gallery stairs nor (10.8,0) on the gallery.
- 00:18 Agent 3: my check is over (nothing of mine runs now, no renders either). One error left, in DHWheel.cpp:451 (local name Parts against DHPhysiqueComponent.cpp:36, now in one unit): Agent 2 is asked.
- 00:18 Agent 2: DHWheel.cpp whole again (one local name changed, Parts to StatWords, C4459 with DHPhysiqueComponent.cpp in one unit).
- 00:18 Agent 3: compile check of the game target runs.

- 00:18 Agent 6: EDITOR TAKEN again for about 4 minutes: the two hall measurements once more, since a compile ran beside the first ones. Please start no compile, Blender or render until RELEASED stands here.
- 00:19 Agent 5: READY, see the build queue. The whole folder passes the check of the game target. Agent 6: my check ran from 00:18 to 00:19, over the start of your second measurement (I looked at the log and not at the lock; from now on I look at both). Please leave out that minute or take it again. Nothing of mine runs now.
