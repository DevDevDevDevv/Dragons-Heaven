"""The three takedowns from behind, on the level spot near where she begins: does she reach him, does he go over into the clip without a jump,
does he fall by his own weight and stay on the ground, and can he be carried off afterwards. Drawn in ArtCollection/Tools/av_take.py.

    import dh_take_test as t
    t.ways()            # hold, kick and throw, each measured and pictured from the side
    t.choice()          # six times her own choice in the open: never the same twice running
Pictures: Saved/Screenshots/WindowsEditor/tk_*.png. Aboard: dh_sneak_aboard_test.take()"""
import math
import unreal
import dh_play as p
import dh_interact_test as i
from dh_watch_test import say, press, go
from dh_interact_test import check, turn
import dh_fight_test as ft
from dh_sneak_test import sneak, stand, guard, H

V = unreal.Vector
BONES = ('pelvis', 'spine_03', 'head', 'hand_l', 'hand_r', 'foot_l', 'foot_r', 'calf_l', 'calf_r')
S = {}


def bone(who, b):
    return who.mesh.get_socket_location(b)


def apart(a, b):
    return math.dist((a.x, a.y, a.z), (b.x, b.y, b.z))


def begin(way):
    def f():
        S.clear()
        S.update(way=way, was=None, t=None, fast=0.0, deep=9e9, near=9e9, still=None, log=[])
    return f


def watch():
    """every bone of his between two pictures: how fast it goes, how far down it is; and her hands at his neck"""
    him, now = H.get('t'), unreal.GameplayStatics.get_time_seconds(p.world())
    if not him:
        return
    at = {b: bone(him, b) for b in BONES}
    if S['was'] and now > S['t']:
        v = max((apart(at[b], S['was'][b]) / (now - S['t']), b) for b in BONES)
        if v[0] > S['fast']:
            S.update(fast=v[0], who=v[1], when=now - S['start'])
        S['pace'] = v[0]
    else:
        S['start'] = now
    S.update(was=at, t=now)
    S['deep'] = min(S['deep'], min(q.z for q in at.values()) - i.SPOT['at'].z)
    S['near'] = min(S['near'], min(apart(bone(p.me(), h), bone(him, 'neck_01')) for h in ('hand_l', 'hand_r')))


def tell(where):
    def f():
        him, me = H['t'], p.me()
        q = unreal.MathLibrary.inverse_transform_location(him.get_actor_transform(), me.get_actor_location())
        say('%s %s: fastest %.0f cm/s (%s at %.2f s), lowest bone %.0f cm, hand to neck %.0f cm, she is %.0f %.0f from him, now %.0f cm/s' % (
            S['way'], where, S['fast'], S.get('who'), S.get('when', 0), S['deep'], S['near'], q.x, q.y, S.get('pace', 0)))
    return f


def judge():
    check(H['t'].is_subdued(), S['way'] + ': he is down')
    check(S['fast'] < 1100, '%s: no jump, fastest %.0f cm/s' % (S['way'], S['fast']))
    check(S['deep'] > -12, '%s: nothing of him in the ground, lowest %.0f cm' % (S['way'], S['deep']))
    check(S['near'] < 26, '%s: her hands were at his neck, %.0f cm' % (S['way'], S['near']))
    check(S.get('pace', 99) < 60, '%s: he lies still, %.0f cm/s' % (S['way'], S.get('pace', 99)))
    check(H['t'].can_be_carried() if hasattr(H['t'], 'can_be_carried') else True, S['way'] + ': he can be picked up')


def gone():
    if H.get('t'):
        H.pop('t').destroy_actor()


def one(way, t0, side):
    s = [(t0, stand(0, 0, 0)), (t0 + .1, guard('t', 118, 0, 0)), (t0 + .2, lambda: p.cmd('dh.Take ' + way)), (t0 + .4, press('C')), (t0 + 1.3, p.look(yaw=side, pitch=-8)), (t0 + 1.8, begin(way)), (t0 + 1.9, p.shot('tk_%s_0' % way)),
         (t0 + 2.0, press('F'))]
    s += [(t0 + 1.95 + .034 * k, watch) for k in range(170)]
    s += [(t0 + 2.0 + .3 * k, p.shot('tk_%s_%d' % (way, k))) for k in range(1, 15)]
    s += [(t0 + 2.36, tell('at the start')), (t0 + 5.4, tell('at the end')), (t0 + 7.8, judge)]
    return s


def ways():
    s = [(2.4, i.clear)]
    for k, (w, side) in enumerate((('Hold', 75), ('Kick', -75), ('Throw', 75))):
        t0 = 2.8 + 13 * k
        s += one(w, t0, side) + [(t0 + 8.0, press('F')), (t0 + 10.2, lambda: check(sneak().get_mode() == unreal.DHSneak.HAUL, 'she carries him: ' + sneak().report())), (t0 + 10.3, p.shot('tk_%s_haul' % w)),
                                 (t0 + 10.5, press('F')), (t0 + 12.4, p.shot('tk_%s_laid' % w)), (t0 + 12.6, gone)]
    s += [(42.2, lambda: p.cmd('dh.Take ""')), (42.6, p.note('end'))]
    go(sorted(s, key=lambda a: a[0]))


