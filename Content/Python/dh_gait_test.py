"""How she comes to rest, and whether the scarf stays outside of her. Measured from her bones in every frame, 24 seconds.

    import dh_gait_test as g; g.stop()

Says for every stop how far head and hips swing past the place where they come to rest, and the least distance of the scarf from the middle lines of trunk and
arms: under 14 cm at the trunk it is in the coat."""
import unreal
import dh_play as p

F = []
TRUNK = (('spine_02', 'neck_01'), ('pelvis', 'spine_02'))
ARMS = (('upperarm_l', 'lowerarm_l'), ('upperarm_r', 'lowerarm_r'))


def _near(q, a, b):
    ab = b - a
    t = max(0., min(1., (q - a).dot(ab) / max(ab.dot(ab), 1e-3)))
    return (q - a - ab * t).length()


def _look():
    c = p.me()
    if not c:
        return
    m, r = c.get_editor_property('mesh'), c.get_actor_rotation()
    at, ahead = c.get_actor_location(), r.get_forward_vector()
    B = {n: m.get_socket_location(n) for n in ('head', 'pelvis', 'spine_02', 'neck_01', 'upperarm_l', 'lowerarm_l', 'upperarm_r', 'lowerarm_r', 'scarf_02', 'scarf_03', 'scarf_04')}
    S = [B[n] for n in ('scarf_02', 'scarf_03', 'scarf_04')]
    S.append((S[1] + S[0]) * .5), S.append((S[1] + S[2]) * .5), S.append(S[2] + (S[2] - S[1]) * .9)
    F.append((p.R['t'], c.get_velocity().length(), (B['head'] - at).dot(ahead), B['pelvis'].z - at.z,
              min(_near(q, B[a], B[b]) for q in S for a, b in TRUNK), min(_near(q, B[a], B[b]) for q in S for a, b in ARMS)))


def _sum():
    p.LOG.append('frames %d' % len(F))
    i = 1
    while i < len(F):
        if F[i - 1][1] > 60 and F[i][1] <= 5 or (F[i - 1][1] > 5 >= F[i][1]):
            t0 = F[i][0]
            W = [f for f in F if t0 - .15 <= f[0] <= t0 + 1.5]
            E = [f for f in F if t0 + 1.2 <= f[0] <= t0 + 1.6]
            if E and len(W) > 10 and max(f[1] for f in E) < 5:
                h, z = (sum(f[k] for f in E) / len(E) for k in (2, 3))
                top = max(f[1] for f in F if t0 - .8 <= f[0] <= t0)
                p.LOG.append('STOP from %3.0f cm/s: head back %.1f, past its rest %.1f; hips down %.1f, past %.1f cm' % (
                    top, h - min(f[2] for f in W), max(f[2] for f in W if f[0] > t0 + .1) - h, z - min(f[3] for f in W), max(f[3] for f in W if f[0] > t0 + .1) - z))
        i += 1
    if F:
        w = min(F, key=lambda f: f[4])
        p.LOG.append('SCARF least %.1f cm from the trunk (at %.1f s, %d frames under 14), %.1f from the arms' % (w[4], w[0], sum(f[4] < 14 for f in F), min(f[5] for f in F)))


def stop():
    """walks and stops, runs and stops, turns on the spot, runs in a bend, jumps"""
    del F[:]
    k = p.key
    eye = p.view(yaw=125., dist=330., high=60., fov=45., up=20.)

    def both(first=False):
        eye(first)
        p.R['follow'] = both
        _look()
    st = [(0, lambda: both(True))]
    st += [(2, k('W+LeftControl', 2.0)), (6, k('W', 1.2)), (9, k('W+LeftShift', 2.2)), (11.35, p.pic('gait_stop_a')), (11.6, p.pic('gait_stop_b')), (13.5, k('D', .5)), (14.5, k('A', .5)), (15.5, k('S', 1.2))]
    st += [(16.2, p.pic('gait_back')), (17.5, k('W', 3.)), (18.3, k('D', 1.5)), (19.2, p.pic('gait_bend')), (19.6, k('SpaceBar', .1)), (19.95, p.pic('gait_jump'))]
    p.run(st + [(23.5, _sum), (23.6, p.view_off), (24, lambda: None)])


stop.long = 60
