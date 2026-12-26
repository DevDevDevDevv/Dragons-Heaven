"""Trailer pictures of the running game, with a camera of their own.
    import dh_trailer as t
    TESTS = [t.take('low')]              every picture of the game, one thirtieth of a second apart, however long each takes to write
    TESTS = [t.take('low', 15)]          only every 15th, to judge the camera quickly: the scene goes the same way
Pictures: Saved/Screenshots/WindowsEditor/tr_<scene>_0000.png, 1920 x 804, no display. ArtCollection/Tools/trailer_cut.py makes films of them.
What happens when (blows, wrecks, keys) is in the log, in seconds of the film, for the sounds.

A scene: hour, begin (steps in seconds of the wall before the film), do (steps in seconds of the film), keys (what, from, how long),
cam(t) -> (eye, looks at, lens, roll), long. The sun goes down over the city, seen from the open desert: towards +X at half past five."""
import ctypes
import glob
import json
import math
import os
import time
import unreal
import dh_play as p
import dh_duel_test as d
import dh_clash_film as cf
import dh_window_test as win
from dh_watch_test import go, press

FPS = 30
W, H = 1920, 804
SIZES = dict(film=(1920, 804), hd=(1920, 1080), wide=(2560, 1440), up=(810, 1440))            # up: written as 1080 x 1920, the window itself may not be higher than the screen
V = unreal.Vector
OPEN = (0., -40000.)
M = d.M
F = {}
C = {}


# ---------------------------------------------------------------- small things
def now():
    return unreal.GameplayStatics.get_time_seconds(p.world())


def tell(what):
    p.LOG.append('FILM %s %.2f %s' % (F.get('k'), now() - F.get('t0', now()), what))


def way(yaw, pitch=0.):
    return unreal.Rotator(roll=0, pitch=pitch, yaw=yaw).get_forward_vector()


def ease(t, a, b):
    """0 before a, 1 after b, gently between"""
    x = min(max((t - a) / max(b - a, .001), 0.), 1.)
    return x * x * (3 - 2 * x)


def mix(a, b, x):
    return a + (b - a) * x


def hand(t, much=1.):
    """a camera held by somebody: slow and small, never a shake"""
    s = lambda f, q: math.sin(t * f + q) * .6 + math.sin(t * f * 2.3 + q * 3.1) * .3 + math.sin(t * f * 4.1 + q * 1.7) * .1
    return V(s(1.1, .3), s(.9, 2.), s(1.3, 4.)) * much


class Follow:
    """where something is and which way it goes, without its small jerks. The picture shows the world one step later than this is asked, so it looks ahead"""
    def __init__(self, find, soft=.18, turn=.45):
        self.find, self.soft, self.turn, self.at, self.yaw = find, soft, turn, None, 0.

    def __call__(self):
        a = self.find()
        if a is None:
            return self.at, self.yaw
        v = a.get_velocity()
        l, y = a.get_actor_location() + v * (1. / FPS), a.get_actor_rotation().yaw
        if self.at is None:
            self.at, self.yaw, self.v = l, y, v
        else:
            k = 1 - math.exp(-1. / FPS / self.soft)
            self.v = self.v + (v - self.v) * k
            ahead = self.at + self.v * (1. / FPS)
            self.at = ahead + (l - ahead) * k
            self.yaw += ((y - self.yaw + 180) % 360 - 180) * (1 - math.exp(-1. / FPS / self.turn))
        return self.at, self.yaw


def beside(at, yaw, fwd, right, up):
    return at + way(yaw) * fwd + way(yaw + 90) * right + V(0, 0, up)


def eye():
    c = p.R.get('eye')
    if not c or p.R.get('eye_world') != p.world():
        c = unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.CameraActor)[0]
        c.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.camera_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.camera_component.set_editor_property('constrain_aspect_ratio', False)
        p.R['eye'], p.R['eye_world'] = c, p.world()
    return c


def aim(at, to, fov, roll=0., low=45.):
    at = V(at.x, at.y, max(at.z, d.ground(at.x, at.y) + low))
    r = unreal.MathLibrary.find_look_at_rotation(at, to)
    r.roll = roll
    c = eye()
    c.set_actor_location_and_rotation(at, r, False, True)
    c.camera_component.set_editor_property('field_of_view', fov)


# ---------------------------------------------------------------- the running of a take
def _size(on):
    if on:
        cf._window(True)                                     # remembers how the window was
        r = cf.F['rect']
        win.U.SetWindowPos(cf.F['h'], None, r[0], r[1], W, H, 0x0014)
    else:
        cf._window(False)


KEPT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + 'Team/agent6/options.json'


def _fine(preset):
    """full resolution for the film. What she has chosen lies in a file until it is put back, also if a take broke off"""
    def f():
        g = unreal.GameplayStatics.get_game_instance(p.world()) and p_gfx()
        _own()
        kept = {str(o).split('|')[0]: int(str(o).split('|')[2]) for o in g.describe_options()}
        with open(KEPT, 'w') as h:
            json.dump(kept, h)
        if preset is not None:
            g.apply_preset(preset)
        g.set_option('Resolution', 5)
        tell('her options %s' % kept)
    return f


def p_gfx():
    import dh_gfx_test
    return dh_gfx_test.gfx()


def _own():
    if os.path.exists(KEPT):
        with open(KEPT) as h:
            kept = json.load(h)
        for k, v in kept.items():
            p_gfx().set_option(k, v)
        good = all(p_gfx().get_option(k) == v for k, v in kept.items())
        p.LOG.append('%s her options are back' % ('ok' if good else 'WRONG'))
        if good:
            os.remove(KEPT)


# ---------------------------------------------------------------- what is heard, for the sounds of the film (ArtCollection/Tools/trailer_heard.py puts it together)
ROLL = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + 'Films/roll/'
HEAR = {}


def _hear(n, t):
    """each picture: a mark in the log between the sounds the engine writes there, the camera, her feet over the ground, and how loud each machine's voices are"""
    unreal.log('TAKEMARK %s %d' % (F['k'], n))
    h = p.sub(unreal.DHSkySubsystem).get_hour()
    if F.get('runs'):                                        # the hours are meant to pass
        HEAR['hour'] = h
    if abs(h - HEAR.setdefault('hour', h)) > .002:           # the clock went on although it stands still: back, or the sun slides through the picture
        unreal.log('CLOCK %d %.3f' % (n, h))
    if not F.get('runs'):
        p.cmd('DEFER dh.Hour %.4f' % HEAR['hour'])              # after the clock's own second, before the next picture (a picture takes most of a real second, and the clock counts those)
    m = unreal.GameplayStatics.get_player_camera_manager(p.world(), 0)
    c, o = m.get_camera_location(), m.get_camera_rotation()
    row = dict(n=n, cam=[round(v, 1) for v in (c.x, c.y, c.z, o.yaw, o.pitch)])
    if n % 20 == 0 or 'who' not in HEAR:
        w = p.world()
        HEAR['who'] = [a for k in (unreal.DHMech, unreal.DHHoverVehicle) for a in unreal.GameplayStatics.get_all_actors_of_class(w, k)]
    out = {}
    for a in HEAR['who']:
        try:
            for s in a.get_components_by_class(unreal.AudioComponent):
                g = s.get_editor_property('sound')
                v = s.get_editor_property('volume_multiplier')
                if g and v > .003:
                    q = s.get_world_location()
                    out['%s/%s' % (a.get_name(), g.get_name())] = [round(v, 3), round(s.get_editor_property('pitch_multiplier'), 3), round(q.x), round(q.y), round(q.z)]
        except Exception:
            pass
    row['loops'] = out
    me = p.me()
    b = me.get_component_by_class(unreal.SkeletalMeshComponent) if isinstance(me, unreal.DHAvocet) else None
    if b:
        f = []
        for s in ('ball_l', 'ball_r'):
            l = b.get_socket_location(s)
            f += [round(l.x, 1), round(l.y, 1), round(l.z - d.ground(l.x, l.y), 1)]
        row['feet'] = f
        row['speed'] = round(me.get_velocity().length())
    HEAR['rows'].append(row)


def _heard(k):
    with open(ROLL + k + '.heard.json', 'w') as h:
        json.dump(HEAR.get('rows', []), h)
    p.cmd('Log LogAudio Log')


def _whole():
    """F11 goes to and fro: again if the game does not fill the window"""
    w, h = p.pc().get_viewport_size()
    if abs(w - W) > 4:
        p.LOG.append('the game was %d x %d: F11 once more' % (w, h))
        press('F11')()


