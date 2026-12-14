#!/bin/bash
# full render of every shot -> work/fr/<shot>/ (resume-safe: existing frames are skipped). log: work/render_all.log
cd "$(dirname "$0")/.."
B=../../.toolchain/blender/blender-4.2.3-linux-x64/blender
for spec in "s7 1" "s4 1" "s10 1" "s11 1" "s9 1" "s8 1" "s6 1" "s5b 1" "s5 1" "s2 1" "s3 2" "s1 2"; do
  set -- $spec
  STEP=$2 $B -b --python comp/scene.py -- $1 work/fr/$1 55 16 2>&1 | grep -E "^FRAME|Traceback|Error"
  echo "SHOT_DONE $1 $(ls work/fr/$1 | wc -l)"
done
echo ALL_RENDERED
