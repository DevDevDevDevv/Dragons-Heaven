"""Avocet: two people with their hands on each other, face to face. Each of the two is drawn in the place where he or she stood when it began, facing -Y;
the other one stands GAP metres ahead, facing back. `over` carries a point from the one place into the other, both ways, so her hands go to
points on HIS body as it is posed at that moment, and never miss.
  Catch   his blow caught by the wrist and drawn past her, an elbow in his face
  Clinch  both hands behind his head, two knees, thrown off
  Toss    in under his arm, turned, over the shoulder onto his back before her
  Disarm  the barrel swept aside, the gun twisted out of his hands, the butt of it against his jaw
  Sweep   collar and sleeve, her leg behind his, down onto his back, and a fist after him
  Wall    driven back against whatever is WALL metres behind him, a blow in the belly there
  Fling   swung round by the arm and let go, into whoever stands there
A pair is: what each does, how long, where each one's feet end up (root: x to the left, y back, turn to the left), CUES (seconds, what is heard or
happens) and LET (from when he is on his own again). Look and measure: av_pair.py look <png> Catch, av_pair.py touch Catch"""
import numpy as np
import av_anim as A
import av_fight as F
from av_anim import X, Y, Z, J, Pose
from av_fight import key, GUARD, AT, foot, stand
from av_take import tr, on, way, body, sole, arm
from av_rest import hand, leg, side
from ck import v3, unit, sm

WALL = .95
GAP = dict(Catch=.95, Clinch=.90, Toss=.80, Disarm=.95, Sweep=.75, Wall=.80, Fling=.80)
LONG = dict(Catch=1.30, Clinch=1.75, Toss=1.70, Disarm=1.62, Sweep=1.95, Wall=1.70, Fling=1.35)
LET = dict(Catch=.52, Clinch=1.10, Toss=.86, Disarm=.92, Sweep=.76, Wall=.98, Fling=.66)
# what of it goes into the game: by then both can do something else
CUT = dict(Catch=1.05, Clinch=1.55, Toss=1.50, Disarm=1.42, Sweep=1.75, Wall=1.50, Fling=1.15)
SPEED = dict(Fling=(340, 60, 90), Toss=(60, 0, 0))   # what he is given at LET: ahead of where he stood, to his right, up, cm/s
ROOM = dict(Catch=[[-60, 10]], Clinch=[[-60, 0]], Toss=[[70, 0], [130, 0], [200, 0]], Disarm=[[-60, 10]], Sweep=[[-70, 0], [-140, 0]], Wall=[], Fling=[[160, 50], [230, 60]])
FALLS = ('Toss', 'Sweep', 'Fling', 'Lever')                                   # from LET on the game's physics have him; the others end on their feet
CUES = dict(Catch=[(.06, 'Grab'), (.33, 'Blow')], Clinch=[(.10, 'Grab'), (.42, 'Blow'), (.84, 'Blow'), (1.08, 'Shove')],
            Toss=[(.08, 'Grab'), (.40, 'Lift'), (.82, 'Slam')], Disarm=[(.09, 'Grab'), (.44, 'Take'), (.72, 'Blow')],
            Sweep=[(.09, 'Grab'), (.40, 'Sweep'), (.70, 'Slam'), (1.16, 'Blow')], Wall=[(.09, 'Grab'), (.42, 'Wall'), (.78, 'Blow')], Fling=[(.09, 'Grab'), (.30, 'Lift'), (.66, 'Shove')])


def over(n, v):
    return v3(-v[0], -v[1] - GAP[n], v[2])


def back(v):
    return v3(-v[0], -v[1], v[2])


class Seen:
    """the other one's body, seen from where this one began"""
    def __init__(s, n, p):
        s.n, s.p = n, p

    def on(s, bone, at):
        return over(s.n, on(s.p, bone, at))

    def at(s, bone):
        return over(s.n, s.p.world(bone)[1])

    def way(s, bone, d):
        return back(way(s.p, bone, d))


def fig(c, t):
    """a clip of keys at t seconds, standing where it began and not over its own root"""
    k = c.row(t)
    p = F.pose(k)
    f, r = k[AT['root']]
    p.off['pelvis'] = np.asarray(p.off['pelvis'], float) + v3(-r, -f, 0)
    return p


def rooted(p, x, y, a):
    """the same pose over a root that has gone to (x, y) and turned a degrees to the left"""
    c = J['pelvis'] + np.asarray(p.off['pelvis'], float)
    R = Z(-a)
    p.off['pelvis'] = R @ (c - v3(x, y, 0)) - J['pelvis']
    p.Q['pelvis'] = R @ p.Q['pelvis']
    low = min(p.world('ball_' + S)[1][2] for S in 'lr') - .024
    if low < 0:
        p.off['pelvis'] = np.asarray(p.off['pelvis'], float) - v3(0, 0, low)
    return p


def moved(k, f, r):
    """a key whose root is somewhere else"""
    k = k.copy()
    k[AT['root']] += (f, r)
    for S, s in (('l', 1), ('r', -1)):
        k[AT['f' + S]][:2] += (-r * s, -f)
        k[AT['h' + S + 'm']] += 0
    return k


def splice(c, t0, at, f, r, step=.07):
    """the rest of a clip that exists already, from its second t0, beginning at `at` with the root at (f, r)"""
    f0, r0 = c.root(t0)
    ts = np.arange(t0, c.T + step * .5, step)
    ts[-1] = c.T
    return [(at + q - t0, moved(c.row(q), f - f0, r - r0)) for q in ts]


def farther(c, m):
    """a clip that carries the figure m times as far; the feet step as much more"""
    k = c.c[1].copy()
    for q in k:
        for S in 'lr':
            q[AT['f' + S]][1] = GUARD[AT['f' + S]][1] + (q[AT['f' + S]][1] - GUARD[AT['f' + S]][1]) * m
            q[AT['f' + S]][0] = GUARD[AT['f' + S]][0] + (q[AT['f' + S]][0] - GUARD[AT['f' + S]][0]) * m
        q[AT['root']] *= m
    return F.Clip([(a, b) for a, b in zip(c.c[0], k)], c.T, marks=c.marks)


def grab(p, S, k, target, d, palm, pole, curl=52., thumb=30., off=.045):
    """the hand shut round something at target: d the way the fingers' knuckles go, palm the way the palm looks"""
    d, palm = unit(np.asarray(d, float)), np.asarray(palm, float)
    palm = unit(palm - d * np.dot(palm, d))
    arm(p, S, k, np.asarray(target, float) - d * .078 - palm * off, d, palm, pole, curl, thumb)


def lie(n, t, dur=.12):
    return sm(0, dur, t)


