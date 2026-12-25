"""Avocet: what a full strip of momentum buys: one finisher on somebody who stands, but has lost his balance. No slow motion, nobody waits for it: all
three are over in less than two seconds, and from the last blow on he is a falling body.
  EndOpen   held by the collar: a fist under his ribs, the uppercut as he folds over it, and as he totters back the heel of her boot
  EndWall   driven back against the wall behind him, a blow in the belly, and as he comes forward off it a palm under the chin that puts him back
  EndGun    his gun out of his hands, the butt of it across his jaw, and a kick that he takes with him
  EndShaft  with the staff: the foot of it in his ribs, up under his chin, and the whole swing of it takes him off his feet
Taken in by av_grab.py, drawn the way that file explains (read its head first). Look and measure: av_pair.py look <png> EndOpen, touch EndOpen"""
import numpy as np
import av_fight as F
import av_fist as H
from av_fight import key, GUARD, AT, foot, stand
from av_take import tr
from ck import v3, unit, sm

NAMES = ('EndOpen', 'EndWall', 'EndGun', 'EndShaft')
GAP = dict(EndOpen=.90, EndWall=.80, EndGun=.95, EndShaft=.95)
LONG = dict(EndOpen=1.85, EndWall=1.90, EndGun=2.00, EndShaft=1.72)
CUT = dict(EndOpen=1.62, EndWall=1.66, EndGun=1.78, EndShaft=1.60)
LET = dict(EndOpen=1.07, EndWall=1.18, EndGun=1.23, EndShaft=.99)
SPEED = dict(EndOpen=(-430, 0, 170), EndWall=(50, 0, 0), EndGun=(-420, 0, 150), EndShaft=(-190, 330, 150))
ROOM = dict(EndOpen=[[-70, 0], [-140, 0], [-210, 0]], EndWall=[], EndGun=[[-70, 0], [-140, 0], [-200, 0]], EndShaft=[[-70, 10], [-140, 60]])
CUES = dict(EndOpen=[(.09, 'Grab'), (.28, 'Blow'), (.60, 'Blow'), (1.05, 'Blow')],
            EndWall=[(.09, 'Grab'), (.42, 'Wall'), (.78, 'Blow'), (1.16, 'Blow')],
            EndGun=[(.09, 'Grab'), (.44, 'Take'), (.72, 'Blow'), (1.21, 'Blow')],
            EndShaft=[(.17, 'Blow'), (.48, 'Blow'), (.98, 'Blow')])


def kicked(at, f, r):
    """a boot in the chest: folded round it with the arms thrown ahead, and the feet leave the ground"""
    return key(GUARD, root=(f, r), hip=(0, .110, -.060), hipr=(-6, 0, 4), sp=(0, 0, 26), gaze=(0, 26, 0), sh=(8, 16, 8, 16), fl=foot('l', f, r, lift=.02, pitch=-10), fr=foot('r', f, r, pitch=20),
               hl=('u', .20, -.46, .02), hr=('u', -.20, -.44, .00), al=(0, .2), ar=(0, .2))


def kick(t, f, S, r=0., r1=None):
    """heavy_fwd from its knee on: the sole arrives at t, she stands f ahead before it and S further when it does"""
    r1 = r if r1 is None else r1
    ks = []
    C = F.heavy_fwd()
    for q, d in ((.19, -.165), (.275, -.080), (.355, 0.), (.405, .050)):
        k = C.row(q)
        g = sm(-.30, 0, d)
        ks.append((t + d, g, k, q))
    out = []
    from av_grab import moved
    for a, g, k, q in ks:
        s0 = k[AT['root']][0]
        out.append((a, moved(k, f + S * g - s0, r + (r1 - r) * g)))
    return out


