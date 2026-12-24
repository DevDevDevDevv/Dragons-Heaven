# What stands inside the six houses of the station. Run by plan.py after plan_station.py; only sprop() is used. A house's wall is .25 m thick inside its box;
# doors, places of people and the ways of the routes stay free: every piece is tried against them first and left out, with a word, if it would stand in the way.
y_left = []
b_h = lambda n: next(q for q in S['buildings'] if q['id'] == n)['h']


def y_ok(b, x, y, yaw, l, w):
    B = next(q for q in S['buildings'] if q['id'] == b)['box']
    A = m_rect(x, y, yaw, l, w)
    if not all(B[0] + .28 < p[0] < B[2] - .28 and B[1] + .28 < p[1] < B[3] - .28 for p in A):
        return False
    for d in S['doors']:
        if d['building'] == b:
            g = d['w'] / 2 + (.6 if d['w'] < 4 else .4)
            q = 2.2 if d['w'] < 4 else 7
            bx = (d['at'][0] - q, d['at'][1] - g, d['at'][0] + q, d['at'][1] + g) if d['along'] == 'x' else (d['at'][0] - g, d['at'][1] - q, d['at'][0] + g, d['at'][1] + q)
            if m_meet(A, m_box(*bx)):
                return False
    for p in S['places'].values():
        if m_meet(A, m_box(*p['at'][:2], *p['at'][:2], .7)):
            return False
    for q in S.get('switches', ()):
        if m_meet(A, m_box(*q['at'][:2], *q['at'][:2], 1.1)):
            return False
    for q in S.get('hides', ()):
        if m_meet(A, m_box(q[0], q[1], q[0], q[1], q[2])):
            return False
    for r in S.get('routes', ()):
        for a, c in zip(r['points'], r['points'][1:]):
            n = math.dist(a, c)
            if n > .1 and m_meet(A, m_rect((a[0] + c[0]) / 2, (a[1] + c[1]) / 2, math.degrees(math.atan2(c[1] - a[1], c[0] - a[0])), n, 1.5)):
                return False
    for q in S['gates']:
        if q['kind'] == 'pipe' and m_meet(A, m_box(q['to'][0] - 2.5, q['at'][1] - 1.4, q['to'][0] + 1, q['at'][1] + 1.4)):
            return False
    return not any(m_meet(m_rect(x, y, yaw, l, w, .02), m_rect(p[2], p[3], p[5], p[6], p[7])) for p in S['props'] if p[4] < 2)


def y_put(b, kind, x, y, yaw=0, l=1., w=1., h=1., z=0.):
    if z or y_ok(b, x, y, yaw, l, w):
        sprop(kind, round(x, 2), round(y, 2), yaw, l, w, h, z)
        return True
    y_left.append('%s %.0f %.0f' % (kind, x, y))
    return False


# ---- gatehouse -24 -12, 200 212: a desk by the slit, rifles, a bench
y_put('gatehouse', 'weapon_rack', -21.5, 200.75, 180, 3.2, .7, 2.0)
y_put('gatehouse', 'locker_row', -16.8, 200.7, 180, 3.5, .6, 2.0)
y_put('gatehouse', 'desk', -15.0, 205.0, 0, .8, 1.7, .78)
y_put('gatehouse', 'bench', -20.5, 211.3, 0, 2.4, .4, .46)
y_put('gatehouse', 'drawers', -23.35, 207.5, 90, 1.5, .6, 1.1)
y_put('gatehouse', 'switchboard', -23.4, 203.6, 90, 3.0, .5, 2.4)
y_put('gatehouse', 'stove', -13.4, 210.6, 0, 1.4, 1.4, 2.2)
# ---- barracks -152 -112, 158 206: beds in rows, tables, lockers
for i in range(9):
    for x, yaw in ((-150.6, 0), (-141.4, 180), (-139.2, 0)):
        y_put('barracks', 'bunk', x + (.15 if yaw == 0 else -.15), 161 + i * 3.1, yaw, 2.05, 1.0, 1.9)
        y_put('barracks', 'locker', x + (.1 if yaw == 0 else -.1), 162.35 + i * 3.1, yaw + 90, .55, .5, 1.9)
