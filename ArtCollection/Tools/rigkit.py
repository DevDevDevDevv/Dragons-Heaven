"""rigkit.py : skeletons and pose evaluation shared by the collection's machines.

A skeleton is a table of bones (name, head, tail, parent, x axis). A pose gives every bone a rest-space transform D = (R, t)
per frame: a point p that rides on the bone in the rest pose is at R p + t. Rotations are given in the parent's axes about the
bone's own head, so "the knee hinges about X" is exactly what a clip writes. Nothing here knows a particular machine.
"""
import math
import numpy as np
from mkanim import rx, ry, rz, raxis, quat, pendulum, accel, Clip

X, Y, Z = np.eye(3)


def unit(a):
    a = np.asarray(a, float)
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)


def delta(Dp, h, Rw, d=None):
    """child transform: rotate by Rw about joint h (rest position, parent-aligned axes), then shift by d (parent axes)"""
    Rp, tp = Dp
    h = np.asarray(h, float)
    q = h - np.einsum('nij,j->ni', Rw, h)
    if d is not None:
        q = q + d
    return np.einsum('nij,njk->nik', Rp, Rw), np.einsum('nij,nj->ni', Rp, q) + tp


def put(D, p):
    p = np.asarray(p, float)
    return np.einsum('nij,j->ni' if p.ndim == 1 else 'nij,nj->ni', D[0], p) + D[1]


def inv(D, p):
    return np.einsum('nji,nj->ni', D[0], p - D[1])


def swing(f, w):
    """smallest rotations taking unit vectors f[n] onto w[n]"""
    ax = np.cross(f, w)
    c = np.sum(f * w, 1)
    K = np.zeros((len(c), 3, 3))
    K[:, 0, 1], K[:, 0, 2], K[:, 1, 0], K[:, 1, 2], K[:, 2, 0], K[:, 2, 1] = -ax[:, 2], ax[:, 1], ax[:, 2], -ax[:, 0], -ax[:, 1], ax[:, 0]
    return np.eye(3) + K + np.einsum('nij,njk->nik', K, K) / np.maximum(1 + c, 1e-9)[:, None, None]


class Skel:
    def __init__(self, bones, cylinders=None, sockets=()):
        """bones: [(name, head, tail, parent, x axis, deform)]; cylinders: {key: dict(a, pa, b, pb, barrel, rod)}"""
        self.bones = [(n, np.asarray(h, float), np.asarray(t, float), p, np.asarray(x, float), d) for n, h, t, p, x, d in bones]
        self.rest = {b[0]: b for b in self.bones}
        self.head = {b[0]: b[1] for b in self.bones}
        self.parent = {b[0]: b[3] for b in self.bones}
        self.cyl = cylinders or {}
        self.sockets = list(sockets)
        kids = {}
        for b in self.bones:
            kids.setdefault(b[3], []).append(b[0])
        self.kids = kids

    def armature(self, name, coll=None):
        import bpy
        from mathutils import Vector
        sc = bpy.context.scene
        arm = bpy.data.armatures.new(name)
        ob = bpy.data.objects.new(name, arm)
        (coll or sc.collection).objects.link(ob)
        bpy.context.view_layer.objects.active = ob
        for o in bpy.context.selected_objects:
            o.select_set(False)
        ob.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT')
        eb = arm.edit_bones
        for n, h, t, p, x, d in self.bones:
            e = eb.new(n)
            e.head, e.tail = Vector(h), Vector(t)
            y = unit(t - h)
            e.align_roll(Vector(np.cross(x, y)))
            e.use_deform = d
            if p:
                e.parent = eb[p]
            e.use_connect = False
        bpy.ops.object.mode_set(mode='OBJECT')
        arm.display_type = 'STICK'
        return ob


