"""hands.py : what the crew have in their hands, and what they put it down on.
run.ps1 'dh_ship\\hands.py' "meshes" | "look OUT.png"
  hand_crate   the crate of the movement Duty_Carry; its middle is where the hands take it, x ahead, y to the right, .36 m between the hands
  hand_stack   what it stands on when it is not carried, .52 m high, on the floor
  hand_board   the list of Duty_Tally: lies along the forearm, x towards the fingers, z up, off the wrist
DHShipCrew.cpp (Hand) puts them there. Into the game: dh_inside.queue('station', ['SM_DH_T_hand_crate', 'SM_DH_T_hand_stack', 'SM_DH_T_hand_board'])."""
import math
import os
import sys

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import station as S
from station import bpy, Kit, IRON, STEEL, BRASS
from inside_things import shade

WOOD = '#97855F'


def case(k, d, w, h, z0, wood, boards, lid=True):
    """a small case of boards with iron corners; its handles are slots in the sides"""
    k.box((0, 0, z0 + h / 2), (d - .03, w - .03, h - .02), shade(wood, .5))
    for j in range(boards):
        z = z0 + h * (j + .5) / boards
        k.box((0, 0, z), (d, w, h / boards - .008), shade(wood, float(k.r.uniform(.88, 1.10))))
    n = max(2, int(round(d / .10)))
    for j in range(n):
        k.box((-d / 2 + d * (j + .5) / n, 0, z0 + h - .004), (d / n - .008, w + .008, .018), shade(wood, float(k.r.uniform(.95, 1.15))))
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (d / 2 + .002), sy * (w / 2 + .002)
            k.box((x - sx * .012, y, z0 + h / 2), (.036, .010, h - .02), IRON, 'metal')
            k.box((x, y - sy * .012, z0 + h / 2), (.010, .036, h - .02), IRON, 'metal')
    for sy in (-1, 1):
        k.box((0, sy * (w / 2 + .003), z0 + h * .56), (.12, .010, .040), shade(wood, .34))
        k.box((0, sy * (w / 2 + .012), z0 + h * .56 + .026), (.14, .022, .014), shade(wood, 1.12))


def crate():
    k = Kit(21)
    case(k, .29, .345, .27, -.150, WOOD, 3)
    k.box((.147, 0, -.02), (.006, .13, .09), '#D8CCAA')                       # a paper on its front
    k.box((.151, 0, -.004), (.004, .09, .010), '#B4452F')
    k.box((.151, 0, -.030), (.004, .10, .006), '#4B4644')
    k.box((.151, 0, -.046), (.004, .08, .006), '#4B4644')
    return k


def stack():
    k = Kit(22)
    case(k, .34, .47, .26, 0, '#6F7A55', 3)
    k.push((.010, -.014, 0), yaw=3)
    case(k, .32, .42, .245, .265, '#8C7A58', 3)
    k.pop()
    return k


def board():
    k = Kit(23)
    k.box((.02, 0, 0), (.33, .235, .010), '#7E5838')
    k.box((.012, 0, .0075), (.285, .205, .005), '#EFE6D1')
    k.box((.010, .004, .011), (.280, .200, .003), '#F3ECDA')
    for i in range(7):
        k.box((-.085 + i * .032, -.012 + .010 * (i % 3), .0130), (.005, .135 - .020 * (i % 3), .0012), '#4B4644')
    k.box((.135, -.02, .0130), (.012, .10, .0012), '#B4452F')
    k.box((.168, 0, .013), (.026, .085, .016), BRASS, 'metal')
    k.box((.176, 0, .022), (.010, .050, .010), STEEL, 'metal')
    return k


ALL = dict(hand_crate=crate, hand_stack=stack, hand_board=board)

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if a[0] == 'meshes':
        for n, f in ALL.items():
            S.clear()
            k = f()
            k.col = []
            ob, i = k.build('SM_DH_T_' + n)
            S.write(i, ob.name)
    else:
        import inside
        import mathutils
        sc = bpy.context.scene
        for (n, f), at in zip(ALL.items(), ((0, .42, .67), (0, .42, 0), (0, -.35, .2))):
            k = f()
            k.col = []
            ob, i = k.build(n, False)
            ob.location = at
        sc.render.engine = 'CYCLES'
        sc.cycles.samples, sc.cycles.use_denoising = 24, True
        sc.render.resolution_x, sc.render.resolution_y = 900, 640
        sc.view_settings.view_transform = 'Standard'
        inside.shine(bpy.data.materials['M_DH_City'])
        q = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN'))
        q.data.energy, q.rotation_euler = 3, (math.radians(45), 0, math.radians(60))
        sc.collection.objects.link(q)
        w = bpy.data.worlds.new('w')
        sc.world = w
        next(m for m in w.node_tree.nodes if m.type == 'BACKGROUND').inputs[0].default_value = (.5, .55, .6, 1)
        c = bpy.data.objects.new('c', bpy.data.cameras.new('c'))
        c.data.lens = 40
        c.location = (2.0, .25, 1.35)
        c.rotation_euler = (mathutils.Vector((0, .05, .35)) - c.location).to_track_quat('-Z', 'Y').to_euler()
        sc.collection.objects.link(c)
        sc.camera = c
        sc.render.filepath = a[1]
        bpy.ops.render.render(write_still=True)
