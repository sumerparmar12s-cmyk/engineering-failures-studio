# Windlass reel (tractor in mud, Spanish windlass) - handoff
Skill: .claude/skills/realistic-3d-reel. Setup: `bash tools3d/setup3d.sh`.
Done: script.md (original story), comp/scene.py key still -> stills/key_windlass.png (user saw it), tools3d/tractor_example.py.
Next:
1. Test tools3d/mocap.py with .toolchain/mocap/07_01.bvh (contact sheet of 8 frames); fix any limb flips / foot sliding.
2. Shots per script.md, timeline dict shared by animation + audio; farmer walks the bar around the post (mocap walk bent on a
   circle via path=, arms IK to the bar), rope coils on the post and goes taut, tractor creeps out in jerks, wheel spin + mud.
3. VO (Kokoro), SFX (engine, mud, steps, rope/wood creak), render 24 fps in parallel chunks, captions, encode, deliver.