class Pose:
    def __init__(self, skel, c):
        self.k, self.c, self.n = skel, c, c.n + 1
        self.D = {}
        self.I = np.repeat(np.eye(3)[None], self.n, 0)
        self.O = np.zeros((self.n, 3))
        self.stroke = {}

    def ch(self, k):
        return self.c[k]

    def rot(self, R):
        R = np.asarray(R, float)
        return R if R.ndim == 3 and R.shape[0] == self.n else np.broadcast_to(R, (self.n, 3, 3))

    def set(self, b, R=None, d=None, parent=None):
        """parent-aligned rotation R about the bone's head, shift d in the parent's axes"""
        p = parent if parent is not None else self.k.parent[b]
        P = self.D[p] if p else (self.I, self.O)
        self.D[b] = delta(P, self.k.head[b], self.rot(R if R is not None else self.I), d)
        return self.D[b]

    def world(self, b, p=None):
        return put(self.D[b], self.k.head[b] if p is None else p)

    def aim(self, b, target, tip=None, parent=None):
        """turn bone b about its head, from its parent's attitude, so that its tip (rest position, default the bone's tail) points at target[n]"""
        p = parent if parent is not None else self.k.parent[b]
        Dp = self.D[p]
        h = self.k.head[b]
        e = unit((self.k.rest[b][2] if tip is None else np.asarray(tip, float)) - h)
        H = put(Dp, h)
        f = np.einsum('nij,j->ni', Dp[0], e)
        R_ = np.einsum('nij,njk->nik', swing(f, unit(target - H)), Dp[0])
        self.D[b] = (R_, H - R_ @ h)
        return self.D[b]

    def leg(self, upper, lower, A, P, end=None, limit=.9999):
        """two-bone limb from the upper bone's head (already placed by its parent) to the target A[n] for the lower bone's end
        (rest position `end`, default the lower bone's tail); the middle joint bends towards the pole point P[n].
        Returns (middle joint positions, reach / full length)."""
        k = self.k
        h0, k0 = k.head[upper], k.head[lower]
        a0 = k.rest[lower][2] if end is None else np.asarray(end, float)
        H = put(self.D[k.parent[upper]], h0)
        L1, L2 = np.linalg.norm(k0 - h0), np.linalg.norm(a0 - k0)

        def basis(h, a, p):
            e1 = unit(a - h)
            e2 = unit((p - h) - e1 * np.sum((p - h) * e1, -1, keepdims=True))
            return e1, e2, np.cross(e1, e2)
        # rest plane of the limb: the pole direction at rest is wherever the middle joint already bends
        kd = k0 - h0
        E1 = unit(a0 - h0)
        E2 = kd - E1 * (kd @ E1)
        E2 = unit(E2) if np.linalg.norm(E2) > 1e-6 else unit(np.cross(np.cross(E1, Y), E1))
        e1, e2, e3 = basis(H, A, P)
        dist = np.linalg.norm(A - H, axis=1)
        d = np.clip(dist, abs(L1 - L2) * 1.0001 + 1e-6, (L1 + L2) * limit)
        x = (L1 * L1 - L2 * L2 + d * d) / (2 * d)
        y = np.sqrt(np.maximum(L1 * L1 - x * x, 0))
        K = H + e1 * x[:, None] + e2 * y[:, None]
        A2 = H + e1 * d[:, None]

        def turn(a, b, a0_, b0_, n, n0):
            t, t0 = unit(b - a), unit(b0_ - a0_)
            n = unit(n - t * np.sum(n * t, -1, keepdims=True))
            n0 = unit(n0 - t0 * np.dot(n0, t0))
            M = np.stack([t, n, np.cross(t, n)], -1)
            M0 = np.stack([t0, n0, np.cross(t0, n0)], -1)
            return M @ M0.T
        N, N0 = np.cross(e1, e2), np.cross(E1, E2)
        Rt, Rs = turn(H, K, h0, k0, N, N0), turn(K, A2, k0, a0, N, N0)
        self.D[upper] = (Rt, H - Rt @ h0)
        self.D[lower] = (Rs, K - Rs @ k0)
        return K, dist / (L1 + L2)

    def follow(self, *bones):
        """bones that simply ride on their parents; with no names, every bone not yet placed"""
        for n, h, t, p, x, d in self.k.bones:
            if (not bones and n not in self.D) or n in bones:
                self.D[n] = self.D[p] if p else (self.I, self.O)

    def hang(self, b, sw=None, share=1., lim=60., parent=None):
        """a hung part swings back towards the vertical (share 0..1) when its parent tilts, plus its own swing, within lim degrees"""
        p = parent if parent is not None else self.k.parent[b]
        M = np.einsum('nji,njk->nik', self.D[p][0], self.rot(sw if sw is not None else self.I))
        c = np.clip((M[:, 0, 0] + M[:, 1, 1] + M[:, 2, 2] - 1) / 2, -1, 1)
        a = np.degrees(np.arccos(c))
        ax = unit(np.stack([M[:, 2, 1] - M[:, 1, 2], M[:, 0, 2] - M[:, 2, 0], M[:, 1, 0] - M[:, 0, 1]], 1))
        kk = np.radians(lim * np.tanh(a * share / lim))
        K = np.zeros((len(a), 3, 3))
        K[:, 0, 1], K[:, 0, 2], K[:, 1, 0], K[:, 1, 2], K[:, 2, 0], K[:, 2, 1] = -ax[:, 2], ax[:, 1], ax[:, 2], -ax[:, 0], -ax[:, 1], ax[:, 0]
        return self.set(b, np.eye(3) + np.sin(kk)[:, None, None] * K + (1 - np.cos(kk))[:, None, None] * np.einsum('nij,njk->nik', K, K), parent=p)

    def rams(self):
        """aim every cylinder's barrel and rod at each other; records working length over rest length"""
        for key, q in self.k.cyl.items():
            Da, Db = self.D[q['pa']], self.D[q['pb']]
            a, b = put(Da, q['a']), put(Db, q['b'])
            d0 = unit(q['b'] - q['a'])
            d = unit(b - a)
            for bone, Dp, o, e, w, at in ((q['barrel'], Da, q['a'], d0, d, a), (q['rod'], Db, q['b'], -d0, -d, b)):
                R_ = np.einsum('nij,njk->nik', swing(np.einsum('nij,j->ni', Dp[0], e), w), Dp[0])
                self.D[bone] = (R_, at - R_ @ np.asarray(o))
            self.stroke[key] = np.linalg.norm(b - a, axis=1) / np.linalg.norm(q['b'] - q['a'])
        return self.stroke

    def finish(self):
        self.rams()
        self.follow()
        return self

    # ---- measurements
    def local_angle(self, parent, child, axis=0):
        """degrees the child has turned about one of the parent's axes"""
        M = np.einsum('nji,njk->nik', self.D[parent][0], self.D[child][0])
        i, j = [(2, 1), (0, 2), (1, 0)][axis], None
        a, b = [(1, 2), (2, 0), (0, 1)][axis]
        return np.degrees(np.arctan2(M[:, b, a], M[:, a, a]))