for i in range(3):
    for x in (-146, -138.5, -124):
        y = 194 + i * 3.8
        if y_put('barracks', 'table', x, y, 0, 4.2, .9, .78):
            y_put('barracks', 'bench', x, y - .85, 0, 4.2, .36, .46), y_put('barracks', 'bench', x, y + .85, 0, 4.2, .36, .46)
for y in (160.5, 164.5, 176, 180, 188.5):
    y_put('barracks', 'locker_row', -112.65, y, -90, 3.5, .6, 2.0)
for x, y in ((-128, 164), (-122, 178), (-128, 190)):
    if y_put('barracks', 'round_table', x, y, 0, 1.4, 1.4, .76):
        for a in (.4, 2.4, 4.5):
            y_put('barracks', 'chair', x + 1.05 * math.cos(a), y + 1.05 * math.sin(a), math.degrees(a) + 180, .5, .5, .46)
y_put('barracks', 'stove', -131, 176, 0, 1.6, 1.6, 2.2), y_put('barracks', 'washtubs', -146, 205.2, 0, 4.0, 1.0, .9), y_put('barracks', 'helmets', -122, 158.55, 180, 2.4, .5, 1.8), y_put('barracks', 'weapon_rack', -127, 158.7, 180, 3.2, .7, 2.0)
y_put('barracks', 'clothes_line', -118.6, 200.5, 0, 6, .5, 2.1), y_put('barracks', 'counter', -132, 205.2, 0, 5, .8, 1.05), y_put('barracks', 'barrels', -126.5, 205.0, 0, 2.2, 1.2, 1.2)
# ---- command 62 98, 168 204: a table of maps, the radio, files, a corner to sit
y_put('post', 'map_table', 80.2, 186, 0, 3.0, 4.4, .95)
for y in (170.5, 174, 180.5, 184):
    y_put('post', 'files', 97.1, y, -90, 3.4, .9, 2.6)
for i, y in enumerate((196, 198.6, 201.2)):
    y_put('post', 'console', 91.3, y, 0, .8, 2.4, 1.25)
for x in (66, 70, 74):
    y_put('post', 'bookcase', x, 168.65, 180, 2.6, .5, 2.7)
for x, y in ((68, 176), (68, 196), (88, 176), (76, 196)):
    y_put('post', 'desk', x + .55, y, 0, .8, 1.7, .78), y_put('post', 'chair', x - .45, y, 0, .5, .5, .46)
for x in (80, 84.5):
    y_put('post', 'switchboard', x, 203.4, 0, 3.0, .5, 2.4)
y_put('post', 'sofa', 66, 202.9, 0, 2.6, 1.0, .46), y_put('post', 'low_table', 66, 201.0, 0, 1.4, .7, .42), y_put('post', 'armour', 72, 203.1, -90, .9, .9, 2.4), y_put('post', 'bust', 82, 168.8, 90, .6, .6, 1.9), y_put('post', 'palm', 96.6, 202.6, 0, 1.2, 1.2, 3.2)
y_put('post', 'plan_chest', 90, 169.0, 180, 2.4, 1.1, 1.0), y_put('post', 'globe', 87.5, 190.5, 0, 1.4, 1.4, 1.6), y_put('post', 'weapon_rack', 62.8, 173.5, 90, 3.2, .7, 2.0), y_put('post', 'lamp_stand', 69.3, 201.6, 0, .5, .5, 1.9)
for x in (71, 89):
    for y in (178.5, 193.5):
        y_put('post', 'column', x, y, 0, 1.0, 1.0, b_h('post'))
for x, y, yaw, l in ((70.4, 173.6, 0, 5), (70.4, 198.4, 0, 5), (89.6, 173.6, 0, 5), (77.4, 198.4, 0, 4.4)):
    y_put('post', 'partition', x, y, yaw, l, .2, 2.1)
