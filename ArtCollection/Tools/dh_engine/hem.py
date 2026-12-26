"""hem.py -- <machine> <jet>: the skirt round a foot. For heights about the jet, every 30 degrees: how far out the outermost metal of the shin stands, and how low the skirt comes there. Metres."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.dirname(HERE); sys.path[:0] = [W, HERE]
import bpy, numpy as np
import place
for who, jet in (('Carillon', 'jet_1'), ('Tollkeeper', 'jet_6')):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(place.ART, *place.MACHINES[who]['fbx'].split('/')))
    me = next(o for o in bpy.data.objects if o.type == 'MESH')
    V = np.array([me.matrix_world @ v.co for v in me.data.vertices])
    if np.ptp(V[:, 2]) > 50:
        V *= .01
    gi = {g.name: g.index for g in me.vertex_groups}
    n = next(q for q in place.nozzles(who) if q['bone'] == jet)
    at = np.array(n['at'])
    print(who, 'jet at', at.round(2), 'way', np.round(n['way'], 2), 'ground', V[:, 2].min().round(2))
    on = {k: np.array([any(g.group == i and g.weight > .5 for g in v.groups) for v in me.data.vertices]) for k, i in gi.items() if k in ('shin_L', 'foot_L', 'ankle_L')}
    for k, m in on.items():
        Q = V[m] - at
        r, a = np.hypot(Q[:, 0], Q[:, 1]), np.degrees(np.arctan2(Q[:, 1], Q[:, 0])) % 360
        near = (Q[:, 2] < 1.0)
        row = []
        for d in range(0, 360, 30):
            s = near & (np.abs((a - d + 180) % 360 - 180) < 15) & (r > .3)
            if s.any():
                low = Q[s, 2].min(); rim = r[s][Q[s, 2] < low + .12]
                row.append(f'{d}: low {low:.2f} r {rim.min():.2f}-{rim.max():.2f}')
            else:
                row.append(f'{d}: -')
        print(' ', k, m.sum(), ' | '.join(row))
