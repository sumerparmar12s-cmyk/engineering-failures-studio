#!/bin/bash
# Village shots (15 fps), after the room batch. Resume-safe.
cd /home/user/engineering-failures-studio/reels/xmasban
B=../../.toolchain/blender/blender-4.2.3-linux-x64/blender
until grep -q ROOM_DONE work/render_room.log; do sleep 60; done
r() { $B -b --python comp/village.py -- $1 $2 work/fr/$1 40 12 >> work/render_village.log 2>&1; echo "SHOT_DONE $1" >> work/render_village.log; }
r wreath 0-70
r puritans 0-92
r wassail 0-96
echo VILLAGE_DONE >> work/render_village.log
