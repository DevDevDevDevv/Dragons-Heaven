"""look.py : a quick picture of the ship in Blender, with ink on every edge as the game's painter draws it"""
import bpy, math, mathutils

VIEWS = dict(side=((175, -250, 95), (0, 0, 38), 40), front=((330, -60, 60), (0, 0, 44), 46), back=((-260, -210, 110), (-20, 0, 40), 42), under=((230, -150, 8), (10, 0, 44), 38),
             near=((75, -170, 52), (40, -95, 38), 40), high=((120, -170, 210), (0, 0, 40), 40), far=((900, -900, 60), (0, 0, 60), 60), roof=((-120, -60, 105), (-50, 0, 72), 40), garden=((-58, 128, 108), (12, 47, 60), 40), port=((175, 250, 95), (0, 0, 38), 40), gap=((-34, 74, 84), (-8, 31, 50), 30), mouth=((172, -40, 14), (112, 0, 20), 32), stern=((-190, -60, 30), (-109, 0, 25), 38), belly=((60, -20, 1.8), (97, 9, 6), 24))


def picture(path, views, w=1500, h=844, samples=10):
    sc = bpy.context.scene
    m = bpy.data.materials.get('M_DH_Ship')
    nt = m.node_tree
    bs = next(q for q in nt.nodes if q.type == 'BSDF_PRINCIPLED')
    vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
    nt.links.new(vc.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 1
    bpy.ops.mesh.primitive_plane_add(size=9000, location=(0, 0, 0)); g = bpy.context.object
    gm = bpy.data.materials.new('sand'); next(q for q in gm.node_tree.nodes if q.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.72, .50, .22, 1); g.data.materials.append(gm)
    s = bpy.data.lights.new('s', 'SUN'); s.energy = 3.6; so = bpy.data.objects.new('s', s); sc.collection.objects.link(so); so.rotation_euler = (.75, .35, .5)
    wd = bpy.data.worlds.new('w'); sc.world = wd
    b = next(q for q in wd.node_tree.nodes if q.type == 'BACKGROUND'); b.inputs[0].default_value = (.16, .42, .80, 1); b.inputs[1].default_value = .9
    c = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', c); sc.collection.objects.link(co); sc.camera = co
    c.clip_end = 9000
    try:
        sc.render.engine = 'CYCLES'
    except TypeError:
        pass
    sc.cycles.samples = samples; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 2
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.view_settings.view_transform = 'Standard'
    for v in views:
        p, t, lens = VIEWS[v]
        co.location = p
        c.lens = lens
        co.rotation_euler = (mathutils.Vector(t) - co.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = path.replace('.png', '_%s.png' % v)
        bpy.ops.render.render(write_still=True)
        print('picture', sc.render.filepath, flush=True)
