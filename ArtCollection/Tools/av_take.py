"""Avocet: taking somebody down from behind, three ways. Every way is one movement of two people, drawn in ONE frame: he stands at the middle and faces
-Y, she begins BEHIND metres behind him. What her hands do is not guessed: they go to points on HIS body as it is posed at that moment, so they
hold him wherever he is dragged. At LET[way] seconds he is let go of, and from there on the game's physics have him.
  Hold   the arm across his throat, dragged back off his heels, set down when he has gone limp. Quiet, needs no room.
  Kick   a boot into the hollow of his knee, a hand on the back of his head, face down. Needs room before him.
  Throw  a leg behind his, over it backwards onto the ground, one punch. Needs room behind him.
CUES: seconds and what is heard. Look: av_pair.py look <png> Hold ; depth and reach: av_pair.py touch Hold"""
import numpy as np
import av_anim as A
from av_anim import X, Y, Z, J, HEAD, Pose, TAU
from av_rest import hand, leg, side
from av_sneak import idle as low_idle, tails
from ck import v3, unit, sm

BEHIND = .46
LONG = dict(Hold=3.0, Kick=2.0, Throw=2.3)
LET = dict(Hold=2.42, Kick=.90, Throw=.74)
# where her own root goes, in his frame: from BEHIND him to (x, y, degrees), between two seconds. The game moves her along it
ROOT = dict(Hold=(.24, .74, 0., 2.45, 2.95), Kick=(.46, .10, -8., .50, 1.00), Throw=(-.62, .76, 78., .30, .90))
CUES = dict(Hold=[(.10, 'Reach'), (.24, 'Grab'), (.62, 'Scrape'), (.90, 'Scrape'), (1.42, 'Limp'), (2.10, 'Down')],
            Kick=[(.10, 'Reach'), (.30, 'Blow'), (.47, 'Knee'), (.82, 'Slam')],
            Throw=[(.10, 'Reach'), (.22, 'Grab'), (.40, 'Sweep'), (.70, 'Slam'), (1.16, 'Blow')])


def tr(t, *keys):
    """a track through (second, value): no overshoot between two keys, flat where it turns"""
    x = np.array([k[0] for k in keys], float)
    y = np.array([np.atleast_1d(np.asarray(k[1], float)) for k in keys])
    if t <= x[0] or t >= x[-1]:
        r = y[0] if t <= x[0] else y[-1]
        return r if len(r) > 1 else float(r[0])
    h = np.diff(x)[:, None]
    d = np.diff(y, axis=0) / h
    m = np.zeros_like(y)
    if len(x) > 2:
        a, b, h0, h1 = d[:-1], d[1:], h[:-1], h[1:]
        w0, w1 = 2 * h1 + h0, h1 + 2 * h0
        same = a * b > 0
        m[1:-1][same] = ((w0 + w1) / np.where(same, w0 / np.where(same, a, 1) + w1 / np.where(same, b, 1), 1))[same]
    i = int(np.searchsorted(x, t)) - 1
    H = h[i, 0]
    u = (t - x[i]) / H
    r = (2 * u ** 3 - 3 * u ** 2 + 1) * y[i] + (u ** 3 - 2 * u ** 2 + u) * H * m[i] + (-2 * u ** 3 + 3 * u ** 2) * y[i + 1] + (u ** 3 - u ** 2) * H * m[i + 1]
    return r if len(r) > 1 else float(r[0])


def on(p, bone, at):
    """a point of the body at rest, where it is in this pose"""
    G, o = p.world(bone)
    return o + G @ (np.asarray(at, float) - HEAD[bone])


def root(n, t):
    x, y, a, t0, t1 = ROOT[n]
    k = sm(t0, t1, t)
    return v3(x * k, BEHIND + (y - BEHIND) * k, 0), a * k


