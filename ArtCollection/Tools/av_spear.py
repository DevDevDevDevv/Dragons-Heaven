"""Avocet: the ward staff as the spear it is, for the combat redesign (phase 3). Drawn with the keys and the two-handed hold of av_fight.py; stance,
guard, steps, flinches and falls stay those of the salvage hook, which is as long and held at the same places (dh_fight.py, SPEAR).
  far    Light_1 thrust at the chest      Light_2 quick jab at the face     Heavy_Fwd lunge, the whole body behind it
  near   Light_3 the butt end, up under the chin     Butt the same, short, at the ribs     Shove the shaft held across, pushed out
  round  Heavy wide sweep at the height of the ribs, for several     Sweep low, takes the legs away
  answer Parry shaft against what comes, turned over it, and the point is back on him
A thrust is three things in this order: the point finds its line, the rear hand drives, the hips arrive. The point leads and never waves about."""
import av_fight as F
from av_fight import key, Clip, foot, hold, hstand

G, HG = F.GUARD, F.HGUARD
F.TOOL.update(butt=(0, 0, .03 - F.WH.GRIP), mid=(0, 0, .34))
P = dict(pl=(.8, .1, -.6), pr=(-1, .2, -.25))                         # elbows while the shaft slides through the leading hand
Q = dict(pl=(.7, .2, -1), pr=(-.6, .8, -.5))                          # elbows in the stance


def _thrust(S, T, wind, z, dz, deep, t, back, gaze=(0, 10, 0), low=0., **meta):
    """S step, wind the rear hand drawn back, z height of the grip, dz the way the head looks, deep how far the grip goes; t: drawn back, landing, in, out"""
    a, b, c, d = t
    ks = [
        (0, HG),
        (a, hold(G, ('u', -.245, .130 + wind, -.250), (.14, -.95, dz + .16), root=(S * .2, 0), hip=(.0, .020 + wind * .5, -.092 - low * .4), hipr=(-32 - wind * 100, 0, 3), sp=(-10 - wind * 60, 0, 8),
                 fl=foot('l', S * .45, lift=.030, pitch=-6), **Q), .6),
        (b, hold(G, ('m', -.130, -deep + .05, z), (.04, -.995, dz), span=.36, root=(S * .90, 0), hip=(.0, -.036, -.110 - low), hipr=(-8, 0, 7), sp=(6, 2, 16 + low * 60), gaze=gaze,
                 fl=foot('l', S), fr=foot('r', pitch=32, yaw=20), sh=(5, 12, 5, 9), **P), .7),
        (c, hold(G, ('m', -.140, -deep, z), (.03, -.996, dz), span=.31, root=(S, 0), hip=(.0, -.054, -.116 - low), hipr=(-1, 0, 7), sp=(12, 2, 18 + low * 60), gaze=gaze,
                 fl=foot('l', S), fr=foot('r', pitch=40, yaw=17), sh=(5, 12, 5, 14), **P), 0),
        (d, hold(G, ('u', -.240, .070, -.260), (.16, -.93, .32), span=.54, root=(S, 0), hip=(.0, .004, -.094), hipr=(-22, 0, 5), sp=(-4, 0, 11),
                 fl=foot('l', S), fr=foot('r', S * back, lift=.028, pitch=24), **Q)),
        (T, hstand(S)),
    ]
    return Clip(ks, T, lead=dict(hips=.018), marks=dict(hit0=b - .045, hit1=c, chain=(c + d) * .5 - .01, free=d + .02), limb='hand_r', tool='tip', past=.16, tool_='Point', **meta)


def light_1():
    return _thrust(.22, .68, .070, 1.170, .05, .340, (.110, .205, .265, .450), .6, react='Gut')


def light_2():
    """no wind up at all: the hands only, at the face, and back before he has seen it"""
    return _thrust(.10, .48, .010, 1.270, .10, .300, (.060, .130, .175, .310), .6, gaze=(0, 8, 0), react='Head')


