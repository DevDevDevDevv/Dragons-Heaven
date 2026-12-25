"""Avocet: handling guns. What av_fight.py has for the signal pistol, for everything on the gunsmith's shelf (wp_more.py):
  Long_*              the stance, steps, blows taken, aim, shot, slide action, loading, drawing and hanging away of a gun held with both hands
  Pistol_Reload_Mag   a magazine; Pistol_Reload_Drum  a revolver of either sort
  Bomb_*              something thrown: carried, held ready behind the ear, thrown, taken from the belt. The rest is the pistol's
The right hand carries the gun as it does the pistol. The left hand is not keyed where it touches the gun: Gun.left says where on it it is, in the
gun's own axes, and it stays there however the gun moves.
Marks the game reads: open0 open1 eject take load0 load1 close0 close1 free, let (it leaves the hand), snd_<sound>."""
import numpy as np
import av_fight as F
from av_fight import key, pk, pose, Clip, AT, foot, BLOCK, GUARD, DOWN, EASE, WG
from av_rest import side
from av_anim import HX, PALM, HEAD, J, X, Y, Z, rot, slerp
from av_rig import hp
from ck import v3, unit, sm

FIST = hp(.070, .004, .032) - J['hand']                                  # the middle of the closed left fist, from the wrist
FORE = v3(.215, 0, -.036)                                                # under the wood in front, on the bore's line; the three long guns differ by 2 cm
PLATE = .335                                                             # from the breech back to the butt plate
BELT = ('u', .190, -.100, -.330)
# how the left hand lies on the gun: fingers, palm (both in the gun's axes: ahead, to her left, up), curl of the fingers
UNDER = ((.52, -.84, .16), (.05, .10, 1), 52)                            # the wood lies in the palm, the fingers come up on the far side
CUP = ((.30, -.90, .30), (.10, .15, 1), 44)                              # a magazine or a shell held up from below
OVER = ((.10, -.95, -.30), (.0, -.25, -1), 40)                           # from above
PUSH = ((.55, -.80, -.10), (.10, -1, .05), 20)                           # the flat hand against the left side
WRAP = ((.86, -.42, .28), (.20, -.90, -.10), 58)                         # round the fingers that hold the grip


class Gun(Clip):
    """left: the moments (seconds, how much, where on the gun, one of the ways above)"""
    left = None

    def pose(self, u):
        p = Clip.pose(self, u)
        t = u * self.T
        K = self.left
        if not K or not hasattr(p, 'tool'):
            return p
        i = max(0, min(len(K) - 2, sum(t >= k[0] for k in K) - 1))
        a, b = K[i], K[i + 1]
        q = sm(a[0], b[0], t) if b[0] > a[0] else 0.
        w = a[1] + (b[1] - a[1]) * q
        if w < .004:
            return p
        T, o = p.tool
        B = T @ WG.RT.T                                                  # the gun's axes in the world
        at = o + T @ WG.hand(np.asarray(a[2], float) * (1 - q) + np.asarray(b[2], float) * q)
        d, palm = (unit(unit(v3(*a[3][j])) * (1 - q) + unit(v3(*b[3][j])) * q) for j in (0, 1))
        d, palm = B @ d, B @ palm
        palm = unit(palm - d * np.dot(palm, d))
        u_, v_ = unit(HX), unit(PALM)
        v_ = unit(v_ - u_ * np.dot(u_, v_))
        G = np.stack([d, palm, np.cross(d, palm)], 1) @ np.stack([u_, v_, np.cross(u_, v_)], 1).T
        G0, o0 = p.world('hand_l')
        G = slerp(np.eye(3), G @ G0.T, w) @ G0 if w < .999 else G
        to = o0 * (1 - w) + (at - G @ FIST) * w
        row = self.row(t)
        p.ik('upperarm_l', 'lowerarm_l', 'hand_l', to, unit(row[AT['pl']]), G)
        # the forearm takes most of the twist: a wrist only bends
        R = p.Q['hand_l']
        ax = unit(J['hand'] - J['lowerarm'])
        tw = 2 * np.arctan2(.5 * np.dot(v3(R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]), ax), (1 + np.trace(R)) * .5)
        Q = rot(ax, float(np.clip(np.degrees((tw + np.pi) % (2 * np.pi) - np.pi), -80, 80)))
        p.Q['lowerarm_l'] = p.Q['lowerarm_l'] @ Q
        p.Q['hand_l'] = Q.T @ R
        c = a[3][2] * (1 - q) + b[3][2] * q
        if w > .3:
            p.fingers('l', c, 26)
        return p


def lefty(c, *K):
    c.__class__, c.left = Gun, K
    return c


