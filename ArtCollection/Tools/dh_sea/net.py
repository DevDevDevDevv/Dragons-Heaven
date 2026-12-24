"""The net the sea is drawn on: a disc of rings, one kilometre in radius, flat. sea.hlsl spreads it from under the eye to the horizon.
    sh ArtCollection/Tools/dh_wear/run.sh ../dh_sea/net.py meshes"""
import os, sys, math
import bpy, numpy as np

EXP = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Environment', 'Sea', 'Exports'))


def net(name, na, nr):
    a = np.arange(na) / na * math.tau
    t = np.arange(nr + 1) / nr * 1000.
    V = np.empty((nr + 1, na, 3)); V[..., 0] = np.outer(t, np.cos(a)); V[..., 1] = np.outer(t, np.sin(a)); V[..., 2] = 0
    V[0] *= 0; V[0, :, 0] = .01 * np.cos(a); V[0, :, 1] = .01 * np.sin(a)                    # the middle stays open by a centimetre, or its corners fall together
    j, i = np.mgrid[0:nr, 0:na]; k = (i + 1) % na
    F = np.stack([j * na + i, (j + 1) * na + i, (j + 1) * na + k, j * na + k], -1).reshape(-1, 4)
    me = bpy.data.meshes.new(name); me.from_pydata(V.reshape(-1, 3).tolist(), [], F.tolist()); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    me.materials.append(bpy.data.materials.get('M_DH_Sea') or bpy.data.materials.new('M_DH_Sea')); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.uv_layers.new(name='UVMap')
    os.makedirs(EXP, exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(EXP, name + '.fbx'), use_selection=True, object_types={'MESH'}, mesh_smooth_type='FACE', bake_space_transform=True, add_leaf_bones=False, bake_anim=False, use_tspace=False)
    print('NET', name, len(me.polygons) * 2, 'tris')


for o in list(bpy.data.objects): bpy.data.objects.remove(o)
net('SM_DH_SeaNet', 384, 300)
net('SM_DH_SeaNetWide', 192, 150)
