# CC0 asset sources (free, commercial)

Use these instead of procedural flat color. Download on demand into
`projects/<project>/assets/cc0/`; do not bloat the repo with unused packs.
Record source URL + license + date in the project handover for every asset
used in a delivered render.

## Poly Haven — https://polyhaven.com

HDRIs, PBR textures, models. All CC0, commercial use allowed, no
attribution required. Good picks for cafe product work:

- HDRI: indoor cafe/restaurant/studio HDRIs at 2K (4K only for hero
  reflections). Search: "cafe", "restaurant", "studio", "kitchen".
- Textures: wood counter, dark stone/marble, brushed metal, wall plaster.
  2K PBR sets (diffuse, roughness, normal, displacement if needed).
- Models: bottles, shelves, espresso machine silhouettes, cups, plants
  for set dressing (check poly count; background only).

API: https://api.polyhaven.com — file lists per asset; prefer direct
download in the Colab notebook so large files never enter git.

## ambientCG — https://ambientcg.com

Materials, HDRIs, models, decals. CC0 1.0, commercial use allowed
(license: https://docs.ambientcg.com/license/). Good picks: wood, stone,
metal, fabric, wall materials at 2K JPG PBR.

## Rules

- CC0 only by default. Any other license needs Aura's explicit approval
  and a license note in handover. Paid assets are forbidden.
- Prefer 2K textures; 4K+ only where camera is close (counter front).
- HDRI strength low (0.15-0.35): reflections, not key light.
- Project-supplied references (Aura photos, logo, voiceover) are not CC0;
  never redistribute them outside Aura's repo/deliverables.
- Official technical authority: Blender Manual (Principled BSDF,
  transmission/IOR, Cycles light paths/caustics, color management) and
  Blender Studio production lessons for lookdev discipline. Distill into
  checklists/presets; do not copy subscription text into the repo.
