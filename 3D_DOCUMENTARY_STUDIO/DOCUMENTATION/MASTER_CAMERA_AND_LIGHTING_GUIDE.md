# MASTER Camera and Lighting Guide
Read with MASTER_3D_DOCUMENTARY_PRODUCTION_STANDARD.md (Parts 7-8).

## 1. Shot sheet (fill one row per shot in `reels/<name>/production_plan.md`)
| shot | sec | position / height | lens | subject dist | framing / angle | focus target | f-stop | move (dir, speed) | start → end | ease | motion blur | transition |
|---|---|---|---|---|---|---|---|---|---|---|---|---|

## 2. Camera presets (`docstudio/anim.py`)
| Preset | Use | Typical values |
|---|---|---|
| `path(cam, tgt, keys)` | any planned move; smoothstep ease-in/out between keys | keys = (frame, pos, look, lens) |
| `push_in` | slow emotional push, endings | 0.2-0.5 m over 5-8 s, 28-35 mm |
| `pull_back_reveal` | from detail to context (tunnel to town) | close 22 mm, then wide 34 mm |
| `orbit` | establishing a model or diorama | 10-20° over 6 s |
| `crane` | rise over a scene | 2-4 m rise |
| low tracking | walking feet, ground level | 0.3-0.4 m high, 35 mm, f/2.8 |
| top-down | looking into a hole or shaft | 22-24 mm |
| `impact(cam, f0, dur, amp)` | ONLY on a real impact (ground drops, hit) | amp 0.03-0.06 rad, 15-25 frames decay |
| `handheld(cam, amp, scale)` | subtle documentary life, not shake | amp ≤ 0.004 rad |

Rules:
- Every move has a reason. Never random moves or constant shake.
- Lens 22-35 mm for 9:16 reels.
- DOF focuses on the subject with a target empty.
- Motion blur on for fast action (falls): `sc.render.use_motion_blur = True`, shutter 0.5.

## 3. Lighting presets
| Preset | Setup | Where |
|---|---|---|
| Daylight (partly cloudy) | `kloofendal_48d_partly_cloudy_puresky_2k.hdr` 1.0 + sun 3.2 W/m², angle 2°, warm 1.0/0.94/0.86 | `BLENDER_TEMPLATES/outdoor.blend` |
| Overcast / abandoned | `farmland_overcast_4k.hdr` 0.9 + sun 0.6 | Centralia ending |
| Sunset | `evening_road_01_puresky_2k.hdr`, sun low (5-10°), 3500 K | 🗓 template |
| Underground / firelight | world seen as near-black by the camera (`cam_col`), HDRI only as faint fill; fire = flicker point lights 1250-1450 K, 350-450 W along the fire; a cool area fill (30 m, 2500 W) so the rock isn't pitch black | `underground.blend` |
| Historical (1960s) | daylight + compositor grade: saturation 0.65, warm gain, lifted blacks, 6 % grain | `historical.blend` |
| Night, rain, fog, indoor | 🗓 (moon HDRI or sky texture at low strength; fog = world volume scatter 0.002-0.01) | 🗓 |

## 4. Colour management
- AgX, look "Medium High Contrast", in every scene.
- No orange-and-teal or neon. Skin is checked under neutral daylight first.
- Firelight stays local, so the face is not orange all over.
- Colour per scene is part of the plan. Centralia:
  - backyard: natural, slightly warm;
  - underground: black and deep orange;
  - 1960s: desaturated warm;
  - maps: natural satellite;
  - ending: muted overcast.
