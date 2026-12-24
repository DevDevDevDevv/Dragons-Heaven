# The port wing, the rooms that go through several decks, and what else came with the floor plan of 24 December: hubs, rounds that close,
# short cuts one opens from the far side. Run by plan.py after the older decks.
def rooms_port():
    # ---- the port hull
    room('smithy', 'Smithy', 'Service', -10, 34, -58, -36, D2, 5, 0.45, 'smithy', 'An open hearth, an anvil, chains from the ceiling; sparks that go out before they reach the plates.')
    room('cable', 'Cable store', 'Service', 36, 62, -58, -36, D2, 5, 0.25, 'store', 'Drums taller than a person, a crooked way between them.')
    room('chapel', 'Chapel of the regiment', 'Crew', 36, 72, -58, -36, D3, 5, 0.4, 'chapel', 'Candles in shell cases, names scratched into the wall, a bell from a village nobody remembers.')
    room('trophy', 'Great hall', 'Works', -10, 34, -66, -36, D4, 13, 0.7, 'greathall',
         'Two storeys: a stair as wide as a street goes up to a landing and parts to left and right, a gallery runs all round. Between the columns stands what the Empire has brought home.')
    room('listening', 'Listening room', 'Works', 36, 84, -58, -36, D4, 5, 0.35, 'radio', 'Horns as tall as a person turned to the outer wall, people with their eyes shut.')
    room('library', 'Library', 'Officers', 36, 62, -58, -36, D5, 6, 0.6, 'library', 'Shelves to the ceiling, a fire, chairs one does not get out of.')
    room('smoking', 'Smoking room', 'Officers', 64, 86, -58, -36, D5, 6, 0.45, 'wardroom', 'Green cloth under a low lamp, blue air, a bear that looks surprised.')
    room('portraits', 'Corridor of the emperors', 'Officers', 70, 77, -34, -14, D5, 6, 0.55, 'corridor', 'Nine emperors in gold frames. The tenth frame is empty and has been dusted.')
    room('guests', 'Guest cabins', 'Officers', 36, 84, -88, -60, D5, 6, 0.5, 'cabins', 'For people who are fetched, and for people who come by themselves. The bolts are on the outside.',
         [((x, -88, D5 + 2.2), 3.2, 2.0, 'y-') for x in (40, 50, 60, 70, 80)])
    room('adjutant', 'Adjutants\' office', 'Command', -24, 4, -31, -12, D6, 5, 0.7, 'office', 'Typewriters in rows, a tray for every general.')
    room('garden', 'Winter garden', 'Command', -10, 34, -58, -36, D6, 9, 0.8, 'garden', 'Under a roof of glass: orange trees, a basin with fish, gravel that can be heard.')
    rooms['garden']['roof'] = 'glass'
    # ---- the starboard hull
    room('tanks', 'Water tanks', 'Service', -30, 20, 36, 58, D2, 5, 0.3, 'pumps', 'Round tanks, sweating; what drips is caught in tin cups.')
    room('ribwalk', 'Rib walk', 'Works', 36, 84, 36, 53, D4, 5, 0.25, 'ribs', 'Not a room but the space between the wall and the skin of the ship: ribs like those of a whale, a plank way, the wind outside.')

    # ---- rooms that go through several decks
    rooms['hold']['name'] = 'Deployment bay'
    rooms['hold']['look'] = ('Where the hover tanks stand on their cradles before they are let down. In front the whole nose of the ship is one shaft, forty metres up to the ceiling, '
                             'with walkways across it on four decks, a crane at the top and a tank hanging on its chains.')
    goes_up('hold', 86, -28, 108, 28, 44)
    W1, W4, W5 = 12, D3, D4
    level('hold', W1, [62, 1, 66, 12], [66, 9, 85, 12], [82, -28, 85, 28], [66, -28, 108, -24.5], [74, 24.5, 108, 28], [87, -24.5, 90, -22.5])
    level('hold', D2, [86, -28, 108, -25], [86, -28, 89, 28], [86, 25, 108, 28], [101.5, -25, 104, -22.5])
    for z in (D3, D4):
        level('hold', z, *([[86, 3.4, 89, 28], [86, -28, 89, -3.4], [89, 9, 98, 12], [89, -12, 98, -9], [95.4, -9, 98, 9]] + ([[89, 25, 91, 28]] if z == D3 else [[89, 22, 103, 25], [100, 25, 103, 28]])))
    flight('hold', (64, -9, D1), (64, 1, W1), 2)
    flight('hold', (90, -23.4, W1), (101.5, -23.4, D2))
    flight('hold', (91, 26.5, D3), (100, 26.5, D4))

    level('cargo', W1, [14, -28, 60, -23.5], [14, 25, 60, 28], [57, -28, 60, 28], [14, -28, 17, 28], [42, -23.5, 44.5, 25], [37, 23, 39.5, 25])
    flight('cargo', (27, 23.9, D1), (37, 23.9, W1))
    rooms['cargo']['look'] = 'Crates in high rows, walkways above them, a crane on rails under the ceiling, a loading door to port. Who walks above sees every lane but one.'

    rooms['engine']['name'] = 'Engine hall'
    rooms['engine']['look'] = 'Three engines as large as houses, a wheel of ten metres turning over them, catwalks on four heights, pipes thicker than a person, a warm light that beats.'
    goes_up('engine', -104, -24, -62, 24, 37)
    level('engine', W1, [-98, -9, -36, -6], [-98, 6, -36, 9], [-101, -9, -98, 9], [-36, -9, -33, 10], [-79, -10.9, -76.5, -9])
    level('engine', D2, [-65, -16, -62, 16], [-68, -16, -65, -14])
    level('engine', D3, [-65, -5.4, -62, 8], [-68, -5.4, -65, -3], [-68, 5.6, -65, 8])
    level('engine', D4, [-68, 16.6, -62, 20])
    flight('engine', (-34.5, 20, D1), (-34.5, 10, W1))
    flight('engine', (-76.5, -10, W1), (-65, -10, D2))
    flight('engine', (-66.5, -14, D2), (-66.5, -5.4, D3))
    flight('engine', (-66.5, 8, D3), (-66.5, 16.6, D4))

    level('trophy', 35, [5, -62, 19, -55])
    level('trophy', D5, [-10, -66, 34, -62], [-10, -40, 34, -36], [-10, -62, -6, -40], [30, -62, 34, -40], [24.5, -62, 30, -58.8], [-6, -62, -0.5, -58.8])
    flight('trophy', (12, -50, D4), (12, -55, 35), 7, 'steps.trophy.broad')
    flight('trophy', (19, -60.4, 35), (24.5, -60.4, D5), 3, 'steps.trophy.fore')
    flight('trophy', (5, -60.4, 35), (-0.5, -60.4, D5), 3, 'steps.trophy.aft')

    well('mess', 'crewhall', -15, -10, -3.9, 0.4)
    flight('mess', (-12.5, -2.2, D2), (-3.9, -2.2, D3), 3, 'steps.mess')
    rooms['mess']['look'] = 'Long tables, tin plates, and over them no ceiling but the crew hall with its railing: an open stair joins the two. In the middle the Emperor in iron, and somebody has hung a ladle on his hand.'

    level('archive', 41.4, [-42, -14, -22, -11.4], [-42, 11.4, -22, 14], [-42, -11.4, -39.4, 11.4], [-24.6, -11.4, -22, 11.4])
    rooms['archive']['look'] = 'Eight corners, two storeys: round shelves about a well of light, a ring of iron above them, plan chests, and in the middle under glass the drawing of Dragon Fire, on red.'

    goes_up('command', 62, -13, 84, 13, 56)
    level('command', 50.4, [62, -13, 71, 13])
    flight('command', (77.6, -12, D6), (71, -12, 50.4))
    flight('command', (77.6, 12, D6), (71, 12, 50.4))
    rooms['command']['look'] = 'Behind, an upper bridge with a periscope; before it, three steps up, a chair that looks out over everything; wheels, tubes, a map that is lit from below.'

    rooms['promenade']['h'] = 10
    rooms['promenade']['look'] = 'Palms in tubs, deck chairs, a balcony, a wall of glass with the sky behind it.'
    level('promenade', 43, [36, 36, 74, 40.5], [36, 40.5, 40.5, 88])
    flight('promenade', (46, 47.7, D5), (46, 40.5, 43), 2)

    # ---- forms
    cut_out('ribwalk', [36, 36, 73, 45])
    cut_out('library', [36, -42, 44, -36])
    cut_out('smithy', [22, -42, 34, -36])
    cut_out('tanks', [8, 50, 20, 58])
    chamfer('chapel', 6, 'fp fs')
    chamfer('trophy', 5, 'ap fp')
    chamfer('garden', 5, 'ap fp fs')          # the fourth corner stays whole: the door of the stair house opens there
    chamfer('smoking', 4)
    chamfer('archive', 3)
    chamfer('dome', 7)
    chamfer('surgery', 4, 'ap fp')
    chamfer('cipher', 3, 'ap')
    chamfer('listening', 5, 'fp')
    chamfer('washS', 4, 'as')
    chamfer('pump', 4, 'ap')
    chamfer('drying', 3, 'ap')


