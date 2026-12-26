"""Short films of a clash as the player sees it.
    import dh_clash_film as f; f.film('a')      every picture of the game, one thirtieth of a second apart, however long each takes to write
                               f.sound('a')     the same scene again in real time, only its sound (her own songs are off)
a: rushes in, clashes, wins, strikes after. b: boosts out of a clash with the Thresher. c, d, e: breaks a guard and ends it: the Castellan, the Thresher, the Tollkeeper.
Pictures: Saved/Screenshots/WindowsEditor/film_<scene>_*.png, sound: Saved/BouncedWavFiles/sound/film_<scene>.wav. cf_film.py makes the mp4."""
import ctypes
import glob
import json
import os
import time
import unreal
import dh_play as p
import dh_duel_test as d
import dh_sound_test as snd
import dh_window_test as win

FPS = 30
SHOTS = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + 'Screenshots/WindowsEditor/'
FOE = {'a': ('Tollkeeper', 3300), 'b': ('Thresher', 3300), 'c': ('Tollkeeper', 330), 'd': ('Castellan', 330), 'e': ('Carillon', 330)}
HERO = {'d': 'Thresher', 'e': 'Tollkeeper'}
LONG = {'a': 7.0, 'b': 6.0, 'c': 9.2, 'd': 9.2, 'e': 9.2}
F = {}


def fixed(on):
    """every picture is one thirtieth of a second of the game, and the steps of the test follow the game's clock"""
    s = p.world().get_world_settings()
    s.set_editor_property('min_undilated_frame_time', 1.0 / FPS if on else .0005)
    s.set_editor_property('max_undilated_frame_time', 1.0 / FPS if on else .4)
    if on:
        p.R['from'] = unreal.GameplayStatics.get_time_seconds(p.world()) - p.R['t']


def _window(small):
    U = win.U
    if small:
        h = win._mine()
        r = (ctypes.c_long * 4)()
        F.update(h=h, zoomed=bool(U.IsZoomed(h)))
        if F['zoomed']:
            U.ShowWindow(h, 9)
        U.GetWindowRect(h, r)
        F['rect'] = tuple(r)
        U.SetWindowPos(h, None, r[0], r[1], 1616, 939, 0x0014)
    elif F.get('h'):
        a = F['rect']
        U.SetWindowPos(F['h'], None, a[0], a[1], a[2] - a[0], a[3] - a[1], 0x0014)
        if F['zoomed']:
            U.ShowWindow(F['h'], 3)


