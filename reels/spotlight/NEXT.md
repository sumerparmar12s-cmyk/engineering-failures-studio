**RESUMED by the user (Dec 10 2026, ~00:40 UTC: "Start"). Paused Dec 9 17:45-Dec 10 00:40.**
State at pause: all fixes committed (floor guard, adaptive seat height, tables turned, shins clear of table legs, cakes moved,
barista hands raised). A rebuild with these fixes was stopped at frame ~850; on resume run the build again
(`blender -b --python comp/anim.py -- build work/spotlight.blend`, ~60 min), then `check.py` + `depth.py`, then render.
Kaggle test kernel spotlight-render-t was deleted to free the GPU slot (dataset spotlight-blend still exists but is from an older bake:
re-upload after the rebuild). The Thu 09:35 IST auto-resume task is disabled.

USER RULE (Dec 9 2026, said in another chat): once the script is final, do NOT stop to wait for approval of stills or previews. Keep working through to the final video; send previews as you go but do not wait. Only stop if something is truly blocked and needs a decision only the user can make.

# Spotlight Effect reel (cafe tray fall) - handoff
Skill: .claude/skills/realistic-3d-reel. Setup: `bash tools3d/setup3d.sh` (then `ln -sfn <repo> /home/user/engineering-failures-studio` if the repo is elsewhere).
Reference notes: reels/lakeboat/ref_notes.md (ref video itself is not committed).
Done:
- script.md: user's Hindi (source of truth) + final US English narration (user said "Ok"; "glanced" line kept).
- VO: Kokoro am_michael SPEED=1.18 -> vo/vo.mp3 (57.5 s), word times vo/vo.mp3.words.json, vo/sentences.txt
  (`SPEED=1.18 python3 multi_vo.py`, transcribe.py, `python3 fix_words.py .`).
- comp/cafe.py (room, CC0 props, lights, mug/plate/tray/laptop/phone, MakeHuman person(), Pose.aim/sit, ground_rig),
  comp/people.py (lead, girl, guy, kid + seat()), comp/keystill.py (SHOT=fall|wide).
- stills/key_fall.png (Cycles 64 spp, 1080x1920, ~5.5 min on 4 CPUs) - sent to the user, waiting for OK.
Status (Dec 9-10): full animation pipeline built (no still+zoom shortcut).
- comp/anim.py: builds the café + cast, bakes every frame (lead walk/slip/fall/sit/get-up/walk back, flying tray/mug/plate/shards,
  coffee drops + puddle, seated people with typing/phone/worry gestures, glances, faces, light dimming + spotlight beam).
  Modes: `blender -b --python comp/anim.py -- test OUTDIR PCT SPP` (env FRAMES=1,2,.. LITE=1 NORENDER=1) and `-- build work/spotlight.blend`.
  Full build also writes work/feet.json (lead foot heights -> footsteps) and work/timeline.json (shots, head screen pos for bubbles).
- comp/shots.py: 25 camera shots on the VO times.  comp/check.py: clipping finder (run on the built .blend).
- comp/sound.py -> work/audio.wav (public-domain café bed, see audio/CREDITS_audio.md, + synthesised SFX, -14 LUFS).
- comp/edit.py FRAMES.mp4 OUT.mp4: captions, thought bubbles, stamp, stopwatch, title, mux audio.
- comp/kaggle_render.py: upload/push/status/pull (slug spotlight-render-PART, dataset spotlight-blend). Log runs in reels/KAGGLE_GPU.md.
Render plan (Kaggle GPU queue stuck for hours): Kaggle CPU kernels `KACC=none python3 comp/kaggle_render.py push PART A B SPP PCT`
(several in parallel), or local CPU like windlass. Next: test frames OK -> build .blend (no LITE) -> check.py, fix -> Kaggle timing test (3 frames) -> full render in parts ->
join parts -> sound.py -> edit.py -> out/Spotlight.mp4 -> send to the user.

## USER RULE (Dec 9 2026) - "पूरा professional, कोई गलती नहीं दिखनी चाहिए"
- Full real animation for every shot (no still + 2D zoom shortcut).
- Zero visible mistakes: no body inside tables/chairs (key still had the seated man sunk into chair/table), no floating feet,
  no clipping hands/props. Run a mesh-intersection check per shot (BVH overlap of people vs furniture) + contact-sheet review.
- Workflow agreed to propose: low-res animatic for approval first, then final render (Kaggle GPU if the user gives a token).

## Dec 10 render (local CPU)
- patch_cup.py MUST be re-run after any rebuild of work/spotlight.blend (end-shot hand rests on counter, cup on counter; depth check 0 cm).
- Full render running: `blender -b work/spotlight.blend --python comp/local_render.py -- work/loc 50 16` (resumable: just re-run the same command, done frames are skipped).
- Then: ffmpeg upscale work/loc/f_%04d.png -> work/raw.mp4 (1080x1920 lanczos + light unsharp, 30 fps), sound.py (two-pass loudnorm -14 LUFS), `python3 comp/edit.py work/raw.mp4 out/Spotlight.mp4`.
- IMPORTANT: the container shuts down a few minutes after no background task runs, killing blender. Always keep a background wait loop (run_in_background, 2h timeout, re-arm on timeout) while rendering. Delete the 0-byte placeholder png before restarting.

## Dec 10 15:30 UTC
Rebuild + patch_cup done, check/depth PASS (only small cushion dips). Full render restarted from frame 1 into work/loc (resumable: rerun local_render.py, delete 0-byte png first). ETA ~03:00 UTC Dec 11. Then upscale -> edit.py -> deliver.

## Dec 10 22:30 UTC
Found + fixed: lead floated 0.8 m after the fall (floor guard used root-weighted / masked helper verts). Guards now use only rendered vertices. Rebuilt, check/depth PASS (single-table 25 cm = false positive, top view shows feet 10 cm clear). Full render restarted from frame 1, ETA ~11:30 UTC Dec 11.

## Dec 11 09:40 UTC - DONE
Final video: reels/spotlight/out/Spotlight.mp4 (57.6 s, 34 MB, -14 LUFS). Delivered.
