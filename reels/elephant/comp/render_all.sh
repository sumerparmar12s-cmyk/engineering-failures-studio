#!/bin/bash
# full render of every shot (CPU), 50% (540x960) 20 spp, frames -> work/fr/<shot>; log work/render.log
cd "$(dirname "$0")/.."
B=/home/user/engineering-failures-studio/.toolchain/blender/blender-4.2.3-linux-x64/blender
for s in ${@:-coffee suck bath out gas boom}; do
  $B -b --python comp/escene.py -- $s work/fr/$s frames 50 20 2>&1 | grep -E "DONE|Error|Traceback|BAKED" >> work/render.log
done
echo ALL_RENDERED >> work/render.log