def heavy_fwd():
    """the lunge: she sinks, the front foot flies out, and all of her arrives behind the point"""
    S = .74
    ks = [
        (0, HG),
        (.17, hold(G, ('u', -.255, .230, -.270), (.12, -.97, .20), root=(S * .06, 0), hip=(.0, .084, -.150), hipr=(-46, 0, 5), sp=(-22, 0, 12), gaze=(0, 10, 0), fl=foot('l', pitch=-10), **Q), .5),
        (.29, hold(G, ('u', -.210, .060, -.200), (.06, -.99, .10), span=.48, root=(S * .55, 0), hip=(.0, -.020, -.150), hipr=(-24, 0, 7), sp=(-6, 1, 16), gaze=(0, 10, 0),
                   fl=foot('l', S * .8, lift=.070, pitch=-14), fr=foot('r', pitch=36), **P), 1),
        (.37, hold(G, ('m', -.120, -.330, 1.060), (.02, -.998, .06), span=.33, root=(S * .95, 0), hip=(.0, -.060, -.215), hipr=(2, 0, 9), sp=(12, 2, 22), gaze=(0, 12, 0),
                   fl=foot('l', S + .10), fr=foot('r', .10, pitch=50, yaw=16), sh=(5, 13, 6, 14), **P), .7),
        (.44, hold(G, ('m', -.112, -.390, 1.045), (.02, -.998, .06), span=.28, root=(S, 0), hip=(.0, -.080, -.230), hipr=(8, 0, 9), sp=(18, 2, 24), gaze=(0, 12, 0),
                   fl=foot('l', S + .10), fr=foot('r', .16, pitch=54, yaw=14), sh=(5, 13, 6, 17), **P), 0),
        (.72, hold(G, ('u', -.240, .060, -.270), (.16, -.93, .30), span=.54, root=(S, 0), hip=(.0, .004, -.120), hipr=(-20, 0, 6), sp=(-4, 0, 13),
                   fl=foot('l', S + .02), fr=foot('r', S * .7, lift=.034, pitch=26), **Q)),
        (1.02, hstand(S)),
    ]
    return Clip(ks, 1.02, lead=dict(hips=.028), marks=dict(hit0=.31, hit1=.44, chain=.60, free=.74), limb='hand_r', tool='tip', past=.16, tool_='Point', react='Gut')


def light_3():
    """the other end: the point goes back over her left shoulder and the iron foot of the shaft comes up under his chin"""
    S = .26
    ks = [
        (0, HG),
        (.11, hold(G, ('u', -.270, .120, -.290), (.46, -.46, .76), span=.52, root=(S * .3, 0), hip=(.0, .036, -.120), hipr=(-44, 0, 4), sp=(-18, 0, 12), gaze=(0, 9, 0),
                   fl=foot('l', S * .5, lift=.026, pitch=-6), **Q), .7),
        (.21, hold(G, ('m', -.030, -.330, 1.130), (.60, .20, .78), span=.50, root=(S * .9, 0), hip=(.004, -.020, -.108), hipr=(-6, 0, 7), sp=(8, 2, 10), gaze=(0, 6, 0),
                   fl=foot('l', S), fr=foot('r', pitch=30, yaw=20), pl=(1, .1, -.4), pr=(-.8, .2, -.8), sh=(7, 2, 5, 9)), .9),
        (.29, hold(G, ('m', .010, -.400, 1.290), (.56, .64, .53), span=.48, root=(S, 0), hip=(.006, -.040, -.090), hipr=(10, 0, 6), sp=(18, 3, 5), gaze=(0, 3, 0),
                   fl=foot('l', S), fr=foot('r', pitch=40, yaw=16), pl=(1, .2, -.3), pr=(-.8, .1, -.8), sh=(9, -4, 8, 13)), 0),
        (.52, hold(G, ('u', -.220, -.040, -.230), (.42, -.50, .76), span=.56, root=(S, 0), hip=(.0, .004, -.094), hipr=(-18, 0, 5), sp=(-2, 0, 9),
                   fl=foot('l', S), fr=foot('r', S * .6, lift=.028, pitch=22), **Q)),
        (.76, hstand(S)),
    ]
    return Clip(ks, .76, lead=dict(hips=.022), marks=dict(hit0=.165, hit1=.28, chain=.42, free=.56), limb='hand_r', tool='butt', tool2='mid', past=0., tool_='Butt', react='Up')


