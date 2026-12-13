# SHORT REEL STANDARD: 15-18 second 3D reels (user, Dec 12 2026)

The user runs several Shorts/Reels/TikTok accounts and wants fast, short videos with the same look and hook power as the
Whale and Crush reels. **Length: 15-18 s (hard max 20 s).** Everything below is permanent. Do not ask the user to repeat it.

Read before starting: `STYLE_LIBRARY.md` (WHALE STANDARD, HOOK LOG, Molasses lessons, captions) and the
`realistic-3d-reel` skill. Re-use the studio library (`3D_DOCUMENTARY_STUDIO/`, MASTER_PRODUCTION_GUIDE.md) and earlier reels'
code (`reels/whale/comp`, `reels/crush/comp`: people.py, rail.py, crash.py, edit.py, sound.py, vo.py) instead of building from zero.

## SCRIPT FIRST (user, Dec 12 2026 - permanent, overrides "no approval stops" for the script only)
- EVERY reel: before any VO/3D work, send the user the topic, the hook style, the destruction type, the full script
  (Hindi translation under each line), the shot list and the fact sources. Wait for the user's OK, then build without more stops.
- Visual hook must be very strong: the first frame/thumbnail alone must make people tap (feed recommendation).
- Different topic every time; pick topics people find fun to talk about, so they like and comment. Engagement = the twist
  ending sparks a reaction + a short comment question in the description/pinned comment (no "like and follow" bait in the video).

## Language and audience
- Video: US English (VO, captions, labels). Audience US/UK/CA/NZ.
- Replies to the user: simple Hindi in DEVANAGARI script (not Roman Hinglish, user Dec 12 2026). Script: give the Hindi version FIRST, the English video line under it.
- (old) Replies to the user: simple Hindi. Give the script with a Hindi translation under each line.
- Everything copyright-free (own 3D, CC0/PD/CC-BY with credits). No logos, watermarks or creator names. Original music.

## Picking a topic (if the user gives none, offer 5 and pick the best yourself)
A topic qualifies only if ALL are true:
1. A true, checkable event (2+ sources) that can be told as ONE idea.
2. It has a big physical destruction moment we can show in 3D (crash, collapse, explosion, flood, smash).
3. The cause is absurd, surprising or ironic (whale, a ticket-selling stunt, molasses, a rubber band...).
4. There is a twist or payoff at the end that a 12-year-old understands without context.
5. It is not a topic already done (check `reels/` and the HOOK LOG).

## The 18-second beat sheet (about 6-7 VO lines, 40-48 words)
| Time | Beat | What is on screen |
|---|---|---|
| 0.0-2.5 s | **HOOK** = WHALE STANDARD: destruction already happening in frame 1 + line naming the absurd culprit | photoreal 3D smash, debris at the lens, camera shake, impact SFX |
| 2.5-4.5 s | **MYSTERY / REWIND**: "And it was planned." / "That was the good part." + rewind whoosh | rewind effect, quick date-and-place card on 3D (map only if it fits in 1.5 s) |
| 4.5-9 s | **WHY**: one simple mechanism or setup, 1 stakes number on screen | 1-2 short 3D shots, counter (people, tons, mph, $) |
| 9-11 s | **PATTERN INTERRUPT**: "You'd think X. Nope." | card with red X over a blurred 3D frame |
| 11-14.5 s | **CLIMAX**: the hook shot again, now with full context | new angle of the same destruction |
| 14.5-18 s | **TWIST ENDING** that mirrors line 1 and pays off the hook | twist visual (stamp, newspaper, object) + last line |

Rules:
- 4-6 3D shots, each 1.5-4 s. Something moves in every shot. Re-hook at least every 5 s.
- Loop-friendly ending: the last line or visual leads straight back into frame 1, so the video replays smoothly.
- One idea only. Cut every fact that does not serve the hook-to-twist line.
- New hook style AND new destruction type every video. Log both in STYLE_LIBRARY.md HOOK LOG.
- VO: Kokoro am_michael (`comp/vo.py`), fast and punchy, short gaps; trim to 15-18 s.

## Look, captions, sound (same as the long reels)
- Bright, colourful daylight, blue sky. Per-shot luma mean >= 0.38 and < 8 % of pixels below 0.06.
- Captions: yellow pills, black bold text, 2-3 words. Never over other text, the subject, faces or hands.
- Original music 20-25 dB under the voice, ducked. Real SFX on the exact frame. Loudness -14..-16 LUFS, TP <= -1 dBTP.
- 1080x1920, H.264 Main 4.1, <= 15 MB is enough for 18 s.

## Speed (the point of short reels)
- Only one stop: the script (see SCRIPT FIRST). After the OK: research -> script + VO -> one test still per shot -> fix -> full render -> edit -> QA -> deliver.
- Render 40 % scale; 30 fps for destruction shots, 15 fps for calm shots; 8-10 spp + denoise. Aim < 3 h compute in total.
- Re-use props, people, terrain and edit/sound code from earlier reels. Keep one Blender script per reel (`comp/scene.py`).

## QA before delivery (numeric where possible)
- Hand/foot contacts measured (mm). Moving parts really move. Destruction and running checked frame by frame.
- No text overlap; VO matches the picture; SFX on time; duration 15-18 s (never above 20 s).
- Contact sheet every 0.5 s. Write `reels/<name>/qc.md`, `production_plan.md`, `CREDITS.md`, `NEXT.md`.

