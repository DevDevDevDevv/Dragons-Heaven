"""How she gets about: up onto what she has jumped at, the roll, a hurried crawl, and carrying somebody who died in a fight.
Never with the person's saved game: dh_play begins with dh.Save 0.

    import dh_moves_test as t
    t.climb()       # a row of blocks of different heights beside her in the open: which she climbs, which she clears, which she leaves alone
    t.roll()        # Alt with each way and with none
    t.aboard()      # on the airship under way: up onto a crate, a dead man carried off, a hurried crawl through a shaft
Pictures: Saved/Screenshots/WindowsEditor/mv_*.png"""
import math
import unreal
import dh_play as p
import dh_airship_test as a
from dh_interact_test import check, feet
from dh_sneak_test import sneak, vents, stealth, said
from dh_sneak_aboard_test import inside, view, H
from dh_watch_test import say, press, go

V = unreal.Vector
B = {}
CUBE = '/Engine/BasicShapes/Cube'


def climber():
    return p.me().get_component_by_class(unreal.DHClimbComponent)


def face(yaw):
    p.me().set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=yaw), True)
    p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=yaw + 28))


def block(high, deep=1500, top=None):
    """a block of that height, 1.2 m before her, on level ground"""
    def f():
        if 'at' not in B:
            B['at'] = feet()
        for o in B.pop('all', []):
            o.destroy_actor()
        at = B['at']
        p.me().set_actor_location(at + V(0, 0, 100), False, True)
        w = p.world()
        B['all'] = []
        for h, x, s in ((high / 2, 150 + deep / 2, (deep, 1600, high)), (-10, 0, (900, 900, 20))) + (((top, 150 + deep / 2, (deep, 1600, 20)),) if top else ()):
            was = set(unreal.GameplayStatics.get_all_actors_of_class(w, unreal.StaticMeshActor))
            p.cmd('summon /Script/Engine.StaticMeshActor')
            o = next(q for q in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.StaticMeshActor) if q not in was)
            c = o.static_mesh_component
            c.set_mobility(unreal.ComponentMobility.MOVABLE)
            c.set_static_mesh(unreal.load_asset(CUBE))
            c.set_collision_profile_name('BlockAll')
            o.set_actor_scale3d(V(s[0] / 100, s[1] / 100, s[2] / 100))
            o.set_actor_location_and_rotation(at + V(x, 0, h + 20), unreal.Rotator(0, 0, 0), False, True)
            B['all'].append(o)
        face(0)
    return f


def stands(high, what, up=True):
    def f():
        z = feet().z - B['at'].z - 20
        check((abs(z - high) < 12) == up, '%s: she stands %.0f cm up, the block is %.0f | %s' % (what, z, high, climber().report()))
    return f


def climb():
    """how high each is, what is to happen, and whether she runs at it"""
    R = [(60, 'cleared or stepped over', True), (110, 'a chest', True), (150, 'a crate', True), (210, 'two crates', True), (262, 'as high as she can', True), (330, 'too high', False)]
    S, t = [(1.0, p.on_foot)], 4.0
    for i, (h, what, up) in enumerate(R):
        S += [(t, block(h)), (t + 1.4, p.key('W', 1.9)), (t + 1.62, press('SpaceBar'))]
        S += [(t + 1.62 + k, lambda: say('%s | %s | %.0f up' % (climber().report(), sneak().report()[:90], feet().z - B['at'].z - 20))) for k in (.3, .5, .7, .9, 1.2)]
        if i in (1, 3):
            S += [(t + 1.62 + k, p.shot('mv_climb%d_%s' % (i, n))) for k, n in ((.45, 'a'), (.75, 'b'), (1.05, 'c'), (1.4, 'd'))]
        S += [(t + 4.4, stands(h, what, up))]
        t += 5.0
    S += [(t, block(150, 1500, 260)), (t + 1.4, p.key('W', 1.9)), (t + 1.62, press('SpaceBar')), (t + 4.4, stands(150, 'a shelf with no room to stand', False))]
    go(S + [(t + 4.8, p.note('end'))])


climb.long = 90


def roll():
    W = {}

    def before(k):
        return lambda: W.update({k: feet()})

    def after(k, least):
        def f():
            d = feet() - W[k]
            check(math.hypot(d.x, d.y) > least, '%s: %.0f cm, faces %.0f' % (k, math.hypot(d.x, d.y), p.me().get_actor_rotation().yaw))
        return f
    S, t = [(1.0, p.on_foot), (3.0, block(5, 10)), (4.0, lambda: p.me().set_actor_location(B['at'] + V(-350, 0, 115), False, True))], 5.0
    for k, keys in (('ahead', 'W'), ('back', 'S'), ('left', 'A'), ('no way', '')):
        S += [(t, before(k))] + ([(t, p.key(keys, .5))] if keys else []) + [(t + .1, press('LeftAlt')), (t + 1.3, after(k, 230))]
        if k in ('ahead', 'left'):
            S += [(t + .1 + d, p.shot('mv_roll_%s_%s' % (k, n))) for d, n in ((.18, 'a'), (.36, 'b'), (.54, 'c'), (.74, 'd'))]
        t += 2.2
    go(S + [(t, p.note('end'))])


