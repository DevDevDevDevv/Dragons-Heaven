"""Avocet: sitting down, leaning and standing about. The same kind of poses as av_anim.py, in the same frame: she faces -Y, the root is where
she stands. A seat lies SEAT_BACK metres behind it at SEAT_HIGH; a wall WALL_BACK behind it; a railing RAIL_AHEAD before it, RAIL_HIGH high.
The game moves the hips by whatever a real seat differs, and the legs follow, so these numbers only have to be typical ones.
  *_In clips lead from standing (the first moment of Idle) to the first pose; played backwards they get her up again."""
import numpy as np
import av_anim as A
from av_anim import X, Y, Z, J, HX, PALM, Pose, frame, wave, rot, idle, TAU
from ck import v3, unit, sm

SEAT_BACK, SEAT_HIGH = .60, .46
WALL_BACK = .34
RAIL_AHEAD, RAIL_HIGH = .42, 1.02
PEL = J['pelvis']


def side(S):
    return (1, v3(1, 1, 1)) if S == 'l' else (-1, v3(-1, 1, 1))


def hand(p, S, at, d, palm, pole, curl=18., thumb=10.):
    """the wrist comes to `at`, the hand points along d and its palm looks along palm"""
    s, m = side(S)
    d = unit(np.asarray(d, float))
    F = frame(d, np.asarray(palm, float)) @ frame(HX * m, PALM * m).T
    if np.linalg.det(F) < 0:                                                 # a right hand is a left one in the mirror
        a, b = unit(d), None
        b = unit(np.asarray(palm, float) - a * np.dot(palm, a))
        u, w = unit(HX * m), unit(PALM * m)
        F = np.stack([a, b, np.cross(a, b)], 1) @ np.stack([u, w, np.cross(u, w)], 1).T
    p.ik('upperarm_' + S, 'lowerarm_' + S, 'hand_' + S, np.asarray(at, float), pole, F)
    p.fingers(S, curl, thumb)


def leg(p, S, ankle, pole, pitch=0., yaw=0., roll=0.):
    """a leg whose foot is not on the ground"""
    s, m = side(S)
    p.ik('thigh_' + S, 'calf_' + S, 'foot_' + S, np.asarray(ankle, float), pole, Z(yaw * s) @ Y(roll * s) @ X(pitch))


def cloth(p, k=1.):
    """coat tails and the front panel lie along the thighs of somebody seated"""
    for S in 'lr':
        p.turn('tail_' + S + '_01', X(-72 * k)), p.turn('tail_' + S + '_02', X(-10 * k))
    p.turn("tabard_01", X(-54 * k)), p.turn("tabard_02", X(8 * k)), p.turn("tabard_03", X(30 * k))


def trunk(p, pel, s1, s2, s3, neck=0., head=0., turn=0., tilt=0.):
    p.turn('pelvis', X(pel))
    p.turn('spine_01', X(s1) @ Z(turn * .3) @ Y(tilt)), p.turn('spine_02', X(s2) @ Z(turn * .35) @ Y(tilt * .5)), p.turn('spine_03', X(s3) @ Z(turn * .35))
    p.turn('neck_01', X(neck)), p.turn('head', X(head))


def hips(p, x=0., y=0., z=0.):
    p.off['pelvis'] = v3(x, SEAT_BACK + y, SEAT_HIGH + .108 + z) - PEL


# ---------------------------------------------------------------- seated
def sit_a(t):
    """upright and easy, hands on her thighs"""
    p = Pose()
    br, sway = wave(t, 2), np.sin(TAU * t)
    hips(p, .004 * sway)
    trunk(p, -11, 5, 5 + .4 * br, 4 + .7 * br, -1 - .5 * br, 1 - .4 * br, 2 * sway, .6 * sway)
    p.foot('l', .130, yaw=9, x=.030), p.foot('r', .165, yaw=5, x=.026)
    for S in 'lr':
        s, m = side(S)
        p.turn('clavicle_' + S, X(-3))
        hand(p, S, v3(.145 * s, .335 + .02 * s, .672 + .002 * br), (-.34 * s, -.90, -.20), (-.06 * s, -.16, -1), (.80 * s, .35, -.40), 16, 8)
    cloth(p)
    return p


