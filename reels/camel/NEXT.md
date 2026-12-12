# Camel reel: NEXT
Status: script approved; full render running (bash comp/render_all.sh, log work/render.log, resume-safe).
Then: python3 comp/sound.py; python3 comp/edit.py stills ... (check); python3 comp/edit.py video work/video.mp4;
mux: ffmpeg -i work/video.mp4 -i audio/mix.wav -c:v libx264 -profile:v main -level 4.1 -crf 20 -c:a aac -b:a 160k -shortest out/final.mp4;
QA (luma, overlap, LUFS), qc.md, deliver in Hindi (Devanagari) with title/description/hashtags.