def _scene(k, pictures):
    M = d.M
    foe, hulls = FOE[k]
    F.update(n=0, on=False, step=0, met=0, t0=0, was='')

    def seat():
        c = getattr(p.me(), 'capsule_component', None)
        p.me().set_actor_location(unreal.Vector(d.AT[0], d.AT[1], d.ground(*d.AT) + (c.get_scaled_capsule_half_height() if c else 100) + 30), False, True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-3, yaw=0))

    def there():
        m = p.bench().spawn_mech(d.KIND[foe], 1)
        x, y = p.me().get_actor_location().x + 700 + hulls, p.me().get_actor_location().y
        m.set_actor_location_and_rotation(unreal.Vector(x, y, d.ground(x, y) + m.capsule_component.get_scaled_capsule_half_height() + 20), unreal.Rotator(roll=0, pitch=0, yaw=180), False, True)
        m.duel.set_editor_property('bPuppet', True)
        M.update(a=p.me(), b=m)
        d.near(p.me(), m, hulls)
        p.bench().set_invulnerable(k in 'ab')
        if k in 'cde':
            h = m.health
            h.set_editor_property('health', h.max_health * .6)          # hurt already, as it is after a fight

    def now():
        return unreal.GameplayStatics.get_time_seconds(p.world())

    def begin():
        F.update(on=True, t0=now(), wall=time.time(), n0=0)

    def tell(what):
        d.tell('%.2f in the film: %s' % (now() - F['t0'], what))

    def hold(keys, secs):
        # a held key counts the wall's seconds; while filming a thirtieth of the game's lasts as long as a picture takes to write
        n = secs * FPS * (time.time() - F['wall']) / max(F['n'] - F.get('n0', 0), 1) if pictures else secs
        d.tell('%s held %.1f s of the wall' % (keys, n))
        return p.key(keys, n)

    def tick(dt):
        if not p.world():
            unreal.unregister_slate_post_tick_callback(F.pop('tick'))
            return
        if not F['on'] or not M:
            return
        t = now() - F['t0']
        if pictures and t < LONG[k]:
            p.cmd('shot showui filename=film_%s_%04d' % (k, F['n']))
            F['n'] += 1
            if F['n'] == 6:                                  # the first pictures take far longer than the others
                F.update(wall=time.time(), n0=6)
        a, b = M['a'], M['b']
        s = d.state('a')
        if s != F.get('was'):
            tell('%s against %s' % (s, d.state('b')))
            F['was'] = s
        gap = (a.get_actor_location() - b.get_actor_location()).length() if b else 0
        if b and k in 'ab' and s != 'CLASH' and (F['step'] < 3 or F['step'] == 5 or (k == 'b' and F['step'] == 4 and t > F['met'] + .3)):
            eye = unreal.GameplayStatics.get_player_camera_manager(p.world(), 0).get_camera_location()
            to = unreal.MathLibrary.find_look_at_rotation(eye, b.get_actor_location() + unreal.Vector(0, 0, 60))
            p.pc().set_control_rotation(unreal.MathLibrary.r_interp_to(p.pc().get_control_rotation(), to, 1.0 / FPS if pictures else dt, 9.0))
        if k in 'ab':
            if F['step'] == 0 and t > .5:
                hold('W+LeftShift', .62)()
                F['step'] = 1
            elif F['step'] == 1 and gap < 2350:
                a.duel.bid('strike', .4)
                b.duel.bid('strike', .4)
                F.update(step=2, met=t)
                tell('both strike, %.0f apart' % gap)
            elif F['step'] == 2 and s != 'CLASH' and t < F['met'] + 1.5:
                if gap < 1000:                               # not on a chance: tried until they hold each other
                    v = a.get_velocity().length()
                    a.duel.bid('lock', max(v, 900))
                    tell('%.0f apart, %.0f cm/s, ground %s %s, now %s' % (gap, v, a.character_movement.is_moving_on_ground(), b.character_movement.is_moving_on_ground(), d.state('a')))
            elif F['step'] == 2:
                F.update(step=3, met=t)
            elif F['step'] == 3:
                if k == 'a' and s == 'CLASH':
                    a.duel.bid('mash', .3)
                if k == 'b' and t > F['met'] + .27:
                    hold('A+LeftAlt', .12)()
                    F.update(step=4, met=t)
                if k == 'a' and s != 'CLASH' and t > F['met'] + .6:
                    F.update(step=4, met=t)
            elif F['step'] == 4 and t > F['met'] + (.55 if k == 'a' else .7):
                if k == 'a':
                    a.duel.bid('strike', 1.2)
                else:
                    hold('LeftMouseButton', 1.6)()
                F['step'] = 5
        else:
            if F['step'] == 0 and t > .5:
                b.duel.bid('guard', 3.2)
                hold('E', 1.2)()
                F.update(step=1)
            elif F['step'] == 1 and d.state('b') == 'BROKEN':
                b.health.set_editor_property('health', min(b.health.health, b.health.max_health * .3))
                F.update(step=2, met=t)
            elif F['step'] == 2 and t > F['met'] + .5:
                hold('E', .2)()
                F['step'] = 3
    s = [(.2, lambda: p.cmd('DisableAllScreenMessages')), (.3, lambda: p.cmd('dh.Music 0')), (.4, lambda: p.cmd('dh.DuelReload')), (2.4, seat), (3.4, p.board(d.KIND[HERO.get(k, 'Castellan')])), (5, seat), (5.2, there), (6.4, p.look_at(lambda: M['b'], 100)), (6.5, d.clash(0 if k in 'cde' else 1))]
    if pictures:
        s += [(6.9, lambda: fixed(True))]
        s += [(8, begin)]
    else:
        s += snd.tape('film_' + k, LONG[k])(8) + [(8, begin)]
    s += [(8 + LONG[k] + .2, lambda: F.update(on=False)), (8 + LONG[k] + .3, lambda: fixed(False)), (8 + LONG[k] + .4, lambda: tell('%d pictures' % F['n'])), (8 + LONG[k] + .5, d.clash(-1)), (8 + LONG[k] + .6, lambda: p.cmd('EnableAllScreenMessages')), (8 + LONG[k] + .7, lambda: _window(False)), (8 + LONG[k] + 1, M.clear)]
    M.clear()
    if pictures:
        for f in glob.glob(SHOTS + 'film_%s_*' % k):
            os.remove(f)
    _window(True)
    F['tick'] = unreal.register_slate_post_tick_callback(tick)
    d.w.go(sorted(s, key=lambda x: x[0]))


