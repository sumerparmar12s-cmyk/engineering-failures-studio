# Kentucky Bend reel (#11) – status
> Language: reply to the user in US English only (no Hindi). Video is US English.
> Language: reply to the user in US English only (no Hindi). Video is US English.

Script: user's edited Hindi script -> English (hook "What if... to get home, in your own state, you first had to drive into another one?").
Full shot plan: see chat (KENTUCKY BEND – पूरा VIDEO PLAN).

## Pipeline (all in reels/kybend)
1. `python3 comp/prep.py` – USGS z16 aerial (3 km, 1 m/px) around the line point -> work/aerial.jpg; route -> work/geo.json
2. `python3 comp/fitroad.py` – snap TIGER route to the aerial -> work/route.json ; `python3 comp/trees.py` -> work/trees.json
3. `blender -b --python comp/build_truck.py -- material Matte__FF808` -> work/truck.blend (CC-BY Tundra, badges removed, wheels split)
4. `blender -b --python comp/scene.py` -> work/hook.blend (4 shots, 104 frames @24). Render:
   `blender -b work/hook.blend --python comp/rset.py -o //fr/f_#### -s 1 -e 104 -a -- 50 24`  (~27 s/frame)
5. `python3 comp/maplayers.py` -> work/L1.jpg (z13, 11 m/px) / L2 ; `python3 comp/sound.py` -> audio/mix.wav
6. `python3 comp/sample.py out/KentuckyBend_sample.mp4`

State line = Census TIGER boundary, crosses the road at scene (0,0). Image seam in the USGS aerial is ~38 m north of it.

## Status
- 2026-12-10: 5.5 s sample being rendered / sent for approval. Full build only after the user's OK.