# ---- works -30 12, 166 196: a rotor on trestles, machines, benches along the walls
y_put('works', 'engine_stand', -8, 187.4, 0, 5, 3, 2.2), y_put('works', 'speeder_cradle', -22, 190.5, 0, 5.2, 2.6, 1.9), y_put('works', 'generator', 6.5, 170.0, 0, 3.4, 2.0, 2.3)
for y in (174, 178.6, 183.2):
    y_put('works', 'workbench', -28.9, y, 90, 3.2, .9, .95)
for x in (-24, -4.5, -1):
    y_put('works', 'shelf', x, 166.7, 180, 3.2, .7, 2.3)
y_put('works', 'lathe', 9.8, 181, 90, 3.6, 1.2, 1.4), y_put('works', 'gas_bottles', 11.2, 186.4, -90, 1.6, .5, 1.7), y_put('works', 'winch', -2, 179, 0, 3, 2.4, 1.3), y_put('works', 'crate_big', 7.5, 190.4, 0, 2.6, 2.4, 2.2), y_put('works', 'barrels', -12, 195.1, 0, 2.2, 1.2, 1.2)
y_put('works', 'trolley', -15.5, 182, 25, 1.4, .7, .95), y_put('works', 'rope_coils', -18, 195.2, 0, 1.8, 1.1, .8), y_put('works', 'locker_row', -23.5, 195.5, 0, 3.5, .6, 2.0), y_put('works', 'truck', -21, 173.5, 90, 7.5, 3.0, 2.8)
# ---- warehouse -152 -112, -78 6: rows of crates to the roof with lanes between them
for i, y in enumerate((-73, -67.6, -52.4, -27.2, -20.4, -13.6, -6.6, 1.2)):
    for j, x in enumerate((-147.6, -141.8, -136, -130.2, -124.4, -118.2)):
        h = (4.6, 2.6, 6.6, 2.6, 4.6)[(i * 3 + j * 2) % 5]
        if (i * 5 + j * 3) % 7 != 6:
            y_put('store', 'crate_big', x + (.3 if (i + j) % 2 else -.2), y, 0, 4.2, 3.0, h)
for x, y, yaw in ((-115.4, -45, 90), (-151, -60, 90), (-151, -24, 90), (-113.2, -14, -90), (-113.2, -4, -90)):
    y_put('store', 'sacks', x, y, yaw, 2.0, 1.1, 1.0)
for x, y in ((-134.5, -44), (-120.5, -40), (-128.5, -60.4), (-146, -46.8)):
    y_put('store', 'crates', x, y, 0, 3.4, 1.6, 1.4)
y_put('store', 'counter', -114.6, -18.2, 90, 3.4, .8, 1.05), y_put('store', 'barrels', -138, 4.9, 0, 2.2, 1.2, 1.2), y_put('store', 'winch', -128, -35.5, 0, 3, 2.4, 1.3)
# ---- pump house 118 144, 112 140
for x, y in ((124, 120), (131, 121.5), (124, 134), (131, 129.5)):
    y_put('pumps', 'pump_block', x, y, 0, 4, 3, 2.4)
