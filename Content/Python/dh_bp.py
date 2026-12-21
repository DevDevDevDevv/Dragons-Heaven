"""Blueprint helpers for the Dragon's Heaven desert (weather controller and walking mech)."""
import json
import unreal
from dhkit import *

BP = ROOT + '/Blueprints'
BT = 'BlueprintToolsets.BlueprintToolset'
BD = 'BlueprintToolsets.BlueprintDslToolset'


def bpt(name, **kw):
    return tool(BT, name, **kw)


def dsl(name, **kw):
    return tool(BD, name, **kw)


def path(name):
    return '%s/%s.%s' % (BP, name, name)


def ref(name):
    return {'refPath': path(name)}


def create(name, parent='/Script/Engine.Actor'):
    if not eal.does_asset_exist(BP + '/' + name):
        bpt('Create', folderPath=BP, assetName=name, assetType={'refPath': parent})
    return ref(name)


def have_vars(name):
    try:
        r = bpt('ListVariables', blueprint=ref(name))
        return json.dumps(r)
    except Exception:
        return ''


def var(name, vname, typ, editable=True):
    if ('"%s"' % vname) in have_vars(name):
        return
    bpt('AddVariable', blueprint=ref(name), variableName=vname, typeName=typ)
    if editable:
        try:
            bpt('SetVariableInstanceEditable', blueprint=ref(name), variableName=vname, bInstanceEditable=True)
        except Exception as ex:
            print('  ! editable', vname, str(ex)[:120])


def objvar(name, vname, cls, array=False):
    if ('"%s"' % vname) in have_vars(name):
        return
    kw = dict(blueprint=ref(name), variableName=vname, objectClass={'refPath': cls})
    if array:
        kw['options'] = {'containerType': 'Array'}
    bpt('AddObjectVariable', **kw)


def component(name, cname, cls, parent=None):
    """Add a component to the Blueprint's construction tree (returns its handle)."""
    bp = load(BP + '/' + name)
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    handles = sds.k2_gather_subobject_data_for_blueprint(bp)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    root = handles[0]
    target = root
    for h in handles:
        d = sds.k2_find_subobject_data_from_handle(h)
        n = str(lib.get_variable_name(d))
        if n == cname:
            return h
        if parent and n == parent:
            target = h
    params = unreal.AddNewSubobjectParams()
    params.set_editor_property('parent_handle', target)
    params.set_editor_property('new_class', cls)
    params.set_editor_property('blueprint_context', bp)
    h, fail = sds.add_new_subobject(params)
    if not fail.is_empty():
        raise RuntimeError(str(fail))
    sds.rename_subobject_member_variable(bp, h, unreal.Name(cname))
    return h


def component_template(name, cname):
    bp = load(BP + '/' + name)
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    for h in sds.k2_gather_subobject_data_for_blueprint(bp):
        d = sds.k2_find_subobject_data_from_handle(h)
        if str(lib.get_variable_name(d)) == cname:
            return lib.get_object(d)
    return None


def schema(name, node):
    try:
        return dsl('Schema', assetPath=path(name), nodeType=node)
    except Exception as ex:
        return 'ERR ' + str(ex)[:200]


def write(name, text, scope=''):
    return dsl('Write', assetPath=path(name), dsl=text, scope=scope)


def read(name, scope=''):
    return dsl('Read', assetPath=path(name), scope=scope)


def compile(name):
    return bpt('CompileBlueprint', blueprint=ref(name))


def defaults(name, **vals):
    bp = load(BP + '/' + name)
    cdo = unreal.get_default_object(bp.generated_class())
    for k, v in vals.items():
        try:
            cdo.set_editor_property(k, v)
        except Exception as ex:
            print('  ! default', k, str(ex)[:160])
    eal.save_asset(BP + '/' + name, False)


# ---------------------------------------------------------------------------------------------- weather
MPCP = '"/Game/DragonsHeaven/Materials/MPC_DH_Weather.MPC_DH_Weather"'


def _sc(name, expr):
    return '(`KismetMaterialLibrary.SetScalarParameterValue` :`Collection` %s :`ParameterName` "%s" :`ParameterValue` %s)' % (MPCP, name, expr)


def _vc(name, expr):
    return '(`KismetMaterialLibrary.SetVectorParameterValue` :`Collection` %s :`ParameterName` "%s" :`ParameterValue` %s)' % (MPCP, name, expr)


