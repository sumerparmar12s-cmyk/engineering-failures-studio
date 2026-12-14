#!/bin/bash
# 3D segments (S1, S3, S5) + map segments (S2, S4, S4b, S6) + audio -> out/NorthwestAngle.mp4 (H.264 Main 4.1)
set -e; cd "$(dirname "$0")/.."
for s in "S1 1 78" "S3 232 330" "S5 2099 2198"; do set -- $s
  [ -s work/seg/$1.mp4 ] || python3 comp/edit.py work/seg/$1.mp4 $2 $3
done
mkdir -p out
L=""; for s in S1 S2 S3 S4 S4b S5 S6; do L="$L -i work/seg/$s.mp4"; done
ffmpeg -v error -y $L -i audio/full.wav -filter_complex "[0:v][1:v][2:v][3:v][4:v][5:v][6:v]concat=n=7:v=1:a=0[v]" -map "[v]" -map 7:a \
 -c:v libx264 -profile:v main -level 4.1 -preset slow -crf 21 -maxrate 3.0M -bufsize 6M -pix_fmt yuv420p -r 24 \
 -c:a aac -b:a 160k -shortest -movflags +faststart out/NorthwestAngle.mp4
ffprobe -v error -show_entries format=duration,size -of default=nw=1 out/NorthwestAngle.mp4
