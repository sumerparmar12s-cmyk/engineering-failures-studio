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
