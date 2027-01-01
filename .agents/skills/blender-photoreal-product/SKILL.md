---
name: blender-photoreal-product
description: Photorealistic 3D render pipeline for Aura, any subject (product, drink, vehicle, room, city, nature, character, space scene, short film). Use whenever Aura asks for a 3D render video of any topic — realistic is the default, the word photorealistic is not required — or rejects a render as fake, poster-like or not photorealistic. Only an explicit stylized/cartoon/poster request leaves this mode. Applies the 7-step realism protocol (Truth, Scale, Texture, Light, Wear, Camera, Check) in Blender or Three.js. Overrides generic motion/kinetic-typography defaults for that job. Subject comes from the brief only; no brand or product (Kamolon included) is assumed.
---

# Blender Photoreal Product

Goal: a frame that could pass as a photograph of the brief's subject beside
Aura's references. Code running, object count, FLIP presence, or a contact
sheet existing is not success. The image is the deliverable.

The subject is whatever the brief names: a drink, a car, a room, a city, a
character, a black hole. Examples below (glass, steam, cafe set) are the
drink case only; translate each rule to the actual subject, never import a
previous project's product, brand or set into a new job.

## 7-step realism protocol (mandatory, in order)

"Make it realistic" never works. Run these steps one at a time, look at the
result before the next step, and record each step's output in the handover.
Adapted 2027-01-01 from a public 7-step method; wording is ours.

1. **Truth.** Before any code: write how the real subject works and looks,
   the 5 details people notice first, and the mistakes that make it look
   fake. Build with those details; the fake-mistake list becomes QA checks.
   (Drink: meniscus, condensation, steam curling not coning. Car: panel
   gaps, tire contact patch, glass reflections.)
2. **Scale.** Make the subject feel its real size: one familiar small
   object beside it (spoon, hand, doorway, ship), real meters, slow pass-by
   movement. Wrong scale reads fake instantly.
3. **Texture.** No flat colors anywhere. Layered variation on every
   surface: large patches, fine detail, color and roughness/shine changes.
   PBR maps or layered noise; a single Principled color fails.
4. **Light.** One main light source (sun, window, lamp, fire, the ring).
   Everything is lit from there with correct shadows; sides facing away
   stay dark. Fill/rim only supports the main light, never competes.
5. **Wear.** Used, not showroom-new: scratches, dirt, stains, burns or
   condensation where they would really happen, plus one imperfect part.
   Pristine CG surfaces are the loudest fake signal after flat color.
6. **Camera.** Film it like a real camera: slow heavy movement, chosen
   focal length, soft glow/bloom on the brightest parts, film color grade,
   slight grain, darker corners (vignette), depth of field, motion blur.
7. **Check.** Blind review of the actual frame: "film critic" pass listing
   the 3 most fake-looking things, fix the worst first, re-render the same
   camera. Repeat 3-4 rounds or until the QA rubric passes. Never judge
   from the prompt, code or object count.

Steps 3, 4 and 7 are enforced by the rules below; steps 1, 2, 5 and 6 must
appear explicitly in the plan, or the plan is incomplete.

## Non-negotiable mode rules

- Photoreal mode is separate from stylized motion mode. No giant typography,
  measurement text, flat color backdrop, hard horizon line, or poster layout
  unless Aura explicitly asks for that exact element in this job.
- Product fills roughly 75-85% of frame height in hero shots. Camera is a
  product camera (about 50-85 mm), not a wide scene camera.
- Real environment matching the subject (cafe, street, room, studio...) with depth, practical lights/bokeh,
  counter surface, contact shadow. Empty color void fails.
- Real scale in meters, wall thickness, bevels, component list. No primitive
  collage: every visible part has a reason, thickness, edge treatment.
- Materials are PBR with variation: roughness maps/noise, bump, fingerprints
  or condensation where plausible, subsurface for fruit/liquid, transmission
  + IOR + volume absorption for glass/liquid. Flat Principled color fails.
- Lighting is a rig, not one spot: large soft key, strip/rim for glass and
  metal edges, fill/bounce cards, warm practicals, HDRI only as reflection
  support at low strength.
- Closed-loop lookdev is mandatory. The generic token rules (one QA pass,
  one contact sheet, never re-render) do NOT apply to photoreal lookdev.
  Token saving here means low-res/cropped tests and staged skill loading,
  never skipping visual correction.

## Staged skill loading

No skill-count limit (Aura, 2026-12-31): use as many skills as the job
needs, but load staged by production step, never all at once, and never
two conflicting skills in the same stage. State stages in the plan.

| Stage | Load | Output gate |
|---|---|---|
| 1 Reference + blockout | blender-core, blender-hardsurface-modeling, blender-camera-framing | clay frame: proportions, framing, no floating/interpenetration |
| 2 Set + materials | blender-pbr-materials, blender-lighting-lookdev | material swatches + set frame |
| 3 Simulation | blender-simulation, blender-core | pour/steam test strip, flow starts at source lip |
| 4 Lookdev | blender-lighting-lookdev, blender-rendering, blender-compositing | hero frame vs reference, blind review |
| 5 Animation/render | blender-camera-framing, blender-rendering, colab-operator | Gate contact sheet, then full render only after Aura approval |

## Workflow

1. **Reference decomposition.** From Aura's references extract: camera height
   and focal feel, key light direction/size, background depth and palette,
   material cues (glass tint, metal finish, liquid color/viscosity), steam
   behavior, framing percentage. References are inspiration for level, not
   compositions to copy unless Aura says copy.
