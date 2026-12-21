"""tp_build.py : the Empire trooper through Avocet's assembly line (av_build.py): her skeleton, his own parts, two materials.
  -- look <workdir> <out.png> <w> <h> <spp> "az,el,x,y,z,scale[;...]" [pose]   textured studio pictures
  -- pack <workdir> <texture size>                                          game files: textures, .blend, FBX with three detail levels
Paint first with: av_tex.py -- <workdir> <size> tp_build"""
import sys, os
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W)
import av_build as AB
AB.NAME, AB.SHORT = 'Character02_Trooper', 'Trooper'
AB.SLOTS = ['Cloth', 'Gear']
AB.ATLAS = dict(Cloth='B', Gear='A')
AB.MODS = ('tp_body', 'tp_gear')
AB.slot = lambda p: p.group
AB.CLIPS = False                      # he moves with Avocet's clips
AB.PAINT = 'tp_paint.py'

if __name__ == '__main__' and '--' in sys.argv:
    AB.main(sys.argv[sys.argv.index('--') + 1:])
