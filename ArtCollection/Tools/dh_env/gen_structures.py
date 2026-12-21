"""Dragon's Heaven desert: ruins, buried machinery, city skyline and gate (run inside Blender).
Design space is Unreal's (metres, Z up); Y is mirrored when the mesh is written.
Material slots are paint colours; Unreal assigns its own painterly materials by slot name.
"""
import bpy, bmesh, math, os, time
import numpy as np

ROOT = r'C:\Users\varga\OneDrive\Documents\Unreal Projects\MyProject\ArtCollection\Environment'
EXP = os.path.join(ROOT, 'Exports')
LOG = []
PI = math.pi


def log(*a):
    LOG.append(' '.join(str(x) for x in a))
    with open(os.path.join(ROOT, 'gen_log_structures.txt'), 'w') as f:
        f.write('\n'.join(LOG))


def V(*a):
    return np.array(a, np.float64)


def basis(yaw=0.0, pitch=0.0, roll=0.0):
    y, p, r = math.radians(yaw), math.radians(pitch), math.radians(roll)
    Rz = np.array([[math.cos(y), -math.sin(y), 0], [math.sin(y), math.cos(y), 0], [0, 0, 1]])
    Ry = np.array([[math.cos(p), 0, math.sin(p)], [0, 1, 0], [-math.sin(p), 0, math.cos(p)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(r), -math.sin(r)], [0, math.sin(r), math.cos(r)]])
    return Rz @ Ry @ Rx


def frame(axis):
    a = np.asarray(axis, np.float64)
    a = a / (np.linalg.norm(a) + 1e-12)
    ref = V(0, 0, 1) if abs(a[2]) < 0.9 else V(1, 0, 0)
    u = np.cross(ref, a)
    u /= np.linalg.norm(u)
    v = np.cross(a, u)
    return u, v, a


