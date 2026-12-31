#!/usr/bin/env python3
"""Blender 4.2+ Cycles GPU (OPTIX/CUDA) continuous 1,000-frame (14-chapter) scene — Kamolon Choyi.

Commercial product-viz build implementing Aura's approved v2 teapot/ingredients/lighting + 4 micro-polishes:
- Camera f/16.0 (razor-sharp hero teapot AND Playfair Display eyebrow/sub-labels)
- Narrow vertical SoftKey_L strip softbox (no wide white patch covering hero orange slice)
- Pure luminous honey-amber tea volume in ch8-ch9 (VolumeScatter=0.08, Absorption=#B85206)
- Volumetric steam emerging lower right at teapot mouth (z=0.104) & slim wand clear of apostrophe
- Fixed Cycles seed (use_animated_seed=False) for maximum temporal OIDN stability across frames
- Progressive shape-keyed liquid (0 -> 18 -> 32 -> 48 -> 58 -> 76 -> 94mm) with +0.3mm glass overlap
- Exact silencedetect-verified 14-chapter boundaries across frames 1..1000 (40.00s @ 25 fps, 1080x1920, 8-bit PNG)
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
import time
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

FPS = 25
TOTAL_FRAMES = 1000
RES_X = 1080
RES_Y = 1920
TEX_DIR = Path("/tmp/kamolon_textures")

# Silencedetect-verified chapter boundaries (matching plan.md & continuous 37.85s voiceover)
CHAPTER_DEFS = [
    ("ch0",  1,   106, "#E0D3BF", "#F2E9DB", 0.50, 15.0, 20.0,  6.0, 0.215, 0.43),
    ("ch1",  107, 185, "#3A101A", "#621D2D", 0.34, 24.0, 28.0, 12.0, 0.215, 0.43),
    ("ch2",  186, 257, "#C8B59B", "#E2D2BA", 0.38, 15.0, 20.0,  6.0, 0.215, 0.43),
    ("ch3",  258, 338, "#0F291E", "#1D4937", 0.34, 26.0, 30.0, 12.0, 0.215, 0.43),
    ("ch4a", 339, 399, "#8A581B", "#C68530", 0.40, 24.0, 29.0, 15.0, 0.215, 0.43),
    ("ch4b", 400, 453, "#784918", "#AD6E28", 0.38, 24.0, 29.0, 15.0, 0.215, 0.43),
    ("ch4c", 454, 508, "#7E3812", "#BC5722", 0.38, 24.0, 30.0, 16.0, 0.215, 0.43),
    ("ch4d", 509, 562, "#4D121D", "#7E2232", 0.34, 25.0, 30.0, 18.0, 0.215, 0.43),
    ("ch5",  563, 633, "#D2C0A6", "#E8DAC5", 0.44, 15.0, 21.0,  8.0, 0.215, 0.43),
    ("ch6",  634, 696, "#132B21", "#234B3A", 0.34, 25.0, 30.0, 14.0, 0.215, 0.43),
    ("ch7",  697, 742, "#3C1018", "#681E2B", 0.34, 25.0, 31.0, 18.0, 0.215, 0.43),
    ("ch8",  743, 813, "#2E1409", "#5E2D15", 0.36, 26.0, 32.0, 16.0, 0.215, 0.43),
    ("ch9a", 814, 875, "#140B07", "#2A170D", 0.20, 18.0, 26.0, 10.0, 0.268, 0.48),
    ("ch9b", 876, 1000, "#140B07", "#28160C", 0.18, 16.0, 24.0,  8.0, 0.268, 0.48),
]

GATE2_CHAPTER_FRAMES = [56, 150, 222, 302, 372, 428, 482, 536, 598, 666, 720, 778, 848, 955]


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
        if Path(bpy.path.abspath(img.filepath)) == path:
            img.colorspace_settings.name = colorspace
            return img
    img = bpy.data.images.load(str(path))
    img.colorspace_settings.name = colorspace
    return img


def get_or_make_col(name: str):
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
    sock.keyframe_insert("default_value", frame=frame)
    nt = sock.id_data
    if nt.animation_data and nt.animation_data.action:
        path = sock.path_from_id("default_value")
        for fc in nt.animation_data.action.fcurves:
            if fc.data_path == path:
                for kp in fc.keyframe_points:
                    if int(round(kp.co.x)) == frame:
                        kp.interpolation = interp


def key_vis_hierarchy(root, visible_ranges: list[tuple[int, int]], total_end: int = TOTAL_FRAMES):
    """Keyframe constant hide_render & hide_viewport across object and all descendants."""
    objs = [root]
    stack = list(root.children)
    while stack:
        o = stack.pop()
        objs.append(o)
        stack.extend(o.children)

    # Build sorted state change points
    points = {1: False}
    for s, e in visible_ranges:
        s = max(1, int(s))
        e = min(total_end, int(e))
        points[s] = True
        if e + 1 <= total_end:
            points.setdefault(e + 1, False)
    # Re-evaluate accurately for every boundary
    sorted_fs = sorted(points.keys())
    for o in objs:
        for f in sorted_fs:
            vis = any(s <= f <= e for s, e in visible_ranges)
            o.hide_render = not vis
            o.hide_viewport = not vis
            key_prop(o, "hide_render", f, interp="CONSTANT")
            key_prop(o, "hide_viewport", f, interp="CONSTANT")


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


def screw_lathe(name: str, profile_rz: list[tuple[float, float]], steps: int = 96, subsurf: int = 1, col=None):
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
    sc.merge_threshold = 0.00015
    sc.use_normal_calculate = True
    sc.use_smooth_shade = True

    if subsurf > 0:
        ss = obj.modifiers.new("Subsurf", "SUBSURF")
        ss.levels = subsurf
        ss.render_levels = subsurf
    return obj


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


def setup_cycles_gpu(samples: int = 48, adaptive_threshold: float = 0.03, motion_blur: bool = False):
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
                use_it = dev.type == backend
                dev.use = use_it
                if use_it:
                    gpus.append(dev.name)
            if not gpus:
                for dev in prefs.devices:
                    use_it = dev.type != "CPU"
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

    print(f"[GPU] backend={backend_used} devices={active_devs}", flush=True)

    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = adaptive_threshold
    s.cycles.adaptive_min_samples = max(16, min(20, samples // 2))
    # Fixed noise pattern keeps OIDN temporally stable with zero boiling across consecutive frames!
    s.cycles.seed = 0
    if hasattr(s.cycles, "use_animated_seed"):
        s.cycles.use_animated_seed = False

    s.cycles.use_denoising = True
    s.cycles.denoiser = "OPENIMAGEDENOISE"
    s.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    if hasattr(s.cycles, "denoising_prefilter"):
        s.cycles.denoising_prefilter = "ACCURATE"
    if hasattr(s.cycles, "denoising_use_gpu"):
        try:
            s.cycles.denoising_use_gpu = (backend_used in ("OPTIX", "CUDA"))
        except Exception as e:
            print(f"[GPU] denoising_use_gpu fallback CPU: {e}", flush=True)

    s.cycles.max_bounces = 14
    s.cycles.diffuse_bounces = 4
    s.cycles.glossy_bounces = 10
    s.cycles.transmission_bounces = 12
    s.cycles.transparent_max_bounces = 28
    s.cycles.volume_bounces = 1
    if hasattr(s.cycles, "volume_step_rate"):
        s.cycles.volume_step_rate = 1.4
    if hasattr(s.cycles, "volume_max_steps"):
        s.cycles.volume_max_steps = 56

    s.cycles.caustics_reflective = False
    s.cycles.caustics_refractive = False
    s.cycles.sample_clamp_direct = 14.0
    s.cycles.sample_clamp_indirect = 6.0
    s.cycles.blur_glossy = 0.15

    s.render.use_persistent_data = True
    s.render.use_motion_blur = motion_blur
    s.render.motion_blur_shutter = 0.25

    vt = s.view_settings
    transforms = {v.identifier for v in vt.bl_rna.properties["view_transform"].enum_items}
    vt.view_transform = "AgX" if "AgX" in transforms else "Filmic"
    looks = {v.identifier for v in vt.bl_rna.properties["look"].enum_items}
    for cand in ("AgX - Medium High Contrast", "Medium High Contrast", "None"):
        if cand in looks:
            vt.look = cand
            break
    vt.exposure = -0.05
    vt.gamma = 1.0
    return backend_used, active_devs


# ---------------------------------------------------------------------------
# Shaders (Zero-Plastic PBR + Golden Amber Tea + Volumetric Steam)
# ---------------------------------------------------------------------------

def mat_borosilicate_glass(name="Mat_BorosilicateGlass", roughness=0.005, tint=(0.996, 0.992, 0.980)):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    glass = nt.nodes.new("ShaderNodeBsdfGlass")
    glass.inputs["Color"].default_value = (*tint, 1.0)
    glass.inputs["Roughness"].default_value = roughness
    glass.inputs["IOR"].default_value = 1.474
    vol = nt.nodes.new("ShaderNodeVolumeAbsorption")
    vol.inputs["Color"].default_value = (*srgb("#FFF4E2"), 1.0)
    vol.inputs["Density"].default_value = 4.2
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs["Color"].default_value = (0.99, 0.988, 0.98, 1.0)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(glass.outputs["BSDF"], mix.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return m


def mat_micro_bubble(name="Mat_MicroBubble"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    glass = nt.nodes.new("ShaderNodeBsdfGlass")
    glass.inputs["Color"].default_value = (1.0, 0.99, 0.96, 1.0)
    glass.inputs["Roughness"].default_value = 0.010
    glass.inputs["IOR"].default_value = 1.08
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(glass.outputs["BSDF"], mix.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def mat_dew_drop(name="Mat_DewDrop"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    glass = nt.nodes.new("ShaderNodeBsdfGlass")
    glass.inputs["Color"].default_value = (1.0, 0.996, 0.99, 1.0)
    glass.inputs["Roughness"].default_value = 0.004
    glass.inputs["IOR"].default_value = 1.333
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(glass.outputs["BSDF"], mix.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def mat_crystal_knob(name="Mat_CrystalKnob"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    glass = nt.nodes.new("ShaderNodeBsdfGlass")
    glass.inputs["Color"].default_value = (1.0, 0.998, 0.992, 1.0)
    glass.inputs["Roughness"].default_value = 0.002
    glass.inputs["IOR"].default_value = 1.66
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs["Color"].default_value = (0.99, 0.99, 0.99, 1.0)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(glass.outputs["BSDF"], mix.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def mat_gold(name="Mat_ChampagneGold", hex_col="#EDD08A", roughness=0.07):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    set_input(bsdf, "Base Color", (*srgb(hex_col), 1.0))
    set_input(bsdf, "Metallic", 1.0)
    set_input(bsdf, ("Specular IOR Level", "Specular"), 0.85)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (14.0, 14.0, 320.0)
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 2.0
    ns.inputs["Detail"].default_value = 4.0
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = max(0.035, roughness - 0.025)
    mr.inputs["To Max"].default_value = roughness + 0.045
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    return m


def mat_steel(name="Mat_BrushedSteel", hex_col="#DEE2E6", roughness=0.14):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    set_input(bsdf, "Base Color", (*srgb(hex_col), 1.0))
    set_input(bsdf, "Metallic", 1.0)
    set_input(bsdf, "Roughness", roughness)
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


def mat_walnut(name="Mat_WalnutWood"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    set_input(bsdf, "Roughness", 0.34)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.25)
    set_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.24)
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
        bp.inputs["Strength"].default_value = 0.18
        bp.inputs["Distance"].default_value = 0.0012
        nt.links.new(tb.outputs["Color"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def mat_silicone_seal(name="Mat_SiliconeSeal"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    set_input(bsdf, "Base Color", (0.93, 0.92, 0.90, 1.0))
    set_input(bsdf, "Roughness", 0.48)
    set_input(bsdf, ("Transmission Weight", "Transmission"), 0.68)
    set_input(bsdf, "IOR", 1.42)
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
    em.inputs["Strength"].default_value = 32.0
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


def mat_amber_tea(name="Mat_AmberTea"):
    """Dynamic golden-amber Beer-Lambert tea with animated absorption/scatter nodes."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.name = "LiquidBSDF"
    set_input(bsdf, "Base Color", (*srgb("#FFF4DF"), 1.0))
    set_input(bsdf, "Roughness", 0.010)
    set_input(bsdf, "IOR", 1.333)
    set_input(bsdf, ("Transmission Weight", "Transmission"), 1.0)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.18)
    set_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.01)

    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    top_mask = nt.nodes.new("ShaderNodeMapRange")
    top_mask.inputs["From Min"].default_value = 0.68
    top_mask.inputs["From Max"].default_value = 0.96
    top_mask.inputs["To Min"].default_value = 0.0
    top_mask.inputs["To Max"].default_value = 1.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.name = "RippleScroll"
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 42.0
    ns.inputs["Detail"].default_value = 4.0
    ns.inputs["Roughness"].default_value = 0.50
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.0018

    nt.links.new(geo.outputs["Normal"], sep_n.inputs["Vector"])
    nt.links.new(sep_n.outputs["Z"], top_mask.inputs["Value"])
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    nt.links.new(top_mask.outputs["Result"], mul.inputs[0])
    nt.links.new(ns.outputs["Fac"], mul.inputs[1])
    nt.links.new(mul.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.name = "ShadowTrans"
    trans.inputs["Color"].default_value = (*srgb("#F59E3A"), 1.0)

    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    vol_abs = nt.nodes.new("ShaderNodeVolumeAbsorption")
    vol_abs.name = "LiquidAbs"
    vol_abs.inputs["Color"].default_value = (*srgb("#B85206"), 1.0)
    vol_abs.inputs["Density"].default_value = 10.5

    vol_sc = nt.nodes.new("ShaderNodeVolumeScatter")
    vol_sc.name = "LiquidScatter"
    vol_sc.inputs["Color"].default_value = (*srgb("#E68D2E"), 1.0)
    vol_sc.inputs["Density"].default_value = 0.08
    vol_sc.inputs["Anisotropy"].default_value = 0.65

    add_v = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(vol_abs.outputs["Volume"], add_v.inputs[0])
    nt.links.new(vol_sc.outputs["Volume"], add_v.inputs[1])
    nt.links.new(add_v.outputs["Shader"], out.inputs["Volume"])
    return m


def mat_pour_liquid(name, color_hex, roughness=0.02, transmission=0.92, ior=1.34, density=10.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_input(bsdf, "Base Color", (*srgb(color_hex), 1.0))
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, "IOR", ior)
    set_input(bsdf, ("Transmission Weight", "Transmission"), transmission)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.50)
    set_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.01)
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs["Color"].default_value = (*srgb(color_hex), 1.0)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    vol = nt.nodes.new("ShaderNodeVolumeAbsorption")
    vol.inputs["Color"].default_value = (*srgb(color_hex), 1.0)
    vol.inputs["Density"].default_value = density
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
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
    set_input(bsdf, ("Specular IOR Level", "Specular"), 0.07)
    set_input(bsdf, ("Subsurface Weight", "Subsurface"), 0.34)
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
        bp.inputs["Strength"].default_value = 0.42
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
        bp.inputs["Strength"].default_value = 0.46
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
    set_input(bsdf, "Roughness", 0.48)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.0)
    set_input(bsdf, ("Specular IOR Level", "Specular"), 0.12)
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
        bp.inputs["Strength"].default_value = 0.45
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
        set_input(bsdf, "Base Color", (*srgb("#2F4F8F"), 1.0))
        set_input(bsdf, "Roughness", 0.56)
    else:
        set_input(bsdf, "Base Color", (*srgb("#180F0A"), 1.0))
        set_input(bsdf, "Roughness", 0.52)
        set_input(bsdf, ("Specular IOR Level", "Specular"), 0.16)
    return m


