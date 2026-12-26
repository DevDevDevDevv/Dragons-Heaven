"""place.py : where every engine part hangs. One table for the preview (see.py) and for the game (parts.json, written by parts.py).
at, way: metres in Blender's axes of the exported mesh, X ahead, Z up; in Unreal Y has the other sign."""
import os, json, numpy as np
ART = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
M = lambda n, i: {'_Armour': f'Mecha/Textures/{n}_A', '_Machinery': f'Mecha/Textures/{n}_B'}
V = lambda n: {'_Armour': f'Vehicles/Textures/{n}_A', '_Machinery': f'Vehicles/Textures/{n}_B'}


def mech(name, tex, hang, views):
    return dict(fbx=f'Mecha/Exports/SK_{name}_LOD1.fbx', json=f'Mecha/Exports/SK_{name}.json', tex=M(tex, 0), hang=hang, views=views)


# hang: bone, kind, scale, roll about the axis in degrees, [offset from the bone in metres, way of its own]
MACHINES = dict(
    Castellan=mech('Castellan', 'Mech07_Castellan', [('jet_L', 'Bell', 1., 0), ('jet_R', 'Bell', 1., 0)],
                   dict(far=((-1, 0, 6.2), (-13, 4, 7.5), 50), near=((-1.75, 0, 6.6), (-5.0, 1.3, 5.6), 60))),
    Theodolite=mech('Theodolite', 'Mech06_Theodolite', [('jet_1', 'Mantle', 1., 0), ('jet_2', 'Mantle', 1., 0), ('hull', 'Lift', 1., 0, (.45, 1., -1.55), (-.20, .06, -.98)), ('hull', 'Lift', 1., 0, (.45, -1., -1.55), (-.20, -.06, -.98))],
                    dict(far=((0, 0, 7), (-15, 5, 7), 50), near=((-.5, 0, 6.6), (-5., 1.5, 4.0), 40), belly=((-.5, 0, 6.6), (-2.5, .5, 1.5), 40), under=((-.6, 0, 6.6), (-.9, 0, .6), 24), back=((-1, 0, 6.2), (-6.5, -.6, 4.9), 50), side=((-.8, 0, 6.2), (-3.5, 5.5, 4.6), 50))),
    Carillon=mech('Carillon', 'Mech03_Carillon', [('jet_1', 'Hearth', 1., 0, (0, 0, -.29), (0, 0, -1)), ('jet_2', 'Hearth', 1., 0, (0, 0, -.29), (0, 0, -1)), ('jet_3', 'Tusk', 1., 0), ('jet_4', 'Tusk', .9, 0)],
                  dict(far=((0, 0, 5), (-14, 4, 6), 45), near=((-3.1, 2.55, 6.3), (-6.6, 4.6, 7.8), 60), foot=((0, 1.6, .7), (-5, 3.4, .5), 60), sole=((-.2, 2.05, .3), (-1.3, 2.7, -1.9), 45), low=((-.2, 2.05, .3), (-4.6, 3.0, .7), 85))),
    Tollkeeper=mech('Tollkeeper', 'Mech01_Tollkeeper', [(f'jet_{i}', 'Reed', s, 0) for i, s in ((1, 1.), (2, .88), (3, .77), (4, 1.), (5, .82))] + [('jet_6', 'Hearth', .8, 0, (.18, 0, -.86), (0, 0, -1)), ('jet_7', 'Hearth', .8, 0, (.18, 0, -.86), (0, 0, -1))],
                    dict(far=((0, 0, 5), (-14, 4, 6), 45), near=((-1.3, 0, 5.6), (-4.5, 1.2, 5.0), 60), sole=((-.1, 1.38, .3), (-1.3, 2., -1.9), 45), low=((-.1, 1.38, .3), (-4.6, 2.2, .7), 85))),
    Courser=mech('Courser', 'Mech04_Courser', [('jet_1', 'Pod', 1., 0), ('jet_2', 'Pod', .66, 0), ('jet_3', 'Pod', .66, 0), ('jet_4', 'Twin', 1., 0), ('jet_5', 'Twin', 1., 0)],
                 dict(far=((0, 0, 6), (-14, 4, 7), 45), near=((-1.5, 0, 6.6), (-6.5, 1.8, 7.2), 45))),
    Thresher=mech('Thresher', 'Mech05_Thresher', [(f'jet_{i}', 'Basket', 1., 0) for i in range(1, 6)],
                  dict(far=((0, 0, 6), (-14, 5, 8), 45), near=((-.75, 1.6, 8.6), (-4.2, 4.6, 9.8), 60))),
    Whimbrel=dict(fbx='Vehicles/Exports/SK_Whimbrel_LOD1.fbx', tex=V('Vehicle02_Whimbrel'), spots=[('pipe_L', 'Pipe', 1., 0, (-3.46, .533, .46), (-1, 0, 0)), ('pipe_R', 'Pipe', 1., 0, (-3.46, -.533, .46), (-1, 0, 0))],
                  views=dict(far=((-1, 0, .8), (-8, 2.4, 2.6), 50), near=((-3.3, .3, .6), (-5.0, 1.0, 1.05), 45))),
    Breakwater=dict(fbx='Vehicles/Exports/SK_Breakwater_LOD1.fbx', tex=V('Vehicle01_Breakwater'), spots=[('thrust_L', 'Tank', 1., 0, (-4.84, .60, 1.97), (-1, 0, 0)), ('thrust_R', 'Tank', 1., 0, (-4.84, -.60, 1.97), (-1, 0, 0))],
                    views=dict(far=((-2, 0, 1.6), (-13, 4, 4), 45), near=((-4.7, .1, 1.9), (-7.6, 1.3, 2.7), 45))),
    Airship=dict(fbx='Environment/Ship/Exports/SM_DH_S_aft.fbx', more=['Environment/Ship/Exports/SM_DH_S_port.fbx', 'Environment/Ship/Exports/SM_DH_S_starboard.fbx'], tex={}, spots=[(f'rudder_{i}', 'Rudder', q, 0, (-143.2, y, z), (-1, 0, 0)) for i, (y, z, q) in enumerate(((0, 35, 4.6), (-7, 31, 3.6), (7, 31, 3.6)))]
                 + [(f'pipe_{s}{i}', 'Ship', q, 0, (x, s * y, z), (-1, 0, 0)) for s in (1, -1) for i, (y, z, q, x) in enumerate(((50, 24, 6.4, -146), (64, 20, 5.6, -134), (76, 26, 6.6, -150), (56, 37, 6.8, -152), (70, 40, 6.2, -142), (82, 38, 4.4, -122), (47, 48, 4.6, -128), (62, 51, 5.0, -138)))],
                 views=dict(far=((-140, 20, 33), (-260, 60, 45), 50), near=((-140, 0, 33), (-172, 12, 38), 45), pipes=((-140, 66, 34), (-215, 96, 52), 50))),
)