# ================================================================ his blow caught, an elbow for it
def _catch_him():
    C = F.light_2()
    a = moved(C.row(.215), -C.root(.215)[0], 0)
    w = lambda x, y, z: dict(hr=('m', x, y, z))
    S = farther(F.stagger_spin(1), 2.1)
    ks = [(0, a),
          (.09, key(a, **w(-.09, -.80, 1.30), sh=(5, -6, 9, 16))),
          (.22, key(a, root=(.10, 0), hip=(.0, -.110, -.130), hipr=(34, 3, 12), sp=(30, 8, 24), gaze=(6, 16, 0), fr=(.050, .150, .020, 40, 10), **w(-.27, -.72, 1.06), pr=(-.6, .5, -.5), sh=(6, -6, 4, 18))),
          (.33, key(a, root=(.14, 0), hip=(.0, -.110, -.130), hipr=(30, 2, 12), sp=(24, 8, 22), gaze=(2, 12, 0), fr=(.050, .130, 0, 34, 10), **w(-.33, -.66, .97), pr=(-.6, .5, -.5), hl=('u', .16, -.24, .10), sh=(6, -6, 2, 16)), .4),
          (.40, key(a, root=(.12, .02), hip=(-.02, -.060, -.120), hipr=(8, -4, 2), sp=(-14, -10, 2), gaze=(-44, -12, -14), fr=(.060, .130, 0, 26, 14), **w(-.36, -.60, .96), pr=(-.6, .5, -.5), hl=('u', .20, -.24, .02), al=(0, .4), ar=(0, .4), sh=(8, 2, 2, 10)))]
    f, r = .06, .04
    return F.Clip([q for q in ks] + splice(S, .20, .54, f, r)[:-1] + [(LONG['Catch'], moved(S.row(S.T), f - S.root(.20)[0] , r - S.root(.20)[1]))], LONG['Catch'], lead=dict(head=.012))


def catch_him(t):
    return fig(C_('Catch', 1), t)


def _catch_her():
    f, r = .34, -.20
    at = lambda q: (f * q, r * q)
    ks = [(0, GUARD),
          (.09, key(GUARD, root=at(.30), hip=(.020, .010, -.105), hipr=(-34, 0, 5), sp=(-14, -5, 9), gaze=(4, 6, 0), fl=foot('l', *at(.7), lift=.030, pitch=-6), fr=foot('r', pitch=22), hr=('u', -.150, -.120, .150), ar=(0, 1))),
          (.21, key(GUARD, root=at(.72), hip=(.030, .000, -.130), hipr=(-46, 2, 6), sp=(-26, 3, 11), gaze=(-2, 9, 0), fl=foot('l', *at(1), yaw=4), fr=foot('r', pitch=34), hr=('u', -.260, .060, .060), pr=(-.8, .9, .2), sh=(2, 0, 6, -12)), .8),
          (.33, key(GUARD, root=at(1), hip=(.030, -.060, -.120), hipr=(24, 0, 8), sp=(30, 3, 12), gaze=(-6, 10, 0), fl=foot('l', *at(1), yaw=10), fr=foot('r', *at(.3), pitch=46, yaw=4), hr=('u', .060, -.250, .100), pr=(-.45, -1, .45), ar=(20, 1), sh=(2, -8, 12, 14)), .7),
          (.42, key(GUARD, root=at(1), hip=(.030, -.066, -.124), hipr=(40, 0, 8), sp=(38, 5, 14), gaze=(-12, 10, 0), fl=foot('l', *at(1), yaw=14), fr=foot('r', *at(.35), pitch=50, yaw=-4), hr=('u', .130, -.190, .070), pr=(-.1, -1, .30), ar=(20, 1), sh=(2, -8, 12, 14)), 0),
          (.62, key(stand(*at(1)), hip=(.010, -.010, -.110), hipr=(4, 0, 6), sp=(6, 0, 11), fr=foot('r', *at(.8), lift=.03, pitch=24), hl=('u', .080, -.270, .140), hr=('u', -.090, -.230, .120))),
          (.90, stand(*at(1))), (1.30, stand(*at(1)))]
    return F.Clip(ks, LONG['Catch'], lead=dict(hips=.022, trunk=.008))


def catch_her(t):
    h = Seen('Catch', catch_him(t))
    p = fig(C_('Catch', 0), t)
    f = unit(h.at('hand_r') - h.at('lowerarm_r'))
    # from the outside: the palm looks at the wrist from her left and from above, thumb below
    k = sm(.0, .075, t) * (1 - sm(.44, .56, t))
    grab(p, 'l', k, h.at('hand_r') - f * .035, np.cross(f, unit(v3(.55, 0, .85))) * (1 if np.dot(np.cross(f, v3(.55, 0, .85)), (-1, 0, .3)) > 0 else -1), -unit(v3(.55, 0, .85)), v3(.8, .35, -.6))
    return p


# ================================================================ both hands behind his head, two knees
def _clinch_him():
    b = dict(hl=('u', .20, -.30, -.04), hr=('u', -.20, -.28, -.04), al=(0, .5), ar=(0, .5))
    low = dict(hip=(.0, .030, -.130), hipr=(-10, 0, 30), sp=(0, 0, 40), gaze=(0, 52, 0), sh=(8, 6, 8, 6))
    hit = dict(hip=(.0, .070, -.075), hipr=(-10, 0, 18), sp=(0, 0, 34), gaze=(0, 34, 0), sh=(14, 8, 14, 8))
    S = F.stagger_open()
    ks = [(0, GUARD),
          (.12, key(GUARD, hip=(0, .010, -.085), sp=(-8, 0, 12), gaze=(0, 14, 0), **b)),
          (.28, key(GUARD, root=(.06, 0), **{**low, **b, 'fl': foot('l', .10, 0, lift=.01)})),
          (.42, key(GUARD, root=(.08, 0), **{**low, **b, 'fl': foot('l', .10)}), .3),
          (.49, key(GUARD, root=(.05, 0), **{**hit, **b, 'fl': foot('l', .10), 'fr': foot('r', 0, 0, lift=.03, pitch=30)})),
          (.68, key(GUARD, root=(.10, 0), **{**low, **b, 'fl': foot('l', .10), 'fr': foot('r', .05), 'hl': ('u', .16, -.26, -.16), 'hr': ('u', -.16, -.24, -.16)})),
          (.84, key(GUARD, root=(.10, 0), **{**low, **b, 'fl': foot('l', .10), 'fr': foot('r', .05), 'hl': ('u', .16, -.26, -.18), 'hr': ('u', -.16, -.24, -.18)}), .3),
          (.91, key(GUARD, root=(.07, 0), **{**hit, **b, 'fl': foot('l', .10), 'fr': foot('r', .05), 'gaze': (0, 14, 0)}))]
    f = .02
    rest = splice(S, .10, 1.12, f, 0)
    return F.Clip(ks + [q for q in rest if q[0] < LONG['Clinch'] - .05] + [(LONG['Clinch'], moved(S.row(S.T * .72), f - S.root(.10)[0], 0))], LONG['Clinch'], lead=dict(head=.010))


def clinch_him(t):
    return fig(C_('Clinch', 1), t)


