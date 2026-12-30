#!/usr/bin/env python3
"""Render 13 full-res 1080x1920 Cycles RGBA hero teapot states + 15 crisp 640x640 3D prop sprites.

Usage:
  /home/antigravity/.local/blender/blender -b -P projects/kamolon-choyi/blender/render_assets.py
"""
from __future__ import annotations

import math
import random
import sys
import time
from pathlib import Path

import bpy

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import assets_lib as lib

OUT_DIR = Path("/tmp/kamolon_render/assets")

# Aligned camera across all open-teapot recipe states so cross-fades align pixel-for-pixel
OPEN_CAM = (0.0, -0.66, 0.155)
OPEN_TGT = (0.0, 0.0, 0.105)
HERO_CAM = (0.0, -0.78, 0.210)
HERO_TGT = (0.0, 0.0, 0.145)


def place_oranges(col, floating: bool = False):
    """Orange half-slices positioned strictly INSIDE teapot inner cavity (zero clipping!)."""
    if floating:
        configs = [
            ((-0.015, -0.044, 0.068), (math.radians(82), math.radians(8), math.radians(14)), 0.031),
            ((0.030, -0.036, 0.072), (math.radians(78), math.radians(-16), math.radians(-28)), 0.029),
            ((-0.026, 0.016, 0.088), (math.radians(18), math.radians(14), math.radians(48)), 0.028),
            ((0.020, 0.024, 0.086), (math.radians(-14), math.radians(-18), math.radians(-55)), 0.027),
        ]
    else:
        # Elevated slightly so bottom curvature never pokes through glass base!
        configs = [
            ((-0.019, -0.030, 0.040), (math.radians(52), math.radians(10), math.radians(18)), 0.030),
            ((0.026, -0.024, 0.042), (math.radians(56), math.radians(-14), math.radians(-28)), 0.029),
            ((-0.022, 0.020, 0.039), (math.radians(46), math.radians(8), math.radians(145)), 0.029),
            ((0.017, 0.024, 0.043), (math.radians(48), math.radians(-12), math.radians(-135)), 0.028),
        ]
    objs = []
    for i, (loc, rot, rad) in enumerate(configs):
        sl = lib.build_orange_slice(f"Orange_{i}", radius=rad, thickness=0.0085, arc_deg=182.0, col=col)
        sl.location = loc
        sl.rotation_euler = rot
        objs.append(sl)
    return objs


def place_mint(col, floating: bool = False):
    if floating:
        configs = [
            ((-0.032, -0.024, 0.084), (math.radians(18), math.radians(-14), math.radians(38)), 1.02),
            ((0.006, -0.018, 0.092), (math.radians(10), math.radians(8), math.radians(-22)), 0.96),
            ((0.020, 0.012, 0.088), (math.radians(-12), math.radians(18), math.radians(120)), 0.92),
        ]
    else:
        configs = [
            ((-0.004, -0.018, 0.025), (math.radians(20), math.radians(8), math.radians(22)), 0.96),
            ((0.016, -0.008, 0.024), (math.radians(16), math.radians(-14), math.radians(-38)), 0.92),
            ((-0.018, 0.012, 0.025), (math.radians(18), math.radians(16), math.radians(135)), 0.88),
        ]
    objs = []
    for i, (loc, rot, sc) in enumerate(configs):
        sp = lib.build_mint_sprig(f"Mint_{i}", col=col, scale=sc)
        sp.location = loc
        sp.rotation_euler = rot
        objs.append(sp)
    return objs


def place_earl_grey(col, count=48, z_low=0.008, z_high=0.020, seed=44):
    rng = random.Random(seed)
    leaves = lib.build_earl_grey_leaves(col=col, count=count, seed=seed)
    for lf in leaves:
        r = rng.uniform(0.006, 0.052)
        ang = rng.uniform(0.0, 2.0 * math.pi)
        z = rng.uniform(z_low, z_high)
        lf.location = (r * math.cos(ang), r * math.sin(ang), z)
        lf.rotation_euler = (rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), rng.uniform(0.0, 6.28))
    return leaves


