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