ways.long = 80


def choice():
    seen = []

    def which():
        r = sneak().report()
        seen.append(next((w for w in ('Hold', 'Kick', 'Throw') if w in r), '?'))
    s = [(2.4, i.clear), (2.5, lambda: p.cmd('dh.Take ""'))]
    for k in range(6):
        t0 = 2.8 + 5.6 * k
        s += [(t0, stand(0, 0, 0)), (t0 + .1, guard('t', 118, 0, 0)), (t0 + .4, press('C')), (t0 + 1.4, press('F')), (t0 + 2.2, which), (t0 + 5.3, gone)]
    s += [(36.6, lambda: check('?' not in seen and all(a != b for a, b in zip(seen, seen[1:])), 'she takes them ' + ', '.join(seen))), (36.9, p.note('end'))]
    go(sorted(s, key=lambda a: a[0]))


choice.long = 70


# ---------------------------------------------------------------------------------------------------------------- phase 4: more ways
def wall(ahead):
    """a wall before him, so many cm from the middle of him; he stands 118 ahead of the spot and looks along X"""
    def f():
        at = i.SPOT['at']
        all_ = lambda: set(unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.StaticMeshActor))
        was = all_()
        p.cmd('summon /Script/Engine.StaticMeshActor')                    # Unreal's Python cannot spawn into a game that plays
        o = next(iter(all_() - was))
        c = o.static_mesh_component
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_static_mesh(unreal.load_asset('/Engine/BasicShapes/Cube'))
        c.set_collision_profile_name('BlockAll')
        o.set_actor_scale3d(V(.2, 3, 2.8))
        o.set_actor_location_and_rotation(V(at.x + 118 + ahead + 10, at.y, at.z + 120), unreal.Rotator(0, 0, 0), False, True)
        H['wall'] = o
    return f


def block(high=300., edge=70.):
    """a block to stand on whose edge is so many cm before him"""
    def f():
        wall(0)()
        o = H.pop('wall')
        at = i.SPOT['at']
        o.set_actor_scale3d(V(4.4, 4, high / 100.))
        o.set_actor_location_and_rotation(V(at.x + 118 + edge - 220, at.y, at.z + high / 2), unreal.Rotator(0, 0, 0), False, True)
        H['block'] = o
        S['floor'] = at
        i.SPOT['at'] = V(at.x, at.y, at.z + high)
    return f


def aside():
    """from the side, so that the block, the edge and the ground below are in the picture"""
    c = unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.CameraActor)[0]
    c.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    at = i.SPOT['at'] + V(190, -640, 40)
    c.set_actor_location_and_rotation(at, unreal.MathLibrary.find_look_at_rotation(at, i.SPOT['at'] + V(190, 0, -70)), False, True)
    c.camera_component.set_editor_property('constrain_aspect_ratio', False)
    c.camera_component.set_editor_property('field_of_view', 58)
    p.pc().set_view_target_with_blend(c)


def edge():
    """he stands before a drop of three metres, and once 30 cm further from it, and once with no drop there: what does she take, where does he end"""
    def which(n, want):
        def f():
            r = sneak().report()
            check(('Edge' in r) == want, '%s: %s' % (n, r))
        return f

    def down(n, want):
        def f():
            h = bone(H['t'], 'pelvis').z - S['floor'].z
            check((h < 120) == want, '%s: his hips are %.0f cm above the ground below' % (n, h))
            check(p.me().get_actor_location().z > i.SPOT['at'].z + 30, '%s: she stands up there still' % n)
            check(H['t'].is_subdued(), '%s: he is out of the fight' % n)
            i.SPOT['at'] = S['floor']
            H.pop('block').destroy_actor()
        return f
    s, t = [(2.4, i.clear), (2.5, lambda: p.cmd('dh.Take ""'))], 2.8
    for n, gap, want in (('near', 70, True), ('none', 210, False), ('far', 112, True)):
        s += [(t, block(300., gap)), (t + .2, stand(0, 0, 0)), (t + .3, guard('t', 118, 0, 0)), (t + 1.6, aside), (t + 2.0, press('F')), (t + 2.5, which(n, want)), (t + 5.7, p.view_off)]
        s += [(t + 2.15 + .14 * k, p.pic('te_%s_%d' % (n, k), 900, 760)) for k in range(10)]
        s += [(t + 5.6, down(n, want)), (t + 5.8, gone)]
        t += 6.4
    go(sorted(s + [(t, p.note('end'))], key=lambda a: a[0]))


edge.long = 40


