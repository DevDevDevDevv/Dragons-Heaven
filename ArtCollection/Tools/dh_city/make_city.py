"""make_city.py -- meshes [name,name]   writes the FBX files and catalog.json
   make_city.py -- sheet <out.png> name,name,...   a picture of some of them, side by side"""
import sys, os, json, time
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy
from citykit import *
import cityhouses as H, cityprops as P, citygate as T, citytram as R, citynew as N, cityclothes as D, cityjoiner as J, cityarms as A, citycamp as C, cityflora as F, cityhangar as G

a = sys.argv[sys.argv.index('--') + 1:]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
ALL = {**H.CATALOG, **P.PROPS, **T.GATE, **R.TRAM, **N.CATALOG, **D.CATALOG, **J.CATALOG, **A.CATALOG, **C.CAMP, **F.FLORA}
STAGE = {'hangar' + n: q for n, q in G.CATALOG.items()}                        # not part of the city: made only when it is named, and in no catalogue
CAT = os.path.join(os.path.dirname(EXP), 'catalog.json')


def make(n, export):
    q = ALL.get(n) or STAGE[n]
    k = Kit(sum(map(ord, n)))
    q['fn'](k, q['var'])
    ob, info = k.build('SM_DH_C_' + n, export)
    for x in ('w', 'd', 'kinds', 'far'):
        if x in q:
            info[x] = q[x]
    return ob, info


if a[0] == 'meshes':
    cat = {}
    t0 = time.time()
    for n in (a[1].split(',') if len(a) > 1 else ALL):
        ob, cat[n] = make(n, True)
        print(n, cat[n]['tris'], 'tris', cat[n]['col'], 'blocks', cat[n]['lo'], cat[n]['hi'], round(time.time() - t0), flush=True)
        bpy.data.objects.remove(ob)
        json.dump(cat[n], open(os.path.join(EXP, n + '.json'), 'w'))
elif a[0] == 'audit':                                                       # what could be walked through
    for n in (a[1].split(',') if len(a) > 1 else ALL):
        k = Kit(sum(map(ord, n)))
        ALL[n]['fn'](k, ALL[n]['var'])
        k.settle()
        c0, (b, _) = len(k.col), k.audit()
        if k.zones:
            k.close_gaps()
        e, where = k.audit()
        print('AUDIT %-16s blocks %3d to %3d   open before %6.2f m2   now %5.2f m2  %s' % (n, c0, len(k.col), b, e, where if e > .4 else ''), flush=True)
elif a[0] == 'list':
    print('NAMES ' + ','.join(ALL))
elif a[0] == 'catalog':
    cat = {n: json.load(open(os.path.join(EXP, n + '.json'))) for n in ALL}
    json.dump(cat, open(CAT, 'w'), indent=1)
    print('total', len(cat), 'meshes', sum(c['tris'] for c in cat.values()), 'triangles')
else:
    x = 0
    m = bpy.data.materials.new('M_DH_City')
    
    nt = m.node_tree
    bs = next(q for q in nt.nodes if q.type == 'BSDF_PRINCIPLED')
    vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
    nt.links.new(vc.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 1
    top = 0
    for n in a[2].split(','):
        ob, i = make(n, False)
        w = i['hi'][0] - i['lo'][0]
        ob.location = (x - i['lo'][0], 0, 0)
        x += w + 1.5
        top = max(top, i['hi'][2])
        print(n, i['tris'], i['col'], i['lo'], i['hi'], flush=True)
    sc = bpy.context.scene
    import mathutils
    bpy.ops.mesh.primitive_plane_add(size=600, location=(x / 2, 0, 0)); g = bpy.context.object
    gm = bpy.data.materials.new('g'); g; next(q for q in gm.node_tree.nodes if q.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.75, .58, .3, 1); g.data.materials.append(gm)
    s = bpy.data.lights.new('s', 'SUN'); s.energy = 4; so = bpy.data.objects.new('s', s); sc.collection.objects.link(so); so.rotation_euler = (.8, .25, .5)
    wd = bpy.data.worlds.new('w'); sc.world = wd;  wd.node_tree.nodes['Background'].inputs[0].default_value = (.45, .6, .8, 1)
    c = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', c); sc.collection.objects.link(co); sc.camera = co
    c.type = 'ORTHO'; c.ortho_scale = max(x + 1, (top * 1.1 + 8) * 1.78); c.clip_end = 2000
    d = mathutils.Vector((-.38, -1, .42)).normalized()
    co.location = mathutils.Vector((x / 2, 0, top * .42)) - (-d) * 400 if False else mathutils.Vector((x / 2, 0, top * .42)) + mathutils.Vector((.45, 1, .30)).normalized() * 400
    if len(a) > 3:                                                           # look <x,y,z,x,y,z,lens>: from there to there
        q = [float(v) for v in a[3].split(',')]
        c.type, c.lens = 'PERSP', q[6]
        for o in sc.objects:
            o.location = (0, 0, 0) if o.name.startswith('SM_DH_C_') else o.location
        s.energy = 2.2
        wd.node_tree.nodes['Background'].inputs[1].default_value = .55
        for x, y, z, r, i_ in i['lights']:                                  # the lamps of its rooms
            pl = bpy.data.lights.new('l', 'POINT'); pl.energy, pl.color, pl.shadow_soft_size = i_ * 2.6, (1, .78, .5), .5
            po = bpy.data.objects.new('l', pl); po.location = (x, -y, z); sc.collection.objects.link(po)
        co.location = q[:3]
        co.rotation_euler = (mathutils.Vector(q[3:6]) - co.location).to_track_quat('-Z', 'Y').to_euler()
    else:
     co.rotation_euler = (mathutils.Vector((x / 2, 0, top * .42)) - co.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 12; sc.cycles.use_denoising = False
    sc.render.resolution_x, sc.render.resolution_y = 1500, 844
    sc.render.filepath = a[1]
    sc.view_settings.view_transform = 'Standard'
    bpy.ops.render.render(write_still=True)
    print('picture', a[1])