def home(p, n, t):
    """a pose drawn in his frame, as her own clip has it; at the end she is down low on both feet"""
    r, a = root(n, t)
    c = J['pelvis'] + np.asarray(p.off['pelvis'], float)
    R = Z(-a)
    p.off['pelvis'] = R @ (c - r) - J['pelvis']
    p.Q['pelvis'] = R @ p.Q['pelvis']
    T = LONG[n]
    k = sm(T - .62, T - .06, t)
    p = p.mix(low_idle(0), k) if k > 0 else p
    # no foot goes into the ground on the way from one stand to the next
    low = min(p.world('ball_' + S)[1][2] for S in 'lr') - .024
    if low < 0:
        p.off['pelvis'] = np.asarray(p.off['pelvis'], float) - v3(0, 0, low)
    return p


def way(p, bone, d):
    return p.world(bone)[0] @ np.asarray(d, float)


def body(p, at, pel, s1, s2, s3, neck, head):
    """pelvis at a place; every turn is (pitch, roll, yaw): + forward, + to the left, + turning left"""
    p.off['pelvis'] = np.asarray(at, float) - J['pelvis']
    for n, q in (('pelvis', pel), ('spine_01', s1), ('spine_02', s2), ('spine_03', s3), ('neck_01', neck), ('head', head)):
        q = tuple(np.atleast_1d(q)) + (0, 0, 0)
        p.turn(n, Z(q[2]) @ Y(q[1]) @ X(q[0]))


def sole(p, S, x, y, lift=0., pitch=0., yaw=8., pole=None):
    """a foot by the place of its heel's ankle: pitch + heel up on the ball, - toes up on the heel"""
    s, m = side(S)
    R = Z(yaw * s) @ X(pitch)
    piv = (v3(.120, -.105, 0) if pitch > 0 else v3(.112, .070, 0)) * m
    a = v3((x - .114) * s, y - .022, lift) + piv + R @ (J['foot'] * m - piv)
    leg(p, S, a, v3(.12 * s, -1, .05) if pole is None else pole, pitch, yaw)
    if pitch > 0:
        p.Q['ball_' + S] = X(-min(pitch, 42.))


def arm(p, S, k, at, d, palm, pole, curl=22., thumb=14.):
    """the hand goes over to a new hold, in the share k"""
    if k <= 0:
        return
    q = Pose()
    q.Q, q.off = dict(p.Q), dict(p.off)
    hand(q, S, at, d, palm, pole, curl, thumb)
    for n in list(q.Q):
        if n.endswith('_' + S) and n.startswith(('upperarm', 'lowerarm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb')):
            p.Q[n] = A.slerp(p.Q.get(n, np.eye(3)), q.Q[n], min(k, 1.))


def hang(p, S, x=.26, y=-.05, z=.85):
    s, m = side(S)
    hand(p, S, v3(x * s, y, z), (0, -.25, -.95), (-.95 * s, 0, -.1), (.4 * s, .9, 0), 24, 14)


