"""Tollkeeper: presentation shots, the ten delivery pictures and the technical design sheet"""
import os, json, shutil
import numpy as np
W = os.path.dirname(os.path.abspath(__file__))
ROOT = r'C:\Users\varga\OneDrive\Documents\Unreal Projects\MyProject\ArtCollection'
NAME, RIG = 'Mech01_Tollkeeper', 'Tollkeeper'
BLEND = os.path.join(ROOT, 'Mecha', 'Blender', NAME + '.blend')
WORK = os.path.join(W, 'present_tk')
OUT = os.path.join(ROOT, 'Presentation', 'Mecha', NAME)
SHEET = os.path.join(ROOT, 'Presentation', 'TechnicalSheets', NAME + '_sheet.png')
REST = ('idle-loop', 0)
SPP = 40
C = (0, .2, 6.9)
ANCHORS = [('cowl', 'chest', (0, -1.25, 2.55)), ('optic', 'optic_L', (0, 0, 0)), ('paul', 'pauldron_L', (1.0, -.35, .1)), ('cannon', 'gun_recoil', (0, 0, 0)), ('lantern', 'lantern', (0, 0, -.45)),
           ('waist', 'hyd_wf_a_R', (0, 0, .45)), ('ram', 'ram_L', (0, 0, 0)), ('autogun', 'autogun_R', (0, 0, 0)), ('hand', 'hand_R', (0, 0, -.3)), ('skirt', 'skirt_R', (-.25, -.3, -.5)), ('knee', 'kneecap_R', (0, -.1, 0)),
           ('greave', 'shin_R', (0, -.2, -1.25)), ('foot', 'toe_2_R', (0, -.5, 0)), ('mast', 'mast_2', (0, 0, 0))]
REAR = [('spine', 'spine_2', (0, .25, 0)), ('exhaust', 'exhaust', (0, 0, 0)), ('tail', 'tail_2', (0, 0, 0)), ('spade', 'spade', (0, 0, -.2)), ('mount', 'gun_base', (0, .2, 0)), ('heel', 'heel_L', (0, .3, 0)), ('ach', 'hyd_ach_a_L', (0, 0, -.3)),
        ('paulb', 'pauldron_L', (.9, .5, .1))]
