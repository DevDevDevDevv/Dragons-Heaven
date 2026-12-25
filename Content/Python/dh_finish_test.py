"""What a full strip of momentum buys (UDHMomentumSubsystem::Finisher, UDHGrappleSubsystem::Finish; drawn in av_finish.py), on the level avenue.

    import dh_finish_test as t
    t.ends()      # by her own heavy key: in the open, at a wall, an armed man, and with the staff; each with its marks, pictures, and what is left of him and of the strip
    t.limits()    # when it must NOT come: a strip not full, a man who stands firm, an elite with his balance; what it takes of a broken elite; she can be hurt in it
Pictures: Saved/Pics/en_<what>_<n>.png"""
import unreal
import dh_play as p
import dh_fight_test as f
import dh_hold_test as h
import dh_take_test as tk
from dh_watch_test import say, go
from dh_interact_test import check

IN, V = unreal.DHFightInput, unreal.Vector
S = {}
START = [(1, p.on_foot), (2.6, lambda: p.cmd('dh.DaySpeed 0')), (2.7, lambda: p.cmd('dh.Hour 11'))]


def mo():
    return p.sub(unreal.DHMomentumSubsystem)


def him():
    return h.H['men'][0]


def full(x=1.0):
    return lambda: mo().set_amount(x)


def knock(stagger, who=None, damage=1.0):
    """a blow of somebody's, so that he loses his balance as he would in a fight"""
    def g():
        a = who() if who else him()
        q = unreal.DHHit()
        for k, x in (('damage', damage), ('stagger', stagger), ('direction', a.get_actor_forward_vector() * -1.0)):
            q.set_editor_property(k, x)
        h.part(a, unreal.DHVitalsComponent).apply_hit(q)
    return g


def whole(health):
    """as much health as he has in the world, and she all of hers"""
    def g():
        him().vitals.set_max_health(health, True)
        h.part(p.me(), unreal.DHVitalsComponent).heal(10000)
    return g


def wall(ahead):
    def g():
        every = lambda: set(unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.StaticMeshActor))
        was = every()
        p.cmd('summon /Script/Engine.StaticMeshActor')                    # Unreal's Python cannot spawn into a game that plays
        o = next(iter(every() - was))
        o.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        o.static_mesh_component.set_static_mesh(unreal.load_asset('/Engine/BasicShapes/Cube'))
        o.static_mesh_component.set_collision_profile_name('BlockAll')
        o.set_actor_scale3d(V(.2, 3, 2.8))
        at = him().get_actor_location()
        o.set_actor_location_and_rotation(V(at.x + ahead + 10, at.y, at.z + 30), unreal.Rotator(0, 0, 0), False, True)
        S['wall'] = o
    return g


def unwall():
    if S.get('wall'):
        S.pop('wall').destroy_actor()


def ask(what):
    def g():
        S.update(begun=h.count('begun'), had=him().vitals.get_fraction(), hers=h.part(p.me(), unreal.DHVitalsComponent).get_fraction())
        check(('marked' in mo().report()) == bool(what), '%s: %s' % ('he is marked' if what else 'nobody is marked', mo().report()))
        f.fighter().press(IN.HEAVY)
    return g


def came(what):
    def g():
        new = h.count('begun') > S['begun']
        if what:
            check(new and h.last() == what, 'it is ' + (h.last() if new else 'nothing'))
            check(mo().get_amount() == 0.0, 'the strip is spent')
        else:
            check(not new and mo().get_amount() > 0.0, 'no finisher')
    return g


def dead():
    check(not him().vitals.is_alive(), 'he is ended, %.2f left; she is %s; the strip %.2f' % (him().vitals.get_fraction(), h.state(p.me()), mo().get_amount()))


def ends():
    s, t = list(START), 4.0
    for what, unit, marks in (('EndOpen', 'Loafer', (.10, .29, .45, .61, .85, 1.06, 1.30)), ('EndWall', 'Loafer', (.20, .43, .60, .79, 1.0, 1.17, 1.45)), ('EndGun', 'Trooper', (.25, .45, .73, .95, 1.10, 1.22, 1.45)),
                              ('EndShaft', 'Loafer', (.18, .35, .49, .70, .88, .99, 1.25))):
        s += [(t, h.men((unit, 105, 0))), (t + .1, whole(110)), (t + .2, f.eye(x=20, y=-350, z=30, tx=20, tz=-8, fov=50))]
        s += [(t + .3, wall(80))] if what == 'EndWall' else []
        s += [(t - 1.6, tk.staff(True))] if what == 'EndShaft' else []
        s += [(t + .9, full()), (t + 1.0, knock(1.2)), (t + 1.24, ask(what)), (t + 1.5, came(what))]
        s += [(t + 1.24 + m, p.pic('en_%s_%d' % (what[3:].lower(), k), 1000, 800)) for k, m in enumerate(marks)]
        s += [(t + 3.6, dead), (t + 3.7, p.pic('en_%s_after' % what[3:].lower(), 1000, 800)), (t + 3.9, unwall)]
        t += 6.0 if what == 'EndGun' else 4.4
    go(sorted(s + [(t - .3, tk.staff(False)), (t, h.gone), (t + .1, p.view_off), (t + .4, p.note('end'))], key=lambda a: a[0]))


ends.long = 50


def limits():
    s, t = list(START), 4.0
    # not full; full, but he stands firm; an elite who is moved, but has his balance
    for note, unit, amount, push in (('not full', 'Loafer', .9, 1.2), ('he stands firm', 'Loafer', 1., 0.), ('an elite with his balance', 'RaiderChief', 1., .3)):
        s += [(t, h.men((unit, 105, 0))), (t + .3, lambda n=note: say(n)), (t + .9, full(amount))]
        s += [(t + 1.0, knock(push))] if push else []
        s += [(t + 1.2, ask(None)), (t + 1.45, came(None))]
        t += 3.0

    # broken he can be finished, but it is a third and not all of him; and whoever strikes her meanwhile hurts her
    def third():
        now = him().vitals.get_fraction()
        check(him().vitals.is_alive() and .25 < S['had'] - now < .60, 'a broken elite: %.2f of him before, %.2f after' % (S['had'], now))

    def hurt():
        now = h.part(p.me(), unreal.DHVitalsComponent).get_fraction()
        check(now < S['hers'], 'she is not safe in it: %.2f before, %.2f after' % (S['hers'], now))
    s += [(t, h.men(('RaiderChief', 105, 0))), (t + .1, whole(600)), (t + .2, f.eye(x=20, y=-350, z=30, tx=20, tz=-8, fov=50)), (t + .3, lambda: say('an elite, broken')), (t + .9, full())]
    s += [(t + 1.0 + .06 * k, knock(1.5)) for k in range(6)]
    s += [(t + 1.45, lambda: check(him().vitals.is_broken(), 'his balance is broken')), (t + 1.5, ask('EndOpen')), (t + 1.75, came('EndOpen')), (t + 2.2, knock(0., p.me, 9.)), (t + 2.25, hurt), (t + 2.6, p.pic('en_elite', 1000, 800)), (t + 4.6, third)]
    t += 5.2
    go(sorted(s + [(t, h.gone), (t + .1, p.view_off), (t + .4, p.note('end'))], key=lambda a: a[0]))


limits.long = 40
