#!/bin/bash
# full render of every shot -> work/fr/<shot>/ (resume-safe). log: work/render_all.log
cd "$(dirname "$0")/.."
B=../../.toolchain/blender/blender-4.2.3-linux-x64/blender
for spec in "s8b 1" "s8a 1" "s7 1" "s9 1" "s8c 1" "s1 2" "s6 2" "s2 2" "s3 2" "s4 2" "s5 2" "s9 1"; do
  set -- $spec
  STEP=$2 $B -b --python comp/scene.py -- $1 work/fr/$1 40 12 2>&1 | grep -E "^FRAME|Traceback|Error"
  echo "SHOT_DONE $1 $(ls work/fr/$1 | wc -l)"
done
echo ALL_RENDERED
