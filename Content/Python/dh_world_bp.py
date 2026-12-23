"""Open-world Blueprints: regional weather, the playable mech and the game mode."""
import unreal
from dhkit import *
import dh_bp as db

WEATHER = 'BP_DH_WorldWeather'
PLAYER = 'BP_DH_PlayerMech'
MODE = 'BP_DH_WorldGameMode'
FAST = ('r.BloomQuality 0', 'r.TranslucencyLightingVolume 0', 'r.SSR.Quality 0', 'r.AmbientOcclusionLevels 0', 'r.DistanceFieldAO 0', 'r.DistanceFieldShadowing 0',
        'r.DepthOfFieldQuality 0', 'r.LensFlareQuality 0', 'r.EyeAdaptationQuality 0', 'r.LocalExposure 0', 'r.SkyAtmosphere 0', 'r.VolumetricCloud 0',
        'r.FXAA.Quality 2', 'r.MaxAnisotropy 2')


def _once(s, a, b):
    if s.count(a) != 1:
        raise RuntimeError('weather script changed, expected once: ' + a[:80])
    return s.replace(a, b)


def weather_dsl():
    """The arena weather plus three things a large map needs: emitters that stream in are picked up, wind weakens in the lee of
    anything solid (canyon walls, mesas, wrecks), and it blows harder over the western dune sea."""
    s = db.weather_dsl(True)
    # render work this look never shows: light injected into fog that is not there, reflections, ambient occlusion, glare analysis
    s = _once(s, '  (`KismetSystemLibrary.ExecuteConsoleCommand` :`Command` "r.BloomQuality 0")',
              '\n'.join('  (`KismetSystemLibrary.ExecuteConsoleCommand` :`Command` "%s")' % c for c in FAST))
    s = _once(s, '  (bind speed (+ 380.0 (* wind 1500.0)))',
              '  (set `self.ScanTime` (+ (`self.ScanTime`) DeltaSeconds))\n'
              '  (if (> (`self.ScanTime`) 2.5)\n'
              '    (set `self.ScanTime` 0.0)\n'
              '    (bind found2 (`GameplayStatics.GetAllActorsOfClass` :`ActorClass` "/Script/Niagara.NiagaraActor"))\n'
              '    (set `self.Emitters` found2))\n'
              '  (bind here (`self.K2_GetActorLocation`))\n'
              '  (bind dune (`KismetMathLibrary.FClamp` (/ (- -165000.0 (.x here)) 60000.0) 0.0 1.0))\n'
              '  (bind lw (* wind (- 1.0 (* 0.85 (`self.Shelter`))) (+ 0.75 (* 0.65 dune))))\n'
              '  (bind speed (+ 380.0 (* wind 1500.0)))')
    for a, b in (("'(+ 30.0 (* wind 260.0))'", 0),):
        pass
    s = _once(s, '(+ 30.0 (* wind 260.0))', '(+ 12.0 (* lw 280.0))')
    s = _once(s, '(+ 4.0 (* wind 46.0))', '(+ 1.0 (* lw 50.0))')
    s = _once(s, '(+ 2.0 (* wind 9.0))', '(+ 1.0 (* lw 10.0))')
    s = _once(s, '    (`self.K2_SetActorLocation` (`KismetMathLibrary.MakeVector` px py (+ (.z gl) 60.0)) false true))',
              '    (`self.K2_SetActorLocation` (`KismetMathLibrary.MakeVector` px py (+ (.z gl) 60.0)) false true)\n'
              '    (bind up (`KismetSystemLibrary.LineTraceSingle` :`Start` (`KismetMathLibrary.MakeVector` px py (+ (.z gl) 1500.0)) '
              ':`End` (`KismetMathLibrary.MakeVector` (- px (* dx 12000.0)) (- py (* dy 12000.0)) (+ (.z gl) 1500.0)) '
              ':`TraceChannel` "TraceTypeQuery1" :`bTraceComplex` false :`bIgnoreSelf` true))\n'
              '    (bind (blocked _io2 tm _ds2 _gl2) (`GameplayStatics.BreakHitResult` up))\n'
              '    (set `self.Shelter` (`KismetMathLibrary.FInterpTo` (`self.Shelter`) (`KismetMathLibrary.SelectFloat` (- 1.0 (* 0.6 tm)) 0.0 blocked) DeltaSeconds 1.2)))')
    return s


def build_weather():
    n = WEATHER
    db.create(n)
    for k in list(db.WEATHER_FLOATS) + ['Shelter', 'ScanTime']:
        db.var(n, k, 'Float')
    db.var(n, 'AutoCycle', 'Boolean')
    for k in ('CalmHaze', 'StormHaze', 'CalmHazeSun', 'StormHazeSun', 'CalmShadow', 'StormShadow', 'CalmLit', 'StormLit'):
        db.var(n, k, 'LinearColor')
    db.objvar(n, 'Emitters', '/Script/Engine.Actor', array=True)
    db.component(n, 'WindFX', unreal.NiagaraComponent)
    return db.write(n, weather_dsl())


