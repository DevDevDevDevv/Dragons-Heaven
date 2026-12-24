# Clothing

What the player wears is put together from separate garments. Each garment is its own mesh on the player's skeleton and follows the body's pose, so every animation works with every garment. Her first clothes are parts of her own mesh, which can be hidden one by one.

| What | Where |
|---|---|
| Item book (names, prices, colours, what covers what) | `Content/DragonsHeaven/Data/clothing.json` |
| Data types | `Source/MyProject/DHWardrobeData.h` |
| Owning, wearing, colours, outfits, drawing | `Source/MyProject/DHWardrobe.h/.cpp` (`UDHWardrobe`) |
| Meshes, paint, materials in the game | `Content/DragonsHeaven/Clothing/` |
| Models and painting (Blender scripts) | `ArtCollection/Tools/dh_wear/` |
| FBX and painted sheets | `ArtCollection/Characters/Clothing/` |
| Import into Unreal | `Content/Python/dh_wardrobe.py` |

## Slots

`Head, Upper, Lower, Feet, Hands, Outer, Accessory`. Accessories have a place as well (`Neck, Waist, Face, Back`), one garment at each. Upper, lower and feet are never empty: taking the last one off is refused, with a reason the player can read.

## For the inventory and the store

`UDHWardrobe::Get(Context)` holds the only list of owned clothes.

- Owned: `Owns(Id)`, `GetOwned()`, `Give(Id)`. `Give` takes no money.
- Worn: `Worn(Slot, Place)`, `IsWorn(Id)`, `WornAll()`, `Wear(Id, Tint = -1)`, `TakeOff(Id)`, `WhyNotWear(Id)`, `WhyNotTakeOff(Id)`.
- Colours: `TintOf(Id)`, `Dye(Id, Tint)`. Every colour of an owned garment is free.
- Trying on in a shop: `Try(Id, Tint)`, `Tried()`, `EndTry()`. Nothing is saved.
- Outfits 0 to 5: `HasOutfit`, `OutfitOf`, `SaveOutfit`, `WearOutfit`, `ClearOutfit`.
- `OnChanged` fires after each of these; the figure in the world has changed by then.
- `DressFigure(Mesh, {Id: Tint})` and `Undress(Mesh)` dress any mesh component that carries `SK_Avocet`.

To buy: check `Owns`, take the Marks, `Give`, then `Wear` if wanted. It is all saved with the player's record.

Console, for tests: `dh.Wear <garment> [colour]`, `dh.Wear off <garment>`, `dh.Wear all`.

## The item book

```json
{"id": "LinenShirt", "slot": "Upper", "name": "Linen shirt", "text": "...", "collection": "City", "marks": 90,
 "mesh": "/Game/DragonsHeaven/Clothing/SK_Wear_LinenShirt.SK_Wear_LinenShirt",
 "covers": ["Arm"],
 "tints": [{"name": "Cream", "colour": "#E6DAB9", "second": "#D9CBA6", "trim": "#B98F5C", "weave": 0, "shine": 0}]}
```

- `tints`: the first is the one it is sold in. `weave`: 0 plain, 1 stripes, 2 bands, 3 check, 4 lozenges, 5 zigzag, woven in `second` and `trim`. `shine`: 0 to 1, for leather and oilcloth. A new colour is a new line here and nothing else.
- `own`: parts of the player's own mesh that this garment consists of (her first clothes). `key`: the colour these were painted in, which another colour replaces.
- `wrist`: half the width in cm of the left wrist with this on, measured with `dh_wear/wr_probe.py`, so that the watch lies on top of it.

The book is read again at every start of play, so a change in it needs no restart of the editor.

## What covers what

Every material slot of every garment ends in the name of a part: `W_Dye_Sleeve` is the part `Sleeve`. A garment lists in `covers` the parts that nobody sees while it is worn; these are not drawn, on whichever garment they are. That is what keeps a sleeve from coming through a coat. A garment never covers its own parts.

