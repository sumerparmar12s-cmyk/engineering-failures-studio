# NEXT — America Once Banned Christmas (reels/xmasban)

User said: build the whole video without asking, then send it. Reply in Hindi; video in US English.

Done: script.md, VO (vo/vo.mp3, lines.json, 55.2 s), characters (comp/people.py), production_plan.md, comp/room.py (hook/notice/end) + comp/art.py (notice.png).
In progress: hook test stills (work/t_hook) + measured QA (mugs, palms on the tree, foot drift).
To do (see production_plan.md shot list): village + schoolroom + crowd 3D (comp/village.py, comp/school.py), map (copy molasses maps/tiles),
graphics (law card, YOU'D THINK, rule card, counter, newspaper), edit.py, sound.py, full render, qc.md, CREDITS.md, deliver.
Render: `blender -b --python comp/room.py -- hook 0-95 work/hook 100 48` (resume-safe: delete old frames before re-render).