def _lerpc(a, b):
    return '(`KismetMathLibrary.LinearColorLerp` (`self.%s`) (`self.%s`) s)' % (a, b)


def _nf(comp, name, expr):
    return '(`NiagaraComponent.SetVariableFloat` %s "%s" %s)' % (comp, name, expr)


WEATHER_FLOATS = dict(TargetStorm=0.0, Storm=0.0, StormSpeed=0.085, BaseWind=0.38, WindDirDeg=74.9, WindTime=0.0, CycleTime=0.0,
                      CalmSeconds=24.0, StormSeconds=24.0, WindStrength=0.3, CalmHazeDensity=0.0013, StormHazeDensity=0.012)


def weather_dsl(follow=True):
    wfx = '(`self.WindFX`)'
    lines = ['(event `self.ReceiveBeginPlay`',
             '  (`KismetSystemLibrary.ExecuteConsoleCommand` :`Command` "r.CustomDepth 3")',
             '  (`KismetSystemLibrary.ExecuteConsoleCommand` :`Command` "r.DynamicGlobalIlluminationMethod 0")',
             '  (`KismetSystemLibrary.ExecuteConsoleCommand` :`Command` "r.ReflectionMethod 0")',
             '  (`KismetSystemLibrary.ExecuteConsoleCommand` :`Command` "r.Shadow.Virtual.Enable 0")',
             '  (`KismetSystemLibrary.ExecuteConsoleCommand` :`Command` "r.AntiAliasingMethod 1")',
             '  (`KismetSystemLibrary.ExecuteConsoleCommand` :`Command` "r.VolumetricFog 0")',
             '  (`KismetSystemLibrary.ExecuteConsoleCommand` :`Command` "r.DefaultFeature.AutoExposure 0")',
             '  (`KismetSystemLibrary.ExecuteConsoleCommand` :`Command` "r.MotionBlurQuality 0")',
             '  (`KismetSystemLibrary.ExecuteConsoleCommand` :`Command` "r.BloomQuality 0")',
             '  (bind found (`GameplayStatics.GetAllActorsOfClass` :`ActorClass` "/Script/Niagara.NiagaraActor"))',
             '  (set `self.Emitters` found))',
             '',
             '(event `self.ReceiveTick`',
             '  (params (DeltaSeconds))',
             '  (if (`self.AutoCycle`)',
             '    (set `self.CycleTime` (+ (`self.CycleTime`) DeltaSeconds))',
             '    (bind phase (`KismetMathLibrary.Percent_FloatFloat` (`self.CycleTime`) (+ (`self.CalmSeconds`) (`self.StormSeconds`))))',
             '    (set `self.TargetStorm` (`KismetMathLibrary.SelectFloat` 1.0 0.0 (> phase (`self.CalmSeconds`)))))',
             '  (set `self.Storm` (`KismetMathLibrary.FInterpTo_Constant` (`self.Storm`) (`self.TargetStorm`) DeltaSeconds (`self.StormSpeed`)))',
             '  (bind s (`KismetMathLibrary.FInterpEaseInOut` 0.0 1.0 (`self.Storm`) 2.0))',
             '  (bind t (`KismetSystemLibrary.GetGameTimeInSeconds`))',
             '  (bind gust (+ 0.62 (* 0.24 (`KismetMathLibrary.Sin` (* t 0.43))) (* 0.14 (`KismetMathLibrary.Sin` (+ (* t 1.31) 1.7)))))',
             '  (bind wind (+ (* (`self.BaseWind`) gust) (* s (+ 0.9 (* 0.5 gust)))))',
             '  (set `self.WindStrength` wind)',
             '  (set `self.WindTime` (+ (`self.WindTime`) (* DeltaSeconds (+ 0.35 (* wind 1.5)))))',
             '  (bind ang (+ (`self.WindDirDeg`) (* 10.0 (`KismetMathLibrary.Sin` (* t 0.11))) (* s 14.0 (`KismetMathLibrary.Sin` (* t 0.47)))))',
             '  (bind dx (`KismetMathLibrary.DegCos` ang))',
             '  (bind dy (`KismetMathLibrary.DegSin` ang))',
             '  ' + _sc('WindStrength', 'wind'),
             '  ' + _sc('WindTime', '(`self.WindTime`)'),
             '  ' + _sc('Storm', 's'),
             '  ' + _sc('Gust', 'gust'),
             '  ' + _sc('HazeDensity', '(`KismetMathLibrary.Lerp` (`self.CalmHazeDensity`) (`self.StormHazeDensity`) s)'),
             '  ' + _sc('HatchStrength', '(`KismetMathLibrary.Lerp` 0.55 0.25 s)'),
             '  ' + _sc('HazeMax', '(`KismetMathLibrary.Lerp` 0.96 1.0 s)'),
             '  ' + _vc('WindDir', '(`KismetMathLibrary.MakeColor` dx dy 0.0 0.0)'),
             '  ' + _vc('HazeColor', _lerpc('CalmHaze', 'StormHaze')),
             '  ' + _vc('HazeSunColor', _lerpc('CalmHazeSun', 'StormHazeSun')),
             '  ' + _vc('ShadowTint', _lerpc('CalmShadow', 'StormShadow')),
             '  ' + _vc('LitTint', _lerpc('CalmLit', 'StormLit')),
             '  (bind speed (+ 380.0 (* wind 1500.0)))',
             '  (bind vel (`KismetMathLibrary.MakeVector` (* dx speed) (* dy speed) 0.0))',
             '  (`NiagaraComponent.SetVariableVec3` %s "User.WindVelocity" vel)' % wfx,
             '  ' + _nf(wfx, 'User.StreakRate', '(+ 30.0 (* wind 260.0))'),
             '  ' + _nf(wfx, 'User.VeilRate', '(+ 4.0 (* wind 46.0))'),
             '  ' + _nf(wfx, 'User.PuffRate', '(+ 2.0 (* wind 9.0))'),
             '  ' + _nf(wfx, 'User.StormRate', '(* s 30.0)'),
             '  ' + _nf(wfx, 'User.StormStreakRate', '(* s 240.0)'),
             '  (for a (`self.Emitters`)',
             '    (bind na (cast `NiagaraActor` a))',
             '    (`NiagaraComponent.SetVariableVec3` (`NiagaraActor.NiagaraComponent` na) "User.WindVelocity" vel)',
             '    ' + _nf('(`NiagaraActor.NiagaraComponent` na)', 'User.Rate', '(+ 5.0 (* wind 46.0))') + ')']
    if follow:
        lines += ['  (bind cam (`GameplayStatics.GetPlayerCameraManager` 0))',
                  '  (if (`KismetSystemLibrary.IsValid` cam)',
                  '    (bind cl (`Actor.K2_GetActorLocation` cam))',
                  '    (bind fw (`Actor.GetActorForwardVector` cam))',
                  '    (bind px (+ (.x cl) (* (.x fw) 2200.0)))',
                  '    (bind py (+ (.y cl) (* (.y fw) 2200.0)))',
                  '    (bind hit (`KismetSystemLibrary.LineTraceSingle` :`Start` (`KismetMathLibrary.MakeVector` px py 60000.0) :`End` (`KismetMathLibrary.MakeVector` px py -30000.0) :`TraceChannel` "TraceTypeQuery1" :`bTraceComplex` true :`bIgnoreSelf` true))',
                  '    (bind (_bh _io _tm _ds gl) (`GameplayStatics.BreakHitResult` hit))',
                  '    (`self.K2_SetActorLocation` (`KismetMathLibrary.MakeVector` px py (+ (.z gl) 60.0)) false true))']
    lines[-1] = lines[-1] + ')'
    return '\n'.join(lines)


