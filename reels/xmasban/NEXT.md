# NEXT — America Once Banned Christmas (reels/xmasban)

User said: build the whole video without asking, then send it. Reply in Hindi; video in US English.

Done: script, VO (55.2 s), all scene scripts (comp/room.py, village.py, school.py), art.py, edit.py, sound.py (audio/mix.wav -13.9 LUFS),
production_plan.md, CREDITS.md. Hook shot rendered + checked (work/fr/hook, 96 frames).
In progress: render chain (comp/render_room.sh -> render_village.sh -> render_school.sh; logs work/render_*.log, flags *_DONE in logs).
Resume-safe: re-run the scripts with nohup if the container restarted.
Then: contact sheets + luma check per shot, `python3 comp/edit.py video work/video.mp4`, mux with audio/mix.wav -> out/final.mp4
(H.264 Main 4.1, AAC, <= 40 MB), finish qc.md, deliver in Hindi with title/description/hashtags/credits.
