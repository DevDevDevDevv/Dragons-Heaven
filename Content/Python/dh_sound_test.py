"""What the game really plays: Unreal writes its own output (after rooms, walls and the compressor) into wav files, ArtCollection/Tools/snd_heard.py measures them.

    import dh_sound_test as t
    t.guns()      # in the desert: pistol, dust gun and repeater, then her Castellan: jump, jets, its guns
    t.ride()      # her speeder: start, slow, full, boost
    t.lift()      # in the hold when the ship casts off
Recordings: Saved/BouncedWavFiles/sound/*.wav. The sound of the editor window must not be muted while it is in the background, so that is switched off for the test and put back."""
import unreal
import dh_play as p
import dh_airship_test as a
from dh_watch_test import say, go
from dh_interact_test import check

OUT = 'sound'                                                        # a folder in Saved/BouncedWavFiles, the recorder takes no other
A = unreal.AudioMixerLibrary if hasattr(unreal, 'AudioMixerLibrary') else unreal.AudioMixerBlueprintLibrary


def ears(on):
    p.cmd('au.DisableAppVolume %d' % on)                            # no matter which window is in front


def tape(name, secs, music=0):
    """two steps: begin, and secs later write it down"""
    def on():
        ears(1)
        p.cmd('dh.Music %d' % music)      # her own songs would lie over what is measured; it goes back when play ends
        A.start_recording_output(p.world(), secs + 1.0)
    return lambda t: [(t, on), (t + secs, lambda: A.stop_recording_output(p.world(), unreal.AudioRecordingExportType.WAV_FILE, name, OUT)), (t + secs + .1, heard(name))]


def heard(name):
    return lambda: say('%s: %s' % (name, p.sub(unreal.DHSoundSubsystem).report()))


def fired(*names):
    def f():
        r = p.sub(unreal.DHSoundSubsystem).report()
        for n in names:
            check(n + ' ' in r, 'heard: ' + n)
    return f


def guns():
    import dh_wheel_test as wh
    s = [(2.0, wh.give()), (3.0, p.look(pitch=-9))]
    t = 3.4
    # the wheel, one notch each: pistol, repeater, dust gun
    for slug, turn in (('pistol', ('Down',)), ('repeater', ('Down',)), ('dust', ('Down',))):
        s += [(t + .25 * i - .25, p.key('MouseScroll' + d)) for i, d in enumerate(turn)] + [(t + .4, p.key('MiddleMouseButton')), (t + 1.6, p.key('RightMouseButton', 3.4))] + tape('gun_' + slug, 3.2)(t + 1.8)
        s += [(t + 2.2 + .5 * i, p.key('LeftMouseButton', .3)) for i in range(5)] + [(t + 4.6, lambda: say(wh.wh().report()))]
        t += 5.6
    s += [(t, p.board(4))] + tape('mech_jets', 6.0)(t + 3.0) + [(t + 3.6, p.key('SpaceBar', 2.6)), (t + 7.0, p.key('W+LeftShift', 1.4))]
    s += tape('mech_guns', 5.0)(t + 10.0) + [(t + 10.6, p.key('LeftMouseButton', 1.6)), (t + 12.8, p.key('RightMouseButton', .4)), (t + 13.8, p.key('E', .2))]
    go(s + [(t + 16, fired('FootPistol', 'FootRepeater', 'FootGun', 'ShotSand', 'LoopThrust')), (t + 16.2, lambda: say('over'))])
guns.long = 120


def ride():
    import dh_stage3_test as s3
    import dh_watch_test as w
    mine = lambda: s3.car('speeder')

    def ask():
        m = w.books()[1]
        if not m.owns('Whimbrel'):
            m.acquire('Whimbrel')
        say('called: %s' % (p.sub(unreal.DHDeliverySubsystem).call('Whimbrel'),))

    def near():
        c = mine()
        o, e = c.get_actor_bounds(True)
        p.me().set_actor_location(c.get_actor_location() + c.get_actor_right_vector() * (e.y + 120) + unreal.Vector(0, 0, 150), False, True)
    go([(2.4, ask), (20, near), (21, p.look_at(mine))] + tape('ride_start', 4.0)(21.2) + [(21.6, p.key('F'))] + tape('ride_go', 8.0)(25.6) + [(26.0, p.key('W', 7.4)), (29.6, p.key('LeftShift', 2.4)), (32.0, p.note('riding')),
        (34.4, fired('SkimStart', 'SkimBurst')), (34.6, lambda: say('over'))])
ride.long = 90


def lift():
    go([(2.4, a.at('Infiltrate')), (2.8, a.safe()), (5.4, a.put('hold.start')), (7.0, a.st('Stowed'))] + [q for i in range(3) for q in tape('lift_%d' % i, 9.6)(9.0 + 10 * i)] + [(39.2, fired('ShipLiftIn')), (39.4, lambda: check(a.ship().is_flying(), 'under way: ' + a.am().report())), (39.6, lambda: say('over'))])
lift.long = 120


def melee():
    """she sits in the Tollkeeper and boxes a Castellan (dh_duel_test.hers), recorded: blows, the great blow, the guard, then the clash"""
    import dh_duel_test as d
    first = d.w.go

    def also(steps, *more, **kw):
        return first(sorted(steps + tape('melee_blows', 9.5)(9.0) + tape('melee_clash', 10.0)(22.0) + [(33.9, fired('FistHit', 'MechCharge', 'ClashHit', 'ClashStrain'))], key=lambda q: q[0]), *more, **kw)
    d.w.go = also
    try:
        d.hers('Tollkeeper', 'Castellan')
    finally:
        d.w.go = first
melee.long = 90