def build_weather(follow=True):
    n = 'BP_DH_Weather'
    create(n)
    for k in WEATHER_FLOATS:
        var(n, k, 'Float')
    var(n, 'AutoCycle', 'Boolean')
    for k in ('CalmHaze', 'StormHaze', 'CalmHazeSun', 'StormHazeSun', 'CalmShadow', 'StormShadow', 'CalmLit', 'StormLit'):
        var(n, k, 'LinearColor')
    objvar(n, 'Emitters', '/Script/Engine.Actor', array=True)
    component(n, 'WindFX', unreal.NiagaraComponent)
    r = write(n, weather_dsl(follow))
    return r


# ---------------------------------------------------------------------------------------------- walking mech
ANIM = '"/Game/DragonsHeaven/Mech/Mech01_Tollkeeper_LOD1/SkeletalMeshes/Mech01_Tollkeeper_LOD1%s.Mech01_Tollkeeper_LOD1%s"'
FXP = '"/Game/DragonsHeaven/FX/%s.%s"'
MECH_FLOATS = dict(AngleDeg=200.0, RadiusX=4200.0, RadiusY=1700.0, WalkSpeed=190.0, RunSpeed=470.0, GaitTime=0.0, WalkSeconds=14.0, RunSeconds=7.0,
                   StompSeconds=3.2, LastPhase=0.0, FootprintLife=30.0, MeshYawOffset=-90.0, GroundZ=0.0, HeadingDeg=0.0, WindDirDeg=74.9)