class Kit:
    def __init__(self):
        self.v = []
        self.f = []
        self.m = []
        self.mats = []
        self.xf = [(np.eye(3), np.zeros(3))]

    def mat(self, name):
        if name not in self.mats:
            self.mats.append(name)
        return self.mats.index(name)

    def push(self, R=None, t=(0, 0, 0)):
        R0, t0 = self.xf[-1]
        R = np.eye(3) if R is None else R
        self.xf.append((R0 @ R, R0 @ np.asarray(t, np.float64) + t0))

    def pop(self):
        self.xf.pop()

    def add(self, verts, faces, mat):
        R, t = self.xf[-1]
        P = np.asarray(verts, np.float64) @ R.T + t
        off = len(self.v)
        self.v.extend(P.tolist())
        mi = self.mat(mat)
        for f in faces:
            self.f.append(tuple(i + off for i in f))
            self.m.append(mi)

    # ---- primitives
    def box(self, c, size, mat, R=None):
        sx, sy, sz = [s / 2.0 for s in size]
        P = np.array([[-sx, -sy, -sz], [sx, -sy, -sz], [sx, sy, -sz], [-sx, sy, -sz],
                      [-sx, -sy, sz], [sx, -sy, sz], [sx, sy, sz], [-sx, sy, sz]])
        if R is not None:
            P = P @ R.T
        P = P + np.asarray(c, np.float64)
        F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        self.add(P, F, mat)

    def cyl(self, p0, p1, r0, mat, r1=None, segs=14, caps=True):
        p0 = np.asarray(p0, np.float64)
        p1 = np.asarray(p1, np.float64)
        r1 = r0 if r1 is None else r1
        u, v, a = frame(p1 - p0)
        P = []
        for (p, r) in ((p0, r0), (p1, r1)):
            for i in range(segs):
                t = 2 * PI * i / segs
                P.append(p + (u * math.cos(t) + v * math.sin(t)) * r)
        F = [(i, (i + 1) % segs, segs + (i + 1) % segs, segs + i) for i in range(segs)]
        if caps:
            P.append(p0)
            P.append(p1)
            c0, c1 = 2 * segs, 2 * segs + 1
            F += [((i + 1) % segs, i, c0) for i in range(segs)]
            F += [(segs + i, segs + (i + 1) % segs, c1) for i in range(segs)]
        self.add(P, F, mat)

    def lathe(self, prof, mat, o=(0, 0, 0), segs=20, axis=(0, 0, 1), squash=1.0):
        """prof: list of (radius, height) from bottom to top."""
        u, v, a = frame(axis)
        o = np.asarray(o, np.float64)
        P = []
        for (r, z) in prof:
            for i in range(segs):
                t = 2 * PI * i / segs
                P.append(o + a * z + (u * math.cos(t) + v * math.sin(t) * squash) * max(r, 1e-4))
        F = []
        n = len(prof)
        for k in range(n - 1):
            for i in range(segs):
                a0 = k * segs + i
                a1 = k * segs + (i + 1) % segs
                F.append((a0, a1, a1 + segs, a0 + segs))
        P.append(o + a * prof[0][1])
        P.append(o + a * prof[-1][1])
        c0, c1 = n * segs, n * segs + 1
        F += [((i + 1) % segs, i, c0) for i in range(segs)]
        t0 = (n - 1) * segs
        F += [(t0 + i, t0 + (i + 1) % segs, c1) for i in range(segs)]
        self.add(P, F, mat)

    def tube(self, pts, r, mat, segs=12):
        pts = [np.asarray(p, np.float64) for p in pts]
        for i in range(len(pts) - 1):
            self.cyl(pts[i], pts[i + 1], r, mat, segs=segs)
            if 0 < i:
                self.sphere(pts[i], r * 1.02, mat, 8, 6)

    def sphere(self, c, r, mat, su=14, sv=10, scale=(1, 1, 1)):
        prof = []
        for k in range(sv + 1):
            ph = -PI / 2 + PI * k / sv
            prof.append((math.cos(ph) * r, math.sin(ph) * r * scale[2]))
        self.lathe(prof, mat, o=c, segs=su)

    def torus(self, c, R, r, mat, axis=(0, 0, 1), sR=28, sr=8, arc=(0.0, 2 * PI)):
        u, v, a = frame(axis)
        c = np.asarray(c, np.float64)
        full = abs(arc[1] - arc[0] - 2 * PI) < 1e-6
        n = sR if full else sR + 1
        P = []
        for i in range(n):
            t = arc[0] + (arc[1] - arc[0]) * i / sR
            d = u * math.cos(t) + v * math.sin(t)
            for j in range(sr):
                s = 2 * PI * j / sr
                P.append(c + d * (R + r * math.cos(s)) + a * (r * math.sin(s)))
        F = []
        for i in range(sR if full else sR):
            i2 = (i + 1) % n
            if not full and i + 1 >= n:
                break
            for j in range(sr):
                a0 = i * sr + j
                a1 = i * sr + (j + 1) % sr
                b0 = i2 * sr + j
                b1 = i2 * sr + (j + 1) % sr
                F.append((a0, b0, b1, a1))
        if not full:
            F.append(tuple(range(sr - 1, -1, -1)))
            F.append(tuple((n - 1) * sr + j for j in range(sr)))
        self.add(P, F, mat)

    def shell(self, c, radii, th, ph, thick, mat, nu=10, nv=6, R=None):
        """Thick patch of an ellipsoid. th: azimuth range, ph: elevation range (radians)."""
        c = np.asarray(c, np.float64)
        P = []
        for layer in (1.0, 1.0 - thick / max(radii)):
            for i in range(nu + 1):
                t = th[0] + (th[1] - th[0]) * i / nu
                for j in range(nv + 1):
                    p = ph[0] + (ph[1] - ph[0]) * j / nv
                    q = V(math.cos(p) * math.cos(t) * radii[0], math.cos(p) * math.sin(t) * radii[1], math.sin(p) * radii[2]) * layer
                    P.append(q)
        P = np.array(P)
        if R is not None:
            P = P @ R.T
        P = P + c
        w = nv + 1
        n1 = (nu + 1) * w
        F = []
        for i in range(nu):
            for j in range(nv):
                a0 = i * w + j
                F.append((a0, a0 + w, a0 + w + 1, a0 + 1))
                b0 = n1 + a0
                F.append((b0, b0 + 1, b0 + w + 1, b0 + w))
        for i in range(nu):
            F.append((i * w, n1 + i * w, n1 + (i + 1) * w, (i + 1) * w))
            F.append((i * w + nv, (i + 1) * w + nv, n1 + (i + 1) * w + nv, n1 + i * w + nv))
        for j in range(nv):
            F.append((j, j + 1, n1 + j + 1, n1 + j))
            F.append((nu * w + j, n1 + nu * w + j, n1 + nu * w + j + 1, nu * w + j + 1))
        self.add(P, F, mat)

    def beam(self, p0, p1, w, mat, h=None):
        p0 = np.asarray(p0, np.float64)
        p1 = np.asarray(p1, np.float64)
        u, v, a = frame(p1 - p0)
        L = np.linalg.norm(p1 - p0)
        R = np.stack([u, v, a], 1)
        self.box((p0 + p1) / 2, (w, h or w, L), mat, R)

    def truss(self, p0, p1, w, mat, bays=6, r=0.12):
        p0 = np.asarray(p0, np.float64)
        p1 = np.asarray(p1, np.float64)
        u, v, a = frame(p1 - p0)
        L = np.linalg.norm(p1 - p0)
        cs = [u * w / 2 + v * w / 2, -u * w / 2 + v * w / 2, -u * w / 2 - v * w / 2, u * w / 2 - v * w / 2]
        for c in cs:
            self.cyl(p0 + c, p1 + c, r, mat, segs=5)
        for b in range(bays + 1):
            q = p0 + a * (L * b / bays)
            for k in range(4):
                self.cyl(q + cs[k], q + cs[(k + 1) % 4], r * 0.7, mat, segs=4, caps=False)
            if b < bays:
                q2 = p0 + a * (L * (b + 1) / bays)
                for k in range(4):
                    self.cyl(q + cs[k], q2 + cs[(k + 1) % 4], r * 0.6, mat, segs=4, caps=False)

    def piston(self, p0, p1, r, body='DH_Charcoal', rod='DH_Ivory'):
        p0 = np.asarray(p0, np.float64)
        p1 = np.asarray(p1, np.float64)
        mid = p0 + (p1 - p0) * 0.58
        self.cyl(p0, mid, r, body, segs=10)
        self.cyl(mid, p1, r * 0.55, rod, segs=8)
        self.sphere(p0, r * 1.25, 'DH_Bronze', 8, 6)
        self.sphere(p1, r * 1.1, 'DH_Bronze', 8, 6)
        self.torus(mid, r * 1.05, r * 0.18, 'DH_Bronze', axis=p1 - p0, sR=10, sr=5)

    def build(self, name):
        if name in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)
        me = bpy.data.meshes.new(name)
        Vv = np.array(self.v, np.float64)
        Vv[:, 1] *= -1.0
        me.from_pydata(Vv.tolist(), [], [tuple(reversed(f)) for f in self.f])
        for mn in self.mats:
            m = bpy.data.materials.get(mn) or bpy.data.materials.new(mn)
            me.materials.append(m)
        me.polygons.foreach_set('material_index', np.array(self.m, np.int32))
        me.update()
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        try:
            me.set_sharp_from_angle(angle=math.radians(40))
        except Exception as ex:
            log('sharp', ex)
        me.update()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        path = os.path.join(EXP, name + '.fbx')
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, mesh_smooth_type='FACE',
                                 bake_space_transform=True, add_leaf_bones=False, bake_anim=False, use_tspace=False)
        log(name, 'verts', len(self.v), 'faces', len(self.f), 'mats', self.mats)


