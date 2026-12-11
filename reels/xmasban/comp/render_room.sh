#!/bin/bash
# Living-room shots (hook / notice / end). Resume-safe: delete frames before re-rendering a changed shot.
cd /home/user/engineering-failures-studio/reels/xmasban
B=../../.toolchain/blender/blender-4.2.3-linux-x64/blender
r() { $B -b --python comp/room.py -- $1 $2 work/fr/$1 50 16 >> work/render_room.log 2>&1; echo "SHOT_DONE $1" >> work/render_room.log; }
r hook 0-95
r notice 0-42
r end 0-60
echo ROOM_DONE >> work/render_room.log
