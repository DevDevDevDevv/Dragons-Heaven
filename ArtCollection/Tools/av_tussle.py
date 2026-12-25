"""Avocet: the struggle over a gun. He has it on her, she gets both hands on it before he can fire, and for most of a second it goes to and fro between
them; then one of two things happens, and until SAME seconds both ways are the same movement, so that the game may still go over from the one to the other:
  Tussle      she tears the muzzle up over his shoulder, puts a knee in under it and thrusts him off
  TussleLost  he gets the gun across between them and pushes her off with it, and has it on her again
And his straight turned aside:
  Counter     her left hand sweeps the fist past her, she is beside him before he has it back: the right into his ribs, the left across his jaw
Taken in by av_grab.py, drawn the way that file explains (read its head first)."""
import numpy as np
import av_fight as F
import av_fist as H
from av_fight import key, GUARD, AT, foot, stand
from av_take import tr, way
from ck import v3, unit, sm

SAME = .92
NAMES = ('Tussle', 'TussleLost', 'Counter')
GAP = dict(Tussle=.95, TussleLost=.95, Counter=.95)
LONG = dict(Tussle=1.95, TussleLost=2.05, Counter=1.60)
CUT = dict(Tussle=1.72, TussleLost=1.80, Counter=1.30)
LET = dict(Tussle=1.36, TussleLost=1.30, Counter=.76)
ROOM = dict(Tussle=[[-70, 0]], TussleLost=[], Counter=[[-60, 10]])
CUES = dict(Tussle=[(.10, 'Grab'), (.44, 'Pull'), (.92, 'Pull'), (1.17, 'Blow'), (1.36, 'Shove')], TussleLost=[(.10, 'Grab'), (.44, 'Pull'), (.92, 'Pull'), (1.22, 'Shove')], Counter=[(.06, 'Grab'), (.30, 'Blow'), (.54, 'Blow')])


def _him_same():
    """his part until SAME: the gun is his, both hands on it, and he hauls it back towards his hip while she hangs on to it"""
    a = F.pistol_aim(0).row(0)
    two = dict(hl=('m', -.02, -.46, 1.22), al=(0, .9))
    g = lambda x, y, z, d, **k: key(a, hr=('m', x, y, z), td=d, **k)
    return a, g, [
        (0, a),
        (.10, g(-.14, -.50, 1.35, (-.45, -.85, .10), sp=(8, 0, 8))),
        (.26, g(-.12, -.44, 1.30, (-.50, -.62, .60), root=(.05, 0), hip=(0, -.02, -.110), hipr=(-14, 0, 8), sp=(4, 2, 14), gaze=(0, 10, 0), sh=(4, 6, 10, 6), fr=foot('r', pitch=30))),
        (.44, g(-.10, -.33, 1.20, (-.10, -.66, .74), root=(-.02, 0), hip=(0, .070, -.140), hipr=(-30, 0, -6), sp=(-14, -3, -4), gaze=(2, 16, 0), sh=(6, 4, 8, -8), fl=foot('l', pitch=-8))),
        (.66, g(-.16, -.48, 1.32, (-.62, -.38, .68), root=(.04, 0), hip=(0, -.030, -.110), hipr=(-10, 0, 9), sp=(6, 5, 14), gaze=(-4, 12, 0), sh=(4, 8, 11, 8), fr=foot('r', pitch=34))),
        (SAME, g(-.08, -.32, 1.22, (.12, -.58, .80), root=(-.04, 0), hip=(0, .080, -.150), hipr=(-32, 0, -7), sp=(-18, -4, -4), gaze=(4, 16, 0), sh=(7, 4, 9, -9), fl=foot('l', pitch=-10))),
    ]