# ============================================================== ruins
def ruin_tower():
    k = Kit()
    k.push(basis(0, 4.5, 2.0))
    k.lathe([(5.2, -3), (5.2, 1.2), (4.4, 1.6), (4.2, 9), (4.5, 9.4), (4.5, 10.6), (3.9, 11), (3.5, 22), (3.9, 22.5),
             (3.9, 24.5), (3.1, 25), (2.8, 31.5)], 'DH_Ivory', segs=10)
    k.lathe([(4.25, 12.5), (4.25, 15.5)], 'DH_Red', segs=10)
    k.lathe([(3.05, 26.2), (3.05, 27.4)], 'DH_Blue', segs=10)
    for i in range(10):                                   # buttress ribs at the base
        t = 2 * PI * i / 10 + 0.31
        k.box((math.cos(t) * 4.9, math.sin(t) * 4.9, 3.0), (1.3, 0.5, 8.0), 'DH_Gray', basis(math.degrees(t), -8, 0))
    # ring gantry with struts
    k.torus((0, 0, 17.5), 6.6, 0.28, 'DH_Bronze', sR=20, sr=6)
    k.torus((0, 0, 18.7), 6.6, 0.12, 'DH_Charcoal', sR=20, sr=5)
    for i in range(8):
        t = 2 * PI * i / 8
        d = V(math.cos(t), math.sin(t), 0)
        k.cyl(d * 3.8 + V(0, 0, 14.5), d * 6.6 + V(0, 0, 17.5), 0.16, 'DH_Charcoal', segs=5)
        k.cyl(d * 6.6 + V(0, 0, 17.5), d * 6.6 + V(0, 0, 18.7), 0.08, 'DH_Charcoal', segs=4)
    # service pipes climbing the stack
    k.tube([(4.6, 1.0, 0), (4.6, 1.0, 9), (4.1, 0.8, 11), (3.8, 0.7, 21), (4.4, 0.9, 23), (4.4, 0.9, 27)], 0.33, 'DH_Bronze', segs=8)
    k.tube([(-3.2, 3.5, 0), (-3.0, 3.3, 9.5), (-2.6, 2.9, 12), (-2.4, 2.6, 20)], 0.22, 'DH_Green', segs=8)
    # broken crown: tilted cap and exposed frame
    k.push(basis(20, 18, 9), (0.6, 0.3, 32.2))
    k.lathe([(3.4, 0), (3.6, 0.5), (3.0, 2.0), (1.4, 3.2), (0.5, 3.5)], 'DH_Green', segs=10)
    k.cyl((0, 0, 3.4), (0, 0, 8.5), 0.12, 'DH_Charcoal', segs=5)
    k.pop()
    for i in range(5):
        t = 2 * PI * i / 5 + 0.2
        k.cyl((math.cos(t) * 2.6, math.sin(t) * 2.6, 31), (math.cos(t) * 2.9, math.sin(t) * 2.9, 33.5 + (i % 2) * 1.3), 0.14, 'DH_Charcoal', segs=5)
    # hatch and plating at the base
    k.box((4.35, -1.6, 4.2), (0.35, 1.8, 2.6), 'DH_Blue', basis(-20, 0, 0))
    k.pop()
    # toppled debris around the foot
    k.cyl((7, -5, 0.2), (13, -7.5, 0.9), 1.1, 'DH_Ivory', segs=10)
    k.box((9, 6, 0.3), (5.0, 3.2, 0.5), 'DH_Gray', basis(30, 6, 10))
    k.build('SM_DH_Ruin_Tower')


