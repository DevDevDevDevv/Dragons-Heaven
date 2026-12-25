"""im_build.py : the people of the Imperial airship through Avocet's assembly line (av_build.py), as tp_build.py does it for the trooper.
Which figure is named first: officer, captain, colonel, engineer, steward, medic, guard.
  -- <kind> look <workdir> <out.png> <w> <h> <spp> "az,el,x,y,z,scale[;...]" [pose]
  -- <kind> pack <workdir> <texture size>
  -- <kind> grey <out.png> "az,el,x,y,z,scale[;...]"                           shape only, before anything is painted
Paint first with: av_tex.py -- <workdir> <size> im_kit_<kind>"""
import sys, os
W = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [W, os.path.join(W, 'dh_people')]
import av_build as AB, im_body, rd_build
KINDS = dict(officer=('Character07_Officer', 'ImpOfficer'), captain=('Character08_Captain', 'ImpCaptain'), colonel=('Character09_Colonel', 'ImpColonel'), engineer=('Character10_Engineer', 'ImpEngineer'),
             steward=('Character11_Steward', 'ImpSteward'), medic=('Character12_Medic', 'ImpMedic'), guard=('Character13_Guard', 'ImpGuard'), gunner=('Character14_Gunner', 'ImpGunner'),
             # the same coats with other people in them
             officer_b=('Character07_OfficerB', 'ImpOfficerB'), officer_c=('Character07_OfficerC', 'ImpOfficerC'), engineer_b=('Character10_EngineerB', 'ImpEngineerB'), engineer_c=('Character10_EngineerC', 'ImpEngineerC'),
             steward_b=('Character11_StewardB', 'ImpStewardB'))


def use(kind):
    im_body.KIND = kind
    AB.NAME, AB.SHORT = KINDS[kind]
    AB.SLOTS = ['Cloth', 'Gear', 'Skin']                  # the skin has a material of its own, the one of her face
    AB.ATLAS = dict(Cloth='B', Gear='A', Skin='A')
    AB.MODS = ('im_body',)
    AB.MORPHS = ['blink', 'open', 'wide', 'round', 'smile', 'brow']
    AB.slot = lambda p: 'Skin' if p.group == 'Head' else 'Cloth' if p.atlas == 'B' else 'Gear'
    AB.CLIPS = False
    AB.PAINT = 'im_paint.py'


rd_build.GREY.update(cap='#C9C0A0', capband='#2A3D33', cord='#C9A24C', lacquer='#201C1E', board='#2A3D33', ribbon='#7A2A2C', ribbon2='#3C4468', coat='#6E7F6A', trouser='#3C4468', hood='#30322E', plate='#B8923E', plate2='#2A3D33', cape='#7A2A2C', plume='#A03030', sash='#A83A34', white='#F4EFE2', iris='#4F7F86', ink='#231C1E', mouth='#7A3A34', line='#A0705C', lip='#CF8674',
                     brow='#3A2C26', metal='#8A8578', gold='#D0A548', glass='#7FA7A8', acc='#E6DCC4', second='#C9BB98', bottom='#4A4A52', paper='#EFE4C4', hose='#2B2927', frame='#4F5049', chrome='#B0ADA4', visor='#20242A', tabard='#7A2A2C', sole='#2E2622', wood='#8A6440')

if __name__ == '__main__' and '--' in sys.argv:
    a = sys.argv[sys.argv.index('--') + 1:]
    use(a[0])
    rd_build.grey(a[2], a[3]) if a[1] == 'grey' else AB.main(a[1:])