y_put('pumps', 'water_tank', 139.6, 122.4, 0, 5, 5, 4.2), y_put('pumps', 'switchboard', 126.5, 112.6, 180, 3.0, .5, 2.4), y_put('pumps', 'workbench', 139, 112.9, 180, 3.2, .9, .95), y_put('pumps', 'gas_bottles', 122, 139.4, 0, 1.6, .5, 1.7), y_put('pumps', 'barrels', 128, 139.0, 0, 2.2, 1.2, 1.2), y_put('pumps', 'locker_row', 133, 139.4, 0, 3.5, .6, 2.0)
# ---- third round: what lay bare between the walls, seen in play on 24 December
MORE = dict(
    gatehouse=[('round_table', -18.2, 207.4, 0, 1.4, 1.4, .76), ('chair', -19.3, 207.2, 0, .5, .5, .46), ('chair', -17.6, 208.4, -120, .5, .5, .46), ('lamp_stand', -12.8, 201.0, 0, .5, .5, 1.9)],
    barracks=[('wall_bars', -113.0, 170.3, -90, 3, 1.2, 2.8), ('mat', -118.6, 169.6, 0, 6, 5, .05), ('vault_horse', -118.4, 171.0, 0, 1.8, .6, 1.3), ('dummy', -120.6, 168.0, 0, .8, .8, 1.9), ('dummy', -116.6, 168.0, 0, .8, .8, 1.9),
              ('partition', -136.8, 164, 90, 6, .15, 2.1), ('partition', -136.8, 172, 90, 6, .15, 2.1), ('partition', -136.8, 180, 90, 6, .15, 2.1), ('kit_pile', -146, 166, 90, 2.4, 1, 1), ('kit_pile', -146, 175.6, 90, 2.4, 1, 1), ('kit_pile', -146, 184.6, 90, 2.4, 1, 1),
              ('sofa', -131, 172.4, 180, 2.4, 1, .46), ('sofa', -134.2, 176, 90, 2.4, 1, .46), ('armchair', -128.2, 173.6, 120, .9, .9, .46), ('low_table', -131, 173.9, 0, 1.4, .7, .42), ('gramophone', -134.4, 173.4, 0, .8, .8, 1.3), ('lamp_stand', -128.6, 172.0, 0, .5, .5, 1.9),
              ('billiard', -123.6, 184.6, 0, 3.4, 1.9, .9), ('stool', -121.0, 184.0, 0, .4, .4, .5), ('stool', -126.2, 185.4, 0, .4, .4, .5), ('piano', -131.5, 184.6, 0, 1.7, .8, 1.35), ('stool', -131.5, 183.6, 0, .4, .4, .5), ('towel_rack', -142.4, 205.3, 0, 1.8, .5, 1.5),
              ('drawers', -134.6, 158.6, 180, 1.5, .6, 1.1), ('wall_bars', -113.0, 192.6, -90, 3, 1.2, 2.8), ('washtubs', -149.4, 205.2, 0, 3, 1, .9), ('stove', -141.8, 191.2, 0, 1.6, 1.6, 2.2), ('sacks', -113.6, 203.8, -90, 2, 1.1, 1)],
    post=[('plans_case', 80.2, 179.6, 90, 1.6, 2.2, 1.05), ('easel', 76.8, 184.2, 0, .9, 1, 1.9), ('easel', 76.8, 187.8, 0, .9, 1, 1.9), ('telescope', 95.8, 188.6, 0, 1.4, 1, 1.8), ('tube_rack', 84.6, 177.0, 0, 2.4, .6, 2), ('files', 74.4, 180.2, 0, 3.4, .9, 2.6),
          ('files', 74.4, 192.0, 0, 3.4, .9, 2.6), ('orange_tree', 63.6, 180.4, 0, 1.3, 1.3, 3.3), ('orange_tree', 63.6, 192.6, 0, 1.3, 1.3, 3.3), ('lamp_stand', 66.6, 174.8, 0, .5, .5, 1.9), ('lamp_stand', 66.6, 194.6, 0, .5, .5, 1.9), ('lamp_stand', 86.4, 174.6, 0, .5, .5, 1.9),
          ('lens_stand', 85.0, 197.6, 0, 2.6, 2.6, 2.4), ('desk', 84.2, 171.0, 0, .8, 1.7, .78), ('chair', 83.1, 171.0, 0, .5, .5, .46), ('drawing_table', 93.4, 178.0, 0, 1, 2, 1.2), ('drawing_table', 93.4, 183.2, 0, 1, 2, 1.2), ('stool', 92.3, 178.0, 0, .4, .4, .5), ('stool', 92.3, 183.2, 0, .4, .4, .5),
          ('bench', 63.2, 187.0, 90, 2.4, .4, .46), ('case', 88.4, 184.4, 90, 2.4, 1, 1.1), ('lion', 71.6, 186.4, 180, 2.4, 1.2, 2.2), ('radio_mast', 95.0, 193.2, 0, 3, 3, 4.6)],
    works=[('arm_stand', 4.6, 187.6, 0, 5, 3.4, 3), ('gun_frame', -10.5, 178.6, 90, 3, 1.6, 1.8), ('press', 10.2, 175.2, -90, 2, 1.4, 1.8), ('anvil', 5.4, 177.4, 0, 1, .7, .95), ('barrel', 7.2, 178.4, 0, .9, .9, 1.0), ('workbench', -13.2, 172.6, 0, 3.2, .9, .95), ('workbench', -13.2, 174.2, 180, 3.2, .9, .95),
           ('lathe', 1.2, 173.2, 0, 3.6, 1.2, 1.4), ('kit_pile', -27.8, 187.6, 90, 2.4, 1, 1), ('shelf', -9.0, 166.7, 180, 3.2, .7, 2.3), ('shelf', -14.0, 166.7, 180, 3.2, .7, 2.3), ('crates', 2.2, 194.8, 0, 3.4, 1.6, 1.4), ('drum', -26.6, 193.8, 0, 1.8, 1.8, 1.4), ('stool', -27.6, 175.6, 0, .4, .4, .5),
           ('stool', -27.6, 181.0, 0, .4, .4, .5), ('cable_drum', 9.6, 194.0, 0, 2, 1.6, 2), ('trolley', -6.0, 173.6, 60, 1.4, .7, .95), ('trolley', 4.0, 182.6, -20, 1.4, .7, .95), ('crate_big', -8.0, 193.4, 0, 2.6, 2.4, 2.2), ('tube_rack', -18.4, 166.8, 180, 2.4, .6, 2)],
    store=[('truck', -138.4, -33.6, 0, 7.5, 3, 2.8), ('cable_drum', -124.6, -46.6, 90, 2.6, 2, 2.6), ('cable_drum', -121.4, -46.6, 90, 2.6, 2, 2.6), ('cable_drum', -148.6, -40.0, 0, 2.6, 2, 2.6), ('desk', -118.0, -21.4, 0, .8, 1.7, .78), ('chair', -119.1, -21.4, 0, .5, .5, .46),
           ('files', -113.0, -23.4, -90, 3.4, .9, 2.6), ('lamp_stand', -117.8, -19.8, 0, .5, .5, 1.9), ('barrels', -133.2, -56.0, 0, 2.2, 1.2, 1.2), ('barrels', -115.0, -57.2, 0, 2.2, 1.2, 1.2), ('trolley', -128.6, -30.6, 30, 1.4, .7, .95), ('trolley', -140.8, -47.4, -40, 1.4, .7, .95),
           ('gas_bottles', -112.7, -39.0, -90, 1.6, .5, 1.7), ('gas_bottles', -112.7, -41.4, -90, 1.6, .5, 1.7), ('crates', -113.4, -50.6, 90, 3.4, 1.6, 1.4), ('sacks', -146.4, -34.8, 0, 2, 1.1, 1), ('rope_coils', -150.9, -43.0, 90, 1.8, 1.1, .8), ('crate', -131.4, -47.2, 15, 1.4, 1.4, 1.1), ('crate', -129.6, -46.2, -20, 1.4, 1.4, 1.1)],
    pumps=[('valve_tree', 119.0, 127.0, 90, 3.2, 1, 2.4), ('valve_tree', 133.0, 139.0, 0, 3.2, 1, 2.4), ('valve_tree', 142.8, 131.4, -90, 3.2, 1, 2.4), ('drum', 137.6, 135.6, 0, 1.8, 1.8, 1.4), ('rope_coils', 142.6, 137.4, 90, 1.8, 1.1, .8), ('locker', 118.7, 114.2, 90, .55, .5, 1.9), ('locker', 118.7, 115.0, 90, .55, .5, 1.9),
           ('desk', 134.6, 115.4, 0, .8, 1.7, .78), ('chair', 133.5, 115.4, 0, .5, .5, .46), ('stool', 138.6, 114.0, 0, .4, .4, .5), ('trolley', 127.8, 126.4, 25, 1.4, .7, .95)])