A part named `XAlt` is drawn only while `X` is covered: `StrapAlt` is the strap that lies on top of a thick coat, `CuffAlt` the trouser leg that goes into a boot.

Parts in use: `Body, Upperarm, Sleeve, Collar, Tail` (shirts; `Upperarm` is the sleeve above the elbow, which a poncho hides), `Legs, Cuff, CuffAlt, Skirt, ShortSkirt, Hose` (legs), `Shoe, Glove, Hat, Coat, Skirts, Cape, Scarf, Belt, Strap, StrapAlt, Bag, Glasses, Mask, Necklace`; on her own mesh `Skin, Hair, Eyes, Goggles, Jacket, Toggle, Armband, Upperarm, Sleeve, Mantle, Glove, Gauntlet, Legs, CuffAlt, Knee, Boot, Scarf, ScarfTail, Belt, Tails, Chest, Holster`; bare skin `Arm, Wrist, Hand, Shin, Foot`.

A hat covers `Hair` and brings its own copy of the hair, pressed down where the hat sits.

## A new garment

1. A function in `dh_wear/wr_wear.py` that returns its pieces, each with a part name. The cutting patterns (torso, sleeve, leg, boot) are those of her first clothes, so the weights are right from the start. Dyed pieces use the materials `main`, `second`, `trim`.
2. A line in the item book.
3. Look at it, standing and in motion: `sh dh_wear/run.sh wr_look.py "out.png LinenShirt+NewThing Run@.12,-40,5/Sit@0,-50,10 2.0,.88"`
4. Paint: `sh dh_wear/run.sh wr_tex.py NewThing`. Export: `sh dh_wear/run.sh wr_build.py NewThing`.
5. In Unreal: `import dh_wardrobe as w; w.wear('NewThing'); w.book()`.

The paint of a garment is two pictures: `_A` is what it looks like without dye, `_B` how much each of the three dyes adds. That is why any garment can take any colour without a new texture.

## Tests

In the open editor, none of them reads or writes the player's saved game:

```python
import dh_wear_test as t
t.rules()                           # owning, wearing, colours, outfits, trying on: ok or WRONG, in the log
t.sheet(t.OUTFITS, t.MOVES)         # ten outfits in every pose (also STAND, FIGHT, COVER), pictures in Saved/Pics
t.tints(only=('LinenShirt',))       # every colour of a garment
t.ride()                            # in the speeder
t.cost()                            # frames a second in her first clothes and in a full outfit
```

23 December 2026: all rules pass, and a full outfit costs no measurable frame rate. Known: in the low cover pose with a peek to the side, a hem's width of the trousers can show under the duster.

After a build, `t.quick()` (25 seconds: every rule, then three outfits in four poses) runs in the team's combined test, `Saved/Team/turn/clothing.py`. `t.faces('A')` photographs her face close by and from the player's distance, at noon and at night, in four outfits (`Saved/Pics/faceA_*`).

## Her face at a distance, and glass

- Mouth and nose are finer than a pixel a few steps away. `M_DH_Face` draws both again on her skin (`DH Face Lines`), never thinner than the picture can show; parameters `Lines` (0 off, 1 on), `Reach` (thickness in pixels), `Ink`, `NoseShadow` on `MI_DH_Avocet_Skin`. Where they lie on her painted sheet comes from `dh_wear/wr_face.py`; run it again if her head or its unwrapping changes, and put the numbers into `FACE` in `dh_wardrobe.py`, then `w.face()`.
- Pieces painted as `glass` get a slot `W_Glass_<part>` and the material `M_DH_Glass` (`w.glass()`): it multiplies what lies behind it and is drawn after the painting pass, which would paint over it otherwise. Never cover her eyes with something solid: the face needs them.
- A material on a mesh with face shapes needs the use `MorphTargets` set and saved, otherwise Unreal draws the mesh in plain grey after the next start (that is how townspeople got black faces). The log says `missing usage flag`; `t.people()` photographs the nearest faces.