full = dict(size=(1500, 1900))
cell = dict(size=(1200, 1200))
SHOTS = [
    dict(key='01_front', cam=dict(az=0, el=0, target=C, scale=15.2), **full),
    dict(key='02_rear', cam=dict(az=180, el=0, target=C, scale=15.2), **full),
    dict(key='03_side', cam=dict(az=90, el=0, target=(0, .4, 6.9), scale=15.2), **full),
    dict(key='04_three_quarter_front', cam=dict(az=-32, el=7, target=(0, -.1, 6.7), lens=85, dist=42), **full),
    dict(key='05_three_quarter_rear', cam=dict(az=150, el=10, target=(0, -.1, 6.7), lens=85, dist=42), **full),
    dict(key='06_top', cam=dict(az=0, el=89.9, target=(0, .3, 0), scale=11.5), size=(1700, 1700)),
    dict(key='07a', cam=dict(az=58, el=6, target=(1.1, -.1, 3.3), scale=4.4), **cell),
    dict(key='07b', cam=dict(az=162, el=8, target=(0, .5, 5.5), scale=4.2), **cell),
    dict(key='07c', cam=dict(az=40, el=6, target=(2.65, -.5, 3.4), scale=2.6), **cell),
    dict(key='07d', cam=dict(az=42, el=16, target=(1.38, -.2, .85), scale=3.4), **cell),
    dict(key='08a', act='cannon_aim-loop', frame=0, aim=('gun_recoil', (0, 0, -.9)), cam=dict(az=-52, el=8, scale=8.4), **cell),
    dict(key='08b', aim=('gun_base', (0, 0, .5)), cam=dict(az=-146, el=12, scale=4.8), **cell),
    dict(key='08c', act='melee_ram', frame=36, aim=('ram_L', (0, 0, 0)), cam=dict(az=62, el=8, scale=5.4), **cell),
    dict(key='08d', act='autogun_burst', frame=30, aim=('autogun_R', (0, 0, 0)), cam=dict(az=-58, el=6, scale=4.2), **cell),
    dict(key='09_neutral_light', light='neutral', cam=dict(az=36, el=9, target=(0, -.1, 6.7), lens=85, dist=42), **full),
    dict(key='10a', light='neutral', cam=dict(az=44, el=12, target=(2.3, 0, 7.7), scale=3.0), **cell),
    dict(key='10b', light='neutral', cam=dict(az=-26, el=5, target=(0, -1.5, 7.0), scale=3.4), **cell),
    dict(key='10c', light='neutral', cam=dict(az=22, el=8, target=(1.4, -.2, 1.7), scale=2.8), **cell),
    dict(key='10d', light='neutral', cam=dict(az=-150, el=14, target=(-1.5, 1.2, 9.6), scale=3.0), **cell),
    # for the sheet: on clear film
    dict(key='s_call', film=True, cam=dict(az=-32, el=7, target=(0, -.1, 6.8), scale=15.0), size=(2000, 2500), all_anchors=True, spp=48),
    dict(key='s_rear', film=True, cam=dict(az=148, el=9, target=(0, .2, 6.8), scale=15.0), size=(1200, 1500), anchors=REAR),
    dict(key='s_sil_front', film=True, mode='silhouette', cam=dict(az=0, el=0, target=C, scale=15.2), size=(900, 1140)),
    dict(key='s_sil_side', film=True, mode='silhouette', cam=dict(az=90, el=0, target=(0, .4, 6.9), scale=15.2), size=(900, 1140)),
    dict(key='s_frame', film=True, hide=('Tollkeeper_Paint',), cam=dict(az=34, el=6, target=(0, .2, 6.2), scale=13.6), size=(900, 1280), spp=24),
    dict(key='s_armour', film=True, hide=('Tollkeeper_Machinery',), cam=dict(az=34, el=6, target=(0, .2, 6.2), scale=13.6), size=(900, 1280), spp=24),
    dict(key='s_deploy', film=True, act='cannon_aim-loop', frame=0, cam=dict(az=-70, el=4, target=(0, -1.6, 5.6), scale=13.0), size=(1300, 1300), spp=24),
    dict(key='s_fire', film=True, act='cannon_fire', frame=7, cam=dict(az=-70, el=4, target=(0, -1.6, 5.6), scale=13.0), size=(1300, 1300), spp=24),
]


def finals():
    """the ten delivery pictures"""
    from present import montage
    os.makedirs(OUT, exist_ok=True)
    f = lambda k: os.path.join(WORK, k + '.png')
    for k in ('01_front', '02_rear', '03_side', '04_three_quarter_front', '05_three_quarter_rear', '06_top', '09_neutral_light'):
        if os.path.exists(f(k)):
            shutil.copyfile(f(k), os.path.join(OUT, f'{NAME}_{k}.png'))
    for k, nm in (('07', '07_mechanical_details'), ('08', '08_weapon_details'), ('10', '10_material_inspection')):
        if all(os.path.exists(f(k + q)) for q in 'abcd'):
            montage([f(k + q) for q in 'abcd'], os.path.join(OUT, f'{NAME}_{nm}.png'))
    print('FINALS', sorted(os.listdir(OUT)))