def butt():
    """too near for the point: the foot of the shaft, short and flat, into the ribs"""
    S = .12
    ks = [
        (0, HG),
        (.08, hold(G, ('u', -.270, -.060, -.260), (.62, -.24, .75), span=.52, root=(S * .4, 0), hip=(.0, .030, -.110), hipr=(-44, 0, 4), sp=(-18, 0, 12), gaze=(0, 9, 0),
                   fl=foot('l', S * .5, lift=.020), **Q), .7),
        (.16, hold(G, ('m', .060, -.370, 1.090), (.76, .42, .50), span=.50, root=(S, 0), hip=(.004, -.024, -.116), hipr=(-2, 0, 7), sp=(12, 2, 12), gaze=(0, 9, 0),
                   fl=foot('l', S), fr=foot('r', pitch=30, yaw=20), pl=(1, .1, -.5), pr=(-.9, .3, -.6), sh=(7, 0, 4, 10)), .8),
        (.21, hold(G, ('m', .110, -.430, 1.110), (.70, .52, .48), span=.50, root=(S, 0), hip=(.006, -.034, -.118), hipr=(6, 0, 7), sp=(17, 2, 12), gaze=(0, 9, 0),
                   fl=foot('l', S), fr=foot('r', pitch=36, yaw=18), pl=(1, .1, -.5), pr=(-.9, .3, -.6), sh=(7, -2, 4, 12)), 0),
        (.36, hold(G, ('u', -.230, -.040, -.250), (.46, -.50, .74), span=.56, root=(S, 0), hip=(.0, .006, -.092), hipr=(-20, 0, 5), sp=(-4, 0, 10),
                   fl=foot('l', S), fr=foot('r', S * .6, lift=.018, pitch=16), **Q)),
        (.56, hstand(S)),
    ]
    return Clip(ks, .56, lead=dict(hips=.016), marks=dict(hit0=.10, hit1=.205, chain=.29, free=.40), limb='hand_r', tool='butt', tool2='mid', past=0., tool_='Butt', react='Gut')


def shove():
    """the shaft across his chest, held in both fists, and the hips behind it: he goes back and she has her distance again"""
    S = .30
    W = dict(pl=(1, .3, -.5), pr=(-1, .3, -.5))
    ks = [
        (0, HG),
        (.12, hold(G, ('u', -.300, -.170, -.200), (.92, -.10, .38), span=.60, root=(S * .3, 0), hip=(.0, .044, -.118), hipr=(-14, 0, 5), sp=(-2, 0, 9), gaze=(0, 9, 0),
                   fl=foot('l', S * .5, lift=.030, pitch=-6), sh=(5, 0, 5, 0), **W), .6),
        (.22, hold(G, ('u', -.310, -.390, -.130), (.97, -.04, .22), span=.60, root=(S * .92, 0), hip=(.0, -.030, -.122), hipr=(-6, 0, 9), sp=(4, 0, 15), gaze=(0, 9, 0),
                   fl=foot('l', S), fr=foot('r', pitch=34, yaw=20), sh=(6, 9, 6, 9), **W), .7),
        (.30, hold(G, ('u', -.310, -.440, -.115), (.98, -.02, .20), span=.60, root=(S, 0), hip=(.0, -.050, -.124), hipr=(-4, 0, 10), sp=(5, 0, 18), gaze=(0, 9, 0),
                   fl=foot('l', S), fr=foot('r', pitch=42, yaw=18), sh=(6, 13, 6, 13), **W), 0),
        (.52, hold(G, ('u', -.250, .010, -.250), (.40, -.80, .42), span=.60, root=(S, 0), hip=(.0, .006, -.096), hipr=(-20, 0, 5), sp=(-6, 0, 10),
                   fl=foot('l', S), fr=foot('r', S * .6, lift=.028, pitch=22), **Q)),
        (.74, hstand(S)),
    ]
    return Clip(ks, .74, lead=dict(hips=.022), marks=dict(hit0=.17, hit1=.29, chain=.42, free=.54), limb='hand_r', tool='mid', tool2='tip', past=0., tool_='Shaft')