def moved_bones(skel, pose, tol=2e-5):
    out = set()
    I = (pose.I, pose.O)
    for b, D in pose.D.items():
        if b not in skel.rest:
            continue
        par = skel.parent[b]
        Dp = pose.D[par] if par else I
        h = skel.head[b]
        d = np.einsum('nji,nj->ni', Dp[0], D[0] @ h + D[1] - Dp[1]) - h
        if np.abs(d).max() > tol:
            out.add(b)
    return out


def game_keys(ob, skel, pose, loc=None, name=None):
    """bake a solved pose onto the skeleton: quaternion keys on every bone at every frame, location keys where a bone slides"""
    import bpy
    c = pose.c
    n = c.n + 1
    act = bpy.data.actions.new(name or c.name)
    slot = act.slots.new(id_type='OBJECT', name=ob.name)
    bag = act.layers.new('Layer').strips.new(type='KEYFRAME').channelbag(slot, ensure=True)
    fr = np.arange(n, dtype=np.float32)
    inter = np.full(n, 1, np.int32)

    def curve(path, idx, v, group):
        fc = bag.fcurves.new(path, index=idx, group_name=group)
        fc.keyframe_points.add(n)
        co = np.empty(n * 2, np.float32)
        co[0::2], co[1::2] = fr, v
        fc.keyframe_points.foreach_set('co', co)
        fc.keyframe_points.foreach_set('interpolation', inter)
        fc.update()
    I = (pose.I, pose.O)
    for pb in ob.pose.bones:
        b = pb.name
        par = skel.parent[b]
        Db, Dp = pose.D[b], (pose.D[par] if par else I)
        Rw = np.einsum('nji,njk->nik', Dp[0], Db[0])
        h = skel.head[b]
        d = np.einsum('nji,nj->ni', Dp[0], Db[0] @ h + Db[1] - Dp[1]) - h
        Rb = np.array(pb.bone.matrix_local.to_3x3())
        q = quat(np.einsum('ji,njk,kl->nil', Rb, Rw, Rb))
        for k in range(4):
            curve(f'pose.bones["{b}"].rotation_quaternion', k, q[:, k], b)
        if (b in loc) if loc is not None else (np.abs(d).max() > 2e-5):
            l = d @ Rb
            for k in range(3):
                curve(f'pose.bones["{b}"].location', k, l[:, k], b)
    act.use_fake_user = True
    act.use_frame_range = True
    act.frame_start, act.frame_end = 0, c.n
    act.use_cyclic = bool(c.loop)
    return act


