# Tickle-machine reel — production plan

Format E (over-engineered DIY hack), 22.0 s, 1080x1920, 30 fps. US English VO (Kokoro am_michael 1.15x).
Story (original): roommate sleeps through every alarm -> narrator builds a fan-powered feather-duster tickle machine, two of them,
flips the switch -> silent punch: alarm rings, he ignores it, machines spin, he laughs, kicks the duvet, sits up -> "Now he's up before the alarm."
Last frame mirrors the first (loop).

## Design sheet
- Room: real US bedroom. Parquet floor, painted plaster walls, window with blinds (sun through slats), baseboards, door.
  Soho bed (navy fabric), blue linen duvet, grey pillows, nightstand + alarm clock + lamp + FactSphere mug, plant, rug,
  FactSphere space poster over the bed, picture frame on the right wall.
- Roommate: MPFB young caucasian male, grey tee, dark shorts, strand hair over a hair-mesh base, stubble, skin pores.
- Operator: MPFB young African-American male, navy FactSphere tee (chest print), cargo pants; deadpan, foot on the power strip.
- Machine: vintage desk fan (cage pops off) -> 14-tooth pinion on the shaft -> 44-tooth crown gear -> paint-can base,
  pine broom handle to 0.88 m -> two oak sticks taped in a cross -> 4 colour feather dusters (radius 0.68 m).
- FactSphere: tee (s7, s1, s6, s9), poster (s1, s5, s8a, s9), mug.

## Animation timeline (s)
0-2.45 alarm rings, he turns his head away | 3.95 cage pops | 5.2 pinion | 6.6 crown | 8.1 handle | 9.5 cross | 10.4 tape |
11.25-12.15 dusters | 13.2 machine B slides in | 15.95 foot switch (red glow) | 16.6 alarm again, he ignores it |
17.0 spin up (0.62 rev/s) | 17.25-19.0 convulsions (0.2 s) + laugh | 18.55 duvet kicked off | 19.0-19.8 sits up |
19.8 machines stop | 20.55 slaps the alarm.

## Cameras (comp/scene.py CAMS)
s1 wide 17mm | s2 fan close 32mm f2.8 | s3 gears | s4 axle rising 24mm | s5 dusters | s6 high wide 18mm | s7 strip close 32mm |
s8a medium on bed 19mm | s8b face close 35mm + crash zoom in edit | s8c medium | s9 wide = s1 mirror. Shake 0.0025, DOF on target.

## Lighting
Sun 5.5 through the window blinds (52°, -78°), window portal, soft fill area 70 (no glossy), ceiling area 60, AgX, motion blur 0.35.

## SFX / music cue sheet
See comp/sound.py: alarm beeps 0-2.6 / 16.6-17.4 / 20.3; snap/clank/pop per build step; tape rip 10.25; slide whoosh 13.05;
switch click 15.95; two fan motors 17.0-19.8; alternating feather swishes every 0.2 s; bed creaks; laugh 17.25-19.85;
duvet whoosh 18.5; slap thud 20.55. Music: original F-major plucks 2.42-16.45 at -21 dB under VO (ducked), silent punch, button at 20.22.
