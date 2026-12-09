# Lock X-ray reel: where we are (handoff note)

Goal: a 25-30 s photoreal 3D "how it works" X-ray short (format B in STYLE_LIBRARY.md): how a key opens a pin-tumbler lock.
Original script, no creator names, voice only + light SFX, 2-3 word white captions.

Done:
- comp/lock3d.py: Blender scene (housing X-ray shell, plug, 5 pin stacks with key pins / driver pins / springs, key, shear line, yellow arrows, DOF camera).
  Test still: stills/test1.png (5.5 min/frame on this 4-core CPU, no GPU). Needs work: key barely visible (make it solid and bright),
  backdrop should be sky blue (the door box blocks it: remove or push it far back), fewer white denoise blotches (more samples or no glossy in X-ray shell).
- comp/kaggle_render.py: pushes a Kaggle GPU kernel that downloads Blender 4.2 and renders the scene with CUDA.
- The user saved KAGGLE_API_TOKEN as an environment variable on the Default environment (it reaches a NEW session, not the one that saved it).
  The token value appeared in screenshots in the chat; the user was asked to regenerate it on Kaggle and replace it in the environment.

Next:
1. Check `[ -n "$KAGGLE_API_TOKEN" ]` (never print it). `pip install kaggle` (>= 1.8). `kaggle config view` to confirm.
2. Fix the scene, add the animation (key slides in, pins rise to the shear line, plug turns, camera moves; new angle every 2-3 s).
3. Push a 1-frame GPU test with kaggle_render.py, check speed and look, send the still to the user, then render the full shot list.
4. Write narration, VO (multi_vo.py from reels/roman), captions, SFX at 0.3 gain, no music; encode for phone (see STYLE_LIBRARY).

## User decision (latest)
- Render with Blender EEVEE (fast mode) on the Kaggle GPU, but it MUST look fully real: realistic metal/brass materials, HDRI lighting,
  raytracing/screen-space reflections on, soft shadows, ambient occlusion, high texture detail, sharp (no blur, no noise). AgX view transform.
- First make 1 test frame in EEVEE and show it to the user before rendering the whole video.
- The Kaggle token on the account is named "Rr"; it is set as KAGGLE_API_TOKEN in the Default environment.

## 3D EEVEE version (session of Dec 9, later) - status
- comp/lock3d.py rewritten for EEVEE Next (raytracing, AO, soft shadows, HDRI, AgX, no DOF/blur), procedural brushed brass/steel,
  real key with V-cuts + side grooves, housing/plug with booleans (keyway, pin holes, chambers). Full 30 s animation by a per-frame
  update(): solid lock -> X-ray fade (6.2 s), springs settle, red driver pins block (10.9-14 s), key slides in and pins ride the cuts
  (14.35-16.9 s), shear line turns green on "this line" (23.95 s), plug turns 90 deg (26.3-27.9 s). 13 camera shots, always moving.
  Modes: still OUT FRAME [RES%] | stills DIR f1,f2 [RES%] | anim DIR START END [RES%].
- 3d/: own script.md, Kokoro am_michael VO (speed 1.12, 30 s), word timings, comp/audio.py (self-synth SFX at 0.3, no music),
  comp/edit.py (2-3 word white captions with soft shadow at y~1330, phone encode -> 3d/out/lock.mp4).
  (reels/lock/script.md, vo/, comp/edit.py belong to the separate AI-photo version made by another session - leave them.)
- Kaggle: kernel runs, but gets NO GPU and NO internet even with --accelerator NvidiaTeslaT4 (nvidia-smi missing, DNS fails).
  Most likely the Kaggle account is not phone-verified (needed for GPU + internet). Until then, renders run here on CPU
  (EEVEE via Mesa llvmpipe: apt libegl1 libgl1-mesa-dri; Blender 4.2.3 in the scratchpad).
- Next: user approves the test frame -> render all 900 frames (GPU on Kaggle once verified: push "anim /kaggle/working/out/frames 0 899",
  pull lock_raw.mp4) -> python3 3d/comp/edit.py work/lock_raw.mp4.