def render_png(name: str, w: int, h: int, samples: int, adaptive: float = 0.04) -> None:
    s = bpy.context.scene
    s.render.filepath = str(OUT_DIR / name)
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t0
    print(f"[ASSET] {name:26s} {w}x{h} s={samples} time={dt:.1f}s", flush=True)


def render_teapot_state(
    name: str,
    mood: str,
    with_lid: bool = False,
    steamed: bool = False,
    oranges: bool = False,
    oranges_float: bool = False,
    mint: bool = False,
    mint_float: bool = False,
    earl: bool = False,
    earl_floating: bool = False,
    liq_height: float = 0.0,
    liq_mat_spec: dict | None = None,
    with_warmer: bool = False,
    rot_z_deg: float = 0.0,
    samples: int = 36,
    backlight: float = 9.0,
):
    w, h = 1080, 1920
    lib.reset_scene(30, w, h, rgba=True)
    lib.setup_cycles(samples=samples, adaptive_threshold=0.04, transparent=True)
    lib.setup_transparent_studio(mood=mood, backlight_energy=backlight)
    col = lib.get_or_make_col("Hero")

    z_off = 0.0
    if with_warmer:
        warmer = lib.build_candle_warmer(col=col)
        z_off = warmer["top_z"]

    tp = lib.build_teapot(
        col=col,
        with_lid=with_lid,
        steamed=steamed,
        liquid_level=liq_height if liq_height > 0 else 0.015,
        amber_density=16.5,
    )
    tp["rig"].location = (0.0, 0.0, z_off)
    tp["rig"].rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))

    if liq_height <= 0.0:
        lib.hide_hierarchy(tp["liquid"], True)
    elif liq_mat_spec is not None:
        mat = lib.mat_pour_liquid(
            f"Mat_{name}_Liq",
            liq_mat_spec["hex"],
            roughness=liq_mat_spec.get("rough", 0.025),
            transmission=liq_mat_spec.get("trans", 0.85),
            density=liq_mat_spec.get("density", 16.0),
        )
        tp["liquid"].data.materials.clear()
        tp["liquid"].data.materials.append(mat)

    if oranges:
        for o in place_oranges(col, floating=oranges_float):
            o.parent = tp["rig"]
    if mint:
        for o in place_mint(col, floating=mint_float):
            o.parent = tp["rig"]
    if earl:
        for o in place_earl_grey(col, count=52, z_low=0.008, z_high=0.022, seed=44):
            o.parent = tp["rig"]
        if earl_floating:
            for o in place_earl_grey(col, count=18, z_low=0.056, z_high=0.064, seed=79):
                o.parent = tp["rig"]

    cam_loc = HERO_CAM if with_warmer else OPEN_CAM
    cam_tgt = HERO_TGT if with_warmer else OPEN_TGT
    lib.add_camera(loc=cam_loc, target=cam_tgt, lens=66.0, use_dof=False)
    render_png(name, w, h, samples)


