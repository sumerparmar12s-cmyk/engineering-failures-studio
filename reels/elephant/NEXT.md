# NEXT - elephant reel
Status: DONE. out/final.mp4 delivered (18 s). Re-render boom only: FIRE_REUSE=1 DBG=work/dbg_fire.py (needs work/fluid_boom_keep).
To finish: when work/render.log says ALL_RENDERED ->
1. python3 comp/edit.py stills 1 5 8 10.5 13 15.5 17.5  (check)
2. python3 comp/edit.py video work/video.mp4
3. ffmpeg -i work/video.mp4 -i audio/mix.wav -c:v libx264 -profile:v main -level 4.1 -crf 20 -c:a aac -b:a 160k -shortest out/final.mp4
4. QC (qc.md), commit, deliver with title/description/hashtags (Devanagari Hindi reply).
Assets: assets/*.blend are generated (gitignored); rebuild: fetch_cc_models.py + comp/prep.py + comp/fix_chevy.py.
