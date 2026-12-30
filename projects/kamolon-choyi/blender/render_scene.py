#!/usr/bin/env python3
"""Blender 4.3 headless Cycles scene driver for Kamolon Choyi (9:16, 1080x1920, 30 fps).

Usage:
  blender -b -P projects/kamolon-choyi/blender/render_scene.py -- --scene s2 --still 80 --samples 32 --out /tmp/kamolon_render/lookdev_2
  blender -b -P projects/kamolon-choyi/blender/render_scene.py -- --scene s0 --samples 32 --out /tmp/kamolon_render/frames/s0
"""
from __future__ import annotations

import argparse
import math
import random
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import assets_lib as lib

# Exact scene frame budgets summing to 1530 frames (51.00s @ 30 fps)
SCENE_FRAMES = {
    "s0": 150,
    "s1": 120,
    "s2": 135,
    "s3": 129,
    "s4": 276,
    "s5": 120,
    "s6": 114,
    "s7": 126,
    "s8": 135,
    "s9": 225,
}


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def add_resting_orange_slices(col, liquid_z=0.045, floating=False, count=4):
    """Place up to 4 juicy orange half-slices cleanly inside the borosilicate body."""
    slices = []
    if floating:
        # Match referans-caydanlik.jpg beauty: front-facing bright citrus half-slices glowing inside amber tea!
        configs = [
            ((-0.014, -0.046, 0.062), (math.radians(82), math.radians(8), math.radians(14)), 0.036),
            ((0.033, -0.038, 0.066), (math.radians(78), math.radians(-16), math.radians(-28)), 0.033),
            ((-0.028, 0.016, 0.088), (math.radians(18), math.radians(14), math.radians(48)), 0.032),
            ((0.022, 0.024, 0.086), (math.radians(-14), math.radians(-18), math.radians(-55)), 0.031),
        ]
    else:
        # Nestled warmly along the lower belly wall before water fills up
        configs = [
            ((-0.018, -0.036, 0.028), (math.radians(66), math.radians(12), math.radians(18)), 0.034),
            ((0.028, -0.030, 0.027), (math.radians(70), math.radians(-18), math.radians(-30)), 0.033),
            ((-0.024, 0.022, 0.026), (math.radians(52), math.radians(10), math.radians(150)), 0.032),
            ((0.018, 0.026, 0.029), (math.radians(55), math.radians(-14), math.radians(-140)), 0.032),
        ]
    for i in range(min(count, len(configs))):
        loc, rot, rad = configs[i]
        sl = lib.build_orange_slice(f"Orange_{i}", radius=rad, thickness=0.0085, arc_deg=182.0, col=col)
        sl.location = loc
        sl.rotation_euler = rot
        slices.append(sl)
    return slices


def add_resting_mint(col, floating=False):
    sprigs = []
    if floating:
        configs = [
            ((-0.034, -0.028, 0.082), (math.radians(18), math.radians(-14), math.radians(38)), 1.05),
            ((0.006, -0.020, 0.092), (math.radians(10), math.radians(8), math.radians(-22)), 0.98),
            ((0.022, 0.012, 0.088), (math.radians(-12), math.radians(18), math.radians(120)), 0.95),
        ]
    else:
        configs = [
            ((-0.006, -0.022, 0.022), (math.radians(22), math.radians(10), math.radians(25)), 0.95),
            ((0.016, -0.012, 0.020), (math.radians(18), math.radians(-14), math.radians(-42)), 0.92),
            ((-0.018, 0.012, 0.021), (math.radians(16), math.radians(18), math.radians(135)), 0.88),
        ]
    for i, (loc, rot, sc) in enumerate(configs):
        sp = lib.build_mint_sprig(f"Mint_{i}", col=col, scale=sc)
        sp.location = loc
        sp.rotation_euler = rot
        sprigs.append(sp)
    return sprigs


def add_settled_earl_grey(col, count=48, z_low=0.006, z_high=0.016, seed=44):
    rng = random.Random(seed)
    leaves = lib.build_earl_grey_leaves(col=col, count=count, seed=seed)
    for lf in leaves:
        r = rng.uniform(0.006, 0.056)
        ang = rng.uniform(0.0, 2.0 * math.pi)
        z = rng.uniform(z_low, z_high)
        lf.location = (r * math.cos(ang), r * math.sin(ang), z)
        lf.rotation_euler = (rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), rng.uniform(0.0, 6.28))
    return leaves


# ---------------------------------------------------------------------------
# Individual Scene Builders (s0..s9)
# ---------------------------------------------------------------------------