def render_prop(name: str, mood: str, build_fn, cam_loc, cam_tgt, lens=55.0, samples=32):
    w, h = 640, 640
    lib.reset_scene(30, w, h, rgba=True)
    lib.setup_cycles(samples=samples, adaptive_threshold=0.04, transparent=True)
    lib.setup_transparent_studio(mood=mood, backlight_energy=3.0)
    col = lib.get_or_make_col("Prop")
    build_fn(col)
    lib.add_camera(loc=cam_loc, target=cam_tgt, lens=lens, use_dof=False)
    render_png(name, w, h, samples)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    only = set(sys.argv[sys.argv.index("--") + 1 :]) if "--" in sys.argv else set()

    def want(nm: str) -> bool:
        return (not only) or (nm in only) or (nm.replace(".png", "") in only)

    t_all = time.time()

    # --- PART A: 14 Full-Res 1080x1920 Hero Teapot Plates (13 states + open warmer match) ---
    if want("tp_empty"):
        render_teapot_state("tp_empty", "dark", backlight=2.0)
    if want("tp_steamed"):
        render_teapot_state("tp_steamed", "dark", steamed=True, backlight=4.0)
    if want("tp_orange_cream"):
        render_teapot_state("tp_orange_cream", "cream", steamed=True, oranges=True, backlight=2.5)
    if want("tp_mint_dark"):
        render_teapot_state("tp_mint_dark", "dark", steamed=True, oranges=True, mint=True, backlight=4.0)
    if want("tp_base_lemon"):
        render_teapot_state(
            "tp_base_lemon", "cream", steamed=True, oranges=True, mint=True,
            liq_height=0.028,
            liq_mat_spec={"hex": "#F0CC2E", "trans": 0.78, "density": 14.0},
            backlight=3.0,
        )
    if want("tp_base_sugar"):
        render_teapot_state(
            "tp_base_sugar", "dark", steamed=True, oranges=True, mint=True,
            liq_height=0.040,
            liq_mat_spec={"hex": "#F2BC46", "trans": 0.88, "density": 11.0},
            backlight=6.0,
        )
    if want("tp_base_orange"):
        render_teapot_state(
            "tp_base_orange", "cream", steamed=True, oranges=True, mint=True,
            liq_height=0.052,
            liq_mat_spec={"hex": "#EE6B12", "trans": 0.78, "density": 18.0},
            backlight=4.5,
        )
    if want("tp_base_ruby"):
        render_teapot_state(
            "tp_base_ruby", "dark", steamed=True, oranges=True, mint=True,
            liq_height=0.064,
            liq_mat_spec={"hex": "#C82332", "trans": 0.42, "density": 24.0},
            backlight=8.5,
        )
    if want("tp_stirred_earl"):
        render_teapot_state(
            "tp_stirred_earl", "cream", steamed=True, oranges=True, mint=True,
            earl=True, earl_floating=True,
            liq_height=0.064,
            liq_mat_spec={"hex": "#CF4218", "trans": 0.62, "density": 20.0},
            backlight=5.5,
        )
    if want("tp_full_open"):
        render_teapot_state(
            "tp_full_open", "dark", steamed=True, oranges=True, oranges_float=True,
            mint=True, mint_float=True, earl=True, liq_height=0.096, backlight=11.0,
        )
    if want("tp_hero_warmer_open"):
        render_teapot_state(
            "tp_hero_warmer_open", "candle", with_lid=False, steamed=True,
            oranges=True, oranges_float=True, mint=True, mint_float=True, earl=True,
            liq_height=0.096, with_warmer=True, rot_z_deg=-9.0, backlight=13.0,
        )
    for idx, rz in enumerate((-9.0, 0.0, 9.0)):
        nm = f"tp_hero_warmer_{idx}"
        if want(nm):
            render_teapot_state(
                nm, "candle", with_lid=True, steamed=True,
                oranges=True, oranges_float=True, mint=True, mint_float=True, earl=True,
                liq_height=0.096, with_warmer=True, rot_z_deg=rz, backlight=13.0,
            )

    # --- PART B: 15 Crisp 640x640 Transparent RGBA Cycles 3D Prop Sprites ---
    if want("prop_steam_wand"):
        def b_wand(col):
            w = lib.build_steam_wand(col)
            w.rotation_euler = (0.0, math.radians(-16), 0.0)
        render_prop("prop_steam_wand", "dark", b_wand, (0.04, -0.58, 0.13), (0.03, 0.0, 0.11), lens=50.0)

    orange_rots = [
        (math.radians(90), 0.0, 0.0),                       # Frontal juicy pulp
        (math.radians(74), math.radians(24), math.radians(-28)),  # 3/4 tilt
        (math.radians(52), math.radians(-38), math.radians(42)),  # Oblique peel + pulp
        (math.radians(82), math.radians(-18), math.radians(155)), # Reverse 3/4
    ]
    for i, rot in enumerate(orange_rots):
        nm = f"prop_orange_{i}"
        if want(nm):
            def b_or(col, r=rot):
                sl = lib.build_orange_slice("OrangeSprite", radius=0.042, thickness=0.010, arc_deg=184.0, col=col)
                sl.rotation_euler = r
            render_prop(nm, "cream", b_or, (0.0, -0.22, 0.005), (0.0, 0.0, 0.0), lens=55.0)

    for i, rot in enumerate([
        (math.radians(55), math.radians(-15), math.radians(20)),
        (math.radians(72), math.radians(25), math.radians(-35)),
    ]):
        nm = f"prop_mint_{i}"
        if want(nm):
            def b_m(col, r=rot):
                sp = lib.build_mint_sprig("MintSprite", col=col, scale=1.25)
                sp.rotation_euler = r
            render_prop(nm, "dark", b_m, (0.0, -0.24, 0.01), (0.0, 0.0, 0.01), lens=52.0)

    if want("prop_muddler"):
        def b_mud(col):
            m = lib.build_muddler(col)
            m.rotation_euler = (0.0, math.radians(-14), 0.0)
        render_prop("prop_muddler", "dark", b_mud, (0.0, -0.56, 0.12), (0.0, 0.0, 0.11), lens=50.0)

    if want("prop_jigger_30"):
        def b_j30(col):
            j = lib.build_jigger(col)
            j.rotation_euler = (0.0, math.radians(102), 0.0)
        render_prop("prop_jigger_30", "cream", b_j30, (0.0, -0.34, 0.005), (0.0, 0.0, 0.0), lens=52.0)

    if want("prop_jigger_45"):
        def b_j45(col):
            j = lib.build_jigger(col)
            j.rotation_euler = (0.0, math.radians(258), 0.0)
        render_prop("prop_jigger_45", "dark", b_j45, (0.0, -0.34, 0.005), (0.0, 0.0, 0.0), lens=52.0)

    if want("prop_bar_spoon"):
        def b_sp(col):
            s = lib.build_bar_spoon(col)
            s.rotation_euler = (0.0, math.radians(-8), 0.0)
        render_prop("prop_bar_spoon", "dark", b_sp, (0.0, -0.68, 0.15), (0.0, 0.0, 0.145), lens=50.0)

    for nm, berg, rz in [
        ("prop_earl_leaf_0", False, 0.35),
        ("prop_earl_leaf_1", False, 1.45),
        ("prop_earl_bergamot", True, 0.70),
    ]:
        if want(nm):
            def b_el(col, b=berg, a=rz):
                lvs = lib.build_earl_grey_leaves(col, count=9 if b else 1, seed=11 if b else (3 if a < 1 else 7))
                target = lvs[-1] if b else lvs[0]
                for o in lvs:
                    if o is not target:
                        bpy.data.objects.remove(o, do_unlink=True)
                target.scale = (2.6, 2.6, 2.6)
                target.rotation_euler = (math.radians(65), a, 0.4)
            render_prop(nm, "cream", b_el, (0.0, -0.14, 0.0), (0.0, 0.0, 0.0), lens=52.0)

    if want("prop_lid_crystal"):
        def b_lid(col):
            l = lib.build_isolated_lid(col)
            l.rotation_euler = (0.0, 0.0, math.radians(-9.0))
        render_prop("prop_lid_crystal", "candle", b_lid, (0.0, -0.34, 0.065), (0.0, 0.0, 0.032), lens=66.0)

    print(f"[DONE] Rendered requested assets in {time.time()-t_all:.1f}s -> {OUT_DIR}", flush=True)


if __name__ == "__main__":
    main()
