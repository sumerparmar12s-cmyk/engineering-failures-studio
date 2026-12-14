# Centralia reel — DELIVERED (out/Centralia.mp4, Dec 11 2026)

Story: script_final.md (13 lines, 34.7 s VO, Kokoro am_michael 1.15). Plan: production_plan.md. QC: qc.md.
- [x] VO: vo/vo.mp3 + vo/vo.mp3.words.json (comp/vo.py, transcribe.py)
- [x] 3D scenes built and test-framed: comp/yard.py (fall, hang, pull, after), comp/under.py (dive, wide), comp/pit.py (pit)
- [x] maps (comp/maps.py -> work/M*.jpg), sound (comp/sound.py -> audio/mix.wav, -14 LUFS)
- [x] FULL RENDER: `bash comp/render_all.sh` (detached, log in work/render.log, frames in work/fr/<shot>/).
      40 % size, 16 spp; fall/pull/pit/dive at 30 fps, hang/wide/after at 15 fps (edit.py blends). ~7 h on CPU.
      If the container restarted: re-run it; finished frames are skipped.
- [x] edit: `python3 comp/edit.py stills ...` for the 0.75 s contact-sheet QA, then `python3 comp/edit.py video out/v.mp4`
- [x] mux with audio/mix.wav -> out/Centralia.mp4 (H.264 Main 4.1, <=40 MB), CREDITS.md, qc.md global checks, deliver