def sit_b(t):
    """bent forward, forearms on her knees, hands together"""
    p = Pose()
    br, sway = wave(t, 2), np.sin(TAU * t)
    hips(p, 0, -.02)
    trunk(p, 14, 13, 13 + .5 * br, 9 + .8 * br, -12, -16 - .4 * br, 1.6 * sway)
    p.foot('l', .100, yaw=14, x=.075), p.foot('r', .150, yaw=12, x=.070)
    for S in 'lr':
        s, m = side(S)
        p.turn('clavicle_' + S, X(-7) @ Z(-4 * s))
        hand(p, S, v3(.052 * s, -.055 + .018 * s, .640 + .003 * br + .012 * s), (-.62 * s, -.62, -.42), (-.62 * s, .50, -.40), (.85 * s, .30, -.35), 34, 20)
    cloth(p)
    return p


def sit_c(t):
    """leaning back, the right leg over the left"""
    p = Pose()
    br, sway = wave(t, 2), np.sin(TAU * t)
    bob = .010 * np.sin(TAU * 3 * t) * sm(.30, .38, t) * (1 - sm(.62, .72, t))
    hips(p, .012, .0)
    trunk(p, -17, 4, 6 + .4 * br, 5 + .7 * br, 1, 3 - .4 * br, -7 + 1.5 * sway, -1.5)
    p.foot('l', .070, yaw=6, x=.000)
    leg(p, 'r', v3(.175, .055, .400 + bob), v3(.12, -1, .75), 26 + 90 * bob, -20, 8)
    hand(p, 'l', v3(.120, .235, .775 + .002 * br), (-.72, -.62, -.10), (-.10, -.20, -1), (.85, .40, -.30), 22, 12)
    hand(p, 'r', v3(-.045, .270, .780 + .002 * br), (.80, -.52, -.06), (.06, -.15, -1), (-.85, .40, -.30), 20, 10)
    for S in 'lr':
        p.turn('clavicle_' + S, X(-3))
    cloth(p)
    return p


def sit_d(t):
    """legs out, ankles crossed, propped on her hands"""
    p = Pose()
    br, sway = wave(t, 2), np.sin(TAU * t)
    hips(p, 0, -.05)
    trunk(p, -22, -3, 3 + .5 * br, 5 + .8 * br, 8, 9 - .5 * br, 1.6 * sway)
    p.foot('l', -.205, 0, -24, -4, x=-.045)
    leg(p, 'r', v3(.035, -.240, .185), v3(-.10, -1, .5), -30, 10, 4)
    for S in 'lr':
        s, m = side(S)
        p.turn('clavicle_' + S, Y(-5 * s) @ X(4))
        hand(p, S, v3(.262 * s, .690, SEAT_HIGH + .075), (.36 * s, -.80, -.34), (0, -.20, -1), (.55 * s, .85, .0), 6, 4)
    cloth(p, .55)
    return p


def bump(t, a, b, c, d):
    return sm(a, b, t) - sm(c, d, t)


def sit_in(t):
    """from standing: one foot feels its way back to the seat, then the other, the trunk goes forward and the hips go down behind it"""
    a, b = idle(0.), sit_a(0.)
    k = sm(.10, .92, t)
    p = a.mix(b, k)
    back, down = sm(.12, .82, t), sm(.22, .95, t)
    o0, o1 = np.asarray(a.off['pelvis']), np.asarray(b.off['pelvis'])
    p.off['pelvis'] = v3(o0[0] + (o1[0] - o0[0]) * k, o0[1] + (o1[1] - o0[1]) * back, o0[2] + (o1[2] - o0[2]) * down)
    lean = bump(t, .05, .50, .58, 1.)
    p.Q['pelvis'] = X(26 * lean) @ p.Q['pelvis']
    p.Q['spine_01'], p.Q['spine_02'] = X(9 * lean) @ p.Q['spine_01'], X(7 * lean) @ p.Q['spine_02']
    p.Q['head'] = X(-20 * lean) @ p.Q['head']
    for S, y0, y1, x0, x1, w0, w1, t0, t1 in (('l', -.058, .130, .040, .030, -16, 9, .02, .30), ('r', -.004, .165, -.004, .026, -8, 5, .24, .52)):
        q = sm(t0, t1, t)
        u = np.clip((t - t0) / (t1 - t0), 0, 1)
        p.foot(S, y0 + (y1 - y0) * q, .055 * np.sin(np.pi * u) ** 1.2, 10 * np.sin(np.pi * u), w0 + (w1 - w0) * q, x0 + (x1 - x0) * q)
    return p


