"""The flagship with the four earlier mechs. Read by mx_group.py when its last argument is `flagship`; the scene of the four stays as it is"""
STEM, FOLDER = 'Flagship_Lineup_Presentation', 'Flagship_Lineup'
# prefix: place (x, y), heading in degrees (0 looks at the camera, + turns to the machine's left), pose
CREW = {
    'ts': ((-20.4, 4.2), 40, dict(boom_1=(16, 0, 0), sickle=(-10, 0, 0), upperarm=(-6, 0, 0), jaw_upper=(12, 0, 0), jaw_lower=(-12, 0, 0))),
    'cr': ((-9.8, 3.2), 20, dict(gun_pitch=(-9, 0, 0))),
    'ca': ((0, -1.2), -8, dict(ik_foot_L=(0, 0, 6, .18, -.40, 0), ik_foot_R=(0, 0, -6, -.18, .40, 0), pelvis=(0, 0, 4, 0, 0, -.13), chest=(0, 0, 6), head=(0, 0, 10), gun_L=(3, 0, 0), gun_R=(17, 0, 0), gun_yaw_R=(0, 0, -3),
                               upperarm_L=(-8, -7, 0), forearm_L=(-24, 0, 0), upperarm_R=(8, 6, 0), forearm_R=(-14, 0, 0))),
    'td': ((10.6, 6.0), -15, dict(yaw=(0, 0, 8), gun=(-6, 0, 0), dish=(-8, 0, 12), finder=(0, 0, 6))),
    'cs': ((19.6, 2.4), -46, dict(neck=(-4, 0, 0))),
}
PILOT = 'ca'
CAMS = {
    '01_lineup': dict(eye=(-1.0, -42.0, 1.9), to=(-.2, 1.5, 5.9), lens=32.0, size=(3400, 1420)),
    '02_lineup_from_the_left': dict(eye=(21.5, -33.0, 3.6), to=(1.6, 2.4, 5.9), lens=32.0, size=(3200, 1500)),
    '03_lineup_from_above': dict(eye=(-15.0, -37.0, 21.0), to=(-1.0, 2.0, 4.4), lens=33.0, size=(3000, 1600)),
    '04_flagship_among_them': dict(eye=(-7.6, -17.5, 1.7), to=(1.2, 1.0, 6.3), lens=30.0, size=(2600, 1900)),
}
