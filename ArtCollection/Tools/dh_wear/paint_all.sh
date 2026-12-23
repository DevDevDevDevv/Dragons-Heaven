#!/bin/sh
# paints every garment, three at a time
cd "$(dirname "$0")/.."
L=${1:-.}
for q in "WrapBlouse+HighNeck+ServiceShirt+WorkTop+FieldCap+HeadWrap+Headset+LeatherBelt+Sash+ToolBelt+AnkleBoots+FieldBoots" "StraightTrousers+CargoTrousers+WorkTrousers+MidiSkirt+WorkBoots+WorkGloves+HandWraps+ShortScarf+Necklace+RoundGlasses+WorkVisor+DustMask+RunnerCuffs" "DesertPoncho+DusterCoat+LeatherJacket+FieldCoat+WorkVest+Satchel+Pack"; do
  sh dh_wear/run.sh wr_tex.py "$q" 2>&1 | grep "TEX\|rror\|line " &
done
wait
