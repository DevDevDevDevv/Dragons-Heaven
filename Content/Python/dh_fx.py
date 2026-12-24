"""Niagara systems for the Dragon's Heaven desert: wind-blown sand, spindrift, sandstorm, footsteps, impacts.

Built through the editor's Niagara toolset so every system is a normal, editable Niagara asset.
"""
import json
import unreal
from dhkit import *

FX = ROOT + '/FX'
T_EMIT = '/Niagara/DefaultAssets/Templates/Emitters/'
NF = '/Script/Niagara.NiagaraFloat'
NB = '/Script/Niagara.NiagaraBool'
NI = '/Script/Niagara.NiagaraInt32'
V3 = '/Script/CoreUObject.Vector3f'
V2 = '/Script/CoreUObject.Vector2f'
LC = '/Script/CoreUObject.LinearColor'
ENUM = '/Script/NiagaraEditor.NiagaraExt_StackInputData_Enum'
LINK = '/Script/NiagaraEditor.NiagaraExt_StackInputData_Linked'
DYN = '/Script/NiagaraEditor.NiagaraExt_StackInputData_DynamicInput'
DI = '/Script/NiagaraEditor.NiagaraExt_StackInputData_DataInterface'
NAMESPACES = ('User', 'Particles', 'Emitter', 'Engine', 'System', 'Transient', 'StackContext')


def val(struct, value):
    return {'struct': {'refPath': struct}, 'value': value}


def F(v):
    return val(NF, {'value': float(v)})


def B(v):
    return val(NB, {'value': -1 if v else 0})


def Vec(x, y, z):
    return val(V3, {'x': float(x), 'y': float(y), 'z': float(z)})


def Col(r, g, b, a=1.0):
    return val(LC, {'r': float(r), 'g': float(g), 'b': float(b), 'a': float(a)})


def Link(name, type_path=NF):
    return val(LINK, {'linkedVariable': {'name': name, 'type': {'classStructOrEnum': {'refPath': type_path}, 'bIsStatic': False}}})


def Dyn(asset):
    return val(DYN, {'dynamicInputAsset': {'refPath': asset}})


def Curve(keys):
    """Float curve data interface value from [(t, v), ...]."""
    ks = [{'interpMode': 'RCIM_Cubic', 'tangentMode': 'RCTM_Auto', 'tangentWeightMode': 'RCTWM_WeightedNone', 'time': float(t), 'value': float(v),
           'arriveTangent': 0, 'arriveTangentWeight': 0, 'leaveTangent': 0, 'leaveTangentWeight': 0} for t, v in keys]
    return val(DI, {'propertyValues': json.dumps({'Curve': {'keys': ks}})})


def find_script(name):
    r = unreal.ToolsetRegistry.execute_tool('NiagaraToolsets.NiagaraToolset_Assets', 'FindNiagaraScripts', json.dumps({'folderPath': '', 'name': name}))
    if str(r.error):
        raise RuntimeError(str(r.error))
    return json.loads(str(r.value))


