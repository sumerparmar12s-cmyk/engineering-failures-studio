#!/bin/bash
# full render of the realistic shots (50 %, 20 spp, resume-safe) -> work/rfr/<shot>
cd "$(dirname "$0")/.."; B=/home/user/engineering-failures-studio/.toolchain/blender/blender-4.2.3-linux-x64/blender
for s in ${@:-drink hump trough xray vend fire}; do $B -b --python comp/rscene.py -- $s work/rfr/$s frames 50 20 2>&1 | grep -E "Error|Traceback|DONE"; done
echo ALL_RENDERED
