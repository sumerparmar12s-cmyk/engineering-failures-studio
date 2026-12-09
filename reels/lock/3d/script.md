# How a key opens a lock (3D X-ray, format B)

Pin-tumbler lock, self-made Blender scene (comp/lock3d.py), EEVEE on a Kaggle GPU. ~28 s, voice + light SFX, no music.
Story engine: 4-step dopamine loop (see STYLE_LIBRARY.md), kept light for a calm how-it-works short.

| Loop | Stakes | Big question | Head fake (A -> B) | Re-hook |
|---|---|---|---|---|
| 1 | five cuts; miss one by half a millimetre and the door stays locked | how can a cut that small matter? | - | pins block the plug |
| 2 | the plug can't turn (red pins across the line) | what does the key do? | A: the key forces the lock -> B: it isn't strong, it's exact | the line |
| 3 | every pin pair splits on the line (line turns green) | will it turn? | - | payoff: plug turns, unlocked |

## Narration (final)

Your key has five cuts, each a different depth. Miss one by half a millimetre, and this door stays locked.

Inside, five pairs of pins sit in a row, pushed down by springs.

The top pins reach down into the plug, so it can't turn.

As the key slides in, it lifts every pin.

But the key isn't strong. It's exact.

Each bottom pin is cut to match its depth, so every pair splits right on this line.

Now nothing crosses it. The plug turns... and the lock opens.

## Claim check
- Pin-tumbler: key pins + driver pins + springs; the correct key lifts each key pin so its top sits on the shear line between plug and housing; drivers stay in the housing, so the plug can rotate. Standard textbook mechanism.
