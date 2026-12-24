# Agent 5: dev's list of 24 December, 15:27. State when dev paused at 15:30

Nothing of this is in Source. Nothing is compiled, nothing is played.

## Carrying (picture 7)
- CAUSE FOUND: UDHSneakComponent::OnShoulder adds GetSimpleCollisionHalfHeight(). ACharacter returns 0 for it once Hold() has turned his collision
  off, so he hangs 87 cm too low, on the ground as well as on the ship (seen in take_e/f/g of 12:32 and ab_take_c/d of 14:56).
- DHSneakComponent.h/.cpp here: capsule height instead; CanBeCarried() in place of IsSubdued() && !IsHeld(); EDHSneak::Work, Work(), Working()
  for Agent 3's crates, by their own words (message of 15:30). THIS IS THE FORM THAT COUNTS, not Kneel(At, Show, bLoop) from my log line of 15:30.
- STILL MISSING, so it does not compile: ADHFighter::CanBeCarried(): subdued and not held, or killed in a fight and Physique->IsSettled(). Such a
  dead one must first become subdued and killed: ticks of brain, combat, fight, gun and physique off, SetLifeSpan(0). DHFighter is shared: Agent 2.
- Afterwards look whether HaulAt (12, 16, 46) really puts his hips on her shoulder.

## Ragdolls on the flying ship
- NOT FOUND YET. ADHAirship::Place carries loose limbs by hand in every step, UDHPhysiqueComponent takes the ride off their speeds. Measure first:
  Saved/Team/turn/limp.py (dh_sneak_aboard_test.limp, 45 s, runs in the build of 14:38): limbs of two dead in the ship's measures, while it flies.
  Written, never run.

## Roll in place of the ALT dash
- UDHFightComponent::Dodge starts Dodge_F/B/L/R, drawn by dodge() in av_fight.py (0.58 s, 1.45 m, safe 0.04 to 0.36, free 0.44). The clip says how
  far the body travels. Plan: a new clip Roll, one for all ways, the body turned to where she goes.
## Sprint in the vents
- UDHVentSubsystem::Crawl: Want = Crawls or Backs, times 0.5 with Walk held. Plan: faster with EDHAct::Sprint forwards, Pace interpolation and
  FDHNoise to match (louder), SneakComponent plays Crawl at ShaftSpeed / 80.
## Climb
- Nothing exists yet. Plan: own component, only when a jump meets an edge she can stand on; relies on Agent 1's true collision of the crates.
## Checkpoints on the climb and mercy after a fall
- ../after_fall, whole, not in Source, not compiled. Compare with ../after_fall/base first.
