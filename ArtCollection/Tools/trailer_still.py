import bpy,sys,os
a=sys.argv[sys.argv.index('--')+1:]
f,o=a[0],a[1]; n=[int(x) for x in a[2].split(',')]
sc=bpy.context.scene; r=sc.render; r.resolution_x,r.resolution_y=int(os.environ.get("SW","960")),int(os.environ.get("SH","540")); r.resolution_percentage=100
sc.view_settings.view_transform='Standard'; ed=sc.sequence_editor_create(); s=(ed.strips if hasattr(ed,'strips') else ed.sequences).new_movie('m',f,1,1,fit_method='FIT')
r.use_sequencer=True; r.image_settings.file_format='JPEG'
print('length',s.frame_duration)
for i in n:
    sc.frame_set(i); r.filepath=o+'_%04d.jpg'%i; bpy.ops.render.render(write_still=True)