def _anim(n):
    return ANIM % (n, n)


def _fx(n):
    return FXP % (n, n)


def _trace(name, x, y):
    return ('(bind %s (`KismetSystemLibrary.LineTraceSingle` :`Start` (`KismetMathLibrary.MakeVector` %s %s 60000.0) '
            ':`End` (`KismetMathLibrary.MakeVector` %s %s -30000.0) :`TraceChannel` "TraceTypeQuery1" :`bTraceComplex` true :`bIgnoreSelf` true))' % (name, x, y, x, y))


def _print_decal(tag, x, y, yaw):
    return ['(bind dec%s (`GameplayStatics.SpawnDecalAtLocation` :`DecalMaterial` %s :`DecalSize` (`KismetMathLibrary.MakeVector` 130.0 55.0 85.0) '
            ':`Location` (`KismetMathLibrary.MakeVector` %s %s (`self.GroundZ`)) :`Rotation` (`KismetMathLibrary.MakeRotator` 0.0 -90.0 %s) :`LifeSpan` 0.0))'
            % (tag, _fx('M_DH_Footprint'), x, y, yaw),
            '(`DecalComponent.SetFadeOut` dec%s (* (`self.FootprintLife`) 0.45) (* (`self.FootprintLife`) 0.55) false)' % tag]


def _print_mesh(tag, x, y, yaw, sx, sy):
    """A raised-rim footprint added to the walker's instanced track mesh, stamped with the wind clock so the wind can fill it in;
    the oldest prints are dropped past MaxPrints."""
    pr = '(`self.Prints`)'
    return ['(bind pi%s (`InstancedStaticMeshComponent.AddInstance` %s (`KismetMathLibrary.MakeTransform` (`KismetMathLibrary.MakeVector` %s %s (+ (`self.GroundZ`) 1.0)) '
            '(`KismetMathLibrary.MakeRotator` 0.0 0.0 %s) (`KismetMathLibrary.MakeVector` %s %s 1.0)) true))' % (tag, pr, x, y, yaw, sx, sy),
            '(`InstancedStaticMeshComponent.SetCustomDataValue` %s pi%s 0 wt true)' % (pr, tag),
            '(if (> (`InstancedStaticMeshComponent.GetInstanceCount` %s) (`self.MaxPrints`)) (`InstancedStaticMeshComponent.RemoveInstance` %s 0))' % (pr, pr)]


