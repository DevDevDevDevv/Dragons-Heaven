"""Helpers for building the Dragon's Heaven desert environment from the MCP bridge."""
import json
import unreal

ROOT = '/Game/DragonsHeaven'
SCRATCH = r'C:\Users\varga\AppData\Local\Temp\claude\s\186225660387\scratchpad'

mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()


def tool(toolset, name, **kw):
    """Call a registered editor tool; returns the parsed return value."""
    r = unreal.ToolsetRegistry.execute_tool(toolset, name, json.dumps(kw))
    if not r.is_complete:
        raise RuntimeError('tool did not complete synchronously: %s.%s' % (toolset, name))
    err = str(r.error)
    if err:
        raise RuntimeError('%s.%s: %s' % (toolset, name, err))
    v = str(r.value)
    try:
        d = json.loads(v)
    except Exception:
        return v
    if isinstance(d, dict) and list(d.keys()) == ['returnValue']:
        return d['returnValue']
    return d


def nia(name, **kw):
    return tool('NiagaraToolsets.NiagaraToolset_System', name, **kw)


def bp(name, **kw):
    return tool('BlueprintToolsets.BlueprintDslToolset', name, **kw)


def dump(obj, fname):
    p = SCRATCH + '\\' + fname
    with open(p, 'w', encoding='utf-8') as f:
        f.write(obj if isinstance(obj, str) else json.dumps(obj, indent=1))
    return p


def load(path):
    return unreal.load_asset(path)


def save_all():
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)


# ---------------------------------------------------------------- materials
def new_material(name, folder=ROOT + '/Materials', domain=None, blend=None, shading=None, two_sided=False):
    path = folder + '/' + name
    if eal.does_asset_exist(path):
        m = load(path)
        mel.delete_all_material_expressions(m)
    else:
        m = at.create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())
    if domain is not None:
        m.set_editor_property('material_domain', domain)
    if blend is not None:
        m.set_editor_property('blend_mode', blend)
    if shading is not None:
        m.set_editor_property('shading_model', shading)
    m.set_editor_property('two_sided', two_sided)
    return m


class G:
    """Tiny material graph builder."""

    def __init__(self, mat):
        self.m = mat
        self.x = -2400
        self.y = -600

    def node(self, cls, **props):
        e = mel.create_material_expression(self.m, cls, self.x, self.y)
        self.y += 140
        if self.y > 1400:
            self.y = -600
            self.x += 260
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e

    def link(self, a, b, b_in='', a_out=''):
        if isinstance(a, tuple):
            a, a_out = a
        ok = mel.connect_material_expressions(a, a_out, b, b_in)
        if not ok:
            raise RuntimeError('link failed %s.%s -> %s.%s' % (a.get_name(), a_out, b.get_name(), b_in))
        return b

    def out(self, a, prop, a_out=''):
        if isinstance(a, tuple):
            a, a_out = a
        ok = mel.connect_material_property(a, a_out, prop)
        if not ok:
            raise RuntimeError('out failed %s -> %s' % (a.get_name(), prop))

    def const(self, v):
        return self.node(unreal.MaterialExpressionConstant, r=float(v))

    def vec(self, r, g, b, a=1.0):
        return self.node(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(r, g, b, a))

    def sp(self, name, v, group='DH'):
        return self.node(unreal.MaterialExpressionScalarParameter, parameter_name=name, default_value=float(v), group=group)

    def vp(self, name, rgba, group='DH'):
        return self.node(unreal.MaterialExpressionVectorParameter, parameter_name=name,
                         default_value=unreal.LinearColor(*rgba), group=group)

    def custom(self, code, inputs, out_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3, desc='DH'):
        """inputs: list of (name, expr or (expr, out_name))."""
        e = self.node(unreal.MaterialExpressionCustom, code=code, output_type=out_type, description=desc)
        ci = []
        for n, _ in inputs:
            i = unreal.CustomInput()
            i.set_editor_property('input_name', n)
            ci.append(i)
        e.set_editor_property('inputs', ci)
        for n, src in inputs:
            self.link(src, e, n)
        return e

    def done(self):
        mel.layout_material_expressions(self.m)
        mel.recompile_material(self.m)
        eal.save_loaded_asset(self.m)
        return self.m


def mi(name, parent, folder=ROOT + '/Materials', scalars=None, vectors=None, textures=None):
    path = folder + '/' + name
    if eal.does_asset_exist(path):
        inst = load(path)
    else:
        inst = at.create_asset(name, folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(inst, parent)
    for k, v in (scalars or {}).items():
        mel.set_material_instance_scalar_parameter_value(inst, k, float(v))
    for k, v in (vectors or {}).items():
        mel.set_material_instance_vector_parameter_value(inst, k, unreal.LinearColor(*v))
    for k, v in (textures or {}).items():
        mel.set_material_instance_texture_parameter_value(inst, k, v)
    mel.update_material_instance(inst)
    eal.save_loaded_asset(inst)
    return inst


# ---------------------------------------------------------------- import
def import_file(src, dest, name=None, options=None):
    t = unreal.AssetImportTask()
    t.filename = src
    t.destination_path = dest
    if name:
        t.destination_name = name
    t.automated = True
    t.replace_existing = True
    t.save = True
    if options is not None:
        t.options = options
    at.import_asset_tasks([t])
    return list(t.get_editor_property('imported_object_paths'))


def import_texture(src, dest=ROOT + '/Textures', name=None, srgb=True, compression=None, lod_group=None):
    paths = import_file(src, dest, name)
    tex = load(paths[0]) if paths else None
    if tex:
        tex.set_editor_property('srgb', srgb)
        if compression is not None:
            tex.set_editor_property('compression_settings', compression)
        eal.save_loaded_asset(tex)
    return tex


def actors(label_prefix=None):
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    out = sub.get_all_level_actors()
    if label_prefix:
        out = [a for a in out if a.get_actor_label().startswith(label_prefix)]
    return out


def spawn(cls, loc=(0, 0, 0), rot=(0, 0, 0), label=None, folder=None):
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    a = sub.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(rot[0], rot[1], rot[2]))
    if label:
        a.set_actor_label(label)
    if folder:
        a.set_folder_path(folder)
    return a


def find(label):
    for a in actors():
        if a.get_actor_label() == label:
            return a
    return None
