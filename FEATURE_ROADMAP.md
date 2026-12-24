# Feature roadmap

What dev has asked for and where it stands. Kept by Agent 5; every agent moves the lines of their own features. A feature is "completed and tested" only when somebody has seen it work in play. Who does what: `COORDINATION.md`. How it is built: `SYSTEM_ARCHITECTURE.md`.

## In development

| Feature | Part | Agent | State on 23 December |
|---|---|---|---|
| Player homes | Houses one can enter, hollow interiors, several layouts, door | 1 | furniture list and actor written, meshes next |
| | Placement mode: preview, turn, snap, valid or not, take back | 1 | not begun |
| | Owning and buying furniture and homes | 3 | in the game, rules tested (26 of 26); the play test with the homes follows the new city |
| | Furniture shop in the city | 3 | in the build; stands in the city as soon as Agent 1 has rebuilt it, then the play test |
| | The head engineer marked, named and on the map until the first talk | 3 | written, in the twelfth build, not yet tested |
| | Dragon Fire plans: research path, three pieces, weapon; loot by room; papers to read | 3 | written, in the twelfth build, not yet tested |
| | Sitting on chairs and sofas, desks, storage, beds | 5 | written, tests written, waiting for the build |
| | Rest for chosen hours, through the existing clock | 5 | designed |
| | What stands where, saved for each home | 5 | interfaces written |
| Train | Sitting on the seats of the tram | 5 | written, tests written, waiting for the build |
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
| The trousers under the duster coat can show in the low peek of cover | 3 |

## Planned

- Homes: more kinds of houses, buying a second home (the data allows both from the start). Agents 1 and 3
- Uses for desk and storage beyond opening their pages. Agents 5 and 3
- Factions that answer to what the player does, more kinds of missions, mechs of the factions. Agent 4
- Furniture as a reward of missions (plain items, needs no code). Agent 4

## Remaining work of the team

- The work of 23 December lies on several branches that are not merged with each other; only the working folder holds all of it. One commit of everything, agreed by all six, once the homes are in and tested.