def ruin_tank():
    k = Kit()
    k.push(basis(15, 8, -5), (0, 0, 4.2))
    k.sphere((0, 0, 0), 4.6, 'DH_Ivory', 18, 12)
    k.torus((0, 0, 0), 4.63, 0.22, 'DH_Red', sR=24, sr=6)
    k.torus((0, 0, 2.6), 3.83, 0.12, 'DH_Gray', sR=24, sr=5)
    k.lathe([(1.2, 4.3), (1.2, 5.0), (0.9, 5.2), (0.9, 5.8), (1.3, 5.9), (1.3, 6.1)], 'DH_Bronze', segs=10)
    for i in range(6):
        t = 2 * PI * i / 6
        d = V(math.cos(t), math.sin(t), 0)
        k.cyl(d * 3.6 + V(0, 0, -2.6), d * 5.6 + V(0, 0, -8.5), 0.26, 'DH_Charcoal', segs=6)
        k.cyl(d * 4.3 + V(0, 0, -1.2), d * 5.2 + V(0, 0, -7.0), 0.10, 'DH_Charcoal', segs=4)
    k.tube([(4.4, 0, -0.8), (6.2, 0, -1.0), (6.6, 0, -2.0), (6.6, 0.4, -8.5)], 0.38, 'DH_Bronze', segs=8)
    k.box((0, -4.5, 0.4), (1.6, 0.4, 2.0), 'DH_Blue')
    k.pop()
    k.build('SM_DH_Ruin_Tank')


def ruin_pipeline():
    k = Kit()
    z = 2.6
    segs = [((-24, 0, z), (-10, 0, z)), ((-9.4, 0, z), (4.6, 0.3, z - 0.2)), ((5.4, 0.4, z - 0.3), (17.5, 1.6, z - 2.4))]
    for i, (a, b) in enumerate(segs):
        k.cyl(a, b, 1.55, 'DH_Ivory' if i != 1 else 'DH_Green', segs=16)
        for p in (a, b):
            k.torus(p, 1.6, 0.26, 'DH_Bronze', axis=np.subtract(b, a), sR=16, sr=6)
        m = (np.add(a, b)) / 2
        k.torus(m, 1.58, 0.10, 'DH_Gray', axis=np.subtract(b, a), sR=16, sr=4)
    for x in (-21, -13, -5, 2):
        k.box((x, 0, 0.3), (1.2, 4.2, 1.6), 'DH_Gray')
        k.box((x, 1.75, 1.6), (0.9, 0.5, 2.6), 'DH_Charcoal')
        k.box((x, -1.75, 1.6), (0.9, 0.5, 2.6), 'DH_Charcoal')
    # broken, jagged mouth
    for i in range(9):
        t = 2 * PI * i / 9
        d = V(0, math.cos(t), math.sin(t)) * 1.5
        L = 0.6 + 1.6 * ((i * 7) % 5) / 5.0
        k.box(V(-24.0 - L / 2, 0, z) + d, (L, 0.95, 0.12), 'DH_Ivory', basis(0, 0, math.degrees(t) + 90))
    k.tube([(-16, 1.8, 2.0), (-16, 2.6, 2.4), (-16, 2.6, 4.4), (-8, 2.6, 4.4), (-8, 2.6, 3.0)], 0.2, 'DH_Red', segs=6)
    k.build('SM_DH_Ruin_Pipeline')


def ruin_bulkhead():
    k = Kit()
    k.push(basis(0, 0, -9))
    heights = [11, 12.5, 12, 9.5, 10, 6.5, 4.0, 2.2]
    for i, h in enumerate(heights):
        x = -12 + i * 3.4
        k.box((x, 0, h / 2 - 1.5), (3.3, 0.7, h), 'DH_Ivory' if i % 3 else 'DH_Gray')
        k.box((x - 1.7, 0.5, h / 2 - 1.5), (0.35, 1.5, h + 0.4), 'DH_Charcoal')
        if h > 8:
            k.torus((x, 0.4, 6.3), 0.95, 0.16, 'DH_Bronze', axis=(0, 1, 0), sR=14, sr=5)
            k.cyl((x, 0.2, 6.3), (x, 0.5, 6.3), 0.82, 'DH_Blue', segs=12)
    k.box((-3, 0.45, 2.2), (19, 0.25, 0.9), 'DH_Red')
    for i in range(4):                                   # leaning buttresses
        x = -11 + i * 6.5
        k.beam((x, 0.4, 7.5), (x, 5.2, -1.0), 0.55, 'DH_Charcoal')
    k.tube([(-13, 0.8, 9), (-6, 0.8, 9), (-5.5, 0.8, 8.2), (2, 0.8, 8.2)], 0.24, 'DH_Bronze', segs=6)
    k.pop()
    k.build('SM_DH_Ruin_Bulkhead')


