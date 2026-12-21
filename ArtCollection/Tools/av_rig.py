"""Avocet: skeleton. Main bones carry Unreal's mannequin names, so its retargeting finds them; extra chains move hair and cloth.
(name, head, tail, parent), left side is +X, A-pose"""
from ck import v3, unit, np

J = dict(
    pelvis=(0, .008, .955), spine_01=(0, .010, 1.030), spine_02=(0, .014, 1.135), spine_03=(0, .020, 1.245), neck_01=(0, .020, 1.405), head=(0, .012, 1.490), top=(0, .004, 1.700),
    clavicle=(.022, .006, 1.385), upperarm=(.158, .016, 1.372), lowerarm=(.338, .026, 1.168), hand=(.500, -.010, .994), hand_end=(.560, -.030, .920),
    thigh=(.088, .006, .925), calf=(.104, -.008, .490), foot=(.114, .022, .092), ball=(.122, -.105, .024), toe=(.126, -.175, .022),
)
J = {k: v3(*q) for k, q in J.items()}
HX = unit(J['hand_end'] - J['hand'])                                  # along the hand
PALM = unit(np.cross(HX, unit(np.cross(v3(-.62, -.10, -.55), HX))))   # roughly into the palm
PALM = unit(v3(-.74, -.10, -.66) - HX * np.dot(v3(-.74, -.10, -.66), HX))
ACR = unit(np.cross(PALM, HX))                                        # across the knuckles, towards the thumb
ACR = ACR if ACR[1] < 0 else -ACR
H0 = J['hand']


def hp(x, a, p):
    """a point of the left hand: x along it, a towards the thumb, p out of the palm (metres)"""
    return H0 + HX * x + ACR * a + PALM * p


# knuckle (x, a, p), lengths of the three bones, spread, curl of each joint in degrees
FINGERS = {
    'index': ((.0880, .0270, -.0030), (.0400, .0250, .0205), .10, (14, 20, 14), .0092),
    'middle': ((.0910, .0090, -.0050), (.0440, .0280, .0215), .02, (16, 22, 16), .0095),
    'ring': ((.0880, -.0090, -.0040), (.0410, .0260, .0210), -.06, (20, 24, 18), .0090),
    'pinky': ((.0810, -.0255, -.0010), (.0320, .0200, .0180), -.15, (24, 26, 18), .0080),
}


def finger(n):
    """joint positions of a finger of the left hand (4 points)"""
    (x, a, p), L, spread, curl, r = FINGERS[n]
    q = [hp(x, a, p)]
    ang = 0.
    side = unit(HX + ACR * spread)
    for l, c in zip(L, curl):
        ang += np.radians(c)
        q.append(q[-1] + (side * np.cos(ang) + PALM * np.sin(ang)) * l)
    return np.array(q)


def thumb():
    a = hp(.0200, .0240, .0100)
    b = hp(.0520, .0480, .0220)
    c = hp(.0800, .0590, .0310)
    d = hp(.1020, .0620, .0400)
    return np.array([a, b, c, d])


def bones():
    B = []

    def b(n, h, p, t=None):
        h = np.asarray(h, float)
        B.append((n, h, np.asarray(t, float) if t is not None else h + v3(0, .03, 0), p))
    b('root', (0, 0, 0), None, (0, .1, 0))
    b('pelvis', J['pelvis'], 'root', J['spine_01'])
    b('spine_01', J['spine_01'], 'pelvis', J['spine_02'])
    b('spine_02', J['spine_02'], 'spine_01', J['spine_03'])
    b('spine_03', J['spine_03'], 'spine_02', J['neck_01'])
    b('neck_01', J['neck_01'], 'spine_03', J['head'])
    import av_head as H
    b('head', J['head'], 'neck_01', H.fit(J['top']))
    for s, S in ((1, 'l'), (-1, 'r')):
        m = v3(s, 1, 1)
        b('eye_' + S, H.squash(H.EYE[None])[0] * m, 'head', H.squash(H.EYE[None])[0] * m + v3(0, -.03, 0))
        b('clavicle_' + S, J['clavicle'] * m, 'spine_03', J['upperarm'] * m)
        b('upperarm_' + S, J['upperarm'] * m, 'clavicle_' + S, J['lowerarm'] * m)
        b('lowerarm_' + S, J['lowerarm'] * m, 'upperarm_' + S, J['hand'] * m)
        b('hand_' + S, J['hand'] * m, 'lowerarm_' + S, J['hand_end'] * m)
        for f in list(FINGERS) + ['thumb']:
            q = (thumb() if f == 'thumb' else finger(f)) * m
            for i in range(3):
                b(f'{f}_0{i + 1}_{S}', q[i], 'hand_' + S if i == 0 else f'{f}_0{i}_{S}', q[i + 1])
        b('thigh_' + S, J['thigh'] * m, 'pelvis', J['calf'] * m)
        b('calf_' + S, J['calf'] * m, 'thigh_' + S, J['foot'] * m)
        b('foot_' + S, J['foot'] * m, 'calf_' + S, J['ball'] * m)
        b('ball_' + S, J['ball'] * m, 'foot_' + S, J['toe'] * m)
    # ---- hair: three strands of bones behind, one over each ear
    for n, x, y in (('bl', .055, .100), ('bc', 0, .118), ('br', -.055, .100)):
        b(f'hair_{n}1', H.fit((x * .9, y - .008, 1.600)), 'head', H.fit((x, y + .004, 1.500)))
        b(f'hair_{n}2', H.fit((x, y + .004, 1.500)), f'hair_{n}1', H.fit((x * 1.1, y + .020, 1.400)))
    for n, s in (('sl', 1), ('sr', -1)):
        b(f'hair_{n}1', H.fit((s * .092, -.010, 1.610)), 'head', H.fit((s * .108, -.010, 1.510)))
    # ---- cloth chains
    for n, q, par in CHAINS:
        for i in range(len(q) - 1):
            b(f'{n}_{i + 1:02d}', q[i], par if i == 0 else f'{n}_{i:02d}', q[i + 1])
    b('holster', (-.160, .020, .930), 'thigh_r', (-.170, .020, .800))
    b('hand_grip_r', hp(.070, .004, .032) * [-1, 1, 1], 'hand_r', (hp(.070, .004, .032) + ACR * .05) * [-1, 1, 1])
    return B


# coat tails, side panels, scarf tail, satchel
CHAINS = [
    ('tail_l', [(.060, .126, .985), (.070, .158, .800), (.080, .166, .620), (.088, .179, .440)], 'pelvis'),
    ('tail_r', [(-.060, .126, .985), (-.068, .156, .800), (-.076, .166, .640), (-.082, .178, .500)], 'pelvis'),
    ('tabard', [(.020, -.116, .985), (.024, -.124, .860), (.028, -.120, .720), (.030, -.126, .590)], 'pelvis'),
    ('scarf', [(-.050, .140, 1.425), (-.074, .182, 1.315), (-.086, .206, 1.180), (-.093, .224, 1.045), (-.098, .238, .900)], 'spine_03'),
]


def segs():
    """bone -> (head, tail) for skinning"""
    return {n: (h, t) for n, h, t, p in bones()}


SOCKETS = ['hand_grip_r', 'holster']
