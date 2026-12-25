"""make_watch_art.py : the pictures in Avocet's watch, cut out on nothing (RGBA), into ArtCollection/UI/Watch.
  -- machines [name,...]   the machines she can own, from their finished Blender files     T_DH_Cut_<id>.png     1024 px
  -- weapons               what she carries                                               T_DH_Item_DA_<id>.png  256 px
  -- items [name,...]      supplies, parts and papers, modelled here                      T_DH_Item_<id>.png     256 px
Another machine: one line in MACHINES. Another thing to carry: one function in ITEMS with the name it has in catalogue.json."""
import sys, os, math
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, numpy as np
from mathutils import Vector, Matrix
import tk_look as tl
ART = os.path.dirname(W)
OUT = os.path.join(ART, 'UI', 'Watch')
# file, turned (degrees), seen from above (degrees)
MACHINES = dict(Castellan=('Mecha/Blender/Mech07_Castellan.blend', -32, 5), Whimbrel=('Vehicles/Blender/Vehicle02_Whimbrel.blend', -48, 14),
                Breakwater=('Vehicles/Blender/Vehicle01_Breakwater.blend', -44, 14), Tollkeeper=('Mecha/Blender/Mech01_Tollkeeper.blend', -32, 5))
# file, turned, seen from above, rolled; and what is left out of the picture: 'shell', the loose one lying beside a gun, or everything below a height
WEAPONS = dict(SalvageHook=('Weapons/Blender/Weapon01_SalvageHook.blend', -14, 6, -38, 1.18), SignalPistol=('Weapons/Blender/Weapon02_SignalPistol.blend', -12, 10, -8, 'shell'),
               DustGun=('Weapons/Blender/Weapon05_DustGun.blend', -12, 10, -8, 'shell'), Repeater=('Weapons/Blender/Weapon06_Repeater.blend', -12, 10, -8, 'shell'),
               Reaver=('Weapons/Blender/Weapon07_Reaver.blend', -14, 6, -38, .92), WardStaff=('Weapons/Blender/Weapon08_WardStaff.blend', -14, 6, -38, 1.075),
               Courier=('Weapons/Blender/Weapon09_Courier.blend', -12, 10, -8, 'shell'),
               Marshal=('Weapons/Blender/Weapon10_Marshal.blend', -12, 10, -8, 'shell'),
               Dromedary=('Weapons/Blender/Weapon11_Dromedary.blend', -12, 10, -8, 'shell'),
               Sweeper=('Weapons/Blender/Weapon12_Sweeper.blend', -12, 10, -30, 'shell'),
               Longreach=('Weapons/Blender/Weapon13_Longreach.blend', -12, 10, -30, 'shell'),
               Levy=('Weapons/Blender/Weapon14_Levy.blend', -12, 10, -30, 'shell'),
               HandBomb=('Weapons/Blender/Weapon15_HandBomb.blend', -20, 14, -14, None), RamCharge=('Weapons/Blender/Weapon16_RamCharge.blend', -20, 14, -24, None),
               DragonsFire=('Weapons/Blender/Weapon03_DragonsFire.blend', -62, 14, -14, None))


def clear():
    for o in list(bpy.data.objects):
        if o.name.split('.')[0] in ('key', 'fill', 'rim', 'Backdrop', 'StudioPivot') or o.type == 'LIGHT':
            bpy.data.objects.remove(o)


def shown():
    return [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.hide_render and o.visible_get()]