def _him(lost):
    a, g, ks = _him_same()
    if lost:
        ks += [(1.06, g(-.17, -.26, 1.28, (.92, -.20, .30), root=(.02, 0), hip=(0, .020, -.150), hipr=(-20, 0, 6), sp=(-8, 0, 10), gaze=(2, 12, 0), sh=(6, 0, 6, -4), fl=foot('l', .06, lift=.02))),
               (1.22, g(-.19, -.60, 1.30, (.96, -.16, .20), root=(.12, 0), hip=(0, -.090, -.130), hipr=(-8, 0, 12), sp=(-2, 0, 14), gaze=(0, 10, 0), sh=(6, 14, 6, 13), fl=foot('l', .14), fr=foot('r', pitch=48, yaw=22)), .5),
               (1.30, g(-.19, -.62, 1.30, (.96, -.18, .18), root=(.12, 0), hip=(0, -.094, -.130), hipr=(-8, 0, 12), sp=(-2, 0, 14), gaze=(0, 9, 0), sh=(6, 15, 6, 14), fl=foot('l', .14), fr=foot('r', pitch=48, yaw=22)), 0),
               (1.58, g(-.17, -.40, 1.28, (.10, -.98, .02), root=(.13, 0), hip=(0, .000, -.110), sp=(6, 0, 8), fl=foot('l', .14), fr=foot('r', .10, lift=.02, pitch=20)))]
        e = a.copy()
        e[AT['root']] += (.14, 0)
        for S in 'lr':
            e[AT['f' + S]][1] -= .14
        return F.Clip(ks + [(LONG['TussleLost'], e)], LONG['TussleLost'], lead=dict(hips=.016))
    S = F.stagger_gut()
    ks += [(1.06, g(-.18, -.34, 1.50, (-.42, .10, .90), root=(.03, 0), hip=(0, .010, -.090), hipr=(-20, 0, -4), sp=(-6, 6, -10), gaze=(-8, 0, 0), sh=(6, 4, 18, 2))),
           (1.17, g(-.22, -.34, 1.42, (-.50, .02, .86), root=(.02, 0), hip=(0, .040, -.080), hipr=(-14, 0, 10), sp=(-2, 4, 20), gaze=(-2, 14, 0), sh=(10, 8, 14, 4), fr=foot('r', lift=.02, pitch=30)), .4),
           (1.25, g(-.24, -.36, 1.16, (-.62, -.40, .50), root=(-.13, 0), hip=(0, .100, -.090), hipr=(-14, 0, 18), sp=(0, 2, 27), gaze=(0, 26, 0), sh=(12, 10, 12, 8), fr=foot('r', -.10, lift=.03, pitch=26))),
           (1.36, g(-.30, -.24, 1.02, (-.72, -.56, .20), root=(-.24, 0), hip=(0, .080, -.120), hipr=(-18, 0, 12), sp=(-4, 0, 18), gaze=(0, 22, 0), sh=(8, 6, 8, 2), fr=foot('r', -.26, pitch=16)))]
    at = lambda q: (-.24 - .50 * q, 0)
    ks += [(1.50, g(-.36, -.24, 1.02, (-.72, -.62, .10), root=at(.42), hip=(0, .070, -.140), hipr=(-24, 0, -6), sp=(-8, 0, -4), gaze=(0, 12, 0), fl=foot('l', *at(.10), pitch=-10), fr=foot('r', *at(.66), lift=.03, pitch=8), sh=(10, 2, 8, -2))),
           (1.66, g(-.34, -.30, 1.02, (-.50, -.82, .06), root=at(.82), hip=(0, .040, -.160), hipr=(-28, 0, 5), sp=(-8, 0, 14), gaze=(0, 10, 0), fl=foot('l', *at(.92), lift=.03), fr=foot('r', *at(.84), pitch=8), sh=(6, 2, 6, -2))),
           (LONG['Tussle'], g(-.24, -.40, 1.12, (-.12, -.98, .02), root=at(1), hip=(0, .010, -.120), hipr=(-26, 0, 6), sp=(-2, 0, 12), gaze=(0, 8, 0), fl=foot('l', *at(1)), fr=foot('r', *at(1))))]
    return F.Clip(ks, LONG['Tussle'], lead=dict(head=.010))