def mat_volumetric_steam(name="Mat_VolumetricSteam", height=0.255):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    pv = nt.nodes.new("ShaderNodeVolumePrincipled")
    pv.inputs["Color"].default_value = (*srgb("#FFF7EC"), 1.0)
    pv.inputs["Anisotropy"].default_value = 0.56
    pv.inputs["Emission Strength"].default_value = 0.0

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    z_norm = nt.nodes.new("ShaderNodeMapRange")
    z_norm.inputs["From Min"].default_value = 0.0
    z_norm.inputs["From Max"].default_value = height
    z_norm.inputs["To Min"].default_value = 0.0
    z_norm.inputs["To Max"].default_value = 1.0

    # Starts visibly right above the glass neck and dissipates cleanly below top cap
    v_ramp = nt.nodes.new("ShaderNodeValToRGB")
    v_ramp.color_ramp.interpolation = "B_SPLINE"
    v_ramp.color_ramp.elements[0].position = 0.0
    v_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    e1 = v_ramp.color_ramp.elements.new(0.14)
    e1.color = (1.0, 1.0, 1.0, 1.0)
    e2 = v_ramp.color_ramp.elements.new(0.45)
    e2.color = (0.65, 0.65, 0.65, 1.0)
    v_ramp.color_ramp.elements[1].position = 0.88
    v_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)

    comb_xy = nt.nodes.new("ShaderNodeCombineXYZ")
    r_len = nt.nodes.new("ShaderNodeVectorMath")
    r_len.operation = "LENGTH"
    r_max = nt.nodes.new("ShaderNodeMapRange")
    r_max.clamp = False
    r_max.inputs["From Min"].default_value = 0.0
    r_max.inputs["From Max"].default_value = 1.0
    r_max.inputs["To Min"].default_value = 0.044
    r_max.inputs["To Max"].default_value = 0.102
    r_ratio = nt.nodes.new("ShaderNodeMath")
    r_ratio.operation = "DIVIDE"
    r_fade = nt.nodes.new("ShaderNodeMapRange")
    r_fade.interpolation_type = "SMOOTHSTEP"
    r_fade.inputs["From Min"].default_value = 0.12
    r_fade.inputs["From Max"].default_value = 0.92
    r_fade.inputs["To Min"].default_value = 1.0
    r_fade.inputs["To Max"].default_value = 0.0

    mp = nt.nodes.new("ShaderNodeMapping")
    mp.name = "SteamScroll"
    mp.inputs["Scale"].default_value = (1.15, 1.15, 0.72)

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 14.0
    n_macro.inputs["Detail"].default_value = 6.0
    n_macro.inputs["Roughness"].default_value = 0.58
    n_macro.inputs["Distortion"].default_value = 1.35

    n_map = nt.nodes.new("ShaderNodeMapRange")
    n_map.interpolation_type = "SMOOTHSTEP"
    n_map.inputs["From Min"].default_value = 0.42
    n_map.inputs["From Max"].default_value = 0.78
    n_map.inputs["To Min"].default_value = 0.0
    n_map.inputs["To Max"].default_value = 1.0

    dens_mul = nt.nodes.new("ShaderNodeMath")
    dens_mul.name = "DensityScale"
    dens_mul.operation = "MULTIPLY"
    dens_mul.inputs[1].default_value = 5.2

    mul_env = nt.nodes.new("ShaderNodeMath")
    mul_env.operation = "MULTIPLY"
    mul_out = nt.nodes.new("ShaderNodeMath")
    mul_out.operation = "MULTIPLY"

    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], z_norm.inputs["Value"])
    nt.links.new(z_norm.outputs["Result"], v_ramp.inputs["Fac"])
    nt.links.new(z_norm.outputs["Result"], r_max.inputs["Value"])
    nt.links.new(sep.outputs["X"], comb_xy.inputs["X"])
    nt.links.new(sep.outputs["Y"], comb_xy.inputs["Y"])
    nt.links.new(comb_xy.outputs["Vector"], r_len.inputs[0])
    nt.links.new(r_len.outputs["Value"], r_ratio.inputs[0])
    nt.links.new(r_max.outputs["Result"], r_ratio.inputs[1])
    nt.links.new(r_ratio.outputs["Value"], r_fade.inputs["Value"])
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], n_macro.inputs["Vector"])
    nt.links.new(n_macro.outputs["Fac"], n_map.inputs["Value"])
    nt.links.new(v_ramp.outputs["Color"], mul_env.inputs[0])
    nt.links.new(r_fade.outputs["Result"], mul_env.inputs[1])
    nt.links.new(mul_env.outputs["Value"], mul_out.inputs[0])
    nt.links.new(n_map.outputs["Result"], mul_out.inputs[1])
    nt.links.new(mul_out.outputs["Value"], dens_mul.inputs[0])
    nt.links.new(dens_mul.outputs["Value"], pv.inputs["Density"])
    nt.links.new(pv.outputs["Volume"], out.inputs["Volume"])
    return m


def mat_typo_plate(png_path: Path, emission_strength: float = 1.02, is_front: bool = False):
    m = bpy.data.materials.new(f"Mat_{png_path.stem}{'_FG' if is_front else ''}")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = load_image(png_path, "sRGB")
    tex.extension = "CLIP"
    lp = nt.nodes.new("ShaderNodeLightPath")
    alpha_val = nt.nodes.new("ShaderNodeValue")
    alpha_val.name = "AlphaMul"
    alpha_val.outputs[0].default_value = 1.0
    fac_mul1 = nt.nodes.new("ShaderNodeMath")
    fac_mul1.operation = "MULTIPLY"
    fac_mul2 = nt.nodes.new("ShaderNodeMath")
    fac_mul2.operation = "MULTIPLY"
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = emission_strength
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    mix = nt.nodes.new("ShaderNodeMixShader")

    nt.links.new(tex.outputs["Alpha"], fac_mul1.inputs[0])
    if is_front:
        # Foreground plates are strictly camera-ray only (zero shadow/reflection interference!)
        nt.links.new(lp.outputs["Is Camera Ray"], fac_mul1.inputs[1])
    else:
        ray_or = nt.nodes.new("ShaderNodeMath")
        ray_or.operation = "MAXIMUM"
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


def mat_matte_studio(name="Mat_MatteStudio", base_hex="#2E1409", glow_hex="#5E2D15"):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]

    tc = nt.nodes.new("ShaderNodeTexCoord")
    dist = nt.nodes.new("ShaderNodeVectorMath")
    dist.operation = "DISTANCE"
    dist.inputs[1].default_value = (0.0, 0.0, 0.15)
    gmap = nt.nodes.new("ShaderNodeMapRange")
    gmap.interpolation_type = "SMOOTHSTEP"
    gmap.inputs["From Min"].default_value = 0.10
    gmap.inputs["From Max"].default_value = 1.05
    gmap.inputs["To Min"].default_value = 1.0
    gmap.inputs["To Max"].default_value = 0.0

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.name = "StageColors"
    mix_col.data_type = "RGBA"
    mix_col.inputs[6].default_value = (*srgb(base_hex), 1.0)
    mix_col.inputs[7].default_value = (*srgb(glow_hex), 1.0)

    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 180.0
    ns.inputs["Detail"].default_value = 5.0
    ns.inputs["Roughness"].default_value = 0.65
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.035
    bump.inputs["Distance"].default_value = 0.0008

    nt.links.new(tc.outputs["Object"], dist.inputs[0])
    nt.links.new(dist.outputs["Value"], gmap.inputs["Value"])
    nt.links.new(gmap.outputs["Result"], mix_col.inputs[0])
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    set_input(bsdf, "Roughness", 0.84)
    set_input(bsdf, ("Specular IOR Level", "Specular"), 0.18)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.0)
    return m


# ---------------------------------------------------------------------------
# Commercial Geometry Builders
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
    if z <= 0.005:
        return 0.041
    for (r0, z0), (r1, z1) in zip(pts[:-1], pts[1:]):
        if z0 <= z <= z1 and z1 > z0:
            t = (z - z0) / (z1 - z0)
            return max(0.01, (r0 + (r1 - r0) * t) - wall)
    return 0.0543


def _liquid_profile_verts(height: float, n_side: int = 24, n_top: int = 7, segs: int = 80) -> list[tuple[float, float, float]]:
    """Fixed-topology coordinates for progressive shape-keyed teapot liquid (+0.3mm glass overlap)."""
    z0 = 0.0054
    verts = [(0.0, 0.0, z0)]  # bottom pole
    rz_rings = []
    for i in range(n_side):
        z = z0 + (height - z0) * (i / (n_side - 1))
        r = teapot_inner_radius_at(z) + 0.0003
        rz_rings.append((r, z))
    top_r = teapot_inner_radius_at(height) + 0.0003
    rz_rings.append((top_r, height + 0.0018))
    rz_rings.append((top_r * 0.94, height + 0.0004))
    for k in range(n_top, 0, -1):
        frac = k / (n_top + 1)
        wave = 0.0006 * math.sin(frac * 4.2 * math.pi)
        rz_rings.append((top_r * 0.90 * frac, height + wave))

    for r, z in rz_rings:
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            verts.append((r * math.cos(a), r * math.sin(a), z))
    verts.append((0.0, 0.0, height - 0.0003))  # top pole
    return verts


def build_progressive_liquid(col, mat):
    """Build single fixed-topology liquid mesh with cumulative monotonic shape keys (0 -> 94mm)."""
    n_side, n_top, segs = 24, 7, 80
    n_rings = n_side + 2 + n_top

    base_verts = _liquid_profile_verts(0.010, n_side, n_top, segs)
    faces = []
    # Bottom fan (ring 0)
    for s in range(segs):
        ns = (s + 1) % segs
        faces.append((0, 1 + ns, 1 + s))
    # Side + top concentric rings
    for ri in range(n_rings - 1):
        o0 = 1 + ri * segs
        o1 = 1 + (ri + 1) * segs
        for s in range(segs):
            ns = (s + 1) % segs
            faces.append((o0 + s, o0 + ns, o1 + ns, o1 + s))
    # Top fan
    top_pole = len(base_verts) - 1
    last_o = 1 + (n_rings - 1) * segs
    for s in range(segs):
        ns = (s + 1) % segs
        faces.append((last_o + s, last_o + ns, top_pole))

    mesh = bpy.data.meshes.new("Teapot_Liquid")
    mesh.from_pydata(base_verts, [], faces)
    mesh.update()
    # Fix normals cleanly via bmesh
    bm = bmesh.new()
    bm.from_mesh(mesh)
    recalc_normals(bm)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("Teapot_Liquid", mesh)
    shade_smooth(obj)
    obj.data.materials.append(mat)
    link_obj(obj, col)

    basis = obj.shape_key_add(name="Basis", from_mix=False)
    stages = [("to_4a", 0.018), ("to_4b", 0.032), ("to_4c", 0.048), ("to_4d", 0.058), ("to_mid", 0.076), ("to_full", 0.094)]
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


def build_slender_spout(col, glass_mat, steel_mat, rig):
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
    mesh = bpy.data.meshes.new("Teapot_Spout")
    bm.to_mesh(mesh)
    bm.free()
    spout = bpy.data.objects.new("Teapot_Spout", mesh)
    spout.data.materials.append(glass_mat)
    shade_smooth(spout)
    ss = spout.modifiers.new("Subsurf", "SUBSURF")
    ss.levels = 1
    ss.render_levels = 1
    spout.location = (-0.068, 0.0, 0.065)
    spout.rotation_euler = (0.0, -math.pi * 0.5 + math.radians(37.0), 0.0)
    link_obj(spout, col).parent = rig

    cv = bpy.data.curves.new("SpoutCoilCurve", "CURVE")
    cv.dimensions = "3D"
    cv.bevel_depth = 0.00055
    cv.bevel_resolution = 6
    sp = cv.splines.new("POLY")
    n_pts = 140
    sp.points.add(n_pts - 1)
    for i in range(n_pts):
        t = i / (n_pts - 1)
        ang = t * 8.0 * 2.0 * math.pi
        sp.points[i].co = (0.0098 * math.cos(ang), 0.0098 * math.sin(ang), 0.002 + t * 0.017, 1.0)
    coil = bpy.data.objects.new("Teapot_SpoutStrainer", cv)
    coil.data.materials.append(steel_mat)
    coil.location = spout.location.copy()
    coil.rotation_euler = spout.rotation_euler.copy()
    link_obj(coil, col).parent = rig
    return spout


