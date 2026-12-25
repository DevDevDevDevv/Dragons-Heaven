"""Avocet: more to do with bare hands, for the combat redesign. The same keys, stance and frame as av_fight.py (read its head first); av_fight.clips()
takes these in under their own names. A blow goes from the ground up: the foot, the hip, the shoulder, the hand; the hand is the last to leave and
the first thing that stops.
  near   Jab_R Round_R Elbow_L Elbow_R Knee Palm            shoulder to shoulder, 45 to 85 cm between the two
  far    Straight_L Shoulder Heavy_Round Heavy_Body         with a step that carries the weight in
  answer Lean_B Lean_L Lean_R Side_L Side_R Parry_R         off the line, hands stay up, ready to come back
  push   Shove Shoved
near/far of a clip: the gap between the two middles, in metres, at which it lands well."""
import numpy as np
from av_fight import key, Clip, GUARD, BLOCK, AT, foot, stand, _settle, _order
from av_rest import side
from av_anim import HX, PALM, J, rot, slerp
from ck import v3, unit, sm


class Held(Clip):
    """a clip whose hands do more than follow the forearm. hands: for a side the moments (seconds, how much, where the fingers point, where the palm looks,
    curl of the fingers in degrees), in her own space (x to her left, y back, z up). A wrist bends 72 degrees and no further"""
    hands = None

    def pose(self, u):
        p = Clip.pose(self, u)
        t = u * self.T
        for S, K in (self.hands or {}).items():
            i = max(0, min(len(K) - 2, sum(t >= k[0] for k in K) - 1))
            a, b = K[i], K[i + 1]
            q = sm(a[0], b[0], t)
            w = a[1] + (b[1] - a[1]) * q
            if w < .005:
                continue
            d, palm = (unit(v3(*a[j]) * (1 - q) + v3(*b[j]) * q) for j in (2, 3))
            s, m = side(S)
            u_, v_ = unit(HX * m), unit(PALM * m)
            palm = unit(palm - d * np.dot(palm, d))
            v_ = unit(v_ - u_ * np.dot(u_, v_))
            F = np.stack([d, palm, np.cross(d, palm)], 1) @ np.stack([u_, v_, np.cross(u_, v_)], 1).T
            G = p.world('lowerarm_' + S)[0]
            R = G.T @ F
            # the forearm takes the twist, up to 70 degrees of it: a wrist only bends
            ax = unit(J['hand'] * m - J['lowerarm'] * m)
            tw = 2 * np.arctan2(.5 * np.dot(v3(R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]), ax), (1 + np.trace(R)) * .5)
            tw = float(np.clip(np.degrees(tw), -70, 70)) * w
            T = rot(ax, tw)
            p.Q['lowerarm_' + S] = p.Q['lowerarm_' + S] @ T
            R = T.T @ R
            ang = np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1)))
            p.Q['hand_' + S] = slerp(np.eye(3), R, w * min(1., 72. / max(ang, 1e-3)))
            if w > .5:
                p.fingers(S, a[4] + (b[4] - a[4]) * q, 12)
        return p


def held(c, **hands):
    c.__class__, c.hands = Held, hands
    return c


def jab_r():
    """the rear hand thrown without winding up: hip and shoulder turn just enough to carry it, the elbow never leaves the ribs before it has to, and
    it is back before the feet have moved"""
    S = .07
    ks = [
        (0, GUARD),
        (.055, key(GUARD, root=(S * .3, 0), hip=(-.006, .026, -.096), hipr=(-30, 0, 4), sp=(-12, -1, 9), hl=('u', .046, -.330, .190), hr=('u', -.135, -.140, .150), sh=(5, 2, 5, -4), fl=foot('l', S * .4, lift=.012))),
        (.110, key(GUARD, root=(S * .8, 0), hip=(.004, -.004, -.098), hipr=(-12, 0, 6), sp=(-2, 1, 10), gaze=(0, 9, 0), fl=foot('l', S), fr=foot('r', pitch=24, yaw=30),
                   hl=('u', .080, -.260, .180), hr=('m', -.110, -.440, 1.355), pr=(-.75, .35, -.9), ar=(-8, 1), sh=(5, 0, 7, 6))),
        (.150, key(GUARD, root=(S, 0), hip=(.010, -.040, -.104), hipr=(8, 0, 7), sp=(12, 3, 11), gaze=(-1, 10, 0), fl=foot('l', S), fr=foot('r', pitch=36, yaw=20),
                   hl=('u', .105, -.200, .172), hr=('m', -.030, -.700, 1.370), pr=(-.85, .1, -.6), ar=(-26, 1), sh=(5, -3, 9, 13)), .5),
        (.190, key(GUARD, root=(S, 0), hip=(.010, -.042, -.106), hipr=(10, 0, 7), sp=(13, 3, 12), gaze=(-1, 10, 0), fl=foot('l', S), fr=foot('r', pitch=37, yaw=19),
                   hl=('u', .106, -.198, .172), hr=('m', -.022, -.700, 1.352), pr=(-.85, .1, -.6), ar=(-28, 1), sh=(5, -3, 9, 13)), 0),
        (.300, key(stand(S), hip=(.002, -.002, -.092), hipr=(-16, 0, 5), sp=(-3, 1, 10), fr=foot('r', S, pitch=22, yaw=32), hl=('u', .070, -.290, .176), hr=('u', -.115, -.240, .140), sh=(4, 0, 6, 2))),
        (.400, key(stand(S), hip=(.0, .016, -.082), hipr=(-28, 0, 4), sp=(-8, 0, 9))),
        (.50, stand(S)),
    ]
    return Clip(ks, .50, lead=dict(hips=.016, trunk=.008, right=-.010), marks=dict(hit0=.095, hit1=.180, chain=.205, free=.30), limb='hand_r', reach=.78, height=1.36, radius=.075, react='Head', tool_='Fist', near=0.60, far=0.93)


def straight_l():
    """a long straight with the lead hand and all of her behind it: she loads the rear leg, the lead foot reaches out low, and she lands on it with the
    shoulder buried under her chin"""
    S = .42
    ks = [
        (0, GUARD),
        (.090, key(GUARD, root=(.0, 0), hip=(-.018, .070, -.126), hipr=(-14, -1, 3), sp=(6, -3, 9), gaze=(0, 8, 0), hl=('u', .085, -.210, .105), pl=(.7, .6, -.8), hr=('u', -.110, -.190, .195), sh=(1, -11, 6, 3),
                   fl=foot('l', .02, lift=.022, pitch=-8), fr=foot('r', pitch=8)), .8),
        (.180, key(GUARD, root=(S * .55, 0), hip=(-.004, .012, -.126), hipr=(-36, 0, 6), sp=(-12, 0, 10), gaze=(0, 10, 0), fl=foot('l', S * .92, lift=.014, pitch=-12), fr=foot('r', pitch=34),
                   hl=('m', .080, -.470, 1.330), pl=(.8, .2, -.7), al=(-6, 1), hr=('u', -.115, -.130, .185), sh=(5, 4, 7, 0))),
        (.245, key(GUARD, root=(S * .95, 0), hip=(.002, -.070, -.142), hipr=(-58, 0, 9), sp=(-36, 4, 14), gaze=(0, 12, 0), fl=foot('l', S, pitch=0), fr=foot('r', pitch=50, yaw=30),
                   hl=('m', .000, -.860, 1.335), pl=(.80, .0, -.60), al=(-28, 1), hr=('u', -.115, -.080, .175), sh=(9, 16, 7, 0)), .6),
        (.300, key(GUARD, root=(S, 0), hip=(.002, -.084, -.148), hipr=(-62, 0, 10), sp=(-39, 4, 16), gaze=(0, 12, 0), fl=foot('l', S), fr=foot('r', .03, pitch=54, yaw=30),
                   hl=('m', -.020, -.862, 1.300), pl=(.80, .0, -.60), al=(-32, 1), hr=('u', -.115, -.080, .175), sh=(9, 16, 7, 0)), 0),
        (.46, key(stand(S), hip=(.0, .000, -.112), hipr=(-40, 0, 6), sp=(-16, 1, 10), fr=foot('r', S * .6, lift=.030, pitch=30), hl=('u', .070, -.280, .130), sh=(6, 2, 5, 0))),
        (.60, key(stand(S), hip=(.0, .024, -.092), hipr=(-29, 0, 4), sp=(-7, 0, 9), hl=('u', .046, -.330, .170))),
        (.74, stand(S)),
    ]
    return Clip(ks, .74, lead=dict(hips=.026, trunk=.010, left=-.014, head=.010), marks=dict(hit0=.190, hit1=.290, chain=.32, free=.48), limb='hand_l', reach=.94, height=1.33, radius=.08, react='Head', tool_='Fist', near=1.00, far=1.33)


