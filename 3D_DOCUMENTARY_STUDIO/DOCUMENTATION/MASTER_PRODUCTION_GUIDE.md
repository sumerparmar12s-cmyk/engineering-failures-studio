# 3D Documentary Studio - Master Production Guide

The permanent, reusable production system for all faceless 3D documentary reels and videos.
Everything here is in git (branch `claude/optimistic-babbage-7xe72d`), so it survives a new chat or a new container.
Large downloaded files (textures, models, HDRIs, MakeHuman packs: ~3 GB) live in the gitignored cache `.toolchain/`;
the **manifest** in git records every one of them (source + licence) and one command restores them.

Status legend: ✅ built and tested · 🔧 works, being improved · 🗓 planned (not built yet).

## 0. Start of every new chat / container (5-10 min)
```bash
bash tools3d/setup3d.sh                                          # Blender 4.2.3, MakeHuman (MPFB), Kokoro TTS, mocap  -> SETUP3D OK
python3 3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/fetch_assets.py     # restores every texture/model/HDRI in the manifest (skips existing)
```
Blender: `B=.toolchain/blender/blender-4.2.3-linux-x64/blender` · `$B -b --python script.py -- args`

## 1. Folder map
| Folder | What is inside | Status |
|---|---|---|
| `ASSETS/manifest.json` | every external asset: name, kind, res, cache path, licence, source URL | ✅ 64 entries |
| `ASSETS/{CHARACTERS,ENVIRONMENTS,PROPS,VEGETATION}/INDEX.md` | auto-generated tables of the manifest | ✅ |
| `TEXTURES/INDEX.md` | PBR texture sets (Poly Haven CC0, 1k-2k) | ✅ 25 sets |
| `MATERIALS/materials_library.blend` | 30+ ready materials on labelled spheres (soil, rock strata, shale, coal, burning coal, lawn, mud, gravel, asphalt, timber, charred timber, bark, painted siding, roof, metal, water, fissure glow...) | ✅ verified |
| `BLENDER_TEMPLATES/` | `outdoor.blend`, `underground.blend`, `historical.blend` (1960s grade), `map.blend` | ✅ verified |
| `PYTHON_SCRIPTS/docstudio/` | the code library (below) | ✅ |
| `ANIMATION_PRESETS/` | camera + effects presets (`docstudio/anim.py`), character actions (see §6) | 🔧 |
| `GRAPHICS_TEMPLATES/` | map engine (`merc.py`, `tiles.py`), edit/caption engine (`edit.py`, `segs.sh`, `assemble.sh`), fonts (OFL) | ✅ |
| `AUDIO_LIBRARY/` | 61 original SFX (`sfx/*.flac`), SFX generators, VO script (`vo.py`), mix script (`sound_full.py`) | ✅ |
| `RENDER_PRESETS/` | see `docstudio/render_presets.py` + §7 | ✅ |
| `PROJECTS/CENTRALIA/` | pointer to the live project `reels/centralia/` | ✅ |
| `BACKUPS/` | dated copies made before any library file is overwritten (git history is the second backup) | ✅ |
| `DOCUMENTATION/MASTER_*.md` | permanent production standard + 5 guides (character animation, object physics, camera & lighting, sound, QC) | ✅ |
| `DOCUMENTATION/proofs/` | test renders proving each .blend reopens and renders | ✅ |

