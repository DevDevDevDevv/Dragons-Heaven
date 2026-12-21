"""Footprint relief for the walking mech (run inside Blender): a pressed sole with a raised, pushed-up rim.
The mesh sits on the ground; UV1 = (floor mask, rim mask). The foot points along +X."""
import bpy, math, os
import numpy as np

EXP = r'C:\Users\varga\OneDrive\Documents\Unreal Projects\MyProject\ArtCollection\Environment\Exports'


def build(name='SM_DH_Footprint', segs=72, seed=5):
    r = np.random.default_rng(seed)
    th = np.linspace(0, 2 * np.pi, segs, endpoint=False)
    # outline: longer toward the toes (+X), three toe lobes in front, a narrower heel
    def lobe(a, w):
        d = (th - a + np.pi) % (2 * np.pi) - np.pi
        return np.exp(-(d / w) ** 2)
    # a three-clawed machine foot: long centre toe, two splayed side toes, a short heel spur
    rad = 0.36 + 0.52 * lobe(0.0, 0.20) + 0.42 * lobe(0.62, 0.19) + 0.42 * lobe(-0.62, 0.19) + 0.20 * lobe(np.pi, 0.45)
    rad = rad * (1 + 0.04 * (r.random(segs) - 0.5))
    wid = 0.95
    # radial profile: (fraction of the outline radius, height in metres, floor mask, rim mask)
    prof = [(0.00, 0.012, 1.0, 0.0), (0.45, 0.012, 1.0, 0.0), (0.80, 0.014, 1.0, 0.0), (0.90, 0.040, 0.4, 0.6), (1.00, 0.075, 0.0, 1.0),
            (1.14, 0.045, 0.0, 0.7), (1.30, 0.014, 0.0, 0.3), (1.44, -0.02, 0.0, 0.0)]
    verts, uv0, uv1, uv2 = [(0.0, 0.0, prof[0][1])], [(0.5, 0.5)], [(1.0, 0.0)], [(prof[0][1] * 10.0, 0.0)]
    for (u, z, fm, rm) in prof[1:]:
        lump = 1 + (0.10 * (r.random(segs) - 0.5) if u >= 1.0 else 0.0)        # the pushed-up sand is uneven
        for j in range(segs):
            x = math.cos(th[j]) * rad[j] * u
            y = math.sin(th[j]) * rad[j] * u * wid
            zz = z * (lump[j] if not np.isscalar(lump) else 1.0)
            verts.append((x, y, zz))
            uv0.append((0.5 + x * 0.4, 0.5 + y * 0.4))
            uv1.append((fm, rm))
            uv2.append((max(zz, 0.0) * 10.0, u / 1.44))           # height (decimetres) for the wind fill-in, and distance out from the sole
    faces = []
    for j in range(segs):
        faces.append((0, 1 + j, 1 + (j + 1) % segs))
    for k in range(len(prof) - 2):
        a0 = 1 + k * segs
        b0 = a0 + segs
        for j in range(segs):
            j2 = (j + 1) % segs
            faces.append((a0 + j, b0 + j, b0 + j2, a0 + j2))
    if name in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)
    me = bpy.data.meshes.new(name)
    V = np.array(verts, np.float32)
    V[:, 1] *= -1.0
    me.from_pydata([tuple(v) for v in V], [], [tuple(reversed(f)) for f in faces])
    me.update()
    for k, uv in enumerate((uv0, uv1, uv2)):
        layer = me.uv_layers.new(name='UV%d' % k)
        for l in me.loops:
            layer.data[l.index].uv = uv[l.vertex_index]
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(EXP, name + '.fbx'), use_selection=True, object_types={'MESH'}, mesh_smooth_type='FACE',
                             use_mesh_modifiers=False, bake_space_transform=True, add_leaf_bones=False, bake_anim=False, use_tspace=False)
    # check the face winding points up
    up = sum(1 for p in me.polygons if p.normal.z > 0)
    open(os.path.join(os.path.dirname(EXP), 'track_log.txt'), 'w').write('verts %d faces %d up %d\n' % (len(me.vertices), len(me.polygons), up))


build()