def round_r():
    """rear hook, short: the heel kicks out, the hip comes round and drags the bent arm with it; the elbow stays as high as the fist"""
    S = .12
    ks = [
        (0, GUARD),
        (.090, key(GUARD, root=(S * .4, 0), hip=(-.020, .036, -.116), hipr=(-44, -3, 4), sp=(-22, -8, 9), gaze=(4, 8, 0), fl=foot('l', S * .7, lift=.014), hl=('u', .050, -.370, .185), hr=('m', -.390, .030, 1.250), pr=(-1, .7, .05), sh=(5, 4, 5, -10)), .7),
        (.160, key(GUARD, root=(S * .85, 0), hip=(-.002, -.004, -.114), hipr=(-6, 0, 6), sp=(-4, -1, 11), gaze=(1, 10, 0), fl=foot('l', S), fr=foot('r', pitch=34, yaw=18),
                   hl=('u', .085, -.270, .178), hr=('m', -.360, -.400, 1.390), pr=(-1, .15, .2), ar=(-10, 1), sh=(5, 0, 9, 6))),
        (.215, key(GUARD, root=(S, 0), hip=(.018, -.046, -.116), hipr=(34, 1, 8), sp=(28, 5, 13), gaze=(-3, 10, 0), fl=foot('l', S), fr=foot('r', pitch=52, yaw=-4),
                   hl=('u', .130, -.140, .170), hr=('m', -.030, -.610, 1.410), pr=(-1, -.3, .25), ar=(-22, 1), sh=(5, -5, 11, 14)), .8),
        (.275, key(GUARD, root=(S, 0), hip=(.026, -.050, -.120), hipr=(48, 2, 9), sp=(38, 8, 15), gaze=(-10, 10, 0), fl=foot('l', S), fr=foot('r', pitch=56, yaw=-12),
                   hl=('u', .138, -.128, .165), hr=('m', .230, -.440, 1.340), pr=(-.8, -.6, .2), ar=(-22, 1), sh=(5, -5, 11, 14)), 0),
        (.46, key(stand(S), hip=(.010, -.012, -.102), hipr=(4, 0, 6), sp=(8, 2, 12), fr=foot('r', S, pitch=30, yaw=20), hl=('u', .090, -.260, .172), hr=('u', -.050, -.300, .130), sh=(4, 0, 6, 4))),
        (.62, key(stand(S), hip=(-.002, .020, -.088), hipr=(-26, 0, 4), sp=(-8, 0, 9), hr=('u', -.120, -.180, .155))),
        (.74, stand(S)),
    ]
    return Clip(ks, .74, lead=dict(hips=.030, trunk=.010, right=-.014, head=.014), marks=dict(hit0=.160, hit1=.262, chain=.29, free=.46), limb='hand_r', reach=.74, height=1.40, radius=.10, react='Spin_R', tool_='Fist', near=0.55, far=0.89)


def elbow_l():
    """lead elbow, flat across the jaw: the hand is pulled in to her own collar, and the turn of the hip brings the point of the elbow round"""
    S = .14
    ks = [
        (0, GUARD),
        (.080, key(GUARD, root=(S * .4, 0), hip=(.016, .014, -.110), hipr=(-14, 2, 5), sp=(8, 4, 10), gaze=(-2, 9, 0), fl=foot('l', S * .8, lift=.016, yaw=0),
                   hl=('u', .200, -.170, .130), pl=(1, .3, -.2), hr=('u', -.095, -.230, .210), pr=(-.5, .2, -1), sh=(6, -8, 7, 4)), .7),
        (.150, key(GUARD, root=(S * .85, 0), hip=(.006, -.008, -.104), hipr=(-44, 0, 5), sp=(-14, 1, 9), gaze=(0, 10, 0), fl=foot('l', S, pitch=18, yaw=-30),
                   hl=('u', .075, -.185, .165), pl=(1, -.55, .25), hr=('u', -.090, -.190, .205), sh=(11, 6, 7, 0))),
        (.205, key(GUARD, root=(S, 0), hip=(-.010, -.014, -.100), hipr=(-70, -1, 5), sp=(-34, -3, 9), gaze=(-4, 10, 0), fl=foot('l', S, pitch=36, yaw=-56), fr=foot('r', pitch=6),
                   hl=('u', -.030, -.150, .175), pl=(.55, -1, .30), hr=('u', -.090, -.175, .200), sh=(13, 14, 7, -2)), .8),
        (.265, key(GUARD, root=(S, 0), hip=(-.018, -.004, -.102), hipr=(-84, -2, 5), sp=(-42, -5, 10), gaze=(-12, 10, 0), fl=foot('l', S, pitch=40, yaw=-66), fr=foot('r', pitch=4),
                   hl=('u', -.070, -.120, .170), pl=(.10, -1, .15), hr=('u', -.090, -.175, .195), sh=(13, 14, 7, -2)), 0),
        (.43, key(stand(S), hip=(-.006, .018, -.094), hipr=(-52, 0, 4), sp=(-20, 0, 9), fl=foot('l', S, pitch=14, yaw=-30), hl=('u', .020, -.260, .170), pl=(.7, -.1, -.8), sh=(7, 4, 5, 0))),
        (.62, stand(S)),
    ]
    return Clip(ks, .62, lead=dict(hips=.028, trunk=.010, left=-.008, head=.014), marks=dict(hit0=.140, hit1=.250, chain=.28, free=.42), limb='lowerarm_l', reach=.50, height=1.42, radius=.09, react='Spin_L', tool_='Elbow', near=0.42, far=0.70)


def elbow_r():
    """rear elbow, over the top and down through the brow: she steps in under it, the shoulder rolls over and the trunk folds after it"""
    S = .26
    ks = [
        (0, GUARD),
        (.105, key(GUARD, root=(S * .4, 0), hip=(-.018, .036, -.110), hipr=(-44, -2, 3), sp=(-20, -6, 6), gaze=(3, 8, 0), fl=foot('l', S * .85, lift=.024, pitch=-6), fr=foot('r', pitch=16),
                   hl=('u', .040, -.370, .190), hr=('u', -.190, -.110, .220), pr=(-1, .4, .1), sh=(5, 6, 10, -8)), .7),
        (.180, key(GUARD, root=(S * .85, 0), hip=(.0, -.014, -.098), hipr=(-6, 0, 4), sp=(-2, -5, 5), gaze=(1, 9, 0), fl=foot('l', S), fr=foot('r', pitch=36, yaw=20),
                   hl=('u', .080, -.290, .185), hr=('u', -.130, -.170, .270), pr=(-.8, -.6, .85), sh=(5, 0, 18, 4))),
        (.240, key(GUARD, root=(S, 0), hip=(.016, -.062, -.108), hipr=(34, 1, 8), sp=(28, 4, 14), gaze=(-2, 12, 0), fl=foot('l', S), fr=foot('r', pitch=54, yaw=2),
                   hl=('u', .130, -.150, .175), hr=('u', -.020, -.170, .200), pr=(-.45, -1, .35), sh=(5, -5, 16, 14)), .8),
        (.305, key(GUARD, root=(S, 0), hip=(.022, -.074, -.122), hipr=(46, 3, 9), sp=(36, 7, 17), gaze=(-6, 9, 0), fl=foot('l', S), fr=foot('r', .06, pitch=56, yaw=-4),
                   hl=('u', .140, -.120, .165), hr=('u', .050, -.140, .130), pr=(-.15, -1, -.25), sh=(5, -5, 11, 15)), 0),
        (.48, key(stand(S), hip=(.008, -.014, -.108), hipr=(4, 0, 6), sp=(6, 2, 14), fr=foot('r', S * .75, lift=.018, pitch=28, yaw=22), hl=('u', .090, -.260, .172), hr=('u', -.070, -.260, .150), pr=(-.6, 0, -.8), sh=(4, 0, 6, 3))),
        (.76, stand(S)),
    ]
    return Clip(ks, .76, lead=dict(hips=.030, trunk=.012, right=-.008, head=.012), marks=dict(hit0=.185, hit1=.295, chain=.33, free=.50), limb='lowerarm_r', reach=.52, height=1.44, radius=.09, react='Head', tool_='Elbow', near=0.48, far=0.88)


