"""The Dragon's Heaven open world level (DH_OpenWorld): World Partition map, streamed landscape, sky, landmarks, city, settlement.
DH_Desert is never opened for writing here. Coordinates are metres (X east, Y south); see ArtCollection/Tools/dh_env/gen_world.py.
"""
import math
import random
import unreal
from dhkit import *
import dh_scene as ds
import dh_world_mat as wm

LEVEL = ROOT + '/Maps/DH_OpenWorld'
WROOT = ROOT + '/World'
PROJ = r'C:\Users\varga\OneDrive\Documents\Unreal Projects\MyProject'
DATA = PROJ + r'\ArtCollection\Environment\World'
MAT = ds.MAT
MESH = ds.MESH
EAS = unreal.EditorActorSubsystem


def world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def guard():
    """Every builder calls this first, so nothing here can ever touch DH_Desert."""
    p = world().get_path_name()
    if 'DH_OpenWorld' not in p:
        raise RuntimeError('open DH_OpenWorld first, current level is ' + p)


def create_level():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if eal.does_asset_exist(LEVEL):
        return les.load_level(LEVEL)
    return les.new_level(LEVEL, True)


def always(a):
    """Keep an actor loaded everywhere (sky, weather, the far silhouettes)."""
    a.set_editor_property('is_spatially_loaded', False)
    return a


# ---------------------------------------------------------------------------------------------- landscape
def land():
    for a in actors():
        if a.get_class().get_name() == 'Landscape':
            return a
    return None


def layer_infos():
    L = unreal.get_editor_subsystem(unreal.LandscapeEditorSubsystem)
    out = {}
    for n in wm.LAYERS:
        p = '%s/Layers/%s_LayerInfo' % (WROOT, n)
        if eal.does_asset_exist(p):
            li = load(p)
        else:
            li = L.create_target_layer_info(n, WROOT + '/Layers')
        li.set_editor_property('blend_method', unreal.LandscapeTargetLayerBlendMethod.NONE)
        eal.save_loaded_asset(li)
        out[n] = li
    return out


def make_landscape():
    guard()
    L = unreal.get_editor_subsystem(unreal.LandscapeEditorSubsystem)
    if land():
        raise RuntimeError('landscape already exists')
    ls = L.create_landscape(unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0), unreal.Vector(200, 200, 200), unreal.IntPoint(16, 16), 2, 127,
                            load(MAT + 'MI_DH_Land'), 2)
    ls.set_actor_label('DH_Landscape')
    r = L.get_landscape_resolution(ls)
    return ls, r.x, r.y, [str(n) for n in ls.get_target_layer_names()], [str(e.get_editor_property('layer_name')) if hasattr(e, 'layer_name') else str(e) for e in ls.get_edit_layers()]


def set_layers():
    guard()
    ls = land()
    have = [str(n) for n in ls.get_target_layer_names()]
    for n, li in layer_infos().items():
        if n in have:
            ls.set_target_layer_info(n, li)
        else:
            ls.add_target_layer(n, li)
    return [str(n) for n in ls.get_target_layer_names()]


def import_heights():
    guard()
    unreal.get_editor_subsystem(unreal.LandscapeEditorSubsystem).import_heightmap_from_file(land(), 'Layer', DATA + r'\DH_World_Height.r16')


def import_layer(n):
    guard()
    unreal.get_editor_subsystem(unreal.LandscapeEditorSubsystem).import_weightmap_from_file(land(), 'Layer', n, DATA + '\\DH_World_%s.r8' % n)


