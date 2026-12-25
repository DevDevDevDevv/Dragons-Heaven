"""Avocet: more ways of taking somebody down who has not seen her, beside the three of av_take.py: which one is used depends on where she comes from
and on what stands round him. Phase 4 of the combat redesign.
  Side   she comes from his side: a hand shut over his mouth, the forearm into the back of his neck, and she lets him down by the collar
  Wall   there is a wall before him: his own head meets it, and he slides down it
  Edge   the ground ends before him: taken by the back, drawn in short, and both palms between his shoulders. She stays, he does not
  Shaft  the staff laid over his head from behind and drawn in across his throat, a hand on either side: for when she carries it
  Low    she is down behind him: both ankles pulled away, he falls his whole length on his face, and she is on his back before he has his breath
He stands at the middle and faces -Y, as there. START says where she stands (x to his left, y behind him) and how she is turned. She is drawn in the
space of her own feet at that place; what her hands hold is taken from HIS body as it is posed at that moment.
Look: av_pair.py look <png> Side"""
import numpy as np
import av_anim as A
import av_fight as F
from av_anim import X, Y, Z, J, Pose
from av_rest import hand, leg, side
from av_sneak import idle as low_idle, tails
from av_take import tr, on, way, body, sole, arm, hang, kick_him, hold_him, hold_her
from av_fight import key, GUARD, foot
from ck import v3, unit, sm

START = dict(Side=(.70, .10, -90.), Wall=(-.06, .56, 0.), Low=(0., .66, 0.), Shaft=(0., .53, 0.), Edge=(0., .66, 0.))
LONG = dict(Side=1.75, Wall=1.70, Low=2.10, Shaft=3.0, Edge=1.70)
LET = dict(Side=.86, Wall=.92, Low=.70, Shaft=2.42, Edge=.60)
EDGE = .62                                                              # metres before him the ground ends
WALL = .44                                                              # metres before him
# her own root, in her space at the start: (ahead, to her right, turned left), between two seconds
ROOT = dict(Side=(-.02, -.06, 20., .50, 1.20), Wall=(-.06, .10, 0., .90, 1.40), Low=(.62, .42, 0., .90, 1.95), Shaft=(-.21, -.24, 0., 2.45, 2.95), Edge=(-.10, .02, 0., .95, 1.45))
CUES = dict(Edge=[(.10, 'Reach'), (.16, 'Grab'), (.40, 'Blow')], Side=[(.10, 'Reach'), (.18, 'Grab'), (.43, 'Blow'), (1.00, 'Slam')], Wall=[(.10, 'Reach'), (.16, 'Grab'), (.40, 'Wall'), (.98, 'Slam')],
            Low=[(.10, 'Reach'), (.18, 'Grab'), (.62, 'Slam'), (1.24, 'Blow')],
            Shaft=[(.10, 'Reach'), (.24, 'Grab'), (.62, 'Scrape'), (.90, 'Scrape'), (1.42, 'Limp'), (2.10, 'Down')])


class Him:
    """his body in her space"""
    def __init__(s, n, p):
        s.p, s.at0, s.R = p, v3(*START[n][:2], 0), Z(-START[n][2])

    def on(s, bone, at):
        return s.R @ (on(s.p, bone, at) - s.at0)

    def way(s, bone, d):
        return s.R @ way(s.p, bone, d)


def root(n, t):
    f, r, a, t0, t1 = ROOT[n]
    k = sm(t0, t1, t)
    return v3(-r * k, -f * k, 0), a * k


def place(n, t):
    r, a = root(n, t)
    x, y, b = START[n]
    q = Z(b) @ r
    return (x + q[0], y + q[1], b + a), (0., 0., 0.)


def her(n, c, t, tail=(-10, -20)):
    """keys at t, standing over her own root; at the end she is down low on both feet"""
    k = c.row(t)
    p = F.pose(k)
    f, r = k[F.AT['root']] if hasattr(F, 'AT') else (0, 0)
    p.off['pelvis'] = np.asarray(p.off['pelvis'], float) + v3(-r, -f, 0)
    return p