# ================================================================ the arm across his throat
def hold_him(t):
    p = Pose()
    fight = sm(.22, .32, t) * (1 - sm(1.25, 1.50, t))
    w = np.sin(TAU * 2.3 * t) * fight
    # dragged back off his heels, held there, and let down to sit
    at = tr(t, (.20, (0, .008, .945)), (.44, (-.01, .110, .900)), (1.30, (-.015, .135, .890)), (1.60, (-.02, .165, .800)), (2.10, (-.04, .150, .185)), (2.42, (-.06, .145, .165)), (3.0, (-.10, .14, .160)))
    lean = tr(t, (.18, 0), (.42, -17), (1.30, -15), (1.60, -9), (2.10, -24), (2.42, -26), (3.0, -60))
    roll = tr(t, (2.14, 0), (2.42, -14), (3.0, -44))
    back = tr(t, (.20, 0), (.40, -9), (1.25, -7), (1.55, 5), (2.42, 8))
    chin = tr(t, (.19, 0), (.27, -30), (.45, -20), (1.25, -14), (1.52, 16), (2.42, 20))
    body(p, at + v3(.018 * w, 0, 0), (lean, 2.5 * w + roll, 0), (back * .6, 2 * w), (back, 3 * w, 3 * w), (back, 2 * w + 2), (chin * .45, 2 * w), (chin * .55, 4 * w + tr(t, (1.3, 0), (1.55, 9), (2.0, 4), (2.4, -12)), 5 * w))
    # heels drag; first the one, then the other foot kicks out for a stand it does not find
    for S, y0, k0, k1 in (('l', -.030, .56, .84), ('r', .045, .84, 1.12)):
        kick = np.sin(np.pi * np.clip((t - k0) / (k1 - k0), 0, 1))
        y = tr(t, (.24, y0), (.46, y0 - .02), (1.40, y0 - .06), (2.08, y0 - .560), (3., y0 - .60)) - .16 * kick
        toe = tr(t, (.22, 0), (.44, -22), (1.35, -20), (2.05, -38), (3., -30))
        s, m = side(S)
        sole(p, S, .120 + .02 * (t > 0), y, .055 * kick, toe - 12 * kick, tr(t, (1.4, 8), (2.1, 26)), v3(.20 * s, -1, .5))
    for S in 'lr':
        s, m = side(S)
        hang(p, S, tr(t, (1.4, .27), (2.1, .33)), at[1] - .06, tr(t, (.2, .85), (.5, .82), (1.5, .74), (2.1, .10), (3., .06)) + .0)
        # both hands at the arm that has him
        k = sm(.30, .46, t + (.05 if S == 'l' else 0)) * (1 - sm(1.26, 1.50, t + (.08 if S == 'r' else 0)))
        q = on(p, 'neck_01', v3(.085 * s - .045, -.190, 1.330))
        arm(p, S, k, q + v3(.012 * w, 0, .010 * w), way(p, 'spine_03', v3(-.35 * s, .15, .92)), way(p, 'spine_03', v3(0, 1, .1)), v3(.85 * s, -.35, -.6), 62, 34)
    return p


