# Crash at Crush — QC report (Dec 12 2026)

Final: `out/final.mp4` — 1080x1920, H.264 Main 4.1, AAC, 62.0 s, 36.8 MB, -14.0 LUFS integrated, true peak -1.6 dBTP.
Render: Cycles CPU, 40 % / 10 spp + denoise, all 13 shots (`comp/render_all.sh`), no Tracebacks.

| Shot | Frames | Checks | Result |
|---|---|---|---|
| smash (hook) | 114 | frame 0 already shows engines meeting (FI=3); flash + IMP1 sound synced at 0.10 s | OK |
| boom | 55 | boiler burst, smoke, debris | OK |
| crowd | 73 | dense cheering crowd, 40,000 counter not over faces | OK |
| crushman | 52 | camera closer; name cards above head | OK |
| plan | 71 | No.999 / No.1001 tags + arrows clear of engines | OK |
| town | 106 | tents, booths, jail, CRUSH sign; POP card above sign | OK |
| warn | 96 | engineer warning, Crush moved aside, nobody blocks | OK |
| wave | 36 | hat in hand: brim-palm ~4 cm at grab, centre-palm 0.17 m through f10-f34 (geo_center + post-bake fix) | OK |
| jump | 39 | jump_land_f 34.5, land_ankle_dz 0.6 mm, camera tracks landing | OK |
| charge | 56 | trains move, MPH counter 6->45 | OK |
| rain | 78 | debris rain, beige-suited spectators in cover pose | OK |
| photo | 65 | eye_hand_mm 0.5, flying bolt, camera knocked over | OK |
| end | 139 | reared-up wreck, hat_palms_mm 0.0; telegrams FIRED/HIRED over blurred wreck | OK |
| map | 2D | luma lifted 0.30 -> 0.40/0.45, Texas border + pin + date card | OK |
| think card | 2D | was overflowing width; split lines, cross + NOPE inside frame | OK |

Look: all checked stills luma mean 0.40-0.71, near-black <= 5.4 %.
Captions: yellow pills, 2-3 words, never over faces/hands/cards (contact sheet every 0.75 s reviewed).
VO matches picture (contact sheet: each caption sits on its matching shot). Ending "A disaster... that sold tickets." mirrors line 1.
