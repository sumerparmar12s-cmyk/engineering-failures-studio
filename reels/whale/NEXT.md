# Whale reel: DONE

The final video is out/final.mp4 (55.5 s, -14.1 LUFS, 35 MB), delivered. QC is in qc.md.
To change a shot, edit comp/beach.py, re-render only that shot (bash comp/render_all.sh lines), then run edit.py video and the mux command in comp/.

# NEXT — The Exploding Whale (reels/whale)

The user asked me to build the whole video and send it (Dec 12 2026). Replies go to the user in Hindi; the video is in US English.

## Done
- **Script and voice:** facts, `script.md`, and the voiceover `vo/vo.mp3` (55.2 s) with its word-timing JSON.
- **Plan:** `production_plan.md`.
- **Scene code:**
  - `comp/people.py`, `comp/props.py` (sedan, whale, chunks, truck, crates, plunger, gulls).
  - `comp/beach.py`: all 11 shots, tested with test frames. Contact checks pass.
- **Edit and sound:**
  - `comp/edit.py`: map, cards, counters and captions.
  - `comp/sound.py`: writes `audio/mix.wav` (rebuild it after edits).
- **Credits:** `CREDITS.md`.

## Running
`nohup bash comp/render_all.sh` renders every shot into `work/fr/<shot>` and logs to `work/render_all.log`, ending with ALL_RENDERED. It is resume-safe, so re-run it if it stops.

## Next
1. Render the edit stills at every caption time and check that nothing overlaps.
2. Build the picture: `/usr/bin/python3 comp/edit.py video work/video.mp4`.
3. Mux it into `out/final.mp4` with the H.264 Main 4.1 command in `../xmasban/NEXT.md`. Keep it at 40 MB or less, -14 LUFS.
4. Write `qc.md`.
5. Deliver in Hindi with the title, description and hashtags.
