"""mx_anim.py : puts the pilot next to a finished machine and writes the entry and exit actions, for the machine and for the pilot.
Each action can be used alone; together they lie on the timeline as NLA strips, with markers for every stage."""
import os
import bpy
import numpy as np
from mathutils import Matrix, Vector, Euler
import mechpose as mp
import av_anim as A
from mx_pilot import Script, Exit, FPS
from kit import xf
W = os.path.dirname(os.path.abspath(__file__))
PILOT = os.path.join(os.path.dirname(W), 'Characters', 'Blender', 'Character01_Avocet.blend')


def bring_pilot(coll, name, lod=0):
    """a copy of the pilot; her own file is only read"""
    with bpy.data.libraries.load(PILOT, link=False) as (a, b):
        b.objects = ['Avocet_Rig', f'SK_Avocet_LOD{lod}']
    rig, me = b.objects
    for o in (rig, me):
        coll.objects.link(o)
    if rig.animation_data:
        rig.animation_data_clear()
    for a in [a for a in bpy.data.actions if a.name.startswith('A_Avocet')]:
        bpy.data.actions.remove(a)
    rig.name, me.name = name + '_Pilot_Rig', name + '_Pilot'
    rig.location = (0, 0, 0)
    rig.data.display_type = 'STICK'
    if me.data.shape_keys:
        me.data.shape_keys.name = name + '_Pilot_Face'
    return rig, me


def is_plain(pb):
    return np.allclose(np.array(pb.bone.matrix_local.to_3x3()), np.eye(3), atol=1e-4)


def set_pose(pb, q):
    """a mechpose tuple on a pose bone"""
    q = tuple(q) + (0,) * (6 - len(q))
    B = pb.bone.matrix_local.to_3x3()
    e = Euler([np.radians(v) for v in q[:3]], 'XYZ')
    if is_plain(pb):
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = e
    else:
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (B.transposed() @ e.to_matrix() @ B).to_quaternion()
    pb.location = B.transposed() @ Vector(q[3:])


def key(pb, f):
    pb.keyframe_insert('rotation_euler' if pb.rotation_mode == 'XYZ' else 'rotation_quaternion', frame=f)
    pb.keyframe_insert('location', frame=f)


def machine_action(rig, name, mech):
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    rig.animation_data_create()
    rig.animation_data.action = act
    dense = set()
    for b, L in mech.items():
        pb = rig.pose.bones[b]
        if L[0][0] > 0:                                           # a strip begins at an action's first key, so every action has one at its start
            L = [(0., L[0][1])] + list(L)
        far = max((abs(x - y) for (_, p), (_, q) in zip(L, L[1:]) for x, y in zip(p[:3], q[:3])), default=0)
        if far > 20 and not is_plain(pb):                         # kept as a quaternion, which cannot say which way a half turn goes
            dense.add(b)
            L = inbetween(L)
        last = None
        for t, q in L:
            set_pose(pb, q)
            if last is not None and pb.rotation_mode == 'QUATERNION' and last.dot(pb.rotation_quaternion) < 0:
                pb.rotation_quaternion.negate()
            last = pb.rotation_quaternion.copy()
            key(pb, 1 + t * FPS)
        set_pose(pb, (0,) * 6)
    flatten(rig, dense)
    return act


def inbetween(L, step=2 / FPS):
    """the same eased passage as mx_pilot.Script, written out every other frame"""
    out = [L[0]]
    for (t0, p), (t1, q) in zip(L, L[1:]):
        n = max(int(round((t1 - t0) / step)), 1) if p != q else 1
        for i in range(1, n + 1):
            k = i / n
            k = k * k * (3 - 2 * k)
            out.append((t0 + (t1 - t0) * i / n, tuple(x + (y - x) * k for x, y in zip(p, q))))
    return out


def curves(act):
    """all curves of an action, whichever way this Blender stores them"""
    try:
        return [c for l in act.layers for s in l.strips for b in s.channelbags for c in b.fcurves]
    except AttributeError:
        return list(act.fcurves)