def hold_her(t):
    h = hold_him(t)
    p = Pose()
    fight = sm(.22, .32, t) * (1 - sm(1.25, 1.50, t))
    w = np.sin(TAU * 2.3 * (t - .03)) * fight
    at = tr(t, (0., (-.02, .560, .800)), (.20, (-.075, .420, .895)), (.44, (-.110, .625, .830)), (1.30, (-.115, .650, .835)), (1.62, (-.100, .700, .800)), (2.10, (.020, .780, .490)), (2.42, (.040, .790, .485)), (3.0, (.24, .89, .470)))
    yaw = tr(t, (0, 4), (.20, 30), (1.4, 28), (2.42, 24), (3., -8))
    pit = tr(t, (0, 22), (.20, 9), (.42, -5), (1.35, -4), (1.62, 4), (2.10, 22), (2.42, 25), (3., 34))
    s = tr(t, (0, 9), (.20, 7), (.44, 6), (1.4, 6), (2.1, 15), (2.42, 16), (3., 11))
    look = tr(t, (0, -26), (.22, -6), (1.4, 2), (2.2, 4), (2.5, -14), (3.0, -46))
    body(p, at + v3(.014 * w, 0, 0), (pit, -2 * w, yaw * .30), (s, 0, yaw * .25), (s, 0, yaw * .30), (s * .8, 2 * w, yaw * .35), (look * .45, 0, -yaw * .25), (look * .55, tr(t, (.2, 0), (.35, -12), (2.2, -10), (2.6, 0)), tr(t, (0, 0), (.3, -yaw * .4), (2.2, -14), (2.7, 14), (3., 0))))
    # one step in, one back, and down on the right knee
    ly, lk = tr(t, (0, .33), (.16, .33), (.26, .33), (1.5, .33), (1.75, .36), (3., .27)), 0
    sole(p, 'l', tr(t, (0, .13), (1.5, .16), (1.95, .40), (3., .39)), tr(t, (0, .33), (1.55, .33), (1.95, .52), (3., .55)), .03 * np.sin(np.pi * np.clip((t - 1.55) / .4, 0, 1)), 0, tr(t, (0, 12), (2., 30), (3., 12)), tr(t, (1.5, (.12, -1, .05)), (1.95, (.80, -1, .10)), (2.5, (.7, -1, .1)), (3., (.12, -1, .05))))
    st = np.clip((t - .22) / .22, 0, 1)
    sole(p, 'r', tr(t, (0, .13), (.25, .15), (1.6, .16), (2.1, .10), (3., -.106)), tr(t, (0, .72), (.18, .66), (.24, .66), (.44, .96), (1.6, .96), (2.10, 1.04), (2.6, 1.03), (3., .96)), .06 * np.sin(np.pi * st), tr(t, (0, 40), (.2, 24), (.44, 26), (1.6, 26), (2.10, 62), (2.42, 62), (3., 46)), 14)
    q = low_idle(0)
    for S in 'lr':
        for n in q.Q:
            if n.endswith('_' + S) and n.startswith(('upperarm', 'lowerarm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb')):
                p.Q[n] = q.Q[n]
    # the right forearm lies across his throat, the left hand shuts the lock behind his head
    k = sm(.05, .22, t) * (1 - sm(2.42, 2.72, t))
    r = tr(t, (.04, (-.30, .02, 1.36)), (.13, (-.12, -.26, 1.50)), (.24, (.066, -.128, 1.425)), (1.25, (.066, -.128, 1.425)), (1.52, (.060, -.165, 1.405)), (3., (.060, -.165, 1.405)))
    arm(p, 'r', k, on(h, 'neck_01', r), way(h, 'neck_01', (.93, .36, .02)), way(h, 'neck_01', (-.30, .95, 0)), way(h, 'neck_01', (-.80, -.30, -.52)), 40, 20)
    k = sm(.10, .26, t) * (1 - sm(2.36, 2.62, t))
    arm(p, 'l', k, on(h, 'head', (.075, .205, 1.565)), way(h, 'head', (-.62, -.30, .72)), way(h, 'head', (-.25, -.95, 0)), way(h, 'head', (.80, .25, -.65)), 20, 12)
    tails(p, tr(t, (0, -10), (1.5, -6), (2.1, -24), (3., -16)), 0, tr(t, (0, -20), (2.1, -52), (3., -46)))
    return home(p, 'Hold', t)


