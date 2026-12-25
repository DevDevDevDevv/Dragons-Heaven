"""Light and shadow in the rooms of the airship. The cold store is seen as dev saw it on 25 December (deck 2, she stands at 49/-15.3 and looks to the corner by the
door). Pictures Saved/Pics/sh_<what>.png.

    cold()       the cold store with several sets of numbers, one after the other: they are written into ship_light.json for the length of the test only
    rooms()      one room of each kind by day, two by night, with the time of a picture, over her shoulder
"""
import json
import os
import unreal
import dh_play as p
import dh_ship_test as s

HER, YAW, PITCH = (49.0, -15.3, 20), 37.5, -16.0
WEST = dict(follow=False, way=[-0.93, 0.36])
W, H = 1720, 796                                                              # the shape of dev's picture
FILE = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()), 'DragonsHeaven/Data/ship_light.json')
KEEP = {}


def tune(top=None, **keys):
    """other numbers, until back() is called"""
    def f():
        KEEP.setdefault('text', open(FILE, encoding='utf-8', newline='').read())
        o = json.loads(KEEP['text'])
        o.update(top or {})
        o['keys'].update(keys)
        open(FILE, 'w', encoding='utf-8', newline='').write(json.dumps(o, indent=1))
        p.cmd('dh.Ship light')
    return f


def back():
    if 'text' in KEEP:
        open(FILE, 'w', encoding='utf-8', newline='').write(KEEP.pop('text'))
        p.cmd('dh.Ship light')


def aboard(hour=11):
    return [(.1, s.cmd('dh.DaySpeed 0')), (.2, s.cmd('dh.Hour %s' % hour)), (.3, s.cmd('dh.Ship come')), (.7, s.cmd('dh.Aboard ship')), (2.0, s.put(80, 14, 5))]


def perf(name):
    M = {}

    def a():
        M.update(t=p.R['t'], n=p.R['frames'])

    def b():
        print('SHADE %s: %.1f ms a picture' % (name, 1000 * (p.R['t'] - M['t']) / max(p.R['frames'] - M['n'], 1)))
    return a, b


SETS = [('was', dict(sun=0, vaults=[], most=0)), ('new', {}), ('fill', dict(sun_fill=.14, bounce=.6)), ('bounce', dict(bounce=1.0)), ('strong', dict(sun=1.8)), ('fine', dict(pane_long=165, pane_wide=165, bar_wide=12)), ('air', dict(shaft=.9)), ('west', dict(WEST))]
SHADES = [('deep', .75), ('mild', .5)]


def cold(sets=None, hours=(11, 22)):
    st, t = aboard() + [(8.8, s.cmd('dh.Ship light')), (9.0, s.put(*HER, yaw=YAW, pitch=PITCH))], 12.
    for h in hours:
        st += [(t, s.cmd('dh.Hour %s' % h))]
        t += .6
        for n, k in (sets or SETS) if h == hours[0] else (sets or SETS)[:2]:
            a, b = perf('%s %s' % (n, h))
            st += [(t, tune(**k)), (t + 1.3, a), (t + 2.5, b), (t + 2.6, p.pic('sh_%s_%s' % (n, h), W, H))]
            t += 3.5
        for n, k in SHADES if h == hours[0] and not sets else []:
            st += [(t, tune(dict(shade=k))), (t + 1.6, p.pic('sh_%s_%s' % (n, h), W, H))]
            t += 2.5
    p.run(st + [(t, back), (t + .2, s.say)], watch=s.where, every=8.0)


def debug(on):
    """what the paint gets: red the light of a place (its colour divided out), green whether it is painted as lit"""
    def f():
        unreal.MaterialLibrary.set_scalar_parameter_value(p.world(), unreal.load_asset('/Game/DragonsHeaven/Materials/MPC_DH_Weather'), 'DebugMode', 1.0 if on else 0.0)
    return f


PARTS = [('was', dict(sun=0, vaults=[], most=0)), ('none', dict(sun=0, sun_fill=0, roof=0)), ('sun', dict(sun_fill=0, roof=0)), ('fill', dict(sun=0, roof=0)), ('roof', dict(sun=0, sun_fill=0)), ('all', {})]
TRIES = [('a', dict(sun=1.3, sun_fill=.08)), ('b', dict(sun=1.3, sun_fill=.08, bounce=.2)), ('c', dict(sun=1.6, sun_fill=.05, bounce=.3, roof=1.3)), ('d', dict(sun=1.6, sun_fill=0, bounce=.1, roof=1.1)), ('e', dict(WEST, sun=1.4, sun_fill=.05, bounce=.25, slant=1.3))]


