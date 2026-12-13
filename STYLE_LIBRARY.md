# Style library: map-explainer reels (learned from reference videos)

> **LANGUAGE RULE (user, updated 2026-12-11):** The VIDEO is in US English (voiceover, captions, labels; no Hindi in the video). Replies to the user and script explanations are in simple HINDI (user: "मुझे इंग्लिश उतना नहीं आता"). Always give every script with a Hindi translation line by line.

## FORMAT B: 3D X-ray "how it works" short (user, Dec 9 2026) - when the user asks for this look
Full notes: reels/_refs/xray_howitworks_notes.md. Photoreal Blender scene, see-through cutaway with glowing coloured
internals, yellow motion arrows, camera always moving (new angle every 2-3 s), 2-3 word white captions, calm step-by-step
present-tense narration (cause -> effect), ~25-45 s, one mechanism only, no intro. Pick subjects Blender can make photoreal
(mechanisms, objects, simple organs); realistic animals with skin/fur are beyond our toolchain. Never copy the creator's
name, signpost watermark or script.

## STORY ENGINE: the 4-step "dopamine loop" (user, Dec 9 2026) - MUST be used in EVERY script from now on
Learned from a reference reel the user sent (a 49 s Hindi explainer about addictive storytelling). The user said:
"exactly this way". Every script is built as a chain of loops; each loop has these 4 steps, in order:
1. STAKES - make the viewer care first. Three things: a CHARACTER to root for, something AT STAKE, and URGENCY
   (a deadline / a clock / "if X doesn't happen by Y, Z is lost"). Stakes only need to be RELEVANT, not life-or-death.
   Show the stake on screen as a concrete, visual counter (progress bar, clock, money left, days left, miles left).
2. BIG QUESTION - open a curiosity gap the viewer needs answered ("17 days before... what happened next?").
   Stakes = attention, question = curiosity; you need BOTH, then people keep watching.
3. HEAD FAKE - let the viewer expect A, then show B (plot twist). Set up the obvious answer, then flip it.
   On screen: an "A vs B" beat, a big "PLOT TWIST" style moment. This contrast is what stops them leaving.
4. RE-HOOK - the moment one loop closes, open the next one immediately (new stake/question in the same breath).
   Never leave a "resolved, nothing pending" gap: that is where people swipe away.