def end(p, n, t, tail=(-16, -46)):
    r, a = root(n, t)
    q = J['pelvis'] + np.asarray(p.off['pelvis'], float)
    R = Z(-a)
    p.off['pelvis'] = R @ (q - r) - J['pelvis']
    p.Q['pelvis'] = R @ p.Q['pelvis']
    T = LONG[n]
    tails(p, tail[0], 0, tail[1])
    k = sm(T - .55, T - .05, t)
    p = p.mix(low_idle(0), k) if k > 0 else p
    low = min(p.world('ball_' + S)[1][2] for S in 'lr') - .024
    if low < 0:
        p.off['pelvis'] = np.asarray(p.off['pelvis'], float) - v3(0, 0, low)
    return p


def drop(t, t0, slow=1.):
    """he goes down as the kick lets him: the knees, then his length on his face"""
    return kick_him(min(.30 + (t - t0) * slow, 2.))


# ================================================================ from the side
def side_him(t):
    p = Pose()
    jerk = tr(t, (.12, 0), (.22, 1), (.38, .8), (.45, 0))
    body(p, (.02 * jerk, .008 + .02 * jerk, .945 - .006 * jerk), (-3 * jerk, 3 * jerk, 0), (-4 * jerk,), (-4 * jerk, 2 * jerk, 5 * jerk), (-3 * jerk,), (-9 * jerk, 0, 8 * jerk), (-10 * jerk, 0, 10 * jerk))
    for S, y in (('l', -.030), ('r', .045)):
        sole(p, S, .120, y)
    w = np.sin(2 * np.pi * 3 * t) * jerk
    for S in 'lr':
        s, m = side(S)
        hang(p, S)
        k = sm(.18, .30, t) * (1 - sm(.41, .48, t))
        arm(p, S, k * (1. if S == 'l' else .8), on(p, 'head', v3(.10 * s, -.250, 1.470)) + v3(.01 * w, 0, 0), way(p, 'spine_03', v3(-.45 * s, -.1, .9)), v3(0, 1, .1), v3(.85 * s, -.35, -.6), 50, 28)
    k = sm(.42, .50, t)
    if k > 0:
        q = drop(t, .42, .95)
        nod = tr(t, (.42, 0), (.47, 34), (.60, 26), (.80, 0))
        q.turn('neck_01', X(nod * .5) @ q.Q.get('neck_01', np.eye(3)))
        q.turn('head', X(nod * .5) @ q.Q.get('head', np.eye(3)))
        p = p.mix(q, k)
    return p


def _side_her():
    low = dict(hl=('u', .10, -.34, .06), hr=('u', -.12, -.24, .06))
    ks = [(0, key(GUARD, hip=(0, .02, -.110), sp=(-6, 0, 14), gaze=(0, 2, 0))),
          (.14, key(GUARD, root=(.06, 0), hip=(0, -.03, -.085), hipr=(-24, 0, 5), sp=(-10, 0, 9), gaze=(6, 0, 0), fl=foot('l', .08, -.04, lift=.02), fr=foot('r', pitch=20), **low)),
          (.24, key(GUARD, root=(.08, 0), hip=(.01, -.03, -.080), hipr=(-34, 0, 4), sp=(-24, 0, 6), gaze=(8, 2, 0), fl=foot('l', .08, -.04), fr=foot('r', pitch=24), hl=low['hl'], hr=('u', -.300, .060, .200), pr=(-1, .7, .1), sh=(4, 6, 10, -12)), .7),
          (.34, key(GUARD, root=(.09, 0), hip=(.01, -.02, -.080), hipr=(-40, 0, 4), sp=(-30, -2, 5), gaze=(8, 2, 0), fl=foot('l', .08, -.04), fr=foot('r', pitch=26), hl=low['hl'], hr=('u', -.300, .080, .260), pr=(-1, .7, .2), sh=(4, 6, 12, -14)), .5),
          (.43, key(GUARD, root=(.12, 0), hip=(.02, -.06, -.100), hipr=(0, 0, 8), sp=(16, 4, 16), gaze=(-2, 12, 0), fl=foot('l', .08, -.04), fr=foot('r', .02, pitch=36, yaw=16), hl=low['hl'], hr=('u', -.070, -.370, .130), pr=(-1, .1, .35), ar=(0, .6), sh=(4, 0, 8, 14)), .6),
          (.55, key(GUARD, root=(.12, 0), hip=(.03, -.06, -.150), hipr=(10, 0, 12), sp=(20, 4, 24), gaze=(4, 24, 0), fl=foot('l', .08, -.04), fr=foot('r', .02, pitch=36, yaw=16), hl=('u', .16, -.34, -.10), hr=('u', -.040, -.420, -.02))),
          (.78, key(GUARD, root=(.02, 0), hip=(.06, -.07, -.300), hipr=(26, 0, 24), sp=(24, 4, 36), gaze=(10, 34, 0), fl=foot('l', .08, -.04, yaw=20), fr=foot('r', .02, pitch=46, yaw=10), hl=('u', .24, -.34, -.24), hr=('u', .06, -.46, -.16))),
          (1.05, key(GUARD, root=(.02, 0), hip=(.06, -.04, -.340), hipr=(26, 0, 22), sp=(18, 2, 30), gaze=(8, 26, 0), fl=foot('l', .08, -.04, yaw=20), fr=foot('r', .02, pitch=46, yaw=10), hl=('u', .20, -.32, -.18), hr=('u', -.02, -.34, -.16))),
          (1.75, key(GUARD, root=(.00, 0), hip=(.02, -.02, -.340), hipr=(16, 0, 20), sp=(8, 0, 26), gaze=(8, 0, 0), fl=foot('l', .08, -.04, yaw=20), fr=foot('r', .02, pitch=46, yaw=10), hl=('u', .16, -.32, -.10), hr=('u', -.10, -.30, -.12)))]
    return F.Clip(ks, LONG['Side'], lead=dict(hips=.02, trunk=.008))


