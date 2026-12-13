# Lake Peigneur reel — NEXT
Status (Dec 13 2026): DELIVERED. out/final.mp4 (22 s, -14.4 LUFS) sent to the user; see qc.md. Rebuild steps below.
`bash comp/render_all.sh` (resume-safe) -> work/fr/<shot>, log work/render_all.log (ALL_RENDERED at the end).
Models: dl/*.glb (gitignored) from the Objaverse mirror: 1bbadbe4ab0a (tug), d27add425163 (derrick), feb56a05db35 (cypress);
url = https://huggingface.co/datasets/allenai/objaverse/resolve/main/glbs/000-021/1bbadbe4ab0a4b2599cd3f450942e6fe.glb etc (see CREDITS.md uids).
Then: python3 comp/sound.py; python3 comp/edit.py stills 0.1 1.5 2.9 4 6.5 7.8 9.5 11 13 16 18.5 19.3 20.3 21.5 (check);
python3 comp/edit.py video work/video.mp4; mux:
ffmpeg -i work/video.mp4 -i audio/mix.wav -c:v libx264 -profile:v main -level 4.1 -pix_fmt yuv420p -preset slow -b:v 4500k -maxrate 6000k -bufsize 9000k -c:a aac -b:a 192k -movflags +faststart -shortest out/final.mp4
QA (luma, LUFS, contact sheet), qc.md, HOOK LOG entry, deliver in Hindi.
