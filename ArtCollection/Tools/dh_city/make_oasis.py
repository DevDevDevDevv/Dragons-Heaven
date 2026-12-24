"""make_oasis.py -- meshes [a,b]      writes the oases and Content/DragonsHeaven/Data/oases.json
   make_oasis.py -- map [out.png]      paints the wide sheet of the map again, with the oases on it
   make_oasis.py -- look <out.png> <a> [high]      a picture from the shore, or from above, with the land round it"""
import json
import os
import sys
W = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, W)
import bpy
import mathutils
from citykit import *
import cityoasis as O

a = sys.argv[sys.argv.index('--') + 1:]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)


def make(n, export):
    k = Kit(sum(map(ord, 'oasis' + n)) + 3)
    g = Kit(1)
    g.zones, g.quiet = (), 1
    O.oasis(k, n, g)
    ob, info = k.build('SM_DH_C_oasis_' + n, export)
    og, ig = g.build('SM_DH_C_oasis_' + n + '_green', export)
    if not export:                                                           # seen from both sides, as M_DH_Wild is
        m = bpy.data.materials.new('green')
        b, vc = next(q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED'), m.node_tree.nodes.new('ShaderNodeVertexColor')
        vc.layer_name = 'Col'
        m.node_tree.links.new(vc.outputs[0], b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = 1
        og.data.materials[0] = m
    print('green', ig['tris'], 'tris', flush=True)
    return k, ob, info


if a[0] == 'meshes':
    path = os.path.join(ROOT, 'Content', 'DragonsHeaven', 'Data', 'oases.json')
    old = {q['id']: q for q in json.load(open(path, encoding='utf-8'))['oases']} if os.path.exists(path) else {}
    for n in (a[1].split(',') if len(a) > 1 else O.SITES):
        k, ob, info = make(n, True)
        s = O.SITES[n]
        w = np.argwhere(k.land.wet) * 2.0
        old['Oasis' + n.upper()] = dict(id='Oasis' + n.upper(), name=s['name'], mesh='/Game/DragonsHeaven/World/Oases/SM_DH_C_oasis_%s.SM_DH_C_oasis_%s' % (n, n),
                                        at=dict(x=s['at'][0] * 100, y=s['at'][1] * 100, z=round(s['level'] * 100, 1)), radius=round(float(np.ptp(w, 0).max()) * 50 + 900),
                                        stand=dict(x=round(k.report['stands'][0] * 100), y=round(k.report['stands'][1] * 100)))
        print('oasis', n, info['tris'], 'tris', info['col'], 'blocks', k.report, flush=True)
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
    json.dump(dict(oases=[old[q] for q in sorted(old)]), open(path, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
elif a[0] == 'map':                                                         # only the wide sheet, without laying out the city again
    src = open(os.path.join(W, 'plan.py'), encoding='utf-8').read()
    own = dict(__file__=os.path.join(W, 'plan.py'), __name__='plan')
    exec(src[:src.index('# ---------------------------------------------------------------- squares')], own)
    own['RAW'] = np.memmap(os.path.join(own['ENV'], 'World', 'DH_World_Height.r16'), '<u2', 'r', shape=(4065, 4065))
    exec(open(os.path.join(W, 'plan_map.py'), encoding='utf-8').read(), own)
    own['world_map'](a[1] if len(a) > 1 else os.path.join(own['ENV'], 'City', 'Textures', 'T_DH_MapWorld.png'))
    print('oasis map done')
else:
    n = a[2]
    k, ob, info = make(n, False)
    L = k.land
    print('oasis', n, info['tris'], 'tris', info['col'], 'blocks', k.report, flush=True)
    m, R = bpy.data.meshes.new('land'), L.R
    P = [(L.o[0] + 2 * j, -(L.o[1] + 2 * i), L.z[i, j]) for i in range(R + 1) for j in range(R + 1)]
    m.from_pydata(P, [], [(i * (R + 1) + j, (i + 1) * (R + 1) + j, (i + 1) * (R + 1) + j + 1, i * (R + 1) + j + 1) for i in range(R) for j in range(R)])
    g = bpy.data.objects.new('land', m)
    bpy.context.scene.collection.objects.link(g)
    gm = bpy.data.materials.new('g')
    b = next(q for q in gm.node_tree.nodes if q.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value, b.inputs['Roughness'].default_value = (.72, .50, .25, 1), 1
    m.materials.append(gm)
    s = bpy.data.lights.new('s', 'SUN')
    s.energy, s.angle = 4.2, .01
    so = bpy.data.objects.new('s', s)
    so.rotation_euler = (.75, .35, .6)
    bpy.context.scene.collection.objects.link(so)
    sys.argv = sys.argv[:sys.argv.index('--') + 1] + ['none']
    import importlib.util
    src = open(os.path.join(W, 'make_homes.py'), encoding='utf-8').read()
    src = src[src.index('def scene('):src.index("if a[0] == 'furniture'")]
    exec(src)
    x, y, yaw, _, _ = k.stands
    if len(a) > 3:
        eye, look, lens = (x * .2 + 34, -(y * .2 + 62), 48), (0, 0, 0), 26
    else:                                                                    # across the water, at the height of a person
        d = V(-x, -y, 0) / math.hypot(x, y)
        t = 6.0
        while L.far(d[0] * t, d[1] * t) < 5 and t < 66:
            t += 1
        e = d * t
        eye, look, lens = (e[0], -e[1], L.h(e[0], e[1]) + 1.75), (x * .7, -y * .7, 2.2), 24
    scene(a[1], eye, look, lens, [], .9)