# ================================================================ a boot in the hollow of his knee
def kick_him(t):
    p = Pose()
    at = tr(t, (.22, (0, .008, .945)), (.30, (0, .000, .935)), (.47, (-.02, -.090, .560)), (.60, (-.02, -.110, .530)), (.82, (-.01, -.200, .360)), (.90, (0, -.215, .270)), (1.05, (0, -.23, .140)), (2., (0, -.23, .130)))
    pel = tr(t, (.10, 0), (.26, -4), (.34, -14), (.47, -6), (.60, 16), (.82, 82), (1.05, 88), (2., 88))
    bow = tr(t, (.28, 0), (.36, -9), (.50, 6), (.64, 14), (.82, 10), (1.0, -1), (2., -2))
    nod = tr(t, (.16, 0), (.30, -8), (.38, -30), (.52, 4), (.66, 20), (.80, 14), (.84, -10), (1.0, -8), (2., -6))
    yaw = tr(t, (.28, 0), (.44, -10), (.70, -2), (.9, 0))
    body(p, at, (pel, tr(t, (.28, 0), (.42, -6), (.7, 0)), yaw), (bow * .7,), (bow, 0, tr(t, (.3, 0), (.45, 8), (.8, 0))), (bow,), (nod * .4, 0, tr(t, (.7, 0), (.9, 20))), (nod * .6, 0, tr(t, (.66, 0), (.9, 40))))
    # the right knee breaks, the left leg follows it down
    for S, late, y0 in (('r', 0., .050), ('l', .07, -.040)):
        s, m = side(S)
        u = t - late
        a = tr(u, (.28, (.115, y0 + .022, .092)), (.38, (.120, y0 + .13, .20)), (.47, (.125, y0 + .30, .175)), (.60, (.130, y0 + .32, .170)), (.85, (.140, .62, .120)), (1.05, (.15, .70, .085)), (2., (.15, .70, .085)))
        leg(p, S, a * v3(s, 1, 1), v3(.14 * s, -1, tr(u, (.28, .1), (.45, -.35), (.9, -1.4))), tr(u, (.28, 0), (.40, 40), (.50, 60), (.62, 70), (1.0, 150), (2., 150)), 8)
    for S in 'lr':
        s, m = side(S)
        # they fly up, reach for the ground and give way
        w = tr(t, (.24, (.27, -.05, .85)), (.38, (.42, -.30, 1.06)), (.52, (.40, -.46, .78)), (.70, (.33, -.72, .30)), (.80, (.32, -.80, .07)), (2., (.36, -.78, .05)))
        hand(p, S, w * v3(s, 1, 1), tr(t, (.24, (0, -.25, -.95)), (.38, (.3 * s, -.7, .5)), (.60, (.1 * s, -.85, -.5)), (.80, (.1 * s, -.98, .1))), tr(t, (.24, (-.95 * s, 0, -.1)), (.40, (-.2 * s, -.6, -.8)), (.80, (0, .1, -1))), (.8 * s, .55, tr(t, (.3, 0), (.8, .5))), tr(t, (.24, 24), (.4, 6), (.9, 20)), 12)
    return p


