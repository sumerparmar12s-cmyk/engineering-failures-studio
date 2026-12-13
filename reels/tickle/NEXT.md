# Tickle-machine reel — NEXT
Status (Dec 13 2026): DELIVERED. out/final.mp4 (22 s, -14.3 LUFS) sent to the user; see qc.md. Rebuild steps below.
`bash comp/render_all.sh` (resume-safe) -> work/fr/<shot>, log work/render_all.log (ALL_RENDERED at the end). 40 %, 12 spp; s1/s2-s6 step 2.
Models: dl/*.glb (gitignored) from the Objaverse mirror (see 3D_DOCUMENTARY_STUDIO/ASSETS/cc_models.json: soho_bed, vintage_fan),
saved as dl/97e361e8beda.glb and dl/e037fa6d6082.glb. Poly Haven props: phget.py model <name> 1k (names in CREDITS.md).
Then: python3 comp/sound.py; python3 comp/edit.py stills 0.5 3 4.5 6 9 12 14 16 17.5 18.7 19.5 21 (check);
python3 comp/edit.py video work/video.mp4; mux:
ffmpeg -i work/video.mp4 -i audio/mix.wav -c:v libx264 -profile:v main -level 4.1 -pix_fmt yuv420p -preset slow -b:v 4500k -maxrate 6000k -bufsize 9000k -c:a aac -b:a 192k -movflags +faststart -shortest out/final.mp4
QA (luma, LUFS, contact sheet), qc.md, HOOK LOG entry, deliver in Hindi.