# ---------------------------------------------------------------------------------------------- sky, light, far ring
def build_base():
    guard()
    ds.clear('DH_Sky')
    ds.clear('DH_Sun')
    ds.clear('DH_Post')
    ds.clear('DH_Ring')
    ds.apply_cvars()
    sky = ds.place('SM_DH_SkyDome', 0, 0, scale=30000.0, label='DH_SkyDome', folder='DH/Sky', mats=load(MAT + 'M_DH_Sky'), z_abs=0.0, shadow=False)
    sky.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    always(sky)
    sun = always(spawn(unreal.DirectionalLight, (0, 0, 60000), label='DH_Sun', folder='DH/Sky'))
    d = ds.SUN_DIR
    sun.set_actor_rotation(unreal.Rotator(roll=0, pitch=-math.degrees(math.asin(d[2] / math.sqrt(sum(v * v for v in d)))),
                                          yaw=math.degrees(math.atan2(-d[1], -d[0]))), False)
    lc = sun.light_component
    lc.set_mobility(unreal.ComponentMobility.MOVABLE)
    lc.set_intensity(math.pi)
    lc.set_light_color(unreal.LinearColor(1, 1, 1, 1))
    for k, v in dict(dynamic_shadow_distance_movable_light=60000.0, dynamic_shadow_cascades=3, cascade_distribution_exponent=3.2, shadow_bias=0.35,
                     shadow_slope_bias=0.6, atmosphere_sun_light=False, indirect_lighting_intensity=0.0, far_shadow_cascade_count=1,
                     far_shadow_distance=420000.0).items():
        lc.set_editor_property(k, v)
    ppv = always(spawn(unreal.PostProcessVolume, (0, 0, 0), label='DH_PostProcess', folder='DH/Sky'))
    ppv.set_editor_property('unbound', True)
    s = ppv.get_editor_property('settings')
    wb = unreal.WeightedBlendables()
    wb.set_editor_property('array', [unreal.WeightedBlendable(1.0, load(MAT + 'MI_DH_Paint_World')), unreal.WeightedBlendable(1.0, load(MAT + 'PP_DH_Display'))])
    s.set_editor_property('weighted_blendables', wb)
    for k, v in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_bias=0.0, auto_exposure_apply_physical_camera_exposure=False,
                     bloom_intensity=0.0, ambient_occlusion_intensity=0.0, motion_blur_amount=0.0, vignette_intensity=0.0, lens_flare_intensity=0.0,
                     scene_fringe_intensity=0.0, film_grain_intensity=0.0,
                     dynamic_global_illumination_method=unreal.DynamicGlobalIlluminationMethod.NONE, reflection_method=unreal.ReflectionMethod.NONE).items():
        s.set_editor_property('override_' + k, True)
        s.set_editor_property(k, v)
    ppv.set_editor_property('settings', s)
    far = load(MAT + 'MI_DH_LandFar')
    for k in 'NSEW':
        a = always(ds.place('SM_DH_Ring_' + k, 0, 0, label='DH_Ring_' + k, folder='DH/Far', mats=far, z_abs=0.0, shadow=False))
        c = a.static_mesh_component
        c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        c.set_render_custom_depth(True)
        c.set_custom_depth_stencil_value(0)


def land_settings():
    """Custom depth for the outline pass, shadows and level-of-detail scaling on the landscape."""
    guard()
    rep = []
    for a in actors():
        if a.get_class().get_name() in ('Landscape', 'LandscapeStreamingProxy'):
            for k, v in dict(render_custom_depth=True, custom_depth_stencil_value=0, cast_far_shadow=True, cast_shadow=True).items():
                try:
                    a.set_editor_property(k, v)
                except Exception as ex:
                    rep.append((a.get_actor_label(), k, str(ex)[:90]))
    return rep[:6]


# ---------------------------------------------------------------------------------------------- ground lookups from the height file
import mmap
import struct

_MM = {}


def _raw(name):
    if name not in _MM:
        f = open(DATA + '\\' + name, 'rb')
        _MM[name] = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
    return _MM[name]


def gz(x, y):
    """Ground height in metres, bilinear, straight from the imported height data (no streaming or tracing needed)."""
    m = _raw('DH_World_Height.r16')
    u = min(max((x + 4064.0) / 2.0, 0.0), 4063.999)
    v = min(max((y + 4064.0) / 2.0, 0.0), 4063.999)
    i, j = int(u), int(v)
    fu, fv = u - i, v - j
    g = lambda a, b: (struct.unpack_from('<H', m, (b * 4065 + a) * 2)[0] - 32768) / 64.0
    return (g(i, j) * (1 - fu) + g(i + 1, j) * fu) * (1 - fv) + (g(i, j + 1) * (1 - fu) + g(i + 1, j + 1) * fu) * fv


