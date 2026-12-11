#!/bin/bash
# Full build, shots in timeline order. 40 % / 12 spp. 30 fps action shots, 15 fps calm shots. Resume-safe.
cd /home/user/engineering-failures-studio/reels/molasses
B=../../.toolchain/blender/blender-4.2.3-linux-x64/blender
r() { $B -b --python comp/$1.py -- $2 $3 work/fr/$2 40 12 >> work/render_full.log 2>&1; echo "SHOT_DONE $2" >> work/render_full.log; }
r tank tank 0-101
r street speed 0-67
r street crush 25-60
r street el 25-76
r street car 18-77
r street aftermath 0-38
r street rescue 0-82
r street rescuewide 0-58
r tank leak 0-44
echo BATCH1_DONE >> work/render_full.log
