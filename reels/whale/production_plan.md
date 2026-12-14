# Production plan — "The Exploding Whale" (Florence, Oregon, 1970)

Hook style (new, HOOK LOG): **Impossible culprit** — destruction on screen in frame 1 + absurd cause in line 1
("This man's brand-new car just got crushed... by a whale."). Ending mirrors line 1 ("a whale of a deal").
VO: Kokoro am_michael, 55.2 s (vo/vo.mp3, words in vo/vo.mp3.words.json). Video in US English.

## Design sheet (bright + colourful, no dark shots)
- Time: sunny November afternoon (real blast 3:45 pm). HDRI kloofendal_48d_partly_cloudy_puresky (blue sky, white clouds), sun 35° high.
- Beach: golden sand (procedural sand: warm 0.78/0.66/0.45, ripples bump), low grass dunes, blue-green surf line, distant headland.
- Parking lot: light gravel on the dune top, wooden fence posts, sea in the background.
- Hero car: 1970 sedan, turquoise paint, white roof, chrome bumpers, whitewall tyres (procedural, original).
- Other cars: mustard, red, cream station wagon.
- Highway-division truck: orange dump truck with a white door panel "HIGHWAY DIV." (invented generic marking).
- Whale: procedural sperm whale, 13.7 m (45 ft): square head, wrinkled grey-brown skin (lighter belly), fluke, lying on its side.
- Blubber chunks: grey skin outside, cream-pink inside (no blood, no gore).
- Crowd: 1970s colours — orange, mustard, teal, red jackets, bell-bottom jeans; a veteran in an olive field jacket; workers in hard hats.
- Dynamite crates: wooden crates with red "EXPLOSIVES" stencil; plunger detonator box.

## Shot list (t in s; 3D = Blender, gfx = PIL)
| # | t | VO | Shot | What happens |
|---|---|---|---|---|
| 1 | 0.0-3.5 | L1 car crushed by a whale | 3D `crush` 30 fps | Frame 0: blubber chunk already in frame falling; slams the turquoise car roof at f8 (0.27 s): roof crumples, windows burst (glass shards), car squats on its springs, chunks + sand rain, camera shake. 2.6 s: tilt up to smoke column over the dunes. |
| 2 | 3.5-7.8 | L2 no ocean, no storm, parking lot, bad plan | 3D `lot` 15 fps | Wide of the lot: the crushed car, the owner walks up, puts both hands on his head; smaller chunks on other cars. "BAD PLAN" re-hook: rewind graphic "3 DAYS EARLIER" at 7.0. |
| 3 | 7.8-10.9 | L3 Florence, Oregon. Nov 1970 | gfx map | Sentinel-2 map US -> Oregon coast, Florence pin, "NOV 1970" date card. |
| 4 | 10.9-16.2 | L4 dead sperm whale, 45 ft, 8 t, stank | 3D `beach` 15 fps | Crane-down onto the whale on the beach; onlookers holding noses; counters "45 FT" / "8 TONS"; green stink wiggles. |
| 5 | 16.2-19.5 | L5 highway department | 3D `truck` 15 fps | Orange highway truck rolls onto the sand (wheels turn), stops, workers in hard hats hop down. Label "OREGON HIGHWAY DIVISION". |
| 6 | 19.5-24.4 | L6 You'd think bury it. Nope. Boulder. Dynamite | gfx | "YOU'D THINK / BURY IT" card, red cross + "NOPE." ; whale icon -> boulder icon; dynamite bundle pops "DYNAMITE". |
| 7 | 24.4-27.2 | L7 20 cases, half a ton | 3D `crates` 15 fps | Workers stack red crates against the whale; stakes counter 0 -> 20 CASES, "1,000 LB". |
| 8 | 27.2-32.9 | L8 veteran warned them | 3D `warn` 15 fps | Veteran (olive jacket) steps out of the crowd, points at the crates, shakes his head. Card "20 STICKS ✓  vs  20 CASES ✗". |
| 9 | 32.9-34.5 | L9 They lit it anyway | 3D `plunger` 30 fps | Close-up: worker's hands push the plunger handle down (measured palm contact). Silence before the bang. |
| 10 | 34.5-38.6 | L10 blast, sky, came down | 3D `blast` 15 fps | Wide from the dunes: the whale bursts into a sand + smoke column, chunks fly up and arc out; crowd flinches. |
| 11 | 38.6-42.0 | L11 crowd, cars, 800 ft | 3D `rain` 15 fps | Parking lot: chunks rain down, people run; "UP TO 800 FT" label. |
| 12 | 42.0-47.0 | L12 most of whale still there, gulls flew away | 3D `after` 15 fps | Smoking crater, most of the whale still there; gulls lift off and fly away. |
| 13 | 47.0-55.2 | L13 car owner, explosives expert, "a whale of a deal" | 3D `lot` end + gfx | Slow push-in on the crushed car; vintage dealer ad (original art) "GET A WHALE OF A DEAL!" drops in; ends on the ad + car. |

## Animation timeline (key events)
- crush: chunk z(t) from 9 m with ½gt² to the roof at f8; roof deform keyed (shape key), glass shards ballistic f8-40, car body squat -6 cm f8-14, rebound; 30 small chunks rain f12-80.
- beach/truck/crates/warn/blast/after share one beach set (comp/beach.py). Blast: chunks ballistic (v0 18-30 m/s), sand column volume, smoke plume.
- people: MPFB, locomotion Mover (walk/run), posekit for holds; measured hands on plunger and on head.

## Camera
- crush: lens 24, low (0.9 m) 3/4 front of the car, 4.5 m away; shake on impact (amp 4 cm, decay 0.4 s); tilt up 2.6-3.5 s.
- lot: lens 30, 1.6 m height, slow push.  beach: lens 28 crane 6 m -> 2.5 m.  truck: lens 35 side tracking.
- crates: lens 35, 1.5 m.  warn: lens 50 over-shoulder of the crowd.  plunger: lens 60 macro, DOF.
- blast: lens 35 from the dunes 120 m away (crowd in the foreground).  rain: lens 24 in the lot.  after: lens 30 low over the sand.

## Lighting
Sun 4.5 (35° elevation, warm 5600 K), sky HDRI 1.0, AgX Medium High Contrast. Per-shot luma check: mean >= 0.38, < 8 % pixels < 0.06.

## SFX / music cue sheet
- 0.27 crush: metal crunch + glass burst + thud; 0.4-2.5 small splats; car alarm NOT used (1970).  2.6 distant rumble.
- 7.0 tape-rewind whoosh. 7.8 map whoosh, pin pop. 10.9 surf + gulls bed (beach shots). 13.0/14.6 counter ticks.
- 16.2 truck engine + gravel crunch, brake squeak. 21.0 NOPE buzzer. 23.3 fuse fizz sting.
- 24.5-27 crate thumps (each stack). 29.3 crowd murmur. 32.9 plunger ratchet + 0.6 s silence.
- 34.6 BOOM (low sub + crack), 35-38 whoosh up, 37.8 rain of splats, crowd screams (synth vocal-free noise bursts), car dent thumps 39.5.
- 42 gulls flapping away, seagulls cries fading. 47 soft music returns; 53.9 "whale of a deal" sting (cash register ding).
- Music: original synth, light retro-funk 1970 feel, -22 dB under the voice, ducked; full stop at 32.9-34.6.
Loudness -14..-16 LUFS, TP <= -1 dBTP.