def mask(name, x, y):
    i = int(round(min(max((x + 4064.0) / 2.0, 0), 4064)))
    j = int(round(min(max((y + 4064.0) / 2.0, 0), 4064)))
    return _raw('DH_World_%s.r8' % name)[j * 4065 + i] / 255.0


def slope(x, y, d=8.0):
    return math.hypot(gz(x + d, y) - gz(x - d, y), gz(x, y + d) - gz(x, y - d)) / (2 * d)


class FileGround(object):
    """Stands in for dh_scene.Tracer so the existing place() helper works on the streamed landscape."""
    def __init__(self):
        self.ignore = []

    def z(self, x, y):
        return gz(x, y)


def use_file_ground():
    ds._TR = FileGround()


# ---------------------------------------------------------------------------------------------- placement
def put(mesh, x, y, yaw=0.0, s=1.0, sink=0.0, label=None, folder='DH/World', st=2, pitch=0.0, roll=0.0, big=False, mats=None, far=None, shadow=True):
    """big: kept loaded everywhere so it reads on the horizon. far: cull distance in metres for small things."""
    a = ds.place(mesh, x, y, yaw, s, sink, stencil=st, label=label, folder=folder, pitch=pitch, roll=roll, mats=mats, shadow=shadow,
                 suffix='_City' if st == 3 else None)
    if big:
        always(a)
    if far:
        a.static_mesh_component.set_editor_property('ld_max_draw_distance', far * 100.0)
    return a


def build_city(seed=5):
    """The whole city stands inside one wall: small on the plain, tall against the sky."""
    guard()
    use_file_ground()
    ds.clear('DH_City')
    rnd = random.Random(seed)
    cx, cy, R = 1400.0, 30.0, 520.0
    f = 'DH/City'
    put('SM_DH_City_Gate', cx - R, cy, 180, 1.0, 1.0, 'DH_City_Gate', f, 3, big=True)
    half_gate = 10.2
    seg = (360.0 - 2 * half_gate) / 6.0
    for k in range(6):
        a0, a1 = [math.radians(180.0 + half_gate + seg * q) for q in (k, k + 1)]
        p0 = (cx + R * math.cos(a0), cy + R * math.sin(a0))
        p1 = (cx + R * math.cos(a1), cy + R * math.sin(a1))
        ln = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        put('SM_DH_City_Wall', (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0])),
            (ln / 523.2 * 1.02, 0.8, 0.66), 2.0, 'DH_City_Wall_%d' % k, f, 3, big=True)
        if k < 5:
            put('SM_DH_City_TowerF', p1[0], p1[1], k * 40, (0.9, 0.9, 0.78), 3.0, 'DH_City_Bastion_%d' % k, f, 3, big=True)
    spots = [(cx + 40, cy + 10, 78.0, 'SM_DH_City_TowerE', 0.74), (cx - 190, cy - 215, 74.0, 'SM_DH_City_Dome', 0.42), (cx + 225, cy + 215, 62.0, 'SM_DH_City_Dome', 0.34)]
    foot = dict(A=50.0, B=78.0, C=88.0, D=53.0, F=26.0)
    tries = 0
    while len(spots) < 25 and tries < 4000:
        tries += 1
        c = rnd.choice('ABCDFAFD')
        rr = R * 0.86 * math.sqrt(rnd.random())
        an = rnd.uniform(0, 6.2832)
        x, y = cx + rr * math.cos(an), cy + rr * math.sin(an)
        sc = rnd.uniform(0.30, 0.52) * (1.25 - 0.5 * rr / R)
        r = foot[c] * sc + 9.0
        if abs(y - cy) < 38 + r and x < cx - 40:
            continue                                   # the avenue from the gate to the great tower stays open
        if rr + r > R * 0.93 or any(math.hypot(x - p[0], y - p[1]) < r + p[2] for p in spots):
            continue
        spots.append((x, y, r, 'SM_DH_City_Tower' + c, sc))
    for i, (x, y, r, m, sc) in enumerate(spots):
        put(m, x, y, rnd.uniform(0, 360), (sc, sc, sc * rnd.uniform(0.9, 1.25)), 3.0, 'DH_City_%02d_%s' % (i, m.split('_')[-1]), f, 3, big=True)
    return len(spots)