def forms_first():
    """Doors that lead from one gallery to the next."""
    door('hold', 'cargo', 62, 6, z=12)
    door('hold', 'checkpoint', 86, 8, z=D2)
    door('hold', 'sickbay', 86, 12, z=D3)
    door('hold', 'training', 86, -16, z=D3)
    door('hold', 'comms', 86, 10, z=D4)
    door('hold', 'records', 86, -10, z=D4)
    door('engine', 'enginecontrol', -62, -13, 1.6, z=D2)
    door('engine', 'drying', -62, 2, z=D3)
    door('engine', 'pump', -62, 18, lock=bolt('pump', 'pump'), z=D4)


def ways_port():
    door('mess', 'smithy', 0, -28, 2.4)
    door('smithy', 'cable', 34, -50, 2.4)
    door('cold', 'cable', 56.5, -28, 1.6, lock=bolt('cable', 'cable'))
    door('laundry', 'tanks', -24, 28)
    door('drillP', 'chapel', 34, -50, 2.4)
    door('training', 'chapel', 62.6, -28)
    door('machines', 'trophy', -6, -28)
    door('drawing', 'trophy', 14, -28, 3.4, 3.4)
    door('trophy', 'listening', 34, -50, 2.4)
    door('records', 'listening', 72, -28)
    door('comms', 'ribwalk', 78, 28, lock=bolt('ribwalk', 'ribwalk'))
    door('spares', 'ribwalk', 34, 49)
    door('research', 'trophy', 8, -28, 2.4, z=D5, lock=dict(id='ship.research', pins=5, bolt='research', key='staff'))
    door('trophy', 'library', 34, -50, 2.4, z=D5)
    door('library', 'smoking', 62, -47, 2.4)
    door('library', 'guests', 44, -58)
    door('smoking', 'guests', 78, -58)
    door('smoking', 'portraits', 73.5, -36, 2.4)
    door('inner', 'portraits', 73.5, -12, 2.4)
    door('gallery', 'adjutant', -10, -10)
    door('adjutant', 'garden', -3, -31, 2.4)
    door('cipher', 'chart', 38, -12, 1.6)
    # behind a panel: nobody but the commander uses it
    door('cabin', 'gallery', 14, 7.4, 1.4, 2.4, 'panel', lock=bolt('cabin', 'panel'))
    stair('port', -21, -44, [D2, D3, D4, D6], [('smithy', 'x', None), ('drillP', 'x', None), ('trophy', 'x', None), ('garden', 'x', bolt('garden', 'garden'))], flip=True)
    ladder('bay', 88.4, 20, 'hold', 'hold', 0, z=(D2, D3), lock=bolt('above', 'bay'))
    ladder('colonel', -41.3, 0, 'archive', 'towerfoot', 180, stops=[41.4], lock=dict(id='ship.hatch', pins=5, key='tower'))


