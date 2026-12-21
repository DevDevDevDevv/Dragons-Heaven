import unreal, dh_scene as ds
def G():
    return [o for o in unreal.ObjectIterator(unreal.DHGraphicsSubsystem) if not o.get_name().startswith('Default__')][-1]
