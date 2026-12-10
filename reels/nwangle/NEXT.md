# Northwest Angle reel — fixing (wheels + text overlaps)

v1 delivered (out/NorthwestAngle.mp4). User feedback: wheels don't spin; text overlaps animation/other text.
Done in code:
- scene.py: truck parts were QUATERNION rotation mode -> euler wheel keys ignored. Now XYZ; plain hub caps cover the brand badge.
- edit.py: captions moved under the booth / call card, title replaces caption, labels moved off shapes, label padding 18,
  old-map lake kept above labels, smaller target rings, slice-shot camera lowered. geodata.py: filled TIGER square gap in the lake.
Running: `comp/render_wheels.sh` (detached, h1/h2/e1 -> work/fr2, writes work/fr2/DONE) and `comp/segs.sh` (map segments).
Then: `cp work/fr2/*.png work/fr/`, `bash comp/assemble.sh` (rebuilds S1/S3/S5 since old segs moved to work/seg_old), check, deliver.
