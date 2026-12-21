"""Dragon's Heaven desert: sand drifts that pile up against rocks and wrecks (run inside Blender).
The drift is modelled in a wind frame: +X is downwind, the obstacle sits at the origin.
SM_DH_Drift_Tail  : shadow drift, a ridge that tapers downwind behind an obstacle.
SM_DH_Drift_Ramp  : windward ramp, a low apron banked against the upwind face.
UV0 planar metres, UV1 = (slip face, crest), UV2 = (hardpan, windward): the same data the terrain sand material reads.
"""
import bpy, math, os
import numpy as np

EXP = r'C:\Users\varga\OneDrive\Documents\Unreal Projects\MyProject\ArtCollection\Environment\Exports'
os.makedirs(EXP, exist_ok=True)


def new_mesh(name, verts, quads, uvs):
    if name in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(verts))
    me.vertices.foreach_set('co', np.asarray(verts, np.float32).ravel())
    loops = np.asarray(quads, np.int32).ravel()
    me.loops.add(len(loops))
    me.loops.foreach_set('vertex_index', loops)
    me.polygons.add(len(quads))
    me.polygons.foreach_set('loop_start', np.arange(len(quads), dtype=np.int32) * 4)
    me.polygons.foreach_set('loop_total', np.full(len(quads), 4, np.int32))
    me.update(calc_edges=True)
    me.validate()
    for k, uv in enumerate(uvs):
        layer = me.uv_layers.new(name='UV%d' % k)
        layer.data.foreach_set('uv', np.asarray(uv, np.float32)[loops].ravel())
    me.polygons.foreach_set('use_smooth', np.full(len(quads), True, bool))
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def grid(name, U, V, Z, slip, crest, windward):
    nu, nv = U.shape
    verts = np.stack([U, -V, Z], -1).reshape(-1, 3)
    idx = np.arange(nu * nv).reshape(nu, nv)
    q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    v0, v1, v2 = verts[q[0, 0]], verts[q[0, 1]], verts[q[0, 2]]
    if np.cross(v1 - v0, v2 - v0)[2] < 0:
        q = q[:, ::-1]
    uv0 = np.stack([U, V], -1).reshape(-1, 2)
    uv1 = np.stack([slip, crest], -1).reshape(-1, 2)
    uv2 = np.stack([np.zeros_like(U), windward], -1).reshape(-1, 2)
    return new_mesh(name, verts, q, [uv0, uv1, uv2])


def tail():
    """Unit shadow drift: head at x=0 (about 1 wide, 1 high), tail to x=3.2."""
    u = np.linspace(-0.7, 3.2, 44)
    t = np.linspace(-1.0, 1.0, 21)
    Ug, T = np.meshgrid(u, t, indexing='ij')
    up = np.clip(-Ug / 0.7, 0, 1)
    dn = np.clip(Ug / 3.2, 0, 1)
    width = np.where(Ug < 0, np.sqrt(np.clip(1 - up ** 2, 0, 1)), (1 - dn) ** 0.75) * 1.0 + 0.02
    V = T * width
    # the ridge wanders a little so the crest line is not ruler straight
    wob = 0.10 * np.sin(Ug * 2.1 + 0.6) * dn
    V = V + wob * (1 - np.abs(T))
    H = np.where(Ug < 0, 1 - up ** 1.8, (1 - dn) ** 1.25)
    a = np.abs(T)
    # asymmetric cross-section: gentle on one flank, a steeper slip face on the other
    prof = np.where(T < 0, (1 - a) ** 1.35, (1 - a) ** 0.85)
    Z = H * prof
    # sink the rim so the drift merges with uneven ground
    rim = np.clip((a - 0.82) / 0.18, 0, 1)
    Z = Z - 0.22 * rim - 0.02
    slip = np.clip((T > 0) * (1 - a) * 2.2 * H, 0, 1) * 0.4
    crest = np.clip(1 - a * 7.0, 0, 1) * np.clip(H * 1.6, 0, 1)
    windward = np.clip(0.5 + up * 0.5, 0, 1)
    return grid('SM_DH_Drift_Tail', Ug, V, Z, slip, crest, windward)


def ramp():
    """Unit windward apron: a crescent bank with its high edge at x=0, feathering out to x=-1.6."""
    u = np.linspace(-1.7, 0.25, 26)
    t = np.linspace(-1.0, 1.0, 25)
    Ug, T = np.meshgrid(u, t, indexing='ij')
    a = np.abs(T)
    r = np.clip(-Ug / 1.7, 0, 1)
    V = T * (1.35 - 0.25 * r)
    # crescent: the bank wraps around the sides of the obstacle
    Ux = Ug + 0.55 * a ** 2
    rise = (1 - r) ** 1.6
    Z = rise * (1 - a ** 2.2) * np.clip((0.25 - Ug) / 0.25, 0, 1) ** 0.5
    rim = np.maximum(np.clip((a - 0.85) / 0.15, 0, 1), np.clip((r - 0.85) / 0.15, 0, 1))
    Z = Z - 0.2 * rim - 0.02
    crest = np.clip(1 - np.abs(Ug + 0.02) * 9.0, 0, 1) * (1 - a ** 2)
    slip = np.zeros_like(Ug)
    windward = np.full_like(Ug, 0.9)
    return grid('SM_DH_Drift_Ramp', Ux, V, Z, slip, crest, windward)


def run():
    obs = [tail(), ramp()]
    for ob in obs:
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        path = os.path.join(EXP, ob.name + '.fbx')
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, mesh_smooth_type='FACE',
                                 use_mesh_modifiers=False, bake_space_transform=True, add_leaf_bones=False,
                                 bake_anim=False, use_tspace=False)
    return [o.name for o in obs]


if __name__ == '__main__':
    run()