HELD = lambda c: lefty(c, (0, 1, FORE, UNDER), (c.T, 1, FORE, UNDER))


# ------------------------------------------------------------------ the long gun
def _bore(pitch, yaw=0., kick=0.):
    """`pitch` degrees up, `yaw` to her left"""
    c, s, y = np.cos(np.radians(pitch)), np.sin(np.radians(pitch)), np.radians(yaw)
    return v3(np.sin(y) * c, -np.cos(y) * c, s)


def butt(k, pitch, yaw=0., kick=0., back=0., rise=0., roll=0., at=(.040, -.075, .070), **kw):
    """the gun with its butt in the hollow of her right shoulder, wherever the trunk of k has that. `at`: the line of the bore there, from the joint"""
    p = pose(k)
    o = p.world('upperarm_r')[1] + np.asarray(at, float)
    b = _bore(pitch, yaw)
    f = dict(pr=(-.75, .25, -.9), tf=1)
    f.update(kw)
    return pk(k, ('m', *(o + b * (PLATE - back) + v3(0, 0, rise))), _bore(pitch + kick, yaw), roll=roll, **f)


L = dict(pl=(.55, .1, -1), sh=(4, 6, 5, 4))
LGUARD = butt(key(GUARD, sp=(-4, 0, 9), **L), -38, 8, at=(.030, -.070, .020))
LBLOCK = pk(key(BLOCK, **L), ('u', -.150, -.250, -.020), _bore(48, 52), pr=(-.8, .5, -.6))
LDOWN = pk(key(DOWN, **F.KUP), ('m', -.400, .100, .060), (-.30, -.95, 0), up=(.95, -.30, .10), by='grip', pr=(-1, .3, -.3), ar=(0, .7))
LKIT = (LGUARD, LBLOCK, LDOWN)
# carried: the grip in her right hand, the stock under her arm, the muzzle to the ground ahead. Only the right arm of this is used
LCARRY = pk(EASE, ('m', -.262, -.105, .985), _bore(-47, 4), by='grip', pr=(-.5, 1, -.3), sh=(0, 0, 2, 3))


def _aim(pitch, sp, gaze, kick=0., back=0., rise=0., tf=1.5, **kw):
    """at the shoulder, cheek on the stock"""
    f = dict(L, **kw)
    return butt(key(GUARD, sp=sp, gaze=gaze, **f), pitch, kick=kick, back=back, rise=rise, tf=tf, at=(.046, -.070, .108))


AIM = {0: _aim(0, (4, -3, 8), (-8, 9, -15)), 1: _aim(50, (4, -3, -14), (-8, -36, -13)), -1: _aim(-50, (4, -3, 27), (-8, 44, -13))}


def long_aim(way=0):
    ks = [(t, key(AIM[way], hip=GUARD[AT['hip']] + (0, 0, dz))) for t, dz in ((0, 0), (.9, -.004), (1.8, 0))]
    return HELD(Clip(ks, 2.7, loop=True, branch='spine_01'))


def _shot(hard, T):
    """the shoulder is pushed back, the muzzle climbs, and it settles onto the mark again"""
    sp, gz = v3(4, -3, 8), v3(-8, 9, -15)
    h = lambda f: dict(sh=(4, 6 - 5 * f * hard, 5 + 2 * f * hard, 4 - 13 * f * hard))
    return [(0, _aim(0, sp, gz, tf=2.)),
            (.035, _aim(0, sp - (4 * hard, 0, 2.5 * hard), gz - (0, 1.5 * hard, 0), kick=4 * hard, back=.022 * hard, tf=2., **h(.7)), .7),
            (.095, _aim(0, sp - (7 * hard, 0, 5 * hard), gz - (0, 2.5 * hard, 0), kick=8.5 * hard, back=.036 * hard, rise=.012 * hard, tf=1.6, **h(1.)), 0),
            (.22 + .06 * hard, _aim(0, sp - (1.5 * hard, 0, 1. * hard), gz, kick=1.6 * hard, back=.008 * hard, tf=1.5, **h(.2))),
            (T, AIM[0])]


def long_fire():
    return HELD(Clip(_shot(.62, .36), .36, marks=dict(free=.24), branch='spine_01'))


def long_fire_pump():
    """the heavier shot, and the slide thrown back and home again while the butt stays at her shoulder. The slide itself: SM_Sweeper.json, after .24, takes .46"""
    ks = _shot(1.15, .36)[:-1] + [
        (.40, _aim(0, (0, -4, 5), (-8, 8, -15), kick=3.5, back=.006, tf=1.1, pl=(.75, .25, -.9))),
        (.56, _aim(0, (6, -3, 9), (-8, 10, -15), kick=-1.0, tf=1.1)),
        (.74, AIM[0])]
    c = Clip(ks, .74, marks=dict(free=.62), branch='spine_01')
    back = FORE - (.075, 0, 0)
    return lefty(c, (0, 1, FORE, UNDER), (.25, 1, FORE, UNDER), (.40, 1, back, UNDER), (.44, 1, back, UNDER), (.62, 1, FORE, UNDER), (.74, 1, FORE, UNDER))


