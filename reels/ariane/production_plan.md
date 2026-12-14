# Production plan: "Killed by one number" (Ariane 5, 1996), 17.5 s short reel

Hook (HOOK LOG): **countdown + tiny culprit**. Frame 1 = the rocket already tearing apart in a blue sky (boosters spinning away
still firing, orange fireball, skin panels flying at the lens) + "Thirty-seven seconds after its engines lit, this rocket blew up.
The killer? One number." Twist ending mirrors it: "that number wasn't even needed after liftoff" + NOT NEEDED stamp, then the
picture cuts straight back into the hook explosion (loop).

## Design sheet (bright + colourful)
- Sunny tropical sky, blue with white cumulus (Poly Haven kloofendal 48d HDRI) + warm sun lamp.
- Rocket: original procedural model with Ariane-5-like proportions: white core 5.4 m, two white boosters with grey/black bands,
  ogive fairing, dark nozzles. No logos, no flags, no agency names on the hardware.
- Explosion: billowing volumetric fireball (noise-warped sphere, glowing orange core -> grey-brown smoke), torn skin panels
  (white outside, bare metal inside), dark chunks; boosters keep firing as they tumble.
- Ground: green rainforest crowns + launch table + 4 lightning masts with red tops; white ground cloud at lift-off.

## Shot list (final timeline, s)
| # | t | VO | Shot | What happens |
|---|---|---|---|---|
| 1 | 0.00-4.85 | L1 | 3D `boom` 30 fps | frame 0 already exploding; parts separate, debris past the lens, shake. 3.86: SIDEWAYS SPEED box glitches "?????" -> ERROR |
| 2 | 4.85-5.35 | L2a | rewind | boom frames reversed fast, RGB split + scan lines, "<< REWIND" |
| 3 | 5.35-6.35 | L2b | 3D `launch` | lift-off, ground cloud; cards JUNE 4, 1996 / FRENCH GUIANA / ARIANE 5 · FIRST FLIGHT |
| 4 | 6.35-10.00 | L3 | 3D `climb` 15 fps | tracking beside the climbing rocket, clouds rush past; box slides in 7.6, counter 0 -> 32,767, 9.55 ERROR + DOESN'T FIT |
| 5 | 10.00-12.90 | L4 | card | blurred climb frame; YOU'D THINK THE BACKUP WOULD SAVE IT; 11.6 red X + NOPE.; 11.95 two chips COMPUTER/BACKUP ERROR + SAME CODE |
| 6 | 12.90-14.50 | L5 | 3D `swerve` 30 fps | wide from the rainforest: rocket with trail pitches over, breakup + fireball at 13.53 |
| 7 | 14.50-16.95 | L6 | `swerve` 0.75x | fireball grows, boosters spin off; box returns, 15.84 NOT NEEDED stamp |
| 8 | 16.95-17.50 | - | `boom` f0-16 | straight back into the hook explosion + white flash = seamless loop |

## Animation
- Breakup (scene.py): parts keyed per frame: separation velocity with exponential air drag + relative wind, quaternion tumble (hemisphere-continuous).
- Debris `burst()`: drag ballistic paths, some aimed at the lens (boom). Fireball `ball()`: scale + 'heat' value keyed (glow -> smoke).
- Swerve: pitch 12 deg -> 82 deg from 0.25 s, breakup at 0.62 s (frame 19), trail curve revealed with the flight (bevel_factor_end).

## Camera / lighting
boom lens 34, 96 m, looking up, impact shake + hand-held; launch lens 30 low from 105 m; climb lens 28 tracking 3/4 from above;
swerve lens 45 from the forest floor. Sun 3.6 + HDRI 1.1, AgX Medium High Contrast. Luma check per shot in qc.md.

## SFX / music cue sheet (comp/sound.py)
0.00 explosion + boom + metal tear + sub, motor roar fading, panel whooshes 0.35-1.8, clanks; 3.9 glitch, 4.12 stamp; 4.8 rewind;
5.35 launch roar + jet roll, 5.5 pop; 6.35 roar + wind; 7.6 whoosh, 7.9-9.5 digit ticks, 9.3 alarm, 9.6 error buzz + glitch;
9.98 whoosh, 11.6 braam, 11.64 stamp, 11.98 buzz; 12.3 riser, 13.53 explosion + boom + sub, rumble; 15.84 stamp + ding;
16.2 riser, 16.95 explosion (loop). Music: original 128 bpm D-minor synth pulse 4.9-12.9 and 14.4-17.5, drone in the gap, ducked ~21 dB under VO.