def light():
    """the light the paint gets in the cold store, source by source: Saved/Pics/sl_<what>.png"""
    st, t = aboard() + [(8.8, s.cmd('dh.Ship light')), (9.0, s.put(*HER, yaw=YAW, pitch=PITCH)), (11.5, debug(True))], 12.
    for n, k in PARTS:
        st += [(t, tune(**k)), (t + 2.0, p.pic('sl_%s' % n, W, H))]
        t += 3.0
    st += [(t, debug(False))]
    for n, k in TRIES:
        st += [(t + .1, tune(**k)), (t + 2.0, p.pic('st_%s' % n, W, H))]
        t += 3.0
    p.run(st + [(t + .1, back), (t + .2, s.say)], watch=s.where, every=8.0)


SPOTS = [('cold', HER, YAW, PITCH), ('cold2', (49.2, -10.5, 20), -60, -14), ('cold3', (57.5, -23.5, 20), 140, -14), ('galley', (23, -24, 20), 40, -12), ('surgery', (24, 8, 26), 45, -12), ('sickbay', (47, 9, 26), 20, -12), ('lab', (4, 9, 32), 35, -12), ('barracks', (0, 60, 26), 60, -10), ('gangway', (50, 0, 20), 180, -10),
         ('cargo', (58.5, -20, 12), 160, -12), ('hold', (80, 14, 5), -20, -8), ('mess', None, 30, -12), ('garden', (-5, -52, 46), 25, -10), ('command', (75, -8, 46), 20, -10), ('engine', (-40, 0, 5), 180, -8)]


OLD = (dict(shade=0), dict(sun=0, vaults=[], most=0))                           # as it was before 25 December: every lamp without shadows


def rooms(hours=(11, 22), only=None, old=True):
    import dh_ship_light_test as l
    st, t = aboard() + [(8.7, s.cmd('r.Shadow.Virtual.SMRT.RayCountLocal 2')), (8.75, s.cmd('r.Shadow.Virtual.SMRT.SamplesPerRayLocal 4')), (8.8, s.cmd('dh.Ship light'))], 9.
    for h in hours:
        st += [(t, s.cmd('dh.Hour %s' % h))]
        t += .5
        for n, at, yaw, pitch in SPOTS:
            if only and n not in only or h != hours[0] and n not in ('cold', 'cold3', 'cargo', 'gangway', 'garden', 'surgery', 'barracks'):
                continue
            st += [(t, s.put(*l._spot(n, at), yaw=yaw, pitch=pitch))]
            for what in ('old', 'new') if old and h == hours[0] else ('new',):
                a, b = perf('%s %s %s' % (n, h, what))
                st += [(t + .1, tune(OLD[0], **OLD[1]) if what == 'old' else tune()), (t + 1.7, a), (t + 2.9, b), (t + 3.0, p.pic('sr_%s_%s%s' % (n, h, '_old' if what == 'old' else ''), W, H))]
                t += 3.6
    p.run(st + [(t, back), (t + .2, s.say)], watch=s.where, every=8.0)


COSTS = [('old', None), ('new', {}), ('no shaft', dict(shaft=0)), ('no bars', dict(bars=0)), ('no roof', dict(roof=0)), ('three bays', dict(most_sun=3)), ('one bay', dict(most_sun=1)), ('no sun', dict(sun=0, most_sun=0)), ('new', {}), ('old', None)]


def cost():
    """what each part of the light costs in the cold store: every line stands still for three seconds"""
    st, t = aboard() + [(8.8, s.cmd('dh.Ship light')), (9.0, s.put(*HER, yaw=YAW, pitch=PITCH))], 12.
    for n, k in COSTS:
        a, b = perf('cost ' + n)
        st += [(t, tune(OLD[0], **OLD[1]) if k is None else tune(**k)), (t + 1.6, a), (t + 4.6, b)]
        t += 4.8
    p.run(st + [(t, back), (t + .2, s.say)], watch=s.where, every=8.0)


