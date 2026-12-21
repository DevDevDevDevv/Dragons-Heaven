"""Builds the Dragon's Heaven desert level: terrain, sky, light, rocks, ruins, machinery, city."""
import math
import random
import unreal
from dhkit import *

MESH = ROOT + '/Meshes/'
MAT = ROOT + '/Materials/'
SUN_DIR = (-0.35, -0.85, 0.40)          # points at the sun


def world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def ground(x_m, y_m):
    """Trace the terrain. Returns z in cm (or None). While simulating it traces the running world."""
    s = unreal.Vector(x_m * 100.0, y_m * 100.0, 100000.0)
    e = unreal.Vector(x_m * 100.0, y_m * 100.0, -20000.0)
    pw = unreal.EditorLevelLibrary.get_pie_worlds(False)
    if pw:
        w = pw[0]
        ignore = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor)
                  if not a.get_name().startswith('StaticMeshActor') or a.get_actor_label() != 'DH_Terrain']
    else:
        w = world()
        terrain = find('DH_Terrain')
        ignore = [a for a in actors('DH_') if a != terrain]
    hit = unreal.SystemLibrary.line_trace_single(w, s, e, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, ignore, unreal.DrawDebugTrace.NONE, False)
    if hit is None:
        return None
    t = hit.to_tuple()
    return t[4].z if t[0] else None


_TR = None      # a Tracer shared by place() during bulk builds (set with fast_traces())


def fast_traces(on=True):
    global _TR
    _TR = Tracer() if on else None
    return _TR


def clear(prefix):
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in actors(prefix):
        sub.destroy_actor(a)


def place(mesh, x, y, yaw=0.0, scale=1.0, sink=0.0, stencil=0, label=None, folder='DH', pitch=0.0, roll=0.0,
          mats=None, z_abs=None, shadow=True, suffix=None):
    if z_abs is not None:
        z = z_abs
    elif _TR is not None:
        z = (_TR.z(x, y) or 0.0) * 100.0
    else:
        z = ground(x, y) or 0.0
    a = spawn(unreal.StaticMeshActor, (x * 100.0, y * 100.0, z - sink * 100.0), label=label, folder=folder)
    if _TR is not None:
        _TR.ignore.append(a)
    a.set_actor_rotation(unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw), False)
    sc = scale if isinstance(scale, (tuple, list)) else (scale, scale, scale)
    a.set_actor_scale3d(unreal.Vector(*sc))
    c = a.static_mesh_component
    sm = load(MESH + mesh)
    c.set_static_mesh(sm)
    c.set_mobility(unreal.ComponentMobility.STATIC)
    if mats is not None:
        if not isinstance(mats, (list, tuple)):
            mats = [mats] * len(sm.static_materials)
        for i, m in enumerate(mats):
            if m is not None:
                c.set_material(i, m)
    if suffix:
        for i, sl in enumerate(sm.static_materials):
            p = MAT + str(sl.material_slot_name) + suffix
            if eal.does_asset_exist(p):
                c.set_material(i, load(p))
    if stencil:
        c.set_render_custom_depth(True)
        c.set_custom_depth_stencil_value(stencil)
    c.set_cast_shadow(shadow)
    return a