def shot(obs, path, size, az, el, roll=0., spp=64, margin=1.06, exposure=.35, look='AgX - Base Contrast'):
    """everything in obs, as large as the square allows"""
    clear()
    sc = bpy.context.scene
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    P = []
    for o in obs:
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        v = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get('co', v)
        v = v.reshape(-1, 3)[::max(1, len(me.vertices) // 20000)]
        M = np.array(e.matrix_world)
        P.append(v @ M[:3, :3].T + M[:3, 3])
        e.to_mesh_clear()
    P = np.concatenate(P)
    lo, hi = P.min(0), P.max(0)
    mid, big = (lo + hi) / 2, float((hi - lo).max())
    tl.studio('hero', ground=False)
    k = big / 12.
    for o in bpy.data.objects:                                      # the studio is laid out for a twelve metre machine
        if o.type == 'LIGHT' and o.name.split('.')[0] in ('key', 'fill', 'rim'):
            o.location = Vector(np.array(o.location) * k + np.array((mid[0], mid[1], lo[2])))
            o.data.size *= k
            o.data.energy *= k * k
    piv = bpy.data.objects.get('StudioPivot')
    piv.location = (0, 0, 0)
    cam = tl.camera(az, el, tuple(mid), 1., dist=big * 6, roll=roll)
    bpy.context.view_layer.update()
    C = np.array(cam.matrix_world.inverted())
    Q = P @ C[:3, :3].T + C[:3, 3]
    a, b = Q[:, :2].min(0), Q[:, :2].max(0)
    s = float((b - a).max()) * margin
    m = (a + b) / 2
    cam.location += cam.matrix_world.to_3x3() @ Vector((m[0], m[1], 0))
    cam.data.ortho_scale = s
    cam.data.clip_start, cam.data.clip_end = big * .01, big * 40
    tl.cycles(spp, look_=look)
    sc.render.film_transparent = True
    sc.render.image_settings.color_mode = 'RGBA'
    sc.view_settings.exposure = exposure
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tl.shot(path, size, size)
    print('CUT', os.path.basename(path), len(obs), 'meshes', np.round(hi - lo, 2), flush=True)


def machine(name):
    f, az, el = MACHINES[name]
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ART, f))
    obs = shown()
    print(name, [(o.name, len(o.data.polygons)) for o in obs][:12], flush=True)
    obs = [o for o in obs if o.name.split('.')[0] != 'Backdrop' and 'Pilot' not in o.name and 'Avocet' not in o.name]
    for o in shown():
        o.hide_render = o not in obs
    shot(obs, os.path.join(OUT, 'T_DH_Cut_%s.png' % name), 1024, az, el, spp=48)


def weapon(name):
    f, az, el, roll, cut_at = WEAPONS[name]
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ART, f))
    obs = [o for o in shown() if o.name.split('.')[0] != 'Backdrop']
    for o in obs:                                                   # (the pistol's loose shell lies beside it; a pole is too long for a square, so its head stands for it)
        import bmesh
        b = bmesh.new()
        b.from_mesh(o.data)
        bmesh.ops.delete(b, geom=[v for v in b.verts if cut_at is not None and (v.co.y > .2 if cut_at == 'shell' else v.co.z < cut_at)], context='VERTS')
        b.to_mesh(o.data)
        b.free()
    shot(obs, os.path.join(OUT, 'T_DH_Item_DA_%s.png' % name), 256, az, el, roll)


# ------------------------------------------------------------------ things to carry, in centimetres-as-metres, sat on z = 0
def paint(col, rough=.6, metal=0., wear='#D8C6A4', grain=6., amount=.35, low=.62):
    """one paint: its colour uneven, its edges and high spots rubbed"""
    from mkblend import hexlin
    m = bpy.data.materials.new('p')
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = grain
    n.inputs['Detail'].default_value = 6
    g = nt.nodes.new('ShaderNodeNewGeometry')
    r = nt.nodes.new('ShaderNodeMapRange')
    r.inputs['From Min'].default_value, r.inputs['From Max'].default_value = .50, .60
    nt.links.new(g.outputs['Pointiness'], r.inputs['Value'])
    c = np.array(hexlin(col))
    v = nt.nodes.new('ShaderNodeValToRGB')
    v.color_ramp.elements[0].position, v.color_ramp.elements[1].position = .35, .68
    v.color_ramp.elements[0].color = (*(c * low), 1)
    v.color_ramp.elements[1].color = (*np.minimum(c * 1.18, 1), 1)
    nt.links.new(n.outputs[0], v.inputs[0])
    x = nt.nodes.new('ShaderNodeMix')
    x.data_type = 'RGBA'
    k = nt.nodes.new('ShaderNodeMath')
    k.operation = 'MULTIPLY'
    k.inputs[1].default_value = amount
    nt.links.new(r.outputs[0], k.inputs[0])
    nt.links.new(k.outputs[0], x.inputs[0])
    nt.links.new(v.outputs[0], x.inputs[6])
    x.inputs[7].default_value = (*hexlin(wear), 1)
    nt.links.new(x.outputs[2], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value, b.inputs['Metallic'].default_value = rough, metal
    return m


def solid(kind, mat, at=(0, 0, 0), turn=(0, 0, 0), size=(1, 1, 1), bevel=.04, **k):
    getattr(bpy.ops.mesh, 'primitive_%s_add' % kind)(location=at, rotation=[math.radians(a) for a in turn], **k)
    o = bpy.context.object
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False)
    if bevel:
        m = o.modifiers.new('b', 'BEVEL')
        m.width, m.segments, m.limit_method = bevel, 3, 'ANGLE'
    for p in o.data.polygons:
        p.use_smooth = True
    m = o.modifiers.new('w', 'WEIGHTED_NORMAL') if bevel else None
    o.data.materials.append(mat)
    return o