SW = [('old', None, ''), ('new', {}, ''), ('nothrow', dict(throw=False), ''), ('rays1', {}, 'r.Shadow.Virtual.SMRT.RayCountLocal 1'), ('rays4', {}, 'r.Shadow.Virtual.SMRT.RayCountLocal 4'), ('coarse', {}, 'r.Shadow.Virtual.ResolutionLodBiasLocal 1.5'),
      ('nobars', dict(bars=0), ''), ('two', dict(most=2), ''), ('none', dict(most=0, most_lamps=0), '')]
BACK = ['r.Shadow.Virtual.SMRT.RayCountLocal', 'r.Shadow.Virtual.ResolutionLodBiasLocal']


def gpu(spot='cold'):
    """the card's own times in one room, switch by switch: read with Saved/Team/agent6/gpuab.py"""
    was = {c: unreal.SystemLibrary.get_console_variable_float_value(c) for c in BACK}
    print('SHADE switches were', was)
    at, yaw, pitch = next(x[1:] for x in SPOTS if x[0] == spot)
    st, t = aboard() + [(8.6, s.cmd('r.ProfileGPU.ShowUI 0')), (8.7, s.cmd('r.ProfileGPU.ThresholdPercent 0')), (8.8, s.cmd('dh.Ship light')), (9.0, s.put(*at, yaw=yaw, pitch=pitch))], 12.

    def set_(k, c):
        def f():
            for x, v in was.items():
                p.cmd('%s %g' % (x, v))
            (tune(OLD[0], **OLD[1]) if k is None else tune(**k))()
            c and p.cmd(c)
        return f
    for n, k, c in SW:
        a, b = perf('gpu ' + n)
        st += [(t, set_(k, c)), (t + 1.6, a), (t + 3.6, b), (t + 3.7, (lambda n: lambda: print('AB %s base' % n))(n)), (t + 3.8, s.cmd('ProfileGPU'))]
        t += 4.4
    p.run(st + [(t, set_({}, '')), (t + .1, back), (t + .2, s.say)], watch=s.where, every=8.0)


def before_sun(room=(46, -28, 60, -5, 25), slant=1.25):
    """What throws a shadow between the panes of a room and the sun: printed, for the light as it stands now."""
    ship = s.ship().get_actor_transform()
    d = None
    for a in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.DirectionalLight):
        d = ship.inverse_transform_direction(a.get_actor_forward_vector())
        break
    n = max((d.x ** 2 + d.y ** 2) ** .5, .001)
    ux, uy = d.x / n * slant, d.y / n * slant
    print('SHADE sun %.2f %.2f %.2f' % (d.x, d.y, d.z))
    seen = {}
    for c in unreal.ObjectIterator(unreal.PrimitiveComponent):
        if c.get_world() != p.world() or not c.get_editor_property('cast_shadow') or not c.is_visible():
            continue
        o, e, _ = unreal.SystemLibrary.get_component_bounds(c)
        q = ship.inverse_transform_location(o)
        ex, ey = (e.y, e.x) if abs(ship.rotation.rotator().yaw) % 180 > 45 else (e.x, e.y)
        lo, hi = (q.z - e.z) / 100, (q.z + e.z) / 100
        if hi < room[4] + .1 or lo > room[4] + 25:
            continue
        up = max(min(hi, room[4] + 25) - room[4], 0)
        bx, by = -ux * up, -uy * up
        if q.x / 100 + ex / 100 < room[0] + min(bx, 0) or q.x / 100 - ex / 100 > room[2] + max(bx, 0) or q.y / 100 + ey / 100 < room[1] + min(by, 0) or q.y / 100 - ey / 100 > room[3] + max(by, 0):
            continue
        m = c.get_editor_property('static_mesh') if isinstance(c, unreal.StaticMeshComponent) else None
        k = '%s/%s %s' % (c.get_owner().get_class().get_name(), c.get_class().get_name(), m.get_name() if m else '')
        seen[k] = seen.get(k, 0) + 1
    for k in sorted(seen, key=lambda k: -seen[k])[:40]:
        print('SHADE before it: %d %s' % (seen[k], k))


def final():
    """dev's scene, large, as the game has it: Saved/Pics/sf_<hour>.png"""
    st, t = aboard() + [(8.8, s.cmd('dh.Ship light')), (9.0, s.put(*HER, yaw=YAW, pitch=PITCH))], 12.
    for h in (8, 11, 14, 17, 22):
        st += [(t, s.cmd('dh.Hour %s' % h)), (t + 2.2, p.pic('sf_%s' % h, 2732, 1264))]
        t += 3.2
        if h in (11, 14):
            st += [(t, before_sun), (t + .3, s.say)]
            t += .6
    p.run(st + [(t, s.say)], watch=s.where, every=8.0)


