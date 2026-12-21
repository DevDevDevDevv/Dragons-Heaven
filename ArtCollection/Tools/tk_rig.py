"""Tollkeeper rig: game skeleton (deform bones) plus a small control layer for animators.

Joints turn about the axes the model shows: shoulder yokes swing about X, trunnions open about Y, elbows and
knees hinge about X. Legs are driven by footprints on the ground, hydraulics track each other, toes stay
flat on the footprint until they are curled.
"""
import bpy, math
import numpy as np
from mathutils import Matrix, Vector
from tk_common import J, v3, unit, jp
from tk_arms import hand_joints, SHO, ELB, WRI, KNU, UA, FA, FF, FX, TRI0, TRI1, BIC0, BIC1
from tk_gun import GP, GA, LEVER, JACK0, MAST, MAST_MID, HOOK, GM
from tk_lower import TAIL, HIP, KNE, ANK, TH, SH, SF, TF, QUAD1, ACH0, ACH1, HAM0, HAM1
from tk_head import optic_frame
from mechkit import xf

X, Y, Z = v3(1, 0, 0), v3(0, 1, 0), v3(0, 0, 1)
CX = 1.39
BALL = v3(1.40, -.50, .31)
TOES = {'toe_1': (.43, -.42, 24, 1.18), 'toe_2': (.03, -.58, 1, 1.44), 'toe_3': (-.38, -.42, -20, 1.10)}


def cylinders():
    """name -> (barrel eye, barrel parent, rod eye, rod parent); left side, mirrored names for the right"""
    c = {}
    for s, S in ((1, 'L'), (-1, 'R')):
        m = v3(s, 1, 1)
        add = lambda n, a, pa, b, pb: c.__setitem__(f'{n}|{S}', (np.asarray(a, float) * m, pa.replace('#', S), np.asarray(b, float) * m, pb.replace('#', S)))
        add('neck', (.34, -.52, 6.96), 'chest', (.27, -1.36, 7.04), 'head')
        if s > 0:
            add('paul', (1.36, .16, 7.52), 'chest', (2.28, .13, 7.97), 'pauldron_#')
        add('bic', BIC0, 'upperarm_#', BIC1, 'forearm_#')
        add('tri', TRI0, 'upperarm_#', TRI1, 'forearm_#')
        add('wf', (.47, -.24, 4.50), 'pelvis', (.385, -.56, 5.74), 'chest')
        add('wr', (.52, .44, 4.66), 'pelvis', (.56, .84, 6.06), 'chest')
        add('quad', (.70, -.36, 4.40), 'pelvis', QUAD1, 'shin_#')
        add('ham', HAM0, 'thigh_#', HAM1, 'shin_#')
        add('ach', ACH0, 'shin_#', ACH1, 'foot_#')
    c['gun|'] = (JACK0, 'gun_base', LEVER, 'gun_pitch')
    out = {}
    for k, (a, pa, b, pb) in c.items():
        n, S = k.split('|')
        sx = f'_{S}' if S else ''
        out[k] = dict(a=a, pa=pa, b=b, pb=pb, barrel=f'hyd_{n}_a{sx}', rod=f'hyd_{n}_b{sx}')
    return out