def after(t, f, r, T):
    """down from the kick and back into the stance"""
    return [(t + .24, key(GUARD, root=(f, r), hip=(.030, -.050, -.090), hipr=(-14, 4, 0), sp=(-7, -2, 9), fl=foot('l', f, r, yaw=8), fr=(.03 + r, -.28 - f, .300, 6, 0), kr=(-.10, -.80, .60), hl=('u', .080, -.290, .170), hr=('u', -.190, -.070, .080))),
            (t + .44, key(GUARD, root=(f + .06, r), hip=(.006, -.020, -.130), hipr=(-6, 0, 7), sp=(-2, 0, 13), fl=foot('l', f, r, pitch=10, yaw=6), fr=(.05 + r, -.16 - f, 0, 8, 20), hl=('u', .080, -.300, .150), hr=('u', -.150, -.150, .120))),
            (t + .62, key(stand(f, r), hip=(.004, .012, -.110), fr=foot('r', f - .02, r, lift=.03, pitch=18))), (T, stand(f, r))]


# ================================================================ in the open
def _open_him():
    from av_grab import splice, moved
    b = dict(hl=('u', .22, -.30, -.02), hr=('u', -.22, -.26, -.06), al=(0, .4), ar=(0, .4))
    S = F.stagger_up()
    ks = [(0, GUARD),
          (.12, key(GUARD, root=(.05, 0), hip=(0, .020, -.090), sp=(-6, 0, 10), gaze=(0, 0, 0), sh=(10, 8, 10, 4), **b)),
          (.27, key(GUARD, root=(.05, 0), hip=(0, .030, -.090), sp=(-6, 0, 8), gaze=(0, 0, 0), sh=(10, 8, 10, 4), **b), .3),
          (.34, key(GUARD, root=(-.03, 0), hip=(0, .130, -.080), hipr=(-20, 0, 18), sp=(-4, 0, 30), gaze=(0, 26, 0), sh=(12, 14, 12, 14), fr=foot('r', pitch=30), hl=('u', .17, -.34, -.10), hr=('u', -.17, -.30, -.14), al=(0, .4), ar=(0, .4))),
          (.46, key(GUARD, root=(-.03, 0), hip=(0, .120, -.130), hipr=(-20, 0, 18), sp=(-4, 0, 30), gaze=(0, 4, 0), sh=(8, 12, 8, 12), fr=foot('r', -.06, pitch=20), hl=('u', .10, -.24, -.20), hr=('u', -.10, -.22, -.22), al=(0, .6), ar=(0, .6))),
          (.59, key(GUARD, root=(-.02, 0), hip=(0, .100, -.120), hipr=(-20, 0, 16), sp=(-4, 0, 28), gaze=(0, -6, 0), sh=(8, 10, 8, 10), fr=foot('r', -.06, pitch=20), hl=('u', .10, -.24, -.18), hr=('u', -.10, -.22, -.20), al=(0, .6), ar=(0, .6)), .4)]
    q = splice(S, .05, .64, -.02, 0)
    ks += [k for k in q if k[0] < 1.02]
    f = -.02 + S.root(.46)[0] - S.root(.05)[0]
    return F.Clip(ks + [(1.12, kicked(1.12, f - .08, 0)), (LONG['EndOpen'], kicked(1.12, f - .10, 0))], LONG['EndOpen'], lead=dict(head=.010))


