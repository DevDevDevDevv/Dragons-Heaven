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


def _whole():
    """F11 goes to and fro: again if the game does not fill the window"""
    w, h = p.pc().get_viewport_size()
    if abs(w - W) > 4:
        p.LOG.append('the game was %d x %d: F11 once more' % (w, h))
        press('F11')()


def _film(k, every, preset=None):
    c = C[k]() if callable(C[k]) else C[k]
    F.clear()
    F.update(k=k, n=0, on=False, next=0, free=0., log={})
    keys, do = c.get('keys', []), sorted(c.get('do', []), key=lambda s: s[0])
    F['do'] = 0

    def begin():
        h = p.pc().get_hud()
        if h:
            h.set_editor_property('show_hud', False)
        w, h = p.pc().get_viewport_size()
        tell('begins, %d x %d, hour %.2f' % (w, h, p.sub(unreal.DHSkySubsystem).get_hour()))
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
            n = secs * FPS * (time.time() - F['wall']) / max(F['n'], 1) if F['n'] > 8 else secs * (25 if every == 1 else 3)
            m = len(p.LOG)
            p.key(what, n)()
            if len(p.LOG) > m:                               # the one before has not let go yet: again with the next picture
                del p.LOG[m:]
            else:
                F.update(next=F['next'] + 1, free=time.time() + n)
                tell('%s for %.2f, %.0f cm/s' % (what, secs, p.me().get_velocity().length()))
        if F['n'] % every == 0:
            p.cmd('shot filename=tr_%s_%04d' % (k, F['n']))
        F['n'] += 1
        if F['n'] == 6:
            F.update(wall=time.time() - (time.time() - F['wall']) * .5)

    for f in glob.glob(cf.SHOTS + 'tr_%s_*' % k):
        os.remove(f)
    s = [(.2, lambda: p.cmd('DisableAllScreenMessages')), (.3, lambda: p.cmd('dh.Music 0')), (.4, lambda: p.cmd('dh.DaySpeed 0')), (.5, lambda: p.cmd('dh.Hour %s' % c.get('hour', 17.4))),
         (.6, lambda: p.bench().set_invulnerable(True)), (.7, lambda: p.bench().set_editor_property('bShowHealth', False)), (.8, lambda: p.sub(unreal.DHConvoySubsystem).set_editor_property('bQuiet', True)),
         (.9, lambda: p.sub(unreal.DHEncounterSubsystem).set_editor_property('bQuiet', True))]
    s += c['begin'] + [(3.1, _whole), (1.8, _fine(preset))]
    a = max(q[0] for q in c['begin']) + c.get('wait', 2.)
    e = a + c['long']
    s += [(a - .6, lambda: cf.fixed(True)), (a - .5, early), (a, begin), (e + .1, lambda: F.update(on=False)), (e + .2, lambda: cf.fixed(False)), (e + .3, lambda: tell('%d steps' % F['n'])), (e + .4, lambda: p.cmd('EnableAllScreenMessages')),
          (e + .45, _own), (e + .5, lambda: _size(False)), (e + .6, M.clear)]
    M.clear()
    _size(True)
    F['tick'] = unreal.register_slate_post_tick_callback(tick)
    go(sorted(s, key=lambda x: x[0]))


def take(k, every=1, preset=None):
    def f():
        _film(k, every, preset)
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
        return dict(more, hour=hour, begin=in_car(at, yaw, kind), wait=3., keys=keys, long=long, cam=look)
    return f


def walk(kind, cam, yaw, keys, long, hour=17.4, at=OPEN, **more):
    def f():
        me = Follow(p.me, .25, .6)

        def look(t):
            at_, y = me()
            return cam(t, at_, y)
        return dict(more, hour=hour, begin=in_mech(kind, at, yaw), wait=3., keys=keys, long=long, cam=look)
    return f


def pair(a, b, hulls, cam, do, long, hour=17.4, yaw=0., clash=0, puppets=True):
    """a friend and an enemy face to face; cam(t, middle, a, b)"""
    def f():
        fa, fb = Follow(lambda: M.get('a'), .3), Follow(lambda: M.get('b'), .3)

        def look(t):
            x, y = fa()[0], fb()[0]
            return cam(t, (x + y) * .5, x, y)
        s = [(2.4, d.away), (2.6, d.clash(clash)), (3.0, d.put(a, b, hulls=hulls, puppets=puppets))]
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