def _film(k, every, preset=None, size='film', part=None, n=1):
    c = dict(C[k]() if callable(C[k]) else C[k])
    a_, b_ = part or (0., 1e9)
    c['long'] = min(c['long'], b_)
    if size == 'up' and c.get('cam') and not c.get('camup'):     # upright without a camera of its own: the same eye with a narrower lens, or everything stands small in the middle
        wide_ = c['cam']
        c['camup'] = lambda t: (lambda q: (q[0], q[1], q[2] * .62, q[3]))(wide_(t))
    if size == 'up' and c.get('camup'):
        # the engine keeps the height a 16 to 9 picture would have, so an upright one came out three times too narrow: here the angle is what one sees from left to right
        up_cam = c['camup']
        c['cam'] = lambda t: (lambda q: (q[0], q[1], math.degrees(2 * math.atan(math.tan(math.radians(q[2] / 2)) * (16 / 9.) ** 2)), q[3]))(up_cam(t))
    if size != 'film':
        k += '_' + size
    if n > 1:                                                   # another take: a little higher or lower, a little closer or wider
        k += '_n%d' % n
        if c.get('cam'):
            one = c['cam']
            up, lens = {2: (22., .94), 3: (-12., 1.07)}.get(n, (0., 1.))
            c['cam'] = lambda t: (lambda q: (q[0] + V(0, 0, up), q[1], q[2] * lens, q[3]))(one(t))
    F.clear()
    F.update(k=k, n=0, on=False, next=0, free=0., log={}, runs=c.get('runs'))
    keys, do = c.get('keys', []), sorted(c.get('do', []), key=lambda s: s[0])
    F['do'] = 0

    def begin():
        h = p.pc().get_hud()
        if h:
            h.set_editor_property('show_hud', False)
        w, h = p.pc().get_viewport_size()
        tell('begins, %d x %d, hour %.2f' % (w, h, p.sub(unreal.DHSkySubsystem).get_hour()))
        HEAR.clear()
        GROUND.clear()
        HEAR['rows'] = []
        p.cmd('Log LogAudio VeryVerbose')
        F.update(on=True, t0=now(), wall=time.time())

    def early():
        if c.get('cam'):
            aim(*c['cam'](0.))
            p.pc().set_view_target_with_blend(eye())
            F['early'] = True

    def tick(dt):
        if not p.world():
            unreal.unregister_slate_post_tick_callback(F.pop('tick'))
            return
        if not F['on']:
            if F.get('early') and not F['n']:
                aim(*c['cam'](0.))
            return
        t = now() - F['t0']
        if t >= c['long']:
            return
        try:
            while F['do'] < len(do) and do[F['do']][0] <= t:
                F['do'] += 1
                do[F['do'] - 1][1]()
            if c.get('each'):
                c['each'](t)
            if c.get('cam'):
                aim(*c['cam'](t))
            _hear(F['n'] - round(a_ * FPS), t)
        except Exception as ex:
            if str(ex)[:80] != F.get('bad'):
                F['bad'] = str(ex)[:80]
                tell('WRONG %s' % str(ex)[:250])
        for q in 'ab':
            if M.get(q):
                try:
                    s = 'WRECK' if M[q].is_wrecked() else d.state(q)
                except Exception:
                    s = 'gone'
                if F['log'].get(q) != s:
                    F['log'][q] = s
                    tell('%s %s' % (q, s))
        # a held key counts the wall's seconds, not the film's: as long as so many pictures take to write
        if F['next'] < len(keys) and t >= keys[F['next']][1] and time.time() > F['free']:
            what, _, secs = keys[F['next']]
            n = secs * FPS * (time.time() - F['wall']) / max(F['n'], 1) if F['n'] > 8 and not part else secs * (25 if every == 1 else 3)
            m = len(p.LOG)
            p.key(what, n)()
            if len(p.LOG) > m:                               # the one before has not let go yet: again with the next picture
                del p.LOG[m:]
            else:
                F.update(next=F['next'] + 1, free=time.time() + n)
                tell('%s for %.2f, %.0f cm/s' % (what, secs, p.me().get_velocity().length()))
        if F['n'] % every == 0 and F['n'] >= round(a_ * FPS):
            p.cmd(('HighResShot 1080x1920 filename=tr_%s_%04d' if size == 'up' else 'shot filename=tr_%s_%04d') % (k, F['n']))
        F['n'] += 1
        if F['n'] == 6:
            F.update(wall=time.time() - (time.time() - F['wall']) * .5)

    for f in glob.glob(cf.SHOTS + 'tr_%s_[0-9]*' % k):
        os.remove(f)
    s = [(.2, lambda: p.cmd('DisableAllScreenMessages')), (.3, lambda: p.cmd('dh.Music 0')), (.4, lambda: p.cmd('dh.DaySpeed 0')), (.5, lambda: p.cmd('dh.Hour %s' % c.get('hour', 17.4))),
         (.6, lambda: p.bench().set_invulnerable(True)), (.7, lambda: p.bench().set_editor_property('bShowHealth', False)), (.8, lambda: p.sub(unreal.DHConvoySubsystem).set_editor_property('bQuiet', True)),
         (.9, lambda: p.sub(unreal.DHEncounterSubsystem).set_editor_property('bQuiet', True))]
    s += c['begin'] + [(3.1, _whole), (1.8, _fine(preset))]
    a = max(q[0] for q in c['begin']) + c.get('wait', 2.)
    e = a + c['long']
    s += [(a - .6, lambda: cf.fixed(True)), (a - .5, early), (a, begin), (e + .1, lambda: F.update(on=False)), (e + .2, lambda: cf.fixed(False)), (e + .3, lambda: tell('%d steps' % F['n'])), (e + .32, lambda: _heard(F['k'])), (e + .4, lambda: p.cmd('EnableAllScreenMessages')),
          (e + .45, _own), (e + .5, lambda: _size(False)), (e + .6, M.clear)]
    M.clear()
    _size(True)
    F['tick'] = unreal.register_slate_post_tick_callback(tick)
    go(sorted(s, key=lambda x: x[0]))


def take(k, every=1, preset=None, size='film', part=None, n=1):
    """part: (from, to) in seconds of the scene: only these pictures are written, the rest is played at full speed (what was heard before them is kept, with pictures below 0)
    size: film, wide or up (upright, for telephones). wide and up get names of their own: tr_<scene>_wide_0000.png. A scene may have a camera of its own for up: 'camup'"""
    def f():
        global W, H
        W, H = SIZES[size]
        _film(k, every, preset, size, part, n)
    f.long = 900 if every == 1 else 150
    return f


# ---------------------------------------------------------------- setting a scene
def stand(x, y, yaw=0., up=120., who=None):
    def f():
        a = who() if who else p.me()
        a.set_actor_location(V(x, y, d.ground(x, y) + up), False, True)
        a.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=yaw), True)
        if not who:
            p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-4, yaw=yaw))
    return f


def in_car(at=OPEN, yaw=0., kind=1):
    def bring():
        p.bench().set_ai(False)
        F['v'] = p.bench().spawn_vehicle(kind)
        F['v'].board(p.pc())
        F['v'].health.set_editor_property('max_health', 1e6)
        F['v'].health.set_editor_property('health', 1e6)
    return [(2.0, p.on_foot), (2.6, stand(at[0], at[1], yaw)), (4.0, bring), (6.4, stand(at[0], at[1], yaw, 330)), (8.4, lambda: p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-4, yaw=yaw)))]


def in_mech(kind, at=OPEN, yaw=0.):
    return [(2.0, p.on_foot), (2.6, stand(at[0], at[1], yaw)), (3.6, p.board(d.KIND[kind])), (6.4, lambda: stand(at[0], at[1], yaw, p.me().capsule_component.get_scaled_capsule_half_height() + 30)())]


def drive(cam, yaw, keys, long, hour=17.4, at=OPEN, kind=1, **more):
    def f():
        car = Follow(p.me)

        def look(t):
            at_, y = car()
            return cam(t, at_, y)
        return dict(more, hour=hour, begin=in_car(at, yaw, kind), wait=3., keys=keys, long=long, cam=look if cam else None)
    return f


def walk(kind, cam, yaw, keys, long, hour=17.4, at=OPEN, **more):
    def f():
        me = Follow(p.me, .25, .6)

        def look(t):
            at_, y = me()
            return cam(t, at_, y)
        return dict(more, hour=hour, begin=in_mech(kind, at, yaw), wait=3., keys=keys, long=long, cam=look)
    return f


def pair(a, b, hulls, cam, do, long, hour=17.4, yaw=0., clash=0, puppets=True, at=(0., -40000.)):
    """a friend and an enemy face to face; cam(t, middle, a, b)"""
    def f():
        fa, fb = Follow(lambda: M.get('a'), .3), Follow(lambda: M.get('b'), .3)

        def look(t):
            x, y = fa()[0], fb()[0]
            return cam(t, (x + y) * .5, x, y)
        s = [(2.2, lambda: setattr(d, 'AT', at)), (2.4, d.away), (2.5, lambda: p.me().set_actor_location(V(at[0] + 2000, at[1] + 11000, d.ground(at[0] + 2000, at[1] + 11000) + 120), False, True)), (2.6, d.clash(clash)), (3.0, d.put(a, b, hulls=hulls, puppets=puppets))]
        return dict(hour=hour, begin=s, wait=3., do=do, long=long, cam=look)
    return f


# ---------------------------------------------------------------- the scenes
RIDE = [('W+LeftShift', .1, 30.)]
# beside it, the sun and the city behind it, close to the sand
C['side'] = drive(lambda t, at, y: (at + V(-1050 + 200 * ease(t, 0, 6), mix(-520, 260, ease(t, 1, 6)), 20) + hand(t, 6), at + V(0, mix(200, 60, ease(t, 0, 6)), 45), 44, 0), 90, RIDE, 6.5, 17.35, (-2000., -60000.))
# before it, going backwards, the sun behind the rider
C['front'] = drive(lambda t, at, y: (beside(at, 180, 1150 - 480 * ease(t, .5, 5.5), -170 + 260 * ease(t, 1, 6), 15) + hand(t, 7), at + V(0, 0, 60), 38, 1.5 * math.sin(t * .7)), 180, RIDE, 6.5, 17.45, (20000., -36000.))
# it comes from far off and is past
C['pass'] = lambda: _pass()
# from high above, falling in behind it, at dusk
C['crane'] = drive(lambda t, at, y: (beside(at, 0, mix(-2600, -900, ease(t, 0, 5.5)), mix(900, 160, ease(t, 0, 5.5)), mix(1900, 190, ease(t, 0, 5.5))), at + V(mix(0, 500, ease(t, 1, 5.5)), 0, mix(0, 130, ease(t, 1, 5.5))), mix(40, 58, ease(t, 0, 5)), 0), 0, RIDE, 7., 17.9)


