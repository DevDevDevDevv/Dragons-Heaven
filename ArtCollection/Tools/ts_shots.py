"""the pictures of the Thresher"""
_all = ((0, 3), (45, 8), (90, 3), (135, 8), (180, 3), (225, 8), (270, 3), (20, 60))
SHOTS = {
    '01_presentation': dict(state=('rest',), cam=('o', -40, 6, -.72, -1.0, 5.25, 12.8), size=(2300, 2300)),
    '02_presentation_rear': dict(state=('rest',), cam=('o', 140, 13, 0, -1.2, 5.45, 13.4), size=(2300, 2300)),
    '03_striking': dict(state=('pose', 'strike'), cam=('o', -58, 5, 0, -2.4, 5.3, 13.2), size=(2600, 2300)),
    '04_turnaround': dict(sheet=[('rest',)] * 8, cams=[('o', az, el, 0, -1.6, 5.3, 14.0) for az, el in _all], cam=None, cols=4, size=(960, 960)),
    '05_cockpit_open': dict(state=('entry', 10.4), cam=('o', 150, 12, .6, 3.2, 3.0, 7.4), size=(2200, 2000), lamp=((.5, 3.5, 4.0), 110, (0, .8, 2.7))),
    '06_cockpit_interior': dict(state=('pose', 'board'), cam=('p', (.9, 5.4, 4.7), (0, .9, 2.75), 40), size=(2000, 2000), lamp=((.4, 3.4, 4.2), 90)),
    '07_pilot_in_the_chair': dict(state=('entry', 22.6), cam=('p', (1.9, 5.0, 4.0), (0, 1.15, 2.72), 45), size=(2000, 1800), lamp=((.8, 3.6, 4.2), 90)),
    '08_sickle': dict(state=('rest',), cam=('p', (-9.8, -10.6, 8.6), (-1.2, -4.0, 7.05), 46), size=(2200, 2000)),
    '09_mechanical_details': dict(state=('rest',), cam=('p', (7.2, -.3, 4.7), (2.2, -.1, 4.1), 40), size=(2400, 1600), lamp=((5.4, .4, 3.4), 80)),
    '10_back_equipment': dict(state=('rest',), cam=('p', (6.2, 4.6, 10.2), (.1, -.2, 6.9), 48), size=(2200, 1900)),
    '11_head_and_clamp': dict(state=('rest',), cam=('p', (-4.2, -9.8, 4.7), (.30, -3.7, 3.75), 44), size=(2400, 1700), lamp=((-1.0, -7.8, 2.4), 90)),
    '12_entry_sequence': dict(sheet=[('entry', t) for t in (.4, 3.6, 7.0, 11.4, 14.6, 20.4, 25.2, 32.4)], cam=('o', 152, 13, .6, 3.0, 3.2, 7.8), cols=4, size=(960, 960)),
}