## 2. Code library (`PYTHON_SCRIPTS/docstudio/`)
```python
import sys; sys.path.insert(0, '3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/docstudio')
import lib, materials as M, anim, render_presets as RP, mocap
sc = lib.setup(pct=50, spp=16)                 # Cycles, AgX, 30 fps, 1080x1920, JPEG frames, resume-safe
lib.world('kloofendal_48d_partly_cloudy_puresky_2k.hdr', 1.0, rot=120)        # HDRI light (cam_col=... for a dark background)
rock = M.rock_strata(); coal = M.coal(burning=True)                             # materials
lib.box('layer', x0, x1, y0, y1, z0, z1, rock); lib.house(...)                  # geometry helpers
fire = anim.fire('f1', loc, size); anim.fade_volume(fire, [(0, 0), (30, 1)])   # effects
cam, tgt = lib.camera(35); anim.path(cam, tgt, [(0, pos, look, 35), (90, pos2, look2, 28)]); anim.handheld(cam, 0.003, 14)
RP.apply('final'); RP.render_range(0, 90, 'work/frames')
```
| file | contents |
|---|---|
| `lib.py` | setup, world/HDRI, `pbr()` (box-projected PBR, `tint`, `paint`), flat, box, boolean cut, glTF import, procedural fire/smoke `volume()`, flicker lights, camera, keys, hand-held shake, `house()` |
| `materials.py` | the material library (each function = one material; `LIBRARY` lists them) |
| `anim.py` | camera moves (path, push-in, pull-back reveal, orbit, crane, impact shake, hand-held), effects (smouldering fire, campfire, smoke plume, ground vent, dust puff, fade, falling pieces, vanish) |
| `mocap.py` | `Poser`: root, aim, two-bone IK for arms/legs, finger grip, keying; CMU BVH retargeting (`Clip`) |
| `grip.py` | `place_hand` (palm centre on a target with finger direction + palm normal), `palm()`, weight-based `_hand_verts`, `hand_gap` KD-tree skin distance: fit loops for measured contact (tested on Molasses: handshake 1.2 mm, can -5.4 mm, pole, stamp knob) |
| `posekit.py` | `hand_on_mug` (measured wrap grip, skin gap -3..+4 mm), `lean`, `head_yaw`, `settle_feet` (after a `locomotion.Mover` stop: feet under the hips, pelvis back to standing height), `mug()` (tested on the Christmas-ban reel: family toast, wassail tankards) |
| `human.py` | MakeHuman (MPFB, CC0) character builder |
| `render_presets.py` | preview / final / final_gpu / still + GPU auto-detect + resume-safe frame loop |
| `phget.py` | Poly Haven downloader (used by fetch_assets.py) |
| `../asset_manifest.py`, `../fetch_assets.py` | manifest + restore; `fetch_assets.py --add tex NAME 2k` downloads AND records a new asset |
| `../make_library.py`, `../verify_library.py` | rebuild the .blend library (backs up first) and verify (missing textures = 0 + proof render) |

## 3. Start a new 3D project
1. `mkdir reels/<name>/comp` and copy the closest Centralia script (`reels/centralia/comp/under.py` = cross-section/underground, `yard.py` = outdoor with people) as the starting point, or open a template .blend.
2. Re-use materials from `materials.py`; add a new texture only with `fetch_assets.py --add ...` (records licence).
3. Animate with `anim.py` + `mocap.Poser` (§6). Keep one timeline of event seconds shared by picture and sound.
4. QA rules (STYLE_LIBRARY.md): 3 test frames per moving part, no logos, contact-sheet overlap pass, map glitch check.
5. Render (§7), edit with `GRAPHICS_TEMPLATES`, mix with `AUDIO_LIBRARY`, encode H.264 Main 4.1 ≤ 40 MB.
6. Anything new and reusable → move into `docstudio/`, add to this guide, rebuild + verify the library.

## 4. Graphics (`GRAPHICS_TEMPLATES/`)
Satellite maps: EOX Sentinel-2 cloudless tiles (CC BY 4.0, credit required) via `tiles.py`, Mercator math `merc.py`, borders/water from US Census TIGER (public domain).
Captions: yellow pill, black bold text, 2-3 words, safe zone y 890-1420, never over other text / subject / map lines (`Screen.pill` in `edit.py`, label clamp + padding 18).
Fonts (OFL): Bebas Neue (titles), Oswald (labels), Playfair Display, Courier Prime, Special Elite (archival/date cards).
Counters / date cards / location markers / X cards: built in `edit.py` per reel (Centralia adds the `$663 MILLION · 1983 ESTIMATE` counter).

## 5. Audio (`AUDIO_LIBRARY/`)
- Voice: Kokoro `am_michael`, speed 1.15 (`vo.py`: script lines + per-line pauses + number spelling). Word timing: `.claude/skills/engineering-failures-video/scripts/transcribe.py <project>`.
- SFX: `sfx/*.flac` (61 original synthesised sounds: whooshes, hits, rumbles, fire bed, wind bed, creak, crunch...). More can be generated with `generators/*.py` (numpy, original = no licence issue).
- Field recordings: Internet Archive / radio aporee, Public Domain Mark only; log every one in the project's `CREDITS.md`.
- Mix: voice on top, SFX ducked, no music; master `loudnorm=I=-14:TP=-1.5:LRA=9`, 48 kHz; AAC 160k in the final mp4.

## 6. Character animation and physics system
Honest scope: this runs on a 4-core CPU without a GPU. Body motion, IK contact, grips, rigid physics, fire/smoke and camera work
can reach a professional level. Fine facial acting, cloth simulation on every shot, and strand hair are the weakest parts and are
used only in close-ups where they matter.