def _low(pitch, yaw, roll, at=(.0, -.080, -.030), **kw):
    """brought down before her chest, the stock still under the shoulder, so that both eyes can see what the hand does"""
    f = dict(L, sp=(-2, 0, 13), gaze=(4, 30, 0), pl=(.7, .3, -.8))
    f.update(kw)
    return butt(key(GUARD, **f), pitch, yaw, roll=roll, at=at, pr=(-.9, .3, -.6))


def long_reload_mag():
    """the old magazine is pulled and thrown away, the next one comes from the belt, is rocked in and struck home, and the bolt let go"""
    W, tap = v3(.040, 0, -.165), v3(.040, 0, -.135)
    A, B = _low(12, 14, -24), _low(16, 16, -30)
    ks = [(0, LGUARD), (.24, A), (.44, key(_low(9, 12, -20), hl=BELT)), (.72, key(B, hl=BELT, gaze=(12, 34, 0))), (.90, key(B, hl=BELT, gaze=(12, 34, 0))),
          (1.26, A), (1.40, _low(9, 13, -24)), (1.50, _low(13, 14, -24)), (1.78, _low(4, 10, 14, gaze=(0, 24, 0))), (1.90, _low(2, 9, 14, gaze=(0, 24, 0))), (2.30, LGUARD)]
    c = Clip(ks, 2.30, marks=dict(eject=.38, take=.86, load0=1.20, load1=1.38, free=2.02, snd_MagOut=.34, snd_MagIn=1.36, snd_GunBolt=1.80), branch='spine_01')
    bolt = v3(.010, .035, .020)
    return lefty(c, (0, 1, FORE, UNDER), (.24, 1, W, CUP), (.32, 1, W, CUP), (.44, .9, W - (0, -.03, .10), CUP), (.72, 0, W, CUP), (.92, 0, W, CUP), (1.20, 1, W - (0, 0, .05), CUP), (1.38, 1, W, CUP),
                 (1.44, 1, W - (0, 0, .04), CUP), (1.50, 1, tap - (0, 0, .02), CUP), (1.70, 1, bolt + (.02, .02, .01), PUSH), (1.80, 1, bolt, PUSH), (1.90, 1, bolt - (.02, 0, 0), PUSH), (2.14, 1, FORE, UNDER), (2.30, 1, FORE, UNDER))


def long_reload_clip():
    """the bolt drawn back, a clip of rounds from the belt set on the open breech and pressed down with the thumb, the bolt let go"""
    top, bolt = v3(-.004, .0, .050), v3(-.040, .030, .024)
    A = _low(4, 12, 16)
    ks = [(0, LGUARD), (.24, A), (.44, _low(3, 13, 18)), (.74, key(_low(5, 14, 14), hl=BELT, gaze=(12, 34, 0))), (.88, key(_low(5, 14, 14), hl=BELT, gaze=(12, 34, 0))), (1.22, A), (1.46, _low(-1, 12, 16)), (1.62, A),
          (1.82, _low(6, 12, 16)), (2.20, LGUARD)]
    c = Clip(ks, 2.20, marks=dict(eject=.42, take=.84, load0=1.18, load1=1.46, free=1.96, snd_GunBolt=.36, snd_ClipIn=1.40, **{'snd_GunBolt#2': 1.76}), branch='spine_01')
    return lefty(c, (0, 1, FORE, UNDER), (.26, 1, bolt + (.03, 0, 0), PUSH), (.42, 1, bolt - (.03, 0, 0), PUSH), (.56, .5, bolt - (.03, -.08, 0), PUSH), (.74, 0, top, OVER), (.90, 0, top, OVER),
                 (1.18, 1, top + (0, 0, .055), OVER), (1.28, 1, top + (0, 0, .040), OVER), (1.46, 1, top + (0, 0, .004), OVER), (1.54, 1, top + (0, .01, .03), OVER), (1.70, 1, bolt - (.03, 0, 0), PUSH), (1.82, 1, bolt + (.02, .02, .01), PUSH),
                 (2.06, 1, FORE, UNDER), (2.20, 1, FORE, UNDER))


