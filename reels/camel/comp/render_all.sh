#!/bin/bash
# full render of every 3D shot (45 %, 12 spp, resume-safe) -> work/fr/<shot>
cd "$(dirname "$0")/.."; B=/home/user/engineering-failures-studio/.toolchain/blender/blender-4.2.3-linux-x64/blender
for s in drink hump buckets xray vend fire; do $B -b --python comp/scene.py -- $s work/fr/$s frames 45 12 2>&1 | grep -E "Error|Traceback|DONE"; done
echo ALL_RENDERED