def ruin_gantry():
    k = Kit()
    k.truss((-9, 0, -2), (-8, 0.5, 19), 2.2, 'DH_Charcoal', bays=7, r=0.14)
    k.truss((9, 0, -2), (9.6, -0.6, 13.5), 2.2, 'DH_Charcoal', bays=5, r=0.14)
    k.truss((-11, 0.5, 19.5), (7.5, -0.4, 16.2), 1.6, 'DH_Gray', bays=8, r=0.11)
    k.box((-8.2, 0.5, 20.3), (3.2, 3.0, 1.6), 'DH_Red', basis(0, 8, 0))
    k.cyl((-2.0, 0.2, 17.6), (-2.3, 0.2, 9.0), 0.05, 'DH_Charcoal', segs=4)
    k.torus((-2.3, 0.2, 8.4), 0.55, 0.12, 'DH_Bronze', axis=(0, 1, 0), sR=12, sr=5, arc=(PI * 0.2, PI * 1.6))
    k.lathe([(1.5, 0), (1.5, 0.3), (0.5, 0.5), (0.5, 1.1)], 'DH_Bronze', o=(-2.0, 0.2, 17.2), segs=10)
    k.box((9.3, -0.3, 14.2), (3.6, 3.2, 1.0), 'DH_Ivory', basis(0, -14, 5))
    k.build('SM_DH_Ruin_Gantry')


# ============================================================== buried machinery
def machine_leg(k, hip, knee, ankle, r, toe_dir=(1, 0, 0), shell='DH_Ivory'):
    hip, knee, ankle = [np.asarray(p, np.float64) for p in (hip, knee, ankle)]
    k.cyl(hip, knee, r, 'DH_Gray', r1=r * 0.8, segs=10)
    k.cyl(knee, ankle, r * 0.7, 'DH_Gray', r1=r * 0.5, segs=10)
    for p, rr in ((hip, r * 1.5), (knee, r * 1.25), (ankle, r * 0.95)):
        k.sphere(p, rr, 'DH_Bronze', 12, 8)
        k.torus(p, rr * 1.02, rr * 0.12, 'DH_Charcoal', axis=np.cross(knee - hip, ankle - knee) + V(0, 1e-3, 0), sR=14, sr=5)
    u, v, a = frame(knee - hip)
    k.piston(hip + u * r * 1.6 + a * r, knee + u * r * 1.2 - a * r * 0.5, r * 0.28)
    k.piston(knee - u * r * 1.2 + (ankle - knee) * 0.1, ankle - u * r * 0.9 - (ankle - knee) * 0.15, r * 0.22)
    # organic armour shell over the thigh
    mid = (hip + knee) / 2
    R = np.stack([u, v, a], 1)
    k.shell(mid + v * r * 0.3, (r * 2.0, r * 2.2, np.linalg.norm(knee - hip) * 0.56), (0.2, PI - 0.2), (-1.1, 1.1), r * 0.25, shell, nu=8, nv=7, R=R)
    # three-toed foot
    td = np.asarray(toe_dir, np.float64)
    for ang in (-35, 0, 35, 180):
        d = basis(ang) @ td
        L = r * (3.4 if ang != 180 else 2.0)
        k.cyl(ankle, ankle + d * L + V(0, 0, -r * 0.5), r * 0.45, 'DH_Ivory', r1=r * 0.25, segs=8)
        k.sphere(ankle + d * L + V(0, 0, -r * 0.5), r * 0.33, 'DH_Charcoal', 8, 6)