def kick_her(t):
    h = kick_him(t)
    p = Pose()
    at = tr(t, (0, (-.02, .560, .800)), (.16, (.050, .600, .905)), (.30, (.055, .590, .920)), (.40, (.07, .570, .890)), (.50, (.110, .470, .840)), (.62, (.24, .220, .720)), (.82, (.35, .000, .535)), (1.10, (.36, .010, .525)), (1.45, (.42, .16, .50)), (2., (.46, .25, .470)))
    pit = tr(t, (0, 22), (.18, 4), (.30, -6), (.40, 2), (.50, 14), (.62, 26), (.82, 44), (1.10, 42), (1.5, 32), (2., 34))
    s = tr(t, (0, 9), (.30, 3), (.50, 8), (.82, 16), (1.1, 15), (2., 11))
    yaw = tr(t, (0, 4), (.30, -14), (.60, 8), (.82, 18), (1.1, 14), (2., -8))
    look = tr(t, (0, -26), (.3, 4), (.6, 0), (.82, -4), (1.1, 0), (1.35, -34), (2., -46))
    body(p, at, (pit, 0, yaw * .4), (s, 0, yaw * .3), (s, 0, yaw * .3), (s * .8, 0, yaw * .3), (look * .45,), (look * .55, 0, tr(t, (1.1, 0), (1.4, 26), (1.75, -10), (2., 0))))
    # she stands on the left, the right sole goes into his knee; then the left foot goes past him and the right one stays behind
    ls = np.clip((t - .50) / .24, 0, 1)
    lb = np.clip((t - 1.22) / .40, 0, 1)
    sole(p, 'l', tr(t, (0, .13), (.50, .16), (.74, .50), (1.22, .50), (1.62, .60), (2., .60)), tr(t, (0, .38), (.10, .50), (.50, .50), (.74, -.200), (1.22, -.200), (1.62, -.09), (2., -.09)), .07 * np.sin(np.pi * ls) + .05 * np.sin(np.pi * lb), 0, 12)
    if t < .52:
        hollow = on(h, 'calf_r', (-.106, .062, .500))
        a = tr(t, (0, (-.12, .80, .16)), (.17, (-.12, .60, .48)), (.30, hollow + v3(.0, .150, .035)), (.36, hollow + v3(0, .150, .035)), (.52, (-.13, .64, .16)))
        leg(p, 'r', a, v3(-.25, -1, .35), tr(t, (0, 34), (.17, -10), (.30, -52), (.38, -44), (.52, 20)), 6)
    else:
        k = sm(.52, .66, t)
        lift = .16 * (1 - k)
        rb = np.clip((t - 1.40) / .35, 0, 1)
        sole(p, 'r', tr(t, (.52, .10), (.68, -.33), (2., -.33)), tr(t, (.52, .54), (.66, .50), (1.4, .50), (1.75, .32), (2., .32)), lift + .03 * np.sin(np.pi * rb), tr(t, (.52, 20), (.82, 50), (1.4, 48), (2., 46)), 10)
    q = low_idle(0)
    for S in 'lr':
        for n in q.Q:
            if n.endswith('_' + S) and n.startswith(('upperarm', 'lowerarm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb')):
                p.Q[n] = q.Q[n]
    # the left hand in his collar all the way, the right one first at his shoulder, then on the back of his head
    k = sm(.04, .16, t) * (1 - sm(1.10, 1.36, t))
    arm(p, 'l', k, on(h, 'spine_03', (.060, .165, 1.440)), way(h, 'spine_03', (-.45, -.80, -.35)), way(h, 'spine_03', (-.1, -.5, -.85)), way(h, 'spine_03', (.75, .30, -.60)), 58, 30)
    k = sm(.06, .18, t) * (1 - sm(1.02, 1.30, t))
    g = sm(.38, .56, t)
    a = on(h, 'spine_03', (-.170, .125, 1.440)) * (1 - g) + on(h, 'head', (-.040, .240, 1.640)) * g + v3(0, .03, .05) * np.sin(np.pi * g)
    arm(p, 'r', k, a, way(h, 'spine_03', (.10, -.95, .15)) * (1 - g) + way(h, 'head', (.12, -.75, .65)) * g, way(h, 'spine_03', (.1, -.1, -1)) * (1 - g) + way(h, 'head', (.05, -.80, -.60)) * g, (-.85, .35, .15), 34 - 14 * g, 16)
    tails(p, tr(t, (0, -10), (.3, 4), (.82, -30), (2., -16)), 0, tr(t, (0, -20), (.3, -40), (.82, -60), (2., -46)))
    return home(p, 'Kick', t)