def side_her(t):
    h = Him('Side', side_him(t))
    p = her('Side', C_(_side_her), t)
    # the left palm shuts his mouth and turns his face up towards her
    k = sm(.05, .17, t) * (1 - sm(.44, .54, t))
    arm(p, 'l', k, h.on('head', v3(.035, -.165, 1.545)), h.way('head', (-.95, .12, .12)), h.way('head', (-.10, .97, .1)), v3(.75, .1, -.7), 24, 26)
    # and after the blow the right hand has him by the collar and lets him down
    k = sm(.50, .60, t) * (1 - sm(.80, .92, t))
    arm(p, 'r', k, h.on('spine_03', v3(.02, .165, 1.430)), h.way('spine_03', (-.5, -.5, -.6)), h.way('spine_03', (-.1, -.8, -.5)), v3(-.7, .2, -.6), 58, 30)
    return end(p, 'Side', t, (tr(t, (0, -10), (.8, -30), (1.7, -16)), tr(t, (0, -20), (.8, -50), (1.7, -46))))


# ================================================================ his head and the wall
def wall_him(t):
    p = Pose()
    # held up on his toes for a moment, then thrown at it: the chest and the brow meet it together
    at = tr(t, (.12, (0, .008, .945)), (.24, (0, .050, .940)), (.40, (.01, -.150, .915)), (.46, (.01, -.140, .905)), (.60, (.01, -.130, .830)), (.92, (.01, -.10, .56)))
    pel = tr(t, (.12, 0), (.24, -8), (.40, 14), (.48, 6), (.7, 2))
    bow = tr(t, (.12, 0), (.24, -6), (.40, 4), (.47, -3), (.7, 2))
    nod = tr(t, (.12, 0), (.24, -30), (.38, 8), (.41, 14), (.50, -20), (.7, -6), (.92, 14))
    yaw = tr(t, (.24, 0), (.40, 16), (.92, 40))
    body(p, at, (pel, 0, 0), (bow,), (bow,), (bow,), (nod * .45, 0, yaw * .4), (nod * .55, 0, yaw * .6))
    for S, y0, y1 in (('l', -.030, -.12), ('r', .045, .02)):
        s, m = side(S)
        lift = .05 * np.sin(np.pi * np.clip((t - .24 - .04 * (s < 0)) / .16, 0, 1))
        sole(p, S, .120, tr(t, (.24, y0), (.42, y1)), lift, tr(t, (.12, 0), (.24, 4), (.40, 10), (.55, 6)))
    for S in 'lr':
        s, m = side(S)
        hang(p, S)
        # the palms come up to stop it, too late, and slide down with him
        k = sm(.20, .36, t)
        z = tr(t, (.36, 1.34), (.5, 1.30), (.92, .86))
        arm(p, S, k, v3(.27 * s, -WALL + .035, z), (.1 * s, -.1, 1), (0, -1, 0), (.8 * s, .3, -.6), 8, 20)
    k = sm(.50, .78, t)
    if k > 0:
        q = kick_him(tr(t, (.50, .44), (.92, .60)))
        q.off['pelvis'] = np.asarray(q.off['pelvis'], float) + v3(0, tr(t, (.5, -.04), (.92, .02)), 0)
        for n in list(q.Q):
            if n.startswith(('upperarm', 'lowerarm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb')):
                q.Q[n] = p.Q.get(n, q.Q[n])
        p = p.mix(q, k)
    return p