def aboard():
    E = unreal.DHSneak

    def crate():
        """a stack she cannot clear: whatever crate stands nearest with a free side"""
        s = a.ship()
        f = s.get_actor_transform()
        at = unreal.MathLibrary.transform_location(f, V(8150, -1150 + 230, 500 + 96))
        p.me().set_actor_location(at, False, True)
        face(s.get_actor_rotation().yaw - 90)
        B['z'] = inside()[2]

    def up():
        x, y, z = inside()
        check(z > B['z'] + .9, 'on the crate: %.1f %.1f %.1f, from %.1f | %s' % (x, y, z, B['z'], climber().report()))

    def victim():
        import dh_sneak_aboard_test as s
        s.choose()

    def dies():
        if 'm' in H:
            unreal.GameplayStatics.apply_damage(H['m'], 9999, None, p.me(), unreal.DamageType)

    def beside():
        m = H['m']
        at = m.get_component_by_class(unreal.SkeletalMeshComponent).get_socket_location('spine_01')
        me = p.me()
        d = (me.get_actor_location() - at)
        n = math.hypot(d.x, d.y) or 1
        me.set_actor_location(V(at.x + d.x / n * 95, at.y + d.y / n * 95, me.get_actor_location().z + 4), False, True)
        yaw = math.degrees(math.atan2(-d.y, -d.x))
        me.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=yaw), True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-10, yaw=yaw + 35))
        check(m.can_be_carried(), 'the dead man can be carried')

    def carried():
        m = H['m']
        o = m.get_component_by_class(unreal.SkeletalMeshComponent).get_socket_location('pelvis')
        h = o.z - feet().z
        check(110 < h < 175 and sneak().get_mode() == E.HAUL, 'his hips lie %.0f cm above her feet | %s' % (h, sneak().report()[:140]))

    def hurry():
        B['x'] = inside()

    def went():
        d = math.dist(B['x'], inside())
        check(d > 2.6, 'in the shaft %.1f m in two seconds | %s' % (d, vents().report()[:120]))
    go([(2.4, a.at('Climb')), (2.8, a.safe()), (6.0, crate), (7.2, p.key('W', .95)), (7.35, press('SpaceBar')), (7.75, p.shot('mv_crate_a')), (8.0, p.shot('mv_crate_b')), (10.0, up), (10.1, p.shot('mv_crate_c')),
        (11.0, victim), (12.0, dies), (17.5, beside), (18.2, press('F')), (19.0, p.shot('mv_dead_a')), (21.5, carried), (21.6, p.shot('mv_dead_b')), (22.0, p.key('W', 1.5)), (22.9, p.shot('mv_dead_c')), (23.0, carried),
        (24.0, press('F')), (26.4, p.shot('mv_dead_d')), (26.5, lambda: check(sneak().get_mode() == E.NONE, 'laid down')),
        (28.0, a.to(54, -57.1, 38, -90)), (30.6, press('F')), (33.8, view(0)), (34.0, p.key('W+LeftShift', 4.0)), (35.0, hurry), (36.0, p.shot('mv_hurry')), (37.0, went), (38.5, p.note('end'))])


aboard.long = 120


def mouth():
    """where the person fell or could not get up on 24 December, on the ship under way: the mouth of the hold, straight on and into both corners;
    the great crate at 100.8/-23.6 (top 7.2, floor 5.0) in one go and by way of the two beside it; the crate alone in the middle"""
    TOP = 7.2

    def deck(what, past=None):
        def f():
            x, y, z = inside()
            # the foot of the great door is a step of its own, up to 0.7 m: she may stand on that
            check(4.9 < z < 5.8 and (past is None or x > past) and a.ship().holds(feet()), '%s: %.2f %.2f %.2f' % (what, x, y, z))
        return f

    def on(what, box, top):
        def f():
            x, y, z = inside()
            check(box[0] < x < box[1] and box[2] < y < box[3] and abs(z - top) < .12, '%s: %.2f %.2f %.2f, wanted z %.1f | %s' % (what, x, y, z, top, climber().report()))
        return f
    BIG = (99.5, 102.1, -24.9, -22.15)

    def leap(t, walk=.9):
        """runs, jumps, and lets go of W while she is on her way up"""
        return [(t, p.key('W', walk)), (t + .22, press('SpaceBar'))]
    S = [(2.4, a.at('Climb')), (2.8, a.safe()),
         (6.5, a.to(106, 0, 5, 0)), (7.3, p.key('W', 1.7)), (9.3, deck('in the mouth, before the door', 109)), (9.4, p.shot('mo_mouth')), (12.3, deck('three seconds on', 109)),
         (12.5, a.to(106.5, 4.5, 5, 40)), (13.2, p.key('W', 1.7)), (15.1, deck('its right corner', 108.5)), (15.2, p.shot('mo_right')),
         (15.8, a.to(106.5, -4.5, 5, -40)), (16.5, p.key('W', 1.7)), (18.4, deck('its left corner', 108.5)), (18.5, p.shot('mo_left')),
         (19.2, a.to(103.55, -22.6, 5, 180))] + leap(20.0) + [(20.55, p.shot('mo_big_a')), (23.0, on('the great crate in one go', BIG, TOP)), (23.1, p.shot('mo_big_b')),
         (23.8, a.to(101.28, -19.0, 5, -90))] + leap(24.6) + [(27.0, on('the crate of 1.2 m', (100.5, 102.05, -22.2, -20.5), 6.2)), (27.1, p.key('W', .6)), (27.2, press('SpaceBar')),
         (29.6, on('from there onto the great one', BIG, TOP)), (29.7, p.shot('mo_steps')),
         (30.4, a.to(99.93, -19.15, 5, -90))] + leap(31.2) + [(33.6, on('the crate of 0.9 m', (99.3, 100.6, -22.05, -20.65), 5.9)), (33.7, p.key('W', .6)), (33.8, press('SpaceBar')),
         (36.4, on('from there onto the great one', BIG, TOP)),
         (37.0, a.to(81.5, -8.9, 5, -90))] + leap(37.8) + [(40.4, on('the crate alone', (80.4, 82.6, -12.6, -10.4), 6.5)), (40.5, p.shot('mo_alone')), (41.0, p.note('end'))]
    go(S)


