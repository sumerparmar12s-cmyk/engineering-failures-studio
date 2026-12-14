# School-bed reel — NEXT
Status (Dec 13 2026): DELIVERED. out/final.mp4 (22 s, -14.5 LUFS) sent to the user; see qc.md. Rebuild steps below.
55 %, 16 spp; s1/s3 step 2).
Models: dl/*.glb (gitignored) from the Objaverse mirror (see CREDITS.md / 3D_DOCUMENTARY_STUDIO/ASSETS/cc_models.json),
saved as dl/<first 12 chars of uid>.glb.
After the render: python3 comp/edit.py stills 0.5 3 4.5 6.5 9 11 12.3 13.6 14.7 15.7 17 19 21.5 (check, luma QC -> LIFT);
python3 comp/edit.py video work/video.mp4; mux:
ffmpeg -i work/video.mp4 -i audio/mix.wav -c:v libx264 -profile:v main -level 4.1 -pix_fmt yuv420p -preset slow -b:v 4500k -maxrate 6000k -bufsize 9000k -c:a aac -b:a 192k -movflags +faststart -shortest out/final.mp4
QA (luma, LUFS, contact sheet), qc.md, deliver in Hindi with title/description/hashtags.