# ---------------------------------------------------------------- at a wall
def wall_body(p, br, sway, back=.0):
    p.turn('tail_l_01', X(-16)), p.turn('tail_r_01', X(-16)), p.turn('scarf_01', X(-14))
    p.off['pelvis'] = v3(.006 * sway, WALL_BACK - .155 + back, .905) - PEL
    p.turn('pelvis', X(-6)), p.turn('spine_01', X(-2)), p.turn('spine_02', X(3 + .4 * br)), p.turn('spine_03', X(5 + .7 * br))
    p.turn('neck_01', X(2 - .5 * br)), p.turn('head', X(1 - .3 * br))


def crossed(p, br):
    """arms folded: the right forearm over the left"""
    G, o = p.world('spine_03')
    at = lambda x, y, z: o + G @ (v3(x, y, z) - J['spine_03'])
    for S in 'lr':
        s, m = side(S)
        p.turn('clavicle_' + S, X(-5) @ Z(-5 * s))
    hand(p, 'l', at(-.128, -.158, 1.205 + .003 * br), G @ v3(-.86, .34, .16), G @ v3(.10, .95, -.10), G @ v3(.80, -.25, -.65), 30, 16)
    hand(p, 'r', at(.120, -.205, 1.232 + .003 * br), G @ v3(.90, .30, .20), G @ v3(-.20, .95, -.10), G @ v3(-.80, -.25, -.60), 34, 20)


def wall_a(t):
    """shoulders on the wall, one sole against it, arms folded"""
    p = Pose()
    br, sway = wave(t, 2), np.sin(TAU * t)
    wall_body(p, br, sway)
    p.foot('l', .015, 0, 0, -6, x=.012)
    leg(p, 'r', v3(-.118, WALL_BACK - .115, .375), v3(-.30, -1, .15), 62, 6)
    crossed(p, br)
    return p


def wall_b(t):
    """shoulders on the wall, ankles crossed, hands low behind her"""
    p = Pose()
    br, sway = wave(t, 2), np.sin(TAU * t + .6)
    wall_body(p, br, sway, .005)
    p.turn('head', Z(4 * sway))
    p.foot('r', -.120, 0, -4, 4, x=-.020)
    p.foot('l', -.215, .010, 26, -14, x=-.215)
    for S in 'lr':
        s, m = side(S)
        p.turn('clavicle_' + S, X(5))
        hand(p, S, v3(.170 * s, WALL_BACK - .055, .860), (-.42 * s, .10, -.90), (-.10 * s, 1, .05), (.75 * s, .30, -.15), 14, 8)
    return p


def wall_in(t):
    a, b = idle(0.), wall_a(0.)
    p = a.mix(b, sm(.05, .95, t))
    k = sm(.08, .62, t)
    o0, o1 = np.asarray(a.off['pelvis']), np.asarray(b.off['pelvis'])
    p.off['pelvis'] = o0 + (o1 - o0) * k
    p.foot('l', -.058 + .073 * sm(0, .34, t), .035 * np.sin(np.pi * np.clip(t / .34, 0, 1)), 0, -16 + 10 * sm(0, .34, t), x=.040 - .028 * sm(0, .34, t))
    q = sm(.46, 1., t)
    r = idle(0.)
    r.off['pelvis'] = p.off['pelvis']
    r.Q['pelvis'] = p.Q['pelvis']
    r.foot('r', -.004 + .09 * sm(.22, .5, t), .03 * np.sin(np.pi * np.clip((t - .22) / .28, 0, 1)), 0, -8, x=-.004)
    e = Pose()
    e.off['pelvis'], e.Q['pelvis'] = p.off['pelvis'], p.Q['pelvis']
    leg(e, 'r', v3(-.118, WALL_BACK - .115, .375), v3(-.30, -1, .15), 62, 6)
    for n in ('thigh_r', 'calf_r', 'foot_r', 'ball_r'):
        p.Q[n] = A.slerp(r.Q.get(n, np.eye(3)), e.Q.get(n, np.eye(3)), q)
    return p