def _wall_her():
    ks = [(0, key(GUARD, hip=(0, .02, -.110), sp=(-6, 0, 14), gaze=(0, 2, 0))),
          (.12, key(GUARD, root=(.02, 0), hip=(0, .00, -.070), hipr=(-20, 0, 4), sp=(-6, 0, 6), gaze=(0, 0, 0), hl=('u', .10, -.34, .04), hr=('u', -.10, -.36, .10))),
          (.24, key(GUARD, root=(.00, 0), hip=(0, .040, -.080), hipr=(-28, 0, 1), sp=(-14, 0, 0), gaze=(0, 0, 0), fr=foot('r', pitch=8), hl=('u', .10, -.32, .04), hr=('u', -.12, -.24, .18))),
          (.40, key(GUARD, root=(.20, 0), hip=(.0, -.070, -.110), hipr=(-4, 0, 10), sp=(12, 0, 14), gaze=(0, 4, 0), fl=foot('l', .16, -.10, yaw=24), fr=foot('r', .02, pitch=42, yaw=16), hl=('u', .10, -.42, -.02), hr=('u', -.05, -.52, .14), sh=(4, 6, 6, 14)), .5),
          (.52, key(GUARD, root=(.20, 0), hip=(.0, -.060, -.115), hipr=(-6, 0, 9), sp=(8, 0, 14), gaze=(0, 10, 0), fl=foot('l', .16, -.10, yaw=24), fr=foot('r', .02, pitch=40, yaw=16), hl=('u', .10, -.40, -.06), hr=('u', -.06, -.48, .06), sh=(4, 6, 4, 10))),
          (.92, key(GUARD, root=(.06, 0), hip=(.0, .000, -.270), hipr=(-12, 0, 16), sp=(0, 0, 24), gaze=(0, 26, 0), fl=foot('l', .16, -.10, yaw=24), fr=foot('r', .02, pitch=44, yaw=16), hl=('u', .10, -.38, -.18), hr=('u', -.10, -.40, -.14))),
          (1.70, key(GUARD, root=(.00, 0), hip=(.0, .02, -.300), hipr=(-14, 0, 14), sp=(-4, 0, 20), gaze=(0, 0, 0), fl=foot('l', .10, -.10, yaw=24), fr=foot('r', .02, pitch=40, yaw=16), hl=('u', .12, -.32, -.06), hr=('u', -.12, -.30, -.06)))]
    return F.Clip(ks, LONG['Wall'], lead=dict(hips=.02, trunk=.008))


def wall_her(t):
    h = Him('Wall', wall_him(t))
    p = her('Wall', C_(_wall_her), t)
    # the right hand spread on the back of his head all the way into the wall, the left in the cloth between his shoulders
    k = sm(.03, .15, t) * (1 - sm(.52, .66, t))
    arm(p, 'r', k, h.on('head', v3(-.012, .200, 1.565)), h.way('head', (.05, -.30, .95)), h.way('head', (0, -.96, -.25)), v3(-.75, .15, -.6), 22, 20)
    k = sm(.05, .17, t) * (1 - sm(.88, 1.0, t))
    arm(p, 'l', k, h.on('spine_03', v3(.030, .170, 1.420)), h.way('spine_03', (-.4, -.6, .3)), h.way('spine_03', (0, -.75, -.6)), v3(.75, .2, -.6), 60, 30)
    return end(p, 'Wall', t)