def build_s0(n_frames: int):
    """S0: Hero glowing backlit teapot silhouette emerging through rising steam + KAMOLON CHOYI."""
    lib.setup_stage("dark")
    lib.add_typo_plane("typo_s0.png", loc=(0.0, 0.25, 0.205), width=0.45, height=0.45, emission=1.15)
    col = lib.get_or_make_col("Hero")
    tp = lib.build_teapot(col=col, with_lid=True, liquid_level=0.095, amber_density=11.5)
    add_resting_orange_slices(col, floating=True)
    add_resting_mint(col, floating=True)
    add_settled_earl_grey(col, count=42)
    lib.build_condensation_droplets(col, count=75, z_min=0.088, z_max=0.118, seed=10)

    _, ribbons = lib.build_steam_plumes(col=col, origin=(0.0, 0.02, 0.12), count=10, width=0.12, height=0.22, opacity=0.26, seed=3)
    lib.animate_steam_plumes(ribbons, 0, n_frames - 1, speed=0.042, active_scale=1.05)

    # Slight heroic turntable reveal
    tp["rig"].rotation_euler = (0.0, 0.0, math.radians(-16))
    lib.key_bezier(tp["rig"], "rotation_euler", 0)
    tp["rig"].rotation_euler = (0.0, 0.0, math.radians(4))
    lib.key_bezier(tp["rig"], "rotation_euler", n_frames - 1)

    cam, tgt = lib.add_camera(loc=(0.0, -0.78, 0.175), target=(0.0, 0.0, 0.125), lens=66.0, fstop=4.0)
    lib.key_bezier(cam, "location", 0)
    cam.location = (0.0, -0.64, 0.155)
    lib.key_bezier(cam, "location", n_frames - 1)
    lib.key_bezier(tgt, "location", 0)
    tgt.location = (0.0, 0.0, 0.118)
    lib.key_bezier(tgt, "location", n_frames - 1)


def build_s1(n_frames: int):
    """S1: Empty borosilicate teapot preheated by espresso steam wand + condensation bloom."""
    lib.setup_stage("dark")
    lib.add_typo_plane("typo_s1.png", loc=(0.0, 0.25, 0.215), width=0.45, height=0.45, emission=1.18)
    col = lib.get_or_make_col("Hero")
    # Build empty teapot (liquid tiny/hidden)
    tp = lib.build_teapot(col=col, with_lid=False, liquid_level=0.012)
    tp["liquid"].hide_render = True
    tp["liquid"].hide_viewport = True

    drops = lib.build_condensation_droplets(col, count=140, z_min=0.025, z_max=0.116, seed=17)
    drops.scale = (0.98, 0.98, 0.10)
    lib.key_bezier(drops, "scale", 0)
    drops.scale = (1.0, 1.0, 1.0)
    lib.key_bezier(drops, "scale", 85)

    wand = lib.build_steam_wand(col=col)
    wand.location = (0.045, 0.0, 0.30)
    wand.rotation_euler = (0.0, math.radians(-18), math.radians(-12))
    lib.key_bezier(wand, "location", 0)
    wand.location = (0.008, 0.0, 0.135)
    lib.key_bezier(wand, "location", 24)
    wand.location = (0.004, 0.0, 0.118)
    lib.key_bezier(wand, "location", 92)
    wand.location = (0.030, 0.0, 0.24)
    lib.key_bezier(wand, "location", n_frames - 1)

    _, ribbons = lib.build_steam_plumes(col=col, origin=(0.0, 0.0, 0.06), count=12, width=0.105, height=0.21, opacity=0.34, warm_hex="#FFF5E6", seed=5)
    lib.animate_steam_plumes(ribbons, 18, n_frames - 1, speed=0.068, active_scale=1.12)

    cam, tgt = lib.add_camera(loc=(0.14, -0.66, 0.21), target=(0.0, 0.0, 0.12), lens=68.0, fstop=4.2)
    lib.key_bezier(cam, "location", 0)
    cam.location = (0.05, -0.58, 0.175)
    lib.key_bezier(cam, "location", n_frames - 1)