mouth.long = 130


def legs():
    """the docked ship from outside: the four legs under hold and engine room end below the floor inside, and still reach the ground"""
    def gear():
        for c in a.ship().get_components_by_class(unreal.StaticMeshComponent):
            if c.static_mesh and 'S_leg' in c.static_mesh.get_name():
                q, s = c.get_editor_property('relative_location'), c.get_editor_property('relative_scale3d')
                say('leg at %.0f %.0f: its foot %.2f, its top %.2f' % (q.x / 100, q.y / 100, q.z / 100 - 9 * s.z, q.z / 100 + .6 * s.z))
                check(abs(q.z / 100 - 9 * s.z) < .1 and (abs(q.y) > 3000 or q.z / 100 + .6 * s.z < 5), 'on the ground and not in a room')
    go([(2.4, a.at('Infiltrate')), (2.8, a.safe()), (8.0, a.to(134, -66, 1, 127)), (11.0, p.shot('leg_fore')), (11.2, gear), (11.6, a.to(-118, -58, 1, 45)), (14.4, p.shot('leg_aft')), (15.0, p.note('end'))])


legs.long = 130


def stairs():
    """the main stairs in the bow (fore3): with W alone from the passage onto the landing on 26 and 32, back out on 32, and up one flight. The third door, on 38, is locked"""
    def stands(what, x0, x1, z):
        def f():
            x, y, q = inside()
            check(x0 < x < x1 and abs(y) < 3 and abs(q - z) < .4, '%s: %.2f %.2f %.2f' % (what, x, y, q))
        return f
    go([(2.4, a.at('Climb')), (2.8, a.safe()),
        (6.5, a.to(82.6, 0, 26, 0)), (7.0, p.shot('st_a')), (7.5, p.key('W', 1.0)), (9.4, stands('through the door on 26', 86.3, 94, 26)), (9.5, p.shot('st_b')),
        (10.0, a.to(82.6, 0, 32, 0)), (11.0, p.key('W', 1.0)), (12.9, stands('through the door on 32', 86.3, 94, 32)), (13.0, p.shot('st_c')),
        (13.4, a.to(86.9, 0, 32, 180)), (14.2, p.key('W', 1.0)), (16.1, stands('out again on 32', 78, 85.7, 32)),
        (16.6, a.to(86.9, -1.4, 26, 0)), (17.4, p.key('W', 1.9)), (20.2, lambda: say('up the first flight: %.2f %.2f %.2f' % inside())), (20.6, p.note('end'))])


stairs.long = 110


def spots():
    """where the walk through the whole mission stuck twice, once more with W alone and nobody after her: is something solid there, or only somebody in the way"""
    S, n = [(2.4, a.at('Climb')), (2.8, a.safe())], 6.5
    for name, x, y, z, yaw, hold in (('door smoking-portraits', 72.8, -37.2, 38, 88, 1.0), ('inner, there', 78.4, -3.4, 38, 175, 1.0), ('inner, back', 71.5, -2.8, 38, -5, 1.0), ('inner, gate', 66.0, -1.6, 38, 175, 1.0),
                                     ('gangway of the command deck', 23.5, 1.1, 46, 180, 1.0), ('top of the flight in the crew hall', -10.4, -2.2, 21.6, 0, 1.4)):
        def begin(q=(x, y, z)):
            p.R['spot'] = q

        def end(name=name, want=hold * 3.2):
            q, s = inside(), p.R['spot']
            d = math.dist(q[:2], s[:2])
            check(d > want, '%s: %.1f m, to %.2f %.2f %.2f' % ((name, d) + tuple(q)))
        S += [(n, a.to(x, y, z, yaw)), (n + .1, begin), (n + 1.0, p.key('W', hold)), (n + hold + 1.7, end), (n + hold + 1.75, p.shot('sp_%d' % (len(S) // 5)))]
        n += hold + 2.4
    go(S + [(n, p.note('end'))])


spots.long = 120