def cut(o, by):
    m = o.modifiers.new('c', 'BOOLEAN')
    m.object, m.operation = by, 'DIFFERENCE'
    o.modifiers.move(len(o.modifiers) - 1, 0)
    by.hide_render = True
    by.hide_set(True)


def cyl(mat, r, h, at=(0, 0, 0), turn=(0, 0, 0), n=48, bevel=.04):
    return solid('cylinder', mat, at, turn, bevel=bevel, radius=r, depth=h, vertices=n)


def cube(mat, size, at=(0, 0, 0), turn=(0, 0, 0), bevel=.04):
    return solid('cube', mat, at, turn, tuple(s / 2 for s in size), bevel)


def sheet(mat, w, h, at, turn, curl=.2, folds=0, seed=0):
    """a sheet of paper that has been in a pocket"""
    o = solid('grid', mat, at, turn, (w / 2, h / 2, 1), 0, x_subdivisions=40, y_subdivisions=40)
    rnd = np.random.default_rng(seed)
    a, b = rnd.uniform(.6, 1.4, 2)
    for v in o.data.vertices:
        x, y = v.co.x / w * 2, v.co.y / h * 2
        v.co.z += curl * (.6 * (x * y) + .5 * abs(x) ** 3 * a + .35 * abs(y) ** 3 * b) + (.05 * abs(((y * folds / 2) % 1) - .5) if folds else 0)
    s = o.modifiers.new('s', 'SOLIDIFY')
    s.thickness = .02
    return o


def lines(mat, w, h, n, seed=1, up=.03, words=True):
    """rows of writing on a sheet, as thin raised strokes; returns (x, y, length)"""
    rnd = np.random.default_rng(seed)
    out = []
    for i in range(n):
        x, y = -w / 2, h / 2 - (i + .5) * h / n
        while x < w / 2 - .1:
            l = min(rnd.uniform(.10, .42), w / 2 - x)
            out.append((x + l / 2, y, l))
            x += l + .07
    return out


def item_Bandage():
    c, t, r = paint('#E6DABF', .95, 0, '#FFFFFF', 3, .2, .86), paint('#8E7A56', .9), paint('#A8382A', .7)
    cyl(c, 1., 1.5, (0, 0, 1.), (0, 90, 0), 64, .10)
    for k in range(4):
        cyl(c, 1.015 + .012 * k, .10, (-.55 + .37 * k, 0, 1.), (0, 90, 0), 64, .03)
    cyl(t, .26, 1.56, (0, 0, 1.), (0, 90, 0), 32, .03)
    sheet(c, 1.45, 2.0, (0, -1.35, .10), (4, 0, 0), .06, 0, 3)
    cube(r, (.62, .05, .20), (0, -1.02, 1.05), bevel=.02)
    cube(r, (.20, .05, .62), (0, -1.026, 1.05), bevel=.02)
    return -28, 26


def item_Water():
    b, l, m = paint('#6E7F78', .45, .55), paint('#5A3826', .7), paint('#B08B45', .4, .9)
    o = cyl(b, 1.25, .85, (0, 0, 1.3), (90, 0, 0), 64, .26)
    cyl(l, 1.27, .30, (0, 0, 1.3), (90, 0, 0), 64, .05)
    cyl(l, .62, .92, (0, 0, 1.3), (90, 0, 0), 48, .05)
    cyl(m, .30, .95, (0, -.02, 1.3), (90, 0, 0), 32, .05)
    cyl(m, .30, .42, (0, 0, 2.68), n=32)
    cyl(l, .24, .30, (0, 0, 2.98), n=24, bevel=.08)
    solid('torus', l, (0, 0, 2.0), (90, 0, 0), (1, .72, 1), 0, major_radius=1.36, minor_radius=.055, major_segments=64)
    return -26, 14


