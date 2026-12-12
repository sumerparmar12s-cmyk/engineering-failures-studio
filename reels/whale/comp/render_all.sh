#!/bin/bash
# All 3D shots at 40 % (432x768 -> upscaled in the edit) / 12 spp + denoise. Resume-safe (existing frames are skipped).
cd /home/user/engineering-failures-studio/reels/whale
B=../../.toolchain/blender/blender-4.2.3-linux-x64/blender
r() { $B -b --python comp/beach.py -- $1 $2 work/fr/$1 ${PCT:-40} ${SPP:-12} >> work/render_all.log 2>&1; echo "SHOT_DONE $1 $(ls work/fr/$1 | wc -l)" >> work/render_all.log; }
r crush 0-104
r lot 0-64
r beach 0-79
r truck 0-49
r crates 0-41
r warn 0-45
r plunger 0-47
r blast 0-61
r rain 0-50
r after 0-74
r end 0-67
echo ALL_RENDERED >> work/render_all.log
