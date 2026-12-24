"""make_homes.py -- furniture [Id,Id]     writes the meshes of the furniture and Content/DragonsHeaven/Data/furniture.json
   make_homes.py -- homes [name,name]      writes the hollow houses, their door, and homes.json (cityhomes.py)
   make_homes.py -- sheet <out.png> Id,Id,...     a picture of some pieces on a floor
   make_homes.py -- room <out.png> <shell> x,y,z,x,y,z,lens     a look into a home as it is furnished at first"""
import json
import os
import sys
W = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, W)
import bpy
import mathutils
from citykit import *
import furniture as F

a = sys.argv[sys.argv.index('--') + 1:]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
DATA = os.path.join(ROOT, 'Content', 'DragonsHeaven', 'Data')
MESH = '/Game/DragonsHeaven/City/Homes/%s.%s'


def low(s):
    return 'fur_' + ''.join('_' + c.lower() if c.isupper() else c for c in s[3:]).lstrip('_')


def r1(v):
    return [round(float(q) * 100, 1) for q in v]


def vec(v):
    return dict(zip('xyz', v))


def make(i, export):
    q = F.PIECES[i]
    k = Kit(sum(map(ord, i)))
    k.zones = ()
    with F.inside(k):
        q['fn'](k)
    ob, info = k.build('SM_DH_C_' + low(i), export)
    return ob, info


def record(i, info):
    q = F.PIECES[i]
    lo, hi = info['lo'], info['hi']
    lo, hi = [lo[0], -hi[1], lo[2]], [hi[0], -lo[1], hi[2]]                  # they are measured in Blender, where y runs the other way
    d = dict(id=i, name=q['name'], text=q['text'], category=q['kind'], mesh=MESH % (('SM_DH_C_' + low(i),) * 2), size=vec(r1([hi[e] - lo[e] for e in range(3)])), middle=vec(r1([(hi[e] + lo[e]) / 2 for e in range(3)])),
             surface=q['on'], price=q['price'])
    for n, v in (('front', q['front']), ('top', q['top'])):
        if v:
            d[n] = v
    if q['start']:
        d['bStart'] = True
    if q['use'] != 'None':
        d['use'] = q['use']
    if info.get('seats'):
        d['seats'] = [dict(at=vec(r1(s[:3])), yaw=round(s[3] - 90, 1), height=round(s[4] * 100, 1), kind=('Sit', 'Stool', 'Lie')[s[5]]) for s in info['seats']]
    if q['lamp']:
        x, y, z, reach, force = q['lamp']
        d['lamp'] = dict(at=vec(r1((x, y, z))), reach=reach * 100, strength=force)
    return d


def scene(out, eye, look, lens, lights, day=.5):
    sc = bpy.context.scene
    m = bpy.data.materials.get('M_DH_City')
    nt = m.node_tree
    bs = next(q for q in nt.nodes if q.type == 'BSDF_PRINCIPLED')
    if not any(q.type == 'VERTEX_COLOR' for q in nt.nodes):
        vc = nt.nodes.new('ShaderNodeVertexColor')
        vc.layer_name = 'Col'
        nt.links.new(vc.outputs[0], bs.inputs['Base Color'])
        # as in the game: a face is not there when it is seen from behind
        mix, see, geo = nt.nodes.new('ShaderNodeMixShader'), nt.nodes.new('ShaderNodeBsdfTransparent'), nt.nodes.new('ShaderNodeNewGeometry')
        end = next(q for q in nt.nodes if q.type == 'OUTPUT_MATERIAL')
        nt.links.new(geo.outputs['Backfacing'], mix.inputs[0]), nt.links.new(bs.outputs[0], mix.inputs[1]), nt.links.new(see.outputs[0], mix.inputs[2]), nt.links.new(mix.outputs[0], end.inputs[0])
        bs.inputs['Roughness'].default_value = 1
    wd = bpy.data.worlds.new('w')
    sc.world = wd
    bg = next(q for q in wd.node_tree.nodes if q.type == 'BACKGROUND')
    bg.inputs[0].default_value, bg.inputs[1].default_value = (.75, .80, .9, 1), day
    for x, y, z, reach, force in lights:
        l = bpy.data.lights.new('l', 'POINT')
        l.energy, l.color, l.shadow_soft_size = force * 1.6, (1, .82, .58), .25
        o = bpy.data.objects.new('l', l)
        o.location = (x, -y, z)
        sc.collection.objects.link(o)
    c = bpy.data.cameras.new('c')
    c.lens, c.clip_end = lens, 500
    co = bpy.data.objects.new('c', c)
    sc.collection.objects.link(co)
    sc.camera = co
    co.location = eye
    co.rotation_euler = (mathutils.Vector(look) - mathutils.Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.engine = 'CYCLES'
    sc.cycles.samples, sc.cycles.use_denoising = 40, False
    sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    sc.view_settings.view_transform = 'Standard'
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print('picture', out, flush=True)


if a[0] == 'furniture':
    path = os.path.join(EXP, 'furniture_info.json')
    info = json.load(open(path)) if os.path.exists(path) else {}
    for i in (a[1].split(',') if len(a) > 1 else F.PIECES):
        ob, q = make(i, True)
        info[i] = record(i, q)
        print(i, q['tris'], 'tris', q['col'], 'blocks', info[i]['size'], len(q.get('seats', [])), flush=True)
        bpy.data.objects.remove(ob)
    json.dump(info, open(path, 'w'), indent=1)
    json.dump(dict(pieces=[info[i] for i in F.PIECES if i in info]), open(os.path.join(DATA, 'furniture.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
    print('furniture.json', len(info))
elif a[0] == 'sheet':
    ids = list(F.PIECES) if a[2] == 'all' else [i for i in F.PIECES if F.PIECES[i]['kind'] in a[2].split(',') or i in a[2].split(',')]
    x, y, deep, L, wide = 0, 0, 0, [], 0
    for i in ids:
        ob, q = make(i, False)
        w, d = q['hi'][0] - q['lo'][0], q['hi'][1] - q['lo'][1]
        if x + w > 9.5:
            x, y, deep = 0, y + deep + .9, 0
        z = dict(Wall=1.5, Ceiling=2.4).get(F.PIECES[i]['on'], 0)
        ob.location = (x - q['lo'][0], (y + q['hi'][1]), z)                      # seen from its front: Blender's +y is the kit's -y
        ob.location.y = -(y - 0) - q['lo'][1] * -1 if False else y * -1 + q['lo'][1]
        ob.rotation_euler = (0, 0, 0)
        x, deep, wide = x + w + .45, max(deep, d), max(wide, x + w)
    bpy.ops.mesh.primitive_plane_add(size=60, location=(5, -3, -.002))
    gm = bpy.data.materials.new('g')
    next(q for q in gm.node_tree.nodes if q.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.30, .21, .13, 1)
    bpy.context.object.data.materials.append(gm)
    s = bpy.data.lights.new('s', 'SUN')
    s.energy = 2.6
    so = bpy.data.objects.new('s', s)
    so.rotation_euler = (-.7, .35, 0)
    bpy.context.scene.collection.objects.link(so)
    scene(a[1], (wide / 2, 7.5, 5.4), (wide / 2, -y * .5 - .4, .5), 34, [], .7)
else:
    import cityhomes as H
    H.run(a, globals())
