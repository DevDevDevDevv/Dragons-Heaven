"""Avocet: the hold that belongs to the staff. Lever: the shaft laid across his chest in both hands, her leg behind his, over it backwards, and the
iron foot of the staff on his breastplate once he lies there. Her body and he are those of Sweep (av_grab.py); what is drawn here is the staff and the
two hands on it. Joined to the pairs by into(), as av_tussle.py is. Look: av_pair.py look <png> Lever"""
import numpy as np
import av_fight as F
from av_anim import Z, Pose
from av_take import tr
from ck import v3, unit, sm

GRIP = F.WH.GRIP
CUES = [(.14, 'Grab'), (.40, 'Sweep'), (.70, 'Slam'), (1.16, 'Blow')]


def into(G):
    for k, v in dict(GAP=.75, LONG=1.95, LET=.76, CUT=1.80, ROOM=[[-70, 0], [-140, 0]], CUES=CUES).items():
        G[k]['Lever'] = v
    Seen, root = G['Seen'], G['root']

    def her(t):
        h = Seen('Sweep', G['sweep_him'](t))
        p = G['sweep_her'](t)
        x, y, a = root('Sweep', 0, t)
        see = lambda v: Z(-a) @ (np.asarray(v, float) - v3(x, y, 0))
        turn = lambda v: Z(-a) @ np.asarray(v, float)
        T0, g0 = F.pose(F.HGUARD).tool
        d0 = T0[:, 2]
        # three places of the staff: her stance, across his chest, upright over him
        dc = unit(turn(h.way('spine_03', (-1, 0, .12))))
        gc = see(h.on('spine_03', (0, -.185, 1.400))) - dc * .25
        on = see(h.on('spine_03', (.0, -.195, 1.300)))
        du = unit(v3(.10, .22, 1) + turn(v3(0, 0, 0)))
        lift = tr(t, (.80, .20), (1.02, .30), (1.16, 0), (1.25, .0), (1.45, .12), (1.95, .12))
        gu = on + du * (GRIP - .03 + lift)
        k1, k2, k3 = sm(.0, .15, t), sm(.66, .92, t), sm(1.36, 1.82, t)
        def way(*q):
            u = q[0]
            for v, k in zip(q[1:], (k1, k2, k3)):
                u = u * (1 - k) + v * k
            return u
        d, g = unit(way(d0, dc, du, d0)), way(g0, gc, gu, g0)
        span = tr(t, (0, .54), (.15, .50), (.66, .50), (.92, .34), (1.36, .34), (1.82, .54))
        q = Pose()
        q.Q, q.off = dict(p.Q), dict(p.off)
        chest = q.world('spine_03')[0]
        R = F._grasp(q, 'r', g, d, unit(chest @ v3(-.8, .4, -.7)))
        T = F._tool(R, d, np.zeros(3))
        q.Q['hand_grip_r'] = R.T @ T @ F.TOOL0.T
        # the left one as far up the shaft as the arm goes
        e = g - q.world('upperarm_l')[1]
        b, c = float(np.dot(d, e)), float(np.dot(e, e)) - F.REACH ** 2
        F._grasp(q, 'l', g + d * float(np.clip(min(span, -b + np.sqrt(max(b * b - c, 0.))), .18, span)), d, unit(chest @ v3(.8, .4, -.7)))
        for S in 'lr':
            q.fingers(S, np.full((4, 3), 73.) * [.9, 1.1, .7], 40)
        q.tool = (T, g)
        return q
    G['DRAWN']['Lever'] = (her, G['sweep_him'])
    G['LOCAL'].add(('Lever', 0))
