"""mkglb.py : opens the game asset's Blender file and writes the GLB (all detail levels, skeleton, every clip)"""
import sys, os, time
import bpy
ROOT = r'C:\Users\varga\OneDrive\Documents\Unreal Projects\MyProject\ArtCollection'
NAME, SHORT = 'Mech01_Tollkeeper', 'Tollkeeper'
t0 = time.time()
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, 'Mecha', 'Blender', NAME + '.blend'))
rig = bpy.data.objects[SHORT]
for c in bpy.data.collections:
    c.hide_viewport = False
    c.hide_render = False
os.makedirs(os.path.join(ROOT, 'Mecha', 'Exports'), exist_ok=True)
props = set(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
for lod, fn in (('LOD0', NAME), ('LOD1', NAME + '_LOD1'), ('LOD2', NAME + '_LOD2')):
    t1 = time.time()
    obs = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig and o.name.endswith(lod)]
    if not obs:
        continue
    for o in bpy.context.view_layer.objects:
        o.select_set(o in obs or o == rig)
    bpy.context.view_layer.objects.active = rig
    out = os.path.join(ROOT, 'Mecha', 'Exports', fn + '.glb')
    kw = dict(filepath=out, export_format='GLB', use_selection=True, export_yup=True, export_apply=False, export_animations=True, export_animation_mode='ACTIONS', export_force_sampling=True,
              export_def_bones=False, export_skins=True, export_image_format='AUTO', export_cameras=False, export_lights=False, export_extras=False, export_optimize_animation_size=True,
              export_tangents=True, export_anim_single_armature=True, export_reset_pose_bones=True, export_rest_position_armature=True, export_attributes=False)
    for k in list(kw):
        if k not in props:
            print('GLB no such option', k)
            del kw[k]
    bpy.ops.export_scene.gltf(**kw)
    print('GLB SAVED', out, round(os.path.getsize(out) / 1e6, 1), 'MB', len(obs), 'meshes', round(time.time() - t1), 's', flush=True)