def build_base():
    clear('DH_')
    w = world()
    for cmd in ['r.CustomDepth 3', 'r.DynamicGlobalIlluminationMethod 0', 'r.ReflectionMethod 0', 'r.Shadow.Virtual.Enable 0',
                'r.AntiAliasingMethod 1', 'r.VolumetricFog 0', 'r.DistanceFieldShadowing 0', 'r.AOGlobalDistanceField 0',
                'r.GenerateMeshDistanceFields 0', 'r.DefaultFeature.AutoExposure 0', 'r.MotionBlurQuality 0', 'r.BloomQuality 0']:
        unreal.SystemLibrary.execute_console_command(w, cmd)
    t = place('SM_DH_Terrain', 0, 0, label='DH_Terrain', folder='DH/Terrain', mats=load(MAT + 'M_DH_Sand'), z_abs=0.0)
    # terrain writes custom depth (stencil 0) so outlines of hidden objects cannot show through dunes
    t.static_mesh_component.set_render_custom_depth(True)
    t.static_mesh_component.set_custom_depth_stencil_value(0)
    sky = place('SM_DH_SkyDome', 0, 0, scale=12000.0, label='DH_SkyDome', folder='DH/Sky', mats=load(MAT + 'M_DH_Sky'), z_abs=0.0, shadow=False)
    sky.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    # the one sun
    sun = spawn(unreal.DirectionalLight, (0, 0, 30000), label='DH_Sun', folder='DH/Sky')
    yaw = math.degrees(math.atan2(-SUN_DIR[1], -SUN_DIR[0]))
    pitch = -math.degrees(math.asin(SUN_DIR[2] / math.sqrt(sum(v * v for v in SUN_DIR))))
    sun.set_actor_rotation(unreal.Rotator(roll=0, pitch=pitch, yaw=yaw), False)
    lc = sun.light_component
    lc.set_mobility(unreal.ComponentMobility.MOVABLE)
    lc.set_intensity(math.pi)
    lc.set_light_color(unreal.LinearColor(1, 1, 1, 1))
    for k, v in dict(dynamic_shadow_distance_movable_light=42000.0, dynamic_shadow_cascades=4, cascade_distribution_exponent=3.2,
                     shadow_bias=0.35, shadow_slope_bias=0.6, atmosphere_sun_light=False, indirect_lighting_intensity=0.0).items():
        try:
            lc.set_editor_property(k, v)
        except Exception as ex:
            print('sun prop', k, ex)
    # post process: painterly pass plus a plain display transform (no filmic tonemapper)
    ppv = spawn(unreal.PostProcessVolume, (0, 0, 0), label='DH_PostProcess', folder='DH/Sky')
    ppv.set_editor_property('unbound', True)
    s = ppv.get_editor_property('settings')
    wb = unreal.WeightedBlendables()
    wb.set_editor_property('array', [unreal.WeightedBlendable(1.0, load(MAT + 'PP_DH_Paint')), unreal.WeightedBlendable(1.0, load(MAT + 'PP_DH_Display'))])
    s.set_editor_property('weighted_blendables', wb)
    over = dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_bias=0.0, auto_exposure_apply_physical_camera_exposure=False,
                bloom_intensity=0.0, ambient_occlusion_intensity=0.0, motion_blur_amount=0.0, vignette_intensity=0.0,
                lens_flare_intensity=0.0, scene_fringe_intensity=0.0, film_grain_intensity=0.0,
                dynamic_global_illumination_method=unreal.DynamicGlobalIlluminationMethod.NONE,
                reflection_method=unreal.ReflectionMethod.NONE)
    for k, v in over.items():
        try:
            s.set_editor_property('override_' + k, True)
            s.set_editor_property(k, v)
        except Exception as ex:
            print('pp prop', k, ex)
    ppv.set_editor_property('settings', s)
    return t