# ================================================================ over her leg, backwards
def throw_him(t):
    p = Pose()
    # he goes over like a plank that breaks at the hips: the heels stay, the head has the longest way
    at = tr(t, (.18, (0, .008, .945)), (.34, (.01, .080, .930)), (.50, (.03, .330, .760)), (.62, (.05, .520, .400)), (.70, (.06, .600, .150)), (.78, (.06, .620, .165)), (.90, (.06, .625, .125)), (2.3, (.06, .625, .125)))
    pel = tr(t, (.18, 0), (.34, -14), (.50, -42), (.62, -72), (.70, -88), (2.3, -90))
    bow = tr(t, (.18, 0), (.32, -9), (.50, 4), (.68, 9), (.76, -1), (.9, 2), (1.14, 1), (1.19, 10), (1.4, 1), (2.3, 0))
    nod = tr(t, (.16, 0), (.24, -18), (.40, -8), (.60, 24), (.70, 6), (.75, -14), (.86, 2), (1.15, 0), (1.18, -6), (1.4, 0), (2.3, 0))
    yaw = tr(t, (.7, 0), (1.14, 0), (1.19, 24), (2.3, 30))
    body(p, at, (pel, 0, 0), (bow * .7,), (bow,), (bow,), (nod * .45, 0, yaw * .4), (nod * .55, 0, yaw * .6))
    for S, late in (('r', 0.), ('l', .05)):
        s, m = side(S)
        u = t - late
        a = tr(u, (.22, (.115, .040 if s < 0 else -.02, .092)), (.38, (.120, -.02, .10)), (.52, (.135, -.16, .26)), (.64, (.150, -.24, .42)), (.76, (.150, -.24, .20)), (.86, (.150, -.24, .075)), (2.3, (.15, -.24, .075)))
        leg(p, S, a * v3(s, 1, 1), v3(.22 * s, -.6, 1.) if t > .4 else v3(.12 * s, -1, .2), tr(u, (.22, 0), (.38, -24), (.64, -50), (.86, -80), (2.3, -76)), 14)
    for S in 'lr':
        s, m = side(S)
        w = tr(t, (.20, (.27, -.05, .85)), (.36, (.46, -.20, 1.16)), (.52, (.62, .24, 1.10)), (.66, (.60, .66 + .3 * (s < 0), .52)), (.74, (.58 - .16 * (s < 0), .84 + .56 * (s < 0), .07)), (2.3, (.54 - .14 * (s < 0), .80 + .64 * (s < 0), .05)))
        hand(p, S, w * v3(s, 1, 1), tr(t, (.20, (0, -.25, -.95)), (.36, (.6 * s, -.4, .5)), (.60, (.8 * s, .1, .3)), (.80, (.9 * s, .2, 0))), tr(t, (.20, (-.95 * s, 0, -.1)), (.40, (-.2 * s, -.8, -.5)), (.80, (0, 0, 1))), tr(t, (.2, (.4 * s, .9, 0)), (.5, (.5 * s, .3, -.8)), (.8, (.2 * s, -.5, -.6))), tr(t, (.2, 24), (.4, 4), (.9, 26)), 12)
    return p


