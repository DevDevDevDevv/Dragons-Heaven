"""Going unnoticed aboard the airship itself: with the people, the ladders and the shafts of the ship, not with stand-ins in the desert.
Never with the person's saved game: dh_play begins with dh.Save 0.

    import dh_sneak_aboard_test as t
    t.take()        # one of the crew of the hold is taken down from behind, carried off and laid down
    t.ways()        # up a ladder of the ship from deck to deck, then through a shaft from one room into another
    t.again()       # in the open near the guards when the ship casts off, as in dev's play of 24 December, then a fall: where and how she begins again
Pictures: Saved/Screenshots/WindowsEditor/ab_*.png"""
import math
import unreal
import dh_play as p
import dh_airship_test as a
from dh_interact_test import check, feet
from dh_sneak_test import sneak, vents, stealth, said
from dh_watch_test import say, press, go

V = unreal.Vector
H = {}


def inside():
    """where she stands, in metres of the ship"""
    q = unreal.MathLibrary.inverse_transform_location(a.ship().get_actor_transform(), feet())
    return q.x / 100, q.y / 100, q.z / 100


def view(yaw):
    """which way she looks and goes, by the ship's own compass"""
    def f():
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-6, yaw=a.ship().get_actor_rotation().yaw + yaw))
    return f


def choose():
    """whoever of the ship's people stands still, is awake and has room behind him"""
    best = None
    for m in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHFighter):
        q = unreal.MathLibrary.inverse_transform_location(a.ship().get_actor_transform(), m.get_actor_location())
        v = m.get_velocity()
        if m.is_subdued() or math.hypot(v.x, v.y) > 5 or not 4 < q.z / 100 < 8:
            continue
        back = m.get_actor_location() - m.get_actor_forward_vector() * 260.0
        blocked = unreal.SystemLibrary.line_trace_single(p.world(), m.get_actor_location(), back, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [m, p.me()],
                                                         unreal.DrawDebugTrace.NONE, True)
        if blocked:
            continue
        d = math.dist((q.x / 100, q.y / 100), (81.5, 25.2))
        if best is None or d < best[0]:
            best = (d, m, back)
    check(best is not None, 'somebody of the crew stands there')
    if best:
        H['m'] = best[1]
        yaw = best[1].get_actor_rotation().yaw
        p.me().set_actor_location(best[2] + V(0, 0, 6), False, True)
        p.me().set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=yaw), True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-6, yaw=yaw))
        say('it is %s, %.0f m from where she hides' % (best[1].get_name(), best[0]))


def take():
    E = unreal.DHSneak

    def near():
        check(sneak().report().find('behind ') > 0, 'open from behind: ' + sneak().report())

    def down():
        check('m' in H and H['m'].is_subdued(), 'he is down: ' + sneak().report())

    def mode(want):
        return lambda: check(sneak().get_mode() == want, '%s: %s' % (str(want).split('.')[-1], sneak().report()))

    def aboard():
        check(a.ship().holds(feet()), 'aboard still, at %.1f %.1f %.1f' % inside())
    go([(2.4, a.at('Climb')), (2.8, a.safe()), (5.0, press('C')), (8.0, choose), (8.5, p.shot('ab_take_a')), (8.7, p.key('W', .8)), (9.8, near), (10.0, press('F')), (11.2, p.shot('ab_take_b')), (13.4, down),
        (13.8, press('F')), (16.0, mode(E.HAUL)), (16.1, p.shot('ab_take_c')), (16.4, p.look(by=120)), (16.8, p.key('W', 1.4)), (18.6, p.shot('ab_take_d')), (19.0, press('F')), (21.0, mode(E.NONE)), (21.2, down), (21.4, aboard),
        (21.6, p.shot('ab_take_e')), (22.0, said(stealth, 'after'))])


def ways():
    def stands(z, what):
        def f():
            x, y, h = inside()
            check(abs(h - z) < .35 and not vents().is_climbing() and not vents().is_inside(), '%s: %.1f %.1f %.1f, floor %.0f, %s' % (what, x, y, h, z, vents().report()))
        return f

    def shaft(want):
        return lambda: check(vents().is_inside() == want, ('in the shaft: ' if want else 'out of it: ') + vents().report())
    # the ladder of the boilers, deck 2 to deck 3; the shaft from the library into the rooms beside it
    go([(2.4, a.at('Climb')), (2.8, a.safe()), (6.0, a.to(-56.65, 11, 20, 180)), (8.0, stands(20, 'at the foot')), (8.2, press('F')), (9.2, lambda: check(vents().is_climbing(), 'on the ladder: ' + vents().report())),
        (9.4, p.key('W', 8.0)), (12.0, p.shot('ab_ladder_a')), (15.0, p.shot('ab_ladder_b')), (18.6, stands(26, 'a deck higher')), (18.8, p.shot('ab_ladder_c')),
        (20.0, a.to(54, -57.1, 38, -90)), (22.6, press('F')), (25.6, shaft(True)), (25.7, p.shot('ab_shaft_a')), (25.8, view(0)), (26.0, p.key('W', 18.0)), (33.0, p.shot('ab_shaft_b')), (33.1, said(vents, 'half way')),
        (44.4, said(vents, 'at the end')), (44.6, press('F')), (47.6, shaft(False)), (47.8, stands(38, 'in the next room')), (48.0, p.shot('ab_shaft_c'))])