def nozzles(who):
    q = MACHINES[who]
    if 'spots' in q:
        return [dict(bone=b, kind=k, scale=s, roll=r, at=list(map(float, at)), way=list(map(float, way)), beside=[0, 0, 0]) for b, k, s, r, at, way in q['spots']]
    J = json.load(open(os.path.join(ART, *q['json'].split('/'))))['bones']
    out = []
    for h in q['hang']:
        flip = np.array([1., -1., 1.])
        at, to = (np.array(J[h[0]][k], float) * flip * .01 for k in ('at', 'to'))
        way = to - at
        if len(h) > 4:
            at, way = at + np.array(h[4]), np.array(h[5], float)
        way = way / np.linalg.norm(way)
        out.append(dict(bone=h[0], kind=h[1], scale=h[2], roll=h[3], at=at.tolist(), way=way.tolist(), beside=list(h[4]) if len(h) > 4 else [0, 0, 0]))
    return out


def matrix(n):
    """X = the way it blows, Z as near to up as that allows, then rolled"""
    x = np.array(n['way'])
    up = np.array([0, 0, 1.]) if abs(x[2]) < .95 else np.array([1., 0, 0])
    y = np.cross(up, x); y /= np.linalg.norm(y)
    z = np.cross(x, y)
    a = np.radians(n['roll'])
    y, z = y * np.cos(a) + z * np.sin(a), z * np.cos(a) - y * np.sin(a)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x * n['scale'], y * n['scale'], z * n['scale'], n['at']
    return m