def _pass():
    x0, y0 = -16000., -40000.
    q = V(-1200., -40000. - 420., 0.)
    car = Follow(p.me, .06)

    def look(t):
        at, _ = car()
        g = V(q.x, q.y, d.ground(q.x, q.y) + 60)
        return g, at + V(0, 0, 40), mix(30, 62, ease((at - g).length(), 4500, 700) if (at - g).length() < 4500 else 0.), 0
    return dict(hour=17.5, begin=in_car((x0, y0), 0.), wait=3., keys=RIDE, long=8., cam=look)


def _convoy():
    """a band of raiders against the sun; she is far away behind the camera"""
    B = lambda: p.sub(unreal.DHConvoySubsystem)
    S = {}

    def call():
        B().clear()
        S['id'] = B().call('Raiders', 210., 7)

    def look(t):
        at = B().where_is(S['id'])
        if 'eye' not in S:
            S['eye'] = V(-5000., -40000., d.ground(-5000., -40000.) + 260)
            S['at'] = at
        S['at'] = S['at'] + (at - S['at']) * .12
        return S['eye'] + hand(t, 5), S['at'] + V(0, 0, 250), mix(34, 26, ease(t, 0, 8)), 0
    return dict(hour=17.5, begin=[(2.4, stand(-5000., -40000., 0.)), (4., call), (4.4, lambda: tell(B().report()))], wait=5., long=9., cam=look, do=[(3, lambda: tell(B().report())), (8, lambda: tell(B().report()))])


C['convoy'] = _convoy


def _band():
    """the same band seen from close by, she being too far off to be noticed: they come out of the light and go by"""
    B = lambda: p.sub(unreal.DHConvoySubsystem)
    S = {}

    def call():
        B().clear()
        S['id'] = B().call('Raiders', 290., 9)

    def first():
        S['was'] = (B().where_is(S['id']), now())

    def look(t):
        at = B().where_is(S['id'])
        if 'eye' not in S:
            v = (at - S['was'][0]) * (1. / max(now() - S['was'][1], .01))
            v.z = 0
            w = v.normal()
            e = at + w * 9500 + V(-w.y, w.x, 0) * (1300 if w.y > 0 else -1300)
            S['eye'], S['w'] = V(e.x, e.y, d.ground(e.x, e.y) + 130), w
            tell('%.0f cm/s' % v.length())
        a = at - S['w'] * 900 + V(0, 0, 60)
        S['at'] = a if 'at' not in S else S['at'] + (a - S['at']) * .16
        return S['eye'] + hand(t, 5), S['at'], mix(24, 50, ease(t, 1, 6)), 0
    return dict(hour=17.2, begin=[(2.4, stand(-26000., -40000., 0.)), (4., call), (6., first)], wait=2., long=9., cam=look, do=[(3, lambda: tell(B().report())), (8, lambda: tell(B().report()))])


C['band'] = _band


def _hunt(at=OPEN, hour=17.6, view=None):
    """she rides for her life with a band behind her"""
    B = lambda: p.sub(unreal.DHConvoySubsystem)
    car = Follow(p.me, .15)

    def men():
        # they come from behind, faster than she is as yet
        p.bench().set_ai(True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-4, yaw=0))
        B().call('Raiders', 60., 5)

    def look(t):
        at, y = car()
        if view:
            return view(t, at, y)
        a = mix(10, 38, ease(t, 0, 8))
        return at + way(180 + a) * mix(1200, 850, ease(t, 0, 7)) + V(0, 0, mix(50, 190, ease(t, 1, 7))) + hand(t, 10), at + V(500, 0, 60), 48, 0
    return dict(hour=hour, begin=in_car(at, 0.) + [(9., men), (9.4, lambda: p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-4, yaw=180)))], wait=3., keys=[('W', .1, 5.2), ('W+LeftShift', 5.6, 30.)], long=9., cam=look, do=[(i, lambda: tell(B().report())) for i in (2, 5, 8)])


C['hunt'] = _hunt

# ---- machines
C['rise'] = walk('Castellan', lambda t, at, y: (beside(at, 180, 950, 330 - 200 * ease(t, 0, 6), mix(-480, 330, ease(t, .3, 6))) + hand(t, 4), at + V(0, 0, mix(-420, 330, ease(t, .3, 5.5))), 50, 0), 180, [('W', .2, 5.)], 7., 17.5, (9000., -40000.))
C['boost'] = walk('Courser', lambda t, at, y: (beside(at, 90, mix(700, -900, ease(t, .5, 5)), -2100, mix(-250, 60, ease(t, 0, 5))) + hand(t, 10), at + V(0, 150, 40), 48, 0), 90, [('W+LeftShift', .3, 30.)], 6., 17.4, (-2000., -60000.))
C['boost2'] = walk('Courser', lambda t, at, y: (at + V(-2000, mix(900, -500, ease(t, .5, 5)), mix(-330, -100, ease(t, 0, 5))) + hand(t, 10), at + V(0, 150, 40), 48, 0), 90, [('W+LeftShift', .3, 30.)], 6., 17.3, (-2000., -60000.))
C['away'] = walk('Castellan', lambda t, at, y: (beside(at, 0, mix(700, -500, ease(t, .5, 6)), mix(-1700, -2300, ease(t, 1, 6)), mix(-320, 60, ease(t, 1.5, 6))) + hand(t, 9), at + V(150, 0, 60), 58, 0), 0, [('W+LeftShift', .5, 30.)], 6., 18.6)
C['rush'] = pair('Castellan', 'Tollkeeper', 3300, lambda t, m, a, b: (V(m.x + mix(-900, 300, ease(t, 0, 4)), m.y - mix(2900, 1500, ease(t, .5, 3.2)), m.z - 330) + hand(t, 8), m + V(0, 0, 130), 56, 0),
                 [(.6, lambda: [q.duel.bid('strike', 2.2) for q in (M['a'], M['b'])]), (3.2, lambda: M['a'].duel.bid('mash', 2.))], 6.5, 8.2, clash=1)
C['blows'] = pair('Castellan', 'Thresher', 330, lambda t, m, a, b: (m + way(200 + 70 * ease(t, 0, 6)) * 1500 + V(0, 0, -260 + 200 * ease(t, 2, 6)) + hand(t, 9), m + V(0, 0, 120), 58, 0),
                  [(.4, lambda: M['a'].duel.bid('strike', 1.6)), (2.2, lambda: M['b'].duel.bid('heavy', 1.)), (3.4, lambda: M['a'].duel.bid('strike', 2.4))], 6.5, 9.6)
C['end'] = pair('Castellan', 'Tollkeeper', 600, lambda t, m, a, b: (m + way(-150 + 60 * ease(t, 0, 6)) * mix(2300, 1700, ease(t, 0, 4)) + V(0, 0, -300 + 160 * ease(t, 1, 6)) + hand(t, 8), m + V(0, 0, 120), 52, 0),
                [(.5, lambda: M['a'].duel.bid('execute', .5))], 7.5, 17.6)


def _battle():
    """five machines by themselves at night; the camera goes with the Castellan and sees whom it fights over its shoulder"""
    def men():
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=0, yaw=0))
        p.bench().mech_battle(True)
    S = {}

    def look(t):
        if t > 3.2:
            t = 3.2 + (t - 3.2) * .6
        q = [m for m in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHMech) if not m.is_wrecked()]
        if 'me' not in S:
            S['me'] = [m for m in q if 'Castellan' in m.get_name()][0]
            S['f'] = Follow(lambda: S['me'], .4)
        at = S['f']()[0]
        foes = sorted([m for m in q if m != S['me'] and 'Courser' not in m.get_name()], key=lambda m: (m.get_actor_location() - at).length())
        if foes:
            S['foe'] = foes[0].get_actor_location()
        w = S['foe'] - at
        w.z = 0
        w = w.normal()
        S['w'] = w if 'w' not in S else (S['w'] + (w - S['w']) * .05).normal()
        w = S['w']
        g = at + V(w.x, w.y, 0) * 1400
        return at - w * 2700 + V(-w.y, w.x, 0) * 1300 + V(0, 0, 260) + hand(t, 12), g + V(0, 0, 90), 60, 0
    return dict(hour=9.2, begin=[(2.4, stand(-9000., -40000., 0.)), (3.4, men)], wait=1.3, long=10., cam=look)


C['battle'] = _battle

