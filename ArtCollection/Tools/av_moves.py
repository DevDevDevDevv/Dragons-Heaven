"""Avocet: getting about. Drawn like av_sneak.py, in the same frame: she faces -Y, metres, z up.
  Sneak_Scurry             the crawl of a shaft at speed
  Sneak_PullUp, Sneak_Vault up onto something she has jumped at and not cleared: hanging from its edge and up, or a hand on it and over. Both are
                           drawn at an edge: `path(kind, t)` says where her feet's level is from the edge (ahead, up), the clip holds the rest.
                           The game moves her along the same path (DHClimbComponent, the numbers from `python av_moves.py`), so her hands stay on
                           the edge. She begins at the moment of the path that fits how high the edge is above her feet.
  Roll                     (a fighting move, av_fight.clips) forwards over the right shoulder and onto her feet again"""
import numpy as np
import av_anim as A
from av_anim import X, Y, Z, J, Pose, wave, TAU, _gait
from av_rest import hand, leg, side
from av_sneak import _knee, tails, PEL
from ck import v3, unit, sm


def run_(ts, vs, t):
    """a curve through the values that never overshoots them (Fritsch and Carlson)"""
    ts, vs = np.asarray(ts, float), np.asarray(vs, float)
    if vs.ndim == 1:
        vs = vs[:, None]
    h = np.diff(ts)[:, None]
    d = np.diff(vs, axis=0) / h
    m = np.zeros_like(vs)
    for i in range(1, len(ts) - 1):
        a, b = d[i - 1], d[i]
        w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
        ok = a * b > 0
        m[i] = np.where(ok, (w1 + w2) / (w1 / np.where(ok, a, 1) + w2 / np.where(ok, b, 1)), 0)
    t = np.clip(t, ts[0], ts[-1])
    i = min(int(np.searchsorted(ts, t, 'right')) - 1, len(ts) - 2)
    u, H = (t - ts[i]) / h[i, 0], h[i, 0]
    r = (2 * u ** 3 - 3 * u * u + 1) * vs[i] + (u ** 3 - 2 * u * u + u) * H * m[i] + (3 * u * u - 2 * u ** 3) * vs[i + 1] + (u ** 3 - u * u) * H * m[i + 1]
    return r if len(r) > 1 else float(r[0])


# ---------------------------------------------------------------- in a shaft, fast
SCURRY = (1.55, .54)


def scurry(t):
    p = Pose()
    V, T = SCURRY
    st = V * T * .52
    c, d = (lambda s: wave(t, 1, s)), (lambda s: wave(t, 2, s * 2))
    p.off['pelvis'] = v3(.026 * c(.25), .235, .440 + .012 * d(.3)) - PEL
    p.turn('pelvis', X(84 + 1.5 * d(.1)) @ Y(8 * c(.02)) @ Z(7 * c(.24)))
    p.turn('spine_01', X(4) @ Y(-4 * c(.04)) @ Z(-4 * c(.25))), p.turn('spine_02', X(6) @ Y(-4 * c(.06)) @ Z(-3 * c(.27)))
    p.turn('spine_03', X(4 + 1.5 * d(.16)) @ Y(-4 * c(.08)))
    p.turn('neck_01', X(-35 - 1.5 * d(.2))), p.turn('head', X(-42 - 1.5 * d(.24)) @ Z(-4 * c(.05)))
    for S, q in (('l', t % 1), ('r', (t + .5) % 1)):
        y, z, a = _gait(q, T, .52, .225 - st * .5, .225 + st * .5, 0, 0, .045, 0)
        _knee(p, S, y, z, .125)
        O = 'r' if S == 'l' else 'l'
        s, m = side(O)
        y, z, a = _gait((q + .04) % 1, T, .52, -.320 - st * .5, -.320 + st * .5, 0, 0, .085, 0)
        hand(p, O, v3(.165 * s, y, .062 + z), (-.10 * s, -.96, -.10 - 2.2 * z), (0, 0, -1), (.80 * s, .60, .10), 8 + 90 * z, 10)
    tails(p, 14, 6, -78)
    return p


