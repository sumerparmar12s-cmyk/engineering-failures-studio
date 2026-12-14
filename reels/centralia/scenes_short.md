# Centralia (~45 s) — scene plan for review

## Look & rules
- Vertical 1080x1920, 24 fps. Photoreal 3D (Blender Cycles) + tilted satellite map (Sentinel-2 cloudless, CC-BY).
- Captions: yellow pills, black bold text, 2-3 words, inside y 890-1420; never on top of each other, the 3D subject, or map lines.
- Voice: Kokoro am_michael (US male). No music. Real + synthesized SFX. No follow/like asks, no logos, no real faces.
- The boy is a generic 3D character (no real likeness, no name). All 3D is illustration.

## Scenes
| # | Time | Type | What we see (camera + motion) | On-screen text | SFX | Voiceover |
|---|---|---|---|---|---|---|
| 1 | 0.0-1.0 | 3D | Low ground-level camera behind a boy's sneakers walking on an autumn backyard lawn; wooden house, bare trees, light steam drifting from the grass. | — | footsteps on grass, distant birds | This boy stepped into his grandma's backyard... |
| 2 | 1.0-3.0 | 3D | The lawn cracks in a circle under his feet, sod drops away, he falls to his chest, a thick column of smoke/steam bursts up past the camera. Camera shakes. | GROUND COLLAPSES | crack, heavy thump, hiss | ...and the ground swallowed him. |
| 3 | 3.0-6.0 | 3D | Close-up: his hands grip a thick tree root at the edge, dirt pours into black darkness below; camera drops down the shaft, depth counter 0 -> 150 FT. | 150 FEET | dirt trickle, deep whoosh, heartbeat | The hole was a hundred and fifty feet deep. |
| 4 | 6.0-9.0 | 3D | A second pair of hands grabs his wrist and hauls him onto the grass; smoke keeps pouring out of the hole. | PULLED OUT | effort whoosh, thud on grass | He held on to a tree root until his cousin pulled him out. |
| 5 | 9.0-12.0 | 3D | Camera tilts down through a soil cutaway under the hole: layers of rock, then glowing orange coal, flames crawling in a tunnel. | THE REAL DANGER | low rumble, fire crackle | But the hole wasn't the real danger. Smoke was pouring out of it. |
| 6 | 12.0-17.0 | Map | Fast zoom USA -> Pennsylvania -> Centralia (pin pops). Map tilts; X-ray view shows the town's street grid with coal tunnels underneath turning orange one by one; big "1962". | CENTRALIA, PA / SINCE 1962 | whoosh, pop, fire spreading | Under this town, Centralia, Pennsylvania, the coal tunnels have been on fire since 1962. |
| 7 | 17.0-21.0 | Card -> 3D | "MINE ACCIDENT?" card with a pickaxe gets a red X stamp; quick 3D insert: trash burning in an old pit, flames slipping into a dark coal seam. | MINE ACCIDENT? / BURNING TRASH | stamp, fire whoomp | You'd think a mine accident started it. No. Most accounts say it was burning trash. |
| 8 | 21.0-25.0 | 3D | Night, old gas station; a thermometer lowered into the underground tank; dial gauge needle swings into the red to 172°F. | 172°F | metal clink, needle whine, alarm ding | It got so hot, one gas station's fuel tank hit a hundred and seventy-two degrees. |
| 9 | 25.0-28.0 | Map | Two pills appear and get crossed out: DIG, FLOOD; the orange fire line slides past each attempt. | THEY TRIED | dig, splash, buzzer x2 | They tried digging. Flooding. Nothing worked. |
| 10 | 28.0-33.0 | Graphic | A balance scale: "FIGHT THE FIRE" vs "MOVE THE TOWN"; it tips hard toward MOVE THE TOWN. | MOVE THE TOWN | coins, heavy thunk | So the government made a wild choice. Instead of fighting the fire... they moved the town. |
| 11 | 33.0-37.0 | Map | Houses on the map vanish one by one; population counter rolls 1,000 -> 5. | 1,000 -> 5 | soft pop per house | A thousand people lived here. Today, about five. |
| 12 | 37.0-41.0 | 3D | Empty cracked two-lane road, golden hour, smoke rising from the cracks, slow dolly forward. | STILL BURNING | wind, low crackle | And the fire? Still burning. |
| 13 | 41.0-45.0 | 3D | The same backyard from scene 1, now empty and overgrown, steam rising from the ground; slow push-in, fade to black. | — | wind, one last hiss | The boy got out of that hole. The town never did. |

## How it is made
- 3D: Blender 4.2 Cycles; Poly Haven CC0 trees/grass/rock textures and HDRI skies; generic rigged boy (MakeHuman/MPFB, CC0 output);
  ground collapse = fractured lawn mesh + rigid-body drop; smoke = Mantaflow volume; fire glow = emission + volume.
- Map: our own tilted satellite map engine (Sentinel-2 cloudless tiles), US Census TIGER outlines, animated overlays drawn in Python.
- Every moving part is test-rendered (3 frames) before the full render; the full edit is checked every 0.75 s for overlaps.

## Not in the video
- No real photos of the boy, no name, no real faces; no news footage; no music; no brand logos; no copying of any other channel's look or lines.