def machine_carcass():
    k = Kit()
    k.push(basis(0, -6, 11))
    L = 58.0
    # spine and rib hoops (the visible skeleton)
    k.tube([(-L / 2, 0, 6.5), (-12, 0, 8.2), (6, 0, 8.6), (L / 2 - 6, 0, 6.2), (L / 2, 0, 4.0)], 0.75, 'DH_Charcoal', segs=10)
    for i in range(13):
        x = -L / 2 + 3 + i * 4.3
        w = 8.6 * math.sin(PI * (i + 1.2) / 15.0) ** 0.7 + 1.5
        h = 7.4 * math.sin(PI * (i + 1.2) / 15.0) ** 0.6 + 1.2
        k.push(basis(0, 0, 0), (x, 0, 1.0))
        k.torus((0, 0, 0), 1.0, 0.045, 'DH_Gray', axis=(1, 0, 0), sR=18, sr=5, arc=(-0.25, PI + 0.25))
        # scale the unit hoop: emulate with cylinders along an ellipse
        k.pop()
        pts = []
        for j in range(13):
            t = -0.3 + (PI + 0.6) * j / 12
            pts.append((x, math.cos(t) * w, 1.0 + math.sin(t) * h))
        for j in range(12):
            k.cyl(pts[j], pts[j + 1], 0.24, 'DH_Gray', segs=6)
    for s in (-1, 1):
        k.tube([(-L / 2 + 4, s * 5.2, 2.5), (-8, s * 9.2, 3.2), (10, s * 9.0, 3.0), (L / 2 - 6, s * 4.2, 2.2)], 0.38, 'DH_Bronze', segs=8)
    # asymmetric organic hull plates with gaps
    plates = [(-17, (0.15, 1.35), (0.1, 1.25), 'DH_Ivory'), (-17, (1.75, 2.9), (0.25, 1.3), 'DH_Ivory'),
              (-2, (0.05, 1.25), (0.0, 1.3), 'DH_Red'), (-2, (1.5, 2.3), (0.55, 1.35), 'DH_Ivory'),
              (13, (0.3, 1.5), (0.35, 1.3), 'DH_Ivory'), (13, (1.9, 3.0), (-0.05, 1.2), 'DH_Blue'),
              (23, (0.5, 2.6), (0.5, 1.35), 'DH_Green')]
    for (x, th, ph, m) in plates:
        k.shell((x, 0, 1.0), (9.5, 10.4, 9.3), th, ph, 0.35, m, nu=10, nv=7, R=basis(90, 0, 0) @ basis(0, 0, 0))
    # bow: blunt organic prow with a broken sensor mast
    k.shell((L / 2 - 9, 0, 1.5), (12, 7.5, 7.0), (-0.9, 0.9), (0.05, 1.2), 0.4, 'DH_Ivory', nu=10, nv=7)
    k.cyl((L / 2 - 4, 1.5, 6.5), (L / 2 + 5, 3.5, 12.5), 0.22, 'DH_Charcoal', segs=6)
    k.lathe([(0.2, 0), (1.3, 0.4), (1.5, 0.9), (0.3, 1.2)], 'DH_Bronze', o=(L / 2 + 5, 3.5, 12.5), segs=10, axis=(0.6, 0.2, 0.7))
    # exhaust stacks, engine block
    for i in range(3):
        k.lathe([(1.0, 0), (1.0, 5.5 - i), (1.25, 5.8 - i), (1.25, 6.6 - i)], 'DH_Charcoal', o=(-L / 2 + 7 + i * 2.8, -2.5, 6.0), segs=10, axis=(-0.25, -0.1, 1))
    k.box((-L / 2 + 10, 1.5, 5.0), (9, 6, 4.5), 'DH_Gray', basis(0, 4, 0))
    k.lathe([(2.3, 0), (2.5, 0.5), (2.5, 3.5), (2.1, 4.0)], 'DH_Bronze', o=(-L / 2 + 3, 2.0, 3.5), segs=12, axis=(-1, 0, 0.15))
    # turret ring toppled on the back
    k.torus((4, -1.5, 9.6), 4.2, 0.5, 'DH_Bronze', axis=(0.15, -0.25, 1), sR=22, sr=6)
    k.lathe([(3.9, 0), (3.6, 1.2), (2.2, 2.0)], 'DH_Ivory', o=(4, -1.5, 9.7), segs=14, axis=(0.15, -0.25, 1))
    k.cyl((5.5, -2.3, 11.0), (16.5, -6.5, 13.2), 0.55, 'DH_Charcoal', r1=0.4, segs=8)
    k.pop()
    # one great leg still reaching out of the sand, one collapsed
    machine_leg(k, (-6, -9.5, 6.5), (-10, -19, 14.5), (-13.5, -26, 1.5), 1.25, toe_dir=(-0.3, -0.95, 0))
    machine_leg(k, (14, 9.5, 4.0), (22, 15, 6.5), (30, 17, 0.4), 1.1, toe_dir=(0.95, 0.3, 0), shell='DH_Red')
    k.build('SM_DH_Machine_Carcass')


def machine_wheel():
    k = Kit()
    k.push(basis(20, 62, 0), (0, 0, 1.2))
    k.torus((0, 0, 0), 3.4, 0.55, 'DH_Charcoal', sR=26, sr=8)
    k.torus((0, 0, 0), 2.6, 0.22, 'DH_Bronze', sR=22, sr=6)
    k.lathe([(0.9, -0.7), (1.1, -0.5), (1.1, 0.5), (0.7, 0.8), (0.3, 0.9)], 'DH_Red', segs=12)
    for i in range(7):
        t = 2 * PI * i / 7
        k.box((math.cos(t) * 1.9, math.sin(t) * 1.9, 0), (2.2, 0.5, 0.35), 'DH_Ivory', basis(math.degrees(t), 0, 0))
    for i in range(18):
        t = 2 * PI * i / 18
        k.box((math.cos(t) * 3.95, math.sin(t) * 3.95, 0), (0.55, 0.7, 0.9), 'DH_Charcoal', basis(math.degrees(t), 0, 0))
    k.pop()
    k.build('SM_DH_Machine_Wheel')


def machine_leg_lone():
    k = Kit()
    machine_leg(k, (0, 0, -1.0), (2.5, 0.8, 7.5), (7.5, 1.5, 12.0), 0.9, toe_dir=(0.8, 0.1, 0.55))
    k.sphere((0, 0, -0.5), 2.4, 'DH_Ivory', 14, 10, scale=(1, 1, 0.6))
    k.build('SM_DH_Machine_Leg')