class Emit(object):
    def __init__(self, system, name, top):
        self.sys = system
        self.name = name
        self.mods = {}
        self.types = {}
        self._schemas = {}
        self.read(top)

    def read(self, top):
        for key in ('emitterSpawnScript', 'emitterUpdateScript', 'particleSpawnScript', 'particleUpdateScript'):
            sc = top.get(key) or {}
            sname = sc.get('scriptName') or (key[0].upper() + key[1:])
            for m in sc.get('modules', []) or []:
                mn = m.get('moduleName')
                self.mods[mn] = sname
                for i in m.get('inputs', []) or []:
                    self.types[(mn, i['name'])] = i['type']['classStructOrEnum']['refPath']

    def ref(self, module=None, script=None, stack=None, renderer=None):
        r = {'system': self.sys.ref, 'emitterName': self.name}
        if module:
            r['scriptName'] = script or self.mods[module]
            r['moduleName'] = module
        elif script:
            r['scriptName'] = script
        if stack:
            r['inputNameStack'] = stack
        if renderer is not None:
            r['rendererIndex'] = renderer
        return r

    def schema(self, module):
        if module not in self._schemas:
            s = nia('GetModuleSchema', moduleRef=self.ref(module))
            self._schemas[module] = {i['name']: i for i in s.get('inputs', [])}
        return self._schemas[module]

    def encode(self, module, name, v):
        if isinstance(v, dict) and 'struct' in v:
            return v
        t = self.types.get((module, name))
        sch = None
        if t is None or (isinstance(v, str) and v.split('.')[0] not in NAMESPACES):
            sch = self.schema(module).get(name)
            if sch is not None:
                t = sch['type']['classStructOrEnum']['refPath']
        if isinstance(v, str):
            if v.split('.')[0] in NAMESPACES:
                return Link(v, t or NF)
            for e in (sch or {}).get('enumEntries', []):
                if e.get('displayName') == v or e.get('name', '').endswith('::' + v):
                    return val(ENUM, {'enum': {'refPath': t}, 'enumName': e['name']})
            raise RuntimeError('no enum entry %r for %s.%s' % (v, module, name))
        if isinstance(v, bool):
            return B(v)
        if isinstance(v, (int, float)):
            if t == NI:
                return val(NI, {'value': int(v)})
            if t == NB:
                return B(v)
            return F(v)
        if isinstance(v, (tuple, list)):
            if len(v) == 2:
                return val(t or V2, {'x': float(v[0]), 'y': float(v[1])})
            if len(v) == 3:
                return val(t or V3, {'x': float(v[0]), 'y': float(v[1]), 'z': float(v[2])})
            if len(v) == 4:
                return Col(*v)
        raise RuntimeError('cannot encode %r for %s.%s (%s)' % (v, module, name, t))

    def set(self, module, vals, script=None):
        """vals: ordered list of (input name or [name stack], value). Order matters for mode switches."""
        items = vals.items() if isinstance(vals, dict) else vals
        for k, v in items:
            stack = k if isinstance(k, list) else [k]
            data = self.encode(module, stack[0], v) if len(stack) == 1 else v
            try:
                nia('SetStackInputData', stackInputRef=self.ref(module, script, stack), inputData=data)
            except Exception as ex:
                print('  ! %s.%s.%s: %s' % (self.name, module, '/'.join(stack), str(ex)[:260]))
        return self

    def add(self, asset, script):
        top = nia('AddModule', moduleLocationRef=self.ref(script=script), moduleAsset={'refPath': asset})
        mn = top.get('moduleName')
        self.mods[mn] = script
        for i in top.get('inputs', []) or []:
            self.types[(mn, i['name'])] = i['type']['classStructOrEnum']['refPath']
        return mn

    def remove(self, module):
        nia('RemoveModule', moduleRef=self.ref(module))
        self.mods.pop(module, None)

    def enable(self, module, on):
        nia('SetModuleEnabled', moduleRef=self.ref(module), bEnabled=bool(on))

    def renderer(self, **props):
        nia('SetRendererData', rendererRef=self.ref(renderer=0), rendererData={'propertyValues': json.dumps(props)})
        return self

    def data(self, **props):
        nia('SetEmitterData', emitterRef=self.ref(), emitterData={'propertyValues': json.dumps(props)})
        return self


class Sys(object):
    def __init__(self, name, rides=False):
        """rides: what is thrown out goes along with what the effect hangs on, a deck in flight for one"""
        self.name = name
        self.rides = rides
        p = FX + '/' + name
        self.ref = {'refPath': '%s.%s' % (p, name)}
        if not eal.does_asset_exist(p):
            nia('CreateNiagaraSystem', assetName=name, assetPath=FX, templateSystem={'refPath': '/Niagara/DefaultAssets/DefaultSystem.DefaultSystem'})
        s = nia('GetSystemSummary', system=self.ref)
        for e in s.get('emitters', []) or []:
            nia('RemoveEmitter', emitterRef={'system': self.ref, 'emitterName': e['emitterName']})
        old = [v for v in (s.get('userVariables') or [])]
        if old:
            try:
                nia('RemoveUserVariables', system=self.ref, variablesToRemove=[{'name': v['name'], 'type': v['type']} for v in old])
            except Exception as ex:
                print('  ! remove user vars:', str(ex)[:300])
        self.have = set()

    def user(self, **vars):
        add = []
        for n, v in vars.items():
            full = 'User.' + n
            if full in self.have or n in self.have:
                continue
            if isinstance(v, (int, float)):
                dv, t = val(NF, {'value': float(v)}), NF
            elif len(v) == 3:
                t = V3
                dv = val(t, {'x': float(v[0]), 'y': float(v[1]), 'z': float(v[2])})
            else:
                t = LC
                dv = Col(*v)
            add.append({'name': full, 'type': {'classStructOrEnum': {'refPath': t}, 'bIsStatic': False}, 'defaultValue': dv, 'description': ''})
        if add:
            nia('AddUserVariables', system=self.ref, variablesToAdd=add)
        return self

    def emitter(self, name, template='Fountain'):
        top = nia('AddEmitter', system=self.ref, templateEmitter={'refPath': T_EMIT + template + '.' + template}, emitterName=name)
        e = Emit(self, top['emitterName'], top)
        return e.data(bLocalSpace=True) if self.rides else e

    def finish(self):
        st = None
        try:
            st = nia('GetSystemCompileState', system=self.ref)
        except Exception as ex:
            st = 'compile state: ' + str(ex)[:200]
        issues = None
        try:
            issues = nia('GetStackIssues', system=self.ref)
        except Exception as ex:
            issues = 'issues: ' + str(ex)[:200]
        eal.save_asset(FX + '/' + self.name, False)
        return st, issues


