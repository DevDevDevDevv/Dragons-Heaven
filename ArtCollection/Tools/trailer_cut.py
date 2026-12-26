"""run.ps1 trailer_cut.py "roll <scene> [first] [last]"   the pictures dh_trailer.py took as one film of high quality: Saved/Films/roll/<scene>.mp4
run.ps1 trailer_cut.py "cut <name>"                     a trailer from those films, after ArtCollection/Tools/trailer/<name>.json, with the sound
                                                        Saved/Films/roll/<name>.wav if there is one: Saved/Films/<name>.mp4
The list: {"fps": 30, "shots": [{"film": "side", "from": 1.0, "secs": 2.5, "in": 0.4, "out": 0, "speed": 1}, {"black": 0.8, "title": "...", "size": 90}, ...]}"""
import glob, json, os, sys
import bpy
a = sys.argv[sys.argv.index('--') + 1:]
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROLL, W, H = os.path.join(root, 'Saved', 'Films', 'roll'), 1920, 804
os.makedirs(ROLL, exist_ok=True)
sc = bpy.context.scene
r = sc.render
r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = W, H, 100, 30
sc.view_settings.view_transform = 'Standard'
ed = sc.sequence_editor_create()
S = ed.strips if hasattr(ed, 'strips') else ed.sequences


def write(path, frames, rate, sound):
    sc.frame_start, sc.frame_end = 1, frames
    r.use_sequencer = True
    s = r.image_settings
    if hasattr(s, 'media_type'):
        s.media_type = 'VIDEO'
    s.file_format = 'FFMPEG'
    f = r.ffmpeg
    f.format, f.codec, f.constant_rate_factor, f.gopsize = 'MPEG4', 'H264', rate, 15 if not sound else 90
    f.audio_codec, f.audio_bitrate = ('AAC', 192) if sound else ('NONE', 128)
    r.filepath, r.use_file_extension = path, False
    bpy.ops.render.render(animation=True)
    print('FILM', path, frames, 'pictures', round(os.path.getsize(path) / 1e6, 2), 'MB')


def clean(s, by=8):
    """the last two columns on the right and the last line below are coloured noise in every picture the editor hands out: the picture is drawn 8 points wider and pushed over the right and the lower edge"""
    k = r.resolution_x / (r.resolution_x - by)
    s.transform.scale_x *= k
    s.transform.scale_y *= k
    s.transform.offset_x += by / 2 * k
    s.transform.offset_y -= r.resolution_y * (k - 1) / 2


