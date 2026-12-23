"""Avocet: behind cover. Drawn like av_rest.py, in the same frame: she faces -Y, which in the game is along the wall, the way she is moving.
The wall is a flat face SIDE metres to one side of her: at her left (_L) when she goes to the right along it, at her right (_R) the other way.
  Cover_Low_*    down on one knee, shoulder to the wall; drawn for a wall 1.05 m high. The game lowers or lifts the hips for others.
  Cover_LowGo_*  the same height on the move, bent double
  Cover_High_*   standing, her back to the wall, looking along it
  Cover_HighGo_* sidling along it
  Cover_LowPeek_* up behind the edge, hands on it, looking over; Cover_HighPeek_* bent out round the end of it, which is just ahead
  Cover_Gun      a gun held up beside her shoulder: only the right arm of this is used, over any of the others"""
import numpy as np
import av_anim as A
from av_anim import X, Y, Z, J, Pose, wave, rot, TAU, _gait
from av_rest import hand, leg, side
from ck import v3, unit, sm

SIDE = .36                      # metres from the middle of her to the wall: the game keeps her there (UDHCoverComponent::Off)
PEL = J['pelvis']
EDGE = 1.05                     # and how high the low one is that these were drawn for
GO = (1.30, .74)                # crouched: metres per second, seconds per cycle
SLIP = (1.25, .84)              # standing


def low(t, w):
    """w: 1 with the wall at her left, -1 at her right. She sits on the heel of the near foot, folded over the raised knee"""
    p = Pose()
    br, sway = wave(t, 2), np.sin(TAU * t)
    near, far = ('l', 'r') if w > 0 else ('r', 'l')
    s = w
    p.off['pelvis'] = v3(w * .040 + .003 * sway, .150, .345 + .002 * br) - PEL
    p.turn('pelvis', X(36) @ Z(-w * 12) @ Y(w * 2))
    p.turn('spine_01', X(12) @ Y(w * 3)), p.turn('spine_02', X(13 + .5 * br) @ Y(w * 2)), p.turn('spine_03', X(8 + .9 * br) @ Z(w * 4))
    p.turn('neck_01', X(-20 - .4 * br)), p.turn('head', X(-27 - .4 * br) @ Z(w * (4 + 6 * sway)))
    p.foot(far, -.215, yaw=14, x=.035)
    p.foot(near, .285, 0, 58, yaw=2, x=-.030)
    # the near hand is on the wall, the other arm lies on the raised knee
    hand(p, near, v3(s * (SIDE - .035), -.330, .560 + .002 * br), (.05 * s, -.50, .86), (s, .05, .08), (-.10 * s, .55, -.85), 10, 6)
    hand(p, far, v3(-s * .100, -.420, .470 + .003 * br), (.42 * s, -.86, -.30), (.10 * s, -.10, -1), (-.90 * s, .10, -.35), 24, 12)
    for S in 'lr':
        p.turn('tail_' + S + '_01', X(-22))
    p.turn('tabard_01', X(-56)), p.turn('tabard_02', X(10)), p.turn('tabard_03', X(26))
    return p


def low_go(t, w):
    """bent double and quick, the near shoulder close to the wall"""
    p = Pose()
    V, T = GO
    duty = .60
    st = V * T * duty
    c, d = (lambda s: wave(t, 1, s)), (lambda s: wave(t, 2, s * 2))
    p.off['pelvis'] = v3(w * .035 + .018 * c(.30), .190, .520 + .014 * d(.315)) - PEL
    p.turn('pelvis', X(46 + 1.2 * d(.05)) @ Z(-7 * c(.02) - w * 4) @ Y(-3.5 * c(.24)))
    p.turn('spine_01', X(12) @ Z(4 * c(.035)) @ Y(2 * c(.25))), p.turn('spine_02', X(13 + 1. * d(.10)) @ Z(4 * c(.055)) @ Y(1.5 * c(.27)))
    p.turn('spine_03', X(8 + 1.4 * d(.14)) @ Z(4 * c(.075)))
    p.turn('neck_01', X(-24 - .8 * d(.18)) @ Z(-2.5 * c(.06))), p.turn('head', X(-34 - 1.2 * d(.22)) @ Z(-2.5 * c(.07)))
    for S, q in (('l', t % 1), ('r', (t + .5) % 1)):
        y, z, a = _gait(q, T, duty, -.330, -.330 + st, 12, 34, .085, 50)
        p.foot(S, y, z, a, yaw=2, x=-.020)
    for S, h in (('l', 0.), ('r', .5)):
        s, m = side(S)
        k = wave(t, 1, .05 + h)                                     # the arms are held in, and only go along with the steps
        hand(p, S, v3(.185 * s, -.400 - .075 * k, .560 + .030 * k), (-.10 * s, -.92, -.20), (-.95 * s, .05, -.30), (.75 * s, .75, -.35), 40, 26)
    for S in 'lr':
        p.turn('tail_' + S + '_01', X(-30))
    p.turn('tabard_01', X(-44))
    return p


