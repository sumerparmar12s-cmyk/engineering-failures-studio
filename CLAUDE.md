# Engineering Failures Studio — video rules

Short documentary videos for **Facebook Reels**, in the style of the reference (animated maps + chibi characters + captions).
The owner writes scripts in Hindi; the video is narrated in **US English**.

## Must-follow rules (from the owner)
- **Length: 2:45–2:55. Never 3:00 or longer.** If a script would run long, shorten it: drop parts that aren't needed to tell the story.
- **Format:** 1080×1920 (9:16), 30 fps, Facebook Reels.
- **Safe zones:** nothing important in the top ~14% or bottom ~35% (Facebook UI). Captions at y≈1200.
- **No overlapping text.** Labels, tags, titles and captions must never sit on top of each other. Check stills before rendering.
- **Maps must be sharp.** No blurry upscaled maps, no fog/blur overlays on the map. Use high-res tiles (z15+) for any area the camera zooms into.
- **Colorful, lively visuals.** Brighter palette than the Alcatraz video: colored tags and labels, color-coded routes and highlights, vivid icons, richer map colors (greener land, bluer water), colorful backgrounds for stage scenes instead of plain paper everywhere. Keep it readable and consistent, not noisy.
- **Voice:** natural US English male documentary narrator (Kokoro `am_michael`), no long pauses, pacing varied by section; translate the Hindi script naturally (not word-for-word).
- **Series of ~1-minute parts (default for every video):** split the ~2:50 video into **3 parts of about 1:00–1:10 each** (4 parts if the video is longer). Plan the script for it: each part ends on a natural cliffhanger/question and is cut at a sentence gap. Deliver the parts + the full video.
  - Part 1 starts with the script's own hook + a "PART 1" badge (first ~3 s).
  - Parts 2+ start with a "PART n" badge + a **new strong, factual hook from that part's content**, then a short recap ("Previously: … Part 1 is on my account."). Say **"my account"**, never "my profile" (posted on Facebook and YouTube).
  - Every part ends with a short follow card: "Part n is coming next. Follow, so you don't miss it." / last part: "Follow for more true stories like this." No engagement bait (no "comment/like/share/tag").
  - Give a separate title for each part.
- **Follow/subscribe end card (every video):** last ~3–4 s, voice: "If you enjoyed this, follow on Instagram and Facebook, and subscribe on YouTube, for the next episode." On screen: Instagram, Facebook and YouTube **logos** (no handle/name). No engagement bait (no comment/like/share/tag asks).
- **3D city/country-growth style (reference: "Jodhpur kaise bada"):** real terrain (elevation tiles) + satellite texture, dense detailed buildings (roofs, windows, trees, roads), construction animations (floor by floor, cranes), cinematic drone camera, haze/sun. Plain boxes on flat sand is NOT good enough.
- **Clips:** when asked to split, cut at sentence gaps into ~30 s parts, **no "Part 1/2" text** on the clips.
- Deliver a compressed copy of the full video too (≈30–40 MB), the full render is too big to download.
- Titles/hashtags for Facebook: short, emoji ok, factual, no clickbait, no violent wording, 5 hashtags.

## Pipeline (see alcatraz-escape/ for a full example)
1. `script-en.md` (English narration) + storyboard.
2. Voice: kokoro-onnx → trim/squeeze pauses → EQ/compress/loudnorm (-16 LUFS).
3. faster-whisper word timings → `align.py` → `words.json`, `captions.json`.
4. Assets: SD-Turbo (3D clay/chibi style, white bg) + rembg cut-outs; maps from Esri World Imagery + Light Gray Canvas (water mask → parchment style).
5. Remotion project (`video/src`): every visual and SFX cued to a spoken word via `w(phrase, paragraph)`.
6. Render with `npx remotion render`, check contact sheet of stills, then compress + split.