def item_Rounds():
    l, b, r, d = paint('#5A3826', .7), paint('#C29A4E', .35, .95), paint('#9A3325', .75), paint('#3E2618', .8)
    cube(l, (2.3, .95, 1.5), (0, 0, .75), bevel=.14)
    for k in range(5):
        x = -.86 + k * .43
        cyl(r, .175, 1.0, (x, -.05, 1.75), n=24, bevel=.03)
        cyl(b, .185, .34, (x, -.05, 2.22), n=24, bevel=.03)
        cyl(b, .205, .06, (x, -.05, 2.40), n=24, bevel=.015)
        cube(d, (.40, .10, .62), (x, -.50, 1.02), bevel=.05)
    cube(d, (2.36, .10, .16), (0, -.49, .52), bevel=.04)
    cyl(b, .15, .10, (0, -.56, .52), (90, 0, 0), 24, .03)
    return -24, 20


def item_Plate():
    p, s, d = paint('#7C8468', .55, .2, '#B9B0A0', 3., .8), paint('#6E6A64', .45, .85), paint('#A8843C', .5, .4)
    for k, (z, a, m) in enumerate(((.14, -12, s), (.44, 6, p), (.74, -3, p))):
        o = cube(m, (2.7, 1.9, .24), (0, 0, z), (0, 0, a), .07)
        for x in (-1.12, 1.12):
            for y in (-.72, .72):
                q = Matrix.Rotation(math.radians(a), 3, 'Z') @ Vector((x, y, 0))
                cyl(s, .10, .10, (q.x, q.y, z + .14), n=6, bevel=.02)
    cube(d, (1.5, .34, .02), (0, 0, .87), (0, 0, -3), .005)
    return -32, 32


def item_Alloy():
    a, b = paint('#C9CDD0', .24, 1., '#FFFFFF', 3., .4), paint('#5C7F92', .35, .9)
    for x, y, z, t in ((-.62, 0, .32, 4), (.62, .05, .32, -5), (0, 0, .92, 9)):
        o = cube(a, (1.02, 2.3, .56), (x, y, z), (0, 0, t), .13)
        for v in o.data.vertices:
            if v.co.z > 0:
                v.co.x *= .78
                v.co.y *= .90
        cube(b, (.44, .80, .02), (x, y, z + .285), (0, 0, t), .004)
    return -38, 26


def item_Gear():
    s, b, d = paint('#6A6762', .38, .95, '#D0CABC', 4., .7), paint('#B08B45', .35, .95), paint('#2B2622', .7, .3)
    n = 18
    o = cyl(s, 1.28, .52, (0, 0, 1.55), (90, 0, 0), 96, .04)
    for k in range(n):
        a = 2 * math.pi * k / n
        t = cube(s, (.24, .52, .34), (1.38 * math.cos(a), 0, 1.55 + 1.38 * math.sin(a)), (0, 90 - math.degrees(a), 0), .04)
        for v in t.data.vertices:
            if v.co.z > 0:
                v.co.x *= .66
    for k in range(6):
        a = 2 * math.pi * (k + .5) / 6
        h = cyl(d, .24, 1., (.80 * math.cos(a), 0, 1.55 + .80 * math.sin(a)), (90, 0, 0), 32, 0)
        cut(o, h)
    cyl(b, .42, .74, (0, 0, 1.55), (90, 0, 0), 48, .05)
    cyl(d, .22, .76, (0, 0, 1.55), (90, 0, 0), 32, .01)
    return -30, 12


