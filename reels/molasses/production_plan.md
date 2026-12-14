# Great Molasses Flood - production plan (per MASTER_3D_DOCUMENTARY_PRODUCTION_STANDARD.md)
VO: vo/vo.mp3, 50.4 s (Kokoro am_michael 1.22). Video ~52.5 s (VO + 2 s ending). 30 fps edit, 1080x1920.
Facts: CREDITS.md (Wikipedia, Britannica, Boston.gov, Mass. State House, History.com). No invented names, dialogue, heroes or wave height.

## 1. Script lines and shots (times from vo/lines.json)
| t (s) | line | shot |
|---|---|---|
| 0.15 | That brown wave? Yeah... it's not water. | S1a street: people run, the wave rolls down Commercial St |
| 2.64 | It's molasses. 2.3 million gallons of it. | S1b front close-up: front rolls over the dropped parcel; counter 2,300,000 GALLONS |
| 5.76 | Boston. January 15th, 1919. Lunchtime. | S2 map: USA -> Massachusetts -> Boston pin; JAN 15, 1919 / 12:30 PM |
| 9.26 | A giant tank by the harbor just... split wide open. | S3 tank: seam strain, rivets pop, wall peels open, molasses bursts out |
| 12.64 | You'd think molasses is slow. Nope. This hit about 35 miles an hour. | S4a X card over a slow drip; red X on "Nope" (14.42); S4b side tracking of the racing front, "ABOUT 35 MPH / reported estimate" |
| 17.15 | It crushed buildings, bent the elevated railway, and tipped a streetcar off its tracks. | S5a wooden building pushed off its base; S5b el girder bends; S5c streetcar tips |
| 22.13 | But the wave? That wasn't the worst part. | S6 aftermath wide: flooded street, still glossy surface, debris |
| 24.53 | In the cold, that stuff got thick... rescuers could barely reach them. | S7 trapped man + rescuer on a board, slow hand grip and pull (contact QA) |
| 30.22 | Twenty-one people didn't make it. About 150 got hurt. | S8 rescue wide (ropes, ladders), counters 21 / ~150, no bodies |
| 34.03 | And here's the thing. That tank had been leaking for years. | S9 rewind -> intact tank, leaking seam, a local fills a tin can |
| 36.93 | So what did they do? They painted it brown... | S10 painter rolls brown paint over the leak streaks |
| 41.16 | After Boston, the rules changed. Engineers had to sign off on the plans. | S11 drafting table, tank drawing, engineer's stamp + signature |
| 45.78 | And for decades, locals said on hot summer days... that street still smelled sweet. | S12 same street today, quiet summer; fade 51-52.5 |

## 2. Design sheet
| Item | Look / material | Identity notes |
|---|---|---|
| Commercial St 1919 | cobbles (cobblestone_floor_08), brick sidewalks, granite curbs, 3-5 storey brick blocks (brick_wall_02 / brown_brick_02) with granite sills/lintels, painted wood storefronts with blank sign boards, iron lamp posts, barrels and crates | no shop names or logos |
| Atlantic Ave elevated railway | painted steel columns, cross girders, plate girders with stiffeners, ties and rails, over the left half of the street | historically ran along Commercial St |
| Streetcar track | girder rails flush with the cobbles, right lane | |
| Molasses | near-black mahogany face-on, warmer brown at grazing angles, glossy (rough 0.07-0.22), streaks along the flow, fine bubbles; overhanging rolling nose, lobed toe film, sticky strands from the lip, heavy blobs thrown off the crest (never water-like spray) | procedural (`comp/wave.py`) |
| Tank | 50 ft (15.2 m) tall, 90 ft (27.4 m) diameter, riveted steel plates painted brown, manhole near the base | failure shown as a structural tear, no fireball |
| worker | grey wool fisherman sweater, wool trousers, ankle boots, flat cap; middle-aged | anonymous reconstruction |
| clerk | black suit, tie, fedora, ankle boots; carries a brown-paper parcel | anonymous |
| docker | faded bib overalls, white undershirt, boots, flat cap | anonymous |
| youth | blue-grey sweater, wool trousers, boots, flat cap | anonymous |
| parcel | brown paper 0.32 x 0.22 x 0.12 m, twine cross | dropped f14, swallowed in S1b |

## 3. Animation timeline (what moves, why)
- **S1a street (f0-84, 30 fps).** Wave front y = 34 - 9 t (m), rolling detail moves over the crest and down the face (2.4 m/s along the profile).
  - worker: walks toward camera (1.35 m/s) -> hears it, looks back over the shoulder f6-28 -> breaks into a run f22-36 (4.2 m/s) -> quick glance back f58-72.
  - docker: already running under the el (4.0 m/s), glance back f28-42.
  - clerk: crossing the street, startled look toward the wave f3-24, parcel drops from his right hand at f14 (ballistic, lands ~f20, small hop), turns and runs (4.3 m/s).
  - youth: sprinting farther back (4.5 m/s), glance back f8-21.
  - Barrels rolling ahead of the toe (axis across the street, angle = distance / radius), crates and planks tumbling down the face, blobs thrown off the crest, strands stretching from the lip.
  - Feet: phase advances with distance (no sliding) + foot-lock IK pass; QA drift <= 2 cm (measured: <= 1.9 cm).
