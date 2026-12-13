# Lake Peigneur reel — production plan (22.0 s, 1080x1920)

## Design sheet
- Lake: muddy green-brown water, shore of grass and bald cypress, partly cloudy HDRI. Vortex = numpy polar mesh (comp/scene.py Lake):
  funnel depth 48 m (Rc 55 m), throat, advected spiral foam (vertex attribute) + shader noise breakup, wind ripples.
- Barges: 59 x 10.7 x 3.7 m steel hopper barges, rusty paint, raked ends, FACTSPHERE 102 stencil (channel watermark, in 4 shots).
- Rig: steel platform + CC-BY derrick + doghouse, engine skid, pipe rack, spinning kelly. Tug: CC-BY model.
- Salt mine: room-and-pillar, 20 m rooms, grey-white banded salt, floodlights, loader. Shaft: cage with grating floor, 5 MPFB miners with hard hats.

## Animation timeline / shots
| t (s) | shot | fps | action |
|---|---|---|---|
| 0.00-2.75 | hook | 30 | barge slides down the funnel slope and tips into the throat, spray |
| 2.75-3.15 | rewind | - | hook frames reversed, desaturated |
| 3.15-7.00 | calm | 15 | lake before: rig drilling, tug, barges; slow push |
| 7.00-10.20 | mine | 30 | bit through the roof (7.73), torrent (8.5), flood spreads |
| 10.20-12.00 | form | 15 | aerial: whirlpool forms around the rig |
| 12.00-15.15 | lift | 15 | looking up the shaft: cage of miners rises to daylight |
| 15.15-17.85 | down | 30 | aerial: rig slides in and tips, barges circle down |
| 17.85-22.00 | pop | 30 | refilled lake: barge bursts up (19.18), slaps down (20.25) |

## Camera / lighting
Hook low-high 3/4 into the throat (22 mm); aerials 28-30 mm; mine floor-level 22 mm; shaft 16 mm up; pop 28 mm at water level.
Daylight sun 4.2 + HDRI; mine: 5 point floods + big area fill; shaft: daylight area at the top + fill under the cage + cap lamps.

## SFX / music cue sheet (comp/sound.py)
Water roar + sub drop + groan/tear at 0; rewind 2.72; drill hum 3.15-7; crunch 7.70; geyser/gush 8.5; roar 10.2; winch 12.0;
roar + metal tear 15.15-17.8; riser 18.5, geyser + splash 19.18, big splash/thud/boom 20.25. Music: original pads + heartbeat, ducked ~21 dB.

## Captions
TEXT RULE Dec 13: one small white line with a thin black outline at the bottom (y 1590), spoken words only.
