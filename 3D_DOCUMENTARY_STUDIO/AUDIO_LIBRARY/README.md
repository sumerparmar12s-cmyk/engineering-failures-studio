# Audio library
- `sfx/*.flac`: 61 original synthesised SFX (lossless). Licence: own work (no third-party audio).
- `generators/sfx_v2.py`, `generators/sfx_train.py`: numpy generators for more original SFX (`python3 sfx_v2.py OUTDIR`).
- `vo.py`: Kokoro am_michael voice-over from a script file (per-line pauses, number spelling). Model: Apache 2.0.
- `sound_full.py`: example full mix (SFX timeline + ducking + loudnorm -14 LUFS).
- `recordings/`: put any downloaded field recording here with a line in `recordings/LICENCES.md` (Public Domain Mark / CC0 only).