# name, mesh, x, y, yaw, scale, sink, pitch, roll  -- landmarks stand alone, kilometres apart, and stay loaded as silhouettes
LANDMARKS = [
    ('Needle_Waymark', 'SM_DH_Mega_Needle', -2440, -800, 30, 1.55, 6, 0, 0),
    ('Landship_DuneSea', 'SM_DH_Mega_Hull', -3050, 1250, 35, 1.15, 20, 0, 4),
    ('Dam_Rift', 'SM_DH_Mega_ArchWall', None, 1560, 4, 1.35, 8, 0, 0),
    ('Monolith_DryValley', 'SM_DH_Mega_Monolith', 900, 2560, -70, 1.5, 22, 0, 0),
    ('Monolith_Leaning', 'SM_DH_Mega_Monolith', 300, -2080, 40, 1.15, 26, 0, 8),
    ('Wreck_RockyPlain', 'SM_DH_Machine_Carcass', 2980, 1420, -28, 2.5, 5, 0, 0),
    ('Leg_NorthPlain', 'SM_DH_Machine_Leg', 560, -1240, 200, 4.2, 4, 0, -6),
    ('Wheel_DuneSea', 'SM_DH_Machine_Wheel', -3620, -1620, 40, 5.0, 6, 0, 0),
]
FINGERS = [('SM_DH_Rock_SpireA', 3050, -260, 10, 4.0), ('SM_DH_Rock_SpireA', 3190, -170, 130, 3.0), ('SM_DH_Rock_SpireB', 3120, -390, 70, 4.4),
           ('SM_DH_Rock_SpireA', 2960, -420, 250, 2.4), ('SM_DH_Rock_SpireB', 3290, -330, 310, 3.2)]


def dam_x(y=1560):
    """Centre of the canyon floor at y: the middle of the stretch that lies near the floor level."""
    xs = [x for x in range(-1900, -700, 4) if gz(x, y) < -45.0]
    return sum(xs) / len(xs), min(xs), max(xs)


def build_landmarks():
    guard()
    use_file_ground()
    ds.clear('DH_LM_')
    out = []
    for n, m, x, y, yaw, s, sink, p, r in LANDMARKS:
        if x is None:
            x = dam_x(y)[0]
        put(m, x, y, yaw, s, sink, 'DH_LM_' + n, 'DH/Landmarks', 3 if 'Mega' in m else 2, p, r, big=True)
        out.append((n, round(x), y, round(gz(x, y), 1)))
    rock = load(MAT + 'MI_DH_Rock_Far')
    for i, (m, x, y, yaw, s) in enumerate(FINGERS):
        put(m, x, y, yaw, s, 4.0, 'DH_LM_Finger_%d' % i, 'DH/Landmarks', 1, big=True, mats=rock)
    return out


def group(prefix, folder, ox, oy, items):
    for i, (m, x, y, yaw, s, sink, p, r) in enumerate(items):
        put(m, ox + x, oy + y, yaw, s, sink, '%s_%02d_%s' % (prefix, i, m.split('_')[-1]), folder, 2, p, r)


R_, M_ = 'SM_DH_Ruin_', 'SM_DH_Machine_'


