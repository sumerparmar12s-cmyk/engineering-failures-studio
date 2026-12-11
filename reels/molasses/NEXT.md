# Molasses Flood reel — IN PROGRESS (started Dec 11 2026)
Story: script_final.md (13 lines, VO 50.4 s, Kokoro am_michael 1.22). Recipe: STYLE_LIBRARY.md "REEL RECIPE".
User wants: full detail check before final (hands contact, running, rupture, text overlap, SFX sync). Replies to user in Hindi.
- [x] VO: comp/vo.py -> vo/vo.mp3, vo/lines.json, vo/vo.mp3.words.json
- [x] production_plan.md
- [x] 9 s sample sent, user approved ("Bnao")
- [x] all shot scenes built + contact QA (rescue/leak/paint/stamp numbers in qc.md)
- [x] full sound: comp/sound.py -> audio/mix.wav (-14.0 LUFS, TP -1.5)
- [ ] full render: comp/render_full.sh then render_full2.sh (resume-safe; log work/render_full.log, SHOT_DONE markers)
- [ ] per-shot contact sheets QA, edit stills overlap check
- [ ] DUR=52.5 python3 comp/edit.py video work/full_v.mp4; mux with audio/mix.wav -> out/final.mp4 (H.264 Main 4.1, <= 40 MB)
- [ ] 0.75 s contact sheet of final, qc.md final section, deliver (Hindi reply; title/description/hashtags)