def long_reload_tube():
    """one shell from the belt into the tube under the breech. It runs once for each shell, end to beginning"""
    port = v3(-.010, 0, -.078)
    A, B = _low(20, 18, -34), _low(16, 18, -30)
    # what is sent into the hands is over .14 s before its end: the shell has to be home by then, or it is never counted
    ks = [(0, A), (.16, key(B, hl=BELT)), (.22, key(B, hl=BELT)), (.38, A), (.48, _low(23, 18, -34)), (.70, A)]
    c = Clip(ks, .70, marks=dict(eject=9., take=.19, load0=.35, load1=.47, free=.52, snd_RoundIn=.44), branch='spine_01')
    return lefty(c, (0, .9, port, CUP), (.14, .05, port - (.0, -.06, .10), CUP), (.22, .05, port - (.0, -.06, .10), CUP), (.36, 1, port - (.045, 0, .022), CUP), (.48, 1, port + (.020, 0, .004), CUP), (.70, .9, port, CUP))


# across her back, the muzzle down behind the left hip and the stock beside her right ear, where the hand finds the grip over the shoulder
def _seat_back():
    t = np.radians(21.)
    b = v3(np.sin(t), .10, -np.cos(t))
    b = unit(b)
    top = unit(np.cross(b, v3(0, -1, 0)))
    top = top if top[0] < 0 else -top
    G = np.stack([b, np.cross(top, b), top], 1)
    return G @ WG.RT, v3(-.128, .158, 1.262) + G @ WG.GRIP


LSEAT = _seat_back()


def _behind(**kw):
    T, g = LSEAT
    f = dict(hr=('m', *g), td=T[:, 2], tb=T[:, 0], tg=1, tf=1, th=1, ar=(0, .85), pr=(-.6, .1, 1), sh=(0, 0, 16, -8), sp=(-6, 4, 3), gaze=(-8, 6, 0))
    f.update(kw)
    return key(EASE, **f)


def long_draw():
    """the right hand goes up over the shoulder to the grip, lifts the gun over, and it swings down under her arm"""
    g = LSEAT[1]
    T = LSEAT[0]
    ks = [(0, _behind(hr=('u', -.220, -.060, -.380), th=0, sh=(0, 0, 0, 0), sp=(0, 0, 0), gaze=(0, 0, 0), pr=(-.55, .35, -1), ar=(0, .2))),
          (.12, _behind(hr=('m', -.330, -.120, 1.330), th=0, sh=(0, 0, 9, 0), sp=(-3, 2, 1), pr=(-1, .1, .0), ar=(0, .2))),
          (.25, _behind(), 0), (.29, _behind()),
          (.46, pk(EASE, ('m', *(g + (-.110, -.020, .270))), unit(v3(.10, .55, -.80)), up=(-1, .1, -.1), by='grip', pr=(-1, -.1, .5), sh=(0, 0, 18, 0), sp=(-2, 3, 0))),
          (.62, pk(EASE, ('m', -.330, -.330, 1.330), _bore(38, 6), by='grip', pr=(-1, .1, -.4), sh=(0, 0, 10, 8), sp=(4, 0, 2))),
          (.86, LCARRY)]
    return Clip(ks, .86, marks=dict(take=.27, free=.64, snd_GunRaise=.40), branch='clavicle_r', seat='long', draws=1)


def long_holster():
    g = LSEAT[1]
    ks = [(0, LCARRY), (.22, pk(EASE, ('m', -.330, -.330, 1.330), _bore(38, 6), by='grip', pr=(-1, .1, -.4), sh=(0, 0, 10, 8), sp=(4, 0, 2))),
          (.42, pk(EASE, ('m', *(g + (-.110, -.020, .270))), unit(v3(.10, .55, -.80)), up=(-1, .1, -.1), by='grip', pr=(-1, -.1, .5), sh=(0, 0, 18, 0), sp=(-2, 3, 0))),
          (.62, _behind(), 0), (.68, _behind(ar=(0, .5))),
          (.80, _behind(hr=('m', -.330, -.120, 1.330), th=0, sh=(0, 0, 9, 0), sp=(-3, 2, 1), pr=(-1, .1, .0), ar=(0, .2))),
          (.94, _behind(hr=('u', -.220, -.060, -.380), th=0, sh=(0, 0, 0, 0), sp=(0, 0, 0), gaze=(0, 0, 0), pr=(-.55, .35, -1), ar=(0, .2)))]
    return Clip(ks, .94, marks=dict(take=.64, free=.76), branch='clavicle_r', seat='long', draws=0)


# ---- somebody too near for it
def _st(f=0., **kw):
    return key(LGUARD, root=(f, 0), fl=foot('l', f), fr=foot('r', f), **kw)


