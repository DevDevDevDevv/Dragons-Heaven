"""run.ps1 cf_film.py "<scene> [first] [last] [sound later by so many pictures]" : the pictures dh_clash_film.py took, as one small mp4 with its sound (Saved/Films/clash_<scene>.mp4).
The small counter of pictures a second is covered with the sky beside it: it would count how fast the pictures were written, not the game."""
import sys, os, glob
import bpy
a = sys.argv[sys.argv.index('--') + 1:]
k = a[0]
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
parts = [sorted(glob.glob(os.path.join(root, 'Saved', 'Screenshots', 'WindowsEditor', 'film_%s_*.png' % q))) for q in k]      # 'cde': three scenes, one after the other
pics = sum(parts, [])
first, last = int(a[1]) if len(a) > 1 else 0, int(a[2]) if len(a) > 2 else len(pics)
# now and then a picture shows the editor's own window instead of the game, much smaller than those beside it: the one before stands in for it
size = [os.path.getsize(q) for q in pics]
bad, good = [], size[:1]
for i in range(1, len(pics)):
    # up to four of them in a row, and then the size is back where it was
    back = any(q > size[i] + 250000 for q in size[i + 1:i + 5])
    if size[i] < good[-1] - 250000 and back:
        bad.append(i)
    else:
        good.append(size[i])
for i in bad:
    pics[i] = pics[i - 1]
print('of the editor, left out:', bad)
pics = pics[first:last]
wavs = [os.path.join(root, 'Saved', 'BouncedWavFiles', 'sound', 'film_%s.wav' % q) for q in k]
wav = wavs[0]
out = os.path.join(root, 'Saved', 'Films')
os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
r = sc.render
W, H = bpy.data.images.load(pics[0]).size
r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 720, 100
r.fps, sc.frame_start, sc.frame_end = 30, 1, len(pics)
sc.view_settings.view_transform = 'Standard'
ed = sc.sequence_editor_create()
S = ed.strips if hasattr(ed, 'strips') else ed.sequences
z = 1280 / W


def strip(ch):
    s = S.new_image('p%d' % ch, pics[0], ch, 1, fit_method='ORIGINAL')
    for q in pics[1:]:
        s.elements.append(os.path.basename(q))
    s.transform.scale_x = s.transform.scale_y = z
    s.transform.offset_y = -(H * z - 720) / 2        # the bottom is kept
    s.blend_type = 'ALPHA_OVER'
    return s


strip(1).blend_type = 'REPLACE'
c = strip(2)                                         # the piece of sky left of the counter, laid over it
w, h, top = 90, 46, 6
c.crop.min_x, c.crop.max_x = W - 2 * w, w
c.crop.max_y, c.crop.min_y = top, H - top - h
c.transform.offset_x += w * z
at = 1 - first + (int(a[3]) if len(a) > 3 else 0)
for w_, q in zip(wavs, parts):
    if os.path.exists(w_):
        t = S.new_sound(os.path.basename(w_), w_, 3, at)
        t.frame_final_duration = min(t.frame_final_duration, len(q))
    at += len(q)
r.use_sequencer = True
s = r.image_settings
if hasattr(s, 'media_type'):
    s.media_type = 'VIDEO'
s.file_format = 'FFMPEG'
f = r.ffmpeg
f.format, f.codec, f.constant_rate_factor, f.gopsize = 'MPEG4', 'H264', 'MEDIUM', 30
f.audio_codec, f.audio_bitrate = ('AAC', 128) if os.path.exists(wav) else ('NONE', 128)
r.filepath = os.path.join(out, 'clash_%s.mp4' % k)
r.use_file_extension = False
bpy.ops.render.render(animation=True)
print('FILM', r.filepath, len(pics), 'pictures', round(os.path.getsize(r.filepath) / 1e6, 2), 'MB', 'with sound' if os.path.exists(wav) else 'silent')
