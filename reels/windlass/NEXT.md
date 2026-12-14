USER RULE (Dec 9 2026, said in another chat): once the script is final, do NOT stop to wait for approval of stills or previews. Keep working through to the final video; send previews as you go but do not wait. Only stop if something is truly blocked and needs a decision only the user can make.

# Windlass reel - NEXT (handoff)
Status: script + VO approved (vo/vo.mp3), animation baked by comp/anim.py.
Pipeline (run from reels/windlass):
1. Bake: `blender -b --python comp/anim.py -- build work/windlass.blend` (~30 min CPU, run in background).
2. Events for sound: `blender -b work/windlass.blend --python comp/events.py -- work/events.json`
3. Sound: `python3 comp/sound.py` -> audio/sfx.wav, audio/mix.wav (sources in audio/src, re-download per audio/CREDITS_audio.md from archive.org).
4. Render on Kaggle T4: `python3 comp/kaggle_render.py upload`, then `push A 1 875` and `push B 876 1750`, `status A`, `pull A work/kA`.
   Concatenate parts -> work/raw.mp4.
5. Edit: `python3 comp/edit.py work/raw.mp4 stills 3 45 48 60` (check), then `python3 comp/edit.py work/raw.mp4 out/Windlass.mp4` (<=40 MB).
6. Deliver with Hindi summary + US caption + credits.
Wikimedia blocks this container (429), use archive.org for sounds.

## Status 2026-12-09 17:30 UTC
- Rebake done (deeper ruts, tree-tie fix, end reframe, swing-only rope step-over). events.json + audio/mix.wav rebuilt.
- Kaggle: windlass-render-T (and spotlight) stuck QUEUED for hours (account max 2 GPU sessions).
- FALLBACK RUNNING: local CPU render 50% (540x960), 16 samples, ~16 s/frame -> work/loc/f_####.png (~8 h).
  Resume after a crash: delete 0-byte PNGs in work/loc, rerun the same command (use_overwrite=False).
  Then: ffmpeg upscale to 1080x1920 (lanczos + light unsharp) -> work/raw.mp4 -> comp/edit.py.

## Status 2026-12-10: DELIVERED out/Windlass.mp4 (72.9 s, 38 MB)
- User feedback applied: engine much quieter (hook VO ~14 dB over the bed, ducking 0.72), captions auto-placed off the farmer
  using work/bbox.json (comp/bbox.py on the baked blend), re-placed at every camera cut, smaller size only when needed.
- Post-jam grip lowered to chest height (windlass2.blend, frames 650-740 re-rendered into work/loc).
- Re-edit only: `python3 comp/sound.py && python3 comp/edit.py work/raw.mp4 out/Windlass.mp4`.
