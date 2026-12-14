#!/bin/bash
# Batch 2 (after batch 1): drip, paint, stamp, today. 15 fps shots. Resume-safe.
cd /home/user/engineering-failures-studio/reels/molasses
B=../../.toolchain/blender/blender-4.2.3-linux-x64/blender
until grep -q BATCH1_DONE work/render_full.log; do sleep 60; done
r() { $B -b --python comp/$1.py -- $2 $3 work/fr/$2 40 12 >> work/render_full.log 2>&1; echo "SHOT_DONE $2" >> work/render_full.log; }
r tank drip 0-34
r tank paint 0-62
r desk stamp 0-68
r street today 0-103
echo BATCH2_DONE >> work/render_full.log