def _her(lost):
    h = dict(hl=('u', .12, -.40, .06), hr=('u', -.06, -.42, .06))
    f = .30
    ks = [(0, GUARD),
          (.10, key(GUARD, root=(f * .45, 0), hip=(.02, -.010, -.110), hipr=(-18, 0, 7), sp=(-6, -5, 12), gaze=(0, 6, 0), fl=foot('l', f * .8, lift=.03, pitch=-6), fr=foot('r', pitch=26), **h)),
          (.26, key(GUARD, root=(f * .9, 0), hip=(.01, .020, -.130), hipr=(-26, 0, 2), sp=(-10, -4, 6), gaze=(0, 8, 0), fl=foot('l', f, yaw=4), fr=foot('r', .06, pitch=30), sh=(8, 8, 8, 6), **h)),
          (.44, key(GUARD, root=(f + .02, 0), hip=(.01, -.070, -.120), hipr=(-10, 0, 14), sp=(0, 3, 14), gaze=(0, 8, 0), fl=foot('l', f, yaw=4), fr=foot('r', .06, pitch=44), sh=(6, 12, 6, 12), **h)),
          (.66, key(GUARD, root=(f - .02, 0), hip=(.0, .080, -.160), hipr=(-34, 0, -4), sp=(-16, -4, 0), gaze=(2, 12, 0), fl=foot('l', f, pitch=-8, yaw=4), fr=foot('r', .06, pitch=14), sh=(9, 6, 9, 2), **h)),
          (SAME, key(GUARD, root=(f + .02, 0), hip=(.01, -.080, -.124), hipr=(-8, 0, 15), sp=(2, 4, 14), gaze=(0, 8, 0), fl=foot('l', f, yaw=4), fr=foot('r', .06, pitch=46), sh=(6, 13, 6, 13), **h))]
    if lost:
        ks += [(1.06, key(GUARD, root=(f, 0), hip=(.0, .000, -.120), hipr=(-20, 0, 2), sp=(-4, 0, 4), gaze=(0, 10, 0), fl=foot('l', f, yaw=4), fr=foot('r', .04, pitch=20), sh=(10, 8, 10, 6), **h)),
               (1.18, key(GUARD, root=(f - .06, 0), hip=(.0, .060, -.090), hipr=(-24, 0, -8), sp=(-6, 0, -14), gaze=(0, 20, 0), fl=foot('l', f, pitch=-10, yaw=4), fr=foot('r', .00, lift=.02, pitch=14), sh=(12, 8, 12, 8), hl=('u', .17, -.34, .10), hr=('u', -.18, -.30, .10), al=(0, .3), ar=(0, .3)))]
        S = H.shoved(.78)
        r = f - .06 - S.root(.10)[0]
        from av_grab import moved
        for q in (.14, .20, .27, .34, .43, .52, .62, .74, .86):
            k = moved(S.row(q), r, 0)
            ks.append((1.18 + (q - .10), k))
        ks.append((LONG['TussleLost'], ks[-1][1]))
        return F.Clip(ks, LONG['TussleLost'], lead=dict(hips=.014))
    kn = {'fl': foot('l', f, pitch=14, yaw=12), 'fr': (.080, -.50, .52, 44, 0), 'kr': (-.10, -1, .85), 'pt': (0, .8)}
    ks += [(1.04, key(GUARD, root=(f, 0), hip=(.02, .020, -.100), hipr=(-14, 0, 0), sp=(-6, -4, 2), gaze=(0, 2, 0), fl=foot('l', f, yaw=6), fr=foot('r', .10, lift=.05, pitch=40), sh=(16, 8, 18, 6), **h)),
           (1.16, key(GUARD, root=(f + .02, 0), hip=(.035, -.070, -.046), hipr=(14, 5, -16), sp=(4, 0, 6), gaze=(0, 12, 0), sh=(12, 8, 14, 8), **kn, **h), .3),
           (1.21, key(GUARD, root=(f + .02, 0), hip=(.035, -.074, -.046), hipr=(15, 5, -17), sp=(4, 0, 7), gaze=(0, 12, 0), sh=(10, 8, 12, 8), **kn, **h), .2),
           (1.36, key(GUARD, root=(f + .06, 0), hip=(.01, -.090, -.120), hipr=(-10, 0, 13), sp=(-4, 0, 13), gaze=(0, 8, 0), fl=foot('l', f, yaw=4), fr=foot('r', .16, pitch=46), hl=('u', .10, -.54, .02), hr=('u', -.12, -.52, .02), al=(0, .1), ar=(0, .1), sh=(6, 14, 6, 14)), .5),
           (1.62, key(stand(f + .06), hip=(0, .01, -.100), fr=foot('r', f, lift=.02, pitch=18))),
           (LONG['Tussle'], stand(f + .06))]
    return F.Clip(ks, LONG['Tussle'], lead=dict(hips=.016))