def build_sites():
    """Small places: the old arena thinned out, the first settlement, two abandoned sites, a mesa outpost, the broken pipeline."""
    guard()
    use_file_ground()
    ds.clear('DH_Site')
    # the original arena, now a thin scatter on the city's outskirts (DH_Desert keeps the full version)
    group('DH_Site_Outskirts', 'DH/Sites/Outskirts', 0, 0, [
        (R_ + 'Tower', 122, -40, 20, 1.0, 0.6, 0, 0), (R_ + 'Tank', 74, 38, 0, 1.0, 1.2, 0, 0), (R_ + 'Pipeline', 44, -34, 28, 1.0, 0.9, 0, 0),
        (R_ + 'Gantry', 150, -8, 38, 1.0, 0.3, 0, 0), (M_ + 'Carcass', 200, 76, -28, 1.0, 2.2, 0, 0), (M_ + 'Leg', 18, -52, 200, 1.0, 0.4, 0, 0),
        (M_ + 'Wheel', -28, 26, 40, 1.0, 0.5, 0, 0),
        # denser toward the gate
        (R_ + 'Bulkhead', 470, 74, -20, 1.0, 1.0, 0, 0), (R_ + 'Tank', 560, -46, 60, 1.1, 1.0, 0, 0), (R_ + 'Tank', 590, -70, 200, 0.8, 1.4, 0, 0),
        (R_ + 'Gantry', 640, 96, 80, 1.1, 0.4, 0, 0), (R_ + 'Pipeline', 690, -64, 8, 1.0, 1.0, 0, 0), (R_ + 'Pipeline', 735, -60, 3, 1.0, 0.8, 0, 0),
        (R_ + 'Tower', 742, 120, 140, 0.9, 0.8, 0, 0), (R_ + 'Bulkhead', 790, 92, 65, 1.0, 0.8, 0, 0)])
    # first settlement, at the road fork on the canyon's east rim: yard, water, watchtower, wind walls; the house plots are left clear
    group('DH_Site_Settlement', 'DH/Sites/Settlement', -560, 300, [
        (R_ + 'Tower', 58, -62, 200, 0.85, 0.6, 0, 0), (R_ + 'Tank', -52, 46, 30, 0.95, 0.9, 0, 0), (R_ + 'Tank', -34, 64, 110, 0.75, 0.9, 0, 0),
        (R_ + 'Gantry', -64, -44, 90, 0.9, 0.3, 0, 0), (R_ + 'Bulkhead', 6, 92, 4, 1.0, 0.9, 0, 0), (R_ + 'Bulkhead', 44, 86, -12, 0.9, 0.9, 0, 0),
        (R_ + 'Bulkhead', 84, 30, 84, 1.0, 1.0, 0, 0), (R_ + 'Pipeline', -78, 10, 92, 0.8, 0.7, 0, 0)])
    sub = unreal.get_editor_subsystem(EAS)
    for i, (x, y, yaw) in enumerate([(-18, -38, 0), (20, -44, 8), (46, -12, 90), (40, 34, 95), (4, 46, 180), (-30, 16, 270)]):
        t = spawn(unreal.TargetPoint, ((-560 + x) * 100.0, (300 + y) * 100.0, gz(-560 + x, 300 + y) * 100.0), label='DH_Site_Settlement_Plot_%02d' % i,
                  folder='DH/Sites/Settlement')
        t.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=yaw), False)
    # ruined works at the end of the south road, in the dry valley
    group('DH_Site_Works', 'DH/Sites/RuinedWorks', -440, 2860, [
        (R_ + 'Tank', -40, -20, 0, 1.6, 2.6, 0, 6), (R_ + 'Tank', -12, -34, 70, 1.6, 1.6, 0, 0), (R_ + 'Tank', 18, -26, 140, 1.3, 4.0, 0, 16),
        (R_ + 'Gantry', 62, 4, 20, 1.5, 1.0, 0, 0), (R_ + 'Gantry', 96, 16, 20, 1.5, 2.4, 0, -7), (R_ + 'Tower', -86, 52, 60, 1.3, 2.0, 0, 5),
        (R_ + 'Pipeline', 20, 34, 12, 1.2, 1.2, 0, 0), (R_ + 'Bulkhead', -18, 72, -30, 1.4, 1.6, 0, 0), (M_ + 'Leg', 120, -50, 300, 1.4, 1.2, 0, 0)])
    # abandoned settlement, far down the valley
    group('DH_Site_Abandoned', 'DH/Sites/Abandoned', 2380, 2330, [
        (R_ + 'Bulkhead', 0, 0, 20, 1.0, 2.2, 0, 8), (R_ + 'Bulkhead', 34, 22, 110, 1.0, 3.4, 0, -6), (R_ + 'Tank', -38, 18, 0, 1.0, 4.4, 0, 11),
        (R_ + 'Tower', 26, -44, 300, 0.95, 3.0, 0, 9), (M_ + 'Wheel', -20, -30, 120, 1.0, 1.6, 0, 0)])
    # the broken pipeline from the works to the city: more gone than standing
    rnd = random.Random(21)
    x0, y0, x1, y1 = -330.0, 2800.0, 1080.0, 640.0
    L = math.hypot(x1 - x0, y1 - y0)
    yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
    n, d, k = int(L / 62.0), 0.0, 0
    for i in range(n):
        if rnd.random() < 0.52 or 900 < i * 62.0 < 1250:
            continue
        t = (i + 0.5) / n
        x, y = x0 + (x1 - x0) * t + rnd.uniform(-5, 5), y0 + (y1 - y0) * t + rnd.uniform(-5, 5)
        tilt = math.degrees(math.atan2(gz(x + 25 * (x1 - x0) / L, y + 25 * (y1 - y0) / L) - gz(x - 25 * (x1 - x0) / L, y - 25 * (y1 - y0) / L), 50.0))
        put(R_ + 'Pipeline', x, y, yaw + rnd.uniform(-5, 5), 1.35, rnd.uniform(0.8, 3.6), 'DH_Site_Pipeline_%02d' % k, 'DH/Sites/Pipeline', 2,
            tilt, rnd.uniform(-4, 4))
        k += 1
    return k


