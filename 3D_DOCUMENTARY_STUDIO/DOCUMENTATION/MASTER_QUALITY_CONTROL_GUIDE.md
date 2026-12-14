# MASTER Quality Control Guide
Read with MASTER_3D_DOCUMENTARY_PRODUCTION_STANDARD.md (Part 14) and STYLE_LIBRARY.md (mandatory QA).
Nothing is delivered and nothing goes into the library as "approved" before these checks pass.

## 1. Production plan file (before building): `reels/<name>/production_plan.md`
1. Script lines with times (from the word timings).
2. Character and object design sheet: each item's look, materials, proportions and identity.
3. Animation timeline per shot: what moves, when (frames), how, and why.
4. Camera sheet (MASTER_CAMERA_AND_LIGHTING_GUIDE §1).
5. Lighting and colour per shot.
6. SFX and music cue sheet (MASTER_SOUND_DESIGN_GUIDE §1).

## 2. Per-shot preview loop
1. Render 3 consecutive frames of every moving part: confirm they move correctly (wheels, fingers, feet, smoke).
2. Render a low-res preview of the whole shot (25 %, 8 spp, every 2nd frame if needed), make a contact sheet, and watch it as video:
   ```bash
   ffmpeg -framerate 30 -i work/prev/<shot>/f_%04d.jpg -c:v libx264 -crf 23 work/prev/<shot>.mp4
   ffmpeg -i work/prev/<shot>.mp4 -vf "fps=4,scale=270:-1,tile=8x2" work/prev/<shot>_sheet.jpg
   ```
3. Check:
   - **anatomy and proportions:** child looks like a child, no broken joints, elbows and knees bend the right way;
   - **skin and material colours:** no orange or plastic skin;
   - **expression:** fits the story moment;
   - **fingers:** wrap the object, no penetration;
   - **feet:** no sliding or floating (lowest vertex vs ground on contact frames);
   - **objects:** interactions and collisions, nothing floating or passing through;
   - **camera:** motivated, smooth ease;
   - **light and shadows;**
   - **logos:** none visible.
4. Fix, render a new preview, and repeat until it passes.
5. Write the shot report (below) in `reels/<name>/qc.md`.

Shot report template:
```
### Shot <id> (<sec>) - PASS / FAIL (preview vN)
Works:
Looks unnatural:
Corrected:
Still incomplete / limitation + best alternative:
```

## 3. Whole-video checks (before delivery)
- Contact sheet every 0.75 s of the full edit: no text over text, subject or map lines; captions in the safe zone.
- Map glitches (gaps, wrong borders); facts vs sources (CREDITS.md).
- Sound sync: impacts on the frame, footsteps on contacts.
- Loudness: -14 to -16 LUFS, TP ≤ -1 dBTP.
- Encode: H.264 Main 4.1, 1080x1920, ≤ 40 MB for reels; ffprobe check.
- Watch the complete video once at full speed.

## 4. Library approval
- A new animation, rig or preset goes into `3D_DOCUMENTARY_STUDIO` as approved only after it passed §2 in a real shot.
- Its demo render is saved in `ANIMATION_PRESETS/demos/`.
- Its status in MASTER_PRODUCTION_GUIDE.md changes to ✅.
