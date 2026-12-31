#!/usr/bin/env python3
"""Kamolon Choyi v3 — 14-Chapter Physics-Driven Cycles Scene (Blender 4.2+).

Carries the approved v3 syrup-pour hero lookdev (cb8e32f) across all 14 chapters:
- Cycles GPU (OPTIX -> CUDA), fixed seed=0, OIDN RGB_ALBEDO_NORMAL ACCURATE,
  AgX - Medium High Contrast (exposure -0.10), Shadow Caustics (reflective + refractive).
- Moody artisan studio stage: dark roasted-walnut tabletop with radial vignette
  (caustics receiver) + 360-degree matte cyclorama shifting through 14 rich palettes
  (hidden from glossy/transmission-reflection rays? Visible to camera & transmission;
  reflection-only procedural studio HDRI drives crisp glossy highlights).
- Three-point softbox lighting with softer glass reflections (elliptical key + vertical
  strip rim + diffuse-only fill + glossy-only negative fill cards).
- Real 2.5mm borosilicate teapot (NO shadow-ray cheat), condensation droplets,
  grounded foreground lid during ch1..ch7, hovering ch8, seated ch0 & ch9a..9b.
- Rigid Body MESH collision settlement (2 sequential bakes: 4 matte orange slices +
  5 lush mint sprigs on top) with strict vertex containment across all 14 chapters.
- 5 real Mantaflow FLIP simulations (fluid lemon, viscous sugar, viscous orange,
  thick strawberry puree, fluid boiling water) using zero-leakage carved-cavity
  solid block effectors (leaks_outside_glass == 0, empty_bands == 0).
- 14 diverse cameras (45-78mm, f/8.5-f/11.0, DOF enabled) + Playfair editorial
  typography with back/front/split depth and zero overlaps.
- Resumable bake_only -> save .blend -> multi-batch frames --from-blend workflow.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import shutil
import sys
import time
from pathlib import Path

import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

FPS = 25
TOTAL_FRAMES = 1000
RES_X = 1080
RES_Y = 1920
TEX_DIR = Path("/tmp/kamolon_textures")

# Deep moody artisan studio palettes (matching silencedetect-verified 37.85s voiceover)
# (cid, f0, f1, base_hex, glow_hex, key_w, rim_w, fill_w, bg_strength)
CHAPTER_DEFS = [
    ("ch0",    1,  106, "#1A110B", "#5C3B22", 30.0, 34.0, 4.5, 0.14),
    ("ch1",  107,  185, "#16070B", "#631A2C", 28.0, 36.0, 4.0, 0.11),
    ("ch2",  186,  257, "#1C0F08", "#733916", 32.0, 34.0, 5.0, 0.13),
    ("ch3",  258,  338, "#071811", "#1D5940", 30.0, 32.0, 4.5, 0.12),
    ("ch4a", 339,  399, "#1D1506", "#725216", 30.0, 34.0, 4.5, 0.13),
    ("ch4b", 400,  453, "#1A1007", "#643C18", 30.0, 34.0, 4.5, 0.12),
    ("ch4c", 454,  508, "#1E0C05", "#7E320E", 30.0, 36.0, 4.5, 0.12),
    ("ch4d", 509,  562, "#18060A", "#681726", 30.0, 34.0, 4.5, 0.11),
    ("ch5",  563,  633, "#1C140D", "#62462B", 30.0, 32.0, 4.5, 0.13),
    ("ch6",  634,  696, "#081610", "#20503A", 28.0, 34.0, 4.5, 0.12),
    ("ch7",  697,  742, "#1A080C", "#6A1C28", 30.0, 36.0, 4.5, 0.12),
    ("ch8",  743,  813, "#180B05", "#6E3412", 29.0, 36.0, 4.0, 0.12),
    ("ch9a", 814,  875, "#090503", "#2E180B", 22.0, 28.0, 3.0, 0.08),
    ("ch9b", 876, 1000, "#070403", "#241309", 20.0, 26.0, 2.8, 0.07),
]

GATE2_CHAPTER_FRAMES = [56, 150, 222, 302, 372, 428, 482, 536, 598, 666, 720, 778, 848, 955]

# Pour simulation specs (every FLIP domain aligns 1:1 with scene frames)
POUR_SPECS = [
    {
        "cid": "ch4a", "emitter": "jigger", "side": 1.0,
        "pour_start": 356, "hero": 372, "ch_end": 399,
        "viscous": False, "viscosity": 0.0, "surface_tension": 0.002,
        "pool_top": 0.018, "vel_mag": (0.19, 0.48),
        "color_hex": "#DEC828", "abs_hex": "#8F7808", "abs_dens": 48.0,
        "sc_hex": "#FFE848", "sc_dens": 2.2, "trans": 0.96, "ior": 1.336,
    },
    {
        "cid": "ch4b", "emitter": "jigger", "side": -1.0,
        "pour_start": 412, "hero": 428, "ch_end": 453,
        "viscous": True, "viscosity": 0.0010, "surface_tension": 0.003,
        "pool_top": 0.028, "vel_mag": (0.18, 0.45),
        "color_hex": "#FFF6DE", "abs_hex": "#D8A448", "abs_dens": 16.0,
        "sc_hex": "#FFF2CE", "sc_dens": 0.9, "trans": 0.98, "ior": 1.38,
    },
    {
        "cid": "ch4c", "emitter": "jigger", "side": 1.0,
        "pour_start": 466, "hero": 482, "ch_end": 508,
        "viscous": True, "viscosity": 0.0013, "surface_tension": 0.003,
        "pool_top": 0.040, "vel_mag": (0.18, 0.45),
        "color_hex": "#EC6C14", "abs_hex": "#B43604", "abs_dens": 68.0,
        "sc_hex": "#FF9428", "sc_dens": 2.8, "trans": 0.95, "ior": 1.36,
    },
    {
        "cid": "ch4d", "emitter": "jigger", "side": 1.0,
        "pour_start": 520, "hero": 536, "ch_end": 562,
        "viscous": True, "viscosity": 0.0018, "surface_tension": 0.0035,
        "pool_top": 0.050, "vel_mag": (0.18, 0.44),
        "color_hex": "#DF1E30", "abs_hex": "#8A0614", "abs_dens": 95.0,
        "sc_hex": "#FF1E32", "sc_dens": 3.5, "trans": 0.94, "ior": 1.36,
    },
    {
        "cid": "ch7", "emitter": "kettle", "side": 1.0,
        "pour_start": 704, "hero": 720, "ch_end": 742,
        "viscous": False, "viscosity": 0.0, "surface_tension": 0.0015,
        "pool_top": 0.066, "vel_mag": (0.22, 0.58),
        "color_hex": "#E26C24", "abs_hex": "#A63208", "abs_dens": 22.0,
        "sc_hex": "#FFAA54", "sc_dens": 1.2, "trans": 0.97, "ior": 1.333,
    },
]

# 14 diverse cameras (f/8.5-f/11.0, real DOF focused on teapot, ~68-80% framing variety)
SHOT_SPECS = {
    # cid: (f0, f1, lens_mm, fstop, roll_deg, cam_start, cam_end, tgt_start, tgt_end)
    "ch0":  (1,   106, 48.0,  9.5, 0.0, (-0.115, -0.500, 0.072), ( 0.055, -0.440, 0.088), ( 0.004,  0.000, 0.115), ( 0.004,  0.000, 0.118)),
    "ch1":  (107, 185, 62.0,  9.5, 0.0, (-0.230, -0.370, 0.155), (-0.175, -0.335, 0.145), (-0.044,  0.000, 0.120), (-0.040,  0.000, 0.118)),
    "ch2":  (186, 257, 46.0, 11.0, 0.0, ( 0.032, -0.175, 0.450), (-0.018, -0.150, 0.420), ( 0.002,  0.000, 0.068), ( 0.002,  0.000, 0.068)),
    "ch3":  (258, 338, 78.0, 11.0, 0.0, (-0.105, -0.345, 0.118), (-0.055, -0.320, 0.108), (-0.008, -0.010, 0.056), (-0.006, -0.008, 0.056)),
    "ch4a": (339, 399, 64.0,  9.0, 0.0, ( 0.115, -0.515, 0.168), ( 0.065, -0.505, 0.162), ( 0.022, -0.012, 0.128), ( 0.016, -0.012, 0.128)),
    "ch4b": (400, 453, 56.0,  9.0, 0.0, (-0.105, -0.470, 0.092), (-0.062, -0.455, 0.100), (-0.006, -0.010, 0.132), (-0.006, -0.010, 0.132)),
    "ch4c": (454, 508, 66.0,  9.0, 0.0, ( 0.210, -0.465, 0.178), ( 0.085, -0.505, 0.165), ( 0.008, -0.010, 0.126), ( 0.010, -0.010, 0.126)),
    "ch4d": (509, 562, 76.0, 10.0, 0.0, ( 0.055, -0.595, 0.160), ( 0.028, -0.575, 0.156), ( 0.012, -0.015, 0.126), ( 0.010, -0.015, 0.126)),
    "ch5":  (563, 633, 52.0, 10.0, 0.0, ( 0.135, -0.270, 0.395), (-0.115, -0.275, 0.380), ( 0.002,  0.000, 0.072), ( 0.002,  0.000, 0.072)),
    "ch6":  (634, 696, 54.0,  9.5, 0.0, (-0.340, -0.320, 0.190), (-0.285, -0.340, 0.180), ( 0.008,  0.000, 0.138), ( 0.006,  0.000, 0.136)),
    "ch7":  (697, 742, 58.0,  9.0, 6.0, ( 0.205, -0.455, 0.135), ( 0.145, -0.440, 0.142), ( 0.002,  0.000, 0.126), ( 0.004,  0.000, 0.126)),
    "ch8":  (743, 813, 56.0,  9.5, 0.0, ( 0.255, -0.425, 0.200), (-0.235, -0.400, 0.138), ( 0.005,  0.000, 0.126), ( 0.005,  0.000, 0.126)),
    "ch9a": (814, 875, 48.0,  9.5, 0.0, (-0.155, -0.480, 0.105), (-0.085, -0.465, 0.116), ( 0.000,  0.000, 0.132), ( 0.000,  0.000, 0.134)),
    "ch9b": (876, 1000, 50.0,  9.5, 0.0, ( 0.135, -0.555, 0.175), (-0.105, -0.615, 0.188), ( 0.000,  0.000, 0.134), ( 0.000,  0.000, 0.132)),
}

# Camera-space multi-plane typography layout (front plates placed ~0.09m in front of teapot so DOF keeps them sharp!)
# Entries: (distance_m, width_fraction, off_x, off_y, enter_motion)
TYPO_PLACEMENTS = {
    "ch0":  {"mode": "back",  "back":  (0.68, 0.94,  0.00,  0.22, "scale_pop")},
    "ch1":  {"mode": "front", "front": (0.31, 0.92,  0.02,  0.06, "slide_right")},
    "ch2":  {"mode": "front", "front": (0.34, 0.94,  0.00,  0.19, "drop_down")},
    "ch3":  {"mode": "split", "back":  (0.56, 0.86,  0.00,  0.21, "scale_pop"),
                              "front": (0.25, 0.92,  0.00, -0.10, "slide_left")},
    "ch4a": {"mode": "back",  "back":  (0.68, 0.94, -0.06,  0.24, "slide_right")},
    "ch4b": {"mode": "front", "front": (0.34, 0.90,  0.10,  0.22, "rise_up")},
    "ch4c": {"mode": "back",  "back":  (0.68, 0.92, -0.09,  0.25, "slide_left")},
    "ch4d": {"mode": "back",  "back":  (0.70, 0.88, -0.10,  0.22, "drop_down")},
    "ch5":  {"mode": "split", "back":  (0.62, 0.88,  0.00,  0.22, "rise_up"),
                              "front": (0.33, 0.92,  0.00, -0.12, "slide_left")},
    "ch6":  {"mode": "front", "front": (0.35, 0.94,  0.00,  0.22, "drop_down")},
    "ch7":  {"mode": "back",  "back":  (0.66, 0.94, -0.05,  0.24, "slide_right")},
    "ch8":  {"mode": "split", "back":  (0.68, 0.96,  0.00,  0.25, "parallax_r2l"),
                              "front": (0.34, 0.92,  0.00, -0.18, "parallax_l2r")},
    "ch9a": {"mode": "back",  "back":  (0.70, 0.96,  0.00,  0.23, "rise_up")},
}


# ---------------------------------------------------------------------------
# Core helpers
# ---------------------------------------------------------------------------

def srgb(hex_str: str) -> tuple[float, float, float]:
    h = hex_str.lstrip("#")
    vals = [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple((c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4) for c in vals)


def set_input(node, names, val):
    if isinstance(names, str):
        names = (names,)
    for n in names:
        if n in node.inputs:
            node.inputs[n].default_value = val
            return node.inputs[n]
    return None


def load_image(path: Path, colorspace: str = "sRGB"):
    for img in bpy.data.images:
        if img.filepath and Path(bpy.path.abspath(img.filepath)) == path:
            img.colorspace_settings.name = colorspace
            return img
    img = bpy.data.images.load(str(path))
    img.colorspace_settings.name = colorspace
    return img


def get_col(name: str):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def link_obj(obj, col=None):
    col = col or bpy.context.scene.collection
    if obj.name not in col.objects:
        col.objects.link(obj)
    return obj


def shade_smooth(obj):
    if obj.type == "MESH":
        for p in obj.data.polygons:
            p.use_smooth = True


def shade_flat(obj):
    if obj.type == "MESH":
        for p in obj.data.polygons:
            p.use_smooth = False


def recalc_normals(bm: bmesh.types.BMesh):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)


def make_empty(name: str, loc=(0, 0, 0), col=None):
    obj = bpy.data.objects.new(name, None)
    obj.location = loc
    return link_obj(obj, col)


def aim_at(obj, target, track_axis="TRACK_NEGATIVE_Z", up_axis="UP_Y"):
    c = obj.constraints.new("TRACK_TO")
    c.target = target
    c.track_axis = track_axis
    c.up_axis = up_axis
    return c


def key_prop(obj, data_path: str, frame: int, interp: str = "BEZIER"):
    obj.keyframe_insert(data_path=data_path, frame=frame)
    if obj.animation_data and obj.animation_data.action:
        for fc in obj.animation_data.action.fcurves:
            if fc.data_path == data_path:
                for kp in fc.keyframe_points:
                    if int(round(kp.co.x)) == frame:
                        kp.interpolation = interp


def key_socket(sock, frame: int, value=None, interp: str = "BEZIER"):
    if value is not None:
        sock.default_value = value
    sock.keyframe_insert(data_path="default_value", frame=frame)
    nt = sock.id_data
    if nt.animation_data and nt.animation_data.action:
        for fc in nt.animation_data.action.fcurves:
            if fc.data_path == sock.path_from_id("default_value"):
                for kp in fc.keyframe_points:
                    if int(round(kp.co.x)) == frame:
                        kp.interpolation = interp


def key_vis_hierarchy(root, visible_ranges: list[tuple[int, int]], total_end: int = TOTAL_FRAMES):
    objs = [root] + list(root.children_recursive)
    events: dict[int, bool] = {1: False}
    for f0, f1 in visible_ranges:
        if f0 > 1:
            events[f0 - 1] = False
        events[f0] = True
        if f1 < total_end:
            events[f1 + 1] = False
    for obj in objs:
        for frame in sorted(events.keys()):
            hidden = not events[frame]
            obj.hide_render = hidden
            obj.hide_viewport = hidden
            obj.keyframe_insert("hide_render", frame=frame)
            obj.keyframe_insert("hide_viewport", frame=frame)
        if obj.animation_data and obj.animation_data.action:
            for fc in obj.animation_data.action.fcurves:
                if fc.data_path in ("hide_render", "hide_viewport"):
                    for kp in fc.keyframe_points:
                        kp.interpolation = "CONSTANT"


def catmull_rom_2d(pts: list[tuple[float, float]], samples_per_seg: int = 5) -> list[tuple[float, float]]:
    if len(pts) < 3:
        return pts
    out: list[tuple[float, float]] = []
    ext = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for s in range(samples_per_seg):
            t = s / samples_per_seg
            t2, t3 = t * t, t * t * t
            r = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            z = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((max(0.0, r), z))
    out.append(pts[-1])
    return out


def screw_lathe(name: str, profile_rz: list[tuple[float, float]], steps: int = 96, subsurf: int = 1, col=None, apply_mods: bool = False):
    bm = bmesh.new()
    verts = [bm.verts.new((r, 0.0, z)) for r, z in profile_rz]
    for a, b in zip(verts[:-1], verts[1:]):
        bm.edges.new((a, b))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col)

    sc = obj.modifiers.new("Screw", "SCREW")
    sc.axis = "Z"
    sc.angle = 2.0 * math.pi
    sc.steps = steps
    sc.render_steps = steps
    sc.use_merge_vertices = True
    sc.merge_threshold = 0.00012
    sc.use_normal_calculate = True
    sc.use_smooth_shade = True

    if subsurf > 0:
        ss = obj.modifiers.new("Subsurf", "SUBSURF")
        ss.levels = subsurf
        ss.render_levels = subsurf

    if apply_mods:
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        ev = obj.evaluated_get(deps)
        new_mesh = bpy.data.meshes.new_from_object(ev)
        obj.modifiers.clear()
        old = obj.data
        obj.data = new_mesh
        obj.data.name = name
        if old.users == 0:
            bpy.data.meshes.remove(old)
        bm2 = bmesh.new()
        bm2.from_mesh(obj.data)
        recalc_normals(bm2)
        bm2.to_mesh(obj.data)
        bm2.free()
        shade_smooth(obj)
    return obj


def set_caustics_flag(obj, caster: bool = False, receiver: bool = False):
    if hasattr(obj, "cycles"):
        if hasattr(obj.cycles, "is_caustics_caster"):
            obj.cycles.is_caustics_caster = caster
        if hasattr(obj.cycles, "is_caustics_receiver"):
            obj.cycles.is_caustics_receiver = receiver


def set_light_caustics(light_obj, enabled: bool = True):
    if hasattr(light_obj.data, "cycles") and hasattr(light_obj.data.cycles, "is_caustics_light"):
        light_obj.data.cycles.is_caustics_light = enabled


# ---------------------------------------------------------------------------
# Cycles + AgX + Shadow Caustics Setup (also re-callable after open_mainfile)
# ---------------------------------------------------------------------------

def reset_scene(fps: int = FPS, res_x: int = RES_X, res_y: int = RES_Y):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.fps = fps
    s.render.resolution_x = res_x
    s.render.resolution_y = res_y
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGB"
    s.render.image_settings.color_depth = "8"
    s.render.image_settings.compression = 15
    s.frame_start = 1
    s.frame_end = TOTAL_FRAMES
    return s


def activate_cycles_gpu_prefs():
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    backend_used = "CPU"
    active_devs = []
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            gpus = []
            for dev in prefs.devices:
                use_it = (dev.type == backend)
                dev.use = use_it
                if use_it:
                    gpus.append(dev.name)
            if not gpus:
                for dev in prefs.devices:
                    use_it = (dev.type != "CPU")
                    dev.use = use_it
                    if use_it:
                        gpus.append(dev.name)
            if gpus:
                backend_used = backend
                active_devs = gpus
                s.cycles.device = "GPU"
                break
        except Exception as e:
            print(f"[GPU] backend {backend} unavailable: {e}", flush=True)
    if not active_devs:
        s.cycles.device = "CPU"
    if hasattr(s.cycles, "denoising_use_gpu"):
        try:
            s.cycles.denoising_use_gpu = (backend_used in ("OPTIX", "CUDA"))
        except Exception as e:
            print(f"[GPU] denoising_use_gpu fallback CPU: {e}", flush=True)
    return backend_used, active_devs


def setup_cycles_agx(samples: int = 64, adaptive_threshold: float = 0.025, exposure: float = -0.10):
    s = bpy.context.scene
    backend_used, active_devs = activate_cycles_gpu_prefs()

    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = adaptive_threshold
    s.cycles.adaptive_min_samples = max(8, min(20, samples // 2))
    s.cycles.seed = 0
    if hasattr(s.cycles, "use_animated_seed"):
        s.cycles.use_animated_seed = False

    s.cycles.use_denoising = True
    s.cycles.denoiser = "OPENIMAGEDENOISE"
    s.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    if hasattr(s.cycles, "denoising_prefilter"):
        s.cycles.denoising_prefilter = "ACCURATE"

    s.cycles.max_bounces = 16
    s.cycles.diffuse_bounces = 4
    s.cycles.glossy_bounces = 10
    s.cycles.transmission_bounces = 14
    s.cycles.transparent_max_bounces = 24
    s.cycles.volume_bounces = 2
    if hasattr(s.cycles, "volume_step_rate"):
        s.cycles.volume_step_rate = 1.2
    if hasattr(s.cycles, "volume_max_steps"):
        s.cycles.volume_max_steps = 64

    s.cycles.caustics_reflective = True
    s.cycles.caustics_refractive = True
    s.cycles.sample_clamp_direct = 16.0
    s.cycles.sample_clamp_indirect = 8.0
    s.cycles.blur_glossy = 0.08
    s.render.use_persistent_data = True
    s.render.use_motion_blur = False

    # Activate AgX directly (bl_rna.enum_items returns ['NONE'] in headless Blender 4.2)
    vt = s.view_settings
    for cand_vt in ("AgX", "Filmic"):
        try:
            vt.view_transform = cand_vt
            break
        except Exception as e:
            print(f"[COLOR] view_transform '{cand_vt}' failed: {e}", flush=True)
    for cand_lk in ("AgX - Medium High Contrast", "Medium High Contrast", "None"):
        try:
            vt.look = cand_lk
            break
        except Exception:
            continue
    vt.exposure = exposure
    vt.gamma = 1.0
    print(
        f"[CYCLES] backend={backend_used} devices={active_devs} samples={samples} adaptive={adaptive_threshold} "
        f"caustics=(ref:{s.cycles.caustics_reflective},refr:{s.cycles.caustics_refractive}) "
        f"view_transform='{vt.view_transform}' look='{vt.look}' exposure={vt.exposure:.2f}",
        flush=True,
    )
    return backend_used, active_devs


# ---------------------------------------------------------------------------
# Photorealistic PBR Shaders
# ---------------------------------------------------------------------------

def mat_crystal_glass_v3(name="Mat_CrystalGlass_v3", roughness=0.006):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_input(bsdf, "Base Color", (0.992, 0.996, 0.990, 1.0))
    set_input(bsdf, ("Transmission Weight", "Transmission"), 1.0)
    set_input(bsdf, "IOR", 1.50)
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, ("Specular IOR Level", "Specular"), 0.55)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.14)
    set_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.004)
    vol = nt.nodes.new("ShaderNodeVolumeAbsorption")
    vol.inputs["Color"].default_value = (*srgb("#F4FAF2"), 1.0)
    vol.inputs["Density"].default_value = 1.8
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return m


def mat_crystal_knob(name="Mat_CrystalKnob"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_input(bsdf, "Base Color", (1.0, 0.995, 0.985, 1.0))
    set_input(bsdf, ("Transmission Weight", "Transmission"), 1.0)
    set_input(bsdf, "IOR", 1.66)
    set_input(bsdf, "Roughness", 0.004)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.25)
    set_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.003)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def mat_condensation(name="Mat_Condensation"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_input(bsdf, "Base Color", (0.99, 0.995, 1.0, 1.0))
    set_input(bsdf, ("Transmission Weight", "Transmission"), 1.0)
    set_input(bsdf, "IOR", 1.333)
    set_input(bsdf, "Roughness", 0.015)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def mat_micro_bubble(name="Mat_MicroBubble"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    glass = nt.nodes.new("ShaderNodeBsdfGlass")
    glass.inputs["Color"].default_value = (1.0, 0.99, 0.96, 1.0)
    glass.inputs["Roughness"].default_value = 0.010
    glass.inputs["IOR"].default_value = 1.08
    nt.links.new(glass.outputs["BSDF"], out.inputs["Surface"])
    return m


def mat_gold(name="Mat_ChampagneGold", hex_col="#E8C678", roughness=0.09):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    set_input(bsdf, "Base Color", (*srgb(hex_col), 1.0))
    set_input(bsdf, "Metallic", 1.0)
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, ("Anisotropic",), 0.18)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 320.0
    ns.inputs["Detail"].default_value = 4.0
    rm = nt.nodes.new("ShaderNodeMapRange")
    rm.inputs["To Min"].default_value = max(0.04, roughness - 0.02)
    rm.inputs["To Max"].default_value = roughness + 0.03
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], rm.inputs["Value"])
    nt.links.new(rm.outputs["Result"], bsdf.inputs["Roughness"])
    return m


def mat_brushed_steel(name="Mat_BrushedSteel_Jigger", hex_col="#D8DDE2", roughness=0.21):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    set_input(bsdf, "Base Color", (*srgb(hex_col), 1.0))
    set_input(bsdf, "Metallic", 1.0)
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, ("Anisotropic",), 0.55)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (12.0, 12.0, 420.0)
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 10.0
    ns.inputs["Detail"].default_value = 5.0
    ns.inputs["Roughness"].default_value = 0.6
    rm = nt.nodes.new("ShaderNodeMapRange")
    rm.inputs["To Min"].default_value = max(0.08, roughness - 0.07)
    rm.inputs["To Max"].default_value = roughness + 0.07
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.055
    bp.inputs["Distance"].default_value = 0.00025
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], rm.inputs["Value"])
    nt.links.new(rm.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(ns.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def mat_matte_black_metal(name="Mat_MatteBlackKettle"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    set_input(bsdf, "Base Color", (*srgb("#181615"), 1.0))
    set_input(bsdf, "Metallic", 0.72)
    set_input(bsdf, "Roughness", 0.36)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.08)
    return m


def mat_matte_rubber(name="Mat_MatteRubber"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    set_input(bsdf, "Base Color", (*srgb("#0B0B0D"), 1.0))
    set_input(bsdf, "Metallic", 0.0)
    set_input(bsdf, "Roughness", 0.78)
    set_input(bsdf, ("Specular IOR Level", "Specular"), 0.14)
    return m


def mat_walnut_prop(name="Mat_WalnutProp"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    set_input(bsdf, "Roughness", 0.36)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.22)
    wp = TEX_DIR / "walnut_wood.png"
    bp_p = TEX_DIR / "walnut_wood_bump.png"
    if wp.exists():
        tx = nt.nodes.new("ShaderNodeTexImage")
        tx.image = load_image(wp, "sRGB")
        nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        set_input(bsdf, "Base Color", (*srgb("#3C2112"), 1.0))
    if bp_p.exists():
        tb = nt.nodes.new("ShaderNodeTexImage")
        tb.image = load_image(bp_p, "Non-Color")
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = 0.20
        bp.inputs["Distance"].default_value = 0.0012
        nt.links.new(tb.outputs["Color"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def mat_wax(name="Mat_CandleWax"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    set_input(bsdf, "Base Color", (*srgb("#FFF4DF"), 1.0))
    set_input(bsdf, "Roughness", 0.36)
    set_input(bsdf, ("Subsurface Weight", "Subsurface"), 0.72)
    set_input(bsdf, "Subsurface Scale", 0.015)
    return m


def mat_flame(name="Mat_CandleFlame"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.08
    ramp.color_ramp.elements[0].color = (*srgb("#FFF6D0"), 1.0)
    e1 = ramp.color_ramp.elements.new(0.42)
    e1.color = (*srgb("#FFA62B"), 1.0)
    ramp.color_ramp.elements[1].position = 0.90
    ramp.color_ramp.elements[1].color = (*srgb("#E0450C"), 1.0)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 38.0
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 0.95
    mr.inputs["To Min"].default_value = 0.95
    mr.inputs["To Max"].default_value = 0.15
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(mr.outputs["Result"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def mat_flip_liquid(spec: dict):
    name = f"Mat_FLIP_{spec['cid']}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_input(bsdf, "Base Color", (*srgb(spec["color_hex"]), 1.0))
    set_input(bsdf, ("Transmission Weight", "Transmission"), spec["trans"])
    set_input(bsdf, "IOR", spec["ior"])
    set_input(bsdf, "Roughness", 0.016)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.30)
    set_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.008)

    v_abs = nt.nodes.new("ShaderNodeVolumeAbsorption")
    v_abs.inputs["Color"].default_value = (*srgb(spec["abs_hex"]), 1.0)
    v_abs.inputs["Density"].default_value = spec["abs_dens"]
    v_sc = nt.nodes.new("ShaderNodeVolumeScatter")
    v_sc.inputs["Color"].default_value = (*srgb(spec["sc_hex"]), 1.0)
    v_sc.inputs["Density"].default_value = spec["sc_dens"]
    v_sc.inputs["Anisotropy"].default_value = 0.65
    v_add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(v_abs.outputs["Volume"], v_add.inputs[0])
    nt.links.new(v_sc.outputs["Volume"], v_add.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    nt.links.new(v_add.outputs["Shader"], out.inputs["Volume"])
    return m


def mat_amber_tea_v3(name="Mat_AmberTea_v3"):
    """Dynamic Beer-Lambert tea (NO shadow-ray cheat, real caustics caster) with vortex ripple bump."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.name = "LiquidBSDF"
    set_input(bsdf, "Base Color", (*srgb("#FFF2DC"), 1.0))
    set_input(bsdf, "Roughness", 0.010)
    set_input(bsdf, "IOR", 1.34)
    set_input(bsdf, ("Transmission Weight", "Transmission"), 1.0)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.22)
    set_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.008)

    # Top-surface animated ripple bump
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    top_mask = nt.nodes.new("ShaderNodeMapRange")
    top_mask.inputs["From Min"].default_value = 0.65
    top_mask.inputs["From Max"].default_value = 0.95
    top_mask.inputs["To Min"].default_value = 0.0
    top_mask.inputs["To Max"].default_value = 1.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.name = "RippleScroll"
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 28.0
    ns.inputs["Detail"].default_value = 4.0
    ns.inputs["Distortion"].default_value = 0.8
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.0014

    v_abs = nt.nodes.new("ShaderNodeVolumeAbsorption")
    v_abs.name = "LiquidAbs"
    v_abs.inputs["Color"].default_value = (*srgb("#B85206"), 1.0)
    v_abs.inputs["Density"].default_value = 18.0
    v_sc = nt.nodes.new("ShaderNodeVolumeScatter")
    v_sc.name = "LiquidScatter"
    v_sc.inputs["Color"].default_value = (*srgb("#F59A28"), 1.0)
    v_sc.inputs["Density"].default_value = 0.8
    v_sc.inputs["Anisotropy"].default_value = 0.62
    v_add = nt.nodes.new("ShaderNodeAddShader")

    nt.links.new(geo.outputs["Normal"], sep_n.inputs["Vector"])
    nt.links.new(sep_n.outputs["Z"], top_mask.inputs["Value"])
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], mul.inputs[0])
    nt.links.new(top_mask.outputs["Result"], mul.inputs[1])
    nt.links.new(mul.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(v_abs.outputs["Volume"], v_add.inputs[0])
    nt.links.new(v_sc.outputs["Volume"], v_add.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    nt.links.new(v_add.outputs["Shader"], out.inputs["Volume"])
    return m


def mat_orange_flesh(name="Mat_OrangeFlesh"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    set_input(bsdf, "IOR", 1.36)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.0)
    set_input(bsdf, ("Specular IOR Level", "Specular"), 0.08)
    set_input(bsdf, ("Subsurface Weight", "Subsurface"), 0.36)
    set_input(bsdf, "Subsurface Scale", 0.006)
    set_input(bsdf, ("Transmission Weight", "Transmission"), 0.14)
    set_input(bsdf, "Roughness", 0.56)
    for key, fn, cs in (("Base Color", "orange_flesh_albedo.png", "sRGB"), ("Roughness", "orange_flesh_rough.png", "Non-Color")):
        p = TEX_DIR / fn
        if p.exists():
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = load_image(p, cs)
            nt.links.new(t.outputs["Color"], bsdf.inputs[key])
    bp_p = TEX_DIR / "orange_flesh_bump.png"
    if bp_p.exists():
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = load_image(bp_p, "Non-Color")
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = 0.44
        bp.inputs["Distance"].default_value = 0.0022
        nt.links.new(t.outputs["Color"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def mat_orange_peel(name="Mat_OrangePeel"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    set_input(bsdf, "Roughness", 0.62)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.0)
    set_input(bsdf, ("Specular IOR Level", "Specular"), 0.08)
    set_input(bsdf, ("Subsurface Weight", "Subsurface"), 0.18)
    set_input(bsdf, "Subsurface Scale", 0.003)
    ap_p = TEX_DIR / "orange_peel_albedo.png"
    if ap_p.exists():
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = load_image(ap_p, "sRGB")
        nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    bp_p = TEX_DIR / "orange_peel_bump.png"
    if bp_p.exists():
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = load_image(bp_p, "Non-Color")
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = 0.48
        bp.inputs["Distance"].default_value = 0.0018
        nt.links.new(t.outputs["Color"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def mat_mint_leaf(name="Mat_MintLeaf"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    set_input(bsdf, "Roughness", 0.46)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.0)
    set_input(bsdf, ("Specular IOR Level", "Specular"), 0.14)
    set_input(bsdf, ("Subsurface Weight", "Subsurface"), 0.36)
    set_input(bsdf, "Subsurface Scale", 0.005)
    ap_p = TEX_DIR / "mint_leaf_albedo.png"
    if ap_p.exists():
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = load_image(ap_p, "sRGB")
        nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    bp_p = TEX_DIR / "mint_leaf_bump.png"
    if bp_p.exists():
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = load_image(bp_p, "Non-Color")
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = 0.46
        bp.inputs["Distance"].default_value = 0.0016
        nt.links.new(t.outputs["Color"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def mat_earl_grey(name="Mat_EarlGreyLeaf", bergamot=False):
    key = f"{name}_Berg" if bergamot else name
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    if bergamot:
        set_input(bsdf, "Base Color", (*srgb("#2F5498"), 1.0))
        set_input(bsdf, "Roughness", 0.56)
    else:
        set_input(bsdf, "Base Color", (*srgb("#180F0A"), 1.0))
        set_input(bsdf, "Roughness", 0.52)
        set_input(bsdf, ("Specular IOR Level", "Specular"), 0.16)
    return m


def mat_dark_table_v3(name="Mat_DarkWalnutTable_v3"):
    """Darker roasted-walnut artisan tabletop with radial vignette so right side never blows out."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    set_input(bsdf, "Roughness", 0.90)
    set_input(bsdf, ("Specular IOR Level", "Specular"), 0.015)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.0)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (3.2, 3.2, 1.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    dist = nt.nodes.new("ShaderNodeVectorMath")
    dist.operation = "DISTANCE"
    dist.inputs[1].default_value = (0.0, 0.0, 0.0)
    vig = nt.nodes.new("ShaderNodeMapRange")
    vig.interpolation_type = "SMOOTHSTEP"
    vig.inputs["From Min"].default_value = 0.14
    vig.inputs["From Max"].default_value = 0.68
    vig.inputs["To Min"].default_value = 0.0
    vig.inputs["To Max"].default_value = 1.0
    mx_vig = nt.nodes.new("ShaderNodeMix")
    mx_vig.data_type = "RGBA"
    mx_vig.inputs[7].default_value = (*srgb("#080503"), 1.0)

    ap_p = TEX_DIR / "walnut_wood.png"
    if ap_p.exists():
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = load_image(ap_p, "sRGB")
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value = 0.92
        hsv.inputs["Value"].default_value = 0.042
        nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
        nt.links.new(t.outputs["Color"], hsv.inputs["Color"])
        nt.links.new(hsv.outputs["Color"], mx_vig.inputs[6])
    else:
        mx_vig.inputs[6].default_value = (*srgb("#120A06"), 1.0)

    nt.links.new(tc.outputs["Object"], dist.inputs[0])
    nt.links.new(dist.outputs["Value"], vig.inputs["Value"])
    nt.links.new(vig.outputs["Result"], mx_vig.inputs[0])
    nt.links.new(mx_vig.outputs[2], bsdf.inputs["Base Color"])

    bp_p = TEX_DIR / "walnut_wood_bump.png"
    if bp_p.exists():
        tb = nt.nodes.new("ShaderNodeTexImage")
        tb.image = load_image(bp_p, "Non-Color")
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = 0.34
        bp.inputs["Distance"].default_value = 0.0024
        rm = nt.nodes.new("ShaderNodeMapRange")
        rm.inputs["To Min"].default_value = 0.88
        rm.inputs["To Max"].default_value = 0.96
        nt.links.new(mp.outputs["Vector"], tb.inputs["Vector"])
        nt.links.new(tb.outputs["Color"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
        nt.links.new(tb.outputs["Color"], rm.inputs["Value"])
        nt.links.new(rm.outputs["Result"], bsdf.inputs["Roughness"])
    return m


def mat_moody_cyclorama(name="Mat_MoodyCyclorama"):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    out = nt.nodes["Material Output"]
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    dist = nt.nodes.new("ShaderNodeVectorMath")
    dist.operation = "DISTANCE"
    dist.inputs[1].default_value = (0.0, 0.0, 0.24)
    gmap = nt.nodes.new("ShaderNodeMapRange")
    gmap.interpolation_type = "SMOOTHSTEP"
    gmap.inputs["From Min"].default_value = 1.24
    gmap.inputs["From Max"].default_value = 1.68
    gmap.inputs["To Min"].default_value = 1.0
    gmap.inputs["To Max"].default_value = 0.0
    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.name = "StageColors"
    mix_col.data_type = "RGBA"
    mix_col.inputs[6].default_value = (*srgb("#1A110B"), 1.0)
    mix_col.inputs[7].default_value = (*srgb("#5C3B22"), 1.0)
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 140.0
    ns.inputs["Detail"].default_value = 4.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.025
    bump.inputs["Distance"].default_value = 0.0008

    # Camera/transmission-only subtle emission so chapter hues stay rich behind type & glass without washing out shadows
    lp = nt.nodes.new("ShaderNodeLightPath")
    ray_or = nt.nodes.new("ShaderNodeMath"); ray_or.operation = "MAXIMUM"
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 0.58
    mix_sh = nt.nodes.new("ShaderNodeMixShader")

    nt.links.new(tc.outputs["Object"], dist.inputs[0])
    nt.links.new(dist.outputs["Value"], gmap.inputs["Value"])
    nt.links.new(gmap.outputs["Result"], mix_col.inputs[0])
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(mix_col.outputs[2], em.inputs["Color"])
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(lp.outputs["Is Camera Ray"], ray_or.inputs[0])
    nt.links.new(lp.outputs["Is Transmission Ray"], ray_or.inputs[1])
    nt.links.new(ray_or.outputs["Value"], mix_sh.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    set_input(bsdf, "Roughness", 0.94)
    set_input(bsdf, ("Specular IOR Level", "Specular"), 0.04)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.0)
    return m


def mat_volumetric_steam(name="Mat_BacklitSteam_v3", height=0.20):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    pv = nt.nodes.new("ShaderNodeVolumePrincipled")
    pv.inputs["Color"].default_value = (*srgb("#FFF4E4"), 1.0)
    pv.inputs["Anisotropy"].default_value = 0.72
    pv.inputs["Emission Strength"].default_value = 0.0

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    z_norm = nt.nodes.new("ShaderNodeMapRange")
    z_norm.inputs["From Min"].default_value = 0.0
    z_norm.inputs["From Max"].default_value = height
    z_norm.inputs["To Min"].default_value = 0.0
    z_norm.inputs["To Max"].default_value = 1.0

    v_ramp = nt.nodes.new("ShaderNodeValToRGB")
    v_ramp.color_ramp.interpolation = "B_SPLINE"
    v_ramp.color_ramp.elements[0].position = 0.0
    v_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    e1 = v_ramp.color_ramp.elements.new(0.18)
    e1.color = (1.0, 1.0, 1.0, 1.0)
    e2 = v_ramp.color_ramp.elements.new(0.54)
    e2.color = (0.50, 0.50, 0.50, 1.0)
    v_ramp.color_ramp.elements[1].position = 0.92
    v_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)

    comb_xy = nt.nodes.new("ShaderNodeCombineXYZ")
    r_len = nt.nodes.new("ShaderNodeVectorMath"); r_len.operation = "LENGTH"
    r_max = nt.nodes.new("ShaderNodeMapRange")
    r_max.inputs["From Min"].default_value = 0.0
    r_max.inputs["From Max"].default_value = 1.0
    r_max.inputs["To Min"].default_value = 0.036
    r_max.inputs["To Max"].default_value = 0.088
    r_div = nt.nodes.new("ShaderNodeMath"); r_div.operation = "DIVIDE"
    r_fade = nt.nodes.new("ShaderNodeMapRange")
    r_fade.interpolation_type = "SMOOTHSTEP"
    r_fade.inputs["From Min"].default_value = 0.14
    r_fade.inputs["From Max"].default_value = 0.94
    r_fade.inputs["To Min"].default_value = 1.0
    r_fade.inputs["To Max"].default_value = 0.0

    mp = nt.nodes.new("ShaderNodeMapping")
    mp.name = "SteamScroll"
    mp.inputs["Scale"].default_value = (1.3, 1.3, 0.85)
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 14.0
    ns.inputs["Detail"].default_value = 6.0
    ns.inputs["Roughness"].default_value = 0.60
    ns.inputs["Distortion"].default_value = 1.45
    n_map = nt.nodes.new("ShaderNodeMapRange")
    n_map.interpolation_type = "SMOOTHSTEP"
    n_map.inputs["From Min"].default_value = 0.46
    n_map.inputs["From Max"].default_value = 0.82
    n_map.inputs["To Min"].default_value = 0.0
    n_map.inputs["To Max"].default_value = 1.0

    m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY"
    m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "MULTIPLY"
    ds = nt.nodes.new("ShaderNodeMath"); ds.name = "DensityScale"; ds.operation = "MULTIPLY"; ds.inputs[1].default_value = 2.0

    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], z_norm.inputs["Value"])
    nt.links.new(z_norm.outputs["Result"], v_ramp.inputs["Fac"])
    nt.links.new(z_norm.outputs["Result"], r_max.inputs["Value"])
    nt.links.new(sep.outputs["X"], comb_xy.inputs["X"])
    nt.links.new(sep.outputs["Y"], comb_xy.inputs["Y"])
    nt.links.new(comb_xy.outputs["Vector"], r_len.inputs[0])
    nt.links.new(r_len.outputs["Value"], r_div.inputs[0])
    nt.links.new(r_max.outputs["Result"], r_div.inputs[1])
    nt.links.new(r_div.outputs["Value"], r_fade.inputs["Value"])
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], n_map.inputs["Value"])
    nt.links.new(v_ramp.outputs["Color"], m1.inputs[0])
    nt.links.new(r_fade.outputs["Result"], m1.inputs[1])
    nt.links.new(m1.outputs["Value"], m2.inputs[0])
    nt.links.new(n_map.outputs["Result"], m2.inputs[1])
    nt.links.new(m2.outputs["Value"], ds.inputs[0])
    nt.links.new(ds.outputs["Value"], pv.inputs["Density"])
    nt.links.new(pv.outputs["Volume"], out.inputs["Volume"])
    return m


def mat_neg_fill(name="Mat_NegFillCard"):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    set_input(bsdf, "Base Color", (0.008, 0.008, 0.009, 1.0))
    set_input(bsdf, "Roughness", 0.95)
    set_input(bsdf, ("Specular IOR Level", "Specular"), 0.02)
    return m


def mat_typo_plate(png_path: Path, emission_strength: float = 1.04, is_front: bool = False):
    m = bpy.data.materials.new(f"Mat_{png_path.stem}{'_FG' if is_front else ''}")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = load_image(png_path, "sRGB")
    tex.extension = "CLIP"
    lp = nt.nodes.new("ShaderNodeLightPath")
    alpha_val = nt.nodes.new("ShaderNodeValue"); alpha_val.name = "AlphaMul"; alpha_val.outputs[0].default_value = 1.0
    fac_mul1 = nt.nodes.new("ShaderNodeMath"); fac_mul1.operation = "MULTIPLY"
    fac_mul2 = nt.nodes.new("ShaderNodeMath"); fac_mul2.operation = "MULTIPLY"
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = emission_strength
    trans = nt.nodes.new("ShaderNodeBsdfTransparent"); trans.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    mix = nt.nodes.new("ShaderNodeMixShader")

    nt.links.new(tex.outputs["Alpha"], fac_mul1.inputs[0])
    if is_front:
        nt.links.new(lp.outputs["Is Camera Ray"], fac_mul1.inputs[1])
    else:
        ray_or = nt.nodes.new("ShaderNodeMath"); ray_or.operation = "MAXIMUM"
        nt.links.new(lp.outputs["Is Camera Ray"], ray_or.inputs[0])
        nt.links.new(lp.outputs["Is Transmission Ray"], ray_or.inputs[1])
        nt.links.new(ray_or.outputs["Value"], fac_mul1.inputs[1])
    nt.links.new(fac_mul1.outputs["Value"], fac_mul2.inputs[0])
    nt.links.new(alpha_val.outputs[0], fac_mul2.inputs[1])
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    nt.links.new(fac_mul2.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m


# ---------------------------------------------------------------------------
# Teapot Geometry + Exact Inner Profile + Progressive Meniscus Liquid
# ---------------------------------------------------------------------------

def _teapot_outer_control_pts() -> list[tuple[float, float]]:
    return [
        (0.000, 0.000), (0.044, 0.000), (0.056, 0.0025), (0.068, 0.009),
        (0.078, 0.022), (0.0835, 0.038), (0.084, 0.054), (0.0805, 0.071),
        (0.073, 0.086), (0.0625, 0.099), (0.0568, 0.109), (0.0564, 0.121),
        (0.0568, 0.1285),
    ]


def _teapot_outer_smooth() -> list[tuple[float, float]]:
    return catmull_rom_2d(_teapot_outer_control_pts(), samples_per_seg=4)


def teapot_inner_radius_at(z: float) -> float:
    pts = _teapot_outer_smooth()
    wall = 0.0025
    if z <= 0.0052:
        return 0.041
    for (r0, z0), (r1, z1) in zip(pts[:-1], pts[1:]):
        if z0 <= z <= z1 and z1 > z0:
            t = (z - z0) / (z1 - z0)
            return max(0.01, (r0 + (r1 - r0) * t) - wall)
    return 0.0543


def _liquid_profile_verts(height: float, n_side: int = 24, n_top: int = 8, segs: int = 80) -> list[tuple[float, float, float]]:
    """Fixed-topology coordinates with +2.2mm upward capillary meniscus curve."""
    z0 = 0.0055
    verts = [(0.0, 0.0, z0)]
    rz_rings = []
    for i in range(n_side):
        z = z0 + (height - z0) * (i / (n_side - 1))
        r = teapot_inner_radius_at(z) + 0.0002
        rz_rings.append((r, z))
    top_r = teapot_inner_radius_at(height) + 0.0002
    rz_rings.append((top_r, height + 0.0022))
    rz_rings.append((top_r * 0.96, height + 0.0010))
    rz_rings.append((top_r * 0.90, height + 0.0002))
    for k in range(n_top - 1, 0, -1):
        frac = k / n_top
        wave = 0.0005 * math.sin(frac * 4.2 * math.pi)
        rz_rings.append((top_r * 0.86 * frac, height + wave))
    for r, z in rz_rings:
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            verts.append((r * math.cos(a), r * math.sin(a), z))
    verts.append((0.0, 0.0, height - 0.0003))
    return verts


def build_progressive_liquid(col, mat):
    n_side, n_top, segs = 24, 8, 80
    n_rings = n_side + 3 + (n_top - 1)
    base_verts = _liquid_profile_verts(0.010, n_side, n_top, segs)
    faces = []
    for s in range(segs):
        ns = (s + 1) % segs
        faces.append((0, 1 + ns, 1 + s))
    for ri in range(n_rings - 1):
        o0 = 1 + ri * segs
        o1 = 1 + (ri + 1) * segs
        for s in range(segs):
            ns = (s + 1) % segs
            faces.append((o0 + s, o0 + ns, o1 + ns, o1 + s))
    top_pole = len(base_verts) - 1
    last_o = 1 + (n_rings - 1) * segs
    for s in range(segs):
        ns = (s + 1) % segs
        faces.append((last_o + s, last_o + ns, top_pole))
    mesh = bpy.data.meshes.new("Teapot_Liquid")
    mesh.from_pydata(base_verts, [], faces)
    mesh.update()
    bm = bmesh.new(); bm.from_mesh(mesh); recalc_normals(bm); bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new("Teapot_Liquid", mesh)
    shade_smooth(obj)
    obj.data.materials.append(mat)
    set_caustics_flag(obj, caster=True, receiver=False)
    link_obj(obj, col)

    obj.shape_key_add(name="Basis", from_mix=False)
    stages = [("to_4a", 0.018), ("to_4b", 0.028), ("to_4c", 0.040), ("to_4d", 0.050), ("to_mid", 0.072), ("to_full", 0.094)]
    prev = base_verts
    sk_map = {}
    for sk_name, h in stages:
        cur = _liquid_profile_verts(h, n_side, n_top, segs)
        sk = obj.shape_key_add(name=sk_name, from_mix=False)
        sk.value = 0.0
        for idx, (bv, pv, cv) in enumerate(zip(base_verts, prev, cur)):
            sk.data[idx].co = (bv[0] + (cv[0] - pv[0]), bv[1] + (cv[1] - pv[1]), bv[2] + (cv[2] - pv[2]))
        sk_map[sk_name] = sk
        prev = cur
    return obj, sk_map


def build_teapot_v3(col):
    rig = make_empty("TeapotRig", (0, 0, 0), col)
    glass_mat = mat_crystal_glass_v3()
    gold_mat = mat_gold()
    steel_mat = mat_brushed_steel("Mat_SpoutCoilSteel", "#DCE0E6", 0.12)
    crystal_mat = mat_crystal_knob()

    outer = _teapot_outer_smooth()
    wall = 0.0025
    inner = [(max(0.0, r - wall), z) for r, z in reversed(outer[1:]) if z > 0.0050]
    inner += [(0.036, 0.0058), (0.0, 0.0052)]
    lip_mid_r = outer[-1][0] - wall * 0.5
    profile = outer + [
        (outer[-1][0] - 0.0002, outer[-1][1] + 0.0014),
        (lip_mid_r, outer[-1][1] + 0.0021),
        (outer[-1][0] - wall + 0.0002, outer[-1][1] + 0.0014),
    ] + inner
    body = screw_lathe("Teapot_GlassBody", profile, steps=96, subsurf=1, col=col, apply_mods=True)
    body.data.materials.append(glass_mat)
    body.parent = rig
    set_caustics_flag(body, caster=True, receiver=False)

    # Slender beveled glass spout + stainless coil strainer
    bm = bmesh.new()
    segs = 48
    stations = [(0.000, 0.0160, 0.0138), (0.010, 0.0150, 0.0130), (0.026, 0.0139, 0.0120), (0.044, 0.0130, 0.0112), (0.056, 0.0126, 0.0108)]
    out_rings, in_rings = [], []
    for z, ro, ri in stations:
        o_r, i_r = [], []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            shear = ((z - 0.044) / 0.012) * 0.0038 * math.cos(a) if z >= 0.044 else 0.0
            beak = ((z - 0.044) / 0.012) * 0.0022 * (max(0.0, -math.cos(a)) ** 4) if z >= 0.044 else 0.0
            o_r.append(bm.verts.new(((ro + beak) * math.cos(a), ro * math.sin(a), z + shear)))
            i_r.append(bm.verts.new(((ri + beak * 0.7) * math.cos(a), ri * math.sin(a), z + shear)))
        out_rings.append(o_r)
        in_rings.append(i_r)
    z_top, ro_t, ri_t = stations[-1]
    rm = 0.5 * (ro_t + ri_t)
    mid_ring = [bm.verts.new(((rm + 0.00187 * (max(0.0, -math.cos(2 * math.pi * k / segs)) ** 4)) * math.cos(2 * math.pi * k / segs), rm * math.sin(2 * math.pi * k / segs), z_top + 0.0038 * math.cos(2 * math.pi * k / segs) + 0.0010)) for k in range(segs)]
    for r0, r1 in zip(out_rings[:-1], out_rings[1:]):
        for k in range(segs):
            nk = (k + 1) % segs
            bm.faces.new((r0[k], r0[nk], r1[nk], r1[k]))
    for r0, r1 in zip(in_rings[:-1], in_rings[1:]):
        for k in range(segs):
            nk = (k + 1) % segs
            bm.faces.new((r0[nk], r0[k], r1[k], r1[nk]))
    for k in range(segs):
        nk = (k + 1) % segs
        bm.faces.new((out_rings[-1][k], out_rings[-1][nk], mid_ring[nk], mid_ring[k]))
        bm.faces.new((mid_ring[k], mid_ring[nk], in_rings[-1][nk], in_rings[-1][k]))
        bm.faces.new((in_rings[0][k], in_rings[0][nk], out_rings[0][nk], out_rings[0][k]))
    recalc_normals(bm)
    smesh = bpy.data.meshes.new("Teapot_Spout"); bm.to_mesh(smesh); bm.free()
    spout = bpy.data.objects.new("Teapot_Spout", smesh)
    spout.data.materials.append(glass_mat)
    shade_smooth(spout)
    spout.location = (-0.068, 0.0, 0.065)
    spout.rotation_euler = (0.0, -math.pi * 0.5 + math.radians(37.0), 0.0)
    link_obj(spout, col).parent = rig
    set_caustics_flag(spout, caster=True, receiver=False)

    cv = bpy.data.curves.new("SpoutCoilCurve", "CURVE")
    cv.dimensions = "3D"; cv.bevel_depth = 0.00055; cv.bevel_resolution = 6
    sp = cv.splines.new("POLY"); n_pts = 140; sp.points.add(n_pts - 1)
    for i in range(n_pts):
        t = i / (n_pts - 1); ang = t * 8.0 * 2.0 * math.pi
        sp.points[i].co = (0.0098 * math.cos(ang), 0.0098 * math.sin(ang), 0.002 + t * 0.017, 1.0)
    coil = bpy.data.objects.new("Teapot_SpoutStrainer", cv)
    coil.data.materials.append(steel_mat)
    coil.location = spout.location.copy()
    coil.rotation_euler = spout.rotation_euler.copy()
    link_obj(coil, col).parent = rig

    # Champagne-gold curved ribbon handle
    prof_cv = bpy.data.curves.new("HandleProfile", "CURVE"); prof_cv.dimensions = "2D"
    psp = prof_cv.splines.new("POLY"); psp.use_cyclic_u = True; psp.points.add(19)
    for i in range(20):
        a = 2.0 * math.pi * i / 20; ca, sa = math.cos(a), math.sin(a)
        psp.points[i].co = (math.copysign(abs(ca) ** 0.72, ca) * 0.0014, math.copysign(abs(sa) ** 0.72, sa) * 0.0030, 0.0, 1.0)
    prof_obj = bpy.data.objects.new("HandleProfileObj", prof_cv)
    link_obj(prof_obj, col); prof_obj.hide_render = True; prof_obj.hide_viewport = True

    h_cv = bpy.data.curves.new("HandleCurve", "CURVE")
    h_cv.dimensions = "3D"; h_cv.resolution_u = 40; h_cv.bevel_mode = "OBJECT"
    h_cv.bevel_object = prof_obj; h_cv.use_fill_caps = True
    bsp = h_cv.splines.new("BEZIER")
    pts_h = [
        ((0.0562, 0.0, 0.108), (0.048, 0.0, 0.107), (0.075, 0.0, 0.116)),
        ((0.120, 0.0, 0.102), (0.101, 0.0, 0.116), (0.136, 0.0, 0.086)),
        ((0.131, 0.0, 0.053), (0.139, 0.0, 0.072), (0.119, 0.0, 0.032)),
        ((0.0745, 0.0, 0.024), (0.098, 0.0, 0.022), (0.068, 0.0, 0.025)),
    ]
    bsp.bezier_points.add(len(pts_h) - 1)
    for bp, (co, hl, hr) in zip(bsp.bezier_points, pts_h):
        bp.co = co; bp.handle_left = hl; bp.handle_right = hr
    handle = bpy.data.objects.new("Teapot_GoldHandle", h_cv)
    handle.data.materials.append(gold_mat)
    link_obj(handle, col).parent = rig

    for cname, loc, rot in [
        ("HandleFillet_Top", (0.057, 0.0, 0.108), (0.0, math.radians(80), 0.0)),
        ("HandleFillet_Bot", (0.0755, 0.0, 0.024), (0.0, math.radians(96), 0.0)),
    ]:
        fo = screw_lathe(cname, [(0.0052, -0.0020), (0.0050, 0.0002), (0.0036, 0.0018), (0.0028, 0.0032), (0.0, 0.0032)], steps=40, subsurf=1, col=col, apply_mods=True)
        fo.data.materials.append(gold_mat)
        fo.scale = (0.72, 1.15, 1.0); fo.location = loc; fo.rotation_euler = rot; fo.parent = rig

    # Interior condensation droplets
    rng = random.Random(303)
    bm_d = bmesh.new()
    for _ in range(115):
        z = rng.uniform(0.088, 0.124)
        ang = rng.uniform(0.0, 2.0 * math.pi)
        r = teapot_inner_radius_at(z) - 0.0005
        rad = rng.uniform(0.00045, 0.00135)
        sx, sy, sz = rad * 0.72, rad, rad * rng.uniform(1.0, 1.45)
        mat = Matrix.Translation((r * math.cos(ang), r * math.sin(ang), z)) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Diagonal((sx, sy, sz, 1.0))
        bmesh.ops.create_icosphere(bm_d, subdivisions=1, radius=1.0, matrix=mat)
    recalc_normals(bm_d)
    dmesh = bpy.data.meshes.new("Teapot_Condensation"); bm_d.to_mesh(dmesh); bm_d.free()
    cond = bpy.data.objects.new("Teapot_Condensation", dmesh)
    cond.data.materials.append(mat_condensation())
    shade_smooth(cond)
    link_obj(cond, col).parent = rig

    # LidRig in WORLD SPACE (seated on teapot mouth ch0 & ch9a..9b; grounded right table ch1..ch7; hovered ch8)
    lid_rig = make_empty("LidRig", (0.0, 0.0, 0.1285), col)
    lid_prof = [
        (0.000, 0.000), (0.0445, 0.000), (0.0468, 0.0010), (0.0472, 0.0038), (0.0465, 0.0056),
        (0.0445, 0.0062), (0.0135, 0.0062), (0.0112, 0.0074), (0.0102, 0.0094),
        (0.0074, 0.0110), (0.0092, 0.0128), (0.0092, 0.0144), (0.0062, 0.0160),
        (0.0058, 0.0196), (0.0086, 0.0220), (0.0086, 0.0238), (0.0062, 0.0252),
        (0.0094, 0.0276), (0.0096, 0.0294), (0.000, 0.0294),
    ]
    lid_obj = screw_lathe("Teapot_GoldLid", lid_prof, steps=96, subsurf=1, col=col, apply_mods=True)
    lid_obj.data.materials.append(gold_mat); lid_obj.parent = lid_rig
    bm_k = bmesh.new(); bmesh.ops.create_icosphere(bm_k, subdivisions=2, radius=0.0155)
    for v in bm_k.verts:
        v.co.z *= 0.94; v.co.z += 0.0432
    bmesh.ops.bevel(bm_k, geom=list(bm_k.edges), offset=0.00022, segments=1, affect="EDGES", clamp_overlap=True)
    recalc_normals(bm_k)
    km = bpy.data.meshes.new("Teapot_CrystalKnob"); bm_k.to_mesh(km); bm_k.free()
    ko = bpy.data.objects.new("Teapot_CrystalKnob", km)
    shade_flat(ko); ko.data.materials.append(crystal_mat)
    set_caustics_flag(ko, caster=True, receiver=False)
    link_obj(ko, col).parent = lid_rig

    liq_mat = mat_amber_tea_v3()
    liq, sk = build_progressive_liquid(col, liq_mat)
    liq.parent = rig

    return {"rig": rig, "body": body, "spout": spout, "lid": lid_rig, "cond": cond, "liquid": liq, "liquid_mat": liq_mat, "sk": sk}


# ---------------------------------------------------------------------------
# Realistic Orange Half-Slices, Single-Mesh Mint Sprigs & Props
# ---------------------------------------------------------------------------

def build_orange_slice_mesh(name: str, radius=0.033, thickness=0.0072, arc_deg=182.0, col=None):
    bm = bmesh.new(); uv_layer = bm.loops.layers.uv.new("UVMap")
    segs_a, segs_r = 44, 10; arc = math.radians(arc_deg); a0 = -arc * 0.5
    top_rings, bot_rings = [], []
    for ir in range(segs_r + 1):
        rf = ir / segs_r; r = max(0.0004, rf * radius); ht = 0.5 * thickness * (1.0 - 0.14 * (rf ** 6))
        tr, br = [], []
        for ia in range(segs_a + 1):
            a = a0 + (ia / segs_a) * arc; x, y = r * math.sin(a), r * math.cos(a)
            tr.append(bm.verts.new((x, y, ht))); br.append(bm.verts.new((x, y, -ht)))
        top_rings.append(tr); bot_rings.append(br)
    uv_of = lambda rf, ang: (0.5 + 0.48 * rf * math.sin(ang), 0.5 + 0.48 * rf * math.cos(ang))
    for ir in range(segs_r):
        rf0, rf1 = ir / segs_r, (ir + 1) / segs_r
        for ia in range(segs_a):
            ang0, ang1 = a0 + (ia / segs_a) * arc, a0 + ((ia + 1) / segs_a) * arc
            ft = bm.faces.new((top_rings[ir][ia], top_rings[ir + 1][ia], top_rings[ir + 1][ia + 1], top_rings[ir][ia + 1]))
            ft.material_index = 0
            for lp, uv in zip(ft.loops, [uv_of(rf0, ang0), uv_of(rf1, ang0), uv_of(rf1, ang1), uv_of(rf0, ang1)]):
                lp[uv_layer].uv = uv
            fb = bm.faces.new((bot_rings[ir][ia + 1], bot_rings[ir + 1][ia + 1], bot_rings[ir + 1][ia], bot_rings[ir][ia]))
            fb.material_index = 0
            for lp, uv in zip(fb.loops, [uv_of(rf0, ang1), uv_of(rf1, ang1), uv_of(rf1, ang0), uv_of(rf0, ang0)]):
                lp[uv_layer].uv = uv
    for ia in range(segs_a):
        f_r = bm.faces.new((top_rings[-1][ia], bot_rings[-1][ia], bot_rings[-1][ia + 1], top_rings[-1][ia + 1]))
        f_r.material_index = 1
        u0, u1 = ia / segs_a, (ia + 1) / segs_a
        for lp, uv in zip(f_r.loops, [(u0, 1.0), (u0, 0.0), (u1, 0.0), (u1, 1.0)]):
            lp[uv_layer].uv = uv
    for ir in range(segs_r):
        f1 = bm.faces.new((top_rings[ir + 1][0], bot_rings[ir + 1][0], bot_rings[ir][0], top_rings[ir][0])); f1.material_index = 0
        f2 = bm.faces.new((top_rings[ir][-1], bot_rings[ir][-1], bot_rings[ir + 1][-1], top_rings[ir + 1][-1])); f2.material_index = 0
        for lp in list(f1.loops) + list(f2.loops):
            lp[uv_layer].uv = (0.5, 0.5)
    recalc_normals(bm)
    mesh = bpy.data.meshes.new(name); bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat_orange_flesh())
    obj.data.materials.append(mat_orange_peel())
    shade_smooth(obj)
    return link_obj(obj, col)


def _add_mint_leaf_to_bm(bm, uv_layer, length, width, curl, xform: Matrix):
    nu, nv = 10, 16; grid = []
    for iv in range(nv + 1):
        v = iv / nv; w_env = math.sin(math.pi * (v ** 0.78)); tooth = 0.0
        if 0.08 < v < 0.94:
            phase = (v * 9.5) % 1.0
            tooth = 0.14 * (phase ** 0.6 if phase < 0.72 else (1.0 - phase) / 0.28)
        half_w = 0.5 * width * w_env * (0.94 + tooth); row = []
        for iu in range(nu + 1):
            u = iu / nu; du = u - 0.5
            vein_coord = v * 12.0 - abs(du) * 10.0
            pucker = 0.0010 * (math.sin(vein_coord * math.pi) ** 2) * (1.0 - abs(du) * 1.4)
            z = (-0.0085 * curl * ((v - 0.30) ** 2)) + (0.0040 * abs(du)) + pucker
            row.append(bm.verts.new(xform @ Vector((du * 2.0 * half_w, v * length, z))))
        grid.append(row)
    for iv in range(nv):
        for iu in range(nu):
            f = bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
            for lp, uv in zip(f.loops, [(iu / nu, iv / nv), ((iu + 1) / nu, iv / nv), ((iu + 1) / nu, (iv + 1) / nv), (iu / nu, (iv + 1) / nv)]):
                lp[uv_layer].uv = uv


def build_mint_sprig_mesh(name: str, scale: float = 0.90, col=None):
    bm = bmesh.new(); uv_layer = bm.loops.layers.uv.new("UVMap")
    for loc, rot, sc, curl in [
        ((0.0, 0.0, 0.0), (0.20, 0.05, 0.08), 1.04 * scale, 1.15),
        ((0.0, 0.0, 0.002), (0.28, 0.14, 1.28), 0.92 * scale, 0.95),
        ((0.0, 0.0, 0.002), (0.24, -0.12, -1.32), 0.88 * scale, 1.05),
        ((0.0, 0.004, 0.005), (0.45, 0.08, 2.75), 0.70 * scale, 0.88),
        ((0.0, 0.005, 0.006), (0.50, -0.10, -2.45), 0.64 * scale, 1.10),
    ]:
        xf = Matrix.Translation(loc) @ Matrix.Rotation(rot[2], 4, "Z") @ Matrix.Rotation(rot[1], 4, "Y") @ Matrix.Rotation(rot[0], 4, "X")
        _add_mint_leaf_to_bm(bm, uv_layer, 0.032 * sc, 0.020 * sc, curl, xf)
    recalc_normals(bm)
    mesh = bpy.data.meshes.new(name); bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat_mint_leaf())
    mod = obj.modifiers.new("Solidify", "SOLIDIFY"); mod.thickness = 0.0006
    shade_smooth(obj)
    return link_obj(obj, col)


def build_earl_grey_leaves(col, count=75, seed=84):
    rng = random.Random(seed)
    black_mat = mat_earl_grey(bergamot=False)
    blue_mat = mat_earl_grey(bergamot=True)
    leaves = []
    for i in range(count):
        is_berg = (i % 10 == 0)
        bm = bmesh.new(); segs = 6
        length = rng.uniform(0.009, 0.016) if not is_berg else rng.uniform(0.005, 0.008)
        width = rng.uniform(0.0019, 0.0032); curve_amt = rng.uniform(0.002, 0.005); twist_amt = rng.uniform(0.7, 2.4)
        prev = None
        for s_i in range(segs + 1):
            t = s_i / segs; w = width * math.sin(math.pi * max(0.08, min(0.95, t)))
            cx = (t - 0.5) * length; cy = curve_amt * math.sin(t * math.pi); ang = t * twist_amt
            dx, dy = -w * 0.5 * math.sin(ang), w * 0.5 * math.cos(ang)
            v0 = bm.verts.new((cx + dx, cy + dy * 0.3, -w * 0.5 * math.cos(ang)))
            v1 = bm.verts.new((cx - dx, cy - dy * 0.3, w * 0.5 * math.cos(ang)))
            if prev:
                bm.faces.new((prev[0], prev[1], v1, v0))
            prev = (v0, v1)
        recalc_normals(bm)
        mesh = bpy.data.meshes.new(f"TeaLeaf_{i}"); bm.to_mesh(mesh); bm.free()
        obj = bpy.data.objects.new(f"TeaLeaf_{i}", mesh)
        obj.data.materials.append(blue_mat if is_berg else black_mat)
        mod = obj.modifiers.new("Sol", "SOLIDIFY"); mod.thickness = 0.00045
        shade_smooth(obj); link_obj(obj, col); leaves.append(obj)
    return leaves


def build_fine_bubbles(col, count=180, z_min=0.020, z_max=0.092, nozzle_xy=(0.028, 0.0), seed=88):
    rng = random.Random(seed); bm = bmesh.new()
    for i in range(count):
        if i < int(count * 0.52):
            ang = rng.uniform(0.0, 2.0 * math.pi); rr = rng.uniform(0.003, 0.024)
            x, y, z = nozzle_xy[0] + rr * math.cos(ang), nozzle_xy[1] + rr * math.sin(ang), rng.uniform(0.032, z_max)
            rad = rng.uniform(0.00035, 0.00095)
        elif i < int(count * 0.80):
            ang = rng.uniform(0.0, 2.0 * math.pi); rr = rng.uniform(0.012, 0.056)
            x, y, z = rr * math.cos(ang), rr * math.sin(ang), rng.uniform(z_min, z_max)
            rad = rng.uniform(0.00035, 0.00085)
        else:
            ang = rng.uniform(0.0, 2.0 * math.pi); rr = rng.uniform(0.036, 0.054)
            x, y, z = rr * math.cos(ang), rr * math.sin(ang), rng.uniform(z_max - 0.001, z_max + 0.001)
            rad = rng.uniform(0.00045, 0.00105)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rad, matrix=Matrix.Translation((x, y, z)))
    recalc_normals(bm)
    mesh = bpy.data.meshes.new("MicroBubbles"); bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new("MicroBubbles", mesh)
    obj.data.materials.append(mat_micro_bubble())
    obj.visible_shadow = False; shade_smooth(obj)
    return link_obj(obj, col)


def build_muddler(col):
    rig = make_empty("MuddlerRig", (0, 0, 0), col)
    h_obj = screw_lathe("Muddler_Walnut", [(0.0, 0.024), (0.013, 0.024), (0.0135, 0.045), (0.0110, 0.095), (0.0138, 0.155), (0.0175, 0.195), (0.0168, 0.220), (0.010, 0.230), (0.0, 0.232)], steps=48, subsurf=1, col=col)
    h_obj.data.materials.append(mat_walnut_prop()); h_obj.parent = rig
    n_obj = screw_lathe("Muddler_Collar", [(0.0, 0.014), (0.0135, 0.014), (0.0146, 0.016), (0.0146, 0.025), (0.0135, 0.026), (0.0, 0.026)], steps=48, subsurf=0, col=col)
    n_obj.data.materials.append(mat_gold("Mat_MuddlerGold", "#E0B964", 0.12)); n_obj.parent = rig
    hd_obj = screw_lathe("Muddler_Head", [(0.0, 0.0), (0.0155, 0.0), (0.0168, 0.003), (0.0165, 0.014), (0.013, 0.015), (0.0, 0.015)], steps=48, subsurf=0, col=col)
    hd_obj.data.materials.append(mat_matte_rubber()); hd_obj.parent = rig
    return rig


def build_jigger_mesh(col):
    rig = make_empty("JiggerRig", (0.062, 0.0, 0.262), col)
    prof = [
        (0.0190, -0.052), (0.0202, -0.050), (0.0168, -0.032), (0.0122, -0.014), (0.0085, -0.002),
        (0.0085, 0.002), (0.0135, 0.016), (0.0215, 0.044), (0.0258, 0.068), (0.0268, 0.070),
        (0.0246, 0.070), (0.0200, 0.044), (0.0120, 0.016), (0.0070, 0.003), (0.0, 0.002),
    ]
    body = screw_lathe("Jigger_Body", prof, steps=64, subsurf=1, col=col, apply_mods=True)
    body.data.materials.append(mat_brushed_steel()); body.parent = rig
    band = screw_lathe("Jigger_GoldBand", [(0.0, -0.0045), (0.0092, -0.0045), (0.0104, -0.0038), (0.0104, 0.0038), (0.0092, 0.0045), (0.0, 0.0045)], steps=48, subsurf=0, col=col, apply_mods=True)
    band.data.materials.append(mat_gold("Mat_JiggerGold", "#E6BE68", 0.10)); band.parent = rig
    return rig


def jigger_pose(side: float):
    """Exact approved -114/+114 deg bell jigger pour pose (side=+1 right pouring left; -1 mirrored)."""
    loc = Vector((side * 0.062, 0.0, 0.262))
    rot = (0.0, math.radians(-114.0 * side), 0.0)
    mw = Matrix.Translation(loc) @ Matrix.Rotation(rot[1], 4, "Y")
    lip_world = mw @ Vector((-0.0255 * side, 0.0, 0.069))
    inflow_world = mw @ Vector((-0.0175 * side, 0.0, 0.0575))
    eff_loc = mw @ Vector((-0.036 * side, 0.0, 0.044))
    return loc, rot, lip_world, inflow_world, eff_loc


def build_gooseneck_kettle_spout(col):
    """Sleek matte-black & champagne-gold gooseneck kettle spout entering upper-right for ch7."""
    rig = make_empty("KettleRig", (0, 0, 0), col)
    black_mat = mat_matte_black_metal()
    gold_mat = mat_gold("Mat_KettleGold", "#E5BE68", 0.10)
    cv = bpy.data.curves.new("KettleNeckCurve", "CURVE")
    cv.dimensions = "3D"; cv.bevel_depth = 0.0072; cv.bevel_resolution = 12; cv.resolution_u = 36
    bsp = cv.splines.new("BEZIER")
    pts = [
        ((0.024, 0.0, 0.220), (0.010, 0.0, 0.214), (0.044, 0.0, 0.228)),
        ((0.072, 0.0, 0.268), (0.055, 0.0, 0.242), (0.095, 0.0, 0.292)),
        ((0.155, 0.0, 0.292), (0.125, 0.0, 0.305), (0.185, 0.0, 0.275)),
    ]
    bsp.bezier_points.add(len(pts) - 1)
    for bp, (co, hl, hr) in zip(bsp.bezier_points, pts):
        bp.co, bp.handle_left, bp.handle_right = co, hl, hr
    neck = bpy.data.objects.new("Kettle_Gooseneck", cv)
    neck.data.materials.append(black_mat)
    link_obj(neck, col).parent = rig

    tip = screw_lathe("Kettle_GoldTip", [(0.0056, -0.005), (0.0074, -0.005), (0.0080, 0.001), (0.0068, 0.006), (0.0052, 0.006)], steps=40, subsurf=0, col=col, apply_mods=True)
    tip.data.materials.append(gold_mat)
    tip.location = (0.024, 0.0, 0.220)
    tip.rotation_euler = (0.0, math.radians(-112.0), 0.0)
    tip.parent = rig
    return rig, Vector((0.020, 0.0, 0.216)), Vector((0.024, 0.0, 0.220))


def build_bar_spoon(col):
    rig = make_empty("BarSpoonRig", (0, 0, 0), col)
    gold = mat_gold("Mat_SpoonGold", "#EBC46A", 0.07)
    for k, phase in enumerate((0.0, math.pi)):
        cv = bpy.data.curves.new(f"SpoonShaft_{k}", "CURVE")
        cv.dimensions = "3D"; cv.bevel_depth = 0.0017; cv.bevel_resolution = 6
        sp = cv.splines.new("POLY"); sp.points.add(79)
        for i in range(80):
            t = i / 79; z = 0.032 + t * 0.255; twist = t * 13.0 * math.pi + phase
            rr = 0.0019 if t < 0.88 else 0.0019 * (1.0 - (t - 0.88) / 0.12)
            sp.points[i].co = (rr * math.cos(twist), rr * math.sin(twist), z, 1.0)
        obj = bpy.data.objects.new(f"SpoonShaft_{k}", cv)
        obj.data.materials.append(gold); link_obj(obj, col).parent = rig
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=1.0)
    for v in bm.verts:
        v.co.x *= 0.011; v.co.y *= 0.0038; v.co.z *= 0.019
        if v.co.y > 0.0012:
            v.co.y -= (0.019 - abs(v.co.z)) * 0.08
        v.co.z += 0.018
    recalc_normals(bm)
    mesh = bpy.data.meshes.new("SpoonBowl"); bm.to_mesh(mesh); bm.free()
    bowl = bpy.data.objects.new("SpoonBowl", mesh); bowl.data.materials.append(gold)
    shade_smooth(bowl); link_obj(bowl, col).parent = rig
    return rig


def build_steam_wand(col):
    rig = make_empty("SteamWandRig", (0, 0, 0), col)
    chrome = mat_brushed_steel("Mat_WandChrome", "#E8ECEF", 0.09)
    brass = mat_gold("Mat_WandBrass", "#DEB45A", 0.14)
    rubber = mat_matte_rubber()
    cv = bpy.data.curves.new("WandPipe", "CURVE")
    cv.dimensions = "3D"; cv.bevel_depth = 0.0032; cv.bevel_resolution = 12
    bsp = cv.splines.new("BEZIER")
    pts = [
        ((0.0, 0.0, 0.012), (0.0, 0.0, -0.015), (0.0, 0.0, 0.055)),
        ((0.022, 0.0, 0.135), (0.004, 0.0, 0.095), (0.044, 0.0, 0.178)),
        ((0.145, 0.0, 0.365), (0.088, 0.0, 0.275), (0.184, 0.0, 0.415)),
    ]
    bsp.bezier_points.add(len(pts) - 1)
    for bp, (co, hl, hr) in zip(bsp.bezier_points, pts):
        bp.co, bp.handle_left, bp.handle_right = co, hl, hr
    pipe = bpy.data.objects.new("Wand_Pipe", cv); pipe.data.materials.append(chrome)
    link_obj(pipe, col).parent = rig
    cv2 = bpy.data.curves.new("WandGrip", "CURVE")
    cv2.dimensions = "3D"; cv2.bevel_depth = 0.0052; cv2.bevel_resolution = 12
    sp2 = cv2.splines.new("BEZIER"); sp2.bezier_points.add(1)
    sp2.bezier_points[0].co, sp2.bezier_points[0].handle_left, sp2.bezier_points[0].handle_right = (0.009, 0.0, 0.082), (0.004, 0.0, 0.062), (0.014, 0.0, 0.102)
    sp2.bezier_points[1].co, sp2.bezier_points[1].handle_left, sp2.bezier_points[1].handle_right = (0.032, 0.0, 0.155), (0.022, 0.0, 0.135), (0.042, 0.0, 0.175)
    grip = bpy.data.objects.new("Wand_Grip", cv2); grip.data.materials.append(rubber)
    link_obj(grip, col).parent = rig
    nozzle = screw_lathe("Wand_Nozzle", [(0.0, 0.0), (0.0042, 0.0012), (0.0052, 0.0045), (0.0052, 0.0115), (0.0042, 0.0140), (0.0, 0.0140)], steps=32, subsurf=0, col=col)
    nozzle.data.materials.append(brass); nozzle.parent = rig
    return rig


def build_candle_warmer(col):
    rig = make_empty("CandleWarmerRig", (0, 0, 0), col)
    gold = mat_gold("Mat_WarmerGold", "#DFB35C", 0.13)
    glass = mat_crystal_glass_v3("Mat_WarmerGlass", roughness=0.014)
    steel = mat_brushed_steel("Mat_TealightCup", "#C8CED4", 0.22)
    base = screw_lathe("Warmer_Base", [(0.0, 0.0), (0.068, 0.0), (0.072, 0.004), (0.068, 0.008), (0.025, 0.008), (0.022, 0.011), (0.0, 0.011)], steps=72, subsurf=1, col=col)
    base.data.materials.append(gold); base.parent = rig
    top_ring = screw_lathe("Warmer_TopRing", [(0.048, 0.053), (0.066, 0.053), (0.069, 0.0565), (0.066, 0.060), (0.050, 0.060), (0.048, 0.0565), (0.048, 0.053)], steps=72, subsurf=1, col=col)
    top_ring.data.materials.append(gold); top_ring.parent = rig
    for i in range(6):
        ang = 2.0 * math.pi * i / 6.0
        cv = bpy.data.curves.new(f"WarmerArch_{i}", "CURVE")
        cv.dimensions = "3D"; cv.bevel_depth = 0.0028; cv.bevel_resolution = 6
        sp = cv.splines.new("BEZIER"); sp.bezier_points.add(1)
        sp.bezier_points[0].co = (0.064 * math.cos(ang), 0.064 * math.sin(ang), 0.007)
        sp.bezier_points[0].handle_left = (0.064 * math.cos(ang), 0.064 * math.sin(ang), 0.002)
        sp.bezier_points[0].handle_right = (0.072 * math.cos(ang), 0.072 * math.sin(ang), 0.025)
        sp.bezier_points[1].co = (0.063 * math.cos(ang), 0.063 * math.sin(ang), 0.056)
        sp.bezier_points[1].handle_left = (0.071 * math.cos(ang), 0.071 * math.sin(ang), 0.039)
        sp.bezier_points[1].handle_right = (0.063 * math.cos(ang), 0.063 * math.sin(ang), 0.060)
        pillar = bpy.data.objects.new(f"WarmerPillar_{i}", cv); pillar.data.materials.append(gold)
        link_obj(pillar, col).parent = rig
    shield = screw_lathe("Warmer_GlassShield", [(0.052, 0.009), (0.052, 0.052), (0.050, 0.052), (0.050, 0.009), (0.052, 0.009)], steps=64, subsurf=0, col=col, apply_mods=True)
    shield.data.materials.append(glass); set_caustics_flag(shield, caster=True, receiver=False); shield.parent = rig
    cup = screw_lathe("Tealight_Cup", [(0.0, 0.011), (0.019, 0.011), (0.020, 0.023), (0.0192, 0.023), (0.0185, 0.012), (0.0, 0.012)], steps=48, subsurf=0, col=col)
    cup.data.materials.append(steel); cup.parent = rig
    wax = screw_lathe("Tealight_Wax", [(0.0, 0.0125), (0.0185, 0.0125), (0.0185, 0.0215), (0.016, 0.0205), (0.0, 0.0200)], steps=48, subsurf=0, col=col)
    wax.data.materials.append(mat_wax()); wax.parent = rig
    flame = screw_lathe("Tealight_Flame", [(0.0, 0.022), (0.0042, 0.025), (0.0052, 0.030), (0.0036, 0.037), (0.0014, 0.044), (0.0, 0.048)], steps=32, subsurf=0, col=col)
    flame.data.materials.append(mat_flame()); flame.visible_shadow = False; flame.parent = rig
    ld = bpy.data.lights.new("CandlePointLight", "POINT")
    ld.color = srgb("#FF9B32"); ld.energy = 16.0; ld.shadow_soft_size = 0.014
    lobj = bpy.data.objects.new("CandlePointLight", ld)
    lobj.location = (0.0, 0.0, 0.036); set_light_caustics(lobj, True)
    link_obj(lobj, col).parent = rig
    return {"rig": rig, "flame": flame, "light": lobj, "top_z": 0.060}


def build_volumetric_steam(col, height=0.20):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, 0.0, height * 0.5)) @ Matrix.Diagonal((0.20, 0.20, height, 1.0)))
    sm = bpy.data.meshes.new("SteamVolumeDomain"); bm.to_mesh(sm); bm.free()
    dom = bpy.data.objects.new("SteamVolumeDomain", sm)
    mat = mat_volumetric_steam("Mat_BacklitSteam_v3", height=height)
    dom.data.materials.append(mat)
    dom.visible_shadow = False
    return link_obj(dom, col), mat


# ---------------------------------------------------------------------------
# Rigid Body Physics (2 sequential bakes + strict containment across all frames)
# ---------------------------------------------------------------------------

def _build_solid_shell_profile(inner_shrink: float, outer_thick: float, z_floor: float, funnel_top: float) -> list[tuple[float, float]]:
    outer_pts = _teapot_outer_smooth()
    r_floor = max(0.015, teapot_inner_radius_at(z_floor) - inner_shrink)
    in_pts = [(0.0, z_floor)]
    for _, z in outer_pts:
        if z_floor + 0.001 < z <= 0.1285:
            in_pts.append((max(0.012, teapot_inner_radius_at(z) - inner_shrink), z))
    r_neck = max(0.012, teapot_inner_radius_at(0.1285) - inner_shrink)
    in_pts.extend([(r_neck, 0.130), (r_neck, funnel_top)])
    out_pts = [(r_neck + outer_thick, funnel_top), (r_neck + outer_thick, 0.130)]
    for _, z in reversed(outer_pts):
        if 0.003 < z <= 0.1285:
            out_pts.append((teapot_inner_radius_at(z) - inner_shrink + outer_thick, z))
    out_pts.extend([(r_floor + outer_thick, max(-0.012, z_floor - outer_thick)), (0.0, max(-0.012, z_floor - outer_thick))])
    return in_pts + out_pts


def _clamp_obj_inside_teapot(obj, min_clearance=0.0022, z_min_lim=0.0065, z_max_lim=0.118):
    """Shift object radially inward / vertically in local teapot space using pure math (safe on keyed objects)."""
    for _ in range(8):
        mat = Matrix.LocRotScale(obj.location, obj.rotation_euler.to_quaternion(), obj.scale)
        max_over = 0.0
        avg_dir = Vector((0.0, 0.0, 0.0))
        n_over = 0
        dz_fix = 0.0
        for v in obj.data.vertices:
            p = mat @ v.co
            if p.z < z_min_lim:
                dz_fix = max(dz_fix, z_min_lim - p.z)
            elif p.z > z_max_lim:
                dz_fix = min(dz_fix, z_max_lim - p.z)
            r = math.hypot(p.x, p.y)
            r_lim = teapot_inner_radius_at(max(0.0055, min(0.1285, p.z))) - min_clearance
            if r > r_lim:
                over = r - r_lim
                max_over = max(max_over, over)
                if r > 1e-6:
                    avg_dir += Vector((-p.x / r, -p.y / r, 0.0)) * over
                    n_over += 1
        if dz_fix != 0.0:
            obj.location.z += dz_fix
        if n_over > 0:
            d = avg_dir.normalized() if avg_dir.length > 1e-6 else Vector((-obj.location.x, -obj.location.y, 0.0))
            if d.length > 1e-6:
                d.normalize()
                obj.location.x += d.x * min(0.015, max_over + 0.0008)
                obj.location.y += d.y * min(0.015, max_over + 0.0008)
            else:
                obj.location.x *= 0.8
                obj.location.y *= 0.8
            if max_over > 0.003:
                obj.scale *= 0.94
        elif dz_fix == 0.0:
            break


def _bake_rigid_poses(objs, n_frames: int) -> list[dict[str, tuple]]:
    s = bpy.context.scene
    deps = bpy.context.evaluated_depsgraph_get()
    recorded = []
    for f in range(1, n_frames + 1):
        s.frame_set(f)
        deps = bpy.context.evaluated_depsgraph_get()
        snap = {}
        for o in objs:
            ev = o.evaluated_get(deps)
            loc, quat, sc = ev.matrix_world.decompose()
            snap[o.name] = (loc.copy(), quat.to_euler(), sc.copy())
        recorded.append(snap)
    return recorded


def simulate_and_animate_ingredients(col, tp_rig, vortex_rig):
    s = bpy.context.scene
    t0 = time.time()

    # Build passive collider 3.6mm inside glass wall (generous safety margin!)
    coll_prof = _build_solid_shell_profile(inner_shrink=0.0036, outer_thick=0.012, z_floor=0.0072, funnel_top=0.38)
    collider = screw_lathe("Teapot_RigidCollider", coll_prof, steps=72, subsurf=0, col=col, apply_mods=True)
    collider.hide_render = True
    bpy.context.view_layer.update()

    def _add_rb(obj, rb_type, shape, mass=0.014, margin=0.0004, friction=0.72, rest=0.04, lin_damp=0.35, ang_damp=0.45):
        for o in bpy.context.selected_objects:
            o.select_set(False)
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.rigidbody.object_add(type=rb_type)
        rb = obj.rigid_body
        rb.collision_shape = shape
        if shape == "MESH":
            rb.mesh_source = "FINAL"
        rb.use_margin = True
        rb.collision_margin = margin
        rb.friction = friction
        rb.restitution = rest
        if rb_type == "ACTIVE":
            rb.mass = mass
            rb.linear_damping = lin_damp
            rb.angular_damping = ang_damp

    def _rm_rb(obj):
        if obj.rigid_body:
            for o in bpy.context.selected_objects:
                o.select_set(False)
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
            bpy.ops.rigidbody.object_remove()

    # --- SIM 1: 4 matte orange slices dropped inside funnel (55 frames -> f=190..244) ---
    if not s.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    rbw = s.rigidbody_world
    rbw.substeps_per_frame = 20
    rbw.solver_iterations = 30
    rbw.point_cache.frame_start = 1
    rbw.point_cache.frame_end = 55
    _add_rb(collider, "PASSIVE", "MESH", margin=0.0005, friction=0.68, rest=0.05)

    orange_specs = [
        ("Orange_0", 0.032, (-0.010, -0.012, 0.168), (math.radians(72), math.radians(15), math.radians(24))),
        ("Orange_1", 0.031, ( 0.012,  0.008, 0.222), (math.radians(-64), math.radians(22), math.radians(-38))),
        ("Orange_2", 0.030, (-0.006,  0.012, 0.278), (math.radians(52), math.radians(-28), math.radians(82))),
        ("Orange_3", 0.030, ( 0.008, -0.010, 0.334), (math.radians(-58), math.radians(-18), math.radians(130))),
    ]
    oranges = []
    for nm, rad, loc, rot in orange_specs:
        o = build_orange_slice_mesh(nm, radius=rad, thickness=0.0072, col=col)
        o.location = loc; o.rotation_euler = rot
        _add_rb(o, "ACTIVE", "CONVEX_HULL", mass=0.014)
        oranges.append(o)

    orange_seq = _bake_rigid_poses(oranges, 55)
    for o in oranges:
        _rm_rb(o)
    if s.rigidbody_world:
        bpy.ops.rigidbody.world_remove()

    # Freeze settled oranges at final frame 55 for Sim 2 collider & Mantaflow obstacle
    orange_settled = {}
    for o in oranges:
        loc, eul, sc = orange_seq[-1][o.name]
        o.location = loc; o.rotation_euler = eul; o.scale = sc
        _clamp_obj_inside_teapot(o, min_clearance=0.0020)
        orange_settled[o.name] = (o.location.copy(), o.rotation_euler.copy(), o.scale.copy())

    # --- SIM 2: 5 lush mint sprigs settling ON TOP of settled oranges (45 frames -> f=258..302) ---
    bpy.ops.rigidbody.world_add()
    rbw = s.rigidbody_world
    rbw.substeps_per_frame = 20
    rbw.solver_iterations = 30
    rbw.point_cache.frame_start = 1
    rbw.point_cache.frame_end = 45
    _add_rb(collider, "PASSIVE", "MESH", margin=0.0005, friction=0.68, rest=0.05)
    for o in oranges:
        _add_rb(o, "PASSIVE", "CONVEX_HULL", margin=0.0004, friction=0.72, rest=0.04)

    mint_specs = [
        ("Mint_0", 0.86, (-0.014, -0.006, 0.155), (math.radians(24), math.radians(12), math.radians(40))),
        ("Mint_1", 0.90, ( 0.010, -0.010, 0.190), (math.radians(-18), math.radians(20), math.radians(-65))),
        ("Mint_2", 0.84, (-0.004,  0.010, 0.225), (math.radians(18), math.radians(-16), math.radians(145))),
        ("Mint_3", 0.88, ( 0.012,  0.006, 0.260), (math.radians(-15), math.radians(14), math.radians(-125))),
        ("Mint_4", 0.82, (-0.008, -0.004, 0.295), (math.radians(28), math.radians(-12), math.radians(15))),
    ]
    mints = []
    for nm, sc, loc, rot in mint_specs:
        m = build_mint_sprig_mesh(nm, scale=sc, col=col)
        m.location = loc; m.rotation_euler = rot
        _add_rb(m, "ACTIVE", "CONVEX_HULL", mass=0.004, lin_damp=0.45, ang_damp=0.55)
        mints.append(m)

    mint_seq = _bake_rigid_poses(mints, 45)
    for obj in oranges + mints + [collider]:
        _rm_rb(obj)
    if s.rigidbody_world:
        bpy.ops.rigidbody.world_remove()
    bpy.data.objects.remove(collider, do_unlink=True)

    mint_settled = {}
    for m in mints:
        loc, eul, sc = mint_seq[-1][m.name]
        m.location = loc; m.rotation_euler = eul; m.scale = sc
        _clamp_obj_inside_teapot(m, min_clearance=0.0020)
        mint_settled[m.name] = (m.location.copy(), m.rotation_euler.copy(), m.scale.copy())

    # Parent all 9 settled ingredients to VortexRig and keyframe full 1..1000 trajectory
    s.frame_set(1)
    buoy_offsets = [0.022, 0.028, 0.034, 0.016, 0.030, 0.038, 0.044, 0.026, 0.040]
    for idx, o in enumerate(oranges):
        o.parent = vortex_rig
        key_vis_hierarchy(o, [(190, 1000)])
        for k, snap in enumerate(orange_seq):
            f = 190 + k
            loc, eul, sc = snap[o.name]
            o.location = loc; o.rotation_euler = eul; o.scale = sc
            key_prop(o, "location", f, "LINEAR")
            key_prop(o, "rotation_euler", f, "LINEAR")
        sl, sr, ss = orange_settled[o.name]
        o.location = sl; o.rotation_euler = sr; o.scale = ss
        key_prop(o, "location", 245); key_prop(o, "rotation_euler", 245); key_prop(o, "scale", 245)
        key_prop(o, "location", 700); key_prop(o, "rotation_euler", 700); key_prop(o, "scale", 700)
        o.location = (sl.x * 0.90, sl.y * 0.90, min(0.088, sl.z + buoy_offsets[idx]))
        o.rotation_euler = (sr.x + 0.14, sr.y - 0.12, sr.z + 0.25)
        _clamp_obj_inside_teapot(o, min_clearance=0.0025, z_max_lim=0.105)
        key_prop(o, "location", 738); key_prop(o, "rotation_euler", 738); key_prop(o, "scale", 738)
        key_prop(o, "location", 1000); key_prop(o, "rotation_euler", 1000); key_prop(o, "scale", 1000)

    for idx, m in enumerate(mints):
        m.parent = vortex_rig
        key_vis_hierarchy(m, [(258, 1000)])
        for k, snap in enumerate(mint_seq):
            f = 258 + k
            loc, eul, sc = snap[m.name]
            m.location = loc; m.rotation_euler = eul; m.scale = sc
            key_prop(m, "location", f, "LINEAR")
            key_prop(m, "rotation_euler", f, "LINEAR")
        sl, sr, ss = mint_settled[m.name]
        m.location = sl; m.rotation_euler = sr; m.scale = ss
        key_prop(m, "location", 302); key_prop(m, "rotation_euler", 302); key_prop(m, "scale", 302)
        # Subtle muddler press (XY kept <= 1.02 so zero wall clipping!)
        m.scale = (ss.x * 1.02, ss.y * 1.02, ss.z * 0.84); m.location = (sl.x, sl.y, max(0.010, sl.z - 0.004))
        key_prop(m, "location", 309); key_prop(m, "scale", 309)
        m.location = sl; m.scale = ss
        key_prop(m, "location", 316); key_prop(m, "scale", 316)
        m.scale = (ss.x * 1.02, ss.y * 1.02, ss.z * 0.86); m.location = (sl.x, sl.y, max(0.010, sl.z - 0.003))
        key_prop(m, "location", 322); key_prop(m, "scale", 322)
        m.location = sl; m.scale = ss
        key_prop(m, "location", 328); key_prop(m, "scale", 328)
        key_prop(m, "location", 700); key_prop(m, "rotation_euler", 700); key_prop(m, "scale", 700)
        m.location = (sl.x * 0.88, sl.y * 0.88, min(0.092, sl.z + buoy_offsets[4 + idx]))
        m.rotation_euler = (sr.x - 0.16, sr.y + 0.14, sr.z - 0.22)
        _clamp_obj_inside_teapot(m, min_clearance=0.0025, z_max_lim=0.105)
        key_prop(m, "location", 738); key_prop(m, "rotation_euler", 738); key_prop(m, "scale", 738)
        key_prop(m, "location", 1000); key_prop(m, "rotation_euler", 1000); key_prop(m, "scale", 1000)

    print(f"[RB_BAKE] items={len(oranges)+len(mints)} settle_sec={time.time()-t0:.2f}", flush=True)
    return oranges, mints, orange_settled


def verify_rb_containment(s, actives, tp_rig, check_frames: list[int]):
    inv_cache = {}
    violations = []
    worst_margin = 9.0
    for f in check_frames:
        s.frame_set(f)
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        tp_inv = tp_rig.matrix_world.inverted()
        for obj in actives:
            if obj.hide_render:
                continue
            ev = obj.evaluated_get(deps)
            mesh = ev.to_mesh()
            xform = tp_inv @ ev.matrix_world
            for v in mesh.vertices:
                p = xform @ v.co
                if p.z > 0.1285:
                    # Mid-drop above mouth: must stay inside funnel radius
                    r = math.hypot(p.x, p.y)
                    if f >= 245 and obj.name.startswith("Orange_"):
                        violations.append((f, obj.name, "above_mouth", round(p.z, 4)))
                    elif r > 0.052:
                        violations.append((f, obj.name, "funnel_out", round(r, 4)))
                    continue
                r = math.hypot(p.x, p.y)
                r_lim = teapot_inner_radius_at(p.z) - 0.0005
                margin = r_lim - r
                worst_margin = min(worst_margin, margin)
                if p.z < 0.0050 or margin < 0.0:
                    violations.append((f, obj.name, round(r, 4), round(r_lim, 4), round(p.z, 4)))
            ev.to_mesh_clear()
    print(f"[RB_VERIFY] frames={len(check_frames)} items={len(actives)} worst_wall_margin_mm={worst_margin*1000:.2f} violations={len(violations)}", flush=True)
    if violations:
        raise AssertionError(f"RB_CONTAINMENT_FAILED (count={len(violations)}): {violations[:8]}")


# ---------------------------------------------------------------------------
# 5 Leak-Proof Mantaflow FLIP Simulations (carved-cavity solid block effectors)
# ---------------------------------------------------------------------------

def _join_duplicates(objs, name: str, col):
    dups = []
    for src in objs:
        d = src.copy()
        d.data = src.data.copy()
        d.animation_data_clear()
        d.parent = None
        link_obj(d, col)
        dups.append(d)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for d in dups:
        d.select_set(True)
    bpy.context.view_layer.objects.active = dups[0]
    bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = name
    return joined


def _build_fluid_cavity_block_profile() -> list[tuple[float, float]]:
    """Solid carved-cavity block extending past domain corners (zero empty voxels outside glass)."""
    prof = [(0.0, 0.0058), (0.018, 0.0058), (0.036, 0.0058)]
    for _, z in _teapot_outer_smooth():
        if 0.0065 <= z <= 0.1288:
            prof.append((max(0.012, teapot_inner_radius_at(z)), z))
    prof.append((teapot_inner_radius_at(0.1285), 0.1290))
    prof.extend([
        (0.080, 0.1290), (0.115, 0.1290), (0.145, 0.1290),
        (0.145, 0.0650), (0.145, -0.0200),
        (0.080, -0.0200), (0.0, -0.0200),
    ])
    return prof


def _verify_flip_domain(s, domain, spec: dict, bake_sec: float):
    hero = spec["hero"]
    s.frame_set(hero)
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    ev = domain.evaluated_get(deps)
    mesh = ev.to_mesh()
    n_v = len(mesh.vertices)
    if n_v == 0:
        ev.to_mesh_clear()
        raise AssertionError(f"FLIP_VERIFY_FAILED ({spec['cid']}): 0 vertices at f={hero}")
    zs = [(ev.matrix_world @ v.co).z for v in mesh.vertices]
    z_min, z_max = min(zs), max(zs)
    bands = [0] * 10
    leaks = 0
    max_over_mm = 0.0
    for v in mesh.vertices:
        pw = ev.matrix_world @ v.co
        if 0.03 <= pw.z <= 0.200:
            bi = min(9, int((pw.z - 0.03) / (0.170 / 10)))
            bands[bi] += 1
        if pw.z < 0.125:
            r = math.hypot(pw.x, pw.y)
            over = r - teapot_inner_radius_at(pw.z)
            if over > max_over_mm:
                max_over_mm = over
            tol = 0.0040 if pw.z >= 0.020 else 0.0070
            if over > tol:
                leaks += 1
    ev.to_mesh_clear()
    empty_bands = sum(1 for c in bands if c == 0)
    print(
        f"[FLIP_VERIFY] cid={spec['cid']} f={hero} verts={n_v} z=[{z_min:.4f},{z_max:.4f}] "
        f"empty_bands={empty_bands} max_over_mm={max_over_mm*1000:.2f} leaks_outside_glass={leaks} bands={bands} bake_sec={bake_sec:.1f}",
        flush=True,
    )
    if n_v < 1500 or z_max < 0.195 or z_min > 0.022 or empty_bands > 0:
        raise AssertionError(f"FLIP_CONTINUITY_FAILED ({spec['cid']}): f={hero} verts={n_v} z=[{z_min:.4f},{z_max:.4f}] empty_bands={empty_bands}")
    if leaks > 0:
        raise AssertionError(f"FLIP_LEAKAGE_FAILED ({spec['cid']}): leaks={leaks}")
    return n_v, leaks


def build_and_bake_flip_pours(s, oranges, orange_settled, cache_root: Path, sim_profile: str,
                              res_viscous: int, res_fluid: int, resume: bool, skip_flip: bool = False):
    if skip_flip:
        print("[FLIP] Skipped (--skip-flip)", flush=True)
        return []
    col_sim = get_col("Sim")
    results = []

    for spec in POUR_SPECS:
        cid = spec["cid"]
        ps = spec["pour_start"]
        hero = spec["hero"]
        ce = min(spec["ch_end"], hero + 2) if sim_profile == "gate2" else spec["ch_end"]
        res = res_viscous if spec["viscous"] else res_fluid
        dom_cache = cache_root / cid
        eff_col = get_col(f"SimEff_{cid}")
        flow_col = get_col(f"SimFlow_{cid}")

        # Position settled oranges cleanly in effector collection
        for o in oranges:
            sl, sr, ss = orange_settled[o.name]
            o.location = sl; o.rotation_euler = sr; o.scale = ss
        bpy.context.view_layer.update()

        # 1) Dedicated cavity block effector
        tp_eff = screw_lathe(f"Teapot_FluidEff_{cid}", _build_fluid_cavity_block_profile(), steps=72, subsurf=0, col=eff_col, apply_mods=True)
        tp_eff.hide_render = True
        ing_eff = _join_duplicates(oranges, f"Ingred_FluidEff_{cid}", eff_col)
        ing_eff.hide_render = True

        # 2) Emitter guide effector + inflow coordinates
        if spec["emitter"] == "jigger":
            side = spec["side"]
            _loc, rot, lip_w, inflow_w, eff_loc = jigger_pose(side)
            vx, vz = -spec["vel_mag"][0] * side, -spec["vel_mag"][1]
            bm_e = bmesh.new()
            bmesh.ops.create_cube(bm_e, size=1.0, matrix=Matrix.Diagonal((0.060, 0.056, 0.012, 1.0)))
            em = bpy.data.meshes.new(f"GuideEff_{cid}"); bm_e.to_mesh(em); bm_e.free()
            g_eff = bpy.data.objects.new(f"GuideEff_{cid}", em)
            g_eff.location = eff_loc; g_eff.rotation_euler = rot; g_eff.hide_render = True
            link_obj(g_eff, eff_col)
        else:
            inflow_w = Vector((0.020, 0.0, 0.216))
            vx, vz = -spec["vel_mag"][0], -spec["vel_mag"][1]
            bm_e = bmesh.new()
            bmesh.ops.create_cube(bm_e, size=1.0, matrix=Matrix.Diagonal((0.036, 0.036, 0.010, 1.0)))
            em = bpy.data.meshes.new(f"GuideEff_{cid}"); bm_e.to_mesh(em); bm_e.free()
            g_eff = bpy.data.objects.new(f"GuideEff_{cid}", em)
            g_eff.location = (0.042, 0.0, 0.232)
            g_eff.rotation_euler = (0.0, math.radians(-112.0), 0.0)
            g_eff.hide_render = True
            link_obj(g_eff, eff_col)

        for eff, sub in ((tp_eff, 2), (g_eff, 2), (ing_eff, 1)):
            mf = eff.modifiers.new("Fluid", "FLUID")
            mf.fluid_type = "EFFECTOR"
            mf.effector_settings.effector_type = "COLLISION"
            mf.effector_settings.subframes = sub
            mf.effector_settings.surface_distance = 0.0

        # 3) Base pool strictly inside teapot cavity
        pool_prof = [(0.0, 0.0085)]
        z_top = spec["pool_top"]
        n_steps = 5
        for i in range(1, n_steps + 1):
            z = 0.0085 + (z_top - 0.0085) * (i / n_steps)
            pool_prof.append((teapot_inner_radius_at(z) - 0.0025, z))
        pool_prof.append((0.0, z_top))
        base_pool = screw_lathe(f"BasePool_{cid}", pool_prof, steps=56, subsurf=0, col=flow_col, apply_mods=True)
        base_pool.hide_render = True
        mp = base_pool.modifiers.new("Fluid", "FLUID")
        mp.fluid_type = "FLOW"
        mp.flow_settings.flow_type = "LIQUID"
        mp.flow_settings.flow_behavior = "GEOMETRY"

        # 4) Continuous inflow sphere just behind lip / kettle tip
        bm_in = bmesh.new()
        bmesh.ops.create_icosphere(bm_in, subdivisions=2, radius=0.0062 if spec["emitter"] == "jigger" else 0.0068)
        in_m = bpy.data.meshes.new(f"Inflow_{cid}"); bm_in.to_mesh(in_m); bm_in.free()
        inflow = bpy.data.objects.new(f"Inflow_{cid}", in_m)
        inflow.location = inflow_w; inflow.hide_render = True
        link_obj(inflow, flow_col)
        mi = inflow.modifiers.new("Fluid", "FLUID")
        mi.fluid_type = "FLOW"
        mi.flow_settings.flow_type = "LIQUID"
        mi.flow_settings.flow_behavior = "INFLOW"
        mi.flow_settings.use_inflow = True
        mi.flow_settings.subframes = 2
        mi.flow_settings.use_initial_velocity = True
        mi.flow_settings.velocity_coord = (vx, 0.0, vz)

        # 5) Domain with isolated effector/flow collections so domains NEVER cross-collide!
        dmin = Vector((-0.100, -0.100, 0.0055))
        dmax = Vector(( 0.100,  0.100, 0.2680))
        bm_dom = bmesh.new()
        bmesh.ops.create_cube(bm_dom, size=1.0, matrix=Matrix.Translation((dmin + dmax) * 0.5) @ Matrix.Diagonal((*(dmax - dmin), 1.0)))
        dm = bpy.data.meshes.new(f"Fluid_Domain_{cid}"); bm_dom.to_mesh(dm); bm_dom.free()
        domain = bpy.data.objects.new(f"Fluid_Domain_{cid}", dm)
        domain.data.materials.append(mat_flip_liquid(spec))
        shade_smooth(domain)
        set_caustics_flag(domain, caster=True, receiver=False)
        link_obj(domain, col_sim)

        md = domain.modifiers.new("Fluid", "FLUID")
        md.fluid_type = "DOMAIN"
        ds = md.domain_settings
        ds.domain_type = "LIQUID"
        ds.resolution_max = res
        ds.use_fractions = True
        ds.flip_ratio = 0.96
        ds.use_viscosity = spec["viscous"]
        if spec["viscous"]:
            ds.viscosity_value = spec["viscosity"]
        if hasattr(ds, "surface_tension"):
            ds.surface_tension = spec["surface_tension"]
        if hasattr(ds, "timesteps_max"):
            ds.timesteps_max = 4
        ds.use_mesh = True
        ds.mesh_scale = 2
        ds.mesh_particle_radius = 1.75
        ds.mesh_smoothen_pos = 2
        ds.mesh_smoothen_neg = 2
        # Check resume marker BEFORE configuring ds.cache_directory (RNA changes can clear cache!)
        last_mesh = dom_cache / "mesh" / f"fluid_mesh_{ce:04d}.bobj.gz"
        marker = dom_cache / f".done_res{res}_{ps}_{ce}"
        already_baked = resume and marker.exists() and last_mesh.exists() and last_mesh.stat().st_size > 1000
        if not already_baked:
            if dom_cache.exists():
                shutil.rmtree(dom_cache)
            dom_cache.mkdir(parents=True, exist_ok=True)

        ds.cache_type = "ALL"
        ds.cache_frame_end = ce
        ds.cache_frame_start = ps
        assert ds.cache_frame_start == ps and ds.cache_frame_end == ce, f"Cache range clamped: {ds.cache_frame_start}..{ds.cache_frame_end} vs {ps}..{ce}"
        ds.effector_group = eff_col
        ds.fluid_group = flow_col
        ds.use_collision_border_bottom = True
        ds.use_collision_border_front = True
        ds.use_collision_border_back = True
        ds.use_collision_border_left = True
        ds.use_collision_border_right = True
        ds.use_collision_border_top = True
        # Assign cache_directory LAST so no preceding RNA callback wipes existing cache files
        ds.cache_directory = str(dom_cache)

        bake_sec = 0.0
        if already_baked:
            print(f"[FLIP_SKIP] cid={cid} res={res} frames={ps}..{ce} cache={dom_cache}", flush=True)
        else:
            s.frame_start = ps
            s.frame_end = ce
            for o in bpy.context.selected_objects:
                o.select_set(False)
            domain.select_set(True)
            bpy.context.view_layer.objects.active = domain
            t0 = time.time()
            print(f"[FLIP_BAKE] cid={cid} res={res} viscous={spec['viscous']} frames={ps}..{ce} ...", flush=True)
            ret = bpy.ops.fluid.bake_all()
            bake_sec = time.time() - t0
            print(f"[FLIP_DONE] cid={cid} status={ret} sec={bake_sec:.1f}", flush=True)
            if last_mesh.exists() and last_mesh.stat().st_size > 1000:
                marker.write_text("ok\n")

        # Hide helper objects permanently in render/viewport & restrict domain visibility to its pour window
        for ho in list(eff_col.objects) + list(flow_col.objects):
            ho.hide_render = True
            ho.hide_viewport = True
        key_vis_hierarchy(domain, [(ps, spec["ch_end"])])
        n_v, leaks = _verify_flip_domain(s, domain, spec, bake_sec)
        results.append({"cid": cid, "res": res, "frames": f"{ps}..{ce}", "hero": hero, "verts": n_v, "leaks": leaks, "bake_sec": round(bake_sec, 1)})

    s.frame_start = 1
    s.frame_end = TOTAL_FRAMES
    return results


# ---------------------------------------------------------------------------
# Stage, Softbox Rig, Reflection-Only HDRI, Typography & 14 Cameras
# ---------------------------------------------------------------------------

def _area_light(name, loc, sx, sy, energy, hex_col, target=(0, 0, 0.11), shape="ELLIPSE", spread_deg=60.0,
                caustics=False, visible_glossy=True, col=None):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = shape
    ld.size = sx
    ld.size_y = sy
    ld.energy = energy
    ld.color = srgb(hex_col)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    obj.visible_camera = False
    obj.visible_glossy = visible_glossy
    set_light_caustics(obj, caustics)
    tgt = make_empty(f"{name}_Tgt", target, col)
    aim_at(obj, tgt)
    return link_obj(obj, col)


def setup_stage_v3(col):
    # Reflection-only procedural studio HDRI (smooth gradients for crisp non-boxy glass highlights!)
    w = bpy.data.worlds.new("StudioWorld_v3")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    lp = nt.nodes.new("ShaderNodeLightPath")
    mx_ray = nt.nodes.new("ShaderNodeMath"); mx_ray.operation = "MAXIMUM"
    nt.links.new(lp.outputs["Is Glossy Ray"], mx_ray.inputs[0])
    nt.links.new(lp.outputs["Is Transmission Ray"], mx_ray.inputs[1])

    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.name = "WorldBG"
    bg_cam.inputs["Color"].default_value = (*srgb("#1A110B"), 1.0)
    bg_cam.inputs["Strength"].default_value = 0.14

    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"; wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = 0.75
    wave.inputs["Distortion"].default_value = 0.35
    nt.links.new(tc.outputs["Generated"], wave.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.50
    ramp.color_ramp.elements[0].color = (0.04, 0.03, 0.025, 1.0)
    e_hi = ramp.color_ramp.elements.new(0.84)
    e_hi.color = (*srgb("#FFF2DF"), 1.0)
    ramp.color_ramp.elements[1].position = 0.96
    ramp.color_ramp.elements[1].color = (*srgb("#FFCF90"), 1.0)
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    bg_ref = nt.nodes.new("ShaderNodeBackground")
    bg_ref.inputs["Strength"].default_value = 0.72
    nt.links.new(ramp.outputs["Color"], bg_ref.inputs["Color"])

    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mx_ray.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(bg_cam.outputs["Background"], mix.inputs[1])
    nt.links.new(bg_ref.outputs["Background"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    # Dark roasted-walnut artisan tabletop (z=0.0, Cycles caustics RECEIVER!)
    bm_t = bmesh.new()
    bmesh.ops.create_grid(bm_t, x_segments=8, y_segments=8, size=1.3, matrix=Matrix.Translation((0.0, 0.0, 0.0)))
    tm = bpy.data.meshes.new("StudioTable"); bm_t.to_mesh(tm); bm_t.free()
    table = bpy.data.objects.new("StudioTable", tm)
    table.data.materials.append(mat_dark_table_v3())
    set_caustics_flag(table, caster=False, receiver=True)
    link_obj(table, col)

    # Seamless 360-degree matte wall/dome (camera & transmission see rich chapter backdrop; glossy sees studio HDRI!)
    cyc_prof = [(1.25, -0.02), (1.25, 0.65), (1.24, 1.50), (1.10, 2.35), (0.60, 2.75), (0.0, 2.85)]
    cyc = screw_lathe("Cyclorama", cyc_prof, steps=96, subsurf=1, col=col, apply_mods=True)
    cyc_mat = mat_moody_cyclorama()
    cyc.data.materials.append(cyc_mat)
    cyc.visible_glossy = False
    cyc.visible_shadow = False
    cyc.visible_transmission = True

    # Three-point softboxes with sleek vertical glass edge highlights + raised rim off right tabletop
    key_l = _area_light("KeySoftbox_L", (-0.62, -0.28, 0.46), 0.22, 0.85, 32.0, "#FFF6E8", (0.01, -0.02, 0.10), "ELLIPSE", 54.0, True, True, col)
    rim_r = _area_light("RimBack_R", (0.26, 0.44, 0.36), 0.18, 0.72, 34.0, "#FFD090", (0.00, 0.0, 0.145), "RECTANGLE", 42.0, True, True, col)
    fill_r = _area_light("FillSoftbox_R", (0.54, -0.34, 0.24), 0.50, 0.50, 4.5, "#F4E8DC", (0.02, 0.0, 0.10), "ELLIPSE", 105.0, False, False, col)
    tea_glow = _area_light("TeaBackGlow", (0.0, 0.38, 0.085), 0.36, 0.26, 0.0, "#FFA638", (0.0, 0.0, 0.070), "ELLIPSE", 65.0, False, False, col)
    tea_glow.visible_transmission = False
    tea_glow.visible_camera = False

    neg_mat = mat_neg_fill()
    for nm, loc, rot_z in (("NegFill_L", (-0.40, 0.02, 0.16), 88.0), ("NegFill_R", (0.42, 0.02, 0.16), -88.0)):
        bm_c = bmesh.new(); bmesh.ops.create_grid(bm_c, x_segments=1, y_segments=1, size=0.32)
        cm = bpy.data.meshes.new(nm); bm_c.to_mesh(cm); bm_c.free()
        card = bpy.data.objects.new(nm, cm)
        card.location = loc; card.rotation_euler = (math.radians(90.0), 0.0, math.radians(rot_z))
        card.data.materials.append(neg_mat)
        card.visible_camera = False; card.visible_diffuse = False; card.visible_shadow = False
        card.visible_glossy = True; card.visible_transmission = True
        link_obj(card, col)

    tea_glow_map = {
        "ch5": 4.5, "ch6": 4.5, "ch7": 4.5,
        "ch8": 5.5, "ch9a": 3.0, "ch9b": 3.0,
    }
    # Animate cyclorama palette & light balance across all 14 chapters
    mix_col = cyc_mat.node_tree.nodes["StageColors"]
    for idx, (cid, f0, f1, base_hex, glow_hex, kw, rw, fw, bg_s) in enumerate(CHAPTER_DEFS):
        tg_w = tea_glow_map.get(cid, 0.0)
        for kf in (f0 + (5 if idx > 0 else 0), f1 - (5 if idx < len(CHAPTER_DEFS) - 1 else 0)):
            key_socket(mix_col.inputs[6], kf, (*srgb(base_hex), 1.0))
            key_socket(mix_col.inputs[7], kf, (*srgb(glow_hex), 1.0))
            key_socket(bg_cam.inputs["Color"], kf, (*srgb(base_hex), 1.0))
            key_socket(bg_cam.inputs["Strength"], kf, bg_s)
            key_l.data.energy = kw; key_l.data.keyframe_insert("energy", frame=kf)
            rim_r.data.energy = rw; rim_r.data.keyframe_insert("energy", frame=kf)
            fill_r.data.energy = fw; fill_r.data.keyframe_insert("energy", frame=kf)
            tea_glow.data.energy = tg_w; tea_glow.data.keyframe_insert("energy", frame=kf)


def _make_cam_typo_plate(name: str, png_path: Path, cam, lens_mm: float, d: float, width_frac: float,
                         off_x: float, off_y: float, f0: int, f1: int, enter: str, is_front: bool, col):
    w_vis = d * 36.0 / lens_mm
    h_vis = w_vis * (RES_Y / RES_X)
    sz = w_vis * width_frac; hw = sz * 0.5
    bm = bmesh.new(); uv_layer = bm.loops.layers.uv.new("UVMap")
    f = bm.faces.new((bm.verts.new((-hw, -hw, 0.0)), bm.verts.new((hw, -hw, 0.0)), bm.verts.new((hw, hw, 0.0)), bm.verts.new((-hw, hw, 0.0))))
    for loop, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        loop[uv_layer].uv = uv
    recalc_normals(bm)
    mesh = bpy.data.meshes.new(name); bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat_typo_plate(png_path, emission_strength=1.06, is_front=is_front))
    obj.visible_shadow = False; obj.visible_diffuse = False; obj.visible_glossy = False; obj.visible_volume_scatter = False
    if is_front:
        obj.visible_transmission = False
    link_obj(obj, col); obj.parent = cam

    bx, by, bz = off_x * w_vis, off_y * h_vis, -d
    fade_in = min(5, max(2, (f1 - f0) // 6))
    fade_out = min(5, max(2, (f1 - f0) // 6))
    ent_end = min(f1 - fade_out, f0 + 10)
    obj.scale = (1.0, 1.0, 1.0)
    if enter == "slide_right":
        obj.location = (bx + 0.12 * w_vis, by, bz); key_prop(obj, "location", f0)
        obj.location = (bx, by, bz); key_prop(obj, "location", ent_end)
        obj.location = (bx - 0.02 * w_vis, by, bz); key_prop(obj, "location", f1)
    elif enter == "slide_left":
        obj.location = (bx - 0.12 * w_vis, by, bz); key_prop(obj, "location", f0)
        obj.location = (bx, by, bz); key_prop(obj, "location", ent_end)
        obj.location = (bx + 0.02 * w_vis, by, bz); key_prop(obj, "location", f1)
    elif enter == "drop_down":
        obj.location = (bx, by + 0.07 * h_vis, bz); key_prop(obj, "location", f0)
        obj.location = (bx, by, bz); key_prop(obj, "location", ent_end)
        obj.location = (bx, by - 0.010 * h_vis, bz); key_prop(obj, "location", f1)
    elif enter == "rise_up":
        obj.location = (bx, by - 0.06 * h_vis, bz); key_prop(obj, "location", f0)
        obj.location = (bx, by, bz); key_prop(obj, "location", ent_end)
        obj.location = (bx, by + 0.010 * h_vis, bz); key_prop(obj, "location", f1)
    elif enter == "scale_pop":
        obj.location = (bx, by, bz); key_prop(obj, "location", f0); key_prop(obj, "location", f1)
        obj.scale = (0.76, 0.76, 1.0); key_prop(obj, "scale", f0)
        obj.scale = (1.03, 1.03, 1.0); key_prop(obj, "scale", f0 + 7)
        obj.scale = (1.0, 1.0, 1.0); key_prop(obj, "scale", ent_end + 2); key_prop(obj, "scale", f1)
    elif enter == "parallax_r2l":
        obj.location = (bx + 0.05 * w_vis, by, bz); key_prop(obj, "location", f0)
        obj.location = (bx - 0.05 * w_vis, by, bz); key_prop(obj, "location", f1)
    elif enter == "parallax_l2r":
        obj.location = (bx - 0.03 * w_vis, by, bz); key_prop(obj, "location", f0)
        obj.location = (bx + 0.03 * w_vis, by, bz); key_prop(obj, "location", f1)
    else:
        obj.location = (bx, by, bz); key_prop(obj, "location", f0); key_prop(obj, "location", f1)

    alpha_node = obj.data.materials[0].node_tree.nodes["AlphaMul"]
    if f0 == 1:
        key_socket(alpha_node.outputs[0], 1, 1.0)
    else:
        key_socket(alpha_node.outputs[0], f0, 0.0)
        key_socket(alpha_node.outputs[0], f0 + fade_in, 1.0)
    key_socket(alpha_node.outputs[0], f1 - fade_out, 1.0)
    key_socket(alpha_node.outputs[0], f1, 0.0)
    key_vis_hierarchy(obj, [(f0, f1)])
    return obj


def build_typo_plates(cam, col):
    for cid, f0, f1, *_ in CHAPTER_DEFS:
        if cid == "ch9b" or cid not in TYPO_PLACEMENTS:
            continue
        spec = TYPO_PLACEMENTS[cid]
        lens_mm = SHOT_SPECS[cid][2]
        if "back" in spec:
            p = TEX_DIR / f"typo_{cid}.png"
            if p.exists():
                _make_cam_typo_plate(f"TypoBack_{cid}", p, cam, lens_mm, *spec["back"][:4], f0, f1, spec["back"][4], False, col)
        if "front" in spec:
            fg = TEX_DIR / f"typo_{cid}_fg.png"
            p = fg if fg.exists() else (TEX_DIR / f"typo_{cid}.png")
            if p.exists():
                _make_cam_typo_plate(f"TypoFront_{cid}", p, cam, lens_mm, *spec["front"][:4], f0, f1, spec["front"][4], True, col)


def build_camera(col):
    cd = bpy.data.cameras.new("HeroCam")
    cd.lens = 48.0; cd.sensor_width = 36.0; cd.sensor_fit = "HORIZONTAL"
    cd.clip_start = 0.02; cd.clip_end = 15.0
    cd.dof.use_dof = True; cd.dof.aperture_fstop = 9.5

    cam_rig = make_empty("CamRig", SHOT_SPECS["ch0"][5], col)
    tgt = make_empty("HeroCam_Target", SHOT_SPECS["ch0"][7], col)
    aim_at(cam_rig, tgt)
    cd.dof.focus_object = tgt

    cam = bpy.data.objects.new("HeroCam", cd)
    cam.location = (0.0, 0.0, 0.0); cam.rotation_euler = (0.0, 0.0, 0.0)
    link_obj(cam, col); cam.parent = cam_rig
    bpy.context.scene.camera = cam

    for cid, (f0, f1, lens, fstop, roll_deg, cam_s, cam_e, tgt_s, tgt_e) in SHOT_SPECS.items():
        if cid == "ch8":
            for f, cloc, tloc in [
                (743, ( 0.255, -0.425, 0.200), (0.005, 0.0, 0.126)),
                (750, ( 0.220, -0.432, 0.190), (0.005, 0.0, 0.126)),
                (778, ( 0.032, -0.460, 0.148), (0.005, 0.0, 0.126)),
                (799, (-0.190, -0.415, 0.138), (0.005, 0.0, 0.126)),
                (813, (-0.235, -0.400, 0.138), (0.005, 0.0, 0.126)),
            ]:
                cam_rig.location = cloc; tgt.location = tloc
                key_prop(cam_rig, "location", f); key_prop(tgt, "location", f)
                cd.lens = lens; cd.keyframe_insert("lens", frame=f)
                cd.dof.aperture_fstop = fstop; cd.dof.keyframe_insert("aperture_fstop", frame=f)
                cam.rotation_euler = (0.0, 0.0, math.radians(roll_deg)); key_prop(cam, "rotation_euler", f)
        else:
            ip0 = "BEZIER" if f0 == 1 else "CONSTANT"
            for f, cloc, tloc, ip in ((f0, cam_s, tgt_s, ip0), (f1, cam_e, tgt_e, "BEZIER")):
                cam_rig.location = cloc; tgt.location = tloc
                key_prop(cam_rig, "location", f, ip); key_prop(tgt, "location", f, ip)
                cd.lens = lens; cd.keyframe_insert("lens", frame=f)
                cd.dof.aperture_fstop = fstop; cd.dof.keyframe_insert("aperture_fstop", frame=f)
                cam.rotation_euler = (0.0, 0.0, math.radians(roll_deg)); key_prop(cam, "rotation_euler", f, ip)
            if f0 > 1 and cd.animation_data and cd.animation_data.action:
                for fc in cd.animation_data.action.fcurves:
                    if fc.data_path in ("lens", "dof.aperture_fstop"):
                        for kp in fc.keyframe_points:
                            if int(round(kp.co.x)) in (f0, f1):
                                kp.interpolation = "CONSTANT"
    return cam, cam_rig, tgt


# ---------------------------------------------------------------------------
# Full 14-Chapter Scene Assembly
# ---------------------------------------------------------------------------

def build_full_scene_v3(cache_dir: Path, sim_profile: str, res_viscous: int, res_fluid: int, resume: bool, skip_flip: bool = False):
    col_stage = get_col("Stage")
    col_hero = get_col("Hero")

    setup_stage_v3(col_stage)
    cam, _cam_rig, _tgt = build_camera(col_stage)
    build_typo_plates(cam, col_stage)

    tp = build_teapot_v3(col_hero)
    tp_rig = tp["rig"]; lid = tp["lid"]; liq = tp["liquid"]; sk = tp["sk"]; cond = tp["cond"]
    liq_nt = tp["liquid_mat"].node_tree
    vol_abs = liq_nt.nodes["LiquidAbs"]; vol_sc = liq_nt.nodes["LiquidScatter"]; ripple_mp = liq_nt.nodes["RippleScroll"]

    vortex = make_empty("VortexRig", (0, 0, 0), col_hero); vortex.parent = tp_rig
    props_rig = make_empty("PropsRig", (0, 0, 0), col_hero); props_rig.parent = tp_rig

    # Condensation appears after steam heating begins (f126..1000)
    key_vis_hierarchy(cond, [(126, 1000)])

    # 1. TeapotRig entrances (settled strictly to (0,0,0) before EVERY FLIP pour window!)
    def _tp_key(f: int, loc, rot_deg=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0), interp="BEZIER"):
        tp_rig.location = loc; tp_rig.rotation_euler = tuple(math.radians(a) for a in rot_deg); tp_rig.scale = scale
        key_prop(tp_rig, "location", f, interp); key_prop(tp_rig, "rotation_euler", f, interp); key_prop(tp_rig, "scale", f, interp)

    _tp_key(1, (0, 0, 0), (0, 0, -24), (0.45, 0.45, 0.45))
    _tp_key(14, (0, 0, 0), (0, 0, -4), (1.02, 1.02, 1.02))
    _tp_key(20, (0, 0, 0), (0, 0, 0), (1, 1, 1))
    _tp_key(106, (0, 0, 0), (0, 0, 6), (1, 1, 1))
    _tp_key(107, (0.20, 0, 0), (0, 0, 10), (1, 1, 1), "CONSTANT"); _tp_key(121, (0, 0, 0), (0, 0, 0)); _tp_key(185, (0, 0, 0), (0, 0, -4))
    _tp_key(186, (0, 0, 0.08), (0, 0, 0), (1, 1, 1), "CONSTANT"); _tp_key(196, (0, 0, 0), (0, 0, 0)); _tp_key(257, (0, 0, 0), (0, 0, 0))
    _tp_key(258, (0, 0, 0), (0, 0, -90), (1, 1, 1), "CONSTANT"); _tp_key(274, (0, 0, 0), (0, 0, -14)); _tp_key(338, (0, 0, 0), (0, 0, -8))
    # Pour chapters: settle strictly at (0,0,0), rot=(0,0,0) >=2 frames BEFORE pour_start!
    _tp_key(339, (-0.16, 0, 0), (0, 0, -6), (1, 1, 1), "CONSTANT"); _tp_key(352, (0, 0, 0), (0, 0, 0)); _tp_key(399, (0, 0, 0), (0, 0, 0))
    _tp_key(400, (0, 0, 0), (0, 0, 18), (0.86, 0.86, 0.86), "CONSTANT"); _tp_key(409, (0, 0, 0), (0, 0, 0)); _tp_key(453, (0, 0, 0), (0, 0, 0))
    _tp_key(454, (0, 0, 0), (0, 0, 32), (1, 1, 1), "CONSTANT"); _tp_key(464, (0, 0, 0), (0, 0, 0)); _tp_key(508, (0, 0, 0), (0, 0, 0))
    _tp_key(509, (0, 0, 0.04), (0, 0, 0), (1, 1, 1), "CONSTANT"); _tp_key(518, (0, 0, 0), (0, 0, 0)); _tp_key(562, (0, 0, 0), (0, 0, 0))
    _tp_key(563, (0, 0, 0), (0, 0, -35), (1, 1, 1), "CONSTANT"); _tp_key(576, (0, 0, 0), (0, 0, 0)); _tp_key(633, (0, 0, 0), (0, 0, 6))
    _tp_key(634, (0.16, 0, 0), (0, 0, 8), (1, 1, 1), "CONSTANT"); _tp_key(648, (0, 0, 0), (0, 0, 0)); _tp_key(696, (0, 0, 0), (0, 0, 0))
    _tp_key(697, (0, 0, 0), (0, 0, -14), (1, 1, 1), "CONSTANT"); _tp_key(702, (0, 0, 0), (0, 0, 0)); _tp_key(742, (0, 0, 0), (0, 0, 0))
    _tp_key(743, (0, 0, 0), (0, 0, 6), (1, 1, 1), "CONSTANT"); _tp_key(813, (0, 0, 0), (0, 0, -6))
    _tp_key(814, (0, 0, 0), (0, 0, -6)); _tp_key(832, (0, 0, 0.060), (0, 0, -8)); _tp_key(875, (0, 0, 0.060), (0, 0, -8))
    _tp_key(1000, (0, 0, 0.060), (0, 0, 10))

    # 2. LidRig: seated ch0 -> lifted -> grounded table right ch1..ch7 -> hovered ch8 -> seated flush ch9a..9b
    lid.location = (0, 0, 0.1285); lid.rotation_euler = (0, 0, 0); lid.scale = (0.45, 0.45, 0.45)
    key_prop(lid, "location", 1); key_prop(lid, "rotation_euler", 1); key_prop(lid, "scale", 1)
    lid.scale = (1.02, 1.02, 1.02); key_prop(lid, "scale", 14)
    lid.scale = (1, 1, 1); key_prop(lid, "scale", 20); key_prop(lid, "location", 80); key_prop(lid, "rotation_euler", 80)
    lid.location = (0.015, 0.008, 0.185); lid.rotation_euler = (math.radians(5), math.radians(-14), 0)
    key_prop(lid, "location", 106); key_prop(lid, "rotation_euler", 106)
    lid.location = (0.096, -0.098, 0.0); lid.rotation_euler = (0, 0, 0)
    key_prop(lid, "location", 107, "CONSTANT"); key_prop(lid, "rotation_euler", 107, "CONSTANT")
    key_prop(lid, "location", 742); key_prop(lid, "rotation_euler", 742)
    lid.location = (0.014, 0.008, 0.175); lid.rotation_euler = (math.radians(5), math.radians(-15), math.radians(-4))
    key_prop(lid, "location", 743, "CONSTANT"); key_prop(lid, "rotation_euler", 743, "CONSTANT")
    key_prop(lid, "location", 813); key_prop(lid, "rotation_euler", 813)
    lid.location = (0.0, 0.0, 0.194); lid.rotation_euler = (0, 0, math.radians(-1))
    key_prop(lid, "location", 848); key_prop(lid, "rotation_euler", 848)
    lid.location = (0.0, 0.0, 0.1885); lid.rotation_euler = (0, 0, 0)
    key_prop(lid, "location", 856); key_prop(lid, "rotation_euler", 856)
    key_prop(lid, "location", 1000); key_prop(lid, "rotation_euler", 1000)

    # 3. Progressive meniscus liquid (hidden during active FLIP pour windows so ZERO overlap!)
    key_vis_hierarchy(liq, [(339, 355), (400, 411), (454, 465), (509, 519), (563, 703), (743, 1000)])
    for name, fs, fe in [("to_4a", 339, 355), ("to_4b", 400, 411), ("to_4c", 454, 465), ("to_4d", 509, 519), ("to_mid", 697, 703), ("to_full", 743, 750)]:
        k = sk[name]
        k.value = 0.0; k.keyframe_insert("value", frame=1)
        k.value = 0.0; k.keyframe_insert("value", frame=fs)
        k.value = 1.0; k.keyframe_insert("value", frame=fe)
        k.value = 1.0; k.keyframe_insert("value", frame=1000)
    for f, v_hex, v_dens, s_dens in [
        (339, "#DEC828", 42.0, 1.8), (400, "#E0B638", 22.0, 1.2), (454, "#EC6C14", 58.0, 2.4),
        (509, "#B81822", 34.0, 1.2), (696, "#A61C1E", 34.0, 1.2), (743, "#CC580C", 16.0, 0.55),
        (765, "#DC7210", 9.5, 0.35), (1000, "#DC7210", 9.5, 0.35),
    ]:
        key_socket(vol_abs.inputs["Color"], f, (*srgb(v_hex), 1.0))
        key_socket(vol_abs.inputs["Density"], f, v_dens)
        key_socket(vol_sc.inputs["Density"], f, s_dens)
    key_socket(ripple_mp.inputs["Location"], 563, (0.0, 0.0, 0.0))
    key_socket(ripple_mp.inputs["Location"], 633, (2.4, 1.8, 0.8))
    key_socket(ripple_mp.inputs["Location"], 743, (2.8, 2.0, 0.9))
    key_socket(ripple_mp.inputs["Location"], 813, (6.0, 4.2, 1.8))
    key_socket(ripple_mp.inputs["Location"], 1000, (6.4, 4.5, 2.0))

    # 4. Rigid Body ingredients (oranges + mints)
    oranges, mints, orange_settled = simulate_and_animate_ingredients(col_hero, tp_rig, vortex)

    # 5. Muddler (ch3: f282..338)
    muddler = build_muddler(col_hero); muddler.parent = props_rig
    key_vis_hierarchy(muddler, [(282, 338)])
    muddler.rotation_euler = (math.radians(-6), math.radians(8), 0.0)
    for f, z in [(282, 0.28), (296, 0.068), (302, 0.052), (309, 0.072), (318, 0.053), (326, 0.095), (338, 0.28)]:
        muddler.location = (0.002, -0.004, z); key_prop(muddler, "location", f)

    # 6. Brushed-steel Japanese bell jigger (ch4a..4d, matches exact FLIP lip poses!)
    jigger = build_jigger_mesh(col_hero); jigger.parent = props_rig
    key_vis_hierarchy(jigger, [(339, 562)])
    for spec in [sp for sp in POUR_SPECS if sp["emitter"] == "jigger"]:
        side = spec["side"]
        loc, rot, _lip, _inf, _eff = jigger_pose(side)
        f_ch = [d[1] for d in CHAPTER_DEFS if d[0] == spec["cid"]][0]
        jigger.location = (side * 0.14, 0.0, 0.27); jigger.rotation_euler = (0.0, 0.0, 0.0)
        key_prop(jigger, "location", f_ch, "CONSTANT"); key_prop(jigger, "rotation_euler", f_ch, "CONSTANT")
        jigger.location = loc; jigger.rotation_euler = rot
        key_prop(jigger, "location", spec["pour_start"] - 2); key_prop(jigger, "rotation_euler", spec["pour_start"] - 2)
        key_prop(jigger, "location", spec["ch_end"] - 4); key_prop(jigger, "rotation_euler", spec["ch_end"] - 4)
        jigger.location = (side * 0.14, 0.0, 0.28); jigger.rotation_euler = (0.0, 0.0, 0.0)
        key_prop(jigger, "location", spec["ch_end"]); key_prop(jigger, "rotation_euler", spec["ch_end"])

    # 7. Gooseneck kettle spout (ch7: f697..742)
    kettle, _, _ = build_gooseneck_kettle_spout(col_hero); kettle.parent = props_rig
    key_vis_hierarchy(kettle, [(697, 742)])
    kettle.location = (0.09, 0.0, 0.06); key_prop(kettle, "location", 697)
    kettle.location = (0.0, 0.0, 0.0); key_prop(kettle, "location", 703); key_prop(kettle, "location", 738)
    kettle.location = (0.09, 0.0, 0.06); key_prop(kettle, "location", 742)

    # 8. Helical bar spoon (ch5: f564..633)
    spoon = build_bar_spoon(col_hero); spoon.parent = props_rig
    key_vis_hierarchy(spoon, [(564, 633)])
    for f in range(564, 634, 4):
        if f < 576:
            t = (f - 564) / 12.0; spoon.location = (0.020 * t, 0.0, 0.28 - 0.256 * t); spoon.rotation_euler = (math.radians(8 * t), 0, 0)
        elif f <= 622:
            ang = (f - 576) * 0.45; spoon.location = (0.020 * math.cos(ang), 0.020 * math.sin(ang), 0.024)
            spoon.rotation_euler = (math.radians(7) * math.sin(ang), math.radians(-7) * math.cos(ang), ang * 1.4)
        else:
            t = (f - 622) / 11.0; spoon.location = (0.014 * (1 - t), 0.0, 0.024 + 0.26 * t); spoon.rotation_euler = (0, 0, 0)
        key_prop(spoon, "location", f); key_prop(spoon, "rotation_euler", f)

    vortex.rotation_euler = (0, 0, 0); key_prop(vortex, "rotation_euler", 1); key_prop(vortex, "rotation_euler", 574)
    vortex.rotation_euler = (0, 0, math.radians(320)); key_prop(vortex, "rotation_euler", 626); key_prop(vortex, "rotation_euler", 743)
    vortex.rotation_euler = (0, 0, math.radians(344)); key_prop(vortex, "rotation_euler", 813); key_prop(vortex, "rotation_euler", 1000)

    # 9. Earl Grey leaves cascading inside mouth radius (ch6: f636..1000)
    rng_eg = random.Random(84)
    for i, lf in enumerate(build_earl_grey_leaves(col_hero, count=75, seed=84)):
        lf.parent = vortex
        f_drop = 636 + int(i * 0.55); f_land = min(695, f_drop + 26)
        sx, sy, sz = rng_eg.uniform(-0.036, 0.036), rng_eg.uniform(-0.032, 0.032), rng_eg.uniform(0.24, 0.34)
        mx, my, mz = rng_eg.uniform(-0.044, 0.044), rng_eg.uniform(-0.040, 0.040), rng_eg.uniform(0.056, 0.064)
        rr, ang = (rng_eg.uniform(0.005, 0.048), rng_eg.uniform(0, 6.283)) if i < 58 else (rng_eg.uniform(0.015, 0.056), rng_eg.uniform(0, 6.283))
        ez = rng_eg.uniform(0.0075, 0.018) if i < 58 else rng_eg.uniform(0.024, 0.072)
        ex, ey = rr * math.cos(ang), rr * math.sin(ang)
        key_vis_hierarchy(lf, [(f_drop, 1000)])
        lf.location = (sx, sy, sz); lf.rotation_euler = (rng_eg.uniform(0, 6.28), rng_eg.uniform(0, 6.28), rng_eg.uniform(0, 6.28))
        key_prop(lf, "location", f_drop); key_prop(lf, "rotation_euler", f_drop)
        lf.location = (mx, my, mz); lf.rotation_euler = (rng_eg.uniform(-0.5, 0.5), rng_eg.uniform(-0.5, 0.5), rng_eg.uniform(0, 6.28))
        key_prop(lf, "location", f_land); key_prop(lf, "rotation_euler", f_land)
        key_prop(lf, "location", 700); lf.location = (ex, ey, ez); key_prop(lf, "location", 738); key_prop(lf, "location", 1000)

    # 10. Micro-bubbles (ch5..ch9)
    bubbles = build_fine_bubbles(col_hero); bubbles.parent = vortex
    key_vis_hierarchy(bubbles, [(568, 1000)])

    # 11. Steam wand (ch1 & ch8)
    wand = build_steam_wand(col_hero); wand.parent = props_rig
    key_vis_hierarchy(wand, [(107, 185), (743, 813)])
    wand.rotation_euler = (0.0, math.radians(12), math.radians(-4))
    wand.location = (0.042, 0.0, 0.25); key_prop(wand, "location", 107)
    wand.location = (0.024, 0.0, 0.076); key_prop(wand, "location", 124)
    wand.location = (0.022, 0.0, 0.072); key_prop(wand, "location", 170)
    wand.location = (0.044, 0.0, 0.26); key_prop(wand, "location", 185)
    wand.location = (0.048, -0.004, 0.24); key_prop(wand, "location", 743)
    wand.location = (0.030, -0.004, 0.074); key_prop(wand, "location", 750)
    wand.location = (0.028, -0.004, 0.072); key_prop(wand, "location", 802)
    wand.location = (0.048, -0.004, 0.25); key_prop(wand, "location", 813)

    # 12. Backlit cloudy volumetric steam (ch1, ch4d subtle, ch7..ch9b)
    steam_dom, steam_mat = build_volumetric_steam(col_hero, height=0.20)
    steam_dom.parent = props_rig
    key_vis_hierarchy(steam_dom, [(118, 185), (509, 562), (702, 1000)])
    st_scroll = steam_mat.node_tree.nodes["SteamScroll"]
    st_dens = steam_mat.node_tree.nodes["DensityScale"]
    steam_dom.location = (0.006, 0.012, 0.118); steam_dom.scale = (0.95, 0.95, 0.95)
    key_prop(steam_dom, "location", 118); key_prop(steam_dom, "scale", 118)
    key_prop(steam_dom, "location", 813); key_prop(steam_dom, "scale", 813)
    steam_dom.location = (-0.114, 0.0, 0.105); steam_dom.scale = (0.45, 0.45, 0.62)
    key_prop(steam_dom, "location", 832); key_prop(steam_dom, "scale", 832)
    key_prop(steam_dom, "location", 1000); key_prop(steam_dom, "scale", 1000)
    for f, dens, zoff in [
        (118, 0.0, 0.0), (132, 3.2, -0.18), (170, 3.2, -0.68), (185, 0.0, -0.88),
        (509, 0.75, -0.55), (562, 0.75, -0.75),
        (702, 0.0, -0.90), (720, 3.6, -1.14), (743, 3.8, -1.44), (778, 4.0, -1.92),
        (813, 3.6, -2.40), (835, 1.8, -2.68), (1000, 1.5, -4.10),
    ]:
        key_socket(st_dens.inputs[1], f, dens)
        key_socket(st_scroll.inputs["Location"], f, (0.0, 0.0, zoff))

    # 13. Candle warmer rising smoothly into ch9 with flickering flame + caustics light
    warmer = build_candle_warmer(col_hero); w_rig = warmer["rig"]
    key_vis_hierarchy(w_rig, [(814, 1000)])
    w_rig.location = (0, 0, -0.09); key_prop(w_rig, "location", 814)
    w_rig.location = (0, 0, 0.0); key_prop(w_rig, "location", 832); key_prop(w_rig, "location", 1000)
    rng_fl = random.Random(99)
    for f in range(814, 1001, 4):
        warmer["flame"].scale = (rng_fl.uniform(0.93, 1.07), rng_fl.uniform(0.93, 1.07), rng_fl.uniform(0.90, 1.14))
        key_prop(warmer["flame"], "scale", f)
        warmer["light"].data.energy = rng_fl.uniform(13.5, 19.5)
        warmer["light"].data.keyframe_insert("energy", frame=f)

    # 14. Bake / resume all 5 Mantaflow FLIP simulations
    flip_stats = build_and_bake_flip_pours(
        bpy.context.scene, oranges, orange_settled, cache_dir, sim_profile,
        res_viscous=res_viscous, res_fluid=res_fluid, resume=resume, skip_flip=skip_flip,
    )
    return oranges + mints, tp_rig, flip_stats


# ---------------------------------------------------------------------------
# Assertions & Frame Rendering Helpers
# ---------------------------------------------------------------------------

def parse_frames(args) -> list[int]:
    if args.frames_list:
        return sorted({int(x.strip()) for x in args.frames_list.split(",") if x.strip()})
    return list(range(args.start, args.end + 1, args.step))


def is_valid_png(p: Path) -> bool:
    if not p.exists():
        return False
    try:
        return p.stat().st_size >= 40_000 and p.open("rb").read(8) == b"\x89PNG\r\n\x1a\n"
    except OSError:
        return False


def verify_all_chapters(s, actives, tp_rig):
    cam = s.camera
    check_fs = GATE2_CHAPTER_FRAMES + [750, 775, 799]
    frame_to_cid = {f: cid for cid, f0, f1, *_ in CHAPTER_DEFS for f in range(f0, f1 + 1)}
    tp_corners_local = [Vector((x, y, z)) for x in (-0.115, 0.115) for y in (-0.078, 0.078) for z in (0.0, 0.145)]
    failures = []

    verify_rb_containment(s, actives, tp_rig, check_fs)

    for f in check_fs:
        s.frame_set(f)
        bpy.context.view_layer.update()
        cid = frame_to_cid[f]
        fwd = -(cam.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
        pitch_deg = math.degrees(math.asin(max(-1.0, min(1.0, -fwd.z))))
        ndc = [world_to_camera_view(s, cam, tp_rig.matrix_world @ pt) for pt in tp_corners_local]
        u_min, u_max = min(p.x for p in ndc), max(p.x for p in ndc)
        v_min, v_max = min(p.y for p in ndc), max(p.y for p in ndc)
        typo_info = []
        for pref in ("TypoBack_", "TypoFront_"):
            nm = f"{pref}{cid}"
            if nm in bpy.data.objects and not bpy.data.objects[nm].hide_render:
                tobj = bpy.data.objects[nm]
                corners = [tobj.matrix_world @ Vector(c) for c in tobj.bound_box]
                r_max = max(math.hypot(c.x, c.y) for c in corners)
                z_ctr = sum(c.z for c in corners) / 8.0
                typo_info.append(f"{pref[:-1]}(d={abs(tobj.location.z):.2f},r={r_max:.2f},zc={z_ctr:.2f})")
                if r_max >= 1.23:
                    failures.append(f"{nm}@f{f} exceeds dome ({r_max:.2f}>=1.23)")
                if pref == "TypoBack_" and z_ctr <= 0.02:
                    failures.append(f"{nm}@f{f} sinks below floor ({z_ctr:.2f}<=0.02)")
        liq_vis = not bpy.data.objects["Teapot_Liquid"].hide_render
        dom_nm = f"Fluid_Domain_{cid}"
        flip_vis = (dom_nm in bpy.data.objects and not bpy.data.objects[dom_nm].hide_render)
        if cid in ("ch4a", "ch4b", "ch4c", "ch4d", "ch7") and liq_vis and flip_vis:
            failures.append(f"{cid}@f{f} double-liquid overlap (Teapot_Liquid AND {dom_nm} both visible!)")
        print(
            f"[DRY] f={f:4d} ({cid:4s}) lens={cam.data.lens:4.0f}mm f/{cam.data.dof.aperture_fstop:4.1f} pitch={pitch_deg:4.1f}° "
            f"u=[{u_min:+.2f},{u_max:+.2f}] v=[{v_min:+.2f},{v_max:+.2f}] liq={liq_vis} flip={flip_vis} typo={typo_info}",
            flush=True,
        )
    if failures:
        raise AssertionError("SCENE_VERIFY_FAILED:\n  - " + "\n  - ".join(failures))
    print(f"[DRY_OK] objects={len(bpy.data.objects)} mats={len(bpy.data.materials)} view_transform='{s.view_settings.view_transform}' look='{s.view_settings.look}'", flush=True)


def _load_existing_progress(progress_log: Path) -> dict[int, dict]:
    by_frame: dict[int, dict] = {}
    if progress_log.exists():
        for ln in progress_log.read_text().splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                rec = json.loads(ln)
                f = int(rec["frame"])
                if f not in by_frame or (by_frame[f].get("skipped") and not rec.get("skipped")):
                    by_frame[f] = rec
            except Exception:
                continue
    return by_frame


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["dry_build", "bake_only", "frames"], default="dry_build")
    ap.add_argument("--tex-dir", default="/tmp/kamolon_textures")
    ap.add_argument("--cache-dir", default="/tmp/kamolon_v3_flip_cache")
    ap.add_argument("--sim-profile", choices=["gate2", "full"], default="gate2")
    ap.add_argument("--res-viscous", type=int, default=64)
    ap.add_argument("--res-fluid", type=int, default=72)
    ap.add_argument("--skip-flip", action="store_true")
    ap.add_argument("--save-blend", default="")
    ap.add_argument("--from-blend", default="")
    ap.add_argument("--frames-list", default="")
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--end", type=int, default=1)
    ap.add_argument("--step", type=int, default=1)
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--adaptive", type=float, default=0.025)
    ap.add_argument("--res-scale", type=int, default=100)
    ap.add_argument("--out", default="/tmp/kamolon_v3_out")
    ap.add_argument("--checkpoint-dir", default="")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--metrics-out", default="")
    args = ap.parse_args(argv)

    global TEX_DIR
    TEX_DIR = Path(args.tex_dir)

    if args.mode in ("dry_build", "bake_only"):
        s = reset_scene(fps=FPS, res_x=RES_X, res_y=RES_Y)
        setup_cycles_agx(samples=args.samples, adaptive_threshold=args.adaptive, exposure=-0.10)
        actives, tp_rig, flip_stats = build_full_scene_v3(
            Path(args.cache_dir), args.sim_profile, args.res_viscous, args.res_fluid,
            resume=args.resume, skip_flip=args.skip_flip,
        )
        verify_all_chapters(s, actives, tp_rig)
        if args.save_blend:
            bp = Path(args.save_blend)
            bp.parent.mkdir(parents=True, exist_ok=True)
            bpy.ops.wm.save_as_mainfile(filepath=str(bp))
            print(f"[BLEND_SAVED] {bp} bytes={bp.stat().st_size}", flush=True)
        if flip_stats:
            print(f"[FLIP_SUMMARY] {json.dumps(flip_stats)}", flush=True)
        return

    # --- frames mode (reloads baked .blend or builds fresh) ---
    if args.from_blend:
        bpy.ops.wm.open_mainfile(filepath=str(Path(args.from_blend)))
        s = bpy.context.scene
        backend, devs = activate_cycles_gpu_prefs()
        s.cycles.samples = args.samples
        s.cycles.use_adaptive_sampling = True
        s.cycles.adaptive_threshold = args.adaptive
        s.render.resolution_percentage = args.res_scale
        s.render.use_persistent_data = True
        print(
            f"[RELOAD] blend={args.from_blend} backend={backend} devices={devs} "
            f"samples={args.samples} res_pct={args.res_scale} vt='{s.view_settings.view_transform}' "
            f"caustics=({s.cycles.caustics_reflective},{s.cycles.caustics_refractive})",
            flush=True,
        )
        # Critical sanity assertion: verify ch4d FLIP mesh reloaded cleanly!
        if "Fluid_Domain_ch4d" in bpy.data.objects:
            s.frame_set(536)
            bpy.context.view_layer.update()
            ev = bpy.data.objects["Fluid_Domain_ch4d"].evaluated_get(bpy.context.evaluated_depsgraph_get())
            m = ev.to_mesh(); nv = len(m.vertices); ev.to_mesh_clear()
            print(f"[RELOAD_VERIFY] Fluid_Domain_ch4d@f536 verts={nv}", flush=True)
            if nv < 5000:
                raise AssertionError(f"RELOAD_FLIP_EMPTY: Fluid_Domain_ch4d@f536 only {nv} verts (expected >5000)!")
    else:
        s = reset_scene(fps=FPS, res_x=RES_X, res_y=RES_Y)
        backend, devs = setup_cycles_agx(samples=args.samples, adaptive_threshold=args.adaptive, exposure=-0.10)
        s.render.resolution_percentage = args.res_scale
        build_full_scene_v3(
            Path(args.cache_dir), args.sim_profile, args.res_viscous, args.res_fluid,
            resume=args.resume, skip_flip=args.skip_flip,
        )

    out_dir = Path(args.out); out_dir.mkdir(parents=True, exist_ok=True)
    ckpt_dir = Path(args.checkpoint_dir) if args.checkpoint_dir else None
    if ckpt_dir:
        ckpt_dir.mkdir(parents=True, exist_ok=True)
    progress_log = (ckpt_dir or out_dir) / "progress.jsonl"
    metrics_path = Path(args.metrics_out) if args.metrics_out else None
    frames = parse_frames(args)
    all_by_frame = _load_existing_progress(progress_log)

    def save_metrics():
        if not metrics_path:
            return
        metrics_path.parent.mkdir(parents=True, exist_ok=True)
        pf_all = [all_by_frame[k] for k in sorted(all_by_frame.keys())]
        meta = {
            "mode": "frames_v3",
            "gpu_backend": backend,
            "gpu_devices": devs,
            "samples": args.samples,
            "adaptive_threshold": args.adaptive,
            "view_transform": s.view_settings.view_transform,
            "look": s.view_settings.look,
            "exposure": round(float(s.view_settings.exposure), 3),
            "caustics_reflective": bool(s.cycles.caustics_reflective),
            "caustics_refractive": bool(s.cycles.caustics_refractive),
            "fstop": "f/9.0-f/11.0 (real DOF)",
            "lens_mm": "46-78mm",
            "color_depth": "8-bit PNG",
            "res": f"{RES_X}x{RES_Y}",
            "completed_count": len(pf_all),
            "per_frame": pf_all,
        }
        tmp_m = metrics_path.with_suffix(".tmp")
        tmp_m.write_text(json.dumps(meta, indent=2))
        os.replace(tmp_m, metrics_path)

    for idx, f in enumerate(frames, start=1):
        fname = f"frame_{f:04d}.png"
        out_png = out_dir / fname
        ckpt_png = (ckpt_dir / fname) if ckpt_dir else None
        resume_target = ckpt_png or out_png
        same_path = bool(ckpt_png and ckpt_png.resolve() == out_png.resolve())

        if args.resume and is_valid_png(resume_target):
            if ckpt_png and not same_path and not is_valid_png(out_png):
                tmp_c = out_dir / f".tmp_copy_{f:04d}.png"
                shutil.copy2(ckpt_png, tmp_c); os.replace(tmp_c, out_png)
            sz = resume_target.stat().st_size
            if f not in all_by_frame:
                all_by_frame[f] = {"frame": f, "sec": 0.0, "bytes": sz, "skipped": True}
            print(f"[SKIP] ({idx}/{len(frames)}) f={f:04d} cached ({sz/(1024*1024):.2f} MB)", flush=True)
            save_metrics()
            continue

        s.frame_set(f)
        tmp_png = out_dir / f".tmp_{f:04d}.png"
        s.render.filepath = str(tmp_png)
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        if not tmp_png.exists():
            alt = Path(str(tmp_png) + ".png")
            if alt.exists():
                os.replace(alt, tmp_png)
        os.replace(tmp_png, out_png)
        if ckpt_png and not same_path:
            tmp_k = ckpt_dir / f".tmp_{f:04d}.png"
            shutil.copy2(out_png, tmp_k); os.replace(tmp_k, ckpt_png)
        sz = out_png.stat().st_size
        rec = {"frame": f, "sec": round(dt, 2), "bytes": sz, "skipped": False}
        all_by_frame[f] = rec
        with progress_log.open("a") as pl:
            pl.write(json.dumps(rec) + "\n")
        save_metrics()
        print(f"[FRAME] ({idx}/{len(frames)}) f={f:04d} sec={dt:.2f} bytes={sz} ({sz/(1024*1024):.2f} MB)", flush=True)

    rendered = [x for x in all_by_frame.values() if not x.get("skipped") and x.get("sec", 0) > 0]
    avg_sec = sum(x["sec"] for x in rendered) / max(1, len(rendered))
    print(f"[RESULT] unique_done={len(all_by_frame)} rendered_total={len(rendered)} avg_sec={avg_sec:.2f}", flush=True)


if __name__ == "__main__":
    main()