def _clinch_her():
    g = dict(gaze=(0, 22, 0), hl=('u', .10, -.34, .06), hr=('u', -.10, -.34, .06))
    def knee(S, f):
        return {'fl': foot('l', A0), 'fr': (.090, -.47 - f, .50, 40, 0), 'kr': (-.12, -1, .85), 'pt': (0, .8)}
    A0 = .22
    ks = [(0, GUARD),
          (.12, key(GUARD, root=(.14, 0), hip=(0, -.01, -.090), hipr=(-20, 0, 5), sp=(-6, 0, 10), fl=foot('l', .24, lift=.03, pitch=-4), fr=foot('r', pitch=24), **g)),
          (.28, key(GUARD, root=(.20, 0), hip=(.02, .030, -.110), hipr=(-14, 0, 0), sp=(-6, 0, 12), fl=foot('l', A0, yaw=6), fr=foot('r', pitch=34), **g)),
          (.42, key(GUARD, root=(.22, 0), hip=(.035, -.060, -.052), hipr=(14, 5, -16), sp=(4, 0, 10), **{**g, **knee('r', 0), 'fl': foot('l', A0, pitch=8, yaw=10)}), .3),
          (.47, key(GUARD, root=(.22, 0), hip=(.035, -.062, -.052), hipr=(15, 5, -16), sp=(4, 0, 10), **{**g, **knee('r', 0), 'fl': foot('l', A0, pitch=8, yaw=10)}), .3),
          (.66, key(GUARD, root=(.21, 0), hip=(.02, .040, -.105), hipr=(-18, 0, 2), sp=(-6, 0, 12), fl=foot('l', A0, yaw=6), fr=foot('r', -.02, pitch=34), **g)),
          (.84, key(GUARD, root=(.25, 0), hip=(.035, -.070, -.045), hipr=(16, 5, -18), sp=(4, 0, 10), **{**g, **knee('r', .04), 'fl': foot('l', A0, pitch=14, yaw=10)}), .3),
          (.89, key(GUARD, root=(.25, 0), hip=(.035, -.070, -.045), hipr=(16, 5, -18), sp=(4, 0, 10), **{**g, **knee('r', .04), 'fl': foot('l', A0, pitch=14, yaw=10)}), .3),
          (1.08, key(GUARD, root=(.22, 0), hip=(.01, -.050, -.110), hipr=(-14, 0, 10), sp=(-6, 0, 14), fl=foot('l', A0, yaw=4), fr=foot('r', .06, pitch=30), hl=('u', .10, -.52, .02), hr=('u', -.12, -.50, .02), al=(0, .1), ar=(0, .1), gaze=(0, 8, 0), sh=(4, 14, 4, 14))),
          (1.35, key(stand(.28), hip=(0, .01, -.090), fr=foot('r', .22, lift=.02))), (1.75, stand(.28))]
    return F.Clip(ks, LONG['Clinch'], lead=dict(hips=.02))


def clinch_her(t):
    h = Seen('Clinch', clinch_him(t))
    p = fig(C_('Clinch', 0), t)
    k = sm(.02, .16, t) * (1 - sm(.96, 1.06, t))
    for S in 'lr':
        s, m = side(S)
        # one palm on the back of the head, the other over it, elbows close together
        z = 1.600 if S == 'l' else 1.545
        q = h.on('head', v3(-.030 * s, .118, z))
        arm(p, S, k, q - h.way('head', v3(-.75 * -s * -1, 0, .30)) * .0 + h.way('head', v3(-s * .070, .015, -.045)), h.way('head', v3(s * .80, .10, .45)), h.way('head', v3(0, -1, 0)), v3(.30 * s, -.25, -1), 26, 16)
    return p


# ================================================================ over the shoulder
def toss_him(t):
    p = Pose()
    at = tr(t, (0, (0, .02, .867)), (.10, (0, -.01, .870)), (.24, (0, -.05, .885)), (.38, (-.01, -.13, .950)), (.52, (-.03, -.32, 1.180)), (.64, (-.04, -.66, 1.130)), (.74, (-.04, -1.04, .66)), (.82, (-.04, -1.24, .185)), (.88, (-.04, -1.26, .200)), (1.0, (-.04, -1.26, .160)), (1.7, (-.04, -1.26, .160)))
    pel = tr(t, (0, 4), (.24, 12), (.38, 40), (.52, 92), (.64, 160), (.74, 222), (.82, 262), (1.0, 270), (1.7, 270))
    bow = tr(t, (0, 3), (.24, 6), (.38, 12), (.52, 14), (.64, 8), (.76, 4), (.82, 6), (.90, -2), (1.7, 0))
    nod = tr(t, (0, 0), (.10, -10), (.24, 2), (.40, 10), (.64, 22), (.80, 26), (.86, -12), (1.0, -2), (1.7, 0))
    yaw = tr(t, (0, -34), (.24, 10), (.40, 6), (.6, 0))
    body(p, at, (pel, 0, 0), (bow, 0, yaw * .3), (bow, 0, yaw * .3), (bow, 0, yaw * .3), (nod * .45,), (nod * .55, 0, tr(t, (.86, 0), (1.1, 26))))
    p.Q['pelvis'] = Z(yaw * .3) @ p.Q['pelvis']
    for S, late in (('l', 0.), ('r', .03)):
        s, m = side(S)
        u = t - late
        g = v3(.114 + (.01 if s > 0 else .05), .022 + (-.170 if s > 0 else .190) - .022, .092)
        g = v3(.125, -.12 if s > 0 else .20, .092)
        k = sm(.34, .50, u)
        b = tr(u, (.40, (.115, .10, .20)), (.54, (.13, .16, .13)), (.68, (.15, -.05, .10)), (.80, (.16, -.40, .22)), (.90, (.17, -.20, .13)), (1.1, (.18, -.03, .092)))
        a = g * v3(s, 1, 1) * (1 - k) + on(p, 'pelvis', b * v3(s, 1, 1)) * k
        pole = v3(.12 * s, -1, .05) * (1 - k) + way(p, 'pelvis', v3(.18 * s, -1, 0)) * k
        leg(p, S, a, pole, 0, 8)
        if k > 0:
            G = way(p, 'pelvis', (1, 0, 0)), way(p, 'pelvis', (0, 1, 0)), way(p, 'pelvis', (0, 0, 1))
            loose = p.world('calf_' + S)[0].T @ (np.stack(G, 1) @ X(tr(u, (.4, 30), (.8, 26), (1., 10))))
            p.Q['foot_' + S] = A.slerp(p.Q['foot_' + S], loose, k)
    for S in 'lr':
        s, m = side(S)
        # guard, then dragged by the right arm; the left one flails for a hold and slaps the ground
        if S == 'r':
            w = tr(t, (0, (-.12, -.28, 1.42)), (.12, (-.14, -.42, 1.36)), (.24, (-.08, -.62, 1.28)), (.38, (.06, -.78, 1.12)), (.52, (.10, -.88, 1.00)), (.64, (.08, -.86, .92)), (.74, (.02, -.62, .86)), (.82, (-.04, -.52, .74)), (1.05, (-.10, -.60, .60)), (1.25, (-.30, -.70, .10)), (1.7, (-.34, -.72, .06)))
            hand(p, S, w, tr(t, (0, (0, -.6, .8)), (.24, (.2, -1, -.2)), (.8, (.2, .5, .8)), (1.25, (-.4, .8, 0))), (.8, 0, -.5), tr(t, (0, (-.6, .3, -1)), (.4, (-1, 0, .3)), (.8, (-1, 0, 0))), tr(t, (0, 70), (.3, 24), (1.7, 24)), 14)
        else:
            q = tr(t, (0, (.05, -.36, .20)), (.24, (.24, -.32, .16)), (.40, (.34, -.30, .20)), (.60, (.42, -.12, .26)), (.80, (.44, -.10, .02)), (.86, (.46, .10, -.06)), (1.7, (.46, .12, -.06)))
            c = p.world('spine_03')[1]
            G = p.world('spine_03')[0]
            g = sm(.2, .45, t)
            hand(p, S, c + (q * (1 - g) + G @ q * g), way(p, 'spine_03', tr(t, (0, (-.1, -.6, .8)), (.4, (.5, -.7, .3)), (.86, (.9, .1, -.3)))), way(p, 'spine_03', tr(t, (0, (-1, 0, 0)), (.5, (-.3, -.3, -.8)), (.86, (0, 1, 0)))), way(p, 'spine_03', (.6, .4, -.7)), tr(t, (0, 70), (.3, 14), (1.7, 18)), 14)
    return p


