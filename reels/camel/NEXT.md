# Camel reel: NEXT
Status (Dec 12 2026): REALISTIC rebuild (user asked for realistic camel/farm/US setting, Coke name, FactSphere in-scene).
- Realistic scene: comp/rscene.py (shots drink hump trough xray vend fire), camel comp/rcamel.py, farm comp/world.py.
- assets/camel_norm.blend made by comp/prep_camel.py from assets/camel_src.glb (download: Objaverse
  glbs/000-038? -> use object-paths.json.gz uid 306bbbfa962a4a7ab22b701f6458f96c). Labels: python3 comp/make_textures.py; comp/make_sign.py.
- CPU render: bash comp/render_real.sh [shots] (50 %, 20 spp) -> work/rfr/<shot>. log work/render_real.log
- GPU: Kaggle kernel sumersingh12/camel-reel-render renders fire vend xray at 100 % from dataset camel-reel-blends
  (blends made with: rscene.py SHOT work/kaggle/data blend). Pull: kaggle kernels output sumersingh12/camel-reel-render -p work/kaggle/out,
  untar frames.tar into work/rfr/.
Then: python3 comp/sound.py; python3 comp/edit.py stills ...; python3 comp/edit.py video work/video.mp4; mux to out/final.mp4; QA; deliver (Hindi).

## Status 2026-12-12
DONE: all shots rendered on CPU, out/final.mp4 delivered (18 s). Kaggle kernel camel-reel-render never left QUEUED; ignore it.
