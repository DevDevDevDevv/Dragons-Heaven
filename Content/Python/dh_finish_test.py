"""What a full strip of momentum buys (UDHMomentumSubsystem::Finisher, UDHGrappleSubsystem::Finish; drawn in av_finish.py), on the level avenue.

    import dh_finish_test as t
    t.ends()      # by her own heavy key: in the open, at a wall, an armed man, and with the staff; each with its marks, pictures, and what is left of him and of the strip
    t.limits()    # when it must NOT come: a strip not full, a man who stands firm, an elite with his balance; what it takes of a broken elite; she can be hurt in it
    t.reach()     # from how far off it still begins
    t.signs()     # the keys on the screen, for a finisher and for the struggle over a gun
    t.crowd8() t.crowd12() t.crowd16()     # a whole fight, everybody as strong as in the world, she varies what she does: how often the strip fills, what she makes of it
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
        s += [(t, h.men((unit, 105, 0))), (t + .1, whole(110)), (t + .2, f.eye(x=95, y=-460, z=35, tx=95, tz=-12, fov=52))]
        s += [(t + .3, wall(80))] if what == 'EndWall' else []
        s += [(t + .3, lambda: h.part(him(), unreal.DHArmsComponent).draw(0))] if what == 'EndGun' else []        # he only takes it out by himself when he thinks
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
    s += [(t, h.men(('RaiderChief', 105, 0))), (t + .1, whole(600)), (t + .2, f.eye(x=95, y=-460, z=35, tx=95, tz=-12, fov=52)), (t + .3, lambda: say('an elite, broken')), (t + .9, full())]
    s += [(t + 1.0 + .06 * k, knock(1.5)) for k in range(6)]
    s += [(t + 1.45, lambda: check(him().vitals.is_broken(), 'his balance is broken')), (t + 1.5, ask('EndOpen')), (t + 1.75, came('EndOpen')), (t + 2.2, knock(0., p.me, 9.)), (t + 2.25, hurt), (t + 2.6, p.pic('en_elite', 1000, 800)), (t + 4.6, third)]
    t += 5.2
    go(sorted(s + [(t, h.gone), (t + .1, p.view_off), (t + .4, p.note('end'))], key=lambda a: a[0]))


limits.long = 40


# ---------------------------------------------------------------------------------------------------------------- against many
KEYS = (IN.LIGHT, IN.LIGHT, IN.HEAVY, IN.GRAB, IN.LIGHT, IN.HEAVY, IN.LIGHT)
C = {}


def stands(m):
    """the dead are taken away after a while, and then there is nobody to ask"""
    try:
        return m.vitals.is_alive()
    except Exception:
        return False


def crowd(n, secs=45):
    import collections
    import math
    import dh_many_test as many
    G = many.G
    hers = lambda: h.part(p.me(), unreal.DHVitalsComponent)

    def lay():
        many.gone()
        f.put(p.me(), 0, 0, 0)
        at = p.me().get_actor_location()
        for i, unit in enumerate(many.KIND['mixed'](n)):
            a = math.radians(-115 + 230 * (i + .5) / n)
            for d in ((1500, 1200, 900, 650) if unit in many.GUNS else (650, 500)):
                g = many.feet(at.x + d * math.cos(a), at.y + d * math.sin(a), at.z)
                if g and abs(g.z - at.z) < 160:
                    m = p.sub(unreal.DHForceSubsystem).spawn(unit, g, math.degrees(a) + 180, i)
                    if m:
                        m.vitals.set_editor_property('team', 7)
                        G['men'].append(m)
                    break
        hers().set_max_health(100000., True)                              # she sees it through; what it cost her is counted
        full(0)()
        C.update(has=100000., paid=0., t=0., n=0, hit=0., was=0., full=0, ends=collections.Counter(), cost=[], on=True, begun=len(G['men']), first=None, pics=0)
        say('%d of %d stand' % (len(G['men']), n))

    def lost():
        v = hers()
        now = v.get_fraction() * v.max_health
        if v.max_health != 100000.:                                       # a level gained sets her health anew
            v.set_max_health(100000., True)
            now = 100000.
        C['paid'] += max(C['has'] - now, 0.) if v.max_health == 100000. else 0.
        C['has'] = now
        return C['paid']

    def tick(dt):
        if not C.get('on') or not p.world() or not p.me():
            return
        C['t'] += dt
        lost()
        me, now = p.me(), mo().get_amount()
        if now >= 1. > C['was']:
            C['full'] += 1
            C['first'] = C['first'] or C['t']
        if C['was'] >= 1. and now == 0. and h.last().startswith('End'):
            C['ends'][h.last()] += 1
            C['cost'].append([C['t'], lost(), None])
            if C['pics'] < 3:
                p.pic('en_crowd%d_%d' % (n, C['pics']), 1600, 900)()
                C['pics'] += 1
        for c in C['cost']:
            if c[2] is None and C['t'] > c[0] + 1.7:
                c[2] = lost() - c[1]
        C['was'] = now
        men = [m for m in G['men'] if stands(m)]
        if not men or C['t'] - C['hit'] < .36:
            return
        at = me.get_actor_location()
        m = min(men, key=lambda q: (q.get_actor_location() - at).length())
        to = m.get_actor_location() - at
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=math.degrees(math.atan2(to.y, to.x))))
        if to.length() > 240:
            me.add_movement_input(to.normal(), 1.0, True)
            return
        C['hit'] = C['t']
        comes = any((q.get_actor_location() - at).length() < 200 and str(h.part(q, unreal.DHFightComponent).get_blow()) != 'None' for q in men)
        C['n'] += 1
        f.fighter().press(IN.HEAVY if now >= 1. else IN.DODGE if comes and C['n'] % 2 else KEYS[C['n'] % len(KEYS)])

    def tell():
        C['on'] = False
        left = sum(1 for m in G['men'] if stands(m))
        done, price = sum(C['ends'].values()), [c[2] for c in C['cost'] if c[2] is not None]
        say('against %d: %.0f s, %d of them down; the strip was full %d times, first after %.0f s; finishers %s; %.1f health a second; in the finishers she lost %s' % (
            C['begun'], C['t'], C['begun'] - left, C['full'], C['first'] or -1, dict(C['ends']), lost() / max(C['t'], 1.), ' '.join('%.0f' % x for x in price) or 'nothing'))
        say(mo().report())
        check(C['full'] >= 1 and done >= 1, 'varied fighting earns a finisher: %d in %.0f s' % (done, C['t']))
        check(done <= C['t'] / 6. + 1, 'and they stay something special')
        say("she is " + h.state(p.me()))
    hook = []
    go([(1, p.on_foot), (2.6, lambda: p.cmd('dh.DaySpeed 0')), (2.7, lambda: p.cmd('dh.Hour 11')), (4, lay), (4.1, lambda: hook.append(unreal.register_slate_post_tick_callback(tick))),
        (4.1 + secs, tell), (4.4 + secs, lambda: unreal.unregister_slate_post_tick_callback(hook.pop())), (4.5 + secs, many.gone), (4.6 + secs, lambda: hers().set_max_health(100., True)), (5 + secs, p.note('end'))])


def crowd8():
    crowd(8)


def crowd12():
    crowd(12)


def crowd16():
    crowd(16)


for _t in (crowd8, crowd12, crowd16):
    _t.long = 150


def reach():
    """he stands off from her as after a good blow: from how far does she still get him, and does he end where he should"""
    s, t = list(START), 4.0
    for d in (105, 130, 155, 175, 230):
        s += [(t, h.men(('Loafer', d, 0))), (t + .1, whole(110)), (t + .2, f.eye(x=95, y=-460, z=35, tx=95, tz=-12, fov=52)), (t + .9, full()), (t + 1.0, knock(1.2)),
              (t + 1.14, lambda: S.update(begun=h.count('begun'), gap=(him().get_actor_location() - p.me().get_actor_location()).length(), mark='marked' in mo().report())), (t + 1.16, lambda: f.fighter().press(IN.HEAVY)),
              (t + 1.5, lambda d=d: say('from %.0f cm (put at %d): %s, marked %s' % (S['gap'], d, h.last() if h.count('begun') > S['begun'] else 'nothing', S['mark'])))]
        s += [(t + 1.16 + m, p.pic('en_reach%d_%d' % (d, k), 1000, 800)) for k, m in enumerate((.06, .14, .22, .30))]
        t += 3.6
    go(sorted(s + [(t, h.gone), (t + .1, p.view_off), (t + .4, p.note('end'))], key=lambda a: a[0]))


reach.long = 45


def signs():
    """what is seen of it with the player's own view: the key over whoever can be finished, the key at his gun while a press would win it"""
    s, t = list(START), 4.0
    s += [(t, h.men(('Loafer', 105, 0))), (t + .9, full()), (t + 1.0, knock(1.2)), (t + 1.2, p.shot('en_sign_end')), (t + 2.6, unwall)]
    t += 3.
    s += [(t, h.men(('Trooper', 100, 0))), (t + .1, lambda: h.part(him(), unreal.DHArmsComponent).draw(0)), (t + .2, full(0))]
    s += [(t + 1.4, lambda: check(unreal.DHGrappleSubsystem.do(p.me(), him(), 'TussleLost'), 'both have hold of his gun'))]
    s += [(t + 1.4 + d, p.shot('en_sign_gun%d_' % k)) for k, d in enumerate((.25, .50, .80, 1.05))]
    t += 5.
    go(sorted(s + [(t, h.gone), (t + .4, p.note('end'))], key=lambda a: a[0]))


signs.long = 40