def mech_dsl():
    mesh = '(`self.Mesh`)'
    L = []
    a = L.append
    a('(event `self.ReceiveBeginPlay`')
    a('  (set `self.Center` (`self.K2_GetActorLocation`))')
    a('  (`SkeletalMeshComponent.PlayAnimation` %s %s true))' % (mesh, _anim('walk-loop')))
    a('')
    a('(event `self.ReceiveTick`')
    a('  (params (DeltaSeconds))')
    a('  (set `self.GaitTime` (+ (`self.GaitTime`) DeltaSeconds))')
    a('  (bind wt (`KismetMaterialLibrary.GetScalarParameterValue` :`Collection` %s :`ParameterName` "WindTime"))' % MPCP)
    # gait state machine: walk -> run -> heavy landing -> walk
    a('  (if (== (`self.Gait`) 0)')
    a('    (if (> (`self.GaitTime`) (`self.WalkSeconds`))')
    a('      (set `self.Gait` 1)')
    a('      (set `self.GaitTime` 0.0)')
    a('      (`SkeletalMeshComponent.PlayAnimation` %s %s true))' % (mesh, _anim('run-loop')))
    a('    (elif (== (`self.Gait`) 1)')
    a('      (if (> (`self.GaitTime`) (`self.RunSeconds`))')
    a('        (set `self.Gait` 2)')
    a('        (set `self.GaitTime` 0.0)')
    a('        (set `self.ImpactFired` false)')
    a('        (`SkeletalMeshComponent.PlayAnimation` %s %s false))' % (mesh, _anim('land')))
    a('    (else')
    a('      (if (and (not (`self.ImpactFired`)) (> (`self.GaitTime`) 0.30))')
    a('        (set `self.ImpactFired` true)')
    a('        (bind il (`SceneComponent.GetSocketLocation` %s "step_L"))' % mesh)
    a('        (bind ir (`SceneComponent.GetSocketLocation` %s "step_R"))' % mesh)
    a('        (`NiagaraFunctionLibrary.SpawnSystemAtLocation` :`SystemTemplate` %s :`Location` (`KismetMathLibrary.MakeVector` (/ (+ (.x il) (.x ir)) 2.0) (/ (+ (.y il) (.y ir)) 2.0) (+ (`self.GroundZ`) 30.0)) :`bAutoDestroy` true :`bAutoActivate` true)'
      % _fx('NS_DH_Impact'))
    for ln in _print_mesh('IL', '(.x il)', '(.y il)', '(`self.HeadingDeg`)', '1.7', '1.8') + _print_mesh('IR', '(.x ir)', '(.y ir)', '(`self.HeadingDeg`)', '1.7', '1.8'):
        a('        ' + ln)
    L[-1] += ')'
    a('      (if (> (`self.GaitTime`) (`self.StompSeconds`))')
    a('        (set `self.Gait` 0)')
    a('        (set `self.GaitTime` 0.0)')
    a('        (`SkeletalMeshComponent.PlayAnimation` %s %s true)))))' % (mesh, _anim('walk-loop')))
    # movement along an elliptical circuit, following the ground
    a('  (bind spd (`KismetMathLibrary.SelectFloat` (`self.WalkSpeed`) (`KismetMathLibrary.SelectFloat` (`self.RunSpeed`) 0.0 (or (== (`self.Gait`) 1) (< (`self.GaitTime`) 0.33))) (== (`self.Gait`) 0)))')
    # a running leap before the heavy landing: the body rises on a ballistic arc, then the landing clip brings it down
    a('  (bind ju (`KismetMathLibrary.FClamp` (/ (- (`self.GaitTime`) (- (`self.RunSeconds`) 0.5)) 0.5) 0.0 1.0))')
    a('  (bind jz (`KismetMathLibrary.SelectFloat` (* 275.0 (- 1.0 (* (- 1.0 ju) (- 1.0 ju)))) 0.0 (== (`self.Gait`) 1)))')
    a('  (bind tx (* -1.0 (`self.RadiusX`) (`KismetMathLibrary.DegSin` (`self.AngleDeg`))))')
    a('  (bind ty (* (`self.RadiusY`) (`KismetMathLibrary.DegCos` (`self.AngleDeg`))))')
    a('  (bind tl (`KismetMathLibrary.VSize` (`KismetMathLibrary.MakeVector` tx ty 0.0)))')
    a('  (set `self.AngleDeg` (+ (`self.AngleDeg`) (/ (* spd DeltaSeconds 57.29578) tl)))')
    a('  (set `self.HeadingDeg` (`KismetMathLibrary.DegAtan2` ty tx))')
    a('  (bind cen (`self.Center`))')
    a('  (bind px (+ (.x cen) (* (`self.RadiusX`) (`KismetMathLibrary.DegCos` (`self.AngleDeg`)))))')
    a('  (bind py (+ (.y cen) (* (`self.RadiusY`) (`KismetMathLibrary.DegSin` (`self.AngleDeg`)))))')
    a('  ' + _trace('hit', 'px', 'py'))
    a('  (bind (_bh _io _tm _ds gl) (`GameplayStatics.BreakHitResult` hit))')
    a('  (set `self.GroundZ` (.z gl))')
    a('  (`self.K2_SetActorLocationAndRotation` (`KismetMathLibrary.MakeVector` px py (+ (.z gl) jz)) (`KismetMathLibrary.MakeRotator` 0.0 0.0 (+ (`self.HeadingDeg`) (`self.MeshYawOffset`))) false true)')
    # a wake of dust dragged off the feet: thicker when running, carried off by the wind
    a('  (bind wnd (`KismetMaterialLibrary.GetScalarParameterValue` :`Collection` %s :`ParameterName` "WindStrength"))' % MPCP)
    a('  (bind wk (* (`KismetMathLibrary.SelectFloat` 5.0 (`KismetMathLibrary.SelectFloat` 30.0 0.0 (== (`self.Gait`) 1)) (== (`self.Gait`) 0)) (+ 0.5 wnd)))')
    a('  (bind wsp (+ 140.0 (* 700.0 wnd)))')
    a('  (`NiagaraComponent.SetVariableFloat` (`self.WakeFX`) "User.Rate" wk)')
    a('  (`NiagaraComponent.SetVariableFloat` (`self.WakeFX`) "User.GritRate" (* wk 1.6))')
    a('  (`NiagaraComponent.SetVariableVec3` (`self.WakeFX`) "User.WindVelocity" (`KismetMathLibrary.MakeVector` (* wsp (`KismetMathLibrary.DegCos` (`self.WindDirDeg`))) (* wsp (`KismetMathLibrary.DegSin` (`self.WindDirDeg`))) 0.0))')
    # foot plants: twice per stride, at the foot that is lowest
    a('  (if (< (`self.Gait`) 2)')
    a('    (bind ph (/ (`SkeletalMeshComponent.GetPosition` %s) (`KismetMathLibrary.SelectFloat` 2.3333 1.4667 (== (`self.Gait`) 0))))' % mesh)
    a('    (if (and (< jz 20.0) (or (< ph (- (`self.LastPhase`) 0.25)) (and (>= ph 0.5) (< (`self.LastPhase`) 0.5))))')
    a('      (bind sl (`SceneComponent.GetSocketLocation` %s "step_L"))' % mesh)
    a('      (bind sr (`SceneComponent.GetSocketLocation` %s "step_R"))' % mesh)
    a('      (bind low (< (.z sl) (.z sr)))')
    a('      (bind fx (`KismetMathLibrary.SelectFloat` (.x sl) (.x sr) low))')
    a('      (bind fy (`KismetMathLibrary.SelectFloat` (.y sl) (.y sr) low))')
    a('      (bind fs (`KismetMathLibrary.SelectFloat` 1.0 1.6 (== (`self.Gait`) 0)))')
    a('      (bind fp (`KismetMathLibrary.SelectFloat` 1.15 1.3 (== (`self.Gait`) 0)))')
    a('      (`NiagaraFunctionLibrary.SpawnSystemAtLocation` :`SystemTemplate` %s :`Location` (`KismetMathLibrary.MakeVector` fx fy (+ (`self.GroundZ`) 20.0)) :`Scale` (`KismetMathLibrary.MakeVector` fs fs fs) :`bAutoDestroy` true :`bAutoActivate` true)'
      % _fx('NS_DH_FootDust'))
    for ln in _print_mesh('F', 'fx', 'fy', '(`self.HeadingDeg`)', 'fp', 'fp'):
        a('      ' + ln)
    L[-1] += ')'
    a('    (set `self.LastPhase` ph)))')
    return '\n'.join(L)