def setup_weather():
    """Copy the tuned values from the arena weather, then stretch haze and storm timing to the size of this world."""
    a = unreal.get_default_object(load(db.BP + '/BP_DH_Weather').generated_class())
    vals = {}
    for k in list(db.WEATHER_FLOATS) + ['CalmHaze', 'StormHaze', 'CalmHazeSun', 'StormHazeSun', 'CalmShadow', 'StormShadow', 'CalmLit', 'StormLit']:
        vals[k] = a.get_editor_property(k)
    vals.update(dict(CalmHazeDensity=0.00034, StormHazeDensity=0.0075, CalmSeconds=170.0, StormSeconds=50.0, AutoCycle=True, Shelter=0.0, Storm=0.0,
                     TargetStorm=0.0, CycleTime=0.0, WindTime=0.0, ScanTime=0.0))
    db.defaults(WEATHER, **vals)
    db.component_template(WEATHER, 'WindFX').set_editor_property('asset', load(ROOT + '/FX/NS_DH_WindSand'))
    return vals


# ---------------------------------------------------------------------------------------------- playable mech
def _key(k):
    return '(`PlayerController.IsInputKeyDown` pc "%s")' % k


def _foot(tag, sock):
    """A foot that comes down after being lifted stamps a print and kicks up dust."""
    up = '(`self.%sUp`)' % tag
    L = ['  (bind s%s (`SceneComponent.GetSocketLocation` (`self.Mesh`) "%s"))' % (tag, sock),
         '  (bind h%s (- (.z s%s) (.z foot)))' % (tag, tag),
         '  (if (> h%s (`self.LiftHeight`)) (set `self.%sUp` true))' % (tag, tag),
         '  (if (and %s grounded (< h%s (`self.PlantHeight`)))' % (up, tag),
         '    (set `self.%sUp` false)' % tag,
         '    (set `self.GroundZ` (.z foot))',
         '    (`NiagaraFunctionLibrary.SpawnSystemAtLocation` :`SystemTemplate` %s :`Location` (`KismetMathLibrary.MakeVector` (.x s%s) (.y s%s) (+ (.z foot) 20.0)) '
         ':`Scale` (`KismetMathLibrary.MakeVector` ds1 ds1 ds1) :`bAutoDestroy` true :`bAutoActivate` true)' % (db._fx('NS_DH_FootDust'), tag, tag)]
    for ln in db._print_mesh(tag, '(.x s%s)' % tag, '(.y s%s)' % tag, 'yaw', '1.25', '1.25'):
        L.append('    ' + ln)
    L[-1] += ')'
    return L