Script checklist (write it into each reel's script.md as a short table before the narration):
- Line 1 = hook that already contains a character + a stake (no slow setup).
- Name the loops: Loop 1 (stakes / question / head fake / re-hook), Loop 2 ..., final loop pays off the very first question.
- At least 2-3 head fakes per 70 s reel; every one shown visually (expectation card -> reveal).
- A visible stakes/progress element on screen that updates as the story moves.
- Visual pacing from the reference: a new visual every ~2-5 s, short punchy on-screen headings, a keyword card per beat,
  pop-in cards, a progress bar at the bottom.
- The reference ends with "save / follow / comment" asks. OUR standing rule still wins: no follow/like bait, no channel name.

## USER VERDICT (most important, Nov 2026)
- LIKED: Point Roberts reel (reels/pointroberts): 3D tilted procedural map, cars/bus moving on routes, relaxed pace, Kokoro am_michael voice.
- DISLIKED: Manhattan-for-nutmeg (engine v2): too fast, parchment vector map not liked, Chatterbox voice sounded "AI". Do NOT use that style/voice.
- DISLIKED: Paul Revere reel (too many names/places, story hard to follow, cluttered labels). Lesson: ONE simple geographic
  surprise per video, max 2-3 places, 1-2 characters, every sentence shown clearly on the map. History is OK only as a short "why".
- Default from now on: Point Roberts engine (world3d.py) + Kokoro am_michael, pace only slightly faster than Point Roberts,
  natural pauses, moving vehicles/props on the map, clean (not blurry) zooms.

The user sends reference reels from a Facebook page that posts map/explainer comedy videos (one post a week).
For every reference: study the technique, save it here, then make ORIGINAL videos on different topics.
Never copy the script, topic, characters or assets of a reference. Everything we publish is self-made
(procedural maps from Natural Earth outlines, cairo-drawn cartoons) or public domain.

## Shared formula (all references so far)
- Hook in the first 3 s, shown on the map: "This is X. And this is Y." then a surprising fact about them.
- A question the viewer has never thought about ("how did this happen?") followed by "Let's break it down" type turn.
- Concrete, small examples with numbers (26 vs 1, 2.5 miles, 2 cents an acre).
- Comedy beats every 8 to 12 s: imagined line from a country or leader ("X, probably: ..."),
  a meme-like reaction, a cartoon reacting, and a light "sounds like a story for tourists" style aside.
- A twist near the end and a punchline last line. No follow/like/comment asks.
- Something changes on screen every 1 to 2 s. Small, quiet subtitles at the bottom (not big karaoke captions).
- Length: 40 to 80 s for this format (the user allows about 1 min).

## Reference 1: US Congress explainer (ref2, 114 s)
- Opens on a news date ("On November 3, Americans voted...") and a common confusion ("you heard these titles in movies").
- Satellite map flights, then flat "blueprint blue" infographic scenes with building cut-outs, people pictograms, big yellow counters.
- Org-chart that grows step by step; New York vs Wyoming comparison with population chips.
- Movie stills as cards (we must NOT use copyrighted stills).

## Reference 2: St Martin border legend (ref3/ref4, 81 s)
- Hook: two countries highlighted (blue/red fills with white outline, rectangular colored name tags), then "they share a land border... in the Caribbean".
- 3D globe/tilted satellite camera with slow drifts, rotation and push-ins; flight between continents.
- Parchment "legend" title card; vintage flat map for history; little cartoon characters (period clothes) as stickers.
- Comedy: flags shouting "mine mine mine" (seagull meme), knife/fight gag, wine vs gin walking race along a dotted path,
  laughing emoji faces for "a story they tell tourists", cartoon hands pointing at the border (arguing).
- Ending ties legend to the real treaty and a modern date (2023 agreement).

## Our tools (built in this repo)
- reels/pointroberts/comp/world3d.py: self-drawn 3D tilted map engine (procedural textures from Natural Earth outlines,
  pinhole camera with pitch/heading, haze + sky, local high-res texture blend, forward projection for overlays).
- reels/alaska/comp/mapart.py: flat procedural map (top-down).
- reels/alaska/comp/toons.py, reels/pointroberts/comp/toons2.py: cairo cartoons (Tsar, Seward, Queen Victoria, Polk,
  people, bubbles, coin, money bag, fridge, nugget, derrick, receipt, bus, car, gas pump, package, passport, palm).
- Music: NONE. The user asked (Dec 2026): no background music and no ambient beds (hooves, march, wind) in any reel. Voice only, plus light, quiet sound effects (whoosh/pop at ~0.3 gain). In comp/audio.py: music volume 0, CUSTOM = [], BEDS = [].

## Made so far in this style
- Alaska "giant fridge" (flat map, 40 s). Point Roberts (3D tilted, 61 s).

## To improve next
- Fly-in between continent and close-up looks blurry mid-way: add an intermediate texture level or cut with a whoosh.
- Use a vintage/parchment map scene for history segments (from ref 2) and a blueprint infographic scene (from ref 1).
- Rotate techniques: each new video takes its main look from a different reference.

## Reference 3: Louisiana Purchase (ref5, 101 s)
- Hook = paradox: "sent diplomats to buy one city... ended up buying the whole territory for almost the same price". Then "But let's start from the beginning."
- Vintage parchment world map (beige land, teal-grey sea), flat bold territory fills (red/blue/teal/orange) with thick black outlines, big serif names ON the territory. Vector = always crisp.
- Very fast camera: a move every 1 to 2 s, quick zoom/pan with ease, holds are short; flights between continents.
- 3D toy-figurine characters (pawn bodies, big heads, soft light + contact shadows); some AI-rendered realistic scenes (beach soldiers).
- Props: money stacks, FOR SALE -> SOLD sign, coin "4c/acre", lightning along a river border, thought bubble, portrait cut-out.
- Natural human-like voice (ElevenLabs-like).

## Engine v2 (reels/nutmeg/comp)
- vmap.py: crisp vector parchment map at full resolution (Natural Earth 10m land, LOD cache, Web-Mercator camera with rotation + perspective tilt + haze, coastal ripple lines, territory fills with black outlines).
- props3d.py: pseudo-3D figurines (Dutch merchant, Stuyvesant peg leg, King Charles II, redcoat) + nutmeg, ship, scroll, latte.
- edit.py: SHOTS list anchored to narration words, 0.6 s snappy moves, long jumps "fly" (zoom dips out and back in), motion blur by camera speed.
- cb_vo.py: Chatterbox TTS (CPU, natural voice), ~4x slower than real time.

## Reference 4: Joan of Arc / Hundred Years' War (ref6, 89 s)  <- user says: copy THIS editing/graphics/sfx feel
Script formula (write every new script like this):
1. HOOK (0-10 s): "Just imagine [extreme situation lasting/at scale]... and no one could stop it, until [mystery person] appeared."
   + an open loop about the ending: "But her own story didn't end very well." (viewer must stay to learn the ending)
2. Big date card ("1337") -> a ruler's inner thought said out loud in first person ("why not just become King of France too?")
   -> a one-word deadpan reply from the other side ("Um, no.") -> "And that's how X began."
3. Short punchy beats of 2-4 s. Mix narration with VOICED character lines (different voice, acted: shouted, sarcastic).
4. Modern/gamer slang and anachronisms for comedy: strategy-game UI overlay with chat ("bro your mom plays better",
   "truce maybe?" "lol no", "GG for France"), "looks like GG for X".
5. Rise of the hero with a stat card (name banner + icons), gear-up (armor, horse, banner), victories marked on the map with
   serif campaign labels + years and curved arrows, a glowing pulse where the hero appears.
6. Villain line voiced ("We need to do something about this bloody girl!"), then trial/ending with a 4th-wall joke
   ("...and not liking this video").
Visuals: satellite map with bold red/blue fills, counters that tick ("104 years" -> "116 years"), small figurines on the map,
props (burning stake, lanterns etc.), hands/arrows animations, scene cuts to illustrated backgrounds.
Sound: whoosh on every move, sword clashes, hooves, crowd, shouts, comic stings on jokes, voiced character lines.

## How to reuse (rotate per video)
- Always: a strong hook (style must differ from the last videos, see HOOK LOG) + open loop; voiced character lines in other Kokoro voices
  (British characters: bm_george / bm_lewis; American: am_adam; narrator am_michael); one game-UI chat gag;
  counters; moving riders/vehicles along routes on the Point-Roberts-style map; whoosh on moves; comic stings.

## USER RULES (Nov 28, 2026) - apply to every map video
- Map must look 3D: countries RAISED/extruded above the base map (side walls + shadow), popping up when named.
- Every country that is named gets its NATIONAL FLAG textured on its map shape (USA -> US flag on the US shape, South Korea -> Korean flag, etc.).
- Uniforms, vehicles and characters must match the country and era of the script.
- Prefer 3D-looking art over flat 2D. No blur anywhere. Text must never overlap other text/objects.
- Timeline/pacing clean and professional; length 40-65 s; story kept simple.
- Workflow: first send STILL FRAMES (photos) of the planned look for approval, only then render the video.
- Arrows: always contrast with the territory under them (never red on red). Use team colours that differ from fills
  (aggressor = yellow/orange, UN/allies = cyan/blue) + white outline + dark shadow.
- Battles in the script must show armies: tanks, soldiers in correct national uniforms, ships, explosions, shaded/3D look.

## Reference 5: Super El Nino (ref7, 77 s) - science/climate explainer
Script formula:
1. "Just imagine if a giant [everyday object metaphor] that [does X for a region] suddenly stopped working." (object icon placed ON the map: a fan)
2. "And that's exactly what's happening right now." -> name reveal with glowing title ("El Nino" -> "Super El Nino" upgrade).
3. "You see, this giant fan is actually..." explain mechanism with the metaphor, step by step, every clause drawn on the map:
   flowing wind/current streaks with text written along the stream, sailing-ship icons, glowing warm (pink/red) and cold (cyan) water blobs.
4. "But every N years..." the change, thermometers popping with +1.2 C labels.
5. Consequences around the world: region glows + weather icons (rain clouds, suns) per country, cutaway gag (emoji Earth "go crazy").
6. History punch: old-film transition, year card, red map pins popping, death-toll counter ticking.
7. Stakes now: real heat-map style overlay, arrows of heat rising, "2027 could become the hottest year" big number.
Motion: slow continuous drift on a satellite globe, elements glide in with motion trails; lines DRAW progressively; soft glow on every overlay.
SFX: whoosh on each new element, soft wind bed under the trade winds, rain/thunder when clouds pop, tick per thermometer, projector rattle for history, riser before the big number.

## Reference 6: Why the 13 colonies united (ref8, 168 s)  <- user: "make THIS type, about the USA"
- Satellite base map (crisp) with FLAT bold territory fills (light blue colonies, red Britain), thin dark outlines, serif labels.
- PERSONIFIED COUNTRIES: country shapes get googly eyes, mouths and cartoon arms/hands holding props (torch, letter, tea);
  many small eyes on the colonies; characters talk (voiced lines) and react (eye rolls, angry eyebrows).
- Document props (parchment "Sugar Act 1764", "Stamp Act 1765"), lists with TAXED stamps, quick cutaways to illustrated scenes.
- Hook: a provocative question ("Why did these 13 colonies unite...?"). Rule from user: NEVER reuse the same hook template;
  vary hook style every video (shock fact, question, paradox, "just imagine", cold open on the climax, etc.).
- Length for this user: 70-75 s.

## Rules added (War of 1812 reel)
- Never a round globe for country maps: use a flat map tilted in 3D (flat3d.py), countries filled with their era-correct flags.
- Text must contrast with whatever is under it: labels are dark boxes + white text + thin colour strip; subtitles on a dark box (alpha ~215). Never red text/box on a red flag.
- Captions: big bold white words (black stroke), spoken word in yellow, 3 words max; placed in the safe zone y~890-1420 (never bottom, FB UI hides it); one fixed y per caption line chosen in a pre-pass so it never covers characters, bubbles, labels or titles.
- Labels: bright yellow box, bold black text.

## HOOK LOG (user: "हर बार हुक अलग रखो" — never repeat a hook style; check this list before writing a script)
Used already (do NOT reuse these styles next):
- "Just imagine..." (Emu War, Korea, others) — BANNED now, overused
- "This is X. And this is Y." (Point Roberts/Alaska)
- Paradox ("bought one city... got the whole territory") (Alaska)
- Cold open on the climax ("In 1814, British soldiers ate the President's dinner...") (War of 1812)
- Impossible culprit: destruction in frame 1 + absurd cause ("This man's brand-new car just got crushed... by a whale.") (Exploding whale)
- Price shock + time clash ("Merry Christmas!" / "That'll be five shillings.": a 1659 Puritan constable bursts into a modern Christmas and shoves the tree over) (Christmas ban)
- Mystery question ("Washington, D.C. is not in any state. Why?") (D.C. reel)
- Object POV / secret code ("See this sign? I-95. That number isn't random. It's a secret code.") (Highway numbers)
- Character speaks first / argument ("It's exactly noon." "No! It's 12:31!" "Both were right.") (Day of Two Noons)
- Quiz question + twist answer ("Quick question. Which two American states once sent troops against each other? Not North and South. Ohio... and Michigan.") (Toledo War)
- Count-up fake-out ("America started with thirteen states. But in 1784, a fourteenth one showed up... Then it vanished.") (State of Franklin)
- Cold-open mini story, reveal after ("1861. A man checks into a fancy Chicago hotel. Every day, the front steps get... a little steeper.") (Raising Chicago)
- Document reveal: a real 1859 newspaper letter read aloud ("A San Francisco newspaper prints a letter. The writer declares himself... Emperor of these United States."), twist "San Francisco... played along." (Emperor Norton)
- Inventory hook: huge problem + tiny tools ("This farmer's three-ton tractor was stuck in the mud... and all he had was a rope and a stick.") (Windlass 3D reel)
- "What if" personal road-trip question ("What if... to get home, in your own state, you first had to drive into another one?") (Kentucky Bend)
- Imperative "Watch this lake. In three hours, it's gone." over a photoreal whirlpool swallowing a barge (Lake Peigneur; destruction = lake drain vortex)
- Second-person problem "If your roommate sleeps through every alarm..." over a photoreal US bedroom, alarm ringing, he turns away (Tickle machine; Format E over-engineered DIY hack, no destruction; payoff = feather-duster machines)
- Second-person parent problem "If your kid won't get out of bed for school..." over a sleeping kid + ringing alarm (School-bed reel; Format E: treadmill under the mattress, backpack on the ceiling fan, toaster to the mouth; twist = it's Saturday)
- Step-by-step "directions" hook ("Want to visit this town in Minnesota? Easy. First... leave the United States.") (Northwest Angle)
- Shock-first cold open: 1 s real 3D physical event, then the line ("One step... and the ground disappeared beneath him.") (Centralia 3D reel; shock = ground gives way / sinkhole)
- Assumption-breaker over the shock: a brown liquid wave fills a 1919 street, then "That brown wave? Yeah... it's not water." (Great Molasses Flood 3D reel; shock = liquid wave / flood surge)
- Countdown + tiny culprit over a mid-air breakup: "Thirty-seven seconds after its engines lit, this rocket blew up. The killer? One number." (Ariane 5 short reel; destruction = rocket tearing apart in the sky)
- Denial + reveal over a head-on crash: "Nobody crashed these trains by mistake. They sold tickets." (Crash at Crush 3D reel; destruction = two locomotives meeting head-on, boilers exploding)
Fresh styles to rotate: wrong-answer quiz ("Most Americans think X. Wrong."), countdown/number ("3 mistakes that..."),
character speaks first (a country says a funny line before narration), myth-bust ("Your history book lied about..."),
"What if" alternate history, object POV ("This cannonball..."), visual mystery (show a strange map, ask what happened), price/stat shock.

## Reference 9 (Congress / hands-from-states map) + user rules (DO NOT FORGET)
- Map: natural-colour satellite (NASA Blue Marble, 500 m tile for close-ups) on a flat plane, gently tilted 3D camera; thin white
  state borders only (no coastline outline). NO flag fills by default; flags only where a country/place truly needs one.
- Camera: slow smooth glides (smootherstep), zoom in / zoom out / slide sideways; a whoosh on every move.
- Show everything on the map: highlight states (fill + white outline + glow), hand-drawn circles that draw themselves,
  route lines that draw themselves, pins popping, labels at the right places.
- Characters/props must be real 3D (Blender, comp/assets3d.py in reels/dccap) and MOVE realistically: walk/run/gallop cycles,
  buildings rise from the ground. Never just pop 2D cartoons up.
- No text on top of other text or objects; bubbles placed beside, never over buildings/characters.
- Story: retention-first, simple, funny, not clickbait, not violent, platform-safe.

## RULE (user, Dec 10 2026): every map/history reel OPENS with 3-4 s of real 3D
- First 3-4 s = photoreal Blender 3D hook in the same look as the Windlass reel (Cycles, Poly Haven HDRI + PBR ground,
  real sounds), because viewers do not click on a plain map opening. Then explain with maps; add short 3D inserts
  mid-video wherever a moment needs it. Map <-> 3D transitions are seamless (camera flies up from 3D into the map).
- Motion must look real: vehicles with wheel spin = distance/radius, suspension bounce on terrain, steering, dust;
  people only with real mocap at the right speed, feet locked to the ground (no sliding), shown at medium/far distance.
  Horses/buggies looked wrong before: avoid them unless a real gait can be shown.
- Before the full build, send the user a 5 s sample of the 3D opening + first map move and wait for OK.

## MANDATORY QA BEFORE ANY FULL RENDER / DELIVERY (user, Dec 10 2026: "check everything first, don't waste my time")
1. Moving parts (wheels, props): render 3 consecutive test frames, crop the part and compare. It MUST visibly move/blur.
   Imported .blend objects are often QUATERNION rotation mode: set `rotation_mode='XYZ'` before keying rotation_euler.
2. No brand logos anywhere (hub caps, grilles, badges): crop-check close-ups.
3. Text overlap pass: contact sheets of the WHOLE edit every 0.75 s (`fps=4/3,tile=8x2`, timestamped). Check every tile:
   no text on text, no text on the 3D subject/booth/screen, no label on a shape/line/ring it doesn't name, no caption on lines.
   Fix all, re-check, and only THEN render the 3D and assemble.
4. Map data glitches (holes, squares, gaps in lakes/states) are checked in the same sheets.

## RULE (user, Dec 10 2026): 1-SECOND SHOCK HOOK in EVERY video (Facebook/Shorts feed autoplays the first 3 s)
- By ~1 s the 3D must show a sudden physical event tied to the story: someone falls, the ground gives way,
  something bursts/explodes/floods, a vehicle drops, a foot sinks into a hole. Not a calm establishing shot.
- 0-3 s: the shock visual + a spoken hook line that opens a question. No title card or logo first.
- Every video uses a DIFFERENT shock (log it in the HOOK LOG). Never repeat the same type twice in a row.
- The storytelling must keep re-hooking (a new question every ~8-10 s) so people watch to the end.
- Plus the MANDATORY QA checklist above (no text overlaps, moving parts really move, no logos).

## STORY SHAPE (user, Dec 10 2026; inspired by the techniques of top 3D Shorts channels like Zack D. Films - techniques only)
Shock (real 3D event in 1 s) -> Mystery (open loop: "but that wasn't the real danger") -> Explanation (one simple mechanism,
shown on the map/3D) -> Escalation (each fact bigger than the last) -> Emotional ending that mirrors the first line.
Use pattern interrupts ("You'd think X. No.") 2-3 times. Keep it ONE idea, aim 50-65 s.
NEVER copy their look (clay-style characters), catchphrases, topics or scenes: our look stays photoreal + satellite maps.

## STUDIO STANDARD (Dec 10 2026)
The permanent production standard is `3D_DOCUMENTARY_STUDIO/DOCUMENTATION/MASTER_3D_DOCUMENTARY_PRODUCTION_STANDARD.md`.
Change vs the older rule above: story-based MUSIC is now used (original or CC0/PD, 20-25 dB under the voice, ducked). Everything else here still applies.

## REEL RECIPE - "Centralia standard" (user, 2026-12-11: apply to EVERY new reel automatically, never ask again)
1. Shock in the first second: a real photoreal 3D physical event (different shock type from the last reel; log it in HOOK LOG).
2. Spoken hook on that shot, new hook style each time (check HOOK LOG).
3. Mystery re-hook: "But X... wasn't the real danger." / an open question.
4. Map insert: photoreal 3D opening -> zoom to the real place on a satellite map, state/region label + yellow date card.
5. Myth-bust card: "You'd think X. No." (red X), 2-3 pattern interrupts total.
6. Visible stakes counter on screen (money, time, depth, people...).
7. Escalation beat, re-hook every 8-10 s, ~13 VO lines, 35-40 s total, Kokoro am_michael.
8. Emotional ending that mirrors line 1.
9. Captions: yellow pills, black bold, 2-3 words, never over text / subject / map lines (place by overlap QA).
10. Original story music 20-25 dB under the voice + real SFX; -14..-16 LUFS, TP <= -1 dBTP.
11. Workflow: research (2+ sources) -> script -> 5 s sample of the 3D opening + first map move for OK -> test 3 frames per shot ->
    full render (40 % scale, 30/15 fps OK) -> 0.75 s contact-sheet QA (overlap, logos, map glitches) -> production_plan.md,
    qc.md, CREDITS.md -> H.264 Main 4.1 <= 40 MB -> deliver with title, description, hashtags. Replies in US English.

## LESSONS from the Molasses reel (user, Dec 11 2026) - check these on EVERY 3D reel
LOOK (user: "ब्लैक नहीं, पूरी कलरफुल रखनी है"):
- Bright, colourful daylight everywhere: sunny HDRI, saturated painted facades (cream, teal, red, yellow, green shopfronts, awnings,
  signs), blue sky in frame. No dark, shadow-heavy shots (Molasses had black el shadows, dark pools, a near-black rescue wide).
- Numeric check per shot: mean luma >= 0.38 and < 8 % of pixels near-black (luma < 0.06); fix with light/HDRI/fill, never a crushed grade.
- Avoid big overhead structures that throw the street into shadow; dark liquids need bright surroundings and coloured reflections.
MISTAKES that QA had to fix (do them right first time):
- Coplanar faces (floors / wall corners) -> black seam lines. Inset floors, never overlap corner boxes.
- Grazing camera over a glossy liquid -> the surface reads as a bright wall. Keep the camera >= 1 m above and looking down.
- Characters "in" liquid must be sunk to the right depth (check pelvis z vs surface numerically); no fat tori as menisci.
- Lights: never let a figure's shadow hide the story detail (move the sun first, check the frame).
- Props seen in macro: smooth-shade cylinders, no floating geometry rivets, no MOL/wood-looking planes; thin streams >= 8 mm.
- Paint/ink: bake marks into the surface texture; offset decal planes read as boards, glass or pink.
- Moving props must exit AWAY from the lens, never into the foreground over the subject.
- Captions: check every shot still; move the pill off hands/faces (CAP_Y override) before the full render.
- Resume-safe render scripts skip existing frames: delete old frames before a re-render.
- Make one test still per shot BEFORE the full batch and check it at full size (look, light, contact, text).

## RULE (user, Dec 12 2026): "WHALE STANDARD" opening — apply to EVERY new video, never ask again
The user approved the Exploding Whale opening as the model. Every new video opens the same way:
1. Frame 1 = photoreal 3D destruction / smashing ("तोड़ फोड़") in full swing: something big gets crushed, smashed or blown apart
   with debris, impact SFX and a camera shake. No title card and no calm setup first.
2. The spoken line names an absurd or impossible culprit for that destruction (whale -> "crushed... by a whale.").
3. Then a quick rewind or "a few days earlier" jump, and the story builds back up to that exact moment.
4. The climax replays the hook shot with full context. The ending pays off the hook object with a twist (whale: the owner of the
   crushed car had sold it under a "Whale of a Deal" ad).
5. Keep everything else from the REEL RECIPE (Centralia storytelling, myth-bust card, stakes counter, re-hooks, bright look).
   The destruction type and the hook line style must still change every video (check HOOK LOG).

## FORMAT D: absurd "what if" 3D comedy short (user, Dec 12 2026; notes: reels/_refs/absurd_whatif_notes.md)
User: "पूरा एनिमेशन होना चाहिए", funny, अटपटी (absurd, nothing to do with the real world), high visual quality, smooth motion, SFX.
- 15-18 s, 100 % 3D animation (no maps, no flat cards; info graphics are 3D objects in the scene).
- Script shape: (1) deadpan silly what-if question about an animal/object, (2) "You see, ..." 1-2 REAL facts with a number
  (2+ sources), (3) "So if ..." the same logic pushed to an absurd conclusion, (4) wild visual punchline in the last 2-3 s.
  Deadpan narrator (Kokoro am_michael, calm). ~40-48 words. Original topic + original joke every time (never the reference's cow/milk/gun).
- Frame 1 still has to stop the scroll: a big, funny, moving close-up already in action (no calm setup).
- Look: bright stylized "toy-real" 3D, pastel sky, saturated greens, soft sun, glossy props; slow eased camera moves, new shot every 1.5-3 s.
- Captions here: white bold + black outline, 1-3 words, ~70 % height (reference style) - or the yellow pills if the user asks.
- SFX on every action, light original music, punchline sting. Still: script first, user OK, then build without stops.