def knee():
    """both hands go out for the neck and pull down as the rear knee comes up through the middle: she stands on the ball of the lead foot, hips thrust in"""
    S = .22
    ks = [
        (0, GUARD),
        (.120, key(GUARD, root=(S * .45, 0), hip=(.010, -.010, -.106), hipr=(-22, 0, 6), sp=(-6, 0, 11), gaze=(0, 10, 0), fl=foot('l', S * .9, lift=.012, yaw=0), fr=foot('r', pitch=34),
                   hl=('m', .110, -.500, 1.450), hr=('m', -.110, -.440, 1.430), pl=(1, .2, -.7), pr=(-1, .2, -.7), al=(-10, .15), ar=(-10, .15), sh=(8, 8, 8, 8)), .8),
        (.200, key(GUARD, root=(S * .8, 0), hip=(.030, -.040, -.080), hipr=(-6, 3, 2), sp=(0, -1, 10), gaze=(0, 12, 0), fl=foot('l', S, yaw=10), fr=(.000, -.060 - S * .8, .260, 48, 4), kr=(-.10, -1, .35), pt=(0, .8),
                   hl=('m', .100, -.500, 1.400), hr=('m', -.100, -.480, 1.390), pl=(1, .2, -.7), pr=(-1, .2, -.7), al=(-10, .4), ar=(-10, .4), sh=(7, 9, 7, 9))),
        (.275, key(GUARD, root=(S, 0), hip=(.034, -.130, -.030), hipr=(12, 6, -13), sp=(4, -2, 3), gaze=(-1, 16, 0), fl=foot('l', S, pitch=24, yaw=18), fr=(-.020, -.190 - S, .620, 60, 0), kr=(-.05, -.75, .85), pt=(0, 1),
                   hl=('m', .115, -.340, 1.170), hr=('m', -.115, -.300, 1.160), pl=(1, .5, -.4), pr=(-1, .5, -.4), al=(-6, .6), ar=(-6, .6), sh=(-2, 2, -2, 2)), .7),
        (.335, key(GUARD, root=(S, 0), hip=(.034, -.140, -.026), hipr=(14, 6, -15), sp=(4, -2, 4), gaze=(-1, 16, 0), fl=foot('l', S, pitch=26, yaw=18), fr=(-.020, -.180 - S, .650, 60, 0), kr=(-.05, -.75, .85), pt=(0, 1),
                   hl=('m', .125, -.290, 1.120), hr=('m', -.125, -.250, 1.110), pl=(1, .5, -.4), pr=(-1, .5, -.4), al=(-6, .6), ar=(-6, .6), sh=(-2, 0, -2, 0)), 0),
        (.52, key(GUARD, root=(S, 0), hip=(.022, -.030, -.086), hipr=(-14, 2, 3), sp=(-5, 0, 10), fl=foot('l', S, yaw=6), fr=(.030, .060 - S, .160, 26, 20), kr=(-.25, -.95, .10), hl=('u', .070, -.280, .150), hr=('u', -.120, -.180, .140))),
        (.68, key(stand(S), hip=(.006, .012, -.104), hipr=(-28, 0, 5), sp=(-8, 0, 10), fr=foot('r', S, pitch=18))),
        (.86, stand(S)),
    ]
    return held(Clip(ks, .86, lead=dict(hips=.018, left=-.010, right=-.010), marks=dict(hit0=.225, hit1=.330, chain=.50, free=.64), limb='calf_r', reach=.56, height=.98, radius=.11, react='Gut', tool_='Knee', near=0.50, far=0.92),
                l=[(0, 0, (0, -.7, .6), (-.8, 0, -.3), 60), (.12, 1, (-.35, -.92, .15), (-.8, -.1, -.5), 26), (.20, 1, (-.35, -.80, -.10), (-.8, .1, -.8), 44), (.275, 1, (-.35, -.80, -.30), (-.8, .3, -.8), 50), (.34, 1, (-.35, -.80, -.30), (-.8, .3, -.8), 50), (.50, 0, (0, -.7, .6), (-.8, 0, -.3), 60)],
                r=[(0, 0, (0, -.7, .6), (.8, 0, -.3), 60), (.12, 1, (.35, -.92, .15), (.8, -.1, -.5), 26), (.20, 1, (.35, -.80, -.10), (.8, .1, -.8), 44), (.275, 1, (.35, -.80, -.30), (.8, .3, -.8), 50), (.34, 1, (.35, -.80, -.30), (.8, .3, -.8), 50), (.50, 0, (0, -.7, .6), (.8, 0, -.3), 60)])


def palm():
    """the heel of the open rear hand driven up under the chin: she sinks in close, and the push comes out of the legs"""
    S = .20
    ks = [
        (0, GUARD),
        (.095, key(GUARD, root=(S * .4, 0), hip=(-.014, .030, -.156), hipr=(-38, -2, 6), sp=(-16, -5, 13), gaze=(2, 4, 0), fl=foot('l', S * .85, lift=.018), fr=foot('r', pitch=24),
                   hl=('u', .060, -.340, .200), hr=('u', -.165, -.110, .010), pr=(-.7, .8, -.6), ar=(20, .3), sh=(6, 4, 0, -7)), .7),
        (.170, key(GUARD, root=(S * .85, 0), hip=(.004, -.014, -.134), hipr=(-4, 0, 6), sp=(0, -1, 9), gaze=(1, 5, 0), fl=foot('l', S), fr=foot('r', pitch=40, yaw=20),
                   hl=('u', .090, -.270, .190), hr=('m', -.120, -.410, 1.190), pr=(-.6, .6, -.9), ar=(40, .05), sh=(5, 0, 5, 6))),
        (.230, key(GUARD, root=(S, 0), hip=(.014, -.074, -.070), hipr=(26, 1, 2), sp=(22, 4, -2), gaze=(-1, 4, 0), fl=foot('l', S, pitch=8), fr=foot('r', .02, pitch=56, yaw=4),
                   hl=('u', .125, -.170, .170), hr=('m', -.030, -.640, 1.400), pr=(-.5, .4, -1), ar=(52, 0), sh=(4, -5, 13, 14)), .7),
        (.290, key(GUARD, root=(S, 0), hip=(.016, -.078, -.052), hipr=(32, 2, 0), sp=(26, 5, -6), gaze=(-2, 1, 0), fl=foot('l', S, pitch=14), fr=foot('r', .03, pitch=60, yaw=2),
                   hl=('u', .130, -.160, .165), hr=('m', -.010, -.640, 1.520), pr=(-.5, .3, -1), ar=(56, 0), sh=(4, -5, 16, 14)), 0),
        (.45, key(stand(S), hip=(.006, -.012, -.096), hipr=(-2, 0, 5), sp=(2, 1, 9), fr=foot('r', S * .7, lift=.018, pitch=28, yaw=26), hl=('u', .080, -.280, .175), hr=('u', -.100, -.280, .170), ar=(16, .5), sh=(4, 0, 6, 3))),
        (.70, stand(S)),
    ]
    return held(Clip(ks, .70, lead=dict(hips=.028, trunk=.012, right=-.012), marks=dict(hit0=.175, hit1=.285, chain=.32, free=.47), limb='hand_r', reach=.70, height=1.42, radius=.09, react='Up', tool_='Palm', near=0.58, far=1.00),
                r=[(0, 0, (0, -.5, .85), (0, -.9, .4), 40), (.095, .7, (.1, -.5, .85), (.1, -.9, .3), 24), (.17, 1, (.05, -.45, .9), (0, -1, .1), 14), (.30, 1, (.05, -.30, .95), (0, -.8, .6), 10), (.46, .3, (0, -.5, .85), (0, -.9, .4), 40), (.60, 0, (0, -.5, .85), (0, -.9, .4), 60)])


def shoulder():
    """a charge with the lead shoulder: chin tucked, forearm folded over her ribs, two driving steps and the whole weight arrives at once"""
    S = .80
    ks = [
        (0, GUARD),
        (.11, key(GUARD, root=(.03, 0), hip=(-.010, .040, -.170), hipr=(-36, 0, 9), sp=(-14, 2, 16), gaze=(0, 8, 0), fl=foot('l', .10, lift=.030, pitch=-8), fr=foot('r', pitch=30),
                  hl=('u', .060, -.220, .070), pl=(1, -.2, -.5), hr=('u', -.140, -.130, .130), sh=(6, 2, 4, 0)), .8),
        (.22, key(GUARD, root=(S * .42, 0), hip=(.0, -.030, -.176), hipr=(-58, 6, 10), sp=(-22, 18, 14), gaze=(2, 12, 0), fl=foot('l', S * .52), fr=foot('r', S * .25, lift=.050, pitch=40),
                  hl=('u', -.010, -.170, .010), pl=(1, -.6, -.2), hr=('u', -.120, -.160, .100), sh=(9, 8, 3, 0))),
        (.32, key(GUARD, root=(S * .80, 0), hip=(-.004, -.050, -.168), hipr=(-72, 12, 8), sp=(-26, 27, 10), gaze=(4, 14, 0), fl=foot('l', S * .98, lift=.018, pitch=-8), fr=foot('r', S * .60, pitch=30),
                  hl=('u', -.040, -.150, .000), pl=(1, -.7, -.1), hr=('u', -.110, -.170, .095), sh=(14, 10, 3, 0))),
        (.385, key(GUARD, root=(S * .97, 0), hip=(-.006, -.110, -.140), hipr=(-78, 14, 6), sp=(-26, 30, 5), gaze=(4, 14, 0), fl=foot('l', S), fr=foot('r', S * .60, pitch=52),
                   hl=('u', -.050, -.140, .010), pl=(1, -.7, -.1), hr=('u', -.105, -.175, .100), sh=(17, 10, 3, 0)), .5),
        (.450, key(GUARD, root=(S, 0), hip=(-.006, -.112, -.130), hipr=(-78, 9, 5), sp=(-26, 20, 4), gaze=(3, 12, 0), fl=foot('l', S), fr=foot('r', S * .62, pitch=54),
                   hl=('u', -.045, -.150, .020), pl=(1, -.6, -.1), hr=('u', -.105, -.175, .105), sh=(15, 10, 3, 0)), 0),
        (.64, key(stand(S), hip=(.0, .004, -.120), hipr=(-46, 0, 7), sp=(-16, 3, 11), fr=foot('r', S * .92, lift=.022, pitch=24), hl=('u', .030, -.270, .130), sh=(7, 3, 4, 0))),
        (.94, stand(S)),
    ]
    return Clip(ks, .94, lead=dict(hips=.014, trunk=.004), marks=dict(hit0=.290, hit1=.425, chain=.52, free=.66), limb='upperarm_l', reach=.40, height=1.26, radius=.14, react='', tool_='Shoulder', near=0.75, far=1.38)


