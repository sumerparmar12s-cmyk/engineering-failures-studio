**PAUSED by the user (Dec 9 2026): only the tractor (windlass) reel runs for now. Do not resume until the user says so.**

USER RULE (Dec 9 2026, said in another chat): once the script is final, do NOT stop to wait for approval of stills or previews. Keep working through to the final video; send previews as you go but do not wait. Only stop if something is truly blocked and needs a decision only the user can make.

# Airbag X-ray reel - handoff
Skill: .claude/skills/realistic-3d-reel (FORMAT B look). Reference: ref.mp4 in reels/handpump (local only), ref_notes.md.
Done: Hindi DRAFT 1; user sent their edited Hindi; US English DRAFT 1 in script.md sent for OK (Dec 9 2026).
Next:
1. Wait for the user's edited Hindi script. Their version is the source of truth.
2. Translate into natural spoken US English, show it with one-line Hindi notes on changes, wait for OK.
3. DONE (Dec 9): script FINAL in script.md (user OK). comp/scene.py = key still (inside the car, Jake + x-ray airbag at ~30 ms),
   comp/overlay_still.py = timer/arrows/caption preview. Render: `blender -b --python reels/airbag/comp/scene.py -- OUT.png 96`
   (PCT=35 + 16 spp for quick tests; env SKYROT GAS GASD RIM tune the look; DBG=1 = front debug view, red belt).
   Lessons: AgX turns strong emission white -> keep gas/rim emission low (0.4 / 1.0); glass panes looked like white sheets -> off.
   Original plan for the rest: scene: sedan (modelled like tools3d/tractor_example.py), snowy night road, pole,
   MPFB driver, steering wheel cutaway, airbag = cloth sim with pressure + vents. Render one key still, send it.
4. Animate, VO (Kokoro am_michael), SFX, ms timer overlay, captions, encode, deliver. Add hook to HOOK LOG.

State at pause: VO done (vo.py -> work/vo_raw.wav, 67 s), comp/build.py builds the full animated scene (work/airbag.blend, ~15 s),
comp/shots.py = 13 cameras + render modes (still/sheet/anim). Next: test EEVEE (local or Kaggle) with `sheet`, check every shot for clipping.
