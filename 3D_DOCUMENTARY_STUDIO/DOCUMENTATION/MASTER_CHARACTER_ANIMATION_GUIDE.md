# MASTER Character Animation Guide
How human characters are built and animated in this studio, using the tools we actually have. Read with MASTER_3D_DOCUMENTARY_PRODUCTION_STANDARD.md (Parts 2-3).
Status: ✅ tested · 🔧 works, being improved · 🗓 planned.

## 1. Building a character (MakeHuman / MPFB 2, CC0)
Code: `PYTHON_SCRIPTS/docstudio/human.py` and `make_kid()` in `reels/centralia/comp/yard.py`.

| Control | Where | Notes |
|---|---|---|
| Age | `phenotype.age` | 0 = 1 yr, 0.1875 ≈ 11-12 yrs, 0.5 = 25 yrs, 1 = 90 yrs. A child gets child proportions (bigger head ratio, shorter limbs) automatically. |
| Height, weight, muscle, proportions | `phenotype.*` | Use real ranges. A 12-year-old is about 1.45-1.55 m. Check with the `BOY` print (hip height, leg length). |
| Ethnicity mix | `race` | Use the right skin with it (below). |
| Face shape | `targets` | e.g. `chin-width-incr`, `nose-scale-horiz-incr`, `head-square`. Keep a character's targets in its design sheet so identity never changes. |
| Skin | `skin_mhmat` + `skin_material_type='ENHANCED_SSS'` | Textured skin with SSS: not flat colour, not plastic. Skins in `mpfb/data/skins` (young/middleage/old × caucasian/african/asian, male/female). |
| Eyes, brows, lashes | `eyes='high-poly'`, `eyebrows`, `eyelashes` | |
| Hair | `hair='short02/...'` | Mesh hair cards with alpha. Fine at mid distance; 🗓 particle hair for extreme close-ups. |
| Clothes | `clothes=[...]` | Shirts, jeans, casual suits, boots, shoes. 1981 boy: t-shirt + jeans + sneakers. |

Skin approval (Part 2B): render the character in a neutral daylight test (`BLENDER_TEMPLATES/outdoor.blend`), save it to `DOCUMENTATION/proofs/<char>_daylight.jpg`,
then test the same character in each scene's lighting. Firelight must be local: use small orange point lights near the fire plus a neutral fill so the skin keeps its tone.

## 2. Rig and pose engine (`docstudio/mocap.py` → `Poser`)
MPFB 'default' rig: spine05..01, neck01-03, head, clavicle/shoulder, upperarm01/02, lowerarm01/02, wrist, finger1-5 × 3 joints,
upperleg01/02, lowerleg01/02, foot, toe, plus face bones (jaw, eyes, eyelids, brows, lips).

| Call | Use |
|---|---|
| `P = Poser(rig)` | The rig object stays at the origin; the body moves through `P.root(rot3, pos)`. |
| `P.aim(bone, dir)` | Point a bone in a world direction (spine, neck, head, feet). |
| `P.ik_leg(side, ankle_target, knee_pole)` | Feet locked to exact ground points: no sliding. |
| `P.ik_arm(side, wrist_target, elbow_pole)` | Hands on an object (root, rope, another hand). |
| `P.grip(side, amount)` | Curls all finger joints (0 open … 1 fist). 🗓 per-finger staged grip (below). |
| `P.key(frame)` | Keys the whole pose. Poses are computed per frame, so the result is frame-exact. |
| `Clip(bvh)` + `P.from_clip(sample, …)` | CMU mocap retarget (walk/run/jump clips in `.toolchain/mocap`, more downloadable). |

Pattern for every action: compute the body root path from physics (gravity, speed), place feet and hands with IK on real contact points,
add spine, head and eye direction from the story ("he looks at the crack"), and key every frame.

## 3. Movement recipes
| Action | Recipe | Status |
|---|---|---|
| Walk | CMU 07_01 / 08_01 clip, `Clip.sample(t)`, feet re-locked with IK on contact frames, 1.2-1.4 m/s (child 1.1). Heel strike → flat → toe-off; pelvis bob ±2 cm; arms opposite. | 🔧 retarget written; contact lock 🗓 |
| Single step + stop | keyed IK: swing foot arc (9 cm lift), hips forward and down 1.5 cm, arms counter-swing (`yard.py fall`, frames 0-14) | 🔧 in test |
| Run | CMU 35_01 / 02_02 clip, body lean 10-15°, flight phase, 3-4 m/s child | 🗓 |
| Ground gives way / fall | anticipation (knees buckle, arms fly up), then free fall z = ½·g·t² from the release frame, legs trail, head tucks, camera follows (`yard.py fall`) | 🔧 in test |
| Hang from a root | both wrists IK on the root, grip 1.0, body below the hands (pendulum sway ±3 cm), legs kicking (sin 5 Hz ±12 cm) (`yard.py hang`) | 🔧 in test |
| Two-person grab and pull | shared meeting point G(t): rescuer hand IK → G, victim hand IK → G, both grip; victim root rises with ease, rescuer leans back (`yard.py pull`) | 🔧 in test |
| Get up, sit, climb, carry, push | Poser + IK recipes | 🗓 |

## 4. Hands and fingers
Staged grip (Part 3), 🗓 to add as `Poser.grip_staged(side, u, obj_radius)`:
- u 0-0.3: approach, palm aligns;
- 0.3-0.6: fingers 2-5 close joint by joint (proximal → distal, 2-frame offsets per finger);
- 0.6-0.8: thumb opposes;
- 0.8-1: wrist settles and the forearm drops 1-2 cm under load.

Contact rule: curl stops at the object radius (finger tip distance ≥ radius), so no fingers pass through the object.

## 5. Face 🗓
The default rig has face bones. Planned presets (subtle, not cartoon):
- **blink:** 3 frames close, 4 open, every 2-6 s, random;
- **eye look-at:** eye bones aimed at a target empty;
- **surprise:** brows up 2 mm, eyes wide;
- **fear:** brows up and together, mouth slightly open;
- **pain / effort:** brows down, eyes narrowed, jaw clenched;
- **relief.**

Saved as pose actions after testing in close-up renders.

## 6. Cloth and hair 🗓
- **Cloth:** Blender cloth modifier on the MPFB garment with the body as collider, baked per hero shot (CPU cost: minutes per second of animation).
  Use it only where cloth is clearly visible (falls, pulls). Otherwise the garment follows the skin weights.
- **Hair:** short hair needs little motion; damped secondary motion on a hair bone for falls.

## 7. Honest limits (CPU-only container)
- Body mechanics, IK contact, grips and camera can look professional.
- Facial acting and per-finger close-ups are the weakest area: keep faces at mid distance or turned away during action until the face presets pass QC.
- Strand hair and full cloth simulations on every shot are too slow here. Use them for hero shots only, or on a GPU.
