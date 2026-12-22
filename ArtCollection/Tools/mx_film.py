"""mx_film.py -- "<prefix> [width,height] [samples] [first,last] [step]" : films the pilot getting in and out of a finished mech.

With a step of 2 the film keeps its speed at half the frame rate; a step of 30 or more writes test stills to %TEMP%\\dh_film instead.
Opens the packed .blend, looks from where the '12_entry_sequence' picture looks, and writes one MP4 with the entry and then the exit.
EEVEE, so a frame takes about a second. The .blend itself is not changed."""
import sys, os, importlib, time
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import bpy
import tk_look as tl, mx_anim as ma
a = sys.argv[sys.argv.index('--') + 1:]
pre = a[0]
w, h = map(int, a[1].split(',')) if len(a) > 1 else (1080, 1080)
spp = int(a[2]) if len(a) > 2 else 16
MD, SH = importlib.import_module(pre + '_model'), importlib.import_module(pre + '_shots')
NAME, SHORT = MD.NAME, MD.SHORT
out = os.path.join(os.path.dirname(W), 'Presentation', 'Mecha', NAME)
bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.dirname(W), 'Mecha', 'Blender', NAME + '.blend'))
sc = bpy.context.scene
c = next(q for n, q in SH.SHOTS.items() if 'entry_sequence' in n)['cam']
assert c[0] == 'o', c
tl.camera(c[1], c[2], c[3:6], c[6])
r = sc.render
for e in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
    try:
        r.engine = e
        break
    except TypeError:
        pass
ee = sc.eevee
for k, v in dict(taa_render_samples=spp, use_raytracing=False, use_shadows=True, shadow_ray_count=1, shadow_step_count=6, use_fast_gi=True, gi_distance=3.0).items():
    if hasattr(ee, k):
        try:
            setattr(ee, k, v)
        except Exception as x:
            print('eevee', k, x)
sc.view_settings.exposure = .3
r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
r.fps = ma.FPS
r.use_persistent_data = True
if len(a) > 3:
    sc.frame_start, sc.frame_end = map(int, a[3].split(','))
if len(a) > 4:
    sc.frame_step = int(a[4])
TEST = sc.frame_step >= 30
s = r.image_settings
if TEST:
    s.file_format = 'PNG'
    r.filepath = os.path.join(os.environ['TEMP'], 'dh_film', SHORT + '_')
else:
    if hasattr(s, 'media_type'):
        s.media_type = 'VIDEO'
    r.fps = ma.FPS // sc.frame_step
    s.file_format = 'FFMPEG'
    f = r.ffmpeg
    f.format, f.codec, f.constant_rate_factor, f.gopsize = 'MPEG4', 'H264', 'HIGH', 30
    f.audio_codec = 'NONE'
    r.filepath = os.path.join(out, f'{NAME}_13_entry_and_exit.mp4')
    r.use_file_extension = False
t0 = time.time()
bpy.ops.render.render(animation=True)
n = (sc.frame_end - sc.frame_start) // sc.frame_step + 1
print('FILM', r.filepath, r.engine, sc.frame_start, sc.frame_end, n, 'frames', round(time.time() - t0), 's', '' if TEST else str(round(os.path.getsize(r.filepath) / 1e6, 1)) + ' MB')
