# School-bed reel — production plan

Format E (over-engineered DIY hack), 22.0 s, 1080x1920, 30 fps. US English VO (Kokoro am_michael 1.15x).
Story (original): kid won't get out of bed for school -> narrator: treadmill under the mattress, backpack tied to the ceiling fan,
toaster on max aimed at his mouth, pointed at the front door, press start -> silent punch -> fan slings the backpack onto him,
toast flies into his mouth, treadmill shoots the mattress out the door, down the porch steps, to the bus stop -> he's still asleep,
chewing -> "Now he's first at the bus stop... even on Saturday." Note on the pole: "SATURDAY - NO SCHOOL!"

## Design sheet
- Bedroom: sky-blue painted plaster, herringbone parquet, window with blinds, wooden bed, linen mattress, orange duvet, blue pillow,
  nightstand + alarm clock + red toaster, desk + lamp, plant, yellow rug, FactSphere space poster, wide door to a bright hallway.
- Kid (MPFB 'skid', ~10 y): blue PJ tee, curled on his right side, snoring jaw, strand hair + scalp tint, chews after the bite.
- Mom (MPFB 'smom'): navy FactSphere tee (chest print), khaki pants, FactSphere mug; deadpan; presses START; waves from the door.
- Treadmill: grey deck, alu rails, scrolling belt, console with LCD and green START button.
- Exterior: pale-blue siding house, red door ajar, 3 steps, lawn, walk, sidewalk, street, neighbour houses, hydrant, mailbox,
  yellow "SCHOOL BUS STOP" sign (faces along the sidewalk), taped note, neighbour (old man, green polo, newspaper) staring.
- FactSphere: mom's tee (s1, s5, s6, s9 doorway), poster (s1, s3, s6), mug.

## Animation timeline (s)
0-2.6 alarm shakes, kid snores | 2.9 treadmill slides in | 4.1 hops under the mattress | 5.75 backpack flies to the fan, 6.35 tied |
7.85 toaster pops in, 8.4 dial to max, 8.9 tilts at his mouth | 10.6 door swings open | 12.2 mom presses START | 12.9 fan spins |
13.55 backpack released, 13.9 lands on him | 14.3 toast pops, 14.55 lands in his mouth | 15.05 belt runs, mattress shoots out |
16.4 exterior: porch, 16.75 steps, 17.9 stops at the bus stop | 18+ he sleeps and chews, neighbour stares, mom waves | 20.4 push to the note.

## Cameras (comp/scene.py shot())
s1 wide 18mm | s2 low treadmill 20mm | s3 up at the fan 18mm | s4 face + toaster 28mm f4 | s5 door 20mm | s5b START close 32mm f2.8 |
s6 wide 18mm | s7 bite close 34mm f2.8 (+ crash zoom in edit) | s8 behind the head toward the door 18mm | s9 exterior wide 20mm f8 |
s10 kid at the stop, sign above 26mm | s11 push to the note 28mm. Shake 0.0025, DOF on target, motion blur 0.4.

## Lighting
Bedroom: sun 6.0 through the window (55°, -75°), window portal, fill 90 + ceiling 70 (no glossy), hallway 120. Exterior: HDRI
kloofendal partly cloudy + sun 4.5 (50°, -35°). AgX.

## SFX / music cue sheet (comp/sound.py)
alarm 0-2.6 | scrape 2.9 + thud 4.45 | whoosh 5.75, knot snap 6.35 | pop 7.85, dial clicks 8.4, creak 8.9 | door creak 10.6 |
START click + beeps 12.2 | silent punch 12.6-12.9 | fan whir 12.9 | whoosh 13.5, thud 13.9 | ding + pop 14.25, crunch 14.55, chewing |
treadmill motor 15.0, whooshes | outside: wind + birds, porch scrape, 3 step thuds 16.8-17.2, skid 17.3-17.9, newspaper 18.3, chewing.
Music: original C-major pluck groove 128 BPM, 2.6-12.15 and 16.4-20.45, -21 dB under the VO (ducked), button on "Saturday" 20.6.
Loudnorm -14 LUFS / TP -1.5.
