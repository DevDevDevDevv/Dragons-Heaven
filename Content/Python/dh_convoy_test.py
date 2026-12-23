"""Bands on speeders and the dust behind them, seen in the game (DHConvoys, DHDust).

    import dh_convoy_test as c, dh_chain
    dh_chain.go([lambda: c.far('cv', 1600), lambda: c.near()])

far(name, away)    one band crosses the view so many metres off: pictures <name>_0.. every few seconds, and how fast the game runs
near()             a band comes up to the player: the drawn machines become real ones, look about and ride on
fight()            the same, and she shoots at them
alone(seconds)     nobody is called: says who rides where"""
import unreal
import dh_play as p
import dh_watch_test as w
import dh_sky_test as t
import dh_gfx_test as g
from dh_storm_test import say, fps


def bands():
    return p.sub(unreal.DHConvoySubsystem)


def dust():
    return p.sub(unreal.DHDustSubsystem)


def report(what=''):
    return lambda: say('%s bands: %s dust: %s' % (what, bands().report(), dust().report()))


# a dune with two thirds of the land round it in sight, the city in the back
t.SPOTS['dune'] = ((46000, 28000), (180, 2), 400)
ID = [0]


def call(away, machines, faction='Raiders'):
    def f():
        bands().set_editor_property('bQuiet', True)
        bands().clear()
        ID[0] = bands().call(faction, away, machines)
    return f


def watch(up=0., off=13.):
    """she looks a little to the side of where they are, or she would stand before them herself"""
    def f():
        import math
        at, me = bands().where_is(ID[0]), p.me().get_actor_location()
        if at.x or at.y:
            g.turn((math.degrees(math.atan2(at.y - me.y, at.x - me.x)) - off, up))()
    return f


def far(name='cv', away=1600, machines=5, hour=10, preset=None, spot='dune', look=200, faction='Raiders', times=(4, 12, 22, 34), up=2.):
    s = [(0.3, g._keep), (0.4, lambda: p.cmd('dh.DaySpeed 0')), (0.45, lambda: p.cmd('dh.Hour %s' % hour))]
    if preset is not None:
        s.append((0.5, lambda: g.g_preset(preset)))
    s += [(1, t.stand(spot)), (2.5, t.stand(spot)), (2.6, g.turn((look, up))), (3, call(away, machines, faction))]
    for i, k in enumerate(times):
        s += [(3 + k - .8, watch(up)), (3 + k, fps('%s %d' % (name, i))), (3 + k + .05, report(name)), (3 + k + .1, p.shot('%s_%d' % (name, i)))]
    k = 3 + times[-1] + .6
    w.go(s + [(k, lambda: bands().clear()), (k + .1, g._back), (k + .5, lambda: say('CONVOY OVER'))])


def near(name='cn', away=520, machines=4, hour=10, preset=None, spot='dune', look=200, seconds=30, every=4, up=0., then=()):
    s = [(0.3, g._keep), (0.4, lambda: p.cmd('dh.DaySpeed 0')), (0.45, lambda: p.cmd('dh.Hour %s' % hour))]
    if preset is not None:
        s.append((0.5, lambda: g.g_preset(preset)))
    s += [(1, t.stand(spot)), (2.5, t.stand(spot)), (2.6, g.turn((look, up))), (3, call(away, machines))]
    for i in range(int(seconds / every)):
        k = 3 + every * (i + 1)
        s += [(k - .4, watch(up)), (k, fps('%s %d' % (name, i))), (k + .05, report(name)), (k + .1, p.shot('%s_%d' % (name, i)))]
    s += [(3 + a, f) for a, f in then]
    k = 3 + seconds + .6
    w.go(sorted(s, key=lambda a: a[0]) + [(k, lambda: bands().clear()), (k + .1, g._back), (k + .5, lambda: say('CONVOY OVER'))])


def alone(seconds=50, spot='dune'):
    w.go([(1, t.stand(spot)), (2.5, t.stand(spot))] + [(k, report('%d s' % k)) for k in range(8, seconds, 7)] + [(seconds, lambda: say('CONVOY OVER'))])


def hurt():
    """one of the real ones is hit by her: all of them turn on her"""
    for v in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHSpeeder):
        if v.get_distance_to(p.me()) < 60000 and v.get_controller() is None:
            say('hit %s' % v.get_name())
            return unreal.GameplayStatics.apply_damage(v, 60, p.pc(), p.me(), None)


def fight(name='cf', **k):
    near(name, 330, 4, seconds=40, every=5, then=((17, hurt),), **k)


