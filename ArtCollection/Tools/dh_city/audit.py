"""audit.py -- name,name,... [folder]    looks for faults in the houses: windows without a wall, openings into the inside of the walls.
   With a folder it also takes two pictures of each, from the street and from behind."""
import sys, os, warnings
warnings.filterwarnings('ignore')
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, mathutils
from mathutils.bvhtree import BVHTree
from citykit import *
import cityhouses as H, cityprops as P, citygate as T

a = sys.argv[sys.argv.index('--') + 1:]
ALL = {**H.CATALOG, **P.PROPS, **T.GATE}
OPEN = {round(KIND[q] * 10) for q in ('cloth', 'sign', 'glass', 'water', 'leaf')}


def look(n):
    q = ALL[n]
    k = Kit(sum(map(ord, n)))
    q['fn'](k, q['var'])
    ob, info = k.build('A_' + n, False)
    me = ob.data
    V_ = [v.co[:] for v in me.vertices]
    F_ = [tuple(p.vertices) for p in me.polygons]
    kind = [round(c[3] * 10) for c in k.c]
    rgb = [c[:3] for c in k.c]
    tree = BVHTree.FromPolygons(V_, F_)
    N = [p.normal.copy() for p in me.polygons]
    lo, hi = np.array(info['lo']), np.array(info['hi'])
    c, R = (lo + hi) / 2 * [1, -1, 1], np.linalg.norm(hi - lo) / 2
    rng = np.random.default_rng(3)
    bad = {}
    total = 26000
    for i in range(total):                                                   # somebody looks at the house from anywhere above the ground
        t, h = rng.uniform(0, TAU), rng.uniform(-.02, .75)
        eye = mathutils.Vector((c[0] + math.cos(t) * R * 1.4, c[1] + math.sin(t) * R * 1.4, max(1.0, c[2] + h * R * 1.4)))
        aim = mathutils.Vector((rng.uniform(lo[0], hi[0]), -rng.uniform(lo[1], hi[1]), rng.uniform(max(lo[2], .3), hi[2])))
        d = (aim - eye).normalized()
        o = eye
        for _ in range(4):
            hit, _, f, dist = tree.ray_cast(o, d, R * 5)
            if hit is None:
                break
            if N[f].dot(d) > .02:
                if kind[f] not in OPEN:                                      # the inside of something that should be closed
                    key = (tuple(int(v // 2 * 2) for v in hit), '%02X%02X%02X' % tuple(int(255 * v) for v in rgb[f]))
                    bad[key] = bad.get(key, 0) + 1
                    break
                o = hit + d * .004                                           # the back of a picture is not drawn: look on
                continue
            break
    blind, pierced = 0, []
    for i, p in enumerate(me.polygons):
        if kind[i] == 4:
            Q = [me.vertices[v].co for v in p.vertices]                          # the wall must not come through anywhere, not only not in the middle
            for w in range(len(Q)):
                for a_, b_ in ((.03, 0), (.03, .5), (.2, .5), (.5, .5)):
                    e = Q[w].lerp(Q[(w + 1) % len(Q)], b_).lerp(p.center, a_ if a_ > .1 else .06) + p.normal * .003
                    hit, _, f, dist = tree.ray_cast(e, p.normal, .5)
                    if hit is not None and dist < .3 and kind[f] == 10 and rgb[f] == rgb[f]:
                        pierced.append(i)
                        break
            q = p.center + p.normal * .02
            hit, _, f, dist = tree.ray_cast(q, p.normal, .45)
            blind += hit is not None and dist < .25 and kind[f] not in (4,)
    worst = sorted(bad.items(), key=lambda q: -q[1])[:6]
    print('%-16s tris %6d  moved %3d  left out %3d  blind %d  pierced %s  open %d  %s' % (n, info['tris'], info['moved'], info['gone'], blind, '%d %s' % (len(set(pierced)), [tuple(round(v, 1) for v in me.polygons[j].center) for j in sorted(set(pierced))][:4]), sum(bad.values()), ['%s %s x%d' % (q[0][0], q[0][1], q[1]) for q in worst]), k.gone[:5] if k.gone else '', flush=True)
    return ob, info


def picture(ob, info, path, back):
    sc = bpy.context.scene
    c = bpy.data.cameras.new('c')
    co = bpy.data.objects.new('c', c)
    sc.collection.objects.link(co)
    sc.camera = co
    c.lens, c.clip_end = 30, 2000
    lo, hi = info['lo'], info['hi']
    r = max(hi[0] - lo[0], (hi[2]) * 1.5, 12)
    s = -1 if back else 1
    m = mathutils.Vector((0, 0, hi[2] * .42))
    co.location = m + mathutils.Vector((.42 * r * s, 1.0 * r * s + 4 * s, r * .16))
    co.rotation_euler = (m - co.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(co)


for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
if len(a) > 1:
    m = bpy.data.materials.new('M_DH_City')
    m.use_nodes = True
    nt = m.node_tree
    bs = next(q for q in nt.nodes if q.type == 'BSDF_PRINCIPLED')
    vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
    nt.links.new(vc.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 1
    g = nt.nodes.new('ShaderNodeNewGeometry'); mx = nt.nodes.new('ShaderNodeMixShader'); em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (1, 0, 1, 1)
    out = next(q for q in nt.nodes if q.type == 'OUTPUT_MATERIAL')           # what is seen from behind shines in pink
    nt.links.new(g.outputs['Backfacing'], mx.inputs[0]); nt.links.new(bs.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
    sc = bpy.context.scene
    bpy.ops.mesh.primitive_plane_add(size=900)
    gm = bpy.data.materials.new('g'); gm.use_nodes = True
    next(q for q in gm.node_tree.nodes if q.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.75, .58, .3, 1); bpy.context.object.data.materials.append(gm)
    for e, r in ((3.6, (.8, .25, .5)), (1.4, (.9, -.2, 3.4))):
        s = bpy.data.lights.new('s', 'SUN'); s.energy = e; so = bpy.data.objects.new('s', s); sc.collection.objects.link(so); so.rotation_euler = r
    wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (.45, .6, .8, 1)
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 10; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 2
    sc.render.resolution_x, sc.render.resolution_y = 760, 520
    sc.view_settings.view_transform = 'Standard'
for n in a[0].split(','):
    ob, info = look(n)
    if len(a) > 1:
        picture(ob, info, os.path.join(a[1], n + '_1.png'), False), picture(ob, info, os.path.join(a[1], n + '_2.png'), True)
    bpy.data.objects.remove(ob)
