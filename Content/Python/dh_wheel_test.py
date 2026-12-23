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