def build_s2(n_frames: int):
    """S2: Cream studio + giant 50g + 4 glossy orange half-slices arcing in staggered slow-mo."""
    lib.setup_stage("cream")
    lib.add_typo_plane("typo_s2.png", loc=(0.0, 0.25, 0.220), width=0.46, height=0.46, emission=0.95)
    col = lib.get_or_make_col("Hero")
    tp = lib.build_teapot(col=col, with_lid=False, liquid_level=0.012)
    tp["liquid"].hide_render = True
    tp["liquid"].hide_viewport = True
    lib.build_condensation_droplets(col, count=95, z_min=0.03, z_max=0.112, seed=19)

    landings = [
        ((-0.018, -0.036, 0.029), (math.radians(66), math.radians(12), math.radians(18)), 10, 40),
        ((0.028, -0.030, 0.028), (math.radians(70), math.radians(-18), math.radians(-30)), 26, 56),
        ((-0.024, 0.022, 0.027), (math.radians(52), math.radians(10), math.radians(150)), 42, 72),
        ((0.018, 0.026, 0.030), (math.radians(55), math.radians(-14), math.radians(-140)), 58, 88),
    ]
    starts = [
        ((-0.095, -0.02, 0.30), (math.radians(15), math.radians(-50), math.radians(-10))),
        ((0.088, -0.01, 0.32), (math.radians(20), math.radians(40), math.radians(28))),
        ((-0.070, 0.03, 0.33), (math.radians(-28), math.radians(-32), math.radians(110))),
        ((0.078, 0.02, 0.34), (math.radians(32), math.radians(46), math.radians(-95))),
    ]
    for i, ((l_loc, l_rot, f0, f1), (s_loc, s_rot)) in enumerate(zip(landings, starts)):
        sl = lib.build_orange_slice(f"OrangeDrop_{i}", radius=0.035, thickness=0.0088, arc_deg=182.0, col=col)
        sl.location = s_loc
        sl.rotation_euler = s_rot
        lib.key_bezier(sl, "location", 0)
        lib.key_bezier(sl, "rotation_euler", 0)
        sl.location = s_loc
        sl.rotation_euler = s_rot
        lib.key_bezier(sl, "location", f0)
        lib.key_bezier(sl, "rotation_euler", f0)
        # Mid arc over neck opening
        mid = ((l_loc[0] + s_loc[0]) * 0.25, (l_loc[1] + s_loc[1]) * 0.25, 0.165)
        sl.location = mid
        sl.rotation_euler = (l_rot[0] * 0.65, l_rot[1] * 0.65, l_rot[2] * 0.7)
        lib.key_bezier(sl, "location", (f0 + f1) // 2)
        lib.key_bezier(sl, "rotation_euler", (f0 + f1) // 2)
        # Landing squash/settle bounce
        sl.location = l_loc
        sl.rotation_euler = l_rot
        lib.key_bezier(sl, "location", f1)
        lib.key_bezier(sl, "rotation_euler", f1)
        sl.location = (l_loc[0], l_loc[1], l_loc[2] + 0.004)
        lib.key_bezier(sl, "location", f1 + 6)
        sl.location = l_loc
        lib.key_bezier(sl, "location", f1 + 14)

    cam, tgt = lib.add_camera(loc=(-0.05, -0.68, 0.215), target=(0.0, 0.0, 0.125), lens=66.0, fstop=4.5)
    lib.key_bezier(cam, "location", 0)
    cam.location = (0.04, -0.63, 0.180)
    lib.key_bezier(cam, "location", n_frames - 1)


def build_s3(n_frames: int):
    """S3: Dark studio + giant 3g + veined mint sprigs + walnut bar muddler pressing gently twice."""
    lib.setup_stage("dark")
    lib.add_typo_plane("typo_s3.png", loc=(0.0, 0.25, 0.220), width=0.45, height=0.45, emission=1.18)
    col = lib.get_or_make_col("Hero")
    tp = lib.build_teapot(col=col, with_lid=False, liquid_level=0.012)
    tp["liquid"].hide_render = True
    tp["liquid"].hide_viewport = True
    add_resting_orange_slices(col, floating=False)
    lib.build_condensation_droplets(col, count=85, z_min=0.035, z_max=0.114, seed=23)

    sprigs = add_resting_mint(col, floating=False)
    for i, sp in enumerate(sprigs):
        end_loc = sp.location.copy()
        end_rot = sp.rotation_euler.copy()
        sp.location = (end_loc.x * 1.4, end_loc.y - 0.02, 0.27 + i * 0.03)
        sp.rotation_euler = (end_rot.x + 0.5, end_rot.y - 0.4, end_rot.z - 0.8)
        lib.key_bezier(sp, "location", 0)
        lib.key_bezier(sp, "rotation_euler", 0)
        sp.location = end_loc
        sp.rotation_euler = end_rot
        lib.key_bezier(sp, "location", 24 + i * 6)
        lib.key_bezier(sp, "rotation_euler", 24 + i * 6)
        # Gentle squash on muddler presses (f58 and f88)
        for fp in (58, 88):
            sp.scale = (1.0, 1.0, 1.0)
            lib.key_bezier(sp, "scale", fp - 8)
            sp.scale = (1.09, 1.09, 0.82)
            lib.key_bezier(sp, "scale", fp)
            sp.scale = (1.02, 1.02, 0.96)
            lib.key_bezier(sp, "scale", fp + 10)

    mud = lib.build_muddler(col=col)
    mud.location = (0.0, 0.0, 0.26)
    mud.rotation_euler = (math.radians(6), math.radians(-10), 0.0)
    lib.key_bezier(mud, "location", 0)
    mud.location = (0.0, -0.008, 0.22)
    lib.key_bezier(mud, "location", 38)
    mud.location = (0.0, -0.010, 0.032)  # Press 1 (light!)
    lib.key_bezier(mud, "location", 58)
    mud.location = (0.005, -0.004, 0.072)  # Lift
    lib.key_bezier(mud, "location", 72)
    mud.location = (-0.006, -0.010, 0.034)  # Press 2
    lib.key_bezier(mud, "location", 88)
    mud.location = (0.012, 0.0, 0.24)  # Retract
    lib.key_bezier(mud, "location", n_frames - 1)

    _, ribbons = lib.build_steam_plumes(col=col, origin=(0.0, 0.0, 0.05), count=6, width=0.075, height=0.14, opacity=0.18, warm_hex="#BFEAD0", seed=13)
    lib.animate_steam_plumes(ribbons, 48, n_frames - 1, speed=0.038, active_scale=0.85)

    cam, tgt = lib.add_camera(loc=(0.08, -0.65, 0.195), target=(0.0, 0.0, 0.115), lens=68.0, fstop=4.0)
    lib.key_bezier(cam, "location", 0)
    cam.location = (-0.04, -0.58, 0.165)
    lib.key_bezier(cam, "location", n_frames - 1)


def _swap_stage_background_plane(mood: str, name: str, col):
    """Extra cyclorama backdrop plate for fast zero-reload cream/dark alternating in S4."""
    import bmesh
    bm = bmesh.new()
    hw, hh = 0.80, 0.90
    v0 = bm.verts.new((-hw, 0.36, -0.20))
    v1 = bm.verts.new((hw, 0.36, -0.20))
    v2 = bm.verts.new((hw, 0.36, 0.72))
    v3 = bm.verts.new((-hw, 0.36, 0.72))
    bm.faces.new((v0, v1, v2, v3))
    lib.recalc_normals(bm)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    hex_col = "#EFE5D5" if mood == "cream" else "#1A110C"
    obj.data.materials.append(lib.mat_cyclorama(f"Mat_S4Wall_{mood}", hex_col, roughness=0.48))
    return lib.link_obj(obj, col)


def build_s4(n_frames: int):
    """S4: 4 rhythmic jigger pour sub-beats (4x69f): 30ml limon, 30ml shakar, 45ml apelsin, 30ml qulupnay."""
    cyc = lib.setup_stage("dark")
    stage_col = lib.get_or_make_col("Stage")
    col = lib.get_or_make_col("Hero")

    # Alternating cream/dark walls + floor swap per sub-beat!
    wall_cream = _swap_stage_background_plane("cream", "S4_WallCream", stage_col)
    lib.set_visibility_keys(wall_cream, [(0, 68), (138, 206)])
    cyc_cream_floor = bpy.data.objects.new("S4_FloorCream", cyc.data.copy())
    cyc_cream_floor.data.materials.clear()
    cyc_cream_floor.data.materials.append(lib.mat_cyclorama("Mat_S4FloorCream", "#EFE5D5", roughness=0.42))
    lib.link_obj(cyc_cream_floor, stage_col)
    lib.set_visibility_keys(cyc_cream_floor, [(0, 68), (138, 206)])
    lib.set_visibility_keys(cyc, [(69, 137), (207, 275)])

    tp = lib.build_teapot(col=col, with_lid=False, liquid_level=0.052)
    tp["liquid"].hide_render = True
    tp["liquid"].hide_viewport = True
    add_resting_orange_slices(col, floating=False)
    add_resting_mint(col, floating=False)
    lib.build_condensation_droplets(col, count=80, z_min=0.04, z_max=0.114, seed=29)

    jig = lib.build_jigger(col=col)

    sub_beats = [
        # (f0, f1, typo_png, em_str, liquid_hex, trans, density, cam_loc, jig_flip, base_z, base_hex)
        (0, 68, "typo_s4a.png", 0.96, "#F5DF58", 0.72, 16.0, (0.14, -0.66, 0.21), 0.0, 0.022, "#E6BE35"),
        (69, 137, "typo_s4b.png", 1.18, "#FFF2C8", 0.94, 8.0, (-0.15, -0.64, 0.195), 0.0, 0.032, "#E8BA4A"),
        (138, 206, "typo_s4c.png", 0.96, "#F2791B", 0.80, 18.0, (0.16, -0.65, 0.215), math.pi, 0.042, "#E86C1E"),
        (207, 275, "typo_s4d.png", 1.18, "#D4263C", 0.28, 24.0, (-0.08, -0.63, 0.190), 0.0, 0.054, "#C93430"),
    ]

    cam, tgt = lib.add_camera(loc=sub_beats[0][7], target=(0.0, 0.0, 0.135), lens=66.0, fstop=4.2)

    for idx, (f0, f1, png_name, em_str, l_hex, trans, dens, c_loc, j_flip, b_z, b_hex) in enumerate(sub_beats):
        tp_plane = lib.add_typo_plane(png_name, loc=(0.0, 0.25, 0.220), width=0.45, height=0.45, emission=em_str)
        lib.set_visibility_keys(tp_plane, [(f0, f1)])

        # Pour stream tailored to this ingredient
        s_mat = lib.mat_pour_liquid(f"Mat_Pour_{idx}", l_hex, roughness=0.04, transmission=trans, density=dens)
        stream = lib.build_pour_stream(f"PourStream_{idx}", s_mat, radius_top=0.0068 if idx == 3 else 0.0056, radius_bot=0.0038, height=0.145, curve_x=0.025, col=col)
        stream.location = (0.026, 0.0, 0.055)
        lib.set_visibility_keys(stream, [(f0 + 18, f1 - 12)])

        # Liquid base rising inside teapot
        b_mat = lib.mat_pour_liquid(f"Mat_Base_{idx}", b_hex, roughness=0.025, transmission=max(0.35, trans), density=dens * 0.72)
        base_liq = lib.build_teapot_liquid(col, height=b_z, mat=b_mat)
        base_liq.name = f"BaseLiq_{idx}"
        lib.set_visibility_keys(base_liq, [(f0, f1)])

        # Animate jigger tilt + retract
        jig.location = (0.088, 0.0, 0.225)
        jig.rotation_euler = (0.0, j_flip + math.radians(18), 0.0)
        lib.key_bezier(jig, "location", f0)
        lib.key_bezier(jig, "rotation_euler", f0)
        jig.location = (0.068, 0.0, 0.212)
        jig.rotation_euler = (0.0, j_flip + math.radians(102 if j_flip == 0 else 78), 0.0)
        lib.key_bezier(jig, "location", f0 + 22)
        lib.key_bezier(jig, "rotation_euler", f0 + 22)
        jig.location = (0.068, 0.0, 0.210)
        jig.rotation_euler = (0.0, j_flip + math.radians(106 if j_flip == 0 else 74), 0.0)
        lib.key_bezier(jig, "location", f1 - 16)
        lib.key_bezier(jig, "rotation_euler", f1 - 16)
        jig.location = (0.095, 0.0, 0.238)
        jig.rotation_euler = (0.0, j_flip + math.radians(14), 0.0)
        lib.key_bezier(jig, "location", f1)
        lib.key_bezier(jig, "rotation_euler", f1)

        # Sharp camera whip-angle per beat + subtle push-in
        cam.location = c_loc
        lib.key_bezier(cam, "location", f0, interpolation="BEZIER")
        cam.location = (c_loc[0] * 0.72, c_loc[1] + 0.055, c_loc[2] - 0.015)
        lib.key_bezier(cam, "location", f1, interpolation="CONSTANT" if idx < len(sub_beats) - 1 else "BEZIER")

    # Extra ruby rim tint in dark scenes handled smoothly via base lights
    lib.set_all_bezier(jig)


def build_s5(n_frames: int):
    """S5: Orbiting 3/4 view + helical gold bar spoon stirring ruby/amber citrus base."""
    lib.setup_stage("dark")
    lib.add_typo_plane("typo_s5.png", loc=(0.0, 0.25, 0.215), width=0.45, height=0.45, emission=1.15)
    col = lib.get_or_make_col("Hero")
    tp = lib.build_teapot(col=col, with_lid=False, liquid_level=0.056)
    tp["liquid"].hide_render = True
    tp["liquid"].hide_viewport = True

    base_mat = lib.mat_liquid_amber("Mat_StirredRubyAmber", surf_hex="#FFE2D2", vol_hex="#D63E18", shadow_hex="#F26C2C", density=16.0)
    liq = lib.build_teapot_liquid(col, height=0.056, mat=base_mat)

    vortex = lib.make_empty("VortexRig", (0, 0, 0), col)
    slices = add_resting_orange_slices(col, floating=False)
    sprigs = add_resting_mint(col, floating=False)
    for o in slices + sprigs:
        o.parent = vortex

    vortex.rotation_euler = (0.0, 0.0, 0.0)
    vortex.keyframe_insert("rotation_euler", frame=0)
    vortex.rotation_euler = (0.0, 0.0, math.radians(520))
    vortex.keyframe_insert("rotation_euler", frame=n_frames - 1)

    spoon = lib.build_bar_spoon(col=col)
    spoon.parent = vortex
    spoon.location = (0.026, 0.0, 0.008)
    spoon.rotation_euler = (math.radians(10), math.radians(-12), 0.0)

    bubbles = lib.build_bubbles(col, count=36, z_min=0.015, z_max=0.056, r_max=0.062, seed=55)
    bubbles.parent = vortex

    cam, tgt = lib.add_camera(loc=(-0.18, -0.60, 0.25), target=(0.0, 0.0, 0.115), lens=66.0, fstop=4.2)
    lib.key_bezier(cam, "location", 0)
    cam.location = (0.18, -0.60, 0.23)
    lib.key_bezier(cam, "location", n_frames - 1)


def build_s6(n_frames: int):
    """S6: Cream studio + giant 5g + macro slow-mo cascade of dark Earl Grey tea leaves."""
    lib.setup_stage("cream")
    lib.add_typo_plane("typo_s6.png", loc=(0.0, 0.25, 0.220), width=0.45, height=0.45, emission=0.95)
    col = lib.get_or_make_col("Hero")
    tp = lib.build_teapot(col=col, with_lid=False, liquid_level=0.056)
    tp["liquid"].hide_render = True
    tp["liquid"].hide_viewport = True

    base_mat = lib.mat_liquid_amber("Mat_S6Base", surf_hex="#FFE2D2", vol_hex="#D63E18", shadow_hex="#F26C2C", density=16.0)
    lib.build_teapot_liquid(col, height=0.056, mat=base_mat)
    add_resting_orange_slices(col, floating=False)
    add_resting_mint(col, floating=False)
    lib.build_condensation_droplets(col, count=70, z_min=0.06, z_max=0.114, seed=61)

    rng = random.Random(66)
    leaves = lib.build_earl_grey_leaves(col=col, count=72, seed=66)
    for i, lf in enumerate(leaves):
        f_start = int(i * 0.9)
        f_end = min(n_frames - 4, f_start + 38)
        sx = rng.uniform(-0.042, 0.042)
        sy = rng.uniform(-0.032, 0.032)
        sz = rng.uniform(0.26, 0.36)
        ex = rng.uniform(-0.045, 0.045)
        ey = rng.uniform(-0.045, 0.045)
        ez = rng.uniform(0.052, 0.060)
        lf.location = (sx, sy, sz)
        lf.rotation_euler = (rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28))
        lib.key_bezier(lf, "location", f_start)
        lib.key_bezier(lf, "rotation_euler", f_start)
        lf.location = (ex, ey, ez)
        lf.rotation_euler = (rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), rng.uniform(0, 6.28))
        lib.key_bezier(lf, "location", f_end)
        lib.key_bezier(lf, "rotation_euler", f_end)

    cam, tgt = lib.add_camera(loc=(0.06, -0.66, 0.22), target=(0.0, 0.0, 0.140), lens=68.0, fstop=4.0)
    lib.key_bezier(cam, "location", 0)
    cam.location = (-0.04, -0.60, 0.175)
    lib.key_bezier(cam, "location", n_frames - 1)