def _guns():
    """she fires everything it has, seen from before the muzzles"""
    me = Follow(p.me, .3)

    def foe():
        m = p.bench().spawn_mech(d.KIND['Theodolite'], 1)
        x, y = -13000., -39000.
        m.set_actor_location(V(x, y, d.ground(x, y) + m.capsule_component.get_scaled_capsule_half_height() + 20), False, True)
        m.health.set_editor_property('health', m.health.max_health)
        F['foe'] = m

    def each(t):
        if F.get('foe'):
            p.look_at(lambda: F['foe'], 60)()

    def look(t):
        at, _ = me()
        return at + V(-1500 + 260 * ease(t, 0, 6), mix(-900, 300, ease(t, 0, 6)), -330) + hand(t, 14), at + V(0, 0, 150), 55, 0
    return dict(hour=17.75, begin=in_mech('Castellan', (3000., -40000.), 180.) + [(6.8, foe), (7.2, lambda: each(0))], wait=2.6, long=6.5, cam=look, each=each, keys=[('W+LeftMouseButton', .4, 2.6), ('LeftMouseButton+RightMouseButton', 3.3, 3.)])


C['guns'] = _guns
# the same ride in the middle of the morning, from its bright side
C['day'] = drive(lambda t, at, y: (at + V(mix(-700, 700, ease(t, 0, 6)), -mix(1300, 760, ease(t, .5, 5)), mix(210, 30, ease(t, 0, 5))) + hand(t, 8), at + V(150, 0, 45), 50, 0), 0, RIDE, 6.5, 9.5, (0., -52000.))

# ---- land and light
C['city'] = lambda: dict(hour=16.9, begin=[(2.4, stand(20000., -30000., 0.))], wait=4., long=8., cam=lambda t: (V(22000 + 500 * t, -30000 - 700 * t, d.ground(22000, -30000) + 700 + 60 * t), V(140000, 3000, 9000), 46, 0),
                         each=lambda t: p.sub(unreal.DHSkySubsystem).set_hour(16.9 + 1.7 * t / 8.))
C['dune'] = walk('Castellan', lambda t, at, y: (at + V(-5200 + 150 * t, -500, -430), at + V(0, 0, 500), 40, 0), 90, [('W', .1, 30.)], 8., 17.62, (4000., -42000.))


def _camp():
    """the raiders' own fires at night"""
    E = lambda: p.sub(unreal.DHEncounterSubsystem)
    S = {}

    def there():
        for n in range(9):
            q = E().where_is('Camp_0_%d' % n)
            if q.x or q.y:
                S['at'] = q
                break
        tell('camp %s' % S)
        stand(S['at'].x - 9000, S['at'].y, 0., 200)()

    def again():
        for n in range(9):
            q = E().where_is('Camp_0_%d' % n)
            if q.x == S['at'].x or abs(q.x - S['at'].x) < 3000:
                S['at'] = q
        S['at'].z = d.ground(S['at'].x, S['at'].y)
        tell('stands at %s, %s' % (S['at'], E().report()[:200]))

    def look(t):
        a = S['at']
        return a + way(214 + 5 * t) * mix(2600, 1500, ease(t, 0, 8)) + V(0, 0, mix(480, 170, ease(t, 0, 7))), a + V(0, 0, 190), 48, 0
    return dict(hour=20.2, begin=[(2.4, there), (6., lambda: stand(S['at'].x - 9000, S['at'].y, 0., 200)()), (14., again)], wait=3., long=8., cam=look)


C['camp'] = _camp


# ---- on foot
def foot(cam, yaw, long, hour=17.4, at=OPEN, keys=RIDE, soft=.1, **more):
    """cam(t, at, yaw) with her middle"""
    def f():
        me = Follow(p.me, soft, .35)

        def look(t):
            at_, y = me()
            return cam(t, at_, y)
        c = dict(more, hour=hour, begin=[(2.0, p.on_foot), (2.6, stand(at[0], at[1], yaw))] + more.get('men', []), wait=2.4, keys=keys, long=long, cam=look)
        if more.get('camup'):
            c['camup'] = lambda t: more['camup'](t, *me())
        return c
    return f


# she runs before the sun, the camera close to the sand beside her
C['run'] = foot(lambda t, at, y: (at + V(-430, mix(190, -150, ease(t, .5, 5.5)), -62) + hand(t, 5), at + V(0, mix(-60, 60, ease(t, 0, 5)), 12), 40, 0), 90, 6.5, 17.35, (-2000., -60000.))
# towards the camera in the morning light
C['runday'] = foot(lambda t, at, y: (beside(at, y, 420 - 90 * ease(t, 1, 6), mix(-230, 120, ease(t, .5, 6)), -25) + hand(t, 5), at + V(0, 0, 22), 38, 0), 180, 6.5, 9.0, (2000., -52000.))
# from behind over her shoulder, a jump off the crest, the city ahead
C['leap'] = foot(lambda t, at, y: (beside(at, y, -400, mix(150, 60, ease(t, 0, 5)), 45) + hand(t, 6), at + V(0, 0, 35) + way(y) * 200, 52, 0), 0, 6.5, 17.1, (-6000., -40000.),
                 [('W+LeftShift', .1, 2.6), ('W+LeftShift+SpaceBar', 2.8, .25), ('W+LeftShift', 3.2, 30.)])
C['street'] = foot(lambda t, at, y: (beside(at, y, 470, mix(130, -110, ease(t, .5, 5.5)), 5) + hand(t, 6), at + V(0, 0, 25), 42, 0), 0, 6., 16.6, (90500., 3000.))


def _brawl(units, hour, at, cam, long=9., health=70., every=.36, full=4.):
    def f():
        import dh_fight_test as ft
        men, S = [], {'hit': -1., 'n': 0}

        def lay():
            o = p.me().get_actor_location()
            p.me().get_component_by_class(unreal.DHVitalsComponent).set_max_health(1e5, True)
            for i, u in enumerate(units):
                a = math.radians(-100 + 200 * (i + .5) / len(units))
                x, y = o.x + 430 * math.cos(a), o.y + 430 * math.sin(a)
                m = p.sub(unreal.DHForceSubsystem).spawn(u, V(x, y, d.ground(x, y)), math.degrees(a) + 180, i)
                if m:
                    m.vitals.set_editor_property('team', 7)
                    m.vitals.set_max_health(health, True)
                    men.append(m)
            tell('%d stand' % len(men))
        mid = Follow(p.me, .35, .8)

        def alive():
            out = []
            for m in men:
                try:
                    if m.vitals.is_alive():
                        out.append(m)
                except Exception:
                    pass
            return out

        def each(t):
            q = alive()
            if len(q) != S.get('left'):
                S['left'] = len(q)
                tell('%d still stand' % len(q))
            if t > full and not S.get('full'):
                S['full'] = 1
                p.sub(unreal.DHMomentumSubsystem).set_amount(1.)
                tell('momentum full')
            if not q or t < .3 or t - S['hit'] < every:
                return
            S['hit'], S['n'] = t, S['n'] + 1
            at_ = p.me().get_actor_location()
            m = min(q, key=lambda a: (a.get_actor_location() - at_).length())
            to = m.get_actor_location() - at_
            p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=math.degrees(math.atan2(to.y, to.x))))
            ft.fighter().set_intent(to)
            ft.fighter().press(unreal.DHFightInput.HEAVY if S['n'] % 4 == 0 else unreal.DHFightInput.LIGHT)

        def look(t):
            return cam(t, mid()[0])
        return dict(hour=hour, begin=[(2.0, p.on_foot), (2.6, stand(at[0], at[1], 0.)), (4.6, lay)], wait=1.6, long=long, each=each, cam=look)
    return f


C['brawl'] = _brawl(['Raider', 'Raider', 'RaiderChief', 'Raider', 'Raider'], 17.4, OPEN, lambda t, at: (at + way(198 - 5 * t) * mix(640, 540, ease(t, 0, 6)) + V(0, 0, mix(-50, 60, ease(t, 2, 8))) + hand(t, 9), at + V(0, 0, 10), 46, 0), health=48.)
C['brawlday'] = _brawl(['Raider', 'Raider', 'RaiderChief', 'Raider', 'Raider', 'Raider'], 9.3, (2000., -52000.), lambda t, at: (at + way(150 + 12 * t) * 620 + V(0, 0, mix(190, 40, ease(t, 1, 6))) + hand(t, 9), at + V(0, 0, 10), 48, 0), health=48.)


def _shoot(gun, units, hour, at, cam, keys, long=8.):
    """she and people with guns shoot at one another across the sand"""
    def f():
        import dh_arsenal_test as ar
        men, S = [], {}

        def lay():
            for i, u in enumerate(units):
                x, y = at[0] + 1500 + 260 * (i % 3), at[1] - 700 + 1400 * i / max(len(units) - 1, 1)
                m = p.sub(unreal.DHForceSubsystem).spawn(u, V(x, y, d.ground(x, y)), 180., i)
                if m:
                    m.vitals.set_editor_property('team', 7)
                    m.vitals.set_max_health(60., True)
                    men.append(m)
            tell('%d stand' % len(men))
        me = Follow(p.me, .3, .8)

        def each(t):
            q = []
            for m in men:
                try:
                    if m.vitals.is_alive():
                        q.append(m)
                except Exception:
                    pass
            if len(q) != S.get('left'):
                S['left'] = len(q)
                tell('%d still stand' % len(q))
            if q:
                if S.get('foe') not in q:
                    S['foe'] = min(q, key=lambda a: (a.get_actor_location() - p.me().get_actor_location()).length())
                e = unreal.GameplayStatics.get_player_camera_manager(p.world(), 0).get_camera_location() if False else p.me().get_actor_location() + V(0, 0, 55)
                p.pc().set_control_rotation(unreal.MathLibrary.find_look_at_rotation(e, S['foe'].get_actor_location() + V(0, 0, 25)))
                # the shots start from the player's own eye, which is the film's camera here and beside her: what would have hit is given by hand
                if any(a + .5 < t < a + b for _, a, b in keys) and t - S.get('hit', 0.) > .42:
                    S['hit'] = t
                    h = unreal.DHHit()
                    w = (S['foe'].get_actor_location() - p.me().get_actor_location()).normal()
                    for k_, v_ in (('damage', 17.), ('stagger', .5), ('direction', w)):
                        h.set_editor_property(k_, v_)
                    S['foe'].vitals.apply_hit(h)

        def look(t):
            return cam(t, me()[0])
        return dict(hour=hour, begin=[(2.0, p.on_foot), (2.6, stand(at[0], at[1], 0.)), (3.0, lambda: p.me().get_component_by_class(unreal.DHVitalsComponent).set_max_health(1e5, True)), (3.2, lambda: ar.ar().grant(gun)), (3.5, ar.draw(gun)), (4.6, lay)], wait=1.6, long=long, each=each, cam=look, keys=keys)
    return f