def use(ob, act):
    ob.animation_data_create()
    ob.animation_data.action = act
    ob.animation_data.action_slot = act.slots[0]


def check_keys(ob, skel, act, pose):
    """largest difference (m) between the keyed skeleton and the solver, over four frames"""
    import bpy
    use(ob, act)
    worst = 0.
    for f in sorted({0, pose.c.n // 3, (2 * pose.c.n) // 3, pose.c.n}):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        for pb in ob.pose.bones:
            R, t = pose.D[pb.name][0][f], pose.D[pb.name][1][f]
            M = np.array(pb.matrix)
            e = float(np.linalg.norm(M[:3, 3] - (R @ skel.head[pb.name] + t)))
            worst = max(worst, e, float(np.abs(R @ np.array(pb.bone.matrix_local.to_3x3()) - M[:3, :3]).max()))
    return worst


# ---------------------------------------------------------------- stepping
def step_cycle(c, phase, duty, late=1.):
    """in-place stepping pattern of one support over a looping clip. phase: where in the cycle (0..1) it lands;
    duty: share of the cycle it spends on the ground. Returns (y, air, stance, swing):
    y is the support's fore-aft place in units of the distance travelled per cycle (speed x cycle time): on the ground it runs
    back at the ground's speed, in the air it starts and ends at that same speed, so nothing skids; late > 1 holds the swing back.
    air is 0 on the ground and peaks at 1 mid-swing; stance and swing are progress 0..1 (and -1 when not in that phase)"""
    u = ((c.f / c.n) - phase) % 1.
    on = u < duty
    s = np.where(on, u / duty, (u - duty) / (1 - duty))
    q = s ** late
    h = q * q * q * (q * (q * 6 - 15) + 10)
    y = np.where(on, duty * (-.5 + s), .5 * duty - (h - (1 - duty) * s))
    return y, np.where(on, 0., np.sin(np.pi * s)), np.where(on, s, -1.), np.where(on, -1., s)


def bump(x, lo, hi, a=1.):
    """0 outside lo..hi, smooth hump of height 1 inside; x may be progress arrays with -1 for 'not now'"""
    t = np.clip((np.asarray(x, float) - lo) / max(hi - lo, 1e-9), 0, 1)
    return np.where((x >= lo) & (x <= hi), np.sin(np.pi * t) ** a, 0.)


def sstep(x, lo, hi):
    t = np.clip((np.asarray(x, float) - lo) / max(hi - lo, 1e-9), 0, 1)
    return t * t * (3 - 2 * t)


class Steps:
    """footholds held in the world while the root travels or turns. Each support starts planted where its channels put it at
    frame 0; step() lifts it at f0 and lands it at f1 on a place given in the root's frame as the root stands at frame `ref`."""

    def __init__(self, c, rest):
        self.c, self.rest = c, {k: np.asarray(v, float)[:2] for k, v in rest.items()}
        self.plan = {k: [] for k in rest}
        self.at0 = {k: (0., 0., 0.) for k in rest}

    def start(self, k, dx=0., dy=0., yaw=0.):
        self.at0[k] = (dx, dy, yaw)

    def step(self, k, f0, f1, dx=0., dy=0., yaw=0., lift=.4, ref=None, early=.5, peak=1.):
        self.plan[k].append((f0, f1, dx, dy, yaw, lift, f1 if ref is None else ref, early, peak))

    def _root(self, f):
        c = self.c
        f = int(round(min(max(f, 0), c.n)))
        return np.array([c['root_x'][f], c['root_y'][f]]), c['root_yaw'][f]

    def _world(self, k, off, f):
        p, yaw = self._root(f)
        a = np.radians(yaw)
        q = self.rest[k] + np.array(off[:2])
        return np.array([p[0] + q[0] * np.cos(a) - q[1] * np.sin(a), p[1] + q[0] * np.sin(a) + q[1] * np.cos(a)]), yaw + off[2]

    def write(self):
        c = self.c
        n = c.n + 1
        out = {}
        for k in self.rest:
            wp, wy = self._world(k, self.at0[k], 0)
            P, Yw, Zl = np.repeat(wp[None], n, 0), np.full(n, wy), np.zeros(n)
            for (f0, f1, dx, dy, yaw, lift, ref, early, peak) in sorted(self.plan[k]):
                tp_, ty_ = self._world(k, (dx, dy, yaw), ref)
                sp, sy = P[int(f0)].copy(), Yw[int(f0)]
                fr = c.f
                s = np.clip((fr - f0) / max(f1 - f0, 1e-9), 0, 1)
                e = s * s * (3 - 2 * s)
                m = fr >= f0
                P[m] = sp + (tp_ - sp) * (early * e[m] + (1 - early) * s[m])[:, None]
                Yw[m] = sy + (ty_ - sy) * e[m]
                Zl = Zl + np.where((fr >= f0) & (fr <= f1), lift * np.sin(np.pi * s ** peak), 0.)
            rp = np.stack([c['root_x'], c['root_y']], 1)
            a = np.radians(c['root_yaw'])
            d = P - rp
            q = np.stack([d[:, 0] * np.cos(a) + d[:, 1] * np.sin(a), -d[:, 0] * np.sin(a) + d[:, 1] * np.cos(a)], 1)
            c[k + '_x'], c[k + '_y'], c[k + '_yaw'] = q[:, 0] - self.rest[k][0], q[:, 1] - self.rest[k][1], Yw - c['root_yaw']
            c[k + '_z'] = c[k + '_z'] + Zl
            out[k] = Zl > 1e-4
        return out


def lowest(pose, clouds, bones=None):
    """lowest point of each frame over the given bones' vertex clouds {bone: (k,3)}: returns (z[n], names[n])"""
    z = np.full(pose.n, 1e9)
    who = np.empty(pose.n, object)
    for b in (bones or clouds):
        if b not in clouds or b not in pose.D or not len(clouds[b]):
            continue
        R, t = pose.D[b]
        zz = np.einsum('nj,kj->nk', R[:, 2], clouds[b]).min(1) + t[:, 2]
        m = zz < z
        z[m], who[m] = zz[m], b
    return z, who


# ---------------------------------------------------------------- rest-space transforms as values
def rot_about(h, R):
    """rotation R[n] about the fixed rest point h"""
    h = np.asarray(h, float)
    return R, h - R @ h


def compose(D1, D2):
    """D1 after D2"""
    return np.einsum('nij,njk->nik', D1[0], D2[0]), np.einsum('nij,nj->ni', D1[0], D2[1]) + D1[1]


def inverse(D):
    Rt = np.swapaxes(D[0], 1, 2)
    return Rt, -np.einsum('nij,nj->ni', Rt, D[1])


def mat_of(q):
    """(n,4) wxyz -> (n,3,3)"""
    w, x, y, z = q[:, 0], q[:, 1], q[:, 2], q[:, 3]
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1),
                     np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1),
                     np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)


