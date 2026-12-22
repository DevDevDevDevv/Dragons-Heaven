"""mx_group.py -- "build [flagship]" | "shots <spp> <scale> [names|all] [flagship]" : the four crewed mechs standing together on a dry lake bed.

The scene links the four finished .blend files, so it stays small and follows any later change to them; each machine hangs on its own
empty, and its rig is a library override that can still be posed here."""
import sys, os, importlib, time, math
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, numpy as np
from mathutils import Vector, Matrix, noise
import mkblend as mb, tk_look as tl, mx_mat as mm, mx_anim as ma
A = sys.argv[sys.argv.index('--') + 1:]
ROOT = os.path.dirname(W)
FILE = os.path.join(ROOT, 'Mecha', 'Blender', 'Mecha_Group_Presentation.blend')
OUT = os.path.join(ROOT, 'Presentation', 'Mecha', 'Group')
# prefix: place (x, y), heading in degrees (0 looks at the camera, + turns to the machine's left), pose
CREW = {
    'ts': ((-13.6, 1.8), 44, dict(boom_1=(16, 0, 0), sickle=(-10, 0, 0), upperarm=(-6, 0, 0), jaw_upper=(12, 0, 0), jaw_lower=(-12, 0, 0))),
    'cr': ((-3.7, .4), 22, dict(gun_pitch=(-9, 0, 0))),
    'td': ((6.0, 4.6), -15, dict(yaw=(0, 0, 8), gun=(-6, 0, 0), dish=(-8, 0, 12), finder=(0, 0, 6))),
    'cs': ((14.2, .2), -48, dict(neck=(-4, 0, 0))),
}
PILOT = 'cs'                                                      # whose pilot stands in the picture, for scale
CAMS = {
    '01_group': dict(eye=(.6, -34.5, 2.0), to=(-.26, 1.40, 5.95), lens=32.4, size=(3200, 1440)),
    '02_group_from_the_left': dict(eye=(16.3, -30.6, 3.4), to=(2.18, 2.63, 5.86), lens=34.2, size=(3000, 1500)),
    '03_group_from_above': dict(eye=(-12.3, -32.3, 19.0), to=(-1.62, 2.04, 4.81), lens=35.5, size=(2800, 1600)),
    '04_group_rear': dict(eye=(1.3, 37.5, 4.2), to=(.62, 1.50, 6.51), lens=31.9, size=(3000, 1500)),
}
STEM = 'Mecha_Group_'
if A[-1] == 'flagship':                                           # the other line-up: its own places, cameras, file and folder
    import ca_lineup as V
    A = A[:-1]
    CREW, PILOT, CAMS, STEM = V.CREW, V.PILOT, V.CAMS, 'Flagship_'
    FILE, OUT = os.path.join(os.path.dirname(FILE), V.STEM + '.blend'), os.path.join(os.path.dirname(OUT), V.FOLDER)
SKY, HORIZON, SAND = '#7E9499', '#D2BD93', '#B79B6E'


def grain(x, y):
    """height of the ground: hard and nearly flat where the machines stand, dunes further out"""
    d = math.hypot(x, y - 2)
    far = min(1., max(0., (d - 24) / 60))
    h = .055 * noise.noise((x * .22, y * .22, 1.3)) + .022 * noise.noise((x * .9, y * .9, 4.1)) + .010 * noise.noise((x * 2.6, y * 2.6, 7.7))
    h += far * (1.6 * noise.noise((x * .028, y * .045, 2.2)) + 3.6 * far * max(0, noise.noise((x * .011, y * .016, 9.))))
    return h


