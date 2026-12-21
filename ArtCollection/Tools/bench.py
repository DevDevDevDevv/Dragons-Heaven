import bpy, time, sys, os
out = sys.argv[sys.argv.index("--")+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
import math
for i in range(5):
    bpy.ops.mesh.primitive_monkey_add(location=((i-2)*2.6,0,1.2), rotation=(0,0,0))
    o=bpy.context.object; m=o.modifiers.new("s","SUBSURF"); m.levels=3; m.render_levels=4
    for p in o.data.polygons: p.use_smooth=True
bpy.ops.mesh.primitive_plane_add(size=60)
cam=bpy.data.cameras.new("c"); co=bpy.data.objects.new("c",cam); sc.collection.objects.link(co); sc.camera=co
co.location=(0,-16,4); co.rotation_euler=(math.radians(80),0,0)
l=bpy.data.lights.new("k","AREA"); l.energy=2500; l.size=6; lo=bpy.data.objects.new("k",l); sc.collection.objects.link(lo); lo.location=(-6,-8,10); lo.rotation_euler=(math.radians(45),0,math.radians(-35))
sc.render.resolution_x=1280; sc.render.resolution_y=720
print("COLOR MGMT", [v.identifier for v in sc.view_settings.bl_rna.properties["view_transform"].enum_items][:12])
for eng in ("BLENDER_WORKBENCH","BLENDER_EEVEE","CYCLES"):
    try:
        sc.render.engine=eng
        if eng=="CYCLES":
            sc.cycles.samples=32; sc.cycles.use_denoising=True; sc.cycles.device="CPU"
        if eng=="BLENDER_EEVEE":
            sc.eevee.taa_render_samples=32
        sc.render.filepath=os.path.join(out,"bench_"+eng+".png")
        t=time.time(); bpy.ops.render.render(write_still=True); print("BENCH",eng,round(time.time()-t,1),"s")
    except Exception as e: print("BENCH",eng,"FAILED",e)
