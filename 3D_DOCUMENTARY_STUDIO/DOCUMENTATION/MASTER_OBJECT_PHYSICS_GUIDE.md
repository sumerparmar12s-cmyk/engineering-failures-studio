# MASTER Object, Physics and Material Guide
Read with MASTER_3D_DOCUMENTARY_PRODUCTION_STANDARD.md (Parts 4-6). Status: ✅ tested · 🔧 works · 🗓 planned.

## 1. Decide per object (write it in the shot plan)
For each visible object: should it be still, move, rotate, fall, break, bend, swing or vibrate? Does it react to wind, gravity, water, fire or contact?
Give the reason, start frame, end frame and method. Animate only what the story or physics justifies.

## 2. Methods we use
| Effect | Method | Code | Status |
|---|---|---|---|
| Collapsing ground | polar-cell pieces of lawn + soil (prisms), settle 1-3 cm (cracks open), then gravity ½·g·t² + tumble, centroid pivots, grass rides on pieces | `yard.py build_pieces()`, `anim.falling_pieces()` | 🔧 |
| Rocks / debris with collisions | Blender rigid body world: active pieces, passive ground, friction 0.6-0.8, bounciness 0.05-0.2 (rock/soil), bake to keyframes before render | 🗓 `anim.rigid_drop()` | 🗓 |
| Fire (mine / coal) | procedural animated volume: rising 4D noise, blackbody 1200-1350 K, smoke above, plus flicker point lights (fire is the light source) | `lib.volume(kind='fire')`, `anim.fire()`, `lib.flicker_light()` | ✅ |
| Campfire / trash fire | hotter (1500 K), faster, taller flames | `anim.campfire()` | 🔧 |
| Smoke plume, ground vent, dust puff | procedural volumes, density keyed with `anim.fade_volume()` | `anim.smoke_plume / ground_vent / dust_puff` | ✅ |
| Burning coal surface | glowing thin cracks + sparse hot patches; `spread` node keys the fire extent | `materials.coal(burning=True)` | ✅ |
| Grass / trees in wind | 🗓 noise rotation on instance empties (grass), shape-key sway on trees; amplitude from wind strength | 🗓 | 🗓 |
| Water / rain | water material ✅; rain particles + splash 🗓; Mantaflow liquid only for hero shots | 🗓 | 🗓 |
| Vehicles | wheels: `rotation_mode='XYZ'` before keying (QUATERNION bug!), angle = distance / radius; body pitch on braking | NW Angle `scene.py` | ✅ |
| Objects vanishing (town removed) | scale down one by one | `anim.vanish()` | 🔧 |
| Cloth | see MASTER_CHARACTER_ANIMATION_GUIDE §6 | | 🗓 |

Simulation caches (rigid body, cloth, Mantaflow) are baked before the final render and stored under `reels/<name>/work/cache/` (not in git; re-bakeable from the script).

## 3. Physics checks (before approving a shot)
- Collision: no penetration, no floating objects (check the lowest vertex against the ground).
- Weight and timing: falling distance d = ½·g·t² (1 m takes 0.45 s, 2 m takes 0.64 s).
- Friction and momentum are plausible; nothing stops dead without a reason.
- Simulations are stable (no jitter).

## 4. Materials (`docstudio/materials.py`, `MATERIALS/materials_library.blend`)
- Each surface type has its own material: soil, rock strata, grey rock, shale, coal, burning coal, lawn, dry lawn, burned ground, wet mud,
  gravel, asphalt, timber, charred timber, bark, painted siding (white/blue), roof, trim paint, window glass, rusty metal, metal plate, steel pipe, rail iron, water, fissure glow.
- Skin comes from MakeHuman SSS skins.
- Rules: real-world texture scale (metres); albedo ≤ 0.9; roughness from maps; normal maps on; no plastic gloss.
- Painted surfaces use `paint=` (flat paint colour + 25 % texture variation), not a tinted wood texture.
- New surfaces: add a function to `materials.py`, rebuild with `make_library.py`, verify with `verify_library.py`.