def build_s7(n_frames: int):
    """S7: Dark studio + boiling hot water pour raising glowing amber tea to 95mm + floating slices."""
    lib.setup_stage("dark")
    lib.add_typo_plane("typo_s7.png", loc=(0.0, 0.25, 0.215), width=0.45, height=0.45, emission=1.18)
    col = lib.get_or_make_col("Hero")
    tp = lib.build_teapot(col=col, with_lid=False, liquid_level=0.095, amber_density=12.0)
    liq = tp["liquid"]
    # Smoothly scale liquid height up from 0.56 -> 1.0 as boiling water fills teapot!
    liq.scale = (1.0, 1.0, 0.55)
    lib.key_bezier(liq, "scale", 0)
    liq.scale = (1.0, 1.0, 1.0)
    lib.key_bezier(liq, "scale", 98)

    slices = add_resting_orange_slices(col, floating=False)
    float_targets = [
        ((-0.014, -0.046, 0.062), (math.radians(82), math.radians(8), math.radians(14))),
        ((0.033, -0.038, 0.066), (math.radians(78), math.radians(-16), math.radians(-28))),
        ((-0.028, 0.016, 0.088), (math.radians(18), math.radians(14), math.radians(48))),
        ((0.022, 0.024, 0.086), (math.radians(-14), math.radians(-18), math.radians(-55))),
    ]
    for sl, (floc, frot) in zip(slices, float_targets):
        lib.key_bezier(sl, "location", 0)
        lib.key_bezier(sl, "rotation_euler", 0)
        sl.location = floc
        sl.rotation_euler = frot
        lib.key_bezier(sl, "location", 105)
        lib.key_bezier(sl, "rotation_euler", 105)

    sprigs = add_resting_mint(col, floating=False)
    m_targets = [
        ((-0.034, -0.028, 0.082), (math.radians(18), math.radians(-14), math.radians(38))),
        ((0.006, -0.020, 0.092), (math.radians(10), math.radians(8), math.radians(-22))),
        ((0.022, 0.012, 0.088), (math.radians(-12), math.radians(18), math.radians(120))),
    ]
    for sp, (mloc, mrot) in zip(sprigs, m_targets):
        lib.key_bezier(sp, "location", 0)
        lib.key_bezier(sp, "rotation_euler", 0)
        sp.location = mloc
        sp.rotation_euler = mrot
        lib.key_bezier(sp, "location", 105)
        lib.key_bezier(sp, "rotation_euler", 105)

    add_settled_earl_grey(col, count=48)
    lib.build_condensation_droplets(col, count=85, z_min=0.086, z_max=0.118, seed=71)

    w_mat = lib.mat_pour_liquid("Mat_BoilingWater", "#FAF7F2", roughness=0.02, transmission=0.98, ior=1.333, density=0.6)
    stream = lib.build_pour_stream("BoilingWaterStream", w_mat, radius_top=0.0072, radius_bot=0.0052, height=0.22, curve_x=0.030, col=col)
    stream.location = (0.032, 0.0, 0.082)
    lib.set_visibility_keys(stream, [(8, 98)])

    _, ribbons = lib.build_steam_plumes(col=col, origin=(0.0, 0.0, 0.11), count=11, width=0.115, height=0.23, opacity=0.30, warm_hex="#FFF4E4", seed=77)
    lib.animate_steam_plumes(ribbons, 12, n_frames - 1, speed=0.056, active_scale=1.10)

    cam, tgt = lib.add_camera(loc=(-0.06, -0.68, 0.165), target=(0.0, 0.0, 0.125), lens=68.0, fstop=4.2)
    lib.key_bezier(cam, "location", 0)
    cam.location = (0.02, -0.60, 0.150)
    lib.key_bezier(cam, "location", n_frames - 1)