# ---------------------------------------------------------------- at a railing
def rail_a(t):
    """bent over it, forearms on the rail, one toe behind the other foot"""
    p = Pose()
    br, sway = wave(t, 2), np.sin(TAU * t)
    p.off['pelvis'] = v3(-.030 + .008 * sway, .060, .938) - PEL
    p.turn('pelvis', X(24) @ Y(2.5)), p.turn('spine_01', X(9)), p.turn('spine_02', X(9 + .4 * br)), p.turn('spine_03', X(4 + .7 * br))
    p.turn('neck_01', X(-14)), p.turn('head', X(-20 - .4 * br) @ Z(5 * sway))
    p.foot('r', .030, 0, 0, 6, x=-.020)
    p.foot('l', .190, .0, 44, -6, x=-.055)
    for S in 'lr':
        s, m = side(S)
        p.turn('clavicle_' + S, X(-8) @ Y(-7 * s))
        hand(p, S, v3(.050 * s, -RAIL_AHEAD - .085 + .02 * s, RAIL_HIGH + .060 + .014 * s), (-.55 * s, -.70, -.42), (-.45 * s, .25, -.80), (.70 * s, .55, -.45), 30, 16)
    return p


def rail_b(t):
    """upright, both hands on the rail, looking out"""
    p = Pose()
    br, sway = wave(t, 2), np.sin(TAU * t)
    p.off['pelvis'] = v3(.022 + .006 * sway, .020, .940) - PEL
    p.turn('pelvis', X(7) @ Y(-2.5)), p.turn('spine_01', X(1) @ Y(1.5)), p.turn('spine_02', X(-2 + .5 * br) @ Y(1.5)), p.turn('spine_03', X(-3 + .8 * br))
    p.turn('neck_01', X(-1)), p.turn('head', X(-3 - .4 * br) @ Z(8 * sway))
    p.foot('l', .010, yaw=8, x=.010)
    p.foot('r', .080, 0, 0, 16, x=.045)
    for S in 'lr':
        s, m = side(S)
        p.turn('clavicle_' + S, Y(-5 * s))
        hand(p, S, v3(.285 * s, -RAIL_AHEAD + .072, RAIL_HIGH + .052), (-.30 * s, -.93, -.10), (0, -.10, -1), (.70 * s, .60, -.35), np.array([[24, 40, 26]] * 4), 16)
    return p


def rail_in(t):
    a, b = idle(0.), rail_a(0.)
    p = a.mix(b, sm(.04, .96, t))
    for S, y0, y1, x0, x1, w0, w1, h1, t0, t1 in (('r', -.004, .030, -.004, -.020, -8, 6, 0, .05, .36), ('l', -.058, .190, .040, -.055, -16, -6, 44, .34, .86)):
        q, u = sm(t0, t1, t), np.clip((t - t0) / (t1 - t0), 0, 1)
        p.foot(S, y0 + (y1 - y0) * q, .045 * np.sin(np.pi * u), h1 * q, w0 + (w1 - w0) * q, x0 + (x1 - x0) * q)
    return p


# ---------------------------------------------------------------- just standing about
def stand_a(t):
    """arms folded, weight on one leg"""
    p = idle(t)
    for n in [n for n in p.Q if any(w in n for w in ('clavicle', 'arm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb'))]:
        del p.Q[n]
    crossed(p, wave(t, 2))
    return p


