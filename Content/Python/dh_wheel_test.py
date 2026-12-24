"""The weapon wheel and the camera of a fight, tried in the game (DHWheel, DHAvocet).

    import dh_wheel_test as wh, dh_chain
    dh_chain.go([wh.wheel, wh.ride, lambda: wh.view(1), lambda: wh.view(4)])

wheel()     she is given every weapon; the wheel is turned and pressed by the mouse's own keys, and each weapon comes into her hand
ride()      the same in the saddle, where only firearms are on it
view(n)     n enemies: where the camera stands as they come nearer, on either shoulder, with a lock and beside a wall"""
import math
import unreal
import dh_play as p
import dh_watch_test as w
import dh_fight_test as f
from dh_storm_test import say

ALL = ('SalvageHook', 'SignalPistol', 'DustGun', 'Repeater', 'Reaver', 'WardStaff')


def of_game(cls):
    """a subsystem of the running game"""
    for o in unreal.ObjectIterator(cls):
        if isinstance(o.get_outer(), unreal.GameInstance) and o.get_outer() == unreal.GameplayStatics.get_game_instance(p.world()):
            return o


def wh():
    return p.sub(unreal.DHWheelSubsystem)


def arms():
    return p.me().get_component_by_class(unreal.DHArmsComponent)


def give(names=ALL):
    return lambda: say('given %s' % [(n, of_game(unreal.DHPlayerProgress).give_weapon(n)) for n in names])


def report(what=''):
    return lambda: say('%s wheel: %s' % (what, wh().report()))


def wheel(name='wh'):
    s = [(2.0, report('before')), (2.2, give()), (3.0, report('given')), (3.2, p.key('MouseScrollDown')), (3.7, report('one down')), (3.9, p.shot(name + '_0'))]
    t = 4.6
    for i in range(7):
        s += [(t, p.key('MouseScrollDown')), (t + .35, p.shot('%s_%d' % (name, i + 1))), (t + .4, report('down')), (t + .6, p.key('MiddleMouseButton')), (t + .85, p.shot('%s_t%d' % (name, i + 1))),
              (t + 1.5, report('taken')), (t + 1.55, p.shot('%s_h%d' % (name, i + 1)))]
        t += 2.1
    s += [(t, p.key('MouseScrollUp')), (t + .3, report('up')), (t + 3.4, report('left alone'))]
    w.go(s + [(t + 3.6, lambda: say('over'))])


def ride(name='wr'):
    s = [(2.0, give()), (2.4, lambda: say('vehicle %s' % p.bench().spawn_vehicle(1)))]
    w.go(s + [(6., lambda: say('over'))])


def behind(yaw=0., pitch=-6.):
    return lambda: p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=pitch, yaw=yaw))


def seen(what=''):
    return lambda: say('%s %s' % (what, p.me().report_view()))


def view(n=1, name=None, kind=0, dists=(420, 260, 170, 130), tall=1., ai=False, spread=40.):
    """they come nearer step by step; a picture of each"""
    name = name or 'vw%d' % n
    s = [(3.0, p.on_foot), (4.0, f.stage(n, dists[0])), (4.6, f.place(dists[0], spread)), (5.0, behind()), (5.2, p.key('T'))]                # (they stand still here, so she has to look at one of them for it to be a fight)
    t = 5.6
    for i, d in enumerate(dists):
        s += [(t, f.place(d, spread)), (t + .1, behind()), (t + 1.7, seen('%d cm' % d)), (t + 1.75, p.shot('%s_%d' % (name, i)))]
        t += 2.0
    if ai:
        s += [(t, lambda: p.bench().set_ai(True))] + [(t + .5 + .7 * k, p.key('LeftMouseButton')) for k in range(9)] + [(t + 1.2 + 1.3 * k, p.shot('%s_f%d' % (name, k))) for k in range(5)] + [(t + 1.25 + 1.3 * k, seen('fight')) for k in range(5)]
        t += 7.5
    s += [(t, p.key('V')), (t + 1.2, seen('other shoulder')), (t + 1.25, p.shot(name + '_v')), (t + 1.6, p.bench_clear if hasattr(p, 'bench_clear') else lambda: p.bench().remove_all()), (t + 3.4, seen('alone again')), (t + 3.45, p.shot(name + '_z'))]
    w.go(s + [(t + 3.8, lambda: say('over'))])


def stall(ms):
    """the game stands still for so long, as it does when something large is loaded"""
    def f():
        import time
        time.sleep(ms / 1000.)
    return f