def _toss_her():
    # turned about to her left on the ball of the foot, her back under him, then bowed to the ground and up again
    ks = [(0, GUARD),
          (.10, key(GUARD, root=(.10, 0), hip=(0, -.01, -.110), hipr=(-6, 0, 6), sp=(6, 0, 9), gaze=(0, 6, 0), fl=foot('l', .06), fr=(.110, -.06, .06, 10, 0), hl=('u', .06, -.38, .10), hr=('u', -.14, -.20, -.10))),
          (.22, key(GUARD, root=(.30, 0), hip=(.00, -.05, -.190), hipr=(84, 0, 8), sp=(24, 0, 12), gaze=(120, 10, 0), fl=(.060, -.27, .03, 20, 60), fr=(.10, -.42, .02, 10, -90), kl=(.6, .3, 0), kr=(.9, .1, 0), hl=('u', .20, -.20, .06), hr=('u', .16, -.16, -.10))),
          (.34, key(GUARD, root=(.42, 0), hip=(.00, .000, -.260), hipr=(172, 0, 24), sp=(10, 0, 22), gaze=(178, 20, 0), fl=(-.150, -.36, 0, 14, 186), fr=(-.180, -.42, 0, 12, -176), kl=(-.25, 1, 0), kr=(.25, 1, 0), hl=('u', -.10, .20, -.06), hr=('u', .16, .10, .06))),
          (.50, key(GUARD, root=(.42, 0), hip=(.00, .020, -.150), hipr=(180, 0, 62), sp=(6, 0, 34), gaze=(180, 46, 0), fl=(-.150, -.36, 0, 10, 186), fr=(-.180, -.42, 0, 8, -176), kl=(-.25, 1, 0), kr=(.25, 1, 0), hl=('u', -.10, .30, -.16), hr=('u', .16, .10, .0))),
          (.66, key(GUARD, root=(.42, 0), hip=(.00, .050, -.160), hipr=(184, 0, 74), sp=(14, 0, 40), gaze=(180, 66, 0), fl=(-.150, -.36, 0, 12, 186), fr=(-.180, -.42, 0, 20, -176), kl=(-.25, 1, 0), kr=(.25, 1, 0), hl=('u', -.10, .26, -.30), hr=('u', .16, .10, -.10))),
          (.82, key(GUARD, root=(.42, 0), hip=(.00, .010, -.250), hipr=(182, 0, 50), sp=(10, 0, 34), gaze=(180, 60, 0), fl=(-.150, -.36, 0, 0, 186), fr=(-.180, -.42, 0, 14, -176), kl=(-.35, 1, 0), kr=(.35, 1, 0), hl=('u', -.10, .26, -.30), hr=('u', .16, .12, -.20))),
          (1.08, key(GUARD, root=(.42, 0), hip=(.00, .000, -.200), hipr=(172, 0, 30), sp=(4, 0, 24), gaze=(180, 46, 0), fl=(-.150, -.36, 0, 0, 180), fr=(-.180, -.42, 0, 10, -170), kl=(-.30, 1, 0), kr=(.30, 1, 0), hl=('u', -.14, .30, -.10), hr=('u', .16, .16, -.06))),
          (1.40, key(GUARD, root=(.42, 0), hip=(.00, .000, -.110), hipr=(156, 0, 8), sp=(-8, 0, 12), gaze=(180, 24, 0), fl=(-.070, -.28, .03, 0, 172), fr=(-.100, -.52, 0, 14, -150), kl=(-.1, 1, 0), kr=(.4, .8, 0), hl=('u', -.05, .33, .12), hr=('u', .13, .17, .12))),
          (1.70, moved(_about(GUARD), .42, 0))]
    return F.Clip(ks, LONG['Toss'])


def _about(k):
    """a key turned right round, over the same root"""
    q = k.copy()
    for S in 'lr':
        q[AT['f' + S]][:2] *= -1
        for f in ('k', 'p'):
            q[AT[f + S]][:2] *= -1
        for f in ('m', 'u'):
            q[AT['h' + S + f]][:2] *= -1
    q[AT['fl']][4] += 180
    q[AT['fr']][4] -= 180
    q[AT['hipr']][0] += 180
    q[AT['gaze']][0] += 180
    q[AT['hip']][:2] *= -1
    return q


def toss_her(t):
    h = Seen('Toss', toss_him(t))
    p = fig(C_('Toss', 0), t)
    f = unit(h.at('hand_r') - h.at('lowerarm_r'))
    # her left hand on his right wrist from first to last, her right arm hooked under his upper arm until he is over
    k = sm(.0, .10, t) * (1 - sm(1.10, 1.30, t))
    up = way(p, 'spine_03', (0, 0, 1))
    n = np.cross(f, up)
    grab(p, 'l', k, h.at('hand_r') - f * .04, n, -up, way(p, 'spine_03', (.8, .2, -.6)))
    k = sm(.14, .32, t) * (1 - sm(.80, 1.0, t))
    u = h.at('upperarm_r') * .35 + h.at('lowerarm_r') * .65
    a = unit(h.at('lowerarm_r') - h.at('upperarm_r'))
    c = way(p, 'spine_03', (0, -1, 0))
    grab(p, 'r', k, u, unit(c * .3 + up), -c, way(p, 'spine_03', (-.7, -.5, -.6)), 60, 34, .07)
    return p


# ================================================================ his gun out of his hands
def _disarm_him():
    a = F.pistol_aim(0).row(0)
    S = farther(F.stagger_spin(1), 2.1)
    ks = [(0, a),
          (.10, key(a, sp=(-4, 0, 8), hr=('m', -.14, -.52, 1.36), td=(-.45, -.9, .05))),
          (.26, key(a, root=(.05, 0), hip=(0, -.02, -.09), hipr=(-6, 0, 6), sp=(6, 4, 14), gaze=(-10, 14, 0), hr=('m', -.24, -.46, 1.24), td=(-.95, -.3, .25), sh=(4, 0, 10, 6))),
          (.44, key(a, root=(.08, 0), hip=(0, -.05, -.11), hipr=(6, 4, 10), sp=(14, 12, 20), gaze=(-14, 22, 0), hr=('m', -.26, -.50, 1.12), td=(-.3, .8, .5), sh=(2, 0, 2, 14))),
          (.56, key(GUARD, root=(.06, 0), hip=(0, -.01, -.10), hipr=(-14, 0, 6), sp=(-6, 0, 8), gaze=(-4, 4, 0), hl=('u', .16, -.30, .00), hr=('u', -.20, -.26, -.06), al=(0, .3), ar=(0, .3))),
          (.71, key(GUARD, root=(.04, 0), hip=(0, .00, -.10), hipr=(-10, 0, 5), sp=(-4, 0, 6), gaze=(0, 2, 0), hl=('u', .16, -.32, .06), hr=('u', -.18, -.30, .04), al=(0, .3), ar=(0, .3)), .5),
          (.78, key(GUARD, root=(.00, .02), hip=(-.02, .04, -.10), hipr=(-30, -4, 0), sp=(-26, -8, -4), gaze=(-56, -12, -12), hl=('u', .22, -.28, .04), hr=('u', -.24, -.20, -.02), al=(0, .3), ar=(0, .3)))]
    f, r = -.06, .04
    return F.Clip(ks + splice(S, .20, .92, f, r)[:-1] + [(max(LONG['Disarm'], .92 + S.T - .20), moved(S.row(S.T), f - S.root(.20)[0], r - S.root(.20)[1]))], max(LONG['Disarm'], .92 + S.T - .20))


