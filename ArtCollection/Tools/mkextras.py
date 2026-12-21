"""mkextras.py [out root] : the two source files a studio keeps beside the game asset.
/Blender/<name>_master.blend : the full-detail model the textures were baked from, with its painted look
/Rigs/<name>_rig.blend       : the animator's rig (foot controls, knee poles, self-aiming hydraulics) on the middle detail level, every clip keyed on the controls"""
import sys, os, time, pickle
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy, numpy as np
import mkblend as mb, mkgame as mg, tk_look as tl, tk_rig, tk_pose as tp, tk_anim as ta, tk_yield as ty, tk_clips
from tk_model import make
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ROOT = a[0] if a and a[0] != '-' else r'C:\Users\varga\OneDrive\Documents\Unreal Projects\MyProject\ArtCollection'
NAME, SHORT = 'Mech01_Tollkeeper', 'Tollkeeper'
TEX = os.path.join(ROOT, 'Mecha', 'Textures')
t0 = time.time()


def save(path):
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile()
    if os.path.exists(path + '1'):
        os.remove(path + '1')
    print('EXTRA SAVED', path, round(os.path.getsize(path) / 1e6, 1), 'MB', round(time.time() - t0), 's', flush=True)


def shade():
    for scr in bpy.data.screens:
        for ar in scr.areas:
            for sp in ar.spaces:
                if sp.type == 'VIEW_3D':
                    sp.shading.type = 'MATERIAL'


# ---- animator's rig
mb.reset()
D = pickle.load(open(os.path.join(W, 'layout.pkl'), 'rb'))
m = make('LOD1')
m.chart_k = D['chart_k']
rig = tk_rig.make_armature(SHORT + '_rig')
objs = mb.build(m, tex=4096, pad_px=4, layout=D['layout'], armature=rig)
T = {k: {q: os.path.join(TEX, f'{NAME}_LOD1_{k}_{q}.png') for q in ('BaseColor', 'ORM')} for k in 'AB'}
T['B']['Emissive'] = os.path.join(TEX, f'{NAME}_LOD1_B_Emissive.png')
mats = [mg.game_material(f'{SHORT}_Paint_rig', T['A']), mg.game_material(f'{SHORT}_Machinery_rig', T['B'])]
for o in objs.values():
    mg.assign(o, mats)
Y = ty.Yield('LOD1')
ad = rig.animation_data_create()
for k, fn in tk_clips.CLIPS.items():
    c = fn()
    act = tp.keys(rig, ta.finish(c, Y))
    tr = ad.nla_tracks.new()
    tr.name = act.name
    st = tr.strips.new(act.name, 0, act)
    st.action_slot = act.slots[0]
    tr.mute = True
tp.use(rig, bpy.data.actions['idle-loop'])
sc = bpy.context.scene
sc.frame_set(0)
sc.render.fps = 30
sc.frame_start, sc.frame_end = 0, 180
tl.studio('hero')
tl.camera(-32, 7, (0, -.1, 6.3), 14.4)
shade()
save(os.path.join(ROOT, 'Mecha', 'Rigs', NAME + '_rig.blend'))
# ---- master
bpy.ops.wm.open_mainfile(filepath=os.path.join(W, 'tk_bake.blend'))
src = os.path.join(ROOT, 'Mecha', 'Textures', 'Master')
os.makedirs(src, exist_ok=True)
import shutil
for k in 'AB':
    for q in ('base', 'orm', 'objn', 'height'):
        shutil.copyfile(os.path.join(W, 'tex', f'TK_{k}_{q}.png'), os.path.join(src, f'TK_{k}_{q}.png'))
shutil.copyfile(os.path.join(W, 'tex', 'TK_B_emit.png'), os.path.join(src, 'TK_B_emit.png'))
tl.apply([o for o in bpy.data.objects if o.type == 'MESH'], src)
tl.studio('hero')
tl.camera(-32, 7, (0, -.1, 6.3), 14.4)
shade()
save(os.path.join(ROOT, 'Mecha', 'Blender', NAME + '_master.blend'))
