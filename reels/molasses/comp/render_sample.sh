#!/bin/bash
# 5 s sample shots (S1a street, S1b front close-up), 40 % / 16 spp, 30 fps. Resume-safe (finished frames are skipped).
cd /home/user/engineering-failures-studio/reels/molasses
B=../../.toolchain/blender/blender-4.2.3-linux-x64/blender
$B -b --python comp/street.py -- street 0-84 work/fr/street 40 16 >> work/render.log 2>&1
$B -b --python comp/street.py -- front 0-88 work/fr/front 40 16 >> work/render.log 2>&1
echo SAMPLE_DONE >> work/render.log