# ============================================================== city
def city_tower(name, H, seed, style=0):
    r = np.random.default_rng(seed)
    k = Kit()
    R0 = H * (0.075 + 0.03 * r.random())
    prof = [(R0 * 1.7, -20), (R0 * 1.6, 0), (R0 * 1.15, H * 0.05)]
    z = H * 0.05
    rr = R0
    k_bulbs = []
    while z < H * 0.82:
        seg = H * (0.07 + 0.10 * r.random())
        kind = r.integers(0, 4)
        if kind == 0:                                  # plain shaft with a ledge
            prof += [(rr, z + seg * 0.9), (rr * 1.18, z + seg * 0.93), (rr * 1.18, z + seg)]
        elif kind == 1:                                # bulb
            for j in range(1, 7):
                t = j / 6.0
                prof.append((rr * (1 + 0.75 * math.sin(PI * t) ** 1.3), z + seg * t))
            k_bulbs.append((z + seg * 0.5, rr * 1.75))
        elif kind == 2:                                # disc platform
            prof += [(rr, z + seg * 0.4), (rr * 2.3, z + seg * 0.48), (rr * 2.4, z + seg * 0.56), (rr * 0.95, z + seg * 0.7), (rr * 0.9, z + seg)]
        else:                                          # waist
            prof += [(rr * 0.7, z + seg * 0.5), (rr * 0.85, z + seg)]
        z += seg
        rr *= 0.80 + 0.16 * r.random()
    prof += [(rr * 1.35, z + H * 0.02), (rr * 0.6, z + H * 0.06), (rr * 0.12, H * 0.97), (0.02 * R0, H)]
    k.lathe(prof, 'DH_Stone', segs=18)
    for (bz, br) in k_bulbs:
        k.torus((0, 0, bz), br * 1.0, br * 0.07, 'DH_Teal', sR=18, sr=5)
    k.lathe([(R0 * 1.62, 2), (R0 * 1.62, H * 0.03)], 'DH_Teal', segs=18)
    # asymmetric side pods on struts, fins, antenna
    for i in range(int(r.integers(1, 4))):
        t = r.random() * 2 * PI
        hz = H * (0.25 + 0.5 * r.random())
        d = V(math.cos(t), math.sin(t), 0)
        pr = R0 * (0.35 + 0.4 * r.random())
        c = d * (R0 * 1.3 + pr * 1.6) + V(0, 0, hz)
        k.lathe([(pr * 0.3, -pr * 1.6), (pr, -pr * 0.6), (pr * 1.05, pr * 0.5), (pr * 0.5, pr * 1.5), (pr * 0.08, pr * 2.6)], 'DH_Ivory', o=c, segs=12)
        k.cyl(d * R0 * 0.3 + V(0, 0, hz - pr), c - V(0, 0, pr * 0.3), pr * 0.16, 'DH_Stone', segs=6)
        k.cyl(d * R0 * 0.3 + V(0, 0, hz + pr * 1.5), c + V(0, 0, pr * 0.6), pr * 0.10, 'DH_Stone', segs=6)
    if style == 1:
        for i in range(3):
            t = 2 * PI * i / 3 + 0.4
            k.box((math.cos(t) * R0 * 1.5, math.sin(t) * R0 * 1.5, H * 0.18), (R0 * 2.2, R0 * 0.18, H * 0.36), 'DH_Stone', basis(math.degrees(t), 0, 0))
    k.cyl((R0 * 0.2, 0, H * 0.9), (R0 * 0.9, R0 * 0.4, H * 1.06), R0 * 0.03, 'DH_Charcoal', segs=5)
    k.build(name)


def city_dome():
    k = Kit()
    R = 150.0
    prof = [(R * 1.05, -20), (R * 1.05, 14), (R * 1.0, 18)]
    for j in range(1, 10):
        t = j / 10.0 * PI / 2
        prof.append((R * math.cos(t), 18 + R * 0.62 * math.sin(t)))
    prof += [(R * 0.16, 18 + R * 0.63), (R * 0.16, 18 + R * 0.72), (R * 0.05, 18 + R * 0.95)]
    k.lathe(prof, 'DH_Stone', segs=28)
    for i in range(14):
        t = 2 * PI * i / 14
        pts = []
        for j in range(8):
            s = j / 7.0 * PI / 2 * 0.95
            pts.append((math.cos(t) * R * math.cos(s) * 1.01, math.sin(t) * R * math.cos(s) * 1.01, 18 + R * 0.62 * math.sin(s) * 1.01))
        for j in range(7):
            k.cyl(pts[j], pts[j + 1], 3.2, 'DH_Teal', segs=5)
    k.torus((0, 0, 17), R * 1.06, 4.0, 'DH_Ivory', sR=32, sr=6)
    k.build('SM_DH_City_Dome')


def city_wall():
    k = Kit()
    Lw = 520.0
    k.box((0, 0, 14), (Lw, 26, 68), 'DH_Stone', basis(0, 0, 0))
    k.box((0, -3, 50), (Lw, 22, 5), 'DH_Ivory')
    for i in range(14):
        x = -Lw / 2 + 20 + i * 37
        k.box((x, -17, 8), (11, 12, 56), 'DH_Stone', basis(0, 0, -9))
        k.lathe([(6, 0), (6.5, 3), (5, 8), (1.2, 15), (0.3, 24 + (i * 7) % 11)], 'DH_Teal' if i % 3 == 0 else 'DH_Ivory', o=(x + 16, -2, 52), segs=10)
        k.cyl((x - 8, -14.5, 30), (x + 22, -14.5, 30), 1.8, 'DH_Bronze', segs=8)
    k.build('SM_DH_City_Wall')


