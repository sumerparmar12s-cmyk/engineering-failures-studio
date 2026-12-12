# Production plan — "Crash at Crush" (Texas, 1896)

Hook (HOOK LOG): **planned-disaster reveal** — destruction in frame 1 (two engines smash head-on, boilers burst, iron flies at
the lens) + "Nobody crashed these trains by mistake. They sold tickets." Ending mirrors line 1 ("A disaster... that sold tickets"
+ the ticket stamped SOLD OUT). Whale-standard opening (STYLE_LIBRARY.md, Dec 12 rule).
VO: Kokoro am_michael, 62.0 s (vo/vo.mp3, words in vo/vo.mp3.words.json). Video in US English.

## Design sheet (bright + colourful)
- Sunny September afternoon, blue sky with white clouds (kloofendal HDRI), sun 48° high.
- Bowl-shaped prairie valley: green-gold grass, live-oak-like trees on the hills, telegraph poles along the track.
- Engines: 4-4-0 "American" type (original procedural model). No. 999 green with red trim, No. 1001 red with green trim (Smithsonian),
  brass domes/bell, balloon stack, box headlamp with the number, cowcatcher in trim colour, red/green spoked drivers, wooden cab, tender with logs.
- Boxcars: wooden, ochre / oxide red / cream / blue, "KATY" lettering.
- Town: red-white big top, blue tent, two brick wells, lemonade + cigar stands with striped awnings, wooden JAIL, depot sign "CRUSH".
- People (1896 Sunday best): men in suits with straw boaters, women in floor-length skirts and wide summer hats, engineers in blue
  overalls and caps; William Crush in a dark suit and white boater.
- Debris: torn iron plates, bolts, planks, half a driving wheel. No blood, no injuries shown.

## Shot list (t in s)
| # | t | VO | Shot | What happens |
|---|---|---|---|---|
| 1 | 0.0-3.8 | L1 | 3D `smash` 30 fps | Frame 0: both engines already racing in; impact f8 (0.27 s): fronts crumple and rear up nose to nose, both boilers burst (steam + soot cloud, flash), stack/domes/bell/lamp/cab roof fly, iron + planks + bolts fly at the lens, camera shake. 2.46: excursion ticket slams in ("They sold tickets"). |
| 2 | 3.8-8.68 | L2 | 3D `crowd` | Hillside crowd cheering (rigged front row + 520 instanced). Counter 0 -> 40,000. 7.95 rewind -> "THAT MORNING". |
| 3 | 8.68-11.0 | L3 | map | Sentinel-2: USA -> Texas outline -> pin "CRUSH, TEXAS" near Waco; "SEPT. 15, 1896". |
| 4 | 11.0-14.44 | L4a | 3D `crushman` | Crush beside No. 999 presents it with an open hand; labels "WILLIAM G. CRUSH / KATY RAILROAD PASSENGER AGENT". |
| 5 | 14.44-19.22 | L4b | 3D `plan` | The two engines nose to nose for the photos; crane up. Labels No. 999 / No. 1001, arrows "head-on". |
| 6 | 19.22-26.26 | L5 | 3D `town` | Crane down + dolly past wells (21.7), lemonade stands (22.2), jail (23.6), the CRUSH sign (24.8); "POP. 40,000 FOR ONE DAY". |
| 7 | 26.26-29.5 | L6a | card | "YOU'D THINK SOMEBODY CHECKED THE BOILERS" + red cross + "NOPE." over the blurred warn frame. |
| 8 | 29.5-32.62 | L6b | 3D `warn` | Old engineer points at 1001's boiler and shakes his head; Crush flicks a hand and turns away (31.3). "WARNING IGNORED". |
| 9 | 32.62-35.0 | L7a | 3D `wave` | "5:00 P.M." Crush on the speakers' stand lifts his boater and waves it overhead; crowd behind. |
| 10 | 35.0-37.6 | L7b | 3D `jump` | 999 starts to roll with cylinder steam; the engineer jumps off the step and lands crouched on the grass. |
| 11 | 37.6-41.34 | L8 | 3D `charge` | Tracking beside 999 at speed (motion blur, smoke trail), 1001 ahead; counter 0 -> 45 MPH. |
| 12 | 41.34-43.18 | L9 | 3D `boom` 30 fps | From the hillside over the crowd: impact f10, boilers burst, steam column, debris arcs. White flash. |
| 13 | 43.18-48.38 | L10 | 3D `rain` | Iron/wood land among the crowd, people duck and run; half a driving wheel slams down near the lens at 47.3; icons stamp -> half wheel. |
| 14 | 48.38-52.72 | L11 | 3D `photo` | Respectful: the photographer at his tripod camera; a flying bolt knocks the camera head off (50.5); he turns away, palm over his eye. "2 KILLED · 6+ HURT". |
| 15 | 52.72-62.0 | L12-13 | 3D `end` + gfx | The wreck reared up, steam drifting; Crush, hat in hands, looks at it. FIRED telegram (53.4), HIRED telegram (54.9), newspapers (57.3), ticket + SOLD OUT stamp (60.8). |

