# QC report: The Exploding Whale

Final file: `out/final.mp4`
- 1080x1920, H.264 Main 4.1, 55.5 s, 35.2 MB.
- Loudness -14.1 LUFS, true peak -1.5 dBFS.

## Contact checks (QAONLY, Blender)

| Shot | Check | Value | Result |
|---|---|---|---|
| plunger | hands on handle L/R | -2.5 mm | PASS |
| crates | carry_L / carry_R | -0.4 / 1.1 mm | PASS |
| crates | hw1 foot drift | 0.004 / 0.001 m | PASS |
| crates | hw2 palm | 3.8 mm | PASS |
| beach | nose hold | -0.9 mm | PASS |
| end | hips L / R | -0.9 / -2.2 mm | PASS |
| lot | head hold L / R | -1.4 / -0.2 mm | PASS |
| lot | foot drift | 0 / 0 | PASS |

## Luma per shot (every 6th frame; target mean ≥ 0.38, dark < 8 %)

| Shot | Lowest mean | Highest dark share |
|---|---|---|
| after | 0.58 | 0.000 |
| beach | 0.59 | 0.000 |
| blast | 0.62 | 0.000 |
| crates | 0.57 | 0.000 |
| crush | 0.54 | 0.011 |
| end | 0.53 | 0.025 |
| lot | 0.50 | 0.065 |
| plunger | 0.52 | 0.010 |
| rain | 0.54 | 0.005 |
| truck | 0.60 | 0.004 |
| warn | 0.58 | 0.000 |

All shots PASS.

## Caption and overlay checks (edit stills at caption times)

- Stink lines covered the crowd. They were moved above the whale.
- At 40.3 s the red "UP TO 800 FT AWAY" card repeated the caption. The card was removed.
- On the end ad poster the caption touched the poster's border. CAP_Y for `end` was set to 1460, so it now clears the poster.
- All other captions clear faces, hands and text.

## Known minor issues (accepted)

- Flying gulls in `after` read as soft white blurs because of motion blur on the wings.
- The spout on the cartoon poster whale crosses the "A" of "A DEAL".
