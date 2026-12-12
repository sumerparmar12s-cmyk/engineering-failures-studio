# Ariane reel: NEXT
Status (Dec 12 2026): script approved, VO done (17.3 s), scene.py tested (4 shots), full render running: comp/render_all.sh -> work/fr/<shot>
(log work/render_all.log, ALL_RENDERED at the end; resume-safe: just run it again).
Then: python3 comp/sound.py; python3 comp/edit.py stills 0.5 2 4.3 5.1 5.8 7 8.5 9.8 11 12.5 13.2 13.7 15 16.2 17.2 (check);
python3 comp/edit.py video work/video.mp4; mux: ffmpeg -i work/video.mp4 -i audio/mix.wav -c:v libx264 -profile:v main -level 4.1 -crf 20 -c:a aac -b:a 160k -shortest out/final.mp4;
QA (luma, overlap, LUFS), qc.md, deliver in Hindi.