def city_gate():
    k = Kit()
    # two unequal organic pylons
    for (y, H, lean, m) in ((-62, 150.0, 2.0, 'DH_Stone'), (58, 118.0, -3.0, 'DH_Stone')):
        k.push(basis(0, 0, lean), (0, y, 0))
        w = 26.0
        prof = [(w * 1.25, -20), (w * 1.2, 0), (w * 0.95, H * 0.08), (w * 0.9, H * 0.42), (w * 1.05, H * 0.45), (w * 1.05, H * 0.5),
                (w * 0.78, H * 0.54), (w * 0.72, H * 0.74), (w * 0.95, H * 0.80), (w * 0.9, H * 0.86), (w * 0.45, H * 0.93), (w * 0.1, H * 1.0)]
        k.lathe(prof, m, segs=12, squash=0.72)
        k.lathe([(w * 1.07, H * 0.455), (w * 1.07, H * 0.495)], 'DH_Teal', segs=12, squash=0.72)
        k.lathe([(w * 0.97, H * 0.805), (w * 0.97, H * 0.855)], 'DH_Red', segs=12, squash=0.72)
        for i in range(5):
            k.box((w * 0.98 * (1 if i % 2 else -1) * 0.0, 0, H * (0.12 + 0.06 * i)), (w * 1.95, w * 0.5, H * 0.012), 'DH_Ivory')
        k.cyl((0, 0, H), (4, 0, H * 1.16), 0.9, 'DH_Charcoal', segs=6)
        k.pop()
    # the great suspended ring: the landmark
    k.torus((0, -2, 92), 44.0, 5.2, 'DH_Ivory', axis=(1, 0, 0), sR=40, sr=10)
    k.torus((2.0, -2, 92), 36.5, 2.0, 'DH_Teal', axis=(1, 0, 0), sR=40, sr=6)
    k.torus((0, -2, 92), 50.5, 1.2, 'DH_Bronze', axis=(1, 0, 0), sR=40, sr=6, arc=(-0.4, PI + 0.4))
    for i in range(12):
        t = 2 * PI * i / 12 + 0.26
        d = V(0, math.cos(t), math.sin(t))
        k.box(V(0, -2, 92) + d * 44, (13, 5.5, 9), 'DH_Stone', basis(0, 0, math.degrees(t) - 90))
    for i in range(6):                                  # spokes to a hub, some missing
        if i in (2,):
            continue
        t = 2 * PI * i / 6 + 0.5
        d = V(0, math.cos(t), math.sin(t))
        k.cyl(V(1, -2, 92) + d * 7, V(1, -2, 92) + d * 39, 1.1, 'DH_Bronze', segs=6)
    k.lathe([(2, -4), (8, -3), (9, 0), (8, 3), (2, 4)], 'DH_Red', o=(1, -2, 92), segs=14, axis=(1, 0, 0))
    # cables from the pylons
    for (y, z) in ((-62, 138), (58, 108)):
        for dz in (0, -22):
            k.cyl((0, y * 0.92, z + dz), (0, -2 + (44 if y > 0 else -44) * 0.9, 92 + 18 + dz * 0.4), 0.45, 'DH_Charcoal', segs=5)
    # threshold: door frame with ribs, steps
    k.box((0, -2, 19), (20, 62, 6), 'DH_Stone')
    for i in range(9):
        y = -30 + i * 7
        k.box((1, y, 8), (16, 1.6, 22), 'DH_Charcoal' if i % 2 else 'DH_Teal')
    for i in range(5):
        k.box((-14 - i * 7, -2, -1.0 - i * 0.2 + (4 - i) * 1.4 - 4), (8, 90 + i * 14, 3), 'DH_Stone')
    # machinery clinging to the left pylon
    k.lathe([(6, 0), (9, 3), (9, 16), (5, 20)], 'DH_Green', o=(-22, -74, 40), segs=12, axis=(-0.5, -0.4, 0.75))
    k.tube([(-18, -70, 36), (-25, -80, 24), (-25, -82, 0)], 2.0, 'DH_Bronze', segs=8)
    k.build('SM_DH_City_Gate')


def sky_dome():
    k = Kit()
    k.sphere((0, 0, 0), 1.0, 'DH_Sky', 48, 24)
    name = 'SM_DH_SkyDome'
    k.build(name)


def run():
    try:
        for ob in list(bpy.data.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        t0 = time.time()
        ruin_tower(); ruin_tank(); ruin_pipeline(); ruin_bulkhead(); ruin_gantry()
        machine_carcass(); machine_wheel(); machine_leg_lone()
        for i, (H, seed, st) in enumerate([(260, 11, 0), (410, 12, 1), (330, 13, 0), (190, 14, 1), (520, 15, 0), (150, 16, 0)]):
            city_tower('SM_DH_City_Tower%s' % 'ABCDEF'[i], H, seed, st)
        city_dome(); city_wall(); city_gate(); sky_dome()
        log('ALL DONE', time.time() - t0)
    except Exception:
        import traceback
        log('ERROR', traceback.format_exc())


run()