C['shoot'] = _shoot('Levy', ['RaiderGun', 'RaiderShot', 'RaiderGun', 'RaiderGun', 'RaiderGun'], 17.35, OPEN,
                    lambda t, at: (at + V(mix(-330, -230, ease(t, 0, 6)), mix(170, -150, ease(t, 1, 7)), 10) + hand(t, 6), at + V(700, 0, 30), 52, 0),
                    [('RightMouseButton+LeftMouseButton', .2, 2.2), ('RightMouseButton+LeftMouseButton+D', 2.6, 2.2), ('RightMouseButton+LeftMouseButton+A', 5., 3.)])
C['shootday'] = _shoot('Levy', ['RaiderGun', 'RaiderGun', 'RaiderShot', 'RaiderGun'], 9.3, (2000., -52000.),
                       lambda t, at: (at + V(mix(420, 300, ease(t, 0, 6)), mix(-330, 60, ease(t, .5, 7)), -20) + hand(t, 6), at + V(0, 0, 32), 46, 0),
                       [('RightMouseButton+LeftMouseButton', .2, 2.2), ('RightMouseButton+LeftMouseButton+A', 2.6, 2.2), ('RightMouseButton+LeftMouseButton+D', 5., 3.)])


# ---------------------------------------------------------------- the first video of the open world (V1 to V12 of the capture list), places in metres off the map
GROUND = {}


def gm(x, y, up=0., high=None):
    """metres; the ground there as it was when first asked for in a take: a machine that walks over the spot must not lift the camera's aim"""
    if high is not None:
        return V(x * 100, y * 100, high)
    k = (round(x, 3), round(y, 3))
    if k not in GROUND:
        GROUND[k] = d.ground(x * 100, y * 100)
    return V(x * 100, y * 100, GROUND[k] + up)


def still(eye_, to, long, hour, at, fov=50., go=(0., 0., 0.), clock=None, begin=(), **more):
    """a camera on a stand or on a slow rail: eye_ and to are (x, y, up in cm) in metres off the map, go in cm a second, clock (from, to) lets the hours pass"""
    def f():
        S = {}

        def look(t):
            if not S:
                S.update(e=gm(*eye_), to=gm(*to))
            return S['e'] + V(*go) * t, S['to'], fov, 0
        c = dict(more, hour=clock[0] if clock else hour, begin=[(2.0, p.on_foot), (2.6, stand(at[0] * 100, at[1] * 100, 0.))] + list(begin), wait=5., long=long, cam=look)
        if clock:
            c['runs'] = True
            c['each'] = lambda t: p.sub(unreal.DHSkySubsystem).set_hour(clock[0] + (clock[1] - clock[0]) * min(max((t - 3.) / (long - 6.), 0.), 1.))
        return c
    return f


BEHIND = lambda t, at, y: (beside(at, y, mix(-950, -1250, ease(t, 0, 16)), 130, mix(190, 330, ease(t, 0, 16))) + hand(t, 6), beside(at, y, 1500, 0, 90), 54, 0)
BESIDE = lambda t, at, y: (beside(at, y, mix(700, -300, ease(t, 1, 11)), mix(-1500, -1000, ease(t, 0, 11)), mix(330, 120, ease(t, 0, 10))) + hand(t, 6), beside(at, y, 250, 0, 60), 50, 0)
C['v1_sand'] = drive(BEHIND, 90, RIDE, 24., 9.5, (-330000., 170000.))
# (1400, 30) is the roof of the great tower: a fourth number is the height above the sea instead of above the ground there
C['v2_rim'] = still((-1835, -560, 260), (1400, 30, 6000), 16., 9.2, (-1850, -545), 40., (150., 25., 14.))
C['v4_dunes'] = drive(BESIDE, 65, RIDE, 14., 9.5, (-280000., -150000.))
C['v4_canyon'] = drive(BESIDE, -120, RIDE, 14., 11.5, (-123000., 20000.))
C['v4_mesas'] = drive(BESIDE, 40, RIDE, 14., 9.5, (168000., -180000.))
C['v4_valley'] = drive(BESIDE, 10, RIDE, 14., 9.5, (30000., 215000.))
C['v4_mountains'] = drive(BESIDE, -150, RIDE, 14., 9.5, (-82000., -260000.))
C['v5_needle'] = drive(BEHIND, -51, RIDE, 22., 16.3, (-300000., -10000.))
C['v6_whale'] = drive(BEHIND, 180, [('W+LeftShift', .1, 12.), ('S', 13., 2.5)], 20., 9.6, (-262000., -62200.))
C['v6_fingers'] = drive(BEHIND, 0, [('W+LeftShift', .1, 11.), ('S', 12., 2.5)], 20., 16.6, (246000., -25700.))


def _storm():
    """the wall of a sandstorm stands far off, comes, goes over a mech and on"""
    me = Follow(p.me, .3, .6)
    face = 74.9 - 180.                                       # it comes from there (dh_storm_test)

    def look(t):
        at, _ = me()
        return at - way(face) * 2300 + way(face + 90) * 900 + V(0, 0, -250) + hand(t, 6), at + way(face) * 1500 + V(0, 0, 350), 58, 0
    return dict(hour=9.5, begin=in_mech('Castellan', (0., -40000.), face) + [(8., lambda: p.cmd('dh.Storm 1 1400'))], wait=3., long=34., cam=look, keys=[('W', 2., 30.)])


C['v10_storm'] = _storm
C['v9_day'] = still((200, -330, 420), (1400, 30, 9000), 30., 5., (190, -335), 52., clock=(5.1, 21.))
C['p1_thumb'] = still((-1835, -560, 700), (900, -120, 0), 2., 16.6, (-1850, -545), 46.)


def _campday():
    """the raiders' camp by day from high ground, a long lens, nobody has seen her"""
    c = _camp()
    S = {}

    def look(t):
        if 'at' not in S:
            E_ = p.sub(unreal.DHEncounterSubsystem)
            q = min((E_.where_is('Camp_0_%d' % n) for n in range(9)), key=lambda q: (q - p.me().get_actor_location()).length() if q.x or q.y else 1e9)
            S['at'] = V(q.x, q.y, d.ground(q.x, q.y))
            # the highest ground 90 to 150 m off is the ridge
            S['eye'] = max((V(q.x + r * math.cos(a), q.y + r * math.sin(a), d.ground(q.x + r * math.cos(a), q.y + r * math.sin(a)) + 220) for r in (9000, 12000, 15000) for a in [i * math.pi / 12 for i in range(24)]), key=lambda v: v.z)
            tell('ridge %.0f m off, %.0f m above' % ((S['eye'] - S['at']).length() / 100, (S['eye'].z - S['at'].z) / 100))
        return S['eye'] + hand(t, 4), S['at'] + V(0, 0, 150), 20, 0
    return dict(c, hour=16.4, long=16., cam=look)


C['v7_camp'] = _campday
CITY = lambda x, y: (1400 + x, 30 + y)


def v11(k, eye_, to, long, hour, at, fov=52., go=(0., 0., 0.), **more):
    C['v11_' + k] = still(CITY(*eye_[:2]) + (eye_[2],), CITY(*to[:2]) + (to[2],), long, hour, CITY(*at), fov, go, **more)


C['v11_gate'] = foot(lambda t, at, y: (beside(at, y, -520, mix(170, 60, ease(t, 0, 10)), mix(110, 70, ease(t, 0, 10))) + hand(t, 6), beside(at, y, 500, 0, 90), 58, 0), 0, 14., 9.5, (87500., 3000.))
v11('tram', (-262, -66, 260), (-228, -84, 1300), 16., 10., (-275, -60), 58.)
v11('market', (-170, 104, 190), (-130, 84, 150), 14., 10.5, (-182, 108), 50., (45., -18., 0.))
v11('lamps', (-172, 60, 230), (-130, 96, 260), 14., 20., (-184, 54), 54., (30., 12., 6.))