def disarm_him(t):
    return fig(C_('Disarm', 1), t)


def _disarm_her():
    f, r = .36, -.16
    at = lambda q: (f * q, r * q)
    ks = [(0, GUARD),
          (.10, key(GUARD, root=at(.35), hip=(.020, .000, -.110), hipr=(-20, 0, 6), sp=(-10, -6, 10), gaze=(0, 6, 0), fl=foot('l', *at(.8), lift=.03, pitch=-6), fr=foot('r', pitch=24), hl=('u', .06, -.45, .10), hr=('u', -.10, -.30, .10))),
          (.26, key(GUARD, root=at(.85), hip=(.020, .000, -.130), hipr=(-34, 0, 6), sp=(-10, 0, 11), gaze=(2, 8, 0), fl=foot('l', *at(1), yaw=0), fr=foot('r', *at(.2), pitch=30), hl=('u', .16, -.40, .02), hr=('u', .02, -.40, .02))),
          (.44, key(GUARD, root=at(.90), hip=(-.010, .030, -.130), hipr=(-62, 0, 6), sp=(-34, 0, 8), gaze=(0, 8, 0), fl=foot('l', *at(1), yaw=0), fr=foot('r', *at(.2), pitch=20), hl=('u', .06, -.38, .02), hr=('u', -.26, -.10, .00), sh=(4, 8, 4, -12))),
          (.58, key(GUARD, root=at(.90), hip=(-.010, .030, -.130), hipr=(-58, 0, 6), sp=(-36, -2, 9), gaze=(0, 8, 0), fl=foot('l', *at(1), yaw=0), fr=foot('r', *at(.2), pitch=24), hl=('u', .06, -.36, .12), hr=('u', -.300, .000, .180), pr=(-1, .7, -.3), sh=(4, 6, 8, -14))),
          (.71, key(GUARD, root=at(1), hip=(.020, -.060, -.118), hipr=(26, 0, 8), sp=(30, 3, 12), gaze=(-4, 10, 0), fl=foot('l', *at(1), yaw=8), fr=foot('r', *at(.5), pitch=46, yaw=6), hl=('u', .14, -.20, .12), hr=('u', -.02, -.44, .165), pr=(-.9, -.1, -.1), sh=(4, -4, 10, 14)), .6),
          (.80, key(GUARD, root=at(1), hip=(.020, -.066, -.122), hipr=(40, 0, 8), sp=(40, 5, 14), gaze=(-10, 10, 0), fl=foot('l', *at(1), yaw=12), fr=foot('r', *at(.5), pitch=50, yaw=-2), hl=('u', .16, -.18, .12), hr=('u', .16, -.36, .10), pr=(-.6, -.6, .1), sh=(4, -4, 10, 14)), 0),
          (1.05, key(stand(*at(1)), hip=(.010, -.010, -.100), hipr=(0, 0, 6), sp=(4, 0, 11), fr=foot('r', *at(.9), lift=.02, pitch=20), hr=('u', -.14, -.24, .02))),
          (1.35, stand(*at(1))), (LONG['Disarm'], stand(*at(1)))]
    return F.Clip(ks, LONG['Disarm'], lead=dict(hips=.02, trunk=.008))


def disarm_her(t):
    q = disarm_him(t)
    h = Seen('Disarm', q)
    p = fig(C_('Disarm', 0), t)
    if getattr(q, 'tool', None) is not None:
        T, g = q.tool
        bore, up = back(T[:, 2]), back(T[:, 0])
        g = over('Disarm', g)
        # the left hand on the barrel from outside, the right one over the lock of it
        k = sm(.0, .09, t) * (1 - sm(.44, .54, t))
        out = unit(np.cross(bore, up))
        out = out if out[0] > 0 else -out
        grab(p, 'l', k, g + bore * .17 + up * .04, unit(up * .4 - out * .1 + v3(0, -.5, .2)), -out, v3(.8, .3, -.7), 50, 30, .035)
        k = sm(.12, .25, t) * (1 - sm(.46, .56, t))
        grab(p, 'r', k, g + up * .06 + bore * .02, unit(out + v3(0, -.3, 0)), -up, v3(-.7, .3, -.7), 56, 30, .035)
    return p


# ================================================================ her leg behind his, and down with him
def sweep_him(t):
    from av_take import throw_him
    p = throw_him(t)
    g = F.pose(GUARD)
    k = 1 - sm(.02, .24, t)
    return p.mix(g, k) if k > 0 else p


def lock(p, n, t, T):
    """from the stance at the start and back into it at the end, over the root"""
    k = 1 - sm(0, .12, t)
    if k > 0:
        p = p.mix(F.pose(GUARD), k)
    x, y, a = root(n, 0, t)
    p = rooted(p, x, y, a)
    k = sm(T - .50, T - .06, t)
    if k > 0:
        p = p.mix(F.pose(GUARD), k)
        low = min(p.world('ball_' + S)[1][2] for S in 'lr') - .024
        if low < 0:
            p.off['pelvis'] = np.asarray(p.off['pelvis'], float) - v3(0, 0, low)
    return p


