#!/bin/bash
# concat segments (A 1-128, B 129-1990, C 1991-2117, D 2117-2304 minus its first frame) + audio -> out/KentuckyBend.mp4
set -e; cd "$(dirname "$0")/.."
mkdir -p out
ffmpeg -v error -y -i work/seg/A.mp4 -i work/seg/B.mp4 -i work/seg/C.mp4 -i work/seg/D.mp4 -i audio/full.wav -filter_complex \
 "[3:v]trim=start_frame=1,setpts=PTS-STARTPTS[d];[0:v][1:v][2:v][d]concat=n=4:v=1:a=0[v]" -map "[v]" -map 4:a \
 -c:v libx264 -profile:v main -level 4.1 -preset slow -crf 21 -maxrate 3.0M -bufsize 6M -pix_fmt yuv420p -r 24 \
 -c:a aac -b:a 160k -shortest -movflags +faststart out/KentuckyBend.mp4
ffprobe -v error -show_entries format=duration,size -of default=nw=1 out/KentuckyBend.mp4