def low_peek(t, w):
    """up on both feet, bent, both hands on the edge and only her eyes over it: turned from the way along the wall towards it"""
    p = Pose()
    br, sway = wave(t, 2), np.sin(TAU * t)
    near, far = ('l', 'r') if w > 0 else ('r', 'l')
    s = w
    p.off['pelvis'] = v3(-w * .070 + .003 * sway, .060, .560 + .003 * br) - PEL
    p.turn('pelvis', Z(w * 42) @ X(24))
    p.turn('spine_01', X(8) @ Z(w * 6)), p.turn('spine_02', X(8 + .5 * br) @ Z(w * 7)), p.turn('spine_03', X(4 + .8 * br) @ Z(w * 7))
    p.turn('neck_01', X(-16 - .4 * br) @ Z(w * 6)), p.turn('head', X(-20 - .5 * br) @ Z(w * (8 + 7 * sway)))
    p.foot(far, -.180, yaw=-s * 0 + 10, x=.045)
    p.foot(near, .260, 0, 40, yaw=-18, x=-.020)
    hand(p, near, v3(s * (SIDE + .015), .040, EDGE + .030), (.92 * s, -.36, -.12), (.05 * s, 0, -1), (-.20 * s, .85, -.50), 34, 10)
    hand(p, far, v3(s * (SIDE + .010), -.330, EDGE + .030), (.95 * s, -.28, -.12), (.05 * s, 0, -1), (-.55 * s, -.30, -.80), 34, 10)
    for S in 'lr':
        p.turn('tail_' + S + '_01', X(-10))
    p.turn('tabard_01', X(-34)), p.turn('tabard_02', X(8)), p.turn('tabard_03', X(14))
    return p

def back(p, w, turn, br, off):
    """her back to the wall: the trunk turned away from it by `turn` degrees in all, the head looking along it"""
    p.turn('pelvis', Z(-w * turn * .72) @ X(-3))
    p.turn('spine_01', Z(-w * turn * .10) @ X(-1)), p.turn('spine_02', Z(-w * turn * .10) @ X(2 + .5 * br)), p.turn('spine_03', Z(-w * turn * .08) @ X(3 + .8 * br))
    p.turn('neck_01', Z(w * turn * .34) @ X(1 - .4 * br)), p.turn('head', Z(w * turn * .50) @ X(1 - .4 * br))


def high(t, w):
    p = Pose()
    br, sway = wave(t, 2), np.sin(TAU * t)
    p.off['pelvis'] = v3(w * (SIDE - .185) + .002 * sway, .020, .912 + .002 * br) - PEL
    back(p, w, 74, br, 0.)
    p.turn('head', Z(w * 4 * sway))
    # one foot towards where she is going, the other close under her, both turned out from the wall
    for S, y, yaw, lift, pitch in ((('l' if w > 0 else 'r'), -.170, 38, 0, 0), (('r' if w > 0 else 'l'), .150, 82, 0, 0)):
        s, m = side(S)
        x = w * (SIDE - .235)
        p.foot(S, y, lift, pitch, yaw=-w * yaw * s, x=(x - .115 * s) * s)
    for S in 'lr':
        s, m = side(S)
        ahead = -1 if (S == 'l') == (w > 0) else 1                  # the hand ahead of her and the one behind, palms on the wall
        p.turn('clavicle_' + S, X(3))
        hand(p, S, v3(w * (SIDE - .045), ahead * .265 + .01, .880 + .002 * br), (-w * .10, ahead * .34, -.93), (w, 0, -.06), (-w * .70, ahead * .75, -.10), 10, 6)
    for S in 'lr':
        p.turn('tail_' + S + '_01', X(-6))
    return p


