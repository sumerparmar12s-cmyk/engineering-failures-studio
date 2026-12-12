# Ariane 5: killed by one number (French Guiana, 1996). Script FINAL (Dec 12 2026)
Hook style (HOOK LOG): **countdown + tiny culprit**: "Thirty-seven seconds after its engines lit, this rocket blew up. The killer? One number."
Destruction type: rocket tearing apart in mid-air (new). Voice: Kokoro am_michael 1.32x (comp/vo.py), 17.3 s.

| # | Line | Hindi |
|---|---|---|
| 1 | Thirty-seven seconds after its engines lit, this rocket blew up. The killer? One number. | इंजन चालू होने के 37 सेकंड बाद ये रॉकेट फट गया। कातिल? एक नंबर। |
| 2 | Rewind. Its very first flight. | पीछे चलो। इसकी सबसे पहली उड़ान। |
| 3 | Its computer stored a speed in a box too small. The number didn't fit. | इसके कंप्यूटर ने एक स्पीड को बहुत छोटे डिब्बे में रखा। नंबर उसमें फिट नहीं हुआ। |
| 4 | You'd think the backup would save it. Nope. Same code. | आप सोचेंगे बैकअप बचा लेगा। नहीं। वही कोड। |
| 5 | It swerved... and tore apart. | रॉकेट मुड़ा... और टूट कर बिखर गया। |
| 6 | And that number? It wasn't even needed after liftoff. | और वो नंबर? उड़ान के बाद उसकी ज़रूरत ही नहीं थी। |

## Claim check (2+ sources each)
- Ariane 5 maiden flight (V88/501), 4 June 1996, Kourou, French Guiana; failure ~37 s after main-engine ignition (= ~30 s after lift-off):
  ESA press release "Ariane 501 - Presentation of Inquiry Board report" (esa.int); Inquiry Board report, J. L. Lions, 19 July 1996; Wikipedia "Ariane flight V88".
- Cause: the horizontal-bias value (from horizontal velocity) overflowed in a 64-bit float -> 16-bit signed integer conversion (max 32,767), because
  Ariane 5's early trajectory gives much higher horizontal velocity than Ariane 4 (whose software was reused): Lions report; Wikipedia; SIAM summary (Clemson mirror).
- Backup inertial reference system ran the same software and had failed the same way 72 ms earlier: Lions report; Wikipedia.
- After the failure the nozzles swivelled to full deflection, the launcher veered, broke up from aerodynamic loads and self-destructed: Lions report; Wikipedia.
- The alignment function that overflowed "serves no purpose after lift-off" (kept running ~40 s, an Ariane 4 leftover): Lions report; Wikipedia.
- On-screen "BOX LIMIT: 32,767" = largest 16-bit signed integer (fact). The real overflowing value is not shown (unknown), only the limit and "ERROR".
