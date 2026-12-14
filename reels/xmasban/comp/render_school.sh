#!/bin/bash
cd /home/user/engineering-failures-studio/reels/xmasban
B=../../.toolchain/blender/blender-4.2.3-linux-x64/blender
until grep -q VILLAGE_DONE work/render_village.log 2>/dev/null; do sleep 60; done
$B -b --python comp/school.py -- school 0-68 work/fr/school 40 12 >> work/render_school.log 2>&1
echo SCHOOL_DONE >> work/render_school.log