def bone_table():
    """ordered list of (name, head, tail, parent, x axis, deform)"""
    B = []

    def b(name, head, tail, parent, x=X, deform=True):
        B.append((name, np.asarray(head, float), np.asarray(tail, float), parent, np.asarray(x, float), deform))
    b('root', (0, 0, 0), (0, 0, 1.2), None)
    b('pelvis', J['pelvis'], J['pelvis'] + Z * .45, 'root')
    sp = ['spine_1', 'spine_2', 'spine_3', 'chest']
    for i, n in enumerate(sp):
        b(n, J[n], J[sp[i + 1]] if i < 3 else J['chest_end'], 'pelvis' if i == 0 else sp[i - 1])
    b('neck_1', J['neck_1'], J['neck_2'], 'chest')
    b('neck_2', J['neck_2'], J['head'], 'neck_1')
    b('head', J['head'], J['head_end'], 'neck_2')
    b('jaw', J['jaw'], J['jaw'] + v3(0, -.60, -1.40), 'head')
    F = optic_frame()
    b('optic_L', F[:3, 3], F[:3, 3] + F[:3, 2] * .4, 'head', F[:3, 0])
    b('beard', (0, -1.30, 6.62), (0, -1.30, 6.02), 'neck_2')
    for s, S in ((1, 'L'), (-1, 'R')):
        m = v3(s, 1, 1)
        b(f'clavicle_{S}', v3(1.62, .14, 7.20) * m, SHO * m, 'chest', Z)
        b(f'upperarm_{S}', SHO * m, ELB * m, f'clavicle_{S}')
        b(f'forearm_{S}', ELB * m, WRI * m, f'upperarm_{S}')
        b(f'hand_{S}', WRI * m, KNU * m, f'forearm_{S}')
        for f, (pts, ax) in hand_joints(s).items():
            for i in range(3):
                b(f'{f}_{i + 1}_{S}', pts[i], pts[i + 1], f'hand_{S}' if i == 0 else f'{f}_{i}_{S}', ax)
        pv = v3(1.50, .16, 7.70 if s > 0 else 7.66) * m
        b(f'pauldron_{S}', pv, pv + v3(s * .9, 0, .25), 'chest', Y)
    L = float(np.linalg.norm(WRI - ELB))
    c = lambda t, f=0., x=0.: ELB + FA * L * t + FF * f + FX * x
    r0 = c(0, -.46, .50)
    b('ram_L', r0 + FA * .65, r0 + FA * 2.1, 'forearm_L')
    ag = v3(-3.13, -.02, 4.35)
    b('autogun_R', ag, ag + unit(v3(-FA[0], FA[1], FA[2])) * .9, 'forearm_R')
    b('gun_base', (-1.50, 1.27, 8.00), GP * v3(0, 1, 1) + v3(-1.50, 0, 0), 'chest')
    b('gun_pitch', GP, GP + GA * 1.6, 'gun_base')
    b('gun_recoil', GP + GA * 1.7, GP + GA * 3.6, 'gun_pitch')
    b('mast_1', MAST[0], MAST_MID, 'chest')
    b('mast_2', MAST_MID, HOOK, 'mast_1')
    b('lantern', HOOK, HOOK - Z * .8, 'mast_2')
    b('tasset', (.02, -.42, 4.74), (.08, -.80, 3.2), 'pelvis')
    for i in range(4):
        b(f'tail_{i + 1}', TAIL[i], TAIL[i + 1], 'pelvis' if i == 0 else f'tail_{i}')
    b('spade', TAIL[4], TAIL[5], 'tail_4')
    for s, S in ((1, 'L'), (-1, 'R')):
        m = v3(s, 1, 1)
        b(f'thigh_{S}', HIP * m, KNE * m, 'pelvis')
        b(f'shin_{S}', KNE * m, ANK * m, f'thigh_{S}')
        b(f'kneecap_{S}', KNE * m, ANK * m * .35 + KNE * m * .65, f'thigh_{S}')
        b(f'skirt_{S}', v3(1.31, .10, 4.22) * m, v3(1.31, .10, 4.22) * m + (KNE - HIP) * m * .6, 'pelvis')
        b(f'foot_{S}', ANK * m, BALL * m, f'shin_{S}')
        for t, (hx, hy, yaw, ln) in TOES.items():
            a = math.radians(yaw)
            d = v3(math.sin(a), -math.cos(a), 0)
            h = v3(CX + hx, hy, .31)
            b(f'{t}_{S}', h * m, (h + d * ln * .95 + v3(0, 0, -.10)) * m, f'foot_{S}', v3(math.cos(a), math.sin(a) * s, 0))
        b(f'heel_{S}', v3(CX, .86, .33) * m, v3(CX, 1.62, .18) * m, f'foot_{S}')
    for k, c_ in cylinders().items():
        b(c_['barrel'], c_['a'], c_['a'] + (c_['b'] - c_['a']) * .5, c_['pa'])
        b(c_['rod'], c_['b'], c_['b'] + (c_['a'] - c_['b']) * .4, c_['pb'])
    # sockets for effects and gameplay code
    Mz = GP + GA * 5.62
    b('muzzle_cannon', Mz, Mz + GA * .3, 'gun_recoil')
    b('eject_cannon', xf(GM, (0, .30, -.90)), xf(GM, (0, .60, -.90)), 'gun_pitch')
    b('muzzle_autogun_R', v3(-3.17, -.62, 3.28), v3(-3.17, -.62, 3.28) + unit(v3(-FA[0], FA[1], FA[2])) * .25, 'autogun_R')
    b('ram_tip_L', r0 + FA * 2.16, r0 + FA * 2.4, 'ram_L')
    b('lantern_light', HOOK - Z * .42, HOOK - Z * .60, 'lantern')
    b('exhaust', (0, 1.35, 5.75), (0, 1.55, 5.45), 'chest')
    for s, S in ((1, 'L'), (-1, 'R')):
        b(f'step_{S}', (s * CX, -.45, .02), (s * CX, -.75, .02), f'foot_{S}')
    return B