def heavy_round():
    """a haymaker: the arm swung back wide behind her, a long step, and the fist comes round in one arc with her whole weight hanging on it; it carries
    her past the mark and she has to catch herself"""
    S = .46
    ks = [
        (0, GUARD),
        (.13, key(GUARD, root=(.0, 0), hip=(-.026, .076, -.130), hipr=(-56, -3, 3), sp=(-28, -9, 6), gaze=(7, 8, 0), fl=foot('l', S * .1, lift=.020, pitch=-10), fr=foot('r', pitch=2),
                  hl=('u', .050, -.400, .180), hr=('m', -.480, .240, 1.180), pr=(-.8, .9, .1), sh=(5, 8, 6, -14)), .7),
        (.225, key(GUARD, root=(S * .30, 0), hip=(-.030, .070, -.136), hipr=(-60, -4, 4), sp=(-34, -11, 7), gaze=(8, 9, 0), fl=foot('l', S * .85, lift=.030, pitch=-12), fr=foot('r', pitch=16),
                   hl=('u', .050, -.390, .180), hr=('m', -.600, .250, 1.330), pr=(-.8, .8, .3), sh=(5, 8, 10, -16)), .6),
        (.330, key(GUARD, root=(S * .82, 0), hip=(.002, -.024, -.128), hipr=(-2, 0, 8), sp=(-14, -3, 11), gaze=(2, 11, 0), fl=foot('l', S), fr=foot('r', pitch=42, yaw=18),
                   hl=('u', .110, -.250, .165), hr=('m', -.640, -.250, 1.420), pr=(-.9, .4, .4), ar=(-8, 1), sh=(5, 0, 12, 0))),
        (.400, key(GUARD, root=(S, 0), hip=(.024, -.078, -.136), hipr=(42, 3, 10), sp=(30, 7, 16), gaze=(-3, 12, 0), fl=foot('l', S), fr=foot('r', pitch=56, yaw=-2),
                   hl=('u', .165, -.080, .110), hr=('m', -.130, -.770, 1.410), pr=(-1, -.1, .4), ar=(-24, 1), sh=(5, -7, 12, 16)), .9),
        (.480, key(GUARD, root=(S, 0), hip=(.036, -.080, -.158), hipr=(66, 6, 12), sp=(46, 13, 24), gaze=(-16, 10, 0), fl=foot('l', S, yaw=2), fr=foot('r', .10, lift=.02, pitch=50, yaw=-14),
                   hl=('u', .185, -.040, .070), hr=('m', .330, -.480, 1.190), pr=(-.8, -.6, .2), ar=(-26, 1), sh=(5, -8, 10, 16)), .15),
        (.66, key(GUARD, root=(S, 0), hip=(.030, -.040, -.170), hipr=(40, 5, 12), sp=(26, 9, 26), gaze=(-10, 10, 0), fl=foot('l', S), fr=foot('r', S * .7, lift=.030, pitch=24, yaw=20),
                  hl=('u', .150, -.170, .110), hr=('u', .040, -.300, .000), pr=(-.7, -.1, -.5), sh=(5, 0, 7, 6))),
        (.88, key(stand(S), hip=(.006, .010, -.118), hipr=(-16, 1, 6), sp=(-2, 1, 13), hl=('u', .070, -.310, .160), hr=('u', -.100, -.210, .130))),
        (1.10, stand(S)),
    ]
    return Clip(ks, 1.10, lead=dict(hips=.036, trunk=.014, right=-.018, head=.012), marks=dict(hit0=.330, hit1=.460, chain=.68, free=.82), limb='hand_r', reach=.90, height=1.40, radius=.11, react='Spin_R', tool_='Fist', near=0.90, far=1.24)


def heavy_body():
    """low under the guard: she drops to the level of the belt, and the rear fist goes in below the ribs with the legs pushing"""
    S = .38
    ks = [
        (0, GUARD),
        (.120, key(GUARD, root=(S * .15, 0), hip=(-.020, .050, -.210), hipr=(-44, -3, 8), sp=(-20, -6, 20), gaze=(3, 0, 0), fl=foot('l', S * .5, lift=.024, pitch=-6), fr=foot('r', pitch=18),
                   hl=('u', .050, -.350, .220), hr=('u', -.200, -.030, -.040), pr=(-.6, 1, -.3), sh=(8, 4, 2, -9)), .7),
        (.220, key(GUARD, root=(S * .70, 0), hip=(-.004, -.010, -.262), hipr=(-14, 0, 14), sp=(-10, -2, 24), gaze=(1, -4, 0), fl=foot('l', S), fr=foot('r', pitch=44, yaw=20),
                   hl=('u', .080, -.300, .220), hr=('m', -.200, -.300, .940), pr=(-.8, .7, -.1), ar=(10, 1), sh=(9, 2, 5, 0))),
        (.290, key(GUARD, root=(S * .97, 0), hip=(.014, -.100, -.252), hipr=(28, 2, 18), sp=(26, 5, 22), gaze=(-2, -4, 0), fl=foot('l', S), fr=foot('r', pitch=58, yaw=4),
                   hl=('u', .110, -.190, .210), hr=('m', -.030, -.800, 1.010), pr=(-.9, .1, -.2), ar=(-20, 1), sh=(10, -4, 8, 16)), .5),
        (.360, key(GUARD, root=(S, 0), hip=(.016, -.114, -.240), hipr=(34, 2, 17), sp=(30, 6, 20), gaze=(-3, -3, 0), fl=foot('l', S), fr=foot('r', .03, pitch=60, yaw=0),
                   hl=('u', .112, -.186, .210), hr=('m', .000, -.830, 1.040), pr=(-.9, .1, -.2), ar=(-24, 1), sh=(10, -4, 8, 17)), 0),
        (.56, key(stand(S), hip=(.008, -.016, -.178), hipr=(0, 1, 9), sp=(4, 2, 16), gaze=(-1, 2, 0), fr=foot('r', S * .7, lift=.020, pitch=28, yaw=24), hl=('u', .080, -.280, .190), hr=('u', -.120, -.260, .060), sh=(6, 0, 5, 2))),
        (.96, stand(S)),
    ]
    return Clip(ks, .96, lead=dict(hips=.030, trunk=.012, right=-.016), marks=dict(hit0=.245, hit1=.350, chain=.50, free=.66), limb='hand_r', reach=.90, height=1.02, radius=.10, react='Gut', tool_='Fist', near=0.90, far=1.36)


# ---------------------------------------------------------------- off the line
def lean_b():
    """leaning away: the weight sinks into the rear leg, the chin goes back out of reach and the lead hand stays out in between; then the rear leg gives it
    all back"""
    ks = [
        (0, GUARD),
        (.085, key(GUARD, root=(0, 0), hip=(-.022, .096, -.132), hipr=(-36, -2, -4), sp=(-13, -4, -9), gaze=(0, 6, 0), fl=foot('l', pitch=-6), fr=foot('r', pitch=6),
                   hl=('u', .050, -.350, .150), hr=('u', -.105, -.180, .200), sh=(7, 6, 7, 0)), .6),
        (.170, key(GUARD, root=(0, 0), hip=(-.030, .130, -.160), hipr=(-38, -3, -8), sp=(-15, -6, -17), gaze=(0, 12, 0), fl=foot('l', pitch=-12), fr=foot('r', pitch=0),
                   hl=('u', .060, -.360, .120), hr=('u', -.095, -.190, .215), sh=(8, 7, 8, 0)), .3),
        (.280, key(GUARD, root=(0, 0), hip=(-.026, .118, -.156), hipr=(-37, -2, -4), sp=(-13, -4, -8), gaze=(0, 11, 0), fl=foot('l', pitch=-9), fr=foot('r', pitch=6),
                   hl=('u', .052, -.350, .150), hr=('u', -.110, -.175, .195), sh=(6, 4, 6, 0))),
        (.420, key(GUARD, hip=(-.004, .030, -.112), hipr=(-31, 0, 5), sp=(-9, 0, 11), hl=('u', .042, -.340, .175))),
        (.56, GUARD),
    ]
    return Clip(ks, .56, lead=dict(head=.018, trunk=.010, left=-.010), marks=dict(safe0=.05, safe1=.30, free=.26))