def long_butt():
    """the stock swung up and round into the jaw, off the rear leg: the muzzle goes back past her left shoulder and the butt comes through"""
    S = .30
    g = lambda at, b, up, **kw: pk(key(GUARD, **dict(L, **kw)), ('m', *at), b, up=up, by='grip', pr=(-1, .3, -.2), ar=(0, 1), tf=.5)
    ks = [(0, LGUARD),
          (.13, g((-.300, -.080, 1.060), (.30, -.86, .40), (-.3, .3, 1), root=(S * .35, 0), hip=(-.018, .040, -.110), hipr=(-44, -2, 3), sp=(-22, -5, 8), gaze=(6, 7, 0), fl=foot('l', S * .8, lift=.020), fr=foot('r', pitch=16)), .7),
          (.22, g((-.250, -.360, 1.200), (.62, -.10, .78), (-.2, -.95, .1), root=(S * .85, 0), hip=(.0, -.020, -.100), hipr=(-6, 0, 5), sp=(2, 0, 7), gaze=(0, 8, 0), fl=foot('l', S), fr=foot('r', pitch=38, yaw=20))),
          (.285, g((-.060, -.540, 1.340), (.80, .52, .30), (.35, -.80, .45), root=(S, 0), hip=(.014, -.058, -.106), hipr=(30, 2, 7), sp=(26, 4, 10), gaze=(-6, 8, 0), fl=foot('l', S), fr=foot('r', pitch=52, yaw=2)), .7),
          (.350, g((.040, -.500, 1.360), (.62, .78, .10), (.55, -.60, .58), root=(S, 0), hip=(.018, -.062, -.112), hipr=(38, 3, 8), sp=(33, 6, 12), gaze=(-10, 8, 0), fl=foot('l', S), fr=foot('r', .02, pitch=54, yaw=-2)), 0),
          (.58, g((-.190, -.330, 1.130), (.40, -.88, .10), (-.1, 0, 1), root=(S, 0), hip=(.0, .0, -.100), hipr=(-10, 0, 5), sp=(0, 0, 10), fl=foot('l', S), fr=foot('r', S * .75, lift=.018, pitch=26, yaw=26))),
          (.88, _st(S))]
    c = Clip(ks, .88, lead=dict(hips=.030, trunk=.012, head=.010), marks=dict(hit0=.215, hit1=.340, chain=.45, free=.60), limb='hand_r', reach=.80, height=1.42, radius=.10, react='Head', tool_='Butt', point=[-.330, 0., -.045], near=.60, far=1.10)
    return HELD(c)


def long_muzzle():
    """the muzzle driven in under the ribs with both hands"""
    S = .22
    g = lambda at, b, **kw: pk(key(GUARD, **dict(L, **kw)), ('m', *at), b, by='grip', pr=(-.6, .9, -.2), tf=.4)
    ks = [(0, LGUARD),
          (.085, g((-.260, .110, 1.060), (.06, -1, .02), root=(S * .3, 0), hip=(-.012, .042, -.116), hipr=(-42, 0, 5), sp=(-18, -3, 10), gaze=(3, 6, 0), fl=foot('l', S * .8, lift=.016), fr=foot('r', pitch=18)), .7),
          (.165, g((-.130, -.300, 1.120), (.06, -1, .06), root=(S * .9, 0), hip=(.006, -.050, -.134), hipr=(0, 1, 11), sp=(8, 2, 15), gaze=(-1, 6, 0), fl=foot('l', S), fr=foot('r', pitch=48, yaw=16)), .6),
          (.215, g((-.115, -.345, 1.135), (.06, -1, .09), root=(S, 0), hip=(.008, -.062, -.136), hipr=(6, 1, 12), sp=(12, 2, 16), gaze=(-1, 6, 0), fl=foot('l', S), fr=foot('r', pitch=50, yaw=14)), 0),
          (.37, g((-.200, -.090, 1.080), (.10, -.99, -.10), root=(S, 0), hip=(.0, .0, -.106), hipr=(-18, 0, 6), sp=(-4, 0, 10), fl=foot('l', S), fr=foot('r', S * .8, lift=.012, pitch=24, yaw=30))),
          (.62, _st(S))]
    c = Clip(ks, .62, lead=dict(hips=.022, trunk=.008), marks=dict(hit0=.120, hit1=.210, chain=.29, free=.40), limb='hand_r', reach=1.00, height=1.12, radius=.09, react='Gut', tool_='Muzzle', point=[.450, 0., 0.], near=.85, far=1.30)
    return HELD(c)


