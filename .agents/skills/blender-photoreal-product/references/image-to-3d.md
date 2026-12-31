# Image-to-3D base model (hero product silhouette)

LLM agents model poorly from guessed numbers. For a hero product with a
reference photo, generate the base mesh from the photo, then clean and
re-material it in Blender. Researched 2026-12-31.

## Choice

1. **Hunyuan3D 2.0 shape-only** (Tencent) — best open geometry that fits
   Colab T4: shape stage ~6 GB VRAM. Skip the Paint/texture stage
   (16 GB+, and we assign our own glass/PBR materials anyway).
   License: Tencent Hunyuan Community License — commercial use allowed
   outside EU/UK/South Korea, separate license only above 1M monthly
   active users. Uzbekistan use is inside the territory. Record the
   license in the project handover.
   Repo: https://github.com/Tencent-Hunyuan/Hunyuan3D-2
2. **TripoSR** (MIT, ~6 GB) — fallback if Hunyuan fails to install;
   lower geometry quality, vertex colors only.
3. Not usable on T4: TRELLIS.2 (24 GB), Hunyuan3D 2.1 texture (29 GB),
   Stable Fast 3D (gated weights + revenue ceiling).

## Pipeline (Colab, via colab-operator)

1. Input: clean product photo, whole object visible, plain background
   if possible (remove background first). For Kamolon teapot:
   `projects/kamolon-choyi/referans-caydanlik.jpg (decode referans-caydanlik.jpg.b64 per ASSETS.md)`.
2. Run Hunyuan3D 2.0 shape-only, export GLB/OBJ. Transparent glass is
   hard for image-to-3D: expect a solid silhouette — that is fine, we
   only need correct proportions (body, spout, handle, lid).
3. Blender cleanup: import, scale to real size (teapot ~0.18 m wide),
   decimate/remesh to clean topology, separate lid if fused, delete
   interior junk, smooth shade with auto-smooth normals.
4. Rebuild what the mesh cannot give: inner wall (solidify), liquid
   volume inside, glass material from kit (transmission/IOR), gold lid
   material, condensation. Never ship the generated texture.
5. Clay gate: render clay frame, compare silhouette to reference
   photo, Aura approves before materials/lookdev.
6. If silhouette is wrong (spout/handle merged), regenerate with a
   different seed/view or fall back to measured lathe modeling; do not
   silently accept a wrong product shape.

## Rules

- Generated mesh is a starting silhouette, not a finished asset.
- No paid image-to-3D services; no uploading Aura's reference photos to
  third-party web services. Run open weights on Colab only.
- Keep the generated GLB in the project folder with license note.
