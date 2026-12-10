# MASTER Sound Design Guide
Read with MASTER_3D_DOCUMENTARY_PRODUCTION_STANDARD.md (Part 9).

## 1. Cue sheet (every project: `reels/<name>/production_plan.md`)
| # | start s | end s | triggering visual action (frame) | sound | source file | vol dB | pan | fade in/out | vs voice / music |
|---|---|---|---|---|---|---|---|---|---|

Rules:
- Every sound has an on-screen trigger, and the times come from the same timeline the animation uses (frame / 30).
- Footsteps land on the exact foot-contact frames, with a surface-specific sound (grass, gravel, wood).
- No generic whoosh on everything; whooshes only on real camera transitions.

## 2. Sources (in order)
1. `AUDIO_LIBRARY/sfx/*.flac`: 61 original synthesised SFX (own work, free to use).
2. Synthesise new ones: `AUDIO_LIBRARY/generators/*.py` (numpy; e.g. soil crack = filtered noise bursts, crumble = granular grains, fire crackle = random clicks over pink noise).
3. Field recordings: Internet Archive / radio aporee, **Public Domain Mark or CC0 only**, logged in `AUDIO_LIBRARY/recordings/LICENCES.md` and the project's CREDITS.md.
Never rip audio from videos, films or games.

## 3. Voice
- Kokoro `am_michael`, speed 1.15 (`AUDIO_LIBRARY/vo.py`). Per-line pauses (GAP) set by the emotion: longer before reveals.
- Numbers are spelled out for the TTS.
- Word timing comes from `.claude/skills/engineering-failures-video/scripts/transcribe.py`.

## 4. Music (new standard: used, story-driven)
- Cue progression by story beat: curiosity → suspense → danger → discovery → explanation → emotional conclusion; drop or thin it on the final image.
- Sources: original music generated in code (pads, low drones, pulses; numpy/sox) or CC0/public-domain tracks with the licence logged.
  No unlicensed music, and no AI music service that needs an account.
- Start about 20-25 dB under the voice and sidechain-duck it under narration.

## 5. Mix targets
- Voice peaks around -6 dBFS before mastering. SFX are clear but under the voice.
- Master: `loudnorm=I=-14:TP=-1.5:LRA=9` (target -14 to -16 LUFS, true peak ≤ -1 dBTP), 48 kHz, AAC 160k.
- Example implementation: `AUDIO_LIBRARY/sound_full.py`.
- Check: `ffmpeg -i out.mp4 -af ebur128=peak=true -f null -` → read the integrated LUFS and true peak.
