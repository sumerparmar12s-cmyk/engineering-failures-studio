USER RULE (Dec 9 2026, said in another chat): once the script is final, do NOT stop to wait for approval of stills or previews. Keep working through to the final video; send previews as you go but do not wait. Only stop if something is truly blocked and needs a decision only the user can make.

# Spotlight Effect reel (cafe tray fall) - handoff
Skill: .claude/skills/realistic-3d-reel. Setup: `bash tools3d/setup3d.sh` (then `ln -sfn <repo> /home/user/engineering-failures-studio` if the repo is elsewhere).
Reference notes: reels/lakeboat/ref_notes.md (ref video itself is not committed).
Done:
- script.md: user's Hindi (source of truth) + final US English narration (user said "Ok"; "glanced" line kept).
- VO: Kokoro am_michael SPEED=1.18 -> vo/vo.mp3 (57.5 s), word times vo/vo.mp3.words.json, vo/sentences.txt
  (`SPEED=1.18 python3 multi_vo.py`, transcribe.py, `python3 fix_words.py .`).
- comp/cafe.py (room, CC0 props, lights, mug/plate/tray/laptop/phone, MakeHuman person(), Pose.aim/sit, ground_rig),
  comp/people.py (lead, girl, guy, kid + seat()), comp/keystill.py (SHOT=fall|wide).
- stills/key_fall.png (Cycles 64 spp, 1080x1920, ~5.5 min on 4 CPUs) - sent to the user, waiting for OK.
Next (after OK):
1. Shot list on VO times (sentences.txt). Hybrid plan: still-per-shot renders at 100% + 2D camera moves, plus true animated
   shots for the slip (slow-mo, items flying, ~3 s), girl/guy/kid thought bubbles (their own worry: interview card, car bill, hair).
2. Add background patrons, face expressions (shock), fix tray visibility, splash shape.
3. SFX: cafe chatter bed (low), footsteps, slip squeak, crash/ceramic break, whoosh, stamp; mix under VO, -14 LUFS.
4. Captions per STYLE_LIBRARY, encode per reels/lock/comp/edit.py, deliver out/Spotlight.mp4.

## USER RULE (Dec 9 2026) - "पूरा professional, कोई गलती नहीं दिखनी चाहिए"
- Full real animation for every shot (no still + 2D zoom shortcut).
- Zero visible mistakes: no body inside tables/chairs (key still had the seated man sunk into chair/table), no floating feet,
  no clipping hands/props. Run a mesh-intersection check per shot (BVH overlap of people vs furniture) + contact-sheet review.
- Workflow agreed to propose: low-res animatic for approval first, then final render (Kaggle GPU if the user gives a token).