# ================================================================ over the edge
def edge_him(t):
    p = Pose()
    # drawn back on his heels, then driven out over his toes: one foot looks for ground and finds none
    at = tr(t, (.12, (0, .008, .945)), (.27, (0, .035, .938)), (.40, (0, -.150, .930)), (.50, (0, -.370, .905)), (.60, (0, -.600, .820)), (.75, (0, -.880, .560)), (1.7, (0, -1.0, .2)))
    pel = tr(t, (.12, 0), (.27, -8), (.40, 10), (.50, 22), (.60, 38), (.75, 62), (1.7, 88))
    bow = tr(t, (.12, 0), (.27, -5), (.36, -9), (.42, -12), (.60, 0), (1.7, 4))
    nod = tr(t, (.12, 0), (.27, 8), (.37, -26), (.44, -34), (.60, -12), (1.7, -10))
    body(p, at, (pel, 0, 0), (bow,), (bow,), (bow,), (nod * .45, 0, 0), (nod * .55, 0, 0))
    sole(p, 'l', .120, tr(t, (.27, -.030), (.42, -.34), (.54, -.72), (.75, -1.0)), tr(t, (.27, 0), (.35, .10), (.44, .10), (.56, .02), (.75, -.20)), tr(t, (.27, 0), (.40, 14), (.56, 26), (.75, 50)))
    sole(p, 'r', .120, tr(t, (.27, .045), (.46, .045), (.60, -.02), (.75, -.30)), tr(t, (.44, 0), (.60, .06), (.75, .16)), tr(t, (.12, 0), (.27, 0), (.42, 26), (.60, 58), (.75, 80)))
    for S in 'lr':
        s, m = side(S)
        hang(p, S)
        # thrown out and up, as arms do that look for something to hold
        k = sm(.34, .50, t)
        a = tr(t, (.34, (.34, -.10, 1.05)), (.46, (.52, -.12, 1.42)), (.60, (.50, -.86, 1.52)), (.75, (.40, -1.30, 1.10)), (1.7, (.36, -1.5, .6)))
        arm(p, S, k, a * v3(s, 1, 1), tr(t, (.34, (.3 * s, -.4, .4)), (.46, (.7 * s, -.1, .7)), (.60, (.3 * s, -.8, .5))), (-.2 * s, -.6, -.7), (.7 * s, .5, -.4), 16, 14)
    return p


def _edge_her():
    ks = [(0, key(GUARD, hip=(0, .02, -.110), sp=(-6, 0, 14), gaze=(0, 2, 0))),
          (.13, key(GUARD, root=(.02, 0), hip=(0, .00, -.080), hipr=(-10, 0, 6), sp=(-4, 0, 8), gaze=(0, 0, 0), hl=('u', .12, -.34, .04), hr=('u', -.12, -.34, .04))),
          (.27, key(GUARD, root=(.00, 0), hip=(0, .100, -.120), hipr=(-6, 0, -4), sp=(-4, 0, -4), gaze=(0, 0, 0), fr=foot('r', pitch=6), hl=('u', .12, -.24, .06), hr=('u', -.12, -.24, .06))),
          (.41, key(GUARD, root=(.16, 0), hip=(0, -.060, -.140), hipr=(-4, 0, 14), sp=(-2, 0, 12), gaze=(0, 6, 0), fl=foot('l', .22, -.06, yaw=14), fr=foot('r', .02, pitch=40, yaw=16), hl=('u', .10, -.52, .10), hr=('u', -.10, -.52, .10), sh=(12, 14, 4, 4)), .5),
          (.50, key(GUARD, root=(.18, 0), hip=(0, -.100, -.145), hipr=(-4, 0, 16), sp=(-2, 0, 14), gaze=(0, 8, 0), fl=foot('l', .22, -.06, yaw=14), fr=foot('r', .02, pitch=42, yaw=16), hl=('u', .10, -.54, .10), hr=('u', -.10, -.54, .10), sh=(14, 14, 4, 4))),
          (.72, key(GUARD, root=(.14, 0), hip=(0, -.030, -.150), hipr=(-4, 0, 8), sp=(-2, 0, 10), gaze=(0, 22, 0), fl=foot('l', .22, -.06, yaw=14), fr=foot('r', .02, pitch=36, yaw=16), hl=('u', .16, -.38, -.04), hr=('u', -.18, -.36, -.06))),
          (1.15, key(GUARD, root=(.04, 0), hip=(0, .02, -.230), hipr=(-8, 0, 12), sp=(-4, 0, 18), gaze=(0, 28, 0), fl=foot('l', .16, -.06, yaw=14), fr=foot('r', .02, pitch=40, yaw=16), hl=('u', .14, -.32, -.08), hr=('u', -.14, -.30, -.10))),
          (1.70, key(GUARD, root=(.00, 0), hip=(0, .02, -.300), hipr=(-14, 0, 14), sp=(-4, 0, 20), gaze=(0, 0, 0), fl=foot('l', .10, -.10, yaw=24), fr=foot('r', .02, pitch=40, yaw=16), hl=('u', .12, -.32, -.06), hr=('u', -.12, -.30, -.06)))]
    return F.Clip(ks, LONG['Edge'], lead=dict(hips=.02, trunk=.008))