def throw_her(t):
    h = throw_him(t)
    p = Pose()
    at = tr(t, (0, (-.02, .560, .800)), (.18, (-.32, .430, .890)), (.34, (-.38, .440, .840)), (.52, (-.47, .560, .700)), (.70, (-.54, .760, .520)), (.92, (-.54, .780, .540)), (1.16, (-.46, .860, .480)), (1.50, (-.52, .80, .490)), (2.3, (-.76, .79, .470)))
    yaw = tr(t, (0, 4), (.18, 6), (.34, 22), (.52, 70), (.70, 96), (.92, 84), (1.16, 108), (1.5, 88), (2.3, 78))
    pit = tr(t, (0, 22), (.18, 6), (.34, 4), (.52, 20), (.70, 38), (.92, 22), (1.16, 40), (1.5, 30), (2.3, 34))
    s = tr(t, (0, 9), (.34, 4), (.70, 14), (.92, 6), (1.16, 15), (2.3, 11))
    tw = tr(t, (.34, 0), (.52, 10), (.70, 8), (.92, -34), (1.10, -10), (1.16, 24), (1.5, 6), (2.3, -4))
    look = tr(t, (0, -26), (.3, 0), (1.3, 2), (1.6, -30), (2.3, -46))
    body(p, at, (pit, 0, 0), (s, 0, tw * .3), (s, 0, tw * .35), (s * .8, 0, tw * .35), (look * .45, 0, -tw * .3), (look * .55, 0, -tw * .3))
    p.Q['pelvis'] = Z(yaw) @ X(pit)
    G = Z(yaw)
    # the left leg goes behind both of his, the right one carries her, then she is down on the left knee beside him
    q = tr(t, (0, (.10, .36, .092)), (.10, (.02, .32, .17)), (.22, (.06, .240, .095)), (.42, (.07, .230, .095)), (.54, (-.20, .34, .14)), (.70, (-.56, .44, .165)), (2.3, (-.56, .44, .165)))
    leg(p, 'l', q, G @ v3(.15, -1, .0), tr(t, (0, 0), (.4, 0), (.70, 40), (2.3, 40)), 0)
    p.Q['foot_l'] = p.world('calf_l')[0].T @ Z(tr(t, (0, 12), (.22, 30), (.42, 40), (.70, 80), (2.3, 80))) @ X(tr(t, (0, 0), (.45, 0), (.70, 52), (2.3, 52)))
    q = tr(t, (0, (-.14, .72, .14)), (.18, (-.42, .60, .12)), (.42, (-.46, .62, .12)), (.58, (-.52, .80, .17)), (.70, (-.42, 1.02, .092)), (2.3, (-.42, 1.02, .092)))
    leg(p, 'r', q, G @ v3(-.15, -1, .1), 0, 0)
    p.Q['foot_r'] = p.world('calf_r')[0].T @ Z(tr(t, (0, -8), (.42, 20), (.70, 74), (2.3, 74))) @ X(tr(t, (0, 40), (.18, 20), (.5, 26), (.70, 0), (2.3, 0)))
    q = low_idle(0)
    for S in 'lr':
        for n in q.Q:
            if n.endswith('_' + S) and n.startswith(('upperarm', 'lowerarm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb')):
                p.Q[n] = q.Q[n]
    # the left arm across his chest at the collar, pressing back; after the fall that hand holds him down, and the right fist comes
    k = sm(.05, .20, t) * (1 - sm(1.42, 1.70, t))
    g = sm(.56, .74, t)
    arm(p, 'l', k, on(h, 'spine_03', (.110, .120, 1.500)) * (1 - g) + on(h, 'spine_03', (-.020, -.225, 1.370)) * g + G @ v3(0, -.02, .16) * np.sin(np.pi * g),
        unit(way(h, 'spine_03', (.25, -.90, -.25)) * (1 - g) + way(h, 'spine_03', (.80, .15, .30)) * g), unit(way(h, 'spine_03', (0, -.2, -1)) * (1 - g) + way(h, 'spine_03', (0, 1, -.05)) * g), G @ v3(.75, -.10, -.55), 40 - 10 * g, 24)
    k = sm(.05, .20, t) * (1 - sm(.50, .66, t))
    arm(p, 'r', k, on(h, 'spine_03', (-.190, .110, 1.490)), way(h, 'spine_03', (.10, -.92, -.25)), way(h, 'spine_03', (0, -.2, -1)), (-.75, .55, -.4), 44, 26)
    f = sm(.62, .84, t) * (1 - sm(1.40, 1.72, t))
    jaw = on(h, 'head', (-.075, -.150, 1.535))
    c = on(p, 'spine_03', (-.27, .16, 1.36))
    fist = tr(t, (.84, c), (1.02, c + v3(0, 0, .03)), (1.16, jaw + v3(-.065, 0, .080)), (1.24, jaw + v3(-.06, 0, .085)), (1.42, c * .5 + jaw * .5 + v3(0, 0, .12)))
    d = unit(jaw - fist + v3(.02, 0, -.02))
    arm(p, 'r', f, fist, d, unit(np.cross(d, G @ v3(0, 1, 0)) + v3(0, 0, -.2)), G @ v3(-.7, .5, .35), 88, 46)
    tails(p, tr(t, (0, -10), (.7, -30), (1.5, -30), (2.3, -16)), 0, tr(t, (0, -20), (.7, -56), (2.3, -46)))
    return home(p, 'Throw', t)


PAIRS = {}
for _n, _g, _h in (('Hold', hold_her, hold_him), ('Kick', kick_her, kick_him), ('Throw', throw_her, throw_him)):
    A.CLIPS['Sneak_Take' + _n] = ((lambda t, f=_g, T=LONG[_n]: f(t * T)), LONG[_n], 0)
    A.CLIPS['Sneak_Taken' + _n] = ((lambda t, f=_h, T=LONG[_n]: f(t * T)), LONG[_n], 0)
    PAIRS[_n] = ('Sneak_Take' + _n, 'Sneak_Taken' + _n, BEHIND)
