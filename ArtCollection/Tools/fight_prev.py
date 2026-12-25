"""fight_prev.py -- <clip[,clip]> <out.png> [frames or t,t,t in seconds] [views az,el;az,el] [w] [h] [post distance] [scale,x,y,z]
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
           wood='#8B6B47', cord='#5E5240', brass='#B08A3E', walnut='#6A4128', bore='#151515', card='#A8402F', wad='#C9BFA5')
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


def tool(P, name, shift):
    """a weapon in plain colours, its grip at its origin"""
    V, Fs, M, off = [], [], [], 0
    for p in P:
        f, c = ck.tris(p.F)
        Fs.append(p.F[f[:, None], c] + off)
        M += [p.M[i] for i in f]
        V.append(p.V - shift)
        off += len(p.V)
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.concatenate(V).tolist(), [], np.concatenate(Fs).tolist())
    names = sorted(set(M))
    for n in names:
        me.materials.append(mat('t_' + n, COL.get(n, '#B04A90')))
    me.polygons.foreach_set('material_index', [names.index(m) for m in M])
    ob = bpy.data.objects.new(name, me)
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
# a closer look: scale, and where the picture is centred (to her left, back, up)
SCALE, TX, TY, TZ = (float(q) for q in a[7].split(',')) if len(a) > 7 else (2.3, 0., 0., .88)
ob = figure()
hook = barrel = None
if any(n.startswith('Hook') for n in names):
    import wp_hook as WH
    hook = tool([p.done() for p in WH.build()], 'Tool', (0, 0, WH.GRIP))
elif any(n.startswith(('Long', 'Bomb')) for n in names) or os.environ.get('GUN'):
    # one of the gunsmith's, all in one piece: GUN=sweeper, longreach, levy, courier, marshal, dromedary, handbomb, ramcharge
    import importlib
    gun_ = importlib.import_module('wp_' + (os.environ.get('GUN') or ('handbomb' if names[0].startswith('Bomb') else 'sweeper'))).build()
    hook = tool([p for p in gun_ if getattr(p, 'piece', '') != 'shell'], 'Tool', 0.)
elif any(n.startswith('Pistol') for n in names):
    import wp_pistol as WG
    P = WG.build()
    hook = tool([p for p in P if p.piece == 'frame'], 'Tool', 0.)
    barrel = tool([p for p in P if p.piece == 'barrel'], 'Barrel', 0.)
import av_guns
SEATS = dict(back=(F.BSEAT, 'spine_03'), holster=(F.PSEAT, 'holster'), long=(av_guns.LSEAT, 'spine_03'), bomb=(av_guns.BSEAT, 'pelvis'))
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
            from mathutils import Matrix
            # a weapon that is being drawn or put away is in its place on the body until the hand has it, or once the hand has let go
            there = hasattr(p, 'tool')
            if 'seat' in c.meta and (t < c.marks['take']) == bool(c.meta['draws']):
                p.tool, there = F.seated(p, *SEATS[c.meta['seat']]), True
            hook.hide_render = not there
            if barrel:
                barrel.hide_render = not there
            if there:
                R_, o_ = p.tool
                m = np.eye(4)
                m[:3, :3], m[:3, 3] = R_, np.asarray(o_) + (-right, -fwd, 0)
                hook.matrix_world = Matrix(m.tolist())
                if barrel:
                    mk = c.marks
                    drop = (F.sm(mk['open0'], mk['open1'], t) - F.sm(mk['close0'], mk['close1'], t)) * WG.OPEN if 'open0' in mk else 0.
                    hm = np.eye(4)
                    hm[:3, :3] = WG.RT.T @ A.Y(drop) @ WG.RT
                    hm[:3, 3] = WG.hand(WG.HINGE) - hm[:3, :3] @ WG.hand(WG.HINGE)
                    barrel.matrix_world = Matrix((m @ hm).tolist())
        bpy.context.view_layer.update()
        for i, v in enumerate(views):
            mb.sheet(out + '.f.png', [v], size=(w, h), target=(-right + TX, -fwd - .15 + TY, TZ), scale=SCALE, cols=1)
            strips[i].append(mb.read_img(out + '.f.png'))
    rows += [np.concatenate(s, 1) for s in strips]
    if when == '1' and len(rows) > len(views):                           # single moments of several clips: side by side, a row for each view
        rows = [np.concatenate([rows[i], rows[-len(views) + i]], 1) for i in range(len(views))]
    print('PREV', n, 'at', [round(t, 3) for t in ts], 'root', [tuple(np.round(c.root(t), 2)) for t in (0, c.T)], flush=True)
os.remove(out + '.f.png')
mb.write_img(out, np.concatenate(rows[::-1], 0))
print('PREV', round(time.time() - t0, 1), 's', out)