def again():
    """the state changes while she stands before the guards of the cargo bay: the checkpoint must not put her back there"""
    def die():
        a.safe(False)()
        unreal.GameplayStatics.apply_damage(p.me(), 9999, None, None, unreal.DamageType)

    def begins():
        x, y, z = inside()
        hid, there = math.dist((x, y), (81.5, 25.2)) < 3, math.dist((x, y), (57.1, 21.6)) < 3
        # where she stood is right as long as no guard within 20 m has a free line to it (UDHStealthSubsystem::IsWatched); with one it is the hiding place
        check((hid or there) and abs(z - 5) < .5, 'begins again %s: %.1f %.1f %.1f' % ('in the hiding place' if hid else 'where she stood, nobody sees it', x, y, z))

    def calm(when):
        return lambda: check(stealth().after() == 0, 'nobody is after her %s: %d, sure %.2f | %s' % (when, stealth().after(), stealth().most_sure(), stealth().report().replace('\n', ' | ')[:300]))
    go([(2.4, a.at('Stowed')), (2.8, a.safe()), (12.0, a.to(57.1, 21.6, 5, 180)), (40.0, a.st('Climb')), (41.0, die), (47.5, begins), (47.6, calm('at first')), (47.8, p.shot('ab_again')), (56.0, a.st('Climb')), (56.1, calm('nine seconds on')),
        (56.6, p.note('end'))])


again.long = 90


def limp(state='Climb', when=(7.0, 20.0), tag='', view=0):
    """two of the crew die while the ship flies: where their limbs lie, in the measures of the ship, ten times a second"""
    T = {}

    def fell(i):
        def f():
            all_ = []
            for m in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DHFighter):
                q = unreal.MathLibrary.inverse_transform_location(a.ship().get_actor_transform(), m.get_actor_location())
                if not m.is_subdued() and m.get_editor_property('vitals').is_alive() and 4 < q.z / 100 < 8:
                    all_.append((math.dist((q.x / 100, q.y / 100), (81.5, 25.2)), m.get_name(), m))
            all_.sort()
            if not all_:
                check(False, 'somebody is there')
                return
            m = T[i] = all_[0][2]
            back = m.get_actor_location() - m.get_actor_forward_vector() * 320.0
            p.me().set_actor_location(back + V(0, 0, 6), False, True)
            p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-14, yaw=m.get_actor_rotation().yaw))
            say('%s falls, ship: %s' % (m.get_name(), a.ship().report()[:160]))
        return f

    def kill(i):
        def f():
            if i in T:
                unreal.GameplayStatics.apply_damage(T[i], 9999, None, p.me(), unreal.DamageType)
        return f

    def where(i, t):
        def f():
            m = T.get(i)
            if not m:
                return
            at = lambda w: unreal.MathLibrary.inverse_transform_location(a.ship().get_actor_transform(), w)
            s = []
            for b in ('pelvis', 'head', 'foot_l', 'foot_r', 'hand_l'):
                q = at(m.mesh.get_socket_location(b))
                s.append('%s %.0f %.0f %.0f' % (b, q.x, q.y, q.z))
            q = at(m.get_actor_location())
            say('limp %d %.1f | %s | walker %.0f %.0f %.0f' % (i, t, ' | '.join(s), q.x, q.y, q.z))
        return f
    steps = [(2.4, a.at(state)), (2.8, a.safe())]
    for i, t0 in enumerate(when):
        steps += [(t0 - 1.0, fell(i)), (t0, kill(i))] + [(t0 + .1 * k, where(i, .1 * k)) for k in range(1, 31)] + [(t0 + 4 + k, where(i, 4 + k)) for k in range(3)]
        steps += [(t0 + d, p.shot('ab_limp%s%d_%s' % (tag, i, n))) for n, d in (('a', .35), ('b', .85), ('c', 1.9), ('d', 5.5))]
    go(sorted(steps, key=lambda s: s[0]))


limp.long = 130


def limp_flying():
    """the same while the ship itself moves: on its way up, and at full speed before the white"""
    limp('Stowed', (45.0, 62.0, 84.0), 'f')


limp_flying.long = 170
