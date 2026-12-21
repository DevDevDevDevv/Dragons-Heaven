"""fight_prev.py -- <clip[,clip]> <out.png> [frames or t,t,t in seconds] [views az,el;az,el] [w] [h] [post distance]
Quick pictures of a fighting clip in plain colours: one row for each view, one column for each moment. The camera stays where the clip
began, so travel and planted feet can be judged against the stripes on the ground (25 cm apart)."""
import sys, os, time
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, numpy as np
import mkblend as mb, ck
import av_build as AB, av_anim as A, av_fight as F
a = sys.argv[sys.argv.index('--') + 1:]
COL = dict(skin='#D9A98A', mouth='#7A3A34', lid='#B57F68', eye='#F0EBDD', lash='#1E1B22', brow='#22383E', teeth='#EDE6D6', hair='#35555C', hair2='#2C474E', jacket='#93483A', ivory='#CFC4AC', trouser='#A89873', leather='#6B4430',
           glove='#4E3527', suit='#34383C', blue='#5B7085', scarf='#C9B98F', canvas='#8C7F60', steel='#7B776E', bronze='#7A6643', dark='#2B2A29', frame='#5D5A55', visor='#A8702F', amber='#A8702F', red='#87493D', rubber='#232221',
           lens='#3A2219', hose='#3C3835', hosered='#6D3A30', chrome='#A09D95', inner='#6B665C', cream='#B2A68B', green='#6A6F58', strap='#4A3226', belt='#5A3A28',
           wood='#8B6B47', cord='#5E5240')
t0 = time.time()
mb.reset()


def mat(n, c):
    m = bpy.data.materials.new(n)
    m.diffuse_color = (*mb.hexlin(c), 1)
    m.roughness = .5
    return m


def figure(res=1.):
    """the whole figure as one skinned mesh in plain colours"""
    P = AB.parts(res)
    V, Fs, M, Wt, off = [], [], [], {}, 0
    total = sum(len(p.V) for p in P)
    for p in P:
        f, c = ck.tris(p.F)
        Fs.append(p.F[f[:, None], c] + off)
        M += [p.M[i] for i in f]
        V.append(p.V)
        for b, w in p.W.items():
            Wt.setdefault(b, np.zeros(total))[off:off + len(p.V)] += w
        off += len(p.V)
    V, Fs = np.concatenate(V), np.concatenate(Fs)
    me = bpy.data.meshes.new('Fig')
    me.from_pydata(V.tolist(), [], Fs.tolist())
    names = sorted(set(M))
    for n in names:
        me.materials.append(mat(n, COL.get(n, '#B04A90')))
    me.polygons.foreach_set('material_index', [names.index(m) for m in M])
    me.polygons.foreach_set('use_smooth', np.ones(len(Fs), bool))
    ob = bpy.data.objects.new('Fig', me)
    bpy.context.scene.collection.objects.link(ob)
    tot = sum(Wt.values())
    for b, w in Wt.items():
        g = ob.vertex_groups.new(name=b)
        q = np.round(w / np.maximum(tot, 1e-6), 2)
        for val in np.unique(q[q > .01]):
            g.add(np.nonzero(q == val)[0].tolist(), float(val), 'REPLACE')
    return ob


def tool():
    """the salvage hook in plain colours, its grip at its origin"""
    import wp_hook as WH
    P = [p.done() for p in WH.build()]
    V, Fs, M, off = [], [], [], 0
    for p in P:
        f, c = ck.tris(p.F)
        Fs.append(p.F[f[:, None], c] + off)
        M += [p.M[i] for i in f]
        V.append(p.V - (0, 0, WH.GRIP))
        off += len(p.V)
    me = bpy.data.meshes.new('Tool')
    me.from_pydata(np.concatenate(V).tolist(), [], np.concatenate(Fs).tolist())
    names = sorted(set(M))
    for n in names:
        me.materials.append(mat('t_' + n, COL.get(n, '#B04A90')))
    me.polygons.foreach_set('material_index', [names.index(m) for m in M])
    ob = bpy.data.objects.new('Tool', me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def ground(post):
    import bmesh
    bm = bmesh.new()

    def box(lo, hi):
        vs = [bm.verts.new((x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
        for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            bm.faces.new([vs[i] for i in q])
    box((-3, -3, -.02), (3, 3, -.004))
    me = bpy.data.meshes.new('Ground')
    bm.to_mesh(me)
    me.materials.append(mat('sand', '#A79C84'))
    bpy.context.scene.collection.objects.link(bpy.data.objects.new('Ground', me))
    bm = bmesh.new()
    for i in range(-12, 13):
        w = .006 if i else .012
        box((-3, i * .25 - w, -.004), (3, i * .25 + w, .001))
        box((i * .25 - w, -3, -.004), (i * .25 + w, 3, .001))
    if post:
        # someone to hit: a post where the other stands, ringed at belt, chest, chin and crown
        box((-.012, -post - .012, 0), (.012, -post + .012, 1.70))
        for z in (1.00, 1.25, 1.42, 1.70):
            box((-.10, -post - .02, z - .006), (.10, -post + .02, z + .006))
    me = bpy.data.meshes.new('Lines')
    bm.to_mesh(me)
    me.materials.append(mat('line', '#5B5346'))
    bpy.context.scene.collection.objects.link(bpy.data.objects.new('Lines', me))


names = a[0].split(',')
out = a[1]
when = a[2] if len(a) > 2 else '8'
views = [tuple(map(float, v.split(','))) for v in (a[3] if len(a) > 3 else '90,4;-25,8').split(';')]
w, h = (int(a[4]), int(a[5])) if len(a) > 5 else (360, 520)
post = float(a[6]) if len(a) > 6 else 0.
ob = figure()
hook = tool() if any(n.startswith('Hook') for n in a[0].split(',')) else None
rig = AB.armature('Rig')
AB.bind(ob, rig)
ground(post)
print('PREV', round(time.time() - t0, 1), 's built', flush=True)
mb.workbench(cavity=True)
bpy.context.scene.display.shading.show_backface_culling = False
C = F.clips()
rows = []
for n in names:
    c = C[n]
    ts = [float(q) for q in when.split(',')] if ',' in when else list(np.linspace(0, c.T, int(when), endpoint=not c.loop))
    strips = [[] for _ in views]
    for t in ts:
        p = c.pose(t / c.T)
        A.apply(rig, p)
        fwd, right = c.root(t)
        rig.location = (-right, -fwd, 0)
        if hook:
            hook.hide_render = not hasattr(p, 'tool')
            if hasattr(p, 'tool'):
                from mathutils import Matrix
                R_, o_ = p.tool
                m = np.eye(4)
                m[:3, :3], m[:3, 3] = R_, np.asarray(o_) + (-right, -fwd, 0)
                hook.matrix_world = Matrix(m.tolist())
        bpy.context.view_layer.update()
        for i, v in enumerate(views):
            mb.sheet(out + '.f.png', [v], size=(w, h), target=(-right, -fwd - .15, .88), scale=2.3, cols=1)
            strips[i].append(mb.read_img(out + '.f.png'))
    rows += [np.concatenate(s, 1) for s in strips]
    print('PREV', n, 'at', [round(t, 3) for t in ts], 'root', [tuple(np.round(c.root(t), 2)) for t in (0, c.T)], flush=True)
os.remove(out + '.f.png')
mb.write_img(out, np.concatenate(rows[::-1], 0))
print('PREV', round(time.time() - t0, 1), 's', out)