def control_table():
    C = []

    def b(name, head, tail, parent, x=X):
        C.append((name, np.asarray(head, float), np.asarray(tail, float), parent, np.asarray(x, float), False))
    for s, S in ((1, 'L'), (-1, 'R')):
        m = v3(s, 1, 1)
        b(f'ik_foot_{S}', (s * 1.38, .28, 0), (s * 1.38, -.62, 0), 'root')
        b(f'foot_roll_{S}', BALL * m, BALL * m + (BALL - ANK) * m * .7, f'ik_foot_{S}')
        b(f'ik_ankle_{S}', ANK * m, ANK * m + Z * .25, f'foot_roll_{S}')
        b(f'pole_knee_{S}', KNE * m + v3(s * .12, -2.6, .1), KNE * m + v3(s * .12, -2.9, .1), 'root')
        for t, (hx, hy, yaw, ln) in TOES.items():
            a = math.radians(yaw)
            d = v3(math.sin(a), -math.cos(a), 0)
            h = v3(CX + hx, hy, .31)
            b(f'plant_{t}_{S}', h * m, (h + d * ln * .95 + v3(0, 0, -.10)) * m, f'ik_foot_{S}', v3(math.cos(a), math.sin(a) * s, 0))
    for k, c_ in cylinders().items():
        e = .12
        b('anc_' + c_['barrel'][4:], c_['a'], c_['a'] + Z * e, c_['pa'])
        b('anc_' + c_['rod'][4:], c_['b'], c_['b'] + Z * e, c_['pb'])
    return C


def make_armature(name='Tollkeeper_rig', controls=True, coll=None):
    sc = bpy.context.scene
    arm = bpy.data.armatures.new(name)
    ob = bpy.data.objects.new(name, arm)
    (coll or sc.collection).objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.edit_bones
    tab = bone_table() + (control_table() if controls else [])
    for n, h, t, p, x, d in tab:
        e = eb.new(n)
        e.head, e.tail = Vector(h), Vector(t)
        y = unit(t - h)
        z = np.cross(x, y)
        e.align_roll(Vector(z))
        e.use_deform = d
        if p:
            e.parent = eb[p]
        e.use_connect = False
    bpy.ops.object.mode_set(mode='OBJECT')
    arm.display_type = 'STICK'
    if controls:
        constraints(ob)
        dress(ob)
    return ob


def signed(u, v, n):
    a = u.angle(v)
    return -a if u.cross(v).dot(n) < 0 else a


def constraints(ob):
    pb = ob.pose.bones

    def con(b, kind, **k):
        c = pb[b].constraints.new(kind)
        for q, v in k.items():
            setattr(c, q, v)
        return c
    for S in 'LR':
        th, sh = ob.data.bones[f'thigh_{S}'], ob.data.bones[f'shin_{S}']
        pole = ob.data.bones[f'pole_knee_{S}'].head_local
        # pole angle that leaves the rest pose untouched
        pn = (sh.tail_local - th.head_local).cross(pole - th.head_local)
        pa = pn.cross(th.tail_local - th.head_local)
        ang = signed(th.matrix_local.to_3x3().col[0], pa, th.tail_local - th.head_local)
        con(f'shin_{S}', 'IK', name='leg', target=ob, subtarget=f'ik_ankle_{S}', pole_target=ob, pole_subtarget=f'pole_knee_{S}', pole_angle=ang, chain_count=2, use_stretch=False, iterations=200)
        con(f'foot_{S}', 'COPY_ROTATION', name='footprint', target=ob, subtarget=f'foot_roll_{S}')
        for t in TOES:
            con(f'{t}_{S}', 'COPY_ROTATION', name='flat on footprint', target=ob, subtarget=f'plant_{t}_{S}')
        con(f'kneecap_{S}', 'COPY_ROTATION', name='half knee', target=ob, subtarget=f'shin_{S}', target_space='LOCAL', owner_space='LOCAL', influence=.5)
        con(f'skirt_{S}', 'COPY_ROTATION', name='follow thigh', target=ob, subtarget=f'thigh_{S}', target_space='LOCAL', owner_space='LOCAL', use_y=False, use_z=False, influence=.8, mix_mode='BEFORE')
    # calibrate the pole angles: measure the twist the solver adds at rest and take it out
    for S in 'LR':
        ik = pb[f'shin_{S}'].constraints['leg']
        for _ in range(4):
            bpy.context.view_layer.update()
            b = pb[f'thigh_{S}']
            r = b.bone.matrix_local.to_3x3()
            x0, x1, ax = r.col[0].copy(), b.matrix.to_3x3().col[0].copy(), r.col[1].copy()
            x1 = (x1 - ax * x1.dot(ax)).normalized()
            err = signed(x0, x1, ax)
            if abs(err) < 1e-5:
                break
            ik.pole_angle = (ik.pole_angle - err + math.pi) % (2 * math.pi) - math.pi
    for c_ in cylinders().values():
        con(c_['barrel'], 'DAMPED_TRACK', name='aim', target=ob, subtarget='anc_' + c_['rod'][4:], track_axis='TRACK_Y')
        con(c_['rod'], 'DAMPED_TRACK', name='aim', target=ob, subtarget='anc_' + c_['barrel'][4:], track_axis='TRACK_Y')