def flatten(rig, dense=()):
    for c in curves(rig.animation_data.action):
        K = c.keyframe_points
        if any(f'"{b}"' in c.data_path for b in dense):
            for k in K:
                k.interpolation = 'LINEAR'
            continue
        for i, k in enumerate(K):
            k.interpolation = 'BEZIER'
            k.handle_left_type = k.handle_right_type = 'FREE'
            a = K[i - 1].co.x if i else k.co.x - 3
            b = K[i + 1].co.x if i + 1 < len(K) else k.co.x + 3
            k.handle_left = (k.co.x - (k.co.x - a) / 3, k.co.y)
            k.handle_right = (k.co.x + (b - k.co.x) / 3, k.co.y)


def pilot_action(rig, name, S, step=2, say=print):
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    rig.animation_data_create()
    rig.animation_data.action = act
    last, bad = {}, {}
    n = int(np.ceil(S.length() * FPS / step)) * step
    for f in range(0, n + 1, step):
        p, warn = S.pose(f / FPS)
        for w in warn:
            k, v = w.split()
            if float(v) > bad.get(k, (0, 0))[0]:
                bad[k] = (float(v), f / FPS)
        A.apply(rig, p, frame_=1 + f, last=last)
    for k, (v, t) in bad.items():
        say(f'{name}: {k} misses its hold by {v:.2f} m at {t:.1f} s')
    return act, n


def strip(rig, act, start, tr, slot=None):
    s = tr.strips.new(act.name, int(start), act)
    s.extrapolation = 'HOLD_FORWARD' if start > 1 else 'HOLD'
    s.blend_type = 'REPLACE'
    return s


def script(RG, C):
    """the machine's own entry, solved without Blender"""
    Wb = mp.world(RG.bones(), RG.POSES['board'])
    S = Script(RG.START, getattr(RG, 'START_YAW', 170.), 0.)
    RG.entry(S, lambda b, p: xf(Wb[b], p))
    return S


def animate(rig, RG, C, top, short, say=print):
    coll = bpy.data.collections.new(f'{short}_Pilot')
    top.children.link(coll)
    prig, pme = bring_pilot(coll, short)
    S = script(RG, C)
    E = Exit(S, S.foot_of_ladder, RG.AWAY)
    sc = bpy.context.scene
    sc.render.fps = FPS
    a1, a2 = machine_action(rig, f'{short}_Entry', S.mech), machine_action(rig, f'{short}_Exit', E.mech)
    p1, n1 = pilot_action(prig, f'{short}_Entry_Pilot', S, say=say)
    p2, n2 = pilot_action(prig, f'{short}_Exit_Pilot', E, say=say)
    gap = 45
    s2 = 1 + n1 + gap
    for r, x, y in ((rig, a1, a2), (prig, p1, p2)):
        r.animation_data.action = None
        tr = r.animation_data.nla_tracks.new()
        tr.name = 'Entry, then exit'
        strip(r, x, 1, tr)
        strip(r, y, s2, tr)
    sc.frame_start, sc.frame_end = 1, s2 + n2
    for t, nm in S.marks:
        sc.timeline_markers.new('ENTRY ' + nm, frame=int(1 + t * FPS))
    T_ = S.length()
    names = ['1 Canopy opens', '2 Boarding gear deploys', '3 Pilot leaves', '4 Boarding gear retracts', '5 Canopy closes']
    ts = [t for t, _ in S.marks] + [T_]
    for i, nm in enumerate(names):
        sc.timeline_markers.new('EXIT ' + nm, frame=int(s2 + (T_ - ts[len(ts) - 1 - i]) * FPS))
    sc.frame_set(1)
    say(f'entry {n1 / FPS:.1f} s, exit {n2 / FPS:.1f} s, frames 1-{sc.frame_end}')
    return dict(rig=prig, mesh=pme, entry=n1, exit=n2, exit_start=s2, script=S)
