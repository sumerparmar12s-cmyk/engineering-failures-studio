# Camel soda reel: production plan
Format D (STYLE_LIBRARY): what-if -> "You see" facts -> "So if..." absurd -> wild visual punchline. 18.0 s, 1080x1920, 30 fps.

## Design sheet
- Toy-real pastel look: Cycles, Standard view, Medium Contrast, gradient pink->blue sky, saturated green grass, 4 pastel houses, wood fence, round bushes.
- Camel: skin-modifier body + auto armature (comp/camel.py), rigid head mesh on skull bone, big glossy eyes with blinking lids, small ears, nostrils, lower jaw + dark mouth that opens; hump sphere bone-parented (jiggles, x-ray glass, vending door).
- Props: PET "FIZZ" bottle (crumples via displace + squeeze), red/white striped straw, blue pails on a conveyor, glass x-ray hump with water drop + fat cubes, navy vending cabinet with 10 cans, buttons, "$1.50" LED, coin, meerkat.

## Animation timeline (edit time)
| t | shot | action |
|---|---|---|
| 0.0-2.5 | drink | camel sucks straw, bottle crumples and drains, bubbles, blink |
| 2.5-4.0 | hump | hump jiggles like jelly, bubbles fizz out |
| 4.0-7.75 | buckets | 16 pails slide by, each drained (period 11 f); HUD counter 1->30 gal + stopwatch 0->13 min |
| 7.75-12.0 | xray | hump turns to glass, water drop pops (crossed WATER tag), fat cubes fill (FAT, UP TO 80 LB), camel turns to camera |
| 12.0-14.6 | vend | hump door swings open: shelves of cans, buttons, $1.50; coin flips into ear (CLINK!), ear twitch, blink |
| 14.6-18.0 | fire | cans machine-gun out of the mouth, meerkat knocked over, push-in, deadpan BURRRP |

## Camera / light
Sun 3.6 + gradient sky 0.8. Lenses 26-42 mm, slow push-ins on every shot, close push to the face for the burp.

## SFX / music cue sheet
See comp/sound.py: slurp, crunch, gulps, boing, fizz, pail clanks + gulps, clock ticks, ding, whoosh, pops, stamp, creak, coin, thud, can thunks + whooshes, squeak, hit, clanks, burp. Music: original pizzicato in C, 112 bpm, ducked under VO, out before the burp.