def player_dsl():
    L = []
    a = L.append
    a('(event `self.ReceiveBeginPlay`')
    a('  (`SkeletalMeshComponent.PlayAnimation` (`self.Mesh`) %s true))' % db._anim('idle-loop'))
    a('')
    a('(event `self.ReceiveTick`')
    a('  (params (DeltaSeconds))')
    a('  (bind pc (`GameplayStatics.GetPlayerController` 0))')
    a('  (bind mf (- (`KismetMathLibrary.SelectFloat` 1.0 0.0 (or %s %s)) (`KismetMathLibrary.SelectFloat` 1.0 0.0 (or %s %s))))' % (_key('W'), _key('Up'), _key('S'), _key('Down')))
    a('  (bind mr (- (`KismetMathLibrary.SelectFloat` 1.0 0.0 (or %s %s)) (`KismetMathLibrary.SelectFloat` 1.0 0.0 (or %s %s))))' % (_key('D'), _key('Right'), _key('A'), _key('Left')))
    for v, k in (('gx', 'Gamepad_LeftX'), ('gy', 'Gamepad_LeftY'), ('cx', 'Gamepad_RightX'), ('cy', 'Gamepad_RightY')):
        a('  (bind %s (`PlayerController.GetInputAnalogKeyState` pc "%s"))' % (v, k))
    a('  (bind (dmx dmy) (`PlayerController.GetInputMouseDelta` pc))')
    a('  (`self.AddControllerYawInput` (+ (* dmx 0.45) (* cx DeltaSeconds 40.0)))')
    a('  (`self.AddControllerPitchInput` (- 0.0 (+ (* dmy 0.45) (* cy DeltaSeconds 30.0))))')
    a('  (bind boost (or (`self.AutoBoost`) %s %s))' % (_key('LeftShift'), _key('Gamepad_FaceButton_Left')))
    a('  (bind mv (`self.CharacterMovement`))')
    a('  (set `CharacterMovementComponent.MaxWalkSpeed` mv (`KismetMathLibrary.SelectFloat` (`self.BoostSpeed`) (`self.MarchSpeed`) boost))')
    a('  (bind cr (`self.GetControlRotation`))')
    a('  (bind flat (`KismetMathLibrary.MakeRotator` 0.0 0.0 (.yaw cr)))')
    a('  (`self.AddMovementInput` (`KismetMathLibrary.GetForwardVector` flat) (+ mf gy))')
    a('  (`self.AddMovementInput` (`KismetMathLibrary.GetRightVector` flat) (+ mr gx))')
    a('  (if (or %s %s) (`self.Jump`))' % (_key('SpaceBar'), _key('Gamepad_FaceButton_Bottom')))
    # gait from real speed
    a('  (bind vel (`self.GetVelocity`))')
    a('  (bind spd (`KismetMathLibrary.VSize2D` (`KismetMathLibrary.MakeVector2D` (.x vel) (.y vel))))')
    a('  (bind grounded (`CharacterMovementComponent.IsMovingOnGround` mv))')
    a('  (bind want (`KismetMathLibrary.SelectInt` 0 (`KismetMathLibrary.SelectInt` 1 2 (< spd 420.0)) (< spd 40.0)))')
    a('  (if (and grounded (!= want (`self.Gait`)))')
    a('    (set `self.Gait` want)')
    a('    (if (== want 0)')
    a('      (`SkeletalMeshComponent.PlayAnimation` (`self.Mesh`) %s true)' % db._anim('idle-loop'))
    a('      (elif (== want 1)')
    a('        (`SkeletalMeshComponent.PlayAnimation` (`self.Mesh`) %s true)' % db._anim('walk-loop'))
    a('      (else')
    a('        (`SkeletalMeshComponent.PlayAnimation` (`self.Mesh`) %s true)))))' % db._anim('run-loop'))
    a('  (bind rate (`KismetMathLibrary.SelectFloat` 1.0 (`KismetMathLibrary.SelectFloat` (/ spd 190.0) (`KismetMathLibrary.FClamp` (/ spd 560.0) 0.8 2.1) (== (`self.Gait`) 1)) (== (`self.Gait`) 0)))')
    a('  (`SkeletalMeshComponent.SetPlayRate` (`self.Mesh`) rate)')
    # dust, prints and wake
    a('  (bind wt (`KismetMaterialLibrary.GetScalarParameterValue` :`Collection` %s :`ParameterName` "WindTime"))' % db.MPCP)
    a('  (bind wnd (`KismetMaterialLibrary.GetScalarParameterValue` :`Collection` %s :`ParameterName` "WindStrength"))' % db.MPCP)
    a('  (bind me (`self.K2_GetActorLocation`))')
    a('  (bind foot (`KismetMathLibrary.MakeVector` (.x me) (.y me) (- (.z me) (`self.HalfHeight`))))')
    a('  (bind rot (`self.K2_GetActorRotation`))')
    a('  (bind yaw (.yaw rot))')
    a('  (bind ds1 (`KismetMathLibrary.MapRangeClamped` spd 200.0 2400.0 1.0 2.0))')
    L.extend(_foot('L', 'step_L'))
    L.extend(_foot('R', 'step_R'))
    a('  (bind wk (* (`KismetMathLibrary.SelectFloat` (`KismetMathLibrary.MapRangeClamped` spd 300.0 2400.0 0.0 70.0) 0.0 grounded) (+ 0.6 (* 0.5 wnd))))')
    a('  (bind wsp (+ 140.0 (* 700.0 wnd)))')
    a('  (`NiagaraComponent.SetVariableFloat` (`self.WakeFX`) "User.Rate" wk)')
    a('  (`NiagaraComponent.SetVariableFloat` (`self.WakeFX`) "User.GritRate" (* wk 1.4))')
    a('  (`NiagaraComponent.SetVariableVec3` (`self.WakeFX`) "User.WindVelocity" (`KismetMathLibrary.MakeVector` (* wsp 0.26) (* wsp 0.966) 0.0)))')
    return '\n'.join(L)


def build_player():
    n = PLAYER
    db.create(n, '/Script/Engine.Character')
    for k in ('MarchSpeed', 'BoostSpeed', 'HalfHeight', 'LiftHeight', 'PlantHeight', 'GroundZ'):
        db.var(n, k, 'Float')
    for k in ('LUp', 'RUp', 'AutoBoost'):
        db.var(n, k, 'Boolean')
    db.var(n, 'Gait', 'Integer')
    db.var(n, 'MaxPrints', 'Integer')
    db.component(n, 'Prints', unreal.InstancedStaticMeshComponent)
    db.component(n, 'WakeFX', unreal.NiagaraComponent)
    db.component(n, 'Arm', unreal.SpringArmComponent)
    db.component(n, 'Cam', unreal.CameraComponent, parent='Arm')
    return db.write(n, player_dsl())