def eye(up=0., on=1.0, name=None):
    """a camera on the line from her to the band, so far along it (0 her place, 1 the band) and so many metres above the ground; she herself is out of the picture"""
    def f():
        at, me = bands().where_is(ID[0]), p.me().get_actor_location()
        c = unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.CameraActor)[0]
        c.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        x, y = me.x + (at.x - me.x) * on, me.y + (at.y - me.y) * on
        z = (me.z if on == 0 else at.z) + up * 100. + 170.
        c.set_actor_location(unreal.Vector(x, y, z), False, True)
        r = unreal.MathLibrary.find_look_at_rotation(unreal.Vector(x, y, z), at)
        c.set_actor_rotation(unreal.Rotator(roll=0, pitch=r.pitch + 4., yaw=r.yaw - 12.), True)
        c.camera_component.set_editor_property('constrain_aspect_ratio', False)
        c.camera_component.set_editor_property('field_of_view', 70)
        p.pc().set_view_target_with_blend(c)
    return f


def why(name='cy', away=1650, machines=6, hour=10, spot='dune', look=200, after=26):
    """one far trail seen from her own eyes, from 60 and 250 m above her, and from half way and close by: is it hidden, pale or not there?"""
    s = [(0.3, g._keep), (0.4, lambda: p.cmd('dh.DaySpeed 0')), (0.45, lambda: p.cmd('dh.Hour %s' % hour)), (1, t.stand(spot)), (2.5, t.stand(spot)), (2.6, g.turn((look, 2.))), (3, call(away, machines))]
    k = 3 + after
    for i, (up, on) in enumerate(((0, 0), (60, 0), (250, 0), (20, .5), (20, .8))):
        s += [(k, eye(up, on)), (k + 1.2, report('up %d on %.1f' % (up, on))), (k + 1.25, p.shot('%s_%d' % (name, i)))]
        k += 1.8
    w.go(s + [(k, lambda: bands().clear()), (k + .1, g._back), (k + .5, lambda: say('CONVOY OVER'))])


def machines(what=''):
    """each real one of the band: how far off, how fast, how much is left of it; and she herself"""
    def f():
        me = p.me()
        for v in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHSpeeder):
            say('  %s %s %.0f m %.0f m/s health %.0f' % (what, v.get_name()[-8:], v.get_distance_to(me) / 100, v.get_velocity().length() / 100, v.health.health))
        say('  %s she: health %.0f' % (what, me.get_component_by_class(unreal.DHVitalsComponent).health))
    return f


def clash(name='ck', away=130, seconds=36):
    """a band rides by within sight; at 9 s one is hit, then they are to come and shoot. She takes no lasting harm: this is no saved game"""
    near(name, away, 4, seconds=seconds, every=4, then=tuple([(9, hurt)] + [(a, machines('%d s' % a)) for a in range(6, seconds, 5)]))


def struck(name='cs', away=340, seconds=52):
    """a band rides by out of its own sight; one is hit from here: they are to come all the way and shoot"""
    near(name, away, 4, seconds=seconds, every=6, then=tuple([(12, hurt)] + [(a, machines('%d s' % a)) for a in range(11, seconds, 5)]))


def quick(seconds=34):
    """for the combined run after a build: a band rides by, one is struck from afar, all come and strike back"""
    told = lambda ok, what: say('%s %s' % ('ok    ' if ok else 'WRONG ', what))
    Z = dict(near=1e9, low=1e9, clouds=0, fights=False)
    life = lambda: p.me().get_component_by_class(unreal.DHVitalsComponent).health

    def look():
        real = [v.get_distance_to(p.me()) / 100 for v in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHSpeeder)]
        Z['near'], Z['low'] = min([Z['near']] + real), min(Z['low'], life())
        Z['fights'] |= ' fights ' in bands().report()
        Z['clouds'] = max(Z['clouds'], int(dust().report().split()[0]))
    near('cq', 340, 4, seconds=seconds, every=8, then=tuple([(12, hurt)] + [(4 + .5 * i, look) for i in range(int((seconds - 5) * 2))] + [
        (seconds - .4, lambda: told(Z['clouds'] > 20, 'their dust: %d clouds' % Z['clouds'])), (seconds - .3, lambda: told(Z['fights'], 'struck, they turn on her')),
        (seconds - .2, lambda: told(Z['near'] < 60, 'they come up to her: %.0f m' % Z['near'])), (seconds - .1, lambda: told(Z['low'] < 99, 'and hurt her: health down to %.0f' % Z['low']))]))
