---
name: realistic-3d-reel
description: Make a 25-40 s photoreal 3D animated reel (Blender, real humans + machines + nature, real sounds) inspired by a reference video the user sends, with an ORIGINAL story so there is no copyright or "unoriginal content" problem. Use when the user sends a reference mp4 and asks for "ऐसा 3D वीडियो / ऐसा एनिमेशन / realistic 3D", or says "Make a 3D reel like this".
---

# Realistic 3D reel from a reference video

FIRST read `3D_DOCUMENTARY_STUDIO/DOCUMENTATION/MASTER_3D_DOCUMENTARY_PRODUCTION_STANDARD.md` (+ the MASTER guides) and re-use the studio library
(`3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/docstudio`, materials, templates). It overrides older rules here where they differ (e.g. music is now used).

The user (Hindi speaker, beginner) posts 1-2 reels a day on Facebook/YouTube for a US/UK/CA/NZ audience.
They send a reference video (human-made 3D animation, e.g. a farmer pulling a tractor out of mud) and want
"same feel, same detail, fully realistic" but a DIFFERENT story. Reply to them in short, simple US English (no Hindi).
Read STYLE_LIBRARY.md (story engine, HOOK LOG, caption/pill rules, encode rules) before writing anything.

Every container is fresh: commit + push after every milestone, and keep `reels/<name>/NEXT.md` up to date
(what is done, what is next, exact commands), so any other chat can continue the work.

## 0. Setup (every new chat, ~5-10 min)
`bash tools3d/setup3d.sh` -> must end with `SETUP3D OK`. It installs Blender 4.2.3 (.toolchain/blender), EGL libs,
MPFB 2 (MakeHuman) + CC0 packs, Kokoro TTS, base Poly Haven CC0 assets, CMU mocap clips (.toolchain/mocap).
Blender: `.toolchain/blender/blender-4.2.3-linux-x64/blender -b --python script.py -- args`.
Workbench and EEVEE need EGL; if EEVEE fails, use Cycles.

## 1. Study the reference (do not skip)
- `ffmpeg -i ref.mp4 -vf fps=1,scale=270:-1,tile=6x4 sheet%02d.png` and look at every sheet; also get the duration and audio (`ffprobe`).
- Write `reels/<name>/ref_notes.md`: setting, characters (age, clothes), machines/props, the trick/physics shown,
  shot list with seconds, camera style (height, lens, movement), pacing (cut every N s), sound layers (engine, rope, mud, steps, voice?).
- This is what the user means by "detailing": match the LOOK, PACE and SOUND DESIGN, not the content.

## 2. Original story (copyright-safe), same TYPE as the reference
Research the reference fully first (step 1) and make a NEW video of the very same type: same kind of world, characters,
problem-and-clever-fix structure, pacing, hook style energy, sound richness and level of detail. Only the story is new.
Change at least: the problem, the trick/solution, the setting details, the character look, every camera shot, all words.
Keep: the genre (rural machine problem solved by a clever physical trick), realism, pacing, sound richness.
Never copy: script lines, exact story, character design, logos, watermarks, music, creator name. No brand logos on machines.
- One physics/engineering idea per reel (lever, pulley, windlass, friction, buoyancy, centre of gravity...). Claim-check it.
- Hook: line 1 = character + stake, new hook style (check and update HOOK LOG). Use the 4-step loop from STYLE_LIBRARY.
- Write `reels/<name>/script.md`: shot table (seconds, action, camera, sounds) + narration + claim check.
- Example: `reels/windlass/script.md` (Spanish windlass, tractor stuck in mud).
- SCRIPT LOOP (user rule, do it exactly like this):
  1. Send the user a DRAFT script in simple, natural US English, written like a person telling a story to a friend
     (a named character, his problem, "but he didn't give up", a "why does this work?" beat, a warm closing line).
     Add a small shot table (seconds, what is on screen, sounds) under it. Do NOT start building yet.
  2. The user edits it and sends their edited version back. THEIR version is the source of truth: keep their story, order and
     lines. Only point out real problems briefly (missing fact, physics wrong, slow first 2 s, too long) and suggest a fix.
  3. Polish it into natural, spoken US English: how an American friend would tell it (contractions, everyday idioms like
     "hit the gas", "wasn't about to quit", "kinda crazy", "a whole lot of"), US spelling/units. Not a word-for-word
     rewrite. Show the final text to the user with a one-line note on any change, then build after their OK.
  Everything is US English: narration, captions and talking to the user.
- Hook: match the reference's hook TYPE (e.g. instant visual problem in the first second + a surprising promise), but with new words.
- Editing: add what helps retention: cuts on action, speed ramps on the key moment, a slow-motion beat, a freeze-frame with
  a yellow label/arrow explaining the physics, punch-in zooms, whoosh/impact SFX on cuts, captions (2-3 words).

