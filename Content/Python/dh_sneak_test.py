"""Play tests of going unnoticed: down low, somebody taken from behind, carried off and laid down, what a guard sees and hears, a lock, a
shaft and a ladder. All of it in the open near where she begins; nothing here needs the airship.

    import dh_sneak_test as t
    t.low()             # down, creeping, up again
    t.take()            # creeps up behind a trooper, takes him down, carries him off, lays him down
    t.eyes()            # one who looks at her finds out, one who does not does not; what a noise does
    t.lock()            # a hand that is good at it, then one that is not, then a blow in the middle
    t.shaft()           # in by the key, along, round the corner, the bolted opening out
    t.ladder()          # up, down, off"""
import math
import unreal
import dh_play as p
import dh_interact_test as i
from dh_watch_test import say, press, go
from dh_interact_test import check, feet, turn, ground          # the spot is asked for as i.SPOT each time: a reload gives it a new one

V = unreal.Vector
H = {}


def sneak():
    return p.me().sneak


def stealth():
    return p.sub(unreal.DHStealthSubsystem)


def locks():
    return p.sub(unreal.DHLockSubsystem)


def vents():
    return p.sub(unreal.DHVentSubsystem)


def said(o, what=''):
    return lambda: say('%s: %s' % (what, o().report().replace('\n', ' | ')))


def stand(x=0.0, y=0.0, yaw=0.0):
    """on the level spot, so many cm from its middle"""
    def f():
        sneak().set_low(False)
        p.me().set_actor_location(i.SPOT['at'] + V(x, y, 96), False, True)
        turn(yaw)
    return f


def guard(name, x, y, yaw, unit='Trooper'):
    def f():
        at = i.SPOT['at'] + V(x, y, 0)
        H[name] = stealth().test_guard(ground(at.x, at.y, at.z) or at, yaw, unit)
        check(H[name] is not None, 'a %s stands there' % unit)
    return f


def mood(name):
    s = H[name].get_component_by_class(unreal.DHSensesComponent)
    return s.get_mood() if s else None


def low():
    def is_low(want):
        return lambda: check(sneak().is_low() == want, ('low: ' if want else 'upright: ') + sneak().report())

    def pace(least, most):
        def f():
            v = p.me().get_velocity()
            q = math.hypot(v.x, v.y)
            check(least < q < most, 'goes %.0f cm a second' % q)
        return f
    go([(2.4, i.clear), (2.8, stand()), (3.4, press('C')), (4.2, is_low(True)), (4.3, p.shot('sneak_idle')), (4.8, p.key('W', 1.6)), (5.8, pace(120, 190)), (5.9, p.shot('sneak_go')),
        (6.8, p.look(by=90)), (7.0, p.shot('sneak_side')), (7.4, press('C')), (8.4, is_low(False)), (8.6, press('C')), (9.4, is_low(True)), (9.6, p.key('W+LeftShift', 1.0)), (10.3, is_low(False)), (11.2, p.note('end'))])


def take():
    def near():
        check(sneak().report().find('behind ') > 0, 'open from behind: ' + sneak().report())

    def down():
        check(H['a'].is_subdued(), 'he is down: ' + sneak().report())

    def mode(want):
        return lambda: check(sneak().get_mode() == want, '%s: %s' % (str(want).split('.')[-1], sneak().report()))
    E = unreal.DHSneak
    s = [(2.4, i.clear), (2.8, stand(0, 0, 0)), (3.0, guard('a', 360, 0, 0)), (3.4, press('C')), (4.2, p.key('W', 1.55)), (4.8, p.shot('take_a')), (6.0, near), (6.1, said(stealth, 'before')), (6.2, p.shot('take_b')), (6.3, press('F'))]
    s += [(6.3 + .35 * k, p.shot('take_c%d' % k)) for k in range(1, 9)]
    s += [(9.6, down), (9.8, press('F')), (10.3, p.shot('take_d0')), (10.7, p.shot('take_d1')), (11.1, p.shot('take_d2')), (12.0, mode(E.HAUL)), (12.1, p.shot('take_e')), (12.3, p.look(by=80)), (12.5, p.key('W', 1.8)),
          (13.4, p.shot('take_f')), (14.6, p.look(by=80)), (14.8, p.shot('take_g')), (15.0, press('F')), (15.8, p.shot('take_h')), (16.9, mode(E.NONE)), (17.0, down), (17.2, p.shot('take_i')), (17.6, said(stealth, 'after'))]
    go(s)


