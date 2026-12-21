"""Textured look: materials from the painted atlases, studio light, camera helpers."""
import bpy, math, os, sys
import numpy as np
from mathutils import Vector, Euler
W = os.path.dirname(os.path.abspath(__file__))


def tex_material(name, d, k, normal='OBJECT', pre='TK'):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes.get('Principled BSDF')

    def img(suffix, data=True):
        p = os.path.join(d, f'{pre}_{k}_{suffix}.png')
        if not os.path.exists(p):
            return None
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(p, check_existing=True)
        t.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'
        return t
    a = img('base', False)
    nt.links.new(a.outputs[0], b.inputs['Base Color'])
    o = img('orm')
    s = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(o.outputs[0], s.inputs[0])
    nt.links.new(s.outputs[1], b.inputs['Roughness'])
    nt.links.new(s.outputs[2], b.inputs['Metallic'])
    n = img('objn' if normal == 'OBJECT' else 'nrm')
    if n:
        nm = nt.nodes.new('ShaderNodeNormalMap')
        nm.space = normal
        nt.links.new(n.outputs[0], nm.inputs['Color'])
        nt.links.new(nm.outputs[0], b.inputs['Normal'])
    e = img('emit')
    if e:
        mx = nt.nodes.new('ShaderNodeMix')
        mx.data_type = 'RGBA'
        mx.blend_type = 'MULTIPLY'
        mx.inputs['Factor'].default_value = 1
        nt.links.new(a.outputs[0], mx.inputs[6])
        nt.links.new(e.outputs[0], mx.inputs[7])
        nt.links.new(mx.outputs[2], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = 2.2
    b.inputs['Specular IOR Level'].default_value = .35
    nt.nodes.active = a
    return m


def apply(objs, d, normal='OBJECT', pre='TK'):
    ms = [tex_material(f'{pre}_{k}', d, k, normal, pre) for k in 'AB']
    for o in objs:
        me = o.data
        at = np.empty(len(me.polygons), np.int32)
        me.attributes['atlas'].data.foreach_get('value', at)
        me.materials.clear()
        for m in ms:
            me.materials.append(m)
        me.polygons.foreach_set('material_index', at)
        me.update()
    return ms


def area(name, loc, target, size, power, color, shape='DISK'):
    l = bpy.data.lights.new(name, 'AREA')
    l.shape = shape
    l.size = size
    l.energy = power
    l.color = color
    o = bpy.data.objects.new(name, l)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def studio(kind='hero', ground=True, back='#8E8A80', H=13.):
    """miniature photography: one big warm key, cool fill from the sky side, thin rim"""
    from mkblend import hexlin
    sc = bpy.context.scene
    w = bpy.data.worlds.new('studio')
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    c = hexlin(back)
    L = []
    if kind == 'hero':
        bg.inputs[0].default_value = (*(c * np.array([.92, .98, 1.08])), 1)
        bg.inputs[1].default_value = .42
        L.append(area('key', (-9, -15, 17), (0, 0, 6), 5.0, 3600, (1.0, .90, .76)))
        L.append(area('fill', (16, -11, 7), (0, 0, 6), 9.0, 620, (.74, .84, 1.0)))
        L.append(area('rim', (7, 15, 15), (0, 0, 8), 4.0, 2300, (1.0, .93, .84)))
    elif kind == 'neutral':
        bg.inputs[0].default_value = (.5, .5, .5, 1)
        bg.inputs[1].default_value = .62
        L.append(area('key', (-10, -15, 18), (0, 0, 6), 9.0, 2900, (1, 1, 1)))
        L.append(area('fill', (15, -13, 9), (0, 0, 6), 12.0, 900, (1, 1, 1)))
        L.append(area('rim', (4, 16, 16), (0, 0, 8), 8.0, 1500, (1, 1, 1)))
    if ground:
        g = cyc(back)
        L.append(g)
    piv = bpy.data.objects.new('StudioPivot', None)
    sc.collection.objects.link(piv)
    for o in L:
        o.parent = piv
    return L


def cyc(back, r=70, z0=0.):
    """seamless backdrop"""
    from mkblend import hexlin
    n = 24
    P, F = [], []
    prof = [(-60, 0), (14, 0)] + [(14 + 16 * math.sin(a), 16 - 16 * math.cos(a)) for a in np.linspace(.1, math.pi / 2, 12)] + [(30, 60)]
    for i, (y, z) in enumerate(prof):
        P += [(-r, y, z + z0), (r, y, z + z0)]
    for i in range(len(prof) - 1):
        F.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    me = bpy.data.meshes.new('Backdrop')
    me.from_pydata(P, [], F)
    me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    o = bpy.data.objects.new('Backdrop', me)
    bpy.context.scene.collection.objects.link(o)
    m = bpy.data.materials.new('Backdrop')
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*hexlin(back), 1)
    b.inputs['Roughness'].default_value = .95
    me.materials.append(m)
    return o


def camera(az, el, target, scale=None, dist=40., lens=85, roll=0):
    """az 0 = seen from the front (-Y); positive turns towards the machine's left (+X)"""
    from mkblend import get_cam, look
    c = get_cam()
    a, e = math.radians(az), math.radians(el)
    piv = bpy.data.objects.get('StudioPivot')
    if piv:
        piv.rotation_euler = (0, 0, a)
        b = bpy.data.objects.get('Backdrop')
        if b:
            b.hide_render = el < -2
        bpy.context.view_layer.update()
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    t = Vector(target)
    look(c, t + d * dist, t)
    if scale:
        c.data.type = 'ORTHO'
        c.data.ortho_scale = scale
    else:
        c.data.type = 'PERSP'
        c.data.lens = lens
    c.data.clip_end = 500
    return c


def cycles(spp=32, denoise=True, transform='AgX', look_='AgX - Base Contrast', exposure=0.):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = spp
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = .03
    sc.cycles.use_denoising = denoise
    sc.cycles.max_bounces = 5
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 3
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.render.use_persistent_data = True
    sc.view_settings.view_transform = transform
    try:
        sc.view_settings.look = look_
    except Exception as e:
        print('look', e)
    sc.view_settings.exposure = exposure


def shot(path, w, h, pct=100):
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, pct
    sc.render.image_settings.file_format = 'PNG'
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
