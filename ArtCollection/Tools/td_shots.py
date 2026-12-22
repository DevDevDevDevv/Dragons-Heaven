"""the pictures of the Theodolite"""
_all = ((0, 3), (45, 8), (90, 3), (135, 8), (180, 3), (225, 8), (270, 3), (20, 60))
SHOTS = {
    '01_presentation': dict(state=('rest',), cam=('o', -40, 6, -.46, -.8, 6.45, 14.8), size=(2300, 2400)),
    '02_presentation_rear': dict(state=('rest',), cam=('o', 142, 12, .2, -.5, 6.15, 16.0), size=(2300, 2400)),
    '03_aiming': dict(state=('pose', 'aim'), cam=('o', 52, 5, .6, -1.6, 6.3, 15.2), size=(2600, 2400)),
    '04_turnaround': dict(sheet=[('rest',)] * 8, cams=[('o', az, el, 0, -.9, 6.4, 15.8) for az, el in _all], cam=None, cols=4, size=(960, 960)),
    '05_cockpit_open': dict(state=('entry', 13.4), cam=('o', 52, 12, .5, -2.4, 1.7, 5.2), size=(2200, 2000), lamp=((.75, -2.4, 1.95), 14, (-.3, -2.5, .7))),
    '06_cockpit_interior': dict(state=('pose', 'board'), cam=('p', (2.9, -2.9, 1.95), (0, -2.45, 1.02), 40), size=(2200, 1900), lamp=((1.5, -2.5, 1.75), 34, (-.2, -2.4, .9))),
    '07_pilot_in_the_chair': dict(state=('entry', 22.), cam=('p', (3.0, -3.3, 1.9), (.1, -2.5, 1.05), 45), size=(2000, 1800), lamp=((1.5, -2.7, 1.75), 34, (-.2, -2.4, .9))),
    '08_long_gun': dict(state=('rest',), cam=('p', (-8.6, -9.0, 11.2), (-.5, -2.6, 9.3), 46), size=(2600, 1700)),
    '09_mechanical_details': dict(state=('rest',), cam=('p', (4.7, -5.0, 6.5), (.45, -.3, 6.35), 40), size=(2400, 1700), lamp=((2.8, -3.6, 5.2), 50)),
    '10_back_equipment': dict(state=('rest',), cam=('p', (3.6, 8.0, 10.6), (.3, 1.4, 9.3), 44), size=(2200, 2200)),
    '11_range_finder': dict(state=('rest',), cam=('p', (-5.2, -6.6, 12.2), (-.9, .3, 10.8), 48), size=(2600, 1600)),
    '12_entry_sequence': dict(sheet=[('entry', t) for t in (.4, 3.4, 8.2, 13.0, 17.0, 20.0, 25.0, 30.5)], cam=('o', 46, 10, .8, -2.6, 3.8, 8.6), cols=4, size=(960, 960)),
}
