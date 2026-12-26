"""Machines in motion, heard (DHDriveSound.cpp, drive_sound.json). Short: one mech and the speeder on the open ground.

    import dh_drive_sound_test as t
    t.mech()       # stands, walks, halts, burns, lets go and slides, jumps and hovers, comes down hard
    t.car()        # sets off, full speed between two rows of posts, air brake, a turn; then she stands and it goes by her
Every half second the measures and the loudness of every voice are written down; recordings in Saved/BouncedWavFiles/sound/drive_*.wav,
measured by ArtCollection/Tools/snd_heard.py: nothing may be clipped in either ear."""
import unreal
import dh_play as p
from dh_interact_test import check
from dh_sound_test import tape, fired
from dh_watch_test import say, go

AT = (0, -40000, 700)                                                  # the open ground of dh_mech_test
ear = lambda: p.sub(unreal.DHDriveSoundSubsystem)
H = {}


def there(yaw=0):
    def f():
        p.me().set_actor_location(unreal.Vector(*AT), False, True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-5, yaw=yaw))
    return f


def told(a, b, step=.5):
    return [(a + step * i, lambda: say(ear().report())) for i in range(int((b - a) / step))]


def mech(which=4, name='mech'):
    t = 7.0
    def up():
        a = p.me()
        a.set_actor_location(a.get_actor_location() + unreal.Vector(0, 0, 4200), False, True)
    go([(2.5, there()), (3.0, p.board(which)), (5.6, there())] + tape('drive_' + name, 25.0)(t) + told(t + .3, t + 25)
       + [(t + 1.0, p.key('W', 2.6)), (t + 5.0, p.key('W+LeftShift', 3.4)), (t + 11.0, p.key('W+LeftShift', 1.6)), (t + 12.8, p.key('D+LeftShift', 1.6)),
          (t + 16.5, p.key('SpaceBar', 1.6)), (t + 21.0, up),
          (t + 25.3, fired('LoopMechEngine', 'LoopThrust', 'LoopThrustHigh', 'LoopMechSkid', 'ThrustStart', 'ThrustEnd', 'MechBrake', 'MechHalt')),
          (t + 25.4, lambda: check(any(n in p.sub(unreal.DHSoundSubsystem).report() for n in ('MechFoot ', 'MechFootHeavy ')), 'steps')),
          (t + 25.5, lambda: check(any(n in p.sub(unreal.DHSoundSubsystem).report() for n in ('LandFull ', 'LandCrash ')), 'landings')), (t + 25.7, lambda: say('over'))])
mech.long = 60


def posts():
    """two rows of thin posts along the way, 30 m apart in each; the speeder wanders to its left by some 2.6 cm for each metre, and so do they"""
    post = unreal.load_asset('/Engine/BasicShapes/Cylinder')
    for i in range(26):
        at = unreal.Vector(AT[0] + 9000 + 1500 * i, AT[1] - .026 * (9000 + 1500 * i) + (780 if i % 2 else -780), AT[2])
        a = unreal.DHAssetTools.spawn_in_play(p.world(), unreal.StaticMeshActor, unreal.Transform(location=at, rotation=unreal.Rotator(), scale=unreal.Vector(1, 1, 1)))
        c = a.static_mesh_component
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_static_mesh(post)
        c.set_world_scale3d(unreal.Vector(.3, .3, 60))

def car():
    t = 9.0

    def bring():
        p.bench().set_ai(False)
        H['v'] = p.bench().spawn_vehicle(1)
        H['v'].board(p.pc())

    def start():
        H['v'].set_actor_location(unreal.Vector(*AT), False, True)
        H['v'].set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=0), True)
        p.pc().set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=0))

    def off():
        """she stands beside the way and it comes along by itself, 60 m a second"""
        H['v'].leave()

    def by():
        me = p.me().get_actor_location()
        v = H['v']
        v.set_actor_location(me + unreal.Vector(-4500, 700, 150), False, True)
        v.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=0), True)
        v.body.set_physics_linear_velocity(unreal.Vector(6000, 0, 0))
    go([(2.5, there()), (3.4, bring), (4.2, posts), (5.0, start)] + tape('drive_car', 21.0)(t) + told(t + .3, t + 21)
       + [(t + 1.0, p.key('W', 11.0)), (t + 5.0, p.key('LeftShift', 6.5)), (t + 12.0, p.key('SpaceBar', 2.0)), (t + 15.0, p.key('W', 5.5)), (t + 17.0, p.key('D', 1.6)), (t + 18.6, p.key('A', 1.6)),
          (t + 21.3, fired('LoopSkim', 'LoopSkimHigh', 'LoopSkimTop', 'LoopCushion', 'LoopAirBrake', 'SkimBurst', 'SkimBrake', 'LoopRush', 'LoopRushHigh', 'RushPast')),
          (t + 21.4, lambda: check(ear().count_passed() >= 14, 'posts that went by: %d of 26' % ear().count_passed())),
          (t + 24.0, off)] + tape('drive_past', 5.0)(t + 26.0) + [(t + 26.4, by)] + told(t + 26.5, t + 30, .25)
       + [(t + 31.4, fired('MachinePast')), (t + 31.6, lambda: say('over'))])
car.long = 60