def build_mech():
    n = 'BP_DH_MechWalker'
    create(n)
    for k in MECH_FLOATS:
        var(n, k, 'Float')
    var(n, 'Gait', 'Integer')
    var(n, 'ImpactFired', 'Boolean')
    var(n, 'Center', 'Vector')
    var(n, 'MaxPrints', 'Integer')
    component(n, 'Mesh', unreal.SkeletalMeshComponent)
    component(n, 'Prints', unreal.InstancedStaticMeshComponent)
    component(n, 'WakeFX', unreal.NiagaraComponent)
    return write(n, mech_dsl())


def setup_mech_parts():
    """Template settings for the walker's track mesh and dust wake (run after build_mech and a compile)."""
    n = 'BP_DH_MechWalker'
    t = component_template(n, 'Prints')
    t.set_editor_property('static_mesh', load(ROOT + '/Meshes/SM_DH_Footprint'))
    t.set_editor_property('override_materials', [load(ROOT + '/FX/M_DH_Track')])
    t.set_editor_property('num_custom_data_floats', 1)
    for k, v in dict(absolute_location=True, absolute_rotation=True, absolute_scale=True, cast_shadow=False, render_custom_depth=True,
                     custom_depth_stencil_value=0, receives_decals=False).items():
        try:
            t.set_editor_property(k, v)
        except Exception as ex:
            print('  ! prints', k, str(ex)[:120])
    t.set_collision_profile_name('NoCollision')
    w = component_template(n, 'WakeFX')
    w.set_editor_property('asset', load(ROOT + '/FX/NS_DH_Wake'))
    defaults(n, MaxPrints=64, WindDirDeg=74.9)
    return t, w
