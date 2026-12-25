# Feature roadmap

What dev has asked for and where it stands. Kept by Agent 5; every agent moves the lines of their own features. A feature is "completed and tested" only when somebody has seen it work in play. Who does what: `COORDINATION.md`. How it is built: `SYSTEM_ARCHITECTURE.md`.

## Combat redesign (dev, 24 December, 22:06 and 22:08), led by Agent 2

One plan for both of dev's prompts. A phase begins when the one before it is built, tested and mended. How it is built: `SYSTEM_ARCHITECTURE.md` section 14 and 15.

| Phase | What | Who | State |
|---|---|---|---|
| 0 | Audit and plan | 2, all | written 22:15 |
| 1 | Director for blows and shots with one pressure budget; places round her, circling, feints, flanking | 4 | in the game (29, 30); counted with 8, 12, 16 |
| 1 | Stagger in steps, balance, ranks (infantry falls easily, elites hold), no endless stun, recovery after a miss | 2 | in the game (29), tested |
| 1 | Counting varied blows (no finishers yet) | 3 | in the game (29, 30), tested |
| 2 | Hands: jab, cross, hook, uppercut, elbow, knee, palm, shoulder, chosen by distance, side, movement and his state | 2 | in the game (30) |
| 2 | Lean, sidestep, wrist catch, turning a blow aside, counterpunch, shove | 2 | in the game (30); second counter in 31 |
| 2 | Grabs, throws, sweep, against a wall, on the ground, one man thrown into others | 2 | in the game (30), all seven played |
| 2 | Gunmen: taking the gun away, pushing the barrel aside, spoiling the aim | 2, 4 | in the game (30); struggle for the gun in 31 |
| 2 | Gunmen keep their guns close up: butt, shove, step back | 4, clips 2 | |
| 3 | The spear (ward staff): thrust, quick jab, sweep, shaft, parry, legs, takedown, disarm; hands when too near | 2 | nine moves and the choice of them in 31; disarm with it still to draw |
| 4 | Takedowns from the side, at a wall, crouched, with the spear, without killing, on the distracted; finishers by place | 2, stealth 5 | five new ones in 31 (sides, wall, ankles, shaft); finishers by place next |
| 5 | Hands that hold, contact, feet, physical reactions, transitions | 6, 2 | |
| 6 | Momentum opens finishers | 3, 2 | |
| 6 | Personalities, gunners' roles, precision shots with a warning, elites that defend against grabs | 4 | |
| 6 | Impact sounds by armour, camera, hit-stop, suppression, warning before a precise shot | 5 | in the game (29 to 31), tested and seen in pictures; holds, throws, walls and falls use them too; larger warning star in 32 |
| after each | 8, 12, 15 and more enemies, mixed; clipping; missions, guns, wheel, vehicles still right | 2 runs it | |

**Clips that do not exist yet** (all drawn by us in Blender, none bought or copied): elbow L/R, knee L/R, palm, shoulder, body hook, lean B/L/R, wrist catch, turning aside, counterpunch, shove and being shoved, the attackers' feint and circling steps; pairs: front throw, shoulder throw, sweep, wall slam, ground blow, gun taken away (pistol, rifle), four finishers, takedowns from the side, at a wall, crouched, spear, knock-out; spear: thrust, jab, two sweeps, shaft blow, shaft parry, leg sweep, heavy, carry, guard; gun: butt stroke, shove, holding on to the gun. About 60 single clips and 16 pairs.

## In development