def _open_her():
    f = .27
    foot = lambda S, a=0., r=0., **k: F.foot(S, a, r, **{**k, "wide": .075 * (S == "l" and a > 0)})      # her lead leg goes in beside his
    g = dict(hl=('u', .08, -.40, .02))
    ks = [(0, GUARD),
          (.10, key(GUARD, root=(f * .45, 0), hip=(-.010, .020, -.130), hipr=(-34, -2, 6), sp=(-14, -4, 12), gaze=(2, 6, 0), fl=foot('l', f * .8, lift=.03, pitch=-6), fr=foot('r', pitch=24), hr=('u', -.200, -.020, -.020), pr=(-.6, 1, -.3), **g)),
          (.19, key(GUARD, root=(f * .85, 0), hip=(-.010, .010, -.200), hipr=(-34, -2, 10), sp=(-18, -5, 16), gaze=(2, 0, 0), fl=foot('l', f), fr=foot('r', .06, pitch=36, yaw=24), hr=('u', -.240, .040, -.160), pr=(-.6, 1, -.3), sh=(4, 8, 2, -8), **g)),
          (.28, key(GUARD, root=(f, 0), hip=(.014, -.070, -.190), hipr=(24, 2, 13), sp=(26, 5, 14), gaze=(-2, 4, 0), fl=foot('l', f), fr=foot('r', .08, pitch=54, yaw=4), hr=('u', -.02, -.38, -.28), pr=(-.9, .5, -.2), sh=(8, 2, 6, 16), **g), .5),
          (.33, key(GUARD, root=(f, 0), hip=(.016, -.080, -.186), hipr=(28, 2, 13), sp=(30, 6, 14), gaze=(-2, 6, 0), fl=foot('l', f), fr=foot('r', .08, pitch=56, yaw=2), hr=('u', .0, -.40, -.27), pr=(-.9, .5, -.2), sh=(8, 2, 6, 16), **g), 0),
          (.47, key(GUARD, root=(f, 0), hip=(-.020, .030, -.240), hipr=(-34, -4, 10), sp=(-20, -12, 18), gaze=(4, 2, 0), fl=foot('l', f), fr=foot('r', .10, pitch=30), hr=('u', -.24, -.02, -.24), pr=(-.6, 1, -.2), ar=(40, 1), sh=(7, 6, -4, -8), **g), .5),
          (.60, key(GUARD, root=(f + .04, 0), hip=(.014, -.060, -.066), hipr=(28, 2, -1), sp=(24, 6, -6), gaze=(-2, -4, 0), fl=foot('l', f, pitch=8), fr=foot('r', .16, pitch=56, yaw=4), hr=('u', -.02, -.40, .12), pr=(-.4, .5, -1), ar=(78, 1), sh=(3, -2, 12, 12), hl=('u', .14, -.20, .12)), .9),
          (.68, key(GUARD, root=(f + .04, 0), hip=(.018, -.050, -.026), hipr=(40, 4, -6), sp=(32, 10, -14), gaze=(-6, -8, 0), fl=foot('l', f, pitch=20), fr=foot('r', .18, pitch=62, yaw=0), hr=('u', .06, -.26, .33), pr=(-.4, .2, -1), ar=(84, 1), sh=(3, -6, 18, 10), hl=('u', .15, -.12, .12)), .2)]
    ks += kick(1.05, f + .04, .13)
    e = f + .17
    return F.Clip(ks + after(1.05, e, 0, LONG['EndOpen']), LONG['EndOpen'], lead=dict(hips=.022, trunk=.008))


# ================================================================ at a wall
def _wall_him(G):
    from av_grab import moved
    C = G['_wall_him']()
    D = -.62
    ks = [(a, C.row(a)) for a in np.arange(0, .775, .055)] + [(.785, C.row(.775))]
    fr, fl = (.13, .09 - D, 0, 0, 20), (.12, -.14 - D, 0, 0, 6)
    up = dict(root=(D, 0), fr=fr, fl=fl)
    ks += [(.84, key(GUARD, **up, hip=(0, .020, -.130), hipr=(0, 0, 15), sp=(0, 0, 28), gaze=(0, 22, 0), sh=(12, 14, 12, 14), hl=('u', .17, -.34, -.12), hr=('u', -.17, -.32, -.14), al=(0, .4), ar=(0, .4))),
           (1.02, key(GUARD, **up, hip=(0, -.010, -.150), hipr=(0, 0, 18), sp=(2, 0, 30), gaze=(0, 8, 0), sh=(8, 12, 8, 12), hl=('u', .11, -.24, -.20), hr=('u', -.11, -.22, -.22), al=(0, .6), ar=(0, .6))),
           (1.15, key(GUARD, **up, hip=(0, -.010, -.140), hipr=(0, 0, 14), sp=(2, 0, 24), gaze=(0, 0, 0), sh=(8, 10, 8, 10), hl=('u', .12, -.24, -.18), hr=('u', -.12, -.22, -.20), al=(0, .5), ar=(0, .5)), .4),
           (1.22, key(GUARD, **up, hip=(0, .050, -.070), hipr=(0, 0, -2), sp=(2, 0, -6), gaze=(0, -34, 0), sh=(14, -6, 14, -6), hl=('u', .36, -.12, .02), hr=('u', -.36, -.10, .00), al=(0, .1), ar=(0, .1))),
           (LONG['EndWall'], key(GUARD, **up, hip=(0, .050, -.160), hipr=(0, 0, 0), sp=(4, 0, 6), gaze=(8, 20, 6), hl=('u', .30, -.12, -.30), hr=('u', -.30, -.10, -.32), al=(0, .1), ar=(0, .1)))]
    return F.Clip(ks, LONG['EndWall'], lead=dict(head=.006))


