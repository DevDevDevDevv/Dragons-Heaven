"""Avocet: opening things. Drawn like av_sneak.py, in the same frame: she faces -Y, metres, z up.
  Sneak_Open     a strong box on the floor, its middle BOX metres ahead (dh_ship/chests.py). She goes down on one knee, both thumbs on the hasp, throws the
                 lid open, looks in, takes with both hands, one after the other, puts it into the bag at her hip, and gets up. The marks of it stand in MARKS:
                 the game turns the lid by them and may stay at 'look' and 'take' as long as it likes.
  Sneak_Search   the same standing, at a desk, a shelf or a locker: a drawer pulled out at hand height
   av_open.py -- look <out.png> <clip> [views az,el;az,el] [shares t,t,t]
   av_open.py -- bake Sneak_Open,Sneak_Search                 (av_loco.py does it)"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import av_anim as A
from av_anim import X, Y, Z, J, Pose, wave, TAU
from av_rest import hand, side
from av_sneak import tails
from ck import v3, sm

PEL = J['pelvis']
BOX = .82
L, WALL, UP = .6, .434, .238                                                 # chests.py
HINGE = v3(0, -BOX - L / 2, .4445)
T = 5.0
MARKS = dict(hasp=.100, lift=.150, open=.270, look=.360, take=.600, up=.820)   # shares of the clip
WIDE = 104.                                                                  # how far the lid goes back, degrees


def lid(t):
    """how far it stands open at this share of the clip: DHChest.cpp has the same"""
    k = np.clip((t - MARKS['lift']) / (MARKS['open'] - MARKS['lift']), 0, 1)
    a = WIDE * (k * k * (2.2 - 1.2 * k))
    q = np.clip((t - MARKS['open']) / .07, 0, 1)
    return a - 7 * np.sin(np.pi * q) * (1 - q)


def edge(a, x):
    """the front edge of the lid at this angle, where a hand takes hold of it"""
    c, s = np.cos(np.radians(a)), np.sin(np.radians(a))
    y, z = L + .02, .03
    return HINGE + v3(x, y * c - z * s, y * s + z * c)


def stand(t=0.):
    p = Pose()
    p.off['pelvis'] = v3(0, .02, -.015)
    p.turn('pelvis', X(3)), p.turn('spine_01', X(2)), p.turn('spine_02', X(2)), p.turn('spine_03', X(1))
    p.turn('neck_01', X(6)), p.turn('head', X(12))
    p.foot('l', -.055, yaw=9, x=.012)
    p.foot('r', .085, yaw=11, x=-.012)
    hand(p, 'l', v3(.265, -.020, .885), (-.10, -.25, -.95), (-.95, .05, .1), (.75, .75, -.2), 22, 14)
    hand(p, 'r', v3(-.265, .005, .885), (.10, -.25, -.95), (.95, .05, .1), (-.75, .75, -.2), 22, 14)
    tails(p, 0, 0, 0)
    return p


def kneel(lean=0., low=0., turn=0., br=0., nod=0.):
    """on her right knee before it; lean: how far she reaches in"""
    p = Pose()
    p.off['pelvis'] = v3(.010 - .010 * lean, .185 - .050 * lean, .475 + .002 * br - .012 * lean + low) - PEL
    p.turn('pelvis', X(16 + 12 * lean) @ Z(-5 + turn * .3))
    p.turn('spine_01', X(9 + 9 * lean) @ Z(turn * .25)), p.turn('spine_02', X(9 + 9 * lean + .5 * br) @ Z(2 + turn * .35)), p.turn('spine_03', X(5 + 6 * lean + .8 * br) @ Z(2 + turn * .4))
    p.turn('neck_01', X(2 - 8 * lean + nod * .4) @ Z(-turn * .3)), p.turn('head', X(8 - 6 * lean + nod) @ Z(-turn * .5) @ Y(3))
    p.foot('l', -.205, yaw=10, x=.035)
    p.foot('r', .375, 0, 60, yaw=4, x=-.012)
    tails(p, -30, 0, -40)
    return p


def rest(p, S, br=0.):
    """a hand on the edge of the box"""
    s, m = side(S)
    hand(p, S, v3(.285 * s, -BOX + L / 2 + .075, WALL + .055 + .001 * br), (-.10 * s, -.90, -.35), (.05 * s, .15, -1), (.90 * s, .45, -.15), 34, 22)


def at_hasp(t):
    p = kneel(.42)
    j = np.sin(TAU * 3 * sm(MARKS['hasp'] - .015, MARKS['lift'], t)) * .006          # it sticks a little
    for S in 'lr':
        s, m = side(S)
        hand(p, S, edge(0, .055 * s) + v3(0, .080, .010 + j), (-.22 * s, -.95, -.10), (-.70 * s, .10, -.60), (.90 * s, .30, -.35), 44, 46)
    return p


def lifting(t):
    a = lid(t)
    k = min(a / 58., 1.)
    p = kneel(.42 + .34 * k, .085 * np.sin(np.pi * .5 * k), 0., 0., -10 * k)
    for S in 'lr':
        s, m = side(S)
        q = min(a, 58.)
        wide = .055 + .110 * sm(0, 30, a)                                    # the hands slide outwards under the edge and push
        at = edge(q, wide * s) + v3(0, .070 - .040 * k, -.040 * k)
        hand(p, S, at, (-.18 * s, -.80 + .25 * k, -.10 + .75 * k), (-.45 * s * (1 - k), -.55 * k, .30 + .55 * (1 - k)), (.90 * s, .25, -.45), 40 - 18 * k, 34)
    return p


def looking(u):
    """u: seconds of it; hands on the edge, her eyes go over what lies there"""
    br = np.cos(TAU * u / 2.6)
    w = np.sin(TAU * u / 3.4)
    p = kneel(.14, .014, 6 * w, br, 9)
    rest(p, 'l', br), rest(p, 'r', br)
    return p


def taking(u):
    """u 0..1: the right hand goes in, takes, and brings it to the bag at her left hip; the left hand holds the box and then the flap of the bag"""
    into, out = sm(.0, .30, u), sm(.36, .72, u)
    r = into * (1 - out)
    p = kneel(.40 + .50 * r - .22 * out * (1 - sm(.86, 1, u)), .010, 10 * r - 16 * out * (1 - sm(.84, 1, u)), 0., 8 * r + 6 * out * (1 - sm(.84, 1, u)))
    rest(p, 'l')
    a, d, pa = v3(-.285, -BOX + L / 2 + .075, WALL + .055), v3(.10, -.90, -.35), v3(-.05, .15, -1)
    b, e, pb = v3(-.030, -BOX + .115, .400), v3(.25, -.80, -.55), v3(.10, .20, -1)
    c, f, pc = v3(.130, -.175, .640), v3(.88, .05, -.45), v3(.30, .75, -.55)
    back = sm(.80, 1., u)
    M = lambda x, y, z: x * (1 - into) + y * into * (1 - out) + z * out * (1 - back) + x * back * out
    way = M(a, b, c) + v3(0, .02, .10) * np.sin(np.pi * np.clip((u - .32) / .42, 0, 1)) + v3(0, 0, .07) * np.sin(np.pi * np.clip(u / .30, 0, 1))
    hand(p, 'r', way, M(d, e, f), M(pa, pb, pc), (-.90, .40, -.25), 30 - 14 * sm(.05, .24, u) + 38 * sm(.28, .38, u) * (1 - sm(.70, .80, u)), 20)
    return p


def open_(t):
    m = MARKS
    s = t * T
    if t < m['hasp']:
        k = sm(0, m['hasp'], t)
        q = stand().mix(at_hasp(m['hasp']), k)
        return q
    if t < m['lift']:
        return at_hasp(t)
    if t < m['open'] + .02:
        return lifting(t)
    if t < m['take']:
        p = lifting(m['open'] + .02)
        return p.mix(looking(s - m['look'] * T), sm(m['open'] + .02, m['look'] + .02, t))
    if t < m['up']:
        u = (t - m['take']) / (m['up'] - m['take'])
        p = looking((m['take'] - m['look']) * T)
        return p.mix(taking(u), sm(0, .10, u))
    return taking(1.).mix(stand(), sm(m['up'], .985, t))


# ---------------------------------------------------------------- standing
def lean(t, k=0., turn=0., nod=0.):
    p = stand()
    p.off['pelvis'] = np.asarray(p.off['pelvis'], float) + v3(0, .035 * k, -.030 * k)
    p.turn('pelvis', X(7 * k)), p.turn('spine_01', X(5 * k)), p.turn('spine_02', X(6 * k) @ Z(turn * .5)), p.turn('spine_03', X(5 * k) @ Z(turn * .5))
    p.turn('head', X(nod) @ Z(-turn * .6))
    p.foot('l', -.055, yaw=9, x=.012), p.foot('r', .085, yaw=11, x=-.012)
    return p


def drawer(t):
    """how far it is pulled out, 0 to 1"""
    return sm(MARKS['lift'], MARKS['open'], t) * (1 - sm(MARKS['up'], MARKS['up'] + .08, t))


def search_at(t):
    m = MARKS
    reach = sm(0, m['hasp'], t) * (1 - sm(m['up'] + .06, .97, t))
    d = drawer(t)
    look = sm(m['open'], m['look'], t) * (1 - sm(m['up'], m['up'] + .1, t))
    u = np.clip((t - m['take']) / (m['up'] - m['take']), 0, 1)
    into, out, back = sm(0, .30, u), sm(.36, .72, u), sm(.80, 1., u)
    rummage = look * (1 - sm(m['take'] - .02, m['take'], t))
    w = np.sin(TAU * t * T / 1.1)
    p = lean(t, .55 * reach + .45 * look, 6 * w * rummage, 10 * reach + 8 * look)
    if reach < .02:
        return p
    edge_ = v3(0, -.555 + .150 * d, .930)
    q = Pose().mix(p, 1.)
    hand(q, 'l', edge_ + v3(.115, .060, .012), (-.15, -.95, -.10), (-.10, .10, -1), (.90, .35, -.30), 46, 30)
    a, b, c = edge_ + v3(-.115, .060, .012), v3(-.060 + .045 * w * rummage, -.560 + .025 * np.cos(TAU * t * T / .9) * rummage, .955), v3(.140, -.165, .985)
    go = sm(m['open'], m['look'] - .02, t) * (1 - sm(m['up'], m['up'] + .05, t))
    at = a * (1 - go) + (b * (1 - out) + c * out * (1 - back) + b * back * out) * go + v3(0, .03, .07) * np.sin(np.pi * np.clip((u - .32) / .42, 0, 1))
    k = out * (1 - back)
    hand(q, 'r', at, v3(.15, -.95, -.20) * (1 - k) + v3(.88, .05, -.45) * k, v3(.10, .10, -1) * (1 - k) + v3(.30, .75, -.55) * k, (-.90, .35, -.30), 46 - 22 * go + 18 * k, 26)
    return p.mix(q, reach)


A.CLIPS.update(Sneak_Open=(open_, T, 0), Sneak_Search=(search_at, T, 0))


def stage(clip, t=0.):
    """the ground and what she opens; returns what has to be moved with the clip"""
    import bpy
    from mathutils import Matrix

    def cube(c, s):
        bpy.ops.mesh.primitive_cube_add(size=1, location=c)
        bpy.context.object.scale = s
        return bpy.context.object
    cube((0, -.4, -.01), (1.7, 3., .02))
    if clip == 'Sneak_Open':
        for s in (-1, 1):
            cube((0, -BOX + s * (L / 2 - .016), WALL / 2), (1., .032, WALL)), cube((s * .484, -BOX, WALL / 2), (.032, L, WALL))
        cube((0, -BOX, .275), (.98, .58, .02))
        o = cube((0, 0, 0), (1., L, .03))
        def move(t):
            a = np.radians(lid(t))
            o.matrix_world = Matrix.Translation(HINGE.tolist()) @ Matrix.Rotation(a, 4, 'X') @ Matrix.Translation((0, L / 2, .01)) @ Matrix.Diagonal((1., L, .03, 1.))
        return move
    cube((0, -.86, .45), (1.3, .60, .9)), cube((0, -.86, 1.0), (1.3, .60, .08))
    o = cube((0, 0, 0), (.42, .5, .07))
    def pull(t):
        o.matrix_world = Matrix.Translation((0, -.80 + .150 * drawer(t), .925)) @ Matrix.Diagonal((.42, .5, .07, 1.))
    return pull


def look(path, clip, views='90,3;-35,14', shares=''):
    import os
    import bpy
    import mkblend as mb
    import tk_look as tl
    W = os.path.dirname(os.path.abspath(__file__))
    bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.dirname(W), 'Characters', 'Blender', 'Character01_Avocet.blend'))
    rig = bpy.data.objects['Avocet_Rig']
    rig.animation_data_clear()
    mb.workbench(cavity=True)
    bpy.context.scene.display.shading.color_type = 'TEXTURE'
    move = stage(clip)
    f = A.CLIPS[clip][0]
    ts = [float(q) for q in shares.split(',')] if shares else [0, .06, .11, .17, .21, .25, .32, .45, .64, .69, .76, .82, .92]
    rows = []
    for v in views.split(';'):
        az, el = map(float, v.split(','))
        row = []
        for t in ts:
            A.apply(rig, A.drape(f(t)))
            move(t)
            bpy.context.view_layer.update()
            tl.camera(az, el, (0, -.30, .78), 1.95)
            tl.shot(path + '.t.png', 420, 500)
            row.append(mb.read_img(path + '.t.png'))
        n = 7
        while len(row) % n:
            row.append(row[-1] * 0 + 1)
        rows += [np.concatenate(row[i:i + n], 1) for i in range(0, len(row), n)]
    os.remove(path + '.t.png')
    mb.write_img(path, np.concatenate(rows[::-1], 0))


if __name__ == '__main__':
    import os
    import runpy
    import sys
    sys.modules['av_open'] = sys.modules['__main__']
    a = sys.argv[sys.argv.index('--') + 1:]
    look(*a[1:]) if a[0] == 'look' else runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'av_loco.py'), run_name='__main__')