for b_, Q in MORE.items():
    for q in Q:
        kind, x, y, yaw, l, w, h = q
        if kind == 'mat':
            y_put(b_, *q, .001)                                                # lies under what stands on it
            continue
        at = 'wall_bars washtubs press shelf tube_rack valve_tree crates cable_drum rope_coils bench'.split()
        c_, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        for d in (0, .7, -.7, 1.4, -1.4, 2.1, -2.1, 2.8, -2.8, 3.5, -3.5):     # a wall piece slides along its wall, another looks for room around its place
            tries = [(d, 0)] if kind in at else [(d, 0), (0, d), (d, d)]
            hit = next(((x + u * c_ - v * s_, y + u * s_ + v * c_) for u, v in tries if y_ok(b_, x + u * c_ - v * s_, y + u * s_ + v * c_, yaw, l, w)), None)
            if hit:
                y_put(b_, kind, *hit, yaw, l, w, h)
                break
        else:
            y_left.append('NO ROOM %s %s' % (b_, kind))
y_in = len(S['props'])


# ---- outside: masts that hold the ship, stands for machines, huts of guards, lamps along the roads, pipes and platforms. The ship covers the yard 90 m to each side
# from 20 m above the ground on; nothing under her is higher than 8 m
def y_out(kind, x, y, yaw, l, w, h, grow=1.3):
    A = m_rect(x, y, yaw, l, w, grow)
    free = all(abs(p[0]) < hx_ - 2 and abs(p[1]) < hy_ - 2 for p in A)
    for b in S['buildings']:
        free = free and not m_meet(A, m_box(*b['box'], 1.6))
    for q in S['gates']:
        free = free and not m_meet(A, m_box(*q['at'], *q['at'], q['w'] / 2 + 6))
    for q in S['places'].values():
        free = free and not m_meet(A, m_box(*q['at'][:2], *q['at'][:2], .8))
    for q in S['yards'] + S['hides']:
        free = free and not m_meet(A, m_box(q[0], q[1], q[0], q[1], 9 if q in S['yards'] else q[2]))
    for r in S['routes']:
        for a, c in zip(r['points'], r['points'][1:]):
            n = math.dist(a, c)
            free = free and not (n > .1 and m_meet(A, m_rect((a[0] + c[0]) / 2, (a[1] + c[1]) / 2, math.degrees(math.atan2(c[1] - a[1], c[0] - a[0])), n, 1.2)))
    for q in WAYS:                                                            # ramp and gangways
        a, c = in_station(*q['at'][:2]), in_station(*q['out'][:2])
        n = math.dist(a, c)
        free = free and not (n > .1 and m_meet(A, m_rect((a[0] + c[0]) / 2, (a[1] + c[1]) / 2, math.degrees(math.atan2(c[1] - a[1], c[0] - a[0])), n + 8, q['w'] + 3)))
    free = free and not any(m_meet(A, m_rect(p[2], p[3], p[5], p[6], p[7])) for p in S['props'] if p[0] != 'gantry')
    if free:
        sprop(kind, x, y, yaw, l, w, h)
    else:
        y_left.append('%s %.0f %.0f' % (kind, x, y))
    return free


