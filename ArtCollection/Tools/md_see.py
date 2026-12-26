"""md_see.py : the last blow between two machines, without the game. Moves both as DHMechExecution, DHMechFists and ADHCastellan::Pose do, from Content/.../mechduel.json,
says how far hand and weapon miss what they hold on to, and draws a sheet: what the pilot sees from the side the camera takes.
    run.ps1 md_see.py "Castellan,Tollkeeper <folder> [yaw]"        the victim of each as in dh_execute_test. The legs are only bent along, not walked."""
import bpy, json, os, sys
import numpy as np
A = [a for a in sys.argv[sys.argv.index('--') + 1:] if not a.endswith(('.log', '.py'))]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mechends as me_
D = json.load(open(os.path.join(HERE, '..', '..', 'Content', 'DragonsHeaven', 'Data', 'mechduel.json')))
FOE = dict(Castellan='Tollkeeper', Tollkeeper='Carillon', Carillon='Tollkeeper', Courser='Theodolite', Thresher='Castellan', Theodolite='Courser')
v = lambda *a: np.array(a, float)
unit = lambda a: a / max(np.linalg.norm(a), 1e-9)
S, W, I, O, L = me_.SEIZE, me_.WRENCH, me_.IN, me_.OUT, me_.LONG


def rot(p, y, r):
    """FRotator, as a matrix for columns"""
    p, y, r = np.radians([p, y, r])
    sp, cp, sy, cy, sr, cr = np.sin(p), np.cos(p), np.sin(y), np.cos(y), np.sin(r), np.cos(r)
    return np.array([[cp * cy, cp * sy, sp], [sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp], [-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp]]).T


def basis(x, y):
    x = unit(x); z = unit(np.cross(x, y)); return np.stack([x, np.cross(z, x), z], 1)


def between(a, b):
    c, k = float(a @ b), np.cross(a, b)
    if c < -.9999: return -np.eye(3)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + K + K @ K / (1 + c)


def part(R, k):
    """so much of a turn"""
    a = np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))
    if a < 1e-5 or k >= 1: return R
    n = v(R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]) / (2 * np.sin(a))
    K = np.array([[0, -n[2], n[1]], [n[2], 0, -n[0]], [-n[1], n[0], 0]])
    return np.eye(3) + np.sin(a * k) * K + (1 - np.cos(a * k)) * K @ K


def track(rows, x):
    T = [r[0] for r in rows]; Y = np.array([(list(r[1:]) + [0, 0, 0])[:max(3, len(r) - 1)] for r in rows], float)
    if len(T) == 1 or x <= T[0]: return Y[0]
    if x >= T[-1]: return Y[-1]
    i = next(k for k in range(len(T) - 1) if x <= T[k + 1])
    sl = lambda k: (Y[k + 1] - Y[k]) / max(T[k + 1] - T[k], 1e-4)
    def tan(k):
        if k in (0, len(T) - 1): return np.zeros(Y.shape[1])
        a, b = sl(k - 1), sl(k)
        return np.where(a * b <= 0, 0, 2 * a * b / np.where(a + b == 0, 1, a + b))
    h = max(T[i + 1] - T[i], 1e-4); s = (x - T[i]) / h
    return Y[i] * (1 + 2 * s) * (1 - s) ** 2 + tan(i) * h * s * (1 - s) ** 2 + Y[i + 1] * s * s * (3 - 2 * s) + tan(i + 1) * h * s * s * (s - 1)