def build_rocks(seed=7):
    clear('DH_Rock')
    clear('DH_Boulder')
    rock = load(MAT + 'M_DH_Rock')
    far = mi('MI_DH_Rock_Far', rock, scalars=dict(Scale=6.0))
    rnd = random.Random(seed)
    # a few big formations, spread wide apart (medium outcrops removed at the user's request)
    spots = [('SM_DH_Rock_MesaA', -55, 118, 30, 1.0, 1.5), ('SM_DH_Rock_MesaB', 285, -165, 110, 1.0, 2.0),
             ('SM_DH_Rock_SpireA', 236, -64, 0, 1.0, 1.0), ('SM_DH_Rock_MesaA', 430, 190, 200, 1.3, 2.0),
             ('SM_DH_Rock_SpireA', -130, 160, 40, 1.2, 1.0), ('SM_DH_Rock_MesaB', -260, -330, 10, 1.5, 3.0),
             ('SM_DH_Rock_SpireB', 520, -120, 20, 1.6, 1.0)]
    for i, (m, x, y, yaw, sc, sink) in enumerate(spots):
        place(m, x, y, yaw, sc, sink, stencil=1, label='DH_Rock_%02d' % i, folder='DH/Rocks', mats=rock)
    # wind-carved yardangs (tails point downwind), hoodoos, and tilted strata ledges breaking out of the sand
    forms = [('SM_DH_Rock_YardangB', 262, 14, WIND_YAW - 6, 1.5, 0.3, 0, 0), ('SM_DH_Rock_YardangA', -96, -8, WIND_YAW - 4, 1.4, 0.5, 0, 0),
             ('SM_DH_Rock_Hoodoo', -30, 100, 30, 1.0, 0.8, 0, 0), ('SM_DH_Rock_Hoodoo', 152, 64, 200, 1.0, 0.8, 0, 0)]
    for i, (m, x, y, yaw, sc, sink, pitch, roll) in enumerate(forms):
        place(m, x, y, yaw, sc, sink, stencil=1, label='DH_Rock_F%02d' % i, folder='DH/Rocks/Forms', mats=rock, pitch=pitch, roll=roll)
    # scree: loose stones shed around the outcrops and scattered on the gravel flats
    k = 0
    for (m, x, y, yaw, sc, sink, pitch, roll) in forms + [(s[0], s[1], s[2], 0, s[4], 0, 0, 0) for s in spots]:
        rr = 6.0 if isinstance(sc, (tuple, list)) else (5.0 + 5.0 * sc if 'Mesa' not in m else 26.0 * sc)
        for _ in range(2 if 'Slab' in m or 'Mesa' in m else 1):
            ang = rnd.uniform(0, 6.283)
            d = rr * rnd.uniform(0.75, 1.25)
            s2 = rnd.uniform(0.8, 1.6)
            place('SM_DH_Scree_' + rnd.choice('AB'), x + math.cos(ang) * d, y + math.sin(ang) * d, rnd.uniform(0, 360), (s2, s2, s2 * rnd.uniform(0.9, 1.4)), 0.03,
                  stencil=1, label='DH_Rock_Scree_%02d' % k, folder='DH/Rocks/Scree', mats=rock)
            k += 1
    for _ in range(5):
        s2 = rnd.uniform(0.9, 1.8)
        place('SM_DH_Scree_' + rnd.choice('AB'), rnd.uniform(-90, 250), rnd.uniform(-40, 48), rnd.uniform(0, 360), (s2, s2, s2), 0.03,
              stencil=1, label='DH_Rock_Scree_%02d' % k, folder='DH/Rocks/Scree', mats=rock)
        k += 1
    # distant mesas ring the horizon
    for i, (x, y, sc, yaw) in enumerate([(1500, -1500, 1.0, 0), (2300, 2100, 1.3, 50), (-900, 2300, 1.1, 120), (-2400, -700, 1.4, 200),
                                        (400, -2700, 1.2, 290), (2900, -2300, 0.9, 160), (-1900, 1500, 0.8, 30), (3300, 600, 0.7, 240)]):
        place('SM_DH_Rock_MesaFar', x, y, yaw, sc, 6.0, stencil=1, label='DH_RockFar_%02d' % i, folder='DH/Rocks', mats=far)
    n = 0
    while n < 26:
        x = rnd.uniform(-170, 340)
        y = rnd.uniform(-130, 140)
        m = 'SM_DH_Boulder_' + rnd.choice('ABCD')
        sc = rnd.uniform(0.3, 0.9)
        place(m, x, y, rnd.uniform(0, 360), (sc, sc * rnd.uniform(0.8, 1.2), sc * rnd.uniform(0.7, 1.1)), 0.18 * sc, stencil=1,
              label='DH_Boulder_%02d' % n, folder='DH/Rocks/Boulders', mats=rock, pitch=rnd.uniform(-12, 12), roll=rnd.uniform(-12, 12))
        n += 1