def build_s8(n_frames: int):
    """S8: Steam wand plunging into glowing amber tea creating swirling micro-bubbles & steam."""
    lib.setup_stage("dark")
    lib.add_typo_plane("typo_s8.png", loc=(0.0, 0.25, 0.215), width=0.45, height=0.45, emission=1.18)
    col = lib.get_or_make_col("Hero")
    lib.build_teapot(col=col, with_lid=False, liquid_level=0.095, amber_density=11.5)

    vortex = lib.make_empty("SteamVortex", (0, 0, 0), col)
    for o in add_resting_orange_slices(col, floating=True) + add_resting_mint(col, floating=True):
        o.parent = vortex
    bubbles = lib.build_bubbles(col, count=64, z_min=0.020, z_max=0.096, r_max=0.068, seed=88)
    bubbles.parent = vortex

    vortex.rotation_euler = (0.0, 0.0, 0.0)
    vortex.keyframe_insert("rotation_euler", frame=0)
    vortex.rotation_euler = (0.0, 0.0, math.radians(400))
    vortex.keyframe_insert("rotation_euler", frame=n_frames - 1)

    add_settled_earl_grey(col, count=48)
    lib.build_condensation_droplets(col, count=95, z_min=0.088, z_max=0.118, seed=81)

    wand = lib.build_steam_wand(col=col)
    wand.location = (0.036, 0.0, 0.28)
    wand.rotation_euler = (0.0, math.radians(-16), math.radians(-10))
    lib.key_bezier(wand, "location", 0)
    wand.location = (0.014, 0.0, 0.072)  # Submerge nozzle tip inside amber tea!
    lib.key_bezier(wand, "location", 24)
    wand.location = (0.010, 0.0, 0.066)
    lib.key_bezier(wand, "location", 104)
    wand.location = (0.032, 0.0, 0.24)
    lib.key_bezier(wand, "location", n_frames - 1)

    _, ribbons = lib.build_steam_plumes(col=col, origin=(0.0, 0.0, 0.098), count=12, width=0.12, height=0.24, opacity=0.34, warm_hex="#FFF4E0", seed=85)
    lib.animate_steam_plumes(ribbons, 18, n_frames - 1, speed=0.072, active_scale=1.18)

    cam, tgt = lib.add_camera(loc=(0.14, -0.60, 0.205), target=(0.0, 0.0, 0.12), lens=68.0, fstop=4.0)
    lib.key_bezier(cam, "location", 0)
    cam.location = (-0.12, -0.60, 0.175)
    lib.key_bezier(cam, "location", n_frames - 1)


