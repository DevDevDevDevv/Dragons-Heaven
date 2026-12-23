"""garments as Blender objects, and the same rules the game has for what is seen of them (UDHWardrobe::DressFigure)"""
from wr_lib import *
import bmesh, mkblend as mb
last = lambda n: n.split('_')[-1]


def resolve(on, GAR):
    """which regions are drawn: of her own mesh, of every garment, of her bare skin"""
    import wr_wear as W
    G = {}
    for n in on:
        if n == 'first':
            G.update({g: d for g, d in GAR.items() if d.get('bStart')})
        else:
            G[n] = GAR[n]
    cov = {r: {g for g, d in G.items() if r in d.get('covers', [])} for d in G.values() for r in d.get('covers', [])}
    hid = lambda r, g: bool(cov.get(r, set()) - {g})
    seen = lambda r, g: hid(r[:-3], g) and not hid(r, g) if r.endswith('Alt') else not hid(r, g)
    own = {r: g for g, d in GAR.items() for r in d.get('own', [])}
    out = dict(SK={r for r, g in own.items() if g in G and seen(r, g)}, off={r for r in ('Skin', 'Hair', 'Eyes') if hid(r, None)}, on={})
    for g, d in list(G.items()) + [('Skin', dict(mesh='x'))]:
        if not d.get('mesh'):
            continue
        n = os.path.basename(d['mesh']).split('.')[-1].replace('SK_Wear_', '') if g != 'Skin' else 'Skin'
        regs = {p.region for p in W.build(n)}
        k = {r for r in regs if seen(r, g)}
        if k:
            out['on'][n] = k
    return out


def pick(o, slots, name='her'):
    """a copy of her with these material slots only"""
    q = o.copy()
    q.data = o.data.copy()
    q.name = name
    bpy.context.scene.collection.objects.link(q)
    q.hide_viewport = q.hide_render = False
    keep = {i for i, m in enumerate(q.data.materials) if m.name in slots}
    bm = bmesh.new()
    bm.from_mesh(q.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index not in keep], context='FACES')
    bm.to_mesh(q.data)
    bm.free()
    return q


