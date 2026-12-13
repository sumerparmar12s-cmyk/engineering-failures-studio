#!/bin/bash
cd "$(dirname "$0")/.."
B=../../.toolchain/blender/blender-4.2.3-linux-x64/blender
for spec in "$@"; do
  set -- $spec
  rm -rf work/test/$1; $B -b --python comp/scene.py -- $1 $2 work/test/$1 30 8 > work/test_$1.log 2>&1
  echo "SHOT_DONE $1 $(grep -c '^FRAME' work/test_$1.log) $(grep -c Traceback work/test_$1.log)"
done
echo ALL_TESTED
