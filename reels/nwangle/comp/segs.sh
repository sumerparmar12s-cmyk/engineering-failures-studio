#!/bin/bash
# map segments (no 3D inside) -> work/seg/*.mp4 ; 3D segments are done by segs3d.sh once work/fr is complete
cd "$(dirname "$0")/.."
for s in "S2 79 231" "S4 331 1200" "S4b 1201 2098" "S6 2199 2340"; do set -- $s
  [ -s work/seg/$1.mp4 ] || nice -n 10 python3 comp/edit.py work/seg/$1.mp4 $2 $3 > work/seg/$1.log 2>&1
done
echo MAPDONE > work/seg/MAPDONE
