# Spotlight - production plan
Vertical reel, 1080x1920, 24 fps, 1382 frames (57.6 s). Story: a guy drops his tray in a café, feels everyone staring,
but each person is lost in their own worries (the Spotlight Effect). Narration: script.md (US English VO, vo/vo.mp3).

## 1. Script lines with times
| Time (s) | Line |
|---|---|
| 0.0-4.9 | Ever mess up in front of everybody and think, "Great... now they're all gonna laugh at me"? (cold open: slow-mo slip + stare flash-forward) |
| 4.9-11.0 | Picture this. You're walking through a packed café, carrying a tray... Your foot slips... everything's on the floor. |
| 14.4-18.7 | And now it feels like every single person in that café is staring right at you. |
| 18.7-19.8 | But here's the truth. |
| 19.8-23.9 | That girl who saw you fall? She's probably thinking about her job interview. |
| 23.9-26.7 | The guy across the room is stressing about his car payment. |
| 26.7-31.0 | And that kid over there? He's way too busy checking if his hair looks okay. |
| 31.0-37.5 | Sure, a few people might've glanced your way. For like two seconds. Then everybody's right back to their own lives. |
| 37.5-45.1 | Psychologists call this the Spotlight Effect. We feel like all eyes are on us... |
| 45.1-50.2 | So next time you mess up... Get up, smile, and keep going. |
| 50.2-57.6 | Because honestly? Everyone's so caught up in their own story... |

## 2. Design sheet
| Item | Look / materials | Notes |
|---|---|---|
| Lead (man, ~30) | MPFB2 male, grey casual blazer, striped shirt, jeans, brown shoes | carries tray at 1.02 m; mocap walk (CMU 07_01) at 0.6 speed |
| Girl (interview) | female, striped blouse, olive skirt, laptop | hand to head at "interview" |
| Guy (car payment) | male, blue shirt, grey trousers, phone in palm | rubs eyes |
| Kid (hair) | boy, red fisherman sweater, cargo pants (no logos) | checks hair in phone camera |
| Extras p1a/p1b, single, p2a/p2b, barista | casual and formal clothes | seated with exact-skinning seat check |
| Café | brick wall, oak beams, plank floor, round wooden tables, leather dining chairs, counter with espresso machine, cakes, shelves, plants | Poly Haven assets (CC0) |
| Props | tray, mug, plate, croissant, coffee puddle, shards | crash is keyframed physics-style arcs |

## 3. Animation timeline (seconds, from comp/anim.py S)
walk 4.9 -> slip 9.95 -> butt on floor 10.62 -> tray crash 10.95 -> stare 14.5 -> truth 18.7 -> thought bubbles 21.5 / 24.0 / 28.2
-> glance ticks 33.3 -> spotlight 37.5-39.8 -> get up 45.6 -> stand 47.6 -> smile 48.6 -> walk back 50.2 -> new cup 55.0.
Guards: floor guard on the lead (rendered vertices only), seat check per sitter (exact linear-blend skinning, rendered vertices only),
cup patch for the end shot (comp/patch_cup.py: hand flat on the counter beside the cup).

## 4. Camera sheet (comp/shots.py)
c00 cold open low push-in 32 mm · c01 stare 30 mm · c02 wide high 24 mm · c03 tracking 34 mm · c04 feet 40 mm · c05 fall 28 mm ·
c06 crash floor-level 30 mm · c07 mess high 26 mm · c08 staring 24 mm · c09 nervous close 55 mm · c10 truth crane-up 24 mm ·
c11/c12 girl 42/50 mm · c13 guy 42 mm · c14/c15 kid 32/45 mm · c16 glance 58 mm · c17 girl back 42 mm · c18 room pan 28 mm ·
c19 spotlight top 22 mm · c20 crane 22 mm · c21 get up 32 mm · c22 smile 60 mm · c23 follow walk 30 mm · c24 counter 30 mm.
All moves eased, subtle handheld noise (5 mm), DOF on the subject.

## 5. Lighting and colour
Warm daylight through the street windows + warm pendant lamps; neutral grade. Stare / spotlight beats: theatre spotlight cone
with volumetric beam on the lead, room light dimmed. Cycles, 16 spp + OIDN, rendered at 540x960, upscaled with lanczos + light unsharp.

## 6. SFX and music cue sheet (comp/sound.py)
| Time | Cue | Source |
|---|---|---|
| 0.35 | slowed squeak, whooshes, clunk at 3.22 | synthesised |
| 4.9-9.95, 50.2-55 | footsteps from baked foot contacts (work/feet.json) | synthesised heel + sole |
| 9.95 / 10.62 / 10.95 | slip squeak / butt thud / tray clang + ceramic break + coffee splash + shards | synthesised |
| 11.3-18.7 | room goes quiet (ambience ducked 90 %) | |
| 14.5, 37.5 | spotlight clunk | synthesised |
| 21.5, 24.0, 28.2 | thought-bubble pops | synthesised |
| 33.3-34.3 | three clock ticks ("two seconds") | synthesised |
| 41.0 | barista grinder | radio aporee (public domain) |
| 48.0-55.0 | dusting off jeans, cup slide + clink | synthesised |
| whole | café ambience bed | radio aporee field recordings (public domain) |
Mix: VO on top, bed side-chain ducked; final -14.0 LUFS, -2.2 dBTP (work/audio14.wav).
