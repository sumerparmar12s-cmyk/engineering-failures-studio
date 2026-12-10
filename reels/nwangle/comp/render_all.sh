#!/bin/bash
# Renders all 3D shots one after another (sequential to stay within RAM).
cd "$(dirname "$0")/.."
B=../../.toolchain/blender/blender-4.2.3-linux-x64/blender
mkdir -p work/fr
for spec in "h1 28" "h2 30" "b1 60" "e1 72"; do set -- $spec
  $B -b --python comp/scene.py -- $1 work/fr 50 24 1 $2 > work/render_$1.log 2>&1
done
echo ALLDONE > work/fr/DONE