def build_gold_ribbon_handle(col, gold_mat, rig):
    prof_cv = bpy.data.curves.new("HandleProfile", "CURVE")
    prof_cv.dimensions = "2D"
    psp = prof_cv.splines.new("POLY")
    psp.use_cyclic_u = True
    psp.points.add(19)
    for i in range(20):
        a = 2.0 * math.pi * i / 20
        ca, sa = math.cos(a), math.sin(a)
        psp.points[i].co = (math.copysign(abs(ca) ** 0.72, ca) * 0.0014, math.copysign(abs(sa) ** 0.72, sa) * 0.0030, 0.0, 1.0)
    prof_obj = bpy.data.objects.new("HandleProfileObj", prof_cv)
    link_obj(prof_obj, col)
    prof_obj.hide_render = True
    prof_obj.hide_viewport = True

    h_cv = bpy.data.curves.new("HandleCurve", "CURVE")
    h_cv.dimensions = "3D"
    h_cv.resolution_u = 40
    h_cv.bevel_mode = "OBJECT"
    h_cv.bevel_object = prof_obj
    h_cv.use_fill_caps = True
    bsp = h_cv.splines.new("BEZIER")
    pts_h = [
        ((0.0562, 0.0, 0.108), (0.048, 0.0, 0.107), (0.075, 0.0, 0.116)),
        ((0.120, 0.0, 0.102), (0.101, 0.0, 0.116), (0.136, 0.0, 0.086)),
        ((0.131, 0.0, 0.053), (0.139, 0.0, 0.072), (0.119, 0.0, 0.032)),
        ((0.0745, 0.0, 0.024), (0.098, 0.0, 0.022), (0.068, 0.0, 0.025)),
    ]
    bsp.bezier_points.add(len(pts_h) - 1)
    for bp, (co, hl, hr) in zip(bsp.bezier_points, pts_h):
        bp.co = co
        bp.handle_left = hl
        bp.handle_right = hr
    handle = bpy.data.objects.new("Teapot_GoldHandle", h_cv)
    handle.data.materials.append(gold_mat)
    link_obj(handle, col).parent = rig

    for cname, loc, rot in [
        ("HandleFillet_Top", (0.057, 0.0, 0.108), (0.0, math.radians(80), 0.0)),
        ("HandleFillet_Bot", (0.0755, 0.0, 0.024), (0.0, math.radians(96), 0.0)),
    ]:
        fo = screw_lathe(cname, [(0.0052, -0.0020), (0.0050, 0.0002), (0.0036, 0.0018), (0.0028, 0.0032), (0.0, 0.0032)], steps=40, subsurf=1, col=col)
        fo.data.materials.append(gold_mat)
        fo.scale = (0.72, 1.15, 1.0)
        fo.location = loc
        fo.rotation_euler = rot
        fo.parent = rig
    return handle


def build_teapot(col=None):
    col = col or get_or_make_col("Hero")
    rig = make_empty("TeapotRig", (0, 0, 0), col)
    glass_mat = mat_borosilicate_glass()
    gold_mat = mat_gold()
    steel_mat = mat_steel("Mat_SpoutCoilSteel", "#E2E6EB", 0.10)
    crystal_mat = mat_crystal_knob()
    seal_mat = mat_silicone_seal()

    outer = _teapot_outer_smooth()
    wall = 0.0025
    inner = [(max(0.0, r - wall), z) for r, z in reversed(outer[1:]) if z > 0.0050]
    inner += [(0.036, 0.0058), (0.0, 0.0052)]
    lip_mid_r = outer[-1][0] - wall * 0.5
    profile = outer + [(outer[-1][0] - 0.0003, outer[-1][1] + 0.0012), (lip_mid_r, outer[-1][1] + 0.0017), (outer[-1][0] - wall + 0.0003, outer[-1][1] + 0.0012)] + inner
    body = screw_lathe("Teapot_GlassBody", profile, steps=96, subsurf=1, col=col)
    body.data.materials.append(glass_mat)
    body.parent = rig

    build_slender_spout(col, glass_mat, steel_mat, rig)
    build_gold_ribbon_handle(col, gold_mat, rig)

    lid_rig = make_empty("LidRig", (0, 0, 0), col)
    lid_rig.parent = rig
    lid_prof = [
        (0.000, 0.1290), (0.0565, 0.1290), (0.0596, 0.1296), (0.0604, 0.1310), (0.0604, 0.1342),
        (0.0594, 0.1356), (0.0575, 0.1360), (0.0155, 0.1360), (0.0132, 0.1368), (0.0124, 0.1386),
        (0.0086, 0.1404), (0.0108, 0.1424), (0.0110, 0.1438), (0.0070, 0.1458), (0.0066, 0.1502),
        (0.0098, 0.1526), (0.0098, 0.1544), (0.0072, 0.1560), (0.0108, 0.1586), (0.0112, 0.1604), (0.000, 0.1604),
    ]
    lid_obj = screw_lathe("Teapot_GoldLid", lid_prof, steps=96, subsurf=1, col=col)
    lid_obj.data.materials.append(gold_mat)
    lid_obj.parent = lid_rig

    seal_prof = [
        (0.0496, 0.1165), (0.0528, 0.1172), (0.0532, 0.1190), (0.0518, 0.1202), (0.0532, 0.1218),
        (0.0532, 0.1246), (0.0518, 0.1258), (0.0530, 0.1274), (0.0530, 0.1292), (0.0496, 0.1292), (0.0496, 0.1165),
    ]
    seal_obj = screw_lathe("Teapot_LidSeal", seal_prof, steps=72, subsurf=0, col=col)
    seal_obj.data.materials.append(seal_mat)
    seal_obj.parent = lid_rig

    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.0185)
    for v in bm.verts:
        v.co.z *= 0.94
        v.co.z += 0.1772
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.00025, segments=1, affect="EDGES", clamp_overlap=True)
    recalc_normals(bm)
    km = bpy.data.meshes.new("Teapot_CrystalKnob")
    bm.to_mesh(km)
    bm.free()
    ko = bpy.data.objects.new("Teapot_CrystalKnob", km)
    shade_flat(ko)
    ko.data.materials.append(crystal_mat)
    link_obj(ko, col).parent = lid_rig

    liq_mat = mat_amber_tea()
    liq_obj, sk_map = build_progressive_liquid(col, liq_mat)
    liq_obj.parent = rig
    return {"rig": rig, "body": body, "lid": lid_rig, "liquid": liq_obj, "liquid_mat": liq_mat, "sk": sk_map}


def build_orange_slice(name="OrangeSlice", radius=0.038, thickness=0.0076, arc_deg=184.0, col=None):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    segs_a, segs_r = 48, 12
    arc = math.radians(arc_deg)
    a0 = -arc * 0.5
    top_rings, bot_rings = [], []
    for ir in range(segs_r + 1):
        rf = ir / segs_r
        rr = radius * rf
        ht = (thickness * 0.5) * (1.0 - 0.18 * (rf ** 3))
        tr, br = [], []
        for ia in range(segs_a + 1):
            ang = a0 + arc * (ia / segs_a)
            x, y = rr * math.cos(ang), rr * math.sin(ang)
            z_off = 0.0022 * (rf ** 2) * math.cos(ang * 1.35)
            tr.append(bm.verts.new((x, y, ht + z_off)))
            br.append(bm.verts.new((x, y, -ht + z_off)))
        top_rings.append(tr)
        bot_rings.append(br)
    for ir in range(segs_r):
        for ia in range(segs_a):
            f_top = bm.faces.new((top_rings[ir][ia], top_rings[ir + 1][ia], top_rings[ir + 1][ia + 1], top_rings[ir][ia + 1]))
            f_bot = bm.faces.new((bot_rings[ir][ia], bot_rings[ir][ia + 1], bot_rings[ir + 1][ia + 1], bot_rings[ir + 1][ia]))
            for f in (f_top, f_bot):
                f.material_index = 0
                for loop in f.loops:
                    co = loop.vert.co
                    loop[uv_layer].uv = (0.5 + co.x / (2.0 * radius), 0.5 + co.y / (2.0 * radius))
    mid_peel = [bm.verts.new((radius * 1.012 * math.cos(a0 + arc * ia / segs_a), radius * 1.012 * math.sin(a0 + arc * ia / segs_a), 0.0022 * math.cos((a0 + arc * ia / segs_a) * 1.35))) for ia in range(segs_a + 1)]
    for ia in range(segs_a):
        u0, u1 = ia / segs_a, (ia + 1) / segs_a
        f1 = bm.faces.new((top_rings[segs_r][ia], mid_peel[ia], mid_peel[ia + 1], top_rings[segs_r][ia + 1]))
        f2 = bm.faces.new((mid_peel[ia], bot_rings[segs_r][ia], bot_rings[segs_r][ia + 1], mid_peel[ia + 1]))
        f1.material_index = f2.material_index = 1
        for loop, uv in zip(f1.loops, [(u0, 1.0), (u0, 0.5), (u1, 0.5), (u1, 1.0)]):
            loop[uv_layer].uv = uv
        for loop, uv in zip(f2.loops, [(u0, 0.5), (u0, 0.0), (u1, 0.0), (u1, 0.5)]):
            loop[uv_layer].uv = uv
    for ir in range(segs_r):
        for ia in (0, segs_a):
            f = bm.faces.new((top_rings[ir][0], bot_rings[ir][0], bot_rings[ir + 1][0], top_rings[ir + 1][0]) if ia == 0 else (top_rings[ir + 1][segs_a], bot_rings[ir + 1][segs_a], bot_rings[ir][segs_a], top_rings[ir][segs_a]))
            f.material_index = 0
            for loop in f.loops:
                co = loop.vert.co
                loop[uv_layer].uv = (0.5 + co.x / (2.0 * radius), 0.5 + co.y / (2.0 * radius))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    recalc_normals(bm)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat_orange_flesh())
    obj.data.materials.append(mat_orange_peel())
    shade_smooth(obj)
    return link_obj(obj, col)


def build_mint_leaf(name="MintLeaf", length=0.036, width=0.022, curl=1.0, col=None):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    nu, nv = 14, 24
    grid = []
    for iv in range(nv + 1):
        v = iv / nv
        w_env = math.sin(math.pi * (v ** 0.78))
        tooth = 0.0
        if 0.08 < v < 0.94:
            phase = (v * 9.5) % 1.0
            tooth = 0.14 * (phase ** 0.6 if phase < 0.72 else (1.0 - phase) / 0.28)
        half_w = 0.5 * width * w_env * (0.94 + tooth)
        row = []
        for iu in range(nu + 1):
            u = iu / nu
            du = u - 0.5
            vein_coord = v * 12.0 - abs(du) * 10.0
            pucker = 0.0012 * (math.sin(vein_coord * math.pi) ** 2) * (1.0 - abs(du) * 1.4)
            z = (-0.0095 * curl * ((v - 0.30) ** 2)) + (0.0046 * abs(du)) + pucker + 0.0007 * math.sin(v * 14.0) * (du * 2.0)
            row.append(bm.verts.new((du * 2.0 * half_w, v * length, z)))
        grid.append(row)
    for iv in range(nv):
        for iu in range(nu):
            f = bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
            for loop, uv in zip(f.loops, [(iu / nu, iv / nv), ((iu + 1) / nu, iv / nv), ((iu + 1) / nu, (iv + 1) / nv), (iu / nu, (iv + 1) / nv)]):
                loop[uv_layer].uv = uv
    recalc_normals(bm)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat_mint_leaf())
    mod = obj.modifiers.new("Solidify", "SOLIDIFY")
    mod.thickness = 0.00065
    shade_smooth(obj)
    return link_obj(obj, col)


def build_mint_sprig(name="MintSprig", col=None, scale=1.0):
    rig = make_empty(name, (0, 0, 0), col)
    scv = bpy.data.curves.new(f"{name}_Stem", "CURVE")
    scv.dimensions = "3D"
    scv.bevel_depth = 0.0009 * scale
    scv.bevel_resolution = 5
    sp = scv.splines.new("BEZIER")
    sp.bezier_points.add(1)
    sp.bezier_points[0].co = (0.0, -0.012 * scale, -0.002 * scale)
    sp.bezier_points[1].co = (0.0, 0.008 * scale, 0.007 * scale)
    stem = bpy.data.objects.new(f"{name}_StemObj", scv)
    stem.data.materials.append(mat_mint_leaf())
    link_obj(stem, col).parent = rig
    for idx, (loc, rot, sc, curl) in enumerate([
        ((0.0, 0.0, 0.0), (0.20, 0.05, 0.08), 1.05 * scale, 1.15),
        ((0.0, 0.0, 0.002), (0.28, 0.14, 1.28), 0.94 * scale, 0.95),
        ((0.0, 0.0, 0.002), (0.24, -0.12, -1.32), 0.90 * scale, 1.05),
        ((0.0, 0.005, 0.006), (0.45, 0.08, 2.75), 0.72 * scale, 0.88),
        ((0.0, 0.006, 0.007), (0.50, -0.10, -2.45), 0.66 * scale, 1.10),
    ]):
        lf = build_mint_leaf(f"{name}_L{idx}", length=0.036 * sc, width=0.022 * sc, curl=curl, col=col)
        lf.location = loc
        lf.rotation_euler = rot
        lf.parent = rig
    return rig


def build_earl_grey_leaves(col=None, count=75, seed=84):
    rng = random.Random(seed)
    black_mat = mat_earl_grey(bergamot=False)
    blue_mat = mat_earl_grey(bergamot=True)
    leaves = []
    for i in range(count):
        is_berg = (i % 10 == 0)
        bm = bmesh.new()
        segs = 6
        length = rng.uniform(0.009, 0.017) if not is_berg else rng.uniform(0.005, 0.008)
        width = rng.uniform(0.0019, 0.0034)
        curve_amt = rng.uniform(0.002, 0.0055)
        twist_amt = rng.uniform(0.7, 2.4)
        prev = None
        for s in range(segs + 1):
            t = s / segs
            w = width * math.sin(math.pi * max(0.08, min(0.95, t)))
            cx = (t - 0.5) * length
            cy = curve_amt * math.sin(t * math.pi)
            ang = t * twist_amt
            dx, dy = -w * 0.5 * math.sin(ang), w * 0.5 * math.cos(ang)
            v0 = bm.verts.new((cx + dx, cy + dy * 0.3, -w * 0.5 * math.cos(ang)))
            v1 = bm.verts.new((cx - dx, cy - dy * 0.3, w * 0.5 * math.cos(ang)))
            if prev:
                bm.faces.new((prev[0], prev[1], v1, v0))
            prev = (v0, v1)
        recalc_normals(bm)
        mesh = bpy.data.meshes.new(f"TeaLeaf_{i}")
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(f"TeaLeaf_{i}", mesh)
        obj.data.materials.append(blue_mat if is_berg else black_mat)
        mod = obj.modifiers.new("Sol", "SOLIDIFY")
        mod.thickness = 0.00045
        shade_smooth(obj)
        link_obj(obj, col)
        leaves.append(obj)
    return leaves


def build_dew_droplets(col, count=95, z_min=0.095, z_max=0.125, seed=81):
    rng = random.Random(seed)
    bm = bmesh.new()
    for _ in range(count):
        z = rng.uniform(z_min, z_max)
        ang = rng.uniform(0.0, 2.0 * math.pi)
        r = teapot_inner_radius_at(z) - 0.0007
        sz = rng.uniform(0.0005, 0.0013)
        xf = Matrix.Translation((r * math.cos(ang), r * math.sin(ang), z)) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Diagonal((0.40, 1.0, 1.18, 1.0))
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=sz, matrix=xf)
    recalc_normals(bm)
    mesh = bpy.data.meshes.new("DewDroplets")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("DewDroplets", mesh)
    shade_smooth(obj)
    obj.data.materials.append(mat_dew_drop())
    return link_obj(obj, col)