def sweep_her(t):
    h = Seen('Sweep', sweep_him(t))
    p = Pose()
    at = tr(t, (0, (0, .02, .867)), (.16, (.17, -.25, .860)), (.30, (.24, -.42, .880)), (.44, (.25, -.52, .845)), (.58, (.24, -.72, .700)), (.72, (.26, -.90, .560)), (.92, (.36, -1.16, .560)), (1.16, (.31, -1.36, .490)), (1.40, (.36, -1.30, .520)), (1.95, (.42, -1.20, .860)))
    pit = tr(t, (0, 4), (.16, 8), (.30, -4), (.44, 30), (.58, 48), (.72, 40), (.92, 22), (1.16, 40), (1.40, 26), (1.95, 6))
    yaw = tr(t, (0, -26), (.16, -10), (.30, 14), (.44, -6), (.58, -14), (.72, -20), (.92, -44), (1.16, -8), (1.40, -30), (1.95, -40))
    s = tr(t, (0, 3), (.30, 4), (.44, 9), (.72, 12), (.92, 5), (1.16, 14), (1.95, 4))
    tw = tr(t, (0, -6), (.30, 8), (.50, -6), (.92, -30), (1.10, -8), (1.16, 24), (1.40, 6), (1.95, 0))
    look = tr(t, (0, 0), (.4, -8), (.6, 8), (1.2, 8), (1.5, -6), (1.95, -6))
    body(p, at, (0, 0, 0), (s, 0, tw * .3), (s, 0, tw * .35), (s, 0, tw * .35), (look * .45, 0, -tw * .3), (look * .55, 0, -tw * .3))
    p.Q['pelvis'] = Z(yaw) @ X(pit)
    G = Z(yaw)
    # the left foot beside his, and it carries her; the right one goes past his leg, comes back through it and kneels
    a = tr(t, (0, (.125, -.12, .092)), (.08, (.24, -.38, .15)), (.17, (.34, -.62, .092)), (.62, (.34, -.62, .092)), (.72, (.38, -.84, .16)), (.88, (.46, -1.36, .092)), (1.95, (.46, -1.36, .092)))
    leg(p, 'l', a, G @ v3(.25, -1, .05), 0, tr(t, (0, 10), (.6, 6), (.9, -6)))
    a = tr(t, (0, (-.16, .22, .11)), (.14, (-.02, -.10, .20)), (.30, (.21, -.94, .20)), (.36, (.20, -.98, .20)), (.48, (.17, -.50, .34)), (.60, (.10, -.30, .42)), (.74, (.26, -.62, .24)), (.90, (.33, -.92, .200)), (1.5, (.33, -.92, .190)), (1.95, (.36, -.86, .13)))
    pole = tr(t, (0, (-.2, -1, 0)), (.30, (-.1, -1, .6)), (.48, (-.1, -1, .1)), (.7, (-.2, -1, -.1)), (1.95, (-.3, -1, 0)))
    leg(p, 'r', a, G @ pole, tr(t, (0, 12), (.30, -10), (.48, 40), (.60, 70), (.90, 56), (1.5, 50), (1.95, 14)), 4)
    c = p.world('spine_03')[1]
    for S in 'lr':
        s_, m = side(S)
        hand(p, S, c + G @ v3(.06 * s_, -.30, .10), G @ v3(-.2 * s_, -.5, .85), G @ v3(-s_, 0, 0), G @ v3(.55 * s_, .3, -1), 70, 34)
    # the sleeve in her left hand, the right one at his collar pushing over; then the collar in the left and the fist in the right
    k = sm(.02, .12, t) * (1 - sm(.62, .74, t))
    f = unit(h.at('hand_r') - h.at('lowerarm_r'))
    e = h.at('lowerarm_r')
    grab(p, 'l', k, e + f * .10, np.cross(f, (0, -1, 0)), (-.3, -1, -.1), G @ v3(.8, .4, -.6), 56, 30, .05)
    g = sm(.70, .88, t)
    k = sm(.05, .17, t) * (1 - sm(.60, .74, t))
    q = h.on('spine_03', (-.020, -.150, 1.430))
    arm(p, 'r', k, q - h.way('spine_03', (0, .09, .06)), h.way('spine_03', (.30, .30, .85)), h.way('spine_03', (0, 1, 0)), G @ v3(-.8, .2, -.5), 40, 26)
    k = g * (1 - sm(1.36, 1.60, t))
    q = h.on('spine_03', (-.030, -.150, 1.360))
    arm(p, 'l', k, q - h.way('spine_03', (0, .10, .05)), h.way('spine_03', (.2, .3, .9)), h.way('spine_03', (0, 1, 0)), G @ v3(.8, .1, -.4), 46, 26)
    k = sm(.70, .86, t) * (1 - sm(1.36, 1.62, t))
    jaw = h.on('head', (-.055, -.150, 1.540))
    c = on(p, 'spine_03', (-.27, .14, 1.38))
    u = unit(c - jaw)
    fist = tr(t, (.84, c), (1.02, c + v3(0, 0, .03)), (1.16, jaw + u * .11), (1.24, jaw + u * .11), (1.44, c * .5 + jaw * .5 + v3(0, 0, .10)))
    d = unit(jaw - fist)
    arm(p, 'r', k, fist, d, unit(np.cross(d, G @ v3(0, 1, 0)) + v3(0, 0, -.2)), G @ v3(-.7, .5, .35), 88, 46)
    return lock(p, 'Sweep', t, LONG['Sweep'])


# ================================================================ against the wall
def _wall_him():
    b = dict(hl=('u', .22, -.26, -.02), hr=('u', -.22, -.24, -.02), al=(0, .4), ar=(0, .4))
    D = -.62
    S = farther(F.stagger_gut(), 0.)
    at = lambda q: (D * q, 0)
    ks = [(0, GUARD),
          (.10, key(GUARD, root=at(.05), hip=(0, .030, -.070), sp=(-4, 0, -6), gaze=(0, 14, 0), sh=(10, 0, 10, 0), **b)),
          (.24, key(GUARD, root=at(.45), hip=(0, .060, -.090), hipr=(-16, 0, -4), sp=(0, 0, -8), gaze=(0, 12, 0), sh=(12, 0, 12, 0), **{**b, 'fr': foot('r', *at(.8), lift=.05), 'fl': foot('l', *at(.1), pitch=-14)})),
          (.36, key(GUARD, root=at(.86), hip=(0, .040, -.080), hipr=(-6, 0, -4), sp=(4, 0, -6), gaze=(0, 10, 0), sh=(12, 0, 12, 0), **{**b, 'fr': (.13, .10 - D, 0, 0, 20), 'fl': foot('l', *at(.8), lift=.05, pitch=-10)})),
          (.42, key(GUARD, root=at(1), hip=(0, .040, -.070), hipr=(0, 0, 0), sp=(2, 0, -2), gaze=(0, -16, 0), sh=(14, -8, 14, -8), fr=(.13, .09 - D, 0, 0, 20), fl=(.12, -.14 - D, 0, -8, 6), hl=('u', .40, -.06, .02), hr=('u', -.40, -.04, .00), al=(0, .1), ar=(0, .1)), .3),
          (.52, key(GUARD, root=at(1), hip=(0, .030, -.100), hipr=(0, 0, 0), sp=(2, 0, 10), gaze=(4, 26, 6), sh=(8, 0, 8, 0), fr=(.13, .09 - D, 0, 0, 20), fl=(.12, -.14 - D, 0, 0, 6), hl=('u', .34, -.12, -.14), hr=('u', -.34, -.10, -.16), al=(0, .1), ar=(0, .1))),
          (.77, key(GUARD, root=at(1), hip=(0, .040, -.150), hipr=(0, 0, -2), sp=(0, 0, 8), gaze=(0, 18, 4), sh=(6, 0, 6, 0), fr=(.13, .09 - D, 0, 0, 20), fl=(.12, -.16 - D, 0, 0, 6), hl=('u', .30, -.18, -.18), hr=('u', -.30, -.16, -.20), al=(0, .2), ar=(0, .2)), .5)]
    q = [(a, moved(k, D, 0)) for a, k in splice(S, .055, .83, 0, 0)]
    return F.Clip(ks + [r for r in q if r[0] < LONG['Wall'] - .04] + [(LONG['Wall'], moved(S.row(.055 + LONG['Wall'] - .83), D, 0))], LONG['Wall'], lead=dict(head=-.012))


def wall_him(t):
    return fig(C_('Wall', 1), t)