def long_shove():
    """the gun held across and pushed off the chest with both arms"""
    S = .28
    g = lambda at, b, **kw: pk(key(GUARD, **dict(L, **kw)), ('m', *at), b, up=(0, -.25, .95), by='grip', pr=(-1, .3, -.5), tf=.6)
    ks = [(0, LGUARD),
          (.10, g((-.180, -.200, 1.150), (.96, -.16, .24), root=(S * .3, 0), hip=(-.006, .042, -.130), hipr=(-14, 0, 5), sp=(4, 0, 10), gaze=(-2, 6, 0), fl=foot('l', S * .75, lift=.018), fr=foot('r', pitch=16)), .7),
          (.19, g((-.150, -.430, 1.270), (.97, .02, .22), root=(S * .9, 0), hip=(.0, -.040, -.128), hipr=(-10, 0, 9), sp=(4, 0, 13), gaze=(0, 7, 0), fl=foot('l', S), fr=foot('r', pitch=44, yaw=30))),
          (.25, g((-.150, -.550, 1.300), (.97, .06, .20), root=(S, 0), hip=(.0, -.084, -.124), hipr=(-8, 0, 11), sp=(5, 0, 14), gaze=(0, 8, 0), fl=foot('l', S), fr=foot('r', pitch=52, yaw=30)), 0),
          (.46, g((-.170, -.280, 1.120), (.80, -.58, .05), root=(S, 0), hip=(.0, .0, -.106), hipr=(-24, 0, 6), sp=(-2, 0, 11), fl=foot('l', S), fr=foot('r', S * .7, lift=.018, pitch=26, yaw=34))),
          (.74, _st(S))]
    c = Clip(ks, .74, lead=dict(hips=.024, trunk=.008), marks=dict(hit0=.150, hit1=.270, chain=.36, free=.48), limb='hand_r', reach=.80, height=1.28, radius=.16, react='Shoved', tool_='Shaft', point=[.10, 0., 0.], near=.62, far=1.10)
    return HELD(c)


def long_kick():
    c = HELD(F.armed(F.heavy_fwd, kit=LKIT))
    c.meta.update(tool_='Foot', near=.75, far=1.5)
    return c


def long_hold():
    """somebody has hold of the gun"""
    import av_fist
    c = av_fist.gun_hold()
    return HELD(c)


# ------------------------------------------------------------------ pistols and revolvers
def _up(at, bore, roll, **kw):
    """held up before her chest to be loaded"""
    f = dict(gaze=(8, 28, 0), sp=(-4, 0, 12), pl=(.8, .4, -.6), al=(0, .5), hl=BELT, sh=(4, 2, 5, 3))
    f.update(kw)
    return pk(key(GUARD, **f), ('u', *at), bore, roll=roll, pr=(-.9, .4, -.6), tf=1)


def pistol_reload_mag():
    """the empty magazine drops out by itself while the left hand is already at the belt; the new one goes in, is struck home, and the slide is let go"""
    m = WG.BUTT - WG._a * .030
    at = (-.120, -.330, -.030)
    A, B = _up(at, (.40, -.86, .32), -14), _up((-.115, -.340, -.010), (.42, -.80, .44), -18)
    ks = [(0, F.PGUARD), (.20, A), (.30, _up((-.130, -.320, -.045), (.46, -.86, .20), 10)), (.52, B), (.62, B), (.88, B), (.98, _up((-.115, -.335, .008), (.42, -.80, .44), -18)), (1.06, A),
          (1.20, _up(at, (.34, -.92, .16), 8, gaze=(4, 22, 0))), (1.32, _up((-.130, -.350, -.030), (.30, -.94, .12), 8, gaze=(2, 18, 0))), (1.60, F.PGUARD)]
    c = Clip(ks, 1.60, marks=dict(eject=.26, take=.50, load0=.80, load1=.96, free=1.38, snd_MagOut=.24, snd_MagIn=.95, snd_GunBolt=1.24), branch='spine_01')
    slide = v3(-.030, 0, .040)
    return lefty(c, (0, 0, m, CUP), (.60, 0, m, CUP), (.80, 1, m - WG._a * .075, CUP), (.96, 1, m, CUP), (1.02, 1, m - WG._a * .02, CUP), (1.14, 1, slide + (.012, 0, .01), OVER), (1.20, 1, slide, OVER), (1.28, 1, slide - (.034, 0, 0), OVER), (1.36, .8, slide - (.05, -.04, 0), OVER), (1.56, 0, slide, OVER), (1.60, 0, slide, OVER))