def vents_port():
    vent('v.library', [(54, -59, D5 + V), (69, -59, D5 + V)], [(0, 'library', False), (1, 'guests', False), (1, 'smoking', False)], 'behind the books, under a guest\'s bed')


def things_port():
    # ---- smithy
    prop('hearth', 'smithy', 6, -56, 90, 2.4, 4.4, 2.6)
    prop('anvil', 'smithy', 6, -52.4, 0, 1.0, 0.5, 0.9)
    prop('workbench', 'smithy', 14.5, -56.8, 90, 1.0, 5.0, 0.9)
    prop('drum', 'smithy', -7.5, -55.5, 0, 1.8, 1.8, 1.4)
    place('smithy.anvil', 'smithy', 6, -51.2, -90, 'Work')
    place('smithy.bench', 'smithy', 14.5, -55.4, -90, 'Work')
    place('smithy.door', 'smithy', 2, -39, 180, 'Look')
    chest('smithy', 'Workshop', 32.8, -56, 180)
    lamp('smithy', 6, -53, None, 1.2, 'fire')
    lamp('smithy', 26, -51)
    man('smithy.one', 'Technician', 'Service', [('smithy.anvil', None, 30, 60), ('smithy.bench', None, 20, 40)])
    # ---- cable store
    for x, y in ((41, -55), (47, -55), (53, -55), (44, -41), (50, -41)):
        prop('cable_drum', 'cable', x, y, 0, 3.0, 2.4, 3.0)
    place('cable.mid', 'cable', 47, -48, 0, 'Look')
    chest('cable', 'Workshop', 60.6, -56.4, 135)
    lamp('cable', 44, -48)
    lamp('cable', 55, -47)
    # ---- water tanks
    for x in (-24, -14, -4):
        prop('water_tank', 'tanks', x, 53, 0, 5, 5, 4.2)
    for x in (-14, -4, 6):
        prop('water_tank', 'tanks', x, 41, 0, 5, 5, 4.2)
    prop('pump_block', 'tanks', 4.5, 54, 0, 3.4, 2.4, 1.8)
    place('tanks.pump', 'tanks', 4.5, 52.2, 90, 'Crank')
    place('tanks.aft', 'tanks', -27, 47, 0, 'Look')
    place('tanks.fore', 'tanks', 17.5, 47, 180, 'Look')
    chest('tanks', 'Crew', -28.8, 38, 45)
    chest('tanks', 'Workshop', 18.6, 38, 135)
    lamp('tanks', -18, 47)
    lamp('tanks', 4, 47)
    man('tanks.one', 'Technician', 'Service', [('tanks.pump', None, 30, 60), ('tanks.aft', None, 8, 15), ('tanks.fore', None, 8, 15)])
    # ---- chapel: the altar in the apse
    prop('altar', 'chapel', 69.4, -47, 180, 1.2, 4.0, 1.1)
    remember('chapel', 'A bell from a village nobody remembers, hung in a gun carriage', 57, -39.4, 1.6, 1.6, 2.2)
    pews = []
    for i, x in enumerate((44, 47, 50, 53)):
        for j, y in enumerate((-51, -43)):
            prop('bench', 'chapel', x, y, 90, 5.0, 0.45, 0.46)
            pews.append(place('chapel.pew%d' % (i * 2 + j + 1), 'chapel', x, y + (1 if j else -1), 0, 'Sit'))
    place('chapel.altar', 'chapel', 67.6, -47, 0, 'Look')
    place('chapel.door', 'chapel', 38.5, -47, 0, 'Look')
    chest('chapel', 'Crew', 37.4, -38, -45)
    lamp('chapel', 67, -47, None, 0.9, 'fire')
    lamp('chapel', 48, -47, None, 0.7, 'fire')
    man('chapel.one', 'Trooper', 'Crew', [(pews[1], None, 90, 160), ('chapel.altar', None, 20, 40)])
    man('chapel.two', 'Technician', 'Crew', [(pews[6], None, 200, 400)])
    # ---- great hall
    remember('trophy', 'The head of a machine from the other side of the sea, four metres high, on a plinth before the great stair', 12, -45.2, 3.2, 3.2, 5.2)
    for x in (-3, 4, 20, 27):
        for y in (-43, -53.5):
            if x in (4, 20) and y < -50:
                continue
            prop('case', 'trophy', x, y, 0, 2.6, 1.0, 1.3)
    for x in (-6, 30):
        for y in (-41, -51):
            prop('column', 'trophy', x + (.5 if x < 0 else -.5), y, 0, 0.9, 0.9, 6)
    desk('trophy', 'desk', 20, -39, -90)
    prop('barrier', 'trophy', 7.6, -47.6, 0, 1.4, 0.3, 1.1)
    prop('barrier', 'trophy', 16.4, -47.6, 0, 1.4, 0.3, 1.1)
    place('trophy.guard1', 'trophy', 7.8, -46.2, 90, 'Guard')
    place('trophy.guard2', 'trophy', 16.2, -46.2, 90, 'Guard')
    place('trophy.aft', 'trophy', -8, -47, 180, 'Look')
    place('trophy.fore', 'trophy', 32, -47, 0, 'Look')
    place('trophy.cases', 'trophy', -3, -51.8, -90, 'Look')
    place('trophy.up1', 'trophy', -8, -50, 0, 'Look', z=D5)
    place('trophy.up2', 'trophy', 12, -38, -90, 'Look', z=D5)
    place('trophy.up3', 'trophy', 32, -54, 180, 'Look', z=D5)
    place('trophy.up4', 'trophy', 12, -64, 90, 'Look', z=D5)
    chest('trophy', 'Command', 12, -60.8, 90, z=D4)
    chest('trophy', 'Ammunition', -8.8, -37.4, -45)
    for x in (0, 24):
        lamp('trophy', x, -48, 11)
    lamp('trophy', 12, -56, 9, 1.2)
    man('trophy.guard1', 'Trooper', 'Works', [('trophy.guard1', None, 40, 70), ('trophy.aft', None, 10, 18)])
    man('trophy.guard2', 'Trooper', 'Works', [('trophy.guard2', None, 40, 70), ('trophy.fore', None, 10, 18)])
    man('trophy.desk', 'Sergeant', 'Works', [('trophy.desk', None, 60, 120)])
    man('trophy.guest', 'Officer', 'Works', [('trophy.cases', None, 20, 40), ('trophy.up4', None, 20, 40)])
    beat('trophy.round', 'Trooper', 'Works', ['trophy.up1', 'trophy.up2', 'trophy.up3', 'trophy.up4'])
    # ---- listening room
    for x in (42, 50, 58, 66):
        prop('horn', 'listening', x, -56, 90, 2.6, 2.6, 3.4)
    sets = [console('listening', 'set%d' % (i + 1), x, -52.6, -90, 3.0) for i, x in enumerate((42, 50, 58, 66))]
    prop('map_table', 'listening', 54, -44, 0, 4.0, 2.2, 0.95)
    prop('files', 'listening', 83, -46, 90, 8, 0.9, 2.6)
    place('listening.map', 'listening', 54, -41.6, -90, 'Order')
    place('listening.fore', 'listening', 79, -40, 180, 'Look')
    chest('listening', 'Research', 76.4, -56.6, 90)
    for x in (46, 62, 77):
        lamp('listening', x, -47, None, 0.8, 'cold')
    man('listening.one', 'Technician', 'Works', [(sets[0], None, 60, 120), (sets[1], None, 60, 120)])
    man('listening.two', 'Technician', 'Works', [(sets[2], None, 60, 120), (sets[3], None, 60, 120)])
    man('listening.chief', 'Officer', 'Works', [('listening.map', None, 40, 80), ('listening.fore', None, 10, 20)])
    # ---- rib walk
    for x, y in ((44, 51.8), (60, 46.2), (75, 38)):
        prop('crate', 'ribwalk', x, y, 0, 1.6, 1.6, 1.4)
    place('ribwalk.aft', 'ribwalk', 38, 49, 0, 'Look')
    place('ribwalk.bend', 'ribwalk', 80, 49, 180, 'Look')
    chest('ribwalk', 'Workshop', 82.6, 51.6, -135)
    lamp('ribwalk', 50, 49, None, 0.5)
    lamp('ribwalk', 78, 44, None, 0.5)
    man('ribwalk.one', 'Technician', 'Works', [('ribwalk.aft', None, 15, 30), ('ribwalk.bend', None, 20, 40)])
    # ---- library
    shelves('library', (47, 55), (-42, -52.5), 90, 6, 'shelf', 3.4, 0.9)
    prop('fireplace', 'library', 51, -37, -90, 1.4, 3.2, 2.6)
    remember('library', 'A globe as tall as a person: the sea is worn away where fingers have crossed it', 40, -46, 2.2, 2.2, 2.6)
    for x, y, a in ((49.8, -40.6, 80), (52.2, -40.6, 100)):
        prop('armchair', 'library', x, y, a, 0.9, 0.9, 0.46)
    desk('library', 'desk1', 58.6, -54, 180)
    place('library.chair', 'library', 49.8, -40.6, 80, 'Sit')
    place('library.shelf', 'library', 51, -52.5, 0, 'Look')
    place('library.aft', 'library', 38, -51, 0, 'Look')
    place('library.fore', 'library', 60, -45, 180, 'Look')
    chest('library', 'Officer', 37.4, -56.4, 45)
    chest('library', 'Archive', 60.6, -37.4, -135)
    lamp('library', 42, -50)
    lamp('library', 58, -47)
    lamp('library', 51, -40, None, 0.8, 'fire')
    man('library.reader', 'Officer', 'Officers', [('library.chair', None, 200, 400)])
    man('library.clerk', 'Technician', 'Officers', [('library.desk1', None, 50, 100), ('library.shelf', None, 15, 30)])
    # ---- smoking room
    prop('billiard', 'smoking', 71, -50, 0, 3.4, 1.9, 0.9)
    prop('round_table', 'smoking', 80, -45, 0, 1.6, 1.6, 0.76)
    for i, (x, y, a) in enumerate(((80, -46.6, 90), (80, -43.4, -90), (81.6, -45, 180))):
        prop('chair', 'smoking', x, y, a, 0.5, 0.5, 0.46)
        place('smoking.seat%d' % (i + 1), 'smoking', x, y, a, 'Sit')
    prop('counter', 'smoking', 85, -50, 90, 3.4, 0.8, 1.05)
    remember('smoking', 'A bear on its hind legs with a tray for cards; it looks surprised', 66.4, -41, 1.4, 1.4, 2.8)
    place('smoking.cue', 'smoking', 71, -48, -90, 'Talk')
    place('smoking.cue2', 'smoking', 68.2, -50, 0, 'Look')
    chest('smoking', 'Officer', 72.2, -57.3, 90)              # the shaft comes out at x 69
    lamp('smoking', 71, -50, 2.8)
    lamp('smoking', 80, -45, 2.8)
    man('smoking.one', 'Officer', 'Officers', [('smoking.seat1', None, 80, 140), ('library.fore', None, 20, 40)])
    man('smoking.two', 'Officer', 'Officers', [('smoking.seat2', None, 100, 200)])
    man('smoking.three', 'Officer', 'Officers', [('smoking.cue', None, 25, 50), ('smoking.cue2', None, 10, 20)])
    # ---- corridor of the emperors
    place('portraits.mid', 'portraits', 73.5, -24, 90, 'Look')
    place('portraits.end', 'portraits', 73.5, -31, 90, 'Look')
    lamp('portraits', 73.5, -28, None, 0.7)
    lamp('portraits', 73.5, -19, None, 0.7)
    remember('portraits', 'Nine emperors in gold frames whose eyes follow one; the tenth frame is empty')
    # ---- guest cabins
    for x in (45, 55, 65, 75):
        prop('partition', 'guests', x, -84, 90, 7.6, 0.15, 2.6)
    for x in (40, 50, 60, 70, 80):
        prop('bed', 'guests', x - 1, -86.6, 0, 2.0, 1.0, 0.55)
        prop('desk', 'guests', x + 3, -83, 0, 0.8, 1.2, 0.78)
    for x in (52, 58, 72):
        prop('partition', 'guests', x, -65, 90, 6, 0.15, 2.6)
    place('guests.bed', 'guests', 59, -86.6, 0, 'Sleep')
    place('guests.aft', 'guests', 38.5, -74, 0, 'Look')
    place('guests.fore', 'guests', 81.5, -74, 180, 'Look')
    place('guests.door', 'guests', 50, -77.6, -90, 'Guard')
    remember('guests', 'A door with seven bolts among doors with one', 70, -79.8, 1.2, 0.2, 2.4)
    chest('guests', 'Officer', 82.6, -86.4, 135)
    chest('guests', 'Command', 37.4, -61.6, -45)
    for x in (42, 60, 76):
        lamp('guests', x, -74)
    man('guests.sleeper', 'Officer', 'Officers', [('guests.bed', None, 300, 600)])
    man('guests.guard', 'Trooper', 'Officers', [('guests.door', None, 40, 80), ('guests.fore', None, 10, 20), ('guests.aft', None, 10, 20)])
    # ---- adjutants
    desk('adjutant', 'desk1', -19, -17, 0)
    desk('adjutant', 'desk2', -19, -22, 0)
    desk('adjutant', 'desk3', -19, -27, 0)
    prop('files', 'adjutant', -22.8, -21.5, 90, 10, 0.9, 2.6)
    prop('counter', 'adjutant', 1.6, -20, 90, 6, 0.8, 1.05)
    place('adjutant.mid', 'adjutant', -8, -22, 180, 'Order')
    chest('adjutant', 'Command', 2.6, -29.6, 135)
    lamp('adjutant', -16, -22)
    lamp('adjutant', -4, -22)
    man('adjutant.one', 'Officer', 'Command', [('adjutant.desk1', None, 60, 120)])
    man('adjutant.two', 'Technician', 'Command', [('adjutant.desk2', None, 60, 120)])
    man('adjutant.chief', 'Officer', 'Command', [('adjutant.mid', None, 40, 80), ('adjutant.desk3', None, 40, 80)])
    # ---- winter garden
    remember('garden', 'A fountain with old fish in it, four orange trees round it, and over everything glass', 12, -47, 5, 5, 2.4)
    for x, y in ((4, -53), (20, -53), (4, -41), (20, -41), (-4.5, -50), (28.5, -50)):
        prop('orange_tree', 'garden', x, y, 0, 1.4, 1.4, 3.6)
    for x, y in ((12, -55.5), (24, -38.2), (0, -55.5)):
        prop('planter', 'garden', x, y, 0, 4.4, 1.2, 0.8)
    prop('bench', 'garden', 12, -53.2, 0, 2.4, 0.45, 0.46)
    place('garden.bench', 'garden', 11.4, -53.2, 90, 'Sit')
    place('garden.aft', 'garden', -7, -45, 0, 'Look')
    place('garden.fish', 'garden', 15.6, -47, 180, 'Look')
    place('garden.pane', 'garden', 24, -56, -90, 'Look')
    chest('garden', 'Command', 32.8, -45, 180)
    lamp('garden', 2, -47)
    lamp('garden', 24, -47)
    man('garden.one', 'Officer', 'Command', [('garden.bench', None, 80, 160), ('garden.pane', None, 20, 40)])
    man('garden.guard', 'Guard', 'Command', [('garden.aft', None, 40, 80), ('garden.fish', None, 15, 30)])

    # ---- up on the walkways
    remember('hold', 'A hover tank hanging on four chains in the shaft of the nose, turning a little', 103.4, 0, 6, 8, 3.6, 17)
    place('hold.bridge', 'hold', 83.5, 0, 180, 'Look', z=12)
    place('hold.side', 'hold', 104, -26.4, 180, 'Look', z=12)
    place('hold.deck2', 'hold', 87.5, -12, 0, 'Look', z=D2)
    place('hold.deck2b', 'hold', 105, 26.4, 180, 'Look', z=D2)
    place('hold.deck3', 'hold', 96.8, 2, 0, 'Look', z=D3)
    place('hold.deck3b', 'hold', 87.5, 25, 0, 'Look', z=D3)
    place('hold.deck4', 'hold', 96.8, -2, 0, 'Look', z=D4)
    place('hold.deck4b', 'hold', 101.5, 26.4, 0, 'Look', z=D4)
    chest('hold', 'Ammunition', 107, 26.5, 180, z=D2)
    chest('hold', 'Armoury', 87.5, -26.8, 90, z=D4)
    beat('hold.high', 'TrooperShot', 'Hold', ['hold.bridge', 'hold.side', 'hold.deck2', 'hold.deck2b'])
    beat('hold.higher', 'Trooper', 'Works', ['hold.deck3', 'hold.deck3b', 'hold.deck4b', 'hold.deck4'])
    place('cargo.high1', 'cargo', 43.3, 0, 180, 'Look', z=12)
    place('cargo.high2', 'cargo', 58.5, -20, 180, 'Look', z=12)
    place('cargo.high3', 'cargo', 15.5, 10, 0, 'Look', z=12)
    chest('cargo', 'Ammunition', 15.4, -26.8, 90, z=12)
    beat('cargo.high', 'TrooperShot', 'Hold', ['cargo.high1', 'cargo.high2', 'cargo.high3'])
    remember('engine', 'The great wheel: ten metres of iron turning over the middle engine; its beat is heard through half the ship', -86, 0, 2.4, 10, 14, 9.5)
    place('engine.cat1', 'engine', -70, 7.5, 180, 'Look', z=12)
    place('engine.cat2', 'engine', -99.5, 0, 0, 'Look', z=12)
    place('engine.cat3', 'engine', -63.5, 10, 180, 'Look', z=D2)
    place('engine.cat4', 'engine', -63.5, 3, 180, 'Look', z=D3)
    chest('engine', 'Ammunition', -99.5, 7.6, -90, z=12)
    chest('engine', 'Workshop', -63.2, 18.3, 180, z=D4)
    man('engine.high', 'Technician', 'Engines', [('engine.cat1', None, 15, 30), ('engine.cat2', None, 15, 30), ('engine.cat3', None, 10, 20), ('engine.cat4', None, 10, 20)])
    remember('mess', 'The Emperor in iron, seven metres high; his head looks over the railing of the crew hall, and a ladle hangs on his hand', -8.6, -7.4, 1.8, 1.8, 7.4)
    place('crewhall.rail', 'crewhall', -9, 1.6, -90, 'Look')
    man('hall.rail', 'Trooper', 'Crew', [('crewhall.rail', None, 35, 60), ('crewhall.sofa2', None, 60, 110)])
    place('archive.ring', 'archive', -32, 13, -90, 'Look', z=41.4)
    chest('archive', 'Command', -22.6, 9.8, 180, z=41.4)
    prop('map_table', 'command', 66.4, -6, 90, 3, 1.8, 0.95, 4.4)
    remember('command', 'The periscope of the upper bridge: a column of brass from floor to ceiling', 67, 0, 1.2, 1.2, 5.2, 4.4)
    place('command.upper1', 'command', 70, -3, 0, 'Order', z=50.4)
    place('command.upper2', 'command', 68.6, 0, 180, 'Work', z=50.4)
    chest('command', 'Command', 63.2, 11.6, -45, z=50.4)
    man('command.watch', 'Officer', 'Command', [('command.upper2', None, 40, 80), ('command.upper1', None, 20, 40)])
    place('promenade.high', 'promenade', 60, 39.4, 90, 'Look', z=43)
    place('promenade.high2', 'promenade', 39, 80, 0, 'Look', z=43)
    chest('promenade', 'Command', 38, 86.6, -90, z=43)
