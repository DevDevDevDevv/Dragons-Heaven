"""Sparse dressing for DH_OpenWorld: sand banked against structures, talus under cliffs, spray off dune crests, the map edge, collision."""
import math
import random
import unreal
from dhkit import *
import dh_scene as ds
import dh_world as dw
import dh_bp as db
from dh_world import gz, mask, slope

WIND, WIND_YAW = ds.WIND, ds.WIND_YAW
FIELD = 'BP_DH_RockField'
ROCKS = dict(RockA='SM_DH_Boulder_A', RockB='SM_DH_Boulder_B', RockC='SM_DH_Boulder_C', Slab='SM_DH_Boulder_D', ScreeA='SM_DH_Scree_A', ScreeB='SM_DH_Scree_B')


def sand():
    import dh_world_mat as wm
    import dh_materials as dm
    return dm.mi('MI_DH_SandWorld', load(dm.MAT + '/M_DH_Sand'), vectors={k: dm.lin(v) for k, v in wm.LAND_TONES.items()})


def build_drifts(seed=31):
    """A ramp on the windward side and a long tapering tail in the lee of everything that stands alone on sand."""
    dw.guard()
    dw.use_file_ground()
    ds.clear('DH_Drift')
    rnd = random.Random(seed)
    m = sand()
    obs = []
    for a in actors('DH_'):
        lab = a.get_actor_label()
        if lab.startswith(('DH_LM_', 'DH_Site_')) and 'Plot' not in lab and 'Dam' not in lab and 'Outpost' not in lab:
            o, e = a.get_actor_bounds(False)
            obs.append((lab, o.x * .01, o.y * .01, e.x * .01, e.y * .01, e.z * .01))
    n = 0
    for lab, x, y, ex, ey, ez in sorted(obs):
        big = lab.startswith('DH_LM_')
        r = min((ex + ey) * 0.5, 26.0 if big else 8.0)
        if r < 2.0 or slope(x, y, 12) > 0.28:
            continue
        w = max(1.6, min(r * 0.5, 9.0 if big else 4.2)) * rnd.uniform(0.85, 1.2)
        h = max(0.6, min(ez * 0.35, 4.2 if big else 2.0)) * rnd.uniform(0.8, 1.15)
        for kind in ('Tail', 'Ramp'):
            s = 0.55 if kind == 'Tail' else -0.66
            px, py = x + WIND[0] * r * s, y + WIND[1] * r * s
            sc = (w * rnd.uniform(1.0, 1.5), w, h) if kind == 'Tail' else (w * 0.9, w * 1.15, h * 0.75)
            d = 2.0 * w
            pitch = math.degrees(math.atan2(gz(px + WIND[0] * d, py + WIND[1] * d) - gz(px - WIND[0] * d, py - WIND[1] * d), 2 * d))
            a = ds.place('SM_DH_Drift_' + kind, px, py, WIND_YAW + rnd.uniform(-8, 8), sc, 0.15, label='DH_Drift_%02d_%s' % (n, kind), folder='DH/Drifts', mats=m, pitch=pitch)
            c = a.static_mesh_component
            c.set_render_custom_depth(True)
            c.set_custom_depth_stencil_value(0)
            c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            c.set_editor_property('ld_max_draw_distance', 150000.0 if big else 70000.0)
            if big:
                dw.always(a)
        n += 1
    return n


def build_field_bp():
    """One actor per map square holding all its rocks as instances: a handful of draw calls, streamed as one piece."""
    db.create(FIELD)
    for k in ROCKS:
        db.component(FIELD, k, unreal.InstancedStaticMeshComponent)
    rock = load(dw.MAT + 'M_DH_Rock')
    if not rock.get_editor_property('used_with_instanced_static_meshes'):
        rock.set_editor_property('used_with_instanced_static_meshes', True)
        unreal.MaterialEditingLibrary.recompile_material(rock)
        eal.save_asset(dw.MAT + 'M_DH_Rock', False)
    for k, m in ROCKS.items():
        t = db.component_template(FIELD, k)
        t.set_editor_property('static_mesh', load(ds.MESH + m))
        t.set_editor_property('override_materials', [rock] * len(load(ds.MESH + m).static_materials))   # the meshes themselves default to an engine material
        t.set_editor_property('mobility', unreal.ComponentMobility.STATIC)
        t.set_editor_property('render_custom_depth', True)
        t.set_editor_property('custom_depth_stencil_value', 1)
        scree = k.startswith('Scree')
        t.set_editor_property('instance_end_cull_distance', 30000 if scree else 60000)
        t.set_editor_property('instance_start_cull_distance', 24000 if scree else 48000)
        t.set_editor_property('cast_shadow', not scree)
        if scree:
            t.set_collision_profile_name('NoCollision')
    r = db.compile(FIELD)
    eal.save_asset(db.BP + '/' + FIELD, False)
    return r


def scatter_points(seed=77, step=14.0):
    """Talus: flat ground with a cliff within reach uphill, in broken clusters; plus a very thin scatter on gravel."""
    rnd = random.Random(seed)
    clump = lambda x, y: math.sin(x * 0.021 + 1.7 * math.sin(y * 0.013)) * math.sin(y * 0.018 + 1.3 * math.sin(x * 0.011 + 2.0))
    out = []
    x = -3900.0
    while x < 3900:
        y = -3900.0
        while y < 3900:
            px, py = x + rnd.uniform(-6, 6), y + rnd.uniform(-6, 6)
            y += step
            c = clump(px, py)
            if c < 0.35:
                continue
            if abs(slope(px, py, 6)) > 0.42:
                continue
            z = gz(px, py)
            rise = max(gz(px + 26 * math.cos(a), py + 26 * math.sin(a)) - z for a in (0, .785, 1.57, 2.36, 3.14, 3.93, 4.71, 5.5))
            if rise > 13.0:
                p = 0.50 * (c - 0.2)
            elif mask('Gravel', px, py) > 0.5:
                p = 0.035
            else:
                continue
            if mask('Path', px, py) > 0.1 or (px - 1400) ** 2 + (py - 30) ** 2 < 600 ** 2 or rnd.random() > p:
                continue
            out.append((px, py, z, rise > 13.0))
        x += step
    return out