def item_Lens():
    b, d, r = paint('#B08B45', .35, .95), paint('#2B2622', .6, .4), paint('#A8382A', .5)
    g = bpy.data.materials.new('glass')
    g.use_nodes = True
    s = next(n for n in g.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    s.inputs['Base Color'].default_value = (.055, .20, .23, 1)
    s.inputs['Roughness'].default_value, s.inputs['Metallic'].default_value = .04, .35
    s.inputs['Emission Color'].default_value, s.inputs['Emission Strength'].default_value = (.10, .42, .45, 1), .35
    cyl(d, 1.28, .62, (0, .10, 1.45), (90, 0, 0), 72, .08)
    solid('torus', b, (0, -.24, 1.45), (90, 0, 0), bevel=0, major_radius=1.18, minor_radius=.16, major_segments=72, minor_segments=20)
    o = solid('uv_sphere', g, (0, -.12, 1.45), (90, 0, 0), (1.06, 1.06, .46), 0, segments=64, ring_count=32)
    for k in range(6):
        a = 2 * math.pi * k / 6 + .3
        cyl(d, .085, .10, (1.18 * math.cos(a), -.41, 1.45 + 1.18 * math.sin(a)), (90, 0, 0), 6, .015)
    cube(r, (.30, .50, .16), (0, .10, 2.78), bevel=.04)
    return -30, 10


def item_Notes():
    p, i, l, r = paint('#E9DDBF', .95, 0, '#FFFFFF', 1.2, .1, .88), paint('#2B211B', .9), paint('#6B4630', .7), paint('#A8382A', .7)
    cube(l, (2.1, 2.8, .10), (0, 0, .05), (0, 0, 0), .04)
    cube(p, (1.96, 2.66, .30), (0, 0, .25), (0, 0, 0), .02)
    cube(p, (1.94, 2.62, .02), (.04, .02, .42), (0, 0, -2), .004)
    for x, y, w in lines(i, 1.5, .95, 5, 3):
        cube(i, (w, .035, .012), (x + .02, y + .72, .435), bevel=0)
    # a drawing on the page: a joint and its pin, with an arrow
    solid('torus', i, (-.30, -.52, .435), bevel=0, major_radius=.36, minor_radius=.018, minor_segments=6)
    solid('torus', i, (-.30, -.52, .435), bevel=0, major_radius=.15, minor_radius=.015, minor_segments=6)
    cube(i, (.95, .03, .012), (.36, -.32, .435), (0, 0, 22), 0)
    cube(i, (.95, .03, .012), (.36, -.72, .435), (0, 0, -22), 0)
    cube(r, (.50, .03, .012), (.45, -.52, .437), (0, 0, 0), 0)
    cyl(l, .075, 2.3, (1.32, -.1, .10), (90, 0, 8), 6, .01)
    solid('torus', l, (0, 1.05, .30), (90, 0, 90), (1, 1, 1), 0, major_radius=.0001 + .24, minor_radius=.05)
    return -24, 52


def item_Orders():
    p, i, r, g = paint('#E3D3AE', .95, 0, '#FFFFFF', 1.2, .1, .88), paint('#2B211B', .9), paint('#A32C20', .45), paint('#4C5B43', .8)
    sheet(p, 2.0, 2.7, (0, 0, .16), (0, 0, 5), .10, 0, 5)
    R_ = Matrix.Rotation(math.radians(5), 3, 'Z')
    for x, y, w in lines(i, 1.45, 1.05, 6, 8):
        q = R_ @ Vector((x, y + .10, 0))
        cube(i, (w, .045, .02), (q.x, q.y, .20 + .02 * abs(x)), (0, 0, 5), 0)
    q = R_ @ Vector((0, 1.0, 0))
    solid('torus', i, (q.x, q.y, .21), bevel=0, major_radius=.17, minor_radius=.02, minor_segments=6)
    for k in range(8):                                                # the Empire's sun: a disc in eight rays
        a = 2 * math.pi * k / 8
        cube(i, (.10, .03, .02), (q.x + .27 * math.cos(a), q.y + .27 * math.sin(a), .22), (0, 0, math.degrees(a)), 0)
    cyl(i, .08, .02, (q.x, q.y, .21), bevel=0)
    q = R_ @ Vector((.45, -.95, 0))
    cube(g, (.20, .80, .03), (q.x - .06, q.y - .26, .23), (0, 0, 14), .01)
    cube(g, (.20, .80, .03), (q.x + .10, q.y - .24, .24), (0, 0, -12), .01)
    cyl(r, .33, .10, (q.x, q.y, .28), n=20, bevel=.05)
    solid('torus', r, (q.x, q.y, .33), bevel=0, major_radius=.20, minor_radius=.03)
    return -22, 54


def item_DragonPlans():
    """the sheet of the great gun, drawn in cream on blue, with the tube it was carried off in"""
    b, c, t, m, r = paint("#23457E", .95, 0, "#4C6FA8", 1.2, .18, .86), paint("#F0E2BE", .9), paint("#4A4B33", .85), paint("#A07C3C", .4, .95), paint("#A32C20", .45)
    cube(b, (3.3, 2.1, .06), (0, .25, .03), bevel=.012)
    z = .068
    bar = lambda x, y, w, h=.035, a=0: cube(c, (w, h, .014), (x, y, z), (0, 0, a), 0)
    for x, y, w, h in ((0, 1.2, 3.1, .03), (0, -.7, 3.1, .03), (-1.55, .25, .03, 1.9), (1.55, .25, .03, 1.9)):
        bar(x, y, w, h)
    # the gun from the side: cowl, barrel run out, gate, pipes at the back, two grips
    pts = [(-1.05, .22), (-1.0, .52), (-.70, .70), (-.25, .74), (.15, .66), (.42, .50), (.42, .30), (.10, .12), (-.55, .06), (-.95, .10), (-1.05, .22)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        bar((x0 + x1) / 2, (y0 + y1) / 2, math.hypot(x1 - x0, y1 - y0) + .03, .045, math.degrees(math.atan2(y1 - y0, x1 - x0)))
    for y in (.50, .30):
        bar(.82, y, .82, .04)
    for x in (.62, .92, 1.22):
        bar(x, .40, .04, .24)
    for x0, y0, x1, y1 in ((1.05, .02, 1.36, .14), (1.36, .14, 1.36, .66), (1.36, .66, 1.05, .78), (-1.05, .40, -1.30, .46), (-1.05, .28, -1.30, .28), (-1.02, .16, -1.28, .10), (-.55, .06, -.62, -.12), (-.20, .08, -.27, -.10)):
        bar((x0 + x1) / 2, (y0 + y1) / 2, math.hypot(x1 - x0, y1 - y0) + .02, .04, math.degrees(math.atan2(y1 - y0, x1 - x0)))
    # measures under it, a section beside them
    bar(.05, -.26, 2.5, .02)
    for x in (-1.2, .42, 1.3):
        bar(x, -.26, .02, .12)
    for q in (.17, .09):
        solid("torus", c, (1.12, -.47, z), bevel=0, major_radius=q, minor_radius=.016, minor_segments=6)
    for x, y, w in lines(c, 1.9, .26, 2, 11):
        bar(x - .35, y - .49, w, .03)
    # the tube, its brass caps, the seal of the Empire
    cyl(t, .27, 3.1, (-.15, -1.20, .27), (0, 90, 7), 40, .02)
    a = math.radians(7)
    for s in (-1, 1):
        cyl(m, .31, .30, (-.15 + s * 1.5 * math.cos(a), -1.20 + s * 1.5 * math.sin(a), .27), (0, 90, 7), 40, .05)
    solid("torus", m, (-.15, -1.20, .27), (0, 90, 7), bevel=0, major_radius=.28, minor_radius=.035)
    cyl(r, .24, .09, (.35, -1.16, .56), n=20, bevel=.04)
    solid("torus", r, (.35, -1.16, .60), bevel=0, major_radius=.14, minor_radius=.025)
    return -14, 56


def item_Lock():
    b, s, d = paint('#B08B45', .4, .95), paint('#6A6762', .35, .95), paint('#1E1815', .9)
    cube(b, (2.0, .72, 1.6), (0, 0, .85), bevel=.18)
    solid('torus', s, (0, 0, 1.75), (90, 0, 0), (1, 1.15, 1), 0, major_radius=.66, minor_radius=.16, major_segments=64, minor_segments=20)
    cyl(d, .20, .05, (0, -.36, .98), (90, 0, 0), 32, .01)
    cube(d, (.16, .05, .46), (0, -.36, .68), bevel=.02)
    return -24, 12


ITEMS = {k[5:]: f for k, f in list(globals().items()) if k.startswith('item_')}


def item(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.data.scenes[0]
    az, el = ITEMS[name]()
    shot(shown(), os.path.join(OUT, 'T_DH_Item_%s.png' % name), 256, az, el, spp=96, exposure=.55, look='AgX - Very High Contrast')


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    pick = a[1].split(',') if len(a) > 1 else None
    kind = a[0]
    for n in pick or dict(machines=MACHINES, weapons=WEAPONS, items=ITEMS)[kind]:
        dict(machines=machine, weapons=weapon, items=item)[kind](n)