def roll(k, first=0, last=None):
    pics = sorted(glob.glob(os.path.join(root, 'Saved', 'Screenshots', 'WindowsEditor', 'tr_%s_[0-9]*.png' % k)))
    size = [os.path.getsize(q) for q in pics]
    dims = bpy.data.images.load(pics[len(pics) // 2]).size[:]
    # now and then a picture shows the editor's own window instead of the game: found by its shape or by being much smaller than those beside it
    bad = []
    for i in range(1, len(pics)):
        with open(pics[i], 'rb') as f:
            head = f.read(24)
        wh = int.from_bytes(head[16:20], 'big'), int.from_bytes(head[20:24], 'big')
        near = sorted(size[max(i - 6, 0):i + 7])
        if wh != tuple(dims) or size[i] < near[len(near) // 2] * .6:
            bad.append(i)
            pics[i] = pics[i - 1]
    r.resolution_x, r.resolution_y = dims[0] // 2 * 2, dims[1] // 2 * 2
    print(k, len(pics), 'pictures', tuple(dims), 'of the editor, left out:', bad)
    pics = pics[first:last]
    s = S.new_image('p', pics[0], 1, 1, fit_method='FILL')
    for q in pics[1:]:
        s.elements.append(os.path.basename(q))
    clean(s)
    write(os.path.join(ROLL, k + '.mp4'), len(pics), 'HIGH', False)


def cut(name, share=False):
    """share: a smaller file beside it, <name>_small.mp4, for the project folder (20 MB is the most it takes)"""
    J = json.load(open(os.path.join(root, 'ArtCollection', 'Tools', 'trailer', name + '.json'), encoding='utf-8'))
    r.resolution_x, r.resolution_y = J.get('size', (W, H))             # "size": [1920, 1080] for the takes that are 16 to 9
    at = 1
    for i, q in enumerate(J['shots']):
        n = round(q.get('secs', q.get('black', 1)) * 30)
        if 'film' in q:
            s = S.new_movie('s%d' % i, os.path.join(ROLL, q['film'] + '.mp4'), 1, 1, fit_method='FILL')
            a0 = round(q.get('from', 0) * 30)
            s.frame_start = at - a0
            s.frame_final_start, s.frame_final_end = at, at + n
            if s.frame_final_duration != n or a0 + n > s.frame_duration:
                print('WRONG', q, s.frame_final_duration, s.frame_duration)
            for p in q.get('drop', []):                                # "drop": single pictures of the take (counted from 0) in which dust covers the whole lens: the one before stands in for them
                if a0 < p < a0 + n:
                    d = S.new_movie('d%d_%d' % (i, p), os.path.join(ROLL, q['film'] + '.mp4'), 5, 1, fit_method='FILL')
                    d.frame_start = at + p - a0 - (p - 1)
                    d.frame_final_start, d.frame_final_end = at + p - a0, at + p - a0 + 1
                    clean(d)
            clean(s)
            if q.get('zoom'):
                s.transform.scale_x *= q['zoom']
                s.transform.scale_y *= q['zoom']
            if q.get('push'):                                          # a slow way in, begun before the cut and going on after it: [size at the start, at the end]
                x0, y0 = s.transform.scale_x, s.transform.scale_y
                for fr, v in ((at - 15, q['push'][0]), (at + n + 15, q['push'][1])):
                    s.transform.scale_x, s.transform.scale_y = x0 * v, y0 * v
                    for w in ('scale_x', 'scale_y'):
                        s.transform.keyframe_insert(w, frame=fr)
        else:
            s = S.new_effect('s%d' % i, 'COLOR', 1, at, length=n) if 'length' in [p.identifier for p in S.bl_rna.functions['new_effect'].parameters] else S.new_effect('s%d' % i, 'COLOR', 1, at, frame_end=at + n)
            s.color = q.get('color', (0, 0, 0))
        for key, there in (('in', at), ('out', at + n)):
            m = round(q.get(key, 0) * 30)
            if m:
                s.blend_type = 'ALPHA_OVER'
                for fr, v in ((there, 0.), (there + (m if key == 'in' else -m), 1.)):
                    s.blend_alpha = v
                    s.keyframe_insert('blend_alpha', frame=fr)
        for c_, (pic, wide) in enumerate(q.get('cards', [])):
            c = S.new_image('c%d_%d' % (i, c_), os.path.join(root, pic), 2 + c_, at, fit_method='FILL')
            c.frame_final_duration = n
            c.transform.scale_x *= wide
            c.transform.scale_y *= wide
            c.blend_type = 'ALPHA_OVER'
            for fr, v in ((at + 6 * c_, 0.), (at + 6 * c_ + 5, 1.), (at + n - 20, 1.), (at + n - 1, 0.)):
                c.blend_alpha = v
                c.keyframe_insert('blend_alpha', frame=fr)
        if q.get('title'):
            kw = dict(name='t%d' % i, type='TEXT', channel=6, frame_start=at)
            try:
                t = S.new_effect(length=n, **kw)
            except TypeError:
                t = S.new_effect(frame_end=at + n, **kw)
            t.text, t.font_size, t.color = q['title'], q.get('size', 90), (.96, .90, .76, 1)
            if J.get('font'):
                t.font = bpy.data.fonts.load(J['font'])
            t.location = q.get('at', (.5, .5))
            for k_, v_ in (('anchor_x', 'CENTER'), ('anchor_y', 'CENTER'), ('alignment_x', 'CENTER')):
                if hasattr(t, k_):
                    setattr(t, k_, v_)
            t.blend_type = 'ALPHA_OVER'
            for fr, v in ((at, 0.), (at + 12, 1.), (at + n - 12, 1.), (at + n, 0.)):
                t.blend_alpha = v
                t.keyframe_insert('blend_alpha', frame=fr)
        at += n
    wav = os.path.join(ROLL, name + '.wav')
    if os.path.exists(wav):
        t = S.new_sound('sound', wav, 8, 1)
        t.frame_final_duration = min(t.frame_final_duration, at - 1)
    if share:
        r.resolution_percentage = J.get('small', 75)
    write(os.path.join(root, 'Saved', 'Films', name + ('_small' if share else '') + '.mp4'), at - 1, J.get('small_rate', 'LOW') if share else J.get('rate', 'HIGH'), os.path.exists(wav))


if a[0] == 'roll':
    roll(a[1], *(int(q) for q in a[2:4]))
else:
    cut(a[1], 'small' in a[2:])
