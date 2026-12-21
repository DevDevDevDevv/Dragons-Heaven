"""mkposes.py : solves the poses on the ground (seat, push-off, death) once and stores them in tk_seat.json for the clips"""
import sys, os, json
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import tk_yield as ty, tk_motion as mo
Y = ty.Yield('LOD1')
T = dict(t_pitch=72)
OUT = dict(
    # knocked back: sitting, both fists planted behind
    back=mo.seat(Y, dict(ppitch=-12, w_pitch=-3, n_pitch=6, h_pitch=3, **T), feet=dict(L=(-4.15, -68), R=(-3.9, -64)), fists=dict(L=(2.6, 2.2), R=(-2.5, 2.4)), start=(-50, 14, 10), talk='back'),
    # gathering itself: trunk upright, fists beside the hips, heels drawn in
    gather=mo.seat(Y, dict(ppitch=3, w_pitch=9, n_pitch=-5, h_pitch=-5, **T), feet=(-3.75, -62), fists=dict(L=(2.75, .35), R=(-2.7, .45)), start=(-15, 14, 30), talk='gather'),
    # pushed up on fists and tail, feet flat
    push=mo.seat(Y, dict(pz=-2.15, py=-1.05, ppitch=26, w_pitch=15, n_pitch=-10, h_pitch=-8, t_pitch=30), feet=(-3.0, 0), fists=dict(L=(3.02, -.62), R=(-2.95, -.6)), start=(0, 14, 30), talk='push', rest=False, kz=2.),
    # dead: trunk folded over the legs, hands open on the ground, cannon sagging
    dead=mo.seat(Y, dict(ppitch=-7, w_pitch=19, n_pitch=9, h_pitch=9, h_roll=8, w_roll=3.5, w_yaw=-4, gun=36, jaw=5, **T), feet=dict(L=(-4.25, -70), R=(-4.0, -66)), fists=dict(L=(3.0, -.85), R=(-2.95, -.35)), aim=(0, -1, -.28), grip=.36, start=(10, 14, 10), talk='dead'),
)
json.dump(OUT, open(os.path.join(W, 'tk_seat.json'), 'w'), indent=1)
print('SAVED', {k: len(v) for k, v in OUT.items()})