hx_, hy_ = S['half']
for y in (-78, -20, 46):
    for s in (-1, 1):
        for q in (0, 5, -5, 10, -10, 15):
            if y_out('mooring_mast', s * 102, y + q, 180 if s > 0 else 0, 5, 5, 28, .8):
                break
for x, y, yaw in ((-140, -160, 0), (-140, -176, 0), (140, -160, 180), (140, -174, 180), (-88, 204, -90), (-70, 176, -90)):
    n_ = len(S['props'])
    if y_out('mech_bay', x, y, yaw, 9, 11, 15, 1.):                           # drawn as one, walked round as three: a back and two sides
        S['props'].pop()
        a = math.radians(yaw)
        for k_, dx, dy, l, w in (('mech_back', -3.7, 0, 1.6, 11), ('mech_side', -.6, -4.55, 4.6, 1.9), ('mech_side', -.6, 4.55, 4.6, 1.9)):
            sprop(k_, round(x + dx * math.cos(a) - dy * math.sin(a), 2), round(y + dx * math.sin(a) + dy * math.cos(a), 2), yaw, l, w, 15)
for x, y, yaw in ((-15, 194.6, 0), (18, 210, 180), (-150, -25, 0), (-150, -56, 0), (-13, -146, 0), (13.5, -140, 180), (146, -108, 180), (-104, 156, 0), (112, 108, 180), (52, 160, 180)):
    y_out('guard_hut', x, y, yaw, 2.4, 2.4, 3.2, .6)