def film(k):
    _scene(k, True)


def sound(k):
    _scene(k, False)


DATA = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()) + 'DragonsHeaven/Data/mechduel.json'


def views(ways, foes=('Tollkeeper', 'Thresher'), at=(.75, 1.4, 2.1)):
    """the same clash looked at in several ways: ways is a list of rules to change (ViewTurn, PointAside and so on), only for this test.
    Pictures: view_<way>_<foe>_<moment>"""
    old = open(DATA, encoding='utf-8').read()
    M = d.M

    def rule(way):
        def f():
            j = json.loads(old)
            j['Rules'].update(way)
            open(DATA, 'w', encoding='utf-8', newline='').write(json.dumps(j))
            p.cmd('dh.DuelReload')
        return f

    def back():
        open(DATA, 'w', encoding='utf-8', newline='').write(old)
        p.cmd('dh.DuelReload')

    def seat():
        p.me().set_actor_location(unreal.Vector(d.AT[0], d.AT[1], d.ground(*d.AT) + p.me().capsule_component.get_scaled_capsule_half_height() + 30), False, True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-6, yaw=0))

    def there(foe):
        def f():
            if M.get('b'):
                M['b'].destroy_actor()
            m = p.bench().spawn_mech(d.KIND[foe], 1)
            x, y = p.me().get_actor_location().x + 1080, p.me().get_actor_location().y
            m.set_actor_location_and_rotation(unreal.Vector(x, y, d.ground(x, y) + m.capsule_component.get_scaled_capsule_half_height() + 20), unreal.Rotator(roll=0, pitch=0, yaw=180), False, True)
            m.duel.set_editor_property('bPuppet', True)
            M.update(a=p.me(), b=m)
            d.near(p.me(), m, 330)
            p.bench().set_invulnerable(True)
        return f
    M.clear()
    s, t = [(2.4, lambda: p.me().set_actor_location(unreal.Vector(d.AT[0], d.AT[1], d.ground(*d.AT) + 150), False, True)), (3.4, p.board(d.KIND['Castellan'])), (4.5, d.clash(1))], 5.0
    for i, way in enumerate(ways):
        for foe in foes:
            s += [(t, rule(way)), (t, seat), (t + .1, there(foe)), (t + 1.5, p.look_at(lambda: M['b'], 60)), (t + 1.88, lambda: M['a'].duel.bid('lock', 1400)), (t + 1.9, lambda: d.tell(d.state('a'))), (t + 1.92, lambda: p.cmd('slomo 0.3'))]
            s += [(t + 1.9 + q, p.shot('view_%d_%s_%d' % (i, foe, n))) for n, q in enumerate(at)] + [(t + 1.9 + max(at) + .05, lambda: p.cmd('slomo 1'))]
            t += 5
    d.w.go(sorted(s + [(t, back), (t, d.clash(-1)), (t + .1, M.clear)], key=lambda x: x[0]))