def build_fine_bubbles(col=None, count=180, z_min=0.020, z_max=0.094, nozzle_xy=(0.030, 0.0), seed=88):
    rng = random.Random(seed)
    bm = bmesh.new()
    for i in range(count):
        if i < int(count * 0.52):
            ang = rng.uniform(0.0, 2.0 * math.pi)
            rr = rng.uniform(0.003, 0.026)
            x, y, z = nozzle_xy[0] + rr * math.cos(ang), nozzle_xy[1] + rr * math.sin(ang), rng.uniform(0.032, z_max)
            rad = rng.uniform(0.00035, 0.00095)
        elif i < int(count * 0.80):
            ang = rng.uniform(0.0, 2.0 * math.pi)
            rr = rng.uniform(0.014, 0.068)
            x, y, z = rr * math.cos(ang), rr * math.sin(ang), rng.uniform(z_min, z_max)
            rad = rng.uniform(0.00035, 0.00085)
        else:
            ang = rng.uniform(0.0, 2.0 * math.pi)
            rr = rng.uniform(0.040, 0.059)
            x, y, z = rr * math.cos(ang), rr * math.sin(ang), rng.uniform(z_max - 0.001, z_max + 0.0012)
            rad = rng.uniform(0.00045, 0.00105)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rad, matrix=Matrix.Translation((x, y, z)))
    recalc_normals(bm)
    mesh = bpy.data.meshes.new("MicroBubbles")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("MicroBubbles", mesh)
    obj.data.materials.append(mat_micro_bubble())
    obj.visible_shadow = False
    shade_smooth(obj)
    return link_obj(obj, col)


def build_muddler(col=None):
    rig = make_empty("MuddlerRig", (0, 0, 0), col)
    h_prof = [(0.0, 0.024), (0.013, 0.024), (0.0135, 0.045), (0.0110, 0.095), (0.0138, 0.155), (0.0175, 0.195), (0.0168, 0.220), (0.010, 0.230), (0.0, 0.232)]
    h_obj = screw_lathe("Muddler_Walnut", h_prof, steps=48, subsurf=1, col=col)
    h_obj.data.materials.append(mat_walnut())
    h_obj.parent = rig
    n_obj = screw_lathe("Muddler_Collar", [(0.0, 0.014), (0.0135, 0.014), (0.0146, 0.016), (0.0146, 0.025), (0.0135, 0.026), (0.0, 0.026)], steps=48, subsurf=0, col=col)
    n_obj.data.materials.append(mat_gold("Mat_MuddlerGold", "#E0B964", 0.12))
    n_obj.parent = rig
    hd_obj = screw_lathe("Muddler_Head", [(0.0, 0.0), (0.0155, 0.0), (0.0168, 0.003), (0.0165, 0.014), (0.013, 0.015), (0.0, 0.015)], steps=48, subsurf=0, col=col)
    hd_obj.data.materials.append(mat_matte_rubber())
    hd_obj.parent = rig
    return rig


def build_jigger(col=None):
    rig = make_empty("JiggerRig", (0, 0, 0), col)
    prof = [
        (0.0195, -0.052), (0.0205, -0.050), (0.0172, -0.032), (0.0125, -0.014), (0.0085, -0.002),
        (0.0085, 0.002), (0.0135, 0.016), (0.0215, 0.044), (0.0258, 0.068), (0.0268, 0.070),
        (0.0246, 0.070), (0.0200, 0.044), (0.0120, 0.016), (0.0070, 0.003), (0.0, 0.002),
    ]
    body = screw_lathe("Jigger_Body", prof, steps=64, subsurf=1, col=col)
    body.data.materials.append(mat_steel("Mat_JiggerSteel", "#E2E6EA", 0.10))
    body.parent = rig
    band = screw_lathe("Jigger_GoldBand", [(0.0, -0.0045), (0.0092, -0.0045), (0.0104, -0.0038), (0.0104, 0.0038), (0.0092, 0.0045), (0.0, 0.0045)], steps=48, subsurf=0, col=col)
    band.data.materials.append(mat_gold("Mat_JiggerGold", "#E8C068", 0.08))
    band.parent = rig
    return rig


def build_pour_stream(name: str, mat, radius_top=0.0056, radius_bot=0.0034, height=0.145, curve_x=0.024, col=None):
    bm = bmesh.new()
    segs_v, segs_r = 24, 24
    rings = []
    for iv in range(segs_v + 1):
        t = iv / segs_v
        x = curve_x * (1.0 - (1.0 - t) ** 2.0) - curve_x
        z = height * (1.0 - t ** 1.35)
        r = (radius_top * (1.0 - t) + radius_bot * t) * (1.0 + 0.05 * math.sin(t * 14.0))
        rings.append([bm.verts.new((x + r * math.cos(2 * math.pi * ir / segs_r), r * math.sin(2 * math.pi * ir / segs_r), z)) for ir in range(segs_r)])
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for i in range(segs_r):
            ni = (i + 1) % segs_r
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    recalc_normals(bm)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    shade_smooth(obj)
    return link_obj(obj, col)


def build_bar_spoon(col=None):
    rig = make_empty("BarSpoonRig", (0, 0, 0), col)
    gold = mat_gold("Mat_SpoonGold", "#EBC46A", 0.07)
    for k, phase in enumerate((0.0, math.pi)):
        cv = bpy.data.curves.new(f"SpoonShaft_{k}", "CURVE")
        cv.dimensions = "3D"
        cv.bevel_depth = 0.0017
        cv.bevel_resolution = 6
        sp = cv.splines.new("POLY")
        sp.points.add(79)
        for i in range(80):
            t = i / 79
            z = 0.032 + t * 0.255
            twist = t * 13.0 * math.pi + phase
            rr = 0.0019 if t < 0.88 else 0.0019 * (1.0 - (t - 0.88) / 0.12)
            sp.points[i].co = (rr * math.cos(twist), rr * math.sin(twist), z, 1.0)
        obj = bpy.data.objects.new(f"SpoonShaft_{k}", cv)
        obj.data.materials.append(gold)
        link_obj(obj, col).parent = rig
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=1.0)
    for v in bm.verts:
        v.co.x *= 0.011
        v.co.y *= 0.0038
        v.co.z *= 0.019
        if v.co.y > 0.0012:
            v.co.y -= (0.019 - abs(v.co.z)) * 0.08
        v.co.z += 0.018
    recalc_normals(bm)
    mesh = bpy.data.meshes.new("SpoonBowl")
    bm.to_mesh(mesh)
    bm.free()
    bowl = bpy.data.objects.new("SpoonBowl", mesh)
    bowl.data.materials.append(gold)
    shade_smooth(bowl)
    link_obj(bowl, col).parent = rig
    return rig


def build_steam_wand(col=None):
    rig = make_empty("SteamWandRig", (0, 0, 0), col)
    chrome = mat_steel("Mat_WandChrome", "#E8ECEF", 0.08)
    brass = mat_gold("Mat_WandBrass", "#DEB45A", 0.16)
    rubber = mat_matte_rubber()
    cv = bpy.data.curves.new("WandPipe", "CURVE")
    cv.dimensions = "3D"
    cv.bevel_depth = 0.0032
    cv.bevel_resolution = 12
    bsp = cv.splines.new("BEZIER")
    pts = [
        ((0.0, 0.0, 0.012), (0.0, 0.0, -0.015), (0.0, 0.0, 0.055)),
        ((0.022, 0.0, 0.135), (0.004, 0.0, 0.095), (0.044, 0.0, 0.178)),
        ((0.145, 0.0, 0.365), (0.088, 0.0, 0.275), (0.184, 0.0, 0.415)),
    ]
    bsp.bezier_points.add(len(pts) - 1)
    for bp, (co, hl, hr) in zip(bsp.bezier_points, pts):
        bp.co, bp.handle_left, bp.handle_right = co, hl, hr
    pipe = bpy.data.objects.new("Wand_Pipe", cv)
    pipe.data.materials.append(chrome)
    link_obj(pipe, col).parent = rig

    cv2 = bpy.data.curves.new("WandGrip", "CURVE")
    cv2.dimensions = "3D"
    cv2.bevel_depth = 0.0052
    cv2.bevel_resolution = 12
    sp2 = cv2.splines.new("BEZIER")
    sp2.bezier_points.add(1)
    sp2.bezier_points[0].co, sp2.bezier_points[0].handle_left, sp2.bezier_points[0].handle_right = (0.009, 0.0, 0.082), (0.004, 0.0, 0.062), (0.014, 0.0, 0.102)
    sp2.bezier_points[1].co, sp2.bezier_points[1].handle_left, sp2.bezier_points[1].handle_right = (0.032, 0.0, 0.155), (0.022, 0.0, 0.135), (0.042, 0.0, 0.175)
    grip = bpy.data.objects.new("Wand_Grip", cv2)
    grip.data.materials.append(rubber)
    link_obj(grip, col).parent = rig

    nozzle = screw_lathe("Wand_Nozzle", [(0.0, 0.0), (0.0042, 0.0012), (0.0052, 0.0045), (0.0052, 0.0115), (0.0042, 0.0140), (0.0, 0.0140)], steps=32, subsurf=0, col=col)
    nozzle.data.materials.append(brass)
    nozzle.parent = rig
    return rig


def build_candle_warmer(col=None):
    rig = make_empty("CandleWarmerRig", (0, 0, 0), col)
    gold = mat_gold("Mat_WarmerGold", "#DFB35C", 0.14)
    glass = mat_borosilicate_glass("Mat_WarmerGlass", roughness=0.018)
    steel = mat_steel("Mat_TealightCup", "#C8CED4", 0.22)

    base = screw_lathe("Warmer_Base", [(0.0, 0.0), (0.068, 0.0), (0.072, 0.004), (0.068, 0.008), (0.025, 0.008), (0.022, 0.011), (0.0, 0.011)], steps=72, subsurf=1, col=col)
    base.data.materials.append(gold)
    base.parent = rig

    top_ring = screw_lathe("Warmer_TopRing", [(0.048, 0.053), (0.066, 0.053), (0.069, 0.0565), (0.066, 0.060), (0.050, 0.060), (0.048, 0.0565), (0.048, 0.053)], steps=72, subsurf=1, col=col)
    top_ring.data.materials.append(gold)
    top_ring.parent = rig

    for i in range(6):
        ang = 2.0 * math.pi * i / 6.0
        cv = bpy.data.curves.new(f"WarmerArch_{i}", "CURVE")
        cv.dimensions = "3D"
        cv.bevel_depth = 0.0028
        cv.bevel_resolution = 6
        sp = cv.splines.new("BEZIER")
        sp.bezier_points.add(1)
        sp.bezier_points[0].co = (0.064 * math.cos(ang), 0.064 * math.sin(ang), 0.007)
        sp.bezier_points[0].handle_left = (0.064 * math.cos(ang), 0.064 * math.sin(ang), 0.002)
        sp.bezier_points[0].handle_right = (0.072 * math.cos(ang), 0.072 * math.sin(ang), 0.025)
        sp.bezier_points[1].co = (0.063 * math.cos(ang), 0.063 * math.sin(ang), 0.056)
        sp.bezier_points[1].handle_left = (0.071 * math.cos(ang), 0.071 * math.sin(ang), 0.039)
        sp.bezier_points[1].handle_right = (0.063 * math.cos(ang), 0.063 * math.sin(ang), 0.060)
        pillar = bpy.data.objects.new(f"WarmerPillar_{i}", cv)
        pillar.data.materials.append(gold)
        link_obj(pillar, col).parent = rig

    shield = screw_lathe("Warmer_GlassShield", [(0.052, 0.009), (0.052, 0.052), (0.050, 0.052), (0.050, 0.009), (0.052, 0.009)], steps=64, subsurf=0, col=col)
    shield.data.materials.append(glass)
    shield.parent = rig

    cup = screw_lathe("Tealight_Cup", [(0.0, 0.011), (0.019, 0.011), (0.020, 0.023), (0.0192, 0.023), (0.0185, 0.012), (0.0, 0.012)], steps=48, subsurf=0, col=col)
    cup.data.materials.append(steel)
    cup.parent = rig

    wax = screw_lathe("Tealight_Wax", [(0.0, 0.0125), (0.0185, 0.0125), (0.0185, 0.0215), (0.016, 0.0205), (0.0, 0.0200)], steps=48, subsurf=0, col=col)
    wax.data.materials.append(mat_wax())
    wax.parent = rig

    flame = screw_lathe("Tealight_Flame", [(0.0, 0.022), (0.0042, 0.025), (0.0052, 0.030), (0.0036, 0.037), (0.0014, 0.044), (0.0, 0.048)], steps=32, subsurf=0, col=col)
    flame.data.materials.append(mat_flame())
    flame.visible_shadow = False
    flame.parent = rig

    ld = bpy.data.lights.new("CandlePointLight", "POINT")
    ld.color = srgb("#FF9B32")
    ld.energy = 12.0
    ld.shadow_soft_size = 0.014
    lobj = bpy.data.objects.new("CandlePointLight", ld)
    lobj.location = (0.0, 0.0, 0.036)
    link_obj(lobj, col).parent = rig
    return {"rig": rig, "flame": flame, "light": lobj, "top_z": 0.060}


def build_volumetric_steam(col=None, origin=(0.008, 0.0, 0.104), height=0.255):
    r_bot, r_top = 0.056, 0.135
    prof = [(0.0, 0.0), (r_bot, 0.0), (r_bot * 1.15, height * 0.22), (r_bot * 1.52, height * 0.55), (r_top, height * 0.90), (r_top * 0.88, height), (0.0, height)]
    dom = screw_lathe("SteamVolumeDomain", prof, steps=40, subsurf=0, col=col)
    dom.location = origin
    mat = mat_volumetric_steam("Mat_VolumetricSteam", height=height)
    dom.data.materials.append(mat)
    dom.visible_shadow = False
    return dom, mat


# ---------------------------------------------------------------------------
# Stage, Dynamic Lighting, Typography Plates & Camera
# ---------------------------------------------------------------------------

