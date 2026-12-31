# CC0 library index — models, materials, HDRI, lights

Fetch once per environment (idempotent, pinned list, CC0 only):

```bash
python3 .agents/skills/blender-photoreal-product/scripts/fetch_cc0_assets.py \
    --dest assets/cc0 --res 2k
```

Library lives in `assets/cc0/` with `manifest.json` (source + license
per file). Binaries are NOT committed to git; the fetch script is the
library definition. On Colab, run the fetch in the notebook before
render. Record used assets in the project handover.

## HDRI (light + reflections) — `pk.hdri_world(path, strength, rot_z)`

| File | Use |
|---|---|
| comfy_cafe_2k.hdr | warm cafe hero reflections |
| medieval_cafe_2k.hdr | darker moody cafe |
| bush_restaurant_2k.hdr | restaurant interior |
| newman_cafeteria_2k.hdr | bright cafeteria daylight |
| brown_photostudio_02/04_2k.hdr | studio softbox product |
| colorful_studio_2k.hdr | colored gel studio |
| kiara_interior_2k.hdr | interior window light |

Strength 0.25-0.5 for reflections/fill; key light still from rig.

## PBR textures — `pk.pbr_material(name, folder, slug, scale)`

kitchen_wood, american_walnut_veneer, oak_veneer_01 (counters/tables),
marble_01, marble_tiles (stone counter), metal_plate (brushed metal
surfaces), brown_leather, rough_linen (fabric), clay_plaster,
brick_wall_04, interior_tiles, brushed_concrete (walls/floors).
Each set: Diffuse + Rough + nor_gl at 2K. Real texel scale: counter
top about 1 texture repeat per 0.6-1.0 m.

## Models — `pk.append_model(blend_path, names, loc, scale, rot_z)`

Tea/drink: tea_set_01, wine_bottles_01, brass_goblets,
vintage_electric_kettle, CoffeeCart_01.
Set: Shelf_01, wooden_display_shelves_01, standing_chalkboard_01,
bar_chair_round_01, WoodenTable_01, vintage_cabinet_01,
wooden_crate_01, wicker_basket_01.
Lights as props: hanging_industrial_lamp, modern_ceiling_lamp_01,
Lantern_01, lightbulb_01 (add emissive + point light inside).
Decor/food: ceramic_vase_01, brass_vase_01, wooden_bowl_01,
wooden_spoon, lemon, food_lime_01, food_apple_01,
food_pomegranate_01, bananas, calathea_orbifolia_01, fern_02.

Background models stay defocused and low saturation; hero product is
modeled to Aura's reference, never swapped for a library model unless
Aura approves. Magenta = missing texture: relink from library folder.

## Light rigs (kit presets)

- `pk.cafe_window_rig()` — warm softbox key, strip rim, top soft,
  fill card, black card.
- `pk.backlit_steam_rig()` — cafe rig + back area light through steam.
- `pk.area_light()`, `pk.bounce_card()` — build custom rigs; strip
  lights (narrow rectangle) are what make glass/metal read as real.
- Practicals: emissive bulbs in set + HDRI; keep below clipping.

## Material presets (kit)

glass, liquid, puree, brushed_steel, gold, wood_counter (procedural
fallback only — prefer PBR texture sets above), principled() base with
noise roughness/bump, SSS, transmission. Tune to reference; presets are
a floor, not a finish.
