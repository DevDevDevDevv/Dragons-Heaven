"""try_pieces.py: single pieces on a plain floor, one picture.   run.ps1 'dh_ship\\try_pieces.py' "out.png kind:l,w,h[,yaw] kind:..." """
import bpy, math, os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dh_city')]
import inside as I
import inside_third
from citykit import Kit
import mathutils
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
k, x, H = Kit(3), 0., 0.
k.zones = ()
for q in a[1:]:
    n, s = q.split(':')
    l, w, h, *yaw = map(float, s.split(','))
    r = max(l, w) / 2
    x += r
    with k.push((x, 0, 0), yaw[0] if yaw else 0):
        I.T.put(k, n, l, w, h, 5)
    x += r + .6
    H = max(H, h)
k.box((x / 2, 0, -.05), (x + 6, 14, .1), '#8C8478')
k.col = []
k.build('T', False)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = 16, True, 2
sc.render.resolution_x, sc.render.resolution_y = 1600, 700
sc.view_settings.view_transform = 'Standard'
I.shine(bpy.data.materials['M_DH_City'])
m = bpy.data.materials['M_DH_City']
m.use_backface_culling = True
for at, e in (((x * .2, -5, 5), 700), ((x * .8, -4, 4), 500)):
    q = bpy.data.lights.new('l', 'POINT')
    q.energy, q.color, q.shadow_soft_size = e, (1, .9, .75), .6
    o = bpy.data.objects.new('l', q)
    o.location = (at[0], -at[1], at[2])
    sc.collection.objects.link(o)
wd = bpy.data.worlds.new('w')
sc.world = wd
b = next(q for q in wd.node_tree.nodes if q.type == 'BACKGROUND')
b.inputs[0].default_value, b.inputs[1].default_value = (.5, .6, .75, 1), .5
c = bpy.data.cameras.new('c')
c.lens = 30
o = bpy.data.objects.new('c', c)
sc.collection.objects.link(o)
sc.camera = o
d = max(x * .92, H * 2.2)
o.location = (x / 2 - d * .18, d * .88, H * .9 + d * .22)
o.rotation_euler = (mathutils.Vector((x / 2, 0, H * .42)) - o.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.filepath = a[0]
bpy.ops.render.render(write_still=True)