def slip(s):
    """slipping a blow: the head goes past it on one side, the knees and the trunk take it there, the eyes stay on the other"""
    ks = [
        (0, GUARD),
        (.075, key(GUARD, hip=(s * .046, .016, -.136), hipr=(-30 + s * 12, s * 3, 5), sp=(-9 + s * 13, s * 13, 14), gaze=(-s * 2, 5, -s * 5), fl=foot('l', pitch=10 if s < 0 else 0, yaw=-12 if s > 0 else -4), fr=foot('r', pitch=22 if s > 0 else 8),
                   hl=('u', .052, -.310, .205), hr=('u', -.105, -.175, .205), sh=(7, 0, 7, 0)), .6),
        (.150, key(GUARD, hip=(s * .072, .012, -.166), hipr=(-30 + s * 18, s * 4, 6), sp=(-9 + s * 18, s * 20, 18), gaze=(-s * 3, 4, -s * 8), fl=foot('l', pitch=16 if s < 0 else 0, yaw=-12 if s > 0 else 0), fr=foot('r', pitch=28 if s > 0 else 6),
                   hl=('u', .056, -.300, .215), hr=('u', -.095, -.180, .215), sh=(8, 0, 8, 0)), .3),
        (.250, key(GUARD, hip=(s * .050, .008, -.150), hipr=(-30 + s * 10, s * 3, 6), sp=(-9 + s * 8, s * 11, 15), gaze=(-s * 1, 5, -s * 3), fr=foot('r', pitch=20 if s > 0 else 10), hl=('u', .050, -.320, .195), hr=('u', -.110, -.170, .190), sh=(6, 0, 6, 0))),
        (.48, GUARD),
    ]
    return Clip(ks, .48, lead=dict(head=.014, trunk=.008), marks=dict(safe0=.045, safe1=.25, free=.22))


def sidestep(s, D=.62):
    """one quick step to the side and round: the near foot goes, the far one follows, and she never stops facing the other"""
    f, r = .06, -s                                              # s 1: to her left
    a, b = _order(0, r)
    at = lambda q: (f * q, r * D * q)
    ks = [
        (0, GUARD),
        (.060, key(GUARD, root=at(.08), hip=(s * .024, .020, -.124), sp=(-9, s * 7, 11), **{'f' + b: foot(b, pitch=24), 'f' + a: foot(a, *at(.25), lift=.030)}), .8),
        (.150, key(GUARD, root=at(.50), hip=(s * .010, .020, -.110), sp=(-9, s * 9, 10), **{'f' + a: foot(a, *at(1), lift=.012), 'f' + b: foot(b, *at(.10), pitch=34)},
                   hl=('u', .058, -.330, .165), hr=('u', -.135, -.150, .150))),
        (.240, key(GUARD, root=at(.88), hip=(-s * .014, .020, -.124), sp=(-9, -s * 2, 10), **{'f' + a: foot(a, *at(1)), 'f' + b: foot(b, *at(.72), lift=.040, pitch=16)})),
        (.330, key(stand(*at(1)), hip=(-s * .010, .020, -.116), sp=(-9, -s * 2, 10))),
        (.46, stand(*at(1))),
    ]
    return Clip(ks, .46, lead=dict(head=.012), marks=dict(safe0=.04, safe1=.24, free=.25))


def parry_r():
    """the other way round: the rear hand comes across and pats the blow past her face, open palm, and the lead shoulder is already turning in behind it"""
    S = .05
    ks = [
        (0, key(BLOCK, sp=(-4, 0, 14), hr=('u', -.090, -.240, .215))),
        (.045, key(BLOCK, hip=(-.006, .030, -.110), sp=(-14, -2, 12), hr=('u', -.150, -.290, .205), ar=(0, .3), hl=('u', .070, -.200, .170), pr=(-.8, .2, -.8)), .5),
        (.110, key(BLOCK, root=(S * .7, 0), hip=(.008, .006, -.106), hipr=(-14, 0, 5), sp=(12, 3, 10), gaze=(0, 9, 0), fr=foot('r', pitch=24, yaw=30), fl=foot('l', S, lift=.008),
                   hr=('u', .060, -.370, .170), pr=(-.8, .1, -.7), ar=(-30, .05), hl=('u', .150, -.110, .110), sh=(3, -6, 9, 10)), .5),
        (.180, key(BLOCK, root=(S, 0), hip=(.012, .002, -.110), hipr=(-10, 0, 5), sp=(17, 4, 11), gaze=(0, 9, 0), fr=foot('r', pitch=26, yaw=28), fl=foot('l', S),
                   hr=('u', .130, -.330, .100), pr=(-.8, .0, -.7), ar=(-36, .1), hl=('u', .165, -.085, .100), sh=(3, -7, 8, 10)), .6),
        (.34, key(stand(S), hip=(.004, .012, -.094), hipr=(-24, 0, 4), sp=(0, 1, 10), hr=('u', -.050, -.260, .130), hl=('u', .100, -.250, .150))),
        (.50, stand(S)),
    ]
    return Clip(ks, .50, lead=dict(hips=.010, trunk=.006), marks=dict(free=.19))


# ---------------------------------------------------------------- making room
def shove():
    """both palms on the chest and the legs behind them: she loads short, and the arms are straight only when the other is already going"""
    S = .30
    ks = [
        (0, GUARD),
        (.100, key(GUARD, root=(S * .3, 0), hip=(.0, .030, -.150), hipr=(-16, 0, 8), sp=(-4, 0, 14), gaze=(0, 7, 0), fl=foot('l', S * .7, lift=.018), fr=foot('r', pitch=22),
                   hl=('u', .110, -.150, .040), hr=('u', -.120, -.130, .040), pl=(.9, .8, -.5), pr=(-.9, .8, -.5), al=(-30, .1), ar=(-30, .1), sh=(4, -8, 4, -8)), .7),
        (.180, key(GUARD, root=(S * .85, 0), hip=(.004, -.040, -.140), hipr=(-8, 0, 9), sp=(-2, 0, 12), gaze=(0, 8, 0), fl=foot('l', S), fr=foot('r', pitch=42, yaw=28),
                   hl=('m', .120, -.450, 1.240), hr=('m', -.120, -.430, 1.240), pl=(.9, .5, -.6), pr=(-.9, .5, -.6), al=(-40, 0), ar=(-40, 0), sh=(5, 6, 5, 6))),
        (.250, key(GUARD, root=(S, 0), hip=(.006, -.110, -.122), hipr=(-4, 0, 12), sp=(-1, 0, 11), gaze=(0, 11, 0), fl=foot('l', S), fr=foot('r', pitch=54, yaw=24),
                   hl=('m', .125, -.700, 1.290), hr=('m', -.125, -.690, 1.290), pl=(.9, .3, -.6), pr=(-.9, .3, -.6), al=(-44, 0), ar=(-44, 0), sh=(6, 15, 6, 15)), .6),
        (.310, key(GUARD, root=(S, 0), hip=(.006, -.120, -.122), hipr=(-4, 0, 13), sp=(-1, 0, 12), gaze=(0, 11, 0), fl=foot('l', S), fr=foot('r', .02, pitch=55, yaw=24),
                   hl=('m', .125, -.720, 1.290), hr=('m', -.125, -.710, 1.290), pl=(.9, .3, -.6), pr=(-.9, .3, -.6), al=(-44, 0), ar=(-44, 0), sh=(6, 16, 6, 16)), 0),
        (.48, key(stand(S), hip=(.0, -.004, -.110), hipr=(-20, 0, 6), sp=(-6, 0, 11), fr=foot('r', S * .7, lift=.020, pitch=26), hl=('u', .080, -.300, .150), hr=('u', -.120, -.230, .140), al=(-12, .6), ar=(-12, .6))),
        (.74, stand(S)),
    ]
    return held(Clip(ks, .74, lead=dict(hips=.022, left=-.010, right=-.010), marks=dict(hit0=.170, hit1=.290, chain=.34, free=.50), limb='hand_r', reach=.78, height=1.29, radius=.13, react='Shoved', tool_='Palm', near=0.62, far=1.12),
                l=[(0, 0, (0, -.5, .85), (0, -.9, .4), 60), (.10, .9, (.2, -.35, .90), (0, -1, .2), 18), (.18, 1, (.2, -.32, .94), (0, -1, 0), 10), (.32, 1, (.2, -.36, .92), (0, -1, 0), 14), (.48, .3, (.2, -.5, .85), (0, -.9, .3), 40), (.60, 0, (0, -.5, .85), (0, -.9, .4), 60)],
                r=[(0, 0, (0, -.5, .85), (0, -.9, .4), 60), (.10, .9, (-.2, -.35, .90), (0, -1, .2), 18), (.18, 1, (-.2, -.32, .94), (0, -1, 0), 10), (.32, 1, (-.2, -.36, .92), (0, -1, 0), 14), (.48, .3, (-.2, -.5, .85), (0, -.9, .3), 40), (.60, 0, (0, -.5, .85), (0, -.9, .4), 60)])


