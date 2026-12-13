# Production plan - elephant reel (18.0 s, 1080x1920, 30 fps)
## Design sheet
- Elephant: CC-BY rigged Asian elephant (real skin texture), 3.0 m, driven by comp/ele.py (trunk/head/ears/tail + idle layer).
- Farm (shots 1-4): Poly Haven HDRI evening_meadow, sparse grass ground + grass clumps, red barn with FACTSPHERE FARM sign, fence.
- Gas station (5-6): canopy with red FactSphere fascia, LED panels, steel columns, 2 pump islands (CC-BY pump), price sign, FactSphere MART.
- Props: classic Chevy pickup (white, FactSphere door lettering) + its ruined twin (burnt), giant diner coffee pot, galvanized trough, grill, red gas can.
## Animation timeline (edit time)
| t (s) | shot | frames | action |
|---|---|---|---|
| 0.00-3.75 | coffee | 113 | jet of coffee already hitting the truck at frame 1, stain grows; trunk dips into the coffee pot, level drops |
| 3.75-7.00 | suck | 98 | trunk in trough, water level drops fast, trunk curls to mouth, drips |
| 7.00-9.40 | bath | 72 | trunk up and back, water shower over the back |
| 9.40-12.30 | out | 87 | elephant faces camera, fires a jet past the lens |
| 12.30-14.60 | gas | 69 | trunk drains the gas can, can collapses |
| 14.60-18.00 | boom | 102 | gasoline jet (f12-40) -> grill whoosh f20 -> truck blast f40 (lift, swap to burnt wreck, debris), ears flare, push-in on the face with the fire behind |
## Camera
Handheld-noise eased paths, 18-30 mm, DOF f/4-8; impact kicks at the blast.
## Lighting
HDRI + sun 3.0 + soft area fill from camera side (farm); afternoon puresky HDRI + sun (station); fire point lights keyed with the blast.
## SFX / music cue sheet
comp/sound.py: liquid jets, droplet patter, suction gurgle, gulps, splashes, can glugs + plastic crinkle, flame burst, fire bed,
big explosion + metal tear + debris clanks, elephant trumpet; original pizzicato tune until 14.55 s, then silence for the punch.
## Text
One small white caption line with black outline at the bottom (TEXT RULE Dec 13 2026). No other on-screen text.