def build_s9(n_frames: int):
    """S9: Gold lid + crystal knob glides down; hero lidded teapot glowing on candle warmer -> logo space."""
    lib.setup_stage("candle")
    typo = lib.add_typo_plane("typo_s9.png", loc=(0.0, 0.25, 0.265), width=0.44, height=0.44, emission=1.12)
    col = lib.get_or_make_col("Hero")

    warmer = lib.build_candle_warmer(col=col)
    tp = lib.build_teapot(col=col, with_lid=True, liquid_level=0.095, amber_density=11.0)
    tp["rig"].location = (0.0, 0.0, warmer["top_z"])

    # Parent ingredients to TeapotRig so everything rides cleanly on top of the warmer!
    for o in add_resting_orange_slices(col, floating=True) + add_resting_mint(col, floating=True) + add_settled_earl_grey(col, count=48):
        o.parent = tp["rig"]
    drops = lib.build_condensation_droplets(col, count=80, z_min=0.090, z_max=0.118, seed=91)
    drops.parent = tp["rig"]

    # f0-50: Gold lid + crystal knob descends gracefully and clicks flush!
    lid = tp["lid"]
    lid.location = (0.0, 0.0, 0.13)
    lib.key_bezier(lid, "location", 0)
    lid.location = (0.0, 0.0, 0.0)
    lib.key_bezier(lid, "location", 42)
    lid.location = (0.0, 0.0, 0.0025)
    lib.key_bezier(lid, "location", 47)
    lid.location = (0.0, 0.0, 0.0)
    lib.key_bezier(lid, "location", 54)

    # Organic candle flicker (scale + light energy)
    rng = random.Random(99)
    for f in range(0, n_frames, 5):
        fl_z = rng.uniform(0.92, 1.12)
        fl_xy = rng.uniform(0.94, 1.08)
        warmer["flame"].scale = (fl_xy, fl_xy, fl_z)
        warmer["flame"].keyframe_insert("scale", frame=f)
        warmer["light"].data.energy = rng.uniform(9.5, 13.8)
        warmer["light"].data.keyframe_insert("energy", frame=f)

    # Subtle cozy steam wisp near spout tip
    _, ribbons = lib.build_steam_plumes(col=col, origin=(-0.118, 0.0, warmer["top_z"] + 0.095), count=6, width=0.055, height=0.16, opacity=0.22, warm_hex="#FFEBC8", seed=95)
    lib.animate_steam_plumes(ribbons, 0, n_frames - 1, speed=0.032, active_scale=0.88)

    # Slight heroic rotation revealing handle + spout silhouette matching referans-caydanlik.jpg!
    tp["rig"].rotation_euler = (0.0, 0.0, math.radians(-10))
    lib.key_bezier(tp["rig"], "rotation_euler", 0)
    tp["rig"].rotation_euler = (0.0, 0.0, math.radians(8))
    lib.key_bezier(tp["rig"], "rotation_euler", 155)
    tp["rig"].rotation_euler = (0.0, 0.0, math.radians(14))
    lib.key_bezier(tp["rig"], "rotation_euler", n_frames - 1)

    # Hide backdrop SHAMLI TAGLIK smoothly during final logo lockup
    if typo:
        lib.set_visibility_keys(typo, [(0, 148)])

    cam, tgt = lib.add_camera(loc=(0.0, -0.74, 0.225), target=(0.0, 0.0, 0.145), lens=66.0, fstop=4.0)
    lib.key_bezier(cam, "location", 0)
    cam.location = (0.03, -0.68, 0.205)
    lib.key_bezier(cam, "location", 130)
    cam.location = (0.04, -0.78, 0.225)
    lib.key_bezier(cam, "location", n_frames - 1)
    lib.key_bezier(tgt, "location", 0)
    tgt.location = (0.0, 0.0, 0.148)
    lib.key_bezier(tgt, "location", 130)
    tgt.location = (0.0, 0.0, 0.155)
    lib.key_bezier(tgt, "location", n_frames - 1)


