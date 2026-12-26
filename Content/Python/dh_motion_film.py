"""Films of the machines in motion, for dev.
    import dh_motion_film as f; f.film('courser')   every picture one thirtieth of a second apart, however long each takes to write
                                f.sound('courser')  the same course in real time, only its sound (her own songs are off)
Pictures Saved/Screenshots/WindowsEditor/film_<name>_*.png, sound Saved/BouncedWavFiles/sound/film_<name>.wav; ArtCollection/Tools/mf_film.py makes the mp4."""
import glob
import os
import time
import unreal
import dh_play as p
import dh_duel_test as d
import dh_sound_test as snd
import dh_clash_film as cf
from dh_watch_test import go

FPS = cf.FPS
OPEN = (0, -40000)
SIDE = dict(yaw=88, dist=2900, high=90, up=-70, fov=42)
# who, where, which way, how long, keys (what, from, how long), looks (from when, None: her own camera, else a view from outside)
C = {
    'courser': dict(kind=1, at=OPEN, long=13.0, keys=[('W', .6, 1.2), ('W+LeftShift', 1.9, 3.0), ('W', 5.0, 1.5), ('W+LeftShift', 6.6, 2.4), ('A+LeftShift', 9.1, 1.0), ('W+LeftShift', 10.2, 1.0)], looks=[(0, None)]),
    'castellan': dict(kind=4, at=OPEN, long=12.5, keys=[('W', .6, 1.3), ('W+LeftShift', 2.0, 3.0), ('W+LeftShift', 6.6, 2.2), ('D+LeftShift', 8.9, .9), ('W+LeftShift', 9.9, .8)], looks=[(0, None)]),
    'weight': dict(kind=4, at=OPEN, long=10.5, keys=[('W', .5, 1.6), ('W+LeftShift', 3.2, 1.9), ('SpaceBar', 7.4, .5)], looks=[(0, SIDE)]),
    'heavy': dict(kind=0, at=OPEN, long=8.5, keys=[('W', .5, 2.0), ('W+LeftShift', 4.0, 2.2)], looks=[(0, dict(SIDE, dist=3100))]),
    'speeder': dict(kind='car', at=OPEN, long=14.0, keys=[('W', .8, 2.6), ('W+LeftShift', 3.5, 2.6), ('W+D', 6.2, 1.3), ('W+A', 7.6, 1.5), ('W+LeftShift', 9.2, 1.6), ('SpaceBar+D', 10.9, 1.6)], looks=[(0, None)]),
    'city': dict(kind='car', at=(90500, 3000), long=12.0, keys=[('W', .8, 4.0), ('W+LeftShift', 4.9, 3.4), ('SpaceBar', 8.4, 2.0)], looks=[(0, None)]),
}
# Avocet on foot: 'eye' is a view from outside that keeps its direction in the world while she turns
NEAR = dict(way=90, dist=560, high=55, up=-8, fov=46)
C['foot'] = dict(kind='foot', at=OPEN, long=15.0, keys=[('W+LeftControl', .4, 1.1), ('W', 1.6, 1.5), ('SpaceBar', 3.9, .1), ('W', 5.2, 1.0), ('S', 6.3, 1.0), ('W+LeftShift', 8.0, 1.5), ('SpaceBar+W+LeftShift', 9.6, .1), ('W+LeftShift', 9.8, 1.5), ('D', 12.1, .7), ('A', 12.9, .7)], looks=[(0, dict(NEAR))])
# out of the player's own camera; men: when, how many, how far ahead of her
C['footown'] = dict(kind='foot', at=OPEN, long=19.5, looks=[(0, None)],
                    keys=[('W+LeftControl', .3, 1.0), ('W', 1.5, 1.4), ('SpaceBar', 3.6, .1), ('W', 4.8, .9), ('W+SpaceBar', 5.75, .1), ('W', 5.9, .8), ('S', 6.8, .8), ('W', 7.7, .8), ('W+LeftShift', 8.6, 1.0), ('W+D+LeftShift', 9.7, .9), ('W+A+LeftShift', 10.7, .9),
                          ('W+LeftShift+SpaceBar', 11.7, .1), ('W+LeftShift', 11.9, 1.0), ('W+LeftShift', 14.6, 2.6)],
                    lifts=[(13.4, 160), (15.6, 330), (17.7, 650)])