def _area_light(name, loc, size, size_y, energy, hex_col, target=(0, 0, 0.095), shape="RECTANGLE", spread_deg=105.0, col=None):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = shape
    ld.size = size
    ld.size_y = size_y
    ld.energy = energy
    ld.color = srgb(hex_col)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    obj.visible_camera = False
    tgt = make_empty(f"{name}_Tgt", target, col)
    aim_at(obj, tgt)
    return link_obj(obj, col)


SHOT_SPECS = {
    # cid: (f0, f1, lens_mm, fstop, roll_deg, cam_start, cam_end, tgt_start, tgt_end)
    "ch0":  (1,   106, 38.0, 16.0, 0.0, (-0.100, -0.450, 0.058), ( 0.050, -0.360, 0.068), ( 0.000,  0.000, 0.118), ( 0.000,  0.000, 0.122)),
    "ch1":  (107, 185, 64.0, 16.0, 0.0, (-0.220, -0.330, 0.145), (-0.170, -0.290, 0.135), (-0.052,  0.000, 0.122), (-0.048,  0.000, 0.120)),
    "ch2":  (186, 257, 46.0, 16.0, 0.0, ( 0.030, -0.135, 0.455), (-0.020, -0.115, 0.415), ( 0.000,  0.000, 0.055), ( 0.000,  0.000, 0.055)),
    "ch3":  (258, 338, 82.0, 22.0, 0.0, (-0.095, -0.300, 0.102), (-0.045, -0.275, 0.095), (-0.014, -0.012, 0.054), (-0.012, -0.010, 0.054)),
    "ch4a": (339, 399, 56.0, 16.0, 0.0, ( 0.220, -0.350, 0.225), ( 0.160, -0.330, 0.205), ( 0.048,  0.000, 0.135), ( 0.042,  0.000, 0.132)),
    "ch4b": (400, 453, 44.0, 16.0, 0.0, (-0.180, -0.340, 0.068), (-0.120, -0.310, 0.074), ( 0.018,  0.000, 0.145), ( 0.016,  0.000, 0.142)),
    "ch4c": (454, 508, 60.0, 16.0, 0.0, ( 0.280, -0.310, 0.168), (-0.100, -0.400, 0.155), (-0.015,  0.000, 0.115), (-0.010,  0.000, 0.118)),
    "ch4d": (509, 562, 76.0, 22.0, 0.0, (-0.150, -0.290, 0.092), (-0.110, -0.265, 0.086), ( 0.016,  0.000, 0.066), ( 0.014,  0.000, 0.064)),
    "ch5":  (563, 633, 48.0, 16.0, 0.0, ( 0.140, -0.210, 0.390), (-0.120, -0.220, 0.375), ( 0.000,  0.000, 0.072), ( 0.000,  0.000, 0.072)),
    "ch6":  (634, 696, 50.0, 16.0, 0.0, (-0.340, -0.250, 0.185), (-0.280, -0.280, 0.175), ( 0.010,  0.000, 0.155), ( 0.008,  0.000, 0.152)),
    "ch7":  (697, 742, 42.0, 16.0, 6.0, ( 0.240, -0.330, 0.098), ( 0.170, -0.290, 0.108), (-0.018,  0.000, 0.128), (-0.014,  0.000, 0.126)),
    "ch8":  (743, 813, 54.0, 16.0, 0.0, ( 0.250, -0.390, 0.195), (-0.230, -0.365, 0.128), ( 0.005,  0.000, 0.126), ( 0.005,  0.000, 0.126)),
    "ch9a": (814, 875, 45.0, 16.0, 0.0, (-0.160, -0.450, 0.095), (-0.080, -0.440, 0.108), ( 0.000,  0.000, 0.135), ( 0.000,  0.000, 0.138)),
    "ch9b": (876, 1000, 50.0, 16.0, 0.0, ( 0.140, -0.530, 0.172), (-0.110, -0.600, 0.190), ( 0.000,  0.000, 0.138), ( 0.000,  0.000, 0.136)),
}

# Camera-space multi-plane typography layout: mode = "back" | "front" | "split"
# Entries: (distance_m, width_fraction, off_x, off_y, enter_motion)
TYPO_PLACEMENTS = {
    "ch0":  {"mode": "back",  "back":  (0.62, 0.98, 0.00,  0.22, "scale_pop")},
    "ch1":  {"mode": "front", "front": (0.21, 0.94, 0.00,  0.08, "slide_right")},
    "ch2":  {"mode": "front", "front": (0.20, 0.96, 0.00,  0.20, "drop_down")},
    "ch3":  {"mode": "split", "back":  (0.48, 0.88, 0.00,  0.32, "scale_pop"),
                              "front": (0.165, 0.96, 0.00, -0.09, "slide_left")},
    "ch4a": {"mode": "back",  "back":  (0.60, 0.98, 0.00,  0.24, "slide_right")},
    "ch4b": {"mode": "front", "front": (0.20, 0.96, 0.00,  0.22, "rise_up")},
    "ch4c": {"mode": "back",  "back":  (0.58, 0.98, 0.00,  0.23, "slide_left")},
    "ch4d": {"mode": "front", "front": (0.175, 0.95, 0.00, -0.06, "drop_down")},
    "ch5":  {"mode": "split", "back":  (0.44, 0.92, 0.00,  0.29, "rise_up"),
                              "front": (0.195, 0.96, 0.00, -0.06, "slide_left")},
    "ch6":  {"mode": "front", "front": (0.225, 0.96, 0.00,  0.24, "drop_down")},
    "ch7":  {"mode": "back",  "back":  (0.58, 0.98, 0.00,  0.23, "slide_right")},
    "ch8":  {"mode": "split", "back":  (0.64, 1.00, 0.00,  0.26, "parallax_r2l"),
                              "front": (0.245, 0.96, 0.00, -0.19, "parallax_l2r")},
    "ch9a": {"mode": "back",  "back":  (0.68, 1.00, 0.00,  0.24, "rise_up")},
}


def setup_stage():
    col = get_or_make_col("Stage")
    w = bpy.data.worlds.new("StudioWorld")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]

    # Seamless 360-degree revolved cyclorama dome (zero seams from top-down, low-angle, or wide orbit!)
    profile_rz: list[tuple[float, float]] = [(0.0, 0.0), (0.20, 0.0), (0.42, 0.0), (0.55, 0.0)]
    cove_r = 0.60
    for i in range(1, 11):
        ang = -math.pi * 0.5 + (math.pi * 0.5) * (i / 10.0)
        profile_rz.append((0.55 + cove_r * math.cos(ang), cove_r + cove_r * math.sin(ang)))
    for i in range(1, 7):
        t = i / 6.0
        profile_rz.append((1.15 + 0.07 * math.sin(t * math.pi * 0.5), 0.60 + t * 2.00))
    for i in range(1, 9):
        ang = (math.pi * 0.5) * (i / 8.0)
        profile_rz.append((1.22 * math.cos(ang), 2.60 + 0.50 * math.sin(ang)))
    cyc = screw_lathe("Cyclorama", profile_rz, steps=96, subsurf=1, col=col)
    cyc_mat = mat_matte_studio()
    cyc.data.materials.append(cyc_mat)
    shade_smooth(cyc)

    # Studio softboxes positioned safely outside camera envelope & hidden from camera rays
    key_l = _area_light("SoftKey_L", (-0.66, -0.34, 0.44), 0.22, 0.78, 28.0, "#FFF8EE", (0, 0, 0.10), "RECTANGLE", 96.0, col)
    rim_r = _area_light("RimEdge_R", (0.62, 0.24, 0.32), 0.16, 0.80, 34.0, "#FFD794", (0, 0, 0.12), "RECTANGLE", 85.0, col)
    rim_l = _area_light("RimEdge_L", (-0.60, 0.28, 0.30), 0.12, 0.68, 16.0, "#FFF1D8", (0, 0, 0.11), "RECTANGLE", 85.0, col)
    top_b = _area_light("GoldBounce_Top", (0.0, -0.04, 0.82), 0.76, 0.64, 9.5, "#FFF6E8", (0, 0, 0.11), "ELLIPSE", 115.0, col)
    back = _area_light("TeaBackGlow", (0.0, 0.30, 0.085), 0.24, 0.16, 18.0, "#FFAC42", (0, 0, 0.068), "ELLIPSE", 68.0, col)
    for lt in (key_l, rim_r, rim_l, top_b, back):
        lt.visible_camera = False
    back.visible_glossy = False
    back.visible_transmission = False

    # Animate cyclorama palette, world ambient & key/rim/back intensities across all 14 chapters
    mix_col = cyc_mat.node_tree.nodes["StageColors"]
    for idx, (cid, f0, f1, base_hex, glow_hex, w_str, e_key, e_rim, e_back, _, _) in enumerate(CHAPTER_DEFS):
        for kf in (f0 + (5 if idx > 0 else 0), f1 - (5 if idx < len(CHAPTER_DEFS) - 1 else 0)):
            key_socket(mix_col.inputs[6], kf, (*srgb(base_hex), 1.0))
            key_socket(mix_col.inputs[7], kf, (*srgb(glow_hex), 1.0))
            key_socket(bg.inputs[0], kf, (*srgb(base_hex), 1.0))
            key_socket(bg.inputs[1], kf, w_str)
            key_l.data.energy = e_key
            key_l.data.keyframe_insert("energy", frame=kf)
            rim_r.data.energy = e_rim
            rim_r.data.keyframe_insert("energy", frame=kf)
            back.data.energy = e_back
            back.data.keyframe_insert("energy", frame=kf)

    return {"cyc": cyc, "key_l": key_l, "rim_r": rim_r, "rim_l": rim_l, "top_b": top_b, "back": back}