def dress(ob):
    """bone collections, colours and simple widgets"""
    arm = ob.data
    cols = {k: arm.collections.new(k) for k in ('Controls', 'Body', 'Arms', 'Hands', 'Weapons', 'Secondary', 'Auto (hydraulics, toes)', 'Sockets', 'Mechanism')}
    for b in arm.bones:
        n = b.name
        if n.startswith(('ik_foot', 'foot_roll', 'pole_', 'plant_')) or n == 'root':
            k = 'Controls'
        elif n.startswith(('anc_', 'ik_ankle')):
            k = 'Mechanism'
        elif n.startswith(('hyd_', 'toe_', 'kneecap', 'skirt', 'thigh', 'shin', 'foot_')):
            k = 'Auto (hydraulics, toes)'
        elif n.startswith(('finger', 'thumb')):
            k = 'Hands'
        elif n.startswith(('clav', 'upper', 'fore', 'hand')):
            k = 'Arms'
        elif n.startswith(('gun', 'autogun', 'ram_L', 'spade')):
            k = 'Weapons'
        elif n.startswith(('muzzle', 'eject', 'ram_tip', 'lantern_light', 'exhaust', 'step_')):
            k = 'Sockets'
        elif n.startswith(('mast', 'lantern', 'beard', 'tasset', 'tail', 'pauldron', 'optic', 'heel')):
            k = 'Secondary'
        else:
            k = 'Body'
        cols[k].assign(b)
    for k in ('Mechanism', 'Auto (hydraulics, toes)'):
        cols[k].is_visible = False
    pal = {'Controls': 'THEME01', 'Body': 'THEME09', 'Arms': 'THEME04', 'Hands': 'THEME03', 'Weapons': 'THEME02', 'Secondary': 'THEME07', 'Sockets': 'THEME10'}
    for k, t in pal.items():
        for b in cols[k].bones:
            b.color.palette = t
    W = widgets()
    pb = ob.pose.bones
    for n, (w, s) in {'root': ('square', 2.6), 'pelvis': ('ring', 2.6), 'chest': ('ring', 1.25), 'spine_2': ('ring', 1.6), 'head': ('ring', .9), 'ik_foot_L': ('foot', 1.2), 'ik_foot_R': ('foot', 1.2),
                      'foot_roll_L': ('ring', .7), 'foot_roll_R': ('ring', .7), 'pole_knee_L': ('ball', .8), 'pole_knee_R': ('ball', .8), 'gun_pitch': ('ring', .5)}.items():
        pb[n].custom_shape = W[w]
        pb[n].custom_shape_scale_xyz = (s, s, s)
        pb[n].use_custom_shape_bone_size = True
    # machine joints: lock what the bearings cannot do
    for S in 'LR':
        for n, free in ((f'clavicle_{S}', None), (f'upperarm_{S}', None), (f'forearm_{S}', (0,))):
            if free is not None:
                pb[n].rotation_mode = 'QUATERNION'
        for n in (f'clavicle_{S}', f'upperarm_{S}', f'forearm_{S}', f'hand_{S}'):
            pb[n].lock_location = (True, True, True)


def widgets():
    col = bpy.data.collections.get('Widgets') or bpy.data.collections.new('Widgets')
    out = {}

    def mk(n, P, E):
        me = bpy.data.meshes.new('WGT_' + n)
        me.from_pydata(P, E, [])
        o = bpy.data.objects.new('WGT_' + n, me)
        col.objects.link(o)
        out[n] = o
    a = np.linspace(0, 2 * math.pi, 33)[:-1]
    mk('ring', [(math.cos(t), 0, math.sin(t)) for t in a], [(i, (i + 1) % 32) for i in range(32)])
    mk('square', [(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1), (0, 0, 1.4)], [(0, 1), (1, 2), (2, 4), (4, 3), (3, 0)])
    mk('foot', [(-.7, -1.2, 0), (.7, -1.2, 0), (.9, .6, 0), (.45, 1.9, 0), (-.45, 1.9, 0), (-.9, .6, 0)], [(i, (i + 1) % 6) for i in range(6)])
    P, E = [], []
    for k in range(3):
        b0 = len(P)
        for t in a[::2]:
            q = [math.cos(t) * .5, math.sin(t) * .5]
            q.insert(k, 0)
            P.append(tuple(q))
        E += [(b0 + i, b0 + (i + 1) % 16) for i in range(16)]
    mk('ball', P, E)
    return out