def _counter_him():
    from av_grab import moved, farther, splice
    C = F.light_2()
    a = moved(C.row(.215), -C.root(.215)[0], 0)
    w = lambda x, y, z: dict(hr=('m', x, y, z))
    S = farther(F.stagger_spin(1), 2.0)
    ks = [(0, a),
          (.08, key(a, root=(.03, 0), **w(.13, -.79, 1.31), hip=(.020, -.095, -.118), hipr=(36, 1, 9), sp=(33, 6, 16), sh=(5, -6, 9, 17))),
          (.19, key(a, root=(.09, 0), hip=(.030, -.120, -.130), hipr=(42, 3, 12), sp=(40, 9, 23), gaze=(-16, 14, 0), fr=(.050, .140, .015, 42, 4), **w(.27, -.66, 1.20), pr=(-.8, .2, -.5), sh=(6, -6, 6, 18))),
          (.29, key(a, root=(.11, .01), hip=(.040, -.100, -.130), hipr=(38, 2, 12), sp=(32, 2, 22), gaze=(-26, 14, 0), fr=(.050, .130, 0, 34, 8), **w(.21, -.57, 1.23), pr=(-.8, .3, -.5), hl=('u', .17, -.24, .10), sh=(6, -2, 6, 10)), .5),
          (.37, key(a, root=(.10, .04), hip=(.060, -.060, -.128), hipr=(26, -9, 14), sp=(12, -20, 26), gaze=(-14, 26, -6), fr=(.050, .120, 0, 24, 14), hr=('u', -.13, -.24, -.14), pr=(-.7, .5, -.4), hl=('u', .19, -.27, .02), al=(0, .4), ar=(0, .7), sh=(8, 2, 0, 0))),
          (.53, key(a, root=(.08, .05), hip=(.050, -.030, -.132), hipr=(10, -5, 12), sp=(2, -14, 24), gaze=(-10, 20, -4), fr=(.050, .110, 0, 18, 18), hr=('u', -.12, -.23, -.16), pr=(-.7, .5, -.4), hl=('u', .17, -.29, .04), al=(0, .5), ar=(0, .7), sh=(8, 2, 2, 0)), .5)]
    f, r = .06, .07
    return F.Clip(ks + splice(S, .07, .60, f, r)[:-1] + [(LONG['Counter'], moved(S.row(S.T), f - S.root(.07)[0], r - S.root(.07)[1]))], LONG['Counter'], lead=dict(head=.012))


