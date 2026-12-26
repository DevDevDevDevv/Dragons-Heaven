"""run.ps1 mf_still.py "<name>:<picture>,<picture> ..." : single pictures out of Saved/Films/motion_<name>.mp4, to Saved/Films/motion_<name>_<picture>.jpg"""
import os, sys
import bpy
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sc = bpy.context.scene
r = sc.render
r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 720, 100
sc.view_settings.view_transform = 'Standard'
r.image_settings.file_format, r.image_settings.quality = 'JPEG', 92
ed = sc.sequence_editor_create()
S = ed.strips if hasattr(ed, 'strips') else ed.sequences
for a in sys.argv[sys.argv.index('--') + 1:]:
    k, ns = a.split(':')
    s = S.new_movie(k, os.path.join(root, 'Saved', 'Films', 'motion_%s.mp4' % k), 1, 1)
    print(k, s.frame_duration, 'pictures in the film')
    for n in ns.split(','):
        sc.frame_set(int(n))
        r.filepath = os.path.join(root, 'Saved', 'Films', 'motion_%s_%s.jpg' % (k, n))
        bpy.ops.render.render(write_still=True)
    S.remove(s)