def heavy():
    """wide, from her right to her left at the height of the ribs, the hips first and the point last: whoever stands round her has to go back"""
    S = .30
    W = dict(pl=(.9, .3, -.6), pr=(-.6, .7, -.5))
    ks = [
        (0, HG),
        (.24, hold(G, ('u', -.200, .200, -.150), (-.84, -.36, .40), span=.44, hip=(-.016, .064, -.118), hipr=(-58, -2, 3), sp=(-30, -3, 5), gaze=(10, 8, 0),
                   fl=foot('l', pitch=-6), sh=(4, 12, 7, -8), **W), .5),
        (.36, hold(G, ('u', -.230, -.060, -.170), (-.42, -.90, .10), span=.46, root=(S * .6, 0), hip=(-.006, .010, -.124), hipr=(-34, 0, 6), sp=(-14, 0, 11), gaze=(4, 9, 0),
                   fl=foot('l', S, lift=.024), fr=foot('r', pitch=22), sh=(5, 10, 5, 0), **W), 1),
        (.44, hold(G, ('u', -.150, -.250, -.165), (.20, -.98, .04), span=.44, root=(S * .95, 0), hip=(.004, -.026, -.126), hipr=(-4, 0, 8), sp=(12, 2, 13), gaze=(-2, 9, 0),
                   fl=foot('l', S), fr=foot('r', pitch=36, yaw=22), sh=(5, 2, 5, 10), pl=(1, .3, -.4), pr=(-.8, .2, -.7)), 1),
        (.53, hold(G, ('u', -.060, -.270, -.160), (.82, -.57, .06), span=.42, root=(S, 0), hip=(.012, -.044, -.124), hipr=(20, 0, 8), sp=(30, 4, 13), gaze=(-10, 9, 0),
                   fl=foot('l', S), fr=foot('r', pitch=46, yaw=8), sh=(6, -6, 5, 14), pl=(1, .5, -.3), pr=(-.7, .1, -.8)), .6),
        (.60, hold(G, ('u', -.050, -.250, -.150), (.95, -.28, .14), span=.42, root=(S, 0), hip=(.012, -.044, -.122), hipr=(24, 0, 8), sp=(33, 4, 13), gaze=(-12, 9, 0),
                   fl=foot('l', S), fr=foot('r', pitch=47, yaw=6), sh=(6, -6, 5, 14), pl=(1, .6, -.3), pr=(-.7, .1, -.8)), 0),
        (.88, hold(G, ('u', -.200, .010, -.230), (.42, -.82, .40), span=.56, root=(S, 0), hip=(.0, .010, -.096), hipr=(-12, 0, 5), sp=(4, 1, 10),
                   fl=foot('l', S), fr=foot('r', S * .6, lift=.030, pitch=24), pl=(.8, .2, -.8), pr=(-.6, .6, -.6))),
        (1.16, hstand(S)),
    ]
    return Clip(ks, 1.16, lead=dict(hips=.030), marks=dict(hit0=.33, hit1=.555, chain=.74, free=.90), limb='hand_r', tool='tip', past=.20, tool_='Shaft')