def build_ruins():
    clear('DH_Ruin')
    clear('DH_Machine')
    items = [('SM_DH_Ruin_Tower', 122, -40, 20, 1.0, 0.6, 0, 0), ('SM_DH_Ruin_Tank', 74, 38, 0, 1.0, 1.2, 0, 0),
             ('SM_DH_Ruin_Pipeline', 44, -34, 28, 1.0, 0.9, 0, 0), ('SM_DH_Ruin_Bulkhead', 168, 26, -65, 1.0, 0.5, 0, 0),
             ('SM_DH_Ruin_Gantry', 150, -8, 38, 1.0, 0.3, 0, 0), ('SM_DH_Ruin_Tank', 196, -52, 130, 0.7, 2.6, 0, 14),
             ('SM_DH_Ruin_Bulkhead', 12, 44, 15, 0.8, 1.4, 0, 0), ('SM_DH_Ruin_Pipeline', 232, 18, -80, 0.8, 1.3, 4, 0),
             ('SM_DH_Machine_Carcass', 200, 76, -28, 1.0, 2.2, 0, 0), ('SM_DH_Machine_Leg', 18, -52, 200, 1.0, 0.4, 0, 0),
             ('SM_DH_Machine_Wheel', -28, 26, 40, 1.0, 0.5, 0, 0), ('SM_DH_Machine_Wheel', 138, 44, 190, 0.8, 0.9, 0, 0),
             ('SM_DH_Machine_Leg', 300, -30, 60, 1.4, 1.0, 0, 0), ('SM_DH_Machine_Carcass', -330, 240, 100, 0.8, 3.5, 0, 0)]
    for i, (m, x, y, yaw, sc, sink, pitch, roll) in enumerate(items):
        pre = 'DH_Machine' if 'Machine' in m else 'DH_Ruin'
        place(m, x, y, yaw, sc, sink, stencil=2, label='%s_%02d_%s' % (pre, i, m.split('_')[-1]), folder='DH/Ruins', pitch=pitch, roll=roll)


def build_city(seed=3):
    clear('DH_City')
    rnd = random.Random(seed)
    gx, gy = 880.0, 30.0
    place('SM_DH_City_Gate', gx, gy, 180, 1.0, 1.0, stencil=3, label='DH_City_Gate', folder='DH/City', suffix='_City')
    for i, off in enumerate((-372, 372, -900, 900, -1430, 1430)):
        place('SM_DH_City_Wall', gx + 30 + abs(off) * 0.05, gy + off, 90, (1.0, 1.0, 1.0 + 0.1 * (i % 3)), 2.0, stencil=3,
              label='DH_City_Wall_%d' % i, folder='DH/City', suffix='_City')
    towers = ['SM_DH_City_Tower' + c for c in 'ABCDEF']
    n = 0
    for row, (x0, x1, cnt, smin, smax) in enumerate([(1080, 1350, 9, 0.55, 0.9), (1450, 1900, 11, 0.8, 1.3), (2000, 2700, 12, 1.1, 1.9)]):
        for k in range(cnt):
            x = rnd.uniform(x0, x1)
            y = -1500 + 3000 * (k + rnd.uniform(0.15, 0.85)) / cnt
            if abs(y - gy) < 130 and row == 0:
                continue
            sc = rnd.uniform(smin, smax)
            place(rnd.choice(towers), x, y, rnd.uniform(0, 360), (sc, sc, sc * rnd.uniform(0.85, 1.25)), 3.0, stencil=3,
                  label='DH_City_Tower_%02d' % n, folder='DH/City/Towers', suffix='_City')
            n += 1
    for i, (x, y, sc) in enumerate([(1260, -520, 0.9), (1650, 640, 1.2), (1320, 330, 0.55)]):
        place('SM_DH_City_Dome', x, y, 0, sc, 2.0, stencil=3, label='DH_City_Dome_%d' % i, folder='DH/City', suffix='_City')


def check_orientation():
    import json
    info = json.load(open(r'C:\Users\varga\OneDrive\Documents\Unreal Projects\MyProject\ArtCollection\Environment\terrain_info.json'))
    out = []
    for k, z in info['ref'].items():
        x, y = [float(v) for v in k.split(',')]
        g1 = ground(x, y)
        g2 = ground(x, -y)
        out.append((k, round(z, 2), None if g1 is None else round(g1 / 100.0, 2), None if g2 is None else round(g2 / 100.0, 2)))
    return out


def view(x, y, z, yaw, pitch=0.0, fov=None):
    """Move the editor viewport camera (metres, degrees). z is height above ground."""
    g = ground(x, y) or 0.0
    ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    ues.set_level_viewport_camera_info(unreal.Vector(x * 100.0, y * 100.0, g + z * 100.0), unreal.Rotator(roll=0, pitch=pitch, yaw=yaw))