def _wall_her():
    D = .70
    at = lambda q: (D * q, 0)
    push = dict(hl=('u', .10, -.40, .02), hr=('u', -.12, -.40, .02), al=(0, .6), ar=(0, .6))
    ks = [(0, GUARD),
          (.10, key(GUARD, root=at(.14), hip=(0, .020, -.110), hipr=(-24, 0, 6), sp=(0, 0, 8), fl=foot('l', *at(.30), lift=.03), fr=foot('r', pitch=26), **push)),
          (.24, key(GUARD, root=at(.50), hip=(0, -.040, -.110), hipr=(-12, 0, 14), sp=(4, 0, 12), fl=foot('l', *at(.50)), fr=foot('r', *at(.30), lift=.06, pitch=30, yaw=20), sh=(4, 6, 4, 6), **push)),
          (.36, key(GUARD, root=at(.86), hip=(0, -.060, -.110), hipr=(-14, 0, 16), sp=(4, 0, 12), fl=foot('l', *at(.86), lift=.05), fr=foot('r', *at(.62), pitch=36, yaw=20), sh=(4, 12, 4, 12), **push)),
          (.42, key(GUARD, root=at(1), hip=(0, -.060, -.120), hipr=(-16, 0, 16), sp=(4, 0, 14), fl=foot('l', *at(1)), fr=foot('r', *at(.66), pitch=40, yaw=24), sh=(4, 16, 4, 16), **push), .4),
          (.60, key(GUARD, root=at(1), hip=(-.010, .020, -.130), hipr=(-44, 0, 8), sp=(-26, 0, 12), gaze=(0, 8, 0), fl=foot('l', *at(1)), fr=foot('r', *at(.80), pitch=20), hl=('u', .06, -.40, .02), hr=('u', -.26, .04, -.20), pr=(-.6, 1, -.2), ar=(0, 1), sh=(4, 8, 2, -12))),
          (.77, key(GUARD, root=at(1), hip=(.020, -.080, -.160), hipr=(26, 0, 12), sp=(30, 4, 14), gaze=(0, 6, 0), fl=foot('l', *at(1), yaw=4), fr=foot('r', *at(.80), pitch=48, yaw=6), hl=('u', .14, -.26, .06), hr=('u', -.02, -.50, -.26), pr=(-.6, .6, -.6), ar=(10, 1), sh=(4, -4, 4, 14)), .5),
          (.84, key(GUARD, root=at(1), hip=(.020, -.086, -.160), hipr=(30, 0, 12), sp=(34, 4, 14), gaze=(0, 6, 0), fl=foot('l', *at(1), yaw=4), fr=foot('r', *at(.80), pitch=50, yaw=4), hl=('u', .14, -.26, .08), hr=('u', .0, -.50, -.24), pr=(-.6, .6, -.6), ar=(10, 1), sh=(4, -4, 4, 14)), 0),
          (1.10, key(stand(D * .86), hip=(0, .020, -.100), fr=foot('r', D * .84, lift=.03, pitch=20), fl=foot('l', D, 0, pitch=4))),
          (1.34, key(stand(D * .72), hip=(0, .020, -.090), fl=foot('l', D * .80, lift=.02))), (1.70, stand(D * .70))]
    return F.Clip(ks, LONG['Wall'], lead=dict(hips=.02))


def wall_her(t):
    h = Seen('Wall', wall_him(t))
    p = fig(C_('Wall', 0), t)
    for S, off in (('l', sm(.70, .84, t)), ('r', sm(.50, .60, t))):
        s, m = side(S)
        q = h.on('spine_03', v3(-.085 * s, -.150, 1.400))
        k = sm(.02, .11, t) * (1 - off)
        arm(p, S, k, q - h.way('spine_03', (0, .085, .06)), h.way('spine_03', (.25 * s, .35, .85)), h.way('spine_03', (0, 1, 0)), v3(.7 * s, .3, -.9), 56, 30)
    return p


# ================================================================ swung round and let go
def swing(t):
    return tr(t, (0, 0), (.14, 0), (.30, 30), (.50, 108), (.66, 158), (.80, 176), (1.35, 180))


STEPS = dict(l=[(.12, .26), (.42, .56)], r=[(.26, .42), (.56, .70)])


def step(S, t, place, at, hs=.07):
    """a foot that stands on the ground while its owner goes round, and takes the steps of STEPS: `place` says where its owner is"""
    def ideal(u):
        x, y, a = place(u)
        return Z(a) @ np.asarray(at, float) + v3(x, y, 0), a
    seq = STEPS[S]
    now, ang = ideal(0)
    lift = 0.
    for t0, t1 in seq:
        aim, b = ideal(min(t1 + .06, .74))
        k = sm(t0, t1, t)
        now, ang = now * (1 - k) + aim * k, ang * (1 - k) + b * k
        lift = max(lift, hs * np.sin(np.pi * np.clip((t - t0) / (t1 - t0), 0, 1)))
    return now + v3(0, 0, lift), ang


def _on_feet(p, place, t, stance, pole=.10, heel=0.):
    x, y, a = place(t)
    for S in 'lr':
        s = 1 if S == 'l' else -1
        q, g = step(S, t, place, stance[S][:3])
        loc = Z(-a) @ (q - v3(x, y, 0))
        yw = g - a + stance[S][3]
        leg(p, S, loc, Z(yw) @ v3(pole * s, -1, .05), heel, yw * s)


def fling_him(t):
    """over his own root, which goes round her"""
    p = Pose()
    pull = sm(.10, .30, t)
    at = tr(t, (0, (0, .02, .867)), (.14, (0, -.03, .860)), (.32, (-.04, -.12, .820)), (.54, (-.08, -.06, .800)), (.66, (-.06, .02, .820)), (.86, (0, .10, .70)), (1.35, (0, .10, .70)))
    lean = tr(t, (0, 4), (.14, 14), (.32, 26), (.54, 12), (.66, -6), (.86, -22), (1.35, -22))
    roll = tr(t, (0, 0), (.20, 4), (.40, 16), (.60, 18), (.86, 4))
    s = tr(t, (0, 3), (.32, 12), (.66, 2), (.86, -4))
    body(p, at, (lean, roll, tr(t, (0, -30), (.3, 14), (.66, 20), (.9, 10))), (s, roll * .4, 4), (s, roll * .4, 4), (s, 0, 4), (tr(t, (0, 0), (.14, -14), (.5, 8), (.7, 16)) * .5,), (tr(t, (0, 0), (.14, -10), (.5, 6), (.7, 14)),))
    _on_feet(p, lambda u: place_('Fling', 1, u), t, dict(l=(.125, -.12, .092, 6), r=(-.16, .20, .092, -26)))
    c, G = p.world('spine_03')[1], p.world('spine_03')[0]
    hand(p, 'r', tr(t, (0, c + v3(-.10, -.18, .12)), (.12, c + v3(-.10, -.36, .06)), (.32, c + v3(.02, -.52, .02)), (.62, c + v3(.04, -.50, .06)), (.80, c + v3(-.20, -.44, .20)), (1.35, c + v3(-.30, -.36, .20))), tr(t, (0, (.1, -.4, .9)), (.2, (.2, -1, 0)), (1., (-.2, -.9, .4))), (.9, 0, -.4), (-.7, .3, -.8), tr(t, (0, 70), (.3, 30)), 20)
    hand(p, 'l', c + G @ tr(t, (0, (.05, -.34, .18)), (.2, (.24, -.36, .10)), (.45, (.46, -.22, .14)), (.7, (.48, -.20, .24)), (1.35, (.46, -.16, .20))), G @ tr(t, (0, (-.1, -.5, .85)), (.3, (.4, -.8, .3))), G @ v3(-.2, -.3, -.9), G @ v3(.6, .4, -.7), tr(t, (0, 70), (.25, 14)), 14)
    return p