def pistol_reload_drum():
    """swung open with the left hand, tipped up so that the empties fall, all chambers filled from the belt in one, and shut with a push"""
    side_ = v3(.012, .040, -.022)
    A = _up((-.110, -.340, -.040), (.42, -.88, .10), 26)
    T_ = _up((-.150, -.330, .040), (.22, -.36, .90), 20, gaze=(4, 14, 0))
    D = _up((-.110, -.330, -.040), (.44, -.80, -.36), 30, gaze=(10, 32, 0))
    ks = [(0, F.PGUARD), (.24, A), (.44, A), (.70, T_), (.86, _up((-.150, -.330, .062), (.22, -.36, .90), 20, gaze=(4, 14, 0)), 0), (1.16, D), (1.30, D), (1.72, D), (1.96, A), (2.10, _up((-.120, -.345, -.030), (.36, -.92, .06), -6)), (2.50, F.PGUARD)]
    c = Clip(ks, 2.50, marks=dict(open0=.32, open1=.44, eject=.80, take=1.18, load0=1.44, load1=1.66, close0=1.92, close1=2.04, free=2.22, snd_DrumOut=.38, snd_ShellOut=.82, snd_RoundIn=1.62, snd_DrumShut=2.02), branch='spine_01')
    return lefty(c, (0, 0, side_, PUSH), (.26, 1, side_, PUSH), (.32, 1, side_, PUSH), (.44, 1, side_ + (0, .045, -.030), CUP), (.66, .7, side_ + (0, .05, -.05), CUP), (.90, .2, side_ + (0, .05, -.05), CUP), (1.04, 0, side_, CUP), (1.22, 0, side_, CUP),
                 (1.44, 1, v3(-.085, .050, -.030), CUP), (1.66, 1, v3(-.045, .050, -.030), CUP), (1.76, 1, v3(-.080, .060, -.030), CUP), (1.92, 1, side_ + (0, .045, -.026), PUSH), (2.04, 1, side_, PUSH), (2.16, .8, side_ + (0, .03, 0), PUSH), (2.46, 0, side_, PUSH), (2.50, 0, side_, PUSH))


# ------------------------------------------------------------------ thrown
def _b(k, at, d=(0, -.30, .95), **kw):
    """a bomb in the right hand: upright as d says"""
    d = unit(np.asarray(d, float))
    f = dict(td=d, tb=np.cross(v3(1, 0, 0), d), th=1, tg=1, ar=(0, .62), tf=0)
    f.update(kw)
    return key(k, hr=('m', *at), **f)


BREADY = _b(key(GUARD, sp=(-22, -5, -2), gaze=(14, 3, 0), hl=('m', .110, -.500, 1.330), al=(0, .15), pl=(.8, .3, -.8), sh=(6, 6, 10, -10)), (-.330, .090, 1.500), (-.25, .10, .96), pr=(-1, .3, -.25))


def bomb_aim(way=0):
    k = key(BREADY, sp=(-22, -5, {0: -2, 1: -16, -1: 10}[way]), gaze=(14, {0: 3, 1: -30, -1: 30}[way], 0), hl=('m', .110, -.480, {0: 1.33, 1: 1.52, -1: 1.10}[way]), hr=('m', -.330, {0: .09, 1: .16, -1: .04}[way], 1.500))
    return Clip([(0, k), (.9, key(k, hip=GUARD[AT['hip']] + (0, 0, -.004))), (1.8, k)], 2.7, loop=True, branch='spine_01')


def bomb_throw():
    """from behind the ear: the hips go first, the elbow leads, and it leaves the hand high and ahead"""
    ks = [(0, BREADY),
          (.10, _b(key(GUARD, hipr=(-40, 0, 2), sp=(-32, -8, -8), gaze=(24, 2, 0), hl=('m', .120, -.540, 1.420), al=(0, .1), pl=(.8, .3, -.8), sh=(8, 8, 10, -14)), (-.350, .190, 1.470), (-.30, .40, .86), pr=(-1, .4, -.2))),
          (.22, _b(key(GUARD, hipr=(-8, 0, 5), sp=(2, -4, 4), gaze=(0, 5, 0), hl=('m', .200, -.330, 1.220), al=(0, .3), pl=(.8, .5, -.8), sh=(4, 0, 14, 4)), (-.300, -.060, 1.690), (-.15, .25, .95), pr=(-1, -.3, .1))),
          (.285, _b(key(GUARD, hipr=(12, 1, 9), sp=(22, 2, 14), gaze=(-10, 6, 0), hl=('u', .150, -.180, .000), al=(0, .5), pl=(.8, .6, -.7), sh=(3, -5, 12, 14)), (-.170, -.460, 1.640), (0, -.55, .83), pr=(-1, -.1, -.2), ar=(0, .3)), .8),
          (.40, key(_b(key(GUARD, hipr=(24, 2, 13), sp=(34, 5, 24), gaze=(-20, 4, 0), hl=('u', .160, -.120, -.060), al=(0, .5), pl=(.8, .6, -.7), sh=(3, -6, 4, 14)), (.060, -.520, 1.170), (.1, -.95, -.2), pr=(-1, 0, -.5), ar=(0, .1)), th=0), 0),
          (.58, key(GUARD, hipr=(-6, 0, 6), sp=(6, 1, 13), hr=('u', -.080, -.260, -.080), al=(0, .6), ar=(0, .3))),
          (.80, BREADY)]
    ks[-1] = (.80, key(GUARD, ar=(0, .5)))
    return Clip(ks, .80, lead=dict(hips=.030, trunk=.014), marks=dict(let=.285, free=.52, snd_BombPin=.02), branch='spine_01')