class Mach:
    def __init__(m, name):
        m.name = name
        m.B = json.load(open(os.path.join(HERE, '..', 'Mecha', 'Exports', f'SK_{name}.json')))['bones']
        was = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=os.path.join(HERE, '..', 'Mecha', 'Exports', f'SK_{name}_LOD2.fbx'))
        new = [o for o in bpy.data.objects if o not in was]
        V, G, m.F, n0 = [], [], [], 0
        for o in new:
            o.hide_render = True
            if o.type != 'MESH': continue
            me = o.data; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
            M = np.array(o.matrix_world); co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
            nm = [g.name for g in o.vertex_groups]
            G += [nm[max(q.groups, key=lambda g: g.weight).group] if q.groups else 'root' for q in me.vertices]
            m.F += [[i + n0 for i in p.vertices] for p in me.polygons]
            V.append(co); n0 += len(co)
        m.V = np.concatenate(V) * 100; m.V[:, 1] *= -1
        G = np.array(G); m.idx = {b: np.where(G == b)[0] for b in set(G)}
        m.body = 'pelvis' if 'pelvis' in m.B else 'hull'
        m.pv = v(*m.B[m.body]['at'])
        m.book = D['Books'][name]
        m.leg = {b: any(k in m.chain(b) for k in m.B if k.startswith('thigh')) for b in m.idx}
        m.M = {}
    def at(m, b): return v(*m.B[b]['at'])
    def chain(m, b):
        out = []
        while b: out.append(b); b = m.B.get(b, {}).get('parent')
        return out
    def set(m, b, R, off=0): m.M[b] = (R, np.zeros(3) + off)
    def add(m, b, R):
        if b in m.B:
            q, o = m.M.get(b, (np.eye(3), np.zeros(3))); m.M[b] = (q @ R, o)
    def delta(m, b):
        """rotation and place of all that has moved it"""
        R, t = np.eye(3), np.zeros(3)
        while b:
            if b in m.M:
                q, o = m.M[b]; h = m.at(b); u = h - q @ h + o
                R, t = q @ R, q @ t + u
            b = m.B.get(b, {}).get('parent')
        return R, t
    def pt(m, b, p):
        R, t = m.delta(b); return R @ p + t
    def carry(m, off, turn): m.set(m.body, rot(*turn), off)
    def bend(m, up, lo, ha, goal, pole):
        R, t = m.delta(m.B[up]['parent']); H, K, E = m.at(up), m.at(lo), m.at(ha)
        a, b = np.linalg.norm(K - H), np.linalg.norm(E - K); full = a + b
        to = R.T @ (goal - t) - H; way = unit(to); d = np.clip(np.linalg.norm(to), abs(a - b) + full * .12, full * .995)
        q = R.T @ pole; off = unit(q - way * (q @ way)); r0 = unit(E - H); b0 = (K - H) - r0 * ((K - H) @ r0); b0 = unit(b0) if np.linalg.norm(b0) > .1 else v(0, 0, -1)
        al = (a * a + d * d - b * b) / (2 * d); K1 = H + way * al + off * np.sqrt(max(a * a - al * al, 0))
        U = basis(K1 - H, off) @ basis(K - H, b0).T; Lw = basis(H + way * d - K1, off) @ basis(E - K, b0).T
        m.set(up, U); m.set(lo, U.T @ Lw)
    def fists(m, mv, x, bent=np.zeros(3), holds=None, short=None, into=None):
        tr, bk = mv['Tracks'], m.book
        g = lambda c: track(tr[c], x) if c in tr else None
        for b in bk['Trunk']: m.add(b, rot(*(((g('chest') if 'chest' in tr else 0) + bent) / len(bk['Trunk']))))
        for c in tr:
            if c.startswith('bone:'): m.add(c[5:], rot(*g(c)[:3]))
        for l in bk['Limbs']:
            n = l['Name']; hold, at, tool = 0, None, False
            for w in (0, 1):
                if holds and n == (mv['Limb'] if w or not mv.get('SetupLimb') else mv['SetupLimb']) and holds[w][0] > hold: hold, at, tool = holds[w][0], holds[w][1], bool(w)
            if n not in tr and hold <= 0: continue
            up, lo, ha, gr = l['Upper'], l['Lower'], l['Hand'], l.get('Grip', l['Hand'])
            P, t = m.delta(m.B[up]['parent']); H, K, E = m.at(up), m.at(lo), m.at(ha); full = np.linalg.norm(K - H) + np.linalg.norm(E - K)
            sh, wr, el = P @ H + t, m.pt(ha, E), m.pt(lo, K)
            goal = sh + g(n)[:3] * full if n in tr else wr
            pole = unit(g(n + '.pole')[:3]) if n + '.pole' in tr else unit(el - (sh + wr) / 2)
            m.bend(up, lo, ha, goal, pole)
            if n + '.turn' in tr: m.add(ha, rot(*g(n + '.turn')[:3]))
            kn = v(*l['Knuckle'])
            def aim():
                if n + '.point' not in tr: return
                Q = m.delta(ha)[0]; Ab = m.delta(m.B[ha]['parent'])[0]
                to = unit(g(n + '.point')[:3]); to = unit(to + (into - to) * hold) if tool and into is not None else to
                m.set(ha, Ab.T @ between(unit(Q @ (kn - E)), to) @ Q)
            aim()
            if hold > .001:
                for i in range(3):
                    goal = goal + (at - m.pt(gr, kn)) * hold; m.bend(up, lo, ha, goal, pole); aim()
                if hold > .6: short(tool, np.linalg.norm(goal - sh) - full * mv['Stretch'][tool], np.linalg.norm(at - m.pt(gr, kn)) if hold > .98 else 0, np.linalg.norm(goal - sh) / full)
    def sword(m, k, bent=np.zeros(3), holds=None, short=None, stretch=(1, 1)):
        way0, edge0, fist0 = v(-.7998, -.02, -.5999), v(.5997, .01499, -.8001), v(125, -184, 650)
        m.set('chest', rot(*bent) @ np.eye(3) if 0 else rot(bent[0] + k[12], bent[1] + k[11], bent[2] + k[13]))
        q = k[3:7] / np.linalg.norm(k[3:7]); x, y, z, w = q
        Sq = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        C, t = m.delta('chest'); fist = k[:3].copy(); al = Sq @ way0; ed = Sq @ edge0; loc = lambda p: C.T @ (p - t)
        if holds and holds[1][0] > 0:
            to = loc(holds[1][1]); f = (to - fist) @ al; mv_ = to - (fist + al * f); n = np.linalg.norm(mv_); fist = fist + mv_ * min(1, 280 / max(n, 1e-6)) * holds[1][0]
            if holds[1][0] > .6: short(True, f - stretch[1] * 326, max(n - 280, 0), f / 326)
        for s, side in enumerate('LR'):
            up, lo, ha = 'upperarm_' + side, 'forearm_' + side, 'hand_' + side; H, K, E = m.at(up), m.at(lo), m.at(ha)
            hx = basis(v(.9648, 0, .2631), v(.2629, .04381 * (1 if s else -1), -.9638)); Hd = basis(al, ed) @ hx.T; grip = v(56.01, 242.1 * (1 if s else -1), 447.3)
            on = fist + al * (0 if s else -80) - Hd @ (grip - E); gr = k[9] if s else k[7]
            goal, pole = (on, v(-.35, .8, -.75)) if s else (E + (k[19:22] - E) * k[18], v(-1, -.25, -.1) * (1 - k[18]) + k[22:25] * k[18])
            if not s and holds and holds[0][0] > 0:
                at = loc(holds[0][1]); palm = at - unit(at - H) * 75; goal = goal + (palm - goal) * holds[0][0]; full = np.linalg.norm(K - H) + np.linalg.norm(E - K); far = np.linalg.norm(palm - H)
                if holds[0][0] > .6: short(False, far - full * stretch[0], max(far - full, 0) if holds[0][0] > .98 else 0, far / full)
            if not s and gr > 0: goal = goal * (1 - gr) + on * gr
            m.bend(up, lo, ha, C @ goal + t, C @ unit(pole))
            if gr > .5: m.set(ha, (m.delta(m.B[ha]['parent'])[0]).T @ C @ Hd)
        m.steel = (C @ Sq, C @ (fist - Sq @ fist0) + t)
    def verts(m):
        P = m.V.copy(); BR, Bt = m.delta(m.body)
        for b, i in m.idx.items():
            if m.leg[b]:
                w = np.clip((m.V[i, 2] - 60) / (m.pv[2] - 60), 0, 1)[:, None]; P[i] = m.V[i] * (1 - w) + (m.V[i] @ BR.T + Bt) * w
            elif m.name == 'Castellan' and 'sword' in m.chain(b): P[i] = m.V[i] @ m.steel[0].T + m.steel[1]
            else: R, t = m.delta(b); P[i] = m.V[i] @ R.T + t
        return P