def setup_player():
    n = PLAYER
    b = load(db.BP + '/' + n)
    cdo = unreal.get_default_object(b.generated_class())
    hh = 640.0
    cap = cdo.get_editor_property('capsule_component')
    cap.set_editor_property('capsule_half_height', hh)
    cap.set_editor_property('capsule_radius', 270.0)
    ms = cdo.get_editor_property('mesh')
    ms.set_editor_property('skeletal_mesh_asset', load(ROOT + '/Mech/Mech01_Tollkeeper_LOD1/SkeletalMeshes/Mech01_Tollkeeper_LOD1'))
    ms.set_editor_property('relative_location', unreal.Vector(0, 0, -hh))
    ms.set_editor_property('relative_rotation', unreal.Rotator(roll=0, pitch=0, yaw=-90))
    ms.set_editor_property('override_materials', [load(ROOT + '/Materials/MI_DH_Mech_A'), load(ROOT + '/Materials/MI_DH_Mech_B')])
    ms.set_editor_property('render_custom_depth', True)
    ms.set_editor_property('custom_depth_stencil_value', 2)
    mv = cdo.get_editor_property('character_movement')
    for k, v in dict(max_walk_speed=900.0, max_acceleration=1500.0, braking_deceleration_walking=1800.0, max_step_height=170.0, jump_z_velocity=1350.0,
                     air_control=0.25, orient_rotation_to_movement=True, rotation_rate=unreal.Rotator(roll=0, pitch=0, yaw=110), gravity_scale=1.35,
                     perch_radius_threshold=0.0).items():
        mv.set_editor_property(k, v)
    mv.set_walkable_floor_angle(47.0)
    cdo.set_editor_property('use_controller_rotation_yaw', False)
    cdo.set_editor_property('auto_possess_player', unreal.AutoReceiveInput.DISABLED)
    arm = db.component_template(n, 'Arm')
    for k, v in dict(target_arm_length=3300.0, socket_offset=unreal.Vector(0, 0, 420), use_pawn_control_rotation=True, enable_camera_lag=True,
                     camera_lag_speed=6.0, probe_size=60.0).items():
        arm.set_editor_property(k, v)
    cam = db.component_template(n, 'Cam')
    cam.set_editor_property('field_of_view', 72.0)
    t = db.component_template(n, 'Prints')
    t.set_editor_property('static_mesh', load(ROOT + '/Meshes/SM_DH_Footprint'))
    t.set_editor_property('override_materials', [load(ROOT + '/FX/M_DH_Track')])
    t.set_editor_property('num_custom_data_floats', 1)
    for k, v in dict(absolute_location=True, absolute_rotation=True, absolute_scale=True, cast_shadow=False, render_custom_depth=True,
                     custom_depth_stencil_value=0, receives_decals=False).items():
        t.set_editor_property(k, v)
    t.set_collision_profile_name('NoCollision')
    w = db.component_template(n, 'WakeFX')
    w.set_editor_property('asset', load(ROOT + '/FX/NS_DH_Wake'))
    w.set_editor_property('relative_location', unreal.Vector(0, 0, -hh + 40.0))
    db.defaults(n, MarchSpeed=900.0, BoostSpeed=2400.0, HalfHeight=hh, LiftHeight=95.0, PlantHeight=55.0, MaxPrints=90)


def build_mode():
    db.create(MODE, '/Script/Engine.GameModeBase')
    db.compile(MODE)
    db.defaults(MODE, default_pawn_class=load(ROOT + '/Characters/Avocet/BP_DH_Avocet').generated_class())    # she starts on foot; her machines come when she calls them
    db.compile(MODE)    # values set after the last compile are not copied to spawned objects
    eal.save_asset(db.BP + '/' + MODE, False)


def place_all(start=(780.0, 28.0), yaw=0.0):               # a hundred metres outside the city gate, looking in
    """Weather actor, player start and this level's own game mode."""
    import dh_world as dw
    import dh_scene as ds
    dw.guard()
    ds.clear('DH_Weather')
    ds.clear('DH_PlayerStart')
    w = spawn(load(db.BP + '/' + WEATHER).generated_class(), (start[0] * 100, start[1] * 100, dw.gz(*start) * 100 + 200), label='DH_Weather')
    p = spawn(unreal.PlayerStart, (start[0] * 100, start[1] * 100, dw.gz(*start) * 100 + 700), (0, 0, yaw), label='DH_PlayerStart')
    for a in (w, p):
        a.set_editor_property('is_spatially_loaded', False)
        a.set_folder_path('DH/System')
    ws = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_world_settings()
    ws.set_editor_property('default_game_mode', load(db.BP + '/' + MODE).generated_class())
    return w, p