def sheet():
    import sheet as sh
    from palette import PALETTE
    I = json.load(open(os.path.join(WORK, 'shots.json')))
    clips = json.load(open(os.path.join(ROOT, 'Mecha', 'Animations', NAME + '_clips.json')))
    q = I['s_sil_front']
    wid, dep, hgt = q['hi'][0] - q['lo'][0], q['hi'][1] - q['lo'][1], q['hi'][2]
    sp = {c['name']: c for c in clips['clips']}
    spec = dict(
        title='TOLLKEEPER', sub='MECH 01   AUTONOMOUS HEAVY COMBAT MACHINE', code='UNIT 17 / THE RAISED BAR / TECHNICAL DESIGN SHEET',
        sil=[('s_sil_front', 'FRONT'), ('s_sil_side', 'LEFT SIDE')], marks=[(None, 'muzzle, cannon stowed'), (8.98, 'cowl')],
        rows=[('CLASS', 'Autonomous heavy combat machine, no crew'), ('HEIGHT', f'9.0 m to the cowl, {hgt:.1f} m with the cannon stowed upright'), ('WIDTH / LENGTH', f'{wid:.1f} m across the hands, {dep:.1f} m nose to tail spade'),
              ('GAIT', f"walk {sp['walk-loop']['in_place_speed_m_s']:.1f} m/s, run {sp['run-loop']['in_place_speed_m_s']:.1f} m/s"),
              ('MAIN GUN', 'banded siege cannon on the right shoulder, carried upright, swung level to fire; recoil taken by the tail spade'),
              ('SECONDARY', 'forearm autogun (right), hydraulic ram (left forearm), fists'),
              ('STRUCTURE', 'cast frame and exposed spine under hung armour shells; every joint driven by its own cylinder'),
              ('GAME DATA', f"{clips['skeleton_bones']} bones, {len(clips['clips'])} clips, " + ' / '.join(f'{v:,}' for v in clips['detail_levels'].values()) + ' triangles, two materials')],
        palette=[('ivory', 'faded cream, main shells'), ('red', 'dusty red, replaced plates'), ('blue', 'desaturated blue, limb plates'), ('green', 'field repair'), ('frame', 'warm gray castings'),
                 ('bronze', 'oxidized bronze, bearings'), ('steel', 'worn steel'), ('dark', 'charcoal internals')],
        paint_note='Paint is brushed and chalky, never glossy. Wear follows edges and the paths of hands and tools; replaced plates keep their own colour.',
        main=('s_call', [('cowl', 'Cowl', 'hooded sensor housing'), ('optic', 'Mask and optic', 'single offset eye under a drooping mask'), ('paul', 'Great pauldron', 'left side only, lifts on its own ram'),
                         ('cannon', 'Banded cannon', 'stowed upright on the right shoulder'), ('lantern', 'Lantern', 'signal lamp on a crook mast'), ('waist', 'Waist rams', 'four cylinders carry the trunk'),
                         ('ram', 'Ram', 'hydraulic striker in the left forearm'), ('autogun', 'Autogun', 'right forearm'), ('hand', 'Hands', 'three fingers and a thumb, all jointed'), ('skirt', 'Hip shells', 'swing clear of the thigh'),
                         ('knee', 'Knee', 'hinged cap over the joint'), ('greave', 'Bell greaves', 'skirted shin armour'), ('foot', 'Feet', 'three toes and a heel spur'), ('mast', 'Mast', 'leans away when the cannon swings')]),
        rear=('s_rear', [('spine', 'Spine', 'exposed, with service hoses'), ('exhaust', 'Exhaust', ''), ('tail', 'Recoil tail', 'four links'), ('spade', 'Spade', 'digs in when firing'), ('mount', 'Gun mount', 'yoke and jack'),
                         ('heel', 'Heel spur', ''), ('ach', 'Ankle ram', ''), ('paulb', 'Pauldron', 'open at the back')]),
        breakdown=('ARMOUR AND FRAME', [('s_frame', 'FRAME, RAMS AND WEAPONS'), ('s_armour', 'HUNG ARMOUR SHELLS')]),
        states=('CANNON: CARRIED, LEVELLED, FIRED', [('s_deploy', 'LEVELLED: spade down, mast leaning clear'), ('s_fire', 'FIRED: barrel recoils in its cradle')]),
        clips=[(c['name'], c['frames']) for c in clips['clips']],
        strip=[('07a', 'HIP AND KNEE'), ('07b', 'SPINE AND WAIST'), ('07c', 'HAND'), ('07d', 'ANKLE AND FOOT'), ('08c', 'RAM AT FULL STROKE'), ('08d', 'AUTOGUN')])
    sh.standard(spec, I, lambda k: os.path.join(WORK, k + '.png'), SHEET, PALETTE)