| Area | How | Status |
|---|---|---|
| Walk / run / jump / turn | CMU mocap BVH -> `mocap.Clip` -> `Poser.from_clip` on the MPFB 'default' rig, baked to Blender Actions | 🔧 walk tested earlier; library of actions 🗓 |
| Step, fall, hang, reach, grab-and-pull (2 people) | keyed `Poser` poses with IK (Centralia `yard.py`) | 🔧 being tested in Centralia |
| Foot contact / sliding | foot IK targets locked to the ground while in contact; QA script measures foot drift per contact | 🗓 |
| Hands / fingers | `Poser.grip(side, amount)` + `grip.py` measured palm placement and skin-distance fit loops (Molasses reel: handshake, tin can, paint pole, stamp knob, palms on plank/paper) | ✅ |
| Face | MPFB default rig face bones: blink, eye look-at, jaw, brows -> subtle fear / surprise / pain presets | 🗓 |
| Cloth / hair | Blender cloth on MPFB clothes for hero close-ups; hair sway as damped secondary motion | 🗓 |
| Ground collapse / debris | keyed gravity + tumble (`anim.falling_pieces`); Blender rigid-body bake for collisions | ✅ keyed · 🗓 rigid-body preset |
| Fire / smoke / dust | procedural animated volumes (no bake), firelight flicker | ✅ |
| Wind / rain / water | 🗓 (grass wind via displacement, rain particles, water material ✅) | 🗓 |
| Animals: realistic rigged elephant | `docstudio/elephant.py` (CC-BY Asian elephant, Objaverse): trunk (spray/drink/curl-to-mouth/over-back poses), head, ears, tail, procedural idle, source walk cycle (NLA). Restore: `fetch_cc_models.py elephant` + `prep_model.py -- elephant` (elephant reel) | ✅ |
| Liquid jets (trunk / hose spray) | `reels/elephant/comp/escene.py` `spray()`: particle jet bone-attached + aimed (gravity-compensated), splash, coffee stain shader on car paint; caches baked with pre-roll | ✅ |
| Fire / explosion (Mantaflow) | `docstudio/fx_fire.py`: gas domain + fire/smoke shader, burner/whoosh/blast/wreck flows, debris burst, fire lights, intact->burnt vehicle swap, `bake()` (elephant reel) | ✅ |
| Vehicles | CC-BY classic Chevy pickup new/used/ruined (`prep_model.py -- chevy_new|chevy_ruined`, `fix_chevy.py`), gas pump, grill, gas can: `ASSETS/cc_models.json` | ✅ |
| US gas station set | `escene.station()`: canopy with FactSphere fascia, LED panels, pump islands, price sign, store | ✅ |
| Human realism (MPFB) | `docstudio/humanfx.py`: strand hair (calibrated length, over hair-mesh base), stubble, skin pores, knit fabric, chest print logo on tee (FactSphere), face bones (smile/squint/jaw), armature-space `aim()` posing. Duvet drape over a moving body: `reels/tickle/comp/scene.py` `drape()` ray-cast height field | ✅ |
| Camera | `anim.py`: path with ease in/out, push-in, pull-back reveal, orbit, crane, impact shake, hand-held | ✅ |
Approved actions will be saved as Blender Actions (NLA-ready) in `ANIMATION_PRESETS/actions.blend` with demo renders in
`ANIMATION_PRESETS/demos/`, only after the QA checks (foot sliding, joint limits, deformation, collisions).

## 7. Rendering
| preset | settings | where |
|---|---|---|
| preview | 25 %, 8 spp | checks |
| final | 50 % (540x960 -> upscaled), 16 spp + OIDN denoise, ~40-70 s/frame | this cloud CPU (render in background, resume-safe) |
| final_gpu | 100 % 1080x1920, 64 spp + OIDN, OptiX/CUDA | Kaggle T4 (see `reels/KAGGLE_GPU.md`, max 2 GPU sessions, own kernel slug) or a local RTX laptop |
Local GPU (e.g. RTX 3050/4050 laptop): install Blender 4.2, open the .blend, Preferences > System > OptiX, then
`blender -b scene.blend --python 3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/docstudio/render_presets.py -- final_gpu 0 146 out/frames`.
Cloud GPU: pack the scene (`File > External Data > Pack Resources`) so the .blend carries its textures, then render on Kaggle.

## 8. What is automated vs manual
Automated: asset download + licence record, materials, templates, scene building from scripts, camera moves, fire/smoke,
voice-over, word timing, captions, maps, sound mix, encode, contact-sheet QA images.
Still manual (judgement): story and script, shot design, checking every test frame and contact sheet, facial/hand close-ups,
fixing anything that looks wrong, final watch-through.