def _wall_her(G):
    C = G['_wall_her']()
    D = .70
    at = lambda q: (D * q, 0)
    ks = [(a, C.row(a)) for a in np.arange(0, .775, .055)] + [(.785, C.row(.775)), (.835, C.row(.835), .3)]
    fl = foot('l', D, 0, yaw=2)
    ks += [(1.00, key(GUARD, root=at(1), hip=(-.016, .030, -.230), hipr=(-40, -3, 8), sp=(-22, -8, 16), gaze=(4, 0, 0), fl=fl, fr=foot('r', *at(.80), pitch=28), hl=('u', .08, -.34, .04), hr=('u', -.22, -.02, -.16), pr=(-.7, 1, -.3), ar=(20, .3), sh=(6, 6, 0, -8)), .5),
           (1.16, key(GUARD, root=at(1), hip=(.016, -.090, -.080), hipr=(30, 2, 4), sp=(28, 6, 2), gaze=(-2, -4, 0), fl=fl, fr=foot('r', *at(.88), pitch=56, yaw=4), hl=('u', .15, -.18, .10), hr=('u', -.02, -.44, .22), pr=(-.6, .4, -.9), ar=(20, 0), sh=(4, -4, 12, 16)), .8),
           (1.25, key(GUARD, root=at(1), hip=(.018, -.100, -.074), hipr=(34, 2, 4), sp=(32, 7, 2), gaze=(-2, -2, 0), fl=fl, fr=foot('r', *at(.88), pitch=58, yaw=2), hl=('u', .15, -.17, .10), hr=('u', -.02, -.48, .24), pr=(-.6, .4, -.9), ar=(20, 0), sh=(4, -4, 12, 16)), 0),
           (1.48, key(stand(D * .90), hip=(0, .020, -.100), hipr=(-14, 0, 4), fr=foot('r', D * .80, lift=.03, pitch=20), fl=foot('l', D, 0, pitch=4))),
           (1.68, key(stand(D * .74), hip=(0, .020, -.090), fl=foot('l', D * .84, lift=.02))), (LONG['EndWall'], stand(D * .70))]
    return F.Clip(ks, LONG['EndWall'], lead=dict(hips=.02))


# ================================================================ his own gun
def _gun_him(G):
    from av_grab import splice
    C = G['_disarm_him']()
    ks = [(a, C.row(a)) for a in np.arange(0, .775, .055)] + [(.78, C.row(.78))]
    S = F.stagger(-1, .30, .70)
    f, r = C.root(.78)
    q = [k for k in splice(S, .10, .88, f, r) if k[0] < 1.17]
    # the head is still turned from the blow while the feet look for a hold
    for a, k in q:
        k[AT['gaze']][0] -= 40 * (1 - sm(.88, 1.14, a))
    e = q[-1][1][AT['root']]
    return F.Clip(ks + q + [(1.28, kicked(1.28, e[0] - .10, e[1])), (LONG['EndGun'], kicked(1.28, e[0] - .12, e[1]))], LONG['EndGun'])


