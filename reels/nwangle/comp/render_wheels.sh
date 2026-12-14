#!/bin/bash
# Re-render the shots where the truck moves (wheel-spin fix). Skips frames already redone (marker files).
cd "$(dirname "$0")/.."
B=../../.toolchain/blender/blender-4.2.3-linux-x64/blender
mkdir -p work/fr2
for spec in "h1 48" "h2 30" "e1 72"; do set -- $spec
  $B -b --python comp/scene.py -- $1 work/fr2 50 16 1 $2 > work/render2_$1.log 2>&1
done
echo ALLDONE > work/fr2/DONE