def shot(name, w=1280, h=720):
    path = SCRATCH + '\\' + name + '.png'
    unreal.AutomationLibrary.take_high_res_screenshot(w, h, path)
    return path


def cap(name, x, y, z, yaw, pitch=0.0, above_ground=True):
    """Synchronous editor viewport capture from a temporary camera (metres / degrees). Saves a PNG in the scratchpad."""
    import base64
    g = (ground(x, y) or 0.0) if above_ground else 0.0
    r = tool('SceneCaptureToolset.SceneCaptureToolset', 'CaptureEditorViewport',
             captureTransform={'translation': {'x': x * 100.0, 'y': y * 100.0, 'z': g + z * 100.0},
                               'rotation': {'pitch': pitch, 'yaw': yaw, 'roll': 0.0}, 'scale3D': {'x': 1, 'y': 1, 'z': 1}})
    path = SCRATCH + '\\' + name + '.png'
    with open(path, 'wb') as f:
        f.write(base64.b64decode(r['image']['data']))
    return path


def off(name, x, y, z, yaw, pitch=0.0, fov=75.0, w=1280, h=720, mode='Lit', above_ground=True, world=None):
    """Offscreen capture (works even when the editor window is covered). Metres / degrees."""
    import base64
    SC = 'SceneCaptureToolset.SceneCaptureToolset'
    g = (ground(x, y) or 0.0) if above_ground else 0.0
    if world is None:
        world = tool(SC, 'ListWorlds')[0]['world']
    r = tool(SC, 'Capture', world=world, mode=mode,
             camera={'location': {'x': x * 100.0, 'y': y * 100.0, 'z': g + z * 100.0},
                     'rotation': {'pitch': pitch, 'yaw': yaw, 'roll': 0.0}, 'projectionMode': 'Perspective', 'fOV': fov},
             options={'width': w, 'height': h, 'screenPercentage': 1.0})
    path = SCRATCH + '\\' + name + '.png'
    with open(path, 'wb') as f:
        f.write(base64.b64decode(r['image']['data']))
    return path


# ---------------------------------------------------------------------------------------------- live (simulate) helpers
def pie_world():
    ws = unreal.EditorLevelLibrary.get_pie_worlds(False)
    return ws[0] if ws else None


def live(name):
    """First actor of a DragonsHeaven Blueprint class in the running world."""
    w = pie_world()
    if not w:
        return None
    cls = unreal.load_asset('/Game/DragonsHeaven/Blueprints/' + name).generated_class()
    a = unreal.GameplayStatics.get_all_actors_of_class(w, cls)
    return a[0] if a else None


def mech_state():
    m = live('BP_DH_MechWalker')
    l = m.get_actor_location()
    g = lambda k: m.get_editor_property(k)
    return m, l, dict(x=round(l.x), y=round(l.y), z=round(l.z), gait=g('Gait'), gt=round(g('GaitTime'), 2), head=round(g('HeadingDeg'), 1), gz=round(g('GroundZ')))


def mech_cap(name, ahead=6.0, side=20.0, up=2.0, pitch=8.0, look_up=0.0):
    """Capture relative to the walking mech: metres ahead along its heading, to its right, above ground."""
    import math
    m, l, st = mech_state()
    h = math.radians(st['head'])
    cx = l.x / 100 + math.cos(h) * ahead + math.sin(h) * side
    cy = l.y / 100 + math.sin(h) * ahead - math.cos(h) * side
    yaw = math.degrees(math.atan2(l.y / 100 - cy, l.x / 100 - cx))
    return st, cap(name, cx, cy, up, yaw, pitch)


# ---------------------------------------------------------------------------------------------- sand drifts and spindrift
WIND = (0.26, 0.9656)
WIND_YAW = math.degrees(math.atan2(WIND[1], WIND[0]))
CVARS = ['r.CustomDepth 3', 'r.DynamicGlobalIlluminationMethod 0', 'r.ReflectionMethod 0', 'r.Shadow.Virtual.Enable 0',
         'r.AntiAliasingMethod 1', 'r.VolumetricFog 0', 'r.DistanceFieldShadowing 0', 'r.AOGlobalDistanceField 0',
         'r.DefaultFeature.AutoExposure 0', 'r.MotionBlurQuality 0', 'r.BloomQuality 0']


