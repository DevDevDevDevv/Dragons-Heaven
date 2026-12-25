"""The look of shots (FDHImpact::Shot, Landed, LandedOn; effects in dh_shots.py), slowed down so that a flash can be seen.

    import dh_shot_test as t
    t.gallery()   # every flash and every impact, side by side: Saved/Pics/st_g<row>_<moment>.png
    t.guns()      # each gun fired at the wall of the cold store from behind her, and the marks afterwards: st_<gun>_<moment>.png
    t.surfaces()  # pistol and scatter gun at a wall and a crate aboard, the marks from close by; t.city(): sand and plaster"""
import unreal
import dh_play as p
import dh_ship_test as s
import dh_arsenal_test as a
from dh_shade_test import aboard

ROWS = [('NS_DH_FlashBall', 'NS_DH_FlashHeavy', 'NS_DH_FlashScrap'), ('NS_DH_FlashLong', 'NS_DH_FlashFlare', 'NS_DH_HitPlate'), ('NS_DH_HitSand', 'NS_DH_HitStone', 'NS_DH_HitWood'), ('NS_DH_HitHard', 'NS_DH_HitCloth', 'NS_DH_HitBody')]
SLOW, FAST = (lambda: p.cmd('slomo 0.1')), (lambda: p.cmd('slomo 1'))
DEEP = [0, 1., '']      # depth, width factor and another material, to find out why a mark is not seen
GUNS = ('SignalPistol', 'Courier', 'Marshal', 'Dromedary', 'Sweeper', 'Longreach', 'Levy')


def gallery():
    def row(names):
        def f():
            c = p.pc().player_camera_manager
            at, r = c.get_camera_location(), c.get_camera_rotation()
            fw, rt = r.get_forward_vector(), r.get_right_vector()
            for i, n in enumerate(names):
                e = unreal.load_asset('/Game/DragonsHeaven/FX/' + n)
                q = at + fw * 260 + rt * (-130 + 100 * i) + unreal.Vector(0, 0, -10)
                unreal.NiagaraFunctionLibrary.spawn_system_at_location(p.world(), e, q, unreal.MathLibrary.make_rot_from_x(rt))
        return f
    st, t = aboard() + [(8.9, s.put(52, -12, 20, yaw=180, pitch=0))], 11.
    for i, names in enumerate(ROWS):
        st += [(t, SLOW), (t + .2, row(names)), (t + .42, p.pic('st_g%d_a' % i, 1290, 597)), (t + 1.0, p.pic('st_g%d_b' % i, 1290, 597)), (t + 2.2, p.pic('st_g%d_c' % i, 1290, 597)), (t + 2.5, FAST)]
        t += 3.6
    p.run(st + [(t, FAST), (t + .1, s.say)], watch=s.where, every=8.0)


def fire(name, t, tag):
    return [(t, lambda: a.ar().grant(name)), (t + .15, a.draw(name)), (t + 1.3, p.key('RightMouseButton', 3.4)), (t + 2.2, SLOW), (t + 2.35, p.key('LeftMouseButton', .1)), (t + 2.52, p.pic('st_%s_a' % tag, 1290, 597)),
            (t + 2.95, p.pic('st_%s_b' % tag, 1290, 597)), (t + 3.7, p.pic('st_%s_c' % tag, 1290, 597)), (t + 3.9, FAST)]


def guns():
    st, t = aboard() + [(8.9, s.put(55.5, -12, 20, yaw=0, pitch=-2))], 10.6
    for n in GUNS:
        st += fire(n, t, n)
        t += 5.2
    p.run(st + [(t, FAST), (t + .3, p.pic('st_marks', 1290, 597)), (t + .6, s.say)], watch=s.where, every=8.0)