def blend_rot(Ra, Rb, k):
    """rotation k of the way from Ra to Rb, per frame (shortest arc)"""
    k = np.asarray(k, float)
    qa, qb = quat(Ra), quat(Rb)
    d = np.sum(qa * qb, 1)
    qb = qb * np.where(d < 0, -1., 1.)[:, None]
    d = np.clip(np.abs(d), 0, 1)
    th = np.arccos(d)
    s = np.sin(th)
    lin = s < 1e-5
    wa = np.where(lin, 1 - k, np.sin((1 - k) * th) / np.where(lin, 1, s))
    wb = np.where(lin, k, np.sin(k * th) / np.where(lin, 1, s))
    q = qa * wa[:, None] + qb * wb[:, None]
    return mat_of(q / np.linalg.norm(q, axis=1, keepdims=True))


def col(*a):
    return np.stack([np.asarray(x, float) for x in np.broadcast_arrays(*a)], -1)


def clouds(model):
    """rest-space vertex cloud of every rigid bone of a model (bending hoses are left out)"""
    C = {}
    for o, g, b in model.parts:
        if isinstance(b, str):
            P = g.pos()
            if len(P):
                C.setdefault(b, []).append(P)
    return {b: np.concatenate(v) for b, v in C.items()}


def grid_floor():
    import bpy
    me = bpy.data.meshes.new('floor')
    V, F = [], []

    def bar(x0, y0, x1, y1):
        k = len(V)
        V.extend([(x0, y0, -.012), (x1, y0, -.012), (x1, y1, -.012), (x0, y1, -.012)])
        F.append((k, k + 1, k + 2, k + 3))
    for i in range(-16, 17):
        w = .035 if i % 5 else .07
        bar(i - w, -16, i + w, 16)
        bar(-16, i - w, 16, i + w)
    me.from_pydata(V, [], F)
    ob = bpy.data.objects.new('floor', me)
    bpy.context.scene.collection.objects.link(ob)
    m = bpy.data.materials.new('floor')
    m.diffuse_color = (.10, .10, .11, 1)
    me.materials.append(m)
    return ob


