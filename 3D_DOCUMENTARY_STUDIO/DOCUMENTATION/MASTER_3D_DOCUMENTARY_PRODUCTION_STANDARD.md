# MASTER 3D DOCUMENTARY PRODUCTION STANDARD
Permanent studio standard (saved Dec 10 2026, from the owner's instruction). Applies automatically to EVERY documentary video
and reel, not only Centralia. Read this file + the five MASTER guides before planning any video. Do not ask the owner to repeat it.

Companion guides (same folder):
- MASTER_CHARACTER_ANIMATION_GUIDE.md: characters, faces, hands, body motion
- MASTER_OBJECT_PHYSICS_GUIDE.md: objects, physics, simulation, materials
- MASTER_CAMERA_AND_LIGHTING_GUIDE.md: camera direction, lighting, colour
- MASTER_SOUND_DESIGN_GUIDE.md: SFX, voice, music, mix
- MASTER_QUALITY_CONTROL_GUIDE.md: per-shot approval and reports
- MASTER_PRODUCTION_GUIDE.md: where every asset and script is and how to run it

Goal: highly realistic, professionally directed 3D documentaries made in Blender. They must not look like a basic animation, a slideshow,
a video game or a set of static AI images. AI may be used for voiceover, assistance, music and other permitted tasks. Environments,
characters, object animation, camera, simulation and rendering are made with 3D tools, mainly Blender.

---

## PART 1: Story-based production (the most important rule)
Every object, character, movement, facial expression, physical reaction, sound, camera move, lighting decision and animation must come
from the actual script and the exact situation in the story. Never apply a generic animation without understanding the scene.

Before creating a video:
1. Read the complete script carefully.
2. Understand the meaning of every sentence.
3. Identify every visible character and object.
4. Understand what each one is doing.
5. Identify the physical environment.
6. Identify the emotional situation.
7. Divide the script into scenes and shots.
8. Make a detailed visual and audio plan.
9. Decide exactly what moves, when, how and why.
10. Produce the animation from that plan.

Rules:
- No unnecessary movement, nothing moving at random.
- Never reuse the same animation for different situations.
- Every movement needs a clear physical or storytelling reason.

## PART 2: Character appearance
**A. Body proportions.** Age-appropriate proportions: head, neck, shoulders, chest/waist, arms/legs, hands/feet, anatomy, muscle and body shape.
A child must look like a real child, not a small adult.

**B. Skin.** Never one flat colour over the whole body.
- Use natural tone variation, subsurface scattering, realistic roughness and fine texture.
- Show pores where the camera is close enough.
- Vary the tone around the cheeks, nose, ears and lips, with correct highlights and shadows.
- No plastic, rubber, wax or overly shiny skin. No orange, red, pink or oversaturated skin.
- Make a neutral daylight reference render to approve the base skin, then test the character under every important lighting setup.
- Firelight is local warm light; it must not turn the whole character orange.
- Keep the same skin colour in every shot.

**C. Face.** Believable forehead, cheeks, jaw, nose and nostrils, ear placement, eye size and spacing, eyebrows, lips, teeth and mouth.
The facial identity stays the same through the whole video.

**D. Eyes and eyelids.**
- Natural blinks, eye direction, pupil movement and focus changes, eyelids opening and closing.
- Eyes track the objects they react to, with small eye movements during reactions.
- Eyes look at the actual object or person. No fixed stare, no cross-eyes, no random movement.

**E. Hair.** Realistic hair material or grooming: hairline, density, direction, colour, movement, eyebrows and secondary motion. No plastic hair.

**F. Expressions, chosen by the story.** Neutral, curiosity, surprise, fear, confusion, concentration, pain, physical effort, relief, sadness, determination.
- Use an expression only when the story justifies it.
- Use facial rigs or shape keys and smooth transitions.
- Do not hold one expression for the whole video. No cartoon exaggeration unless the style asks for it.

**G. Mouth and lips.**
- Keep lip shape and colour consistent, with no unnecessary mouth movement.
- Move the jaw only when needed, and lip-sync only when the character actually speaks.
- No distorted teeth or mouth.

## PART 3: Body, hand and finger animation
Every movement must be anatomically believable. Animate each relevant part on its own: pelvis, hips, spine, chest, shoulders, neck, head,
upper arms, elbows, forearms, wrists, palms, each finger, thighs, knees, lower legs, ankles, feet and toes.

**Fingers.** Each finger moves naturally; where the rig allows, control the proximal, middle and distal joints separately.

Grip sequence:
1. The hand approaches.
2. The palm aligns with the object's shape.
3. The fingers start closing.
4. The thumb moves to oppose them.
5. The fingers wrap around.
6. The wrist adjusts.
7. The grip stabilises.
8. The forearm and shoulder react to the force.

No fingers inside objects, no fingers moving as one rigid block. Use hand-object contact and constraints.

**Walking.**
- Correct foot contact, heel to toe, and weight transfer.
- Knee bend, hip and pelvis motion, slight shoulder counter-rotation and opposite arm swing.
- Head stabilisation, correct speed, and correct acceleration and stopping.
- No sliding, floating or mechanical feet.

**Running.** Stride length, foot impact, leg recovery, arm swing, body lean, balance, weight transfer, and visible breathing where it shows.

**Falling.** Believable gravity and momentum:
- loss of balance and the body's reaction;
- centre-of-gravity shift;
- arm, leg, head and neck response;
- natural rotation and acceleration;
- contact, then follow-through after impact.

Never a rigid vertical drop.

**Other actions.** Jump, turn, sit, stand up, reach, pull, push, hold, throw, climb, hang, carry and react to impact.
Each one is adapted to the body, the object and the situation.

## PART 4: Every object has story-based animation
For every visible object, decide whether it should:
- move, stay still, rotate or vibrate;
- fall, break, bend or swing;
- react to impact, wind, gravity, water or fire;
- interact with another object.

Examples:
- **Trees and grass:** respond to wind, weight and contact.
- **Cars:** wheels turn, the suspension reacts, and braking shifts the weight.
- **Machines:** move by their real mechanisms.
- **Doors:** hinge weight and contact.
- **Glass:** proper fragments and collisions.
- **Rocks:** gravity and collisions.
- **Water:** flow, splashes, drops and ripples.
- **Fire:** flames change shape and brightness naturally.
- **Smoke:** direction, density and speed follow the environment.
- **Clothes:** delayed follow-through.

Never animate things only to make the scene busy. Animate only what is physically and narratively justified.

## PART 5: Physics and environmental simulation
Use Blender systems where practical: rigid bodies, collision, cloth, particles, fluid, smoke and fire, wind, gravity, constraints and soft bodies.

Check collision accuracy, weight, friction, momentum, deformation, penetration, floating objects and stability.

If an effect is too expensive to simulate, use the best mix of animation, particles, procedural effects and compositing, without it looking fake.
Cache simulations before the final render.

## PART 6: Clothing, materials and textures
Skin, fabric, leather, metal, wood, soil, rock, concrete, coal, glass and water never share generic settings.
Use correct base colour, roughness, metallic, normal and bump maps, displacement where useful, SSS, texture scale and imperfections.
Clothes get natural folds and movement. Materials stay consistent between scenes. No excess gloss, saturation or smoothness.

## PART 7: Camera direction
Document every shot: position, height, lens, subject distance, framing, angle, focus target, DOF, movement direction and speed,
start and end, acceleration and deceleration, motion blur, and transition.

Techniques: tracking, dolly, orbit, crane, tilt, pan, macro close-up, wide establishing, over-the-shoulder, low angle, top-down and controlled hand-held.
No random camera moves and no unnecessary shake. The camera always supports the story and the action.

## PART 8: Lighting and colour
Lighting matches the time, place, weather and emotional tone.
Presets: daylight, sunset, night, underground tunnel, firelight, indoor, rain, fog, historical.
Control direction, size, intensity, shadow softness, ambient light, volumetrics, reflections, highlights and contrast.
Use one consistent colour-management workflow (AgX). Keep skin tones realistic. No heavy orange-and-teal, neon or oversaturation.

## PART 9: Sound design and audio direction
Sound follows what the viewer sees.
- **Walking:** footsteps on the right surface, on the exact contact frames.
- **Running:** faster steps, cloth movement and breathing.
- **Falling:** cracking ground, falling soil, air and impacts where justified.
- **Gripping:** contact sounds.
- **Trees:** wind in leaves, branches.
- **Machines:** engine, joints, scraping, impacts.
- **Fire:** crackle, occasional pops, fire ambience.
- **Water:** flow, splashes, drips.
- **Breaking:** material-specific cracks and debris.

For every sound, document:
- start and end time and duration;
- the visual action that triggers it;
- volume, spatial position and fades;
- how it relates to the voice and music.

No generic whoosh for every move, and no sound for events that are not on screen.

**Voice.** Natural, clear and professional. It matches the emotional tone, with deliberate pauses, emphasis and pacing.

**Music.** It follows a story progression: curiosity, suspense, danger, discovery, historical explanation, emotional conclusion.
It never overpowers the voice or key SFX. Licensed or original audio only.

**Mix starting points.**
- Music about 20-25 dB under the voice, ducked under narration.
- SFX clear but controlled.
- -14 to -16 LUFS integrated, true peak no higher than -1 dBTP.
- Adjust to the actual mix.

## PART 10: Scene-by-scene production (Centralia, approved ~40 s structure)
1. **Ground collapse, 0-4 s.**
   - The boy walks in a realistic backyard, with walk, feet, knees, hips, shoulders, arms, hands, fingers, head and eyes all animated.
   - The ground cracks and he notices the danger, then loses his balance and starts to fall.
   - Low tracking camera; footsteps, soil cracks and collapse sounds in sync.
2. **Root grip and rescue, 4-9 s.**
   - He falls and reaches for a tree root; his fingers close one by one, and the wrist, elbow, shoulder and body take the load.
   - His cousin reaches down, grips him and pulls him out, both with correct weight, contact and balance.
   - Close-ups, breathing, cloth and rescue sounds.
3. **Underground fire reveal, 9-17 s.** The camera moves through soil, rock and coal into the tunnel: burning seam, flames, smoke, embers and firelight.
   This is an illustrative reconstruction, not an exact mine survey.
4. **Origin and location, 17-24 s.** USA map, then Pennsylvania, then Centralia. The leading theory (burning trash in an abandoned strip-mine pit) is shown as a theory, not a certainty.
   Fire, smoke, dirt and the underground connection are animated.
5. **Failed control and town decline, 24-33 s.** Historically appropriate attempts to control the fire, with machines, soil and the underground fire.
   $663 million is shown as a 1983 estimate to extinguish, not money spent. The town empties gradually, without implying every building burned.
6. **Emotional ending, 33-40 s.** A composition like the opening: quiet, abandoned. Subtle grass movement, distant smoke, a restrained push-in.
   Music drops and the last image breathes.

## PART 11: Permanent reusable library
Character rigs, facial rigs, hand and finger controls, walk and run, fall and recovery, grab and interaction, cloth and hair setups, animals,
vehicles, mechanical systems, environment simulation presets, fire, smoke, water and particle presets, camera rigs, lighting setups,
materials and textures, graphics and map templates, SFX and audio presets, Python automation, render presets and QC checklists.

Do not create empty folders and call the library complete. Save real, working assets, and document what is created, tested and approved
(status table in MASTER_PRODUCTION_GUIDE.md).

## PART 12: Saving
- Everything lives in `3D_DOCUMENTARY_STUDIO/` in git, with backups in `BACKUPS/` plus git history.
- Commit and push, then verify the remote contents.
- Large caches (textures, simulation caches) are NOT in git: they are recorded in the manifest and restored with `fetch_assets.py`.
- After saving, report:
  - the exact paths;
  - the files created;
  - the assets actually saved;
  - the files tested;
  - what is still incomplete.
- Never claim a file is saved without verifying it.

## PART 13: Automatic workflow for every new script
1. Read and understand the whole script.
2. List every character, animal, vehicle, machine, object and environment.
3. Make a story-specific character and object design sheet.
4. Set appearance, skin and surface colour, materials, proportions and identity.
5. Define every movement and physical interaction.
6. Define facial expressions and emotional changes.
7. Write a shot-by-shot animation timeline.
8. Write a shot-by-shot camera plan.
9. Write a shot-by-shot lighting and colour plan.
10. Write a synced SFX and music cue sheet.
11. Build and test preview animations.
12. Fix visual and technical errors.
13. Render approved shots.
14. Assemble and do final QC.

Non-human subjects follow their own nature:
- animals use species anatomy;
- cars follow vehicle physics;
- machines follow their mechanisms;
- water behaves like a fluid;
- fire behaves like flame;
- trees react to wind and contact.

Never apply human rules to objects.

Template for steps 3-10: `reels/<name>/production_plan.md` (see MASTER_QUALITY_CONTROL_GUIDE.md for the layout).

## PART 14: Mandatory quality approval
Never approve a video from attractive stills alone. For every scene:
1. Render a preview.
2. Watch the full moving shot.
3. Inspect key frames.
4. Check anatomy.
5. Check skin and material colours.
6. Check expressions.
7. Check finger movement.
8. Check object interactions.
9. Check physics and collisions.
10. Check the camera.
11. Check lighting and shadows.
12. Check sound sync.
13. Fix errors.
14. Render a new preview.
15. Approve only when the scene passes.

Write a short report per shot: what works, what looks unnatural, what was corrected, what remains incomplete.
If an animation is not technically possible with the rig, hardware or software, say so, give the best practical alternative, and never simplify silently.

## Final instruction
The owner provides the story. Claude decides how every character, object, movement, expression, interaction, camera angle, light, colour,
sound and music cue works for that story.
- The script controls the animation.
- The physical world controls the movement.
- The emotional situation controls the face, camera and sound.

Goal: a consistent, professional, photorealistic 3D documentary studio that makes many high-quality videos efficiently without losing realism.

## Notes on how this standard combines with older rules (STYLE_LIBRARY.md)
- **Music.** Older reel rule was "no music". This standard (newer) asks for a story-based music progression, licensed or original only.
  Music is now used, kept 20-25 dB under the voice.
- Still in force from STYLE_LIBRARY.md:
  - shock hook in the first second, unique every video;
  - story shape (shock, mystery, explanation, escalation, ending that mirrors the first line);
  - caption pills in the safe zone, never overlapping;
  - no logos;
  - H.264 Main 4.1 at most 40 MB for reels;
  - US English.