def proto():
    """tries one sun for the whole room, from far outside (before it goes into the source)"""
    V = unreal.Vector
    G = {}

    def ship():
        return next(a for a in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.Actor) if a.get_class().get_name() == 'DHAirship')

    def prims():
        out = []
        for a in unreal.GameplayStatics.get_all_actors_of_class(p.world(), unreal.Actor):
            out += [(a, c) for c in a.get_components_by_class(unreal.PrimitiveComponent)]
        return out

    def sun(slant=1.1, far=3000., cell=(165, 330), wide=12., soft=.015, edge=90., lf=True, cast=True):
        def f():
            a = ship()
            T = a.get_actor_transform()
            L = [G['c']] if 'c' in G else [c for c in a.get_components_by_class(unreal.SpotLightComponent) if c.get_editor_property('light_function_material') and c.is_visible()]
            G['c'] = L[0]
            print('SHADE proto suns', len(L), [c.get_editor_property('intensity') for c in L])
            c = L[0]
            half, h = V(700, 1150, 500), 500.
            floor = V(5300, -1650, 2000)
            way = V(-0.93, 0.36, 0)
            n = (1 + slant * slant) ** .5
            d = V(way.x * slant / n, way.y * slant / n, -1 / n)
            at = floor + V(0, 0, h * .5) - d * far
            rot = unreal.MathLibrary.make_rot_from_x(d)
            c.set_relative_location(at, False, False)
            c.set_relative_rotation(rot, False, False)
            c.set_inner_cone_angle(28.)
            c.set_outer_cone_angle(29.)
            c.set_attenuation_radius(far * 2.)
            c.set_light_falloff_exponent(.2)
            c.set_source_radius(far * .008)
            m = unreal.MaterialLibrary.create_dynamic_material_instance(p.world(), unreal.load_asset('/Game/DragonsHeaven/Ship/Materials/M_DH_ShipSun'))
            col = lambda v: unreal.LinearColor(v.x, v.y, v.z, 0)
            m.set_vector_parameter_value('At', col(at - floor))
            m.set_vector_parameter_value('Dir', col(rot.get_forward_vector()))
            m.set_vector_parameter_value('Right', col(rot.get_right_vector()))
            m.set_vector_parameter_value('Up', col(rot.get_up_vector()))
            m.set_vector_parameter_value('Half', col(half))
            m.set_vector_parameter_value('Cell', unreal.LinearColor(cell[0], cell[1], 0, 0))
            for k, v in dict(Edge=edge, Wide=wide, Soft=soft).items():
                m.set_scalar_parameter_value(k, v)
            c.set_light_function_scale(V(1, 1, 1))
            c.set_light_function_material(m if lf else None)
            c.set_cast_shadows(cast)
            G['m'] = m
        return f

    def above(off=True):
        def f():
            T = ship().get_actor_transform()
            if not off:
                for c in G.pop('off', []):
                    c.set_cast_shadow(True)
                return
            G['off'] = []
            for a, c in prims():
                if not c.is_visible() or not c.get_editor_property('cast_shadow'):
                    continue
                o, e, r = unreal.SystemLibrary.get_component_bounds(c)
                q = unreal.MathLibrary.inverse_transform_location(T, o)
                e = V(e.y, e.x, e.z) if abs(T.rotation.rotator().get_forward_vector().y) > .7 else e
                if q.z - e.z > 2440 and q.z - e.z < 5500 and abs(q.x - 6300) < 2600 + e.x and abs(q.y + 1900) < 2200 + e.y:
                    G['off'].append(c)
                elif q.z + e.z > 2560 and abs(q.x - 6300) < 2600 + e.x and abs(q.y + 1900) < 2200 + e.y:
                    m = c.get_editor_property('static_mesh') if isinstance(c, unreal.StaticMeshComponent) else None
                    G['off'].append(c)
                    print('SHADE spans', m and m.get_name(), a.get_name(), c.get_name(), [round(x) for x in (q.x, q.y, q.z, e.x, e.y, e.z)])
            for c in G['off']:
                c.set_cast_shadow(False)
            print('SHADE no longer casting', len(G['off']))
        return f
    def own(cast):
        def f():
            T = ship().get_actor_transform()
            for a, c in prims():
                if not c.is_visible() or not isinstance(c, unreal.StaticMeshComponent) or not c.static_mesh:
                    continue
                o, e, r = unreal.SystemLibrary.get_component_bounds(c)
                q = unreal.MathLibrary.inverse_transform_location(T, o)
                e = V(e.y, e.x, e.z) if abs(T.rotation.rotator().get_forward_vector().y) > .7 else e
                if abs(q.x - 5300) < 700 and abs(q.y + 1650) < 1150 and abs(q.z - 2250) < 330 and e.y > 300:
                    print('SHADE own', c.static_mesh.get_name(), [round(x) for x in (q.x, q.y, q.z, e.x, e.y, e.z)], [(m.get_name(), m.get_base_material().get_editor_property('two_sided')) for m in c.get_materials() if m])
                    c.set_cast_shadow(cast)
        return f
    keys = dict(most_sun=1, most=1, follow=False, way=[-0.93, 0.36], sun=1.0, sun_fill=.07)
    st, t = aboard() + [(8.8, s.cmd('dh.Ship light')), (9.0, s.put(*HER, yaw=YAW, pitch=PITCH))], 12.
    for n, fs in [('b', [tune(**dict(keys, most=0)), sun()]), ('c', [tune(**keys), above(), sun(lf=False)]), ('d', [sun()]), ('e', [sun(cell=(330, 330), wide=16)]), ('f', [sun(slant=.8, cell=(330, 330))]), ('a', [own(False)])]:
        for f in fs:
            st += [(t, f)]
            t += .5
        a, b = perf('proto ' + n)
        st += [(t + .8, a), (t + 2.0, b), (t + 2.1, p.pic('sp_%s' % n, W, H))]
        t += 3.0
    p.run(st + [(t, above(False)), (t + .1, back), (t + .2, s.say)], watch=s.where, every=8.0)