## Delivery (in Hindi)
- Send `out/final.mp4` with SendUserFile.
- Give title, description (with credits) and hashtags in US English.
- Multi-account: never post the exact same file to several accounts (platforms flag duplicates). If the user wants one topic
  on two accounts, make a second cut with a different hook line, a different first shot, different music and captions.
- Commit and push after every milestone.

## FORMAT D (user, Dec 12 2026): absurd "what if" comedy shorts
When the user asks for the funny / अटपटी type: follow STYLE_LIBRARY.md "FORMAT D" (full 3D animation, what-if -> real fact -> absurd
"So if..." punchline). All rules above still apply (15-18 s, script first with Hindi, strong frame 1, true facts, copyright-free, Hindi replies).

## PERMANENT USER RULES (Dec 12 2026)
- REALISTIC LOOK, every reel: photoreal animals/props/places (USA setting: US farmhouses, red barns, real grass/dirt, real sky HDRI).
  Use free 3D models when needed (Poly Haven CC0, Objaverse/Sketchfab CC-BY with credit in CREDITS.md). No toy/cartoon look.
- REAL MOTION: humans and animals must move the way they do in real life (weight, timing, natural idle: breathing, blinking,
  ears, tail). Pro-animator quality. Prefer shots whose motion we can do well (standing, head/neck action) over weak walk cycles.
- Humans only if they look like real people (real faces); otherwise leave humans out.
- Real brand names are OK when the user asks (e.g. a "Coke" bottle) - plain text, no official logo artwork.
- CHANNEL WATERMARK IN THE WORLD: put the channel name **FactSphere** inside the 3D scene in every video, as a natural object
  (barn sign, T-shirt print, mug, crate stencil, truck door, shop sign, label), visible in at least 2 shots, readable but natural.
  This protects the video from re-uploads. Keep it in the scene, not as a flat overlay.

### TEXT RULE (user, Dec 13 2026) — overrides older caption/HUD rules
- Only ONE caption line at the bottom (the spoken words), small size, plain WHITE text with a thin BLACK outline.
- No yellow/coloured words, no pills, no HUD counters, no tags/labels, no pop words (BURRP/CLINK), no titles on screen.

### HOW THE ELEPHANT/CAMEL REELS WIN (user, Dec 13 2026: "उस चैट को देखो") — follow for every new short reel
1. SCRIPT = the funny FORMAT D shape, 4 lines, ~18-22 s (user's model: "If a cow ate strawberries, would it give pink milk?"):
   absurd "If <animal> ate/drank <X>, would ...?" shown literally in frame 1 -> ONE real science fact ("Truth is, ...") ->
   "And whatever goes in ... comes back out" bridge -> "So... what if it <ate something dangerous>?" -> PUNCH WITH NO VOICE:
   a pure visual payoff (fire, explosion, someone knocked over), music cuts to silence, only SFX. Not a children's story, not a
   history lecture; the ending must be odd/अटपटा and visual. Offer the punch in the script and wait for OK.
2. HERO = a real rigged CC-BY animal/object (Objaverse/Sketchfab) with real skin texture, driven bone by bone
   (docstudio/elephant.py pattern: trunk/head/ears/tail poses + idle layer with ear fans, tail swish, breathing; NLA walk cycle).
   Hand-made boxes/procedural hulls are only for things no free model exists for.
3. PROPS = real US-recognizable CC models (Chevy pickup, gas pump, grill, gas can) normalised to real size with
   docstudio/prep_model.py; record every model in ASSETS/cc_models.json (+ fetch_cc_models.py) so later reels reuse them.
4. REAL FX = Mantaflow gas sim for fire/smoke (docstudio/fx_fire.py), liquid jets/drips as particles; swap to the ruined twin at the blast.
5. FRAMING = close: the hero fills the frame (18-30 mm, DOF f/4-8, handheld noise, impact kicks). No far/wide shots where the subject is small.
   Light: HDRI + sun + soft area fill from the camera side so faces/skin read.
6. TEST FIRST: render one frame of every shot, fix what looks fake (spray "like a stick", stains too big), only then the full render.

## FORMAT E (user, Dec 13 2026): "Over-engineered DIY hack" comedy — the user's favourite script style, save and reuse
Model: a reference reel (brother builds a fan-powered slipper machine because his sister ignores him).
- Line 1: an everyday relatable annoyance in 2nd person: "If your roommate sleeps through every alarm..." (show it).
- Lines 2-6: a fast deadpan recipe of cheap household parts, ~1 s per line, imperative verbs only ("Grab... Pop off... Stand... Tape..."),
  no science, each line = one part flying in and snapping on (snap SFX), camera reframes per step and pulls out as the rig grows.
- Escalate: "Make two. One on each side..." (overkill = the joke).
- "...and flip the switch." -> SILENT PUNCH: show the victim doing the bad habit one last time, the operator stands deadpan with the
  switch (cable visible from switch to machine), the machine hits in a rhythm (left-right-left), one 0.5 s crash zoom on the face, back wide.
- Last line answers line 1 ("Now he's up before the alarm.") and the LAST FRAME = the FIRST FRAME's framing with the problem solved -> loop.
- Harmless payoff (tickle, splash, confetti), never hitting a person.
- SCRIPT: shown to the user in HINDI (each line Hindi, English VO under it); the video itself in casual US English for a US audience.
- Look: photoreal real-life US locations (real bedroom/garage/kitchen), real-looking ORIGINAL people (never celebrity look-alikes or
  famous copyrighted characters), FactSphere on a T-shirt / poster / mug in the scene.
