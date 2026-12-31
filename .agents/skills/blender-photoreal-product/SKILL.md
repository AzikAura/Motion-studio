---
name: blender-photoreal-product
description: Photorealistic Blender product and drink pipeline for Aura. Use whenever Aura asks for photorealistic, foto gercekci, realistic product/drink render, cafe product film, glass/liquid/steam realism, or rejects a render as poster-like or not photorealistic. Overrides generic motion/kinetic-typography defaults for that job.
---

# Blender Photoreal Product

Goal: a frame that could pass as a cafe product photograph beside Aura's
references. Code running, object count, FLIP presence, or a contact sheet
existing is not success. The image is the deliverable.

## Non-negotiable mode rules

- Photoreal mode is separate from stylized motion mode. No giant typography,
  measurement text, flat color backdrop, hard horizon line, or poster layout
  unless Aura explicitly asks for that exact element in this job.
- Product fills roughly 75-85% of frame height in hero shots. Camera is a
  product camera (about 50-85 mm), not a wide scene camera.
- Real environment: cafe or studio set with depth, practical lights/bokeh,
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
2. **Component list.** List every part with real dimensions before modeling
   (body, wall, lid, knob, handle, spout, jigger cones, stream, splash,
   fruit, mint, counter, shelves, bottles, practicals). Missing part =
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
6. **Lighting rig.** Use kit rigs: `cafe_window`, `studio_softbox`,
   `backlit_steam`. Check glass edge highlights, metal strip reflections,
   contact shadow, caustic hint, exposure histogram (no large clipped
   whites except practicals, no crushed product shadows).
7. **Simulation.** Liquid must originate at the source lip, keep continuous
   thickness for its viscosity (puree/syrup thicker and slower than water),
   splash/ripple/meniscus at impact, stay inside the vessel. Ingredients
   obey the vessel interior. Steam is volumetric or layered noise with
   backlight, never a white cone.
8. **Hero frame gate.** Render ONE hardest frame (pour + glass + steam)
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
