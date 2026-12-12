# Crush reel — NEXT

Status (Dec 12 2026): all 13 3D shots tested (work/test/*), fixes done (warn staging, wave hat + camera, jump camera, crushman closer).
Full render running: `comp/render_all.sh` (40 % / 10 spp, resume-safe) -> work/fr/<shot>, log work/render_all.log (ALL_RENDERED at the end).

Then:
1. `/usr/bin/python3 comp/edit.py stills 1.0 2.5 5.0 9.5 12 16 21.7 23.6 25 28 31 34 36.5 39 42 45 47.4 50.5 53.5 55 57.5 61`  -> check overlap, luma (mean >= .38, < 8 % below .06).
2. `/usr/bin/python3 comp/edit.py video work/video.mp4`, then the mux command in production notes (ffmpeg ... out/final.mp4).
3. Check: <= 40 MB, -14..-16 LUFS, TP <= -1, ~62 s; contact sheet; write qc.md; deliver in Hindi with title/description/hashtags.