# ---------------------------------------------------------------- up onto things
# everything from the edge: (ahead, up) in metres. pel: the pelvis; lean: pelvis, spine, neck and head nod in degrees; l, r: the soles
# (ahead, up, heel up in degrees); hl, hr: the wrists; arms: how far the elbows are out
PULL = dict(
    T=1.15,
    root=((0, .10, .22, .42, .60, .78, .95, 1.15), ((-.40, -1.86), (-.40, -1.86), (-.40, -1.72), (-.38, -1.24), (-.30, -.80), (-.02, -.42), (.26, -.10), (.44, 0))),
    pel=((0, .10, .24, .42, .60, .76, .92, 1.15), ((-.32, -.935), (-.34, -.965), (-.35, -.83), (-.34, -.45), (-.25, .03), (.00, .37), (.28, .62), (.43, .955))),
    lean=((0, .10, .24, .42, .60, .76, .92, 1.15), ((-4, 0, -8, -16), (-7, 2, -8, -14), (2, 4, -8, -16), (12, 12, -14, -20), (34, 26, -18, -26), (44, 34, -16, -22), (30, 26, -8, -10), (0, 0, 0, 0))),
    l=((0, .14, .30, .46, .60, .74, .90, 1.15), ((-.20, -1.78, 34), (-.10, -1.60, -24), (-.09, -1.52, -14), (-.14, -1.12, 14), (-.18, -.46, 34), (.24, .05, 6), (.27, 0, 0), (.44, 0, 0))),
    r=((0, .14, .30, .46, .62, .78, .94, 1.06, 1.15), ((-.27, -1.83, 40), (-.13, -1.70, -10), (-.09, -1.62, 10), (-.12, -1.28, 36), (-.24, -.82, 50), (-.28, -.40, 62), (.12, .14, 40), (.40, .03, 14), (.44, 0, 0))),
    hands=((0, .60, .80, .98, 1.15), ((.030, .045), (.045, .050), (.050, .055), (.24, .40), (.40, .75))),
    let=(.78, 1.10), climb=1.72)
OVER = dict(
    T=.72,
    root=((0, .14, .30, .46, .60, .72), ((-.44, -.98), (-.36, -.72), (-.08, -.38), (.20, -.10), (.38, -.01), (.46, 0))),
    pel=((0, .14, .30, .46, .60, .72), ((-.34, -.08), (-.22, .12), (.02, .42), (.27, .66), (.42, .88), (.46, .955))),
    lean=((0, .14, .30, .46, .60, .72), ((20, 14, -10, -14), (34, 22, -16, -22), (40, 28, -16, -22), (26, 20, -8, -10), (8, 6, -2, -3), (0, 0, 0, 0))),
    l=((0, .14, .28, .46, .60, .72), ((-.34, -.92, 30), (-.22, -.36, 34), (.20, .03, 4), (.24, 0, 0), (.33, .04, 20), (.46, 0, 0))),
    r=((0, .14, .30, .46, .58, .72), ((-.52, -.96, 44), (-.40, -.78, 56), (-.24, -.30, 62), (.16, .16, 36), (.44, .03, 6), (.46, 0, 0))),
    hands=((0, .30, .46, .60, .72), ((.060, .050), (.075, .055), (.20, .32), (.36, .66), (.42, .75))),
    let=(.30, .62), climb=.92)
EDGES = dict(PullUp=PULL, Vault=OVER)


def path(kind, t):
    return run_(*EDGES[kind]['root'], t)