def pressed(o, hat, name='hair', far=False):
    """her hair as it lies under this hat"""
    import wr_wear as W
    r, plane, give = hat
    q = pick(o, ['MI_Avocet_Hair'], name)
    if q.data.shape_keys:
        q.shape_key_clear()
    me = q.data
    V = np.zeros(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', V)
    V = V.reshape(-1, 3).astype(float)
    N = np.zeros(len(me.loops) * 3, np.float32)
    me.corner_normals.foreach_get('vector', N)
    if plane is None:                                                 # a narrow band over the crown
        k = np.exp(-((V[:, 1] - W.HC[1] - .006) / .030) ** 4)
        X = W.press(V, r, lambda x, y: np.full(len(x), W.HC[2] - .05), give)
        V2 = V + (X - V) * k[:, None]
    else:
        V2 = W.press(V, r, plane, give)
    me.vertices.foreach_set('co', V2.astype(np.float32).ravel())
    me.normals_split_custom_set(N.reshape(-1, 3).tolist())
    me.update()
    print('  hair pressed', int((np.linalg.norm(V2 - V, axis=1) > .001).sum()), 'of', len(V))
    return q


def normals(p):
    n = p.normals()
    if hasattr(p, 'seam'):
        q, m = p.seam
        d = np.linalg.norm(p.P0[:, None] - q[None], axis=2)
        i = d.argmin(1)
        k = d.min(1) < 2e-4
        assert k.sum() >= len(q) * .9, (p.name, k.sum(), len(q))
        g = m[i[k]]
        n[k] = g * np.sign((g * n[k]).sum())
    return n


def assemble(P, name, slot, UV=None, UV2=None):
    """one object from parts; slot(p) names the material of a part"""
    V, N, F, T, T2, S, W_, off = [], [], [], [], [], [], {}, 0
    total = sum(len(p.V) for p in P)
    names = list(dict.fromkeys(slot(p) for p in P))
    for p in P:
        f, c = ck.tris(p.F)
        q = p.F[f[:, None], c]
        ok = np.linalg.norm(np.cross(p.V[q[:, 1]] - p.V[q[:, 0]], p.V[q[:, 2]] - p.V[q[:, 0]]), axis=1) > 1e-10
        f, c, q = f[ok], c[ok], q[ok]
        F.append(q + off)
        T.append((UV[p.name] if UV else p.C)[f[:, None], c])
        T2.append(p.C[f[:, None], c])
        S += [names.index(slot(p))] * len(f)
        V.append(p.V), N.append(normals(p))
        for b, w in p.W.items():
            W_.setdefault(b, np.zeros(total))[off:off + len(p.V)] += w
        off += len(p.V)
    V, N, F, T, T2 = map(np.concatenate, (V, N, F, T, T2))
    used = np.unique(F)
    new = np.full(total, -1)
    new[used] = np.arange(len(used))
    me = bpy.data.meshes.new(name)
    me.from_pydata(V[used].tolist(), [], new[F].tolist())
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', T.reshape(-1, 2).astype(np.float32).ravel())
    me.uv_layers.new(name='Metres').data.foreach_set('uv', T2.reshape(-1, 2).astype(np.float32).ravel())
    me.polygons.foreach_set('material_index', S)
    me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    me.normals_split_custom_set(N[F].reshape(-1, 3).tolist())
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    for n in names:
        me.materials.append(material(n))
    set_weights(o, {b: w[used] for b, w in W_.items()})
    return o


def plain(P, name, COL):
    """in flat colours, one material for each dye"""
    o = assemble(P, name, lambda p: 'x')
    me = o.data
    me.materials.clear()
    M = np.concatenate([p.M[ck.tris(p.F)[0]][np.linalg.norm(np.cross(*(lambda q: (p.V[q[:, 1]] - p.V[q[:, 0]], p.V[q[:, 2]] - p.V[q[:, 0]]))(p.F[ck.tris(p.F)[0][:, None], ck.tris(p.F)[1]])), axis=1) > 1e-10] for p in P])
    ms = sorted(set(M))
    for m in ms:
        me.materials.append(material('C_' + m, COL.get(m, '#FF00FF')))
    me.polygons.foreach_set('material_index', [ms.index(m) for m in M])
    return o


def painted(P, g, tint, grade=1.):
    """with its paint, in one of its colours (without the woven patterns: those are made in the game)"""
    import pickle
    UV = pickle.load(open(os.path.join(WORK, g + '.uv'), 'rb'))
    o = assemble(P, g, lambda p: 'x', UV)
    T_ = os.path.join(WEAR, 'Textures', 'T_Wear_%s_%s.png')
    A, B = (mb.read_img(T_ % (g, k))[..., :3] for k in 'AB')
    c = A.copy()
    if tint:
        for i, k in enumerate(('colour', 'second', 'trim')):
            h = tint[k].lstrip('#')
            c += B[..., i:i + 1] * 1.8 * np.array([int(h[j:j + 2], 16) / 255 for j in (0, 2, 4)], np.float32)
    h, w = c.shape[:2]
    im = bpy.data.images.new('T_' + g, w, h, alpha=False)
    im.pixels.foreach_set(np.concatenate([np.clip(c * grade, 0, 1), np.ones((h, w, 1))], 2).astype(np.float32).ravel())
    im.update()
    m = bpy.data.materials.new('P_' + g)
    m.use_nodes = True
    n = m.node_tree.nodes.new('ShaderNodeTexImage')
    n.image = im
    m.node_tree.nodes.active = n
    m.node_tree.links.new(n.outputs[0], next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED').inputs['Base Color'])
    o.data.materials.clear()
    o.data.materials.append(m)
    o.data.polygons.foreach_set('material_index', np.zeros(len(o.data.polygons), np.int32))
    return o
