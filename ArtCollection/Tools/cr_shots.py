"""the pictures of the Carillon"""
F = (0, -.7, 4.9)
SHOTS = {
    '01_presentation': dict(state=('rest',), cam=('o', -34, 6, 0, -.9, 5.25, 13.3), size=(2200, 2400)),
    '02_presentation_rear': dict(state=('rest',), cam=('o', 148, 12, 0, -.4, 5.0, 12.6), size=(2200, 2400)),
    '03_firing_position': dict(state=('pose', 'fire'), cam=('o', 42, 5, 0, -1.0, 5.0, 12.8), size=(2200, 2400)),
    '04_turnaround': dict(sheet=[('rest',)] * 8, cams=[('o', az, el, 0, -.7, 5.3, 14.0) for az, el in ((0, 3), (45, 8), (90, 3), (135, 8), (180, 3), (225, 8), (270, 3), (20, 60))], cam=None, cols=4, size=(900, 960)),
    '05_cockpit_open': dict(state=('entry', 9.6), cam=('o', 32, 14, 1.0, -2.6, 3.45, 8.4), size=(2000, 2000)),
    '06_cockpit_interior': dict(state=('pose', 'board'), cam=('p', (1.75, -3.3, 7.0), (.98, -1.35, 5.0), 40), size=(2000, 1800), lamp=((.3, -3.6, 8.0), 90)),
    '07_pilot_seated': dict(state=('entry', 31.0), cam=('p', (2.2, -4.0, 6.7), (.98, -1.35, 5.2), 50), size=(2000, 1800), lamp=((.3, -3.6, 8.0), 90)),
    '08_cannon': dict(state=('rest',), cam=('p', (-7.4, -9.4, 6.3), (-1.1, -3.0, 4.75), 48), size=(2400, 1600)),
    '09_mechanical_details': dict(state=('rest',), cam=('p', (-4.6, -5.2, 3.2), (-.9, -.6, 3.5), 50), size=(2400, 1600), lamp=((-4.0, -6.0, 3.0), 160)),
    '10_back_equipment': dict(state=('rest',), cam=('o', 160, 14, 0, 1.6, 7.0, 7.6), size=(2000, 2000)),
    '11_leg_and_foot': dict(state=('rest',), cam=('o', 70, 8, 1.8, .2, 1.8, 4.6), size=(2000, 2000)),
    '12_entry_sequence': dict(sheet=[('entry', t) for t in (.4, 5.4, 9.4, 12.5, 16.5, 20.5, 25.5, 36.8)], cam=('o', 40, 10, 1.1, -2.6, 3.4, 8.6), cols=4, size=(900, 1000)),
}