FACES = [('galley', (27, -20.5, 20), 200), ('garden', (0, -50, 46), 200), ('cold', (50.6, -9, 20), 250), ('cold', (57.5, -22.5, 20), 200), ('lab', (8, 12, 32), 200), ('mess', None, 210)]


def faces(hours=(11,)):
    """Avocet from the front, in the sun and in the shade: Saved/Pics/sf_her<number>.png"""
    import dh_ship_light_test as l
    st, t = aboard() + [(8.8, s.cmd('dh.Ship light'))], 9.
    for h in hours:
        st += [(t, s.cmd('dh.Hour %s' % h))]
        for i, (n, at, yaw) in enumerate(FACES):
            at = l._spot(n, at)

            def turn(yaw=yaw):
                p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-6, yaw=s.ship().get_actor_rotation().yaw + yaw + 155))
            st += [(t + .3, s.put(*at, yaw=yaw, pitch=-6)), (t + .8, turn), (t + 2.6, p.pic('sf_her%d_%s' % (i, h), 1280, 720))]
            t += 3.0
    p.run(st + [(t, s.say)], watch=s.where, every=8.0)


def two():
    """Why hardly any sun came into the cold store at 14 o'clock: Saved/Pics/s2_<what>.png"""
    st, t = aboard(14) + [(8.8, s.cmd('dh.Ship light')), (9.0, s.put(*HER, yaw=YAW, pitch=PITCH))], 12.
    for n, k in (('as', {}), ('noshadow', dict(most=0)), ('nobars', dict(bars=0, edge=0)), ('near', dict(sun_far=600)), ('far', dict(sun_far=4500)), ('steep', dict(slant_most=.8)), ('strong', dict(sun=4))):
        st += [(t, tune(**k)), (t + 2.0, p.pic('s2_%s' % n, 1290, 597))]
        t += 2.6
    st += [(t, back)]
    for h in (13, 15, 16):
        st += [(t + .1, s.cmd('dh.Hour %s' % h)), (t + 2.2, p.pic('s2_h%s' % h, 1290, 597))]
        t += 2.8
    p.run(st + [(t, back), (t + .2, s.say)], watch=s.where, every=8.0)


FOUR = [x for x in SPOTS if x[0] in ('galley', 'surgery', 'sickbay', 'lab')]