def _counter_her():
    f, r = .08, -.36
    at = lambda q: (f * q, r * q)
    g = dict(hl=('u', .11, -.26, .17), hr=('u', -.13, -.20, .13), al=(0, 1), ar=(0, 1))
    ks = [(0, GUARD),
          (.08, key(GUARD, root=at(.25), hip=(.040, .000, -.110), hipr=(-34, 4, 6), sp=(-18, 9, 9), gaze=(6, 6, 0), fl=foot('l', *at(.6), lift=.030, pitch=-4), fr=foot('r', pitch=24), hr=('u', -.150, -.140, .130), ar=(0, 1), sh=(4, 6, 6, -4))),
          (.19, key(GUARD, root=at(.75), hip=(.030, .030, -.160), hipr=(-52, 3, 7), sp=(-30, 5, 12), gaze=(0, 9, 0), fl=foot('l', *at(1), yaw=-14), fr=foot('r', *at(.15), pitch=36), hr=('u', -.210, .020, .010), pr=(-.6, .9, -.4), ar=(0, 1), sh=(4, 6, 4, -12)), .8),
          (.30, key(GUARD, root=at(1), hip=(.020, -.050, -.150), hipr=(-4, 0, 9), sp=(10, 2, 14), gaze=(-10, 14, 0), fl=foot('l', *at(1), yaw=-14), fr=foot('r', *at(.35), pitch=46, yaw=10), pr=(-.6, .6, -.7), sh=(4, 0, 6, 15), hl=g['hl'], ar=(0, 1)), .7),
          (.36, key(GUARD, root=at(1), hip=(.020, -.056, -.152), hipr=(2, 0, 9), sp=(16, 3, 14), gaze=(-14, 14, 0), fl=foot('l', *at(1), yaw=-14), fr=foot('r', *at(.38), pitch=48, yaw=6), pr=(-.6, .6, -.7), sh=(4, -4, 6, 15), hl=('u', .20, -.12, .13), pl=(1, .5, 0), ar=(0, 1)), 0),
          (.45, key(GUARD, root=at(1), hip=(.026, -.020, -.130), hipr=(6, 0, 6), sp=(20, -4, 9), gaze=(-18, 10, 0), fl=foot('l', *at(1), pitch=10, yaw=-16), fr=foot('r', *at(.5), pitch=30, yaw=10), hl=('u', .27, -.06, .12), pl=(1, .7, .1), hr=g['hr'], ar=(0, 1), sh=(8, -12, 4, 0))),
          (.54, key(GUARD, root=at(1), hip=(.010, -.040, -.112), hipr=(-44, 0, 6), sp=(-26, 3, 9), gaze=(8, 8, 0), fl=foot('l', *at(1), pitch=34, yaw=-52), fr=foot('r', *at(.55), pitch=10, yaw=0), pl=(1, .4, .25), hr=('u', -.12, -.19, .14), ar=(0, 1), sh=(12, 14, 4, -4)), .7),
          (.61, key(GUARD, root=at(1), hip=(.004, -.040, -.112), hipr=(-60, 0, 6), sp=(-40, 4, 9), gaze=(16, 8, 0), fl=foot('l', *at(1), pitch=38, yaw=-60), fr=foot('r', *at(.55), pitch=6), hl=('u', -.06, -.40, .14), pl=(1, .3, .3), hr=('u', -.12, -.18, .14), ar=(0, 1), sh=(12, 12, 4, -4)), 0),
          (.80, key(stand(*at(1)), hip=(.0, .000, -.100), hipr=(-44, 0, 5), sp=(-20, 0, 10), fr=foot('r', *at(.85), lift=.02, pitch=16), hl=('u', .06, -.32, .15), hr=('u', -.13, -.19, .13))),
          (1.10, stand(*at(1))), (LONG['Counter'], stand(*at(1)))]
    return F.Clip(ks, LONG['Counter'], lead=dict(hips=.020, trunk=.008))