def sweep():
    """down on the bent front leg, and the shaft goes round a hand above the ground: ankles do not like it"""
    S = .24
    W = dict(pl=(.8, .3, -.7), pr=(-.8, .7, -.1))
    ks = [
        (0, HG),
        (.20, hold(G, ('u', -.270, .130, -.300), (-.66, -.62, -.24), span=.50, root=(S * .4, 0), hip=(-.010, .050, -.270), hipr=(-50, 0, 8), sp=(-24, -2, 20), gaze=(6, 18, 0),
                   fl=foot('l', S * .6, lift=.020), sh=(4, 10, 4, -2), **W), .6),
        (.32, hold(G, ('u', -.220, -.130, -.310), (-.30, -.88, -.35), span=.48, root=(S, 0), hip=(.0, .0, -.330), hipr=(-26, 0, 11), sp=(-8, 0, 27), gaze=(2, 18, 0),
                   fl=foot('l', S), fr=foot('r', pitch=44, yaw=22), sh=(5, 8, 4, 4), **W), 1),
        (.41, hold(G, ('u', -.150, -.230, -.310), (.28, -.89, -.355), span=.46, root=(S, 0), hip=(.006, -.020, -.336), hipr=(-2, 0, 12), sp=(12, 2, 29), gaze=(-4, 16, 0),
                   fl=foot('l', S), fr=foot('r', pitch=52, yaw=14), sh=(5, 2, 4, 10), **W), 1),
        (.50, hold(G, ('u', -.080, -.230, -.300), (.80, -.52, -.30), span=.44, root=(S, 0), hip=(.010, -.024, -.320), hipr=(18, 0, 12), sp=(27, 3, 28), gaze=(-10, 14, 0),
                   fl=foot('l', S), fr=foot('r', pitch=56, yaw=4), sh=(5, -4, 4, 13), pl=(1, .5, -.4), pr=(-.8, .2, -.6)), 0),
        (.78, hold(G, ('u', -.210, .020, -.260), (.40, -.84, .20), span=.56, root=(S, 0), hip=(.0, .010, -.150), hipr=(-14, 0, 6), sp=(2, 1, 14),
                   fl=foot('l', S), fr=foot('r', S * .6, lift=.028, pitch=24), pl=(.8, .2, -.8), pr=(-.6, .6, -.6))),
        (1.06, hstand(S)),
    ]
    return Clip(ks, 1.06, lead=dict(hips=.024), marks=dict(hit0=.29, hit1=.47, chain=.68, free=.82), limb='hand_r', tool='tip', past=.24, tool_='Shaft')


def parry():
    """met with the middle of the shaft, turned over what came, and pressed down past her: the point stands on him when it is over"""
    S = .05
    W = dict(pl=(.9, .2, -.6), pr=(-.7, .5, -.7))
    ks = [
        (0, hold(F.BLOCK, ('u', -.285, -.195, -.120), (.62, -.10, .78), span=.62, sp=(-14, 0, 14), **W)),
        (.06, hold(F.BLOCK, ('u', -.270, -.250, -.110), (.40, -.30, .87), span=.60, hip=(-.006, .030, -.112), sp=(-16, 0, 13), **W), .6),
        (.13, hold(F.BLOCK, ('u', -.190, -.260, -.150), (.42, -.86, .30), span=.54, root=(S * .7, 0), hip=(.006, .0, -.116), hipr=(-18, 0, 6), sp=(6, 0, 13), fl=foot('l', S, lift=.010), **W), .7),
        (.20, hold(F.BLOCK, ('u', -.200, -.170, -.230), (.16, -.98, .02), span=.52, root=(S, 0), hip=(.008, -.004, -.118), hipr=(-22, 0, 6), sp=(6, 0, 13), fl=foot('l', S), **W), .5),
        (.50, hstand(S)),
    ]
    return Clip(ks, .50, lead=dict(hips=.012, trunk=.006), marks=dict(free=.20))


def clips():
    made = dict(Light_1=light_1, Light_2=light_2, Light_3=light_3, Butt=butt, Shove=shove, Heavy=heavy, Heavy_Fwd=heavy_fwd, Sweep=sweep, Parry=parry)
    out = {'Spear_' + n: f() for n, f in made.items()}
    # the gap between the two middles at which each lands well
    for n, a, b in (('Light_1', 1.30, 2.00), ('Light_2', 1.20, 1.85), ('Heavy_Fwd', 1.70, 2.60), ('Light_3', .70, 1.15), ('Butt', .45, .85), ('Shove', .50, .95), ('Heavy', 1.05, 1.85), ('Sweep', 1.00, 1.75)):
        out['Spear_' + n].meta.update(near=a, far=b)
    return out
