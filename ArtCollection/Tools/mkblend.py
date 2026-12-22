"""Blender side of mechkit: mesh creation, UV packing, palette materials, preview renders."""
import bpy, math, os, time
import numpy as np
from mathutils import Matrix, Vector

from palette import PALETTE, MATS


def srgb2lin(c):
    c = np.asarray(c, float)
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def hexlin(h):
    h = h.lstrip('#')
    return srgb2lin([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def palette_material(name):
    m = bpy.data.materials.get('P_' + name)
    if m:
        return m
    m = bpy.data.materials.new('P_' + name)
    col, ro, me = PALETTE[name]
    c = hexlin(col)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*c, 1)
    b.inputs['Roughness'].default_value = ro
    b.inputs['Metallic'].default_value = me
    if name in ('lens', 'amber'):
        b.inputs['Emission Color'].default_value = (*hexlin('#C8631F'), 1)
        b.inputs['Emission Strength'].default_value = .12 if name == 'lens' else .45
    m.diffuse_color = (*c, 1)
    m.roughness = ro
    m.metallic = me * .5
    return m


# ------------------------------------------------------------------ UV packing (skyline)
def pack(rects, pad):
    """rects (n,2) metres. Finds the largest scale that fits the unit square. returns scale, pos(n,2), rot(n)"""
    r = np.asarray(rects, float)
    rot = r[:, 1] > r[:, 0]
    w = np.where(rot, r[:, 1], r[:, 0])
    h = np.where(rot, r[:, 0], r[:, 1])
    order = np.lexsort((-w, -h))

    def attempt(sc):
        W, H = w * sc + pad, h * sc + pad
        if W.max() > 1 or H.max() > 1:
            return None
        # skyline as list of [x, y, width]
        sky = [[0., 0., 1.]]
        pos = np.zeros((len(W), 2))
        for i in order:
            a, b = W[i], H[i]
            best = None
            for k in range(len(sky)):
                x = sky[k][0]
                if x + a > 1 + 1e-9:
                    break
                y, rem, q = 0., a, k
                while rem > 1e-9:
                    y = max(y, sky[q][1])
                    rem -= sky[q][2]
                    q += 1
                if y + b <= 1 + 1e-9 and (best is None or y + b < best[0] - 1e-9):
                    best = (y + b, x, y, k)
            if best is None:
                return None
            top, x, y, k = best
            pos[i] = (x, y)
            new = [[x, top, a]]
            rem = x + a
            rest = []
            for s in sky[k:]:
                e = s[0] + s[2]
                if e <= rem + 1e-9:
                    continue
                if s[0] < rem:
                    rest.append([rem, s[1], e - rem])
                else:
                    rest.append(s)
            sky = sky[:k] + new + rest
            m = [sky[0]]
            for s in sky[1:]:
                if abs(s[1] - m[-1][1]) < 1e-9:
                    m[-1][2] += s[2]
                else:
                    m.append(s)
            sky = m
        return pos
    area = float(np.sum(w * h))
    hi = math.sqrt(1 / max(area, 1e-9))
    lo, best = hi * .3, None
    while attempt(lo) is None:
        lo *= .7
        if lo < 1e-6:
            raise RuntimeError('pack failed')
    for _ in range(9):
        mid = (lo + hi) / 2
        p = attempt(mid)
        if p is None:
            hi = mid
        else:
            lo, best = mid, p
    if best is None:
        best = attempt(lo)
    return lo, best, rot


# ------------------------------------------------------------------ build
def analytic_normals(me, VN):
    """armour surfaces take their shading normals from the parametric surface, so highlights run
    smoothly across cells of very different size; everything else keeps Blender's own corner normals"""
    ok = ~np.isnan(VN[:, 0])
    if not ok.any():
        return
    nl, nf = len(me.loops), len(me.polygons)
    lv = np.empty(nl, np.int32)
    me.loops.foreach_get('vertex_index', lv)
    ls, lt = np.empty(nf, np.int32), np.empty(nf, np.int32)
    me.polygons.foreach_get('loop_start', ls)
    me.polygons.foreach_get('loop_total', lt)
    fn = np.empty(nf * 3, np.float32)
    me.polygons.foreach_get('normal', fn)
    fn = fn.reshape(-1, 3)
    cn = np.empty(nl * 3, np.float32)
    me.corner_normals.foreach_get('vector', cn)
    cn = cn.reshape(-1, 3)
    fok = np.minimum.reduceat(ok[lv].astype(np.int8), ls) > 0
    m = np.repeat(fok, lt)
    an = VN[lv]
    agree = np.sum(np.nan_to_num(an) * np.repeat(fn, lt, 0), 1)
    m &= agree > .5
    cn[m] = an[m]
    me.normals_split_custom_set(cn.tolist())


ATLAS_A = {'ivory', 'cream', 'red', 'blue', 'green', 'groove', 'inner'}


def atlas_of(geo):
    """per chart: painted armour goes to A, machinery to B. Shared charts always live in B"""
    n = len(geo.charts)
    a, t = np.zeros(n), np.zeros(n)
    for m, c in zip(geo.M, geo.C):
        t[c] += 1
        a[c] += m in ATLAS_A
    return ['A' if (t[c] and a[c] * 2 > t[c] and geo.charts[c][1] is None) else 'B' for c in range(n)]


def build(model, coll=None, smooth=38, pad_px=3, tex=4096, pack_uv=True, matfn=None, quick=False, armature=None, split_atlas=True, layout=None, suffix=''):
    """create one mesh object per model object. returns dict name->object"""
    t0 = time.time()
    coll = coll or bpy.context.scene.collection
    objs = {}
    groups = {}
    for o, g, b in model.parts:
        groups.setdefault(o, []).append((g, b))
    # ---- chart table
    uvinfo = {}
    if pack_uv and layout is not None:
        uvinfo = layout
    elif pack_uv:
        for at in ('A', 'B'):
            rects, keys, idx = [], {}, {}
            for pi, (o, g, b) in enumerate(model.parts):
                ca = atlas_of(g) if split_atlas else ['A'] * len(g.charts)
                lo = np.full((len(g.charts), 2), 1e9)
                hi = np.full((len(g.charts), 2), -1e9)
                for uv, c in zip(g.UV, g.C):
                    a = np.asarray(uv)
                    lo[c] = np.minimum(lo[c], a.min(0))
                    hi[c] = np.maximum(hi[c], a.max(0))
                for c, (d, sh) in enumerate(g.charts):
                    if hi[c][0] < lo[c][0] or ca[c] != at:
                        continue
                    size = np.maximum((hi[c] - lo[c]) * d * model.density.get(o, 1.) * model.chart_k.get((pi, c), 1.), 1e-4)
                    if sh is not None:
                        kk = (sh, round(math.log(max(size.max(), 1e-4)) * 3))
                        if kk in keys:
                            idx[(pi, c)] = (keys[kk], lo[c], hi[c], False)
                            continue
                        keys[kk] = len(rects)
                    idx[(pi, c)] = (len(rects), lo[c], hi[c], True)
                    rects.append(size)
            if not rects:
                continue
            sc, pos, rot = pack(rects, (pad_px * 2) / tex)
            uvinfo[at] = (sc, pos, rot, np.asarray(rects), idx)
            print(f'UV atlas {at}: {len(rects)} charts, scale {sc:.4f}  -> {sc * tex:.0f} px/m, fill {np.sum(np.prod(np.asarray(rects) * sc, axis=1)):.2f}')
    pad = pad_px / tex
    pidx = {}
    for pi, (o, g, b) in enumerate(model.parts):
        pidx.setdefault(o, []).append(pi)
    for name, gs in groups.items():
        V, F, M, UVs, AT, uniq, SH, PI = [], [], [], [], [], [], [], []
        W = {}
        base = 0
        for (g, b), pi in zip(gs, pidx[name]):
            P = g.pos()
            if not len(P):
                continue
            V.append(P)
            F += [[i + base for i in f] for f in g.F]
            M += g.M
            if not pack_uv:
                ca = atlas_of(g)
            else:                                       # the layout decides, whatever the level of detail
                ca = ['A' if 'A' in uvinfo and (pi, c) in uvinfo['A'][4] else 'B' for c in range(len(g.charts))]
            AT += [0 if ca[c] == 'A' else 1 for c in g.C]
            SH += [0 if g.charts[c][1] is None else 1 for c in g.C]
            PI += [pi * 64 + (c % 64) for c in g.C]
            if pack_uv:
                if layout is not None:
                    clo, chi = np.full((len(g.charts), 2), 1e9), np.full((len(g.charts), 2), -1e9)
                    for uv, c in zip(g.UV, g.C):
                        a = np.asarray(uv)
                        clo[c], chi[c] = np.minimum(clo[c], a.min(0)), np.maximum(chi[c], a.max(0))
                for uv, c in zip(g.UV, g.C):
                    sc, pos, rot, rects, idx = uvinfo[ca[c]]
                    k, lo, hi, un = idx[(pi, c)]
                    if layout is not None:
                        lo, hi = clo[c], chi[c]
                    ext = np.maximum(hi - lo, 1e-6)
                    q = (np.asarray(uv) - lo) / ext * rects[k] * sc
                    if rot[k]:
                        q = q[:, ::-1]
                    UVs.append(q + pos[k] + pad)
                    uniq.append(un)
            if isinstance(b, dict):
                for bn, w in b.items():
                    W.setdefault(bn, []).append((base, np.asarray(w)))
            else:
                W.setdefault(b, []).append((base, np.ones(len(P))))
            base += len(P)
        if not V or not F:                                   # a far detail level may leave nothing of a small object
            continue
        V = np.concatenate(V)
        VN = np.concatenate([g.nrm() for g, b in gs])
        me = bpy.data.meshes.new(name + suffix)
        me.from_pydata(V.tolist(), [], F)
        for m in MATS:
            me.materials.append((matfn or palette_material)(m))
        mi = {m: i for i, m in enumerate(MATS)}
        me.polygons.foreach_set('material_index', np.array([mi[m] for m in M], dtype=np.int32))
        a = me.attributes.new('paint', 'INT', 'FACE')
        a.data.foreach_set('value', np.array([mi[m] for m in M], dtype=np.int32))
        a = me.attributes.new('atlas', 'INT', 'FACE')
        a.data.foreach_set('value', np.array(AT, dtype=np.int32))
        if pack_uv:
            uvl = me.uv_layers.new(name='UVMap')
            arr = np.concatenate(UVs).astype(np.float32)
            if len(arr) != len(me.loops):
                print('UV MISMATCH', name, len(arr), len(me.loops))
            uvl.data.foreach_set('uv', arr.ravel())
            a = me.attributes.new('uniq', 'INT', 'FACE')
            a.data.foreach_set('value', np.array(uniq, dtype=np.int32))
            a = me.attributes.new('shared', 'INT', 'FACE')
            a.data.foreach_set('value', np.array(SH, dtype=np.int32))
            a = me.attributes.new('piece', 'INT', 'FACE')
            a.data.foreach_set('value', np.array(PI, dtype=np.int32))
        me.validate(clean_customdata=False)
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
        ob = bpy.data.objects.new(name + suffix, me)
        coll.objects.link(ob)
        # consistent outward normals (every part is a closed volume)
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        me.set_sharp_from_angle(angle=math.radians(smooth))
        analytic_normals(me, VN)
        for bn, lst in W.items():
            vg = ob.vertex_groups.new(name=bn)
            for b0, w in lst:
                if np.allclose(w, 1):
                    vg.add(list(range(b0, b0 + len(w))), 1.0, 'REPLACE')
                else:
                    ww = np.round(w, 3)
                    for val in np.unique(ww):
                        if val > 0:
                            vg.add((b0 + np.nonzero(ww == val)[0]).tolist(), float(val), 'REPLACE')
        if armature:
            mod = ob.modifiers.new('Armature', 'ARMATURE')
            mod.object = armature
            ob.parent = armature
        objs[name] = ob
    model.layout = uvinfo
    tr = model.tris()
    print(f'BUILD {model.name}: {sum(tr.values())} tris, {len(objs)} objects, {time.time() - t0:.1f}s')
    for k, v in sorted(tr.items(), key=lambda q: -q[1]):
        print(f'   {k:26s} {v}')
    return objs


# ------------------------------------------------------------------ preview rendering
def look(cam, loc, target):
    d = Vector(target) - Vector(loc)
    cam.location = loc
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def get_cam():
    sc = bpy.context.scene
    c = bpy.data.objects.get('PrevCam')
    if not c:
        c = bpy.data.objects.new('PrevCam', bpy.data.cameras.new('PrevCam'))
        sc.collection.objects.link(c)
    sc.camera = c
    return c


def read_img(path):
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(h, w, 4)


def write_img(path, a):
    h, w = a.shape[:2]
    if a.shape[2] == 3:
        a = np.concatenate([a, np.ones((h, w, 1), a.dtype)], 2)
    im = bpy.data.images.new('tmp_w', w, h, alpha=True, float_buffer=False)
    im.pixels.foreach_set(a.astype(np.float32).ravel())
    im.filepath_raw = path
    im.file_format = 'PNG'
    im.save()
    bpy.data.images.remove(im)


def workbench(color='MATERIAL', cavity=True, shadow=True):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'STUDIO'
    sh.color_type = color
    sh.show_cavity = cavity
    if cavity:
        sh.cavity_type = 'BOTH'
        sh.cavity_ridge_factor = 1.0
        sh.cavity_valley_factor = 1.6
        sh.curvature_ridge_factor = 1.0
        sh.curvature_valley_factor = 1.2
    sh.show_shadows = shadow
    sh.shadow_intensity = .45
    sh.show_object_outline = True
    sc.display.render_aa = '8'
    sc.render.film_transparent = False
    if sc.world is None:
        sc.world = bpy.data.worlds.new('W')
    sc.world.color = (.42, .42, .43)


def sheet(path, views, size=(620, 820), target=(0, 0, 4.6), scale=10.6, cols=4, dist=40, clip=400):
    """views: list of (azimuth deg from front, elevation deg[, target, scale])"""
    sc = bpy.context.scene
    cam = get_cam()
    cam.data.type = 'ORTHO'
    cam.data.clip_end = clip
    cam.data.clip_start = min(.1, clip / 40)
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    ims = []
    tmp = path + '.tmp.png'
    for v in views:
        az, el = v[0], v[1]
        tg = v[2] if len(v) > 2 else target
        sc_ = v[3] if len(v) > 3 else scale
        a, e = math.radians(az), math.radians(el)
        d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        look(cam, Vector(tg) + d * dist, tg)
        cam.data.ortho_scale = sc_
        sc.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        ims.append(read_img(tmp))
    os.remove(tmp)
    rows = []
    for i in range(0, len(ims), cols):
        r = ims[i:i + cols]
        while len(r) < cols:
            r.append(np.ones_like(ims[0]) * .4)
        rows.append(np.concatenate(r, 1))
    write_img(path, np.concatenate(rows[::-1], 0))
    print('SHEET', path)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
