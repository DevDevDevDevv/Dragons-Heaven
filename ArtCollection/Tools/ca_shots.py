"""the pictures of the Castellan"""
_all = ((0, 3), (45, 8), (90, 3), (135, 8), (180, 3), (225, 8), (270, 3), (20, 55))
_c = (0, -.3, 6.05)
SHOTS = {
    '01_presentation': dict(state=('rest',), cam=('o', -34, 4, *_c, 13.8), size=(2100, 2600)),
    '02_front': dict(state=('rest',), cam=('o', 0, 2, *_c, 13.6), size=(1900, 2600)),
    '03_rear': dict(state=('rest',), cam=('o', 180, 4, *_c, 13.8), size=(1900, 2600)),
    '04_left_side': dict(state=('rest',), cam=('o', 90, 2, *_c, 13.6), size=(1900, 2600)),
    '05_right_side': dict(state=('rest',), cam=('o', -90, 2, *_c, 13.6), size=(1900, 2600)),
    '06_three_quarter_left': dict(state=('rest',), cam=('o', 38, 6, *_c, 13.9), size=(2100, 2600)),
    '07_three_quarter_rear': dict(state=('rest',), cam=('o', 145, 10, 0, 0, 6.0, 14.2), size=(2100, 2600)),
    '08_firing_stance': dict(state=('pose', 'fire'), cam=('o', -24, 3,-.1, -.4, 5.4, 12.8), size=(2500, 2400)),
    '09_guns_apart': dict(state=('pose', 'split'), cam=('p', (-6.2, -10.8, 11.2), (.2, -.7, 9.7), 48), size=(2600, 1900)),
    '10_head': dict(state=('rest',), cam=('p', (-2.6, -6.2, 10.35), (0, -.3, 9.98), 78), size=(2300, 1900)),
    '11_shoulder_cannons': dict(state=('rest',), cam=('p', (8.4, -7.4, 11.6), (.9, -.9, 10.55), 52), size=(2600, 1800)),
    '12_cannon_breech_and_drum': dict(state=('rest',), cam=('p', (5.6, 5.2, 12.4), (1.35, .75, 9.85), 58), size=(2400, 1900)),
    '13_backpack': dict(state=('rest',), cam=('p', (-3.9, 8.6, 9.9), (0, 1.1, 8.35), 46), size=(2300, 2300)),
    '14_shield_and_arm': dict(state=('rest',), cam=('p', (9.0, -5.2, 7.6), (2.35, -.1, 7.3), 46), size=(1900, 2400)),
    '15_forearm_guns': dict(state=('rest',), cam=('p', (-7.8, -4.8, 7.0), (-2.7, -.3, 6.1), 60), size=(1900, 2200)),
    '16_legs_and_feet': dict(state=('rest',), cam=('p', (-5.4, -8.8, 2.6), (0, -.2, 2.5), 48), size=(2200, 2300)),
    '17_cockpit_open': dict(state=('entry', 9.6), cam=('p', (5.2, -10.2, 9.4), (0, -1.0, 7.95), 58), size=(2200, 2000), lamp=((.3, -1.7, 8.75), 22, (0, -.2, 7.6))),
    '18_cockpit_interior': dict(state=('pose', 'board'), cam=('p', (.62, -3.7, 8.55), (-.03, -.15, 7.82), 32), size=(2000, 2200), lamp=((.25, -1.6, 8.70), 26, (0, -.1, 7.6))),
    '19_seat_and_controls': dict(state=('pose', 'board'), cam=('p', (.36, -1.55, 8.60), (-.16, -.25, 7.72), 22), size=(2200, 1900), lamp=((.0, -1.5, 8.75), 20, (0, -.1, 7.6))),
    '20_pilot_at_the_controls': dict(state=('entry', 33.8), cam=('p', (1.0, -4.0, 8.55), (0, -.4, 7.80), 38), size=(2000, 2100), lamp=((.25, -1.6, 8.70), 26, (0, -.1, 7.6))),
    '21_cable_lift': dict(state=('entry', 18.6), cam=('o', 40, 6, .1, -1.3, 5.7, 13.0), size=(2000, 2500)),
    '22_turnaround': dict(sheet=[('rest',)] * 8, cams=[('o', az, el, 0, -.2, 6.0, 14.0) for az, el in _all], cam=None, cols=4, size=(900, 1100)),
    '23_entry_sequence': dict(sheet=[('entry', t) for t in (.3, 4.6, 12.4, 18.6, 23.9, 27.9, 31.0, 38.4)], cam=('o', 34, 7, .1, -1.7, 5.25, 11.9), cols=4, size=(860, 1080)),
    '24_from_the_pilots_seat': dict(state=('pose', 'board'), cam=('p', (0, .02, 8.44), (0, -1.0, 7.92), 17), size=(2400, 1700), lamp=((0, -.35, 8.85), 14, (0, -.9, 7.8))),
}