def edge_her(t):
    h = Him('Edge', edge_him(t))
    p = her('Edge', C_(_edge_her), t)
    # both hands in the cloth of his back, then flat against his shoulder blades until he is out of reach
    k = sm(.04, .16, t) * (1 - sm(.47, .56, t))
    flat = sm(.27, .34, t)
    for S in 'lr':
        s, m = side(S)
        arm(p, S, k, h.on('spine_03', v3(.095 * s, .175, 1.385)), h.way('spine_03', (.12 * s, -.35 + .25 * flat, .75 + .2 * flat)), h.way('spine_03', (0, -.97, -.2)), v3(.62 * s, .25, -.7), 52 - 40 * flat, 30 - 14 * flat)
    return end(p, 'Edge', t)


# ================================================================ the ankles
def low_him(t):
    p = Pose()
    at = tr(t, (.20, (0, .008, .945)), (.30, (0, -.020, .925)), (.44, (0, -.130, .640)), (.58, (0, -.200, .250)), (.64, (0, -.205, .150)), (.70, (0, -.205, .155)), (.80, (0, -.205, .135)), (1.22, (0, -.205, .135)), (1.27, (0, -.205, .122)), (2.1, (0, -.205, .130)))
    pel = tr(t, (.18, 0), (.30, 12), (.44, 46), (.58, 80), (.66, 88), (2.1, 88))
    bow = tr(t, (.18, 0), (.30, -6), (.46, -8), (.64, 2), (.70, -5), (.85, -1), (2.1, -1))
    nod = tr(t, (.18, 0), (.32, -14), (.50, -26), (.62, -20), (.66, 4), (.75, -8), (2.1, -6))
    yaw = tr(t, (.60, 0), (.72, 40), (2.1, 50))
    body(p, at, (pel, 0, 0), (bow,), (bow,), (bow,), (nod * .45, 0, yaw * .4), (nod * .55, 0, yaw * .6))
    for S in 'lr':
        s, m = side(S)
        a = tr(t, (.20, (.115, .045 if s < 0 else -.02, .092)), (.32, (.115, .16, .14)), (.46, (.12, .42, .26)), (.60, (.125, .62, .30)), (.72, (.13, .64, .22)), (.86, (.14, .66, .095)), (2.1, (.15, .66, .090)))
        leg(p, S, a * v3(s, 1, 1), v3(.10 * s, -1, tr(t, (.2, .1), (.5, -1.6), (.8, -4))), tr(t, (.20, 0), (.34, 24), (.50, 64), (.70, 100), (.90, 148), (2.1, 148)), 8)
    for S in 'lr':
        s, m = side(S)
        w = tr(t, (.18, (.27, -.05, .85)), (.32, (.34, -.36, 1.10)), (.46, (.30, -.74, .74)), (.58, (.28, -.94, .16)), (.64, (.30, -.92, .07)), (2.1, (.36, -.86, .05)))
        hand(p, S, w * v3(s, 1, 1), tr(t, (.18, (0, -.25, -.95)), (.34, (.2 * s, -.8, .5)), (.55, (.1 * s, -.9, .3)), (.66, (.15 * s, -.98, .05))), tr(t, (.18, (-.95 * s, 0, -.1)), (.36, (-.1 * s, -.5, -.85)), (.64, (0, .05, -1))), (.8 * s, .5, tr(t, (.3, 0), (.7, .5))), tr(t, (.18, 24), (.36, 6), (.9, 20)), 12)
    return p


