# Spotlight - QC reports
Checks used: comp/check.py (people vs furniture/props, every 12th frame, visible objects only) + comp/depth.py (max penetration),
side views of all sitters, low and top-down views under the tables, sample frames of every shot from the final render.

## Fixes found during QC (all fixed and re-rendered)
1. Seated people floated ~0.8 m above their chairs (seat check read root-bone helper vertices) -> exact-skinning seat check.
2. People perched on the front of the seat -> hip 9 cm further back, feet forward, chair distances tuned per person.
3. Legs inside table bases (guy, single, p1b) -> tables moved / turned, chairs moved; verified with low and top views.
4. Kid's tucked T-shirt showed a belly gap -> fisherman sweater.
5. Lead floated 0.8 m (then 0.12 m) above the floor after the fall; c09 close-up camera ended up inside his body
   -> floor guard ignores root-weighted and masked (never rendered) vertices; lead now sits on the floor (shoes 1 cm above it).
6. End shot: hand went into the cup -> hand rests flat on the counter beside the cup (patch_cup.py), 0.0 cm overlap.

## Final depth check (build of Dec 10 22:22 UTC)
All hand/prop contacts <= 1 cm. Seat cushions: clothes 1.5-4 cm into the cushion (girl skirt 6.6 cm, hidden under the thigh) -
reads as a soft cushion pressing down; not visible in any shot. single vs table 25.9 cm = false positive (open mesh); top-down view
shows his feet 10 cm clear of the table base.

### Shots c00-c03 (0-9.6 s) - PASS
Works: cold-open slip pose, walk with tray, background sitters seated. Looks unnatural: none seen. Corrected: sitters floating (fix 1).
### Shots c04-c07 (9.6-14.4 s) - PASS
Works: feet slip, fall onto backside, tray and mug crash, coffee puddle and shards. Corrected: lead floating (fix 5).
### Shots c08-c10 (14.4-19.8 s) - PASS
Works: staring room, spotlight cone, nervous close-up shows his face. Corrected: camera inside his body (fix 5).
### Shots c11-c17 (19.8-34.6 s) - PASS
Works: girl / guy / kid close-ups, heads fully in frame, phone in palm, hand-to-head. Corrected: heads cut off (fix 1), kid shirt (fix 4).
### Shots c18-c20 (34.6-45.1 s) - PASS
Works: room pan, spotlight from above, crane. Corrected: legs in tables (fix 3).
### Shots c21-c24 (45.1-57.6 s) - PASS
Works: getting up, smile, walk back, new cup. Corrected: hand into the cup (fix 6).
Still incomplete / limitation: faces are MakeHuman-grade (no facial mocap); expressions are simple but match each beat.

## Whole-video checks
Final file out/Spotlight.mp4 (Dec 11 09:40 UTC) - PASS
- Contact sheet every 0.75 s: captions in the lower safe zone, thought bubbles / "ALL EYES ON YOU?" / "THE SPOTLIGHT EFFECT" never overlap captions or faces.
- Sound sync: slip squeak, butt thud and tray crash on their frames; footsteps re-generated from the final bake (work/feet.json).
- Loudness: -14.0 LUFS integrated, -2.0 dBTP.
- Encode: H.264 Main 4.1, 1080x1920, 24 fps, AAC, 57.6 s, 34.3 MB (<= 40 MB).
