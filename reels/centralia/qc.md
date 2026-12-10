# Centralia reel: QC report (per shot)

Standard: `3D_DOCUMENTARY_STUDIO/DOCUMENTATION/MASTER_QUALITY_CONTROL_GUIDE.md`.
Each shot gets test frames (start/middle/end) before the full render, then a 0.75 s contact sheet of the finished edit.

| Shot | Time (s) | Test frames | Status | Issues found and fixed |
|---|---|---|---|---|
| fall | 0.00-3.10 | 10, 24, 40, 47, 60, 90 | re-test | Scanned root stood up like a slab: replaced with a bezier root. Logo shirt: swapped to plain tee. Pale lawn: green sparse_grass. Dark dust disc: lighter, thinner. Plank-shaped light: hidden from camera. Green specks over the hole: each grass model is a ROW of 12 clumps, so the hole check now tests every clump. Grass on fallen pieces: hidden once they drop out of sight. |
| hang | 3.10-5.70 | 40 | OK | Grass blobs in front of lens: no pieces built, wider hole clearance. Pale ring on the rim: the cut wall is now soil, not lawn. |
| pull | 5.70-8.80 | 10, 22, 40, 55, 90 | OK (re-test with new grass) | Cousin's arms went into the ground: moved to the rim, boy climbs the root first. Boy blown out white near the hole light: light off for this shot. Boy rose too high at the end: hands stop just above the rim. |
| dive | 8.80-13.76 | 0, 100, 146 | OK | Coal glowed like lava: thin cracks, lower emission. Brick-like rock: cliff_side and rock_face_03. Cartoon fissures: dark cracks glowing only near the seam. |
| map | 13.76-16.18 | stills | OK | Black bands and blurry end: wider mosaics, finest tile layer, end width 7 km. Overlapping labels: PA pill moved down and faded earlier. |
| xcard | 16.18-18.26 | stills | pending (needs dive frames) | |
| pit | 18.26-21.04 | 0, 40, 83 | re-test | Fire was orange fog: new flame mode (tall, stretched, soft-edged flames). Row of trash cans: real heap of boxes, bags, crates, tyres. White boxes: sooted. White mound: replaced sphere with a height-mapped patch. Brick-like wall: rock_face_03. |
| wide | 21.04-28.20 | 0, 80, 165, 215 | OK | Counter text would cover the houses: moved to the empty top (y 205/305); captions at y 900 over plain rock. |
| after | 28.20-37.00 | 0, 233 | re-test | Camera buried in tall grass: eye level. Smoke columns had box edges: soft edges and stretched wisps. Steps too far: lone front steps with a bent handrail are the centre of the shot. Filled-in hole (years later). |

## Global checks (to do on the finished edit)
- [ ] 0.75 s contact sheet: no text over text, the subject or map lines
- [ ] no logos or brand text in any frame
- [ ] every moving part checked on 3 frames
- [ ] map: no tile seams or black bands
- [ ] loudness -14 LUFS, true peak <= -1 dBTP; music under the voice
- [ ] H.264 Main 4.1, 1080x1920, 30 fps, <= 40 MB