2. **Component list.** List every part of THIS subject with real dimensions
   before modeling, plus the scale-reference object (step 2) and wear marks
   (step 5). Example only, drink case: body, wall, lid, knob, handle,
   spout, stream, splash, fruit, counter, practicals. Missing part =
   missing realism.
3. **Blockout/clay.** Render one clay frame at final camera. Check product
   percentage, silhouette, floating parts, interpenetration, text/object
   collisions. Fix geometry before materials.
4. **Set dressing.** Build environment geometry: counter with PBR texture,
   defocused shelves/bottles/espresso silhouettes, warm practical lights.
   Background must have depth gradient, never one flat color.
5. **Materials.** Use `scripts/photoreal_kit.py` presets as the floor, then
   tune per reference. Prefer CC0 PBR/HDRI assets (see
   `references/assets-cc0.md + references/library-index.md`) over procedural flat color. Record asset
   source + license in the project handover.
6. **Lighting rig.** Use kit rigs: `cafe_window` (window-light example), `studio_softbox`,
   `backlit_steam`. Check glass edge highlights, metal strip reflections,
   contact shadow, caustic hint, exposure histogram (no large clipped
   whites except practicals, no crushed product shadows).
7. **Simulation.** Liquid must originate at the source lip, keep continuous
   thickness for its viscosity (puree/syrup thicker and slower than water),
   splash/ripple/meniscus at impact, stay inside the vessel. Ingredients
   obey the vessel interior. Steam is volumetric or layered noise with
   backlight, never a white cone.
8. **Hero frame gate.** Render ONE hardest frame (the subject's hardest
   interaction: pour + glass + steam, reflections + motion, face + hands)
   at final framing. Score it with `references/qa-rubric.md`. Blind review:
   judge the image without the prompt; list the top 3 visible flaws; fix;
   re-render the SAME camera. Repeat until rubric pass or Aura decides.
   No chapter/Gate/full render before Aura approves the hero frame.
9. **Animation.** Only after hero approval: varied camera/animation per
   section, voiceover sync, SFX, master rules in AGENTS.md. Preserve every
   earlier variant; never overwrite a version Aura may still pick.

## Render settings floor (Cycles)

- AgX view transform, look None or Punchy only if reference demands.
- Hero: 192-256 samples adaptive (threshold ~0.01-0.03), OIDN denoise.
- Light paths: total 12, diffuse 4, glossy 8, transmission 12,
  transparent 16, volume 4. Caustics: reflective + refractive on,
  shadow caustics on glass/liquid casters where supported.
- Depth of field on hero camera (about f/2.8-f/5.6 by reference), focus on
  product front third.
- Motion blur on animated pours; clamp indirect only if fireflies persist.
- Local CPU is for low-res lookdev only. Final hero/Gate/full render on
  Colab T4 via colab-operator. Kaggle is forbidden (AGENTS.md).

## Film / scene work (subject is a scene, not a product)

Same 7 steps, applied per shot, plus directing rules:

- **Shot list first.** Every shot: duration, camera angle/movement, action,
  main light source, what changes. No shot list, no production.
- **Hero frame per location/shot type**, hardest shot tested first; the
  gate rule applies to each new location, not just the first frame.
- **Continuity lock.** Character look/costume, props, light direction,
  time of day, weather/atmosphere stay identical across shots. Write them
  in the handover; a drifting detail breaks the film illusion.
- **Environment depth.** Foreground/midground/background layers, practical
  lights, atmosphere (fog, dust, steam, haze). Empty void fails, same as
  flat backdrop in product work.
- **Real physics and weight.** Gravity, contact shadows, feet/wheels
  planted, liquid/cloth/hair behavior, camera inertia. Floating or
  weightless motion reads as a game, not a film.
- **Camera language.** Slow heavy moves, focus pulls, depth of field,
  motivated cuts. No sudden game-camera pans or orbit-for-orbit's-sake.
- **One grade, planned sound.** Single color grade across all shots;
  ambience + action sounds + music planned with the shot list, not added
  after render.
- Characters: reference-based proportions, skin/cloth PBR variation, no
  plastic mannequin look; if a believable human is beyond the route, say
  so before rendering and propose the strongest alternative framing
  (silhouette, over-shoulder, hands, distance) instead of shipping fake.

## Failure language

If the frame still reads as illustration/poster, say so plainly, name the
top flaws from the rubric, and iterate. Never present a retouch list as
photorealism, never ask Aura to approve a full render from a failed hero.


## CC0 library (mandatory for photoreal jobs)

Before modeling, fetch the pinned library (8 HDRI, 12 PBR texture sets,
28 models; CC0, ~190 MB at 2K) and use it: real PBR counter/wall,
HDRI reflections, scanned set models. Procedural flat color is fallback
only when the library cannot be fetched, and must be reported as such.

```bash
python3 .agents/skills/blender-photoreal-product/scripts/fetch_cc0_assets.py --dest assets/cc0 --res 2k
```

Kit loaders: `pk.pbr_material`, `pk.hdri_world`, `pk.append_model`.
Catalog: references/library-index.md. Binaries stay out of git.


## Hero product modeling

Do not guess product proportions in code. With a reference photo, use
the image-to-3D base-mesh pipeline (references/image-to-3d.md):
Hunyuan3D 2.0 shape-only on Colab, Blender cleanup, kit materials,
clay silhouette gate vs the reference before lookdev.