def stand_b(t):
    """a hand on her hip"""
    p = idle(t)
    br = wave(t, 2)
    for n in [n for n in p.Q if n.endswith('_r') and any(w in n for w in ('clavicle', 'arm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb'))]:
        del p.Q[n]
    G, o = p.world('pelvis')
    p.turn('clavicle_r', X(4))
    hand(p, 'r', o + G @ (v3(-.205, .045, 1.030 + .001 * br) - PEL), G @ v3(.62, -.62, -.42), G @ v3(.80, .30, -.20), G @ v3(-1, .45, .10), 26, 34)
    return p


# ---------------------------------------------------------------- on a bed
# She sits at its long side (the way sit_a does), turns her feet up onto it and lies back. L: the pillow is on her left while she sits, R: on her
# right, which is the same in a mirror. The game carries the hips on to the middle of the bed.
LIE_HIGH = SEAT_HIGH + .112


def mirror(p):
    M = np.diag([-1., 1., 1.])
    sw = lambda n: n[:-2] + ('_r' if n.endswith('_l') else '_l') if n[-2:] in ('_l', '_r') else n.replace('_l_', '_#_').replace('_r_', '_l_').replace('_#_', '_r_')
    r = Pose()
    r.Q = {sw(n): M @ q @ M for n, q in p.Q.items()}
    r.off = {sw(n): np.asarray(o, float) * (-1, 1, 1) for n, o in p.off.items()}
    return r


def lie_body(p, turn, lean, fl, kn, open_=(4., 9.)):
    """hips turned towards the foot of the bed and leaned back; thighs bent by fl and knees by kn (left, right)"""
    p.off['pelvis'] = v3(0, SEAT_BACK, LIE_HIGH) - PEL
    p.turn('pelvis', Z(-turn) @ X(-lean))
    for i, (S, s) in enumerate((('l', 1), ('r', -1))):
        p.turn('thigh_' + S, X(-fl[i]) @ Y(s * -open_[i]) @ Z(s * 8))
        p.turn('calf_' + S, X(kn[i]))
        p.turn('foot_' + S, X(24))


def above_bed(p):
    """a hand or an elbow that would sink into the mattress is laid on it"""
    for S in 'lr':
        a, e, h = (p.world(n + S)[1] for n in ('upperarm_', 'lowerarm_', 'hand_'))
        G = p.world('hand_' + S)[0]
        low = SEAT_HIGH + .050 + .10 * max(0., -(G @ (HX * side(S)[1]))[2])      # fingers that point down need room
        if h[2] < low:
            p.ik('upperarm_' + S, 'lowerarm_' + S, 'hand_' + S, v3(h[0], h[1], low), e - (a + h) * .5, G)
    return p


def lie(t):
    """on her back, a hand on her belly, one knee a little out"""
    p = Pose()
    br = wave(t, 3)
    lie_body(p, 90, 88, (5, 15), (7, 27), (3., 10.))
    p.turn('spine_01', X(1)), p.turn('spine_02', X(3 - .5 * br)), p.turn('spine_03', X(4 - 1.1 * br))
    p.turn('neck_01', X(13 + .4 * br)), p.turn('head', X(3 + .3 * br) @ Z(-9) @ Y(-3))
    A.arms(p, 27, out=(9, 0), swing=(3, -4), bend=(16, 20), curl=24)
    for n in [n for n in p.Q if n.endswith('_r') and any(w in n for w in ('clavicle', 'arm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb'))]:
        del p.Q[n]
    G, o = p.world('spine_01')
    hand(p, 'r', o + G @ (v3(-.045, -.155 - .004 * br, 1.075) - J['spine_01']), G @ v3(.86, .02, .30), G @ v3(.02, 1, .02), G @ v3(-.90, .25, -.30), 20, 14)
    return above_bed(p)


ARMS = ('clavicle', 'arm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb')


