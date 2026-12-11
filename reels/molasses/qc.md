# QC — Great Molasses Flood reel (per-shot reports)
Checks per shot: animation reads (running / rupture / destruction), hand contact (numeric, skin gap within +4 mm / -6 mm, 0 deep verts),
artifacts, text overlap, VO match, SFX sync. Renders: 40 % / 12 spp Cycles, upscaled to 1080x1920.

| Shot | Video time | Animation check | Contact QA (measured) | Result |
|---|---|---|---|---|
| front (cold open) | 0-1.45, 4.0-5.65 | wave front rolls over parcel + cap toward lens | no contact | PASS (sample) |
| street | 1.45-4.0 | 3 people run, foot drift <= 2 cm, wave approaches | feet: drift <= 2 cm | PASS (sample) |
| map | 5.65-9.2 | zoom US -> MA -> Boston, pin + date card | - | PASS (sample) |
| tank | 9.2-12.6 | groan, rivets pop bottom-up f28-44, 4 plates curl open f46, wave out at 8 m/s | - | PASS: rupture reads clearly, no gaps/holes in tank |
| speed | 14.95-17.15 | camera tracks the front at ~35 mph; posts, cobbles and facades streak past (motion blur) | - | PASS; limit: wave top reads as a smooth blob (procedural, not a fluid sim) |
| crush | 17.15-18.3 | house racks downstream from f31, folds f47, 10 boards thrown | - | FIXED then PASS: dark seam lines (coplanar floor/corner faces) removed in street.py and re-rendered; dark el-deck corner hidden by a 1.14x punch-in (edit.py ZOOM) |
| el | 18.3-20.0 | columns buckle, girders sag ~3.8 m and bow; wave engulfs; barrels roll | - | PASS: bend clearly visible, no gaps between segments |
| car | 20.0-21.95 | streetcar sits on rails, tips about the far rail from f40, lands on its side, wave covers it | - | PASS: tip reads clearly on "tipped" (20.02) |
| aftermath | 21.95-24.5 | crane down over the flooded street, floating planks, el and buildings | - | PASS; limit: flat pool reads a little like a glossy floor |
| leak | 33.9-36.85 | youth holds a tin can under a slow ribbon from the seam; can fills | right hand on can: min skin dist -5.4 mm, 0 verts deeper than 6 mm | FIXED then PASS: leak was hidden in the figure's shadow, sun moved to the right and re-rendered |
| rescue | 24.5-30.0 | docker kneels on a plank, reaches; trapped man (waist-deep) raises his arm, hands lock at t2.4, slow pull | held-hand skin gap worst 1.2 mm; rescuer left palm on plank +2.7..+3.3 mm; knees 6-7 cm (joint centre) above plank | FIXED then PASS: grazing camera made the pool a bright wall, man stood too high (hips at surface), meniscus tori read as black hoops: camera raised, man sunk 17 cm, hoops removed, QA re-run, re-rendered |
| paint | 36.85-41.0 | painter brushes up-down strokes with a long pole; wet-paint stripe rises and covers the dark leak streaks | R hand on pole max -0.1 / min -2.8 mm; L hand gap <= 11.8 mm / min -2.3 mm; 0 deep verts; brush face 2 mm from wall | FIXED then PASS: paint patch read as a thick board (12 mm offset shadow) and streaks as black slots; patch made flush/wet with ragged top, streaks softened, re-rendered |
| drip | 12.6-14.95 | macro: slow dark ribbon from the seam lip into the tin (sells "molasses is slow" before the NOPE card) | same hand fit as leak (no fingers inside the tin) | FIXED then PASS: faceted tin, floating seam rivets, wood-grain-looking run plane and a too-thin ribbon fixed; re-rendered |
| rescuewide | 30.0-33.9 | rising wide of the same rescue (dark, somber) under the el shadow; counters 21 / ~150 sit above the figures | same rig as rescue (held gap 1.2 mm) | PASS (re-rendered with the rescue fixes); counters above the figures, no overlap |
| stamp | 41.0-45.6 | clerk cups the stamp knob, presses at t1.45-1.95 (thump at 42.45-42.5), lifts it away to the left; red APPROVED / ENGINEER ink on the tank drawing | knob: min -2 mm, 0 verts inside; stamp face gap 0 while pressing; left palm on paper +1.3..+3.4 mm | FIXED then PASS: lifted stamp blocked the seal (now moves away from the lens); overlay seal read pink/glassy, now inked into the paper texture; re-rendered |
| today | 45.6-52.5 | slow push down sunny Commercial St, trees, no wave; "COMMERCIAL ST TODAY" + "LOCAL LORE" pills | - | PASS |

## Whole-video checks (out/final.mp4)
- 0.75 s contact sheet of the final reviewed: no black frames, no stray corners (crush punch-in works), every caption a 2-3 word pill.
- Text overlap: captions at y 1410 (1590 on rescue / leak / paint so they stay off hands and faces); counters and pills sit above subjects; no text on text.
- VO sync: crushed@17.2 on the crush cut, bent@18.3 on the el, tipped@20.02 on the streetcar, glue@26.4 on the rescue, painted@38.2 on the paint stroke, Engineers@43.7 after the stamp at 42.45.
- SFX sync: rivet pops f28-44 of the tank, tear on "split" (10.7), braam on NOPE (14.42), timber crack on the crush, steel groan on the el, crash on the tip, drips in the quiet, thump on the stamp press, summer street at the end.
- Loudness -14.0 LUFS, true peak -1.5 dBTP; music 20-25 dB under the voice and ducked.
- File: 1080x1920, 30 fps, H.264 Main 4.1 + AAC 192 k, 52.5 s, 35.4 MB.

## Honest limits
Procedural wave (not a fluid sim) reads a little blobby in the speed shot; the flat molasses pool looks somewhat like a glossy floor;
no horses or crowds; mid-distance faces; 40 % renders upscaled to 1080x1920; leak captions sit over the figure's legs (whole frame is the figure).
