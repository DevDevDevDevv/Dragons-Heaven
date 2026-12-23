"""wr_split.py -- look <out.png>    her present clothes in one colour for each piece, and what is left when some come off
   wr_split.py -- pack             writes SK_Avocet_LOD0..2.fbx again, with a material slot for each piece that can come off
Every triangle of the finished model is given back to the part of the build scripts it came from. Looks do not change: the slots share the same two
paintings. The heads of the sleeves, open under the mantle, are drawn down onto the jacket, so that it can be worn without the mantle."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wr_lib import *
import av_build as AB, av_body as B, cv_wear as CW

REGION = dict(goggles='Goggles', radio='Goggles', jacket='Jacket', hem='Jacket', toggles='Toggle', armband='Armband', sleeve='Sleeve', upperarm='Upperarm', mantle='Mantle', pauldron='Mantle', brooch='Mantle',
              palm='Glove', index='Glove', middle='Glove', ring='Glove', pinky='Glove', thumb='Glove', gauntlet='Gauntlet', bracer='Gauntlet', leg='Legs', hips='Legs', knee='Knee',
              boot='Boot', sole='Boot', toecap='Boot', instep='Boot', greave='Boot', scarf='Scarf', belt='Belt', buckle='Belt', buckles='Belt', pouch='Belt', tail='Tails', tabard='Tails',
              strap='Chest', chest='Chest', holster='Holster', hanger='Holster', thigh='Holster', scarftail='ScarfTail', cuffalt='CuffAlt')


def region(n):
    return 'ScarfTail' if n == 'scarf_tail' else REGION.get(n.split('_')[0])


def lower_legs(P):
    """the legs of the trousers below the knee are a piece of their own: over other shoes they hang differently (wr_wear.RunnerCuffs)"""
    import wr_wear
    out = []
    for p in P:
        if p.name in ('leg', 'leg_r'):
            us = np.unique(p.U[..., 0])
            k = p.U[..., 0].min(1) > us[np.argmin(np.abs(us - wr_wear.UJ))] - 1e-6
            assert (np.diff(k.astype(int)) != 0).sum() == 1 and k[-1]                 # the faces run from the hip down
            q = ck.Part('cuffalt' + p.name[3:], p.group, p.mat, p.atlas, p.dens)
            q.V, q.F, q.C, q.U, q.K, q.M, q.nv, q.nc, q.W = p.V, p.F[k], p.C[k], p.U[k], p.K[k], p.M[k], p.nv, p.nc, p.W
            p.F, p.C, p.U, p.K, p.M = p.F[~k], p.C[~k], p.U[~k], p.K[~k], p.M[~k]
            out += [p, q]
        elif p.name in ('sleeve', 'sleeve_r'):                                        # and the upper arm, which a poncho hides
            us = np.unique(p.U[..., 0])
            k = p.U[..., 0].max(1) < us[np.argmin(np.abs(us - wr_wear.UA))] + 1e-6
            assert (np.diff(k.astype(int)) != 0).sum() == 1 and k[0]
            q = ck.Part('upperarm' + p.name[6:], p.group, p.mat, p.atlas, p.dens)
            q.V, q.F, q.C, q.U, q.K, q.M, q.nv, q.nc, q.W = p.V, p.F[k], p.C[k], p.U[k], p.K[k], p.M[k], p.nv, p.nc, p.W
            p.F, p.C, p.U, p.K, p.M = p.F[~k], p.C[~k], p.U[~k], p.K[~k], p.M[~k]
            out += [q, p]
        else:
            out.append(p)
    return out


def label(obs):
    """part name of every triangle of the three meshes"""
    P = lower_legs(AB.parts())
    C, N, who = [], [], []
    for k, p in enumerate(P):
        f, c = ck.tris(p.F)
        v = grow(p.V)[p.F[f[:, None], c]]
        C.append(v.mean(1))
        N.append(ck.unit(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])))
        who.append(np.full(len(f), k))
    C, N, who = np.concatenate(C), np.concatenate(N), np.concatenate(who)
    slot = np.array([AB.SLOTS.index(AB.slot(p)) for p in P])[who]
    out = []
    V0 = None
    for i, o in enumerate(obs):
        V, F, _, _, S = arrays(o)
        v = V[F]
        c, n = v.mean(1), ck.unit(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]))
        lab = np.full(len(F), -1)
        for s in range(5):
            q = np.nonzero(S == s)[0]
            if s < 3 or not len(q):
                continue
            if i == 0:
                src = np.nonzero(slot == s)[0]
                # nearest triangle that also looks the same way
                a, d = near(np.concatenate([c[q], n[q] * .02], 1)[:, :3], C[src])
                w = who[src][a]
                print('LOD0', AB.SLOTS[s], 'farthest %.2f mm, exact %d of %d' % (d.max() * 1000, (d < 5e-5).sum(), len(q)))
            else:
                src = np.nonzero(V0[1] == s)[0]
                a, d = near(c[q], V0[0][src])
                w = V0[2][src][a]
                print('LOD%d' % i, AB.SLOTS[s], 'farthest %.2f mm' % (d.max() * 1000))
            lab[q] = w
        if i == 0:
            # the pieces still stand in the order they were made in, only the holster was cut anew (av_unholster.py)
            for s in (3, 4):
                w = np.concatenate([np.full(808 if p.name == 'holster' else len(ck.tris(p.F)[0]), k) for k, p in enumerate(P) if AB.SLOTS.index(AB.slot(p)) == s])
                q = np.nonzero(S == s)[0]
                assert len(w) == len(q), (len(w), len(q))
                print('  told apart by nearness: %d of %d agree' % ((lab[q] == w).sum(), len(q)))
                lab[q] = w
            V0 = (c, S, lab)
        out.append(lab)
    return P, out


def sewn(P):
    """where the points of the sleeves go, and what moves them there: only the first quarter of the sleeve changes"""
    B.SURF['top'] = B.SURF['jacket']
    p = [q for q in P if q.name == 'sleeve'][0]
    a, w0 = p.V.copy(), {k: v.copy() for k, v in p.W.items()}
    q = B.sleeve(1)
    q.done()
    assert np.abs(q.V - a).max() < 1e-9
    CW.sew(q)
    m = np.array([-1, 1, 1])
    fl = lambda b: b[:-1] + dict(l='r', r='l')[b[-1]] if b[-2:] in ('_l', '_r') else b
    A, Z = grow(a), grow(q.V)
    return [(A, Z, q.W), (A * m, Z * m, {fl(b): w for b, w in q.W.items()})]


def dress(o, P, lab, S2):
    """new slots, and the sewn sleeves"""
    me = o.data
    V, F, N, U, S = arrays(o)
    names, R = ['MI_Avocet_' + s for s in AB.SLOTS[:3]], np.array([region(p.name) or '?' for p in P])
    mi = S.copy()
    for s in (3, 4):
        for r in dict.fromkeys(REGION.values()):
            k = (S == s) & (lab >= 0) & (R[lab] == r)
            if k.any():
                mi[k] = len(names)
                names.append(f'MI_Avocet_{AB.SLOTS[s]}_{r}')
    lost = (S > 2) & ((lab < 0) | ~np.isin(R[lab], list(REGION.values())))
    assert not lost.any(), set(P[k].name for k in lab[lost])
    me.materials.clear()
    COL = ['#E2AE8B', '#35606A', '#F4F0E7'] + ['#%06X' % (0x303030 + int(x)) for x in np.random.default_rng(5).integers(0, 0x9F9F9F, 40)]
    for n, c in zip(names, COL):
        me.materials.append(material(n, c))
    me.polygons.foreach_set('material_index', mi)
    print(o.name, {n[10:]: int((mi == i).sum()) for i, n in enumerate(names)})
    # ---- sleeves
    sl = np.unique(F[(lab >= 0) & np.isin(np.array([p.name.split('_')[0] for p in P])[lab], ['sleeve', 'upperarm'])])
    W = weights(o)
    D = np.zeros_like(V)
    for (A, Z, w), s in zip(S2, (1, -1)):
        i = sl[V[sl, 0] * s > 0]
        n, d = near(V[i], A)
        D[i] = (Z - A)[n]
        moved = np.linalg.norm((Z - A)[n], axis=1) > 1e-5
        j, n = i[moved], n[moved]
        for b in set(W) | set(w):
            W.setdefault(b, np.zeros(len(V)))
            W[b][j] = w[b][n] if b in w else 0.
    new = V + D
    hit = np.linalg.norm(D, axis=1) > 1e-6
    print('  sewn', hit.sum(), 'points, farthest %.1f mm' % (np.linalg.norm(D, axis=1).max() * 1000))
    # normals only where it moved
    fn = np.cross(new[F[:, 1]] - new[F[:, 0]], new[F[:, 2]] - new[F[:, 0]])
    vn = np.zeros_like(V)
    t = np.isin(np.array([p.name.split('_')[0] for p in P])[lab], ['sleeve']) & (lab >= 0)
    key = np.unique(np.round(new * 1e5).astype(np.int64), axis=0, return_inverse=True)[1].ravel()
    acc = np.zeros((key.max() + 1, 3))
    for c in range(3):
        np.add.at(acc, key[F[t, c]], fn[t])
    vn = ck.unit(acc[key] + 1e-12)
    ring = hit.copy()
    N2 = N.copy()
    q = t[:, None] & ring[F]
    N2[q] = vn[F][q]
    for kb in (me.shape_keys.key_blocks if me.shape_keys else ()):
        X = np.zeros(len(V) * 3, np.float32)
        kb.data.foreach_get('co', X)
        kb.data.foreach_set('co', (X.reshape(-1, 3) + D).astype(np.float32).ravel())
    me.vertices.foreach_set('co', new.astype(np.float32).ravel())
    me.normals_split_custom_set(N2.reshape(-1, 3).tolist())
    me.update()
    set_weights(o, {b: w for b, w in W.items() if w.max() > 0})
    return names


def split(obs):
    P, lab = label(obs)
    S2 = sewn(P)
    return [dress(o, P, l, S2) for o, l in zip(obs, lab)][0]


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    rig, obs = open_her()
    split(obs)
    if a[0] == 'look':
        import mkblend as mb, tk_look as tl, av_anim
        o = obs[0]
        mb.workbench(cavity=True)
        sc = bpy.context.scene
        rows = []
        V, F, N, U, S = arrays(o)
        nm = [m.name[10:] for m in o.data.materials]
        for gone in ((), ('Mantle', 'Scarf', 'Belt', 'Tails', 'Chest', 'Holster', 'Goggles'), ('Mantle', 'Scarf', 'Belt', 'Tails', 'Chest', 'Holster', 'Glove', 'Gauntlet', 'Boot', 'Knee')):
            q = o.copy()
            q.data = o.data.copy()
            sc.collection.objects.link(q)
            import bmesh
            bm = bmesh.new()
            bm.from_mesh(q.data)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if nm[f.material_index].split('_')[-1] in gone], context='FACES')
            bm.to_mesh(q.data)
            bm.free()
            for c in o.users_collection:
                c.hide_viewport = c.hide_render = True
            row = []
            for pose, az in (('Idle@0', -25), ('Idle@0', 155), ('Run@.3', 70)):
                av_anim.still(rig, q, pose)
                tl.camera(az, 5, (0, .02, .88), 1.95)
                tl.shot(a[1] + '.t.png', 420, 760)
                row.append(mb.read_img(a[1] + '.t.png'))
            rows.append(np.concatenate(row, 1))
            bpy.data.objects.remove(q)
        os.remove(a[1] + '.t.png')
        mb.write_img(a[1], np.concatenate(rows, 1))
    else:
        arm, T = out_rig(rig)
        for i, o in enumerate(obs):
            export(o, arm, T, os.path.join(ROOT, 'Exports', 'SK_Avocet_LOD%d.fbx' % i))
