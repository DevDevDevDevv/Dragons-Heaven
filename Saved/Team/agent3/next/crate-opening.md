---
name: crate-opening
description: Opening tool crates with an animation and showing what is inside; dev's wish of 2026-12-24, designed, paused before any code was written
metadata:
  type: project
---

dev, 2026-12-24 20:27Z: "add animations for opening tool crates, and a better animation to show what's inside of it." Paused by dev at 20:30Z ("Pause and save all progress"); go on only when dev says so. At the pause: plan only, no code, art or import.

**Found:** all 92 chests aboard are the same prop 'chest' (0.6 deep, 1.0 wide, 0.7 m high) and are baked into the room meshes (dh_ship/inside.py room(), drawn by chest() in inside_things.py), so no lid can move. Middle of the box = place of the chest in airship.json + 0.95 m in the direction of its yaw; the box's +x looks at her. The 12 places at the station (search_yard in plan_tale.py) are other furniture without a box.

**Plan:**
- Rooms without the prop 'chest' (one line in inside.py, asked of Agent 1, no answer yet). Box and lid as own meshes in three colours, own script; both must reach the game together, otherwise chests stand twice or not at all.
- In the game: instanced meshes for boxes and lids attached to the ship; the lid of one instance is turned about its back edge, and stays open once the chest is empty.
- Clips by a new av_open.py: Open (kneels, latches, pushes the lid, reaches in) and Search (standing, for the station). Played through UDHSneakComponent::Kneel(At, clip name, bLoop false) and Worked(), which Agent 5 puts into DHSneakComponent (agreed; do not edit that file). She stands about 0.80 m from the middle of the box.
- Small models of the ten items lie in the box, weapons use their own mesh; they rise one after another with name and number, then go into her bag. A movement key takes all at once; a blow ends it and nothing is lost, since things are only given at the moment of taking. What does not fit sinks back.
- DHLoot::Open is split into looking (what lies there) and taking.

**Why:** dev wants looks before words. **How to apply:** see [[testing-scope]], [[airship-inside]], [[imperial-airship]]; one short test with dh_loot_test.