def mat(name):
    return {'refPath': '%s/%s.%s' % (FX, name, name)}


# ---------------------------------------------------------------------------------------------- systems
def _lin(hexs):
    import dh_materials
    # the Niagara toolset reads colour inputs as sRGB and linearises them itself, so pass display values
    h = hexs.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


PALE = _lin('#F7EAC0')
SAND = _lin('#EBCF8C')
DUST = _lin('#D9B978')
STORM = _lin('#CFA468')
STORM_PALE = _lin('#D8AE74')
FADE = [(0.0, 0.0), (0.18, 1.0), (0.65, 0.9), (1.0, 0.0)]
FADE_FAST = [(0.0, 0.0), (0.08, 1.0), (0.5, 0.8), (1.0, 0.0)]
ALPHA = ['Scale Alpha', 'FloatCurve']
GROW = ['Scale Factor', 'Value', 'FloatCurve']
SPEED_MIN = ['Velocity Speed', 'Minimum']
SPEED_MAX = ['Velocity Speed', 'Maximum']
SCALE_SIZE = '/Niagara/Modules/Update/Size/ScaleSpriteSize.ScaleSpriteSize'
CURL = '/Niagara/Modules/Update/Forces/V2/CurlNoiseForce.CurlNoiseForce'


def _drift(s, name, rate, life, color, size, box, material, streak=False, gravity=(0, 0, 0), drag=0.0, fade=FADE, vel='User.WindVelocity'):
    """A looping emitter whose particles are carried by the wind vector."""
    e = s.emitter(name, 'Fountain')
    e.set('SpawnRate', [('SpawnRate', rate)])
    init = [('Lifetime Min', life[0]), ('Lifetime Max', life[1]), ('Color', tuple(color))]
    if streak:
        init += [('Sprite Size Mode', 'Random Non-Uniform'), ('Sprite Size Min', (size[0], size[1])), ('Sprite Size Max', (size[2], size[3])),
                 ('Sprite Rotation Mode', 'Unset')]
    else:
        init += [('Sprite Size Mode', 'Random Uniform'), ('Uniform Sprite Size Min', size[0]), ('Uniform Sprite Size Max', size[1])]
    e.set('InitializeParticle', init)
    e.set('ShapeLocation', [('Shape Primitive', 'Box / Plane'), ('Box / Plane Mode', 'Box'), ('Box Size', box)])
    e.set('AddVelocity', [('Velocity Mode', 'Linear'), ('Velocity', vel)])
    e.set('GravityForce', [('Gravity', gravity)])
    e.set('Drag', [('Drag', drag)])
    e.set('ScaleColor', [(ALPHA, Curve(fade))])
    if streak:
        e.renderer(Material=mat('M_DH_Streak'), Alignment='VelocityAligned')
    else:
        e.renderer(Material=mat(material))
    return e


def build_wind():
    """Camera-following wind sand: ground streaks, drifting dust and (in a storm) sheets of flying sand."""
    s = Sys('NS_DH_WindSand').user(WindVelocity=(250, 930, 0), StreakRate=110.0, VeilRate=22.0, PuffRate=5.0, StormRate=0.0, StormStreakRate=0.0)
    _drift(s, 'Streaks', 'User.StreakRate', (1.0, 2.2), PALE + (0.55,), (18, 220, 55, 640), (8000, 8000, 80), None, streak=True, gravity=(0, 0, -15))
    _drift(s, 'Veils', 'User.VeilRate', (2.0, 4.0), PALE + (0.24,), (110, 900, 360, 2600), (12000, 12000, 140), None, streak=True)
    _drift(s, 'Puffs', 'User.PuffRate', (4.0, 7.0), SAND + (0.16,), (500, 1300), (14000, 14000, 160), 'M_DH_Dust')
    # saltating grains: specks that hop low over the ground and fall back
    _drift(s, 'Grains', 'User.StreakRate', (0.5, 1.1), PALE + (0.9,), (3, 9), (5000, 5000, 60), 'M_DH_Dust', gravity=(0, 0, -260))
    _drift(s, 'StormSheets', 'User.StormRate', (2.4, 4.2), STORM + (0.28,), (2000, 4600), (24000, 24000, 2200), 'M_DH_Dust')
    _drift(s, 'StormStreaks', 'User.StormStreakRate', (0.6, 1.3), PALE + (0.50,), (40, 700, 130, 2200), (15000, 15000, 900), None, streak=True)
    return s.finish()


