# Kentucky Bend reel (#11) – status
> Language: reply to the user in US English only (no Hindi). Video is US English.

Script: user's edited script -> final English (script.md) (hook "What if... to get home, in your own state, you first had to drive into another one?").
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

## Full video (95.5 s VO, 2304 frames)
7. `python3 comp/vo.py` -> vo/vo.mp3 (Kokoro am_michael, speed 1.15) ; transcribe -> vo/vo.mp3.words.json
8. `python3 comp/merc.py` (LUS z5, LKY z8) + LR z12 ; `python3 comp/geodata.py` -> work/geo2.json (states, river, route, crossings)
9. `blender -b work/hook.blend --python comp/ending.py` -> work/end.blend (golden-hour drive home past KENTUCKY sign, 72 fr);
   render `-o //fe/f_#### -s 1 -e 72 -a -- 50 24`
10. `python3 comp/sound_full.py` -> audio/full.wav ; `python3 comp/edit.py OUT.mp4 [f0 f1]` (stills: `stills T...` seconds)
    Segments: work/seg/A (1-128) B (129-1990) C (1991-2117) D (2118-2304) -> concat + audio -> out/KentuckyBend.mp4

## Status
- 2026-12-10: DONE. out/KentuckyBend.mp4 (96.0 s, 1080x1920, H.264 Main 4.1, 37.7 MB, -14.7 LUFS) delivered. Changes: edit comp/edit.py, re-render only the affected segment, then bash comp/assemble.sh.