| Feature | Part | Agent | State on 24 December, 01:20 |
|---|---|---|---|
| Player homes | Houses one can enter, hollow interiors, several layouts, door | 1 | furniture list and actor written, meshes next |
| | Placement mode: preview, turn, snap, valid or not, take back | 1 | not begun |
| | Owning and buying furniture and homes | 3 | in the game, tested by its rules (26 of 26); bought, put up at home, saved and loaded again (Agent 1, 24 December, 01:20) |
| | Furniture shop in the city | 3 | in the game, played twice, layout good (24 December, 13:42) |
| | The head engineer marked, named and on the map until the first talk | 3 | in the game, played (24 December, 13:17) |
| | Dragon Fire plans: research path, three pieces, weapon; loot by room; papers to read | 3 | in the game, played by its rules (24 December, 13:18); open: the chests in the real mission |
| | Map of the airship: decks in 3D, what she has seen and emptied, locks, shafts, way out | 3 | in the game, played on the flying ship through the parts of the mission (24 December, 14:42 to 14:58): rooms and goals all right |
| | Sitting on chairs and sofas, desks, storage, beds | 5 | played and passed on test furniture (24 December, 00:50); still to be played in a home |
| | Rest for chosen hours, through the existing clock | 5 | played and passed: hours, lying, getting up, refused with enemies near |
| | The city while the hours race past, as dev asked on 24 December | 5 | played and passed in the fifteenth build (13:33); four small mends wait for the sixteenth, then once more from a real bed |
| | What stands where, saved for each home | 5 | written and read back in a file of its own, passed; still to be played with a real home |
| Train | Sitting on the seats of the tram | 5 | played and passed (24 December, 13:35): a whole ride; what got her up once was very likely a key pressed by hand |
| Airship mission | Phases, facts, checkpoints, saving (`DHStory`) | 5 | played and passed aboard (24 December, 14:36): checkpoints after falls, saving and loading at the climb and in the escape |
| | Stealth: sight, hearing, light, bodies, search, zones (`DHStealth`) | 5 | played in the desert; aboard seen at the ramp, the alarm raised and still not lost (24 December, 14:23) |
| | Keeping low, taking down from behind, carrying, hiding (`DHSneakComponent`, 14 clips) | 5 | played and passed aboard (24 December, 14:57): one of the crew taken down from behind, carried off, laid down |
| | Up onto what she jumps at (`DHClimbComponent`): edges to 1.78 m above her feet at the top of the jump | 5 | played and passed (24 December, 17:52, build 19): 60 cm landed on, 110 and 150 gone over, 210 pulled up, 270 left alone; a crate aboard while the ship climbs |
| | A roll in place of the short dash (Alt) | 5 | played and passed (17:44): 3.2 m every way |
| | Sprint in the shafts, heard 5 m away | 5 | played and passed (17:45) |
| | Carrying: the body on her shoulder, and also whoever died in a fight | 5 | played and passed aboard (17:45) |
| | Picking locks (`DHLock`) | 5 | played and passed aboard (24 December, 14:25): the archive picked, shut again after a fall; theft and dawdle passed with the wider reach (14:56) |
| | Vents and ladders (`DHVents`) | 5 | played and passed aboard (24 December, 14:58): the boilers' ladder from deck to deck, the shaft from the library into the guests' room, and the shaft of the archive; the new view inside is good (fifteenth build) |
| | Plan of the ship (eight decks, 70 rooms, 12 shafts) and of the station, checked by `plan.py` | 4 | done and shown to dev, no word from dev on it yet |
| | Ship and station one can walk in, doors, lifts, vent covers (`DHShipFrame`) | 4 | in the build with plain boxes; with the finished meshes compiled, not played |
| | People aboard and at the station, rounds and duties (`DHShipCrew`, 160 and 43) | 4 | compiled, not played; twelve figures and fifteen movements drawn, not yet in the game |
| | Searchlights, cameras and their switches (`DHStationWatch`) | 4 | compiled, not played |
| | The mission from the job board to the last fight (`DHAirshipMission`) | 4 | played in one go from the station to the end (build 26, 24 December, 21:02), saving and loading in flight in it; ready for the final test by dev |
| | Shootouts: enemies with guns get behind something, look out, shoot and go back; whoever has no weapon hides (`DHFighterShoot`) | 4 | in the game and played aboard in flight (builds 21 and 22, dh_shootout_test) |
| Desert | Thickets of scrub, two or three kinds growing in clumps; green oases | 1 | in work |
| Guild hall | Orange light in the doorway, colours of the rug, wear on the floor, stools, crates and small rugs by the left tables | 6 | in work |
| Grass | Seed heads of the tall grass | 6 | in work |

## Implemented but untested

- Nothing outside the table above.

## Completed and tested

| Feature | Agent now |
|---|---|
| Title screen, controls menu, saved game with three separate progressions (player, mechs, world) | 5, 3 |
| Avocet: walking, running, jumping, sitting in the city, faces, modular clothing with 27 garments, colours, outfits | 3 |
| Swords, firearms, lock, melee, Dragon's Fire, cover, fight camera with several enemies, weapon wheel | 2 |
| Mechs, tanks and speeders; only the speeder is ridden in the city | 2 |
| Factions, camps, raiders, gangs, army, convoys that can be seen from far away, missions of the guild | 4 |
| City with districts, tram, people with hours and talk, shops | 1 |
| Day and night with opening hours, rare sandstorms seen coming from far away | 1, 6 |
| Inventory, House of Cloth, watch pages, hangar for machines and research | 3 |
| Graphics presets, ray tracing, painted look, desert plants | 6 |

dev has not yet said anything about: cover, fight camera, the city rule for vehicles, the new weapon wheel, how often raiders come.

## Known bugs

| Bug | Agent |
|---|---|
| A house on a ledge can fail as cover when its wall stands too far back | 2 |
| The camera can end inside a speeder that stops right beside her | 2 |
| Switching to Maximum during play is slow for 4 to 30 seconds (8 GB card) | 6 |
| Low land can hide the foot of a far dust trail | 6 |
| Kneeling behind low cover, a heel can still show a little through the back of the long coats | 3 |

## Planned

- Homes: more kinds of houses, buying a second home (the data allows both from the start). Agents 1 and 3
- Uses for desk and storage beyond opening their pages. Agents 5 and 3
- Factions that answer to what the player does, more kinds of missions, mechs of the factions. Agent 4
- Furniture as a reward of missions (plain items, needs no code). Agent 4

## Remaining work of the team

- The work of 23 December lies on several branches that are not merged with each other; only the working folder holds all of it. One commit of everything, agreed by all six, once the homes are in and tested.