def hazy(nt, shader, near=50., far=520.):
    """fade a shader into the colour of the horizon with distance"""
    N = nt.nodes
    cam, mr, em, mx = N.new('ShaderNodeCameraData'), N.new('ShaderNodeMapRange'), N.new('ShaderNodeEmission'), N.new('ShaderNodeMixShader')
    mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = near, far
    mr.inputs['To Max'].default_value = .84
    mr.interpolation_type = 'SMOOTHERSTEP'
    em.inputs[0].default_value = (*mb.hexlin(HORIZON), 1)
    em.inputs[1].default_value = .92
    nt.links.new(cam.outputs['View Distance'], mr.inputs['Value'])
    nt.links.new(mr.outputs[0], mx.inputs[0])
    nt.links.new(shader, mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
    nt.links.new(mx.outputs[0], out.inputs['Surface'])


def earth(name, col, col2, rough=.95, crack=True):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = .2
    geo = N.new('ShaderNodeNewGeometry')
    n1, n2 = N.new('ShaderNodeTexNoise'), N.new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value, n1.inputs['Detail'].default_value = .16, 8
    n2.inputs['Scale'].default_value, n2.inputs['Detail'].default_value = 9., 6
    mix, mul = N.new('ShaderNodeMix'), N.new('ShaderNodeMix')
    mix.data_type = mul.data_type = 'RGBA'
    mul.blend_type = 'MULTIPLY'
    mix.inputs[6].default_value, mix.inputs[7].default_value = (*mb.hexlin(col), 1), (*mb.hexlin(col2), 1)
    mul.inputs['Factor'].default_value = .55
    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value, bump.inputs['Distance'].default_value = .5, .03
    for n in (n1, n2):
        L.new(geo.outputs['Position'], n.inputs['Vector'])
    L.new(n1.outputs[0], mix.inputs['Factor'])
    L.new(mix.outputs[2], mul.inputs[6])
    ramp = N.new('ShaderNodeMapRange')
    ramp.inputs['From Min'].default_value, ramp.inputs['From Max'].default_value = .30, .62
    ramp.inputs['To Min'].default_value = .55
    L.new(n2.outputs[0], ramp.inputs['Value'])
    h = n2.outputs[0]
    if crack:                                                     # the lake bed has dried into plates
        v = N.new('ShaderNodeTexVoronoi')
        v.feature = 'DISTANCE_TO_EDGE'
        v.inputs['Scale'].default_value = .62
        warp, add = N.new('ShaderNodeTexNoise'), N.new('ShaderNodeVectorMath')
        warp.inputs['Scale'].default_value = .8
        sc_ = N.new('ShaderNodeVectorMath')
        sc_.operation = 'SCALE'
        sc_.inputs['Scale'].default_value = .9
        L.new(geo.outputs['Position'], warp.inputs['Vector'])
        L.new(warp.outputs[1], sc_.inputs[0])
        L.new(geo.outputs['Position'], add.inputs[0])
        L.new(sc_.outputs[0], add.inputs[1])
        L.new(add.outputs[0], v.inputs['Vector'])
        e = N.new('ShaderNodeMapRange')
        e.inputs['From Max'].default_value = .035
        e.inputs['To Min'].default_value = .42
        L.new(v.outputs[0], e.inputs['Value'])
        t = N.new('ShaderNodeMath')
        t.operation = 'MULTIPLY'
        L.new(e.outputs[0], t.inputs[0])
        L.new(ramp.outputs[0], t.inputs[1])
        k = N.new('ShaderNodeMath')
        k.operation = 'MULTIPLY_ADD'
        k.inputs[1].default_value = 1.6
        L.new(e.outputs[0], k.inputs[0])
        L.new(n2.outputs[0], k.inputs[2])
        g, h = t.outputs[0], k.outputs[0]
    else:
        g = ramp.outputs[0]
    cc = N.new('ShaderNodeCombineColor')
    for i in range(3):
        L.new(g, cc.inputs[i])
    L.new(cc.outputs[0], mul.inputs[7])
    L.new(mul.outputs[2], b.inputs['Base Color'])
    L.new(h, bump.inputs['Height'])
    L.new(bump.outputs[0], b.inputs['Normal'])
    hazy(nt, b.outputs[0])
    return m


def mesh(name, P, F, mat, coll):
    me = bpy.data.meshes.new(name)
    me.from_pydata(P, [], F)
    me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    return o


def land(coll):
    t = np.linspace(-1, 1, 420)
    ax = np.sign(t) * (30 * np.abs(t) + 670 * np.abs(t) ** 5)
    P = [(x, y + 2, grain(x, y + 2)) for y in ax for x in ax]
    n = len(ax)
    F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(n - 1) for i in range(n - 1)]
    mesh('Lake_Bed', P, F, earth('M_Lake_Bed', SAND, '#A58A62'), coll)
    rock = earth('M_Rock', '#8F7B60', '#6E6252', crack=False)
    rng = np.random.default_rng(12)
    # stones: eight shapes, used many times
    import bmesh
    shapes = []
    for k in range(8):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
        sq = rng.uniform(.45, 1., 3)
        for v in bm.verts:
            d = 1 + .42 * noise.noise(v.co * 1.1 + Vector((k * 7., 0, 0))) + .13 * noise.noise(v.co * 3.1 + Vector((0, k * 5., 0)))
            v.co = Vector((v.co.x * sq[0], v.co.y * sq[1], v.co.z * sq[2] * .75)) * d
        me = bpy.data.meshes.new(f'Stone_{k + 1}')
        bm.to_mesh(me)
        bm.free()
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
        me.materials.append(rock)
        shapes.append(me)
    feet = [Vector((*q[0], 0)) for q in CREW.values()]
    st = bpy.data.collections.new('Stones')
    coll.children.link(st)
    i = 0
    while i < 420:
        r, a = 3 + 70 * rng.random() ** 1.3, rng.uniform(0, 2 * math.pi)
        x, y = r * math.cos(a), 2 + r * math.sin(a)
        s = .035 + .16 * rng.random() ** 5 + (.5 * rng.random() ** 2 if r > 26 and i % 9 == 0 else 0)
        if s > .10 and min((Vector((x, y, 0)) - f).length for f in feet) < 6.5:
            continue
        o = bpy.data.objects.new(f'Stone_{i:03d}', shapes[i % 8])
        o.location, o.rotation_euler, o.scale = (x, y, grain(x, y) + s * .10), rng.uniform(0, 6.28, 3) * [.12, .12, 1], (s,) * 3
        st.objects.link(o)
        i += 1
    # table mountains on the horizon
    for k, (az, d, r, h) in enumerate(((-38, 300, 46, 46), (-24, 380, 80, 34), (-9, 420, 34, 62), (13, 360, 60, 40), (31, 300, 38, 56), (44, 400, 90, 36), (118, 340, 70, 44), (150, 380, 50, 60), (178, 330, 80, 38), (207, 390, 44, 58), (236, 350, 70, 42), (76, 360, 60, 52), (-78, 340, 60, 50))):
        c = Vector((d * math.sin(math.radians(az)), d * math.cos(math.radians(az)), -4))
        P, F, m_, n_ = [], [], 26, 72
        for j in range(m_ + 1):
            v = j / m_
            for i in range(n_):
                a = 2 * math.pi * i / n_
                q = Vector((math.cos(a), math.sin(a), 0))
                rr = r * (1.55 - .62 * min(1, v * 2.2) ** .5 - .05 * v) * (1 + .30 * noise.noise(q * 1.4 + Vector((k * 3., 0, 0))) + .09 * noise.noise(q * 5 + Vector((0, k * 3., v * 1.2))))
                rr *= 1 - .022 * math.sin(v * 34 + 2 * noise.noise(q * 2)) if v > .3 else 1
                P.append(c + q * rr * (1 if j < m_ else 0) + Vector((0, 0, h * v + 2.5 * v * noise.noise(q * 2.4 + Vector((k, 0, 0))))))
        for j in range(m_):
            for i in range(n_):
                F.append((j * n_ + i, j * n_ + (i + 1) % n_, (j + 1) * n_ + (i + 1) % n_, (j + 1) * n_ + i))
        mesh(f'Table_Mountain_{k + 1}', P, F, rock, coll)


