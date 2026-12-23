"""The camera of a fight against several, measured ten times a second (ADHAvocet::Watchful and the arm in its Tick).

    import dh_fight_view_test as v, dh_chain
    dh_chain.go([lambda: v.fight(3), lambda: v.fight(5), lambda: v.fight(3, lock=False), lambda: v.fight(3, walled=True)])

Of every fight it says: how much of the time the one she fights is in the picture and not behind her own back, how many of those within
five metres are, how often the view changed shoulders, and the fastest the view moved."""
import math
import unreal
import dh_play as p
import dh_watch_test as w
import dh_fight_test as f
import dh_cover_test as c
from dh_storm_test import say

D = {}


def locked():
    l = p.me().get_component_by_class(unreal.DHLockOnComponent)
    return l.get_target()


def sample():
    m = p.me()
    cam = unreal.GameplayStatics.get_player_camera_manager(p.world(), 0)
    at, rot = cam.get_camera_location(), cam.get_camera_rotation()
    wide = math.tan(math.radians(cam.get_fov_angle()) / 2)
    vp = p.pc().get_viewport_size()
    tall = wide * vp[1] / max(vp[0], 1)

    def seen(v):
        """where on the picture (-1 to 1 each way) and how far off"""
        d = unreal.MathLibrary.less_less_vector_rotator(v - at, rot)
        return (d.y / d.x / wide, d.z / d.x / tall, d.x) if d.x > 10 else (9., 9., d.x)
    me = seen(m.get_actor_location())
    foes = [a for a in f.foes() if a.get_distance_to(m) < 500]
    if not foes:
        return
    near = locked() if locked() in foes else min(foes, key=lambda a: a.get_distance_to(m))
    pawns = unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.Pawn)
    good = 0
    for a in foes:
        x, y, far = seen(a.get_actor_location() + unreal.Vector(0, 0, 35))
        inside = abs(x) < .96 and abs(y) < .98
        hers = far > me[2] and abs(x - me[0]) < 21. / max(me[2], 30.) / wide                      # her back covers it
        wall = inside and unreal.SystemLibrary.line_trace_single(p.world(), at, a.get_actor_location() + unreal.Vector(0, 0, 50), unreal.TraceTypeQuery.ECC_VISIBILITY, False, pawns, unreal.DrawDebugTrace.NONE, True)
        ok = inside and not hers and not wall
        good += ok
        if a == near:
            k = 'ok' if ok else 'out' if not inside else 'behind her' if hers else 'wall'
            D['near'][k] = D['near'].get(k, 0) + 1
    D['all'].append(good / len(foes))
    D['n'].append(len(foes))
    s = float(m.report_view().split('shoulder ')[1].split()[0])
    if D['side'] and s * D['side'] < 0:
        D['swaps'] += 1
    D['side'] = s or D['side']
    D['close'] = min(D['close'], unreal.Vector.distance(at, m.get_actor_location()))
    t = p.R['t']
    if D['last'] and t - D['last'][0] < .4:
        rel = (at - m.get_actor_location()) - D['last'][1]
        D['speed'] = max(D['speed'], rel.length() / max(t - D['last'][0], .02))
    D['last'] = (t, at - m.get_actor_location())


def begin():
    D.clear()
    D.update(near={}, all=[], n=[], side=0, swaps=0, speed=0., last=None, close=9999.)


def tell(what):
    def g():
        t = sum(D['near'].values()) or 1
        say('%s: the one she fights: %s | of all within 5 m seen %.0f%% (on average %.1f there) | shoulder changed %d times | nearest view %.0f cm | fastest %.0f cm/s' % (
            what, ', '.join('%s %.0f%%' % (k, 100. * v / t) for k, v in sorted(D['near'].items(), key=lambda i: -i[1])), 100. * sum(D['all']) / max(len(D['all']), 1), sum(D['n']) / max(len(D['n']), 1), D['swaps'], D['close'], D['speed']))
    return g


def fight(n=3, lock=True, walled=False, secs=14., spread=50., name=None):
    name = name or 'fv%d%s%s' % (n, '' if lock else 'u', 'w' if walled else '')
    s = [(2.0, c.clear), (2.6, f.stage(n, 300)), (2.9, f.place(300, spread)), (3.0, lambda: p.me().get_component_by_class(unreal.DHVitalsComponent).set_editor_property('health', 100000.)), (3.05, lambda: p.bench().set_enemy_health(4000.))]
    if walled:
        s += [(2.7, lambda: c.wall(0, 0, 130, 900, 300, 30, 90)), (2.75, lambda: c.wall(1, -190, 0, 500, 300))]            # a wall at her right and one behind her
    if lock:
        s += [(3.3, p.key('T'))]
    s += [(3.6, lambda: p.bench().set_ai(True)), (4.4, begin)]
    t = 4.5
    s += [(t + i * .1, sample) for i in range(int(secs * 10))]
    s += [(t + .3 + i * .45, p.key('LeftMouseButton', .08)) for i in range(int(secs / .45) - 1)]
    s += [(t + 1. + i * 2.4, p.key('ADSW'[i % 4], .8)) for i in range(int(secs / 2.4))]
    s += [(t + .8 + i * secs / 6., p.shot('%s_%d' % (name, i))) for i in range(6)]
    w.go(s + [(t + secs, tell('%d %s%s' % (n, 'locked' if lock else 'free', ', walls' if walled else ''))), (t + secs + .1, c.clear), (t + secs + .2, lambda: say('over'))])


def machine(name='fvm'):
    """A speeder put down right behind her, on either side and square across: nothing of it may stand between the view and her."""
    ways = [(-230, 0, 90), (-200, 120, 0), (-200, -120, 0), (-330, 60, 40)]
    K = {}

    def put():
        K['v'] = p.bench().spawn_vehicle(1)
        say('machine %s' % (K['v'] and K['v'].get_name()))

    def stand(x, y, yaw):
        def g():
            f.put(p.me(), 0, 0, 0)
            p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=0))
            at = p.me().get_actor_location() + unreal.Vector(x, y, 60)
            K['v'].set_actor_location_and_rotation(at, unreal.Rotator(roll=0, pitch=0, yaw=yaw), False, True)
        return g

    def look(i):
        def g():
            m = p.me()
            cam = unreal.GameplayStatics.get_player_camera_manager(p.world(), 0).get_camera_location()
            h = unreal.SystemLibrary.line_trace_single_for_objects(p.world(), cam, m.get_actor_location() + unreal.Vector(0, 0, 40), [unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY5], False, [m], unreal.DrawDebugTrace.NONE, True)
            say('%s machine %d at %s: view %.0f cm from her, machine %.0f cm from her' % ('ok    ' if not h else 'WRONG ', i, ways[i], unreal.Vector.distance(cam, m.get_actor_location()), K['v'].get_distance_to(m)))
        return g
    s = [(2.0, c.clear), (2.2, lambda: p.bench().set_ai(False)), (2.4, put)]
    for i, a in enumerate(ways):
        t = 3.5 + i * 2.6
        s += [(t, stand(*a)), (t + 1.9, look(i)), (t + 1.95, p.shot('%s_%d' % (name, i)))]
    w.go(s + [(14.6, c.clear), (14.8, lambda: say('over'))])
