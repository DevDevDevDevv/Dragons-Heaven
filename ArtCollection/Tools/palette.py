"""paint classes of the whole collection"""
# paint classes: sRGB hex, roughness, metallic
PALETTE = {
    'ivory':  ('#C4BAA3', .62, 0.0),   # faded cream armour
    'cream':  ('#B2A68B', .64, 0.0),
    'red':    ('#87493D', .62, 0.0),   # dusty red replacement plates
    'blue':   ('#677784', .62, 0.0),   # desaturated blue
    'green':  ('#6A6F58', .64, 0.0),   # military green repair
    'inner':  ('#6B665C', .72, 0.1),   # unpainted shell inside
    'groove': ('#4A4439', .85, 0.0),
    'frame':  ('#5D5A55', .55, 0.55),  # warm gray castings
    'steel':  ('#7B776E', .50, 0.80),
    'chrome': ('#A09D95', .28, 0.95),
    'bronze': ('#7A6643', .48, 0.75),
    'dark':   ('#2B2A29', .70, 0.35),  # charcoal internals
    'rubber': ('#232221', .85, 0.0),
    'hose':   ('#3C3835', .78, 0.0),
    'hosered': ('#6D3A30', .76, 0.0),
    'lens':   ('#3A2219', .10, 0.0),   # dark optic glass
    'amber':  ('#8C5423', .18, 0.0),   # lantern glass
    'leather': ('#69452F', .60, 0.0),  # seats, straps, boots
    'canvas': ('#8C7F60', .90, 0.0),   # bedrolls, packs
    'visor':  ('#A8702F', .10, 0.0),   # tinted windscreens and goggles
}

MATS = list(PALETTE)