def apply_cvars():
    """Render settings the painted look relies on (run once after opening the level in a fresh editor)."""
    for cmd in CVARS:
        unreal.SystemLibrary.execute_console_command(world(), cmd)


class Tracer(object):
    """Fast repeated terrain traces (the ignore list is built once)."""
    def __init__(self):
        terrain = find('DH_Terrain')
        self.ignore = [a for a in actors('DH_') if a != terrain]
        self.w = world()

    def z(self, x_m, y_m):
        s = unreal.Vector(x_m * 100.0, y_m * 100.0, 100000.0)
        e = unreal.Vector(x_m * 100.0, y_m * 100.0, -20000.0)
        hit = unreal.SystemLibrary.line_trace_single(self.w, s, e, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, self.ignore,
                                                     unreal.DrawDebugTrace.NONE, False)
        if hit is None:
            return None
        t = hit.to_tuple()
        return t[4].z * 0.01 if t[0] else None


def import_meshes(names):
    """Import or re-import FBX exports as static meshes (Nanite off)."""
    src = r'C:\Users\varga\OneDrive\Documents\Unreal Projects\MyProject\ArtCollection\Environment\Exports'
    out = []
    for n in names:
        import_file(src + '\\' + n + '.fbx', ROOT + '/Meshes', n)
        sm = load(MESH + n)
        try:
            ns = sm.get_editor_property('nanite_settings')
            if ns.get_editor_property('enabled'):
                ns.set_editor_property('enabled', False)
                sm.set_editor_property('nanite_settings', ns)
        except Exception as ex:
            print('nanite', ex)
        eal.save_asset(MESH + n, False)
        b = sm.get_bounds()
        out.append((n, round(b.box_extent.x), round(b.box_extent.y), round(b.box_extent.z), len(sm.static_materials)))
    return out


def reseat_misc():
    """Put the walker and the player start back on the ground after a terrain change."""
    out = []
    for lab, up in (('DH_MechWalker', 0.0), ('DH_PlayerStart', 110.0)):
        a = find(lab)
        if a is None:
            continue
        l = a.get_actor_location()
        g = ground(l.x * 0.01, l.y * 0.01)
        if g is not None:
            a.set_actor_location(unreal.Vector(l.x, l.y, g + up), False, True)
            out.append((lab, round(g)))
    return out


def import_drifts():
    src = r'C:\Users\varga\OneDrive\Documents\Unreal Projects\MyProject\ArtCollection\Environment\Exports'
    out = []
    for n in ('SM_DH_Drift_Tail', 'SM_DH_Drift_Ramp'):
        paths = import_file(src + '\\' + n + '.fbx', ROOT + '/Meshes', n)
        sm = load(MESH + n)
        try:
            ns = sm.get_editor_property('nanite_settings')
            ns.set_editor_property('enabled', False)
            sm.set_editor_property('nanite_settings', ns)
        except Exception as ex:
            print('nanite', ex)
        eal.save_asset(MESH + n, False)
        b = sm.get_bounds()
        out.append((n, paths, round(b.box_extent.x), round(b.box_extent.y), round(b.box_extent.z), len(sm.static_materials)))
    return out


def obstacles(x0=-170, x1=330, y0=-150, y1=150):
    rows = []
    for a in actors('DH_'):
        lab = a.get_actor_label()
        if not lab.startswith(('DH_Rock_', 'DH_Ruin_', 'DH_Machine_', 'DH_Boulder_', 'DH_Mega_')) or 'Scree' in lab:
            continue
        o, e = a.get_actor_bounds(False)
        x, y = o.x * 0.01, o.y * 0.01
        if x0 < x < x1 and y0 < y < y1:
            rows.append((lab, x, y, e.x * 0.01, e.y * 0.01, e.z * 0.01))
    return rows