def _army():
    """a convoy of the army: first only dust on the horizon, then the machines go by"""
    B = lambda: p.sub(unreal.DHConvoySubsystem)
    S = {}

    def call():
        B().clear()
        S['id'] = B().call('Empire', 520., 9)

    def first():
        S['was'] = (B().where_is(S['id']), now())

    def look(t):
        at = B().where_is(S['id'])
        if 'eye' not in S:
            v = (at - S['was'][0]) * (1. / max(now() - S['was'][1], .01))
            v.z = 0
            w = v.normal()
            e = at + w * v.length() * 19. + V(-w.y, w.x, 0) * 1500
            S.update(eye=V(e.x, e.y, d.ground(e.x, e.y) + 170), w=w, at=at)
            tell('%.0f cm/s' % v.length())
        S['at'] = S['at'] + (at + V(0, 0, 80) - S['at']) * .1
        return S['eye'], S['at'], mix(54, 26, ease((S['at'] - S['eye']).length(), 3000, 16000)), 0
    return dict(hour=9.8, begin=[(2.4, stand(-26000., -40000., 0.)), (4., call), (6., first)], wait=2., long=26., cam=look)


C['v8_army'] = _army


# ---------------------------------------------------------------- video 1, by the numbers of its storyboard of 26 December. dev, that day: "You don't need to do tests, filming can start" and "Yes, use the filming doc as a reference too"
# Places were tried out first with ArtCollection/Tools/trailer_plan.py. Shots 10, 12, 19 and 20A have no camera of their own: they are the game's own view, without the display.
def seen(eye_, to, fov, go=None, tilt=None, soft=None):
    """a camera on a stand; eye_ and to in metres off the map and cm above the ground; go(t): how far it has moved, a V in cm; tilt(t): degrees it looks up instead of to"""
    S = {}

    def cam(t, *_):
        if not S:
            S.update(e=gm(*eye_), to=gm(*to))
        e = S['e'] + (go(t) if go else V())
        if tilt:
            r = unreal.MathLibrary.find_look_at_rotation(S['e'], S['to'])
            return e, e + way(r.yaw, tilt(t)) * 5000, fov, 0
        return e, S['to'], fov, 0
    return cam


def watch(eye_, fov, up=60., soft=.08):
    """a camera on a stand that turns after whoever moves"""
    S = {}

    def cam(t, at, y):
        if not S:
            S.update(e=gm(*eye_), to=at)
        S['to'] = S['to'] + (at + V(0, 0, up) - S['to']) * soft
        return S['e'], S['to'], fov, 0
    return cam


M100 = lambda *q: tuple(v * 100. for v in q)


def back(x, y, yaw, m, right=0.):
    a = math.radians(yaw)
    return x - m * math.cos(a) - right * math.sin(a), y - m * math.sin(a) + right * math.cos(a)


def along(path, near=3500.):
    """each: the speeder keeps to a way of points in metres, as if somebody steered it"""
    q = [M100(*w) for w in path]
    S = {'i': 0}

    def each(t):
        car = p.me()
        at, r = car.get_actor_location(), car.get_actor_rotation()
        while S['i'] < len(q) - 1 and math.hypot(q[S['i']][0] - at.x, q[S['i']][1] - at.y) < near:
            S['i'] += 1
        x, y = q[S['i']]
        off = (math.degrees(math.atan2(y - at.y, x - at.x)) - r.yaw + 180) % 360 - 180
        b = car.root_component
        w = b.get_physics_angular_velocity_in_degrees()
        want = max(min(off * 1.6, 38.), -38.)
        S['w'] = S.get('w', 0.) + (want - S.get('w', 0.)) * .08
        b.set_physics_angular_velocity_in_degrees(V(w.x, w.y, S['w']))
    return each


def beast(kind, at, yaw, cam, long, hour, speed=0., when=0., her=None, look=0., keys=(), **more):
    """a machine that goes by itself (nobody in it), she stands where 'her' says, or far off; cam(t, middle of the machine, yaw)"""
    def f():
        def bring():
            p.bench().set_ai(False)
            m = p.bench().spawn_mech(d.KIND[kind], 2)
            m.set_actor_location_and_rotation(V(at[0] * 100, at[1] * 100, d.ground(at[0] * 100, at[1] * 100) + m.capsule_component.get_scaled_capsule_half_height() + 20), unreal.Rotator(roll=0, pitch=0, yaw=yaw), False, True)
            m.duel.set_editor_property('bPuppet', True)
            F['m'] = m

        def each(t):
            if speed and t >= when and F.get('m'):
                m = F['m']                                     # nobody in it: its orders are wiped before it reads them, so the way it already goes is kept up instead
                c, w_ = m.character_movement, way(yaw) * m.get_editor_property('march_speed') * speed * ease(t, when, when + 1.2)
                c.set_editor_property('velocity', V(w_.x, w_.y, c.get_editor_property('velocity').z))
        w = Follow(lambda: F.get('m'), .3, .6)
        own = dict(more)

        def view(t):
            a, y = w()
            return cam(t, a, y)
        if more.get('camup'):
            own['camup'] = lambda t: more['camup'](t, *w())
        h = her or (at[0] - 60, at[1] - 60)
        return dict(own, hour=hour, begin=[(2.0, p.on_foot), (2.6, stand(h[0] * 100, h[1] * 100, look)), (3.6, bring)], wait=3., keys=list(keys), long=long, each=each, cam=view)
    return f


up_ = lambda f: lambda t: V(0, 0, f(t))
N = (-2440., -800.)
RIM = (-1037., 247.2)
Y1 = math.degrees(math.atan2(N[1] - RIM[1], N[0] - RIM[0]))
E1 = back(*RIM, Y1, 45., 7.)
C['s01'] = foot(seen(E1 + (100,), back(*E1, Y1 - 4.4, -1500.) + (900,), 24, up_(lambda t: 200 * ease(t, 6, 14))), Y1, 17., 6.68, M100(*RIM), [],
                camup=seen(back(*RIM, Y1, 45., 1.) + (70,), N + (-2600,), 9.5, up_(lambda t: 150 * ease(t, 6, 14))))
C['s02'] = drive(watch((-2200, -300, 6000), 46, 0.), -160, RIDE, 14., 6.9, M100(-2235, -335))
C['s03'] = drive(lambda t, at, y: (gm(-2130, -560, 60), at + V(0, 0, 40), mix(40, 58, 1 - ease((at - gm(-2130, -560, 60)).length(), 900, 7000)), 0), -55, RIDE, 13., 6.75, M100(*back(-2130, -560, -55, 233., .5)))      # it comes from where the needle is not
C['s04'] = still((-450, 20, 190), (1400, 30, 0, 34100), 14., 7.25, (-470, -20), 50., (45., 0., 0.))


def _choice():
    """she goes past the camera to a parked speeder, looks at the needle and gets on"""
    at = (-1905., -700.)
    w = math.degrees(math.atan2(N[1] - at[1], N[0] - at[0]))
    car, her = back(*at, w, -5.2, 1.6), back(*at, w, 4., -1.2)

    def bring():
        p.bench().set_ai(False)
        F['v'] = p.bench().spawn_vehicle(1)
        F['v'].set_actor_location_and_rotation(gm(*car, 120), unreal.Rotator(roll=0, pitch=0, yaw=w + 62), False, True)
    go_ = math.degrees(math.atan2(car[1] - her[1], car[0] - her[0]))
    return dict(hour=7.75, begin=[(2.0, p.on_foot), (2.6, stand(her[0] * 100, her[1] * 100, go_)), (3.4, bring), (5., stand(her[0] * 100, her[1] * 100, go_))], wait=3., long=15.,
                keys=[('W+LeftControl', .1, 4.4)], do=[(7.5, lambda: F['v'].board(p.pc()))], cam=seen(at + (130,), N + (4200,), 46, lambda t: way(w + 90) * 40 * ease(t, 8, 13)))


C['s05'] = _choice
S06, W06 = (-2150., 1890.), 140.                             # a flat back of a dune with nothing but sky behind it (found in the height data)
_foot = lambda fov: lambda t, at=None, y=None: (gm(*S06) + V(0, 0, 45), gm(*S06) + way(W06) * 1400 + V(0, 0, 420 + 250 * ease(t, 3, 7) - 300 * ease(t, 8, 12)), fov, 0)
C['s06'] = beast('Castellan', back(*S06, W06, 16., 4.), W06, _foot(76), 14., 8.5, .55, .8, back(*S06, W06, -9., -3.), W06, camup=_foot(64))
C['s07'] = still((-1354, 1050, 150), (-1290, 1560, 2500), 16., 9., (-1380, 1010), 50., (-85., 0., 0.))
_armour = lambda out, fov: lambda t, at, y: (beside(at, y, mix(330, 470, ease(t, 3, 13)) * out, mix(330, 260, ease(t, 3, 13)) * out, mix(-150, 430, ease(t, 3, 13))), beside(at, y, 30, mix(180, 20, ease(t, 3, 13)), mix(-160, 470, ease(t, 3, 13))), fov, 0)
C['s08'] = beast('Tollkeeper', (-20., -400.), 200, _armour(1., 36), 16., 9.33, camup=_armour(1.5, 38))
C['s09'] = drive(seen((-2030, 1830, 55), (-1990, 1830, 700), 50), 90, RIDE, 14., 9.66, M100(*back(-2006, 1830, 90, 160.)))
C['s10'] = drive(None, -51, RIDE, 40., 10., (-300000., -10000.), each=along([(-2930, -150), (-2880, -290), (-2760, -400), (-2700, -540), (-2590, -640), (-2440, -790)], 4500.))
def _rib(z, fov):
    return seen((-3045, 1165, 170), (-3035, 1230, z), fov, lambda t: V(-230. * max(t - 5., 0.), 0, 0))