C['footfight'] = dict(kind='foot', at=OPEN, long=12.5, looks=[(0, None)], men=(.2, 2, 780),
                      keys=[('W', .5, .5), ('W+LeftShift', 1.1, .75), ('LeftMouseButton', 1.95, .1), ('LeftMouseButton', 2.5, .1), ('LeftMouseButton', 3.05, .1), ('LeftMouseButton', 3.6, .1), ('S+LeftAlt', 4.5, .12), ('W', 5.4, .4), ('LeftMouseButton', 5.9, .1), ('LeftMouseButton', 6.45, .1), ('LeftMouseButton', 7.0, .1),
                            ('S', 8.1, .3), ('W', 8.5, .3), ('S', 8.9, .3), ('W', 9.3, .3), ('S+LeftShift', 10.0, 1.4), ('S+LeftShift+SpaceBar', 11.5, .1)])
# the same view with a wall 260 cm behind her: it may not go through it when she dodges towards it
C['footwall'] = dict(kind='foot', at=OPEN, long=5.0, looks=[(0, None)], men=(.2, 2, 230), wall=260,
                     keys=[('LeftMouseButton', .8, .1), ('S+LeftAlt', 1.8, .12), ('W', 2.9, .3), ('S+LeftAlt', 3.6, .12)])
C['footfall'] = dict(kind='foot', at=OPEN, long=9.0, keys=[('W', 4.4, 1.9)], lifts=[(.4, 150), (1.9, 330), (6.7, 700), (5.0, 330)], looks=[(0, dict(NEAR, dist=640))])
F = {}


def _wall(at, yaw):
    """a wall 1 m thick, 16 m wide and 5 m high, only for this run"""
    w = p.world()
    was = set(unreal.GameplayStatics.get_all_actors_of_class(w, unreal.StaticMeshActor))
    p.cmd('summon /Script/Engine.StaticMeshActor')
    o = next(q for q in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.StaticMeshActor) if q not in was)
    c = o.static_mesh_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_static_mesh(unreal.load_asset('/Engine/BasicShapes/Cube'))
    c.set_collision_profile_name('BlockAll')
    o.set_actor_scale3d(unreal.Vector(1, 16, 5))
    o.set_actor_location_and_rotation(at, unreal.Rotator(roll=0, pitch=0, yaw=yaw), False, True)


def _stand(how):
    """a view from outside that goes along with her and does not turn with her"""
    def f(first=False):
        q = dict(how)
        way = q.pop('way')
        p.view(yaw=way - p.me().get_actor_rotation().yaw, **q)(first)
        p.R['follow'] = f
    return f