def find_flat(x0, x1, y0, y1, zmin, r=26.0, step=24.0):
    """Highest flat shelf in a box: used to seat the mesa outpost."""
    best = []
    x = x0
    while x < x1:
        y = y0
        while y < y1:
            z = gz(x, y)
            if z > zmin:
                zs = [gz(x + r * math.cos(a), y + r * math.sin(a)) for a in (0, .785, 1.57, 2.36, 3.14, 3.93, 4.71, 5.5)]
                if max(zs) - min(zs) < 2.5:
                    best.append((round(z, 1), x, y))
            y += step
        x += step
    best.sort(reverse=True)
    return best


# ---------------------------------------------------------------------------------------------- views
VIEWS = dict(
    rim=(-1790, 30, 14, 1400, 30, 40, 70), start=(-3500, -420, 9, -2440, -800, 150, 70), dunes=(-3300, 700, 10, -3050, 1250, 100, 70),
    floor=(-1330, 560, 10, -1260, 1560, -10, 70), ramp=(-1990, -480, 12, -1300, 0, -40, 75), settle=(-690, 400, 8, -540, 290, 8, 70),
    gate=(250, -30, 9, 880, 30, 60, 70), valley=(-260, 2650, 12, 900, 2560, 40, 70), mesa=(1500, -700, 10, 2700, -1600, 60, 70),
    outpost=(3190, -1180, 12, 3252, -1124, 112, 75), fingers=(2640, 100, 9, 3110, -300, 90, 70), north=(200, -1000, 9, 560, -2600, 160, 70),
    needle=(-2560, -880, 9, -2440, -800, 75, 75), hull=(-3170, 1130, 10, -3050, 1250, 60, 75), dam=(-1290, 1380, 9, -1260, 1560, -5, 75),
    wreck=(2800, 1180, 10, 2980, 1420, 40, 70), works=(-600, 2740, 10, -430, 2860, -30, 70), high=(-3600, 3300, 900, -200, -300, 0, 70))


