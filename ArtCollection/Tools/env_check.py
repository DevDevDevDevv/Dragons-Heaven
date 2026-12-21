import bpy, sys, platform
print("PY", sys.version)
print("BLENDER", bpy.app.version_string, bpy.app.background)
print("ENGINES", [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items])
try:
    p = bpy.context.preferences.addons["cycles"].preferences
    for t in ("ONEAPI","CUDA","OPTIX","HIP"):
        try:
            p.compute_device_type = t
            p.get_devices()
            print("CYCLES", t, [(d.name,d.type) for d in p.devices])
        except Exception as e:
            print("CYCLES", t, "n/a", e)
except Exception as e:
    print("cycles prefs", e)
import addon_utils
print("ADDONS", [m.__name__ for m in addon_utils.modules() if addon_utils.check(m.__name__)[1]])
try:
    import numpy; print("NUMPY", numpy.__version__)
except Exception as e: print("numpy", e)
for m in ("PIL","scipy","cv2","trimesh"):
    try:
        mod=__import__(m); print(m, getattr(mod,"__version__","?"))
    except Exception as e: print(m,"missing")