def strip(path, c, frames, views, size=(300, 360), target=(0, -.2, 4.6), scale=12.5, floor=None, follow=None):
    """picture of a clip: one row per view, one column per frame"""
    import bpy, os, mkblend as mb
    sc = bpy.context.scene
    rows = []
    for v in views:
        ims = []
        for f in frames:
            sc.frame_set(int(f))
            if floor:
                d = c.meta.get('speed', 0.) * f / c.fps
                floor.location = (0, d % 1.0 if c.meta.get('speed') else 0, 0)
            t = np.array(target, float)
            if follow is not None:
                t = t + follow(f)
            bpy.context.view_layer.update()
            tmp = path + f'.{len(ims)}.png'
            mb.sheet(tmp, [v], size=size, target=tuple(t), scale=scale, cols=1)
            ims.append(mb.read_img(tmp))
            os.remove(tmp)
        rows.append(np.concatenate(ims, 1))
    mb.write_img(path, np.concatenate(rows[::-1], 0))
    print('STRIP', path)


def strokes(skel, pose):
    """measured working range of every cylinder in a solved pose: {name: (min, max)} of rest length"""
    return {k: (float(v.min()), float(v.max())) for k, v in pose.stroke.items()}


def cloud_cache(short, lod='LOD2'):
    """the machine's vertex clouds, rebuilt only when one of its model files is newer than the cache: (clouds, model or None)"""
    import os, glob, importlib
    W = os.path.dirname(os.path.abspath(__file__))
    f = os.path.join(W, short + '_clouds.npy')
    src = [x for x in glob.glob(os.path.join(W, short + '_*.py')) if not x.endswith(('_clips.py', '_rig.py', '_paint.py', '_present.py', '_lab.py', '_fit.py', '_angles.py'))]
    if os.path.exists(f) and os.path.getmtime(f) > max(os.path.getmtime(x) for x in src):
        return np.load(f, allow_pickle=True).item(), None
    m = importlib.import_module(short + '_model').make(lod)
    C = clouds(m)
    np.save(f, C, allow_pickle=True)
    return C, m