def _make_cam_typo_plate(name: str, png_path: Path, cam, lens_mm: float, d: float, width_frac: float, off_x: float, off_y: float,
                         f0: int, f1: int, enter: str, is_front: bool, col):
    w_vis = d * 36.0 / lens_mm
    h_vis = w_vis * (RES_Y / RES_X)
    sz = w_vis * width_frac
    hw = sz * 0.5
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    # Quad in camera-local XY facing +Z (toward camera at origin looking along -Z)
    f = bm.faces.new((
        bm.verts.new((-hw, -hw, 0.0)),
        bm.verts.new(( hw, -hw, 0.0)),
        bm.verts.new(( hw,  hw, 0.0)),
        bm.verts.new((-hw,  hw, 0.0)),
    ))
    for loop, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        loop[uv_layer].uv = uv
    recalc_normals(bm)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    mat = mat_typo_plate(png_path, emission_strength=1.02, is_front=is_front)
    obj.data.materials.append(mat)
    obj.visible_shadow = False
    obj.visible_diffuse = False
    obj.visible_glossy = False
    obj.visible_volume_scatter = False
    if is_front:
        obj.visible_transmission = False
    link_obj(obj, col)
    obj.parent = cam

    bx = off_x * w_vis
    by = off_y * h_vis
    bz = -d
    fade_in = min(5, max(2, (f1 - f0) // 6))
    fade_out = min(5, max(2, (f1 - f0) // 6))
    ent_end = min(f1 - fade_out, f0 + 10)

    obj.scale = (1.0, 1.0, 1.0)
    if enter == "slide_right":
        obj.location = (bx + 0.14 * w_vis, by, bz); key_prop(obj, "location", f0)
        obj.location = (bx, by, bz); key_prop(obj, "location", ent_end)
        obj.location = (bx - 0.02 * w_vis, by, bz); key_prop(obj, "location", f1)
    elif enter == "slide_left":
        obj.location = (bx - 0.14 * w_vis, by, bz); key_prop(obj, "location", f0)
        obj.location = (bx, by, bz); key_prop(obj, "location", ent_end)
        obj.location = (bx + 0.02 * w_vis, by, bz); key_prop(obj, "location", f1)
    elif enter == "drop_down":
        obj.location = (bx, by + 0.08 * h_vis, bz); key_prop(obj, "location", f0)
        obj.location = (bx, by, bz); key_prop(obj, "location", ent_end)
        obj.location = (bx, by - 0.012 * h_vis, bz); key_prop(obj, "location", f1)
    elif enter == "rise_up":
        obj.location = (bx, by - 0.07 * h_vis, bz); key_prop(obj, "location", f0)
        obj.location = (bx, by, bz); key_prop(obj, "location", ent_end)
        obj.location = (bx, by + 0.012 * h_vis, bz); key_prop(obj, "location", f1)
    elif enter == "scale_pop":
        obj.location = (bx, by, bz); key_prop(obj, "location", f0); key_prop(obj, "location", f1)
        obj.scale = (0.76, 0.76, 1.0); key_prop(obj, "scale", f0)
        obj.scale = (1.04, 1.04, 1.0); key_prop(obj, "scale", f0 + 7)
        obj.scale = (1.0, 1.0, 1.0); key_prop(obj, "scale", ent_end + 2)
        key_prop(obj, "scale", f1)
    elif enter == "parallax_r2l":
        obj.location = (bx + 0.055 * w_vis, by, bz); key_prop(obj, "location", f0)
        obj.location = (bx - 0.055 * w_vis, by, bz); key_prop(obj, "location", f1)
    elif enter == "parallax_l2r":
        obj.location = (bx - 0.032 * w_vis, by, bz); key_prop(obj, "location", f0)
        obj.location = (bx + 0.032 * w_vis, by, bz); key_prop(obj, "location", f1)
    else:
        obj.location = (bx, by, bz); key_prop(obj, "location", f0); key_prop(obj, "location", f1)

    alpha_node = mat.node_tree.nodes["AlphaMul"]
    if f0 == 1:
        key_socket(alpha_node.outputs[0], 1, 1.0)
    else:
        key_socket(alpha_node.outputs[0], f0, 0.0)
        key_socket(alpha_node.outputs[0], f0 + fade_in, 1.0)
    key_socket(alpha_node.outputs[0], f1 - fade_out, 1.0)
    key_socket(alpha_node.outputs[0], f1, 0.0)
    key_vis_hierarchy(obj, [(f0, f1)])
    return obj


def build_typo_plates(cam):
    col = get_or_make_col("Stage")
    plates = {"back": {}, "front": {}}
    for cid, f0, f1, *_ in CHAPTER_DEFS:
        if cid == "ch9b" or cid not in TYPO_PLACEMENTS:
            continue
        spec = TYPO_PLACEMENTS[cid]
        lens_mm = SHOT_SPECS[cid][2]
        if "back" in spec:
            png_path = TEX_DIR / f"typo_{cid}.png"
            if png_path.exists():
                d, wf, ox, oy, ent = spec["back"]
                plates["back"][cid] = _make_cam_typo_plate(f"TypoBack_{cid}", png_path, cam, lens_mm, d, wf, ox, oy, f0, f1, ent, False, col)
        if "front" in spec:
            fg_path = TEX_DIR / f"typo_{cid}_fg.png"
            src_path = fg_path if fg_path.exists() else (TEX_DIR / f"typo_{cid}.png")
            if src_path.exists():
                d, wf, ox, oy, ent = spec["front"]
                plates["front"][cid] = _make_cam_typo_plate(f"TypoFront_{cid}", src_path, cam, lens_mm, d, wf, ox, oy, f0, f1, ent, True, col)
    return plates


def build_camera():
    col = get_or_make_col("Stage")
    cd = bpy.data.cameras.new("HeroCam")
    cd.lens = 38.0
    cd.sensor_width = 36.0
    cd.sensor_fit = "HORIZONTAL"
    cd.clip_start = 0.02
    cd.clip_end = 15.0
    # Infinite commercial sharpness: zero DOF blur on foreground badges & background Playfair headlines
    cd.dof.use_dof = False
    cd.dof.aperture_fstop = 16.0

    # CamRig carries TRACK_TO; HeroCam is parented to CamRig so local Z Dutch roll animates cleanly!
    cam_rig = make_empty("CamRig", (-0.100, -0.450, 0.058), col)
    tgt = make_empty("HeroCam_Target", (0.000, 0.000, 0.118), col)
    aim_at(cam_rig, tgt)
    cd.dof.focus_object = tgt

    cam = bpy.data.objects.new("HeroCam", cd)
    cam.location = (0.0, 0.0, 0.0)
    cam.rotation_euler = (0.0, 0.0, 0.0)
    link_obj(cam, col)
    cam.parent = cam_rig
    bpy.context.scene.camera = cam

    for cid, (f0, f1, lens, fstop, roll_deg, cam_s, cam_e, tgt_s, tgt_e) in SHOT_SPECS.items():
        if cid == "ch8":
            # Silky continuous 60-degree hero orbit across f743..813 (2s motion test f750..799)
            ch8_keys = [
                (743, ( 0.250, -0.390, 0.195), (0.005, 0.0, 0.126)),
                (750, ( 0.220, -0.395, 0.185), (0.005, 0.0, 0.126)),
                (778, ( 0.030, -0.425, 0.142), (0.005, 0.0, 0.126)),
                (799, (-0.190, -0.375, 0.128), (0.005, 0.0, 0.126)),
                (813, (-0.230, -0.365, 0.128), (0.005, 0.0, 0.126)),
            ]
            for f, cloc, tloc in ch8_keys:
                cam_rig.location = cloc; tgt.location = tloc
                key_prop(cam_rig, "location", f)
                key_prop(tgt, "location", f)
                cd.lens = lens; cd.keyframe_insert("lens", frame=f)
                cd.dof.aperture_fstop = fstop; cd.dof.keyframe_insert("aperture_fstop", frame=f)
                cam.rotation_euler = (0.0, 0.0, math.radians(roll_deg))
                key_prop(cam, "rotation_euler", f)
        else:
            # Snappy cut-in at f0 (CONSTANT so chapters switch boldly!) then smooth drift to f1
            interp_start = "BEZIER" if f0 == 1 else "CONSTANT"
            for f, cloc, tloc, ip in ((f0, cam_s, tgt_s, interp_start), (f1, cam_e, tgt_e, "BEZIER")):
                cam_rig.location = cloc; tgt.location = tloc
                key_prop(cam_rig, "location", f, interp=ip)
                key_prop(tgt, "location", f, interp=ip)
                cd.lens = lens; cd.keyframe_insert("lens", frame=f)
                cd.dof.aperture_fstop = fstop; cd.dof.keyframe_insert("aperture_fstop", frame=f)
                cam.rotation_euler = (0.0, 0.0, math.radians(roll_deg))
                key_prop(cam, "rotation_euler", f, interp=ip)
            # Keep lens/fstop CONSTANT across chapter starts so focal length snaps cleanly per shot
            if f0 > 1 and cd.animation_data and cd.animation_data.action:
                for fc in cd.animation_data.action.fcurves:
                    if fc.data_path in ("lens", "dof.aperture_fstop"):
                        for kp in fc.keyframe_points:
                            if int(round(kp.co.x)) in (f0, f1):
                                kp.interpolation = "CONSTANT"

    return cam, cam_rig, tgt


# ---------------------------------------------------------------------------
# Complete 14-Chapter Continuous Animation Builder
# ---------------------------------------------------------------------------

def build_full_scene():
    setup_stage()
    cam, _cam_rig, _tgt = build_camera()
    build_typo_plates(cam)

    col = get_or_make_col("Hero")
    tp = build_teapot(col=col)
    tp_rig = tp["rig"]
    lid = tp["lid"]
    liq = tp["liquid"]
    sk = tp["sk"]
    liq_nt = tp["liquid_mat"].node_tree
    vol_abs = liq_nt.nodes["LiquidAbs"]
    vol_sc = liq_nt.nodes["LiquidScatter"]
    sh_trans = liq_nt.nodes["ShadowTrans"]
    ripple_mp = liq_nt.nodes["RippleScroll"]

    # VortexRig + PropsRig parented to TeapotRig so ALL ingredients & tools follow chapter entrances & warmer lift!
    vortex = make_empty("VortexRig", (0, 0, 0), col)
    vortex.parent = tp_rig
    props_rig = make_empty("PropsRig", (0, 0, 0), col)
    props_rig.parent = tp_rig

    # 1. Distinct per-chapter entrance animations on TeapotRig (settled cleanly before every Gate 2 mid-frame!)
    def _tp_key(f: int, loc, rot_deg=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0), interp: str = "BEZIER"):
        tp_rig.location = loc
        tp_rig.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        tp_rig.scale = scale
        key_prop(tp_rig, "location", f, interp=interp)
        key_prop(tp_rig, "rotation_euler", f, interp=interp)
        key_prop(tp_rig, "scale", f, interp=interp)

    # ch0 (1..106): scale-up pop + yaw
    _tp_key(1, (0.0, 0.0, 0.0), (0, 0, -28), (0.35, 0.35, 0.35))
    _tp_key(11, (0.0, 0.0, 0.0), (0, 0, -6), (1.03, 1.03, 1.03))
    _tp_key(18, (0.0, 0.0, 0.0), (0, 0, -2), (1.0, 1.0, 1.0))
    _tp_key(106, (0.0, 0.0, 0.0), (0, 0, 8), (1.0, 1.0, 1.0))
    # ch1 (107..185): slide-in from right
    _tp_key(107, (0.24, 0.0, 0.0), (0, 0, 12), (1.0, 1.0, 1.0), interp="CONSTANT")
    _tp_key(121, (0.0, 0.0, 0.0), (0, 0, 0), (1.0, 1.0, 1.0))
    _tp_key(185, (0.0, 0.0, 0.0), (0, 0, -5), (1.0, 1.0, 1.0))
    # ch2 (186..257): drop-bounce from above
    _tp_key(186, (0.0, 0.0, 0.10), (0, 0, 0), (1.0, 1.0, 1.0), interp="CONSTANT")
    _tp_key(195, (0.0, 0.0, 0.0), (0, 0, 0), (1.0, 1.0, 1.0))
    _tp_key(199, (0.0, 0.0, 0.012), (0, 0, 0), (1.0, 1.0, 1.0))
    _tp_key(204, (0.0, 0.0, 0.0), (0, 0, 0), (1.0, 1.0, 1.0))
    _tp_key(257, (0.0, 0.0, 0.0), (0, 0, 10), (1.0, 1.0, 1.0))
    # ch3 (258..338): dramatic spin-in into macro
    _tp_key(258, (0.0, 0.0, 0.0), (0, 0, -115), (1.0, 1.0, 1.0), interp="CONSTANT")
    _tp_key(274, (0.0, 0.0, 0.0), (0, 0, -18), (1.0, 1.0, 1.0))
    _tp_key(338, (0.0, 0.0, 0.0), (0, 0, -10), (1.0, 1.0, 1.0))
    # ch4a (339..399): slide-in from left
    _tp_key(339, (-0.22, 0.0, 0.0), (0, 0, -8), (1.0, 1.0, 1.0), interp="CONSTANT")
    _tp_key(352, (0.0, 0.0, 0.0), (0, 0, 4), (1.0, 1.0, 1.0))
    _tp_key(399, (0.0, 0.0, 0.0), (0, 0, 10), (1.0, 1.0, 1.0))
    # ch4b (400..453): elastic scale-pop + yaw
    _tp_key(400, (0.0, 0.0, 0.0), (0, 0, 25), (0.78, 0.78, 0.78), interp="CONSTANT")
    _tp_key(409, (0.0, 0.0, 0.0), (0, 0, -6), (1.02, 1.02, 1.02))
    _tp_key(414, (0.0, 0.0, 0.0), (0, 0, -12), (1.0, 1.0, 1.0))
    _tp_key(453, (0.0, 0.0, 0.0), (0, 0, -18), (1.0, 1.0, 1.0))
    # ch4c (454..508): counter-spin
    _tp_key(454, (0.0, 0.0, 0.0), (0, 0, 55), (1.0, 1.0, 1.0), interp="CONSTANT")
    _tp_key(467, (0.0, 0.0, 0.0), (0, 0, 14), (1.0, 1.0, 1.0))
    _tp_key(508, (0.0, 0.0, 0.0), (0, 0, 8), (1.0, 1.0, 1.0))
    # ch4d (509..562): drop-settle into ruby macro
    _tp_key(509, (0.0, 0.0, 0.045), (0, 0, 0), (1.0, 1.0, 1.0), interp="CONSTANT")
    _tp_key(520, (0.0, 0.0, 0.0), (0, 0, 0), (1.0, 1.0, 1.0))
    _tp_key(562, (0.0, 0.0, 0.0), (0, 0, -6), (1.0, 1.0, 1.0))
    # ch5 (563..633): vortex launch spin
    _tp_key(563, (0.0, 0.0, 0.0), (0, 0, -45), (1.0, 1.0, 1.0), interp="CONSTANT")
    _tp_key(576, (0.0, 0.0, 0.0), (0, 0, 0), (1.0, 1.0, 1.0))
    _tp_key(633, (0.0, 0.0, 0.0), (0, 0, 6), (1.0, 1.0, 1.0))
    # ch6 (634..696): lateral glide from right
    _tp_key(634, (0.18, 0.0, 0.0), (0, 0, 10), (1.0, 1.0, 1.0), interp="CONSTANT")
    _tp_key(648, (0.0, 0.0, 0.0), (0, 0, 0), (1.0, 1.0, 1.0))
    _tp_key(696, (0.0, 0.0, 0.0), (0, 0, -4), (1.0, 1.0, 1.0))
    # ch7 (697..742): dynamic yaw turn
    _tp_key(697, (0.0, 0.0, 0.0), (0, 0, -24), (1.0, 1.0, 1.0), interp="CONSTANT")
    _tp_key(710, (0.0, 0.0, 0.0), (0, 0, 6), (1.0, 1.0, 1.0))
    _tp_key(742, (0.0, 0.0, 0.0), (0, 0, 14), (1.0, 1.0, 1.0))
    # ch8 (743..813): steady hero yaw while camera sweeps 60° orbit
    _tp_key(743, (0.0, 0.0, 0.0), (0, 0, 6), (1.0, 1.0, 1.0), interp="CONSTANT")
    _tp_key(813, (0.0, 0.0, 0.0), (0, 0, -6), (1.0, 1.0, 1.0))
    # ch9a (814..875): vertical lift onto candle warmer
    _tp_key(814, (0.0, 0.0, 0.0), (0, 0, -6), (1.0, 1.0, 1.0))
    _tp_key(832, (0.0, 0.0, 0.060), (0, 0, -8), (1.0, 1.0, 1.0))
    _tp_key(875, (0.0, 0.0, 0.060), (0, 0, -8), (1.0, 1.0, 1.0))
    # ch9b (876..1000): graceful hero yaw
    _tp_key(1000, (0.0, 0.0, 0.060), (0, 0, 12), (1.0, 1.0, 1.0))

    # 2. LidRig: seated (ch0 1..84) -> lifts out (84..106) -> hidden (107..742) -> hovering tilted left (ch8 743..813) -> glides down flush (ch9a 814..855)
    key_vis_hierarchy(lid, [(1, 106), (743, 1000)])
    lid.location, lid.rotation_euler = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)
    key_prop(lid, "location", 1); key_prop(lid, "rotation_euler", 1)
    key_prop(lid, "location", 80); key_prop(lid, "rotation_euler", 80)
    lid.location, lid.rotation_euler = (0.014, 0.008, 0.048), (math.radians(5), math.radians(-15), math.radians(-4))
    key_prop(lid, "location", 100); key_prop(lid, "rotation_euler", 100)
    lid.location, lid.rotation_euler = (0.014, 0.008, 0.165), (math.radians(5), math.radians(-15), math.radians(-4))
    key_prop(lid, "location", 106); key_prop(lid, "rotation_euler", 106)

    lid.location, lid.rotation_euler = (0.014, 0.008, 0.048), (math.radians(5), math.radians(-15), math.radians(-4))
    key_prop(lid, "location", 743); key_prop(lid, "rotation_euler", 743)
    key_prop(lid, "location", 813); key_prop(lid, "rotation_euler", 813)
    lid.location, lid.rotation_euler = (0.0, 0.0, 0.006), (0.0, 0.0, math.radians(-1))
    key_prop(lid, "location", 848); key_prop(lid, "rotation_euler", 848)
    lid.location, lid.rotation_euler = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)
    key_prop(lid, "location", 854); key_prop(lid, "rotation_euler", 854)
    lid.location = (0.0, 0.0, 0.0018); key_prop(lid, "location", 857)
    lid.location = (0.0, 0.0, 0.0); key_prop(lid, "location", 861)
    key_prop(lid, "location", 1000); key_prop(lid, "rotation_euler", 1000)

    # 3. Progressive Shape-Keyed Liquid (hidden in ch0..ch3, rises monotonically 4a->4b->4c->4d->7!)
    key_vis_hierarchy(liq, [(347, 1000)])
    sk_timings = [
        ("to_4a", 347, 392),
        ("to_4b", 405, 448),
        ("to_4c", 460, 502),
        ("to_4d", 514, 556),
        ("to_mid", 701, 720),
        ("to_full", 720, 738),
    ]
    for name, fs, fe in sk_timings:
        k = sk[name]
        k.value = 0.0; k.keyframe_insert("value", frame=1)
        k.value = 0.0; k.keyframe_insert("value", frame=fs)
        k.value = 1.0; k.keyframe_insert("value", frame=fe)
        k.value = 1.0; k.keyframe_insert("value", frame=1000)

    color_keys = [
        (347, "#D8C832", 4.6, 0.06, "#F0DE58"),  # 4a limon
        (398, "#D8C832", 4.8, 0.06, "#F0DE58"),
        (448, "#DCB828", 4.4, 0.05, "#F2D86C"),  # 4b sugar
        (502, "#D8680C", 8.8, 0.08, "#F28B28"),  # 4c orange syrup
        (556, "#A61C1E", 12.8, 0.08, "#DE4A3A"), # 4d strawberry ruby
        (696, "#A61C1E", 12.4, 0.08, "#DE4A3A"), # ch5-6 ruby base
        (738, "#BC460A", 10.2, 0.08, "#F08C30"), # ch7 boiling water dilution
        (765, "#B85206", 10.5, 0.08, "#F59E3A"), # ch8 pure golden-amber matching reference!
        (1000, "#B85206", 10.5, 0.08, "#F59E3A"),
    ]
    for f, v_hex, v_dens, s_dens, sh_hex in color_keys:
        key_socket(vol_abs.inputs["Color"], f, (*srgb(v_hex), 1.0))
        key_socket(vol_abs.inputs["Density"], f, v_dens)
        key_socket(vol_sc.inputs["Density"], f, s_dens)
        key_socket(sh_trans.inputs["Color"], f, (*srgb(sh_hex), 1.0))

    key_socket(ripple_mp.inputs["Location"], 347, (0.0, 0.0, 0.0))
    key_socket(ripple_mp.inputs["Location"], 562, (0.2, 0.1, 0.0))
    key_socket(ripple_mp.inputs["Location"], 633, (2.4, 1.8, 0.8))
    key_socket(ripple_mp.inputs["Location"], 696, (2.6, 1.9, 0.9))
    key_socket(ripple_mp.inputs["Location"], 813, (6.2, 4.4, 1.8))
    key_socket(ripple_mp.inputs["Location"], 1000, (6.6, 4.7, 2.0))

    # 4. Orange half-slices (dynamic tumbling drop ch2 from z=0.34 -> rest ch3..ch6 -> float upward ch7 -> hero ch8..ch9!)
    orange_defs = [
        ("Orange_FrontHero", (-0.008, -0.052, 0.056), (math.radians(82), math.radians(-98), math.radians(14)), 1.02,
         (-0.012, -0.036, 0.024), (math.radians(78), math.radians(-92), math.radians(20)), (-0.04, -0.08, 0.34), 190, 214),
        ("Orange_FrontRight", (0.044, -0.041, 0.066), (math.radians(78), math.radians(-78), math.radians(-38)), 0.92,
         (0.034, -0.028, 0.026), (math.radians(74), math.radians(-72), math.radians(-32)), (0.06, -0.06, 0.33), 198, 222),
        ("Orange_TopLeft", (-0.028, 0.006, 0.088), (math.radians(16), math.radians(18), math.radians(42)), 0.92,
         (-0.030, 0.012, 0.028), (math.radians(22), math.radians(14), math.radians(48)), (-0.06, 0.03, 0.35), 206, 232),
        ("Orange_BackRight", (0.022, 0.026, 0.085), (math.radians(-18), math.radians(-20), math.radians(-58)), 0.88,
         (0.020, 0.026, 0.029), (math.radians(-16), math.radians(-18), math.radians(-54)), (0.05, 0.05, 0.34), 214, 240),
    ]
    for name, h_loc, h_rot, sc, r_loc, r_rot, drop_start, fs, fe in orange_defs:
        sl = build_orange_slice(name, radius=0.038 * sc, thickness=0.0076, col=col)
        sl.parent = vortex
        key_vis_hierarchy(sl, [(fs, 1000)])
        sl.location = drop_start
        sl.rotation_euler = (r_rot[0] + 2.4, r_rot[1] - 1.6, r_rot[2] + 2.2)
        key_prop(sl, "location", fs); key_prop(sl, "rotation_euler", fs)
        mid_f = (fs + fe) // 2
        sl.location = ((drop_start[0] + r_loc[0]) * 0.45, (drop_start[1] + r_loc[1]) * 0.45, 0.165)
        sl.rotation_euler = (r_rot[0] + 0.9, r_rot[1] - 0.7, r_rot[2] + 1.0)
        key_prop(sl, "location", mid_f); key_prop(sl, "rotation_euler", mid_f)
        sl.location, sl.rotation_euler = r_loc, r_rot
        key_prop(sl, "location", fe); key_prop(sl, "rotation_euler", fe)
        key_prop(sl, "location", 700); key_prop(sl, "rotation_euler", 700)
        sl.location, sl.rotation_euler = h_loc, h_rot
        key_prop(sl, "location", 738); key_prop(sl, "rotation_euler", 738)
        key_prop(sl, "location", 1000); key_prop(sl, "rotation_euler", 1000)

    # 5. Five lush botanical mint sprigs (prominent near front-left & front-center glass wall in ch3 AND ch8-ch9!)
    mint_defs = [
        ("Mint_FrontLeftWall", (-0.044, -0.042, 0.068), (math.radians(38), math.radians(-16), math.radians(28)), 1.30,
         (-0.036, -0.036, 0.046), (math.radians(30), math.radians(-12), math.radians(22)), 258, 280),
        ("Mint_FrontCenterWall", (0.006, -0.048, 0.072), (math.radians(34), math.radians(10), math.radians(-18)), 1.24,
         (0.002, -0.034, 0.048), (math.radians(26), math.radians(6), math.radians(-14)), 262, 284),
        ("Mint_FrontTop", (-0.018, -0.022, 0.092), (math.radians(14), math.radians(6), math.radians(52)), 1.18,
         (-0.014, -0.012, 0.052), (math.radians(16), math.radians(4), math.radians(44)), 266, 288),
        ("Mint_RightMid", (0.034, -0.020, 0.082), (math.radians(18), math.radians(-22), math.radians(-62)), 1.15,
         (0.024, -0.014, 0.045), (math.radians(16), math.radians(-16), math.radians(-54)), 270, 292),
        ("Mint_BackCrown", (0.018, 0.020, 0.090), (math.radians(-12), math.radians(14), math.radians(122)), 1.12,
         (0.016, 0.016, 0.046), (math.radians(-8), math.radians(12), math.radians(114)), 274, 296),
    ]
    for name, h_loc, h_rot, sc, r_loc, r_rot, fs, fe in mint_defs:
        sp = build_mint_sprig(name, col=col, scale=sc)
        sp.parent = vortex
        key_vis_hierarchy(sp, [(fs, 1000)])
        sp.location, sp.rotation_euler = (r_loc[0] * 0.4, r_loc[1] * 0.4, 0.25), (r_rot[0] + 0.9, r_rot[1] - 0.6, r_rot[2] + 1.0)
        key_prop(sp, "location", fs); key_prop(sp, "rotation_euler", fs)
        sp.location, sp.rotation_euler = r_loc, r_rot
        key_prop(sp, "location", fe); key_prop(sp, "rotation_euler", fe)
        sp.scale = (1.0, 1.0, 1.0); key_prop(sp, "scale", 295)
        sp.scale = (1.06, 1.06, 0.78); key_prop(sp, "scale", 302)
        sp.scale = (1.0, 1.0, 1.0); key_prop(sp, "scale", 309)
        sp.scale = (1.05, 1.05, 0.80); key_prop(sp, "scale", 318)
        sp.scale = (1.0, 1.0, 1.0); key_prop(sp, "scale", 326)
        key_prop(sp, "location", 700); key_prop(sp, "rotation_euler", 700)
        sp.location, sp.rotation_euler = h_loc, h_rot
        key_prop(sp, "location", 738); key_prop(sp, "rotation_euler", 738)
        key_prop(sp, "location", 1000); key_prop(sp, "rotation_euler", 1000)

    # 6. Bar muddler (parented to PropsRig)
    muddler = build_muddler(col=col)
    muddler.parent = props_rig
    key_vis_hierarchy(muddler, [(282, 338)])
    muddler.rotation_euler = (math.radians(-6), math.radians(8), 0.0)
    for f, z in [(282, 0.27), (296, 0.056), (302, 0.042), (309, 0.068), (318, 0.043), (326, 0.088), (338, 0.28)]:
        muddler.location = (0.002, -0.004, z)
        key_prop(muddler, "location", f)

    # 7. Japanese bell jigger + 4 curved glossy pour streams (parented to PropsRig)
    jigger = build_jigger(col=col)
    jigger.parent = props_rig
    key_vis_hierarchy(jigger, [(339, 562)])
    pour_beats = [
        ("LimonStream",   "#ECE04A", 339, 347, 392, 399, math.radians(-118), 0.018),
        ("SugarStream",   "#FFFDF4", 400, 405, 448, 453, math.radians(118),  0.032),
        ("OrangeStream",  "#EC7414", 454, 460, 502, 508, math.radians(-120), 0.048),
        ("StrawbStream",  "#AD1622", 509, 514, 556, 562, math.radians(120),  0.058),
    ]
    for pname, hex_c, bf0, ps, pe, bf1, tilt_y, target_h in pour_beats:
        side = -1.0 if tilt_y < 0 else 1.0
        jigger.location, jigger.rotation_euler = (side * 0.14, 0.0, 0.23), (0.0, 0.0, 0.0)
        key_prop(jigger, "location", bf0); key_prop(jigger, "rotation_euler", bf0)
        jigger.location, jigger.rotation_euler = (side * 0.068, 0.0, 0.215), (0.0, tilt_y, 0.0)
        key_prop(jigger, "location", ps + 4); key_prop(jigger, "rotation_euler", ps + 4)
        jigger.location, jigger.rotation_euler = (side * 0.064, 0.0, 0.212), (0.0, tilt_y * 1.08, 0.0)
        key_prop(jigger, "location", pe - 2); key_prop(jigger, "rotation_euler", pe - 2)
        jigger.location, jigger.rotation_euler = (side * 0.14, 0.0, 0.24), (0.0, 0.0, 0.0)
        key_prop(jigger, "location", bf1); key_prop(jigger, "rotation_euler", bf1)

        st_mat = mat_pour_liquid(f"Mat_{pname}", hex_c, roughness=0.02, transmission=0.88 if pname != "StrawbStream" else 0.55, density=8.0 if pname != "SugarStream" else 1.2)
        stream = build_pour_stream(pname, st_mat, radius_top=0.0056, radius_bot=0.0036, height=0.205 - target_h, curve_x=side * 0.024, col=col)
        stream.parent = props_rig
        stream.location = (side * 0.026, 0.0, target_h - 0.002)
        key_vis_hierarchy(stream, [(ps, pe)])

    # 8. Helical gold bar spoon stirring vortex (parented to PropsRig)
    spoon = build_bar_spoon(col=col)
    spoon.parent = props_rig
    key_vis_hierarchy(spoon, [(564, 633)])
    for f in range(564, 634, 4):
        if f < 576:
            t = (f - 564) / 12.0
            spoon.location = (0.020 * t, 0.0, 0.28 - 0.258 * t)
            spoon.rotation_euler = (math.radians(8 * t), 0.0, 0.0)
        elif f <= 622:
            ang = (f - 576) * 0.45
            spoon.location = (0.022 * math.cos(ang), 0.022 * math.sin(ang), 0.022)
            spoon.rotation_euler = (math.radians(8) * math.sin(ang), math.radians(-8) * math.cos(ang), ang * 1.4)
        else:
            t = (f - 622) / 11.0
            spoon.location = (0.015 * (1 - t), 0.0, 0.022 + 0.26 * t)
            spoon.rotation_euler = (0.0, 0.0, 0.0)
        key_prop(spoon, "location", f)
        key_prop(spoon, "rotation_euler", f)

    vortex.rotation_euler = (0.0, 0.0, 0.0)
    key_prop(vortex, "rotation_euler", 1)
    key_prop(vortex, "rotation_euler", 574)
    vortex.rotation_euler = (0.0, 0.0, math.radians(320))
    key_prop(vortex, "rotation_euler", 626)
    key_prop(vortex, "rotation_euler", 743)
    vortex.rotation_euler = (0.0, 0.0, math.radians(344))
    key_prop(vortex, "rotation_euler", 813)
    key_prop(vortex, "rotation_euler", 1000)

    # 9. Earl Grey leaves cascading from above (ch6: f636..688) -> settling naturally at floor (ch7..ch9!)
    rng_eg = random.Random(84)
    leaves = build_earl_grey_leaves(col=col, count=75, seed=84)
    for i, lf in enumerate(leaves):
        lf.parent = vortex
        f_drop = 636 + int(i * 0.55)
        f_land = min(695, f_drop + 26)
        sx, sy, sz = rng_eg.uniform(-0.042, 0.042), rng_eg.uniform(-0.036, 0.036), rng_eg.uniform(0.24, 0.34)
        mx, my, mz = rng_eg.uniform(-0.048, 0.048), rng_eg.uniform(-0.044, 0.044), rng_eg.uniform(0.052, 0.060)
        if i < int(len(leaves) * 0.78):
            rr, ang = rng_eg.uniform(0.005, 0.052), rng_eg.uniform(0, 6.283)
            ex, ey, ez = rr * math.cos(ang), rr * math.sin(ang), rng_eg.uniform(0.0068, 0.017)
        else:
            rr, ang = rng_eg.uniform(0.015, 0.068), rng_eg.uniform(0, 6.283)
            ex, ey, ez = rr * math.cos(ang), rr * math.sin(ang), rng_eg.uniform(0.022, 0.068)
        key_vis_hierarchy(lf, [(f_drop, 1000)])
        lf.location, lf.rotation_euler = (sx, sy, sz), (rng_eg.uniform(0, 6.28), rng_eg.uniform(0, 6.28), rng_eg.uniform(0, 6.28))
        key_prop(lf, "location", f_drop); key_prop(lf, "rotation_euler", f_drop)
        lf.location, lf.rotation_euler = (mx, my, mz), (rng_eg.uniform(-0.5, 0.5), rng_eg.uniform(-0.5, 0.5), rng_eg.uniform(0, 6.28))
        key_prop(lf, "location", f_land); key_prop(lf, "rotation_euler", f_land)
        key_prop(lf, "location", 700)
        lf.location = (ex, ey, ez)
        key_prop(lf, "location", 738)
        key_prop(lf, "location", 1000)

    # 10. Boiling water pour stream (parented to PropsRig)
    bw_mat = mat_pour_liquid("Mat_BoilingWater", "#FAF8F4", roughness=0.016, transmission=0.98, ior=1.333, density=0.4)
    bw_stream = build_pour_stream("BoilingWaterStream", bw_mat, radius_top=0.0064, radius_bot=0.0044, height=0.22, curve_x=0.030, col=col)
    bw_stream.parent = props_rig
    bw_stream.location = (0.036, 0.0, 0.072)
    key_vis_hierarchy(bw_stream, [(700, 738)])

    # 11. Fine micro-bubbles (ch5..ch9) + dew droplets (ch1..ch9)
    bubbles = build_fine_bubbles(col=col, count=180, z_min=0.020, z_max=0.094, nozzle_xy=(0.030, 0.0), seed=88)
    bubbles.parent = vortex
    key_vis_hierarchy(bubbles, [(568, 1000)])

    dew = build_dew_droplets(col, count=95, z_min=0.095, z_max=0.125, seed=81)
    dew.parent = tp_rig
    key_vis_hierarchy(dew, [(126, 1000)])

    # 12. Slim espresso steam wand (parented to PropsRig)
    wand = build_steam_wand(col=col)
    wand.parent = props_rig
    key_vis_hierarchy(wand, [(107, 185), (743, 813)])
    wand.rotation_euler = (0.0, math.radians(12), math.radians(-4))
    wand.location = (0.042, 0.0, 0.25); key_prop(wand, "location", 107)
    wand.location = (0.024, 0.0, 0.076); key_prop(wand, "location", 124)
    wand.location = (0.022, 0.0, 0.072); key_prop(wand, "location", 170)
    wand.location = (0.044, 0.0, 0.26); key_prop(wand, "location", 185)
    wand.location = (0.048, -0.004, 0.24); key_prop(wand, "location", 743)
    wand.location = (0.030, -0.004, 0.068); key_prop(wand, "location", 750)
    wand.location = (0.028, -0.004, 0.066); key_prop(wand, "location", 802)
    wand.location = (0.048, -0.004, 0.25); key_prop(wand, "location", 813)

    # 13. True 3D Volumetric cloudy steam (parented to PropsRig; local spout coords in ch9!)
    steam_dom, steam_mat = build_volumetric_steam(col=col, origin=(0.008, 0.0, 0.104), height=0.255)
    steam_dom.parent = props_rig
    key_vis_hierarchy(steam_dom, [(118, 185), (702, 1000)])
    st_scroll = steam_mat.node_tree.nodes["SteamScroll"]
    st_dens = steam_mat.node_tree.nodes["DensityScale"]

    steam_dom.location, steam_dom.scale = (0.008, 0.0, 0.104), (1.0, 1.0, 1.0)
    key_prop(steam_dom, "location", 118); key_prop(steam_dom, "scale", 118)
    key_prop(steam_dom, "location", 813); key_prop(steam_dom, "scale", 813)
    # Local offset relative to tp_rig (which lifts to z=0.060 in ch9): spout tip at z=0.105 local -> 0.165 world
    steam_dom.location, steam_dom.scale = (-0.116, 0.0, 0.105), (0.45, 0.45, 0.62)
    key_prop(steam_dom, "location", 832); key_prop(steam_dom, "scale", 832)
    key_prop(steam_dom, "location", 1000); key_prop(steam_dom, "scale", 1000)

    for f, dens, zoff in [
        (118, 0.0, 0.0), (132, 4.4, -0.18), (170, 4.4, -0.68), (185, 0.0, -0.88),
        (702, 0.0, -0.90), (720, 4.8, -1.14), (743, 5.2, -1.44), (778, 5.4, -1.92),
        (813, 5.0, -2.40), (835, 2.2, -2.68), (1000, 1.9, -4.10),
    ]:
        key_socket(st_dens.inputs[1], f, dens)
        key_socket(st_scroll.inputs["Location"], f, (0.0, 0.0, zoff))

    # 14. Candle warmer in WORLD SPACE rising smoothly into ch9 with flickering flame + warm point light!
    warmer = build_candle_warmer(col=col)
    w_rig = warmer["rig"]
    key_vis_hierarchy(w_rig, [(814, 1000)])
    w_rig.location = (0.0, 0.0, -0.09); key_prop(w_rig, "location", 814)
    w_rig.location = (0.0, 0.0, 0.0); key_prop(w_rig, "location", 832)
    key_prop(w_rig, "location", 1000)

    rng_fl = random.Random(99)
    for f in range(814, 1001, 4):
        warmer["flame"].scale = (rng_fl.uniform(0.93, 1.07), rng_fl.uniform(0.93, 1.07), rng_fl.uniform(0.90, 1.14))
        key_prop(warmer["flame"], "scale", f)
        warmer["light"].data.energy = rng_fl.uniform(10.0, 14.5)
        warmer["light"].data.keyframe_insert("energy", frame=f)


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

def parse_frames(args) -> list[int]:
    if args.frames_list:
        return sorted({int(x.strip()) for x in args.frames_list.split(",") if x.strip()})
    return list(range(args.start, args.end + 1, args.step))


def is_valid_png(p: Path) -> bool:
    if not p.exists():
        return False
    try:
        if p.stat().st_size < 50_000:
            return False
        with p.open("rb") as fh:
            return fh.read(8) == b"\x89PNG\r\n\x1a\n"
    except OSError:
        return False


def _verify_dry_build(s):
    from bpy_extras.object_utils import world_to_camera_view

    cam = s.camera
    tp_rig = bpy.data.objects["TeapotRig"]
    check_fs = GATE2_CHAPTER_FRAMES + [750, 775, 799]
    frame_to_cid = {f: cid for cid, f0, f1, *_ in CHAPTER_DEFS for f in range(f0, f1 + 1)}

    # Teapot local-space hero envelope (spout + belly + handle)
    tp_corners_local = [
        Vector((x, y, z))
        for x in (-0.125, 0.115)
        for y in (-0.078, 0.078)
        for z in (0.000, 0.155)
    ]

    front_or_split_ch = set()
    failures = []

    for f in check_fs:
        s.frame_set(f)
        cid = frame_to_cid[f]
        liq = bpy.data.objects["Teapot_Liquid"]
        lid = bpy.data.objects["LidRig"]
        st = bpy.data.objects["SteamVolumeDomain"]
        wm = bpy.data.objects["CandleWarmerRig"]
        sk_vals = {k.name: round(k.value, 2) for k in liq.data.shape_keys.key_blocks[1:] if k.value > 0.01}

        # Camera pitch from forward axis (-Z in camera world matrix)
        fwd = -(cam.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
        pitch_deg = math.degrees(math.asin(max(-1.0, min(1.0, -fwd.z))))

        # Project teapot envelope into normalized camera coordinates
        tp_world = [tp_rig.matrix_world @ pt for pt in tp_corners_local]
        ndc = [world_to_camera_view(s, cam, pw) for pw in tp_world]
        u_min, u_max = min(p.x for p in ndc), max(p.x for p in ndc)
        v_min, v_max = min(p.y for p in ndc), max(p.y for p in ndc)
        u_ctr = 0.5 * (u_min + u_max)
        ndc_w = u_max - u_min

        # Check active typography planes (dome clearance + floor clearance)
        typo_info = []
        for pref in ("TypoBack_", "TypoFront_"):
            nm = f"{pref}{cid}"
            if nm in bpy.data.objects:
                tobj = bpy.data.objects[nm]
                if not tobj.hide_render:
                    if pref == "TypoFront_":
                        front_or_split_ch.add(cid)
                    corners_w = [tobj.matrix_world @ Vector(c) for c in tobj.bound_box]
                    r_max = max(math.hypot(c.x, c.y) for c in corners_w)
                    z_ctr = sum(c.z for c in corners_w) / 8.0
                    z_min = min(c.z for c in corners_w)
                    typo_info.append(f"{pref[:-1]}(d={abs(tobj.location.z):.2f},r={r_max:.2f},zc={z_ctr:.2f},zmin={z_min:.2f})")
                    if r_max >= 1.13:
                        failures.append(f"{nm}@f{f} exceeds dome radius ({r_max:.2f}>=1.13)")
                    if pref == "TypoBack_" and z_ctr <= 0.02:
                        failures.append(f"{nm}@f{f} center sinks below floor ({z_ctr:.2f}<=0.02)")

        if cid == "ch2" and pitch_deg <= 65.0:
            failures.append(f"ch2@f{f} pitch {pitch_deg:.1f} <= 65 deg")
        if cid in ("ch3", "ch4d") and ndc_w <= 1.05:
            failures.append(f"{cid}@f{f} macro width {ndc_w:.2f} <= 1.05")
        if cid == "ch1" and u_ctr <= 0.56:
            failures.append(f"ch1@f{f} teapot not pushed right (u_ctr={u_ctr:.2f})")
        if cid == "ch4a" and u_ctr >= 0.44:
            failures.append(f"ch4a@f{f} teapot not pushed left (u_ctr={u_ctr:.2f})")

        print(
            f"[DRY] f={f:4d} ({cid:4s}) lens={cam.data.lens:4.0f}mm f/{cam.data.dof.aperture_fstop:4.1f} pitch={pitch_deg:4.1f}° "
            f"tp_u=[{u_min:+.2f},{u_max:+.2f}](w={ndc_w:.2f},c={u_ctr:.2f}) liq={not liq.hide_render} lid={not lid.hide_render} "
            f"st={not st.hide_render} wm={not wm.hide_render} sk={sk_vals} typo={typo_info}",
            flush=True,
        )

    if len(front_or_split_ch) < 8:
        failures.append(f"expected >=8 front/split chapters, got {len(front_or_split_ch)}: {sorted(front_or_split_ch)}")
    if failures:
        raise AssertionError("DRY_BUILD_ASSERT_FAILED:\n  - " + "\n  - ".join(failures))
    print(f"[DRY_OK] objects={len(bpy.data.objects)} materials={len(bpy.data.materials)} front_or_split={len(front_or_split_ch)} frames=1..{TOTAL_FRAMES}", flush=True)


def main():
    import os
    import shutil

    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["dry_build", "single_s8", "frames"], default="dry_build")
    ap.add_argument("--tex-dir", default="/tmp/kamolon_textures")
    ap.add_argument("--frame", type=int, default=778)
    ap.add_argument("--frames-list", default="")
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--end", type=int, default=1)
    ap.add_argument("--step", type=int, default=1)
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--adaptive", type=float, default=0.03)
    ap.add_argument("--out", default="/tmp/kamolon_out")
    ap.add_argument("--checkpoint-dir", default="")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--metrics-out", default="")
    args = ap.parse_args(argv)

    global TEX_DIR
    TEX_DIR = Path(args.tex_dir)
    out_dir = Path(args.out)
    ckpt_dir = Path(args.checkpoint_dir) if args.checkpoint_dir else None

    s = reset_scene(fps=FPS, res_x=RES_X, res_y=RES_Y)
    backend, devs = setup_cycles_gpu(samples=args.samples, adaptive_threshold=args.adaptive, motion_blur=False)
    build_full_scene()

    if args.mode == "dry_build":
        _verify_dry_build(s)
        return

    out_dir.mkdir(parents=True, exist_ok=True)
    if ckpt_dir:
        ckpt_dir.mkdir(parents=True, exist_ok=True)
    progress_log = (ckpt_dir or out_dir) / "progress.jsonl"
    metrics_path = Path(args.metrics_out) if args.metrics_out else None

    frames = [args.frame] if args.mode == "single_s8" else parse_frames(args)
    per_frame = []

    def save_metrics():
        if not metrics_path:
            return
        metrics_path.parent.mkdir(parents=True, exist_ok=True)
        meta = {
            "mode": args.mode,
            "gpu_backend": backend,
            "gpu_devices": devs,
            "samples": args.samples,
            "adaptive_threshold": args.adaptive,
            "fstop": "infinite (DOF off)",
            "lens_mm": "38-82mm",
            "color_depth": "8-bit PNG",
            "res": f"{RES_X}x{RES_Y}",
            "total_requested": len(frames),
            "completed_count": len(per_frame),
            "per_frame": per_frame,
        }
        tmp_m = metrics_path.with_suffix(".tmp")
        tmp_m.write_text(json.dumps(meta, indent=2))
        os.replace(tmp_m, metrics_path)

    for idx, f in enumerate(frames, start=1):
        fname = "s8_test.png" if args.mode == "single_s8" else f"frame_{f:04d}.png"
        out_png = out_dir / fname
        ckpt_png = (ckpt_dir / fname) if ckpt_dir else None
        resume_target = ckpt_png or out_png
        same_path = bool(ckpt_png and ckpt_png.resolve() == out_png.resolve())

        if args.resume and is_valid_png(resume_target):
            if ckpt_png and not same_path and not is_valid_png(out_png):
                tmp_copy = out_dir / f".tmp_copy_{f:04d}.png"
                shutil.copy2(ckpt_png, tmp_copy)
                os.replace(tmp_copy, out_png)
            sz = resume_target.stat().st_size
            entry = {"frame": f, "sec": 0.0, "bytes": sz, "skipped": True}
            per_frame.append(entry)
            print(f"[SKIP] ({idx}/{len(frames)}) f={f:04d} already checkpointed ({sz / (1024*1024):.2f} MB)", flush=True)
            save_metrics()
            continue

        s.frame_set(f)
        tmp_png = out_dir / f".tmp_{f:04d}.png"
        s.render.filepath = str(tmp_png)
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        if not tmp_png.exists():
            alt = out_dir / f".tmp_{f:04d}.png.png"
            if alt.exists():
                os.replace(alt, tmp_png)
        os.replace(tmp_png, out_png)

        if ckpt_png and not same_path:
            tmp_ckpt = ckpt_dir / f".tmp_{f:04d}.png"
            shutil.copy2(out_png, tmp_ckpt)
            os.replace(tmp_ckpt, ckpt_png)

        sz = out_png.stat().st_size if out_png.exists() else 0
        entry = {"frame": f, "sec": round(dt, 2), "bytes": sz, "skipped": False}
        per_frame.append(entry)
        with progress_log.open("a") as pl:
            pl.write(json.dumps(entry) + "\n")
        save_metrics()
        print(f"[FRAME] ({idx}/{len(frames)}) f={f:04d} sec={dt:.2f} bytes={sz} ({sz / (1024*1024):.2f} MB)", flush=True)

    rendered = [x for x in per_frame if not x.get("skipped")]
    avg_sec = sum(x["sec"] for x in rendered) / max(1, len(rendered))
    print(f"[RESULT] total={len(per_frame)} rendered={len(rendered)} skipped={len(per_frame)-len(rendered)} avg_sec={avg_sec:.2f}", flush=True)


if __name__ == "__main__":
    main()
