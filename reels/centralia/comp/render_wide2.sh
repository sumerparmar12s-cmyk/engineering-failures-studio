#!/bin/bash
# re-render the wide shot with the soft-edged vent smoke, after the main queue
cd "$(dirname "$0")/.." || exit 1
until grep -q ALL_DONE work/render.log; do sleep 30; done
B=/home/user/engineering-failures-studio/.toolchain/blender/blender-4.2.3-linux-x64/blender
rm -rf work/fr/wide_old; mv work/fr/wide work/fr/wide_old
L=$(seq -s, 0 2 215),215
echo "$(date +%T) START wide2"
"$B" -b --python comp/under.py -- wide work/fr/wide "$L" x 40 16 2>&1 | grep -E "Error|Traceback|line [0-9]+, in"
echo "$(date +%T) WIDE2_DONE"
