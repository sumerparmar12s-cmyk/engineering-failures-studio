#!/bin/bash
# quick test frames of every shot -> work/test/<shot>/
cd "$(dirname "$0")/.."
B=../../.toolchain/blender/blender-4.2.3-linux-x64/blender
for spec in "hook 30,85" "calm 0,50" "mine 20,50,100" "form 5,25" "lift 10,40" "down 20,70" "pop 15,40,75"; do
  set -- $spec
  $B -b --python comp/scene.py -- $1 $2 work/test/$1 30 8 > work/test_$1.log 2>&1
  echo "SHOT_DONE $1 $(grep -c '^FRAME' work/test_$1.log) $(grep -c Traceback work/test_$1.log)"
done
echo ALL_TESTED
