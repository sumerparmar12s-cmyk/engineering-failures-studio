#!/bin/bash
# All 3D shots at 40 % (432x768, upscaled in the edit) / 12 spp + denoise. Resume-safe (existing frames are skipped).
cd /home/user/engineering-failures-studio/reels/crush
B=../../.toolchain/blender/blender-4.2.3-linux-x64/blender
r() { $B -b --python comp/crash.py -- $1 $2 work/fr/$1 ${PCT:-40} ${SPP:-12} >> work/render_all.log 2>&1; echo "SHOT_DONE $1 $(ls work/fr/$1 | wc -l)" >> work/render_all.log; }
r smash 0-113
r boom 0-54
r crowd 0-72
r crushman 0-51
r plan 0-71
r town 0-105
r warn 0-95
r wave 0-35
r jump 0-38
r charge 0-55
r rain 0-77
r photo 0-64
r end 0-138
echo ALL_RENDERED >> work/render_all.log