def lie_in(t):
    a, b = sit_a(0.), lie(0.)
    p = Pose()
    c = sm(.10, .60, t)
    lean = 11 + 27 * sm(.05, .42, t) + 50 * sm(.48, .97, t)
    up, out = sm(0, .34, t), sm(.52, 1., t)
    fl = [84 + 10 * up - (94 - e) * out for e in (5, 15)]
    kn = [78 - 26 * up - (52 - e) * out for e in (7, 27)]
    lie_body(p, 90 * c, lean, fl, kn, (4., 9.))
    # the first moment is that of sitting: legs, trunk and arms leave it one after the other
    q = sm(0, .20, t)
    for n in ('thigh_l', 'calf_l', 'foot_l', 'thigh_r', 'calf_r', 'foot_r', 'ball_l', 'ball_r'):
        p.Q[n] = A.slerp(a.Q.get(n, np.eye(3)), p.Q.get(n, np.eye(3)), sm(.02, .24, t) if n.endswith('_r') else q)
    p.off['pelvis'] = np.asarray(a.off['pelvis']) * (1 - q) + np.asarray(p.off['pelvis']) * q
    # bent forward a little while she is propped up, then down vertebra by vertebra
    curl = bump(t, .10, .45, .60, 1.)
    for n in set(a.Q) | set(b.Q):
        if any(w in n for w in ('spine', 'neck', 'head')):
            p.Q[n] = X({'spine_01': 9, 'spine_02': 10, 'spine_03': 6, 'head': 6}.get(n, 0) * curl) @ A.slerp(a.Q.get(n, np.eye(3)), b.Q.get(n, np.eye(3)), sm(.2, .95, t))
        elif any(w in n for w in ARMS):
            p.Q[n] = A.slerp(a.Q.get(n, np.eye(3)), b.Q.get(n, np.eye(3)), sm(.25, .9, t) if n.endswith('_l') else sm(.45, 1., t))
        elif 'tail' in n or 'tabard' in n:
            p.Q[n] = A.slerp(a.Q.get(n, np.eye(3)), b.Q.get(n, np.eye(3)), sm(.1, .9, t))
    # the arm on the pillow's side goes back and takes her weight on the way down
    prop = bump(t, .14, .42, .60, .92)
    p.Q['upperarm_l'] = X(38 * prop) @ p.Q['upperarm_l']
    return above_bed(p)


# how long each lasts, and whether it goes round
REST = dict(Rest_Sit_In=(sit_in, 1.25, 0), Rest_Sit_A=(sit_a, 7., 1), Rest_Sit_B=(sit_b, 6., 1), Rest_Sit_C=(sit_c, 8., 1), Rest_Sit_D=(sit_d, 7., 1), Rest_Wall_In=(wall_in, 1.15, 0), Rest_Wall_A=(wall_a, 7., 1), Rest_Wall_B=(wall_b, 7., 1),
            Rest_Rail_In=(rail_in, 1.1, 0), Rest_Rail_A=(rail_a, 7., 1), Rest_Rail_B=(rail_b, 7., 1), Rest_Stand_A=(stand_a, 6., 1), Rest_Stand_B=(stand_b, 6., 1),
            Rest_Sit_LieInL=(lie_in, 2.6, 0), Rest_Sit_LieL=(lie, 9., 1), Rest_Sit_LieInR=(lambda t: mirror(lie_in(t)), 2.6, 0), Rest_Sit_LieR=(lambda t: mirror(lie(t)), 9., 1))
A.CLIPS.update(REST)


def stage(clip):
    """what she sits or leans on, for pictures"""
    import bpy
    def box(c, s):
        bpy.ops.mesh.primitive_cube_add(size=1, location=c)
        o = bpy.context.object
        o.scale = s
    if 'Lie' in clip:
        box((0, SEAT_BACK - .23 + .50, SEAT_HIGH - .12), (2.0, 1.0, .24)), box((.80 if clip[-1] == 'L' else -.80, SEAT_BACK + .27, SEAT_HIGH + .04), (.36, .6, .09))
    elif 'Sit' in clip:
        box((0, SEAT_BACK, SEAT_HIGH - .04), (1.6, .5, .08)), box((0, SEAT_BACK + .30, .78), (1.6, .05, .44))
    elif 'Wall' in clip:
        box((0, WALL_BACK + .05, 1.), (1.6, .10, 2.))
    elif 'Rail' in clip:
        box((0, -RAIL_AHEAD, RAIL_HIGH - .025), (1.6, .07, .05))
    else:
        return
    box((0, 0, -.01), (1.7, 2.2, .02))
