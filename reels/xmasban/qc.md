# QC — America Once Banned Christmas

Per-shot reports. Contacts measured in Blender (QAONLY=1), luma from rendered frames (pass: mean >= 0.38, < 8 % pixels below 0.06).

| Shot | Check | Measured | Result |
|---|---|---|---|
| hook | family mugs (skin gap) | dad -0.6, mom -0.6, kid -0.9 mm | PASS |
| hook | constable foot drift | L 0.002, R 0.002 m | PASS |
| hook | palms on tree needles f50-57 | -5.6..+3.2 mm | PASS |
| hook | luma | 0.69-0.74, 0 % dark | PASS |
| hook | animation | door bursts open, walk-in, shove, tree falls toward lens, 46 ornaments scatter/bounce | PASS (contact sheet) |
| notice | palm on paper | +2.0 mm | PASS |
| wreath | foot drift | L 0.002, R 0.0 m | PASS |
| wreath | hands on wreath | -1.0/-0.9 mm, then +1.4/+1.3 mm | PASS |
| puritans | foot drift | <= 4 mm (pur_f2 2 cm, background) | PASS |
| wassail | tankards in hand | -0.7..-1.5 mm | PASS |
| school | pupils' palms on desks | -0.4..0 mm | PASS |
| school | chalk tip on board | -0.8..+0.3 mm | PASS |
| audio | loudness | -13.9 LUFS, peak -1.5 dBFS | PASS |
| notice | luma | 0.61-0.63, 0 % dark | PASS |
| end | luma | 0.74-0.76, 0 % dark | PASS |
| wreath | luma | 0.49-0.57, <1 % dark | PASS |
| puritans | luma | 0.42-0.45, <1 % dark | PASS |
| wassail | luma | 0.40-0.42, <1 % dark | PASS |
| school | luma | 0.57-0.59, <1 % dark | PASS |

## Edit / caption overlap fixes (from stills at every caption)
- notice: BANNED stamp moved from y 820 to 600, so it no longer covers the notice text.
- wreath: captions moved to y 1500, below the hands and the wreath.
- paper: date pill moved to y 150, clear of the masthead.
- end: crop 1.18-1.24x to remove the empty ceiling; the whole family and the tree stay in frame.

## Final file (out/final.mp4)
- 1080x1920, 30 fps, H.264 Main 4.1, AAC 192k, 55.6 s, 34.7 MB (<= 40 MB): PASS
- Loudness -14.5 LUFS, true peak -2.1 dBTP: PASS
- 0.75 s contact sheet: VO and pictures in sync; SFX on the door bang (0.9 s), shove and tree crash, stamps, coins: PASS