# the speeder comes past the camera on the right and goes away to the left, between the camera and the foot of the leg (22 m off, 4 m to the left)
C['s11'] = drive(_rib(2300, 65), 45, [('W+LeftShift', 2.4, 30.)], 20., 10.75, M100(*back(-3045, 1165, 45, 15., 5.3)), camup=_rib(1500, 58))
ROAD = [(-2300, -600), (-2080, -520), (-1900, -430), (-1720, -330), (-1570, -230), (-1450, -130), (-1400, 60), (-1410, 260), (-1420, 500)]
C['s12'] = drive(None, 20, RIDE, 30., 12.5, M100(-2330, -611), each=along(ROAD))
S13 = (-1296., 1160.)
Y13 = math.degrees(math.atan2(1545 - S13[1], -1240 - S13[0]))
C['s13'] = beast('Castellan', (-1304., 1618.), -90, seen(S13 + (180,), (-1275, 1560, 0, -1700.), 50), 15., 14., .5, .1, back(*S13, Y13, -8., -2.2), Y13)
W14 = -25.73 + 180.
C['s14a'] = foot(seen(back(*N, W14 + 180., 400.) + (60,), N + (4700,), 52), W14 + 180., 18., 15.5, M100(*back(*N, W14 + 180., 383., 1.6)), [('W+LeftControl', .1, 60.)],
                 camup=seen(back(*N, W14 + 180., 400.) + (60,), N + (4100,), 17.5))
W14B = -23.5
C['s14b'] = foot(seen(back(*N, W14B, -42.) + (30,), N + (0,), 85, None, lambda t: mix(18, 74, ease(t, 4, 14))), W14B + 180., 17., 15.67, M100(*back(*N, W14B, -38., 1.2)), [])
W15 = (-3265., -622.)
EYE15 = back(*W15, 10., 160.)
Z15 = math.degrees(math.atan2(W15[1] - EYE15[1], W15[0] - EYE15[0]))


def _water(t, at, y):
    e = gm(*back(*W15, 10., mix(160., 128., ease(t, 0, 9))), mix(110, 210, ease(t, 4, 10)))
    return e, gm(*N, mix(1500, 0, ease(t, 3, 10))), 48, 0


C['s15'] = foot(_water, Z15, 21., 16.1, M100(*back(*W15, 10., 152., 1.5)), [('W', .1, 17.)])


def _palms():
    """raiders cross the horizon, seen out of the shade of an oasis"""
    c = _convoy()
    B = lambda: p.sub(unreal.DHConvoySubsystem)
    S = {}

    def call():
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-4, yaw=0))
        B().clear()
        S['id'] = B().call('Raiders', 330., 7)

    def look(t):
        at = B().where_is(S['id'])
        if 'eye' not in S:
            S['eye'], S['at'] = gm(-3216, -636, 170), at
        S['at'] = S['at'] + (at - S['at']) * .06
        return S['eye'], S['at'] + V(0, 0, 200), 26, 0
    return dict(c, hour=16.33, begin=[(2.4, stand(-321000., -63000., 0.)), (4., call), (4.4, lambda: tell(B().report()))], wait=5., long=16., cam=look, do=[(5, lambda: tell(B().report()))])


C['s16'] = _palms


def _wall(first):
    def f():
        """17: the wall comes and swallows a mech; 18: inside it"""
        me = Follow(p.me, .3, .6)
        face = 74.9 - 180.                                   # it comes from there (dh_storm_test)

        def look(t):
            at, _ = me()
            if first:
                return at - way(face) * 2600 + way(face - 90) * 700 + V(0, 0, -390), at + way(face) * 1500 + way(face - 90) * 500 + V(0, 0, 420), 62, 0
            return at + way(face + 58) * 3000 + V(0, 0, -330) + hand(t, 9), at + V(0, 0, 230), 46, 0

        def up(t):
            at, _ = me()
            return at - way(face) * 2600 + V(0, 0, -390), at + way(face) * 1500 + V(0, 0, 1050), 38, 0
        return dict(hour=16.75, begin=in_mech('Castellan', M100(0, -400), face) + [(8., lambda: p.cmd('dh.Storm 1 %d' % (1300 if first else 60)))], wait=3. if first else 8., long=52. if first else 11., cam=look, camup=up if first else None,
                    keys=[('W', 38. if first else .2, 40.)], do=[(i, lambda: tell(str(p.sub(unreal.DHSkySubsystem).report())[:160])) for i in range(1, 52, 4)])
    return f


C['s17'], C['s18'] = _wall(True), _wall(False)
C['s19'] = dict(hour=17.33, begin=[(2.0, p.on_foot), (2.6, stand(86400., 3000., 0.))], wait=8., long=26., keys=[('W+LeftControl', .1, 60.)])
BAZ = [(-89.5, 79.1), (-100.3, 84.0), (-111.0, 89.3), (-121.4, 95.1), (-131.4, 101.4), (-141.1, 108.3), (-150.3, 115.8), (-159.2, 123.7)]


S_ = {}


def _market():
    """she walks Bazaar Street, stops once at a stall and goes on"""
    q = [M100(*CITY(*w)) for w in BAZ]
    S = {'i': 1}

    def each(t):
        at = p.me().get_actor_location()
        while S['i'] < len(q) - 1 and math.hypot(q[S['i']][0] - at.x, q[S['i']][1] - at.y) < 450:
            S['i'] += 1
        w = math.degrees(math.atan2(q[S['i']][1] - at.y, q[S['i']][0] - at.x))
        r = p.pc().get_control_rotation()
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-3, yaw=r.yaw + ((w - r.yaw + 180) % 360 - 180) * .03))
    return dict(hour=S_.get('hour', 17.67), begin=[(2.0, p.on_foot), (2.6, stand(q[0][0], q[0][1], 154.))], wait=10., long=24., each=each, keys=[('W+LeftControl', .1, 9.), ('W+LeftControl', 13., 30.)])


C['s20a'] = _market
C['s21'] = still((120, -350, 500), (1400, 30, 0, 7800), 16., 17.8, (100, -330), 44., clock=(17.83, 19.17))
C['s22'] = still((-1781, -140, 170), (1400, -112, 0, 18500), 21., 20.5, (-1830, -150), 26., (-42., 0., 0.))
W23 = math.degrees(math.atan2(200., -330.)) + 9.
C['s23'] = drive(seen((-2700, 1050, 950), back(-2700, 1050, W23, -300.) + (2150,), 46, up_(lambda t: 350 * ease(t, 3, 13))), W23, [('W', .1, 30.)], 17., 21.5, M100(*back(-2700, 1050, W23, -9.)))


# ---------------------------------------------------------------- the second cut of trailer 1 (dev, 26 December, 03:01): more of the world, machines from below, few and clear blows
def clouds(add):
    """pushes the painted clouds on by so many seconds of wind"""
    for a in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.Actor):
        try:
            v = a.get_editor_property('WindTime')
        except Exception:
            continue
        a.set_editor_property('WindTime', v + add)
        return tell('clouds at %.0f' % (v + add))


def _scan():
    """shot 1 with the clouds pushed on two minutes of wind each second: when is the sun free?"""
    c = C['s01']()
    c['each'] = lambda t: clouds(4.)
    return dict(c, long=30.)


C['s01scan'] = _scan
CANYON = [(-1690, -620), (-1640, -520), (-1555, -420), (-1490, -320), (-1430, -220), (-1400, -100), (-1440, 20), (-1420, 200), (-1400, 500)]
# through the canyon beside the speeder, the wall behind it streams by
C['t_canyon'] = drive(lambda t, at, y: (beside(at, y, mix(820, 250, ease(t, 1, 7)), mix(-620, -480, ease(t, 0, 6)), 5) + hand(t, 8), beside(at, y, 120, 0, 45), 62, 1.5 * math.sin(t * .8)), 58, RIDE, 9., 13., M100(-1700, -650), each=along(CANYON))
# it comes round the rock and is past, the camera on the sand
C['t_past'] = drive(watch((-1537, -404, 70), 62, 50., .3), 58, RIDE, 9., 13., M100(-1700, -650), each=along(CANYON))
# from before and above, the walls on both sides
C['t_gorge'] = drive(lambda t, at, y: (beside(at, y, -1500 + 300 * ease(t, 0, 6), 260, mix(520, 260, ease(t, 0, 6))) + hand(t, 8), beside(at, y, 1800, 0, 100), 66, 0), 58, RIDE, 9., 13., M100(-1700, -650), each=along(CANYON))
# raiders behind her, the needle and the sun ahead
C['t_hunt'] = lambda: _hunt((-345000., -84000.), 17.5, lambda t, at, y: (at + way(180 + mix(-14, 24, ease(t, 0, 8))) * mix(1150, 800, ease(t, 0, 7)) + V(0, 0, mix(40, 130, ease(t, 1, 7))) + hand(t, 10), at + V(600, 0, 110), 46, 0))
C['t_huntside'] = lambda: _hunt((-345000., -84000.), 17.5, lambda t, at, y: (at + V(mix(900, 300, ease(t, 0, 7)), -1000, 10) + hand(t, 10), at + V(-350, 0, 50), 56, 0))
FIGHT = M100(-1434, -270)
C['t_rush'] = pair('Castellan', 'Tollkeeper', 3300, lambda t, m, a, b: (m + way(mix(75, 92, ease(t, 0, 5))) * max(1500., (a - b).length() * .95 + 950.) + V(0, 0, -360) + hand(t, 8), m + V(0, 0, 130), 60, 0),
                   [(.6, lambda: [q.duel.bid('strike', 2.2) for q in (M['a'], M['b'])]), (3.2, lambda: M['a'].duel.bid('mash', 2.))], 6.5, 13., clash=1, at=FIGHT)
