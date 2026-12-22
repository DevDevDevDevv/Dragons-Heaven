"""mx_check.py -- "<prefix>[,prefix...] [step]" : plays the entry and the exit of a finished .blend and compares it with the script it was made from.

Reports how far any moving part of the machine strays from where the script puts it, how far the seated pilot strays from the seat, and
any part that dips under the ground. Nothing is changed or saved."""
import sys, os, importlib
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, numpy as np
import mechpose as mp, mx_anim as ma
from mx_pilot import Exit, FPS
a = sys.argv[sys.argv.index('--') + 1:]
step = int(a[1]) if len(a) > 1 else 6
for pre in a[0].split(','):
    C, RG, MD = (importlib.import_module(pre + s) for s in ('_common', '_rig', '_model'))
    bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.dirname(W), 'Mecha', 'Blender', MD.NAME + '.blend'))
    sc = bpy.context.scene
    rig, prig = bpy.data.objects[MD.SHORT + '_Rig'], bpy.data.objects[MD.SHORT + '_Pilot_Rig']
    S = ma.script(RG, C)
    E = Exit(S, S.foot_of_ladder, RG.AWAY)
    B = RG.bones()
    kids = {n: [] for n, *_ in B}
    n1 = int(np.ceil(S.length() * FPS / 2)) * 2
    rest = {pb.name: np.array(pb.bone.matrix_local.inverted()) for pb in rig.pose.bones}
    tail = {n: np.asarray(t, float) for n, h, t, p in B}
    print('CHECK', MD.NAME, 'moving bones:', list(S.mech))
    for what, start, T_ in (('entry', 1, S.length()), ('exit', 1 + n1 + 45, E.length())):
        worst, sunk, off = {}, {}, (0, 0)
        for f in range(0, int(T_ * FPS), step):
            t = f / FPS
            ts = t if what == 'entry' else S.length() - t
            sc.frame_set(start + f)
            M = mp.world(B, {b: tuple(S._bone(b, ts)) for b in S.mech})
            for b in S.mech:
                G = np.array(rig.pose.bones[b].matrix) @ rest[b]
                d = max(np.linalg.norm(mp.xf(G, p) - mp.xf(M[b], p)) for p in (tail[b], tail[b] + [.5, .5, .5], tail[b] - [.5, .5, .5]))
                if d > worst.get(b, (0, 0))[0]:
                    worst[b] = (d, t)
            for o in sc.objects:
                if o.type == 'MESH' and '_Pilot' not in o.name and o.parent == rig and not o.hide_render:
                    z = min((o.matrix_world @ ma.Vector(c)).z for c in o.bound_box)
                    if z < -.05:                                  # the corners of the box are not the part itself
                        ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
                        me = ev.to_mesh()
                        P_ = np.empty(len(me.vertices) * 3)
                        me.vertices.foreach_get('co', P_)
                        mw = np.array(ev.matrix_world)
                        z = float((P_.reshape(-1, 3) @ mw[2, :3] + mw[2, 3]).min())
                        ev.to_mesh_clear()
                    if z < -.05 and z < sunk.get(o.name, (0, 0))[0]:
                        sunk[o.name] = (z, t)
            hip = prig.matrix_world @ prig.pose.bones['pelvis'].head if 'pelvis' in prig.pose.bones else None
            if hip is not None:
                P = (S if what == 'entry' else E)
                M2, _ = S.carry(ts) if S.t_on is not None and ts > S.t_on + .01 else (np.eye(4), 0)
                d = np.linalg.norm(np.array(hip) - mp.xf(M2, S.hip(ts))) if ts > (S.t_on or 1e9) else 0
                off = max(off, (d, t))
        bad = {b: (round(d, 2), round(t, 1)) for b, (d, t) in worst.items() if d > .03}
        print('CHECK  ', what, 'worst part %.3f m' % max(d for d, t in worst.values()), '| off by more than 3 cm:', bad or 'none', '| pilot from the seat %.2f m at %.1f s' % off,
              '| under the ground:', {k: (round(z, 2), round(t, 1)) for k, (z, t) in sunk.items()} or 'none', flush=True)