def shoved(D=1.05):
    """being shoved: the chest goes first and the head is left behind, the arms fly up to find a hold, and three short steps catch up with the body"""
    at = lambda q: (-D * q, 0)
    ks = [
        (0, GUARD),
        (.055, key(GUARD, root=at(.04), hip=(.0, .075, -.070), hipr=(-28, 0, -9), sp=(-6, 0, -21), gaze=(0, 26, 0), hl=('u', .170, -.330, .120), hr=('u', -.200, -.260, .110), al=(0, .3), ar=(0, .3), sh=(8, 10, 8, 10)), .7),
        (.170, key(GUARD, root=at(.30), hip=(.0, .090, -.116), hipr=(-26, 0, -12), sp=(-4, 0, -20), gaze=(0, 18, 0), fr=foot('r', *at(.52), lift=.040, pitch=10), fl=foot('l', pitch=-14),
                   hl=('u', .330, -.260, .170), hr=('u', -.340, -.180, .150), pl=(1, .4, -.4), pr=(-1, .4, -.4), al=(0, .1), ar=(0, .1), sh=(12, 2, 12, 2))),
        (.300, key(GUARD, root=at(.62), hip=(.0, .050, -.150), hipr=(-28, 0, 0), sp=(-8, 0, 4), gaze=(0, 8, 0), fr=foot('r', *at(.58), pitch=0), fl=foot('l', *at(.62), lift=.050, pitch=6),
                   hl=('u', .340, -.270, .040), hr=('u', -.350, -.190, .030), pl=(1, .3, -.5), pr=(-1, .3, -.5), al=(0, .1), ar=(0, .1), sh=(8, 0, 8, 0))),
        (.430, key(GUARD, root=at(.88), hip=(.0, .040, -.172), hipr=(-30, 0, 5), sp=(-9, 0, 16), gaze=(0, 10, 0), fl=foot('l', *at(.98)), fr=foot('r', *at(.90), lift=.040, pitch=16),
                   hl=('u', .260, -.300, .010), hr=('u', -.280, -.210, .000), al=(0, .3), ar=(0, .3), sh=(5, 0, 5, 0))),
        (.580, key(stand(*at(1)), hip=(.0, .026, -.150), hipr=(-30, 0, 6), sp=(-9, 0, 15), gaze=(0, 9, 0), hl=('u', .130, -.330, .100), hr=('u', -.190, -.180, .090), al=(0, .7), ar=(0, .7))),
        (.86, stand(*at(1))),
    ]
    return Clip(ks, .86, lead=dict(head=-.030, left=-.022, right=-.030), marks=dict(free=.62))


# ---------------------------------------------------------------- a gun in the right hand, and somebody too close for it
# every gun is held as the signal pistol is, so these serve them all. They begin and end in the armed stance (av_fight.PGUARD)
import av_fight as F


def _pst(f=0., **kw):
    """the armed stance f metres further on"""
    return key(F.PGUARD, root=(f, 0), fl=foot('l', f), fr=foot('r', f), **kw)


def gun_butt():
    """the butt of the gun brought down on the brow like a hammer: the muzzle goes up past her ear, the lead hand reaches out to find the head, and the
    trunk folds after the blow"""
    S, G = .24, F.PGUARD
    ks = [
        (0, G),
        (.110, F.pk(key(G, root=(S * .3, 0), hip=(-.022, .044, -.100), hipr=(-46, -3, 2), sp=(-24, -8, 2), gaze=(4, 6, 0), fl=foot('l', S * .8, lift=.020), fr=foot('r', pitch=16),
                        hl=('u', .060, -.400, .120), al=(-10, .25), sh=(6, 7, 12, -8)), ('m', -.290, -.020, 1.560), (.10, .30, .95), up=(0, .95, -.30), by='grip', pr=(-1, .3, -.1), ar=(0, 1), tf=.6), .8),
        (.190, F.pk(key(G, root=(S * .85, 0), hip=(.002, -.018, -.096), hipr=(-6, 0, 5), sp=(-2, -2, 6), gaze=(1, 8, 0), fl=foot('l', S), fr=foot('r', pitch=38, yaw=20),
                        hl=('u', .090, -.300, .120), al=(-10, .4), sh=(5, 0, 13, 4)), ('m', -.170, -.420, 1.620), (.05, -.12, .99), up=(0, .99, .12), by='grip', pr=(-1, .1, -.2), ar=(0, 1), tf=.6)),
        (.245, F.pk(key(G, root=(S, 0), hip=(.014, -.064, -.112), hipr=(28, 2, 10), sp=(24, 5, 18), gaze=(-2, 9, 0), fl=foot('l', S), fr=foot('r', pitch=54, yaw=4),
                        hl=('u', .130, -.160, .080), al=(0, .7), sh=(4, -5, 9, 14)), ('m', -.030, -.660, 1.440), (.05, -.66, .75), up=(0, .75, .66), by='grip', pr=(-1, .0, -.5), ar=(0, 1), tf=.6), .7),
        (.310, F.pk(key(G, root=(S, 0), hip=(.018, -.070, -.130), hipr=(36, 3, 13), sp=(30, 7, 25), gaze=(-4, 8, 0), fl=foot('l', S), fr=foot('r', .04, pitch=56, yaw=0),
                        hl=('u', .135, -.150, .070), al=(0, .7), sh=(4, -5, 6, 14)), ('m', .020, -.600, 1.260), (.05, -.80, .60), up=(0, .60, .80), by='grip', pr=(-1, .0, -.6), ar=(0, 1), tf=.6), 0),
        (.50, F.pk(key(G, root=(S, 0), hip=(.006, -.008, -.108), hipr=(-6, 0, 6), sp=(0, 1, 13), fl=foot('l', S), fr=foot('r', S * .75, lift=.018, pitch=26, yaw=26),
                       hl=('u', .080, -.290, .060), al=(0, .5), sh=(3, 0, 4, 3)), ('m', -.170, -.420, 1.120), (.08, -.95, -.10), by='grip', pr=(-.8, .6, -.5), tf=.8)),
        (.80, _pst(S)),
    ]
    return Clip(ks, .80, lead=dict(hips=.030, trunk=.012, head=.010), marks=dict(hit0=.190, hit1=.300, chain=.40, free=.54), limb='hand_r', reach=.70, height=1.44, radius=.09, react='Head', tool_='Butt', point=[-.084, 0., -.132], near=.55, far=.95)


def gun_muzzle():
    """the muzzle rammed in under the ribs, short and straight from the hip: it is there to double somebody over, and it ends with the gun between the two"""
    S, G = .20, F.PGUARD
    ks = [
        (0, G),
        (.075, F.pk(key(G, root=(S * .3, 0), hip=(-.012, .040, -.116), hipr=(-42, 0, 5), sp=(-18, -3, 10), gaze=(3, 6, 0), fl=foot('l', S * .8, lift=.016), fr=foot('r', pitch=18), sh=(4, 3, 1, -10)),
                    ('m', -.270, .100, 1.020), (.08, -1, .02), by='grip', pr=(-.4, 1, .1), tf=.4), .7),
        (.150, F.pk(key(G, root=(S * .9, 0), hip=(.006, -.050, -.134), hipr=(4, 1, 11), sp=(12, 2, 15), gaze=(-1, 6, 0), fl=foot('l', S), fr=foot('r', pitch=48, yaw=16), hl=('u', .110, -.230, .090), sh=(4, -3, 5, 13)),
                    ('m', -.100, -.440, 1.080), (.10, -1, .10), by='grip', pr=(-.8, .7, -.2), tf=.4), .6),
        (.200, F.pk(key(G, root=(S, 0), hip=(.008, -.062, -.136), hipr=(10, 1, 12), sp=(16, 2, 16), gaze=(-1, 6, 0), fl=foot('l', S), fr=foot('r', pitch=50, yaw=14), hl=('u', .112, -.225, .090), sh=(4, -3, 5, 14)),
                    ('m', -.085, -.480, 1.100), (.10, -1, .14), by='grip', pr=(-.8, .7, -.2), tf=.4), 0),
        (.340, F.pk(key(G, root=(S, 0), hip=(.0, .000, -.106), hipr=(-18, 0, 6), sp=(-4, 0, 10), fl=foot('l', S), fr=foot('r', S * .8, lift=.012, pitch=24, yaw=30)),
                    ('m', -.200, -.180, 1.030), (.10, -.98, -.18), by='grip', pr=(-.6, .9, -.3), tf=.9)),
        (.58, _pst(S)),
    ]
    return Clip(ks, .58, lead=dict(hips=.022, trunk=.008), marks=dict(hit0=.110, hit1=.195, chain=.26, free=.36), limb='hand_r', reach=.72, height=1.10, radius=.09, react='Gut', tool_='Muzzle', point=[.200, 0., 0.], near=.60, far=1.0)


