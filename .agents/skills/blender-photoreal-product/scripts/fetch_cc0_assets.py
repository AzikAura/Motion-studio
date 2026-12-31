#!/usr/bin/env python3
"""Download the pinned CC0 asset library from Poly Haven.

All assets are CC0 (commercial use, no attribution required).
Source: https://polyhaven.com  License: https://polyhaven.com/license

Usage:
  python3 fetch_cc0_assets.py [--dest assets/cc0] [--res 2k]

Downloads only the maps the photoreal kit needs (Diffuse/Rough/nor_gl
for textures, HDRI for environment, .blend for set models) and writes
manifest.json with source + license for every file. Idempotent: existing
files with matching size are skipped. Never fetches arbitrary URLs or
logos; the asset list below is pinned and audited.
"""
import argparse
import json
import os
import sys
import urllib.request

API = "https://api.polyhaven.com/files/{slug}"
UA = {"User-Agent": "MotionStudio-photoreal/1.0"}

# slug -> (kind, maps) ; kind: hdri | texture | model
ASSETS = {
    # --- HDRI environments (light + reflections) ---
    "comfy_cafe": ("hdri", None),                 # warm cafe
    "medieval_cafe": ("hdri", None),              # darker cafe alt
    "bush_restaurant": ("hdri", None),            # restaurant
    "newman_cafeteria": ("hdri", None),           # cafeteria daylight
    "brown_photostudio_02": ("hdri", None),       # studio softbox
    "brown_photostudio_04": ("hdri", None),       # studio alt
    "colorful_studio": ("hdri", None),            # colored studio gels
    "kiara_interior": ("hdri", None),             # interior window
    # --- PBR textures (Diffuse/Rough/nor_gl) ---
    "kitchen_wood": ("texture", ["Diffuse", "Rough", "nor_gl"]),
    "american_walnut_veneer": ("texture", ["Diffuse", "Rough", "nor_gl"]),
    "oak_veneer_01": ("texture", ["Diffuse", "Rough", "nor_gl"]),
    "marble_01": ("texture", ["Diffuse", "Rough", "nor_gl"]),
    "marble_tiles": ("texture", ["Diffuse", "Rough", "nor_gl"]),
    "metal_plate": ("texture", ["Diffuse", "Rough", "nor_gl"]),
    "brown_leather": ("texture", ["Diffuse", "Rough", "nor_gl"]),
    "rough_linen": ("texture", ["Diffuse", "Rough", "nor_gl"]),
    "clay_plaster": ("texture", ["Diffuse", "Rough", "nor_gl"]),
    "brick_wall_04": ("texture", ["Diffuse", "Rough", "nor_gl"]),
    "interior_tiles": ("texture", ["Diffuse", "Rough", "nor_gl"]),
    "brushed_concrete": ("texture", ["Diffuse", "Rough", "nor_gl"]),
    # --- Models (set dressing, props, food) ---
    "tea_set_01": ("model", None),
    "wine_bottles_01": ("model", None),
    "brass_goblets": ("model", None),
    "vintage_electric_kettle": ("model", None),
    "CoffeeCart_01": ("model", None),
    "Shelf_01": ("model", None),
    "wooden_display_shelves_01": ("model", None),
    "standing_chalkboard_01": ("model", None),
    "hanging_industrial_lamp": ("model", None),
    "modern_ceiling_lamp_01": ("model", None),
    "Lantern_01": ("model", None),
    "lightbulb_01": ("model", None),
    "bar_chair_round_01": ("model", None),
    "WoodenTable_01": ("model", None),
    "vintage_cabinet_01": ("model", None),
    "ceramic_vase_01": ("model", None),
    "brass_vase_01": ("model", None),
    "wooden_bowl_01": ("model", None),
    "wooden_spoon": ("model", None),
    "wicker_basket_01": ("model", None),
    "wooden_crate_01": ("model", None),
    "lemon": ("model", None),
    "food_lime_01": ("model", None),
    "food_apple_01": ("model", None),
    "food_pomegranate_01": ("model", None),
    "bananas": ("model", None),
    "calathea_orbifolia_01": ("model", None),
    "fern_02": ("model", None),
}


def get_json(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def download(url, dest, size=None):
    if os.path.exists(dest) and size and os.path.getsize(dest) == size:
        return "skip"
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    req = urllib.request.Request(url, headers=UA)
    tmp = dest + ".part"
    with urllib.request.urlopen(req, timeout=300) as r, open(tmp, "wb") as f:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
    os.replace(tmp, dest)
    return "ok"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest", default="assets/cc0")
    ap.add_argument("--res", default="2k", choices=["1k", "2k", "4k"])
    args = ap.parse_args()
    manifest = {"license": "CC0", "source": "https://polyhaven.com",
                "license_url": "https://polyhaven.com/license", "files": []}
    for slug, (kind, maps) in ASSETS.items():
        files = get_json(API.format(slug=slug))
        wanted = []
        if kind == "hdri":
            entry = files["hdri"][args.res]["hdr"]
            wanted.append((f"{slug}_{args.res}.hdr", entry))
        elif kind == "texture":
            for m in maps:
                entry = files[m][args.res]["jpg"]
                wanted.append((f"{slug}/{slug}_{m.lower()}_{args.res}.jpg", entry))
        elif kind == "model":
            entry = files["blend"][args.res]["blend"]
            wanted.append((f"{slug}/{slug}_{args.res}.blend", entry))
            for m, stem in (("Diffuse", "diff"), ("Rough", "rough"),
                            ("nor_gl", "nor_gl"), ("Metal", "metal")):
                if m in files:
                    e = files[m][args.res]["jpg"]
                    wanted.append((f"{slug}/textures/{slug}_{stem}_{args.res}.jpg", e))
        for rel, entry in wanted:
            dest = os.path.join(args.dest, rel)
            status = download(entry["url"], dest, entry.get("size"))
            print(f"{status} {rel} ({entry.get('size', 0) / 1e6:.1f} MB)")
            manifest["files"].append({
                "asset": slug, "kind": kind, "path": rel,
                "url": entry["url"], "size": entry.get("size"),
                "page": f"https://polyhaven.com/a/{slug}",
            })
    os.makedirs(args.dest, exist_ok=True)
    with open(os.path.join(args.dest, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)
    total = sum(x["size"] or 0 for x in manifest["files"]) / 1e6
    print(f"CC0 library ready: {len(manifest['files'])} files, {total:.0f} MB, {args.dest}")


if __name__ == "__main__":
    sys.exit(main())