def _hunt():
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
        a = mix(10, 38, ease(t, 0, 8))
        return at + way(180 + a) * mix(1200, 850, ease(t, 0, 7)) + V(0, 0, mix(50, 190, ease(t, 1, 7))) + hand(t, 10), at + V(500, 0, 60), 48, 0
    return dict(hour=17.6, begin=in_car(OPEN, 0.) + [(9., men), (9.4, lambda: p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-4, yaw=180)))], wait=3., keys=[('W', .1, 5.2), ('W+LeftShift', 5.6, 30.)], long=9., cam=look, do=[(i, lambda: tell(B().report())) for i in (2, 5, 8)])


C['hunt'] = _hunt

# ---- machines
C['rise'] = walk('Castellan', lambda t, at, y: (beside(at, 180, 950, 330 - 200 * ease(t, 0, 6), mix(-480, 330, ease(t, .3, 6))) + hand(t, 4), at + V(0, 0, mix(-420, 330, ease(t, .3, 5.5))), 50, 0), 180, [('W', .2, 5.)], 7., 17.5, (9000., -40000.))
C['boost'] = walk('Courser', lambda t, at, y: (beside(at, 90, mix(700, -900, ease(t, .5, 5)), -2100, mix(-250, 60, ease(t, 0, 5))) + hand(t, 10), at + V(0, 150, 40), 48, 0), 90, [('W+LeftShift', .3, 30.)], 6., 17.4, (-2000., -60000.))
C['boost2'] = walk('Courser', lambda t, at, y: (at + V(-2000, mix(900, -500, ease(t, .5, 5)), mix(-330, -100, ease(t, 0, 5))) + hand(t, 10), at + V(0, 150, 40), 48, 0), 90, [('W+LeftShift', .3, 30.)], 6., 17.3, (-2000., -60000.))
C['away'] = walk('Castellan', lambda t, at, y: (beside(at, 0, mix(-1500, -1900, ease(t, 1, 6)), 420, -330) + hand(t, 9), at + V(500, 0, 60), 58, 0), 0, [('W+LeftShift', .5, 30.)], 6., 18.6)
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
        return a + way(200 + 6 * t) * mix(3600, 2300, ease(t, 0, 8)) + V(0, 0, mix(700, 260, ease(t, 0, 7))), a + V(0, 0, 230), 48, 0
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
        return dict(more, hour=hour, begin=[(2.0, p.on_foot), (2.6, stand(at[0], at[1], yaw))] + more.get('men', []), wait=2.4, keys=keys, long=long, cam=look)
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


C['brawl'] = _brawl(['Raider', 'Raider', 'Bruiser', 'Raider', 'RaiderChief'], 17.4, OPEN, lambda t, at: (at + way(205 - 9 * t) * mix(620, 470, ease(t, 0, 6)) + V(0, 0, mix(-50, 40, ease(t, 2, 8))) + hand(t, 9), at + V(0, 0, 10), 48, 0))
C['brawlday'] = _brawl(['Raider', 'Bruiser', 'Raider', 'Heron', 'Raider', 'Bruiser'], 9.3, (2000., -52000.), lambda t, at: (at + way(150 + 12 * t) * 560 + V(0, 0, mix(150, -30, ease(t, 1, 6))) + hand(t, 9), at + V(0, 0, 10), 50, 0))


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

        def look(t):
            return cam(t, me()[0])
        return dict(hour=hour, begin=[(2.0, p.on_foot), (2.6, stand(at[0], at[1], 0.)), (3.2, lambda: ar.ar().grant(gun)), (3.5, ar.draw(gun)), (4.6, lay)], wait=1.6, long=long, each=each, cam=look, keys=keys)
    return f


C['shoot'] = _shoot('Courier', ['RaiderGun', 'RaiderShot', 'RaiderGun', 'RaiderGun', 'Raider'], 17.35, OPEN,
                    lambda t, at: (at + V(mix(-330, -230, ease(t, 0, 6)), mix(170, -150, ease(t, 1, 7)), 10) + hand(t, 6), at + V(700, 0, 30), 52, 0),
                    [('RightMouseButton+LeftMouseButton', .2, 2.2), ('RightMouseButton+LeftMouseButton+D', 2.6, 2.2), ('RightMouseButton+LeftMouseButton+A', 5., 3.)])
C['shootday'] = _shoot('Dromedary', ['RaiderGun', 'RaiderGun', 'RaiderShot', 'RaiderGun'], 9.3, (2000., -52000.),
                       lambda t, at: (at + V(mix(420, 300, ease(t, 0, 6)), mix(-330, 60, ease(t, .5, 7)), -20) + hand(t, 6), at + V(0, 0, 32), 46, 0),
                       [('RightMouseButton+LeftMouseButton', .2, 2.2), ('RightMouseButton+LeftMouseButton+A', 2.6, 2.2), ('RightMouseButton+LeftMouseButton+D', 5., 3.)])