def build_drifts(seed=11):
    """Sand banked against the windward face of rocks and wrecks, and shadow drifts tapering away downwind."""
    clear('DH_Drift')
    rnd = random.Random(seed)
    sand = load(MAT + 'M_DH_Sand')
    tr = Tracer()
    n = 0
    for (lab, x, y, ex, ey, ez) in obstacles():
        r = min((ex + ey) * 0.5, 7.0)
        if r < 2.4:
            continue
        # keep the walking mech's circuit clear
        if ((x - 38) / 30.0) ** 2 + ((y - 10) / 22.0) ** 2 < 1.0 and r < 6:
            continue
        w = max(1.5, min(r * 0.55, 4.2)) * rnd.uniform(0.85, 1.15)
        h = max(0.6, min(ez * 0.45, 2.2)) * rnd.uniform(0.85, 1.15)
        yaw = WIND_YAW + rnd.uniform(-9, 9)
        for kind in ('Tail', 'Ramp'):
            if kind == 'Tail':
                px, py = x + WIND[0] * r * 0.45, y + WIND[1] * r * 0.45
                sc = (w * rnd.uniform(1.0, 1.5), w, h)
            else:
                px, py = x - WIND[0] * r * 0.62, y - WIND[1] * r * 0.62
                sc = (w * 0.9, w * 1.15, h * 0.75)
            z = tr.z(px, py)
            if z is None:
                continue
            a = place('SM_DH_Drift_' + kind, px, py, yaw, sc, 0.0, label='DH_Drift_%02d_%s' % (n, kind), folder='DH/Drifts', mats=sand, z_abs=z * 100.0)
            c = a.static_mesh_component
            c.set_render_custom_depth(True)
            c.set_custom_depth_stencil_value(0)
            c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        n += 1
    return n


def find_crests(count=14, x0=-140, x1=300, y0=-130, y1=140, step=6.0, spacing=28.0):
    """Dune crests: points whose lee side (downwind) falls away steeply."""
    tr = Tracer()
    cands = []
    x = x0
    while x <= x1:
        y = y0
        while y <= y1:
            z = tr.z(x, y)
            zl = tr.z(x + WIND[0] * 5.0, y + WIND[1] * 5.0)
            zu = tr.z(x - WIND[0] * 5.0, y - WIND[1] * 5.0)
            if z is not None and zl is not None and zu is not None:
                drop = z - zl
                if drop > 1.0 and z >= zu - 0.3:
                    cands.append((drop, x, y, z))
            y += step
        x += step
    cands.sort(reverse=True)
    out = []
    for d, x, y, z in cands:
        if all((x - a[0]) ** 2 + (y - a[1]) ** 2 > spacing ** 2 for a in out):
            out.append((x, y, z, d))
        if len(out) >= count:
            break
    return out


def build_spindrift(count=14):
    """Sand torn off dune crests and off the tops of the larger wrecks and rocks."""
    clear('DH_Spin')
    ns = load(ROOT + '/FX/NS_DH_Spindrift')
    n = 0
    spots = [(x, y, z + 0.3) for (x, y, z, d) in find_crests(count)]
    tall = [o for o in obstacles() if not o[0].startswith('DH_Boulder') and o[5] >= 3.5]
    tall.sort(key=lambda o: (o[1] - 60.0) ** 2 + (o[2] - 10.0) ** 2)
    for (lab, x, y, ex, ey, ez) in tall[:18]:
        r = min((ex + ey) * 0.5, 7.0)
        tr_z = ground(x, y)
        if tr_z is None:
            continue
        spots.append((x + WIND[0] * r * 0.5, y + WIND[1] * r * 0.5, tr_z * 0.01 + min(ez * 0.9, 3.5)))
    for (x, y, z) in spots:
        a = spawn(unreal.NiagaraActor, (x * 100.0, y * 100.0, z * 100.0), label='DH_Spin_%02d' % n, folder='DH/FX')
        a.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=WIND_YAW), False)
        a.niagara_component.set_asset(ns)
        n += 1
    return n


# ---------------------------------------------------------------------------------------------- hero camera and final stills
SHOTS = r'C:\Users\varga\OneDrive\Documents\Unreal Projects\MyProject\ArtCollection\Environment\Screenshots'


HERO_PATH = '/Game/DragonsHeaven/Maps/DH_Desert.DH_Desert:PersistentLevel.CameraActor_1'