def edge(kind):
    K = EDGES[kind]

    def f(u):
        t = u * K['T']
        R = path(kind, t)
        P = run_(*K['pel'], t) - R
        end = A.idle(0.)
        p = Pose()
        p.off['pelvis'] = v3(0, -P[0], P[1]) - v3(0, 0, PEL[2])
        a, b, c, d = run_(*K['lean'], t)
        side_ = np.sin(np.pi * min(u * 1.1, 1.))
        p.turn('pelvis', X(a) @ Y(5 * side_) @ Z(-6 * side_))
        p.turn('spine_01', X(b * .35)), p.turn('spine_02', X(b * .35) @ Z(3 * side_)), p.turn('spine_03', X(b * .30) @ Z(3 * side_))
        p.turn('neck_01', X(c)), p.turn('head', X(d))
        for S in 'lr':
            y, z, q = run_(*K[S], t)
            p.foot(S, -(y - R[0]), z - R[1], q, yaw=4, x=-.010)
        h = run_(*K['hands'], t)
        k = sm(*K['let'], t)
        for S in 'lr':
            s, m = side(S)
            # the palms on the top, the fingers pointing in; letting go they come up and back to her sides
            hand(p, S, v3((.205 - .02 * k) * s, -(h[0] - R[0]), h[1] - R[1]), (-.22 * s, -.95, -.12 - .5 * k), (0, .10 * (1 - k) + .001, -1), (.75 * s, .55, -.55), 14 + 14 * k, 14)
        w = sm(K['let'][0], K['T'] * .985, t)
        for n in 'clavicle_ upperarm_ lowerarm_ hand_'.split():
            for S in 'lr':
                if n + S in p.Q or n + S in end.Q:
                    p.Q[n + S] = A.slerp(p.Q.get(n + S, np.eye(3)), end.Q.get(n + S, np.eye(3)), w)
        tails(p, -8 * (1 - w), 0, -28 * (1 - w))
        return p.mix(end, sm(K['T'] * .72, K['T'], t))
    return f


# ---------------------------------------------------------------- the roll
ROLL_T, ROLL_D = .82, 3.05
TURN = ((0, .10, .20, .32, .43, .52, .60, .68, .82), (0, 28, 88, 172, 256, 330, 374, 384, 360))
FAR = ((0, .10, .20, .32, .43, .52, .60, .68, .82), (0, .32, .92, 1.66, 2.26, 2.64, 2.86, 2.98, ROLL_D))
FLESH = dict(head=.115, neck_01=.075, spine_03=.115, spine_02=.11, spine_01=.11, pelvis=.115, upperarm_l=.055, upperarm_r=.055, lowerarm_l=.045, lowerarm_r=.045, hand_l=.03, hand_r=.03,
             calf_l=.055, calf_r=.055, foot_l=.07, foot_r=.07, ball_l=.025, ball_r=.025)


def ball(p, k, a):
    """rolled up, k of the way: chin on her chest, back round, knees in, arms round the shins"""
    for n, q in (('spine_01', 16), ('spine_02', 20), ('spine_03', 18), ('neck_01', 24), ('head', 24)):
        p.turn(n, X(q * k))
    for S in 'lr':
        s, m = side(S)
        p.turn('thigh_' + S, Y(-6 * s * k) @ X(-(108 if S == 'l' else 96) * k)), p.turn('calf_' + S, X((112 if S == 'l' else 122) * k)), p.turn('foot_' + S, X(20 * k))