def into(G):
    """into the tables of av_grab.py"""
    for k in ('GAP', 'LONG', 'LET', 'CUT', 'ROOM', 'CUES'):
        G[k].update(globals()[k])
    fig, Seen, over, back, grab, C_, made = (G[k] for k in ('fig', 'Seen', 'over', 'back', 'grab', 'C_', '_made'))
    made['Counter', 0], made['Counter', 1] = _counter_her(), _counter_him()

    def fist(p, S, k, at, d, palm, pole):
        # the knuckles there, going the way d; two centimetres in, for it is a blow
        d = unit(d)
        palm = unit(palm - d * np.dot(palm, d))
        G['arm'](p, S, k, np.asarray(at, float) - d * .075, d, palm, pole, 84, 46)

    def counter_him(t):
        return fig(C_('Counter', 1), t)

    def counter_her(t):
        h = Seen('Counter', counter_him(t))
        p = fig(C_('Counter', 0), t)
        # the open left hand on the outside of his forearm, behind the wrist, and it stays there until the first blow has landed
        f = unit(h.at('hand_r') - h.at('lowerarm_r'))
        side = unit(np.cross(f, v3(0, 0, 1)))
        side = side if side[0] > 0 else -side
        k = sm(.0, .06, t) * (1 - sm(.29, .38, t))
        grab(p, 'l', k, h.at('hand_r') - f * .07 + side * .02, unit(v3(0, 0, 1) - f * .35), -side, v3(.8, .5, -.7), 14, 12, .05)
        # the right into the ribs under his arm
        k = sm(.20, .295, t) * (1 - sm(.36, .46, t))
        q = h.on('spine_02', v3(-.172, -.062, 1.120))
        fist(p, 'r', k, q, v3(-.30, -1, -.05), v3(.9, 0, -.4), way(p, 'spine_03', (-.6, .6, -.8)))
        # the left across the jaw, the elbow up behind it
        k = sm(.44, .535, t) * (1 - sm(.58, .68, t))
        q = h.on('head', v3(-.070, -.060, 1.515))
        fist(p, 'l', k, q, v3(-.75, -.62, .05), v3(0, .3, -1), way(p, 'spine_03', (1, .25, .25)))
        return p
    G['DRAWN']['Counter'] = (counter_her, counter_him)
    for n in NAMES[:2]:
        lost = n == 'TussleLost'
        made[n, 0], made[n, 1] = _her(lost), _him(lost)

        def him(t, n=n, lost=lost):
            p = fig(C_(n, 1), t)
            T, g = p.tool
            # his other hand comes over the first and stays there; after he is thrown off it is slower to find its way back
            k = sm(.04, .16, t) * (1 - (0 if lost else sm(1.18, 1.30, t)))
            if lost:
                k *= 1 - sm(1.42, 1.62, t)
            if k > 0:
                bore, up = T[:, 2], T[:, 0]
                s = unit(np.cross(up, bore))
                s = s if s[0] > 0 else -s
                if lost and t > SAME:
                    # across between them: one hand on either end of it
                    e = sm(SAME, 1.06, t) * (1 - sm(1.30, 1.44, t))
                else:
                    e = 0
                grab(p, 'l', k, g + bore * (.02 + .20 * e) + s * .02 - up * .02, unit(-s * .3 + up * .2 + bore * .3 - v3(0, .4, 0) * (1 - e) + up * e), -s * (1 - e) + (-bore * .2 + v3(0, -1, 0)) * e, way(p, 'spine_03', (.7, .3, -.8)), 58, 30, .035)
            return p

        def her(t, n=n, lost=lost, him=him):
            q = him(t)
            T, g = q.tool
            bore, up = back(T[:, 2]), back(T[:, 0])
            g = over(n, g)
            p = fig(C_(n, 0), t)
            out = unit(np.cross(bore, up))
            out = out if out[0] > 0 else -out
            end = (1.14, 1.24) if lost else (1.19, 1.29)
            # the left hand shut round the barrel from outside, the right one under it before his fingers: that is the one that tears it up
            k = sm(.0, .09, t) * (1 - sm(*end, t))
            grab(p, 'l', k, g + bore * .17 + up * .03, unit(up * .5 + v3(0, -.5, .2)), -out, way(p, 'spine_03', (.8, .3, -.7)), 54, 30, .035)
            k = sm(.08, .20, t) * (1 - sm(*end, t))
            grab(p, 'r', k, g + bore * .085 - up * .012, unit(out * .9 + bore * .25 + v3(0, -.35, 0)), up, way(p, 'spine_03', (-.6, .3, -1)), 56, 30, .035)
            return p
        G['DRAWN'][n] = (her, him)
