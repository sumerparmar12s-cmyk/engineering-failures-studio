# Engineering Failures Studio

This folder makes faceless, roughly ten-minute documentaries about engineering failures (bridges, ships, planes, dams, industrial accidents). Use the **engineering-failures-video** skill in `.claude/skills/` for all of it. The person using this folder may be a complete beginner: keep replies short, plain and friendly, ask before installing anything, and never ask them to create folders, edit files or sign up for accounts.

There are only three things the person will say. Map them like this:

## 1. "Follow SETUP.md"
Do what SETUP.md says. Stop when setup is OK.

## 2. "Make a documentary about <topic>"
Create `episodes/<short-topic-name>/` and use it as the project folder for this episode (run the skill's `scripts/setup.py` on it). Then run the skill's stages 2, 3 and 4 in one go, without stopping in between:
- research the official investigation report and plan the episode,
- find and download free footage, photos and figures yourself (Wikimedia Commons via `commons.py`, agency files, Internet Archive; no accounts), and write `CREDITS.md` and `inventory.md`,
- write the final ~10-minute narration around the files that actually arrived.

Finish with exactly this:
1. a one-paragraph summary of the episode and what footage you found,
2. the **voiceover text** in one clean block, ready to paste into ElevenLabs or to read aloud,
3. "When your voiceover is ready, drag the MP3 into this chat and say: Make the video."

If a fact needs the person's judgement (for example names of victims that are not in the official report), list it briefly after the voiceover text.

## 3. "Make the video" (with an MP3 attached or a file path)
Copy the MP3 to `episodes/<topic>/vo/vo.mp3`, then run the skill's stage 5 for that episode: word timing, shots, stills check (fix anything that looks wrong yourself), render and assemble the full 1080p video. Do not stop for a preview approval unless the person asks for one. Finish with the path to `out/final.mp4`, its length, and a ready-to-paste YouTube description with the credits from CREDITS.md.

If the person asks for changes after watching, edit that part and re-render only what changed.

## 4. A reference video (mp4) + "ऐसा 3D वीडियो बनाओ" / "Make a 3D reel like this"
Use the **realistic-3d-reel** skill in `.claude/skills/`. First run `bash tools3d/setup3d.sh`. Write an original story
(never copy the reference's story or trick), show one key 3D still, then animate, add real sounds, render and deliver.
Reply in short, simple US English (no Hindi). Commit and push after every milestone; keep `reels/<name>/NEXT.md` current.
To continue an unfinished reel in a new chat, the person says: "Continue reels/<name>" -> read its NEXT.md and carry on.

## 5. "Make a short reel about <topic>" / "15-18 second reel"
Follow `SHORT_REEL_STANDARD.md` exactly: 15-18 s (max 20 s), WHALE STANDARD 3D destruction hook, twist ending, no approval stops,
SEND THE SCRIPT FIRST and wait for OK, then build with no more stops and deliver out/final.mp4 with title/description/hashtags. Reply in simple Hindi. If no topic is given, pick a fresh one yourself.

## PERMANENT STUDIO STANDARD (all 3D videos and reels)
Before planning or building ANY 3D documentary video or reel, read and follow, without asking the person to repeat them:
`3D_DOCUMENTARY_STUDIO/DOCUMENTATION/MASTER_3D_DOCUMENTARY_PRODUCTION_STANDARD.md` and the five MASTER guides next to it
(character animation, object physics, camera and lighting, sound design, quality control), plus `MASTER_PRODUCTION_GUIDE.md`
(where the reusable assets, materials, templates, presets and scripts are). Re-use the studio library first; save new reusable,
tested assets back into `3D_DOCUMENTARY_STUDIO/` and update the guide's status table. Write `reels/<name>/production_plan.md`
(design sheet, animation timeline, camera, lighting, SFX/music cue sheet) and `reels/<name>/qc.md` (per-shot reports).