def high_go(t, w):
    p = Pose()
    V, T = SLIP
    duty = .62
    st = V * T * duty
    c, d = (lambda s: wave(t, 1, s)), (lambda s: wave(t, 2, s * 2))
    p.off['pelvis'] = v3(w * (SIDE - .235) + .012 * c(.30), -.010, .872 + .016 * d(.315)) - PEL
    back(p, w, 46, 0., 0.)
    p.turn('pelvis', Z(-6 * c(.02)) @ Y(-3 * c(.24)) @ X(5))
    p.turn('spine_02', Z(4 * c(.05))), p.turn('spine_03', Z(4 * c(.07)))
    for S, q in (('l', t % 1), ('r', (t + .5) % 1)):
        s, m = side(S)
        y, z, a = _gait(q, T, duty, -.330, -.330 + st, 14, 32, .070, 46)
        x = w * (SIDE - .260) + s * .055
        p.foot(S, y, z, a, yaw=-w * 20 * s, x=(x - .115 * s) * s)
    near, far = ('l', 'r') if w > 0 else ('r', 'l')
    s, m = side(near)
    hand(p, near, v3(w * (SIDE - .050), -.250 + .035 * c(.05), 1.000), (-w * .05, -.55, -.80), (w, 0, -.06), (-w * .40, .70, -.60), 12, 8)
    s, m = side(far)
    hand(p, far, v3(-w * .130, -.215 - .045 * c(.05), .930), (w * .20, -.80, -.45), (w * .75, .20, -.55), (-w * .85, .45, -.40), 32, 18)
    return p


def high_peek(t, w):
    """at the end of the wall, which is just ahead: she bends out past it from the hips and looks round it, one hand holding on to the edge"""
    p = Pose()
    br, sway = wave(t, 2), np.sin(TAU * t)
    near, far = ('l', 'r') if w > 0 else ('r', 'l')
    s = w
    p.off['pelvis'] = v3(w * .070, -.030 + .003 * sway, .880 + .002 * br) - PEL
    p.turn('pelvis', X(15) @ Z(w * 6))
    p.turn('spine_01', X(11) @ Z(w * 5)), p.turn('spine_02', X(11 + .5 * br) @ Z(w * 7)), p.turn('spine_03', X(7 + .8 * br) @ Z(w * 9))
    p.turn('neck_01', X(-15 - .4 * br) @ Z(w * 16)), p.turn('head', X(-20 - .4 * br) @ Z(w * (30 + 6 * sway)))
    p.foot(near, -.200, yaw=-4, x=-.020)
    p.foot(far, .290, 0, 26, yaw=20, x=.020)
    hand(p, near, v3(s * (SIDE - .030), -.300, 1.130 + .002 * br), (.10 * s, -.80, .60), (s, .05, .05), (-.30 * s, .65, -.70), 26, 10)
    hand(p, far, v3(-s * .150, -.270, .800 + .002 * br), (.30 * s, -.80, -.50), (.70 * s, .20, -.60), (-.85 * s, .45, -.30), 34, 18)
    for S in 'lr':
        p.turn('tail_' + S + '_01', X(4))
    p.turn('tabard_01', X(-16))
    return p


def gun(t):
    """the gun up beside her shoulder, muzzle at the sky, the finger along the frame"""
    import av_fight as F
    k = F.pk(F.GUARD, ('u', -.150, -.175, -.060), (-.04, -.24, .97), up=(0, .97, .24), pr=(-.72, .30, -.62), ar=(0, .7), tf=1)
    return F.pose(k)


for n, f, T in (('Low', low, 4.2), ('LowPeek', low_peek, 4.4), ('HighPeek', high_peek, 4.4), ('LowGo', low_go, GO[1]), ('High', high, 4.6), ('HighGo', high_go, SLIP[1])):
    for S, w in (('L', 1), ('R', -1)):
        A.CLIPS['Cover_%s_%s' % (n, S)] = ((lambda f, w: lambda t: f(t, w))(f, w), T, 1)
A.CLIPS['Cover_Gun'] = (gun, 1., 1)


def stage(clip):
    """the wall, for pictures"""
    import bpy
    w = 1 if clip.endswith('_L') else -1
    h = 1.05 if 'Low' in clip else 2.4
    if clip == 'Cover_Gun':
        return
    for c, s in (((w * (SIDE + .15), 0, h / 2), (.30, 2.6, h)), ((0, 0, -.01), (1.7, 2.6, .02))):
        bpy.ops.mesh.primitive_cube_add(size=1, location=c)
        bpy.context.object.scale = s