class Roll:
    T, loop, D = ROLL_T, False, ROLL_D
    marks = dict(safe0=.05, safe1=.52, free=.66)
    meta = {}

    def root(self, t):
        return np.array((run_(*FAR, t), 0.))

    def pose(self, u):
        import av_fight as F
        t = u * self.T
        a, far = run_(*TURN, t), run_(*FAR, t)
        k = sm(.10, .28, t) - sm(.44, .60, t)                                   # rolled up
        # she goes down out of the stance and comes up into it
        st = F.pose(F.GUARD)
        lean = a if a < 180 else a - 360
        p = Pose()
        ball(p, k, a)
        over = np.sin(np.pi * np.clip(a / 360, 0, 1))
        p.Q['pelvis'] = Z(-16 * over) @ X(a) @ Y(14 * over)
        # the arms: out to the ground ahead of her, then in at her shins
        reach = sm(.02, .13, t) - sm(.17, .30, t)
        for S in 'lr':
            s, m = side(S)
            G, o = p.world('spine_03')
            C = lambda q: o + G @ v3(*q)
            shin = C((.150 * s, -.335, .010))
            d, palm, pole = G @ v3(-.35 * s, -.55, -.75), G @ v3(-.7 * s, .6, -.1), G @ v3(.9 * s, .35, -.3)
            hand(p, S, shin, d, palm, pole, 34, 18)
        p.off['pelvis'] = v3(0, -.02, 0)
        # the lowest part of her lies on the ground
        low = min(p.world(n)[1][2] - r for n, r in FLESH.items())
        down = -low
        foot0, foot1 = sm(.10, .20, t), sm(.50, .60, t)
        stand_z = float(st.off.get('pelvis', (0, 0, 0))[2])
        if t < .22 or t > .46:
            # on her feet: the pelvis goes between the stance and the ground, the soles stay where they are
            w = sm(0, .20, t) if t < .3 else 1 - sm(.50, .78, t)
            z = stand_z * (1 - w) + (down if t < .3 else down) * w
            crouch = -.34 * np.sin(np.pi * np.clip((t if t < .3 else self.T - t) / .30, 0, 1)) * (1 - w)
            if t > .4:
                q = sm(.46, .56, t)
                z, crouch = (down * (1 - q) - .56 * q) * (1 - sm(.56, .80, t)) + stand_z * sm(.56, .80, t), 0
            p.off['pelvis'] = v3(0, -.02 * w + (.10 * sm(.48, .56, t) * (1 - sm(.58, .80, t)) if t > .4 else 0), z + crouch)
        else:
            p.off['pelvis'] = v3(0, -.02, down)
        if reach > .01:
            q = Pose()
            q.Q, q.off = dict(p.Q), dict(p.off)
            for S in 'lr':
                s, m = side(S)
                hand(q, S, v3(.17 * s, -.46 if S == 'l' else -.40, .07), (-.35 * s, -.90, -.25), (0, -.2, -1), (.9 * s, .3, .25), 10, 12)
            p = p.mix(q, reach)
        # the soles: those she leaves the ground with, and those she lands on
        for S in 'lr':
            y0, y1 = (-.170, .190) if S == 'l' else (.190, .190)
            x0 = .010 if S == 'l' else .050
            if t < .24:
                g = Pose()
                g.Q, g.off = dict(p.Q), dict(p.off)
                g.foot(S, (-.170 if S == 'l' else .190) + far, .02 * sm(.06, .16, t), 10 + 46 * sm(.0, .14, t), yaw=-12 if S == 'l' else 38, x=x0)
                p = p.mix(g, 1 - sm(.09, .22, t)) if t > .09 else g
            elif t > .44:
                g = Pose()
                g.Q, g.off = dict(p.Q), dict(p.off)
                late = 0 if S == 'r' else .03
                g.foot(S, (-.170 if S == 'l' else .190) + far - self.D, .05 * (1 - sm(.47, .54 + late, t)), 0 if S == 'l' else 12, yaw=-12 if S == 'l' else 38, x=x0)
                p = p.mix(g, sm(.44, .54 + late, t))
        end = 1 - sm(0, .08, t) + sm(.66, self.T, t)
        r = p.mix(st, float(np.clip(end, 0, 1)))
        return r


A.CLIPS.update(Sneak_Scurry=(scurry, SCURRY[1], 1), Sneak_PullUp=(edge('PullUp'), PULL['T'], 0), Sneak_Vault=(edge('Vault'), OVER['T'], 0))


def stage(clip):
    import bpy
    def box(c, s):
        bpy.ops.mesh.primitive_cube_add(size=1, location=c)
        bpy.context.object.scale = s
        return bpy.context.object
    if clip in ('Sneak_PullUp', 'Sneak_Vault'):
        box((0, 0, 0), (1., 1., 1.)).name = 'Edge'
    else:
        box((0, 0, -.01), (1.7, 2.8, .02))


def place(clip, t):
    """the block she climbs, put where it is from her at this moment (pictures only)"""
    import bpy
    o = bpy.data.objects.get('Edge')
    if o:
        R = path(clip[6:], t)
        o.location = (0, -.5 + R[0], -R[1] - .5)


def table():
    """the paths as the game has them: cm ahead and up at every sixtieth"""
    out = {}
    for n, K in EDGES.items():
        N = int(round(K['T'] * 60))
        out[n] = dict(length=K['T'], path=[[round(float(v) * 100, 2) for v in path(n, i / 60)] for i in range(N + 1)])
    return out