def keys(mv, x):
    K = [mv['Keys'][i:i + 26] for i in range(0, len(mv['Keys']), 26)]
    return track([tuple(k) for k in K], x)


def you01(c, mv):
    T = [0, mv['Setup'], mv['Turned'], mv['Kill'], mv['Yank'], 1]; return float(np.interp(c, T[1:], [0, .2, .45, .65, 1]))


def film(an, vn, out, yaw):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    a, b = Mach(an), Mach(vn); mv = a.book['Moves']['execute']; end = b.book['Moves']['ended']; tr = mv['Tracks']; g = lambda c, x: track(tr[c], x)
    limb = lambda n: next(l for l in a.book['Limbs'] if l['Name'] == n)
    if an == 'Castellan':
        side = -1; seen = 1; beg = [a.at('upperarm_L'), keys(mv, mv['Kill'])[:3]]; ln = lambda s: np.linalg.norm(a.at('forearm_' + s) - a.at('upperarm_' + s)) + np.linalg.norm(a.at('hand_' + s) - a.at('forearm_' + s))
        reach = [ln('L') * mv['Stretch'][0] + 75, 300]
    else:
        l0, l1 = limb(mv.get('SetupLimb') or mv['Limb']), limb(mv['Limb']); side, seen = l0['Side'], mv.get('View') or l1['Side']; beg, reach = [], []
        for l, s in ((l0, 0), (l1, 1)):
            H, K, E = a.at(l['Upper']), a.at(l['Lower']), a.at(l['Hand']); beg.append(H); reach.append((np.linalg.norm(K - H) + np.linalg.norm(E - K)) * mv['Stretch'][s] + np.linalg.norm(v(*l['Knuckle']) - E) * .85)
    def posed(m, tb, p, hip, lean, chest):
        if tb and tb != m.body: p = m.at(tb) + rot(*chest) @ (p - m.at(tb))
        return m.pv + rot(*lean) @ (p - m.pv) + hip
    for w, c in ((0, mv['Setup']), (1, mv['Kill'])):
        if an == 'Castellan': k = keys(mv, c); beg[w] = posed(a, 'chest', beg[w], v(k[14], 0, k[15]), (k[17], k[16], 0), (k[12], k[11], k[13]))
        else: tk = a.book['Trunk']; beg[w] = posed(a, tk[len(tk) // 2] if tk else None, beg[w], g('hip', c)[:3], g('lean', c)[:3], g('chest', c)[:3] if 'chest' in tr else np.zeros(3))
    both = g('grip', mv['Kill'])[0] > .5
    def spot(w):
        P = D['Points'][vn]['Core' if w else mv.get('Bite', 'Shoulder') + ('.L' if side > 0 else '.R')]; hi, lo = P[0], P[-1]
        k = np.clip((hi[3] - (beg[w][2] + mv.get('High', [0, -60])[w])) / max(hi[3] - lo[3], 1), 0, 1) if len(P) > 1 else 0
        return hi[0], v(*hi[1:]) * (1 - k) + v(*lo[1:]) * k
    far = []
    for w in (0, 1):
        q, p = spot(w); r = reach[w]
        if w: p = posed(b, q, p, g('you.hip', mv['Kill'])[:3] * b.pv[2] / 600, g('you.lean', mv['Kill'])[:3], g('you.chest', mv['Kill'])[:3])
        lev = np.sqrt(max(r * r - (p[2] - beg[w][2]) ** 2 - (-p[1] - beg[w][1]) ** 2, (r * .35) ** 2)); far.append(beg[w][0] + lev + p[0] - (mv['Depth'] * (unit(v(lev, 0, p[2] - beg[w][2])) if not any(mv.get('Drive', [1])) else unit(v(*mv.get('Drive', [1, 0, 0]))))[0] if w else 0))
        if w: thrust = unit(v(lev, 0, p[2] - beg[w][2]))
    need, gaps, now = list(far), [0., 0.], [0.]; dt = 1 / 60
    say = []
    def short(w, by, miss, used):
        w = int(w); need[w] = float(np.clip(need[w] + (now[0] - by - need[w]) * (1 - np.exp(-14 * dt)), far[w] - 320, far[w] + 320)); gaps[w] = max(gaps[w], miss); say.append((w, miss, used))
    HALF = np.diag([-1., -1., 1.]); size = b.pv[2] / 600; auto = not any(mv.get('Drive', [1])); dv = thrust if auto else unit(v(*mv.get('Drive', [1, 0, 0]))); home = None; pics = []; lim = lambda c: 0 if c <= mv['Turned'] + (mv['Kill'] - mv['Turned']) * .35 else 1 if c >= mv['Kill'] else (lambda s: s * s * (3 - 2 * s))((c - mv['Turned'] - (mv['Kill'] - mv['Turned']) * .35) / ((mv['Kill'] - mv['Turned']) * .65))
    want = [.30, S, S + .3, W - .4, W, W + .3, I - .2, I, I + .15, I + .5, I + .74, O, O + .16, O + .45, O + .85, O + 1.4]; ax = far[0] * -1 - 0; lines = []
    for n in range(int(L / dt)):
        t = n * dt; c = t / L * (L / mv['Seconds']) if 0 else t / L
        b.M, a.M = {}, {}
        r = g('you.root', c); vp = v(r[0], r[1], 0) if t >= S else np.zeros(3)
        held = t >= S; kk = np.clip((t - S) / .16, 0, 1); kk = kk * kk * (3 - 2 * kk)
        hip, lean, ch = [g('you.' + z, c)[:3] * (kk if held else 0) for z in ('hip', 'lean', 'chest')]
        b.carry(hip * size + v(0, 0, -.08 * b.pv[2]) * (1 - kk if held else 1), lean)
        y = you01(c, mv)
        if vn == 'Castellan': b.sword(keys(end, y), ch)
        else: b.fists(end, y if held else 0, ch)
        world = lambda p: HALF @ p + vp
        G = g('grip', c); holds = []
        for w in (0, 1):
            bone, p = spot(w); q = world(b.pt(bone if bone in b.B else b.body, p)) + (dv * mv['Depth'] * G[2] if w else 0); holds.append([float(np.clip(G[w], 0, 1)), q])
        st = max(need[0] * (1 - lim(c)) + (min(need) if both else need[1]) * lim(c), 350); rt = g('root', c)
        if c >= mv['Yank']:
            home = ap if home is None else home; ap = home + v(rt[0], rt[1], 0)
        else:
            goal = vp + v(-(st - rt[0]), rt[1], 0) - (v(max(S - t, 0) * 2200, 0, 0)); ap = goal if n == 0 or t < S else ap + (goal - ap) * .5
        now[0] = vp[0] - ap[0] + rt[0]
        hl = [[h, q - ap] for h, q in holds]; say.clear()
        if an == 'Castellan':
            k = keys(mv, c); a.carry(v(k[14], 0, k[15] - .08 * a.pv[2]), (k[17], k[16], 0)); a.sword(k, holds=hl, short=short, stretch=mv['Stretch'])
        else:
            a.carry(g('hip', c)[:3] + v(0, 0, -.08 * a.pv[2]), g('lean', c)[:3]); a.fists(mv, c, holds=hl, short=short, into=dv if auto else None)
        if want and t >= want[0] - 1e-6:
            pics.append((want.pop(0), a.verts() + ap, b.verts() @ HALF.T + vp)); lines.append('%.2f: %.0f apart%s' % (t, vp[0] - ap[0], ''.join('; %s misses %.0f, arm %.2f' % (('hand', 'weapon')[w], ms, us) for w, ms, us in say)))
    print(f'{an} on {vn}: first guess {far[0]:.0f} {far[1]:.0f}, in the end {need[0]:.0f} {need[1]:.0f}; widest gap hand {gaps[0]:.0f}, weapon {gaps[1]:.0f}'); print('   ' + '\n   '.join(lines))
    # ---- the sheet: from the side the camera takes, right before its weapon
    th = np.radians(yaw) * 1; cols, wide, tall = 4, 2250, 1420; mats = []
    for n, (t, Pa, Pb) in enumerate(pics):
        mid = v((Pa[:, 0].mean() + Pb[:, 0].mean()) / 2, 0, 0)
        for P, F, col in ((Pa, a.F, (.80, .52, .30, 1)), (Pb, b.F, (.42, .55, .72, 1))):
            Q = P - mid; X = Q[:, 0] * np.sin(th) - seen * Q[:, 1] * np.cos(th); Y = -(Q[:, 0] * np.cos(th) * -1 + 0) * -1 - seen * Q[:, 1] * np.sin(th)
            X = X if seen > 0 else X
            me = bpy.data.meshes.new('p'); me.from_pydata(np.stack([X + (n % cols) * wide, Y, Q[:, 2] - (n // cols) * tall], 1).tolist(), [], F); o = bpy.data.objects.new('p', me); o.color = col; bpy.context.collection.objects.link(o)
        c_ = bpy.data.curves.new('t', 'FONT'); c_.body = f'{t:.2f}'; c_.size = 90; o = bpy.data.objects.new('t', c_); o.location = ((n % cols) * wide - 1050, -3000, -(n // cols) * tall + 1130); o.rotation_euler = (np.pi / 2, 0, 0); o.color = (0, 0, 0, 1); bpy.context.collection.objects.link(o)
    rows = -(-len(pics) // cols); c_ = bpy.data.cameras.new('c'); c_.type = 'ORTHO'; c_.clip_end = 1e5; c_.ortho_scale = cols * wide; cam = bpy.data.objects.new('c', c_); bpy.context.collection.objects.link(cam)
    cam.location = ((cols - 1) * wide / 2, -20000, tall / 2 - (rows - 1) * tall / 2 - 100); cam.rotation_euler = (np.pi / 2, 0, 0); s = bpy.context.scene; s.camera = cam
    s.render.engine = 'BLENDER_WORKBENCH'; s.display.shading.light = 'STUDIO'; s.display.shading.color_type = 'OBJECT'; s.display.shading.show_cavity = True; s.display.shading.show_object_outline = True; s.display.shading.background_type = 'VIEWPORT'; s.display.shading.background_color = (.8, .76, .68)
    s.render.resolution_x, s.render.resolution_y = 2000, int(2000 * rows * tall / (cols * wide)); s.render.image_settings.file_format = 'PNG'; s.render.filepath = os.path.join(os.path.abspath(out), f'pair_{an}.png'); bpy.ops.render.render(write_still=True)


for k in A[0].split(','):
    film(k, FOE[k], A[1], float(A[2]) if len(A) > 2 else 78)