def look(x, y, up, tx, ty, tz, fov=70.0):
    """Hero camera up metres above the ground at (x, y), looking at an absolute point (metres)."""
    return ds.aim((x * 100.0, y * 100.0, (gz(x, y) + up) * 100.0), (tx * 100.0, ty * 100.0, tz * 100.0), fov)


def view(name, shot=None, w=1280, h=720):
    import dh_materials as dm
    ds.HERO_PATH = ds.make_hero_cam().get_path_name()
    look(*VIEWS[name])
    dm.set_w(HazeDensity=0.00034)
    return ds.still('tests/' + (shot or 'w_' + name), w, h)


def set_grid(cell=512.0, load_range=1700.0):
    """Streaming grid: cells load inside load_range metres of the player. Distant ground is drawn by the HLOD stand-ins."""
    guard()
    ws = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_world_settings()
    base = ws.get_path_name() + '.WorldPartition_0.WorldPartitionRuntimeHashSet_0.RuntimePartitionLHGrid_0'
    g = unreal.find_object(None, base)
    g.set_editor_property('cell_size', int(cell * 100))
    g.set_editor_property('loading_range', int(load_range * 100))
    return g.get_editor_property('cell_size'), g.get_editor_property('loading_range')


def setup_hlod(terrain_lod=3):
    """Distant stand-ins: one spatial level that covers the whole map. Terrain squares use a coarse mesh with the painted world-mask
    material (nothing baked); buildings are instanced. Small dressing has no stand-in. Run the WorldPartitionHLODsBuilder commandlet after."""
    guard()
    ws = world().get_world_settings()
    root = ws.get_path_name() + '.WorldPartition_0.WorldPartitionRuntimeHashSet_0.'
    g = unreal.find_object(None, root + 'RuntimePartitionLHGrid_1')
    g.set_editor_property('cell_size', 102400)
    g.set_editor_property('loading_range', 1300000)
    layer = ws.get_editor_property('world_partition').get_editor_property('default_hlod_layer')
    layer.set_editor_property('parent_layer', None)
    eal.save_asset(layer.get_path_name().split('.')[0], False)
    m = load(MAT + 'MI_DH_LandHLOD')
    n = [0, 0]
    for a in actors():
        c = a.get_class().get_name()
        if c in ('Landscape', 'LandscapeStreamingProxy'):
            a.set_editor_property('hlod_material_override', m)
            a.set_editor_property('hlod_mesh_source_lod_policy', unreal.LandscapeHLODMeshSourceLODPolicy.SPECIFIC_LOD)
            a.set_editor_property('hlod_mesh_source_lod', terrain_lod)
            a.set_editor_property('hlod_layer', layer)
            a.set_editor_property('enable_auto_lod_generation', True)
            n[0] += 1
        elif a.get_actor_label().startswith(('DH_Drift', 'DH_RockField', 'DH_Spin', 'DH_Edge')):
            a.set_editor_property('enable_auto_lod_generation', False)
            n[1] += 1
    return n


def fast_terrain(lod0=1.6, d0=1.0, d=1.45):
    """Terrain level of detail: full 2 m detail for the square underfoot, quickly coarser beyond; no second terrain pass for outlines."""
    guard()
    n = 0
    for a in actors():
        if a.get_class().get_name() in ('Landscape', 'LandscapeStreamingProxy'):
            for k, v in dict(lod0_screen_size=lod0, lod0_distribution_setting=d0, lod_distribution_setting=d, render_custom_depth=False).items():
                a.set_editor_property(k, v)
            n += 1
    return n


def use_paint(name='PP_DH_PaintWorld'):
    p = ds.find('DH_PostProcess')
    s = p.get_editor_property('settings')
    w = unreal.WeightedBlendables()
    w.set_editor_property('array', [unreal.WeightedBlendable(1.0, load(MAT + name)), unreal.WeightedBlendable(1.0, load(MAT + 'PP_DH_DisplayWorld'))])
    s.set_editor_property('weighted_blendables', w)
    p.set_editor_property('settings', s)