def near(tag, dist=130.):
    """says every mark there is and looks at the newest from close by"""
    def f():
        found = []
        for x in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.Actor):
            for d in x.get_components_by_class(unreal.DecalComponent):
                m = d.get_decal_material()
                if m and 'DH_Mark' in m.get_name():
                    found.append((d, m.get_name()))
        print('SHOT marks %s: %d, %s' % (tag, len(found), [n for _, n in found][-4:]))
        if found:
            d = found[-1][0]
            z = d.get_editor_property('decal_size')
            print('SHOT size', z, 'at', d.get_world_location(), 'on', d.get_attach_parent().get_name() if d.get_attach_parent() else None)
            if DEEP[0]:
                d.set_editor_property('decal_size', unreal.Vector(DEEP[0], z.y * DEEP[1], z.z * DEEP[1]))
            if DEEP[2]:
                d.set_decal_material(unreal.load_asset('/Game/DragonsHeaven/FX/' + DEEP[2]))
            at, n = d.get_world_location(), d.get_forward_vector() * -1.
            c = unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.CameraActor)[0]
            for k in (c.root_component, c.camera_component):
                k.set_mobility(unreal.ComponentMobility.MOVABLE)
            eye = at + n * dist + unreal.Vector(0, 0, dist * .3) + n.cross(unreal.Vector(0, 0, 1)) * dist * .5
            c.set_actor_location_and_rotation(eye, unreal.MathLibrary.find_look_at_rotation(eye, at), False, True)
            p.pc().set_view_target_with_blend(c)
    return f


def close(t, tag):
    return [(t, near(tag)), (t + .7, p.pic('st_mark_' + tag, 1290, 597)), (t + 1.2, p.view_off)]


def surfaces():
    """aboard: a wall, a crate; the pistol, then the scatter gun, and their marks from close by"""
    st, t = aboard() + [(8.9, s.put(58.5, -12, 20, yaw=0, pitch=2))], 10.6
    for n in ('Marshal', 'Sweeper'):
        st += fire(n, t, 'wall_' + n) + close(t + 4.4, 'wall_' + n)
        t += 6.2
    st += [(t, s.put(55.5, -9.5, 20, yaw=-35, pitch=-6))] + fire('Marshal', t + .4, 'crate') + close(t + 4.8, 'crate')
    p.run(st + [(t + 6.6, FAST), (t + 6.8, s.say)], watch=s.where, every=8.0)


def city():
    """before the gate: sand at her feet, then the wall"""
    look = lambda yaw, pitch: lambda: p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=pitch, yaw=p.me().get_actor_rotation().yaw + yaw))

    def go_on():
        m = p.me()
        m.set_actor_location(m.get_actor_location() + m.get_actor_forward_vector() * 1500 + m.get_actor_right_vector() * 900, False, True)
    st = [(.2, lambda: p.cmd('dh.DaySpeed 0')), (.3, lambda: p.cmd('dh.Hour 11')), (1., look(0, -14))]
    st += fire('Marshal', 1.2, 'sand') + close(5.6, 'sand') + [(7.4, go_on), (7.6, look(0, 6))] + fire('Marshal', 7.8, 'plaster') + close(12.2, 'plaster')
    p.run(st + [(14., FAST)])


def takes():
    for x in s.ship().get_components_by_class(unreal.StaticMeshComponent):
        if not x.get_editor_property('receives_decals'):
            x.set_editor_property('receives_decals', True)


VARIANTS = (('deep', [14, 1., '']), ('wide', [25, 3., '']), ('scar', [25, 1., 'M_DH_Scar']))


def looks(t, tag):
    st = close(t, tag + 'as')
    for n, d in VARIANTS:
        t += 1.8
        st += [(t, lambda d=d: DEEP.__setitem__(slice(None), d))] + close(t + .1, tag + n)
    return st + [(t + 1.5, lambda: DEEP.__setitem__(slice(None), [0, 1., '']))]


def why():
    """one shot at the wall, its mark with other depths and as a scar"""
    p.run(aboard() + [(8.9, s.put(56., -12, 20, yaw=0, pitch=2)), (10., takes)] + fire('Marshal', 10.6, 'why') + looks(15., 'a_') + [(22.5, s.say)])


def why_city():
    def go_on():
        m = p.me()
        m.set_actor_location(m.get_actor_location() + m.get_actor_forward_vector() * 1500 + m.get_actor_right_vector() * 900, False, True)
    p.run([(.2, lambda: p.cmd('dh.DaySpeed 0')), (.3, lambda: p.cmd('dh.Hour 11')), (1.2, go_on)] + fire('Marshal', 2., 'whyc') + looks(6.4, 'c_') + [(14., FAST)])