def build_spindrift():
    """Local plume of sand torn off a dune crest or the edge of a rock or wreck."""
    s = Sys('NS_DH_Spindrift').user(WindVelocity=(250, 930, 0), Rate=24.0)
    p = _drift(s, 'Plume', 'User.Rate', (0.9, 1.8), PALE + (0.34,), (50, 380, 150, 1000), (900, 900, 30), None, streak=True, gravity=(0, 0, -20))
    _drift(s, 'Grains', 'User.Rate', (0.7, 1.5), PALE + (0.60,), (14, 120, 36, 380), (900, 900, 24), None, streak=True, gravity=(0, 0, -30))
    return s.finish()


def _burst(s, name, count, life, color, size, radius, speed, gravity, drag, grow, material='M_DH_DustCel', streak=False, fade=FADE_FAST, offset_z=-40.0):
    e = s.emitter(name, 'OmnidirectionalBurst')
    e.set('SpawnBurst_Instantaneous', [('Spawn Count', count)])
    init = [('Lifetime Min', life[0]), ('Lifetime Max', life[1]), ('Color', tuple(color))]
    if streak:
        init += [('Sprite Size Mode', 'Random Non-Uniform'), ('Sprite Size Min', (size[0], size[1])), ('Sprite Size Max', (size[2], size[3])),
                 ('Sprite Rotation Mode', 'Unset')]
    else:
        init += [('Uniform Sprite Size Min', size[0]), ('Uniform Sprite Size Max', size[1])]
    e.set('InitializeParticle', init)
    e.set('ShapeLocation', [('Sphere Radius', radius), ('Non Uniform Scale', (1.0, 1.0, 0.25))])
    e.set('AddVelocity', [(SPEED_MIN, F(speed[0])), (SPEED_MAX, F(speed[1])), ('Origin Offset', (0, 0, offset_z))])
    e.set('GravityForce', [('Gravity', gravity)])
    e.set('Drag', [('Drag', drag)])
    e.set('ScaleSpriteSize', [(GROW, Curve([(0.0, grow[0]), (0.35, grow[1]), (1.0, grow[2])]))])
    e.set('ScaleColor', [(ALPHA, Curve(fade))])
    if streak:
        e.renderer(Material=mat('M_DH_Streak'), Alignment='VelocityAligned')
    else:
        e.renderer(Material=mat(material))
    return e


def build_foot():
    """Footstep: a low ring of dust rolling outwards plus a spray of thrown grains."""
    s = Sys('NS_DH_FootDust')
    _burst(s, 'Ring', 10, (1.1, 2.0), SAND + (0.50,), (100, 210), 95, (160, 480), (0, 0, 30), 2.4, (0.5, 1.4, 2.1))
    _burst(s, 'Grains', 40, (0.5, 1.1), PALE + (0.95,), (3, 9), 70, (250, 800), (0, 0, -980), 0.5, (1.0, 1.0, 0.8), material='M_DH_Dust', offset_z=-110.0)
    _burst(s, 'Kick', 22, (0.45, 0.95), PALE + (0.85,), (10, 60, 24, 170), 60, (350, 900), (0, 0, -980), 0.6, (1.0, 1.0, 0.6), streak=True, offset_z=-90.0)
    return s.finish()


def build_impact():
    """Heavy impact: a wide shock ring of dust, a rising column and a fan of thrown sand."""
    s = Sys('NS_DH_Impact')
    _burst(s, 'Shock', 44, (2.0, 3.6), SAND + (0.60,), (320, 640), 260, (700, 1700), (0, 0, 25), 2.2, (0.5, 1.6, 2.8))
    _burst(s, 'Column', 18, (2.2, 3.8), DUST + (0.55,), (300, 560), 150, (250, 700), (0, 0, 140), 1.2, (0.6, 1.5, 2.6), offset_z=-260.0)
    _burst(s, 'Spray', 70, (0.7, 1.5), PALE + (0.9,), (14, 90, 36, 300), 180, (700, 1900), (0, 0, -980), 0.5, (1.0, 1.0, 0.5), streak=True, offset_z=-200.0)
    return s.finish()


def build_wake():
    """Dust dragged off a moving machine: low soft puffs and grit that the wind carries away from its feet."""
    s = Sys('NS_DH_Wake').user(WindVelocity=(250, 930, 0), Rate=0.0, GritRate=0.0)
    _drift(s, 'Puffs', 'User.Rate', (0.6, 1.3), PALE + (0.42,), (26, 190, 85, 560), (170, 170, 20), None, streak=True, gravity=(0, 0, 26), drag=0.5)
    _drift(s, 'Grit', 'User.GritRate', (0.5, 1.0), PALE + (0.75,), (8, 50, 18, 130), (160, 160, 20), None, streak=True, gravity=(0, 0, -220))
    return s.finish()


def build_all():
    out = {}
    for n, f in (('wind', build_wind), ('spindrift', build_spindrift), ('foot', build_foot), ('impact', build_impact)):
        out[n] = f()
    return out