def _low_her():
    # deep behind him, one foot before the other; then all of her goes back with his ankles, and forward again over him
    ks = [(0, key(GUARD, hip=(0, .02, -.300), hipr=(-20, 0, 18), sp=(-4, 0, 26), gaze=(0, 0, 0), fr=foot('r', pitch=40))),
          (.16, key(GUARD, root=(.04, 0), hip=(0, .00, -.480), hipr=(-12, 0, 34), sp=(0, 0, 44), gaze=(0, 34, 0), fl=foot('l', .02, wide=.08), fr=foot('r', wide=.06, pitch=52), kl=(.7, -1, .2), kr=(-.6, -1, 0), hl=('u', .10, -.36, -.30), hr=('u', -.10, -.36, -.30))),
          (.26, key(GUARD, root=(.02, 0), hip=(0, .03, -.460), hipr=(-10, 0, 30), sp=(0, 0, 40), gaze=(0, 24, 0), fl=foot('l', .02, wide=.08), fr=foot('r', wide=.06, pitch=50), kl=(.7, -1, .2), kr=(-.6, -1, 0), hl=('u', .10, -.36, -.30), hr=('u', -.10, -.36, -.30))),
          (.46, key(GUARD, root=(-.16, 0), hip=(0, .06, -.440), hipr=(-10, 0, 34), sp=(0, 0, 40), gaze=(0, 24, 0), fl=foot('l', -.10, wide=.08), fr=foot('r', -.08, wide=.06, pitch=34), kl=(.6, -1, .2), kr=(-.6, -1, 0), hl=('u', .12, -.34, -.30), hr=('u', -.12, -.34, -.30), sh=(-6, -6, -6, -6))),
          (.62, key(GUARD, root=(-.24, 0), hip=(0, .06, -.400), hipr=(-10, 0, 30), sp=(0, 0, 34), gaze=(0, 22, 0), fl=foot('l', -.10, wide=.08), fr=foot('r', -.08, wide=.06, pitch=34), kl=(.6, -1, .2), kr=(-.6, -1, 0), hl=('u', .12, -.34, -.30), hr=('u', -.12, -.34, -.30), sh=(-6, -6, -6, -6))),
          (.88, key(GUARD, root=(.24, .10), hip=(0, -.02, -.300), hipr=(-20, 0, 26), sp=(-14, 0, 24), gaze=(0, 22, 0), fl=foot('l', .50, .02, lift=.12, wide=.24), fr=foot('r', .06, .14, pitch=50), hl=('u', .10, -.36, -.10), hr=('u', -.20, -.06, .06))),
          (1.08, key(GUARD, root=(.60, .16), hip=(0, .00, -.420), hipr=(-34, 0, 28), sp=(-26, 0, 22), gaze=(8, 30, 0), fl=foot('l', .86, .02, wide=.25), fr=foot('r', .34, .22, pitch=62), kl=(.5, -1, .2), hl=('u', .10, -.40, -.22), hr=('u', -.26, .10, .14), pr=(-.8, 1, .2), sh=(4, 6, 10, -10)), .6),
          (1.23, key(GUARD, root=(.64, .16), hip=(0, -.04, -.460), hipr=(-6, 0, 40), sp=(10, 0, 36), gaze=(4, 30, 0), fl=foot('l', .86, .02, wide=.25), fr=foot('r', .34, .22, pitch=66), kl=(.5, -1, .2), hl=('u', .16, -.34, -.24), hr=('u', -.04, -.46, -.325), pr=(-.8, .7, .2), sh=(4, 0, 4, 14)), .5),
          (1.34, key(GUARD, root=(.64, .16), hip=(0, -.04, -.460), hipr=(-6, 0, 40), sp=(10, 0, 36), gaze=(4, 26, 0), fl=foot('l', .86, .02, wide=.25), fr=foot('r', .34, .22, pitch=66), kl=(.5, -1, .2), hl=('u', .16, -.34, -.24), hr=('u', -.04, -.45, -.315), pr=(-.8, .7, .2), sh=(4, 0, 4, 12)), 0),
          (2.10, key(GUARD, root=(.62, .16), hip=(0, .00, -.380), hipr=(-14, 0, 22), sp=(-4, 0, 24), gaze=(0, 0, 0), fl=foot('l', .80, .02, wide=.24), fr=foot('r', .44, .18, pitch=46), hl=('u', .12, -.32, -.10), hr=('u', -.12, -.30, -.10)))]
    return F.Clip(ks, LONG['Low'], lead=dict(hips=.02, trunk=.008))


def low_her(t):
    b = low_him(t)
    h = Him('Low', b)
    p = her('Low', C_(_low_her), t)
    k = sm(.05, .17, t) * (1 - sm(.62, .76, t))
    for S in 'lr':
        s, m = side(S)
        # from outside and behind round the ankle, thumbs up
        c = h.on('calf_' + S, v3(.106 * s + .052 * s, .070, .165))
        arm(p, S, k, c, h.way('calf_' + S, (-.35 * s, -.90, 0)), h.way('calf_' + S, (-.90 * s, .35, 0)), v3(.75 * s, .5, -.1), 56, 34)
    # the left hand keeps him down between the shoulders while the right comes
    k = sm(.96, 1.10, t) * (1 - sm(1.42, 1.62, t))
    arm(p, 'l', k, h.on('spine_03', v3(.060, .190, 1.260)), h.way('spine_03', (-.3, 0, .9)), h.way('spine_03', (0, -1, 0)), v3(.8, .3, .2), 18, 20)
    return end(p, 'Low', t)