def sky(sc):
    w = bpy.data.worlds.new('Dusty_Sky')
    sc.world = w
    w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    bg = next(n for n in N if n.type == 'BACKGROUND')
    tc, sp, cr = N.new('ShaderNodeTexCoord'), N.new('ShaderNodeSeparateXYZ'), N.new('ShaderNodeValToRGB')
    L.new(tc.outputs['Generated'], sp.inputs[0])
    e = cr.color_ramp.elements
    e[0].position, e[0].color = 0., (*mb.hexlin(HORIZON), 1)
    e[1].position, e[1].color = .62, (*mb.hexlin(SKY) * .82, 1)
    q = e.new(.10)
    q.color = (*(mb.hexlin(HORIZON) * .72 + mb.hexlin(SKY) * .28), 1)
    q = e.new(.28)
    q.color = (*(mb.hexlin(HORIZON) * .22 + mb.hexlin(SKY) * .78), 1)
    no, mx, mp_ = N.new('ShaderNodeTexNoise'), N.new('ShaderNodeMix'), N.new('ShaderNodeMapping')      # long thin cloud
    mp_.inputs['Scale'].default_value = (1.4, 1.4, 9.)
    no.inputs['Scale'].default_value, no.inputs['Detail'].default_value = 1.6, 9
    L.new(tc.outputs['Generated'], mp_.inputs[0])
    L.new(mp_.outputs[0], no.inputs['Vector'])
    mr = N.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value, mr.inputs['To Max'].default_value = .50, .74, .55
    L.new(no.outputs[0], mr.inputs['Value'])
    mx.data_type = 'RGBA'
    mx.inputs[7].default_value = (*mb.hexlin('#E4D6B8'), 1)
    L.new(sp.outputs[2], cr.inputs[0])
    L.new(mr.outputs[0], mx.inputs['Factor'])
    L.new(cr.outputs[0], mx.inputs[6])
    L.new(mx.outputs[2], bg.inputs[0])
    bg.inputs[1].default_value = .92


