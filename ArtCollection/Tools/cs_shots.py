"""the pictures of the Courser"""
_all = ((0, 3), (45, 8), (90, 3), (135, 8), (180, 3), (225, 8), (270, 3), (20, 60))
SHOTS = {
    '01_presentation': dict(state=('rest',), cam=('o', -38, 5, 0, -.1, 4.95, 12.2), size=(2200, 2300)),
    '02_presentation_rear': dict(state=('rest',), cam=('o', 142, 12, 0, .1, 4.95, 12.2), size=(2200, 2300)),
    '03_running': dict(state=('pose', 'run'), cam=('o', 66, 5, 0, -.3, 4.75, 12.6), size=(2600, 2200)),
    '04_turnaround': dict(sheet=[('rest',)] * 8, cams=[('o', az, el, 0, -.1, 4.8, 12.4) for az, el in _all], cam=None, cols=4, size=(900, 960)),
    '05_cockpit_open': dict(state=('entry', 9.4), cam=('o', 38, 10, .2, -1.6, 3.0, 7.6), size=(2000, 2000)),
    '06_cockpit_interior': dict(state=('pose', {'canopy': (0, -78, 0)}), cam=('p', (1.9, -3.7, 8.0), (0, -1.5, 5.75), 42), size=(2000, 1800), lamp=((.8, -3.6, 8.6), 90)),
    '07_pilot_on_the_lift': dict(state=('entry', 18.4), cam=('p', (3.0, -5.6, 2.1), (0, -1.5, 1.25), 50), size=(2000, 1800), lamp=((1.5, -5.0, 3.4), 70)),
    '08_carbine': dict(state=('rest',), cam=('p', (-7.4, -5.6, 5.4), (-2.0, -1.9, 4.75), 48), size=(2400, 1600)),
    '09_mechanical_details': dict(state=('rest',), cam=('p', (4.9, 3.7, 4.0), (1.2, .5, 3.6), 42), size=(2400, 1600), lamp=((5.0, 4.0, 4.6), 160)),
    '10_engines_and_sail': dict(state=('rest',), cam=('o', 150, 16, 0, 1.3, 7.2, 7.4), size=(2000, 2000)),
    '11_sensor_head': dict(state=('rest',), cam=('p', (3.0, -7.4, 5.7), (0, -3.7, 5.3), 55), size=(2000, 1600)),
    '12_entry_sequence': dict(sheet=[('entry', t) for t in (.4, 4.2, 7.6, 11.0, 14.6, 17.6, 20.2, 26.6)], cam=('o', 40, 8, .3, -1.6, 3.6, 8.4), cols=4, size=(900, 1000)),
}