## Animation timeline (key events)
- Collision model (comp/crash.py pose_train): approach at 20 m/s; after impact the front telescopes 2 m (exp, 70 ms), body pitches up 0.36 rad and lifts
  0.35 m over 0.45 s, smokebox crushes to 45 %, tender rides 1.1 m into the cab, first boxcar climbs 1.6 m, next cars close up and yaw.
  Boiler burst 0.1 s after impact: torn shell swapped in, loose parts ballistic (12-24 m/s up), landing on the terrain.
- Debris: 60-150 pieces ballistic from both burst points (some aimed at the lens in `smash`), terrain-aware landing.
- People: MPFB rigs + Poser IK; walkers with the CMU gait Mover; instanced static crowd (posed once, baked).

## Camera
smash lens 24, 1.35 m high, 11 m from the impact, shake; crowd lens 28 low on the hill; crushman lens 30; plan lens 26 crane up;
town lens 26 crane + dolly; warn lens 32; wave lens 30 low angle; jump lens 28; charge lens 26 tracking at train speed;
boom lens 38 from the hilltop 58 m away; rain lens 24 in the crowd; photo lens 40; end lens 30 slow push.

## Lighting
Sun 4.3 (48°, warm), HDRI 1.0, AgX Medium High Contrast; explosion flash point light (8e3 W). Luma check per shot (mean >= 0.38, < 8 % < 0.06).

## SFX / music cue sheet (comp/sound.py)
- 0.0 rumble + two whistles; 0.27 derail crash + crunch + metal tear + sub; 0.37 boiler explosion + boom + steam geyser; 0.8-2.6 iron clanks + thuds; 2.46 ticket whoosh/paper/stamp.
- 3.8 crowd cheer, counter ticks, ding 4.9; 7.2 braam; 7.95 rewind. 8.7 map whoosh, 9.14 stamp, 9.75 pin pop.
- 11-19 wind, idle steam hiss, bells 15.7; arrows whoosh 17.1. Town: fair cheer, well splash 21.7, glass clinks 22.3, jail creak 23.6, stamp 25.0.
- 28.98 buzzer + stamp (NOPE). 31.3 heartbeat + stamp. 32.6 clock + bell; 33.7 cheer swell.
- 35.2 throttle hiss, whistle, chuffs 2 -> 5 /s, landing thud 37.05. 37.6 rumble, fast chuffs, whistles 38.0/39.5, counter ticks, riser 40.2.
- 41.67 derail crash + sub; 41.77 explosion + boom + pressure rumble + steam; screams. 43.2-48 iron clanks/thuds, screams, 47.31 half-wheel crunch.
- 50.25 bolt whizz, 50.51 snap + clank + lens glass; drone under the photographer shot.
- 53.4 FIRED stamp + buzzer; 54.9 HIRED stamp + ding; 57.3/57.75/58.2 newspapers; 60.85 SOLD OUT stamp + cash register.
- Music: original ragtime-style piano (oom-pah + syncopated melody, 108 BPM), -21 dB under the voice, ducked; minor during the warning;
  drops to a drone 37.6, silent for the crash + rain + photographer, returns 52.7, final chord 61.25.
Loudness -14 LUFS, TP <= -1.5 dBTP.
