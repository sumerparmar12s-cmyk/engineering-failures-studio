# QC — Great Molasses Flood reel (per-shot reports)
Checks per shot: animation reads (running / rupture / destruction), hand contact (numeric, skin gap within +4 mm / -6 mm, 0 deep verts),
artifacts, text overlap, VO match, SFX sync. Renders: 40 % / 12 spp Cycles, upscaled to 1080x1920.

| Shot | Video time | Animation check | Contact QA (measured) | Result |
|---|---|---|---|---|
| front (cold open) | 0-1.45, 4.0-5.65 | wave front rolls over parcel + cap toward lens | no contact | PASS (sample) |
| street | 1.45-4.0 | 3 people run, foot drift <= 2 cm, wave approaches | feet: drift <= 2 cm | PASS (sample) |
| map | 5.65-9.2 | zoom US -> MA -> Boston, pin + date card | - | PASS (sample) |
| tank | 9.2-12.6 | groan, rivets pop bottom-up f28-44, 4 plates curl open f46, wave out at 8 m/s | - | PASS: rupture reads clearly, no gaps/holes in tank |
| speed | 14.95-17.15 | camera tracks the front at ~35 mph; posts, cobbles and facades streak past (motion blur) | - | PASS; limit: wave top reads as a smooth blob (procedural, not a fluid sim) |