def _course(k, pictures):
    c = C[k]
    F.update(n=0, on=False, next=0, looks=list(c['looks']), n0=0, late=0., v=None)
    car, foot = c['kind'] == 'car', c['kind'] == 'foot'
    F['lifts'] = sorted(c.get('lifts', []))
    F['men'] = c.get('men')

    def now():
        return unreal.GameplayStatics.get_time_seconds(p.world())

    def seat(up=30):
        a = p.me()
        q = getattr(a, 'capsule_component', None)
        x, y = c['at']
        a.set_actor_location(unreal.Vector(x, y, d.ground(x, y) + (q.get_scaled_capsule_half_height() if q else 100) + up), False, True)
        a.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=c.get('yaw', 0)), True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-5, yaw=c.get('yaw', 0)))

    def bring():
        p.bench().set_ai(False)
        F['v'] = p.bench().spawn_vehicle(1)
        F['v'].board(p.pc())

    def begin():
        F.update(on=True, t0=now(), wall=time.time())

    def tick(dt):
        if not p.world():
            unreal.unregister_slate_post_tick_callback(F.pop('tick'))
            return
        if not F['on']:
            return
        t = now() - F['t0']
        if t >= c['long']:
            return
        if F['looks'] and t >= F['looks'][0][0]:
            how = F['looks'].pop(0)[1]
            if how:
                _stand(how)(True) if 'way' in how else p.view(**how)(True)
        if F['lifts'] and t >= F['lifts'][0][0]:
            a, up = p.me(), F['lifts'].pop(0)[1]
            at = a.get_actor_location()
            a.set_actor_location(unreal.Vector(at.x, at.y, d.ground(at.x, at.y) + 90 + up), False, True)
        if F['men'] and t >= F['men'][0]:
            _, n, far = F['men']
            F['men'] = None
            a, b = p.me(), p.bench()
            at, w = a.get_actor_location(), a.get_actor_forward_vector()
            b.set_ai(False)
            b.spawn(0, n)
            # the bench may bring more than were asked for: the nearest stay, the others are set far away
            new = sorted(unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHFighter), key=lambda q: (q.get_actor_location() - at).length())
            for q in new[n:]:
                q.set_actor_location(unreal.Vector(at.x - w.x * 9000, at.y - w.y * 9000, at.z), False, True)
            if c.get('wall'):
                w2 = unreal.Vector(at.x - w.x * (c['wall'] + 50), at.y - w.y * (c['wall'] + 50), at.z + 100)
                _wall(w2, a.get_actor_rotation().yaw)
            for i, q in enumerate(new[:n]):
                x, y = at.x + w.x * (far + 70 * i) - w.y * (i * 150), at.y + w.y * (far + 70 * i) + w.x * (i * 150)
                q.set_actor_location(unreal.Vector(x, y, d.ground(x, y) + 92), False, True)
                q.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=a.get_actor_rotation().yaw + 180), True)
        # a key counts the wall's seconds: held as long as so many pictures take to write. The next waits until the one before has let go
        if F['next'] < len(c['keys']) and t >= c['keys'][F['next']][1] and (F['next'] == 0 or time.time() > F['free']):
            what, _, secs = c['keys'][F['next']]
            n = secs * FPS * (time.time() - F['wall']) / max(F['n'] - F['n0'], 1) if pictures else secs
            m = len(p.LOG)
            p.key(what, n)()
            if len(p.LOG) > m:                               # the one before has not let go yet: again with the next picture
                del p.LOG[m:]
            else:
                F.update(next=F['next'] + 1, free=time.time() + n)
                p.LOG.append('%.2f in the film: %s for %.2f, %.0f cm/s%s' % (t, what, secs, p.me().get_velocity().length(), ' | ' + p.me().report_view() if c.get('men') else ''))
        if pictures:
            p.cmd('shot showui filename=film_%s_%04d' % (k, F['n']))
            F['n'] += 1
            if F['n'] == 6:                                  # the first pictures take far longer than the others
                F.update(wall=time.time(), n0=6)
    s = [(.2, lambda: p.cmd('DisableAllScreenMessages')), (.3, lambda: p.cmd('dh.Music 0')), (2.0, p.on_foot), (2.6, seat)]
    s += [(4.0, bring), (6.4, lambda: seat(330)), (8.6, lambda: p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-5, yaw=c.get('yaw', 0))))] if car else [(3.6, seat), (6.8, seat)] if foot else [(3.6, p.board(c['kind'])), (6.8, seat)]
    a = 9.4
    if pictures:
        s += [(a - .5, lambda: cf.fixed(True)), (a, begin)]
    else:
        s += snd.tape('film_' + k, c['long'])(a) + [(a, begin)]
    e = a + c['long']
    s += [(e + .2, lambda: F.update(on=False)), (e + .3, lambda: cf.fixed(False)), (e + .4, lambda: p.LOG.append('%d pictures' % F['n'])), (e + .5, p.view_off), (e + .6, lambda: p.cmd('EnableAllScreenMessages')), (e + .7, lambda: cf._window(False))]
    if pictures:
        for f in glob.glob(cf.SHOTS + 'film_%s_*' % k):
            os.remove(f)
    cf._window(True)
    F['tick'] = unreal.register_slate_post_tick_callback(tick)
    go(sorted(s, key=lambda x: x[0]))


def one(k, pictures=True):
    def f():
        _course(k, pictures)
    f.long = 420 if pictures else 60
    return f
