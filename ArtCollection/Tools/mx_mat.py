"""mx_mat.py : the two things every crewed mech needs beyond the painted atlases: canopy glass, and the graphics card for rendering"""
import bpy


def bsdf(m):
    return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')


def glass(name, color=(.52, .245, .055), alpha=.40):
    """tinted armoured glass: see-through enough to show the pilot, dark enough to read as glass"""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = bsdf(m)
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = .09
    b.inputs['Alpha'].default_value = alpha
    b.inputs['Specular IOR Level'].default_value = .75
    if 'Coat Weight' in b.inputs:
        b.inputs['Coat Weight'].default_value = .6
        b.inputs['Coat Roughness'].default_value = .04
    m.use_backface_culling = False
    try:
        m.surface_render_method = 'BLENDED'
        m.use_transparency_overlap = False
    except AttributeError:
        pass
    m.diffuse_color = (*color, .5)
    return m


def gpu():
    """Cycles on the graphics card if this machine lets us, else on the processor"""
    sc = bpy.context.scene
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences
        for kind in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL'):
            try:
                pr.compute_device_type = kind
            except TypeError:
                continue
            pr.get_devices()
            dv = [d for d in pr.devices if d.type == kind]
            if dv:
                for d in pr.devices:
                    d.use = d.type == kind
                sc.cycles.device = 'GPU'
                return f'GPU {kind}: ' + ', '.join(d.name for d in dv)
    except Exception as e:
        print('gpu', e)
    sc.cycles.device = 'CPU'
    return 'CPU'
