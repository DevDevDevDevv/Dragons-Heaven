"""wp_build.py : a weapon through the character's assembly line (av_build.py): the same kit, the same painter, no skeleton.
  -- look <workdir> <out.png> <w> <h> <spp> "az,el,x,y,z,scale[;...]"    textured studio pictures
  -- pack <workdir> <texture size>                                      game files: textures, .blend, one FBX with the grip at its origin
Paint first with: av_tex.py -- <workdir> <size> wp_build
In the FBX the weapon lies as the hand holds it: the right hand's grip at the origin, the shaft along +Z towards the head, the beak
towards +X."""
import sys, os, pickle
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import av_build as AB
AB.NAME, AB.SHORT = 'Weapon01_SalvageHook', 'SalvageHook'
AB.SLOTS = ['Head', 'Shaft']
AB.ATLAS = dict(Head='A', Shaft='B')
AB.MODS = ('wp_hook',)
AB.slot = lambda p: 'Head' if p.atlas == 'A' else 'Shaft'
AB.CLIPS = False
AB.PAINT = 'wp_paint.py'
AB.MORPHS = []


def pack(wd, size):
    import bpy, numpy as np
    import mkblend as mb, mkgame as mg, tk_look as tl
    import wp_hook as WH
    UV = pickle.load(open(os.path.join(wd, 'uv.pkl'), 'rb'))
    TD = os.path.join(wd, 'tex')
    ROOT = os.path.join(os.path.dirname(W), 'Weapons')
    for d in ('Textures', 'Blender', 'Exports', 'Renders'):
        os.makedirs(os.path.join(ROOT, d), exist_ok=True)
    T = {k: {q: os.path.join(ROOT, 'Textures', f'{AB.NAME}_{k}_{q}.png') for q in ('BaseColor', 'ORM', 'Normal')} for k in 'AB'}
    for k in 'AB':
        for q, s in (('BaseColor', 'base'), ('ORM', 'orm'), ('Normal', 'normal')):
            mg.reduce(f'{TD}/{k}_{s}.png', T[k][q], size, q == 'BaseColor')
    mb.reset()
    P = AB.parts()
    for p in P:
        p.V = p.V - np.array((0, 0, WH.GRIP))
    ms = AB.materials(T)

    def make(name, k):
        ob = AB.mesh(P, UV, name, None, k)
        ob.shape_key_clear()
        ob.vertex_groups.clear()
        for m in ms:
            ob.data.materials.append(m)
        return ob
    ob = make('SM_' + AB.SHORT, 1.)
    AB.say('tris', len(ob.data.polygons))
    tl.studio('hero')
    tl.camera(-28, 5, (0, 0, .5), 2.1)
    path = os.path.join(ROOT, 'Blender', AB.NAME + '.blend')
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile()
    if os.path.exists(path + '1'):
        os.remove(path + '1')
    AB.say('saved', path)
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.scale_length = 'METRIC', .01
    ob.hide_render = True
    x = make('SM_' + AB.SHORT + '_x', 100.)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    x.select_set(True)
    bpy.context.view_layer.objects.active = x
    f = os.path.join(ROOT, 'Exports', f'SM_{AB.SHORT}.fbx')
    bpy.ops.export_scene.fbx(filepath=f, use_selection=True, path_mode='STRIP', apply_unit_scale=True, global_scale=1., object_types={'MESH'}, bake_anim=False,
                             mesh_smooth_type='FACE', use_tspace=False)
    AB.say('FBX', os.path.basename(f), round(os.path.getsize(f) / 1e3), 'kB')


if __name__ == '__main__' and '--' in sys.argv:
    a = sys.argv[sys.argv.index('--') + 1:]
    if a[0] == 'pack':
        pack(a[1], int(a[2]))
    else:
        AB.main(a)