# ================================================================ the shaft across his throat
def shaft_her(t):
    # the body is the one of Hold; only what her arms do is another thing
    p = hold_her(t)
    r, a = root('Shaft', t)
    R = Z(-a)
    b = hold_him(t)
    see = lambda v: R @ (v - v3(0, START['Shaft'][1], 0) - r)
    k = 1 - sm(2.42, 2.72, t)
    n = see(on(b, 'neck_01', v3(0, -.105, 1.445)))
    up, out = R @ way(b, 'neck_01', (0, 0, 1)), R @ way(b, 'neck_01', (0, -1, 0))
    # over the helmet and down before his face, then in
    c = n + up * tr(t, (0, -.10), (.08, .28), (.13, .36), (.18, .20), (.24, 0)) + out * tr(t, (0, -.42), (.08, -.16), (.13, .10), (.18, .16), (.24, .012))
    d = unit(R @ way(b, 'spine_03', (1, 0, tr(t, (0, .9), (.13, .10), (.24, .05), (1.4, .05), (1.7, .12)))))
    w = .27
    q = Pose()
    q.Q, q.off = dict(p.Q), dict(p.off)
    grip = c - d * w
    G = F._grasp(q, 'r', grip, d, v3(-.8, .5, -.5))
    T = F._tool(G, d, np.zeros(3))
    q.Q['hand_grip_r'] = G.T @ T @ F.TOOL0.T
    F._grasp(q, 'l', grip + d * w * 2, d, v3(.8, .5, -.5))
    for S in 'lr':
        q.fingers(S, np.full((4, 3), 74.) * [.9, 1.1, .7], 40)
    if k < 1:
        # he is let down: the left hand leaves it, the right one keeps it beside her
        for S, kk in (('l', k), ('r', k)):
            for m in list(q.Q):
                if m.endswith('_' + S) and m.startswith(('upperarm', 'lowerarm', 'hand_l', 'hand_r')):
                    q.Q[m] = A.slerp(p.Q.get(m, np.eye(3)), q.Q[m], kk)
    p = q
    G, o = p.world('hand_grip_r')
    p.tool = (G @ F.TOOL0, o)
    return p


_K = {}


def C_(f):
    if f not in _K:
        _K[f] = f()
    return _K[f]


def mirrored(p):
    """the same pose on the other side of the body"""
    M = np.diag((-1., 1., 1.))
    other = lambda n: n[:-2] + ('_r' if n.endswith('_l') else '_l') if n.endswith(('_l', '_r')) else n.replace('_l_', '_#_').replace('_r_', '_l_').replace('_#_', '_r_')
    q = Pose()
    q.Q = {other(n): M @ np.asarray(R) @ M for n, R in p.Q.items() if not n.startswith('hand_grip')}
    q.off = {other(n): np.asarray(v, float) * (-1, 1, 1) for n, v in p.off.items()}
    return q


START['SideR'] = (-START['Side'][0], START['Side'][1], -START['Side'][2])
LONG['SideR'], LET['SideR'], CUES['SideR'] = LONG['Side'], LET['Side'], CUES['Side']
ROOT['SideR'] = (ROOT['Side'][0], -ROOT['Side'][1], -ROOT['Side'][2]) + ROOT['Side'][3:]
PAIRS = {}
for _n, _g, _h in (('Side', side_her, side_him), ('Wall', wall_her, wall_him), ('Low', low_her, low_him), ('SideR', lambda t: mirrored(side_her(t)), lambda t: mirrored(side_him(t))), ('Shaft', shaft_her, hold_him), ('Edge', edge_her, edge_him)):
    A.CLIPS['Sneak_Take' + _n] = ((lambda t, f=_g, T=LONG[_n]: f(t * T)), LONG[_n], 0)
    A.CLIPS['Sneak_Taken' + _n] = ((lambda t, f=_h, T=LONG[_n]: f(t * T)), LONG[_n], 0)
    PAIRS['Quiet_' + _n] = ('Sneak_Take' + _n, 'Sneak_Taken' + _n, (lambda t, n=_n: place(n, t * LONG[n])))