BUILDERS = {
    "s0": build_s0,
    "s1": build_s1,
    "s2": build_s2,
    "s3": build_s3,
    "s4": build_s4,
    "s5": build_s5,
    "s6": build_s6,
    "s7": build_s7,
    "s8": build_s8,
    "s9": build_s9,
}


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", required=True, choices=list(BUILDERS.keys()))
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--adaptive", type=float, default=0.03)
    ap.add_argument("--still", type=int, default=-1, help="Render single PNG frame for lookdev")
    ap.add_argument("--res", default="1080x1920")
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--end", type=int, default=-1)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)

    w, h = [int(x) for x in args.res.lower().split("x")]
    s = lib.reset_scene(fps=30, res_x=w, res_y=h)
    lib.setup_cycles(samples=args.samples, adaptive_threshold=args.adaptive)

    n_frames = SCENE_FRAMES[args.scene]
    s.frame_start = 0
    s.frame_end = n_frames - 1
    BUILDERS[args.scene](n_frames)

    out_path = Path(args.out)
    if args.still >= 0:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        s.frame_set(args.still)
        if out_path.suffix.lower() == ".png":
            s.render.filepath = str(out_path.with_suffix(""))
        else:
            s.render.filepath = str(out_path)
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        print(f"[STILL] scene={args.scene} frame={args.still} res={w}x{h} samples={args.samples} adaptive={args.adaptive} time={dt:.2f}s -> {s.render.filepath}.png")
    else:
        out_path.mkdir(parents=True, exist_ok=True)
        f_end = args.end if args.end >= 0 else n_frames - 1
        s.frame_start = args.start
        s.frame_end = f_end
        s.render.filepath = str(out_path / "") + "/"
        t0 = time.time()
        bpy.ops.render.render(animation=True)
        dt = time.time() - t0
        nf = f_end - args.start + 1
        print(f"[ANIM] scene={args.scene} frames={args.start}..{f_end} ({nf}f) time={dt:.1f}s ({dt/max(1,nf):.2f}s/f) -> {out_path}")


if __name__ == "__main__":
    main()
