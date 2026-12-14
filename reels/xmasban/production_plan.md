# America Once Banned Christmas — production plan

55 s vertical reel (1080x1920, 30 fps output), US English VO (Kokoro am_michael, opening cheer af_heart+am_adam+af_bella).
Look rule (user, after Molasses): **bright and colourful everywhere** — warm cream/red/green interiors, snow-white exteriors,
coloured clothes; per-shot luma check mean >= 0.38 and < 8 % pixels below 0.06. No dark, shadow-heavy shots.

## 1. Design sheet
| Item | Design |
|---|---|
| Living room (today) | herringbone floor, cream plaster walls, red wainscot, green front door with wreath, garland swags, window with snow + red neighbour house, red rug, table with red runner, cookies, candles |
| Tree | procedural: 5 displaced needle cones (2.15 m), 46 metallic ornaments (red/gold/blue/silver/magenta), 110 emissive multicolour bulbs in a spiral, gold star, red skirt, 4 wrapped presents |
| Family | dad red fisherman sweater, mom green suit, kid gold sweater + blue pants; coloured mugs (red/white/green) |
| Constable (1659) | brown suit, white falling-band collar, tall capotain hat with brass buckle, ankle boots, rolled notice |
| Notice | original PIL art: "BY ORDER OF THE GENERAL COURT · MASSACHUSETTS BAY · 1659 · NOTICE … FINE: 5 SHILLINGS" |
| Colonial village (1659) | snow, bright painted clapboard houses (red, mustard, teal), meeting house, Puritans in russet/green/blue |
| Schoolroom (1870) | warm wood, red stove, chalkboard "DEC 25", snowy window, kids at desks |

## 2. Shot list / animation timeline (times = VO, lines.json)
| # | t (s) | Shot | VO | Action |
|---|---|---|---|---|
| 1 | 0.0–3.0 | **hook** 3D, 30 fps | "Merry Christmas!" / "That'll be five shillings." | family toasts (f4–16); door bursts in f27 with snow; constable strides in (f14–47), shoves the tree (f43–52), tree crashes toward camera f74 on "shillings", ornaments bounce |
| 2 | 3.0–4.3 | **notice** 3D | (end of L1/L2 start) | hand slams the fine notice on the table, cookies jump; edit: red "BANNED" stamp |
| 3 | 4.3–7.4 | law card | "In 1659, in Massachusetts… the law." | 1659 parchment graphic, fine amount highlighted |
| 4 | 7.5–12.2 | village 3D | "America once banned Christmas… not who you'd think" | constable removes a wreath from a red door; Puritan seen from behind |
| 5 | 12.3–15.8 | map | "Massachusetts Bay Colony. May 1659." | US → Massachusetts → Boston, date card MAY 1659 |
| 6 | 15.8–21.9 | YOU'D THINK card + Puritans walking | "You'd think … cruel king. Nope. The Puritans" | crossed card, "NOPE." punch, Puritans walk to meeting house |
| 7 | 21.9–27.1 | Bible close-up | "Christmas wasn't in the Bible…" | "DEC 25 ?" card |
| 8 | 27.2–33.6 | wassail crowd | "Drinking, gambling, rowdy crowds…" | crowd with mugs at a door |
| 9 | 33.7–39.0 | rule card | "No day off. No feasting… five shillings" | three crossed icons + 5 coins drop (counter) |
| 10 | 39.0–41.0 | counter | "That ban lasted twenty-two years." | 1659 → 1681 counter, "22 YEARS" |
| 11 | 41.0–45.5 | schoolroom 3D | "Boston schools still held class… 1870" | kids at desks, DEC 25 chalkboard |
| 12 | 45.5–51.4 | newspaper | "Congress finally made Christmas a federal holiday" | original headline art 1870 |
| 13 | 51.4–55.2 | **end** 3D, 15 fps | "Say Merry Christmas… It's free now." | tree upright and lit, family cheers (mirrors the hook) |

Re-hooks: 0 s visual shock, 7.6 s "banned Christmas", 15.8 "You'd think", 27 "And back then?", 39 counter, 41 "even after it ended", 51.4 mirror ending.

## 3. Camera
- hook: 22 mm, hand-held noise 0.0025 rad, push-in on the toast, whip to the door at f26–36, follow to the tree, crash jolt at f74.
- notice: 40 mm, DOF f/3.5, low over the table.
- end: 22 mm slow pull-out.
- graphics: 2D punch-ins (edit ZOOM), no static frames longer than 2 s.

## 4. Lighting
Bright winter HDRI (snowy_park_01, 1.3) + low warm sun through the back window/door + big warm ceiling area (520 W) +
front fill (420 W) + tree glow; candles as small point lights. Exteriors: snowy_field / winter_sky HDRI, high sun.

## 5. SFX / music cue sheet
| t | Cue |
|---|---|
| 0.0 | room tone, soft fire crackle, light festive bells music bed (original, -22 dB under VO) |
| 0.3 | mug clinks at the toast |
| 0.9 | DOOR BANG (boom + hit + wood creak), wind gust whoosh + snow hiss; music cuts (record stop feel) |
| 1.0–1.6 | heavy boot steps (thud) on the wood floor |
| 1.7 | shove grunt-less push (whoosh2), branches rustle |
| 2.0–2.5 | tree crash (crunch + hit + sub_drop), glass ornaments shatter/tinkle (ding/pop layered), bounces |
| 3.1 | paper slam (hit + paper), cups rattle; 3.4 stamp "BANNED" (stamp + braam) |
| 7.6 | riser into "banned Christmas" |
| 12.3 | map whoosh, marker pop on Boston, typewriter for date card |
| 15.8 / 17.6 | record-scratch-like glitch on "Nope." |
| 21.9 | page turn (paper) |
| 27.2 | crowd bed (layered synth chatter), mug clinks |
| 33.7–38.9 | three stamps, coin clinks x5 (ding pitched) |
| 39 | clock tick counter |
| 41 | school bell, chalk taps |
| 45.5 | newspaper whoosh + shutter |
| 51.4 | warm swell, sleigh-bell music returns, cheer |
Loudness -14 LUFS integrated, true peak <= -1.5 dBTP.