def _gun_her(G):
    C = G['_disarm_her']()
    ks = [(a, C.row(a)) for a in np.arange(0, .775, .055)] + [(.80, C.row(.80), .3)]
    f, r = C.root(.80)
    ks += [(1.00, key(GUARD, root=(f, r), hip=(.010, -.020, -.120), hipr=(-10, 0, 6), sp=(-2, 0, 11), gaze=(0, 8, 0), fl=foot("l", f, r, yaw=10), fr=foot("r", f - .10, r, lift=.02, pitch=26), hl=("u", .080, -.290, .160), hr=("u", -.150, -.180, .100)))] + kick(1.21, f, .04, r)
    return F.Clip(ks + after(1.21, f + .04, r, LONG['EndGun']), LONG['EndGun'], lead=dict(hips=.02, trunk=.008))


# ================================================================ with the staff
def _shaft_him():
    from av_grab import splice, moved, farther
    b = dict(hl=('u', .22, -.28, -.02), hr=('u', -.22, -.24, -.06), al=(0, .4), ar=(0, .4))
    S, W = farther(F.stagger_up(), .75), F.stagger_spin(-1)
    ks = [(0, GUARD),
          (.16, key(GUARD, hip=(0, .020, -.090), sp=(-6, 0, 6), gaze=(0, 2, 0), **b), .4),
          (.22, key(GUARD, root=(-.05, 0), hip=(0, .110, -.090), hipr=(-24, 0, 16), sp=(-6, 0, 28), gaze=(0, 22, 0), sh=(10, 12, 10, 12), fr=foot('r', -.05, pitch=26), hl=('u', .15, -.32, -.08), hr=('u', -.15, -.28, -.12), al=(0, .4), ar=(0, .4))),
          (.36, key(GUARD, root=(-.07, 0), hip=(0, .100, -.120), hipr=(-22, 0, 14), sp=(-6, 0, 26), gaze=(0, 4, 0), sh=(8, 10, 8, 10), fr=foot('r', -.10, pitch=18), hl=('u', .12, -.26, -.16), hr=('u', -.12, -.22, -.18), al=(0, .5), ar=(0, .5))),
          (.47, key(GUARD, root=(-.07, 0), hip=(0, .090, -.110), hipr=(-22, 0, 12), sp=(-6, 0, 20), gaze=(0, -4, 0), sh=(8, 8, 8, 8), fr=foot('r', -.10, pitch=18), hl=('u', .14, -.26, -.14), hr=('u', -.14, -.22, -.16), al=(0, .5), ar=(0, .5)), .4)]
    ks += [k for k in splice(S, .05, .52, -.07, 0) if k[0] < .95]
    e = -.07 + S.root(.48)[0] - S.root(.05)[0]
    ks.append((.97, moved(S.row(.50), e - S.root(.50)[0], 0)))
    for t, q in ((1.02, .06), (1.12, .16), (LONG['EndShaft'], .20)):
        k = W.row(q)
        g, a = W.root(q)
        ks.append((t, moved(k, e - .06 - g, .06 - a)))
    return F.Clip(ks, LONG['EndShaft'], lead=dict(head=.010))


def _shaft_her():
    from av_grab import moved
    import av_spear as W
    ks = []
    # the clips one after another, each from the ground the last one has won: its second, when it is now, how far she stands ahead then
    for C, rows in ((W.butt(), ((0, 0, 0), (.08, .09, .06), (.16, .17, .14), (.21, .23, .15))),
                    (W.light_3(), ((.11, .37, .18), (.21, .475, .29), (.29, .56, .30))),
                    (W.heavy(), ((.24, .84, .30), (.36, .95, .36), (.44, 1.03, .40), (.53, 1.11, .42), (.60, 1.17, .42), (.88, 1.42, .42), (1.16, LONG['EndShaft'], .42)))):
        for q, t, f in rows:
            k = C.row(q) if q else F.HGUARD
            ks.append((t, moved(k, f - k[AT['root']][0], 0)))
    return F.Clip(ks, LONG['EndShaft'], lead=dict(hips=.020))


