#!/bin/bash
# full render of every shot -> work/fr/<shot>/ (resume-safe). log: work/render_all.log
cd "$(dirname "$0")/.."
B=../../.toolchain/blender/blender-4.2.3-linux-x64/blender
for spec in "hook 0-89 40 10" "pop 0-124 36 8" "down 0-82 36 8" "calm 0-59 36 8" "mine 0-99 36 8" "form 0-26 36 8" "lift 0-47 36 8"; do
  set -- $spec
  $B -b --python comp/scene.py -- $1 $2 work/fr/$1 $3 $4 2>&1 | grep -E "^FRAME|Traceback|Error" 
  echo "SHOT_DONE $1 $(ls work/fr/$1 | wc -l)"
done
echo ALL_RENDERED