def eyes():
    A = unreal.DHAlarm

    def is_(name, *want):
        return lambda: check(mood(name) in want, '%s is %s: %s' % (name, str(mood(name)).split('.')[-1], stealth().report().replace('\n', ' | ')))
    go([(2.4, i.clear), (2.8, stand(0, 0, 0)),
        # his back to her, nine metres away, and she keeps low
        (3.0, guard('back', 900, 0, 0)), (3.1, press('C')), (6.0, is_('back', A.UNAWARE)),
        # a noise ten metres to the side of him
        (6.2, lambda: stealth().test_noise(i.SPOT['at'] + V(900, 900, 0), 16.0)), (7.6, is_('back', A.SUSPICIOUS, A.INVESTIGATING)), (7.7, p.shot('eyes_noise')), (10.5, said(stealth, 'later')),
        (10.6, lambda: H['back'].destroy_actor()),
        # one who looks at her from six metres, and she stands
        (11.0, stand(0, 0, 0)), (11.2, guard('face', 620, 0, 180)), (11.5, said(stealth, 'at first')), (11.9, p.shot('eyes_a')), (12.4, said(stealth, 'half a second on')), (15.0, is_('face', A.ALERTED)), (15.1, p.shot('eyes_b'))])


def lock():
    def begin(name, pins, hand):
        def f():
            locks().test_hand(hand)
            at = feet()
            check(locks().test_lock(name, at, p.me().get_actor_rotation().yaw, pins), '%s begun' % name)
        return f

    def is_open(name, want):
        return lambda: check(locks().is_open(name) == want, '%s is %s: %s' % (name, 'open' if locks().is_open(name) else 'shut', locks().report()))
    go([(2.4, i.clear), (2.8, stand()), (3.4, begin('test.good', 4, .95)), (4.6, p.shot('lock_a')), (6.0, said(locks, 'working')), (6.1, p.shot('lock_b')), (7.6, said(locks, 'working')), (13.5, is_open('test.good', True)),
        (13.7, lambda: check(sneak().get_mode() == unreal.DHSneak.NONE, 'on her feet again: ' + sneak().report())),
        (14.4, begin('test.bad', 6, .0)), (17.0, p.shot('lock_c')), (18.0, said(locks, 'a clumsy hand')), (20.0, p.shot('lock_d')), (22.0, is_open('test.bad', False)),
        # by her own hand: the key goes away from it, and it stays shut
        (22.2, lambda: locks().test_hand(-1.0)), (22.6, p.key('D', .5)), (23.4, said(locks, 'by the keys')), (23.6, press('F')), (24.4, lambda: check(not locks().is_busy(), 'the key leaves it')), (24.6, is_open('test.bad', False))])


def shaft():
    def put():
        vents().test_net('test', i.SPOT['at'], V(-1, 0, 0))

    def inside(want):
        return lambda: check(vents().is_inside() == want, ('inside: ' if want else 'outside: ') + vents().report())

    def height():
        say('feet %.0f cm above the spot, %s' % (feet().z - i.SPOT['at'].z, sneak().report()))
    go([(2.4, i.clear), (2.6, put), (2.8, stand(-20, 0, 0)), (3.4, press('F')), (4.0, p.shot('shaft_a')), (4.6, p.shot('shaft_b')), (5.2, p.shot('shaft_c')), (6.2, inside(True)), (6.3, height), (6.4, p.shot('shaft_d')),
        # round to the bars: the eye goes to them
        (6.6, turn_view(180)), (8.0, p.shot('shaft_eye')), (8.1, said(vents, 'at the bars')),
        (8.3, turn_view(0)), (8.6, p.key('W', 12.0)), (10.5, said(vents, 'along')), (10.6, p.shot('shaft_e')), (16.2, said(vents, 'at the corner')), (18.0, p.shot('shaft_f')),
        (21.0, said(vents, 'at the bolted end')), (21.2, press('F')), (22.0, p.shot('shaft_g')), (24.4, inside(False)), (24.5, height), (24.6, p.shot('shaft_h')), (25.0, p.note('end'))])


def turn_view(yaw):
    def f():
        r = p.pc().get_control_rotation()
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-6, yaw=yaw))
    return f


def ladder():
    def put():
        vents().test_ladder('test', i.SPOT['at'], 0.0, 420.0)

    def up(least, most):
        def f():
            z = feet().z - i.SPOT['at'].z
            check(least < z < most, 'feet at %.0f cm: %s' % (z, vents().report()))
        return f
    go([(2.4, i.clear), (2.6, put), (2.8, stand(-30, 0, 0)), (3.4, press('F')), (4.2, up(5, 40)), (4.4, p.key('W', 2.2)), (5.4, p.shot('ladder_a')), (5.7, p.look(by=70)), (5.9, p.shot('ladder_b')), (6.8, up(190, 270)),
        (7.0, p.key('S', 3.4)), (8.0, p.shot('ladder_c')), (10.8, lambda: check(not vents().is_climbing(), 'off it again: ' + vents().report())), (11.0, up(-12, 12))])