def slow(name='ws'):
    """slow frames while the wheel is out: it must stay, and what is marked must still come into her hand. Then ten frames a second throughout"""
    s = [(2.0, give()), (2.6, p.key('MouseScrollDown')), (3.0, report('out'))]
    t = 3.1
    for ms in (300, 600, 1000):
        s += [(t, stall(ms)), (t + ms / 1000. + .12, report('after %d ms' % ms))]
        t += ms / 1000. + .3
    s += [(t, p.key('MouseScrollDown')), (t + .3, stall(600)), (t + 1.1, report('turned, 600 ms')), (t + 1.2, p.key('MiddleMouseButton')), (t + 2.2, report('taken')), (t + 2.3, lambda: p.cmd('t.MaxFPS 10'))]
    t += 3.2
    for i in range(3):
        s += [(t, p.key('MouseScrollDown', .25)), (t + .7, report('10 fps, down')), (t + .8, p.key('MiddleMouseButton', .25)), (t + 1.8, report('10 fps, taken'))]
        t += 2.2
    s += [(t, p.key('MouseScrollUp', .25)), (t + 1.2, report('10 fps, 1.2 s')), (t + 3.6, report('10 fps, 3.6 s: away')), (t + 3.7, lambda: p.cmd('t.MaxFPS 0'))]
    w.go(s + [(t + 3.9, lambda: say('over'))])


def freeze(name='wf', ms=1000):
    """one freeze of a whole second right after a turn, and the hand that stands for carrying nothing"""
    s = [(2.0, give()), (2.6, p.key('MouseScrollDown')), (2.9, stall(ms)), (3.95, report('after %d ms' % ms)), (4.1, p.key('MiddleMouseButton')), (5.0, report('taken')),
         (5.4, p.key('MouseScrollUp')), (5.8, p.shot(name + '_hand'))]
    w.go(s + [(6.4, lambda: say('over'))])


def saddle(name='wr'):
    """on her own speeder: only firearms are on the wheel, and each comes into her hand while she rides"""
    import dh_stage3_test as s3
    mine = lambda: s3.car('speeder')

    def ask():
        m = w.books()[1]
        if not m.owns('Whimbrel'):
            m.acquire('Whimbrel')
        say('called: %s' % (p.sub(unreal.DHDeliverySubsystem).call('Whimbrel'),))

    def near():
        a = mine()
        o, e = a.get_actor_bounds(True)
        p.me().set_actor_location(a.get_actor_location() + a.get_actor_right_vector() * (e.y + 120) + unreal.Vector(0, 0, 150), False, True)
    s = [(2.0, give()), (2.4, ask), (20, near), (21, p.look_at(mine)), (21.4, p.key('F')), (23.6, p.note('in')), (23.8, p.key('W', 9))]
    k = 24.2
    for i in range(4):
        s += [(k, p.key('MouseScrollDown')), (k + .4, report('riding, down')), (k + .45, p.shot('%s_%d' % (name, i))), (k + .7, p.key('MiddleMouseButton')), (k + 1.7, report('riding, taken'))]
        k += 2.1
    w.go(s + [(k + .2, lambda: say('over'))])


def quick():
    """for the combined run after a build: every weapon by turn and press, and one long freeze with the wheel out"""
    names = ['Garrison Repeater', 'Dust Gun', 'Salvage Hook', 'Reaver', 'Ward Staff', 'Empty hands', 'Signal Pistol']
    told = lambda ok, what: say('%s %s' % ('ok    ' if ok else 'WRONG ', what))
    s = [(2.2, give()), (3.0, p.key('MouseScrollDown')), (3.4, stall(1000)), (4.5, lambda: told(wh().is_up(), 'the wheel stays out through a freeze of a second'))]
    t = 4.8
    for i, n in enumerate(names):
        s += [(t, p.key('MouseScrollDown')), (t + .5, p.key('MiddleMouseButton')), (t + 1.6, (lambda n: lambda: told(n + '*' in wh().report(), '%s comes to hand' % n))(n))]
        if n == 'Empty hands':
            s.append((t + .4, p.shot('wq_hand')))
        t += 1.9
    w.go(s + [(t + 2.6, lambda: told(not wh().is_up(), 'left alone it goes away')), (t + 2.8, lambda: say('over'))])


def look(name='wn', hour=21.5, spot='square'):
    """what the wheel looks like: by night in the city, every weapon marked in turn, one taken, and three pictures of a slice springing out"""
    import dh_sky_test as t
    s = [(.4, lambda: p.cmd('dh.DaySpeed 0')), (.5, lambda: p.cmd('dh.Hour %s' % hour)), (1, t.stand(spot)), (2.5, t.stand(spot)), (2.6, give()), (3.2, p.key('MouseScrollDown')), (4.0, p.shot(name + '_0'))]
    at = 4.4
    for i in range(6):
        s += [(at, p.key('MouseScrollDown')), (at + .75, p.shot('%s_%d' % (name, i + 1)))]
        at += 1.2
    s += [(at, p.key('MouseScrollDown')), (at + .05, p.shot(name + '_m0')), (at + .6, p.key('MouseScrollDown')), (at + .75, p.shot(name + '_m1')), (at + 1.5, p.key('MiddleMouseButton')), (at + 1.65, p.shot(name + '_t')), (at + 2.6, p.key('MouseScrollDown')), (at + 2.9, p.key('MouseScrollUp')), (at + 3.6, p.shot(name + '_h'))]
    w.go(s + [(at + 4.4, lambda: p.cmd('dh.DaySpeed 1')), (at + 4.6, lambda: say('over'))])