def gun_shove():
    """the free palm on the breastbone and a hard push off the rear leg, the gun held back at the hip where nobody can reach it, its muzzle on them"""
    S, G = .26, F.PGUARD
    back = lambda k, y=.090, tf=1.: F.pk(k, ('m', -.300, y, 1.010), (.16, -.98, .02), by='grip', pr=(-.4, 1, .0), tf=tf)
    ks = [
        (0, G),
        (.095, back(key(G, root=(S * .3, 0), hip=(-.010, .040, -.134), hipr=(-18, 0, 5), sp=(6, 0, 11), gaze=(-2, 6, 0), fl=foot('l', S * .75, lift=.018), fr=foot('r', pitch=16),
                        hl=('u', .120, -.170, .040), pl=(.9, .8, -.5), sh=(3, -9, 3, 0)), .0), .7),
        (.170, back(key(G, root=(S * .88, 0), hip=(.0, -.034, -.130), hipr=(-40, 0, 8), sp=(-14, 0, 12), gaze=(2, 7, 0), fl=foot('l', S), fr=foot('r', pitch=42, yaw=30),
                        hl=('m', .060, -.500, 1.260), pl=(.9, .5, -.6), al=(0, 0), sh=(5, 7, 3, -4)))),
        (.230, back(key(G, root=(S, 0), hip=(.0, -.086, -.124), hipr=(-56, 0, 10), sp=(-30, 2, 12), gaze=(3, 9, 0), fl=foot('l', S), fr=foot('r', pitch=52, yaw=30),
                        hl=('m', .010, -.780, 1.310), pl=(.9, .3, -.6), al=(0, 0), sh=(7, 16, 3, -8))), .6),
        (.290, back(key(G, root=(S, 0), hip=(.0, -.092, -.124), hipr=(-58, 0, 11), sp=(-32, 2, 13), gaze=(3, 9, 0), fl=foot('l', S), fr=foot('r', .02, pitch=53, yaw=30),
                        hl=('m', .000, -.790, 1.310), pl=(.9, .3, -.6), al=(0, 0), sh=(7, 16, 3, -8))), 0),
        (.46, back(key(G, root=(S, 0), hip=(.0, .002, -.106), hipr=(-38, 0, 6), sp=(-14, 0, 11), fl=foot('l', S), fr=foot('r', S * .7, lift=.018, pitch=26, yaw=34), hl=('u', .070, -.330, .080), al=(0, .3)), .0)),
        (.72, _pst(S)),
    ]
    return held(Clip(ks, .72, lead=dict(hips=.024, trunk=.008, left=-.012), marks=dict(hit0=.155, hit1=.280, chain=.34, free=.46), limb='hand_l', reach=.86, height=1.31, radius=.12, react='Shoved', tool_='Palm', near=.62, far=1.14),
                l=[(0, 0, (0, -.5, .85), (0, -.9, .4), 60), (.10, .9, (-.1, -.35, .90), (0, -1, .2), 18), (.18, 1, (-.1, -.32, .94), (0, -1, 0), 10), (.30, 1, (-.1, -.36, .92), (0, -1, 0), 14), (.46, .3, (0, -.5, .85), (0, -.9, .3), 40), (.60, 0, (0, -.5, .85), (0, -.9, .4), 60)])


def gun_kick():
    """the push kick with the gun in her hand"""
    c = F.armed(F.heavy_fwd, kit=F.PKIT)
    c.meta.update(tool_='Foot', near=.75, far=1.5)
    return c


def gun_hold():
    """somebody has hold of the gun: both hands on it, elbows in, the hip turned between it and them, and she wrenches it one way and the other. Runs on until
    the struggle is decided"""
    G = key(F.PGUARD, sh=(2, 4, 2, -2))

    def at(q, z, yaw, bore, lean):
        k = F.pk(key(G, hip=(.0, .030, -.150 + z), hipr=(-34 + yaw, 0, 7), sp=(-8 + yaw * .7, lean, 17), gaze=(-yaw * .6, 10, 0), fr=foot('r', pitch=8), pl=(.8, .4, -.9)),
                 ('m', -.130 + q, -.330, 1.090 + z), bore, by='grip', pr=(-.8, .7, -.5), ar=(0, 1), tf=.2)
        w = F.on_gun(k, F._FORE)
        return key(k, hl=('m', w[0] + .025, w[1] + .020, w[2] - .045), al=(-30, .75))
    A = at(0, 0, 0, (.35, -.92, .15), 0)
    ks = [(0, A), (.16, at(.085, .035, 17, (.62, -.75, .30), 5), .6), (.42, at(.060, -.020, 11, (.52, -.84, -.02), 3)), (.60, at(-.075, .020, -15, (.02, -.98, .28), -5), .6), (.92, at(-.040, -.030, -8, (.16, -.98, -.05), -3)),
          (1.10, at(.050, .050, 9, (.48, -.80, .42), 4), .6), (1.40, at(.010, .0, 2, (.38, -.91, .18), 1)), (1.60, A)]
    return Clip(ks[:-1], 1.60, loop=True, lead=dict(hips=.030, trunk=.012, head=-.020))


# ---------------------------------------------------------------- on somebody who lies there
def finish():
    """on someone who lies beaten: she steps up to him and goes down on her rear knee beside his ribs, takes hold of his collar with her lead hand, and
    drives the rear fist straight down with her shoulders behind it; then she pushes herself up off him"""
    S = .30
    kn = dict(root=(S, 0), fl=foot('l', S, yaw=8), fr=(-.150, .300 - S, 0, 64, 14), kl=(.30, -1, .1), kr=(-.22, -1, -.35))
    ks = [
        (0, GUARD),
        (.17, key(GUARD, root=(S * .6, 0), hip=(.0, -.010, -.200), hipr=(-26, 0, 12), sp=(-6, 0, 20), gaze=(0, 26, 0), fl=foot('l', S * .9, lift=.030, pitch=-6), fr=foot('r', pitch=34),
                  hl=('m', .100, -.520, .860), pl=(1, .2, -.2), hr=('u', -.165, -.120, .100), pr=(-.8, .8, -.2), sh=(4, 8, 4, -3)), .7),
        (.33, key(GUARD, **kn, hip=(.010, -.030, -.440), hipr=(-20, 0, 14), sp=(-10, 0, 30), gaze=(0, 24, 0),
                  hl=('m', .080, -.610, .330), pl=(1, .1, .1), al=(-20, .3), hr=('m', -.300, -.020, .860), pr=(-.9, .8, .2), ar=(10, 1), sh=(-2, 13, 6, -6))),
        (.47, key(GUARD, **kn, hip=(.004, .000, -.410), hipr=(-34, -2, 8), sp=(-26, -7, 16), gaze=(6, 30, 0),
                  hl=('m', .080, -.600, .350), pl=(1, .1, .1), al=(-20, .95), hr=('m', -.330, .110, 1.110), pr=(-.9, .7, .1), ar=(16, 1), sh=(-2, 14, 13, -12)), .7),
        (.565, key(GUARD, **kn, hip=(.012, -.060, -.470), hipr=(-4, 2, 22), sp=(12, 4, 34), gaze=(-2, 14, 0),
                  hl=('m', .110, -.590, .340), pl=(1, .2, .3), al=(-20, .95), hr=('m', -.030, -.640, .330), pr=(-1, .3, .3), ar=(-8, 1), sh=(2, 4, 2, 13)), .5),
        (.63, key(GUARD, **kn, hip=(.012, -.070, -.480), hipr=(0, 2, 24), sp=(16, 5, 36), gaze=(-2, 12, 0),
                  hl=('m', .112, -.586, .335), pl=(1, .2, .3), al=(-20, .95), hr=('m', -.024, -.650, .285), pr=(-1, .3, .3), ar=(-10, 1), sh=(2, 3, 1, 14)), 0),
        (.80, key(GUARD, **kn, hip=(.010, -.056, -.466), hipr=(-6, 1, 21), sp=(8, 3, 32), gaze=(-1, 18, 0),
                  hl=('m', .105, -.590, .345), pl=(1, .2, .3), al=(-20, .7), hr=('m', -.060, -.600, .350), pr=(-1, .4, .2), ar=(-6, .9), sh=(2, 5, 2, 9)), .3),
        (1.04, key(GUARD, root=(S, 0), hip=(.006, -.010, -.260), hipr=(-20, 0, 12), sp=(-4, 0, 18), gaze=(0, 20, 0), fl=foot('l', S, yaw=8), fr=foot('r', S * .45, lift=.020, pitch=34),
                   hl=('u', .070, -.330, .090), hr=('u', -.140, -.220, .070), sh=(4, 4, 4, 0))),
        (1.32, stand(S)),
    ]
    return held(Clip(ks, 1.32, lead=dict(hips=.022, right=-.012), marks=dict(hit0=.53, hit1=.63, kill=.575, chain=.92, free=1.10), limb='hand_r', reach=.68, height=.30, radius=.08, tool_='Fist'),
                l=[(0, 0, (0, -.7, -.6), (0, .3, -1), 40), (.17, .6, (-.1, -.8, -.6), (-.2, .3, -1), 14), (.33, 1, (-.25, -.9, -.35), (-.1, .3, -1), 34), (.47, 1, (-.25, -.9, -.35), (-.1, .3, -1), 78), (.80, 1, (-.25, -.9, -.35), (-.1, .3, -1), 70),
                   (.95, 0, (-.1, -.8, -.3), (-.1, .3, -1), 30), (1.32, 0, (0, -.7, .6), (-.8, 0, -.3), 60)])