def into(G):
    """into the tables of av_grab.py"""
    for k in ('GAP', 'LONG', 'LET', 'CUT', 'ROOM', 'CUES', 'SPEED'):
        G[k].update(globals()[k])
    G['FALLS'] = tuple(G['FALLS']) + NAMES
    fig, Seen, C_, made, arm = (G[k] for k in ('fig', 'Seen', 'C_', '_made', 'arm'))
    made['EndOpen', 0], made['EndOpen', 1] = _open_her(), _open_him()
    made['EndWall', 0], made['EndWall', 1] = _wall_her(G), _wall_him(G)
    made['EndGun', 0], made['EndGun', 1] = _gun_her(G), _gun_him(G)

    made['EndShaft', 0], made['EndShaft', 1] = _shaft_her(), _shaft_him()

    def fist(p, S, k, at, d, palm, pole, curl=84):
        # the knuckles there, going the way d; two centimetres in, for it is a blow
        d = unit(d)
        palm = unit(palm - d * np.dot(palm, d))
        arm(p, S, k, np.asarray(at, float) - d * .075, d, palm, pole, curl, 46)

    def him(n):
        return lambda t: fig(C_(n, 1), t)

    def open_her(t):
        h = Seen('EndOpen', him('EndOpen')(t))
        p = fig(C_('EndOpen', 0), t)
        q = h.on('spine_03', v3(-.080, -.150, 1.400))
        k = sm(.02, .10, t) * (1 - sm(.58, .66, t))
        arm(p, 'l', k, q - h.way('spine_03', (0, .085, .06)), h.way('spine_03', (.25, .35, .85)), h.way('spine_03', (0, 1, 0)), v3(.7, .3, -.9), 56, 30)
        q = h.on('spine_02', v3(.02, -.150, 1.120))
        fist(p, 'r', sm(.20, .28, t) * (1 - sm(.33, .42, t)), q, (.10, -1, .15), (.9, 0, .3), v3(-.8, .7, -.4))
        q = h.on('head', v3(0, -.100, 1.500))
        fist(p, 'r', sm(.50, .60, t) * (1 - sm(.62, .69, t)), q, (.0, -.30, 1), (0, 1, .3), v3(-.4, .4, -1))
        return p

    def wall_her(t):
        h = Seen('EndWall', him('EndWall')(t))
        p = fig(C_('EndWall', 0), t)
        for S, off in (('l', sm(1.12, 1.24, t)), ('r', sm(.50, .60, t))):
            s = 1 if S == 'l' else -1
            q = h.on('spine_03', v3(-.085 * s, -.150, 1.400))
            k = sm(.02, .11, t) * (1 - off)
            arm(p, S, k, q - h.way('spine_03', (0, .085, .06)), h.way('spine_03', (.25 * s, .35, .85)), h.way('spine_03', (0, 1, 0)), v3(.7 * s, .3, -.9), 56, 30)
        # the heel of the hand under his chin, the fingers up along his cheek
        q = h.on('head', v3(0, -.110, 1.500))
        k = sm(1.04, 1.16, t) * (1 - sm(1.27, 1.40, t))
        arm(p, 'r', k, q + v3(0, .035, -.045), (0, -.45, .9), (0, -.9, .45), v3(-.6, .4, -.9), 14, 10)
        return p

    def gun_her(t):
        q = him('EndGun')(t)
        p = fig(C_('EndGun', 0), t)
        if t < .60:
            # until the gun is hers both are where Disarm has them, and so are her hands
            return G['disarm_her'](t)
        return p

    G['DRAWN'].update(EndOpen=(open_her, him('EndOpen')), EndWall=(wall_her, him('EndWall')), EndGun=(gun_her, him('EndGun')), EndShaft=(lambda t: F.pose(C_('EndShaft', 0).row(t)), him('EndShaft')))
    G['LOCAL'].add(('EndShaft', 0))                                       # over her own root already, and the staff with her