- **S1b front (f0-88).** Front y = 7 - 2.2 t. The parcel and a lost flat cap lie on the cobbles; when the toe reaches them they are shoved and climb into the face, tumbling. The front reaches the camera at the end (cut on dark to the map).
- **S2 map (2D).** Zoom USA -> MA outline (0.75-1.25 s) -> Boston pin 2.2 s; date card 6.15-9.1; 12:30 PM 8.15-9.1.
- **S3 tank (f0-102).** f0-30 vibration (2 mm), groan; f30-45 rivets pop along the lower seam (small steel slugs fly out), f40-60 the seam tears, plates peel outward (hinged), first gush; f60-102 the wall section opens and the wave bursts toward camera; two workers react at different times (turn f34 / step back f40 / drop a tool f44).
- **S4a drip (15 fps).** thick molasses stream from a barrel spigot into a pail, slow. **S4b** side tracking at the front's speed.
- **S5a/b/c.** building panels tilt and fall in sequence (impact -> deformation -> collapse); el girder bends with a lattice/bend deformer, columns tilt; streetcar lifts on the far wheels and tips ~70 degrees about the far rail.
- **S6 aftermath (15 fps).** still glossy surface with slow drift, debris settles; distant rescuers.
- **S7 rescue (30 fps).** trapped man lifts an arm slowly against resistance, fingers open/close; rescuer kneels on a board, tests it, reaches; shared meeting point G(t), both grip; slow pull with strands. Contact QA: palm-to-palm distance printed per frame, must stay <= 2 cm while gripping.
- **S9 leak / S10 paint / S11 sign / S12 today.** 15 fps, slow camera moves; S11 stamp grip contact QA.

## 4. Camera sheet
| shot | lens | start -> end | focus | f-stop | notes |
|---|---|---|---|---|---|
| S1a | 40 | (2.3,-4.5,1.5) -> (2.2,-8.5,1.45), target (0.4,30,3.0) -> (0.4,18,2.4) | target | 5.6 | slow dolly back, hand-held 0.0025 |
| S1b | 40 | (3.3,-2.0,0.28) -> (3.2,-3.0,0.42) | front | 5.6 | ground level, in sunlight (right half of the street) |
| S3 | 24 -> 32 | seam close-up -> pull back and up to the wide | seam -> tank | 4 -> 8 | low angle for scale |
| S5 | 28-35 | street level, tracking with the wave | impact | 5.6 | |
| S7 | 50 / 85 | medium -> hands close-up | hands | 2.8 | faces mid-distance only |
| S12 | 40 | matches S1a angle | street | 8 | |

## 5. Lighting and colour
- January noon, unusually warm day (above 40 F): low sun (27 deg) down the street from behind the camera, partly cloudy HDRI, no orange grade.
- Molasses keeps detail in the darks (AgX Medium High Contrast), no bloom.
- S9-S11 flashback: slightly warmer, softer; S12 today: summer daylight, greener.

## 6. SFX + music cue sheet (t in video seconds; files = AUDIO_LIBRARY/sfx or synthesised in comp/sound.py)
| t | sound | trigger |
|---|---|---|
| 0-2.75 | wind + harbor bed, distant hooves and voices (stop as the wave is noticed) | street ambience 1919 |
| foot strikes | cobble footsteps, distance-attenuated and panned | `work/steps_street.json` from the animation |
| 0-2.75 | wave churn (deep roar + thick churn + gloops), gain = 1 / distance | front position per frame |
| 1.1, 2.0 | timber/barrel crunch | debris in the wave |
| 0.62 | parcel thud | lands ~f18 |
| 2.75-5.6 | close churn, gloops, parcel swallowed 3.85 | close-up |
| 3.6-4.75 | ticks | gallon counter |
| 5.45 / 5.55 | sub drop / whoosh | cut to map |
| 6.15 / 7.85 / 8.15 | stamp / marker / clock | date card / pin / 12:30 PM |
| music | original synthesis: C minor tension pulse (96 bpm) under S1, discovery pad on the map, then per section | -21 dB under the voice, ducked |

## 7. As built (final edit, comp/edit.py SHOTS)
Cold open on the wave close-up (front 0-1.45) -> street wide 1.45-4.0 -> close-up 4.0-5.65 -> map 5.65-9.2 -> tank rupture 9.2-12.6 ->
drip macro 12.6-14.95 (reuses the leak scene; "YOU'D THINK / NOPE." card) -> speed 14.95-17.15 -> crush 17.15-18.3 (1.14x punch-in) ->
el 18.3-20.0 -> streetcar 20.0-21.95 -> aftermath 21.95-24.5 -> rescue 24.5-30.0 -> rescue wide 30.0-33.9 (counters) -> leak 33.9-36.85 ->
paint 36.85-41.0 -> stamp 41.0-45.6 -> Commercial St today 45.6-52.5 (summer, trees, fade to black 51.2).
Renders: Cycles 40 % / 12 spp, 30 fps action shots, 15 fps calm shots (in-between frames blended in the edit). Mix -14.0 LUFS, peak -1.5 dBFS.