def build():
    t0 = time.time()
    mb.reset()
    sc = bpy.context.scene
    sc.name = 'Dragons_Heaven_Mech_Collection'
    bpy.ops.wm.save_as_mainfile(filepath=FILE)
    for pre, (at, yaw, pose) in CREW.items():
        MD = importlib.import_module(pre + '_model')
        src = os.path.join(ROOT, 'Mecha', 'Blender', MD.NAME + '.blend')
        if not os.path.exists(src):
            print('GROUP missing', src)
            continue
        with bpy.data.libraries.load(src, link=True, relative=True) as (a, b):
            b.collections = [MD.NAME]
        lib = b.collections[0]
        sc.collection.children.link(lib)
        ov = lib.override_hierarchy_create(sc, bpy.context.view_layer, do_fully_editable=True)
        if lib.name in sc.collection.children and sc.collection.children[lib.name].library:
            sc.collection.children.unlink(lib)
        if ov.name not in {c.name for c in sc.collection.children_recursive if not c.library}:
            sc.collection.children.link(ov)
        E = bpy.data.objects.new(f'Place_{MD.SHORT}', None)
        E.empty_display_type, E.empty_display_size = 'CIRCLE', 4.5
        sc.collection.objects.link(E)
        tops = [o for o in ov.all_objects if o.parent is None]
        for o in tops:
            o.parent = E
        E.location = (*at, 0)
        E.rotation_euler = (0, 0, math.radians(yaw))
        rig = next(o for o in ov.all_objects if o.type == 'ARMATURE' and 'Pilot' not in o.name)
        for o in ov.all_objects:
            if o.type == 'ARMATURE' and o.animation_data:
                for t in o.animation_data.nla_tracks:
                    t.mute = True if o == rig or pre != PILOT else False
            if '_Pilot' in o.name and pre != PILOT:
                o.hide_render = o.hide_viewport = True
        for bn, v in pose.items():
            ma.set_pose(rig.pose.bones[bn], v)
        print('GROUP', round(time.time() - t0), MD.NAME, len(ov.all_objects), 'objects, on the empty:', [o.name for o in tops], flush=True)
    place = bpy.data.collections.new('Landscape')
    sc.collection.children.link(place)
    land(place)
    sky(sc)
    L = bpy.data.lights.new('Sun', 'SUN')
    L.energy, L.angle, L.color = 6.2, math.radians(1.6), (1., .87, .69)
    s = bpy.data.objects.new('Sun', L)
    s.rotation_euler = (math.radians(56), 0, math.radians(-52))
    place.objects.link(s)
    for n, q in CAMS.items():
        cd = bpy.data.cameras.new('Camera_' + n)
        c = bpy.data.objects.new('Camera_' + n, cd)
        place.objects.link(c)
        mb.look(c, Vector(q['eye']), Vector(q['to']))
        cd.lens, cd.clip_end, cd.clip_start = q['lens'], 2000, .1
    sc.camera = bpy.data.objects['Camera_' + next(iter(CAMS))]
    sc.render.resolution_x, sc.render.resolution_y = next(iter(CAMS.values()))['size']
    sc.frame_set(1)
    tl.cycles(128)
    bpy.ops.wm.save_mainfile(compress=True)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile(compress=True)
    if os.path.exists(FILE + '1'):
        os.remove(FILE + '1')
    print('GROUP', round(time.time() - t0), 'saved', FILE, round(os.path.getsize(FILE) / 1e6, 1), 'MB')


def shots(spp, k, names):
    bpy.ops.wm.open_mainfile(filepath=FILE)
    sc = bpy.context.scene
    os.makedirs(OUT, exist_ok=True)
    tl.cycles(spp)
    print(mm.gpu())
    sc.view_settings.exposure = .25
    for n in names:
        t0 = time.time()
        q = CAMS[n]
        sc.camera = bpy.data.objects['Camera_' + n]
        mb.look(sc.camera, Vector(q['eye']), Vector(q['to']))
        sc.camera.data.lens = q['lens']
        w, h = (int(round(v * k / 2)) * 2 for v in q['size'])
        tl.shot(os.path.join(OUT, f'{"_" if k < 1 else STEM}{n}.png'), w, h)
        print('SHOT', n, w, h, round(time.time() - t0), 's', flush=True)


if A[0] == 'build':
    build()
else:
    shots(int(A[1]), float(A[2]), list(CAMS) if len(A) < 4 or A[3] == 'all' else A[3].split(','))