def distracted():
    """a guard hears something nine metres to one side, turns to it and walks there: she comes up behind him and takes him; and one who sees her cannot be taken"""
    from dh_sneak_test import stealth, V
    A = unreal.DHAlarm

    def alert():
        S['mood'] = H['t'].get_component_by_class(unreal.DHSensesComponent).get_mood()
        check(S['mood'] in (A.SUSPICIOUS, A.INVESTIGATING), 'he has heard it: %s' % S['mood'])

    def behind():
        """a step and a half behind him, wherever he is by now"""
        t, m = H['t'], p.me()
        w = t.get_actor_forward_vector()
        a = t.get_actor_location() - w * 105.
        m.set_actor_location(unreal.Vector(a.x, a.y, m.get_actor_location().z), False, True)
        turn(t.get_actor_rotation().yaw)
        S['mood'] = t.get_component_by_class(unreal.DHSensesComponent).get_mood()

    def taken():
        check('Take' in sneak().report(), 'taken while he is %s: %s' % (S['mood'], sneak().report()))

    def out():
        check(H['t'].is_subdued(), 'he is out of the fight')
    s = [(2.4, i.clear), (2.5, lambda: p.cmd('dh.Take ""')), (2.8, stand(-600, 0, 0)), (3.0, guard('t', 300, 0, 0)), (4.4, lambda: stealth().test_noise(i.SPOT['at'] + V(700, 900, 0), 16.0)),
         (6.0, alert), (6.6, behind), (6.8, press('F')), (7.3, taken), (7.6, p.pic('td_0', 900, 760)), (10.6, out), (10.8, gone), (11.0, p.note('end'))]
    go(s)


distracted.long = 25


def staff(bon):
    def f():
        import dh_wheel_test as wt
        a = wt.arms()
        if not bon:
            a.draw(-1)
            return
        wt.give(('WardStaff',))()
        for n in range(8):
            if a.draw(n):
                H['slot'] = n                                            # the last one she was given is the last slot that can be drawn
        a.draw(H.get('slot', 0))
    return f


def in_hand():
    import dh_wheel_test as wt
    import dh_fight_test as ft
    w = wt.arms().get_weapon()
    S['arm'] = '%s, style %s, %s' % (w and w.get_name(), ft.fighter().get_style(), sneak().report()[:40])


def more(only=None):
    """from the side (both), at a wall that stands further off than drawn, by the ankles, with the staff: each her own choice, none asked for by name"""
    seen = {}

    def which(n):
        def f():
            r = sneak().report() + (' | in hand %s' % S.get('arm') if n == 'staff' else '')
            seen[n] = next((w for w in ('SideR', 'Side', 'Wall', 'Low', 'Shaft', 'Hold', 'Kick', 'Throw') if w in r), '?')
            S['way'] = seen[n]
            say('%s: %s | %s' % (n, seen[n], r))
        return f

    def down(n, ok):
        def f():
            check(seen.get(n) in ok, '%s: she took %s' % (n, seen.get(n)))
            check(H['t'].is_subdued() and S['deep'] > -14 and S['fast'] < 1300, '%s: down, lowest %.0f cm, fastest %.0f cm/s (%s at %.2f s)' % (n, S['deep'], S['fast'], S.get('who'), S.get('when', 0)))
            if H.get('wall'):
                H.pop('wall').destroy_actor()
        return f
    s, t = [(2.4, i.clear), (2.5, lambda: p.cmd('dh.Take ""'))], 2.8
    #        name      her place and turn    low   what it may be                       the view
    for n, at, low, ok, side in (('left', (118, -92, 90), 1, ('Side',), 0), ('right', (118, 92, -90), 1, ('SideR',), 180), ('wall', (0, 0, 0), 0, ('Wall',), 75),
                                 ('low', (0, 0, 0), 1, ('Low',), 75), ('staff', (0, 0, 0), 1, ('Shaft',), 75)):
        if only and n not in only:
            continue
        s += [(t, stand(*at)), (t + .1, guard('t', 118, 0, 0)), (t + .2, lambda q='dh.Take ' + {'low': 'Low', 'wall': 'Wall'}.get(n, '""'): p.cmd(q))]
        s += [(t + .2, wall(74))] if n == 'wall' else []
        s += [(t + .2, staff(True))] if n == 'staff' else []
        s += [(t + .4, press('C'))] if low else []
        s += [(t + 1.4, p.look(yaw=side, pitch=-8)), (t + 1.85, in_hand), (t + 1.9, begin(n)), (t + 2.0, press('F')), (t + 2.6, which(n))]
        s += [(t + 1.95 + .04 * k, watch) for k in range(100)] + [(t + 2.2 + .3 * k, p.pic('tq_%s_%d' % (n, k), 900, 760)) for k in range(6)]
        s += [(t + 6.4, down(n, ok)), (t + 6.6, gone)]
        t += 6.9
    s += [(t, staff(False)), (t + .1, lambda: p.cmd('dh.Take ""')), (t + .5, p.note('end'))]
    go(sorted(s, key=lambda a: a[0]))


more.long = 110