def fling_her(t):
    q = fling_him(t)
    hp, me = place_('Fling', 1, t), place_('Fling', 0, t)

    def pt(v):
        w = Z(hp[2]) @ v + v3(hp[0], hp[1], 0)
        return Z(-me[2]) @ (w - v3(me[0], me[1], 0))
    di = lambda v: Z(hp[2] - me[2]) @ np.asarray(v, float)
    p = Pose()
    at = tr(t, (0, (0, .02, .867)), (.14, (0, -.05, .835)), (.32, (.01, .06, .780)), (.54, (.02, .05, .800)), (.66, (.0, -.06, .820)), (.80, (0, -.07, .800)), (1.10, (0, .01, .840)), (1.35, (0, .02, .867)))
    lead = tr(t, (0, -30), (.14, -26), (.34, 14), (.54, 20), (.66, 26), (.80, 20), (1.10, -20), (1.35, -30))
    pit = tr(t, (0, 4), (.14, 9), (.32, -8), (.54, -6), (.66, 10), (.80, 14), (1.1, 6), (1.35, 4))
    s = tr(t, (0, 3), (.32, -1), (.66, 6), (.80, 8), (1.35, 3))
    body(p, at, (pit, 0, 0), (s, 0, lead * .2), (s, 0, lead * .2), (s, 0, lead * .2), (0, 0, -lead * .4), (tr(t, (0, 0), (.7, -8), (1.1, 0)), 0, -lead * .5))
    p.Q['pelvis'] = Z(lead) @ X(pit)
    _on_feet(p, lambda u: place_('Fling', 0, u), t, dict(l=(.125, -.13, .092, 8), r=(-.17, .19, .092, -34)))
    c = p.world('spine_03')[1]
    for S in 'lr':
        s_, m = side(S)
        hand(p, S, c + v3(.07 * s_, tr(t, (0, -.30), (.66, -.44), (.80, -.52), (1.1, -.32)), tr(t, (0, .16), (.7, .04), (1.1, .14))), (-.1 * s_, -.6, .8), (-s_, 0, -.1), (.55 * s_, .3, -1), tr(t, (0, 72), (.62, 40), (.74, 10), (1.1, 72)), 30)
    # his right wrist and the elbow over it, one hand on each
    f = unit(q.world('hand_r')[1] - q.world('lowerarm_r')[1])
    k = sm(.01, .12, t) * (1 - sm(.64, .74, t))
    grab(p, 'l', k, pt(q.world('hand_r')[1] - f * .05), np.cross(di(f), (0, 0, 1)), (0, 0, -1), (.8, .3, -.6))
    k = sm(.05, .17, t) * (1 - sm(.62, .72, t))
    e = q.world('lowerarm_r')[1]
    grab(p, 'r', k, pt(e - unit(e - q.world('upperarm_r')[1]) * .06), -np.cross(di(unit(e - q.world('upperarm_r')[1])), (0, 0, 1)), di((1, 0, .2)), (-.8, .3, -.6))
    k = max(1 - sm(0, .10, t), sm(.95, 1.30, t))
    if k > 0:
        g = F.pose(GUARD)
        p = p.mix(g, k)
    return p


def place_(n, i, t):
    """where one of the two stands, in the place she began in"""
    x, y, a = root(n, i, t)
    if not i:
        return x, y, a
    q = over(n, v3(x, y, 0))
    return q[0], q[1], a + 180.


_made = {}


def C_(n, i):
    if (n, i) not in _made:
        _made[n, i] = dict(Catch=(_catch_her, _catch_him), Clinch=(_clinch_her, _clinch_him), Toss=(_toss_her, None), Disarm=(_disarm_her, _disarm_him), Wall=(_wall_her, _wall_him))[n][i]()
    return _made[n, i]


DRAWN = dict(Catch=(catch_her, catch_him), Clinch=(clinch_her, clinch_him), Toss=(toss_her, toss_him), Disarm=(disarm_her, disarm_him), Sweep=(sweep_her, sweep_him), Wall=(wall_her, wall_him), Fling=(fling_her, fling_him))
LOCAL = {('Sweep', 0), ('Fling', 0), ('Fling', 1)}         # drawn over the root already
TURN = dict(Toss=(180., .10, .40))                  # she ends up facing the other way


def root(n, i, t):
    """where the feet of the one (0 she, 1 he) have got to: x to the left, y back, turned to the left"""
    n = 'Sweep' if n == 'Lever' else n
    if n == 'Toss' and i:
        return 0., 0., 0.                            # his are left where they were: from LET on he is a falling body
    if n == 'Sweep':
        return (0., 0., 0.) if i else tuple(tr(t, (.02, (0, 0, 0)), (.18, (.16, -.24, 0)), (.60, (.18, -.45, 0)), (.92, (.38, -1.10, -30)), (1.3, (.42, -1.18, -40)), (1.95, (.42, -1.18, -40))))
    if n == 'Fling':
        a = swing(t)
        if not i:
            return tr(t, (.02, 0), (.3, .04), (1.35, .04)), tr(t, (.02, 0), (.3, -.06), (1.35, -.06)), a
        b = tr(t, (0, 0), (.16, 0), (.32, 22), (.52, 96), (.66, 146), (.72, 162), (1.35, 162))
        R = tr(t, (0, .80), (.16, .74), (.40, .76), (.66, .92), (.80, 1.25), (1.35, 1.25))
        w = Z(b) @ v3(0, -R, 0) + v3(.0, 0., 0)
        q = over('Fling', w)
        return q[0], q[1], b
    f, r = C_(n, i).root(min(t, C_(n, i).T))
    a = 0.
    if not i and n in TURN:
        g, t0, t1 = TURN[n]
        a = g * sm(t0, t1, t)
    return -r, -f, a


def pose(n, i, t):
    p = DRAWN[n][i](min(t, LONG[n]))
    return p if (n, i) in LOCAL else rooted(p, *root(n, i, t))


import av_tussle                                                       # the struggle over a gun (Agent 6)
av_tussle.into(globals())
import av_finish                                                       # what momentum buys (Agent 3)
av_finish.into(globals())
import av_lever                                                        # the one with the staff (Agent 2)
av_lever.into(globals())
PAIRS = {}
for _n in DRAWN:
    A.CLIPS['Pair_' + _n] = ((lambda u, n=_n: pose(n, 0, u * LONG[n])), LONG[_n], 0)
    A.CLIPS['Paired_' + _n] = ((lambda u, n=_n: pose(n, 1, u * LONG[n])), LONG[_n], 0)

    def _place(u, n=_n):
        t = u * LONG[n]
        x, y, a = root(n, 0, t)
        q = over(n, v3(*root(n, 1, t)[:2], 0))
        return (x, y, a), (q[0], q[1], root(n, 1, t)[2] + 180.)
    PAIRS[_n] = ('Pair_' + _n, 'Paired_' + _n, _place)