def build_scatter(seed=78):
    dw.guard()
    ds.clear('DH_RockField')
    rnd = random.Random(seed)
    cells = {}
    for p in scatter_points():
        cells.setdefault((int(math.floor(p[0] / 512)), int(math.floor(p[1] / 512))), []).append(p)
    cls = load(db.BP + '/' + FIELD).generated_class()
    total = 0
    for (i, j), pts in sorted(cells.items()):
        cx, cy = i * 512 + 256.0, j * 512 + 256.0
        a = spawn(cls, (cx * 100, cy * 100, 0), label='DH_RockField_%d_%d' % (i, j), folder='DH/RockFields')
        comps = {c.get_name(): c for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent)}
        tr = {k: [] for k in ROCKS}
        for x, y, z, talus in pts:
            for q in range(rnd.choice((1, 2, 3, 4)) if talus else rnd.choice((1, 1, 2))):
                qx, qy = x + rnd.gauss(0, 5), y + rnd.gauss(0, 5)
                if mask('Path', qx, qy) > 0.02 or any(mask('Path', qx + dx, qy + dy) > 0.1 for dx in (-7, 7) for dy in (-7, 7)):
                    continue                           # keep the road open
                k = rnd.choices(list(ROCKS), (5, 5, 4, 2 if talus else 0.4, 2, 2))[0]
                s = rnd.uniform(0.8, 2.3) if k.startswith('Rock') else rnd.uniform(0.8, 1.5)
                if k.startswith('Scree'):
                    s = rnd.uniform(0.8, 1.6)
                t = unreal.Transform(unreal.Vector((qx - cx) * 100, (qy - cy) * 100, (gz(qx, qy) - 0.25 * s) * 100),
                                     unreal.Rotator(roll=rnd.uniform(-8, 8), pitch=rnd.uniform(-8, 8), yaw=rnd.uniform(0, 360)), unreal.Vector(s, s, s * rnd.uniform(0.8, 1.15)))
                tr[k].append(t)
        for k, ts in tr.items():
            if ts:
                comps[k].add_instances(ts, False, False)
                total += len(ts)
    return len(cells), total


def crests(x0, x1, y0, y1, step, spacing, count):
    c = []
    x = x0
    while x < x1:
        y = y0
        while y < y1:
            z = gz(x, y)
            drop = z - gz(x + WIND[0] * 9, y + WIND[1] * 9)
            if drop > 2.4 and z >= gz(x - WIND[0] * 8, y - WIND[1] * 8) - 0.4 and mask('Rock', x, y) < 0.1:
                c.append((drop, x, y, z))
            y += step
        x += step
    c.sort(reverse=True)
    out = []
    for d, x, y, z in c:
        if all((x - a[0]) ** 2 + (y - a[1]) ** 2 > spacing ** 2 for a in out):
            out.append((x, y, z))
            if len(out) >= count:
                break
    return out


def build_spin():
    """Sand torn off crests: many in the dune sea along the likely routes, few elsewhere. Streamed, and drawn only near the player."""
    dw.guard()
    ds.clear('DH_Spin')
    ns = load(ROOT + '/FX/NS_DH_Spindrift')
    pts = crests(-3800, -2000, -2200, 2600, 12, 230, 46) + crests(-900, 900, -1000, 1000, 12, 330, 9)
    for i, (x, y, z) in enumerate(pts):
        a = spawn(unreal.NiagaraActor, (x * 100, y * 100, z * 100 + 30), label='DH_Spin_%02d' % i, folder='DH/FX')
        a.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=WIND_YAW), False)
        a.niagara_component.set_asset(ns)
        a.niagara_component.set_editor_property('ld_max_draw_distance', 60000.0)
    return len(pts)


def build_edge(r=3960.0):
    """Invisible walls just inside the edge of the landscape."""
    dw.guard()
    ds.clear('DH_Edge')
    for n, x, y, sx, sy in (('W', -r, 0, 10, 2 * r), ('E', r, 0, 10, 2 * r), ('N', 0, -r, 2 * r, 10), ('S', 0, r, 2 * r, 10)):
        a = spawn(unreal.StaticMeshActor, (x * 100, y * 100, 20000), label='DH_Edge_' + n, folder='DH/System')
        c = a.static_mesh_component
        c.set_static_mesh(load('/Engine/BasicShapes/Cube'))
        a.set_actor_scale3d(unreal.Vector(sx, sy, 1200))
        c.set_collision_profile_name('InvisibleWall')
        c.set_cast_shadow(False)
        a.set_actor_hidden_in_game(True)
        c.set_editor_property('hidden_in_game', True)
        c.set_visibility(False)
        dw.always(a)


def solid_landmarks():
    """The giant landmarks collide with their real shape, so the mech can walk under the dam's arches and between the hull ribs."""
    for n in ('Mega_ArchWall', 'Mega_Hull', 'Mega_Monolith', 'Mega_Needle'):
        sm = load(ds.MESH + 'SM_DH_' + n)
        sm.get_editor_property('body_setup').set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        eal.save_asset(ds.MESH + 'SM_DH_' + n, False)
