"""The last blow, given by every machine, as its pilot sees it and as somebody beside it does.
    import dh_execute_test as x; x.seen(('Castellan', 'Tollkeeper'))     the pilot's own view, a picture every 4/30 s
                                 x.side(('Castellan', 'Tollkeeper'))     two puppets from the side
                                 x.rules()                              only the checks, in real time: an open enemy, one that is nearly done for, one that stands too far off
Pictures: Saved/Screenshots/WindowsEditor/exe_<machine>_<nn>.png"""
import glob
import os
import time
import unreal
import dh_play as p
import dh_duel_test as d
import dh_clash_film as f

M = d.M
FOE = dict(Castellan='Tollkeeper', Tollkeeper='Carillon', Carillon='Tollkeeper', Courser='Theodolite', Thresher='Castellan', Theodolite='Courser')
F = {}


def _tick(every, frames):
    def tick(dt):
        if not p.world():
            unreal.unregister_slate_post_tick_callback(F.pop('tick'))
            return
        if not F.get('on') or not M.get('a') or not M.get('b'):
            return
        n = F['n']
        s = (d.state('a'), d.state('b'), M['b'].is_wrecked())
        if s != F.get('was'):
            d.tell('%s picture %d: %s' % (F['who'], n // every, s))
            F['was'] = s
        if n % every == 0 and n < frames:
            p.cmd('shot showui filename=exe_%s_%02d' % (F['who'], n // every))
        F['n'] += 1
        if F['n'] >= frames:
            F['on'] = False
    return tick


def _run(kinds, steps, every, frames, tag, each):
    for k in kinds:
        for old in glob.glob(f.SHOTS + 'exe_%s%s_*' % (tag, k)):
            os.remove(old)
    M.clear()
    F.clear()
    f._window(True)
    F['tick'] = unreal.register_slate_post_tick_callback(_tick(every, frames))
    s, t = [(.2, lambda: p.cmd('DisableAllScreenMessages')), (.3, lambda: p.cmd('dh.Music 0')), (2.4, d.away), (2.5, d.clash(0))], 3.4
    for k in kinds:
        s += [(t + a, b) for a, b in steps(k)]

        def begin(k=k):
            F.update(on=True, n=0, who=tag + k, was=None)
        s += [(t + each[0], begin), (t + each[0] + frames / 30.0 + .1, lambda k=k: d.say(M['b'].is_wrecked() and d.count('a', 'execute') > 0, '%s ends %s: executed %d' % (k, FOE[k], d.count('a', 'execute'))))]
        t += each[0] + frames / 30.0 + each[1]
    s += [(t, lambda: f.fixed(False)), (t + .1, d.clash(-1)), (t + .2, lambda: p.cmd('EnableAllScreenMessages')), (t + .3, lambda: f._window(False)), (t + .5, M.clear)]
    d.w.go(sorted(s, key=lambda x: x[0]))


def seen(kinds=tuple(FOE), gap=700, every=4, frames=172):
    """boarded, its enemy so far before it from hull to hull"""
    def steps(k):
        def there():
            if M.get('b'):
                M['b'].destroy_actor()
            me = p.me()
            me.set_actor_location(unreal.Vector(d.AT[0], d.AT[1], d.ground(*d.AT) + me.capsule_component.get_scaled_capsule_half_height() + 30), False, True)
            m = p.bench().spawn_mech(d.KIND[FOE[k]], 1)
            x, y = d.AT[0] + gap + 700, d.AT[1]
            m.set_actor_location_and_rotation(unreal.Vector(x, y, d.ground(x, y) + m.capsule_component.get_scaled_capsule_half_height() + 20), unreal.Rotator(roll=0, pitch=0, yaw=180), False, True)
            m.duel.set_editor_property('bPuppet', True)
            M.update(a=me, b=m)
            d.near(me, m, gap)
            p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-4, yaw=0))
        return [(0, lambda: f.fixed(False)), (.05, lambda: p.cmd('dh.DuelReload')), (.1, p.board(d.KIND[k])), (1.6, there), (2.9, p.look_at(lambda: M['b'], 80)), (3.0, lambda: f.fixed(True)), (3.2, lambda: M['a'].duel.bid('execute', .5))]
    _run(kinds, steps, every, frames, '', (3.15, .4))


def side(kinds=tuple(FOE), gap=600, every=4, frames=168, yaw=72):
    def steps(k):
        return [(0, lambda: f.fixed(False)), (.05, lambda: p.cmd('dh.DuelReload')), (.1, d.put(k, FOE[k], hulls=gap)), (1.7, p.view(around=d.Middle, yaw=yaw, dist=2300, high=240, up=60, fov=54)), (1.9, lambda: f.fixed(True)), (2.1, lambda: M['a'].duel.bid('execute', .5))]
    _run(kinds, steps, every, frames, 'side_', (2.05, .4))


def rules():
    def cases():
        a = M['a']
        return a
    def hurt(share):
        def g():
            h = M['b'].health
            h.set_editor_property('health', h.max_health * share)
        return g
    def one(name, a, b, gap, share, do, expect, wait=5.0):
        # b holds its guard and is broken by a heavy blow; then a strikes again
        return name, [(0, d.put(a, b, hulls=gap)), (1.7, hurt(share)), (1.8, d.mark('0')), (1.9, do), (wait + 1.9, lambda: d.say((d.since('0', 'a', 'execute') > 0) == expect and (M['b'].is_wrecked() or not expect), '%s: executed %d, wreck %s, health %.0f, %s' % (name, d.since('0', 'a', 'execute'), M['b'].is_wrecked(), d.hp('b'), d.state('a'))))], wait + 2.4
    def opened(share=None):
        def g():
            M['b'].duel.bid('guard', 3)
            M['a'].duel.bid('heavy', 1.4)
        return g
    s, t = [(.3, lambda: p.cmd('dh.Music 0')), (2.4, d.away), (2.5, d.clash(0))], 3.0
    for name, steps, long in (one('nearly done for, guard broken, struck again', 'Castellan', 'Tollkeeper', 330, 1.0, opened(), True, 8), one('whole, guard broken: no execution', 'Tollkeeper', 'Castellan', 330, 1.0, opened(), False, 3), one('not open: a plain blow', 'Courser', 'Tollkeeper', 330, .3, d.bid('a', 'strike', .4), False, 1.6)):
        if name.startswith('nearly'):
            # its guard is broken: now it is nearly done for, and a plain blow is asked for
            def last():
                d.tell('broken? %s' % d.state('b'))
                hurt(.3)()
                M['a'].duel.bid('strike', 1.2)
            steps = steps + [(2.4 + .2 * i, lambda: d.tell('%s %s, %.0f apart' % (d.state('a'), d.state('b'), (M['a'].get_actor_location() - M['b'].get_actor_location()).length()))) for i in range(20)] + [(3.9, last)]
        s += [(t + a, b) for a, b in steps]
        t += long
    d.w.go(sorted(s + [(t, d.clash(-1)), (t + .1, d.clear)], key=lambda x: x[0]))


seen.long = side.long = 200
rules.long = 60