def hero_cam():
    """The piloted editor camera. The viewport stays locked to it while simulating, so it is looked up by path
    (the actor list is not available during play)."""
    a = unreal.find_object(None, HERO_PATH)
    return a if a else find('DH_Cam_Hero')


def make_hero_cam():
    global HERO_PATH
    a = find('DH_Cam_Hero')
    if a is None:
        a = spawn(unreal.CameraActor, (0, 0, 500), label='DH_Cam_Hero', folder='DH/Cameras')
        a.camera_component.set_constraint_aspect_ratio(False)
    HERO_PATH = a.get_path_name()
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).pilot_level_actor(a)
    return a


def aim(pos, target, fov=58.0):
    """Place the hero camera at pos (cm) looking at target (cm)."""
    cam = hero_cam()
    dx, dy, dz = target[0] - pos[0], target[1] - pos[1], target[2] - pos[2]
    yaw = math.degrees(math.atan2(dy, dx))
    pitch = math.degrees(math.atan2(dz, math.sqrt(dx * dx + dy * dy)))
    cam.set_actor_location_and_rotation(unreal.Vector(*pos), unreal.Rotator(roll=0, pitch=pitch, yaw=yaw), False, True)
    cam.camera_component.set_field_of_view(fov)
    return round(yaw, 1), round(pitch, 1)


def still(name, w=1920, h=1080):
    import os
    os.makedirs(SHOTS, exist_ok=True)
    path = SHOTS + '\\' + name + '.png'
    unreal.AutomationLibrary.take_high_res_screenshot(w, h, path)
    return path


def aim_mech(ahead=6.0, side=20.0, up=2.0, look=6.0, fov=58.0, lead=0.0):
    """Hero camera relative to the walking mech (metres): ahead along its heading, to its right, above its ground."""
    m, l, st = mech_state()
    h = math.radians(st['head'])
    gz = st['gz']
    px = l.x + (math.cos(h) * ahead + math.sin(h) * side) * 100.0
    py = l.y + (math.sin(h) * ahead - math.cos(h) * side) * 100.0
    tx = l.x + math.cos(h) * lead * 100.0
    ty = l.y + math.sin(h) * lead * 100.0
    return st, aim((px, py, gz + up * 100.0), (tx, ty, gz + look * 100.0), fov)


def aim_at(x, y, z, tx, ty, tz, fov=58.0):
    """Hero camera at (x, y) metres, z metres above the ground there, looking at a point tz metres above the ground at (tx, ty)."""
    g1 = ground(x, y) or 0.0
    g2 = ground(tx, ty) or 0.0
    return aim((x * 100.0, y * 100.0, g1 + z * 100.0), (tx * 100.0, ty * 100.0, g2 + tz * 100.0), fov)


def build_mega():
    """Colossal structures in the middle distance, sunk into the sand, between the arena and the city."""
    clear('DH_Mega')
    items = [('SM_DH_Mega_Monolith', 430, -170, -107, 1.0, 6.0, 0, 0), ('SM_DH_Mega_Hull', 300, 175, 205, 1.0, 7.0, 0, 0),
             ('SM_DH_Mega_ArchWall', 640, -340, 245, 1.0, 5.0, 0, 0), ('SM_DH_Mega_Needle', 215, -95, 30, 1.0, 2.0, 0, 0),
             ('SM_DH_Mega_Needle', 540, 110, 200, 1.5, 3.0, 0, 0), ('SM_DH_Mega_Monolith', 790, 380, -60, 1.45, 14.0, 0, 4),
             ('SM_DH_Mega_ArchWall', 520, 420, 290, 0.8, 9.0, 0, -5), ('SM_DH_Mega_Hull', -330, -260, 60, 0.9, 12.0, 0, 0)]
    out = []
    for i, (m, x, y, yaw, sc, sink, pitch, roll) in enumerate(items):
        a = place(m, x, y, yaw, sc, sink, stencil=3, label='DH_Mega_%02d_%s' % (i, m.split('_')[-1]), folder='DH/Mega', pitch=pitch, roll=roll,
                  suffix='_City')
        out.append(a.get_actor_label())
    return out
