#!/bin/bash
# full render of every 3D shot (40 %, 10 spp, resume-safe) -> work/fr/<shot>
cd "$(dirname "$0")/.."; B=/home/user/engineering-failures-studio/.toolchain/blender/blender-4.2.3-linux-x64/blender
for s in boom swerve climb launch; do $B -b --python comp/scene.py -- $s work/fr/$s frames 40 10 2>&1 | grep -E "Error|Traceback|DONE"; done
echo ALL_RENDERED