BHOLD = _b(EASE, (-.235, -.090, .880), (0, -.35, .94), pr=(-.5, 1, -.2))


def bomb_carry():
    return Clip([(0, BHOLD), (.5, BHOLD)], 1., loop=True, branch='clavicle_r')


BSEAT = (np.stack([v3(0, -1, 0), v3(1, 0, 0), v3(0, 0, 1.)], 1), v3(-.150, -.105, .965))


def bomb_draw():
    T, g = BSEAT
    home = lambda **kw: key(EASE, **{**dict(hr=('m', *g), td=T[:, 2], tb=T[:, 0], tg=1, th=1, ar=(0, .6), pr=(-1, .8, .1), sh=(0, 0, 4, 2)), **kw})
    ks = [(0, home(hr=('u', -.220, -.060, -.380), th=0, sh=(0, 0, 0, 0), ar=(0, .2), pr=(-.55, .35, -1))), (.15, home(), 0), (.20, home()), (.32, _b(EASE, (-.220, -.190, .980), (0, -.2, .97), pr=(-.8, 1, -.1))), (.48, BHOLD)]
    return Clip(ks, .48, marks=dict(take=.17, free=.34), branch='clavicle_r', seat='bomb', draws=1)


def bomb_holster():
    T, g = BSEAT
    home = lambda **kw: key(EASE, **{**dict(hr=('m', *g), td=T[:, 2], tb=T[:, 0], tg=1, th=1, ar=(0, .6), pr=(-1, .8, .1), sh=(0, 0, 4, 2)), **kw})
    ks = [(0, BHOLD), (.16, _b(EASE, (-.220, -.190, .980), (0, -.2, .97), pr=(-.8, 1, -.1))), (.30, home(), 0), (.35, home(ar=(0, .3))), (.52, home(hr=('u', -.220, -.060, -.380), th=0, sh=(0, 0, 0, 0), ar=(0, .2), pr=(-.55, .35, -1)))]
    return Clip(ks, .52, marks=dict(take=.31, free=.40), branch='clavicle_r', seat='bomb', draws=0)


def clips(made):
    """made: av_fight's table of the moves every weapon shares"""
    C = {'Long_' + n: HELD(F.armed(made[n][0], *made[n][1:], kit=LKIT)) for n in F.KIT if n not in ('Knockdown',)}
    C['Long_Knockdown'] = F.armed(made['Knockdown'][0], *made['Knockdown'][1:], kit=LKIT)
    C['Long_Get_Up'].left = ((0, 0, FORE, UNDER), (C['Long_Get_Up'].T * .55, 0, FORE, UNDER), (C['Long_Get_Up'].T * .9, 1, FORE, UNDER), (C['Long_Get_Up'].T, 1, FORE, UNDER))
    C.update(Long_Carry=Clip([(0, LCARRY), (.5, LCARRY)], 1., loop=True, branch='clavicle_r'), Long_Aim=long_aim(0), Long_Aim_Up=long_aim(1), Long_Aim_Down=long_aim(-1), Long_Fire=long_fire(), Long_Fire_Pump=long_fire_pump(),
             Long_Reload=long_reload_mag(), Long_Reload_Mag=long_reload_mag(), Long_Reload_Clip=long_reload_clip(), Long_Reload_Tube=long_reload_tube(), Long_Draw=long_draw(), Long_Holster=long_holster(),
             Long_Butt=long_butt(), Long_Muzzle=long_muzzle(), Long_Shove=long_shove(), Long_Kick=long_kick(), Long_Hold=long_hold(),
             Pistol_Reload_Mag=pistol_reload_mag(), Pistol_Reload_Drum=pistol_reload_drum(),
             Bomb_Aim=bomb_aim(0), Bomb_Aim_Up=bomb_aim(1), Bomb_Aim_Down=bomb_aim(-1), Bomb_Throw=bomb_throw(), Bomb_Carry=bomb_carry(), Bomb_Draw=bomb_draw(), Bomb_Holster=bomb_holster())
    return C
