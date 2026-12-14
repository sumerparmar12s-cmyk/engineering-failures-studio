# Centralia reel: QC report (per shot)

Standard: `3D_DOCUMENTARY_STUDIO/DOCUMENTATION/MASTER_QUALITY_CONTROL_GUIDE.md`.
Each shot gets test frames (start/middle/end) before the full render, then a 0.75 s contact sheet of the finished edit.

| Shot | Time (s) | Test frames | Status | Issues found and fixed |
|---|---|---|---|---|
| fall | 0.00-3.10 | 10, 24, 40, 47, 60, 90 + full sheet | OK | Scanned root stood up like a slab: replaced with a bezier root. Logo shirt: swapped to plain tee. Pale lawn: green sparse_grass. Dark dust disc: lighter, thinner. Plank-shaped light: hidden from camera. Green specks over the hole: each grass model is a ROW of 12 clumps, so the hole check now tests every clump. Grass on fallen pieces: hidden once they drop out of sight. |
| hang | 3.10-5.70 | 40 | OK | Grass blobs in front of lens: no pieces built, wider hole clearance. Pale ring on the rim: the cut wall is now soil, not lawn. |
| pull | 5.70-8.80 | 10, 22, 40, 55, 90 + full sheet | OK | Cousin's arms went into the ground: moved to the rim, boy climbs the root first. Boy blown out white near the hole light: light off for this shot. Boy rose too high at the end: hands stop just above the rim. |
| dive | 8.80-13.76 | 0, 100, 146 + full sheet | OK | Captions sat on the burning seam: moved to y 1505 (plain rock). Coal glowed like lava: thin cracks, lower emission. Brick-like rock: cliff_side and rock_face_03. Cartoon fissures: dark cracks glowing only near the seam. |
| map | 13.76-16.18 | stills | OK | 'SINCE 1962' sat on the PA border and the PA label showed before PA was on screen: outline + label only while PA fills the frame (14.38-14.74, label inside the state), date card from 14.75. Black bands and blurry end: wider mosaics, finest tile layer, end width 7 km. Overlapping labels: PA pill moved down and faded earlier. |
| xcard | 16.18-18.26 | stills | OK | Red X crossing the words is deliberate. |
| pit | 18.26-21.04 | 0, 40, 83 + full sheet | OK | Fire was orange fog: new flame mode (tall, stretched, soft-edged flames). Row of trash cans: real heap of boxes, bags, crates, tyres. White boxes: sooted. White mound: replaced sphere with a height-mapped patch. Brick-like wall: rock_face_03. |
| wide | 21.04-28.20 | 0, 80, 165, 215 + full sheet | OK | Vent smoke had box edges: soft edge, shot re-rendered. Counter text would cover the houses: moved to the empty top (y 205/305); captions at y 900 over plain rock. |
| after | 28.20-37.00 | 0, 233 + full sheet | OK | Camera buried in tall grass: eye level. Smoke columns had box edges: soft edges and stretched wisps. Steps too far: lone front steps with a bent handrail are the centre of the shot. Filled-in hole (years later). |

## Global checks (final file out/Centralia.mp4, Dec 11)
- [x] 0.75 s contact sheet from the final MP4: no text over text, the subject or map lines
- [x] no logos or brand text (plain shirts; cardboard box print is tiny handling text, unreadable)
- [x] every moving part checked on 3+ frames, then on full-shot sheets
- [x] map: no tile seams or black bands
- [x] loudness -14.1 LUFS integrated, peak -1.5 dBFS; music under the voice
- [x] H.264 Main 4.1, 1080x1920, 30 fps, 37.0 s, 29.5 MB, AAC 160k

## Honest limits
- 3D shots rendered at 40 % size (CPU only) and upscaled: softer than native 1080p. Slow shots (hang, wide, after) at 15 fps with blended in-betweens.
- Faces are CG at mid distance; fingers and cloth are simplified.