for x, y in [(sx * 11, y) for sx in (-1, 1) for y in (160, 178)] + [(sx * 47.5, y) for sx in (-1, 1) for y in range(-140, 150, 26)] + [(x, -31) for x in (-148, -106, -84, -62)] + [(x, -156) for x in (-90, -60, 60, 90)] + [(sx * 100, y) for sx in (-1, 1) for y in (100, 124, 148)]:
    y_out('lamp_post', x, y, 0 if x < 0 else 180, .6, .6, 7.2, .5)
for x, y, yaw, l in ((104, -34, 90, 12), (104, -4, 90, 12), (104, 26, 90, 12), (104, 58, 90, 12), (80, 96, 0, 12), (96, 96, 0, 12), (62, 112, 90, 12), (-20, 112, 0, 12), (-64, 60, 90, 12), (-64, -10, 90, 12), (72, 20, 90, 12), (72, -46, 90, 12)):
    y_out('pipe_run', x, y, yaw, l, 1.6, 1.25)
for x, y, yaw in ((-76, -22, 0), (-86, -6, 0), (-76, 22, 90), (-92, 58, 0), (60, 74, 0), (40, -120, 90), (-40, -120, 90), (-62, 128, 0)):
    if y_out('platform', x, y, yaw, 9, 6, .4):
        for dx, dy, k_, l, w, h in ((-2.6, 0, 'crate_big', 2.6, 2.4, 2.2), (.6, -1.2, 'crate', 1.5, 1.4, 1.2), (.8, 1.0, 'barrels', 2.2, 1.2, 1.2), (3.2, .2, 'crate', 1.4, 1.4, 1.1)):
            a = math.radians(yaw)
            sprop(k_, round(x + dx * math.cos(a) - dy * math.sin(a), 2), round(y + dx * math.sin(a) + dy * math.cos(a), 2), yaw, l, w, h, .4)
for x, y, yaw in ((-20, -152, 90), (24, -168, 90), (-110, 142, 0), (56, 150, 0), (-96, -46, 90), (30, 214, 90), (100, -118, 0), (-100, -118, 0)):
    y_out('sandbags', x, y, yaw, 5, 1.4, 1.2)
y_out('radar', 108, 190, 0, 5, 5, 7.5), y_out('radar', -100, 212, 200, 5, 5, 7.5), y_out('cable_drum', -30, 146, 0, 3.0, 2.4, 3.0), y_out('cable_drum', 88, -110, 0, 3.0, 2.4, 3.0), y_out('truck', -90, 170, 90, 7.5, 3.0, 2.8), y_out('truck', 60, 214, 0, 7.5, 3.0, 2.8)
print('the station: %d pieces in the houses, %d in the yard%s' % (y_in - 57, len(S['props']) - y_in, '; left out: ' + ', '.join(y_left) if y_left else ''))