C['t_blows'] = pair('Castellan', 'Thresher', 330, lambda t, m, a, b: (m + way(82 + 26 * ease(t, 0, 6)) * mix(1900, 1600, ease(t, 0, 5)) + V(0, 0, -350 + 60 * ease(t, 2, 6)) + hand(t, 8), m + V(0, 0, 130), 56, 0),
                    [(.4, lambda: M['a'].duel.bid('strike', 1.6)), (2.2, lambda: M['b'].duel.bid('heavy', 1.)), (3.4, lambda: M['a'].duel.bid('strike', 2.4))], 6.5, 13., at=FIGHT)
C['t_finish'] = pair('Castellan', 'Tollkeeper', 600, lambda t, m, a, b: (m + way(80 + 28 * ease(t, 0, 6)) * mix(2300, 1650, ease(t, 0, 4)) + V(0, 0, -360 + 60 * ease(t, 1, 6)) + hand(t, 7), m + V(0, 0, 130), 52, 0),
                     [(.5, lambda: M['a'].duel.bid('execute', .5))], 7.5, 13., at=FIGHT)
# parts of a machine: foot, blade hand, cannons and head, three stands in one take
PARTS = [(4., (330, 360, -400), (-20, 60, -330), 38), (8., (420, 330, -120), (60, 190, -60), 30), (13., (520, -420, 60), (0, -40, 330), 32)]


def _parts(t, at, y):
    i = next((i for i, q in enumerate(PARTS) if t < q[0]), 2)
    _, e, to, fov = PARTS[i]
    s = t - (PARTS[i - 1][0] if i else 0.)
    return beside(at, y, e[0], e[1], e[2] + 14 * s), beside(at, y, to[0], to[1], to[2] + 22 * s), fov, 0


C['t_parts'] = beast('Castellan', (2620., -300.), 100, _parts, 13., 16.9, .35, 0.)
C['t_partst'] = beast('Tollkeeper', (2620., -300.), 100, _parts, 13., 16.9, .35, 0.)
# engines at dusk from behind and below, the spires ahead
C['t_boost'] = walk('Castellan', lambda t, at, y: (beside(at, 0, mix(-1250, -1500, ease(t, 1, 6)), mix(-700, -350, ease(t, 1, 6)), mix(-380, -300, ease(t, 1.5, 6))) + hand(t, 8), at + V(150, 0, 40), 56, 0), 0, [('W+LeftShift', .8, 30.)], 7., 18.35, M100(2480, -300))
# the end: a machine and she before the whole sun, between the spires
SUN = -112.4 + (17.45 - 9.) / 12. * 160.
END = (2560., -300.)
C['t_end'] = beast('Castellan', back(*END, SUN, -75.), SUN + 90., seen(END + (60,), back(*END, SUN, -1000.) + (7000,), 20, lambda t: V(0, 0, 60 * ease(t, 2, 12))), 15., 17.45, 0., 0., back(*END, SUN, -52., -7.), SUN, [('W+LeftControl', 1., 60.)])
C['t_end2'] = beast('Castellan', back(*END, SUN, -110.), SUN + 180., seen(END + (75,), back(*END, SUN, -1000.) + (4600,), 14.5, lambda t: V(0, 0, 40 * ease(t, 2, 12))), 17., 17.45, 0., 0., back(*END, SUN, -44., -4.6), SUN, [('W+LeftControl', 1., 60.)])
# streets
C['t_market'] = lambda: dict(_market(), cam=_walks(300, -130, 12, 46), wait=6., long=14.)
C['t_marketside'] = lambda: dict(_market(), cam=_walks(60, -330, -10, 50), wait=6., long=14.)


def _walks(fwd, right, up, fov):
    me = Follow(lambda: p.me(), .2, .8)

    def cam(t):
        at, y = me()
        return beside(at, y, fwd, right, up) + hand(t, 4), beside(at, y, 0, 0, 22), fov, 0
    return cam


v11('tram2', (-262, -66, 260), (-228, -84, 1300), 14., 19.4, (-275, -60), 58.)


def _take(which, hour, at, cam, long=6.):
    """one blow from behind at a guard, both on one clock (av_take.py)"""
    def f():
        import dh_take_test as k
        import dh_interact_test as i
        from dh_sneak_test import stand as there, guard

        def spot():
            i.SPOT['at'] = V(at[0], at[1], d.ground(at[0], at[1]))
        return dict(hour=hour, begin=[(2.0, p.on_foot), (2.4, i.clear), (2.6, spot), (2.8, there(0, 0, 0)), (3.4, there(0, 0, 0)), (3.6, guard('t', 118, 0, 0)), (3.8, lambda: p.cmd('dh.Take ' + which)), (4.4, press('C'))], wait=1.2, long=long,
                    keys=[('F', .8, .15)], cam=lambda t: cam(t, V(at[0] + 60, at[1], d.ground(at[0], at[1]) + 90)))
    return f


for w_ in ('Hold', 'Kick', 'Throw'):
    C['t_' + w_.lower()] = _take(w_, 17.5, M100(2600, -300), lambda t, at: (at + way(205 + 6 * t) * 420 + V(0, 0, -30) + hand(t, 4), at + V(0, 0, 5), 44, 0))


def _wall2():
    c = C['s17']()
    old, S = c['cam'], {}

    def cam(t):
        if 'q' not in S:
            S['q'] = old(0.)
        return S['q']
    return dict(c, cam=cam, long=44., begin=c['begin'][:-1] + [(8., lambda: p.cmd('dh.Storm 1 1100'))], keys=[('W', 25., 40.)])


C['s17b'] = _wall2


def sky(v):
    """the painted clouds where they were at so many seconds of wind"""
    for a in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.Actor):
        try:
            a.get_editor_property('WindTime')
        except Exception:
            continue
        return a.set_editor_property('WindTime', v)


def _clear(k, v):
    f = C[k]

    def g():
        c = f()
        c['begin'] = list(c['begin']) + [(3.2, lambda: sky(v))]
        return c
    return g


C['s01'] = _clear('s01', 1090.)
# she runs to the brink and stops: the canyon opens
C['t_brink'] = foot(lambda t, at, y: (beside(at, y, mix(-330, -520, ease(t, 7, 12)), mix(150, 60, ease(t, 1, 9)), mix(-20, 150, ease(t, 7.5, 12.5))) + hand(t, 4), beside(at, y, 500, 0, mix(40, -10, ease(t, 7.5, 12.5))), mix(50, 60, ease(t, 7, 12)), 0), 180, 16., 16.4, M100(-988, 243), [('W', .1, 60.)], do=[(9.6, lambda: p.pc().set_ignore_move_input(True))])
# a machine walks past her; its foot comes down between the camera and the sun
P0 = (2560., -300.)
C['t_foot'] = beast('Castellan', back(*P0, SUN, 9., 2.6), SUN, lambda t, at, y: (gm(*P0) + V(0, 0, 38), gm(*back(*P0, SUN, -30.)) + V(0, 0, 330 + 700 * ease(t, 3, 8)), 62, 0), 12., 17.4, .5, .3, back(*P0, SUN, -7., -3.2), SUN)
C['t_foot2'] = beast('Castellan', back(*P0, SUN, -34., 2.2), SUN + 180., lambda t, at, y: (gm(*P0) + V(0, 0, 38), gm(*back(*P0, SUN, -30.)) + V(0, 0, 520 + 300 * ease(t, 2, 6)), 56, 0), 9., 17.4, .5, .3, back(*P0, SUN, -7., -3.2), SUN)


def _dusk(k):
    f = C[k]
    return lambda: dict(f(), hour=18.45)


C['t_market'], C['t_marketside'] = _dusk('t_market'), _dusk('t_marketside')

# ---------------------------------------------------------------- the empty site of Veyra (V14), before anything stands there: eyes where the plan has them, so that the same pictures can be taken again later
C['v14_turn'] = still((-400, 2210, 170), (-150, 1800, 1200), 16., 10.2, (-430, 2235), 62.)                           # what the arrival shall show
C['v14_road'] = still((-560, 2090, 170), (-200, 1840, 1500), 14., 9.2, (-590, 2110), 54., (40., 25., 0.))            # the resting place at the road
C['v14_down'] = still((-150, 1560, 200), (-150, 2120, 600), 14., 17.5, (-170, 1530), 62., (0., 60., 6.))             # from the upper gate down into the valley
C['v14_air'] = still((-420, 2330, 14000), (-140, 1840, 0), 18., 16.2, (-430, 2360), 50., (420., 0., 0.))             # the whole slope, from the height of the great tower
C['v14_day'] = still((-250, 2260, 900), (-140, 1830, 1500), 26., 6., (-270, 2290), 60., clock=(6.2, 20.4))           # one day over the slope

# hundreds of roofs in the last sun round the foot of the great tower (shot 20B), and the same with lit windows
C['s20b'] = still(CITY(-300, 95) + (2600,), CITY(0, 0) + (0, 4300), 14., 17.83, CITY(-330, 60), 56., (0., -45., 0.))
C['s20bn'] = still(CITY(-300, 95) + (2600,), CITY(0, 0) + (0, 4300), 14., 19.5, CITY(-330, 60), 56., (0., -45., 0.))
