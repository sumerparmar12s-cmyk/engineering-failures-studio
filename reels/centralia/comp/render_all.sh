#!/bin/bash
# Full render queue for the Centralia reel: one Blender at a time (each needs up to ~8 GB), 40 % size, 16 spp.
# Action shots at 30 fps; slow shots at 15 fps (every 2nd frame, edit.py blends the in-betweens).
cd "$(dirname "$0")/.." || exit 1
B=/home/user/engineering-failures-studio/.toolchain/blender/blender-4.2.3-linux-x64/blender
PCT=40; SPP=16; FR=work/fr
evens() { seq -s, 0 2 $(( $1 - 1 )) | sed "s/\$/,$(( $1 - 1 ))/"; }     # 0,2,4,...,last
run() {  # name script args...
  echo "$(date +%T) START $1"; shift
  "$B" -b --python "$@" 2>&1 | grep -E "Error|Traceback|line [0-9]+, in" ; echo "$(date +%T) END"
}
run wide  comp/under.py -- wide  $FR/wide  "$(evens 216)" x $PCT $SPP
run hang  comp/yard.py  -- hang  $FR/hang  "$(evens 78)"  x $PCT $SPP
run pit   comp/pit.py   --       $FR/pit   0 83            $PCT $SPP
run fall  comp/yard.py  -- fall  $FR/fall  0 92            $PCT $SPP
run pull  comp/yard.py  -- pull  $FR/pull  0 92            $PCT $SPP
run dive  comp/under.py -- dive  $FR/dive  0 146           $PCT $SPP
run after comp/yard.py  -- after $FR/after "$(evens 234)" x $PCT $SPP
echo "$(date +%T) ALL_DONE"
