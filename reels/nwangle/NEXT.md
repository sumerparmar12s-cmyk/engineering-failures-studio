# Northwest Angle reel — NEXT
Status: everything built; waiting for renders. VO done (vo/vo.mp3, 96.8 s, Kokoro am_michael). Sound done (audio/full.wav, -14 LUFS).
1. 3D render: `bash comp/render_all.sh` -> work/fr/{h1 48, h2 30, b1 60, e1 72}_####.png (50 %, 16 spp). Skips existing frames.
2. Map segments: `bash comp/segs.sh` -> work/seg/S2, S4, S4b, S6.mp4 (writes work/seg/MAPDONE).
3. When both are done: stills check (`python3 comp/edit.py stills 1 2.6 10.5 12.8 88.5 91`), then `bash comp/assemble.sh`
   (renders the 3D segments S1/S3/S5 and muxes) -> out/NorthwestAngle.mp4 (Main 4.1, <=40 MB).
4. Deliver: send the mp4 + YouTube description with CREDITS.md credits.
