"""Looks a mech over in play: standing, walking, boosting, its weapons, flight. Pictures go to Saved/Pics.
    import dh_mech_test as t; t.go(5, 'tk'); later: t.p.report()"""
import unreal
import dh_play as p

AT = (0, -40000)


def there(x=AT[0], y=AT[1], yaw=0):
    def f():
        p.me().set_actor_location(unreal.Vector(x, y, 700), False, True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-3, yaw=yaw))
    return f


def go(kind, pre, melee='E', dist=3600, up=260, over=None):
    v = lambda yaw, d=dist, h=250, u=up: p.view(yaw=yaw, dist=d, high=h, fov=40, up=u)
    P = lambda n: p.pic(pre + '_' + n)
    s = [(0, there()), (2, p.board(kind)), (4, v(150)), (4.6, P('stand_f')), (5, v(-35)), (5.6, P('stand_b')),
         (6, p.key('W', 5)), (6.1, v(90))] + [(7.2 + i * .28, P('walk%d' % i)) for i in range(6)] + [
         (12, p.key('W+LeftShift', 2.2)), (12.1, v(60)), (12.5, P('boost1')), (13.4, P('boost2')),
         (15.5, v(120)), (15.6, p.key('RightMouseButton', 4)), (16.3, P('can1')), (16.9, P('can2')), (17.3, P('can3')), (18.6, P('can4')),
         (20.5, p.key('LeftMouseButton', 2)), (20.6, v(140)), (21.4, P('gun1')), (22.2, P('gun2')),
         (24, v(110)), (24.2, p.key(melee, .15)), (24.5, P('hit1')), (24.72, P('hit2')), (24.9, P('hit3')), (25.2, P('hit4')),
         (27, p.key('SpaceBar', 2)), (27.1, v(120)), (27.5, P('fly1')), (28.4, P('fly2')), (30.1, P('land')), (31.5, P('after')),
         (32, p.view_off), (32.6, P('own')), (33.4, lambda: print(over or 'MECHOVER'))]
    p.run(s, watch=p.state, every=.5, game=True)
