# Camel soda reel: production plan (REALISTIC version)
Format D (absurd what-if) in a photoreal look (user rule Dec 12): real camel, real US farm, real props. 18.0 s, 1080x1920, 30 fps.

## Design sheet
- Camel: CC-BY "Camel 1" sculpt (MOHMAX1), 2.3 m, auto-weighted 33-bone rig (spine, hump, 4 neck, head, jaw, ears, tail, legs),
  mouth slit + cavity + tongue, heavy eyelids (shape-key blink), short particle fur (Principled Hair, melanin) with a length map,
  skin shader with rest-position masks (darker muzzle and eye rings).
- World: Poly Haven "Evening Meadow" HDRI (trees + sky), CC0 grass ground texture + 7000 grass/dandelion clumps,
  classic red gambrel barn with white X doors and a weathered **FACTSPHERE FARM · EST. 2024** sign (channel name in the scene, visible in 5 of 6 shots),
  weathered ranch fence.
- Props: giant "Coke" PET bottle (cola volume, crumple, level drop) + striped straw, galvanized trough with rippling water,
  x-ray hump window (water drop pops, yellow fat metaballs grow), hump vending insert (FactSphere door panel, 10 Coke cans, LED $1.50,
  lit buttons), silver coin, rusty CC0 trash can (lid flies, tips over), 10 Coke cans with ballistic flight + bounces.

## Animation timeline (edit time)
| t | shot | action |
|---|---|---|
| 0.0-2.5 | drink | head down at the straw, sucking jaw rhythm, bottle crumples and drains, bubbles, ear flicks, blink |
| 2.5-4.0 | hump | hump jiggles (damped), fizz bubbles burst out of the fur, camel turns its head back to look |
| 4.0-7.75 | trough | real drinking pose (neck down to the trough), gulp rhythm 14 f, water level drops, time-lapse sun/clouds; HUD 1->30 gal + stopwatch 13 min |
| 7.75-12.0 | xray | hump turns to x-ray, water drop appears and pops (WATER crossed), fat grows and fills (FAT, UP TO 80 LB), camel turns to camera, blink |
| 12.0-14.6 | vend | hump door swings open (vending insert), coin flips into the ear, ear twitch, blink |
| 14.6-18.0 | fire | cans fire from the mouth at the trash can (lid flies, can tips), push-in, deadpan BURP with eyes shut, ears back |
Idle everywhere: breathing (spine scale), tail swish, ear flicks, blinks, gentle handheld camera noise, motion blur, DOF.

## Camera / light
HDRI + warm sun (2.6, 2.5 deg). Lenses 22-42 mm, eased dolly/push on each shot, f/5.6 DOF on the subject. AgX Medium High Contrast.

## Render
CPU Cycles 50 % / 20 spp (drink, hump, trough) + Kaggle T4 GPU 100 % / 40 spp OptiX (xray, vend, fire).

## SFX / music
comp/sound.py: slurp, crunch, gulps, boing, fizz, lapping water + gulps, ticks, ding, whoosh, pops, stamp, creak, coin, thud,
can thunks + whooshes, trash can clank/tip, burp. Original pizzicato tune ducked under VO, out before the burp.