def ground_fist():
    """on somebody who was knocked down and is not beaten: a long step in, astride him: the lead foot beyond him, the rear knee on this side, for she mostly comes from his feet; the lead hand on his chest to
    keep him there and the rear fist short and straight down after it; she is up again before he is"""
    S = .30
    kn = dict(root=(S, 0), fl=foot('l', S, yaw=24, wide=.17), kl=(.9, -1, .1), kr=(-.95, -1, -.25))
    ks = [
        (0, GUARD),
        (.13, key(GUARD, root=(S * .6, 0), hip=(.0, -.020, -.220), hipr=(-24, 0, 16), sp=(-8, 0, 24), gaze=(0, 26, 0), fl=foot('l', S * .9, lift=.060, pitch=-6, yaw=10, wide=.12), fr=foot('r', pitch=36, wide=.02),
                  hl=('m', .100, -.560, .780), pl=(1, .2, -.2), hr=('u', -.170, -.080, .110), pr=(-.8, .8, -.2), sh=(4, 8, 6, -4)), .7),
        (.25, key(GUARD, **kn, hip=(.010, -.050, -.400), hipr=(-30, -2, 20), sp=(-22, -5, 28), gaze=(4, 24, 0), fr=foot('r', .04, pitch=58, yaw=14, wide=.14),
                  hl=('m', .090, -.640, .335), pl=(1, .1, .1), al=(-20, .1), hr=('m', -.250, -.180, 1.020), pr=(-.9, .5, .3), ar=(14, 1), sh=(-2, 14, 14, -8)), .7),
        # over his chest first and then down on it: a fist that comes forward and down at once brushes his belt on the way
        (.297, key(GUARD, **kn, hip=(.014, -.074, -.440), hipr=(-15, 0, 23), sp=(-3, 0, 34), gaze=(0, 17, 0), fr=foot('r', .05, pitch=61, yaw=12, wide=.14),
                   hl=('m', .100, -.630, .335), pl=(1, .1, .2), al=(-20, .1), hr=('m', -.070, -.610, .660), pr=(-1, .4, .5), ar=(4, 1), sh=(0, 9, 8, 6))),
        (.335, key(GUARD, **kn, hip=(.016, -.090, -.462), hipr=(-2, 2, 26), sp=(14, 4, 38), gaze=(-2, 12, 0), fr=foot('r', .06, pitch=64, yaw=10, wide=.16),
                   hl=('m', .110, -.620, .335), pl=(1, .2, .3), al=(-20, .1), hr=('m', -.020, -.660, .320), pr=(-1, .3, .3), ar=(-8, 1), sh=(2, 4, 2, 14)), .5),
        (.385, key(GUARD, **kn, hip=(.016, -.096, -.470), hipr=(1, 2, 27), sp=(17, 5, 40), gaze=(-2, 11, 0), fr=foot('r', .06, pitch=64, yaw=10, wide=.16),
                   hl=('m', .112, -.616, .335), pl=(1, .2, .3), al=(-20, .1), hr=('m', -.016, -.664, .290), pr=(-1, .3, .3), ar=(-10, 1), sh=(2, 3, 1, 15)), 0),
        (.52, key(GUARD, **kn, hip=(.010, -.060, -.360), hipr=(-10, 0, 20), sp=(2, 0, 28), gaze=(0, 18, 0), fr=foot('r', .06, pitch=54, yaw=14, wide=.14),
                  hl=('m', .110, -.560, .520), pl=(1, .2, .2), al=(-10, .2), hr=('u', -.090, -.330, -.060), ar=(-4, .9), sh=(2, 5, 3, 6))),
        (.70, key(GUARD, root=(S, 0), hip=(.006, -.010, -.200), hipr=(-20, 0, 11), sp=(-4, 0, 16), gaze=(0, 18, 0), fl=foot('l', S, lift=.030, yaw=6, wide=.08), fr=foot('r', S * .5, lift=.040, pitch=30, wide=.07),
                  hl=('u', .070, -.330, .110), hr=('u', -.140, -.210, .100), sh=(4, 4, 4, 0))),
        (.92, stand(S)),
    ]
    return held(Clip(ks, .92, lead=dict(hips=.020, right=-.010), marks=dict(hit0=.300, hit1=.385, chain=.46, free=.66), limb='hand_r', reach=.68, height=.31, radius=.10, tool_='Fist', near=.45, far=.95),
                l=[(0, 0, (0, -.7, -.6), (0, .3, -1), 40), (.13, .6, (-.1, -.8, -.5), (0, .2, -1), 8), (.25, 1, (-.3, -.95, -.05), (0, 0, -1), 6), (.40, 1, (-.3, -.95, -.05), (0, 0, -1), 6),
                   (.54, 0, (-.1, -.8, -.2), (0, .1, -1), 20), (.92, 0, (0, -.7, .6), (-.8, 0, -.3), 60)])


def ground_hammer():
    """the heavier of the two: she draws herself up over him with one fist shut in the other hand above her head, and drops onto her rear knee as both
    come down; back, hips and arms arrive together"""
    S = .32
    kn = dict(root=(S, 0), fl=foot('l', S, yaw=24, wide=.17), fr=(.170, .290 - S, 0, 66, 14), kl=(.9, -1, .1), kr=(-.95, -1, -.45))
    ks = [
        (0, GUARD),
        (.17, key(GUARD, root=(S * .6, 0), hip=(.0, -.010, -.070), hipr=(-10, 0, -4), sp=(-4, 0, -8), gaze=(0, 26, 0), fl=foot('l', S * .9, lift=.060, pitch=-6, yaw=10, wide=.12), fr=foot('r', pitch=40, wide=.02),
                  hl=('m', .030, -.420, 1.500), hr=('m', -.030, -.420, 1.500), pl=(1, -.3, -.3), pr=(-1, -.3, -.3), ar=(0, 1), al=(0, .8), sh=(12, 6, 12, 6)), .7),
        (.29, key(GUARD, root=(S, 0), hip=(.0, .010, -.060), hipr=(-6, 0, -10), sp=(-2, 0, -20), gaze=(0, 34, 0), fl=foot('l', S, yaw=24, wide=.17), fr=foot('r', .05, lift=.02, pitch=48, yaw=10, wide=.08),
                  hl=('m', .030, -.120, 1.760), hr=('m', -.030, -.110, 1.760), pl=(1, -.6, .2), pr=(-1, -.6, .2), ar=(0, 1), al=(0, .8), sh=(20, -2, 20, -2)), .6),
        (.375, key(GUARD, root=(S, 0), hip=(.004, -.030, -.250), hipr=(-4, 0, 14), sp=(0, 0, 24), gaze=(0, 22, 0), fl=foot('l', S, yaw=24, wide=.17), fr=foot('r', .06, pitch=60, yaw=12, wide=.14), kl=(.9, -1, .1), kr=(-.95, -1, -.35),
                   hl=('m', .030, -.660, 1.120), hr=('m', -.030, -.660, 1.130), pl=(1, 0, -.3), pr=(-1, 0, -.3), ar=(0, 1), al=(0, .8), sh=(6, 12, 6, 12))),
        (.435, key(GUARD, **kn, hip=(.008, -.080, -.480), hipr=(-2, 0, 24), sp=(4, 0, 42), gaze=(0, 8, 0),
                   hl=('m', .030, -.640, .345), hr=('m', -.030, -.640, .335), pl=(1, .3, .1), pr=(-1, .3, .1), ar=(0, 1), al=(0, .8), sh=(0, 13, 0, 13)), .5),
        (.50, key(GUARD, **kn, hip=(.008, -.086, -.490), hipr=(-2, 0, 25), sp=(4, 0, 45), gaze=(0, 7, 0),
                  hl=('m', .030, -.636, .315), hr=('m', -.030, -.636, .305), pl=(1, .3, .1), pr=(-1, .3, .1), ar=(0, 1), al=(0, .8), sh=(0, 13, 0, 13)), 0),
        (.68, key(GUARD, **kn, hip=(.008, -.050, -.440), hipr=(-10, 0, 18), sp=(-2, 0, 28), gaze=(0, 18, 0),
                  hl=('m', .060, -.560, .540), hr=('m', -.070, -.540, .550), pl=(1, .3, -.2), pr=(-1, .3, -.2), ar=(0, .9), al=(0, .7), sh=(3, 8, 3, 8))),
        (.92, key(GUARD, root=(S, 0), hip=(.006, -.010, -.220), hipr=(-20, 0, 11), sp=(-4, 0, 16), gaze=(0, 18, 0), fl=foot('l', S, lift=.030, yaw=8, wide=.08), fr=foot('r', S * .5, lift=.040, pitch=32, wide=.07),
                  hl=('u', .070, -.330, .110), hr=('u', -.140, -.210, .100), sh=(4, 4, 4, 0))),
        (1.16, stand(S)),
    ]
    return Clip(ks, 1.16, lead=dict(hips=.026, trunk=.012), marks=dict(hit0=.395, hit1=.500, chain=.62, free=.90), limb='hand_r', reach=.68, height=.33, radius=.13, tool_='Fist', near=.45, far=.95)


def clips():
    return dict(Ground_Fist=ground_fist(), Ground_Hammer=ground_hammer(), Finish=finish(), Jab_R=jab_r(), Straight_L=straight_l(), Round_R=round_r(), Elbow_L=elbow_l(), Elbow_R=elbow_r(), Knee=knee(), Palm=palm(), Shoulder=shoulder(), Heavy_Round=heavy_round(), Heavy_Body=heavy_body(),
                Lean_B=lean_b(), Lean_L=slip(1), Lean_R=slip(-1), Side_L=sidestep(1), Side_R=sidestep(-1), Parry_R=parry_r(), Shove=shove(), Shoved=shoved(),
                Pistol_Butt=gun_butt(), Pistol_Muzzle=gun_muzzle(), Pistol_Shove=gun_shove(), Pistol_Kick=gun_kick(), Pistol_Hold=gun_hold())