## 3. Show ONE key still before animating
USER RULE (Dec 9 2026, said in another chat): once the script is final, do NOT stop to wait for approval of stills or previews. Keep working through to the final video; send previews as you go but do not wait. Only stop if something is truly blocked and needs a decision only the user can make.
Send it together with the script. Build the scene, render one 1080x1920 frame (Cycles 96 spp ~3-4 min on CPU), fix anything wrong (black grass cards,
floating feet, clipping, wrong scale), send it with SendUserFile and the story. Continue only after the user says OK
(or if they said "don't wait").

## 4. Build blocks (reuse, don't start from zero)
- `tools3d/human.py` -> `make()` returns (rig, meshes). MakeHuman male farmer in overalls; change phenotype
  (age/weight/race), clothes (`.config/blender/4.2/extensions/.user/user_default/mpfb/data/clothes`), hair, face targets.
  Use the 'default' rig (has fingers). Female/child: change gender/age, use female clothes.
- `tools3d/mocap.py` -> `retarget(rig, bvh, n_frames, fps, path=...)`: aims every MPFB bone along the matching CMU bone
  (direction matching, rest pose independent). STATUS: written, first test still pending - verify with a contact sheet
  (render 8 frames, look for foot sliding / twisted limbs) before using it in a shot. `path(i, hips)` bends the trajectory
  (e.g. walking in a circle). Arms holding things: add IK constraints (lowerarm02 -> empty on the handle, chain 4) on top.
  CMU clip index: mocap.cs.cmu.edu (subject/trial descriptions); download more with the URL pattern in setup3d.sh.
- Static poses (crouch, lift, push): `aim(bone, direction)` pattern in `reels/windlass/comp/scene.py`.
- Assets: `python3 tools3d/phget.py tex|model|hdri NAME [res]` (Poly Haven, CC0, no account). Look up names with
  `curl -s https://api.polyhaven.com/assets?t=models`. Machines not on Poly Haven: model from primitives like
  `tools3d/tractor_example.py` (rounded boxes + bevels, real tyre lugs, PBR rust/paint textures, dirty paint material).
- Ground: wet mud with puddles + displacement (`wet_mud()` in reels/windlass/comp/scene.py), grass instances (fix: alpha map).
- Feet on ground: lowest vertex of all `man*` meshes. Always check for clipping into props.

## 5. Make it move like real life
- Real speeds: walk 1.3 m/s, heavy push/pull walk 0.4-0.7 m/s with forward lean, rope goes from sag (catenary) to dead
  straight with small vibration when loaded, a stuck vehicle creeps in jerks (0-5 cm moves, settle, move), wheels spin
  faster than the vehicle moves while stuck, mud clods fly off the tread (particles) and drip.
- Weight: ease-in/ease-out on everything, anticipation before effort, small camera handheld shake (noise on rotation),
  new camera angle every 2-3 s, low cameras near the ground for scale, shallow-but-sharp DOF on the subject.
- Animate in Python per frame (keyframes or a frame_change handler); keep one `timeline` dict of event times (s) that both
  the animation and the sound script read, so picture and sound are frame-exact.

## 6. Render
- 24 fps. Cycles CPU: ~1-3 min/frame at 32-64 spp + denoise -> split frames into 3-4 parallel processes, PNG frames in
  `work/frames/`, resume-safe (skip existing). A 35 s reel = 840 frames ≈ 8-15 h on CPU: start it early, run in background.
- Faster: Kaggle GPU (`reels/lock/comp/kaggle_render.py`, needs KAGGLE_API_TOKEN env var; never print it).
  Several chats share ONE Kaggle account at the same time: read and update `reels/KAGGLE_GPU.md` before every GPU render
  (own kernel slug per reel, never cancel another chat's kernel, never create extra Kaggle accounts). EEVEE Next only
  if a test frame looks equally real.

## 7. Sound (must feel real)
- Narration: Kokoro `am_michael` (copy `reels/lock/multi_vo.py` + `fix_words.py`), word times with the
  engineering-failures-video skill's `scripts/transcribe.py`. No background music.
- SFX layers synced to the `timeline`: engine idle/rev (tractor), tyre spin + mud slurp, footsteps in mud on every foot
  contact frame, rope creak/stretch on load, wood creak of the post, wind/birds bed. Library: `reels/tmi/audio/sfx`
  (+ `reels/sounds`). Missing sounds: royalty-free/CC0 only (no account sites), or synthesise. Never ripped audio.
- Mix: SFX under voice (sidechain), loudnorm -14 LUFS (pattern: `reels/lock/comp/audio.py`).

## 8. Edit + deliver
- Captions/pills per STYLE_LIBRARY (safe zone y 890-1420, yellow pill + black bold text, no overlap, no blur).
- Encode: H.264 Main 4.1, 1080x1920, two-pass ~4 Mbps, AAC 160k, <= 40 MB (pattern in reels/lock/comp/edit.py).
- Send `out/<Name>.mp4` with SendUserFile + a short English summary + a ready English caption/description. Commit + push.

## Honest limits (tell the user when relevant)
Finger grip and facial expressions are the weakest parts (~70% of a pro studio). Animals with fur and crowds are hard.
First reel of a new world: 2-3 days. Reusing characters/props/mocap: 1-2 days. Rendering is the slowest part on CPU.