def four(tag='was', hours=(14, 22), size=(2580, 1194), sets=None, first=None):
    """dev's four rooms (the message about the film of 1988), each from the player's camera: Saved/Pics/sv_<tag>_<room>_<hour>.png, with the time of a picture"""
    st, t = aboard(hours[0]) + [(8.8, first or s.cmd('dh.Ship light'))], 14. if first else 10.      # first: other numbers for the whole run, the lamps need some seconds after a change
    for h in hours:
        st += [(t, s.cmd('dh.Hour %s' % h))]
        t += .5
        for n, at, yaw, pitch in FOUR:
            st += [(t, s.put(*at, yaw=yaw, pitch=pitch))]
            for g, k in (sets or {tag: None}).items():
                a, b = perf('%s %s %s' % (g, n, h))
                st += [(t + .1, k or (lambda: None)), (t + 2.2, a), (t + 4.0, b), (t + 4.1, p.pic('sv_%s_%s_%s' % (g, n, h), *size))]
                t += 5.
    p.run(st + [(t, back), (t + .2, s.say)], watch=s.where, every=8.0)


FOUR = [('galley', (23, -24, 20), 40, -12), ('surgery', (29, 9, 26), 62, -14), ('sickbay', (49, 13, 26), 8, -12), ('lab', (4, 9, 32), 35, -12)]


def soft():
    """the paint of the ship while the eye is aboard"""
    return next(c for c in s.ship().get_components_by_class(unreal.PostProcessComponent))


def grade(sat=1., low=(1, 1, 1), mid=(1, 1, 1), high=(1, 1, 1), dull=1., **keys):
    """tries a colour of a room before it goes into the source: light and shade of the finished picture; the rest is written into ship_light.json for a while"""
    top = {k: keys.pop(k) for k in list(keys) if k in ('shade', 'shade_hue', 'shade_night', 'shade_night_hue', 'tint', 'cold', 'calm', 'day', 'dark', 'bright')}

    def f():
        c = soft()
        q = c.get_editor_property('settings')
        for k, v in dict(color_saturation=(sat, sat, sat, 1), color_gain_shadows=(*low, 1), color_gain_midtones=(*mid, 1), color_gain_highlights=(*high, 1)).items():
            q.set_editor_property('override_' + k, True)
            q.set_editor_property(k, unreal.Vector4(*v))
        c.set_editor_property('settings', q)
        tune(top, **keys)()
    return f


TONES = dict(a=grade(1.12, (.90, 1.02, 1.08), (1., 1.05, .94), (1.03, 1.01, .93)),
             b=grade(1.12, (.90, 1.02, 1.08), (1., 1.05, .94), (1.03, 1.01, .93), shade=.6, shade_hue=[.16, .36, .42]),
             c=grade(1.2, (.80, 1.04, 1.16), (1., 1.10, .90), (1.05, 1.02, .88), shade=.7, shade_hue=[.22, .46, .52], sun=1.8))


def looks(**rooms):
    """other numbers in the looks of rooms, until back() is called: looks(galley=dict(haze=.02))"""
    o = json.loads(KEEP.get('text') or open(FILE, encoding='utf-8', newline='').read())['looks']
    for n, k in rooms.items():
        o.setdefault(n, {}).update(k)
    return tune(dict(looks=o))


ROOM_ID = dict(galley='galley', surgery='surgery', sickbay='sickbay', lab='laboratory')


def contact(length):
    """short shadows drawn from the picture itself, where a leg stands on the floor"""
    def f():
        n = 0
        for c in s.ship().get_components_by_class(unreal.SpotLightComponent):
            if c.get_editor_property('light_function_material') and c.is_visible():
                c.set_editor_property('contact_shadow_length', length)
                n += 1
        print('SHADE contact', length, 'on', n)
    return f


OTHER = [x for x in SPOTS if x[0] in ('cold', 'barracks', 'gangway', 'hold', 'mess', 'garden', 'command', 'engine', 'cargo')] + [('wash', (14, 40, 26), 60, -12), ('laundry', (-26, 8, 20), 45, -12), ('pantry', (-56, 0, 38), 60, -12), ('wardroom', None, 20, -10), ('records', None, 20, -10)]


def others(tag='o', hour=14):
    """the other rooms, one picture each: Saved/Pics/sw_<tag>_<room>.png"""
    import dh_ship_light_test as l
    st, t = aboard(hour) + [(8.8, s.cmd('dh.Ship light'))], 10.
    for n, at, yaw, pitch in OTHER:
        st += [(t, s.put(*l._spot(n, at), yaw=yaw, pitch=pitch)), (t + 2.4, p.pic('sw_%s_%s' % (tag, n), 1290, 597))]
        t += 3.
    p.run(st + [(t, s.say)], watch=s.where, every=8.0)
